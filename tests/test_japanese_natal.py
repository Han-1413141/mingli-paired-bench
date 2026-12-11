"""Published birth-star examples, midnight dates, and solar term boundaries."""

from datetime import date, datetime, timezone
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


@unittest.skipUnless(
    find_spec("astronomy") and find_spec("korean_lunar_calendar"),
    "Install the migration dependencies",
)
class JapaneseNatal(unittest.TestCase):
    def test_nine_star_sources(self):
        from mingli_paired.japanese_natal import nine_star

        for parts, expected in [
            ((1928, 1, 20), ("一白水星", "六白金星")),
            ((1915, 2, 15), ("四绿木星", "八白土星")),
            ((1990, 5, 15), ("一白水星", "五黄土星")),
        ]:
            self.assertEqual(
                tuple(nine_star(datetime(*parts, tzinfo=timezone.utc)).values()),
                expected,
            )

    def test_lichun_transition_instant(self):
        from mingli_paired.japanese_natal import nine_star

        before = datetime(2024, 2, 4, 8, 26, tzinfo=timezone.utc)
        after = before.replace(minute=28)
        self.assertEqual(
            nine_star(before), {"本命星": "四绿木星", "月命星": "六白金星"}
        )
        self.assertEqual(nine_star(after), {"本命星": "三碧木星", "月命星": "五黄土星"})

    def test_jingfeng_and_naoj(self):
        from mingli_paired.japanese_natal import mansion

        for m, d, s in (
            (2, 5, "毕宿"),
            (8, 15, "娄宿"),
            (9, 13, "娄宿"),
            (9, 16, "毕宿"),
            (12, 30, "室宿"),
        ):
            self.assertEqual(mansion(m, d), s)
        self.assertEqual(mansion(6, 1), mansion(6, 28))

    def test_civil_date_calendar_boundaries(self):
        from mingli_paired.japanese_natal import JapaneseCalendar, file_hash

        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "months.json"
            p.write_text(
                '[["1986-10-04",9,false],["1986-11-02",10,false]]', encoding="ascii"
            )
            cal = JapaneseCalendar(p, file_hash(p))
            self.assertEqual(cal.convert(date(1986, 10, 19)), (9, 16, False))
            self.assertEqual(cal.chart(date(1986, 10, 19)), {"本命宿": "毕宿"})
            with self.assertRaises(ValueError):
                cal.convert(date(1986, 11, 3))
