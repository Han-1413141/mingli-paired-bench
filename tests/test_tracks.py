"""Registry-level checks. No third-party question text is needed."""
import unittest
from pathlib import Path

from mingli_paired.tracks import catalog

DATA = Path(__file__).resolve().parents[1] / "data"

class TrackReferences(unittest.TestCase):
    def test_membership_and_denominators(self):
        tracks=catalog(DATA)["tracks"]
        expected={"human_native_bazi":(80,46), "human_native_ziwei":(45,25), "human_paired100":(100,54), "human_paired_strict85":(85,46)}
        for name,(count,hits) in expected.items():
            track=tracks[name]
            self.assertEqual((len(set(track["item_ids"])),track["human_hits"],track["human_denominator"]),(count,hits,count))
        self.assertTrue(set(tracks["human_paired_strict85"]["item_ids"]) < set(tracks["human_paired100"]["item_ids"]))
        self.assertFalse(set(tracks["human_native_bazi"]["item_ids"]) & set(tracks["human_native_ziwei"]["item_ids"]))