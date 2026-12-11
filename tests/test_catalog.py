"""Offline tests for source identity, denominators and local-only metadata."""
import base64
import json
import os
from pathlib import Path
import tempfile
import unittest

from mingli_paired.catalog import build_catalog, main


ROOT = Path(__file__).resolve().parents[1]


def write_rows(path, records):
    with path.open("w", encoding="utf-8") as stream:
        for row in records:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")


def bundle(root, namespace, items, keys=None):
    path = root / namespace
    path.mkdir()
    write_rows(path / "cases.jsonl", [
        dict(case_id="C1", profile={"birth": {"year": 2001, "month": 1, "day": 1}})])
    write_rows(path / "items.jsonl", items)
    if keys is not None:
        write_rows(path / "keys.jsonl", keys)
    return dict(namespace=namespace, path=namespace)


def item(qid, question="Synthetic stem", **fields):
    return dict(case_id="C1", item_id=qid, question=question,
                options={"A": "north", "B": "south"}, **fields)


class CatalogTests(unittest.TestCase):
    def test_views_one_original_and_weighted_denominators(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            base = item("1/2", weight=8)
            permuted = dict(base, item_id="shifted", original_item_id="1/2",
                            options={"A": "south", "B": "north"})
            other_track = dict(base, item_id="second-chart", original_item_id="1/2")
            source = bundle(root, "source", [other_track, base, permuted,
                            dict(case_id="C1", item_id="written", response_format="written", weight=14)],
                            [{"item_id": "1/2", "answer": "A"},
                             {"item_id": "shifted", "answer": "B"}])
            source["events"] = {"all": {"questions": 2, "official_max": 22, "official_unit": "points"}}
            summary, local = build_catalog({"sources": [source]}, root)
            group = summary["sources"]["source"]["events"]["all"]
            self.assertEqual((group["original_questions"], group["open"]), (2, 1))
            self.assertEqual((group["official_max"], group["keyed_possible_points"]), (22, 8))
            choice = next(q for q in local["items"] if q["status"] == "keyed_choice")
            self.assertEqual(choice["id"], "source/item/1%2F2")
            self.assertEqual(set(choice["row_ids"]), {"shifted", "second-chart", "1/2"})

    def test_aliases_preserve_source_denominators_and_ambiguity(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            sources = []
            for ns in ("a", "b", "c"):
                row = item("same-id", weight=2 if ns == "b" else 1)
                if ns != "c":
                    row["origin_ref"] = "original-source:edition:17"
                sources.append(bundle(root, ns, [row], [{"item_id": "same-id", "answer": "A"}]))
            summary, local = build_catalog({"sources": sources}, root)
            self.assertEqual((summary["source_questions"], summary["distinct_original_questions"]), (3, 2))
            self.assertEqual([summary[k] for k in ("confirmed_alias_groups", "candidate_wording_groups",
                                                  "candidate_birth_date_groups")], [1, 1, 1])
            self.assertEqual(summary["sources"]["b"]["keyed_possible_points"], 2)
            self.assertEqual(local["confirmed_aliases"], [["a/item/same-id", "b/item/same-id"]])
            self.assertNotIn("Synthetic stem", json.dumps([summary, local]))
            self.assertNotIn("north", json.dumps([summary, local]))
            self.assertNotIn("2001", json.dumps([summary, local]))
            summary, _ = build_catalog({"sources": sources, "confirmed_aliases":
                [["b/item/same-id", "c/item/same-id"]]}, root)
            self.assertEqual(summary["distinct_original_questions"], 1)
            self.assertEqual(summary["candidate_wording_groups"], 0)

    def test_lecture_hits_and_official_points_remain_separate(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            fixed = bundle(root, "written", [item("Q", weight=10)], [{"item_id": "Q", "answer": "A"}])
            lecture = bundle(root, "audio", [item("Q", "lecture", weight=1)], [{"item_id": "Q", "answer": "B"}])
            fixed["source_family"] = lecture["source_family"] = "one-contest"
            lecture.update(weight_basis="correct_count_only", answer_evidence="oral_solution",
                           events={"all": {"questions": 1, "official_max": 85, "official_unit": "points",
                                           "reported_aggregate": {"points": 85, "entrants_at_score": 2}}})
            summary, index = build_catalog({"sources": [fixed, lecture]}, root)
            self.assertEqual((summary["source_families"], summary["source_batches"]), (1, 2))
            event = summary["sources"]["audio"]["events"]["all"]
            self.assertEqual(event["keyed_choice"], 1)
            self.assertIsNone(event["keyed_possible_points"])
            self.assertEqual(event["official_max"], 85)
            self.assertEqual(event["reported_aggregate"]["entrants_at_score"], 2)
            self.assertIsNone(next(q["weight"] for q in index["items"] if q["source"] == "audio"))

    def test_image_only_paper_counts_images_and_checks_positions(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            images = root / "candidate"
            for d in ("candidate/charts", "candidate/questions", "judge"):
                (root / d).mkdir(parents=True)
            png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+dWQAAAABJRU5ErkJggg==")
            (images / "charts/C.png").write_bytes(png)
            (images / "questions/Q.png").write_bytes(png)
            (images / "items.json").write_text(json.dumps([dict(item_id="Q", case_id="C", chart="charts/C.png",
                question="questions/Q.png", prior_item_id=None)]), encoding="utf-8")
            (root / "judge/key.json").write_text('{"Q":{"correct_position":3}}', encoding="utf-8")
            src = dict(namespace="images", format="image_four_positions", weight_basis="correct_count_only")
            summary, _ = build_catalog({"sources": [src]}, root)
            stats = summary["sources"]["images"]
            self.assertEqual((stats["keyed_choice"], stats["materialized_image_prompts"], stats["materialized_stems"]), (1, 1, 0))
            self.assertIsNone(stats["keyed_possible_points"])
            src["position_key_sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "fingerprint"):
                build_catalog({"sources": [src]}, root)
            (root / "judge/key.json").write_text('{"Q":{"correct_position":5}}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid position"):
                build_catalog({"sources": [src]}, root)

    def test_structured_fields_have_separate_points_and_question_counts(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            fields = ["category", "year"]
            row = dict(item_id="Q", case_id="C1", question="Synthetic question", response_fields=fields)
            key = dict(item_id="Q", category="sample", year="sample year")
            src = bundle(root, "two-fields", [row], [key])
            src["structured_field_weights"] = {"category": 5, "year": 15}
            summary, _ = build_catalog({"sources": [src]}, root)
            group = summary["sources"]["two-fields"]
            self.assertEqual((group["original_questions"], group["keyed_choice"],
                              group["keyed_structured"], group["structured_possible_points"]),
                             (1, 0, 1, 20))
            self.assertIsNone(group["keyed_possible_points"])
            write_rows(root / "two-fields/keys.jsonl", [dict(item_id="Q", category="sample")])
            with self.assertRaisesRegex(ValueError, "Incomplete structured key"):
                build_catalog({"sources": [src]}, root)

    def test_optional_keys_and_explicit_exclusions(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = bundle(root, "a", [item("k"), item("missing-label", catalog_status="excluded"),
                                        item("qualitative", response_format="free_text")])
            summary, _ = build_catalog({"sources": [source]}, root)
            self.assertEqual(summary["distinct_by_status"],
                             dict(keyed_choice=0, keyed_structured=0, open=1, no_metric=1, excluded=1, mixed=0))
            self.assertIsNone(summary["sources"]["a"]["keyed_possible_points"])
            self.assertIsNone(summary["sources"]["a"]["events"]["all"]["official_max"])

    def test_invalid_keys_views_and_namespaces(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = bundle(root, "a", [item("Q")], [{"item_id": "orphan", "answer": "A"}])
            cfg = {"sources": [source]}
            with self.assertRaisesRegex(ValueError, "Orphan"):
                build_catalog(cfg, root)
            write_rows(root / "a/keys.jsonl", [{"item_id": "Q", "answer": "Z"}])
            with self.assertRaisesRegex(ValueError, "Invalid choice key"):
                build_catalog(cfg, root)
            write_rows(root / "a/keys.jsonl", [{"item_id": "Q", "answer": "A"}])
            with self.assertRaisesRegex(ValueError, "Duplicate namespace"):
                build_catalog({"sources": [source, source]}, root)
            with self.assertRaisesRegex(ValueError, "Same item stream"):
                build_catalog({"sources": [source, dict(source, namespace="b")]}, root)
            write_rows(root / "a/items.jsonl", [item("Q"), item("copy", "Different", original_item_id="Q")])
            with self.assertRaisesRegex(ValueError, "Conflicting forms"):
                build_catalog(cfg, root)
            write_rows(root / "a/items.jsonl", [dict(item("Q"), case_id="unknown")])
            with self.assertRaisesRegex(ValueError, "Unknown case"):
                build_catalog(cfg, root)

    def test_capacity_1000_synthetic_ids_and_2000_view_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            sources = []
            for shard in range(4):
                items, keys = [], []
                for n in range(250):
                    qid = f"Q{n}"
                    base = item(qid, f"Synthetic {shard} question {n}")
                    items.extend([base, dict(base, item_id=qid + "-alt", original_item_id=qid)])
                    keys.append(dict(item_id=qid, answer="A"))
                sources.append(bundle(root, f"synthetic-{shard}", items, keys))
            summary, local = build_catalog({"sources": sources}, root)
            self.assertEqual(len({q["canonical_id"] for q in local["items"]}), 1000)
            self.assertEqual(summary["distinct_by_status"]["keyed_choice"], 1000)
            self.assertEqual(sum(len(q["row_ids"]) for q in local["items"]), 2000)
            self.assertEqual(summary["candidate_wording_groups"], 0)

    def test_command_line_extra_sources(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for ns in ("a", "b"):
                bundle(root, ns, [item("Q", ns)])
            report = root / "output.json"
            main(["--root", str(root), "--source", "a=a", "--source", "b=b", "--summary", str(report)])
            self.assertEqual(json.loads(report.read_bytes())["distinct_original_questions"], 2)

    @unittest.skipUnless(os.environ.get("MINGLI_CATALOG_ROOT"), "requires local reconstructed sources")
    def test_real_materialized_counts_match_published_snapshot(self):
        spec = json.loads((ROOT / "data/sources/catalog-spec.json").read_bytes())
        summary, _ = build_catalog(spec, Path(os.environ["MINGLI_CATALOG_ROOT"]))
        expected = json.loads((ROOT / "data/sources/catalog-counts.json").read_bytes())
        self.assertEqual(summary, expected)


if __name__ == "__main__":
    unittest.main()
