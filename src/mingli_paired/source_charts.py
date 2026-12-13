"""Package and grade the reviewed original-chart contests without reproducing hidden context."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

from .china_time import check, registry
from .views import canonical_hash, read_json, read_rows, unique_index, write_json


def assets(value):
    if isinstance(value, dict):
        for child in value.values():
            yield from assets(child)
    elif isinstance(value, list):
        for child in value:
            yield from assets(child)
    elif isinstance(value, str) and value.startswith("assets/"):
        yield value


def read_asset(root, filename):
    check(re.fullmatch(r"assets/[0-9a-f]{64}\.(png|jpg|jpeg|webp)", filename), "题图路径无效")
    path = root / filename
    check(path.is_file(), f"缺少题图：{filename}")
    raw = path.read_bytes()
    check(hashlib.sha256(raw).hexdigest() == path.stem, f"题图与登记内容不同：{filename}")
    return raw


def collect(root):
    spec = registry()["source_charts"]
    ids = spec["item_ids"]
    records = [unique_index(read_rows(root / filename), "item_id")
               for filename in ("items.jsonl", "keys.jsonl")]
    items, keys = [[rows[q] for q in ids] for rows in records]
    check(canonical_hash([items, keys]) == spec["source_sha256"], "原卷与登记指纹不符")
    check(not any(i.get("prior_item_ids") for i in items), "不能单独作答的题")
    return items, keys


def prepare(root, out):
    items, keys = collect(root)
    out.mkdir(parents=True, exist_ok=False)
    packets = out / "packets"
    (packets / "assets").mkdir(parents=True)
    manifest = []
    for number, item in enumerate(items, 1):
        task = {k: v for k, v in item.items() if k not in ("item_id", "case_id")}
        for filename in set(assets(task)):
            (packets / filename).write_bytes(read_asset(root, filename))
        name = f"S{number:03d}"
        write_json(packets / (name + ".json"), task)
        manifest.append(dict(id=name, item_id=item["item_id"], case_id=item["case_id"],
                             input_sha256=canonical_hash(task)))
    write_json(out / "form.json", dict(form_id=canonical_hash(manifest), items=manifest))
    (out / "judge").mkdir()
    write_json(out / "judge/keys.json", keys)
    return len(items)


def correct(key, value):
    if key["format"] == "fields":
        expected = key["fields"]
        return isinstance(value, dict) and value == expected
    required = int if key["format"] == "position" else str
    return type(value) is required and value in key["accepted"]


def score(bundle, answers):
    manifest = read_json(bundle / "form.json")
    rows = manifest["items"]
    check(canonical_hash(rows) == manifest["form_id"] == answers["form_id"], "答卷不属于该卷")
    ids = [row["item_id"] for row in rows]
    spec = registry()["source_charts"]
    check(ids == spec["item_ids"], "试题范围或顺序改变")
    keys = read_json(bundle / "judge/keys.json")
    attempts = unique_index(answers["rows"], "id")
    check(set(attempts) <= {r["id"] for r in rows}, "存在卷外作答")
    supplied = []
    verified_assets = set()
    report = defaultdict(lambda: dict(planned=0, submitted=0, hits=0))
    for n, (row, key) in enumerate(zip(rows, keys, strict=True), 1):
        iid = row["id"]
        check(iid == f"S{n:03d}" and row["item_id"] == key["item_id"], "题号不一致")
        task = read_json(bundle / "packets" / (iid + ".json"))
        check(canonical_hash(task) == row["input_sha256"], "题面有变动")
        for filename in set(assets(task)) - verified_assets:
            read_asset(bundle / "packets", filename)
            verified_assets.add(filename)
        supplied.append(dict(item_id=row["item_id"], case_id=row["case_id"], **task))
        answer = attempts.get(iid, {}).get("answer")
        for part in (key["source"], "all"):
            report[part]["planned"] += 1
            report[part]["submitted"] += int(answer is not None)
            report[part]["hits"] += int(correct(key, answer))
    check(canonical_hash([supplied, keys]) == spec["source_sha256"], "题面或答案指纹不符")
    return dict(report)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    build = commands.add_parser("prepare")
    build.add_argument("--root", type=Path, required=True)
    build.add_argument("--out", type=Path, required=True)
    grade = commands.add_parser("score")
    grade.add_argument("--bundle", type=Path, required=True)
    grade.add_argument("--answers", type=Path, required=True)
    args = cli.parse_args()
    if args.command == "prepare":
        print(f"已生成 {prepare(args.root, args.out)} 道原盘题")
    else:
        print(json.dumps(score(args.bundle, read_json(args.answers)), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
