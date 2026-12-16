"""Publish today's pre-generated archive PNG as the stable iPhone wallpaper URL."""
import hashlib
import json
import os
import shutil
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image

from wallpaper_dates import is_newer_date

ROOT = Path(__file__).parent
ARCHIVE = ROOT / "archive"
PUBLIC = ROOT / "public"
ZONE = ZoneInfo("Europe/Moscow")


def main():
    target_date = date.fromisoformat(os.environ.get(
        "FAKE_DATE", datetime.now(ZONE).date().isoformat()
    ))
    existing_manifest_path = PUBLIC / "manifest.json"
    if existing_manifest_path.exists():
        try:
            existing_manifest = json.loads(existing_manifest_path.read_text(encoding="utf-8"))
            existing_date = existing_manifest.get("date")
            if isinstance(existing_date, str) and is_newer_date(existing_date, target_date.isoformat()):
                print(
                    f"Refusing to downgrade publication: existing manifest date "
                    f"{existing_date} is newer than requested target {target_date.isoformat()}."
                )
                return
        except (json.JSONDecodeError, ValueError):
            print("Existing public manifest is invalid; continuing with validated archive publication.")

    manifest_path = ARCHIVE / "index.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("timezone") != "Europe/Moscow":
        raise RuntimeError("Archive timezone is not Europe/Moscow")
    if manifest.get("width") != 1320 or manifest.get("height") != 2868:
        raise RuntimeError("Archive dimensions do not match iPhone wallpaper")

    by_date = {item["date"]: item for item in manifest.get("files", [])}
    item = by_date.get(target_date.isoformat())
    if item is None:
        raise FileNotFoundError(
            f"No pre-generated wallpaper for {target_date}; run the archive extension workflow."
        )

    source = ROOT / item["path"]
    data = source.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != item["sha256"] or len(data) != item["bytes"]:
        raise RuntimeError(f"Archive PNG failed SHA-256/size validation: {source}")

    with Image.open(source) as image:
        image.verify()
    with Image.open(source) as image:
        if image.format != "PNG" or image.size != (1320, 2868):
            raise RuntimeError(f"Unexpected wallpaper image: {image.format} {image.size}")

    PUBLIC.mkdir(parents=True, exist_ok=True)
    target = PUBLIC / "wallpaper.png"
    tmp = PUBLIC / "wallpaper.tmp.png"
    shutil.copyfile(source, tmp)
    with Image.open(tmp) as image:
        image.verify()
    tmp.replace(target)

    public_archive = PUBLIC / "archive"
    public_archive.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(manifest_path, public_archive / "index.json")

    output_manifest = {
        "date": target_date.isoformat(),
        "timezone": "Europe/Moscow",
        "year": target_date.year,
        "day_of_year": item["day_of_year"],
        "days_in_year": item["days_in_year"],
        "days_remaining": item["days_remaining"],
        "year_progress_percent": item["year_progress_percent"],
        "width": 1320,
        "height": 2868,
        "png_sha256": digest,
        "png_bytes": len(data),
        "archive_path": item["path"],
        "archive_end_date": manifest["end_date"],
        "generated_at": datetime.now(ZONE).isoformat(),
    }
    tmp_json = PUBLIC / "manifest.tmp.json"
    tmp_json.write_text(json.dumps(output_manifest, ensure_ascii=False, indent=2) + "\\n",
                        encoding="utf-8")
    tmp_json.replace(PUBLIC / "manifest.json")
    print(f"Published pre-generated {target_date} PNG: {len(data):,} bytes, SHA-256 {digest}")


if __name__ == "__main__":
    main()
