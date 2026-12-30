"""Tekken 8's Heat on the built project: Engagers, Heat Dash, timer costs, chip damage, recoverable health, Heat Smash slow motion.

Numbers: `heat_rules` in the mechanics file (wavu.wiki/t/Heat and /t/Damage). Damage and health there are in Tekken's 190-health units.
- Engager lands, Heat not used yet: Heat starts, Paul dashes up by himself and is +9. All engagers leave 8 frames after contact.
- Engager touches while Heat runs and forward is held: Heat Dash. It ends Heat; +5 on block, a knockdown or launch on hit.
- Both dashes and the reactions to the Heat Dash are the game's own clips (names ending in _STD belong to the Heat Dash:
  their hit conditions ask for Heat running and forward held).
- Recoverable health lives in the variable `grey` (1/10000 of full health) of the fighter who lost it; `apply_recover` is also for the dummy.
Clips come from the user's own export: 02_normalize/tools/export_named.py ... 02_normalize/anim_floor, names in CLIPS.
"""
import glob
import json
import os
import re

import gen_fe as G
import heat_chain
import tekken_floor as F
from tekken_defence import fields, value

RUSH, DASH, STAGGER, GUARD = "tk_heat_rush", "tk_heat_dash", "tk_heat_stagger", "tk_heat_guard"
BREAK = "tk_guard_break"                           # + frames: block stun without guard
LEAVE_RUSH, LEAVE_DASH = 8, 5                      # frames after contact when the engager turns into the dash (game data)
RUSH_FRAMES, DASH_FRAMES = 47, 27                  # frames until Paul can act (game data: start frame of the dash's first cancels)
# engager: reaction to its Heat Dash = state, clip, last frame it can be juggled, state after it
DOWN = {"p_pl_rp00f": "crumple", "p_pl_rk00f": "crumple", "p_pl_hadoh03": "smash", "p_pl_swpong": "slide", "p_pl_9rp": "launch"}
REACTIONS = {"crumple": ("sDm_nokoyara_STD", 62, "down"), "smash": ("sDm_hadoh03F_STD", 58, "down_prone"),
             "slide": ("sDm_slide_short_STD", 45, "down"), "launch": ("sDm_atamatataki_STD", 83, "down")}
STAGGER_WAY = 0.87                                 # share of the stagger's own way back, so that Paul ends the dash 1.2 m away, where jabs reach
CLIPS = ["Co_ZoneDash_cancelAuto", "Co_ZoneDash_cancel", "sDm_grog_midL"] + [r[0] for r in REACTIONS.values()]
FRAMES = {}
UNIT = 10000                                       # full health in `grey`
HP = 190                                           # full health in Tekken


def events(text, new):
    """Append [Event n] sections: each a dict of fields."""
    n = len(re.findall(r"(?m)^\[Event \d+\]", text))
    for label, e in new:
        n += 1
        text = text.rstrip("\n") + "\n\n[Event %d]\n; %s\n" % (n, label) + "".join("%s = %s\n" % (k, G.jdump(v) if isinstance(v, (dict, list)) else v) for k, v in e.items())
    return text


def heal_amount(damage, table):
    return next(h for limit, h in table if damage <= limit)


def travel(files, clip, last, step=6, scale=1.0):
    """The clip's own way over the floor as travel sections (centimetres in the clip, positive = forward)."""
    z = [p[2] / 100 * scale for p in json.load(open(files[clip]))["tracks"]["Top"]["p"]]
    out, a, last = "", 0, min(last, len(z) - 1)
    i = 0
    while a < last:
        b, i = min(a + step, last), i + 1
        out += "\n[Travel %d]\nstart = %d\nend = %d\nvelocity = 0, %.4g\nspace = entry\nroot = replace\n" % (i, a + 1, b, (z[b] - z[a]) / (b - a))
        a = b
    return out


