"""The takedown of Tekken 8 (Paul: full crouch 1+2) with everything that follows it, for a character whose sheet has the grab.

Numbers: motbin. The takedown does no damage. From its frame 25 on the attacker goes on with
    1 or 2      punches: 5, 5, 5 and 15 damage, each 1 or 2 again
    1+2         arm lock: 25 damage (only some characters; `arm_lock` in the mechanics file)
The defender gets out with 1+2 (takedown, arm lock), 2 against a left punch and 1 against a right one, but only on the first and the last punch.
The buttons are the ones of throw_breaks() in tekken_defence.py, so every fighter uses its own.
Left out: turning the takedown around in its last two frames, and the arm lock out of the third punch (needs a button sequence).
Tekken 8 has no takedown out of a run: no run state leads to it (checked in the moveset), older games had one.
"""
import json
import os

import gen_fe as G
import tekken_floor as F

GRAB = "p_tac02xk"
TACKLE = "tk_tackle"
FROM, UNTIL = 25, 55                               # the follow-ups: earliest frame, last frame for the input
L, R = "1", "2"
OUT_OF = {L: "2", R: "1"}                          # the defender's button against each hand
# state: (label, attacker's clip, defender's clip, damage, frame of it, {input: next state}, first frame of the next, last frame for the input)
STAGES = {TACKLE: ("Takedown", "Co_tacF_n", "Co_tacF_y", 0, 21, {L: "tk_punch_l", R: "tk_punch_r", "1+2": "tk_arm_lock"}, FROM, UNTIL),
          "tk_arm_lock": ("Arm lock after the takedown (1+2)", "Ul_tacUdeh_n", "Ul_tacUdeh_y", 25, 79, {}, 0, 0)}
for _h, _k in ((L, "L"), (R, "R")):
    STAGES["tk_punch_" + _k.lower()] = ("Punch on the floor (%s)" % _h, "Co_tp_%sxxxxn" % _k, "Co_tp_%sEscy" % _k, 5, 47 if _k == "L" else 45,
                                        {L: "tk_punch2_%sl" % _k.lower(), R: "tk_punch2_%sr" % _k.lower()}, 47, 53)
    for _i, _j in ((L, "L"), (R, "R")):
        _to = {x: "tk_punch%%d_%s%s" % (_j.lower(), y) for x, y in ((L, "l"), (R, "r"))}
        _name = "%s%s" % (_k.lower(), _j.lower())
        STAGES["tk_punch2_" + _name] = ("Second punch", "Co_tp_%s%sxxxn" % (_k, _j), "Co_tp_%s%sy" % (_k, _j), 5, 18, {x: n % 3 for x, n in _to.items()}, 19, 25)
        STAGES["tk_punch3_" + _name] = ("Third punch", "Co_tp_x%s%sxn" % (_k, _j), "Co_tp_x%s%sy" % (_k, _j), 5, 16, {x: n % 4 for x, n in _to.items()}, 16, 22)
        STAGES["tk_punch4_" + _name] = ("Last punch", "Co_tp_Fin%s%sn" % (_k, _j), "Co_tp_Fin%s%sy" % (_k, _j), 15, 19 if _k == "L" else 18, {}, 0, 0)
# escape: (label, attacker's clip, defender's clip)
ESCAPES = {"tk_tackle_out": ("Takedown escaped", "Ul_tacFEsc_y", "Ul_tacFEsc_n"),
           "tk_arm_lock_out": ("Arm lock escaped", "Ul_tacUdehEsc_y", "Ul_tacUdehEsc_n"),
           "tk_punch_out_l": ("Left punch caught", "Co_tp_L_EscThr_y", "Co_tp_L_EscThr_n"),
           "tk_punch_out_r": ("Right punch caught", "Co_tp_R_EscThr_y", "Co_tp_R_EscThr_n"),
           "tk_punch4_out_l": ("Last punch caught (left)", "Co_tp_FinL_Esc_y", "Co_tp_FinL_Esc_n"),
           "tk_punch4_out_r": ("Last punch caught (right)", "Co_tp_FinR_Esc_y", "Co_tp_FinR_Esc_n")}
CLIPS = sorted({c for v in list(STAGES.values()) + list(ESCAPES.values()) for c in v[1:3]})


# The game stores both fighters of a pair in one shared space. Here every clip starts at its own fighter, who looks at the other one: moved back to
# the origin, and turned around if the clip looks the other way in that space (the takedown's escape is stored from the defender's side)
TURNED = {v[2] for v in STAGES.values()} | {"Ul_tacFEsc_y"} | {v[2] for n, v in ESCAPES.items() if n != "tk_tackle_out"}


