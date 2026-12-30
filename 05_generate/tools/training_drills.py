"""Defence drills for both training dummies: it attacks by itself, so one person can practise defending in the editor.

While you play the other fighter: H = next drill, Y = the one before, T = off (keys of controls.json; engine buttons 14, 16, 15).
The name of the drill stands on the dummy's side of the screen. Every match starts with the drills off; then the dummy is unchanged.

How it works: the dummy reads the opponent's buttons, counts the frames it has been standing free (`dr_wait`), and routes without any
input in `idle` start the attack. To add a drill, add a row to DRILLS; everything else follows. Called by build_dummy.py.
"""
import json
import os
import re

import gen_fe as G
import tekken_floor as F

NEXT, OFF, PREV = 8192, 16384, 32768                       # engine buttons 14, 15, 16
PACE = 70                                                  # frames the dummy stands free between two attacks
CLOSE = 1.15                                               # it dashes up when it stands further away than this (metres)
FREE = ["idle", "movement_set_dash_forward"]               # states in which the pause runs on
NOW = "opponent.attack_frame > 0 && opponent.attack_frame <= opponent.move.first_active"      # the opponent is starting an attack
DUE = "dr_wait >= %d + dr_pick * 9" % PACE                 # not always the same rhythm
# name on the screen, what starts when: (state, test). `dr_pick` is a new random number 0-5 after each attack
DRILLS = [
    ("HIGH: JAB", [("nj_p", DUE)]),
    ("MID: ELBOW", [("elbow", DUE)]),
    ("LOW: KICK", [("low_kick16", DUE)]),
    ("HIGH, MID OR LOW", [("nj_p", DUE + " && dr_pick % 3 == 0"), ("elbow", DUE + " && dr_pick % 3 == 1"), ("low_kick16", DUE + " && dr_pick % 3 == 2")]),
    ("STRING: JAB, STRAIGHT", [("nj_p", DUE)]),
    ("THROWS: BREAK WITH 1 OR 2", [("p_thrmvlb2_00", DUE + " && dr_pick % 2 == 0"), ("p_thrmvrb2_00", DUE + " && dr_pick % 2 == 1")]),
    ("LAUNCHER: BLOCK OR TECH", [("p_pl_t_srpf", DUE)]),
    ("HOPKICK: BLOCK AND PUNISH", [("p_co_jprk00f", DUE)]),
    ("JABS WHENEVER IT CAN", [("nj_p", "dr_wait >= 0")]),
    ("ATTACKS INTO YOUR ATTACK", [("high_kick", NOW)]),
    ("SIDESTEPS YOUR ATTACK", [("sidestep_left", NOW + " && dr_pick % 2 == 0"), ("sidestep_right", NOW + " && dr_pick % 2 == 1")]),
    ("STAYS CROUCHED", [("movement_set_crouch_start", "dr_wait >= 0")]),
]
# Replace drills 6 and 7 and omit the hopkick (8) on the sample fighter.
FREE_DRILLS = DRILLS[:5] + [
    ("THROWS: BREAK WITH 1 OR 2", [("dummy_throw", DUE)]),
    ("LAUNCHER: BLOCK OR TECH", [("dummy_launcher", DUE)]),
] + DRILLS[8:]
STANDS = {"opponent": {"not": {"stance": ["lying", "airborne"]}}}
ALWAYS = {"directions": list(range(1, 10))}


def _load(folder, rule):
    p = os.path.join(folder, "internal", "rules", rule)
    return p, json.load(open(p, encoding="utf-8"))


def diagnose(folder, free=False):
    """Return requested, generated and skipped drills instead of silently hiding missing states."""
    rows = FREE_DRILLS if free else DRILLS
    known = {f.split(".")[0] for d in ("attacks", "states", "commands")
             for f in os.listdir(os.path.join(folder, d))}
    skipped = [{"name": name, "missing": sorted({state for state, _ in starts if state not in known})}
               for name, starts in rows if any(state not in known for state, _ in starts)]
    return {"requested": len(rows), "generated": len(rows) - len(skipped), "skipped": skipped}


def _stay_down(block, crouch):
    """The crouch's own ways to stand up without input wait while the crouching drill runs."""
    if G.block_target(block) != "idle" and "crouch_end" not in G.block_target(block):
        return block
    test = "dr_no != %d" % crouch
    m = re.search(r"(?m)^when = (\{.*\})", block)
    when = json.loads(m.group(1)) if m else {}
    when["test"] = " && ".join(x for x in (when.get("test"), test) if x)
    line = "when = " + G.jdump(when)
    return block[:m.start()] + line + block[m.end():] if m else re.sub(r"(?m)^(execute = .*)$", lambda x: x.group(1) + "\n" + line, block, count=1)


