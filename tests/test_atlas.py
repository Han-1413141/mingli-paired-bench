"""Offline checks on actual source coordinates, score units, leakage boundaries and missingness."""
import collections
from datetime import date
import json
from pathlib import Path
import tempfile
import unittest

from mingli_paired import atlas_eval as ev
from mingli_paired import atlas_knowledge as kb
from mingli_paired import atlas_methods as methods
from mingli_paired import atlas_reference as ref
from mingli_paired.atlas_build import DATA, LOCK, verify
from mingli_paired.views import canonical_hash, read_json, read_rows


ATLAS = DATA / "atlas"


def projection(row):
    return dict(case_id=row["case"], group=row["cluster"], scopes=row["panels"], items=row["items"],
                charts_sha256=dict.fromkeys(row["views"]))


class AtlasTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = read_json(ATLAS / "registry/summary.json")
        cls.rows = read_rows(ATLAS / "registry/subjects.jsonl")
        cls.refs = [projection(row) for row in cls.rows]
        cls.bank = kb.make_bank(read_json(kb.KB / "hko-tables.json"))

    def test_unique_outcomes_and_clusters(self):
        verify(DATA, read_json(LOCK)["public"])
        self.assertEqual(self.registry["inventory_sha256"], canonical_hash(self.rows))
        self.assertEqual((373, 372, 613), (len(self.rows), len({r["cluster"] for r in self.rows}),
                                         len({q for r in self.rows for q in r["items"]})))
        groups = collections.defaultdict(set)
        for row in self.rows:
            groups[row["cluster"]].add(row["split"])
        self.assertTrue(all(len(splits) == 1 for splits in groups.values()))
        self.assertEqual(33, len(read_json(ATLAS / "registry/views.json")))
        self.assertEqual((110, 30), (self.registry["topics"], self.registry["represented_topics"]))

    def test_whole_person_intersection(self):
        chosen, missing = ev.choose(self.refs, "hk30", ["no_chart", "bazi", "yizhangjing"])
        self.assertEqual(25, sum(len(r["items"]) for r in chosen))
        self.assertEqual(["C110"], missing)
        with self.assertRaises(ValueError):
            ev.choose(self.refs, "hk30", ["bazi", "bazi"])
        for panel, size in (("quality308", 308), ("archive305", 305), ("fate_whole", 81)):
            rows, _ = ev.choose(self.refs, panel, ["no_chart"])
            self.assertEqual(size, sum(len(row["items"]) for row in rows))

    def test_champion_alignment_requires_complete_blocks(self):
        for panel, expected in [("champion_groups", (120, 73)), ("champion_any", (135, 81)),
                                ("hk30", (20, 12)), ("fate_whole", (50, 31))]:
            rows, _ = ev.choose(self.refs, panel, ["no_chart"])
            ids = [q for r in rows for q in r["items"]]
            matched = ref.contest_reference(ids)
            self.assertEqual(expected, (matched["comparable"], matched["champion_hits"]))
        full = [q for q, item in ref.contest_tables()[0].items() if item["year"] == 2011]
        self.assertEqual(15, ref.contest_reference(full)["comparable"])
        self.assertEqual(0, ref.contest_reference(full[:-1])["comparable"])
        with self.assertRaises(ValueError):
            ref.contest_reference(full + full)

    def test_fate_coverage_excludes_mismatched_subjects(self):
        aligned = read_rows(ATLAS / "fate-overlap/alignment.jsonl")
        self.assertEqual(335, len({r["external_id"] for r in aligned}))
        self.assertEqual(225, sum(r["strict"] for r in aligned))
        self.assertEqual({"Q451"}, {r["item_id"] for r in aligned if "birth_date" in r["flags"]})
        cases = {r["case_id"] for r in ref.transcription_panel(self.refs)}
        self.assertTrue(cases.isdisjoint({"C048", "C097", "C046", "C093", "C116"}))

    def test_multi_key_chance_and_order(self):
        items = {"Q108": {"number": "1", "locked": False}}
        labels = dict(zip("ABCD", ["a", "b", "c", "d"]))
        common = dict(reference_year=2015, birth_calendar_year=None, gender=None, shared_context=None,
                      questions=[dict(item_id="1", question="fixture", options=labels)])
        fixture = dict(kind="choice", case_id="C024", items=items, common=common, charts={"no_chart": None})
        gold = ev.gold()
        self.assertEqual({"B", "D"}, gold["Q108"])
        self.assertEqual(.5, ref.choice_baseline({"Q108": dict(zip("ABCD", "ABCD"))}, gold)
                         ["uniform_expected_accuracy"])
        scored = []
        for i in range(4):
            body, reverse = ev.packet(fixture, "no_chart", form=i, seed=1234)
            self.assertNotIn("Q108", json.dumps(body))
            mapping = reverse["1"]["canonical"]
            self.assertEqual(set("ABCD"), set(mapping.values()))
            task = dict(unit=str(i), track="no_chart", case="C024", group="C024", form=i,
                        kind="choice", precision="fixture", response_map=reverse)
            scored.extend(ev.score_task(task, {"output": '{"1":"A"}'}, gold))
        self.assertEqual(2, ev.summary(scored)["correct"])
        self.assertEqual(1, ev.consistency(scored)["same_letter"])
        self.assertEqual(0, ev.consistency(scored)["same_content"])
        items["Q108"]["locked"] = True
        body, _ = ev.packet(fixture, "no_chart", form=2, seed=1234)
        self.assertEqual(labels, body["questions"][0]["options"])

    def test_age_and_rank_are_typed(self):
        for kind, good, bad in [("age", 0, [-1, 131, False, 0.0, "0"]), ("rank", 15, [0, 16, True, 1.5, "1"])]:
            task = dict(unit="u", group="g", case="q", form="original", track="no_chart", kind=kind,
                        precision="fixture", response_map={kind: dict(id="q", maximum=15)})
            def status(reply):
                return next(ev.score_task(task, reply, {"q": {good}}))["state"]
            self.assertEqual("missing", status(None))
            self.assertEqual("technical", status(dict(failure="connection")))
            self.assertEqual("correct", status(dict(output=json.dumps({kind: good}))))
            self.assertEqual("abstain", status(dict(output=json.dumps({kind: "X"}))))
            for value in bad:
                self.assertEqual("invalid_value", status(dict(output=json.dumps({kind: value}))))
            for output in ['{"age":0,"age":1}', '{"rank":0,"rank":15}', '{"age":NaN}', "[]", "{}"]:
                self.assertEqual("invalid_format", status(dict(output=output)))

    def test_receipt_binding(self):
        plan = dict(units=[dict(unit="u", payload_sha256="p")])
        good = dict(unit="u", payload_sha256="p", output="{}")
        for bad in [[good, good], [dict(good, unit="v")], [dict(good, payload_sha256="tampered")],
                    [dict(good, failure="also failed")]]:
            with self.assertRaises(ValueError):
                ev.checked_replies(plan, bad)
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "prompt.json"
            f.write_text('{"a":0,"a":0}', encoding="utf8")
            with self.assertRaises(ValueError):
                ev.read_strict(f)

    def test_matched_pairs_and_coverage(self):
        self.assertEqual(75, self.registry["panels"]["archive305"]["pairs"]["count"])
        one = dict(case="a", chosen=31)
        two = dict(case="b", chosen=60)
        answers = {"a": {30}, "b": {61}}
        score = ref.swap_diagnostic([("a", "b")], [one, two], answers)
        self.assertEqual((1, 30), (score["actual_mae"], score["swapped_mae"]))
        empty = ref.swap_diagnostic([("a", "b")], [one, dict(two, chosen=None)], answers)
        self.assertEqual(1, empty["missing_pairs"])
        self.assertIsNone(empty["actual_mae"])
        self.assertIsNone(ev.cluster_interval({"g": [1] * 30}, 40, 5000))
        self.assertEqual([0, 0], ev.cluster_interval({i: [0] for i in range(10)}, 40, 100))

    def test_tour_is_an_independent_rank_form(self):
        targets = ref.tour_targets()
        self.assertEqual(64, len(targets))
        self.assertEqual(34, len({row["edition"] for row in targets.values()}))
        self.assertEqual(30, sum(row["corrob"] for row in targets.values()))
        self.assertEqual(36, sum(row["regular"] for row in targets.values()))
        self.assertEqual(363, len(ref.age_targets()))
        self.assertEqual(set(ref.age_targets()), set(ref.archive_baseline()))
        self.assertFalse(set(targets) & set(ref.age_targets()))
        values = [dict(item_id=q, error=None) for q in targets]
        scored = ev.rank_diagnostics(values, targets, 42)
        self.assertEqual(1, scored["normalized_loss_all"])
        self.assertEqual(0, scored["valid"])
        self.assertIsNone(scored["normalized_mae_valid"])
        self.assertLess(scored["uniform_exact_expectation"], .02)

    def test_knowledge_isolation_and_key_semantics(self):
        verify(DATA, read_json(LOCK)["knowledge"])
        dev = kb.select(self.bank, "dev")
        test = kb.select(self.bank, "test")
        self.assertEqual((87, 318), (len(dev), len(test)))
        self.assertTrue({r["rule"] for r in test}.isdisjoint(r["rule"] for r in dev))
        self.assertEqual(canonical_hash(self.bank), read_json(kb.KB / "manifest.json")["bank_sha256"])
        self.assertEqual(16, len({r["rule"] for r in self.bank}))
        for prompt, row in zip(kb.materialize(test), test, strict=True):
            self.assertEqual(set(prompt["input"]), {"system", "user"})
            for value in row["accepted"]:
                self.assertEqual("correct", kb.grade(json.dumps({"answer": value}), row))
        ren = next(r for r in test if r["rule"] == "transformation" and "生年干为壬" in r["task"])
        self.assertEqual("correct", kb.grade('{"answer":"天梁、紫微、天府、武曲"}', ren))
        self.assertEqual("wrong", kb.grade('{"answer":"天梁、紫微、左辅、武曲"}', ren))
        self.assertEqual("invalid", kb.grade('{"answer":"X","answer":"Y"}', ren))

    def test_birth_rules_and_boundaries(self):
        for d, expected in [(date(1950, 2, 21), [11, 2]), (date(1969, 8, 20), [17, 8]),
                            (date(1989, 8, 2), [19, 10, 1])]:
            self.assertEqual(expected, [r["牌号"] for r in methods.tarot_school(d)["生日牌"]])
        with self.assertRaises(methods.NotApplicable):
            methods.tarot_school(date(1889, 2, 21))
        birth = dict(year=1973, month=7, day=1, hour=0, minute=15, dst=True,
                     utc_offset="+09:00", approximate=False)
        self.assertEqual("1973-06-30T23:15:00+08:00", methods.clock_for_east_asia(birth))
        with self.assertRaises(methods.NotApplicable):
            methods.clock_for_east_asia(dict(birth, approximate=True))
        self.assertEqual(0, methods.arcseconds(359.999999))
        for v in [True, -1, float("inf"), float("nan"), 360]:
            with self.assertRaises(ValueError):
                methods.valid_longitude(v)


if __name__ == "__main__":
    unittest.main()
