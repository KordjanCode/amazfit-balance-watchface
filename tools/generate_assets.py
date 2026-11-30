#!/usr/bin/env python3
"""Generuje wszystkie grafiki tarczy, plik watchface/layout.js oraz podgląd preview.png.

Uruchomienie:  python3 tools/generate_assets.py
Wymaga: Pillow (pip install pillow)

Ten skrypt jest jedynym źródłem prawdy dla układu: pozycje zapisane w layout.js
są tymi samymi, których używa do złożenia podglądu.
"""
import json
import math
import shutil
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "assets" / "balance" / "images"
FONTS = ROOT / "tools" / "fonts"

S = 480          # rozmiar ekranu Amazfit Balance
C = S // 2       # środek
SS = 4           # nadpróbkowanie kształtów (wygładzanie krawędzi)

# --- paleta: czerń AMOLED + jeden pomarańczowy akcent -----------------------
ORANGE = (255, 106, 0)
WHITE = (242, 242, 242)
GREY = (140, 140, 140)
TICK = (92, 92, 92)
TRACK = (46, 46, 46)
BLACK = (0, 0, 0)
AOD_INDEX = (150, 150, 150)
SHADE = (196, 196, 196)   # ciemniejsza faseta wskazówek

# --- geometria ---------------------------------------------------------------
RING_R = 48        # promień osi pierścienia danych
RING_W = 6         # grubość pierścienia
RING_BOX = 2 * (RING_R + RING_W)
RING_START = 135   # kąt PIL (0 = godz. 3, zgodnie z ruchem wskazówek)
RING_SWEEP = 270   # przerwa 90 stopni na dole
LEVELS = 21        # liczba klatek postępu (co 5%)
KCAL_C = (124, C)
BATT_C = (356, C)
ICON = 56          # rozmiar ikony pogody

HOUR = dict(w=13, length=120, tail=18, tip=34)
MINUTE = dict(w=9, length=192, tail=18, tip=32)
SECOND = dict(w=12, length=200, tail=36)   # parzysta szerokość: oś obrotu dokładnie w środku
CAP = 22
NUM_R = 212        # promień, na którym leżą środki cyfr 12/3/6/9
NUMERALS = {0: "12", 15: "3", 30: "6", 45: "9"}


def font(name, size):
    return ImageFont.truetype(str(FONTS / f"BarlowSemiCondensed-{name}.ttf"), size)


F_TIME = font("SemiBold", 46)
F_DATA = font("SemiBold", 27)
F_DATE = font("Medium", 22)
F_WEEK = font("SemiBold", 22)
F_LABEL = font("Medium", 13)
F_NUM = font("SemiBold", 36)


def save(img, rel):
    path = IMG / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, optimize=True)
    return f"images/{rel}"


def canvas(w, h, fill=(0, 0, 0, 0)):
    return Image.new("RGBA", (w * SS, h * SS), fill)


def down(img):
    return img.resize((img.width // SS, img.height // SS), Image.LANCZOS)


# --- prymitywy rysowane w skali SS -------------------------------------------
def line(d, p0, p1, width, color):
    """Odcinek z zaokrąglonymi końcami; współrzędne w pikselach docelowych."""
    (x0, y0), (x1, y1) = p0, p1
    r = width * SS / 2
    d.line([(x0 * SS, y0 * SS), (x1 * SS, y1 * SS)], fill=color, width=round(width * SS))
    for x, y in (p0, p1):
        d.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r], fill=color)


