"""Build local single-chart, open-year packets and score whole-field responses."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from .charts import TRACKS, read_view
from .views import canonical_hash, read_json, read_rows, unique_index, write_json

PROJECT = Path(__file__).resolve().parents[2]
REGISTRATION = Path("data/protocols/year-response.json")
INSTRUCTION = ("请按原赛认可答案作答。只写一个四位公历年份；无法回答时只写「拒答」。"
               "请勿附解释、候选年份或选项字母。")
FULLWIDTH_DIGITS = str.maketrans("０１２３４５６７８９", "0123456789")


def organizer_digest(items, keys, cases):
    """Bind the locked bank as a whole. No low-entropy per-question answer hashes are public."""
    return canonical_hash([
        sorted((x["item_id"], x["case_id"], x["source_coordinate"], x["question"], x["options"])
               for x in items),
        sorted((x["item_id"], x["accepted_answers"]) for x in keys),
        sorted((x["case_id"], x["profile"]["birth"]["year"]) for x in cases),
    ])


def extract_reference(item, key):
    if item["answer_source"] != "official" or key["answer_source"] != "official":
        raise ValueError("Only organizer-confirmed answers can enter the year exam")
    if item["depends_on_item_ids"] or item["source_issues"]:
        raise ValueError("Dependent or unresolved source question")
    accepted = key["accepted_answers"]
    if not accepted or len(set(accepted)) != len(accepted):
        raise ValueError("Invalid official choice set")
    evidence = []
    for letter in accepted:
        text = item["options"][letter]
        years = re.findall(r"(?<![0-9])[1-9][0-9]{3}(?![0-9])", text.translate(FULLWIDTH_DIGITS))
        if len(years) != 1:
            raise ValueError("The approved source option must name exactly one Gregorian year")
        evidence.append({"official_choice": letter, "option_text": text, "year": years[0]})
    years = sorted({entry["year"] for entry in evidence})
    if len(years) != 1:
        raise ValueError("Multiple distinct accepted years require a separate registration")
    return years, evidence


def score_response(raw, accepted_years):
    if not isinstance(raw, str):
        return "invalid"
    answer = raw.strip(" \t\r\n").translate(FULLWIDTH_DIGITS)
    if answer == "拒答":
        return "abstained"
    if not re.fullmatch(r"[1-9][0-9]{3}", answer):
        return "invalid"
    return "correct" if answer in accepted_years else "incorrect"


def outside_project(path):
    target = Path(path).resolve()
    if (PROJECT / "src/mingli_paired").is_dir() and target.is_relative_to(PROJECT):
        raise ValueError("Real packets, scores and answer files belong outside the public repository")
    return target


def prepare(root, out, registration=REGISTRATION):
    reg = read_json(registration)
    root, out = Path(root).resolve(), outside_project(out)
    if out.exists():
        raise FileExistsError(out)
    if (reg["schema"] != "mingli-open-year/1" or reg["source_commit"] != read_json(root/"summary.json")["source_commit"]
            or reg["tracks"] != list(TRACKS)):
        raise ValueError("Source revision or protocol mismatch")
    items, keys, cases = [read_rows(root / f"{name}.jsonl") for name in ("items", "keys", "cases")]
    if organizer_digest(items, keys, cases) != reg["organizer_inputs_sha256"]:
        raise ValueError("Frozen source questions, keys or year anchors changed")
    items, keys, cases = unique_index(items, "item_id"), unique_index(keys, "item_id"), unique_index(cases, "case_id")
    unique_index(reg["items"], "item_id")
    packets, judge_rows = {track: {} for track in TRACKS}, []
    chart_index = read_json(root / "charts/index.json")
    for entry in reg["items"]:
        qid, cid = entry["item_id"], entry["case_id"]
        item, case = items[qid], cases[cid]
        if (not re.fullmatch(r"Q[0-9]{3}", qid)
                or any(item[k] != entry[k] for k in ("case_id", "source_coordinate", "champion100"))
                or str(item["year"]) not in reg["source_evidence"]
                or item["year"] != int(item["source_coordinate"][:4])):
            raise ValueError("Source coordinate mismatch")
        accepted, evidence = extract_reference(item, keys[qid])
        common = {"instructions": INSTRUCTION, "question": item["question"],
                  "birth_calendar_year": case["profile"]["birth"]["year"], "contest_year": item["year"]}
        for track in TRACKS:
            packets[track][qid] = {**common, "track": track, "chart": read_view(root/"charts", cid, track)}
        judge_rows.append({**entry, "accepted_years": accepted, "source_options_accepted": evidence})
    if not judge_rows:
        raise ValueError("Empty registration")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent, prefix=".year-staging-") as stage:
        work = Path(stage) / "completed"
        work.mkdir()
        manifests = {}
        (work/"organizer").mkdir()
        for track in TRACKS:
            (work/track).mkdir()
            digests = {}
            for qid, packet in packets[track].items():
                file = work/track/f"{qid}.json"
                write_json(file, packet)
                digests[qid] = hashlib.sha256(file.read_bytes()).hexdigest()
            form = {"track": track, "protocol_sha256": canonical_hash(reg), "engine": chart_index["engine"],
                    "packet_sha256": digests}
            manifests[track] = {**form, "form_id": canonical_hash(form)}
        judge = {"forms": manifests, "items": judge_rows, "protocol_revision": reg["revision"]}
        write_json(work/"organizer"/"judge.json", judge)
        work.rename(out)
    return judge


def score(judge, track, responses):
    form = judge["forms"][track]
    reference = unique_index(judge["items"], "item_id")
    submissions = unique_index(responses, "item_id")
    if set(submissions) - set(reference) or set(reference) != set(form["packet_sha256"]):
        raise ValueError("Unknown question or inconsistent registered set")
    outcomes = {}
    for qid, row in reference.items():
        if qid not in submissions:
            outcomes[qid] = "missing"
            continue
        submission = submissions[qid]
        if (set(submission) != {"form_id", "item_id", "response"}
                or submission["form_id"] != form["form_id"]):
            raise ValueError("Unregistered response fields or wrong form")
        outcomes[qid] = score_response(submission["response"], row["accepted_years"])
    counts = Counter(outcomes.values())
    return {"form_id": form["form_id"], "track": track, "opportunities": len(reference),
            "counts": {status: counts[status] for status in ("correct","incorrect","abstained","invalid","missing")},
            "score": counts["correct"] / len(reference), "outcomes": outcomes}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_subparsers(dest="command", required=True)
    build = command.add_parser("prepare")
    build.add_argument("--root", required=True, type=Path)
    build.add_argument("--out", required=True, type=Path)
    build.add_argument("--registration", type=Path, default=REGISTRATION)
    evaluate = command.add_parser("score")
    evaluate.add_argument("--judge", type=Path, required=True)
    evaluate.add_argument("--responses", type=Path, required=True)
    evaluate.add_argument("--track", choices=TRACKS, required=True)
    evaluate.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "prepare":
        judge = prepare(args.root, args.out, args.registration)
        print(f"{len(judge['items'])} questions per track; {args.out}")
    else:
        result = score(read_json(args.judge), args.track, read_rows(args.responses))
        write_json(outside_project(args.out), result)
        print(json.dumps({k: result[k] for k in ("track","opportunities","counts","score")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
