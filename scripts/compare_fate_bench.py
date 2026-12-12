"""Audit contest coordinates against the separate Fate-Bench transcription."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import html
from importlib.metadata import version
import json
from pathlib import Path
import re
import sys
import unicodedata

from opencc import OpenCC

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mingli_paired.atlas_build import DATA, LOCK, verify, write
from mingli_paired.atlas_eval import read_strict
from mingli_paired.atlas_methods import check
from mingli_paired.views import canonical_hash, read_rows, unique_index

BLOB = "a15b75f70be402536b81f5dc03d559d5c9883ce1"
CAPTURES = {
    "shunshi-tasks": "ca3ced96b82cd183f317b1a08ea92e42ee55b9a83e2d75d542434ec66c96f322",
    "shunshi-control": "3bbbeb40f794c5062f806f457257609629245548f726b6467930cb421456bb43",
    "hk-repost18": "156d38497d384ccba6d7d829510baaf200738b3668a1ad84d391c121a8789bc4",
    "hk-repost24": "e0df819e5820c744b8feaceb1fceddd5efc3e78ed8ba0e7cb4a945a099c824bd",
    "hk-paper24": "824b8b35de4a74769410114cd66bb109783b42e42798dc358f9f5ce438e9add1",
    "hk24-award": "49fde89df7656d805236fb6bee632ef2b9dbfb635687fb27c56a3374eaa196e0",
    "award-2022": "387ced39fcd9d9481dee61d20db81258690a3f06697a5c9010f751b31c1003c1",
}
CONVERT = OpenCC("t2s")


def normalize(text):
    return re.sub(r"[\s\W_]+", "", CONVERT.convert(unicodedata.normalize("NFKC", text)).lower())


def coordinate(record):
    year = record["year"]
    if record["source"] == "hkjfma":
        match = re.fullmatch(r"hkjfma_(\d{4})_(\d{2})", record["id"])
        check(match and int(match[1]) == year, "Wrong edition")
        number = int(match[2])
        # In 2010 the displayed number restarts at one in each case.
        printed = (number - 1) % 3 + 1 if year == 2010 else number
        check(printed == record["question_number"], "Question numbering drift")
    else:
        check(record["source"] == "minglibench" and 2022 <= year <= 2025, "Unexpected source")
        overall = record["question_number"]
        check(record["id"] == f"mlb_ftb_{overall:04d}", "MingLi-Bench numbering drift")
        number = overall - 40 * (year - 2022)
        check(1 <= number <= 40, "Wrong year offset")
    return f"{year}-Q{number:02d}"


def check_sources(root):
    records = {}
    for key, sha in CAPTURES.items():
        f = root / (key + ".html")
        raw = f.read_bytes()
        info = read_strict(f.with_suffix(".json"))
        check(sha == hashlib.sha256(raw).hexdigest() == info["sha256"], f"Capture drift: {key}")
        if key == "shunshi-tasks":
            git_blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
            check(git_blob == BLOB, "Mismatched Git blob")
        records[key] = {k: info[k] for k in ("url", "sha256", "bytes", "retrieved_utc")}
    for key, pattern in [
        ("hk-repost18", "1940年10月13日未时.*?Q21.*?出身家庭"),
        ("hk-repost24", "命例四.*?女公曆1983-10-28.*?Q16命主有多重婚姻.*?Q17第一段婚姻"),
    ]:
        raw = (root / (key + ".html")).read_text("utf8")
        text = "".join(html.unescape(re.sub("<[^>]+>", " ", raw)).split())
        check(re.search(pattern, text), f"Cannot confirm {key} placement")
    return records


def compare(ours, reference, birth, key):
    other = reference["birth_info"]
    local = birth["birth"]
    flags = []
    if not other.get("year"):
        flags.append("missing_birth")
    else:
        if any(local.get(k) != other.get(k) for k in ("year", "month", "day")):
            flags.append("birth_date")
        if other.get("gender") != {"male": "男", "female": "女"}[birth["gender"]]:
            flags.append("gender")
        if not other.get("shichen") or local.get("hour") is None:
            flags.append("unknown_hour")
        elif "子丑寅卯辰巳午未申酉戌亥"[(local["hour"] + 1) // 2 % 12] != other["shichen"][0]:
            flags.append("hour_branch")
    choices = {v["letter"].upper(): v["text"] for v in reference["options"]}
    check(len(choices) == len(reference["options"]) and choices.keys() == ours["options"].keys(),
          "Option labels or count differ")
    if normalize(reference["question"]) != normalize(ours["question"]):
        flags.append("question_text")
    mismatches = [a for a, text in choices.items() if normalize(text) != normalize(ours["options"][a])]
    if mismatches:
        flags.append("option_text")
    if reference["answer"].upper() not in key["accepted_answers"]:
        flags.append("answer_letter")
    return dict(item_id=ours["item_id"], source_coordinate=ours["source_coordinate"],
                case_id=ours["case_id"], external_id=reference["id"], external_case=reference["case_id"],
                flags=flags, differing_options=mismatches, strict=not flags)


def build(root, evidence):
    check(version("opencc-python-reimplemented") == "0.1.7", "Use the locked OpenCC conversion")
    sources = check_sources(evidence)
    verify(root, read_strict(LOCK)["base"])
    items = unique_index(read_rows(root / "items.jsonl"), "source_coordinate")
    cases = unique_index(read_rows(root / "cases.jsonl"), "case_id")
    keys = unique_index(read_rows(root / "keys.jsonl"), "item_id")
    external = read_strict(evidence / "shunshi-tasks.html")
    unique_index(external, "id")
    records = []
    for reference in external:
        ours = items[coordinate(reference)]
        row = compare(ours, reference, cases[ours["case_id"]]["profile"], keys[ours["item_id"]])
        records.append(row)
    records.sort(key=lambda row: row["item_id"])
    unique_index(records, "item_id")
    by_year, by_case = defaultdict(list), defaultdict(list)
    for row in records:
        by_case[row["case_id"]].append(row)
        by_year[row["source_coordinate"][:4]].append(row)
    check(len(records) == 335 and len(by_year) == 11 and len(by_case) == 71, "Scope changed")
    # The original handwriting explicitly labels each row by case. This resolves
    # the ambiguous transition from question 15 to 16 even without the old form.
    official_rows = "BBDCC DCDCA BABAC BAADA BACBB BABDB CDDDD BCADC".split()
    for case_number, official in enumerate(official_rows, 1):
        block = by_year["2024"][5 * (case_number - 1):5 * case_number]
        check(len(block) == 5 and {r["case_id"] for r in block} == {f"C{93 + case_number:03d}"},
              "Misplaced item in the official 2024 grid")
        check(all(keys[r["item_id"]]["accepted_answers"] == [letter]
                  for r, letter in zip(block, official, strict=True)), "2024 answer sheet conflict")
    for year, rows in by_year.items():
        check(len(rows) == sum(str(r["year"]) == year for r in items.values()), "Incomplete edition")
    comparable = [cid for cid, rows in by_case.items() if all(r["strict"] for r in rows)
                  and len({r["external_case"] for r in rows}) == 1]
    joined = [r for r in records if r["case_id"] in comparable]
    report = dict(schema="fate-overlap/1", git_blob=BLOB, opencc="opencc-python-reimplemented==0.1.7",
                  items=len(records), cases=len(by_case), editions=len(by_year),
                  flags=dict(Counter(k for r in records for k in r["flags"])),
                  accepted_letter=sum("answer_letter" not in r["flags"] for r in records),
                  aligned_text_and_birth=sum(r["strict"] for r in records),
                  whole_case_subset=dict(cases=comparable, items=len(joined)),
                  contested={cid: [r["item_id"] for r in rows
                                   if "birth_date" in r["flags"] or "missing_birth" in r["flags"]]
                             for cid, rows in by_case.items()
                             if any("birth_date" in r["flags"] or "missing_birth" in r["flags"] for r in rows)},
                  reference_2022=dict(champion_raw=19, champion_trimmed=16, highest_published_raw=21,
                                      highest_raw_trimmed=15, highest_raw_rank=2),
                  records_sha256=canonical_hash(records), sources=sources)
    return records, report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--evidence", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    records, report = build(args.root, args.evidence)
    args.out.mkdir(parents=True, exist_ok=False)
    write(args.out / "alignment.jsonl", records, lines=True)
    write(args.out / "summary.json", report)
    print(json.dumps({k: report[k] for k in ["flags", "accepted_letter", "aligned_text_and_birth",
                                             "whole_case_subset", "contested"]}, ensure_ascii=False))
