"""Compare completed official and published BaziQA attempts on the frozen cross-case groups."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
SOURCE = RAW / "model-runs/answers.jsonl"
REFERENCE = RAW / "baziqa/champion100_gpt6_bazi_thick.csv"
PROTOCOL = ROOT / "data/protocols/joint-guessing.json"
OUTPUT = ROOT / "data/sources/champion100-group-results.json"


def grouped_hits(choices, groups, accepted):
    invalid_ids = choices.keys() - accepted.keys()
    if invalid_ids:
        raise ValueError(f"Unknown question IDs: {invalid_ids}")
    correct = {qid for qid, option in choices.items() if option in accepted[qid]}
    complete_groups, successful_groups = [], []
    for group in groups:
        members = set(group["item_ids"])
        if members <= choices.keys():
            complete_groups.append(group["group_id"])
            if members <= correct:
                successful_groups.append(group["group_id"])
    return {"answered": len(choices), "correct": len(correct), "groups_answered": len(complete_groups),
            "groups_all_correct": len(successful_groups), "successful_group_ids": successful_groups}


def results():
    with REFERENCE.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    accepted = {r["item_id"]: set(r["accepted_options"].split("|")) for r in rows}
    cases = {r["item_id"]: r["case_id"] for r in rows}
    track = json.loads(PROTOCOL.read_bytes())["subsets"]["human_paired100"]
    groups = track["groups"]
    members = [q for group in groups for q in group["item_ids"]]
    if len(members) != 100 or len(groups) != 49 or set(members) != accepted.keys():
        raise ValueError("The original 100 items must form 49 non-overlapping groups")
    if any(len({cases[q] for q in group["item_ids"]}) != len(group["item_ids"]) for group in groups):
        raise ValueError("Each group must pair questions from different people")
    phases = defaultdict(lambda: {"first": {}, "technical_makeup_v1": {}})
    assigned = defaultdict(set)
    for line in SOURCE.read_bytes().splitlines():
        row = json.loads(line)
        if row["suite"] != "champion100" or row["host"] != "official_api":
            continue
        arm = (row["model"], row["effort"], row["condition"])
        phase, qid = row["phase"], row["question_id"]
        if (phase, qid) in assigned[arm] or row["case_id"] != cases[qid]:
            raise ValueError("Case mismatch or duplicate attempt")
        assigned[arm].add((phase, qid))
        if row["status"] == "answered":
            choice = row["choice"]
            hit = choice in accepted[qid]
            if row["hit"] is not None and row["hit"] != hit:
                raise ValueError(f"Frozen source disagrees with published hit on {qid}")
            phases[arm][phase][qid] = choice
    comparisons = []
    for (model, effort, condition), records in sorted(phases.items()):
        first, makeup = records["first"], records["technical_makeup_v1"]
        if first.keys() & makeup.keys() or first.keys() | makeup.keys() != accepted.keys():
            raise ValueError("A supplement would replace an answer or leave a gap")
        comparisons.append({"model": model, "effort": effort, "condition": condition,
                            "first": grouped_hits(first, groups, accepted),
                            "including_makeup": grouped_hits(first | makeup, groups, accepted)})
    if len(comparisons) != 8:
        raise ValueError("Expected the eight completed official API conditions")
    published = [grouped_hits({r["item_id"]: r[f"gpt6_bazi_thick_run{run}"] for r in rows}, groups, accepted)
                 for run in range(1, 4)]
    sources = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
               for p in (SOURCE, REFERENCE, PROTOCOL)}
    return {"schema": "mingli-champion100-group-results/1", "subset": "human_paired100",
            "total_groups": len(groups), "mean_guess_probability": track["mean_chance"],
            "inputs_sha256": sources, "official_api": comparisons, "published_baziqa_gpt6_thick": published}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = json.dumps(results(), ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != content:
            raise SystemExit("Published data differs from the frozen-group calculation.")
    else:
        OUTPUT.write_text(content, encoding="utf-8", newline="\n")
