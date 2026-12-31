"""First playable version of ANY fighter: your model + a move table, with everything you don't have yet borrowed.

    python build_character.py characters/<name>/recipe.json          -> Projects/<project> (deleted and rebuilt each time)
    python build_character.py characters/<name>/recipe.json --check  only checks the recipe and the move table
    python build_character.py characters/<name>/recipe.json --costume 2   another look as its own project (sheet.costumes)
   python build_character.py characters/<name>/recipe.json --project Alice-test   under another name, while the usual project is open

Needs: the editor's import of the Blender pack (stage 4), clips as JSON (format: _shared/spec_format.md), a move table.
The result has FightMan's movement, reactions and rules on your model. In front of them come the moves of the table. What the table
does not have is borrowed: from Paul if his files are on this computer ("fill": "paul"), else from FightMan ("fill": "fightman").
characters/<name>/borrowed.md lists what is still borrowed after each build: that is the to-do list.

Block "sheet" of the recipe:
  project      name of the project to make                import     name of the editor's import (folder in Projects)
  moves        the move table (.csv)                      clips      folders or files with clip JSON
  skeleton     skeleton JSON the clips belong to          root_scale centimetres of the clips -> metres (default 0.01 x model scale)
  health       full health in the game (damage is scaled) movement   {engine state: [clip, frames]}, e.g. "movement_set_walk_forward"
  fill         "paul" or "fightman"
  buttons      optional: the game's own button names for the table, {"P": "1", "K": "3"} = P is written instead of 1
  throw_break  optional: which of its buttons break Tekken throws, {"1": "P", "2": "K"} = P counts as 1, K as 2, both as 1+2 (default 1 and 2)
  system       optional: another game's rules (example: games/bloody_roar_extreme/tools/bre_system.py). It reads its own tables from the
               character's folder and replaces moves, fill and most of the borrowed parts
  chains       optional: attacks that go into others once they touched the opponent, hit or guarded: [{"from": ["1", "2", "3"], "up": true},
               {"from": ["1", "2"], "to": ["d,df,f+1"], "jump": true}]; up = into every later one of the list, jump = up jumps out, "air": true = air moves
  looks        optional: {"burger": {glb, spin (degrees a frame), scale, moves: ["d,df,f+3"]}} = the model of a thrown thing
  motions      optional: own poses for being hit, falling, getting up, jumping, winning, see motions.py
  voice        optional: the fighter's own voice and move sounds, see voices.py
  chain_push   optional: {"paths": ["d,db,b"], "speed": 0.012} = hits of these strings that go on push the opponent only so much, so the next one still reaches
  guard_cancel optional: {"specials": true, "moves": ["f+2"], "delay": 4} = attacks that come out of guard stun, `delay` frames later
  power, supers  optional: a power gauge and what the moves cost, see supers.py
  throws       optional: the fighter's own throws, see throws.py
  bombs        optional: {"d,db,b+2": {rest, wait, radius, damage, touch}} = the thrown thing stops after `rest` frames, goes off `wait` frames later
               with `damage` in `radius` metres; `touch` = damage on the way down. Only one at a time
  limits       optional: {"d,df,f+1": 2} = lands twice per combo, the third one knocks down for good (combo_limit.py)
  held         optional: {"fry": {glb, bone, turn, shift, clips: {clip: [first, last frame]}}} = a thing in the hand, seen only then (held.py)
  chain        optional: {bone, elbow, attacks: {clip: [first, last, angle, metres]}} = a chain in the hand (chain_weapon.py)
  forms        optional, with "system": {form: {import, clips, skeleton, movement}} = other bodies of the same fighter (merge_form.py)
  costumes     optional: {"2": {project, name, import, skeleton, forms: {form: {import, skeleton}}}} = other models, same moves
  (damage size    comes from the Fisharu Fairness System: _shared/fairness/README.md)

Move table, one row per move (example: characters/_template/moves.csv):
  input    buttons 1 2 3 4 = left punch, right punch, left kick, right kick; directions u d f b (df = down-forward);
           steps with commas: d,df,f+2
  after    empty, or the input of the move it follows (a string: input 2, after 1)
  cancel   strings only: frame of the first move at which this one may start
  name, clip, frames (whole length), start, end (first and last frame that hits), level (high mid low unblockable), damage
  bone     what hits; from_bone (optional) makes it a line from there, e.g. R_LowerArm -> R_Hand; radius in metres (default 0.13)
  after        for strings: the input before it; for the third and later ones all of them: "1 > 1", then "1 > 1 > 2"
  auto         as input: goes on by itself out of `after` in frame `cancel`; "auto hit" = only if `after` hit the opponent
  level none   an attack that does not hit (a stance, the start of a string)
  rules        optional: ground, line (straight, no turning), air (only in a jump; keeps its flight, ends on the floor)
  boxes        optional, instead of bone: hit areas in front of the body, as 2D games have them: "8-9:20:0.74 1.11 1.13 1.89 | 10-12:25:0.5 0 1.1 1.4"
               = frames:damage:forward up forward up in metres (two corners), several hits with |, several boxes of one hit with +
  flight       optional: how the hit throws the opponent, "up away | up away" in metres a second: standing | in the air, - = as usual; up below 0 = down to the floor
               several hits: "... @ 40-42 ; ..." = this flight only for hits in these frames
  leap         optional, with rules = air: his own flight in this attack, "up forward gravity", metres a second; empty = the jump goes on
  safe         optional: frames in which nothing hits him, "1-4"
  shot         optional: a thrown thing (shots.py)
  reaction, counter, air   names from the reaction table; empty = hit_high / hit_mid / hit_low by level, air_hit
"""
import csv
import importlib.util
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_fe as G             # noqa: E402
import build_paths as R        # noqa: E402
import rules_2d                 # noqa: E402
import shots                    # noqa: E402
import supers                   # noqa: E402

