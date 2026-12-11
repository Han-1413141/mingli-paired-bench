"""Check a registered later cohort independently of the original career and death cohorts."""
from argparse import ArgumentParser
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import gzip
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import check_french_birth_clocks as base

PROTOCOL = base.PROJECT / "data/protocols/french-event-birth-clocks.json"
ELIGIBILITY_FIELDS = ("DATE","DATE-UT","TZO","CY","C2","PLACE","LAT","LG","GEOID")


def material_digest(records):
    fields = [[r["ogid"], r["source_grade"], [r["birth_source"][k] for k in ELIGIBILITY_FIELDS],
               r.get("insee", {}).get("code_insee_naissance")] for r in records]
    return sha256(json.dumps(fields,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()


def profile(person, index, zone):
    birth = person["birth_source"]
    local = datetime.fromisoformat(birth["DATE"])
    day = local.date()
    city = base.fold(birth["PLACE"])
    result = base.assess(person, index, zone)
    if (birth["CY"] == "DZ" and city == "mondovi" and
            date(1911,3,12) <= day < date(1914,8,1)):
        lon, lat = 7.75, 36.68333
        distance = base.km_between(lon, lat, result["source_lon"], result["source_lat"])
        result["independent_commune"] = dict(id="GeoNames:2499054", lon=lon, lat=lat,
                                             distance_km=round(distance,3))
        result = occupied_clock(result, local, 0, "WET", "1911-law;iana-algiers;drean-history;drean-location")
        if result["clock_supported"]:
            result.update(chart_lon=lon, chart_lat=lat, chart_coordinate_source="documented_Drean_commune")
        else:
            result["status"] = "archived_UT_disagrees"
        return result
    if (result["status"] == "franco_german_jurisdiction" and city == "ribeauville" and
            date(1893,4,2) <= day < date(1914,8,1)):
        return occupied_clock(result, local, 3600, "CET", "alsace-moselle;reich-law-1893")
    if (result["status"] == "ww2_commune_occupation_review" and city == "seclin" and
            date(1940,6,1) <= day <= date(1940,6,30)):
        return occupied_clock(result, local, 7200, "CEST", "seclin-municipal-history;nord-time-order;poulle")
    if city == "bruxelles" and birth["CY"] == "BE" and date(1842,1,1) <= day < date(1914,8,1):
        if day == date(1892,5,1):
            result["status"] = "brussels_transition_review"
            return result
        before = day < date(1892,5,1)
        seconds = 1050 if before else 0
        ut = local-timedelta(seconds=seconds)
        error = (ut-datetime.fromisoformat(birth["DATE-UT"])).total_seconds()
        ref_lon, ref_lat = 4+20/60, 50+50/60
        lon, lat = float(birth["LG"]), float(birth["LAT"])
        distance = base.km_between(ref_lon, ref_lat, lon, lat)
        result.update(time_standard="Brussels_mean_time" if before else "WET",
                      offset_seconds=seconds, nominal_utc=ut.isoformat(), error_vs_archived_s=error,
                      source_id="belgian-observatory;liege-1892;iana-brussels",
                      independent_commune={"id":"Europe/Brussels", "lon":ref_lon, "lat":ref_lat,
                                           "distance_km":round(distance,3)})
        result["clock_supported"] = (abs(error)<=60 and distance<=10
                                     and (not birth["TZO"] or result["source_tzo_consistent"]))
        if result["clock_supported"]:
            use_reference = birth["GEOID"] in ("","0")
            result.update(status="municipal_basis" if before else "national_legal_basis",
                          chart_lon=ref_lon if use_reference else lon, chart_lat=ref_lat if use_reference else lat,
                          chart_coordinate_source="IANA_city_reference" if use_reference else "OGD_checked_against_IANA_city")
        else:
            result["status"]="brussels_input_review"
    elif birth["CY"] == "FR" and day < date(1839,1,1) and (city != "paris" or day < date(1817,1,1)):
        for name in ("chart_lon","chart_lat","chart_coordinate_source","nominal_utc","offset_seconds",
                     "local_mean_utc","paris_mean_utc","paris_error_vs_archived_s","local_error_vs_archived_s",
                     "error_vs_archived_s","clock_spread_s"):
            result.pop(name,None)
        result.update(clock_supported=False, status="early_apparent_vs_mean_time_review",
                      time_standard="unresolved", source_id="paris-observatory")
    return result


def occupied_clock(result, local, seconds, standard, refs):
    geo = result["independent_commune"]
    ut = local - timedelta(seconds=seconds)
    error = (ut-datetime.fromisoformat(result["utc_archived_minute"])).total_seconds()
    result.update(time_standard=standard, source_id=refs, nominal_utc=ut.isoformat(),
                  offset_seconds=seconds, error_vs_archived_s=error)
    if geo and abs(error)<=60 and (not result["source_tzo"] or result["source_tzo_consistent"]):
        use_official = result["source_geoid"] in ("","0") or geo["distance_km"] > 10
        result.update(clock_supported=True, status="historical_jurisdiction_basis",
                      chart_lon=geo["lon"] if use_official else result["source_lon"],
                      chart_lat=geo["lat"] if use_official else result["source_lat"],
                      chart_coordinate_source="official_commune_centre" if use_official else "OGD_checked_against_commune")
    return result


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--cohort", required=True)
    cli.add_argument("--input", required=True, type=Path)
    cli.add_argument("--output", required=True, type=Path)
    args = cli.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(base.PROJECT) or output.exists():
        cli.error("Choose a fresh directory outside the public repository")
    plan = json.loads(PROTOCOL.read_bytes())
    if args.cohort not in plan["cohorts"]:
        cli.error("Unknown cohort")
    expected = plan["cohorts"][args.cohort]
    records = list(map(json.loads,args.input.read_bytes().splitlines()))
    if expected["material_sha256"] != material_digest(records):
        raise ValueError("Input cohort or required fields changed")
    geo_plan = json.loads(base.PROTOCOL.read_bytes())
    packed = (base.PROJECT / geo_plan["commune_file"]).read_bytes()
    if sha256(packed).hexdigest() != geo_plan["commune_gzip_sha256"]:
        raise ValueError("Geographic snapshot changed")
    index = base.city_index(gzip.decompress(packed))
    # INSEE records the merger of Colombier-Châtelot into this commune.
    index["25","colombierchatelot"] = index["INSEE","25524"]
    zone = base.paris_zone(geo_plan)
    rows = [profile(r,index,zone) for r in records]
    data = "".join(json.dumps(row,ensure_ascii=False)+"\n" for row in rows).encode("utf8")
    digest = sha256(data).hexdigest()
    if digest != expected["rows_sha256"]:
        raise ValueError("Clock profiles differ from frozen results")
    selected = [r for r in rows if r["clock_supported"]]
    summary = dict(cohort=args.cohort, count=len(rows), qualified=len(selected), rows_sha256=digest,
                   source_file_sha256=sha256(args.input.read_bytes()).hexdigest(),
                   status=Counter(r["status"] for r in rows),
                   record_minute_class=Counter(r["record_minute_class"] for r in selected),
                   source_grade=Counter(str(r["source_grade"]) for r in selected),
                   checked_at_utc=datetime.now(timezone.utc).isoformat())
    output.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage=Path(tmp)/"profiles"
        stage.mkdir()
        (stage/(args.cohort+".private.jsonl")).write_bytes(data)
        (stage/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf8")
        stage.rename(output)
    print(json.dumps(summary,ensure_ascii=False))


if __name__ == "__main__":
    main()
