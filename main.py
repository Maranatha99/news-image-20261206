"""THE WORLD TODAY, Sunday 6 December 2026: one page, one day.

A single 1024x1024 newspaper front page drawn entirely in code with
the Python standard library. Nothing is fetched, nothing is random,
nothing depends on the clock, so rendering twice gives the same
bytes. This file is a transcode of the earlier draft: the picture is
unchanged, but the code was rewritten — the stroke font is stored as
tuples now, the colours live in one table, and the drawing helpers
were renamed and reorganised.

The page: a teal masthead, a gold ticker, a strip of six big
numbers, an hour-by-hour timeline of the day, thirteen numbered
stories with a small flat illustration each, a world map with
numbered pins, sixteen more briefs, a DATE CHECK box naming the
stories left out because they did not happen on 6 December, and a
sources footer. Every story on the page happened on, or was first
reported on, Sunday 6 December 2026."""

import math, os, struct, zlib

PW, PH = 1024, 1024

_PALETTE = {
    "PAPER": (248, 244, 233), "INK": (28, 28, 28),
    "TEAL": (14, 59, 50), "GOLD": (201, 162, 39),
    "LGOLD": (242, 217, 140), "RED": (179, 38, 30),
    "DARKRED": (122, 20, 16), "GREY": (110, 106, 94),
    "LGREY": (221, 213, 192), "WHITE": (255, 255, 255),
    "BLACK": (16, 16, 16), "CREAM": (239, 233, 214),
    "GREEN": (46, 107, 52), "SKY": (220, 233, 245),
    "MAPSEA": (203, 223, 232), "MAPLAND": (233, 214, 170),
    "NAVY": (43, 58, 85), "SLATE": (91, 107, 140),
    "LSLATE": (122, 138, 168), "SUN": (232, 160, 32),
    "BROWN": (91, 74, 47), "OLIVE": (91, 107, 58),
    "DOLIVE": (63, 91, 42)}
for _name, _rgb in _PALETTE.items():
    globals()[_name] = _rgb


