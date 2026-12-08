from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
import math
import calendar

WIDTH, HEIGHT = 1320, 2868
TIME_ZONE = os.getenv("TIME_ZONE", "Europe/Moscow")

BLACK = (7, 9, 11)
WHITE = (235, 237, 239)
ORANGE = (255, 132, 45)
ORANGE_SOFT = (196, 99, 43)
GRAPHITE = (27, 30, 34)
PANEL = (20, 23, 27)
MUTED = (137, 143, 149)
TRACK = (55, 60, 65)
PAST = (113, 120, 126)

MONTHS = ["ЯНВ", "ФЕВ", "МАР", "АПР", "МАЙ", "ИЮН",
          "ИЮЛ", "АВГ", "СЕН", "ОКТ", "НОЯ", "ДЕК"]


def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for directory in ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/dejavu/"):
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


def text_center(draw, y, value, fnt, color, x_center=WIDTH // 2):
    box = draw.textbbox((0, 0), value, font=fnt)
    draw.text((x_center - (box[2] - box[0]) / 2, y), value, font=fnt, fill=color)


def rounded_panel(draw, box, fill=PANEL, outline=(43, 48, 53), radius=22):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=2)


def bezier(p0, p1, p2, p3, steps=160):
    points = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1 - t
        x = mt**3*p0[0] + 3*mt**2*t*p1[0] + 3*mt*t**2*p2[0] + t**3*p3[0]
        y = mt**3*p0[1] + 3*mt**2*t*p1[1] + 3*mt*t**2*p2[1] + t**3*p3[1]
        points.append((int(x), int(y)))
    return points


def make_background():
    # Glossy black liquid-metal background with broad sculpted ribbons.
    im = Image.new("RGB", (WIDTH, HEIGHT), (3, 3, 4))

    ribbons = [
        bezier((-180, 600), (170, 590), (180, 900), (570, 900)),
        bezier((570, 900), (930, 900), (1120, 850), (1500, 1020)),
        bezier((-180, 2100), (180, 2100), (120, 2390), (500, 2390)),
        bezier((500, 2390), (850, 2390), (1160, 2220), (1500, 2390)),
        bezier((1450, 280), (1110, 430), (1210, 650), (900, 690)),
        bezier((900, 690), (590, 720), (260, 610), (-120, 830)),
        bezier((-120, 2680), (220, 2510), (420, 2530), (650, 2620)),
        bezier((650, 2620), (930, 2720), (1160, 2600), (1450, 2750)),
    ]

    # Ambient copper light around the ribbon edges.
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for path in ribbons:
        gd.line(path, fill=(255, 91, 24, 170), width=105, joint="curve")
    glow = glow.filter(ImageFilter.GaussianBlur(75))
    im = Image.alpha_composite(im.convert("RGBA"), glow)

    # Deep glossy ribbon body and layered metallic bevels.
    body = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    for path in ribbons:
        bd.line(path, fill=(5, 5, 6, 250), width=78, joint="curve")
        bd.line(path, fill=(54, 35, 28, 235), width=18, joint="curve")
        bd.line(path, fill=(18, 15, 14, 255), width=10, joint="curve")
        bd.line(path, fill=(255, 153, 91, 235), width=3, joint="curve")
    im = Image.alpha_composite(im, body)

    # Soft reflected highlights beside the main edges.
    shine = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shine)
    for path in ribbons:
        sd.line(path, fill=(255, 111, 47, 110), width=9, joint="curve")
    shine = shine.filter(ImageFilter.GaussianBlur(13))
    im = Image.alpha_composite(im, shine)
    return im.convert("RGB")

def main():
    now = now_local()
    year = now.year
    total_days = 366 if calendar.isleap(year) else 365
    day_of_year = now.timetuple().tm_yday
    pct = day_of_year / total_days * 100

    im = make_background()
    d = ImageDraw.Draw(im)

    # Minimal metallic year and percentage, matching the reference composition.
    text_center(d, 690, str(year), font(170, True), (231, 183, 151))
    text_center(d, 1010, f"{pct:.1f}%", font(190, False), (244, 224, 211))

    left, top = 105, 1300
    cell_w, row_step, gap_x = 350, 280, 30
    dot_cols, dot_gap, dot_r = 8, 34, 7
    dot_row_gap = 31

    for m in range(1, 13):
        col = (m - 1) % 3
        row = (m - 1) // 3
        x = left + col * (cell_w + gap_x)
        y = top + row * row_step
        days_in_month = calendar.monthrange(year, m)[1]
        month_start = sum(calendar.monthrange(year, mm)[1] for mm in range(1, m))

        d.text((x, y), MONTHS[m - 1], font=font(29, True),
               fill=(239, 177, 143) if m == now.month else (184, 171, 164))

        # One dot per real day of the month; no placeholders for nonexistent dates.
        for day in range(1, days_in_month + 1):
            idx = day - 1
            dot_col = idx % dot_cols
            dot_row = idx // dot_cols
            dx = x + 8 + dot_col * dot_gap
            dy = y + 72 + dot_row * dot_row_gap
            absolute_day = month_start + day

            if absolute_day < day_of_year:
                fill, radius = (235, 119, 62), dot_r
            elif absolute_day == day_of_year:
                fill, radius = (255, 158, 91), dot_r + 2
            else:
                fill, radius = (62, 55, 51), dot_r

            d.ellipse((dx-radius, dy-radius, dx+radius, dy+radius), fill=fill)

    # No focus timer, no week panel, no duplicate date.

    out = Path("public/wallpaper.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, "PNG", optimize=True)
    print(f"OK: {year}, {day_of_year}/{total_days} days, {pct:.1f}%")


if __name__ == "__main__":
    main()
