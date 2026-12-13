"""Build the reviewed contest papers, with one independent question per model request."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import tempfile
from pathlib import Path

from .charts import build_chart_directory, read_view
from .views import (canonical_hash, form_keys_sha256, labels, option_orders, read_json, read_rows,
                    shared_facts, unique_index, write_json)

DATA = Path(__file__).resolve().parents[2] / "data"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
NEUTRAL_STEMS = {
    "Q103": "命主的父亲在哪一段年份去世？",
    "Q208": "命主的父亲在哪一段年份去世？",
    "Q547": "命主的母亲在哪一年去世？",
}
# Keep the contest year and age cues, but omit the personal form of address.
ANONYMIZED_STEMS = {
    "Q336": "这位 1970 年出生的命主，他的婚姻状况与学历高低如何？",
    "Q339": "这位 1970 年出生的命主，去年 2020 年发生的事项中哪一项是正确的？",
    "Q340": "这位 1970 年出生的命主，目前虚岁 52 岁，自身健康状况如何？",
}
NEUTRAL_OPTIONS = {
    "Q143": ["1999 年", "2000 年", "2003 年立秋前", "2004 年"],
    "Q144": ["2004 年", "2005 年", "2006 年", "2009 年"],
}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def registry(data=DATA):
    table = data / "protocols/contest-review.csv"
    book = read_json(data / "protocols/china-time.json")
    normalized = table.read_bytes().replace(b"\r\n", b"\n")
    check(hashlib.sha256(normalized).hexdigest() == book["review_sha256"], "逐题审查表发生变动")
    with table.open(encoding="utf-8-sig", newline="") as fh:
        rows = unique_index(list(csv.DictReader(fh)), "source_id")
    accepted = set()
    for paper in ("main", "recorded", "secondary", "source_charts"):
        spec = book[paper] if paper == "source_charts" else book["papers"][paper]
        prefix = "" if paper == "source_charts" else "hkjfma/item/"
        planned = {prefix + q for q in spec["item_ids"]}
        check(len(planned) == len(spec["item_ids"]) and not planned & accepted, "重复计入试题")
        check(planned == {k for k, v in rows.items() if v["paper"] == paper}, "资格清单与审查表不一致")
        accepted.update(planned)
    check(len(rows) == book["original_questions"] and len(accepted) == book["eligible"], "总数不一致")
    check(set(book["papers"]["timing"]["item_ids"]) <= set(book["papers"]["main"]["item_ids"]),
          "定年题必须来自主卷")
    return book


def selected(root, paper, book):
    spec = book["papers"][paper]
    check(read_json(root / "summary.json")["source_commit"] == book["source_commit"], "请使用登记的原题版本")
    raw = [unique_index(read_rows(root / path), name) for path, name in (
        ("cases.jsonl", "case_id"), ("items.jsonl", "item_id"), ("keys.jsonl", "item_id"))]
    qids = spec["item_ids"]
    items = [raw[1][q] for q in qids]
    keys = [raw[2][q] for q in qids]
    cases = [raw[0][cid] for cid in sorted({i["case_id"] for i in items})]
    check(canonical_hash([cases, items, keys]) == spec["source_sha256"], "题目、出生资料或参考答案发生变动")
    for case in cases:
        b = case["profile"]["birth"]
        check(b["timezone"] in {"Asia/Shanghai", "Asia/Hong_Kong", "Asia/Taipei", "Asia/Macau"}
              and b["place"] and not case["paired_issues"], "出生资料不符合本卷要求")
        if paper in ("main", "timing"):
            check(b["utc_offset"] == "+08:00" and b["dst"] is False, "主卷不做时制换算")
        if paper in ("recorded", "timing"):
            branch = BRANCHES[((b["hour"] + 1) // 2) % 12]
            check(re.search(branch + "[时時]", b["raw"]), "缺少原文时辰")
    for item, key in zip(items, keys):
        check(not item["depends_on_item_ids"] and not item["source_issues"], "单题缺少必要信息")
        check(len(key["accepted_answers"]) == 1 and key["accepted_answers"][0] in labels(item),
              "单选题必须有唯一认可选项")
        check(item["answer_source"] == ("secondary" if paper == "secondary" else "official"),
              "答案来源不符")
    return cases, items, keys


def common_input(case, item):
    qid = item["item_id"]
    b = case["profile"]["birth"]
    stem = ANONYMIZED_STEMS.get(qid) or NEUTRAL_STEMS.get(qid, item["question"])
    options = item["options"]
    if qid in NEUTRAL_OPTIONS:
        options = dict(zip(labels(item), NEUTRAL_OPTIONS[qid], strict=True))
    context = shared_facts(case, "neutral-facts")
    if qid == "Q097":
        context.append("1992 年，命主和一位男性合作做生意。")
    dates = " ".join([stem, *options.values(), *context])
    years = sorted({int(x) for x in re.findall(r"(?<!\d)(?:18|19|20)\d{2}(?!\d)", dates)
                    if b["year"] <= int(x) <= item["year"]})
    # A year alone never establishes whether the event preceded that year's birthday.
    ages = {str(y): [max(0, y - b["year"] - 1), y - b["year"]] for y in years}
    task = {"性别": {"male": "男", "female": "女"}[case["profile"]["gender"]],
            "公历出生年": b["year"], "比赛年份": item["year"], "问题": stem}
    if ages:
        task["各年可能的周岁范围（不含虚岁）"] = ages
    if context:
        task["已知背景"] = context
    return task, options


def render(out, paper, cases, items, keys, charts_dir, spec, order="balanced", seed=20261213, rotation=0):
    by_case = unique_index(cases, "case_id")
    views = {cid: {t: read_view(charts_dir, cid, t) for t in ("bazi", "ziwei")} for cid in by_case}
    engine = read_json(charts_dir / "index.json")["engine"]
    check(canonical_hash(views) == spec["chart_sha256"].get(engine), "排盘版本或盘面与本卷登记值不符")
    orders = option_orders(items, order, seed=seed, rotation=rotation)
    original, shown, plan = {}, {}, []
    for item in items:
        qid, cid = item["item_id"], item["case_id"]
        task, options = common_input(by_case[cid], item)
        mapping = dict(zip(labels(item), orders[qid], strict=True))
        original[qid] = {**task, "选项": options}
        shown[qid] = {**task, "选项": {letter: options[key] for letter, key in mapping.items()}}
        plan.append(dict(item_id=qid, case_id=cid, year=item["year"], official_group=item["official_group"],
                         bootstrap_cluster=by_case[cid]["split_cluster"], order_locked=item["option_order_locked"],
                         points=1, display_to_option_id={k: f"{qid}.{v}" for k, v in mapping.items()}))
    key_rows = unique_index(keys, "item_id")
    keys_sha256 = form_keys_sha256(plan, key_rows)
    out.mkdir(parents=True, exist_ok=False)
    (out / "judge").mkdir()
    with (out / "judge/keys.jsonl").open("x", encoding="utf-8", newline="\n") as fh:
        for row in key_rows.values():
            print(json.dumps(row, ensure_ascii=False), file=fh)
    for track in ("bazi", "ziwei"):
        folder = out / track
        (folder / "packets").mkdir(parents=True)
        digests = {}
        for row in plan:
            qid, cid = row["item_id"], row["case_id"]
            task = {"命盘": views[cid][track], **shown[qid]}
            write_json(folder / "packets" / (qid + ".json"), task)
            digests[qid] = canonical_hash(task)
        form = dict(schema="mingli-paired-form/2", subset="china_time_" + paper, track=track,
                    engine=engine, form=order, seed=seed, rotation=rotation, items=plan,
                    keys_sha256=keys_sha256, source_questions_sha256=canonical_hash(original),
                    ordered_questions_sha256=canonical_hash(shown), packet_sha256=digests,
                    chart_sha256={cid: canonical_hash(pair[track]) for cid, pair in views.items()},
                    unit="one_question", calendar_anchor="birth-year", edition="china-time-1")
        form["form_id"] = canonical_hash(form)
        write_json(folder / "form.json", form)
    return len(plan)


def prepare(root, out, paper="main", charts=None, node_dir=None, order="balanced", seed=20261213, rotation=0):
    book = registry()
    cases, items, keys = selected(root, paper, book)
    check(not out.exists(), "请指定新的输出目录，旧答卷不会被覆盖")
    with tempfile.TemporaryDirectory() as tmp:
        if charts is None:
            charts = Path(tmp) / "charts"
            build_chart_directory(cases, charts, node_dir=node_dir or Path.cwd())
        return render(out, paper, cases, items, keys, charts, book["papers"][paper], order, seed, rotation)


def main():
    parser = argparse.ArgumentParser(description="按命理比赛原题出卷，每份输入仅含一题和一种盘。")
    parser.add_argument("--root", required=True, type=Path, help="mingli_paired.build 输出目录")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--charts", type=Path, help="可复用已核对的自研 CLI 或开源引擎净盘目录")
    parser.add_argument("--node-dir", type=Path, default=Path.cwd())
    parser.add_argument("--paper", choices=("main", "timing", "recorded", "secondary"), default="main")
    parser.add_argument("--order", choices=("balanced", "original"), default="balanced")
    parser.add_argument("--seed", default=20261213, type=int)
    parser.add_argument("--rotation", default=0, type=int)
    args = parser.parse_args()
    n = prepare(**vars(args))
    print(f"{args.paper} · {n} 道原题 · 八字和紫微各一份。只把 packets 中的单个文件交给模型。")


if __name__ == "__main__":
    main()
