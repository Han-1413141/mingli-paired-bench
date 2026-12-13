"""Render one clean chart per case, freeze option maps, and split complete birth groups."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

LETTERS = "ABCDE"


def _unique_fields(pairs):
    obj = {}
    for field, value in pairs:
        if field in obj:
            raise ValueError(f"Duplicate JSON field: {field!r}")
        obj[field] = value
    return obj


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=_unique_fields)


def read_rows(path):
    with Path(path).open(encoding="utf-8-sig") as stream:
        return [json.loads(line, object_pairs_hook=_unique_fields) for line in stream if line.strip()]


def canonical_hash(value):
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def write_json(path, value):
    with Path(path).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def unique_index(rows, field):
    index = {}
    for row in rows:
        key = row[field]
        if not isinstance(key, str) or not key or key in index:
            raise ValueError(f"Missing or repeated {field}: {key!r}")
        index[key] = row
    return index


def form_keys_sha256(items, keys):
    """Hash the complete protected key rows for the planned items in form order."""
    try:
        rows = [keys[item["item_id"]] for item in items]
    except KeyError as exc:
        raise ValueError(f"Missing scoring key: {exc}") from exc
    return canonical_hash(rows)


def select_items(root, subset):
    index = unique_index(read_rows(root / "items.jsonl"), "item_id")
    ids = read_json(root / "subsets.json")[subset]
    if not isinstance(ids, list) or not ids or len(set(ids)) != len(ids):
        raise ValueError("Expected a nonempty, unique subset")
    return [index[key] for key in ids]


def points(item):
    if "weight" in item and "points" in item and item["weight"] != item["points"]:
        raise ValueError("Conflicting registered weights")
    value = item.get("weight", item.get("points", 1))
    if type(value) is not int or value < 1:
        raise ValueError("Single-choice item points must be a positive integer")
    return value


def labels(item):
    if item.get("score_eligible", True) is not True:
        raise ValueError("Exclude unscorable items from the registered single-choice subset")
    if item.get("response_format", "single_choice") not in ("single_choice", "single_select"):
        raise ValueError("Register mixed or multi-select items separately")
    points(item)
    options = item["options"]
    expected = LETTERS[:len(options)]
    if len(options) not in range(2, 6) or set(options) != set(expected):
        raise ValueError(f"Expected 2–5 sequential options for {item['item_id']}")
    if any(not isinstance(text, str) or not text.strip() for text in options.values()):
        raise ValueError("Empty option")
    return expected


def option_orders(items, form, seed=20261210, rotation=0):
    """Each complete block puts every source position in every display position once."""
    if form not in ("original", "balanced") or type(rotation) is not int or rotation < 0:
        raise ValueError("Unknown form or invalid rotation")
    if form == "original" and rotation:
        raise ValueError("Original forms cannot be rotated")
    buckets = defaultdict(list)
    orders = {}
    for item in items:
        qid = item["item_id"]
        source = labels(item)
        locked = item["option_order_locked"]
        if type(locked) is not bool:
            raise ValueError(f"Expected boolean order lock in {qid}")
        orders[qid] = source
        if form == "balanced" and not locked:
            buckets[source].append(qid)
    for source, ids in buckets.items():
        size = len(source)
        ids.sort(key=lambda qid: canonical_hash([seed, "items", qid]))
        for start in range(0, len(ids), size):
            base = sorted(source, key=lambda letter: canonical_hash([seed, source, start, letter]))
            for shift, qid in enumerate(ids[start:start + size]):
                orders[qid] = "".join(base[(pos + shift + rotation) % size] for pos in range(size))
    return orders


# Approved row, field digest, and character slice. Source text stays local.
CONTEXT_SLICES = {
    "C004": (2011, '3406e62c32f4306705d6d0d79f850a4fa62b36d8', '1422f5544b69af32747feaf7d71521ced1f0ec0789974844edc988f4f96bf59c', 0, 0, -2),
    "C019": (2014, '6114b4378c3db8a901cb944f13989862f62b49ad', '07ca0f2754f25024910eac6dcf8cdd52f35713e756922f639999dee3cdb57d31', 0, 0, None),
    "C022": (2015, '174dbfd2ce2868ec5c0f4487c23510cc4055f9c8', '3accfc145db2755f5941b3de0a0bd16a7c0d2b986679a89c7828052efafe24f9', 0, 0, None),
    "C023": (2015, '174dbfd2ce2868ec5c0f4487c23510cc4055f9c8', '9f99adafaba07fda3a1d1039d4b7b53709343420a8985d1333534fa8a8fcfb0d', 0, 0, None),
    "C028": (2016, 'b4ba546ae19dc84e28e009f8cd0dc430aa53c9dd', 'd80403ce5e834ac8d167a7086a4429ce392c2c5a94189aa43ae9b0736582129b', 0, 7, None),
    "C055": (2019, '20e9b0a44bf7f0e5daf9007b61f1e512e36df1c1', 'e347e1afc1b5f0b0af4d37193b7085999fe17fec6328e68d40721ebd5e8a9f58', 0, 0, None),
    "C059": (2019, '20e9b0a44bf7f0e5daf9007b61f1e512e36df1c1', '12ebdcd0706d676827bef6e7188ffdd55114ed073fc8c9c27058bfa6129552b0', 0, 0, None),
    "C063": (2020, '466f88be22db869b33fe82671285b95be1cae3cc', '6c711bcf34be363e67ee357ad67c124e1d9835a2279447193401d209b0a0dacb', 0, 0, None),
    "C069": (2021, '3d33f0756b8e1949ad10e27b223928d678d33da8', 'b8408ee53f655e2a83e40d0177ad53fe55ed8cb73868c757021918ecae600bb7', 1, 0, 15),
    "C076": (2021, '3d33f0756b8e1949ad10e27b223928d678d33da8', '70852bea3f49da8f8b34de1c2b967f00b3fe1792be26fd29d3a64cb0d23957fc', 0, 0, None),
}


def shared_facts(case, policy):
    if policy not in ("neutral-facts", "chart-only"):
        raise ValueError("Unknown context policy")
    if policy == "chart-only" or case["case_id"] not in CONTEXT_SLICES:
        return []
    year, blob, digest, index, start, stop = CONTEXT_SLICES[case["case_id"]]
    if (case.get("year"), case.get("source_blob")) != (year, blob):
        return []  # Third-party cases may reuse an ID. Never copy their context by default.
    if canonical_hash(case.get("context")) != digest:
        raise ValueError(f"Previously reviewed source context changed in {case['case_id']}")
    return [case["context"][index][start:stop]]


def prepare(root, output, track, subset, form="original", seed=20261210, rotation=0,
            context_policy="neutral-facts", input_mode="chart", calendar_anchor="none"):
    from .charts import read_view
    root, output = Path(root), Path(output)
    if calendar_anchor not in ("none", "birth-year"):
        raise ValueError("Unknown calendar anchor")
    if input_mode not in ("chart", "question-only"):
        raise ValueError("Unknown input mode")
    if input_mode == "chart" and track not in ("bazi", "ziwei"):
        raise ValueError("Chart mode requires --track bazi or --track ziwei")
    if input_mode == "question-only" and track is not None:
        raise ValueError("Question-only forms have no chart track; omit --track")
    catalog = root / "track_references.json"
    if catalog.is_file():
        definition = read_json(catalog)["tracks"].get(subset)
        if input_mode == "chart" and definition and track not in definition["input_methods"]:
            raise ValueError(f"{track} is outside the registered methods for {subset}")
    items = select_items(root, subset)
    cases = unique_index(read_rows(root / "cases.jsonl"), "case_id")
    orders = option_orders(items, form, seed, rotation)
    by_case = defaultdict(list)
    for item in items:
        cid = item["case_id"]
        if not isinstance(cid, str) or re.fullmatch(r"[A-Za-z0-9_-]+", cid) is None:
            raise ValueError("Invalid case identifier")
        by_case[cid].append(item)
    tasks, source_tasks, packets, manifest_items = [], [], {}, []
    for cid, group in by_case.items():
        group.sort(key=lambda item: item["question_no"])
        if (len({x["year"] for x in group}) != 1
                or len({x["question_no"] for x in group}) != len(group)):
            raise ValueError(f"Ambiguous year or question order in {cid}")
        earlier = set()
        for item in group:
            if not set(item.get("depends_on_item_ids", [])) <= earlier:
                raise ValueError(f"Missing prerequisite within case {cid}: {item['item_id']}")
            earlier.add(item["item_id"])
        questions = []
        for item in group:
            qid = item["item_id"]
            source = labels(item)
            display_map = dict(zip(source, orders[qid]))
            options = {label: item["options"][origin] for label, origin in display_map.items()}
            questions.append(dict(item_id=qid, question=item["question"], options=options))
            manifest_items.append(dict(item_id=qid, case_id=cid, year=item["year"],
                                       official_group=item["official_group"],
                                       order_locked=item["option_order_locked"], points=points(item),
                                       display_to_option_id={label: f"{qid}.{origin}"
                                                             for label, origin in display_map.items()}))
            cluster = cases[cid].get("split_cluster", cid)
            if not isinstance(cluster, str) or not cluster:
                raise ValueError("Invalid dependence group")
            if cluster != cid:
                manifest_items[-1]["bootstrap_cluster"] = cluster
        facts = shared_facts(cases[cid], context_policy)
        task = dict(case_id=cid, reference_year=group[0]["year"], questions=questions)
        if facts:
            task["shared_context"] = facts
        source_tasks.append(dict(case_id=cid, year=group[0]["year"], shared_context=facts,
                                 questions=[(q["item_id"], q["question"], q["options"])
                                            for q in group]))
        if calendar_anchor == "birth-year":
            birth_year = cases[cid].get("profile", {}).get("birth", {}).get("year")
            if type(birth_year) is not int or not 1 <= birth_year <= 9999:
                raise ValueError(f"Cannot supply a source birth year for {cid}")
            task["birth_calendar_year"] = birth_year
            source_tasks[-1]["birth_calendar_year"] = birth_year
        tasks.append(task)
        if input_mode == "question-only":
            packets[cid] = task
        else:
            packets[cid] = dict(**task, track=track, chart=read_view(root / "charts", cid, track))
    manifest = dict(schema="mingli-paired-form/2", subset=subset, track=track or "question-only", form=form,
                    context_policy=context_policy, context_policy_version=1,
                    seed=seed, rotation=rotation, items=manifest_items,
                    source_questions_sha256=canonical_hash(source_tasks),
                    chart_sha256={cid: canonical_hash(p["chart"]) for cid, p in packets.items() if "chart" in p},
                    ordered_questions_sha256=canonical_hash(tasks),
                    packet_sha256={cid: canonical_hash(packet) for cid, packet in packets.items()})
    if calendar_anchor != "none":
        manifest["calendar_anchor"] = calendar_anchor
    if input_mode == "question-only":
        manifest["input_mode"] = input_mode
    manifest["form_id"] = canonical_hash(manifest)
    output.mkdir(parents=True, exist_ok=False)
    (output / "packets").mkdir()
    for cid, packet in packets.items():
        write_json(output / "packets" / f"{cid}.json", packet)
    write_json(output / "form.json", manifest)
    return manifest


def split_cases(root, subset, seed=20261210, dev_percent=20):
    """Assign whole split clusters to partitions with a seeded hash."""
    if not 0 <= dev_percent <= 100:
        raise ValueError("dev_percent must be in [0, 100]")
    root = Path(root)
    cases = unique_index(read_rows(root / "cases.jsonl"), "case_id")
    items = select_items(root, subset)
    groups = defaultdict(list)
    for item in items:
        cluster = cases[item["case_id"]]["split_cluster"]
        if not isinstance(cluster, str) or not cluster:
            raise ValueError("Missing verified split_cluster")
        groups[cluster].append(item["item_id"])
    # Stable assignment across subsets: threshold the cluster, not the chosen items.
    dev_groups = {g for g in groups if int(canonical_hash([seed, "dev", g]), 16) * 100
                  < dev_percent * (1 << 256)}
    dev_items = {qid for cluster in dev_groups for qid in groups[cluster]}
    return dict(subset=subset, seed=seed, target_dev_percent=dev_percent,
                split_clusters=len(groups), dev_clusters=len(dev_groups),
                dev=[i["item_id"] for i in items if i["item_id"] in dev_items],
                test=[i["item_id"] for i in items if i["item_id"] not in dev_items])


def register_source(items_path, label):
    """Freeze source-order IDs/weights for a separately supplied competition packet."""
    rows = read_rows(items_path)
    if not rows:
        raise ValueError("No registered items")
    unique_index(rows, "item_id")
    manifest_items = []
    order = defaultdict(list)
    for item in rows:
        qid, cid = item["item_id"], item["case_id"]
        letters = labels(item)
        number = item["question_no"]
        if type(number) is not int or number < 1 or (order[cid] and number <= order[cid][-1]):
            raise ValueError("Preserve distinct source question numbers within each case")
        order[cid].append(number)
        manifest_items.append(dict(item_id=qid, case_id=cid, year=item.get("year"),
                                   official_group=item.get("official_group", cid),
                                   order_locked=True, points=points(item),
                                   display_to_option_id={a: f"{qid}.{a}" for a in letters}))
    digest = canonical_hash(rows)
    manifest = dict(schema="mingli-paired-form/2", subset=label, track="source", form="original",
                    items=manifest_items, ordered_questions_sha256=digest,
                    source_questions_sha256=digest, chart_sha256={}, packet_sha256={},
                    context_policy="original-source-packet")
    manifest["form_id"] = canonical_hash(manifest)
    return manifest


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    register = commands.add_parser("register-source")
    register.add_argument("--items", required=True, type=Path)
    register.add_argument("--label", required=True)
    register.add_argument("--out", required=True, type=Path)
    for name in ("prepare", "split"):
        arg = commands.add_parser(name)
        arg.add_argument("--root", required=True, type=Path)
        arg.add_argument("--out", required=True, type=Path)
        arg.add_argument("--subset", default="champion100")
        arg.add_argument("--seed", default=20261210, type=int)
        if name == "prepare":
            arg.add_argument("--track", choices=("bazi", "ziwei"))
            arg.add_argument("--input-mode", choices=("chart", "question-only"), default="chart")
            arg.add_argument("--calendar-anchor", choices=("none", "birth-year"), default="none")
            arg.add_argument("--form", choices=("original", "balanced"), default="original")
            arg.add_argument("--rotation", default=0, type=int)
            arg.add_argument("--context-policy", choices=("neutral-facts", "chart-only"),
                             default="neutral-facts")
        else:
            arg.add_argument("--dev-percent", default=20, type=int)
    args = cli.parse_args(argv)
    if args.command == "register-source":
        write_json(args.out, register_source(args.items, args.label))
    elif args.command == "prepare":
        if args.input_mode == "chart" and not args.track:
            cli.error("Chart mode requires --track")
        if args.input_mode == "question-only" and args.track is not None:
            cli.error("Question-only diagnostics have no chart track; omit --track")
        form = prepare(args.root, args.out, args.track, args.subset, args.form, args.seed,
                       args.rotation, args.context_policy, args.input_mode, args.calendar_anchor)
        print(f"{len(form['items'])} items, {len(form['packet_sha256'])} cases. Form {form['form_id']}")
    else:
        write_json(args.out, split_cases(args.root, args.subset, args.seed, args.dev_percent))


if __name__ == "__main__":
    main()
