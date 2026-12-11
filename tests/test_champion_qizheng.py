"""Synthetic tests for uncertainty and non-disclosure in the champion range chart."""
import importlib.util
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))

@unittest.skipUnless(importlib.util.find_spec("astronomy") and importlib.util.find_spec("tzdata"),
                     "Install the optional astronomy-engine and tzdata dependencies")
class ChampionQizhengTests(unittest.TestCase):
    def setUp(self):
        import build_champion_qizheng as build
        import champion_qizheng_minutes as minutes
        self.build=build
        self.minutes=minutes

    def test_branch_band_and_clock_windows(self):
        r=self.minutes.time_range
        self.assertEqual(r("C006",{"time_raw":"丑时"}),list(range(60,180)))
        self.assertEqual(r("C024",{"time_raw":"戌时"}),list(range(1140,1320)))
        self.assertEqual(r("C029",{"time_raw":"18:00"}),list(range(1050,1111)))
        with self.assertRaises(ValueError):
            r("C004",{"time_raw":""})

    def test_circular_longitude_and_lodge_edges(self):
        starts=[360*i/28 for i in range(28)]
        p=self.build.Position()
        p.update(0.001,starts,[])
        view=p.view()
        self.assertEqual(set(view["宫支"]),{"亥","戌"})
        self.assertEqual(set(view["宿及入宿度"]),{"娄","奎"})
        self.assertIsNone(view["宫位"])
        self.assertEqual(view["黄经"],["0.0–0.1°","359.9–360.0°"])

    def test_sunrise_candidates_change_near_two_hour_boundary(self):
        from datetime import date
        box=(113.8,114.6,22.1,22.6)
        branches=self.build.sunrise_branches(date(2000,1,1),480,box)
        self.assertIn(3,branches)
        self.assertIn(4,branches)

    def test_west_and_east_malaysia_without_birthplace_guess(self):
        from importlib.metadata import version
        if version("tzdata")!="2025.2":
            self.skipTest("The historical clock test needs the protocol tzdata==2025.2")
        birth={"year":1959,"month":1,"day":2,"time_raw":"亥时",
               "timezone":"Asia/Kuala_Lumpur","utc_offset":"+07:30","place":"马来西亚"}
        rows=self.minutes.inputs("C027",{"profile":{"birth":birth}})
        self.assertEqual({450,480},{o for _,o in rows})
        self.assertEqual(240,len(rows))
        self.assertNotIn(birth["place"],self.minutes.BOX)

if __name__=="__main__":
    unittest.main()
