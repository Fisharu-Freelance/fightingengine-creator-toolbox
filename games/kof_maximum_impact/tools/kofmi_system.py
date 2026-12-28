"""KOF: Maximum Impact's rules for a fighter built by 05_generate/tools/build_character.py ("system" in the recipe's sheet).

First version: ground attacks, chains, cancels into specials and supers, hit and guard stun, launch or air reset, power stocks,
walk, run, backstep, four jumps with their attacks, sidesteps, rolls, two throws.
Built and played in the simulator on 28 December 2026: ground attacks, one chain, Burn Knuckle, walk, jump; the rest not yet. Rules and sources: ../system_mechanics.md. Still missing: sidewalk,
guard gauge, guard cancels, projectiles, wall reactions, supers' own effects.

Reads from the character's folder what kofmi_table.py writes: attacks.csv, chains.csv, reactions.csv; and from the recipe the block "kof":
  prefix     first letters of the clips ("te_")          supers    {animation: stocks it costs}
  skip       animations that are left out (projectiles until they are built, unused ones)
  throws     see throws()
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "bloody_roar_extreme", "tools"))
import bre_system as B      # noqa: E402  the helpers for writing states and commands
import gen_fe as G          # noqa: E402
import tekken_floor as F    # noqa: E402
import tekken_heat as H     # noqa: E402

BUTTON = {"LP": 64, "HP": 32, "LK": 16, "HK": 128}
PAD = {"d": 2, "u": 8, "f": 6, "b": 4, "df": 3, "db": 1, "uf": 9, "ub": 7}
CURVE = [100, 90, 80, 70, 50]                      # percent for the 1st, 2nd ... different attack of a combo
GUARD_STUN = {"stand": (15, 19, 23, 31), "crouch": (17, 21, 25, 33)}      # stun and lowering the guard; whether lowering can be cancelled is unknown
FALLS = (24, 25, 26, 27, 28, 31, 32, 35, 36)       # reactions that lift the victim: can be juggled
FLOORED = {18: "down", 19: "down"}                 # trip and sweep
# animations of the movement, from the program's lists (walkf_chain_anim, jump_start_chain_anim ...); the same numbers for every fighter
MOVE = {"stand": 0, "crouch": 5, "walk_f": 7, "walk_b": 8, "step_in": 9, "step_out": 12, "run": 18, "backstep": 20, "roll_f": 28, "roll_b": 29,
        "jump": 30, "up": 31, "down": 32, "up_f": 33, "down_f": 34, "up_b": 35, "down_b": 36, "land": 37}
# (forward, up) metres per frame; backward is 0.75 of forward. Gravity 1.05 cm per frame and frame
JUMPS = {"hop": (0.05, 0.15), "jump": (0.055, 0.18), "long": (0.09, 0.15), "super": (0.10, 0.18)}
GRAVITY, BACKWARD = 0.0105, 0.75
TAP = 4                                            # up released within so many frames = the low jump
AIR = {"stance": "airborne", "airborne.landing": "movement_set_jump_land", "push": "false", "floor_support": "false"}
RADIUS = 0.13                                      # metres round the limb (ours, as for the other fighters)


BONES = {"LowerArm": "Forearm", "Shin": "Calf"}           # the table's names -> the model's ("L_LowerArm" -> "L Forearm")


def segments(row):
    """'L_Hand<L_LowerArm' -> (from bone, to bone, radius) of the model"""
    bone = lambda x: "%s %s" % (x[0], BONES.get(x[2:], x[2:]))
    return [tuple(bone(x) for x in s.split("<")[::-1]) + (RADIUS,) for s in row["limbs"].split()]


def route(target, inp, start=1, end=1, execute=1, when=None):
    """A motion needs the writer with steps, a single direction or button the plain one."""
    if "steps" in inp:
        return B.press(target, inp, start, end, execute, dict({"back_turned": False}, **(when or {})))
    return B.raw(target, inp, start, end, execute, when)


def pad(text):
    """'d df f+LP' -> steps, 'f+HP' -> direction and button"""
    motion, _, last = text.rpartition("+")
    b = 0
    if motion in ("LP", "HP", "LK", "HK"):         # HP+HK
        return {"buttons": BUTTON[motion] | BUTTON[last]}
    b = BUTTON[last]
    parts = motion.split()
    if len(parts) > 1:
        steps = [{"directions": [PAD[p]]} for p in parts]
        steps[-1]["buttons"] = b
        return {"window": 10 * len(steps), "steps": steps}
    return dict({"directions": [PAD[parts[0]]]} if parts else {}, buttons=b)


def pair(thrower, victim):
    """The two clips of a throw. The game keeps both in one frame of reference; here each starts on his own spot and the victim faces the thrower.
    Returns (thrower's clip, victim's clip, metres between them)."""
    from kofmi_turn import turned
    a, v = (json.loads(json.dumps(c)) for c in (thrower, victim))
    pa, pv = a["tracks"]["Root"]["p"], v["tracks"]["Root"]["p"]
    a0, v0 = pa[0][1], pv[0][1]
    a["tracks"]["Root"]["p"] = [[x, round(y - a0, 3), z] for x, y, z in pa]
    v["tracks"]["Root"]["p"] = [[-x, round(v0 - y, 3), z] for x, y, z in pv]
    v["tracks"]["Root"]["q"] = [turned(q, (1.0, 0.0)) for q in v["tracks"]["Root"]["q"]]
    a["name"], v["name"] = a["name"] + "_thrower", v["name"] + "_thrown"
    return a, v, (v0 - a0) / 100


class System(B.System):
    def __init__(self, out, sheet, folder, clips, damage):
        self.out, self.sheet, self.folder, self.clips, self.damage = out, sheet, folder, clips, damage
        self.conf, self.voice, self.calls, self.beast = sheet["kof"], None, {}, False
        self.rows = {}
        for r in B.table(folder, "attacks.csv"):
            self.rows.setdefault(int(r["anim"]), []).append(r)
        self.chains = B.table(folder, "chains.csv")
        self.react = {int(r["reaction"]): r for r in B.table(folder, "reactions.csv")}
        self.first, self.last, self.labels, self.put, self.used, self.reactions = {}, {}, {}, [], set(), []
        skip = set(self.conf.get("skip", []))
        self.ground = {a: r for a, r in self.rows.items() if a not in skip and not re.match("jump|air", r[0]["input"])
                       and (r[0]["input"] or any(int(c["to"]) == a for c in self.chains))}
        self.places = []

    def anim(self, n):
        return "%s%03d" % (self.conf["prefix"], n)

    def name(self, n):
        return "k_%03d" % n

    def reactions_(self):
        """The victim's animations, played by whoever is hit."""
        for number, r in self.react.items():
            for place in ("stand", "crouch", "air"):
                a = B.num(r[place + "_anim"])
                state = "kf_%s%03d" % ("up_" if self.lifts(number, place) else "", a)
                if not a or state in self.reactions or self.anim(a) not in self.clips:
                    continue
                n = B.num(r[place + "_frames"]) or self.frames(self.anim(a))
                if self.lifts(number, place) or place == "air":
                    safe = B.num(r["air_invincible"].split("-")[0]) if place == "air" else 0          # air reset: untouchable from here on
                    more = {"body_marks": [{"frames": [safe, n], "invincible": True}]} if safe else {}
                    self.lent(state, self.anim(a), None, "down_after_air", dict({"stance": "airborne", "airborne.landing": "down_after_air", "floor_support": "false"}, **more), blend=2)
                else:
                    end = FLOORED.get(number, "movement_set_crouch" if place == "crouch" else "idle")
                    self.lent(state, self.anim(a), n if number in FLOORED else (B.num(r[place + "_free"]) or n + 1) - 1, end, {"crouch": "true"} if place == "crouch" else {}, blend=2)

    def lifts(self, number, place):
        return number in FALLS

    def reaction(self, number, place, other):
        a = B.num(self.react[number][place + "_anim"])
        s = "kf_%s%03d" % ("up_" if self.lifts(number, place) else "", a)
        return s if s in self.reactions else other

    def attacks(self):
        for a, hits in self.ground.items():
            r, last = hits[0], hits[-1]
            total, number = int(r["total"]), int(last["reaction"])
            strength = 0 if number in (0, 3) else 1 if number in (6, 9) else 2 if number in (12, 15) else 3
            low, over = r["level"] == "low", r["level"] == "overhead"
            f = {"active": "%s, %s" % (r["start"], last["end"]), "level": "low" if low else "mid", "targets": ["standing", "crouching", "airborne"], "hitstop": 4,
                 "reaction": self.reaction(number, "stand", "hit_mid"), "counter_reaction": self.reaction(number, "stand", "hit_mid"),
                 "crouch_reaction": self.reaction(number, "crouch", "hit_low"), "air_reaction": self.reaction(number, "air", "air_hit"),
                 "guard_reaction": "guard_low" if low else "guard_mid", "combat_rules": {"block_stun": GUARD_STUN["stand"][strength]},
                 "hit_sound": ["reel:strike_1", "reel:strike_2", "reel:strike_3"], "guard_sound": ["reel:guard_1", "reel:guard_2"], "counter_sound": "reel:accent",
                 "hit_pushback.speed": "%.3g" % (int(last["push"]) / 100 * 0.12), "hit_pushback.decay": 0.88, "turn.entry": "face", "turn.turns": "all"}
            if not low and not over:
                f["crouch_guard"] = "true"                     # level `any`: blocked standing and crouching
            safe = re.match(r"(\d+)-(\d+) all", r["invincible"])
            if safe:
                f["body_marks"] = [{"frames": [int(safe[1]), int(safe[2])], "invincible": True, "throwable": False}]
            segs = lambda x: segments(x) or [("Spine2", "Spine2", 0.3)]
            boxes = [(int(x["start"]), int(x["end"]), max(1, round(int(x["damage"]) * self.damage)), segs(x), {}) for x in hits]
            stocks = self.conf.get("supers", {}).get(str(a), 0)
            at = {"frames": "%d, %d" % (int(r["start"]) - 1, total - 1), "clock": "state", "phase": "after_contact"}
            ev = [("Power for a hit", dict(at, when={"landed": True}, **{"gauge_add.power": int(r["meter"])}))] if int(r["meter"]) and not stocks else []
            if stocks:
                ev.append(("Costs %d stock(s)" % stocks, {"frame": 0, "clock": "state", "gauge_add.power": -100 * stocks}))
            label = r["input"] or "chain %d" % a
            self.state(self.name(a), self.anim(a), total, "idle", f, sub="attacks", label=label, events=ev, hits=boxes)
            self.places.append(self.name(a))

    def air_attacks(self):
        """Jump attacks keep the flight of the jump and hit until the landing (the game's scripts end while they still hit)."""
        self.air = {}
        for a, hits in self.rows.items():
            m = re.match(r"jump (up|f/b) (\w\w)", hits[0]["input"])
            if not m:
                continue
            r, number = hits[0], int(hits[0]["reaction"])
            segs = segments(r)
            f = dict(AIR, **{"active": "%s, 40" % r["start"], "level": "mid", "targets": ["standing", "crouching", "airborne"], "hitstop": 4,      # overhead: no crouch_guard
                             "reaction": self.reaction(number, "stand", "hit_mid"), "counter_reaction": self.reaction(number, "stand", "hit_mid"),
                             "crouch_reaction": self.reaction(number, "crouch", "hit_low"), "air_reaction": self.reaction(number, "air", "air_hit"), "guard_reaction": "guard_mid",
                             "combat_rules": {"block_stun": GUARD_STUN["stand"][0 if number == 3 else 1]}, "hit_sound": ["reel:strike_1", "reel:strike_2", "reel:strike_3"],
                             "guard_sound": ["reel:guard_1", "reel:guard_2"], "hit_pushback.speed": "%.3g" % (int(r["push"]) / 100 * 0.12), "hit_pushback.decay": 0.88})
            self.state(self.name(a), self.anim(a), 40, "movement_set_jump_fall", f, sub="attacks", label=hits[0]["input"],
                       hits=[(int(r["start"]), 40, max(1, round(int(r["damage"]) * self.damage)), segs, {})])
            self.places.append(self.name(a))
            self.air.setdefault(m[1], []).append((BUTTON[m[2]], self.name(a)))

    def throws(self):
        """Close to the opponent: forward or back + HP or HK. `throws` in the recipe: button, thrower, victim, miss (animations), reach in metres,
        break = [button, frames]: the victim presses the same button as the thrower."""
        self.throw_way = []
        self.rules("05-colliders.ferules", lambda d: any(c["name"] == "kof_grab" for c in d) or d.append(
            {"name": "kof_grab", "kind": "hit", "bone": "Spine2", "end_bone": "Spine2", "a": [0, 0, 0], "b": [0, 0, 0], "radius": 0.7}), "colliders")
        for t in self.conf.get("throws", []):
            a, v, dist = pair(self.clips[self.anim(t["thrower"])], self.clips[self.anim(t["victim"])])
            self.clips[a["name"]], self.clips[v["name"]] = a, v
            r = self.rows[t["thrower"]][0]
            hold, held, miss = "k_throw_%d" % t["thrower"], "k_thrown_%d" % t["thrower"], "k_grab_%d" % t["thrower"]
            damage = max(1, round(int(r["damage"]) * self.damage))
            n = self.state(hold, a["name"], fields={"push": "false"}, label="Throw f/b+" + t["button"])
            self.lent(held, v["name"], nxt=t["ends"], fields={"push": "false", "floor_support": "false", "hurtable": "false"}, blend=2)
            button, frames = t["break"]
            self.add(hold, ["[Command 0]\ntarget = k_throw_broken\nstart = 1\nend = %d\nexecute = 1\npartner_reaction = hit_mid\nwhen = {\"test\":\"bit(opponent.buttons, %d)\"}\n\n[Input]\n"
                            "directions = 1, 2, 3, 4, 5, 6, 7, 8, 9" % (frames, BUTTON[button])])
            f = {"active": "1, 3", "level": "unblockable", "targets": ["standing"], "hitstop": 0, "reaction": "hit_mid", "damage": 0, "throw_needs_hit": "false", "hitboxes": ["kof_grab"],
                 "traits.throw_hit": 1, "turn.entry": "face", "turn.turns": "all",
                 "throw": {"attacker": hold, "victim": held, "anchor": "attacker", "distance": round(dist, 3), "maximum_distance": t["reach"], "damage": damage,
                           "damage_frame": min(int(r["start"]), n - 1), "directions": B.ANY}}
            self.state(miss, self.anim(t["miss"]), fields=f, label="Grab f/b+" + t["button"])
            self.throw_way.append((miss, BUTTON[t["button"]], t["reach"]))
        self.state("k_throw_broken", self.anim(MOVE["backstep"]), 27, label="Throw broken")

    def throw_routes(self, end):
        return [route(s, {"directions": [d], "buttons": b}, 1, end, 1, {"maximum_distance": reach, "opponent_stance": ["standing"]}) for s, b, reach in self.throw_way for d in (6, 4)]

    def movement(self):
        c = {k: self.anim(v) for k, v in MOVE.items()}
        n = lambda s: G.state_frames(self.out, s) or 1
        up, down, crouch = {"directions": [7, 8, 9]}, {"directions": [1, 2, 3]}, {"crouch": "true"}
        self.state("movement_set_run", c["run"], None, "movement_set_run", {"loop": "true", "cycle": "true"}, label="Run")
        self.state("movement_set_dash_back", c["backstep"], 27, label="Backstep")
        self.state("movement_set_crouch", c["crouch"], None, "movement_set_crouch", {"loop": "true", "free": "true", "crouch": "true", "keeps_facing": "true"}, label="Crouch")
        # sidesteps and rolls: the way is in the clips; free 26, 28 and 33 frames in
        safe = lambda e, **kw: dict({"body_marks": [{"frames": [1, e], "invincible": True}], "turn.entry": "face"}, **kw)
        self.state("sidestep_left", c["step_in"], 26, fields=safe(10, evasive="true"), label="Sidestep into the background")
        self.state("sidestep_right", c["step_out"], 26, fields=safe(10, evasive="true"), label="Sidestep to the viewer")
        self.state("k_roll_f", c["roll_f"], 28, fields=safe(17, push="false"), label="Roll forward")
        self.state("k_roll_b", c["roll_b"], 33, fields=safe(19), label="Roll back")
        special = [a for a, h in self.ground.items() if len(h[0]["input"].split()) > 1 and str(a) not in self.conf.get("supers", {})]
        for s in ("sidestep_left", "sidestep_right"):              # into a special in the first 5 frames
            self.add(s, [route(self.name(a), pad(self.ground[a][0]["input"]), 1, 5) for a in special])
        steps = lambda e: [route("k_roll_f", {"directions": [6], "buttons": 80}, 1, e), route("k_roll_b", {"directions": [4], "buttons": 80}, 1, e),
                           route("sidestep_right", {"directions": [1, 2, 3], "buttons": 80}, 1, e), route("sidestep_left", {"buttons": 80}, 1, e)]
        for s in B.STAND:
            if n(s) > 1:
                self.first[s] = steps(n(s)) + (self.throw_routes(n(s)) if "crouch" not in s else []) + self.first.get(s, [])      # two buttons before one
        # jumps: up let go before the feet leave the ground = the low one. Out of a run: the far ones
        self.state("movement_set_jump", c["jump"], TAP, "k_hop", label="Jump")
        self.state("k_run_jump", c["jump"], TAP, "k_long", label="Jump out of a run")
        start = n("movement_set_jump")
        self.add("movement_set_jump", [route(self.name(x), pad(self.ground[x][0]["input"]), 1, start) for x in special if self.ground[x][0]["input"].split("+")[0].endswith("u")])   # d u: the up starts a jump
        ways = (("", "", 0), ("_f", "_f", 1), ("_b", "_b", -BACKWARD))
        for kind, (fwd, rise) in JUMPS.items():
            for end, clip, sign in ways:
                name = {"jump": "movement_set_jump%s_air" % {"": "", "_f": "_forward", "_b": "_back"}[end]}.get(kind, "k_" + kind + end)
                self.state(name, c["up" + clip], None, "movement_set_jump_fall",
                           dict(AIR, **{"airborne.vertical_on_entry": rise, "airborne.gravity_on_entry": -GRAVITY, "airborne.horizontal_on_entry": "%.4g" % (fwd * sign)}),
                           label="%s %s" % (kind.capitalize(), {"": "up", "_f": "forward", "_b": "back"}[end]))
                self.add(name, [B.press(t, {"buttons": b}, 1, n(name)) for b, t in self.air["f/b" if sign else "up"]])
        self.state("movement_set_jump_fall", c["down"], None, "movement_set_jump_fall", dict(AIR, loop="true"))
        self.add("movement_set_jump_fall", [B.press(t, {"buttons": b}, 1, n("movement_set_jump_fall")) for b, t in self.air["up"]])
        self.state("movement_set_jump_land", c["land"], None)
        air = lambda kind, end: "k_" + kind + end if kind != "jump" else "movement_set_jump%s_air" % {"": "", "_f": "_forward", "_b": "_back"}[end]
        for s, high, low in (("movement_set_jump", "jump", "hop"), ("k_run_jump", "super", "long")):
            r = [route(air(high, e), {"directions": [d]}, start, start, start) for d, e in ((9, "_f"), (7, "_b"), (8, ""))]
            r += [route(air(low, e), {"window": start + 4, "steps": [{"directions": [d]}, {"directions": [2, 4, 5, 6]}]}, start, start, start) for d, e in ((9, "_f"), (7, "_b"))]
            self.add(s, r)
        self.add("movement_set_run", self.standing(n("movement_set_run")) + [route("k_run_jump", up, 1, n("movement_set_run")),
                 route("movement_set_run_stop", {"directions": [1, 2, 3, 4, 5]}, 1, n("movement_set_run"))])

    def standing(self, end):
        """Every attack that is possible standing, for a state of `end` frames."""
        need = lambda a: {"test": "gauge.power >= %d" % (100 * self.conf["supers"][str(a)])} if str(a) in self.conf.get("supers", {}) else None
        rank = lambda a: (-len(self.ground[a][0]["input"].split()), "HP+HK" not in self.ground[a][0]["input"], "+" not in self.ground[a][0]["input"])
        return [route(self.name(a), pad(self.ground[a][0]["input"]), 1, end, 1, need(a)) for a in sorted((a for a, r in self.ground.items() if r[0]["input"]), key=rank)]

    def routes(self):
        need = lambda a: {"test": "gauge.power >= %d" % (100 * self.conf["supers"][str(a)])} if str(a) in self.conf.get("supers", {}) else None
        start = sorted((a for a, r in self.ground.items() if r[0]["input"]), key=lambda a: -len(self.ground[a][0]["input"].split()))
        for s in B.STAND:
            n = G.state_frames(self.out, s)
            if n:
                self.add(s, self.standing(n))
        special = [a for a in start if len(self.ground[a][0]["input"].split()) > 1]
        for a, hits in self.ground.items():
            hit, out = int(hits[0]["start"]), []
            for first, last, how in re.findall(r"(\d+)-(\d+)( after contact)?: supers", hits[0]["cancel"]):
                when = {"test": "contact.landed || contact.blocked"} if how else None
                for b in special:
                    test = " && ".join("(%s)" % x["test"] for x in (when, need(b)) if x)
                    out.append(route(self.name(b), pad(self.ground[b][0]["input"]), int(first), int(last), int(first), {"test": test} if test else None))
            for c in self.chains:                              # the button counts from `first`, the next attack comes at once after the contact
                if int(c["anim"]) == a and int(c["to"]) in self.ground:
                    out.append(route(self.name(int(c["to"])), pad(c["then"]), int(c["first"]), int(c["last"]), max(int(c["first"]), min(hit + 1, int(c["last"]))),
                                     {"test": "contact.landed || contact.blocked"} if c["after_contact"] == "1" else None))
            if out:
                self.add(self.name(a), sorted(out, key=lambda b: ("[Step 2]" not in b, "directions" not in b)))

    def numbers(self):
        """Power: three stocks. The victim gets half of the damage as power, the first hit of a round is worth a stock (not built)."""
        self.rules("14-gauges.ferules", lambda d: d.update(power={"max": 300, "start": 0, "color": [0.3, 0.6, 1.0]}), "gauges")

        def scaling(d):
            f = d["functions"].setdefault("outgoing_air", {"vars": {}})
            f["damage_dealt"] = [{"when": {"test": "value > 0 && combo.hits %s %d" % (">=" if i == len(CURVE) - 1 else "==", i)}, "value": "max(1, int(value * %d / 100 + 0.5))" % p}
                                 for i, p in enumerate(CURVE)]
        self.rules("13-functions.ferules", scaling)


def build(out, sheet, folder, clips, damage, beast=False, human=None):
    s = System(out, sheet, folder, clips, damage)
    s.numbers()
    s.reactions_()
    s.attacks()
    s.air_attacks()
    s.throws()
    s.routes()
    s.movement()
    s.finish()
    B.movelist(s)
    return s
