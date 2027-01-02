"""Defence rules on the built files, for Paul and the dummy: power crush armour, throws that miss a crouching opponent,
throw breaks, Paul's low parry and his attack reversal.

Runs over every state file, because the attacker's moves have to carry marks for the defender's rules: `traits.low_hit` on lows and
`traits.throw_hit` on throws. Moves of other fighters (the original FightMan) have no marks, so armour also absorbs their lows.
"""
import glob
import json
import os
import re

import gen_fe as G
import tekken_floor as F

PARRY_FRAMES = 30                                  # recovery after a low parry; the tornado can be hit until frame 84
STANDING = {"stance": ["standing"]}


def events(text, new):
    import tekken_heat                             # here: that module imports this one
    return tekken_heat.events(text, new)


def fields(text, new):
    """Set fields of the state in a file, in front of its first event, effect or sound."""
    for k in new:
        text = re.sub(r"(?m)^%s = .*\n" % re.escape(k), "", text)
    block = "".join("%s = %s\n" % kv for kv in new.items())
    m = re.search(r"(?m)^\[(?:Event|Effect|Sound|Clsn|Body)[^\n]*\]", text)
    if not m:
        return text.rstrip("\n") + "\n" + block
    return text[:m.start()].rstrip("\n") + "\n" + block + "\n" + text[m.start():]


def value(text, key):
    m = re.search(r"(?m)^%s = (.*)$" % re.escape(key), text)
    return re.sub(r"\s;.*", "", m.group(1)).strip() if m else None       # FightMan's files have comments behind values


def low_parry(folder, frames, tornado=True, armour=True):
    """d/f catches a low in its first `frames` frames and puts the attacker in the tornado, which spends the combo's tornado.

    d/f gets its own two crouch states, so plain d still blocks lows; they don't block, because a block would come before the parry.
    """
    rd = lambda rel: open(os.path.join(folder, rel), encoding="utf-8").read()
    ways = (("tk_parry_crouch", "movement_set_crouch_start", "tk_parry_crouch2", 10), ("tk_parry_crouch2", "movement_set_crouch", "movement_set_crouch", frames - 10))
    for name, src, nxt, n in ways:
        t = re.sub(r"(?m)^holds_guard = .*\n", "", rd("states/%s.festate" % src)).replace("[State %s]" % src, "[State %s]" % name)
        F.put_state(folder, "states", name, fields(t, {"frames": str(n), "next": nxt, "loop": "false", "reversals": G.jdump(
            [{"start": 1, "end": n, "target": "tk_low_parry", "victim": "nj_bound", "levels": ["low"]}])}))
        p = os.path.join(folder, "states", name + ".festate")
        parry = dict(NO_BREAK, frames="0, %d" % (n - 1))
        if not armour:
            parry.pop("gauge_set.armour", None)
        G.write(p, events(open(p, encoding="utf-8").read(), [(PARRYING, parry)]))
        F.put_clip(folder, name, F.clip_block(folder, src))
        F.edit_commands(folder, name, first=[re.sub(r"(?m)^end = (\d+)", lambda m: "end = %d" % min(int(m[1]), n), b)
                                             for b in G.existing_command_blocks(rd("commands/%s.fecmd" % src))])
    gauge = "gauge_set.tornado = %d\n" % G.TORNADO_FRAMES if tornado else ""
    F.put_state(folder, "states", "tk_low_parry", G.HEADER_STATE + "; Low parry\n[State tk_low_parry]\nframes = %d\nnext = idle\nfree = false\n" % PARRY_FRAMES
                + "push = true\nfloor_support = true\nmovement_fallback = stay\n\n[Event 1]\nframe = 1\nclock = state\n%sset.parried = \"match.frame\"\nset.air_hits = \"0\"\nsound = reel:guard_1\n" % gauge)
    F.put_clip(folder, "tk_low_parry", F.clip_block(folder, "guard_crouch_hit"))       # stand-in: no parry clip in the exports
    # from a crouch d/f parries for 10 frames only: the second of the two states
    F.edit_commands(folder, "movement_set_crouch", first=[F.route("tk_parry_crouch2", 1, G.state_frames(folder, "movement_set_crouch"),
                                                                 {"step": {"directions": [3], "direction_edge": True}}, {"back_turned": False})])
    for p in glob.glob(os.path.join(folder, "commands", "*.fecmd")):
        state, new = os.path.basename(p)[:-6], []
        if state.startswith("tk_parry"):
            continue
        old = G.existing_command_blocks(open(p, encoding="utf-8").read())
        for b in old:
            if G.block_target(b) == "movement_set_crouch_start" and "directions = 1, 2, 3" in b:
                new.append(b.replace("target = movement_set_crouch_start", "target = tk_parry_crouch").replace("directions = 1, 2, 3", "directions = [3]"))
            new.append(b)
        if len(new) > len(old):
            F.edit_commands(folder, state, first=new, drop=lambda b: True)
    return {"tk_parry_crouch": "Crouch (low parry window)", "tk_parry_crouch2": "Crouch (low parry window 2)", "tk_low_parry": "Low parry"}


