"""Add Korean Dang Saju and Maya civil-day fields to the v1.1 French archive exam."""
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
from mingli_paired.views import canonical_hash, read_json, read_rows, unique_index, write_json


PROJECT = Path(__file__).resolve().parents[1]
TRACKS = ("dangsaju", "maya_calendar")
FORM = "participant/no_chart/questions.jsonl"
EVIDENCE = "judge/evidence.jsonl"
THOUSAND = "participant/questions.jsonl"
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


def strip_chart(row):
    if "chart" not in row:
        raise ValueError("Expected a chart on the comparison form")
    return {key: value for key, value in row.items() if key != "chart"}


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def build(archive, exam, output):
    archive, exam, output = map(lambda path: Path(path).resolve(), (archive, exam, output))
    if output.is_relative_to(PROJECT):
        raise ValueError("Keep real participant packets outside the public repository")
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
    require_file(exam / THOUSAND, parent["form_sha256"])
    forms = read_rows(archive / FORM)
    ids = unique_index(forms, "item_id")
    evidence = unique_index(read_rows(archive / EVIDENCE), "item_id")
    if len(ids) != 305 or list(ids) != list(evidence):
        raise ValueError("Missing, repeated or misordered source records")
    bundled = [strip_chart(row) for row in read_rows(exam / THOUSAND) if row["item_id"] in ids]
    if bundled != forms:
        raise ValueError("The archived part of the thousand-question exam differs from the no-chart form")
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
            packets[track].append({**row, "chart": chart})
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as directory:
        stage = Path(directory) / "pack"
        track_hashes, shared_hashes, counts = {}, {}, {}
        for track, rows in packets.items():
            file = stage / "participant" / track / "questions.jsonl"
            write_rows(file, rows)
            materialized = read_rows(file)
            if [strip_chart(row) for row in materialized] != forms or materialized != rows:
                raise ValueError(f"Serialized {track} rows no longer match the frozen forms")
            track_hashes[track] = digest(file)
            shared_hashes[track] = canonical_hash([strip_chart(row) for row in materialized])
            counts[track] = len(materialized)
        manifest = {
            "schema": "archive-dangsaju-maya/1.1", "source_people": len(people),
            "eligible_rows": counts, "same_question_intersection": len(forms),
            "archive_strata": parent["archive_strata"], "birth_country": dict(countries),
            "time_basis_counts": dict(bases), "clock_effect_counts": dict(dates),
            "thousand_exam_sha256": parent["form_sha256"],
            "archive_no_chart_sha256": clocks["parent_no_chart_sha256"],
            "archive_evidence_sha256": clocks["parent_evidence_sha256"],
            "participant_sha256": track_hashes, "common_fields_sha256": shared_hashes,
            "korean_lunar_calendar_version": required_version,
        }
        write_json(stage / "summary.json", manifest)
        stage.rename(output)
    return manifest


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--archive", required=True, type=Path)
    cli.add_argument("--exam", required=True, type=Path)
    cli.add_argument("--out", required=True, type=Path)
    args = cli.parse_args()
    summary = build(args.archive, args.exam, args.out)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
