"""Build a private, blinded panel from owner snapshots and a separate anonymous audit table."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

from mingli_paired import atlas_india as india
from mingli_paired.atlas_build import DATA, freeze, load_companion, write
from mingli_paired.atlas_methods import check
from mingli_paired.views import canonical_hash, read_json, read_rows, unique_index


def public_entry(row):
    n = row["number"]
    if n in india.HEALTH:
        role = "historical_medical_reference_only"
    elif n == 4:
        role = "open_event"
    elif n == 22:
        role = "coordinate_conflict"
    else:
        role = "primary"
    return dict(item_id=f"ASTRO-IN-{n:02d}", number=n, role=role, topic=row["topic"],
                **row["participation"], sources=row["sources"],
                original_key=row["original_key"], hindi_result_match=row["verified_second_language"],
                evidence_sha256=india.evidence_fingerprint(row))


def source_stats(rows, root, original):
    evidence = [public_entry(r) for r in rows]
    check(len(unique_index(evidence, "item_id")) == 27 and
          {e["number"] for e in evidence} == set(range(1, 28)), "Missing contest")
    primary = [e for e in evidence if e["role"] == "primary"]
    check(len(primary) == 19 and sum(e["participants"] for e in primary) == 470, "Main round accounting")
    info = dict(schema="astrosage-contest/1", directory=india.source(root, "sageindex", india.ROOT_URL),
                hall=india.source(root, "sagehall", india.HALL),
                rounds=len(evidence), participation_entries=sum(e["participants"] for e in evidence),
                roles=dict(Counter(r["role"] for r in evidence)), official_options=len(evidence)-1,
                participant_accuracy_available=False, eligible_champion_denominators=0,
                original_key_counts_main=dict(Counter(e["original_key"] for e in primary)),
                hindi_result_matches=sum(e["hindi_result_match"] for e in evidence),
                evidence_sha256=canonical_hash(evidence))
    if original:
        eligible = [e for e in rows if "comparison" in e]
        check(len(eligible) == 21 and all(not e["comparison"]["sign_change"] and
              e["comparison"]["asc_d9_match"] for e in eligible), "Reconstruction disagrees with print")
        info["chart_review"] = dict(charts=len(eligible), position_signs=sum(
            len(e["comparison"]["absolute_arcsec"]) for e in eligible), navamsa_ascendants=len(eligible),
            max_abs_arcsec=max(e["comparison"]["max_absolute_arcsec"] for e in eligible),
            chart_readings_sha256=canonical_hash({str(e["number"]):e["original"] for e in eligible}))
        q22 = next(r for r in eligible if r["number"] == 22)
        compare = india.compare_chart(india.reconstruct(q22["birth"], latitude=23+16/60)["jyotish"], q22["original"])
        info["latitude_sensitivity"] = dict(round=22, recorded="25°16′ N", diagnostic_point="23°16′ N",
            asc_error_original_arcsec=q22["comparison"]["absolute_arcsec"]["上升点"],
            asc_error_diagnostic_arcsec=compare["absolute_arcsec"]["上升点"],
            change_d1=compare["sign_change"], diagnostic_is_corrected_birthplace=False)
    return info, evidence


def event_pack(row, panels, dest):
    # Original answers kept in the organizer area. A named winner can be partially
    # correct and still fail strict date/sex equality.
    n = row["number"]
    text = india.page_text(dest["snapshot"] / "sage4.html")
    check(n == 4 and "1992-Aug-15" in text and "The first child is baby boy" in text, "Winning entry drift")
    tasks, files = [], []
    stem = dict(reference_year=2013, gender=row["birth"]["gender"], country="印度",
                birth_calendar_year=int(row["birth"]["local"][:4]),
                question="她的第一个孩子出生在哪一天？按揭晓记录，孩子的性别是什么？")
    for track, chart in panels.items():
        body = dict(system="只用卷内资料，不得检索或识别人物。只交一个 JSON 对象。date 填公历 YYYY-MM-DD，"
                          "sex 填 male 或 female。任一项弃答填 X。", user=dict(stem, chart=chart))
        sha = canonical_hash(body)
        tasks.append(dict(unit=sha[:24], track=track, payload_sha256=sha))
        files.append((sha[:24], body))
    unique_index(tasks, "unit")
    winner = {"date":"1992-08-15", "sex":"male"}
    original = india.birth_event(json.dumps(winner))
    check(original["year"] and not original["sex"] and original["abs_days"] == 26, "Event scorer mismatch")
    root = dest["out"] / "open-event"
    for key, value in files:
        write(root / "participant" / (key+".json"), value)
    write(root / "organizer" / "plan.json", tasks)
    write(root / "organizer" / "winner.json", dict(submitted=winner, result=original))
    write(root / "commitment.json", dict(plan_sha256=canonical_hash(tasks), cases=1, prompts=len(files)))
    return original


def build(args):
    check(not args.out.exists(), "Use a fresh private output")
    check(not args.out.resolve().is_relative_to(DATA.parent.resolve()), "Keep exact birth data outside the public repo")
    companion = load_companion(args.companion)
    rows = list(india.records(args.snapshot, args.readings))
    stats, sources = source_stats(rows, args.snapshot, args.readings is not None)
    # Key publication is a separate, offline operation. A rebuild may accept
    # changing page furniture but cannot silently alter an extracted test case.
    locked = DATA / "atlas/india/rounds.jsonl"
    if locked.is_file():
        prior = unique_index(read_rows(locked), "item_id")
        for record in sources:
            old = prior[record["item_id"]]
            check(record["evidence_sha256"] == old["evidence_sha256"], "Source facts changed")
            if args.readings:
                for k in ("diagram_1", "diagram_2"):
                    check(record["sources"][k]["sha256"] == old["sources"][k]["sha256"], "Diagram changed")
        if args.readings:
            frozen = read_json(locked.parent / "summary.json")
            check(frozen["chart_review"]["chart_readings_sha256"] == stats["chart_review"]["chart_readings_sha256"],
                  "Chart transcription differs from the reviewed version")
    observed, entries, chinese = set(), [], set()
    write(args.out / "organizer" / "sources.jsonl", rows, lines=True)
    for row in rows:
        if row["number"] in india.HEALTH:
            continue
        moment = row["birth"]["local"]
        check(moment not in observed, "Potential duplicate clock")
        observed.add(moment)
        charts, unavailable = india.case_views(row, companion, args.node_dir)
        stamp = tuple(charts["bazi"]["四柱"].values())
        check(stamp not in chinese, "Shared pillars, resolve before splitting")
        chinese.add(stamp)
        if row["number"] == 4:
            stats["event_winning_entry"] = event_pack(row, charts, vars(args))
        else:
            entries.append(india.contest_case(row, charts, unavailable))
    manifest = freeze(entries, args.out / "matrix", expected={"india_original20":20, "india_clean19":19})
    check(set(manifest["panels"]) == {"india_original20", "india_clean19"}, "Incomplete output")
    stats["unique_recorded_clocks"] = len(observed)
    stats["unique_four_pillars"] = len(chinese)
    stats["view_availability"] = manifest["panels"]["india_clean19"]["views"]
    write(args.out / "deidentified" / "rounds.jsonl", sources, lines=True)
    write(args.out / "deidentified" / "summary.json", stats)
    return {k: v for k, v in stats.items() if k in {"roles", "hindi_result_matches", "participation_entries",
            "unique_recorded_clocks", "chart_review", "original_key_counts_main"}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("snapshot", "companion", "node-dir", "out"):
        parser.add_argument("--" + field, type=Path, required=True)
    parser.add_argument("--readings", type=Path, help="Private D1/D9 transcription. Omit to build calculated views only.")
    print(json.dumps(build(parser.parse_args()), ensure_ascii=False))