REVERSALS = {"seoi2": 1.081, "hizina": 1.099, "sabaki": 1.342, "zanse": 1.463}      # pairs of clips (export_throws.py) and metres between the two on the first frame


def reversal_clips(conf):
    return [c + half for c in sorted({conf[k] for k in ("high", "mid") if k in conf}) for half in ("_n", "_y")] if conf else []


def attack_reversal(folder, conf):
    """A stance that catches a high or a mid and answers with a throw (`attack_reversal` in the mechanics file). Tekken 8 has no break for it, and the
    damage can be won back. The game picks one of four throws by the limb it caught; the engine only tells high from mid. It also catches
    knees, elbows and heads, which the game lets through: a move doesn't say what it hits with."""
    rel = glob.glob(os.path.join(folder, "*", conf["state"] + ".festate"))[0]
    rows, labels, (a, b) = [], {}, conf["frames"]
    for level in ("high", "mid"):
        stem = conf.get(level)
        if not stem:
            continue
        name, held = "tk_reversal_" + level, "tk_reversal_%s_y" % level
        rows.append({"start": a, "end": b, "target": name, "victim": held, "levels": [level]})
        n = conf["length"][stem]
        text = G.HEADER_STATE + "[State %s]\n; Attack reversal against a %s (Tekken 8: %s)\nframes = %d\nnext = idle\nfree = false\npush = false\nfloor_support = true\nmovement_fallback = stay\n" % (
            name, level, stem, n[0])
        text = events(text, [("The caught fighter stands where the throw needs them", {"frame": 0, "clock": "state", "controller": {"type": "TargetBind", "x": REVERSALS[stem], "duration": 1}}),
                             ("Caught", {"frame": 1, "clock": "state", "sound": "reel:guard_1"}),
                             ("Damage: can be won back", {"frame": conf["hit"][stem], "clock": "state", "opponent_health_add": -G.scaled(conf["damage"]) / 100, "sound": "reel:strike_3"})])
        F.put_state(folder, "states", name, text)
        F.put_clip(folder, name, 'clip = "%s_n"\nblend_frames = 4' % stem)
        F.put_state(folder, "reactions", held, G.reaction_text({"state": held, "reaction_key": held, "label": "Caught by an attack reversal", "game_move": stem + "_y", "frames": n[1], "next": "down"}))
        F.put_clip(folder, held, 'clip = "%s_y"\nblend_frames = 4' % stem)
        F.add_reaction(folder, held)
        labels.update({name: "Attack reversal (%s)" % level, held: "Caught by an attack reversal"})
    t = fields(open(rel, encoding="utf-8").read(), {"reversals": G.jdump(rows)})
    G.write(rel, events(t, [(PARRYING, dict(NO_BREAK, frames="0, %d" % b))]))
    return labels


