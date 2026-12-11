"""Compile Korean Dang Saju using the twelve-star, forward-counting rule."""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import date, datetime, timedelta
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

from korean_lunar_calendar import KoreanLunarCalendar

from .charts import BRANCHES, case_id_ok
from .views import canonical_hash, read_json, read_rows, unique_index, write_json


STARS = "天贵 天厄 天权 天破 天奸 天文 天福 天驿 天孤 天刃 天艺 天寿".split()
STAGES = ("年星（初年）", "月星（中年）", "日星（晚年）", "时星（平生）")
TRACK = "dangsaju"
# Both the archived trial and the public rebuild contain these same no-chart packets.
# Each commitment covers ordered case ID, item IDs, shared fields hash and packet file hash.
NO_CHART_COHORT_SHA256 = "21a26c939aeeb523a9387c8ca9f471de1d21f61bf683da53e92ff3539de9930e"


def twelve_stars(year_branch, lunar_month, lunar_day, hour_branch):
    """Start at the year branch. Count both the start and the end in month and day."""
    for value, low, high in ((year_branch, 0, 11), (lunar_month, 1, 12),
                             (lunar_day, 1, 30), (hour_branch, 0, 11)):
        if type(value) is not int or not low <= value <= high:
            raise ValueError("Invalid branch index or lunar date")
    positions = [year_branch]
    for offset in (lunar_month - 1, lunar_day - 1, hour_branch):
        positions.append((positions[-1] + offset) % 12)
    return dict(zip(STAGES, (STARS[i] for i in positions)))


def chart_for_birth(birth):
    day = date(birth["year"], birth["month"], birth["day"])
    if birth["approximate"] is True:
        # The organizer already supplied a local double hour. Do not convert its midpoint.
        raw = birth["time_raw"]
        if not isinstance(raw, str) or len(raw) != 2 or raw[0] not in BRANCHES or raw[1] not in "时時":
            raise ValueError("An explicit named double hour is required for this case")
        hour_index = BRANCHES.index(raw[0])
    elif birth["approximate"] is False and type(birth["dst"]) is bool:
        clock = datetime(day.year, day.month, day.day, birth["hour"], birth["minute"])
        standard = clock - timedelta(hours=int(birth["dst"]))
        day = standard.date()
        hour_index = ((standard.hour + 1) // 2) % 12
    else:
        raise ValueError("Missing exact local time, DST status, or named double hour")
    lunar = KoreanLunarCalendar()
    if not lunar.setSolarDate(day.year, day.month, day.day):
        raise ValueError("Solar date is outside the pinned calendar")
    return twelve_stars((lunar.lunarYear - 4) % 12, lunar.lunarMonth, lunar.lunarDay, hour_index)


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def matched_baselines(matched_pack):
    """Read the committed no-chart packets independently of other chart engines."""
    manifest = read_json(matched_pack / "handoff.json")
    if manifest["schema"] != "natal-migration/1":
        raise ValueError("Unknown parent comparison schema")
    cohort = []
    packets = []
    for cid in manifest["case_ids"]:
        if not case_id_ok(cid):
            raise ValueError("Invalid parent case ID")
        baseline = matched_pack / "forms" / "no_chart" / "packets" / f"{cid}.json"
        src = manifest["cases"][cid]
        packet = read_json(baseline)
        packet_digest = file_hash(baseline)
        if packet_digest != src["packet_file_sha256"]["no_chart"]:
            raise ValueError("No-chart packet changed")
        if packet.pop("chart") is not None or packet["case_id"] != cid:
            raise ValueError("Unexpected chart or case in the no-chart packet")
        shared_digest = canonical_hash(packet)
        item_ids = [question["item_id"] for question in packet["questions"]]
        if shared_digest != src["shared_sha256"] or item_ids != src["item_ids"]:
            raise ValueError("No-chart shared fields or question order changed")
        cohort.append([cid, item_ids, shared_digest, packet_digest])
        packets.append((cid, packet, item_ids, shared_digest))
    if canonical_hash(cohort) != NO_CHART_COHORT_SHA256:
        raise ValueError("No-chart packet set differs from the frozen six-case comparison")
    return packets


def build(root, out, protocol_path, matched_pack=None):
    if out.exists():
        raise FileExistsError(out)
    protocol = read_json(protocol_path)
    if version("korean-lunar-calendar") != protocol["calendar_version"]:
        raise ValueError("Korean calendar version does not match the protocol")
    for filename, digest in protocol["input_sha256"].items():
        if file_hash(root / filename) != digest:
            raise ValueError(f"Input differs from the archived reconstruction: {filename}")
    cases = unique_index(read_rows(root / "cases.jsonl"), "case_id")
    items = unique_index(read_rows(root / "items.jsonl"), "item_id")
    grouped = defaultdict(list)
    membership = read_json(root / "subsets.json")["champion100"]
    for qid in membership:
        grouped[items[qid]["case_id"]].append(qid)
    if len(set(membership)) != 100 or len(grouped) != 20:
        raise ValueError("Frozen contest set must contain 100 questions on 20 people")
    with TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "pack"
        (stage / "champion100" / "charts").mkdir(parents=True)
        contest = {}
        for cid, ids in grouped.items():
            chart = chart_for_birth(cases[cid]["profile"]["birth"])
            path = stage / "champion100" / "charts" / f"{cid}.json"
            write_json(path, dict(schema="dangsaju-chart/1", case_id=cid, track=TRACK, chart=chart))
            contest[cid] = dict(item_ids=ids, chart_file_sha256=file_hash(path))
        matched = {}
        if matched_pack is not None:
            folder = stage / "forms" / TRACK / "packets"
            folder.mkdir(parents=True)
            for cid, packet, item_ids, shared_digest in matched_baselines(matched_pack):
                chart = chart_for_birth(cases[cid]["profile"]["birth"])
                dest = folder / f"{cid}.json"
                write_json(dest, dict(**packet, chart=chart))
                matched[cid] = dict(item_ids=item_ids, shared_sha256=shared_digest,
                                    chart_sha256=canonical_hash(chart), packet_file_sha256=file_hash(dest))
        result = dict(schema="dangsaju-supplement/1", track=TRACK, champion100=contest,
                      natal_migration=matched, protocol_sha256=file_hash(protocol_path))
        write_json(stage / "handoff.json", result)
        stage.rename(out)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--matched-pack", type=Path)
    parser.add_argument("--protocol", type=Path, default=Path("data/protocols/dangsaju.json"))
    args = parser.parse_args()
    result = build(args.root, args.output, args.protocol, args.matched_pack)
    print(f"Contest charts: {len(result['champion100'])}; matched packets: {len(result['natal_migration'])}")


if __name__ == "__main__":
    main()
