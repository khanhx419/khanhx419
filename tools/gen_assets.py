#!/usr/bin/env python3
"""Generates pixel-art SVGs for the khanhx419 GitHub profile README.

    python tools/gen_assets.py

All assets are self-contained SVGs using CSS and SMIL animation only
(no scripts, no external fonts or network requests).
"""
from __future__ import annotations

import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

SANS = "'Segoe UI',-apple-system,BlinkMacSystemFont,'Helvetica Neue',Ubuntu,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"

# Sunset / Twilight palette
INK = "#0a0c24"
CREAM = "#fff4e2"
AMBER = "#ffb454"
PINK = "#ff6b9a"
VIOLET = "#a78bfa"
TEAL = "#5eead4"
SKY = "#7dd3fc"
CORAL = "#ff8a65"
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
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(svg, encoding="utf-8")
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
BIRD_UP = ["#.....#", ".#...#.", "..#.#..", "...#..."]
BIRD_DN = [".......", "...#...", ".##.##.", "#.....#"]


def cloud(rows, x, y, p):
    shades = ["#ffd9c2", "#ffc6b4", "#f4a3ae", "#e28aa3", "#b8628f"]
    n = len(rows)
    out = []
    for r, row in enumerate(rows):
        col = shades[min(len(shades) - 1, round(r * (len(shades) - 1) / max(1, n - 1)))]
        out.append(f'<path fill="{col}" d="{rects_to_d(bitmap_rects([row], x, y + r * p, p))}"/>')
    return "".join(out)


