"""Fighter Maker (PlayStation): turn a fighter's motion files into 60 fps clips in the pipeline's JSON format.

    python fm_motion.py <disc folder> <fighter code> <out folder>              e.g. SKULLO
    python fm_motion.py <disc folder> <fighter code> <out folder> --poses 45   list the poses and lengths of strike 45 (no files)

Writes <out>/clips/<group>_<number>_<name>.json and <out>/clips/index.csv. Groups:
  basic   KIHON/K_x.MEM     stance, guard, steps, dash, down, run, rolls
  strike  DAGEKI/D_x.MEM    punches, kicks, specials
  throw   NAGE/N_x.MEM      every throw twice: _a = thrower, _b = victim (made for the thrower's opponent, see game.md)
  pose    KATIMAKE/M_x.MEM  win and lose
  react   OTHER/YARARE.MEM  hit reactions, one set for all fighters
  common  OTHER/TOKUSHU.MEM getting up, one set for all fighters (the disc holds no names; ours describe the pictures)

How a motion works (read from the program, see game.md): a list of keys. The first key is the pose the fighter happens to be in and
lasts "blend in" frames; then every stored pose lasts its own number of frames, during which the body moves on to the next pose; the
last pose moves to one of the fighter's 5 base poses. Angles go the short way round, with one of three easing curves per body part.
"""
import csv
import json
import math
import os
import re
import struct
import sys

import numpy as np

import fm_model

BLOCK, PAYLOAD, POSE = 0x2000, 0x300, 84
PER_BLOCK = 87                                                    # poses in every block after the first
# file, number of motions, start of the motion table in block 0, poses in block 0 (tables at 800e53a0 in the program)
LAYOUT = dict(basic=("KIHON/K_%s.MEM", 21, 0, 79), strike=("DAGEKI/D_%s.MEM", 40, 0x1000, 22), throw=("NAGE/N_%s.MEM", 12, 0x1000, 34),
              pose=("KATIMAKE/M_%s.MEM", 2, 0, 87), common=("OTHER/TOKUSHU.MEM", 22, 0, 78), react=("OTHER/YARARE.MEM", 29, 0, 72))
BASIC = ["standing", "standing guard", "crouching guard", "high guard impact", "mid guard impact", "low guard impact", "throw miss",
         "turn around", "move forward", "move backward", "move background", "move foreground", "dash forward", "dash backward",
         "dash background", "dash foreground", "down face up", "down face down", "running", "drop roll background", "drop roll foreground"]
REACT = ["bounce on back", "bounce on belly", "stagger a", "stagger b", "upper", "upper left", "upper right", "mid center", "mid upper",
         "mid lower", "mid left", "mid right", "lower center", "lower back", "lower left", "lower right", "fall down", "slam",
         "blow away a", "blow away b", "unnamed 2", "trip left", "trip right", "float", "bend back b small", "bend back c small",
         "bend back a big", "bend back b big", "bend back c big"]
# our own names, given after looking at the pictures; sides as stored: x travel below 0 / above 0
COMMON = ["get up from %s, %s%s" % (a, b, c) for a in ("back", "belly") for c in ("", ", turned") for b in
          ("in place", "roll forward", "roll backward", "roll side 1", "roll side 2")] + ["stumble forward", "stumble forward turning"]
BASE = ["standing", "standing guard", "crouching guard", "lying face up", "lying face down"]       # the 5 poses motions start and end in
# which easing number (nibble) moves which bones: nibble 0 travel, 1 hip height, then these (first bone, count)
GROUPS = [(0, 1), (1, 2), (3, 3), (6, 3), (9, 3), (12, 3)]
CURVES = [lambda t: t, lambda t: t * t, lambda t: 1 - (1 - t) ** 2, lambda t: t]                        # even, soft start, soft end, even


def s12(v):
    return v - 4096 if v & 2048 else v


def short(d):
    """an angle difference the short way round (4096 = full turn)"""
    return (d + 2048) % 4096 - 2048