MARK = "built-by-build_character.txt"
PAD = {"d": 2, "u": 8, "f": 6, "b": 4, "df": 3, "db": 1, "uf": 9, "ub": 7, "n": 5}
BUTTON = {"1": 64, "2": 32, "3": 16, "4": 128}
ALIAS = {}                     # the game's own button names, from the recipe
BY_LEVEL = {"high": "hit_high", "mid": "hit_mid", "low": "hit_low", "unblockable": "far_fly"}
GUARD = {"high": "guard_high", "mid": "guard_mid", "low": "guard_low"}
SIDESTEPS = {"sidestep_left": ("sSTEP_01L", 41), "sidestep_right": ("sSTEP_01R", 41)}       # FightMan's own only fit his model


def full(p):
    return p if os.path.isabs(p) else os.path.join(R.PIPE, p)


def parse_input(text):
    """'df+2' -> {directions, buttons}; 'd,df,f+2' -> {window, steps}"""
    steps = []
    for part in text.replace(" ", "").split(","):
        d, b = [], 0
        for x in part.split("+"):
            x = ALIAS.get(x, x)
            if x in BUTTON:
                b |= BUTTON[x]
            elif x in PAD:
                d = [PAD[x]]
            else:
                raise ValueError("input %r: %r is not a direction (u d f b df db uf ub n) or a button (%s)" % (text, x, " ".join(["1 2 3 4"] + list(ALIAS))))
        steps.append(dict({"directions": d}, **({"buttons": b} if b else {})))
    if not steps[-1].get("buttons"):
        raise ValueError("input %r has no button" % text)
    if len(steps) == 1:
        return {k: v for k, v in steps[0].items() if v}
    return {"window": 8 * len(steps), "steps": steps}


def read_moves(path, clips, bones):
    """The table as spec states; collects every problem instead of stopping at the first."""
    moves, bad = [], []
    with open(path, encoding="utf-8-sig", newline="") as f:
        head = f.readline()
        f.seek(0)
        rows = list(csv.DictReader(f, delimiter=";" if head.count(";") > head.count(",") else ","))
    for n, row in enumerate(rows, 2):
        row = {(k or "").strip(): (v or "").strip() for k, v in row.items() if not isinstance(v, list)}
        if not row.get("input") or row["input"].startswith("#"):
            continue
        say = lambda t: bad.append("line %d (%s): %s" % (n, row["input"], t))
        try:
            inp = parse_input(row["input"]) if not row["input"].startswith("auto") else {}
        except ValueError as e:
            say(str(e))
            continue
        num = {}
        for k in ("frames", "start", "end", "damage", "cancel", "radius"):
            v = row.get(k, "").replace(",", ".")
            try:
                num[k] = float(v) if v else None
            except ValueError:
                say("%s is not a number: %r" % (k, v))
                num[k] = None
        clip = row.get("clip", "")
        if clip not in clips:
            say("no clip named %r in the clip folders" % clip)
            continue
        length = int(num["frames"] or clips[clip]["frames"])
        for k in ("start", "end", "damage") if row.get("level", "").lower() != "none" else ():
            if num[k] is None:
                say("%s is empty" % k)
        a, b = int(num["start"] or 1), int(num["end"] or num["start"] or 1)
        if not 1 <= a <= b <= length:
            say("start %d, end %d do not fit into %d frames" % (a, b, length))
        level = row.get("level", "").lower() or "mid"
        rules = {"rules": row.get("rules", "").lower(), "level": level if level in ("any", "overhead") else "", "freeze": row.get("freeze", "")}
        rules = {k: v for k, v in rules.items() if v}
        idle, level = level == "none", "mid" if level in ("any", "overhead", "none") else level      # none = a move that does not hit
        if row["input"].startswith("auto") and not (row.get("after") and num["cancel"]):
            say("auto needs `after` and `cancel` (the frame in which it takes over)")
        if rules.get("rules", "ground") not in rules_2d.RULES:
            say("rules %r: use %s, or leave it empty" % (rules["rules"], ", ".join(rules_2d.RULES)))
        try:
            rules.get("freeze") and rules_2d.freeze(rules["freeze"])
        except ValueError as e:
            say(str(e))
        try:
            shot = row.get("shot") and shots.parse(row["shot"])
        except ValueError as e:
            say(str(e))
            shot = None
        try:
            area = row.get("boxes") and parse_boxes(row["boxes"])
            flight = row.get("flight") and parse_flight(row["flight"])
            leap = row.get("leap") and parse_leap(row["leap"])
            safe = row.get("safe") and [int(x) for x in (row["safe"] + "-" + row["safe"]).split("-")[:2]]
        except ValueError as e:
            say(str(e))
            area = flight = leap = safe = None
        if level not in BY_LEVEL:
            say("level %r: use high, mid, low, unblockable, any, overhead or none" % level)
            continue
        bone, frm = row.get("bone", ""), row.get("from_bone", "")
        for x in ([] if (area or idle) and not bone else [bone]) + ([frm] if frm else []):
            if x not in bones:
                say("the model has no bone %r" % x)
        air = rules.get("rules") == "air"
        state = ("m_air_" if air else "m_") + re.sub(r"[^a-z0-9]+", "_", ((row["after"] + "_" if row.get("after") else "") + row["input"]).lower()).strip("_")
        moves.append({"state": state, "game_move": clip, "label": row.get("name") or row["input"], "clip": clip, "frames": length, "next": "idle",
                      "hits": [{"active": [a, b], "segments": [{"name": "seg1", "bone": frm or bone, "end_bone": bone, "radius": num["radius"] or 0.13}]}],
                      "damage": num["damage"] or 0, "level": level, "reaction": row.get("reaction") or BY_LEVEL[level],
                      "counter_reaction": row.get("counter") or row.get("reaction") or BY_LEVEL[level], "air_reaction": row.get("air") or "air_hit",
                      "guard_reaction": GUARD.get(level, "guard_mid"), "combo_rules": False, "commands": [], "homing": False,
                      "_input": row["input"], "_after": row.get("after", ""), "_inp": inp, "_cancel": int(num["cancel"] or 0), "_rules": rules, "_shot": shot, "_air": air, "_boxes": area, "_flight": flight, "_leap": leap, "_safe": safe,
                      "_idle": idle, "_path": (row["after"] + " > " if row.get("after") else "") + row["input"]})
    names = {}
    for m in moves:
        if m["state"] in names:
            bad.append("input %s (after %s) is in the table twice" % (m["_input"], m["_after"] or "-"))
        names[m["state"]] = m
    for m in moves:
        if m["_after"] and not any(x["_path"] == m["_after"] and x["_air"] == m["_air"] for x in moves):
            bad.append("%s after %s: there is no move %s" % (m["_input"], m["_after"], m["_after"]))
    for m in moves:                                             # goes on by itself
        if m["_input"] == "auto":
            for x in moves:
                if x["_path"] == m["_after"] and x["_air"] == m["_air"]:
                    x["frames"], x["next"] = m["_cancel"], m["state"]
                    x["hits"][0]["active"] = [min(v, m["_cancel"]) for v in x["hits"][0]["active"]]
    return moves, bad


