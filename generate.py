from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os

# ---- Настройки ----
WIDTH, HEIGHT = 1320, 2868            # iPhone 17 Pro Max
TIME_ZONE = os.getenv("TIME_ZONE", "Europe/Moscow")
COLS = 15
BG = (20, 20, 22)
PAST = (222, 222, 226)
ORANGE = (245, 128, 59)
FUTURE = (52, 52, 56)
LABEL_GREY = (130, 130, 136)
DOT_R = 13                            # радиус точки
PITCH_X, PITCH_Y = 46, 43             # шаг сетки
GRID_TOP = 1050                       # y центра первой строки
LABEL_Y = 2490                        # y подписи внизу
SS = 3                                # суперсэмплинг для гладких кругов


def font(size, bold=False):
    names = ["DejaVuSans-Bold.ttf", "DejaVuSans.ttf"] if bold else ["DejaVuSans.ttf"]
    for d in ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/dejavu/"):
        for n in names:
            if Path(d + n).exists():
                return ImageFont.truetype(d + n, size)
    return ImageFont.load_default()


def now_local():
    override = os.getenv("FAKE_DATE")  # для проверки: FAKE_DATE=2026-11-05
    if override:
        return datetime.fromisoformat(override).replace(hour=12, tzinfo=ZoneInfo(TIME_ZONE))
    return datetime.now(ZoneInfo(TIME_ZONE))


def main():
    now = now_local()
    year = now.year
    total = (datetime(year + 1, 1, 1) - datetime(year, 1, 1)).days
    elapsed = (now.date() - datetime(year, 1, 1).date()).days + 1   # номер сегодняшнего дня
    remaining = total - elapsed
    pct = round(remaining / total * 100)

    rows = (total + COLS - 1) // COLS
    grid_w = (COLS - 1) * PITCH_X
    x0 = (WIDTH - grid_w) // 2

    # Слой точек рисуем в большом размере и уменьшаем: края получаются гладкими
    big = Image.new("RGB", (WIDTH * SS, HEIGHT * SS), BG)
    d = ImageDraw.Draw(big)

    def circle(cx, cy, r, fill):
        d.ellipse(((cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS), fill=fill)

    centers = {}
    for i in range(total):
        row, col = divmod(i, COLS)
        cx, cy = x0 + col * PITCH_X, GRID_TOP + row * PITCH_Y
        centers[i + 1] = (cx, cy)
        n = i + 1
        if n < elapsed:
            circle(cx, cy, DOT_R, PAST)
        elif n > elapsed:
            circle(cx, cy, DOT_R, FUTURE)

    im = big.resize((WIDTH, HEIGHT), Image.LANCZOS)

    # Сегодняшний день: мягкое свечение + оранжевая точка чуть крупнее
    cx, cy = centers[elapsed]
    glow = Image.new("RGB", (WIDTH, HEIGHT), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill=(120, 58, 22))
    glow = glow.filter(ImageFilter.GaussianBlur(14))
    from PIL import ImageChops
    im = ImageChops.add(im, glow)
    dot = Image.new("RGB", (60 * SS, 60 * SS), BG)
    ImageDraw.Draw(dot).ellipse((30 * SS - 15 * SS, 30 * SS - 15 * SS, 30 * SS + 15 * SS, 30 * SS + 15 * SS), fill=ORANGE)
    dot = dot.resize((60, 60), Image.LANCZOS)
    mask = Image.new("L", (60 * SS, 60 * SS), 0)
    ImageDraw.Draw(mask).ellipse((30 * SS - 15 * SS, 30 * SS - 15 * SS, 30 * SS + 15 * SS, 30 * SS + 15 * SS), fill=255)
    mask = mask.resize((60, 60), Image.LANCZOS)
    im.paste(dot, (cx - 30, cy - 30), mask)

    # Подпись внизу: «56 дн. осталось  15%»
    draw = ImageDraw.Draw(im)
    left, right = f"{remaining} дн. осталось", f"{pct}%"
    fl, fr = font(36, bold=True), font(34)
    wl = draw.textlength(left, font=fl)
    wr = draw.textlength(right, font=fr)
    gap = 48
    x = (WIDTH - (wl + gap + wr)) / 2
    draw.text((x, LABEL_Y), left, font=fl, fill=ORANGE)
    draw.text((x + wl + gap, LABEL_Y + 2), right, font=fr, fill=LABEL_GREY)

    out = Path("public/wallpaper.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, "PNG", optimize=True)
    print(f"OK: день {elapsed}/{total}, осталось {remaining} ({pct}%)")


if __name__ == "__main__":
    main()
