"""Compare actual answers only on the score units published by the contest."""
from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
from fractions import Fraction

from .atlas_build import DATA, indexed
from .atlas_methods import check
from .humans import build_direct_sets, read_csv
from .views import canonical_hash, read_json, read_rows, unique_index


@lru_cache(maxsize=1)
def contest_tables():
    items = indexed(DATA / "indices/items.jsonl")
    roster = read_csv(DATA / "human/editions.csv")
    scores = read_csv(DATA / "human/case_scores.csv")
    direct = build_direct_sets(DATA)
    check(direct == read_json(DATA / "human/direct_sets.json"), "Human reference drift")
    references = {}
    for method in direct["sets"].values():
        for row in method["by_year"]:
            key = row["year"]
            check(references.setdefault(key, row["reference_entry_id"]) == row["reference_entry_id"],
                  "Inconsistent reference entrant")
    groups = defaultdict(set)
    by_year = defaultdict(set)
    for qid, item in items.items():
        groups[item["official_group"]].add(qid)
        by_year[item["year"]].add(qid)
    champions = defaultdict(dict)
    for row in scores:
        if int(row["rank"]) == 1:
            champions[row["official_group"]][row["entry_id"]] = int(row["hits"])
    blocks = []
    for name, totals in sorted(champions.items()):
        ids = sorted(groups[name])
        year = items[ids[0]]["year"]
        entry = references[year]
        blocks.append(dict(level="group", key=name, year=year, item_ids=ids,
                           entrant=entry, hits=totals[entry], co_winner_hits=totals))
    for row in roster:
        year = int(row["year"])
        if year in references or row["champion_raw_reference"] == "":
            continue
        blocks.append(dict(level="year", key=str(year), year=year, item_ids=sorted(by_year[year]),
                           entrant=None, hits=int(row["champion_raw_reference"]), source=row["source_id"]))
    return items, blocks


def contest_reference(ids, states=None):
    """Only complete groups or complete editions. A missing model answer stays in the denominator."""
    items, blocks = contest_tables()
    requested = set(ids)
    check(len(requested) == len(ids) and requested <= items.keys(), "Invalid contest IDs")
    if states is not None:
        check(states.keys() == requested, "Responses do not match reference query")
    included = []
    selected = set()
    for block in blocks:
        members = set(block["item_ids"])
        if not members <= requested:
            continue
        check(members.isdisjoint(selected), "Double counting human results")
        selected.update(members)
        row = block.copy()
        if states is not None:
            row["model_hits"] = sum(states[q] == "correct" for q in members)
            row["model_valid"] = sum(states[q] in ("correct", "wrong") for q in members)
        included.append(row)
    hits = sum(r["hits"] for r in included)
    result = dict(requested=len(requested), comparable=len(selected), excluded=len(requested - selected),
                  champion_hits=hits, blocks=included)
    if states is not None and selected:
        correct = sum(r["model_hits"] for r in included)
        result.update(model_hits=correct, model_valid=sum(r["model_valid"] for r in included),
                      delta_accuracy=(correct - hits) / len(selected))
    return result


def choice_baseline(maps, gold):
    """Use the actual accepted set and its displayed labels, including multiple accepted answers."""
    expected = Fraction(0)
    fixed = defaultdict(int)
    available = defaultdict(int)
    for qid, mapping in maps.items():
        values = set(mapping.values())
        check(values == set(mapping) and gold[qid] <= values and gold[qid], "Invalid option map")
        expected += Fraction(len(gold[qid]), len(mapping))
        for display, original in mapping.items():
            available[display] += 1
            fixed[display] += int(original in gold[qid])
    check(maps, "No items")
    return dict(items=len(maps), uniform_expected_hits=float(expected),
                uniform_expected_accuracy=float(expected / len(maps)),
                uniform_expected_fraction=str(expected / len(maps)),
                fixed_letter_hits={k: v for k, v in sorted(fixed.items()) if available[k] == len(maps)})


def human_panel(rows, level):
    pool = [row for row in rows if "quality308" in row["scopes"]]
    ref = contest_reference([q for row in pool for q in row["items"]])
    ids = {q for block in ref["blocks"] if level == "all" or block["level"] == level
           for q in block["item_ids"]}
    included = [r for r in pool if set(r["items"]) <= ids]
    check({q for r in included for q in r["items"]} == ids, "Incomplete human panel")
    return included


def transcription_panel(rows):
    """Restrict to whole cases with aligned outcome text and birth fields in both editions."""
    base = DATA / "atlas/fate-overlap"
    report = read_json(base / "summary.json")
    alignment = read_rows(base / "alignment.jsonl")
    check(canonical_hash(alignment) == report["records_sha256"], "Fate-Bench mapping changed")
    unique_index(alignment, "item_id")
    by_case = defaultdict(list)
    for row in alignment:
        check(row["strict"] is (not row["flags"]), "Inconsistent alignment status")
        by_case[row["case_id"]].append(row)
    eligible = {cid: {r["item_id"] for r in items} for cid, items in by_case.items()
                if all(r["strict"] for r in items) and len({r["external_case"] for r in items}) == 1}
    check(set(eligible) == set(report["whole_case_subset"]["cases"]), "Aligned case list changed")
    return [r for r in rows if "quality308" in r["scopes"] and r["case_id"] in eligible
            and set(r["items"]) == eligible[r["case_id"]]]
