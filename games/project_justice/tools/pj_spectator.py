"""Project Justice: one GLB of a fighter with skeleton, textures and motions inside, as a figure in the background of a stage.

    python pj_spectator.py "<...(Track 3).bin>" 0 <folder from pj_extract.py>/clips batsu_rigged.glb loop=own_1005:0-182 full=own_1005

name=clip takes a whole motion; name=clip:first-last cuts it out and leads its last frames back to the first pose, so it can repeat.
Metres, Y up, 60 frames a second. Fighters with a skirt get it weighted to hips and thighs, and shorts under it (SKIRT).
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pj_extract as X  # noqa: E402  (also finds fm_model)
from pj_read import NAMES, Disc  # noqa: E402

SIGN = np.array([-1, 1, -1, 1.0])
SKIRT = {1: 19}                      # fighter -> part that is a skirt; everything of the hips below its waist becomes shorts
SHORTS = (24, 58, 120, 255)
BACK = 24                            # frames in which a loop returns to its first pose


def load(folder, name):
    """(turns by bone, place of the hips) of a clip, back in the game's axes"""
    with open(os.path.join(folder, name + ".json"), encoding="utf-8") as f:
        t = json.load(f)["tracks"]
    q = {k: np.array(v["q"]) * SIGN for k, v in t.items()}
    way = np.array(t["Root"]["p"]) * [1, -1, 1] @ X.UP / 100
    q["Root"][:] = [0, 0, 0, 1]
    return q, np.array(t["Pelvis"]["p"]) * [1, -1, 1] / 100 + [1, 0, 1] * way


def cut(q, p, first, last):
    q, p = {k: v[first:last + 1].copy() for k, v in q.items()}, p[first:last + 1].copy()
    p[:, [0, 2]] -= p[0, [0, 2]]
    for k in range(BACK):
        u, n = (k + 1) / BACK, len(p) - BACK + k
        s = u * u * (3 - 2 * u)
        for v in q.values():
            to = v[0] if v[n] @ v[0] >= 0 else -v[0]
            v[n] += (to - v[n]) * s
            v[n] /= np.linalg.norm(v[n])
        p[n] += (p[0] - p[n]) * s
    return q, p


def soft_skirt(glb, mesh, names, J):
    g, at = glb.g, {}

    def rows(i, kind, n):
        a = g["accessors"][i]
        o = g["bufferViews"][a["bufferView"]]["byteOffset"]
        return np.frombuffer(glb.bin, kind, a["count"] * n, o).reshape(-1, n).copy(), o
    for n, p, o in J:
        at[n] = np.array(o) / 100 + (at[names[p]] if p >= 0 else 0)
    prims = [p["attributes"] for m in g["meshes"] if m["name"] == mesh for p in m["primitives"]]
    every = np.concatenate([rows(a["POSITION"], "<f4", 3)[0] for a in prims])
    top, low, mid = every[:, 1].max(), every[:, 1].min(), at["Pelvis"][0]
    wide = abs(every[:, 0] - mid).max()
    a, b = sorted(("L_Thigh", "R_Thigh"), key=lambda n: -at[n][0])
    for p in prims:
        v, _ = rows(p["POSITION"], "<f4", 3)
        j, oj = rows(p["JOINTS_0"], "<u2", 4)
        w, ow = rows(p["WEIGHTS_0"], "<f4", 4)
        d = np.clip((top - v[:, 1]) / (top - low) * 1.25 - .25, 0, 1)
        s, side = .85 * d * d * (3 - 2 * d), np.clip(.5 + (v[:, 0] - mid) / wide * 1.1, 0, 1)
        j[:, 0], j[:, 1], j[:, 2] = (names.index(n) for n in ("Pelvis", a, b))
        w[:, 0], w[:, 1], w[:, 2] = 1 - s, s * side, s * (1 - side)
        glb.bin[oj:oj + j.nbytes], glb.bin[ow:ow + w.nbytes] = j.tobytes(), w.tobytes()


def build(disc, n, folder, out, wanted):
    m = X.Model(disc, n)
    J, zero, skirt, pictures, shape = X.skeleton(m), np.zeros(3), SKIRT.get(n), list(m.pictures(disc, 2)), m.shape
    names, name = [j[0] for j in J], NAMES[n].lower()
    if any(b.startswith("Skirt") for b in names):
        raise SystemExit("%s has coat flaps; not built in here yet" % name)
    motions = {}
    for w in wanted:
        k, c = w.split("=")
        c, _, part = c.partition(":")
        motions[k] = load(folder, c)
        if part:
            motions[k] = cut(*motions[k], *map(int, part.split("-")))
    if skirt:
        waist = max((r[:, 1] + m.offset(skirt)[1]).max() for *_, r in shape(skirt))
        pictures.append(np.tile(np.array([[SHORTS]], np.uint8), (8, 8, 1)))

        def dressed(part):
            for tex, u, v, rows in shape(part):
                t = rows.reshape(-1, 3, rows.shape[1])
                low = t[:, :, 1].mean(1) < waist - 3 if part == 3 else np.zeros(len(t), bool)
                for picture, some in ((tex, t[~low]), (len(pictures) - 1, t[low])):
                    if len(some):
                        yield picture, u, v, some.reshape(-1, t.shape[2])
        m.shape = dressed
    body = [(i, b, zero) for i, b, _, _ in X.BONES] + [(i, b, m.offset(i)) for i, b in X.EXTRA[n].items() if i != skirt]
    meshes = [(name, body)] + ([(name + "_skirt", [(skirt, "Pelvis", m.offset(skirt))])] if skirt else [])

    class Moving(X.Glb):
        def save(self, path):
            if skirt:
                soft_skirt(self, name + "_skirt", names, J)
            self.g["animations"] = []
            for k, (q, p) in motions.items():
                t = self.array((np.arange(len(p)) / 60).astype("<f4"), "SCALAR", 5126)
                self.g["accessors"][t].update(min=[0], max=[float(np.float32((len(p) - 1) / 60))])
                rows = [(names.index(b), "rotation", v, "VEC4") for b, v in q.items()] + [(names.index("Pelvis"), "translation", p, "VEC3")]
                self.g["animations"].append(dict(name=k, channels=[dict(sampler=i, target=dict(node=r[0], path=r[1])) for i, r in enumerate(rows)],
                                                 samplers=[dict(input=t, output=self.array(r[2].astype("<f4"), r[3], 5126), interpolation="LINEAR") for r in rows]))
            super().save(path)
    plain, X.Glb = X.Glb, Moving
    try:
        count = X.write_glb(out, name, m, J, meshes, pictures)
    finally:
        X.Glb = plain
    print("%s: %d triangles, %d bones, %s" % (name, count, len(J), ", ".join("%s %d frames" % (k, len(v[1])) for k, v in motions.items())))


if __name__ == "__main__":
    if len(sys.argv) < 6:
        raise SystemExit(__doc__)
    build(Disc(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5:])
