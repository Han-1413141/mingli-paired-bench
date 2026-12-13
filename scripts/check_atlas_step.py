"""Reproduce only the public Step score tables. This program cannot replay a provider request."""
from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mingli_paired.atlas_build import DATA, indexed
from mingli_paired.atlas_eval import check_packets, gold, load_plan, report, strict_json, summary
from mingli_paired.atlas_open import prepare
from mingli_paired.atlas_methods import METHODS, check
from mingli_paired.atlas_reference import contest_reference
from mingli_paired.views import canonical_hash, unique_index


BASE = DATA / "atlas/step-hk"
REGISTRATIONS = {
    "first": "14c80e0299365cf97db82d2c0945ceda2da64d7ec71cb53945b6032bb6a866c1",
    "supplement": "d03d80f3433a10820464f79f4d4e690a853beeecc04919326901d0f4238665a4",
}


def stream(path):
    with path.open("r", encoding="utf-8-sig") as lines:
        return [strict_json(s) for s in lines if s.strip()]


def check_phase(phase, folder, original=None):
    subjects = {r["case"]: r for r in stream(DATA / "atlas/registry/subjects.jsonl") if "hk30" in r["panels"]}
    responses = stream(folder / "responses.jsonl")
    unique_index(responses, "unit")
    parents = unique_index(responses, "parent")
    stats = strict_json((folder / "scores.json").read_text("utf-8-sig"))
    check(stats["registration"] == REGISTRATIONS[phase] and stats["phase"] == phase
          and stats["model"] == "step-5" and stats["effort"] == "max" and stats["transport"] == "SSE",
          "Wrong study metadata")
    check(canonical_hash(responses) == stats["data_sha256"] and len(responses) == stats["submitted_cases"],
          "Changed public responses")
    if phase == "first":
        schedule = {(name, case) for name in METHODS for case, info in subjects.items() if name in info["views"]}
        check(all(r["unit"] == r["parent"] for r in responses), "Unexpected parent")
    else:
        targets = {uid: r for uid, r in original.items() if r["finish"] == "length"}
        check(parents.keys() == targets.keys(), "Change in supplementary scope")
        schedule = {(r["track"], r["case"]) for r in targets.values()}
        for uid, row in parents.items():
            earlier = targets[uid]
            check(row["common_sha256"] == earlier["common_sha256"] and
                  row["payload_sha256"] != earlier["payload_sha256"] and
                  row["case"] == earlier["case"] and row["track"] == earlier["track"]
                  and row["unit"] != earlier["unit"], "Inconsistent supplementary link")
    check(len(schedule) == len(responses) and schedule == {(r["track"], r["case"]) for r in responses},
          "Missing or repeated condition")
    answers = gold()
    items = indexed(DATA / "indices/items.jsonl")
    by_method, status = defaultdict(list), Counter()
    common = {}
    for row in responses:
        cid, track = row["case"], row["track"]
        check(common.setdefault(cid, row["common_sha256"]) == row["common_sha256"],
              "Common inputs differed across views")
        for key in ("request_sha256", "stream_sha256", "answer_sha256", "receipt_sha256",
                    "common_sha256", "payload_sha256"):
            check(re.fullmatch("[0-9a-f]{64}", row[key]), "Expected SHA-256")
        check(set(subjects[cid]["items"]) == set(row["submitted"]), "Wrong question set")
        check(row["finish"] in ("stop", "length"), "Unknown termination")
        if row["finish"] == "length":
            check(row["ledger"] == "unknown_held" and row["completion_tokens"] == 128000
                  and set(row["submitted"].values()) == {None}, "Incomplete length record")
        else:
            check(row["ledger"] == "completed", "Unsettled normal response")
        for qid, prediction in row["submitted"].items():
            if row["finish"] == "length":
                state = "technical"
            elif prediction == "X":
                state = "abstain"
            else:
                check(prediction in list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:items[qid]["option_count"]]),
                      "Unrecognized answer code")
                state = "correct" if prediction in answers[qid] else "wrong"
            by_method[track].append(dict(item_id=qid, state=state, group=subjects[cid]["cluster"], error=None))
            status[state] += 1
    check(stats["terminal"] == dict(Counter(r["finish"] for r in responses))
          and stats["status"] == dict(status) and stats["positions"] == sum(status.values())
          and stats["unique_items"] == len({q for r in responses for q in r["submitted"]}),
          "Incorrect aggregate score")
    check(stats["conditions"].keys() == by_method.keys(), "Incorrect method set")
    for key, rows in by_method.items():
        values = {r["item_id"]: r["state"] for r in rows}
        check(len(values) == len(rows), "Question appeared twice")
        ref = contest_reference(list(values), values)
        expected = dict(name=METHODS[key][0], **summary(rows),
                        matched={k: v for k, v in ref.items() if k != "blocks"})
        check(stats["conditions"][key] == expected, f"Reproduction failed for {key}")
    return parents, dict(status)


