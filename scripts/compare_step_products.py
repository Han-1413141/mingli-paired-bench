"""Compare the seven tool groups within the same case and study protocol."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path

from mingli_paired.scoring import paired_contrast


ROOT = Path(__file__).resolve().parents[1] / "data/step-native-products"
CONTROL = "self_cli"
VERSIONS = ("v1_limited", "v2_unlimited")
SEED = 20261211
DRAWS = 4000


def scorecard(cells, choices, arm, cases, planned_questions):
    terminal_states = Counter(cells[case, arm]["status"] for case in cases)
    rows = [row for case in cases for row in choices[case, arm].values()]
    valid = sum(row["status"] == "answered" for row in rows)
    hits = sum(row["hit"] for row in rows)
    return dict(
        planned_questions=planned_questions,
        published_cases=len(cases),
        published_questions=len(rows),
        terminal_states=dict(sorted(terminal_states.items())),
        valid_choices=valid,
        correct=hits,
        incorrect=valid - hits,
        missing_choices=len(rows) - valid,
        correct_fraction_of_valid=hits / valid if valid else None,
    )


def snapshot(choices_path, receipts_path, registration_path):
    choice_bytes = choices_path.read_bytes()
    receipt_bytes = receipts_path.read_bytes()
    registration_bytes = registration_path.read_bytes()
    receipt = json.loads(receipt_bytes)
    registration = json.loads(registration_bytes)
    planned = set(registration["full"]["cases"])
    registered_items = set(registration["full"]["items"])
    closed = set(receipt["all_seven_terminal_cases"])
    arms = set(receipt["products"])
    if not closed <= planned or len(arms) != 7 or CONTROL not in arms:
        raise ValueError("Unexpected case or tool in the receipt snapshot")
    cells = {}
    for row in receipt["cells"]:
        key = (row["case_id"], row["arm"])
        if key in cells or row["protocol_version"] not in VERSIONS:
            raise ValueError("Duplicate receipt or unexpected study protocol")
        cells[key] = row
    if set(cells) != {(case, arm) for case in closed for arm in arms}:
        raise ValueError("Receipt snapshot has missing or extra case and tool pairs")

    choices = defaultdict(dict)
    official_keys = {}
    case_items = defaultdict(set)
    for row in csv.DictReader(io.StringIO(choice_bytes.decode("utf-8-sig"))):
        case, arm, item = row["case_id"], row["arm"], row["item_id"]
        cell = cells.get((case, arm))
        if (cell is None or item not in registered_items or item in choices[case, arm]
                or cell["protocol_version"] != row["protocol_version"]
                or cell["status"] != row["unit_status"]):
            raise ValueError("The choices and receipt files must come from the same snapshot")
        valid = row["valid"] == "1"
        if (row["valid"] not in {"0", "1"}
                or row["correct"] not in ({"0", "1"} if valid else {""})):
            raise ValueError("Invalid choice or score field")
        previous_key = official_keys.setdefault(item, (case, row["accepted"]))
        if previous_key != (case, row["accepted"]):
            raise ValueError("A question must have the same case and accepted options in every group")
        case_items[case].add(item)
        choices[case, arm][item] = dict(
            item_id=item, case_id=case, bootstrap_cluster=case,
            status="answered" if valid else row["unit_status"] + "_without_choice",
            hit=row["correct"] == "1",
        )
    for cell in cells:
        if len(case_items[cell[0]]) != 5 or set(choices[cell]) != case_items[cell[0]]:
            raise ValueError("Every published case and tool pair must carry the same five questions")

    eligible = set(registration["shared_chart_eligibility"]["cases"])
    planned_by_scope = {
        "all_cases": registered_items,
        "chart_available": set(registration["shared_chart_eligibility"]["items"]),
    }
    cases_by_scope = {"all_cases": closed, "chart_available": closed & eligible}
    scorecards = {}
    shared = {}
    for scope, cases in cases_by_scope.items():
        scorecards[scope] = {
            arm: scorecard(cells, choices, arm, cases, len(planned_by_scope[scope]))
            for arm in sorted(arms)
        }
        shared[scope] = {}
        for version in VERSIONS:
            shared_cases = [
                case for case in sorted(cases)
                if all(cells[case, arm]["protocol_version"] == version for arm in arms)
            ]
            shared_items = [
                (case, item) for case in shared_cases for item in sorted(case_items[case])
                if all(choices[case, arm][item]["status"] == "answered" for arm in arms)
            ]
            shared[scope][version] = dict(
                questions=len(shared_items),
                contributing_cases=len({case for case, _ in shared_items}),
                same_protocol_cases=shared_cases,
                correct_by_arm={
                    arm: sum(choices[case, arm][item]["hit"] for case, item in shared_items)
                    for arm in sorted(arms)
                },
            )

    comparisons = []
    for arm in sorted(arms - {CONTROL}):
        mixed = {case for case in closed if cells[case, arm]["protocol_version"]
                 != cells[case, CONTROL]["protocol_version"]}
        operating_revisions = []
        for case in sorted(closed):
            product = cells[case, arm].get("operations_sha256")
            control = cells[case, CONTROL].get("operations_sha256")
            operating_revisions.append(dict(case_id=case, product=product, control=control,
                                            both_documented_and_equal=bool(product and product == control)))
        strata = []
        for version in VERSIONS:
            same_version = {case for case in closed - mixed
                            if cells[case, arm]["protocol_version"] == version}
            for label, cases in (("all_cases", same_version),
                                 ("chart_available", same_version & eligible)):
                left, right = [], []
                for case in sorted(cases):
                    for item in sorted(case_items[case]):
                        left.append(choices[case, CONTROL][item])
                        right.append(choices[case, arm][item])
                contrast = paired_contrast(left, right, True, SEED, DRAWS)
                strata.append(dict(protocol_version=version, scope=label, **contrast))
        comparisons.append(dict(arm=arm, mixed_protocol_cases=sorted(mixed),
                                operating_revisions=operating_revisions, strata=strata))

    return dict(
        schema="step-native-products/paired-comparison/1",
        control=CONTROL,
        direction="product minus self_cli",
        unit="percentage points",
        planned_cases=len(planned),
        chart_available_cases=len(eligible),
        published_shared_cases=sorted(closed),
        choices_sha256=sha256(choice_bytes).hexdigest(),
        receipts_sha256=sha256(receipt_bytes).hexdigest(),
        registration_sha256=sha256(registration_bytes).hexdigest(),
        first_attempt_scorecards=scorecards,
        common_valid_questions_all_seven=shared,
        comparisons=comparisons,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--choices", type=Path, default=ROOT / "results/choices.csv")
    parser.add_argument("--receipts", type=Path, default=ROOT / "results/receipts.json")
    parser.add_argument("--registration", type=Path, default=ROOT / "analysis-registration.json")
    args = parser.parse_args()
    report = snapshot(args.choices, args.receipts, args.registration)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
