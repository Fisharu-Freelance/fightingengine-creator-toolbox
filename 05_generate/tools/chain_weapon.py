"""Give a finished fighter a chain in the hand: it hangs in a loop, and shoots out in the attacks you name.

    python chain_weapon.py <folder with fighter.json> <settings.json>

Settings ("chain" under "sheet" in the recipe; build_character.py calls put()):
    bone      the hand that holds it          elbow   the bone before it (gives the direction of the fist)
    attacks   {clip: [first, last, angle, metres]}: fully out from frame `first` to `last` (from 1); angle 0 = forward, 90 = up, -90 = down
    forward   optional: 1 or -1 = the model looks along +Z (default) or -Z

Made of code, no model needed: PIECES short pieces of chain, each on a bone of its own, laid out frame by frame. It is only a picture: what the attack hits is in moves.csv.
"""
import io
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from held import SMALL, pose_bytes, read_pose  # noqa: E402

PIECES, PIECE, LINKS, LOOP = 14, 0.16, 4, 8        # pieces, metres each, links in one, pieces seen while it hangs
OUT, BACK = 5, 9                                    # frames to shoot out and to come back


def links():
    """One piece along +Y: LINKS flat rings, every second one turned by 90 degrees."""
    P, N, I = [], [], []
    long, wide, thick, a, b = PIECE / LINKS * 0.68, 0.017, 0.006, 10, 5
    for k in range(LINKS):
        base = len(P)
        for i in range(a):
            t = 2 * np.pi * i / a
            c, out = np.array([wide * np.cos(t), long * np.sin(t), 0]), np.array([np.cos(t), np.sin(t), 0])
            for j in range(b):
                u = 2 * np.pi * j / b
                n = out * np.cos(u) + np.array([0, 0, 1]) * np.sin(u)
                p = c + thick * n
                if k % 2:
                    p, n = p[[2, 1, 0]] * [1, 1, -1], n[[2, 1, 0]] * [1, 1, -1]
                P.append(p + [0, PIECE / LINKS * (k + 0.5), 0])
                N.append(n)
                x, y = (i + 1) % a, (j + 1) % b
                I += [base + i * b + j, base + x * b + j, base + x * b + y, base + i * b + j, base + x * b + y, base + i * b + y]
    return np.array(P), np.array(N), I


def unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def lay(hands, elbows, attack, forward):
    """Matrices (frames, PIECES, 16) in the file's order."""
    out = np.zeros((len(hands), PIECES, 4, 4))
    hang = [unit(np.array([0, -1, 0.22 * forward]))] * (LOOP // 2) + [unit(np.array([0.05, 1, 0.10 * forward]))] * (PIECES - LOOP // 2)
    for f, (hand, elbow) in enumerate(zip(hands, elbows), 1):
        e, seen, aim, low = 0.0, LOOP, None, bool(attack and attack[2] < -5)      # aimed down = in a jump: the floor is further away
        if attack:
            first, last, angle, metres = attack
            e = np.clip(min((f - first + OUT) / OUT, (last + BACK - f) / BACK), 0, 1)
            aim = np.array([0, np.sin(np.radians(angle)), np.cos(np.radians(angle)) * forward])
            seen = min(PIECES, round(metres / PIECE))
        at = hand + 0.07 * unit(hand - elbow)
        for i in range(PIECES):
            d = hang[i]
            if e > 0:
                wave = np.array([0, 0.25 * np.sin(1.1 * i - 0.9 * f) * (1 - e), 0])
                d = unit((1 - e) * d + e * aim + wave)
            if (e == 0 or not low) and at[1] + d[1] * PIECE < 0.02:                             # never through the floor
                d = unit(np.array([d[0], 0, d[2] or 0.1 * forward]))
            size = max(SMALL, (1 - e) * (i < LOOP) + e * (i < seen))
            side = unit(np.cross(d, [0.0, 0.3, 1.0] if abs(d[1]) > 0.9 else [0.0, 1.0, 0.0]))
            m = out[f - 1, i]
            m[0, :3], m[1, :3], m[2, :3], m[3, :3], m[3, 3] = side * size, d * size, np.cross(side, d) * size, at, 1
            at = at + d * PIECE * size
            if e == 0 or not low:
                at[1] = max(at[1], 0.02)
    return out.reshape(len(hands), PIECES, 16)


def put(folder, conf):
    from PIL import Image
    p = os.path.join(folder, "fighter.json")
    with open(p, encoding="utf-8") as f:
        model = json.load(f)
    names = [n["name"] for n in model["nodes"]]
    if "chain_00" in names:
        raise SystemExit("chain_weapon: this fighter has a chain already")
    hand, output, by_file = names.index(conf["bone"]), {}, {}
    gone = set(conf["attacks"]) - {c["name"] for c in model["clips"]}
    if gone:
        raise SystemExit("chain_weapon: no clip called " + ", ".join(sorted(gone)))
    for c in model["clips"]:
        if c.get("pose_file"):
            by_file[c["pose_file"]] = conf["attacks"].get(c["name"]) or by_file.get(c["pose_file"])
    new = ["chain_%02d" % i for i in range(PIECES)]
    for name, attack in by_file.items():
        path = os.path.join(folder, name)
        fps, bones, values = read_pose(path)
        h, e = (values[:, bones.index(conf[k])].reshape(-1, 4, 4)[:, 3, :3].astype(float) for k in ("bone", "elbow"))
        output[path] = pose_bytes(fps, bones + new, np.concatenate([values, lay(h, e, attack, conf.get("forward", 1))], axis=1))
    rest = np.linalg.inv(np.array(model["inverse_bind"][model["joints"].index(hand)], float).reshape(4, 4, order="F"))
    P, N, I = links()
    P, N = P @ rest[:3, :3].T + rest[:3, 3], N @ np.linalg.inv(rest[:3, :3])
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    start = len(model["indices"])
    for name in new:
        joint, at = len(model["joints"]), len(model["vertices"])
        model["joints"].append(len(model["nodes"]))
        model["nodes"].append({"name": name, "parent": hand, "translation": [0, 0, 0], "rotation": [0, 0, 0, 1], "scale": [SMALL] * 3})
        model["inverse_bind"].append(np.linalg.inv(rest).ravel(order="F").tolist())
        model["vertices"] += [{"position": a, "normal": n, "uv": [0.5, 0.5], "joints": [joint], "weights": [1.0]} for a, n in zip(P.tolist(), N.tolist())]
        model["indices"] += [i + at for i in I]
    model["parts"].append({"start": start, "count": len(model["indices"]) - start, "material": len(model["materials"])})
    model["materials"].append({"name": "chain", "texture": "textures/chain.png", "base_color": [1, 1, 1, 1], "alpha_mode": "OPAQUE", "alpha_cutoff": 0.5, "double_sided": True})
    b = io.BytesIO()
    Image.new("RGB", (8, 8), (176, 182, 196)).save(b, "PNG")
    output[os.path.join(folder, "textures", "chain.png")] = b.getvalue()
    output[p] = json.dumps(model, separators=(",", ":")).encode()
    for path, data in output.items():
        with open(path + ".tmp", "wb") as f:
            f.write(data)
    for path in output:
        os.replace(path + ".tmp", path)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    with open(sys.argv[2], encoding="utf-8") as f:
        put(sys.argv[1], json.load(f))
