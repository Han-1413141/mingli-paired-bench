"""Recover the 1st and 4th Shusquare BaZi contests. Read only public or local HTML."""
from __future__ import annotations

import argparse
import html
import json
import re
import unicodedata
from pathlib import Path
from urllib.request import Request, urlopen

from build_shusquare import digest, pillars_from_rows, write_json

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "data/sources/shusquare-series.json"
STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
LETTERS = "ABCDE"


def normal(text):
    return " ".join(unicodedata.normalize("NFKC", text).split())


def load_pages(meta, directory):
    from bs4 import BeautifulSoup
    pages = {}
    for page in sorted({ref["page"] for ref in meta["posts"].values()}):
        name = f"r{meta['round']}p{page}.html"
        if directory:
            raw = (directory / name).read_bytes()
        else:
            url = f"https://forum.shusquare.com/forum.php?mod=viewthread&tid={meta['tid']}&extra=&page={page}"
            req = Request(url, headers={"User-Agent": "mingli-paired-bench/0.1"})
            with urlopen(req, timeout=30) as response:
                raw = response.read(3_000_001)
        if len(raw) > 3_000_000:
            raise ValueError("原页大小异常")
        pages[page] = BeautifulSoup(raw, "html.parser")
    posts = {}
    for name, ref in meta["posts"].items():
        found = pages[ref["page"]].select(f"td#postmessage_{ref['pid']}")
        if len(found) != 1:
            raise ValueError(f"原帖不可读 {ref['pid']}")
        node = found[0]
        for quote in node.select("blockquote"):
            quote.decompose()
        flat = node.get_text(" ", strip=True)
        if "<FONT" in flat.upper() or "<PRE" in flat.upper():
            node = BeautifulSoup(html.unescape(flat), "html.parser")
        posts[name] = node
    return posts


def compact(node):
    return normal(node.get_text(" ", strip=True))


def labelled_options(text):
    return {m[1]: m[2].strip() for m in re.finditer(r"([A-E])\s*\(\s*([^()]+?)\s*\)", text)}


def single_letter(options, selected_text):
    found = [label for label, value in options.items() if value == selected_text.strip()]
    if len(found) != 1:
        raise ValueError("选项与单一来源答案未能对应")
    return found[0]


def numbered(text, last):
    pattern = r"(?<![\d])([1-9]|1\d)\s*[.]?\s*(?=[^\x00-\x7f])"
    headings = []
    for m in re.finditer(pattern, text):
        if int(m[1]) == len(headings) + 1:
            headings.append(m)
            if len(headings) == last:
                break
    if len(headings) != last:
        raise ValueError("原文题号缺失")
    return {i + 1: text[m.end():headings[i + 1].start() if i + 1 < last else len(text)].strip()
            for i, m in enumerate(headings)}


def first_round(posts):
    original = compact(posts["questions"])
    birthday = re.match(r"公历出生时间:\s*(\d+)年(\d+)月(\d+)日(\d+)时(\d+)分坤造", original)
    chart_rows = re.search(rf"([{STEMS}]{{4}})\s+([{BRANCHES}]{{4}})", original)
    if not birthday or not chart_rows:
        raise ValueError("找不到公历出生资料")
    birth = tuple(map(int, birthday.groups()))
    pillars = pillars_from_rows(*chart_rows.groups(), reverse=True)
    text = original[original.index("1."):].split("以上", 1)[0]
    blocks = numbered(text, 10)
    marked = []
    for tag in posts["key"].select("font[color=red]"):
        label = re.fullmatch(r"\(\s*([^()]+?)\s*\)", normal(tag.get_text(" ", strip=True)))
        if label:
            marked.append(label[1].strip())
    if len(marked) != 10:
        raise ValueError("公布答案标记数有变")
    paper_a = re.findall(r"(?<!\d)(\d{1,2})\s*([A-E])(?![A-Z])", compact(posts["paper_a"]))
    paper_b = numbered(compact(posts["paper_b"]), 10)
    if [int(num) for num, value in paper_a] != list(range(1, 11)):
        raise ValueError("甲卷答项不全")
    rows = []
    scripts = {"first_a": [], "first_b_letter": [], "first_b_text": []}
    for i, block in blocks.items():
        opts = labelled_options(block)
        if len(opts) < 2 or "".join(opts) != LETTERS[:len(opts)]:
            raise ValueError(f"第{i}题选项不齐")
        stem = re.split(r"[A-E]\s*\(", block, maxsplit=1)[0].strip()
        letter = single_letter(opts, marked[i - 1])
        rows.append((i, stem, opts, letter, "organizer_marked_option"))
        scripts["first_a"].append(paper_a[i - 1][1])
        # The second paper has an internal mismatch between letter and text.
        # Preserve its written answer text and record the independent letter score.
        raw = labelled_options(paper_b[i])
        if len(raw) != 1:
            raise ValueError("乙卷并非每题单一作答")
        written_letter, written_text = next(iter(raw.items()))
        scripts["first_b_letter"].append(written_letter)
        scripts["first_b_text"].append(single_letter(opts, written_text))
    return birth, pillars, rows, scripts


