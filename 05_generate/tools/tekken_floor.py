"""Floor recovery both sides of a Tekken-style match need, for sheets that keep FightMan's lying states.

    add_wakeups(folder, frames, library)   Tekken's wakeup kicks and rolls for a knocked-down fighter; call before add_techs
    add_techs(folder)     in-place tech, plus techs the editor's Opponent settings > Tech menu can use

The menu (editor/python/creator/practice_dummy_tech) offers a direction only when a lying state of the OPEN character
has a branch whose target contains "tech", ends in _back/_forward/_left/_right and needs a direction, no button. FightMan's
own left/right techs use buttons, so they are greyed out. The opponent then plays the same-named state of its own
sheet, so both sheets need these states: rebuild_paul.py and build_dummy.py both call add_techs().
"""
import json
import os
import re

import gen_fe as G

TECH_WINDOW = 8                        # FightMan's own tech window after landing
FACE_UP = ["air_land", "down", "down_head", "down_after_air"]
FACE_DOWN = ["down_prone", "down_prone_feet"]
INVINCIBLE = 18                        # as FightMan's tech_left/right: a late hit can still catch the tech


def put_state(folder, sub, name, text):
    rel = "%s/%s.festate" % (sub, name)
    G.write(os.path.join(folder, rel), text)
    G.add_to_files_list(os.path.join(folder, "character.festate"), [rel])


def add_reaction(folder, name):
    """Makes a state usable as a move's reaction."""
    p = os.path.join(folder, "internal", "rules", "23-reactions.ferules")
    d = json.load(open(p, encoding="utf-8"))
    d["data"]["reactions"][name] = name
    G.write(p, json.dumps(d, indent=2))


def put_clip(folder, name, block):
    p = os.path.join(folder, "character.feanim")
    t = re.sub(r"(?ms)^\[State %s\]\n.*?(?=^\[State |\Z)" % re.escape(name), "", open(p, encoding="utf-8").read())
    G.write(p, t.rstrip() + "\n\n[State %s]\n%s\n" % (name, block.strip()))


def clip_block(folder, name):
    t = open(os.path.join(folder, "character.feanim"), encoding="utf-8").read()
    return re.search(r"(?ms)^\[State %s\]\n(.*?)(?=^\[State |\Z)" % re.escape(name), t).group(1)


def edit_commands(folder, state, first=(), last=(), drop=lambda block: False):
    """Put routes before / after a state's own ones and renumber."""
    rel = "commands/%s.fecmd" % state
    p = os.path.join(folder, rel)
    text = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
    old = [b for b in G.existing_command_blocks(text) if not drop(b)]
    G.write(p, G.commands_text(state, [], list(first) + old + list(last)))
    G.add_to_files_list(os.path.join(folder, "character.fecmd"), [rel])


def route(target, start, end, inp, when=None, execute=1):
    L = ["[Command 0]", "target = %s" % target, "start = %d" % start, "end = %d" % end, "execute = %d" % execute]
    if when:
        L.append("when = " + G.jdump(when))
    L += ["", "[Input]"]
    if "step" in inp:
        L += ["", "[Step 1]"]
        inp = inp["step"]
    return "\n".join(L + ["%s = %s" % (k, G._val(v)) for k, v in inp.items()])


def copy_as_tech(folder, src, name):
    t = open(os.path.join(folder, "states", src + ".festate"), encoding="utf-8").read()
    t = t.replace("[State %s]" % src, "[State %s]" % name, 1)
    t = re.sub(r"(?m)^(hurtable = .*)$", r'\1' + '\nbody_marks = [{"frames":[1,%d],"invincible":true,"throwable":false}]' % INVINCIBLE, t, count=1)
    put_state(folder, "states", name, t)
    put_clip(folder, name, clip_block(folder, src))


