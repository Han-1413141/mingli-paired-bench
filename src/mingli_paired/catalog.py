"""Index independently normalized contest sources without distributing question text."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import unicodedata
from urllib.parse import quote

from .catalog_images import image_position_bundle

STATUSES = ("keyed_choice", "keyed_structured", "open", "no_metric", "excluded")
OPEN_FORMATS = {"open", "open_ended", "written", "free_text", "essay", "short_answer"}


def rows(path):
    with path.open(encoding="utf-8-sig") as stream:
        for n, line in enumerate(stream, 1):
            if line.strip():
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise ValueError(f"{path}:{n}: expected an object")
                yield row


def ident(value):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError("Expected a nonempty identifier without outer whitespace")
    return value


def qualified(namespace, kind, local_id):
    return f"{namespace}/{kind}/{quote(ident(local_id), safe='')}"


def unique_by(records, field):
    result = {}
    for row in records:
        key = ident(row[field])
        if key in result:
            raise ValueError(f"Duplicate {field}: {key}")
        result[key] = row
    return result


def normalized(text):
    if not isinstance(text, str):
        raise ValueError("Expected text in question or options")
    return "".join(unicodedata.normalize("NFKC", text).casefold().split())


def fingerprint(question, options):
    if not question:
        return None
    # Order-independent. A common stem and the same options on different birth
    # charts only identify a candidate; they do not establish source identity.
    parts = [normalized(question), sorted(normalized(x) for x in options.values())]
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()


def classify(row, key, field_weights=None):
    response = row.get("response_format")
    options = row.get("options", {})
    if row.get("catalog_status") == "excluded":
        return "excluded", None
    if response == "image_four_positions":
        if not re.fullmatch(r"[a-f0-9]{64}", row.get("image_digest", "")) or not key:
            raise ValueError(f"Missing image or positional key for {row['item_id']}")
        position = key.get("correct_position")
        if type(position) is not int or not 1 <= position <= 4:
            raise ValueError(f"Invalid image item position for {row['item_id']}")
        return "keyed_choice", [position]
    if "response_fields" in row:
        if row.get("score_eligible") is False or not field_weights or key is None:
            return "no_metric", None
        fields = row["response_fields"]
        if (not isinstance(fields, list) or len(fields) != len(field_weights) or
                set(fields) != set(field_weights) or options):
            raise ValueError(f"Response fields differ from scoring fields for {row['item_id']}")
        if any(not isinstance(key.get(field), str) or not normalized(key[field]) for field in fields):
            raise ValueError(f"Incomplete structured key for {row['item_id']}")
        return "keyed_structured", sorted((f, normalized(key[f])) for f in fields)
    if response in OPEN_FORMATS:
        return "open", None
    if row.get("score_eligible") is False or response not in (None, "single_select", "single_choice"):
        return "no_metric", None
    if not options or key is None:
        return "no_metric", None
    answers = key.get("accepted_answers")
    if answers is None and key.get("answer") is not None:
        answers = [key["answer"]]
    if not isinstance(answers, list) or not answers or not all(
            isinstance(a, str) and a in options for a in answers):
        raise ValueError(f"Invalid choice key for {row['item_id']}")
    if len(options) < 2 or any(not normalized(x) for x in options.values()):
        raise ValueError(f"Invalid choices for {row['item_id']}")
    if not normalized(row.get("question", "")):
        raise ValueError(f"Missing choice question for {row['item_id']}")
    return "keyed_choice", sorted({normalized(options[a]) for a in answers})


def maximum(weight):
    if weight is not None and (type(weight) not in (int, float)
                               or not math.isfinite(weight) or weight <= 0):
        raise ValueError(f"Invalid positive weight {weight!r}")
    return weight


def source_records(root, cfg):
    ns = cfg["namespace"]
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", ns):
        raise ValueError(f"Invalid namespace {ns!r}")
    base = root / cfg.get("path", ".")
    if cfg.get("format") == "image_four_positions":
        items_path, cases, records, keys = image_position_bundle(base, cfg)
    else:
        items_path = base / cfg.get("items", "items.jsonl")
        cases_name = cfg.get("cases", "cases.jsonl")
        cases = unique_by(rows(base / cases_name), "case_id") if cases_name else {}
        for case_id in cfg.get("declared_case_ids", []):
            if ident(case_id) in cases:
                raise ValueError(f"Duplicate declared case {case_id}")
            cases[case_id] = {"case_id": case_id}
        keys_name = cfg.get("keys", "keys.jsonl")
        keys_path = base / keys_name if keys_name else None
        if keys_path and (keys_path.exists() or "keys" in cfg):
            keys = unique_by(rows(keys_path), "item_id")
        else:
            keys = {}
        records = list(rows(items_path))
        for sidecar in cfg.get("sidecars", []):
            records.extend({**sidecar.get("defaults", {}), **r}
                           for r in rows(base / sidecar["file"]))
        records.extend(cfg.get("supplement", []))
    items = unique_by(records, "item_id")
    if set(keys) - set(items):
        raise ValueError(f"Orphan key in {ns}")
    field_weights = cfg.get("structured_field_weights")
    if field_weights is not None and (not field_weights or any(
            maximum(points) is None for points in field_weights.values())):
        raise ValueError(f"Invalid structured field weights for {ns}")
    output = {}
    for rid, row in items.items():
        cid = row["case_id"]
        if cid not in cases:
            raise ValueError(f"Unknown case {cid} for {rid}")
        raw_id = row.get("original_item_id", rid)
        qid = qualified(ns, "item", raw_id)
        options = row.get("options", {})
        if not isinstance(options, dict):
            raise ValueError(f"Expected labeled options for {rid}")
        row = {**cfg.get("item_defaults", {}), **row}
        status, answer_signature = classify(row, keys.get(rid), field_weights)
        event = str(row[cfg["event_field"]]) if cfg.get("event_field") else "all"
        weight = maximum(row.get("weight"))
        if status == "keyed_structured":
            points = sum(field_weights.values())
            if weight is not None and weight != points:
                raise ValueError(f"Per-item and per-field weights differ for {rid}")
            weight = points
        if cfg.get("weight_basis") == "correct_count_only":
            # One hit is an evaluation convention, not a published point value.
            if weight not in (1, None):
                raise ValueError(f"Unexpected non-unit benchmark weight in {ns}/{rid}")
            weight = None
        item = dict(id=qid, case_id=qualified(ns, "case", cid), event=event,
                    status=status, weight=weight, source=ns, row_ids=[rid],
                    image_digest=row.get("image_digest"),
                    signature=fingerprint(row.get("question"), options),
                    origin=row.get("origin_ref"), answer_signature=answer_signature)
        if item["origin"] is not None:
            ident(item["origin"])
        if qid in output:
            other = output[qid]
            for field in ("case_id", "event", "weight", "signature", "image_digest", "origin"):
                if item[field] != other[field]:
                    raise ValueError(f"Conflicting forms for {qid}: {field}")
            if status != other["status"]:
                # A view with no key can inherit the original key when its
                # stem and option contents have already been verified above.
                if {status, other["status"]} != {"keyed_choice", "no_metric"} or (
                        row.get("score_eligible") is False or row.get("response_format") not in
                        (None, "single_select", "single_choice") or not other["can_inherit_key"]):
                    raise ValueError(f"Conflicting metrics for {qid}")
                if status == "keyed_choice":
                    other["status"], other["answer_signature"] = status, answer_signature
            elif status in ("keyed_choice", "keyed_structured") and other["answer_signature"] != answer_signature:
                raise ValueError(f"Conflicting answer contents for {qid}")
            other["row_ids"].append(rid)
        else:
            item["can_inherit_key"] = (row.get("score_eligible") is not False and
                row.get("response_format") in (None, "single_select", "single_choice"))
            output[qid] = item
    # A date match only suggests that two contests reused a case. Keep birth
    # information in memory and export only matching namespaced case IDs.
    dated_cases = {}
    for cid, case in cases.items():
        birth = case.get("profile", {}).get("birth", {})
        date = tuple(birth.get(k) for k in ("year", "month", "day"))
        if all(type(value) is int and value > 0 for value in date):
            dated_cases[qualified(ns, "case", cid)] = date
    return output, items_path.resolve(), dated_cases


def counts(items):
    items = list(items)
    by_status = Counter(q["status"] for q in items)
    weighted = [q["weight"] for q in items if q["status"] == "keyed_choice"]
    structured = [q["weight"] for q in items if q["status"] == "keyed_structured"]
    return dict(structured_possible_points=sum(structured) if structured else None,
                original_questions=len(items), case_records=len({q["case_id"] for q in items}),
                materialized_image_prompts=sum(q["image_digest"] is not None for q in items),
                materialized_stems=sum(q["signature"] is not None for q in items),
                **{s: by_status[s] for s in STATUSES},
                keyed_possible_points=None if None in weighted or not weighted else sum(weighted),
                keyed_weight_counts=dict(sorted(Counter("unknown" if w is None else str(w)
                                                        for w in weighted).items())))


def build_catalog(config, root):
    """Return a count summary and a separate local join with source row IDs."""
    root = Path(root)
    summaries, items, streams = {}, {}, set()
    image_candidates = defaultdict(list)
    candidates, origins, dates = defaultdict(list), defaultdict(list), defaultdict(list)
    for source in config["sources"]:
        ns = source["namespace"]
        if ns in summaries:
            raise ValueError(f"Duplicate namespace {ns}")
        joined, stream, dated_cases = source_records(root, source)
        for cid, birth_date in dated_cases.items():
            dates[birth_date].append(cid)
        if stream in streams:
            raise ValueError(f"Same item stream configured twice: {stream}")
        streams.add(stream)
        items.update(joined)
        events = defaultdict(list)
        for item in joined.values():
            events[item["event"]].append(item)
            if item["signature"]:
                candidates[item["signature"]].append(item["id"])
            if item["image_digest"]:
                image_candidates[item["image_digest"]].append(item["id"])
            if item["origin"]:
                origins[item["origin"]].append(item["id"])
        declarations = source.get("events", {})
        if declarations and set(events) != set(declarations):
            raise ValueError(f"Event list differs from source specification: {ns}")
        groups = {}
        for event, members in sorted(events.items()):
            declaration = declarations.get(event, {})
            stats = counts(members)
            expected = declaration.get("questions")
            if expected is not None and expected != stats["original_questions"]:
                raise ValueError(f"Expected {expected} original questions in {ns}/{event}")
            groups[event] = dict(**stats, official_max=declaration.get("official_max"),
                                 official_unit=declaration.get("official_unit"),
                                 official_rule=declaration.get("official_rule"))
            if "reported_aggregate" in declaration:
                groups[event]["reported_aggregate"] = declaration["reported_aggregate"]
        batch_fields = ("source_family", "batch_version", "answer_evidence", "evidence", "weight_basis",
                        "structured_field_weights")
        summaries[ns] = dict(**counts(joined.values()), events=groups,
                             **{k: source[k] for k in batch_fields if k in source})
    parents = {item_id: item_id for item_id in items}

    def representative(item_id):
        while parents[item_id] != item_id:
            parents[item_id] = parents[parents[item_id]]
            item_id = parents[item_id]
        return item_id

    for group in [*origins.values(), *config.get("confirmed_aliases", [])]:
        if not group or any(i not in items for i in group):
            raise ValueError("Unknown or empty confirmed alias group")
        first = representative(group[0])
        for item_id in group[1:]:
            other = representative(item_id)
            parents[max(first, other)] = min(first, other)
            first = min(first, other)
    families = defaultdict(list)
    for item_id in sorted(items):
        families[representative(item_id)].append(item_id)
    scoped_status = Counter()
    for members in families.values():
        statuses = {items[i]["status"] for i in members}
        scoped_status[next(iter(statuses)) if len(statuses) == 1 else "mixed"] += 1
    possible = sorted(sorted(ids) for ids in candidates.values()
                      if len({items[i]["source"] for i in ids}) > 1 and
                      len({representative(i) for i in ids}) > 1)
    possible_cases = sorted(sorted(ids) for ids in dates.values()
                            if len({cid.split("/", 1)[0] for cid in ids}) > 1)
    possible_images = sorted(sorted(ids) for ids in image_candidates.values()
                             if len({items[i]["source"] for i in ids}) > 1 and
                             len({representative(i) for i in ids}) > 1)
    confirmed = [members for members in families.values() if len(members) > 1]
    summary = dict(schema="mingli-source-catalog/2", sources=summaries,
                   catalog_version=config.get("version"), source_batches=len(summaries),
                   source_families=len({s.get("source_family", ns) for ns, s in summaries.items()}),
                   source_questions=sum(x["original_questions"] for x in summaries.values()),
                   source_case_records=sum(x["case_records"] for x in summaries.values()),
                   distinct_original_questions=len(families),
                   distinct_by_status={s: scoped_status[s] for s in (*STATUSES, "mixed")},
                   confirmed_alias_groups=len(confirmed), candidate_wording_groups=len(possible),
                   candidate_birth_date_groups=len(possible_cases),
                   candidate_same_image_groups=len(possible_images))
    public_fields = ("id", "case_id", "source", "event", "status", "weight", "row_ids")
    local = dict(schema="mingli-local-source-join/1", confirmed_aliases=confirmed,
                 candidate_same_wording=possible, candidate_same_image=possible_images,
                 candidate_same_birth_date=possible_cases, items=[
                     dict(**{k: items[i][k] for k in public_fields}, canonical_id=representative(i))
                     for i in sorted(items)])
    return summary, local


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, help="Source configuration JSON")
    parser.add_argument("--root", type=Path, default=Path("."), help="Base for bundle paths")
    parser.add_argument("--source", action="append", default=[], metavar="NAMESPACE=PATH",
                        help="Add a normalized source bundle; repeat as needed")
    parser.add_argument("--summary", type=Path, help="Write the shareable counts JSON")
    parser.add_argument("--local-index", type=Path, help="Write the private row join")
    args = parser.parse_args(argv)
    cfg = json.loads(args.spec.read_bytes()) if args.spec else {"sources": []}
    for source in args.source:
        namespace, sep, path = source.partition("=")
        if not sep or not path:
            parser.error("--source expects NAMESPACE=PATH")
        cfg["sources"].append(dict(namespace=namespace, path=path))
    if not cfg["sources"]:
        parser.error("At least one normalized source is required")
    if args.summary and args.local_index and args.summary.resolve() == args.local_index.resolve():
        parser.error("Summary and local index require distinct paths")
    summary, local = build_catalog(cfg, args.root)
    for path, data in ((args.summary, summary), (args.local_index, local)):
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                            encoding="utf-8", newline="\n")
    if not args.summary:
        print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