def fourth_round(posts):
    source = compact(posts["chart"])
    civil = re.search(r"國曆:\s*(\d+)\s*年\s*(\d+)\s*月\s*(\d+)\s*日", source)
    clock = re.search(r"(\d{1,2}):(\d\d)am", source, re.I)
    stems = re.search(rf"([{STEMS}](?:\s+[{STEMS}]){{3}})\s+\d+\s*~", source)
    branches = re.search(rf"([{BRANCHES}](?:\s+[{BRANCHES}]){{3}})\s+\d+\s*~", source)
    if not all((civil, clock, stems, branches)):
        raise ValueError("第四期公历资料或原盘行缺失")
    y, m, d = map(int, civil.groups())
    birth = (y + 1911, m, d, *map(int, clock.groups()))
    pillars = pillars_from_rows(stems[1].replace(" ", ""), branches[1].replace(" ", ""), reverse=True)
    blocks = numbered(compact(posts["questions"]).split("選擇題", 1)[-1], 8)
    judge = numbered(compact(posts["award"]).split("選擇題", 1)[-1], 8)
    # The public key is a biographical narrative. These are local spellings
    # of the five independently mapped choices, never taken from the winner.
    # Other papers supply machine-readable spellings only. The registry lists
    # the narrative passages the mapping was reviewed against.
    sample_a = posts["spelling_a"].select("font[color=red]")
    sample_b = posts["spelling_b"].select("font[color=red]")
    sample_c = posts["spelling_c"].select("font[color=red]")
    sample_d = re.search(r"論生男女\s*\?\s*([^\s]+)\s+乙", compact(posts["spelling_d"]))
    if not sample_d:
        raise ValueError("无法还原原选项文字")
    mapped = {1: normal(sample_a[0].get_text("", strip=True)),
              2: normal(sample_b[1].get_text("", strip=True)),
              3: normal(sample_c[2].get_text("", strip=True)),
              5: normal(sample_a[7].get_text("", strip=True)), 7: sample_d[1]}
    scripts = {"winner": []}
    rows = []
    for i in (1, 2, 3, 5, 7):
        parts = re.match(r"([^?]+\?)\s*\(([^)]+)\)", blocks[i])
        if not parts:
            raise ValueError(f"未能解析第四期第{i}题")
        opts = dict(zip(LETTERS, [piece.strip() for piece in parts[2].split("/")]))
        marked = re.search(r">>\s*([^()]+?)\s*\((不對|對)\)", judge[i])
        if not marked:
            raise ValueError("找不到优胜卷逐题批注")
        selection = single_letter(opts, marked[1])
        key = single_letter(opts, mapped[i])
        if (marked[2] == "對") != (key == selection):
            raise ValueError("独立归类与主持人对该选手的逐项批注不符")
        origin = "curator_mapped_organizer_narrative"
        rows.append((i, parts[1], opts, key, origin))
        scripts["winner"].append(selection)
    return birth, pillars, rows, scripts


def extract(meta, posts):
    n = meta["round"]
    birth, pillars, rows, scripts = (first_round if n == 1 else fourth_round)(posts)
    cid = meta["case_id"]
    birth_record = dict(zip(("year", "month", "day", "hour", "minute"), birth))
    birth_record.update(approximate=False, dst=None)
    case = dict(case_id=cid, year=2009, split_cluster=f"SHU2009R{n}",
                profile=dict(gender="female", birth=birth_record))
    items, keys, papers = [], [], {k: [] for k in scripts}
    for index, (num, stem, choices, key, origin) in enumerate(rows):
        qid = f"SHU2009R{n}-{num:02d}"
        items.append(dict(case_id=cid, item_id=qid, year=2009, official_group=f"SHU2009R{n}",
                          question_no=num, question=stem, options=choices, option_order_locked=True, weight=1))
        keys.append(dict(item_id=qid, accepted_answers=[key], answer_source=origin))
        for name, answers in scripts.items():
            value = answers[index]
            papers[name].append(dict(item_id=qid, answer=value, matches_published_letter=value == key))
    return case, pillars, items, keys, papers


def build(meta, output, snapshots):
    posts = load_pages(meta, snapshots)
    for k, node in posts.items():
        if digest(compact(node)) != meta["posts"][k]["visible_sha256"]:
            raise ValueError(f"帖子 {k} 的内容发生变化")
    result = extract(meta, posts)
    if digest(result) != meta["extracted_data_sha256"]:
        raise ValueError("重建的题面或答卷和核验版本不一致")
    case, pillars, items, keys, papers = result
    scores = {name: sum(x["matches_published_letter"] for x in paper) for name, paper in papers.items()}
    if scores != meta["recomputed_counts"]:
        raise ValueError("复算分数与索引不一致")
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "items.jsonl", items, lines=True)
    write_json(output / "cases.jsonl", [case], lines=True)
    write_json(output / "keys.jsonl", keys, lines=True)
    write_json(output / "human-scripts.json", papers)
    write_json(output / "subsets.json", {meta["subset"]: [x["item_id"] for x in items]})
    packet = dict(case_id=case["case_id"], reference_year=2009, track="bazi",
                  chart=dict(gender="female", four_pillars_year_to_hour=pillars),
                  questions=[{k: row[k] for k in ("item_id","question","options")} for row in items])
    write_json(output / "bazi-packet.json", packet)
    print(json.dumps(dict(round=meta["round"], cases=1, single_choice_items=len(items), counts=scores)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="从术数纵横同系列原帖重建本地题包")
    parser.add_argument("--round", type=int, choices=(1, 4), required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--snapshots", type=Path)
    args = parser.parse_args()
    registry = json.loads(INDEX.read_text(encoding="utf8"))
    build(registry["rounds"][str(args.round)], args.output, args.snapshots)
