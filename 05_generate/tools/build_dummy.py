"""Build "TekkenDummy": a copy of FightMan with Tekken's floor options, buttons and basic moves, as a training opponent.

    python build_dummy.py            -> Projects/TekkenDummy (deleted and rebuilt each time; FightMan is not touched)

Tekken clips come from the user's own export (02_normalize/anim_floor, anim_moves, anim_throws; never in the repo) and
play through a motion library with Paul's skeleton, retargeted by the engine. Make the floor clips once with
02_normalize/tools/export_named.py (names: the clip column of FLOOR / ROLLS below).
Buttons: LP 64, RP 32, LK 16, RK 128, as on Paul. FightMan's own buttons keep working.
"""
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import add_clips as A          # noqa: E402
import gen_fe as G             # noqa: E402
import rebuild_paul as R       # noqa: E402
import tekken_floor as F       # noqa: E402

NAME = "TekkenDummy"
OUT = os.path.join(R.FE, "Projects", NAME)
MARK = "built-by-build_dummy.txt"
NORM = os.path.join(R.PIPE, "02_normalize")
LIB = "tekken"
LP, RP, LK, RK = 64, 32, 16, 128
RF, LF = [("R_Foot", "R_Foot"), ("R_LowerLeg", "R_Foot")], [("L_Foot", "L_Foot"), ("L_LowerLeg", "L_Foot")]
HANDS = [("R_Hand", "R_Hand"), ("L_Hand", "L_Hand")]

# state: (label, clip, active, level, Tekken damage, limbs, reaction). Frames, levels, damage: motbin
FLOOR = {
    "tk_wake_low": ("Low wakeup kick (3)", "Co_Aokilk00", (22, 22), "low", 8, LF, "hit_low"),
    "tk_wake_mid": ("Mid wakeup kick (4)", "Co_Aokirk00", (22, 22), "mid", 8, LF, "hit_mid"),
    "tk_toe_kick": ("Toe kick (d+4)", "Co_Dwn_rk00", (13, 13), "low", 5, RF, "hit_low"),
    "tk_rise_low": ("Rising low kick (u, then 3)", "Co_ADwSlk00", (31, 31), "low", 8, LF, "hit_low"),
    "tk_rise_mid": ("Rising mid kick (u, then 4)", "Co_ADwSrk00", (31, 31), "mid", 8, LF, "hit_mid"),
    "tk_froll_low": ("Low kick after forward roll", "Co_FRollk00", (19, 19), "low", 8, LF, "hit_low"),
    "tk_froll_mid": ("Mid kick after forward roll", "Co_FRolrk00", (17, 17), "mid", 8, LF, "hit_mid"),
    "tk_broll_low": ("Low kick after back roll", "Co_BRollk00", (14, 14), "low", 8, LF, "hit_low"),
    "tk_broll_mid": ("Mid kick after back roll", "Co_BRolrk00", (14, 14), "mid", 8, LF, "hit_mid"),
    "tk_cross_chop": ("Cross chop after forward roll", "Co_Fcross", (19, 24), "mid", 15, HANDS, "knockdown"),
    "tk_spring_kick": ("Spring kick (3+4)", "Co_Rol_lrk", (19, 30), "mid", 15, LF + RF, "knockdown"),
    "tk_prone_low": ("Low wakeup kick, face down (3)", "Co_Uokilk01", (19, 19), "low", 8, LF, "hit_low"),
    "tk_prone_mid": ("Mid wakeup kick, face down (4)", "Co_Uokirk01", (19, 19), "mid", 8, LF, "hit_mid"),
}
# state: (label, clip, frames played or None, next)
ROLLS = {
    "tk_froll_to_low": ("Forward roll into low kick (f+3)", "Co_AOzenKiC", None, "tk_froll_low"),
    "tk_froll_to_mid": ("Forward roll into mid kick (f+4)", "Co_AOzenKiD", None, "tk_froll_mid"),
    "tk_broll_to_low": ("Back roll into low kick (b+3)", "Co_AOkouKiC", None, "tk_broll_low"),
    "tk_broll_to_mid": ("Back roll into mid kick (b+4)", "Co_AOkouKiD", None, "tk_broll_mid"),
    "tk_froll_to_chop": ("Forward roll into cross chop (f+1+2)", "Co_AOzen", None, "tk_cross_chop"),
    "tk_kickup": ("Spring kick start (3+4)", "Co_AOkou", 14, "tk_spring_kick"),
    "tk_prone_to_low": ("Turn over into low kick", "Co_Uokilk00", None, "tk_prone_low"),
    "tk_prone_to_mid": ("Turn over into mid kick", "Co_Uokirk00", None, "tk_prone_mid"),
}
FROM_PAUL = {"p_pl_t_srpf": "Launcher (df+2)", "p_co_jprk00f": "Hopkick (uf+4)",
             "p_thrmvlb2_00": "Throw (1+3)", "p_thrmvrb2_00": "Throw (2+4)"}