def apply(folder, free=False):
    rows = FREE_DRILLS if free else DRILLS
    report = diagnose(folder, free=free)
    if report["skipped"]:
        print("Skipped defence drills:", "; ".join("%s (missing %s)" % (d["name"], ", ".join(d["missing"]))
                                                     for d in report["skipped"]))
    known = {f.split(".")[0] for d in ("attacks", "states", "commands") for f in os.listdir(os.path.join(folder, d))}
    drills = [d for d in rows if all(state in known for state, _ in d[1])]
    number = lambda name: 1 + next(i for i, d in enumerate(drills) if d[0].startswith(name))
    n = len(drills) + 1
    p, d = _load(folder, "13-functions.ferules")
    pressed = "bit(opponent.buttons, %d)"
    d["data"]["functions"]["drills"] = {
        "vars": {"dr_no": 0, "dr_wait": 0, "dr_pick": 0, "dr_side": 0, "dr_seed": 7},
        "per_frame": [
            {"set": {"dr_seed": "(dr_seed * 109 + 853) % 4096"}},
            {"set": {"dr_side": "dr_side > 0 ? dr_side : (position.x <= opponent.position.x ? 1 : 2)"}},
            {"when": {"test": pressed % NEXT}, "set": {"dr_no": "(dr_no + 1) %% %d" % n, "dr_wait": "0"}},
            {"when": {"test": pressed % PREV}, "set": {"dr_no": "(dr_no + %d) %% %d" % (n - 1, n), "dr_wait": "0"}},
            {"when": {"test": pressed % OFF}, "set": {"dr_no": "0"}},
            {"when": {"from": FREE, **STANDS}, "set": {"dr_wait": "min(dr_wait + 1, 999)"}},
            {"when": {"not": {"from": FREE}, "test": "dr_wait > 0"}, "set": {"dr_pick": "int(dr_seed / 64) % 6"}},
            {"when": {"any": [{"not": {"from": FREE}}, {"not": STANDS}]}, "set": {"dr_wait": "0"}}]}
    G.write(p, json.dumps(d, indent=2))

    frames = G.state_frames(folder, "idle")
    routes = []
    for i, (_, starts) in enumerate(drills):
        own = "dr_no == %d && " % (i + 1)
        near = {} if "crouch" in starts[0][0] or NOW in starts[0][1] else {"maximum_distance": CLOSE}
        routes += [F.route(state, 1, frames, ALWAYS, dict(STANDS, test=own + test, **near)) for state, test in starts]
        if near:
            routes.append(F.route("movement_set_dash_forward", 1, frames, ALWAYS, dict(STANDS, test=own + "dr_wait >= 20", minimum_distance=CLOSE)))
    F.edit_commands(folder, "idle", first=routes)
    # after a throw it can stand with its back to the opponent: it turns round as soon as they are up
    F.edit_commands(folder, "movement_set_turn_idle", first=[F.route("movement_set_unturn", 1, G.state_frames(folder, "movement_set_turn_idle"), ALWAYS,
                                                                      dict(STANDS, test="dr_no > 0"))])
    F.edit_commands(folder, "nj_p", first=[F.route("nj_pp", 1, 16, ALWAYS, {"test": "dr_no == %d" % number("STRING")}, 11)])
    for state in ("movement_set_crouch_start", "movement_set_crouch"):
        old = G.existing_command_blocks(open(os.path.join(folder, "commands", state + ".fecmd"), encoding="utf-8").read())
        F.edit_commands(folder, state, first=[_stay_down(b, number("STAYS")) for b in old], drop=lambda b: True)

    # what stands on the screen, on the dummy's side
    ops = []
    for side in (1, 2):
        x = 94 if side == 1 else 1280 - 94 - 400

        def draw(name, test, side=side, **c):
            ops.append({"op": "event", "event": {"when": {"test": "dr_side == %d && %s" % (side, test)}, "controller": dict(c, id=name)}})
        draw("drill_back", "health > 0", type="DrawRect", pos=[x, 116], size=[400, 58], color=[0.05, 0.05, 0.08], strength=0.75)
        draw("drill_keys", "health > 0", type="DrawText", pos=[x + 8, 148], size=[384, 20], text="H: next   Y: back   T: off", color=[0.7, 0.7, 0.75])
        for i, text in enumerate(["DEFENCE DRILLS OFF"] + ["%d  %s" % (i + 1, r[0]) for i, r in enumerate(drills)]):
            draw("drill_name", "dr_no == %d" % i, type="DrawText", pos=[x + 8, 121], size=[384, 24], text=text, color=[1.0, 0.75, 0.2] if i else [0.55, 0.55, 0.6])
    p, d = _load(folder, "03-actor_callbacks.ferules")
    next(r for r in d["data"]["actor_callbacks"] if r["slot"] == 9)["sequence"][1:1] = ops
    G.write(p, json.dumps(d, indent=2))
