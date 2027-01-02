"""Export every move of a move list as importer JSON: Fullbody tracks + baked hand poses/animations.

    python export_moves.py <TK8 folder> <movelist.json> <outdir> [--skeleton skeleton.json]

Hands: Tekken drives fingers from per-move extra properties
  0x860A/B/C  hand pose (both/left/right), value = pose<<8 | blend frames
  0x860E      back to default poses (left #1, right #2), value = blend frames
  0x860F/10/11 play a Hand-pool animation (both/left/right), value = hand key index
The pose library itself is not in the moveset, so poses are rebuilt from game data:
  fist   = first frame of Hand pool 174 (right) / 175 (left)  - used for poses 1, 2, 4 and unknown ids
  relaxed= halfway between the bind (open) pose and the fist   - used for pose 3
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "games", "tekken8", "adapter"))
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "games", "tekken8", "adapter"))
import tk8anim  # noqa: E402
from tk8motbin import Motbin, extraprops  # noqa: E402

ROOT_MOTION_BONES = {"Top", "Trans"}
FINGERS = [f + str(k) for f in ("Thumb", "Index", "Middle", "Ring", "Pinky") for k in range(4)]
FIST_POOL = {"R": 174, "L": 175}
POSE_KIND = {1: "fist", 2: "fist", 3: "relaxed", 4: "fist"}


def conv_q(q):
    return [q[0], -q[1], q[2], -q[3]]


def conv_p(p):
    return [p[0], -p[1], p[2]]


def nlerp(a, b, t):
    if sum(x * y for x, y in zip(a, b)) < 0:
        b = [-x for x in b]
    q = [x + (y - x) * t for x, y in zip(a, b)]
    n = sum(x * x for x in q) ** 0.5 or 1.0
    return [x / n for x in q]


def ev_frame(f):
    return max(1, f - 0x8000) if f >= 0x8000 else max(1, f)


class Hands:
    def __init__(self, anm, rest):
        self.a = anm
        self.rest = rest                                   # bone -> raw rest quat (PANM convention)
        self.pose = {}                                     # side -> {kind: {bone: q}}
        for side, pool in FIST_POOL.items():
            tr = anm.animation(1, pool)["bones"]
            fist = {b: list(s[0]["q"]) for b, s in tr.items() if b.startswith(side + "_")}
            open_ = {b: rest[b] for b in fist if b in rest}
            relaxed = {b: nlerp(open_.get(b, q), q, 0.5) for b, q in fist.items()}
            self.pose[side] = {"fist": fist, "relaxed": relaxed}
        self.keys = {anm.entry(1, i)[0]: i for i in range(anm.pool_counts[1])}
        self.unknown = set()

    def hand_anim(self, key_idx):
        if key_idx >= self.a.move_counts[1]:
            return None
        p = self.keys.get(self.a.move_hash(1, key_idx))
        if p is None:
            return None
        r = self.a.animation(1, p)
        return r["bones"] if r else None

    def bake(self, events, frames):
        """Return {bone: [raw quat per frame]} for both hands."""
        state = {s: {"from": self.pose[s]["fist"], "to": self.pose[s]["fist"], "start": 1, "blend": 0, "anim": None, "astart": 1}
                 for s in "LR"}
        evs = sorted(events, key=lambda e: e["frame"])
        out = {}
        cur = {s: dict(self.pose[s]["fist"]) for s in "LR"}
        k = 0
        for f in range(1, frames + 1):
            while k < len(evs) and ev_frame(evs[k]["frame"]) <= f:
                e = evs[k]; k += 1
                pid, v = e["id"], e["value"]
                sides = {0x860A: "LR", 0x860B: "L", 0x860C: "R", 0x860E: "LR",
                         0x860F: "LR", 0x8610: "L", 0x8611: "R"}.get(pid, "")
                for s in sides:
                    st = state[s]
                    if pid in (0x860A, 0x860B, 0x860C, 0x860E):
                        pose, blend = (1 if s == "L" else 2, v) if pid == 0x860E else (v >> 8, v & 0xFF)
                        kind = POSE_KIND.get(pose)
                        if kind is None:
                            self.unknown.add(pose); kind = "fist"
                        st.update({"from": dict(cur[s]), "to": self.pose[s][kind], "start": f, "blend": blend, "anim": None})
                    else:
                        tr = self.hand_anim(v)
                        if tr:
                            st.update({"anim": {b: t for b, t in tr.items() if b.startswith(s + "_")}, "astart": f})
            for s in "LR":
                st = state[s]
                if st["anim"]:
                    i = f - st["astart"]
                    for b, t in st["anim"].items():
                        cur[s][b] = list(t[min(i, len(t) - 1)]["q"])
                else:
                    t = 1.0 if st["blend"] <= 0 else min(1.0, (f - st["start"] + 1) / st["blend"])
                    for b, q in st["to"].items():
                        cur[s][b] = nlerp(st["from"].get(b, q), q, t)
                for b, q in cur[s].items():
                    out.setdefault(b, []).append(q)
        return out


def main(folder, movelist, outdir, skeleton=None):
    os.makedirs(outdir, exist_ok=True)
    a = tk8anim.Anmbin(os.path.join(folder, "moveset.anmbin"))
    m = Motbin(os.path.join(folder, "moveset.motbin"))
    rest = {}
    if skeleton:   # skeleton.json is in .uemodel convention; convert back to raw PANM
        for b in json.load(open(skeleton)):
            q = b["rot"]
            rest[b["name"]] = [q[0], -q[1], q[2], -q[3]]
    hands = Hands(a, rest)
    ml = json.load(open(movelist))
    moves = ml["moves"] if isinstance(ml, dict) else ml
    seen, index = set(), []
    for e in moves:
        for p in e["parts"]:
            if p["move"] in seen or p["anim"] is None:
                continue
            seen.add(p["move"])
            anim = a.animation(0, p["anim"])
            frames = anim["frames"]
            tracks = {}
            for bname, samples in anim["bones"].items():
                if any(bname.endswith("_" + f) for f in FINGERS):
                    continue
                t = {"q": [[round(x, 6) for x in conv_q(s["q"])] for s in samples]}
                if bname in ROOT_MOTION_BONES:
                    t["p"] = [[round(x, 4) for x in conv_p(s["p"])] for s in samples]
                tracks[bname] = t
            hev = [x for x in extraprops(m, p["idx"]) if 0x860A <= x["id"] <= 0x8611]
            for b, qs in hands.bake(hev, frames).items():
                tracks[b] = {"q": [[round(x, 6) for x in conv_q(q)] for q in qs]}
            out = {"index": p["anim"], "move": p["move"], "name": p["move"], "frames": frames, "fps": 60,
                   "hand_events": [[x["frame"], hex(x["id"]), hex(x["value"])] for x in hev], "tracks": tracks}
            fn = "move_%04d_%s.json" % (p["idx"], p["move"])
            json.dump(out, open(os.path.join(outdir, fn), "w"), separators=(",", ":"))
            index.append({"file": fn, "move": p["move"], "idx": p["idx"], "anim": p["anim"], "frames": frames,
                          "hand_events": len(hev)})
    json.dump({"moves": index, "unknown_hand_poses": sorted(hands.unknown)},
              open(os.path.join(outdir, "index.json"), "w"), indent=1)
    print(len(index), "moves exported; unknown hand poses mapped to fist:", sorted(hands.unknown))


if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    sk = sys.argv[sys.argv.index("--skeleton") + 1] if "--skeleton" in sys.argv else None
    if sk in args:
        args.remove(sk)
    main(*args[:3], skeleton=sk)