PARRYING = "A throw that catches a parry can't be broken"
NO_BREAK = {"clock": "state", "repeat": "true", "gauge_set.armour": 2}


def parry_combos(folder):
    """A combo that starts with a low parry has spent the tornado, but nothing else: its hits lift the opponent like normal juggle hits, not
    like hits after a tornado (AFTER_TORNADO in gen_fe.py). `parried` is the frame of the parry; the first hit of any other combo clears it."""
    old, new = '"when":{"gauge":{"tornado":{"min":1}}}', '"when":{"gauge":{"tornado":{"min":1}},"test":"parried < 0"}'
    done = 0
    for p in glob.glob(os.path.join(folder, "attacks", "*.festate")):
        t = open(p, encoding="utf-8").read()
        m = re.search(r"; New combo: tornado available again\nframes = (.*)", t)
        if m and old in t:
            G.write(p, events(t.replace(old, new), [("New combo without a low parry", {
                "frames": m[1], "clock": "state", "phase": "after_contact", "when": {"landed": True, "test": "combo.hits == 1 && match.frame - parried >= 100"},
                "set.parried": '"-999"'})]))
            done += 1
    if not done:
        raise SystemExit("parry_combos: no attack with the rule after_tornado")


def break_buttons(folder, one=F.LP, two=F.RP):
    """Every fighter breaks throws with its own buttons: these stand for Tekken's 1 and 2 (1+2 = both). They are published as gauges, because a
    thrower can read the opponent's gauges but not its variables. A fighter without them (FightMan) uses the buttons 1 and 2."""
    p = os.path.join(folder, "internal", "rules", "14-gauges.ferules")
    d = json.load(open(p, encoding="utf-8"))
    d["data"].setdefault("gauges", {}).update({k: {"max": 1024, "start": v} for k, v in (("break_one", one), ("break_two", two))})
    G.write(p, json.dumps(d, indent=1))


def throw_notes(folder):
    """What the opponent did when the throw connected. That is only visible just before the contact, so two variables keep the frame:
    ch_at = the opponent's attack had not come out yet (counter hit), hard_at = the opponent was in a power crush move, which publishes it as the gauge `armour`."""
    p = os.path.join(folder, "internal", "rules", "13-functions.ferules")
    d = json.load(open(p, encoding="utf-8"))
    d["data"]["functions"]["throw_notes"] = {"vars": {"ch_at": -99, "hard_at": -99, "lock_at": -99}, "before_contacts": [
        # > 2: the state of being thrown counts from 0 as well and has no active frames
        {"when": {"test": "opponent.move.first_active > 2 && opponent.attack_frame > 0 && opponent.attack_frame <= opponent.move.first_active + 2"}, "set": {"ch_at": "match.frame"}},
        {"when": {"test": "opponent.gauge.armour > 0"}, "set": {"hard_at": "match.frame"}}]}
    G.write(p, json.dumps(d, indent=2))


def armour_gauge(folder):
    p = os.path.join(folder, "internal", "rules", "14-gauges.ferules")
    d = json.load(open(p, encoding="utf-8"))
    d["data"].setdefault("gauges", {})["armour"] = {"max": 2, "start": 0, "per_frame": -1}
    G.write(p, json.dumps(d, indent=1))


