"""Offline scoring and same-item paired comparisons for frozen chart forms."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

from .views import (LETTERS, canonical_hash, form_keys_sha256, points, read_json, read_rows,
                    unique_index, write_json)

STATUSES = ("answered", "abstain", "refused", "invalid", "missing", "not_submitted",
            "technical_failure", "unconfirmed")


def load_form(path):
    form = read_json(path)
    if (form.get("schema") not in ("mingli-paired-form/1", "mingli-paired-form/2")
            or form.get("form_id") != canonical_hash({k: v for k, v in form.items() if k != "form_id"})):
        raise ValueError("Invalid form or changed form digest")
    return form


def verify_form_inputs(form, folder, keys):
    if "keys_sha256" in form and form_keys_sha256(form["items"], keys) != form["keys_sha256"]:
        raise ValueError("Scoring keys differ from the form digest")
    if "packet_sha256" not in form and "keys_sha256" not in form:
        return
    digests = form.get("packet_sha256")
    if form["track"] == "source" and digests == {}:
        return
    field = "item_id" if form.get("unit") == "one_question" else "case_id"
    if not isinstance(digests, dict) or set(digests) != {row[field] for row in form["items"]}:
        raise ValueError("Packet digests do not cover the planned units")
    for unit, digest in digests.items():
        if not re.fullmatch(r"[A-Za-z0-9_-]+", unit):
            raise ValueError(f"Invalid packet ID: {unit!r}")
        path = folder / "packets" / f"{unit}.json"
        if not path.is_file() or canonical_hash(read_json(path)) != digest:
            raise ValueError(f"Missing or changed packet: {unit}")


def read_answers(path, form):
    """Accept a batch envelope with one form_id, or JSONL with a form_id on every row."""
    if Path(path).suffix.lower() == ".jsonl":
        rows = read_rows(path)
        if any(r.get("form_id") != form["form_id"] for r in rows):
            raise ValueError("Answer row belongs to a different form")
        return rows
    batch = read_json(path)
    if batch.get("form_id") != form["form_id"] or not isinstance(batch.get("rows"), list):
        raise ValueError("Answer batch must identify its exact form")
    if any("form_id" in r and r["form_id"] != form["form_id"] for r in batch["rows"]):
        raise ValueError("Conflicting form ID in answer row")
    return batch["rows"]


def accepted_values(key):
    if "accepted_answers" not in key:
        return [key["answer"]]
    accepted = key["accepted_answers"]
    if not isinstance(accepted, list) or ("answer" in key and key["answer"] not in accepted):
        raise ValueError("Conflicting accepted choices")
    return accepted


def score_rows(form, keys, rows, *, selected=None):
    """Score every planned slot and reject any answer outside the form."""
    planned = unique_index(form["items"], "item_id")
    if selected is not None:
        if not set(selected) <= planned.keys():
            raise ValueError("Unknown selected item")
        planned = {qid: item for qid, item in planned.items() if qid in selected}
    answers = unique_index(rows, "item_id")
    if not answers.keys() <= planned.keys():
        raise ValueError("Extra answer outside planned items")
    result = []
    for qid, item in planned.items():
        option_ids = item["display_to_option_id"]
        letters = LETTERS[:len(option_ids)]
        if (len(option_ids) not in range(2, 6) or set(option_ids) != set(letters)
                or set(option_ids.values()) != {f"{qid}.{v}" for v in letters}):
            raise ValueError(f"Invalid option map: {qid}")
        accepted = accepted_values(keys[qid])
        if (not isinstance(accepted, list) or not accepted or len(set(accepted)) != len(accepted)
                or not set(accepted) <= set(letters)):
            raise ValueError(f"Key missing or outside alternatives: {qid}")
        row = answers.get(qid, {"status": "missing"})
        if "case_id" in row and row["case_id"] != item["case_id"]:
            raise ValueError(f"Case mismatch: {qid}")
        status, choice = row["status"], row.get("choice")
        if status not in STATUSES:
            raise ValueError(f"Unknown receipt status: {status!r}")
        if status != "answered" and choice is not None:
            raise ValueError("Non-answer with a choice")
        if status == "answered" and (not isinstance(choice, str) or choice not in option_ids):
            status, choice = "invalid", None
        option_id = option_ids.get(choice)
        result.append(dict(item_id=qid, case_id=item["case_id"], year=item["year"],
                           official_group=item["official_group"], status=status,
                           bootstrap_cluster=item.get("bootstrap_cluster", item["case_id"]),
                           option_id=option_id, hit=option_id in {f"{qid}.{v}" for v in accepted},
                           points=points(item), uniform_guess_probability=len(accepted) / len(letters)))
    return result


def ratio(n, d):
    return n / d if d else None


def summary(rows):
    counts = Counter(r["status"] for r in rows)
    hits = sum(r["hit"] for r in rows)
    n, valid = len(rows), counts["answered"]
    total_points = sum(r["points"] for r in rows)
    earned = sum(r["points"] for r in rows if r["hit"])
    return dict(points_earned=earned, points_possible=total_points,
                accuracy_weighted=ratio(earned, total_points), planned=n, cases=len({r["case_id"] for r in rows}), hits=hits,
                valid=valid, valid_wrong=valid - hits, accuracy_planned=ratio(hits, n),
                coverage=ratio(valid, n), accuracy_valid=ratio(hits, valid),
                uniform_guess_accuracy=ratio(sum(r["uniform_guess_probability"] for r in rows), n),
                status_counts={s: counts[s] for s in STATUSES})


def champion_contest_points(form, rows):
    expected = {f"Q{i:03d}" for i in (*range(10, 40), *range(91, 161))}
    if form["form"] != "original" or {r["item_id"] for r in rows} != expected:
        return None
    result = {}
    for year, n_cases in ((2011, 3), (2012, 3), (2015, 7), (2016, 7)):
        groups = defaultdict(list)
        for row in rows:
            if row["year"] == year:
                groups[row["official_group"]].append(row["hit"])
        if len(groups) != n_cases or any(len(group) != 5 for group in groups.values()):
            raise ValueError("Champion100 contest group structure differs")
        points = sorted(sum(group) for group in groups.values())
        kept = points[1:-1] if year in (2015, 2016) else points
        result[str(year)] = dict(raw_hits=sum(points), planned=5 * len(points),
                                 contest_points=sum(kept), contest_max=5 * len(kept))
    return dict(years=result, contest_points=sum(r["contest_points"] for r in result.values()),
                contest_max=80)


def score_report(form, rows):
    report = dict(form_id=form["form_id"], track=form["track"], subset=form["subset"],
                  form=form["form"], first_attempt=summary(rows))
    if "calendar_anchor" in form:
        report["calendar_anchor"] = form["calendar_anchor"]
    contest = champion_contest_points(form, rows)
    if contest is not None:
        report["champion100_contest"] = contest
    return report


def technical_followup(form, keys, original, answers_file, eligibility, followup):
    """Score only documented, predesignated failures. The first attempt is immutable."""
    if (eligibility.get("form_id") != form["form_id"] or eligibility.get("original_sha256")
            != hashlib.sha256(Path(answers_file).read_bytes()).hexdigest()):
        raise ValueError("Eligibility does not identify the sealed original")
    allowed = unique_index(eligibility["eligible"], "item_id")
    first = unique_index(original, "item_id")
    for qid, rule in allowed.items():
        if (qid not in first or first[qid]["status"] != "technical_failure"
                or rule.get("reason") not in ("network_interruption", "process_interruption")
                or re.fullmatch(r"[a-f0-9]{64}", str(rule.get("evidence_sha256"))) is None):
            raise ValueError("Follow-up requires a documented technical failure with known disposition")
    separate = score_rows(form, keys, followup, selected=set(allowed))
    replacements = {r["item_id"]: r for r in separate if r["status"] == "answered"}
    combined = [replacements.get(r["item_id"], r) for r in original]
    return dict(eligible=len(allowed), valid_recovered=len(replacements),
                technical_makeup_only=summary(separate), with_technical_followup=summary(combined))


def paired_contrast(left, right, both_valid, seed, draws):
    """Compare hits and count original option changes among jointly answered items."""
    indexed = unique_index(right, "item_id")
    if set(unique_index(left, "item_id")) != indexed.keys():
        raise ValueError("Different planned units")
    if type(draws) is not int or draws < 1:
        raise ValueError("Positive number of resamples required")
    # Keep even cases with zero joint answers in the original sampling frame.
    groups = defaultdict(lambda: [0, 0])
    statuses, cells = Counter(), Counter()
    planned_cases, contributing_cases = set(), set()
    valid_pairs = 0
    options_known = True
    changed, both_wrong_changed = [], []
    for a in left:
        b = indexed[a["item_id"]]
        if a["case_id"] != b["case_id"]:
            raise ValueError("Different case for same item")
        if a["bootstrap_cluster"] != b["bootstrap_cluster"]:
            raise ValueError("Different grouping for the same case")
        group = groups[a["bootstrap_cluster"]]
        planned_cases.add(a["case_id"])
        statuses[(a["status"], b["status"])] += 1
        if a["status"] == b["status"] == "answered":
            valid_pairs += 1
            if a.get("option_id") is None or b.get("option_id") is None:
                options_known = False  # Some historical callers supply only hit/miss.
            elif a["option_id"] != b["option_id"]:
                changed.append(a["item_id"])
                if not a["hit"] and not b["hit"]:
                    both_wrong_changed.append(a["item_id"])
        elif both_valid:
            continue
        cells[(a["hit"], b["hit"])] += 1
        contributing_cases.add(a["case_id"])
        group[0] += int(b["hit"]) - int(a["hit"])
        group[1] += 1
    total_delta = sum(v[0] for v in groups.values())
    n = sum(v[1] for v in groups.values())
    distribution = []
    effective_groups = sum(v[1] > 0 for v in groups.values())
    if effective_groups >= 2:
        rng = random.Random(seed)
        units = [groups[c] for c in sorted(groups)]
        for _ in range(draws):
            sample = rng.choices(units, k=len(units))
            size = sum(v[1] for v in sample)
            if size:
                distribution.append(100 * sum(v[0] for v in sample) / size)
        distribution.sort()
    def percentile(p):
        pos = p * (len(distribution) - 1)
        idx = int(pos)
        frac = pos - idx
        return (1 - frac) * distribution[idx] + frac * distribution[min(idx + 1, len(distribution) - 1)]
    option_changes = None
    if options_known:
        option_changes = dict(count=len(changed), item_ids=changed, both_wrong_count=len(both_wrong_changed),
                              both_wrong_item_ids=both_wrong_changed)
    return dict(planned=len(left), included=n, valid_pairs=valid_pairs, option_changes=option_changes,
                planned_cases=len(planned_cases),
                contributing_cases=len(contributing_cases), sampling_groups=len(groups),
                contributing_groups=effective_groups,
                both_correct=cells[True, True], left_only=cells[True, False],
                right_only=cells[False, True], neither_correct=cells[False, False],
                right_minus_left_pp=ratio(100 * total_delta, n),
                case_bootstrap_95_pp=[percentile(.025), percentile(.975)] if distribution else None,
                seed=seed, draws_requested=draws, draws_used=len(distribution),
                status_pairs={f"{a}/{b}": count for (a, b), count in sorted(statuses.items())})


def engine_comparison(left_form, right_form):
    left, right = left_form.get("engine"), right_form.get("engine")
    return dict(left_engine=left, right_engine=right,
                engine_mismatch=left != right if left is not None and right is not None else None)


def comparison(left_form, left, right_form, right, seed=20261210, draws=4000):
    if "source" in (left_form["track"], right_form["track"]):
        raise ValueError("Source-only registration does not bind independent chart inputs")
    if (left_form["ordered_questions_sha256"] != right_form["ordered_questions_sha256"]
            or left_form["items"] != right_form["items"]):
        raise ValueError("Paired chart comparison requires identical tasks, order, and option IDs")
    return dict(**engine_comparison(left_form, right_form),
                left=dict(track=left_form["track"], form_id=left_form["form_id"], **summary(left)),
                right=dict(track=right_form["track"], form_id=right_form["form_id"], **summary(right)),
                all_planned=paired_contrast(left, right, False, seed, draws),
                both_valid=paired_contrast(left, right, True, seed, draws))


def opportunity_baseline(root, subset):
    """Use the source order only. No human, model, or chart generator participates."""
    from fractions import Fraction
    from .views import labels, select_items
    root = Path(root)
    items = select_items(root, subset)
    keys = unique_index(read_rows(root / "keys.jsonl"), "item_id")
    entries = []
    for item in items:
        qid = item["item_id"]
        entries.append(dict(item_id=qid, case_id=item["case_id"], year=item["year"],
                            official_group=item["official_group"], points=points(item),
                            display_to_option_id={v: f"{qid}.{v}" for v in labels(item)}))
    form = dict(form="original", items=entries)
    answers = [dict(item_id=item["item_id"], status="answered", choice="A") for item in items]
    rows = score_rows(form, keys, answers)
    expected = sum((Fraction(len(accepted_values(keys[it["item_id"]])), len(it["options"]))
                    for it in items), Fraction(0))
    expected_points = sum((Fraction(len(accepted_values(keys[it["item_id"]])), len(it["options"]))
                           * points(it) for it in items), Fraction(0))
    actual = summary(rows)
    result = dict(uniform_expected_points_exact=str(expected_points),
                  points_possible=actual["points_possible"],
                  schema="mingli-paired-opportunity-baseline/1", subset=subset,
                  form="original", planned=len(rows), cases=len({r["case_id"] for r in rows}),
                  uniform_expected_hits=float(expected), uniform_expected_hits_exact=str(expected),
                  uniform_expected_accuracy=float(expected / len(rows)),
                  fixed_A=dict(hits=sum(r["hit"] for r in rows), planned=len(rows), points_earned=actual["points_earned"],
                               accuracy=sum(r["hit"] for r in rows) / len(rows)))
    contest = champion_contest_points(form, rows)
    if contest:
        result["fixed_A"]["contest"] = contest
    return result


def order_comparison(first_form, first, second_form, second):
    """Separate position sensitivity from between-chart comparisons."""
    if "source" in (first_form["track"], second_form["track"]):
        raise ValueError("Source-only registration does not verify chart equivalence")
    engines = engine_comparison(first_form, second_form)
    if (first_form["track"] != second_form["track"]
            or first_form["source_questions_sha256"] != second_form["source_questions_sha256"]
            or first_form["chart_sha256"] != second_form["chart_sha256"]):
        reason = "Order analysis requires identical source questions and charts on one track"
        if engines["engine_mismatch"]:
            reason += f"; different engines: {engines['left_engine']} and {engines['right_engine']}"
        raise ValueError(reason)
    first_items = unique_index(first_form["items"], "item_id")
    second_items = unique_index(second_form["items"], "item_id")
    later = unique_index(second, "item_id")
    counts = Counter()
    for a in first:
        qid = a["item_id"]
        left, right = first_items[qid], second_items[qid]
        if ([left[k] for k in ("case_id", "order_locked", "points")]
                != [right[k] for k in ("case_id", "order_locked", "points")]):
            raise ValueError("Item metadata differs")
        changed = left["display_to_option_id"] != right["display_to_option_id"]
        if not changed:
            counts["unchanged_order"] += 1
            continue
        counts["changed_order"] += 1
        b = later[qid]
        counts["correct_before"] += a["hit"]
        counts["correct_after"] += b["hit"]
        if a["status"] == b["status"] == "answered":
            counts["both_valid"] += 1
            counts["same_content"] += a["option_id"] == b["option_id"]
            counts["both_correct"] += a["hit"] and b["hit"]
    return dict(**engines, track=first_form["track"], first_form_id=first_form["form_id"],
                second_form_id=second_form["form_id"], planned=len(first), **{
                    k: counts[k] for k in ("changed_order", "unchanged_order", "both_valid",
                                           "correct_before", "correct_after", "same_content", "both_correct")
                }, same_content_among_both_valid=ratio(counts["same_content"], counts["both_valid"]))


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(required=True, dest="command")
    base = commands.add_parser("baseline")
    base.add_argument("--root", required=True, type=Path)
    base.add_argument("--subset", default="champion100")
    base.add_argument("--out", type=Path)
    score = commands.add_parser("score")
    score.add_argument("--form", required=True, type=Path)
    score.add_argument("--answers", required=True, type=Path)
    score.add_argument("--eligibility", type=Path)
    score.add_argument("--makeup-answers", type=Path)
    compare = commands.add_parser("compare")
    order = commands.add_parser("order")
    for side in ("left", "right"):
        order.add_argument(f"--{side}-form", required=True, type=Path)
        order.add_argument(f"--{side}-answers", required=True, type=Path)
        compare.add_argument(f"--{side}-form", required=True, type=Path)
        compare.add_argument(f"--{side}-answers", required=True, type=Path)
    compare.add_argument("--draws", type=int, default=4000)
    compare.add_argument("--seed", type=int, default=20261210)
    for parser in (score, compare, order):
        parser.add_argument("--keys", required=True, type=Path)
        parser.add_argument("--out", type=Path)
    args = cli.parse_args(argv)
    if args.command == "baseline":
        report = opportunity_baseline(args.root, args.subset)
        if args.out:
            write_json(args.out, report)
        else:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        return
    keys = unique_index(read_rows(args.keys), "item_id")
    def load(form_path, answers_path):
        form = load_form(form_path)
        verify_form_inputs(form, form_path.parent, keys)
        rows = score_rows(form, keys, read_answers(answers_path, form))
        return form, rows
    if args.command == "score":
        form, rows = load(args.form, args.answers)
        report = score_report(form, rows)
        if bool(args.eligibility) != bool(args.makeup_answers):
            cli.error("--eligibility and --makeup-answers must be supplied together")
        if args.eligibility:
            report["followup"] = technical_followup(form, keys, rows, args.answers,
                                                   read_json(args.eligibility),
                                                   read_answers(args.makeup_answers, form))
    elif args.command == "order":
        report = order_comparison(*load(args.left_form, args.left_answers),
                                  *load(args.right_form, args.right_answers))
    else:
        report = comparison(*load(args.left_form, args.left_answers),
                            *load(args.right_form, args.right_answers), args.seed, args.draws)
    if args.out:
        write_json(args.out, report)
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
