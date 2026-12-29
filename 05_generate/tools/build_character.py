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
import rebuild_paul as R       # noqa: E402
import rules_2d                 # noqa: E402
import shots                    # noqa: E402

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
            inp = parse_input(row["input"])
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
        for k in ("start", "end", "damage"):
            if num[k] is None:
                say("%s is empty" % k)
        a, b = int(num["start"] or 1), int(num["end"] or num["start"] or 1)
        if not 1 <= a <= b <= length:
            say("start %d, end %d do not fit into %d frames" % (a, b, length))
        level = row.get("level", "").lower() or "mid"
        rules = {"rules": row.get("rules", "").lower(), "level": level if level in ("any", "overhead") else "", "freeze": row.get("freeze", "")}
        rules = {k: v for k, v in rules.items() if v}
        level = "mid" if level in ("any", "overhead") else level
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
        if level not in BY_LEVEL:
            say("level %r: use high, mid, low, unblockable, any or overhead" % level)
            continue
        bone, frm = row.get("bone", ""), row.get("from_bone", "")
        for x in [bone] + ([frm] if frm else []):
            if x not in bones:
                say("the model has no bone %r" % x)
        state = "m_" + re.sub(r"[^a-z0-9]+", "_", ((row["after"] + "_" if row.get("after") else "") + row["input"]).lower()).strip("_")
        moves.append({"state": state, "game_move": clip, "label": row.get("name") or row["input"], "clip": clip, "frames": length, "next": "idle",
                      "hits": [{"active": [a, b], "segments": [{"name": "seg1", "bone": frm or bone, "end_bone": bone, "radius": num["radius"] or 0.13}]}],
                      "damage": num["damage"] or 0, "level": level, "reaction": row.get("reaction") or BY_LEVEL[level],
                      "counter_reaction": row.get("counter") or row.get("reaction") or BY_LEVEL[level], "air_reaction": row.get("air") or "air_hit",
                      "guard_reaction": GUARD.get(level, "guard_mid"), "combo_rules": False, "commands": [], "homing": False,
                      "_input": row["input"], "_after": row.get("after", ""), "_inp": inp, "_cancel": int(num["cancel"] or 0), "_rules": rules, "_shot": shot})
    names = {}
    for m in moves:
        if m["state"] in names:
            bad.append("input %s (after %s) is in the table twice" % (m["_input"], m["_after"] or "-"))
        names[m["state"]] = m
    for m in moves:
        if m["_after"] and not any(x["_input"] == m["_after"] and not x["_after"] for x in moves):
            bad.append("%s after %s: there is no move with input %s" % (m["_input"], m["_after"], m["_after"]))
    return moves, bad


def order(inp):
    """Checked first: motions, then two buttons, then with a direction."""
    if "steps" in inp:
        return (0, -len(inp["steps"]))
    return (1, -bin(inp["buttons"]).count("1"), 0 if inp.get("directions") else 1)


