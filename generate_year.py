"""Generate a complete immutable wallpaper archive for a calendar year."""
import calendar
import hashlib
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import PngImagePlugin

import generate

YEAR = 2027
ZONE = ZoneInfo("Europe/Moscow")
OUT = Path(__file__).parent / "public"
ARCHIVE = OUT / str(YEAR)


def main():
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    total = 366 if calendar.isleap(YEAR) else 365
    entries = []
    for ordinal in range(1, total + 1):
        day = datetime(YEAR, 1, 1, 12, tzinfo=ZONE).date()
        from datetime import timedelta
        day += timedelta(days=ordinal - 1)
        moment = datetime(day.year, day.month, day.day, 12, tzinfo=ZONE)
        image, counts, doy, days, pct = generate.build(moment)
        filename = f"wallpaper-{YEAR}-{day.month:02d}-{day.day:02d}.png"
        target = ARCHIVE / filename
        info = PngImagePlugin.PngInfo()
        info.add_text("wallpaper_date", day.isoformat())
        info.add_text("timezone", "Europe/Moscow")
        info.add_text("generator_year", str(YEAR))
        image.save(target, "PNG", optimize=True, pnginfo=info)
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        entries.append({
            "date": day.isoformat(),
            "url": f"/{YEAR}/{filename}",
            "sha256": digest,
            "day_of_year": doy,
            "days_in_year": days,
            "days_remaining": generate.countdown_days(moment),
            "year_progress_percent": round(pct, 2),
        })
        if ordinal % 25 == 0 or ordinal == total:
            print(f"Generated {ordinal}/{total}: {day.isoformat()}", flush=True)

    manifest = {
        "year": YEAR,
        "timezone": "Europe/Moscow",
        "days": total,
        "width": generate.WIDTH,
        "height": generate.HEIGHT,
        "generated_at": datetime.now(ZONE).isoformat(),
        "files": entries,
    }
    tmp = OUT / f"year-{YEAR}.tmp.json"
    tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    tmp.replace(OUT / f"year-{YEAR}.json")
    assert len(entries) == total
    assert len({item["date"] for item in entries}) == total
    print(f"ARCHIVE READY: {YEAR}, {total} wallpapers", flush=True)


if __name__ == "__main__":
    main()
