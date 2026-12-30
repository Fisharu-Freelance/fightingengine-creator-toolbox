"""Repairs the select screen of a match pack: with more than about seven portraits the last slots and the cursors are not drawn.

    <Python with Pillow or FightingEngine's own> 05_generate/tools/select_frames.py <match pack folder>

The engine (0.1.0) draws only a limited number of picture changes on one screen, and slot frame, portrait, slot frame, portrait ... uses them up. Here all
empty frames become one picture (grid-frames.png) behind the portraits. make_match_pack.py calls this; doing it twice changes nothing.
"""
import json
import os
import sys

import numpy as np
from PIL import Image


def apply(pack):
    folder = os.path.join(pack, "Screenpacks", "Default")
    p = os.path.join(folder, "system.json")
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    s = d["screens"]["select"]
    g = s["grid"]
    if not g.get("cell_image"):
        return print("select screen: frames are one picture already")
    w, h, gap, cols, rows = g["cell_width"], g["cell_height"], g["cell_spacing"], g["columns"], g["visible_rows"]
    cell = np.array(Image.open(os.path.join(folder, g["cell_image"])).convert("RGBA").resize((w, h), Image.NEAREST))
    sheet = np.zeros((rows * h + (rows - 1) * gap, cols * w + (cols - 1) * gap, 4), np.uint8)
    for r in range(rows):
        for c in range(cols):
            sheet[r * (h + gap):r * (h + gap) + h, c * (w + gap):c * (w + gap) + w] = cell
    Image.fromarray(sheet).save(os.path.join(folder, "grid-frames.png"))
    s["elements"].append({"type": "image", "image": "grid-frames.png", "x": g["x"], "y": g["y"], "width": sheet.shape[1], "height": sheet.shape[0], "smooth": False})
    del g["cell_image"]
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, indent=2, ensure_ascii=False)
    print("select screen: %d frames in one picture" % (rows * cols))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    apply(sys.argv[1])
