"""Replace a subset of v1 longevity questions with independently dated career events."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from build_archive_exam import (
    CAREER,
    LIFESPAN,
    digest,
    known_birthdays,
    make_charts,
    no_clock_prediction,
    order,
    read_lines,
    write_lines,
)


ACADEMY = "election_academie_francaise"
OLYMPICS = "first_olympic_athletics_start_for_france"
KINDS = (CAREER, ACADEMY, OLYMPICS, LIFESPAN)
QUESTION = {
    ACADEMY: "此人经投票当选法兰西学术院院士。选举当天，此人已满多少周岁？请只填一个整数。",
    OLYMPICS: "此人首次代表法国在夏季奥运会田径正式比赛实际出赛时，已满多少周岁？请只填一个整数。",
}
SEX = {"男": "M", "女": "F", "未记录": "unknown"}


def index(path, field):
    rows = read_lines(path)
    found = {r[field]: r for r in rows}
    if len(found) != len(rows):
        raise ValueError(f"Repeated {field} in {path}")
    return found


def prior_forms(base):
    evidence = index(base / "judge/evidence.jsonl", "item_id")
    keys = index(base / "judge/key.jsonl", "item_id")
    forms = {
        t: index(base / "participant" / t / "questions.jsonl", "item_id")
        for t in ("no_chart", "western", "jyotish")
    }
    if not all(set(rows) == set(keys) for rows in (evidence, *forms.values())):
        raise ValueError("Prior source forms do not match the prior key")
    persons = {}
    for q, entry in evidence.items():
        rec = entry["record"]
        persons[rec["ogid"]] = dict(
            source=rec,
            clock=entry["clock_validation"],
            target=keys[q]["answer"],
            kind=keys[q]["stratum"],
            sex=SEX[forms["no_chart"][q]["common_facts"]["性别"]],
            sex_evidence=entry.get("sex_evidence"),
            birth_year=int(rec["birth_source"]["DATE"][:4]),
            old_id=q,
        )
    if len(persons) != len(evidence):
        raise ValueError("Prior test uses a person more than once")
    return persons, forms


def additions(args, name, kind, exclusions, dates):
    source = getattr(args, name)
    profiles = getattr(args, name + "_clock")
    clock_file = profiles / (name + ".private.jsonl")
    lock = json.loads((profiles / "summary.json").read_bytes())
    if (
        digest(clock_file) != lock["rows_sha256"]
        or digest(source) != lock["source_file_sha256"]
    ):
        raise ValueError("Event pool and its historical clock lock disagree")
    clocks = index(clock_file, "ogid")
    source_rows = index(source, "ogid")
    markers = index(getattr(args, name + "_sex"), "ogid")
    result, reasons = {}, Counter()
    for slug, rec in source_rows.items():
        clock = clocks[slug]
        sex_info = markers.get(slug)
        if not sex_info or sex_info["profile_sha256"] != rec["profile_sha256"]:
            raise ValueError(f"Independent source sex metadata missing in {name}")
        if not clock["clock_supported"]:
            reasons["historical_clock_or_geography"] += 1
            continue
        if (
            sha256(slug.encode()).hexdigest() in exclusions
            or rec["birth_source"]["DATE"][:10] in dates
        ):
            reasons["previous_case_or_birth_date"] += 1
            continue
        if (
            rec["event_type"] != kind
            or not rec["evidence_url"]
            or rec["source_grade"] not in (2, 5)
        ):
            raise ValueError("Invalid new source row")
        sex = sex_info.get("sex") or rec.get("source_sex")
        if (
            sex_info.get("sex") in ("M", "F")
            and rec.get("source_sex") in ("M", "F")
            and sex_info["sex"] != rec["source_sex"]
        ):
            raise ValueError("Sex markers conflict between matched source rows")
        result[slug] = dict(
            kind=kind,
            clock=clock,
            source=rec,
            sex=sex if sex in ("M", "F") else "unknown",
            sex_evidence=sex_info,
            birth_year=int(rec["birth_source"]["DATE"][:4]),
            target=rec["event_age"],
        )
    return result, dict(
        raw=len(source_rows), eligible=len(result), exclusions=dict(reasons)
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in (
        "parent",
        "local-root",
        "catalog-spec",
        "exclusions",
        "academie",
        "academie-clock",
        "academie-sex",
        "athletics",
        "athletics-clock",
        "athletics-sex",
        "out",
    ):
        p.add_argument("--" + k, type=Path, required=True)
    args = p.parse_args()
    if args.out.exists():
        raise ValueError("Choose a fresh private revision directory")
    prior, forms = prior_forms(args.parent)
    old_by_id = {row["old_id"]: slug for slug, row in prior.items()}
    calibration = index(args.parent / "judge/calibration.jsonl", "ogid")
    excluded = set(json.loads(args.exclusions.read_bytes()))
    dates = known_birthdays(args.local_root, json.loads(args.catalog_spec.read_bytes()))
    academy, a_counts = additions(args, "academie", ACADEMY, excluded, dates)
    olympic, o_counts = additions(args, "athletics", OLYMPICS, excluded, dates)
    incoming = {**olympic, **academy}
    promoted, pending = {}, []
    for slug, row in incoming.items():
        if int(order("split", slug)[:8], 16) % 5 == 0:
            if slug in prior:
                raise ValueError(
                    "Historical calibration split moved a prior test participant"
                )
            if slug not in calibration or calibration[slug]["kind"] == LIFESPAN:
                calibration[slug] = row
            continue
        if slug in calibration:
            raise ValueError("Addition would move a calibration person into test")
        if slug in prior:
            if prior[slug]["kind"] == LIFESPAN:
                promoted[prior[slug]["old_id"]] = slug
        else:
            pending.append(slug)
    # Protect previous parliamentary questions, and preserve the identity of any
    # prior test subject who now has a higher-priority career event.
    remaining = [
        q
        for q, slug in old_by_id.items()
        if prior[slug]["kind"] == LIFESPAN and q not in promoted
    ]
    remaining.sort(key=lambda q: order("revision-1/displace", old_by_id[q]))
    pending.sort(
        key=lambda k: (KINDS.index(incoming[k]["kind"]), order("revision-1/new", k))
    )
    if len(pending) > len(remaining):
        raise ValueError("More new career questions than replaceable slots")
    replaced = {**promoted, **dict(zip(remaining, pending))}
    training = {
        kind: [r for r in calibration.values() if r["kind"] == kind] for kind in KINDS
    }
    papers = {track: [] for track in forms}
    keys, evidence, baseline, groups, slots, template = [], [], [], [], [], []
    used = set()
    for old_id, old_person in old_by_id.items():
        changed = old_id in replaced
        slug = replaced.get(old_id, old_person)
        record = incoming[slug] if changed else prior[slug]
        if slug in used or slug in calibration:
            raise ValueError("Person appears in multiple test or calibration slots")
        used.add(slug)
        kind, source = record["kind"], record["source"]
        qid = old_id.replace("ARCH-", "ARCH11-") if changed else old_id
        if changed:
            common = {
                "出生年": record["birth_year"],
                "性别": {"M": "男", "F": "女", "unknown": "未记录"}[record["sex"]],
            }
            shared = dict(
                item_id=qid,
                question=QUESTION[kind],
                common_facts=common,
                response_format="integer",
            )
            papers["no_chart"].append(shared)
            for track, chart in make_charts(record["clock"]).items():
                papers[track].append({**shared, "chart": chart})
        else:
            for track, rows in forms.items():
                papers[track].append(rows[old_id])
        keys.append(
            dict(
                item_id=qid,
                stratum=kind,
                ogd_birth_grade=source["source_grade"],
                answer=record["target"],
            )
        )
        evidence.append(
            dict(
                item_id=qid,
                record=source,
                clock_validation=record["clock"],
                sex_evidence=record.get("sex_evidence"),
            )
        )
        pred, group, n = no_clock_prediction(record, training[kind])
        baseline.append(dict(item_id=qid, answer=pred))
        groups.append(
            dict(item_id=qid, stratum=kind, calibration_group=group, observations=n)
        )
        slots.append(
            dict(
                item_id=qid,
                stratum=kind,
                ogd_birth_grade=source["source_grade"],
                supersedes=old_id if changed else None,
                official_human_same_form=None,
            )
        )
        template.append(dict(item_id=qid, answer=None))
    out = args.out
    for t, rows in papers.items():
        write_lines(out / "participant" / t / "questions.jsonl", rows)
    for name, rows in (
        ("judge/key", keys),
        ("judge/evidence", evidence),
        ("judge/baseline-group", groups),
        (
            "judge/calibration",
            [{"ogid": k, **r} for k, r in sorted(calibration.items())],
        ),
        ("baseline/no-clock-answers", baseline),
        ("slot-index", slots),
        ("participant/answer-template", template),
    ):
        write_lines(out / (name + ".jsonl"), rows)
    summary = dict(
        schema="mingli-archive-integers/1.1",
        parent_sha256=digest(args.parent / "summary.json"),
        screening={ACADEMY: a_counts, OLYMPICS: o_counts},
        supplemental_source_overlap=len(set(academy) & set(olympic)),
        held_out=dict(Counter(k["stratum"] for k in keys)),
        calibration={k: len(v) for k, v in training.items()},
        unchanged_questions=len(keys) - len(replaced),
        same_person_new_event=len(promoted),
        new_people=len(pending),
        source_grades=dict(Counter(k["ogd_birth_grade"] for k in keys)),
        sex_by_stratum={
            kind: dict(
                Counter(
                    p["common_facts"]["性别"]
                    for p, k in zip(papers["no_chart"], keys)
                    if k["stratum"] == kind
                )
            )
            for kind in KINDS
        },
        source_files={
            k: digest(getattr(args, k))
            for k in (
                "academie",
                "athletics",
                "academie_sex",
                "athletics_sex",
                "exclusions",
                "catalog_spec",
            )
        },
        files_sha256={
            p.relative_to(out).as_posix(): digest(p)
            for p in sorted(out.rglob("*.jsonl"))
        },
    )
    (out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                k: summary[k]
                for k in (
                    "held_out",
                    "calibration",
                    "unchanged_questions",
                    "same_person_new_event",
                    "new_people",
                )
            }
        )
    )


if __name__ == "__main__":
    main()
