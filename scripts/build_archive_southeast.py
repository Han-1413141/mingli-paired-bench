"""Attach Weton, Pawukon and Mahabote charts to the frozen v1.1 archive questions."""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import gzip
from hashlib import sha256
from importlib.metadata import version
import json
from math import cos, radians
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo, reset_tzpath

from mingli_paired import southeast_calendars as calendars
from mingli_paired.views import canonical_hash, read_json, read_rows, unique_index, write_json

PROJECT = Path(__file__).resolve().parents[1]
PROTOCOL = PROJECT / "data/protocols/archive-southeast-v1.1.json"
FORM = "participant/no_chart/questions.jsonl"
EVIDENCE = "judge/evidence.jsonl"
TRACKS = calendars.TRACKS
WINDOWS = (0, 15, 30)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def coordinates(geometry):
    shape = geometry["type"]
    if shape == "Polygon":
        return geometry["coordinates"][0]
    if shape == "MultiPolygon":
        return [xy for polygon in geometry["coordinates"] for xy in polygon[0]]
    raise ValueError("Expected a municipal Polygon or MultiPolygon")


def download_geometry(entry):
    headers = {"User-Agent": "MingLi-Paired-Bench/0.1 (research provenance check)"}
    url = entry["url"]
    if not entry.get("range_bytes"):
        with urlopen(Request(url, headers=headers), timeout=45) as response:
            return response.read()

    width, size = entry["range_bytes"], entry["file_bytes"]
    def part(start):
        end = min(start + width, size) - 1
        request = Request(url, headers={**headers, "Range": f"bytes={start}-{end}"})
        for attempt in range(3):
            try:
                with urlopen(request, timeout=30) as response:
                    expected = f"bytes {start}-{end}/{size}"
                    if response.status != 206 or response.headers.get("Content-Range") != expected:
                        raise ValueError("The geography service did not return the requested range")
                    block = response.read()
                if len(block) != end-start+1:
                    raise ValueError("Incomplete geography response")
                return block
            except OSError:
                if attempt == 2:
                    raise
    with ThreadPoolExecutor(4) as workers:
        return b"".join(workers.map(part, range(0, size, width)))


def geographic_inputs(cache, protocol, wanted):
    paths = {}
    cache.mkdir(parents=True, exist_ok=True)
    for country, entry in protocol["geometry"].items():
        path = cache / entry["filename"]
        if not path.exists():
            content = download_geometry(entry)
            if sha256(content).hexdigest() != entry["sha256"]:
                raise ValueError(f"Live geography changed: {country}")
            path.write_bytes(content)
        if digest(path) != entry["sha256"]:
            raise ValueError(f"Frozen geography changed: {country}")
        paths[country] = path
    with gzip.open(paths["FR"], "rt", encoding="utf-8") as stream:
        municipalities = json.load(stream)["features"]
    shapes = {}
    for feature in municipalities:
        code = feature["properties"]["code"]
        if ("FR", code) in wanted:
            shapes[("FR", code)] = coordinates(feature["geometry"])
    brussels = read_json(paths["BE"])["results"]
    if len(brussels) != 1 or str(brussels[0]["national_code"]) != "21004":
        raise ValueError("Expected Brussels municipality 21004")
    shapes[("BE", "21004")] = coordinates(brussels[0]["geo_shape"]["geometry"])
    return shapes


def municipality(clock):
    if clock["country"] == "BE" and clock["independent_commune"].get("id") == "Europe/Brussels":
        return "BE", "21004"
    return clock["country"], clock["independent_commune"]["insee"]


def local_instant(row):
    clock, record = row["clock_validation"], row["record"]
    if not clock["clock_supported"] or clock["ogid"] != record["ogid"]:
        raise ValueError("An item lacks its own validated historical clock")
    local = datetime.fromisoformat(clock["local_clock"])
    utc = datetime.fromisoformat(clock["nominal_utc"])
    offset = timedelta(seconds=clock["offset_seconds"])
    if local != datetime.fromisoformat(record["birth_source"]["DATE"]) or local - utc != offset:
        raise ValueError("The local clock and validated UTC disagree")
    return local.replace(tzinfo=timezone(offset))


