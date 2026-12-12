"""A runnable, minimized public form for recorded events. No calendar day or source identity."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile

from .atlas_build import DATA, LOCK, freeze, verify, write
from .atlas_eval import (check_packets, load_plan, read_strict, report, strict_json, write_papers)
from .atlas_methods import check
from .views import canonical_hash, unique_index


HOME = DATA / "atlas/open"
CONDITIONS = ["no_chart", "life_path_only"]
EDITION = "Decoz 分项约减法，保留主数11、22、33"
PAPERS = {"career": ("age", 58), "tour": ("rank", 64)}


def group_id(row):
    if row["kind"] == "rank":
        return "TDF-" + str(row["common"]["common_facts"]["比赛年"])
    # Two biographies with the same controls must stay in the same fold.
    return "CONTROL-" + canonical_hash(row["common"])[:18]


def validate(rows, paper):
    kind, n = PAPERS[paper]
    check(len(unique_index(rows, "case_id")) == n, "Unexpected public form size")
    fields = {"出生年", "性别"} if kind == "age" else {"出生年", "性别", "比赛年", "公布名次最大值"}
    for row in rows:
        check(set(row) == {"case_id", "kind", "common", "life_path"} and row["kind"] == kind,
              "Unregistered public field")
        check(set(row["common"]) == {"common_facts", "question", "response_format"},
              "Unexpected common fields")
        facts = row["common"]["common_facts"]
        check(set(facts) == fields and type(facts["出生年"]) is int
              and 1800 < facts["出生年"] < 2000 and facts["性别"] in ("男", "女"), "Unexpected public facts")
        if kind == "rank":
            check(type(facts["比赛年"]) is int and 17 <= facts["比赛年"] - facts["出生年"] <= 45
                  and type(facts["公布名次最大值"]) is int and facts["公布名次最大值"] > 10, "Bad race")
        check(type(row["life_path"]) is int and row["life_path"] in (*range(1, 10), 11, 22, 33),
              "Invalid birth number")


def expand(rows, paper):
    validate(rows, paper)
    for row in rows:
        cid, kind = row["case_id"], row["kind"]
        facts = row["common"]["common_facts"]
        chart = {"方法": EDITION, "生命路径数": row["life_path"]}
        meta = {"number": "1", "coordinate": paper}
        if kind == "rank":
            meta["maximum"] = facts["公布名次最大值"]
        yield dict(case_id=cid, kind=kind, scopes=["open_" + paper], group=group_id(row),
                   precision="year_with_or_without_number", birth_evidence="public_projection",
                   source_year=facts.get("比赛年"), items={cid: meta}, common=row["common"],
                   charts={"no_chart": None, "life_path_only": chart}, excluded={},
                   source_digest=canonical_hash(row))


def read_public(paper):
    verify(DATA, read_strict(LOCK)["open"])
    rows = [strict_json(s) for s in (HOME / (paper + ".jsonl")).read_text("utf8").splitlines()]
    meta = read_strict(HOME / "manifest.json")["papers"][paper]
    check(canonical_hash(rows) == meta["inputs_sha256"], "Wrong public input digest")
    return rows


def distinct_controls(rows, seed):
    """Select one person per identical control prompt, without using charts or outcomes."""
    eligible = {}
    for row in rows:
        key = canonical_hash(row["common"])
        eligible.setdefault(key, []).append(row["case_id"])
    chosen = {min(ids, key=lambda cid: canonical_hash(["distinct-control", seed, cid]))
              for ids in eligible.values()}
    return [row for row in rows if row["case_id"] in chosen]


def prepare(paper, dest, split="all", seed=20261212, *, one_per_control=False, disjoint_events=False):
    rows = read_public(paper)
    full = list(expand(rows, paper))
    retained = {r["case_id"] for r in rows}
    if one_per_control:
        retained = {r["case_id"] for r in distinct_controls(rows, seed)}
    if disjoint_events:
        strict = read_strict(HOME / "event-holdout.json")
        check(paper == "career" and split == "test" and seed == strict["seed"],
              "Use --paper career --split test with the registered event holdout")
        retained.intersection_update(strict["strict_case_ids"])
        check(len(retained) == (22 if one_per_control else 24), "Unexpected calendar holdout size")
    selected = [r for r in full if r["case_id"] in retained]
    with tempfile.TemporaryDirectory() as folder:
        matrix = Path(folder) / "private"
        name = "open_" + paper
        freeze(selected, matrix, expected={name: len(selected)})
        commitment = write_papers(matrix, dest, name, CONDITIONS, split=split, seed=seed)
    if disjoint_events:
        check(commitment["cases"] == len(retained), "A development case slipped into the calendar holdout")
    if one_per_control or disjoint_events:
        filters = [kind for kind, used in (("distinct-control", one_per_control),
                   ("disjoint-events", disjoint_events)) if used]
        write(dest / "organizer" / "selection.json", dict(
            rule="+".join(filters), seed=seed, before_split=len(rows), retained_before_split=len(selected),
            excluded_before_split=sorted(r["case_id"] for r in rows if r["case_id"] not in retained),
            full_inputs_sha256=canonical_hash(rows), plan_sha256=commitment["plan_sha256"]))
    return commitment


def baseline(bundle, out):
    plan = load_plan(bundle)
    check(plan["panel"] in {"open_career", "open_tour"} and plan["tracks"] == CONDITIONS, "Unexpected paper")
    check_packets(bundle, plan)
    # Frozen medians from 13 separate calibration biographies only.
    predictions = read_strict(HOME / "manifest.json")["calibration"]
    replies = []
    for task in plan["units"]:
        data = read_strict(bundle / "participant" / (task["unit"] + ".json"))["user"]
        if task["kind"] == "rank":
            values = {"rank": (data["common_facts"]["公布名次最大值"] + 1) // 2}
        else:
            event = "nobel" if "诺贝尔奖" in data["question"] else "senate"
            check(event == "nobel" or "参议院" in data["question"], "Unexpected career event")
            values = {"age": predictions[event]["median_low"]}
        replies.append(dict(unit=task["unit"], payload_sha256=task["payload_sha256"],
                            output=json.dumps(values, separators=(",", ":"))))
    scores, details = report(plan, replies)
    out.mkdir(parents=True, exist_ok=False)
    write(out / "responses.jsonl", replies, lines=True)
    write(out / "summary.json", scores)
    write(out / "items.jsonl", details, lines=True)
    return dict(role="offline_control", conditions=scores["conditions"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    prep = sub.add_parser("prepare")
    prep.add_argument("--paper", choices=PAPERS, required=True)
    prep.add_argument("--split", choices=["dev", "test", "all"], default="all")
    prep.add_argument("--one-per-control", action="store_true", help="One subject per distinct no-chart prompt")
    prep.add_argument("--disjoint-events", action="store_true", help="Exclude shared event dates and control profiles")
    prep.add_argument("--out", type=Path, required=True)
    ctrl = sub.add_parser("baseline")
    ctrl.add_argument("--bundle", type=Path, required=True)
    ctrl.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    if args.action == "prepare":
        output = prepare(args.paper, args.out, args.split, one_per_control=args.one_per_control,
                         disjoint_events=args.disjoint_events)
    else:
        output = baseline(args.bundle, args.out)
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
