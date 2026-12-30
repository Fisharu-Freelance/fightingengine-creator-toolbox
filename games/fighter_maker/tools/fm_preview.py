"""Fighter Maker (PlayStation): pictures for checking by eye, without Blender. Reads only the files the other steps wrote.

    python fm_preview.py <character folder>                      contact_sheet.png + one sheet per motion group
    python fm_preview.py <character folder> --clip strike_00_jab one clip as a row of eight moments

Uses the drawing code of games/bloody_roar_extreme/tools/bre_preview.py: that the same reader shows these files correctly also
proves that model and clips are in the pipeline's shared format. Needs numpy and Pillow.
"""
import csv
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "bloody_roar_extreme", "tools"))
from bre_preview import Model, draw, grid

SHOW = ["strike_00_jab", "strike_07_skullo_punch", "strike_10_axe_kick", "strike_21_skullo_dive", "strike_23_skullo_crasher",
        "strike_24_skullo_slider", "pose_00_win"]


def load(folder, name):
    with open(os.path.join(folder, "clips", name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def strip(model, clip, label, moments=8, angle=70, size=(200, 230), scale=95):
    out = []
    for i, k in enumerate(np.linspace(0, clip["frames"] - 1, moments).astype(int)):
        v, mid = model.pose(clip, k)
        out.append(draw(model, v, angle, size, (mid[0], mid[2]), scale, (label + "\n" if not i else "") + "frame %d" % k))
    return out


def model_row(folder, size=(200, 230), scale=115):
    row = []
    for f in sorted(glob.glob(os.path.join(folder, "*_c[12].glb"))):
        m = Model(f)
        v, _ = m.pose()
        n = os.path.splitext(os.path.basename(f))[0]
        row += [draw(m, v, a, size, scale=scale, text="%s %s" % (n, t)) for a, t in ((0, "front"), (90, "side"), (180, "back"))]
    return row


def main(a):
    if not a:
        raise SystemExit(__doc__)
    folder = a[0]
    out = os.path.join(folder, "preview")
    os.makedirs(out, exist_ok=True)
    m = Model(sorted(glob.glob(os.path.join(folder, "*_c1.glb")))[0])
    if a[1:2] == ["--clip"]:
        grid([strip(m, load(folder, a[2]), a[2])], os.path.join(out, a[2] + ".png"))
        print(os.path.join(out, a[2] + ".png"))
        return
    grid([model_row(folder)] + [strip(m, load(folder, n), n) for n in SHOW if os.path.exists(os.path.join(folder, "clips", n + ".json"))],
         os.path.join(out, "contact_sheet.png"))
    print("contact_sheet.png")
    with open(os.path.join(folder, "clips", "index.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for g in dict.fromkeys(r["group"] for r in rows):
        names = [r["clip"] for r in rows if r["group"] == g]
        grid([strip(m, load(folder, n), n, 6, size=(160, 190), scale=75) for n in names], os.path.join(out, "clips_%s.png" % g))
        print("clips_%s.png" % g)


if __name__ == "__main__":
    main(sys.argv[1:])
