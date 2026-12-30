"""A power gauge and the moves that cost it. Called by build_character.py.

Recipe, sheet:
  "power": {"bars": 5, "start": 3, "dealt": 1.0, "taken": 1.5, "whiff": 3}
      bars, start   how many there are, how many a round starts with
      dealt, taken  hundredths of a bar for each percent of health the opponent / he himself loses
      whiff         hundredths of a bar for each attack that is started (0 = none)
  "supers": {"d,df,f,d,df,f+1": 1, "air d,df,f,d,df,f+1": 1}     the row's input and its price in bars; "air " before it = the attack in a jump
Supers themselves give nothing back. The super's freeze is the column `freeze`.
By hand: a gauge in the rules, an event on frame 0 of the move that takes the price, and on every command to it the condition gauge.power >= price.
"""
import json
import os
import re

import gen_fe as G
import tekken_defence as D

LEFT = 200                                                      # frames after a super's start in which damage fills nothing


def price(moves, prices):
    """Puts the price on the moves as "_cost". An unknown input stops the build."""
    for key, bars in prices.items():
        air, want = key.startswith("air "), key[4:] if key.startswith("air ") else key
        found = [m for m in moves if m["_air"] == air and m["_path"].strip() == want]
        if not found:
            raise SystemExit("supers: no %s move with input %s in the table" % ("air" if air else "ground", want))
        for m in found:
            m["_cost"] = bars


def need(m, when=None):
    """The condition of a command to this move: `when`, and enough power."""
    when = dict(when or {})
    if m.get("_cost"):
        test = "gauge.power >= %d" % (100 * m["_cost"])
        when["test"] = "(%s) && %s" % (when["test"], test) if when.get("test") else test
    return when


def rules(out, name, change):
    p = os.path.join(out, "internal", "rules", name)
    d = json.load(open(p, encoding="utf-8"))
    change(d["data"])
    G.write(p, json.dumps(d, indent=1))


def apply(out, conf, moves):
    bars = conf.get("bars", 3)
    rules(out, "14-gauges.ferules", lambda d: (d["gauges"].update(easy_power={"max": 100, "start": 0}), d["gauges"].update(power={"max": 100 * bars, "start": 100 * conf.get("start", 0), "color": [0.3, 0.6, 1.0]})))
    unit = 100                                                  # `health` in formulas is the share that is left, 0 to 1
    rules(out, "13-functions.ferules", lambda d: d["functions"].update(power={
        "vars": {"pw_own": 0, "pw_other": 0, "pw_gain": 0, "pw_wait": 0},
        "per_frame": [{"set": {"pw_gain": "pw_wait > 0 ? 0 : max(0, pw_own - health) * %.4g + max(0, pw_other - opponent.health) * %.4g" % (conf.get("taken", 1) * unit, conf.get("dealt", 1) * unit)}},
                      {"set": {"pw_own": "health"}}, {"set": {"pw_other": "opponent.health"}},
                      {"when": {"test": "pw_wait > 0"}, "set": {"pw_wait": "pw_wait - 1"}}]}))

    def callback(d):
        rows = next(x for x in d["actor_callbacks"] if x["slot"] == 9)["sequence"]
        rows.insert(0, {"op": "event", "event": {"when": {"test": "pw_gain > 0"}, "gauge_add": {"power": "pw_gain"}}})
    rules(out, "03-actor_callbacks.ferules", callback)
    for m in moves:
        p = os.path.join(out, "attacks", m["state"] + ".festate")
        if m.get("_cost"):
            new = [("Costs %d bar(s)" % m["_cost"], {"frame": 0, "clock": "state", "gauge_add.power": -100 * m["_cost"], "set.pw_wait": '"%d"' % LEFT})]
        elif conf.get("whiff"):
            new = [("Power for an attack", {"frame": 0, "clock": "state", "gauge_add.power": conf["whiff"]})]
        else:
            continue
        G.write(p, D.events(open(p, encoding="utf-8").read(), new))
