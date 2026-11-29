#!/usr/bin/env python3
"""news-image-20261129: a one-page newspaper front page summing up the
world news of Sunday 29 November 2026.

Draws a 1024x1024 PNG with the standard library only (zlib + struct for
the PNG encoder, no fonts, no network, no randomness). Every story in the
image happened or was first reported on 29 November 2026, or was confirmed
overnight into that Sunday; Saturday votes and counts are marked (Sat) and
the date-check footer says so. Claims by one side are labelled CLAIM or
SAID, never stated as fact. Sources for every story are in NEWS.md.

Run:  python3 main.py            # writes /output/entry.png
      python3 main.py ./out      # writes ./out/entry.png
"""

import os
import struct
import sys
import zlib

W, H = 1024, 1024

PAPER = (247, 242, 231)
INK = (26, 26, 26)
RED = (178, 34, 34)
DARKRED = (140, 22, 22)
BLUE = (28, 78, 138)
TEAL = (18, 108, 108)
GREEN = (28, 118, 58)
ORANGE = (198, 106, 18)
GOLD = (176, 138, 38)
GREY = (112, 107, 96)
LIGHT = (233, 227, 211)
PANEL = (255, 253, 247)
DARKBAR = (30, 30, 30)
WHITE = (255, 255, 255)
SKY = (178, 205, 224)
SEA = (52, 110, 158)
SAND = (214, 196, 158)
MAPLAND = (206, 188, 152)

TAG_COLORS = {
    "CONFIRMED": GREEN,
    "REPORTED": ORANGE,
    "CLAIM": RED,
    "OFFICIAL": BLUE,
    "SAID": GREY,
}

REGION_COLORS = {
    "EUROPE": BLUE,
    "MIDDLE EAST": RED,
    "EAST ASIA": DARKRED,
    "S. ASIA": ORANGE,
    "SE ASIA": TEAL,
    "N. AMERICA": (60, 90, 60),
    "LATIN AM.": (150, 90, 30),
    "AFRICA": GOLD,
    "OCEANIA": (40, 110, 140),
    "CAUCASUS": (110, 60, 120),
    "N. ASIA": (90, 90, 110),
    "SPACE": (50, 50, 70),
}


# ---------------------------------------------------------------- PNG encoder

def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def encode_png(rgb, w, h):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + _chunk(b"IEND", b"")
    )


# ---------------------------------------------------------------- canvas

