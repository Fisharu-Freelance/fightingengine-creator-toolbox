"""Turns finished clips so that the fighter faces the way his model does.

    python kofmi_turn.py FOLDER            every te_*.json (or other clip) in FOLDER, changed in place

The game's animations look along X, the models along another axis: without this step a punch goes to the side. Only the bone Root is turned
(rotation and way over the floor). A turned clip carries "faces": "model" and is left alone the next time.
"""
import glob
import json
import os
import sys

TURN = 90                                          # degrees about the vertical axis; found by looking where the punch goes in the simulator


def turned(q, half):
    """(half turn's sin, cos about Z) x q, both as x y z w"""
    s, c = half
    x, y, z, w = q
    return [round(v, 6) for v in (c * x - s * y, c * y + s * x, c * z + s * w, c * w - s * z)]


def main(folder):
    import math
    a = math.radians(TURN)
    half, s, c, n = (math.sin(a / 2), math.cos(a / 2)), math.sin(a), math.cos(a), 0
    for path in sorted(glob.glob(os.path.join(folder, "*.json"))):
        d = json.load(open(path, encoding="utf-8"))
        root = d.get("tracks", {}).get("Root") if isinstance(d, dict) else None
        if not root or d.get("faces") == "model":
            continue
        root["q"] = [turned(q, half) for q in root["q"]]
        if "p" in root:
            root["p"] = [[round(c * x - s * y, 3), round(s * x + c * y, 3), z] for x, y, z in root["p"]]
        d["faces"] = "model"
        json.dump(d, open(path, "w", encoding="utf-8"), separators=(",", ":"))
        n += 1
    print("turned", n, "clips in", folder)


if __name__ == "__main__":
    main(sys.argv[1]) if len(sys.argv) == 2 else sys.exit(__doc__)
