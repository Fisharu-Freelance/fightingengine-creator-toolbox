"""Fisharu Fairness System: plays two built fighters against each other in the engine's simulator and compares their damage. About half a minute.

    .\\pipeline fairness check paul alice
    python fairness_check.py paul alice [--project alice=Alice-voice]        another build of the same fighter

Combos: characters/<name>/fairness_combos.json: "normal" (plain), "hard" (demanding to do, may be left out), "gauge" (spends a resource). Limits: settings.json. Only damage and distance are compared; feel needs playing.
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "07_test", "tools")]
import fairness as F            # noqa: E402
import simulate as M            # noqa: E402

KINDS = ("normal", "hard", "gauge")
FREE = re.compile(r"idle|walk|dash|guard|down_hold|down_head_hold|crouch$")          # a victim in one of these could have acted
START, HALF = 0.45, 60          # half the distance in metres; frames before the first hit in which the victim walks forward (standing still means guarding)


def load(name, project=None):
    d = json.load(open(os.path.join(ROOT, "characters", name, "fairness_combos.json"), encoding="utf-8"))
    d.setdefault("hard", {})
    d["folder"] = os.path.join(M.FE, "Projects", project or d["project"])
    if not os.path.exists(os.path.join(d["folder"], "character.fedef")):
        raise SystemExit("%s is not built" % d["folder"])
    recipe = json.load(open(os.path.join(ROOT, "characters", name, "recipe.json"), encoding="utf-8"))
    d["stamp"], d["now"] = F.read_stamp(d["folder"]), F.fighter(recipe["game"], name)
    return d


def script(inputs):
    """-> (frames before the combo, text for simulate.py)"""
    m = re.match(r"(2:3 n:62|2\+3:3 n:150) (.*)", inputs)                  # a transformation or Heat Burst first: the victim waits
    head, inputs = m.groups() if m else ("", inputs)
    lead = sum(int(x.split(":")[1]) for x in head.split())
    return lead, "%s n:6 %s n:70 | n:%d f:%d n:5" % (head, inputs, lead + 2, 40 if lead else HALF)


def read(r, lead):
    """-> damage of the combo, hits, metres the victim was carried, frames to the first hit, frames from the last hit until the victim can act (70 = longer than measured)"""
    t = r["trace"][M.START + lead:]
    v = [x["fighters"][1] for x in t]
    hits = [(i, a["health"] - b["health"]) for i, (a, b) in enumerate(zip(v, v[1:])) if a["health"] - b["health"] > 1e-6]
    if not hits:
        return 0, 0, 0.0, 0, 0
    chain = hits[:1]
    for h in hits[1:]:
        if any(FREE.search(x["state"]) for x in v[chain[-1][0] + 2:h[0]]):
            break
        chain.append(h)
    x = [f["humanoid_points"]["pelvis"][0] for f in v]
    return sum(h[1] for h in chain), len(chain), abs(x[min(len(x) - 1, chain[-1][0] + 60)] - x[chain[0][0]]), chain[0][0] - 6, min(70, next((i for i in range(2, 70) if chain[-1][0] + i < len(v) and FREE.search(v[chain[-1][0] + i]["state"])), 70))


def main(args):
    projects = {}
    while "--project" in args:
        i = args.index("--project")
        projects.update([args[i + 1].split("=", 1)])
        del args[i:i + 2]
    if len(args) != 2:
        raise SystemExit(__doc__)
    lim, f = F.settings()["check"], {n: load(n, projects.get(n)) for n in args}
    pairs = [(args[0], args[1]), (args[1], args[0])]
    jobs = [(a, b, kind, c, text) for a, b in pairs for kind in KINDS for c, (text, _) in f[a][kind].items()] + [(a, b, "jab", "fastest attack", f[a]["jab"]) for a, b in pairs]
    texts = [script(j[4]) for j in jobs]

    def side(pair):                                         # one engine process per side: loading a fighter takes longest and up to 2.5 GB
        mine = {"c%d" % i: texts[i][1] for i, j in enumerate(jobs) if j[:2] == pair}
        path = lambda n: os.path.join(f[n]["folder"], "character.fedef")
        return M.run(mine, START, p1=path(pair[0]), p2=path(pair[1]), jobs=1)
    with ThreadPoolExecutor(2) as ex:
        reports = {k: v for part in ex.map(side, pairs) for k, v in part.items()}
    out = [read(reports["c%d" % i], x[0]) for i, x in enumerate(texts)]
    bad, dropped, open_, best, mean = 0, 0, False, {}, {}
    print("%s %s" % (F.NAME, F.VERSION))
    for a, b in pairs:
        s, now = f[a]["stamp"], f[a]["now"]
        print("\n%s (%s) against %s" % (a, os.path.basename(f[a]["folder"]), b))
        if s != now:
            print("  !! built with other settings (%s): rebuild it first" % ("version %s, points %s; now %s" % (s["version"], s["points"], now["points"]) if s else "before this system existed"))
            bad += 1
        print("  factor %.3f x %g%s%s" % (now["game_factor"], now["fighter_factor"], ", custom" if now["custom"] else "", ", PROVISIONAL" if now["provisional"] else ""))
        for kind in KINDS + ("jab",):
            rows = [(j, r) for j, r in zip(jobs, out) if j[0] == a and j[2] == kind]
            for j, r in rows:
                print("  %-7s %-34s %5.1f in %d hits, carried %.1f m%s" % (kind, j[3], r[0], r[1], r[2], ", hits on frame %d" % r[3] if kind == "jab" else ""))
                if kind != "jab" and r[1] < f[a][kind][j[3]][1]:
                    dropped += 1
                    print("          DROPPED after %d of %d hits: not counted. Timing or size, not damage" % (r[1], f[a][kind][j[3]][1]))
                    continue
                if not r[1] or kind != "gauge" and r[2] > lim["carry_at_most_metres"]:
                    bad += 1
                    print("          FAIL: " + ("nothing hit" if not r[1] else "carries more than %g m" % lim["carry_at_most_metres"]))
            rows = [(j, r) for j, r in rows if kind != "jab" and r[1] >= f[a][kind][j[3]][1]]
            if rows:
                best[a, kind], mean[a, kind] = max(r[0] for _, r in rows), sum(r[0] for _, r in rows) / len(rows)
        plain = [r for j, r in zip(jobs, out) if j[0] == a and j[2] == "normal" and r[1] >= f[a]["normal"][j[3]][1]]
        for j, r in zip(jobs, out):                         # rule 10: a hard or costly combo gives more damage, more way or a longer knockdown than the plain ones
            if plain and j[0] == a and j[2] in ("hard", "gauge") and r[1] >= f[a][j[2]][j[3]][1]:
                more = [w for w, k in (("damage", 0), ("way", 2), ("knockdown", 4)) if r[k] > 1.05 * max(x[k] for x in plain)]
                print("  rule 10 %-34s %s" % (j[3], "rewarded: " + ", ".join(more) if more else "LOOK: not better than the best plain combo in damage, way or knockdown"))
        open_ |= f[a]["provisional"] or now["provisional"]
    print()
    m = [mean.get((n, "normal"), 0) for n in args]
    tests = [] if 0 in m else [("normal combos, average: %s %.1f, %s %.1f" % (args[0], m[0], args[1], m[1]), 100 * abs(m[0] - m[1]) / max(m), lim["normal_combos_differ_at_most_percent"], "% apart")]
    h = [mean.get((n, "hard"), 0) for n in args]
    if all(h):
        tests.append(("hard combos, average: %s %.1f, %s %.1f" % (args[0], h[0], args[1], h[1]), 100 * abs(h[0] - h[1]) / max(h), lim["normal_combos_differ_at_most_percent"], "% apart"))
    for n in args:
        tests += [("best combo without gauge of %s" % n, max(best.get((n, "normal"), 0), best.get((n, "hard"), 0)), lim["best_normal_combo_at_most"], ""), ("best combo with gauge of %s" % n, best.get((n, "gauge"), 0), lim["best_combo_with_gauge_at_most"], "")]
    for text, value, limit, unit in tests:
        bad += value > limit
        print("%-4s %-46s %5.1f%s (limit %g)" % ("ok" if value <= limit else "FAIL", text, value, unit, limit))
    if not all(m):
        print("---- averages not compared: every normal combo of one fighter dropped")
        bad += 1
    if dropped:
        print("\n%d combos dropped: correct their inputs in characters/<name>/fairness_combos.json, or that combo doesn't work on this opponent." % dropped)
    if open_:
        print("\nPROVISIONAL: a combo list or a game's factor still waits for real combos, so don't tune damage by this result yet.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