class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg) * (w * h)
        self.cx0, self.cy0, self.cx1, self.cy1 = 0, 0, w, h

    def set_clip(self, x, y, w, h):
        self.cx0, self.cy0 = max(0, x), max(0, y)
        self.cx1, self.cy1 = min(self.w, x + w), min(self.h, y + h)

    def reset_clip(self):
        self.cx0, self.cy0, self.cx1, self.cy1 = 0, 0, self.w, self.h

    def set(self, x, y, color):
        if self.cx0 <= x < self.cx1 and self.cy0 <= y < self.cy1:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def rect(self, x, y, w, h, color):
        x0, y0 = max(x, self.cx0), max(y, self.cy0)
        x1, y1 = min(x + w, self.cx1), min(y + h, self.cy1)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                self.px[i], self.px[i + 1], self.px[i + 2] = color
                i += 3

    def hline(self, x, y, w, color):
        self.rect(x, y, w, 1, color)

    def vline(self, x, y, h, color):
        self.rect(x, y, 1, h, color)

    def frame(self, x, y, w, h, color, t=1):
        self.rect(x, y, w, t, color)
        self.rect(x, y + h - t, w, t, color)
        self.rect(x, y, t, h, color)
        self.rect(x + w - t, y, t, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color, fill=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill:
                    if d <= r * r:
                        self.set(xx, yy, color)
                elif r * r - 2 * r <= d <= r * r:
                    self.set(xx, yy, color)

    def poly(self, pts, color):
        # Scanline fill of a simple polygon.
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.rect(int(xs[i]), y, max(1, int(xs[i + 1]) - int(xs[i])), 1, color)


# ---------------------------------------------------------------- 5x7 pixel font

# Each glyph: 7 rows of 5 bits, "#" = on.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "00000", "11110", "10001", "10001", "11110", "10000"),
    "q": ("00000", "00000", "01111", "10001", "10001", "01111", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11100", "01000", "01000", "01001", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "–": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "—": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "·": ("00000", "00000", "00000", "00000", "01100", "01100", "00000"),
    "°": ("01100", "10010", "10010", "01100", "00000", "00000", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "×": ("00000", "10001", "01010", "00100", "01010", "10001", "00000"),
    "Á": ("00100", "01110", "10001", "11111", "10001", "10001", "10001"),
    "É": ("00100", "11111", "10000", "11110", "10000", "10000", "11111"),
    "Í": ("00100", "01110", "00100", "00100", "00100", "00100", "01110"),
    "Ó": ("00100", "01110", "10001", "10001", "10001", "10001", "01110"),
    "Ú": ("00100", "10001", "10001", "10001", "10001", "10001", "01110"),
    "Ñ": ("10101", "11001", "10101", "10011", "10001", "10001", "10001"),
    "Ü": ("10101", "10001", "10001", "10001", "10001", "10001", "01110"),
    "á": ("00010", "00100", "01110", "00001", "01111", "10001", "01111"),
    "é": ("00010", "00100", "01110", "10001", "11111", "10000", "01110"),
    "í": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "ó": ("00010", "00100", "01110", "10001", "10001", "10001", "01110"),
    "ú": ("00000", "00100", "10001", "10001", "10001", "10011", "01101"),
    "ñ": ("10101", "00000", "11110", "10001", "10001", "10001", "10001"),
}


# ---------------------------------------------------------------- text

def text_w(s, scale):
    return len(s) * 6 * scale - scale if s else 0


def draw_text(cv, x, y, s, scale, color, align="l"):
    if align == "c":
        x -= text_w(s, scale) // 2
    elif align == "r":
        x -= text_w(s, scale)
    for ch in s:
        glyph = FONT.get(ch, FONT["?"])
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                if bit == "1":
                    cv.rect(x + c * scale, y + r * scale, scale, scale, color)
        x += 6 * scale


def wrap(text, width_px, scale):
    """Greedy word wrap to lines that fit width_px at this scale."""
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if text_w(trial, scale) <= width_px:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            # a single word wider than the box: hard-split it
            while text_w(w, scale) > width_px:
                n = max(1, width_px // (6 * scale))
                lines.append(w[:n])
                w = w[n:]
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_block(cv, x, y, lines, scale, color, line_h=None):
    lh = line_h if line_h is not None else 7 * scale + 2
    for ln in lines:
        draw_text(cv, x, y, ln, scale, color)
        y += lh
    return y


def draw_tag(cv, x, y, tag):
    """Small filled tag, e.g. CONFIRMED / CLAIM, right-aligned at x."""
    w = text_w(tag, 1) + 8
    cv.rect(x - w, y, w, 11, TAG_COLORS[tag])
    draw_text(cv, x - w + 4, y + 2, tag, 1, WHITE)


def number_badge(cv, x, y, n):
    s = str(n)
    d = 9 + max(0, len(s) - 1) * 6
    cv.circle(x + d, y + d, d, RED, fill=True)
    cv.circle(x + d, y + d, d, WHITE, fill=False)
    draw_text(cv, x + d, y + d - 3, s, 1, WHITE, align="c")


# ---------------------------------------------------------------- stories
# n, place, region, field, tag, headline, body, why, source, lat, lon
# Tags: CONFIRMED = official count or several outlets; OFFICIAL = an
# official count; REPORTED = one outlet or witnesses; CLAIM = one side.
HEROES = [
    (1, "MADRID", "EUROPE", "ELECTION", "REPORTED",
     "Spain votes in a snap election the far right may decide",
     "38.7 million voters choose 350 seats; 176 make a majority. "
     "Sánchez called the vote after parliament blocked his housing plan.",
     "A PP-Vox win puts the far right in government for the first time since Franco.",
     "EL PAÍS · REUTERS", 40.4, -3.7),
    (2, "STRAIT OF HORMUZ", "MIDDLE EAST", "WAR", "CLAIM",
     "Iran says two more tankers struck mines off Hormuz",
     "The Guard says two tankers exploded on mines near Khasab; "
     "one carried over 2 million barrels. Ships unnamed; "
     "Washington calls it a fabrication.",
     "The Gulf's oil route is shut by war; every hull is a rumour until it is named.",
     "IRGC · REUTERS", 26.5, 56.3),
    (3, "TAIPEI", "EAST ASIA", "ELECTION", "CONFIRMED",
     "Final count: KMT keeps Taipei, DPP doubles its map",
     "Final tally: KMT 11 of 22, DPP 10, one independent. Chiang holds "
     "Taipei, 53.7%; DPP flips Taichung. Referendum: yes 7,434,677.",
     "The 'nuclear-free homeland' policy ends; the DPP's best local night in a decade.",
     "CEC FINAL TALLY · TAIPEI TIMES", 25.0, 121.6),
]

PANELS = [
    (4, "MELBOURNE", "OCEANIA", "ELECTION", "CONFIRMED",
     "Wilson, 36, to be Victoria premier",
     "Labor's long run ends in a Coalition sweep. Carroll loses his own seat.",
     "ABC · AAP", -37.8, 145.0),
    (5, "JERUSALEM", "MIDDLE EAST", "POLITICS", "REPORTED",
     "Netanyahu offers Eisenkot first turn",
     "The caretaker PM proposes a rotation; his rival would sit first.",
     "REUTERS · BBC", 31.8, 35.2),
    (6, "MOE BYE", "SE ASIA", "WAR", "REPORTED",
     "Strikes kill 21 at a wedding",
     "Aircraft bomb a wedding house; a market and a school are also hit.",
     "AFP · BBC", 19.9, 97.1),
    (7, "RIYADH", "MIDDLE EAST", "WAR", "REPORTED",
     "Saudi defences stop Houthi missiles",
     "Missiles at the capital intercepted; Houthi hit claims unconfirmed.",
     "REUTERS · AL JAZEERA", 24.7, 46.7),
    (8, "GAZA CITY", "MIDDLE EAST", "WAR", "REPORTED",
     "Funerals for two MSF staff in Gaza",
     "Two guards buried; MSF toll now 17. Israel calls them Hamas, no evidence.",
     "MSF · REUTERS", 31.5, 34.5),
    (9, "KYIV", "EUROPE", "WAR", "OFFICIAL",
     "162 drones in the night barrage",
     "Kyiv says 141 of 162 drones downed; strikes kill 10, seven in Nizhyn.",
     "AP · UKRAINE AF", 50.5, 30.5),
    (10, "LOS ANGELES", "N. AMERICA", "EARTHQUAKE", "CONFIRMED",
     "M5.0 quake rattles Los Angeles",
     "Off Manhattan Beach on Saturday; 40+ aftershocks follow, no major damage.",
     "USGS · CNN", 34.0, -118.2),
    (11, "BERN", "EUROPE", "REFERENDUM", "CONFIRMED",
     "Swiss vote on pensions",
     "Four questions: VAT for pensions, fireworks curbs, tax, arms rules.",
     "SWI · REUTERS", 46.9, 7.4),
    (12, "TIRANA", "EUROPE", "UNREST", "REPORTED",
     "Tear gas at Tirana protest",
     "Thousands face water cannon; some 30 are hurt as protests grow.",
     "REUTERS · AFP", 41.3, 19.8),
    (13, "BOLOGNA", "EUROPE", "TENNIS", "CONFIRMED",
     "Spain face Italy in Davis Cup final",
     "Alcaraz led Spain past Britain 2-0; hosts Italy chase a fourth title.",
     "ATP · DAVIS CUP", 44.5, 11.3),
    (14, "LUSAIL", "MIDDLE EAST", "MOTOR RACING", "CONFIRMED",
     "Russell on pole for Qatar Grand Prix",
     "Russell sets the fastest time for pole; Antonelli second, Norris third.",
     "FIA · FORMULA 1", 25.4, 51.5),
]

# (number, place, region, one-line item) — each line must fit one row.
LIST = [
    (15, "THE HAGUE", "EUROPE", "Duterte trial opens Monday; families travel to The Hague (AP)"),
    (16, "ASADABAD", "S. ASIA", "School blast toll stands at 10 dead, 110 hurt (Sat) (AP · BBC)"),
    (17, "FALKLANDS", "LATIN AM.", "Tribunal rejects Argentina's bid to halt Sea Lion oil, 18-3 (BBC)"),
    (18, "LONDON", "EUROPE", "UK welfare dept takes systems offline after cyberattack (Guardian)"),
    (19, "WASHINGTON", "N. AMERICA", "Hackers reach US Air Force cloud system, reports say (Euronews)"),
    (20, "PYONGYANG", "EAST ASIA", "North Korea blamed for $6.3bn Binance theft of 29 Oct (Yonhap)"),
    (21, "BEIJING", "EAST ASIA", "Nvidia chips found at Chinese site tied to Alice Huang (Japan Times)"),
    (22, "VIENNA", "EUROPE", "Brent down 21% in a month as OPEC+ faces hard 2027 talks (BBC)"),
    (23, "PARIS", "EUROPE", "S&P keeps France at A+ but cuts outlook to negative (France 24)"),
    (24, "INDIANA", "N. AMERICA", "United Fidelity Bank shut; $5.9bn assets, biggest since 2024 (CNN)"),
    (25, "LAGOS", "AFRICA", "Dangote refinery plans blockbuster IPO, valued near $47bn (CNBC)"),
    (26, "GENEVA", "EUROPE", "Measles deaths hit record low; 60m lives saved since 2000 (WHO)"),
    (27, "ENTEBBE", "AFRICA", "Uganda starts Africa's first mRNA Ebola vaccine trial (Africanews)"),
    (28, "TOKYO", "EAST ASIA", "Japan's births rise for first time in 11 years (Japan Times)"),
    (29, "NEW YORK", "N. AMERICA", "Macy's 100th parade marches after first-ever delay (Sat) (AP)"),
    (30, "LOS ANGELES", "N. AMERICA", "Beach Boys co-founder Mike Love dies at 85 (France 24)"),
    (31, "TBILISI", "CAUCASUS", "Tens of thousands rally in Georgia for EU path (Tagesschau)"),
    (32, "CAPE CANAVERAL", "SPACE", "Cygnus cargo ship lifts off for the space station (NASA)"),
    (33, "KOIDULA", "EUROPE", "Estonia closes last Russia bus link on 1 Dec (Meduza)"),
    (34, "BAGHDAD", "MIDDLE EAST", "Iran warns Iraq over US bid to shut border crossings (BBC)"),
    (35, "RAMALLAH", "MIDDLE EAST", "Eight countries urge Palestinian vote in early 2027 (France 24)"),
    (36, "MEXICO CITY", "LATIN AM.", "UN rapporteur Albanese in Mexico after Costa Rica bars her (BBC)"),
    (37, "SAN FRANCISCO", "N. AMERICA", "OpenAI countersues Apple over trade secrets (BBC)"),
    (38, "KYZYL", "N. ASIA", "Ancient tomb finds point to cannabis use 2,800 years ago (Phys.org)"),
    (39, "ISLAMABAD", "S. ASIA", "Pakistan troops head to Saudi Arabia as Houthis strike (France 24)"),
    (40, "MONTEVIDEO", "LATIN AM.", "Palmeiras win Copa Libertadores 1-0, a fourth title (FIFA)"),
]

FIGURES = [
    ("38.7M", "Spaniards vote today"),
    ("7,434,677", "yes votes, Taiwan referendum"),
    ("350 · 176", "seats in Spain; majority"),
    ("162", "drones over Ukraine"),
    ("21", "killed at the Myanmar wedding"),
    ("5.0", "magnitude, Los Angeles quake"),
]

UTC_STRIP = ("SUNDAY IN UTC · 08:00 Spain's polls open · 11:00 IRGC mine claim · "
             "16:00 Qatar Grand Prix · 19:00 Spain's polls close · 20:00 first Spain results due")


# ---------------------------------------------------------------- scenes
# Every scene is drawn inside its own box: the canvas clip is set to the
# box first, so no scene can paint over the panel above it.

def scene(cv, sid, x, y, w, h):
    cv.set_clip(x, y, w, h)
    if sid == 1:  # ballot box, Spain
        cv.rect(x, y, w, h, SKY)
        cv.rect(x, y + h - 12, w, 12, SAND)
        bx, by, bw, bh = x + w // 2 - 34, y + h - 62, 68, 50
        cv.rect(bx, by, bw, bh, RED)
        cv.rect(bx + 8, by - 16, bw - 16, 18, WHITE)
        cv.line(bx + 14, by - 7, bx + 28, by + 2, GREEN)
        cv.line(bx + 28, by + 2, bx + 52, by - 13, GREEN)
        cv.rect(bx + 10, by + 8, bw - 20, 4, WHITE)
        cv.rect(bx, by, bw, 3, DARKRED)
    elif sid == 2:  # tanker and mines, Hormuz
        cv.rect(x, y, w, int(h * 0.55), SKY)
        cv.rect(x, y + int(h * 0.55), w, h - int(h * 0.55), SEA)
        hx, hy = x + w // 2 - 70, y + int(h * 0.42)
        cv.poly([(hx, hy), (hx + 140, hy), (hx + 128, hy + 22), (hx + 12, hy + 22)], (120, 30, 30))
        cv.rect(hx + 18, hy - 16, 34, 16, (200, 120, 60))
        cv.rect(hx + 58, hy - 16, 34, 16, (60, 120, 90))
        cv.rect(hx + 96, hy - 16, 26, 16, (200, 120, 60))
        for mx, my in ((x + 24, y + h - 18), (x + w - 30, y + h - 14)):
            cv.circle(mx, my, 6, INK)
            for dx, dy in ((-8, 0), (8, 0), (0, -8), (0, 8)):
                cv.line(mx, my, mx + dx, my + dy, INK)
        cv.circle(x + w // 2 + 52, y + 18, 7, (230, 140, 40))
    elif sid == 3:  # Taiwan island and ballot
        cv.rect(x, y, w, h, SKY)
        cv.rect(x, y + h - 10, w, 10, SEA)
        cv.poly([(x + w // 2 - 26, y + 12), (x + w // 2 + 10, y + 8),
                 (x + w // 2 + 26, y + 34), (x + w // 2 + 12, y + 66),
                 (x + w // 2 - 12, y + 78), (x + w // 2 - 30, y + 44)], (40, 130, 70))
        cv.rect(x + w - 66, y + h - 46, 44, 34, RED)
        cv.rect(x + w - 60, y + h - 56, 32, 12, WHITE)
        cv.line(x + w - 56, y + h - 38, x + w - 46, y + h - 30, GREEN)
        cv.line(x + w - 46, y + h - 30, x + w - 28, y + h - 44, GREEN)
    elif sid == 4:  # Melbourne skyline
        cv.rect(x, y, w, h, SKY)
        for i, bh in enumerate((34, 52, 44, 66, 40, 58, 48)):
            bx = x + 6 + i * 33
            cv.rect(bx, y + h - 12 - bh, 28, bh, (70, 90, 120) if i % 2 else (50, 70, 100))
            for wy in range(y + h - 8 - bh, y + h - 14, 8):
                cv.rect(bx + 5, wy, 5, 4, (250, 220, 120))
        cv.rect(x, y + h - 12, w, 12, SAND)
    elif sid == 5:  # two chairs, Jerusalem
        cv.rect(x, y, w, h, LIGHT)
        cv.rect(x, y + h - 10, w, 10, SAND)
        for cx0 in (x + 18, x + w - 62):
            cv.rect(cx0, y + 22, 6, 46, (90, 60, 30))
            cv.rect(cx0 + 38, y + 22, 6, 46, (90, 60, 30))
            cv.rect(cx0, y + 44, 44, 6, (140, 100, 55))
            cv.rect(cx0, y + 50, 44, 18, (140, 100, 55))
        tx = x + w // 2 - 22
        cv.rect(tx, y + 52, 44, 6, (90, 60, 30))
        cv.rect(tx + 4, y + 58, 5, 22, (90, 60, 30))
        cv.rect(tx + 35, y + 58, 5, 22, (90, 60, 30))
        cv.circle(x + w // 2, y + 44, 5, WHITE)
    elif sid == 6:  # house and smoke, Moe Bye
        cv.rect(x, y, w, h, SKY)
        cv.rect(x, y + h - 12, w, 12, SAND)
        cv.rect(x + 22, y + h - 44, 52, 32, (180, 150, 110))
        cv.poly([(x + 16, y + h - 44), (x + 48, y + h - 66), (x + 80, y + h - 44)], DARKRED)
        for sx, sy, r in ((x + 120, y + 16, 12), (x + 140, y + 28, 16), (x + 118, y + 40, 10)):
            cv.circle(sx, sy, r, (120, 120, 120))
        cv.rect(x + 130, y + h - 34, 18, 22, INK)
    elif sid == 7:  # missile intercepts, Riyadh
        cv.rect(x, y, w, h, (30, 40, 70))
        for i in range(5):
            cv.circle(x + 20 + i * 44, y + 14, 2, (250, 220, 120))
        for tx, ty in ((x + 60, y + 40), (x + 130, y + 30), (x + 190, y + 46)):
            cv.line(x + 20, y + h - 6, tx, ty, (250, 200, 90))
            cv.line(x + w - 20, y + h - 6, tx, ty, (250, 200, 90))
            for dx, dy in ((-7, -7), (7, -7), (-7, 7), (7, 7), (0, -9), (0, 9), (-9, 0), (9, 0)):
                cv.line(tx, ty, tx + dx, ty + dy, (255, 160, 60))
        cv.rect(x, y + h - 6, w, 6, SAND)
    elif sid == 8:  # clinic, Gaza
        cv.rect(x, y, w, h, LIGHT)
        cv.rect(x, y + h - 10, w, 10, SAND)
        cv.rect(x + 30, y + 22, 110, 56, WHITE)
        cv.frame(x + 30, y + 22, 110, 56, INK)
        cv.rect(x + 78, y + 28, 14, 34, RED)
        cv.rect(x + 67, y + 39, 36, 12, RED)
        cv.rect(x + 150, y + 40, 60, 38, (200, 180, 150))
    elif sid == 9:  # drones over Kyiv
        cv.rect(x, y, w, h, (25, 35, 60))
        for i in range(6):
            dx, dy = x + 18 + i * 36, y + 14 + (i % 3) * 12
            cv.circle(dx, dy, 3, (250, 220, 120))
            cv.line(dx, dy, dx + 10, dy + 14, (200, 200, 200))
        for r in (18, 30, 42):
            cv.circle(x + w // 2, y + h - 4, r, (120, 160, 200), fill=False)
        cv.rect(x, y + h - 8, w, 8, SAND)
    elif sid == 10:  # quake, Los Angeles
        cv.rect(x, y, w, h, SKY)
        for i, bh in enumerate((40, 58, 48, 66)):
            bx = x + 10 + i * 52
            cv.rect(bx, y + h - 12 - bh, 44, bh, (90, 100, 120))
        px, py = x + 20, y + 12
        for dx, dy in ((30, 14), (24, 16), (34, 12), (26, 16), (30, 14)):
            cv.line(px, py, px + dx, py + dy, DARKRED)
            px, py = px + dx, py + dy
        cv.rect(x, y + h - 12, w, 12, SAND)
    elif sid == 11:  # Swiss cross ballot
        cv.rect(x, y, w, h, LIGHT)
        cv.rect(x + 16, y + 14, 64, 64, RED)
        cv.rect(x + 40, y + 22, 16, 48, WHITE)
        cv.rect(x + 24, y + 38, 48, 16, WHITE)
        cv.rect(x + 120, y + 30, 70, 44, WHITE)
        cv.frame(x + 120, y + 30, 70, 44, INK)
        cv.line(x + 128, y + 62, x + 142, y + 48, GREEN)
        cv.line(x + 142, y + 48, x + 180, y + 66, GREEN)
    elif sid == 12:  # protest crowd, Tirana
        cv.rect(x, y, w, h, SKY)
        cv.rect(x, y + h - 10, w, 10, SAND)
        for i in range(9):
            hx, hy = x + 16 + i * 22, y + h - 34
            cv.circle(hx, hy, 7, (60, 50, 40))
            cv.rect(hx - 8, hy + 7, 16, 16, (70, 90, 130) if i % 2 else (150, 60, 60))
        for gx, gy, r in ((x + w - 34, y + 20, 14), (x + w - 52, y + 34, 10)):
            cv.circle(gx, gy, r, (200, 200, 200))
    elif sid == 13:  # tennis court, Bologna
        cv.rect(x, y, w, h, (60, 130, 80))
        cv.rect(x + 20, y + 12, w - 40, h - 24, (40, 100, 160))
        cv.frame(x + 20, y + 12, w - 40, h - 24, WHITE, 2)
        cv.hline(x + 20, y + h // 2, w - 40, WHITE)
        cv.vline(x + w // 2, y + 12, h - 24, WHITE)
        cv.circle(x + w // 2 - 40, y + h // 2 - 12, 9, (230, 220, 60))
    elif sid == 14:  # race car, Lusail
        cv.rect(x, y, w, h, SKY)
        cv.rect(x, y + h - 22, w, 22, (60, 60, 60))
        cv.hline(x, y + h - 12, w, WHITE)
        cx, cy = x + w // 2 - 60, y + h - 52
        cv.poly([(cx, cy + 18), (cx + 14, cy), (cx + 86, cy), (cx + 120, cy + 18)], RED)
        cv.rect(cx + 30, cy - 12, 46, 14, RED)
        cv.circle(cx + 26, cy + 18, 11, INK)
        cv.circle(cx + 92, cy + 18, 11, INK)
        for i in range(3):
            cv.hline(x + 8, cy + 2 + i * 7, 30, WHITE)
    cv.reset_clip()


# ---------------------------------------------------------------- layout

M = 16
CW = W - 2 * M  # 992
REGION_ORDER = ["EUROPE", "MIDDLE EAST", "EAST ASIA", "S. ASIA", "SE ASIA",
                "N. AMERICA", "LATIN AM.", "AFRICA", "OCEANIA", "CAUCASUS",
                "N. ASIA", "SPACE"]


def region_counts():
    counts = {r: 0 for r in REGION_ORDER}
    for s in HEROES + PANELS:
        counts[s[2]] += 1
    for _, _, r, _ in LIST:
        counts[r] += 1
    return counts


def draw_hero(cv, x, y, w, h, st):
    n, place, region, field, tag, headline, body, why, source, _, _ = st
    cv.rect(x, y, w, h, PANEL)
    cv.frame(x, y, w, h, INK)
    scene(cv, n, x + 3, y + 3, w - 6, 88)
    number_badge(cv, x + 8, y + 8, n)
    draw_text(cv, x + 8, y + 95, place + " · " + field, 1, RED)
    draw_tag(cv, x + w - 8, y + 94, tag)
    hl = wrap(headline, w - 16, 2)
    assert len(hl) <= 3, (n, hl)
    yy = draw_block(cv, x + 8, y + 106, hl, 2, INK, 15)
    bl = wrap(body, w - 16, 1)
    assert len(bl) <= 3, (n, bl)
    yy = draw_block(cv, x + 8, yy + 3, bl, 1, INK, 9)
    wl = wrap("WHY IT MATTERS: " + why, w - 16, 1)
    assert len(wl) <= 2, (n, wl)
    draw_block(cv, x + 8, yy + 3, wl, 1, GREY, 9)
    draw_text(cv, x + 8, y + h - 11, source, 1, GREY)


def draw_panel(cv, x, y, w, h, st):
    n, place, region, field, tag, headline, body, source, _, _ = st
    cv.rect(x, y, w, h, PANEL)
    cv.frame(x, y, w, h, INK)
    scene(cv, n, x + 3, y + 3, w - 6, 41)
    number_badge(cv, x + 7, y + 7, n)
    draw_text(cv, x + 8, y + 48, place + " · " + field, 1, RED)
    draw_tag(cv, x + w - 8, y + 47, tag)
    hl = wrap(headline, w - 16, 2)
    assert len(hl) <= 2, (n, hl)
    yy = draw_block(cv, x + 8, y + 59, hl, 2, INK, 15)
    bl = wrap(body, w - 16, 1)
    assert len(bl) <= 2, (n, bl)
    draw_block(cv, x + 8, yy + 2, bl, 1, INK, 9)
    draw_text(cv, x + 8, y + h - 11, source, 1, GREY)


CONTINENTS = [
    [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-80, 73), (-60, 60),
     (-55, 47), (-70, 42), (-75, 35), (-80, 26), (-90, 21), (-97, 16),
     (-105, 20), (-115, 28), (-125, 40), (-150, 60)],
    [(-80, 10), (-60, 8), (-50, 0), (-35, -8), (-40, -22), (-48, -28),
     (-58, -35), (-70, -40), (-73, -50), (-70, -55), (-75, -35), (-80, -15)],
    [(-10, 36), (-9, 43), (0, 44), (3, 50), (8, 55), (12, 58), (18, 56),
     (21, 55), (28, 60), (30, 70), (40, 68), (45, 60), (40, 50), (30, 45),
     (28, 40), (23, 36), (18, 40), (12, 44), (8, 38), (3, 37), (-2, 37)],
    [(-6, 35), (0, 36), (10, 37), (20, 32), (32, 31), (35, 28), (43, 12),
     (51, 11), (48, 0), (40, -10), (35, -18), (32, -28), (28, -33),
     (20, -35), (15, -27), (12, -18), (9, -2), (9, 4), (-8, 5), (-15, 11),
     (-17, 15), (-10, 30)],
    [(40, 68), (60, 70), (80, 73), (100, 77), (120, 73), (140, 72),
     (160, 70), (178, 66), (170, 60), (162, 56), (158, 52), (142, 50),
     (140, 40), (135, 35), (130, 33), (127, 35), (122, 38), (120, 30),
     (115, 22), (108, 18), (105, 10), (100, 8), (98, 15), (95, 20),
     (90, 22), (85, 20), (80, 15), (76, 8), (72, 20), (65, 25), (60, 25),
     (55, 26), (50, 29), (48, 30), (43, 35), (40, 40), (38, 45), (40, 55),
     (42, 60)],
    [(113, -22), (114, -30), (115, -35), (120, -34), (124, -33), (129, -32),
     (132, -32), (135, -35), (137, -35), (140, -38), (142, -38), (145, -38),
     (147, -39), (150, -37), (153, -32), (153, -27), (150, -22), (146, -19),
     (142, -15), (142, -11), (137, -12), (135, -15), (132, -12), (130, -13),
     (126, -14), (122, -17), (118, -20)],
]

# pin nudges (dx, dy) where pins would overlap: the Europe cluster, Gaza /
# Jerusalem, and Riyadh / Lusail / Hormuz sit within a few pixels of each
# other at this scale, so each pin is fanned out with a leader line back
# to its true position.
PIN_NUDGE = {1: (-20, 14), 11: (-4, -16), 13: (16, -6), 12: (20, 8),
             9: (20, -12), 5: (-16, -14), 8: (16, 14), 7: (-18, 10),
             14: (18, -10), 2: (10, 20)}


def draw_map(cv, x, y, w, h):
    cv.rect(x, y, w, h, PANEL)
    cv.frame(x, y, w, h, INK)
    draw_text(cv, x + 8, y + 5, "WHERE IT HAPPENED", 1, RED)
    mx, my, mw, mh = x + 4, y + 16, w - 8, h - 30
    cv.rect(mx, my, mw, mh, (214, 226, 236))

    def proj(lon, lat):
        return (int(mx + (lon + 170) / 360 * mw),
                int(my + (75 - lat) / 130 * mh))

    for cont in CONTINENTS:
        pts = [proj(lon, lat) for lon, lat in cont]
        cv.poly(pts, MAPLAND)
        for i in range(len(pts)):
            cv.line(pts[i][0], pts[i][1], pts[(i + 1) % len(pts)][0],
                    pts[(i + 1) % len(pts)][1], GREY)
    for st in HEROES + PANELS:
        n, lat, lon = st[0], st[-2], st[-1]
        px, py = proj(lon, lat)
        dx, dy = PIN_NUDGE.get(n, (0, 0))
        nx, ny = px + dx, py + dy
        if (dx, dy) != (0, 0):
            cv.line(px, py, nx, ny, RED)
        cv.circle(nx, ny, 6, RED, fill=True)
        cv.circle(nx, ny, 6, WHITE, fill=False)
        draw_text(cv, nx, ny - 3, str(n), 1, WHITE, align="c")
    draw_text(cv, x + 8, y + h - 11, "pins = pictured stories 1-14", 1, GREY)


def build():
    cv = Canvas(W, H, PAPER)
    # top bar
    draw_text(cv, M, 10, "THE WORLD IN ONE DAY", 1, INK)
    draw_text(cv, W - M, 10, "40 DATED STORIES · 12 REGIONS · ALL FROM SUNDAY 29 NOVEMBER 2026",
              1, INK, align="r")
    cv.rect(M, 28, CW, 2, INK)
    # masthead
    draw_text(cv, W // 2, 40, "Sunday 29 November 2026", 5, INK, align="c")
    draw_text(cv, W // 2, 84, "Spain votes · Hormuz mine claim · Taiwan final count",
              2, RED, align="c")
    # key figures
    fw = (CW - 5 * 4) // 6
    for i, (val, lab) in enumerate(FIGURES):
        bx = M + i * (fw + 4)
        cv.rect(bx, 100, fw, 48, PANEL)
        cv.frame(bx, 100, fw, 48, INK)
        draw_text(cv, bx + fw // 2, 106, val, 2, RED, align="c")
        ll = wrap(lab, fw - 10, 1)
        draw_block(cv, bx + 5, 126, ll, 1, INK, 9)
    # region bar
    counts = region_counts()
    assert sum(counts.values()) == 40, counts
    rx = M
    for r in REGION_ORDER:
        if counts[r] == 0:
            continue
        label = r + " " + str(counts[r])
        cw = text_w(label, 1) + 12
        cv.rect(rx, 152, cw, 18, REGION_COLORS[r])
        draw_text(cv, rx + 6, 157, label, 1, WHITE)
        rx += cw + 4
    # UTC strip
    cv.rect(M, 174, CW, 16, DARKBAR)
    draw_text(cv, W // 2, 177, UTC_STRIP, 1, WHITE, align="c")
    # heroes
    hw = (CW - 2 * 7) // 3
    for i, st in enumerate(HEROES):
        draw_hero(cv, M + i * (hw + 7), 194, hw, 222, st)
    # pictured panels, three rows of four
    pw, ph = 242, 124
    for i, st in enumerate(PANELS[:4]):
        draw_panel(cv, M + i * (pw + 8), 422, pw, ph, st)
    for i, st in enumerate(PANELS[4:8]):
        draw_panel(cv, M + i * (pw + 8), 552, pw, ph, st)
    for i, st in enumerate(PANELS[8:11]):
        draw_panel(cv, M + i * (pw + 8), 682, pw, ph, st)
    draw_map(cv, M + 3 * (pw + 8), 682, pw, ph)
    # numbered list
    draw_text(cv, M, 814, "ALSO ON SUNDAY 29 NOVEMBER — 26 MORE DATED STORIES", 1, RED)
    draw_text(cv, W - M, 814, "numbers 15-40 · every item names its source", 1, GREY, align="r")
    cv.hline(M, 826, CW, INK)
    for j, (n, place, region, item) in enumerate(LIST):
        col = 0 if j < 13 else 1
        row = j if j < 13 else j - 13
        lx = M if col == 0 else M + 500
        line = str(n) + " " + place + " — " + item
        assert text_w(line, 1) <= 486, (n, len(line), line)
        draw_text(cv, lx, 832 + row * 9, line, 1, INK)
    # date-check footer
    cv.rect(M, 954, 92, 62, RED)
    draw_text(cv, M + 8, 968, "DATE", 2, WHITE)
    draw_text(cv, M + 8, 986, "CHECK", 2, WHITE)
    footer = ("CONFIRMED: official count or several outlets · OFFICIAL: an official count · "
              "REPORTED: one outlet or witnesses · CLAIM: one side's word. Every story happened "
              "or was first reported on Sunday 29 November 2026 (UTC), or was confirmed overnight "
              "into Sunday. Saturday's votes and counts, confirmed Sunday: Taiwan, Victoria, the "
              "Myanmar strikes, the LA quake, the Kunar blast, Macy's parade. Left out as other "
              "days' news: the Hormuz tanker blasts of 25 Nov · the Binance theft itself (29 Oct) · "
              "the Myanmar genocide ruling (19 Nov). Still to come: Spain's result, the Davis Cup "
              "and the Qatar Grand Prix. Scenes are drawings, not photographs.")
    fl = wrap(footer, W - M - (M + 100), 1)
    assert len(fl) <= 7, len(fl)
    draw_block(cv, M + 100, 958, fl, 1, INK, 9)
    return cv


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    cv = build()
    data = encode_png(bytes(cv.px), W, H)
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes, %dx%d)" % (path, len(data), W, H))


if __name__ == "__main__":
    main()