def location_box(clock, shape):
    reference = clock["independent_commune"]
    lon, lat = clock["chart_lon"], clock["chart_lat"]
    points = [*shape, (lon, lat), (reference["lon"], reference["lat"])]
    longitudes, latitudes = zip(*[(p[0], p[1]) for p in points])
    # The French national polygons are simplified to 100 m; expand both axes.
    dy = 0.1 / 110
    dx = dy / cos(radians(max(abs(min(latitudes)), abs(max(latitudes)))))
    return (min(latitudes) - dy, max(latitudes) + dy), (min(longitudes) - dx, max(longitudes) + dx)


def interval_offset_stable(local, clock, minutes):
    # For national clocks check any change inside the birth-time sensitivity interval.
    # Earlier municipal clocks follow the individual's documented fixed offset.
    if minutes == 0 or local.year < 1892 or clock["status"] == "municipal_basis":
        return True
    if clock["country"] == "BE":
        name = "Europe/Brussels"
    elif clock["status"] == "historical_jurisdiction_basis" and clock["time_standard"] == "CET":
        name = "Europe/Berlin"
    else:
        name = "Europe/Paris"
    zone = ZoneInfo(name)
    instant = local.astimezone(timezone.utc)
    offsets = {(instant + timedelta(minutes=delta)).astimezone(zone).utcoffset() for delta in (-minutes, 0, minutes)}
    return len(offsets) == 1


