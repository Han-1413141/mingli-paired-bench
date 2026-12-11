import unittest
import json
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from mingli_paired.views import canonical_hash, read_json, write_json


@unittest.skipUnless(find_spec("korean_lunar_calendar"), "Install korean-lunar-calendar==0.3.1")
class DangSajuExamples(unittest.TestCase):
    def test_matched_packets_ignore_other_engines_and_detect_coordinated_changes(self):
        from mingli_paired.dangsaju import file_hash, matched_baselines

        with TemporaryDirectory() as temp:
            root = Path(temp)
            packets = root / "forms" / "no_chart" / "packets"
            packets.mkdir(parents=True)
            cid = "SYN001"
            file = packets / f"{cid}.json"
            shared = {"case_id": cid, "questions": [{"item_id": "Q001", "question": "甲？"}]}
            write_json(file, dict(**shared, chart=None))
            ids = ["Q001"]
            digest = file_hash(file)
            committed = canonical_hash([[cid, ids, canonical_hash(shared), digest]])
            case = {"item_ids": ids, "shared_sha256": canonical_hash(shared),
                    "packet_file_sha256": {"no_chart": digest}}
            manifest = {"schema": "natal-migration/1", "case_ids": [cid], "cases": {cid: case}}
            handoff = root / "handoff.json"
            with patch("mingli_paired.dangsaju.NO_CHART_COHORT_SHA256", committed):
                for engine in ("private", "public"):
                    manifest["chart_methods"] = {"bazi": engine}
                    handoff.write_text(json.dumps(manifest), encoding="utf-8")
                    self.assertEqual(matched_baselines(root)[0][1], shared)

                # Both the question and its self-reported hashes can change together.
                shared["questions"][0]["question"] = "乙？"
                file.write_text(json.dumps(dict(**shared, chart=None)), encoding="utf-8")
                case["shared_sha256"] = canonical_hash(shared)
                case["packet_file_sha256"]["no_chart"] = file_hash(file)
                handoff.write_text(json.dumps(manifest), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "frozen six-case"):
                    matched_baselines(root)

    def test_independently_published_star_sequences(self):
        from mingli_paired.dangsaju import twelve_stars

        examples = read_json(Path(__file__).parents[1] / "data/protocols/dangsaju.json")["worked_examples"]
        for (example, inputs) in zip(examples, [(5, 3, 4, 4), (6, 3, 8, 6)], strict=True):
            with self.subTest(id=example["id"]):
                self.assertEqual(list(twelve_stars(*inputs).values()), example["expected"])

    def test_dst_crosses_date_and_leap_month(self):
        from mingli_paired.dangsaju import chart_for_birth

        exact = dict(year=2017, month=6, day=24, hour=0, minute=30, approximate=False, dst=True)
        stated = dict(year=2017, month=6, day=23, time_raw="子时", approximate=True, dst=True)
        self.assertEqual(chart_for_birth(exact), chart_for_birth(stated))
        # Library example: June 24 is leap fifth month day 1 in a rooster year.
        in_leap_month = dict(year=2017, month=6, day=24, time_raw="子时", approximate=True, dst=False)
        self.assertEqual(list(chart_for_birth(in_leap_month).values()), ["天刃", "天厄", "天厄", "天厄"])
