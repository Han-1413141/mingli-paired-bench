"""Source adapters for AstroSage's 2013–2015 birth-chart contest.

Input HTML, original diagrams, transcription and reduced charts stay with the organizer.
Only non-identifying result codes, provenance and grouped diagnostics may be exported.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
from importlib import resources
import re
import unicodedata
from zoneinfo import ZoneInfo

from .atlas_methods import check
from .views import canonical_hash, read_json, unique_index


ROOT_URL = "https://www.astrosage.com/quiz/"
HALL = ROOT_URL + "astrosage-astrology-quiz-hall-of-fame.asp"
HEALTH = {12, 14, 16, 17, 19, 20}
CLOCK = set(range(1, 28)) - HEALTH
SOURCE_ALPHABET = "ABCD"
# Independent reading of the English result block. The open response in round 4
# has no letter. The original two-field event is kept in a separate file.
READING = ("BAD-" "BDA" "CDA" "CAA" "CAC" "ADB" "DBC" "ABC" "AA")
POINTS = ("上升点", "太阳", "月亮", "火星", "水星", "木星", "金星", "土星", "罗睺")
THEMES = {
    "occupation": {1, 2, 3, 5, 7, 15, 18, 22, 23, 24},
    "education": {25, 26}, "family": {4, 6, 13, 27},
    "dated_event": {8, 9, 10, 11, 21}, "medical_reference": HEALTH,
}


def normalized(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def page_text(path):
    from bs4 import BeautifulSoup
    doc = BeautifulSoup(path.read_bytes().decode("utf-8", errors="replace"), "html.parser")
    return normalized(doc.get_text(" ", strip=True))


def source(root, label, url=None, image=False):
    record = read_json(root / (label + ".json"))
    path = root / (label + ".html")
    body = path.read_bytes()
    check(len(body) == record["bytes"] and hashlib.sha256(body).hexdigest() == record["sha256"],
          f"Source checksum mismatch: {label}")
    if url is not None:
        check(record["requested_url"] == url, f"Unexpected source: {label}")
    check(record["url"].startswith(ROOT_URL), f"Wrong host for {label}")
    if image:
        from PIL import Image
        with Image.open(path) as chart:
            check(chart.width >= 380 and chart.height >= 290, f"Incomplete chart: {label}")
            chart.verify()
    return dict(url=record["url"], sha256=record["sha256"], bytes=record["bytes"],
                retrieved_utc=record["retrieved_utc"])


def hall_counts(root):
    from bs4 import BeautifulSoup
    doc = BeautifulSoup((root / "sagehall.html").read_bytes().decode("utf-8", "replace"), "html.parser")
    entries = {}
    for row in doc.find_all("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) != 5:
            continue
        fields = [normalized(c.get_text(" ", strip=True)) for c in cells]
        if not fields[0].isdigit() or not fields[3].isdigit():
            continue
        number = int(fields[0])
        check(number not in entries, "Repeated contest in the organizer table")
        check(fields[4] and any(("astrologyquiz%d.asp" % number) in a.get("href", "")
                                for a in cells[1].find_all("a")), "Mismatched contest link")
        entries[number] = dict(quiz_date=datetime.strptime(fields[2], "%B %d, %Y").date().isoformat(),
                               participants=int(fields[3]), listed_names=True)
    check(sorted(entries) == list(range(1, 28)), "Incomplete participation ledger")
    return entries


def extract_choice(text, n):
    result = re.search(r"(?:Correct Answer of Quiz \d+\s*(?:is\s*)?|Right answer is Option\s*)\(([A-D])\)",
                       text, re.I)
    check(result and result[1].upper() == READING[n-1], f"Check result for {n}")
    before = text[:result.start()]
    # Read only the invitation above the first birth record. In some pages the
    # article's container ends before the result block.
    invitation = re.split(r"\b(?:Gender|Sex)\s*:", before, 1, flags=re.I)[0]
    parts = list(re.finditer(r"\bAnswer options\s*:?\s*(?:\(select any one\))?", invitation, re.I))
    check(parts, f"Missing answer block at {n}")
    raw = invitation[parts[-1].end():]
    markers = list(re.finditer(r"(?<!\w)\(?([A-D])\)", raw, re.I))
    check("".join(m[1].upper() for m in markers) == SOURCE_ALPHABET, f"Ambiguous option boundary at {n}")
    options = {}
    for j, m in enumerate(markers):
        end = markers[j+1].start() if j < 3 else len(raw)
        chunk = raw[m.end():end].strip()
        if j == 3:
            chunk = re.split(r"Birth Details|हिन्दी|हिंदी|Native.s [Bb]irth|Click here|Birth Information", chunk, 1,
                             flags=re.I)[0]
        options[m[1].upper()] = chunk.strip()
    check(len(set(options.values())) == 4 and all(1 < len(x) < 78 for x in options.values()), f"Options at {n}")
    check(all(not re.search(r"Birth|Answers|Gender|Click|[^\x00-\x7F]", x, re.I)
              for x in options.values()), f"Stray page material at {n}")
    return result[1].upper(), options


def clock(text):
    match = re.search(
        r"(?:Gender|Sex)\s*:\s*(Male|Female)\s+Date of Birth\s*:\s*(.*?)\s+Time of Birth\s*:\s*(.*?)"
        r"\s+Place of Birth\s*:\s*(.*?)\s+Longitude\s*:\s*(\d+):(\d+)\s*E\s+Latitude\s*:\s*(\d+):(\d+)\s*N",
        text, re.I)
    check(match, "Birth fields incomplete")
    gender, birth, hour, place, *geo = match.groups()
    for pattern in ("%d %B %Y", "%B %d %Y", "%d-%m-%Y"):
        try:
            day = datetime.strptime(normalized(birth.replace(",", " ")), pattern)
            break
        except ValueError:
            pass
    else:
        raise ValueError("Unknown day convention")
    hour = hour.replace(" IST", "").strip()
    value = datetime.strptime(hour, "%I:%M %p" if hour.endswith(("AM", "PM")) else "%H:%M")
    moment = day.replace(hour=value.hour, minute=value.minute)
    x, xm, y, ym = map(int, geo)
    check(0 <= xm < 60 and 0 <= ym < 60 and 65 <= x < 98 and 6 <= y <= 37, "Geographic range")
    return dict(local=moment.isoformat(), gender=gender.lower(), location=place, longitude=x+xm/60,
                latitude=y+ym/60)


def india_utc(moment):
    with resources.files("tzdata.zoneinfo.Asia").joinpath("Kolkata").open("rb") as fp:
        zone = ZoneInfo.from_file(fp, "Asia/Kolkata")
    instant = moment.replace(tzinfo=zone)
    check(instant.utcoffset() == timedelta(minutes=330) and not instant.dst() and
          instant.replace(fold=1).utcoffset() == instant.utcoffset(), "IST clock not verified")
    return instant.astimezone(timezone.utc)


def angles(path):
    records = {}
    for line in path.read_text("utf-8-sig").splitlines():
        if not line.strip():
            continue
        tokens = line.split()
        check(len(tokens) == 20, "Expected round, ASC D1, ASC D9, nine DMS and eight D1 signs")
        n, asc, nav = map(int, tokens[:3])
        signs = [asc, *map(int, tokens[12:])]
        check(n in CLOCK and n not in records and all(1 <= k <= 12 for k in [nav, *signs]), "Invalid D1 or D9")
        arc = {}
        for key, sign, triple in zip(POINTS, signs, tokens[3:12], strict=True):
            d, m, s = map(int, triple.split("-"))
            check(0 <= d < 30 and 0 <= m < 60 and (0 <= s < 60 or
                  (n == 23 and key == "上升点" and triple == "21-15-60")), "Invalid sexagesimal reading")
            arc[key] = ((sign-1)*30+d)*3600 + m*60 + s
        check(arc["上升点"] // 12000 % 12 + 1 == nav, f"D1 and D9 disagree on the ascendant for round {n}")
        records[n] = dict(arcsec=arc, asc_d9=nav, raw_fields=tokens)
    check(records.keys() == CLOCK, "Incomplete non-medical transcriptions")
    return records


def reconstruct(record, *, latitude=None, shift=0):
    from .natal_migration import geometry, natal_chart, positions
    moment = datetime.fromisoformat(record["local"]) + timedelta(seconds=shift)
    utc = india_utc(moment)
    time, asc, ayan, nodes = geometry(utc, record["latitude"] if latitude is None else latitude,
                                     record["longitude"])
    tropical = positions(time)
    return {name: natal_chart(name, asc, ayan, nodes, tropical) for name in ("jyotish", "western")}


def compare_chart(chart, original):
    values = {key: item["黄经度"] for key, item in chart["星体"].items()}
    values["上升点"] = chart["上升点"]["黄经度"]
    errors = {}
    changed = []
    for key, arc in original["arcsec"].items():
        angle = values[key]
        errors[key] = round(abs(((angle - arc / 3600) + 180) % 360 - 180) * 3600, 2)
        if int(angle // 30) != arc // 108000:
            changed.append(key)
    return dict(absolute_arcsec=errors, sign_change=changed, max_absolute_arcsec=max(errors.values()),
                asc_d9_match=int(values["上升点"] * 9 // 30) % 12 + 1 == original["asc_d9"])


def records(root, transcription=None):
    refs = angles(transcription) if transcription is not None else {}
    participants = hall_counts(root)
    for n in range(1, 28):
        tag = "sage" + str(n)
        base = ROOT_URL + "astrologyquiz" + str(n)
        sources = {"en": source(root, tag, base + ".asp")}
        content = page_text(root / (tag + ".html"))
        for side in (1, 2):
            key = f"sagediagram-{n}-{side}"
            image = source(root, key, image=True)
            check(image["url"].split("/quiz/")[-1] in (root / (tag + ".html")).read_text("utf8", "replace"),
                  f"Orphan diagram at {n}")
            sources["diagram_" + str(side)] = image
        hi = None
        if n >= 13:
            sources["hi"] = source(root, tag+"hi", base + "-hindi.asp")
            translation = page_text(root / (tag+"hi.html"))
            result = re.search(r"सहीं? ज[वब]ाब है [^()]{1,16}\(([A-D])\)", translation)
            hi = result[1] if result else None
            check(hi == (None if n == 13 else READING[n-1]), f"Translation drift for {n}")
        if n == 4:
            check("A female child was born on 20 July 1992" in content, "Open event drift")
            key, options = None, {}
        else:
            key, options = extract_choice(content, n)
        result = dict(number=n, date=participants[n]["quiz_date"], participation=participants[n],
                      topic=next(k for k, group in THEMES.items() if n in group),
                      sources=sources, verified_second_language=bool(hi), original_key=key)
        if n in CLOCK:
            stamp = clock(content)
            charts = reconstruct(stamp)
            result.update(birth=stamp, chart=charts, english_options=options)
            if refs:
                comparison = compare_chart(charts["jyotish"], refs[n])
                result.update(original=refs[n], comparison=comparison)
        yield result


# Compact task descriptions. Rebuild the four alternative outcomes from the source
# locally. This prevents public mirrors containing exact dates, living participants
# or copies of the contest questions and diagrams.
QUESTION = {
    1: "此人从事什么职业？",
    2: "此人从事什么职业？",
    3: "此人从事什么职业？",
    5: "已知此人从事新闻工作。他具体负责哪方面的工作？",
    6: "她结婚时正值木星大运、计都分运和木星次分运。哪项最符合这段婚姻的缔结方式？",
    7: "此人从事什么职业？",
    8: "2013 年 9 月 4 日，她遇到了哪件事？",
    9: "2009 年 6 月 11 日，她遇到了哪件事？",
    10: "2013 年 11 月 21 日至 12 月 10 日之间，他经历了哪件事？",
    11: "此人在 2010 年 11 月 5 日至 12 日之间去世。按当年记录，原因是哪一项？",
    13: "2014 年 2 月 14 日，她失去一位亲人。这位亲人是她的谁？",
    15: "2013 年 11 月 21 日，她开始了第一份工作，工作单位属于哪一类？",
    18: "这位男性从事什么工作？",
    21: "在他一生的第 35 年中，发生了哪件事？",
    22: "此人的收入来自哪个行业？",
    23: "此人从事什么职业？",
    24: "此人从事什么职业？",
    25: "他受教育的专业方向属于哪一类？",
    26: "她就读的是哪种本科专业？",
    27: "她在哪一年、哪一个月结婚？",
}


def evidence_fingerprint(row):
    """Bind the actual record and the entire option set, without dynamic site elements."""
    fields = ("number", "date", "participation", "topic", "verified_second_language",
              "original_key", "birth", "english_options")
    return canonical_hash({key: row[key] for key in fields if key in row})


def printed_positions(arc):
    """Coordinates in the original diagram. Never derive missing values from answers."""
    from .natal_migration import SIGNS
    body = {}
    for name, value in {**arc, "计都": (arc["罗睺"] + 648000) % 1296000}.items():
        body[name] = {"D1": SIGNS[value // 108000], "座内角秒": value % 108000,
                      "D9": SIGNS[(value // 12000) % 12]}
    return {"版本": "Lahiri，按原图 D1 座内角秒推算 D9", "位置": body}


def case_views(row, companion, node_dir):
    from .atlas_build import extend
    from .atlas_methods import PILLAR_METHODS, DATE_METHODS, SKY_METHODS
    from .charts import portable_bazi, portable_ziwei, validate_view
    # Bind the pinned 1.4.8 calendar before either adapter imports it.
    from birth_support.core.calendar import solar_class
    solar_class()
    stamp = row["birth"]
    dt = datetime.fromisoformat(stamp["local"])
    cid = f"INQ{row['number']:02d}"
    # The chart adapter accepts only Cnnn. The identifier used inside this call is
    # transient and never becomes a BaziQA case or an answer lookup.
    internal_id = f"C{900+row['number']}"
    birth = dict(year=dt.year, month=dt.month, day=dt.day, hour=dt.hour, minute=dt.minute,
                 gender=stamp["gender"], approximate=False, dst=False, utc_offset="+05:30")
    bazi = validate_view(portable_bazi(internal_id, birth), internal_id, "bazi")
    ziwei = validate_view(portable_ziwei(internal_id, birth, node_dir), internal_id, "ziwei")
    panels = dict(no_chart=None, bazi=bazi, ziwei=ziwei, **row["chart"])
    if "original" in row:
        panels["jyotish_printed"] = printed_positions(row["original"]["arcsec"])
    data = dict(bazi=bazi, birth=birth, date=dt.date(), year=dt.year, gender=birth["gender"], **row["chart"])
    excluded = extend(cid, data, PILLAR_METHODS + DATE_METHODS + SKY_METHODS, panels, companion)
    return panels, excluded


def contest_case(row, panels, excluded):
    n = row["number"]
    check(n in QUESTION, "Use only eligible single-choice contests")
    cid = f"INQ{n:02d}"
    qid = f"ASTRO-IN-{n:02d}"
    original = row["birth"]
    year = int(row["date"][:4])
    common = dict(reference_year=year, birth_calendar_year=int(original["local"][:4]),
                  gender=original["gender"], shared_context=["出生地在印度，沿用当时当地民用时间。"],
                  questions=[dict(item_id="1", question=QUESTION[n], options=row["english_options"])])
    check(list(row["english_options"]) == list(SOURCE_ALPHABET), "Incomplete options")
    scopes = ["india_original20"]
    if n != 22:
        scopes.append("india_clean19")
    return dict(case_id=cid, kind="choice", group=cid, scopes=scopes,
                items={qid: dict(number="1", locked=False, dependencies=[], coordinate=f"quiz-{n}")},
                source_year=year, common=common, charts=panels, excluded=excluded,
                precision="civil_minute", birth_evidence="organizer_report",
                source_digest=evidence_fingerprint(row))


def birth_event(raw):
    """Round 4. Distinguish partial fields from a joint hit. Never accept a year alone."""
    from .atlas_eval import strict_json
    target = datetime(1992, 7, 20).date()
    invalid = dict(status="invalid_format", exact=False, year=None, month=None, date=None,
                   sex=None, abs_days=None)
    try:
        obj = strict_json(raw)
    except (ValueError, TypeError, RecursionError):
        return invalid
    if type(obj) is not dict or set(obj) != {"date", "sex"}:
        return invalid
    day, sex = obj["date"], obj["sex"]
    if type(day) is not str or sex not in ("male", "female", "X"):
        return invalid
    observed = None
    if day != "X":
        try:
            observed = datetime.strptime(day, "%Y-%m-%d").date()
        except ValueError:
            return invalid
        if observed.isoformat() != day:
            return invalid
    both = observed is not None and sex != "X"
    hit = observed == target and sex == "female"
    status = ("correct" if hit else "wrong") if both else ("abstain" if not observed and sex == "X" else "partial")
    return dict(status=status, exact=hit, year=observed.year == target.year if observed else None,
                month=observed.strftime("%Y-%m") == "1992-07" if observed else None,
                date=observed == target if observed else None, sex=sex == "female" if sex != "X" else None,
                abs_days=abs((observed - target).days) if observed else None)


def event_report(bundle, submissions):
    from .atlas_eval import checked_replies, read_strict
    plan = read_strict(bundle / "organizer/plan.json")
    commitment = read_strict(bundle / "commitment.json")
    check(commitment == dict(plan_sha256=canonical_hash(plan), cases=1, prompts=len(plan)), "Changed event plan")
    unique_index(plan, "track")
    registered = unique_index(plan, "unit")
    check(set(p.name for p in (bundle / "participant").iterdir()) ==
          {k + ".json" for k in registered}, "Unexpected question packet")
    replies = checked_replies({"units": plan}, submissions)
    results = {}
    for entry in plan:
        unit = entry["unit"]
        body = read_strict(bundle / "participant" / (unit + ".json"))
        check(canonical_hash(body) == entry["payload_sha256"], "Unexpected event prompt")
        if unit not in replies:
            score = dict(status="missing", exact=False)
        elif replies[unit].get("failure"):
            score = dict(status="technical", exact=False)
        else:
            score = birth_event(replies[unit]["output"])
        results[entry["track"]] = score
    return dict(source_round=4, people=1, conditions=results, plan_sha256=commitment["plan_sha256"],
                published_winner=birth_event('{"date":"1992-08-15","sex":"male"}'))


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    from .atlas_build import write
    from .atlas_eval import strict_json
    cli = argparse.ArgumentParser(description="Offline scoring for the single open event in round 4")
    cli.add_argument("--bundle", type=Path, required=True)
    cli.add_argument("--responses", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    replies = [strict_json(s) for s in args.responses.read_text("utf-8-sig").splitlines() if s.strip()]
    report = event_report(args.bundle, replies)
    write(args.out, report)
    print(report)
