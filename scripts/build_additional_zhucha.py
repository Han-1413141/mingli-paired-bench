"""Rebuild and score the five two-part questions in the archived 2002 Xici contest."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "data/sources/other-contests.json"
GROUP = "ZHUCHA2002"
STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
PAIR = f"[{STEMS}][{BRANCHES}]"
CYCLE = [STEMS[i % 10] + BRANCHES[i % 12] for i in range(60)]
CASE_HEADER = r"([一二三四五])、([乾坤])造"
SUPPORTED_FIELDS = ["parent", "event_year_ganzhi"]


def write_json(path, data, lines=False):
    if lines:
        body = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in data)
    else:
        body = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    path.write_text(body, encoding="utf-8")


def fingerprint(data):
    encoded = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def segment_charts(text):
    parts = re.split(CASE_HEADER, text)
    if "".join(parts[1::3]) != "一二三四五":
        raise ValueError("原卷或揭晓段未找到依次列出的五例")
    return list(zip(parts[2::3], parts[3::3]))


def parse_published_scores(announcement):
    block = announcement.split("未按分数高低排名。", 1)[1].split("现将答案公布如下", 1)[0]
    rows = re.findall(r"(?:^|\n)(\d+)、\s*([^：:\n]+)[：:](\d+)(?:分)?([^\n]*)", block)
    if [int(row[0]) for row in rows] != list(range(1, 15)):
        raise ValueError("未能逐人重建14份历史成绩")
    return [{"screen_name": name, "reported_score": int(points), "organizer_note": note.strip("。 ")}
            for _, name, points, note in rows]


def read_replies(lines, names, announcement_time):
    posts = defaultdict(list)
    bounds = [i for i, line in enumerate(lines) if line == "回应人:"] + [len(lines)]
    for start, end in zip(bounds, bounds[1:]):
        name, marker, stamp = lines[start + 1:start + 4]
        if marker != "发表日期:":
            raise ValueError("原页回帖时间标记改变")
        if name in names and stamp < announcement_time:
            posts[name].append({"timestamp": stamp, "text": "\n".join(lines[start + 4:end])})
    if set(posts) != set(names):
        raise ValueError("原表中的答题账号无法全部对应到揭晓前的回帖")
    return dict(posts)


def next_single_reply(replies, timestamp):
    matches = [(name, row) for name, posts in replies.items() for row in posts
               if row["timestamp"] == timestamp]
    if len(matches) != 1:
        raise ValueError("时间戳没有对应到唯一的揭晓前答卷")
    return matches[0]


def normalize_fields(line):
    parent = re.findall(r"(?:克|丧)(父|母)|[，,](父|母)(?:$|[。.])", line)
    parents = [first or second for first, second in parent]
    years = re.findall(rf"({PAIR})(?:丧|克|年)", line)
    arabic = re.findall(r"(?<!\d)(\d{2})年", line)
    if not years and len(arabic) == 1:
        years = [CYCLE[(1900 + int(arabic[0]) - 4) % 60]]
    if len(set(years)) != 1 or len(parents) != 1:
        raise ValueError("所选人类答卷的亲属或年份不唯一")
    return {"parent": parents[0], "event_year_ganzhi": years[0]}


def score_rows(keys, predictions):
    expected = {row["item_id"]: row for row in keys}
    if len(expected) != 5 or set(expected) != {f"{GROUP}-{i:02d}" for i in range(1, 6)}:
        raise ValueError("需要五道题的唯一答案")
    answers = {}
    for row in predictions:
        ident = row.get("item_id")
        if ident in answers or ident not in expected:
            raise ValueError(f"题号重复或不在本卷范围内 {ident}")
        for field, allowed in (("parent", ("父", "母")), ("event_year_ganzhi", CYCLE)):
            if row.get(field) is not None and row[field] not in allowed:
                raise ValueError(f"{ident} 的 {field} 不是约定的单一值")
        answers[ident] = row
    parts = []
    for ident, key in expected.items():
        answer = answers.get(ident, {})
        parent = int(answer.get("parent") == key["parent"])
        year = int(answer.get("event_year_ganzhi") == key["event_year_ganzhi"])
        parts.append({"item_id": ident, "parent_match": parent, "year_match": year,
                      "points": 5 * parent + 15 * year})
    return {"submitted_items": len(answers), "max_points": 100,
            "points": sum(entry["points"] for entry in parts), "items": parts}


def parse_archive(raw, source):
    soup = BeautifulSoup(raw.decode("utf-8"), "html.parser")
    doc_id = soup.select_one("form input[name=id]")
    if doc_id is None or doc_id.get("value") != str(source["original_doc_id"]):
        raise ValueError("原帖号与登记不符")
    lines = soup.get_text("\n", strip=True).splitlines()
    opening = "\n".join(lines[:lines.index("回应人:")])
    official_text = "\n".join(lines[lines.index(source["answer_timestamp"]) + 1:])
    official_text = official_text.split("第一期八字擂台赛结束", 1)[0]
    if "每题20分" not in opening or "得5分" not in opening or "得15分" not in opening:
        raise ValueError("赛前分值说明不完整")
    published = parse_published_scores(official_text)
    names = [row["screen_name"] for row in published]
    replies = read_replies(lines, names, source["answer_timestamp"])
    birth_start = lines.index("出生时间", lines.index(source["supplement_timestamp"]))
    birth_dates = [re.fullmatch(rf"{i}、([^。]+)。", lines[birth_start + i])[1] for i in range(1, 6)]
    parent_match = re.search(r"这五个命例其实都是克([父母])", official_text)
    if parent_match is None:
        raise ValueError("主持人公布的亲属栏无法识别")
    parent = parent_match[1]
    cases, items, keys, packets = [], [], [], []
    for index, ((sex_mark, opening_chart), (key_mark, result)) in enumerate(zip(
            segment_charts(opening), segment_charts(official_text.split("理论分析如下", 1)[1])), 1):
        case_id = f"ZHUCHA-C{index:02d}"
        item_id = f"{GROUP}-{index:02d}"
        condensed = re.sub(r"\s+", "", opening_chart)
        chart = re.search(rf"八字：((?:{PAIR}){{4}})", condensed)
        luck = re.search(rf"大运：((?:{PAIR}){{8}})([0-9]+)", condensed)
        if sex_mark != key_mark or not chart or not luck:
            raise ValueError(f"第{index}例的性别、四柱或大运没有对应")
        years = re.findall(r"(?<!\d)((?:19|20)\d{2})(?!\d)", opening_chart)
        if len(years) != 8:
            raise ValueError(f"第{index}例的大运年份不足八组")
        start = re.search(r"命主从(.*?)开始行大运，于(.*?)交运", condensed)
        if start is None:
            raise ValueError(f"第{index}例的起运说明无法识别")
        original_chart = {"age_at_first_luck_cycle": start[1], "luck_cycle_change_date": start[2],
                          "gender": "female" if sex_mark == "坤" else "male",
                          "four_pillars_year_to_hour": re.findall(PAIR, chart[1]),
                          "luck_cycles": [{"ganzhi": pair, "start_year": int(year)}
                               for pair, year in zip(re.findall(PAIR, luck[1]), years)]}
        explanation = result.strip().splitlines()[-1]
        year_matches = re.findall(rf"流年({PAIR})|({PAIR})年", explanation)
        unique_years = {after or before for after, before in year_matches}
        if len(unique_years) != 1 or not unique_years.issubset(CYCLE):
            raise ValueError(f"第{index}例的揭晓年份无法唯一辨认")
        question = "此例中父母哪一方先去世？事发于哪个干支年？"
        cases.append({"case_id": case_id, "year": 2002, "official_group": GROUP,
                      "chart": original_chart, "organizer_birth_date_supplement": birth_dates[index - 1],
                      "clock_basis_reported": "北京时间", "birth_minute": None, "birthplace": None})
        items.append({"item_id": item_id, "case_id": case_id, "year": 2002, "question_no": index,
                      "official_group": GROUP, "question": question, "response_fields": SUPPORTED_FIELDS,
                      "item_type": "structured_two_field", "weight": 20})
        keys.append({"item_id": item_id, "parent": parent, "event_year_ganzhi": unique_years.pop()})
        packets.append({"item_id": item_id, "chart": original_chart, "question": question,
                        "response_fields": SUPPORTED_FIELDS})
    supplemented_packets = [{**packet, "organizer_lunar_date": date, "clock_basis": "北京时间"}
                            for packet, date in zip(packets, birth_dates)]
    strict_papers = []
    for ref in source["single_answer_papers"]:
        name, post = next_single_reply(replies, ref["timestamp"])
        statements = [line for line in post["text"].splitlines()
                      if re.match(r"^(?:[12345一二三四五]|[《〈][一二三四五][》〉])", line)
                      and ("年" in line or "丧" in line)]
        if len(statements) != 5:
            raise ValueError("所选独立答卷没有五个题号")
        predictions = [{"item_id": item["item_id"], **normalize_fields(line)}
                       for item, line in zip(items, statements)]
        strict_papers.append({**ref, "screen_name": name, "responses": predictions, "strict": score_rows(keys, predictions)})
    return {"cases.jsonl": cases, "items.jsonl": items, "keys.jsonl": keys,
            "human-scores.json": published, "human-source-replies.json": replies,
            "human-strict-papers.json": strict_papers, "bazi-packets.json": packets,
            "bazi-packets-with-supplement.json": supplemented_packets}


def build(output, snapshot=None):
    source = json.loads(REGISTRY.read_text(encoding="utf-8"))["zhucha_2002_round1"]
    if output.resolve().is_relative_to(ROOT):
        raise ValueError("原始材料和本地重建输出应位于公开项目目录之外")
    if snapshot:
        raw = snapshot.read_bytes()
    else:
        with urlopen(Request(source["archive_url"], headers={"User-Agent": "mingli-paired-bench"}),
                     timeout=30) as response:
            raw = response.read(3_000_001)
    if not 0 < len(raw) <= 3_000_000:
        raise ValueError("原页面大小异常")
    data = parse_archive(raw, source)
    # Full HTML contains transient email-obfuscation metadata. Pin the normalized
    # questions, keys, charts, actual scores and selected clear responses.
    normalized = {name: rows for name, rows in data.items() if name != "human-source-replies.json"}
    if fingerprint(normalized) != source["normalized_sha256"]:
        raise ValueError("与已核对的原卷、原分或五份结构化答卷不符")
    output.mkdir(parents=True, exist_ok=False)
    for name, rows in data.items():
        write_json(output / name, rows, name.endswith(".jsonl"))
    print(json.dumps({"cases": len(data["cases.jsonl"]), "structured_questions": len(data["keys.jsonl"]),
                      "historical_scores": len(data["human-scores.json"]),
                      "strict_human_papers": len(data["human-strict-papers.json"])}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)
    build_parser = subparsers.add_parser("build")
    build_parser.add_argument("--output", type=Path, required=True)
    build_parser.add_argument("--snapshot", type=Path)
    score_parser = subparsers.add_parser("score")
    score_parser.add_argument("--keys", type=Path, required=True)
    score_parser.add_argument("--predictions", type=Path, required=True)
    args = parser.parse_args()
    if args.action == "build":
        build(args.output, args.snapshot)
    else:
        def read_rows(path):
            return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

        print(json.dumps(score_rows(read_rows(args.keys), read_rows(args.predictions)), ensure_ascii=False))