def order(inp):
    """Checked first: motions, then two buttons, then with a direction."""
    if "steps" in inp:
        return (0, -len(inp["steps"]))
    return (1, -bin(inp["buttons"]).count("1"), 0 if inp.get("directions") else 1)


def blocks(moves, end, frm=None):
    either = lambda m, b: re.sub(r'(?m)^when = \{"back_turned":false\}\n', "", b).replace('"back_turned":false,', "") if m.get("_air") else b       # over the opponent's head: a cross-up
    return [either(m, G.command_block(0, {"target": m["state"], "start": 1, "end": end, "execute": min(end, m["_cancel"] or 1) if frm else 1, "input": m["_inp"],
                                "when": supers.need(m, {"maximum_distance": m["_near"][0], "opponent": {"stance": m["_near"][1]}} if m.get("_near") else {})}))
            for m in sorted(moves, key=lambda m: order(m["_inp"])[:2] + (0 if m.get("_near") else 1,) + order(m["_inp"])[2:])]        # a throw at arm's length before the blow on the same buttons


LOW = {"low_kick16": 128, "lk_low": 16}
AIR = {"free": "false", "push": "false", "floor_support": "false", "movement_fallback": "stay", "stance": "airborne", "airborne.landing": "movement_set_jump_land"}


def parse_flight(text):
    """"7.7 1.3 | 3.4 1.6" -> [(None, (up, away) of a standing opponent, (up, away) in the air)], metres a second; - = nothing special.
    "7.7 1.3 @ 4-6 ; 9 0 | 5 1 @ 20-24" = one for each hit, by the frames in which it lands"""
    out = []
    for piece in text.split(";"):
        body, _, span = piece.partition("@")
        try:
            frames = [int(x) for x in (span.strip() + "-" + span.strip()).split("-")[:2]] if span.strip() else None
            pair = []
            for part in (body.split("|") + ["-"])[:2]:
                v = part.split()
                pair.append((float(v[0]), float(v[1])) if v and v != ["-"] else None)
        except (ValueError, IndexError):
            raise ValueError('flight %r: write "up away | up away", metres a second, first standing, then in the air; - = as usual' % text)
        out.append((frames, *pair))
    return out


def parse_leap(text):
    """"6.0 0.5 23" -> the attacker's own flight from the first frame of an air attack: up, forward (metres a second), gravity (metres a second, squared)"""
    try:
        up, ahead, fall = [float(x) for x in text.split()]
    except ValueError:
        raise ValueError("leap %r: write three numbers: up forward gravity, for example 6.0 0.5 23" % text)
    return {"airborne.vertical_on_entry": "%.5g" % (up / 60), "airborne.horizontal_on_entry": "%.5g" % (ahead / 60), "airborne.gravity_on_entry": "%.5g" % (-fall / 3600)}


def put_flight(text, flight, gravity):
    """How far the hit throws the opponent, as rows of reaction_routes. Down (up < 0) = hammered to the floor."""
    rows = []
    for n, (frames, ground, air) in enumerate(flight):
        for posture, v in (("stand", ground), ("crouch", ground), ("air", air or ground)):
            if not v:
                continue
            what = "air_hit_spike" if v[0] < 0 and posture == "air" else "air_hit" if posture == "air" else "launch"
            only = {"when": {"test": "frame >= %d && frame <= %d" % (frames[0] - 1, frames[1])}} if frames else {}
            rows.append({"slot": "flight_%s%s" % (posture, n or ""), **only, "posture": posture, "guarded": False, "reaction": what, "override_air": True, "vertical": v[0], "horizontal": v[1], "gravity": gravity})
    old = re.search(r"(?m)^reaction_routes = (.*)$", text)
    if old:
        return text.replace(old.group(0), "reaction_routes = " + G.jdump(json.loads(old.group(1)) + rows), 1)
    return re.sub(r"(?m)^(active = .*)$", lambda x: x.group(1) + "\nreaction_routes = " + G.jdump(rows), text, count=1)


def parse_boxes(text):
    """"8-9:20:0.74 1.11 1.13 1.90 | 10-12:25:0.5 0 1.1 1.4" -> [(first, last, damage, [[f1, u1, f2, u2], ...])]; several boxes of one hit with +"""
    out = []
    for part in text.split("|"):
        try:
            span, damage, rest = part.split(":")
            a, b = (span + "-" + span).split("-")[:2]
            areas = [[float(v) for v in x.split()] for x in rest.split("+")]
            if any(len(x) != 4 for x in areas) or int(a) > int(b):
                raise ValueError
            out.append((int(a), int(b), float(damage), areas))
        except ValueError:
            raise ValueError("boxes %r: write frames:damage:forward up forward up, for example 8-9:20:0.7 1.1 1.1 1.9" % part.strip())
    return out


