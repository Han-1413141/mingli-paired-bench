"""Build the 2009 Shusquare BaZi round from the organizer's public forum posts."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "data" / "sources" / "external-audit.json"
CASE_ID = "C801"
LETTERS = "ABCDE"


def digest(data):
    encoded = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode()).hexdigest()


class PostText(HTMLParser):
    """Read visible text of one post. Drop nested quotes and UI outside its cell."""

    def __init__(self, post_id):
        super().__init__(convert_charrefs=True)
        self.post_id = f"postmessage_{post_id}"
        self.active = False
        self.quote_depth = 0
        self.found = 0
        self.fragments = []

    def handle_starttag(self, tag, attrs):
        if tag == "td" and dict(attrs).get("id") == self.post_id:
            self.active = True
            self.found += 1
        if self.active and tag == "blockquote":
            self.quote_depth += 1
        if self.active and not self.quote_depth and tag == "br":
            self.fragments.append("\n")

    def handle_endtag(self, tag):
        if self.active and tag == "blockquote":
            self.quote_depth -= 1
        if self.active and tag == "td":
            self.active = False

    def handle_data(self, data):
        if self.active and not self.quote_depth:
            self.fragments.extend([data, "\n"])

    def extract(self, html):
        self.feed(html)
        self.close()
        if self.found != 1:
            raise ValueError(f"没有找到唯一的原帖 {self.post_id}")
        return [s for t in "".join(self.fragments).splitlines()
                if (s := " ".join(t.replace(r"\r", "").split()))]


def sections(lines):
    blocks = {}
    current = 0
    for line in lines:
        heading = re.match(r"^(\d{1,2})\.?([^\x00-\x7f].*)$", line)
        if heading and int(heading[1]) == current + 1:
            current += 1
            blocks[current] = [heading[2]]
        elif current:
            blocks[current].append(line)
    if list(blocks) != list(range(1, 21)):
        raise ValueError("原帖没有完整的二十题")
    return blocks


def option_fields(line):
    marks = list(re.finditer("[a-e]", line))
    labels = [match[0].upper() for match in marks]
    if len(labels) not in (2, 3, 4, 5) or "".join(labels) != LETTERS[:len(labels)]:
        raise ValueError("原题的选项顺序发生变化")
    values = {}
    for index, match in enumerate(marks):
        end = marks[index + 1].start() if index + 1 < len(marks) else len(line)
        value = line[match.end():end].strip(". ")
        if not value:
            raise ValueError("原题出现空选项")
        values[labels[index]] = value
    return values


def choice(block, annotated=False):
    # pgup retained only the chosen option. The key and the other paper mark a
    # single letter separately from the option list, including after Q9's list.
    pattern = r"^([a-e])(?:[. ]|[^\x00-\x7f]|$)" if annotated else r"^([a-e])$"
    candidates = [m[1].upper() for s in block[1:] if (m := re.match(pattern, s))]
    if len(candidates) != 1:
        raise ValueError(f"答项不唯一 ({len(candidates)})")
    return candidates[0]


def source_post(entry, snapshots):
    if snapshots:
        raw = (snapshots / entry["snapshot_filename"]).read_bytes()
    else:
        req = Request(entry["url"].split("#")[0], headers={"User-Agent": "mingli-paired-bench/0.1"})
        with urlopen(req, timeout=25) as response:
            raw = response.read(3_000_001)
        if len(raw) > 3_000_000:
            raise ValueError("论坛页面超出预期大小")
    # Discuz declares a charset; use that instead of a browser's platform locale.
    match = re.search(rb'charset=[\x22\x27]?([\w-]+)', raw[:8192], re.I)
    encoding = match[1].decode("ascii") if match else "utf-8"
    text = PostText(entry["post_id"]).extract(raw.decode(encoding))
    if digest(text) != entry["visible_post_sha256"]:
        raise ValueError(f"原帖内容与索引不符 ({entry['post_id']})")
    return text


def pillars_from_rows(stems, branches, reverse=False):
    if not re.fullmatch("[甲乙丙丁戊己庚辛壬癸]{4}", stems):
        raise ValueError("原题天干不完整")
    if not re.fullmatch("[子丑寅卯辰巳午未申酉戌亥]{4}", branches):
        raise ValueError("原题地支不完整")
    ordered = [a + b for a, b in zip(stems, branches)]
    return ordered[::-1] if reverse else ordered


def parse(posts):
    raw_questions = sections(posts["questions"])
    solutions = sections(posts["key"])
    competitors = {name: sections(posts[name]) for name in ("pgup", "yonghong")}
    born = re.fullmatch(r"公历出生时间：(\d{4})年(\d{1,2})月(\d{1,2})日(\d{1,2})时(\d{1,2})分乾造",
                        posts["questions"][0])
    if born is None:
        raise ValueError("找不到原题公历时间和性别")
    birth = dict(zip(("year", "month", "day", "hour", "minute"), map(int, born.groups())))
    birth.update(approximate=False, dst=None)
    items, keys, scripts = [], [], {name: [] for name in competitors}
    for num in range(1, 20):
        qid = f"SHU2009R3-{num:02d}"
        src = raw_questions[num]
        if len(src) != 2:
            raise ValueError(f"第{num}题的题面结构有变")
        options = option_fields(src[1])
        items.append(dict(case_id=CASE_ID, item_id=qid, question_no=num, year=2009,
                          official_group="SHU2009R3", question=src[0], options=options,
                          option_order_locked=True, weight=1))
        key = choice(solutions[num])
        if key not in options:
            raise ValueError(f"第{num}题的公布答案不在选项内")
        keys.append(dict(item_id=qid, accepted_answers=[key], answer_source="organizer_published_letter"))
        for name, paper in competitors.items():
            answer = choice(paper[num], annotated=name == "pgup")
            if answer not in options:
                raise ValueError(f"第{num}题的选手答案不在选项内")
            scripts[name].append(dict(item_id=qid, answer=answer, matches_published_letter=answer == key))

    case = dict(case_id=CASE_ID, year=2009, split_cluster="SHU2009R3",
                profile=dict(birth=birth, gender="male"))
    return case, items, keys, scripts, pillars_from_rows(*posts["questions"][3:5], reverse=True)


def write_json(path, obj, lines=False):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        if lines:
            for row in obj:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        else:
            json.dump(obj, stream, ensure_ascii=False, indent=2)
            stream.write("\n")


def build(output, snapshots=None):
    record = json.loads(REGISTRY.read_text(encoding="utf-8"))["shusquare_2009_round3"]
    posts = {name: source_post(info, snapshots) for name, info in record["posts"].items()}
    case, items, keys, scripts, pillars = parse(posts)
    scores = {name: sum(row["matches_published_letter"] for row in rows) for name, rows in scripts.items()}
    expected = record["strict_letter_score_out_of_19"]
    if scores != expected or digest([case, items, keys, scripts, pillars]) != record["extracted_data_sha256"]:
        raise ValueError("分数或题面摘要与公开索引不符")
    packet = dict(case_id=CASE_ID, reference_year=2009, track="bazi",
                  chart={"gender": "male", "four_pillars_year_to_hour": pillars},
                  questions=[{k: row[k] for k in ("item_id", "question", "options")} for row in items])
    ids = [r["item_id"] for r in items]
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "bazi-packet.json", packet)
    write_json(output / "cases.jsonl", [case], lines=True)
    write_json(output / "items.jsonl", items, lines=True)
    write_json(output / "keys.jsonl", keys, lines=True)
    write_json(output / "subsets.json", {"shusquare19": ids})
    write_json(output / "human-scripts.json", scripts)
    print(json.dumps(dict(cases=1, single_choice_items=len(items), published_letter_scores=scores)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="从术数纵横原帖在本地构建第三期八字试卷")
    parser.add_argument("--output", type=Path, required=True, help="尚不存在的本地输出目录")
    parser.add_argument("--snapshots", type=Path, help="可选，使用索引中命名的本地原页 HTML")
    args = parser.parse_args()
    build(args.output, args.snapshots)