THROWS = {"p_thrmvlb2_00": ("V_pljn", 35), "p_thrmvrb2_00": ("asagao", 35)}

# Only lying states listed in 24-receiver: a fallen body plays the others (down_after_air) from the attacker's sheet, where
# only branches without input survive. It reaches "down" 40 frames later anyway.
UP_STATES = {"down": (9, 40), "down_head": (9, 40), "down_hold": (1, 300), "down_head_hold": (1, 300)}
PRONE_STATES = {"down_prone": (9, 40), "down_prone_feet": (9, 40), "down_prone_hold": (1, 300), "down_prone_feet_hold": (1, 300)}

WALL_DOWN = 60


def both(mask, dirs=None):
    s = {"pressed_any": mask, "held": mask, "exact_buttons": False}
    return {"step": dict({"directions": dirs or []}, **s)}


def one(mask, dirs=None):
    return dict({"directions": dirs} if dirs else {}, buttons=mask)


def library(states):
    """Motion library folder: Paul's skeleton (no mesh), its A pose, and one .fepose per clip."""
    out = os.path.join(OUT, "motion", LIB)
    os.makedirs(out)
    src = os.path.join(R.IMPORTED, "fighter.json")
    text = open(src, encoding="utf-8").read()
    rig = A.Rig(text, json.load(open(os.path.join(NORM, "anim_test", "skeleton_grf_red_dogi.json"))))
    ref = next(c for c in A._section(text, "clips")[0] if c["name"] == "A_Pose")
    shutil.copy2(os.path.join(R.IMPORTED, ref["pose_file"]), os.path.join(out, "reference.fepose"))
    clips, frames = [{"name": "A_Pose", "pose_file": "reference.fepose", "tracks": []}], {}
    files = {}
    for d in ("anim_floor", "anim_moves", "anim_throws"):
        for f in sorted(os.listdir(os.path.join(NORM, d))) if os.path.isdir(os.path.join(NORM, d)) else []:
            m = re.match(r"move_\d+_(.+)\.json$", f)
            if m:
                files.setdefault(m.group(1), os.path.join(NORM, d, f))
    for name in sorted({s["clip"] for s in states}):
        if name not in files:
            raise SystemExit("clip %s is not exported (see the top of this file)" % name)
        c = json.load(open(files[name]))
        rig.write(os.path.join(out, name + ".fepose"), rig.bake(c), c.get("fps", 60))
        clips.append({"name": name, "pose_file": name + ".fepose", "tracks": []})
        frames[name] = c["frames"]
    rigj = {"schema": 1, "nodes": A._section(text, "nodes")[0], "joints": A._section(text, "joints")[0],
            "inverse_bind": A._section(text, "inverse_bind")[0], "vertices": [], "indices": [],
            "parts": json.load(open(os.path.join(OUT, "motion", "rising_kick", "motion-rig.json")))["parts"],
            "materials": [], "clips": clips}
    json.dump(rigj, open(os.path.join(out, "motion-rig.json"), "w"), separators=(",", ":"))
    report = json.load(open(os.path.join(R.IMPORTED, "import-report.json"), encoding="utf-8"))
    reg = json.load(open(os.path.join(os.path.dirname(report["source_model"]), "registration.json"), encoding="utf-8"))
    root = re.search(r"(?m)^root_bone\s*=\s*(\S+)", open(os.path.join(R.IMPORTED, "character.fedef"), encoding="utf-8").read()).group(1)
    json.dump({"format": "fightingengine.motion", "version": 1, "model": "motion-rig.json", "root_bone": root,
               "humanoid": reg["body"]["roles"], "reference": reg["retarget_reference"]},
              open(os.path.join(out, "source.femotion"), "w"))
    return frames


