"""Synthetic J2000 chart. No contest birth or answer data."""
from datetime import datetime, timezone
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from mingli_paired.qizheng import compile_archive, project, purple, run_engine


class QizhengTests(unittest.TestCase):
    def test_purple_epoch(self):
        self.assertEqual(purple(datetime(1975,3,13,16,tzinfo=timezone.utc)),230.5)
        self.assertAlmostEqual(purple(datetime(2000,1,1,12,tzinfo=timezone.utc)),189.4090497,6)

    def test_unregistered_source_rejected_before_compilation(self):
        with TemporaryDirectory() as folder:
            folder=Path(folder)
            archive=folder/"invalid.zip"
            archive.write_bytes(b"not the registered software")
            with self.assertRaises(ValueError):
                compile_archive(archive,folder)

    @unittest.skipUnless(os.environ.get("QIZHENG_SOURCE_ZIP"), "optional registered Moira source archive required")
    def test_actual_j2000_synthetic_chart(self):
        with TemporaryDirectory() as folder:
            engine=compile_archive(Path(os.environ["QIZHENG_SOURCE_ZIP"]),Path(folder))
            mock=run_engine(engine,datetime(2000,1,1,20),480,"male")
        result=project(mock, datetime(2000,1,1,12,tzinfo=timezone.utc))
        self.assertEqual(set(result),{"盘式","命度","身度","十二宫","十一曜"})
        self.assertEqual(result["命度"]["宫支"],"未")
        # Independent Moshier tropical positions for the standard J2000 instant.
        for star,deg in {"太阳":280.3689197,"太阴":223.3237754,"水星":271.8892750,"木星":25.2530303,
                         "计都":123.9528954,"罗睺":303.9528954,"月孛":263.4643327,"紫炁":189.4090497}.items():
            self.assertAlmostEqual(result["十一曜"][star]["黄经"],deg,delta=0.015)
        self.assertEqual(result["十一曜"]["太阴"]["宿"],"亢")
        mock["stars"][0]["mansion"]="角木"
        with self.assertRaises(ValueError):
            project(mock,datetime(2000,1,1,12,tzinfo=timezone.utc))
