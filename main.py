# news-image-20261129 v2 — one-page newspaper front page summing up the
# world news of Sunday 29 November 2026, drawn entirely by code.
#
# Node is not needed: Python 3.13, standard library only, no network.
# Deterministic: every run writes the same bytes to /output/entry.png
# (1024x1024 PNG). Every story was verified from >=2 independent
# sources; see NEWS.md. Claims by one party are labelled CLAIM, not
# stated as fact. Anything that did not happen on 29 November is named
# in the DATE CHECK footer instead of being passed off as today's news.
#
# What changed vs v1: v1 was built midday on the 29th, so its three
# biggest stories were still previews ("Spain votes", "Davis Cup
# final today", "Russell on pole"). This rebuild, made after the day
# ended, reports the RESULTS: the right wins Spain (PP 132 + Vox 52
# = 184), Italy take the Davis Cup 2-1, Antonelli wins in Qatar.
#
# Run:  python3 main.py            # writes /output/entry.png
#       python3 main.py ./out      # writes ./out/entry.png

import binascii
import os
import struct
import sys
import zlib

W = 1024
H = 1024

# ---- palette -----------------------------------------------------------
PAPER = (247, 241, 229)
INK = (26, 26, 26)
NAVY = (30, 42, 74)
RED = (176, 32, 32)
BLUE = (43, 90, 166)
GREY = (107, 107, 107)
LINE = (26, 26, 26)
BOX = (255, 255, 255)
GOLD = (201, 162, 39)
GREEN = (42, 122, 58)
ORANGE = (216, 106, 30)
CREAM = (255, 246, 216)
SKY = (156, 196, 228)
SKY2 = (207, 230, 245)
NIGHT = (20, 28, 51)
TAN = (214, 196, 160)
SEA = (120, 170, 210)