LEDGE = "tk_ledge_fall"
FOLLOW = "movement_set_dash_forward"                  # a movement state: only those fall off a ledge by themselves
FOLLOW_FROM = ["idle", "guard_ready"] + ["movement_set_" + s for s in (
    "walk_forward_start", "walk_forward", "walk_forward_stop", "walk_back_start", "walk_back", "walk_back_stop", "crouch_start", "crouch", "crouch_end",
    "run_stop", "run_stop_l", "sidestep_left", "sidestep_right")]


KIP_UP = "tk_kip_up"
KIP_CLIP, KIP_CUT, KIP_FRAMES, KIP_HIT = "Co_newUkCD", 5, 45, (28, 31)      # the game counts five frames of lying first; https://wavu.wiki/t/Wake-up: i28-31, 45 in all


def kip_clip(files):
    import derived_clips as D
    src = json.load(open(files[KIP_CLIP], encoding="utf-8"))
    return D.cut(src, KIP_UP, KIP_CUT, src["frames"] + 1)


def add_kip_up(folder):
    """Quick recovery: forward held while falling, face up with the feet to the opponent. A weak mid on the way up."""
    rest = KIP_FRAMES - KIP_HIT[0]
    st = {"state": KIP_UP, "label": "Quick recovery (hold forward while falling)", "game_move": KIP_CLIP, "clip": KIP_UP, "frames": KIP_FRAMES, "next": "idle", "level": "mid",
          "damage": 4, "reaction": "hit_mid", "counter_reaction": "hit_mid", "guard_reaction": "guard_mid", "air_reaction": "air_hit",
          "body": [{"is": "crouching", "frames": [1, 26]}, {"is": "jumping", "frames": [27, 33]}],
          "hits": [{"active": list(KIP_HIT), "segments": [{"name": "seg%d" % (i + 1), "bone": a, "end_bone": b, "radius": 0.13} for i, (a, b) in enumerate(LF + RF)]}],
          "extra_fields": {"combat_rules": json.dumps({"block_stun": rest - 2, "hit_stun": "hit.in_air ? 0 : %d" % (rest + 3)}, separators=(",", ":"))}}
    put_state(folder, "attacks", KIP_UP, G.state_text(st))
    put_clip(folder, KIP_UP, 'clip = "%s"\nblend_frames = 4' % KIP_UP)
    add_colliders(folder, [st])
    return {KIP_UP: st["label"]}


def add_ledges(folder):
    """Stages with a drop. A body knocked over a ledge falls and ends up lying: FightMan lets it land on its feet. Walking off
    a ledge is a real fall: FightMan's state lasts one frame, then the fighter snaps to the floor below."""
    text = G.HEADER_STATE + """[State %s]
; Knocked over a ledge (the stage calls it by the name pit_knocked)
frames = 120
next = %s
free = false
stance = airborne
airborne.landing = down
airborne.vertical_on_entry = 0.01
airborne.gravity_on_entry = -0.0045
airborne.horizontal_on_entry = 0
push = false
floor_support = false
hurtable = false
movement_fallback = stay
""" % (LEDGE, LEDGE)
    put_state(folder, "states", LEDGE, text)
    put_clip(folder, LEDGE, clip_block(folder, "pit_fall"))
    p = os.path.join(folder, "internal", "rules", "29-stage_motions.ferules")
    d = json.load(open(p, encoding="utf-8"))
    d["data"]["stage_motions"]["pit_knocked"] = LEDGE
    G.write(p, json.dumps(d, indent=2))
    p = os.path.join(folder, "states", "movement_set_ledge_fall.festate")
    t = open(p, encoding="utf-8").read()
    n = re.sub(r"(?m)^frames = 1\b", "frames = 90", t)
    if n == t:
        raise SystemExit("movement_set_ledge_fall: expected frames = 1")
    G.write(p, n)
    # the opponent fell to a lower floor and lies there: whoever stands above runs after them and drops down too
    always = {"directions": list(range(1, 10))}
    when = {"test": "opponent.ground.height < position.y - 0.6 && opponent.ground.height > position.y - 2.5 && opponent.position.y < position.y - 0.6"}
    for state in FOLLOW_FROM:
        n = G.state_frames(folder, state)
        if n:
            edit_commands(folder, state, first=[route(FOLLOW, 1, n, always, when)])
    return {LEDGE: "Knocked off a ledge"}


