"""Build "TekkenDummy": a copy of FightMan with Tekken's floor options, buttons and basic moves, as a training opponent.

    python build_dummy.py            -> Projects/TekkenDummy (deleted and rebuilt each time; FightMan is not touched)
    python build_dummy.py --free     -> Projects/TrainingDummy: needs no game at all. FightMan's own body, moves and motions with four attack
                                        buttons, techs and the defence drills; sample throw, launcher and getting-up kicks.  Also: pipeline dummy

Tekken clips come from the user's own export (02_normalize/anim_floor, anim_moves, anim_throws; never in the repo) and
play through a motion library with Paul's skeleton, retargeted by the engine. Make the floor clips once with
02_normalize/tools/export_named.py (names: the clip column of FLOOR / ROLLS in tekken_floor.py).
Defence drills (H, Y, T while you play against it): training_drills.py.
Buttons: LP 64, RP 32, LK 16, RK 128, as on Paul. FightMan's own buttons keep working.
"""
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assemble_project           # noqa: E402
import gen_fe as G             # noqa: E402
import build_paths as R        # noqa: E402
import tekken_floor as F       # noqa: E402
import training_drills         # noqa: E402

NAME = "TekkenDummy"
OUT = os.path.join(R.FE, "Projects", NAME)
MARK = "built-by-build_dummy.txt"
NORM = os.path.join(R.PIPE, "02_normalize")
LIB = "tekken"
LP, RP, LK, RK, both, one = F.LP, F.RP, F.LK, F.RK, F.both, F.one
FROM_PAUL = {"p_pl_t_srpf": "Launcher (df+2)", "p_co_jprk00f": "Hopkick (uf+4)",
             "p_thrmvlb2_00": "Throw (1+3)", "p_thrmvrb2_00": "Throw (2+4)"}
THROWS = {"p_thrmvlb2_00": ("V_pljn", 35), "p_thrmvrb2_00": ("asagao", 35)}

def library(states, folder=None):
    """Motion library folder: Paul's skeleton (no mesh), its A pose, and one .fepose per clip."""
    import add_clips as A

    folder = folder or OUT
    out = os.path.join(folder, "motion", LIB)
    os.makedirs(out)
    src = os.path.join(R.IMPORTED, "fighter.json")
    text = open(src, encoding="utf-8").read()
    rig = A.Rig(text, json.load(open(os.path.join(NORM, "anim_test", "skeleton_grf_red_dogi.json"))))
    ref = next(c for c in A._section(text, "clips")[0] if c["name"] == "A_Pose")
    shutil.copy2(os.path.join(R.IMPORTED, ref["pose_file"]), os.path.join(out, "reference.fepose"))
    clips, frames = [{"name": "A_Pose", "pose_file": "reference.fepose", "tracks": []}], {}
    files = F.clip_files(NORM)
    for name in sorted({s["clip"] for s in states}):
        if name not in files:
            raise SystemExit("clip %s is not exported (see the top of this file)" % name)
        c = json.load(open(files[name]))
        rig.write(os.path.join(out, name + ".fepose"), rig.bake(c), c.get("fps", 60))
        clips.append({"name": name, "pose_file": name + ".fepose", "tracks": []})
        frames[name] = c["frames"]
    rigj = {"schema": 1, "nodes": A._section(text, "nodes")[0], "joints": A._section(text, "joints")[0],
            "inverse_bind": A._section(text, "inverse_bind")[0], "vertices": [], "indices": [],
            "parts": json.load(open(os.path.join(folder, "motion", "rising_kick", "motion-rig.json")))["parts"],
            "materials": [], "clips": clips}
    json.dump(rigj, open(os.path.join(out, "motion-rig.json"), "w"), separators=(",", ":"))
    report = json.load(open(os.path.join(R.IMPORTED, "import-report.json"), encoding="utf-8"))
    reg = assemble_project.registration(report)
    root = re.search(r"(?m)^root_bone\s*=\s*(\S+)", open(os.path.join(R.IMPORTED, "character.fedef"), encoding="utf-8").read()).group(1)
    json.dump({"format": "fightingengine.motion", "version": 1, "model": "motion-rig.json", "root_bone": root,
               "humanoid": reg["body"]["roles"], "reference": reg["retarget_reference"]},
              open(os.path.join(out, "source.femotion"), "w"))
    return frames


