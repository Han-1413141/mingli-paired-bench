"""Join independently scored contest and archival forms into a private participant paper."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import shutil

from mingli_paired.catalog import qualified
from score_archive_exam import indexed, score as score_archives


def load(path):
    return json.loads(path.read_bytes())


def read(path):
    return [
        json.loads(s)
        for s in path.read_text(encoding="utf-8-sig").splitlines()
        if s.strip()
    ]


def write(path, values):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(v, ensure_ascii=False) + "\n" for v in values),
        encoding="utf-8",
    )


def asset(source, participant):
    checksum = sha256(source.read_bytes()).hexdigest()
    rel = Path("assets") / (checksum + source.suffix.lower())
    dest = participant / rel
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    return rel.as_posix()


def case_input(root, base, source, case, participant, packet=None):
    if source == "hkjfma":
        # This is the reconstructed original-source form, including a time rectification question.
        # Its historical controls and its disclosed civil input differ from chart-only migration.
        b = case["profile"]["birth"]
        return {
            "出生资料": {
                k: b.get(k)
                for k in (
                    "year",
                    "month",
                    "day",
                    "hour",
                    "minute",
                    "place",
                    "time_raw",
                    "approximate",
                )
            },
            "性别": case["profile"]["gender"],
            "原卷提示": case["context"],
            "赛事年份": case["year"],
        }
    if source in ("ziweicn", "ziweicn-lectures"):
        return {
            "原题盘图": [
                asset(root / "external" / name, participant)
                for name in case["chart_assets"]
            ]
        }
    if source == "zhucha-2002-r1":
        return {"原题盘面": case["chart"]}
    if packet and case["case_id"] == packet["case_id"]:
        return {"命盘": packet["chart"], "赛事年份": packet["reference_year"]}
    raise ValueError(f"Missing candidate case input for {source}/{case['case_id']}")


def contests(root, spec, index, participant):
    include = {"keyed_choice", "keyed_structured"}
    known = {
        (r["source"], r["row_ids"][0]): r
        for r in index["items"]
        if r["status"] in include
    }
    seen, offered, keys = set(), [], []
    for config in spec["sources"]:
        source = config["namespace"]
        base = root / config["path"]
        if not any(ns == source for ns, _ in known):
            continue
        if config.get("format") == "image_four_positions":
            imgkeys = load(base / "judge/key.json")
            for row in load(base / "candidate/items.json"):
                meta = known[(source, row["item_id"])]
                qid = meta["canonical_id"]
                if qid in seen:
                    continue
                case_image = asset(base / "candidate" / row["chart"], participant)
                question_image = asset(
                    base / "candidate" / row["question"], participant
                )
                prompt = dict(
                    item_id=qid,
                    case_id=meta["case_id"],
                    response_format="position_1_to_4",
                    chart_image=case_image,
                    question_image=question_image,
                )
                if row.get("prior_item_id"):
                    prompt["prior_item_ids"] = [
                        qualified(source, "item", row["prior_item_id"])
                    ]
                offered.append(prompt)
                keys.append(
                    dict(
                        item_id=qid,
                        source=source,
                        event=meta["event"],
                        format="position",
                        weight=meta["weight"],
                        accepted=[imgkeys[row["item_id"]]["correct_position"]],
                    )
                )
                seen.add(qid)
            continue
        cases = {
            r["case_id"]: r for r in read(base / config.get("cases", "cases.jsonl"))
        }
        answers = indexed(base / config.get("keys", "keys.jsonl"))
        packet_file = base / "bazi-packet.json"
        packet = load(packet_file) if packet_file.exists() else None
        inputs = {}
        for row in read(base / config.get("items", "items.jsonl")):
            rid = row["item_id"]
            meta = known.get((source, rid))
            if meta is None or meta["canonical_id"] in seen:
                continue
            qid, cid = meta["canonical_id"], row["case_id"]
            if cid not in inputs:
                inputs[cid] = case_input(
                    root, base, source, cases[cid], participant, packet
                )
            task = dict(
                item_id=qid,
                case_id=meta["case_id"],
                case_material=inputs[cid],
                question=row["question"],
            )
            key = dict(
                item_id=qid, source=source, event=meta["event"], weight=meta["weight"]
            )
            if row.get("response_fields"):
                fields = row["response_fields"]
                task.update(response_format="object", response_fields=fields)
                key.update(
                    format="fields",
                    fields={k: answers[rid][k] for k in fields},
                    field_weights=config["structured_field_weights"],
                )
            else:
                task.update(response_format="choice", options=row["options"])
                raw_key = answers[rid]
                key.update(
                    format="choice",
                    accepted=raw_key.get("accepted_answers") or [raw_key["answer"]],
                )
            if row.get("depends_on_item_ids"):
                task["prior_item_ids"] = [
                    qualified(source, "item", i) for i in row["depends_on_item_ids"]
                ]
            offered.append(task)
            keys.append(key)
            seen.add(qid)
    if seen != {r["canonical_id"] for r in known.values()}:
        raise ValueError("A score-eligible source question lacks participant materials")
    prior = set()
    for p in offered:
        if set(p.get("prior_item_ids", [])) - prior:
            raise ValueError(f"Out-of-order dependency for {p['item_id']}")
        prior.add(p["item_id"])
    return offered, keys


def build(args):
    if args.out.exists():
        raise ValueError("Use a new private output directory")
    participant = args.out / "participant"
    blocks, keys = contests(args.root, load(args.spec), load(args.index), participant)
    addition = read(args.archive / "participant" / args.track / "questions.jsonl")
    archive_keys = read(args.archive / "judge" / "key.jsonl")
    if [r["item_id"] for r in addition] != [r["item_id"] for r in archive_keys]:
        raise ValueError("Archive forms and keys disagree")
    all_rows = blocks + addition
    ids = [r["item_id"] for r in all_rows]
    if len(set(ids)) != len(ids) or len(set(ids)) < 1000:
        raise ValueError("Need at least 1000 distinct, answerable, keyed questions")
    write(participant / "questions.jsonl", all_rows)
    write(
        participant / "answer-template.jsonl",
        [dict(item_id=k, answer=None) for k in ids],
    )
    (participant / "作答说明.md").write_text(
        "# 组合试卷\n\n"
        "按 questions.jsonl 的文件顺序逐行作答。属于同一命例的试题共享资料，有前置题时可看自己此前的答案。"
        "题图和盘图的相对路径从本文件所在目录起算。每份答卷只使用指定的一种档案卷视图。\n\n"
        "将 answer-template.jsonl 复制为 answers.jsonl，保留每行原题号，在 answer 中填入答案。"
        "文字单选填选项字母。图像单选填选项位置 1 至 4，横排先左后右、再换行。双字段题按题面字段名填写一个对象，"
        "亲属与事发干支年分别给分。档案题填已满周岁的整数。弃答保留 null。"
        "全卷采用闭卷作答，不按盘面反查姓名、赛事题解或生平。\n",
        encoding="utf-8",
    )
    write(args.out / "judge" / "contest-key.jsonl", keys)
    write(args.out / "judge" / "archive-key.jsonl", archive_keys)
    write(
        args.out / "slot-index.jsonl",
        [
            dict(
                item_id=r["item_id"],
                section="contest",
                source=r["source"],
                event=r["event"],
            )
            for r in keys
        ]
        + [
            dict(
                item_id=r["item_id"],
                section="archive",
                source=r["stratum"],
                official_same_form_human=None,
            )
            for r in archive_keys
        ],
    )
    summary = dict(
        offer=len(all_rows),
        contest=len(blocks),
        archival=len(addition),
        archive_track=args.track,
        source_counts=dict(Counter(r["source"] for r in keys)),
        archive_strata=dict(Counter(r["stratum"] for r in archive_keys)),
        input_sha256={
            k: sha256(p.read_bytes()).hexdigest()
            for k, p in {
                "catalog": args.index,
                "spec": args.spec,
                "archive": args.archive / "summary.json",
            }.items()
        },
        form_sha256=sha256((participant / "questions.jsonl").read_bytes()).hexdigest(),
    )
    (args.out / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary))


def grade(args):
    base = args.bundle / "judge"
    fixed, archive = indexed(base / "contest-key.jsonl"), indexed(
        base / "archive-key.jsonl"
    )
    answers = indexed(args.answers)
    if answers.keys() - fixed.keys() - archive.keys():
        raise ValueError("Submission contains unknown IDs")
    groups = defaultdict(Counter)
    for item, key in fixed.items():
        c = groups[(key["source"], key["event"])]
        c["offered"] += 1
        value = answers.get(item, {}).get("answer")
        if key["format"] == "fields":
            c["structured_max_points"] += sum(key["field_weights"].values())
            exact = isinstance(value, dict) and set(value) == set(key["fields"])
            marks = {
                k: (isinstance(value, dict) and value.get(k) == v)
                for k, v in key["fields"].items()
            }
            c["structured_points"] += sum(
                key["field_weights"][k] for k, ok in marks.items() if ok
            )
            correct = exact and all(marks.values())
        else:
            accepted = key["accepted"]
            correct = type(value) is type(accepted[0]) and value in accepted
            if key["weight"] is not None:
                c["known_choice_max_points"] += key["weight"]
                c["known_choice_points"] += key["weight"] * int(correct)
        c["submitted_nonempty"] += int(value is not None)
        c["exact_items"] += int(correct)
    output = {
        "contest": [
            dict(source=k[0], event=k[1], **counts) for k, counts in groups.items()
        ],
        "archive": score_archives(
            archive, {k: v for k, v in answers.items() if k in archive}
        ),
    }
    rendered = json.dumps(output, ensure_ascii=False, indent=2)
    if args.out:
        args.out.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("build")
    for field in ("root", "spec", "index", "archive", "out"):
        create.add_argument("--" + field, type=Path, required=True)
    create.add_argument(
        "--track", choices=("western", "jyotish", "no_chart"), default="western"
    )
    evaluate = commands.add_parser("score")
    for field in ("bundle", "answers", "out"):
        evaluate.add_argument("--" + field, type=Path, required=(field != "out"))
    args = parser.parse_args()
    (build if args.command == "build" else grade)(args)


if __name__ == "__main__":
    main()