def put_boxes(text, hits, root, damage):
    """Hit areas in front of the body instead of on a hand or foot. A box becomes a rounded bar along its longer side."""
    text = re.sub(r"(?m)^(hitboxes|damage) = .*\n", "", text)
    text = re.sub(r"(?m)^active = .*", "active = %d, %d" % (hits[0][0], max(h[1] for h in hits)), text, count=1)
    L = [text.rstrip()]
    head, events = L[0].split("\n[Event 1]", 1) if "\n[Event 1]" in L[0] else (L[0], "")
    L = [head.rstrip()]
    for n, (a, b, d, areas) in enumerate(hits, 1):
        L.append("\n[Hit %d]\nactive = %d, %d\ndamage = %d" % (n, a, b, max(1, damage(d))))
        for i, (f1, u1, f2, u2) in enumerate(areas, 1):
            f1, f2, u1, u2 = min(f1, f2), max(f1, f2), min(u1, u2), max(u1, u2)
            rad = min(f2 - f1, u2 - u1) / 2
            L.append("\n[Segment %d]\nname = b%d_%d\nbone = %s\nend_bone = %s\na = [0, %.3f, %.3f]\nb = [0, %.3f, %.3f]\nradius = %.3f" % (i, n, i, root, root, u1 + rad, f1 + rad, u2 - rad, f2 - rad, rad))
    return "\n".join(L) + ("\n\n[Event 1]" + events if events else "") + "\n"


def one_out(when, state):
    """The same condition, and none of this move's thrown things is out"""
    test = "projectile.count.%s == 0" % state
    return dict(when, test="(%s) && %s" % (when["test"], test) if when.get("test") else test)


def chain(out, moves, chains):
    """"chains" in the recipe: [{"from": [inputs], "to": [inputs], "air": false, "jump": false}]: each move of `from` goes into each of `to` once it touched
    the opponent, hit or guarded. "up": true instead of `to` lists: only into later ones of `from`. "jump": true: up jumps out of it."""
    import tekken_floor as F
    for c in sorted(chains, key=lambda c: not any("," in x for x in c.get("to", []))):     # motions first, else the button alone takes them
        air = bool(c.get("air"))
        find = {m["_input"]: m for m in moves if not m["_after"] and m["_air"] == air}
        gone = [x for x in c["from"] + c.get("to", []) if x not in find]
        if gone:
            raise SystemExit("chains: no %s move with input %s" % ("air" if air else "ground", ", ".join(gone)))
        for i, a in enumerate(c["from"]):
            m, to = find[a], [find[x] for x in c.get("to", []) + (c["from"][i + 1:] if c.get("up") else []) if x != a]
            t, end = m["hits"][0]["active"][0] + 1, m["frames"]
            touch = {"test": "contact.landed || contact.blocked"}
            touch["back_turned"] = False
            rows = [re.sub(r"(?m)^execute = .*", "execute = %d\nwhen = %s" % (t, G.jdump(supers.need(x, touch))), re.sub(r"(?m)^when = .*\n", "", blocks([x], end)[0]), count=1)
                    for x in sorted(to, key=lambda x: order(x["_inp"]))]
            if c.get("jump"):
                rows.append(F.route("movement_set_jump", 1, end, {"step": {"directions": [7, 8, 9]}}, touch, t))
            F.edit_commands(out, m["state"], last=rows)


def covers(own, dirs, mask):
    """An own move takes this input away from a borrowed one."""
    return any("steps" not in i and i["buttons"] == mask and (not i.get("directions") or (dirs and set(dirs) <= set(i["directions"]))) for i in own)


def borrowed(folder, own):
    """What still comes from somebody else, read back from the built idle commands."""
    text = open(os.path.join(folder, "commands", "idle.fecmd"), encoding="utf-8").read()
    lab = json.load(open(os.path.join(folder, "internal", "character.festate"), encoding="utf-8"))["data"]["moves"]
    out = {}
    for b in G.existing_command_blocks(text):
        t = G.block_target(b)
        if t.startswith("m_") or t.startswith("movement") or not re.search(r"(?m)^(buttons|pressed_any) = \d+", b):
            continue
        mask = int(re.search(r"(?m)^(?:buttons|pressed_any) = (\d+)", b).group(1))
        d = re.search(r"(?m)^directions = \[([^\]]*)\]", b)
        dirs = [int(x) for x in d.group(1).split(",") if x.strip()] if d else []
        if mask & ~240 or covers(own, dirs, mask):
            continue
        pad = {v: k for k, v in PAD.items()}
        name = "+".join(["/".join(pad[x] for x in dirs)] * bool(dirs) + [k for k, v in BUTTON.items() if mask & v])
        out.setdefault(t, [lab.get(t, {}).get("_label", t), []])[1].append(name)
    return out


def fit_commands(out, movement):
    """Borrowed commands reach to the end of the borrowed clip. Our own clip is shorter (commands past the end) or longer
    (buttons dead near the end): let them reach to the end of ours. The move list repeats start, end and execute."""
    lp = os.path.join(out, "internal", "rules", "00-_command_list.ferules")
    listing = json.load(open(lp, encoding="utf-8"))
    idle = G.state_frames(R.FIGHTMAN, "idle")
    for s in movement:
        p, old, new = os.path.join(out, "commands", s + ".fecmd"), G.state_frames(R.FIGHTMAN, s), G.state_frames(out, s)
        if not (os.path.exists(p) and old and new) or old == new:
            continue

        def fit(key, n):
            return new if key == "end" and n in (old, idle) else min(new, n)
        text = open(p, encoding="utf-8").read()
        text = re.sub(r"(?m)^(start|end|execute) = (\d+)", lambda m: "%s = %d" % (m.group(1), fit(m.group(1), int(m.group(2)))), text)
        open(p, "w", encoding="utf-8", newline="\n").write(text)
        for e in listing["data"]["_command_list"]:
            if e["from"] == s:
                e["match"].update({k: fit(k, e["match"][k]) for k in ("start", "end", "execute") if k in e["match"]})
    json.dump(listing, open(lp, "w", encoding="utf-8", newline="\n"), indent=1)


