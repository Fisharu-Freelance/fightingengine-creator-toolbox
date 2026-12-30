"""Make the FightingEngine pack from the character's Blender file without opening Blender (the FE tab, as a command).

    blender -b --python 04_blender/tools/make_pack.py -- characters/<name>/recipe.json

Do NOT add --factory-startup: the add-on "FightingEngine Rig & Reactions" must be enabled in your Blender.
Block "rig" of the recipe, every line optional (without it the add-on decides, and the command prints what it chose):
  forward   -Y (Blender's front view shows the face), +Y, +X or -X
  pose      t_pose (arms straight out) or a_pose (arms halfway down)
  roles     {"pelvis": "bone", "chest": "bone", ...} only the parts the add-on gets wrong
Result: the folder model.out without .blend + "_pack", and next to it <folder>_check.png: the rest pose, the FightingEngine
mannequin's motion on your character, and your own first clip on the mannequin. LOOK AT THE PICTURE: arms and legs must bend the right way.
The pack is marked "automated_diagnostic_only": the add-on writes that when no person confirmed the poses in its tab.
"""
import importlib
import json
import math
import os
import shutil
import sys

import addon_utils
import bpy
import mathutils

PIPE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ADDON = "fightingengine_rig"
MARK = "built-by-make_pack.txt"


def stop(text):
    print("\nSTOPPED:", text)
    sys.stdout.flush()
    os._exit(2)


def full(p):
    return p if os.path.isabs(p) else os.path.join(PIPE, p)


def picture(scene, shots, path):
    """shots = [(armature, frame, angle)]: a row of pictures, each with only that fighter visible."""
    from bpy_extras.object_utils import world_to_camera_view  # noqa: F401  (loads the view layer code)
    import numpy as np
    cam = bpy.data.objects.new("check", bpy.data.cameras.new("check"))
    scene.collection.objects.link(cam)
    scene.camera, cam.data.type, cam.data.ortho_scale = cam, "ORTHO", 2.3
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light, scene.display.shading.color_type = "STUDIO", "TEXTURE"
    size = 360
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    row = []
    for n, (rig, frame, angle) in enumerate(shots):
        for o in scene.objects:
            if o.type == "MESH":
                o.hide_render = not any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers)
        scene.frame_set(frame)
        x, y, _ = rig.matrix_world.translation
        cam.location = (x + 6 * math.sin(angle), y - 6 * math.cos(angle), 0.95)
        cam.rotation_euler = (math.pi / 2, 0, angle)
        scene.render.filepath = path + ".%d.png" % n
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(scene.render.filepath)
        row.append(np.array(im.pixels[:], dtype="f4").reshape(size, size, 4))
        os.remove(scene.render.filepath)
    a = np.concatenate(row, 1)
    out = bpy.data.images.new("check", a.shape[1], a.shape[0])
    a[..., :3] = a[..., :3] * a[..., 3:] + 0.35 * (1 - a[..., 3:])
    a[..., 3] = 1
    out.pixels[:] = a.ravel()
    out.filepath_raw, out.file_format = path, "PNG"
    out.save()


def solve(scene, val, bridge, direction):
    """The mannequin's motion on the character (receive) or the character's on the mannequin (give)."""
    request, destination, stamp = val.prepare(scene, direction)
    job = bridge.Job(bridge.executable(bpy.context), request)
    try:
        job.process.wait(timeout=60)
        return val.finish(scene, direction, destination, stamp, job.result())
    finally:
        job.close()


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not args:
        stop("no recipe given")
    recipe = json.load(open(full(args[0]), encoding="utf-8"))
    conf, blend = recipe.get("rig", {}), full(recipe["model"]["out"])
    out = os.path.splitext(blend)[0] + "_pack"
    if not os.path.exists(blend):
        stop("%s is missing; run the step 'model' first" % blend)
    if os.path.exists(out) and not os.path.exists(os.path.join(out, MARK)):
        stop("%s exists and was not made by this tool; move it away first" % out)
    if not addon_utils.check(ADDON)[1] and not addon_utils.enable(ADDON, default_set=False):
        stop("the Blender add-on 'FightingEngine Rig & Reactions' is not installed")
    bpy.ops.wm.open_mainfile(filepath=blend)
    adapter, workflow, val, bridge, pack, check, helpers = (
        importlib.import_module(ADDON + "." + m)
        for m in ("rig", "workflow", "reaction_validation", "bridge", "pack_export", "model_check", "helper_bones"))
    scene = bpy.context.scene
    rig = next(o for o in scene.objects if o.type == "ARMATURE")
    if rig.animation_data:
        rig.animation_data.action = None
    for b in rig.pose.bones:
        b.matrix_basis.identity()
    bpy.context.view_layer.update()
    scene.fe_character = rig
    rig.fe_source_game, rig.fe_source_character = recipe.get("game", "?"), recipe.get("name", "?")

    if conf.get("roles"):
        wrong = [b for b in conf["roles"].values() if b not in rig.data.bones]
        if wrong:
            stop("rig.roles names bones the model does not have: " + ", ".join(wrong))
        adapter.set_roles(rig, conf["roles"])
    adapter.auto_map(rig)
    helpers.connect_new(rig)
    if conf.get("forward"):
        rig.fe_forward = conf["forward"]
    if conf.get("pose"):
        rig.fe_reference_kind = conf["pose"]
    print("1/4 body parts")
    roles = adapter.role_map(rig)
    for r in adapter.ROLES:
        print("  %-16s %s" % (r, roles.get(r, "-")))
    print("  forward %s | rest pose %s | height %.2f m" % (rig.fe_forward, rig.fe_reference_kind, workflow.measured_height(rig)))
    adapter.set_reference(rig, adapter.grounded(rig, adapter.capture(rig)), reviewed=True)

    print("2/4 model check")
    issues = check.refresh(scene, rig)["issues"]
    for i in issues:
        print("  %s: %s" % (i.get("kind"), " | ".join(str(v) for k, v in i.items() if k not in ("kind", "code") and v)))
    if any(i.get("kind") == "rigging" for i in issues):
        stop("repair the problems above first")

    rows = [(pack.clip_name_for(a, rig), a) + tuple(int(round(x)) for x in a.frame_range)
            for a in sorted(bpy.data.actions, key=lambda a: a.name) if pack.animates(a, rig)]
    if not rows:
        stop("the Blender file has no clips; list some under model.clips")
    print("3/4 test motions")
    scene.fe_own_reaction, scene.fe_start, scene.fe_end = rows[0][1:]
    shots = [(rig, 1, 0), (rig, 1, math.pi / 2)]
    for direction in ("receive", "give"):
        clone = solve(scene, val, bridge, direction)
        shots += [(clone, 20, 0), (clone, 20, math.pi / 2)]
    for o in scene.objects:
        o.hide_set(False)
    if os.path.isdir(out):
        shutil.rmtree(out)
    picture(scene, shots, out + "_check.png")

    print("4/4 pack,", len(rows), "clips")
    pack.export_pack(scene, out, rows, diagnostic=True)
    open(os.path.join(out, MARK), "w").write("made by 04_blender/tools/make_pack.py; safe to make again\n")
    print("saved", out, "\nlook at", out + "_check.png")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                               # Blender would end without an error code
        import traceback
        traceback.print_exc()
        stop(str(e))
