"""Rebuild a private pool of historical French deputies from two independent archives."""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import re
from statistics import mean, median_low
import unicodedata
import urllib.request
import zipfile

from bs4 import BeautifulSoup


ASSEMBLY = "https://www2.assemblee-nationale.fr"
CONSTITUTION = ("https://www.assemblee-nationale.fr/dyn/histoire-et-patrimoine/"
                "troisieme-republique/trois-lois-constitutionnelles-instituent-la-troisieme-republique")
LOWER = "Mandats à l'Assemblée nationale ou à la Chambre des députés"
THIRD = "Troisième République - Chambre des députés"
MONTHS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
DATE_PATTERN = re.compile(r"\b(\d{1,2})(?:er)?\s+(\w+)\s+(\d{4})\b", re.I)
# A parliamentary dictionary's subject-level office summary, on its own line.
OFFICE = re.compile(
    r"^Député(?:e)?\s+(?:(?:de |des |du |d[’'])[\w '’\-]{1,68}?\s+)?"
    r"(?:de(?:puis)? |en )(\d{4})\b", re.I,
)


def fold(value):
    text = (value or "").replace("œ", "oe").replace("Œ", "OE").replace("Æ", "AE")
    return "".join(c.lower() for c in unicodedata.normalize("NFKD", text) if c.isascii() and c.isalpha())


def given(value):
    words = (value or "").replace(",", " ").split()
    return fold(words[0]) if words else ""


def place(value):
    word = value.split("(")[0].strip().lower()
    # A roster with only the city does not establish a particular arrondissement.
    if re.fullmatch(r"paris(?:[- ,]+\d+(?:er|ème|eme|e)?(?:\s+arrondissement)?)?", word):
        return "paris"
    return fold(word)


def french_date(text):
    m = DATE_PATTERN.search(text)
    if not m or m[2].lower() not in MONTHS:
        return None
    return date(int(m[3]), MONTHS.index(m[2].lower()) + 1, int(m[1]))


def source_page(file, url, offline):
    if not file.exists():
        if offline:
            return None
        file.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=35) as response:
            payload = response.read()
        if b"/sycomore/" not in payload:
            raise ValueError(f"Unexpected archive response at {url}")
        file.write_bytes(payload)
    return file.read_bytes()


