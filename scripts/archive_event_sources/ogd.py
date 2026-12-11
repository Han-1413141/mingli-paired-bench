"""Readers for the OGD timed export and source grades."""
import csv
import io
import re
import unicodedata
import zipfile

def fold(value):
    value = (value or "").strip().upper().replace("Œ", "OE").replace("Æ", "AE")
    return "".join(c for c in unicodedata.normalize("NFKD", value) if not unicodedata.combining(c))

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

def ogdb_rows(path):
    with zipfile.ZipFile(path) as archive:
        with archive.open("ogdb-time.csv") as raw:
            return list(csv.DictReader(io.TextIOWrapper(raw,encoding="utf-8-sig"),delimiter=";"))

def read_og_details(path):
    details = {}
    with zipfile.ZipFile(path) as archive, archive.open("ogdb-pg-dump") as raw:
        header = None
        for line in raw:
            if header is None:
                if line.startswith(b"COPY public.person ("):
                    header = line.decode().split("(",1)[1].split(")",1)[0].split(", ")
                continue
            if line.startswith(b"\\."):
                break
            row = dict(zip(header,line.decode("utf-8").rstrip("\r\n").split("\t")))
            details[row["slug"]] = (row["trust"], row["sex"], row["sources"] if "sources" in row else None)
    return details
