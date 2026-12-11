"""Rebuild linked external questions locally. Install beautifulsoup4 for this optional tool."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import urllib.request

from bs4 import BeautifulSoup


LOCK = Path(__file__).resolve().parents[1] / "data/sources/ziweicn-lock.json"
ABC = "ABCDE"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dump(path, rows):
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def fetch(path, spec, online):
    payload = path.read_bytes() if path.is_file() else None
    if payload is None and online:
        request = urllib.request.Request(spec["url"], headers={"User-Agent": "MingLi-Paired-Bench/1.0 (source reconstruction)"})
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = response.read()
        path.write_bytes(payload)
    if payload is None:
        raise ValueError(f"Missing {path.name}. Supply a saved copy or pass --fetch.")
    return payload


def read_body(path, spec, online):
    raw = fetch(path, spec, online)
    tree = BeautifulSoup(raw, "html.parser", from_encoding="utf-8")
    body = tree.select_one("#content") or tree.select_one("#zzBody") or tree.select_one(".pagenewcontent .content")
    if not body:
        raise ValueError(f"Missing article body in {path.name}")
    text = list(body.stripped_strings)
    if sha("\n".join(text).encode()) != spec["text_sha256"]:
        raise ValueError(f"Changed article text in {path.name}. Inspect before updating the source lock.")
    return text


def tidy(text):
    return re.sub(r"\s+", "", text)


def prompt_text(text, index, weight):
    text = re.sub(rf"^{index}[.、]", "", tidy(text))
    return re.sub(rf"[（(]{weight}分[）)]\*?$", "", text)


def ordinary_round(config, answer_lines, original_lines):
    lines = [tidy(t) for t in answer_lines]
    first = next(i for i, line in enumerate(lines) if re.match(r"(?:1[.、])?命主", line))
    cursor = first
    found = []
    original = tidy("".join(original_lines))
    for n, (count, weight) in enumerate(zip(config["option_counts"], config["weights"]), 1):
        end = next(i for i in range(cursor, len(lines)) if re.search(r"答案[:：][A-D]", lines[i]))
        keytext = "".join(lines[cursor:end+1])
        question, letter = re.split(r"答案[:：]", keytext)
        if not re.fullmatch("[A-D]", letter) or ABC.index(letter) >= count:
            raise ValueError(f"Invalid key at {config['case_id']} Q{n}")
        question = prompt_text(question, n, weight)
        options = lines[end+1:end+count+1]
        cursor = end+1+count
        if len(options) != count or len(set(options)) != count or question not in original:
            raise ValueError(f"Question mismatch at {config['case_id']} Q{n}")
        if config["question_page"] != config["answer_page"]:
            # Confirm the order from the question paper before using the answer duplicate.
            block = original.split(question, 1)[1]
            block = re.sub(rf"^[（(]{weight}分[）)]\*?", "", block)
            if not block.startswith("".join(options)):
                raise ValueError(f"Options differ from the question paper at {config['case_id']} Q{n}")
        found.append((question, dict(zip(ABC,options)), letter))
    return found


def year2025(config, answer_lines, original_lines):
    found = []
    cursor = 0
    for n, (count, weight) in enumerate(zip(config["option_counts"], config["weights"]), 1):
        question = prompt_text(original_lines[cursor], n, weight)
        options = [re.fullmatch(r"([A-D])[.．](.+)", x) for x in original_lines[cursor+1:cursor+1+count]]
        if not all(options) or not re.fullmatch(rf"{n}、[A-D]", answer_lines[n-1]):
            raise ValueError("Invalid 2025 question or key")
        labels = [m.group(1) for m in options]
        declared_invalid = str(n) in config["excluded_questions"]
        if (len(set(labels)) != count) != declared_invalid:
            raise ValueError("2025 source label inconsistency changed")
        values = {m.group(1):m.group(2) for m in options} if not declared_invalid else None
        found.append((question, values, answer_lines[n-1][-1]))
        cursor += count+1
    return found


def open_questions(lines):
    whole = "".join(lines)
    stems = whole.split("回答下列问题",1)[1].split("有兴趣的易友",1)[0]
    keys, paper = whole.split("反馈如下：",1)[1].split("以下来自",1)
    paper = paper.split("试卷",1)[1].split("以上为当年",1)[0]
    def parts(string, sep):
        hits = list(re.finditer(rf"(?<!\d)(10|[1-9]){sep}", string))
        if [int(m[1]) for m in hits] != list(range(1,11)):
            raise ValueError("The ten open-ended responses can no longer be aligned")
        return [string[m.end():(hits[i+1].start() if i+1<len(hits) else len(string))] for i,m in enumerate(hits)]
    for i,(q,a,h) in enumerate(zip(parts(stems,"、"),parts(keys,"、"),parts(paper,"，(?=此人|简析|丙子)")),1):
        if "答：" not in h:
            raise ValueError("Missing historic submission")
        yield dict(case_id="QY2005-01",item_id=f"QY2005-01-Q{i:02}",question_no=i,question=q,
                   organizer_feedback=a,selected_entry=h.split("答：",1)[1],published_points=None)


def norm(text):
    return "".join(ch for ch in text.lower() if ch.isalnum())


def duplicate_report(configs, rows, core, local_readings, qy_lines):
    """Read visible chart fields only from local transcriptions; emit candidate IDs, never birth values."""
    birth_match = re.search(r"公元(\d{4})年(\d{1,2})月(\d{1,2})日\d{1,2}时生人", "".join(qy_lines))
    if not birth_match:
        raise ValueError("Cannot locate the published Qianyi birth date")
    qy_date = "-".join(f"{int(s):02}" for s in birth_match.groups())
    by_case = {r["case_id"]:r for r in local_readings}
    if by_case and set(by_case) != {r["case_id"] for r in configs}:
        raise ValueError("Local transcription case IDs do not match the source lock")
    subjects = [json.loads(x) for x in (core/"cases.jsonl").read_text(encoding="utf-8").splitlines()]
    items = [json.loads(x) for x in (core/"items.jsonl").read_text(encoding="utf-8").splitlines()]
    fixed = defaultdict(list)
    for item in items:
        key=(norm(item["question"]),tuple(norm(x) for x in item["options"].values()))
        fixed[key].append(item["item_id"])
    signatures = defaultdict(list)
    for c in subjects:
        fp=core/"charts/ziwei"/(c["case_id"]+".json")
        if fp.exists():
            palaces=json.loads(fp.read_text(encoding="utf-8"))["chart"]["十二宫"]
            triple=(next(p["宫干支"] for p in palaces if p["宫名"]=="命宫"),
                    next(p["宫干支"][1] for p in palaces if any(s["星名"]=="紫微" for s in p["主星"])),
                    next(p["宫干支"][1] for p in palaces if p["身宫"]))
            signatures[triple].append(c["case_id"])
    dates=defaultdict(list)
    for c in subjects:
        b=c["profile"]["birth"]
        dates[f'{b["year"]:04}-{b["month"]:02}-{b["day"]:02}'].append(c["case_id"])
    seen = defaultdict(list)
    hits = []
    for row in rows:
        key=(norm(row["question"]),tuple(norm(x) for x in row["options"].values()))
        seen[key].append(row["item_id"])
        if key in fixed:
            hits.append([row["item_id"],fixed[key]])
    return dict(core_cases=len(subjects),core_items=len(items),core_charts=sum(map(len,signatures.values())),
                core_question_option_matches=hits,within_external_identical_wording=[v for v in seen.values() if len(v)>1],
                chart_candidates={cid:signatures.get(tuple(r["chart_signature"][k] for k in ("life_pillar","ziwei_branch","body_branch")),[]) for cid,r in by_case.items()},
                chart_source_transcriptions_used=len(by_case),
                date_candidates={cid:dates.get(r["wall_time_reported"][:10],[]) for cid,r in by_case.items() if r["wall_time_reported"]}|
                {"QY2005-01":dates.get(qy_date,[])})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache",required=True,type=Path,help="Private local source directory")
    parser.add_argument("--out",required=True,type=Path,help="Private local output directory")
    parser.add_argument("--core",type=Path,help="Locally built main benchmark with charts/ziwei")
    parser.add_argument("--readings",type=Path,help="Optional private transcription of visible chart fields for case overlap comparison")
    parser.add_argument("--fetch",action="store_true",help="Fetch missing pinned sources")
    args=parser.parse_args()
    args.cache.mkdir(parents=True,exist_ok=True)
    lock=json.loads(LOCK.read_text(encoding="utf-8"))
    configs=lock["rounds"]
    ids={"qy1"} | {r[field] for r in configs for field in ("question_page","answer_page")}
    pages={k:read_body(args.cache/(k+".html"),lock["pages"][k],args.fetch) for k in sorted(ids)}
    for filename,spec in lock["images"].items():
        if sha(fetch(args.cache/filename,spec,args.fetch)) != spec["sha256"]:
            raise ValueError(f"Changed image {filename}")
    items,keys,cases,excluded=[],[],[],[]
    for r in configs:
        case=r["case_id"]
        fn=year2025 if case.startswith("ZW2025") else ordinary_round
        data=fn(r,pages[r["answer_page"]],pages[r["question_page"]])
        cases.append(dict(case_id=case,chart_assets=r["charts"],birth_precision=r["birth_precision"],
                          chart_source=lock["pages"][r["question_page"]]["url"]))
        for n,(q,opts,letter) in enumerate(data,1):
            iid=f"{case}-Q{n:02}"
            if str(n) in r["excluded_questions"]:
                excluded.append(dict(item_id=iid,reason=r["excluded_questions"][str(n)]))
                continue
            items.append(dict(case_id=case,item_id=iid,question_no=n,question=q,options=opts,weight=r["weights"][n-1],
                              response_format="single_select",score_eligible=True,source_url=lock["pages"][r["question_page"]]["url"]))
            keys.append(dict(item_id=iid,case_id=case,answer=letter,accepted_answers=[letter],source_url=lock["pages"][r["answer_page"]]["url"]))
    qy=list(open_questions(pages["qy1"]))
    args.out.mkdir(parents=True,exist_ok=True)
    for name,values in (("cases",cases),("items",items),("keys",keys),("excluded",excluded),("qianyi_open",qy)):
        dump(args.out/(name+".jsonl"),values)
    if args.core:
        readings = json.loads(args.readings.read_text(encoding="utf-8")) if args.readings else []
        report=duplicate_report(configs,items,args.core,readings,pages["qy1"])
        (args.out/"duplicates.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"{len(cases)} Ziwei cases, {len(items)} scoreable questions, {len(excluded)} excluded. {len(qy)} separate open-ended items.")


if __name__ == "__main__":
    main()
