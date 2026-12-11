"""Public fixtures contain synthetic choices only."""
import json
import tempfile
import unittest
from collections import Counter
from fractions import Fraction
from math import prod
from pathlib import Path

from mingli_paired import joint_score as joint
from mingli_paired.views import canonical_hash, write_json

ROOT = Path(__file__).resolve().parents[1]


class JointTests(unittest.TestCase):
    def test_public_protocol(self):
        protocol = json.loads((ROOT / joint.DEFAULT_PROTOCOL).read_bytes())
        catalog = json.loads((ROOT / "data/protocols/tracks.json").read_bytes())["tracks"]
        for name, n, groups in [
            ("human_paired100", 100, 49), ("human_paired_strict85", 85, 42),
            ("human_native_bazi", 80, 39), ("human_native_ziwei", 45, 22), ("contest2015", 35, 17),
        ]:
            with self.subTest(name=name):
                block, ids = joint.verified_subset(protocol, name)
                expected = set(catalog[name]["item_ids"]) if name in catalog else {f"Q{i:03d}" for i in range(91, 126)}
                self.assertEqual(ids, expected)
                self.assertEqual((len(ids), len(block["groups"])), (n, groups))
                chances = []
                for group in block["groups"]:
                    items = [protocol["items"][q] for q in group["item_ids"]]
                    self.assertIn(len(items), [2, 3])
                    self.assertEqual(len(items), len({i["case_id"] for i in items}))
                    chance = prod(Fraction(i["accepted_count"], i["option_count"]) for i in items)
                    self.assertEqual(chance, Fraction(group["chance"]))
                    self.assertLess(chance, Fraction(1, 10))
                    chances.append(chance)
                self.assertEqual(max(chances), Fraction(block["maximum_chance"]))
                self.assertEqual(sum(chances), Fraction(block["expected_groups"]))
                self.assertEqual(sum(chances)/len(chances), Fraction(block["mean_chance"]))
        counts = Counter((protocol["items"][q]["accepted_count"], protocol["items"][q]["option_count"])
                         for q in catalog["human_paired100"]["item_ids"])
        self.assertEqual(counts, {(1, 5): 15, (2, 4): 1, (1, 4): 84})

    def test_strict_boundary_and_impossible_coverage(self):
        facts = {"a": dict(case_id="1", accepted_count=2, option_count=4),
                 "b": dict(case_id="2", accepted_count=1, option_count=5)}
        with self.assertRaises(ValueError):
            joint.partition(facts, "toy")
        facts["c"] = dict(case_id="3", accepted_count=1, option_count=4)
        self.assertEqual(joint.partition(facts, "toy")[0]["chance"], "1/40")
        facts["c"]["case_id"] = "2"
        with self.assertRaises(ValueError):
            joint.partition(facts, "toy")

    def test_bound_permuted_form_missing_answers_and_changed_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "packets").mkdir()
            ids = ["X1", "X2", "X3"]
            keys = {q: dict(item_id=q, accepted_answers=answers) for q, answers in
                    zip(ids, [["A", "C"], ["B"], ["E"]])}
            (base / "keys.jsonl").write_text("\n".join(json.dumps(row) for row in keys.values()), encoding="utf8")
            form = dict(schema="mingli-paired-form/2", items=[], packet_sha256={})
            items, facts = {}, {}
            for cid, q, letters in zip(["C1", "C2", "C3"], ids, ["ABCD", "ABCD", "ABCDE"]):
                options = {c: f"option {c}" for c in letters}
                items[q] = dict(case_id=cid, question=q, options=options)
                mapping = {c: o for c, o in zip(letters, letters[::-1])}
                form["items"].append(dict(item_id=q, case_id=cid, year=2000, official_group=cid,
                                          display_to_option_id={c: f"{q}.{o}" for c, o in mapping.items()}))
                packet = dict(case_id=cid, questions=[dict(item_id=q, question=q,
                              options={c: options[o] for c, o in mapping.items()})])
                form["packet_sha256"][cid] = canonical_hash(packet)
                write_json(base / "packets" / (cid + ".json"), packet)
                facts[q] = dict(case_id=cid, accepted_count=len(keys[q]["accepted_answers"]), option_count=len(options))
            form["form_id"] = canonical_hash(form)
            write_json(base / "form.json", form)
            p = dict(seed=joint.SEED, schema="mingli-paired-joint/1", items=facts,
                     subsets={"toy": dict(item_count=3, groups=joint.partition(facts, "toy"),
                            keys_sha256=joint.key_digest(keys, ids), question_sha256=joint.question_digest(items))})

            def run(receipt, filename):
                path = base / filename
                write_json(path, receipt)
                return joint.score_form(p, "toy", base / "form.json", base / "keys.jsonl", path)

            rows = [dict(item_id=q, choice=c, status="answered") for q, c in zip(ids, ["B", "C", "A"])]
            batch = dict(form_id=form["form_id"], rows=rows)
            self.assertEqual(run(batch, "all.json")["group_hits"], 1)
            partial = run(dict(batch, rows=rows[:-1]), "missing.json")
            self.assertEqual((partial["item_hits"], partial["group_hits"], partial["group_planned"]), (2, 0, 1))
            with self.assertRaisesRegex(ValueError, "form"):
                run(dict(batch, form_id="other"), "cross_form.json")
            keys["X3"]["accepted_answers"] = ["D"]
            (base / "keys.jsonl").write_text("\n".join(json.dumps(row) for row in keys.values()), encoding="utf8")
            with self.assertRaisesRegex(ValueError, "keys"):
                run(batch, "wrong_key.json")
