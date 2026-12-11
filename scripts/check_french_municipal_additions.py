"""Recover additional post-1839 municipal clocks from registered historical profiles."""
from argparse import ArgumentParser
from datetime import date, datetime
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import check_french_birth_clocks as base
import check_french_event_clocks as event


def additional_profile(row):
    if row["status"] != "two_clock_sensitivity" or not row.get("independent_commune"):
        return None
    city = base.fold(row["city"])
    day = date.fromisoformat(row["local_clock"][:10])
    if day < date(1839,1,1):
        return None
    if city == "bordeaux" and row["department"] == "33" and day < date(1889,5,1):
        refs = "dastre-1898;bordeaux-clocks"
    elif city == "rouen" and row["department"] == "76" and day < date(1880,1,1):
        refs = "baillaud;dastre-1898"
    else:
        return None
    geo = row["independent_commune"]
    # This is a municipal LMT conversion. Require a close, independently identified town.
    if geo["distance_km"] > 10 or (row["source_tzo"] and not row["source_tzo_consistent"]):
        return None
    utc = datetime.fromisoformat(row["local_mean_utc"])
    local = datetime.fromisoformat(row["local_clock"])
    if abs(row["local_error_vs_archived_s"]) > 60:
        return None
    use_official = str(row["source_geoid"]) in ("", "0")
    return dict(row, status="additional_municipal_basis", clock_supported=True, source_id=refs,
                time_standard="documented_commune_mean_time", nominal_utc=utc.isoformat(),
                offset_seconds=int((local-utc).total_seconds()), error_vs_archived_s=row["local_error_vs_archived_s"],
                chart_lon=geo["lon"] if use_official else row["source_lon"],
                chart_lat=geo["lat"] if use_official else row["source_lat"],
                chart_coordinate_source="official_commune_centre" if use_official else "OGD_checked_against_commune")


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--input", required=True, type=Path)
    cli.add_argument("--output", required=True, type=Path)
    args = cli.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(base.PROJECT) or output.exists():
        cli.error("Choose a fresh private output directory")
    plan = json.loads(event.PROTOCOL.read_bytes())["municipal_additions"]
    raw = args.input.read_bytes()
    source_sha = sha256(raw).hexdigest()
    spec = next((s for s in plan.values() if s["input_sha256"] == source_sha), None)
    if spec is None:
        cli.error("Input is not a registered original profile")
    additions = []
    for record in map(json.loads,raw.splitlines()):
        extra = additional_profile(record)
        if extra is not None:
            additions.append(extra)
    body = "".join(json.dumps(r,ensure_ascii=False)+"\n" for r in additions).encode("utf8")
    if sha256(body).hexdigest() != spec["rows_sha256"]:
        raise ValueError("Municipal profiles differ")
    output.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "output"
        stage.mkdir()
        (stage/"municipal-additions.private.jsonl").write_bytes(body)
        (stage/"summary.json").write_text(json.dumps(spec,indent=2),encoding="utf8")
        stage.rename(output)
    print(json.dumps(spec))


if __name__ == "__main__":
    main()
