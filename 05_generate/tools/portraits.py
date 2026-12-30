"""Puts the character select pictures into a built project. Called by build_character.py and rebuild_paul.py; by hand:

    <FightingEngine python> 05_generate/tools/portraits.py <project folder>

The pictures come from 04_blender/tools/portrait.py. To use your own art, put portrait.png (253 x 253) and portrait_large.png (253 x 144) into 04_blender/renders/portraits/<project>/.
"""
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def apply(out):
    art = os.path.join(ROOT, "04_blender", "renders", "portraits", os.path.basename(os.path.normpath(out)))
    names = {"portrait": "portrait.png", "portrait_large": "portrait_large.png"}
    if not all(os.path.exists(os.path.join(art, n)) for n in names.values()):
        print("portraits: none in", art, "- the select screen stays empty for this fighter")
        return
    os.makedirs(os.path.join(out, "portraits"), exist_ok=True)
    p = os.path.join(out, "character.json")
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    for key, n in names.items():
        shutil.copyfile(os.path.join(art, n), os.path.join(out, "portraits", n))
        d[key] = "portraits/" + n
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, indent=2)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    apply(sys.argv[1])