def disc(d, cx, cy, r, color):
    d.ellipse([(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=color)


def tick(d, angle, r1, r2, width, color):
    """Kreska podziałki; kąt liczony od godz. 12 zgodnie z ruchem wskazówek."""
    a = math.radians(angle)
    dx, dy = math.sin(a), -math.cos(a)
    px, py = math.cos(a), math.sin(a)
    hw = width / 2
    pts = []
    for r, s in ((r1, -1), (r1, 1), (r2, 1), (r2, -1)):
        pts.append(((C + dx * r + px * hw * s) * SS, (C + dy * r + py * hw * s) * SS))
    d.polygon(pts, fill=color)


def gauge(d, cx, cy, frac, color):
    """Łuk pierścienia danych od 0 do frac (0..1), z zaokrąglonymi końcami."""
    if frac <= 0:
        return
    ro = RING_R + RING_W / 2
    end = RING_START + RING_SWEEP * frac
    d.arc([(cx - ro) * SS, (cy - ro) * SS, (cx + ro) * SS, (cy + ro) * SS],
          RING_START, end, fill=color, width=RING_W * SS)
    for ang in (RING_START, end):
        a = math.radians(ang)
        disc(d, cx + RING_R * math.cos(a), cy + RING_R * math.sin(a), RING_W / 2, color)


# --- czcionki obrazkowe ------------------------------------------------------
def glyphs(fnt, color, extra=""):
    """Zwraca (słownik znak -> obraz, szerokość komórki cyfry, wysokość)."""
    _, top, _, bottom = fnt.getbbox("0123456789", anchor="ls")
    pad = 1
    h = -top + max(bottom, 0) + 2 * pad
    base = pad - top
    cell = max(math.ceil(fnt.getlength(c)) for c in "0123456789")
    out = {}
    for ch in "0123456789" + extra:
        w = cell if ch.isdigit() else math.ceil(fnt.getlength(ch)) + 2
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((w / 2, base), ch, font=fnt, fill=color, anchor="ms")
        out[ch] = im
    return out, cell, h


def text_image(fnt, text, color, spacing=0):
    w = math.ceil(sum(fnt.getlength(c) for c in text) + spacing * (len(text) - 1)) + 2
    _, top, _, bottom = fnt.getbbox(text, anchor="ls")
    h = -top + max(bottom, 0) + 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 1
    for c in text:
        d.text((x, 1 - top), c, font=fnt, fill=color, anchor="ls")
        x += fnt.getlength(c) + spacing
    return im


def compose(parts):
    w = sum(p.width for p in parts)
    h = max(p.height for p in parts)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    x = 0
    for p in parts:
        im.alpha_composite(p, (x, 0))
        x += p.width
    return im


# --- ikony pogody ------------------------------------------------------------
STROKE = 2.6


def cloud_layer(ox=0.0, oy=0.0, sc=1.0):
    """Chmura jako kontur z czarnym wypełnieniem (zasłania słońce/księżyc za nią)."""
    mask = Image.new("L", (ICON * SS, ICON * SS), 0)
    d = ImageDraw.Draw(mask)

    def t(x, y):
        return ((ox + x * sc) * SS, (oy + y * sc) * SS)

    for cx, cy, r in ((17, 32, 8), (27, 25, 11), (38, 30, 9)):
        (x0, y0), (x1, y1) = t(cx - r, cy - r), t(cx + r, cy + r)
        d.ellipse([x0, y0, x1, y1], fill=255)
    (x0, y0), (x1, y1) = t(17, 30), t(38, 40)
    d.rectangle([x0, y0, x1, y1], fill=255)
    inner = mask.filter(ImageFilter.MinFilter(2 * round(STROKE * SS) + 1))
    outline = ImageChops.subtract(mask, inner)
    layer = Image.new("RGBA", mask.size, (0, 0, 0, 0))
    layer.paste(BLACK + (255,), (0, 0), mask)
    layer.paste(WHITE + (255,), (0, 0), outline)
    return layer


def sun(d, cx, cy, r):
    disc(d, cx, cy, r, ORANGE)
    disc(d, cx, cy, r - STROKE, BLACK)
    for i in range(8):
        a = math.radians(i * 45)
        line(d, (cx + (r + 3.5) * math.cos(a), cy + (r + 3.5) * math.sin(a)),
             (cx + (r + 7) * math.cos(a), cy + (r + 7) * math.sin(a)), STROKE, ORANGE)


def moon(img, cx, cy, r):
    m = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(m)
    disc(d, cx, cy, r, 255)
    disc(d, cx + r * 0.5, cy - r * 0.4, r * 0.85, 0)
    img.paste(ORANGE + (255,), (0, 0), m)


def weather_icon(sky=None, cloud=True, rain=0, snow=0, hail=0, bolt=False,
                 heavy=False, kind=None):
    img = canvas(ICON, ICON)
    d = ImageDraw.Draw(img)
    if kind == "fog" or kind == "haze":
        rows = ((12, 44), (8, 40), (16, 48), (12, 38))
        for i, (x0, x1) in enumerate(rows):
            y = 16 + i * 8
            line(d, (x0, y), (x1, y), STROKE, WHITE if i % 2 == 0 else GREY)
        if kind == "haze":
            for x, y in ((46, 24), (8, 32), (44, 40)):
                disc(d, x, y, 1.6, ORANGE)
        return down(img)
    if kind == "dust":
        for i in range(4):
            y = 16 + i * 8
            x = 8 + (i % 2) * 5
            while x < 46:
                line(d, (x, y), (min(x + 5, 48), y), STROKE, ORANGE if i == 1 else GREY)
                x += 10
        return down(img)
    if kind == "unknown":
        im = down(img)
        t = text_image(font("SemiBold", 34), "?", GREY)
        im.alpha_composite(t, ((ICON - t.width) // 2, (ICON - t.height) // 2))
        return im

    precip = rain or snow or hail or bolt
    if not cloud:
        if sky == "sun":
            sun(d, 28, 28, 10.5)
        else:
            moon(img, 26, 28, 15)
        return down(img)

    if sky:
        oy = 4 if precip else 9
        if sky == "sun":
            sun(d, 38, 15 + (0 if precip else 2), 7.5)
        else:
            moon(img, 38, 14 + (0 if precip else 4), 10)
        img.alpha_composite(cloud_layer(ox=1, oy=oy, sc=0.86))
        bottom = oy + 40 * 0.86
    else:
        oy = -8 if precip else 1
        img.alpha_composite(cloud_layer(ox=0.5, oy=oy))
        bottom = oy + 40
    d = ImageDraw.Draw(img)

    y0 = bottom + 5
    items = (["bolt"] if bolt else []) + ["rain"] * rain + ["snow"] * snow + ["hail"] * hail
    if bolt:
        items = ["rain"] * (rain // 2) + ["hail"] * (hail // 2) + ["bolt"] + \
                ["rain"] * (rain - rain // 2) + ["hail"] * (hail - hail // 2)
    elif rain and snow:
        items = [("rain", "snow")[i % 2] for i in range(rain + snow)]
    elif rain and hail:
        items = [("rain", "hail")[i % 2] for i in range(rain + hail)]
    n = len(items)
    span = 26 if n > 2 else 14
    x_start = 28 - span / 2 + (1.5 if not sky else -2)
    for i, it in enumerate(items):
        x = x_start + (span * i / (n - 1) if n > 1 else span / 2)
        if it == "rain":
            ln = 11 if heavy else 7
            line(d, (x + 2, y0), (x + 2 - ln * 0.35, y0 + ln), STROKE, WHITE)
        elif it == "snow":
            yy = y0 + 2 + (5 if i % 2 else 0)
            disc(d, x, yy, 2.1, WHITE)
        elif it == "hail":
            yy = y0 + 3 + (4 if i % 2 else 0)
            disc(d, x, yy, 2.8, WHITE)
            disc(d, x, yy, 1.2, BLACK)
        elif it == "bolt":
            pts = [(x + 3, y0 - 6), (x - 4, y0 + 4), (x + 0.5, y0 + 4),
                   (x - 2, y0 + 12), (x + 6, y0 + 1), (x + 1.5, y0 + 1)]
            d.polygon([(px * SS, py * SS) for px, py in pts], fill=ORANGE)
    return down(img)


# kolejność zgodna ze specyfikacją Zepp OS (indeksy 0-28)
WEATHER = [
    dict(sky="sun"),                         # 0  zachmurzenie umiarkowane
    dict(sky="sun", rain=2),                 # 1  przelotny deszcz
    dict(sky="sun", snow=2),                 # 2  przelotny śnieg
    dict(sky="sun", cloud=False),            # 3  słonecznie
    dict(),                                  # 4  pochmurno
    dict(rain=2),                            # 5  lekki deszcz
    dict(snow=2),                            # 6  lekki śnieg
    dict(rain=3),                            # 7  umiarkowany deszcz
    dict(snow=3),                            # 8  umiarkowany śnieg
    dict(snow=4),                            # 9  duży śnieg
    dict(rain=4),                            # 10 duży deszcz
    dict(kind="dust"),                       # 11 burza piaskowa
    dict(rain=2, snow=2),                    # 12 deszcz ze śniegiem
    dict(kind="fog"),                        # 13 mgła
    dict(kind="haze"),                       # 14 zamglenie
    dict(bolt=True, rain=2),                 # 15 burza z deszczem
    dict(snow=5),                            # 16 śnieżyca
    dict(kind="dust"),                       # 17 pył
    dict(rain=5, heavy=True),                # 18 nawalny deszcz
    dict(rain=2, hail=2),                    # 19 deszcz z gradem
    dict(bolt=True, hail=2),                 # 20 burza z gradem
    dict(rain=4, heavy=True),                # 21 ulewa
    dict(kind="dust"),                       # 22 zawieja piaskowa
    dict(kind="dust"),                       # 23 silna burza piaskowa
    dict(rain=3, heavy=True),                # 24 ulewny deszcz
    dict(kind="unknown"),                    # 25 brak danych
    dict(sky="moon"),                        # 26 zachmurzenie nocą
    dict(sky="moon", rain=2),                # 27 przelotny deszcz nocą
    dict(sky="moon", cloud=False),           # 28 bezchmurna noc
]


# --- wskazówki ---------------------------------------------------------------
def lance_hand(w, length, tail, tip):
    """Klasyczna wskazówka: prosty trzon zakończony ostrym grotem tej samej szerokości.

    Dwie fasety (jaśniejsza i ciemniejsza) dają wrażenie szlifowanej stali.
    """
    h = length + tail
    img = canvas(w, h)
    d = ImageDraw.Draw(img)
    cx = w / 2
    end = w * 0.3   # połowa szerokości końca przeciwwagi
    outline = [(cx, 0), (w - 0.5, tip), (w - 0.5, length), (cx + end, h),
               (cx - end, h), (0.5, length), (0.5, tip)]
    left = [(cx, 0), (cx, h), (cx - end, h), (0.5, length), (0.5, tip)]
    d.polygon([(x * SS, y * SS) for x, y in outline], fill=SHADE)
    d.polygon([(x * SS, y * SS) for x, y in left], fill=WHITE)
    return down(img)


def second_hand(w, length, tail):
    h = length + tail
    img = canvas(w, h)
    d = ImageDraw.Draw(img)
    cx = w / 2
    d.polygon([(cx * SS, 0), ((cx + 1) * SS, 10 * SS), ((cx + 1) * SS, h * SS),
               ((cx - 1) * SS, h * SS), ((cx - 1) * SS, 10 * SS)], fill=ORANGE)
    d.rounded_rectangle([(cx - 2.5) * SS, (length + 14) * SS, (cx + 2.5) * SS - 1, h * SS - 1],
                        radius=2.5 * SS, fill=ORANGE)
    disc(d, cx, length, 5, ORANGE)
    disc(d, cx, length, 2, BLACK)
    return down(img)


def cap():
    img = canvas(CAP, CAP)
    d = ImageDraw.Draw(img)
    disc(d, CAP / 2, CAP / 2, 8, SHADE)
    disc(d, CAP / 2, CAP / 2, 6.5, WHITE)
    disc(d, CAP / 2, CAP / 2, 2.5, BLACK)
    return down(img)


def rotated(hand, spec, angle):
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    layer.alpha_composite(hand, (C - spec["w"] // 2, C - spec["length"]))
    return layer.rotate(-angle, resample=Image.BICUBIC, center=(C, C))


# --- główny przebieg ---------------------------------------------------------
def main():
    if IMG.exists():
        shutil.rmtree(IMG)

    L = {"center": C, "levels": LEVELS}

    # czcionki obrazkowe
    time_g, tw, th = glyphs(F_TIME, WHITE, ":")
    data_g, dw, dh = glyphs(F_DATA, WHITE, "%°-")
    date_g, ddw, ddh = glyphs(F_DATE, GREY, ".")
    for ch in "0123456789":
        save(time_g[ch], f"time/{ch}.png")
        save(data_g[ch], f"data/{ch}.png")
        save(date_g[ch], f"date/{ch}.png")
    save(data_g["%"], "data/percent.png")
    save(data_g["°"], "data/degree.png")
    save(data_g["-"], "data/minus.png")
    # obraz "brak danych": dwie kreski
    save(compose([data_g["-"], data_g["-"]]), "data/none.png")

    # dni tygodnia (poniedziałek pierwszy), wyrównane do prawej w stałej komórce
    names = ["PON", "WT", "ŚR", "CZW", "PT", "SOB", "NDZ"]
    week_imgs = [text_image(F_WEEK, n, ORANGE, spacing=1) for n in names]
    ww = max(i.width for i in week_imgs)
    wh = max(i.height for i in week_imgs)
    week = []
    for i, im in enumerate(week_imgs):
        cell = Image.new("RGBA", (ww, wh), (0, 0, 0, 0))
        cell.alpha_composite(im, (ww - im.width, wh - im.height))
        week.append(cell)
        save(cell, f"week/{i + 1}.png")

    # układ: czas cyfrowy i data w dolnej części
    colon, dot = time_g[":"], date_g["."]
    time_w = 4 * tw + colon.width
    time_x = C - time_w // 2
    time_y = 306
    L["time"] = dict(hourX=time_x, minuteX=time_x + 2 * tw + colon.width, y=time_y)
    gap = 8
    date_w = ww + gap + 4 * ddw + dot.width
    date_x = C - date_w // 2
    date_y = time_y + th + 9
    day_x = date_x + ww + gap
    L["date"] = dict(weekX=date_x, weekY=date_y + ddh - wh, dayX=day_x,
                     monthX=day_x + 2 * ddw + dot.width, y=date_y)

    # układ: pogoda u góry
    icon_y = 62
    L["weather"] = dict(iconX=C - ICON // 2, iconY=icon_y, tempX=C - 60,
                        tempY=icon_y + ICON + 4, tempW=120)

    # układ: pierścienie kalorii i baterii
    for key, (cx, cy) in (("kcal", KCAL_C), ("battery", BATT_C)):
        L[key] = dict(ringX=cx - RING_BOX // 2, ringY=cy - RING_BOX // 2,
                      textX=cx - 42, textY=cy - dh // 2 - 4, textW=84)

    L["hands"] = dict(
        hour=dict(posX=HOUR["w"] // 2, posY=HOUR["length"]),
        minute=dict(posX=MINUTE["w"] // 2, posY=MINUTE["length"]),
        second=dict(x=C - SECOND["w"] // 2, y=C - SECOND["length"]),
        cover=dict(x=C - CAP // 2, y=C - CAP // 2),
    )

    # --- tło zwykłe i tło AOD ---
    def background(aod):
        img = canvas(S, S, BLACK + (255,))
        d = ImageDraw.Draw(img)
        for i in range(60):
            if i in NUMERALS:
                continue
            if i % 5 == 0:
                tick(d, i * 6, 214, 236, 4, AOD_INDEX if aod else WHITE)
            elif not aod:
                tick(d, i * 6, 228, 236, 2, TICK)
        if not aod:
            for cx, cy in (KCAL_C, BATT_C):
                gauge(d, cx, cy, 1, TRACK)
            # piktogram baterii w przerwie prawego pierścienia
            bx, by = BATT_C[0] - 10, BATT_C[1] + 31
            d.rounded_rectangle([bx * SS, by * SS, (bx + 18) * SS, (by + 10) * SS],
                                radius=2.5 * SS, outline=GREY, width=round(1.5 * SS))
            d.rounded_rectangle([(bx + 19) * SS, (by + 3) * SS, (bx + 21) * SS, (by + 7) * SS],
                                radius=SS, fill=GREY)
            d.rectangle([(bx + 3) * SS, (by + 3) * SS, (bx + 11) * SS, (by + 7) * SS], fill=GREY)
        img = down(img)
        for i, txt in NUMERALS.items():
            color = ORANGE if i == 0 else (AOD_INDEX if aod else WHITE)
            num = text_image(F_NUM, txt, color)
            a = math.radians(i * 6)
            img.alpha_composite(num, (round(C + NUM_R * math.sin(a) - num.width / 2),
                                      round(C - NUM_R * math.cos(a) - num.height / 2)))
        if not aod:
            label = text_image(F_LABEL, "KCAL", GREY, spacing=1.5)
            img.alpha_composite(label, (KCAL_C[0] - label.width // 2, KCAL_C[1] + 30))
        img.alpha_composite(colon, (time_x + 2 * tw, time_y))
        img.alpha_composite(dot, (day_x + 2 * ddw, date_y))
        return img

    bg = background(False)
    aod_bg = background(True)
    save(bg.convert("RGB"), "bg.png")
    save(aod_bg.convert("RGB"), "aod_bg.png")

    # --- klatki postępu pierścieni ---
    ring = []
    for i in range(LEVELS):
        img = canvas(RING_BOX, RING_BOX)
        gauge(ImageDraw.Draw(img), RING_BOX / 2, RING_BOX / 2, i / (LEVELS - 1), ORANGE)
        ring.append(down(img))
        save(ring[-1], f"ring/{i}.png")

    # --- ikony pogody ---
    icons = [weather_icon(**spec) for spec in WEATHER]
    for i, im in enumerate(icons):
        save(im, f"weather/{i}.png")

    # --- wskazówki ---
    hour = lance_hand(**HOUR)
    minute = lance_hand(**MINUTE)
    second = second_hand(**SECOND)
    cover = cap()
    save(hour, "hands/hour.png")
    save(minute, "hands/minute.png")
    save(second, "hands/second.png")
    save(cover, "hands/cap.png")

    # --- layout.js ---
    js = ("// Plik generowany przez tools/generate_assets.py - nie edytuj ręcznie.\n"
          "export const L = " + json.dumps(L, indent=2) + "\n")
    (ROOT / "watchface" / "layout.js").write_text(js, encoding="utf-8")

    # --- podgląd: te same grafiki i pozycje, przykładowe dane ---
    def centered(im, x, w, y, target):
        target.alpha_composite(im, (x + (w - im.width) // 2, y))

    def digits(g, s):
        return compose([g[c] for c in s])

    def mock(base, aod):
        im = base.copy()
        im.alpha_composite(digits(time_g, "10"), (L["time"]["hourX"], time_y))
        im.alpha_composite(digits(time_g, "09"), (L["time"]["minuteX"], time_y))
        im.alpha_composite(week[0], (L["date"]["weekX"], L["date"]["weekY"]))
        im.alpha_composite(digits(date_g, "30"), (L["date"]["dayX"], date_y))
        im.alpha_composite(digits(date_g, "11"), (L["date"]["monthX"], date_y))
        if not aod:
            wz = L["weather"]
            im.alpha_composite(icons[0], (wz["iconX"], wz["iconY"]))
            centered(digits(data_g, "7°"), wz["tempX"], wz["tempW"], wz["tempY"], im)
            for key, txt, frac in (("kcal", "486", 0.7), ("battery", "78%", 0.78)):
                z = L[key]
                im.alpha_composite(ring[int(frac * (LEVELS - 1))], (z["ringX"], z["ringY"]))
                centered(digits(data_g, txt), z["textX"], z["textW"], z["textY"], im)
        im.alpha_composite(rotated(hour, HOUR, (10 + 9 / 60) * 30))
        im.alpha_composite(rotated(minute, MINUTE, 9 * 6 + 36 * 0.1))
        im.alpha_composite(cover, (L["hands"]["cover"]["x"], L["hands"]["cover"]["y"]))
        if not aod:
            im.alpha_composite(rotated(second, SECOND, 36 * 6))
        mask = Image.new("L", (S * SS, S * SS), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, S * SS - 1, S * SS - 1], fill=255)
        im.putalpha(mask.resize((S, S), Image.LANCZOS))
        return im

    preview = mock(bg, False)
    preview.save(ROOT / "preview.png")
    mock(aod_bg, True).save(ROOT / "preview_aod.png")
    save(preview.resize((324, 324), Image.LANCZOS), "preview.png")

    lit = sum(mock(aod_bg, True).convert("L").point(lambda p: 1 if p > 24 else 0).tobytes())
    total = math.pi * C * C
    print(f"Zapisano {sum(1 for _ in IMG.rglob('*.png'))} grafik w {IMG.relative_to(ROOT)}")
    print(f"AOD: podświetlone {lit / total:.1%} pikseli ekranu (limit Zepp: 10%)")
    print(json.dumps(L))


if __name__ == "__main__":
    main()
