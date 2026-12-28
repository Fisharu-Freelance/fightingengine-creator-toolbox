"""The pictures of a fighter's waves and geysers, and the models the engine shows for them.

  python kofmi_effects.py GAME.iso OUTPUT_FOLDER te      -> the effect textures as .png, shapes.csv: how large each effect hits, frame by frame

The build calls look(): a model of flat pictures ("wave", "geyser") or a ring of fire ("ring"), one bone per picture; the clip shows one picture after the other.
Size and speed of the hits are the game's; sizes and timing of the pictures are ours (the game's particle programs were not taken apart).
"""
import csv
import json
import math
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


# ------------------------------------------------------------------------------------------------ extraction
def shapes(b):
    """Part 1 of ef*.pak: per effect the tubes that hit: (effect, first frame, last frame, from, to, radius) at the start and at the end. Centimetres; x to the front, y up."""
    n = struct.unpack_from("<I", b)[0]
    for e, at in enumerate(struct.unpack_from("<%dI" % n, b, 4)):
        count, o = struct.unpack_from("<I", b, at)[0], at + 8
        for _ in range(count):
            kind = struct.unpack_from("<I", b, o + 4)[0]
            o += 8
            while struct.unpack_from("<i", b, o)[0] != -1:
                first, last = struct.unpack_from("<2I", b, o)
                v = struct.unpack_from("<%df" % (14 if kind else 8), b, o + 8)
                a, z, r = (v[0:3], v[3:6], v[6:8]) if not kind else (v[0:6], v[8:14], v[6:8])
                if kind:                                        # start: two points and two radii; end: the same again, 14 numbers in all
                    yield dict(effect=e, first=first, last=last, start="0 0 0 / 0 0 0 r %g" % v[6], end="0 %g 0 / 0 %g 0 r %g" % (v[9], v[10], v[13]), raw=" ".join("%g" % x for x in v))
                else:
                    yield dict(effect=e, first=first, last=last, start="%g %g %g r %g" % (*a, r[0]), end="%g %g %g r %g" % (*z, r[1]), raw=" ".join("%g" % x for x in v))
                o += 64 if kind else 40
            o += 4


