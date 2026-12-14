"""Build a committed rolling archive of pre-rendered daily wallpapers.

The archive covers today through the day before the same date next year (12 calendar months),
using Moscow dates. Existing valid PNGs from the previous archive are reused;
only newly added dates are rendered.
"""
import calendar
import hashlib
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, PngImagePlugin

import generate

ROOT = Path(__file__).parent
ARCHIVE = ROOT / "archive"
ZONE = ZoneInfo("Europe/Moscow")
HORIZON_MONTHS = 12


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


def valid_existing_entry(entry, target_date):
    try:
        if entry.get("date") != target_date.isoformat():
            return False
        relative = Path(entry["path"])
        if relative.parts[0] != "archive" or ".." in relative.parts:
            return False
        path = ROOT / relative
        data = path.read_bytes()
        if len(data) != entry["bytes"]:
            return False
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            return False
        with Image.open(path) as check:
            check.verify()
        expected_moment = datetime(target_date.year, target_date.month, target_date.day, 12, tzinfo=ZONE)
        expected_countdown = str(generate.countdown_days(expected_moment))
        with Image.open(path) as check:
            return (
                check.format == "PNG"
                and check.size == (generate.WIDTH, generate.HEIGHT)
                and check.info.get("wallpaper_date") == target_date.isoformat()
                and check.info.get("timezone") == "Europe/Moscow"
                and check.info.get("days_remaining") == expected_countdown
            )
    except (KeyError, OSError, ValueError, TypeError):
        return False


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
    metadata.add_text("days_remaining", str(generate.countdown_days(moment)))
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

    previous = {}
    old_index = ARCHIVE / "index.json"
    if old_index.is_file():
        try:
            old_manifest = json.loads(old_index.read_text(encoding="utf-8"))
            if (old_manifest.get("timezone") == "Europe/Moscow"
                    and old_manifest.get("width") == generate.WIDTH
                    and old_manifest.get("height") == generate.HEIGHT):
                previous = {item["date"]: item for item in old_manifest.get("files", [])}
        except (OSError, ValueError, TypeError):
            print("Previous archive index is invalid; all dates will be regenerated.", flush=True)

    ARCHIVE.mkdir(parents=True, exist_ok=True)
    entries = []
    reused = 0
    generated = 0
    total_bytes = 0
    keep_paths = set()

    for number, target_date in enumerate(dates, 1):
        old = previous.get(target_date.isoformat())
        if old and valid_existing_entry(old, target_date):
            entry = old
            reused += 1
        else:
            entry = render_optimized(target_date)
            generated += 1
        entries.append(entry)
        keep_paths.add(entry["path"])
        total_bytes += entry["bytes"]
        if number % 25 == 0 or number == len(dates):
            print(f"Prepared {number}/{len(dates)}: {target_date.isoformat()} "
                  f"(reused {reused}, rendered {generated}, {total_bytes:,} PNG bytes)",
                  flush=True)

    expected_dates = [item.isoformat() for item in dates]
    actual_dates = [item["date"] for item in entries]
    if actual_dates != expected_dates:
        raise RuntimeError("Archive contains missing, duplicate, or unordered dates")

    # Drop expired dates only after the new rolling window is complete.
    for path in ARCHIVE.rglob("*.png"):
        if path.relative_to(ROOT).as_posix() not in keep_paths:
            path.unlink()
    for directory in sorted((p for p in ARCHIVE.rglob("*") if p.is_dir()),
                            key=lambda p: len(p.parts), reverse=True):
        if not any(directory.iterdir()):
            directory.rmdir()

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
        "reused_files": reused,
        "rendered_files": generated,
        "files": entries,
    }
    tmp_manifest = ARCHIVE / "index.tmp.json"
    tmp_manifest.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")
    tmp_manifest.replace(ARCHIVE / "index.json")
    print(f"ARCHIVE READY: {len(entries)} daily PNG files, {today} through {end}; "
          f"{reused} reused, {generated} rendered, {total_bytes:,} bytes.", flush=True)


if __name__ == "__main__":
    main()
