"""Generate the remaining 2026 wallpapers and every day of calendar 2027."""
import calendar
import hashlib
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, PngImagePlugin

import generate

ZONE = ZoneInfo("Europe/Moscow")
OUT = Path(__file__).parent / "public"
START = date(2026, 12, 12)
END = date(2027, 12, 31)


def write_current_wallpaper(current):
    """Also publish the stable wallpaper.png + manifest.json used by iPhone shortcuts."""
    moment = datetime(current.year, current.month, current.day, 12, tzinfo=ZONE)
    image, counts, doy, days, pct = generate.build(moment)
    target = OUT / "wallpaper.png"
    tmp = OUT / "wallpaper.tmp.png"
    image.save(tmp, "PNG", optimize=True)
    with Image.open(tmp) as check:
        check.verify()
    with Image.open(tmp) as check:
        assert check.format == "PNG" and check.size == (generate.WIDTH, generate.HEIGHT)
    tmp.replace(target)
    manifest = {
        "date": current.isoformat(),
        "timezone": "Europe/Moscow",
        "year": current.year,
        "day_of_year": doy,
        "days_in_year": days,
        "days_remaining": generate.countdown_days(moment),
        "year_progress_percent": round(pct, 2),
        "width": generate.WIDTH,
        "height": generate.HEIGHT,
        "generated_at": datetime.now(ZONE).isoformat(),
        "calendar_days": sum(counts.values()),
    }
    tmp_json = OUT / "manifest.tmp.json"
    tmp_json.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp_json.replace(OUT / "manifest.json")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    today = datetime.now(ZONE).date()
    if START <= today <= END:
        write_current_wallpaper(today)
    by_year = {2026: [], 2027: []}
    total = (END - START).days + 1
    current = START
    ordinal = 0

    while current <= END:
        ordinal += 1
        moment = datetime(current.year, current.month, current.day, 12, tzinfo=ZONE)
        image, counts, doy, days, pct = generate.build(moment)
        filename = f"wallpaper-{current.year}-{current.month:02d}-{current.day:02d}.png"
        year_dir = OUT / str(current.year)
        year_dir.mkdir(parents=True, exist_ok=True)
        target = year_dir / filename

        info = PngImagePlugin.PngInfo()
        info.add_text("wallpaper_date", current.isoformat())
        info.add_text("timezone", "Europe/Moscow")
        info.add_text("generator_year", str(current.year))
        image.save(target, "PNG", optimize=True, pnginfo=info)
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        by_year[current.year].append({
            "date": current.isoformat(),
            "url": f"/{current.year}/{filename}",
            "sha256": digest,
            "day_of_year": doy,
            "days_in_year": days,
            "days_remaining": generate.countdown_days(moment),
            "year_progress_percent": round(pct, 2),
        })
        if ordinal % 25 == 0 or ordinal == total:
            print(f"Generated {ordinal}/{total}: {current.isoformat()}", flush=True)
        current += timedelta(days=1)

    year_manifests = {}
    for year, entries in by_year.items():
        expected = 20 if year == 2026 else (366 if calendar.isleap(year) else 365)
        assert len(entries) == expected, (year, len(entries), expected)
        manifest = {
            "year": year,
            "timezone": "Europe/Moscow",
            "days": len(entries),
            "width": generate.WIDTH,
            "height": generate.HEIGHT,
            "generated_at": datetime.now(ZONE).isoformat(),
            "files": entries,
        }
        tmp = OUT / f"year-{year}.tmp.json"
        tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(OUT / f"year-{year}.json")
        year_manifests[str(year)] = {
            "days": len(entries),
            "manifest": f"/year-{year}.json",
            "first_date": entries[0]["date"],
            "last_date": entries[-1]["date"],
        }

    all_entries = by_year[2026] + by_year[2027]
    assert len(all_entries) == total == 385
    assert len({item["date"] for item in all_entries}) == total
    archive = {
        "timezone": "Europe/Moscow",
        "start_date": START.isoformat(),
        "end_date": END.isoformat(),
        "total_days": total,
        "width": generate.WIDTH,
        "height": generate.HEIGHT,
        "generated_at": datetime.now(ZONE).isoformat(),
        "years": year_manifests,
        "files": all_entries,
    }
    tmp = OUT / "archive-2026-2027.tmp.json"
    tmp.write_text(json.dumps(archive, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(OUT / "archive-2026-2027.json")
    print("ARCHIVE READY: 20 wallpapers for 2026 + 365 for 2027 = 385", flush=True)


if __name__ == "__main__":
    main()
