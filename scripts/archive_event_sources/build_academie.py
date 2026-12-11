"""Cache the official 40 historical French Academy seat rosters and matched biographies."""
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse, parse_qs
import hashlib
import json
import re
import sys
import unicodedata

import requests
from bs4 import BeautifulSoup

import os
from ogd import ogdb_rows, read_og_details, city

HERE = Path(os.environ["MINGLI_EVENTS_OUTPUT"])
SOURCE = Path(os.environ["MINGLI_EVENTS_SOURCES"])
GLOBAL = Path(os.environ["MINGLI_GLOBAL_DECEASED"])


BASE = "https://www.academie-francaise.fr"
ROSTER = BASE + "/les-immortels/les-quarante-aujourdhui?fauteuil={}"
CACHE = SOURCE / "academie-cache"
CACHE.mkdir(exist_ok=True)

def fetch(entry):
    url, path = entry
    if not path.exists():
        response = requests.get(url, timeout=(8, 24))
        response.raise_for_status()
        response.encoding = "utf-8"
        if "Académie française" not in response.text:
            raise ValueError(f"Unexpected content {url}")
        path.write_bytes(response.content)
    return BeautifulSoup(path.read_bytes(),"lxml")

def norm(text):
    text = unicodedata.normalize("NFKD", text.casefold().replace("œ","oe").replace("æ","ae"))
    return "".join(c for c in text if c.isascii() and c.isalpha())

def head(text):
    return norm(text.strip().split()[0]) if text.strip() else ""

def seat(n):
    url=ROSTER.format(n)
    path=CACHE / f"seat-{n}.html"
    soup=fetch((url,path))
    rows=[]
    for link in soup.select("a.node-immortal"):
        query=parse_qs(urlparse(link["href"]).query)
        if query.get("fauteuil") != [str(n)]: raise ValueError(f"Seat mismatch {url}")
        election = query.get("election",[""])[0]
        rows.append(dict(full_name=link.select_one(".title").get_text(" ",strip=True),
                         event_date=election, seat=n, roster_url=url, path=link["href"].split("?")[0]))
    if not rows: raise ValueError(f"Empty seat {url}")
    return rows

def batches(fun, entries):
    output=[]
    errors=[]
    with ThreadPoolExecutor(4) as group:
        for arg, future in [(arg,group.submit(fun,arg)) for arg in entries]:
            try: output.append(future.result())
            except (OSError,ValueError) as exc: errors.append((arg,repr(exc)))
    if errors:
        raise RuntimeError(f"Incomplete roster/profile input: {errors}")
    return output

def get_match_candidates():
    timed=ogdb_rows(GLOBAL / "sources/ogdb-time.csv.zip")
    roster=[r for rows in batches(seat,range(1,41)) for r in rows]
    print("Fetched all seat entries",len(roster),flush=True)
    names=defaultdict(list)
    for og in timed:
        if og["FNAME"] and og["GNAME"] and all(og.get(f) for f in ("DATE","DATE-UT","LG","LAT","GEOID")):
            names[norm(og["GNAME"]+og["FNAME"])].append(og)
            first_key=head(og["GNAME"])+norm(og["FNAME"])
            if first_key!=norm(og["GNAME"]+og["FNAME"]):
                names[first_key].append(og)
    matched=[(r,og) for r in roster for og in names.get(norm(r["full_name"]),[]) if re.fullmatch(r"\d{1,2}-\d{1,2}-\d{4}",r["event_date"])]
    print("Candidate paired entries",len(matched),flush=True)
    by_path={r["path"]:r for r,og in matched}
    def profile(path):
        return fetch((BASE + path,CACHE / (path.rsplit("/",1)[1]+".html")))
    batches(profile, by_path)
    return matched

if __name__=="__main__":
    pairs=get_match_candidates()
    (HERE/"academie-candidates.private.json").write_text(json.dumps(pairs,ensure_ascii=False),encoding="utf-8")