# ------------------------------------------------------------------ banner
def banner():
    W, H, P = 1200, 360, 5
    HORIZON = 260
    rng = random.Random(419)
    s = [svg_open(W, H, "Pixel-art sunrise over mountains and a lake. Hi there, I'm Khanh (khanhx419).")]

    css = """
.st{animation:tw 3.2s ease-in-out infinite}
@keyframes tw{0%,100%{opacity:.25}50%{opacity:1}}
.sun{animation:rise 6s cubic-bezier(.2,.7,.2,1) both}
@keyframes rise{from{transform:translateY(90px)}to{transform:none}}
.halo{animation:glow 4s ease-in-out infinite}
@keyframes glow{0%,100%{opacity:.55}50%{opacity:1}}
.drift{animation:drift linear infinite}
@keyframes drift{from{transform:translateX(0)}to{transform:translateX(-1520px)}}
.bob{animation:bob 2.4s ease-in-out infinite}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
.fa{animation:fa .5s steps(1) infinite}.fb{animation:fb .5s steps(1) infinite}
@keyframes fa{0%{opacity:1}50%{opacity:0}}@keyframes fb{0%{opacity:0}50%{opacity:1}}
.night{animation:night 6s ease-out both}
@keyframes night{from{opacity:.62}to{opacity:0}}
.ltr{animation:drop .7s cubic-bezier(.3,1.7,.5,1) both}
@keyframes drop{from{transform:translateY(-28px);opacity:0}to{transform:none;opacity:1}}
.shine{animation:sweep 7s ease-in-out 2.5s infinite both}
@keyframes sweep{0%{transform:translateX(-160px)}55%,100%{transform:translateX(760px)}}
.ref{animation:shim 2.6s ease-in-out infinite}
@keyframes shim{0%,100%{opacity:.95;transform:translateX(0)}50%{opacity:.35;transform:translateX(7px)}}
.reflect{animation:fadein 3s ease-out 2.5s both}
@keyframes fadein{from{opacity:0}to{opacity:1}}
"""
    s.append(f"<style>{css}{REDUCED}</style>")

    bands = [
        (0, "#0a0c24"), (45, "#11102f"), (85, "#1a143d"), (115, "#26184c"), (140, "#3a1d58"),
        (160, "#57235f"), (180, "#7d2b64"), (200, "#a63663"), (215, "#cf4b5e"), (230, "#ec6c55"),
        (245, "#f8964e"), (255, "#ffc05a"),
    ]
    defs = [
        '<defs><clipPath id="frame"><rect width="1200" height="360" rx="22"/></clipPath>',
        f'<clipPath id="lake"><rect y="{HORIZON}" width="{W}" height="{H - HORIZON}"/></clipPath>',
    ]
    for k in range(1, len(bands)):
        col = bands[k][1]
        defs.append(
            f'<pattern id="d{k}" width="10" height="10" patternUnits="userSpaceOnUse">'
            f'<rect width="5" height="5" fill="{col}"/><rect x="5" y="5" width="5" height="5" fill="{col}"/></pattern>'
        )

    far = ridge(
        [(0, 226), (110, 208), (210, 224), (320, 198), (430, 214), (530, 188), (640, 204),
         (740, 180), (830, 214), (920, 240), (1000, 206), (1090, 170), (1150, 184), (1200, 200)],
        W, P, 41, 7,
    )
    mid = ridge(
        [(0, 242), (120, 228), (240, 238), (360, 224), (480, 238), (610, 222), (730, 236),
         (840, 224), (920, 244), (990, 246), (1080, 226), (1150, 218), (1200, 230)],
        W, P, 19, 5,
    )
    near = ridge(
        [(0, 254), (150, 247), (300, 253), (450, 245), (600, 252), (750, 247), (890, 254),
         (1020, 248), (1120, 244), (1200, 252)],
        W, P, 73, 3,
    )
    defs.append(f'<path id="rf" d="{ridge_d(far, P, HORIZON)}"/>')
    defs.append(f'<path id="rm" d="{ridge_d(mid, P, HORIZON)}"/>')
    defs.append(f'<path id="rn" d="{ridge_d(near, P, HORIZON)}"/>')

    NX, NY, NP = 72, 62, 10
    name = "KHANHX419"
    defs.append(
        f'<linearGradient id="ng" x1="0" y1="{NY}" x2="0" y2="{NY + 7 * NP}" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="#fff7e0"/><stop offset=".55" stop-color="#ffd59a"/>'
        '<stop offset="1" stop-color="#ff9c6a"/></linearGradient>'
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
    tc, hold, te, gap = 0.065, 1.9, 0.028, 0.4
    events, t = [], 0.0
    per_phrase = []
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
        times = ["0"] + [f"{a / T:.4f}" for a, _ in ev]
        vals = [num(base)] + [num(base + v) for _, v in ev]
        return ";".join(times), ";".join(vals)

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
    for k, (y, col) in enumerate(bands):
        y1 = bands[k + 1][0] if k + 1 < len(bands) else HORIZON
        s.append(f'<rect y="{y}" width="{W}" height="{y1 - y}" fill="{col}"/>')
    for k in range(1, len(bands)):
        s.append(f'<rect y="{bands[k][0] - 10}" width="{W}" height="10" fill="url(#d{k})"/>')

    # stars
    keep_out = [(60, 22, 650, 146), (60, 146, 820, 190)]
    stars = []
    while len(stars) < 72:
        x, y = rng.randrange(0, W, P), rng.randrange(5, 140, P)
        if any(a <= x <= c and b <= y <= d for a, b, c, d in keep_out):
            continue
        if rng.random() > 1.1 - y / 150:
            stars.append((x, y))
    for x, y in stars:
        big = rng.random() < 0.18
        delay = rng.uniform(0, 3.2)
        dur = rng.uniform(2.4, 4.4)
        d = rects_to_d([(x - P, y, 3 * P, P), (x, y - P, P, 3 * P)]) if big else rects_to_d([(x, y, P, P)])
        s.append(
            f'<path class="st" style="animation-delay:-{delay:.2f}s;animation-duration:{dur:.2f}s" '
            f'fill="#fff3c4" d="{d}"/>'
        )

    # sun
    SX, SY, SR = 935, 252, 58
    s.append('<g class="sun"><g class="halo">')
    s.append(f'<path fill="#ffd48a" fill-opacity=".14" d="{disc_cells(SX, SY, SR + 16, SR + 34, P, SR + 40)}"/>')
    s.append(f'<path fill="#ffd48a" fill-opacity=".3" d="{disc_cells(SX, SY, SR, SR + 16, P, SR + 40)}"/>')
    s.append("</g>")
    s.append(f'<path fill="#ffbf5e" d="{disc_cells(SX, SY, SR * .8, SR, P, SR + 5)}"/>')
    s.append(f'<path fill="#ffe08a" d="{disc_cells(SX, SY, SR * .55, SR * .8, P, SR + 5)}"/>')
    s.append(f'<path fill="#fff6d8" d="{disc_cells(SX, SY, -1, SR * .55, P, SR + 5)}"/>')
    s.append("</g>")

    # clouds & birds
    for rows, y, p, dur, delay in [
        (CLOUD_A, 96, 5, 95, 18), (CLOUD_B, 62, 4, 120, 70),
        (CLOUD_B, 128, 4, 80, 52), (CLOUD_A, 34, 3, 140, 100),
    ]:
        s.append(
            f'<g class="drift" style="animation-duration:{dur}s;animation-delay:-{delay}s">'
            f'{cloud(rows, 1230, y, p)}</g>'
        )
    for y, dur, delay, bob in [(112, 38, 6, 0), (124, 38, 6.6, .4), (100, 44, 30, .9)]:
        x = 1230
        up = rects_to_d(bitmap_rects(BIRD_UP, x, y, 3))
        dn = rects_to_d(bitmap_rects(BIRD_DN, x, y, 3))
        s.append(
            f'<g class="drift" style="animation-duration:{dur}s;animation-delay:-{delay}s">'
            f'<g class="bob" style="animation-delay:-{bob}s" fill="#2b1840">'
            f'<path class="fa" d="{up}"/><path class="fb" d="{dn}"/></g></g>'
        )

    # mountains
    s.append('<use href="#rf" fill="#3b2560"/>')
    s.append(f'<path fill="#6a3d7d" d="{ridge_d(far, P, HORIZON, rim=True)}"/>')
    s.append('<use href="#rm" fill="#24183f"/>')
    s.append(f'<path fill="#45295e" d="{ridge_d(mid, P, HORIZON, rim=True)}"/>')
    s.append('<use href="#rn" fill="#150e2b"/>')

    # lake
    for y, h, col in [(HORIZON, 30, "#1c1238"), (HORIZON + 30, 30, "#160e2e"), (HORIZON + 60, 40, "#100a22")]:
        s.append(f'<rect y="{y}" width="{W}" height="{h}" fill="{col}"/>')
    s.append(
        '<g clip-path="url(#lake)" opacity=".22">'
        f'<use href="#rf" fill="#6a3d7d" transform="matrix(1 0 0 -1 0 {2 * HORIZON})"/>'
        f'<use href="#rm" fill="#45295e" transform="matrix(1 0 0 -1 0 {2 * HORIZON})"/></g>'
    )
    s.append(f'<rect y="{HORIZON}" width="{W}" height="{P}" fill="#cf4b5e" opacity=".45"/>')
    s.append('<g class="reflect">')
    for i, w in enumerate([130, 104, 116, 84, 70, 52, 40, 26, 14]):
        col = "#ffcf6e" if i % 2 == 0 else "#ff9f5a"
        y = HORIZON + 5 + i * 10
        s.append(
            f'<rect class="ref" style="animation-delay:-{i * .3:.1f}s" x="{SX - w // 2}" y="{y}" '
            f'width="{w}" height="{P}" fill="{col}"/>'
        )
    s.append("</g>")
    for _ in range(26):
        x, y = rng.randrange(0, W, P), rng.randrange(HORIZON + 10, H - 5, P)
        if abs(x - SX) < 90:
            continue
        w = rng.choice([10, 15, 20, 25])
        s.append(
            f'<rect class="ref" style="animation-delay:-{rng.uniform(0, 2.6):.2f}s" x="{x}" y="{y}" '
            f'width="{w}" height="{P}" fill="#7a4a8f" opacity=".6"/>'
        )

    s.append(f'<rect class="night" width="{W}" height="{H}" fill="#060414" opacity="0"/>')

    # greeting + pixel name
    greeting = text_d("HI THERE, I'M LE TUAN KHANH", NX, 32, 3)
    s.append(f'<path fill="#ffcf9e" d="{greeting}"/>')
    for i, ch in enumerate(name):
        x = NX + i * ADV * NP
        s.append(
            f'<g class="ltr" style="animation-delay:{.15 + i * .08:.2f}s">'
            f'<path fill="#241238" d="{text_d(ch, x + 6, NY + 6, NP)}"/>'
            f'<path fill="url(#ng)" d="{text_d(ch, x, NY, NP)}"/></g>'
        )
    s.append(
        '<g clip-path="url(#nc)"><g class="shine">'
        f'<rect x="40" y="{NY - 8}" width="46" height="{7 * NP + 16}" fill="#fff" opacity=".5" '
        'transform="skewX(-20)"/></g></g>'
    )

    # typing tagline
    s.append(f'<path fill="#ff7aa2" d="{text_d(">", TX, TY, TP)}"/>')
    for i, ph in enumerate(phrases):
        s.append(f'<g clip-path="url(#t{i})"><path fill="#ffe7c8" d="{text_d(ph, tx0, TY, TP)}"/></g>')
    kt, xs = smil(sorted(events), tx0)
    s.append(
        f'<rect x="{tx0}" y="{TY}" width="{4 * TP}" height="{7 * TP}" fill="#ffbd59">'
        f'<animate attributeName="x" dur="{T:.2f}s" repeatCount="indefinite" calcMode="discrete" '
        f'keyTimes="{kt}" values="{xs}"/>'
        '<animate attributeName="opacity" values="1;0" dur="1s" calcMode="discrete" repeatCount="indefinite"/>'
        "</rect>"
    )

    s.append("</g></svg>")
    write("banner.svg", "".join(s))


# ------------------------------------------------------------------ project cards
CARD_BASE_CSS = ".a{transform-box:fill-box}"


def card(slug, title, subtitle, lines, tags, accent, illo, badge=None, label=""):
    W, H = 600, 300
    illo_css, illo_svg = illo(accent)
    s = [svg_open(W, H, label)]
    s.append(
        f"<style>{CARD_BASE_CSS}{illo_css}"
        ".pulse{animation:pl 1.6s ease-in-out infinite}@keyframes pl{0%,100%{opacity:1}50%{opacity:.25}}"
        f"{REDUCED}</style>"
    )
    s.append(
        '<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#1b1435"/><stop offset="1" stop-color="#0e0a1e"/></linearGradient></defs>'
    )
    s.append(
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="url(#bg)" '
        f'stroke="{accent}" stroke-opacity=".45" stroke-width="2"/>'
    )
    tl = bitmap_rects(["###", "#..", "#.."], 14, 14, 4)
    br = bitmap_rects(["..#", "..#", "###"], W - 26, H - 26, 4)
    s.append(f'<path fill="{accent}" opacity=".8" d="{rects_to_d(tl + br)}"/>')
    s.append(f'<path fill="{accent}" opacity=".55" d="{text_d(title, 35, 35, 4)}"/>')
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
            f'<text x="32" y="{128 + i * 24}" font-family="{SANS}" font-size="17.5" fill="#dcd3f0">'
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
        f'fill="#8f83b0">view repo →</text>'
    )
    s.append(f'<g transform="translate(446 26)">{illo_svg}</g>')
    s.append("</svg>")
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
        # console body
        f'<rect x="4" y="10" width="122" height="72" rx="10" fill="#2a2147" stroke="{a}" stroke-opacity=".6" stroke-width="2"/>',
        # bezel & screen
        '<rect x="28" y="18" width="74" height="52" rx="4" fill="#0d0a1e"/>',
        '<rect x="34" y="24" width="62" height="40" fill="#173832"/>',
        # power LED
        f'<rect class="led" x="30" y="25" width="3" height="5" fill="{GOOD}"/>',
        # pixel sprite inside screen
        f'<path class="a spr" fill="{AMBER}" d="{rects_to_d(bitmap_rects([".###.", "#####", "#.#.#", "#####", ".#.#."], 57, 36, 3))}"/>',
        # CRT scanline sweep clipped to screen
        '<defs><clipPath id="gba-scr"><rect x="34" y="24" width="62" height="40"/></clipPath></defs>',
        '<g clip-path="url(#gba-scr)"><rect class="scan" x="34" y="20" width="62" height="4" fill="#5eead4" opacity=".25"/></g>',
        # D-pad left
        f'<path fill="{CREAM}" opacity=".85" d="{rects_to_d([(14, 34, 4, 14), (9, 39, 14, 4)])}"/>',
        # A / B buttons right
        f'<rect x="112" y="34" width="7" height="7" rx="3" fill="{PINK}"/>',
        f'<rect x="104" y="42" width="7" height="7" rx="3" fill="{AMBER}"/>',
    ]
    # Oboe audio equalizer bars below console
    css += ".eq{transform-origin:50% 100%;animation:eq .9s ease-in-out infinite alternate}@keyframes eq{from{transform:scaleY(.25)}to{transform:scaleY(1)}}"
    for k in range(8):
        s.append(
            f'<rect class="a eq" style="animation-delay:-{rng.uniform(0, 1):.2f}s;'
            f'animation-duration:{rng.uniform(.45, .85):.2f}s" x="{10 + k * 14}" y="96" width="8" height="28" fill="{a}"/>'
        )
    return css, "".join(s)


