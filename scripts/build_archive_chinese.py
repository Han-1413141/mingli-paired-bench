"""Recompute private Four Pillars and Zi Wei charts from historical records."""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timedelta
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import astronomy
from lunar_python import Solar
import sxtwl

from mingli_paired.charts import ordered_palaces
from mingli_paired.views import (
    read_json,
    read_rows,
    unique_index,
    write_json,
)


TRACKS = ("bazi", "ziwei")
PACKAGES = {"astronomy-engine": "2.1.19", "lunar-python": "1.4.8", "sxtwl": "2.0.7"}
FORM = "participant/no_chart/questions.jsonl"
EVIDENCE = "judge/evidence.jsonl"
EPHEMERIS_OFFSET = timedelta(hours=8)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(
                json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
            )


def local_solar_clocks(utc, latitude, longitude):
    mean = utc + timedelta(minutes=4 * longitude)
    moment = astronomy.Time.Make(
        utc.year,
        utc.month,
        utc.day,
        utc.hour,
        utc.minute,
        utc.second + utc.microsecond / 1e6,
    )
    hour_angle = astronomy.HourAngle(
        astronomy.Body.Sun, moment, astronomy.Observer(latitude, longitude, 0)
    )
    apparent_hour = (hour_angle + 12) % 24
    midnight = mean.replace(hour=0, minute=0, second=0, microsecond=0)
    mean_hour = (mean - midnight).total_seconds() / 3600
    adjustment = (apparent_hour - mean_hour + 12) % 24 - 12
    return mean, mean + timedelta(hours=adjustment)


def hour_index(clock):
    # iztro uses index 12 for the second Zi hour (23:00 through 23:59).
    return (clock.hour + 1) // 2


def traditional_day(clock):
    return (clock + timedelta(hours=1)).date()


def as_solar(clock):
    return Solar.fromYmdHms(
        clock.year, clock.month, clock.day, clock.hour, clock.minute, clock.second
    )


def bazi_chart(mean, utc, sex):
    # Jie boundaries are tabulated in UTC+8; the birth instant must use the same reference.
    ephemeris = as_solar(utc + EPHEMERIS_OFFSET).getLunar().getEightChar()
    ephemeris.setSect(1)
    local = as_solar(mean)
    pillars = local.getLunar().getEightChar()
    pillars.setSect(1)
    # Use the time interval to the actual Jie, with the library's minute-based conversion.
    yun = ephemeris.getYun(int(sex == "男"), 2)
    first = (
        local.nextYear(yun.getStartYear())
        .nextMonth(yun.getStartMonth())
        .next(yun.getStartDay())
        .nextHour(yun.getStartHour())
        .getYear()
    )
    periods = []
    for i, period in enumerate(yun.getDaYun(9)[1:]):
        start = first + i * 10
        periods.append(
            {"干支": period.getGanZhi(), "起年": start, "起岁": start - mean.year + 1}
        )
    return {
        "四柱": {
            "year": ephemeris.getYear(),
            "month": ephemeris.getMonth(),
            "day": pillars.getDay(),
            "hour": pillars.getTime(),
        },
        "大运": periods,
    }


def input_times(row):
    clock = row.get("clock_validation") or {}
    if clock.get("clock_supported") is not True:
        return None
    record = row["record"]
    source = record["birth_source"]
    if clock["country"] != source["CY"] or clock["ogid"] != record["ogid"]:
        raise ValueError("Historical clock belongs to a different country or person")
    utc = datetime.fromisoformat(clock["nominal_utc"])
    civil = datetime.fromisoformat(clock["local_clock"])
    if (
        civil != datetime.fromisoformat(source["DATE"])
        or utc != civil - timedelta(seconds=clock["offset_seconds"])
        or utc.tzinfo is not None
        or civil.tzinfo is not None
    ):
        raise ValueError("Historical UTC and legal clock do not agree")
    longitude, latitude = float(clock["chart_lon"]), float(clock["chart_lat"])
    if not (-180 <= longitude <= 180 and -90 <= latitude <= 90):
        raise ValueError("Invalid coordinates in the verified birth clock")
    mean, apparent = local_solar_clocks(utc, latitude, longitude)
    audit = dict(
        source_local=civil.isoformat(),
        legal_offset_seconds=clock["offset_seconds"],
        time_basis=clock["time_standard"],
        source_id=clock["source_id"],
        record_minute_class=clock["record_minute_class"],
        nominal_utc=utc.isoformat(),
        latitude=latitude,
        longitude=longitude,
        coordinate_source=clock["chart_coordinate_source"],
        local_mean=mean.isoformat(),
        local_apparent=apparent.isoformat(),
        apparent_changes_hour_branch=(
            hour_index(apparent) % 12 != hour_index(mean) % 12
        ),
        apparent_changes_traditional_date=(
            traditional_day(apparent) != traditional_day(mean)
        ),
        quarter_hour_changes_hour_branch=(
            hour_index(mean - timedelta(minutes=15)) % 12
            != hour_index(mean + timedelta(minutes=15)) % 12
        ),
        quarter_hour_changes_traditional_date=(
            traditional_day(mean - timedelta(minutes=15))
            != traditional_day(mean + timedelta(minutes=15))
        ),
        calendar_year_changes=(mean.year != civil.year),
    )
    return utc, mean, audit


def alternate_lunar_date(clock):
    day = traditional_day(clock)
    lunar = sxtwl.fromSolar(day.year, day.month, day.day)
    return [
        lunar.getLunarYear(),
        lunar.getLunarMonth(),
        lunar.getLunarDay(),
        lunar.isLunarLeap(),
    ]


