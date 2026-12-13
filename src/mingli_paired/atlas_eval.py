"""Blind packet construction, sealed response intake and paired reporting for the atlas."""
from __future__ import annotations

import argparse
import json
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

from .atlas_build import DATA, LOCK, indexed, verify, write
from .atlas_methods import check
from .atlas_reference import choice_baseline, contest_reference, human_panel, transcription_panel
from .views import canonical_hash, read_json, read_rows, unique_index

VERSION = "mingli-blind-paired/1"
PROMPTS = {
    "choice": "请根据试卷给出的信息回答单选题。各题以卷内参考年份为准。若提供盘面，只使用给出的盘面；请勿另行排盘或检索资料。每题选一个列出的选项字母，弃答填 X。最终只交一个 JSON 对象，键为卷内题号，值为选项字母或 X。",
}
POLICY = {"offline": True, "tools": [], "conversation": "one_case_one_view",
          "score_unit": "original_item", "resample_unit": "original_group"}


def strict_json(raw):
    def pairs(items):
        obj = dict(items)
        if len(obj) != len(items):
            raise ValueError("Duplicate JSON key")
        return obj

    def reject(name):
        raise ValueError(f"Nonfinite value {name}")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=reject)


def read_strict(path):
    return strict_json(path.read_text(encoding="utf-8-sig"))


def read_index(matrix):
    manifest = read_strict(matrix / "manifest.json")
    rows = [strict_json(x) for x in (matrix / "index.jsonl").read_text("utf-8-sig").splitlines() if x.strip()]
    check(manifest["schema"] == "mingli-atlas/1" and
          canonical_hash(rows) == manifest["index_sha256"], "Matrix inventory changed")
    check(len({r["case_id"] for r in rows}) == manifest["distinct_cases"] == len(rows),
          "Unexpected case count")
    item_ids = [k for r in rows for k in r["items"]]
    check(len(item_ids) == len(set(item_ids)) == manifest["distinct_items"], "Repeated or missing original")
    return manifest, rows


def choose(rows, panel, tracks, split="all", seed=20261212):
    check(len(tracks) == len(set(tracks)) > 0, "Use distinct conditions")
    rows = [row for row in rows if row["kind"] == "choice"]
    human = {"champion_groups": "group", "champion_any": "all"}.get(panel)
    if human:
        pool = human_panel(rows, human)
    elif panel == "fate_whole":
        pool = transcription_panel(rows)
    else:
        pool = [row for row in rows if panel in row["scopes"]]
    check(pool, "No such panel")
    for name in tracks:
        check(any(name in row["charts_sha256"] for row in pool), f"Unavailable track: {name}")
    groups = {row["group"] for row in rows}
    # Hash a source group without using targets or track availability. Overlapping
    # subpanels always give the same group the same role.
    development = {g for g in groups if int(canonical_hash(["fold", seed, g])[:12], 16) % 5 == 0}
    check(split in ("all", "dev", "test"), "Unknown split")
    if split != "all":
        pool = [r for r in pool if (r["group"] in development) == (split == "dev")]
    kept = [row for row in pool if set(tracks) <= row["charts_sha256"].keys()]
    if human:
        kept = human_panel(kept, human)
    check(kept, "No common cases in the selected panel")
    return kept, [r["case_id"] for r in pool if r not in kept]


def packet(row, track, *, form, seed):
    """Never show source IDs, references, another chart, gold values or scoring notes."""
    check(row["kind"] == "choice" and track in row["charts"], "Requested contest view not available")
    common = row["common"]
    reverse = {}
    body = {key: common[key] for key in ("reference_year", "birth_calendar_year",
                                        "gender", "shared_context")}
    body["questions"] = []
    check(len(row["items"]) == len(common["questions"]), "Invalid case length")
    for (qid, meta), source in zip(row["items"].items(), common["questions"], strict=True):
        display = meta["number"]
        check(display == source["item_id"], "Unstable question order")
        labels = list(source["options"])
        check(labels == list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:len(labels)]) and 2 <= len(labels) <= 26,
              "Unexpected option labels")
        order = labels[:]
        if form != "original" and not meta["locked"]:
            check(type(form) is int and 0 <= form < len(labels), "Rotation outside this question")
            order.sort(key=lambda label: canonical_hash(["order", seed, qid, label]))
            order = order[form:] + order[:form]
        mapping = dict(zip(labels, order, strict=True))
        opts = {slot: source["options"][letter] for slot, letter in mapping.items()}
        body["questions"].append({"item_id": display, "question": source["question"], "options": opts})
        reverse[display] = dict(id=qid, canonical=mapping, locked=meta["locked"])
    body["chart"] = row["charts"][track]
    return body, reverse


