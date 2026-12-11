"""Compile offline, matched contest forms from a frozen local reconstruction."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from importlib import resources
from importlib.metadata import version
from itertools import product
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

import astronomy
import erfa

from .charts import read_view
from .views import canonical_hash, labels, read_json, read_rows, shared_facts, unique_index, write_json

TRACKS = ("western", "jyotish", "no_chart", "bazi", "ziwei")
SIGNS = "白羊 金牛 双子 巨蟹 狮子 处女 天秤 天蝎 射手 摩羯 水瓶 双鱼".split()
RULERS = "火星 金星 水星 月亮 太阳 水星 金星 火星 木星 土星 土星 木星".split()
PLANETS = dict(zip("太阳 月亮 水星 金星 火星 木星 土星 天王星 海王星 冥王星".split(),
                   "Sun Moon Mercury Venus Mars Jupiter Saturn Uranus Neptune Pluto".split()))
STARS = ("Ashwini Bharani Krittika Rohini Mrigashira Ardra Punarvasu Pushya Ashlesha Magha "
         "Purva-Phalguni Uttara-Phalguni Hasta Chitra Swati Vishakha Anuradha Jyeshtha Mula "
         "Purva-Ashadha Uttara-Ashadha Shravana Dhanishta Shatabhisha Purva-Bhadrapada "
         "Uttara-Bhadrapada Revati").split()
J2000 = 2451545.0
# J2000 mean Lahiri zero point in the Swiss Ephemeris 2.10 convention.
J2000_LAHIRI = 23.8570923254552
HK_LAT = 22 + 18 / 60 + 7.3 / 3600
HK_LON = 114 + 10 / 60 + 27.6 / 3600
HK_LAT_RANGE = (22 + 8 / 60, 22 + 35 / 60)
HK_LON_RANGE = (113 + 49 / 60, 114 + 31 / 60)


def civil_time(birth, expected):
    """Use the registered civil reading, independently cross-check the IANA conversion."""
    naive = datetime(*(birth[field] for field in ("year", "month", "day", "hour", "minute")))
    if (birth["place"] != "香港" or birth["approximate"] is not False
            or birth["timezone"] != "Asia/Hong_Kong"):
        raise ValueError("Unregistered place or civil reading")
    with resources.files("tzdata.zoneinfo.Asia").joinpath("Hong_Kong").open("rb") as stream:
        tz = ZoneInfo.from_file(stream, "Asia/Hong_Kong")
    local = naive.replace(tzinfo=tz)
    utc = local.astimezone(timezone.utc)
    if (local.utcoffset() != timedelta(hours=expected["offset_hours"])
            or birth["utc_offset"] != local.isoformat()[-6:]
            or birth["dst"] is not bool(local.dst())
            or utc.astimezone(tz).replace(tzinfo=None) != naive
            or local.utcoffset() != local.replace(fold=1).utcoffset()):
        raise ValueError("Ambiguous time or historical time-zone disagreement")
    return local, utc


def geometry(utc, latitude, longitude):
    t = astronomy.Time.Make(utc.year, utc.month, utc.day, utc.hour, utc.minute,
                            utc.second + utc.microsecond / 1e6)
    dpsi, deps = erfa.nut06a(J2000, t.tt)
    obliquity = erfa.obl06(J2000, t.tt) + deps
    lst = math.radians(15 * astronomy.SiderealTime(t) + longitude)
    asc = math.degrees(math.atan2(math.cos(lst),
                       -math.sin(lst) * math.cos(obliquity) - math.tan(math.radians(latitude)) * math.sin(obliquity))) % 360
    pa = erfa.p06e(J2000, t.tt)[12]
    ayan = J2000_LAHIRI + math.degrees(pa + dpsi)
    nodes = math.degrees(erfa.faom03(t.tt / 36525) + dpsi) % 360
    return t, asc, ayan, nodes


def positions(t):
    return {name: astronomy.Ecliptic(astronomy.GeoVector(getattr(astronomy.Body, body), t, True)).elon
            for name, body in PLANETS.items()}


def zodiac(angle):
    angle %= 360
    return {"黄经度": round(angle, 5) % 360, "星座": SIGNS[int(angle // 30)],
            "座内度": round(angle % 30, 5)}


def natal_chart(track, asc, ayan, nodes, longitudes):
    sidereal = track == "jyotish"
    if track not in ("western", "jyotish"):
        raise ValueError("Unknown natal system")
    offset = ayan if sidereal else 0
    rising = (asc - offset) % 360
    first = int(rising // 30)
    houses = []
    for house in range(1, 13):
        sign = (first + house - 1) % 12
        houses.append({"宫": house, "起始黄经度": sign * 30, "星座": SIGNS[sign], "宫主": RULERS[sign]})
    bodies = longitudes
    if sidereal:
        bodies = {name: longitudes[name] for name in list(PLANETS)[:7]}
        bodies.update({"罗睺": nodes, "计都": (nodes + 180) % 360})
    stars = {}
    for name, tropical in bodies.items():
        angle = (tropical - offset) % 360
        stars[name] = {**zodiac(angle), "宫": (int(angle // 30) - first) % 12 + 1}
    chart = {"黄道": "Lahiri 恒星黄道" if sidereal else "热带黄道", "宫制": "整宫制",
             "宫主制": "传统七曜守护", "上升点": zodiac(rising), "十二宫": houses, "星体": stars}
    if sidereal:
        moon = (longitudes["月亮"] - offset) % 360
        quarter = int(moon * 108 / 360)
        chart.update({"盘式": "D1 Rāśi", "交点": "月球平均升交点及其对点",
                      "月亮宿": STARS[quarter // 4], "宿足": quarter % 4 + 1})
    return chart


def fingerprint(charts):
    return tuple((chart["上升点"]["星座"], tuple((p["星座"], p["宫"]) for p in chart["星体"].values()),
                  chart.get("月亮宿"), chart.get("宿足")) for chart in charts)


def chinese_branch(standard):
    return ((standard.hour + 1) // 2) % 12


def compute_case(local, utc, seconds):
    center = geometry(utc, HK_LAT, HK_LON)
    t, asc, ayan, nodes = center
    longitudes = positions(t)
    charts = {k: natal_chart(k, asc, ayan, nodes, longitudes) for k in TRACKS[:2]}
    central = fingerprint(charts.values())
    shifts = []
    reasons = set()
    standard = local.replace(tzinfo=None) - local.dst()
    for dt in (-seconds, seconds):
        delta = timedelta(seconds=dt)
        if chinese_branch(standard + delta) != chinese_branch(standard):
            reasons.add("Chinese standard-time two-hour branch changes")
        sample_time = utc + delta
        sample_positions = positions(geometry(sample_time, HK_LAT, HK_LON)[0])
        for lat, lon in product(HK_LAT_RANGE, HK_LON_RANGE):
            _, angle, sidereal, node = geometry(sample_time, lat, lon)
            shifts.append(abs((angle - asc + 180) % 360 - 180))
            alternative = [natal_chart(k, angle, sidereal, node, sample_positions) for k in TRACKS[:2]]
            if fingerprint(alternative) != central:
                reasons.add("Ascendant, house, sign or lunar mansion division changes")
    return charts, {"max_ascendant_shift_deg": round(max(shifts), 5), "reasons": sorted(reasons),
                    "utc": utc.isoformat(), "standard_time_for_chinese_charts": standard.isoformat(),
                    "true_lahiri_deg": round(ayan, 8)}


REFERENCE_ENGINE = "mingli-agent-cli/0.4.0"
REFERENCE_PUBLIC_PROTOCOL = "7ccf7f7898ad5cb27eb6c9618646c94adf769ddbf65c68179b57b0da55e1a9ca"
REFERENCE_CHART_DIGEST = "62477ed2d587a4e1cb07aef3e3369293951c75bd4a633a69472ac2b268dcb2b5"


def load_protocol(path):
    descriptor = read_json(path)
    if descriptor["schema"] == "natal-migration-protocol/1":
        if sha256(path.read_bytes()).hexdigest() != REFERENCE_PUBLIC_PROTOCOL:
            raise ValueError("For a new build use the public v2 protocol or its registered public v1 base")
        return descriptor, None
    if descriptor["schema"] != "natal-migration-public-protocol/2" or descriptor["base_protocol"] != "natal-migration.json":
        raise ValueError("Unknown natal migration protocol version")
    base = path.with_name(descriptor["base_protocol"])
    if sha256(base.read_bytes()).hexdigest() != descriptor["base_protocol_sha256"] or descriptor["base_protocol_sha256"] != REFERENCE_PUBLIC_PROTOCOL:
        raise ValueError("Incorrect public source protocol")
    original = read_json(base)
    if descriptor["source_commit"] != original["source_commit"]:
        raise ValueError("Inconsistent contest source revision")
    return original, descriptor


def confirm_materials(cases, manifest, question_count, engine, registration):
    charts = [[cid, {t: manifest[cid]["charts_sha256"][t] for t in ("bazi", "ziwei")}] for cid in cases]
    chart_digest = canonical_hash(charts)
    if registration is None:
        if engine != REFERENCE_ENGINE or chart_digest != REFERENCE_CHART_DIGEST:
            raise ValueError("Public protocol v1 requires the registered reference-engine charts")
        return {}
    if (cases != registration["case_ids"] or question_count != registration["question_count"]
            or engine not in registration["chart_engines"]):
        raise ValueError("Engine or six-case selection is not registered")
    if chart_digest != registration["chart_engines"][engine]["content_sha256"]:
        raise ValueError("Actual Chinese chart content differs from the declared engine")
    shared = [[cid, manifest[cid]["item_ids"], manifest[cid]["shared_sha256"],
               manifest[cid]["packet_file_sha256"]["no_chart"]] for cid in cases]
    shared_digest = canonical_hash(shared)
    if shared_digest != registration["shared_cohort_sha256"]:
        raise ValueError("No-chart templates or item order differ from the registered cohort")
    return {"protocol_schema": registration["schema"], "source_commit": registration["source_commit"],
            "base_protocol_sha256": registration["base_protocol_sha256"], "chinese_chart_engine": engine,
            "chinese_chart_content_sha256": chart_digest, "shared_cohort_sha256": shared_digest,
            "historical_step_reference": registration["frozen_step_reference"]}


def build(root, destination, protocol_path, *, chart_root=None):
    protocol, registration = load_protocol(protocol_path)
    chart_root = Path(chart_root) if chart_root is not None else root / "charts"
    engine = read_json(chart_root / "index.json").get("engine")
    for name, expected in protocol["build_packages"].items():
        if version(name) != expected:
            raise ValueError(f"Require {name}=={expected}")
    for name, digest in protocol["local_input_sha256"].items():
        if sha256((root / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Input changed: {name}")
    allowed = registration["chart_engines"] if registration is not None else {REFERENCE_ENGINE}
    if engine not in allowed:
        raise ValueError("Chart index does not declare a registered engine")
    if destination.exists():
        raise FileExistsError(destination)
    cases = unique_index(read_rows(root / "cases.jsonl"), "case_id")
    items = unique_index(read_rows(root / "items.jsonl"), "item_id")
    keys = unique_index(read_rows(root / "keys.jsonl"), "item_id")
    eligible = set(read_json(root / "subsets.json")["paired_quality"])
    retained, audit, score_keys, manifest = [], {}, [], {}
    with TemporaryDirectory(dir=destination.parent) as tmp:
        stage = Path(tmp) / "pack"
        for track in TRACKS:
            (stage / "forms" / track / "packets").mkdir(parents=True)
        (stage / "private").mkdir()
        for cid, selection in protocol["candidates"].items():
            case = cases[cid]
            birth = case["profile"]["birth"]
            local, utc = civil_time(birth, selection)
            charts, check = compute_case(local, utc, selection["uncertainty_seconds"])
            audit[cid] = {**check, "source": case["question_provenance"], "birth": birth,
                          "source_blob": case["source_blob"], "split_cluster": case["split_cluster"]}
            if check["reasons"]:
                continue
            retained.append(cid)
            charts.update({track: read_view(chart_root, cid, track) for track in ("bazi", "ziwei")})
            charts["no_chart"] = None
            questions = []
            seen = set()
            for qid in selection["item_ids"]:
                row, key = items[qid], keys[qid]
                allowed = set(labels(row))
                if (row["case_id"] != cid or qid not in eligible or row["explicit_method_cues"]
                        or key["answer_source"] != "official" or len(key["accepted_answers"]) != 1
                        or not set(key["accepted_answers"]) <= allowed or not set(row["depends_on_item_ids"]) <= seen):
                    raise ValueError(f"Invalid question or key {qid}")
                seen.add(qid)
                questions.append({name: row[name] for name in ("item_id", "question", "options")})
                score_keys.append(dict(case_id=cid, **key))
            shared = dict(case_id=cid, reference_year=case["year"], birth_calendar_year=birth["year"],
                          gender=case["profile"]["gender"], shared_context=shared_facts(case, "neutral-facts"),
                          questions=questions)
            metadata = {"shared_sha256": canonical_hash(shared), "item_ids": selection["item_ids"],
                        "charts_sha256": {}, "packet_file_sha256": {}}
            for track in TRACKS:
                packet = dict(**shared, chart=charts[track])
                path = stage / "forms" / track / "packets" / f"{cid}.json"
                write_json(path, packet)
                metadata["charts_sha256"][track] = canonical_hash(charts[track])
                metadata["packet_file_sha256"][track] = sha256(path.read_bytes()).hexdigest()
            manifest[cid] = metadata
        if not retained:
            raise ValueError("No stable case")
        write_json(stage / "private" / "source-audit.json", audit)
        write_json(stage / "private" / "keys.json", score_keys)
        identity = confirm_materials(retained, manifest, len(score_keys), engine, registration)
        methods = dict(protocol["chart_methods"])
        if registration is not None:
            methods.update(registration["chart_engines"][engine]["chart_methods"])
        result = dict(schema="natal-migration/1", case_ids=retained, cases=manifest,
                      candidate_count=len(audit), question_count=len(score_keys), tracks=list(TRACKS),
                      protocol_sha256=sha256(protocol_path.read_bytes()).hexdigest(),
                      chart_methods=methods, **identity)
        write_json(stage / "handoff.json", result)
        stage.rename(destination)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--protocol", default=Path("data/protocols/natal-migration-public-v2.json"), type=Path)
    parser.add_argument("--chart-root", type=Path, help="Use a separately built and indexed chart directory")
    args = parser.parse_args()
    result = build(args.root, args.output, args.protocol, chart_root=args.chart_root)
    print(f"{len(result['case_ids'])} cases, {result['question_count']} questions per track")


if __name__ == "__main__":
    main()
