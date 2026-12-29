"""Project Justice: the ten stages (WGAME.AFS 12-21) as textures and one GLB each.

    python pj_stage.py "<...(Track 3).bin>" 01_extract/raw/project_justice/stages [12 13 ...]

A stage file: packed table (texture list, number of shapes, their addresses), then from the next multiple of 32768 with data
the textures, not packed. The shapes lie in the stage's own axes; the game's code places the moving ones, here they stay where the file has them.
"""
import os
import struct
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pj_extract as X  # noqa: E402
from pj_read import Disc, unpack  # noqa: E402


class Stage(X.Model):
    def __init__(self, disc, n):
        raw = disc.entry("WGAME.AFS", n)
        self.b, end, _ = unpack(raw)
        at, count = struct.unpack_from("<2I", self.b, 0)
        self.shapes, self.list = struct.unpack_from("<%dI" % count, self.b, 8), []
        while at + 16 <= len(self.b):
            w, h, form, off = struct.unpack_from("<HHII", self.b, at)
            if not 8 <= w <= 1024 or w & (w - 1):
                break
            self.list.append((w, h, form, off))
            at += 16
        self.x = raw[next(k for k in range(end, len(raw)) if raw[k]) // 32768 * 32768:]

    def pictures(self):
        return [X.texture(self.x, off, form, w, h) for w, h, form, off in self.list]

    def shape(self, i):
        return self.at(self.shapes[i])


def convert(disc, n, out):
    s, name = Stage(disc, n), "stage_%d" % n
    os.makedirs(os.path.join(out, name), exist_ok=True)
    pics = s.pictures()
    for k, p in enumerate(pics):
        Image.fromarray(p).save(os.path.join(out, name, "%02d.png" % k))
    good, zero = [], np.zeros(3)
    for i in range(len(s.shapes)):
        try:
            rows = s.shape(i)
        except (struct.error, IndexError):
            print("%s: shape %d is not one" % (name, i))
            continue
        if rows and all(0 <= r[0] < len(pics) for r in rows):
            good.append(i)
    count = X.write_glb(os.path.join(out, name + ".glb"), name, s, [("Stage", -1, zero)], [("%s_%02d" % (name, i), [(i, "Stage", zero)]) for i in good], pics)
    print("%s: %d textures, %d of %d shapes, %d triangles" % (name, len(pics), len(good), len(s.shapes), count))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    d = Disc(sys.argv[1])
    for n in map(int, sys.argv[3:] or range(12, 22)):
        convert(d, n, sys.argv[2])
