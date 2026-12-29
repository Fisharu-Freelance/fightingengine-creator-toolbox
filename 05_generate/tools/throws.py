"""A fighter's own throws, from "throws" in the recipe's sheet. Called by build_character.py.

"throws": [{"inputs": ["1+2"], "name": "Throw", "grab": clip, "active": [6, 8], "reach": 1.1,     the reach for the opponent; plays to its end when it misses
            "ways": [{"side": "front", "thrower": clip, "victim": clip, "meet": 110, "damage": 18, "at": 60, "ends": "down"}]}]
  inputs    as in the move table; an input with "air": true is for the jump
  close     true: out of reach nothing starts, so the button's normal attack comes out (2D games)
  side      front, back (opponent seen from behind), crouch (opponent crouches), air (both in the air)
  thrower, victim    names of clips. Both have the bone "Root" with its way over the floor along +y, in the units of the clips
  meet      distance of the two clips' origins when the victim's clip looks forward by itself (he is turned round); "same" = both clips
            share one place and direction, as in a throw from behind
  damage    in the table's units, given at frame `at`
  ends      down = he lies at the clip's end; "up away" in metres a second = he flies on (away below 0: over the thrower)
  guard     true: a super that catches; can be guarded and has to touch, `reach` may be long (a chain)
  cost      its price in bars of the power gauge (supers.py)
  thrower and victim may be several clips: "clip a + clip b"; "clip loop" as the last one fills up the time
  break     frames in which the victim gets out (default 20, never longer than until the damage; 0 = never). One of the buttons 1 and 2, or "break_both": true = both: _shared/throw_breaks.md
  lift, low (air throws, metres) how high the thrower hangs, default 1.15; how high above the floor the victim's clip ends, default 0
"""
import json
import math
import os

import build_dummy  # noqa: F401  (its folder is on the path like ours)
import gen_fe as G
import tekken_floor as F

ANY = [1, 2, 3, 4, 5, 6, 7, 8, 9]
HOLD = {"free": "false", "push": "false", "floor_support": "false", "movement_fallback": "stay"}
SECTOR = {"back": "opponent.body.opponent_sector == 2"}
STANCE = {"front": ["standing"], "back": ["standing"], "crouch": ["crouching"], "air": ["airborne"]}


# one of the two punch keys but not both, or both together; the same for every fighter (_shared/throw_breaks.md)
BREAK = {False: "(bit(opponent.buttons, 64) && !bit(opponent.held_buttons, 32)) || (bit(opponent.buttons, 32) && !bit(opponent.held_buttons, 64))",
         True: "bit(opponent.held_buttons, 32) && bit(opponent.held_buttons, 64)"}


def half_turn(q):
    x, y, z, w = q
    return [-y, x, w, -z]                                       # (0, 0, 1, 0) x q


def pair(thrower, victim, meet, unit, name):
    """Each clip starts on its own spot, the victim looks at the thrower. Returns (thrower's clip, victim's clip, metres between them)."""
    a, v = (json.loads(json.dumps(c)) for c in (thrower, victim))
    pa, pv = a["tracks"]["Root"]["p"], v["tracks"]["Root"]["p"]
    a0, v0 = pa[0][1], pv[0][1]
    a["tracks"]["Root"]["p"] = [[x, round(y - a0, 3), z] for x, y, z in pa]
    if meet == "same":
        far, way = v0 - a0, [[-x, v0 - y, z] for x, y, z in pv]
        v["tracks"]["Root"]["q"] = [half_turn(q) for q in v["tracks"]["Root"]["q"]]
    else:
        far, way = meet - v0 - a0, [[x, y - v0, z] for x, y, z in pv]
    back = min(0, far)                                          # the engine wants no distance below 0: the rest goes into his way
    v["tracks"]["Root"]["p"] = [[x, round(y - back, 3), z] for x, y, z in way]
    a["name"], v["name"] = name + "_thrower", name + "_thrown"
    return a, v, max(0, far) * unit


def raised(clip, up, low, hit, fall=16):
    """Air throw: the engine holds the victim on the floor, so the clip is lifted to the thrower's hands until the hit, then it drops.
    low = how high above the floor the clip itself ends."""
    c = json.loads(json.dumps(clip))
    n = max(c["frames"], hit + fall)
    for t in c["tracks"].values():
        for k, rows in t.items():
            t[k] = rows[:n] + rows[-1:] * (n - len(rows))
    c["tracks"]["Root"]["p"] = [[x, y, round(z + up - (up + low) * (max(0, f - hit) / (n - 1 - hit)) ** 2, 3)] for f, (x, y, z) in enumerate(c["tracks"]["Root"]["p"])]
    c["frames"] = n
    return c