def no_throw(n):
    return G.jdump([{"frames": [1, n], "throwable": False}])


def floor_state(name, frames):
    if name in ROLLS:
        label, clip, n, nxt = ROLLS[name]
        text = G.HEADER_STATE + "[State %s]\n; %s (Tekken 8: %s)\nframes = %d\nnext = %s\nfree = false\npush = true\nfloor_support = true\n" \
            "body_marks = %s\nmovement_fallback = stay\nturn.entry = face\n" % (name, label, clip, n or frames[clip], nxt, no_throw(n or frames[clip]))
        return text, []
    label, clip, act, level, dmg, limbs, reaction = FLOOR[name]
    guard = {"low": "guard_low"}.get(level, "guard_mid")
    st = {"state": name, "label": label, "game_move": clip, "clip": clip, "frames": frames[clip], "next": "idle", "level": level,
          "damage": dmg, "reaction": reaction, "counter_reaction": reaction, "guard_reaction": guard, "air_reaction": "air_hit",
          "hits": [{"active": list(act), "segments": [{"name": "seg%d" % (i + 1), "bone": a, "end_bone": b, "radius": 0.13}
                                                     for i, (a, b) in enumerate(limbs)]}],
          "extra_fields": {"body_marks": no_throw(act[0])}}
    return G.state_text(st), [st]


def standing_routes(blk):
    """Tekken-button routes to put in front of one of FightMan's own, with the same window."""
    get = lambda k: int(re.search(r"(?m)^%s = (\d+)" % k, blk).group(1))
    target, a, b, ex = G.block_target(blk), get("start"), get("end"), get("execute")
    if "back_turned\":true" in blk.replace(" ", ""):
        return []
    w = {"back_turned": False}
    lying = {"back_turned": False, "opponent_stance": ["lying"], "maximum_distance": 2.5}
    r = lambda t, i, when=w: F.route(t, a, b, i, when, ex)
    if target == "nj_p":
        return [r("p_thrmvlb2_00", both(LP | LK)), r("p_thrmvrb2_00", both(RP | RK)),
                r("nj_stomp", one(RK, [1, 2, 3]), lying),
                r("p_co_jprk00f", one(RK, [9])), r("p_pl_t_srpf", one(RP, [3])),
                r("elbow", one(LP, [3, 6])), r("elbow", one(RP, [6])),
                r("low_kick16", one(RK, [2])), r("nj_2k", one(RK, [1])), r("lk_low", one(LK, [1, 2, 3])),
                r("side_kick", one(RK, [3, 4])), r("side_kick", one(LK)),
                r("nj_p", one(LP)), r("nj_pp", one(RP)), r("high_kick", one(RK))]
    if target == "ws_kick":
        return [r("ws_kick", {"step": {"directions": [4, 5, 6], "pressed_any": LK | RK, "exact_buttons": False}})]
    return []