def check_age_pilot():
    """Verify the halted development pilot against the public data and preselected units."""
    folder = DATA / "atlas/step-age/dev"
    published = strict_json((folder / "scores.json").read_text("utf-8-sig"))
    responses = stream(folder / "responses.jsonl")
    pilot = {"ce55d3616fcc408b64bcaac1", "331ed7d281062bd95ed61c13", "9e726e22af5db359c852497d"}
    check(unique_index(responses, "unit").keys() == pilot, "Different pilot assignments")
    with tempfile.TemporaryDirectory() as tmp:
        bundle = Path(tmp) / "dev"
        prepare("career", bundle, "dev", one_per_control=True)
        plan = load_plan(bundle)
        check_packets(bundle, plan)
    tasks = unique_index(plan["units"], "unit")
    replies = []
    for row in responses:
        task = tasks[row["unit"]]
        fields = ("track", "case", "form", "common_sha256", "payload_sha256")
        check(all(task[k] == row[k] for k in fields), "Pilot prompt or condition changed")
        reply = {"unit": task["unit"], "payload_sha256": task["payload_sha256"]}
        if row["finish"] == "content_filter":
            check(row["ledger"] == "unknown_held" and row["submitted"] is None, "Filtered answer changed")
            reply["failure"] = "content_filter_no_final"
        else:
            check(row["finish"] == "stop" and row["ledger"] == "completed", "Unexpected pilot status")
            reply["output"] = json.dumps({"age": row["submitted"]}, separators=(",", ":"))
        output = reply.get("output", "").encode("utf-8")
        check(hashlib.sha256(output).hexdigest() == row["answer_sha256"], "Pilot answer changed")
        replies.append(reply)
    expected, items = report(plan, replies)
    states = {item["unit"]: item["state"] for item in items}
    check(all(row["state"] == states[row["unit"]] for row in responses), "Inconsistent pilot classification")
    terminal = Counter(row["finish"] for row in responses)
    check(terminal["stop"] < 2, "Pilot should have progressed")
    expected.update(
        result_set="development",
        registration="468c596c715212aaf1e519ec77764de3b997ffeb5e5f5b00f4f7636f53c4b135",
        model="step-5", effort="max", stream=True, tools=[], terminal=dict(terminal),
        recruitment=dict(registered=len(tasks), issued=len(replies), unissued=len(tasks) - len(replies),
                         stage="held_at_pilot"),
        test_eligible=False, responses_sha256=canonical_hash(responses),
    )
    check(expected == published, "Pilot report differs from the published responses")
    return dict(Counter(states.values()))


if __name__ == "__main__":
    first, stats = check_phase("first", BASE / "first")
    print("first", json.dumps(stats))
    if (BASE / "supplement").exists():
        _, stats = check_phase("supplement", BASE / "supplement", first)
        print("supplement", json.dumps(stats))
    print("age development pilot", json.dumps(check_age_pilot()))
