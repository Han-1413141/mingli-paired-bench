"""Recompute private Korean and Maya calendar charts from historical records."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timedelta
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from mingli_paired.dangsaju import chart_for_birth
from mingli_paired.maya_calendar import civil_day_chart
from mingli_paired.views import read_json, read_rows, unique_index, write_json


PROJECT = Path(__file__).resolve().parents[1]
TRACKS = ("dangsaju", "maya_calendar")
FORM = "participant/no_chart/questions.jsonl"
EVIDENCE = "judge/evidence.jsonl"
SUMMER_OFFSETS = {"WEST": 3600, "CEST": 7200}
STANDARD_OFFSETS = {"PMT": 561, "municipal_PMT": 561, "WET": 0, "CET": 3600}
REQUIRED_FORM_FIELDS = {"item_id", "question", "common_facts", "response_format"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require_file(path, expected):
    if digest(path) != expected:
        raise ValueError(f"Frozen input changed: {path.name}")


def local_clocks(record):
    """Use the same source clock for both tracks. Only Dang Saju removes active DST."""
    if record["clock_supported"] is not True:
        raise ValueError("Unverified local clock")
    civil = datetime.fromisoformat(record["local_clock"])
    utc = datetime.fromisoformat(record["nominal_utc"])
    seconds = record["offset_seconds"]
    if (type(seconds) is not int or civil.tzinfo is not None or utc.tzinfo is not None
            or civil - utc != timedelta(seconds=seconds)):
        raise ValueError("Local birth record and verified historical UT disagree")
    basis = record["time_standard"]
    if basis in SUMMER_OFFSETS:
        if seconds != SUMMER_OFFSETS[basis]:
            raise ValueError("Summer time and the verified UT offset disagree")
        dst = True
    elif basis in STANDARD_OFFSETS:
        if seconds != STANDARD_OFFSETS[basis]:
            raise ValueError("Standard time and the verified UT offset disagree")
        dst = False
    elif basis == "documented_commune_mean_time" and record["status"] == "municipal_basis":
        dst = False
    else:
        raise ValueError(f"Unregistered historical local-time basis: {basis}")
    return civil, dst


def make_charts(civil, dst):
    birth = {"year": civil.year, "month": civil.month, "day": civil.day,
             "hour": civil.hour, "minute": civil.minute, "approximate": False, "dst": dst}
    return {"dangsaju": chart_for_birth(birth), "maya_calendar": civil_day_chart(civil.date())}


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def build(archive, output):
    archive = archive.resolve()
    output = output.resolve()
    if output.is_relative_to(PROJECT):
        raise ValueError("Keep historical chart data outside the public repository")
    if output.exists():
        raise FileExistsError(output)
    protocols = PROJECT / "data/protocols"
    parent = read_json(protocols / "thousand-exam-v1.1.json")["bundle"]
    clocks = read_json(protocols / "archive-chinese-v1.1.json")
    required_version = read_json(protocols / "dangsaju.json")["calendar_version"]
    if version("korean-lunar-calendar") != required_version:
        raise ValueError(f"Require korean-lunar-calendar=={required_version}")
    require_file(archive / "summary.json", parent["input_sha256"]["archive"])
    require_file(archive / FORM, clocks["parent_no_chart_sha256"])
    require_file(archive / EVIDENCE, clocks["parent_evidence_sha256"])
    forms = read_rows(archive / FORM)
    ids = unique_index(forms, "item_id")
    evidence = unique_index(read_rows(archive / EVIDENCE), "item_id")
    if len(ids) != 305 or list(ids) != list(evidence):
        raise ValueError("Missing, repeated or misordered source records")
    people, dates, bases, countries = set(), Counter(), Counter(), Counter()
    packets = {track: [] for track in TRACKS}
    for row in forms:
        if set(row) != REQUIRED_FORM_FIELDS or row["response_format"] != "integer":
            raise ValueError("Unexpected common form field or response format")
        qid = row["item_id"]
        clock = evidence[qid]["clock_validation"]
        civil, dst = local_clocks(clock)
        if row["common_facts"]["出生年"] != civil.year or not clock["ogid"] or clock["ogid"] in people:
            raise ValueError("Birth-year mismatch or reused source person")
        people.add(clock["ogid"])
        bases[clock["time_standard"]] += 1
        countries[clock["country"]] += 1
        standard = civil - timedelta(hours=int(dst))
        dates["dst_removed"] += int(dst)
        dates["dst_changed_civil_date"] += standard.date() != civil.date()
        dates["late_zi_on_same_korean_date"] += standard.hour == 23
        for track, chart in make_charts(civil, dst).items():
            packets[track].append({"item_id": qid, "chart": chart})
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as directory:
        stage = Path(directory) / "pack"
        track_hashes, counts = {}, {}
        for track, rows in packets.items():
            file = stage / "private" / "charts" / f"{track}.jsonl"
            write_rows(file, rows)
            materialized = read_rows(file)
            if materialized != rows:
                raise ValueError(f"Serialized {track} charts changed")
            track_hashes[track] = digest(file)
            counts[track] = len(materialized)
        manifest = {
            "schema": "archive-dangsaju-maya-chart-audit/1", "source_people": len(people),
            "chart_counts": counts,
            "birth_country": dict(countries),
            "time_basis_counts": dict(bases), "clock_effect_counts": dict(dates),
            "archive_no_chart_sha256": clocks["parent_no_chart_sha256"],
            "archive_evidence_sha256": clocks["parent_evidence_sha256"],
            "chart_sha256": track_hashes,
            "korean_lunar_calendar_version": required_version,
        }
        write_json(stage / "summary.json", manifest)
        stage.rename(output)
    return manifest


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archive", required=True, type=Path)
    cli.add_argument("--out", required=True, type=Path)
    args = cli.parse_args()
    summary = build(args.archive, args.out)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
