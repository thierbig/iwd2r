#!/usr/bin/env python3
"""Draws the icons of the game program and the launcher (platform/windows/*.ico).

    python3 -I tools/make_icons.py [--show DIR]

Two snowy peaks with the dale between them, on a dark tile with a gold edge:
the sun stands in the dale for the game, a "play" triangle for the launcher.
The picture is made of a few shapes described below, nothing else goes in.
--show also writes each size as a PNG into DIR.
"""

import argparse
import math
import os
import struct
import zlib

SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "platform", "windows")

GOLD, GOLD_LOW = (236, 200, 120), (176, 132, 62)
SKY, SKY_LOW = (52, 62, 66), (20, 23, 22)
SNOW, SNOW_SHADE = (240, 243, 238), (176, 194, 202)
ROCK, ROCK_SHADE = (112, 128, 136), (66, 78, 86)
DARK = (16, 18, 16)

# Each peak: the top's x and y, half its width at the foot, how far the snow
# comes down.
FAR = (0.70, 0.35, 0.40, 0.17)
NEAR = (0.31, 0.23, 0.42, 0.21)
FOOT = 0.96


def mix(a, b, t):
    t = min(1.0, max(0.0, t))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def tile_depth(x, y):
    """How far inside the rounded tile the point is; negative outside."""
    inset, radius = 0.02, 0.19
    half = 0.5 - inset
    dx, dy = abs(x - 0.5) - (half - radius), abs(y - 0.5) - (half - radius)
    outside = math.hypot(max(dx, 0.0), max(dy, 0.0)) + min(max(dx, dy), 0.0)
    return radius - outside


def peak(x, y, shape):
    top_x, top_y, half, snow = shape
    if y < top_y:
        return None
    down = y - top_y
    if abs(x - top_x) > half * down / (FOOT - top_y):
        return None
    ridge = top_x + 0.10 * down + 0.03 * math.sin(down * 22)
    lit = x < ridge
    # A jagged lower edge of the snow.
    edge = snow + 0.10 * (abs((x - top_x) * 9 % 1.0 - 0.5) - 0.25) * 2
    if down < edge:
        return SNOW if lit else SNOW_SHADE
    return ROCK if lit else ROCK_SHADE


def triangle_depth(x, y):
    """The play triangle, pointing right: depth inside it, negative outside."""
    left, middle, size = 0.36, 0.63, 0.205
    # Half the height is size, the tip lies 1.62 sizes to the right.
    slope = 1 / 1.62
    side = (size - abs(y - middle) - (x - left) * slope) / math.hypot(1, slope)
    return min(x - left, side)


def colour(x, y, kind, small):
    depth = tile_depth(x, y)
    if depth < 0:
        return None
    if depth < (0.075 if small else 0.045):
        return mix(GOLD, GOLD_LOW, y)
    if kind == "launcher":
        inside = triangle_depth(x, y)
        if inside >= 0:
            return mix(GOLD, GOLD_LOW, (y - 0.42) / 0.7)
        if inside > (-0.06 if small else -0.028):
            return DARK
    for shape in (NEAR, FAR):
        hit = peak(x, y, shape)
        if hit:
            return hit
    if kind == "game" and math.hypot(x - 0.535, y - 0.40) < (0.155 if small else 0.135):
        return mix(GOLD, GOLD_LOW, (y - 0.25) / 0.6)
    return mix(SKY, SKY_LOW, y)


def draw(kind, size):
    """RGBA rows, top first."""
    fine = 4 if size >= 128 else 8
    small = size <= 24
    rows = []
    for py in range(size):
        row = bytearray()
        for px in range(size):
            total, hits = [0.0, 0.0, 0.0], 0
            for sy in range(fine):
                for sx in range(fine):
                    got = colour((px + (sx + 0.5) / fine) / size, (py + (sy + 0.5) / fine) / size, kind, small)
                    if got:
                        hits += 1
                        for i in range(3):
                            total[i] += got[i]
            row += bytes([round(c / hits) if hits else 0 for c in total] + [round(255 * hits / fine**2)])
        rows.append(bytes(row))
    return rows


def png(rows):
    size = len(rows)

    def chunk(name, data):
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))

    head = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(b"".join(b"\0" + row for row in rows), 9)) + chunk(b"IEND", b"")


def bitmap(rows):
    """The older form of an icon's picture: BGRA from the bottom up, then an
    empty mask (the alpha channel says what is seen)."""
    size = len(rows)
    data = b"".join(bytes(row[i + j] for i in range(0, len(row), 4) for j in (2, 1, 0, 3)) for row in reversed(rows))
    mask = bytes((size + 31) // 32 * 4 * size)
    return struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0, len(data) + len(mask), 0, 0, 0, 0) + data + mask


def icon(pictures):
    """pictures: (size, bytes). Windows reads PNGs only for the large ones
    everywhere."""
    at = 6 + 16 * len(pictures)
    head, body = struct.pack("<HHH", 0, 1, len(pictures)), b""
    for size, data in pictures:
        head += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), at + len(body))
        body += data
    return head + body


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--show", metavar="DIR", help="also write every size as a PNG into DIR")
    show = parser.parse_args().show
    for kind, name in (("game", "iwd2r"), ("launcher", "iwd2r-launcher")):
        drawn = [(size, draw(kind, size)) for size in SIZES]
        with open(os.path.join(OUT, name + ".ico"), "wb") as out:
            out.write(icon([(size, png(rows) if size >= 128 else bitmap(rows)) for size, rows in drawn]))
        if show:
            os.makedirs(show, exist_ok=True)
            for size, rows in drawn:
                with open(os.path.join(show, f"{name}-{size}.png"), "wb") as out:
                    out.write(png(rows))


if __name__ == "__main__":
    main()
