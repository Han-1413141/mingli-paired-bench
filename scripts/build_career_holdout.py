"""Construct independent age-at-event tasks from the Senate and Nobel archives."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import runpy
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from statistics import median_low

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "src"))
sys.path.insert(0, str(PROJECT / "scripts/archive_event_sources"))
from ogd import name, words, ogdb_rows, read_og_details, fold
from mingli_paired.atlas_build import DATA, freeze, write, normalized_digest
from mingli_paired.atlas_methods import check, tarot_school, NotApplicable
from mingli_paired.catalog import source_records
from mingli_paired.views import canonical_hash, read_json, read_rows, unique_index

MONTHS = "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre".split()
QUESTIONS = {
    "nobel": "此人曾获诺贝尔奖。按授奖机构记录，首次获奖且状态为已接受的那次授奖决定当天，此人已满多少周岁？",
    "senate": "此人在法国第五共和国的参议院档案中，首段任期因选举产生。产生该任期的选举当天，此人已满多少周岁？",
}


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def as_date(raw):
    return date.fromisoformat(raw[:10].replace("/", "-"))


def french(day):
    return rf"\b0?{day.day}(?:er)? {MONTHS[day.month - 1]} {day.year}\b"


def confirmed_town(prose, birth, place):
    expected = name(place)
    if not expected:
        return False
    for match in re.finditer(french(birth), prose):
        context = prose[match.end():match.end() + 90]
        city = re.match(r"[, ]+(?:a|au|aux) ([^,();.]+)", context)
        if city and name(city[1].split(" decede")[0]) == expected:
            return True
    return False


def prior_cases(root):
    ids = set()
    dates = set()
    for cfg in read_json(DATA / "sources/catalog-spec.json")["sources"]:
        _, _, matched = source_records(root, cfg)
        dates.update(date(*ymd) for ymd in matched.values())
    for version in ("v1", "v1.1"):
        judge = root / f"archive-integers-{version}" / "judge"
        for row in read_rows(judge / "evidence.jsonl"):
            ids.add(row["record"]["ogid"])
            dates.add(as_date(row["record"]["birth_source"]["DATE"]))
        for row in read_rows(judge / "calibration.jsonl"):
            ids.add(row["ogid"])
            dates.add(as_date(row["source"]["birth_source"]["DATE"]))
    for row in read_rows(root / "cases.jsonl"):
        birth = row["profile"]["birth"]
        if all(type(birth.get(k)) is int for k in ["year", "month", "day"]):
            dates.add(date(birth["year"], birth["month"], birth["day"]))
    return ids, dates


def senate_candidates(folder, pages, clocks, stats):
    matching = defaultdict(list)
    for person in clocks.values():
        given = words(person["GNAME"])
        if not given or not person["FNAME"] or not person["DATE-UT"]:
            continue
        try:
            birth = as_date(person["DATE"])
        except ValueError:
            continue
        matching[birth, name(person["FNAME"]), given[0]].append(person)
    mandates = defaultdict(list)
    for term in read_json(folder / "ELUSEN.json")["results"]:
        mandates[term["Matricule"]].append(term)
    for politician in read_json(folder / "GENERAL.json")["results"]:
        if not politician["Date_de_deces"] or not politician["Date_naissance"]:
            continue
        birth = as_date(politician["Date_naissance"])
        death = as_date(politician["Date_de_deces"])
        given = words(politician["Prenom_usuel"])
        if not given:
            continue
        records = matching[birth, name(politician["Nom_usuel"]), given[0]]
        if not records:
            continue
        stats["candidate"] += 1
        ident = politician["Matricule"]
        terms = mandates[ident]
        if len(records) != 1 or not terms or not all(t["Date_de_debut_de_mandat"] for t in terms):
            stats["identity_or_timeline"] += 1
            continue
        terms.sort(key=lambda term: as_date(term["Date_de_debut_de_mandat"]))
        first = terms[0]
        if first["Motif_debut_de_mandat"] != "Election" or not first["Date_d_election"]:
            stats["non_election_or_undated"] += 1
            continue
        election = as_date(first["Date_d_election"])
        start = as_date(first["Date_de_debut_de_mandat"])
        if not birth < election <= start <= death or election.year < 1959:
            stats["inconsistent_chronology"] += 1
            continue
        path = pages / ("sen-" + ident.lower() + ".html")
        if not path.is_file():
            stats["missing_profile"] += 1
            continue
        source = read_json(path.with_suffix(".json"))
        check(file_hash(path) == source["sha256"] and source["url"].startswith("https://www.senat.fr/")
              and ident.lower() in source["url"].lower(), "Invalid Senate page")
        raw = html.unescape(re.sub(r"<[^>]+>", " ", path.read_text(encoding="utf8")))
        prose = fold(" ".join(raw.split())).lower()
        if not all(re.search(expr, prose) for expr in [r"\bnee? le " + french(birth),
                                                      r"\bdecedee? le " + french(death),
                                                      r"\belue? le " + french(election)]):
            stats["biography_did_not_confirm_dates"] += 1
            continue
        dates = re.findall(r"\bdecedee? le (\d{1,2}(?:er)? [a-z]+ \d{4})", prose)
        if not all(re.fullmatch(french(death), label) for label in dates):
            stats["conflicting_death_dates"] += 1
            continue
        person = records[0]
        if not confirmed_town(prose, birth, person["PLACE"]):
            stats["town_needs_review"] += 1
            continue
        sex = {"M.": "M", "Mme": "F", "Mlle": "F"}[politician["Qualite"]]
        yield dict(ogid=person["OGID"], event="senate", date=election.isoformat(), sex=sex,
                   agency_id=ident, birth=birth.isoformat(), death=death.isoformat(),
                   evidence=source["url"], evidence_sha256=source["sha256"],
                   mandate_id=first["Identifiant_mandat"], start=start.isoformat())


def nobel_candidates(folder, clocks, stats):
    primary = unique_index(read_json(folder / "v2-bulk-nobel.json")["laureates"], "id")
    prizes = read_json(folder / "v2-prizes.json")["nobelPrizes"]
    facts = unique_index(read_rows(folder / "nobel-facts-sources.private.jsonl"), "ogid")
    for previous in read_rows(folder / "nobel-first-awards.private.jsonl"):
        stats["candidate"] += 1
        uid = previous["ogid"]
        ident = str(previous["nobel_id"])
        person = clocks[uid]
        record = primary[ident]
        profile = folder / "nobel-cache" / (ident + ".json")
        fact = folder / "nobel-cache" / (ident + ".html")
        links = facts[uid]
        check(file_hash(profile) == links["individual_api_sha256"] and
              file_hash(fact) == links["profile_sha256"], "Nobel source file changed")
        single, = read_json(profile)
        check(str(links["nobel_id"]) == ident == record["id"] == single["id"]
              and record["birth"]["date"] == single["birth"]["date"]
              and record["death"]["date"] == single["death"]["date"], "Nobel identity disagreement")
        birth, death = as_date(record["birth"]["date"]), as_date(record["death"]["date"])
        check(birth == as_date(person["DATE"]) and previous["birth_source"] == person,
              "Birth data mismatch")
        family = name(person["FNAME"])
        given = words(person["GNAME"])[0]
        candidates = [record.get(k, {}).get("en", "") for k in ("fullName", "knownName")]
        if not any(family in name(text) and given in words(text) for text in candidates):
            stats["name_variant_needs_review"] += 1
            continue
        received = [p for p in single["nobelPrizes"] if p["prizeStatus"] == "received"]
        check(received and all(p.get("dateAwarded") for p in received), "Missing award decision")
        first = min(received, key=lambda p: as_date(p["dateAwarded"]))
        matching = [p for p in prizes if p["awardYear"] == first["awardYear"]
                    and p["category"]["en"] == first["category"]["en"]
                    and any(pers["id"] == ident for pers in p.get("laureates", []))]
        check(len(matching) == 1 and matching[0]["dateAwarded"] == first["dateAwarded"] ==
              previous["event_date"], "Mismatched Nobel decision")
        event = as_date(first["dateAwarded"])
        check(birth < event <= death and previous["birth_coords_delta_km"] <= 10, "Nobel scope changed")
        check(previous["event_age"] == event.year - birth.year -
              ((event.month, event.day) < (birth.month, birth.day)), "Award age disagreement")
        check(record["gender"] in ("male", "female"), "Invalid gender field")
        yield dict(ogid=uid, event="nobel", date=event.isoformat(), birth=birth.isoformat(),
                   death=death.isoformat(), sex=record["gender"][0].upper(), agency_id=ident,
                   evidence=links["api_person_url"], evidence_sha256=links["individual_api_sha256"],
                   corroboration=links["evidence_url"], facts_sha256=links["profile_sha256"])


def gather(root, evidence):
    histories = root / "migration"
    records = histories / "global-deceased/sources"
    config = read_json(DATA / "sources/archive-integer-sources.json")["timed_birth"]
    for key in ("timed_csv", "person_table"):
        check(file_hash(records / config[key]["url"].split("/")[-1]) == config[key]["sha256"], "OGD drift")
    clocks = unique_index(ogdb_rows(records / "ogdb-time.csv.zip"), "OGID")
    grades = read_og_details(records / "ogdb-pg-dump.zip")
    used, dates = prior_cases(root)
    earlier_digests = set(read_json(DATA / "sources/archive-prior-exclusions.json"))
    screen = {key: Counter() for key in QUESTIONS}
    groups = {"nobel": nobel_candidates(histories / "award-events", clocks, screen["nobel"]),
              "senate": senate_candidates(histories / "career-events", evidence, clocks, screen["senate"])}
    eligible = defaultdict(list)
    for group, candidates in groups.items():
        for person in candidates:
            uid = person["ogid"]
            grade, gender, _ = grades[uid]
            birth, event = as_date(person["birth"]), as_date(person["date"])
            if uid in used or hashlib.sha256(uid.encode()).hexdigest() in earlier_digests or birth in dates:
                screen[group]["prior_identity_or_date"] += 1
                continue
            if str(grade) not in ("2", "5") or gender not in (person["sex"], r"\N", ""):
                screen[group]["grade_or_sex_review"] += 1
                continue
            value = event.year - birth.year - ((event.month, event.day) < (birth.month, birth.day))
            check(18 <= value < 120, "Implausible event age")
            used.add(uid)
            dates.add(birth)
            screen[group]["eligible"] += 1
            eligible[group].append(dict(**person, age=value, source_grade=int(grade),
                                        order=canonical_hash(["career-20261212", uid])))
    return eligible, screen


def modern_methods():
    modern = runpy.run_path(str(PROJECT / "scripts/build-modern-birth-methods.py"))
    modern["reference_checks"]()
    return modern["charts"]


def date_views(birth, methods):
    birthday = birth.isoformat()
    charts = {"no_chart": None, "date_only": {"公历生日": birthday}}
    for key, view in methods(birth).items():
        charts[key] = {"公历生日": birthday, "盘面": view}
    excluded = {}
    try:
        charts["tarot_school"] = {"公历生日": birthday, "盘面": tarot_school(birth)}
    except NotApplicable as exc:
        excluded["tarot_school"] = str(exc)
    return charts, excluded


def build(root, evidence, out):
    check(not out.resolve().is_relative_to(PROJECT), "Keep original records outside the source tree")
    grouped, screen = gather(root, evidence)
    methods = modern_methods()
    calibration, people, records, labels = [], [], [], []
    audit = {}
    for event in QUESTIONS:
        cohort = sorted(grouped[event], key=lambda r: r["order"])
        check(len(cohort) >= 6, f"Too few linked records: {event}, {screen}")
        n = max(2, len(cohort) // 5)
        calibration.extend(cohort[:n])
        prediction = median_low([r["age"] for r in cohort[:n]])
        errors = []
        for person in cohort[n:]:
            cid = "OUT-" + person["order"][:12]
            people.append(dict(case_id=cid, **person))
            birth = as_date(person["birth"])
            charts, excluded = date_views(birth, methods)
            facts = {"出生年": birth.year, "性别": {"M": "男", "F": "女"}[person["sex"]]}
            common = dict(common_facts=facts, question=QUESTIONS[event], response_format="integer")
            records.append(dict(case_id=cid, kind="age", group=cid, scopes=["external_career", event],
                                precision="date_only", birth_evidence="agency_date",
                                items={cid: {"number": "1", "coordinate": event}}, common=common,
                                charts=charts, excluded=excluded, source_digest=canonical_hash(person)))
            labels.append(dict(item_id=cid, stratum=event, answer=person["age"], baseline=prediction))
            errors.append(abs(person["age"] - prediction))
        audit[event] = dict(screening=dict(screen[event]), calibration=n, test=len(errors),
                            calibration_median_low=prediction, baseline_mae=sum(errors) / len(errors),
                            baseline_exact=errors.count(0))
    check(len({r["ogid"] for r in people + calibration}) == len(people + calibration), "Shared subject")
    check(len({r["birth"] for r in people + calibration}) == len(people + calibration), "Shared birth date")
    manifest = freeze(records, out, expected={"external_career": len(people),
                      **{key: report["test"] for key, report in audit.items()}})
    write(out / "judge/people.jsonl", people, lines=True)
    write(out / "judge/calibration.jsonl", calibration, lines=True)
    write(out / "judge/targets.jsonl", labels, lines=True)
    files = ["career-events/GENERAL.json", "career-events/ELUSEN.json",
             "award-events/v2-bulk-nobel.json", "award-events/v2-prizes.json",
             "award-events/nobel-first-awards.private.jsonl", "award-events/nobel-facts-sources.private.jsonl"]
    summary = dict(schema="career-external/1", role="practical", matrix_sha256=manifest["index_sha256"],
                   test=len(people), calibration=len(calibration), events=audit, views=manifest["panels"],
                   sources={f: file_hash(root / "migration" / f) for f in files},
                   targets_sha256=normalized_digest(out / "judge/targets.jsonl"),
                   people_sha256=normalized_digest(out / "judge/people.jsonl"),
                   calibration_sha256=normalized_digest(out / "judge/calibration.jsonl"))
    write(out / "report.json", summary)
    return audit


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.root, args.evidence, args.out), ensure_ascii=False))