def states(folder, files, conf):
    head = G.HEADER_STATE + "; %s\n[State %s]\nframes = %d\nnext = %s\nfree = false\npush = true\nfloor_support = true\nmovement_fallback = stay\n"
    labels = {RUSH: "Heat Engager dash", DASH: "Heat Dash", STAGGER: "Hit by a Heat Engager", GUARD: "Heat Dash blocked"}
    F.put_state(folder, "states", RUSH, head % ("Heat Engager: automatic dash (Tekken 8: Co_ZoneDash_cancelAuto)", RUSH, RUSH_FRAMES, "idle") + travel(files, CLIPS[0], RUSH_FRAMES))
    F.put_state(folder, "states", DASH, head % ("Heat Dash (Tekken 8: Co_ZoneDash_cancel)", DASH, DASH_FRAMES, "idle") + travel(files, CLIPS[1], DASH_FRAMES))
    F.put_clip(folder, RUSH, 'clip = "%s"\nblend_frames = 6' % CLIPS[0])
    F.put_clip(folder, DASH, 'clip = "%s"\nblend_frames = 4' % CLIPS[1])
    n = LEAVE_RUSH + RUSH_FRAMES + conf["engager_advantage"] + conf["stun_offset"]
    F.put_state(folder, "reactions", STAGGER, head % ("Standing stagger", STAGGER, n, "idle") + "hurtable = true\n" + travel(files, CLIPS[2], n, scale=STAGGER_WAY))
    F.put_clip(folder, STAGGER, 'clip = "%s"\nblend_frames = 4' % CLIPS[2])
    n = LEAVE_DASH + DASH_FRAMES + conf["dash_block_advantage"] + conf["stun_offset"]
    src = open(os.path.join(folder, "reactions", "guard_mid.festate"), encoding="utf-8").read()
    F.put_state(folder, "reactions", GUARD, fields(src.replace("[State guard_hit]", "[State %s]" % GUARD), {"frames": str(n)}))
    F.put_clip(folder, GUARD, F.clip_block(folder, "guard_hit"))
    F.add_reaction(folder, STAGGER)
    F.add_reaction(folder, GUARD)
    for name, (clip, last, nxt) in REACTIONS.items():
        s = "tk_heat_" + name
        n = json.load(open(files[clip]))["frames"]
        # airborne by body mark only: the clip has the height (see tekken_tailspin.py)
        F.put_state(folder, "reactions", s, head % ("Hit by a Heat Dash (Tekken 8: %s)" % clip, s, n, nxt)
                    + 'hurtable = true\nbody_marks = [{"frames":[1,%d],"airborne":true}]\n' % last
                    + "\n[Event 1]\nframe = %d\nclock = state\nsound = ground:fall\n" % (last - 1) + travel(files, clip, n))
        F.put_clip(folder, s, 'clip = "%s"\nblend_frames = 4' % clip)
        F.add_reaction(folder, s)
        labels[s] = "Hit by a Heat Dash (%s)" % name
    return labels


READY = "gauge.heat >= 1 && gauge.heat_time <= 0"
FORWARD = "gauge.heat_time > 0 && fwd >= %d"         # forward held that many frames when the move touches (`dash_hold`), counted by hud()
CONTACT = 3                                        # frames after the first active one in which the touch decides about the Heat Dash