def standing_routes(blk, free=False):
    """Tekken-button routes to put in front of one of FightMan's own, with the same window."""
    get = lambda k: int(re.search(r"(?m)^%s = (\d+)" % k, blk).group(1))
    target, a, b, ex = G.block_target(blk), get("start"), get("end"), get("execute")
    if "back_turned\":true" in blk.replace(" ", ""):
        return []
    w = {"back_turned": False}
    lying = {"back_turned": False, "opponent_stance": ["lying"], "maximum_distance": 2.5}
    r = lambda t, i, when=w: F.route(t, a, b, i, when, ex)
    if target == "nj_p":
        left, right = ("dummy_throw", "dummy_throw") if free else ("p_thrmvlb2_00", "p_thrmvrb2_00")
        launch = [r("dummy_launcher", one(RP, [3]))] if free else [
            r("p_co_jprk00f", one(RK, [9])), r("p_pl_t_srpf", one(RP, [3]))]
        return [r(left, both(LP | LK)), r(right, both(RP | RK)),
                r("nj_stomp", one(RK, [1, 2, 3]), lying), *launch,
                r("elbow", one(LP, [3, 6])), r("elbow", one(RP, [6])),
                r("low_kick16", one(RK, [2])), r("nj_2k", one(RK, [1])), r("lk_low", one(LK, [1, 2, 3])),
                r("side_kick", one(RK, [3, 4])), r("side_kick", one(LK)),
                r("nj_p", one(LP)), r("nj_pp", one(RP)), r("high_kick", one(RK))]
    if target == "ws_kick":
        return [r("ws_kick", {"step": {"directions": [4, 5, 6], "pressed_any": LK | RK, "exact_buttons": False}})]
    return []


