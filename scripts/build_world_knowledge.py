"""Reconstruct a source-grouped knowledge bank using the owner archive of public references."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mingli_paired import atlas_world as world
from mingli_paired import atlas_knowledge as kb
from mingli_paired.atlas_build import write
from mingli_paired.atlas_methods import check
from mingli_paired.views import canonical_hash, read_json


def witness(root, name):
    record = read_json(root / (name+".json"))
    path = root / (name+".html")
    with path.open("rb") as f:
        digest = hashlib.file_digest(f,"sha256").hexdigest()
    check(digest==record["sha256"] and path.stat().st_size == record["bytes"], "Source changed: "+name)
    citation, link, category = world.SOURCES[name]
    return dict(title=citation, url=link, category=category, retrieved_url=record["url"],
                sha256=digest, bytes=path.stat().st_size, retrieved=record["retrieved_utc"])


def day_table(source):
    """Read Sunday period numbers and daily five-day markers from different table columns."""
    import fitz
    days, weeks = {}, {}
    with fitz.open(stream=source.read_bytes(), filetype="pdf") as doc:
        glossary = " ".join((doc[9].get_text()+" "+doc[10].get_text()).split())
        for i, name in enumerate(world.WUKU,1):
            check(f"{i}. {name}" in glossary, f"Wrong Wuku transcription: {name}")
        for month in range(1,9):
            page = doc[15+month]
            words = page.get_text("words")
            check(any(w[4] == "Wuku" and 300 < w[0] < 308 for w in words), "Almanac column moved")
            for w in words:
                if w[4] not in world.PASARAN or not (74 < w[0] < 86 and w[1] > 120):
                    continue
                row = [x for x in words if abs(x[1]-w[1]) < 3]
                numbers = [int(x[4]) for x in row if x[0]<40 and x[4].isdigit()]
                check(len(numbers)==1, f"Unidentified civil day on {month}")
                moment = date(2024,month,numbers[0])
                check(moment not in days, "Duplicated day")
                days[moment] = w[4]
                if moment.weekday() == 6:
                    names = [int(x[4]) for x in row if 301<x[0]<320 and x[4].isdigit()]
                    check(len(names)==1 and any(u[4]=="Minggu" for u in row), "Bad Sunday boundary")
                    weeks[moment] = names[0]
    check(len(days)==244, f"Incomplete daily rows: {len(days)}")
    first = date(2024,1,7)
    output = []
    for idx in range(30):
        sunday = first + timedelta(weeks=idx)
        day = sunday + timedelta(days=idx % 7)
        output.append(dict(date=day.isoformat(), pasaran=days[day], wuku=weeks[sunday],
                           start=sunday.isoformat(), period_page=16+sunday.month, date_page=16+day.month))
    return output


def build(root):
    witnesses = {k:witness(root,k) for k in world.SOURCES}
    tables = day_table(root/"bmkg.html")
    bank = world.make_bank(tables)
    first_bank = kb.make_bank(read_json(kb.KB/"hko-tables.json"))
    check(not {r["task"] for r in bank}.intersection(r["task"] for r in first_bank), "Repeated earlier question")
    counts = {}
    for split in ("all","dev","test"):
        rows = world.select(bank,split)
        counts[split] = dict(items=len(rows), by_topic=dict(Counter(r["topic"] for r in rows)),
                             by_rule=dict(Counter(r["rule"] for r in rows)),
                             by_source=dict(Counter(r["source"] for r in rows)),
                             by_task=dict(Counter(r["mode"] for r in rows)), sha256=canonical_hash(rows))
    for group in ("by_topic","by_rule","by_source"):
        check(counts["dev"][group].keys().isdisjoint(counts["test"][group].keys()), "Split overlap")
    return tables, dict(track="knowledge-world", version=2, bank_sha256=canonical_hash(bank), counts=counts,
                        sources=witnesses, published_tables_sha256=canonical_hash(tables))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args=parser.parse_args()
    tables, manifest=build(args.evidence)
    args.out.mkdir(parents=True,exist_ok=False)
    write(args.out/"bmkg-days.json", tables)
    write(args.out/"manifest.json",manifest)
    print({k:v["items"] for k,v in manifest["counts"].items()})
