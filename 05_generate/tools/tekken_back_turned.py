"""Back turned as in Tekken 8: the generic attacks out of it, turning around, and no guard until the turn is done.

The engine already has the stance (`back_turned` in `when`, state movement_set_turn_idle), but Paul's routes all asked for back_turned = false, so
no button did anything, and turning took 21 frames. Numbers: motbin (clip, frames, damage) and https://wavu.wiki/t/Back_turned (inputs, advantage,
turning times). The clips begin with the body turned away, so `turn.entry = face` puts the root towards the opponent, as the game does.

    f: no guard for 5 frames, guard from frame 6, next action from frame 8       b: guard from frame 7, action from 8
    d/b, d/f: crouching guard for 5 frames, then open until frame 20             d: crouch with the back turned (highs miss, no crouching moves)
Not built: f or b out of the first 7 frames of the crouching turn; u/f+2 (18 damage, frame 44) is the falling punch of a normal jump.
"""
import json
import os
import re

import gen_fe as G
import tekken_floor as F
import tekken_recovery as R

JUMP_START = 8                                     # u/f+3, u/f+4: the kick's own clip begins after 8 frames of the jump clip
LH, RH = [("L_Hand", "L_Hand"), ("L_LowerArm", "L_Hand")], [("R_Hand", "R_Hand"), ("R_LowerArm", "R_Hand")]
DOWN, UP = [1, 2, 3], [7, 8, 9]
# state: (label, clip, first clip or None, hit frame, level, damage, limbs, reaction, advantage on block, on hit, button, directions, crouching / jumping)
ATTACKS = {
    "tk_bt_d1": ("Back turned d+1", "Co_R_clp00R_", None, 10, "low", 5, LH, "hit_low", -5, 6, F.LP, DOWN, [("crouching", 1, 39)]),
    "tk_bt_d2": ("Back turned d+2", "Co_R_crp00L_", None, 10, "low", 5, RH, "hit_low", -5, 6, F.RP, DOWN, [("crouching", 1, 40)]),
    "tk_bt_d3": ("Back turned d+3", "Co_R_clk00L_", None, 12, "low", 6, F.LF + F.RF, "hit_low", -15, -4, F.LK, DOWN, [("crouching", 1, 46)]),
    "tk_bt_d4": ("Back turned d+4", "Co_R_crk00R_", None, 12, "low", 6, F.LF + F.RF, "hit_low", -15, -4, F.RK, DOWN, [("crouching", 1, 46)]),
    "tk_bt_u1": ("Back turned u/f+1", "Co_jpRlp00", None, 18, "mid", 12, LH, "hit_mid", -8, 3, F.LP, UP, [("jumping", 9, 34)]),
    "tk_bt_u3": ("Back turned u/f+3", "Co_jpRlk01", "Co_jpRlk00_", 17, "mid", 18, F.LF, "knockdown", -12, None, F.LK, UP, [("jumping", 9, 35)]),
    "tk_bt_u4": ("Back turned u/f+4", "Co_jpRrk01", "Co_jpRrk00_", 17, "mid", 18, F.RF, "knockdown", -12, None, F.RK, UP, [("jumping", 9, 35)]),
    "tk_bt_1": ("Back turned 1", "Co_R_lp00R_", None, 8, "high", 15, LH, "hit_high", -3, 8, F.LP, None, []),
    "tk_bt_2": ("Back turned 2", "Co_R_rp00L_", None, 8, "high", 15, RH, "hit_high", -3, 8, F.RP, None, []),
    "tk_bt_3": ("Back turned 3", "Co_R_lk00L_", None, 10, "high", 18, F.LF, "hit_high", -8, 8, F.LK, None, []),
    "tk_bt_4": ("Back turned 4", "Co_R_rk00R_", None, 10, "high", 18, F.RF, "hit_high", -8, 8, F.RK, None, []),
}
# the generic throws turning around: state, normal throw it copies, the game's clip for it (same frames), buttons
THROWS = [("tk_bt_throw1", "p_thrmvlb2_00", "ThrmvBB2_L0", F.LP | F.LK), ("tk_bt_throw2", "p_thrmvrb2_00", "ThrmvBB2_R0", F.RP | F.RK)]
TURNED = ["idle", "movement_set_turn_idle", "movement_set_turn_crouch", "movement_set_turn_crouch_end"]
OLD = ("movement_set_unturn", "movement_set_unturn_crouch", "movement_set_turn_crouch_left_start", "movement_set_turn_crouch_right_start",
       "movement_set_turn_crouch_left", "movement_set_turn_crouch_right")
BT = {"back_turned": True}
CLIPS = sorted({x for v in ATTACKS.values() for x in v[1:3] if x} | {t[2] for t in THROWS})
NAMES = list(ATTACKS) + [t[0] for t in THROWS]


def clips(files):
    """The game's clips; a kick that starts in another clip is joined to one."""
    import derived_clips as D
    out = []
    for name, v in ATTACKS.items():
        clip = json.load(open(files[v[1]], encoding="utf-8"))
        if v[2]:
            clip = D.join(D.cut(json.load(open(files[v[2]], encoding="utf-8")), name, 0, JUMP_START), clip, name)
        out.append(dict(clip, name=name))
    return out + [dict(json.load(open(files[c], encoding="utf-8")), name=n) for n, _, c, _ in THROWS]