def add_basics(folder, more_clips=(), own=lambda cmd_file: []):
    """Gives a project what a fighter needs besides its own moves, from Paul and FightMan: basic attacks on four buttons, two throws,
    getting up, techs, throw breaks. own(command file) returns routes that go in front. Also used by build_character.py."""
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
        s["combo_rules"] = False            # tornado gauge and wall splat states are only in Paul's project
    clips = [{"clip": s["clip"]} for s in mini["states"].values()] + [{"clip": c} for c in F.wakeup_clips() + list(more_clips)]
    frames = library(clips, folder)

    p = os.path.join(folder, "character.feanim")
    t = open(p, encoding="utf-8").read()
    m = re.search(r"(?m)^motion_libraries\s*=\s*(\{.*\})\s*$", t)
    libs = json.loads(m.group(1))
    libs[LIB] = "motion/%s/source.femotion" % LIB
    G.write(p, t[:m.start(1)] + G.jdump(libs) + t[m.end(1):])
    labels, hits = {}, []
    for s in mini["states"].values():
        F.put_state(folder, "reactions" if s.get("kind") == "reaction" else "attacks", s["state"], G.state_text(s))
        F.put_clip(folder, s["state"], 'motion_library = %s\nclip = "%s"\nblend_frames = 4' % (LIB, s["clip"]))
        labels[s["state"]] = s["label"]
        hits.append(s)
    F.add_colliders(folder, hits)
    F.neutral_guard(folder, idle=False)
    R._load("tekken_damage", os.path.join(R.PIPE, "05_generate", "tools", "tekken_damage.py")).scale(folder, mech["damage_scaling"])
    R._load("tekken_heat", os.path.join(R.PIPE, "05_generate", "tools", "tekken_heat.py")).apply_dummy(folder, mech["heat_rules"])
    p = os.path.join(folder, "internal", "rules", "23-reactions.ferules")
    d = json.load(open(p, encoding="utf-8"))
    d["data"]["reactions"].update(mini["reaction_keys"])
    G.write(p, json.dumps(d, indent=1))

    # standing: every state that can jab gets the Tekken buttons
    for f in sorted(os.listdir(os.path.join(folder, "commands"))):
        blocks = G.existing_command_blocks(open(os.path.join(folder, "commands", f), encoding="utf-8").read())
        new = [r for b in blocks for r in standing_routes(b)]
        if new:
            F.edit_commands(folder, f[:-6], first=own(f[:-6]) + new)
    bt = {"back_turned": False}
    F.edit_commands(folder, "nj_p", first=[F.route("p_thrmvlb2_00", 1, 3, both(LP | LK), bt), F.route("nj_pp", 1, 16, one(RP), bt, 11),
                                        F.route("nj_pp", 1, 16, one(LP), bt, 11)])
    F.edit_commands(folder, "nj_pp", first=[F.route("p_thrmvrb2_00", 1, 3, both(RP | RK), bt), F.route("high_kick", 1, 18, one(RK), bt, 13),
                                         F.route("nj_pppp", 1, 18, one(LP), bt, 13)])
    F.edit_commands(folder, "side_kick", first=[F.route("p_thrmvlb2_00", 1, 3, both(LP | LK), bt)])
    F.edit_commands(folder, "high_kick", first=[F.route("p_thrmvrb2_00", 1, 3, both(RP | RK), bt)])
    F.edit_commands(folder, "movement_set_jump", first=[F.route("p_co_jprk00f", 1, 8, one(RK, [9]))])
    F.edit_commands(folder, "movement_set_crouch", first=[F.route("low_kick16", 1, 89, one(RK, [1, 2, 3]), bt), F.route("lk_low", 1, 89, one(LK, [1, 2, 3]), bt)])

    labels.update(F.add_wakeups(folder, frames, LIB))
    labels.update(F.add_ledges(folder))
    F.add_techs(folder)
    labels.update(tech_back="Tech in place", tech_prone_back="Tech in place (face down)")

    labels.update(R._load("tekken_defence", os.path.join(R.PIPE, "05_generate", "tools", "tekken_defence.py")).apply(folder, {"throw_breaks": mech["throw_breaks"]}))
    F.set_labels(folder, labels)
    return frames


def sample_moves(folder):
    """Use the sample's own colliders, travel and motion bindings."""
    from tekken_defence import throw_breaks

    def attack(source, name, edits):
        text = open(os.path.join(folder, "attacks", source + ".festate"), encoding="utf-8").read()
        text = text.replace("[State %s]" % source, "[State %s]" % name)
        for field, value in edits.items():
            text = re.sub(r"(?m)^%s = .*" % field, field + " = " + value, text)
        F.put_state(folder, "attacks", name, text)
        F.put_clip(folder, name, F.clip_block(folder, source))

    attack("ws_kick", "dummy_launcher", {k: "launch" for k in
           ("reaction", "counter_reaction", "crouch_reaction", "crouch_counter_reaction")})
    grab = dict(attacker="dummy_push", victim="knockdown", anchor="attacker",
                directions=list(range(1, 10)), distance=0.85, maximum_distance=1.2, damage=12, damage_frame=22)
    attack("nj_p", "dummy_throw", {"level": "unblockable", "targets": '["standing"]',
           "damage": "0\nthrow_needs_hit = false\nthrow = " + G.jdump(grab)})
    F.put_state(folder, "states", "dummy_push", G.HEADER_STATE +
                "[State dummy_push]\nframes = 36\nnext = idle\nfree = false\npush = true\nfloor_support = true\n")
    F.put_clip(folder, "dummy_push", F.clip_block(folder, "elbow"))
    labels = throw_breaks(folder, {"frames": 20, "recovery": 16, "buttons": {"dummy_push": "1 or 2"}})
    labels.update(dummy_throw="Throw (1+3 or 2+4)", dummy_push="Push", dummy_launcher="Launcher (df+2)")

    for source, name, label in (("low_kick16", "dummy_low", "Get up low (3)"),
                                        ("ws_kick", "dummy_mid", "Get up mid (4)")):
        attack(source, name, {})
        labels[name] = label
    # FightMan's numbered reaction filenames don't match the state names.
    # The initial floor window lasts 40 frames, followed by a 300-frame hold.
    for down in F.FACE_UP[1:] + F.FACE_DOWN:
        for state, frames in ((down, 40), (down + "_hold", 300)):
            F.edit_commands(folder, state, first=[F.route("dummy_low", 1, frames, one(LK)),
                                                 F.route("dummy_mid", 1, frames, one(RK))])
    return labels