class Pose:
    """One 84-byte pose record."""

    def __init__(self, b):
        w0, w1 = struct.unpack_from("<HH", b)
        self.kind = w0 & 15                                       # 0 = empty record
        self.hands = (w0 >> 6 & 7, w1 >> 13)
        self.hip = -(w1 & 0xFFF) if not w1 & 0x1000 else (w1 & 0x1FFF) - 0x2000     # Y is down: -404 = 404 units above the floor
        high = struct.unpack_from("<II", b, 0x40)
        self.rot = np.zeros((15, 3))
        for i in range(15):
            v = struct.unpack_from("<I", b, 4 + 4 * i)[0]
            z = v >> 24 | (high[i // 8] >> 4 * (i % 8) & 15) << 8
            self.rot[i] = s12(v & 0xFFF), s12(v >> 12 & 0xFFF), s12(z)
        self.z, self.x, self.turn = struct.unpack_from("<3h", b, 0x48)
        self.frames = b[0x4E]
        self.ease = [struct.unpack_from("<I", b, 0x50)[0] >> 4 * i & 15 for i in range(8)]


class Step:
    """One 16-byte step record: how a motion is entered or left."""

    def __init__(self, b):
        self.z, self.x, self.turn = struct.unpack_from("<3h", b)
        self.frames = b[8]
        code = struct.unpack_from("<I", b, 8)[0] >> 21 & 7        # 0 standing, 1 crouching, 2 on the back, 3 on the belly, 4 = any pose
        self.any = code > 3
        self.base = {1: 2, 2: 3, 3: 4}.get(code, 0)               # number in BASE
        self.ease = [struct.unpack_from("<I", b, 12)[0] >> 4 * i & 15 for i in range(8)]


class Motions:
    """All motions of one .MEM file."""

    def __init__(self, path, group):
        _, self.count, table, first = LAYOUT[group]
        raw = open(path, "rb").read()
        P = [raw[i + PAYLOAD:i + BLOCK] for i in range(0, len(raw), BLOCK)]
        self.head = P[0]
        steps = table + 4 * self.count
        start = steps + 32 * self.count
        rec = [P[0][start + POSE * i:start + POSE * (i + 1)] for i in range(first)]
        for p in P[1:]:
            rec += [p[POSE * i:POSE * (i + 1)] for i in range(PER_BLOCK)]
        self.poses = [Pose(r) if len(r) == POSE else None for r in rec]
        self.rows = []
        for m in range(self.count):
            a, b = struct.unpack_from("<HH", P[0], table + 4 * m)
            n = a >> 10                                           # number of the step pair; 63 = none (a loop or a held pose)
            st = [None if n == 63 else Step(P[0][steps + 32 * n + 16 * k:][:16]) for k in (0, 1)]
            self.rows.append((a & 0x3FF, b & 0x3FF, *st))

    def poses_of(self, m):
        a, b, _, _ = self.rows[m]
        if a == 0x3FF or b < a:
            return []
        p = self.poses[a:b + 1]
        return p if all(q and q.kind for q in p) else []

    def length(self, m):
        """frames as the game counts them: blend in + every pose"""
        st = self.rows[m][2]
        return (st.frames if st else 0) + sum(p.frames for p in self.poses_of(m))


class Key:
    def __init__(self, rot, hip, z, x, turn, frames, ease, hands):
        self.rot, self.hip, self.z, self.x, self.turn, self.frames, self.ease, self.hands = rot, hip, z, x, turn, frames, ease, hands


def key(p, frames=None):
    return Key(p.rot, p.hip, p.z, p.x, p.turn, p.frames if frames is None else frames, p.ease, p.hands)


def keys(mo, m, base):
    """The key list of motion m; base = the fighter's 5 base poses."""
    P, (_, _, a, b) = mo.poses_of(m), mo.rows[m]
    if not P:
        return []
    out = []
    if a:
        q = base[a.base]                                          # in a fight: the pose the body is in at that moment
        out.append(Key(q.rot, q.hip, a.z, a.x, a.turn, a.frames, a.ease, q.hands))
    out += [key(p) for p in P]
    if b:
        q = base[b.base]
        out.append(Key(q.rot, q.hip, b.z, b.x, b.turn, b.frames, b.ease, q.hands))
    return out


def tween(k, n, t):
    """(angles, hip height, z, x, turn, hands) t frames into key k on the way to key n - the game's own rule (800381e0)"""
    f = t * 512 // k.frames / 512 if k.frames else 1.0
    w = [CURVES[min(e, 3)](f) for e in k.ease]
    lerp = lambda a, b, u: a + (b - a) * u
    rot = np.zeros((15, 3))
    for g, (i, c) in enumerate(GROUPS):
        d = short(n.rot[i:i + c] - k.rot[i:i + c])
        if i == 0:
            d[0, 1] = short(n.rot[0, 1] + n.turn - k.rot[0, 1] - k.turn)
        rot[i:i + c] = k.rot[i:i + c] + d * w[2 + g]
    rot[0, 1] += k.turn
    return rot, lerp(k.hip, n.hip, w[1]), lerp(k.z, n.z, w[0]), lerp(k.x, n.x, w[0]), k.hands


def sample(K, loop=False):
    """One entry per frame, starting at frame 0; the last entry is the last key itself. Travel and turn count from the first key."""
    first, a, out = K[0], -K[0].turn * math.pi / 2048, []
    c, s = math.cos(a), math.sin(a)

    def blend(k, n, t):
        rot, hip, z, x, hands = tween(k, n, t)
        rot[0, 1] -= first.turn
        z, x = z - first.z, x - first.x
        return rot, hip, c * z - s * x, c * x + s * z, hands

    for k, n in zip(K, K[1:] + (K[:1] if loop else [])):
        out += [blend(k, n, t) for t in range(k.frames)]
    k = K[0] if loop else K[-1]
    return out + [blend(k, k, 0)]


def matrix(a):
    """Ry * Rx * Rz of angles in 1/4096 turns"""
    x, y, z = np.asarray(a) * math.pi / 2048
    (cx, sx), (cy, sy), (cz, sz) = ((math.cos(v), math.sin(v)) for v in (x, y, z))
    return (np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
            @ np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]))


