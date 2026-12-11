"""Compile three traditional calendar charts for the frozen Hong Kong comparison."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date, datetime, time, timedelta, timezone
from importlib.metadata import version
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import astronomy

from .views import canonical_hash, write_json


PROJECT = Path(__file__).resolve().parents[2]
PROTOCOL = PROJECT / "data/protocols/southeast-calendars.json"
TRACKS = ("weton", "pawukon", "mahabote")
WETON_DAYS = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
WETON_POINTS = (4, 3, 7, 8, 6, 9, 5)
PASARAN = ("Legi", "Pahing", "Pon", "Wage", "Kliwon")
PASARAN_POINTS = (5, 9, 7, 4, 8)
SAPTA = ("Soma", "Anggara", "Budha", "Wrihaspati", "Sukra", "Saniscara", "Redite")
PANCA = ("Umanis", "Paing", "Pon", "Wage", "Kliwon")
WUKU = (
    "Sinta Landep Ukir Kulantir Tolu Gumbreg Wariga Warigadean Julungwangi Sungsang "
    "Dungulan Kuningan Langkir Medangsia Pujut Pahang Krulut Merakih Tambir Medangkungan "
    "Matal Uye Menail Prangbakat Bala Ugu Wayang Kulawu Dukut Watugunung"
).split()
NUMBER_TO_PLANET = ("Saturn", "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus")


def weton(day):
    weekday = day.weekday()
    market = (day - date(1633, 7, 8)).days % 5   # Keraton Yogyakarta: Jumat Legi.
    return {"weekday": WETON_DAYS[weekday], "pasaran": PASARAN[market],
            "neptu": WETON_POINTS[weekday] + PASARAN_POINTS[market]}


def pawukon(day):
    # Denpasar records 2024-09-25 as Wednesday in the eleventh wuku, Dungulan.
    offset = (day - date(2024, 9, 25)).days
    in_cycle = (10 * 7 + 3 + offset) % 210  # Week starts on Sunday; Wednesday is day 3.
    return {"saptawara": SAPTA[day.weekday()], "pancawara": PANCA[(4 + offset) % 5],
            "wuku": WUKU[in_cycle // 7]}


def mahabote(local):
    day = local.date()
    after_new_year = (day.month, day.day) >= (4, 16)
    burmese_year = day.year - (638 if after_new_year else 639)
    weekday_code = (day.weekday() + 2) % 7  # Saturday=0, Sunday=1, ... Friday=6.
    numbers = [(burmese_year + 3 * index) % 7 for index in range(7)]
    planets = list(NUMBER_TO_PLANET)
    if weekday_code == 4 and local.time() > time(12):
        planets[4] = "Rahu"
    return {"houses_1_to_7": [planets[n] for n in numbers],
            "birth_planet": planets[weekday_code], "birth_house": numbers.index(weekday_code) + 1}


def solar_events(local, latitudes, longitudes):
    """Sunrise and sunset at the four geographic corners under the archived UTC offset."""
    midnight_utc = datetime.combine(local.date(), time(), local.tzinfo).astimezone(timezone.utc)
    start = astronomy.Time.Make(midnight_utc.year, midnight_utc.month, midnight_utc.day,
                                midnight_utc.hour, midnight_utc.minute, 0)
    result = {"rise": [], "set": []}
    for latitude, longitude in product(latitudes, longitudes):
        observer = astronomy.Observer(latitude, longitude, 0)
        for name, direction in (("rise", astronomy.Direction.Rise), ("set", astronomy.Direction.Set)):
            event = astronomy.SearchRiseSet(astronomy.Body.Sun, observer, direction, start, 1)
            if event is None:
                raise ValueError("No solar event in this local day")
            instant = event.Utc().replace(tzinfo=timezone.utc).astimezone(local.tzinfo)
            if instant.date() != local.date():
                raise ValueError("Sunrise or sunset outside requested local date")
            result[name].append(instant)
    return result


def charts_for_birth(local, seconds, region):
    events = solar_events(local, region["latitude"], region["longitude"])
    delta = timedelta(seconds=seconds)
    candidates = {track: set() for track in TRACKS}
    for when in (local - delta, local + delta):
        if when.date() != local.date():
            raise ValueError("Time uncertainty straddles civil midnight")
        for sunset in events["set"]:
            day = when.date() + timedelta(days=int(when >= sunset))
            candidates["weton"].add(day)
        for sunrise in events["rise"]:
            day = when.date() - timedelta(days=int(when < sunrise))
            candidates["pawukon"].add(day)
        candidates["mahabote"].add(json.dumps(mahabote(when), sort_keys=True))
    if any(len(values) != 1 for values in candidates.values()):
        raise ValueError("The supplied time and location do not determine all three charts")
    weton_day = candidates["weton"].pop()
    pawukon_day = candidates["pawukon"].pop()
    charts = {"weton": weton(weton_day), "pawukon": pawukon(pawukon_day),
              "mahabote": mahabote(local)}
    audit = {"weton_day_offset": (weton_day - local.date()).days,
             "pawukon_day_offset": (pawukon_day - local.date()).days,
             "mahabote_day_offset": 0,
             "solar_margin_minutes": {
                 event: round(min(abs((t - local).total_seconds()) for t in times) / 60, 2)
                 for event, times in events.items()
             }}
    return charts, audit


def checked_json(path, digest):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen input changed: {Path(path).name}")
    return json.loads(raw)


def validate(protocol):
    converters = {"weton": weton, "pawukon": pawukon, "mahabote": mahabote}
    for row in protocol["checks"]:
        as_time = row["track"] == "mahabote"
        moment = datetime.fromisoformat(row["effective_day_or_local_time"]) if as_time else date.fromisoformat(row["effective_day_or_local_time"])
        got = converters[row["track"]](moment)
        if any(got[k] != v for k, v in row["expected"].items()):
            raise ValueError(f"Calendar reference disagrees: {row['source_id']} / {row['effective_day_or_local_time']}")


def build(root, out, protocol):
    root, out = root.resolve(), out.resolve()
    if out.is_relative_to(PROJECT) or out.exists():
        raise ValueError("Choose a fresh destination outside the public repository")
    if version("astronomy-engine") != protocol["astronomy_engine"]:
        raise ValueError("Install the registered astronomy-engine version")
    parent = checked_json(PROJECT / "data/protocols/natal-migration.json", protocol["parent_protocol_sha256"])
    handoff = json.loads((root / "handoff.json").read_bytes())
    births = json.loads((root / "private/source-audit.json").read_bytes())
    if handoff["case_ids"] != protocol["case_order"]:
        raise ValueError("The six registered cases or their order changed")
    # Freeze the actual material used here. Other chart engines in the parent
    # export can change without changing a calendar input or contest question.
    material = []
    for cid in handoff["case_ids"]:
        source = births[cid]
        packet_path = root / "forms/no_chart/packets" / f"{cid}.json"
        birth = {name: source["birth"][name] for name in
                 ("year", "month", "day", "hour", "minute", "place", "approximate", "utc_offset", "dst")}
        material.append([cid, hashlib.sha256(packet_path.read_bytes()).hexdigest(),
                         birth, source["utc"], source["source"], source["source_blob"]])
    if canonical_hash(material) != protocol["effective_material_sha256"]:
        raise ValueError("Frozen no-chart questions, birth time/place, or source identification changed")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        staged = Path(tmp) / "export"
        for track in TRACKS:
            (staged / "forms" / track / "packets").mkdir(parents=True)
        hashes = {track: {} for track in TRACKS}
        audit = {}
        question_count = 0
        for cid in handoff["case_ids"]:
            entry = handoff["cases"][cid]
            packet = checked_json(root / "forms/no_chart/packets" / f"{cid}.json",
                                  entry["packet_file_sha256"]["no_chart"])
            if packet.pop("chart") is not None or canonical_hash(packet) != entry["shared_sha256"]:
                raise ValueError("No-chart common fields changed")
            ids = [q["item_id"] for q in packet["questions"]]
            if cid != packet["case_id"] or ids != entry["item_ids"]:
                raise ValueError("Case ID or question order changed")
            observed = births[cid]
            birth = observed["birth"]
            expected_offset = timezone(timedelta(hours=parent["candidates"][cid]["offset_hours"]))
            local = datetime.fromisoformat(observed["utc"]).astimezone(expected_offset)
            printed = datetime(*(birth[k] for k in ("year", "month", "day", "hour", "minute")))
            if birth["place"] != "香港" or birth["approximate"] or local.replace(tzinfo=None) != printed:
                raise ValueError("Hong Kong place or printed local time does not match the archive")
            charts, audit[cid] = charts_for_birth(local, parent["candidates"][cid]["uncertainty_seconds"],
                                                  protocol["hong_kong_extent"])
            for track, chart in charts.items():
                dest = staged / "forms" / track / "packets" / f"{cid}.json"
                write_json(dest, {**packet, "chart": {"schema": f"{track}/1", **chart}})
                hashes[track][cid] = hashlib.sha256(dest.read_bytes()).hexdigest()
            question_count += len(ids)
        if len(audit) != 6 or question_count != 30:
            raise ValueError("Expected six cases and thirty shared questions")
        write_json(staged / "handoff.json", {"parent_handoff_sha256": protocol["handoff_sha256"],
                   "case_count": len(audit), "questions_per_track": question_count, "packet_sha256": hashes})
        write_json(staged / "boundary-audit.json", audit)
        staged.rename(out)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("validate")
    prep = sub.add_parser("prepare-hkg")
    prep.add_argument("--root", required=True, type=Path)
    prep.add_argument("--out", required=True, type=Path)
    args = cli.parse_args()
    protocol = json.loads(PROTOCOL.read_bytes())
    validate(protocol)
    if args.command == "prepare-hkg":
        build(args.root, args.out, protocol)
        print("Created three isolated forms of six cases and thirty questions each.")
    else:
        print(f"{len(protocol['checks'])} published calendar checks passed.")


if __name__ == "__main__":
    main()

