"""Independent public extensions require no private birth records, network, NumPy or API tokens."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from mingli_paired import atlas_eval as ev, atlas_india as india, atlas_knowledge as kb
from mingli_paired import atlas_open as forms, atlas_world as world
from mingli_paired.atlas_build import DATA, LOCK, verify
from mingli_paired.views import canonical_hash, read_json, read_rows


class PublicForms(unittest.TestCase):
    def test_control_is_distinct_without_using_answers(self):
        for paper, count in [("career",47), ("tour",57)]:
            rows = forms.read_public(paper)
            grouped = forms.distinct_controls(rows, 20261212)
            self.assertEqual(len({canonical_hash(x["common"]) for x in rows}), len(grouped))
            altered = [dict(x,life_path=5) for x in reversed(rows)]
            self.assertEqual({x["case_id"] for x in grouped},
                             {x["case_id"] for x in forms.distinct_controls(altered, 20261212)})
            self.assertEqual(count,len(grouped))

    def test_disjoint_forms_and_missingness(self):
        with TemporaryDirectory() as tmp:
            ids = set()
            for split, size in (("dev",8), ("test",22)):
                folder = Path(tmp)/split
                commit = forms.prepare("career",folder,split,one_per_control=True,disjoint_events=split=="test")
                self.assertEqual(commit["cases"], size)
                plan=ev.load_plan(folder)
                ev.check_packets(folder,plan)
                self.assertEqual(len({u["payload_sha256"] for u in plan["units"]}),size*2)
                groups={t["group"] for t in plan["units"]}
                self.assertTrue(ids.isdisjoint(groups))
                ids.update(groups)
                score, details = ev.report(plan,[])
                self.assertEqual(len(details),2*size)
                self.assertEqual(score["conditions"]["life_path_only"]["status"],{"missing":size})
            with self.assertRaises(ValueError):
                forms.prepare("tour", Path(tmp)/"wrong","test",disjoint_events=True)

    def test_projection_schema_and_age_ceiling(self):
        rows = forms.read_public("career")
        rows[0]["common"]["common_facts"]["source"] = "not allowed"
        with self.assertRaises(ValueError):
            forms.validate(rows,"career")
        rules = read_json(forms.HOME/"event-holdout.json")
        self.assertEqual(len(rules["strict_case_ids"]),rules["strict_dates"])
        self.assertEqual(len(rules["strict_case_ids"]) + sum(rules["excluded"].values()),
                         rules["conventional"]["test"])

    def test_tour_editions_do_not_cross_splits(self):
        with TemporaryDirectory() as tmp:
            editions=set()
            for split in ("dev","test"):
                path=Path(tmp)/split
                forms.prepare("tour",path,split)
                plan=ev.load_plan(path)
                now={u["source_year"] for u in plan["units"]}
                self.assertTrue(now.isdisjoint(editions))
                editions.update(now)
            self.assertEqual(34,len(editions))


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
        self.assertEqual((30,154),(len(dev),len(test)))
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
        self.assertEqual({"abstain":1,"missing":153},scores["breakdown"]["all"]["status"])
        with self.assertRaises(ValueError):
            kb.report(rows,[reply,reply])
        with self.assertRaises(ValueError):
            kb.report(rows,[dict(reply,payload_sha256="0"*64)])