def root_of(out):
    return re.search(r"(?m)^root_bone\s*=\s*(\S+)", open(os.path.join(out, "character.fedef"), encoding="utf-8").read()).group(1)


def load_recipe(path):
    recipe = json.load(open(full(path), encoding="utf-8"))
    if "sheet" not in recipe:
        raise SystemExit("%s has no block \"sheet\"; copy it from characters/_template/recipe.json" % path)
    return recipe, recipe["sheet"]


def find_clips(paths):
    clips = {}
    for p in paths:
        p = full(p)
        if not os.path.exists(p):
            raise SystemExit("clip folder not found: " + p)
        for f in [os.path.join(p, x) for x in sorted(os.listdir(p)) if x.endswith(".json")] if os.path.isdir(p) else [p]:
            c = json.load(open(f))
            if isinstance(c, dict) and "tracks" in c and "name" in c:
                clips[c["name"]] = c
    return clips


def publish_breaks(out, sheet):
    """Which buttons of this fighter count as 1 and 2 when it breaks a Tekken throw (tekken_defence.py)."""
    import tekken_defence as T
    b, names = sheet.get("throw_break", {}), sheet.get("buttons", {})
    T.break_buttons(out, *({"1": 64, "2": 32, "3": 16, "4": 128}[names.get(x, x)] for x in (b.get("1", "1"), b.get("2", "2"))))