def engager(text, name, conf):
    forward = FORWARD % conf["dash_hold"]
    a0 = int(value(text, "active").split(",")[0])
    routes = json.loads(value(text, "reaction_routes"))
    base = {"override_air": True, "vertical": 0, "horizontal": 0}
    new = [dict(base, slot="heat_dash", guarded=False, reaction="tk_heat_" + DOWN[name], when={"test": forward}),
           dict(base, slot="heat_dash_guard", guarded=True, reaction=GUARD, when={"test": forward})]
    new += [dict(base, slot="heat_start_%s" % p, posture=p, guarded=False, reaction=STAGGER, when={"test": READY}) for p in ("stand", "crouch")]
    text = fields(text, {"reaction_routes": G.jdump(new + routes)})
    m = value(text, "throw_options")
    if m:                                          # f+2: no throw when the hit starts Heat or becomes a Heat Dash. The throw is
        # tested after this frame's events, so it has to look at what they set
        t = json.loads(m)
        for e in t:
            w = e.setdefault("when", {})
            w["test"] = " && ".join(x for x in (w.get("test"), "gauge.heat_rush <= 0", "gauge.heat_dash <= 0") if x)
        text = fields(text, {"throw_options": G.jdump(t)})
    end = int(value(text, "frames")) - 1
    at = {"frames": "%d, %d" % (a0 - 1, end), "clock": "state", "phase": "after_contact"}
    ev = []
    for kind in ("landed", "guarded"):
        ev.append(("Heat Dash", dict(at, frames="%d, %d" % (a0 - 1, a0 - 1 + CONTACT), when={kind: True, "test": forward}, **{"gauge_set.heat_dash": LEAVE_DASH + 3})))
        ev.append(("Heat Dash: ends Heat", dict(at, when={kind: True, "test": "gauge.heat_dash > 0"}, **{"gauge_set.heat_time": 0})))
        n = conf["dash_heal"][kind == "guarded"]
        ev += heal("Heat Dash (%s)" % kind, dict(at, frames="%d, %d" % (a0 - 1, a0 - 1 + CONTACT), when={kind: True, "test": forward}), n)
    ev += heal("Heat Engager", dict(at, when={"landed": True, "test": READY}), conf["engager_heal"])
    ev.append(("Heat Engager: Heat starts", dict(at, when={"landed": True, "test": READY}, **{"gauge_set.heat_time": conf["frames"], "gauge_set.heat": 0, "gauge_set.heat_rush": LEAVE_RUSH + 3})))
    ev.append(("Into the dash", {"frame": a0 - 1 + LEAVE_DASH, "clock": "state", "when": {"test": "gauge.heat_dash > 0"}, "goto": DASH}))
    ev.append(("Into the automatic dash", {"frame": a0 - 1 + LEAVE_RUSH, "clock": "state", "when": {"test": "gauge.heat_rush > 0"}, "goto": RUSH}))
    return events(text, ev)


def heal(label, at, points):
    """Give back up to `points` (Tekken health) of what is recoverable."""
    n = points * UNIT / HP
    w = dict(at["when"])
    w["test"] = " && ".join(x for x in (w.get("test"), "grey > 0") if x)
    return [(label + ": recovers health", dict(at, when=w, health_add='"min(grey, %.0f) / %d"' % (n, UNIT))),
            (label + ": recovered health is used", dict(at, when=w, **{"set.grey": '"max(0, grey - %.0f)"' % n}))]


def guard_break(folder, text, name, block):
    """Blocked: the opponent plays a block stun lent by Paul. Without `guard_stun`
    he can't guard in it, which is just what a guard break is."""
    n = int(value(text, "frames")) - int(value(text, "active").split(",")[0]) + block
    state = "%s_%d" % (BREAK, n)
    src = open(os.path.join(folder, "reactions", "guard_mid.festate"), encoding="utf-8").read()
    src = re.sub(r"(?m)^guard_stun = .*\n", "", src)              # with it the engine lets him guard on; FightMan's guard_break_stun has none
    F.put_state(folder, "reactions", state, fields(src.replace("[State guard_hit]", "[State %s]" % state), {"frames": str(n)}))
    F.put_clip(folder, state, F.clip_block(folder, "guard_hit"))
    F.add_reaction(folder, state)
    row = {"slot": "guard_break", "guarded": True, "reaction": state, "override_air": True, "vertical": 0, "horizontal": 0}
    return fields(text, {"traits.guard_break": "1", "reaction_routes": G.jdump([row] + json.loads(value(text, "reaction_routes") or "[]"))}), {state: "Guard broken, %d frames" % n}


