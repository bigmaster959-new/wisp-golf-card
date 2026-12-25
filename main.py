"""Wisp Open golf card, drawn with the standard library only.

A cream clubhouse scorecard floats over a striped night fairway.
Glowing wisps drift above the green, a flag marks the last hole,
and every solved hole lists its program size in bytes, strokes-style.
"""

import math
import os
import struct
import zlib

W = H = 1024
PIX = bytearray(W * H * 3)

# palette
NIGHT = (16, 58, 44)
FAIRWAY_A = (24, 92, 60)
FAIRWAY_B = (19, 76, 50)
CREAM = (250, 244, 222)
PAPER_LINE = (214, 200, 160)
INK = (32, 48, 40)
TEAL = (14, 116, 110)
GOLD = (232, 176, 62)
CORAL = (226, 92, 70)
MINT = (168, 230, 196)
WHITE = (255, 255, 255)


def put(x, y, colour):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        PIX[i:i + 3] = bytes(colour)


def blend(x, y, colour, alpha):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        for k in range(3):
            PIX[i + k] = int(PIX[i + k] * (1 - alpha) + colour[k] * alpha)


def rect(x0, y0, x1, y1, colour):
    for y in range(max(0, y0), min(H, y1)):
        row = y * W * 3
        for x in range(max(0, x0), min(W, x1)):
            i = row + x * 3
            PIX[i:i + 3] = bytes(colour)


