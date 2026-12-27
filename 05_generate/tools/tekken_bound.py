"""The bound: a hit slams an airborne opponent onto the shoulders, legs up, long enough for a dash and one more string.

A custom mix, not one game's rules: Tekken 8's animation (aDw_tatakiB), Tekken 6's follow-up (dash into d+4,2,1+2 connects),
one per combo. This replaces FightMan's nj_bound state under the same name, so routes and gauge rules in gen_fe.py apply.
Hits after the bound pop lower and drift less (AFTER_BOUND in gen_fe.py): that keeps a combo from carrying to the ring edge.
The clip comes from the user's own export: 02_normalize/tools/export_named.py ... 02_normalize/anim_floor ... aDw_tatakiB.
"""
import json

import gen_fe as G
import tekken_floor as F

SOURCE = "aDw_tatakiB"
NAME = "tk_bound"                                  # clip name; the state stays nj_bound
# (frame of the state, frame of the game's clip): slam and rebound at the game's speed, the shoulder stand held longer,
# because Paul's bound moves recover 45-49 frames after they hit (db+2, b+1,2) and he still has to dash
TIMING = [(0, 0), (16, 16), (62, 27), (86, 54)]
HITTABLE = 84                                      # last frame a normal hit picks the opponent up


def _source(i, timing):
    for (a, x), (b, y) in zip(timing, timing[1:]):
        if i <= b:
            return x + (y - x) * (i - a) / (b - a)
    return timing[-1][1]


def clip(files, source=SOURCE, name=NAME, timing=TIMING):
    """The game's clip played with another timing."""
    src = json.load(open(files[source]))
    n = timing[-1][0] + 1
    out = dict(src, name=name, frames=n - 1, tracks={})
    for bone, t in src["tracks"].items():
        new = out["tracks"][bone] = {}
        for k, v in t.items():
            if not isinstance(v, list) or len(v) < 2:
                new[k] = v
                continue
            new[k] = []
            for i in range(n):
                w = _source(i, timing)
                j = min(int(w), len(v) - 1)
                a, b, u = v[j], v[min(j + 1, len(v) - 1)], w - int(w)
                if k == "q" and sum(x * y for x, y in zip(a, b)) < 0:
                    b = [-x for x in b]
                c = [x + (y - x) * u for x, y in zip(a, b)]
                if k == "q":
                    m = sum(x * x for x in c) ** 0.5
                    c = [x / m for x in c]
                new[k].append(c)
    return out


def add(folder):
    n = TIMING[-1][0]
    # Airborne by body mark only, as in tekken_wall.py: with stance = airborne the rest of the juggle's flight is added
    text = G.HEADER_STATE + '; Reaction keys: "nj_bound"\n[State nj_bound]\n; Bound (Tekken 8: %s)\nframes = %d\nnext = down\nfree = false\n' % (SOURCE, n)
    text += 'body_marks = [{"frames":[1,%d],"airborne":true}]\npush = true\nfloor_support = true\nhurtable = true\nmovement_fallback = stay\n' % HITTABLE
    for i, f in enumerate((3, 72), 1):
        text += "\n[Event %d]\nframe = %d\nclock = state\nsound = ground:fall\n" % (i, f)
    F.put_state(folder, "reactions", "nj_bound", text)
    F.put_clip(folder, "nj_bound", 'clip = "%s"\nblend_frames = 4' % NAME)
    return {"nj_bound": "Bound"}
