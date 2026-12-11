"""Динамические обои iPhone 17 Pro Max (1320x2868).

Слои:
  1. assets/background.webp — статичный фон (чёрный глянец + медные изгибы).
  2. Год и процент — металлическая типографика (supersampling x2).
  3. Календарь 12 месяцев, одна точка = один день.
"""
import calendar
import hashlib
import json
import os
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

WIDTH, HEIGHT = 1320, 2868
SS = 2
TIME_ZONE = os.getenv("TIME_ZONE", "Europe/Moscow")
ROOT = Path(__file__).parent

MONTHS = ["ЯНВ", "ФЕВ", "МАР", "АПР", "МАЙ", "ИЮН",
          "ИЮЛ", "АВГ", "СЕН", "ОКТ", "НОЯ", "ДЕК"]

COPPER = (255, 122, 24)
COPPER_HI = (255, 176, 90)
SILVER = (178, 176, 176)
FUTURE = (58, 58, 60)
LABEL = (232, 226, 222)

# Раскладка в координатах итогового изображения.
SHOW_YEAR = False  # True вернёт крупный год над процентом
YEAR_CENTER_Y, YEAR_SIZE = 880, 290
PCT_CENTER_Y, PCT_SIZE = 1000, 240
COL_X = [118, 510, 913]
LABEL_Y = [1340, 1600, 1860, 2120]
DOT_OFFSET_Y = 56
DOT_STEP, DOT_R, DOT_COLS = 35, 8, 8


def font(size):
    candidates = list((ROOT / "fonts").glob("*.ttf")) + [
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"),
    ]
    for p in candidates:
        if p.exists():
            return ImageFont.truetype(str(p), size)
    raise RuntimeError("No TrueType font found; install fonts-dejavu-core")


def now_local():
    """Return a timezone-aware local datetime; FAKE_DATE must be YYYY-MM-DD."""
    override = os.getenv("FAKE_DATE")
    if override:
        try:
            target = date.fromisoformat(override)
        except ValueError as exc:
            raise ValueError(f"FAKE_DATE must be YYYY-MM-DD, got {override!r}") from exc
        return datetime(target.year, target.month, target.day, 12,
                        tzinfo=ZoneInfo(TIME_ZONE))
    return datetime.now(ZoneInfo(TIME_ZONE))


def countdown_days(now):
    """Whole calendar days remaining after today until next January 1."""
    total = 366 if calendar.isleap(now.year) else 365
    return total - now.timetuple().tm_yday


def procedural_background():
    im = Image.new("RGB", (WIDTH, HEIGHT), (3, 3, 4))
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.arc((-500, -300, 900, 700), 300, 70, fill=(255, 100, 20, 150), width=40)
    gd.arc((700, 2300, 2000, 3300), 180, 330, fill=(255, 100, 20, 150), width=40)
    glow = glow.filter(ImageFilter.GaussianBlur(40))
    return Image.alpha_composite(im.convert("RGBA"), glow).convert("RGB")


def _fit_background(path):
    with Image.open(path) as source:
        source.verify()
    with Image.open(path) as source:
        bg = source.convert("RGB")
    scale = max(WIDTH / bg.width, HEIGHT / bg.height)
    bg = bg.resize((round(bg.width * scale), round(bg.height * scale)),
                   Image.Resampling.LANCZOS)
    left, top = (bg.width - WIDTH) // 2, (bg.height - HEIGHT) // 2
    return bg.crop((left, top, left + WIDTH, top + HEIGHT))


def load_background():
    # Prefer the original high-quality PNG from the project archive.
    candidates = [
        ROOT / "assets" / "background.png",
        ROOT / "assets" / "background.webp",
    ]
    for path in candidates:
        if not path.exists():
            continue
        try:
            bg = _fit_background(path)
            print(f"OK: фон {path.name}")
            return bg
        except Exception as exc:
            print(f"WARN: фон {path.name} повреждён или не читается ({exc}); пробую следующий")

    print("WARN: корректный assets/background.png или .webp не найден — запасной процедурный фон")
    return procedural_background()