# What single moves do to an opponent on the floor (`floor_hits` in the mechanics file): the game's `downed` reactions.
# state: (label, clip, state after it, metres away from the attacker). The clips end exactly in those poses: down = face up, head away;
# down_head = face up, head towards the attacker; down_prone = face down, head towards; down_prone_feet = face down, head away.
FLOOR_HITS = {"tk_floor_spin": ("Spun around on the floor", "dDw_AO_kaitenR", "down_prone", 0),
              "tk_floor_spin_prone": ("Spun around on the floor (face down)", "dDwr_UTU_kaitenR", "down", 0),
              "tk_floor_turn": ("Half turn on the floor", "dDw_AO_hantenR", "down_prone_feet", 0),
              "tk_floor_turn_prone": ("Half turn on the floor (face down)", "dDw_UTU_hantenR", "down_head", 0),
              "tk_floor_flip": ("Flipped over", "dw_He_shoryuZ", "down_prone", 0.95),
              "tk_floor_flip_prone": ("Flipped over (face down)", "dw_He_shoryuZ", "down_prone", 0.95),
              "tk_floor_roll": ("Rolled away", "dDw_AO_tatekaiten", "down", 0),
              "tk_floor_roll_prone": ("Rolled away (face down)", "dDwr_UTU_tatekaiten", "down_prone", 0)}
LYING_POSE = {False: "dwDWN_00U", True: "dwDWN_00D"}
UNIT = 0.0104                                      # metres per clip unit
FLIGHT = 30                                        # frames the distance takes


def floor_clips(files):
    """The game's clips with one frame of lying still in front. The engine turns a hit body until its pose fits the first frame of the
    reaction, and the flip begins upright: without that frame it landed the wrong way round."""
    out = []
    for name, (_, clip, _, away) in FLOOR_HITS.items():
        src, lie = json.load(open(files[clip])), json.load(open(files[LYING_POSE[name.endswith("_prone")]]))["tracks"]
        new = dict(src, name=name, frames=src["frames"] + 1, tracks={})
        for bone, t in src["tracks"].items():
            new["tracks"][bone] = {k: ([lie.get(bone, {}).get(k, v)[0]] + v if isinstance(v, list) else v) for k, v in t.items()}
        if away:                                   # part of the clip: [Travel] has no effect on a reaction that is also pushed
            new["tracks"]["Top"]["p"] = [[0, 0, -away / UNIT * min(1, i / FLIGHT)] for i in range(new["frames"] + 1)]
        out.append(new)
    return out


def add_floor_hits(folder, files):
    for name, (label, clip, after, _) in FLOOR_HITS.items():
        n = json.load(open(files[clip]))["frames"] + 1
        text = G.HEADER_STATE + '; Reaction keys: "%s"\n[State %s]\n; %s (Tekken 8: %s)\nframes = %d\nnext = %s\n' % (name, name, label, clip, n, after)
        text += "free = false\nstance = lying\npush = true\nfloor_support = true\nhurtable = false\nmovement_fallback = stay\n"
        text += "\n[Event 1]\nframe = %d\nclock = state\nsound = ground:fall\n" % (n - 12)
        put_state(folder, "reactions", name, text)
        put_clip(folder, name, 'clip = "%s"\nblend_frames = 3' % name)
        add_reaction(folder, name)
    return {n: v[0] for n, v in FLOOR_HITS.items()}


