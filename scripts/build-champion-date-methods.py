"""Prepare four common-birthday forms of the four full champion editions. No model calls."""
import argparse
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unicodedata
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("modern_birth", Path(__file__).with_name("build-modern-birth-methods.py"))
modern = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(modern)
TRACKS = ("date_no_chart", *modern.TRACKS)
DATE_PATTERN = re.compile(r"(?:(?:西元|西曆|西历|公曆|公历)\s*:?\s*(?:\d{1,2}-\d{1,2}-\d{4}|\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日)|\d{4}\s*年\s*(?:陽曆|阳历)\s*\d{1,2}月\s*\d{1,2}日)")
TIME_PATTERN = re.compile(r"^\s*[,，]?\s*(?:[子丑寅卯辰巳午未申酉戌亥][時时]|\d+\s*(?:am|pm|:\d{2})|[-－]\s*[陰阴][曆历])", re.I)
LUNAR = re.compile(r"[農农陰阴][曆历](?:[一二三四五六七八九〇零0-9]+年)?\s*(閏|闰)?\s*([一二三四五六七八九十正0-9]+)月\s*([初廿卅一二三四五六七八九十0-9]+)日")
YEARS = {2011:3, 2012:3, 2015:7, 2016:7}
read, digest, write, require = modern.read_json, modern.digest, modern.write_json, modern.demand


def canonical(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                             allow_nan=False).encode("utf-8")).hexdigest()


def numeral(text):
    if text.isdigit():
        return int(text)
    numbers = {"一":1, "二":2, "三":3, "四":4, "五":5, "六":6, "七":7, "八":8, "九":9, "正":1}
    text = text.removeprefix("初").replace("廿","二十").replace("卅","三十")
    if "十" in text:
        left, right = text.split("十")
        return (numbers[left] if left else 1)*10 + (numbers[right] if right else 0)
    return numbers[text]


def hko_lunar(day, source_dir):
    lines = (source_dir / f"T{day.year}e.txt").read_bytes().decode("big5", errors="replace").splitlines()
    prefix = day.strftime("%Y/%m/%d")
    index = next(i for i, line in enumerate(lines) if line.startswith(prefix + " "))
    start = next(line[11:35].strip() for line in reversed(lines[:index+1]) if "lunar month" in line[11:35].lower())
    month = int(re.search(r"\d+", start).group())
    leap = "leap" in start.lower()
    value = lines[index][11:35].strip()
    return leap, month, (1 if "month" in value.lower() else int(value))


def source_dates(year, source_dir):
    raw = (source_dir / f"{year}.html").read_bytes()
    text = unicodedata.normalize("NFKC", BeautifulSoup(raw, "html.parser").get_text(" ", strip=True))
    records = []
    for match in DATE_PATTERN.finditer(text):
        following = text[match.end():match.end()+90]
        if not TIME_PATTERN.match(following):
            continue
        label = match.group()
        parts = list(map(int, re.findall(r"\d+", label)))
        if "-" in label:
            first, second, birth_year = parts
            candidates = [date(birth_year, second, first)]
            if first != second and first <= 12:
                candidates.append(date(birth_year, first, second))
        else:
            candidates = [date(*parts)]
        lunar = LUNAR.search(following[:60])
        witness = None
        if lunar:
            witness = (bool(lunar[1]), numeral(lunar[2]), numeral(lunar[3]))
            candidates = [day for day in candidates if hko_lunar(day, source_dir) == witness]
        require(len(candidates)==1, f"Unresolved civil date in edition {year}; do not generate this packet")
        records.append({"date": candidates[0].isoformat(), "civil_label": label,
                        "lunar_label": lunar[0] if lunar else None, "lunar_checked": bool(lunar),
                        "source_position": match.start()})
    require(len(records)==YEARS[year], f"Number of dated source headers changed in {year}")
    return records


