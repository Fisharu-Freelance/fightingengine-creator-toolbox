"""A fighter's own poses for the engine's movement, hit, fall, get-up and round states. Called by build_character.py.

Recipe, sheet: "motions": {"hit_mid": "clip", ...}, or a file with such a list, or a list of both (later ones win).
    "clip"                 the whole clip, stretched to the length of the motion that was there
    "clip 10 40"           only frames 10 to 40; "clip 40 40" = one pose held; "clip 40 10" = backwards
    "a 0 12 + b 0 20"      one after the other, the time shared by their lengths
    ... "loop"             plays at its own speed, again and again
    ... "fly"              the hips rise and fall as in the motion that was there: for launches, falls and slams
    ... "=150"             the state gets this many frames
The way over the floor stays that of the motion that was there (FightMan's), so distances, combos and get-ups keep working.
By hand: import the clip, then choose it in the state under Clip.
"""
import json
import os
import re
import struct

import numpy as np

import gen_fe as G


def read(path):
    b = open(path, "rb").read()
    n, k, _ = struct.unpack_from("<3I", b, 8)
    o, names = 20, []
    for _ in range(k):
        size, = struct.unpack_from("<I", b, o)
        names.append(b[o + 4:o + 4 + size].decode().lower())
        o += 4 + size
    return names, np.frombuffer(b, "<f4", n * k * 16, o).reshape(n, k, 4, 4)[:, :, 3, :3]


def turn(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def height(skeleton, clip, bone, f):
    """How high the bone is above the clip's Root, in the clip's units"""
    line, by = [], {b["name"]: b for b in skeleton}
    while bone != "Root":
        line.append(bone)
        bone = skeleton[by[bone]["parent"]]["name"]
    m, v = np.eye(3), np.zeros(3)
    for name in ["Root"] + line[::-1]:
        t = clip["tracks"].get(name, {})
        pick = lambda k, rest: t[k][min(f, len(t[k]) - 1)] if t.get(k) else rest
        if name != "Root":
            v = v + m @ np.array(pick("p", by[name]["pos"]), float)
        m = m @ turn(pick("q", by[name]["rot"]))
    return v[2]


def parse(state, text, clips):
    words = text.split()
    mode = {w for w in words if w in ("loop", "fly")}
    size = [int(w[1:]) for w in words if w.startswith("=")]
    parts = []
    for part in " ".join(w for w in words if w not in ("loop", "fly") and not w.startswith("=")).split("+"):
        v = part.split()
        if not v or len(v) not in (1, 3) or v[0] not in clips:
            raise SystemExit("motions: %s: %r: write a clip's name and, if wanted, its first and last frame" % (state, part.strip()))
        last = clips[v[0]]["frames"] - 1
        a, b = (int(v[1]), int(v[2])) if len(v) == 3 else (0, last)
        parts.append((clips[v[0]], min(a, last), min(b, last)))
    return parts, mode, size[0] if size else None


def make(state, parts, mode, frames, way, hips, skeleton, body, pelvis, unit):
    """One clip for the state. way = metres (side, up, forward) of the old motion's root, hips = height of its hips"""
    total, picks = sum(abs(b - a) + 1 for _, a, b in parts), []
    for f in range(frames):
        t = f % total if "loop" in mode else f * (total - 1) / max(1, frames - 1)
        for c, a, b in parts:
            n = abs(b - a) + 1
            if t <= n - 1 or (c, a, b) == parts[-1]:
                picks.append((c, int(round(a + (1 if b >= a else -1) * min(t, n - 1)))))
                break
            t = max(0, t - n)
    names = set().union(*(c["tracks"] for c, _, _ in parts))
    rest = {b["name"]: b for b in skeleton}
    tracks = {}
    for n in names:
        if n not in rest:
            continue
        keys = {k for c, _, _ in parts for k in c["tracks"].get(n, {}) if c["tracks"][n][k]}
        get = lambda c, f, k: c["tracks"][n][k][min(f, len(c["tracks"][n][k]) - 1)] if c["tracks"].get(n, {}).get(k) else rest[n]["pos" if k == "p" else "rot"]
        tracks[n] = {k: [list(get(c, f, k)) for c, f in picks] for k in keys}
    tracks["Root"]["p"] = [[0, 0, 0] if way is None else [float(way[min(f, len(way) - 1)][i]) / unit for i in (0, 2, 1)] for f in range(frames)]
    if "fly" in mode and hips is not None:
        base = tracks[body].setdefault("p", [list(rest[body]["pos"]) for _ in range(frames)])
        for f, (c, k) in enumerate(picks):                      # Root lies on its back: up is -y of the first bone
            want = float(hips[min(f, len(hips) - 1)] - (0 if way is None else way[min(f, len(way) - 1)][1])) / unit       # the root carries its share already
            base[f] = [base[f][0], base[f][1] - (want - height(skeleton, c, pelvis, k)), base[f][2]]
    return {"name": "mo_" + state, "frames": frames, "fps": 60, "tracks": tracks}


def load(conf, full):
    out = {}
    for c in conf if isinstance(conf, list) else [conf]:
        out.update(json.load(open(full(c), encoding="utf-8")) if isinstance(c, str) else c)
    return {k: v for k, v in out.items() if not k.startswith("//")}


def apply(out, sheet, clips, skeleton, full):
    """Points the states to the new clips. Returns the clips to add."""
    want = load(sheet["motions"], full)
    p = os.path.join(out, "character.feanim")
    text = open(p, encoding="utf-8").read()
    files = {f[:-7]: os.path.join(b, f) for b, _, fs in os.walk(os.path.join(out, "motion")) for f in fs if f.endswith(".fepose")}
    body = next(b["name"] for b in skeleton if b["parent"] == 0)
    pelvis = next(b["name"] for b in skeleton if b["name"].lower() == "pelvis")
    unit, made, gone = sheet.get("root_scale", 0.01), [], []
    for state, how in want.items():
        block = re.search(r"(?ms)^\[State %s\]\n(.*?)(?=^\[State |\Z)" % re.escape(state), text)
        path = next((q for q in (os.path.join(out, s, state + ".festate") for s in ("states", "reactions")) if os.path.exists(q)), None)
        if not block or not path:
            gone.append(state)
            continue
        parts, mode, size = parse(state, how, clips)
        old = re.search(r'(?m)^clip = "?([^"\n]+)"?', block.group(1))
        way = hips = None
        body_text = open(path, encoding="utf-8").read()
        frames = size or int(re.search(r"(?m)^frames = (\d+)", body_text).group(1))
        if old and old.group(1) in files:
            names, pos = read(files[old.group(1)])
            root = next((names.index(x) for x in ("top", "root") if x in names), None)
            way = None if root is None else pos[:, root] - pos[0, root]
            hips = pos[:, next(names.index(x) for x in ("pelvis", "hip", "hips") if x in names), 1]
            if not size and "loop" not in mode:
                frames = max(frames, len(pos)) if not re.search(r"(?m)^airborne\.motion = animation", body_text) else len(pos)
        if size:
            G.write(path, re.sub(r"(?m)^frames = \d+", "frames = %d" % size, body_text, count=1))
        made.append(make(state, parts, mode, frames, way, hips, skeleton, body, pelvis, unit))
        new = re.sub(r"(?m)^motion_library = .*\n", "", block.group(1))
        new = re.sub(r"(?m)^clip = .*", 'clip = "mo_%s"' % state, new, count=1)
        text = text[:block.start(1)] + new + text[block.end(1):]
    if gone:
        print("motions: this build has no state", ", ".join(gone))
    G.write(p, text)
    return made
