"""Fisharu Fairness System: how much a game's damage is multiplied by, so that fighters of different games meet on equal terms.

    python fairness.py            table of all games, with the factor that is in use
    Rules, versions and how to change something: README.md. Your own numbers: settings.json.

Builds call fighter(game, name). FightingEngine damage = original damage x "points". The input for a new game is games/<game>/damage_rules.json:
  curve     {"kind": "per_hit", "percent": [first hit, second, ...; the last repeats]}
            {"kind": "minus_total", "floor": n}: every hit does 100% minus the damage so far, at least n%
  strength  optional, for games whose fighters have attack and defence values: the average fighter's "attack" and "takes" per form
            ("" = over all forms). An opponent from another game is treated as such an average fighter
  reference_combos   [{"name", "hits": original damage of each hit, "form": optional}], real standard combos of the game; instead of
            "hits" also "total": the damage the original shows for the whole combo
  wall_splats   optional: {"per_combo": n, "why": text}. How often one combo may throw the opponent against a wall, when the game has a rule
            of its own or the default (settings.json) would hamper it
  reference_is_measured   true once they are real. The factor uses them only when both games have real ones; until then it compares
            the bare rules with six equal hits of 20, and the build is stamped "provisional"
"""
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
NAME, VERSION = "Fisharu Fairness System", "1.2"
YARDSTICK = "tekken8"
EQUAL = [{"hits": [20] * 6}]
STAMP = "fairness.json"                                    # in every built project


def settings():
    path = os.path.join(HERE, "settings.json")
    try:
        s = json.load(open(path, encoding="utf-8"))
    except ValueError as e:
        raise SystemExit("%s is not valid JSON: %s" % (path, e))
    for group in ("game_factor", "fighter_factor"):
        for k, v in s[group].items():
            if not (group == "game_factor" and v == "auto") and not (isinstance(v, (int, float)) and not isinstance(v, bool) and 0.1 <= v <= 10):
                raise SystemExit("settings.json, %s, %s: must be a number from 0.1 to 10%s" % (group, k, ' or "auto"' if group == "game_factor" else ""))
    if not isinstance(s["balance_strength"], bool):
        raise SystemExit("settings.json, balance_strength: must be true or false")
    _splats("settings.json", s["wall_splats"])
    return s


def _splats(where, n):
    if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n <= 5:
        raise SystemExit("%s, wall_splats: must be a whole number from 0 to 5" % where)
    return n


def wall_splats(game, g=None):
    """Splats per combo for a game: its own rule, else the default."""
    own = (g or games()).get(game, {}).get("wall_splats")
    return _splats("games/%s/damage_rules.json" % game, own["per_combo"]) if own else settings()["wall_splats"]


def apply(folder, data):
    """Write the rules that aren't damage into a built project, and the stamp."""
    p = glob.glob(os.path.join(folder, "internal", "rules", "*-combo.ferules"))[0]
    d = json.load(open(p, encoding="utf-8"))
    d["data"]["combo"].setdefault("limits", {})["wall"] = data["wall_splats"]
    json.dump(d, open(p, "w", encoding="utf-8", newline="\n"), indent=2)
    stamp(folder, data)


def games():
    return {os.path.basename(os.path.dirname(p)): json.load(open(p, encoding="utf-8")) for p in sorted(glob.glob(os.path.join(ROOT, "games", "*", "damage_rules.json")))}


def combo_damage(rule, hits):
    """Damage of a combo in the original's own points."""
    c, total = rule["curve"], 0.0
    for i, power in enumerate(hits):
        if c["kind"] == "per_hit":
            pct = c["percent"][min(i, len(c["percent"]) - 1)]
        elif c["kind"] == "minus_total":
            pct = max(c["floor"], 100 - total)
        else:
            raise SystemExit("unknown curve: %s" % c["kind"])
        total += power * pct / 100
    return total


def strength(rule, form=""):
    s = rule.get("strength", {})
    return s.get(form) or {"attack": 1, "takes": 1}


def share(rule, combos):
    """Average share of a full health bar that these combos take from an average opponent in the original, 0 to 1."""
    one = [c["total"] if "total" in c else combo_damage(rule, c["hits"]) * strength(rule, c.get("form", ""))["attack"] * strength(rule)["takes"] for c in combos]
    return sum(one) / len(one) / rule["health"]


def measured(game, g):
    return bool(g[game].get("reference_is_measured") and g[YARDSTICK].get("reference_is_measured"))


def auto(game, g):
    """(factor, factor before the limits) from the data alone."""
    pick = lambda n: g[n]["reference_combos"] if measured(game, g) else EQUAL
    f = share(g[YARDSTICK], pick(YARDSTICK)) / share(g[game], pick(game))
    low, high = settings()["factor_limits"]
    return min(max(f, low), high), f


def fighter(game, name):
    """Everything a build needs for one fighter."""
    s, g = settings(), games()
    if game not in g:
        raise SystemExit("games/%s/damage_rules.json is missing: copy another game's and fill in its numbers" % game)
    given, own = s["game_factor"].get(game, "auto"), s["fighter_factor"].get(name, 1.0)
    factor = auto(game, g)[0] if given == "auto" else float(given)
    power = strength(g[game]) if s["balance_strength"] else {"attack": 1, "takes": 1}
    return {"system": NAME, "version": VERSION, "custom": given != "auto" or own != 1 or not s["balance_strength"],
            "provisional": given == "auto" and game != YARDSTICK and not measured(game, g), "game": game, "fighter": name,
            "game_factor": round(factor, 4), "fighter_factor": own, "points": round(100 / g[game]["health"] * factor * own, 5),
            "wall_splats": wall_splats(game, g), "vs_other_games": {"deals": power["takes"], "takes": power["attack"]}}


def stamp(folder, data):
    json.dump(data, open(os.path.join(folder, STAMP), "w", encoding="utf-8"), indent=1)


def read_stamp(folder):
    p = os.path.join(folder, STAMP)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def table():
    g, s = games(), settings()
    print("%s %s" % (NAME, VERSION))
    print("%-28s %6s %8s %8s %8s" % ("game", "health", "auto", "in use", "points"))
    for name, r in g.items():
        f, raw = auto(name, g)
        used = s["game_factor"].get(name, "auto")
        used = f if used == "auto" else used
        print("%-28s %6d %8.3f %8.3f %8.3f%s%s" % (r["name"], r["health"], f, used, 100 / r["health"] * used, "" if name == YARDSTICK or measured(name, g) else
              "  provisional: needs real combos", "  (limited from %.2f)" % raw if f != raw else ""))
        if r.get("reference_is_measured"):
            print("    real combos: %s of the bar" % ", ".join("%.0f%%" % (100 * share(r, [c])) for c in r["reference_combos"]))
    print("wall splats per combo: %s" % ", ".join("%s %d" % (r["name"], wall_splats(n, g)) for n, r in g.items()))
    for n, v in s["fighter_factor"].items():
        print("  %-26s x%g" % (n, v))


if __name__ == "__main__":
    table()