def build(local, sources, out):
    lock = read(ROOT / "data/protocols/champion-date-methods.json")["inputs"]
    modern.reference_checks()
    for name, expected in lock["source_files"].items():
        require(digest(sources/name)==expected, f"Source snapshot changed: {name}")
    require(digest(local/"cases.jsonl")==lock["cases_sha256"], "Case records changed")
    dates = {year:source_dates(year, sources) for year in YEARS}
    cases = {row["case_id"]:row for row in modern.read_lines(local/"cases.jsonl")}
    release = local / "release-v0.1.0"
    parents = {}
    for track in ("bazi", "ziwei"):
        path = release / f"human_paired100-{track}" / "form.json"
        require(digest(path)==lock["form_file_sha256"][track], f"Frozen {track} form changed")
        parents[track] = read(path)
    form = parents["bazi"]
    require(form["items"] == parents["ziwei"]["items"] and form["form"] == "original"
            and form["source_questions_sha256"] == lock["source_questions_sha256"]
            and form["ordered_questions_sha256"] == lock["ordered_questions_sha256"], "Unpaired parent forms")
    ids = [row["item_id"] for row in form["items"]]
    require(len(ids)==len(set(ids))==100 and ids==read(local/"subsets.json")["champion100"], "Incomplete selection")
    groups = defaultdict(list)
    for item in form["items"]:
        groups[item["case_id"]].append(item)
    require(len(groups)==20 and all(len(v)==5 for v in groups.values()), "Full case coverage is required")
    require(next(iter(groups))=="C004", "First case changed")
    clock_counts = Counter()
    evidence, base_rows, items_by_case = {}, {}, {}
    for cid, selection in groups.items():
        record = cases[cid]
        edition = record["year"]
        case_no = int(record["source_case_no"])
        source = dates[edition][case_no-1]
        birth = record["profile"]["birth"]
        day = date(birth["year"],birth["month"],birth["day"])
        require(day.isoformat()==source["date"], "Frozen record and verified public date disagree")
        require(not re.search(r"子[时時]|(?:^|\D)(?:23|00):", birth["time_raw"]),
                "Zi-hour case requires manual civil-day review")
        clock_counts["hour_branch_or_approximate"] += int(birth["approximate"])
        clock_counts["no_place_in_source"] += int(not birth["place"])
        clock_counts["double_dated"] += int(source["lunar_checked"])
        reference = None
        for track, parent in parents.items():
            packet = read(release / f"human_paired100-{track}/packets" / f"{cid}.json")
            require(canonical(packet)==parent["packet_sha256"][cid], "Parent packet changed")
            stripped = {k:v for k,v in packet.items() if k not in {"track","chart"}}
            require(set(stripped) <= {"case_id","reference_year","shared_context","questions"} and
                    packet["case_id"]==cid and packet["reference_year"]==edition, "Unexpected source fields")
            if reference is None:
                reference = stripped
            require(reference==stripped, "Original corresponding forms differ")
        for q, meta in zip(reference["questions"],selection,strict=True):
            letters = list(q["options"])
            require(set(q)=={"item_id","question","options"} and q["item_id"]==meta["item_id"] and
                    letters==list(meta["display_to_option_id"]) and
                    all(meta["display_to_option_id"][l]==q["item_id"]+"."+l for l in letters),
                    "Original item or option order changed")
        base_rows[cid] = {**reference, "birth_date_local_gregorian": day.isoformat()}
        items_by_case[cid] = [m["item_id"] for m in selection]
        evidence[cid] = {**source,"edition":edition,"source_case_number":case_no,
                         "source_file":f"{edition}.html", "source_sha256":lock["source_files"][f"{edition}.html"]}
    previous = read(local/"natal-migration-v1/handoff.json")
    overlap = set(previous["case_ids"]) & set(groups)
    require(not overlap, "Unexpected overlap with the previous six-case study")
    out = out.resolve()
    require(not out.exists() and not out.is_relative_to(ROOT), "Choose a new private output directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp)/"bundle"
        files, first = {}, {}
        for track in TRACKS:
            entry = {}
            for cid, base in base_rows.items():
                chart = None if track=="date_no_chart" else modern.charts(date.fromisoformat(base["birth_date_local_gregorian"]))[track]
                rel = f"forms/{track}/packets/{cid}.json"
                path = stage/rel
                write(path,{**base,"chart":chart})
                loaded = read(path)
                require(loaded.pop("chart") == chart and loaded==base, "Private participant packet changed")
                entry[cid] = {"path":rel,"sha256":digest(path),"item_ids":items_by_case[cid]}
            manifest = {"schema":"champion-date-form/1","track":track,"scope":"human_paired100","form":"original",
                        "items":form["items"], "source_questions_sha256":lock["source_questions_sha256"],
                        "ordered_questions_sha256":lock["ordered_questions_sha256"], "packets":entry}
            write(stage/f"forms/{track}/form.json",manifest)
            files[track] = entry
            first[track] = entry["C004"]
        write(stage/"organizer/date-evidence.json",evidence)
        summary = {"schema":"champion-date-methods-handoff/1","tracks":list(TRACKS),"case_ids":list(groups),
                   "case_item_ids":items_by_case,"shared_fields":"Identical recorded civil birth date, reference year, original shared context and original questions/options; only chart varies.",
                   "source_questions_sha256":lock["source_questions_sha256"],"ordered_questions_sha256":lock["ordered_questions_sha256"],
                   "public_protocol_sha256":digest(ROOT/"data/protocols/champion-date-methods.json"),
                   "case_count":20,"items_per_track":100,"parent_full_champion_score":{"hits":54,"questions":100},
                   "edition_years":list(YEARS),"date_counts":dict(clock_counts),"zi_midnight_ambiguous":0,
                   "missing_birthdates":0,"overlap_with_prior_six_case_ids":sorted(overlap),"first_case":first,
                   "all_packets":files,"form_file_sha256":{t:digest(stage/f"forms/{t}/form.json") for t in TRACKS},
                   "participant_api_requests_by_builder":0}
        write(stage/"handoff.json", summary)
        stage.rename(out)
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for flag in ("local","sources","out"):
        ap.add_argument("--"+flag,type=Path,required=True)
    args = ap.parse_args()
    result = build(args.local,args.sources,args.out)
    print(json.dumps({k:result[k] for k in ("case_count","items_per_track","date_counts","first_case")},ensure_ascii=False))
