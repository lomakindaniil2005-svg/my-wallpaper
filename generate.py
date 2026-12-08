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
    im = Image.new("RGB", (WIDTH, HEIGHT), (4, 4, 5))
    paths = [
        bezier((-100, 850), (180, 850), (40, 1110), (340, 1110)),
        bezier((340, 1110), (650, 1110), (1080, 1110), (1420, 1110)),
        bezier((-100, 2250), (150, 2250), (80, 2030), (370, 2030)),
        bezier((370, 2030), (650, 2030), (1100, 2030), (1420, 2030)),
        bezier((1420, 470), (1080, 470), (1190, 690), (900, 690)),
        bezier((900, 690), (680, 690), (200, 690), (-100, 690)),
        bezier((-100, 2640), (260, 2640), (350, 2480), (650, 2480)),
        bezier((650, 2480), (950, 2480), (1080, 2650), (1420, 2650)),
    ]
    glow = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for path in paths:
        gd.line(path, fill=(255, 104, 43, 150), width=24, joint="curve")
    glow = glow.filter(ImageFilter.GaussianBlur(28))
    im = Image.alpha_composite(im.convert("RGBA"), glow)
    line_layer = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    for path in paths:
        ld.line(path, fill=(111, 48, 29, 180), width=12, joint="curve")
        ld.line(path, fill=(255, 178, 126, 235), width=3, joint="curve")
    return Image.alpha_composite(im, line_layer).convert("RGB")

def main():
    now = now_local()
    year = now.year
    total_days = 366 if calendar.isleap(year) else 365
    day_of_year = now.timetuple().tm_yday
    pct = day_of_year / total_days * 100

    im = make_background()
    d = ImageDraw.Draw(im)

    # The iOS date is already visible above the clock.
    text_center(d, 865, str(year), font(92, True), (226, 190, 169))
    text_center(d, 1070, f"{pct:.1f}%", font(190, True), (244, 224, 211))

    text_center(d, 1370, "ДНИ ГОДА", font(25, True), (174, 151, 139))
    left, top = 105, 1450
    cell_w, row_step, gap_x = 350, 170, 30
    dot_gap, dot_r = 19, 5
    for m in range(1, 13):
        col = (m - 1) % 3
        row = (m - 1) // 3
        x = left + col * (cell_w + gap_x)
        y = top + row * row_step
        days_in_month = calendar.monthrange(year, m)[1]
        month_start = sum(calendar.monthrange(year, mm)[1] for mm in range(1, m))
        elapsed_in_month = max(0, min(days_in_month, day_of_year - month_start))
        d.text((x, y), MONTHS[m - 1], font=font(27, True),
               fill=(226, 154, 119) if m == now.month else (177, 158, 148))
        d.text((x + cell_w, y + 2), f"{days_in_month:02d}",
               font=font(19), fill=(119, 105, 99), anchor="ra")
        for day in range(1, days_in_month + 1):
            idx = day - 1
            dot_col, dot_row = idx % 16, idx // 16
            dx, dy = x + 7 + dot_col * dot_gap, y + 57 + dot_row * 25
            absolute_day = month_start + day
            if absolute_day <= day_of_year:
                fill = (255, 139, 83) if absolute_day > day_of_year - 8 else (164, 99, 73)
                radius = dot_r + (1 if absolute_day == day_of_year else 0)
            else:
                fill, radius = (55, 48, 45), dot_r
            d.ellipse((dx-radius, dy-radius, dx+radius, dy+radius), fill=fill)

    # No focus timer, no week panel, no duplicate date.

    out = Path("public/wallpaper.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, "PNG", optimize=True)
    print(f"OK: {year}, {day_of_year}/{total_days} days, {pct:.1f}%")


if __name__ == "__main__":
    main()
