"""Offline analysis of the public Clearer Thinking response CSV; no questionnaire access."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path
from statistics import median

SOURCE = Path(__file__).resolve().parents[1] / "data/sources/clearer-astrology.json"
ITEM_IDS = tuple(f"CT-Q{i:02d}" for i in range(1, 13))
GROUP = "classificationBasedOnWhetherHasAstrologicalExperienceAndBelievesWillDoBetterThanChance"
TOTAL = "correctAnswersOnChallengeOutOf12"
PREDICTED = "preChallengeNumberTheyThoughtTheyWouldGetCorrect"
EXPERIENCE = "astrologicalExperienceNumerical"
LETTERS = set("ABCDE")


def load_responses(csv_path):
    # Ignore BOM and line-ending changes in exports from spreadsheet editors.
    content = csv_path.read_text(encoding="utf-8-sig")
    source = json.loads(SOURCE.read_bytes())
    digest = hashlib.sha256(content.replace("\r\n", "\n").encode("utf-8")).hexdigest()
    if digest != source["csv_lf_utf8_sha256"]:
        raise ValueError("CSV differs from the registered study export")
    reader = csv.DictReader(io.StringIO(content))
    rows = list(reader)
    if len(rows) != 328 or len({row["Run number"] for row in rows}) != len(rows):
        raise ValueError("Unexpected row count or duplicate study run")
    return rows


def analyze(rows):
    observed = {item: {} for item in ITEM_IDS}
    human_totals = []
    correct_per_item = Counter()
    for row in rows:
        eligible = int(row[EXPERIENCE]) > 0 and int(row[PREDICTED]) >= 3
        if row[GROUP] != ("Astrologer" if eligible else "Guesser"):
            raise ValueError("Study classification does not match its published rule")
        hits = 0
        for index, item in enumerate(ITEM_IDS, 1):
            letter = row[f"answer{index}"]
            flag = row[f"answer{index}Correct"]
            if letter not in LETTERS or flag not in ("0", "1"):
                raise ValueError(f"{item}: invalid choice or correctness field")
            correct = int(flag)
            if observed[item].setdefault(letter, correct) != correct:
                raise ValueError(f"{item}: choice interpretation varies across runs")
            hits += correct
            if eligible:
                correct_per_item[item] += correct
        if hits != int(row[TOTAL]):
            raise ValueError("Computed total differs from the published participant total")
        if eligible:
            human_totals.append(hits)
    key = {}
    for item, labels in observed.items():
        accepted = [label for label, correct in labels.items() if correct]
        if set(labels) != LETTERS or len(accepted) != 1:
            raise ValueError(f"{item}: expected one correct response among five observed choices")
        key[item] = accepted[0]
    n = len(human_totals)
    if n != 152:
        raise ValueError("Unexpected primary-group size")
    total = sum(human_totals)
    summary = {
        "all_completed_participants": len(rows), "primary_participants": n,
        "planned_per_participant": len(ITEM_IDS), "primary_total_correct": total,
        "primary_total_attempts": n * len(ITEM_IDS), "primary_accuracy": total / (n * len(ITEM_IDS)),
        "mean_correct": total / n, "median_correct": median(human_totals),
        "max_correct": max(human_totals), "score_frequency": dict(sorted(Counter(human_totals).items())),
        "correct_per_item": dict(correct_per_item),
    }
    return summary, key


def unique_entries(pairs):
    value = {}
    for name, answer in pairs:
        if name in value:
            raise ValueError(f"Duplicate prediction: {name}")
        value[name] = answer
    return value


def score(predictions_path, key):
    answers = json.loads(predictions_path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_entries)
    if not isinstance(answers, dict) or set(answers) - set(ITEM_IDS):
        raise ValueError("Expected predictions keyed by CT-Q01 through CT-Q12")
    if any(answer is not None and (not isinstance(answer, str) or answer not in LETTERS)
           for answer in answers.values()):
        raise ValueError("Expected A, B, C, D, E or null for each answer")
    answered = sum(answer is not None for answer in answers.values())
    correct = sum(answers.get(item) == value for item, value in key.items())
    return {"items": len(key), "answered": answered, "correct": correct, "wrong": answered - correct,
            "explicit_null": len(answers) - answered, "missing": len(key) - len(answers),
            "accuracy_all": correct / len(key)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("baseline", "score"):
        sub = actions.add_parser(action)
        sub.add_argument("--responses", type=Path, required=True, help="Local copy of source CSV, main sheet")
        if action == "score":
            sub.add_argument("--predictions", type=Path, required=True,
                             help="Local JSON using the exported study's A–E coding")
    args = parser.parse_args()
    try:
        summary, key = analyze(load_responses(args.responses))
        result = summary if args.action == "baseline" else score(args.predictions, key)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, f"Error: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
