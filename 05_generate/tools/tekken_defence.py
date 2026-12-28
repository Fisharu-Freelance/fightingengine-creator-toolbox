"""Defence rules on the built files, for Paul and the dummy: power crush armour, throws that miss a crouching opponent,
throw breaks and Paul's low parry.

Runs over every state file, because the attacker's moves have to carry marks for the defender's rules: `traits.low_hit` on lows and
`traits.throw_hit` on throws. Moves of other fighters (the original FightMan) have no marks, so armour also absorbs their lows.
"""
import glob
import json
import os
import re

import gen_fe as G
import tekken_floor as F

PARRY_FRAMES = 30                                  # recovery after a low parry; the bound can be hit until frame 84
STANDING = {"stance": ["standing"]}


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


def low_parry(folder, frames):
    """d/f catches a low in its first `frames` frames and puts the attacker in the bound, which spends the combo's bound.

    d/f gets its own two crouch states, so plain d still blocks lows; they don't block, because a block would come before the parry.
    """
    rd = lambda rel: open(os.path.join(folder, rel), encoding="utf-8").read()
    ways = (("tk_parry_crouch", "movement_set_crouch_start", "tk_parry_crouch2", 10), ("tk_parry_crouch2", "movement_set_crouch", "movement_set_crouch", frames - 10))
    for name, src, nxt, n in ways:
        t = re.sub(r"(?m)^holds_guard = .*\n", "", rd("states/%s.festate" % src)).replace("[State %s]" % src, "[State %s]" % name)
        F.put_state(folder, "states", name, fields(t, {"frames": str(n), "next": nxt, "loop": "false", "reversals": G.jdump(
            [{"start": 1, "end": n, "target": "tk_low_parry", "victim": "nj_bound", "levels": ["low"]}])}))
        F.put_clip(folder, name, F.clip_block(folder, src))
        F.edit_commands(folder, name, first=[re.sub(r"(?m)^end = (\d+)", lambda m: "end = %d" % min(int(m[1]), n), b)
                                             for b in G.existing_command_blocks(rd("commands/%s.fecmd" % src))])
    F.put_state(folder, "states", "tk_low_parry", G.HEADER_STATE + "; Low parry\n[State tk_low_parry]\nframes = %d\nnext = idle\nfree = false\n" % PARRY_FRAMES
                + "push = true\nfloor_support = true\nmovement_fallback = stay\n\n[Event 1]\nframe = 1\nclock = state\ngauge_set.bound = %d\nset.parried = \"match.frame\"\nset.air_hits = \"0\"\nsound = reel:guard_1\n" % G.BOUND_FRAMES)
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


def parry_combos(folder):
    """A combo that starts with a low parry has spent the bound, but nothing else: its hits lift the opponent like normal juggle hits, not
    like hits after a bound (AFTER_BOUND in gen_fe.py). `parried` is the frame of the parry; the first hit of any other combo clears it."""
    from tekken_heat import events
    old, new = '"when":{"gauge":{"bound":{"min":1}}}', '"when":{"gauge":{"bound":{"min":1}},"test":"parried < 0"}'
    done = 0
    for p in glob.glob(os.path.join(folder, "attacks", "*.festate")):
        t = open(p, encoding="utf-8").read()
        m = re.search(r"; New combo: bound available again\nframes = (.*)", t)
        if m and old in t:
            G.write(p, events(t.replace(old, new), [("New combo without a low parry", {
                "frames": m[1], "clock": "state", "phase": "after_contact", "when": {"landed": True, "test": "combo.hits == 1 && match.frame - parried >= 100"},
                "set.parried": '"-999"'})]))
            done += 1
    if not done:
        raise SystemExit("parry_combos: no attack with the rule after_bound")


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
    from tekken_heat import events
    done = 0
    for state, how in conf["buttons"].items():             # "1", "2", "1+2", several with " or "; {"break": "1+2", "frames": 14} = own time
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
        F.edit_commands(folder, state, first=['[Command 0]\ntarget = tk_throw_broken\nstart = 1\nend = %d\nexecute = 1\npartner_reaction = hit_mid\n'
                                              'when = {"test":"%s"}\n\n[Input]\ndirections = 1, 2, 3, 4, 5, 6, 7, 8, 9' % (n, test)])
        done += 1
    if not done:
        return {}
    F.put_state(folder, "states", "tk_throw_broken", G.HEADER_STATE + "; Throw broken by the opponent\n[State tk_throw_broken]\nframes = %d\nnext = idle\n"
                "free = false\npush = true\nfloor_support = true\nmovement_fallback = stay\n\n[Event 1]\nframe = 1\nclock = state\nsound = reel:guard_1\n" % conf["recovery"])
    F.put_clip(folder, "tk_throw_broken", F.clip_block(folder, "hit_mid"))
    return {"tk_throw_broken": "Throw broken"}


def apply(folder, conf):
    from tekken_heat import events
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
            new["targets"] = '["standing"]'
            opts = json.loads(value(t, "throw_options") or "[]")
            for o in opts:
                o["when"] = dict(o.get("when", {}), opponent=dict(o.get("when", {}).get("opponent", {}), **STANDING))
            new["throw_options"] = json.dumps(opts, separators=(",", ":"))
        if name in armour:
            new["hit_rules"] = json.dumps([{"without_traits": ["low_hit", "throw_hit"], "frames": armour.pop(name), "refuse": "state"}],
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
    labels = throw_breaks(folder, conf["throw_breaks"])
    if conf.get("low_parry"):
        labels.update(low_parry(folder, conf["low_parry"]))
        parry_combos(folder)
    return labels
