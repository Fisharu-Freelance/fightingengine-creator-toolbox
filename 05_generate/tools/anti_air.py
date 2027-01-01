"""Anti-airs against 2D-style jumps, for any game (_shared/anti_air.md).

Two halves, both only settings of a fighter:
  jumps_2d   true: the jumps of this fighter are 2D-style. While he is in one (states that end in the jump's landing, with their attacks) his gauge `jumper`
             is up. It falls by itself, so a fighter who was hit out of the air no longer counts, and a 3D hopkick never does.
  anti_air   a move that answers them, or a list of moves:
    move           state name
    kind           "generic" (chosen by the pipeline) or "designated" (by the character's creator); only a note
    on             false switches it off
    cross_up       true: also protected against a jumper behind the fighter
    protect_from   first frame on which jump attacks pass through the fighter (null = no protection, for a jab)
    reach          metres added to the size of the fist, only against a jumper
    launch         [up, away, gravity]: the flight of the jumper that is hit
    reaction       how the jumper that is hit falls; left out = the reaction this move causes on an airborne opponent. It has to last until the floor.
    follow_ups     percent of the hits after it; leave it out if the fighter's own juggle scaling is what you want. Every move can have its own list
    gauges, vars   gauges and variables set by the hit, for example {"tornado": 600}: the combo's tornado is already used

The normal move is not changed. On the frame before it hits it goes on as `<move>_aa`, but only if the opponent is in a 2D jump.
By hand: copy the attack file, set `targets = ["airborne"]`, make its shape bigger, and add a command to the normal move that goes there on the frame
before the hit with the condition `"test": "opponent.gauge.jumper > 0"`.
"""
import glob
import json
import os
import re

import tekken_defence as D
import tekken_floor as F

G = D.G
LANDING = "movement_set_jump_land"
JUMPING = "opponent.gauge.jumper > 0"
FRONT = " && body.opponent_sector != 2"


def rules(folder, name, change):
    p = os.path.join(folder, "internal", "rules", name)
    d = json.load(open(p, encoding="utf-8"))
    change(d["data"])
    G.write(p, json.dumps(d, indent=1))


def jumper(folder):
    """Marks the 2D jumps. -> the marked states"""
    rules(folder, "14-gauges.ferules", lambda d: d.setdefault("gauges", {}).update(jumper={"max": 2, "start": 0, "per_frame": -1}))
    found = []
    for p in sorted(glob.glob(os.path.join(folder, "*", "*.festate"))):
        t = open(p, encoding="utf-8").read()
        if D.value(t, "airborne.landing") == LANDING and "ledge" not in p:
            G.write(p, D.events(t, [("In a 2D jump", {"frames": "0, %d" % (int(D.value(t, "frames")) - 1), "clock": "state", "repeat": "true", "gauge_set.jumper": 2})]))
            found.append(os.path.basename(p)[:-8])
    if not found:
        raise SystemExit("jumps_2d: no state lands in " + LANDING)
    return found


def bigger(folder, text, state, more):
    """The hit shapes of the move with `more` metres of radius: written in the file, or as names in the colliders' file."""
    text = re.sub(r"(?m)^radius = (.*)$", lambda m: "radius = %.4g" % (float(m[1]) + more), text)
    names = json.loads(D.value(text, "hitboxes") or "[]")
    if names:
        def change(d):
            def walk(x):
                if isinstance(x, dict):
                    for n in names:
                        if n in x and "radius" in x[n]:
                            x[n + "_aa"] = dict(x[n], radius=round(x[n]["radius"] + more, 4))
                    for v in list(x.values()):
                        walk(v)
                elif isinstance(x, list):
                    for v in list(x):
                        if isinstance(v, dict) and v.get("name") in names:
                            x.append(dict(v, name=v["name"] + "_aa", radius=round(v["radius"] + more, 4)))
                        else:
                            walk(v)
            walk(d)
        rules(folder, "05-colliders.ferules", change)
        text = re.sub(r"(?m)^hitboxes = .*", "hitboxes = " + json.dumps([n + "_aa" for n in names]), text)
    return text


def put(text, new):
    """Set fields of the state itself: in place, or in front of `active`. (tekken_defence.fields() would write them behind a [Hit] or [Segment] of the file.)"""
    for k, v in new.items():
        line = "%s = %s" % (k, v)
        text, n = re.subn(r"(?m)^%s = .*" % re.escape(k), lambda m: line, text, count=1)
        if not n:
            text = re.sub(r"(?m)^active = ", lambda m: line + "\nactive = ", text, count=1)
    return text