def attack(text, conf, heat=True, own_chip=None, own_heal=None):
    """Healing, timer cost and chip of one attack. heat=False: only healing, for a fighter without Heat."""
    dmg = float(value(text, "damage") or 0) * HP / 100
    if dmg <= 0 or not value(text, "active"):
        return text
    a0 = int(value(text, "active").split(",")[0])
    at = {"frames": "%d, %d" % (a0 - 1, int(value(text, "frames")) - 1), "clock": "state", "phase": "after_contact"}
    if not heat:
        return events(text, heal("Hit", dict(at, when={"landed": True}), heal_amount(dmg, conf["heal"])))
    hot = "gauge.heat_time > 0"
    if own_heal:                                    # the same healing in and out of Heat: [hit, blocked]
        out = [e for kind, n in zip(("landed", "guarded"), own_heal) if n for e in heal("Own healing (%s)" % kind, dict(at, when={kind: True}), n)]
    else:
        out = heal("Hit", dict(at, when={"landed": True, "test": "gauge.heat_time <= 0"}), heal_amount(dmg, conf["heal"]))
        out += heal("Hit in Heat", dict(at, when={"landed": True, "test": hot}), heal_amount(dmg, conf["heal_in_heat"]))
    chip = (own_chip or max(1, round(dmg * conf["chip"] / 100))) / HP
    raging = "opponent.health <= 0.25 && opponent.gauge.rage >= 1"                      # Rage takes less chip damage
    for less, test in ((1, "!(%s)" % raging), (conf.get("chip_in_rage", 1), "(%s)" % raging)):
        c = chip * less
        out.append(("Chip damage%s%s, never the last bit of health" % ("" if own_chip else " in Heat", "" if less == 1 else ", opponent in Rage"),
                    dict(at, when={"guarded": True, "test": ("" if own_chip else hot + " && ") + test + " && opponent.health > %.4f" % (c + 0.001)}, opponent_health_add="%.4f" % -c)))
    out.append(("Heat lost by a hit", dict(at, when={"landed": True, "test": hot}, **{"gauge_add.heat_time": -round(dmg * conf["cost_hit"])})))
    out.append(("Heat lost by a blocked hit", dict(at, when={"guarded": True, "test": hot}, **{"gauge_add.heat_time": -max(1, round(dmg * conf["cost_block"]))})))
    return events(text, out)


def rage_art(text, conf):
    """The first hit wipes what the opponent could recover; while the armour holds, hits do less damage (the rows of `power_crush` say when)."""
    a0, end, (a, b) = int(value(text, "active").split(",")[0]), int(value(text, "frames")) - 1, conf["armour"]
    # `custom_state.damage_taken` is not allowed in a state that attacks; the multiplier works anywhere
    return events(text, [("Rage Art: less damage while the armour holds", {"frame": a - 1, "clock": "state", "controller": {
                              "type": "DefenceMulSet", "target": "self", "value": conf["damage_taken"], "duration": b - a + 1}}),
                         ("Rage Art: the opponent's recoverable health is gone", {"frames": "%d, %d" % (a0 - 1, end), "clock": "state", "phase": "after_contact",
                                                                             "when": {"landed": True}, "opponent_gauge_set.no_grey": 2})])


