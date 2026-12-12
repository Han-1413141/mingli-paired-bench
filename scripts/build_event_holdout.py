"""Remove event dates and control profiles already seen in calibration or full development."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mingli_paired import atlas_open as forms
from mingli_paired.atlas_build import DATA, normalized_digest, write
from mingli_paired.atlas_methods import check
from mingli_paired.views import canonical_hash, read_rows, read_json, unique_index


def control(person):
    return person["event"], date.fromisoformat(person["birth"]).year, person["sex"]


def holdout(folder):
    report = read_json(DATA / "atlas/career/report.json")
    for name in ("people", "calibration"):
        check(normalized_digest(folder/(name+".jsonl")) == report[name+"_sha256"], "Wrong input version")
    people = unique_index(read_rows(folder/"people.jsonl"), "case_id")
    calibration = read_rows(folder/"calibration.jsonl")
    public = unique_index(forms.read_public("career"), "case_id")
    check(public.keys() == people.keys(), "Unaligned people")
    seed = 20261212
    for key, row in public.items():
        facts = row["common"]["common_facts"]
        event, year, sex = control(people[key])
        check(facts == {"性别":{"M":"男", "F":"女"}[sex], "出生年":year}
              and (event=="nobel") == ("诺贝尔奖" in row["common"]["question"]), "Invalid control profile")
    development = [p for k, p in people.items()
                   if int(canonical_hash(["fold", seed, forms.group_id(public[k])])[:12],16) % 5 == 0]
    dev_ids = {p["case_id"] for p in development}
    test = [p for k,p in people.items() if k not in dev_ids]
    check(len(development)==12 and len(test)==46, "Wrong reference split")
    shared = {p["date"] for p in development}.intersection(p["date"] for p in test)
    pool = calibration + development
    seen_dates = {p["date"] for p in pool}
    seen_controls = {control(p) for p in pool}
    retained, excluded = [], Counter()
    for p in test:
        same_day, same_profile = p["date"] in seen_dates, control(p) in seen_controls
        if same_day or same_profile:
            excluded["both" if same_day and same_profile else "date_only" if same_day else "profile_only"] += 1
        else:
            retained.append(p)
    ids = sorted(p["case_id"] for p in retained)
    unique_full = {p["case_id"] for p in forms.distinct_controls(list(public.values()), seed)}
    subset = [p for p in retained if p["case_id"] in unique_full]
    check(len({p["date"] for p in retained}) == len(retained)==24 and len(subset)==22, "Unexpected holdout")
    return dict(schema="calendar-holdout/1", seed=seed, panel="open_career",
                method="Exclude exact event dates and entire no-chart profiles shared with calibration or full development.",
                conventional=dict(calibration=len(calibration), development=len(development), test=len(test),
                                  shared_event_dates=len(shared)), excluded=dict(excluded),
                strict_case_ids=ids, strict_control_groups=len(set(map(control,retained))),
                strict_dates=len({p["date"] for p in retained}),
                strict_by_event=dict(Counter(p["event"] for p in retained)),
                strict_after_one_per_control=dict(Counter(p["event"] for p in subset)),
                selection_inputs_sha256=canonical_hash(
                    sorted((p["event"], p["date"], control(p), p.get("case_id", "calibration"))
                           for p in pool + test)),
                calibration_sha256=report["calibration_sha256"], people_sha256=report["people_sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--judge", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    summary = holdout(args.judge)
    write(args.out, summary)
    print(summary["conventional"],summary["excluded"],summary["strict_by_event"])
