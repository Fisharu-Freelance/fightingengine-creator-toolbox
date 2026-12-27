"""Open an extracted fighter in Blender, with animations on its bones. Blender runs this file, not Python:

  blender.exe --python open_in_blender.py -- CHARACTER_FOLDER human_costume1 ali_0000 ali_0144

CHARACTER_FOLDER was written by extract_character.py. After it come one model name and any number of clip names.
The last clip is shown first; the others are in the Action list. Press the space bar to play.
Add --save FILE.blend at the end to save the scene and close (works with blender.exe -b, without a window).
"""
import importlib.util
import json
import os
import sys

sys.dont_write_bytecode = True

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
IMPORTER = os.path.join(HERE, "..", "..", "..", "04_blender", "tools", "tk8_anim_import.py")     # the pipeline's clip importer


def stop(text):
    print("ERROR: " + text, file=sys.stderr)
    sys.exit(2)


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    save = None
    if "--save" in a:
        k = a.index("--save")
        if k + 1 >= len(a):
            stop("--save needs a file name")
        save = os.path.abspath(a[k + 1])
        del a[k:k + 2]
        if os.path.exists(save):
            stop("%s already exists. Choose a new name." % save)
    if len(a) < 2:
        stop("give the character folder and a model name after --")
    folder, model, clips = os.path.abspath(a[0]), a[1], a[2:]
    glb, skeleton = os.path.join(folder, model + ".glb"), os.path.join(folder, model + "_skeleton.json")
    files = [os.path.join(folder, "clips_" + model.split("_")[0], c + ".json") for c in clips]
    for f in [glb, skeleton, IMPORTER] + files:
        if not os.path.isfile(f):
            stop("file not found: " + f)
    if model.split("_costume")[-1] != "1" and clips:
        print("Note: the clips were written for costume 1. Small differences in body size are possible.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    spec = importlib.util.spec_from_file_location("clip_import", IMPORTER)
    importer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(importer)
    for c, f in zip(clips, files):
        importer.import_anim_to(arm, skeleton, f, action_name=c)
        arm.animation_data.action.use_fake_user = True
        with open(f, encoding="utf-8") as h:
            frames = json.load(h)["frames"]
        bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, frames
        print("clip %s: %d frames" % (c, frames))
    bpy.context.scene.frame_set(1)
    for screen in bpy.data.screens:                    # show the textures at once
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces[0].shading.type = "MATERIAL"
    if save:
        bpy.ops.wm.save_as_mainfile(filepath=save)
        print("saved " + save)


main()
