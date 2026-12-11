"""Build the two question sets for which champion scores exist at case level."""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def build_direct_sets(data: Path) -> dict:
    """Join case scores to all questions in the same official group and edition."""
    items = [json.loads(line) for line in
             (data / "indices/items.jsonl").read_text(encoding="utf-8").splitlines()]
    groups = defaultdict(list)
    for item in items:
        groups[item["official_group"]].append(item)

    editions = {int(row["year"]): row for row in read_csv(data / "human/editions.csv")}
    entrants = defaultdict(dict)
    for row in read_csv(data / "human/case_scores.csv"):
        year = int(row["year"])
        group = row["official_group"]
        members = groups.get(group)
        points, count = int(row["hits"]), int(row["questions"])
        if (not members or len(members) != count or not 0 <= points <= count
                or any(item["year"] != year or item["case_id"] != row["case_id"]
                       for item in members)):
            raise ValueError(f"Invalid case membership or score at {year} {group}")
        entry = entrants[year].setdefault(row["entry_id"], {
            "rank": int(row["rank"]), "hits_by_group": {},
        })
        if entry["rank"] != int(row["rank"]) or group in entry["hits_by_group"]:
            raise ValueError(f"Duplicated group or inconsistent rank at {row['entry_id']}")
        entry["hits_by_group"][group] = points

    expected_years = {year for year, edition in editions.items()
                      if edition["champion_by_group"].lower() == "true"}
    if set(entrants) != expected_years:
        raise ValueError("Case scores do not cover the specified editions")
    result = {"schema": "mingli_paired.human_direct_sets.v1",
              "selection_rule": "highest_whole_paper_raw_among_official_champions_then_source_row",
              "sets": {}}
    for method in ("bazi", "ziwei"):
        pool = {"item_ids": [], "questions": 0, "reference_hits": 0, "by_year": []}
        for year, entries in sorted(entrants.items()):
            paper = [r for r in items if r["year"] == year]
            paper_groups = {r["official_group"] for r in paper}
            champions = [key for key, entry in entries.items() if entry["rank"] == 1]
            if len(champions) != int(editions[year]["champion_count"]):
                raise ValueError(f"Missing champion at {year}")
            for key, entry in entries.items():
                values = entry["hits_by_group"]
                if set(values) != paper_groups:
                    raise ValueError(f"Incomplete entry {key}")
                if entry["rank"] == 1:
                    trimmed = sum(values.values()) - min(values.values()) - max(values.values())
                    if trimmed != int(editions[year]["champion_official_score"]):
                        raise ValueError(f"Official score mismatch for {key}")

            reference = min(champions, key=lambda key: (-sum(entries[key]["hits_by_group"].values()), key))
            if sum(entries[reference]["hits_by_group"].values()) != int(editions[year]["champion_raw_reference"]):
                raise ValueError(f"Champion reference does not match the full paper for {year}")
            subset = [r for r in paper if r["origin_method"] == method]
            selected_groups = sorted({r["official_group"] for r in subset})
            if any(any(i["origin_method"] != method for i in groups[g]) for g in selected_groups):
                raise ValueError(f"Mixed methods in the same scoring group for {year}")
            if not subset:
                continue
            scores = {key: sum(entry["hits_by_group"][g] for g in selected_groups)
                      for key, entry in entries.items()}
            ids = [r["item_id"] for r in subset]
            year_row = {"year": year, "item_ids": ids,
                        "case_ids": sorted({r["case_id"] for r in subset}),
                        "official_groups": selected_groups, "questions": len(ids),
                        "reference_entry_id": reference, "reference_hits": scores[reference],
                        "entrants": [{"entry_id": key, "rank": entry["rank"],
                                      "hits": scores[key], "questions": len(ids)}
                                     for key, entry in sorted(entries.items())]}
            pool["by_year"].append(year_row)
            pool["item_ids"].extend(ids)
            pool["questions"] += len(ids)
            pool["reference_hits"] += scores[reference]
        result["sets"][method] = pool
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", required=True, type=Path,
                        help="Directory containing the public indices and human data")
    args = parser.parse_args()
    print(json.dumps(build_direct_sets(args.data_dir), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