def assess(row, shape, tracks=TRACKS):
    local = local_instant(row)
    clock = row["clock_validation"]
    lat, lon = clock["chart_lat"], clock["chart_lon"]
    center = ((lat,), (lon,))
    box = location_box(clock, shape) if shape is not None else None

    @lru_cache(maxsize=None)
    def events(day, region):
        noon = datetime.combine(day, datetime.min.time(), tzinfo=local.tzinfo).replace(hour=12)
        return calendars.solar_events(noon, *region)

    def effective_days(moment, region, track):
        if track == "mahabote":
            return {canonical_hash(calendars.mahabote(moment))}
        # Across civil midnight the sunset/sunrise date can stay the same.
        day = moment.date()
        sun = events(day, region)
        if track == "weton":
            return {day + timedelta(days=int(moment >= sunset)) for sunset in sun["set"]}
        return {day - timedelta(days=int(moment < sunrise)) for sunrise in sun["rise"]}

    nominal = {}
    solar_offsets = {}
    for track in tracks:
        if track == "mahabote":
            nominal[track] = calendars.mahabote(local)
        else:
            native_day = next(iter(effective_days(local, center, track)))
            converter = calendars.weton if track == "weton" else calendars.pawukon
            nominal[track] = converter(native_day)
            solar_offsets[track] = (native_day-local.date()).days
    stable = {n: {} for n in WINDOWS}
    for minutes in WINDOWS:
        moments = [local + timedelta(minutes=delta) for delta in (-minutes, 0, minutes)]
        for track in tracks:
            if (box is None and track != "mahabote") or not interval_offset_stable(local, clock, minutes):
                stable[minutes][track] = False
                continue
            observed = set().union(*(effective_days(t, box, track) for t in moments))
            stable[minutes][track] = len(observed) == 1
    middle = events(local.date(), center) if solar_offsets else {}
    audit = {
        "record_minute_class": clock["record_minute_class"],
        "offset_seconds": clock["offset_seconds"], "has_municipal_outline": box is not None,
        "solar_boundary_distance_minutes": {
            k: round(abs((middle[k][0] - local).total_seconds()) / 60, 3) for k in middle},
        "nominal_solar_day_offsets": solar_offsets,
        "stable": stable,
    }
    return nominal, audit


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archive", required=True, type=Path)
    cli.add_argument("--geometry-cache", type=Path, help="Required for Weton and Pawukon.")
    cli.add_argument("--track", choices=("all", *TRACKS), default="all")
    cli.add_argument("--out", required=True, type=Path)
    args = cli.parse_args()
    archive, out = args.archive.resolve(), args.out.resolve()
    tracks = TRACKS if args.track == "all" else (args.track,)
    cache = args.geometry_cache.resolve() if args.geometry_cache else None
    if not cache and any(t != "mahabote" for t in tracks):
        cli.error("--geometry-cache is required when a solar calendar is selected.")
    if out.exists() or out.is_relative_to(PROJECT) or (cache and cache.is_relative_to(PROJECT)):
        cli.error("Use an external geometry cache and a new external output directory.")
    protocol = read_json(PROTOCOL)
    base = read_json(calendars.PROTOCOL)
    if digest(calendars.PROTOCOL) != protocol["base_protocol_sha256"] or version("astronomy-engine") != base["astronomy_engine"]:
        raise ValueError("Calendar rules or astronomy-engine version changed")
    if version("tzdata") != protocol["tzdata_version"]:
        raise ValueError("Install the registered tzdata version")
    reset_tzpath(())  # Force the versioned Python tzdata on Unix and Windows alike.
    ZoneInfo.clear_cache()
    calendars.validate(base)
    for filename, expected in protocol["parent_files"].items():
        if digest(archive / filename) != expected:
            raise ValueError("Archive input differs from the frozen v1.1 file: " + filename)
    summary = read_json(archive / "summary.json")
    form = read_rows(archive / FORM)
    evidence = unique_index(read_rows(archive / EVIDENCE), "item_id")
    if len(form) != 305 or list(unique_index(form, "item_id")) != list(evidence):
        raise ValueError("Unexpected parent item IDs or order")
    needs_location = any(t != "mahabote" for t in tracks)
    wanted = {municipality(r["clock_validation"]) for r in evidence.values()} if needs_location else set()
    shapes = geographic_inputs(cache, protocol, wanted) if needs_location else {}
    outputs = {t: [] for t in tracks}
    detail = {}
    for original in form:
        item = original["item_id"]
        if "chart" in original:
            raise ValueError("Expected a parent no-chart question")
        row = evidence[item]
        charts, audit = assess(row, shapes.get(municipality(row["clock_validation"])), tracks)
        detail[item] = audit
        for track in tracks:
            outputs[track].append({**original, "chart":{"schema": track+"/1", **charts[track]}})
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        staged = Path(tmp) / "build"
        paired = {n:[item for item, r in detail.items() if all(r["stable"][n].values())] for n in WINDOWS}
        paired_set = set(paired[30])
        counts = {}
        file_hashes = {}
        for track in tracks:
            all_rows = outputs[track]
            forms = [
                ("participant", all_rows),
                ("stable/participant", [r for r in all_rows if detail[r["item_id"]]["stable"][30][track]]),
            ]
            if len(tracks) > 1:
                forms.append(("paired/participant", [r for r in all_rows if r["item_id"] in paired_set]))
            for family, rows in forms:
                relative = f"{family}/{track}/questions.jsonl"
                write_rows(staged / relative, rows)
                file_hashes[relative] = digest(staged / relative)
            counts[track] = {n:sum(r["stable"][n][track] for r in detail.values()) for n in WINDOWS}
        write_rows(staged / "private/boundaries.jsonl", ({"item_id":item, **r} for item,r in detail.items()))
        write_json(staged / "private/paired-ids.json", paired)
        totals = {"schema":"archive-southeast/1.1", "base_questions":len(form),
                  "nominal_per_track": len(form), "stable_per_track": counts,
                  "intersection":{n:len(ids) for n,ids in paired.items()},
                  "minute_classes":dict(Counter(r["record_minute_class"] for r in detail.values())),
                  "missing_municipal_outline":sum(not r["has_municipal_outline"] for r in detail.values()),
                  "source_key_sha256":summary["files_sha256"]["judge/key.jsonl"], "parent_files":protocol["parent_files"],
                  "file_sha256":file_hashes}
        if len(tracks) == 1:
            totals["single_track"] = tracks[0]
            if not needs_location:
                totals["missing_municipal_outline"] = None
        write_json(staged / "summary.json",totals)
        staged.rename(out)
    print(json.dumps({"nominal": len(form), "stable": counts, "intersection":totals["intersection"],
                      "missing_outline":totals["missing_municipal_outline"]}))


if __name__ == "__main__":
    main()