def main(path, check=False, costume=None, project=None):
    recipe, sheet = load_recipe(path)
    if costume:                                                 # same fighter, other models
        look = sheet.get("costumes", {}).get(costume) or sys.exit("no costume %r in the recipe" % costume)
        forms = {k: dict(v, **look.get("forms", {}).get(k, {})) for k, v in sheet.get("forms", {}).items()}
        sheet = dict(sheet, **dict(look, forms=forms))
        recipe["name"] = look.get("name", sheet["project"])
    if project:                                                 # a copy next to the one that is being tested
        sheet = dict(sheet, project=project)
        recipe["name"] = project
    fair = R._load("fairness", os.path.join(R.PIPE, "_shared", "fairness", "fairness.py"))
    rules = fair.fighter(recipe["game"], os.path.basename(os.path.dirname(full(path))))
    sheet = dict(sheet, vs_other_games=rules["vs_other_games"])
    imported = os.path.join(R.FE, "Projects", sheet["import"])
    out = os.path.join(R.FE, "Projects", sheet["project"])
    if not os.path.exists(os.path.join(imported, "import-report.json")):
        raise SystemExit("no editor import at %s (File > New Character Sheet in the editor makes it; stage 4)" % imported)
    if os.path.exists(out) and not os.path.exists(os.path.join(out, MARK)):
        raise SystemExit("%s exists and was not made by this tool. Choose another \"project\" in the recipe." % out)
    clips = find_clips(sheet["clips"])
    bones = {b["name"] for b in json.load(open(full(sheet["skeleton"])))}
    ALIAS.clear()
    ALIAS.update(sheet.get("buttons", {}))
    wrong = [k for k, v in ALIAS.items() if v not in BUTTON or k in PAD or k in BUTTON]
    if wrong:
        raise SystemExit("sheet.buttons: %s must be a new name for one of 1 2 3 4" % ", ".join(wrong))
    system = None
    if sheet.get("system"):
        sys.path.insert(0, os.path.dirname(full(sheet["system"])))
        system = R._load("system", full(sheet["system"]))
    moves, bad = ([], []) if system else read_moves(full(sheet["moves"]), clips, bones)
    movement = sheet.get("movement", {})
    bad += ["movement %s: no clip named %r" % (k, v[0]) for k, v in movement.items() if v[0] not in clips]
    print("%d clips, %d moves in the table" % (len(clips), len(moves)))
    if not bad:
        supers.price(moves, sheet.get("supers", {}))
    if bad:
        raise SystemExit("Correct these first, nothing was built:\n  " + "\n  ".join(bad))
    if check:
        print("recipe and table are fine")
        return 0

    fill = sheet.get("fill", "paul")
    import build_dummy as D
    import fit_body as B
    import tekken_floor as F
    if fill == "paul":
        have = F.clip_files(os.path.join(R.PIPE, "02_normalize"))
        gone = [c for c in F.wakeup_clips() + [c for c, _ in SIDESTEPS.values()] if c not in have]
        if gone or not os.path.isdir(R.IMPORTED):
            print("Paul's files are not complete on this computer, borrowing from FightMan instead. Missing:", ", ".join(gone[:5]) or R.IMPORTED)
            fill = "fightman"
    asm = R._load("assemble_project", os.path.join(HERE, "assemble_project.py"))
    asm.REBIND = {k: (v[0], v[1] if len(v) > 1 else None) for k, v in movement.items()}
    asm.CUTOUT = re.compile(recipe.get("cutout", r"_(har|fah)_|eyelash|eyebrow|bandage"))
    if system:                                                  # none of FightMan's attacks stay
        asm.DROP_STATES = set(asm.DROP_STATES) | {f[:-8] for f in os.listdir(os.path.join(R.FIGHTMAN, "attacks")) if f.endswith(".festate")}
    if os.path.exists(out):
        shutil.rmtree(out)
    asm.main(R.FIGHTMAN, imported, out)
    fair.apply(out, rules)
    open(os.path.join(out, MARK), "w").write("Rebuilt by 05_generate/tools/build_character.py; do not edit by hand.\n")
    cj = os.path.join(out, "character.json")
    d = json.load(open(cj, encoding="utf-8"))
    d.update(id=sheet["project"], name=recipe.get("name", sheet["project"]))
    json.dump(d, open(cj, "w", encoding="utf-8"), indent=2)

    A = R._load("add_clips", os.path.join(HERE, "add_clips.py"))
    if sheet.get("root_scale"):
        A.ROOT_SCALE = sheet["root_scale"]
    used = {m["clip"] for m in moves} | {v[0] for v in movement.values()}
    A.add(out, full(sheet["skeleton"]), [clips[c] for c in sorted(used)])

    if system:                                                  # another game's rules instead of the borrowed moves
        made = system.build(out, sheet, os.path.dirname(full(path)), clips, rules["points"])
        need = set(made.used)
        for form, f in sheet.get("forms", {}).items():          # the same steps with the other model, then both in one folder
            tmp, own = out + "-" + form, find_clips(f["clips"])
            if os.path.exists(tmp):
                if not os.path.exists(os.path.join(tmp, MARK)):
                    raise SystemExit("%s exists and was not made by this tool." % tmp)
                shutil.rmtree(tmp)
            asm.REBIND = {k: (v[0], v[1] if len(v) > 1 else None) for k, v in f.get("movement", {}).items()}
            asm.main(R.FIGHTMAN, os.path.join(R.FE, "Projects", f["import"]), tmp)
            open(os.path.join(tmp, MARK), "w").write("Made and deleted by 05_generate/tools/build_character.py.\n")
            second = system.build(tmp, dict(sheet, **f), os.path.dirname(full(path)), own, rules["points"], True, clips)
            A.add(tmp, full(f["skeleton"]), [own[c] for c in sorted(second.used | {v[0] for v in f.get("movement", {}).values()}) if c in own and "victim" not in c])
            B.fit(tmp, R.FIGHTMAN, root_of(tmp))
            need |= set(system.join(second, out, tmp, form))
            shutil.rmtree(tmp)
        A.add(out, full(sheet["skeleton"]), [clips[c] for c in sorted(need)])
        if sheet.get("forms"):
            import merge_form
            merge_form.even(out, sheet["forms"])
        B.fit(out, R.FIGHTMAN, root_of(out))
        for b, _, files in os.walk(out):
            for f in files:
                if f.endswith(".bak"):
                    os.remove(os.path.join(b, f))
        import anti_air
        F.set_labels(out, rules_2d.apply(out, sheet.get("rules_2d")))
        F.set_labels(out, anti_air.apply(out, sheet.get("anti_air"), sheet.get("jumps_2d")))
        G.jump_crush(out)
        if hasattr(system, "last"):
            system.last(out, made)
        publish_breaks(out, sheet)
        n = len(G.lint(out))
        print("built", out, "| own states:", len(made.put), "| errors:", n)
        return n

    # own moves
    scale, G.DAMAGE_SCALE = G.DAMAGE_SCALE, rules["points"]
    for m in moves:
        text = G.state_text(m).replace("  (Tekken 8: %s)" % m["game_move"], "  (clip %s)" % m["clip"])
        if m["_shot"]:
            part = m["hits"][0]["segments"][0]
            text = shots.put(text, m["state"], m["hits"][0]["active"][0], part["end_bone"], part["radius"], m["_shot"], root_of(out))
        if m["_idle"]:
            text = shots.quiet(text)
        F.put_state(out, "attacks", m["state"], text)
        F.put_clip(out, m["state"], 'clip = "%s"\nblend_frames = %d' % (m["clip"], sheet.get("blend_frames", 4)))
        if m["_flight"] and not m["_shot"]:
            p = os.path.join(out, "attacks", m["state"] + ".festate")
            G.write(p, put_flight(open(p, encoding="utf-8").read(), m["_flight"], sheet.get("flight_gravity", 23)))
        b = sheet.get("bombs", {}).get(m["_input"]) if m["_shot"] else None
        if b:                                                   # lies on the floor and goes off later; one at a time
            p = os.path.join(out, "attacks", m["state"] + ".festate")
            G.write(p, shots.bomb(open(p, encoding="utf-8").read(), b["rest"], b["wait"], b["radius"], G.scaled(b["damage"]), b.get("reaction", ""), G.scaled(b.get("touch", 0))))
    grabs, grab_labels = [], {}
    if sheet.get("throws"):
        import throws
        grabs, more, grab_labels = throws.build(out, sheet, clips, parse_input, AIR)
        A.add(out, full(sheet["skeleton"]), more)
    if sheet.get("power"):
        supers.apply(out, sheet["power"], moves + list({m["state"]: m for m in grabs}.values()))
    G.DAMAGE_SCALE = scale
    F.add_colliders(out, [m for m in moves if not m["_shot"] and not m["_boxes"] and not m["_idle"]])
    if sheet.get("air_jump"):
        shots.air_jump(out)
    flying = [m for m in moves if m["_air"]]
    for m in flying:                                            # keeps the jump's flight; after its last frame he falls, on the floor he lands
        p = os.path.join(out, "attacks", m["state"] + ".festate")
        text = re.sub(r"(?m)^next = .*", "next = movement_set_jump_fall", open(p, encoding="utf-8").read(), count=1)
        text = re.sub(r"(?m)^(%s) = .*\n" % "|".join(re.escape(k) for k in AIR), "", text)
        G.write(p, re.sub(r"(?m)^(next = .*)$", lambda k: k.group(1) + "".join("\n%s = %s" % x for x in dict(AIR, **(m["_leap"] or {})).items()), text, count=1))
    for m in moves:
        if m["_safe"]:                                          # nothing hits him in these frames
            p = os.path.join(out, "attacks", m["state"] + ".festate")
            text = open(p, encoding="utf-8").read()
            old = re.search(r"(?m)^body_marks = (.*)\n", text)
            marks = (json.loads(old.group(1)) if old else []) + [{"frames": m["_safe"], "invincible": True}]
            text = text.replace(old.group(0), "", 1) if old else text
            G.write(p, re.sub(r"(?m)^(next = .*)$", lambda k: k.group(1) + "\nbody_marks = " + G.jdump(marks), text, count=1))
    up = [m for m in flying if not m["_after"]] + [m for m in grabs if m["_air"]]
    for s in shots.AIR + tuple(shots.second(x) for x in shots.AIR) * bool(sheet.get("air_jump")) if up else ():
        F.edit_commands(out, s, first=blocks(up, G.state_frames(out, s) or 27))
    starters = [m for m in moves if not m["_after"] and not m["_air"]] + [m for m in grabs if not m["_air"]]

    def own(cmd_file):
        n = G.state_frames(out, cmd_file) or 129
        return blocks(starters, n)
    if fill == "paul":
        steps = {k: v for k, v in SIDESTEPS.items() if k not in movement}
        D.add_basics(out, [c for c, _ in steps.values()], own)
        for s, (clip, n) in steps.items():
            F.put_clip(out, s, 'motion_library = %s\nclip = "%s"\nblend_frames = 4' % (D.LIB, clip))
    else:
        for f in sorted(x for x in os.listdir(os.path.join(out, "commands")) if x.endswith(".fecmd")):
            text = open(os.path.join(out, "commands", f), encoding="utf-8").read()
            new = [r for b in G.existing_command_blocks(text) for r in D.standing_routes(b)]
            if new:                                             # FightMan's basics on the same four buttons, without Paul's moves
                F.edit_commands(out, f[:-6], first=own(f[:-6]) + [r for r in new if not G.block_target(r).startswith("p_")])
        low = [F.route("low_kick16", 1, 89, F.one(128, [1, 2, 3])), F.route("lk_low", 1, 89, F.one(16, [1, 2, 3]))]
        F.edit_commands(out, "movement_set_crouch", first=own("movement_set_crouch") + low)
        for s in SIDESTEPS:                                     # no clip of our own: the idle pose while the state moves the body
            if s not in movement:
                F.put_clip(out, s, F.clip_block(out, "idle"))
    for f in ["movement_set_crouch.fecmd"] if fill == "paul" else ():     # Paul's low kicks give way to own rows with the same input
        F.edit_commands(out, f[:-6], drop=lambda b: G.block_target(b) in LOW and covers([m["_inp"] for m in starters], [2], LOW[G.block_target(b)]))
    if sheet.get("chain_push"):
        c = sheet["chain_push"]
        on = {(m["_after"], m["_air"]) for m in moves if m["_after"]}
        for m in moves:
            if m["_path"].startswith(tuple(c["paths"])) and (m["_path"], m["_air"]) in on:
                for p in [os.path.join(out, "attacks", m["state"] + x + ".festate") for x in ("", "_low")]:
                    if os.path.exists(p):
                        G.write(p, re.sub(r"(?m)^hit_pushback\.speed = .*", "hit_pushback.speed = %s" % c["speed"], open(p, encoding="utf-8").read()))
    if sheet.get("guard_cancel"):
        c = sheet["guard_cancel"]
        ways = [m for m in starters if m["_path"].strip() in c.get("moves", []) or c.get("specials") and "steps" in m["_inp"]]
        for f in sorted(x for x in os.listdir(os.path.join(out, "commands")) if x.endswith(".fecmd")):
            s = f[:-6]
            if "guard" in s and s not in ("guard_ready", "guard_break_stun"):
                F.edit_commands(out, s, first=[re.sub(r"(?m)^execute = .*", "execute = %d" % (1 + c.get("delay", 0)), b, count=1) for b in blocks(ways, G.state_frames(out, s) or 20)])
    if grabs:                                                   # own throws: the borrowed ones go
        for f in sorted(x for x in os.listdir(os.path.join(out, "commands")) if x.endswith(".fecmd")):
            text = open(os.path.join(out, "commands", f), encoding="utf-8").read()
            lent = lambda b: G.block_target(b).startswith("p_") and any(bin(int(x) & 240).count("1") > 1 for x in re.findall(r"(?m)^(?:buttons|pressed_any) = (\d+)", b))
            if any(lent(b) for b in G.existing_command_blocks(text)):
                F.edit_commands(out, f[:-6], drop=lent)
    chain(out, moves, sheet.get("chains", []))
    import combo_limit
    combo_limit.apply(out, sheet.get("limits", {}), moves)
    for m in [m for m in moves if m["_shot"] and m["_input"] in sheet.get("bombs", {})]:
        for f in [x for x in os.listdir(os.path.join(out, "commands")) if x.endswith(".fecmd")]:
            p = os.path.join(out, "commands", f)
            text = open(p, encoding="utf-8").read()
            new = re.sub(r"(?ms)^target = %s\n.*?(?=^\[Command|\Z)" % m["state"], lambda b: re.sub(r"(?m)^when = (.*)", lambda w: "when = " + G.jdump(one_out(json.loads(w.group(1)), m["state"])), b.group(0)), text)
            if new != text:
                G.write(p, new)
    import tekken_defence
    for m in moves:                                             # goes on by itself after a hit
        if m["_input"] == "auto hit":
            p = os.path.join(out, "attacks", next(x["state"] for x in moves if x["_path"] == m["_after"] and x["_air"] == m["_air"]) + ".festate")
            G.write(p, tekken_defence.events(open(p, encoding="utf-8").read(), [("Goes on after a hit", {"frame": m["_cancel"], "clock": "state", "when": {"test": "contact.landed"}, "goto": m["state"]})]))
    for m in moves:                                             # strings, and two buttons a moment apart
        after = [x for x in moves if x["_after"] == m["_path"] and x["_air"] == m["_air"] and not x["_input"].startswith("auto")]
        if after:
            for x in after:
                x["_cancel"] = x["_cancel"] or m["hits"][0]["active"][1] + 4
            F.edit_commands(out, m["state"], first=blocks(after, m["frames"], m))
        late = [x for x in (() if m["_after"] else up if m["_air"] else starters) if m["_inp"] and "steps" not in x["_inp"] and bin(x["_inp"]["buttons"]).count("1") > 1 and "steps" not in m["_inp"]
                and x["_inp"]["buttons"] & m["_inp"]["buttons"] and bin(m["_inp"]["buttons"]).count("1") == 1]
        if late:
            F.edit_commands(out, m["state"], first=blocks(late, 3))
    own_poses = {}
    if sheet.get("motions"):
        import motions
        own_poses = motions.load(sheet["motions"], full)
        A.add(out, full(sheet["skeleton"]), motions.apply(out, sheet, clips, json.load(open(full(sheet["skeleton"]))), full,
                                                            os.path.join(R.FE, "SDK", "Presets", "DefaultReactions")))
    if sheet.get("voice"):
        import voices
        voices.apply(out, sheet["voice"], moves, grabs, full(""))
    fit_commands(out, movement)
    B.fit(out, R.FIGHTMAN, root_of(out))
    F.set_labels(out, {m["state"]: "%s \u00b7 %s" % (m["label"], ("%s, " % m["_after"] if m["_after"] else "") + m["_input"]) for m in moves})
    F.set_labels(out, grab_labels)
    rest = borrowed(out, [m["_inp"] for m in starters])
    lines = ["# Still borrowed: %s" % recipe.get("name", sheet["project"]), "",
             "Written by `build_character.py` at every build. Add a row to the move table and the line goes away.", "", "| Move | Input | From |", "|---|---|---|"]
    lines += ["| %s | %s | %s |" % (lab, ", ".join(i), "Paul" if t.startswith("p_") else "FightMan") for t, (lab, i) in sorted(rest.items())]
    base = ["movement_set_walk_forward", "movement_set_walk_back", "movement_set_dash_forward", "movement_set_dash_back", "movement_set_run",
            "movement_set_jump", "movement_set_crouch", "sidestep_left", "sidestep_right", "idle"]
    lines += ["| %s | movement | %s |" % (s.replace("movement_set_", "").replace("_", " "), "Paul" if s in SIDESTEPS and fill == "paul" else "FightMan")
              for s in base if s not in movement and s not in own_poses]
    lines += [("| getting up (rolls, techs) | lying | %s |" % ("Paul" if fill == "paul" else "FightMan")) if "tk_stand" not in own_poses else "| kicks from the floor | lying | Paul |"]
    lines += ["| being hit, blocking, falling | - | FightMan |"] * ("hit_mid" not in own_poses) + ["| win, lose, round start | - | FightMan |"] * ("round_win" not in own_poses)
    if fill != "paul":
        lines += ["", "Missing: throws, and Tekken's kicks from the floor. They come with \"fill\": \"paul\", which needs Paul's files on this computer."]
    with open(os.path.join(os.path.dirname(full(path)), "borrowed.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    for b, _, files in os.walk(out):
        for f in files:
            if f.endswith(".bak"):
                os.remove(os.path.join(b, f))
    import anti_air
    F.set_labels(out, rules_2d.apply(out, dict({m["state"]: m["_rules"] for m in moves if m["_rules"]}, **sheet.get("rules_2d", {}))))
    F.set_labels(out, anti_air.apply(out, sheet.get("anti_air"), sheet.get("jumps_2d")))
    G.jump_crush(out)
    scale, G.DAMAGE_SCALE = G.DAMAGE_SCALE, rules["points"]
    for m in moves:                                             # last: the steps before write fields at the end of the attack's own block
        if m["_boxes"]:
            most = rules_2d.ACTIVE_MAX if m["_rules"].get("rules") == "ground" else 99
            for name in (m["state"], m["state"] + "_low"):       # _low: the version against a crouching opponent
                p = os.path.join(out, "attacks", name + ".festate")
                if os.path.exists(p):
                    G.write(p, put_boxes(open(p, encoding="utf-8").read(), [(a, min(b, a + most - 1), d, x) for a, b, d, x in m["_boxes"]], root_of(out), G.scaled))
    G.DAMAGE_SCALE = scale
    for key, h in sheet.get("looks", {}).items():              # models of thrown things
        import held
        held.model(os.path.join(out, "effects", "shots", key), full(h["glb"]), h.get("spin", 0), scale=h.get("scale", 1))
        p = os.path.join(out, "internal", "rules", "07-effects.ferules")
        d = json.load(open(p, encoding="utf-8"))
        d["data"].setdefault("models", {})[key] = "effects/shots/%s/fighter.json" % key
        G.write(p, json.dumps(d, indent=1))
        find = [m["state"] for m in moves if m["_shot"] and (("air " if m["_air"] else "") + m["_input"]) in h["moves"]]
        if not find:
            raise SystemExit("looks: %s: no thrown thing with input %s" % (key, ", ".join(h["moves"])))
        for m in find:
            p = os.path.join(out, "attacks", m + ".festate")
            text = open(p, encoding="utf-8").read()
            G.write(p, re.sub(r"(\[Projectile \d+\]\n)", r"\1visual_character = %s\nvisual_clip = 0\n" % key, text))
    for key, h in sheet.get("held", {}).items():               # a thing in the hand, seen only in some frames (held.py)
        import held
        held.put(out, key, full(h["glb"]), h["bone"], h["clips"], h.get("turn", (0, 0, 0)), h.get("shift", (0, 0, 0)))
    if sheet.get("chain"):                                     # a chain in the hand that shoots out in its attacks (chain_weapon.py)
        import chain_weapon
        chain_weapon.put(out, sheet["chain"])
    publish_breaks(out, sheet)
    import portraits
    portraits.apply(out)
    n = len(G.lint(out))
    print("built", out, "| borrowed:", len(lines) - 6, "things, see borrowed.md | errors:", n)
    return n


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    option = lambda x: sys.argv[sys.argv.index(x) + 1] if x in sys.argv else None
    sys.exit(1 if main(sys.argv[1], "--check" in sys.argv, option("--costume"), option("--project")) else 0)
