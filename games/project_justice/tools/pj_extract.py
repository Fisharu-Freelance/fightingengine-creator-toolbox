"""Project Justice: takes one fighter off the disc into the pipeline's formats.

    python pj_extract.py "<...(Track 3).bin>" 22 01_extract/raw/project_justice/zaki

Writes <name>_c1.glb ... c6 (one per colour), <name>_hands.glb (fists and other spare parts), <name>_skeleton.json,
textures/, clips/*.json with index.csv, and moves.json. Numbers of the fighters: NAMES in pj_read.py; layout: format.md.
"""
import csv
import io
import json
import math
import os
import struct
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "fighter_maker", "tools")]
import pj_moves  # noqa: E402
from fm_model import Glb  # noqa: E402
from pj_read import NAMES, Disc, unpack  # noqa: E402

# part of the model (place in its table) -> our bone, its parent, number of its turn in a pose
BONES = [(3, "Pelvis", "Root", 12), (2, "Spine", "Pelvis", 0), (1, "Chest", "Spine", 1), (16, "Neck", "Chest", 2), (0, "Head", "Neck", 3),
         (17, "R_Shoulder", "Chest", 4), (4, "R_UpperArm", "R_Shoulder", 5), (5, "R_Forearm", "R_UpperArm", 6), (6, "R_Hand", "R_Forearm", 7),
         (18, "L_Shoulder", "Chest", 8), (7, "L_UpperArm", "L_Shoulder", 9), (8, "L_Forearm", "L_UpperArm", 10), (9, "L_Hand", "L_Forearm", 11),
         (10, "R_Thigh", "Pelvis", 13), (11, "R_Shin", "R_Thigh", 14), (12, "R_Foot", "R_Shin", 15),
         (13, "L_Thigh", "Pelvis", 16), (14, "L_Shin", "L_Thigh", 17), (15, "L_Foot", "L_Shin", 18)]
PLACE = {n: i for i, n, _, _ in BONES}
# Extra parts differ by fighter: part -> bone it is stiff with; (bone, "front" or "back") = coat flap with a bone of its own.
EXTRA = {22: {19: "Pelvis", 24: "Head", 20: ("Skirt_F", "front"), 21: ("Skirt_B", "back")}, 16: {19: "Head", 24: "Head"},
         1: {19: "Pelvis", 20: "Head"}, 0: {19: "Head"}}
SPARE = {22: {"R_fist": (22, "R_Hand"), "L_fist": (23, "L_Hand"), "Face_2": (25, "Head"), "Face_3": (26, "Head")},
         16: {"R_fist": (20, "R_Hand"), "R_flat": (21, "R_Hand"), "L_fist": (22, "L_Hand"), "L_flat": (23, "L_Hand"), "Face_2": (25, "Head"), "Face_3": (26, "Head")},
         1: {"R_open": (23, "R_Hand"), "R_flat": (24, "R_Hand"), "L_open": (25, "L_Hand"), "L_flat": (26, "L_Hand"), "Face_2": (21, "Head"), "Face_3": (22, "Head")},
         0: {"R_open": (23, "R_Hand"), "R_flat": (24, "R_Hand"), "L_flat": (25, "L_Hand"), "L_open": (26, "L_Hand"),
             "Face_2": (20, "Head"), "Face_3": (21, "Head"), "Face_4": (22, "Head")}}
EXTRA[39], SPARE[39] = EXTRA[1], SPARE[1]          # Hinata's second costume is a fighter of its own
UP = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)          # Y up -> the pipeline's Z up, first bone only


# ---------------------------------------------------------------- textures
def morton(n):
    r = np.zeros(n, int)
    for k in range(12):
        r |= (np.arange(n) >> k & 1) << 2 * k
    return r


