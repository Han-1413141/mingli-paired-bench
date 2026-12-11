"""Create an identity-checked French death-register candidate pool from official exports."""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import unicodedata
import zipfile
from zoneinfo import ZoneInfo


def fold(value):
    value = (value or "").strip().upper().replace("Œ", "OE").replace("Æ", "AE")
    return "".join(
        c for c in unicodedata.normalize("NFKD", value) if not unicodedata.combining(c)
    )


def words(value):
    return re.findall(r"[A-Z0-9]+", fold(value))


def name(value):
    return "".join(words(value))


def city(value):
    value = name(value)
    for c in ("PARIS", "LYON", "MARSEILLE"):
        if re.fullmatch(c + r"(?:[0-9]+(?:ER|E|EME)?(?:ARRONDISSEMENT|ARR)?)?", value):
            return c
    return value


def city_matches(og, record):
    if city(og["PLACE"]) != city(record["commune_naissance"]):
        return False
    code = record["code_insee_naissance"] or ""
    dep = og["C2"].zfill(2)
    if (
        dep in ("75", "13", "69")
        and og["C3"].isdigit()
        and city(og["PLACE"]) in ("PARIS", "MARSEILLE", "LYON")
    ):
        prefix = {"PARIS": "751", "MARSEILLE": "132", "LYON": "693"}[city(og["PLACE"])]
        return code == prefix + og["C3"].zfill(2)
    return bool(og["C2"]) and code.startswith(dep)


def ogdb_rows(path):
    with zipfile.ZipFile(path) as archive:
        with archive.open("ogdb-time.csv") as raw:
            return list(
                csv.DictReader(
                    io.TextIOWrapper(raw, encoding="utf-8-sig"), delimiter=";"
                )
            )


def safe_time(row):
    try:
        birth = datetime.fromisoformat(row["DATE"])
        utc = datetime.fromisoformat(row["DATE-UT"])
        lon, lat = float(row["LG"]), float(row["LAT"])
    except (ValueError, TypeError):
        return False
    if not (
        1892 <= birth.year <= 1970
        and row["GEOID"]
        and -5.5 <= lon <= 10
        and 41 <= lat <= 51.5
    ):
        return False
    # In the wartime transition different regions sometimes used different official times.
    if 1940 <= birth.year <= 1945:
        return False
    zone = ZoneInfo("Europe/Paris")
    early = birth.replace(tzinfo=zone, fold=0)
    late = birth.replace(tzinfo=zone, fold=1)
    recomputed = early.astimezone(timezone.utc)
    return (
        early.utcoffset() == late.utcoffset()
        and abs((recomputed.replace(tzinfo=None) - utc).total_seconds()) <= 60
    )


def read_og_details(path):
    details = {}
    with zipfile.ZipFile(path) as archive, archive.open("ogdb-pg-dump") as raw:
        header = None
        for line in raw:
            if header is None:
                if line.startswith(b"COPY public.person ("):
                    header = line.decode().split("(", 1)[1].split(")", 1)[0].split(", ")
                continue
            if line.startswith(b"\\."):
                break
            row = dict(zip(header, line.decode("utf-8").rstrip("\r\n").split("\t")))
            details[row["slug"]] = (row["trust"], row["sex"])
    if not details:
        raise ValueError("OGD snapshot lacks the expected person table")
    return details