def join(clips, how, frames=0):
    """"a + b loop" -> one clip; each goes on from where the last one stood"""
    names = [x.strip() for x in how.split("+")]
    loop = names[-1].endswith(" loop")
    parts = [clips[x[:-5] if x.endswith(" loop") else x] for x in names]
    while loop and sum(c["frames"] for c in parts) < frames:
        parts.append(parts[-1])
    if len(parts) == 1:
        return parts[0]
    c = json.loads(json.dumps(parts[0]))
    for d in parts[1:]:
        for b, t in d["tracks"].items():
            old = c["tracks"].setdefault(b, {})
            for k, v in t.items():
                rows = (old.get(k) or [v[0]])[:c["frames"]]
                rows = rows + rows[-1:] * (c["frames"] - len(rows))
                v = v + v[-1:] * (d["frames"] - len(v))
                old[k] = rows + ([[a[0] - z[0] + e[0], a[1] - z[1] + e[1], a[2]] for a in v for z, e in [(v[0], rows[-1])]] if b == "Root" and k == "p" else v)
        c["frames"] += d["frames"]
    return c


def last_pose(clip, name, frames=60):
    c = json.loads(json.dumps(clip))
    for t in c["tracks"].values():
        for k, values in t.items():
            t[k] = [values[-1]] * frames
    c["tracks"]["Root"]["p"] = [[0, 0, c["tracks"]["Root"]["p"][0][2]]] * frames
    c.update(name=name, frames=frames)
    return c


def text(name, frames, nxt, fields):
    L = ["; Generated by the FightingEngine Character Creation Pipeline (throws.py).", "[Info]", "format_version = 1", "", "[State %s]" % name, "frames = %d" % frames, "next = %s" % nxt]
    return "\n".join(L + ["%s = %s" % (k, G.jdump(v) if isinstance(v, (dict, list)) else v) for k, v in fields.items()]) + "\n"


