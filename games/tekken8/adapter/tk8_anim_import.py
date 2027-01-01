"""Tekken 8 skeleton + animation importer for Blender (4.x / 5.x).

Reads files written by export_anim_json.py:
  skeleton.json        bones of SK_CH_base_dummy_msl (FModel .uemodel convention, cm)
  anim_XXXX_<name>.json  per-animation local bone rotations (+ Top/Trans translation)

Usage inside Blender:
    import importlib.util, sys
    spec = importlib.util.spec_from_file_location("tk8", r"...\\tk8_anim_import.py")
    tk8 = importlib.util.module_from_spec(spec); spec.loader.exec_module(tk8)
    arm = tk8.build_armature(r"...\\skeleton.json")
    tk8.import_anim(arm, r"...\\anim_0875_sWALK_00FLp.json")

The armature is built in centimetres with object scale 0.01, so 1 unit = 1 m in the
scene. Positions/rotations are mirrored across XZ (FModel stores Y flipped).
Each bone's rest matrix is the game's bind matrix, so a pose bone's basis is
simply inverse(rest_local) @ animated_local.
"""
import json

import bpy
from mathutils import Matrix, Quaternion, Vector

DEFAULT_BONE_LEN = 3.0  # cm, for bones without children


def _quat(q):
    # stored as (x, y, z, w) in FModel's .uemodel convention (Y mirrored).
    # Mirror across XZ to get true handedness, as the UEFormat importer does.
    return Quaternion((q[3], -q[0], q[1], -q[2])).normalized()


def _local_matrix(pos, q):
    return Matrix.Translation(Vector((pos[0], -pos[1], pos[2]))) @ _quat(q).to_matrix().to_4x4()


def build_armature(skeleton_path, name="TK8_Paul"):
    bones = json.load(open(skeleton_path))
    local = [_local_matrix(b["pos"], b["rot"]) for b in bones]
    world = []
    for i, b in enumerate(bones):
        p = b["parent"]
        world.append(local[i] if p < 0 else world[p] @ local[i])
    children = {}
    for i, b in enumerate(bones):
        children.setdefault(b["parent"], []).append(i)

    arm_data = bpy.data.armatures.new(name)
    arm = bpy.data.objects.new(name, arm_data)
    bpy.context.scene.collection.objects.link(arm)
    arm.scale = (0.01, 0.01, 0.01)
    arm["tk8_rest_local"] = json.dumps(
        {b["name"]: {"pos": list(b["pos"]), "rot": list(b["rot"])} for b in bones})

    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    ebones = []
    for i, b in enumerate(bones):
        eb = arm_data.edit_bones.new(b["name"])
        kids = children.get(i, [])
        length = DEFAULT_BONE_LEN
        if kids:
            d = max((world[k].translation - world[i].translation).length for k in kids)
            if d > 0.5:
                length = d
        eb.head = (0.0, 0.0, 0.0)
        eb.tail = (0.0, length, 0.0)
        eb.matrix = world[i]
        ebones.append(eb)
    for i, b in enumerate(bones):
        if b["parent"] >= 0:
            ebones[i].parent = ebones[b["parent"]]
            ebones[i].use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return arm


def _chain(bones, local):
    world = []
    for i, b in enumerate(bones):
        p = b["parent"]
        world.append(local[i] if p < 0 else world[p] @ local[i])
    return world


