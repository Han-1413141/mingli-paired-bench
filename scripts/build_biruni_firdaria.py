"""Generate al-Biruni's natal firdar periods on the same seven-planet data as the paired cases."""

import argparse
import json
from pathlib import Path

from build_paulus_lots import (
    BODIES,
    TRACK as PARENT_TRACK,
    hashed,
    lines,
    load,
    output_json,
)

TRACK = "biruni_firdaria"
SPHERES = ("土星", "木星", "火星", "太阳", "金星", "水星", "月亮")
DURATIONS = {
    "太阳": 10,
    "金星": 8,
    "水星": 13,
    "月亮": 9,
    "土星": 11,
    "木星": 12,
    "火星": 7,
    "升交点": 3,
    "降交点": 2,
}


def cyclic_order(first):
    start = SPHERES.index(first)
    return SPHERES[start:] + SPHERES[:start]


def periods(day):
    age = 0
    rows = []
    for main in cyclic_order("太阳" if day else "月亮") + ("升交点", "降交点"):
        end = age + DURATIONS[main]
        entry = {"起岁（含）": age, "止岁（不含）": end, "主星或交点": main}
        if main in SPHERES:
            entry["七等分次序"] = list(cyclic_order(main))
        rows.append(entry)
        age = end
    return rows


def view(base):
    source = base["chart"]
    if set(source["七曜"]) != set(BODIES) or source["昼夜"] not in ("昼生", "夜生"):
        raise ValueError("Missing shared seven-planet frame")
    # Common longitudes are retained. Domicile and whole-sign place fields from the source projection are omitted.
    basic = {
        name: {k: source["七曜"][name][k] for k in ("黄经度", "星座", "座内度")}
        for name in BODIES
    }
    return {
        **base,
        "chart": {
            "传统": "比鲁尼《占星术原理入门》所载波斯法达主限",
            "黄道": "热带黄道",
            "昼夜": source["昼夜"],
            "上升点": source["上升点"],
            "七曜": basic,
            "主限与子限": periods(source["昼夜"] == "昼生"),
            "子限读法": "每一行七等分。第一段由主星独管，其后六段由主星与依序所列星合管。交点单独管限。",
        },
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("parent", "lock", "out"):
        p.add_argument("--" + name, type=Path, required=True)
    args = p.parse_args()
    if args.out.exists():
        raise ValueError("Choose a fresh private output directory")
    lock = load(args.lock)
    s = load(args.parent / "summary.json")
    if hashed(args.parent / "summary.json") != lock["parent_summary_sha256"]:
        raise ValueError(
            "Parent frame does not match the registered Hong Kong and archive inputs"
        )
    for day, expected in (
        (True, [0, 10, 18, 31, 40, 51, 63, 70, 73]),
        (False, [0, 9, 20, 32, 39, 49, 57, 70, 73]),
    ):
        rows = periods(day)
        if [r["起岁（含）"] for r in rows] != expected or rows[-1][
            "止岁（不含）"
        ] != 75:
            raise ValueError(
                "Natal chronological tables differ from the registered durations"
            )
    members = {}
    for cid, digest in s["hong_kong_packets_sha256"].items():
        src = (
            args.parent / "hong-kong/forms" / PARENT_TRACK / "packets" / (cid + ".json")
        )
        if hashed(src) != digest:
            raise ValueError("Hong Kong source packet changed")
        dest = args.out / "hong-kong/forms" / TRACK / "packets" / (cid + ".json")
        output_json(dest, view(load(src)))
        members[cid] = hashed(dest)
    arc = args.parent / "archive/participant" / PARENT_TRACK / "questions.jsonl"
    if hashed(arc) != s["archive_questions_sha256"]:
        raise ValueError("Archive source packet changed")
    rows = [view(r) for r in lines(arc)]
    target = args.out / "archive/participant" / TRACK / "questions.jsonl"
    target.parent.mkdir(parents=True)
    target.write_bytes(
        "".join(
            json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n"
            for r in rows
        ).encode()
    )
    first = load(args.parent / "first-case-handoff.json")
    cid = first["case_id"]
    first.update(
        track=TRACK,
        packet_path=f"hong-kong/forms/{TRACK}/packets/{cid}.json",
        packet_sha256=members[cid],
    )
    output_json(args.out / "first-case-handoff.json", first)
    summary = {
        "track": TRACK,
        "hong_kong_cases": len(members),
        "archive_items": len(rows),
        "hong_kong_packets_sha256": members,
        "archive_questions_sha256": hashed(target),
        "unique_period_sequences": 2,
        "birth_clock_sect_changes_with_15min_shift": {
            k: s[k]["sect_changes_at_15min"] for k in ("hong_kong", "archive")
        },
    }
    output_json(args.out / "summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
