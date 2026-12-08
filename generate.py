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

    # Keep the upper area clear for the iOS clock and widgets.
    text_center(d, 1040, "ORANGE TITANIUM  /  TIME SYSTEM", font(23, True), MUTED)
    text_center(d, 1095, now.strftime("%d") + " " + MONTHS[now.month - 1] + "  " + str(year),
                font(43, True), WHITE)
    text_center(d, 1190, str(year), font(84, True), ORANGE)

    # Annual progress
    text_center(d, 1320, f"{pct:.1f}%", font(190, True), WHITE)
    text_center(d, 1530, f"{day_of_year:03d} / {total_days} ДНЕЙ ПРОШЛО",
                font(26, True), MUTED)
    bx1, bx2, by = 180, WIDTH - 180, 1600
    d.rounded_rectangle((bx1, by, bx2, by + 9), radius=5, fill=TRACK)
    fx = bx1 + int((bx2 - bx1) * day_of_year / total_days)
    d.rounded_rectangle((bx1, by, fx, by + 9), radius=5, fill=ORANGE)
    d.ellipse((fx - 10, by - 5, fx + 10, by + 15), fill=ORANGE)

    # 12-month year map: past months full, current month proportional, future empty.
    text_center(d, 1680, "КАРТА ГОДА", font(25, True), WHITE)
    left, top = 105, 1740
    cell_w, cell_h, gap_x, gap_y = 260, 100, 25, 18
    for m in range(1, 13):
        col = (m - 1) % 4
        row = (m - 1) // 4
        x = left + col * (cell_w + gap_x)
        y = top + row * (cell_h + gap_y)
        days_in_month = calendar.monthrange(year, m)[1]
        if m < now.month:
            fraction, label_color, fill_color = 1.0, PAST, PAST
        elif m == now.month:
            fraction, label_color, fill_color = now.day / days_in_month, ORANGE, ORANGE
        else:
            fraction, label_color, fill_color = 0.0, MUTED, TRACK
        d.text((x, y), MONTHS[m - 1], font=font(22, True), fill=label_color)
        d.text((x + cell_w - 54, y), f"{int(round(fraction * 100)):02d}%",
               font=font(19), fill=MUTED)
        d.rounded_rectangle((x, y + 43, x + cell_w, y + 52), radius=5, fill=TRACK)
        if fraction:
            d.rounded_rectangle((x, y + 43, x + max(8, int(cell_w * fraction)), y + 52),
                                radius=5, fill=fill_color)

    # Compact time-management reference.
    section_y = 2125
    text_center(d, section_y, "ЭЙЗЕНХАУЭР  /  РЕШАЙ ПО ВАЖНОСТИ", font(23, True), WHITE)
    cards = [
        ("СДЕЛАТЬ", "Важно + срочно", (63, 48, 39), (255, 166, 112)),
        ("ЗАПЛАНИРОВАТЬ", "Важно, не срочно", (35, 48, 58), (153, 195, 225)),
        ("ДЕЛЕГИРОВАТЬ", "Срочно, не важно", (49, 48, 36), (218, 198, 132)),
        ("УБРАТЬ", "Не важно + не срочно", (39, 42, 46), (174, 180, 186)),
    ]
    card_w, card_h = 530, 112
    positions = [(105, 2180), (685, 2180), (105, 2310), (685, 2310)]
    for (title, subtitle, bg, accent), (x, y) in zip(cards, positions):
        rounded_panel(d, (x, y, x + card_w, y + card_h), fill=bg, outline=bg, radius=18)
        d.text((x + 24, y + 20), title, font=font(22, True), fill=accent)
        d.text((x + 24, y + 60), subtitle, font=font(18), fill=WHITE)

    # Practical rhythm reminder and live date metadata.
    rounded_panel(d, (105, 2470, WIDTH - 105, 2600), fill=(24, 27, 31))
    d.text((145, 2490), "ФОКУС  /  ОТДЫХ", font=font(19, True), fill=ORANGE)
    d.text((145, 2520), "50 МИН  /  10 МИН", font=font(34, True), fill=WHITE)
    d.text((WIDTH - 145, 2500), f"НЕДЕЛЯ {week:02d}", font=font(23, True),
           fill=WHITE, anchor="ra")
    d.text((WIDTH - 145, 2540), f"ОСТАЛОСЬ {days_left} ДНЕЙ", font=font(17),
           fill=MUTED, anchor="ra")

    text_center(d, 2650, "ОДНА ЗАДАЧА ЗА РАЗ  •  СНАЧАЛА ВАЖНОЕ", font(19, True), MUTED)

    out = Path("public/wallpaper.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, "PNG", optimize=True)
    print(f"OK: {year}, day {day_of_year}/{total_days}, {pct:.1f}%, "
          f"{days_left} days left, ISO week {week}")


if __name__ == "__main__":
    main()