def smash(text, conf):
    """Heat Smash: both fighters in strong slow motion from the moment it lands. The camera is left alone."""
    a0 = int(value(text, "active").split(",")[0])
    at = {"frames": "%d, %d" % (a0 - 1, int(value(text, "frames")) - 1), "clock": "state", "phase": "after_contact"}
    out = [("Heat Smash: the moment it lands", {**at, "when": {"landed": True}, "set.slow_at": '"match.frame"'})]
    v, n = conf["speed"], conf["ticks"]
    for a, b, speed in ((0, 1, 0.7), (1, 2, 0.4), (2, n - 6, v), (n - 6, n - 3, 0.45), (n - 3, n, 0.75)):       # down at once, up again quickly
        when = {"landed": True, "test": "slow_at > 0 && match.frame - slow_at >= %d && match.frame - slow_at < %d" % (a, b)}
        for who in ("opponent", "self"):
            out.append(("Heat Smash: slow motion (%s)" % who, {**at, "repeat": "true", "when": when, "controller": {
                "type": "TimeScale", "target": who, "value": speed, "duration": min(b - a, -int(-1 // speed) + 1)}}))
    return events(text, out)


def apply_recover(folder, heat):
    """The fighter who loses health remembers which part of it can come back."""
    p = os.path.join(folder, "internal", "rules", "13-functions.ferules")
    d = json.load(open(p, encoding="utf-8"))
    hot = "gauge.heat_time > 0" if heat else "0 > 1"
    lost = "max(0, hp_last - int(health * %d + 0.5))" % UNIT
    share = "(zhit == 3 ? {0} : zhit == 2 ? (%s ? 1 : 0.7) * {0} : %s ? 0.3 * {0} : 0 - 0.3 * {0})".replace("%s", hot).format(lost)
    d["data"]["functions"]["recoverable"] = {
        "vars": {"grey": 0, "hp_last": UNIT, "zhit": 0},      # zhit: 1 standing, 2 airborne, 3 blocked
        "on_hurt": [{"set": {"zhit": "opponent.gauge.all_grey > 0 ? 3 : hit.in_air ? 2 : 1"}}],   # all_grey: a Heat Burst's damage can all come back
        "on_guarded": [{"set": {"zhit": "3"}}],
        "per_frame": [{"set": {"grey": "int(max(0, min(%d - health * %d, gauge.no_grey > 0 ? 0 : grey + %s)) + 0.5)" % (UNIT, UNIT, share)}},
                      {"set": {"hp_last": "int(health * %d + 0.5)" % UNIT, "zhit": "0"}}]}
    G.write(p, json.dumps(d, indent=2))
    # the bar: a gauge that shows `grey` in percent of full health, copied every frame
    p = os.path.join(folder, "internal", "rules", "14-gauges.ferules")
    d = json.load(open(p, encoding="utf-8"))
    d["data"]["gauges"]["all_grey"] = {"max": 2, "start": 0, "per_frame": -1}      # set by the attacker on himself
    d["data"]["gauges"]["no_grey"] = {"max": 2, "start": 0, "per_frame": -1}       # set by the opponent's Rage Art
    d["data"]["gauges"]["recover"] = {"max": 100, "start": 0, "color": [0.62, 0.62, 0.66]}
    G.write(p, json.dumps(d, indent=2))
    p = os.path.join(folder, "internal", "rules", "03-actor_callbacks.ferules")
    d = json.load(open(p, encoding="utf-8"))
    row = next(x for x in d["data"]["actor_callbacks"] if x["slot"] == 9)
    row["sequence"].insert(0, {"op": "event", "event": {"when": {"test": "grey >= 0"}, "gauge_set": {"recover": "grey * 100 / %d" % UNIT}}})
    G.write(p, json.dumps(d, indent=2))


# Bars and words on the screen (1280 x 720). Player 2's are mirrored. Side: where the fighter stands when the round starts.
ORANGE, RED, DARK = [1.0, 0.5, 0.1], [0.95, 0.15, 0.1], [0.05, 0.05, 0.08]
HEAT_BAR = (96, 118, 300, 14)                      # x, y, width, height for player 1
GLOW = [([1.0, 0.45, 0.05], 0.35), ([1.0, 0.7, 0.15], 0.6)]                # colour and strength, taking turns every PULSE frames
PULSE = 12
CHAIN, FLICKER = (68, 90), 5                       # size of the chain on the screen; frames per burning picture


def hide_bars(folder):
    """A gauge with a colour gets a bar without a name."""
    p = os.path.join(folder, "internal", "rules", "14-gauges.ferules")
    d = json.load(open(p, encoding="utf-8"))
    for name in ("heat", "rage", "easy_power", "recover"):
        d["data"]["gauges"].get(name, {}).pop("color", None)
    G.write(p, json.dumps(d, indent=2))


def hud(folder, conf):
    """Shows what the player has: a Heat bar with a chain wrapped into an 8 (black: ready, grey: used, red and burning: Heat runs; heat_chain.py), a line when the Rage Art is ready, and Paul glows in Heat.
    The gauges of Heat, Rage and FightMan's own power lose their nameless bars."""
    hide_bars(folder)
    p = os.path.join(folder, "internal", "rules", "13-functions.ferules")
    d = json.load(open(p, encoding="utf-8"))
    d["data"]["functions"]["heat_input"] = {"vars": {"fwd": 0, "side": 0, "slow_at": 0, "counter_at": -9},
        # for throws that only follow a normal hit: they are decided before `hit.counter` is known, so look at the opponent just before
        "before_contacts": [{"when": {"test": "opponent.attack_frame > 0 && opponent.attack_frame <= opponent.move.first_active + 2"}, "set": {"counter_at": "match.frame"}}],
        "per_frame": [{"set": {"fwd": "input.forward > 0 ? min(fwd + 1, 60) : 0", "side": "side > 0 ? side : (position.x <= opponent.position.x ? 1 : 2)"}}]}
    G.write(p, json.dumps(d, indent=2))
    x, y, w, h = HEAT_BAR
    hot, ready = "gauge.heat_time > 0", "gauge.heat_time <= 0 && gauge.heat >= 1"
    rage = "health <= 0.25 && gauge.rage >= 1"
    ops = [{"op": "event", "event": {"when": {"test": "%s && int(match.frame / %d) %% 2 == %d" % (hot, PULSE, i)},
                                     "controller": {"type": "ColorTint", "color": c, "strength": s, "duration": 1}}} for i, (c, s) in enumerate(GLOW)]
    pw, ph, pixels = heat_chain.read()
    n = pw // heat_chain.W
    cell = "%s ? 2 + int(match.frame / %d) %% %d : gauge.heat >= 1 ? 0 : 1" % (hot, FLICKER, n - 2)
    for side in (1, 2):
        left = lambda a, b: a if side == 1 else 1280 - a - b                # a box of width b
        def draw(name, test, **c):
            ops.append({"op": "event", "event": {"when": {"test": "side == %d && %s" % (side, test)}, "controller": dict(c, id=name)}})
        way = "right" if side == 1 else "left"
        draw("heat_back", "health > 0", type="DrawRect", pos=[left(x - 2, w + 4), y - 2], size=[w + 4, h + 4], color=DARK, strength=0.75)
        draw("heat_bar", hot, type="DrawBar", pos=[left(x, w), y], size=[w, h], color=ORANGE, value="gauge.heat_time", max=conf["frames"], direction=way)
        draw("heat_bar", ready, type="DrawBar", pos=[left(x, w), y], size=[w, h], color=[0.55, 0.75, 1.0], value="1", max=1, direction=way)
        draw("heat_chain", "health > 0", type="DrawSprite", pos=[left(x, CHAIN[0]), y + h + 4], size=list(CHAIN), image="heat_chain.png", resolution=[pw, ph], pixels=pixels.hex(),
             frames=n, value=cell)
        draw("rage_text", rage, type="DrawText", pos=[left(x + CHAIN[0] + 12, 320), y + h + 40], size=[320, 26], text="RAGE ART READY  d/f+1+2", color=RED)
        draw("grey_text", "gauge.recover >= 1", type="DrawText", pos=[left(x + 240, 160), y + h + 7], size=[160, 22], text="REGAIN {value}%", value="gauge.recover", color=[0.85, 0.85, 0.9])
    p = os.path.join(folder, "internal", "rules", "03-actor_callbacks.ferules")
    d = json.load(open(p, encoding="utf-8"))
    row = next(r for r in d["data"]["actor_callbacks"] if r["slot"] == 9)
    row["sequence"][1:1] = ops
    G.write(p, json.dumps(d, indent=2))


def apply_dummy(folder, conf):
    """The training opponent: the same recoverable health and healing, no Heat."""
    for p in glob.glob(os.path.join(folder, "attacks", "*.festate")):
        text = open(p, encoding="utf-8").read()
        new = attack(text, conf, heat=False)
        if new != text:
            G.write(p, new)
    apply_recover(folder, heat=False)
    hide_bars(folder)


def apply(folder, files, conf, hot=None):
    labels = states(folder, files, conf)
    for p in glob.glob(os.path.join(folder, "attacks", "p_*.festate")):
        name, text = os.path.basename(p)[:-8], open(p, encoding="utf-8").read()
        plain = name[:-4] if name.endswith("_hot") else name
        text = attack(text, conf, own_chip=conf.get("chips", {}).get(name), own_heal=conf.get("heals", {}).get(name))
        if name in conf.get("all_recoverable", []):
            text = events(text, [("All of its damage can be recovered", {"frames": "0, %d" % (int(value(text, "frames")) - 1), "clock": "state", "repeat": "true", "gauge_set.all_grey": 2})])
        if name in conf.get("rage_art", {}).get("moves", []):
            text = rage_art(text, conf["rage_art"])
        if plain != name and (hot or {}).get(plain, {}).get("guard_break"):
            text, new = guard_break(folder, text, name, int(re.match(r"[+-]?\d+", hot[plain]["block"])[0]))
            labels.update(new)
        if plain in DOWN:
            text = engager(text, plain, conf)
        if name in conf["smash"]["states"]:
            text = smash(text, conf["smash"]["states"][name])
        G.write(p, text)
    apply_recover(folder, heat=True)
    hud(folder, conf)
    return labels