def add_techs(folder, kip_up=False):
    copy_as_tech(folder, "rise_center", "tech_back")              # "Tech back" in the menu = tech in place
    copy_as_tech(folder, "prone_to_head", "tech_prone_back")
    w = TECH_WINDOW
    for s in FACE_UP:
        edit_commands(folder, s, first=[route("tech_back", 1, w, {"directions": [8]})],
                      last=[route("tech_left", 1, w, {"directions": [4]}), route("tech_right", 1, w, {"directions": [4]})])
    if kip_up:                                                    # forward held since the fall; pressed later it is the forward tech
        for s in ("air_land", "down", "down_after_air"):
            edit_commands(folder, s, first=[route(KIP_UP, 1, 2, {"step": {"directions": [3, 6, 9], "hold_frames": 8}})])
    for s in FACE_DOWN:                                           # [4] rows only exist for the menu where roll_back is first
        edit_commands(folder, s, first=[route("tech_prone_back", 1, w, {"directions": [8]}), route("tech_forward", 1, w, {"directions": [3, 6, 9]}),
                                        route("tech_left", 1, w, {"directions": [7]}), route("tech_right", 1, w, {"directions": [1]})])


# ---- wakeup options ----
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


def clip_files(normalize):
    """{game clip name: exported file} in 02_normalize/anim_floor, anim_moves, anim_throws, anim_extra (the first one wins)."""
    files = {}
    for d in ("anim_floor", "anim_moves", "anim_throws", "anim_extra"):
        d = os.path.join(normalize, d)
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            m = re.match(r"move_\d+_(.+)\.json$", f)
            if m:
                files.setdefault(m.group(1), os.path.join(d, f))
    return files


def wakeup_clips():
    return sorted({v[1] for v in list(FLOOR.values()) + list(ROLLS.values())})


# What a fighter blocks is decided by the state, not by holding back: standing still blocks highs and mids, crouching blocks lows.
# Every other state (walking or dashing forward, attacks, sidesteps, stances, back turned) blocks nothing.
GUARD_STATES = {"stand": ["idle", "guard_ready", "guard_hit", "guard_high_hit", "rb_elbow_guard", "rb_jab_guard", "rb_pp_guard",
                          "side_kick_guard", "pp_hit_open", "movement_set_walk_back_start", "movement_set_walk_back",
                          "movement_set_walk_back_stop", "movement_set_dash_back", "movement_set_walk_forward_stop", "movement_set_run_stop",
                          "movement_set_run_stop_l", "movement_set_sidewalk_left_stop", "movement_set_sidewalk_right_stop",
                          "movement_set_crouch_end", "movement_set_crouch_end_back"],
                "crouch": ["movement_set_crouch_start", "movement_set_crouch", "guard_crouch_hit"]}


# The training opponent must stay open when the editor's guard setting is off: it only guards while walking back or crouching
NEUTRAL = ["idle", "pp_hit_open", "movement_set_walk_back_stop", "movement_set_walk_forward_stop", "movement_set_run_stop",
           "movement_set_run_stop_l", "movement_set_sidewalk_left_stop", "movement_set_sidewalk_right_stop", "movement_set_crouch_end"]