def turn(folder, name, src, frames, nxt, fields, first, last, flip):
    """A state that plays samples first..last of the engine's own turning clip in `frames` frames; flip = the root turns at its end."""
    t = open(os.path.join(folder, "states", src + ".festate"), encoding="utf-8").read().replace("[State %s]" % src, "[State %s]" % name)
    t = re.sub(r"(?m)^(frames|next|holds_guard|free) = .*\n" + ("" if flip else r"|^end_turn = .*\n"), "", t)
    head = "[State %s]\n" % name
    t = t.replace(head, head + "".join("%s = %s\n" % kv for kv in dict({"frames": frames, "next": nxt, "free": "false"}, **fields).items()))
    F.put_state(folder, "states", name, t)
    times = [round((first + (last - first) * i / max(1, frames - 1)) / 60, 6) for i in range(frames)]
    F.put_clip(folder, name, F.clip_block(folder, src) + "\npose_times = " + ", ".join(map(str, times)))


def add(folder, files):
    """Call after the wakeup options and before the damage and guard rules. Returns {state: label}."""
    labels, states = {}, []
    routes = [(t, {"pressed_any": b, "held": b}, None) for t, _, _, b in THROWS]
    for name, src, _, b in THROWS:
        text = open(os.path.join(folder, "attacks", src + ".festate"), encoding="utf-8").read()
        F.put_state(folder, "attacks", name, text.replace("[State %s]" % src, "[State %s]" % name))
        F.put_clip(folder, name, 'clip = "%s"\nblend_frames = 3' % name)
        labels[name] = "Back turned " + ("1+3" if b == F.LP | F.LK else "2+4")
    for name, (label, clip, start, hit, level, dmg, limbs, reaction, block, adv, button, dirs, body) in ATTACKS.items():
        total = json.load(open(files[clip], encoding="utf-8"))["frames"] + 1 + (JUMP_START if start else 0)
        rest = total - hit - R.USUAL
        rules = {"block_stun": max(5, rest + block)}
        if adv is not None:
            rules["hit_stun"] = "hit.in_air ? 0 : %d" % max(5, rest + adv)
        guard = {"low": "guard_low", "high": "guard_high"}.get(level, "guard_mid")
        st = {"state": name, "label": label, "game_move": clip, "clip": name, "frames": hit + rest, "next": "idle", "level": level, "damage": dmg,
              "reaction": reaction, "counter_reaction": reaction, "guard_reaction": guard, "air_reaction": "air_hit",
              "body": [{"is": k, "frames": [a, min(b, hit + rest)]} for k, a, b in body],
              "hits": [{"active": [hit, hit], "segments": [{"name": "seg%d" % (i + 1), "bone": a, "end_bone": b, "radius": 0.13}
                                                          for i, (a, b) in enumerate(limbs)]}],
              "extra_fields": {"combat_rules": json.dumps(rules, separators=(",", ":"))}}
        F.put_state(folder, "attacks", name, G.state_text(st))
        F.put_clip(folder, name, 'clip = "%s"\nblend_frames = 3' % name)
        states.append(st)
        labels[name] = label
        routes.append((name, F.one(button, dirs), None))
    F.add_colliders(folder, states)

    unturn, crouch = "movement_set_unturn", "movement_set_unturn_crouch"
    turn(folder, "tk_turn_f", unturn, 5, "tk_turned", {}, 0, 20, True)
    turn(folder, "tk_turn_b", unturn, 6, "tk_turned", {}, 0, 20, True)
    turn(folder, "tk_turn_down", crouch, 5, "tk_turn_down2", {"holds_guard": "crouch"}, 0, 7, False)
    turn(folder, "tk_turn_down2", crouch, 15, "movement_set_crouch", {}, 8, 23, True)
    F.put_state(folder, "states", "tk_turned", G.HEADER_STATE + "[State tk_turned]\n; Turned around: guards, acts from frame 8 on\nframes = 2\nnext = idle\n"
                "free = false\nholds_guard = stand\npush = true\nfloor_support = true\nmovement_fallback = stay\n")
    F.put_clip(folder, "tk_turned", F.clip_block(folder, "idle"))
    labels.update(tk_turn_f="Turn around (f)", tk_turn_b="Turn around (b)", tk_turn_down="Turn around crouching", tk_turn_down2="Turn around crouching (open)",
                  tk_turned="Turned around")

    for s in TURNED:
        n = G.state_frames(folder, s)
        r = [F.route(t, 1, n, i, BT) for t, i, _ in routes]
        r += [F.route("tk_turn_down", 1, n, {"directions": [1, 3]}, BT), F.route("tk_turn_f", 1, n, {"directions": [6]}, BT),
              F.route("tk_turn_b", 1, n, {"directions": [4]}, BT)]
        if s in ("idle", "movement_set_turn_idle"):
            r.append(F.route("movement_set_turn_crouch", 1, n, {"directions": [2]}, BT))
        F.edit_commands(folder, s, first=r, drop=lambda b: '"back_turned":true' in b and G.block_target(b) in OLD)
    return labels
