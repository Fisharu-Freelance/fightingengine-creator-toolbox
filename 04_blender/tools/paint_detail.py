"""Paints folds, muscles and seams into colour textures, out of the game's own normal maps.

    <Python with numpy and Pillow> 04_blender/tools/paint_detail.py <colour.png> <normal.png> <out.png> [strength, default 1]

Older games paint light and shadow into their colour textures. Newer ones (Tekken 8) keep that in normal maps, which FightingEngine's normal character
look doesn't draw, so such a fighter looks flat and blurry. This needs no light direction: hollows get darker, ridges a little lighter, steep places darker.
"""
import sys

import numpy as np
from PIL import Image, ImageFilter


def shade(normal, size):
    n = np.asarray(normal.convert("RGB").resize(size, Image.LANCZOS), np.float32) / 127.5 - 1
    x, y = n[..., 0], -n[..., 1]                                     # green up (glTF); the picture's rows go down
    z = np.sqrt(np.clip(1 - x * x - y * y, 0.05, 1))
    slope = [np.clip(-v / z, -2, 2) for v in (x, y)]                  # height per pixel
    fx, fy = np.fft.fftfreq(size[0])[None, :], np.fft.fftfreq(size[1])[:, None]
    f = 2j * np.pi * fx, 2j * np.pi * fy
    q = (2 * np.pi) ** 2 * (fx * fx + fy * fy)
    q[0, 0] = 1
    h = np.real(np.fft.ifft2((np.conj(f[0]) * np.fft.fft2(slope[0]) + np.conj(f[1]) * np.fft.fft2(slope[1])) / q)).astype(np.float32)
    out = np.zeros_like(h)
    for r, w in ((2, .25), (8, .35), (32, .4)):                        # fine seams, folds, muscles
        k = np.exp(-2 * (np.pi * r) ** 2 * (fx * fx + fy * fy))
        d = h - np.real(np.fft.ifft2(np.fft.fft2(h) * k))
        out += w * np.clip(d / (d.std() * 2.5 + 1e-6), -1, 1) * min(1, d.std() / (r * .06))
    return out - .35 * (1 - z)


def paint(colour, normal, strength=1.0):
    c = Image.open(colour)
    a = c.getchannel("A") if c.mode == "RGBA" else None
    s = shade(Image.open(normal), c.size) * strength
    rgb = np.asarray(c.convert("RGB"), np.float32) / 255
    rgb = rgb * np.where(s < 0, 1 + .9 * s, 1 + .45 * s).clip(.25, 1.5)[..., None]
    out = Image.fromarray((rgb.clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(2, 40, 2))
    if a:
        out.putalpha(a)
    return out


if __name__ == "__main__":
    if len(sys.argv) not in (4, 5):
        raise SystemExit(__doc__)
    paint(sys.argv[1], sys.argv[2], float(sys.argv[4]) if len(sys.argv) == 5 else 1.0).save(sys.argv[3])
