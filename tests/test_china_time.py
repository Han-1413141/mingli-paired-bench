"""Offline checks of the public catalog plus exact-input tests on the pinned source CI job."""
import base64
import copy
from contextlib import redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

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

    def test_secondary_stems_do_not_expose_the_original_salutation(self):
        spec = ct.registry()["papers"]["secondary"]
        self.assertEqual(set(ct.ANONYMIZED_STEMS), {"Q336", "Q339", "Q340"})
        self.assertTrue(set(ct.ANONYMIZED_STEMS) <= set(spec["item_ids"]))
        case = {"profile": {"birth": {"year": 1970}, "gender": "male"}}
        for qid in ct.ANONYMIZED_STEMS:
            item = {"item_id": qid, "year": 2021, "question": "原称谓", "options": {"A": "甲", "B": "乙"}}
            with patch.object(ct, "shared_facts", return_value=[]):
                task, options = ct.common_input(case, item)
            self.assertIn("1970 年出生的命主", task["问题"])
            self.assertNotIn("原称谓", task["问题"])
            self.assertEqual(options, item["options"])

    def test_source_response_types(self):
        self.assertTrue(source_charts.correct({"format": "position", "accepted": [1]}, 1))
        self.assertFalse(source_charts.correct({"format": "position", "accepted": [1]}, True))
        example = {"format": "fields", "fields": {"one": "a", "two": "b"}}
        self.assertFalse(source_charts.correct(example, {"one": "a"}))
        self.assertTrue(source_charts.correct(example, example["fields"]))

    def test_source_chart_score_reads_the_referenced_image(self):
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0l"
                               "EQVR42mP8/x8AAwMCAO+j6XkAAAAASUVORK5CYII=")
        filename = f"assets/{hashlib.sha256(png).hexdigest()}.png"
        item = dict(item_id="X1", case_id="C1", images=[dict(path=filename)])
        key = dict(item_id="X1", source="demo", format="position", accepted=[1])
        spec = dict(item_ids=["X1"], source_sha256=ct.canonical_hash([[item], [key]]))
        with tempfile.TemporaryDirectory() as tmp, patch.object(source_charts, "registry",
                return_value={"source_charts": spec}):
            root = Path(tmp)
            (root / "assets").mkdir()
            (root / filename).write_bytes(png)
            for name, row in [("items", item), ("keys", key)]:
                (root / f"{name}.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
            out = root / "bundle"
            source_charts.prepare(root, out)
            answers = dict(form_id=ct.read_json(out / "form.json")["form_id"],
                           rows=[dict(id="S001", answer=1)])
            self.assertEqual(source_charts.score(out, answers)["all"], dict(planned=1, submitted=1, hits=1))
            image = out / "packets" / filename
            image.write_bytes(png + b"changed")
            with self.assertRaisesRegex(ValueError, "题图与登记内容不同"):
                source_charts.score(out, answers)
            image.unlink()
            with self.assertRaisesRegex(ValueError, "缺少题图"):
                source_charts.score(out, answers)

    def test_scoring_commands_verify_question_packets_and_protected_keys(self):
        demo = Path(__file__).resolve().parents[1] / "examples/synthetic"
        case = ct.read_rows(demo / "cases.jsonl")[0]
        case["profile"]["gender"] = "male"
        item, key = [ct.read_rows(demo / name)[1] for name in ("items.jsonl", "keys.jsonl")]
        cid, qid = case["case_id"], item["item_id"]
        charts = demo / "charts"
        engine = ct.read_json(charts / "index.json")["engine"]
        views = {cid: {t: ct.read_view(charts, cid, t) for t in ("bazi", "ziwei")}}
        spec = dict(chart_sha256={engine: ct.canonical_hash(views)})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "bundle"
            ct.render(out, "main", [case], [item], [key], charts, spec, order="original")
            keys = out / "judge/keys.jsonl"
            for track in ("bazi", "ziwei"):
                folder = out / track
                form = scoring.load_form(folder / "form.json")
                self.assertEqual(form["keys_sha256"], ct.canonical_hash([key]))
                packet = ct.read_json(folder / "packets" / f"{qid}.json")
                self.assertEqual(set(packet), {"命盘", "性别", "公历出生年", "比赛年份", "问题", "选项"})
                receipt = dict(item_id=qid, status="answered", choice=key["accepted_answers"][0])
                ct.write_json(folder / "answers.json", dict(form_id=form["form_id"], rows=[receipt]))

            def run(command, track):
                target = out / track
                if command == "score":
                    args = ["--form", target / "form.json", "--answers", target / "answers.json"]
                else:
                    args = ["--left-form", out / "bazi/form.json", "--left-answers", out / "bazi/answers.json",
                            "--right-form", target / "form.json", "--right-answers", target / "answers.json"]
                buf = io.StringIO()
                with redirect_stdout(buf):
                    scoring.main(list(map(str, [command, "--keys", keys, *args])))
                return json.loads(buf.getvalue())

            self.assertEqual(run("score", "ziwei")["first_attempt"]["hits"], 1)
            self.assertFalse(run("compare", "ziwei")["engine_mismatch"])
            self.assertEqual(run("order", "bazi")["planned"], 1)
            original = keys.read_bytes()
            keys.write_text(json.dumps(dict(key, accepted_answers=["A"])), encoding="utf-8")
            for command in ("score", "compare", "order"):
                with self.subTest(command=command), self.assertRaisesRegex(ValueError, "Scoring keys"):
                    run(command, "bazi")
            keys.write_bytes(original)
            (out / "ziwei/packets" / f"{qid}.json").write_text("{}", encoding="utf-8")
            for command in ("score", "compare", "order"):
                with self.subTest(command=command), self.assertRaisesRegex(ValueError, f"packet.*{qid}"):
                    run(command, "ziwei")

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