def answer(folder, conf, number=1):
    state = conf["move"]
    path = os.path.join(folder, "attacks", state + ".festate")
    if not os.path.exists(path):
        raise SystemExit("anti_air: no attack " + state)
    text = open(path, encoding="utf-8").read()
    first, last = [int(x) for x in D.value(text, "active").split(",")]
    test = JUMPING + ("" if conf.get("cross_up") else FRONT)
    shield = lambda a, b, when: ("Jump attacks pass through", dict({"frames": "%d, %d" % (a - 1, b - 1), "clock": "state", "repeat": "true"},
                                 **dict(when, controller={"type": "NotHitBy", "level": "high,mid", "duration": 1})))
    aa = bigger(folder, text, state, conf.get("reach", 0))
    up, away, gravity = conf["launch"]
    aa = put(aa, {"targets": '["airborne"]', "traits.anti_air": str(number), "reaction_routes": G.jdump(
        [{"slot": "anti_air", "posture": "air", "guarded": False, "reaction": conf.get("reaction") or D.value(text, "air_reaction"), "override_air": True, "vertical": up, "horizontal": away, "gravity": gravity}])})
    combat = json.loads(D.value(text, "combat_rules") or "{}")
    if combat.pop("hit_stun", None):                            # a stun for hits on the ground would end the fall in the air
        aa = put(aa, {"combat_rules": G.jdump(combat)})
    new = []
    if conf.get("gauges") or conf.get("vars"):
        new.append(("Anti-air: used up by the hit", dict({"frames": "%d, %d" % (first - 1, int(D.value(text, "frames")) - 1), "clock": "state", "phase": "after_contact",
                    "when": {"landed": True}}, **{"gauge_set." + k: v for k, v in conf.get("gauges", {}).items()}, **{"set." + k: json.dumps(v) for k, v in conf.get("vars", {}).items()})))
    if conf.get("protect_from"):
        new.append(shield(first, last, {}))
        G.write(path, D.events(text, [shield(conf["protect_from"], first, {"when": {"test": test}})]))
    commands = os.path.join(folder, "commands", state + ".fecmd")
    if not os.path.exists(commands):
        G.write(commands, G.commands_text(state, [], []))
    D.twin(folder, state, state + "_aa", {"test": test}, D.events(aa, new))
    return {state + "_aa": "Anti-air: against a 2D jump"}


def follow_ups(folder, moves):
    """The hits after an anti-air: `aa_hits` counts them, `aa_move` = which entry of the list started the combo. The first row that fits decides, so these come first."""
    tables = {i: m["follow_ups"] for i, m in enumerate(moves, 1) if m.get("follow_ups")}
    if not tables:
        return

    def change(d):
        f = d["functions"]
        f["anti_air"] = {"vars": {"aa_hits": 0, "aa_move": 0}, "on_hit": [
            {"when": {"test": "combo.hits > 0 && aa_hits > 0"}, "set": {"aa_hits": "aa_hits + 1"}},
            {"when": {"test": "combo.hits == 0"}, "set": {"aa_hits": "attack.traits.anti_air > 0 ? 1 : 0", "aa_move": "attack.traits.anti_air"}}]}
        dealt = f.setdefault("outgoing_air", {}).setdefault("damage_dealt", [])
        dealt[:0] = [{"when": {"test": "value > 0 && combo.hits > 0 && aa_move == %d && aa_hits %s %d" % (n, ">=" if i == len(table) else "==", i)}, "value": "max(1, int(value * %d / 100 + 0.5))" % pct}
                     for n, table in tables.items() for i, pct in enumerate(table, 1)]
    rules(folder, "13-functions.ferules", change)


def apply(folder, anti_air=None, jumps_2d=False):
    """Call last, after everything else has changed the moves. -> labels of the new states"""
    labels = {}
    moves = [m for m in (anti_air if isinstance(anti_air, list) else [anti_air] if anti_air else []) if m.get("on", True)]
    if jumps_2d:
        jumper(folder)
    for n, m in enumerate(moves, 1):
        labels.update(answer(folder, m, n))
    follow_ups(folder, moves)
    return labels