def main(iso, out, code):
    from kofmi_disc import Disc
    from kofmi_pack import Archive, kind, parts
    from PIL import Image
    import kofmi_rw
    ar = Archive(Disc(iso))
    os.makedirs(out, exist_ok=True)
    own = parts(ar.read(next(x for x in ar.order if x.startswith("ef") and x[4:] == code + ".pak")))
    for source in (own, parts(ar.read("effect.pak"))):
        for b in source.values():
            if kind(b) == "txd":
                for name, im in kofmi_rw.textures(b).items():
                    if source is own or name.startswith("common_0"):
                        Image.fromarray(im).save(os.path.join(out, name + ".png"))
    rows = list(shapes(own[1]))
    with open(os.path.join(out, "shapes.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("%d hit shapes and the textures written to %s" % (len(rows), out))


# ------------------------------------------------------------------------------------------------ models for the build
def pose(path, bones, sizes):
    """sizes[frame][bone] = (width, height) factor; 0 hides the picture."""
    b = b"FEPOSE01" + struct.pack("<3I", len(sizes), len(bones), 60) + b"".join(struct.pack("<I", len(n)) + n.encode() for n in bones)
    for row in sizes:
        for w, h in row:
            w, h = max(w, 0.001), max(h, 0.001)
            b += struct.pack("<16f", w, 0, 0, 0, 0, h, 0, 0, 0, 0, w, 0, 0, 0, 0, 1)
    with open(path, "wb") as f:
        f.write(b)


TINT = [0.62, 0.5, 0.36, 1]                                   # the stage lights are added on top; with 1 1 1 the fire is only white


def save(folder, texture, bones, vertices, indices, sizes):
    os.makedirs(os.path.join(folder, "textures"), exist_ok=True)
    from PIL import Image
    im = Image.open(texture).convert("RGBA")                    # a flame is 32 x 64 pixels: four times as many, softly, or the engine shows them as blocks
    im.resize((im.width * 4, im.height * 4), Image.BICUBIC).save(os.path.join(folder, "textures", "texture-0000.png"))
    pose(os.path.join(folder, "pose-0000.fepose"), bones, sizes)
    one = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
    d = {"schema": 1, "nodes": [{"name": n, "parent": i and 0 or -1, "translation": [0, 0, 0], "rotation": [0, 0, 0, 1], "scale": [1, 1, 1]} for i, n in enumerate(bones)],
         "joints": list(range(len(bones))), "inverse_bind": [one] * len(bones), "vertices": vertices, "indices": indices,
         "parts": [{"start": 0, "count": len(indices), "material": 0}],
         "materials": [{"name": "fire", "texture": "textures/texture-0000.png", "base_color": TINT, "alpha_mode": "BLEND", "alpha_cutoff": 0.1, "double_sided": True}],
         "texture": "textures/texture-0000.png", "clips": [{"name": "burn", "tracks": [], "pose_file": "pose-0000.fepose"}], "pose_budget_bytes": 67108864}
    with open(os.path.join(folder, "fighter.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, separators=(",", ":"))


def cards(folder, texture, cells, width, height, order, low=0.0):
    """Pictures of a sheet, each on three upright planes that cross. cells = [(u0, v0, u1, v1)], order = one entry a frame: (cell, size)."""
    bones, vertices, indices = ["Root"], [], []
    for i, (u0, v0, u1, v1) in enumerate(cells, 1):
        bones.append("Picture %d" % i)
        for k in range(3):
            x, z = math.cos((k + 0.5) * math.pi / 3) * width / 2, math.sin((k + 0.5) * math.pi / 3) * width / 2       # one faces the side camera, none is seen edge-on
            s = len(vertices)
            for sx, y, u, v in ((-1, low, u0, v1), (1, low, u1, v1), (1, low + height, u1, v0), (-1, low + height, u0, v0)):
                vertices.append({"position": [sx * x, y, sx * z], "normal": [0, 1, 0], "uv": [u, v], "joints": [i], "weights": [1.0]})
            indices += [s, s + 1, s + 2, s, s + 2, s + 3]
    save(folder, texture, bones, vertices, indices, [[(1, 1)] + [(s, s) if i == c else (0, 0) for i in range(len(cells))] for c, s in order])


def ring(folder, texture, cell, radius, height, sizes, turns=4, sides=16):
    """A round wall of fire that grows from the floor. sizes = one (width, height) factor a frame"""
    u0, v0, u1, v1 = cell
    vertices, indices = [], []
    for i in range(sides):
        s = len(vertices)
        for j, y in ((i, 0), (i + 1, 0), (i + 1, 1), (i, 1)):
            a, part = 2 * math.pi * j / sides, (i % (sides // turns) + (j - i)) / (sides / turns)
            r = radius * (1 + 0.15 * y)
            vertices.append({"position": [r * math.cos(a), height * y, r * math.sin(a)], "normal": [0, 1, 0], "uv": [u0 + (u1 - u0) * part, v0 if y else v1], "joints": [1], "weights": [1.0]})
        indices += [s, s + 1, s + 2, s, s + 2, s + 3]
    save(folder, texture, ["Root", "Ring"], vertices, indices, [[(1, 1), x] for x in sizes])


FLAMES = [(c / 8, r / 4, (c + 1) / 8, (r + 1) / 4) for r in range(2) for c in range(8)]       # own texture of the fire users: 16 pictures of one flame, 32 x 64 pixels


def look(kind, folder, textures):
    """Write the model `kind` and return how many frames it plays."""
    if kind == "wave":                                         # full flames only, 50 frames of travel; starts in the hit shape's centre, half a metre up
        order = [(2 + n // 3 % 4, min(1, 0.4 + n * 0.1)) for n in range(50)]
        cards(folder, os.path.join(textures, "te_pg.png"), FLAMES, 0.75, 1.15, order, low=-0.48)
    elif kind == "geyser":
        order = [(min(15, n // 2), 1) for n in range(32)]
        cards(folder, os.path.join(textures, "te_pg.png"), FLAMES, 1.6, 3.1, order)
    elif kind == "ring":
        order = [(0.6 + 0.6 * min(1, n / 11), min(1, 0.3 + n / 8) if n < 12 else 1 - (n - 11) / 9) for n in range(20)]
        ring(folder, os.path.join(textures, "common_02.png"), (0.5, 0.02, 1.0, 0.5), 1.0, 0.75, order)
    else:
        raise SystemExit("unknown look: " + kind)
    return len(order)


if __name__ == "__main__":
    main(*sys.argv[1:4])
