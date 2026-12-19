#!/usr/bin/env python3
"""Generates seasonal pixel-art SVGs for the khanhx419 GitHub profile README.

    python tools/gen_assets.py                  # season picked from today's date (Vietnam time)
    python tools/gen_assets.py --season autumn  # force a season

The banner and footer follow the four seasons; the other assets stay the same.

All assets are self-contained SVGs using CSS and SMIL animation only
(no scripts, no external fonts or network requests).
"""
from __future__ import annotations

import argparse
import math
import random
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

SANS = "'Segoe UI',-apple-system,BlinkMacSystemFont,'Helvetica Neue',Ubuntu,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
# scenes also hide moving things, which would otherwise freeze in a row at the top edge
REDUCED_SCENE = "@media (prefers-reduced-motion:reduce){*{animation:none!important}.pf,.pw,.pu,.drift,.fly,.shoot,.fwr,.gust,.met,.drip{display:none}}"

# Starry Night / Aurora palette
INK = "#040714"
STARLIGHT = "#e0f2fe"
CREAM = "#f0f9ff"
CYAN = "#38bdf8"
SKY = "#7dd3fc"
MINT = "#34d399"
TEAL = "#5eead4"
INDIGO = "#818cf8"
VIOLET = "#c084fc"
AMBER = "#fbbf24"
PINK = "#f472b6"
GOOD, OK, BAD = "#4ade80", "#facc15", "#f87171"

# ------------------------------------------------------------------ 5x7 pixel font
_FONT_SRC = {
    "A": ".###. #...# #...# ##### #...# #...# #...#",
    "B": "####. #...# #...# ####. #...# #...# ####.",
    "C": ".###. #...# #.... #.... #.... #...# .###.",
    "D": "####. #...# #...# #...# #...# #...# ####.",
    "E": "##### #.... #.... ####. #.... #.... #####",
    "F": "##### #.... #.... ####. #.... #.... #....",
    "G": ".###. #...# #.... #.### #...# #...# .####",
    "H": "#...# #...# #...# ##### #...# #...# #...#",
    "I": ".###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.",
    "J": "..### ...#. ...#. ...#. ...#. #..#. .##..",
    "K": "#...# #..#. #.#.. ##... #.#.. #..#. #...#",
    "L": "#.... #.... #.... #.... #.... #.... #####",
    "M": "#...# ##.## #.#.# #.#.# #...# #...# #...#",
    "N": "#...# #...# ##..# #.#.# #..## #...# #...#",
    "O": ".###. #...# #...# #...# #...# #...# .###.",
    "P": "####. #...# #...# ####. #.... #.... #....",
    "Q": ".###. #...# #...# #...# #.#.# #..#. .##.#",
    "R": "####. #...# #...# ####. #.#.. #..#. #...#",
    "S": ".#### #.... #.... .###. ....# ....# ####.",
    "T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "U": "#...# #...# #...# #...# #...# #...# .###.",
    "V": "#...# #...# #...# #...# #...# .#.#. ..#..",
    "W": "#...# #...# #...# #.#.# #.#.# #.#.# .#.#.",
    "X": "#...# #...# .#.#. ..#.. .#.#. #...# #...#",
    "Y": "#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..",
    "Z": "##### ....# ...#. ..#.. .#... #.... #####",
    "0": ".###. #...# #..## #.#.# ##..# #...# .###.",
    "1": "..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.",
    "2": ".###. #...# ....# ...#. ..#.. .#... #####",
    "3": "####. ....# ....# .###. ....# ....# ####.",
    "4": "...#. ..##. .#.#. #..#. ##### ...#. ...#.",
    "5": "##### #.... ####. ....# ....# #...# .###.",
    "6": ".###. #.... #.... ####. #...# #...# .###.",
    "7": "##### ....# ...#. ..#.. .#... .#... .#...",
    "8": ".###. #...# #...# .###. #...# #...# .###.",
    "9": ".###. #...# #...# .#### ....# ....# .###.",
    " ": "..... ..... ..... ..... ..... ..... .....",
    ".": "..... ..... ..... ..... ..... ..... ..#..",
    ",": "..... ..... ..... ..... ..... ..#.. .#...",
    "-": "..... ..... ..... .###. ..... ..... .....",
    ">": ".#... ..#.. ...#. ....# ...#. ..#.. .#...",
    "_": "..... ..... ..... ..... ..... ..... #####",
    "!": "..#.. ..#.. ..#.. ..#.. ..#.. ..... ..#..",
    "'": "..#.. ..#.. ..... ..... ..... ..... .....",
    "·": "..... ..... ..... ..#.. ..... ..... .....",
    "/": "....# ....# ...#. ..#.. .#... #.... #....",
    "+": "..... ..#.. ..#.. ##### ..#.. ..#.. .....",
    ":": "..... ..#.. ..... ..... ..... ..#.. .....",
    "?": ".###. #...# ....# ...#. ..#.. ..... ..#..",
    "&": ".##.. #..#. .##.. .#.#. #...# #..#. .##.#",
}
GLYPHS = {k: v.split() for k, v in _FONT_SRC.items()}
ADV = 6


def num(v: float) -> str:
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def rects_to_d(rects) -> str:
    return "".join(f"M{num(x)} {num(y)}h{num(w)}v{num(h)}h{num(-w)}z" for x, y, w, h in rects)


def bitmap_rects(rows, x0, y0, p, on="#"):
    out = []
    for r, row in enumerate(rows):
        c = 0
        while c < len(row):
            if row[c] in on:
                s = c
                while c < len(row) and row[c] in on:
                    c += 1
                out.append((x0 + s * p, y0 + r * p, (c - s) * p, p))
            else:
                c += 1
    return out


def text_rects(text, x0, y0, p):
    out = []
    for i, ch in enumerate(text.upper()):
        if ch not in GLYPHS:
            raise ValueError(f"Unsupported glyph: {ch!r} in {text!r}")
        out += bitmap_rects(GLYPHS[ch], x0 + i * ADV * p, y0, p)
    return out


def text_d(text, x0, y0, p) -> str:
    return rects_to_d(text_rects(text, x0, y0, p))


def text_w(text, p) -> float:
    return (len(text) * ADV - 1) * p


def svg_open(w, h, label, extra=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{esc(label)}"{extra}><title>{esc(label)}</title>'
    )


def write(name: str, svg: str):
    path = (CUR["out"] or OUT) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg, encoding="utf-8")
    print(f"  {name:<22} {len(svg.encode()) / 1024:6.1f} KB")


# ------------------------------------------------------------------ scenery helpers
def interp(points, x):
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x0 <= x <= x1:
            t = (x - x0) / (x1 - x0)
            t = (1 - math.cos(t * math.pi)) / 2
            return y0 + (y1 - y0) * t
    return points[-1][1]