def illo_cafe(a):
    """Steaming pixel coffee cup + layered GoF decorator blocks."""
    css = (
        ".st1{animation:st 2.2s ease-out infinite}@keyframes st{0%{transform:translateY(0);opacity:0}"
        "30%{opacity:.85}100%{transform:translateY(-16px);opacity:0}}"
        ".ly{animation:ly 3.6s ease-in-out infinite}@keyframes ly{0%,100%{transform:translateX(0)}50%{transform:translateX(4px)}}"
    )
    cup = [
        "##########..",
        "##########.#",
        "##########.#",
        "##########.#",
        "##########..",
        ".########...",
        "..######....",
    ]
    s = [
        # rising steam
        f'<rect class="st1" style="animation-delay:0s" x="40" y="24" width="4" height="10" fill="{CREAM}"/>',
        f'<rect class="st1" style="animation-delay:-.7s" x="56" y="20" width="4" height="12" fill="{a}"/>',
        f'<rect class="st1" style="animation-delay:-1.4s" x="72" y="24" width="4" height="10" fill="{CREAM}"/>',
        # cup + saucer
        f'<path fill="{a}" d="{rects_to_d(bitmap_rects(cup, 28, 36, 5))}"/>',
        f'<rect x="24" y="74" width="68" height="5" fill="{CREAM}" opacity=".8"/>',
        # stacked pattern blocks at bottom
        f'<rect class="ly" style="animation-delay:0s" x="14" y="92" width="102" height="8" rx="2" fill="{a}" opacity=".9"/>',
        f'<rect class="ly" style="animation-delay:-.4s" x="22" y="104" width="86" height="8" rx="2" fill="{PINK}" opacity=".75"/>',
        f'<rect class="ly" style="animation-delay:-.8s" x="30" y="116" width="70" height="8" rx="2" fill="{TEAL}" opacity=".75"/>',
    ]
    return css, "".join(s)


