"""Publish coverage and comparable human scores without participant data."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mingli_paired.atlas_build import DATA, LOCK, write
from mingli_paired.atlas_eval import choose, gold, read_index
from mingli_paired.atlas_methods import METHODS, check
from mingli_paired.atlas_reference import (archive_baseline, archive_pairs, choice_baseline,
                                           contest_reference, contest_tables, human_panel)
from mingli_paired.views import canonical_hash, read_json, unique_index

CHART_KEYS = {
    "qizheng": "qizheng_moira", "paulus-seven-lots": "paulus_seven_lots",
    "biruni-firdaria": "biruni_firdaria", "tibetan_mewa": "tibetan_phugpa_mewa",
    "vimshottari": "jyotish_vimshottari",
}
BIRTH_TOPICS = {
    "cn.dading": ("大定数生辰法", "出生四柱", "杨向春《大定新编》卷一",
                  "https://www.shidianguji.com/book/CADAL02094342/chapter/1lb317l13h2y6"),
    "cn.yizhang": ("达摩一掌经", "当地出生时刻和性别，闰月单列", "《神机妙算达摩一掌经》",
                   "https://zh.wikisource.org/wiki/神機妙算達摩一掌經"),
    "cn.huangji": ("皇极经世纪年", "出生公历年", "《皇极经世》卷六上",
                   "https://zh.wikisource.org/wiki/皇極經世/卷六上"),
    "western.tropical": ("现代西洋热带黄道本命盘", "出生时地和民用时制", "西洋盘的来源与整宫约定",
                         "docs/natal-migration.md"),
}
EXCLUDED = {"east-asia:EA14", "south-asia:prasna", "south-asia:muhurta", "global:divination"}


def catalogue():
    inventory = read_json(DATA / "sources/coverage-review-index.json")["rows"]
    topics = {}
    associations = {"western": "western.tropical"}
    for entry in inventory:
        uid = entry["uid"]
        if entry["register"] not in {"east-asia", "global", "south-asia"} or uid in EXCLUDED:
            continue
        topics[uid] = {k: entry[k] for k in ("uid", "name", "kind", "region", "input", "aliases")}
        topics[uid]["references"] = list(dict.fromkeys(x["url"] for x in entry["sources"]))
        for name in entry["conditions"]:
            associations[CHART_KEYS.get(name, name)] = uid
    for uid, (name, required, title, url) in BIRTH_TOPICS.items():
        topics[uid] = dict(uid=uid, name=name, kind="method", input=required,
                           aliases=[], references=[url], source_title=title)
    groups = read_json(DATA / "sources/step-hk30-six-case-results.json")["groups"]
    views = {}
    for row in groups:
        key = CHART_KEYS.get(row["key"], row["key"])
        if key == "no_chart":
            views[key] = dict(name=row["name"], topic=None, role="no_chart")
        else:
            views[key] = dict(name=row["name"], topic=associations[key], role="original_input")
    for key, (name, topic, role) in METHODS.items():
        check(key not in views, "Duplicate condition")
        views[key] = dict(name=name, topic=topic, role=role)
    for key, info in views.items():
        if info["topic"]:
            topics[info["topic"]].setdefault("available_views", []).append(key)
    for row in topics.values():
        row.setdefault("available_views", [])
        check(row["references"], "Missing references")
    return list(topics.values()), views


def describe(panel_rows, answers, index):
    all_questions = [q for r in panel_rows for q in r["items"]]
    check(len(all_questions) == len(set(all_questions)), "Repeated originals")
    count = dict(cases=len(panel_rows), groups=len({r["group"] for r in panel_rows}),
                 items=len(all_questions), precision=dict(Counter(r["precision"] for r in panel_rows)))
    if panel_rows[0]["kind"] == "choice":
        maps = {q: {letter: letter for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:index[q]["option_count"]]}
                for q in all_questions}
        count["options"] = choice_baseline(maps, answers)
        count["locked_items"] = sum(index[q]["option_order_locked"] for q in all_questions)
        count["human"] = contest_reference(all_questions)
    else:
        baseline = archive_baseline()
        errors = [abs(baseline[q] - next(iter(answers[q]))) for q in all_questions]
        count["age_baseline"] = dict(exact=errors.count(0), mae=sum(errors) / len(errors))
        tasks = [dict(case=r["case_id"], group=r["group"], kind=r["kind"], precision=r["precision"],
                      evidence=r["birth_evidence"], common_sha256=r["common_sha256"]) for r in panel_rows]
        pairs = archive_pairs(tasks, 20261212)
        count["pairs"] = dict(count=len(pairs), sha256=canonical_hash(pairs))
        count["clock_evidence"] = dict(Counter(r["birth_evidence"] for r in panel_rows))
    return count


def publish(matrix, out):
    manifest, rows = read_index(matrix)
    answers = gold()
    topics, views = catalogue()
    index, _ = contest_tables()
    registered = set(views)
    actual = {name for r in rows for name in r["charts_sha256"]}
    check(actual <= registered and all(r["kind"] in {"choice", "age"} for r in rows), "Unknown material")
    panels = {}
    for panel in [*manifest["panels"], "champion_groups", "champion_any", "fate_whole"]:
        selected, _ = choose(rows, panel, ["no_chart"])
        details = describe(selected, answers, index)
        counts = {}
        for key in sorted(actual):
            available = [r for r in selected if key in r["charts_sha256"]]
            if not available:
                continue
            if panel.startswith("champion_"):
                available = human_panel(available, "group" if panel == "champion_groups" else "all")
            if available:
                counts[key] = dict(cases=len(available), items=sum(len(r["items"]) for r in available))
        if panel in manifest["panels"]:
            check(counts == manifest["panels"][panel]["views"], "View counts changed")
        panels[panel] = dict(**details, views=counts)
    public_rows = [dict(case=r["case_id"], cluster=r["group"], panels=r["scopes"], items=list(r["items"]),
                        precision=r["precision"], views=sorted(r["charts_sha256"]), omitted=r["excluded"],
                        split="dev" if int(canonical_hash(["fold", 20261212, r["group"]])[:12], 16) % 5 == 0 else "test")
                   for r in rows]
    unique_index(public_rows, "case")
    keys = {name: views[name] for name in sorted(actual)}
    summary = dict(schema="mingli-outcomes/1", role="practical", source_commit=read_json(LOCK)["revision"],
                   matrix_sha256=manifest["index_sha256"], distinct_items=manifest["distinct_items"],
                   cases=len(rows), groups=len({r["group"] for r in rows}), views=len(keys),
                   topics=len(topics), represented_topics=len({v["topic"] for v in keys.values()} - {None}),
                   inventory_sha256=canonical_hash(public_rows), panels=panels)
    out.mkdir(parents=True, exist_ok=False)
    write(out / "subjects.jsonl", public_rows, lines=True)
    write(out / "topics.json", topics)
    write(out / "views.json", keys)
    write(out / "summary.json", summary)
    return {k: v for k, v in summary.items() if k != "panels"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(publish(args.matrix, args.out))