def quat(m):
    t = np.array([1 + m[0, 0] + m[1, 1] + m[2, 2], 1 + m[0, 0] - m[1, 1] - m[2, 2], 1 - m[0, 0] + m[1, 1] - m[2, 2], 1 - m[0, 0] - m[1, 1] + m[2, 2]])
    i = int(t.argmax())
    s = math.sqrt(t[i]) * 2
    a, b, c = (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s
    d, e, f = (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s
    return np.array([(a, b, c, s / 4), (s / 4, d, e, a), (d, s / 4, f, b), (e, f, s / 4, c)][i])


C = np.diag([1.0, -1.0, -1.0])                                    # game axes -> Y up, facing +Z
UP = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)          # Y up -> the pipeline's Z up, first bone only


def clip(K, scale, name, index, move, loop=False):
    """The pipeline's clip: rotations (x, y, z, w) and cm, both with Y mirrored; travel sits on the bone Root."""
    S = sample(K, loop)
    tr = {n: dict(q=[]) for n in ["Root"] + fm_model.BONES}
    tr["Root"]["p"], tr["Pelvis"]["p"] = [], []
    last = {}

    def put(n, m):
        x, y, z, w = quat(m)
        q = np.array([-x, y, -z, w])
        if n in last and q @ last[n] < 0:
            q = -q
        last[n] = q
        tr[n]["q"].append([round(float(v), 6) + 0.0 for v in q])

    for rot, hip, z, x, _ in S:
        put("Root", UP)
        g = UP @ (C @ np.array([x, 0, z])) * scale * 100
        tr["Root"]["p"].append([round(float(v), 3) + 0.0 for v in (g[0], -g[1], g[2])])
        tr["Pelvis"]["p"].append([0.0, round(float(hip) * scale * 100, 3), 0.0])       # up = -hip; mirrored again by the format
        for i, n in enumerate(fm_model.BONES):
            put(n, C @ matrix(rot[i]) @ C)
    hands, was = [], None
    for f, s in enumerate(S):
        if s[4] != was:
            hands.append([f, *s[4]])
            was = s[4]
    return dict(index=index, move=move, name=name, frames=len(S), fps=60, blend=K[0].frames, hand_events=hands, loop=loop, tracks=tr)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def names(group, mo):
    text = lambda o: mo.head[o:o + 24].decode("ascii", "replace").strip()
    if group == "basic":
        return BASIC
    if group == "react":
        return REACT
    if group == "strike":
        return [text(100 * i) for i in range(40)]
    if group == "throw":
        return [text(64 * (i // 2)) + (" b" if i % 2 else " a") for i in range(12)]
    return ["win", "lose"] if group == "pose" else COMMON


def load(disc, code, group):
    code = code.split("=")[0]                                     # STYLE=BODY: the style counts here
    f = LAYOUT[group][0]
    return Motions(os.path.join(disc, *(f % code.upper() if "%" in f else f).split("/")), group)


def base_poses(disc, code):
    """The first stored pose of the motions standing, standing guard, crouching guard, down face up, down face down."""
    mo = load(disc, code, "basic")
    return [mo.poses[mo.rows[m][0]] for m in (0, 1, 2, 16, 17)]


LOOPS = {"standing", "standing guard", "crouching guard", "down face up", "down face down"}


def convert(disc, code, out):
    f = fm_model.Fighter(fm_model.archives(disc, code)[0])
    base = base_poses(disc, code)
    folder = os.path.join(out, "clips")
    os.makedirs(folder, exist_ok=True)
    rows, notes = [], []
    for group in LAYOUT:
        mo = load(disc, code, group)
        done = 0
        for m, name in enumerate(names(group, mo)):
            K = keys(mo, m, base)
            if K and not re.match(r"(THROW|HIT) \d\d", name):      # those are empty slots
                file = "%s_%02d_%s" % (group, m, slug(name))
                c = clip(K, f.scale, file, m, m, loop=name in LOOPS)
                with open(os.path.join(folder, file + ".json"), "w", encoding="utf-8") as w:
                    json.dump(c, w, separators=(",", ":"))
                a, b, st, en = mo.rows[m]
                p = c["tracks"]["Root"]["p"]
                rows.append(dict(clip=file, group=group, number=m, name=name, frames=c["frames"] - 1, blend_in=st.frames if st else "",
                                 starts_from=("any pose" if st.any else BASE[st.base]) if st else "", ends_in=BASE[en.base] if en else "", blend_out=en.frames if en else "",
                                 forward_cm=round(p[-1][1] - p[0][1] + 0.0, 1), left_cm=round(p[-1][0] - p[0][0] + 0.0, 1),
                                 turn_degrees=round(((en.turn - st.turn) % 4096) * 360 / 4096) if st else 0, poses=b - a + 1))
                done += 1
        notes.append("%s: %d clips" % (group, done))
    with open(os.path.join(folder, "index.csv"), "w", encoding="utf-8", newline="") as w:
        d = csv.DictWriter(w, list(rows[0]))
        d.writeheader()
        d.writerows(rows)
    return notes


def main(a):
    if len(a) not in (3, 5):
        raise SystemExit(__doc__)
    if len(a) == 5 and a[3] == "--poses":
        mo = load(a[0], a[1], "strike")
        t = mo.rows[int(a[4])][2].frames
        for i, p in enumerate(mo.poses_of(int(a[4]))):
            print("pose %2d at frame %3d, lasts %2d, hip %d, forward %d, turn %d, hands %s" % (i, t, p.frames, -p.hip, -p.z, p.turn, p.hands))
            t += p.frames
        print("length %d frames" % t)
        return
    print("\n".join(convert(*a[:3])))


if __name__ == "__main__":
    main(sys.argv[1:])