def ziwei_batch(inputs, node_adapter):
    if not inputs:
        return []
    run = subprocess.run(
        ["node", str(node_adapter)],
        input=json.dumps(inputs),
        encoding="utf-8",
        capture_output=True,
        timeout=max(30, len(inputs)),
        check=True,
    )
    return json.loads(run.stdout)


def build(archive, out):
    out = out.resolve()
    if out.is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("Keep historical chart data outside the public repository")
    if out.exists():
        raise FileExistsError(out)
    for package, expected in PACKAGES.items():
        if version(package) != expected:
            raise ValueError(f"Require {package}=={expected}")
    summary_file = archive / "summary.json"
    base = read_json(summary_file)
    if base["schema"] not in {"mingli-archive-integers/1", "mingli-archive-integers/1.1"}:
        raise ValueError("Unknown archival form schema")
    for filename in (FORM, EVIDENCE):
        if digest(archive / filename) != base["files_sha256"][filename]:
            raise ValueError(f"Parent file changed: {filename}")
    forms = unique_index(read_rows(archive / FORM), "item_id")
    evidence = unique_index(read_rows(archive / EVIDENCE), "item_id")
    if list(forms) != list(evidence):
        raise ValueError("No-chart and evidence IDs or order differ")
    charts = {track: {} for track in TRACKS}
    audit, ziwei_inputs, lunar_checks, excluded = {}, [], {}, {}
    for qid, form in forms.items():
        if set(form) != {"item_id", "question", "common_facts", "response_format"}:
            raise ValueError("Unexpected parent question fields")
        sex = form["common_facts"]["性别"]
        moment = input_times(evidence[qid])
        if moment is None:
            excluded[qid] = {
                track: "historical_legal_clock_unresolved" for track in TRACKS
            }
            continue
        utc, mean, audit[qid] = moment
        audit[qid]["sex_for_chart"] = sex
        if (
            form["common_facts"]["出生年"]
            != datetime.fromisoformat(audit[qid]["source_local"]).year
        ):
            raise ValueError(
                f"Parent birth year does not match verified birth record for {qid}"
            )
        if sex not in ("男", "女"):
            excluded[qid] = {
                track: "sex_missing_for_period_direction" for track in TRACKS
            }
            continue
        charts["bazi"][qid] = bazi_chart(mean, utc, sex)
        ziwei_inputs.append(
            {
                "item_id": qid,
                "date": mean.date().isoformat(),
                "hour_index": hour_index(mean),
                "sex": sex,
            }
        )
        lunar_checks[qid] = alternate_lunar_date(mean)
    used_adapter = Path(__file__).with_name("archive_ziwei.cjs")
    ziwei = ziwei_batch(ziwei_inputs, used_adapter)
    if [row["item_id"] for row in ziwei] != [row["item_id"] for row in ziwei_inputs]:
        raise ValueError("Zi Wei returned a different set of birth records")
    for row in ziwei:
        qid = row["item_id"]
        if row["lunar_date"] != lunar_checks[qid]:
            excluded[qid] = {"ziwei": "iztro_and_sxtwl_lunar_dates_differ"}
            audit[qid]["calendar_disagreement"] = dict(
                iztro=row["lunar_date"], sxtwl=lunar_checks[qid]
            )
            continue
        chart = row["chart"]
        palaces = ordered_palaces(chart["十二宫"])
        if len(palaces) != 12 or len({p["宫干支"][1] for p in palaces}) != 12:
            raise ValueError("Incomplete twelve-palace chart")
        chart["十二宫"] = palaces
        charts["ziwei"][qid] = chart
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temporary:
        stage = Path(temporary) / "pack"
        for track in TRACKS:
            write_rows(
                stage / "private" / "charts" / f"{track}.jsonl",
                (
                    {"item_id": qid, "chart": charts[track][qid]}
                    for qid in forms
                    if qid in charts[track]
                ),
            )
        write_rows(
            stage / "private" / "time-audit.jsonl",
            (dict(item_id=k, **v) for k, v in audit.items()),
        )
        write_json(stage / "private" / "unavailable.json", excluded)
        manifest = dict(
            schema="archive-chinese-chart-audit/1",
            parent_summary_sha256=digest(summary_file),
            parent_no_chart_sha256=digest(archive / FORM),
            parent_evidence_sha256=digest(archive / EVIDENCE),
            parent_items=len(forms),
            emitted={track: len(charts[track]) for track in TRACKS},
            unavailability={
                t: dict(Counter(v[t] for v in excluded.values() if t in v))
                for t in TRACKS
            },
            common_items=len(charts["bazi"].keys() & charts["ziwei"].keys()),
            apparent_sensitive={
                k: sum(r[k] for r in audit.values())
                for k in (
                    "apparent_changes_hour_branch",
                    "apparent_changes_traditional_date",
                )
            },
            quarter_hour_sensitivity={
                k: sum(r[k] for r in audit.values())
                for k in (
                    "quarter_hour_changes_hour_branch",
                    "quarter_hour_changes_traditional_date",
                )
            },
            source_minute_classes=dict(
                Counter(v["record_minute_class"] for v in audit.values())
            ),
            legal_time_bases=dict(Counter(v["time_basis"] for v in audit.values())),
            engine_versions={**PACKAGES, "iztro": "2.6.5"},
            adapters_sha256={p.name: digest(p) for p in (Path(__file__), used_adapter)},
            chart_files_sha256={
                t: digest(stage / "participant" / t / "questions.jsonl") for t in TRACKS
            },
            audit_files_sha256={
                p.name: digest(p) for p in sorted((stage / "private").iterdir())
                if p.is_file()
            },
        )
        write_json(stage / "summary.json", manifest)
        stage.rename(out)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    manifest = build(args.archive, args.out)
    print(
        json.dumps(
            {
                k: manifest[k]
                for k in ("parent_items", "emitted", "common_items", "unavailability")
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
