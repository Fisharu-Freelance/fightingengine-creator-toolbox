"""Strong Aerial Tailspin: a hit spins an airborne opponent up again, for a follow-up that would not reach otherwise.

Tekken 8's second combo extender next to Tornado (our bound, tekken_bound.py), with its own count: two per combo, the third hit
pushes the opponent far away and ends the juggle. Which moves have it: `tailspin` in the mechanics file. Routes and the count
are in gen_fe.py (TAILSPIN_ROUTE). On a standing opponent these moves keep their normal hit.
The game's data names the reaction: hit condition 723 (airborne) with value 20 gives aDw_drill_L.
The clip comes from the user's own export: 02_normalize/tools/export_named.py ... 02_normalize/anim_floor ... aDw_drill_L.
"""
import math

import gen_fe as G
import tekken_bound as B
import tekken_floor as F

SOURCE = "aDw_drill_L"
NAME = "tk_tailspin"
# (frame of the state, frame of the game's clip). The clip has the height too: up to 1.9 m at its frame 26, floor at 48. The spin
# is held longer than in the game: Paul recovers 39 frames after Deep Dive 1 hits, and running 2 has to reach the opponent after that
TIMING = [(0, 0), (10, 10), (72, 48), (88, 63)]
HITTABLE = 72                                      # last frame a normal hit picks the opponent up
RISE = (18, -65)                                   # frames, start height in clip units (0.7 m): the clip starts at 1.3 m, far above a bounded body
DRIFT = [(1, 72, 0.013)]                            # first frame, last frame, metres per frame away from the attacker


def clip(files):
    out = B.clip(files, SOURCE, NAME, TIMING)
    p = out["tracks"]["Trans"]["p"]
    n, start = RISE
    for i in range(n):                             # up = minus, as in tekken_wall.py
        p[i] = [p[i][0], start + (p[n][1] - start) * math.sin(math.pi / 2 * i / n), p[i][2]]
    return out


def add(folder):
    # Airborne by body mark only: with stance = airborne the rest of the juggle's flight is added to the clip's height
    text = G.HEADER_STATE + '; Reaction keys: "%s"\n[State %s]\n; Strong Aerial Tailspin (Tekken 8: %s)\nframes = %d\nnext = down_prone\nfree = false\n' % (NAME, NAME, SOURCE, TIMING[-1][0])
    text += 'body_marks = [{"frames":[1,%d],"airborne":true}]\npush = true\nfloor_support = true\nhurtable = true\nmovement_fallback = stay\n' % HITTABLE
    text += "\n[Event 1]\nframe = %d\nclock = state\nsound = ground:fall\n" % HITTABLE
    for i, (a, b, v) in enumerate(DRIFT, 1):
        text += "\n[Travel %d]\nstart = %d\nend = %d\nvelocity = 0, %.4g\nspace = entry\nroot = replace\n" % (i, a, b, -v)
    F.put_state(folder, "reactions", NAME, text)
    F.put_clip(folder, NAME, 'clip = "%s"\nblend_frames = 6' % NAME)
    F.add_reaction(folder, NAME)
    return {NAME: "Strong Aerial Tailspin"}
