"""Offline unit tests. Set BAZIQA_SOURCE for the full pinned-source integration test."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

from mingli_paired import build as compiler


class CompilerTests(unittest.TestCase):
    def test_normalization_only_removes_outer_layout(self):
        q = {"question": "  一，二？\r\n第二行  ", "options": [f"{c}. 原选项 {c} " for c in "ABCDE"],
             "answer": "B", "accepted_answers": ["E", "B"]}
        stem, options, accepted = compiler.parse_question(q)
        self.assertEqual("一，二？\n第二行", stem)
        self.assertEqual(list("ABCDE"), list(options))
        self.assertEqual("原选项 E", options["E"])
        self.assertEqual(["B", "E"], accepted)

    def test_bad_keys_or_labels_fail_closed(self):
        sample = {"question": "q", "options": [f"{c}. {c}" for c in "ABCD"], "answer": "A"}
        for override in [
            {"answer": "E"}, {"options": ["A. a", "B. b", "C.  c", "A. d"]},
            {"options": ["A. One", "B. Ｏｎｅ", "C. 3", "D. 4"]}, {"accepted_answers": []},
        ]:
            with self.subTest(override=override), self.assertRaises(ValueError):
                compiler.parse_question(dict(sample, **override))

    def test_zone_missing_and_single_profile_for_two_people(self):
        sample = {"gender":"female", "birth":dict(year=1960, month=1, day=3, hour=12, minute=0,
                                                   place="city", timezone=None, utc_offset=None)}
        self.assertEqual(["missing_timezone_or_offset"], compiler.assess_birth(sample, 2010, "3"))
        self.assertIn("two_people_one_source_profile", compiler.assess_birth(sample, 2019, "8"))
        sample["birth"]["hour"] = None
        self.assertIn("missing_or_invalid_time", compiler.assess_birth(sample, 2010, "3"))

    def test_group_or_date_keeps_linked_cases_together(self):
        def record(cid, group, day, hour):
            return {"case_id": cid, "official_group": group, "paired_issues": [],
                    "profile": {"gender": "female", "birth": dict(
                        year=1988, month=7, day=day, hour=hour, minute=0, place="x",
                        timezone="Example/Zone", utc_offset="+08:00")}}
        records = [record("C001", "2017-G7", 5, 9), record("C002", "2017-G7", 8, 21),
                   record("C003", "2020-G6", 8, 11), record("C004", "2021-G1", 12, 11)]
        compiler.mark_clusters(records)
        self.assertEqual([r["split_cluster"] for r in records], ["C001", "C001", "C001", "C004"])
        self.assertEqual(len({r["birth_cluster"] for r in records}), 4)

    def test_chart_terms_depend_on_the_question_text(self):
        self.assertEqual(([], True), compiler.source_cues("synthetic", "财运如何", {}))
        self.assertEqual(([], False), compiler.source_cues("synthetic", "哪年从事运输", {"A":"甲子年"}))
        self.assertEqual((["ganzhi_luck_period"], False),
                         compiler.source_cues("synthetic", "考虑乙亥大运", {}))
        self.assertEqual((["unnamed_dayun"], False),
                         compiler.source_cues("synthetic", "进入第一个大运", {}))
        self.assertEqual((["named_ziwei"], False),
                         compiler.source_cues("synthetic", "请用紫微斗数判断", {}))
        self.assertEqual((["ganzhi_luck_period"], True),
                         compiler.source_cues("Q160", "大运的运气", {"A":"甲申 1901–1910"}))

    def test_quality_filter_preserves_only_eligible_same_case_prefixes(self):
        rows = []
        def sample(qid, cid="u", **extra):
            row = dict(item_id=qid, case_id=cid, paired_issues=[], source_issues=[],
                       explicit_method_cues=[], answer_source="official", depends_on_item_ids=[])
            row.update(extra)
            rows.append(row)
        sample("A", explicit_method_cues=["period"])
        sample("B", depends_on_item_ids=["A"])
        sample("C", depends_on_item_ids=["B"])
        sample("D", paired_issues=["place"])
        sample("E", answer_source="secondary")
        sample("F", source_issues=["erratum"])
        sample("G")
        sample("H", depends_on_item_ids=["G"])
        sample("I", cid="v")
        cases = {cid: {"profile": {"birth": {"approximate": approximate}}}
                 for cid, approximate in (("u", False), ("v", True))}
        for exact, expected in ((False, ["G","H","I"]), (True, ["G","H"])):
            ids, info = compiler.quality_subset(rows, cases, exact_clock=exact)
            self.assertEqual(ids, expected)
            self.assertEqual(info["excluded_missing_prerequisite"], {"B":["A"], "C":["B"]})

    def test_byte_lock(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "x").write_bytes(b"abc")
            expected = hashlib.sha1(b"blob 3\x00abc").hexdigest()
            self.assertEqual(b"abc", compiler.source_bytes(root, "x", expected))
            (root / "x").write_bytes(b"abd")
            with self.assertRaises(ValueError):
                compiler.source_bytes(root, "x", expected)

    def test_public_index(self):
        public = Path(__file__).resolve().parents[1] / "data" / "indices"
        public_lock = json.loads((public / "source_lock.json").read_bytes())
        self.assertEqual(compiler.ANNUAL_BLOBS, public_lock["git_blobs"])
        self.assertEqual(public_lock["commit"], compiler.SOURCE_COMMIT)
        rows = [json.loads(line) for line in (public / "items.jsonl").read_bytes().splitlines()]
        self.assertEqual(len(rows), 555)
        self.assertEqual(len(set(r["source_coordinate"] for r in rows)), 555)
        self.assertEqual(117, len(set(r["case_id"] for r in rows)))
        self.assertTrue(all(set(r) == set(compiler.PUBLIC_FIELDS) | {"source_coordinate"} for r in rows))
        forbidden = {"question", "options", "accepted_answers", "answer", "birth", "profile",
                     "source_person_id", "source_item_id", "context", "notes", "answer_provenance"}
        self.assertFalse(forbidden.intersection(compiler.PUBLIC_FIELDS))
        depends = {r["item_id"]: r["depends_on_item_ids"] for r in rows if r["depends_on_item_ids"]}
        self.assertEqual({"Q023": ["Q022"], "Q110": ["Q109"], "Q522": ["Q521"]}, depends)
        sets = json.loads((public / "subsets.json").read_bytes())
        for key, size in [("native_bazi", 290), ("native_ziwei", 130), ("paired_strict", 511),
                          ("champion100", 100), ("raw_champion389", 389), ("raw_champion429", 429),
                          ("paired_quality", 308), ("paired_quality_exact_clock", 105)]:
            self.assertEqual(len(set(sets[key])), size)
        self.assertFalse(set(sets["native_bazi"]) & set(sets["native_ziwei"]))

    @unittest.skipUnless(os.environ.get("BAZIQA_SOURCE"), "requires an external upstream checkout")
    def test_full_rebuild(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            summary = compiler.build(os.environ["BAZIQA_SOURCE"], root/"private", root/"public")
            self.assertEqual(555, summary["records"])
            official_public = Path(__file__).resolve().parents[1] / "data/indices"
            for path in (root/"public").iterdir():
                self.assertEqual(path.read_bytes(), (official_public/path.name).read_bytes(), path.name)
            def read(name):
                return [json.loads(line) for line in (root/"private"/name).read_bytes().splitlines()]
            keys, rows, cases = read("keys.jsonl"), read("items.jsonl"), read("cases.jsonl")
            self.assertEqual([k["item_id"] for k in keys], [r["item_id"] for r in rows])
            self.assertEqual(107, sum(not c["paired_issues"] for c in cases))
            for key, row in zip(keys, rows):
                self.assertTrue(set(key["accepted_answers"]) <= set(row["options"]))
                self.assertNotIn("answer", row)
                self.assertNotIn("accepted_answers", row)