def illo_mxh(a):
    """Custom MVC routing + auto-deposit packet flow into DB."""
    css = ".nd{animation:nd 2s ease-in-out infinite}@keyframes nd{0%,100%{opacity:1}50%{opacity:.55}}"
    s = [
        # MVC nodes
        f'<rect x="4" y="12" width="34" height="26" rx="4" fill="{a}" fill-opacity=".2" stroke="{a}" stroke-width="2"/>',
        f'<text x="21" y="29" text-anchor="middle" font-family="{MONO}" font-size="11" font-weight="700" fill="{CREAM}">R</text>',
        f'<rect x="48" y="12" width="34" height="26" rx="4" fill="{SKY}" fill-opacity=".2" stroke="{SKY}" stroke-width="2"/>',
        f'<text x="65" y="29" text-anchor="middle" font-family="{MONO}" font-size="11" font-weight="700" fill="{CREAM}">C</text>',
        f'<rect x="92" y="12" width="34" height="26" rx="4" fill="{GOOD}" fill-opacity=".2" stroke="{GOOD}" stroke-width="2"/>',
        f'<text x="109" y="29" text-anchor="middle" font-family="{MONO}" font-size="11" font-weight="700" fill="{CREAM}">M</text>',
        # dashed link & animated packet
        '<path d="M21 56H109" stroke="#5b4a8f" stroke-width="2" stroke-dasharray="4 4"/>',
        f'<rect x="-4" y="-4" width="8" height="8" fill="{AMBER}">'
        '<animateMotion path="M21 56L109 56" dur="1.8s" repeatCount="indefinite"/></rect>',
        # database / live bars
        '<rect x="14" y="76" width="102" height="46" rx="6" fill="#0b0817" stroke="#3a2f5c" stroke-width="2"/>',
        f'<rect class="nd" x="24" y="88" width="52" height="6" fill="{a}"/>',
        f'<rect x="24" y="100" width="82" height="5" fill="#4f4375"/>',
        f'<rect x="24" y="110" width="64" height="5" fill="{GOOD}" opacity=".8"/>',
        f'<rect class="pulse" x="98" y="86" width="10" height="10" fill="{GOOD}"/>',
    ]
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
    s = ['<rect x="4" y="14" width="96" height="96" fill="#2a2147"/>']
    for r in range(4):
        for c in range(4):
            if (r + c) % 2 == 0:
                s.append(f'<rect x="{4 + c * 24}" y="{14 + r * 24}" width="24" height="24" fill="#d9c6e8" opacity=".2"/>')
    knight = [".##.", "####", ".##.", ".###"]
    s.append(f'<g class="mv"><path fill="{a}" d="{rects_to_d(bitmap_rects(knight, 10, 20, 3))}"/></g>')
    # static opponent piece
    s.append(f'<path fill="{PINK}" d="{rects_to_d(bitmap_rects([".##.", "####", ".##.", "####"], 82, 92, 3))}"/>')
    # EvalBar
    s.append('<rect x="112" y="14" width="14" height="96" rx="3" fill="#2a2147" stroke="#5b4a8f"/>')
    s.append(f'<rect class="a ev" x="114" y="16" width="10" height="92" fill="{CREAM}"/>')
    return css, "".join(s)


