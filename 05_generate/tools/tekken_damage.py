"""Combo damage scaling (wavu.wiki/t/Combo), from `damage_scaling` in mechanics_paul.json.

juggle: percent for the 1st, 2nd, ... hit on an airborne opponent after the launcher; the last one repeats.
wall: further percent once the combo has used a wall splat (the engine's own rule, 06-combo).
lying: percent on an opponent lying on the floor.
Grounded strings are not scaled. Replaces FightMan's 80/70/60/50 for grounded combos and 80/50 for air hits.

`air_hits` counts the hits on an airborne opponent in this combo. The engine's own counts don't fit: hit.juggles starts again after a
bound, combo.hits also counts grounded hits before the launcher. Both still have the count before the current hit at contact.
"""
import json
import os


def scale(folder, conf):
    rules = os.path.join(folder, "internal", "rules")

    def edit(name, change):
        p = os.path.join(rules, name)
        d = json.load(open(p, encoding="utf-8"))
        change(d["data"])
        json.dump(d, open(p, "w", encoding="utf-8", newline="\n"), indent=2)

    def functions(d):
        f = d["functions"]["outgoing_air"]
        juggle, last = conf["juggle"], len(conf["juggle"]) - 1
        f["vars"]["air_hits"] = 0
        f["on_hit"] = [{"when": {"test": "!hit.in_air || combo.hits == 0"}, "set": {"air_hits": "0"}},
                       {"when": {"test": "hit.in_air && combo.hits > 0"}, "set": {"air_hits": "air_hits + 1"}}]
        # nearest whole number, at least 1: health is 100 here, so rounding down as Tekken does (190) would cost twice as much
        f["damage_dealt"] = [{"when": {"test": "hit.in_air && value > 0 && combo.hits > 0 && air_hits %s %d" % (">=" if i == last else "==", i)},
                              "value": "max(1, int(value * %d / 100 + 0.5))" % pct} for i, pct in enumerate(juggle)]
        f["damage_dealt"].append({"when": {"test": "!hit.in_air && value > 0", "opponent": {"stance": ["lying"]}},
                                  "value": "max(1, int(value * %d / 100 + 0.5))" % conf["lying"]})
    edit("13-functions.ferules", functions)
    edit("air_hit_damage.ferules", lambda d: d["air_hit_damage"].update(first_percent=100, later_percent=100))
    edit("06-combo.ferules", lambda d: d["combo"]["damage"].update(after_wall=conf["wall"]))