def ogd_data(timed, postgres):
    with zipfile.ZipFile(timed) as z, z.open("ogdb-time.csv") as f:
        rows = list(csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"), delimiter=";"))
    details = {}
    with zipfile.ZipFile(postgres) as z, z.open("ogdb-pg-dump") as f:
        columns = None
        for line in f:
            if columns is None:
                if line.startswith(b"COPY public.person ("):
                    columns = line.decode().partition("(")[2].partition(")")[0].split(", ")
                continue
            if line.startswith(b"\\."):
                break
            row = dict(zip(columns, line.decode().rstrip("\r\n").split("\t")))
            details[row["slug"]] = (row["trust"], row["sex"])
    if not details:
        raise ValueError("OGD PostgreSQL snapshot lacks the expected person records")
    candidates = defaultdict(list)
    for row in rows:
        if all(row.get(k) for k in ("OGID", "DATE", "FNAME", "GNAME")):
            key = (row["DATE"][:10], fold(row["FNAME"]), given(row["GNAME"]))
            candidates[key].append(row)
    return candidates, details


def rosters(root, lookup, offline):
    people = defaultdict(list)
    for number in range(19, 61):
        url = f"{ASSEMBLY}/sycomore/liste/{number}"
        page = source_page(root / "rosters" / f"{number}.html", url, offline)
        if page is None:
            raise FileNotFoundError(f"Missing roster {number}")
        soup = BeautifulSoup(page, "html.parser")
        table_rows = soup.select("table tr")
        if len(table_rows) < 2:
            raise ValueError(f"Missing roster rows at {url}")
        for row in table_rows:
            columns = row.select("td")
            anchor = row.select_one('a[href*="/sycomore/fiche/"]')
            bold = row.select_one("strong")
            if not anchor or not bold or len(columns) < 3:
                continue
            surname = bold.get_text(" ", strip=True)
            forename = anchor.get_text(" ", strip=True).removesuffix(surname).strip()
            born = french_date(columns[1].get_text(" ", strip=True))
            died = french_date(columns[2].get_text(" ", strip=True))
            if born and died:
                people[anchor["href"]].append((number, born, died, fold(surname), given(forename)))
    candidates = {}
    for url, appearances in people.items():
        identities = {a[1:] for a in appearances}
        if len(identities) != 1:
            continue
        born, died, surname, forename = next(iter(identities))
        matches = lookup.get((born.isoformat(), surname, forename), [])
        if len(matches) == 1:
            candidates[url] = (matches[0], born, died, min(a[0] for a in appearances))
    duplicates = Counter(value[0]["OGID"] for value in candidates.values())
    return {k: v for k, v in candidates.items() if duplicates[v[0]["OGID"]] == 1}


def examine(page, official_url, person, details):
    row, born, died, first_roster = person
    if not all(row.get(k) for k in ("DATE-UT", "PLACE", "LG", "LAT")):
        return "incomplete_birth", None
    soup = BeautifulSoup(page, "html.parser")
    sections = {h.get_text(" ", strip=True): h for h in soup.select("h2")}
    if LOWER not in sections or "Biographies" not in sections:
        return "no_lower_house_or_biography", None
    civil = [tag.get_text(" ", strip=True) for tag in soup.select("li")]
    birth = next((s for s in civil if re.match(r"Née? le ", s)), "")
    death = next((s for s in civil if re.match(r"Décédée? le ", s)), "")
    city = re.search(r"\s(?:à|aux|au)\s(.+)", birth)
    if french_date(birth) != born or french_date(death) != died:
        return "official_dates_disagree", None
    if not city or not place(row["PLACE"]) or place(city[1]) != place(row["PLACE"]):
        return "birthplace_unresolved", None
    terms = []
    for dl in sections[LOWER].parent.select("dl.sycomore"):
        fields = {dt.get_text(" ", strip=True): dt.find_next_sibling("dd").get_text(" ", strip=True)
                  for dt in dl.select("dt") if dt.find_next_sibling("dd")}
        if "Mandat" not in fields:
            continue
        text = fields["Mandat"]
        start = french_date(text) if text.lower().startswith("du ") else None
        if not start or not fields.get("Régime politique"):
            return "ambiguous_term", None
        terms.append((start, fields["Régime politique"], fields.get("Département", "")))
    if not terms:
        return "ambiguous_term", None
    start, regime, department = min(terms)
    if regime != THIRD or not (27 <= first_roster <= 42):
        return "other_electoral_system", None
    age = start.year - born.year - ((start.month, start.day) < (born.month, born.day))
    if not (25 <= age <= 100 and start <= died):
        return "age_or_date_disagreement", None
    # Require an independent chronological statement in the biographical dictionary
    # on the same site. An isolated year or election of a relative is insufficient.
    summaries = []
    for paragraph in sections["Biographies"].parent.select("p"):
        for line in paragraph.get_text("\n", strip=True).splitlines():
            match = OFFICE.match(line)
            if match:
                summaries.append((int(match[1]), line))
    if not summaries or min(year for year, _ in summaries) != start.year:
        return "biographical_timeline_unconfirmed", None
    corroboration = next(line for year, line in summaries if year == start.year)
    trust, sex = details.get(row["OGID"], ("", ""))
    return "verified_event", {
        "ogid": row["OGID"], "birth_source": row,
        "source_grade": int(trust) if trust.isdecimal() else None, "source_sex": sex,
        "event_type": "first_elected_lower_house_term_start",
        "event_year": start.year, "event_age": age, "event_date": start.isoformat(),
        "death_date": died.isoformat(), "first_regime": regime, "department_of_term": department,
        "evidence_url": official_url, "first_roster_url": f"{ASSEMBLY}/sycomore/liste/{first_roster}",
        "election_rule_url": CONSTITUTION, "profile_sha256": hashlib.sha256(page).hexdigest(),
        "biography_line_sha256": hashlib.sha256(corroboration.encode()).hexdigest(),
        "birth_precision": "OGD civil clock entry and municipality; certificate and historical clock not independently checked by this builder",
        "question": "此人首次经选举出任法国众议员时，按生日计算已满多少周岁？",
    }


def file_sha256(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            checksum.update(block)
    return checksum.hexdigest()


def prefilter(person):
    row, born, _, first_roster = person
    if not all(row.get(k) for k in ("DATE-UT", "PLACE", "LG", "LAT")):
        return "incomplete_birth"
    if born.year < 1829:
        # The earliest roster used here opens in August 1846.
        return "rosters_do_not_cover_all_adult_years"
    if not 27 <= first_roster <= 42:
        return "other_electoral_system"
    return None


def baseline(path, grade):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line]
    if grade is not None:
        rows = [r for r in rows if r["source_grade"] == grade]
    if len({r["ogid"] for r in rows}) != len(rows) or len(rows) < 2:
        raise ValueError("Baseline requires multiple unique people")
    def fold_id(record):
        return int.from_bytes(hashlib.sha256(record["ogid"].encode()).digest()[:4], "big") % 5
    def decade(record):
        return int(record["birth_source"]["DATE"][:4]) // 10
    errors, pooled = [], 0
    for subject in rows:
        training = [r for r in rows if fold_id(r) != fold_id(subject)]
        if not training:
            raise ValueError("The selected records occupy just one fold")
        cohort = [r for r in training if decade(r) == decade(subject)]
        if len(cohort) < 5:
            cohort = training
            pooled += 1
        predicted = median_low(r["event_age"] for r in cohort)
        errors.append(abs(predicted - subject["event_age"]))
    return {"people": len(rows), "fallback_to_all_training_people": pooled, "mae_years": mean(errors),
            "exact": errors.count(0), "within_5_years": sum(e <= 5 for e in errors)}


def pool(args):
    lookup, details = ogd_data(args.timed, args.postgres)
    candidates = rosters(args.cache, lookup, args.offline)
    outputs, counts = [], Counter()
    profile_hashes = {}
    for path, person in sorted(candidates.items()):
        exclusion = prefilter(person)
        if exclusion:
            counts[exclusion] += 1
            continue
        ident = path.rsplit("/", 1)[-1]
        url = ASSEMBLY + path
        page = source_page(args.cache / "assembly-profile-cache" / (ident + ".html"), url, args.offline)
        if page is None:
            raise FileNotFoundError(f"Missing cached profile {ident} for offline reconstruction")
        profile_hashes[path] = hashlib.sha256(page).hexdigest()
        reason, record = examine(page, url, person, details)
        counts[reason] += 1
        if record:
            outputs.append(record)
    outputs.sort(key=lambda r: r["ogid"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.output.with_suffix(args.output.suffix + ".tmp")
    tmp.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in outputs), encoding="utf-8")
    tmp.replace(args.output)
    triples = sorted((r["evidence_url"], r["event_year"], r["event_age"]) for r in outputs)
    event_hash = hashlib.sha256(json.dumps(triples, separators=(",", ":")).encode()).hexdigest()
    counts_report = {"event_key_sha256": event_hash, "identity_candidates": len(candidates), "states": counts,
                     "OGD_grades": dict(Counter(r["source_grade"] for r in outputs))}
    if args.lock:
        roster_hashes = {str(n): file_sha256(args.cache / "rosters" / f"{n}.html") for n in range(19, 61)}
        manifest = {"timed_sha256": file_sha256(args.timed), "postgres_sha256": file_sha256(args.postgres),
                    "rosters_sha256": roster_hashes, "profiles_sha256": profile_hashes,
                    "counts": counts_report, "private_output_sha256": file_sha256(args.output)}
        args.lock.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(counts_report, ensure_ascii=False))