def blocks(moves, end, frm=None):
    return [G.command_block(0, {"target": m["state"], "start": 1, "end": end, "execute": min(end, m["_cancel"] or 1) if frm else 1, "input": m["_inp"]})
            for m in sorted(moves, key=lambda m: order(m["_inp"]))]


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
            text = shots.put(text, m["state"], m["hits"][0]["active"][0], part["end_bone"], part["radius"], m["_shot"])
        F.put_state(out, "attacks", m["state"], text)
        F.put_clip(out, m["state"], 'clip = "%s"\nblend_frames = %d' % (m["clip"], sheet.get("blend_frames", 4)))
    G.DAMAGE_SCALE = scale
    F.add_colliders(out, [m for m in moves if not m["_shot"]])
    if sheet.get("air_jump"):
        shots.air_jump(out)
    starters = [m for m in moves if not m["_after"]]

    def own(cmd_file):
        n = G.state_frames(out, cmd_file) or 129
        return blocks(starters, n)
    if fill == "paul":
        steps = {k: v for k, v in SIDESTEPS.items() if k not in movement}
        D.add_basics(out, [c for c, _ in steps.values()], own)
        for s, (clip, n) in steps.items():
            F.put_clip(out, s, 'motion_library = %s\nclip = "%s"\nblend_frames = 4' % (D.LIB, clip))
    else:
        for f in sorted(os.listdir(os.path.join(out, "commands"))):
            text = open(os.path.join(out, "commands", f), encoding="utf-8").read()
            new = [r for b in G.existing_command_blocks(text) for r in D.standing_routes(b)]
            if new:                                             # FightMan's basics on the same four buttons, without Paul's moves
                F.edit_commands(out, f[:-6], first=own(f[:-6]) + [r for r in new if not G.block_target(r).startswith("p_")])
        low = [F.route("low_kick16", 1, 89, F.one(128, [1, 2, 3])), F.route("lk_low", 1, 89, F.one(16, [1, 2, 3]))]
        F.edit_commands(out, "movement_set_crouch", first=own("movement_set_crouch") + low)
        for s in SIDESTEPS:                                     # no clip of our own: the idle pose while the state moves the body
            if s not in movement:
                F.put_clip(out, s, F.clip_block(out, "idle"))
    for m in starters:                                          # strings, and two buttons a moment apart
        after = [x for x in moves if x["_after"] == m["_input"]]
        if after:
            for x in after:
                x["_cancel"] = x["_cancel"] or m["hits"][0]["active"][1] + 4
            F.edit_commands(out, m["state"], first=blocks(after, m["frames"], m))
        late = [x for x in starters if "steps" not in x["_inp"] and bin(x["_inp"]["buttons"]).count("1") > 1 and "steps" not in m["_inp"]
                and x["_inp"]["buttons"] & m["_inp"]["buttons"] and bin(m["_inp"]["buttons"]).count("1") == 1]
        if late:
            F.edit_commands(out, m["state"], first=blocks(late, 3))
    fit_commands(out, movement)
    B.fit(out, R.FIGHTMAN, root_of(out))
    F.set_labels(out, {m["state"]: "%s \u00b7 %s" % (m["label"], ("%s, " % m["_after"] if m["_after"] else "") + m["_input"]) for m in moves})
    rest = borrowed(out, [m["_inp"] for m in starters])
    lines = ["# Still borrowed: %s" % recipe.get("name", sheet["project"]), "",
             "Written by `build_character.py` at every build. Add a row to the move table and the line goes away.", "", "| Move | Input | From |", "|---|---|---|"]
    lines += ["| %s | %s | %s |" % (lab, ", ".join(i), "Paul" if t.startswith("p_") else "FightMan") for t, (lab, i) in sorted(rest.items())]
    base = ["movement_set_walk_forward", "movement_set_walk_back", "movement_set_dash_forward", "movement_set_dash_back", "movement_set_run",
            "movement_set_jump", "movement_set_crouch", "sidestep_left", "sidestep_right", "idle"]
    lines += ["| %s | movement | %s |" % (s.replace("movement_set_", "").replace("_", " "), "Paul" if s in SIDESTEPS and fill == "paul" else "FightMan")
              for s in base if s not in movement]
    lines += ["| getting up (kicks, rolls, techs) | lying | %s |" % ("Paul" if fill == "paul" else "FightMan"), "| being hit, blocking, falling | - | FightMan |",
              "| win, lose, round start | - | FightMan |"]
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
    publish_breaks(out, sheet)
    n = len(G.lint(out))
    print("built", out, "| borrowed:", len(lines) - 6, "things, see borrowed.md | errors:", n)
    return n


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    option = lambda x: sys.argv[sys.argv.index(x) + 1] if x in sys.argv else None
    sys.exit(1 if main(sys.argv[1], "--check" in sys.argv, option("--costume"), option("--project")) else 0)