def read_oppositions(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {
            tuple(v.strip() for v in r[:2]) + (r[2].strip().lstrip("0") or "0",)
            for r in list(csv.reader(f, delimiter=";"))[1:]
            if len(r) >= 3
        }


def key_of_death(record):
    return (
        record["date_deces"],
        record["code_insee_deces"],
        str(record["numero_acte_deces"]).lstrip("0") or "0",
    )


def main():
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    src = args.source_dir
    all_rows = ogdb_rows(src / "ogdb-time.csv.zip")
    og = [
        r
        for r in all_rows
        if r["CY"] == "FR" and r["DATE"] and r["FNAME"] and r["GNAME"] and safe_time(r)
    ]
    details = read_og_details(src / "ogdb-pg-dump.zip")
    opposed = read_oppositions(src / "insee-oppositions.csv")
    lookup = defaultdict(list)
    surnames = set()
    for r in og:
        birthday = r["DATE"][:10].replace("-", "")
        lookup[(birthday, name(r["FNAME"]))].append(r)
        base = fold(r["FNAME"])
        surnames.update(
            (
                base,
                r["FNAME"].upper(),
                base.replace("-", " "),
                base.replace(" ", "-"),
                name(base),
            )
        )
    birthday_array = pa.array(sorted({k[0] for k in lookup}))
    surname_array = pa.array(sorted(surnames))
    cases = defaultdict(dict)
    blocked_ids = set()
    parquet = pq.ParquetFile(src / "insee-deces-202612.parquet")
    for batch in parquet.iter_batches(batch_size=65536, use_threads=False):
        filtered = batch.filter(
            pc.and_(
                pc.is_in(batch.column("date_naissance"), value_set=birthday_array),
                pc.is_in(batch.column("nom"), value_set=surname_array),
            )
        )
        for rr in filtered.to_pylist():
            candidates = lookup[(rr["date_naissance"], name(rr["nom"]))]
            insee_first = (rr["prenoms"] or "").split(",")[0]
            for r in candidates:
                ogid = r["OGID"]
                trust, sex = details.get(ogid, (None, None))
                if trust not in ("1", "2", "3", "4", "5") or sex != rr["sexe"]:
                    continue
                if name(r["GNAME"]) != name(insee_first) or not city_matches(r, rr):
                    continue
                death_id = key_of_death(rr)
                if rr["opposition"] is not False or death_id in opposed:
                    blocked_ids.add(ogid)
                    continue
                try:
                    died = datetime.strptime(rr["date_deces"], "%Y%m%d").date()
                    born = datetime.strptime(rr["date_naissance"], "%Y%m%d").date()
                except (ValueError, TypeError):
                    continue
                if (
                    died <= born
                    or not rr["numero_acte_deces"]
                    or not rr["code_insee_deces"]
                ):
                    continue
                age = (
                    died.year
                    - born.year
                    - ((died.month, died.day) < (born.month, born.day))
                )
                cases[ogid][death_id] = {
                    "ogid": ogid,
                    "birth_source": r,
                    "source_grade": int(trust),
                    "insee": rr,
                    "age_completed": age,
                }
    unique = [
        next(iter(group.values()))
        for slug, group in cases.items()
        if slug not in blocked_ids and len(group) == 1
    ]
    ambiguous_forward = sum(len(records) > 1 for records in cases.values())
    reverse_counts = Counter(key_of_death(x["insee"]) for x in unique)
    multiple_ogids = sum(reverse_counts[key_of_death(r["insee"])] > 1 for r in unique)
    unique = [r for r in unique if reverse_counts[key_of_death(r["insee"])] == 1]
    unique.sort(
        key=lambda r: (
            r["source_grade"],
            hashlib.sha256(("ogdb-insee-facts-v1/" + r["ogid"]).encode()).hexdigest(),
        )
    )
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as f:
        for r in unique:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(
        json.dumps(
            {
                "timed_csv": len(all_rows),
                "eligible_after_birth_checks": len(og),
                "death_rows_read": parquet.metadata.num_rows,
                "opposition_keys": len(opposed),
                "strict_unique_people": len(unique),
                "no_agreeing_complete_allowed_act": len(
                    {r["OGID"] for r in og} - cases.keys() - blocked_ids
                ),
                "opposed_persons": len(blocked_ids),
                "ogids_with_multiple_acts": ambiguous_forward,
                "persons_sharing_one_act": multiple_ogids,
                "source_grades": dict(Counter(r["source_grade"] for r in unique)),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