def main():
    if os.path.exists(OUT):
        if not os.path.exists(os.path.join(OUT, MARK)):
            raise SystemExit("%s exists and was not made by this script; move it away first" % OUT)
        shutil.rmtree(OUT)
    shutil.copytree(R.FIGHTMAN, OUT)
    open(os.path.join(OUT, MARK), "w").write("Rebuilt by 05_generate/tools/build_dummy.py; do not edit by hand.\n")
    p = os.path.join(OUT, "character.json")
    d = json.load(open(p, encoding="utf-8"))
    d.update(id=NAME, name="Tekken Dummy")
    json.dump(d, open(p, "w", encoding="utf-8"), indent=2)
    p = os.path.join(OUT, "internal", "rules", "01-_info.ferules")
    d = json.load(open(p, encoding="utf-8"))
    d["data"]["_info"].update(name="Tekken Dummy", displayname="Tekken Dummy")
    json.dump(d, open(p, "w", encoding="utf-8"), indent=2)

    # Paul's own launcher, hopkick and two throws, as in his project
    spec = json.load(open(os.path.join(R.PIPE, "03_spec", "character_spec.json"), encoding="utf-8"))
    mech = json.load(open(os.path.join(R.PIPE, "06_mechanics", "mechanics_paul.json"), encoding="utf-8"))
    paul = {s["state"]: s for s in spec["states"].values() if s["state"] in FROM_PAUL}
    mini = {"states": {s["game_move"]: dict(s, commands=[], label=FROM_PAUL[k]) for k, s in paul.items()}}
    pairs = {t[0]: mech["throw_pairs"][t[0]] for t in THROWS.values()}
    G.merge_throws(mini, {"throw_pairs": pairs, "throws": {k: {"default": {"pair": a, "damage": n}} for k, (a, n) in THROWS.items()}},
                   {s["state"]: s for s in mini["states"].values()})
    for s in mini["states"].values():
        s["label"] = s["label"].replace("Thrown by Paul", "Thrown")
        s.pop("homing", None)
        s.pop("tornado", None)
    clips = [{"clip": s["clip"]} for s in mini["states"].values()] + [{"clip": v[1]} for v in list(FLOOR.values()) + list(ROLLS.values())]
    frames = library(clips)

    p = os.path.join(OUT, "character.feanim")
    t = open(p, encoding="utf-8").read()
    m = re.search(r"(?m)^motion_libraries\s*=\s*(\{.*\})\s*$", t)
    libs = json.loads(m.group(1))
    libs[LIB] = "motion/%s/source.femotion" % LIB
    G.write(p, t[:m.start(1)] + G.jdump(libs) + t[m.end(1):])
    labels, hits = {}, []
    for s in mini["states"].values():
        F.put_state(OUT, "reactions" if s.get("kind") == "reaction" else "attacks", s["state"], G.state_text(s))
        F.put_clip(OUT, s["state"], 'motion_library = %s\nclip = "%s"\nblend_frames = 4' % (LIB, s["clip"]))
        labels[s["state"]] = s["label"]
        hits.append(s)
    for name in list(FLOOR) + list(ROLLS):
        text, h = floor_state(name, frames)
        F.put_state(OUT, "attacks" if h else "states", name, text)
        F.put_clip(OUT, name, 'motion_library = %s\nclip = "%s"\nblend_frames = 4' % (LIB, (FLOOR.get(name) or ROLLS.get(name))[1]))
        labels[name] = (FLOOR.get(name) or ROLLS.get(name))[0]
        hits += h
    p = os.path.join(OUT, "internal", "rules", "05-colliders.ferules")
    d = json.load(open(p, encoding="utf-8"))
    for s in hits:
        for h in s.get("hits", []):
            for g in h["segments"]:
                d["data"]["colliders"].append({"name": G.colname(s, h, g), "kind": "hit", "bone": g["bone"], "end_bone": g["end_bone"],
                                               "a": [0, 0, 0], "b": [0, 0, 0], "radius": g["radius"]})
    G.write(p, json.dumps(d, indent=1))
    p = os.path.join(OUT, "internal", "rules", "23-reactions.ferules")
    d = json.load(open(p, encoding="utf-8"))
    d["data"]["reactions"].update(mini["reaction_keys"])
    G.write(p, json.dumps(d, indent=1))

    # standing: every state that can jab gets the Tekken buttons
    for f in sorted(os.listdir(os.path.join(OUT, "commands"))):
        blocks = G.existing_command_blocks(open(os.path.join(OUT, "commands", f), encoding="utf-8").read())
        new = [r for b in blocks for r in standing_routes(b)]
        if new:
            F.edit_commands(OUT, f[:-6], first=new)
    bt = {"back_turned": False}
    F.edit_commands(OUT, "nj_p", first=[F.route("p_thrmvlb2_00", 1, 3, both(LP | LK), bt), F.route("nj_pp", 1, 16, one(RP), bt, 11),
                                        F.route("nj_pp", 1, 16, one(LP), bt, 11)])
    F.edit_commands(OUT, "nj_pp", first=[F.route("p_thrmvrb2_00", 1, 3, both(RP | RK), bt), F.route("high_kick", 1, 18, one(RK), bt, 13),
                                         F.route("nj_pppp", 1, 18, one(LP), bt, 13)])
    F.edit_commands(OUT, "side_kick", first=[F.route("p_thrmvlb2_00", 1, 3, both(LP | LK), bt)])
    F.edit_commands(OUT, "high_kick", first=[F.route("p_thrmvrb2_00", 1, 3, both(RP | RK), bt)])
    F.edit_commands(OUT, "movement_set_jump", first=[F.route("p_co_jprk00f", 1, 8, one(RK, [9]))])
    F.edit_commands(OUT, "movement_set_crouch", first=[F.route("low_kick16", 1, 89, one(RK, [1, 2, 3]), bt), F.route("lk_low", 1, 89, one(LK, [1, 2, 3]), bt)])

    t = open(os.path.join(OUT, "states", "rise_center.festate"), encoding="utf-8").read()     # own copy: kicks come out of it
    F.put_state(OUT, "states", "tk_stand", t.replace("[State rise_center]", "[State tk_stand]", 1))
    F.put_clip(OUT, "tk_stand", F.clip_block(OUT, "rise_center"))
    labels["tk_stand"] = "Stand up in place (u)"

    # A wall fall this sheet gives Paul must not lead into the attacks added to "down" ("Outgoing wall graph must be
    # passive"): he lies in a state without inputs, then gets up (role self:down = air_rise, see 24-receiver)
    p = os.path.join(OUT, "states", "wall_bounce_air.festate")
    G.write(p, re.sub(r"(?m)^(next|airborne\.landing) = down.*$", r"\1 = tk_wall_down", open(p, encoding="utf-8").read()))
    F.put_state(OUT, "states", "tk_wall_down", G.HEADER_STATE + "[State tk_wall_down]\nframes = %d\nnext = self:down\nfree = false\n"
                "stance = lying\npush = true\nfloor_support = true\nhurtable = true\ncustom_state = {}\n" % WALL_DOWN)
    F.put_clip(OUT, "tk_wall_down", F.clip_block(OUT, "down"))
    labels["tk_wall_down"] = "Lying after a wall fall"

    # floor: tech, then wakeup options. Holding down stays down, as in Tekken (FightMan rolls on up and down)
    roll = lambda blk: G.block_target(blk) in ("roll_left", "roll_right")
    for s, (a, b) in UP_STATES.items():
        r = lambda t, i: F.route(t, a, b, i)
        first = [] if a == 1 else [F.route("tech_left", 1, 8, {"step": {"pressed_any": LP | RP, "exact_buttons": False}}),
                                   F.route("tech_right", 1, 8, {"step": {"pressed_any": LK | RK, "exact_buttons": False}})]
        first += [r("tk_kickup", both(LK | RK)), r("tk_froll_to_chop", both(LP | RP, [3, 6, 9])),
                  r("tk_froll_to_low", one(LK, [6])), r("tk_froll_to_mid", one(RK, [6])),
                  r("tk_broll_to_low", one(LK, [4])), r("tk_broll_to_mid", one(RK, [4])),
                  r("tk_toe_kick", one(RK, [1, 2, 3])), r("tk_wake_low", one(LK)), r("tk_wake_mid", one(RK)),
                  r("roll_right", one(LP, [1, 2, 3])), r("roll_left", one(LP)), r("tk_stand", {"directions": [7, 8, 9]})]
        F.edit_commands(OUT, s, first=first, drop=roll)
    for s, (a, b) in PRONE_STATES.items():
        r = lambda t, i: F.route(t, a, b, i)
        F.edit_commands(OUT, s, first=[r("tk_prone_to_low", one(LK)), r("tk_prone_to_mid", one(RK)), r("prone_to_head", {"directions": [7, 8, 9]})],
                        drop=lambda blk: s.endswith("_hold") and "directions = 1, 2, 3, 4" in blk)
    F.edit_commands(OUT, "tk_stand", first=[F.route("tk_rise_low", 3, 18, one(LK), None, 6), F.route("tk_rise_mid", 3, 18, one(RK), None, 6)])
    F.add_techs(OUT)
    labels.update(tech_back="Tech in place", tech_prone_back="Tech in place (face down)")

    p = os.path.join(OUT, "internal", "character.festate")
    d = json.load(open(p, encoding="utf-8"))
    for k, v in labels.items():
        d["data"]["moves"].setdefault(k, {})["_label"] = v
    G.write(p, json.dumps(d, indent=1))
    for base, _, files in os.walk(OUT):                          # gen_fe's safety copies are pointless in a rebuilt folder
        for f in files:
            if f.endswith(".bak"):
                os.remove(os.path.join(base, f))
    return len(G.lint(OUT))


if __name__ == "__main__":
    n = main()
    print("built", OUT, "| errors:", n)
    sys.exit(1 if n else 0)
