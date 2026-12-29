"""KOF: Maximum Impact's rules for a fighter built by 05_generate/tools/build_character.py ("system" in the recipe's sheet).

First version: ground attacks, chains, cancels into specials and supers, hit and guard stun, launch or air reset, power stocks,
walk, run, backstep, four jumps with their attacks, sidesteps, rolls, two throws.
Built and played in the simulator on 28 December 2026: ground attacks, one chain, Burn Knuckle, walk, jump; the rest not yet. Rules and sources: ../system_mechanics.md. Still missing: wall stagger.

Reads from the character's folder what kofmi_table.py writes: attacks.csv, chains.csv, reactions.csv; and from the recipe the block "kof":
  prefix     first letters of the clips ("te_")          supers    {animation: stocks it costs}
  guard_cancel  animation of the counterattack out of guard stun
  same_motion   {"264": 211}: the script of 264 has no motion on the disc and is played with the one of 211 (same length, hit frames and limb)
  skip       animations that are left out (unused ones)
  shots      waves and geysers, see shoot()         follow    {animation: the one it goes into after a hit}      effects   folder written by kofmi_effects.py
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
import tekken_defence as D  # noqa: E402
import kofmi_effects as E   # noqa: E402

BUTTON = {"LP": 64, "HP": 32, "LK": 16, "HK": 128}
PAD = {"d": 2, "u": 8, "f": 6, "b": 4, "df": 3, "db": 1, "uf": 9, "ub": 7}
CURVE = [100, 90, 80, 70, 50]                      # percent for the 1st, 2nd ... different attack of a combo
GUARD_STUN = {"stand": (15, 19, 23, 31), "crouch": (17, 21, 25, 33)}      # stun and lowering the guard; whether lowering can be cancelled is unknown
FALLS = (24, 25, 26, 27, 28, 31, 32, 34, 35, 36)       # reactions that lift the victim: can be juggled
# How a hit victim flies, by animation: gravity, forward and upward speed in cm per frame, drag (player_dmg_<name>_work -> player_air_work; the animation picks
# the function in player_damage). Height after t frames = up x t - 1.5 x gravity x t^2; speed over the floor = forward - drag x gravity x t
_BLOW, _SPIN, _KNOCK, _ATURN, _GTURN, _HTURN = (0.25, 12, 13, 0.75), (0.25, 22, 12, 1.1), (1.0, 10, 0, 0), (0.35, 5, 20, 0), (0.13, 35, 4, 7), (0.4, 5, 25, 0)
FLIGHT = {162: _BLOW, 164: _BLOW, 166: _SPIN, 168: _SPIN, 172: _KNOCK, 348: _KNOCK, 176: _ATURN, 350: _ATURN, 178: _GTURN, 182: _HTURN, 136: (0.35, 10, 12, 0.5), 137: (0.35, 13, 12, 0.8)}
LYING = (("kf_155", 155, "down_after_air"), ("kf_156", 156, "down_prone"))      # a light to heavy hit on someone lying face up, face down: 29 frames, the body jumps up
LIFTS = (24, 25, 26, 27, 28, 31, 32, 34)                 # launches a lying victim too
WALL_STAGGER = 184                                 # hit into a wall on the ground: 26 frames, 1.2 m off the wall, free from 20; at most 5 in a combo
HELD = 43                                          # player_dmg_attachA_work: the victim rises 5 cm a frame with the attacker, until the last hit
FLOORED = {18: "down_after_air", 19: "down_after_air"}      # trip and sweep; straight into `down` the body stands for 3 frames
# animations of the movement, from the program's lists (walkf_chain_anim, jump_start_chain_anim ...); the same numbers for every fighter
MOVE = {"stand": 0, "crouch": 5, "walk_f": 7, "walk_b": 8, "step_in": 9, "step_out": 12, "side_in": 15, "side_out": 16, "run": 18, "backstep": 20, "roll_f": 28, "roll_b": 29,
        "jump": 30, "up": 31, "down": 32, "up_f": 33, "down_f": 34, "up_b": 35, "down_b": 36, "land": 37}
# (forward, up) metres per frame; backward is 0.75 of forward. Gravity 1.05 cm per frame and frame
JUMPS = {"hop": (0.05, 0.15), "jump": (0.055, 0.18), "long": (0.09, 0.15), "super": (0.10, 0.18)}
GRAVITY, BACKWARD = 0.0105, 0.75
TAP = 4                                            # up released within so many frames = the low jump
AIR = {"stance": "airborne", "airborne.landing": "movement_set_jump_land", "push": "false", "floor_support": "false"}
# The hit model: 16 pieces in part 2 of the costume's pak; the game takes a ball or a tube round each (PlayerClsnSet...Param). Terry's, metres
RADIUS = {"Hand": 0.155, "Forearm": 0.124, "Foot": 0.226, "Calf": 0.174, "Thigh": 0.186}


BONES = {"LowerArm": "Forearm", "Shin": "Calf"}           # the table's names -> the model's ("L_LowerArm" -> "L Forearm")


def segments(row):
    """'L_Hand<L_LowerArm' -> [(from bone, to bone, radius)]: the limb's end and the part before it, as in the game"""
    out, end = [], {"Hand": "Hand", "Forearm": "Hand", "Foot": "Foot", "Calf": "Foot", "Thigh": "Calf"}
    for part in row["limbs"].split():
        for x in part.split("<"):
            b = BONES.get(x[2:], x[2:])
            out.append(("%s %s" % (x[0], b), "%s %s" % (x[0], end[b]), RADIUS[b]))
    return out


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
        self.conf, self.voice, self.calls, self.beast = sheet["kof"], sheet.get("voice"), {}, False
        self.rows = {}
        for r in B.table(folder, "attacks.csv"):
            self.rows.setdefault(int(r["anim"]), []).append(r)
        self.chains = B.table(folder, "chains.csv")
        self.react = {int(r["reaction"]): r for r in B.table(folder, "reactions.csv")}
        self.first, self.last, self.labels, self.put, self.used, self.reactions = {}, {}, {}, [], set(), []
        self.looks, self.both = {}, []
        skip = set(self.conf.get("skip", []))
        self.ground = {a: r for a, r in self.rows.items() if a not in skip and not re.match("jump|air", r[0]["input"])
                       and (r[0]["input"] or a == self.conf.get("guard_cancel") or any(int(c["to"]) == a for c in self.chains))}
        self.places = []
        # attacks that hit through something else than the body: one entry in the recipe, its numbers from shots.csv
        self.shots = {}
        for spec, row in zip(self.conf.get("shots", []), B.table(folder, "shots.csv") if self.conf.get("shots") else []):
            a = int(row["anim"])
            self.shots.setdefault(a, []).append((spec, row))
            self.ground.setdefault(a, [dict(row, start=str(spec["frame"]), cancel="", invincible="")])
        for v in B.table(folder, "voices.csv") if self.voice else []:          # his own shouts; pain comes from the engine's voice rules (voices())
            if v["chance"] == "100" and v["ko"] == "0" and v["action"].isdigit():
                self.calls.setdefault(int(v["action"]), []).append((max(1, int(v["frame"])), self.sound(int(v["voice"]))))

    def anim(self, n):
        return "%s%03d" % (self.conf["prefix"], self.conf.get("same_motion", {}).get(str(n), n))

    def name(self, n):
        return "k_%03d" % n

    def flight(self, anim):
        """Speeds for the state of a flight. Drag makes the way shorter; the engine has none, so the average speed over the flight is used."""
        g, fwd, up, drag = FLIGHT.get(anim, _BLOW)
        t = up / (1.5 * g) or 13                                # frames in the air from the floor; knocked down from about 1.3 m
        return {"airborne.vertical_on_entry": up / 100, "airborne.gravity_on_entry": -3 * g / 100, "airborne.horizontal_on_entry": "%.4g" % -((fwd - drag * g * t / 2) / 100)}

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
                    self.lent(state, self.anim(a), None, "down_after_air", dict({"stance": "airborne", "airborne.landing": "down_after_air", "floor_support": "false"}, **dict(self.flight(a), **more)), blend=2)
                else:
                    end = FLOORED.get(number, "movement_set_crouch" if place == "crouch" else "idle")
                    self.lent(state, self.anim(a), n if number in FLOORED else (B.num(r[place + "_free"]) or n + 1) - 1, end, {"stance": "lying", "floor_support": "false", "push": "false"} if number in FLOORED else {"crouch": "true"} if place == "crouch" else {}, blend=2)
        self.lent("kf_held", self.anim(B.num(self.react[HELD]["stand_anim"])), None, "down_after_air",
                  {"stance": "airborne", "airborne.landing": "down_after_air", "floor_support": "false"}, blend=2)
        self.lent("kf_%d" % WALL_STAGGER, self.anim(WALL_STAGGER), 19, "idle", {}, blend=2)
        for state, a, end in LYING:
            self.lent(state, self.anim(a), None, end, {"stance": "lying"}, blend=2)

    def flights(self, number):
        """reaction_routes of an attack: which posture is sent flying, and how (metres and seconds)."""
        out = []
        for posture, place in (("stand", "stand"), ("crouch", "crouch"), ("air", "air")) + ((("lying", "stand"),) if number in LIFTS else ()) + (("rising", "stand"),):       # rising = the first thing after lying
            a = B.num(self.react[number][place + "_anim"])
            if a in FLIGHT and self.reaction(number, place, ""):
                f = self.flight(a)
                out.append({"slot": "fly_" + posture, "posture": posture, "guarded": False, "reaction": self.reaction(number, place, ""), "override_air": True,
                            "vertical": round(f["airborne.vertical_on_entry"] * 60, 3), "horizontal": round(-float(f["airborne.horizontal_on_entry"]) * 60, 3),
                            "gravity": round(-f["airborne.gravity_on_entry"] * 3600, 3)})
        return out

    def early(self, number, until):
        """Routes of the first hits: in force up to frame `until` of the attack."""
        rows = {x["posture"]: x for x in self.flights(number)}
        if number == HELD:                                     # carried up with the attacker; no further hit = falls down
            rows = {p: {"posture": p, "guarded": False, "reaction": "kf_held", "override_air": True, "vertical": 3.3, "horizontal": 0, "gravity": 9}
                    for p in ("stand", "crouch", "air", "lying", "rising")}
        when = {"test": "frame < %d" % until}
        return [dict(rows.get(p) or {"posture": p, "guarded": False, "reaction": self.reaction(number, q, "hit_mid"), "override_air": p == "air",
                                     **({"vertical": 3, "horizontal": 0.5, "gravity": 37.8} if p == "air" else {})}, slot="first_" + p, when=when)
                for p, q in (("stand", "stand"), ("crouch", "crouch"), ("air", "air"), ("lying", "stand"), ("rising", "stand"))]

    def opening(self, r):
        """Counter window: hit during it, he takes 1.5 times the damage (see damage_taken in numbers())."""
        m = re.match(r"(\d+)-(\d+)$", r["counter_window"])
        return [("Counter window", {"frames": "%d, %d" % (int(m[1]) - 1, int(m[2]) - 1), "clock": "state", "repeat": "true", "set.window": '"2"'})] if m else []

    def lifts(self, number, place):
        return number in FALLS

    def reaction(self, number, place, other):
        a = B.num(self.react[number][place + "_anim"])
        s = "kf_%s%03d" % ("up_" if self.lifts(number, place) else "", a)
        return s if s in self.reactions else other

    def attacks(self):
        for a, hits in self.ground.items():
            if a in self.shots:
                self.shoot(a)
                continue
            r, last = hits[0], hits[-1]
            total, number = int(r["total"]), int(last["reaction"])
            strength = 0 if number in (0, 3) else 1 if number in (6, 9) else 2 if number in (12, 15) else 3
            low, over = r["level"] == "low", r["level"] == "overhead"
            f = {"active": "%s, %s" % (r["start"], last["end"]), "level": "low" if low else "mid", "hitstop": 4,      # no `targets`: that list would leave out lying victims
                 "reaction": self.reaction(number, "stand", "hit_mid"), "counter_reaction": self.reaction(number, "stand", "hit_mid"),
                 "crouch_reaction": self.reaction(number, "crouch", "hit_low"), "air_reaction": self.reaction(number, "air", "air_hit"),
                 "guard_reaction": "guard_low" if low else "guard_mid", "combat_rules": {"block_stun": GUARD_STUN["stand"][strength]},
                 "hit_sound": ["reel:strike_1", "reel:strike_2", "reel:strike_3"], "guard_sound": ["reel:guard_1", "reel:guard_2"], "counter_sound": "reel:accent",
                 "hit_pushback.speed": "%.3g" % (int(last["push"]) / 100 * 0.12), "hit_pushback.decay": 0.88, "turn.entry": "face", "turn.turns": "all",
                 "wall_impact": "auto", "wall_damage": 0}      # record byte 13: set on all of Terry's but the last hits of a few
            if not low and not over:
                self.both.append(self.name(a))                 # level `any`: blocked standing and crouching
            f["reaction_routes"] = self.flights(number)
            if not self.lifts(number, "stand") and number not in FLOORED and B.num(self.react[number]["stand_anim"]) not in FLIGHT:
                # the game asks whether the victim reaches the wall within 0.2 s; the engine whether it is within 0.65 m of it
                f["reaction_routes"] = [{"slot": "wall_stagger", "posture": "stand", "guarded": False, "near_wall": True, "combo": [None, 4], "reaction": "kf_%d" % WALL_STAGGER}] + f["reaction_routes"]
            first = int(r["reaction"])                          # moves whose first hits do something else than the last (Rising Tackle HP, Power Dunk)
            if first != number:
                f["reaction_routes"] = self.early(first, int(last["start"]) - 2) + f["reaction_routes"]
            if number in FLOORED or B.num(self.react[number]["stand_anim"]) in FLIGHT:      # the game pushes only victims who stand, crouch or lie
                f["guard_pushback.speed"], f["guard_pushback.decay"], f["hit_pushback.speed"] = f["hit_pushback.speed"], 0.88, 0
            safe = re.match(r"(\d+)-(\d+) all", r["invincible"])
            if safe:
                f["body_marks"] = [{"frames": [int(safe[1]), int(safe[2])], "invincible": True, "throwable": False}]
            f["hits_down"] = "true"                            # as in the game: whatever reaches the body on the floor
            lift = number in LIFTS
            f["lying_reaction"], f["lying_face_down_reaction"] = (f["reaction"],) * 2 if lift else (LYING[0][0], LYING[1][0])
            segs = lambda x: segments(x) or [("Spine2", "Spine2", 0.3)]
            boxes = [(int(x["start"]), int(x["end"]), max(1, round(int(x["damage"]) * self.damage)), segs(x), {}) for x in hits]
            stocks = self.stocks(a)
            opening = self.opening(r)
            at = {"frames": "%d, %d" % (int(r["start"]) - 1, total - 1), "clock": "state", "phase": "after_contact"}
            ev = [("Power for a hit", dict(at, when={"landed": True}, **{"gauge_add.power": int(r["meter"])}))] if int(r["meter"]) and not stocks else []
            ev += self.price(stocks) + opening
            label = r["input"] or "chain %d" % a
            self.state(self.name(a), self.anim(a), total, "idle", f, sub="attacks", label=label, events=ev, hits=boxes, says=a)
            self.places.append(self.name(a))

    def need(self, a):
        """What must hold for an attack: its stocks; `single` in the recipe: only while no own wave of this kind is out (<name>_run_chk_<move> -> player_efct_chk)."""
        tests = ["gauge.power >= %d" % (100 * self.stocks(a))] if self.stocks(a) else []
        tests += ["projectile.count.k_%d == 0" % a] if a in self.conf.get("single", []) else []
        return {"test": " && ".join(tests)} if tests else None

    def stocks(self, a):
        return self.conf.get("supers", {}).get(str(a), 0)

    @staticmethod
    def price(stocks):
        return [("Costs %d stock(s)" % stocks, {"frame": 0, "clock": "state", "gauge_add.power": -100 * stocks})] if stocks else []

    def shoot(self, a):
        """A state that sends off waves or geysers. In the recipe (kof.shots): frame, at [forward, up] in metres, radius or box [half sizes], speed in metres a frame,
        frames it lasts, look (model from kofmi_effects.look) and look_at. What stands still gets a second shot that only carries the picture: the hitting one is gone after a hit."""
        rows = self.shots[a]
        total, first = int(rows[0][1]["total"]), rows[0][1]
        out = []
        for spec, r in rows:
            number, low = int(r["reaction"]), r["level"] == "low"
            hit = {"level": "low" if low else "mid", "damage": max(1, round(int(r["damage"]) * self.damage)), "hitstop": 4, "hits_down": True,
                   "reaction": self.reaction(number, "stand", "hit_mid"), "counter_reaction": self.reaction(number, "stand", "hit_mid"),
                   "crouch_reaction": self.reaction(number, "crouch", "hit_low"), "air_reaction": self.reaction(number, "air", "air_hit"),
                   "guard_reaction": "guard_low" if low else "guard_mid", "combat_rules": {"block_stun": GUARD_STUN["stand"][1 if number == 6 else 3]},
                   "reaction_routes": self.flights(number), "hit_sound": ["reel:strike_1", "reel:strike_2", "reel:strike_3"], "guard_sound": ["reel:guard_1", "reel:guard_2"]}
            push = {"speed": round(int(r["push"]) / 100 * 0.12, 4), "decay": 0.88}
            hit["guard_pushback"] = push
            if B.num(self.react[number]["stand_anim"]) not in FLIGHT:
                hit["hit_pushback"] = push
            up = number in LIFTS
            hit["lying_reaction"], hit["lying_face_down_reaction"] = (hit["reaction"],) * 2 if up else (LYING[0][0], LYING[1][0])
            shot = {"frame": spec["frame"] - 1, "bone": self.sheet["root_bone"], "offset": spec["at"], "speed": spec.get("speed", 0), "frames": spec["frames"], "count_group": "k_%d" % a}
            shot.update({"box_half_extents": spec["box"]} if "box" in spec else {"radius": spec["radius"]})
            if not spec.get("speed"):
                shot["phase_sequence.phases"] = [{"moving": False}]
            show = spec.get("look")
            if show:
                self.looks[show] = self.looks.get(show) or E.look(show, os.path.join(self.out, "effects", "shots", show), os.path.join(B.ROOT, self.conf["effects"]))
                picture = {"visual_character": show, "visual_clip": 0}
                if "look_at" in spec:
                    out.append(({"frame": spec["frame"] - 1, "bone": self.sheet["root_bone"], "offset": spec["look_at"], "speed": 0, "radius": 0.01, "frames": self.looks[show],
                                 "phase_sequence.phases": [{"moving": False, "contact_only": True}], **picture}, {"level": "unblockable", "damage": 0}))
                else:
                    shot.update(picture)
            if low:
                out.append((shot, hit))
            else:                                              # level `any`, blocked standing and crouching: one level per shot, so two that share the postures;
                lying = {"opponent": {"stance": ["lying"]}}    # `targets` knows no lying victim: at someone on the floor goes a shot without that list
                out.append((dict(shot, when={"not": lying}), dict(hit, targets=["standing", "airborne"])))
                out.append((dict({k: v for k, v in shot.items() if not k.startswith("visual")}, when={"not": lying}), dict(hit, level="low", guard_reaction="guard_low", targets=["crouching"])))
                out.append((dict(shot, when=lying), hit))
        stocks = self.stocks(a)
        ev = self.price(stocks) + (self.opening(self.rows[a][0]) if a in self.rows else [])
        if not stocks and int(first["meter"]):                 # 5 at the throw (spmeter), the rest when it hits
            ev.append(("Power for a special", {"frame": rows[0][0]["frame"] - 1, "clock": "state", "gauge_add.power": 5}))
        f = {"turn.entry": "face", "turn.turns": "all"}
        self.state(self.name(a), self.anim(a), total, "idle", f, sub="attacks", label=first["input"] or "chain %d" % a, events=ev, says=a)
        p = os.path.join(self.out, "attacks", self.name(a) + ".festate")
        line = lambda kv: "%s = %s" % (kv[0], ", ".join("%g" % x for x in kv[1]) if kv[0] in ("offset", "box_half_extents") else kv[1] if isinstance(kv[1], str) else json.dumps(kv[1]))
        with open(p, "a", encoding="utf-8", newline="\n") as h:
            for i, (shot, hit) in enumerate(out, 1):
                h.write("\n[Projectile %d]\n%s\n\n[ProjectileAttack]\n%s\n" % (i, "\n".join(map(line, shot.items())), "\n".join(map(line, hit.items()))))
        self.places.append(self.name(a))

    def register_looks(self):
        if self.looks:
            self.rules("07-effects.ferules", lambda d: d.setdefault("models", {}).update({k: "effects/shots/%s/fighter.json" % k for k in self.looks}))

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
            f["reaction_routes"] = self.flights(number)
            self.state(self.name(a), self.anim(a), 40, "movement_set_jump_fall", f, sub="attacks", label=hits[0]["input"], says=a,
                       hits=[(int(r["start"]), 40, max(1, round(int(r["damage"]) * self.damage)), segs, {})])
            self.places.append(self.name(a))
            self.air.setdefault(m[1], []).append((BUTTON[m[2]], self.name(a)))

    def throws(self):
        """Close to the opponent: forward or back + HP or HK. `throws` in the recipe: button, thrower, victim (animations), reach in metres,
        break = frames for one of the two punch keys, as for everybody (_shared/throw_breaks.md). The game asks for the distance first (player_throw_chk), so nothing can miss:
        out of reach the same buttons give the normal attack."""
        self.throw_way = []
        self.rules("05-colliders.ferules", lambda d: any(c["name"] == "kof_grab" for c in d) or d.append(
            {"name": "kof_grab", "kind": "hit", "bone": "Spine2", "end_bone": "Spine2", "a": [0, 0, 0], "b": [0, 0, 0], "radius": 0.7}), "colliders")
        for t in self.conf.get("throws", []):
            a, v, dist = pair(self.clips[self.anim(t["thrower"])], self.clips[self.anim(t["victim"])])
            self.clips[a["name"]], self.clips[v["name"]] = a, v
            r = self.rows[t["thrower"]][0]
            hold, held, miss = "k_throw_%d" % t["thrower"], "k_thrown_%d" % t["thrower"], "k_grab_%d" % t["thrower"]
            damage = max(1, round(int(r["damage"]) * self.damage))
            n = self.state(hold, a["name"], fields={"push": "false"}, label="Throw f/b+" + t["button"], says=t["thrower"])
            self.lent(held, v["name"], nxt=t["ends"], fields={"push": "false", "floor_support": "false", "hurtable": "false"}, blend=2)
            if t["ends"] == "k_thrown_fall":                    # the last blow sends the victim flying
                self.lent("k_thrown_fall", self.anim(B.num(self.react[int(r["reaction"])]["stand_anim"])), None, "down_after_air",
                          dict({"stance": "airborne", "airborne.landing": "down_after_air", "floor_support": "false", "push": "false"}, **self.flight(B.num(self.react[int(r["reaction"])]["stand_anim"]))), blend=2)
            from throws import BREAK
            frames = t["break"]
            self.add(hold, ["[Command 0]\ntarget = k_throw_broken\nstart = 1\nend = %d\nexecute = 1\npartner_reaction = hit_mid\nwhen = {\"test\":\"%s\"}\n\n[Input]\n"
                            "directions = 1, 2, 3, 4, 5, 6, 7, 8, 9" % (frames, BREAK[False])])
            f = {"active": "1, 3", "level": "unblockable", "targets": ["standing"], "hitstop": 0, "reaction": "hit_mid", "damage": 0, "throw_needs_hit": "false", "hitboxes": ["kof_grab"],
                 "traits.throw_hit": 1, "turn.entry": "face", "turn.turns": "all",
                 "throw": {"attacker": hold, "victim": held, "anchor": "attacker", "distance": round(dist, 3), "maximum_distance": t["reach"], "damage": damage,
                           "damage_frame": min(int(r["start"]), n - 1), "directions": B.ANY}}
            self.state(miss, a["name"], 4, fields=f, label="Grab f/b+" + t["button"])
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
        # both buttons (or L, R) still held at the end of the step: he walks on sideways, 2.5 cm a frame; the loops themselves have no way in them
        held = "bit(held_buttons, 64) && bit(held_buttons, 16)"
        for step, name, clip, sign in (("sidestep_left", "k_side_in", "side_in", -1), ("sidestep_right", "k_side_out", "side_out", 1)):
            if c[clip] not in self.clips:
                continue
            new = json.loads(json.dumps(self.clips[c[clip]]))
            root = new["tracks"].setdefault("Root", {})
            p0 = (root.get("p") or [[0, 0, 0]])[0]
            root["p"] = [[p0[0] + sign * 2.5 * f, p0[1], p0[2]] for f in range(new["frames"])]
            new["name"] = c[clip] + "_way"
            self.clips[new["name"]] = new
            self.state(name, new["name"], None, name, {"loop": "true", "cycle": "true", "evasive": "true", "turn.entry": "face", "turn.turns": "all"}, label="Sidewalk")
            self.add(name, [route("movement_set_jump", up, 1, n(name))] + self.standing(n(name)) + [route("idle", {"directions": list(range(1, 10))}, 1, n(name), 1, {"test": "!(%s)" % held})])
            self.last.setdefault(step, []).append(route(name, {"directions": list(range(1, 10))}, 25, 26, 25, {"test": held}))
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
        # the game runs from the first frame, stops when the stick is let go, and takes every standing attack out of the run (player_button_act_tbl)
        self.state("movement_set_dash_forward", c["run"], None, "movement_set_dash_forward", {"loop": "true", "cycle": "true"}, label="Run")
        for s in ("movement_set_run", "movement_set_dash_forward"):
            self.add(s, steps(n(s)) + self.throw_routes(n(s)) + self.standing(n(s)) + [route("k_run_jump", up, 1, n(s)), route("movement_set_run_stop", {"directions": [1, 2, 3, 4, 5]}, 1, n(s))])

    def standing(self, end):
        """Every attack that is possible standing, for a state of `end` frames."""
        need = self.need
        rank = lambda a: (-len(self.ground[a][0]["input"].split()), "HP+HK" not in self.ground[a][0]["input"], "+" not in self.ground[a][0]["input"])
        return [route(self.name(a), pad(self.ground[a][0]["input"]), 1, end, 1, need(a)) for a in sorted((a for a, r in self.ground.items() if r[0]["input"]), key=rank)]

    def routes(self):
        need = self.need
        start = sorted((a for a, r in self.ground.items() if r[0]["input"]), key=lambda a: -len(self.ground[a][0]["input"].split()))
        for s in B.STAND:
            n = G.state_frames(self.out, s)
            if n:
                self.add(s, self.standing(n))
        special = [a for a in start if len(self.ground[a][0]["input"].split()) > 1]
        for a, hits in self.ground.items():
            hit, out, early = int(hits[0]["start"]), [], []
            for first, last, how in re.findall(r"(\d+)-(\d+)( after contact)?: supers", hits[0]["cancel"]):
                when = {"test": "contact.landed || contact.blocked"} if how else None
                for b in special:
                    test = " && ".join("(%s)" % x["test"] for x in (when, need(b)) if x)
                    # a press between the contact and the window is kept until the window opens (the engine's freeze eats those frames)
                    begin = min(int(first), hit) if how else int(first)
                    out.append(route(self.name(b), pad(self.ground[b][0]["input"]), begin, int(last), int(first), {"test": test} if test else None))
            if str(a) in self.conf.get("follow", {}):          # goes on by itself after a hit that was not blocked (Buster Wolf's explosion)
                out.append("[Command 0]\ntarget = %s\nstart = %d\nend = %d\nexecute = %d\nwhen = %s\n\n[Input]\ndirections = 1, 2, 3, 4, 5, 6, 7, 8, 9" % (
                    self.name(self.conf["follow"][str(a)]), hit + 1, int(hits[0]["total"]) - 1, hit + 1, json.dumps({"test": "contact.landed"})))
            for c in self.chains:                              # the button counts from `first`, the next attack comes at once after the contact
                if int(c["anim"]) == a and int(c["to"]) in self.ground:
                    inp, ex = pad(c["then"]), max(int(c["first"]), min(hit + 1, int(c["last"])))
                    if c["after_contact"] == "1" and "steps" not in inp:      # `when` of an input is judged at the press; a button before the hit is remembered (numbers())
                        way = "".join(" && early_way == %d" % d for d in inp.get("directions", [])[:1])
                        test = "(contact.landed || contact.blocked) && early_at >= %d && early_at <= %d && bit(early_button, %d)%s" % (int(c["first"]) - 1, int(c["last"]) - 1, inp["buttons"], way)
                        early.append(("directions" not in inp, "[Command 0]\ntarget = %s\nstart = %d\nend = %d\nexecute = %d\nwhen = %s\n\n[Input]\ndirections = 1, 2, 3, 4, 5, 6, 7, 8, 9"
                                      % (self.name(int(c["to"])), ex, int(self.ground[a][0]["total"]), ex, json.dumps({"test": test}))))
                    out.append(route(self.name(int(c["to"])), pad(c["then"]), int(c["first"]), int(c["last"]), max(int(c["first"]), min(hit + 1, int(c["last"]))),
                                     {"test": "contact.landed || contact.blocked"} if c["after_contact"] == "1" else None))
            if out:
                self.add(self.name(a), sorted(out, key=lambda b: ("[Step 2]" not in b, "directions" not in b)) + [b for _, b in sorted(early, key=lambda x: x[0])])

    def numbers(self):
        """Power: three stocks; guard gauge; guard cancels (player_gimpact_button_act: during guard stun, one stock)."""
        self.rules("14-gauges.ferules", lambda d: (d.pop("easy_power", None), d.update(power={"max": 300, "start": 0, "color": [0.3, 0.6, 1.0]},
                   opening={"max": 1, "start": 1},
                   guard={"max": 15, "start": 15, "on_guarded": -1, "color": [0.9, 0.9, 0.3]})), "gauges")

        # guard gauge of the defender: empty = guard break (player_gbreak, animation 360), full again 300 frames after the last blocked attack (ours: "after the last";
        # the game counts 300 frames, from when was not read)
        self.state("k_guard_break", self.anim(360), 33, fields={"push": "false"}, label="Guard broken")

        def callback(rows):
            rows = next(x for x in rows if x["slot"] == 9)["sequence"]
            both = lambda a, b: "bit(held_buttons, {0}) && bit(held_buttons, {1}) && (bit(buttons, {0}) || bit(buttons, {1}))".format(BUTTON[a], BUTTON[b])
            out = lambda buttons, to, way="": {"when": {"guarding": True, "test": "gauge.power >= 100 && %s%s" % (both(*buttons), way)}, "gauge_add": {"power": -100}, "goto": to}
            cancels = [out(("HP", "HK"), self.name(self.conf["guard_cancel"]))] if "guard_cancel" in self.conf else []
            cancels += [out(("LP", "LK"), "k_roll_f", " && input.forward > 0"), out(("LP", "LK"), "k_roll_b", " && input.back > 0")]
            for event in (*cancels,
                          # the victim gets half of the damage as power; the side of a round's first hit gets a stock
                          {"when": {"test": "comfort > 0"}, "gauge_add": {"power": "comfort"}},
                          {"when": {"test": "gauge.opening > 0 && health >= 1 && opponent.health < 1"}, "gauge_add": {"power": 100}, "gauge_set": {"opening": 0}},
                          {"when": {"test": "gauge.opening > 0 && health < 1"}, "gauge_set": {"opening": 0}},
                          {"when": {"test": "gauge.guard <= 0"}, "gauge_set": {"guard": 15}, "goto": "k_guard_break"},
                          {"when": {"test": "guard_rest == 1"}, "gauge_set": {"guard": 15}}):
                rows.insert(0, {"op": "event", "event": event})
        self.rules("03-actor_callbacks.ferules", callback, "actor_callbacks")

        def scaling(d):
            f = d["functions"].setdefault("outgoing_air", {"vars": {}})
            f["damage_dealt"] = [{"when": {"test": "value > 0 && combo.hits %s %d" % (">=" if i == len(CURVE) - 1 else "==", i)}, "value": "max(1, int(value * %d / 100 + 0.5))" % p}
                                 for i, p in enumerate(CURVE)]
            # the last attack button pressed during this move: at which frame, which one, with which direction (for chains, see routes())
            d["functions"]["kof"] = {"on_guarded": [{"set": {"guard_rest": "300"}}], "damage_taken": [{"when": {"test": "value > 0 && window > 0"}, "value": "int(value * 1.5 + 0.5)"}], "vars": {"window": 0, "guard_rest": 0, "hp_last": 1, "comfort": 0, "early_at": 0, "early_button": 0, "early_way": 5}, "per_frame": [
                {"set": {"comfort": "max(0, hp_last - health) * %.5g" % (100 / self.damage / 2)}}, {"set": {"hp_last": "health"}},
                {"when": {"test": "guard_rest > 0"}, "set": {"guard_rest": "guard_rest - 1"}}, {"when": {"test": "window > 0"}, "set": {"window": "window - 1"}},
                {"when": {"test": "state.entered && frame < 2"}, "set": {"early_at": "0", "early_button": "0"}},
                {"when": {"test": "frame > 0 && (%s)" % " || ".join("bit(buttons, %d)" % b for b in BUTTON.values())},
                 "set": {"early_at": "frame", "early_button": "buttons", "early_way": "input.down ? 2 : input.forward ? 6 : input.back ? 4 : input.up ? 8 : 5"}}]}
        self.rules("13-functions.ferules", scaling)
        if self.voice:
            self.voices()


