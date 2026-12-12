"""Fetch cited public documents into a private directory, or inspect a local archive."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mingli_paired.atlas_build import DATA, LOCK, verify, write
from mingli_paired.atlas_india import ROOT_URL
from mingli_paired.atlas_methods import check
from mingli_paired.views import read_rows, read_json


def catalog():
    verify(DATA, read_json(LOCK)["india"])
    root = DATA/"atlas/india"
    meta = read_json(root/"summary.json")
    yield "sageindex", meta["directory"]
    yield "sagehall", meta["hall"]
    for entry in read_rows(root/"rounds.jsonl"):
        n = entry["number"]
        refs = entry["sources"]
        yield "sage"+str(n), refs["en"]
        if "hi" in refs:
            yield "sage"+str(n)+"hi", refs["hi"]
        for side in (1, 2):
            yield f"sagediagram-{n}-{side}", refs["diagram_"+str(side)]


def read_or_fetch(root, name, ref, offline):
    url = ref["url"]
    check(url.startswith(ROOT_URL) and urlsplit(url).hostname == "www.astrosage.com", "Unregistered source")
    body = root/(name+".html")
    receipt = root/(name+".json")
    if not body.exists() and not receipt.exists():
        if offline:
            return "missing"
        time.sleep(1)
        req = Request(url, headers={"User-Agent": "MingliPairedBench/0.2 academic source verification"})
        with urlopen(req, timeout=35) as res:
            check(res.status == 200 and res.url.startswith(ROOT_URL), "Unexpected source response")
            data = res.read(5*1024*1024 + 1)
        check(1100 < len(data) <= 5*1024*1024, "Unexpected response size")
        with body.open("xb") as file:
            file.write(data)
        write(receipt, dict(key=name, requested_url=url, url=res.url, bytes=len(data),
                            sha256=hashlib.sha256(data).hexdigest(),
                            retrieved_utc=datetime.now(timezone.utc).isoformat()))
    check(body.is_file() and receipt.is_file(), f"Partial archive: {name}")
    record = read_json(receipt)
    data = body.read_bytes()
    check(record["url"] == url and record["bytes"] == len(data) and
          hashlib.sha256(data).hexdigest() == record["sha256"], f"Changed archive: {name}")
    if ref["sha256"] == record["sha256"]:
        return "original"
    return "changed_image" if name.startswith("sagediagram-") else "changed_page"


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--offline", action="store_true")
    args=parser.parse_args()
    check(not args.out.resolve().is_relative_to(DATA.parent.resolve()), "Use a private archive outside this repo")
    args.out.mkdir(exist_ok=True, parents=True)
    counts = Counter()
    for name, ref in catalog():
        status = read_or_fetch(args.out, name, ref, args.offline)
        counts[status] += 1
        if status != "original":
            print(name, status)
    print(json.dumps(dict(counts), sort_keys=True))
    check(not counts["missing"] and not counts["changed_image"], "Incomplete or changed chart sources")
    if counts["changed_page"]:
        print("Page bytes differ. The constructor will verify extracted fields before releasing any form.")
