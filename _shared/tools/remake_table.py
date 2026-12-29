"""Writes characters/<name>/remake.md: one page with everything needed to make a fighter again from your own copy of the game.

    python _shared/tools/remake_table.py            every fighter that has been built (has a fairness_combos.json)
    python _shared/tools/remake_table.py zaki       one fighter; `pipeline run <name> build` does this by itself

Taken from the recipes and tables themselves, so it can't disagree with the build. File counts come from the last computer where the files were
complete; without the files the old counts stay. For Paul it also writes move_data.csv out of 03_spec/character_spec.json.
"""
import csv
import glob
import json
import os
import re
import sys

PIPE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GUIDE = {"tekken8": "game.md", "bloody_roar_extreme": "EXTRACT.md", "kof_maximum_impact": "EXTRACT.md", "project_justice": "format.md", "mugen": "format.md"}
GAME = {"tekken8": "Tekken 8, PC", "bloody_roar_extreme": "Bloody Roar Extreme, Xbox (European disc)", "kof_maximum_impact": "KOF: Maximum Impact, PlayStation 2 (USA disc)",
        "project_justice": "Project Justice, Dreamcast (European disc)", "mugen": "a MUGEN character"}
load = lambda p: json.load(open(p, encoding="utf-8"))


def strings(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)
    elif isinstance(x, str):
        yield x


def paths(recipes):
    """{folder or file: numbers of single files named in it}; files that a step makes itself (04_blender) are left out."""
    out = {}
    for r in recipes:
        for s in strings(r):
            s = s.replace("\\", "/")
            if not re.match(r"(0[1-3]_\w+|05_generate/audio|Reference Material)/", s) or "tools/" in s:
                continue
            single = re.search(r"\.\w{2,9}$", s)
            many = single and re.search(r"/clips\w*/", s)
            out.setdefault(os.path.dirname(s) if many else s, set()).add(s)
    return out


def found(path):
    full = os.path.join(PIPE, path)
    if os.path.isdir(full):
        n = {}
        for f in os.listdir(full):
            e = os.path.splitext(f)[1].lower()
            if e:
                n[e] = n.get(e, 0) + 1
        return ", ".join("%d %s" % (v, k) for k, v in sorted(n.items(), key=lambda x: -x[1])[:4]) or "folder"
    if os.path.isfile(full):
        if "skeleton" in path and path.endswith(".json"):
            d = load(full)
            b = d.get("bones", d.get("nodes", d)) if isinstance(d, dict) else d
            return "%d bones" % len(b)
        return "1 file"
    return None


def paul_moves(folder):
    spec = load(os.path.join(PIPE, "03_spec", "character_spec.json"))
    rows = [(s["label"], s["section"], s["game_move"], s.get("game_index", ""), s["clip"], s["frames"], s.get("game_startup") or "",
             " ".join(str(h.get("level", "")) for h in s.get("hits", [])), " ".join(str(h.get("damage", "")) for h in s.get("hits", [])))
            for s in spec["states"].values() if s.get("game_move")]
    with open(os.path.join(folder, "move_data.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("name,section,game_move,game_index,clip,frames,startup,levels,damage".split(","))
        w.writerows(rows)
    return len(rows)


def page(name):
    folder = os.path.join(PIPE, "characters", name)
    recipes = [load(p) for p in sorted(glob.glob(os.path.join(folder, "recipe*.json")), key=len)]
    r = recipes[0]
    m, game, target = r["model"], r["game"], os.path.join(folder, "remake.md")
    old = dict(re.findall(r"(?m)^\| `([^`]+)` \| [^|]* \| ([^|]*) \|$", open(target, encoding="utf-8").read())) if os.path.exists(target) else {}
    v = r.get("vars", {})
    named = {k: x for k, x in v.items() if isinstance(x, str)} if isinstance(v, dict) else {}
    L = ["# %s: everything to make this fighter again" % r["name"], "", "Made by `_shared/tools/remake_table.py` from the recipe; don't edit by hand.", "",
         "| | |", "|---|---|", "| Your own copy of | %s |" % GAME.get(game, game),
         "| How to get the files out | [%s](../../games/%s/%s) |" % (GUIDE.get(game, "game.md"), game, GUIDE.get(game, "game.md"))]
    if os.path.exists(os.path.join(folder, "intake.md")):
        L.append("| This fighter's parts in the game's files | [intake.md](intake.md) |")
    L += ["| Height | %s m |" % m.get("height"), "| Model settings | `recipe.json`, block `model`: %s |" % ", ".join("`%s`" % k for k in m if k not in ("name", "clips"))]
    if r.get("rig"):
        L.append("| Bones for the engine | `recipe.json`, block `rig` |")
    if len(recipes) > 1:
        L.append("| More forms or costumes | %s |" % ", ".join("`%s`" % os.path.basename(p) for p in sorted(glob.glob(os.path.join(folder, "recipe_*.json")))))
    if game == "tekken8":
        L.append("| Moves | [move_data.csv](move_data.csv): %d moves with the game's name, number and clip; how they connect: `03_spec/character_spec.json` |" % paul_moves(folder))
    for f, what in (("moves.csv", "Moves"), ("strings.csv", "Strings"), ("throws.csv", "Throws"), ("chains.csv", "Chains"), ("attacks.csv", "Attack data"),
                    ("reactions.csv", "Reactions"), ("shots.csv", "Projectiles"), ("effects.csv", "Effects"), ("voices.csv", "Voices"), ("body_frames.csv", "Body frames")):
        p = os.path.join(folder, f)
        if os.path.exists(p):
            L.append("| %s | [%s](%s): %d rows |" % (what, f, f, sum(1 for _ in csv.reader(open(p, encoding="utf-8"))) - 1))
    if os.path.exists(os.path.join(folder, "borrowed.md")):
        L.append("| Borrowed from FightingEngine | [borrowed.md](borrowed.md) |")
    L += ["", "## Files that have to be there", "Put them exactly here. \"A complete set\" is what our own copy has, so you can compare.", "", "| Path | Used by name | A complete set |", "|---|---|---|"]
    if named:
        for k, x in named.items():
            if "/" in x and not x.startswith("04_"):
                recipes.append({"v": x})
    for p, names in sorted(paths(recipes).items()):
        L.append("| `%s` | %s | %s |" % (p, len(names) if os.path.basename(p).startswith("clips") and names != {p} else "yes", found(p) or old.get(p, "not counted")))
    L += ["", "## Build", "```powershell"]
    if game == "tekken8":
        L += [".\\pipeline status %s" % name, "```", "`status` lists the steps in order. The steps that read `moveset.motbin` need a reader that isn't in the public repository."]
    else:
        L += [".\\pipeline run %s %s" % (name, s) for s in ("model", "rig", "import", "build", "play")] + ["```", "The build should end with `errors: 0`."]
        if len(glob.glob(os.path.join(folder, "recipe_*.json"))):
            L.append("Forms and costumes have their own recipe: run `model`, `rig` and `import` for them first, see the [README](README.md) and `_shared/by_hand.md`.")
    open(target, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
    return target


if __name__ == "__main__":
    every = [os.path.basename(os.path.dirname(p)) for p in sorted(glob.glob(os.path.join(PIPE, "characters", "*", "recipe.json")))]
    for n in sys.argv[1:] or [n for n in every if os.path.exists(os.path.join(PIPE, "characters", n, "fairness_combos.json"))]:
        print(os.path.relpath(page(n), PIPE))
