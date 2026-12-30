"""Turns the extracted tables of one fighter into the tables the build reads.

  python kofmi_table.py GAME.iso EXTRACTED/moves CHARACTER_FOLDER

  reactions.csv   reaction number -> what the victim plays standing, crouching and in the air (gPlayerDmgAnmArray), with length and first free frame
  attacks.csv     one row per hit of every attack: input, frames, level, damage, limb, reaction, invincible frames
  chains.csv      from attack, button, window, next attack
  shots.csv       one row per wave or geyser that the recipe's list kof.shots names: input, length and the numbers of its row in the attack table
Animation numbers are the original's; clip te_195 is animation 195. Edit the results by hand where you want another value; running this again overwrites them.
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kofmi_code as K

LIMB = {"hand": ("Hand", "LowerArm"), "foot": ("Foot", "Shin"), "forearm": ("LowerArm", "UpperArm"), "calf": ("Shin", "Thigh"), "thigh": ("Shin", "Thigh"), "upperarm": ("LowerArm", "UpperArm")}
ORDER = ["hand", "foot", "forearm", "calf", "upperarm", "thigh"]


def rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(path, head, data):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        w.writerows(data)
    print("%-40s %d rows" % (os.path.basename(path), len(data)))


def limbs(parts):
    """The outermost part on each side that hits, as (bone, from bone)."""
    out = []
    for side in "RL":
        have = [p[2:] for p in parts.split() if p.startswith(side + "_")]
        best = next((x for x in ORDER if x in have), None)
        if best:
            out.append("%s_%s<%s_%s" % (side, LIMB[best][0], side, LIMB[best][1]))
    return " ".join(out)


def main(iso, src, out):
    p = K.Program(iso)
    v = p.table("gPlayerDmgAnmArray", "h")
    states = {int(r["anim"]): r for r in rows(os.path.join(src, "states.csv"))}
    info = lambda a: [a, states.get(a, {}).get("total", ""), states.get(a, {}).get("free_from", ""), states.get(a, {}).get("invincible", "")]
    moves = rows(os.path.join(src, "moves.csv"))
    recipe = os.path.join(out, "recipe.json")
    shots = json.load(open(recipe, encoding="utf-8")).get("sheet", {}).get("kof", {}).get("shots", []) if os.path.exists(recipe) else []
    if shots:
        table, inputs = rows(os.path.join(src, "attack_rows.csv")), {r["anim"]: r["input"] for r in reversed(rows(os.path.join(src, "inputs.csv")))}
        keys = "level hit_height damage chip push meter reaction".split()
        write(os.path.join(out, "shots.csv"), "anim input frame total row".split() + keys,
              [[x["anim"], inputs.get(str(x["anim"]), ""), x["frame"], states[x["anim"]]["total"], x["row"]] + [table[x["row"]][k] for k in keys] for x in shots])
    used = sorted({int(r["reaction"]) for r in moves} | {int(table[x["row"]]["reaction"]) for x in shots})
    write(os.path.join(out, "reactions.csv"), ["reaction"] + ["%s_%s" % (a, b) for a in ("stand", "crouch", "air") for b in ("anim", "frames", "free", "invincible")],
          [[r] + info(v[r * 5]) + info(v[r * 5 + 1]) + info(v[r * 5 + 4]) for r in used])
    chains = rows(os.path.join(src, "chains.csv"))
    write(os.path.join(out, "attacks.csv"), "anim input hit start end total level hit_height damage chip push meter reaction limbs invincible counter_window cancel".split(),
          [[r["anim"], r["input"], r["hit"], r["start"], r["end"], r["total"], r["level"], r["hit_height"], r["damage"], r["chip"], r["push"], r["meter"], r["reaction"],
            limbs(r["hits_with"]), r["invincible"], r["counter_window"], r["cancel"]] for r in moves])
    write(os.path.join(out, "chains.csv"), "anim then first last to after_contact".split(), [[r[k] for k in ("anim", "then", "first", "last", "to", "only_after_contact")] for r in chains])


if __name__ == "__main__":
    main(*sys.argv[1:4])