def import_anim_to(arm, skeleton_path, anim_path, action_name=None, root_scale=1.0,
                   unit_scale=0.01):
    """Key an animation onto ANY armature whose bones carry the game names
    (e.g. the one the UEFormat add-on builds), using that character's own bind
    pose from skeleton_path (export of the character's .uemodel).

    Works out each bone's fixed orientation offset between the game bind matrix
    and the Blender rest matrix, so it does not matter how the importer oriented
    the bones. root_scale multiplies Top/Trans translation (characters whose
    proportions differ from the animation's authoring body).
    """
    bones = json.load(open(skeleton_path))
    data = json.load(open(anim_path))
    scene = bpy.context.scene
    scene.render.fps = data.get("fps", 60)
    G = Matrix.Diagonal((unit_scale, unit_scale, unit_scale, 1.0))
    rest_local = [_local_matrix(b["pos"], b["rot"]) for b in bones]
    rest_world = _chain(bones, rest_local)
    names = [b["name"] for b in bones]

    # correction per Blender bone: B_rest = G @ O_rest @ R
    present = [i for i, n in enumerate(names) if n in arm.data.bones]
    corr = {}
    for i in present:
        B = arm.data.bones[names[i]].matrix_local
        corr[i] = (G @ rest_world[i]).inverted() @ B

    action = bpy.data.actions.new(action_name or data["name"])
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = action
    for n in names:
        pb = arm.pose.bones.get(n)
        if pb:
            pb.rotation_mode = "QUATERNION"

    tracks = data["tracks"]
    animated = {i for i in present if names[i] in tracks}
    # keep every ancestor of an animated bone keyed too (their pose can change)
    prev_rot = {}
    for f in range(max(1, data["frames"])):
        local = []
        for i, b in enumerate(bones):
            t = tracks.get(b["name"])
            if t is None:
                local.append(rest_local[i])
                continue
            q = t["q"][min(f, len(t["q"]) - 1)]
            if "p" in t:
                p = t["p"][min(f, len(t["p"]) - 1)]
                pos = [p[0] * root_scale, p[1] * root_scale, p[2] * root_scale]
            else:
                pos = b["pos"]
            local.append(_local_matrix(pos, q))
        world = _chain(bones, local)
        for i in animated:
            bone = arm.data.bones[names[i]]
            pb = arm.pose.bones[names[i]]
            B_t = G @ world[i] @ corr[i]
            if bone.parent is not None:
                pi = names.index(bone.parent.name)
                P_t = G @ world[pi] @ corr[pi] if pi in corr else bone.parent.matrix_local
                rel_rest = bone.parent.matrix_local.inverted() @ bone.matrix_local
                basis = rel_rest.inverted() @ P_t.inverted() @ B_t
            else:
                basis = bone.matrix_local.inverted() @ B_t
            loc, rot, _ = basis.decompose()
            pr = prev_rot.get(i)
            if pr is not None and pr.dot(rot) < 0:
                rot.negate()
            prev_rot[i] = rot
            pb.rotation_quaternion = rot
            pb.keyframe_insert("rotation_quaternion", frame=f + 1)
            if "p" in tracks[names[i]]:
                # only root-motion bones (Top/Trans) carry translation in the game data
                pb.location = loc
                pb.keyframe_insert("location", frame=f + 1)
            else:
                # rotation-only bone: keep the character's own bone lengths. Keying the
                # solved translation here stretched fingers/limbs by several cm wherever
                # the skeleton JSON's bind positions differ from the Blender armature.
                pb.location = (0.0, 0.0, 0.0)
    scene.frame_start = 1
    scene.frame_end = max(1, data["frames"])
    return action


def import_anim(arm, anim_path, action_name=None):
    data = json.load(open(anim_path))
    rest = json.loads(arm["tk8_rest_local"])
    scene = bpy.context.scene
    scene.render.fps = data.get("fps", 60)

    name = action_name or data["name"]
    action = bpy.data.actions.new(name)
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = action

    for bname, track in data["tracks"].items():
        pb = arm.pose.bones.get(bname)
        if pb is None or bname not in rest:
            continue
        r = rest[bname]
        rest_inv = _local_matrix(r["pos"], r["rot"]).inverted()
        prev = None
        for f, q in enumerate(track["q"]):
            pos = track["p"][f] if "p" in track else r["pos"]
            basis = rest_inv @ _local_matrix(pos, q)
            loc, rot, _ = basis.decompose()
            if prev is not None and prev.dot(rot) < 0:
                rot.negate()  # keep quaternions on one hemisphere for clean interpolation
            prev = rot
            pb.location = loc
            pb.rotation_quaternion = rot
            pb.keyframe_insert("location", frame=f + 1)
            pb.keyframe_insert("rotation_quaternion", frame=f + 1)
    scene.frame_start = 1
    scene.frame_end = max(1, data["frames"])
    return action
