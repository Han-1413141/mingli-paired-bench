"""Offline synthetic J2000 example. No contest records or external ephemeris files."""
from datetime import datetime, timezone
from importlib.util import find_spec
import unittest


@unittest.skipUnless(find_spec("astronomy") and find_spec("erfa") and find_spec("tzdata"),
                     "install the optional versions in docs/natal-migration.md")
class TestNatalMigration(unittest.TestCase):
    def test_tropical_and_sidereal_reference(self):
        from mingli_paired.natal_migration import HK_LAT, HK_LON, geometry, natal_chart, positions

        utc = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)
        t, asc, ayan, node = geometry(utc, HK_LAT, HK_LON)
        bodies = positions(t)
        # Independent synthetic Swiss Ephemeris 2.10 Moshier reference, JD 2451545 UT.
        for track, expected in (
            ("western", {"上升点": 129.7589112, "太阳": 280.3689197, "月亮": 223.3237754,
                         "水星": 271.8892750, "木星": 25.2530303, "冥王星": 251.4547088}),
            ("jyotish", {"上升点": 105.9056887, "太阳": 256.5156972, "月亮": 199.4705530,
                         "水星": 248.0360525, "木星": 1.3998078, "罗睺": 101.1874236})):
            chart = natal_chart(track, asc, ayan, node, bodies)
            self.assertEqual(len(chart["十二宫"]), 12)
            self.assertEqual(chart["上升点"]["星座"], chart["十二宫"][0]["星座"])
            for name, angle in expected.items():
                entry = chart["上升点"] if name == "上升点" else chart["星体"][name]
                self.assertLess(abs((entry["黄经度"] - angle + 180) % 360 - 180), 0.025)
            if track == "jyotish":
                self.assertEqual(len(chart["星体"]), 9)
                self.assertEqual((chart["月亮宿"], chart["宿足"]), ("Swati", 4))
                self.assertAlmostEqual((chart["星体"]["计都"]["黄经度"] -
                                        chart["星体"]["罗睺"]["黄经度"]) % 360, 180)
            else:
                self.assertEqual(len(chart["星体"]), 10)

    def test_daylight_saving_and_uncertain_branch(self):
        from mingli_paired.natal_migration import civil_time, compute_case
        # An invented noon-hour example on a different date from the contest records.
        birth = dict(year=1975, month=6, day=1, hour=12, minute=0, place="香港",
                     approximate=False, timezone="Asia/Hong_Kong", utc_offset="+09:00", dst=True)
        local, utc = civil_time(birth, {"offset_hours": 9})
        self.assertEqual(utc.hour, 3)
        self.assertIn("Chinese standard-time two-hour branch changes", compute_case(local, utc, 30)[1]["reasons"])
        with self.assertRaises(ValueError):
            civil_time({**birth, "utc_offset": "+08:00"}, {"offset_hours": 9})

    def test_public_descriptor_and_frozen_step_source(self):
        from pathlib import Path
        from mingli_paired.natal_migration import load_protocol
        directory = Path(__file__).resolve().parents[1] / "data" / "protocols"
        base, registration = load_protocol(directory / "natal-migration-public-v2.json")
        self.assertEqual(base["source_commit"], registration["source_commit"])
        self.assertEqual(registration["frozen_step_reference"]["handoff_sha256"],
                         "0f3bd06c2af2a5dae664f1ce7519f35d85143a21faf03a5e41dad5b431a76fce")
        self.assertEqual(set(registration["chart_engines"]),
                         {"mingli-agent-cli/0.4.0", "lunar-python/1.4.8 + iztro/2.6.5"})
        self.assertIsNone(load_protocol(directory / "natal-migration.json")[1])

    def test_reject_mislabeled_chart_data_and_changed_no_chart_packet(self):
        from copy import deepcopy
        from mingli_paired.natal_migration import confirm_materials
        from mingli_paired.views import canonical_hash
        cases = ["C901"]
        charts = {"bazi": "1" * 64, "ziwei": "2" * 64}
        rows = {"C901": dict(item_ids=["Q901"], charts_sha256=charts, shared_sha256="3" * 64,
                             packet_file_sha256={"no_chart": "4" * 64})}
        registration = dict(
            schema="natal-migration-public-protocol/2", source_commit="synthetic", base_protocol_sha256="x",
            case_ids=cases, question_count=1, frozen_step_reference={},
            shared_cohort_sha256=canonical_hash([["C901", ["Q901"], "3" * 64, "4" * 64]]),
            chart_engines={"example-1": {"content_sha256": canonical_hash([["C901", charts]])},
                           "example-2": {"content_sha256": "0" * 64}})
        ok = confirm_materials(cases, rows, 1, "example-1", registration)
        self.assertEqual(ok["chinese_chart_engine"], "example-1")
        with self.assertRaisesRegex(ValueError, "declared engine"):
            confirm_materials(cases, rows, 1, "example-2", registration)
        changed = deepcopy(rows)
        changed["C901"]["packet_file_sha256"]["no_chart"] = "9" * 64
        with self.assertRaisesRegex(ValueError, "No-chart"):
            confirm_materials(cases, changed, 1, "example-1", registration)
