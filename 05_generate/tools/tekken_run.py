"""Attacks out of a long run, the jump attack off a wall and the jump tween of Tekken 8. The same for every character that has the generic versions.

Numbers: motbin (clip, frames) and https://wavu.wiki/t/Generic_movelist, section WR (inputs, damage, advantage); times in frames.
    run 32 frames (three steps), then 4: slide          1+2: dive
    still running at 32 frames when the opponent lies in the way: stomp
    still running at 49 frames when the opponent stands in the way: shoulder
    back to the wall, b,b,u/b: jump off the wall with a kick
The engine's run begins with a state of 32 frames (movement_set_run_start), so whoever is in movement_set_run has run long enough.

Jump tween (https://wavu.wiki/t/Jump): an up move pressed in the first 8 frames of a jump comes out as if it had begun together with the jump.
Not built: the running tackle (a throw with several exits; its clips aren't exported).
"""
import json
import os
import re

import gen_fe as G
import tekken_floor as F
import tekken_recovery as R
from tekken_heat import events

OFF_WALL = 13                                      # frames of the step up the wall before the kick's own clip
SHOULDER = 49                                      # frames of running before the shoulder comes by itself
DASH = 13                                          # frames of the dash before the run's first state. The engine enters that state on its frame 12, so an event on frame 0 never comes
REACH, STOMP = 1.6, 1.0                            # metres between the fighters at which the shoulder / the stomp begins
BODY = [("Spine1", "Spine1"), ("R_UpperArm", "R_LowerArm")]
# state: (label, clip, first clip or None, active frames, level, damage, limbs, reaction, on block, on hit, last frame, crouching / jumping, more)
ATTACKS = {
    "tk_run_slide": ("Running slide", "Co_runrk00", None, (14, 30), "low", 17, F.RF, "knockdown", -24, None, 70, [("jumping", 6, 40)], {}),
    "tk_run_dive": ("Running dive", "Co_runchop", None, (18, 36), "mid", 24, F.HANDS, "knockdown", 0, None, 77, [("jumping", 20, 33)],
                    {"wall_wear": 100, "ground": True}),
    "tk_run_stomp": ("Running stomp", "Co_fumuA00", None, (12, 12), "low", 8, F.LF + F.RF, "hit_low", 6, None, 55, [], {"ground": True}),
    "tk_run_shoulder": ("Running shoulder", "Co_runspA00", None, (8, 20), "mid", 30, BODY, "knockdown", 13, None, 50, [], {"wall_wear": 100}),
    "tk_wall_kick": ("Jump off the wall", "Co_wDASH_rk00", "wDASH_rkB", (36, 38), "mid", 21, F.RF, "hit_mid", 0, 8, 68, [("jumping", 14, 45)], {}),
}
CLIPS = sorted({x for v in ATTACKS.values() for x in v[1:3] if x})
NAMES = list(ATTACKS)


def clips(files):
    import derived_clips as D
    out = []
    for name, v in ATTACKS.items():
        clip = json.load(open(files[v[1]], encoding="utf-8"))
        if v[2]:
            clip = D.join(D.cut(json.load(open(files[v[2]], encoding="utf-8")), name, 0, OFF_WALL), clip, name)
        out.append(dict(clip, name=name))
    return out


def tween(folder):
    """One route per frame of the jump's first state, each starting the move that many frames in."""
    p = os.path.join(folder, "commands", "movement_set_jump.fecmd")
    attacks = {f[:-8] for f in os.listdir(os.path.join(folder, "attacks")) if f.endswith(".festate")}
    out = []
    for b in G.existing_command_blocks(open(p, encoding="utf-8").read()):
        dirs = re.findall(r"(?m)^directions = (.*)$", b)
        target = G.block_target(b)
        up = len(dirs) == 1 and set(json.loads(dirs[0])) <= {7, 8, 9}
        if not (up and target in attacks and "thrm" not in target and "[Step 2]" not in b):
            out.append(b)
            continue
        for k in range(1, G.JUMP_PREP + 1):
            c = re.sub(r"(?m)^(start|end|execute) = .*$", lambda m: "%s = %d" % (m[1], k), b)
            out.append(c if k == 1 else c.replace("\n\n[Input]", "\nentry_frame = %d\n\n[Input]" % k, 1))
    G.write(p, G.commands_text("movement_set_jump", [], out))


def add(folder, files):
    """Call after the wakeup options and before the damage and guard rules. Returns {state: label}."""
    labels, states = {}, []
    for name, (label, clip, start, act, level, dmg, limbs, reaction, block, adv, total, body, more) in ATTACKS.items():
        rest = total - act[0]
        rules = {"block_stun": max(5, rest + block)}
        if adv is not None:
            rules["hit_stun"] = "hit.in_air ? 0 : %d" % max(5, rest + adv)
        st = {"state": name, "label": label, "game_move": clip, "clip": name, "frames": total, "next": "idle", "level": level, "damage": dmg,
              "reaction": reaction, "counter_reaction": reaction, "guard_reaction": {"low": "guard_low"}.get(level, "guard_mid"), "air_reaction": "air_hit",
              "body": [{"is": k, "frames": [a, b]} for k, a, b in body],
              "hits": [{"active": list(act), "segments": [{"name": "seg%d" % (i + 1), "bone": a, "end_bone": b, "radius": 0.13}
                                                         for i, (a, b) in enumerate(limbs)]}],
              "extra_fields": {"combat_rules": json.dumps(rules, separators=(",", ":"))}, **more}
        F.put_state(folder, "attacks", name, G.state_text(st))
        F.put_clip(folder, name, 'clip = "%s"\nblend_frames = 4' % name)
        states.append(st)
        labels[name] = label
    F.add_colliders(folder, states)

    # when the run began, for the shoulder
    p = os.path.join(folder, "internal", "rules", "13-functions.ferules")
    d = json.load(open(p, encoding="utf-8"))
    d["data"]["functions"]["run_notes"] = {"vars": {"run_at": 0}}
    G.write(p, json.dumps(d, indent=2))
    p = os.path.join(folder, "states", "movement_set_run_start.festate")
    G.write(p, events(open(p, encoding="utf-8").read(), [("The run begins", {"frames": "0, 31", "clock": "state", "set.run_at": '"match.frame - %d"' % DASH})]))

    n = G.state_frames(folder, "movement_set_run")
    F.edit_commands(folder, "movement_set_run", first=[
        F.route("tk_run_dive", 1, n, F.both(F.LP | F.RP)), F.route("tk_run_slide", 1, n, F.one(F.RK)),
        F.route("tk_run_stomp", 1, n, {"directions": [6]}, {"opponent": {"stance": ["lying"]}, "maximum_distance": STOMP}),
        F.route("tk_run_shoulder", 1, n, {"directions": [6]},
                {"opponent": {"stance": ["standing", "crouching"]}, "maximum_distance": REACH, "test": "match.frame - run_at >= %d" % SHOULDER})])
    back = "movement_set_dash_back"
    F.edit_commands(folder, back, first=[F.route("tk_wall_kick", 1, G.state_frames(folder, back), {"directions": [7]}, {"test": "wall.contact && wall.behind"})])
    tween(folder)
    return labels
