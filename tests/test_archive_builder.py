import hashlib
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

from PIL import Image, PngImagePlugin

import build_archive
import generate
from build_archive import add_months, date_range


class RollingArchiveDateTests(unittest.TestCase):
    def test_twelve_month_horizon_from_december(self):
        self.assertEqual(add_months(date(2026, 12, 12), 12), date(2027, 12, 12))

    def test_month_end_clamps_leap_day(self):
        self.assertEqual(add_months(date(2027, 8, 31), 6), date(2028, 2, 29))

    def test_july_first_extension_covers_through_june_thirtieth(self):
        self.assertEqual(add_months(date(2027, 7, 1), 12).replace(day=1), date(2028, 7, 1))

    def test_date_range_is_inclusive(self):
        self.assertEqual(list(date_range(date(2026, 12, 30), date(2027, 1, 2))), [
            date(2026, 12, 30), date(2026, 12, 31), date(2027, 1, 1), date(2027, 1, 2)
        ])

    def test_legacy_archive_png_without_countdown_metadata_is_regenerated(self):
        target = date(2026, 12, 31)
        moment = datetime(2026, 12, 31, 12, tzinfo=ZoneInfo("Europe/Moscow"))
        expected = str(generate.countdown_days(moment))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / "archive" / "2026" / "wallpaper-2026-12-31.png"
            path.parent.mkdir(parents=True)
            with patch.object(build_archive, "ROOT", root):
                def write_png(include_countdown):
                    info = PngImagePlugin.PngInfo()
                    info.add_text("wallpaper_date", target.isoformat())
                    info.add_text("timezone", "Europe/Moscow")
                    if include_countdown:
                        info.add_text("days_remaining", expected)
                    Image.new("RGB", (generate.WIDTH, generate.HEIGHT), (0, 0, 0)).save(path, pnginfo=info)
                    data = path.read_bytes()
                    return {"date": target.isoformat(), "path": path.relative_to(root).as_posix(),
                            "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                self.assertFalse(build_archive.valid_existing_entry(write_png(False), target))
                self.assertTrue(build_archive.valid_existing_entry(write_png(True), target))


if __name__ == "__main__":
    unittest.main()