def recorded_sex(page, person):
    soup = BeautifulSoup(page, "html.parser")
    cells = soup.select("dl.sycomore-infos-generales dd li")
    markers = {"birth": [], "death": []}
    for cell in cells:
        text = cell.get_text(" ", strip=True)
        match = re.match(r"^(Né|Née|Décédé|Décédée)\s+le\s+", text)
        if match:
            word = match[1]
            kind = "birth" if word.startswith("Né") else "death"
            sex = "F" if word.endswith("ée") else "M"
            markers[kind].append((sex, french_date(text)))
    if len(markers["birth"]) != 1 or len(markers["death"]) != 1:
        return None, "civil_markers_missing_or_ambiguous"
    birth_sex, birth_date = markers["birth"][0]
    death_sex, death_date = markers["death"][0]
    if (birth_date != date.fromisoformat(person["birth_source"]["DATE"][:10])
            or death_date != date.fromisoformat(person["death_date"])):
        return None, "civil_dates_disagree"
    if birth_sex != death_sex:
        return None, "civil_markers_disagree"
    return birth_sex, "sycomore_birth_and_death_gendered_forms"


def sex_sidecar(args):
    if args.output.resolve() == args.pool.resolve():
        raise ValueError("The sidecar output must differ from the source pool")
    rows = []
    seen = set()
    for line in args.pool.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        person = json.loads(line)
        match = re.fullmatch(re.escape(ASSEMBLY) + r"/sycomore/fiche/([0-9]+)", person["evidence_url"])
        if not match or person["ogid"] in seen:
            raise ValueError("Invalid profile URL or repeated OGD identifier")
        seen.add(person["ogid"])
        page = (args.cache / "assembly-profile-cache" / (match[1] + ".html")).read_bytes()
        digest = hashlib.sha256(page).hexdigest()
        if digest != person["profile_sha256"]:
            raise ValueError(f"Archive profile {match[1]} differs from the frozen pool")
        sex, evidence = recorded_sex(page, person)
        rows.append({"ogid": person["ogid"], "sex": sex, "profile_sha256": digest, "evidence_kind": evidence})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.output.with_suffix(args.output.suffix + ".tmp")
    tmp.write_bytes("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8"))
    tmp.replace(args.output)
    print(json.dumps({"people": len(rows), "markers": dict(Counter(r["sex"] or "unknown" for r in rows)),
                      "sha256": file_sha256(args.output)}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="command", required=True)
    base = subcommands.add_parser("baseline", help="estimate age from birth decade using five held-out folds")
    base.add_argument("--pool", type=Path, required=True)
    base.add_argument("--grade", type=int)
    builder = subcommands.add_parser("build", help="fetch or replay local source material")
    builder.add_argument("--timed", type=Path, required=True, help="OGD ogdb-time.csv.zip")
    builder.add_argument("--postgres", type=Path, required=True, help="OGD ogdb-pg-dump.zip")
    builder.add_argument("--cache", type=Path, required=True, help="private cache directory")
    builder.add_argument("--output", type=Path, required=True, help="private JSONL, including birth fields")
    builder.add_argument("--offline", action="store_true", help="require a complete local cache and skip all network requests")
    builder.add_argument("--lock", type=Path, help="private manifest of source and output hashes")
    sidecar = subcommands.add_parser("sex", help="extract matching birth and death gendered forms from frozen profiles")
    sidecar.add_argument("--pool", type=Path, required=True)
    sidecar.add_argument("--cache", type=Path, required=True)
    sidecar.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "build":
        pool(args)
    elif args.command == "sex":
        sex_sidecar(args)
    else:
        print(json.dumps(baseline(args.pool, args.grade)))


if __name__ == "__main__":
    main()
