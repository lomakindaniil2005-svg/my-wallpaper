from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
import math

# iPhone 17 Pro Max wallpaper
WIDTH, HEIGHT = 1320, 2868
TIME_ZONE = os.getenv("TIME_ZONE", "Europe/Moscow")

# Dark Luxury palette
BLACK = (7, 8, 10)
GRAPHITE = (17, 18, 21)
GOLD = (198, 169, 112)
GOLD_BRIGHT = (226, 204, 157)
SILVER = (220, 220, 218)
MUTED = (119, 121, 124)
DOT_FUTURE = (39, 41, 44)


def font(size, bold=False):
    candidates = (
        ["DejaVuSans-Bold.ttf", "DejaVuSans.ttf"]
        if bold else ["DejaVuSans.ttf"]
    )
    for directory in (
        "/usr/share/fonts/truetype/dejavu/",
        "/usr/share/fonts/dejavu/",
    ):
        for name in candidates:
            path = Path(directory) / name
            if path.exists():
                return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def now_local():
    override = os.getenv("FAKE_DATE")
    if override:
        return datetime.fromisoformat(override).replace(
            hour=12, tzinfo=ZoneInfo(TIME_ZONE)
        )
    return datetime.now(ZoneInfo(TIME_ZONE))


def centered(draw, y, text, used_font, fill, width=WIDTH):
    box = draw.textbbox((0, 0), text, font=used_font)
    x = (width - (box[2] - box[0])) / 2
    draw.text((x, y), text, font=used_font, fill=fill)


def make_background():
    # Soft graphite vertical gradient with a restrained warm glow.
    im = Image.new("RGB", (WIDTH, HEIGHT))
    px = im.load()
    glow_x, glow_y = WIDTH * 0.52, HEIGHT * 0.53
    for y in range(HEIGHT):
        vertical = y / HEIGHT
        for x in range(WIDTH):
            dx = (x - glow_x) / (WIDTH * 0.78)
            dy = (y - glow_y) / (HEIGHT * 0.72)
            glow = max(0.0, 1.0 - math.sqrt(dx * dx + dy * dy))
            lift = int(8 * glow + 3 * (1 - vertical))
            px[x, y] = (
                min(255, BLACK[0] + lift),
                min(255, BLACK[1] + lift),
                min(255, BLACK[2] + lift),
            )
    return im


def main():
    now = now_local()
    year = now.year
    total = (datetime(year + 1, 1, 1) - datetime(year, 1, 1)).days
    elapsed = (now.date() - datetime(year, 1, 1).date()).days + 1
    elapsed = max(1, min(total, elapsed))
    remaining = total - elapsed
    progress = elapsed / total
    progress_pct = round(progress * 100)

    im = make_background()
    draw = ImageDraw.Draw(im)

    # Very subtle inset frame and top/bottom hairlines.
    draw.rounded_rectangle(
        (54, 72, WIDTH - 54, HEIGHT - 72),
        radius=34, outline=(34, 35, 37), width=2
    )
    draw.line((170, 1000, WIDTH - 170, 1000), fill=(42, 40, 35), width=2)

    # Main information block. The upper third stays clear for the iOS clock.
    centered(draw, 1050, "YEAR IN REVIEW", font(27), MUTED)
    centered(draw, 1110, str(year), font(76), SILVER)

    # Oversized completion percentage.
    centered(draw, 1235, f"{progress_pct}%", font(220, bold=True), GOLD_BRIGHT)
    centered(draw, 1480, "ГОД ПРОЙДЕН", font(31, bold=True), SILVER)
    centered(
        draw, 1540,
        f"{elapsed:03d} / {total} ДНЕЙ",
        font(25), MUTED
    )

    # Thin progress line with a small gold endpoint.
    bar_x1, bar_x2, bar_y = 230, WIDTH - 230, 1620
    draw.rounded_rectangle(
        (bar_x1, bar_y, bar_x2, bar_y + 5),
        radius=3, fill=(47, 48, 50)
    )
    filled_x = bar_x1 + int((bar_x2 - bar_x1) * progress)
    draw.rounded_rectangle(
        (bar_x1, bar_y, max(bar_x1 + 5, filled_x), bar_y + 5),
        radius=3, fill=GOLD
    )
    draw.ellipse(
        (filled_x - 7, bar_y - 5, filled_x + 7, bar_y + 9),
        fill=GOLD_BRIGHT
    )

    # Calendar: one point per day, current day highlighted in champagne gold.
    cols = 17
    pitch_x, pitch_y = 55, 34
    radius = 8
    grid_width = (cols - 1) * pitch_x
    x0 = (WIDTH - grid_width) // 2
    y0 = 1730

    for day in range(1, total + 1):
        row, col = divmod(day - 1, cols)
        cx = x0 + col * pitch_x
        cy = y0 + row * pitch_y
        if day < elapsed:
            fill = SILVER
        elif day == elapsed:
            # Small halo, then the highlighted day.
            draw.ellipse(
                (cx - 17, cy - 17, cx + 17, cy + 17),
                fill=(57, 48, 34)
            )
            fill = GOLD_BRIGHT
        else:
            fill = DOT_FUTURE
        draw.ellipse(
            (cx - radius, cy - radius, cx + radius, cy + radius),
            fill=fill
        )

    # Footer with remaining days and Moscow-local date.
    month_names = [
        "ЯНВАРЯ", "ФЕВРАЛЯ", "МАРТА", "АПРЕЛЯ", "МАЯ", "ИЮНЯ",
        "ИЮЛЯ", "АВГУСТА", "СЕНТЯБРЯ", "ОКТЯБРЯ", "НОЯБРЯ", "ДЕКАБРЯ"
    ]
    date_label = f"{now.day:02d} {month_names[now.month - 1]} {year}"
    centered(draw, 2495, date_label, font(25), MUTED)
    if remaining:
        remaining_label = f"{remaining} ДНЕЙ ДО НОВОГО ГОДА"
    else:
        remaining_label = "ПОСЛЕДНИЙ ДЕНЬ ГОДА"
    centered(draw, 2550, remaining_label, font(29, bold=True), GOLD_BRIGHT)

    out = Path("public/wallpaper.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, "PNG", optimize=True)
    print(
        f"OK: день {elapsed}/{total}, год пройден {progress_pct}%, "
        f"осталось {remaining}"
    )


if __name__ == "__main__":
    main()
