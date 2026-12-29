"""Bloody Roar's rules for FightingEngine: moves, strings, stun, launches, guard, throws, beast form. Called by
05_generate/tools/build_character.py when the recipe's block "sheet" has "system": "games/bloody_roar_extreme/tools/bre_system.py".

Reads the tables of make_table.py (moves.csv, strings.csv, throws.csv, voices.csv in the character's folder) and the recipe block "sheet.bre".
The rules themselves are explained in games/bloody_roar_extreme/system_mechanics.md; the numbers here are the game's unless marked "ours".

States: a_* = Alice-like fighter's own moves (a_<id>, second copies a_<id>_2 where a string goes on differently), br_* = reactions lent
to the opponent, b_* = the same states in beast form.
"""
import csv
import json
import math
import os
import re
import shutil

import gen_fe as G
import tekken_defence as T
import tekken_floor as F
import tekken_heat as H

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
P, B, K, BG = 64, 32, 16, 128                     # buttons on the pad: 1 2 3 4
LEFT, RIGHT, HYPER = 4, 8, 1                      # added buttons 3 4 1 (keys Z X A): sidestep into the screen, out of it (the same keys as every other fighter), Hyper Beast
BUTTON = {"P": P, "B": B, "K": K, "G": BG}
ANY = [1, 2, 3, 4, 5, 6, 7, 8, 9]
FPS = 60
GRAVITY = 0.0048828 * FPS * FPS                   # m/s2
UNIT = 10000                                      # full health in the variables grey, hp_last
BAR, FULL = 7680, 15359                           # one bar of the beast gauge, two bars
# states in which every standing attack is possible
STAND = ["idle", "guard_ready", "movement_set_walk_forward", "movement_set_walk_forward_start", "movement_set_walk_forward_stop",
         "movement_set_walk_back", "movement_set_walk_back_start", "movement_set_walk_back_stop", "movement_set_run_stop",
         "movement_set_run_stop_l", "movement_set_crouch", "movement_set_crouch_start", "movement_set_crouch_end",
         "movement_set_crouch_end_back", "movement_set_crouch_end_forward"]
BACK = ["movement_set_turn_idle", "movement_set_turn_crouch", "movement_set_unturn"]
SPAN = {"UpperArm": "ForeArm", "ForeArm": "Hand", "Thigh": "Shin", "Shin": "Foot"}
SIZE = {"high": [(12, "cmn_0064", 16), (18, "cmn_0065", 21), (999, "cmn_0066", 26)],
        "mid": [(12, "cmn_0067", 16), (18, "cmn_0068", 21), (999, "cmn_0069", 26)],
        "low": [(12, "cmn_0070", 16), (18, "cmn_0071", 21), (999, "cmn_0072", 26)],
        "crouch": [(12, "cmn_0073", 16), (18, "cmn_0074", 21), (999, "cmn_0075", 26)]}


def num(x, d=0):
    return int(float(x)) if str(x).strip() else d