def throw_breaks(folder, conf):
    """The opponent's button in the first `frames` frames ends the throw without damage.

    The victim plays a state lent by the thrower and can't act, so the thrower's own state reads the opponent's buttons; that works
    against every fighter. `hit_mid` is the opponent's own reaction. Breaks with 1 or 2 fail when both are pressed, and the reverse.
    """
    mask = ["(opponent.gauge.%s > 0 ? opponent.gauge.%s : %d)" % (k, k, b) for k, b in (("break_one", F.LP), ("break_two", F.RP))]
    one, two = ("bit(opponent.buttons, %s)" % m for m in mask)
    h1, h2 = ("bit(opponent.held_buttons, %s)" % m for m in mask)
    rule = {"1": "(%s && !%s)" % (one, h2), "2": "(%s && !%s)" % (two, h1), "1+2": "((%s || %s) && %s && %s)" % (one, two, h1, h2)}
    # any other button in the window loses the chance; for 1+2 the first of the two is not wrong yet
    pressed = " + ".join("bit(opponent.buttons, %d)" % b for b in (F.LP, F.RP, F.LK, F.RK))
    wrong = {"1": "%s - %s > 0" % (pressed, one), "2": "%s - %s > 0" % (pressed, two)}
    both = "%s - %s - %s > 0" % (pressed, one, two)
    counter, since = conf.get("counter_frames", conf["frames"]), "match.frame - %s <= state_time + 3"
    if conf.get("lock_out") or "counter_frames" in conf:
        throw_notes(folder)
    done = 0
    for state, how in conf["buttons"].items():             # "1", "2", "1+2", several with " or "; {"break": "1+2", "frames": 14} = own time; "to": own state after it, which moves the opponent itself
        how = how if isinstance(how, dict) else {"break": how}
        test = " || ".join(rule[x.strip()] for x in how["break"].split(" or "))
        if not glob.glob(os.path.join(folder, "*", state + ".festate")):
            continue                                        # the dummy has only the throws of 1+3 and 2+4
        n = how.get("frames", conf["frames"])
        if "counter_frames" in conf:
            test = "(%s) && !(%s)" % (test, since % "hard_at")
            if counter < n:
                test += " && (state_time < %d || !(%s))" % (counter, since % "ch_at")
        if conf.get("lock_out"):
            test = "(%s) && match.frame - lock_at > state_time" % test
            p = glob.glob(os.path.join(folder, "*", state + ".festate"))[0]
            text = open(p, encoding="utf-8").read()
            G.write(p, events(text, [("Wrong button: this throw can't be broken any more", {"frames": "1, %d" % n, "clock": "state", "repeat": "true",
                                      "when": {"test": wrong.get(how["break"], both)}, "set.lock_at": '"match.frame"'})]))
        F.edit_commands(folder, state, first=['[Command 0]\ntarget = %s\nstart = %d\nend = %d\nexecute = %d\n%s'
                                              'when = {"test":"%s"}\n\n[Input]\ndirections = 1, 2, 3, 4, 5, 6, 7, 8, 9' % (how.get("to", "tk_throw_broken"), how.get("start", 1), n, how.get("start", 1), "" if "to" in how else "partner_reaction = hit_mid\n", test)])
        done += 1
    if not done:
        return {}
    F.put_state(folder, "states", "tk_throw_broken", G.HEADER_STATE + "; Throw broken by the opponent\n[State tk_throw_broken]\nframes = %d\nnext = idle\n"
                "free = false\npush = true\nfloor_support = true\nmovement_fallback = stay\n\n[Event 1]\nframe = 1\nclock = state\nsound = reel:guard_1\n" % conf["recovery"])
    F.put_clip(folder, "tk_throw_broken", F.clip_block(folder, "hit_mid"))
    return {"tk_throw_broken": "Throw broken"}


def pressed_early(folder, frames, buffer):
    """The crouching moves as cancels of a move that ends in a crouch, pressed up to `buffer` frames early: the engine's own buffer only knows idle's moves."""
    out = []
    for src in ("movement_set_crouch", "movement_set_crouch_end"):
        for b in G.existing_command_blocks(open(os.path.join(folder, "commands", src + ".fecmd"), encoding="utf-8").read()):
            button = re.search(r"(?m)^(buttons|pressed_any) = ", b)
            ways = [set(json.loads("[%s]" % x)) for x in re.findall(r"(?m)^directions = \[?([\d, ]+)\]?", b)]
            if not re.search(r"(?m)^target = p_", b) or not (button or len(ways) > 2) or "released" in b or "hold_frames" in b:
                continue
            # a motion without a button (qcf, qcb) leads into its stance, which takes the button itself
            if src == "movement_set_crouch" and not (ways and ways[-1] <= {1, 2, 3}):
                continue                                                        # only with down held
            first = max(1, frames - buffer) if button else frames              # only on the last frame, or it would beat a button pressed right after the motion
            for key, v in (("start", first), ("end", frames), ("execute", frames)):
                b = re.sub(r"(?m)^%s = .*$" % key, "%s = %d" % (key, v), b, count=1)
            out.append(b)
    return out


