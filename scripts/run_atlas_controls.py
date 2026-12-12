"""Run cheap deterministic controls. No model backend, network call or training on test cases."""
from __future__ import annotations

import argparse
from collections import Counter
from itertools import chain
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
import build_tieban_pilot as pilot
from mingli_paired import atlas_eval as ev, atlas_knowledge as kb
from mingli_paired.atlas_build import DATA, LOCK, verify, write
from mingli_paired.atlas_methods import check
from mingli_paired.views import canonical_hash, read_json, read_rows


def submission(task, values):
    return dict(unit=task["unit"], payload_sha256=task["payload_sha256"],
                output=json.dumps(values, ensure_ascii=False))


def store(folder, answers, scores, detail):
    write(folder / "responses.jsonl", answers, lines=True)
    write(folder / "summary.json", scores)
    write(folder / "items.jsonl", detail, lines=True)


def vector(text):
    compact = "".join(text.lower().split())
    return Counter(chain.from_iterable(
        (compact[i:i + n] for i in range(len(compact) - n + 1)) for n in (1, 2, 3)))


def cosine(a, b):
    numerator = sum(value * b[s] for s, value in a.items())
    norm = math.sqrt(sum(n * n for n in a.values()) * sum(n * n for n in b.values()))
    return numerator / norm if norm else 0


def knowledge(folder):
    verify(DATA, read_json(LOCK)["knowledge"])
    bank = kb.make_bank(read_json(kb.KB / "hko-tables.json"))
    check(canonical_hash(bank) == read_json(kb.KB / "manifest.json")["bank_sha256"], "Changed bank")
    dev = kb.select(bank, "dev")
    test = kb.select(bank, "test")
    return nearest_knowledge(folder, dev, test)


def nearest_knowledge(folder, dev, test, track="knowledge"):
    check(not {r["rule"] for r in dev} & {r["rule"] for r in test}, "Shared knowledge rule")
    vectors = [(vector(row["task"]), row["item_id"], row["accepted"][0]) for row in dev]
    papers = kb.materialize(test)
    replies = []
    for paper in papers:
        v = vector(paper["input"]["user"])
        _, _, nearest = max((cosine(v, other), item_id, answer) for other, item_id, answer in vectors)
        replies.append(submission(paper, {"answer": nearest}))
    scores, states = kb.report(test, replies)
    scores["track"] = track
    write(folder / "participant/prompts.jsonl", papers, lines=True)
    write(folder / "organizer/dev.jsonl", dev, lines=True)
    store(folder, replies, scores, states)
    return dict(role="program", method="nearest_dev_character_1_2_3_gram_cosine", dev=len(dev),
                test=scores["breakdown"]["all"], macro_rules=scores["macro_rules"],
                macro_topics=scores["macro_topics"], response_digest=canonical_hash(replies),
                input_digest=canonical_hash(papers), question_digest=scores["question_digest"])


def controls(bundle, out, calibration=None):
    plan = ev.load_plan(bundle)
    ev.check_packets(bundle, plan)
    replies = []
    medians = {}
    if calibration:
        samples = read_rows(calibration / "judge/calibration.jsonl")
        for event in set(x["event"] for x in samples):
            ages = sorted(x["age"] for x in samples if x["event"] == event)
            medians[event] = ages[(len(ages) - 1) // 2]
    for task in plan["units"]:
        body = ev.read_strict(bundle / "participant" / (task["unit"] + ".json"))["user"]
        if task["kind"] == "rank":
            method = "published_range_midpoint_lower"
            answer = {"rank": (body["common_facts"]["公布名次最大值"] + 1) // 2}
        elif task["kind"] == "age":
            method = "event_calibration_lower_median"
            event = "nobel" if "诺贝尔奖" in body["question"] else "senate"
            check(event == "nobel" or "参议院" in body["question"], "Unregistered event")
            answer = {"age": medians[event]}
        else:
            method = "first_displayed"
            answer = {q["item_id"]: next(iter(q["options"])) for q in body["questions"]}
        replies.append(submission(task, answer))
    scores, detail = ev.report(plan, replies)
    store(out, replies, scores, detail)
    base = plan["tracks"][0]
    check(all(s == scores["conditions"][base] for s in scores["conditions"].values()),
          "A chart-blind control changed across conditions")
    record = dict(role="program", method=method, panel=plan["panel"], groups=plan["group_count"],
                  opportunity=plan["item_count"], forms=len(replies), score=scores["conditions"][base],
                  plan_sha256=scores["plan_sha256"], response_digest=canonical_hash(replies))
    if "rank_reference" in scores:
        record["rank"] = scores["rank_reference"][base]
    elif "age_reference" in scores:
        record["age"] = scores["age_reference"][base]
        for event in record["age"]["by_event"].values():
            event["program"] = event.pop("model")
    else:
        record["position"] = scores["position_baseline"]
        ref = scores["official_content_reference"][base]
        record["paired_reference"] = {k.replace("model_", "program_"): v
                                      for k, v in ref.items() if k != "blocks"}
    return record


def forum(source, bundle, out):
    rows, keys = pilot.source(source)
    plan, prompts = pilot.make_plan(rows)
    check(ev.read_strict(bundle / "organizer/plan.json") == plan and
          canonical_hash(plan) == ev.read_strict(bundle / "manifest.json")["plan_sha256"], "Changed plan")
    replies = []
    for task in plan["units"]:
        payload = ev.read_strict(bundle / "participant" / (task["unit"] + ".json"))
        check(payload == prompts[task["unit"]], "Inputs changed")
        replies.append(submission(task, {"answer": next(iter(payload["user"]["options"]))}))
    scores, detail = pilot.evaluate(plan, replies, keys)
    store(out, replies, scores, detail)
    result = {}
    for label, group in scores["by_stratum"].items():
        check(group["no_chart"] == group["four_pillars"], "Pilot control changed across conditions")
        result[label] = dict(original=group["no_chart"]["original"], order=group["no_chart"]["rotations"],
                             chance=group["chance"]["uniform_expected_accuracy"])
    return dict(role="exploratory_program", method="first_displayed", original_subjects=len(rows),
                strata=result, plan_sha256=canonical_hash(plan), forms=len(replies),
                response_digest=canonical_hash(replies))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", required=True, type=Path, help="Private inputs and enrollment bundles")
    parser.add_argument("--forum-source", required=True, type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    check(not args.out.resolve().is_relative_to(ROOT), "Keep underlying forms private")
    args.out.mkdir(parents=True, exist_ok=False)
    findings = {"schema": "offline-controls/1", "model_calls": 0}
    for panel in ("career", "tour", "fate"):
        findings[panel] = controls(args.work / f"{panel}-forms", args.out / panel,
                                   args.work / "career-r2" if panel == "career" else None)
    findings["forum"] = forum(args.forum_source, args.work / "tieban-forms", args.out / "forum")
    findings["knowledge"] = knowledge(args.out / "knowledge")
    write(args.out / "controls.json", findings)
    for key in ("career", "tour", "fate"):
        record = findings[key]["score"]
        print(key, record["items"], record["correct"], record["mae_on_valid"])
    print("knowledge", findings["knowledge"]["test"])


if __name__ == "__main__":
    main()
