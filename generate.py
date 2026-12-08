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
    cx, cy = WIDTH * .50, HEIGHT * .58
    for y in range(HEIGHT):
        for x in range(WIDTH):
            dx = (x - cx) / (WIDTH * .88)
            dy = (y - cy) / (HEIGHT * .82)
            radial = max(0.0, 1.0 - math.sqrt(dx * dx + dy * dy))
            vertical = max(0.0, 1.0 - abs(y / HEIGHT - .52) * 1.35)
            lift = int(radial * 9 + vertical * 2)
            px[x, y] = (5 + lift, 7 + lift, 9 + lift)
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

    # Editorial lock-screen composition: quiet upper space for iOS clock.
    # No frame or branding; only date, annual progress and useful time data.
    text_center(d, 850, now.strftime("%d") + " " + MONTHS[now.month - 1],
                font(39, True), (218, 221, 224))
    text_center(d, 920, str(year), font(68, True), ORANGE)

    # Annual progress: strong hierarchy, restrained accent.
    text_center(d, 1075, f"{pct:.1f}%", font(168, True), WHITE)
    text_center(d, 1255, f"{day_of_year:03d}  /  {total_days} ДНЕЙ",
                font(23, True), MUTED)

    bx1, bx2, by = 180, WIDTH - 180, 1315
    d.rounded_rectangle((bx1, by, bx2, by + 5), radius=3, fill=(42, 46, 50))
    fx = bx1 + int((bx2 - bx1) * day_of_year / total_days)
    d.rounded_rectangle((bx1, by, fx, by + 5), radius=3, fill=ORANGE)
    d.ellipse((fx - 7, by - 5, fx + 7, by + 10), fill=ORANGE)

    # Year calendar: consistent spacing and a quieter visual rhythm.
    text_center(d, 1435, "КАЛЕНДАРЬ ГОДА", font(22, True), (198, 202, 206))
    left, top = 105, 1500
    cell_w, row_step, gap_x = 350, 142, 30
    for m in range(1, 13):
        col = (m - 1) % 3
        row = (m - 1) // 3
        x = left + col * (cell_w + gap_x)
        y = top + row * row_step
        days_in_month = calendar.monthrange(year, m)[1]
        if m < now.month:
            fraction, label_color, fill_color = 1.0, (119, 125, 131), (100, 107, 114)
        elif m == now.month:
            fraction, label_color, fill_color = now.day / days_in_month, ORANGE, ORANGE
        else:
            fraction, label_color, fill_color = 0.0, (105, 111, 117), (43, 47, 51)

        d.text((x, y), MONTHS[m - 1], font=font(23, True), fill=label_color)
        d.text((x + cell_w, y + 1), f"{int(round(fraction * 100)):02d}%",
               font=font(18), fill=(121, 127, 133), anchor="ra")
        d.rounded_rectangle((x, y + 45, x + cell_w, y + 51), radius=3, fill=(39, 43, 47))
        if fraction:
            d.rounded_rectangle((x, y + 45,
                                 x + max(7, int(cell_w * fraction)), y + 51),
                                radius=3, fill=fill_color)

    # Minimal utility strip; balanced columns and no heavy card.
    d.line((105, 2115, WIDTH - 105, 2115), fill=(47, 52, 57), width=2)
    d.text((110, 2160), "ФОКУС", font=font(17, True), fill=ORANGE)
    d.text((110, 2200), "50 / 10", font=font(39, True), fill=WHITE)
    d.text((110, 2250), "МИНУТЫ РАБОТЫ / ОТДЫХА", font=font(14, True), fill=MUTED)

    d.line((690, 2160, 690, 2280), fill=(47, 52, 57), width=2)
    d.text((755, 2160), f"НЕДЕЛЯ  {week:02d}", font=font(22, True),
           fill=(218, 221, 224))
    d.text((755, 2205), f"{days_left} ДНЕЙ ДО КОНЦА ГОДА", font=font(16, True),
           fill=MUTED)

    out = Path("public/wallpaper.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, "PNG", optimize=True)
    print(f"OK: {year}, day {day_of_year}/{total_days}, {pct:.1f}%, "
          f"{days_left} days left, ISO week {week}")


if __name__ == "__main__":
    main()
