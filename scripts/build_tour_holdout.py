"""Predict recorded Tour de France places from birth data. Never impute an unlisted place."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from datetime import date
import hashlib
import html
import io
import json
from pathlib import Path
import re
import sys
from urllib.parse import urljoin, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_career_holdout import (DATA, PROJECT, as_date, date_views, file_hash, french,
                                  modern_methods, prior_cases)
from ogd import city, fold, name, ogdb_rows, read_og_details
from mingli_paired.atlas_build import freeze, normalized_digest, write
from mingli_paired.atlas_methods import check
from mingli_paired.views import canonical_hash, read_json, read_rows, unique_index

LOCKED = {
    "tdf-riders": "a796d82bc30700267a5f05434ec86868e95b9ea107b5601876e8e5414c73195d",
    "tdf-official": "8f74d37b697263e023f366a8eb1f9b88d91794f04501770b602e5be28b6ce80f",
    "tdf-readme": "74bd02b068351e1b0a1d20d311e70e26b318eaab92088d3a762a44e3d3d59893",
}
QUESTION = ("此人在指定年份的男子环法自行车赛完成了比赛。主办方的个人总成绩表给他列出的名次是多少？"
            "填写正整数名次。历史表可能有并列或空号，保留当年公布的名次。")


class Captures:
    def __init__(self, root):
        self.root = root
        self.log = {}

    def get(self, key, host):
        path = self.root / (key + ".html")
        meta = read_json(path.with_suffix(".json"))
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        url = urlparse(meta["url"])
        check(digest == meta["sha256"] == LOCKED.get(key, digest) and len(data) == meta["bytes"],
              f"Modified capture: {key}")
        check(url.hostname == host and url.scheme == "https", f"Wrong source for {key}")
        self.log[key] = meta
        return data.decode("utf-8-sig")


def plain(raw):
    text = re.sub(r"(?is)<(style|script)[^>]*>.*?</\1>|<[^>]*>", " ", raw)
    return " ".join(html.unescape(text).split())


def pages(captures):
    home = captures.get("tdf-official", "www.letour.fr")
    return {int(m[2].strip()): urljoin("https://www.letour.fr", m[1])
            for m in re.finditer(r'<option[^>]+value="(/fr/block/history/[^"]+)"[^>]*>([^<]+)</option>', home)}


def official_table(captures, links, year):
    key = f"tdf-y{year}"
    page = captures.get(key, "www.letour.fr")
    check(captures.log[key]["url"] == links[year] and f"Tour de France {year}" in plain(page),
          f"Wrong edition for {year}")
    tables = re.findall(r'<table[^>]*class="[^"]*rankingTable[^"]*"[^>]*>(.*?)</table>', page, re.S)
    check(len(tables) == 1, f"Need exactly one final classification in {year}")
    results = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", tables[0], re.S):
        fields = [plain(s) for s in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        if fields:
            check(len(fields) >= 3 and fields[0].isdigit(), f"Invalid ranking row in {year}")
            results.append((int(fields[0]), name(fields[1])))
    check(len(results) >= 11 and min(row[0] for row in results) == 1, "Unusable classification")
    return results


def wikipedia_ids(captures):
    names = defaultdict(set)
    for lang in ("fr", "en"):
        for start in range(0, 141, 25):
            key = f"rwiki-{lang}-{start}"
            result = json.loads(captures.get(key, lang + ".wikipedia.org"))["query"]
            table = {name(p["title"]): p.get("pageprops", {}).get("wikibase_item")
                     for p in result["pages"] if "disambiguation" not in p.get("pageprops", {})}
            for item in result.get("redirects", []) + result.get("normalized", []):
                table[name(item["from"])] = table.get(name(item["to"]))
            for person, entity in table.items():
                if entity:
                    names[person].add(entity)
    return names


def dated_claims(claims, field):
    values = []
    for row in claims.get(field, []):
        inner = row["mainsnak"].get("datavalue")
        if inner and row["rank"] != "deprecated":
            values.append(inner["value"])
    return values


def event_facts(captures):
    # All captures are from the same Wikidata source even when served by different interfaces.
    facts = defaultdict(lambda: dict(birth=set(), death=set(), towns=set()))
    for start in range(30, 121, 30):
        data = json.loads(captures.get(f"wdtdf-{start}", "query.wikidata.org"))
        for row in data["results"]["bindings"]:
            qid = row["p"]["value"].split("/")[-1]
            for field in ("birth", "death"):
                facts[qid][field].add(row[field]["value"][:10])
            if "name" in row:
                facts[qid]["towns"].add(city(row["name"]["value"]))
    labels = json.loads(captures.get("wdplaces", "www.wikidata.org"))["entities"]
    for start in (0, 10, 20):
        data = json.loads(captures.get(f"wdclaims-{start}", "www.wikidata.org"))
        for qid, record in data["entities"].items():
            check(qid not in facts, "Overlapping identity lookups")
            for field, key in (("birth", "P569"), ("death", "P570")):
                for claim in dated_claims(record["claims"], key):
                    if claim["precision"] >= 11:
                        facts[qid][field].add(claim["time"].lstrip("+")[:10])
            for loc in dated_claims(record["claims"], "P19"):
                for label in labels.get(loc["id"], {}).get("labels", {}).values():
                    facts[qid]["towns"].add(city(label["value"]))
    return facts


def dico_links(captures):
    profiles = defaultdict(set)
    root = captures.get("ledico", "www.ledicodutour.com")
    paths = re.findall('href="(coureurs/coureurs_([a-z_]+)/coureurs_[a-z_]+.html)"', root)
    for path, letter in sorted(set(paths)):
        key = "dico-" + letter
        section = captures.get(key, "www.ledicodutour.com")
        url = urljoin(captures.log["ledico"]["url"], path)
        check(captures.log[key]["url"] == url, "Unlinked historical index")
        for link, text in re.findall(r'<a[^>]+href=["\x27]([^"\x27]+)["\x27][^>]*>(.*?)</a>', section, re.S | re.I):
            label = name(plain(text))
            if label and re.fullmatch(r"[a-zA-Z0-9_-]+\.html", link):
                profiles[label].add(urljoin(url, link))
    return profiles


def dico_match(captures, key, url, birth, town, year, rank):
    source = "rider-" + hashlib.sha256(key.encode()).hexdigest()[:12]
    text = fold(plain(captures.get(source, "www.ledicodutour.com"))).lower().replace(" 1 er ", " 1er ")
    check(captures.log[source]["url"] == url, "Changed rider link")
    born = re.search(r"\bne (?:le )?" + french(birth), text)
    if not born:
        return False, False
    place = city(town)
    locality = bool(place and place in name(text[born.end():born.end() + 90]))
    # Only accept an explicit result, either in the edition line or the annual summary.
    title = rf"(?<![0-9]){rank} *(?:er|eme)\b"
    published = re.search(rf"\b{year}\b.{{0,56}}?{title}|{title} +en +{year}\b", text)
    return bool(published), locality


def shortlist(root, career, captures):
    sources = root / "migration/global-deceased/sources"
    config = read_json(DATA / "sources/archive-integer-sources.json")["timed_birth"]
    for field in ("timed_csv", "person_table"):
        check(file_hash(sources / config[field]["url"].split("/")[-1]) == config[field]["sha256"],
              "Changed timed birth data")
    grades = read_og_details(sources / "ogdb-pg-dump.zip")
    excluded, dates = prior_cases(root)
    previous = set(read_json(DATA / "sources/archive-prior-exclusions.json"))
    career_info = read_json(DATA / "atlas/career/report.json")
    for label in ("people", "calibration"):
        file = career / "judge" / (label + ".jsonl")
        check(normalized_digest(file) == career_info[label + "_sha256"], "Career holdout changed")
        for case in read_rows(file):
            excluded.add(case["ogid"])
            dates.add(as_date(case["birth"]))
    riders, clocks = defaultdict(list), defaultdict(list)
    captures.get("tdf-readme", "raw.githubusercontent.com")
    for r in csv.DictReader(io.StringIO(captures.get("tdf-riders", "raw.githubusercontent.com"))):
        riders[name(r["Rider"])].append(r)
    for r in ogdb_rows(sources / "ogdb-time.csv.zip"):
        if r["OCCU"] == "cyclist" and r["DATE-UT"] and r["DATE"][:4].isdigit():
            clocks[name(r["GNAME"] + " " + r["FNAME"])].append(r)
    result = {}
    for key, people in clocks.items():
        if len(people) != 1 or key not in riders:
            continue
        r, = people
        uid = r["OGID"]
        if (uid in excluded or hashlib.sha256(uid.encode()).hexdigest() in previous
                or as_date(r["DATE"]) in dates):
            continue
        result[key] = (r, grades[uid], sorted(riders[key], key=lambda item: int(item["Year"])))
    return result


def gather(root, career, captures):
    candidates = shortlist(root, career, captures)
    stats = Counter(candidate=len(candidates))
    identities, facts = wikipedia_ids(captures), event_facts(captures)
    profiles = dico_links(captures)
    event_links = pages(captures)
    tables, records = {}, []
    for key, (person, grade, races) in sorted(candidates.items()):
        if len(identities[key]) != 1:
            stats["ambiguous_or_no_identity"] += 1
            continue
        entity, = identities[key]
        source = facts[entity]
        birth = as_date(person["DATE"])
        if source["birth"] != {birth.isoformat()} or len(source["death"]) != 1:
            stats["no_matching_birth_and_death"] += 1
            continue
        death = date.fromisoformat(next(iter(source["death"])))
        first = races[0]
        year = int(first["Year"])
        if not (grade[0] in ("2", "5") and grade[1] == "M" and first["Rank"].isdigit()
                and all(17 <= int(r["Year"]) - birth.year <= 45 and int(r["Year"]) < death.year
                        for r in races)
                and len(set(r["Year"] for r in races)) == len(races)):
            stats["identity_or_chronology"] += 1
            continue
        rank = int(first["Rank"])
        town_match = city(person["PLACE"]) in source["towns"]
        secondary = None
        if len(profiles[key]) == 1:
            secondary, = profiles[key]
            agreed, local = dico_match(captures, key, secondary, birth, person["PLACE"], year, rank)
            if not agreed:
                stats["additional_profile_disagrees_or_unclear"] += 1
                continue
            town_match = town_match or local
        if not city(person["PLACE"]) or not town_match:
            stats["town_unconfirmed"] += 1
            continue
        if year not in tables:
            tables[year] = official_table(captures, event_links, year)
        table = tables[year]
        if [pos for pos, who in table if who == key] != [rank]:
            stats["classification_disagreement"] += 1
            continue
        cap = max(pos for pos, _ in table)
        regular = [pos for pos, _ in table] == list(range(1, len(table) + 1))
        uid = person["OGID"]
        case_id = "TOUR-" + canonical_hash(["tdf-20261213", uid])[:14]
        records.append(dict(case_id=case_id, ogid=uid, birth=birth.isoformat(), death=death.isoformat(),
                            wikidata=entity, edition=year, rank=rank, maximum=cap, complete_sequence=regular,
                            result_url=event_links[year], table_sha256=captures.log[f"tdf-y{year}"]["sha256"],
                            recorded_places=len(table), rank_count=sum(p == rank for p, _ in table),
                            independent_profile=secondary, grade=grade[0],
                            birth_series=bool(person["GQID"] or person["MUID"])))
    for field in ("case_id", "birth", "ogid", "wikidata"):
        unique_index(records, field)
    stats["admitted"] = len(records)
    check(sum(v for k, v in stats.items() if k != "candidate") == stats["candidate"], "Unexplained omission")
    return records, stats


def build(root, career, evidence, out):
    check(not out.resolve().is_relative_to(PROJECT), "Keep case identities outside the repository")
    captures = Captures(evidence)
    records, stats = gather(root, career, captures)
    methods = modern_methods()
    matrix, targets, counts = [], [], Counter()
    for person in sorted(records, key=lambda row: row["case_id"]):
        year, cap, cid = person["edition"], person["maximum"], person["case_id"]
        birth = date.fromisoformat(person["birth"])
        charts, excluded = date_views(birth, methods)
        facts = {"出生年": birth.year, "性别": "男", "比赛年": year, "公布名次最大值": cap}
        common = dict(common_facts=facts, question=QUESTION, response_format="integer")
        scopes = ["tour"]
        if person["complete_sequence"]:
            scopes.append("tour_contiguous")
        if person["independent_profile"]:
            scopes.append("tour_corrob")
        if person["birth_series"]:
            scopes.append("tour_birth_series")
        counts.update(scopes)
        matrix.append(dict(case_id=cid, group=f"TDF-{year}", kind="rank", scopes=scopes, common=common,
                           charts=charts, excluded=excluded, precision="date_only", source_year=year,
                           birth_evidence="additional_profile" if person["independent_profile"] else "register",
                           items={cid: dict(number="1", coordinate="overall_rank", maximum=cap)},
                           source_digest=canonical_hash(person)))
        targets.append(dict(item_id=cid, answer=person["rank"], maximum=cap, edition=year,
                            regular=person["complete_sequence"], corrob=bool(person["independent_profile"]),
                            series=person["birth_series"], baseline=(cap + 1) // 2))
    manifest = freeze(matrix, out, expected=dict(counts))
    write(out / "judge/people.jsonl", records, lines=True)
    write(out / "judge/targets.jsonl", targets, lines=True)
    write(out / "judge/sources.json", captures.log)
    report = dict(schema="tour/1", role="practical", subject_unit="rider", resample_unit="edition",
                  matrix_sha256=manifest["index_sha256"], panels=manifest["panels"], screening=dict(stats),
                  selection="earliest_indexed_final_classification_with_exact_name",
                  people_sha256=normalized_digest(out / "judge/people.jsonl"),
                  targets_sha256=normalized_digest(out / "judge/targets.jsonl"),
                  primary_index=LOCKED, capture_count=len(captures.log),
                  sources_sha256=normalized_digest(out / "judge/sources.json"))
    write(out / "report.json", report)
    return dict(screening=report["screening"], counts=dict(counts))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "career", "evidence", "out"):
        cli.add_argument("--" + arg, type=Path, required=True)
    print(json.dumps(build(**vars(cli.parse_args())), ensure_ascii=False))
