"""How much to multiply a game's damage by, so that its combos take a similar share of health as the others'.

    python damage_fairness.py            table of all games that have a games/<game>/damage_rules.json
    python damage_fairness.py bloody_roar_extreme 20 14 18 25        the same for one combo: original damage of each hit

FightingEngine damage = original damage x "per point" from the table. Each fighter keeps its own game's combo scaling; only the
overall size changes. Tekken 8 is the yardstick because it was ported first, so its factor is always 1.
A new game needs one file. curve: {"kind": "per_hit", "percent": [first hit, second, ...; the last repeats]}
                               or {"kind": "minus_total", "floor": n}: every hit does 100% minus the damage so far, at least n%.
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
YARDSTICK = "tekken8"
LIMIT = (0.8, 1.25)              # further off than this: the reference combo or the rules are probably wrong, look again


def load():
    out = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "games", "*", "damage_rules.json"))):
        out[os.path.basename(os.path.dirname(p))] = json.load(open(p, encoding="utf-8"))
    return out


def combo_damage(rule, hits):
    """Damage of a combo in the original's own points."""
    c, total = rule["curve"], 0.0
    for i, power in enumerate(hits):
        if c["kind"] == "per_hit":
            share = c["percent"][min(i, len(c["percent"]) - 1)]
        elif c["kind"] == "minus_total":
            share = max(c["floor"], 100 - total)
        else:
            raise SystemExit("unknown curve: %s" % c["kind"])
        total += power * share / 100
    return total


def share(rule, hits=None):
    """Share of a full health bar, 0 to 1."""
    return combo_damage(rule, hits or rule["reference_combo"]) / rule["health"]


def factor(rule, yardstick, hits=None):
    f = share(yardstick) / share(rule, hits)
    return min(max(f, LIMIT[0]), LIMIT[1]), f


def main():
    games = load()
    if len(sys.argv) > 2:
        games, hits = {YARDSTICK: games[YARDSTICK], sys.argv[1]: games[sys.argv[1]]}, [float(x) for x in sys.argv[2:]]
    else:
        hits = None
    print("%-28s %6s %8s %8s %10s" % ("game", "health", "combo", "factor", "per point"))
    for name, r in games.items():
        f, raw = factor(r, games[YARDSTICK], None if name == YARDSTICK else hits)
        print("%-28s %6d %7.1f%% %8.2f %10.3f%s%s" % (r["name"], r["health"], 100 * share(r, None if name == YARDSTICK else hits), f, 100 / r["health"] * f,
              "" if r.get("reference_is_measured") or hits else "  reference combo not measured yet", "  (limited from %.2f)" % raw if f != raw else ""))


if __name__ == "__main__":
    main()
