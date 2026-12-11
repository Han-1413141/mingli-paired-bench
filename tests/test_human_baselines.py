import json
import unittest
from pathlib import Path

from mingli_paired.humans import build_direct_sets, read_csv


DATA = Path(__file__).resolve().parents[1] / "data"


class HumanReferencesTest(unittest.TestCase):
    def test_full_paper_and_official_scores(self):
        editions = read_csv(DATA / "human/editions.csv")
        self.assertEqual([int(row["year"]) for row in editions], list(range(2010, 2027)))
        full = [row for row in editions if row["year"] in ("2011", "2012", "2015", "2016")]
        for col, expected in (("champion_raw_reference", 54), ("questions", 100),
                              ("champion_official_score", 45), ("official_possible", 80)):
            self.assertEqual(sum(int(row[col]) for row in full), expected)
        raw = [row for row in editions if row["champion_raw_reference"]]
        self.assertEqual((len(raw), sum(int(r["questions"]) for r in raw),
                          sum(int(r["champion_raw_reference"]) for r in raw)), (13, 429, 245))
        trimmed = [r for r in editions if r["rule"] == "drop_highest_lowest" and r["champion_official_score"]]
        self.assertEqual((len(trimmed), sum(int(r["official_possible"]) for r in trimmed),
                          sum(int(r["champion_official_score"]) for r in trimmed)), (11, 315, 183))

    def test_direct_sets(self):
        result = build_direct_sets(DATA)
        self.assertEqual(result, json.loads((DATA / "human/direct_sets.json").read_bytes()))
        bazi, ziwei = (result["sets"][name] for name in ("bazi", "ziwei"))
        self.assertEqual((bazi["reference_hits"], len(set(bazi["item_ids"]))), (46, 80))
        self.assertEqual((ziwei["reference_hits"], len(set(ziwei["item_ids"]))), (25, 45))
        self.assertTrue(set(bazi["item_ids"]).isdisjoint(ziwei["item_ids"]))
        for a, b in zip(bazi["by_year"], ziwei["by_year"]):
            self.assertEqual((a["year"], a["reference_entry_id"]), (b["year"], b["reference_entry_id"]))
        scores = {r["entry_id"]: r["hits"] for r in ziwei["by_year"][1]["entrants"]}
        self.assertGreater(scores["2023-R04"], scores["2023-R01"])
        self.assertEqual(ziwei["by_year"][1]["reference_entry_id"], "2023-R01")

    def test_sources(self):
        editions = read_csv(DATA / "human/editions.csv")
        sources = {s["source_id"]: s for s in json.loads((DATA / "human/sources.json").read_bytes())}
        for row in editions:
            for key in ("source_id", "method_source_id"):
                entry = sources[row[key]]
                self.assertRegex(entry["sha256"], r"^[a-f0-9]{64}$")
                self.assertTrue(entry["url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
