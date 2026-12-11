"""Compare historical French civil clocks with the archived one-minute UT fields."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from datetime import datetime, date, timedelta, timezone
import hashlib
import gzip
import io
from importlib.resources import files
import json
from math import asin, cos, radians, sin, sqrt
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unicodedata
from zoneinfo import ZoneInfo

PROJECT = Path(__file__).resolve().parents[1]
PROTOCOL = PROJECT / "data/protocols/french-birth-clocks.json"
PARIS_SECONDS = 561
WW1_DEPTS = {"02", "08", "51", "54", "55", "59", "60", "62", "80", "88"}
CITY_SOURCES = {
    "paris": "paris-observatory",
    "lyon": "lyon-archives;lyon-observatory",
    "besancon": "baillaud",
    "brest": "senate-1891;brittany-rail",
}
def paris_zone(protocol):
    raw = files("tzdata.zoneinfo.Europe").joinpath("Paris").read_bytes()
    if hashlib.sha256(raw).hexdigest() != protocol["paris_tzif_sha256"]:
        raise ValueError("Install tzdata==2025.3 in the environment for this check")
    return ZoneInfo.from_file(io.BytesIO(raw), key="Europe/Paris")


def fold(text):
    letters = unicodedata.normalize("NFKD", text.lower().replace("œ", "oe"))
    return "".join(c for c in letters if c.isalnum() and not unicodedata.combining(c))


def km_between(lon, lat, other_lon, other_lat):
    dlon, dlat = radians(other_lon - lon), radians(other_lat - lat)
    term = sin(dlat / 2)**2 + cos(radians(lat))*cos(radians(other_lat))*sin(dlon/2)**2
    return 6371.0 * 2 * asin(sqrt(term))


def city_index(raw):
    index = defaultdict(list)
    for row in json.loads(raw):
        if row.get("centre"):
            index[row["codeDepartement"], fold(row["nom"])].append(row)
            index["INSEE",row["code"]].append(row)
    index["43", "lepuy"] = index["INSEE", "43157"]
    index["71", "saintecroix"] = index["INSEE", "71401"]
    return index


def civil_offset(tzo):
    match = re.fullmatch(r"([+-])(\d{2}):(\d{2})(?::(\d{2}))?", tzo)
    if not match:
        return None
    seconds = 3600 * int(match[2]) + 60 * int(match[3]) + int(match[4] or 0)
    return seconds if match[1] == "+" else -seconds


def assess(person, index, zone):
    b = person["birth_source"]
    local = datetime.fromisoformat(b["DATE"])
    archived_ut = datetime.fromisoformat(b["DATE-UT"])
    day, city, dept = local.date(), fold(b["PLACE"]), b["C2"].zfill(2)
    lon, lat = float(b["LG"]), float(b["LAT"])
    municipal = index.get((dept, city), [])
    insee_birth_code = person.get("insee",{}).get("code_insee_naissance")
    if not municipal and insee_birth_code:
        municipal = index.get(("INSEE",insee_birth_code), [])
    official = municipal[0] if len(municipal) == 1 else None
    geo = None
    if official:
        lon2, lat2 = official["centre"]["coordinates"]
        geo = dict(insee=official["code"], lon=lon2, lat=lat2, distance_km=round(km_between(lon,lat,lon2,lat2),3))
    nominal_lmt = round(lon * 240)
    archived_tzo = civil_offset(b["TZO"])
    tzo_internal = archived_tzo is not None and abs((local-archived_ut).total_seconds()-archived_tzo)<=60
    standard = "unresolved"
    source = None
    offset = None
    status = "needs_clock_evidence"
    if b["CY"] != "FR" or not (-5.5 <= lon <= 10 and 41 <= lat <= 51.5):
        status = "outside_metropolitan_frame"
    elif dept in {"57", "67", "68"} and date(1870,7,19) <= day <= date(1918,12,31):
        status = "franco_german_jurisdiction"
    elif dept in {"06", "73", "74"} and day < date(1861,1,1):
        status = "sardinian_border_review"
    elif dept in WW1_DEPTS and date(1914,8,1) <= day <= date(1918,11,30):
        status = "ww1_commune_occupation_review"
    elif 1940 <= day.year <= 1945:
        status = "ww2_commune_occupation_review"
    elif date(1891,3,14) <= day <= date(1891,3,20) and city not in CITY_SOURCES:
        status = "1891_local_transition_review"
    elif day < date(1891,3,21):
        # The Besançon observatory began transmitting to public clocks in 1885.
        if city in CITY_SOURCES and (city != "besancon" or day.year >= 1885):
            source = CITY_SOURCES[city]
            already_paris = city == "paris" or (city in {"lyon","besancon"} and day >= date(1890,1,1))
            standard = "municipal_PMT" if already_paris else "documented_commune_mean_time"
            offset = PARIS_SECONDS if already_paris else nominal_lmt
            status = "municipal_basis"
            if city == "brest" and day >= date(1891,3,14):
                status, offset = "1891_local_transition_review", None
        else:
            status, standard = "two_clock_sensitivity", "local_mean_or_Paris_mean"
    else:
        first = local.replace(tzinfo=zone, fold=0)
        second = local.replace(tzinfo=zone, fold=1)
        if first.utcoffset() != second.utcoffset():
            status = "clock_fold_or_gap"
        else:
            standard = first.tzname()
            offset = int(first.utcoffset().total_seconds())
            status, source = "national_legal_basis", "1891-law;1911-law;iana-europe"
    result = dict(ogid=person["ogid"], source_grade=person["source_grade"], city=b["PLACE"], department=dept,
                  country=b["CY"], local_clock=local.isoformat(), utc_archived_minute=archived_ut.isoformat(),
                  source_tzo=b["TZO"], source_tzo_consistent=tzo_internal, source_geoid=b["GEOID"],
                  source_lon=lon, source_lat=lat, independent_commune=geo, time_standard=standard,
                  record_minute_class=("whole_hour" if local.minute == 0 else "half_hour" if local.minute == 30 else "other_minute"),
                  status=status, source_id=source, clock_supported=False, grade_is_source_label=True)
    def delta(seconds):
        moment = local - timedelta(seconds=seconds)
        return moment.isoformat(), round((moment - archived_ut).total_seconds(),1)
    if status == "two_clock_sensitivity":
        ut_lmt, err_lmt = delta(nominal_lmt)
        ut_pmt, err_pmt = delta(PARIS_SECONDS)
        result.update(local_mean_utc=ut_lmt, paris_mean_utc=ut_pmt, local_error_vs_archived_s=err_lmt,
                      paris_error_vs_archived_s=err_pmt, clock_spread_s=abs(nominal_lmt-PARIS_SECONDS))
    if offset is not None:
        ut, err = delta(offset)
        result.update(nominal_utc=ut, offset_seconds=offset, error_vs_archived_s=err)
        if abs(err) > 60 or (b["TZO"] and not tzo_internal):
            result["status"] = "archived_UT_disagrees"
        elif not geo:
            result["status"] = "independent_geography_review"
        else:
            use_official = geo["distance_km"] > 10 or str(b["GEOID"]) == "0"
            result["chart_lon"] = geo["lon"] if use_official else lon
            result["chart_lat"] = geo["lat"] if use_official else lat
            result["chart_coordinate_source"] = "official_commune_centre" if use_official else "OGD_checked_against_commune"
            result["clock_supported"] = True
    return result


def run(source, index, zone, output, expected):
    raw = source.read_bytes()
    inputs = [json.loads(line) for line in raw.splitlines() if line]
    fields = ("DATE", "DATE-UT", "TZO", "CY", "C2", "PLACE", "LAT", "LG", "GEOID")
    material = [[r["ogid"], r["source_grade"], [r["birth_source"][name] for name in fields],
                 r.get("insee", {}).get("code_insee_naissance")] for r in inputs]
    canonical = json.dumps(material,ensure_ascii=False,separators=(",",":")).encode("utf8")
    if hashlib.sha256(canonical).hexdigest() != expected["material_sha256"]:
        raise ValueError(f"Frozen cohort or required fields changed: {source.name}")
    rows = [assess(person, index, zone) for person in inputs]
    text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
    if hashlib.sha256(text.encode("utf8")).hexdigest() != expected["rows_sha256"]:
        raise ValueError("Reconstructed clock profiles differ from the frozen reference")
    output.write_text(text, encoding="utf8",newline="\n")
    return dict(input_sha256=hashlib.sha256(raw).hexdigest(), total=len(rows),
                local_date_range=[min(r["local_clock"][:10] for r in rows),max(r["local_clock"][:10] for r in rows)],
                clock_supported=sum(r["clock_supported"] for r in rows),
                clock_supported_pre1891=sum(r["clock_supported"] and r["local_clock"]<"1891-03-14" for r in rows),
                status=Counter(r["status"] for r in rows), record_minutes=Counter(r["record_minute_class"] for r in rows),
                restricted_source_clock_supported=Counter(str(r["source_grade"]) for r in rows if r["clock_supported"]),
                clock_supported_precision=Counter(r["record_minute_class"] for r in rows if r["clock_supported"]),
                chart_coordinate_source=Counter(r["chart_coordinate_source"] for r in rows if r["clock_supported"]),
                geocoded=sum(bool(r["independent_commune"]) and r["independent_commune"]["distance_km"]<=10 for r in rows),
                geo_zero=sum(str(r["source_geoid"])=="0" for r in rows),
                output_sha256=hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--career", type=Path, required=True)
    cli.add_argument("--deaths", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(PROJECT) or output.exists():
        cli.error("Choose a fresh output directory outside this public repository")
    protocol = json.loads(PROTOCOL.read_bytes())
    packed = (PROJECT / protocol["commune_file"]).read_bytes()
    if hashlib.sha256(packed).hexdigest() != protocol["commune_gzip_sha256"]:
        raise ValueError("Frozen geographic snapshot changed")
    geodata = gzip.decompress(packed)
    zone = paris_zone(protocol)
    index = city_index(geodata)
    sources = {"career": args.career, "deaths": args.deaths}
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "profiles"
        stage.mkdir()
        summary = {k: run(p,index,zone,stage/f"{k}.private.jsonl",protocol["cohorts"][k])
                   for k,p in sources.items()}
        summary["checked_utc"] = datetime.now(timezone.utc).isoformat()
        summary["official_geodata_sha256"] = hashlib.sha256(geodata).hexdigest()
        summary["derivation"] = "Open Gauquelin (CC BY-SA 4.0), Assemblée nationale, Insee, API Découpage administratif"
        (stage/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf8")
        stage.rename(output)
    print(json.dumps(summary,ensure_ascii=False))