def neutral_guard(folder, idle=True):
    """Tekken's neutral guard. idle=False (training dummy): guard stays the engine's own, by holding back, and only the reaction table is
    changed. With `guards_by = state` the editor's Tech / Guard Mode does nothing, because it never moves the dummy out of idle. The engine's `neutral_guard` switch did
    nothing; `guards_by` and `holds_guard` do it (not in its guide). A state lent by the attacker ignores `holds_guard`, so block
    stun must not be lent, or the second hit of a string connects: without the key in `reactions` the defender plays his own."""
    p = os.path.join(folder, "internal", "character.ferules")
    if idle:
        d = json.load(open(p, encoding="utf-8"))
        d["data"]["guards_by"] = "state"
        G.write(p, json.dumps(d, indent=2))
    p = os.path.join(folder, "internal", "rules", "23-reactions.ferules")
    d = json.load(open(p, encoding="utf-8"))
    common = json.load(open(os.path.join(folder, "internal", "rules", "08-fallback_reactions.ferules"), encoding="utf-8"))["data"]["fallback_reactions"]
    stun = {s for names in GUARD_STATES.values() for s in names}
    d["data"]["reactions"] = {k: v for k, v in d["data"]["reactions"].items()       # Paul keeps the special ones (rb_jab_guard ...),
                              if v not in stun or idle and k.split(".")[-1] not in list(common) + ["guard_crouch"]}    # to answer the opponent's jabs
    G.write(p, json.dumps(d, indent=1))
    if not idle:
        return
    want = {s: g for g, names in GUARD_STATES.items() for s in names}
    for sub in ("states", "reactions"):
        for f in sorted(os.listdir(os.path.join(folder, sub))):
            p = os.path.join(folder, sub, f)
            if not f.endswith(".festate"):
                continue
            t = open(p, encoding="utf-8").read()
            new = re.sub(r"(?m)^\[State ([^\]]+)\][^\n]*\n",
                         lambda m: m.group(0) + ("holds_guard = %s\n" % want.pop(m.group(1)) if m.group(1) in want else ""), t)
            if new != t:
                G.write(p, new)
    if want:
        raise SystemExit("neutral_guard: no state " + ", ".join(sorted(want)))


def add_colliders(folder, states):
    p = os.path.join(folder, "internal", "rules", "05-colliders.ferules")
    d = json.load(open(p, encoding="utf-8"))
    for s in states:
        for h in s.get("hits", []):
            if s.get("ground") or s.get("reach_down"):
                d["data"]["colliders"].append(G.floor_reach(s, h))
            for g in h["segments"]:
                d["data"]["colliders"].append({"name": G.colname(s, h, g), "kind": "hit", "bone": g["bone"], "end_bone": g["end_bone"],
                                               "a": [0, 0, 0], "b": [0, 0, 0], "radius": g["radius"]})
    G.write(p, json.dumps(d, indent=1))


def no_throw(n):
    return G.jdump([{"frames": [1, n], "throwable": False}])


def floor_state(name, frames, combo_rules=True):
    if name in ROLLS:
        label, clip, n, nxt = ROLLS[name]
        text = G.HEADER_STATE + "[State %s]\n; %s (Tekken 8: %s)\nframes = %d\nnext = %s\nfree = false\npush = true\nfloor_support = true\n" \
            "body_marks = %s\nmovement_fallback = stay\nturn.entry = face\n" % (name, label, clip, n or frames[clip], nxt, no_throw(n or frames[clip]))
        return text, []
    label, clip, act, level, dmg, limbs, reaction = FLOOR[name]
    guard = {"low": "guard_low"}.get(level, "guard_mid")
    st = {"state": name, "label": label, "game_move": clip, "clip": clip, "frames": frames[clip], "next": "idle", "level": level, "combo_rules": combo_rules,
          "damage": dmg, "reaction": reaction, "counter_reaction": reaction, "guard_reaction": guard, "air_reaction": "air_hit",
          "hits": [{"active": list(act), "segments": [{"name": "seg%d" % (i + 1), "bone": a, "end_bone": b, "radius": 0.13}
                                                     for i, (a, b) in enumerate(limbs)]}],
          "extra_fields": {"body_marks": no_throw(act[0])}}
    return G.state_text(st), [st]


