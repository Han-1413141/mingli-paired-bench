"""Regression tests use handcrafted choices and future, fictional chart examples."""
import copy
import hashlib
import json
import os
import tempfile
import unittest
from unittest.mock import patch
from collections import Counter
from pathlib import Path

from mingli_paired.scoring import (comparison, main, opportunity_baseline, order_comparison, paired_contrast,
                                   read_answers, score_rows, summary, technical_followup)
from mingli_paired.views import (option_orders, prepare, read_json, read_rows, register_source, shared_facts, split_cases,
                                 unique_index, write_json)

ROOT = Path(__file__).resolve().parents[1] / "examples" / "synthetic"


class EvaluationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.keys = unique_index(read_rows(ROOT / "keys.jsonl"), "item_id")
        self.form = prepare(ROOT, self.path / "ba", "bazi", "demo")

    def test_isolation_and_pair(self):
        right = prepare(ROOT, self.path / "zi", "ziwei", "demo")
        self.assertEqual(self.form["ordered_questions_sha256"], right["ordered_questions_sha256"])
        self.assertNotEqual(self.form["form_id"], right["form_id"])
        for case in ("C901", "C902"):
            left = read_json(self.path / "ba/packets" / (case + ".json"))
            other = read_json(self.path / "zi/packets" / (case + ".json"))
            self.assertEqual(left["questions"], other["questions"])
            self.assertEqual(set(left), {"questions", "track", "chart", "reference_year", "case_id"})
            self.assertEqual(set(left["chart"]), {"四柱", "大运"})
            self.assertEqual(set(other["chart"]), {"五行局", "十二宫"})
            for q in left["questions"]:
                self.assertEqual(set(q), {"item_id", "question", "options"})
        with self.assertRaises(FileExistsError):
            prepare(ROOT, self.path / "ba", "bazi", "demo")

    def test_no_chart_preserves_questions_and_never_opens_a_chart(self):
        with patch("mingli_paired.charts.read_view", side_effect=AssertionError("opened a chart")):
            diagnostic = prepare(ROOT, self.path / "no-chart", None, "demo", input_mode="question-only")
        self.assertEqual(diagnostic["track"], "question-only")
        self.assertEqual(diagnostic["chart_sha256"], {})
        self.assertNotEqual(diagnostic["form_id"], self.form["form_id"])
        self.assertEqual(diagnostic["items"], self.form["items"])
        for cid in diagnostic["packet_sha256"]:
            control = read_json(self.path / "no-chart/packets" / f"{cid}.json")
            chart = read_json(self.path / "ba/packets" / f"{cid}.json")
            self.assertEqual(control, {k: v for k, v in chart.items() if k not in ("chart", "track")})
        with self.assertRaises(ValueError):
            prepare(ROOT, self.path / "mix", "bazi", "demo", input_mode="question-only")
        empty = score_rows(diagnostic, self.keys, [])
        report = comparison(diagnostic, empty, self.form, score_rows(self.form, self.keys, []))
        self.assertEqual(report["left"]["track"], "question-only")
        self.assertEqual(report["all_planned"]["included"], 6)

    def test_birth_year_anchor_only_when_requested(self):
        forms = {}
        for track in ("bazi", "ziwei", None):
            mode = "chart" if track else "question-only"
            label = track or "no-chart"
            forms[label] = prepare(ROOT, self.path / label, track, "demo", input_mode=mode,
                                   calendar_anchor="birth-year")
            packet = read_json(self.path / label / "packets/C901.json")
            self.assertEqual(packet["birth_calendar_year"], 2051)
            self.assertEqual(set(packet) - {"track", "chart"},
                             {"case_id", "reference_year", "questions", "birth_calendar_year"})
        self.assertEqual(len({f["ordered_questions_sha256"] for f in forms.values()}), 1)
        self.assertNotEqual(forms["bazi"]["source_questions_sha256"], self.form["source_questions_sha256"])
        self.assertNotIn("birth_calendar_year", read_json(self.path / "ba/packets/C901.json"))
        with self.assertRaises(ValueError):
            comparison(self.form, [], forms["bazi"], [])

    def test_unknown_context_never_reaches_a_case_packet(self):
        for cid in ("C901", "C022", "C031"):
            self.assertEqual(shared_facts(dict(case_id=cid, context=["synthetic extra"]), "neutral-facts"), [])

    @unittest.skipUnless(os.environ.get("MINGLI_LOCAL_DATA"), "optional check on privately rebuilt source data")
    def test_reviewed_source_context(self):
        cases = unique_index(read_rows(Path(os.environ["MINGLI_LOCAL_DATA"]) / "cases.jsonl"), "case_id")
        self.assertEqual(shared_facts(cases["C022"], "neutral-facts"), cases["C022"]["context"])
        self.assertEqual(shared_facts(cases["C022"], "chart-only"), [])
        self.assertEqual(shared_facts(cases["C031"], "neutral-facts"), [])
        changed = dict(cases["C022"], context=["synthetic change"])
        with self.assertRaises(ValueError):
            shared_facts(changed, "neutral-facts")

    def test_multiple_keys_e_invalid_missing_abstain(self):
        rows = [dict(item_id="T01", status="answered", choice="B"),
                dict(item_id="T02", status="answered", choice="E"),
                dict(item_id="T03", status="answered", choice="BD"),
                dict(item_id="T04", status="abstain"),
                dict(item_id="T06", status="technical_failure")]
        results = score_rows(self.form, self.keys, rows)
        stats = summary(results)
        self.assertEqual((stats["hits"], stats["coverage"]), (2, 2/6))
        self.assertEqual(stats["status_counts"]["missing"], 1)
        self.assertEqual(stats["status_counts"]["invalid"], 1)
        self.assertEqual(stats["accuracy_valid"], 1)
        self.assertIsNone(summary(score_rows(self.form, self.keys, []))["accuracy_valid"])
        with self.assertRaises(ValueError):
            score_rows(self.form, self.keys, rows + [rows[0]])
        with self.assertRaises(ValueError):
            score_rows(self.form, self.keys, [dict(item_id="extra", status="missing")])

    def test_duplicate_fields_in_json_and_jsonl_answers(self):
        form_id = json.dumps(self.form["form_id"])
        row = ('{"form_id":' + form_id + ',"item_id":"T01","status":"answered",'
               '"choice":"B","choice":"A"}')
        for suffix, body in [("json", '{"form_id":' + form_id + ',"rows":[' + row + ']}'),
                             ("jsonl", row)]:
            with self.subTest(suffix=suffix):
                path = self.path / f"answers.{suffix}"
                path.write_text(body, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Duplicate.*choice"):
                    read_answers(path, self.form)

    def test_cli_checks_historical_case_packets_without_a_key_digest(self):
        self.assertNotIn("keys_sha256", self.form)
        answers = self.path / "answers.json"
        write_json(answers, dict(form_id=self.form["form_id"], rows=[]))
        args = ["score", "--form", str(self.path / "ba/form.json"), "--keys", str(ROOT / "keys.jsonl"),
                "--answers", str(answers), "--out", str(self.path / "score.json")]
        main(args)
        self.assertEqual(read_json(self.path / "score.json")["first_attempt"]["planned"], 6)
        (self.path / "ba/packets/C901.json").unlink()
        with self.assertRaisesRegex(ValueError, "packet.*C901"):
            main(args)

    def test_position_balance_content_ids_and_block(self):
        items = read_rows(ROOT / "items.jsonl")
        for size in (4, 5):
            template = items[0 if size == 4 else 1]
            batch = [dict(template, item_id=str(i)) for i in range(size * 3 + 2)]
            orders = option_orders(batch, "balanced", seed=23)
            for source in template["options"]:
                counts = Counter(order.index(source) for order in orders.values())
                self.assertLessEqual(max(counts.values()) - min(counts.values()), 1)
            for q in batch[:2]:
                orders_all = [option_orders(batch, "balanced", 23, rotation)[q["item_id"]]
                              for rotation in range(size)]
                self.assertEqual(len({order[0] for order in orders_all}), size)
        self.assertEqual(option_orders(items, "balanced")["T03"], "ABCD")
        rotated = prepare(ROOT, self.path / "rot", "bazi", "demo", "balanced", 23, 1)
        answers = []
        for item in rotated["items"]:
            qid = item["item_id"]
            target = qid + "." + self.keys[qid]["accepted_answers"][0]
            label = next(k for k, v in item["display_to_option_id"].items() if v == target)
            answers.append(dict(item_id=qid, status="answered", choice=label))
        scored = score_rows(rotated, self.keys, answers)
        self.assertEqual(summary(scored)["hits"], len(answers))
        with self.assertRaises(ValueError):
            comparison(self.form, score_rows(self.form, self.keys, []), rotated, scored)
        stable = []
        for item in self.form["items"]:
            label = self.keys[item["item_id"]]["accepted_answers"][0]
            stable.append(dict(item_id=item["item_id"], status="answered", choice=label))
        sensitivity = order_comparison(self.form, score_rows(self.form, self.keys, stable), rotated, scored)
        self.assertGreater(sensitivity["changed_order"], 0)
        self.assertEqual(sensitivity["same_content_among_both_valid"], 1)
        wrong_batch = self.path / "responses.json"
        write_json(wrong_batch, dict(form_id=rotated["form_id"], rows=answers))
        with self.assertRaises(ValueError):
            read_answers(wrong_batch, self.form)

    def test_paired_denominators_and_resampling_unit(self):
        right = prepare(ROOT, self.path / "zi", "ziwei", "demo")
        left = score_rows(self.form, self.keys, [dict(item_id="T01", status="answered", choice="A")])
        other = score_rows(right, self.keys, [dict(item_id="T01", status="answered", choice="C"),
                                               dict(item_id="T04", status="answered", choice="A")])
        paired = comparison(dict(self.form, engine="demo-a"), left, dict(right, engine="demo-b"), other,
                            seed=1, draws=100)
        self.assertEqual((paired["left_engine"], paired["right_engine"], paired["engine_mismatch"]),
                         ("demo-a", "demo-b", True))
        all_rows = paired["all_planned"]
        self.assertEqual((all_rows["left_only"], all_rows["right_only"], all_rows["neither_correct"]),
                         (1, 1, 4))
        self.assertEqual(all_rows["right_minus_left_pp"], 0)
        self.assertEqual(all_rows["case_bootstrap_95_pp"], [-100 / 3, 100 / 3])
        self.assertEqual(paired["both_valid"]["included"], 1)
        self.assertIsNone(paired["both_valid"]["case_bootstrap_95_pp"])

    def test_linked_case_ids_are_resampled_together(self):
        linked = copy.deepcopy(self.form)
        for item in linked["items"]:
            item["bootstrap_cluster"] = "one-birth-group"
        answers = [dict(item_id=q, status="answered", choice="A") for q in self.keys]
        left = score_rows(linked, self.keys, answers)
        result = comparison(linked, left, linked, left)["all_planned"]
        self.assertEqual((result["planned_cases"], result["sampling_groups"]), (2, 1))
        self.assertIsNone(result["case_bootstrap_95_pp"])

    def test_content_changes_among_joint_answers(self):
        def score_choices(choices):
            return score_rows(self.form, self.keys, [
                dict(item_id=f"T{i:02d}", status="answered", choice=choice)
                for i, choice in enumerate(choices, 1)])

        left = score_choices(["A", "A", "D", "B", "X"])
        right = score_choices(["B", "C", "D", "B", "B", "C"])
        for both_valid in (True, False):
            report = paired_contrast(left, right[::-1], both_valid, seed=1, draws=2)
            self.assertEqual(report["valid_pairs"], 4)
            self.assertEqual(report["option_changes"], dict(count=2, item_ids=["T01", "T02"],
                             both_wrong_count=1, both_wrong_item_ids=["T02"]))
        historical = [{k: v for k, v in row.items() if k != "option_id"} for row in left]
        report = paired_contrast(historical, right, True, seed=1, draws=2)
        self.assertEqual(report["valid_pairs"], 4)
        self.assertIsNone(report["option_changes"])

    def test_followup_requires_failure_and_keeps_first_attempt(self):
        form = self.form
        file = self.path / "answers.json"
        write_json(file, dict(form_id=form["form_id"], rows=[dict(item_id="T01", status="technical_failure")]))
        first = score_rows(form, self.keys, read_answers(file, form))
        eligibility = dict(form_id=form["form_id"], original_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                           eligible=[dict(item_id="T01", reason="network_interruption", evidence_sha256="b" * 64)])
        followup = [dict(item_id="T01", status="answered", choice="B")]
        report = technical_followup(form, self.keys, first, file, eligibility, followup)
        self.assertEqual(summary(first)["valid"], 0)
        self.assertEqual(report["with_technical_followup"]["hits"], 1)
        self.assertEqual(report["technical_makeup_only"]["planned"], 1)
        bad = copy.deepcopy(eligibility)
        bad["eligible"][0]["item_id"] = "T02"
        with self.assertRaises(ValueError):
            technical_followup(form, self.keys, first, file, bad, [])

    def test_separate_source_registration_supports_official_single_key_and_weight(self):
        original = read_rows(ROOT / "items.jsonl")[0]
        source = dict(original, weight=20, response_format="single_select")
        path = self.path / "source.jsonl"
        path.write_text(json.dumps(source) + "\n", encoding="utf8")
        form = register_source(path, "external-event")
        scores = score_rows(form, {"T01": {"answer": "B"}},
                            [dict(item_id="T01", status="answered", choice="B")])
        self.assertEqual(summary(scores)["points_earned"], 20)
        with self.assertRaises(ValueError):
            comparison(form, scores, form, scores)

    def test_two_three_options_weights_and_multiple_selection(self):
        items = read_rows(ROOT / "items.jsonl")
        for size, weight in [(2, 10), (3, 20)]:
            item = dict(items[0], options={a: a for a in "ABC"[:size]}, weight=weight)
            block = [dict(item, item_id=f"T{i:02d}") for i in range(1, size + 1)]
            orders = option_orders(block, "balanced")
            self.assertEqual({order.index("A") for order in orders.values()}, set(range(size)))
            with self.assertRaises(ValueError):
                option_orders([dict(item, response_format="multi_select")], "original")
        form = copy.deepcopy(self.form)
        for row, weight, opt in zip(form["items"], [10, 20], ["AB", "ABC"]):
            row["points"] = weight
            row["display_to_option_id"] = {a: row["item_id"] + "." + a for a in opt}
        keys = {**self.keys, "T02": {"accepted_answers": ["C"]}}
        chosen = [dict(item_id="T01", status="answered", choice="A"),
                  dict(item_id="T02", status="answered", choice="B")]
        result = summary(score_rows(form, keys, chosen, selected={"T01", "T02"}))
        self.assertEqual((result["hits"], result["planned"]), (1, 2))
        self.assertEqual((result["points_earned"], result["points_possible"]), (10, 30))

    def test_group_partition_and_uniform_expectation(self):
        for seed in range(8):
            split = split_cases(ROOT, "demo", seed, 50)
            self.assertFalse(set(split["dev"]) & set(split["test"]))
            for ids in ({"T01", "T02", "T03"}, {"T04", "T05", "T06"}):
                self.assertTrue(ids <= set(split["dev"]) or ids <= set(split["test"]))
        chance = opportunity_baseline(ROOT, "demo")
        self.assertEqual(chance["uniform_expected_hits_exact"], "17/10")
        self.assertEqual(chance["fixed_A"]["hits"], 2)


if __name__ == "__main__":
    unittest.main()
