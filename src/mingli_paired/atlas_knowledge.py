"""Independent knowledge forms. All questions have a fixed edition and a short-answer key."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import unicodedata

from .atlas_build import DATA, LOCK, verify, write
from .atlas_eval import read_strict, strict_json, ratio
from .atlas_methods import check
from .views import canonical_hash, unique_index, read_rows, read_json


KB = DATA / "atlas/knowledge"
STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
ZODIAC = "白羊 金牛 双子 巨蟹 狮子 处女 天秤 天蝎 射手 摩羯 水瓶 双鱼".split()
SOURCES = {
    "hko": ("香港天文台《天干和地支》", "https://www.hko.gov.hk/sc/gts/time/stemsandbranches.htm", "official_table"),
    "smth05": ("《三命通会》四库全书本卷五", "https://zh.wikisource.org/w/index.php?oldid=2082207", "edition"),
    "zzt": ("《渊海子平》甲乙日例，转录本", "https://zh.wikisource.org/w/index.php?oldid=2593607", "transcription"),
    "ziweiv2": ("《紫微斗数全书》卷二，转录本", "https://zh.wikisource.org/w/index.php?oldid=1963110", "transcription"),
    "xingxue01": ("《星学大成》四库全书本卷一", "https://zh.wikisource.org/w/index.php?oldid=626726", "edition"),
    "ptol": ("Ptolemy, Tetrabiblos I, F. E. Robbins 译，芝加哥大学转录",
             "https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Ptolemy/Tetrabiblos/1B%2A.html", "edition"),
    "hdterms": ("Jovian Archive, Human Design Dictionary",
                "https://jovianarchive.com/pages/human-design-dictionary", "school_definition"),
    "smith-pdf": ("史密森尼国家美洲印第安人博物馆，The Maya Calendar System",
                  "https://maya.nmai.si.edu/sites/default/files/resources/The%20Maya%20Calendar%20System.pdf", "museum"),
    "indiatxt": ("Varāhamihira, The Brihat Jataka，N. Chidambaram Iyer 英译，Madras，1885 年影印本",
                 "https://www.wilbourhall.org/pdfs/the_brihat_jataka_of_varaha_mihira.pdf", "facsimile"),
}
INSTRUCTION = "按题目指定版本独立作答。只交一个 JSON 对象，唯一字段 answer，值为题目要求的字符串。按指定顺序填写，多项之间用逗号隔开。弃答填 X。"


def fact(topic, source, rule, locator, task, answer, *, mode="direct", alternatives=()):
    accepted = [answer, *alternatives]
    key = canonical_hash(["knowledge-v1", rule, task])[:20]
    return dict(item_id="K-" + key, topic=topic, source=source, rule=rule, locator=locator,
                mode=mode, task=task, accepted=accepted)


def stems_and_branches(tables):
    for name, branch_names, subject, locator, offset in [
        ("month", "寅卯辰巳午未申酉戌亥子丑", "年干", "年干与月干对照表", 2),
        ("hour", BRANCHES, "日干", "日干与时干对照表", 0),
    ]:
        target = "月" if name == "month" else "时"
        for i, pair in enumerate(("甲己", "乙庚", "丙辛", "丁壬", "戊癸")):
            published = tables[name][pair]
            check(len(published) == 12, "Incomplete published table")
            for j, (branch, result) in enumerate(zip(branch_names, published, strict=True)):
                check(STEMS[(2 * i + offset + j) % 10] == result, "Table and independent cycle disagree")
                task = f"采用香港天文台的干支表。{subject}属于{pair[0]}或{pair[1]}这一组，{target}支是{branch}。请写出{target}柱的完整干支。"
                yield fact("四柱", "hko", "stem_" + name, f"{locator}，{pair}行、{branch}列",
                           task, result + branch, mode="table_application")
    for first, values in (("甲", "比肩 劫财 食神 伤官 偏财 正财 七杀 正官 偏印 正印"),
                          ("乙", "劫财 比肩 伤官 食神 正财 偏财 正官 七杀 正印 偏印")):
        for other, answer in zip(STEMS, values.split(), strict=True):
            aliases = {
                "正印": ["印绶"],
                "七杀": ["偏官", "七煞"],
                "偏印": ["枭神", "枭印", "倒食"],
            }.get(answer, [])
            source = "smth05" if answer == "正官" else "zzt"
            locator = "论正官" if answer == "正官" else f"以{first}为例，见{other}"
            yield fact("四柱", source, "ten_relations", locator,
                       f"按子平十神的通行名称，日干为{first}时，另见天干{other}，这个天干对应哪个十神？只填一个名称。",
                       answer, alternatives=aliases)


def ziwei():
    for month in range(1, 13):
        origin = (month + 1) % 12
        for hour, branch in enumerate(BRANCHES):
            task = f"按《紫微斗数全书》卷二，农历第{month}月（非闰月）、{branch}时出生。命宫与身宫分别在哪个地支？依次填两个地支。"
            result = BRANCHES[(origin - hour) % 12] + "," + BRANCHES[(origin + hour) % 12]
            yield fact("紫微斗数", "ziweiv2", "life_body", "安身命例", task, result, mode="rule_application")
        left, right = BRANCHES[(month + 3) % 12], BRANCHES[(11 - month) % 12]
        yield fact("紫微斗数", "ziweiv2", "assistants", "安左辅右弼星诀，正文逐月例",
                   f"按《紫微斗数全书》卷二，非闰的农历第{month}月生。左辅、右弼依次安在哪两个地支？",
                   f"{left},{right}", mode="rule_application")
    for hour, branch in enumerate(BRANCHES):
        chang, qu = BRANCHES[(10 - hour) % 12], BRANCHES[(4 + hour) % 12]
        yield fact("紫微斗数", "ziweiv2", "literary_stars", "安文昌文曲星诀",
                   f"按《紫微斗数全书》卷二，{branch}时生。请依次填写文昌、文曲所在的地支。",
                   f"{chang},{qu}", mode="rule_application")
    transformations = [
        "廉贞,破军,武曲,太阳", "天机,天梁,紫微,太阴", "天同,天机,文昌,廉贞",
        "太阴,天同,天机,巨门", "贪狼,太阴,右弼,天机", "武曲,贪狼,天梁,文曲",
        "太阳,武曲,太阴,天同", "巨门,太阳,文曲,文昌", "天梁,紫微,天府,武曲",
        "破军,巨门,太阴,贪狼",
    ]
    for stem, center, stars in zip(STEMS, "寅卯巳午巳午申酉亥子", transformations, strict=True):
        yield fact("紫微斗数", "ziweiv2", "transformation", f"安禄权科忌四星变化诀，{stem}行",
                   f"依《紫微斗数全书》卷二所载十干四化表（壬干按本版原句），生年干为{stem}。依次写出化禄、化权、化科、化忌的星名。",
                   stars)
        idx = BRANCHES.index(center)
        yield fact("紫微斗数", "ziweiv2", "salary", "安禄存星诀、安擎羊陀罗二星诀",
                   f"按《紫微斗数全书》卷二，{stem}年生。禄存、擎羊、陀罗各在哪一支？按此顺序填地支。",
                   f"{center},{BRANCHES[(idx + 1) % 12]},{BRANCHES[(idx - 1) % 12]}", mode="rule_application")


def other_systems():
    for mansions, palace, state in [("角亢", "辰", "郑"), ("氐房心", "卯", "宋"), ("尾箕", "寅", "燕"),
                                    ("斗牛", "丑", "吴"), ("女虚危", "子", "齐"), ("室壁", "亥", "卫"),
                                    ("奎娄", "戌", "鲁"), ("胃昴毕", "酉", "赵"), ("觜参", "申", "晋"),
                                    ("井鬼", "未", "秦"), ("柳星张", "午", "周")]:
        yield fact("七政四余", "xingxue01", "mansions", "定十二宫神二十八宿分野所属",
                   f"据《星学大成》四库本卷一的分野表，{mansions}诸宿对应哪一宫支和哪一古国？依次填地支、国名（一字）。",
                   palace + "," + state)
    for sign, ruler in zip(ZODIAC, "火星 金星 水星 月亮 太阳 水星 金星 火星 木星 土星 土星 木星".split(), strict=True):
        yield fact("西洋占星", "ptol", "domicile", "Book I §17, Of the Houses of the Several Planets",
                   f"按托勒密《四书》第一卷的七曜守护表，{sign}座由哪一曜守护？用中文全称。",
                   ruler, alternatives={"月亮": ["太阴", "月球"]}.get(ruler, []))
    for planet, sign in zip("太阳 月亮 水星 金星 火星 木星 土星".split(), "白羊 金牛 处女 双鱼 摩羯 巨蟹 天秤".split(), strict=True):
        yield fact("西洋占星", "ptol", "exaltation", "Book I §19, Of Exaltations",
                   f"按托勒密《四书》第一卷，{planet}在哪个星座处于擢升（exaltation）？请填星座名。",
                   sign + "座", alternatives=[sign])
    for term, task, answer in [
        ("Channel", "图中一条完整通道连接几个被激活的闸门？", "2"),
        ("Channel", "按完整的人体图结构，一共有多少条通道？", "36"),
        ("Energy Type", "依词典的分类，能量型与非能量型合计有几个基本类型？", "4"),
        ("Generator", "显示生产者在四类型中归入哪个大类？用英文单数。", "Generator"),
        ("Energy Type", "显示者和生产者分别是能量型还是非能量型？依次填“能量型”或“非能量型”。", "能量型,能量型"),
        ("Projector", "投射者按能量型和非能量型二分法归入哪类？", "非能量型"),
    ]:
        yield fact("人类图", "hdterms", "bodygraph", term,
                   "按 Jovian Archive《Human Design Dictionary》的体系内部定义，" + task + ("使用阿拉伯数字。" if answer.isdigit() else ""),
                   answer)
    for term, task, value in [
        ("Haab", "Haab 年历共有多少天？", 365), ("Haab", "Haab 末尾的 Wayeb 有多少天？", 5),
        ("Tzolk’in", "Tzolk’in 圣历的完整一轮有多少天？", 260),
        ("Calendar Round", "同一 Haab 日期与同一 Tzolk’in 日期重合后，最短要多少个完整 Haab 年才再次同时重合？", 52),
        ("Long Count Time Cycles", "长纪历的一个 tun 有多少个 uinal？", 18),
        ("Long Count Time Cycles", "长纪历的一个 katun 相当于多少天？", 7200),
        ("Long Count Time Cycles", "长纪历一个 baktun 有多少天？", 144000),
    ]:
        rule = "long_count" if term.startswith("Long") else "calendar_round"
        yield fact("玛雅历", "smith-pdf", rule, term,
                   "依史密森尼国家美洲印第安人博物馆的历法说明，" + task + "仅填阿拉伯数字。", str(value))


def jyotisha():
    """Iyer, chapter I. Use interior angles only and keep both D3 variants together."""
    for sign, intervals in [
        ("白羊", [(0, 5, "火星"), (5, 10, "土星"), (10, 18, "木星"), (18, 25, "水星"), (25, 30, "金星")]),
        ("金牛", [(0, 5, "金星"), (5, 12, "水星"), (12, 20, "木星"), (20, 25, "土星"), (25, 30, "火星")]),
    ]:
        for low, high, lord in intervals:
            angle = (low + high) // 2
            yield fact("印度占星", "indiatxt", "trimsamsa", "I.7 注，原书第 6–7 页",
                       f"按 Iyer 译《Brihat Jataka》第一章第 7 节的 Trimsamsa 表，恒星黄道{sign}座内 {angle}°30′ 对应哪颗主星？填中文星名。",
                       lord, mode="table_application")
    rulers = "火星 金星 水星 月亮 太阳 水星 金星 火星 木星 土星 土星 木星".split()
    for i, sign in enumerate(ZODIAC):
        for section, shifts, pages in [(11, (0, 4, 8), "8–9"), (12, (0, 11, 10), "9")]:
            result = ",".join(rulers[(i + step) % 12] for step in shifts)
            yield fact("印度占星", "indiatxt", "drekkana", f"I.6 与 I.{section}，原书第 5–6、{pages} 页",
                       f"按 Iyer 译《Brihat Jataka》第一章第 {section} 节的 Drekkana 排法，恒星黄道{sign}座内三段各由哪颗星掌管？依次填三个中文星名，用“月亮”表示月曜。",
                       result, mode="rule_application")


def make_bank(tables):
    items = [*stems_and_branches(tables), *ziwei(), *other_systems(), *jyotisha()]
    unique_index(items, "item_id")
    check(len({r["task"] for r in items}) == len(items), "Repeated question")
    for row in items:
        check(row["source"] in SOURCES and row["locator"] and row["accepted"], "Missing source or answer")
    return items


def normalize(value):
    traditional = str.maketrans("貪貞陰陽機權輔國殺傷財梟綬羅祿雙魚獅處蠍鄭吳趙晉齊魯衛體類顯與馬軍",
                               "贪贞阴阳机权辅国杀伤财枭绶罗禄双鱼狮处蝎郑吴赵晋齐鲁卫体类显与马军")
    text = unicodedata.normalize("NFKC", value).translate(traditional).strip().casefold().replace("、", ",")
    return ",".join(term.strip() for term in text.split(","))


def grade(raw, row):
    try:
        obj = strict_json(raw)
    except (TypeError, ValueError, RecursionError):
        return "invalid"
    if type(obj) is not dict or set(obj) != {"answer"} or not isinstance(obj["answer"], str):
        return "invalid"
    given = normalize(obj["answer"])
    if given == "x":
        return "abstain"
    if not given or any(not s for s in given.split(",")):
        return "invalid"
    return "correct" if given in {normalize(v) for v in row["accepted"]} else "wrong"


def materialize(rows):
    papers = []
    for row in rows:
        body = dict(system=INSTRUCTION, user=row["task"])
        sha = canonical_hash(body)
        papers.append(dict(unit=sha[:24], payload_sha256=sha, input=body))
    return papers


def select(rows, split):
    check(split in ("all", "dev", "test"), "Unexpected split")
    if split == "all":
        return rows
    dev = {"stem_hour", "assistants", "domicile", "long_count"}
    return [row for row in rows if (row["rule"] in dev) == (split == "dev")]


def report(rows, submissions):
    exams = materialize(rows)
    entries = unique_index(submissions, "unit")
    check(entries.keys() <= unique_index(exams, "unit").keys(), "Unknown submission")
    groups = defaultdict(Counter)
    states = []
    for paper, row in zip(exams, rows, strict=True):
        response = entries.get(paper["unit"])
        if response is None:
            status = "missing"
        else:
            check(response.get("payload_sha256") == paper["payload_sha256"], "Prompt mismatch")
            if set(response) == {"unit", "payload_sha256", "failure"}:
                check(isinstance(response["failure"], str) and response["failure"].strip(), "Empty failure")
                status = "technical"
            else:
                check(set(response) == {"unit", "payload_sha256", "output"}
                      and isinstance(response["output"], str), "Invalid envelope")
                status = grade(response["output"], row)
        for key in ["all", "topic:" + row["topic"], "rule:" + row["rule"], "mode:" + row["mode"]]:
            groups[key][status] += 1
        states.append(dict(unit=paper["unit"], item_id=row["item_id"], state=status))
    breakdown = {}
    for key, values in groups.items():
        n, hits = sum(values.values()), values["correct"]
        valid = hits + values["wrong"]
        breakdown[key] = dict(items=n, hits=hits, accuracy=hits / n, coverage=valid / n,
                              accuracy_valid=ratio(hits, valid), status=dict(values))
    rule_scores = [r["accuracy"] for k, r in breakdown.items() if k.startswith("rule:")]
    topic_scores = [r["accuracy"] for k, r in breakdown.items() if k.startswith("topic:")]
    return dict(track="knowledge", question_digest=canonical_hash(rows), breakdown=breakdown,
                macro_topics=sum(topic_scores) / len(topic_scores),
                macro_rules=sum(rule_scores) / len(rule_scores)), states


def run_cli(bank, selector, *, track="knowledge", description=__doc__):
    cli = argparse.ArgumentParser(description=description)
    cli.add_argument("action", choices=["prepare", "score"])
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--split", choices=["dev", "test", "all"], default="test")
    cli.add_argument("--responses", type=Path)
    cli.add_argument("--bundle", type=Path)
    args = cli.parse_args()
    rows = selector(bank, args.split)
    papers = materialize(rows)
    digest = canonical_hash(papers)
    enrollment = dict(track=track, split=args.split, papers_sha256=digest,
                      rows_sha256=canonical_hash(rows), items=len(rows))
    if args.action == "prepare":
        args.out.mkdir(exist_ok=False, parents=True)
        write(args.out / "participant/prompts.jsonl", sorted(papers, key=lambda r: r["unit"]), lines=True)
        write(args.out / "organizer/key.jsonl", rows, lines=True)
        write(args.out / "manifest.json", enrollment)
        print(enrollment)
        return
    if not args.bundle or not args.responses:
        cli.error("Scoring requires --bundle and --responses")
    check(read_strict(args.bundle / "manifest.json") == enrollment and
          read_rows(args.bundle / "organizer/key.jsonl") == rows and
          read_rows(args.bundle / "participant/prompts.jsonl") == sorted(papers, key=lambda r: r["unit"]),
          "Mismatched knowledge bundle")
    replies = [strict_json(s) for s in args.responses.read_text("utf-8-sig").splitlines() if s.strip()]
    result, states = report(rows, replies)
    result["track"] = track
    result["split"] = args.split
    args.out.mkdir(exist_ok=False, parents=True)
    write(args.out / "summary.json", result)
    write(args.out / "items.jsonl", states, lines=True)
    print(result["breakdown"]["all"])


def main():
    verify(DATA, read_strict(LOCK)["knowledge"])
    bank = make_bank(read_strict(KB / "hko-tables.json"))
    check(canonical_hash(bank) == read_strict(KB / "manifest.json")["bank_sha256"], "Knowledge bank drift")
    run_cli(bank, select)


if __name__ == "__main__":
    main()
