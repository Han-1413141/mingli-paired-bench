"""Independent public extensions require no private birth records, network, NumPy or API tokens."""
import json
import unittest

from mingli_paired import atlas_eval as ev, atlas_india as india, atlas_knowledge as kb
from mingli_paired import atlas_world as world
from mingli_paired.atlas_build import DATA, LOCK, verify
from mingli_paired.views import canonical_hash, read_json, read_rows


class IndiaCompetition(unittest.TestCase):
    def test_position_design_is_complete_even_with_no_submissions(self):
        import copy
        units = []
        for track in ("no_chart", "jyotish"):
            for form in range(4):
                order = "BCAD"[form:] + "BCAD"[:form]
                meta = dict(id="ASTRO-IN-01", locked=False, canonical=dict(zip("ABCD", order)))
                units.append(dict(kind="choice", case="test", group="test", track=track, form=form,
                                  common_sha256=str(form), response_map={"1": meta}))
        plan = dict(units=units, item_count=1, tracks=["no_chart", "jyotish"])
        ev.validate_rotations(plan)
        for indices in ((1,), (2, 6)):
            missing = [unit for i, unit in enumerate(units) if i not in indices]
            with self.assertRaises(ValueError):
                ev.validate_rotations(dict(plan, units=missing))
        altered = copy.deepcopy(plan)
        for index in (2, 6):
            altered["units"][index]["response_map"] = units[0]["response_map"]
        with self.assertRaises(ValueError):
            ev.validate_rotations(altered)
        with self.assertRaises(ValueError):
            ev.validate_rotations(dict(plan, units=units + [units[0]]))

    def test_correct_denominators(self):
        info = read_json(DATA/"atlas/india/summary.json")
        rows = read_rows(DATA/"atlas/india/rounds.jsonl")
        self.assertEqual(info["evidence_sha256"],canonical_hash(rows))
        self.assertEqual(697,sum(r["participants"] for r in rows))
        self.assertEqual(470,sum(r["participants"] for r in rows if r["role"]=="primary"))
        self.assertEqual(14,sum(r["hindi_result_match"] for r in rows))
        self.assertEqual(98,2+sum(len(r["sources"]) for r in rows))
        main=ev.contest_extension({"panel":"india_clean19"})
        expanded=ev.contest_extension({"panel":"india_original20"})
        self.assertEqual({"ASTRO-IN-22"},set(expanded)-set(main))
        self.assertNotIn("ASTRO-IN-04",expanded)
        self.assertFalse(any(f"ASTRO-IN-{n:02d}" in expanded for n in india.HEALTH))
        self.assertEqual(8,sum(v=={"A"} for v in main.values()))
        control=read_json(DATA/"atlas/india/position-control.json")["panels"][1]
        self.assertEqual(.25,control["order"]["mean_accuracy_over_positions"])
        self.assertEqual(0,control["order"]["position_consistent_accuracy"])

    def test_real_winner_is_not_a_joint_hit(self):
        result=india.birth_event('{"date":"1992-08-15","sex":"male"}')
        self.assertEqual(result,read_json(DATA/"atlas/india/summary.json")["event_winning_entry"])
        self.assertEqual((True,False,False,26),(result["year"],result["month"],result["sex"],result["abs_days"]))
        self.assertEqual("partial",india.birth_event('{"date":"X","sex":"female"}')["status"])
        for bad in ('{"date":"1992-7-20","sex":"female"}','{"date":"1992-02-31","sex":"female"}',
                    '{"date":"1992-07-20","sex":"male","sex":"female"}','{"date":true,"sex":"female"}'):
            self.assertEqual("invalid_format",india.birth_event(bad)["status"])
        self.assertTrue(india.birth_event('{"date":"1992-07-20","sex":"female"}')["exact"])


class WorldSources(unittest.TestCase):
    def test_partitions_and_source_examples(self):
        verify(DATA,read_json(LOCK)["world"])
        rows=world.make_bank(read_json(world.HOME/"bmkg-days.json"))
        meta=read_json(world.HOME/"manifest.json")
        self.assertEqual(meta["bank_sha256"],canonical_hash(rows))
        dev,test=[world.select(rows,split) for split in ("dev","test")]
        self.assertEqual((30,153),(len(dev),len(test)))
        for group in ("source","rule","topic","item_id","task"):
            self.assertTrue({r[group]for r in dev}.isdisjoint(r[group] for r in test))
        for row in rows:
            answer=json.dumps({"answer":row["accepted"][0]},ensure_ascii=False)
            self.assertEqual("correct",kb.grade(answer,row))
        original=read_json(world.HOME/"bmkg-days.json")
        original[0]["wuku"]=30
        with self.assertRaises(ValueError):
            list(world.pawukon(original))

    def test_short_answer_stays_separate(self):
        rows=world.select(world.make_bank(read_json(world.HOME/"bmkg-days.json")),"test")
        first=kb.materialize(rows)[0]
        reply={"unit":first["unit"],"payload_sha256":first["payload_sha256"],"output":'{"answer":"X"}'}
        scores,_=kb.report(rows,[reply])
        self.assertEqual({"abstain":1,"missing":152},scores["breakdown"]["all"]["status"])
        with self.assertRaises(ValueError):
            kb.report(rows,[reply,reply])
        with self.assertRaises(ValueError):
            kb.report(rows,[dict(reply,payload_sha256="0"*64)])