def illo_pms(a):
    """Hub-and-Spoke multi-agent coordination diagram."""
    css = ".hub{transform-origin:50% 50%;animation:hub 2s ease-in-out infinite}@keyframes hub{50%{transform:scale(1.08)}}"
    sats = [(6, 6, SKY), (102, 6, TEAL), (6, 102, AMBER), (102, 102, GOOD)]
    s = []
    for x, y, _ in sats:
        s.append(f'<path d="M65 65L{x + 11} {y + 11}" stroke="#5b4a8f" stroke-width="2" stroke-dasharray="4 4"/>')
    for i, (x, y, col) in enumerate(sats):
        path = f"M65 65L{x + 11} {y + 11}" if i % 2 else f"M{x + 11} {y + 11}L65 65"
        s.append(
            f'<rect x="-3" y="-3" width="6" height="6" fill="{col}">'
            f'<animateMotion path="{path}" dur="1.6s" begin="{i * .4:.1f}s" repeatCount="indefinite"/></rect>'
        )
        s.append(
            f'<rect x="{x}" y="{y}" width="22" height="22" rx="4" fill="{col}"/>'
            f'<rect x="{x + 5}" y="{y + 5}" width="12" height="12" fill="#1b1435" opacity=".35"/>'
        )
    s.append(
        f'<g class="a hub"><rect x="44" y="44" width="42" height="42" rx="6" fill="{a}"/>'
        f'<path fill="{CREAM}" d="{text_d("AI", 51, 56, 3)}"/></g>'
    )
    return css, "".join(s)


