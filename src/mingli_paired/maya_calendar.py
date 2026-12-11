"""Convert a local civil date to a published 260-day calendar designation."""
from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re

# Smithsonian NMAI, The Maya Calendar System, table 2. Rotated to start at Imix’.
DAY_NAMES = (
    ("Imix’", "Imox"), ("Ik’", "Iq’"), ("Ak’b’al", "Aq’ab’al"), ("K’an", "K’at"),
    ("Chikchan", "Kan"), ("Kimi", "Kame"), ("Manik’", "Kej"), ("Lamat", "Q’anil"),
    ("Muluk", "Toj"), ("Ok", "Tz’i’"), ("Chuwen", "B’atz’"), ("Eb’", "E"),
    ("B’en", "Aj"), ("Ix", "I’x"), ("Men", "Tz’ikin"), ("K’ib’", "Ajmaq"),
    ("Kab’an", "No’j"), ("Etz’nab’", "Tijax"), ("Kawak", "Kawoq"), ("Ajaw", "Ajpu’"),
)
ANCHOR = date(2012, 12, 21)
CHART_SCHEMA = "maya-sacred-calendar/civil-day/1"
REGISTRATION = Path("data/protocols/maya-calendar.json")
PROJECT = Path(__file__).resolve().parents[2]


def civil_day_chart(civil_date: date) -> dict:
    """Map the given date label. A timestamp or a ritual sunset is outside this convention."""
    if type(civil_date) is not date:
        raise TypeError("Provide a Gregorian date, without a time or timezone")
    offset = (civil_date - ANCHOR).days
    yucatec, kiche = DAY_NAMES[(19 + offset) % 20]
    return {"schema": CHART_SCHEMA, "coefficient": (3 + offset) % 13 + 1,
            "day_name_yucatec": yucatec, "day_name_kiche": kiche}


def read_json(path):
    return json.loads(Path(path).read_bytes())


def encoded(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def validate_conversions(reg):
    for row in reg["calendar_checks"]:
        result = civil_day_chart(date.fromisoformat(row["civil_date"]))
        if result["coefficient"] != row["coefficient"] or result[row["field"]] != row["name"]:
            raise ValueError(f"Source calendar check failed: {row['civil_date']}")


def put_chart(packet, civil_date):
    if packet.get("chart", False) is not None:
        raise ValueError("Expected a no-chart template")
    if packet.get("birth_calendar_year") != civil_date.year:
        raise ValueError("Birth calendar year and civil date disagree")
    return {**packet, "chart": civil_day_chart(civil_date)}


def collect_hong_kong(root, reg):
    exported = {}
    root = Path(root)
    handoff_bytes = (root / "handoff.json").read_bytes()
    source_bytes = (root / "private/source-audit.json").read_bytes()
    material_sha = reg.get("hong_kong_material_sha256")
    if material_sha is None:
        # Version 1.0 locked the entire handoff. Retain its original verification path.
        if (sha(handoff_bytes) != reg["empty_chart_handoff_sha256"]
                or sha(source_bytes) != reg["dated_source_audit_sha256"]):
            raise ValueError("Handoff or source dates differ from the legacy snapshot")
    material = {}
    handoff, observed = json.loads(handoff_bytes), json.loads(source_bytes)
    if (set(handoff["case_ids"]) != set(reg["hong_kong_items"])
            or len(handoff["case_ids"]) != len(reg["hong_kong_items"])):
        raise ValueError("Hong Kong case selection differs from the registered exam")
    for cid in handoff["case_ids"]:
        if not re.fullmatch(r"C[0-9]{3}", cid):
            raise ValueError("Invalid Hong Kong case ID")
        entry = handoff["cases"][cid]
        path = root/"forms/no_chart/packets"/f"{cid}.json"
        template_bytes = path.read_bytes()
        if sha(template_bytes) != entry["packet_file_sha256"]["no_chart"]:
            raise ValueError("Source packet fingerprint mismatch")
        template = json.loads(template_bytes)
        if (template["case_id"] != cid
                or [q["item_id"] for q in template["questions"]] != reg["hong_kong_items"][cid]):
            raise ValueError("Source identifiers changed")
        birth = observed[cid]["birth"]
        local = date(birth["year"], birth["month"], birth["day"])
        material[cid] = {"template": template, "civil_date": local.isoformat()}
        exported[cid] = put_chart(template, local)
    if material_sha is not None and sha(encoded(material)) != material_sha:
        raise ValueError("Registered no-chart questions, common fields or local dates changed")
    return exported


def collect_documented(root, reg):
    """Preserve the four archive questions. Organizer identity, place and time stay private."""
    inputs = {}
    for filename in ("natal_inputs.json", "questions.json"):
        raw = (Path(root) / filename).read_bytes()
        if sha(raw) != reg["documented_inputs_sha256"][filename]:
            raise ValueError("Documented case input differs from the frozen file")
        rows = json.loads(raw)["cases"]
        inputs[filename] = {r["case_id"]: r for r in rows}
        if (len(inputs[filename]) != len(rows)
                or set(inputs[filename]) != set(reg["historical_documented_ids"])):
            raise ValueError("Unexpected documented case IDs")
    packets = {}
    for cid in reg["historical_documented_ids"]:
        questionnaire = inputs["questions.json"][cid]
        if (set(questionnaire) != {"case_id", "questions"}
                or any(set(q) != {"item_id", "question", "options"} for q in questionnaire["questions"])):
            raise ValueError("Unexpected organizer field inside anonymous questions")
        civil_date = date.fromisoformat(inputs["natal_inputs.json"][cid]["local_date"])
        packets[cid] = {**questionnaire, "chart": civil_day_chart(civil_date)}
    return packets


def write_packets(output, packets, cohort):
    output = Path(output).resolve()
    if (PROJECT/"src/mingli_paired").is_dir() and output.is_relative_to(PROJECT):
        raise ValueError("Keep real packets outside the public repository")
    if output.exists():
        raise FileExistsError(output)
    output.mkdir(parents=True)
    (output/"packets").mkdir()
    hashes = {}
    for cid, packet in packets.items():
        if not re.fullmatch(r"(?:C[0-9]{3}|DX[0-9]{2})", cid):
            raise ValueError("Invalid case ID")
        payload = encoded(packet)
        (output/"packets"/f"{cid}.json").write_bytes(payload)
        hashes[cid] = sha(payload)
    manifest = {"cohort": cohort, "schema": CHART_SCHEMA, "packet_sha256": hashes,
                "questions": sum(len(p["questions"]) for p in packets.values())}
    (output/"manifest.json").write_bytes(encoded(manifest))
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action",required=True)
    one = commands.add_parser("convert")
    one.add_argument("civil_date", type=date.fromisoformat)
    for cmd in ("validate", "prepare-hkg", "prepare-documented"):
        p = commands.add_parser(cmd)
        p.add_argument("--registration", type=Path, default=REGISTRATION)
        if cmd != "validate":
            p.add_argument("--root", required=True, type=Path)
            p.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    if args.action == "convert":
        print(json.dumps(civil_day_chart(args.civil_date), ensure_ascii=False))
        return
    reg = read_json(args.registration)
    validate_conversions(reg)
    if args.action == "validate":
        print(f"{len(reg['calendar_checks'])} dated source checks passed.")
        return
    if args.action == "prepare-hkg":
        packets, cohort = collect_hong_kong(args.root, reg), "hong_kong"
    else:
        packets, cohort = collect_documented(args.root, reg), "documented"
    manifest = write_packets(args.out, packets, cohort)
    print(f"{len(packets)} cases, {manifest['questions']} questions.")


if __name__ == "__main__":
    main()
