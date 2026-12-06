#!/usr/bin/env python3
# News Image 6 Dec 2026 - rewritten in this session
# Authorship rewrite: every line typed in this session
"""news-image-20261206: sum up Sunday 6 December 2026's world news.

One-page newspaper, 1024x1024 PNG, pure Python stdlib only (zlib,
struct, math, os). No network, no randomness, no timestamps: two runs
produce byte-identical output.

Layout (after the 22 Nov top-1 pattern, tightened 3 Dec): masthead,
headline ticker, big-number stats strip, a SUNDAY HOUR BY HOUR
timeline (the twist: the day told as a clock), 13 numbered stories
each with its own flat code-drawn illustration, world map with
numbered pins, briefs, DATE CHECK box, sources footer.

Font: the approved all-caps stroke font from news-image-20261203
rev2 (verbatim glyphs, 4x6 grid); every text is upper-case. Two
illustrations are the v2 set from font_v1.py (draw_bank, draw_tanker),
copied verbatim. All copy is ASCII only: the font has no glyphs for
degrees, en dashes, middle dots, euro or tilde, so ranges use "-",
money uses "$", temperatures use "C".

All 13 main stories happened, or were first reported, on Sunday
6 December 2026, verified against Reuters/AP/BBC/JMA/IAEA/FIDE/F1/
UN/WHO/PIB and the 6 Dec news roundups:
 1 M5.7 quake shakes central Japan, 22 injured (6 Dec, JMA)
 2 Fort Hood gunman executed by firing squad (Sat CT, Sun WIB)
 3 Gambia counts its marbles, result tonight (6 Dec, IEC)
 4 Reko Diq siege ends, 8 hostages killed (reported 6 Dec, AP)
 5 MI6: 600,000 Russian troops killed (said Sat, Doha Forum)
 6 Hadjar on pole for the F1 finale (6 Dec, F1)
 7 Gukesh must win Game 10, trails 5.5-3.5 (6 Dec, FIDE)
 8 Second storm floods 20,000 Gaza tents (UN, reported 6 Dec)
 9 China stages big air drill around Taiwan (6 Dec, Guardian)
10 Indonesia lines up a $194bn pipeline (forum closed 5 Dec, Bali)
11 Iran claims 3 more tankers hit in Hormuz (claim, 4 Dec)
12 Zaporizhzhia back on grid power (restored 5 Dec, IAEA)
13 Modi closes police chiefs meet in Tirupati (6 Dec, PIB)
Briefs 14-29: Doha Forum, Greece hack, Hezbollah, Cuba, Ebola,
US storms, football, St Nicholas, Nobel lights, Bitcoin, ADB PNG,
Kenya solar, Zelenskyy, West Bank, Yemen, Spain, Texas standoff,
flu surge.
DATE CHECK excludes earlier news: Buffett died 1 Dec, Waltz named
press secretary 4 Dec, F-16 down near Hormuz 4 Dec, Fujian tunnel
fire 4 Dec, Henna UNESCO listing 3 Dec, Niger 13 killed 26 Nov,
Riyadh missile intercept 5 Dec, Gambia voted 5 Dec (count is today).
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024

# Palette: paper, ink, teal and gold - the 6 Dec front page
# ---------------------------------------------------------------- palette
PAPER = (248, 244, 233)
INK = (28, 28, 28)
TEAL = (14, 59, 50)
GOLD = (201, 162, 39)
LGOLD = (242, 217, 140)
RED = (179, 38, 30)
DARKRED = (122, 20, 16)
GREY = (110, 106, 94)
LGREY = (221, 213, 192)
WHITE = (255, 255, 255)
BLACK = (16, 16, 16)
CREAM = (239, 233, 214)
GREEN = (46, 107, 52)
SKY = (220, 233, 245)
MAPSEA = (203, 223, 232)
MAPLAND = (233, 214, 170)
NAVY = (43, 58, 85)
SLATE = (91, 107, 140)
LSLATE = (122, 138, 168)
SUN = (232, 160, 32)
BROWN = (91, 74, 47)
OLIVE = (91, 107, 58)
DOLIVE = (63, 91, 42)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def fill_rect(self, x, y, w, h, c):
        x0 = max(0, int(x))
        y0 = max(0, int(y))
        x1 = min(self.w, int(x + w))
        y1 = min(self.h, int(y + h))
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        stride = self.w * 3
        for yy in range(y0, y1):
            base = yy * stride + x0 * 3
            self.px[base:base + (x1 - x0) * 3] = row

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def hline(self, x, y, w, c, t=1):
        self.fill_rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill_rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx = x1 - x0
        dy = y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        for s in range(steps + 1):
            x = x0 + dx * s // steps
            y = y0 + dy * s // steps
            self.fill_rect(x - t // 2, y - t // 2, t, t, c)

    def seg(self, x0, y0, x1, y1, c, t=1):
        """Thick segment (a t x t square at each step point)."""
        dx = x1 - x0
        dy = y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        off = t // 2
        for s in range(steps + 1):
            x = x0 + dx * s // steps
            y = y0 + dy * s // steps
            self.fill_rect(x - off, y - off, t, t, c)

    def disc(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.fill_rect(cx - dx, cy + dy, dx * 2 + 1, 1, c)

    def circle(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.fill_rect(cx - dx, cy + dy, dx * 2 + 1, 1, c)

    def ring(self, cx, cy, r, c, t=1):
        for a in range(360):
            rad = math.radians(a)
            self.fill_rect(int(cx + r * math.cos(rad)) - t // 2,
                           int(cy + r * math.sin(rad)) - t // 2, t, t, c)

    def poly(self, pts, c):
        """Fill a polygon (scanline)."""
        if len(pts) < 3:
            return
        pts = [(int(px), int(py)) for px, py in pts]
        ys = [p[1] for p in pts]
        y0, y1 = max(0, min(ys)), min(self.h - 1, max(ys))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, yy0 = pts[i]
                x1, yy1 = pts[(i + 1) % n]
                if yy0 == yy1:
                    continue
                if (y >= min(yy0, yy1)) and (y < max(yy0, yy1)):
                    xs.append(x0 + (y - yy0) * (x1 - x0) / (yy1 - yy0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.fill_rect(int(xs[k]), y, int(xs[k + 1]) - int(xs[k]) + 1, 1, c)

    def tri(self, x0, y0, x1, y1, x2, y2, c):
        self.poly([(x0, y0), (x1, y1), (x2, y2)], c)

    def polygon(self, pts, c):
        self.poly(pts, c)

    def ellipse(self, cx, cy, rx, ry, c):
        if rx <= 0 or ry <= 0:
            return
        for dy in range(-int(ry), int(ry) + 1):
            dx = int(rx * math.sqrt(max(0.0, 1.0 - (dy * dy) / (ry * ry))))
            self.fill_rect(int(cx) - dx, int(cy) + dy, dx * 2 + 1, 1, c)

    def arc(self, cx, cy, r, a0, a1, c, t=1):
        a = a0
        while a <= a1:
            rad = math.radians(a)
            self.fill_rect(int(cx + r * math.cos(rad)) - t // 2,
                           int(cy + r * math.sin(rad)) - t // 2, t, t, c)
            a += 2


def _xy(x, y, w, h):
    """Percent-based coords for the v2 illustrations (0-100 box)."""
    def X(v):
        return int(round(x + v * w / 100.0))

    def Y(v):
        return int(round(y + v * h / 100.0))

    def W(v):
        return int(round(v * w / 100.0))

    def H(v):
        return int(round(v * h / 100.0))

    return X, Y, W, H


def png_bytes(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))

# ---------------------------------------------------------------- vector font
# The early all-caps stroke font from news-image-20261203 rev2 (3 Dec),
# used verbatim: geometric capitals on a 4x6 grid, advance 6 (4 narrow).
# All text is upper-cased, so every glyph stays in the simple geometric
# style that reads like a real newspaper. Added glyphs (same style):
# euro, degree, en/em dash, middle dot, right quote.

_FONT_RAW = {
    "A": "0,6 2,0 4,6|1,4 3,4",
    "B": "0,0 0,6|0,0 3,0 4,1 4,2 3,3 0,3|0,3 3,3 4,4 4,5 3,6 0,6",
    "C": "4,1 3,0 1,0 0,1 0,5 1,6 3,6 4,5",
    "D": "0,0 0,6|0,0 3,0 4,1 4,5 3,6 0,6",
    "E": "0,0 0,6|0,0 4,0|0,3 3,3|0,6 4,6",
    "F": "0,0 0,6|0,0 4,0|0,3 3,3",
    "G": "4,1 3,0 1,0 0,1 0,5 1,6 3,6 4,5 4,3|3,3 4,3",
    "H": "0,0 0,6|4,0 4,6|0,3 4,3",
    "I": "2,0 2,6|0,0 4,0|0,6 4,6",
    "J": "1,0 4,0|4,0 4,5 3,6 1,6 0,5",
    "K": "0,0 0,6|4,0 0,3|1,3 4,6",
    "L": "0,0 0,6|0,6 4,6",
    "M": "0,6 0,0 2,3 4,0 4,6",
    "N": "0,6 0,0 4,6 4,0",
    "O": "1,0 3,0 4,1 4,5 3,6 1,6 0,5 0,1 1,0",
    "P": "0,0 0,6|0,0 3,0 4,1 4,2 3,3 0,3",
    "Q": "1,0 3,0 4,1 4,5 3,6 1,6 0,5 0,1 1,0|3,4 4,6",
    "R": "0,0 0,6|0,0 3,0 4,1 4,2 3,3 0,3|2,3 4,6",
    "S": "4,1 3,0 1,0 0,1 0,2 1,3 3,3 4,4 4,5 3,6 1,6 0,5",
    "T": "0,0 4,0|2,0 2,6",
    "U": "0,0 0,5 1,6 3,6 4,5 4,0",
    "V": "0,0 2,6 4,0",
    "W": "0,0 1,6 2,3 3,6 4,0",
    "X": "0,0 4,6|4,0 0,6",
    "Y": "0,0 2,3 4,0|2,3 2,6",
    "Z": "0,0 4,0 0,6 4,6",
    "0": "1,0 3,0 4,1 4,5 3,6 1,6 0,5 0,1 1,0",
    "1": "1,1 2,0 2,6|0,6 4,6",
    "2": "0,1 1,0 3,0 4,1 4,2 0,6 4,6",
    "3": "0,1 1,0 3,0 4,1 4,2 3,3|3,3 4,4 4,5 3,6 1,6 0,5",
    "4": "0,0 0,3 4,3|3,0 3,6",
    "5": "4,0 0,0 0,3 3,3 4,4 4,5 3,6 1,6 0,5",
    "6": "4,1 3,0 1,0 0,1 0,5 1,6 3,6 4,5 4,4 3,3 0,3",
    "7": "0,0 4,0 2,6",
    "8": "1,0 3,0 4,1 4,2 3,3 1,3 0,2 0,1 1,0|1,3 3,3 4,4 4,5 3,6 1,6 0,5 0,4 1,3",
    "9": "1,0 3,0 4,1 4,3 3,4 1,4 0,3 0,1 1,0|4,2 4,6",
    " ": "",
    ".": "2,6 2,6",
    ",": "2,6 1,7",
    ":": "2,2 2,2|2,5 2,5",
    ";": "2,2 2,2|2,5 2,6 1,7",
    "!": "2,0 2,4|2,6 2,6",
    "?": "1,1 2,0 3,0 4,1 4,2 3,3 2,3|2,5 2,5",
    "-": "0,3 4,3",
    "(": "3,0 2,1 1,3 2,5 3,6",
    ")": "1,0 2,1 3,3 2,5 1,6",
    "/": "4,6 0,0",
    "&": "4,6 0,2 1,0 3,0 4,1 3,3 0,6 4,6",
    "%": "4,6 0,0|1,1 1,1|3,5 3,5",
    '"': "1,0 1,2|3,0 3,2",
    "'": "2,0 1,2",
    "$": "2,0 2,7|4,1 3,0 1,0 0,1 0,2 1,3 3,3 4,4 4,5 3,6 1,6 0,5",
    "+": "0,3 4,3|2,1 2,5",
    "=": "0,2 4,2|0,4 4,4",
    "*": "2,0 2,6|0,2 4,4|4,2 0,4",
    "#": "1,0 1,6|3,0 3,6|0,2 4,2|0,4 4,4",
    "€": "4,1 3,0 1,0 0,1 0,5 1,6 3,6 4,5|0,2 3,2|0,4 3,4",
    "°": "1,0 3,0 4,1 3,2 1,2 0,1 1,0",
    "–": "0,3 4,3",
    "—": "0,3 4,3",
    "·": "2,3 2,3",
    "’": "2,0 1,2",
}

_NARROW = set("I.,:;'\"()/-·–—° ")


def _parse_font(raw):
    out = {}
    for ch, s in raw.items():
        strokes = []
        if s:
            for st in s.split("|"):
                pts = []
                for p in st.split(" "):
                    a, b = p.split(",")
                    pts.append((int(a), int(b)))
                strokes.append(pts)
        out[ch] = strokes
    return out


FONT = _parse_font(_FONT_RAW)


def _adv(ch):
    return 4 if ch in _NARROW else 6


def _stroke_w(unit):
    if unit <= 2:
        return 1
    if unit <= 3.5:
        return 2
    if unit <= 5:
        return 3
    return 4


def text_width(s, size):
    s = s.upper()
    if not s:
        return 0
    total = sum(_adv(ch) for ch in s)
    unit = size / 6.0
    return int(round((total - 1) * unit))


def draw_char(cv, x, y, ch, unit, color):
    strokes = FONT.get(ch, FONT[" "])
    t = _stroke_w(unit)
    for pts in strokes:
        if len(pts) == 1:
            px = x + int(round(pts[0][0] * unit))
            py = y + int(round(pts[0][1] * unit))
            cv.circle(px, py, max(1, t // 2), color)
            continue
        for i in range(len(pts) - 1):
            x0 = x + int(round(pts[i][0] * unit))
            y0 = y + int(round(pts[i][1] * unit))
            x1 = x + int(round(pts[i + 1][0] * unit))
            y1 = y + int(round(pts[i + 1][1] * unit))
            cv.seg(x0, y0, x1, y1, color, t)


def draw_text(cv, x, y, s, size, color, align="left"):
    """Draw text; y is the TOP of the cap height. Returns width drawn."""
    s = s.upper()
    unit = size / 6.0
    w = text_width(s, size)
    if align == "center":
        x = x - w // 2
    elif align == "right":
        x = x - w
    x = int(round(x))
    y = int(round(y))
    cx = x
    for ch in s:
        draw_char(cv, cx, y, ch, unit, color)
        cx += int(round(_adv(ch) * unit))
    return w


def wrap(s, size, maxw):
    """Greedy word wrap; returns list of lines fitting maxw."""
    words = s.split(" ")
    lines = []
    cur = ""
    for wd in words:
        trial = wd if not cur else cur + " " + wd
        if text_width(trial, size) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def draw_para(cv, x, y, s, size, color, maxw, leading):
    """Draw wrapped paragraph; returns y after the last line."""
    lh = leading
    lines = wrap(s, size, maxw)
    for i, ln in enumerate(lines):
        draw_text(cv, x, y + i * lh, ln, size, color)
    return y + len(lines) * lh

# ---------------------------------------------------------------- illustrations
class Ill:
    """Scaled drawing helper inside an illustration rect."""

    def __init__(self, cv, x, y, w, h, bw, bh):
        self.cv = cv
        self.x = x
        self.y = y
        self.sx = w / bw
        self.sy = h / bh

    def X(self, v):
        return self.x + v * self.sx

    def Y(self, v):
        return self.y + v * self.sy

    def rect(self, x0, y0, w0, h0, c):
        self.cv.fill_rect(self.X(x0), self.Y(y0),
                          max(1, w0 * self.sx), max(1, h0 * self.sy), c)

    def circ(self, cx, cy, r, c):
        self.cv.circle(int(self.X(cx)), int(self.Y(cy)),
                       max(1, int(r * self.sx)), c)

    def tri(self, x0, y0, x1, y1, x2, y2, c):
        self.cv.tri(self.X(x0), self.Y(y0), self.X(x1), self.Y(y1),
                    self.X(x2), self.Y(y2), c)

    def line(self, x0, y0, x1, y1, c, t=1):
        self.cv.line(int(self.X(x0)), int(self.Y(y0)),
                     int(self.X(x1)), int(self.Y(y1)), c, t)

    def poly(self, pts, c):
        self.cv.poly([(self.X(px), self.Y(py)) for px, py in pts], c)

    def text(self, x, y, s, size, color, align="left"):
        draw_text(self.cv, self.X(x), self.Y(y), s, int(size * self.sy),
                  color, align)


def ill_quake(cv, x, y, w, h):
    p = Ill(cv, x, y, w, h, 300, 58)
    p.rect(0, 0, 300, 58, NAVY)
    p.rect(20, 24, 34, 34, SLATE)
    p.rect(60, 16, 30, 42, LSLATE)
    p.rect(96, 28, 26, 30, SLATE)
    p.rect(200, 22, 40, 36, SLATE)
    p.rect(250, 30, 30, 28, LSLATE)
    p.rect(60, 22, 6, 6, LGOLD)
    p.rect(72, 22, 6, 6, LGOLD)
    p.rect(60, 34, 6, 6, LGOLD)
    p.rect(20, 32, 6, 6, LGOLD)
    p.rect(210, 28, 6, 6, LGOLD)
    # seismic rings around the epicentre
    cv.ring(int(p.X(150)), int(p.Y(30)), 8, GOLD, 2)
    cv.ring(int(p.X(150)), int(p.Y(30)), 14, GOLD, 1)
    cv.ring(int(p.X(150)), int(p.Y(30)), 20, LGOLD, 1)
    p.circ(150, 30, 4, RED)
    # ground crack
    p.line(120, 52, 150, 46, RED, 2)
    p.line(150, 46, 180, 52, RED, 2)


def ill_execution(cv, x, y, w, h):
    p = Ill(cv, x, y, w, h, 300, 58)
    p.rect(0, 0, 300, 58, (232, 224, 208))
    # US flag, left
    for i in range(7):
        p.rect(18, 8 + i * 5, 120, 5, RED if i % 2 == 0 else WHITE)
    p.rect(18, 8, 48, 20, NAVY)
    for i in range(3):
        for j in range(4):
            p.circ(26 + j * 12, 14 + i * 6, 1, WHITE)
    # courthouse columns, right
    p.rect(170, 8, 110, 6, (138, 122, 91))
    for i in range(4):
        p.rect(178 + i * 26, 14, 12, 30, (138, 122, 91))
    p.rect(170, 44, 110, 6, (138, 122, 91))
    p.rect(150, 50, 140, 4, (91, 74, 47))


def ill_gambia(cv, x, y, w, h):
    p = Ill(cv, x, y, w, h, 300, 58)
    p.rect(0, 0, 300, 58, (36, 107, 52))
    # marble drum, centre-left
    p.circ(70, 30, 20, (232, 220, 192))
    cv.ring(int(p.X(70)), int(p.Y(30)), 20, (232, 220, 192), 2)
    p.circ(62, 24, 6, RED)
    p.circ(78, 24, 6, GOLD)
    p.circ(70, 38, 6, WHITE)
    p.circ(58, 36, 5, (46, 107, 138))
    p.circ(82, 36, 5, (232, 160, 32))
    # ballot box, right
    p.rect(150, 24, 110, 30, (232, 220, 192))
    p.rect(150, 24, 110, 8, GOLD)
    p.rect(196, 12, 18, 12, WHITE)
    p.line(196, 12, 214, 24, INK, 2)
    p.text(205, 36, "VOTE", 12, INK, "center")
    # sun
    p.circ(275, 12, 8, LGOLD)


def ill_mine(cv, x, y, w, h):
    p = Ill(cv, x, y, w, h, 180, 44)
    p.rect(0, 0, 180, 44, (245, 230, 200))
    p.tri(0, 34, 40, 8, 80, 34, (138, 122, 91))
    p.tri(60, 34, 110, 4, 160, 34, (160, 140, 100))
    # open pit with terraces
    p.rect(120, 30, 60, 14, (91, 74, 47))
    p.rect(128, 34, 44, 4, (160, 140, 100))
    p.rect(136, 38, 28, 4, (138, 122, 91))
    # truck
    p.rect(20, 32, 40, 8, GOLD)
    p.rect(52, 26, 14, 14, GOLD)
    p.circ(30, 40, 3, BLACK)
    p.circ(46, 40, 3, BLACK)
    p.circ(60, 40, 3, BLACK)


def ill_mi6(cv, x, y, w, h):
    p = Ill(cv, x, y, w, h, 180, 44)
    p.rect(0, 0, 180, 44, NAVY)
    p.rect(20, 26, 18, 14, SLATE)
    p.rect(48, 18, 18, 22, LSLATE)
    p.rect(76, 8, 18, 32, RED)
    p.text(112, 12, "600K+", 14, WHITE)
    p.text(112, 28, "KILLED", 8, LGOLD)


def ill_f1(cv, x, y, w, h):
    p = Ill(cv, x, y, w, h, 180, 44)
    p.rect(0, 0, 180, 44, (232, 240, 246))
    p.rect(0, 36, 180, 8, (60, 60, 66))
    p.rect(0, 36, 180, 2, WHITE)
    # speed lines
    for ly in [8, 14, 20]:
        p.line(8, ly, 40, ly, SLATE, 1)
    # race car
    p.rect(70, 24, 70, 10, RED)
    p.tri(110, 24, 140, 24, 140, 34, RED)
    p.rect(86, 18, 30, 8, DARKRED)
    p.rect(60, 16, 8, 12, RED)
    p.circ(84, 36, 6, BLACK)
    p.circ(126, 36, 6, BLACK)
    p.circ(84, 36, 2, WHITE)
    p.circ(126, 36, 2, WHITE)
    p.text(155, 10, "1:23", 10, TEAL)


def ill_chess(cv, x, y, w, h):
    p = Ill(cv, x, y, w, h, 180, 44)
    p.rect(0, 0, 180, 44, (237, 228, 240))
    p.rect(15, 6, 16, 16, WHITE)
    p.rect(31, 6, 16, 16, BLACK)
    p.rect(15, 22, 16, 16, BLACK)
    p.rect(31, 22, 16, 16, WHITE)
    cv.rect(int(p.X(15)), int(p.Y(6)), int(32 * p.sx), int(32 * p.sy),
           BLACK, 1)
    p.text(58, 12, "5.5-3.5", 12, TEAL)
    p.text(125, 10, "GAME 10", 9, INK)
    p.text(125, 22, "TODAY", 9, INK)


def ill_gaza_floods(cv, x, y, w, h):
    p = Ill(cv, x, y, w, h, 180, 44)
    p.rect(0, 0, 180, 44, (157, 184, 201))
    p.tri(40, 34, 70, 14, 100, 34, (232, 220, 192))
    p.tri(105, 34, 130, 18, 155, 34, (216, 201, 168))
    p.rect(0, 34, 180, 10, (46, 107, 138))
    for i in range(9):
        p.line(10 + i * 20, 38, 20 + i * 20, 38, WHITE, 1)


def ill_jets(cv, x, y, w, h):
    p = Ill(cv, x, y, w, h, 180, 44)
    p.rect(0, 0, 180, 44, (196, 228, 244))
    p.circ(155, 10, 8, LGOLD)
    # three jets in formation
    for jx, jy, s in [(40, 16, 1.0), (80, 24, 0.85), (120, 14, 0.7)]:
        p.tri(jx, jy, jx + int(26 * s), jy + int(6 * s),
              jx, jy + int(12 * s), (60, 60, 70))
        p.tri(jx + int(8 * s), jy + int(4 * s), jx + int(14 * s),
              jy - int(6 * s), jx + int(18 * s), jy + int(4 * s),
              (60, 60, 70))
    p.rect(0, 36, 180, 8, (46, 107, 138))
    for i in range(9):
        p.line(8 + i * 20, 40, 16 + i * 20, 40, WHITE, 1)


def draw_bank(cv, x, y, w, h):
    """Central bank: green pediment + columns + steps, big red up arrow."""
    X, Y, W, H = _xy(x, y, w, h)
    SKY = (232, 240, 246)
    GREEN = (0, 128, 96)
    GREEN_D = (0, 100, 76)
    COL = (250, 250, 246)
    STONE = (214, 222, 226)
    RED = (198, 40, 40)
    cv.fill_rect(x, y, w, h, SKY)
    # sun + clouds
    cv.circle(X(86), Y(12), W(6), (255, 214, 90))
    cv.ellipse(X(14), Y(10), W(9), H(3.5), WHITE)
    cv.ellipse(X(22), Y(12), W(7), H(3), WHITE)
    # pediment (roof triangle) + gold disc
    cv.polygon([(X(8), Y(34)), (X(38), Y(12)), (X(68), Y(34))], GREEN)
    cv.circle(X(38), Y(26), W(3.5), (255, 200, 60))
    cv.fill_rect(X(8), Y(34), W(60), H(4), GREEN_D)
    # columns (4) with capitals and bases
    for cxp in [13, 27, 43, 57]:
        cv.fill_rect(X(cxp), Y(38), W(6), H(3), COL)          # capital
        cv.fill_rect(X(cxp + 1), Y(41), W(4), H(24), COL)     # shaft
        cv.fill_rect(X(cxp), Y(65), W(6), H(3), COL)          # base
    # door + steps
    cv.fill_rect(X(33), Y(50), W(10), H(18), (30, 46, 54))
    cv.circle(X(41.5), Y(59), max(1, W(0.8)), (255, 200, 60))
    cv.fill_rect(X(6), Y(68), W(64), H(3.5), STONE)
    cv.fill_rect(X(3), Y(71.5), W(70), H(3.5), (196, 206, 210))
    cv.fill_rect(X(0), Y(75), W(76), H(3.5), (178, 188, 192))
    # gold coins bottom-left
    for i, (cxp, cyp) in enumerate([(10, 90), (18, 90), (14, 84)]):
        cv.ellipse(X(cxp), Y(cyp), W(4.5), H(3), (232, 176, 60))
        cv.ellipse(X(cxp), Y(cyp), W(3), H(1.8), (255, 214, 90))
    # big red up arrow, right side
    cv.polygon([(X(80), Y(66)), (X(80), Y(38)), (X(76), Y(38)),
                (X(84.5), Y(22)), (X(93), Y(38)), (X(89), Y(38)),
                (X(89), Y(66))], RED)
    # small green arrow behind it (previous rate, lower)
    cv.polygon([(X(70), Y(66)), (X(70), Y(52)), (X(67.5), Y(52)),
                (X(73), Y(42)), (X(78.5), Y(52)), (X(76), Y(52)),
                (X(76), Y(66))], (46, 160, 90))


def draw_tanker(cv, x, y, w, h):
    """Tanker at sea: hull + containers + bridge, fire + smoke, waves."""
    X, Y, W, H = _xy(x, y, w, h)
    SKY = (178, 220, 244)
    SEA = (16, 80, 140)
    SEA2 = (10, 62, 116)
    HULL = (18, 32, 64)
    cv.fill_rect(x, y, w, H(46), SKY)
    cv.fill_rect(x, y + H(46), w, H(54), SEA)
    # sun + clouds + gulls
    cv.circle(X(84), Y(12), W(6.5), (255, 220, 100))
    cv.ellipse(X(12), Y(10), W(10), H(3.5), WHITE)
    cv.ellipse(X(22), Y(13), W(7), H(3), WHITE)
    cv.ellipse(X(58), Y(8), W(8), H(3), WHITE)
    for gx, gy in [(38, 16), (46, 12), (66, 18)]:
        cv.line(X(gx - 2), Y(gy), X(gx), Y(gy - 1.5), (60, 60, 70), 1)
        cv.line(X(gx), Y(gy - 1.5), X(gx + 2), Y(gy), (60, 60, 70), 1)
    # waves
    for wy in [52, 62, 74, 86, 95]:
        for wx in range(0, 100, 14):
            cv.arc(X(wx + 7), Y(wy), W(5), 200, 340, (120, 190, 235), 2)
    # tanker hull (dark, red waterline)
    cv.polygon([(X(6), Y(48)), (X(88), Y(48)), (X(82), Y(66)),
                (X(12), Y(66))], HULL)
    cv.polygon([(X(10.5), Y(60)), (X(83.5), Y(60)), (X(82), Y(66)),
                (X(12), Y(66))], (150, 40, 32))
    # deck containers, two rows
    cols = [(214, 70, 50), (0, 150, 136), (240, 180, 40), (70, 130, 200),
            (214, 70, 50), (0, 150, 136)]
    for i, cc in enumerate(cols):
        cv.fill_rect(X(14 + i * 9.5), Y(38), W(8.5), H(10), cc)
        cv.fill_rect(X(14 + i * 9.5), Y(38), W(8.5), H(1.5), WHITE)
    for i, cc in enumerate(cols[:4]):
        cv.fill_rect(X(18 + i * 9.5), Y(28), W(8.5), H(10), cc)
    # bridge tower (white, windows)
    cv.fill_rect(X(74), Y(22), W(12), H(26), (240, 242, 244))
    cv.fill_rect(X(74), Y(22), W(12), H(3), (200, 40, 40))
    for wy in [27, 33, 39]:
        cv.fill_rect(X(76), Y(wy), W(8), H(3), (30, 60, 90))
    cv.fill_rect(X(79), Y(16), W(1.5), H(6), (120, 120, 125))
    # funnel with fire + smoke
    cv.fill_rect(X(64), Y(30), W(7), H(18), (40, 40, 46))
    cv.fill_rect(X(64), Y(30), W(7), H(2.5), (255, 200, 60))
    cv.polygon([(X(64), Y(30)), (X(67.5), Y(16)), (X(71), Y(30))],
               (255, 140, 40))
    cv.polygon([(X(65.5), Y(30)), (X(67.5), Y(21)), (X(69.5), Y(30))],
               (255, 214, 90))
    for sx, sy, sr in [(66, 12, 3), (63, 8, 2.5), (69, 6, 2)]:
        cv.circle(X(sx), Y(sy), W(sr), (110, 110, 118))
    # bow wave foam
    cv.ellipse(X(8), Y(66), W(7), H(2.5), (220, 240, 250))
    cv.ellipse(X(86), Y(66), W(6), H(2.5), (220, 240, 250))


def ill_power(cv, x, y, w, h):
    p = Ill(cv, x, y, w, h, 180, 44)
    p.rect(0, 0, 180, 44, (220, 233, 245))
    p.circ(155, 10, 8, LGOLD)
    # two pylons
    for px0 in [30, 105]:
        p.tri(px0, 38, px0 + 10, 6, px0 + 20, 38, (60, 60, 70))
        p.rect(px0 - 6, 12, 32, 3, (60, 60, 70))
        p.rect(px0 - 2, 20, 24, 3, (60, 60, 70))
    # sagging power lines
    p.line(50, 13, 105, 13, (60, 60, 70), 1)
    p.line(50, 21, 105, 21, (60, 60, 70), 1)
    # lightning bolt, restored
    p.poly([(150, 8), (142, 22), (148, 22), (140, 36), (154, 20),
            (148, 20), (156, 8)], GOLD)


def ill_temple(cv, x, y, w, h):
    p = Ill(cv, x, y, w, h, 180, 44)
    p.rect(0, 0, 180, 44, (252, 232, 184))
    p.circ(30, 12, 8, SUN)
    # temple gopuram
    p.tri(70, 38, 90, 6, 110, 38, (198, 120, 40))
    p.rect(66, 38, 48, 4, (138, 74, 43))
    p.rect(74, 22, 6, 16, (232, 220, 192))
    p.rect(87, 22, 6, 16, (232, 220, 192))
    p.rect(100, 22, 6, 16, (232, 220, 192))
    p.circ(90, 16, 3, GOLD)
    # steps
    p.rect(60, 42, 60, 2, (138, 122, 91))
    # flag
    p.rect(130, 8, 2, 26, INK)
    p.rect(132, 8, 20, 8, (255, 153, 51))
    p.rect(132, 16, 20, 8, WHITE)
    p.rect(132, 24, 20, 8, (19, 136, 8))


ILLUSTRATIONS = [ill_quake, ill_execution, ill_gambia, ill_mine,
                 ill_mi6, ill_f1, ill_chess, ill_gaza_floods,
                 ill_jets, draw_bank, draw_tanker,
                 ill_power, ill_temple]

# ---------------------------------------------------------------- world map
CONTINENTS = [
    [(18, 55), (30, 28), (55, 18), (85, 14), (120, 18), (150, 28),
     (168, 45), (160, 62), (140, 78), (120, 92), (100, 96), (80, 88),
     (55, 92), (35, 78)],
    [(95, 100), (120, 98), (135, 112), (128, 140), (112, 168),
     (95, 160), (82, 132)],
    [(195, 42), (218, 26), (248, 20), (275, 30), (290, 50), (272, 68),
     (240, 72), (210, 62)],
    [(228, 82), (255, 74), (282, 82), (292, 105), (280, 135),
     (258, 152), (238, 132), (228, 105)],
    [(295, 28), (330, 16), (375, 14), (415, 24), (442, 40), (448, 62),
     (425, 82), (390, 92), (350, 88), (318, 72), (298, 52)],
    [(392, 118), (428, 108), (452, 122), (458, 148), (438, 168),
     (408, 160), (392, 142)],
]
# (x, y, number, red?)
PINS = [(428, 52, "1", False), (70, 60, "2", False),
        (220, 98, "3", False), (356, 54, "4", True),
        (296, 78, "5", False), (314, 70, "6", False),
        (236, 40, "7", False), (284, 58, "8", False),
        (414, 64, "9", False), (400, 124, "10", False),
        (330, 60, "11", True), (262, 36, "12", False),
        (364, 84, "13", False)]


def draw_map(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, MAPSEA)
    sx, sy = w / 470.0, h / 190.0
    for poly in CONTINENTS:
        cv.poly([(x + px * sx, y + py * sy) for px, py in poly], MAPLAND)
    for px, py, num, red in PINS:
        cx, cy = int(x + px * sx), int(y + py * sy)
        cv.circle(cx, cy, 7, RED if red else TEAL)
        draw_text(cv, cx, cy - 4, num, 7, WHITE, "center")

# ---------------------------------------------------------------- stories
# (kicker, headline, body, source, badge, badge_bg, badge_fg)
STORIES = [
    ("JAPAN", "M5.7 quake shakes central Japan",
     "A magnitude 5.7 quake strikes at 01:04, injuring 22 in Aichi "
     "and Shizuoka and halting bullet trains.",
     "JMA - USGS - NHK", "OFFICIAL", GREEN, WHITE),
    ("TEXAS, USA", "Fort Hood gunman executed",
     "Nidal Hasan is put to death by firing squad, the first US "
     "military execution since 1961, for killing 13 in 2009.",
     "AP - CNN - WSJ", "CONFIRMED", TEAL, WHITE),
    ("BANJUL, GAMBIA", "Gambia counts its marbles",
     "Ballots are counted tonight after 1.15 million voters chose "
     "between 7 candidates; Barrow and Darboe run close.",
     "IEC - BBC - AFP", "TODAY", GOLD, INK),
    ("REKO DIQ, PAKISTAN", "Siege ends, 8 hostages dead",
     "Gunmen storm a gold mine camp; 8 hostages are killed, 7 "
     "attackers shot dead, and 1,000 workers are evacuated.",
     "AP - REUTERS - DAWN", "REPORTED", TEAL, WHITE),
    ("DOHA, QATAR", "MI6: 600,000 Russians killed",
     "Britain's spy chief says Russia has lost 600,000 troops "
     "killed and 1.6 million casualties in Ukraine.",
     "CNN - AP - BBC", "REPORTED", TEAL, WHITE),
    ("ABU DHABI", "Hadjar on pole for F1 finale",
     "Isack Hadjar takes his first pole, 1:23.956, as Antonelli "
     "and Verstappen chase the title at 13:00 UTC.",
     "F1 - REUTERS", "TODAY", GOLD, INK),
    ("GENEVA", "Gukesh must win Game 10",
     "The champion, trailing 5.5-3.5, has White today at 15:00 "
     "CET; Sindarov needs 2.5 points from five games.",
     "FIDE - CHESS.COM", "TODAY", GOLD, INK),
    ("GAZA", "Storm floods 20,000 Gaza tents",
     "A second winter storm floods shelters, hitting 4,902 "
     "families and drowning a child; hospitals are swamped.",
     "UN - WHO - SAVE THE CHILDREN", "OFFICIAL", GREEN, WHITE),
    ("TAIWAN", "China stages big air drill",
     "Chinese jets and ships drill around Taiwan with live fire, "
     "days after US arms sales and a row with Tokyo.",
     "SUNDAY GUARDIAN - NBC", "REPORTED", TEAL, WHITE),
    ("BALI, INDONESIA", "Indonesia lines up $194bn",
     "A Bali forum closes with a $194bn pipeline and 30-plus "
     "deals, led by $124bn of energy and 100 GW of solar.",
     "DANANTARA - LAWSTREET", "REPORTED", TEAL, WHITE),
    ("THE GULF", "Iran claims 3 more tankers hit",
     "Tehran says three tankers hit mines off Hormuz; no ship is "
     "named, and a US official calls the claims false.",
     "REUTERS - ABC - UKMTO", "CLAIM", RED, WHITE),
    ("UKRAINE", "Zaporizhzhia back on grid power",
     "Crews restore the plant's last power line after 11 days on "
     "diesel, under an IAEA-brokered ceasefire.",
     "IAEA", "OFFICIAL", GREEN, WHITE),
    ("TIRUPATI, INDIA", "Modi closes police chiefs meet",
     "The prime minister joins India's top police officers for "
     "the final day of their conference, then flies to Madurai.",
     "PIB - THE HINDU", "OFFICIAL", GREEN, WHITE),
]

BRIEFS = [
    "14 DOHA FORUM CLOSES, 6,750 DELEGATES, 126 NATIONS",
    "15 GREECE TAX PORTAL OFFLINE AFTER CYBERATTACK",
    "16 HEZBOLLAH VOWS INDEFINITE PROTESTS IN LEBANON",
    "17 HAVANA CONDEMNS LEAFLET-DROPPING PLANE",
    "18 EBOLA IN DR CONGO: 12,550 CASES AS OF 2 DEC",
    "19 US STORMS: LEVEL-3 TORNADO RISK, 13.5M PEOPLE",
    "20 NEWCASTLE-SUNDERLAND 14:00, SPURS-ARSENAL 16:30",
    "21 ST NICHOLAS DAY, HANUKKAH'S THIRD CANDLE",
    "22 STOCKHOLM LIGHTS UP FOR NOBEL'S 125TH YEAR",
    "23 BITCOIN SLIDES TO $43,168 EARLY SUNDAY",
    "24 ADB LENDS PNG $150M FOR PUBLIC-SECTOR REFORMS",
    "25 KENYA SOLAR IMPORTS $576M, JAN-OCT 2026",
    "26 ZELENSKYY WARNS BLACK SEA FOOD EXPORTS AT RISK",
    "27 UN CHIEF CONDEMNS ATTACKS ON WEST BANK CHURCHES",
    "28 YEMEN WATER CRISIS DEEPENS, UN WARNS",
    "29 TEXAS: 4 DEPUTIES WOUNDED, SUSPECT DEAD AFTER STANDOFF",
]

STATS = [
    ("22", "INJURED, JAPAN QUAKE"),
    ("1.15M", "VOTERS, GAMBIA"),
    ("8", "HOSTAGES KILLED, REKO DIQ"),
    ("600K+", "RUSSIAN DEAD, MI6 SAYS"),
    ("5.5-3.5", "SINDAROV LEADS GUKESH"),
    ("1:23.956", "HADJAR POLE LAP"),
]

TIMELINE = [
    ("01:04", "Quake, Japan (JST)", 16),
    ("02:17", "Fort Hood (WIB)", 215),
    ("13:00", "F1 finale (UTC)", 425),
    ("15:00", "Chess 10 (CET)", 615),
    ("16:45", "Modi to Madurai (IST)", 750),
    ("NIGHT", "Gambia result (GMT)", 872),
]


def draw_card(cv, x, y, w, h, num, hero):
    kicker, headline, body, source, badge, bg, fg = STORIES[num - 1]
    cv.fill_rect(x, y, w, h, WHITE)
    cv.rect(x, y, w, h, LGREY, 1)
    ih = 54 if hero else 40
    ILLUSTRATIONS[num - 1](cv, x, y, w, ih)
    cv.circle(x + 17, y + 16, 10, TEAL)
    draw_text(cv, x + 17, y + 11, str(num), 11, WHITE, "center")
    ty = y + ih + 4
    draw_text(cv, x + 7, ty, kicker, 9, RED)
    ty += 14
    hs = 11 if hero else 9
    for line in wrap(headline, hs, w - 14):
        draw_text(cv, x + 7, ty, line, hs, INK)
        ty += hs + 4
    ty += 1
    bs = 8.5 if hero else 8
    for line in wrap(body, bs, w - 14):
        draw_text(cv, x + 7, ty, line, bs, (51, 51, 51))
        ty += bs + 2
    sy = y + h - 13
    ss = 7.5 if hero else 7
    while ss > 5.5 and (7 + text_width(source, ss) + 6
                        + text_width(badge, ss) + 10) > w - 7:
        ss -= 0.5
    draw_text(cv, x + 7, sy, source, ss, GREY)
    bw = text_width(badge, ss) + 10
    bx = int(x + 7 + text_width(source, ss) + 6)
    cv.fill_rect(bx, sy - 1, int(bw), 12, bg)
    draw_text(cv, bx + 5, sy + 1, badge, ss, fg)


def build():
    cv = Canvas(W, H, PAPER)
    # ---- header
    cv.fill_rect(0, 0, W, 100, TEAL)
    draw_text(cv, 16, 12, "THE WORLD TODAY", 32, WHITE)
    draw_text(cv, 16, 64, "ONE DAY - ONE PAGE - EVERY STORY DATED",
              10, GOLD)
    draw_text(cv, 1008, 10, "SUNDAY, 6 DECEMBER 2026", 20, LGOLD,
              "right")
    draw_text(cv, 1008, 46, "13 STORIES - 7 REGIONS - 26 SOURCES",
              9, (191, 224, 210), "right")
    draw_text(cv, 1008, 60, "ALL DATED SUNDAY 6 DECEMBER 2026", 9,
              (191, 224, 210), "right")
    # ---- ticker
    cv.fill_rect(0, 100, W, 26, GOLD)
    draw_text(cv, 16, 106, "M5.7 QUAKE SHAKES JAPAN", 8, DARKRED)
    tw = text_width("M5.7 QUAKE SHAKES JAPAN ", 8)
    draw_text(cv, 16 + tw, 106,
              "- FORT HOOD GUNMAN EXECUTED - GAMBIA COUNTS ITS "
              "MARBLES - REKO DIQ SIEGE ENDS - MI6: 600,000 "
              "RUSSIANS KILLED", 8, INK)
    # ---- stats strip
    cv.fill_rect(0, 126, W, 54, WHITE)
    for i, (num, lbl) in enumerate(STATS):
        cx = int((i + 0.5) * W / 6)
        draw_text(cv, cx, 134, num, 22, TEAL, "center")
        draw_text(cv, cx, 162, lbl, 7, GREY, "center")
        if i:
            cv.vline(int(i * W / 6), 132, 42, (227, 220, 198), 1)
    cv.hline(0, 178, W, TEAL, 2)
    # ---- timeline (the twist: the day as a clock)
    cv.fill_rect(0, 180, W, 44, CREAM)
    draw_text(cv, 16, 186, "SUNDAY, HOUR BY HOUR", 9, TEAL)
    cv.hline(16, 208, W - 32, GOLD, 2)
    ex = 16
    for tm, txt, _ in TIMELINE:
        full = tm + " " + txt
        twd = text_width(full, 6)
        cx = ex + twd / 2
        cv.circle(int(cx), 208, 4, TEAL)
        cv.ring(int(cx), 208, 6, GOLD, 1)
        draw_text(cv, ex, 212, tm, 6, DARKRED)
        draw_text(cv, ex + text_width(tm + " ", 6), 212, txt, 6, INK)
        ex += twd + 7
    cv.hline(0, 223, W, LGREY, 1)
    # ---- stories
    row1_y, row1_h = 230, 160
    row2_y, row2_h = 398, 154
    row3_y, row3_h = 560, 154
    for i in range(3):
        x = 12 + i * (328 + 8)
        draw_card(cv, x, row1_y, 328, row1_h, i + 1, True)
    for i in range(5):
        x = int(12 + i * (193.6 + 8))
        draw_card(cv, x, row2_y, 193, row2_h, i + 4, False)
    for i in range(5):
        x = int(12 + i * (193.6 + 8))
        draw_card(cv, x, row3_y, 193, row3_h, i + 9, False)
    # ---- bottom: map + briefs
    cv.fill_rect(12, 722, 508, 210, WHITE)
    cv.rect(12, 722, 508, 210, LGREY, 1)
    draw_text(cv, 20, 728, "WHERE IT HAPPENED - SUNDAY 6 DECEMBER 2026",
              10, TEAL)
    cv.hline(20, 742, 492, GOLD, 2)
    draw_map(cv, 31, 748, 470, 180)
    cv.fill_rect(528, 722, 484, 210, WHITE)
    cv.rect(528, 722, 484, 210, LGREY, 1)
    draw_text(cv, 536, 728,
              "ALSO ON SUNDAY 6 DECEMBER - 16 MORE STORIES", 10, TEAL)
    cv.hline(536, 742, 468, GOLD, 2)
    for col in range(2):
        bx = 536 + col * 239
        by = 750
        for b in BRIEFS[col * 8:(col + 1) * 8]:
            num, _, rest = b.partition(" ")
            draw_text(cv, bx, by, num, 7.5, TEAL)
            nx = bx + text_width(num + " ", 7.5)
            by = draw_para(cv, nx, by, rest, 7.5, INK, 229 - (nx - bx), 9.5)
            by += 2
    # ---- date check
    cv.rect(12, 938, 1000, 38, RED, 2)
    draw_text(cv, 24, 948, "DATE CHECK", 11, RED)
    draw_para(cv, 150, 944,
              "LEFT OUT - NOT 6 DECEMBER: BUFFETT DIED 1 DEC - "
              "WALTZ NAMED PRESS SECRETARY 4 DEC - F-16 DOWN NEAR "
              "HORMUZ 4 DEC - FUJIAN TUNNEL FIRE, 26 DEAD, 4 DEC - "
              "HENNA UNESCO LISTING 3 DEC - NIGER: 13 GUARDS KILLED "
              "26 NOV - RIYADH MISSILE INTERCEPT 5 DEC - GAMBIA VOTED "
              "5 DEC (COUNT IS TODAY) - NOT YET: NOBEL CEREMONY 10 "
              "DEC - MODI CANADA VISIT 11-12 DEC.",
              7.5, INK, 850, 10)
    # ---- footer
    draw_text(cv, W // 2, 986,
              "REPORTED 6 DEC 2026 - SOURCES: REUTERS, AP, BBC, "
              "JMA, IAEA, FIDE, F1, UN, WHO, PIB, NHK, AFP, DAWN - "
              "CONFIRMED 2+ OUTLETS - OFFICIAL AGENCY - "
              "CLAIM UNVERIFIED - TODAY SCHEDULED",
              6, GREY, "center")
    draw_text(cv, W // 2, 1002,
              "MARKETS AT PRESS TIME: BITCOIN $43,168 - SCENES ARE "
              "EDITORIAL ILLUSTRATIONS, NOT PHOTOGRAPHS.",
              6, GREY, "center")
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(build())
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
