from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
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


def make_background():
    im = Image.new("RGB", (WIDTH, HEIGHT))
    px = im.load()
    cx, cy = WIDTH * .52, HEIGHT * .58
    for y in range(HEIGHT):
        for x in range(WIDTH):
            dx = (x - cx) / (WIDTH * .9)
            dy = (y - cy) / (HEIGHT * .8)
            glow = max(0, 1 - math.sqrt(dx * dx + dy * dy))
            lift = int(glow * 7)
            px[x, y] = (BLACK[0] + lift, BLACK[1] + lift, BLACK[2] + lift)
    return im


def main():
    now = now_local()
    year = now.year
    total_days = 366 if calendar.isleap(year) else 365
    day_of_year = now.timetuple().tm_yday
    days_left = total_days - day_of_year
    pct = day_of_year / total_days * 100
    week = now.isocalendar().week

    im = make_background()
    d = ImageDraw.Draw(im)

    d.rounded_rectangle((48, 72, WIDTH - 48, HEIGHT - 72),
                        radius=36, outline=(38, 42, 46), width=2)

    # Balanced lock-screen layout: clear the clock area, then group information.
    text_center(d, 850, now.strftime("%d") + " " + MONTHS[now.month - 1],
                font(43, True), WHITE)
    text_center(d, 925, str(year), font(84, True), ORANGE)

    # Annual progress
    text_center(d, 1080, f"{pct:.1f}%", font(176, True), WHITE)
    text_center(d, 1270, f"{day_of_year:03d} / {total_days} ДНЕЙ ПРОШЛО",
                font(25, True), MUTED)
    bx1, bx2, by = 180, WIDTH - 180, 1325
    d.rounded_rectangle((bx1, by, bx2, by + 9), radius=5, fill=TRACK)
    fx = bx1 + int((bx2 - bx1) * day_of_year / total_days)
    d.rounded_rectangle((bx1, by, fx, by + 9), radius=5, fill=ORANGE)
    d.ellipse((fx - 10, by - 5, fx + 10, by + 15), fill=ORANGE)

    # Three wider columns make month labels and progress easier to read.
    text_center(d, 1430, "КАРТА ГОДА", font(25, True), WHITE)
    left, top = 105, 1490
    cell_w, row_step = 350, 145
    gap_x = 30
    for m in range(1, 13):
        col = (m - 1) % 3
        row = (m - 1) // 3
        x = left + col * (cell_w + gap_x)
        y = top + row * row_step
        days_in_month = calendar.monthrange(year, m)[1]
        if m < now.month:
            fraction, label_color, fill_color = 1.0, PAST, PAST
        elif m == now.month:
            fraction, label_color, fill_color = now.day / days_in_month, ORANGE, ORANGE
        else:
            fraction, label_color, fill_color = 0.0, MUTED, TRACK
        d.text((x, y), MONTHS[m - 1], font=font(25, True), fill=label_color)
        d.text((x + cell_w, y), f"{int(round(fraction * 100)):02d}%",
               font=font(21), fill=MUTED, anchor="ra")
        d.rounded_rectangle((x, y + 48, x + cell_w, y + 58), radius=5, fill=TRACK)
        if fraction:
            d.rounded_rectangle((x, y + 48, x + max(8, int(cell_w * fraction)), y + 58),
                                radius=5, fill=fill_color)

    # Compact utility panel stays above the lock-screen camera/flashlight controls.
    rounded_panel(d, (105, 2110, WIDTH - 105, 2260), fill=(24, 27, 31))
    d.text((145, 2135), "ФОКУС  /  ОТДЫХ", font=font(19, True), fill=ORANGE)
    d.text((145, 2172), "50 МИН  /  10 МИН", font=font(34, True), fill=WHITE)
    d.text((WIDTH - 145, 2138), f"НЕДЕЛЯ {week:02d}", font=font(23, True),
           fill=WHITE, anchor="ra")
    d.text((WIDTH - 145, 2180), f"ОСТАЛОСЬ {days_left} ДНЕЙ", font=font(17),
           fill=MUTED, anchor="ra")


    out = Path("public/wallpaper.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, "PNG", optimize=True)
    print(f"OK: {year}, day {day_of_year}/{total_days}, {pct:.1f}%, "
          f"{days_left} days left, ISO week {week}")


if __name__ == "__main__":
    main()
