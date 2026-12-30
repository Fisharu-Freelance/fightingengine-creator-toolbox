"""Pictures of borrowed motions on your character, without the editor: FightingEngine's own solver puts them on the model.

    blender -b --python 04_blender/tools/preview_motions.py -- characters/<name>/recipe.json hit_high upper_launch down ...

Needs the built project and the pack (steps rig and build). For each state: four moments, seen from the side.
Result: 04_blender/renders/<project>_motions.png, one row per state in the order you typed them.
States that play one of the character's own clips are skipped (look at those in the .blend).
"""
import importlib
import importlib.util
import json
import math
import os
import re
import struct
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("make_pack", os.path.join(HERE, "make_pack.py"))
MP = importlib.util.module_from_spec(spec)
spec.loader.exec_module(MP)
FE = os.environ.get("FE_DIR") or os.path.join(os.environ["LOCALAPPDATA"], "Programs", "FightingEngine", "0.1.0")
SIZE = 300


def poses(path, bones):
    b = open(path, "rb").read()
    fr, nb = struct.unpack("<2I", b[8:16])
    at, names = 20, []
    for _ in range(nb):
        n = struct.unpack("<I", b[at:at + 4])[0]
        names.append(b[at + 4:at + 4 + n].decode())
        at += 4 + n
    w = np.frombuffer(b[at:], "<f4").reshape(fr, nb, 16)
    return w[:, [names.index(x) for x in bones]].tolist()


def source(project, library, clip):
    """A motion library as the solver wants it, and the clip's poses."""
    text = open(os.path.join(project, "character.feanim"), encoding="utf-8").read()
    where = json.loads(re.search(r"(?m)^motion_libraries = (.*)$", text).group(1))
    if library not in where:
        raise ValueError("motion library %s not found" % library)
    folder = os.path.join(project, os.path.dirname(where[library]))
    man = json.load(open(os.path.join(project, where[library]), encoding="utf-8"))
    rig = json.load(open(os.path.join(folder, man["model"]), encoding="utf-8"))
    bones = [{"name": n["name"], "parent": n["parent"]} for n in rig["nodes"]]
    files = {c["name"]: c.get("pose_file") for c in rig["clips"]}
    names = [b["name"] for b in bones]
    ref = poses(os.path.join(folder, files[man["reference"]["clip"]]), names)[man["reference"].get("frame", 0)]
    return {"bones": bones, "reference": ref, "roles": man["humanoid"], "helper_follow": {}, "method": "anatomical"}, poses(os.path.join(folder, files[clip]), names)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    recipe, states = json.load(open(MP.full(args[0]), encoding="utf-8")), args[1:]
    project = os.path.join(FE, "Projects", recipe["sheet"]["project"])
    blend = MP.full(recipe["model"]["out"])
    MP.addon_utils.enable(MP.ADDON, default_set=False)
    bpy.ops.wm.open_mainfile(filepath=blend)
    adapter, bridge, detail = (importlib.import_module(MP.ADDON + "." + m) for m in ("rig", "bridge", "detail_motion"))
    scene = bpy.context.scene
    rig = next(o for o in scene.objects if o.type == "ARMATURE")
    if rig.animation_data:
        rig.animation_data.action = None
    reg = json.load(open(os.path.join(os.path.splitext(blend)[0] + "_pack", "registration.json"), encoding="utf-8"))
    rig.fe_forward, target = reg["source_forward"], reg["body"]
    cam = bpy.data.objects.new("check", bpy.data.cameras.new("check"))
    scene.collection.objects.link(cam)
    scene.camera, cam.data.type, cam.data.ortho_scale = cam, "ORTHO", 2.8
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light, scene.display.shading.color_type = "STUDIO", "TEXTURE"
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    text = open(os.path.join(project, "character.feanim"), encoding="utf-8").read()
    rows = []
    for s in states:
        m = re.search(r"(?m)^\[State %s\]\n((?:(?!\[).*\n?)*)" % re.escape(s), text)
        lib, clip = (re.search(r'(?m)^%s = "?([^"\n]+)"?' % k, m.group(1)) if m else None for k in ("motion_library", "clip"))
        if not lib or not clip:
            print("  skipped", s, "(own clip, or no such state)")
            continue
        body, samples = source(project, lib.group(1).strip(), clip.group(1).strip())
        pick = [samples[int(i)] for i in np.linspace(0, len(samples) - 1, 4)]
        job = bridge.Job(bridge.executable(bpy.context), {"format": "fightingengine.retarget-job", "version": 1, "source": body,
                                                          "target": target, "samples": pick, "method": "anatomical"})
        try:
            job.process.wait(timeout=60)
            got = job.result()["clips"][0]["poses"]
        finally:
            job.close()
        row = []
        for p in got:
            adapter.apply_pose(rig, p)
            x, y, _ = rig.matrix_world @ rig.pose.bones[target["roles"]["pelvis"]].head
            cam.location, cam.rotation_euler = (x + 6, y, 1.0), (math.pi / 2, 0, math.pi / 2)
            scene.render.filepath = os.path.join(bpy.app.tempdir, "p.png")
            bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(scene.render.filepath)
            a = np.array(im.pixels[:], dtype="f4").reshape(SIZE, SIZE, 4)
            bpy.data.images.remove(im)
            a[..., :3] = a[..., :3] * a[..., 3:] + 0.35 * (1 - a[..., 3:])
            floor = int(SIZE * (0.5 - 1.0 / 2.8))
            a[floor:floor + 1, :, :3] = (0.9, 0.3, 0.2)
            a[..., 3] = 1
            row.append(a)
        rows.append(np.concatenate(row, 1))
        print("  %-28s %s / %s, %d frames" % (s, lib.group(1).strip(), clip.group(1).strip(), len(samples)))
    a = np.concatenate(rows[::-1], 0)
    path = os.path.join(os.path.dirname(HERE), "renders", recipe["sheet"]["project"] + "_motions.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out = bpy.data.images.new("sheet", a.shape[1], a.shape[0])
    out.pixels[:] = a.ravel()
    out.filepath_raw, out.file_format = path, "PNG"
    out.save()
    print("saved", path)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        import traceback
        traceback.print_exc()
        MP.stop(str(e))