def table(folder, name):
    with open(os.path.join(folder, name), encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


# ------------------------------------------------------------------------------------------------ inputs
def pad(text):
    """'2 3 6 P' -> steps, '6P' -> direction and button, 'P+K+B' -> buttons"""
    text = text.strip()
    if text == "2 8K":
        text = "2 8 K"
    if " " in text:
        parts = text.split()
        steps = [{"directions": [int(p)]} for p in parts[:-1]]
        steps[-1]["buttons"] = BUTTON[parts[-1]]
        return {"window": 10 * len(steps), "steps": steps}
    m = re.fullmatch(r"(\d?)([PKBG+]+)", text)
    b = 0
    for x in m.group(2).split("+"):
        b |= BUTTON[x]
    d = {"8": [7, 8, 9]}.get(m.group(1), [int(m.group(1))] if m.group(1) else [])
    return dict({"directions": d} if d else {}, buttons=b)


def press(target, inp, start=1, end=1, execute=1, when=None):
    """Route for the game's own buttons (exact press)."""
    return G.command_block(0, {"target": target, "start": start, "end": end, "execute": min(execute, end) if execute > end else execute,
                               "input": inp, "when": when or {}})


def raw(target, inp, start=1, end=1, execute=1, when=None):
    return F.route(target, start, end, inp, dict({"back_turned": False}, **(when or {})), execute)


# ------------------------------------------------------------------------------------------------ clips made from the game's
BODY, FLIGHT = 0.8, 43                            # height of the body when it is hit (m), frames over which the clip lets it down


def from_body(clip, name):
    """A tumble clip that starts at body height. The game moves the fighter's origin up to the body at a launch; FightingEngine
    throws the origin from the floor. So the clip holds the body up at first and lets it down evenly while the origin flies."""
    out = json.loads(json.dumps(clip))
    out["name"] = name
    t = out["tracks"]["HipMove"]
    p, n = t["p"], clip["frames"]
    t["p"] = [[p[min(i, len(p) - 1)][0] + BODY * 100 * max(0, 1 - i / FLIGHT), *p[min(i, len(p) - 1)][1:]] for i in range(n)]
    return out


def victim(clip, name, turned=False):
    """The clip of someone who is thrown. The game puts both fighters on one spot and moves the victim's body away inside the clip;
    FightingEngine wants the distance as a number and the way in the root. Returns (clip, distance in metres)."""
    out = json.loads(json.dumps(clip))
    out["name"] = name
    hip, way = out["tracks"]["HipMove"], out["tracks"]["Travel"]
    n, at = clip["frames"], lambda p, i: p[min(i, len(p) - 1)]
    first = at(hip["p"], 0)[1] + at(way["p"], 0)[1]
    way["p"] = [[at(way["p"], i)[0], at(way["p"], i)[1] + at(hip["p"], i)[1] - first, at(way["p"], i)[2]] for i in range(n)]
    hip["p"] = [[at(hip["p"], i)[0], 0, at(hip["p"], i)[2]] for i in range(n)]
    return out, abs(first) / 100


def lands_on_back(clip, clips):
    """Does the clip end like the lying pose face up (103) or face down (104)?"""
    end = lambda c: c["tracks"]["HipMove"]["q"][-1]
    like = lambda n: abs(sum(a * b for a, b in zip(end(clip), end(clips[n]))))
    return like("cmn_0103") >= like("cmn_0104")


def no_side(clip, name):
    out = json.loads(json.dumps(clip))
    out["name"] = name
    t = out["tracks"]["Travel"]
    t["p"] = [[x, y, 0] for x, y, z in t["p"]]
    return out


# ------------------------------------------------------------------------------------------------ states
def text_of(name, frames, nxt, fields, events=(), hits=(), travel=(), note="", sounds=()):
    """One .festate file. fields override the defaults; hits = [(first, last, damage, segments, extra)], travel = [(start, end, side, forward)]."""
    base = {"free": "false", "push": "true", "floor_support": "true", "movement_fallback": "stay"}
    base.update(fields)
    L = [G.HEADER_STATE.replace("(gen_fe.py)", "(bre_system.py)") + "[State %s]" % name] + (["; " + note] if note else [])
    L += ["frames = %d" % frames, "next = %s" % nxt] + ["%s = %s" % (k, G.jdump(v) if isinstance(v, (dict, list)) else v) for k, v in base.items() if v is not None]
    for i, (a, b, dmg, segs, extra) in enumerate(hits, 1):
        L += ["", "[Hit %d]" % i, "active = %d, %d" % (a, b), "damage = %d" % dmg] + ["%s = %s" % kv for kv in extra.items()]
        for j, (bone, end, r) in enumerate(segs, 1):
            L += ["", "[Segment %d]" % j, "name = s%d_%d" % (i, j), "bone = %s" % bone, "end_bone = %s" % end, "a = [0, 0, 0]", "b = [0, 0, 0]", "radius = %.3g" % r]
    for i, (a, b, side, fwd) in enumerate(travel, 1):
        L += ["", "[Travel %d]" % i, "start = %d" % a, "end = %d" % b, "velocity = %.5g, %.5g" % (side, fwd), "space = entry", "root = replace"]
    for i, (frame, sound) in enumerate(sounds, 1):
        L += ["", "[Sound %d]" % i, "frame = %d" % frame, "sound = %s" % sound]
    return H.events("\n".join(L) + "\n", events)


def segments(bones):
    """'L_Hand:76 L_ForeArm:76' (radius in mm) -> lines along the limbs. The radius gets 3 cm more: FightingEngine tests only the frames' poses. (ours)"""
    out = []
    for x in bones.split():
        bone, r = x.split(":")
        side, _, part = bone.rpartition("_")
        end = (side + "_" + SPAN[part]) if part in SPAN else bone
        out.append((bone, end, int(r) / 1000 + 0.03))
    keep = [s for s in out if s[0] != s[1] or not any(o != s and o[1] == s[0] for o in out)]
    return list(dict.fromkeys(keep))


class System:
    def __init__(self, out, sheet, folder, clips, damage, beast=False, human=None):
        self.beast, self.human = beast, human or clips     # human: the first form's clips; whoever is thrown moves with those
        self.out, self.sheet, self.folder, self.clips, self.damage = out, sheet, folder, clips, damage
        self.conf = sheet.get("bre", {})
        self.others = sheet.get("vs_other_games", {"deals": 1, "takes": 1})       # an opponent from another game counts as this game's average fighter
        self.moves = {int(r["id"]): r for r in table(folder, "moves.csv")}
        self.strings = table(folder, "strings.csv")
        # frames of the high and low crush: not in the script of the game, so from the wiki; the table may be missing
        self.body = {r["id"]: r for r in table(folder, "body_frames.csv")} if os.path.exists(os.path.join(folder, "body_frames.csv")) else {}
        self.throws = table(folder, "throws.csv")
        self.first, self.last, self.labels, self.put, self.used, self.reactions = {}, {}, {}, [], set(), []
        self.both = []
        self.voice = sheet.get("voice")                    # {folder: extracted .wav files, hurt/heavy/ko: lists of file numbers}
        self.calls = {}
        for r in table(folder, "voices.csv") if self.voice else []:
            if r["form"] in ("any", "beast" if beast else "human"):
                self.calls.setdefault(int(r["action"]), []).append((int(r["frame"]), self.sound(int(r["voice"]))))
        # {folder, hit: [[power up to, number], ...], slam, guard: [numbers], fall, step: [left, right], dash, swing: [small, middle, big, ...]} = files effect_NN.wav
        self.effects = sheet.get("effects")
        for r in table(folder, "effects.csv") if self.effects else []:
            kind, n = int(r["kind"]), int(r["number"])
            e = self.effects
            file = {0: lambda: n, 2: lambda: e["swing"][min(n, len(e["swing"]) - 1)], 5: lambda: e["dash"], 8: lambda: e["step"][n % 2], 9: lambda: e["fall"]}.get(kind, lambda: None)()
            if file is not None:
                self.calls.setdefault(int(r["action"]), []).append((int(r["frame"]), "fx:effect_%02d" % file))
        for c in self.calls.values():
            c.sort()

    # -------------------------------------------------------------------------------------------- small helpers
    def frames(self, clip):
        return self.clips[clip]["frames"]

    def state(self, name, clip, frames=None, nxt="idle", fields=None, sub="states", label="", blend=4, says=None, **kw):
        """says: number of the original's action, for its voice calls."""
        n = frames or self.frames(clip)
        F.put_state(self.out, sub, name, text_of(name, n, nxt, fields or {}, note=label, sounds=[c for c in self.calls.get(says, []) if c[0] <= n], **kw))
        self.clip(name, clip, blend)
        self.put.append(name)
        if label:
            self.labels[name] = label
        return n

    def clip(self, name, clip, blend=4):
        if clip not in self.clips:
            raise SystemExit("no clip %s (state %s)" % (clip, name))
        self.used.add(clip)
        F.put_clip(self.out, name, 'clip = "%s"\nblend_frames = %d' % (clip, blend))

    def add(self, state, routes, last=False):
        (self.last if last else self.first).setdefault(state, []).extend(routes)

    def lent(self, name, clip, frames=None, nxt="idle", fields=None, **kw):
        self.state(name, clip, frames, nxt, fields, sub="reactions", **kw)
        self.reactions.append(name)

    # -------------------------------------------------------------------------------------------- strings
    def mv(self, n):
        """Clip of a movement; the beast's own ones are numbered 200 higher."""
        own = "ali_%04d" % (n + 200)
        return own if self.beast and own in self.clips else "ali_%04d" % n

    def tree(self, beast):
        """{(ids so far): [(input, move, until, starts)]} for one form."""
        kids = {}
        for r in self.strings:
            path, move = tuple(int(x) for x in r["after"].split()), int(r["move"])
            row = self.moves.get(move)
            if not row or (row["form"] == "beast" and not beast):
                continue
            last = self.moves[path[-1]]
            n = num(last["frames"])
            until = n if r["until"] in ("end", "") else min(n, num(r["until"]))
            starts = num(r["starts"], num(last["end"], 1) + 1)
            item = (r["input"], move, until, max(1, min(n, starts - 1)))      # `execute` = last frame of the old move, `starts` = first frame of the new one
            have = kids.setdefault(path, [])
            if item not in have:
                have.append(item)
        lists, todo = {k: list(v) for k, v in kids.items()}, [(p[0],) for p in kids]
        while todo:                          # a list also counts when its first move came out inside another string: P,K then goes on like K (P,K,P,2K)
            path = todo.pop()
            if path[-1] not in path[:-1] and self.moves[path[0]]["from"] != "air":       # air attacks: only as listed, their lists would go round in circles
                for i in range(1, len(path)):
                    for item in lists.get(path[i:], []):
                        have = kids.setdefault(path, [])
                        if item[0] not in [x[0] for x in have]:                          # the string's own list goes first
                            have.append(item)
            todo += [path + (x[1],) for x in kids.get(path, []) if len(path) < 12]
        return kids

    def names(self, kids, pre="a_"):
        """State per place in the strings; one state for every place from which the same moves follow."""
        seen, count, out = {}, {}, {}

        def walk(path):
            sub = tuple(sorted((i, u, s, walk(path + (m,))) for i, m, u, s in kids.get(path, [])))
            key = (path[-1], sub)
            if key not in seen:
                count[path[-1]] = count.get(path[-1], 0) + 1
                seen[key] = "%s%d%s" % (pre, path[-1], "_%d" % count[path[-1]] if count[path[-1]] > 1 else "")
                out[seen[key]] = path
            return seen[key]
        return walk, out

    # -------------------------------------------------------------------------------------------- one attack
    def hits_of(self, r, beast):
        """[(first, last, power, stun)] in the game's units."""
        if not r["start"]:
            return []
        p = num(r["damage_beast"], num(r["damage"])) if beast else num(r["damage"])
        s = num(r["stun_beast"], num(r["stun"])) if beast else num(r["stun"])
        out = [(num(r["start"]), num(r["end"]), p, s)]
        out = [(a, min(b + 1, num(r["frames"])), p, s) for a, b, p, s in out]        # one frame more: some touch for a single frame (ours)
        for x in r["more_hits"].split():
            m = re.fullmatch(r"(\d+)-(\d+):(\d+)/(\d+)", x)
            out.append(tuple(int(g) for g in m.groups()))
        rows = []
        for a, b, p, s in sorted(out):                                             # FightingEngine: one after the other
            a = max(a, rows[-1][1] + 1 if rows else 1)
            if a <= b:
                rows.append((a, b, p, s))
        return rows

    def by_hit(self, hits, k):
        """Formula for a number that differs between the hits of one move."""
        f = str(hits[-1][k])
        for h, nxt in list(zip(hits, hits[1:]))[::-1]:
            f = "(frame < %d ? %d : %s)" % (nxt[0] - 1, h[k], f)
        return f

    def attack(self, name, r, beast, nxt="idle", air=False):
        n, lvl, hits = num(r["frames"]), r["level"], self.hits_of(r, beast)
        flags, effect, counter = r["flags"].split(), r["effect"], r["counter"]
        if beast and "break_beast" in flags:
            flags.append("break")
        f, ev = {}, []
        own = self.body.get(r["id"], {}) if name[2:].split("_")[0] == r["id"] else {}      # not for moves made from another one (burst, rising kick)
        spans = {k: [(int(a), int(b) if b != "end" else n) for a, b in (x.split("-") for x in own.get(k, "").split())]
                 for k in ("high_crush", "low_crush", "airborne")}
        marks, crush = G.crush(airborne=[] if air else spans["airborne"], no_high=spans["high_crush"], no_low=[(1, n)] if air else spans["low_crush"])
        if marks:
            f["body_marks"] = marks
        ev += crush
        if air:
            f.update({"stance": "airborne", "airborne.landing": "movement_set_jump_land", "push": "false", "floor_support": "false"})
            nxt = "movement_set_jump_fall"
        label = r["name"]
        f.update({"turn.entry": "face", "turn.turns": "all",
                  "turn.phases": [{"mode": "track", "until_active": True, "rate": 3, "budget": 180, "cone": 120, "lose_evading": False}]})
        if not hits:
            self.state(name, r["clip"], n, nxt, f, "attacks", label, says=num(r["id"]))
            return n
        power, stun = self.by_hit(hits, 2), self.by_hit(hits, 3)
        form = "1" if beast else str(self.conf.get("attack_human", 0.75))
        scale = "max(20, 100 - (combo.hits > 0 ? br_sum : 0)) / 100"
        oiuchi = "oiuchi" in flags
        legs = beast and r["limb"] == "kick"                         # Alice's "Power Legs" in Hyper Beast
        kicks = " * (hyper > 0 ? 1.75 : 1)" if legs else ""
        size = max(h[3] for h in hits)
        react = {k: "br_%s_%d" % (k, next(i for i, x in enumerate(v, 1) if size <= x[0])) for k, v in SIZE.items()}
        body = react["low" if lvl == "low" else "high" if lvl == "high" else "mid"]
        push = (size * 96 + 2048) / 32768 * 500 / 650
        special = {"trip": "br_trip", "down": "br_trip", "slam": "br_slam", "stagger": "br_stagger"}
        f.update({"active": "%d, %d" % (hits[0][0], hits[-1][1]), "level": {"any": "mid"}.get(lvl, lvl),
                  "targets": ["standing", "airborne"] if lvl == "high" else ["standing", "crouching", "airborne"], "hitstop": self.conf.get("hitstop", 0),
                  "reaction": special.get(effect, body), "counter_reaction": special.get(counter or effect, body), "crouch_reaction": special.get(effect, react["crouch"]),
                  "crouch_counter_reaction": special.get(counter or effect, react["crouch"]), "air_reaction": "br_float",
                  "guard_reaction": {"high": "guard_high", "low": "guard_low"}.get(lvl, "guard_mid"),
                  **self.hit_sounds(effect, hits), "counter_sound": "reel:accent",
                  "hit_pushback.speed": "%.3g" % push, "hit_pushback.decay": 0.8125, "guard_pushback.speed": "%.3g" % push, "guard_pushback.decay": 0.8125,
                  "traits.power": hits[0][2],                                       # below: how much a crash wears a breakable wall (100 = a normal one)
                  "wall_impact": "auto", "wall_damage": round(self.conf.get("wall_per_damage", 5) * sum(h[2] for h in hits) * self.damage * float(form))})
        if lvl == "any":
            self.both.append(name)                                    # blocked standing and crouching: build() makes the low version
        for trait, on in (("low_hit", lvl == "low"), ("guard_break", "break" in flags), ("no_guard", lvl == "unblockable")):      # what a guard attack loses to
            if on:
                f["traits." + trait] = 1
        if num(r["id"]) in self.GUARD_ATTACK:                         # light guard on the upper body while the move winds up: no damage, the move goes on
            f["hit_rules"] = [{"without_traits": ["low_hit", "throw_hit", "guard_break", "no_guard"], "frames": list(self.GUARD_ATTACK[num(r["id"])]), "refuse": "hit"}]
        if oiuchi or lvl == "low":
            f.pop("targets")
            f.update({"hits_down": "true", "lying_reaction": "down_hit", "lying_face_down_reaction": "down_prone_hit"})
        # stun: the game's formula, scaled by the combo so far; the engine takes it as the length of the reaction
        long = {"br_stagger": 60}.get(special.get(effect), 0)
        hs = "max(16, int(%s * (hit.counter%s ? 1.195 : 1) * %s) + 6)" % (stun, " || hyper > 0" if legs else "", scale)
        if counter and special.get(counter) == "br_stagger":
            hs = "hit.counter ? 60 : %s" % hs
        heavy = "(opponent.gauge.heavy > 0 || opponent.input.back > 0)"
        f["combat_rules"] = {"block_stun": "%s ? max(13, %s + 9) : %s" % (
            heavy, stun, "50" if "break" in flags else ("hyper > 0 ? 50 : " if legs else "") + "max(10, min(24, int(%s / 2) + 5))" % stun)}
        knock = effect in ("trip", "down", "slam", "launch", "blow") or counter in ("trip", "down", "slam", "launch", "blow")
        if not long and effect not in ("trip", "down", "slam", "launch", "blow"):
            f["combat_rules"]["hit_stun"] = hs if not knock else "hit.counter ? 0 : %s" % hs
        if knock and counter:                                       # a number of 0 would mean no stun at all: only the plain reaction gets one
            f["combat_rules"]["hit_stun"] = hs
        if beast:
            chip = "opponent.health * 100 > 2 ? max(1, int(%s * 0.1 * %.4g + 0.5)) : 0" % (power, self.damage)
            crush = "" if not ("break" in flags or legs) else "!%s%s ? max(1, int(%s * %.4g + 0.5)) : " % (heavy, "" if "break" in flags else " && hyper > 0", power, self.damage / 2)
            f["combat_rules"]["guard_damage"] = crush + chip
        # flights
        routes = []

        def fly(slot, reaction, up, back, **when):
            v = math.sqrt(max(0, 2 * GRAVITY * up))
            t = v / GRAVITY + math.sqrt(2 * (up + BODY) / GRAVITY)          # from body height to the floor
            if when.get("posture") != "air":
                v += BODY / t                                              # see from_body()
            routes.append(dict({"slot": slot, "guarded": False, "reaction": reaction, "override_air": True, "vertical": round(v, 3),
                                "horizontal": round(back / t, 3), "gravity": round(GRAVITY, 3)}, **when))
        turn = "spin" if num(r["id"]) in self.SPINS else "launch"
        way = {"launch": lambda s, w: fly(s, "br_re" + turn if w.get("posture") == "air" else "br_" + turn, *[float(x) for x in (r["launch"] or "0.78/0.80").split("/")], **w),
               "blow": lambda s, w: fly(s, "br_reblow" if w.get("posture") == "air" else "br_blow", 0.35, 2.4, **w)}              # ours: distance of a blow (BUTT) is not read
        if counter in way:
            way[counter]("counter", {"counter": True, "posture": "stand"})
        if effect in way:
            way[effect]("fly_air", {"posture": "air"})
            for posture in ("stand", "crouch"):
                way[effect]("fly_" + posture, {"posture": posture})
        elif effect in ("slam", "down", "trip"):                                    # in the air: driven to the floor (ours)
            routes.append({"slot": "drop", "posture": "air", "guarded": False, "reaction": "br_float", "override_air": True, "vertical": -4.0,
                           "horizontal": 1.0, "gravity": round(GRAVITY, 3)})
        if effect not in way:
            if beast:                                               # Hyper Beast, "Consecutive Hit": stun counts double against an opponent in the air, so the push is stronger
                more = (2 * size * 96 + 2048) / (size * 96 + 2048)
                fly("air_hyper", "br_float", 0.14 * more ** 2, 0.3 * more ** 2, posture="air", when={"test": "hyper > 0"})
            fly("air", "br_float", 0.14, 0.3, posture="air")                        # ours: a plain hit lifts a falling body a little
        f["reaction_routes"] = routes
        if "break" in flags or legs:
            f["on_hit_if"] = [{"when": {"hit": {"guarded": True}, "test": "!" + heavy + ("" if "break" in flags else " && hyper > 0")}, "guard_break": True, "guard_reaction": "br_crush",
                               "guard_damage": max(1, round(hits[0][2] * self.damage * float(form) / 2))}]
        # what the move does to the counters, once for each hit
        for i, (a, b, p, s) in enumerate(hits):
            until = max(a - 1, hits[i + 1][0] - 2) if i + 1 < len(hits) else n - 1
            when = lambda how: {"frames": "%d, %d" % (a - 1, until), "clock": "state", "phase": "after_contact", "when": {how: True}}
            # the length of the reaction for a victim who is a beast of this game (see beast_stun)
            if "hit_stun" in f["combat_rules"]:
                ev.append(("Stun for a transformed opponent", dict(when("landed"), **{"gauge_set.given": '"%s"' % hs.replace("combo.hits > 0", "combo.hits > 1").replace("hit.counter", "0 > 1")})))
            ev.append(("Block stun for a transformed opponent", dict(when("guarded"), **{"gauge_set.given": '"%s"' % f["combat_rules"]["block_stun"]})))
            twice = " * (hyper > 0 && opponent.air.height > 0.05 ? 2 : 1)" if beast else ""       # the same rule: the stun is part of the sum
            ev.append(("Damage scaling: sum so far", dict(when("landed"), **{"set.br_sum": '"combo.hits <= 1 ? %d : br_sum + int(%d%s * max(20, 100 - br_sum) / 100)"' % (p, s, twice)})))
            if beast:
                ev.append(("Air cancel: a hit landed", dict(when("landed"), **{"gauge_set.touch": 30})))
                continue
            boost = "(health < 0.2 ? 3 : 1)"
            ev.append(("Beast gauge: a hit", dict(when("landed"), **{"gauge_add.beast_gauge": '"%d * (1 + 0.125 * max(0, combo.hits - 1)) * %s"' % (30 * p, boost)})))
        text_hits = [(a, b, 1, segments(r["bones"]), {}) for a, b, p, s in hits]
        # damage: the game's formula; at least 1
        back = " * (opponent.body.opponent_sector == 2 ? 1.195 : 1)"                        # hit from behind
        floor = " * (hit.body_height < 0.35 ? 0.75 : 1)" if lvl == "low" else ""             # on the ground, not made for it
        whole = "1" if oiuchi else "(hit.counter ? 1.195 : 1) * %s%s%s%s" % (scale, kicks, back, floor)
        f["combat_rules"]["damage"] = "max(1, int(%s * %.5g * %s * %s * (opponent.gauge.takes > 0 ? 1 + opponent.gauge.takes / 100 : %.4g) + 0.5))" % (power, self.damage, form, whole, self.others["deals"])
        # `damage_taken` (other fighters' hits) is skipped when the attacker has such a formula, so another Bloody Roar fighter's factor comes from the gauge
        if "drive" in flags:
            f.update(self.drive(num(r["id"])))
            ev += [("Beast Drive: takes the whole gauge", {"frame": 0, "clock": "state", "set.drive": '"gauge.beast_gauge / %d"' % BAR}),
                   ("Beast Drive: gauge empty", {"frame": 1, "clock": "state", "when": {"test": "hyper <= 0"}, "gauge_set.beast_gauge": 0}),
                   ("After it: human again", {"frame": n - 1, "clock": "state", "set.beast": '"hyper > 0 ? 1 : 0"'})]
        if num(r["id"]) in self.HIT_GRABS and name == self.pre + r["id"]:
            f.update(self.hit_grab(num(r["id"])))
            ev.append(("Blocked: she bounces off over the opponent", dict(when("guarded"), goto=self.pre + "over_%s" % r["id"])))
        self.state(name, r["clip"], n, nxt, f, "attacks", label, events=ev, hits=text_hits, says=num(r["id"]))
        return n

    SPIN = (4, 25)                                                    # quick recovery: once around, not before this frame
    GUARD_ATTACK = {275: (1, 25)}                                    # move: frames with the light guard (wiki); one move per fighter, Alice's is 214P
    SPINS = (183, 272, 279)                                         # launches without air recovery (wiki "Spinfall": running B, 236P, the third 214K kick)
    HIT_GRABS = {226: 394}                                           # move: throw that follows a hit on an opponent on the ground (8B; found by its clips, 35 and 50 frames)

    HIT_GRABS_BLOCKED = {226: 489}                                   # clip the script plays when it is blocked

    def hit_grab(self, move):
        """A strike that goes on as a throw: she lands behind the opponent and is free first. The damage is the strike's."""
        i = self.HIT_GRABS[move]
        r = next(x for x in self.throws if int(x["action"]) == i)
        grab, held = "b_grab_%d" % i, "b_victim_%d" % i
        c, dist = victim(self.human[r["victim_clip_file"]], "br_" + held)
        self.clips[c["name"]] = self.human[c["name"]] = c
        self.state(grab, r["clip_file"], label=self.moves[move]["name"] + ", over the opponent", says=i, fields={"push": "false"})
        self.lent(held, c["name"], fields={"push": "false", "floor_support": "false"}, blend=2)
        self.state(self.pre + "over_%d" % move, "ali_%04d" % self.HIT_GRABS_BLOCKED[move], label=self.moves[move]["name"] + ", blocked", fields={"push": "false"})
        t = {"attacker": grab, "victim": held, "anchor": "attacker", "distance": round(dist, 3), "maximum_distance": 3.0, "damage": 0, "damage_frame": 1, "directions": ANY}
        return {"throw": t, "throw_options": [dict(t, order=1, when={"opponent": {"stance": ["standing", "crouching"]}})], "throw_needs_hit": "true"}

    DRIVES = {286: (391, 100), 287: (392, 70)}                       # move: (throw that follows a hit, its power)

    def drive(self, move):
        i, power = self.DRIVES[move]
        r = next(x for x in self.throws if int(x["action"]) == i)
        grab, held = "b_drive_%d" % i, "b_victim_%d" % i
        c, dist = victim(self.human[r["victim_clip_file"]], "br_" + held)
        self.clips[c["name"]] = self.human[c["name"]] = c
        n, h = self.frames(r["clip_file"]), [x[0] for x in c["tracks"]["HipMove"]["p"]]
        falls = h[-1] < 30
        at = min(n - 2, c["frames"] - 30, max(30, max(k for k in range(1, len(h)) if h[k - 1] >= 22 > h[k]) if falls and min(h) < 22 else c["frames"] * 2 // 3))
        pts = lambda x: x * self.damage                              # percent of full health
        more = "%.5g * drive" % (pts(0.2 * power) / 100)
        self.state(grab, r["clip_file"], label="Beast Drive", says=i, fields={"push": "false", "body_marks": [{"frames": [1, n], "invincible": True}]}, events=[
            ("Damage that grows with the gauge", {"frame": at - 1, "clock": "state", "opponent_health_add": '"0 - min(max(0, opponent.health - 0.01), %s)"' % more}),
            ("As much blue health comes back", {"frame": at, "clock": "state", "health_add": '"min(grey / %d, %.5g + %s)"' % (UNIT, pts(0.7 * power) / 100, more)}),
            ("After it: human again", {"frame": n - 1, "clock": "state", "set.beast": '"hyper > 0 ? 1 : 0"'})])
        self.lent(held, c["name"], nxt=("down" if lands_on_back(c, self.human) else "down_prone") if falls else "idle",
                  fields={"push": "false", "floor_support": "false", "hurtable": "false"}, blend=2)
        t = {"attacker": grab, "victim": held, "anchor": "attacker", "distance": round(dist, 3), "maximum_distance": 3.0,
             "damage": max(1, round(pts(0.7 * power))), "damage_frame": at, "directions": ANY}
        return {"throw": t, "throw_options": [dict(t, order=1)], "throw_needs_hit": "true"}

    # -------------------------------------------------------------------------------------------- all attacks of one form
    def attacks(self, beast=False):
        pre = self.pre = "b_" if beast else "a_"
        kids = self.tree(beast)
        walk, places = self.names(kids, pre)
        ctx = {}
        for i, r in sorted(self.moves.items()):
            if r["from"] and (beast or r["form"] != "beast"):
                ctx.setdefault(r["from"], []).append((r, walk((i,))))
        for paths in list(kids):
            walk((paths[0],))
        motions = sorted([(pad(x), s, r) for r, s in ctx.get("motion", []) for x in r["input"].split(" | ")], key=lambda m: -len(m[0].get("steps", [])))
        self.motions = lambda end, execute=1, start=1, but=None: [press(s, i, start, end, execute, self.drive_test(r)) for i, s, r in motions if s != but]
        self.ctx = ctx
        for name, path in places.items():
            r = self.moves[path[-1]]
            air = r["from"] == "air"
            n = self.attack(name, r, beast, air=air)
            routes = []
            for inp, move, until, starts in sorted(kids.get(path, []), key=lambda x: (" " not in x[0], len(x[0]) < 2)):
                routes.append(press(walk(path + (move,)), pad(inp), 1, until, starts))
            flags = r["flags"].split()
            if "g" in flags and r["start"]:
                routes.append(press("a_cancel", {"buttons": BG}, 1, num(r["start"]) - 1))
            if beast and r["start"] and not air and "drive" not in flags:            # air cancel
                routes.append(press("movement_set_jump", {"directions": [7, 8, 9]}, num(r["start"]) + 1, n, num(r["start"]) + 1,
                                    {"opponent_stance": ["airborne"], "gauge": {"touch": {"min": 1}}}))
            if "command" in flags:
                routes += self.motions(n, num(r["end"], 1), but=name)
            if routes:
                self.add(name, routes)
        self.places = places
        return ctx

    def drive_test(self, r):
        return {"gauge": {"beast_gauge": {"min": 1}}} if "drive" in r["flags"].split() else {}

    def standing(self, n):
        """Every attack from a neutral stance, checked in this order."""
        c, out = self.ctx, []
        out += self.motions(n)
        out += self.throw_routes(n)
        for r, s in c.get("floor", []):
            out.append(press(s, pad(r["input"]), 1, n, 1, {"opponent_stance": ["lying"], "maximum_distance": 2.0}))
        for r, s in c.get("jump", []):
            out.append(press(s, pad(r["input"]), 1, n))
        rows = sorted(c.get("stand", []), key=lambda x: len(x[0]["input"]) < 2)
        return out + self.change_routes(n) + [press(s, pad(r["input"]), 1, n) for r, s in rows]

    # -------------------------------------------------------------------------------------------- movement
    def movement(self):
        c = self.ctx
        steps = [raw("sidestep_left", {"buttons": LEFT}), raw("sidestep_right", {"buttons": RIGHT})]
        self.state("movement_set_dash_forward", self.mv(3), 8, "a_dash_stop", {"free": "false"}, label="Dash")
        self.state("a_dash_stop", self.mv(4), 14, label="Dash, stopping")
        self.state("movement_set_run", self.mv(5), 19, "movement_set_run", {"loop": "true", "cycle": "true"}, label="Run")
        self.state("movement_set_run_stop", self.mv(6), 35, label="Run, stopping")
        self.state("movement_set_dash_back", self.mv(7), 35, label="Back dash", fields={"body_marks": [{"frames": [1, 8], "invincible": True}]})
        self.state("movement_set_crouch_start", self.mv(14), 7, "movement_set_crouch", {"crouch": "true"})
        self.state("movement_set_crouch", self.mv(16), 90, "movement_set_crouch", {"loop": "true", "free": "true", "crouch": "true", "keeps_facing": "true"}, label="Crouch")
        for s in ("movement_set_crouch_end", "movement_set_crouch_end_back", "movement_set_crouch_end_forward"):
            self.state(s, self.mv(15), 7, fields={"free": "true"})
        self.state("a_crouch_walk", self.mv(17), 26, "a_crouch_walk", {"loop": "true", "free": "true", "crouch": "true", "cycle": "true"}, label="Crouch walk")
        self.state("a_crouch_walk_back", self.mv(18), 26, "a_crouch_walk_back", {"loop": "true", "free": "true", "crouch": "true", "cycle": "true"}, label="Crouch walk back")
        # jumps: the engine's flight with the numbers of the fighter's script; 16 frames up, 16 down
        self.state("movement_set_jump", self.mv(48), 9, "movement_set_jump_air", label="Jump")
        up, fall = (0.1437, 0.00625) if self.beast else (0.0875, 0.00547)
        for s, way in (("movement_set_jump_air", 0), ("movement_set_jump_forward_air", 0.05625 if self.beast else 0.0375), ("movement_set_jump_back_air", -0.03125)):
            self.state(s, self.mv(50), 23 if self.beast else 16, "movement_set_jump_fall",
                       {"stance": "airborne", "airborne.vertical_on_entry": up, "airborne.gravity_on_entry": -fall, "airborne.horizontal_on_entry": way,
                        "airborne.landing": "movement_set_jump_land", "push": "false", "floor_support": "false"})
        self.state("movement_set_jump_fall", self.mv(51), 40, "movement_set_jump_fall",
                   {"stance": "airborne", "airborne.landing": "movement_set_jump_land", "push": "false", "floor_support": "false", "loop": "true"})
        self.state("movement_set_jump_land", self.mv(49), 7)
        self.state("a_cancel", self.mv(0), 10, label="Move stopped with G")
        # sidestep: 1.5 m in 40 frames, the way is in the fighter's script, not in the clip
        for s, clip, way in (("sidestep_left", self.mv(28), -1), ("sidestep_right", self.mv(29), 1)):
            self.state(s, clip, 41, fields={"evasive": "true", "turn.entry": "face", "turn.phases": [{"mode": "follow", "divisor": 4}]},
                       travel=[(1, 40, way * 0.0375, 0)], label="Sidestep " + ("into the screen" if way < 0 else "out of the screen"))
            self.add(s, [raw("idle", {"buttons": BG}, 1, 40)] + [raw(s, {"held": LEFT if way < 0 else RIGHT, "exact_buttons": False}, 38, 41, 41)])
        # lying down: hold 2 2
        self.state("a_lie_down", self.mv(24), 9, "a_lying", {"crouch": "true"}, label="Lying down")
        self.state("a_lying", self.mv(25), 80, "a_lying", {"stance": "lying", "loop": "true", "keeps_facing": "true"}, label="Lying")
        self.state("a_lie_up", self.mv(23), 15, "movement_set_crouch", {"crouch": "true"}, label="Getting up from lying")
        self.add("a_lying", [press(s, pad(r["input"]), 1, 80) for r, s in c.get("lying", [])] +
                 [raw("a_lie_up", {"step": {"directions": [4, 5, 6, 7, 8, 9]}}, 1, 80)])
        lie = '[Command 0]\ntarget = a_lie_down\nstart = 1\nend = %d\nexecute = 1\nwhen = {"back_turned":false}\n\n[Input]\nwindow = 18\n\n[Step 1]\ndirections = [1, 2, 3]\n\n[Step 2]\ndirections = [4, 5, 6]\n\n[Step 3]\ndirections = [1, 2, 3]\nhold_frames = 8\n'
        # who may do what
        n = lambda s: G.state_frames(self.out, s) or 1
        fit = lambda blocks, e: [re.sub(r"(?m)^end = \d+", "end = %d" % e, b) for b in blocks]
        for s in STAND + ["a_crouch_walk", "a_crouch_walk_back", "a_guard", "a_guard_low"]:
            e = n(s) if not s.startswith("a_") else {"a_guard": 25, "a_guard_low": 25}.get(s, 26)
            self.add(s, self.standing(e) + fit(steps, e))
        self.lie = lie
        for s in ("movement_set_crouch_start", "movement_set_crouch"):
            self.add(s, [lie % n(s)])
        self.add("movement_set_crouch", [raw("a_crouch_walk", {"directions": [3]}, 1, 90), raw("a_crouch_walk_back", {"directions": [1]}, 1, 90)])
        for s, d in (("a_crouch_walk", 3), ("a_crouch_walk_back", 1)):
            self.add(s, [raw("movement_set_jump", {"directions": [7, 8, 9]}, 1, 26), raw("movement_set_crouch", {"directions": [x for x in (1, 2, 3) if x != d]}, 1, 26),
                         raw("movement_set_crouch_end", {"directions": [4, 5, 6]}, 1, 26)], last=True)
        # dash and run attacks. The dash goes on into the run while forward is held
        any_way = lambda rows, e, x=1: [press(s, dict(pad(r["input"][-1:]), directions=ANY), 1, e, x) for r, s in rows]
        self.add("movement_set_dash_forward", self.motions(8) + self.throw_routes(8) + any_way(c.get("dash", []), 8) + [raw("movement_set_run", {"step": {"directions": [3, 6, 9]}}, 7, 8, 8)])
        self.add("a_dash_stop", self.motions(14, 8) + any_way(c.get("dash", []), 6) + [press(s, pad(r["input"]), 1, 14, 8) for r, s in sorted(c.get("stand", []), key=lambda x: len(x[0]["input"]) < 2)]
                 + self.late(8, 14))
        self.add("movement_set_run", self.motions(19) + self.throw_routes(19) + any_way(c.get("run", []), 19) + [raw("movement_set_jump", {"directions": [7, 8, 9]}, 1, 19),
                 raw("movement_set_run_stop", {"directions": [1, 2, 3, 4, 5]}, 1, 19)])
        self.add("movement_set_run_stop", self.late(12, 35))
        self.add("movement_set_dash_back", [press(s, pad(r["input"]), 1, 35, 18) for r, s in sorted(c.get("stand", []), key=lambda x: len(x[0]["input"]) < 2)] + self.late(18, 35))
        # jump: the direction is read while she crouches for it; the air attacks take over her flight
        self.add("movement_set_jump", self.motions(9) + [press(s, pad(r["input"]), 1, 6) for r, s in c.get("jump", [])] +
                 [raw("movement_set_jump_forward_air", {"directions": [9, 6]}, 1, 9, 9), raw("movement_set_jump_back_air", {"directions": [7, 4]}, 1, 9, 9)])
        air = sorted(((pad(i), s) for r, s in c.get("air", []) for i in r["input"].split(" | ")), key=lambda x: "directions" not in x[0])
        for s in ("movement_set_jump_air", "movement_set_jump_forward_air", "movement_set_jump_back_air", "movement_set_jump_fall", "a_recover_fall"):
            e = n(s)
            self.add(s, self.air_first(e) + [press(t, i, 1, e) for i, t in air])
        if self.beast:                                               # wall jump: touching a wall in the air, push away from it (or up). Input and way: ours
            self.state("a_wall_jump", self.mv(50), 23, "movement_set_jump_fall", {"stance": "airborne", "airborne.vertical_on_entry": up, "airborne.gravity_on_entry": -fall,
                       "airborne.horizontal_on_entry": "%.5g" % 0.05625, "airborne.landing": "movement_set_jump_land", "push": "false", "floor_support": "false"}, label="Wall jump")
            self.state("a_wall_jump_back", self.mv(50), 23, "movement_set_jump_fall", {"stance": "airborne", "airborne.vertical_on_entry": up, "airborne.gravity_on_entry": -fall,
                       "airborne.horizontal_on_entry": "%.5g" % -0.05625, "airborne.landing": "movement_set_jump_land", "push": "false", "floor_support": "false"}, label="Wall jump, backwards")
            for s in ("movement_set_jump_air", "movement_set_jump_forward_air", "movement_set_jump_back_air", "movement_set_jump_fall", "a_recover_fall"):
                e = n(s)
                self.add(s, [press("a_wall_jump", {"directions": [9, 6]}, 1, e, 1, {"test": "wall.contact && wall.behind"}),
                             press("a_wall_jump_back", {"directions": [7, 4]}, 1, e, 1, {"test": "wall.contact && !wall.behind"})])
            for s in ("a_wall_jump", "a_wall_jump_back"):
                self.add(s, [press(t, i, 1, 23) for i, t in air])
        for s in BACK:
            e = n(s)
            self.add(s, [press(t, pad(r["input"]), 1, e, 1, {"back_turned": True}) for r, t in sorted(c.get("back", []), key=lambda x: len(x[0]["input"]) < 2)])

    def air_first(self, e):
        return self.change_routes(e, True)

    def late(self, at, end):
        """Leave the end of a movement early with a direction."""
        return [raw("movement_set_jump", {"directions": [7, 8, 9]}, at, end, at), raw("movement_set_crouch_start", {"directions": [1, 2, 3]}, at, end, at)]

    # -------------------------------------------------------------------------------------------- reactions
    def reactions_(self):
        for kind, rows in SIZE.items():
            for i, (_, clip, n) in enumerate(rows, 1):
                self.lent("br_%s_%d" % (kind, i), clip, n, fields={"crouch": "true"} if kind == "crouch" else {}, nxt="movement_set_crouch" if kind == "crouch" else "idle", blend=2)
        self.lent("br_stagger", "cmn_0079", 60, blend=2)
        self.quick_recovery("br_stagger")
        self.lent("br_crush", "cmn_0053", 50, blend=2)
        fall = {"stance": "airborne", "airborne.landing": "down_after_air", "push": "true", "floor_support": "false"}
        c = self.clips
        c["br_fly"], c["br_away"] = from_body(c["cmn_0088"], "br_fly"), from_body(c["cmn_0086"], "br_away")
        c["br_tripped"] = no_side(c["cmn_0132"], "br_tripped")
        for name, clip in (("br_launch", "br_fly"), ("br_relaunch", "cmn_0088"), ("br_float", "cmn_0084"), ("br_blow", "br_away"), ("br_reblow", "cmn_0086"),
                           ("br_spin", "br_fly"), ("br_respin", "cmn_0088")):
            self.lent(name, clip, None, "down_after_air", fall, blend=2)
        self.escapes(("br_launch", "br_relaunch", "br_float", "br_blow", "br_reblow"), ("br_spin", "br_respin"),
                     ["br_%s_%d" % (k, i) for k, v in SIZE.items() for i in range(1, len(v) + 1)])
        self.lent("br_trip", "br_tripped", 43, "down", blend=2)
        self.lent("br_slam", "cmn_0142", 33, "down", blend=2)

    def quick_recovery(self, state):
        """Rotating the stick shortens a stagger (wiki). The state counts how often the staggered fighter goes to another direction; SPIN = (directions
        needed, first frame it can end) is ours, the wiki gives no numbers. A guard crush (br_crush) can't be shortened."""
        turns, first = self.SPIN
        p = os.path.join(self.out, "reactions", state + ".festate")
        text = T.fields(open(p, encoding="utf-8").read(), {"custom_state": json.dumps({"state_vars": {"spin": 0, "side": 0}}, separators=(",", ":"))})
        text = re.sub(r"(?m)^movement_fallback = .*\n", "", text).replace("\nnext = idle", "\nnext = self:idle")       # as a custom state must have it
        ev = [("Quick recovery: %s" % d, {"frames": "0, %d" % (first + 28), "clock": "state", "repeat": "true",
                                         "when": {"test": "input.%s > 0 && custom_state.side != %d" % (d, i)},
                                         "set": {"custom_state.spin": "custom_state.spin + 1", "custom_state.side": str(i)}})
              for i, d in enumerate(("up", "forward", "down", "back"), 1)]
        ev.append(("Quick recovery: free", {"frames": "%d, 58" % first, "clock": "state", "when": {"test": "custom_state.spin >= %d" % turns}, "goto": "self:idle"}))
        G.write(p, H.events(text, ev))

    ESCAPE = 20                                                       # first frame of a flight that can be left; ours, the wiki gives no number

    def escapes(self, flights, spins=(), hits=()):
        """Air recovery and Hyper Burst out of a flight (wiki: any button; G with a direction chooses where; not from a spin). The flight is the
        attacker's state but reads the buttons of the fighter in it, and hands over to a role that only Bloody Roar fighters have (24-receiver).
        Out of `spins` and out of `hits` on the ground only the burst works."""
        roles = {"recover": "a_recover", "recover_forward": "a_recover_forward", "recover_back": "a_recover_back", "burst": "a_burst_in", "crouching": "movement_set_crouch"}
        self.rules("24-receiver.ferules", lambda d: d.update(roles), "receiver")
        for name, way in (("a_recover", 0), ("a_recover_forward", -0.0375), ("a_recover_back", 0.0375)):      # out of a flight, + is the way he was thrown
            self.state(name, self.mv(51), 16, "a_recover_fall", {"stance": "airborne", "airborne.vertical_on_entry": 0.04, "airborne.gravity_on_entry": -0.00547,
                       "airborne.horizontal_on_entry": way, "airborne.landing": "movement_set_jump_land", "push": "false", "floor_support": "false"}, label="Air recovery")
        # one block in the air after it (G or back): every height, then a fall without attack or defence, faster than a normal one
        fall = {"stance": "airborne", "airborne.landing": "movement_set_jump_land", "push": "false", "floor_support": "false"}
        self.state("a_recover_fall", self.mv(51), 40, "a_recover_fall", dict(fall, loop="true"), label="After an air recovery")
        self.state("a_air_guard", "cmn_0032", 20, "a_recover_fall", dict(fall, reversals=[{"start": 1, "end": 20, "target": "a_air_crush", "deflect": True, "levels": ["high", "mid", "low"]}]), label="Air guard")
        self.state("a_air_crush", "cmn_0033", 60, "a_air_crush", dict(fall, **{"loop": "true", "airborne.vertical_on_entry": 0, "airborne.gravity_on_entry": -0.011}), label="Air guard, blocked: helpless fall")
        for name, first in (("a_recover", 4), ("a_recover_forward", 4), ("a_recover_back", 4), ("a_recover_fall", 1)):
            self.add(name, [raw("a_air_guard", {"step": {"directions": ANY, "held": BG, "exact_buttons": False}}, first, 40 if first == 1 else 16, first),
                            raw("a_air_guard", {"directions": [4]}, first, 40 if first == 1 else 16, first)])
        # a Hyper Beast can't burst again: he stays helpless instead, so that the buttons are no free way out
        self.state("a_burst_in", self.mv(51), 2, "a_burst", label="Hyper Burst out of a hit",
                   events=[("Already a Hyper Beast", {"frame": 0, "clock": "state", "when": {"test": "hyper > 0"}, "goto": "down"})])
        OURS = "opponent.gauge.rival > 0 && "           # the attacker knows whether he fights one of his own game. One without the role would stand up in mid-air
        span = {"frames": "%d, 190" % self.ESCAPE, "clock": "state", "repeat": "true"}
        for s in tuple(flights) + tuple(spins) + tuple(hits):
            p = os.path.join(self.out, "reactions", s + ".festate")
            t = T.fields(open(p, encoding="utf-8").read(), {"custom_state": "{}"})
            t = re.sub(r"(?m)^movement_fallback = .*\n", "", t)
            t = re.sub(r"(?m)^(next|airborne\.landing) = down_after_air$", r"\1 = self:knockdown", t)
            t = re.sub(r"(?m)^next = idle$", "next = self:idle", re.sub(r"(?m)^next = movement_set_crouch$", "next = self:crouching", t))
            G.write(p, H.events(t, [
                ("Hyper Burst", dict(span, frames="2, %d" % (int(T.value(t, "frames")) - 1 if s in hits else 190), when={"test": OURS + "held_buttons >= %d" % (P | B | K | BG)}, goto="self:burst"))] + ([] if s not in flights else [
                ("Air recovery, forward", dict(span, when={"test": OURS + "buttons == %d && input.forward > 0" % BG}, goto="self:recover_forward")),
                ("Air recovery, back", dict(span, when={"test": OURS + "buttons == %d && input.back > 0" % BG}, goto="self:recover_back")),
                ("Air recovery", dict(span, when={"test": OURS + "buttons >= %d && held_buttons < %d" % (min(P, B, K, BG), P | B | K | BG)}, goto="self:recover"))])))

    # -------------------------------------------------------------------------------------------- guard
    def guard(self):
        F.neutral_guard(self.out, idle=True)
        self.state("a_guard", "cmn_0032", 25, "a_guard", {"holds_guard": "stand", "loop": "true", "keeps_facing": "true", "free": "true"},
                   label="Heavy guard", events=[("Heavy guard counts while G is held", {"frames": "0, 24", "clock": "state", "repeat": "true", "gauge_set.heavy": 8})])
        self.state("a_guard_low", "cmn_0036", 25, "a_guard_low", {"holds_guard": "crouch", "crouch": "true", "loop": "true", "keeps_facing": "true", "free": "true"},
                   label="Heavy guard, low", events=[("Heavy guard counts while G is held", {"frames": "0, 24", "clock": "state", "repeat": "true", "gauge_set.heavy": 8})])
        up = {"step": {"directions": ANY, "not_held": BG, "exact_buttons": False}}
        self.add("a_guard", [raw("a_guard_low", {"directions": [1, 2, 3]}, 1, 25), raw("idle", up, 1, 25)])
        self.add("a_guard_low", [raw("movement_set_crouch", dict(step=dict(up["step"], directions=[1, 2, 3])), 1, 25), raw("a_guard", {"directions": [4, 5, 6, 7, 8, 9]}, 1, 25)])
        # Just Defend: G in a dash. 4 frames that block every height, then the normal heavy guard
        self.state("a_just_block", "cmn_0033", 24, "guard_ready", {"holds_guard": "stand"}, label="Just Defend, blocked")
        self.state("a_just", "cmn_0032", 4, "a_guard", {"holds_guard": "stand", "reversals": [{"start": 1, "end": 4, "target": "a_just_block", "deflect": True, "levels": ["high", "mid", "low"]}]},
                   label="Just Defend", events=[("Heavy guard counts while G is held", {"frames": "0, 3", "clock": "state", "repeat": "true", "gauge_set.heavy": 8})])
        for s, e in (("movement_set_dash_forward", 8), ("a_dash_stop", 14), ("movement_set_dash_back", 35)):
            # the command throw first: its last button is G too
            self.first.setdefault(s, [])[:0] = [press(self.pre + "throw_236", pad("2 3 6 G"), 1, e)] * (s != "movement_set_dash_back") + [press("a_just", {"buttons": BG}, 1, e)]
        self.state("a_dodge", "cmn_0039", 21, fields={"body_marks": [{"frames": [1, 12], "invincible": True}]}, label="Dodge", events=[] if self.beast else [
            ("Beast gauge: a dodge", {"frame": 2, "clock": "state", "gauge_add.beast_gauge": 360})])
        self.add("a_dodge", [re.sub(r"(?m)^execute = \d+", "execute = 8", b) for b in self.standing(21)] + self.late(12, 21))
        near = [{"opponent_attack": {"within": 10, "level": x}, "maximum_distance": 3.5} for x in ("high", "mid", "low", "unblockable")]
        for s in STAND:
            e = G.state_frames(self.out, s) or 1
            low = "crouch" in s and "end" not in s
            self.add(s, [press("a_dodge", {"buttons": BG}, 1, e, 1, x) for x in near] + [raw("a_guard_low" if low else "a_guard", {"step": dict({"directions": ANY, "held": BG, "exact_buttons": False})}, 1, e)])

    # -------------------------------------------------------------------------------------------- lying, getting up, round end
    def rebind(self, state, clip, frames=None):
        """Own clip (and length) for a state that keeps FightMan's rules."""
        if clip not in self.clips:
            return
        self.clip(state, clip)
        for sub in ("states", "reactions"):
            for f in os.listdir(os.path.join(self.out, sub)):
                p = os.path.join(self.out, sub, f)
                if frames and f.endswith(".festate"):
                    t = open(p, encoding="utf-8").read()
                    new = re.sub(r"(?ms)(^\[State %s\]\n(?:(?!^\[State ).)*?^frames = )\d+" % re.escape(state), lambda m: m.group(1) + str(frames), t)
                    if new != t:
                        G.write(p, new)

    def floor(self):
        self.labels.update(F.wall_fall(self.out))
        for s in ("down", "down_head", "down_hold", "down_head_hold", "down_after_air", "down_after_air_hold", "air_turn_down_hold"):
            self.rebind(s, "cmn_0103")
        for s in ("down_prone", "down_prone_feet", "down_prone_hold", "down_prone_feet_hold"):
            self.rebind(s, "cmn_0104")
        for s, c, n in (("down_hit", "cmn_0105", 26), ("down_prone_hit", "cmn_0106", 26), ("rise_center", "cmn_0113", 30), ("rise_prone", "cmn_0119", 30),
                        ("roll_forward", "cmn_0115", 48), ("roll_back", "cmn_0116", 48), ("guard_high_hit", "cmn_0033", None), ("guard_hit", "cmn_0035", None),
                        ("guard_crouch_hit", "cmn_0037", None), ("round_win", "ali_0252", 90), ("round_win_hold", "ali_0200", None),
                        ("round_lose", "cmn_0108", 125), ("round_lose_hold", "cmn_0104", None)) + ((("round_intro", "ali_0242", 230),       # the match gives 176 + 60 frames; the clip has 240
                         ) if self.voice else ()):
            self.rebind(s, c, n)
        for s, i in (("round_intro", 44), ("round_win", 42)) if self.voice else ():      # FightMan's steps and shout go, the original's voice comes
            p = os.path.join(self.out, "states", s + ".festate")
            t = re.sub(r"(?ms)^\[Sound \d+\]\n.*?(?=^\[|\Z)", "", open(p, encoding="utf-8").read()).rstrip("\n") + "\n"
            G.write(p, t + "".join("\n[Sound %d]\nframe = %d\nsound = %s\n" % (k, a, x) for k, (a, x) in enumerate(self.calls.get(i, []), 1)))
        kick = dict(self.moves[161], start="19", end="28", level="mid", damage="13", stun="13", more_hits="", effect="trip", counter="", flags="", limb="kick",
                    bones="R_Shin:76 R_Foot:102 L_Shin:76 L_Foot:102", form="any", frames="67")
        for name, clip, where in (("a_rise_kick", "cmn_0114", F.UP_STATES), ("a_rise_kick_prone", "cmn_0120", F.PRONE_STATES)):
            self.attack(name, dict(kick, clip=clip, name="Rising attack"), False)
            for s, (a, e) in where.items():
                self.add(s, [press(name, {"buttons": K}, a, e)])
        self.add("down_after_air_hold", [press("a_rise_kick", {"buttons": K}, 1, 300)])

    # -------------------------------------------------------------------------------------------- throws
    def throw_states(self, beast=False):
        """One state that grabs, one pair per throw. Escape: one punch key in the first 20 frames, both for the command throw (_shared/throw_breaks.md)."""
        pre, power = ("b_", 1.0) if beast else ("a_", self.conf.get("attack_human", 0.75))
        rows = {int(r["action"]): r for r in self.throws}
        damage = {384: 35, 385: 35, 386: 40, 390: 35, 401: 20}
        from throws import BREAK
        entry = {}
        for i in (390 if beast else 384, 385, 386, 401):
            r = rows[i]
            grab, held, key = "%sthrow_%d" % (pre, i), "%svictim_%d" % (pre, i), "%svictim_%d" % (pre, i)
            c, dist = victim(self.human[r["victim_clip_file"]], "br_" + key)
            self.clips[c["name"]] = self.human[c["name"]] = c
            h = [x[0] for x in c["tracks"]["HipMove"]["p"]]
            falls = h[-1] < 30
            hit = next((k for k in range(20, len(h)) if h[k] < 22), len(h) - 1) if falls else c["frames"] // 2
            n = self.state(grab, r["clip_file"], label="Throw " + r["input"].replace(" ", ""), says=i, fields={"push": "false"})
            self.lent(held, c["name"], nxt=("down" if lands_on_back(c, self.human) else "down_prone") if falls else "idle",
                      fields={"push": "false", "floor_support": "false", "hurtable": "false"}, blend=2)
            if i != 386:                                       # from behind there is no escape (_shared/throw_breaks.md)
              self.add(grab, ['[Command 0]\ntarget = a_throw_broken\nstart = 1\nend = %d\nexecute = 1\npartner_reaction = hit_mid\n'
                            'when = {"test":"%s"}\n\n[Input]\ndirections = 1, 2, 3, 4, 5, 6, 7, 8, 9' % (min(20, hit - 1), BREAK[i == 401])])
            entry[i] = {"attacker": grab, "victim": key, "anchor": "attacker", "distance": round(dist, 3), "maximum_distance": 1.25,
                        "damage": max(1, round(damage[i] * self.damage * power)), "damage_frame": min(hit, n - 1), "directions": ANY}

        def start(name, options, label):
            f = {"active": "2, 4", "level": "unblockable", "targets": ["standing", "crouching"], "hitstop": 0, "reaction": "br_mid_1", "damage": 0,
                 "throw": dict(options[0]), "throw_needs_hit": "false", "hitboxes": ["bre_grab"], "traits.throw_hit": 1, "turn.entry": "face", "turn.turns": "all",
                 "throw_options": [dict(o, order=k) for k, o in enumerate(options, 1)]}
            self.state(name, "cmn_0038", 60, fields=f, label=label)
        self.rules("05-colliders.ferules", lambda d: any(c["name"] == "bre_grab" for c in d) or d.append(
            {"name": "bre_grab", "kind": "hit", "bone": "Chest", "end_bone": "Chest", "a": [0, 0, 0], "b": [0, 0, 0], "radius": 0.7}), "colliders")
        front, crouch, back = {"test": "opponent.body.opponent_sector != 2"}, {"stance": ["crouching"]}, {"test": "opponent.body.opponent_sector == 2"}
        main = 390 if beast else 384
        start(pre + "throw", [dict(entry[386], when=dict(back)), dict(entry[385], when=dict(front, opponent=crouch)),
                              dict(entry[main], when=dict(front, opponent={"stance": ["standing"]}))], "Throw")
        start(pre + "throw_236", [dict(entry[401], when=dict(front, opponent={"stance": ["standing"]}))], "Command throw")
        self.state("a_throw_broken", "cmn_0052", 40, label="Throw broken")

    def throw_routes(self, n):
        return [press(self.pre + "throw_236", pad("2 3 6 G"), 1, n), press(self.pre + "throw", pad("6G"), 1, n)]

    # -------------------------------------------------------------------------------------------- beast change
    def change(self):
        """B: human -> beast with one bar, else a little gauge. The model changes at frame 23 of the pose (the flash)."""
        self.roots = ["a_changed", "a_changed_air"]
        cut = lambda name, first: json.loads(json.dumps(dict(self.clips[name], name=name + "_b", frames=self.clips[name]["frames"] - first,
                                             tracks={b: {k: (v[first:] if isinstance(v, list) and len(v) > first else v) for k, v in q.items()} for b, q in self.clips[name]["tracks"].items()})))
        fly = {"stance": "airborne", "airborne.landing": "movement_set_jump_land", "push": "false", "floor_support": "false"}
        g = "gauge.beast_gauge"
        cost = '"%s >= %d ? 0 : 0 - min(max(0, health - 0.01), (30 + 50 * (1 - %s / %d)) / 200)"' % (g, FULL, g, FULL)
        hyper = lambda k: [("Hyper Beast: costs health without two full bars", {"frame": k, "clock": "state", "health_add": cost}),
                           ("Hyper Beast: two bars that run out", {"frame": k + 1, "clock": "state", "gauge_set.beast_gauge": FULL, "set.beast": '"1"', "set.hyper": '"1"'})]
        # Hyper Burst: the same out of a block or from the floor, with a blast. Not out of a hit: such states belong to the opponent and read no buttons
        n = 50 if self.beast else 22
        boom = dict(self.moves[161], clip="ali_0026", name="Hyper Burst", start="2", end="4", level="unblockable", damage="5", stun="10", more_hits="", effect="blow", counter="",
                    flags="", limb="", bones="Chest:1100", form="any", frames=str(n))
        self.attack("a_burst", boom, self.beast, nxt="idle" if self.beast else "b_changed")
        p = os.path.join(self.out, "attacks", "a_burst.festate")
        t = open(p, encoding="utf-8").read().replace("[State a_burst]", '[State a_burst]\nbody_marks = [{"frames": [1, %d], "invincible": true}]' % min(n, 30), 1)
        G.write(p, H.events(t, hyper(19)))
        for s in ("guard_high_hit", "guard_hit", "guard_crouch_hit", "rb_jab_guard", "rb_elbow_guard", "rb_pp_guard", "side_kick_guard") + tuple(F.UP_STATES) + tuple(F.PRONE_STATES) + ("down_after_air_hold",):
            e = G.state_frames(self.out, s) or 40
            self.add(s, [press("a_burst", {"buttons": HYPER}, 1, 300 if "hold" in s else 40 if "down" in s else min(e, 21), 1, {"test": "hyper <= 0"} if self.beast else None)])   # lying states are lent: no own names there
        if self.beast:
            self.roots.append("a_hyper")
            self.state("a_hyper", "ali_0026", fields={"body_marks": [{"frames": [1, 30], "invincible": True}]}, label="Hyper Beast", events=hyper(20))
            for s, clip, nxt, f in (("a_changed", "ali_0026", "idle", {}), ("a_changed_air", "ali_0059", "movement_set_jump_fall", fly)):
                c = cut(clip, 22)
                self.clips[c["name"]] = c
                self.state(s, c["name"], c["frames"], nxt, dict(f, body_marks=[{"frames": [1, 8], "invincible": True}]), label="Beast change")
            return
        safe = {"body_marks": [{"frames": [1, 22], "invincible": True}]}
        self.state("a_change", "ali_0026", 22, "b_changed", safe, label="Beast change", events=[("Beast from here on", {"frame": 20, "clock": "state", "set.beast": '"1"'})])
        self.state("a_change_air", "ali_0059", 22, "b_changed_air", dict(safe, **dict(fly, **{"airborne.landing": "b_movement_set_jump_land"})), label="Beast change in the air",
                   events=[("Beast from here on", {"frame": 0, "clock": "state", "set.beast": '"1"'})])
        self.state("a_hyper", "ali_0026", 22, "b_changed", safe, label="Hyper Beast", events=hyper(19))
        self.state("a_charge", "ali_0026", 22, label="Beast gauge +480", events=[("Beast gauge", {"frame": 10, "clock": "state", "gauge_add.beast_gauge": 480})])

    def change_routes(self, n, air=False):
        hyper = [] if air else [press("a_hyper", {"buttons": x}, 1, n, 1, {"test": "hyper <= 0"}) for x in (HYPER, P | B | K | BG)]
        if self.beast:
            return hyper
        full = {"gauge": {"beast_gauge": {"min": BAR}}}
        return hyper + [press("a_change_air" if air else "a_change", {"buttons": B}, 1, n, 1, full)] + ([] if air else [press("a_charge", {"buttons": B}, 1, n)])

    # -------------------------------------------------------------------------------------------- end
    def finish(self):
        """Write all commands: own ones first; from FightMan's sheet only movement stays."""
        ours = set(self.put)
        for f in sorted(os.listdir(os.path.join(self.out, "commands"))):
            p = os.path.join(self.out, "commands", f)
            t = open(p, encoding="utf-8").read()
            old = G.existing_command_blocks(t)
            keep = [b for b in old if not re.search(r"(?m)^(buttons|pressed_any|held|held_any|released) = ", b) and not re.search("sidestep|sidewalk", G.block_target(b))]
            keep = [re.sub(r"(?m)^entry_frame = .*\n?", "", b) if G.block_target(b) in ours else b for b in keep]
            size = G.state_frames(self.out, f[:-6])
            if size:                                                # own clips are shorter or longer than FightMan's
                keep = [re.sub(r"(?m)^(start|end|execute) = (\d+)", lambda m: "%s = %d" % (m[1], size if m[1] == "end" and int(m[2]) > 60 else min(size, int(m[2]))), b) for b in keep]
            if keep != old:
                G.write(p, G.commands_text(f[:-6], [], keep) if keep else re.sub(r"(?ms)^\[Command.*", "", t).rstrip() + "\n\ntransitions = []\n")
        replaced = {"movement_set_dash_forward", "movement_set_run", "movement_set_jump", "movement_set_dash_back", "sidestep_left", "sidestep_right"}
        for s in sorted(set(self.first) | set(self.last)):
            p = os.path.join(self.out, "commands", s + ".fecmd")
            if os.path.exists(p):
                t = open(p, encoding="utf-8").read()
                if "transitions = []" in t:
                    os.remove(p)
            F.edit_commands(self.out, s, first=self.first.get(s, []), last=self.last.get(s, []),
                            drop=(lambda b: True) if s in replaced or s.startswith("movement_set_jump") else lambda b: False)
        p = os.path.join(self.out, "internal", "rules", "23-reactions.ferules")
        d = json.load(open(p, encoding="utf-8"))
        d["data"]["reactions"].update({r: r for r in self.reactions})
        G.write(p, json.dumps(d, indent=1))
        F.set_labels(self.out, self.labels)

    def rules(self, name, change, key=None):
        p = os.path.join(self.out, "internal", "rules", name)
        d = json.load(open(p, encoding="utf-8"))
        change(d["data"][key] if key else d["data"])
        G.write(p, json.dumps(d, indent=1))

    def sound(self, number):
        """Name of a voice file in the bank; `pattern` in the recipe's voice block, if the files are not called voice_00.wav."""
        return "own:" + self.voice.get("pattern", "voice_%02d") % number

    def voices(self):
        """Her sounds as the bank `own`. The scripts say when she shouts; pain and knockout are chosen by the original's program: ours, by length and position."""
        import make_sound_bank
        to = os.path.join(self.out, "audio", "own")
        os.makedirs(to, exist_ok=True)
        src = os.path.join(ROOT, self.voice["folder"])
        for f in sorted(os.listdir(src)):
            if f.endswith(".wav"):
                shutil.copyfile(os.path.join(src, f), os.path.join(to, f))
        make_sound_bank.main(to)
        self.rules("04-audio.ferules", lambda d: d["banks"].update(own="audio/own/bank.json"), "audio")

        pick = lambda k: [self.sound(i) for i in self.voice[k]]
        there = json.load(open(os.path.join(to, "bank.json"), encoding="utf-8"))["sounds"]       # the engine says nothing about a missing sound
        asked = {x for c in self.calls.values() for _, x in c} | {x for k in ("hurt", "heavy", "ko") for x in pick(k)}
        gone = sorted(x for x in asked if x.startswith("own:") and x[4:] not in there)
        if gone:
            raise SystemExit("These voices are not in %s: %s" % (src, " ".join(gone)))

        def change(d):                                          # one set for all forms: the engine's rule knows none, and events of the callbacks make no sound
            d.pop("attack", None)
            d["hurt"].update(light=pick("hurt"), heavy=pick("heavy"))
            d["ko"]["sounds"] = pick("ko")
        self.rules("33-voices.ferules", change, "voices")

    def hit_sounds(self, effect, hits):
        if not self.effects:
            return {"hit_sound": ["reel:strike_1", "reel:strike_2", "reel:strike_3"], "guard_sound": ["reel:guard_1", "reel:guard_2"]}
        e, power = self.effects, max(h[2] for h in hits)
        n = e["slam"] if effect == "slam" else next(k for top, k in e["hit"] if power <= top)
        return {"hit_sound": ["fx:effect_%02d" % n], "guard_sound": ["fx:effect_%02d" % k for k in e["guard"]]}

    def own_effects(self):
        """The game's sounds of hits, blocks, falls and steps as the bank `fx`, in place of the engine's. Call at the very end, for every form."""
        import make_sound_bank
        e, to = self.effects, os.path.join(self.out, "audio", "fx")
        os.makedirs(to, exist_ok=True)
        src = os.path.join(ROOT, e["folder"])
        for f in sorted(os.listdir(src)):
            if f.endswith(".wav"):
                shutil.copyfile(os.path.join(src, f), os.path.join(to, f))
        make_sound_bank.main(to)
        self.rules("04-audio.ferules", lambda d: d["banks"].update(fx="audio/fx/bank.json"), "audio")
        swap = {"ground:fall": e["fall"], "ground:settle": e["fall"], "ground:step_l": e["step"][0], "ground:step_r": e["step"][1]}
        for base, _, files in os.walk(self.out):
            for p in (os.path.join(base, f) for f in files if f.endswith(".festate")):
                with open(p, encoding="utf-8") as f:
                    old = text = f.read()
                text = re.sub(r"(?m)^((?:event\.)?sound = )(ground:\w+)$", lambda m: m[1] + ("fx:effect_%02d" % swap[m[2]] if m[2] in swap else m[2]), text)
                if text != old:
                    G.write(p, text)

    def numbers(self):
        """Gauges, variables, damage taken."""
        self.rules("14-gauges.ferules", lambda d: (d.pop("easy_power", None), d.update({
            "beast_gauge": {"max": FULL, "start": BAR, "color": [0.95, 0.55, 0.1]}, "heavy": {"max": 9, "start": 0, "per_frame": -1}, "given": {"max": 200, "start": 0}, "rival": {"max": 1, "start": 0},
            "touch": {"max": 30, "start": 0, "per_frame": -1},
            # copy of a variable: the opponent's formulas can read our gauges, not our variables
            "takes": {"max": 100, "start": round(100 * self.conf.get("takes_human", 1.35) - 100)}, "blue": {"max": 100, "start": 0, "color": [0.35, 0.55, 0.95]}})), "gauges")

        def callback(rows):                                    # what every frame does to the bars; the rest is in the function below
            rows = next(x for x in rows if x["slot"] == 9)["sequence"]
            ev = lambda test, **k: rows.insert(0, {"op": "event", "event": dict({"when": {"test": test}}, **k)})
            ev("beast >= 0", gauge_add={"beast_gauge": "gain"}, gauge_set={"blue": "grey * 100 / %d" % UNIT, "rival": "opponent.gauge.takes > 0 ? 1 : 0",
               "takes": "beast > 0 ? %d : %d" % tuple(round(100 * self.conf.get(k, d) - 100) for k, d in (("takes_beast", 1.1), ("takes_human", 1.35)))})
            ev("mend > 0", health_add="mend / %d" % UNIT)
        self.rules("03-actor_callbacks.ferules", callback, "actor_callbacks")

        def fn(d):
            for f in d["functions"].values():
                f.pop("damage_dealt", None)
            lost, back = "max(0, hp_last - health * %d)" % UNIT, "max(0, health * %d - hp_last)" % UNIT
            points = "%s * %.5g" % (lost, 1 / (UNIT / 100 * self.damage))            # the original's points of damage
            f = lambda x, d: "%g" % self.conf.get(x, d)
            d["functions"]["bre"] = {
                "vars": {"br_sum": 0, "beast": 0, "hyper": 0, "grey": 0, "hp_last": UNIT, "gain": 0, "hurt": 0, "blocked": 0, "drive": 0, "mend": 0},
                "damage_taken": [{"when": {"test": "value > 0"}, "value": "value * (beast > 0 ? %s : %s) * (opponent.gauge.takes > 0 ? 1 : %.4g)" % (f("takes_beast", 1.1), f("takes_human", 1.35), self.others["takes"])}],
                "on_guarded": [{"set": {"blocked": "1"}}],
                "per_frame": [
                    # 40 % of a loss can come back. What a blocked hit is worth: 7.5 x power; the engine doesn't tell the power, so 10 is assumed (ours)
                    {"set": {"grey": "max(0, min(%d - health * %d, grey + 0.4 * %s - %s))" % (UNIT, UNIT, lost, back),
                             "gain": "hyper > 0 ? 0 - 21 : beast > 0 ? 0 - (120 * %s + 75 * blocked) : 1 + (20 * %s + 75 * blocked) * (health < 0.2 ? 3 : 1)" % (points, points),
                             "hurt": "%s > 0 || blocked > 0 ? 40 : max(0, hurt - 1)" % lost}},
                    {"set": {"hp_last": "health * %d" % UNIT, "blocked": "0", "beast": "hyper > 0 && gauge.beast_gauge <= 0 ? 0 : beast"}},
                    {"set": {"hyper": "gauge.beast_gauge <= 0 ? 0 : hyper", "mend": "beast > 0 && hurt <= 0 && health > 0 ? min(grey, %.5g) : 0" % (self.conf.get("heals", 2.8) / 2 / 100 / FPS * UNIT)}}]}
        self.rules("13-functions.ferules", fn)
        if self.voice:
            self.voices()
        self.rules("06-combo.ferules", lambda d: d["damage"].update(after_wall=100), "combo")
        self.rules("air_hit_damage.ferules", lambda d: d["air_hit_damage"].update(first_percent=100, later_percent=100))


def movelist(s):
    """The editor's command list, read back from the finished commands."""
    out = []
    for state, context in [("idle", "standing"), ("movement_set_dash_forward", "dash"), ("movement_set_run", "run"), ("movement_set_jump_air", "in the air"),
                           ("a_lying", "lying"), ("movement_set_turn_idle", "back turned")] + [(n, "after " + s.labels[n]) for n in s.places]:
        p = os.path.join(s.out, "commands", state + ".fecmd")
        if not os.path.exists(p):
            continue
        seen = set()
        for r in G.parse_routes(open(p, encoding="utf-8").read()):
            if r["target"] in s.places and r["target"] not in seen and not (context.startswith("after") and "steps" in r["input"]):
                seen.add(r["target"])
                out.append({"from": state, "target": r["target"], "match": r, "name": s.labels[r["target"]], "context": context})
    G.write(os.path.join(s.out, "internal", "rules", "00-_command_list.ferules"),
            json.dumps({"format": "fightingengine.rules", "version": 1, "data": {"_command_list": out}}, indent=1))


def rename(s):
    return s if s.startswith("b_") else "b_" + (s[2:] if s.startswith("a_") else s)


def build(out, sheet, folder, clips, damage, beast=False, human=None):
    s = System(out, sheet, folder, clips, damage, beast, human)
    s.numbers()
    s.reactions_()
    s.attacks(beast)
    s.floor()
    s.throw_states(beast)
    s.change()
    s.movement()
    s.guard()
    s.finish()
    movelist(s)
    F.set_labels(out, T.both_heights(out, s.both))
    if s.effects:
        s.own_effects()
    return s


def beast_stun(out, lent):
    """The engine gives the first form's reaction the exact length; the beast's copy starts anew with its own. The attacker leaves the
    length in his gauge `given`, and the copy ends itself after it. Fighters of other games don't have the gauge: the normal length."""
    import merge_form as M
    for s, (sub, t) in M.sections(out).items():
        kind = "guard" if s in ("b_guard_high_hit", "b_guard_hit", "b_guard_crouch_hit") else "hit" if s[2:] in lent and re.search(r"br_(high|mid|low|crouch)_", s) else ""
        if not kind:
            continue
        n, to = int(re.search(r"(?m)^frames = (\d+)", t)[1]), re.search(r"(?m)^next = ([\w:]+)", t)[1]
        t = re.sub(r"(?m)^frames = 2, \d+$", "frames = 2, 69", re.sub(r"(?m)^frames = \d+$", "frames = 70", t, count=1))
        F.put_state(out, sub, s, G.HEADER_STATE.rstrip("\n") + "\n" + H.events(t, [("End of the stun", {"frames": "5, 69", "clock": "state", "repeat": "true",
                    "when": {"test": "frame >= (opponent.gauge.given > 0 ? opponent.gauge.given : %d) - %d" % (n, 2 if kind == "guard" else 1)}, "goto": to})]))


def join(s, out, tmp, form):
    """The beast (System s, built in tmp) becomes a form of the human in out. Returns clips the human model needs in addition."""
    import merge_form as M
    lent = [r for r in s.reactions]
    empty = "gauge.beast_gauge <= 0 && hyper <= 0"
    special = {d: [("Knocked down with an empty gauge: human again", {"frame": 0, "clock": "state", "when": {"test": "beast > 0 && %s" % empty}, "set.beast": '"0"', "set.grey": '"0"'}),
                   ("Stays a beast", {"frame": 0, "clock": "state", "when": {"test": "beast > 0 && !(%s)" % empty}, "goto": rename(d)})]
               for d in ("down", "down_prone", "down_after_air", "air_land")}
    # reactions lent to others are the first form's; when she hits herself (mirror match) the engine plays them as own states, so they need copies
    M.merge(out, tmp, form, rename, stop=[r for r in lent if "victim" in r], roots=s.roots + [r for r in lent if "victim" not in r], special=special)
    for s, to in (("b_idle", "idle"), ("b_movement_set_walk_forward", "idle"), ("b_movement_set_walk_back", "idle"), ("b_movement_set_crouch", "movement_set_crouch"),
                  ("b_a_guard", "a_guard"), ("b_guard", "a_guard"), ("b_guard_low", "a_guard_low"), ("b_movement_set_run", "idle")):
        p = os.path.join(out, "states", s + ".festate")
        if os.path.exists(p):
            G.write(p, H.events(open(p, encoding="utf-8").read(), [("Human again", {"frames": "0, %d" % (G.state_frames(out, s) - 1), "clock": "state", "repeat": "true",
                                                                                     "when": {"test": "beast <= 0"}, "goto": to})]))
    beast_stun(out, [r for r in lent if "victim" not in r])
    need = []
    d = json.load(open(os.path.join(out, "internal", "rules", "23-reactions.ferules"), encoding="utf-8"))
    states = M.sections(tmp)
    for r in lent:
        if r not in d["data"]["reactions"]:
            F.put_state(out, "reactions", r, G.HEADER_STATE.rstrip("\n") + "\n" + states[r][1])
            F.put_clip(out, r, F.clip_block(tmp, r))
            need.append(re.search(r'clip = "([^"]+)"', F.clip_block(tmp, r))[1])
            d["data"]["reactions"][r] = r
    G.write(os.path.join(out, "internal", "rules", "23-reactions.ferules"), json.dumps(d, indent=1))
    return need
