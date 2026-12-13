"""Offline checks of the public catalog plus exact-input tests on the pinned source CI job."""
import copy
import os
from pathlib import Path
import tempfile
import unittest

from mingli_paired import china_time as ct
from mingli_paired import scoring, source_charts


class ReviewedPapers(unittest.TestCase):
    def test_disjoint_papers_and_anchored_subset(self):
        book = ct.registry()
        self.assertEqual((book["original_questions"], book["eligible"]), (716, 289))
        self.assertEqual({k: len(x["item_ids"]) for k, x in book["papers"].items()},
                         {"main": 94, "recorded": 35, "secondary": 77, "timing": 26})
        self.assertEqual(len(book["source_charts"]["item_ids"]), 83)
        active = {q for spec in book["papers"].values() for q in spec["item_ids"]}
        self.assertFalse(active & {"Q016", "Q018", "Q023", "Q055", "Q108", "Q191", "Q194",
                                  "Q420", "Q428", "Q429", "Q477", "Q484", "Q522"})
        self.assertTrue(set(ct.NEUTRAL_STEMS) | set(ct.NEUTRAL_OPTIONS) <=
                        set(book["papers"]["timing"]["item_ids"]))

    def test_source_response_types(self):
        self.assertTrue(source_charts.correct({"format": "position", "accepted": [1]}, 1))
        self.assertFalse(source_charts.correct({"format": "position", "accepted": [1]}, True))
        example = {"format": "fields", "fields": {"one": "a", "two": "b"}}
        self.assertFalse(source_charts.correct(example, {"one": "a"}))
        self.assertTrue(source_charts.correct(example, example["fields"]))

    @unittest.skipUnless(os.environ.get("MINGLI_LOCAL_DATA"), "requires locally reconstructed questions")
    def test_local_papers(self):
        root = Path(os.environ["MINGLI_LOCAL_DATA"])
        book = ct.registry()
        for paper, spec in book["papers"].items():
            cases, items, keys = ct.selected(root, paper, book)
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / "bundle"
                n = ct.render(out, paper, cases, items, keys, root / "charts", spec)
                forms = [scoring.load_form(out / t / "form.json") for t in ("bazi", "ziwei")]
                self.assertEqual(forms[0]["items"], forms[1]["items"])
                self.assertEqual(forms[0]["ordered_questions_sha256"], forms[1]["ordered_questions_sha256"])
                self.assertNotEqual(forms[0]["form_id"], forms[1]["form_id"])
                for qid in spec["item_ids"]:
                    a, b = [ct.read_json(out / t / "packets" / (qid + ".json")) for t in ("bazi", "ziwei")]
                    self.assertEqual(ct.canonical_hash(a), forms[0]["packet_sha256"][qid])
                    self.assertIn("四柱", a.pop("命盘"))
                    self.assertIn("十二宫", b.pop("命盘"))
                    self.assertEqual(a, b)
                    self.assertFalse({"answer", "accepted_answers", "source", "case_id", "item_id"} & set(a))
                    if qid == "Q012":
                        self.assertEqual(a["各年可能的周岁范围（不含虚岁）"]["1992"], [19, 20])
                    if qid == "Q143":
                        self.assertTrue(any("立秋前" in v for v in a["选项"].values()))
                ref = ct.unique_index(keys, "item_id")
                responses = []
                for item in forms[0]["items"]:
                    qid = item["item_id"]
                    answer = ref[qid]["accepted_answers"][0]
                    choice = next(k for k, v in item["display_to_option_id"].items() if v == qid + "." + answer)
                    responses.append(dict(item_id=qid, status="answered", choice=choice))
                rows = scoring.score_rows(forms[0], ref, responses)
                self.assertEqual(scoring.summary(rows)["hits"], n)
                missing_one = scoring.score_rows(forms[0], ref, responses[:-1])
                self.assertEqual(scoring.summary(missing_one)["hits"], n - 1)
                self.assertEqual(scoring.summary(missing_one)["planned"], n)
                changed = copy.deepcopy(spec)
                changed["chart_sha256"] = {}
                with self.assertRaises(ValueError):
                    ct.render(out.with_name("stale"), paper, cases, items, keys, root / "charts", changed)


if __name__ == "__main__":
    unittest.main()
