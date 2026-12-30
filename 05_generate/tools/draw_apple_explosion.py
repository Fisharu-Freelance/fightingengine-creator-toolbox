"""Draw an original, transparent PNG burst for Donald's apple bomb.

Run: python 05_generate/tools/draw_apple_explosion.py output.png
Only Python's standard library is required. The generated image is a local
build asset; keep the script, not the image, in source control.
"""
import math
import struct
import sys
import zlib


WIDTH = HEIGHT = 192


def clamp(value):
    return max(0, min(255, round(value)))


def pixel(x, y):
    cx = cy = (WIDTH - 1) / 2
    dx, dy = x - cx, y - cy
    radius = math.hypot(dx, dy)
    angle = math.atan2(dy, dx)
    # Alternating long and short rays make a jagged, hand-drawn-style silhouette.
    ray = 57 + 17 * math.cos(12 * angle) + 7 * math.cos(7 * angle + 0.4)
    edge = ray + 3 * math.sin(31 * angle)
    if radius > edge:
        return 0, 0, 0, 0

    t = radius / max(edge, 1)
    # Deep red-orange rim, bright golden body, and a pale hot center.
    if t < 0.30:
        blend = t / 0.30
        rgb = (255, 255 - 55 * blend, 190 - 125 * blend)
    elif t < 0.77:
        blend = (t - 0.30) / 0.47
        rgb = (255, 200 - 95 * blend, 65 - 35 * blend)
    else:
        blend = (t - 0.77) / 0.23
        rgb = (255 - 40 * blend, 105 - 65 * blend, 30 - 15 * blend)

    # Small translucent darker streaks add motion without relying on game art.
    streak = math.cos(9 * angle + radius * 0.085) > 0.94 and t > 0.33
    if streak:
        rgb = (rgb[0] * 0.82, rgb[1] * 0.68, rgb[2] * 0.62)
    alpha = 255 if t < 0.88 else clamp(255 * (1 - t) / 0.12)
    return clamp(rgb[0]), clamp(rgb[1]), clamp(rgb[2]), alpha


def chunk(kind, data):
    payload = kind + data
    return struct.pack(">I", len(data)) + payload + struct.pack(">I", zlib.crc32(payload) & 0xffffffff)


def write_png(path):
    rows = bytearray()
    for y in range(HEIGHT):
        rows.append(0)  # PNG filter: None
        for x in range(WIDTH):
            rows.extend(pixel(x, y))
    header = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 6, 0, 0, 0)
    with open(path, "wb") as image:
        image.write(b"\x89PNG\r\n\x1a\n")
        image.write(chunk(b"IHDR", header))
        image.write(chunk(b"IDAT", zlib.compress(bytes(rows), 9)))
        image.write(chunk(b"IEND", b""))


def main(argv):
    if len(argv) != 2:
        raise SystemExit("usage: python draw_apple_explosion.py output.png")
    write_png(argv[1])
    print("Wrote original %dx%d transparent explosion PNG: %s" % (WIDTH, HEIGHT, argv[1]))


if __name__ == "__main__":
    main(sys.argv)
