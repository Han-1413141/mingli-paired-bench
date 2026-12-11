"""Reconstruct historical contest data locally from the pinned BaziQA edition.

The source checkout and the private output may live anywhere. This module uses
the standard library and never opens a network connection. Public indices are
constructed from an allowlist, separately from the question and judge records.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import date, time
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unicodedata

SOURCE_REPO = "ChenJiangxi/BaziQA"
SOURCE_COMMIT = "f101c9cc38bbf3d3a453be5a5da0f0a6fab0b174"
TAG_COMMIT = "c62ca451ef53e1e2599f515864625e6df532c698"
# Git blob IDs for the 17 annual JSON files only.
ANNUAL_BLOBS = {'data/contest8_2021.json': '3d33f0756b8e1949ad10e27b223928d678d33da8',
 'data/contest8_2022.json': '16220fa842f1f86ef3b48bae164ac694b65cc361',
 'data/contest8_2023.json': 'a347660fcb7918be5ba2d6c2948cde5e4995d2ad',
 'data/contest8_2024.json': '82ac7f20e5b699fbe811b12ee11cfb8e86c75604',
 'data/contest8_2025.json': '10c688523b7c274c296e5211ce706e48ad1514dc',
 'data/contest8_2026.json': '157469fdb04462132852dc9ae13fc8019bcd4c31',
 'data/hkjfma_2010.json': '68ae36d6d99e74254cac1c2b3c30d77652414a68',
 'data/hkjfma_2011.json': '3406e62c32f4306705d6d0d79f850a4fa62b36d8',
 'data/hkjfma_2012.json': '972f56e6547ca373a600445bbef9e81619215e78',
 'data/hkjfma_2013.json': '2bdc18379ddf9b6da81e002e8f2fc81bb526aa19',
 'data/hkjfma_2014.json': '6114b4378c3db8a901cb944f13989862f62b49ad',
 'data/hkjfma_2015.json': '174dbfd2ce2868ec5c0f4487c23510cc4055f9c8',
 'data/hkjfma_2016.json': 'b4ba546ae19dc84e28e009f8cd0dc430aa53c9dd',
 'data/hkjfma_2017.json': 'd897bac4a0c1fefd3a95fb6c25bbd6137426644f',
 'data/hkjfma_2018.json': 'ef50df0dcf308b61b3c99a0a07031dc5b8789e15',
 'data/hkjfma_2019.json': '20e9b0a44bf7f0e5daf9007b61f1e512e36df1c1',
 'data/hkjfma_2020.json': '466f88be22db869b33fe82671285b95be1cae3cc'}
CHAMPION100_YEARS = {2011, 2012, 2015, 2016}
RAW_CHAMPION_YEARS = {2010, 2011, 2012, 2015, 2016, 2018, 2019, 2020, 2022, 2023, 2024, 2026}
METHODS = {
    None: "unspecified", "八字": "bazi", "子平八字": "bazi", "四柱八字": "bazi",
    "盲派八字": "bazi", "奇门遁甲": "qimen", "紫微斗数": "ziwei",
    "紫微斗数（紫微玄机）": "ziwei", "紫微斗数（陆斌兆派）": "ziwei",
    "紫微斗数（天盘计算）": "ziwei",
}
# Option text refers to other options by position in these four questions.
PREVIOUS_QUESTION = {(2011, 14): 13, (2015, 20): 19, (2026, 7): 6}
LOCKED_OPTION_ORDER = {(2014, 25), (2019, 39), (2023, 33), (2026, 36)}
PUBLIC_FIELDS = (
    "item_id", "case_id", "year", "question_no", "official_group", "origin_method",
    "explicit_method_cues", "general_fortune_language",
    "option_count", "option_order_locked", "answer_source", "champion100",
    "raw_champion_year", "updated_raw_champion_year", "depends_on_item_ids", "paired_issues", "source_issues", "split_cluster",
)


def require(test, message):
    if not test:
        raise ValueError(message)


def source_bytes(root: Path, relative: str, expected: str) -> bytes:
    """Test the file bytes, or use the exact Git object for a checkout with CRLF."""
    def blob_id(raw):
        return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    path = root / relative
    if path.is_file():
        raw = path.read_bytes()
        if blob_id(raw) == expected:
            return raw
    if (root / ".git").exists():
        # A partial clone must never fetch objects automatically.
        proc = subprocess.run(
            ["git", "--no-lazy-fetch", "-C", str(root), "show", f"{SOURCE_COMMIT}:{relative}"],
            capture_output=True, check=False,
        )
        if proc.returncode == 0 and blob_id(proc.stdout) == expected:
            return proc.stdout
    raise ValueError(f"{relative} is missing or differs from the pinned Git blob {expected}")


def clean_text(value):
    require(isinstance(value, str), "expected a text field")
    value = unicodedata.normalize("NFC", value).replace("\r\n", "\n").replace("\r", "\n").strip()
    require(value, "empty question or option")
    return value


# Revision 1. Codes describe words on the paper, independently of setter and key.
CUE_VERSION = "source-text-v1"
CUE_LABELS = {
    "named_ziwei": "题面明确写出紫微斗数",
    "daxian": "以大限描述命盘上的时间区间",
    "palace_stars": "宫位星曜的结构性用语",
    "ganzhi_luck_period": "以干支标出运段，或列出大运对应的干支组合",
    "unnamed_dayun": "明确写大运，但未用干支标出运段",
    "day_master_or_ten_gods": "以日主、月令、比劫或食神等分析命盘",
    "chart_branches": "原题标出命盘的干支组合或四个地支",
    "natal_clash_combination": "以原局冲合分析命盘",
}
CUE_PATTERNS = {
    "named_ziwei": r"紫微斗数",
    "daxian": r"大限",
    "palace_stars": r"宫位星曜",
    "ganzhi_luck_period": r"[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥](?:大)?运",
    "day_master_or_ten_gods": r"日主|月令|比劫|食神旺",
    "chart_branches": r"命盘干支组合|辰戌丑未之[男女]命",
    "natal_clash_combination": r"原局冲合",
}
GENERAL_WORDS = re.compile(r"流年|岁运|运势|运气|运程|财运|横财运|桃花运|"
                           r"事业运|工作运|健康运|感情运|男女运|子女运|田宅运|"
                           r"家运|行运|时运|命运|偏财")


def source_cues(item_id, stem, choices):
    # Check all choices as a group. The result exposes no choice letters or keys.
    text = " ".join([stem, *choices.values()])
    compact = re.sub(r"\s+", "", text)
    cues = {label for label, pattern in CUE_PATTERNS.items() if re.search(pattern, compact)}
    if item_id in {"Q150", "Q160"}:
        # Both stems ask about 大运. In both items the choices spell out its
        # sexagenary labels and year ranges, separated from 大运 in the stem.
        require("大运" in stem and all(re.search(r"[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]", x)
                                     for x in choices.values()), "review cross-field timing cue")
        cues.add("ganzhi_luck_period")
    if "大运" in compact and "ganzhi_luck_period" not in cues:
        cues.add("unnamed_dayun")
    return sorted(cues), bool(GENERAL_WORDS.search(text))


def normalize_for_comparison(text):
    """Ignore punctuation, character width and case only for comparing duplicates."""
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c.isalnum())


def parse_question(source):
    question = clean_text(source["question"])
    options = {}
    require(4 <= len(source["options"]) <= 5, "expected four or five options")
    for letter, option in zip("ABCDE", source["options"]):
        match = re.fullmatch(letter + r"\.\s+(.+)", clean_text(option), re.DOTALL)
        require(match, "missing or out-of-order option prefix")
        options[letter] = clean_text(match.group(1))
    normalized = [normalize_for_comparison(s) for s in options.values()]
    require(len(set(normalized)) == len(normalized), "duplicate option text")
    accepted = source.get("accepted_answers", [source["answer"]])
    require(isinstance(accepted, list) and accepted and len(set(accepted)) == len(accepted),
            "empty or duplicate accepted answers")
    require(set(accepted) <= set(options) and source["answer"] in accepted,
            "key does not match current options")
    return question, options, sorted(accepted)


def assess_birth(profile, year, case_no):
    b = profile["birth"]
    issues = []
    try:
        date(b["year"], b["month"], b["day"])
    except (TypeError, ValueError, KeyError):
        issues.append("missing_or_invalid_date")
    try:
        time(b["hour"], b["minute"])
    except (TypeError, ValueError, KeyError):
        issues.append("missing_or_invalid_time")
    if profile.get("gender") not in {"male", "female"}:
        issues.append("missing_gender")
    if not b.get("place"):
        issues.append("missing_birthplace")
    if not b.get("timezone") or not b.get("utc_offset"):
        issues.append("missing_timezone_or_offset")
    if (year, case_no) == (2019, "8"):
        # Source context explicitly identifies two women in different places.
        issues.append("two_people_one_source_profile")
    return issues


def encode(value, *, pretty=False):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2 if pretty else None,
                      separators=None if pretty else (",", ":")).encode("utf-8")


def write_bytes(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and path.read_bytes() == data:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as target:
        target.write(data)
        temporary = Path(target.name)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def write_json(path, value):
    write_bytes(path, encode(value, pretty=True) + b"\n")


def write_jsonl(path, records):
    write_bytes(path, b"".join(encode(record) + b"\n" for record in records))


def mark_clusters(cases):
    """Keep the two parts of an official case or the same birth date in one fold."""
    roots = {c["case_id"]: c["case_id"] for c in cases}
    def find(case_id):
        while case_id != roots[case_id]:
            case_id = roots[case_id]
        return case_id
    buckets, birth_ids = {}, {}
    for case in cases:
        cid = case["case_id"]
        b = case["profile"]["birth"]
        birthdate = tuple(b.get(k) for k in ("year", "month", "day"))
        birth_key = (case["profile"]["gender"], *birthdate,
                     *(b.get(k) for k in ("hour", "minute", "place", "timezone", "utc_offset")))
        # Missing or aggregate birth information must not identify another person.
        if case["paired_issues"]:
            birth_key = (cid,)
        case["birth_cluster"] = birth_ids.setdefault(birth_key, cid)
        split_keys = [("group", case["official_group"])]
        if all(v is not None for v in birthdate):
            split_keys.append(("day", *birthdate))
        for key in split_keys:
            other = buckets.setdefault(key, cid)
            left, right = sorted((find(other), find(cid)))
            roots[right] = left
    for case in cases:
        case["split_cluster"] = find(case["case_id"])


def compile_bank(source):
    cases, items, keys = [], [], []
    known_ids = set()
    text_matches = defaultdict(list)
    for path, blob in sorted(ANNUAL_BLOBS.items(), key=lambda kv: kv[0][-9:]):
        meta, *people = json.loads(source_bytes(source, path, blob))
        year = int(meta["current_year"])
        require(path.endswith(f"{year}.json"), "header year does not match filename")
        numbers = []
        for person in people:
            case_id = f"C{len(cases)+1:03}"
            case_no = person["case_no"]
            group_match = re.fullmatch(r"([1-9]\d*)[ab]?", case_no)
            require(group_match, "unrecognized official case group")
            method = person["setter"]["method"]
            require(method in METHODS, f"unknown method label in {path}")
            shared = dict(case_id=case_id, year=year, official_group=f"{year}-G{group_match[1]}",
                          origin_method=METHODS[method])
            profile = person["profile"]
            issues = assess_birth(profile, year, case_no)
            case = dict(**shared, profile=profile, context=person["context"], notes=person["notes"],
                        source_case_no=case_no, source_person_id=person["person_id"],
                        source_file=path, source_blob=blob, source_method_label=method,
                        question_provenance=meta["sources"]["questions"], paired_issues=issues)
            cases.append(case)
            for q in person["questions"]:
                qno = q["question_no"]
                require(q["question_id"] not in known_ids, "duplicate upstream question ID")
                known_ids.add(q["question_id"])
                numbers.append(qno)
                item_id = f"Q{len(items)+1:03}"
                stem, choices, accepted = parse_question(q)
                signature = (normalize_for_comparison(stem),
                             tuple(sorted(normalize_for_comparison(v) for v in choices.values())))
                text_matches[signature].append(item_id)
                flags = ["reversed_year_interval"] if (year, qno) in {(2017, 31), (2017, 34)} else []
                cues, general = source_cues(item_id, stem, choices)
                previous_no = PREVIOUS_QUESTION.get((year, qno))
                if previous_no:
                    require(items and items[-1]["case_id"] == case_id and
                            items[-1]["question_no"] == previous_no, "missing previous question")
                previous_ids = [items[-1]["item_id"]] if previous_no else []
                item = dict(**shared, item_id=item_id, source_item_id=q["question_id"],
                            source_coordinate=f"{year}-Q{qno:02}", question_no=qno,
                            question=stem, options=choices, option_count=len(choices),
                            option_order_locked=(year, qno) in LOCKED_OPTION_ORDER,
                            answer_source=meta["answer_source"], paired_issues=issues,
                            source_issues=flags, champion100=year in CHAMPION100_YEARS,
                            raw_champion_year=year in RAW_CHAMPION_YEARS,
                            updated_raw_champion_year=year in (RAW_CHAMPION_YEARS | {2025}),
                            depends_on_item_ids=previous_ids, explicit_method_cues=cues,
                            general_fortune_language=general)
                items.append(item)
                keys.append(dict(item_id=item_id, accepted_answers=accepted,
                                 answer_source=meta["answer_source"],
                                 answer_provenance=meta["sources"]["answers"]))
        require(numbers == list(range(1, int(meta["total_questions"])+1)),
                f"missing, duplicate or unordered source question numbers in {path}")
    mark_clusters(cases)
    case_lookup = {c["case_id"]: c for c in cases}
    for item in items:
        item["split_cluster"] = case_lookup[item["case_id"]]["split_cluster"]
    same_text = [ids for ids in text_matches.values() if len(ids) > 1]
    by_item = {i["item_id"]: i for i in items}
    for ids in same_text:
        clusters = [case_lookup[by_item[i]["case_id"]]["birth_cluster"] for i in ids]
        require(len(set(clusters)) == len(ids), "repeated text for the same birth record needs review")
    return cases, items, keys, same_text


def quality_subset(items, cases_by_id, *, exact_clock):
    """Retain only publishable question IDs whose same-case prerequisites survive."""
    selected = []
    available = defaultdict(set)
    missing_context = {}
    candidates = 0
    for row in items:  # The source order was checked in compile_bank.
        case_id = row["case_id"]
        if (row["paired_issues"] or row["source_issues"] or row["explicit_method_cues"]
                or row["answer_source"] != "official"):
            continue
        birth = cases_by_id[case_id]["profile"]["birth"]
        if exact_clock and birth["approximate"] is not False:
            continue
        candidates += 1
        missing = [qid for qid in row["depends_on_item_ids"] if qid not in available[case_id]]
        if missing:
            missing_context[row["item_id"]] = missing
            continue
        selected.append(row["item_id"])
        available[case_id].add(row["item_id"])
    counts = dict(candidates=candidates, questions=len(selected),
                  cases=sum(bool(ids) for ids in available.values()),
                  excluded_missing_prerequisite=missing_context)
    return selected, counts


def build(source, output, public_index=None):
    source, output = Path(source).resolve(), Path(output).resolve()
    project = Path(__file__).resolve().parents[2]
    if (project / "src" / "mingli_paired").is_dir():
        require(not output.is_relative_to(project), "private output must be outside this repository")
    require(not output.is_relative_to(source) and not source.is_relative_to(output),
            "private output and source must not contain each other")
    if public_index is not None:
        public_index = Path(public_index).resolve()
        require(not output.is_relative_to(public_index) and not public_index.is_relative_to(output)
                and not public_index.is_relative_to(source), "source, private and public output must be separate")
    cases, items, keys, same_text = compile_bank(source)
    require(len(cases) == 117 and len(items) == len(keys) == 555, "unexpected pinned bank size")
    lookup = {c["case_id"]: c for c in cases}
    def ids(predicate):
        return [r["item_id"] for r in items if predicate(r)]
    subsets = dict(
        all555=ids(lambda r: True), champion100=ids(lambda r: r["champion100"]),
        raw_champion389=ids(lambda r: r["raw_champion_year"]),
        raw_champion429=ids(lambda r: r["updated_raw_champion_year"]),
        native_bazi=ids(lambda r: r["origin_method"] == "bazi"),
        native_ziwei=ids(lambda r: r["origin_method"] == "ziwei"),
        native_qimen=ids(lambda r: r["origin_method"] == "qimen"),
        native_unspecified=ids(lambda r: r["origin_method"] == "unspecified"),
        paired_strict=ids(lambda r: not r["paired_issues"]),
        paired_strict_exact_clock=ids(lambda r: not r["paired_issues"]
                                      and lookup[r["case_id"]]["profile"]["birth"]["approximate"] is False),
        paired_strict_without_known_text_error=ids(lambda r: not r["paired_issues"] and not r["source_issues"]),
        original_without_known_text_error=ids(lambda r: not r["source_issues"]),
    )
    for role in ("bazi", "ziwei"):
        subsets[f"native_{role}_paired_strict"] = ids(lambda r: not r["paired_issues"] and r["origin_method"] == role)
    for group in ("all555", "champion100", "native_bazi", "native_ziwei", "paired_strict",
                  "native_bazi_paired_strict", "native_ziwei_paired_strict"):
        membership = set(subsets[group])
        subsets[f"{group}_without_explicit_method_cues"] = ids(
            lambda r: r["item_id"] in membership and not r["explicit_method_cues"])
    quality = {}
    for name, exact_clock in (("paired_quality", False), ("paired_quality_exact_clock", True)):
        subsets[name], quality[name] = quality_subset(items, lookup, exact_clock=exact_clock)
    cue_index = dict(version=CUE_VERSION, categories=CUE_LABELS,
                     items_by_category={label: ids(lambda r: label in r["explicit_method_cues"])
                                        for label in CUE_LABELS},
                     general_language_only=ids(lambda r: r["general_fortune_language"] and
                                               not r["explicit_method_cues"]))
    public_rows = [{**{k: r[k] for k in PUBLIC_FIELDS}, "source_coordinate": r["source_coordinate"]}
                   for r in items]
    summary = dict(method_cues_version=CUE_VERSION, source_repository=SOURCE_REPO, source_commit=SOURCE_COMMIT,
                   records=len(items), cases=len(cases), official_groups=len({c["official_group"] for c in cases}),
                   split_clusters=len({c["split_cluster"] for c in cases}),
                   subset_counts={k: len(v) for k,v in subsets.items()},
                   quality_subsets=quality,
                   options=dict(sorted(Counter(r["option_count"] for r in items).items())),
                   answer_sources=dict(sorted(Counter(r["answer_source"] for r in keys).items())),
                   accepted_answer_count=dict(sorted(Counter(len(r["accepted_answers"]) for r in keys).items())),
                   paired_exclusions=dict(sorted(Counter(flag for r in items for flag in r["paired_issues"]).items())),
                   option_order_locked=ids(lambda r: r["option_order_locked"]),
                   known_reversed_year_intervals=ids(lambda r: "reversed_year_interval" in r["source_issues"]),
                   same_normalized_text_different_birth=same_text,
                   duplicate_source_ids=0, duplicates_removed=0)
    for name, records in (("cases", cases), ("items", items), ("keys", keys)):
        write_jsonl(output / f"{name}.jsonl", records)
    write_json(output / "subsets.json", subsets)
    write_json(output / "summary.json", summary)
    write_json(output / "method_cues_v1.json", cue_index)
    if public_index:
        write_json(public_index / "method_cues_v1.json", cue_index)
        lock = dict(repository=SOURCE_REPO, commit=SOURCE_COMMIT, tag="v2.3.0",
                    tag_commit=TAG_COMMIT, git_blobs=ANNUAL_BLOBS)
        write_json(public_index / "source_lock.json", lock)
        write_json(public_index / "subsets.json", subsets)
        write_json(public_index / "summary.json", summary)
        write_jsonl(public_index / "items.jsonl", public_rows)
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", "--upstream", required=True, type=Path,
                        help="BaziQA checkout or a directory containing the pinned data/ files")
    parser.add_argument("--output", "--out", required=True, type=Path, help="private local output directory")
    parser.add_argument("--public-index", type=Path, help="optional separate directory for public metadata")
    args = parser.parse_args(argv)
    summary = build(args.source, args.output, args.public_index)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
