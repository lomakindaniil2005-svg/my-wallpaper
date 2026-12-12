import unittest
from datetime import date

from build_archive import add_months, date_range


class RollingArchiveDateTests(unittest.TestCase):
    def test_eighteen_month_horizon_from_december(self):
        start = date(2026, 12, 12)
        end = add_months(start, 18)
        self.assertEqual(end, date(2028, 6, 12))

    def test_month_end_clamps_leap_day(self):
        self.assertEqual(add_months(date(2027, 8, 31), 6), date(2028, 2, 29))

    def test_january_first_extension_covers_through_june_thirtieth(self):
        start = date(2027, 1, 1)
        end = add_months(start, 18)
        self.assertEqual(end.replace(day=1), date(2028, 7, 1))

    def test_date_range_is_inclusive(self):
        self.assertEqual(
            list(date_range(date(2026, 12, 30), date(2027, 1, 2))),
            [date(2026, 12, 30), date(2026, 12, 31),
             date(2027, 1, 1), date(2027, 1, 2)]
        )


if __name__ == "__main__":
    unittest.main()
