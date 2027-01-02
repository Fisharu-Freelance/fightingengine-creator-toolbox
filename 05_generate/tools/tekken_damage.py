"""Combo damage scaling (wavu.wiki/t/Combo), from `damage_scaling` in mechanics_paul.json.

juggle: percent for the 1st, 2nd, ... hit on an airborne opponent after the launcher; the last one repeats.
wall: further percent once the combo has used a wall splat (the engine's own rule, 06-combo).
lying: percent on an opponent lying on the floor.
counter: percent for a counter hit that starts a combo.
rage: percent for all hits while Rage is available (25% health or less, Rage Art not used yet); only Paul has the gauge.
A low parry counts as the launcher: the first hit after it already does juggle[0] percent. Wavu gives no percentage, but its totals for
Paul's low parry combos (Paul_combos) come out exactly this way. `parried` is the frame of the parry, set by the state tk_low_parry.
Grounded strings are not scaled. Replaces FightMan's 80/70/60/50 for grounded combos and 80/50 for air hits.

`air_hits` counts the hits on an airborne opponent in this combo. The engine's own counts don't fit: hit.juggles starts again after a
tornado, combo.hits also counts grounded hits before the launcher. Both still have the count before the current hit at contact.
"""
import json
import os

PARRIED = "(combo.hits > 0 || match.frame - parried < 100)"      # the parried opponent lands again before that


def scale(folder, conf, rage=False):
    rules = os.path.join(folder, "internal", "rules")

    def edit(name, change):
        p = os.path.join(rules, name)
        d = json.load(open(p, encoding="utf-8"))
        change(d["data"])
        json.dump(d, open(p, "w", encoding="utf-8", newline="\n"), indent=2)

    def functions(d):
        f = d["functions"]["outgoing_air"]
        juggle, last = conf["juggle"], len(conf["juggle"]) - 1
        f["vars"].update(air_hits=0, parried=-999)
        f["on_hit"] = [{"when": {"test": "!hit.in_air || !%s" % PARRIED}, "set": {"air_hits": "0"}},
                       {"when": {"test": "hit.in_air && %s" % PARRIED}, "set": {"air_hits": "air_hits + 1"}}]
        # nearest whole number, at least 1: health is 100 here, so rounding down as Tekken does (190) would cost twice as much
        f["damage_dealt"] = [{"when": {"test": "hit.in_air && value > 0 && %s && air_hits %s %d" % (PARRIED, ">=" if i == last else "==", i)},
                              "value": "max(1, int(value * %d / 100 + 0.5))" % pct} for i, pct in enumerate(juggle)]
        f["damage_dealt"].append({"when": {"test": "hit.counter && value > 0 && combo.hits == 0"},
                                  "value": "int(value * %d / 100 + 0.5)" % conf["counter"]})
        f["damage_dealt"].append({"when": {"test": "!hit.in_air && value > 0", "opponent": {"stance": ["lying"]}},
                                  "value": "max(1, int(value * %d / 100 + 0.5))" % conf["lying"]})
        if rage:                                 # the first matching row decides, so the bonus goes into every one
            f["damage_dealt"].append({"when": {"test": "value > 0"}, "value": "int(value * 100 / 100 + 0.5)"})
            for row in f["damage_dealt"]:
                row["value"] = row["value"].replace("/ 100", "/ 100 * (health <= 0.25 && gauge.rage >= 1 ? %d : 100) / 100" % conf["rage"])
    edit("13-functions.ferules", functions)
    edit("air_hit_damage.ferules", lambda d: d["air_hit_damage"].update(first_percent=100, later_percent=100))
    edit("06-combo.ferules", lambda d: d["combo"]["damage"].update(after_wall=conf["wall"]))
