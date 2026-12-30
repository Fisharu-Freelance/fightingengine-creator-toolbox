"""Chained attacks and hit reactions: start their travel at zero.

  python kofmi_chain.py CHARACTER_FOLDER CLIPS_FOLDER PREFIX        e.g. characters/terry .../terry/clips_moving te

The game counts the travel of a chain from its first attack: the second attack's animation begins 0.8 m ahead, the
third one 1.6 m. In FightingEngine a move begins where the last one stands, so the fighter would jump past the
opponent. This tool takes away the travel the attack before has at the moment of the change. Needs attacks.csv, chains.csv
and reactions.csv (kofmi_table.py). Safe to run twice: the clip remembers what was taken away under "chain_start".
"""
import csv
import json
import os
import sys


def main(folder, clips, prefix):
    rows = lambda n: list(csv.DictReader(open(os.path.join(folder, n), encoding="utf-8")))
    attacks, before = {}, {}
    for r in rows("attacks.csv"):
        attacks.setdefault(int(r["anim"]), r)
    for c in rows("chains.csv"):
        if int(c["to"]) in attacks and not attacks[int(c["to"])]["input"]:
            before.setdefault(int(c["to"]), c)
    path = lambda n: os.path.join(clips, "%s_%03d.json" % (prefix, n))
    travel = lambda d: d["tracks"]["Root"]["p"]
    original = {}

    def load(n):                                               # the clip as the game has it
        if n not in original:
            d = json.load(open(path(n), encoding="utf-8"))
            old = d.pop("chain_start", [0, 0])
            for p in travel(d) if "p" in d["tracks"]["Root"] else []:
                p[0], p[1] = p[0] + old[0], p[1] + old[1]
            original[n] = d
        return original[n]

    for n, c in sorted(before.items()):
        a = int(c["anim"])
        if not (os.path.exists(path(n)) and os.path.exists(path(a))):
            continue
        t = travel(load(a))
        k = min(len(t) - 1, max(int(c["first"]), min(int(attacks[a]["start"]) + 1, int(c["last"]))))
        load(n)["_shift"] = [round(t[k][0], 3), round(t[k][1], 3)]
    # hit reactions on the ground begin with the hips up to 0.3 m back. The engine would add that at every hit of a combo, the game doesn't.
    hurt = {int(r[p + "_anim"]) for r in rows("reactions.csv") for p in ("stand", "crouch") if r[p + "_anim"] and r[p + "_frames"]} - {0}
    for n in sorted(hurt - set(before)):
        if os.path.exists(path(n)) and "p" in load(n)["tracks"]["Root"]:
            load(n)["_shift"] = [round(v, 3) for v in travel(load(n))[0][:2]]
    for n in list(before) + sorted(hurt - set(before)):
        d = original.get(n)
        if d and "_shift" in d:
            s = d.pop("_shift")
            for p in travel(d):
                p[0], p[1] = round(p[0] - s[0], 4), round(p[1] - s[1], 4)
            d["chain_start"] = s
            json.dump(d, open(path(n), "w", encoding="utf-8", newline="\n"))
            print(n, "after %s" % before[n]["anim"] if n in before else "reaction", "- taken away:", s, "- now starts at", [round(v) for v in travel(d)[0]])


if __name__ == "__main__":
    main(*sys.argv[1:4])