def illo_yolo(a):
    """Computer vision bounding boxes & scanning beam."""
    css = (
        ".box{animation:bx 2.4s ease-in-out infinite}@keyframes bx{0%,100%{opacity:1}50%{opacity:.45}}"
        ".beam{animation:bm 3s ease-in-out infinite alternate}@keyframes bm{from{transform:translateY(0)}to{transform:translateY(108px)}}"
    )
    s = [
        '<rect x="2" y="4" width="126" height="120" rx="6" fill="#0b0817" stroke="#3a2f5c" stroke-width="2"/>',
        # vehicle 1
        '<rect x="18" y="34" width="42" height="22" fill="#3a2f5c"/>',
        f'<rect class="box" x="14" y="28" width="50" height="34" fill="none" stroke="{GOOD}" stroke-width="2"/>',
        f'<rect x="14" y="20" width="28" height="8" fill="{GOOD}"/>',
        # vehicle 2
        '<rect x="74" y="76" width="36" height="24" fill="#3a2f5c"/>',
        f'<rect class="box" style="animation-delay:-1.2s" x="70" y="70" width="44" height="36" fill="none" stroke="{a}" stroke-width="2"/>',
        f'<rect x="70" y="62" width="28" height="8" fill="{a}"/>',
        # scan beam
        f'<rect class="beam" x="4" y="8" width="122" height="3" fill="{TEAL}" opacity=".6"/>',
    ]
    return css, "".join(s)