def ridge(points, width, p, seed, jitter):
    rng = random.Random(seed)
    tops, n = [], 0.0
    for i in range(width // p):
        n = max(-jitter, min(jitter, n + rng.uniform(-jitter, jitter) * 0.6))
        y = interp(points, i * p + p / 2) + n
        tops.append(round(y / p) * p)
    return tops


def ridge_d(tops, p, bottom, rim=False):
    rects, i = [], 0
    while i < len(tops):
        j = i
        while j + 1 < len(tops) and tops[j + 1] == tops[i]:
            j += 1
        h = p if rim else bottom - tops[i]
        rects.append((i * p, tops[i], (j - i + 1) * p, h))
        i = j + 1
    return rects_to_d(rects)


def disc_cells(cx, cy, r0, r1, p, span):
    rows = {}
    for gy in range(int(cy - span), int(cy + span), p):
        for gx in range(int(cx - span), int(cx + span), p):
            d = math.hypot(gx + p / 2 - cx, gy + p / 2 - cy)
            if r0 < d <= r1:
                rows.setdefault(gy, []).append(gx)
    rects = []
    for gy, xs in rows.items():
        xs.sort()
        s = prev = xs[0]
        for x in xs[1:] + [None]:
            if x is not None and x == prev + p:
                prev = x
                continue
            rects.append((s, gy, prev - s + p, p))
            if x is not None:
                s = prev = x
    return rects_to_d(rects)


CLOUD_A = [
    "......###.........",
    "....#######..##...",
    "..############....",
    ".###############..",
    "##################",
]
CLOUD_B = [
    "....####....",
    "..########..",
    ".##########.",
    "############",
]


def night_cloud(rows, x, y, p):
    shades = ["#294270", "#22365e", "#1b2c4f", "#152340", "#101a33"]
    n = len(rows)
    out = []
    for r, row in enumerate(rows):
        col = shades[min(len(shades) - 1, round(r * (len(shades) - 1) / max(1, n - 1)))]
        out.append(f'<path fill="{col}" d="{rects_to_d(bitmap_rects([row], x, y + r * p, p))}"/>')
    return "".join(out)


def pine_trees(tops, p, horizon, seed=419):
    """Places crisp pixel pine silhouettes along the foreground ridge."""
    rng = random.Random(seed)
    rects = []
    x = 15
    while x < 1185:
        idx = min(len(tops) - 1, x // p)
        base_y = tops[idx]
        if base_y < horizon - 5 and rng.random() < 0.52:
            h = rng.choice([3, 4, 5])
            for tier in range(h):
                w_cells = 1 + tier * 2
                ty = base_y - (h - tier) * p
                tx = x - tier * p
                rects.append((tx, ty, w_cells * p, p))
            x += rng.choice([25, 35, 45])
        else:
            x += 20
    return rects_to_d(rects)


# ------------------------------------------------------------------ seasons
# Season boundaries follow the Vietnamese solar terms (tiết khí):
# Lập xuân ~4 Feb, Lập hạ ~5 May, Lập thu ~7 Aug, Lập đông ~7 Nov.
SEASON_ORDER = ["spring", "summer", "autumn", "winter"]
VN_TZ = timezone(timedelta(hours=7))


def season_for(d: date) -> str:
    md = (d.month, d.day)
    if (2, 4) <= md < (5, 5):
        return "spring"
    if (5, 5) <= md < (8, 7):
        return "summer"
    if (8, 7) <= md < (11, 7):
        return "autumn"
    return "winter"


ICONS = {
    "spring": [".#...#.", "###.###", ".#####.", "..#o#..", ".#####.", "###.###", ".#...#."],
    "summer": ["#..#..#", ".#...#.", "..###..", "#.###.#", "..###..", ".#...#.", "#..#..#"],
    "autumn": ["....###", "...####", "..#####", ".####.#", "####.#.", ".##.#..", "#......"],
    "winter": ["#..#..#", ".#.#.#.", "..###..", "#######", "..###..", ".#.#.#.", "#..#..#"],
}

THEMES = {
    "spring": dict(
        title="SPRING", word="blossoming spring dawn",
        sky=[(0, "#101c3f"), (35, "#152656"), (70, "#1d3368"), (105, "#2b437a"), (135, "#3f5389"),
             (165, "#5b6197"), (190, "#7e6ca0"), (215, "#a77aa3"), (235, "#cf8fa4"), (250, "#eaa9a8")],
        stars=(26, 120), star_cols=["#f8fafc", "#fde2ec", "#e0e7ff"],
        body=dict(kind="sun", x=905, y=184, r=34, cols=("#ffe4c4", "#fff0dc", "#fffaf0"),
                  halo=("#fbcfe8", "#fde68a")),
        clouds=["#f6c1cd", "#e2a3bc", "#c08aae", "#9a73a0", "#79608f"],
        far=("#4b4f88", "#5d5f97", "#8d8cc2"), mid=("#24485a", "#2d5966", "#4f8a78"), near="#132b2e",
        snowcap=False,
        lake=["#5f5c91", "#3f4577", "#262d56"], line="#f9c6cf", glint=("#fff1dc", "#fbcfe8"),
        name=("#ffffff", "#fde2ec", "#f9a8d4"), greet="#fde2ec", type_col="#fff1f6",
        prompt="#f9a8d4", cursor="#f472b6", shadow="#1b1a3d", accent="#f9a8d4",
        ground=("#8fdc8f", "#4f9a5e", "#1c3b2c"), grass_dots=["#fbcfe8", "#fde68a", "#ffffff"],
        trunk=("#3b2530", "#6a4652"), foliage=("#c9557f", "#ec84ad", "#ffb8d2", "#fff0f6"),
        particles="petals", birds="swallows", aurora=False, shooting=False, fx="rays",
        foot="SEE YOU WHEN THE BLOSSOMS BLOOM",
    ),
    "summer": dict(
        title="SUMMER", word="golden summer sunset",
        sky=[(0, "#130f34"), (35, "#1d1545"), (70, "#2c1b57"), (105, "#442264"), (135, "#642a6c"),
             (165, "#8b336d"), (190, "#b23f67"), (215, "#d6545d"), (235, "#ef7653"), (250, "#fb9e57")],
        stars=(34, 110), star_cols=["#fff7ed", "#fde68a", "#fbcfe8"],
        body=dict(kind="sunset", x=905, y=226, r=58, cols=("#fff3b0", "#ffd166", "#ffae45", "#ff8250", "#ff5f6d"),
                  halo=("#ff9f45", "#ffd27a")),
        clouds=["#4e2766", "#6c2e6e", "#97406f", "#cc5f6b", "#f4986b"],
        far=("#55296a", "#6a3175", "#9a4a7f"), mid=("#2f1c4e", "#3c2259", "#6a3069"), near="#170d2b",
        snowcap=False,
        lake=["#84406f", "#55295f", "#2c1a42"], line="#ffb35c", glint=("#fff3b0", "#ffb35c"),
        name=("#fffbea", "#ffe08a", "#ff9f45"), greet="#ffe3b3", type_col="#fff4e0",
        prompt="#ff7aa2", cursor="#ffb35c", shadow="#1a0f30", accent="#ffb35c",
        ground=("#3f8f4a", "#286c3a", "#122a1f"), grass_dots=["#a3e635", "#fde68a"],
        trunk=("#1d1420", "#3a2630"), foliage=("#123d2a", "#1b5e36", "#2e8b46", "#9ad85a"),
        particles="fireflies", birds=None, aurora=False, shooting=False, fx="strata",
        foot="SEE YOU UNDER THE SUMMER SUN",
    ),
    "autumn": dict(
        title="AUTUMN", word="amber autumn evening",
        sky=[(0, "#0a0d22"), (35, "#10142d"), (70, "#171b3a"), (105, "#202246"), (135, "#2c2a52"),
             (165, "#3c3159"), (190, "#523a5c"), (215, "#6d455c"), (235, "#8c535a"), (250, "#ab6556")],
        stars=(80, 175), star_cols=["#fff7ed", "#fde68a", "#fed7aa"],
        body=dict(kind="moon", x=770, y=96, r=38, cols=("#f59e0b", "#fbbf24", "#fde68a"), crater="#d97706",
                  halo=("#f59e0b", "#fcd34d")),
        clouds=["#4b3b5f", "#3e3253", "#332b48", "#29243e", "#201d34"],
        far=("#3a2f52", "#46375c", "#7a5672"), mid=("#2a2140", "#33284a", "#6a4252"), near="#120e1f",
        snowcap=False,
        lake=["#2d2542", "#1f1a33", "#130f23"], line="#f59e0b", glint=("#fde68a", "#f59e0b"),
        name=("#fff7ed", "#fed7aa", "#fb923c"), greet="#fed7aa", type_col="#fff7ed",
        prompt="#f87171", cursor="#fb923c", shadow="#1a1020", accent="#fb923c",
        ground=("#a8873f", "#6f5a2b", "#241c14"), grass_dots=["#f97316", "#dc2626", "#facc15"],
        trunk=("#24160f", "#4a2e20"), foliage=("#8f2a12", "#d24f1c", "#f59e0b", "#fde68a"),
        particles="leaves", birds="geese", aurora=False, shooting=True, fx="milkyway",
        foot="SEE YOU AMONG THE FALLING LEAVES",
    ),
    "winter": dict(
        title="WINTER", word="snowy winter night with aurora",
        sky=[(0, "#040714"), (35, "#060b1d"), (70, "#091129"), (105, "#0c1736"), (135, "#101e45"),
             (165, "#142754"), (190, "#193163"), (215, "#1e3c72"), (235, "#254980"), (250, "#2f578c")],
        stars=(95, 200), star_cols=["#f8fafc", "#bae6fd", "#e0e7ff"],
        body=dict(kind="moon", x=905, y=106, r=40, cols=("#cbd5e1", "#e2e8f0", "#f8fafc"), crater="#94a3b8",
                  halo=("#7dd3fc", "#bae6fd")),
        clouds=["#2b406c", "#23365d", "#1c2c4e", "#162340", "#111b34"],
        far=("#1c2c55", "#25386a", "#3f5d9c"), mid=("#111c3b", "#172650", "#2a467e"), near="#070d20",
        snowcap=True,
        lake=["#0d1730", "#091126", "#060b1b"], line="#7dd3fc", glint=("#e0f2fe", "#7dd3fc"),
        name=("#ffffff", "#bae6fd", "#38bdf8"), greet="#bae6fd", type_col="#e0f2fe",
        prompt="#c084fc", cursor="#38bdf8", shadow="#0b1530", accent="#7dd3fc",
        ground=("#f1f6ff", "#c3d3ea", "#101a33"), grass_dots=["#ffffff"],
        trunk=("#151a2e", "#2c3553"), foliage=None, snow="#eaf2ff",
        particles="snow", birds=None, aurora=True, shooting=True, fx="aurora",
        foot="SEE YOU UNDER THE WINTER STARS",
    ),
}


# ------------------------------------------------------------------ Vietnamese lunar calendar
# Hồ Ngọc Đức's algorithm (astronomical new moons and solar terms), Vietnam time zone.
def _jd(dd, mm, yy):
    a = (14 - mm) // 12
    y, m = yy + 4800 - a, mm + 12 * a - 3
    jd = dd + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045
    if jd < 2299161:
        jd = dd + (153 * m + 2) // 5 + 365 * y + y // 4 - 32083
    return jd


def _jd_to_date(jd):
    if jd > 2299160:
        a = jd + 32044
        b = (4 * a + 3) // 146097
        c = a - (b * 146097) // 4
    else:
        b, c = 0, jd + 32082
    d = (4 * c + 3) // 1461
    e = c - (1461 * d) // 4
    m = (5 * e + 2) // 153
    return date(b * 100 + d - 4800 + m // 10, m + 3 - 12 * (m // 10), e - (153 * m + 2) // 5 + 1)


def _new_moon_day(k, tz=7):
    T = k / 1236.85
    T2, T3, dr = T * T, T * T * T, math.pi / 180
    jd1 = 2415020.75933 + 29.53058868 * k + 0.0001178 * T2 - 0.000000155 * T3
    jd1 += 0.00033 * math.sin((166.56 + 132.87 * T - 0.009173 * T2) * dr)
    M = 359.2242 + 29.10535608 * k - 0.0000333 * T2 - 0.00000347 * T3
    Mpr = 306.0253 + 385.81691806 * k + 0.0107306 * T2 + 0.00001236 * T3
    F = 21.2964 + 390.67050646 * k - 0.0016528 * T2 - 0.00000239 * T3
    c1 = (0.1734 - 0.000393 * T) * math.sin(M * dr) + 0.0021 * math.sin(2 * dr * M)
    c1 -= 0.4068 * math.sin(Mpr * dr) - 0.0161 * math.sin(dr * 2 * Mpr)
    c1 -= 0.0004 * math.sin(dr * 3 * Mpr)
    c1 += 0.0104 * math.sin(dr * 2 * F) - 0.0051 * math.sin(dr * (M + Mpr))
    c1 -= 0.0074 * math.sin(dr * (M - Mpr)) + 0.0004 * math.sin(dr * (2 * F + M))
    c1 -= 0.0004 * math.sin(dr * (2 * F - M)) - 0.0006 * math.sin(dr * (2 * F + Mpr))
    c1 += 0.0010 * math.sin(dr * (2 * F - Mpr)) + 0.0005 * math.sin(dr * (2 * Mpr + M))
    if T < -11:
        dt = 0.001 + 0.000839 * T + 0.0002261 * T2 - 0.00000845 * T3 - 0.000000081 * T * T3
    else:
        dt = -0.000278 + 0.000265 * T + 0.000262 * T2
    return math.floor(jd1 + c1 - dt + 0.5 + tz / 24)


def _sun_longitude(jdn, tz=7):
    T = (jdn - 0.5 - tz / 24 - 2451545.0) / 36525
    T2, dr = T * T, math.pi / 180
    M = 357.52910 + 35999.05030 * T - 0.0001559 * T2 - 0.00000048 * T * T2
    L0 = 280.46645 + 36000.76983 * T + 0.0003032 * T2
    DL = (1.914600 - 0.004817 * T - 0.000014 * T2) * math.sin(dr * M)
    DL += (0.019993 - 0.000101 * T) * math.sin(dr * 2 * M) + 0.000290 * math.sin(dr * 3 * M)
    L = (L0 + DL) * dr
    L -= math.pi * 2 * math.floor(L / (math.pi * 2))
    return math.floor(L / math.pi * 6)


def _lunar_month11(yy):
    k = math.floor((_jd(31, 12, yy) - 2415021) / 29.530588853)
    nm = _new_moon_day(k)
    return _new_moon_day(k - 1) if _sun_longitude(nm) >= 9 else nm


def _leap_month_offset(a11):
    k = math.floor((a11 - 2415021.076998695) / 29.530588853 + 0.5)
    i, arc = 1, _sun_longitude(_new_moon_day(k + 1))
    while True:
        last = arc
        i += 1
        arc = _sun_longitude(_new_moon_day(k + i))
        if not (arc != last and i < 14):
            return i - 1


def lunar_to_solar(ld, lm, ly):
    """Solar date of lunar day/month/year (non-leap month)."""
    a11, b11 = (_lunar_month11(ly - 1), _lunar_month11(ly)) if lm < 11 else (_lunar_month11(ly), _lunar_month11(ly + 1))
    k = math.floor(0.5 + (a11 - 2415021.076998695) / 29.530588853)
    off = (lm - 11) % 12
    if b11 - a11 > 365 and off >= _leap_month_offset(a11):
        off += 1
    return _jd_to_date(_new_moon_day(k + off) + ld - 1)


CAN = ["CANH", "TAN", "NHAM", "QUY", "GIAP", "AT", "BINH", "DINH", "MAU", "KY"]
CHI = ["THAN", "DAU", "TUAT", "HOI", "TY", "SUU", "DAN", "MAO", "THIN", "TY", "NGO", "MUI"]


def can_chi(y):
    return f"{CAN[y % 10]} {CHI[y % 12]}"


# Vietnamese zodiac in English (Vietnam has the Buffalo and the Cat)
ZODIAC = ["MONKEY", "ROOSTER", "DOG", "PIG", "RAT", "BUFFALO", "TIGER", "CAT", "DRAGON", "SNAKE", "HORSE", "GOAT"]


# ------------------------------------------------------------------ Vietnamese holidays
# Each holiday decorates the seasonal scene; the greeting is typed first in the tagline.
HOLIDAY_ICONS = {
    "lantern": ["..###..", ".#####.", "#######", "#######", "#######", ".#####.", "..#.#.."],
    "star": ["...#...", "...#...", "#######", ".#####.", "..###..", ".##.##.", "#.....#"],
    "heart": [".##.##.", "#######", "#######", ".#####.", "..###..", "...#...", "......."],
    "spark": ["#..#..#", ".#.#.#.", "..#.#..", "###.###", "..#.#..", ".#.#.#.", "#..#..#"],
    "tree": ["...#...", "..###..", ".#####.", "..###..", ".#####.", "#######", "...#..."],
}


def holidays_in_year(y):
    """Holidays whose day falls in year y. `start`..`end` are the days themselves (greeting);
    the `lead` days before them show the decorations with a countdown instead."""
    tet = lunar_to_solar(1, 1, y)
    mid = lunar_to_solar(15, 8, y)
    hung = lunar_to_solar(10, 3, y)
    d = lambda m, dd: date(y, m, dd)
    one = timedelta(days=1)
    H = lambda key, start, end, lead, name, chip, icon, accent, greet, decor: dict(
        key=key, start=start, end=end, lead=lead, name=name, chip=chip, icon=icon, accent=accent, greet=greet, decor=decor)
    return [
        H("newyear", d(1, 1), d(1, 1), 3, f"NEW YEAR {y}", "NEW YEAR", "spark", "#fde68a",
          f"HAPPY NEW YEAR {y}", ["fireworks"]),
        H("tet", tet, tet + 2 * one, 7, "TET", f"TET {y}", "lantern", "#f87171",
          f"HAPPY TET {y} · YEAR OF THE {ZODIAC[y % 12]}", ["lanterns", "fireworks", "mai"]),
        H("women_intl", d(3, 8), d(3, 8), 3, "WOMEN'S DAY", "8/3", "heart", "#f9a8d4",
          "HAPPY WOMEN'S DAY 8/3", ["hearts"]),
        H("hung", hung, hung, 3, "HUNG KINGS DAY", "HUNG KINGS", "star", "#fca5a5",
          "HUNG KINGS COMMEMORATION DAY", ["flag"]),
        H("reunification", d(4, 30), d(4, 30), 5, "REUNIFICATION DAY", "30/4", "star", "#fca5a5",
          "HAPPY REUNIFICATION DAY 30/4", ["flag", "fireworks"]),
        H("labour", d(5, 1), d(5, 1), 0, "LABOUR DAY", "1/5", "star", "#fca5a5",
          "HAPPY LABOUR DAY 1/5", ["flag"]),
        H("national", d(9, 2), d(9, 2), 5, "NATIONAL DAY", "NATIONAL DAY", "star", "#fca5a5",
          "HAPPY NATIONAL DAY 2/9", ["flag", "fireworks"]),
        H("midautumn", mid, mid, 5, "MID-AUTUMN FESTIVAL", "MID-AUTUMN", "star", "#fde047",
          "HAPPY MID-AUTUMN FESTIVAL", ["star_lanterns"]),
        H("women_vn", d(10, 20), d(10, 20), 3, "VIETNAMESE WOMEN'S DAY", "20/10", "heart", "#f9a8d4",
          "HAPPY VIETNAMESE WOMEN'S DAY", ["hearts"]),
        H("teachers", d(11, 20), d(11, 20), 3, "TEACHERS' DAY", "20/11", "heart", "#fda4af",
          "HAPPY TEACHERS' DAY 20/11", ["flowers"]),
        H("christmas", d(12, 24), d(12, 25), 5, "CHRISTMAS", "CHRISTMAS", "tree", "#86efac",
          "MERRY CHRISTMAS", ["xmas"]),
    ]


def holiday_for(d: date):
    """The holiday to show on day d: its day(s) win over any countdown; the nearest countdown wins otherwise."""
    best = None
    for h in holidays_in_year(d.year) + holidays_in_year(d.year + 1):
        if h["start"] <= d <= h["end"]:
            return dict(h, phase="day", line=h["greet"])
        left = (h["start"] - d).days
        if 0 < left <= h["lead"] and (best is None or left < best["left"]):
            line = f"{h['name']} IS TOMORROW!" if left == 1 else f"{left} DAYS UNTIL {h['name']}"
            best = dict(h, phase="lead", left=left, line=line,
                        decor=[x for x in h["decor"] if x != "fireworks"])  # fireworks wait for the day
    return best


MAI = ("#a16207", "#eab308", "#fde047", "#fffbeb")


def theme_for(season, holiday=None):
    th = dict(THEMES[season])
    th["holiday"] = holiday
    if not holiday:
        return th
    decor = holiday["decor"]
    if "mai" in decor:  # Tết: the shore tree blooms with yellow apricot (hoa mai), petals drift
        th.update(foliage=MAI, particles="petals", trunk=("#2a1a14", "#5a3a28"))
    if "xmas" in decor:
        th.update(particles="snow", snow=th.get("snow", "#eaf2ff"))
    if "hearts" in decor or "flowers" in decor:
        th["rising"] = "flowers" if "flowers" in decor else "hearts"
    th.update(foot=holiday["line"], accent=holiday["accent"])
    return th


# ------------------------------------------------------------------ holiday decorations
LANTERN_SPR = ["...ggg...", ".rrrrrrr.", "rryrrrrdr", "rryrrrrdr", "rryrrrrdr", "rrrrrrrdr",
               ".rrrrrrr.", "...ggg...", "....g....", "....g....", "...g.g..."]
STAR_SPR = [".....#.....", "....###....", "....#y#....", "###########", ".####y####.", "..#######..",
            "...#####...", "..###.###..", "..##...##..", ".##.....##.", ".#.......#."]


def multi(rows, x, y, p, palette):
    return "".join(
        f'<path fill="{col}" d="{rects_to_d(bitmap_rects(rows, x, y, p, on=ch))}"/>' for ch, col in palette.items()
    )


def hanging(kind, spots):
    out = []
    for i, (x, length) in enumerate(spots):
        if kind == "lanterns":
            spr = multi(LANTERN_SPR, x - 18, length, 4, {"r": "#dc2626", "d": "#991b1b", "y": "#f87171", "g": "#facc15"})
            glow = f'<path fill="#f87171" fill-opacity=".18" d="{disc_cells(x, length + 20, 0, 34, 5, 40)}"/>'
        else:
            body = "#facc15" if i % 2 == 0 else "#ef4444"
            spr = multi(STAR_SPR, x - 22, length, 4, {"#": body, "y": "#fff7ed"})
            spr += f'<rect x="{x - 2}" y="{length + 44}" width="4" height="14" fill="{body}"/>'
            glow = f'<path fill="{body}" fill-opacity=".16" d="{disc_cells(x, length + 22, 0, 36, 5, 42)}"/>'
        out.append(
            f'<g class="swing" style="transform-origin:{x}px 0px;animation-delay:-{i * .7:.1f}s">'
            f'<rect x="{x - 1}" y="0" width="2" height="{length}" fill="#fde68a" opacity=".55"/>{glow}{spr}</g>'
        )
    return "".join(out)


FW_COLS = ["#fde047", "#f87171", "#60a5fa", "#4ade80", "#f472b6", "#fb923c", "#c084fc"]


def fireworks_css(n=14):
    css = [".fwr{animation:fwr 3.6s linear infinite both}"
           "@keyframes fwr{0%{transform:translateY(150px);opacity:1}22%{transform:translateY(0);opacity:1}23%,100%{opacity:0}}"
           ".fws{animation:3.6s ease-out infinite both}"]
    for ring, R in (("o", 42), ("i", 22)):
        for k in range(n):
            a = 2 * math.pi * k / n
            x1, y1 = math.cos(a) * R, math.sin(a) * R
            css.append(
                f"@keyframes fw{ring}{k}{{0%,22%{{transform:translate(0,0);opacity:0}}25%{{opacity:1}}"
                f"70%{{transform:translate({x1:.0f}px,{y1 + 6:.0f}px);opacity:1}}"
                f"100%{{transform:translate({x1 * 1.1:.0f}px,{y1 + 18:.0f}px);opacity:0}}}}"
            )
    return "".join(css)


def fireworks(spots, rng, n=14):
    out = []
    for i, (cx, cy, s) in enumerate(spots):
        delay = i * 0.9 + rng.uniform(0, .4)
        c1, c2 = rng.sample(FW_COLS, 2)
        g = [f'<g transform="translate({cx} {cy}) scale({s})">',
             f'<rect class="fwr" style="animation-delay:-{delay:.2f}s" x="-2" y="0" width="4" height="8" fill="#fef3c7"/>']
        for ring, R, col, sz in (("o", 42, c1, 5), ("i", 22, c2, 4)):
            for k in range(n):
                a = 2 * math.pi * k / n
                sx, sy = math.cos(a) * R * .8, math.sin(a) * R * .8
                g.append(
                    f'<rect class="fws" style="animation-name:fw{ring}{k};animation-delay:-{delay:.2f}s" '
                    f'transform="translate({sx:.0f} {sy:.0f})" x="{-sz / 2}" y="{-sz / 2}" width="{sz}" height="{sz}" fill="{col}"/>'
                )
        g.append("</g>")
        out.append("".join(g))
    return "".join(out)


def vn_flag(x, ground):
    """Waving flag on a pole planted on the shore; the cloth streams left with the wind."""
    top = ground - 104
    out = [f'<rect x="{x}" y="{top}" width="4" height="{ground - top}" fill="#cbd5e1"/>',
           f'<rect x="{x - 1}" y="{top - 4}" width="6" height="5" fill="#facc15"/>']
    cols, rows, p = 14, 9, 4
    star = [".....#.....", "....###....", "###########", ".#########.", "...#####...", "..###.###..", ".##.....##."]
    sx, sy = 2, 1  # star offset in cells
    for c in range(cols):
        cx = x - (cols - c) * p
        cells_star = [r for r in range(len(star)) if 0 <= c - sx < len(star[0]) and star[r][c - sx] == "#"]
        col = [f'<rect x="{cx}" y="{top}" width="{p}" height="{rows * p}" fill="#da251d"/>']
        for r in cells_star:
            col.append(f'<rect x="{cx}" y="{top + (r + sy) * p}" width="{p}" height="{p}" fill="#ffde00"/>')
        out.append(f'<g class="wave" style="animation-delay:-{c * .12:.2f}s">{"".join(col)}</g>')
    return "".join(out)


HEART = [".#.#.", "#####", ".###.", "..#.."]
FLOWER = [".#.", "#o#", ".#."]


def rising(kind, rng, W, H, count):
    out = []
    for _ in range(count):
        x = rng.randrange(20, W - 20)
        dur = rng.uniform(7, 12) * H / 360 + 2
        if kind == "hearts":
            col = rng.choice(["#f472b6", "#fb7185", "#f9a8d4", "#ef4444"])
            shape = f'<path fill="{col}" d="{rects_to_d(bitmap_rects(HEART, x, 0, 3))}"/>'
        else:
            col = rng.choice(["#f9a8d4", "#fda4af", "#fde68a", "#c4b5fd"])
            shape = multi(FLOWER, x, 0, 3, {"#": col, "o": "#fef3c7"})
        out.append(
            f'<g class="pu" style="animation-duration:{dur:.1f}s;animation-delay:-{rng.uniform(0, dur):.1f}s">'
            f'<g class="sw" style="animation-duration:{rng.uniform(2, 3.5):.1f}s">{shape}</g></g>'
        )
    return "".join(out)


HOLIDAY_CSS = """
.swing{animation:swing 3.2s ease-in-out infinite alternate}
@keyframes swing{from{transform:rotate(5deg)}to{transform:rotate(-5deg)}}
.wave{animation:wave .9s ease-in-out infinite alternate}
@keyframes wave{from{transform:translateY(0)}to{transform:translateY(4px)}}
.pu{animation:pu linear infinite}
@keyframes pu{from{transform:translate(0,%(H)spx);opacity:0}10%%{opacity:1}to{transform:translate(30px,-30px);opacity:.2}}
.blink{animation:blink 1.2s steps(1) infinite}
@keyframes blink{50%%{opacity:.25}}
"""


# ------------------------------------------------------------------ shared scene pieces
def ridge_lin(points, width, p, seed, jitter):
    """Like ridge() but with straight slopes, which gives pointier mountain peaks."""
    rng = random.Random(seed)
    tops, n = [], 0.0
    for i in range(width // p):
        x = i * p + p / 2
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            if x0 <= x <= x1:
                y = y0 + (y1 - y0) * (x - x0) / (x1 - x0)
                break
        else:
            y = points[-1][1]
        n = max(-jitter, min(jitter, n + rng.uniform(-jitter, jitter) * 0.5))
        tops.append(round((y + n) / p) * p)
    return tops


def lit_faces(tops, p, bottom):
    """Columns on a right-facing slope (lit by the sky glow on the right)."""
    rects = []
    for i in range(1, len(tops) - 1):
        if tops[i + 1] > tops[i - 1] or (tops[i + 1] == tops[i - 1] and tops[i] < tops[i - 1]):
            rects.append((i * p, tops[i] + p, p, bottom - tops[i] - p))
    return rects_to_d(rects)


def snow_caps(tops, p, line, rng):
    rects = []
    for i, t in enumerate(tops):
        if t < line:
            depth = round(((line - t) * 0.6 + (p if rng.random() < .2 else 0)) / p) * p
            rects.append((i * p, t, p, max(p, depth)))
    return rects_to_d(rects)


def disc_rows(cx, cy, r, p):
    rows = {}
    for gy in range(int(cy - r - p), int(cy + r + p), p):
        xs = [gx for gx in range(int(cx - r - p), int(cx + r + p), p)
              if math.hypot(gx + p / 2 - cx, gy + p / 2 - cy) <= r]
        if xs:
            rows[gy] = (xs[0], xs[-1] + p - xs[0])
    return rows


def celestial(th, P, cls="halo"):
    b = th["body"]
    x, y, r = b["x"], b["y"], b["r"]
    h1, h2 = b["halo"]
    out = [f'<g class="{cls}">',
           f'<path fill="{h1}" fill-opacity=".08" d="{disc_cells(x, y, r + 22, r + 44, P, r + 50)}"/>',
           f'<path fill="{h1}" fill-opacity=".14" d="{disc_cells(x, y, r + 10, r + 22, P, r + 28)}"/>',
           f'<path fill="{h2}" fill-opacity=".26" d="{disc_cells(x, y, r, r + 10, P, r + 16)}"/>',
           "</g>"]
    if b["kind"] == "sunset":
        # retro striped setting sun: colour bands top to bottom, gaps widen toward the horizon
        cols = b["cols"]
        groups = {c: [] for c in cols}
        for gy, (gx, w) in disc_rows(x, y, r, P).items():
            j = (gy - y) // P
            if j >= 1 and (j % 3 == 1 or (j >= 6 and j % 2 == 0)):
                continue
            rel = (gy - (y - r)) / (2 * r)
            groups[cols[min(len(cols) - 1, int(rel * len(cols) * 1.25))]].append((gx, gy, w, P))
        for c, rects in groups.items():
            if rects:
                out.append(f'<path fill="{c}" d="{rects_to_d(rects)}"/>')
    else:
        c0, c1, c2 = b["cols"]
        out.append(f'<path fill="{c0}" d="{disc_cells(x, y, r * .8, r, P, r + 5)}"/>')
        out.append(f'<path fill="{c1}" d="{disc_cells(x, y, r * .5, r * .8, P, r + 5)}"/>')
        out.append(f'<path fill="{c2}" d="{disc_cells(x, y, -1, r * .5, P, r + 5)}"/>')
        if b.get("crater"):
            cr = [(x - 18, y - 14, 10, 10), (x + 8, y + 6, 15, 10), (x - 8, y + 18, 10, 5), (x + 16, y - 20, 5, 5)]
            out.append(f'<path fill="{b["crater"]}" opacity=".5" d="{rects_to_d(cr)}"/>')
    return "".join(out)


def aurora(rng, P):
    """Soft aurora curtains: contiguous pixel columns with a vertical fade, not separate bars."""
    out = []
    layers = [("#34d399", 620, 1200, 20, 0.0, .75), ("#5eead4", 700, 1200, 34, 1.7, .5), ("#a78bfa", 760, 1200, 12, 3.1, .4)]
    for k, (col, x0, x1, base, ph, op) in enumerate(layers):
        rects = []
        for x in range(x0, x1, P):
            t = (x - x0) / (x1 - x0)
            env = math.sin(math.pi * t) ** 0.8
            y = base + 16 * math.sin(x * 0.011 + ph) + 7 * math.sin(x * 0.037 + ph * 2)
            h = (45 + 28 * math.sin(x * 0.019 + ph * 1.3)) * (0.55 + 0.45 * env)
            rects.append(f'<rect x="{x}" y="{round(y / P) * P}" width="{P}" height="{round(h / P) * P}" '
                         f'opacity="{env * op:.2f}"/>')
        out.append(f'<g class="aur" style="animation-delay:-{k * 2.6:.1f}s" fill="url(#ag{k})">{"".join(rects)}</g>')
    defs = "".join(
        f'<linearGradient id="ag{k}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{col}" stop-opacity="0"/><stop offset=".3" stop-color="{col}" stop-opacity=".9"/>'
        f'<stop offset=".55" stop-color="{col}" stop-opacity=".5"/><stop offset="1" stop-color="{col}" stop-opacity="0"/>'
        "</linearGradient>"
        for k, (col, *_r) in enumerate(layers)
    )
    return defs, "".join(out)


PARTICLE_CSS = """
.pf{animation:pf linear infinite}
@keyframes pf{from{transform:translate(0,-24px)}to{transform:translate(-70px,%(H)spx)}}
.pw{animation:pw linear infinite}
@keyframes pw{from{transform:translate(0,-24px)}to{transform:translate(-190px,%(H)spx)}}
.sw{animation:sw ease-in-out infinite alternate}
@keyframes sw{from{transform:translateX(-9px)}to{transform:translateX(9px)}}
.fl{transform-box:fill-box;transform-origin:center;animation:fl steps(2) infinite}
@keyframes fl{from{transform:scaleX(1)}to{transform:scaleX(-1)}}
.ffw{animation:ffw ease-in-out infinite}
@keyframes ffw{0%%,100%%{transform:translate(0,0)}33%%{transform:translate(12px,-10px)}66%%{transform:translate(-8px,-18px)}}
.ffp{animation:ffp ease-in-out infinite}
@keyframes ffp{0%%,100%%{opacity:.3}50%%{opacity:1}}
"""


def particles(th, rng, W, H, count, P):
    kind = th["particles"]
    out = []
    if kind == "fireflies":
        for _ in range(count):
            x, y = rng.randrange(30, W - 30, P), rng.randrange(int(H * .55), H - 20, P)
            out.append(
                f'<g class="ffw" style="animation-duration:{rng.uniform(5, 9):.1f}s;animation-delay:-{rng.uniform(0, 9):.1f}s">'
                f'<g class="ffp" style="animation-duration:{rng.uniform(2.2, 4):.1f}s;animation-delay:-{rng.uniform(0, 4):.1f}s">'
                f'<rect x="{x - 2 * P}" y="{y - 2 * P}" width="{5 * P}" height="{5 * P}" fill="#bef264" opacity=".12"/>'
                f'<rect x="{x - P}" y="{y - P}" width="{3 * P}" height="{3 * P}" fill="#d9f99d" opacity=".35"/>'
                f'<rect x="{x}" y="{y}" width="{P}" height="{P}" fill="#fef08a"/></g></g>'
            )
        return "".join(out)
    for _ in range(count):
        x = rng.randrange(0, W + 160, 1)
        dur = rng.uniform(8, 16) * H / 360 + 3
        delay = rng.uniform(0, dur)
        sway = rng.uniform(1.8, 3.6)
        if kind == "snow":
            sz = rng.choice([2, 3, 3, 4])
            col = th["snow"]
            shape = f'<rect x="{x}" y="0" width="{sz}" height="{sz}" fill="{col}" opacity="{rng.uniform(.55, .95):.2f}"/>'
            fall = "pf"
            dur *= 1.25 if sz < 3 else 1
        elif kind == "petals":
            c = rng.choice(th["foliage"][1:])
            shape = (f'<path class="fl" style="animation-duration:{rng.uniform(.8, 1.6):.1f}s" fill="{c}" '
                     f'd="{rects_to_d([(x, 0, 4, 4), (x + 4, 4, 4, 4), (x, 4, 4, 4)])}"/>')
            fall = "pw"
        else:  # leaves
            c = rng.choice(th["foliage"])
            shape = (f'<path class="fl" style="animation-duration:{rng.uniform(1, 2):.1f}s" fill="{c}" '
                     f'd="{rects_to_d(bitmap_rects([".##", "###", "#.."], x, 0, 4))}"/>')
            fall = "pw"
        out.append(
            f'<g class="{fall}" style="animation-duration:{dur:.1f}s;animation-delay:-{delay:.1f}s">'
            f'<g class="sw" style="animation-duration:{sway:.1f}s;animation-delay:-{rng.uniform(0, sway):.1f}s">{shape}</g></g>'
        )
    return "".join(out)


BIRD_UP = ["#...#", ".#.#.", "..#.."]
BIRD_DN = [".....", ".###.", "#...#"]


def birds(th, P):
    kind = th["birds"]
    if not kind:
        return ""
    col = th["shadow"]
    if kind == "geese":
        flock, y, dur = [(0, 0), (16, -8), (32, -16), (16, 8), (32, 16), (48, 24)], 205, 46
    else:
        flock, y, dur = [(0, 0), (30, -14), (58, 6)], 196, 26
    out = [f'<g class="fly" style="animation-duration:{dur}s;animation-delay:-{dur * .35:.0f}s">']
    for i, (dx, dy) in enumerate(flock):
        bx, by = 1240 + dx, y + dy
        delay = f"animation-delay:-{i * .17:.2f}s"
        out.append(f'<path class="fa" style="{delay}" fill="{col}" d="{rects_to_d(bitmap_rects(BIRD_UP, bx, by, 3))}"/>')
        out.append(f'<path class="fb" style="{delay}" fill="{col}" d="{rects_to_d(bitmap_rects(BIRD_DN, bx, by, 3))}"/>')
    out.append("</g>")
    return "".join(out)


def tree(th, rng, P, bx, base, top):
    """Big pixel tree on the shore: blossom / leafy / maple canopy, or bare snowy branches."""
    dark, light = th["trunk"]
    trunk, bark_lit = set(), set()
    for y in range(top, base, P):
        t = (y - top) / (base - top)
        w = 2 + round(t * 1.6) + (2 if y >= base - 2 * P else 0)
        lean = round(math.sin((y - top) * 0.025) * 1.2) * P
        x0 = bx - (w * P) // 2 + lean
        for c in range(w):
            trunk.add((x0 + c * P, y))
        bark_lit.add((x0, y))

    branches = set()

    def grow(x, y, ang, length, depth):
        for _ in range(max(1, int(length / P))):
            x += math.cos(ang) * P
            y -= math.sin(ang) * P
            cell = (round(x / P) * P, round(y / P) * P)
            branches.add(cell)
            if depth >= 3:
                branches.add((cell[0], cell[1] + P))
        if depth > 0:
            grow(x, y, ang + rng.uniform(.28, .62), length * rng.uniform(.6, .75), depth - 1)
            grow(x, y, ang - rng.uniform(.28, .62), length * rng.uniform(.6, .75), depth - 1)

    k = 1.0 if th["foliage"] is None else 0.62
    grow(bx, top + 10, math.pi / 2 + .62, 62 * k, 3)
    grow(bx, top + 10, math.pi / 2 - .58, 66 * k, 3)
    grow(bx, top, math.pi / 2 + .05, 50 * k, 3)
    grow(bx, top + 45, math.pi / 2 - 1.0, 34 * k, 2)
    if th["foliage"] is None:
        grow(bx, top + 30, math.pi / 2 + 1.0, 40, 2)
        grow(bx, top + 60, math.pi / 2 - .9, 30, 2)
    branches -= trunk
    out = [
        f'<path fill="{dark}" d="{rects_to_d([(x, y, P, P) for x, y in sorted(trunk - bark_lit)])}"/>',
        f'<path fill="{light}" d="{rects_to_d([(x, y, P, P) for x, y in sorted(bark_lit)])}"/>',
        f'<path fill="{dark}" d="{rects_to_d([(x, y, P, P) for x, y in sorted(branches)])}"/>',
    ]
    if th["foliage"] is None:
        snow = {(x, y - P) for x, y in branches | trunk if (x, y - P) not in branches | trunk and rng.random() < .42}
        out.append(f'<path fill="{th["snow"]}" d="{rects_to_d([(x, y, P, P) for x, y in sorted(snow)])}"/>')
        if th.get("xmas"):
            cells = sorted(branches)
            for i, (x, y) in enumerate(cells[::4]):
                col = ["#ef4444", "#facc15", "#22c55e", "#60a5fa", "#f472b6"][i % 5]
                out.append(f'<rect class="blink" style="animation-delay:-{(i % 3) * .4:.1f}s" x="{x}" y="{y}" '
                           f'width="{P}" height="{P}" fill="{col}"/>')
            tx, ty = min((c for c in branches | trunk if abs(c[0] - bx) <= 15), key=lambda c: c[1])
            out.append(f'<path class="halo" fill="#fde047" d="{rects_to_d(bitmap_rects(["..#..", "#####", ".###.", ".#.#."], tx - 2 * P, ty - 5 * P, P))}"/>')
        return "".join(out)

    blobs = [(bx - 58, top + 8, 40), (bx - 12, top - 32, 50), (bx + 40, top - 6, 46), (bx - 36, top + 38, 36),
             (bx + 24, top + 40, 38), (bx + 78, top + 26, 30), (bx - 84, top + 34, 24), (bx + 70, top - 40, 28)]
    lx, ly = -0.6, -0.8
    shades = {k: [] for k in range(4)}
    for gy in range(top - 100, top + 100, P):
        for gx in range(bx - 130, min(1200, bx + 130), P):
            cx, cy = gx + P / 2, gy + P / 2
            best, bb = -1e9, None
            for (ox, oy, r) in blobs:
                m = r - math.hypot(cx - ox, cy - oy)
                if m > best:
                    best, bb = m, (ox, oy, r)
            if best < 0:
                continue
            if best < P * 1.2 and rng.random() < .4:
                continue
            if rng.random() < .03:
                continue
            ox, oy, r = bb
            score = ((cx - ox) * lx + (cy - oy) * ly) / r + rng.uniform(-.3, .3) - (cy - (top - 40)) / 260
            lvl = 2 if score > .38 else 1 if score > -.15 else 0
            if lvl == 2 and rng.random() < .09:
                lvl = 3
            shades[lvl].append((gx, gy, P, P))
    for k in range(4):
        out.append(f'<path fill="{th["foliage"][k]}" d="{rects_to_d(shades[k])}"/>')
    return "".join(out)


def shore(th, rng, P, W, H, cx, ytop):
    hi, mid, body = th["ground"]
    cols, rects_b, rects_m, rects_h, dots = [], [], [], [], []
    for x in range(900, W, P):
        y = round((ytop + ((x + P / 2 - cx) / 220) ** 2 * 58) / P) * P
        if y >= H:
            continue
        cols.append((x, y))
        rects_h.append((x, y, P, P))
        rects_m.append((x, y + P, P, P * 2))
        rects_b.append((x, y + 3 * P, P, H - y - 3 * P))
        if rng.random() < .3:
            dots.append((x, y - P, rng.choice(th["grass_dots"]) if rng.random() < .45 else hi))
    out = [f'<path fill="{body}" d="{rects_to_d(rects_b)}"/>',
           f'<path fill="{mid}" d="{rects_to_d(rects_m)}"/>',
           f'<path fill="{hi}" d="{rects_to_d(rects_h)}"/>']
    for x, y, c in dots:
        out.append(f'<rect x="{x}" y="{y}" width="{P}" height="{P}" fill="{c}"/>')
    return "".join(out)


def pines(tops, p, horizon, th, seed):
    rng = random.Random(seed)
    body, caps = [], []
    x = 15
    while x < 1185:
        base_y = tops[min(len(tops) - 1, x // p)]
        if base_y < horizon - 5 and rng.random() < 0.5:
            h = rng.choice([3, 4, 5])
            for tier in range(h):
                ty = base_y - (h - tier) * p
                body.append((x - tier * p, ty, (1 + tier * 2) * p, p))
                if th["snowcap"] and tier % 2 == 0:
                    caps.append((x - tier * p, ty, p * (1 if tier else 1), p))
            x += rng.choice([25, 35, 45])
        else:
            x += 20
    out = f'<path fill="{th["near"]}" d="{rects_to_d(body)}"/>'
    if caps:
        out += f'<path fill="{th["snow"]}" opacity=".85" d="{rects_to_d(caps)}"/>'
    return out


def sky_layers(th, W, horizon, prefix):
    bands = th["sky"]
    defs, body = [], []
    for k in range(1, len(bands)):
        col = bands[k][1]
        defs.append(
            f'<pattern id="{prefix}{k}" width="10" height="10" patternUnits="userSpaceOnUse">'
            f'<rect width="5" height="5" fill="{col}"/><rect x="5" y="5" width="5" height="5" fill="{col}"/></pattern>'
        )
    for k, (y, col) in enumerate(bands):
        y1 = bands[k + 1][0] if k + 1 < len(bands) else horizon
        body.append(f'<rect y="{y}" width="{W}" height="{y1 - y}" fill="{col}"/>')
    for k in range(1, len(bands)):
        body.append(f'<rect y="{bands[k][0] - 10}" width="{W}" height="10" fill="url(#{prefix}{k})"/>')
    return "".join(defs), "".join(body)


def starfield(th, rng, W, n, ymax, keep_out, P, cross=True):
    out, placed = [], 0
    while placed < n:
        x, y = rng.randrange(0, W, P), rng.randrange(5, ymax, P)
        if any(a <= x <= c and b <= y <= d for a, b, c, d in keep_out):
            continue
        if rng.random() < y / (ymax * 1.6):
            continue
        placed += 1
        roll = rng.random()
        col = rng.choice(th["star_cols"])
        if cross and roll < .07:
            d = rects_to_d([(x - P, y, 3 * P, P), (x, y - P, P, 3 * P)])
        elif roll < .55:
            d = rects_to_d([(x, y, P, P)])
        else:
            d = rects_to_d([(x + 1, y + 1, 3, 3)])
        out.append(
            f'<path class="st" style="animation-delay:-{rng.uniform(0, 4):.2f}s;animation-duration:{rng.uniform(2.4, 5):.2f}s" '
            f'fill="{col}" d="{d}"/>'
        )
    return "".join(out)


FAR_PTS = [(0, 216), (80, 196), (160, 210), (250, 184), (340, 204), (430, 178), (520, 198), (600, 186),
           (690, 160), (790, 192), (850, 212), (905, 226), (965, 210), (1030, 192), (1100, 158), (1170, 184), (1200, 176)]
MID_PTS = [(0, 238), (120, 224), (240, 236), (360, 220), (480, 234), (610, 218), (730, 232),
           (840, 222), (920, 240), (990, 242), (1080, 226), (1150, 218), (1200, 228)]


def shaded_range(tops, pts, P, bottom, cols, light_x, snow=None):
    """Mountain range with crisp diagonal shading: from each peak a slanted ridge line runs down,
    the face turned toward the light source is lit, the other in shadow. No vertical stripes."""
    shadow, lit, rim = cols
    n = len(tops)
    peaks = [i for i in range(1, len(pts) - 1) if pts[i][1] < pts[i - 1][1] and pts[i][1] < pts[i + 1][1]]
    valleys = [0] + [i for i in range(1, len(pts) - 1) if pts[i][1] > pts[i - 1][1] and pts[i][1] > pts[i + 1][1]] + [len(pts) - 1]
    dark = set()
    for pk in peaks:
        px = pts[pk][0]
        pc = min(n - 1, px // P)
        py = min(tops[max(0, pc - 2):pc + 3])
        lv = max(v for v in valleys if v < pk)
        rv = min(v for v in valleys if v > pk)
        left, right = pts[lv][0] // P, min(n, pts[rv][0] // P + 1)
        light_right = light_x >= px
        for c in range(left, right):
            x = c * P
            for y in range(tops[c], bottom, P):
                edge = px - (y - py) * 0.6 if light_right else px + (y - py) * 0.6
                if (light_right and x < edge - P) or (not light_right and x > edge):
                    dark.add((x, y))
    rows = {}
    for x, y in dark:
        rows.setdefault(y, []).append(x)
    rects = []
    for y, xs in rows.items():
        xs.sort()
        s = prev = xs[0]
        for x in xs[1:] + [None]:
            if x is not None and x == prev + P:
                prev = x
                continue
            rects.append((s, y, prev - s + P, P))
            if x is not None:
                s = prev = x
    rim_rects = [(c * P, tops[c], P, P) for c in range(n) if (c * P, tops[c]) not in dark]
    out = (f'<path fill="{lit}" d="{ridge_d(tops, P, bottom)}"/>'
           f'<path fill="{shadow}" d="{rects_to_d(rects)}"/>'
           f'<path fill="{rim}" d="{rects_to_d(rim_rects)}"/>')
    if snow:
        col, line, rng = snow
        lit_snow, dark_snow = [], []
        for c, t in enumerate(tops):
            if t < line:
                depth = round(((line - t) * 0.6 + (P if rng.random() < .2 else 0)) / P) * P
                for y in range(t, t + max(P, depth), P):
                    (dark_snow if (c * P, y) in dark else lit_snow).append((c * P, y, P, P))
        out += f'<path fill="{col}" d="{rects_to_d(lit_snow)}"/><path fill="#a9bddb" d="{rects_to_d(dark_snow)}"/>'
    return out


def mist(y0, y1, col, W, pid):
    """Dithered haze band that fades upward, giving depth between mountain layers."""
    steps = 5
    h = (y1 - y0) // steps
    return "".join(f'<rect y="{y0 + k * h}" width="{W}" height="{h}" fill="{col}" opacity="{.05 + k * .06:.2f}"/>'
                   for k in range(steps))


def sun_rays(th):
    """Spring: soft dawn beams fanning out from the rising sun."""
    b = th["body"]
    cx, cy = b["x"], b["y"]
    defs = (f'<radialGradient id="rayg" cx="{cx}" cy="{cy}" r="620" gradientUnits="userSpaceOnUse">'
            '<stop offset="0" stop-color="#fff4d6" stop-opacity=".36"/><stop offset=".45" stop-color="#ffd9b0" stop-opacity=".1"/>'
            '<stop offset="1" stop-color="#ffd9b0" stop-opacity="0"/></radialGradient>')
    beams = []
    for i, (a, w) in enumerate([(166, 6), (150, 9), (133, 5), (118, 8), (101, 6), (84, 9), (66, 5), (50, 8), (32, 6), (16, 7)]):
        L = 760
        p1 = (cx + L * math.cos(math.radians(a - w / 2)), cy - L * math.sin(math.radians(a - w / 2)))
        p2 = (cx + L * math.cos(math.radians(a + w / 2)), cy - L * math.sin(math.radians(a + w / 2)))
        beams.append(f'<path class="ray" style="animation-delay:-{i * 1.3:.1f}s" '
                     f'd="M{cx} {cy}L{p1[0]:.0f} {p1[1]:.0f}L{p2[0]:.0f} {p2[1]:.0f}Z"/>')
    body = (f'<g class="rays" style="transform-origin:{cx}px {cy}px" fill="url(#rayg)">{"".join(beams)}</g>')
    return defs, body


def strata(th, P):
    """Summer: long thin cloud bands, lit gold and pink from the setting sun below."""
    bands = [(96, 820, 300, 1), (122, 640, 430, 2), (150, 700, 520, 2), (182, 560, 660, 1)]
    out = []
    rng = random.Random(77)
    for i, (y, x0, length, rows) in enumerate(bands):
        g = []
        for r in range(rows + 1):
            a = x0 + rng.choice([0, 15, 30, 45]) + (rows - r) * 20
            ln = length - rng.choice([0, 30, 60]) - (rows - r) * 50
            col = ["#6d2c6e", "#b4476b", "#f08a5d", "#ffc27a"][min(3, r + (1 if rows == 1 else 0) + (1 if i >= 2 else 0))]
            g.append(f'<rect x="{round(a / P) * P}" y="{y + r * P}" width="{round(ln / P) * P}" height="{P}" fill="{col}"/>')
            # ragged ends
            g.append(f'<rect x="{round((a - 20) / P) * P}" y="{y + r * P}" width="15" height="{P}" fill="{col}" opacity=".6"/>')
        out.append(f'<g class="strata" style="animation-duration:{18 + i * 5}s;animation-delay:-{i * 4}s" opacity=".9">{"".join(g)}</g>')
    return "", "".join(out)


def milky_way(th, P, keep):
    """Autumn: a dense band of stars and dithered nebula glow arching up behind the maple."""
    x0, y0, x1, y1 = 800, 262, 1030, -30
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    px_, py_ = -uy, ux
    rng = random.Random(1417)
    defs, glow = [], []
    ang = math.degrees(math.atan2(dy, dx))
    # soft nebula clouds (smooth gradients, like the aurora), stretched along the band
    clouds = [(.08, 70, 34, "#7c3aed", .7), (.25, 90, 40, "#db2777", .55), (.42, 80, 36, "#f59e0b", .45),
              (.58, 95, 42, "#8b5cf6", .6), (.76, 80, 34, "#0ea5e9", .5), (.92, 70, 30, "#c084fc", .55)]
    for k, (t, rx, ry, col, op) in enumerate(clouds):
        cx, cy = x0 + dx * t, y0 + dy * t
        defs.append(f'<radialGradient id="nb{k}"><stop offset="0" stop-color="{col}" stop-opacity="{op}"/>'
                    f'<stop offset=".55" stop-color="{col}" stop-opacity="{op * .35:.2f}"/>'
                    f'<stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>')
        glow.append(f'<ellipse class="neb" style="animation-delay:-{k * 1.7:.1f}s" cx="{cx:.0f}" cy="{cy:.0f}" rx="{rx}" ry="{ry}" '
                    f'fill="url(#nb{k})" transform="rotate({ang:.1f} {cx:.0f} {cy:.0f})"/>')
    defs.append('<radialGradient id="nbcore"><stop offset="0" stop-color="#fff7ed" stop-opacity=".35"/>'
                '<stop offset="1" stop-color="#fff7ed" stop-opacity="0"/></radialGradient>')
    mx_, my_ = x0 + dx * .5, y0 + dy * .5
    glow.append(f'<ellipse cx="{mx_:.0f}" cy="{my_:.0f}" rx="{L * .55:.0f}" ry="18" fill="url(#nbcore)" '
                f'transform="rotate({ang:.1f} {mx_:.0f} {my_:.0f})"/>')
    # thin dark dust lane
    defs.append(f'<radialGradient id="nbdust"><stop offset="0" stop-color="{th["sky"][1][1]}" stop-opacity=".7"/>'
                f'<stop offset="1" stop-color="{th["sky"][1][1]}" stop-opacity="0"/></radialGradient>')
    glow.append(f'<ellipse cx="{mx_ + px_ * 8:.0f}" cy="{my_ + py_ * 8:.0f}" rx="{L * .42:.0f}" ry="7" fill="url(#nbdust)" '
                f'transform="rotate({ang:.1f} {mx_ + px_ * 8:.0f} {my_ + py_ * 8:.0f})"/>')
    stars = []
    while len(stars) < 420:
        t = rng.random()
        off = rng.gauss(0, 32)
        x = x0 + dx * t + px_ * off
        y = y0 + dy * t + py_ * off
        if not (0 <= x < 1200 and 0 <= y < 250) or any(a <= x <= c and b <= y <= d for a, b, c, d in keep):
            continue
        stars.append((x, y))
    st = []
    for i, (x, y) in enumerate(stars):
        sz = 2 if rng.random() < .7 else 3
        col = rng.choice(["#fff7ed", "#fff7ed", "#fde68a", "#ddd6fe", "#fbcfe8"])
        cls = ' class="st"' if i % 4 == 0 else ""
        sty = f' style="animation-delay:-{rng.uniform(0, 4):.1f}s"' if cls else ""
        st.append(f'<rect{cls}{sty} x="{x:.0f}" y="{y:.0f}" width="{sz}" height="{sz}" fill="{col}" opacity="{rng.uniform(.45, 1):.2f}"/>')
    return "".join(defs), "".join(glow) + "".join(st)


SKY_FX_CSS = """
.rays{animation:rays 16s ease-in-out infinite alternate}
@keyframes rays{from{transform:rotate(-3deg)}to{transform:rotate(3deg)}}
.ray{animation:ray 6s ease-in-out infinite}
@keyframes ray{0%,100%{opacity:.55}50%{opacity:1}}
.strata{animation:strata ease-in-out infinite alternate}
@keyframes strata{from{transform:translateX(-24px)}to{transform:translateX(24px)}}
.neb{animation:neb 7s ease-in-out infinite}
@keyframes neb{0%,100%{opacity:.75}50%{opacity:1}}
.gl{animation:gl steps(1) infinite}
@keyframes gl{0%,100%{transform:translateX(0)}50%{transform:translateX(5px)}}
"""


def lake(th, rng, P, W, H, HZ, mirrored):
    """Calm water: dithered depth bands, a soft mirror that fades with depth, and a crisp
    pixel glitter path under the sun or moon."""
    l0, l1, l2 = th["lake"]
    bands = [(HZ, l0), (HZ + 30, l1), (HZ + 65, l2)]
    defs, body = sky_layers(dict(sky=bands), W, H, "w")
    out = [body]
    out.append(f'<g clip-path="url(#lake)" opacity=".3"><g class="wv"><g transform="matrix(1 0 0 -1 0 {2 * HZ})">{mirrored}</g></g></g>')
    out.append(f'<rect y="{HZ}" width="{W}" height="{H - HZ}" fill="url(#lakefade)"/>')
    out.append(f'<rect y="{HZ}" width="{W}" height="{P}" fill="{th["line"]}" opacity=".3"/>')
    b = th["body"]
    mx, r = b["x"], b["r"]
    g0, g1 = th["glint"]
    n = 9
    for i in range(n):
        y = HZ + P + i * 2 * P
        w = max(2 * P, round((r * 1.7 * (1 - i / n) ** .75 + rng.choice([-P, 0, P])) / P) * P)
        x = round((mx - w / 2) / P) * P + rng.choice([-P, 0, 0, P])
        op = .95 - i * .06
        out.append(f'<rect class="gl" style="animation-duration:{rng.uniform(.9, 1.6):.2f}s;animation-delay:-{rng.uniform(0, 1.5):.2f}s" '
                   f'x="{x}" y="{y}" width="{w}" height="{P}" fill="{g0 if i < 3 else g1}" opacity="{op:.2f}"/>')
        if i % 2 == 0 and i < 7:  # sparkles beside the path
            sx = x + rng.choice([-3, -2, 2, 3]) * P + (w if rng.random() < .5 else 0)
            out.append(f'<rect class="blink" style="animation-delay:-{rng.uniform(0, 1.2):.1f}s" x="{sx}" y="{y + P}" '
                       f'width="{P}" height="{P}" fill="{g0}" opacity=".8"/>')
    for _ in range(18):
        x, y = rng.randrange(0, W, P), rng.randrange(HZ + 2 * P, H - P, 2 * P)
        if abs(x - mx) < 100:
            continue
        out.append(f'<rect class="gl" style="animation-duration:{rng.uniform(1.4, 2.6):.2f}s;animation-delay:-{rng.uniform(0, 2):.1f}s" '
                   f'x="{x}" y="{y}" width="{rng.choice([10, 15, 20, 30])}" height="{P}" fill="{th["line"]}" opacity=".22"/>')
    defs += (f'<linearGradient id="lakefade" x1="0" y1="{HZ}" x2="0" y2="{H}" gradientUnits="userSpaceOnUse">'
             f'<stop offset="0" stop-color="{l2}" stop-opacity="0"/><stop offset="1" stop-color="{l2}" stop-opacity=".85"/></linearGradient>')
    return defs, "".join(out)


# ------------------------------------------------------------------ banner
def banner(season: str, holiday=None) -> str:
    th = theme_for(season, holiday)
    decor = holiday["decor"] if holiday else []
    W, H, P = 1200, 360, 5
    HZ = 260
    rng = random.Random(f"banner-{season}")
    label = f"Pixel-art {th['word']} over mountains and a lake. Hi there, I'm Le Tuan Khanh (khanhx419)."
    if holiday:
        label += f" {holiday['line'].capitalize()}!"
    s = [svg_open(W, H, label, ' shape-rendering="crispEdges"')]

    css = """
.st{animation:tw 3.2s ease-in-out infinite}
@keyframes tw{0%,100%{opacity:.15}50%{opacity:1}}
.aur{animation:aur 9s ease-in-out infinite alternate}
@keyframes aur{0%{opacity:.55;transform:translateX(0)}100%{opacity:1;transform:translateX(-26px)}}
.halo{animation:glow 5s ease-in-out infinite}
@keyframes glow{0%,100%{opacity:.6}50%{opacity:1}}
.drift{animation:drift linear infinite}
@keyframes drift{from{transform:translateX(0)}to{transform:translateX(-1540px)}}
.fly{animation:fly linear infinite}
@keyframes fly{from{transform:translateX(0)}to{transform:translateX(-1360px)}}
.fa{animation:fa .6s steps(1) infinite}.fb{animation:fb .6s steps(1) infinite}
@keyframes fa{0%{opacity:1}50%{opacity:0}}@keyframes fb{0%{opacity:0}50%{opacity:1}}
.shoot{animation:sh 9s linear infinite}
@keyframes sh{0%{transform:translate(0,0);opacity:0}3%{opacity:1}12%{transform:translate(-240px,120px);opacity:0}100%{transform:translate(-240px,120px);opacity:0}}
.ltr{animation:drop .7s cubic-bezier(.3,1.7,.5,1) both}
@keyframes drop{from{transform:translateY(-28px);opacity:0}to{transform:none;opacity:1}}
.shine{animation:sweep 7s ease-in-out 2.5s infinite both}
@keyframes sweep{0%{transform:translateX(-160px)}55%,100%{transform:translateX(760px)}}
.wv{animation:wv 2.4s steps(2) infinite}
@keyframes wv{from{transform:translateX(0)}to{transform:translateX(10px)}}
.ref{animation:shim 2.6s ease-in-out infinite}
@keyframes shim{0%,100%{opacity:.85;transform:translateX(0)}50%{opacity:.3;transform:translateX(5px)}}
""" + PARTICLE_CSS % {"H": H + 30} + HOLIDAY_CSS % {"H": H + 20} + SKY_FX_CSS + SPECTACLE_CSS
    if "fireworks" in decor:
        css += fireworks_css()
    s.append(f"<style>{css}{REDUCED_SCENE}</style>")

    defs = [f'<defs><clipPath id="frame"><rect width="{W}" height="{H}" rx="22"/></clipPath>',
            f'<clipPath id="lake"><rect y="{HZ}" width="{W}" height="{H - HZ}"/></clipPath>',
]
    sky_defs, sky_body = sky_layers(th, W, HZ, "d")
    defs.append(sky_defs)
    keep = [(55, 18, 640, 140), (55, 140, 810, 190), (1020, 12, 1200, 62),
            (th["body"]["x"] - 75, th["body"]["y"] - 75, th["body"]["x"] + 75, th["body"]["y"] + 75)]
    fx = th["fx"]
    fx_defs, fx_body = {"aurora": lambda: aurora(rng, P), "rays": lambda: sun_rays(th),
                        "strata": lambda: strata(th, P), "milkyway": lambda: milky_way(th, P, keep)}[fx]()
    defs.append(fx_defs)
    extra_defs, extra_sky = "", ""
    if season == "spring":
        extra_defs, extra_sky = rainbow(880, HZ, 214)
    elif season == "summer":
        extra_defs, extra_sky = meteors(random.Random(88), 12)
        b = th["body"]
        extra_defs += (f'<radialGradient id="sunglow" cx="{b["x"]}" cy="{b["y"]}" r="460" gradientUnits="userSpaceOnUse">'
                       '<stop offset="0" stop-color="#ffd27a" stop-opacity=".55"/><stop offset=".35" stop-color="#ff7a59" stop-opacity=".25"/>'
                       '<stop offset="1" stop-color="#c2417a" stop-opacity="0"/></radialGradient>')
        extra_sky = f'<rect class="halo" width="{W}" height="{HZ}" fill="url(#sunglow)"/>' + extra_sky
    defs.append(extra_defs)

    far = ridge_lin(FAR_PTS, W, P, 41, 4)
    mid = ridge(MID_PTS, W, P, 19, 5)
    near = ridge(
        [(0, 252), (150, 246), (300, 252), (450, 244), (600, 250), (750, 246), (890, 254),
         (1020, 248), (1120, 244), (1200, 252)],
        W, P, 73, 3,
    )
    lx = th["body"]["x"]
    far_svg = shaded_range(far, FAR_PTS, P, HZ, th["far"], lx,
                           snow=(th["snow"], 192, random.Random(7)) if th["snowcap"] else None)
    mid_svg = shaded_range(mid, MID_PTS, P, HZ, th["mid"], lx)
    mountains = far_svg + mist(HZ - 50, HZ, th["sky"][-1][1], W, "mist") + mid_svg
    mirrored = far_svg + mid_svg
    body = celestial(th, P)

    # typing tagline timeline
    NX, NY, NP = 72, 62, 10
    name = "KHANHX419"
    n0, n1, n2 = th["name"]
    defs.append(
        f'<linearGradient id="ng" x1="0" y1="{NY}" x2="0" y2="{NY + 7 * NP}" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{n0}"/><stop offset=".55" stop-color="{n1}"/>'
        f'<stop offset="1" stop-color="{n2}"/></linearGradient>'
    )
    defs.append(f'<clipPath id="nc"><path d="{text_d(name, NX, NY, NP)}"/></clipPath>')
    TP, TX, TY = 3, 72, 158
    tx0 = TX + 2 * ADV * TP
    phrases = [
        "BUILDING WEB & MOBILE APPS",
        "HACKING ON ANDROID NDK & EMULATORS",
        "EXPLORING DESIGN PATTERNS & CLEAN CODE",
        "LEARNING COMPUTER VISION & AI AGENTS",
    ]
    if holiday:
        phrases.insert(0, holiday["line"])
    tc, hold, te, gap = 0.065, 1.9, 0.028, 0.4
    events, t, per_phrase = [], 0.0, []
    for ph in phrases:
        n, step = len(ph), ADV * TP
        ev = [(t + k * tc, k * step) for k in range(1, n + 1)]
        e0 = t + n * tc + hold
        ev += [(e0 + k * te, (n - k) * step) for k in range(1, n + 1)]
        per_phrase.append(ev)
        events += ev
        t = e0 + n * te + gap
    T = t

    def smil(ev, base):
        return ";".join(["0"] + [f"{a / T:.4f}" for a, _ in ev]), ";".join([num(base)] + [num(base + v) for _, v in ev])

    for i, ev in enumerate(per_phrase):
        kt, vals = smil(ev, 0)
        defs.append(
            f'<clipPath id="t{i}"><rect x="{tx0}" y="{TY - 3}" height="{7 * TP + 6}" width="0">'
            f'<animate attributeName="width" dur="{T:.2f}s" repeatCount="indefinite" calcMode="discrete" '
            f'keyTimes="{kt}" values="{vals}"/></rect></clipPath>'
        )
    defs.append("</defs>")
    s += defs
    s.append('<g clip-path="url(#frame)">')

    # sky
    s.append(sky_body)
    if fx in ("aurora", "rays", "milkyway"):
        s.append(fx_body)
    lo, hi_ = th["stars"]
    s.append(starfield(th, rng, W, lo, hi_, keep, P))
    s.append(extra_sky)
    if th["shooting"]:
        for sx0, sy0, delay in [(1150, 28, 1.5), (780, 18, 5.8)]:
            trail = rects_to_d([(sx0 + k * P, sy0 - k * P, P, P) for k in range(1, 4)])
            s.append(
                f'<g class="shoot" style="animation-delay:{delay:.1f}s"><path fill="#e0f2fe" opacity=".6" d="{trail}"/>'
                f'<rect x="{sx0}" y="{sy0}" width="{P}" height="{P}" fill="#ffffff"/></g>'
            )
    s.append(body)
    if fx == "strata":
        s.append(fx_body)
    for rows, y, p, dur, delay in [(CLOUD_A, 150, 5, 110, 20), (CLOUD_B, 84, 4, 140, 75), (CLOUD_B, 182, 4, 95, 50)]:
        sh = th["clouds"]
        cl = "".join(
            f'<path fill="{sh[min(len(sh) - 1, round(r * (len(sh) - 1) / max(1, len(rows) - 1)))]}" '
            f'd="{rects_to_d(bitmap_rects([row], 1230, y + r * p, p))}"/>'
            for r, row in enumerate(rows)
        )
        s.append(f'<g class="drift" opacity=".85" style="animation-duration:{dur}s;animation-delay:-{delay}s">{cl}</g>')
    s.append(birds(th, P))
    if "fireworks" in decor:
        s.append(fireworks([(690, 72, 1.0), (795, 52, .85), (745, 128, .7), (1000, 92, .8)], random.Random(5)))

    # land
    s.append(mountains)
    s.append(f'<path fill="{th["near"]}" d="{ridge_d(near, P, HZ)}"/>')
    s.append(pines(near, P, HZ, th, 419))

    # lake
    lake_defs, lake_body = lake(th, rng, P, W, H, HZ, mirrored + body)
    s.append(f"<defs>{lake_defs}</defs>{lake_body}")

    # shore + tree
    s.append(shore(th, rng, P, W, H, 1125, 316))
    s.append(tree(dict(th, xmas="xmas" in decor), random.Random(f"tree-{season}"), P, 1112, 320, 196))
    if "flag" in decor:
        s.append(vn_flag(948, 352))
    if "xmas" in decor:
        for gx, gw, gh, c in [(1060, 20, 15, "#ef4444"), (1084, 15, 20, "#22c55e"), (1135, 20, 15, "#60a5fa")]:
            gy = 322 - gh + 5
            s.append(f'<rect x="{gx}" y="{gy}" width="{gw}" height="{gh}" fill="{c}"/>'
                     f'<rect x="{gx + gw // 2 - 2}" y="{gy}" width="5" height="{gh}" fill="#fde047"/>')

    # weather
    count = {"snow": 70, "petals": 34, "leaves": 26, "fireflies": 44}[th["particles"]]
    s.append(particles(th, rng, W, H, count, P))
    if th["particles"] == "petals":
        s.append(petal_gust(th, random.Random(21)))
    if season == "spring":
        s.append(pollen(random.Random(22)))
    if th.get("rising"):
        s.append(rising(th["rising"], random.Random(3), W, H, 22))
    if "lanterns" in decor:
        s.append(hanging("lanterns", [(655, 34), (735, 62), (995, 40)]))
    if "star_lanterns" in decor:
        s.append(hanging("star_lanterns", [(660, 30), (750, 58), (1000, 36)]))

    # greeting + pixel name
    greeting = "HI THERE, I'M LE TUAN KHANH"
    s.append(f'<path fill="{th["shadow"]}" d="{text_d(greeting, NX + 3, 35, 3)}"/>')
    s.append(f'<path fill="{th["greet"]}" d="{text_d(greeting, NX, 32, 3)}"/>')
    for i, ch in enumerate(name):
        x = NX + i * ADV * NP
        s.append(
            f'<g class="ltr" style="animation-delay:{.15 + i * .08:.2f}s">'
            f'<path fill="{th["shadow"]}" d="{text_d(ch, x + 6, NY + 6, NP)}"/>'
            f'<path fill="url(#ng)" d="{text_d(ch, x, NY, NP)}"/></g>'
        )
    s.append(
        '<g clip-path="url(#nc)"><g class="shine">'
        f'<rect x="40" y="{NY - 8}" width="46" height="{7 * NP + 16}" fill="#fff" opacity=".5" transform="skewX(-20)"/></g></g>'
    )

    # typing tagline
    s.append(f'<path fill="{th["prompt"]}" d="{text_d(">", TX, TY, TP)}"/>')
    for i, ph in enumerate(phrases):
        s.append(
            f'<g clip-path="url(#t{i})"><path fill="{th["shadow"]}" d="{text_d(ph, tx0 + 2, TY + 2, TP)}"/>'
            f'<path fill="{th["type_col"]}" d="{text_d(ph, tx0, TY, TP)}"/></g>'
        )
    kt, xs = smil(sorted(events), tx0)
    s.append(
        f'<rect x="{tx0}" y="{TY}" width="{4 * TP}" height="{7 * TP}" fill="{th["cursor"]}">'
        f'<animate attributeName="x" dur="{T:.2f}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{xs}"/>'
        '<animate attributeName="opacity" values="1;0" dur="1s" calcMode="discrete" repeatCount="indefinite"/></rect>'
    )

    # season / holiday chip
    cp = 2
    chip = holiday["chip"] if holiday else th["title"]
    icon = HOLIDAY_ICONS[holiday["icon"]] if holiday else ICONS[season]
    cw = 7 * cp + 10 + text_w(chip, cp) + 26
    cx0, cy0 = W - 26 - cw, 22
    s.append(
        f'<rect x="{num(cx0)}" y="{cy0}" width="{num(cw)}" height="28" rx="6" fill="{th["shadow"]}" fill-opacity=".6" '
        f'stroke="{th["accent"]}" stroke-opacity=".7" stroke-width="1.5"/>'
    )
    s.append(f'<path fill="{th["accent"]}" d="{rects_to_d(bitmap_rects(icon, cx0 + 13, cy0 + 7, cp))}"/>')
    if any("o" in r for r in icon):
        s.append(f'<path fill="#fde68a" d="{rects_to_d(bitmap_rects(icon, cx0 + 13, cy0 + 7, cp, on="o"))}"/>')
    s.append(f'<path fill="{CREAM}" d="{text_d(chip, cx0 + 13 + 7 * cp + 10, cy0 + 7, cp)}"/>')

    s.append("</g></svg>")
    return "".join(s)


# ------------------------------------------------------------------ seasonal touches for cards & headers
CUR = {"season": "winter", "out": None}

ICICLE_CSS = (".drip{animation:drip steps(1) infinite}"
              "@keyframes drip{0%,80%{transform:translateY(0);opacity:0}82%{opacity:1}96%{transform:translateY(16px);opacity:1}"
              "97%,100%{opacity:0}}")
SPARK_CSS = ".spk{animation:spk 1.8s steps(1) infinite}@keyframes spk{0%,100%{opacity:1}50%{opacity:0}}"


def snow_pile(x0, x1, y, rng, p=4, max_h=3):
    """Snow resting on a ledge: white cells with a blue shadow row, plus icicles and drips below."""
    top, shade, ice = [], [], []
    drips = []
    for x in range(x0, x1, p):
        h = max(1, min(max_h, round(1.6 + 1.1 * math.sin(x * .045) + .7 * math.sin(x * .13 + 1.7))))
        top.append((x, y - h * p, p, h * p))
        shade.append((x, y, p, p))
        if rng.random() < .1:
            ln = rng.choice([4, 6, 8, 10])
            ice.append((x + 1, y + p, 2, ln))
            if rng.random() < .6:
                drips.append((x + 1, y + p + ln, rng.uniform(3, 6), rng.uniform(0, 5)))
    out = (f'<path fill="#f1f6ff" d="{rects_to_d(top)}"/>'
           f'<path fill="#b9cde8" d="{rects_to_d(shade)}"/>'
           f'<path fill="#cfe8ff" opacity=".9" d="{rects_to_d(ice)}"/>')
    for x, yy, dur, dl in drips:
        out += (f'<rect class="drip" style="animation-duration:{dur:.1f}s;animation-delay:-{dl:.1f}s" '
                f'x="{x}" y="{yy:.0f}" width="2" height="3" fill="#e0f2fe"/>')
    return out


def blossom_cluster(x, y, rng):
    out = []
    for _ in range(rng.choice([2, 3])):
        fx, fy = x + rng.randrange(-8, 9, 3), y + rng.randrange(-4, 4, 3)
        col = rng.choice(["#f9a8d4", "#fbcfe8", "#f472b6"])
        out.append(multi(FLOWER, fx, fy, 3, {"#": col, "o": "#fde68a"}))
    out.append(f'<rect x="{x - 6}" y="{y + 5}" width="6" height="3" fill="#4ade80"/>')
    return "".join(out)


LEAF = [".##", "###", "#.."]


def card_season(W, H, rng):
    """(css, back, front) decorations for a project card in the current season."""
    season = CUR["season"]
    th = THEMES[season]
    css = PARTICLE_CSS % {"H": H + 30}
    back = particles(th, rng, W, H, {"winter": 16, "spring": 12, "summer": 9, "autumn": 10}[season], 4)
    front = []
    if season == "winter":
        css += ICICLE_CSS
        front.append(snow_pile(22, W - 22, 1, rng))
    elif season == "spring":
        for x in range(60, W - 60, 1):
            if rng.random() < .02:
                front.append(blossom_cluster(x, -4, rng))
    elif season == "summer":
        css += SPARK_CSS
        tufts = []
        for x in range(30, W - 30, 4):
            if rng.random() < .35:
                h = rng.choice([4, 8, 8, 12])
                tufts.append((x, H - 3 - h, 3, h))
        front.append(f'<path fill="#4ade80" opacity=".8" d="{rects_to_d(tufts)}"/>')
        for _ in range(6):
            x = rng.randrange(40, W - 40, 4)
            front.append(f'<rect class="spk" style="animation-delay:-{rng.uniform(0, 1.8):.1f}s" x="{x}" y="{H - 15}" '
                         f'width="4" height="4" fill="#fde047"/>')
    else:
        for x0, x1 in ((22, 170), (W - 170, W - 22)):
            for _ in range(12):
                x = rng.randrange(x0, x1)
                y = H - 4 - 9 - int(rng.random() ** 2 * 10)
                front.append(f'<path fill="{rng.choice(th["foliage"])}" d="{rects_to_d(bitmap_rects(LEAF, x, y, 3))}"/>')
    return css, "".join(back), "".join(front)


HEADER_GRAD = {
    "spring": ("#f9a8d4", "#c4b5fd", "#93c5fd"),
    "summer": ("#fde047", "#fb923c", "#f472b6"),
    "autumn": ("#fbbf24", "#f97316", "#dc2626"),
    "winter": ("#38bdf8", "#818cf8", "#c084fc"),
}


def header_season(text, tx, ty, P, rng):
    """Decorations that sit on the pixel letters of a section header."""
    season = CUR["season"]
    th = THEMES[season]
    tops, bottoms = [], []
    for i, ch in enumerate(text.upper()):
        g = GLYPHS[ch]
        for c in range(5):
            rows = [r for r in range(7) if g[r][c] == "#"]
            if rows:
                x = tx + (i * ADV + c) * P
                tops.append((x, ty + rows[0] * P))
                if rows[-1] == 6:
                    bottoms.append((x, ty + 7 * P))
    css, out = "", []
    if season == "winter":
        css = ICICLE_CSS
        caps = [(x, y - P, P, P) for x, y in tops]
        caps += [(x, y - 2 * P, P, P) for x, y in tops if rng.random() < .25]
        out.append(f'<path fill="#f1f6ff" d="{rects_to_d(caps)}"/>')
        ice = []
        for x, y in bottoms:
            if rng.random() < .35:
                ln = rng.choice([4, 6, 9])
                ice.append((x + 1, y, 3, ln))
                if rng.random() < .5:
                    out.append(f'<rect class="drip" style="animation-duration:{rng.uniform(3, 6):.1f}s;animation-delay:-{rng.uniform(0, 5):.1f}s" '
                               f'x="{x + 1}" y="{y + ln}" width="3" height="3" fill="#e0f2fe"/>')
        out.append(f'<path fill="#cfe8ff" d="{rects_to_d(ice)}"/>')
    elif season == "spring":
        for x, y in tops:
            if rng.random() < .22:
                out.append(multi(FLOWER, x - 2, y - 9, 3, {"#": rng.choice(["#f9a8d4", "#fbcfe8", "#f472b6"]), "o": "#fde68a"}))
    elif season == "autumn":
        for x, y in tops:
            if rng.random() < .2:
                out.append(f'<path fill="{rng.choice(th["foliage"])}" d="{rects_to_d(bitmap_rects(LEAF, x - 2, y - 9, 3))}"/>')
    else:
        css = SPARK_CSS
        for x, y in rng.sample(tops, min(8, len(tops))):
            out.append(f'<path class="spk" style="animation-delay:-{rng.uniform(0, 1.8):.1f}s" fill="#fef9c3" '
                       f'd="{rects_to_d([(x - 3, y - 6, 9, 3), (x, y - 9, 3, 9)])}"/>')
    return css, "".join(out)


# ------------------------------------------------------------------ extra sky spectacle for spring & summer
def rainbow(cx, cy, r0):
    cols = ["#ff6b6b", "#ffa94d", "#ffe066", "#69db7c", "#4dabf7", "#9775fa"]
    defs = (f'<linearGradient id="rbfade" x1="0" y1="{cy - r0 - 50}" x2="0" y2="{cy}" gradientUnits="userSpaceOnUse">'
            '<stop offset="0" stop-color="#fff"/><stop offset=".55" stop-color="#fff"/><stop offset="1" stop-color="#000"/>'
            f'</linearGradient><mask id="rbm"><rect width="1200" height="{cy}" fill="url(#rbfade)"/></mask>')
    arcs = []
    for i, c in enumerate(cols):
        r = r0 + (len(cols) - 1 - i) * 8
        arcs.append(f'<path d="M{cx - r} {cy}A{r} {r} 0 0 1 {cx + r} {cy}" fill="none" stroke="{c}" stroke-width="8"/>')
    glow = f'<path d="M{cx - r0 - 20} {cy}A{r0 + 20} {r0 + 20} 0 0 1 {cx + r0 + 20} {cy}" fill="none" stroke="#fff" stroke-width="60" opacity=".06"/>'
    return defs, f'<g mask="url(#rbm)"><g class="rb">{glow}{"".join(arcs)}</g></g>'


def petal_gust(th, rng, n=30):
    out = []
    for i in range(n):
        y = rng.randrange(30, 250)
        delay = (0 if i % 2 else 7) + rng.uniform(0, 1.6)
        c = rng.choice(th["foliage"][1:])
        out.append(
            f'<g class="gust" style="animation-delay:-{14 - delay:.2f}s"><g class="sw" style="animation-duration:{rng.uniform(.8, 1.4):.1f}s">'
            f'<path class="fl" style="animation-duration:{rng.uniform(.5, 1):.1f}s" fill="{c}" '
            f'd="{rects_to_d([(1230, y, 5, 5), (1235, y + 5, 5, 5), (1230, y + 5, 5, 5)])}"/></g></g>'
        )
    return "".join(out)


def pollen(rng, n=26):
    out = []
    for _ in range(n):
        x, y = rng.randrange(600, 1200, 5), rng.randrange(60, 300, 5)
        out.append(f'<rect class="spk" style="animation-duration:{rng.uniform(1.2, 2.6):.1f}s;animation-delay:-{rng.uniform(0, 2):.1f}s" '
                   f'x="{x}" y="{y}" width="3" height="3" fill="#fff7d6"/>')
    return "".join(out)


def meteors(rng, n=10):
    defs = ('<linearGradient id="metg" x1="0" y1="0" x2="1" y2="0">'
            '<stop offset="0" stop-color="#fff" stop-opacity="1"/><stop offset=".25" stop-color="#fde68a" stop-opacity=".7"/>'
            '<stop offset="1" stop-color="#f472b6" stop-opacity="0"/></linearGradient>'
            '<linearGradient id="metglow" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fde68a" stop-opacity=".45"/>'
            '<stop offset="1" stop-color="#fde68a" stop-opacity="0"/></linearGradient>')
    out = []
    for i in range(n):
        x, y = rng.randrange(560, 1240), rng.randrange(-10, 110)
        L = rng.randrange(110, 200)
        dur = rng.uniform(5, 10)
        out.append(
            f'<g transform="translate({x} {y}) rotate(-28)"><g class="met" style="animation-duration:{dur:.1f}s;'
            f'animation-delay:-{rng.uniform(0, dur):.1f}s"><rect x="0" y="-6" width="{L * .7:.0f}" height="12" fill="url(#metglow)"/>'
            f'<rect x="0" y="-2" width="{L}" height="4" fill="url(#metg)"/>'
            f'<rect x="-4" y="-4" width="8" height="8" fill="#fff"/></g></g>'
        )
    return defs, "".join(out)


SPECTACLE_CSS = """
.rb{animation:rb 6s ease-in-out infinite}
@keyframes rb{0%,100%{opacity:.32}50%{opacity:.55}}
.gust{animation:gust 14s linear infinite}
@keyframes gust{0%{transform:translate(0,0);opacity:0}3%{opacity:1}38%{transform:translate(-1480px,150px);opacity:1}39%,100%{transform:translate(-1480px,150px);opacity:0}}
.spk{animation:spk 1.8s steps(1) infinite}@keyframes spk{0%,100%{opacity:1}50%{opacity:0}}
.met{animation:met linear infinite}
@keyframes met{0%{transform:translateX(0);opacity:0}2%{opacity:1}10%{transform:translateX(-420px);opacity:0}100%{transform:translateX(-420px);opacity:0}}
"""


# ------------------------------------------------------------------ project cards
CARD_BASE_CSS = ".a{transform-box:fill-box}"


def card(slug, title, subtitle, lines, tags, accent, illo, badge=None, label=""):
    W, H = 600, 300
    rng = random.Random(slug)
    illo_css, illo_svg = illo(accent)
    s_css, s_back, s_front = card_season(W, H, random.Random(f"{slug}-{CUR['season']}"))
    TOP = 14  # headroom so snow / blossoms can rest on the card's top edge
    s = [svg_open(W, H + TOP, label)]
    s.append(
        f"<style>{CARD_BASE_CSS}{illo_css}{s_css}"
        ".pulse{animation:pl 1.6s ease-in-out infinite}@keyframes pl{0%,100%{opacity:1}50%{opacity:.25}}"
        f"{REDUCED_SCENE}</style>"
    )
    s.append(
        '<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#0d1630"/><stop offset="1" stop-color="#060a17"/></linearGradient>'
        f'<clipPath id="cc"><rect x="3" y="3" width="{W - 6}" height="{H - 6}" rx="16"/></clipPath></defs>'
    )
    s.append(f'<g transform="translate(0 {TOP})">')
    s.append(
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="url(#bg)" '
        f'stroke="{accent}" stroke-opacity=".45" stroke-width="2"/>'
    )
    # faint starry night dust in card background
    dust = []
    for _ in range(18):
        dx = rng.randrange(24, W - 24, 4)
        dy = rng.randrange(20, H - 20, 4)
        dust.append((dx, dy, 3, 3))
    s.append(f'<path fill="#bae6fd" opacity=".18" d="{rects_to_d(dust)}"/>')
    s.append(f'<g clip-path="url(#cc)" opacity=".75">{s_back}</g>')

    tl = bitmap_rects(["###", "#..", "#.."], 14, 14, 4)
    br = bitmap_rects(["..#", "..#", "###"], W - 26, H - 26, 4)
    s.append(f'<path fill="{accent}" opacity=".85" d="{rects_to_d(tl + br)}"/>')
    s.append(f'<path fill="{accent}" opacity=".5" d="{text_d(title, 35, 35, 4)}"/>')
    s.append(f'<path fill="{CREAM}" d="{text_d(title, 32, 32, 4)}"/>')
    if badge:
        btxt, bcol = badge
        bx = 32 + text_w(title, 4) + 16
        dot = btxt.startswith("●")
        btxt = btxt.lstrip("● ").upper()
        bw = len(btxt) * 7.8 + (36 if dot else 22)
        s.append(
            f'<rect x="{num(bx)}" y="34" width="{num(bw)}" height="24" rx="5" fill="{bcol}" fill-opacity=".14" '
            f'stroke="{bcol}" stroke-opacity=".6"/>'
        )
        tx = bx + 11
        if dot:
            s.append(f'<rect class="pulse" x="{num(bx + 11)}" y="42" width="8" height="8" fill="{bcol}"/>')
            tx += 14
        s.append(
            f'<text x="{num(tx)}" y="51" font-family="{MONO}" font-size="13" font-weight="700" '
            f'letter-spacing=".5" fill="{bcol}">{esc(btxt)}</text>'
        )
    s.append(f'<text x="32" y="92" font-family="{MONO}" font-size="15" fill="{accent}">// {esc(subtitle)}</text>')
    for i, line in enumerate(lines):
        s.append(
            f'<text x="32" y="{128 + i * 24}" font-family="{SANS}" font-size="17.5" fill="#cbd5e1">'
            f"{esc(line)}</text>"
        )
    x, y = 32, 214
    for tag in tags:
        w = len(tag) * 8.1 + 22
        if x + w > W - 32:
            x, y = 32, y + 34
        s.append(
            f'<rect x="{num(x)}" y="{y}" width="{num(w)}" height="26" rx="5" fill="{accent}" fill-opacity=".1" '
            f'stroke="{accent}" stroke-opacity=".45"/>'
            f'<text x="{num(x + w / 2)}" y="{y + 18}" text-anchor="middle" font-family="{MONO}" font-size="13.5" '
            f'fill="{accent}">{esc(tag)}</text>'
        )
        x += w + 8
    s.append(
        f'<text x="{W - 40}" y="{H - 30}" text-anchor="end" font-family="{MONO}" font-size="13" '
        f'fill="#64748b">view repo →</text>'
    )
    s.append(f'<g transform="translate(446 26)">{illo_svg}</g>')
    s.append(s_front)
    s.append("</g></svg>")
    write(f"card-{slug}.svg", "".join(s))


def illo_gba_native(a):
    """Pixel GBA handheld silhouette with animated retro screen and audio bars."""
    rng = random.Random(11)
    css = (
        ".scan{animation:sc 2.8s linear infinite}@keyframes sc{from{transform:translateY(0)}to{transform:translateY(42px)}}"
        ".spr{animation:sp 1.6s steps(2) infinite}@keyframes sp{0%{transform:translateY(0)}50%{transform:translateY(-4px)}}"
        ".led{animation:ld 1.4s ease-in-out infinite}@keyframes ld{0%,100%{opacity:1}50%{opacity:.35}}"
    )
    s = [
        f'<rect x="4" y="10" width="122" height="72" rx="10" fill="#172447" stroke="{a}" stroke-opacity=".6" stroke-width="2"/>',
        '<rect x="28" y="18" width="74" height="52" rx="4" fill="#060a17"/>',
        '<rect x="34" y="24" width="62" height="40" fill="#0f2e3a"/>',
        f'<rect class="led" x="30" y="25" width="3" height="5" fill="{GOOD}"/>',
        f'<path class="a spr" fill="{AMBER}" d="{rects_to_d(bitmap_rects([".###.", "#####", "#.#.#", "#####", ".#.#."], 57, 36, 3))}"/>',
        '<defs><clipPath id="gba-scr"><rect x="34" y="24" width="62" height="40"/></clipPath></defs>',
        '<g clip-path="url(#gba-scr)"><rect class="scan" x="34" y="20" width="62" height="4" fill="#38bdf8" opacity=".28"/></g>',
        f'<path fill="{CREAM}" opacity=".85" d="{rects_to_d([(14, 34, 4, 14), (9, 39, 14, 4)])}"/>',
        f'<rect x="112" y="34" width="7" height="7" rx="3" fill="{PINK}"/>',
        f'<rect x="104" y="42" width="7" height="7" rx="3" fill="{AMBER}"/>',
    ]
    css += ".eq{transform-origin:50% 100%;animation:eq .9s ease-in-out infinite alternate}@keyframes eq{from{transform:scaleY(.25)}to{transform:scaleY(1)}}"
    for k in range(8):
        s.append(
            f'<rect class="a eq" style="animation-delay:-{rng.uniform(0, 1):.2f}s;'
            f'animation-duration:{rng.uniform(.45, .85):.2f}s" x="{10 + k * 14}" y="96" width="8" height="28" fill="{a}"/>'
        )
    return css, "".join(s)


def illo_chess(a):
    """4x4 pixel chessboard with moving knight + animated EvalBar."""
    css = (
        ".mv{animation:mv 4.8s steps(1,end) infinite}"
        "@keyframes mv{0%{transform:translate(0,0)}25%{transform:translate(48px,24px)}"
        "50%{transform:translate(24px,72px)}75%{transform:translate(48px,48px)}100%{transform:translate(0,0)}}"
        ".ev{transform-origin:50% 100%;animation:ev 4.8s ease-in-out infinite}"
        "@keyframes ev{0%,100%{transform:scaleY(.52)}25%{transform:scaleY(.72)}50%{transform:scaleY(.38)}75%{transform:scaleY(.84)}}"
    )
    s = ['<rect x="4" y="14" width="96" height="96" fill="#172447"/>']
    for r in range(4):
        for c in range(4):
            if (r + c) % 2 == 0:
                s.append(f'<rect x="{4 + c * 24}" y="{14 + r * 24}" width="24" height="24" fill="#bae6fd" opacity=".2"/>')
    knight = [".##.", "####", ".##.", ".###"]
    s.append(f'<g class="mv"><path fill="{a}" d="{rects_to_d(bitmap_rects(knight, 10, 20, 3))}"/></g>')
    s.append(f'<path fill="{PINK}" d="{rects_to_d(bitmap_rects([".##.", "####", ".##.", "####"], 82, 92, 3))}"/>')
    s.append('<rect x="112" y="14" width="14" height="96" rx="3" fill="#172447" stroke="#334155"/>')
    s.append(f'<rect class="a ev" x="114" y="16" width="10" height="92" fill="{CREAM}"/>')
    return css, "".join(s)


def illo_pms(a):
    """Hub-and-Spoke multi-agent coordination diagram."""
    css = ".hub{transform-origin:50% 50%;animation:hub 2s ease-in-out infinite}@keyframes hub{50%{transform:scale(1.08)}}"
    sats = [(6, 6, SKY), (102, 6, TEAL), (6, 102, AMBER), (102, 102, GOOD)]
    s = []
    for x, y, _ in sats:
        s.append(f'<path d="M65 65L{x + 11} {y + 11}" stroke="#334155" stroke-width="2" stroke-dasharray="4 4"/>')
    for i, (x, y, col) in enumerate(sats):
        path = f"M65 65L{x + 11} {y + 11}" if i % 2 else f"M{x + 11} {y + 11}L65 65"
        s.append(
            f'<rect x="-3" y="-3" width="6" height="6" fill="{col}">'
            f'<animateMotion path="{path}" dur="1.6s" begin="{i * .4:.1f}s" repeatCount="indefinite"/></rect>'
        )
        s.append(
            f'<rect x="{x}" y="{y}" width="22" height="22" rx="4" fill="{col}"/>'
            f'<rect x="{x + 5}" y="{y + 5}" width="12" height="12" fill="#0d1630" opacity=".35"/>'
        )
    s.append(
        f'<g class="a hub"><rect x="44" y="44" width="42" height="42" rx="6" fill="{a}"/>'
        f'<path fill="{INK}" d="{text_d("AI", 51, 56, 3)}"/></g>'
    )
    return css, "".join(s)


def illo_sheep(a):
    """Night farm: a flashlight sweeps over two sheep; one has glowing red eyes and a wolf tail."""
    css = (
        ".lamp{transform-box:fill-box;transform-origin:100% 0;animation:lamp 4.5s ease-in-out infinite alternate}"
        "@keyframes lamp{from{transform:rotate(14deg)}to{transform:rotate(-16deg)}}"
        ".eye{animation:eye 3s steps(1) infinite}@keyframes eye{0%,60%{opacity:0}62%,90%{opacity:1}}"
        ".wag{transform-box:fill-box;transform-origin:100% 100%;animation:wag .5s ease-in-out infinite alternate}"
        "@keyframes wag{from{transform:rotate(-12deg)}to{transform:rotate(14deg)}}"
        ".grz{animation:grz 2.6s steps(1) infinite}@keyframes grz{0%,70%{transform:translateY(0)}72%,100%{transform:translateY(3px)}}"
    )
    sheep = ["..wwww.....", ".wwwwwww...", "wwwwwwwwwff", "wwwwwwwwfef", "wwwwwwwwwff", ".wwwwwwww..",
             "..l.l..l.l.", "..l.l..l.l."]
    pal = {"w": CREAM, "f": "#334155", "l": "#334155", "e": "#0f172a"}
    s = [
        f'<path fill="{CREAM}" opacity=".85" d="{disc_cells(16, 16, -1, 9, 3, 12)}"/>',
        '<rect x="0" y="112" width="130" height="6" fill="#1e293b"/>',
        '<path fill="#1e293b" d="M0 118h130v4h-130z" opacity=".5"/>',
        f'<path class="lamp" fill="#fde68a" opacity=".2" d="M126 2L20 116L104 120Z"/>',
        f'<rect x="120" y="0" width="8" height="6" fill="{AMBER}"/>',
        f'<g class="grz">{multi(sheep, 0, 72, 5, pal)}</g>',
        f'<rect class="wag" x="62" y="80" width="8" height="14" fill="#64748b"/>',
        multi(sheep, 70, 76, 5, dict(pal, w="#cbd5e1")),
        f'<rect class="eye" x="110" y="91" width="5" height="5" fill="#ef4444"/>',
        f'<rect class="eye" x="105" y="86" width="15" height="15" fill="#ef4444" opacity=".25"/>',
    ]
    return css, "".join(s)


def illo_fruit(a):
    """Supermarket brawl: an apple swings a knife at an orange, damage numbers pop."""
    css = (
        ".bob{animation:bob .8s steps(2) infinite}@keyframes bob{50%{transform:translateY(-3px)}}"
        ".knife{transform-box:fill-box;transform-origin:0 100%;animation:knife 1.2s ease-in infinite}"
        "@keyframes knife{0%,55%{transform:rotate(-50deg)}70%,100%{transform:rotate(40deg)}}"
        ".slash{animation:slash 1.2s steps(1) infinite}@keyframes slash{0%,66%{opacity:0}68%,85%{opacity:1}86%,100%{opacity:0}}"
        ".dmg{animation:dmg 1.2s ease-out infinite}@keyframes dmg{0%,68%{transform:translateY(0);opacity:0}"
        "72%{opacity:1}100%{transform:translateY(-18px);opacity:0}}"
        ".hit{transform-box:fill-box;transform-origin:0 50%;animation:hit 4.8s steps(1) infinite}"
        "@keyframes hit{0%{transform:scaleX(1)}25%{transform:scaleX(.75)}50%{transform:scaleX(.5)}75%{transform:scaleX(.25)}}"
    )
    fruit = ["....gg..", "...g....", ".######.", "########", "##e##e##", "########", ".######.", "..####.."]
    shelf_items = [(8, "#f472b6"), (20, AMBER), (32, GOOD), (52, SKY), (64, PINK), (84, AMBER), (96, VIOLET), (108, GOOD)]
    s = ['<rect x="2" y="4" width="126" height="3" fill="#334155"/>', '<rect x="2" y="26" width="126" height="3" fill="#334155"/>']
    for x, c in shelf_items:
        s.append(f'<rect x="{x}" y="12" width="9" height="14" fill="{c}" opacity=".55"/>')
    for i in range(0, 130, 16):
        s.append(f'<rect x="{i}" y="{108 + (i // 16 % 2) * 8}" width="8" height="8" fill="#1e293b"/>')
    s += [
        f'<g class="bob">{multi(fruit, 10, 62, 4, {"#": "#ef4444", "g": GOOD, "e": "#0f172a"})}'
        f'<rect class="knife" x="44" y="58" width="4" height="22" fill="#cbd5e1"/></g>',
        f'<g class="bob" style="animation-delay:-.4s">{multi(fruit, 86, 62, 4, {"#": "#fb923c", "g": GOOD, "e": "#0f172a"})}</g>',
        f'<path class="slash" fill="{CREAM}" d="{rects_to_d([(70, 56, 4, 4), (74, 60, 4, 4), (78, 66, 4, 4), (80, 72, 4, 6), (78, 80, 4, 4)])}"/>',
        f'<text class="dmg" x="104" y="54" text-anchor="middle" font-family="{MONO}" font-size="13" font-weight="700" fill="{AMBER}">-12</text>',
        '<rect x="86" y="40" width="32" height="5" fill="#1e293b"/>',
        f'<rect class="hit" x="86" y="40" width="32" height="5" fill="{GOOD}"/>',
    ]
    return css, "".join(s)


def illo_macro(a):
    """Win32 recorder window: events stream into the list while the cursor clicks."""
    css = (
        ".rec{animation:rec 1s steps(1) infinite}@keyframes rec{50%{opacity:.2}}"
        ".row{animation:row 4.8s steps(1) infinite both}@keyframes row{0%{opacity:0}12%,88%{opacity:1}100%{opacity:0}}"
        ".rip{transform-box:fill-box;transform-origin:center;animation:rip 2.4s ease-out infinite}"
        "@keyframes rip{0%,45%{transform:scale(.2);opacity:0}50%{opacity:1}75%,100%{transform:scale(1.4);opacity:0}}"
    )
    rows = [("KEY", "W", ".012"), ("MOVE", "412,88", ".140"), ("CLICK", "LEFT", ".351"), ("KEY", "ESC", "1.02")]
    s = [
        '<rect x="2" y="6" width="126" height="102" rx="6" fill="#060a17" stroke="#1e293b" stroke-width="2"/>',
        '<rect x="2" y="6" width="126" height="16" rx="6" fill="#172447"/>',
        f'<rect class="rec" x="10" y="11" width="6" height="6" fill="{BAD}"/>',
        f'<text x="20" y="17.5" font-family="{MONO}" font-size="8" font-weight="700" fill="{BAD}">REC</text>',
        f'<text x="122" y="17.5" text-anchor="end" font-family="{MONO}" font-size="8" fill="#64748b">macro_K</text>',
    ]
    for i, (k, v, t) in enumerate(rows):
        y = 36 + i * 17
        s.append(
            f'<g class="row" style="animation-delay:{i * .6:.1f}s">'
            f'<rect x="8" y="{y - 9}" width="114" height="13" fill="{a}" fill-opacity="{.12 if i % 2 == 0 else .05}"/>'
            f'<text x="12" y="{y}" font-family="{MONO}" font-size="8.5" fill="{a}">{k}</text>'
            f'<text x="48" y="{y}" font-family="{MONO}" font-size="8.5" fill="{CREAM}">{v}</text>'
            f'<text x="118" y="{y}" text-anchor="end" font-family="{MONO}" font-size="8.5" fill="#64748b">{t}s</text></g>'
        )
    arrow = ["#....", "##...", "###..", "####.", "#####", "##...", "#...."]
    s.append(
        f'<g><path fill="{CREAM}" d="{rects_to_d(bitmap_rects(arrow, 0, 0, 2))}"/>'
        '<animateMotion path="M30 118L96 100L70 122L30 118" dur="4.8s" repeatCount="indefinite"/></g>'
    )
    s.append(f'<rect class="rip" x="88" y="92" width="16" height="16" fill="none" stroke="{a}" stroke-width="2"/>')
    return css, "".join(s)


# ------------------------------------------------------------------ headers + footer
STAR_CORE = ["....#....", "...###...", "..#####..", "...###...", "....#...."]
STAR_RAYS_A = [(0, 4), (4, 0), (4, 8), (8, 4)]
STAR_RAYS_B = [(1, 1), (1, 7), (7, 1), (7, 7)]


def star_icon(x, y, p):
    ray = lambda cells: rects_to_d([(x + c * p, y + r * p, p, p) for r, c in cells])
    return (
        f'<path fill="#f8fafc" d="{rects_to_d(bitmap_rects(STAR_CORE, x, y + 2 * p, p))}"/>'
        f'<path class="ra" fill="#38bdf8" d="{ray(STAR_RAYS_A)}"/>'
        f'<path class="rb" fill="#c084fc" d="{ray(STAR_RAYS_B)}"/>'
    )


def header(slug, text):
    W, H, P = 1200, 64, 5
    tx, ty = 56, 16
    tw_ = text_w(text, P)
    season = CUR["season"]
    rng = random.Random(f"h-{slug}-{season}")
    g0, g1, g2 = HEADER_GRAD[season]
    d_css, deco = header_season(text, tx, ty, P, rng)
    th = THEMES[season]
    s = [svg_open(W, H, text.title())]
    s.append(f"<style>{d_css}{PARTICLE_CSS % {'H': H + 30}}{REDUCED_SCENE}</style>")
    s.append(
        f'<defs><linearGradient id="hg" x1="{tx}" y1="0" x2="{tx + tw_}" y2="0" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{g0}"/><stop offset=".55" stop-color="{g1}"/>'
        f'<stop offset="1" stop-color="{g2}"/></linearGradient></defs>'
    )
    icon = ICONS[season]
    s.append(f'<path fill="{g0}" d="{rects_to_d(bitmap_rects(icon, 6, 18, 4))}"/>')
    if any("o" in r for r in icon):
        s.append(f'<path fill="#fde68a" d="{rects_to_d(bitmap_rects(icon, 6, 18, 4, on="o"))}"/>')
    s.append(f'<path fill="#0b1530" opacity=".8" d="{text_d(text, tx + 3, ty + 3, P)}"/>')
    s.append(f'<path fill="url(#hg)" d="{text_d(text, tx, ty, P)}"/>')
    s.append(deco)
    x0 = tx + tw_ + 28
    n = int((W - 8 - x0) // 16)
    for i in range(n):
        op = 0.75 * (1 - i / max(1, n)) + 0.08
        s.append(f'<rect x="{num(x0 + i * 16)}" y="31" width="6" height="6" fill="{g1}" opacity="{op:.2f}"/>')
    s.append(particles(th, rng, W, H, {"winter": 14, "spring": 8, "summer": 6, "autumn": 7}[season], P))
    s.append("</svg>")
    write(f"h-{slug}.svg", "".join(s))


def footer(season: str, holiday=None) -> str:
    th = theme_for(season, holiday)
    W, H, P = 1200, 150, 5
    rng = random.Random(f"footer-{season}")
    s = [svg_open(W, H, f"Thanks for stopping by. {th['foot'].capitalize()}.", ' shape-rendering="crispEdges"')]
    s.append(
        "<style>.st{animation:tw 3s ease-in-out infinite}@keyframes tw{0%,100%{opacity:.15}50%{opacity:1}}"
        ".halo{animation:g 4s ease-in-out infinite}@keyframes g{50%{opacity:.55}}"
        + PARTICLE_CSS % {"H": H + 30} + HOLIDAY_CSS % {"H": H + 20}
        + f"{REDUCED_SCENE}</style>"
    )
    sky = th["sky"]
    s.append(
        f'<defs><clipPath id="f"><rect width="{W}" height="{H}" rx="22"/></clipPath>'
        f'<linearGradient id="sk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{sky[0][1]}"/>'
        f'<stop offset=".5" stop-color="{sky[5][1]}"/><stop offset="1" stop-color="{sky[-1][1]}"/></linearGradient></defs>'
    )
    s.append('<g clip-path="url(#f)">')
    s.append(f'<rect width="{W}" height="{H}" fill="url(#sk)"/>')
    s.append(starfield(th, rng, W, th["stars"][0] // 2, 90, [(230, 20, 970, 105), (1010, 20, 1110, 125)], P, cross=False))
    b = dict(th["body"], x=1060, y=72 if th["body"]["kind"] != "sunset" else 112, r=24 if th["body"]["kind"] != "sunset" else 34)
    s.append(celestial(dict(th, body=b), P))
    hills = ridge(
        [(0, 130), (160, 118), (340, 132), (540, 116), (720, 128), (900, 114), (1020, 136), (1120, 122), (1200, 130)],
        W, P, 9, 4,
    )
    s.append(f'<path fill="{th["near"]}" d="{ridge_d(hills, P, H)}"/>')
    s.append(f'<path fill="{th["ground"][1]}" opacity=".55" d="{ridge_d(hills, P, H, rim=True)}"/>')
    if th["foliage"] is None:
        s.append(pines(hills, P, H, th, 99))
    else:
        # small round deciduous trees in the season's colours
        trng = random.Random(99)
        x = 20
        while x < 1180:
            if trng.random() < .45 and not 270 < x < 930:
                gy = hills[min(len(hills) - 1, x // P)]
                c = trng.choice(th["foliage"][:3])
                crown = bitmap_rects([".###.", "#####", "#####", ".###."], x - 2 * P, gy - 6 * P, P)
                s.append(f'<path fill="{th["trunk"][0]}" d="{rects_to_d([(x, gy - 2 * P, P, 2 * P)])}"/>')
                s.append(f'<path fill="{c}" d="{rects_to_d(crown)}"/>')
                x += trng.choice([45, 60, 80])
            else:
                x += 30
    s.append(particles(th, rng, W, H, {"snow": 30, "petals": 14, "leaves": 12, "fireflies": 10}[th["particles"]], P))
    if th.get("rising"):
        s.append(rising(th["rising"], random.Random(4), W, H, 10))
    t1, t2 = "THANKS FOR STOPPING BY", th["foot"]
    s.append(f'<path fill="{th["shadow"]}" d="{text_d(t1, (W - text_w(t1, 4)) / 2 + 4, 34 + 4, 4)}"/>')
    s.append(f'<path fill="{CREAM}" d="{text_d(t1, (W - text_w(t1, 4)) / 2, 34, 4)}"/>')
    s.append(f'<path fill="{th["shadow"]}" d="{text_d(t2, (W - text_w(t2, 3)) / 2 + 3, 83, 3)}"/>')
    s.append(f'<path fill="{th["accent"]}" d="{text_d(t2, (W - text_w(t2, 3)) / 2, 80, 3)}"/>')
    s.append("</g></svg>")
    return "".join(s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--season", choices=SEASON_ORDER, help="force a season instead of using today's date")
    ap.add_argument("--date", type=date.fromisoformat, help="pretend today is YYYY-MM-DD (for testing)")
    ap.add_argument("--print-season", action="store_true", help="print today's season (and holiday) and exit")
    ap.add_argument("--preview", metavar="DIR", help="also write every holiday banner/footer into DIR for previewing")
    args = ap.parse_args()
    today = args.date or datetime.now(VN_TZ).date()
    current = args.season or season_for(today)
    holiday = holiday_for(today)
    if args.print_season:
        print(current + (f" ({holiday['key']})" if holiday else ""))
        return

    print(f"writing assets/  (today {today}: {current}{', ' + holiday['key'] if holiday else ''})")
    if args.preview:
        root = Path(args.preview)
        for season in SEASON_ORDER:
            CUR.update(season=season, out=root / season)
            write("banner.svg", banner(season))
            write("footer.svg", footer(season))
            build_static()
        CUR["out"] = root / "holiday"
        y = today.year + (1 if today.month > 6 else 0)
        for h in holidays_in_year(y):
            for tag, day in (("", h["start"]), ("-soon", h["start"] - timedelta(days=min(3, h["lead"])))):
                if tag and not h["lead"]:
                    continue
                hh = holiday_for(day)
                ss = season_for(day)
                write(f"banner-{h['key']}{tag}.svg", banner(ss, hh))
                write(f"footer-{h['key']}{tag}.svg", footer(ss, hh))
        print(f"  previews in {root}/")

    CUR.update(season=current, out=None)
    write("banner.svg", banner(current, holiday))
    write("footer.svg", footer(current, holiday))
    build_static()


def build_static():
    """Project cards and section headers, decorated for CUR["season"]."""
    card(
        "gba", "GBA NATIVE K", "gba · gb · gbc emulator for android",
        ["mGBA C/C++ core built with the NDK,", "AAudio low-latency sound, Pixel/LCD/CRT", "filters and Jetpack Compose controls."],
        ["C++", "Kotlin", "Android NDK", "AAudio", "Compose"], AMBER, illo_gba_native,
        badge=("● v2.1.4", GOOD), label="GBA_Native_K: native Android emulator for GBA, GB and GBC built on mGBA",
    )
    card(
        "sheep", "UNDER THE WOOL", "3d night-farm mystery game",
        ["First-person Three.js farm: inspect your", "sheep by flashlight to unmask wolves in", "disguise, then fight them off at night."],
        ["React", "Three.js", "Vite", "Game Design"], VIOLET, illo_sheep,
        label="Under the Wool (sheep): 3D night-farm mystery game about wolves disguised as sheep",
    )
    card(
        "fruit", "FRUIT BRAWL", "real-time multiplayer 2.5d brawler",
        ["Authoritative Node.js + Socket.IO server", "at 20 Hz, line-of-sight snapshots,", "item combos and per-fruit abilities."],
        ["React", "Canvas 2D", "Node.js", "Socket.IO"], PINK, illo_fruit,
        label="Fruit Brawl (vegetable_fight): real-time multiplayer supermarket brawler",
    )
    card(
        "chess", "CHESS PRO", "real-time stockfish analyzer",
        ["Interactive chessboard with Stockfish", "running in a Web Worker, live EvalBar,", "move classification and PGN review."],
        ["React 19", "TypeScript", "Zustand", "Stockfish"], INDIGO, illo_chess,
        label="Chess Checker Pro: real-time chess game analyzer powered by Stockfish",
    )
    card(
        "macro", "MACRO K", "native win32 macro recorder",
        ["C++17 and low-level Win32 hooks record", "keyboard & mouse with microsecond", "timing in a 260 KB native GUI."],
        ["C++17", "Win32 API", "CMake", "Native GUI"], SKY, illo_macro,
        label="macro_K: native C++17 Win32 macro recorder",
    )
    card(
        "pms", "AGENTIC PM", "hub-and-spoke multi-agent sdlc",
        ["AI agents that plan, build and review", "user stories through a governed 6-phase", "SDLC with QA self-correction loops."],
        ["Python", "Multi-Agent", "SDLC", "React"], TEAL, illo_pms,
        label="Agentic_PM: hub-and-spoke multi-agent SDLC governance",
    )
    header("about", "ABOUT ME")
    header("projects", "FEATURED PROJECTS")
    header("toolbox", "TOOLBOX")
    header("activity", "ACTIVITY")


if __name__ == "__main__":
    main()
