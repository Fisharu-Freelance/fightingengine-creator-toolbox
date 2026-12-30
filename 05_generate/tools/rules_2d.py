"""Ground, line, air: which rules a move follows when a 2D fighter plays among 3D fighters (_shared/2d_style_moves.md).

In the move table (characters/<name>/moves.csv), three more columns, all optional:
    rules    ground | line | air
    level    also: any = blocked standing and crouching, overhead = beats crouching guard (a mid here)
    freeze   frames for which time stops for both fighters and fireballs, for supers; "30@5" = 30 frames, beginning on frame 5 (else 2)
For fighters with their own system file, in the recipe under `sheet`:
    "rules_2d": {"k_272": {"rules": "line", "level": "any", "freeze": "30@2"}, "k_240": {"rules": "ground"}}

ground   a 3D move: turns a little with the opponent, a sidestep in time beats it, at most 3 active frames (`active_max` changes that)
line     a 2D special on the ground: aims on its first frame, then goes straight; keeps its long active time
air      jump attacks: no turning at all
"""
import os
import re

import gen_fe as G
import tekken_defence as D

RULES = ("ground", "line", "air")
ACTIVE_MAX = 3


def freeze(text):
    """'30' or '30@5' -> (frames, first frame)"""
    m = re.fullmatch(r"(\d+)(?:@(\d+))?", str(text).strip())
    if not m or not 1 <= int(m.group(1)) <= 120 or m.group(2) and int(m.group(2)) < 1:
        raise ValueError("freeze %r: write 30, or 30@5 for 30 frames from frame 5 (at most 120)" % (text,))
    return int(m.group(1)), int(m.group(2) or 2)


def change(state, text, conf):
    """The text of an attack with its rules put in"""
    rules = conf.get("rules")
    if rules and rules not in RULES:
        raise SystemExit("rules_2d: %s: %r is not one of %s" % (state, rules, ", ".join(RULES)))
    if rules in ("line", "air"):
        text = re.sub(r"(?m)^turn\.phases = .*\n", "", text)
        text = re.sub(r"(?m)^turn\.entry = .*\n", "", text)
        if rules == "line":
            text = D.fields(text, {"turn.entry": "face"}) if not re.search(r"(?m)^active = ", text) else re.sub(r"(?m)^active = ", "turn.entry = face\nactive = ", text, count=1)
    if rules == "ground":
        phase = "turn.phases = " + G.jdump([G.TRACKING["normal"]])
        text = re.sub(r"(?m)^turn\.phases = .*\n", "", text)
        text = re.sub(r"(?m)^active = ", lambda m: phase + "\nactive = ", text, count=1)
        most = int(conf.get("active_max", ACTIVE_MAX))
        text = re.sub(r"(?m)^active = (\d+), (\d+)", lambda m: "active = %s, %d" % (m.group(1), min(int(m.group(2)), int(m.group(1)) + most - 1)), text)
    if conf.get("freeze"):
        frames, at = freeze(conf["freeze"])
        hit = re.search(r"(?m)^active = (\d+)", text)
        if hit and at >= int(hit.group(1)):
            raise SystemExit("rules_2d: %s: the freeze starts on frame %d, but the move already hits on frame %s" % (state, at, hit.group(1)))
        text = D.events(text, [("Super freeze", {"frame": at, "freeze": frames, "persistent_opponent_pause": frames, "pause_projectiles": "true"})])
    return text


def apply(folder, conf):
    """conf: {state: {"rules", "level", "freeze", "active_max"}}. Call it after the moves are written and before anti_air. -> labels of new states"""
    conf, both = conf or {}, []
    for state, c in conf.items():
        path = os.path.join(folder, "attacks", state + ".festate")
        if not os.path.exists(path):
            raise SystemExit("rules_2d: no attack " + state)
        text = change(state, open(path, encoding="utf-8").read(), c)
        if c.get("level") == "overhead":
            text = re.sub(r"(?m)^level = .*", "level = mid", text)
        elif c.get("level") == "any":
            both.append(state)
        G.write(path, text)
    return D.both_heights(folder, both)