def add_free_basics(folder):
    """The dummy without game files: FightMan's own moves on four buttons, techs, falling off a stage. Nothing here comes from a game's files."""
    for f in sorted(x for x in os.listdir(os.path.join(folder, "commands")) if x.endswith(".fecmd")):
        new = [r for b in G.existing_command_blocks(open(os.path.join(folder, "commands", f), encoding="utf-8").read()) for r in standing_routes(b, free=True)]
        if new:
            F.edit_commands(folder, f[:-6], first=new)
    bt = {"back_turned": False}
    F.edit_commands(folder, "nj_p", first=[F.route("nj_pp", 1, 16, one(RP), bt, 11), F.route("nj_pp", 1, 16, one(LP), bt, 11)])
    F.edit_commands(folder, "nj_pp", first=[F.route("high_kick", 1, 18, one(RK), bt, 13), F.route("nj_pppp", 1, 18, one(LP), bt, 13)])
    F.edit_commands(folder, "movement_set_crouch", first=[F.route("low_kick16", 1, 89, one(RK, [1, 2, 3]), bt), F.route("lk_low", 1, 89, one(LK, [1, 2, 3]), bt)])
    labels = sample_moves(folder)
    labels.update(F.add_ledges(folder) or {})
    F.add_techs(folder)
    # Keep the no-game-files dummy's defensive contract aligned with the
    # Tekken dummy.  The generated low-parry states use FightMan's crouch
    # guard pose as the documented stand-in, so this remains asset-free.
    import tekken_defence
    labels.update(tekken_defence.low_parry(folder, 20, tornado=False, armour=False))
    labels.update(tech_back="Tech in place", tech_prone_back="Tech in place (face down)")
    F.set_labels(folder, labels)


def main(free=False):
    global OUT, NAME
    title = "Tekken Dummy"
    if free:
        NAME, title = "TrainingDummy", "Training Dummy"
        OUT = os.path.join(R.FE, "Projects", NAME)
    if os.path.exists(OUT):
        if not os.path.exists(os.path.join(OUT, MARK)):
            raise SystemExit("%s exists and was not made by this script; move it away first" % OUT)
        shutil.rmtree(OUT)
    shutil.copytree(R.FIGHTMAN, OUT)
    open(os.path.join(OUT, MARK), "w").write("Rebuilt by 05_generate/tools/build_dummy.py; do not edit by hand.\n")
    p = os.path.join(OUT, "character.json")
    d = json.load(open(p, encoding="utf-8"))
    d.update(id=NAME, name=title)
    json.dump(d, open(p, "w", encoding="utf-8"), indent=2)
    p = os.path.join(OUT, "internal", "rules", "01-_info.ferules")
    d = json.load(open(p, encoding="utf-8"))
    d["data"]["_info"].update(name=title, displayname=title)
    json.dump(d, open(p, "w", encoding="utf-8"), indent=2)

    if free:
        add_free_basics(OUT)
    else:
        fair = R._load("fairness", os.path.join(R.PIPE, "_shared", "fairness", "fairness.py"))
        fair.apply(OUT, fair.fighter("tekken8", "dummy"))
        add_basics(OUT)
    training_drills.apply(OUT, free=free)
    for base, _, files in os.walk(OUT):                          # gen_fe's safety copies are pointless in a rebuilt folder
        for f in files:
            if f.endswith(".bak"):
                os.remove(os.path.join(base, f))
    return len(G.lint(OUT))


if __name__ == "__main__":
    n = main("--free" in sys.argv[1:])
    print("built", OUT, "| errors:", n)
    sys.exit(1 if n else 0)
