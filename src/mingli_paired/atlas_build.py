"""Build comparable, answer-free views from frozen contest and archival material."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from types import SimpleNamespace

from .atlas_methods import (CIVIL_METHODS, DATE_METHODS, METHODS, PILLAR_METHODS,
                            SKY_METHODS, NotApplicable, check, projection)
from .charts import read_view
from .views import canonical_hash, read_json, read_rows, shared_facts, unique_index

DATA = Path(__file__).resolve().parents[2] / "data"
LOCK = DATA / "atlas/sources.lock.json"
HK_CASES = ("C011", "C012", "C086", "C092", "C110", "C111")
ARCHIVE_INPUTS = {
    "no_chart": "archive-integers-v1.1/participant/no_chart",
    "western": "archive-integers-v1.1/participant/western",
    "jyotish": "archive-integers-v1.1/participant/jyotish",
    "bazi": "archive-chinese-v1.1/participant/bazi",
    "ziwei": "archive-chinese-v1.1/participant/ziwei",
    "mahabote": "archive-southeast-v1.1/participant/mahabote",
    "pawukon": "archive-southeast-v1.1/participant/pawukon",
    "weton": "archive-southeast-v1.1/participant/weton",
    "dangsaju": "archive-dangsaju-maya-v1.1/participant/dangsaju",
    "maya": "archive-dangsaju-maya-v1.1/participant/maya_calendar",
    "human_design": "human-design-v1/archive/participant",
    "qizheng_moira": "archive-qizheng-v1.1/participant",
    "paulus_seven_lots": "paulus-seven-lots-v1/archive/participant/paulus_seven_lots",
    "biruni_firdaria": "biruni-firdaria-v1/archive/participant/biruni_firdaria",
    **{m: f"modern-birth-methods-v1/archive/participant/{m}"
       for m in ("modern_life_path", "modern_cardology", "modern_ladini")},
}


def normalized_digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def write(path, value, *, lines=False):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("x", encoding="utf-8", newline="\n") as out:
        if lines:
            for row in value:
                out.write(json.dumps(row, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n")
        else:
            json.dump(value, out, ensure_ascii=False, indent=2, allow_nan=False)
            out.write("\n")


def verify(root, hashes):
    for name, expected in hashes.items():
        check(normalized_digest(root / name) == expected, f"Source drift in {name}")


def load_companion(directory):
    """Use only the pinned public distribution. The absolute directory is supplied by its owner."""
    root = Path(directory).resolve()
    verify(root, read_json(LOCK)["files_sha256_lf"])
    sys.path.insert(0, str(root))
    from birth_support import adapter
    from birth_support.core import calendar
    from method_support import indic_next
    for mod in (adapter, calendar, indic_next):
        check(Path(mod.__file__).resolve().is_relative_to(root), "Unexpected companion module")
    return SimpleNamespace(chart=adapter.chart, calendar=calendar.civil_calendar, indic=indic_next.build)


def indexed(path):
    return unique_index(read_rows(path), "item_id")


def matches_legacy(packet, common):
    plain = {k: v for k, v in packet.items() if k != "chart"}
    check(plain == common, "Additional condition changed case, question, order or options")
    check(all(list(a["options"]) == list(b["options"])
              for a, b in zip(plain["questions"], common["questions"])), "Option order changed")


def hk_sources(root, cid, common, *, with_legacy, natal_dir):
    """Return input charts only; keep the original chart and the blinded identifiers separate."""
    path = natal_dir / "forms"
    handoff = read_json(natal_dir / "handoff.json")["cases"][cid]
    found = {}
    for name in ("western", "jyotish", "bazi", "ziwei", "no_chart"):
        packet = read_json(path / name / "packets" / f"{cid}.json")
        check(packet.pop("case_id") == cid, "Wrong Hong Kong case")
        check([q["item_id"] for q in packet["questions"]] == handoff["item_ids"], "Wrong questions")
        for j, q in enumerate(packet["questions"], 1):
            q["item_id"] = str(j)
        matches_legacy(packet, common)
        check(canonical_hash(packet["chart"]) == handoff["charts_sha256"][name], "Chart digest changed")
        found[name] = packet["chart"]
    if not with_legacy:
        return found
    migration = root / "migration"
    extras = {
        "step-natal-v1/inputs": ("dangsaju", "maya"),
        "south-asia/official-step/inputs": ("mahabote", "pawukon", "weton"),
        "birth_systems/packets": ("paulus_seven_lots", "biruni_firdaria", "qizheng_moira",
                                   "kyusei_kigaku", "sukuyo_honmei", "human_design"),
        "birth_systems/step_methods/forms": ("tibetan_phugpa_mewa", "jyotish_vimshottari",
                                            "modern_life_path", "modern_cardology", "modern_ladini"),
    }
    for directory, methods in extras.items():
        for name in methods:
            packet = read_json(migration / directory / name / f"{cid}.json")
            if "messages" in packet:
                packet = json.loads(packet["messages"][1]["content"])
            matches_legacy(packet, common)
            check(isinstance(packet.get("chart"), dict) and packet["chart"], "Missing legacy input")
            found[name] = packet["chart"]
    return found


def contest_sources(root, companion, *, with_legacy=False, natal_dir=None, no_sky=False):
    verify(root, read_json(LOCK)["base"])
    scope = read_json(DATA / "indices/subsets.json")
    cases = unique_index(read_rows(root / "cases.jsonl"), "case_id")
    items = indexed(root / "items.jsonl")
    by_case = defaultdict(list)
    for qid in scope["paired_quality"]:
        item = items[qid]
        check(item["answer_source"] == "official" and not item["paired_issues"], "Scope mismatch")
        by_case[item["case_id"]].append(item)
    exact_ids = set(scope["paired_quality_exact_clock"])
    anchor = read_json(DATA / "sources/step-hk30-six-case-results.json")["case_questions"]
    check(len(by_case) == 68 and len(exact_ids) == 105 and tuple(anchor) == HK_CASES,
          "Incorrect reference input")
    natal_dir = natal_dir or root / "natal-migration-v1"
    for cid, group in sorted(by_case.items()):
        case = cases[cid]
        birth = case["profile"]["birth"]
        gender = case["profile"]["gender"]
        raw_date = date(*(birth[k] for k in ("year", "month", "day")))
        group.sort(key=lambda row: row["question_no"])
        shown = []
        prior = {}
        for i, item in enumerate(group, 1):
            check(set(item["depends_on_item_ids"]) <= prior.keys(), "Dangling prerequisite")
            qid = item["item_id"]
            prior[qid] = dict(number=str(i), locked=item["option_order_locked"],
                              dependencies=item["depends_on_item_ids"],
                              coordinate=item["source_coordinate"])
            shown.append(dict(item_id=str(i), question=item["question"], options=item["options"]))
        common = dict(reference_year=case["year"], birth_calendar_year=birth["year"], gender=gender,
                      shared_context=shared_facts(case, "neutral-facts"), questions=shown)
        charts = {m: read_view(root / "charts", cid, m) for m in ("bazi", "ziwei")}
        charts["no_chart"] = None
        methods = PILLAR_METHODS + DATE_METHODS + CIVIL_METHODS
        if cid in anchor and not no_sky:
            check(list(prior) == anchor[cid], "Reference question set has changed")
            original = hk_sources(root, cid, common, with_legacy=with_legacy, natal_dir=natal_dir)
            for m in charts:
                check(charts[m] == original[m], f"Mismatch between two frozen {m} views for {cid}")
            charts.update(original)
            methods += SKY_METHODS
        # No context, question, target or score is passed to any calculator.
        inputs = dict(bazi=charts["bazi"], birth=birth, date=raw_date, year=birth["year"], gender=gender)
        if "jyotish" in charts:
            inputs.update(jyotish=charts["jyotish"], western=charts["western"])
        excluded = extend(cid, inputs, methods, charts, companion)
        scopes = ["quality308"]
        if set(prior) <= exact_ids:
            scopes.append("clock105")
        else:
            check(not set(prior) & exact_ids, "Partial clock group")
        if cid in anchor:
            scopes.append("hk30")
        yield dict(case_id=cid, kind="choice", group=case["split_cluster"], scopes=scopes, items=prior,
                   source_year=case["year"], common=common, charts=charts, excluded=excluded,
                   precision="branch" if birth["approximate"] else "civil_minute",
                   source_digest=case["source_blob"])


def extend(cid, inputs, methods, charts, companion):
    excluded = {}
    for method in methods:
        check(method not in charts, "Duplicate chart condition")
        try:
            charts[method] = projection(cid, method, inputs, companion)
        except NotApplicable as exc:
            excluded[method] = str(exc)
    return excluded


def archive_sources(root, companion):
    base = root / "archive-integers-v1.1"
    verify(base, read_json(LOCK)["archive"])
    views = {k: indexed(root / folder / "questions.jsonl") for k, folder in ARCHIVE_INPUTS.items()}
    truth = indexed(base / "judge/key.jsonl")
    evidence = indexed(base / "judge/evidence.jsonl")
    control = views["no_chart"]
    check(len(control) == 305 and truth.keys() == control.keys() == evidence.keys(), "Archive drift")
    verified = {row["item_id"] for row in read_json(DATA / "birth-registers/records.json")["records"]}
    subjects = {r["ogid"] for r in read_rows(base / "judge/calibration.jsonl")}
    check(len(subjects) == 128, "Repeated calibration identity")
    for method, records in views.items():
        check(set(records) <= set(control), "Unmatched archive case")
        check(len(records) == (249 if method == "qizheng_moira" else 305), "Unexpected archive size")
    for cid, row in control.items():
        data = evidence[cid]
        identity = data["record"]["ogid"]
        check(identity not in subjects, "Person repeated or present in calibration")
        subjects.add(identity)
        clock = data["clock_validation"]
        check(clock["clock_supported"] is True, "Unverified clock basis")
        raw_date = date.fromisoformat(clock["local_clock"][:10])
        check(raw_date.year == row["common_facts"]["出生年"], "Mismatched birth year")
        check(set(row) == {"question", "common_facts", "response_format", "item_id"}
              and row["response_format"] == "integer", "Unexpected archive fields")
        common = {k: row[k] for k in ("common_facts", "question", "response_format")}
        charts = {}
        for method, records in views.items():
            if cid not in records:
                continue
            packet = dict(records[cid])
            charts[method] = packet.pop("chart", None)
            check(packet == row, f"Different facts in {method} for {cid}")
            check((charts[method] is None) == (method == "no_chart"), "Missing archive chart")
        # No forced conversion of French civil time to Chinese UTC+8. These projections use
        # only existing local-clock pillars, the recorded civil date, or the frozen sky chart.
        info = dict(bazi=charts["bazi"], western=charts["western"], jyotish=charts["jyotish"],
                    gender={"男": "male", "女": "female"}[common["common_facts"]["性别"]],
                    year=raw_date.year, date=raw_date)
        excluded = extend(cid, info, PILLAR_METHODS + SKY_METHODS + DATE_METHODS, charts, companion)
        if "qizheng_moira" not in charts:
            excluded["qizheng_moira"] = "not_in_frozen_249"
        event = truth[cid]["stratum"]
        scopes = ["archive305", "lifespan205" if event == "completed_age_at_death" else "career100"]
        grade = truth[cid]["ogd_birth_grade"]
        support = "page_checked" if cid in verified else "linked" if grade == 2 else "unchecked_page"
        yield dict(case_id=cid, kind="age", group=cid, scopes=scopes, common=common, charts=charts,
                   excluded=excluded, items={cid: {"number": "1", "coordinate": event}},
                   precision=clock["record_minute_class"], birth_evidence=support,
                   source_digest=canonical_hash(data))


def freeze(records, destination, *, expected=None):
    destination.mkdir(exist_ok=False, parents=True)
    rows = []
    seen = set()
    seen_items = set()
    for row in records:
        cid = row["case_id"]
        check(cid not in seen and not seen_items.intersection(row["items"]), "Duplicate original")
        seen.add(cid)
        seen_items.update(row["items"])
        check(row["charts"]["no_chart"] is None, "Invalid control")
        write(destination / "private" / f"{cid}.json", row)
        rows.append({k: v for k, v in row.items() if k not in ("common", "charts", "source_digest")} |
                    dict(common_sha256=canonical_hash(row["common"]),
                         charts_sha256={k: canonical_hash(v) for k, v in sorted(row["charts"].items())},
                         source_packet_sha256=canonical_hash(row)))
    counts = {}
    for scope in sorted({x for r in rows for x in r["scopes"]}):
        chosen = [r for r in rows if scope in r["scopes"]]
        availability = {}
        for name in sorted({k for r in chosen for k in r["charts_sha256"]}):
            eligible = [r for r in chosen if name in r["charts_sha256"]]
            availability[name] = dict(cases=len(eligible), items=sum(len(r["items"]) for r in eligible))
        counts[scope] = dict(cases=len(chosen), groups=len({r["group"] for r in chosen}),
                             items=sum(len(r["items"]) for r in chosen), views=availability)
    if expected is None:
        expected = dict(quality308=308, clock105=105, hk30=30, archive305=305, career100=100, lifespan205=205)
    check(counts and set(counts) <= set(expected), "Unexpected panels")
    check(all(v["items"] == expected[k] for k, v in counts.items()), "Wrong denominator")
    manifest = dict(schema="mingli-atlas/1", reference_version="0.2.0",
                    index_sha256=canonical_hash(rows), distinct_items=len(seen_items),
                    distinct_cases=len(seen), panels=counts,
                    exclusions=dict(Counter(v for r in rows for v in r["excluded"].values())))
    write(destination / "index.jsonl", rows, lines=True)
    write(destination / "manifest.json", manifest)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--companion", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--natal", type=Path)
    parser.add_argument("--no-sky", action="store_true", help="Use only the rebuilt Hong Kong base")
    parser.add_argument("--legacy-hk", action="store_true", help="Add the 16 original local Hong Kong views")
    parser.add_argument("--archives", action="store_true", help="Include the private v1.1 archive release")
    args = parser.parse_args()
    if args.no_sky and args.legacy_hk:
        parser.error("--legacy-hk needs the frozen sky inputs")
    engine = load_companion(args.companion)

    def records():
        yield from contest_sources(args.root, engine, with_legacy=args.legacy_hk,
                                   natal_dir=args.natal, no_sky=args.no_sky)
        if args.archives:
            yield from archive_sources(args.root, engine)
    summary = freeze(records(), args.out)
    print(json.dumps({k: (v["cases"], v["items"], len(v["views"])) for k, v in summary["panels"].items()}))


if __name__ == "__main__":
    main()