def last(out, s):
    """Called when the body shapes are final. Invincible single parts: in those frames the body consists of the other parts only."""
    with open(os.path.join(out, "internal", "rules", "05-colliders.ferules"), encoding="utf-8") as f:
        body = [{k: v for k, v in c.items() if k != "kind"} for c in json.load(f)["data"]["colliders"] if c["kind"] == "hurt"]
    plain = lambda x: x.lower().replace(" ", "").replace("_", "")
    for a, hits in s.rows.items():
        windows, at = [], 0
        for part in hits[0]["invincible"].split(";"):
            m = re.match(r"\s*(\d+)-(\d+) (?!all)(.+)", part)
            if m:
                gone = {plain(x) for x in m[3].split()}
                first, at = max(int(m[1]), at + 1), int(m[2])
                windows.append({"active": [first, at], "shapes": [c for c in body if plain(c["bone"]) not in gone]})
        p = os.path.join(out, "attacks", s.name(a) + ".festate")
        if windows and os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                text = f.read()
            G.write(p, re.sub(r"(?m)^(next = .*)$", lambda k: k[1] + "\nhurt_windows = " + G.jdump(windows), text, count=1))


def build(out, sheet, folder, clips, damage, beast=False, human=None):
    s = System(out, sheet, folder, clips, damage)
    s.numbers()
    s.reactions_()
    s.attacks()
    s.air_attacks()
    s.throws()
    s.routes()
    s.movement()
    s.register_looks()
    s.finish()
    B.movelist(s)
    F.set_labels(out, D.both_heights(out, s.both))
    return s