# ------------------------------------------------------------------ headers + footer
SUN_CORE = ["...###...", "..#####..", "..#####..", "..#####..", "...###..."]
SUN_RAYS_STRAIGHT = [(0, 4), (4, 0), (4, 8), (8, 4)]
SUN_RAYS_DIAGONAL = [(1, 1), (1, 7), (7, 1), (7, 7)]


def sun_icon(x, y, p):
    ray = lambda cells: rects_to_d([(x + c * p, y + r * p, p, p) for r, c in cells])
    return (
        f'<path fill="#ffbd59" d="{rects_to_d(bitmap_rects(SUN_CORE, x, y + 2 * p, p))}"/>'
        f'<path class="ra" fill="#f8964e" d="{ray(SUN_RAYS_STRAIGHT)}"/>'
        f'<path class="rb" fill="#f8964e" d="{ray(SUN_RAYS_DIAGONAL)}"/>'
    )


def header(slug, text):
    W, H, P = 1200, 64, 5
    tx, ty = 56, 14
    tw_ = text_w(text, P)
    s = [svg_open(W, H, text.title())]
    s.append(
        "<style>.ra{animation:ra 1.2s steps(1) infinite}.rb{animation:rb 1.2s steps(1) infinite}"
        "@keyframes ra{0%{opacity:1}50%{opacity:.2}}@keyframes rb{0%{opacity:.2}50%{opacity:1}}"
        f"{REDUCED}</style>"
    )
    s.append(
        f'<defs><linearGradient id="hg" x1="{tx}" y1="0" x2="{tx + tw_}" y2="0" gradientUnits="userSpaceOnUse">'
        '<stop offset="0" stop-color="#f0773a"/><stop offset="1" stop-color="#e0457b"/></linearGradient></defs>'
    )
    s.append(sun_icon(2, 14, 4))
    s.append(f'<path fill="url(#hg)" d="{text_d(text, tx, ty, P)}"/>')
    x0 = tx + tw_ + 28
    n = int((W - 8 - x0) // 16)
    for i in range(n):
        op = 0.75 * (1 - i / max(1, n)) + 0.08
        s.append(f'<rect x="{num(x0 + i * 16)}" y="29" width="6" height="6" fill="#e0457b" opacity="{op:.2f}"/>')
    s.append("</svg>")
    write(f"h-{slug}.svg", "".join(s))


def footer():
    W, H, P = 1200, 150, 5
    rng = random.Random(419)
    s = [svg_open(W, H, "Thanks for stopping by. See you around.")]
    s.append(
        "<style>.st{animation:tw 3s ease-in-out infinite}@keyframes tw{0%,100%{opacity:.25}50%{opacity:1}}"
        ".glow{animation:g 4s ease-in-out infinite}@keyframes g{50%{opacity:.55}}"
        f"{REDUCED}</style>"
    )
    s.append(
        '<defs><clipPath id="f"><rect width="1200" height="150" rx="22"/></clipPath>'
        '<linearGradient id="sk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0a0c24"/>'
        '<stop offset=".55" stop-color="#3a1d58"/><stop offset="1" stop-color="#cf4b5e"/></linearGradient></defs>'
    )
    s.append('<g clip-path="url(#f)">')
    s.append(f'<rect width="{W}" height="{H}" fill="url(#sk)"/>')
    for _ in range(40):
        x, y = rng.randrange(0, W, P), rng.randrange(5, 80, P)
        if 260 < x < 940 and 20 < y < 100:
            continue
        s.append(
            f'<rect class="st" style="animation-delay:-{rng.uniform(0, 3):.2f}s" x="{x}" y="{y}" '
            f'width="{P}" height="{P}" fill="#fff3c4"/>'
        )
    s.append(f'<g class="glow"><path fill="#ffd48a" fill-opacity=".3" d="{disc_cells(1060, 132, 30, 44, P, 50)}"/></g>')
    s.append(f'<path fill="#ffe08a" d="{disc_cells(1060, 132, -1, 30, P, 35)}"/>')
    hills = ridge(
        [(0, 132), (160, 120), (340, 134), (540, 118), (720, 130), (900, 116), (1020, 138), (1120, 124), (1200, 132)],
        W, P, 9, 4,
    )
    s.append(f'<path fill="#150e2b" d="{ridge_d(hills, P, H)}"/>')
    t1, t2 = "THANKS FOR STOPPING BY", "SEE YOU AROUND"
    s.append(f'<path fill="#241238" d="{text_d(t1, (W - text_w(t1, 4)) / 2 + 4, 34 + 4, 4)}"/>')
    s.append(f'<path fill="{CREAM}" d="{text_d(t1, (W - text_w(t1, 4)) / 2, 34, 4)}"/>')
    s.append(f'<path fill="#ffbd59" d="{text_d(t2, (W - text_w(t2, 3)) / 2, 80, 3)}"/>')
    s.append("</g></svg>")
    write("footer.svg", "".join(s))


def main():
    print("writing assets/")
    banner()
    card(
        "gba", "GBA NATIVE K", "native android gba emulator",
        ["mGBA C/C++ core compiled with NDK Clang,", "Google Oboe low-latency audio, OpenGL ES", "shaders & Jetpack Compose controls."],
        ["C++", "Kotlin", "Android NDK", "Oboe", "Compose"], AMBER, illo_gba_native,
        badge=("● apk", GOOD), label="GBA_Native_K: native Android GBA emulator with mGBA NDK core",
    )
    card(
        "cafe", "CAFE SHOP", "7 GoF design patterns in action",
        ["Coffee shop system built around Factory,", "Prototype, Composite, Decorator, Command,", "Observer and Strategy patterns."],
        ["Java", "Design Patterns", "JavaScript", "OOP"], CORAL, illo_cafe,
        label="Cafe_shop: coffee shop system implementing 7 GoF design patterns",
    )
    card(
        "mxh", "MXH WEB", "custom php mvc & social store",
        ["Built a custom PHP MVC core from scratch", "with Router, Base Model, cron auto-deposit", "and interactive minigames."],
        ["PHP", "Custom MVC", "MySQL", "Cron"], SKY, illo_mxh,
        label="mxh_web: custom PHP MVC storefront and social services platform",
    )
    card(
        "chess", "CHESS PRO", "real-time stockfish analyzer",
        ["Interactive chessboard with Stockfish", "running in a Web Worker, live EvalBar,", "move classification and PGN review."],
        ["React 19", "TypeScript", "Zustand", "Stockfish"], VIOLET, illo_chess,
        label="Chess Checker Pro: real-time chess game analyzer powered by Stockfish",
    )
    card(
        "pms", "SMART PMS AI", "hub-and-spoke multi-agent sdlc",
        ["Experimental framework coordinating planner,", "developer, QA self-correction loops and", "governance guardrails."],
        ["Python", "Multi-Agent", "SDLC", "QA / SAST"], TEAL, illo_pms,
        label="smart_pms_ai: multi-agent SDLC governance laboratory",
    )
    card(
        "yolo", "YOLO TRAFFIC", "vietnam vehicle detection & count",
        ["YOLOv8 vehicle detection & counting model", "tuned for 8GB RAM / RTX 4050 systems,", "reaching 91.1% mAP50."],
        ["Python", "YOLOv8", "PyTorch", "OpenCV"], PINK, illo_yolo,
        label="YOLO_Learning: YOLOv8 vehicle detection and counting",
    )
    header("about", "ABOUT ME")
    header("projects", "FEATURED PROJECTS")
    header("toolbox", "TOOLBOX")
    header("activity", "ACTIVITY")
    footer()


if __name__ == "__main__":
    main()
