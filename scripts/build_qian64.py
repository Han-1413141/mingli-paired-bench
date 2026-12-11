"""Recover the nine objective questions and three finalist papers in Qian64 round one."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from urllib.request import Request, urlopen

from build_shusquare import REGISTRY, digest, pillars_from_rows, write_json

CASE_ID = "C802"
NUMERALS = "一二三四五六七八九十"


def parse_html(raw):
    try:
        from bs4 import BeautifulSoup
    except ImportError as error:
        raise SystemExit("此来源适配器需要 beautifulsoup4，请先安装。") from error
    return BeautifulSoup(raw, "html.parser")


def html_pages(source, snapshots=None):
    pages = {}
    for page_no, entry in source["archives"].items():
        if snapshots:
            raw = (snapshots / entry["snapshot_filename"]).read_bytes()
        else:
            request = Request(entry["raw_archive_url"], headers={"User-Agent": "mingli-paired-bench/0.1"})
            with urlopen(request, timeout=35) as response:
                raw = response.read(3_000_001)
        if len(raw) > 3_000_000 or not raw:
            raise ValueError("乾网存档大小异常")
        pages[page_no] = parse_html(raw)
    return pages


def get_post(pages, page, pid):
    nodes = pages[str(page)].select(f"td#postmessage_{pid}")
    if len(nodes) != 1:
        raise ValueError(f"未找到唯一的乾网原帖 {pid}")
    return nodes[0]


def compile_round(pages, source):
    post = get_post(pages, 1, source["opening_post"])
    body = re.sub(r"\s+", "", post.get_text("", strip=True))
    birth = re.search(r"阳历[:：](\d{4})年(\d+)月(\d+)日(\d+)时(\d+)分", body)
    if not birth or "乾造" not in body:
        raise ValueError("原文缺少公历时间或性别")
    case = {"case_id": CASE_ID, "year": 2015, "split_cluster": "QIAN2015R1",
            "profile": {"gender": "male", "birth": {
                **dict(zip(("year", "month", "day", "hour", "minute"), map(int, birth.groups()))),
                "approximate": False, "dst": None}}}
    marked = []
    for font in post.select("font[color=magenta]"):
        selected = re.match(r"^([ABCD])", font.get_text("", strip=True))
        if selected:
            marked.append(selected[1])
    if len(marked) != 9:
        raise ValueError("需要九个原帖以特号字标识的客观答案")
    items, keys = [], []
    for idx, correct in enumerate(marked):
        start, end = NUMERALS[idx:idx + 2]
        section = body.split(start + "：", 1)[1].split(end + "：", 1)[0]
        # Inline full-width parentheses in the published options were added as
        # feedback. Remove the feedback without displaying colour or the key.
        section = re.sub(r"（[^（）]*）", "", section)
        fields = re.fullmatch(r"(.+?)A(.+?)[；;]B(.+?)[；;]C(.+?)[；;]D(.+?)[。.]?", section)
        if not fields:
            raise ValueError(f"乾网第{idx + 1}题的选项格式改变")
        stem, *choices = fields.groups()
        qid = f"QIAN2015R1-{idx + 1:02d}"
        items.append(dict(case_id=CASE_ID, item_id=qid, question_no=idx + 1,
                          year=2015, official_group="QIAN2015R1", question=stem,
                          options=dict(zip("ABCD", choices)), option_order_locked=True, weight=8))
        keys.append(dict(item_id=qid, accepted_answers=[correct], answer_source="organizer_marked_option"))
    scripts = {}
    for placement, refs in source["finalists"].items():
        paper = get_post(pages, refs["paper_page"], refs["paper_post"])
        script = re.sub(r"\s+", "", paper.get_text("", strip=True))
        if placement == "first":
            match = re.match(r"([A-D]{9})(?![A-D])", script)
            letters = list(match[1]) if match else []
        elif placement == "second":
            letters = [match[1] for match in re.finditer(r"[1-9]([A-D])", script.split("10", 1)[0])]
        else:
            questions = script.split("一：", 1)[1].split("十：", 1)[0]
            letters = re.findall("[A-D]", questions)
        if len(letters) != 9:
            raise ValueError(f"选手原卷需要九个字母 ({placement})")
        scripts[placement] = [
            dict(item_id=item["item_id"], answer=letter, matches_published_letter=letter == marked[i])
            for i, (item, letter) in enumerate(zip(items, letters))
        ]
        matches = sum(row["matches_published_letter"] for row in scripts[placement])
        points = refs["written_points"]
        grade = get_post(pages, refs["grade_page"], refs["grade_post"]).get_text("", strip=True)
        if (matches != refs["single_choice_correct"] or refs["official_score"] != matches * 8 + points
                or f"计{refs['official_score']}分" not in re.sub(r"\s+", "", grade)):
            raise ValueError(f"原帖分项和复算不一致 ({placement})")
    pillars = re.search(r"乾造([甲乙丙丁戊己庚辛壬癸]{4})([子丑寅卯辰巳午未申酉戌亥]{4})藏干", body)
    if not pillars:
        raise ValueError("原帖没有完整四柱")
    return case, items, keys, scripts, pillars_from_rows(*pillars.groups())


def build(output, snapshots=None):
    source = json.loads(REGISTRY.read_text(encoding="utf-8"))["qian64_2015_round1"]
    pages = html_pages(source, snapshots)
    case, items, keys, scripts, pillars = compile_round(pages, source)
    if digest([case, items, keys, scripts, pillars]) != source["extracted_data_sha256"]:
        raise ValueError("与登记的原题、答卷摘要不符")
    packet = dict(case_id=CASE_ID, reference_year=2015, track="bazi",
                  chart={"gender": "male", "four_pillars_year_to_hour": pillars},
                  questions=[{k: row[k] for k in ("item_id", "question", "options")} for row in items])
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "bazi-packet.json", packet)
    write_json(output / "cases.jsonl", [case], lines=True)
    write_json(output / "items.jsonl", items, lines=True)
    write_json(output / "keys.jsonl", keys, lines=True)
    write_json(output / "subsets.json", {"qian64_9": [row["item_id"] for row in items]})
    write_json(output / "human-scripts.json", scripts)
    print(json.dumps(dict(cases=1, single_choice_items=len(items), papers=len(scripts))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="用乾网当期论坛存档在本地重建九道八字单选题")
    parser.add_argument("--output", type=Path, required=True, help="尚不存在的本地输出目录")
    parser.add_argument("--snapshots", type=Path, help="可选，五页存档原始 HTML 所在目录")
    args = parser.parse_args()
    build(args.output, args.snapshots)
