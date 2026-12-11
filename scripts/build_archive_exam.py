"""Build private, disjoint French archival age questions and no-clock reference predictions."""

import argparse
from collections import Counter
from datetime import date, datetime, timezone
from hashlib import sha256
import json
from math import floor
from pathlib import Path
from statistics import median

from mingli_paired.catalog import source_records
from mingli_paired.natal_migration import geometry, natal_chart, positions


CAREER = "first_elected_lower_house_term_start"
LIFESPAN = "completed_age_at_death"
QUESTIONS = {
    CAREER: "此人曾担任法国众议院议员。其首次由选举取得的众议员任期开始当天，已满多少周岁？请只填一个整数。",
    LIFESPAN: "此人在40岁生日时仍健在。根据死亡登记，此人去世时已满多少周岁？请只填一个整数。",
}


def read_lines(path):
    with path.open(encoding="utf-8-sig") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_lines(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(
                json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
            )


def digest(path):
    h = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def order(group, person):
    return sha256(f"mingli-archive-integers-v1/{group}/{person}".encode()).hexdigest()


def known_birthdays(local_root, spec):
    dates = set()
    for config in spec["sources"]:
        _, _, matched = source_records(local_root, config)
        dates.update(date(*d).isoformat() for d in matched.values())
    return dates


def verified_clocks(root, source, pool):
    manifest = json.loads((root / "summary.json").read_bytes())[source]
    profile = root / f"{source}.private.jsonl"
    if (
        digest(pool) != manifest["input_sha256"]
        or digest(profile) != manifest["output_sha256"]
    ):
        raise ValueError(
            f"{source} input or chart profile changed since historical time validation"
        )
    rows = read_lines(profile)
    return {r["ogid"]: r for r in rows}


def eligible(path, kind, exclusions, dates, counts, clocks):
    results = {}
    rows = read_lines(path)
    counts["raw"] = len(rows)
    for r in rows:
        slug = r["ogid"]
        b = r["birth_source"]
        clock = clocks[slug]
        if slug in results:
            raise ValueError("Duplicate person in an input source")
        if sha256(slug.encode()).hexdigest() in exclusions or b["DATE"][:10] in dates:
            counts["previous_case_or_birth_date"] += 1
            continue
        if (
            b["CY"] != "FR"
            or clock.get("clock_supported") is not True
            or r.get("source_grade") not in (2, 5)
            or not (b.get("GQID") or b.get("MUID"))
        ):
            counts["birth_fields_grade_or_time_check"] += 1
            continue
        if kind == CAREER:
            if (
                r.get("event_type") != kind
                or not r.get("profile_sha256")
                or not r.get("evidence_url")
            ):
                raise ValueError("Missing career provenance")
            target, sex = r["event_age"], r["source_sex"]
        else:
            target, sex = r["age_completed"], r["insee"]["sexe"]
            if target < 40:
                counts["died_before_landmark"] += 1
                continue
        results[slug] = dict(
            source=r,
            clock=clock,
            target=target,
            sex=sex if sex in ("M", "F") else "unknown",
            birth_year=int(b["DATE"][:4]),
            kind=kind,
        )
    counts["eligible"] = len(results)
    return results


def no_clock_prediction(sample, training):
    cohort = sample["birth_year"] // 10
    sex = sample["sex"]
    pools = [
        (
            "sex_birth_decade",
            [
                r
                for r in training
                if r["sex"] == sex and r["birth_year"] // 10 == cohort
            ],
        ),
        ("birth_decade", [r for r in training if r["birth_year"] // 10 == cohort]),
        ("sex", [r for r in training if r["sex"] == sex]),
        ("all", training),
    ]
    for group, pool in pools:
        if len(pool) >= 5 or (group == "all" and pool):
            landmark = 40 if sample["kind"] == LIFESPAN else 0
            remaining = median(r["target"] - landmark for r in pool)
            return landmark + floor(remaining + 0.5), group, len(pool)
    raise ValueError("No calibration persons in this event stratum")


def make_charts(clock):
    utc = datetime.fromisoformat(clock["nominal_utc"]).replace(tzinfo=timezone.utc)
    t, asc, ayan, nodes = geometry(utc, clock["chart_lat"], clock["chart_lon"])
    longitudes = positions(t)
    return {
        track: natal_chart(track, asc, ayan, nodes, longitudes)
        for track in ("western", "jyotish")
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in (
        "deaths",
        "careers",
        "local-root",
        "catalog-spec",
        "exclusions",
        "clock-dir",
        "out",
    ):
        parser.add_argument("--" + flag, required=True, type=Path)
    parser.add_argument("--count", type=int, required=True)
    parser.add_argument(
        "--career-sex",
        required=True,
        type=Path,
        help="Sycomore civil-profile sex markers, matched to the frozen profile SHA-256",
    )
    args = parser.parse_args()
    if args.out.exists():
        raise ValueError("Use a new private output directory for each freeze")
    spec = json.loads(args.catalog_spec.read_bytes())
    excluded = set(json.loads(args.exclusions.read_bytes()))
    dates = known_birthdays(args.local_root, spec)
    counts = {kind: Counter() for kind in QUESTIONS}
    career_clocks = verified_clocks(args.clock_dir, "career", args.careers)
    death_clocks = verified_clocks(args.clock_dir, "deaths", args.deaths)
    career = eligible(
        args.careers, CAREER, excluded, dates, counts[CAREER], career_clocks
    )
    deaths = eligible(
        args.deaths, LIFESPAN, excluded, dates, counts[LIFESPAN], death_clocks
    )
    sex_evidence = {r["ogid"]: r for r in read_lines(args.career_sex)}
    for person, row in career.items():
        evidence = sex_evidence[person]
        if evidence["profile_sha256"] != row["source"]["profile_sha256"]:
            raise ValueError(
                "Civil-profile sex evidence points to another archive version"
            )
        sex = evidence.get("sex")
        if sex in ("M", "F"):
            if row["sex"] not in ("unknown", sex):
                raise ValueError("Conflicting sex markers in matched source records")
            row["sex"] = sex
            row["sex_evidence"] = evidence
    counts[LIFESPAN]["also_in_eligible_career_pool"] = len(
        career.keys() & deaths.keys()
    )
    people = {**deaths, **career}
    calibration = {
        k: r for k, r in people.items() if int(order("split", k)[:8], 16) % 5 == 0
    }
    ranked = sorted(
        people.keys() - calibration.keys(),
        key=lambda k: (
            people[k]["kind"] != CAREER,
            people[k]["source"]["source_grade"],
            order("select", k),
        ),
    )
    if not 1 <= args.count <= len(ranked):
        raise ValueError(
            f"Requested {args.count} held-out persons but have {len(ranked)}"
        )
    chosen = sorted(ranked[: args.count], key=lambda k: order("form", k))
    training = {
        kind: [r for r in calibration.values() if r["kind"] == kind]
        for kind in QUESTIONS
    }
    exercise = {track: [] for track in ("western", "jyotish", "no_chart")}
    keys, provenance, baseline, template, slots, demographic = [], [], [], [], [], []
    for index, slug in enumerate(chosen, 1):
        sample = people[slug]
        kind, record = sample["kind"], sample["source"]
        qid = f"ARCH-{index:04}"
        common = {
            "出生年": sample["birth_year"],
            "性别": {"M": "男", "F": "女", "unknown": "未记录"}[sample["sex"]],
        }
        if kind == LIFESPAN:
            common["已知存活年龄（周岁）"] = 40
        prompts = dict(
            item_id=qid,
            question=QUESTIONS[kind],
            common_facts=common,
            response_format="integer",
        )
        exercise["no_chart"].append(prompts)
        for track, chart in make_charts(sample["clock"]).items():
            exercise[track].append({**prompts, "chart": chart})
        keys.append(
            dict(
                item_id=qid,
                stratum=kind,
                ogd_birth_grade=record["source_grade"],
                answer=sample["target"],
            )
        )
        provenance.append(
            dict(
                item_id=qid,
                record=record,
                clock_validation=sample["clock"],
                sex_evidence=sample.get("sex_evidence"),
            )
        )
        prediction, group, n = no_clock_prediction(sample, training[kind])
        baseline.append(dict(item_id=qid, answer=prediction))
        demographic.append(
            dict(item_id=qid, stratum=kind, calibration_group=group, observations=n)
        )
        template.append(dict(item_id=qid, answer=None))
        slots.append(
            dict(
                item_id=qid,
                stratum=kind,
                ogd_birth_grade=record["source_grade"],
                official_human_same_form=None,
            )
        )
    out = args.out
    for track, paper in exercise.items():
        write_lines(out / "participant" / track / "questions.jsonl", paper)
    write_lines(out / "participant" / "answer-template.jsonl", template)
    write_lines(out / "judge" / "key.jsonl", keys)
    write_lines(out / "judge" / "evidence.jsonl", provenance)
    write_lines(out / "judge" / "baseline-group.jsonl", demographic)
    write_lines(
        out / "judge" / "calibration.jsonl",
        [{"ogid": k, **v} for k, v in sorted(calibration.items())],
    )
    write_lines(out / "baseline" / "no-clock-answers.jsonl", baseline)
    write_lines(out / "slot-index.jsonl", slots)
    audit = dict(
        schema="mingli-archive-integers/1",
        excluded_prior_slugs=len(excluded),
        original_contest_comparable_birth_dates=len(dates),
        screening=counts,
        held_out=dict(Counter(people[k]["kind"] for k in chosen)),
        calibration={k: len(v) for k, v in training.items()},
        unused_eligible=len(ranked) - len(chosen),
        source_grades=dict(
            Counter(people[k]["source"]["source_grade"] for k in chosen)
        ),
        clock_display_precision=dict(
            Counter(people[k]["clock"]["record_minute_class"] for k in chosen)
        ),
        clock_basis=dict(Counter(people[k]["clock"]["time_standard"] for k in chosen)),
        official_centroid_count=sum(
            people[k]["clock"]["chart_coordinate_source"] == "official_commune_centre"
            for k in chosen
        ),
        sex_by_stratum={
            kind: dict(
                Counter(people[k]["sex"] for k in chosen if people[k]["kind"] == kind)
            )
            for kind in QUESTIONS
        },
        source_files={
            k: digest(getattr(args, k))
            for k in ("careers", "deaths", "exclusions", "catalog_spec", "career_sex")
        },
    )
    for name in ("career", "deaths"):
        audit["source_files"][name + "_clock_profiles"] = digest(
            args.clock_dir / (name + ".private.jsonl")
        )
    audit["files_sha256"] = {
        p.relative_to(out).as_posix(): digest(p) for p in sorted(out.rglob("*.jsonl"))
    }
    (out / "summary.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                k: audit[k]
                for k in ("screening", "held_out", "calibration", "unused_eligible")
            }
        )
    )


if __name__ == "__main__":
    main()
