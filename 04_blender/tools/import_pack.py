"""Import a FightingEngine pack without the editor (the editor's File > New Character Sheet, as a command).

    python 04_blender/tools/import_pack.py characters/<name>/recipe.json

Runs with FightingEngine's own Python and calls the editor's own import, so the result is the same kind of project.
Reads the pack that make_pack.py made (model.out without .blend + "_pack"), writes Projects/<sheet.import>.
Recipe, block "sheet": import = name of the project to make; root_bone = the bone that carries the fighter over the floor;
movement.idle = the standing clip (else the first clip of the pack).
It only replaces a project it made itself.
"""
import json
import os
import re
import shutil
import struct
import sys
from pathlib import Path

PIPE = Path(__file__).resolve().parents[2]
FE = Path(os.environ.get("FE_DIR") or os.path.join(os.environ["LOCALAPPDATA"], "Programs", "FightingEngine", "0.1.0"))
MARK = "built-by-import_pack.txt"


def main(path):
    recipe = json.load(open(path if os.path.isabs(path) else PIPE / path, encoding="utf-8"))
    sheet, blend = recipe["sheet"], Path(recipe["model"]["out"])
    pack = (blend if blend.is_absolute() else PIPE / blend).with_suffix("")
    pack = pack.with_name(pack.name + "_pack")
    out = FE / "Projects" / sheet["import"]
    if not (pack / "pack.json").exists():
        raise SystemExit("%s is missing; run the step 'rig' first" % pack)
    if not re.fullmatch(r"[A-Za-z0-9_-]+", sheet["import"]):
        raise SystemExit("sheet.import must be a plain folder name (letters, digits, - and _)")
    if out.exists() and not (out / MARK).exists():
        raise SystemExit("%s exists and was not made by this tool. Choose another name for sheet.import." % out)
    engine = FE / "Runtime" / "engine"
    sys.path[:0] = [str(engine / "editor" / "python"), str(engine / "tools"), str(engine)]
    from creator.project_import import ImportRequest, create_project, review_import
    model = json.load(open(pack / "fighter.json", encoding="utf-8"))
    names, clips = [n["name"] for n in model["nodes"]], [c["name"] for c in model["clips"]]
    idle = sheet.get("movement", {}).get("idle", [clips[0]])[0]
    if idle not in clips:
        raise SystemExit("the idle clip %r is not in the pack; add it to model.clips. In the pack: %s" % (idle, ", ".join(clips[:20])))
    idle = clips.index(idle)
    frames = struct.unpack("<I", (pack / model["clips"][idle]["pose_file"]).read_bytes()[8:12])[0]
    root = sheet.get("root_bone") or names[0]
    if root not in names:
        raise SystemExit("sheet.root_bone %r is not a bone of the model. First bones: %s" % (root, ", ".join(names[:12])))
    if out.exists():
        shutil.rmtree(out)
    request = ImportRequest(model=pack / "fighter.json", destination=out, label=recipe.get("name", sheet["project"]),
                            root_bone=root, idle_clip=idle, idle_frames=frames, copy_assets=True)
    never = lambda: False                                   # noqa: E731  ("cancelled?")
    review_import(request, cancelled=never)
    create_project(request, cancelled=never)
    (out / MARK).write_text("made by 04_blender/tools/import_pack.py; safe to make again\n")
    print("imported", out, "| root bone", root, "|", len(names), "bones")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