def wall_fall(folder):
    """For any fighter with attacks out of "down". The wall fall this sheet lends the other fighter must not lead into them ("Outgoing wall
    graph must be passive"): the body lies in a state without inputs, then uses its own sheet again (role self:down, see 24-receiver)."""
    p = os.path.join(folder, "states", "wall_bounce_air.festate")
    G.write(p, re.sub(r"(?m)^(next|airborne\.landing) = down\b.*$", r"\1 = tk_wall_down", open(p, encoding="utf-8").read()))
    put_state(folder, "states", "tk_wall_down", G.HEADER_STATE + "[State tk_wall_down]\nframes = %d\nnext = self:down\nfree = false\n"
                "stance = lying\npush = true\nfloor_support = true\nhurtable = true\ncustom_state = {}\n" % WALL_DOWN)
    put_clip(folder, "tk_wall_down", clip_block(folder, "down"))
    return {"tk_wall_down": "Lying after a wall fall"}


def add_wakeups(folder, frames, library=None):
    """frames: {clip: length}. library: motion library holding the clips, None = the fighter's own. Returns {state: label}."""
    labels, hits = {}, []
    for name in list(FLOOR) + list(ROLLS):
        text, h = floor_state(name, frames, combo_rules=library is None)      # the dummy has no tornado gauge or wall states
        put_state(folder, "attacks" if h else "states", name, text)
        put_clip(folder, name, ("motion_library = %s\n" % library if library else "") +
                 'clip = "%s"\nblend_frames = 4' % (FLOOR.get(name) or ROLLS.get(name))[1])
        labels[name] = (FLOOR.get(name) or ROLLS.get(name))[0]
        hits += h
    add_colliders(folder, hits)
    t = open(os.path.join(folder, "states", "rise_center.festate"), encoding="utf-8").read()     # own copy: kicks come out of it
    put_state(folder, "states", "tk_stand", t.replace("[State rise_center]", "[State tk_stand]", 1))
    put_clip(folder, "tk_stand", clip_block(folder, "rise_center"))
    labels["tk_stand"] = "Stand up in place (u)"

    labels.update(wall_fall(folder))

    # floor: tech, then wakeup options. Holding down stays down, as in Tekken (FightMan rolls on up and down)
    roll = lambda blk: G.block_target(blk) in ("roll_left", "roll_right")
    for s, (a, b) in UP_STATES.items():
        r = lambda t, i: route(t, a, b, i)
        first = [] if a == 1 else [route("tech_left", 1, 8, {"step": {"pressed_any": LP | RP, "exact_buttons": False}}),
                                   route("tech_right", 1, 8, {"step": {"pressed_any": LK | RK, "exact_buttons": False}})]
        first += [r("tk_kickup", both(LK | RK)), r("tk_froll_to_chop", both(LP | RP, [3, 6, 9])),
                  r("tk_froll_to_low", one(LK, [6])), r("tk_froll_to_mid", one(RK, [6])),
                  r("tk_broll_to_low", one(LK, [4])), r("tk_broll_to_mid", one(RK, [4])),
                  r("tk_toe_kick", one(RK, [1, 2, 3])), r("tk_wake_low", one(LK)), r("tk_wake_mid", one(RK)),
                  r("roll_right", one(LP, [1, 2, 3])), r("roll_left", one(LP)), r("tk_stand", {"directions": [7, 8, 9]})]
        edit_commands(folder, s, first=first, drop=roll)
    for s, (a, b) in PRONE_STATES.items():
        r = lambda t, i: route(t, a, b, i)
        edit_commands(folder, s, first=[r("tk_prone_to_low", one(LK)), r("tk_prone_to_mid", one(RK)), r("prone_to_head", {"directions": [7, 8, 9]})],
                        drop=lambda blk: s.endswith("_hold") and "directions = 1, 2, 3, 4" in blk)
    edit_commands(folder, "tk_stand", first=[route("tk_rise_low", 3, 18, one(LK), None, 6), route("tk_rise_mid", 3, 18, one(RK), None, 6)])
    return labels


def set_labels(folder, labels):
    p = os.path.join(folder, "internal", "character.festate")
    d = json.load(open(p, encoding="utf-8"))
    for k, v in labels.items():
        d["data"]["moves"].setdefault(k, {})["_label"] = v
    G.write(p, json.dumps(d, indent=1))
