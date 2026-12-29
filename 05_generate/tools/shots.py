"""Thrown things and a second jump for any fighter. Called by build_character.py.

Column `shot` in moves.csv makes the row's hit a projectile: "forward up gravity life", metres and frames (60 a second).
    0.093 0.05 -0.0057 70     flies in an arc: 9.3 cm forward and 5 cm up per frame, pulled down 0.57 cm per frame per frame
    0.07                      flies straight for 60 frames
It leaves `bone` on frame `start`; `radius` is its size, `damage`, `level` and `reaction` its hit. `end` is not used.
From a game in pixels: speed x size of a pixel; from 30 frames a second: speed / 2 and gravity / 4.

"air_jump": true in the recipe's sheet: "up" again in the air jumps once more, once per jump.
By hand in the editor: the move's Projectiles; for the jump a copy of the air state, with a route to it from the first one.
"""
import os
import re

import tekken_floor as F

HIT = r"(?m)^(?:damage|level|targets|hitstop|(?:guard_|counter_|air_)?reaction|hit_sound|guard_sound|hit_pushback\.\w+|guard_pushback\.\w+) = .*\n"
KEYS = ("speed", "rise", "gravity", "frames")
AIR = ("movement_set_jump_air", "movement_set_jump_forward_air", "movement_set_jump_back_air")


def parse(text):
    """{speed, rise, gravity, frames}; ValueError with a sentence for the user."""
    try:
        v = [float(x) for x in text.split()]
    except ValueError:
        v = []
    if not 1 <= len(v) <= 4:
        raise ValueError("shot %r: write 1 to 4 numbers with spaces: forward up gravity life" % text)
    d = dict(zip(KEYS, v))
    d["frames"] = int(d.get("frames") or 60)
    return d


def put(text, state, start, bone, radius, shot):
    """The state's text with its hit moved into a projectile."""
    hit = "".join(re.findall(HIT, text))
    text = re.sub(HIT, "", text)
    text = re.sub(r"(?m)^(?:active|hitboxes|counter_sound|juggle_landing_height) = .*\n", "", text)
    rows = ["frame = %d" % (start - 1), "bone = %s" % bone, "radius = %g" % radius, "count_group = %s" % state]
    rows += ["%s = %g" % (k, shot[k]) for k in KEYS if k in shot]
    return text.rstrip() + "\n\n[Projectile 1]\n%s\n\n[ProjectileAttack]\n%s" % ("\n".join(rows), hit)


def air_jump(out):
    """A copy of each air state without the route: so it works once per jump."""
    labels, up = {}, {"direction_edge": True}
    for src, dirs in zip(AIR, ([8], [9], [7])):
        name = src.replace("_jump_", "_air_jump_").replace("_air_jump_air", "_air_jump_up")
        text = open(os.path.join(out, "states", src + ".festate"), encoding="utf-8").read()
        F.put_state(out, "states", name, text.replace("[State %s]" % src, "[State %s]" % name, 1))
        F.put_clip(out, name, F.clip_block(out, src))
        labels[name] = "Second jump"
    for src in AIR:
        F.edit_commands(out, src, first=[F.route(n, 6, 27, {"step": dict(directions=d, **up)}) for n, d in zip(labels, ([8], [9], [7]))])
    F.set_labels(out, labels)