def recover_crouching(folder, states, buffer):
    """Moves the game ends in a crouch (transition 0x8002): while rising moves come out right after them, or full crouch ones when down is held."""
    for state in states:
        p = glob.glob(os.path.join(folder, "*", state + ".festate"))[0]
        t = open(p, encoding="utf-8").read()
        n = int(value(t, "frames"))
        G.write(p, fields(t, {"next": "movement_set_crouch_end"}))
        F.edit_commands(folder, state, last=pressed_early(folder, n, buffer) + [F.route("movement_set_crouch", n, n, {"directions": [1, 2, 3]}, {"back_turned": False}, execute=n)])


def twin(folder, state, name, when, text):
    """The move goes on as another version of itself (`text`) on the frame before it hits, if `when` holds. For what the engine can only know once per move."""
    at = int(value(text, "active").split(",")[0])
    text = re.sub(r"(?m)^turn\.entry = .*\n", "", text)             # the move has turned already; turning anew would catch everybody who sidesteps
    F.put_state(folder, "attacks", name, text.replace("[State %s]" % state, "[State %s]" % name))
    F.put_clip(folder, name, re.sub(r"(?m)^(entry_)?blend_\w+ = .*\n?", "", F.clip_block(folder, state)).rstrip() + "\nblend_frames = 0")      # a blend would bring the fist 4 frames late
    F.edit_commands(folder, name, first=G.existing_command_blocks(open(os.path.join(folder, "commands", state + ".fecmd"), encoding="utf-8").read()))
    hand_over = F.route(name, at - 1, at - 1, {"directions": list(range(1, 10))}, when, execute=at - 1)
    F.edit_commands(folder, state, first=[hand_over.replace("\n\n[Input]", "\nentry_frame = %d\n\n[Input]" % at, 1)])


def special_lows(folder, states):
    """Special lows (Wavu level sl; hit level 41f in the game's data): blocked standing and crouching, can be low parried, absorbed by a power crush.

    The engine knows one level per move, so the move is a mid, and its low twin `<state>_low` takes over
    unless the opponent stands: a jump still clears it. That works against every opponent, however he guards."""
    labels = {}
    for state in states:
        rel = os.path.join(folder, "attacks", state + ".festate")
        t = re.sub(r"(?m)^traits\.low_hit = .*\n", "", open(rel, encoding="utf-8").read())
        twin(folder, state, state + "_low", {"not": {"opponent": {"stance": ["standing"]}}}, t)
        G.write(rel, fields(t, {"level": "mid", "guard_reaction": "guard_mid"}))
        labels[state + "_low"] = "Special low against a crouching opponent"
    return labels


def both_heights(folder, states):
    """Attacks that are blocked standing and crouching, for games that have such a level ("any"). As special_lows(), but only a crouching opponent gets the low version."""
    labels = {}
    for state in states:
        text = open(os.path.join(folder, "attacks", state + ".festate"), encoding="utf-8").read()
        commands = os.path.join(folder, "commands", state + ".fecmd")
        if not os.path.exists(commands):
            G.write(commands, G.commands_text(state, [], []))
        twin(folder, state, state + "_low", {"opponent": {"stance": ["crouching"]}},
             re.sub(r"(?m)^guard_reaction = .*", "guard_reaction = guard_low", re.sub(r"(?m)^level = .*", "level = low", text)))
        labels[state + "_low"] = "Same attack against a crouching opponent"
    return labels