def disc(cx, cy, radius, colour, alpha=1.0):
    for y in range(cy - radius, cy + radius + 1):
        for x in range(cx - radius, cx + radius + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= radius * radius:
                if alpha >= 1.0:
                    put(x, y, colour)
                else:
                    blend(x, y, colour, alpha)


def ring(cx, cy, radius, width, colour):
    for y in range(cy - radius - width, cy + radius + width + 1):
        for x in range(cx - radius - width, cx + radius + width + 1):
            d = math.hypot(x - cx, y - cy)
            if radius - width <= d <= radius + width:
                put(x, y, colour)


def rounded(x0, y0, x1, y1, radius, colour):
    rect(x0 + radius, y0, x1 - radius, y1, colour)
    rect(x0, y0 + radius, x1, y1 - radius, colour)
    for cx, cy in ((x0 + radius, y0 + radius), (x1 - radius, y0 + radius),
                   (x0 + radius, y1 - radius), (x1 - radius, y1 - radius)):
        disc(cx, cy, radius, colour)


# 5x7 bitmap glyphs, rows joined by '/'
GLYPHS = {
    "A": ".###./#...#/#...#/#####/#...#/#...#/#...#",
    "B": "####./#...#/#...#/####./#...#/#...#/####.",
    "C": ".####/#..../#..../#..../#..../#..../.####",
    "D": "####./#...#/#...#/#...#/#...#/#...#/####.",
    "E": "#####/#..../#..../####./#..../#..../#####",
    "F": "#####/#..../#..../####./#..../#..../#....",
    "G": ".####/#..../#..../#.###/#...#/#...#/.###.",
    "H": "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    "I": "#####/..#../..#../..#../..#../..#../#####",
    "J": "..###/...#./...#./...#./...#./#..#./.##..",
    "K": "#...#/#..#./#.#../##.../#.#../#..#./#...#",
    "L": "#..../#..../#..../#..../#..../#..../#####",
    "M": "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#",
    "N": "#...#/##..#/#.#.#/#..##/#...#/#...#/#...#",
    "O": ".###./#...#/#...#/#...#/#...#/#...#/.###.",
    "P": "####./#...#/#...#/####./#..../#..../#....",
    "Q": ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#",
    "R": "####./#...#/#...#/####./#.#../#..#./#...#",
    "S": ".####/#..../#..../.###./....#/....#/####.",
    "T": "#####/..#../..#../..#../..#../..#../..#..",
    "U": "#...#/#...#/#...#/#...#/#...#/#...#/.###.",
    "V": "#...#/#...#/#...#/#...#/#...#/.#.#./..#..",
    "W": "#...#/#...#/#...#/#.#.#/#.#.#/##.##/#...#",
    "X": "#...#/.#.#./..#../..#../..#../.#.#./#...#",
    "Y": "#...#/#...#/.#.#./..#../..#../..#../..#..",
    "Z": "#####/....#/...#./..#../.#.../#..../#####",
    "0": ".###./#..##/#.#.#/##..#/#...#/#...#/.###.",
    "1": "..#../.##../..#../..#../..#../..#../#####",
    "2": ".###./#...#/....#/...#./..#../.#.../#####",
    "3": "#####/...#./..#../...#./....#/#...#/.###.",
    "4": "...#./..##./.#.#./#..#./#####/...#./...#.",
    "5": "#####/#..../####./....#/....#/#...#/.###.",
    "6": "..#../.#.../#..../####./#...#/#...#/.###.",
    "7": "#####/....#/...#./..#../..#../..#../..#..",
    "8": ".###./#...#/#...#/.###./#...#/#...#/.###.",
    "9": ".###./#...#/#...#/.####/....#/...#./..#..",
    " ": "...../...../...../...../...../...../.....",
    "-": "...../...../...../#####/...../...../.....",
    ".": "...../...../...../...../...../.##../.##..",
    ":": "...../.##../.##../...../.##../.##../.....",
    "/": "....#/....#/...#./..#../.#.../#..../#....",
    "'": "..#../..#../.#.../...../...../...../.....",
    "!": "..#../..#../..#../..#../..#../...../..#..",
    "+": "...../..#../..#../#####/..#../..#../.....",
    "(": "...##/..#../.#.../.#.../.#.../..#../...##",
    ")": "##.../..#../...#./...#./...#./..#../##...",
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(s, x, y, scale, colour):
    cx = x
    for ch in s.upper():
        glyph = GLYPHS.get(ch, GLYPHS[" "]).split("/")
        for gy, row in enumerate(glyph):
            for gx, cell in enumerate(row):
                if cell == "#":
                    rect(cx + gx * scale, y + gy * scale,
                         cx + (gx + 1) * scale, y + (gy + 1) * scale, colour)
        cx += 6 * scale
    return cx


def centred(s, y, scale, colour):
    draw_text(s, (W - text_width(s, scale)) // 2, y, scale, colour)


def right_aligned(s, x_right, y, scale, colour):
    draw_text(s, x_right - text_width(s, scale), y, scale, colour)


HOLES = [
    ("HOLE 1  FIRST LIGHT", 18),
    ("HOLE 2  ECHO POND", 24),
    ("HOLE 3  MOSSY STAIRS", 31),
    ("HOLE 4  LANTERN ROW", 27),
    ("HOLE 5  THE LONG HUSH", 42),
    ("HOLE 6  FIREFLY GATE", 36),
    ("HOLE 7  MOONLIT BEND", 48),
    ("HOLE 8  THISTLE TRAP", 39),
    ("HOLE 9  WISP'S REST", 55),
    ("HOLE 10 FINAL GLOW", 63),
]


def paint():
    # night fairway with mowing stripes
    for y in range(H):
        band = FAIRWAY_A if (y // 86) % 2 == 0 else FAIRWAY_B
        shade = 1.0 - 0.25 * y / H
        colour = tuple(int(c * shade) for c in band)
        rect(0, y, W, y + 1, colour)
    rect(0, 0, W, 26, NIGHT)

    # drifting wisps: soft halo, bright core, tiny tail
    wisps = [(120, 92, 26), (905, 74, 20), (852, 948, 24),
             (96, 952, 18), (512, 40, 14), (958, 520, 15), (58, 512, 15)]
    for cx, cy, r in wisps:
        disc(cx, cy, r * 2, MINT, alpha=0.16)
        disc(cx, cy, r, MINT, alpha=0.35)
        disc(cx, cy, max(5, r // 2), (240, 255, 244))
        for t in range(1, 26):
            blend(cx - t, cy + int(6 * math.sin(t / 5.0)), MINT,
                  max(0.0, 0.5 - t / 52.0))

    # the scorecard itself, with a gold edge and soft shadow
    rounded(84, 76, 956, 976, 42, (10, 38, 28))
    rounded(70, 58, 942, 958, 42, GOLD)
    rounded(80, 68, 932, 948, 36, CREAM)

    # header band
    rect(80, 104, 932, 252, TEAL)
    centred("THE WISP OPEN", 126, 8, WHITE)
    centred("OFFICIAL GOLF CARD", 202, 4, MINT)
    disc(132, 178, 26, GOLD)
    disc(132, 178, 17, CREAM)
    draw_text("W", 132 - text_width("W", 3) // 2, 168, 3, TEAL)
    disc(880, 178, 26, GOLD)
    disc(880, 178, 17, CREAM)
    draw_text("10", 880 - text_width("10", 3) // 2, 168, 3, TEAL)

    # golfer line
    centred("GOLFER", 272, 3, TEAL)
    centred("XIAOYINGDAWANG", 300, 7, INK)
    rect(330, 362, 694, 367, GOLD)

    # table headings
    draw_text("HOLE SOLVED", 140, 380, 4, TEAL)
    right_aligned("BYTES", 872, 380, 4, TEAL)
    rect(130, 416, 882, 420, INK)

    # one row per solved hole, dotted leader to the byte count
    y = 430
    for index, (name, size) in enumerate(HOLES):
        if index % 2 == 0:
            rect(118, y - 5, 894, y + 34, (243, 234, 204))
        draw_text(name, 140, y, 4, INK)
        label = str(size)
        right_aligned(label, 872, y, 5, CORAL if size >= 55 else INK)
        leader_end = 872 - text_width(label, 5) - 26
        leader_start = 140 + text_width(name, 4) + 22
        x = leader_start
        while x < leader_end:
            disc(x, y + 24, 3, PAPER_LINE)
            x += 24
        y += 41

    # totals strip: bytes treated as strokes
    total = sum(size for _, size in HOLES)
    rounded(130, y + 4, 882, y + 58, 16, INK)
    draw_text("10/10 HOLES", 158, y + 20, 3, MINT)
    right_aligned("TOTAL " + str(total) + " BYTES", 854, y + 14, 5, GOLD)

    # motto and a small flag on the final green
    draw_text("BYTES ARE STROKES - FEWER IS FINER.", 140, y + 76, 3, TEAL)
    fx, fy = 836, y + 92
    rect(fx, fy - 44, fx + 4, fy + 12, INK)
    for i in range(34):
        height = int(22 * (1 - i / 34.0))
        rect(fx + 4 + i, fy - 44, fx + 5 + i, fy - 44 + max(3, height), CORAL)
    disc(fx + 2, fy + 15, 9, INK)
    ring(fx + 2, fy + 15, 17, 3, TEAL)


def png_bytes():
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(PIX[y * stride:(y + 1) * stride])

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    paint()
    data = png_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(data) <= 1024 * 1024, len(data)
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as handle:
        handle.write(data)


if __name__ == "__main__":
    main()
