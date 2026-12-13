"""Compile natal Nine Star Ki and the 27-mansion Japanese birth-day table."""

from __future__ import annotations

import argparse
from bisect import bisect_right
from datetime import date, datetime, timedelta, timezone
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import astronomy
from .views import canonical_hash, read_json, write_json
from .dangsaju import file_hash, matched_baselines

KYUSEI = "kyusei_kigaku"
SUKUYO = "sukuyo_honmei"
TRACKS = (KYUSEI, SUKUYO)
STARS = "一白水星 二黑土星 三碧木星 四绿木星 五黄土星 六白金星 七赤金星 八白土星 九紫火星".split()
MANSIONS = "角亢氐房心尾箕斗女虚危室壁奎娄胃昴毕觜参井鬼柳星张翼轸"
FIRST_MANSION = "室奎胃毕参鬼张角氐心斗虚"
JST = timezone(timedelta(hours=9))


def nine_star(instant):
    if instant.utcoffset() is None:
        raise ValueError("An absolute birth instant is required")
    utc = instant.astimezone(timezone.utc)
    moment = astronomy.Time.Make(
        utc.year,
        utc.month,
        utc.day,
        utc.hour,
        utc.minute,
        utc.second + utc.microsecond / 1e6,
    )
    longitude = astronomy.SunPosition(moment).elon
    # Li Chun is 315 degrees. Twelve sectors start at consecutive Jie.
    month_index = int(((longitude - 315) % 360) // 30)
    year = utc.year
    if utc.month == 1 or (utc.month == 2 and month_index == 11):
        year -= 1
    annual = (1927 - year) % 9 + 1
    first_month = {1: 8, 2: 2, 0: 5}[annual % 3]
    monthly = (first_month - 1 - month_index) % 9 + 1
    return {"本命星": STARS[annual - 1], "月命星": STARS[monthly - 1]}


def mansion(month, day):
    if not (1 <= month <= 12 and 1 <= day <= 30):
        raise ValueError("Invalid Japanese lunar month or day")
    initial = MANSIONS.index(FIRST_MANSION[month - 1])
    return MANSIONS[(initial + day - 1) % 27] + "宿"


class JapaneseCalendar:
    def __init__(self, path, expected):
        if file_hash(path) != expected:
            raise ValueError("Unrecognized Japanese calendar release")
        self.months = [
            (date.fromisoformat(d), m, leap) for d, m, leap in read_json(path)
        ]
        self.starts = [entry[0] for entry in self.months]

    def convert(self, civil_day):
        index = bisect_right(self.starts, civil_day) - 1
        if not 0 <= index < len(self.starts) - 1:
            raise ValueError("Outside complete months of the historical calendar")
        start, month, leap = self.months[index]
        return month, (civil_day - start).days + 1, leap

    def chart(self, civil_day):
        month, day, _ = self.convert(civil_day)
        return {"本命宿": mansion(month, day)}


def readings(calendar, civil, utc):
    chart = {KYUSEI: nine_star(utc), SUKUYO: calendar.chart(civil.date())}
    japanese_day = utc.astimezone(JST).date()
    audit = {
        "leap_month": calendar.convert(civil.date())[2],
        "different_date_at_fixed_utc_plus_9": japanese_day != civil.date(),
        "different_mansion_at_fixed_utc_plus_9": calendar.chart(japanese_day)
        != chart[SUKUYO],
        "quarter_hour_changes_ki": nine_star(utc - timedelta(minutes=15))
        != nine_star(utc + timedelta(minutes=15)),
    }
    return chart, audit


def hong_kong(calendar, base, stage, protocol):
    cases = matched_baselines(base)
    sources = read_json(base / "private/source-audit.json")
    material = [[cid, sources[cid]["utc"], sources[cid]["birth"]] for cid, *_ in cases]
    if canonical_hash(material) != protocol["hk_birth_fields_sha256"]:
        raise ValueError(
            "Hong Kong birth record or instant differs from the registered six cases"
        )
    results, diagnostics = {track: {} for track in TRACKS}, {}
    for cid, shared, ids, shared_sha in cases:
        row = sources[cid]
        birth = row["birth"]
        civil = datetime(
            *(birth[field] for field in ("year", "month", "day", "hour", "minute"))
        )
        utc = datetime.fromisoformat(row["utc"])
        if datetime.fromisoformat(civil.isoformat() + birth["utc_offset"]) != utc:
            raise ValueError("Hong Kong civil time does not agree with archived UT")
        charts, diagnostics[cid] = readings(calendar, civil, utc)
        for track in TRACKS:
            path = stage / "forms" / track / "packets" / f"{cid}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            write_json(path, {**shared, "chart": charts[track]})
            results[track][cid] = dict(
                item_ids=ids,
                shared_sha256=shared_sha,
                chart_sha256=canonical_hash(charts[track]),
                packet_sha256=file_hash(path),
            )
    return results, diagnostics


def build(base, calendar_path, protocol_path, out):
    if out.exists():
        raise FileExistsError(out)
    p = read_json(protocol_path)
    if version("astronomy-engine") != p["astronomy_engine"]:
        raise ValueError("Unexpected Astronomy Engine version")
    calendar = JapaneseCalendar(calendar_path, p["calendar_sha256"])
    with TemporaryDirectory(dir=out.parent) as temporary:
        stage = Path(temporary) / "staged"
        cases, hk_diag = hong_kong(calendar, base, stage, p)
        private = stage / "private"
        private.mkdir()
        write_json(private / "sensitivity.json", {"hong_kong": hk_diag})
        metrics = {
            key: sum(values[key] for values in hk_diag.values())
            for key in next(iter(hk_diag.values()))
        }
        handoff = dict(
            schema="japanese-natal/hong-kong-1",
            protocol_sha256=file_hash(protocol_path),
            hong_kong=cases,
            sensitivity={"hong_kong": metrics},
        )
        write_json(stage / "handoff.json", handoff)
        stage.rename(out)
    return handoff


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matched-pack", type=Path, required=True)
    parser.add_argument("--calendar", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--protocol", type=Path, default=Path("data/protocols/japanese-natal.json")
    )
    args = parser.parse_args()
    handoff = build(args.matched_pack, args.calendar, args.protocol, args.out)
    print({track: len(cases) for track, cases in handoff["hong_kong"].items()})