def counter_breaks(folder, states):
    """Moves that break a wall on counter hit only. The setting is per move and read before the hit, so a twin takes over while the opponent attacks."""
    labels = {}
    for state in states:
        t = open(os.path.join(folder, "attacks", state + ".festate"), encoding="utf-8").read()
        twin(folder, state, state + "_break", {"test": "opponent.move.first_active > 2 && opponent.attack_frame > 0 && opponent.attack_frame <= opponent.move.first_active"}, fields(t, {"wall_damage": "100"}))
        labels[state + "_break"] = "Counter hit that breaks a wall"
    return labels


TRIP_STANDS = 24                                   # frames on his feet; Paul's d+4,2 lands 21 to 23 frames after the d+4


def trip(folder):
    """The reaction of TRIP_ROUTE: `tk_trip`, then the fall of the engine's own slam_front."""
    head = "[State %s]\nframes = %d\nnext = %s\nfree = false\npush = true\nfloor_support = true\nmovement_fallback = stay\nhurtable = true\n"
    fall = G.TRIP + "_fall"
    F.put_state(folder, "reactions", G.TRIP, G.HEADER_STATE + head % (G.TRIP, TRIP_STANDS, fall))
    F.put_state(folder, "reactions", fall, G.HEADER_STATE + head % (fall, 62, "down"))
    F.put_clip(folder, G.TRIP, F.clip_block(folder, "hit_low"))
    F.put_clip(folder, fall, F.clip_block(folder, "slam_front"))
    for name in (G.TRIP, fall):
        F.add_reaction(folder, name)
    return {G.TRIP: "Tripped", fall: "Tripped, falling"}


def clean_hits(folder, conf, dash_hold=12):
    """Clean hits, a rule of Tekken 8 for every character; which moves have one and what it changes stands in the character's mechanics file (`clean_hits`).

    The move as written is the clean one; from farther away its twin `<state>_far` hits. Per move: `within` (metres), `damage`, and as needed
    `hit` / `counter` (advantage; "clean" = a counter hit does what the clean hit does) with `reaction`; `no_combo`; `test` (one more condition for a clean hit); `heat_dash` (a Heat Dash switches it off);
    `only_clean` (follow-ups that need the clean hit); `fields` (any other field of the state, for instance another launch or no wall splat)."""
    labels = {}
    for state, how in conf.items():
        if state.startswith("_"):
            continue
        t = open(os.path.join(folder, "attacks", state + ".festate"), encoding="utf-8").read()
        new = {"damage": str(G.scaled(how["damage"]))}
        if "hit" in how:                                       # advantage of a hit that leaves the opponent standing
            rest = int(value(t, "frames")) - int(value(t, "active").split(",")[0])
            rules = json.loads(value(t, "combat_rules") or "{}")
            as_clean = how.get("counter") == "clean"           # a counter hit does the same as the clean hit, at any distance
            rules["hit_stun"] = "hit.in_air ? 0 : hit.counter ? %d : %d" % (0 if as_clean else rest + how.get("counter", how["hit"]), rest + how["hit"])
            new.update(combat_rules=G.jdump(rules), reaction=how["reaction"])
            if not as_clean:
                new["counter_reaction"] = how["reaction"]
            rows = json.loads(value(t, "reaction_routes") or "[]")       # the clean hit may lift a standing opponent (TRIP_ROUTE)
            rows = [dict(r, counter=True) if r["slot"].startswith("trip_") else r for r in rows if as_clean or not r["slot"].startswith("trip_")]
            if rows:
                new["reaction_routes"] = G.jdump(rows)
        new.update({k: v if isinstance(v, str) else G.jdump(v) for k, v in how.get("fields", {}).items()})
        far = [{"minimum_distance": how["within"]}]
        if how.get("heat_dash"):
            far.append({"test": "gauge.heat_time > 0 && fwd >= %d" % dash_hold})
        if how.get("test"):
            far.append({"test": "!(%s)" % how["test"]})
        twin(folder, state, state + "_far", far[0] if len(far) == 1 else {"any": far}, fields(t, new))
        gone = set(how.get("only_clean", []))
        if gone:
            F.edit_commands(folder, state + "_far", drop=lambda b: re.search(r"(?m)^target = (\S+)", b)[1] in gone)
        labels[state + "_far"] = "Not a clean hit"
        if how.get("no_combo"):                                # {next move: frame}: it combos from the clean hit only, so the standing opponent may guard again from that frame
            for nxt, frame in how["no_combo"].items():
                q = os.path.join(folder, "attacks", nxt + ".festate")
                G.write(q, events(open(q, encoding="utf-8").read(), [("Not a combo without the clean hit", {
                    "frame": frame, "clock": "state", "when": {"opponent": {"from": ["borrowed:0::" + how["reaction"], "borrowed:1::" + how["reaction"], how["reaction"]]}},
                    "controller": {"type": "TargetState", "target": "opponent", "value": "idle"}})]))
    return labels


