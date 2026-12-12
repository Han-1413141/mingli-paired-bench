"""Extract the two public practical forms from vetted inputs, with neither labels nor date of birth."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median_low
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mingli_paired.atlas_build import DATA, normalized_digest, write
from mingli_paired.atlas_eval import read_strict, read_index
from mingli_paired.atlas_methods import check
from mingli_paired.atlas_open import EDITION, group_id, validate
from mingli_paired.views import canonical_hash, read_rows


def extract(matrix, paper):
    manifest, rows = read_index(matrix)
    comparison = read_strict(DATA / f"atlas/{paper}/report.json")
    check(manifest["index_sha256"] == comparison["matrix_sha256"], "Unregistered source form")
    public = []
    for row in rows:
        case = read_strict(matrix / "private" / (row["case_id"] + ".json"))
        check(canonical_hash(case) == row["source_packet_sha256"], "Source changed")
        life = case["charts"]["modern_life_path"]["盘面"]
        check(life["方法"] == EDITION and case["charts"]["no_chart"] is None, "Changed condition")
        facts = case["common"]
        public.append(dict(case_id=case["case_id"], kind=case["kind"], common=facts,
                           life_path=life["生命路径数"]))
    validate(public, paper)
    public.sort(key=canonical_hash)
    common = Counter(canonical_hash(r["common"]) for r in public)
    with_number = Counter(canonical_hash([r["common"], r["life_path"]]) for r in public)
    summary = dict(inputs_sha256=canonical_hash(public), source_sha256=manifest["index_sha256"],
                   items=len(public), unique_common=len(common), unique_number=len(with_number),
                   groups=len({group_id(row) for row in public}))
    return public, summary


def build(career, tour, out):
    check(not out.exists(), "Use a new folder")
    calibration = career / "judge/calibration.jsonl"
    check(normalized_digest(calibration) == read_strict(DATA / "atlas/career/report.json")["calibration_sha256"],
          "Wrong calibration cases")
    train = read_rows(calibration)
    controls = {}
    for name in ("nobel", "senate"):
        values = [r["age"] for r in train if r["event"] == name]
        controls[name] = dict(n=len(values), median_low=median_low(values))
    results = {}
    for paper, matrix in [("career", career), ("tour", tour)]:
        public, results[paper] = extract(matrix, paper)
        write(out / f"{paper}.jsonl", public, lines=True)
    manifest = dict(schema="birth-event-open/1", role="practical", papers=results, calibration=controls)
    write(out / "manifest.json", manifest)
    return {p.name: normalized_digest(p) for p in sorted(out.iterdir())}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("career", "tour", "out"):
        cli.add_argument("--" + arg, type=Path, required=True)
    print(json.dumps(build(**vars(cli.parse_args()))))
