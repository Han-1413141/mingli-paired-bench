"""Export original non-Hong Kong competition materials for source verification."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil

from mingli_paired.catalog import qualified
from mingli_paired.views import unique_index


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


def asset(source, assets_root):
    checksum = sha256(source.read_bytes()).hexdigest()
    rel = Path("assets") / (checksum + source.suffix.lower())
    dest = assets_root / rel
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    return rel.as_posix()


def case_input(root, source, case, assets_root, packet=None):
    if source in ("ziweicn", "ziweicn-lectures"):
        return {
            "原题盘图": [
                asset(root / "external" / name, assets_root)
                for name in case["chart_assets"]
            ]
        }
    if source == "zhucha-2002-r1":
        return {"原题盘面": case["chart"]}
    if packet and case["case_id"] == packet["case_id"]:
        return {"命盘": packet["chart"], "赛事年份": packet["reference_year"]}
    raise ValueError(f"Missing candidate case input for {source}/{case['case_id']}")


def contests(root, spec, index, assets_root):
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
                case_image = asset(base / "candidate" / row["chart"], assets_root)
                question_image = asset(
                    base / "candidate" / row["question"], assets_root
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
        answers = unique_index(read(base / config.get("keys", "keys.jsonl")), "item_id")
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
                    root, source, cases[cid], assets_root, packet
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


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="The v1 and v1.1 composite papers are retired. See docs/china-time.md.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    export = commands.add_parser("export-contest-materials")
    for field in ("root", "spec", "index", "out"):
        export.add_argument("--" + field, type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Use a new private output directory.")

    spec = load(args.spec)
    index = load(args.index)
    spec["sources"] = [source for source in spec["sources"] if source["namespace"] != "hkjfma"]
    index["items"] = [row for row in index["items"] if row["source"] != "hkjfma"]
    items, keys = contests(args.root, spec, index, args.out)
    write(args.out / "items.jsonl", items)
    write(args.out / "keys.jsonl", keys)


if __name__ == "__main__":
    main()
