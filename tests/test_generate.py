import os
import unittest
from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

import generate


class WallpaperDateTests(unittest.TestCase):
    def test_december_tenth_has_twenty_one_days_left(self):
        now = datetime(2026, 12, 10, 0, 5, tzinfo=ZoneInfo("Europe/Moscow"))
        self.assertEqual(generate.countdown_days(now), 21)

    def test_december_ninth_has_twenty_two_days_left(self):
        now = datetime(2026, 12, 9, 23, 59, tzinfo=ZoneInfo("Europe/Moscow"))
        self.assertEqual(generate.countdown_days(now), 22)

    def test_december_thirty_first_has_zero_days_left(self):
        now = datetime(2026, 12, 31, 12, 0, tzinfo=ZoneInfo("Europe/Moscow"))
        self.assertEqual(generate.countdown_days(now), 0)

    def test_leap_year_uses_366_days(self):
        now = datetime(2024, 12, 30, 12, 0, tzinfo=ZoneInfo("Europe/Moscow"))
        self.assertEqual(generate.countdown_days(now), 1)

    def test_fake_date_is_parsed_in_configured_timezone(self):
        with patch.dict(os.environ, {"FAKE_DATE": "2026-12-10", "TIME_ZONE": "Europe/Moscow"}):
            result = generate.now_local()
        self.assertEqual(result.date().isoformat(), "2026-12-10")
        self.assertEqual(result.hour, 12)
        self.assertEqual(str(result.tzinfo), "Europe/Moscow")

    def test_invalid_fake_date_fails_loudly(self):
        with patch.dict(os.environ, {"FAKE_DATE": "10.12.2026"}):
            with self.assertRaises(ValueError):
                generate.now_local()


if __name__ == "__main__":
    unittest.main()
