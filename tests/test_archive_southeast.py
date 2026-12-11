from datetime import datetime, timedelta
import unittest
import importlib.util
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "scripts/build_archive_southeast.py"


def audit(archive, moment):
    # A synthetic Paris civil clock with the pre-1911 9m21s offset.
    offset = timedelta(minutes=9, seconds=21)
    rule = {
        "clock_supported": True, "ogid": "fixture", "local_clock": moment.isoformat(),
        "nominal_utc": (moment - offset).isoformat(), "offset_seconds": 561,
        "country":"FR","status":"national_legal_basis","time_standard":"PMT",
        "chart_lat":48.85,"chart_lon":2.35,"independent_commune":{"lat":48.85,"lon":2.35},
        "record_minute_class":"whole_hour",
    }
    row = {"record":{"ogid":"fixture","birth_source":{"DATE":moment.isoformat()}},"clock_validation":rule}
    return archive.assess(row, [(2.33,48.83),(2.37,48.87)])[1]


@unittest.skipUnless(importlib.util.find_spec("astronomy"), "Install the migration extra")
class ArchiveSoutheastBoundaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("archive_southeast", MODULE)
        cls.archive = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.archive)

    def test_solar_days_remain_constant_at_civil_midnight(self):
        observed = audit(self.archive, datetime(1905, 2, 1))
        self.assertEqual(observed["stable"][30], {"weton":True, "pawukon":True, "mahabote":False})
        self.assertEqual(observed["offset_seconds"], 561)

    def test_wednesday_noon_remains_sensitive_only_in_mahabote(self):
        observed = audit(self.archive, datetime(1905, 2, 1, 12))
        self.assertEqual(observed["stable"][30], {"weton":True, "pawukon":True, "mahabote":False})