def metal_text(text, size, center_y, colors_lr, spacing=0.0):
    W, H = WIDTH * SS, HEIGHT * SS
    fnt = font(size * SS)
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    widths = [md.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + spacing * SS * (len(text) - 1)
    bbox = md.textbbox((0, 0), "0", font=fnt)
    x = (W - total) / 2
    y = center_y * SS - (bbox[1] + bbox[3]) / 2
    for ch, w in zip(text, widths):
        md.text((x, y), ch, font=fnt, fill=255)
        x += w + spacing * SS

    c0, c1 = colors_lr
    grad = Image.linear_gradient("L").rotate(90).resize((W, H))
    fill = ImageChops.composite(Image.new("RGB", (W, H), c1),
                                Image.new("RGB", (W, H), c0), grad)
    shade = Image.linear_gradient("L").resize((W, H))
    shade = shade.point(lambda v: 190 + int(65 * (1 - abs(v - 110) / 145)))
    fill = ImageChops.multiply(fill, Image.merge("RGB", (shade,) * 3))

    k = 2 * SS * 3 + 1
    inner = mask.filter(ImageFilter.MinFilter(k))
    edge = ImageChops.subtract(mask, inner)
    edge_soft = edge.filter(ImageFilter.GaussianBlur(2 * SS))

    body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    body.paste(fill.point(lambda v: int(v * 0.75)), mask=mask)
    rim = Image.new("RGB", (W, H), COPPER_HI)
    rim_col = ImageChops.composite(fill, rim, Image.new("L", (W, H), 90))
    body.paste(rim_col, mask=edge_soft)

    glow_mask = edge.filter(ImageFilter.GaussianBlur(14 * SS)).point(
        lambda v: min(255, v * 3))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow.paste(Image.new("RGB", (W, H), COPPER), mask=glow_mask.point(
        lambda v: int(v * 0.55)))
    return Image.alpha_composite(glow, body).resize((WIDTH, HEIGHT), Image.LANCZOS)


def draw_calendar(base, year, today):
    doy = today.timetuple().tm_yday
    W, H = WIDTH * SS, HEIGHT * SS
    dots = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hot = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd, hd = ImageDraw.Draw(dots), ImageDraw.Draw(hot)
    labels = ImageDraw.Draw(base)
    lf = font(34)
    counts = {}

    month_start = 0
    for m in range(1, 13):
        n = calendar.monthrange(year, m)[1]
        counts[m] = 0
        col, row = (m - 1) % 3, (m - 1) // 3
        x0, y0 = COL_X[col], LABEL_Y[row]
        labels.text((x0, y0), MONTHS[m - 1], font=lf, fill=LABEL)
        for day in range(1, n + 1):
            idx = day - 1
            cx = (x0 + DOT_R + (idx % DOT_COLS) * DOT_STEP) * SS
            cy = (y0 + DOT_OFFSET_Y + (idx // DOT_COLS) * DOT_STEP) * SS
            absd = month_start + day
            if absd < doy:
                color, radius = COPPER, DOT_R
            elif absd == doy:
                color, radius = (255, 196, 90), DOT_R + 2
                hd.ellipse((cx - radius * SS * 1.6, cy - radius * SS * 1.6,
                            cx + radius * SS * 1.6, cy + radius * SS * 1.6),
                           fill=(255, 150, 40, 255))
            else:
                color, radius = FUTURE, DOT_R - 1
            if absd <= doy:
                hd.ellipse((cx - radius * SS, cy - radius * SS,
                            cx + radius * SS, cy + radius * SS),
                           fill=COPPER + (255,))
            dd.ellipse((cx - radius * SS, cy - radius * SS,
                        cx + radius * SS, cy + radius * SS),
                       fill=color + (255,))
            counts[m] += 1
        month_start += n

    hot = hot.filter(ImageFilter.GaussianBlur(9 * SS))
    layer = Image.alpha_composite(hot, dots).resize((WIDTH, HEIGHT), Image.LANCZOS)
    return Image.alpha_composite(base.convert("RGBA"), layer), counts



def draw_year_countdown(base, days_left):
    """Компактный счётчик полных дней до 1 января следующего года."""
    layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    number_font = font(48)
    label_font = font(25)

    n = days_left % 100
    if 11 <= n <= 14:
        word = "ДНЕЙ"
    elif days_left % 10 == 1:
        word = "ДЕНЬ"
    elif days_left % 10 in (2, 3, 4):
        word = "ДНЯ"
    else:
        word = "ДНЕЙ"

    number = str(days_left)
    label = f" {word} ДО КОНЦА ГОДА"
    nw = d.textlength(number, font=number_font)
    lw = d.textlength(label, font=label_font)
    x = (WIDTH - nw - lw) / 2
    y = 1190

    d.text((x, y), number, font=number_font, fill=COPPER_HI, anchor="lm")
    d.text((x + nw, y + 2), label, font=label_font, fill=LABEL, anchor="lm")
    return Image.alpha_composite(base.convert("RGBA"), layer)

def build(now=None):
    now = now or now_local()
    year = now.year
    total = 366 if calendar.isleap(year) else 365
    doy = now.timetuple().tm_yday
    pct = doy / total * 100

    im = load_background().convert("RGBA")
    if SHOW_YEAR:
        im = Image.alpha_composite(
            im, metal_text(str(year), YEAR_SIZE, YEAR_CENTER_Y,
                           ((255, 140, 50), (210, 205, 205)), spacing=6))
    im = Image.alpha_composite(
        im, metal_text(f"{pct:.1f}%", PCT_SIZE, PCT_CENTER_Y,
                       ((255, 140, 50), SILVER), spacing=4))
    days_left = countdown_days(now)
    im = draw_year_countdown(im, days_left)
    im, counts = draw_calendar(im.convert("RGB"), year, now)
    return im.convert("RGB"), counts, doy, total, pct


def main():
    now = now_local()
    im, counts, doy, total, pct = build(now)
    assert im.size == (WIDTH, HEIGHT)
    assert sum(counts.values()) == total

    out_dir = ROOT / "public"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "wallpaper.png"
    tmp = out_dir / "wallpaper.tmp.png"
    im.save(tmp, "PNG", optimize=True)

    # Verify the encoded PNG before replacing the last known-good image.
    with Image.open(tmp) as check:
        check.verify()
    with Image.open(tmp) as check:
        if check.format != "PNG" or check.size != (WIDTH, HEIGHT):
            raise RuntimeError(f"Invalid wallpaper output: {check.format}, {check.size}")
    tmp.replace(out)

    manifest = {
        "date": now.date().isoformat(),
        "timezone": TIME_ZONE,
        "year": now.year,
        "day_of_year": doy,
        "days_in_year": total,
        "days_remaining": countdown_days(now),
        "year_progress_percent": round(pct, 2),
        "width": WIDTH,
        "height": HEIGHT,
        "generated_at": datetime.now(ZoneInfo(TIME_ZONE)).isoformat(),
    }
    manifest["png_sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    manifest["png_bytes"] = out.stat().st_size
    manifest_tmp = out_dir / "manifest.tmp.json"
    manifest_tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")
    manifest_tmp.replace(out_dir / "manifest.json")
    print(f"OK: {doy}/{total} дней, {pct:.1f}%, осталось {manifest['days_remaining']}, "
          f"точек {sum(counts.values())}")


if __name__ == "__main__":
    main()
