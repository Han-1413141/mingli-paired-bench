"""Offline tests. Fixtures are two invented future records with no event or answer data."""
import hashlib
import importlib.util
import json
import os
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from mingli_paired.charts import (
    ChartError, TOOL_ALLOWLIST, build_chart_directory, json_bytes, portable_bazi, portable_ziwei,
    read_view, stated_time, tool_call, validate_view,
)

BASE = Path(__file__).resolve().parents[1] / "examples" / "synthetic" / "charts"
FICTION = dict(year=2051, month=4, day=14, hour=16, minute=19, gender="female",
               approximate=False, dst=False)


def fixture(track):
    return json.loads((BASE / track / "C901.json").read_bytes())


class ChartTests(unittest.TestCase):
    def test_signed_in_case_and_track(self):
        for cid in ("C901", "C902"):
            for track in TOOL_ALLOWLIST:
                chart = read_view(BASE, cid, track)
                self.assertEqual(tool_call(BASE, cid, track, TOOL_ALLOWLIST[track][0], {}), chart)
                self.assertEqual(set(chart), {"四柱", "大运"} if track == "bazi" else {"十二宫", "五行局"})
        with self.assertRaises(ChartError):
            validate_view(fixture("bazi"), "C902", "bazi")
        with self.assertRaises(ChartError):
            validate_view(fixture("ziwei"), "C901", "bazi")

    def test_no_general_tools_or_extra_parameters(self):
        for wrong_tool in ("read_ziwei_chart", "run_python", "chart_read", "web_search", "memory_get"):
            with self.assertRaises(ChartError):
                tool_call(BASE, "C901", "bazi", wrong_tool, {})
        for args in ({"case_id": "C902"}, {"track": "ziwei"}, {"year": 2076}):
            with self.assertRaises(ChartError):
                tool_call(BASE, "C901", "bazi", "read_bazi_chart", args)
        with self.assertRaises(ChartError):
            read_view(BASE, "../other", "ziwei")

    def test_structured_projection_rejects_cross_track_and_narrative_text(self):
        for name in ("四柱干支", "姓名", "题设", "参考答案", "阳历"):
            v = fixture("ziwei")
            v["chart"][name] = "多余"
            with self.assertRaises(ChartError):
                validate_view(v, "C901", "ziwei")
        for path, value in [
            (("十二宫", 0, "宫名"), "某人姓名"),
            (("十二宫", 0, "身宫"), 1),
            (("十二宫", 0, "大限"), [5, 99]),
        ]:
            v = fixture("ziwei")
            v["chart"][path[0]][path[1]][path[2]] = value
            with self.assertRaises(ChartError):
                validate_view(v, "C901", "ziwei")
        v = fixture("ziwei")
        star = next(s for p in v["chart"]["十二宫"] for s in p["主星"])
        star["亮度"] = "事件文字"
        with self.assertRaises(ChartError):
            validate_view(v, "C901", "ziwei")
        v = fixture("bazi")
        v["chart"]["四柱"]["day"] = "甲丑"
        with self.assertRaises(ChartError):
            validate_view(v, "C901", "bazi")

    def test_duplicate_palace_rejected(self):
        v = fixture("ziwei")
        v["chart"]["十二宫"][1] = deepcopy(v["chart"]["十二宫"][0])
        with self.assertRaises(ChartError):
            validate_view(v, "C901", "ziwei")

    def test_digest_verification(self):
        v = fixture("bazi")
        data = json_bytes(v)
        manifest = {"views": {"C901": {"bazi": hashlib.sha256(data).hexdigest()}}}
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "bazi").mkdir()
            (root / "index.json").write_bytes(json_bytes(manifest))
            path = root / "bazi" / "C901.json"
            path.write_bytes(data + b" ")
            with self.assertRaises(ChartError):
                read_view(root, "C901", "bazi")

    def test_unknown_time_and_explicit_dst(self):
        with self.assertRaises(ChartError):
            stated_time(dict(FICTION, hour=None))
        with self.assertRaises(ChartError):
            stated_time(dict(FICTION, minute=None))
        self.assertEqual(stated_time(dict(FICTION, dst=True, hour=0)).isoformat(), "2051-04-13T23:19:00")
        self.assertEqual(stated_time(dict(FICTION, dst=True, approximate=True)).hour, 16)
        self.assertEqual(stated_time(dict(FICTION, dst=None)).hour, 16)
        with TemporaryDirectory() as temp:
            cases = [{"case_id": "C901", "profile": {"gender": "female", "birth": dict(FICTION, hour=None)}}]
            info = build_chart_directory(cases, Path(temp) / "charts")
            self.assertEqual(info["views"], {})
            self.assertEqual(info["skipped"], {"C901": "missing_date_or_time"})

    @unittest.skipUnless(importlib.util.find_spec("lunar_python"), "需要可选的八字排盘依赖")
    def test_recompute_invented_bazi(self):
        self.assertEqual(portable_bazi("C901", FICTION), fixture("bazi"))

    @unittest.skipUnless(os.environ.get("MINGLI_TEST_NODE_DIR"), "需要提供已安装 iztro 的目录")
    def test_recompute_invented_ziwei(self):
        self.assertEqual(portable_ziwei("C901", FICTION, os.environ["MINGLI_TEST_NODE_DIR"]), fixture("ziwei"))


if __name__ == "__main__":
    unittest.main()