def write_papers(matrix, out, panel, tracks, design="original", seed=20261212, split="all"):
    check(not out.exists(), "Use a new output directory")
    summary, records = read_index(matrix)
    chosen, excluded = choose(records, panel, tracks, split, seed)
    check(design in ("original", "cyclic"), "Invalid rotation design")
    kind = chosen[0]["kind"]
    tasks = []
    variants = Counter()
    for ref in chosen:
        cid = ref["case_id"]
        check(re.fullmatch(r"[A-Za-z0-9_-]+", cid), "Unsafe case identifier")
        row = read_strict(matrix / "private" / f"{cid}.json")
        check(canonical_hash(row) == ref["source_packet_sha256"], f"Packet changed for {cid}")
        check(canonical_hash(row["common"]) == ref["common_sha256"], "Common payload changed")
        check(row["items"] == ref["items"] and row["group"] == ref["group"]
              and row["case_id"] == cid, "Case index mismatch")
        forms = ["original"]
        if design == "cyclic":
            sizes = {len(q["options"]) for q, meta in zip(row["common"]["questions"], row["items"].values())
                     if not meta["locked"]}
            check(len(sizes) <= 1, "Separate mixed-arity cases into a registered block first")
            if sizes:
                forms = list(range(next(iter(sizes))))
        for form in forms:
            shared_id = None
            for track in tracks:
                check(canonical_hash(row["charts"][track]) == ref["charts_sha256"][track],
                      "Chart digest mismatch")
                body, reverse = packet(row, track, form=form, seed=seed)
                common_id = canonical_hash({k: v for k, v in body.items() if k != "chart"})
                check(shared_id in (None, common_id), "Non-chart difference")
                shared_id = common_id
                prompt = {"system": PROMPTS[kind], "user": body}
                payload_sha = canonical_hash(prompt)
                key = canonical_hash([VERSION, seed, panel, cid, form, track, payload_sha])[:24]
                write(out / "participant" / f"{key}.json", prompt)
                variants[track] += 1
                tasks.append(dict(unit=key, case=cid, group=row["group"], form=form, track=track,
                                  source_year=row.get("source_year"), kind=kind,
                                  response_map=reverse, common_sha256=common_id,
                                  payload_sha256=payload_sha, evidence=row.get("birth_evidence"),
                                  precision=row["precision"]))
    tasks.sort(key=lambda task: canonical_hash([seed, "dispatch", task["unit"]]))
    check(len({t["unit"] for t in tasks}) == len(tasks), "Duplicate unit")
    check(len(set(variants.values())) == 1, "Unequal paired denominators")
    plan = dict(version=VERSION, policy=POLICY, panel=panel, split=split, seed=seed, tracks=tracks,
                design=design, matrix_sha256=summary["index_sha256"],
                case_count=len(chosen), group_count=len({x["group"] for x in chosen}),
                item_count=sum(len(x["items"]) for x in chosen), excluded_cases=excluded,
                units=tasks)
    write(out / "organizer" / "plan.json", plan)
    receipt = dict(plan_sha256=canonical_hash(plan), files=len(tasks), cases=plan["case_count"],
                   groups=plan["group_count"], unique_items=plan["item_count"], modes=tracks,
                   units_per_condition=dict(sorted(variants.items())), excluded=len(excluded))
    write(out / "commitment.json", receipt)
    return receipt


def load_plan(bundle):
    plan = read_strict(bundle / "organizer/plan.json")
    check(plan["version"] == VERSION and plan["policy"] == POLICY, "Wrong evaluation protocol")
    check(canonical_hash(plan) == read_strict(bundle / "commitment.json")["plan_sha256"], "Plan drift")
    unique_index(plan["units"], "unit")
    return plan