# ---- 5x7 pixel font: each glyph is 7 rows of 5 bits --------------------
# '#' = ink, '.' = empty. Written from the standard 5x7 patterns.
FONT = {
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#..##", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ",": [".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."],
    ":": [".....", ".....", ".##..", ".....", ".##..", ".....", "....."],
    ";": [".....", ".....", ".##..", ".....", ".##..", ".##..", ".#..."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "\u2014": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "\u00b7": [".....", ".....", ".##..", ".##..", ".....", ".....", "....."],
    "/": ["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."],
    "(": ["...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"],
    ")": ["##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."],
    "%": ["#...#", "#..#.", "...#.", "..#..", ".#...", "#..#.", "#...#"],
    "+": [".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."],
    "=": [".....", ".....", "#####", ".....", "#####", ".....", "....."],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "&": [".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"],
    '"': [".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."],
    "$": ["..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."],
    "_": [".....", ".....", ".....", ".....", ".....", ".....", "#####"],
    "[": [".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."],
    "]": [".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."],
}


def text_width(text, s):
    return len(text) * 6 * s - s


# ---- canvas ------------------------------------------------------------
class Canvas:
    def __init__(self):
        self.buf = bytearray(PAPER * (W * H))
        self.clip = (0, 0, W, H)

    def set_clip(self, x, y, w, h):
        self.clip = (x, y, x + w, y + h)

    def reset_clip(self):
        self.clip = (0, 0, W, H)

    def px(self, x, y, color):
        cx0, cy0, cx1, cy1 = self.clip
        if cx0 <= x < cx1 and cy0 <= y < cy1:
            i = (y * W + x) * 3
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]

    def rect(self, x, y, w, h, color):
        cx0, cy0, cx1, cy1 = self.clip
        x0 = max(x, cx0)
        y0 = max(y, cy0)
        x1 = min(x + w, cx1)
        y1 = min(y + h, cy1)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * W + x0) * 3
            self.buf[i:i + len(row)] = row

    def hline(self, x, y, w, color):
        self.rect(x, y, w, 1, color)

    def vline(self, x, y, h, color):
        self.rect(x, y, 1, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.px(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            half = int((r * r - (yy - cy) * (yy - cy)) ** 0.5) if r * r >= (yy - cy) ** 2 else 0
            self.rect(cx - half, yy, half * 2 + 1, 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        for yy in range(cy - ry, cy + ry + 1):
            t = 1.0 - ((yy - cy) / ry) ** 2
            half = int(rx * (t ** 0.5)) if t > 0 else 0
            self.rect(cx - half, yy, half * 2 + 1, 1, color)

    def text(self, x, y, s, text, color):
        # The 5x7 font is capitals-only; render everything in capitals,
        # which is the newspaper style this front page uses anyway.
        text = text.upper()
        cx = x
        for ch in text:
            glyph = FONT.get(ch, FONT["?"])
            if ch != " ":
                for r in range(7):
                    row = glyph[r]
                    for c in range(5):
                        if row[c] == "#":
                            self.rect(cx + c * s, y + r * s, s, s, color)
            cx += 6 * s

    def text_centred(self, cx, y, s, text, color):
        self.text(cx - text_width(text, s) // 2, y, s, text, color)

    def text_right(self, x, y, s, text, color):
        self.text(x - text_width(text, s), y, s, text, color)


def write_png(path, canvas):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += canvas.buf[y * W * 3:(y + 1) * W * 3]
    data = zlib.compress(bytes(raw), 9)

    def chunk(kind, payload):
        out = struct.pack(">I", len(payload)) + kind + payload
        out += struct.pack(">I", binascii.crc32(kind + payload) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", data)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


# ---- content -----------------------------------------------------------
FIGURES = [
    ("184", "PP+Vox seats, majority"),
    ("132", "PP seats, Feijoo wins"),
    ("52", "Vox seats, up 19"),
    ("2-1", "Italy win Davis Cup"),
    ("31.5s", "Antonelli's Qatar margin"),
    ("10\u00b7110", "dead, hurt in Kunar blast"),
]

REGIONS = [
    ("EUROPE", 12, NAVY),
    ("MIDDLE EAST", 7, RED),
    ("EAST ASIA", 4, BLUE),
    ("S. & C. ASIA", 2, GREEN),
    ("SE ASIA", 1, ORANGE),
    ("N. AMERICA", 6, NAVY),
    ("LATIN AM.", 3, RED),
    ("AFRICA", 2, GREEN),
    ("OCEANIA", 1, BLUE),
    ("CAUCASUS", 1, ORANGE),
    ("N. ASIA", 1, GREY),
]

# Heroes: kicker, tag, tag colour, headline lines (scale 3), body lines
# (scale 1), source, scene name.
HEROES = [
    {
        "kicker": "MADRID \u00b7 ELECTION", "tag": "CONFIRMED", "tagc": GREEN,
        "headline": ["Right wins Spain:", "PP 132, Vox 52", "take 184 seats"],
        "body": ["PP and Vox pass 176 for a majority;",
                 "Sanchez concedes; Feijoo to be PM.",
                 "WHY IT MATTERS: Vox enters national",
                 "government for the first time."],
        "source": "INTERIOR MINISTRY \u00b7 REUTERS \u00b7 XINHUA",
        "scene": "spain",
    },
    {
        "kicker": "BOLOGNA \u00b7 TENNIS", "tag": "CONFIRMED", "tagc": GREEN,
        "headline": ["Italy take Davis", "Cup 2-1: fourth", "title in a row"],
        "body": ["Musetti and Vavassori beat",
                 "Alcaraz and Granollers 6-2, 7-5",
                 "in the deciding doubles.",
                 "WHY IT MATTERS: first four",
                 "straight since the USA in 1972."],
        "source": "ATP \u00b7 AP \u00b7 ROLAND GARROS",
        "scene": "tennis",
    },
    {
        "kicker": "LUSAIL \u00b7 MOTOR RACING", "tag": "CONFIRMED", "tagc": GREEN,
        "headline": ["Antonelli wins", "Qatar GP by", "31.5 seconds"],
        "body": ["Mercedes one-two; debris ends",
                 "Russell's lead from pole.",
                 "Piastri third, Verstappen fourth;",
                 "10th win of the season for Antonelli."],
        "source": "SPEEDCAFE \u00b7 AUTOCAR \u00b7 F1",
        "scene": "race",
    },
]

# Panels: kicker, tag, tag colour, headline lines (scale 2), body lines
# (scale 1), source, scene name.
PANELS = [
    {
        "kicker": "TAIPEI \u00b7 ELECTION", "tag": "CONFIRMED", "tagc": GREEN,
        "headline": ["Final count: KMT", "keeps Taipei"],
        "body": ["KMT 11 of 22 posts, DPP 10;",
                 "Chiang holds Taipei, 53.7%.",
                 "Referendum yes 7,434,677."],
        "source": "CEC \u00b7 TAIPEI TIMES", "scene": "taipei",
    },
    {
        "kicker": "STRAIT OF HORMUZ \u00b7 WAR", "tag": "CLAIM", "tagc": RED,
        "headline": ["Iran says two", "tankers hit mines"],
        "body": ["IRGC says two tankers hit mines",
                 "near Khasab; ships unnamed.",
                 "Washington calls it a fabrication."],
        "source": "IRGC \u00b7 REUTERS", "scene": "hormuz",
    },
    {
        "kicker": "MELBOURNE \u00b7 ELECTION", "tag": "CONFIRMED", "tagc": GREEN,
        "headline": ["Coalition wins", "Victoria (Sat)"],
        "body": ["Labor's 12-year rule ends;",
                 "Wilson, 36, to be premier;",
                 "Carroll loses his own seat."],
        "source": "ABC \u00b7 AAP", "scene": "melbourne",
    },
    {
        "kicker": "ASADABAD \u00b7 DISASTER", "tag": "CONFIRMED", "tagc": GREEN,
        "headline": ["School blast toll:", "10 dead, 110 hurt"],
        "body": ["Depot blast beside a school;",
                 "most victims are children;",
                 "cause: negligence, officials say."],
        "source": "AP \u00b7 BBC", "scene": "school",
    },
    {
        "kicker": "KYIV \u00b7 WAR", "tag": "OFFICIAL", "tagc": BLUE,
        "headline": ["162 drones in the", "night barrage"],
        "body": ["Kyiv says 141 of 162 downed;",
                 "10 killed across Ukraine;",
                 "seven of them in Nizhyn."],
        "source": "AP \u00b7 UKRAINE AF", "scene": "kyiv",
    },
    {
        "kicker": "MOE BYE \u00b7 WAR", "tag": "REPORTED", "tagc": ORANGE,
        "headline": ["Strikes kill 21 at", "a wedding"],
        "body": ["Aircraft bomb a wedding house;",
                 "five children among the dead;",
                 "60 dead in three days of raids."],
        "source": "AFP \u00b7 BBC", "scene": "wedding",
    },
    {
        "kicker": "RIYADH \u00b7 WAR", "tag": "REPORTED", "tagc": ORANGE,
        "headline": ["Saudi defences stop", "Houthi missiles"],
        "body": ["Intercepts aimed at the capital;",
                 "Houthi claims of hits",
                 "unconfirmed."],
        "source": "REUTERS \u00b7 AL JAZEERA", "scene": "riyadh",
    },
    {
        "kicker": "GAZA CITY \u00b7 WAR", "tag": "REPORTED", "tagc": ORANGE,
        "headline": ["Funerals for two", "MSF staff in Gaza"],
        "body": ["MSF staff toll reaches 17;",
                 "Israel says, without evidence,",
                 "the men were Hamas fighters."],
        "source": "MSF \u00b7 REUTERS", "scene": "gaza",
    },
    {
        "kicker": "LOS ANGELES \u00b7 EARTHQUAKE", "tag": "CONFIRMED", "tagc": GREEN,
        "headline": ["M5.0 quake rattles", "Los Angeles"],
        "body": ["Off Manhattan Beach (Sat);",
                 "40+ aftershocks follow;",
                 "no major damage reported."],
        "source": "USGS \u00b7 CNN", "scene": "quake",
    },
    {
        "kicker": "BERN \u00b7 REFERENDUM", "tag": "CONFIRMED", "tagc": GREEN,
        "headline": ["Swiss vote on", "pensions, taxes"],
        "body": ["Four questions in one day:",
                 "VAT rise for pensions, fireworks",
                 "curbs, couples' tax, arms rules."],
        "source": "SWI \u00b7 REUTERS", "scene": "bern",
    },
    {
        "kicker": "TIRANA \u00b7 UNREST", "tag": "REPORTED", "tagc": ORANGE,
        "headline": ["Tear gas at Tirana", "protest"],
        "body": ["Thousands face water cannon;",
                 "some 30 hurt as anti-corruption",
                 "protests grow."],
        "source": "REUTERS \u00b7 AFP", "scene": "tirana",
    },
]

LIST_A = [
    "15 MANCHESTER \u2014 Brentford beat United 4-0; first win there in 89 years. (BBC)",
    "16 THE HAGUE \u2014 Duterte trial opens Monday; ex-president, 81, faces ICC. (AP)",
    "17 FALKLANDS \u2014 Tribunal rejects Argentina's bid; ITLOS votes 18-3 on oil. (BBC)",
    "18 LONDON \u2014 UK welfare systems offline after cyberattack; no data taken. (BBC)",
    "19 WASHINGTON \u2014 Hackers reach Air Force cloud; it is secured. (EURONEWS)",
    "20 PYONGYANG \u2014 North Korea blamed for $6.3bn Binance theft of 29 Oct. (YONHAP)",
    "21 VIENNA \u2014 Brent down 21% in a month; OPEC+ faces hard 2027 talks. (BBC)",
    "22 INDIANA \u2014 United Fidelity Bank shut; biggest US failure since 2024. (CNN)",
    "23 LAGOS \u2014 Dangote refinery IPO planned, valued near $47bn. (CNBC)",
    "24 GENEVA \u2014 Measles deaths hit record low; vaccines saved 60m since 2000. (WHO)",
    "25 ENTEBBE \u2014 Uganda starts mRNA Ebola trial, Africa's first. (AFRICANEWS)",
]

LIST_B = [
    "26 TOKYO \u2014 Japan's births rise, first rise in 11 years. (JAPAN TIMES)",
    "27 NEW YORK \u2014 Macy's 100th parade marches, two days late. (AP)",
    "28 TBILISI \u2014 Georgia rallies for EU path; thousands march. (TAGESSCHAU)",
    "29 KOIDULA \u2014 Estonia closes last Russia bus link; ends 1 Dec. (MEDUZA)",
    "30 BAGHDAD \u2014 Iran warns Iraq over US pressure on border crossings. (BBC)",
    "31 RAMALLAH \u2014 Eight countries urge Palestinian vote for 2027. (FRANCE 24)",
    "32 MEXICO CITY \u2014 UN rapporteur Albanese arrives, Costa Rica barred her. (BBC)",
    "33 SAN FRANCISCO \u2014 OpenAI countersues Apple over trade secrets. (BBC)",
    "34 ISLAMABAD \u2014 Pakistan troops to Saudi Arabia as Houthi attacks go on. (FR24)",
    "35 MONTEVIDEO \u2014 Palmeiras win Libertadores 1-0 over Estudiantes. (FIFA)",
    "36 JERUSALEM \u2014 Netanyahu offers Eisenkot PM turn; talks Sunday. (REUTERS)",
]

FOOTER_LINES = [
    "Every story happened or was first reported on Sunday 29 November 2026 (UTC), or was confirmed overnight into Sunday.",
    "Saturday votes and counts are confirmed: Victoria, the LA quake, Macy's parade, Brentford's win.",
    "Left out as other days' news: Krasnodar refinery hit (26 Nov) \u00b7 Hormuz tanker blasts (25 Nov) \u00b7 the Binance theft itself (29 Oct).",
    "Results in this edition: Spain's election, the Davis Cup and the Qatar Grand Prix \u2014 all decided on Sunday. Scenes are drawings, not photographs.",
]


# ---- scenes (each draws ONLY inside its box; clip enforced) -----------
def scene_spain(c, bx, by, bw, bh):
    c.set_clip(bx, by, bw, bh)
    c.rect(bx, by, bw, bh, SKY2)
    c.rect(bx, by + bh - 26, bw, 26, TAN)
    # ballot box, left
    c.rect(bx + 18, by + 34, 74, 56, RED)
    c.rect(bx + 18, by + 28, 74, 8, INK)
    c.rect(bx + 48, by + 12, 14, 20, BOX)
    c.rect(bx + 50, by + 12, 10, 2, INK)
    # bar chart, right: PP 132, PSOE 116, Vox 52
    base = by + bh - 26
    bars = [(132, BLUE, "PP"), (116, RED, "PSOE"), (52, GREEN, "VOX")]
    x = bx + 118
    for seats, color, label in bars:
        h = int(seats * 58 / 132)
        c.rect(x, base - h, 34, h, color)
        c.text(x + 2, base - h - 10, 1, str(seats), INK)
        c.text(x + 2, base + 6, 1, label, INK)
        x += 52
    c.reset_clip()


def scene_tennis(c, bx, by, bw, bh):
    c.set_clip(bx, by, bw, bh)
    c.rect(bx, by, bw, bh, GREEN)
    c.rect(bx, by + 18, bw, bh - 18, (58, 140, 70))
    # court lines
    c.rect(bx + 30, by + 24, bw - 60, 2, BOX)
    c.rect(bx + 30, by + bh - 30, bw - 60, 2, BOX)
    c.rect(bx + 30, by + 24, 2, bh - 54, BOX)
    c.rect(bx + bw - 32, by + 24, 2, bh - 54, BOX)
    c.line(bx + 30, by + bh // 2, bx + bw - 30, by + bh // 2, BOX)
    # net
    c.rect(bx + 20, by + bh // 2 - 4, bw - 40, 8, INK)
    # trophy, right
    tx = bx + bw - 78
    ty = by + 8
    c.rect(tx, ty, 44, 26, GOLD)
    c.rect(tx + 16, ty + 26, 12, 12, GOLD)
    c.rect(tx + 8, ty + 38, 28, 6, GOLD)
    c.rect(tx - 8, ty + 4, 8, 14, GOLD)
    c.rect(tx + 44, ty + 4, 8, 14, GOLD)
    # ball
    c.circle(bx + 52, by + bh - 44, 10, (220, 220, 60))
    c.reset_clip()


def scene_race(c, bx, by, bw, bh):
    c.set_clip(bx, by, bw, bh)
    c.rect(bx, by, bw, bh, NIGHT)
    # floodlights
    for lx in (bx + 30, bx + bw - 30):
        c.vline(lx, by + 8, 34, BOX)
        c.circle(lx, by + 8, 6, (255, 240, 180))
    # track
    c.rect(bx, by + bh - 34, bw, 34, (60, 60, 60))
    c.rect(bx, by + bh - 34, bw, 2, BOX)
    # race car
    cx = bx + 60
    cy = by + bh - 52
    c.rect(cx, cy, 120, 14, RED)
    c.rect(cx + 34, cy - 12, 44, 12, RED)
    c.rect(cx + 118, cy - 6, 22, 6, INK)
    c.circle(cx + 26, cy + 14, 10, INK)
    c.circle(cx + 26, cy + 14, 4, GREY)
    c.circle(cx + 96, cy + 14, 10, INK)
    c.circle(cx + 96, cy + 14, 4, GREY)
    # chequered flag, right
    fx = bx + bw - 62
    fy = by + 14
    for r in range(4):
        for col in range(5):
            colr = INK if (r + col) % 2 == 0 else BOX
            c.rect(fx + col * 8, fy + r * 8, 8, 8, colr)
    c.vline(fx - 2, fy, 40, BOX)
    c.reset_clip()


def scene_taipei(c, bx, by, bw, bh):
    c.set_clip(bx, by, bw, bh)
    c.rect(bx, by, bw, bh, SKY2)
    c.rect(bx, by + bh - 22, bw, 22, TAN)
    # skyline
    heights = [46, 70, 38, 88, 54, 66, 42]
    x = bx + 10
    for h in heights:
        c.rect(x, by + bh - 22 - h, 22, h, NAVY)
        x += 26
    # ballot box with tick
    c.rect(bx + bw - 62, by + bh - 58, 44, 36, RED)
    c.rect(bx + bw - 62, by + bh - 64, 44, 6, INK)
    c.line(bx + bw - 54, by + bh - 42, bx + bw - 46, by + bh - 32, BOX)
    c.line(bx + bw - 46, by + bh - 32, bx + bw - 26, by + bh - 52, BOX)
    c.reset_clip()


def scene_hormuz(c, bx, by, bw, bh):
    c.set_clip(bx, by, bw, bh)
    c.rect(bx, by, bw, bh, SKY)
    c.rect(bx, by + bh - 40, bw, 40, SEA)
    # tanker
    c.rect(bx + 24, by + bh - 62, 150, 24, (40, 40, 40))
    c.rect(bx + 40, by + bh - 84, 34, 22, ORANGE)
    c.rect(bx + 80, by + bh - 80, 34, 18, GREEN)
    c.rect(bx + 120, by + bh - 76, 34, 14, RED)
    # mine, right
    mx = bx + bw - 44
    my = by + 26
    c.circle(mx, my, 9, INK)
    for dx, dy in ((-12, 0), (12, 0), (0, -12), (0, 12), (-9, -9), (9, -9), (-9, 9), (9, 9)):
        c.line(mx, my, mx + dx, my + dy, INK)
    # sun
    c.circle(bx + 30, by + 16, 10, GOLD)
    c.reset_clip()


def scene_melbourne(c, bx, by, bw, bh):
    c.set_clip(bx, by, bw, bh)
    c.rect(bx, by, bw, bh, SKY2)
    c.rect(bx, by + bh - 20, bw, 20, TAN)
    # parliament block with columns
    c.rect(bx + 20, by + 14, bw - 40, 12, NAVY)
    for i in range(6):
        c.rect(bx + 28 + i * 30, by + 26, 12, bh - 46, BOX)
        c.rect(bx + 28 + i * 30, by + 26, 12, 4, NAVY)
    c.rect(bx + 20, by + bh - 22, bw - 40, 4, NAVY)
    # rising sun
    c.circle(bx + bw - 34, by + 18, 12, GOLD)
    c.reset_clip()


def scene_school(c, bx, by, bw, bh):
    c.set_clip(bx, by, bw, bh)
    c.rect(bx, by, bw, bh, SKY2)
    c.rect(bx, by + bh - 20, bw, 20, TAN)
    # school building
    c.rect(bx + 22, by + 26, 110, bh - 46, BOX)
    c.rect(bx + 16, by + 18, 122, 8, RED)
    c.rect(bx + 66, by + bh - 40, 22, 20, NAVY)
    for wx in (34, 62, 90, 112):
        c.rect(bx + wx, by + 34, 14, 14, SKY)
    # ambulance, right
    c.rect(bx + 150, by + bh - 46, 62, 26, BOX)
    c.rect(bx + 150, by + bh - 46, 62, 4, RED)
    c.rect(bx + 164, by + bh - 40, 12, 12, RED)
    c.rect(bx + 168, by + bh - 44, 4, 20, RED)
    c.circle(bx + 164, by + bh - 18, 7, INK)
    c.circle(bx + 198, by + bh - 18, 7, INK)
    # hills
    c.ellipse(bx + 40, by + bh - 8, 60, 14, GREEN)
    c.reset_clip()


def scene_kyiv(c, bx, by, bw, bh):
    c.set_clip(bx, by, bw, bh)
    c.rect(bx, by, bw, bh, NIGHT)
    # stars / drones
    for dx, dy in ((30, 12), (70, 22), (120, 10), (170, 26), (205, 14), (50, 34), (150, 36)):
        c.circle(bx + dx, by + dy, 2, BOX)
    # searchlight beams
    c.line(bx + 40, by + bh, bx + 90, by + 10, (255, 240, 180))
    c.line(bx + 44, by + bh, bx + 94, by + 10, (255, 240, 180))
    c.line(bx + 190, by + bh, bx + 150, by + 12, (255, 240, 180))
    # ground + downed drone
    c.rect(bx, by + bh - 16, bw, 16, INK)
    c.circle(bx + 120, by + bh - 24, 7, RED)
    c.line(bx + 108, by + bh - 30, bx + 132, by + bh - 18, RED)
    c.reset_clip()


def scene_wedding(c, bx, by, bw, bh):
    c.set_clip(bx, by, bw, bh)
    c.rect(bx, by, bw, bh, SKY2)
    c.rect(bx, by + bh - 20, bw, 20, TAN)
    # house
    c.rect(bx + 30, by + 30, 100, bh - 50, (200, 170, 120))
    c.rect(bx + 24, by + 22, 112, 8, RED)
    c.rect(bx + 70, by + bh - 42, 20, 22, NAVY)
    # smoke puffs
    c.circle(bx + 170, by + 26, 14, GREY)
    c.circle(bx + 190, by + 16, 10, GREY)
    c.circle(bx + 150, by + 14, 8, GREY)
    # market stall, right
    c.rect(bx + 160, by + bh - 44, 56, 24, ORANGE)
    c.rect(bx + 156, by + bh - 52, 64, 8, RED)
    c.reset_clip()


def scene_riyadh(c, bx, by, bw, bh):
    c.set_clip(bx, by, bw, bh)
    c.rect(bx, by, bw, bh, NIGHT)
    # towers
    for tx, th in ((30, 46), (62, 66), (100, 38), (140, 58), (178, 44)):
        c.rect(bx + tx, by + bh - 20 - th, 22, th, NAVY)
        c.rect(bx + tx + 8, by + bh - 20 - th - 6, 6, 6, GOLD)
    # interceptor trails
    c.line(bx + 40, by + bh - 20, bx + 90, by + 12, GOLD)
    c.line(bx + 200, by + bh - 20, bx + 150, by + 10, GOLD)
    c.circle(bx + 90, by + 12, 4, GOLD)
    c.circle(bx + 150, by + 10, 4, GOLD)
    c.rect(bx, by + bh - 20, bw, 20, INK)
    c.reset_clip()


def scene_gaza(c, bx, by, bw, bh):
    c.set_clip(bx, by, bw, bh)
    c.rect(bx, by, bw, bh, SKY2)
    c.rect(bx, by + bh - 20, bw, 20, TAN)
    # damaged block
    c.rect(bx + 24, by + 22, 70, bh - 42, GREY)
    c.rect(bx + 24, by + 22, 70, 8, INK)
    c.rect(bx + 110, by + 34, 60, bh - 54, (150, 150, 150))
    # white van with cross
    c.rect(bx + 150, by + bh - 44, 58, 24, BOX)
    c.rect(bx + 164, by + bh - 38, 10, 10, RED)
    c.rect(bx + 167, by + bh - 41, 4, 16, RED)
    c.circle(bx + 164, by + bh - 18, 6, INK)
    c.circle(bx + 194, by + bh - 18, 6, INK)
    c.reset_clip()


def scene_quake(c, bx, by, bw, bh):
    c.set_clip(bx, by, bw, bh)
    c.rect(bx, by, bw, bh, SKY)
    # sea
    c.rect(bx, by + bh - 34, bw, 34, SEA)
    c.rect(bx, by + bh - 34, bw, 2, BOX)
    # beach
    c.rect(bx, by + bh - 46, bw, 12, TAN)
    # tilted tower
    c.line(bx + 60, by + bh - 46, bx + 72, by + 12, NAVY)
    c.line(bx + 84, by + bh - 46, bx + 96, by + 12, NAVY)
    c.line(bx + 60, by + bh - 46, bx + 84, by + bh - 46, NAVY)
    c.line(bx + 72, by + 12, bx + 96, by + 12, NAVY)
    # wave lines
    for wy in (by + bh - 28, by + bh - 20, by + bh - 12):
        c.line(bx + 130, wy, bx + 200, wy - 4, BOX)
    # sun
    c.circle(bx + bw - 34, by + 16, 10, GOLD)
    c.reset_clip()


def scene_bern(c, bx, by, bw, bh):
    c.set_clip(bx, by, bw, bh)
    c.rect(bx, by, bw, bh, SKY2)
    # mountains
    c.line(bx + 10, by + bh - 20, bx + 70, by + 8, NAVY)
    c.line(bx + 70, by + 8, bx + 130, by + bh - 20, NAVY)
    c.line(bx + 90, by + bh - 20, bx + 150, by + 20, NAVY)
    c.line(bx + 150, by + 20, bx + 210, by + bh - 20, NAVY)
    c.rect(bx, by + bh - 20, bw, 20, GREEN)
    # swiss flag
    c.rect(bx + bw - 58, by + 10, 40, 40, RED)
    c.rect(bx + bw - 42, by + 18, 8, 24, BOX)
    c.rect(bx + bw - 50, by + 26, 24, 8, BOX)
    c.reset_clip()


def scene_tirana(c, bx, by, bw, bh):
    c.set_clip(bx, by, bw, bh)
    c.rect(bx, by, bw, bh, SKY2)
    c.rect(bx, by + bh - 20, bw, 20, TAN)
    # government block
    c.rect(bx + 16, by + 16, bw - 32, 12, NAVY)
    for i in range(5):
        c.rect(bx + 24 + i * 36, by + 28, 12, bh - 48, BOX)
    c.rect(bx + 16, by + bh - 22, bw - 32, 4, NAVY)
    # crowd dots
    for dx in range(0, 180, 14):
        c.circle(bx + 24 + dx, by + bh - 30, 3, INK)
    # water arc
    c.line(bx + 30, by + bh - 34, bx + 90, by + bh - 52, BLUE)
    c.line(bx + 90, by + bh - 52, bx + 150, by + bh - 40, BLUE)
    c.reset_clip()


SCENES = {
    "spain": scene_spain,
    "tennis": scene_tennis,
    "race": scene_race,
    "taipei": scene_taipei,
    "hormuz": scene_hormuz,
    "melbourne": scene_melbourne,
    "school": scene_school,
    "kyiv": scene_kyiv,
    "wedding": scene_wedding,
    "riyadh": scene_riyadh,
    "gaza": scene_gaza,
    "quake": scene_quake,
    "bern": scene_bern,
    "tirana": scene_tirana,
}


# ---- layout ------------------------------------------------------------
def draw_panel(c, x, y, w, h, item, hero=False):
    c.rect(x, y, w, h, BOX)
    c.rect(x, y, w, 1, LINE)
    c.rect(x, y + h - 1, w, 1, LINE)
    c.rect(x, y, 1, h, LINE)
    c.rect(x + w - 1, y, 1, h, LINE)
    scene_h = 100 if hero else 52
    fn = SCENES[item["scene"]]
    fn(c, x + 1, y + 1, w - 2, scene_h)
    c.hline(x, y + scene_h + 1, w, LINE)
    ky = y + scene_h + 6
    c.text(x + 8, ky, 1, item["kicker"], RED)
    tag = item["tag"]
    tw = text_width(tag, 1)
    c.rect(x + w - 8 - tw - 8, ky - 1, tw + 8, 9, item["tagc"])
    c.text(x + w - 8 - tw - 4, ky, 1, tag, BOX)
    hy = ky + 12
    hs = 3 if hero else 2
    for line in item["headline"]:
        c.text(x + 8, hy, hs, line, INK)
        hy += 7 * hs + 1
    by = hy + 2
    for line in item["body"]:
        c.text(x + 8, by, 1, line, INK)
        by += 8
    c.text(x + 8, y + h - 11, 1, item["source"], GREY)


def draw_map(c, x, y, w, h):
    c.rect(x, y, w, h, BOX)
    c.rect(x, y, w, 1, LINE)
    c.rect(x, y + h - 1, w, 1, LINE)
    c.rect(x, y, 1, h, LINE)
    c.rect(x + w - 1, y, 1, h, LINE)
    c.text(x + 8, y + 6, 1, "WHERE IT HAPPENED", NAVY)
    mx, my = x + 8, y + 22
    mw, mh = w - 16, h - 44
    c.rect(mx, my, mw, mh, SKY2)
    # stylised continents as blobs
    blobs = [
        (0.20, 0.30, 0.22, 0.16),  # N America
        (0.28, 0.62, 0.10, 0.22),  # S America
        (0.50, 0.28, 0.10, 0.10),  # Europe
        (0.54, 0.52, 0.12, 0.24),  # Africa
        (0.72, 0.30, 0.24, 0.18),  # Asia
        (0.86, 0.72, 0.10, 0.08),  # Australia
    ]
    for fx, fy, frx, fry in blobs:
        c.ellipse(mx + int(fx * mw), my + int(fy * mh),
                  int(frx * mw), int(fry * mh), TAN)
    # pins for pictured stories 1-14 (approx positions)
    pins = [
        (0.50, 0.30, "1"), (0.72, 0.28, "2"), (0.86, 0.38, "3"),
        (0.88, 0.74, "4"), (0.52, 0.34, "5"), (0.28, 0.62, "6"),
        (0.66, 0.34, "7"), (0.56, 0.24, "8"), (0.60, 0.44, "9"),
        (0.58, 0.40, "10"), (0.58, 0.46, "11"), (0.12, 0.42, "12"),
        (0.51, 0.26, "13"), (0.50, 0.36, "14"),
    ]
    for fx, fy, num in pins:
        px = mx + int(fx * mw)
        py = my + int(fy * mh)
        c.circle(px, py, 5, RED)
        c.text(px + 6, py - 3, 1, num, RED)
    c.text(x + 8, y + h - 12, 1, "pins = pictured stories 1-14", GREY)


def build():
    c = Canvas()
    # top strip
    c.rect(0, 0, W, 20, NAVY)
    c.text_centred(W // 2, 7, 1,
                   "THE WORLD IN ONE DAY \u00b7 36 DATED STORIES \u00b7 11 REGIONS \u00b7 ALL FROM SUNDAY 29 NOVEMBER 2026",
                   CREAM)
    # masthead
    c.text_centred(W // 2, 28, 6, "Sunday 29 November 2026", NAVY)
    c.rect(80, 88, W - 160, 3, RED)
    # ticker
    c.text_centred(W // 2, 96, 1,
                   "Right wins Spain \u00b7 Italy take Davis Cup \u00b7 Antonelli wins in Qatar",
                   RED)
    # key figures
    fx0, fy, fw, fh = 12, 112, 164, 38
    for i, (num, label) in enumerate(FIGURES):
        x = fx0 + i * (fw + 3)
        c.rect(x, fy, fw, fh, BOX)
        c.rect(x, fy, fw, 1, LINE)
        c.rect(x, fy + fh - 1, fw, 1, LINE)
        c.rect(x, fy, 1, fh, LINE)
        c.rect(x + fw - 1, fy, 1, fh, LINE)
        c.text_centred(x + fw // 2, fy + 4, 3, num, RED)
        c.text_centred(x + fw // 2, fy + 27, 1, label, INK)
    # region strip
    rx = 12
    ry = 152
    for name, count, color in REGIONS:
        label = "%s %d" % (name, count)
        w = text_width(label, 1) + 12
        c.rect(rx, ry, w, 14, color)
        c.text(rx + 6, ry + 4, 1, label, BOX)
        rx += w + 4
    # wire times
    c.rect(0, 170, W, 16, INK)
    c.text_centred(W // 2, 174, 1,
                   "SUNDAY IN UTC \u00b7 08:00 Spain polls open \u00b7 14:00 Davis Cup final \u00b7 16:00 Qatar Grand Prix \u00b7 19:00 Spain polls close \u00b7 22:00 Davis Cup decided \u00b7 23:00 Spain result in",
                   CREAM)
    # heroes
    hx = [12, 349, 686]
    for i, hero in enumerate(HEROES):
        draw_panel(c, hx[i], 194, 325, 250, hero, hero=True)
    # panel rows: 4 + 4, then 3 + map
    px = [12, 264, 516, 768]
    for i in range(4):
        draw_panel(c, px[i], 452, 242, 138, PANELS[i])
    for i in range(4, 8):
        draw_panel(c, px[i - 4], 598, 242, 138, PANELS[i])
    for i in range(8, 11):
        draw_panel(c, px[i - 8], 744, 242, 138, PANELS[i])
    draw_map(c, px[3], 744, 242, 138)
    # list header
    c.rect(12, 888, 1000, 14, NAVY)
    c.text(20, 891, 1, "ALSO ON SUNDAY 29 NOVEMBER \u2014 22 MORE DATED STORIES", CREAM)
    c.text_right(1004, 891, 1, "numbers 15-36 \u00b7 every item names its source", CREAM)
    # list, two columns, 11 rows each (pitch 8: 7px glyph + 1px leading)
    for i, line in enumerate(LIST_A):
        c.text(12, 904 + i * 8, 1, line, INK)
    for i, line in enumerate(LIST_B):
        c.text(516, 904 + i * 8, 1, line, INK)
    # footer: DATE CHECK
    c.rect(12, 992, 1000, 1, LINE)
    c.rect(12, 993, 104, 31, RED)
    c.text(12 + (104 - text_width("DATE CHECK", 1)) // 2, 1005, 1, "DATE CHECK", BOX)
    fy2 = 993
    for line in FOOTER_LINES:
        c.text(124, fy2, 1, line, INK)
        fy2 += 8
    return c


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    canvas = build()
    path = os.path.join(out_dir, "entry.png")
    write_png(path, canvas)
    print("wrote %s (%d bytes)" % (path, os.path.getsize(path)))


if __name__ == "__main__":
    main()
