"""Reconstruct the separate knowledge bank from local source captures (no network)."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
from html import unescape
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mingli_paired.atlas_build import write
from mingli_paired.atlas_knowledge import SOURCES, STEMS, make_bank, normalize, select
from mingli_paired.atlas_methods import check
from mingli_paired.views import canonical_hash, read_json


def source_files(root):
    records = {}
    for key, (title, url, kind) in SOURCES.items():
        meta = read_json(root / f"{key}.json")
        raw = (root / f"{key}.html").read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        check(meta["key"] == key and digest == meta["sha256"] and len(raw) == meta["bytes"],
              f"Corrupted capture for {key}")
        if "oldid=" in url:
            revision = re.search(rb'"wgRevisionId":(\d+)', raw)
            check(revision and revision[1].decode() == url.split("oldid=")[1]
                  and meta["url"].startswith("https://zh.wikisource.org/wiki/"),
                  f"Unexpected edition for {key}")
        else:
            check(meta["url"] == url, f"Unexpected source for {key}")
        if key in ("smith-pdf", "indiatxt"):
            check(raw.startswith(b"%PDF-"), f"Not a PDF for {key}")
        records[key] = dict(title=title, url=url, kind=kind, sha256=digest, bytes=len(raw),
                            retrieved_utc=meta["retrieved_utc"])
    return records


def plain(html):
    return re.sub(r"\s+", "", unescape(re.sub("<[^>]+>", "", html)))


def parse_hko(html):
    tables = re.findall(r"<table\b[^>]*>(.*?)</table>", html, re.I | re.S)
    check(len(tables) == 8, "Hong Kong Observatory page layout changed")
    result = {}
    for key, index, branches in [("month", 6, "寅卯辰巳午未申酉戌亥子丑"), ("hour", 7, "子丑寅卯辰巳午未申酉戌亥")]:
        grid = [[plain(x) for x in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", row, re.I | re.S)]
                for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", tables[index], re.I | re.S)]
        check(len(grid) == 7 and len(grid[1]) == 12
              and "".join(cell[:1] for cell in grid[1]) == branches, f"Unexpected {key} order")
        pairs = {}
        for row in grid[2:]:
            pair = row[0].replace("或", "")
            check(len(row) == 13 and len(pair) == 2 and pair not in pairs, "Invalid Observatory row")
            pairs[pair] = "".join(row[1:])
        result[key] = pairs
    return result


def verify_ten_gods(root, bank):
    original = plain((root / "zzt.html").read_text("utf8"))
    control = plain((root / "smth05.html").read_text("utf8"))
    check("正官者乃甲見辛乙見庚" in control, "Second source for the two official-star examples changed")
    cases = [r for r in bank if r["rule"] == "ten_relations"]
    check(len(cases) == 20, "Unexpected number of ten-god exercises")
    for i, stem in enumerate("甲乙"):
        source_lines = original.split(f"以{stem}为例", 1)[1]
        entries = re.findall(r"见([甲乙丙丁戊己庚辛壬癸])：为([^。]+)", source_lines)[:10]
        check("".join(x[0] for x in entries) == STEMS, "Missing source lines")
        for (_, text), item in zip(entries, cases[i * 10:(i + 1) * 10], strict=True):
            witness = normalize(text)
            check(any(normalize(v) in witness for v in item["accepted"]),
                  f"Edition conflict for {item['item_id']}")
            if "倒食" in item["accepted"]:
                check("倒食" in witness, f"Missing synonym for {item['item_id']}")


def build(evidence):
    sources = source_files(evidence)
    tables = parse_hko((evidence / "hko.html").read_text("utf8"))
    bank = make_bank(tables)
    verify_ten_gods(evidence, bank)
    ziwei = plain((evidence / "ziweiv2.html").read_text("utf8"))
    check("壬梁紫府武宿是" in ziwei and "安身命例" in ziwei, "Unexpected Ziwei transcription")
    check("胃昴畢酉趙" in plain((evidence / "xingxue01.html").read_text("utf8")),
          "Unexpected seven-luminaries transcription")
    counts = {}
    for split in ("all", "dev", "test"):
        subset = select(bank, split)
        counts[split] = dict(items=len(subset), by_topic=dict(Counter(r["topic"] for r in subset)),
                             by_rule=dict(Counter(r["rule"] for r in subset)),
                             sha256=canonical_hash(subset))
    check(not (counts["dev"]["by_rule"].keys() & counts["test"]["by_rule"].keys()), "Leaked rule family")
    return tables, dict(version=2, track="knowledge", bank_sha256=canonical_hash(bank),
                        tables_sha256=canonical_hash(tables), counts=counts, sources=sources)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--evidence", type=Path, required=True)
    cli.add_argument("--out", required=True, type=Path)
    args = cli.parse_args()
    tables, manifest = build(args.evidence)
    args.out.mkdir(parents=True, exist_ok=False)
    write(args.out / "hko-tables.json", tables)
    write(args.out / "manifest.json", manifest)
    print(json.dumps({key: value["items"] for key, value in manifest["counts"].items()}))


if __name__ == "__main__":
    main()
