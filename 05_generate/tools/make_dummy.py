"""Optional: a training dummy for a new game, made from a fighter that is already built.

    python make_dummy.py <project> <dummy name>        e.g. python make_dummy.py BloodyRoarYugo BloodyRoarDummy

Bring in the game's default player 1 character first, with a small move table (build_character.py): a dummy needs a jab, a string, a low,
a launcher, a throw and getting up; the rest is filled in. This copies that project under its own name, so the dummy has the game's rules
and you can go on changing the fighter without changing the dummy. Run it again to update the dummy.
Tekken's own dummy is older and made differently (build_dummy.py): FightMan's body with Tekken's rules.
Use it: Opponent in the editor, or  simulate.py --opponent <path of its character.fedef>
"""
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_fe as G             # noqa: E402
import build_paths as R        # noqa: E402

MARK = "built-by-make_dummy.txt"


def main(project, name):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name):
        raise SystemExit("the dummy's name may only have letters, digits and _")
    src, out = os.path.join(R.FE, "Projects", project), os.path.join(R.FE, "Projects", name)
    if not os.path.exists(os.path.join(src, "character.fedef")):
        raise SystemExit("no built project at " + src)
    if os.path.exists(out):
        if not os.path.exists(os.path.join(out, MARK)):
            raise SystemExit("%s exists and was not made by this tool; choose another name" % out)
        shutil.rmtree(out)
    shutil.copytree(src, out, ignore=shutil.ignore_patterns("*.bak", "built-by-*"))
    open(os.path.join(out, MARK), "w").write("Copied from %s by 05_generate/tools/make_dummy.py; do not edit by hand.\n" % project)
    title = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name)
    p = os.path.join(out, "character.json")
    d = json.load(open(p, encoding="utf-8"))
    d.update(id=name, name=title)
    json.dump(d, open(p, "w", encoding="utf-8"), indent=2)
    p = os.path.join(out, "internal", "rules", "01-_info.ferules")
    d = json.load(open(p, encoding="utf-8"))
    d["data"]["_info"].update(name=title, displayname=title)
    json.dump(d, open(p, "w", encoding="utf-8"), indent=2)
    n = len(G.lint(out))
    print("built", out, "| errors:", n)
    return n


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    sys.exit(1 if main(*sys.argv[1:]) else 0)
