#!/usr/bin/env python3
"""Generate compact, antialiased console-themed webOS icons using only the Python stdlib."""
import math
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def icon(size):
    scale = 3
    width = size * scale
    pixels = bytearray(width * width * 4)
    samples = ((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75))

    def blend(dst, color, coverage):
        alpha = color[3] / 255.0 * coverage
        inv = 1.0 - alpha
        dst[0] = round(color[0] * alpha + dst[0] * inv)
        dst[1] = round(color[1] * alpha + dst[1] * inv)
        dst[2] = round(color[2] * alpha + dst[2] * inv)
        dst[3] = round((alpha + dst[3] / 255.0 * inv) * 255)

    for py in range(width):
        for px in range(width):
            x, y = (px + 0.5) / width, (py + 0.5) / width
            inset = 0.045
            corner = 0.17
            qx, qy = abs(x - 0.5) - (0.5 - inset - corner), abs(y - 0.5) - (0.5 - inset - corner)
            distance = math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - corner
            coverage = max(0.0, min(1.0, (inset - distance) * width + 0.5))
            if not coverage:
                continue
            pixel = [0, 0, 0, 0]
            glow = max(0.0, 1.0 - math.hypot(x - 0.46, y - 0.35) * 1.1)
            background = (round(5 + 9 * glow), round(10 + 16 * glow), round(24 + 31 * glow), 255)
            blend(pixel, background, coverage)

            def shape(sample_x, sample_y):
                dx, dy = sample_x - 0.5, sample_y - 0.5
                orbit = abs(math.sqrt((dx / 0.38) ** 2 + (dy / 0.28) ** 2) - 1.0) < 0.075
                sphere = math.hypot(sample_x - 0.53, sample_y - 0.49) < 0.205
                green_x = sphere and (abs((sample_x - 0.53) - (sample_y - 0.49)) < 0.046
                                     or abs((sample_x - 0.53) + (sample_y - 0.49)) < 0.046)
                return orbit, sphere, green_x

            orbit_hits = sphere_hits = x_hits = 0
            for ox, oy in samples:
                orbit, sphere, green_x = shape((px + ox) / width, (py + oy) / width)
                orbit_hits += orbit
                sphere_hits += sphere
                x_hits += green_x
            if orbit_hits:
                blend(pixel, (0, 112, 209, 240), orbit_hits / len(samples) * coverage)
            if sphere_hits:
                blend(pixel, (16, 124, 16, 255), sphere_hits / len(samples) * coverage)
            if x_hits:
                blend(pixel, (232, 247, 235, 255), x_hits / len(samples) * coverage)
            at = (py * width + px) * 4
            pixels[at:at + 4] = bytes(pixel)

    rows = bytearray()
    for y in range(size):
        rows.append(0)
        for x in range(size):
            src = ((y * scale) * width + x * scale) * 4
            rows.extend(pixels[src:src + 4])
    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b""))


def main():
    assets = ROOT / "assets"
    (assets / "icon.png").write_bytes(icon(80))
    (assets / "largeIcon.png").write_bytes(icon(512))


if __name__ == "__main__":
    main()
