"""Build a committed rolling archive of pre-rendered daily wallpapers.

The archive always covers today through 18 calendar months ahead (exclusive end),
using Moscow dates. Files are committed to the repository and then served by Pages.
"""
import calendar
import hashlib
import json
import shutil
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, PngImagePlugin

import generate

ROOT = Path(__file__).parent
ARCHIVE = ROOT / "archive"
ZONE = ZoneInfo("Europe/Moscow")
HORIZON_MONTHS = 18


def add_months(value, months):
    month_index = value.year * 12 + value.month - 1 + months
    year, month0 = divmod(month_index, 12)
    month = month0 + 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def date_range(start, end):
    current = start
    while current <= end:
        yield current
        current += timedelta(days=1)


def render_optimized(target_date):
    moment = datetime(target_date.year, target_date.month, target_date.day, 12, tzinfo=ZONE)
    image, counts, doy, days, pct = generate.build(moment)
    assert image.size == (generate.WIDTH, generate.HEIGHT)
    assert sum(counts.values()) == days

    year_dir = ARCHIVE / str(target_date.year)
    year_dir.mkdir(parents=True, exist_ok=True)
    target = year_dir / f"wallpaper-{target_date.isoformat()}.png"
    tmp = target.with_suffix(".tmp.png")

    metadata = PngImagePlugin.PngInfo()
    metadata.add_text("wallpaper_date", target_date.isoformat())
    metadata.add_text("timezone", "Europe/Moscow")
    metadata.add_text("year_progress_percent", f"{pct:.2f}")

    image.save(tmp, format="PNG", optimize=True, pnginfo=metadata)
    with Image.open(tmp) as check:
        check.verify()
    with Image.open(tmp) as check:
        rgb = check.convert("RGB")
    palette = rgb.quantize(colors=256, method=Image.Quantize.MEDIANCUT,
                           dither=Image.Dither.FLOYDSTEINBERG)
    optimized = target.with_suffix(".palette.png")
    palette.save(optimized, format="PNG", optimize=True, compress_level=9, pnginfo=metadata)
    with Image.open(optimized) as check:
        check.verify()
    with Image.open(optimized) as check:
        assert check.format == "PNG" and check.size == (generate.WIDTH, generate.HEIGHT)
    if optimized.stat().st_size < tmp.stat().st_size:
        optimized.replace(target)
        tmp.unlink(missing_ok=True)
    else:
        tmp.replace(target)
        optimized.unlink(missing_ok=True)

    data = target.read_bytes()
    return {
        "date": target_date.isoformat(),
        "path": target.relative_to(ROOT).as_posix(),
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
        "day_of_year": doy,
        "days_in_year": days,
        "days_remaining": generate.countdown_days(moment),
        "year_progress_percent": round(pct, 2),
    }


def main():
    today = datetime.now(ZONE).date()
    end = add_months(today, HORIZON_MONTHS) - timedelta(days=1)
    dates = list(date_range(today, end))
    if not dates or dates[0] != today:
        raise RuntimeError("Archive date range is invalid")

    if ARCHIVE.exists():
        shutil.rmtree(ARCHIVE)
    ARCHIVE.mkdir(parents=True)

    entries = []
    total_bytes = 0
    for number, target_date in enumerate(dates, 1):
        entry = render_optimized(target_date)
        entries.append(entry)
        total_bytes += entry["bytes"]
        if number % 25 == 0 or number == len(dates):
            print(f"Generated {number}/{len(dates)}: {target_date.isoformat()} "
                  f"({total_bytes:,} PNG bytes)", flush=True)

    expected_dates = [item.isoformat() for item in dates]
    actual_dates = [item["date"] for item in entries]
    if actual_dates != expected_dates:
        raise RuntimeError("Archive contains missing, duplicate, or unordered dates")

    manifest = {
        "schema_version": 1,
        "timezone": "Europe/Moscow",
        "generated_at": datetime.now(ZONE).isoformat(),
        "horizon_months": HORIZON_MONTHS,
        "start_date": today.isoformat(),
        "end_date": end.isoformat(),
        "total_days": len(entries),
        "width": generate.WIDTH,
        "height": generate.HEIGHT,
        "total_bytes": total_bytes,
        "files": entries,
    }
    tmp_manifest = ARCHIVE / "index.tmp.json"
    tmp_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")
    tmp_manifest.replace(ARCHIVE / "index.json")
    print(f"ARCHIVE READY: {len(entries)} daily PNG files, {today} through {end}, "
          f"{total_bytes:,} bytes.", flush=True)


if __name__ == "__main__":
    main()
