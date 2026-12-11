"""Measure answer-position baselines on the public, original-order champion paper."""

import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
KEY = ROOT / "data/raw/baziqa/champion100_gpt6_bazi_thick.csv"
CATALOG = ROOT / "data/indices/items.jsonl"
SOURCE_KEYS = ROOT / "data/raw/baziqa/reference_options.jsonl"
HUMAN = ROOT / "data/human/editions.csv"
ANSWERS = ROOT / "data/raw/model-runs/answers.jsonl"
PROTOCOL = ROOT / "data/protocols/joint-guessing.json"
OUTPUT = ROOT / "data/sources/champion100-position-baselines.json"


def read_rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines() if line.strip()]


def position_counts(items, counts, accepted):
    trials = list(items)
    chance = sum(Fraction(len(accepted[q]), counts[q]) for q in trials)
    letters = "ABCDE"
    return {
        "items": len(trials),
        "by_option_count": dict(sorted(Counter(counts[q] for q in trials).items())),
        "eligible_for_letter": {c: sum(c in letters[:counts[q]] for q in trials) for c in letters},
        "letter_accepted": {c: sum(c in accepted[q] for q in trials) for c in letters},
        "always_choose_last_correct": sum(letters[counts[q] - 1] in accepted[q] for q in trials),
        "expected_uniform_hits": str(chance),
    }


def versus_b(choices, accepted, catalog):
    models = {q for q, choice in choices.items() if choice in accepted[q]}
    baseline = {q for q in choices if "B" in accepted[q]}
    both = models & baseline
    blocks = defaultdict(list)
    for q in choices:
        blocks[(catalog[q]["case_id"], catalog[q]["option_count"])].append(q)
    # Randomly reassign the submitted letters among answered questions of the same
    # person and menu size. By linearity this expectation needs no simulation.
    shuffled_hits = sum(
        Fraction(sum(choices[a] in accepted[b] for a in ids for b in ids), len(ids))
        for ids in blocks.values()
    )
    return {
        "valid": len(choices), "correct": len(models),
        "choice_counts": dict(sorted(Counter(choices.values()).items())),
        "constant_B_correct_on_same_items": len(baseline),
        "both_correct": len(both), "model_only": len(models - baseline),
        "constant_B_only": len(baseline - models),
        "neither_correct": len(choices) - len(models | baseline),
        "expected_hits_reassigning_own_letters_within_case_and_option_count": str(shuffled_hits),
    }


def build():
    with KEY.open(encoding="utf-8", newline="") as file:
        records = list(csv.DictReader(file))
    accepted = {r["item_id"]: set(r["accepted_options"].split("|")) for r in records}
    catalog = {r["item_id"]: r for r in read_rows(CATALOG)}
    counts = {q: catalog[q]["option_count"] for q in accepted}
    assert len(records) == len(accepted) == 100
    assert all(accepted[q] and accepted[q] <= set("ABCDE"[:counts[q]]) for q in accepted)
    assert all(catalog[q]["champion100"] for q in accepted)

    outside = [r for r in read_rows(SOURCE_KEYS) if r["item_id"] not in accepted]
    years = {r["year"] for r in records}
    assert len(outside) == 455 and not ({str(r["year"]) for r in outside} & years)
    external = {}
    for name, rows in (("all", outside), ("official_only", [r for r in outside if r["answer_source"] == "official"])):
        frequencies = Counter(r["answer"] for r in rows)
        # Resolve a tie alphabetically. The chosen constants must exist on every test item.
        chosen = min("ABCD", key=lambda letter: (-frequencies[letter], letter))
        external[name] = {"n": len(rows), "letter_counts": dict(sorted(frequencies.items())),
                          "chosen": chosen, "champion100_correct": sum(chosen in a for a in accepted.values())}

    phases = defaultdict(lambda: {"first": {}, "technical_makeup_v1": {}})
    for row in read_rows(ANSWERS):
        if (row["suite"], row["host"], row["status"]) != ("champion100", "official_api", "answered"):
            continue
        arm = (row["model"], row["effort"], row["condition"])
        q = row["question_id"]
        choices = phases[arm][row["phase"]]
        assert q not in choices and row["choice"] in "ABCDE"[:counts[q]]
        choices[q] = row["choice"]
    comparisons = []
    for (model, effort, condition), attempts in sorted(phases.items()):
        first, makeup = attempts["first"], attempts["technical_makeup_v1"]
        assert not first.keys() & makeup.keys()
        combined = first | makeup
        assert combined.keys() == accepted.keys()
        comparisons.append({"model": model, "effort": effort, "condition": condition,
                            "first_valid": versus_b(first, accepted, catalog),
                            "including_registered_makeup": versus_b(combined, accepted, catalog)})
    assert len(comparisons) == 8
    groups = json.loads(PROTOCOL.read_bytes())["subsets"]["human_paired100"]["groups"]
    members = [q for group in groups for q in group["item_ids"]]
    assert len(members) == len(set(members)) == 100 and set(members) == accepted.keys()
    official_scores = {}
    with HUMAN.open(encoding="utf-8-sig", newline="") as file:
        for edition in csv.DictReader(file):
            y = edition["year"]
            if y not in years:
                continue
            by_group = defaultdict(int)
            for row in records:
                if row["year"] == y:
                    q = row["item_id"]
                    by_group[catalog[q]["official_group"]] += int("B" in accepted[q])
            assert len(by_group) == int(edition["official_groups"])
            marks = sorted(by_group.values())
            assert edition["rule"] in {"raw", "drop_highest_lowest"}
            kept = marks[1:-1] if edition["rule"] == "drop_highest_lowest" else marks
            official_scores[y] = {
                "rule": edition["rule"], "constant_B_by_group": dict(sorted(by_group.items())),
                "constant_B_official_points": sum(kept), "official_possible": int(edition["official_possible"]),
                "champion_raw_reference": int(edition["champion_raw_reference"]),
                "champion_official_points": int(edition["champion_official_score"]),
            }
    return {
        "schema": "champion100-original-answer-positions/1",
        "source_sha256": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in (KEY, CATALOG, SOURCE_KEYS, ANSWERS, PROTOCOL, HUMAN)},
        "original_paper": position_counts(accepted, counts, accepted),
        "by_year": {y: position_counts([r["item_id"] for r in records if r["year"] == y], counts, accepted)
                    for y in sorted(years)},
        "constants_on_49_groups": {c: sum(all(c in accepted[q] for q in g["item_ids"]) for g in groups)
                                  for c in "ABCD"},
        "constant_selected_from_other_editions": external,
        "champion_and_constant_B_by_official_rule": official_scores,
        "official_api": comparisons,
        "published_baziqa_gpt6_thick": [
            versus_b({r["item_id"]: r[f"gpt6_bazi_thick_run{run}"] for r in records}, accepted, catalog)
            for run in range(1, 4)
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    content = json.dumps(build(), ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != content:
            raise SystemExit("Answer-position results differ from the public files.")
    else:
        OUTPUT.write_text(content, encoding="utf-8", newline="\n")
