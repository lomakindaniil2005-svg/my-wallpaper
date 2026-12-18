import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from wallpaper_dates import target_date, is_newer_date

MSK = ZoneInfo("Europe/Moscow")


class PublicationDateTests(unittest.TestCase):
    def test_before_cutoff_targets_today(self):
        self.assertEqual(target_date(datetime(2026, 12, 16, 23, 9, tzinfo=MSK)).isoformat(), "2026-12-16")

    def test_at_cutoff_targets_tomorrow(self):
        self.assertEqual(target_date(datetime(2026, 12, 16, 23, 10, tzinfo=MSK)).isoformat(), "2026-12-17")

    def test_after_cutoff_targets_tomorrow(self):
        self.assertEqual(target_date(datetime(2026, 12, 16, 23, 59, tzinfo=MSK)).isoformat(), "2026-12-17")

    def test_timezone_conversion_uses_moscow_time(self):
        from datetime import timezone
        self.assertEqual(target_date(datetime(2026, 12, 16, 20, 10, tzinfo=timezone.utc)).isoformat(), "2026-12-17")

    def test_newer_manifest_is_detected(self):
        self.assertTrue(is_newer_date("2026-12-18", "2026-12-17"))
        self.assertFalse(is_newer_date("2026-12-17", "2026-12-17"))
        self.assertFalse(is_newer_date("2026-12-16", "2026-12-17"))


if __name__ == "__main__":
    unittest.main()