def texture(x, at, form, w, h):
    """Dreamcast VQ picture: 256 blocks of 2 x 2 pixels, then one number per block in twisted order"""
    book = np.frombuffer(x, "<u2", 1024, at).reshape(256, 4)
    number = np.frombuffer(x, np.uint8, w * h // 4, at + 2048)
    m = morton(max(w, h) // 2)
    b = book[number[m[:h // 2, None] + 2 * m[None, :w // 2]]]
    o = np.zeros((h, w), np.uint16)
    o[0::2, 0::2], o[1::2, 0::2], o[0::2, 1::2], o[1::2, 1::2] = (b[..., k] for k in range(4))
    if form & 255 == 1:                                           # RGB565
        c = [(o >> 11 & 31) * 255 // 31, (o >> 5 & 63) * 255 // 63, (o & 31) * 255 // 31, np.full_like(o, 255)]
    elif form & 255 == 0:                                         # ARGB1555, only met in stages
        c = [(o >> k & 31) * 255 // 31 for k in (10, 5, 0)] + [(o >> 15) * 255]
    else:
        c = [(o >> k & 15) * 17 for k in (8, 4, 0, 12)]
    return np.dstack(c).astype(np.uint8)


# ---------------------------------------------------------------- model
class Model:
    def __init__(self, disc, n):
        self.b = b = unpack(disc.entry("UPLMDL.AFS", n))[0]
        t = [v for v in struct.unpack_from("<32I", b, 0) if v > 1]
        self.nodes = [struct.unpack_from("<2I3f3i3f2I", b, o) for o in t[1:]]
        self.list, at = [], t[0]
        while at + 16 <= len(b):
            w, h, form, off = struct.unpack_from("<HHII", b, at)
            if not w:
                break
            self.list.append((w, h, form, off))
            at += 16
        self.n = n

    def pictures(self, disc, colour):
        x = unpack(disc.entry("XPLTEX.AFS", 8 * self.n + colour))[0]
        return [texture(x, off, form, w, h) for w, h, form, off in self.list]

    def offset(self, i):
        return np.array(self.nodes[i][2:5])

    def shape(self, i):
        """[(texture, wrap mode u, v, corners: place, normal, uv; three rows a triangle)]"""
        p = self.nodes[i][1]
        return self.at(p) if p else []

    def at(self, p):
        b, out = self.b, []
        p += 0x18
        while p + 0x50 <= len(b) and struct.unpack_from("<I", b, p)[0]:
            tsp, tex, shading, size = (struct.unpack_from("<i", b, p + k)[0] for k in (8, 0x20, 0x24, 0x4C))
            step, q, end, rows = {-2: 56}.get(shading, 32), p + 0x50, p + 0x50 + size, []
            while q < end:
                kind, count = struct.unpack_from("<II", b, q)
                q, at, single = q + 8, [], kind >> 3 & 1
                for _ in range(count * 3 if single else count):
                    if 0x5FF00000 <= struct.unpack_from("<I", b, q)[0] <= 0x5FFFFFFF:      # the same corner as one before
                        at.append(q + 8 + struct.unpack_from("<i", b, q + 4)[0])
                        q += 8
                    else:
                        at.append(q)
                        q += step
                v = [struct.unpack_from("<8f", b, k) if step == 32 else struct.unpack_from("<6f", b, k) + struct.unpack_from("<2f", b, k + 48) for k in at]
                for k in range(0, len(v), 3) if single else range(len(v) - 2):
                    a, c, e = (np.array(v[k + j]) for j in range(3))
                    n = np.cross(c[:3] - a[:3], e[:3] - a[:3])
                    if n @ n < 1e-9:
                        continue
                    rows += [a, c, e] if n @ (a[3:6] + c[3:6] + e[3:6]) >= 0 else [a, e, c]      # front side = where the normals point
            wrap = lambda flip, clamp: 33648 if tsp & 0xFFFFFFFF & flip else 33071 if tsp & 0xFFFFFFFF & clamp else 10497
            if rows:
                out.append((tex, wrap(1 << 18, 1 << 16), wrap(1 << 17, 1 << 15), np.array(rows)))
            p = end
        return out


def skeleton(m):
    """[(name, parent number, place in cm)], Y up; the bone Root is ours, on the floor"""
    sole = min(r[:, 1].min() for s in (12, 15) for _, _, _, r in m.shape(s))
    hip = -(sole + sum(m.offset(PLACE[b])[1] for b in ("L_Thigh", "L_Shin", "L_Foot")))
    out = [("Root", -1, np.zeros(3)), ("Pelvis", 0, np.array([0, hip, 0]))]
    names = ["Root", "Pelvis"]
    flaps = [v[0] for v in EXTRA.get(m.n, {}).values() if isinstance(v, tuple)]
    for i, name, parent, _ in BONES[1:]:
        out.append((name, names.index(parent), m.offset(i)))
        names.append(name)
    for f in flaps:                                               # turns about the line through both hips, like the thighs
        out.append((f, 1, m.offset(PLACE["L_Thigh"]) * [0, 1, 1]))
        names.append(f)
    return out


def write_glb(path, name, m, J, meshes, pictures):
    """meshes: [(name, [(part, bone, place of the part in the bone)])]"""
    b = Glb()
    g, names, world = b.g, [j[0] for j in J], []
    for i, (n, p, o) in enumerate(J):
        o = o / 100
        g["nodes"].append(dict(name=n, rotation=[0, 0, 0, 1], translation=(o + 0.0).tolist(), scale=[1, 1, 1]))
        world.append(o + (world[p] if p >= 0 else 0))
        if p >= 0:
            g["nodes"][p].setdefault("children", []).append(i)
    g["scenes"][0]["nodes"].append(0)
    inv = np.zeros((len(J), 16), "<f4")
    inv[:, [0, 5, 10, 15]] = 1
    inv[:, 12:15] = -np.array(world)
    g["skins"].append(dict(joints=list(range(len(J))), skeleton=0, inverseBindMatrices=b.array(inv, "MAT4", 5126)))
    materials = {}

    def material(tex, u, v):
        if (tex, u, v) not in materials:
            clear = bool((pictures[tex][..., 3] < 250).any())
            png = io.BytesIO()
            Image.fromarray(pictures[tex]).save(png, "PNG")
            g["images"].append(dict(name="%s_%d" % (name, tex), mimeType="image/png", bufferView=b.view(png.getvalue())))
            g["samplers"].append(dict(magFilter=9729, minFilter=9987, wrapS=u, wrapT=v))
            g["textures"].append(dict(source=len(g["images"]) - 1, sampler=len(g["samplers"]) - 1))
            d = dict(name="%s_%d" % (name, len(materials)), doubleSided=clear, alphaMode="MASK" if clear else "OPAQUE",
                     pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=1, baseColorTexture=dict(index=len(g["textures"]) - 1)))
            if clear:
                d["alphaCutoff"] = 0.5
            g["materials"].append(d)
            materials[tex, u, v] = len(g["materials"]) - 1
        return materials[tex, u, v]
    count = 0
    for mesh, parts in meshes:
        groups = {}
        for part, bone, shift in parts:
            j = names.index(bone)
            for tex, u, v, rows in m.shape(part):
                r = np.c_[(rows[:, :3] + shift) / 100 + world[j], rows[:, 3:], np.full(len(rows), j)]
                groups.setdefault(material(tex, u, v), []).append(r)
        prims = []
        for mt, rows in groups.items():
            table, index = np.unique(np.concatenate(rows).round(6), axis=0, return_inverse=True)
            count += len(index.reshape(-1)) // 3
            joints, w = np.zeros((len(table), 4), "<u2"), np.zeros((len(table), 4), "<f4")
            joints[:, 0], w[:, 0] = table[:, 8], 1
            nrm = table[:, 3:6] / np.maximum(np.linalg.norm(table[:, 3:6], axis=1, keepdims=True), 1e-6)
            prims.append(dict(material=mt, indices=b.array(index.reshape(-1).astype("<u4"), "SCALAR", 5125), attributes=dict(
                POSITION=b.array(table[:, :3].astype("<f4"), "VEC3", 5126, True), NORMAL=b.array(nrm.astype("<f4"), "VEC3", 5126),
                TEXCOORD_0=b.array(table[:, 6:8].astype("<f4"), "VEC2", 5126), JOINTS_0=b.array(joints, "VEC4", 5123), WEIGHTS_0=b.array(w, "VEC4", 5126))))
        g["meshes"].append(dict(name=mesh, primitives=prims))
        g["nodes"].append(dict(name=mesh, mesh=len(g["meshes"]) - 1, skin=0))
        g["scenes"][0]["nodes"].append(len(g["nodes"]) - 1)
    b.save(path)
    return count


# ---------------------------------------------------------------- motions
def bank(m):
    """{clip number (three digits): address} of a motion file"""
    word = lambda p: struct.unpack_from("<I", m, p)[0]
    tables = [word(4 * k) for k in range(word(0) // 4)]
    out = {}
    for c, t in enumerate(tables):
        end = min([e for e in tables if e > t] + [min(t + 400, len(m) - 4)])
        for k in range((end - t) // 4):
            v = word(t + 4 * k)
            if not t < v <= len(m) - 8 or v % 4:
                break
            out[100 * c + k + 1] = v
    return out


def keys(m, v):
    """[(frame, way over the floor, hips, 19 turns)] and how it ends: 1 stays, 2 another clip follows (its address)"""
    s, e = struct.unpack_from("<2I", m, v)
    out, at, frame = [], np.zeros(6), 0
    if not (0 < v - s < 4000 and s < e <= v):                     # the filler behind numbers nothing uses
        return [], None
    for p in range(s, e, 8):
        pose, t = struct.unpack_from("<IB", m, p)
        if t >> 6 and out:
            return out, pose if t >> 6 == 2 else None
        if pose + 126 > len(m):
            return [], None
        w = struct.unpack_from("<63h", m, pose)
        at = at + w[:6]
        frame += max(t & 63, 1) if out else 0
        out.append((frame, at[:3] / 16, at[3:] / 16, np.array(w[6:]).reshape(19, 3)))
    return out, None


def matrix(a):
    """Rz * Ry * Rx of angles in 1/4096 turns"""
    (cx, sx), (cy, sy), (cz, sz) = ((math.cos(v), math.sin(v)) for v in np.asarray(a) * math.pi / 2048)
    return (np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
            @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]))


def quat(m):
    t = np.array([1 + m[0, 0] + m[1, 1] + m[2, 2], 1 + m[0, 0] - m[1, 1] - m[2, 2], 1 - m[0, 0] + m[1, 1] - m[2, 2], 1 - m[0, 0] - m[1, 1] + m[2, 2]])
    i = int(t.argmax())
    s = math.sqrt(t[i]) * 2
    a, b, c = (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s
    d, e, f = (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s
    return np.array([(a, b, c, s / 4), (s / 4, d, e, a), (d, s / 4, f, b), (e, f, s / 4, c)][i])


def between(p, q, u):
    if p @ q < 0:
        q = -q
    r = p + (q - p) * u
    return r / np.linalg.norm(r)


def clip(K, name, index, flaps):
    """The pipeline's clip: one pose a frame, turns (x, y, z, w) and cm, both with Y mirrored; the way sits on Root."""
    poses = []
    for frame, way, hips, a in K:
        R = {n: matrix(a[k]) for _, n, _, k in BONES}
        R["Spine"] = R["Pelvis"].T @ R["Spine"]                   # the torso does not follow the hips' turn
        for f, side in flaps:                                     # ours: the game moves the coat with code. It follows the leading thigh
            swing = [math.atan2(-R[t][2, 1], R[t][1, 1]) for t in ("L_Thigh", "R_Thigh")]
            w = max(swing + [0]) if side == "front" else min(swing + [0])
            c, s = math.cos(-w), math.sin(-w)
            R[f] = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
        poses.append((frame, way, hips, {n: quat(r) for n, r in R.items()}))
    tr = {n: dict(q=[]) for n in ["Root"] + [b[1] for b in BONES] + [f for f, _ in flaps]}
    tr["Root"]["p"], tr["Pelvis"]["p"], last, k = [], [], {}, 0
    root = quat(UP) * [-1, 1, -1, 1]
    for f in range(poses[-1][0] + 1):
        while k + 1 < len(poses) - 1 and poses[k + 1][0] <= f:
            k += 1
        a, b = poses[k], poses[min(k + 1, len(poses) - 1)]
        u = min(1, (f - a[0]) / (b[0] - a[0])) if b[0] > a[0] else 0
        way, hips = a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u
        g = UP @ [way[0], 0, way[2]]
        tr["Root"]["q"].append([round(float(v), 6) + 0.0 for v in root])
        tr["Root"]["p"].append([round(float(v), 3) + 0.0 for v in (g[0], -g[1], g[2])])
        tr["Pelvis"]["p"].append([round(float(v), 3) + 0.0 for v in (hips[0], -hips[1] - way[1], hips[2])])
        for n in a[3]:
            q = between(a[3][n], b[3][n], u) * [-1, 1, -1, 1]
            if n in last and q @ last[n] < 0:
                q = -q
            last[n] = q
            tr[n]["q"].append([round(float(v), 6) + 0.0 for v in q])
    return dict(index=index, move=name, name=name, frames=poses[-1][0] + 1, fps=60, blend=3, hand_events=[], tracks=tr)


# ---------------------------------------------------------------- everything
def convert(disc, n, out):
    name = NAMES[n].lower().replace("-", "_") if n < len(NAMES) else "fighter%d" % n
    for d in ("textures", "clips"):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    m = Model(disc, n)
    J, zero, extra = skeleton(m), np.zeros(3), EXTRA.get(n, {})
    parts = [(i, b, zero) for i, b, _, _ in BONES]
    for i, b in extra.items():
        b = b[0] if isinstance(b, tuple) else b
        at = -next(o for a, _, o in J if a == b) if b.startswith("Skirt") else m.offset(i)
        parts.append((i, b, at))
    if n not in EXTRA:
        print("fighter %d: its extra parts (%d) are not sorted yet; add them to EXTRA and SPARE" % (n, len(m.nodes) - 19))
    for c in range(2, 8):
        pics = m.pictures(disc, c)
        for k, p in enumerate(pics):
            Image.fromarray(p).save(os.path.join(out, "textures", "%s_c%d_%02d.png" % (name, c - 1, k)))
        t = write_glb(os.path.join(out, "%s_c%d.glb" % (name, c - 1)), "%s_c%d" % (name, c - 1), m, J, [("%s_c%d" % (name, c - 1), parts)], pics)
        if c == 2 and n in SPARE:
            write_glb(os.path.join(out, name + "_hands.glb"), name + "_spare", m, J, [(k, [(i, b, zero)]) for k, (i, b) in SPARE[n].items()], pics)
    with open(os.path.join(out, name + "_skeleton.json"), "w", encoding="utf-8") as w:
        json.dump([dict(name=a, parent=p, pos=[round(float(x) * s + 0.0, 4) for x, s in zip(o, (1, -1, 1))],
                        rot=[0.0, 0.0, 0.0, 1.0] if p >= 0 else [-0.707107, 0.0, 0.0, 0.707107]) for a, p, o in J], w, indent=1)
    print("%s: %d triangles, %d bones, 6 colours" % (name, t, len(J)))
    flaps, rows = [v for v in extra.values() if isinstance(v, tuple)], []
    files = [("common", 0, 0), ("own", n + 4, 1000)] + ([("team", n + 49, 2000)] if n + 49 < 77 else [])
    for group, number, base in files:
        b, done = disc.entry("WPLMOT.AFS", number), 0
        numbers = bank(b)
        first = {}
        for k, v in sorted(numbers.items()):
            K, then = keys(b, v)
            if len(K) < 2:
                continue
            if v in first:
                rows.append(dict(clip=first[v], number=base + k, frames="", poses="", then="", forward_cm=""))
                continue
            f = first[v] = "%s_%04d" % (group, base + k)
            c = clip(K, f, base + k, flaps)
            with open(os.path.join(out, "clips", f + ".json"), "w", encoding="utf-8") as w:
                json.dump(c, w, separators=(",", ":"))
            after = next((base + q for q, a in sorted(numbers.items()) if a == then), "")
            rows.append(dict(clip=f, number=base + k, frames=c["frames"] - 1, poses=len(K), then=after, forward_cm=round(K[-1][1][2] - K[0][1][2], 1)))
            done += 1
        print("%s: %d clips" % (group, done))
    with open(os.path.join(out, "clips", "index.csv"), "w", encoding="utf-8", newline="") as w:
        d = csv.DictWriter(w, list(rows[0]))
        d.writeheader()
        d.writerows(rows)
    moves = pj_moves.fighter(pj_moves.Program(disc), n)
    with open(os.path.join(out, "moves.json"), "w", encoding="utf-8") as w:
        json.dump(moves, w, indent=1)
    print("moves.json: %d commands, %d states" % (len(moves["commands"]), len(moves["states"])))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    convert(Disc(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
