import json
import os
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

import generate

MSK = ZoneInfo("Europe/Moscow")


class WallpaperDateTests(unittest.TestCase):
    def test_december_tenth_has_twenty_two_days_until_new_year(self):
        self.assertEqual(generate.countdown_days(datetime(2026, 12, 10, 0, 5, tzinfo=MSK)), 22)

    def test_december_ninth_has_twenty_three_days_until_new_year(self):
        self.assertEqual(generate.countdown_days(datetime(2026, 12, 9, 23, 59, tzinfo=MSK)), 23)

    def test_december_thirty_first_has_one_day_until_new_year(self):
        self.assertEqual(generate.countdown_days(datetime(2026, 12, 31, 12, 0, tzinfo=MSK)), 1)

    def test_january_first_counts_to_the_following_new_year(self):
        self.assertEqual(generate.countdown_days(datetime(2027, 1, 1, 0, 1, tzinfo=MSK)), 365)

    def test_leap_year_december_thirty_first_has_one_day_left(self):
        self.assertEqual(generate.countdown_days(datetime(2024, 12, 31, 23, 59, tzinfo=MSK)), 1)

    def test_leap_year_january_first_counts_366_days(self):
        self.assertEqual(generate.countdown_days(datetime(2024, 1, 1, 0, 1, tzinfo=MSK)), 366)

    def test_midnight_transition_uses_the_moscow_calendar_date(self):
        before = datetime(2026, 12, 31, 23, 59, tzinfo=MSK)
        after = datetime(2027, 1, 1, 0, 1, tzinfo=MSK)
        self.assertEqual(generate.countdown_days(before), 1)
        self.assertEqual(generate.countdown_days(after), 365)

    def test_fake_date_is_parsed_in_configured_timezone(self):
        with patch.dict(os.environ, {"FAKE_DATE": "2026-12-10", "TIME_ZONE": "Europe/Moscow"}):
            result = generate.now_local()
        self.assertEqual(result.date().isoformat(), "2026-12-10")
        self.assertEqual(result.hour, 12)
        self.assertEqual(str(result.tzinfo), "Europe/Moscow")

    def test_last_success_heartbeat_is_valid_json(self):
        path = Path(__file__).parents[1] / ".github" / "wallpaper" / "last-success.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data["timezone"], "Europe/Moscow")
        self.assertIn(data["publication_step_status"], {"success", "failure", "not_reached"})
        self.assertTrue(data["workflow_run_id"])

    def test_invalid_fake_date_fails_loudly(self):
        with patch.dict(os.environ, {"FAKE_DATE": "10.12.2026"}):
            with self.assertRaises(ValueError):
                generate.now_local()


if __name__ == "__main__":
    unittest.main()
