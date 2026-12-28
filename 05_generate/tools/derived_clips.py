"""Clips Paul needs that are not one Tekken clip each: his jump cut into FightingEngine's jump states, forward and back
jumps (the game plays the same clip and moves him by code) and the run loop. All other clips in 02_normalize/anim_extra
are added as they are."""
import copy
import glob
import json
import os

PREP, GROUND = 8, 39                  # jump clip: samples 0-7 crouch, 8-38 in the air, 39 on landing
FORWARD, BACK = 144, -125             # travel of a forward / back jump in clip units (1.04 cm), about 1.5 m and 1.3 m
STAGE = {"1": 15, "2": 23, "3": 31, "4": 31}        # sample of the jump at which each falling attack takes over

CANCEL_AT = 20                        # f,F+2,2 turns into its cancel on this frame

CHARGED = {"Pl_spfk": (11, 18, 18), "Pl_midlp": (14, 20, 20), "pol_kawapo": (15, 29, 29)}      # charge frame, hit frame in the clip, the same again: the wait is in the slowed wind-up (`charge` in the mechanics file)


def cut(clip, name, a, b):
    n = b - a
    out = dict(clip, name=name, frames=n - 1, tracks={})
    for bone, t in clip["tracks"].items():
        out["tracks"][bone] = {k: ([v[min(i, len(v) - 1)] for i in range(a, b)] if isinstance(v, list) else v) for k, v in t.items()}
    return out


def travel(clip, name, start, end, dist):
    """Add even forward motion between two samples."""
    out = copy.deepcopy(clip)
    out["name"] = name
    n = clip["frames"] + 1
    t = out["tracks"]["Top"]
    p = t.get("p") or [[0, 0, 0]]
    t["p"] = [[p[min(i, len(p) - 1)][0], p[min(i, len(p) - 1)][1],
               p[min(i, len(p) - 1)][2] + dist * min(1, max(0, (i - start) / (end - start)))] for i in range(n)]
    return out


def charged(clip, name, at, first, hit):
    """What is left of a move from frame `at` on, slowed so that frame `first` (the hit) comes on frame `hit`.
    Travel starts from zero again, because the state is entered part-way through the move."""
    where = [at + (first - at) * (i + 1) / (hit - at) for i in range(hit - at)] + list(range(first + 1, clip["frames"] + 2))
    out = dict(clip, name=name, frames=len(where) - 1, tracks={})
    for bone, t in clip["tracks"].items():
        new = out["tracks"][bone] = {}
        for k, v in t.items():
            if not isinstance(v, list):
                new[k] = v
                continue
            new[k] = []
            for w in where:
                i = min(int(w) - 1, len(v) - 1)
                a, b, u = v[i], v[min(i + 1, len(v) - 1)], w - int(w)
                if k == "q" and sum(x * y for x, y in zip(a, b)) < 0:
                    b = [-x for x in b]
                c = [x + (y - x) * u for x, y in zip(a, b)]
                if k == "q":
                    n = sum(x * x for x in c) ** 0.5
                    c = [x / n for x in c]
                new[k].append(c)
    p, zero = out["tracks"]["Top"]["p"], clip["tracks"]["Top"]["p"][at - 1]
    out["tracks"]["Top"]["p"] = [[q[0] - zero[0], q[1], q[2] - zero[2]] for q in p]
    return out


def join(a, b, name):
    out = dict(a, name=name, frames=a["frames"] + b["frames"] + 1, tracks={})
    na, nb = a["frames"] + 1, b["frames"] + 1
    for bone, t in a["tracks"].items():
        u = b["tracks"].get(bone, t)
        out["tracks"][bone] = {}
        for k, v in t.items():
            if not isinstance(v, list):
                out["tracks"][bone][k] = v
                continue
            w = u.get(k, v)
            x, y = [v[min(i, len(v) - 1)] for i in range(na)], [w[min(i, len(w) - 1)] for i in range(nb)]
            if bone == "Top" and k == "p":
                y = [[q[0], q[1], q[2] + x[-1][2]] for q in y]
            out["tracks"][bone][k] = x + y
    return out


def shorter_pair(attacker, victim, share):
    """Both halves of a throw, the attacker travelling only `share` of the way. The same distance comes off both in every frame, so the
    grip stays exact (they face each other: forward is +z for one and -z for the other)."""
    a, v = json.load(open(attacker)), json.load(open(victim))
    way = [p[2] * (1 - share) for p in a["tracks"]["Top"]["p"]]
    a["tracks"]["Top"]["p"] = [[x, y, z - w] for (x, y, z), w in zip(a["tracks"]["Top"]["p"], way)]
    v["tracks"]["Top"]["p"] = [[x, y, z + w] for (x, y, z), w in zip(v["tracks"]["Top"]["p"], way)]
    return [a, v]


def clips(normalize):
    files = {os.path.basename(f)[10:-5]: f for f in glob.glob(os.path.join(normalize, "anim_extra", "move_*.json"))}
    load = lambda n: json.load(open(files[n]))
    out = [files[n] for n in sorted(files) if not n.startswith(("Co_jp", "sRUN__0"))]
    jump = json.load(open(os.path.join(normalize, "anim_moves", "move_1498_Pl_sJUMP_.json")))
    air = cut(jump, "Pl_jump_air", PREP, GROUND)
    span = GROUND - PREP
    out += [cut(jump, "Pl_jump_prep", 0, PREP), air, travel(air, "Pl_jump_airF", 0, span, FORWARD), travel(air, "Pl_jump_airB", 0, span, BACK),
            cut(jump, "Pl_jump_land", GROUND, jump["frames"] + 1)]
    for n in sorted(files):
        if n.startswith("Co_jp") and n[-1] in STAGE:
            c, left = load(n), GROUND - STAGE[n[-1]]
            out += [c, travel(c, n + "F", 0, left, FORWARD * left / span), travel(c, n + "B", 0, left, BACK * left / span)]
    for name, (at, first, hit) in CHARGED.items():
        src = json.load(open(glob.glob(os.path.join(normalize, "anim_moves", "move_*_%s.json" % name))[0]))
        out.append(charged(src, name + "_charged", at, first, hit))
    cancel = load("tekki_cl")                     # starts with the same 20 frames as f,F+2,2, which Paul has just played
    out.append(cut(cancel, "tekki_cl_end", CANCEL_AT, cancel["frames"] + 1))
    out.append(join(load("sRUN__02F"), load("sRUN__03F"), "sRUN__loop"))
    return out


def names(normalize):
    return [c["name"] if isinstance(c, dict) else json.load(open(c))["name"] for c in clips(normalize)]
