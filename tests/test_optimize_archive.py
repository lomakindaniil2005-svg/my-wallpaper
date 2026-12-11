import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw

import optimize_archive


class ArchiveOptimizationTests(unittest.TestCase):
    def make_png(self, path):
        image = Image.new("RGB", (1320, 2868), (8, 8, 10))
        draw = ImageDraw.Draw(image)
        for y in range(0, 2868, 12):
            draw.rectangle((0, y, 1319, y + 5), fill=(y % 256, (y * 3) % 256, 80))
        image.save(path, "PNG")

    def test_optimizer_preserves_valid_png_and_updates_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "wallpaper.png"
            self.make_png(path)
            original = path.read_bytes()
            item = {"url": "/wallpaper.png", "sha256": hashlib.sha256(original).hexdigest()}
            with patch.object(optimize_archive, "PUBLIC", root):
                old_size, new_size = optimize_archive.optimize(item)
            self.assertEqual(old_size, len(original))
            self.assertEqual(item["bytes"], new_size)
            self.assertEqual(item["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            with Image.open(path) as result:
                self.assertEqual(result.format, "PNG")
                self.assertEqual(result.size, (1320, 2868))

    def test_optimizer_rejects_source_checksum_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "wallpaper.png"
            self.make_png(path)
            item = {"url": "/wallpaper.png", "sha256": "wrong"}
            with patch.object(optimize_archive, "PUBLIC", root):
                with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                    optimize_archive.optimize(item)


if __name__ == "__main__":
    unittest.main()
