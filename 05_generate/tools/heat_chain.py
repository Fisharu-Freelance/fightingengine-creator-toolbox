"""The Heat sign of Tekken 8 fighters: a black chain wrapped into an 8, red and burning while Heat runs. Our own drawing.

    <FightingEngine python> heat_chain.py       draws 05_generate/art/heat_chain.png again (needs Pillow; the build only reads the file)

The picture is a strip of cells side by side: 0 black (Heat ready), 1 grey (Heat used), then the burning ones, which take turns.
Another picture may take its place: a PNG with 8 bits per channel and transparency, any number of burning cells (`CELLS`).
"""
import math
import os
import struct
import zlib

ART = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "art", "heat_chain.png")
W, H, FIRE = 96, 128, 6                            # one cell; number of burning cells
CELLS = 2 + FIRE


def read(path=ART):
    """(width, height, RGBA bytes) of a PNG, without any extra library."""
    d = open(path, "rb").read()
    pos, data = 8, b""
    while pos < len(d):
        n, kind = struct.unpack(">I4s", d[pos:pos + 8])
        body = d[pos + 8:pos + 8 + n]
        if kind == b"IHDR":
            w, h, bits, colour, _, _, lace = struct.unpack(">IIBBBBB", body)
            if (bits, colour, lace) != (8, 6, 0):
                raise SystemExit("%s: save it as a PNG with 8 bits, RGBA, not interlaced" % path)
        elif kind == b"IDAT":
            data += body
        pos += 12 + n
    raw, out, last, step = zlib.decompress(data), bytearray(), bytearray(w * 4), w * 4 + 1
    for y in range(h):
        f, row = raw[y * step], bytearray(raw[y * step + 1:(y + 1) * step])
        for i in range(w * 4) if f else ():
            a, b, c = row[i - 4] if i > 3 else 0, last[i], last[i - 4] if i > 3 else 0
            p = a + b - c
            row[i] = (row[i] + (a if f == 1 else b if f == 2 else (a + b) // 2 if f == 3 else
                                min((abs(p - a), 0, a), (abs(p - b), 1, b), (abs(p - c), 2, c))[2])) & 255
        out += row
        last = row
    return w, h, bytes(out)


def draw():
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    import numpy as np
    k = 6                                          # drawn larger, then made small
    w, h = W * k, H * k
    path = lambda t: (w / 2 + w * 0.27 * math.sin(2 * t), h * 0.54 - h * 0.335 * math.cos(t))
    pts = [path(2 * math.pi * i / 4000) for i in range(4001)]
    far = [0.0]
    for a, b in zip(pts, pts[1:]):
        far.append(far[-1] + math.dist(a, b))
    links, size = 16, far[-1] / 16

    def at(s):
        s %= far[-1]
        i = next(i for i, x in enumerate(far) if x >= s)
        return pts[i], math.atan2(pts[min(i + 1, 4000)][1] - pts[i - 1][1], pts[min(i + 1, 4000)][0] - pts[i - 1][0])

    def link(i, dark, light, edge):
        """One link: every second one is seen from its side."""
        (x, y), way = at((i + 0.5) * size)
        side = i % 2
        a, b = size * (0.86 if not side else 0.70), size * (0.53 if not side else 0.21)
        im = Image.new("RGBA", (w, h))
        d = ImageDraw.Draw(im)
        c, s = math.cos(way), math.sin(way)

        def shape(a, b):                           # a long rounded ring
            out = []
            for j in range(48):
                u = 2 * math.pi * j / 48
                px = (a - b) * (1 if math.cos(u) > 0 else -1) + b * math.cos(u)
                py = b * math.sin(u)
                out.append((x + px * c - py * s, y + px * s + py * c))
            return out
        t = size * 0.25
        d.polygon(shape(a + k * 0.9, b + k * 0.9), fill=edge)
        d.polygon(shape(a, b), fill=dark)
        d.polygon(shape(a - t * 0.35, max(b - t * 0.35, k)), fill=light)
        d.polygon(shape(a - t * 0.62, max(b - t * 0.62, k * 0.6)), fill=dark)
        if not side:
            hole = Image.new("L", (w, h), 255)
            ImageDraw.Draw(hole).polygon(shape(a - t - k * 0.9, b - t - k * 0.9), fill=0)
            rim = Image.new("RGBA", (w, h))
            ImageDraw.Draw(rim).polygon(shape(a - t, b - t), fill=edge)
            im.alpha_composite(rim)
            im.putalpha(ImageChops.multiply(im.getchannel("A"), hole))
        return im

    def chain(dark, light, edge):
        im = Image.new("RGBA", (w, h))
        order = [i for i in range(links) if i % 2 == 0] + [i for i in range(links) if i % 2]       # side-on links hold the others together
        for i in order:
            im.alpha_composite(link(i, dark, light, edge))
        return im
    small = lambda im: im.resize((W, H), Image.LANCZOS)
    ready = small(chain((14, 14, 17, 255), (70, 72, 80, 255), (190, 193, 202, 255)))
    used = small(chain((44, 44, 48, 255), (76, 76, 80, 255), (92, 92, 96, 255)))
    used.putalpha(used.getchannel("A").point(lambda v: int(v * 0.6)))
    hot = small(chain((120, 0, 0, 255), (255, 52, 20, 255), (255, 150, 48, 255)))
    mask = np.asarray(hot.getchannel("A"), float) / 255
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    cells = [ready, used]
    for n in range(FIRE):
        a = 2 * math.pi * n / FIRE                 # everything repeats after FIRE cells
        heat = np.zeros((H, W))
        for up in range(0, 27):                    # flames: the chain's own shape, carried upwards and swaying
            sway = 2.6 * np.sin(yy / 6.5 + a + up * 0.16) * up / 14 + 1.4 * np.sin(yy / 3.7 - 2 * a) * up / 20
            sx = np.clip(xx + sway, 0, W - 1).astype(int)
            sy = np.clip(yy + up, 0, H - 1).astype(int)
            tongue = 0.55 + 0.45 * np.sin(xx / 3.1 + 1.7 * np.sin(yy / 11 + a) + a * (1 + (xx > W / 2)))
            heat = np.maximum(heat, mask[sy, sx] * np.clip(1 - up / (8 + 19 * tongue), 0, 1))
        im = Image.fromarray((heat * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.9))
        glow = Image.fromarray((mask * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(6))
        v = np.asarray(im, float) / 255
        g = np.asarray(glow, float) / 255
        rgb = np.stack([np.clip(205 + 60 * v, 0, 255), np.clip(8 + 150 * v ** 2.2, 0, 255), np.clip(4 + 40 * v ** 4, 0, 255)], -1)
        alpha = np.clip(np.maximum(v ** 0.8, g * 0.6), 0, 1) * 255
        cell = Image.fromarray(np.dstack([rgb, alpha]).astype("uint8"), "RGBA")
        cell.alpha_composite(hot)
        cells.append(cell)
    strip = Image.new("RGBA", (W * CELLS, H))
    for i, c in enumerate(cells):
        strip.paste(c, (W * i, 0))
    os.makedirs(os.path.dirname(ART), exist_ok=True)
    strip.save(ART)


if __name__ == "__main__":
    draw()
    print("drew", ART, read()[:2])
