"""The tornado, the one big extender of a combo (Tekken 8 is the baseline). Style in `air_extender` in the mechanics file:

tornado   Tekken 8: the hit spins an airborne opponent head down (dw_AIR_twist); they land on the shoulders, bounce and can be picked
          up with a dash. The game throws them 2 m away; ours goes TRAVEL of that, so that a combo doesn't carry to the ring edge.
bound     the older games' extender: a slam onto the shoulders, legs up, on the spot (aDw_tatakiB, held longer than in the game). Not used by Paul.

Either way one per combo. This replaces FightMan's nj_bound state under the same name, so routes and gauge rules in gen_fe.py apply
(gauge and rules are called `tornado`, whichever style is on; nj_bound is the engine's own name).
Hits after the tornado pop lower and drift less (AFTER_TORNADO in gen_fe.py): that keeps a combo from carrying to the ring edge.
The clip comes from the user's own export: 02_normalize/tools/export_named.py ... 02_normalize/anim_floor ... dw_AIR_twist aDw_tatakiB.
"""
import json

import gen_fe as G
import tekken_floor as F

STYLES = {"tornado": ("dw_AIR_twist", [(0, 0), (98, 98)], 78, (40, 78), "Tornado"),
          "bound": ("aDw_tatakiB", [(0, 0), (16, 16), (62, 27), (86, 54)], 84, (3, 72), "Bound")}      # clip, timing, HITTABLE, floor sounds, label
STYLE = "tornado"
TRAVEL = 0.15                                      # share of the way the tornado clip covers (2 m)
SOURCE = STYLES[STYLE][0]
NAME = "tk_tornado"                                  # clip name; the state stays nj_bound
# timing: (frame of the state, frame of the game's clip). The old bound's shoulder stand is held longer than in the game
# HITTABLE: last frame a normal hit picks the opponent up


def use(style):
    """Choose the style before clip() and add()."""
    global STYLE, SOURCE
    STYLE, SOURCE = style, STYLES[style][0]


def _source(i, timing):
    for (a, x), (b, y) in zip(timing, timing[1:]):
        if i <= b:
            return x + (y - x) * (i - a) / (b - a)
    return timing[-1][1]


def clip(files, source=None, name=NAME, timing=None):
    """The game's clip played with another timing."""
    way = TRAVEL if source is None and STYLE == "tornado" else 1
    source, timing = source or SOURCE, timing or STYLES[STYLE][1]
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
    if way != 1:
        out["tracks"]["Top"]["p"] = [[x, y, z * way] for x, y, z in out["tracks"]["Top"]["p"]]
    return out


def add(folder):
    _, timing, last, thuds, label = STYLES[STYLE]
    n = timing[-1][0]
    # Airborne by body mark only, as in tekken_wall.py: with stance = airborne the rest of the juggle's flight is added
    text = G.HEADER_STATE + '; Reaction keys: "nj_bound"\n[State nj_bound]\n; %s (Tekken 8: %s)\nframes = %d\nnext = down\nfree = false\n' % (label, SOURCE, n)
    text += 'body_marks = [{"frames":[1,%d],"airborne":true}]\npush = true\nfloor_support = true\nhurtable = true\nmovement_fallback = stay\n' % last
    for i, f in enumerate(thuds, 1):
        text += "\n[Event %d]\nframe = %d\nclock = state\nsound = ground:fall\n" % (i, f)
    F.put_state(folder, "reactions", "nj_bound", text)
    F.put_clip(folder, "nj_bound", 'clip = "%s"\nblend_frames = 4' % NAME)
    return {"nj_bound": label}