def check_packets(bundle, plan):
    present = {p.name for p in (bundle / "participant").iterdir()}
    check(present == {task["unit"] + ".json" for task in plan["units"]}, "Unexpected participant files")
    for task in plan["units"]:
        item = read_strict(bundle / "participant" / (task["unit"] + ".json"))
        check(set(item) == {"system", "user"} and canonical_hash(item) == task["payload_sha256"],
              "Changed prompt")
        check(item["system"] == PROMPTS[task["kind"]], "Prompt mismatch")
        check(canonical_hash({k: v for k, v in item["user"].items() if k != "chart"})
              == task["common_sha256"], "Different common facts")
    return True


def parse_reply(text, task):
    try:
        obj = strict_json(text)
        if not isinstance(obj, dict) or set(obj) != set(task["response_map"]):
            return None
        return obj
    except (TypeError, ValueError, RecursionError):
        return None


def gold():
    verify(DATA, read_json(LOCK)["public"])
    refs = indexed(DATA / "raw/baziqa/reference_options.jsonl")
    return {q: set(x.get("accepted_answers", [x["answer"]])) for q, x in refs.items()}


def contest_extension(plan):
    """Bind each supplemental contest to its own set of eligible items."""
    panel = plan["panel"]
    if panel in {"india_clean19", "india_original20"}:
        verify(DATA, read_json(LOCK)["india"])
        rows = read_rows(DATA / "atlas/india/rounds.jsonl")
        permitted = {"primary"}
        if panel == "india_original20":
            permitted.add("coordinate_conflict")
        answers = {r["item_id"]: {r["original_key"]} for r in rows if r["role"] in permitted}
        check(len(answers) == (19 if len(permitted) == 1 else 20), "Wrong contest key size")
        return answers
    return None


def score_task(task, reply, answers):
    """One filed answer per unit; never recover a choice from free-form explanations."""
    raw = None if reply is None else reply.get("output")
    obj = parse_reply(raw, task) if isinstance(raw, str) else None
    for display, meta in task["response_map"].items():
        qid = meta["id"]
        recorded = original = None
        if reply is None:
            state = "missing"
        elif reply.get("failure"):
            state = "technical"
        elif obj is None:
            state = "invalid_format"
        else:
            value = obj[display]
            if value == "X":
                state = "abstain"
            elif task["kind"] == "choice" and isinstance(value, str) and value in meta["canonical"]:
                recorded, original = value, meta["canonical"][value]
                state = "correct" if original in answers[qid] else "wrong"
            else:
                state = "invalid_value"
        yield dict(unit=task["unit"], track=task["track"], case=task["case"], group=task["group"],
                   form=task["form"], item_id=qid, state=state, chosen=original, display=recorded,
                   locked=meta.get("locked"), error=None, evidence=task.get("evidence"),
                   year=task.get("source_year"), precision=task["precision"])


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def summary(rows):
    counts = Counter(r["state"] for r in rows)
    valid = counts["correct"] + counts["wrong"]
    errors = [r["error"] for r in rows if r["error"] is not None]
    cluster_totals = defaultdict(list)
    for row in rows:
        cluster_totals[row["group"]].append(int(row["state"] == "correct"))
    cluster_scores = [sum(v) / len(v) for v in cluster_totals.values()]
    return dict(items=len(rows), clusters=len(cluster_totals),
                macro_accuracy=ratio(sum(cluster_scores), len(cluster_scores)),
                status=dict(sorted(counts.items())), valid=valid, correct=counts["correct"],
                coverage=ratio(valid, len(rows)), accuracy=ratio(counts["correct"], len(rows)),
                conditional_accuracy=ratio(counts["correct"], valid),
                mae_on_valid=ratio(sum(errors), len(errors)))


def outcome_references(plan, groups, answers):
    first = plan["tracks"][0]
    tasks = [t for t in plan["units"] if t["track"] == first and t["form"] in ("original", 0)]
    maps = {meta["id"]: meta["canonical"] for t in tasks for meta in t["response_map"].values()}
    reference = choice_baseline(maps, answers)
    if plan["panel"] in {"india_original20", "india_clean19"}:
        return dict(position_baseline=reference, official_content_reference=None,
                    human_evidence="Participation and selected winners. No comparable human total.",
                    position_order_matches_original=plan["design"] == "original")
    standings = {}
    for name, rows in groups.items():
        marks = {r["item_id"]: r["state"] for r in rows}
        standings[name] = contest_reference(list(marks), marks)
    return dict(position_baseline=reference, official_content_reference=standings,
                position_order_matches_original=plan["design"] == "original")