def own(clip):
    return "tk_" + clip


def clips(files):
    out = []
    for c in CLIPS:
        d = json.load(open(files[c], encoding="utf-8"))
        top, rot = d["tracks"]["Top"], d["tracks"]["Rot"]
        x0, _, z0 = top["p"][0]
        way = -1 if c in TURNED else 1
        top["p"] = [[way * (x - x0), y, way * (z - z0)] for x, y, z in top["p"]]
        if way < 0:
            rot["q"] = [[z, w, -x, -y] for x, y, z, w in rot["q"]]                 # half a turn about the vertical axis
        out.append(dict(d, name=own(c)))                 # own name: the import may hold the unturned clip already
    return out


def victim(state):
    return state + "_y"


def breaks():
    """{state: entry for throw_breaks() in tekken_defence.py}: the button, its frames, and the pair of clips that follows."""
    out = {TACKLE: {"break": "1+2", "frames": 9, "to": "tk_tackle_out"},
           "tk_arm_lock": {"break": "1+2", "start": 18, "frames": 50, "to": "tk_arm_lock_out"}}
    for h, k in ((L, "l"), (R, "r")):
        out["tk_punch_" + k] = {"break": OUT_OF[h], "frames": 23, "to": "tk_punch_out_" + k}
        for first in "lr":
            out["tk_punch4_%s%s" % (first, k)] = {"break": OUT_OF[h], "frames": 10, "to": "tk_punch4_out_" + k}
    return out


def add(folder, files, arm_lock=True):
    """Call after the throws are written and before tekken_defence.apply(). Returns {state: label}."""
    labels, frames = {}, {c: json.load(open(files[c], encoding="utf-8"))["frames"] for c in CLIPS}
    pairs = [(n, v[0], v[1], v[2], "down", v[3:]) for n, v in STAGES.items()] + [(n, *v, "idle", None) for n, v in ESCAPES.items()]
    for name, label, clip, held, after, more in pairs:
        if name.startswith("tk_arm_lock") and not arm_lock:
            continue
        text = G.HEADER_STATE + "[State %s]\n; %s (Tekken 8: %s)\nframes = %d\nnext = idle\nfree = false\npush = false\nfloor_support = true\nmovement_fallback = stay\n" % (
            name, label, clip, frames[clip])
        if name != TACKLE:                         # the throw itself lends the first one; from then on the attacker's state moves the defender along
            text += "\n[Event 1]\n; The other one follows\nframe = 0\nclock = state\ncontroller = %s\n" % G.jdump({"type": "TargetState", "value": victim(name)})
        if more and more[0]:
            text += "\n[Event 2]\n; Damage\nframe = %d\nclock = state\nopponent_health_add = %.4g\nsound = reel:strike_2\n" % (min(more[1], more[3] or 999) - 2, -G.scaled(more[0]) / 100)         # a fraction of full health, fixed as for every throw; before the next punch can take over
        F.put_state(folder, "states", name, text)
        F.put_clip(folder, name, 'clip = "%s"\nblend_frames = 3' % own(clip))
        lent = G.reaction_text({"state": victim(name), "reaction_key": victim(name), "label": label + ", the other one", "game_move": held, "frames": frames[held], "next": after})
        if name != TACKLE:
            lent = lent.replace("next = " + after, "next = self:" + after) + "custom_state = {}\n"
        F.put_state(folder, "reactions", victim(name), lent)
        F.put_clip(folder, victim(name), 'clip = "%s"\nblend_frames = 3' % own(held))
        if name == TACKLE:
            F.add_reaction(folder, victim(name))
        labels.update({name: label, victim(name): label + ", the other one"})
        if more and more[2]:
            routes = []
            for how in ("1+2", "1", "2"):
                to = more[2].get(how)
                if to and to in STAGES and (arm_lock or to != "tk_arm_lock"):
                    inp = F.both(F.LP | F.RP) if how == "1+2" else F.one(F.LP if how == "1" else F.RP)
                    routes.append(F.route(to, 1, more[4], inp, execute=more[3]))
            F.edit_commands(folder, name, first=routes)
    return labels


def grab(distance=0.67):
    """The throw entry of the grab itself (gen_fe.merge_throws): distance = between the two clips on their first frame."""
    return {"_tackle": {"attacker_state": TACKLE, "victim_key": victim(TACKLE), "distance": distance, "damage_frame": STAGES[TACKLE][4]}}