def apply(folder, conf):
    armour_gauge(folder)
    armour = {k: v for k, v in conf.get("power_crush", {}).items() if not k.startswith("_")}
    for p in glob.glob(os.path.join(folder, "*", "*.festate")):
        name = os.path.basename(p)[:-8]
        old = t = open(p, encoding="utf-8").read()
        new = {}
        if value(t, "level") == "low":
            new["traits.low_hit"] = "1"
        if value(t, "throw_needs_hit") == "false":              # grabs on range, whatever `targets` says
            new["traits.throw_hit"] = "1"
            opts = json.loads(value(t, "throw_options") or "[]")
            own = any("stance" in o.get("when", {}).get("opponent", {}) for o in opts)             # throws.py: crouching and air throws say themselves whom they catch
            if not own:
                new["targets"] = '["standing"]'
            for o in [] if own else opts:
                o["when"] = dict(o.get("when", {}), opponent=dict(o.get("when", {}).get("opponent", {}), **STANDING))
            new["throw_options"] = json.dumps(opts, separators=(",", ":"))
        if name in armour:
            everything = name in conf.get("heat_rules", {}).get("rage_art", {}).get("moves", [])       # a Rage Art goes through lows and throws too
            new["hit_rules"] = json.dumps([dict({} if everything else {"without_traits": ["low_hit", "throw_hit"]}, frames=armour.pop(name), refuse="state")],
                                          separators=(",", ":"))
        if new:
            t = fields(t, new)
        if "hit_rules" in new:
            span = json.loads(new["hit_rules"])[0]["frames"]
            t = events(t, [("Armour: a throw that catches this can't be broken", {"frames": "%d, %d" % tuple(span), "clock": "state", "repeat": "true",
                                                                             "gauge_set.armour": 2})])
        if t != old:
            open(p, "w", encoding="utf-8", newline="\n").write(t)
    if armour:
        raise ValueError("power_crush: no such state " + ", ".join(armour))
    breaks = conf["throw_breaks"]
    if conf.get("takedown"):
        import tekken_tackle as K
        breaks = dict(breaks, buttons=dict(breaks["buttons"], **K.breaks()))
    labels = throw_breaks(folder, breaks)
    if conf.get("low_parry"):
        labels.update(low_parry(folder, conf["low_parry"]))
        parry_combos(folder)
    if conf.get("attack_reversal"):
        labels.update(attack_reversal(folder, conf["attack_reversal"]))
    labels.update(counter_breaks(folder, conf.get("wall_break", {}).get("on_counter", [])))
    labels.update(clean_hits(folder, conf.get("clean_hits", {}), conf.get("heat_rules", {}).get("dash_hold", 12)))
    recover_crouching(folder, conf.get("recover_crouching", {}).get("moves", []), conf.get("input_buffer", 8))
    labels.update(trip(folder))
    labels.update(special_lows(folder, conf.get("special_lows", {}).get("moves", [])))
    return labels
