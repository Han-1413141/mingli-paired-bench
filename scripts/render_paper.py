"""Render sealed local papers as offline Chinese HTML. Uses only Python's standard library."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
from collections import defaultdict
from pathlib import Path
import re
from urllib.parse import quote

TITLES = {
    "human_native_bazi": "八字原命题卷", "human_native_ziwei": "紫微原命题卷",
    "human_paired100": "同题双盘百题", "human_paired_strict85": "出生资料较完整的同题卷",
    "champion100": "四届冠军百题", "demo": "合成示范卷",
}
TRACKS = {"bazi": "八字", "ziwei": "紫微斗数", "question-only": "无盘对照"}
PUBLICATION_ORDER = {
    (name, method): i for i, (name, method) in enumerate([
        ("human_native_bazi", "bazi"), ("human_native_ziwei", "ziwei"),
        ("human_paired100", "bazi"), ("human_paired100", "ziwei"),
        ("human_paired_strict85", "bazi"), ("human_paired_strict85", "ziwei"),
    ])
}
STYLE = """
*{box-sizing:border-box}html{color-scheme:light;scroll-behavior:smooth}
body{margin:0;background:#f4f2ec;color:#202c2a;font:16px/1.65 "Microsoft YaHei","PingFang SC",sans-serif}
main{max-width:960px;margin:auto;padding:38px 26px 68px}h1,h2,h3,p{margin:0}
header{border-top:5px solid #28594e;border-bottom:1px solid #bac7bd;padding:22px 0 24px;margin-bottom:24px}
.kicker,.meta,.subtle,footer{font-size:.87rem;color:#536760}
.kicker{letter-spacing:.14em;font-weight:700;color:#356453}.meta{margin-top:8px}
h1{font:700 clamp(1.7rem,4vw,2.55rem)/1.35 "Noto Serif CJK SC","Songti SC",SimSun,serif;margin-top:7px}
h2{font-size:1.2rem}h3,caption{font-size:1.02rem;font-weight:700;text-align:left}
a{color:#28594e;text-underline-offset:.2em}.back{display:inline-block;margin:0 0 .6em}
details,.book{background:#fffefa;border:1px solid #d8ded5;border-radius:8px;margin:14px 0}
summary{display:list-item;cursor:pointer;padding:14px 19px;font-weight:700}
summary .subtle{font-weight:400;margin-left:10px}summary:focus-visible,a:focus-visible{outline:3px solid #996b37}
details[open]>summary{border-bottom:1px solid #d8ded5}.case{padding:18px 20px 12px}
.fact{background:#edf3ec;border-left:3px solid #64836c;padding:10px 14px;margin-bottom:18px}
.fact p,.stem,.option{white-space:pre-wrap;overflow-wrap:anywhere}
.table-scroll{overflow-x:auto;margin:4px 0 16px}table{border-collapse:collapse;min-width:380px;width:100%;font-size:.94rem}
th,td{vertical-align:top;text-align:left;padding:5px 9px;border-bottom:1px solid #e3e7df}
thead{background:#eef2eb}caption{padding:3px 0 5px}.summary-note{margin:.5em 0}
.questions{margin:8px 0 0;padding:0;list-style:none}.question{padding:14px 0;border-top:1px solid #e0e3db}
.number{font-size:.82rem;font-weight:600;color:#48635b}.stem{font-weight:600;margin:2px 0 6px}
.options{list-style:none;padding:0;margin:0}.options li{display:flex;gap:9px;padding:1px 0}
.letter{font-weight:700;color:#3a6353;flex:0 0 1.25em}
.books{list-style:none;padding:0;margin:0}.book a{display:block;text-decoration:none;padding:16px 18px}
.book a:hover{background:#eef2eb}.book strong{display:block;font-size:1.07rem}
footer{margin-top:28px;overflow-wrap:anywhere;border-top:1px solid #cdd4cb;padding-top:10px}
@media(max-width:540px){main{padding:18px 12px 45px}.case{padding:12px}.subtle{font-size:.8rem}}
@media print{body{background:#fff}main{padding:0;max-width:none}.back{display:none}details,.book{border:0}.question,tr{break-inside:avoid}}
"""


def escaped(value):
    return html.escape(str(value), quote=True)


def digest(value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def checked_paper(directory):
    """Only open the form and named packets; verify the seal before rendering any text."""
    form = read_json(directory / "form.json")
    if (form.get("schema") not in ("mingli-paired-form/1", "mingli-paired-form/2")
            or form.get("track") not in TRACKS
            or digest({k: v for k, v in form.items() if k != "form_id"}) != form.get("form_id")):
        raise ValueError("卷面类型或封存摘要不符")
    questions = defaultdict(list)
    seen = set()
    for item in form["items"]:
        cid, qid = item["case_id"], item["item_id"]
        if not re.fullmatch(r"[A-Za-z0-9_-]+", cid) or qid in seen:
            raise ValueError("盘号无效或题号重复")
        seen.add(qid)
        questions[cid].append(qid)
    if not questions or set(questions) != set(form["packet_sha256"]):
        raise ValueError("命盘清单与试卷不符")
    packets = []
    for cid, ids in questions.items():
        packet = read_json(directory / "packets" / (cid + ".json"))
        if (digest(packet) != form["packet_sha256"][cid] or packet["case_id"] != cid
                or [q["item_id"] for q in packet["questions"]] != ids):
            raise ValueError(f"命盘 {cid} 的内容、题序或封存摘要不符")
        if form["track"] == "question-only":
            if "chart" in packet or "track" in packet:
                raise ValueError("无盘对照卷出现盘面")
        elif packet.get("track") != form["track"] or "chart" not in packet:
            raise ValueError("命盘的术数与卷面不符")
        packets.append(packet)
    return form, packets


def page(title, content):
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; form-action 'none'; base-uri 'none'">
<title>{escaped(title)}</title><style>{STYLE}</style></head><body><main>{content}</main></body></html>
"""


def table(title, headings, rows):
    head = "".join(f'<th scope="col">{escaped(value)}</th>' for value in headings)
    body = "".join("<tr>" + "".join(f"<td>{escaped(v)}</td>" for v in row) + "</tr>" for row in rows)
    return (f'<div class="table-scroll"><table><caption>{escaped(title)}</caption>'
            f'<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')


def stars(values):
    names = []
    for star in values:
        qualifiers = [star["亮度"]] if star["亮度"] else []
        if star["四化"]:
            qualifiers.append("化" + star["四化"])
        names.append(star["星名"] + ("（" + "、".join(qualifiers) + "）" if qualifiers else ""))
    return "、".join(names) or "—"


def render_chart(track, chart):
    if track == "bazi":
        pillars = chart["四柱"]
        return table("四柱", ["年柱", "月柱", "日柱", "时柱"],
                     [[pillars[pos] for pos in ("year", "month", "day", "hour")]]) + table(
            "大运", ["干支", "起岁", "公历起年"],
            [(row["干支"], row["起岁"], row["起年"]) for row in chart["大运"]])
    palaces = []
    for row in chart["十二宫"]:
        low, high = row["大限"]
        palaces.append((row["宫名"] + ("（身宫）" if row["身宫"] else ""), row["宫干支"],
                        stars(row["主星"]), stars(row["辅星"]), f"{low}–{high} 岁"))
    return table("十二宫 · " + chart["五行局"], ["宫名", "宫干支", "主星", "辅星", "大限"], palaces)


def title_and_meta(form, packets):
    base = TITLES.get(form["subset"], form["subset"])
    method = TRACKS[form["track"]]
    title = base if (base, method) in (("八字原命题卷", "八字"), ("紫微原命题卷", "紫微斗数")) else base + " · " + method
    order = "原选项顺序" if form["form"] == "original" else f"均衡选项顺序 · 轮换 {form.get('rotation', 0)}"
    notes = [f"{len(packets)} 盘", f"{len(form['items'])} 题", method, order]
    if form.get("calendar_anchor") == "birth-year":
        notes.append("含出生年")
    return title, " · ".join(notes)


def render_case(packet, index):
    cid = escaped(packet["case_id"])
    questions = packet["questions"]
    meta = f"{escaped(packet['reference_year'])} 年 · {len(questions)} 题"
    content = []
    if "birth_calendar_year" in packet:
        content.append(f'<p class="summary-note">出生年　{escaped(packet["birth_calendar_year"])} 年</p>')
    if packet.get("shared_context"):
        content.append('<aside class="fact"><h3>赛前提示</h3>'
                       + "".join(f"<p>{escaped(v)}</p>" for v in packet["shared_context"]) + "</aside>")
    if "chart" in packet:
        content.append(render_chart(packet["track"], packet["chart"]))
    content.append('<h3>题目与选项</h3><ol class="questions">')
    for seq, q in enumerate(questions, 1):
        options = q["options"]
        labels = sorted(options)
        if labels != list("ABCDE"[:len(labels)]) or not 2 <= len(labels) <= 5:
            raise ValueError("题目选项异常")
        lines = [f'<li><span class="letter">{label}.</span><span class="option">{escaped(options[label])}</span></li>'
                 for label in labels]
        content.append(f'<li class="question"><span class="number">第 {seq} 题 · {escaped(q["item_id"])}</span>'
                       f'<p class="stem">{escaped(q["question"])}</p><ul class="options">{"".join(lines)}</ul></li>')
    return (f'<details{" open" if index == 1 else ""}><summary>第 {index:02d} 盘　{cid}'
            f'<span class="subtle">{meta}</span></summary><div class="case">{"".join(content)}</ol></div></details>')


def paper_html(form, packets, index_name=None):
    title, meta = title_and_meta(form, packets)
    back = (f'<a class="back" href="{quote(index_name)}">返回试卷目录</a>' if index_name else "")
    intro = (f'{back}<header><div class="kicker">试卷阅读</div><h1>{escaped(title)}</h1>'
             f'<p class="meta">{escaped(meta)}</p></header><p>点击盘号展开或收起该盘的题目。</p>')
    cases = "".join(render_case(p, i) for i, p in enumerate(packets, 1))
    return page(title, f'{intro}{cases}<footer>卷面 SHA-256　{escaped(form["form_id"])}</footer>')


def save_new(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


def render_collection(source, output):
    papers = [checked_paper(p.parent) for p in source.glob("*/form.json")]
    if not papers:
        raise ValueError("上一级目录下没有独立试卷")
    papers.sort(key=lambda x: (PUBLICATION_ORDER.get((x[0]["subset"], x[0]["track"]), 999),
                               x[0]["subset"], x[0]["track"], x[0]["form_id"]))
    index_name = "试卷目录.html"
    files, links = [], []
    for index, (form, packets) in enumerate(papers, 1):
        title, meta = title_and_meta(form, packets)
        name = f"{index:02d}-{form['track']}.html"
        files.append((name, paper_html(form, packets, index_name)))
        links.append(f'<li class="book"><a href="{name}"><strong>{escaped(title)}</strong>'
                     f'<span class="meta">{escaped(meta)}</span></a></li>')
    page_body = ('<header><div class="kicker">MINGLI PAIRED BENCH</div><h1>试卷目录</h1>'
                 f'<p class="meta">{len(papers)} 套离线试卷</p></header><h2>选择试卷</h2>'
                 '<p class="summary-note">同题的八字卷和紫微卷各自保留原有盘面与选项。</p>'
                 f'<ul class="books">{"".join(links)}</ul>')
    output.mkdir(parents=True, exist_ok=False)
    for name, document in files:
        save_new(output / name, document)
    save_new(output / index_name, page("试卷目录", page_body))
    return output / index_name


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--paper", type=Path, help="一套卷的目录，含 form.json 和 packets")
    modes.add_argument("--collection", type=Path, help="多套卷共同的上一级目录")
    parser.add_argument("--out", type=Path, required=True, help="单卷 HTML 文件或全新目录")
    args = parser.parse_args(argv)
    if args.paper:
        form, packets = checked_paper(args.paper)
        save_new(args.out, paper_html(form, packets))
        print(args.out.resolve())
    else:
        print(render_collection(args.collection, args.out).resolve())


if __name__ == "__main__":
    main()