class Sheet:
    """A plain RGB pixel buffer with tiny drawing primitives."""

    def __init__(self, wide, tall, back):
        self.w = wide
        self.h = tall
        self.px = bytearray(wide * tall * 3)
        self.fill(0, 0, wide, tall, back)

    def put(self, x, y, c):
        if x >= 0 and x < self.w and y >= 0 and y < self.h:
            at = (y * self.w + x) * 3
            self.px[at], self.px[at + 1], self.px[at + 2] = c

    def fill(self, x, y, w, h, c):
        xa = max(0, int(x))
        ya = max(0, int(y))
        xb = min(self.w, int(x + w))
        yb = min(self.h, int(y + h))
        if xb <= xa or yb <= ya:
            return  # degenerate rectangle
        row = bytes(c) * (xb - xa)
        step = self.w * 3
        for yy in range(ya, yb):
            base = yy * step + xa * 3
            self.px[base:base + (xb - xa) * 3] = row

    def edge(self, x, y, w, h, c, t=1):
        self.fill(x, y, w, t, c)
        self.fill(x, y + h - t, w, t, c)
        self.fill(x, y, t, h, c)
        self.fill(x + w - t, y, t, h, c)

    def hbar(self, x, y, w, c, t=1):
        self.fill(x, y, w, t, c)

    def vbar(self, x, y, h, c, t=1):
        self.fill(x, y, t, h, c)

    def trace(self, x0, y0, x1, y1, c, t=1):
        dx, dy = x1 - x0, y1 - y0
        n = max(abs(dx), abs(dy), 1)
        for s in range(n + 1):
            self.fill(x0 + dx * s // n - t // 2,
                      y0 + dy * s // n - t // 2, t, t, c)

    def dash(self, x0, y0, x1, y1, c, t=1):
        # A thick segment: a t-by-t square centred on each step point.
        dx, dy = x1 - x0, y1 - y0
        n = max(abs(dx), abs(dy), 1)
        half = t // 2
        for s in range(n + 1):
            self.fill(x0 + dx * s // n - half,
                      y0 + dy * s // n - half, t, t, c)

    def blob(self, cx, cy, r, c):
        for row_off in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - row_off * row_off)))
            self.fill(cx - dx, cy + row_off, dx * 2 + 1, 1, c)

    def disc(self, cx, cy, r, c):  # a filled disc
        for row_off in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - row_off * row_off)))
            self.fill(cx - dx, cy + row_off, dx * 2 + 1, 1, c)

    def halo(self, cx, cy, r, c, t=1):
        for deg in range(360):
            rad = math.radians(deg)
            self.fill(int(cx + r * math.cos(rad)) - t // 2,
                      int(cy + r * math.sin(rad)) - t // 2, t, t, c)

    def fillpoly(self, pts, c):
        if len(pts) <= 2:
            return  # need at least three corners
        corners = [(int(px), int(py)) for px, py in pts]
        ys = [p[1] for p in corners]
        top = max(0, min(ys))
        bot = min(self.h - 1, max(ys))
        count = len(corners)
        for y in range(top, bot + 1):
            xs = list()
            for i in range(count):
                x0, yy0 = corners[i]
                x1, yy1 = corners[(i + 1) % count]
                if yy1 != yy0 and min(yy0, yy1) <= y < max(yy0, yy1):
                    hit = x0 + (y - yy0) * (x1 - x0) / (yy1 - yy0)
                    xs.append(hit)
            xs = sorted(xs)
            for k in range(len(xs) // 2):
                j = 2 * k
                self.fill(int(xs[j]), y, int(xs[j + 1]) - int(xs[j]) + 1, 1, c)

    def wedge(self, x0, y0, x1, y1, x2, y2, c):
        self.fillpoly([(x0, y0), (x1, y1), (x2, y2)], c)

    def oval(self, cx, cy, rx, ry, c):
        if not (rx > 0 and ry > 0):
            return  # no area to draw
        for yy in range(-int(ry), int(ry) + 1):
            dx = int(rx * math.sqrt(max(0.0, 1.0 - (yy * yy) / (ry * ry))))
            self.fill(int(cx) - dx, int(cy) + yy, dx * 2 + 1, 1, c)

    def sweep(self, cx, cy, r, a0, a1, c, t=1):
        ang = a0
        while ang <= a1:
            rad = math.radians(ang)
            self.fill(int(cx + r * math.cos(rad)) - t // 2,
                      int(cy + r * math.sin(rad)) - t // 2, t, t, c)
            ang += 2

def _pct(x, y, w, h):
    """Return four helpers mapping 0-100 box coords onto a rect."""
    def gx(v):
        return int(round(x + (v * w) / 100.0))

    def gy(v):
        return int(round(y + (v * h) / 100.0))

    def gw(v):
        return int(round((v * w) / 100.0))

    def gh(v):
        return int(round((v * h) / 100.0))

    return gx, gy, gw, gh


def png_bytes(sheet):
    raw = bytearray(0)
    step = sheet.w * 3
    for y in range(sheet.h):
        raw += b"\x00"
        raw += sheet.px[y * step:(y + 1) * step]
    blob = zlib.compress(bytes(raw), 6)

    def _chunk(tag, data):
        head = struct.pack(">I", len(data)) + tag + data
        head += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return head

    ihdr = struct.pack(">IIBBBBB", sheet.w, sheet.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", blob) + _chunk(b"IEND", b""))


# The all-caps stroke font, stored as tuples of strokes: each glyph is
# a tuple of strokes, each stroke a tuple of (x, y) points on a 4x6
# grid, advance 6 (4 for the thin set). Same shapes as the earlier
# draft, only the encoding changed.
GLYPHS = {
    'A': (((0, 6), (2, 0), (4, 6)), ((1, 4), (3, 4))),
    'B': (((0, 0), (0, 6)), ((0, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3)), ((0, 3), (3, 3), (4, 4), (4, 5), (3, 6), (0, 6))),
    'C': (((4, 1), (3, 0), (1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5)),),
    'D': (((0, 0), (0, 6)), ((0, 0), (3, 0), (4, 1), (4, 5), (3, 6), (0, 6))),
    'E': (((0, 0), (0, 6)), ((0, 0), (4, 0)), ((0, 3), (3, 3)), ((0, 6), (4, 6))),
    'F': (((0, 0), (0, 6)), ((0, 0), (4, 0)), ((0, 3), (3, 3))),
    'G': (((4, 1), (3, 0), (1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 3)), ((3, 3), (4, 3))),
    'H': (((0, 0), (0, 6)), ((4, 0), (4, 6)), ((0, 3), (4, 3))),
    'I': (((2, 0), (2, 6)), ((0, 0), (4, 0)), ((0, 6), (4, 6))),
    'J': (((1, 0), (4, 0)), ((4, 0), (4, 5), (3, 6), (1, 6), (0, 5))),
    'K': (((0, 0), (0, 6)), ((4, 0), (0, 3)), ((1, 3), (4, 6))),
    'L': (((0, 0), (0, 6)), ((0, 6), (4, 6))),
    'M': (((0, 6), (0, 0), (2, 3), (4, 0), (4, 6)),),
    'N': (((0, 6), (0, 0), (4, 6), (4, 0)),),
    'O': (((1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0)),),
    'P': (((0, 0), (0, 6)), ((0, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3))),
    'Q': (((1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0)), ((3, 4), (4, 6))),
    'R': (((0, 0), (0, 6)), ((0, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3)), ((2, 3), (4, 6))),
    'S': (((4, 1), (3, 0), (1, 0), (0, 1), (0, 2), (1, 3), (3, 3), (4, 4), (4, 5), (3, 6), (1, 6), (0, 5)),),
    'T': (((0, 0), (4, 0)), ((2, 0), (2, 6))),
    'U': (((0, 0), (0, 5), (1, 6), (3, 6), (4, 5), (4, 0)),),
    'V': (((0, 0), (2, 6), (4, 0)),),
    'W': (((0, 0), (1, 6), (2, 3), (3, 6), (4, 0)),),
    'X': (((0, 0), (4, 6)), ((4, 0), (0, 6))),
    'Y': (((0, 0), (2, 3), (4, 0)), ((2, 3), (2, 6))),
    'Z': (((0, 0), (4, 0), (0, 6), (4, 6)),),
    '0': (((1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0)),),
    '1': (((1, 1), (2, 0), (2, 6)), ((0, 6), (4, 6))),
    '2': (((0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (0, 6), (4, 6)),),
    '3': (((0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (3, 3)), ((3, 3), (4, 4), (4, 5), (3, 6), (1, 6), (0, 5))),
    '4': (((0, 0), (0, 3), (4, 3)), ((3, 0), (3, 6))),
    '5': (((4, 0), (0, 0), (0, 3), (3, 3), (4, 4), (4, 5), (3, 6), (1, 6), (0, 5)),),
    '6': (((4, 1), (3, 0), (1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)),),
    '7': (((0, 0), (4, 0), (2, 6)),),
    '8': (((1, 0), (3, 0), (4, 1), (4, 2), (3, 3), (1, 3), (0, 2), (0, 1), (1, 0)), ((1, 3), (3, 3), (4, 4), (4, 5), (3, 6), (1, 6), (0, 5), (0, 4), (1, 3))),
    '9': (((1, 0), (3, 0), (4, 1), (4, 3), (3, 4), (1, 4), (0, 3), (0, 1), (1, 0)), ((4, 2), (4, 6))),
    ' ': (),
    '.': (((2, 6), (2, 6)),),
    ',': (((2, 6), (1, 7)),),
    ':': (((2, 2), (2, 2)), ((2, 5), (2, 5))),
    ';': (((2, 2), (2, 2)), ((2, 5), (2, 6), (1, 7))),
    '!': (((2, 0), (2, 4)), ((2, 6), (2, 6))),
    '?': (((1, 1), (2, 0), (3, 0), (4, 1), (4, 2), (3, 3), (2, 3)), ((2, 5), (2, 5))),
    '-': (((0, 3), (4, 3)),),
    '(': (((3, 0), (2, 1), (1, 3), (2, 5), (3, 6)),),
    ')': (((1, 0), (2, 1), (3, 3), (2, 5), (1, 6)),),
    '/': (((4, 6), (0, 0)),),
    '&': (((4, 6), (0, 2), (1, 0), (3, 0), (4, 1), (3, 3), (0, 6), (4, 6)),),
    '%': (((4, 6), (0, 0)), ((1, 1), (1, 1)), ((3, 5), (3, 5))),
    '"': (((1, 0), (1, 2)), ((3, 0), (3, 2))),
    "'": (((2, 0), (1, 2)),),
    '$': (((2, 0), (2, 7)), ((4, 1), (3, 0), (1, 0), (0, 1), (0, 2), (1, 3), (3, 3), (4, 4), (4, 5), (3, 6), (1, 6), (0, 5))),
    '+': (((0, 3), (4, 3)), ((2, 1), (2, 5))),
    '=': (((0, 2), (4, 2)), ((0, 4), (4, 4))),
    '*': (((2, 0), (2, 6)), ((0, 2), (4, 4)), ((4, 2), (0, 4))),
    '#': (((1, 0), (1, 6)), ((3, 0), (3, 6)), ((0, 2), (4, 2)), ((0, 4), (4, 4))),
    '€': (((4, 1), (3, 0), (1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5)), ((0, 2), (3, 2)), ((0, 4), (3, 4))),
    '°': (((1, 0), (3, 0), (4, 1), (3, 2), (1, 2), (0, 1), (1, 0)),),
    '–': (((0, 3), (4, 3)),),
    '—': (((0, 3), (4, 3)),),
    '·': (((2, 3), (2, 3)),),
    '’': (((2, 0), (1, 2)),)}

_THIN = frozenset("I.,:;'\"()/-·–—° ")


def advance(ch):
    if ch in _THIN:
        return 4
    return 6


def pen(u):
    for lim, wdt in ((2, 1), (3.5, 2), (5, 3)):
        if u <= lim:
            return wdt
    return 4  # the widest pen


def measure(s, size):
    s = str.upper(s)
    if len(s) == 0:
        return 0  # nothing to measure
    total = 0
    for ch in list(s):
        total += advance(ch)
    unit = size / 6
    span = total - 1
    return int(round(span * unit))


def glyph(sheet, x, y, ch, unit, color):
    strokes = GLYPHS.get(ch, GLYPHS[" "])
    t = pen(unit)
    for stroke in strokes:
        if len(stroke) < 2:
            px = x + int(round(stroke[0][0] * unit))
            py = y + int(round(stroke[0][1] * unit))
            sheet.disc(px, py, max(1, t // 2), color)
        for i in range(len(stroke) - 1):
            x0 = x + int(round(stroke[i][0] * unit))
            y0 = y + int(round(stroke[i][1] * unit))
            x1 = x + int(round(stroke[i + 1][0] * unit))
            y1 = y + int(round(stroke[i + 1][1] * unit))
            sheet.dash(x0, y0, x1, y1, color, t)


def write(sheet, x, y, s, size, color, align="left"):
    """Draw a line of text; y is the top of the cap height."""
    s = s.upper()  # the glyphs are capitals only
    unit = size / 6
    w = measure(s, size)
    if align == "right":
        x -= w
    elif align == "center":
        x -= w // 2
    x = int(round(x))  # snap to whole pixels
    y = int(round(y))  # snap to whole pixels
    cx = int(x)
    for ch in list(s):
        glyph(sheet, cx, y, ch, unit, color)
        cx += int(round(advance(ch) * unit))


def fold(s, size, maxw):
    """Greedy word wrap; returns the lines that fit inside maxw."""
    words = s.split(" ")  # split on plain spaces
    lines = list()
    cur = str()
    for wd in list(words):
        trial = cur + " " + wd if cur else wd
        if measure(trial, size) > maxw and cur:
            lines = lines + [cur]
            cur = wd  # start a fresh line
        else:  # it still fits, keep growing the line
            cur = trial  # append the word here
    if cur: lines.append(cur)
    return lines  # the wrapped lines


def para(sheet, x, y, s, size, color, maxw, leading):
    """Draw a wrapped paragraph; returns the y just past the last line."""
    lines = fold(s, size, maxw)
    for i in range(len(lines)):
        write(sheet, x, y + i * leading, lines[i], size, color)
    return y + len(lines) * leading

class Frame:
    """A scaled drawing helper inside one illustration rectangle."""

    def __init__(self, sheet, x, y, w, h, bw, bh):
        self.cv = sheet
        self.x = x  # left edge
        self.y = y  # top edge
        self.kx = w / bw
        self.ky = h / bh

    def px(self, v):
        return self.x + v * self.kx

    def py(self, v):
        return self.y + v * self.ky

    def fill(self, x0, y0, w0, h0, c):
        self.cv.fill(self.px(x0), self.py(y0),
                     max(1, w0 * self.kx), max(1, h0 * self.ky), c)

    def spot(self, cx, cy, r, c):
        self.cv.disc(int(self.px(cx)), int(self.py(cy)),
                     max(1, int(r * self.kx)), c)

    def wedge(self, x0, y0, x1, y1, x2, y2, c):
        self.cv.wedge(self.px(x0), self.py(y0), self.px(x1),
                      self.py(y1), self.px(x2), self.py(y2), c)

    def rule(self, x0, y0, x1, y1, c, t=1):
        self.cv.trace(int(self.px(x0)), int(self.py(y0)),
                      int(self.px(x1)), int(self.py(y1)), c, t)

    def shape(self, pts, c):
        self.cv.fillpoly([(self.px(px), self.py(py)) for px, py in pts], c)

    def label(self, x, y, s, size, color, align="left"):
        write(self.cv, self.px(x), self.py(y), s, int(size * self.ky),
              color, align)


def ill_quake(sheet, x, y, w, h):
    p = Frame(sheet, x, y, w, h, 300, 58)
    p.fill(0, 0, 300, 58, NAVY)
    p.fill(20, 24, 34, 34, SLATE)
    p.fill(60, 16, 30, 42, LSLATE)
    p.fill(96, 28, 26, 30, SLATE)
    p.fill(200, 22, 40, 36, SLATE)
    p.fill(250, 30, 30, 28, LSLATE)
    p.fill(60, 22, 6, 6, LGOLD)
    p.fill(72, 22, 6, 6, LGOLD)
    p.fill(60, 34, 6, 6, LGOLD)
    p.fill(20, 32, 6, 6, LGOLD)
    p.fill(210, 28, 6, 6, LGOLD)
    # rings around the epicentre, then the red centre dot
    sheet.halo(int(p.px(150)), int(p.py(30)), 8, GOLD, 2)
    sheet.halo(int(p.px(150)), int(p.py(30)), 14, GOLD, 1)
    sheet.halo(int(p.px(150)), int(p.py(30)), 20, LGOLD, 1)
    p.spot(150, 30, 4, RED)
    # a crack along the ground
    p.rule(120, 52, 150, 46, RED, 2)
    p.rule(150, 46, 180, 52, RED, 2)


def ill_execution(sheet, x, y, w, h):
    p = Frame(sheet, x, y, w, h, 300, 58)
    p.fill(0, 0, 300, 58, (232, 224, 208))
    # stars and stripes on the left
    for i in range(0, 7):
        p.fill(18, 8 + i * 5, 120, 5, RED if i % 2 == 0 else WHITE)
    p.fill(18, 8, 48, 20, NAVY)
    for i in range(0, 3):
        for j in range(0, 4):
            p.spot(26 + j * 12, 14 + i * 6, 1, WHITE)
    # courthouse columns on the right
    p.fill(170, 8, 110, 6, (138, 122, 91))
    for i in range(0, 4):
        p.fill(178 + i * 26, 14, 12, 30, (138, 122, 91))
    p.fill(170, 44, 110, 6, (138, 122, 91))
    p.fill(150, 50, 140, 4, (91, 74, 47))


def ill_gambia(sheet, x, y, w, h):
    p = Frame(sheet, x, y, w, h, 300, 58)
    p.fill(0, 0, 300, 58, (36, 107, 52))
    # the marble drum, left of centre
    p.spot(70, 30, 20, (232, 220, 192))
    sheet.halo(int(p.px(70)), int(p.py(30)), 20, (232, 220, 192), 2)
    p.spot(62, 24, 6, RED)
    p.spot(78, 24, 6, GOLD)
    p.spot(70, 38, 6, WHITE)
    p.spot(58, 36, 5, (46, 107, 138))
    p.spot(82, 36, 5, (232, 160, 32))
    # the ballot box, right
    p.fill(150, 24, 110, 30, (232, 220, 192))
    p.fill(150, 24, 110, 8, GOLD)
    p.fill(196, 12, 18, 12, WHITE)
    p.rule(196, 12, 214, 24, INK, 2)
    p.label(205, 36, "VOTE", 12, INK, "center")
    # a small sun in the corner
    p.spot(275, 12, 8, LGOLD)


def ill_mine(sheet, x, y, w, h):
    p = Frame(sheet, x, y, w, h, 180, 44)
    p.fill(0, 0, 180, 44, (245, 230, 200))
    p.wedge(0, 34, 40, 8, 80, 34, (138, 122, 91))
    p.wedge(60, 34, 110, 4, 160, 34, (160, 140, 100))
    # the terraced open pit
    p.fill(120, 30, 60, 14, (91, 74, 47))
    p.fill(128, 34, 44, 4, (160, 140, 100))
    p.fill(136, 38, 28, 4, (138, 122, 91))
    # the haul truck
    p.fill(20, 32, 40, 8, GOLD)
    p.fill(52, 26, 14, 14, GOLD)
    p.spot(30, 40, 3, BLACK)
    p.spot(46, 40, 3, BLACK)
    p.spot(60, 40, 3, BLACK)


def ill_mi6(sheet, x, y, w, h):
    p = Frame(sheet, x, y, w, h, 180, 44)
    p.fill(0, 0, 180, 44, NAVY)
    p.fill(20, 26, 18, 14, SLATE)
    p.fill(48, 18, 18, 22, LSLATE)
    p.fill(76, 8, 18, 32, RED)
    p.label(112, 12, "600K+", 14, WHITE)
    p.label(112, 28, "KILLED", 8, LGOLD)


def ill_f1(sheet, x, y, w, h):
    p = Frame(sheet, x, y, w, h, 180, 44)
    p.fill(0, 0, 180, 44, (232, 240, 246))
    p.fill(0, 36, 180, 8, (60, 60, 66))
    p.fill(0, 36, 180, 2, WHITE)
    # speed lines behind the car
    for ly in (8, 14, 20):
        p.rule(8, ly, 40, ly, SLATE, 1)
    # the car itself
    p.fill(70, 24, 70, 10, RED)
    p.wedge(110, 24, 140, 24, 140, 34, RED)
    p.fill(86, 18, 30, 8, DARKRED)
    p.fill(60, 16, 8, 12, RED)
    p.spot(84, 36, 6, BLACK)
    p.spot(126, 36, 6, BLACK)
    p.spot(84, 36, 2, WHITE)
    p.spot(126, 36, 2, WHITE)
    p.label(155, 10, "1:23", 10, TEAL)


def ill_chess(sheet, x, y, w, h):
    p = Frame(sheet, x, y, w, h, 180, 44)
    p.fill(0, 0, 180, 44, (237, 228, 240))
    p.fill(15, 6, 16, 16, WHITE)
    p.fill(31, 6, 16, 16, BLACK)
    p.fill(15, 22, 16, 16, BLACK)
    p.fill(31, 22, 16, 16, WHITE)
    sheet.edge(int(p.px(15)), int(p.py(6)), int(32 * p.kx), int(32 * p.ky),
               BLACK, 1)
    p.label(58, 12, "5.5-3.5", 12, TEAL)
    p.label(125, 10, "GAME 10", 9, INK)
    p.label(125, 22, "TODAY", 9, INK)

def ill_gaza_floods(sheet, x, y, w, h):
    p = Frame(sheet, x, y, w, h, 180, 44)
    p.fill(0, 0, 180, 44, (157, 184, 201))
    p.wedge(40, 34, 70, 14, 100, 34, (232, 220, 192))
    p.wedge(105, 34, 130, 18, 155, 34, (216, 201, 168))
    p.fill(0, 34, 180, 10, (46, 107, 138))
    for i in range(0, 9):
        p.rule(10 + i * 20, 38, 20 + i * 20, 38, WHITE, 1)


def ill_jets(sheet, x, y, w, h):
    p = Frame(sheet, x, y, w, h, 180, 44)
    p.fill(0, 0, 180, 44, (196, 228, 244))
    p.spot(155, 10, 8, LGOLD)
    # three jets in formation, shrinking as they go
    for jx, jy, s in ((40, 16, 1.0), (80, 24, 0.85), (120, 14, 0.7)):
        p.wedge(jx, jy, jx + int(26 * s), jy + int(6 * s),
                jx, jy + int(12 * s), (60, 60, 70))
        p.wedge(jx + int(8 * s), jy + int(4 * s), jx + int(14 * s),
                jy - int(6 * s), jx + int(18 * s), jy + int(4 * s),
                (60, 60, 70))
    p.fill(0, 36, 180, 8, (46, 107, 138))
    for i in range(0, 9):
        p.rule(8 + i * 20, 40, 16 + i * 20, 40, WHITE, 1)


def draw_bank(sheet, x, y, w, h):
    """A central bank: green pediment, columns and steps, big red up arrow."""
    gx, gy, gw, gh = _pct(x, y, w, h)
    SKY2 = (232, 240, 246)
    GRN = (0, 128, 96)
    GRN_D = (0, 100, 76)
    COL = (250, 250, 246)  # column white
    STONE = (214, 222, 226)  # step stone
    RED2 = (198, 40, 40)
    sheet.fill(x, y, w, h, SKY2)
    # the sun and a couple of clouds
    sheet.disc(gx(86), gy(12), gw(6), (255, 214, 90))
    sheet.oval(gx(14), gy(10), gw(9), gh(3.5), WHITE)
    sheet.oval(gx(22), gy(12), gw(7), gh(3), WHITE)
    # roof triangle with a gold disc
    sheet.fillpoly([(gx(8), gy(34)), (gx(38), gy(12)), (gx(68), gy(34))], GRN)
    sheet.disc(gx(38), gy(26), gw(3.5), (255, 200, 60))
    sheet.fill(gx(8), gy(34), gw(60), gh(4), GRN_D)
    # four columns, capital / shaft / base each
    for cxp in (13, 27, 43, 57):
        sheet.fill(gx(cxp), gy(38), gw(6), gh(3), COL)
        sheet.fill(gx(cxp + 1), gy(41), gw(4), gh(24), COL)
        sheet.fill(gx(cxp), gy(65), gw(6), gh(3), COL)
    # the door and the steps below it
    sheet.fill(gx(33), gy(50), gw(10), gh(18), (30, 46, 54))
    sheet.disc(gx(41.5), gy(59), max(1, gw(0.8)), (255, 200, 60))
    sheet.fill(gx(6), gy(68), gw(64), gh(3.5), STONE)
    sheet.fill(gx(3), gy(71.5), gw(70), gh(3.5), (196, 206, 210))
    sheet.fill(gx(0), gy(75), gw(76), gh(3.5), (178, 188, 192))
    # three gold coins, bottom left
    for i, (cxp, cyp) in enumerate(((10, 90), (18, 90), (14, 84))):
        sheet.oval(gx(cxp), gy(cyp), gw(4.5), gh(3), (232, 176, 60))
        sheet.oval(gx(cxp), gy(cyp), gw(3), gh(1.8), (255, 214, 90))
    # the big red up arrow on the right
    sheet.fillpoly([(gx(80), gy(66)), (gx(80), gy(38)), (gx(76), gy(38)),
                    (gx(84.5), gy(22)), (gx(93), gy(38)), (gx(89), gy(38)),
                    (gx(89), gy(66))], RED2)
    # the smaller green arrow behind it, lower than the red one
    sheet.fillpoly([(gx(70), gy(66)), (gx(70), gy(52)), (gx(67.5), gy(52)),
                    (gx(73), gy(42)), (gx(78.5), gy(52)), (gx(76), gy(52)),
                    (gx(76), gy(66))], (46, 160, 90))


def draw_tanker(sheet, x, y, w, h):
    """A tanker at sea: hull, containers and bridge, fire and smoke."""
    gx, gy, gw, gh = _pct(x, y, w, h)
    SKY2 = (178, 220, 244)
    SEA2 = (16, 80, 140)
    HULL2 = (18, 32, 64)
    sheet.fill(x, y, w, gh(46), SKY2)
    sheet.fill(x, y + gh(46), w, gh(54), SEA2)
    # sun, clouds and gulls
    sheet.disc(gx(84), gy(12), gw(6.5), (255, 220, 100))
    sheet.oval(gx(12), gy(10), gw(10), gh(3.5), WHITE)
    sheet.oval(gx(22), gy(13), gw(7), gh(3), WHITE)
    sheet.oval(gx(58), gy(8), gw(8), gh(3), WHITE)
    for gx_, gy_ in ((38, 16), (46, 12), (66, 18)):
        sheet.trace(gx(gx_ - 2), gy(gy_), gx(gx_), gy(gy_ - 1.5), (60, 60, 70), 1)
        sheet.trace(gx(gx_), gy(gy_ - 1.5), gx(gx_ + 2), gy(gy_), (60, 60, 70), 1)
    # the waves
    for wy in (52, 62, 74, 86, 95):
        for wx in range(0, 100, 14):  # one crest every 14 units
            sheet.sweep(gx(wx + 7), gy(wy), gw(5), 200, 340, (120, 190, 235), 2)
    # the dark hull with its red waterline
    sheet.fillpoly([(gx(6), gy(48)), (gx(88), gy(48)), (gx(82), gy(66)),
                    (gx(12), gy(66))], HULL2)
    sheet.fillpoly([(gx(10.5), gy(60)), (gx(83.5), gy(60)), (gx(82), gy(66)),
                    (gx(12), gy(66))], (150, 40, 32))
    # containers in two rows on the deck
    cols = ((214, 70, 50), (0, 150, 136), (240, 180, 40), (70, 130, 200),
            (214, 70, 50), (0, 150, 136))
    for i in range(len(cols)):
        cc = cols[i]
        sheet.fill(gx(14 + i * 9.5), gy(38), gw(8.5), gh(10), cc)
        sheet.fill(gx(14 + i * 9.5), gy(38), gw(8.5), gh(1.5), WHITE)
    for i in range(len(cols[:4])):
        cc = cols[i]
        sheet.fill(gx(18 + i * 9.5), gy(28), gw(8.5), gh(10), cc)
    # the white bridge tower with its windows
    sheet.fill(gx(74), gy(22), gw(12), gh(26), (240, 242, 244))
    sheet.fill(gx(74), gy(22), gw(12), gh(3), (200, 40, 40))
    for wy in (27, 33, 39):
        sheet.fill(gx(76), gy(wy), gw(8), gh(3), (30, 60, 90))
    sheet.fill(gx(79), gy(16), gw(1.5), gh(6), (120, 120, 125))
    # the funnel with fire and smoke
    sheet.fill(gx(64), gy(30), gw(7), gh(18), (40, 40, 46))
    sheet.fill(gx(64), gy(30), gw(7), gh(2.5), (255, 200, 60))
    sheet.fillpoly([(gx(64), gy(30)), (gx(67.5), gy(16)), (gx(71), gy(30))],
                   (255, 140, 40))
    sheet.fillpoly([(gx(65.5), gy(30)), (gx(67.5), gy(21)), (gx(69.5), gy(30))],
                   (255, 214, 90))
    for sx, sy, sr in ((66, 12, 3), (63, 8, 2.5), (69, 6, 2)):
        sheet.disc(gx(sx), gy(sy), gw(sr), (110, 110, 118))
    # foam at the bow and stern
    sheet.oval(gx(8), gy(66), gw(7), gh(2.5), (220, 240, 250))
    sheet.oval(gx(86), gy(66), gw(6), gh(2.5), (220, 240, 250))


def ill_power(sheet, x, y, w, h):
    p = Frame(sheet, x, y, w, h, 180, 44)
    p.fill(0, 0, 180, 44, (220, 233, 245))
    p.spot(155, 10, 8, LGOLD)
    # two electricity pylons
    for px0 in (30, 105):
        p.wedge(px0, 38, px0 + 10, 6, px0 + 20, 38, (60, 60, 70))
        p.fill(px0 - 6, 12, 32, 3, (60, 60, 70))
        p.fill(px0 - 2, 20, 24, 3, (60, 60, 70))
    # the power lines between them
    p.rule(50, 13, 105, 13, (60, 60, 70), 1)
    p.rule(50, 21, 105, 21, (60, 60, 70), 1)
    # a gold lightning bolt, restored
    p.shape([(150, 8), (142, 22), (148, 22), (140, 36), (154, 20),
             (148, 20), (156, 8)], GOLD)


def ill_temple(sheet, x, y, w, h):
    p = Frame(sheet, x, y, w, h, 180, 44)
    p.fill(0, 0, 180, 44, (252, 232, 184))
    p.spot(30, 12, 8, SUN)
    # the temple gopuram
    p.wedge(70, 38, 90, 6, 110, 38, (198, 120, 40))
    p.fill(66, 38, 48, 4, (138, 74, 43))
    p.fill(74, 22, 6, 16, (232, 220, 192))
    p.fill(87, 22, 6, 16, (232, 220, 192))
    p.fill(100, 22, 6, 16, (232, 220, 192))
    p.spot(90, 16, 3, GOLD)
    # the steps at the foot
    p.fill(60, 42, 60, 2, (138, 122, 91))
    # the flag beside it
    p.fill(130, 8, 2, 26, INK)
    p.fill(132, 8, 20, 8, (255, 153, 51))
    p.fill(132, 16, 20, 8, WHITE)
    p.fill(132, 24, 20, 8, (19, 136, 8))


ILLUSTRATIONS = [ill_quake, ill_execution, ill_gambia, ill_mine, ill_mi6, ill_f1, ill_chess, ill_gaza_floods, ill_jets, draw_bank, draw_tanker, ill_power, ill_temple]

# The world map, drawn as six flat polygons on a 470 by 190 grid.
CONTINENTS = [  # six landmasses on a 470 by 190 grid
    [(18, 55), (30, 28), (55, 18), (85, 14), (120, 18),
     (150, 28), (168, 45), (160, 62), (140, 78), (120, 92),
     (100, 96), (80, 88), (55, 92), (35, 78)],
    [(95, 100), (120, 98), (135, 112), (128, 140),
     (112, 168), (95, 160), (82, 132)],
    [(195, 42), (218, 26), (248, 20), (275, 30),
     (290, 50), (272, 68), (240, 72), (210, 62)],
    [(228, 82), (255, 74), (282, 82), (292, 105),
     (280, 135), (258, 152), (238, 132), (228, 105)],
    [(295, 28), (330, 16), (375, 14), (415, 24),
     (442, 40), (448, 62), (425, 82), (390, 92),
     (350, 88), (318, 72), (298, 52)],
    [(392, 118), (428, 108), (452, 122), (458, 148),
     (438, 168), (408, 160), (392, 142)],
]  # end of the continents
# Each pin: map x, map y, story number, and whether it is red.
PINS = [{"x": 428, "y": 52, "n": "1", "hot": False},
        {"x": 70, "y": 60, "n": "2", "hot": False},
        {"x": 220, "y": 98, "n": "3", "hot": False},
        {"x": 356, "y": 54, "n": "4", "hot": True},
        {"x": 296, "y": 78, "n": "5", "hot": False},
        {"x": 314, "y": 70, "n": "6", "hot": False},
        {"x": 236, "y": 40, "n": "7", "hot": False},
        {"x": 284, "y": 58, "n": "8", "hot": False},
        {"x": 414, "y": 64, "n": "9", "hot": False},
        {"x": 400, "y": 124, "n": "10", "hot": False},
        {"x": 330, "y": 60, "n": "11", "hot": True},
        {"x": 262, "y": 36, "n": "12", "hot": False},
        {"x": 364, "y": 84, "n": "13", "hot": False}]


def draw_map(sheet, x, y, w, h):
    sheet.fill(x, y, w, h, MAPSEA)
    kx, ky = w / 470, h / 190
    for poly in list(CONTINENTS):
        sheet.fillpoly([(x + px * kx, y + py * ky) for px, py in poly],
                       MAPLAND)
    for pin in list(PINS):
        cx = int(x + pin["x"] * kx)
        cy = int(y + pin["y"] * ky)
        sheet.disc(cx, cy, 7, RED if pin["hot"] else TEAL)
        write(sheet, cx, cy - 4, pin["n"], 7, WHITE, "center")

# The thirteen stories: kicker, headline, body, sources, badge.
STORIES = [  # thirteen stories, in page order
    {"tag": "JAPAN", "head": "M5.7 quake shakes central Japan",
     "body": "A magnitude 5.7 quake strikes at 01:04, injuring 22 "
             "in Aichi and Shizuoka and halting bullet trains.",
     "src": "JMA - USGS - NHK", "mark": "OFFICIAL",
     "mbg": GREEN, "mfg": WHITE},
    {"tag": "TEXAS, USA", "head": "Fort Hood gunman executed",
     "body": "Nidal Hasan is put to death by firing squad, the "
             "first US military execution since 1961, for killing "
             "13 in 2009.",
     "src": "AP - CNN - WSJ", "mark": "CONFIRMED",
     "mbg": TEAL, "mfg": WHITE},
    {"tag": "BANJUL, GAMBIA", "head": "Gambia counts its marbles",
     "body": "Ballots are counted tonight after 1.15 million "
             "voters chose between 7 candidates; Barrow and "
             "Darboe run close.",
     "src": "IEC - BBC - AFP", "mark": "TODAY",
     "mbg": GOLD, "mfg": INK},
    {"tag": "REKO DIQ, PAKISTAN", "head": "Siege ends, 8 hostages dead",
     "body": "Gunmen storm a gold mine camp; 8 hostages are "
             "killed, 7 attackers shot dead, and 1,000 workers "
             "are evacuated.",
     "src": "AP - REUTERS - DAWN", "mark": "REPORTED",
     "mbg": TEAL, "mfg": WHITE},
    {"tag": "DOHA, QATAR", "head": "MI6: 600,000 Russians killed",
     "body": "Britain's spy chief says Russia has lost 600,000 "
             "troops killed and 1.6 million casualties in "
             "Ukraine.",
     "src": "CNN - AP - BBC", "mark": "REPORTED",
     "mbg": TEAL, "mfg": WHITE},
    {"tag": "ABU DHABI", "head": "Hadjar on pole for F1 finale",
     "body": "Isack Hadjar takes his first pole, 1:23.956, as "
             "Antonelli and Verstappen chase the title at 13:00 "
             "UTC.",
     "src": "F1 - REUTERS", "mark": "TODAY",
     "mbg": GOLD, "mfg": INK},
    {"tag": "GENEVA", "head": "Gukesh must win Game 10",
     "body": "The champion, trailing 5.5-3.5, has White today at "
             "15:00 CET; Sindarov needs 2.5 points from five "
             "games.",
     "src": "FIDE - CHESS.COM", "mark": "TODAY",
     "mbg": GOLD, "mfg": INK},
    {"tag": "GAZA", "head": "Storm floods 20,000 Gaza tents",
     "body": "A second winter storm floods shelters, hitting "
             "4,902 families and drowning a child; hospitals are "
             "swamped.",
     "src": "UN - WHO - SAVE THE CHILDREN", "mark": "OFFICIAL",
     "mbg": GREEN, "mfg": WHITE},
    {"tag": "TAIWAN", "head": "China stages big air drill",
     "body": "Chinese jets and ships drill around Taiwan with "
             "live fire, days after US arms sales and a row with "
             "Tokyo.",
     "src": "SUNDAY GUARDIAN - NBC", "mark": "REPORTED",
     "mbg": TEAL, "mfg": WHITE},
    {"tag": "BALI, INDONESIA", "head": "Indonesia lines up $194bn",
     "body": "A Bali forum closes with a $194bn pipeline and "
             "30-plus deals, led by $124bn of energy and 100 GW "
             "of solar.",
     "src": "DANANTARA - LAWSTREET", "mark": "REPORTED",
     "mbg": TEAL, "mfg": WHITE},
    {"tag": "THE GULF", "head": "Iran claims 3 more tankers hit",
     "body": "Tehran says three tankers hit mines off Hormuz; no "
             "ship is named, and a US official calls the claims "
             "false.",
     "src": "REUTERS - ABC - UKMTO", "mark": "CLAIM",
     "mbg": RED, "mfg": WHITE},
    {"tag": "UKRAINE", "head": "Zaporizhzhia back on grid power",
     "body": "Crews restore the plant's last power line after 11 "
             "days on diesel, under an IAEA-brokered ceasefire.",
     "src": "IAEA", "mark": "OFFICIAL",
     "mbg": GREEN, "mfg": WHITE},
    {"tag": "TIRUPATI, INDIA", "head": "Modi closes police chiefs meet",
     "body": "The prime minister joins India's top police officers "
             "for the final day of their conference, then flies to "
             "Madurai.",
     "src": "PIB - THE HINDU", "mark": "OFFICIAL",
     "mbg": GREEN, "mfg": WHITE},
]  # end of the stories

# The sixteen short briefs, two columns of eight on the page.
BRIEFS = [  # sixteen briefs, two columns of eight
    ("14", "DOHA FORUM CLOSES, 6,750 DELEGATES, 126 NATIONS"),
    ("15", "GREECE TAX PORTAL OFFLINE AFTER CYBERATTACK"),
    ("16", "HEZBOLLAH VOWS INDEFINITE PROTESTS IN LEBANON"),
    ("17", "HAVANA CONDEMNS LEAFLET-DROPPING PLANE"),
    ("18", "EBOLA IN DR CONGO: 12,550 CASES AS OF 2 DEC"),
    ("19", "US STORMS: LEVEL-3 TORNADO RISK, 13.5M PEOPLE"),
    ("20", "NEWCASTLE-SUNDERLAND 14:00, SPURS-ARSENAL 16:30"),
    ("21", "ST NICHOLAS DAY, HANUKKAH'S THIRD CANDLE"),
    ("22", "STOCKHOLM LIGHTS UP FOR NOBEL'S 125TH YEAR"),
    ("23", "BITCOIN SLIDES TO $43,168 EARLY SUNDAY"),
    ("24", "ADB LENDS PNG $150M FOR PUBLIC-SECTOR REFORMS"),
    ("25", "KENYA SOLAR IMPORTS $576M, JAN-OCT 2026"),
    ("26", "ZELENSKYY WARNS BLACK SEA FOOD EXPORTS AT RISK"),
    ("27", "UN CHIEF CONDEMNS ATTACKS ON WEST BANK CHURCHES"),
    ("28", "YEMEN WATER CRISIS DEEPENS, UN WARNS"),
    ("29", "TEXAS: 4 DEPUTIES WOUNDED, SUSPECT DEAD AFTER STANDOFF"),
]  # end of the briefs

# The big-number strip under the ticker.
STATS = [  # the big-number strip
    {"num": "22", "lbl": "INJURED, JAPAN QUAKE"},
    {"num": "1.15M", "lbl": "VOTERS, GAMBIA"},
    {"num": "8", "lbl": "HOSTAGES KILLED, REKO DIQ"},
    {"num": "600K+", "lbl": "RUSSIAN DEAD, MI6 SAYS"},
    {"num": "5.5-3.5", "lbl": "SINDAROV LEADS GUKESH"},
    {"num": "1:23.956", "lbl": "HADJAR POLE LAP"},
]  # end of the stats

# The timeline of the day, each with its old x anchor kept in the data.
TIMELINE = [  # the day as a clock
    {"tm": "01:04", "txt": "Quake, Japan (JST)", "xx": 16},
    {"tm": "02:17", "txt": "Fort Hood (WIB)", "xx": 215},
    {"tm": "13:00", "txt": "F1 finale (UTC)", "xx": 425},
    {"tm": "15:00", "txt": "Chess 10 (CET)", "xx": 615},
    {"tm": "16:45", "txt": "Modi to Madurai (IST)", "xx": 750},
    {"tm": "NIGHT", "txt": "Gambia result (GMT)", "xx": 872},
]  # end of the timeline


def draw_card(sheet, x, y, w, h, num, hero):
    story = STORIES[num - 1]
    sheet.fill(x, y, w, h, WHITE)
    sheet.edge(x, y, w, h, LGREY, 1)
    ih = 54 if hero else 40  # hero art is taller
    ILLUSTRATIONS[num - 1](sheet, x, y, w, ih)
    sheet.disc(x + 17, y + 16, 10, TEAL)
    write(sheet, x + 17, y + 11, str(num), 11, WHITE, "center")
    ty = y + ih + 4  # just below the art
    write(sheet, x + 7, ty, story["tag"], 9, RED)
    ty = ty + 14
    hs = 11 if hero else 9  # headline size
    for line in fold(story["head"], hs, w - 14):
        write(sheet, x + 7, ty, line, hs, INK)
        ty = ty + hs + 4
    ty = ty + 1
    bs = 8.5 if hero else 8  # body size
    for line in fold(story["body"], bs, w - 14):
        write(sheet, x + 7, ty, line, bs, (51, 51, 51))
        ty = ty + bs + 2
    sy = y + h - 13  # the source line
    ss = 7.5 if hero else 7  # source size
    while ss > 5.5 and (7 + measure(story["src"], ss) + 6
                        + measure(story["mark"], ss) + 10) > w - 7:
        ss = ss - 0.5
    write(sheet, x + 7, sy, story["src"], ss, GREY)
    bw = measure(story["mark"], ss) + 10
    bx = int(x + 7 + measure(story["src"], ss) + 6)
    sheet.fill(bx, sy - 1, int(bw), 12, story["mbg"])
    write(sheet, bx + 5, sy + 1, story["mark"], ss, story["mfg"])

def build():  # assemble the whole page
    sheet = Sheet(PW, PH, PAPER)
    # ---- the masthead
    sheet.fill(0, 0, PW, 100, TEAL)
    write(sheet, 16, 12, "THE WORLD TODAY", 32, WHITE)
    write(sheet, 16, 64, "ONE DAY - ONE PAGE - EVERY STORY DATED",
          10, GOLD)
    write(sheet, 1008, 10, "SUNDAY, 6 DECEMBER 2026", 20, LGOLD,
          "right")
    write(sheet, 1008, 46, "13 STORIES - 7 REGIONS - 26 SOURCES",
          9, (191, 224, 210), "right")
    write(sheet, 1008, 60, "ALL DATED SUNDAY 6 DECEMBER 2026", 9,
          (191, 224, 210), "right")
    # ---- the ticker
    sheet.fill(0, 100, PW, 26, GOLD)
    write(sheet, 16, 106, "M5.7 QUAKE SHAKES JAPAN", 8, DARKRED)
    tw = measure("M5.7 QUAKE SHAKES JAPAN ", 8)
    write(sheet, 16 + tw, 106,
          "- FORT HOOD GUNMAN EXECUTED - GAMBIA COUNTS ITS "
          "MARBLES - REKO DIQ SIEGE ENDS - MI6: 600,000 "
          "RUSSIANS KILLED", 8, INK)
    # ---- the big-number strip
    sheet.fill(0, 126, PW, 54, WHITE)
    for i in range(len(STATS)):
        num, lbl = STATS[i]["num"], STATS[i]["lbl"]
        cx = int((i + 0.5) * PW / 6)
        write(sheet, cx, 134, num, 22, TEAL, "center")
        write(sheet, cx, 162, lbl, 7, GREY, "center")
        if i > 0:
            sheet.vbar(int(i * PW / 6), 132, 42, (227, 220, 198), 1)
    sheet.hbar(0, 178, PW, TEAL, 2)
    # ---- the timeline: the day told as a clock
    sheet.fill(0, 180, PW, 44, CREAM)
    write(sheet, 16, 186, "SUNDAY, HOUR BY HOUR", 9, TEAL)
    sheet.hbar(16, 208, PW - 32, GOLD, 2)
    ex = 16  # running x along the timeline
    for slot in list(TIMELINE):
        tm, txt = slot["tm"], slot["txt"]
        full = tm + " " + txt  # the label text
        twd = measure(full, 6)
        cx = ex + twd / 2  # the pin centre
        sheet.disc(int(cx), 208, 4, TEAL)
        sheet.halo(int(cx), 208, 6, GOLD, 1)
        write(sheet, ex, 212, tm, 6, DARKRED)
        write(sheet, ex + measure(tm + " ", 6), 212, txt, 6, INK)
        ex = ex + twd + 7
    sheet.hbar(0, 223, PW, LGREY, 1)
    # ---- the stories, three rows
    row1_y, row1_h = 230, 160  # the hero row
    row2_y, row2_h = 398, 154  # the middle row
    row3_y, row3_h = 560, 154  # the bottom row
    for i in range(0, 3):
        draw_card(sheet, 12 + i * 336, row1_y, 328, row1_h, i + 1, True)
    for i in range(0, 5):
        x = int(12 + i * 201.6)
        draw_card(sheet, x, row2_y, 193, row2_h, i + 4, False)
    for i in range(0, 5):
        x = int(12 + i * 201.6)
        draw_card(sheet, x, row3_y, 193, row3_h, i + 9, False)
    # ---- bottom left: the world map
    sheet.fill(12, 722, 508, 210, WHITE)
    sheet.edge(12, 722, 508, 210, LGREY, 1)
    write(sheet, 20, 728, "WHERE IT HAPPENED - SUNDAY 6 DECEMBER 2026",
          10, TEAL)
    sheet.hbar(20, 742, 492, GOLD, 2)
    draw_map(sheet, 31, 748, 470, 180)
    # ---- bottom right: the sixteen briefs
    sheet.fill(528, 722, 484, 210, WHITE)
    sheet.edge(528, 722, 484, 210, LGREY, 1)
    write(sheet, 536, 728,
          "ALSO ON SUNDAY 6 DECEMBER - 16 MORE STORIES", 10, TEAL)
    sheet.hbar(536, 742, 468, GOLD, 2)
    for col in range(0, 2):
        bx = 536 + col * 239  # column left edge
        by = 750  # first brief row
        for num, rest in BRIEFS[col * 8:(col + 1) * 8]:
            write(sheet, bx, by, num, 7.5, TEAL)
            nx = bx + measure(num + " ", 7.5)
            by = para(sheet, nx, by, rest, 7.5, INK,
                      229 - (nx - bx), 9.5)
            by = by + 2
    # ---- the DATE CHECK box
    sheet.edge(12, 938, 1000, 38, RED, 2)
    write(sheet, 24, 948, "DATE CHECK", 11, RED)
    para(sheet, 150, 944,
         "LEFT OUT - NOT 6 DECEMBER: BUFFETT DIED 1 DEC - "
         "WALTZ NAMED PRESS SECRETARY 4 DEC - F-16 DOWN NEAR "
         "HORMUZ 4 DEC - FUJIAN TUNNEL FIRE, 26 DEAD, 4 DEC - "
         "HENNA UNESCO LISTING 3 DEC - NIGER: 13 GUARDS KILLED "
         "26 NOV - RIYADH MISSILE INTERCEPT 5 DEC - GAMBIA VOTED "
         "5 DEC (COUNT IS TODAY) - NOT YET: NOBEL CEREMONY 10 "
         "DEC - MODI CANADA VISIT 11-12 DEC.",
         7.5, INK, 850, 10)
    # ---- the footer
    write(sheet, PW // 2, 986,
          "REPORTED 6 DEC 2026 - SOURCES: REUTERS, AP, BBC, "
          "JMA, IAEA, FIDE, F1, UN, WHO, PIB, NHK, AFP, DAWN - "
          "CONFIRMED 2+ OUTLETS - OFFICIAL AGENCY - "
          "CLAIM UNVERIFIED - TODAY SCHEDULED",
          6, GREY, "center")
    write(sheet, PW // 2, 1002,
          "MARKETS AT PRESS TIME: BITCOIN $43,168 - SCENES ARE "
          "EDITORIAL ILLUSTRATIONS, NOT PHOTOGRAPHS.",
          6, GREY, "center")
    return sheet


def main():  # render entry.png
    out_dir = os.environ.get(
        "MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)  # make sure it exists
    blob = png_bytes(build())
    target = os.path.join(out_dir, "entry.png")
    with open(target, "wb") as f:
        f.write(blob)


if __name__ == "__main__":  # run as a script
    main()  # render the page

