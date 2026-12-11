"""Overseas civil clock and Chinese calendar boundary regressions."""

import importlib.util
import shutil
import unittest
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEPS = ("astronomy", "lunar_python", "sxtwl")


@unittest.skipUnless(
    all(importlib.util.find_spec(dep) for dep in DEPS),
    "Install the dependencies for archived French Chinese charts",
)
class FrenchArchiveCharts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location(
            "build_archive_chinese", ROOT / "scripts/build_archive_chinese.py"
        )
        cls.charts = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.charts)

    def test_paris_li_chun_uses_the_same_instant(self):
        engine = self.charts
        # Both instants fall in Paris's Chen hour. Lunar-python's Li Chun falls
        # between them at 16:27:07 on its fixed UTC+8 reference.
        birth = datetime(2024, 2, 4, 8, 26)
        pairs = []
        for utc in [birth, birth + timedelta(minutes=2)]:
            local, apparent = engine.local_solar_clocks(utc, 48.86, 2.35)
            self.assertEqual(local, utc + timedelta(minutes=9, seconds=24))
            self.assertLess(abs((apparent - local).total_seconds() + 14 * 60), 60)
            pairs.append(engine.bazi_chart(local, utc, "男")["四柱"])
        self.assertEqual(
            [(p["year"], p["month"]) for p in pairs],
            [("癸卯", "乙丑"), ("甲辰", "丙寅")],
        )
        self.assertEqual([(p["day"], p["hour"]) for p in pairs], [("戊戌", "丙辰")] * 2)

    def test_historical_legal_offset_applied_once(self):
        engine = self.charts
        example = {
            "record": {
                "ogid": "synthetic",
                "birth_source": {"CY": "FR", "DATE": "1900-05-02 13:00"},
            },
            "clock_validation": {
                "ogid": "synthetic",
                "country": "FR",
                "clock_supported": True,
                "local_clock": "1900-05-02T13:00:00",
                "nominal_utc": "1900-05-02T12:50:39",
                "offset_seconds": 561,
                "chart_lon": 2,
                "chart_lat": 47,
                "time_standard": "PMT",
                "source_id": "fixture",
                "record_minute_class": "whole_hour",
                "chart_coordinate_source": "fixture",
            },
        }
        utc, mean, audit = engine.input_times(example)
        self.assertEqual(utc, datetime(1900, 5, 2, 12, 50, 39))
        self.assertEqual(mean, datetime(1900, 5, 2, 12, 58, 39))
        self.assertTrue(audit["quarter_hour_changes_hour_branch"])
        example["clock_validation"]["offset_seconds"] = 3600
        with self.assertRaisesRegex(ValueError, "legal clock"):
            engine.input_times(example)

        example["record"]["birth_source"]["CY"] = "BE"
        example["clock_validation"].update(
            country="BE", offset_seconds=0, time_standard="WET",
            nominal_utc="1900-05-02T13:00:00", chart_lon=4 + 20 / 60,
            chart_lat=50 + 50 / 60,
        )
        utc, mean, audit = engine.input_times(example)
        self.assertEqual(utc, datetime(1900, 5, 2, 13, 0))
        self.assertEqual(mean, datetime(1900, 5, 2, 13, 17, 20))
        example["clock_validation"]["country"] = "FR"
        with self.assertRaisesRegex(ValueError, "different country"):
            engine.input_times(example)

    @unittest.skipUnless(
        shutil.which("node") and (ROOT / "node_modules/iztro").is_dir(),
        "Install the repository's npm lockfile",
    )
    def test_late_zi_hour_advances_the_lunar_date(self):
        engine = self.charts
        before = datetime(1893, 10, 26, 22, 59)
        late = before + timedelta(minutes=1)
        tomorrow = late + timedelta(hours=1)
        clocks = [before, late, tomorrow]
        inputs = [
            {
                "item_id": str(i),
                "date": c.date().isoformat(),
                "hour_index": engine.hour_index(c),
                "sex": "女",
            }
            for i, c in enumerate(clocks)
        ]
        reference = [engine.alternate_lunar_date(c) for c in clocks]
        results = engine.ziwei_batch(inputs, ROOT / "scripts/archive_ziwei.cjs")
        self.assertEqual([r["lunar_date"] for r in results], reference)
        self.assertEqual(reference[0], [1893, 9, 17, False])
        self.assertEqual(reference[1:], [[1893, 9, 18, False]] * 2)
        self.assertEqual(results[1]["chart"], results[2]["chart"])
