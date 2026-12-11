"""Compile Paulus Alexandrinus' seven lots onto frozen Hong Kong and archive questions."""

import argparse
from collections import Counter
from datetime import datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path

import astronomy
from mingli_paired.natal_migration import (
    HK_LAT,
    HK_LON,
    PLANETS,
    RULERS,
    geometry,
    positions,
    zodiac,
)


TRACK = "paulus_seven_lots"
BODIES = tuple(PLANETS)[:7]
RECIPES = (
    ("福点 Fortuna", "太阳", "月亮"),
    ("精神点 Daimon", "月亮", "太阳"),
    ("爱欲点 Eros", "精神点 Daimon", "金星"),
    ("必然点 Ananke", "水星", "福点 Fortuna"),
    ("勇气点 Tolma", "火星", "福点 Fortuna"),
    ("胜利点 Nike", "精神点 Daimon", "木星"),
    ("报应点 Nemesis", "土星", "福点 Fortuna"),
)


def lot_angles(asc, longitudes, day):
    all_angles = dict(longitudes)
    output = {}
    for name, start, end in RECIPES:
        arc = all_angles[end] - all_angles[start]
        output[name] = (asc + (arc if day else -arc)) % 360
        all_angles[name] = output[name]
    return output


def located(angle, asc):
    sign = int(angle // 30)
    return {
        **zodiac(angle),
        "整宫宫位": (sign - int(asc // 30)) % 12 + 1,
        "守护星": RULERS[sign],
    }


def build_chart(utc, lat, lon):
    t, asc, _, _ = geometry(utc, lat, lon)
    observer = astronomy.Observer(lat, lon, 0)
    sun = astronomy.Equator(astronomy.Body.Sun, t, observer, True, True)
    altitude = astronomy.Horizon(
        t, observer, sun.ra, sun.dec, astronomy.Refraction.Airless
    ).altitude
    day = altitude >= 0
    # Use the same modern tropical ephemeris as the western reference, and retain seven luminaries/planets only.
    longitudes = {k: v for k, v in positions(t).items() if k in BODIES}
    lots = lot_angles(asc, longitudes, day)
    chart = {
        "传统": "亚历山大里亚的保罗《占星导论》第23章七点法",
        "黄道": "热带黄道",
        "宫制": "整宫制",
        "昼夜": "昼生" if day else "夜生",
        "上升点": zodiac(asc),
        "七曜": {k: located(v, asc) for k, v in longitudes.items()},
        "七点": {k: located(v, asc) for k, v in lots.items()},
    }
    return chart


def calculate(raw_utc, lat, lon):
    utc = datetime.fromisoformat(raw_utc)
    center = build_chart(utc, lat, lon)
    sides = [build_chart(utc + timedelta(minutes=n), lat, lon) for n in (-15, 15)]
    audit = {
        "sect": center["昼夜"],
        "sect_changes_at_15min": any(s["昼夜"] != center["昼夜"] for s in sides),
        "lot_sign_changes_at_15min": any(
            s["七点"][k]["星座"] != v["星座"]
            for k, v in center["七点"].items()
            for s in sides
        ),
    }
    return center, audit


def ancient_checks():
    # Restored ancient input longitudes; tests the historically documented procedure, not ephemeris accuracy.
    asc = 150 + 10 + 57 / 60
    planets = {
        "太阳": 235,
        "月亮": 116 + 22 / 60,
        "水星": 253 + 53 / 60,
        "金星": 209 + 18 / 60,
        "火星": 232 + 32 / 60,
        "木星": 153 + 40 / 60,
        "土星": 3 + 43 / 60,
    }
    reference = [
        (279, 35),
        (42, 19),
        (353, 58),
        (135, 15),
        (113, 54),
        (49, 36),
        (245, 5),
    ]
    result = lot_angles(asc, planets, False)
    if [round(result[k] * 60) for k, _, _ in RECIPES] != [
        d * 60 + m for d, m in reference
    ]:
        raise ValueError("Papyrus comparison failed")
    # Chapter 23 of Paulus also provides a daytime worked example of Fortune.
    if (
        lot_angles(131, dict.fromkeys(BODIES, 0) | {"太阳": 358, "月亮": 328}, True)[
            RECIPES[0][0]
        ]
        != 101
    ):
        raise ValueError("Daytime example of Paulus failed")


def hashed(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def lines(path):
    return [
        json.loads(v) for v in path.read_text("utf-8-sig").splitlines() if v.strip()
    ]


def output_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())


def stats(audit):
    return {
        "people": len(audit),
        "sect": dict(Counter(r["sect"] for r in audit)),
        "sect_changes_at_15min": sum(r["sect_changes_at_15min"] for r in audit),
        "lot_sign_changes_at_15min": sum(r["lot_sign_changes_at_15min"] for r in audit),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("hong-kong", "archive", "lock", "out"):
        p.add_argument("--" + name, type=Path, required=True)
    args = p.parse_args()
    if args.out.exists():
        raise ValueError("Use a fresh private output directory")
    ancient_checks()
    lock = load(args.lock)
    hk = args.hong_kong
    dates = load(hk / "private/source-audit.json")
    handoff = load(hk / "handoff.json")
    hka = []
    packets = {}
    first = None
    for case in handoff["case_ids"]:
        path = hk / "forms/no_chart/packets" / (case + ".json")
        packet = load(path)
        utc = dates[case]["utc"]
        expected = lock["hong_kong_source"][case]
        if (
            packet["case_id"] != case
            or packet["chart"] is not None
            or hashed(path) != expected["no_chart_sha256"]
            or sha256(utc.encode()).hexdigest() != expected["utc_sha256"]
        ):
            raise ValueError("Hong Kong source differs from the registration")
        chart, marker = calculate(utc, HK_LAT, HK_LON)
        destination = (
            args.out / "hong-kong/forms" / TRACK / "packets" / (case + ".json")
        )
        output_json(destination, {**packet, "chart": chart})
        packets[case] = hashed(destination)
        hka.append({"case_id": case, **marker})
        if first is None:
            first = {
                "case_id": case,
                "packet_path": destination.relative_to(args.out).as_posix(),
                "packet_sha256": packets[case],
                "item_ids": [r["item_id"] for r in packet["questions"]],
            }
    if set(packets) != set(lock["hong_kong_source"]):
        raise ValueError("Incomplete Hong Kong selection")
    arc = args.archive
    no_chart = arc / "participant/no_chart/questions.jsonl"
    evidence = arc / "judge/evidence.jsonl"
    if (
        hashed(no_chart) != lock["archive_no_chart_sha256"]
        or hashed(evidence) != lock["archive_evidence_sha256"]
    ):
        raise ValueError("Archive input differs from the registered edition")
    ev = {r["item_id"]: r for r in lines(evidence)}
    archive_packets, audits = [], []
    for base in lines(no_chart):
        item = base["item_id"]
        clock = ev.pop(item)["clock_validation"]
        if "chart" in base or clock["clock_supported"] is not True:
            raise ValueError("Unverified archive input")
        chart, marker = calculate(
            clock["nominal_utc"], clock["chart_lat"], clock["chart_lon"]
        )
        archive_packets.append({**base, "chart": chart})
        audits.append({"item_id": item, **marker})
    if ev or len(archive_packets) != 305:
        raise ValueError("Archive membership mismatch")
    target = args.out / "archive/participant" / TRACK / "questions.jsonl"
    target.parent.mkdir(parents=True)
    target.write_bytes(
        "".join(
            json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n"
            for r in archive_packets
        ).encode()
    )
    output_json(
        args.out / "private/clock-sensitivity.json",
        {"hong_kong": hka, "archive": audits},
    )
    summary = {
        "schema": "paulus-seven-lots/1",
        "track": TRACK,
        "hong_kong": stats(hka),
        "archive": stats(audits),
        "hong_kong_packets_sha256": packets,
        "archive_questions_sha256": hashed(target),
        "ancient_calculation_checks": {
            "P.Berl.9825_night_lots": 7,
            "Paulus_ch23_day_fortune": 1,
        },
    }
    output_json(args.out / "summary.json", summary)
    output_json(
        args.out / "first-case-handoff.json",
        {
            "track": TRACK,
            **first,
            "manual_handoff_only": True,
            "shared_case_and_questions": "Hong Kong six-case natal migration, corresponding five competition items",
            "response": "Use existing Hong Kong scoring keys and submit option letters by item_id. Only the packet goes to the respondent.",
        },
    )
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
