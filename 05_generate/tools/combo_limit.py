"""A move works only so many times in one combo; after that it knocks down for good. Called by build_character.py.

Recipe, sheet: "limits": {"d,df,f+1": 2}     the third one that lands in the same combo knocks down, and nothing hits until the opponent is up
By hand: a variable that counts the move, set back at the first hit of a combo; in the move's reaction rules a row on top with
`when.test` = the count is reached; as its reaction a copy of the knockdown with `body_marks` ... "invincible": true.
"""
import json
import os
import re

import gen_fe as G
import tekken_floor as F

DOWN = "limit_down"


def apply(out, limits, moves):
    if not limits:
        return
    src = open(os.path.join(out, "reactions", "knockdown.festate"), encoding="utf-8").read()
    name = re.search(r"(?m)^\[State (\w+)\]", src).group(1)
    n = int(re.search(r"(?m)^frames = (\d+)", src).group(1))
    text = re.sub(r"(?m)^; (Reaction keys|Edit this).*\n", "", src).replace("[State %s]" % name, "[State %s]" % DOWN, 1)
    text = re.sub(r"(?m)^(frames = .*)$", lambda m: m.group(1) + "\nbody_marks = " + G.jdump([{"frames": [1, n], "invincible": True}]), text, count=1)
    F.put_state(out, "reactions", DOWN, text)
    F.put_clip(out, DOWN, F.clip_block(out, name))
    rules = os.path.join(out, "internal", "rules")
    p = os.path.join(rules, "23-reactions.ferules")
    d = json.load(open(p, encoding="utf-8"))
    table = next(v for v in walk(d["data"]) if v.get("knockdown") == name)
    table[DOWN] = DOWN
    G.write(p, json.dumps(d, indent=1))
    p = os.path.join(rules, "13-functions.ferules")
    d = json.load(open(p, encoding="utf-8"))
    count = {}
    for i, (key, uses) in enumerate(limits.items(), 1):
        var = count[key] = "limit_%d" % i
        found = [m for m in moves if m["_input"] == key]
        if not found:
            raise SystemExit("limits: no move with input %s in the table" % key)
        for m in found:
            q = os.path.join(out, "attacks", m["state"] + ".festate")
            text = open(q, encoding="utf-8").read()
            row = {"slot": "limit", "guarded": False, "when": {"test": "%s >= %d" % (var, uses)}, "reaction": DOWN, "override_air": True}
            old = re.search(r"(?m)^reaction_routes = (.*)$", text)
            if old:
                text = text.replace(old.group(0), "reaction_routes = " + G.jdump([row] + json.loads(old.group(1))), 1)
            else:
                text = re.sub(r"(?m)^(active = .*)$", lambda x: x.group(1) + "\nreaction_routes = " + G.jdump([row]), text, count=1)
            last = int(re.search(r"(?m)^active = \d+, (\d+)", text).group(1))
            k = 1 + max([int(x) for x in re.findall(r"\[Event (\d+)\]", text)] or [0])
            text = text.rstrip() + "\n\n[Event %d]\n; Landed: one of its %d uses in this combo is gone\nframe = %d\nclock = state\nwhen = %s\nset.%s = \"%s + 1\"\n" % (
                k, uses, last, G.jdump({"test": "contact.landed"}), var, var)
            G.write(q, text)
    d["data"]["functions"]["combo_limit"] = {"vars": {v: 0 for v in count.values()}, "on_hit": [{"when": {"test": "combo.hits == 0"}, "set": {v: "0" for v in count.values()}}]}
    G.write(p, json.dumps(d, indent=1))


def walk(d):
    if isinstance(d, dict):
        yield d
        for v in d.values():
            yield from walk(v)
