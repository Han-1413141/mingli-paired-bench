import importlib.util
from datetime import datetime, timedelta, timezone
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1]/"scripts/build_archive_qizheng.py"
spec = importlib.util.spec_from_file_location("qizheng_archive_builder", SCRIPT)
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class ArchiveClockTests(unittest.TestCase):
    def test_paris_mean_time_and_minute_interface(self):
        # Constructed example, not an archival birth.
        src = dict(source_local="1907-02-05T06:00:00",nominal_utc="1907-02-05T05:50:39",
                   legal_offset_seconds=561)
        civil,utc,offset,represented=builder.time_parameters(src)
        self.assertEqual(offset,9)
        self.assertEqual(represented-utc,timedelta(seconds=21))
        self.assertEqual(civil,datetime(1907,2,5,6))

    def test_integral_summer_offset_passes_midnight(self):
        src = dict(source_local="1921-06-15T00:12:00",nominal_utc="1921-06-14T23:12:00",
                   legal_offset_seconds=3600)
        _,utc,offset,represented=builder.time_parameters(src)
        self.assertEqual(represented,datetime(1921,6,14,23,12,tzinfo=timezone.utc))
        self.assertEqual(utc,represented)
        self.assertEqual(offset,60)

    def test_inconsistent_utc_rejected(self):
        src = dict(source_local="1921-06-15T00:12:00",nominal_utc="1921-06-15T00:12:00",
                   legal_offset_seconds=3600)
        with self.assertRaises(ValueError):
            builder.time_parameters(src)
