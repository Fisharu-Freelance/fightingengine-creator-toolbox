"""Thrown things and a second jump for any fighter. Called by build_character.py.

Column `shot` in moves.csv makes the row's hit a projectile: "forward up gravity life", metres and frames (60 a second).
    0.093 0.05 -0.0057 70     flies in an arc: 9.3 cm forward and 5 cm up per frame, pulled down 0.57 cm per frame per frame
    0.07                      flies straight for 60 frames
Several at different times: "speed... @ frame forward up | speed... @ frame forward up", places in metres from the ground under the thrower:
    0.257 0 0 60 @ 32 0.86 1.14 | 0.257 0 0 60 @ 37 0.86 0.57
A thing that lies there and goes off later: see `bomb`.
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
    """[{speed, rise, gravity, frames, at}, ...]; ValueError with a sentence for the user."""
    return [one(part) for part in text.split("|")]


def one(text):
    text, _, place = text.partition("@")
    try:
        v = [float(x) for x in text.split()]
    except ValueError:
        v = []
    if not 1 <= len(v) <= 4:
        raise ValueError("shot %r: write 1 to 4 numbers with spaces: forward up gravity life" % text)
    d = dict(zip(KEYS, v))
    d["frames"] = int(d.get("frames") or 60)
    if place.strip():
        try:
            d["at"] = [float(x) for x in place.split()]
        except ValueError:
            d["at"] = []
        if len(d["at"]) != 3:
            raise ValueError("shot: after @ write three numbers: frame, metres in front, metres above the ground")
    return d


def bomb(text, rest, wait, radius, damage, reaction="", touch=0, guard=0):
    """The state's first shot stops after `rest` frames, lies there for `wait` frames and goes off: `damage` within `radius` metres.
    `touch` = damage of being hit by it on the way (a second shot that nobody sees, because a hit removes the shot)."""
    still = '{"level":"unblockable","damage":0}'
    blast = '{"damage":%d%s%s}' % (damage, ',"reaction":"%s"' % reaction if reaction else "", ',"guard_damage":%d' % guard if guard else "")
    phases = '[{"contact_only":true,"after":%d,"elapsed_target":1,"attack":%s},{"moving":false,"contact_only":true,"after":%d,"elapsed_target":2,"attack":%s},{"moving":false,"radius":%g,"after":3,"expires":true,"attack":%s}]' % (rest, still, wait, still, radius, blast)
    head, first = text.split("[Projectile 1]\n", 1)
    shot, attack = first.split("\n\n[ProjectileAttack]\n", 1)
    flying = re.sub(r"(?m)^(?:visual_\w+|count_group) = .*\n?", "", shot).rstrip()
    shot = re.sub(r"(?m)^frames = .*", "frames = %d" % (rest + wait + 30), shot) + "\nphase_sequence.phases = " + phases
    second = "\n\n[Projectile 2]\n%s\n\n[ProjectileAttack]\n%s" % (re.sub(r"(?m)^frames = .*", "frames = %d" % rest, flying), re.sub(r"(?m)^damage = .*", "damage = %d" % touch, attack)) if touch else ""
    return head + "[Projectile 1]\n" + shot + "\n\n[ProjectileAttack]\n" + attack.rstrip() + second + "\n"


def quiet(text):
    """The state's text without its hit: a move that only moves."""
    return re.sub(r"(?m)^(?:active|hitboxes|counter_sound|juggle_landing_height) = .*\n", "", re.sub(HIT, "", text))


def put(text, state, start, bone, radius, shot, root="Root"):
    """The state's text with its hit moved into a projectile."""
    hit = "".join(re.findall(HIT, text))
    text = re.sub(HIT, "", text)
    text = re.sub(r"(?m)^(?:active|hitboxes|counter_sound|juggle_landing_height) = .*\n", "", text)
    text = text.rstrip()
    for n, s in enumerate(shot, 1):
        f, ahead, up = s.get("at") or (start, None, None)
        rows = ["frame = %d" % (f - 1), "bone = %s" % (bone if ahead is None else root), "radius = %g" % radius, "count_group = %s" % state]
        rows += ["offset = %g, %g" % (ahead, up)] if ahead is not None else []
        rows += ["%s = %g" % (k, s[k]) for k in KEYS if k in s]
        text += "\n\n[Projectile %d]\n%s\n\n[ProjectileAttack]\n%s" % (n, "\n".join(rows), hit)
    return text


def second(state):
    """Name of the copy of an air state that the second jump uses"""
    return state.replace("_jump_", "_air_jump_").replace("_air_jump_air", "_air_jump_up")


def air_jump(out):
    """A copy of each air state without the route: so it works once per jump."""
    labels, up = {}, {"direction_edge": True}
    for src, dirs in zip(AIR, ([8], [9], [7])):
        name = second(src)
        text = open(os.path.join(out, "states", src + ".festate"), encoding="utf-8").read()
        F.put_state(out, "states", name, text.replace("[State %s]" % src, "[State %s]" % name, 1))
        F.put_clip(out, name, F.clip_block(out, src))
        labels[name] = "Second jump"
    for src in AIR:
        F.edit_commands(out, src, first=[F.route(n, 6, 27, {"step": dict(directions=d, **up)}) for n, d in zip(labels, ([8], [9], [7]))])
    F.set_labels(out, labels)