def cluster_interval(clustered, seed, repetitions):
    """Resample original participants with all their items kept together."""
    if len(clustered) < 10 or repetitions < 100:
        return None
    pairs = [(sum(values), len(values)) for _, values in sorted(clustered.items())]
    rng = random.Random(seed)
    samples = []
    for _ in range(repetitions):
        draws = rng.choices(pairs, k=len(pairs))
        samples.append(sum(total for total, _ in draws) / sum(n for _, n in draws))
    samples.sort()
    return [samples[int(.025 * repetitions)], samples[math.ceil(.975 * repetitions) - 1]]


def paired(rows_a, rows_b, seed=20261212, repetitions=5000):
    """B minus A. Estimate on planned common items and report joint coverage independently."""
    a, b = (unique_index(x, "item_id") for x in (rows_a, rows_b))
    check(a.keys() == b.keys() and bool(a), "Cannot compare different items")
    clustered = defaultdict(list)
    joint = wins = losses = 0
    paired_errors = defaultdict(list)
    for qid in sorted(a):
        left, right = a[qid], b[qid]
        check(left["group"] == right["group"], "Mismatched clusters")
        delta = int(right["state"] == "correct") - int(left["state"] == "correct")
        clustered[left["group"]].append(delta)
        if left["chosen"] is not None and right["chosen"] is not None:
            joint += 1
            wins += int(delta > 0)
            losses += int(delta < 0)
            if left["error"] is not None and right["error"] is not None:
                paired_errors[left["group"]].append(right["error"] - left["error"])
    point = sum(map(sum, clustered.values())) / len(a)
    interval = cluster_interval(clustered, seed, repetitions)
    deltas = [err for errors in paired_errors.values() for err in errors]
    return dict(n=len(a), clusters=len(clustered), joint_valid=joint, only_b_correct_both_valid=wins,
                only_a_correct_both_valid=losses, delta_accuracy=point,
                delta_on_joint_valid=ratio(wins - losses, joint),
                delta_mae_joint_valid=ratio(sum(deltas), len(deltas)),
                mae_clusters=len(paired_errors), mae_joint_valid_items=len(deltas),
                delta_mae_bootstrap_95=cluster_interval(paired_errors, seed, repetitions),
                cluster_bootstrap_95=interval, replicates=repetitions if interval else 0, seed=seed)


def validate_rotations(plan):
    """Missing replies count against coverage. An incomplete planned rotation is a design error."""
    schedules = {track: {} for track in plan["tracks"]}
    for task in plan["units"]:
        check(task["kind"] == "choice" and task["track"] in schedules, "Unexpected cyclic task")
        form = task["form"]
        check(form == "original" or type(form) is int, "Invalid form index")
        by_item = schedules[task["track"]]
        for slot, meta in task["response_map"].items():
            schedule = by_item.setdefault(meta["id"], {})
            check(form not in schedule, "Repeated position for a planned item")
            mapping = meta["canonical"]
            labels = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:len(mapping)]
            check(2 <= len(mapping) <= 26 and set(mapping) == set(mapping.values()) == set(labels),
                  "Non-bijective option map")
            schedule[form] = (task["case"], task["group"], slot, meta["locked"],
                              task["common_sha256"], "".join(mapping[k] for k in labels))
    reference = schedules[plan["tracks"][0]]
    check(len(reference) == plan["item_count"] and all(s == reference for s in schedules.values()),
          "Unpaired question, order, or common prompt")
    for forms in reference.values():
        check(len({record[:4] for record in forms.values()}) == 1, "Changing question in a rotation")
        first = forms.get(0, forms.get("original"))
        check(first is not None, "Missing first form")
        locked, order = first[3], first[-1]
        if locked:
            check(all(record[-1] == "".join(sorted(order)) for record in forms.values()),
                  "A locked item moved")
            continue
        check(set(forms) == set(range(len(order))), "Incomplete position design")
        for index, record in forms.items():
            check(record[-1] == order[index:] + order[:index], "Wrong rotation for planned position")


