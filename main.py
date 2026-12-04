#!/usr/bin/env python3
"""news-image-20261204: "Friday 4 December 2026" world-news poster.

Draws a 1024x1024 newspaper-style image entirely from code:
self-written PNG encoder, rasterizer and a hand-built 5x8 bitmap font.
Python 3 standard library only. No assets, no randomness, no clock:
two runs produce byte-identical output.

Date is a hardcoded constant. Every story was verified against
publication dates of 4 December 2026 (event date or first report
date in the outlet's own timezone); nothing unverified is included.
"""
import os
import struct
import zlib

DATE = "4 December 2026"
W, H = 1024, 1024

# ---------------------------------------------------------------- PNG ----
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def encode_png(rgb, w, h):
    """rgb: bytes of w*h*3. Returns PNG bytes (filter 0 per row)."""
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + _chunk(b"IEND", b""))


# -------------------------------------------------------------- canvas ---
class Canvas:
    def __init__(self, w, h, paper):
        self.w, self.h = w, h
        self.px = bytearray(paper * (w * h))

    def put(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = c

    def fill(self, x, y, w, h, c):
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + w, self.w), min(y + h, self.h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                self.px[base + (xx - x0) * 3: base + (xx - x0) * 3 + 3] = c

    def rect(self, x, y, w, h, c, t=1):
        self.fill(x, y, w, t, c)
        self.fill(x, y + h - t, w, t, c)
        self.fill(x, y, t, h, c)
        self.fill(x + w - t, y, t, h, c)

    def hline(self, x, y, w, c, t=1):
        self.fill(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.put(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, filled=False):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if filled:
                    if d <= r * r:
                        self.put(xx, yy, c)
                elif abs(d - r * r) <= r:
                    self.put(xx, yy, c)

    def poly(self, pts, c):
        """Fill a polygon with a scanline fill."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.fill(int(xs[i]), y, max(1, int(xs[i + 1]) - int(xs[i])), 1, c)


# --------------------------------------------------------- 5x8 font ------
# Each glyph: 8 rows of 5 bits ("1" = ink). Capitals sit on rows 0-6;
# row 7 holds descenders for g, j, p, q, y.
FONT = {
"A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001", "00000"),
"B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110", "00000"),
"C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110", "00000"),
"D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110", "00000"),
"E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111", "00000"),
"F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000", "00000"),
"G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111", "00000"),
"H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001", "00000"),
"I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110", "00000"),
"J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100", "00000"),
"K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001", "00000"),
"L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111", "00000"),
"M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001", "00000"),
"N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001", "00000"),
"O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110", "00000"),
"P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000", "00000"),
"Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101", "00000"),
"R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001", "00000"),
"S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110", "00000"),
"T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100", "00000"),
"U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110", "00000"),
"V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100", "00000"),
"W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001", "00000"),
"X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001", "00000"),
"Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100", "00000"),
"Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111", "00000"),
}
FONT.update({
"a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111", "00000"),
"b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110", "00000"),
"c": ("00000", "00000", "01110", "10000", "10000", "10001", "01110", "00000"),
"d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111", "00000"),
"e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110", "00000"),
"f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000", "00000"),
"g": ("00000", "00000", "01111", "10001", "10001", "01111", "00001", "01110"),
"h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001", "00000"),
"i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110", "00000"),
"j": ("00010", "00000", "00110", "00010", "00010", "00010", "10010", "01100"),
"k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010", "00000"),
"l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110", "00000"),
"m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101", "00000"),
"n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001", "00000"),
"o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110", "00000"),
"p": ("00000", "00000", "11110", "10001", "10001", "11110", "10000", "10000"),
"q": ("00000", "00000", "01111", "10001", "10001", "01111", "00001", "00001"),
"r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000", "00000"),
"s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110", "00000"),
"t": ("01000", "01000", "11100", "01000", "01000", "01001", "00110", "00000"),
"u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101", "00000"),
"v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100", "00000"),
"w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010", "00000"),
"x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001", "00000"),
"y": ("00000", "00000", "10001", "10001", "01011", "00101", "00010", "01100"),
"z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111", "00000"),
"0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110", "00000"),
"1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110", "00000"),
"2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111", "00000"),
"3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110", "00000"),
"4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010", "00000"),
"5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110", "00000"),
"6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110", "00000"),
"7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000", "00000"),
"8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110", "00000"),
"9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100", "00000"),
" ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000", "00000"),
".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100", "00000"),
",": ("00000", "00000", "00000", "00000", "00000", "01100", "00100", "01000"),
"-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000", "00000"),
":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000", "00000"),
";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000", "00000"),
"'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000", "00000"),
"(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010", "00000"),
")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000", "00000"),
"/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000", "00000"),
"&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101", "00000"),
"%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011", "00000"),
"+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000", "00000"),
"=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000", "00000"),
"!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100", "00000"),
"?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100", "00000"),
"$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100", "00000"),
"~": ("00000", "00000", "00000", "01001", "10110", "01001", "00000", "00000"),
})


# ----------------------------------------------------------- text --------
def text_w(s, scale):
    return len(s) * 6 * scale


def draw_text(cv, x, y, s, scale, color):
    """Draw string s at (x, y); glyph cell 5x8 scaled. Unknown chars -> space."""
    cx = x
    for ch in s:
        g = FONT.get(ch, FONT[" "])
        for row in range(8):
            bits = g[row]
            for col in range(5):
                if bits[col] == "1":
                    cv.fill(cx + col * scale, y + row * scale, scale, scale, color)
        cx += 6 * scale
    return cx


def draw_text_centered(cv, x, w, y, s, scale, color):
    draw_text(cv, x + (w - text_w(s, scale)) // 2, y, s, scale, color)


def wrap_text(s, max_chars):
    """Greedy word wrap returning a list of lines, each <= max_chars."""
    lines, cur = [], ""
    for word in s.split(" "):
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= max_chars:
            cur += " " + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_chip(cv, x, y, s, scale, fg, bg):
    """Small filled tag with text, e.g. REPORTED / CLAIM."""
    pad = 3 * scale
    w = text_w(s, scale) + 2 * pad
    h = 8 * scale + 2 * pad
    cv.fill(x, y, w, h, bg)
    draw_text(cv, x + pad, y + pad, s, scale, fg)
    return w


# --------------------------------------------------------- content -------
# Every item: (region, headline, kind)  kind "R" = reported, "C" = claim.
# Verified against publication dates of 4 Dec 2026 (event date or first
# report in the outlet's own timezone). Unverifiable items were dropped.
STORIES = [
    ("North Korea", "Kim home after first China state visit in 44 years", "R"),
    ("South Korea", "Car recalls begin for 94,584 vehicles", "R"),
    ("Australia", "1 in 3 workers faced online abuse at work", "R"),
    ("Australia", "NBN Co awards A$690m apartment fibre contracts", "R"),
    ("Australia", "Union fights NSW native timber shutdown", "R"),
    ("Australia", "Leishman opens Australian Open with 66", "R"),
    ("Australia", "Two claim share of $150m Powerball draw", "R"),
    ("Australia", "Matildas target last 16 ahead of World Cup draw", "R"),
    ("Australia", "Volunteers honoured ahead of Volunteer Day", "R"),
    ("Australia", "James Bell returns to AFL list", "R"),
    ("Malaysia", "Wong visits Ipoh for leaders retreat, Dec 4-5", "R"),
    ("Singapore", "More disabled people finding jobs, earning more", "R"),
    ("Singapore", "170 special-needs runners in marathon 10km", "R"),
    ("Singapore", "Doctor treats babies with cancer, runs trials", "R"),
    ("Taiwan", "CTi News pulls fake PM Wong video after probe", "R"),
    ("Japan", "Births up 0.4% in H1, first rise in 11 years", "R"),
    ("Indonesia", "Traditional games make comeback among adults", "R"),
    ("Thailand", "BTS arrive in Bangkok for 3 sold-out concerts", "R"),
    ("Malaysia", "Selangor reviews permits after Setia Alam floods", "R"),
    ("Malaysia", "Court raises jail term in Kepong knife riot", "R"),
    ("Romania", "President Dan rejects corruption-speech reading", "R"),
    ("Romania", "Health minister orders 20 more clinic inspections", "R"),
    ("Romania", "A13 road study contract signed for 98.7m lei", "R"),
    ("Romania", "18% plan to emigrate, 37% abroad want return", "R"),
    ("Romania", "Coalition row over broken 2027 budget promises", "R"),
    ("Romania", "Dan wants second term, says 2030 too far off", "R"),
    ("Romania", "Senate chief writes to German MPs after AfD attacks", "R"),
    ("Romania", "Man held after smashing 11 slot machines", "R"),
    ("Romania", "Bear approaches woman on sidewalk in Maramures", "R"),
    ("Kenya", "Diploma entry grade lowered from C+ to C", "R"),
    ("Kenya", "70% of Grade 11 textbooks unprinted over Sh7bn row", "R"),
    ("Denmark", "Ombudsman charges firms over TikTok ad with child", "R"),
    ("Denmark", "DKK 600m set for 2027 dental care", "R"),
    ("Netherlands", "Minister urges 125 states to shield ICC", "R"),
    ("Sweden", "Shop limits egg sales to 18+ to stop throwing", "R"),
    ("Singapore", "Home Improvement Programme 2 targets HDB flats", "R"),
    ("Venezuela", "Central bank eyes IMF Article IV by mid-2027", "C"),
    ("Netherlands", "Groningen glass house opens Dec 9 for charity", "R"),
]

REGIONS = ["North Korea", "South Korea", "Australia", "Malaysia", "Singapore",
           "Taiwan", "Japan", "Indonesia", "Thailand", "Romania", "Kenya",
           "Denmark", "Netherlands", "Sweden", "Venezuela"]

# Headlines: (text, tag, source). Numbers come from the reporting original.
HEADLINES = [
    ("KIM HOME AFTER FIRST CHINA STATE VISIT IN 44 YEARS", "REPORTED", "Reuters / KCNA"),
    ("KOREA CAR RECALLS BEGIN FOR 94,584 VEHICLES", "REPORTED", "Yonhap"),
    ("1 IN 3 AUSSIE WORKERS FACE ONLINE ABUSE AT WORK", "REPORTED", "eSafety survey"),
]

BRIEF_TEXT = ("Kim Jong Un crossed back into North Korea at dawn after a state visit "
                "to China, the first by a North Korean leader in 44 years. South Korea "
                "starts recalls of 94,584 vehicles from Friday over defects. 34% of "
                "Australian workers faced online abuse at work in the past three years; "
                "only 15% reported it.")

# 13 drawn scenes: (caption, key) - key selects the drawing routine.
SCENES = [
    ("TRAIN HOME", "train"),
    ("CAR RECALL", "car"),
    ("PHONE ABUSE", "phone"),
    ("FIBRE CREW", "tower"),
    ("TIMBER ROW", "tree"),
    ("GOLF 66", "golf"),
    ("POWERBALL", "ball"),
    ("MATILDAS", "football"),
    ("MARATHON", "runner"),
    ("FAKE VIDEO", "video"),
    ("BABY BOOM", "baby"),
    ("OLD GAMES", "games"),
    ("EGG LIMIT", "egg"),
]

# UTC timeline markers. Hours are the UTC equivalents of the local
# Dec 4 event times (Asia-Pacific Dec 4 daytime = early Dec 4 UTC);
# "~" marks an estimated hour inside the correct UTC window.
TIMELINE = [
    ("~00", "Korea recalls"),
    ("~01", "Wong Ipoh"),
    ("~03", "BTS Bangkok"),
    ("~05", "Leishman 66"),
    ("~07", "Powerball claim"),
]

# World-map hotspots: (lon, lat).
HOTSPOTS = [
    (125.7, 39.0), (127.0, 37.5), (151.2, -33.9), (103.8, 1.35),
    (101.7, 3.14), (139.7, 35.7), (121.6, 25.0), (106.8, -6.2),
    (100.5, 13.75), (26.1, 44.43), (36.8, -1.29), (12.57, 55.68),
    (4.9, 52.37), (18.07, 59.33), (-78.5, -0.22), (-66.9, 10.48),
]

CONTINENTS = [
    [(-168, 66), (-140, 70), (-125, 71), (-110, 68), (-95, 69), (-85, 66),
     (-80, 73), (-70, 62), (-55, 52), (-60, 46), (-70, 44), (-75, 35),
     (-80, 32), (-81, 25), (-90, 21), (-97, 16), (-105, 20), (-110, 23),
     (-120, 34), (-125, 40), (-125, 49), (-135, 58), (-155, 58),
     (-165, 60), (-168, 66)],
    [(-80, 9), (-72, 12), (-60, 8), (-52, 5), (-50, 0), (-44, -3),
     (-35, -8), (-40, -20), (-48, -27), (-58, -35), (-65, -41),
     (-70, -50), (-73, -54), (-70, -20), (-77, -12), (-80, -5), (-80, 9)],
    [(-17, 15), (-10, 31), (0, 36), (10, 37), (20, 32), (30, 31),
     (35, 28), (43, 12), (51, 11), (48, 0), (40, -10), (35, -18),
     (32, -26), (20, -35), (15, -27), (12, -18), (9, 4), (-8, 5), (-17, 15)],
    [(-10, 36), (-9, 43), (-2, 48), (0, 50), (3, 53), (8, 57), (10, 59),
     (18, 56), (21, 55), (24, 59), (30, 60), (30, 70), (25, 71),
     (18, 70), (12, 66), (5, 60), (5, 58), (0, 51), (-5, 50), (-10, 36)],
    [(30, 42), (30, 60), (30, 70), (40, 68), (60, 69), (70, 73),
     (90, 75), (110, 76), (130, 72), (150, 70), (170, 66), (178, 65),
     (170, 60), (162, 56), (158, 52), (142, 50), (140, 40), (135, 35),
     (130, 31), (127, 35), (122, 37), (120, 32), (118, 25), (110, 20),
     (108, 12), (105, 9), (100, 7), (98, 12), (95, 16), (92, 21),
     (88, 22), (86, 20), (80, 13), (77, 8), (75, 12), (72, 20),
     (66, 25), (62, 25), (57, 26), (52, 28), (50, 29), (48, 30),
     (44, 29), (40, 32), (36, 36), (33, 36), (30, 36), (30, 42)],
    [(114, -22), (114, -30), (115, -35), (124, -33), (129, -32),
     (132, -32), (136, -35), (140, -38), (147, -39), (150, -37),
     (153, -27), (153, -24), (146, -19), (142, -11), (137, -12),
     (135, -15), (132, -12), (126, -14), (122, -17), (114, -22)],
    [(-45, 60), (-30, 68), (-20, 70), (-25, 76), (-40, 80), (-55, 76),
     (-58, 70), (-53, 64), (-45, 60)],
]

SOURCES = ("Sources: Reuters, KCNA, Yonhap, eSafety, NBN Co, CNA, The Australian "
           "Herald, news-world.net, CGTN and outlet reports of 4 Dec 2026.")


# -------------------------------------------------------- drawing -------
PAPER = (247, 243, 232)
INK = (26, 26, 26)
RED = (179, 38, 30)
BLUE = (29, 78, 158)
GREEN = (46, 110, 62)
LAND = (216, 210, 188)
GREY = (120, 115, 100)


def draw_scene(cv, key, x, y, w, h):
    """One small hand-drawn sketch inside the box (x, y, w, h)."""
    cx, cy = x + w // 2, y + h // 2
    if key == "train":
        cv.fill(x + 2, y + 8, 44, 14, INK)
        cv.fill(x + 2, y + 4, 30, 4, INK)
        cv.fill(x + 38, y + 12, 4, 4, PAPER)
        cv.fill(x + 28, y + 12, 4, 4, PAPER)
        cv.fill(x + 18, y + 12, 4, 4, PAPER)
        cv.circle(x + 10, y + 24, 3, INK, True)
        cv.circle(x + 40, y + 24, 3, INK, True)
        cv.line(x, y + 27, x + w, y + 27, INK)
        cv.circle(x + 8, y + 2, 2, GREY, True)
        cv.circle(x + 14, y + 1, 1, GREY, True)
    elif key == "car":
        cv.fill(x + 4, y + 16, 44, 9, RED)
        cv.fill(x + 14, y + 8, 24, 8, RED)
        cv.fill(x + 18, y + 10, 7, 5, PAPER)
        cv.fill(x + 28, y + 10, 7, 5, PAPER)
        cv.circle(x + 13, y + 26, 4, INK, True)
        cv.circle(x + 39, y + 26, 4, INK, True)
        cv.line(x, y + 30, x + w, y + 30, INK)
    elif key == "phone":
        cv.fill(x + 18, y + 2, 20, 28, INK)
        cv.fill(x + 20, y + 5, 16, 20, PAPER)
        draw_text(cv, x + 23, y + 9, "@", 1, RED)
        cv.fill(x + 22, y + 20, 12, 2, RED)
        cv.fill(x + 22, y + 24, 8, 2, GREY)
    elif key == "tower":
        cv.line(x + 28, y + 2, x + 20, y + 30, INK)
        cv.line(x + 28, y + 2, x + 36, y + 30, INK)
        cv.line(x + 23, y + 14, x + 33, y + 14, INK)
        cv.line(x + 21, y + 22, x + 35, y + 22, INK)
        cv.circle(x + 28, y + 4, 3, RED, True)
        cv.line(x + 4, y + 8, x + 12, y + 4, BLUE)
        cv.line(x + 44, y + 8, x + 52, y + 4, BLUE)
    elif key == "tree":
        cv.fill(x + 26, y + 18, 4, 12, INK)
        cv.poly([(x + 28, y + 2), (x + 14, y + 20), (x + 42, y + 20)], GREEN)
        cv.poly([(x + 28, y + 8), (x + 18, y + 24), (x + 38, y + 24)], GREEN)
        cv.line(x + 44, y + 26, x + 52, y + 18, RED)
        cv.line(x + 52, y + 18, x + 48, y + 26, RED)
    elif key == "golf":
        cv.line(x, y + 28, x + w, y + 28, GREEN)
        cv.vline(x + 40, y + 4, 24, INK)
        cv.poly([(x + 40, y + 4), (x + 52, y + 8), (x + 40, y + 12)], RED)
        cv.circle(x + 14, y + 24, 4, PAPER, True)
        cv.circle(x + 14, y + 24, 4, INK)
        draw_text(cv, x + 6, y + 2, "66", 1, BLUE)
    elif key == "ball":
        cv.circle(cx, cy, 13, RED, True)
        cv.circle(cx, cy, 13, INK)
        draw_text(cv, cx - 9, cy - 4, "150", 1, PAPER)
        cv.fill(x + 4, y + 28, 10, 2, GREY)
        cv.fill(x + 42, y + 28, 10, 2, GREY)
    elif key == "football":
        cv.circle(cx, cy, 13, INK)
        cv.circle(cx, cy, 10, PAPER, True)
        cv.poly([(cx, cy - 5), (cx + 5, cy - 1), (cx + 3, cy + 5),
                 (cx - 3, cy + 5), (cx - 5, cy - 1)], INK)
        cv.line(cx - 10, cy - 4, cx - 5, cy - 2, INK)
        cv.line(cx + 10, cy - 4, cx + 5, cy - 2, INK)
    elif key == "runner":
        cv.circle(x + 28, y + 4, 4, INK, True)
        cv.line(x + 28, y + 9, x + 26, y + 19, INK)
        cv.line(x + 26, y + 12, x + 16, y + 16, INK)
        cv.line(x + 26, y + 12, x + 36, y + 8, INK)
        cv.line(x + 26, y + 19, x + 16, y + 28, INK)
        cv.line(x + 26, y + 19, x + 38, y + 26, INK)
        cv.line(x, y + 30, x + w, y + 30, GREY)
    elif key == "video":
        cv.rect(x + 8, y + 4, 40, 24, INK, 2)
        cv.poly([(x + 22, y + 10), (x + 22, y + 22), (x + 36, y + 16)], RED)
        cv.line(x + 40, y + 2, x + 52, y + 12, RED)
        cv.line(x + 52, y + 2, x + 40, y + 12, RED)
    elif key == "baby":
        cv.circle(cx, cy - 2, 9, INK)
        cv.circle(cx - 3, cy - 4, 1, PAPER, True)
        cv.circle(cx + 3, cy - 4, 1, PAPER, True)
        cv.line(cx - 3, cy + 2, cx + 3, cy + 2, PAPER)
        cv.line(cx + 9, cy - 10, cx + 13, cy - 13, INK)
        cv.circle(cx + 14, cy - 14, 2, RED, True)
        cv.fill(cx - 12, cy + 9, 24, 3, BLUE)
    elif key == "games":
        cv.line(x + 10, y + 26, x + 46, y + 26, GREY)
        cv.line(x + 14, y + 26, x + 14, y + 8, INK)
        cv.line(x + 42, y + 26, x + 42, y + 8, INK)
        cv.line(x + 14, y + 8, x + 28, y + 2, INK)
        cv.line(x + 42, y + 8, x + 28, y + 2, INK)
        cv.circle(x + 28, y + 18, 4, RED, True)
    elif key == "egg":
        cv.circle(cx, cy, 11, PAPER, True)
        cv.circle(cx, cy, 11, INK)
        cv.fill(cx - 6, cy - 3, 12, 2, RED)
        draw_text(cv, cx - 9, cy + 5, "18+", 1, RED)


def draw_map(cv, x0, y0, w, h):
    def mx(lon):
        return int(x0 + (lon + 180.0) / 360.0 * w)
    def my(lat):
        return int(y0 + (85.0 - lat) / 145.0 * h)
    for cont in CONTINENTS:
        cv.poly([(mx(lon), my(lat)) for lon, lat in cont], LAND)
    cv.rect(x0, y0, w, h, BLUE, 1)
    for lon, lat in HOTSPOTS:
        hx, hy = mx(lon), my(lat)
        cv.circle(hx, hy, 4, PAPER, True)
        cv.circle(hx, hy, 3, RED, True)


def draw_timeline(cv, x0, y0, w):
    """Full 00-24 UTC bar; markers cluster in the early hours."""
    bar_y = y0 + 26
    cv.hline(x0, bar_y, w, INK, 2)
    for hr in (0, 4, 8, 12, 16, 20, 24):
        tx = x0 + hr * w // 24
        cv.vline(tx, bar_y - 4, 9, INK)
        lab = "%02d" % hr
        draw_text(cv, tx - 6 if hr < 24 else tx - 12, bar_y + 8, lab, 1, INK)
    for i, (hh, label) in enumerate(TIMELINE):
        hr = int(hh[1:])
        mx = x0 + hr * w // 24
        cv.circle(mx, bar_y, 4, RED, True)
        cv.circle(mx, bar_y, 4, INK)
        text = hh + " " + label
        lx = mx - 6
        if lx + text_w(text, 1) > x0 + w:
            lx = x0 + w - text_w(text, 1)
        if i % 2 == 0:
            cv.vline(mx, bar_y - 14, 12, RED)
            draw_text(cv, lx, y0 + 8, text, 1, INK)
        else:
            cv.vline(mx, bar_y + 2, 12, RED)
            draw_text(cv, lx, bar_y + 18, text, 1, INK)
    draw_text(cv, x0, y0 - 12, "TIMELINE - ALL TIMES UTC (HOURS ARE ESTIMATES, MARKED ~)", 1, INK)


# ----------------------------------------------------------- layout ------
def build():
    cv = Canvas(W, H, PAPER)
    # ---- top bar ----
    draw_text(cv, 16, 18, "FRIDAY 4 DECEMBER 2026", 4, INK)
    draw_text(cv, 1008 - text_w("WORLD NEWS IN ONE IMAGE", 2), 26,
              "WORLD NEWS IN ONE IMAGE", 2, RED)
    cv.hline(16, 56, 992, INK, 2)
    # ---- recipe ----
    draw_text(cv, 16, 62, "38 DATED STORIES - 15 REGIONS - 13 DRAWN SCENES", 2, INK)
    draw_text(cv, 16, 82, "WORLD MAP - UTC TIMELINE - DATE CHECK - ALL TIMES UTC", 2, GREY)
    cv.hline(16, 102, 992, INK, 1)
    # ---- headlines ----
    y = 110
    for i, (text, tag, source) in enumerate(HEADLINES):
        cv.fill(16, y, 26, 26, RED)
        draw_text(cv, 16 + (26 - text_w(str(i + 1), 2)) // 2, y + 5, str(i + 1), 2, PAPER)
        draw_text(cv, 50, y + 1, text, 3, INK)
        cw = draw_chip(cv, 50, y + 28, tag, 1, PAPER, RED)
        draw_text(cv, 50 + cw + 8, y + 29, "Source: " + source, 1, GREY)
        y += 46
    cv.hline(16, 250, 992, INK, 1)
    # ---- in brief ----
    draw_text(cv, 16, 258, "IN BRIEF", 2, RED)
    lines = wrap_text(BRIEF_TEXT, 82)
    by = 278
    for ln in lines:
        draw_text(cv, 16, by, ln, 2, INK)
        by += 20
    cv.hline(16, 362, 992, INK, 1)
    # ---- world map ----
    draw_text(cv, 16, 368, "WORLD MAP - RED DOT = A STORY LOCATION", 1, INK)
    draw_map(cv, 16, 380, 992, 52)
    cv.hline(16, 438, 992, INK, 1)
    # ---- drawn scenes ----
    draw_text(cv, 16, 444, "DRAWN SCENES - 13 SKETCHES FROM THE DAY", 1, INK)
    cell = 992 // 13
    for i, (cap, key) in enumerate(SCENES):
        x = 16 + i * cell
        cv.rect(x + 2, 458, cell - 4, 34, GREY, 1)
        draw_scene(cv, key, x + 10, 460, cell - 20, 30)
        draw_text_centered(cv, x, cell, 496, cap, 1, INK)
    cv.hline(16, 508, 992, INK, 1)
    # ---- story index ----
    draw_text(cv, 16, 516, "THE DAY IN 38 STORIES - 15 REGIONS", 2, INK)
    half = (len(STORIES) + 1) // 2
    for col in range(2):
        cx = 16 + col * 500
        for r in range(half):
            idx = col * half + r
            if idx >= len(STORIES):
                break
            region, head, kind = STORIES[idx]
            line = "%d. 4 Dec - %s - %s" % (idx + 1, region, head)
            if kind == "C":
                line += " [CLAIM]"
            ry = 540 + r * 16
            draw_text(cv, cx, ry, line, 1, INK)
    cv.hline(16, 850, 992, INK, 1)
    # ---- UTC timeline ----
    draw_timeline(cv, 16, 868, 992)
    cv.hline(16, 926, 992, INK, 1)
    # ---- footer: date check, legend, sources ----
    cv.rect(16, 934, 992, 74, INK, 1)
    draw_text(cv, 24, 942,
              "DATE CHECK: all 38 stories dated 4 Dec 2026 in their outlet's timezone;",
              1, INK)
    draw_text(cv, 24, 954,
              "unverifiable items were left out. LEGEND: REPORTED = the outlet reported",
              1, INK)
    draw_text(cv, 24, 966,
              "it. CLAIM = an attributed statement, not independently verified.",
              1, INK)
    draw_text(cv, 24, 982, SOURCES, 1, GREY)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    data = encode_png(build().px, W, H)
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