def build(out, sheet, clips, parse_input, air_fields):
    """Writes the states. Returns (starters for the command lists, clips to add, labels)."""
    rows, made, labels = [], [], {}
    unit, bone = sheet.get("root_scale", 0.01), sheet.get("throw_bone", "Chest")
    p = os.path.join(out, "internal", "rules", "05-colliders.ferules")
    d = json.load(open(p, encoding="utf-8"))
    d["data"]["colliders"].append({"name": "own_grab", "kind": "hit", "bone": bone, "end_bone": bone, "a": [0, 0, 0], "b": [0, 0, 0], "radius": 0.7})
    G.write(p, json.dumps(d, indent=2))

    def clip(c):
        if c["name"] not in [x["name"] for x in made]:
            made.append(c)
        return c["name"]

    def put(sub, name, c, frames, nxt, fields, label="", blend=4):
        F.put_state(out, sub, name, text(name, frames, nxt, fields))
        F.put_clip(out, name, 'clip = "%s"\nblend_frames = %d' % (clip(c), blend))
        if label:
            labels[name] = label

    for i, t in enumerate(sheet["throws"], 1):
        air = bool(t.get("air"))
        used = [t["grab"]] + [w[k] for w in t["ways"] for k in ("thrower", "victim")]
        gone = [c for x in used for c in (y.strip().removesuffix(" loop") for y in x.split("+")) if c not in clips]
        if gone:
            raise SystemExit("throws: no clip named %s" % ", ".join(gone))
        options = []
        for j, w in enumerate(t["ways"], 1):
            key = "t_%d_%d" % (i, j)
            hold, held = "t_throw_%d_%d" % (i, j), "t_thrown_%d_%d" % (i, j)
            a, v, far = pair(join(clips, w["thrower"]), join(clips, w["victim"], join(clips, w["thrower"])["frames"]), w["meet"], unit, key)
            n = a["frames"]
            if air:
                v = raised(v, w.get("lift", t.get("lift", 1.15)) / unit, w.get("low", 0) / unit, w["at"])
            fly = None if w["ends"] == "down" else [float(x) for x in w["ends"].split()]
            rest = dict(HOLD, **{"stance": "airborne", "airborne.landing": "movement_set_jump_land", "airborne.vertical_on_entry": 0, "airborne.gravity_on_entry": 0, "airborne.horizontal_on_entry": 0}) if air else dict(HOLD, floor_support="true")
            put("states", hold, a, n, "t_drop_%d_%d" % (i, j) if air else "idle", rest, "%s, %s" % (t.get("name", "Throw"), w["side"]))
            if air:                                             # hung in the air for the throw: now down again
                put("states", "t_drop_%d_%d" % (i, j), last_pose(a, key + "_drop"), 12, "movement_set_jump_fall", dict(rest, **{"airborne.gravity_on_entry": -0.0075}))
            put("reactions", held, v, v["frames"] if air else min(v["frames"], n), "t_fall_%d_%d" % (i, j) if fly else "down",
                dict(HOLD, hurtable="false"), blend=2)
            F.add_reaction(out, held)
            if fly:
                put("reactions", "t_fall_%d_%d" % (i, j), last_pose(v, key + "_fall"), 60, "down_after_air",
                    dict(HOLD, **{"stance": "airborne", "airborne.landing": "down_after_air", "airborne.vertical_on_entry": "%.4g" % (fly[0] / 60),
                                  "airborne.gravity_on_entry": -0.0075, "airborne.horizontal_on_entry": "%.4g" % (-fly[1] / 60)}), blend=2)
                F.add_reaction(out, "t_fall_%d_%d" % (i, j))
            free = min(w.get("break", t.get("break", 20)), max(1, w["at"] - 1))
            if free:
                off, away = "t_drop_%d_%d" % (i, j) if air else "t_broken", "hit_mid"      # a standing state can't be entered in the air
                F.edit_commands(out, hold, first=['[Command 0]\ntarget = %s\nstart = 1\nend = %d\nexecute = 1\npartner_reaction = %s\nwhen = {"test":"%s"}\n\n'
                                                  "[Input]\ndirections = %s" % (off, min(free, n), away, BREAK[bool(t.get("break_both"))], ", ".join(map(str, ANY)))])
            when = {"opponent": {"stance": STANCE[w["side"]]}}
            if w["side"] in ("front", "back"):
                when["test"] = SECTOR.get(w["side"], "opponent.body.opponent_sector != 2")
            options.append({"attacker": hold, "victim": held, "anchor": "attacker", "distance": round(far, 3), "maximum_distance": t.get("reach", 1.1) + (0.25 if t.get("close") else 0),      # close: the command looked already
                            "damage": max(1, G.scaled(w["damage"])), "damage_frame": max(1, min(w["at"], n - 1, min(v["frames"], n) - 1)), "directions": ANY, "order": j, "when": when})
        g = clips[t["grab"]]
        x, y = t.get("active", [6, 8])
        name = "t_grab_%d" % i
        stances = sorted({s for w in t["ways"] for s in STANCE[w["side"]]})
        fields = {"free": "false", "push": "true", "floor_support": "true", "movement_fallback": "stay", "active": "%d, %d" % (x, y), "level": "unblockable", "targets": stances, "hitstop": 0,
                  "reaction": "hit_mid", "damage": 0, "throw_needs_hit": "false", "hitboxes": ["own_grab"], "traits.throw_hit": 1, "turn.entry": "face", "turn.turns": "all",
                  "throw": {k: v for k, v in options[0].items() if k not in ("order", "when")}, "throw_options": options}
        if t.get("guard"):
            fields.update({"level": "mid", "guard_reaction": "guard_mid", "throw_needs_hit": "true", "hitboxes": ["own_catch_%d" % i]})
            d = json.load(open(p, encoding="utf-8"))
            d["data"]["colliders"].append({"name": "own_catch_%d" % i, "kind": "hit", "bone": bone, "end_bone": bone, "a": [0, 0, 0], "b": [0, 0, 0], "radius": max(0.7, t.get("reach", 1.1) - 0.3)})
            G.write(p, json.dumps(d, indent=2))
        if air:
            fields.update(air_fields)
        put("attacks", name, g, g["frames"], "movement_set_jump_fall" if air else "idle", fields, t.get("name", "Throw"))
        for k in t["inputs"]:
            row = {"state": name, "_inp": parse_input(k), "_input": k, "_after": "", "_air": air, "_cancel": 0, "_path": k}
            if t.get("cost"):
                row["_cost"] = t["cost"]
            if t.get("close"):
                row["_near"] = t.get("reach", 1.1), stances
            rows.append(row)
    if any(w.get("break", t.get("break", 20)) for t in sheet["throws"] for w in t["ways"]):
        back = sheet["movement"]["movement_set_dash_back"][0] if "movement_set_dash_back" in sheet.get("movement", {}) else sheet["movement"]["idle"][0]
        put("states", "t_broken", clips[back], min(27, clips[back]["frames"]), "idle", dict(HOLD, push="true", floor_support="true"), "Throw broken")
    return rows, made, labels