def consistency(rows):
    groups = defaultdict(list)
    for row in rows:
        if not row["locked"] and row["form"] != "original":
            groups[row["item_id"]].append(row)
    complete = [group for group in groups.values() if all(r["chosen"] is not None for r in group)]
    per_item = [sum(r["state"] == "correct" for r in group) / len(group) for group in groups.values()]
    return dict(rotatable_items=len(groups), all_positions_valid=len(complete),
                mean_accuracy_over_positions=ratio(sum(per_item), len(per_item)),
                position_consistent_accuracy=ratio(sum(x == 1 for x in per_item), len(per_item)),
                valid_coverage_all_positions=ratio(len(complete), len(groups)),
                same_content=sum(len({r["chosen"] for r in group}) == 1 for group in complete),
                same_letter=sum(len({r["display"] for r in group}) == 1 for group in complete),
                every_position_correct=sum(all(r["state"] == "correct" for r in g) for g in complete))


def checked_replies(plan, replies):
    known = unique_index(plan["units"], "unit")
    responses = unique_index(replies, "unit")
    check(responses.keys() <= known.keys(), "Unregistered response")
    for uid, obj in responses.items():
        check(obj.get("payload_sha256") == known[uid]["payload_sha256"], "Answer not bound to this prompt")
        check((set(obj) == {"unit", "payload_sha256", "failure"} and
               isinstance(obj["failure"], str) and obj["failure"].strip()) or
              (set(obj) == {"unit", "payload_sha256", "output"} and isinstance(obj["output"], str)),
              "Bind exactly one output or one technical failure")
    return responses


def report(plan, replies):
    check(all(task["kind"] == "choice" for task in plan["units"]), "Only current contest forms can be scored")
    if plan["design"] == "cyclic":
        validate_rotations(plan)
    responses = checked_replies(plan, replies)
    known = unique_index(plan["units"], "unit")
    answers = contest_extension(plan) or gold()
    check(all(meta["id"] in answers for task in plan["units"] for meta in task["response_map"].values()),
          "The chosen panel and the answer key do not match")
    records = [r for task in plan["units"] for r in score_task(task, responses.get(task["unit"]), answers)]
    primary = [r for r in records if r["form"] in ("original", 0)]
    groups = {t: [r for r in primary if r["track"] == t] for t in plan["tracks"]}
    for rows in groups.values():
        check(len(unique_index(rows, "item_id")) == plan["item_count"], "Inconsistent denominator")
    first = plan["tracks"][0]
    details = {t: summary(rows) for t, rows in groups.items()}
    results = dict(schema="mingli-atlas-report/1", panel=plan["panel"], design=plan["design"],
                   plan_sha256=canonical_hash(plan), scheduled_units=len(known), received_records=len(replies),
                   primary="original" if plan["design"] == "original" else "rotation_0",
                   conditions=details, reference=first,
                   differences={t: paired(groups[first], group, plan["seed"])
                                for t, group in groups.items() if t != first})
    if plan["design"] == "cyclic":
        results["order"] = {t: consistency([r for r in records if r["track"] == t]) for t in groups}
    results.update(outcome_references(plan, groups, answers))
    return results, records


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="cmd", required=True)
    paper = sub.add_parser("prepare")
    paper.add_argument("--matrix", type=Path, required=True)
    paper.add_argument("--out", type=Path, required=True)
    paper.add_argument("--panel", required=True)
    paper.add_argument("--tracks", nargs="+", required=True)
    paper.add_argument("--design", choices=("original", "cyclic"), default="original")
    paper.add_argument("--split", choices=("dev", "test", "all"), default="all")
    paper.add_argument("--seed", type=int, default=20261212)
    judge = sub.add_parser("score")
    judge.add_argument("--bundle", required=True, type=Path)
    judge.add_argument("--responses", type=Path, required=True)
    judge.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    if args.cmd == "prepare":
        info = write_papers(args.matrix, args.out, args.panel, args.tracks, args.design, args.seed, args.split)
    else:
        plan = load_plan(args.bundle)
        check_packets(args.bundle, plan)
        entries = [strict_json(s) for s in args.responses.read_text(encoding="utf-8-sig").splitlines() if s]
        info, details = report(plan, entries)
        args.out.mkdir(parents=True, exist_ok=False)
        write(args.out / "summary.json", info)
        write(args.out / "items.jsonl", details, lines=True)
    print(json.dumps(info, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
