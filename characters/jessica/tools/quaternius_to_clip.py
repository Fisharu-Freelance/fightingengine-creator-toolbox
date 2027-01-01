"""Export Blender actions to FightingEngine's 60-fps clip JSON.

Run with Blender, for example:
  blender --background --python quaternius_to_clip.py -- \
    --input UAL1_Standard.glb --output clips --actions Idle_Loop,Walk_Loop

The GLB is read in place. The script does not download or copy source assets.
Tracks remain in the imported armature's local space; no retargeting is done.
"""
import argparse
import json
import math
import os
import re
import sys

import bpy


TARGET_FPS = 60
POSITION_EPSILON = 1e-6


def convert_action(scene, armature, action):
    """Sample one action in its armature's local Blender space at 60 fps."""
    source_fps = scene.render.fps / scene.render.fps_base
    if source_fps <= 0:
        raise ValueError("scene frame rate must be positive")

    start, end = action.frame_range
    duration = max(0.0, end - start) / source_fps
    frame_count = max(1, math.ceil(duration * TARGET_FPS - 1e-9) + 1)
    animation_data = armature.animation_data_create()
    previous_action = animation_data.action
    old_frame = scene.frame_current + scene.frame_subframe
    animation_data.action = action

    rotations = {}
    positions = {}
    try:
        for sample in range(frame_count):
            source_frame = start + sample * source_fps / TARGET_FPS
            whole_frame = math.floor(source_frame)
            scene.frame_set(whole_frame, subframe=source_frame - whole_frame)
            bpy.context.view_layer.update()
            evaluated = armature.evaluated_get(bpy.context.evaluated_depsgraph_get())
            for pose_bone in evaluated.pose.bones:
                location, rotation, _scale = pose_bone.matrix_basis.decompose()
                rotations.setdefault(pose_bone.name, []).append(
                    [rotation.x, rotation.y, rotation.z, rotation.w]
                )
                positions.setdefault(pose_bone.name, []).append(
                    [location.x * 100.0, location.y * 100.0, location.z * 100.0]
                )
    finally:
        animation_data.action = previous_action
        whole_frame = math.floor(old_frame)
        scene.frame_set(whole_frame, subframe=old_frame - whole_frame)

    tracks = {}
    for bone_name, samples in rotations.items():
        track = {"q": samples}
        moved = positions[bone_name]
        if any(
            abs(sample[axis] - moved[0][axis]) > POSITION_EPSILON * 100.0
            for sample in moved[1:]
            for axis in range(3)
        ):
            track["p"] = moved
        tracks[bone_name] = track

    return {"name": action.name, "frames": frame_count, "fps": TARGET_FPS, "tracks": tracks}


def export_actions(input_path, output_dir, action_names=None, armature_name=None):
    """Import a GLB and export the requested actions (all when names are omitted)."""
    ext = os.path.splitext(input_path)[1].lower()
    if ext not in (".glb", ".gltf"):
        raise ValueError("input must be a .glb or .gltf file")
    if not os.path.isfile(input_path):
        raise FileNotFoundError(input_path)

    bpy.ops.import_scene.gltf(filepath=input_path)
    armatures = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
    if armature_name:
        armatures = [obj for obj in armatures if obj.name == armature_name]
    if len(armatures) != 1:
        names = ", ".join(obj.name for obj in armatures) or "none"
        raise ValueError("expected one armature; found: " + names)
    armature = armatures[0]

    actions = {action.name: action for action in bpy.data.actions}
    selected = list(actions) if action_names is None else action_names
    missing = [name for name in selected if name not in actions]
    if missing:
        raise ValueError("action(s) not found: " + ", ".join(missing))

    os.makedirs(output_dir, exist_ok=True)
    written = []
    for name in selected:
        clip = convert_action(bpy.context.scene, armature, actions[name])
        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", name).strip("._") or "clip"
        path = os.path.join(output_dir, safe_name + ".json")
        with open(path, "w", encoding="utf-8", newline="\n") as output:
            json.dump(clip, output, ensure_ascii=False, separators=(",", ":"))
            output.write("\n")
        written.append((path, clip["frames"], len(clip["tracks"])))
    return written


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="local Quaternius .glb or .gltf")
    parser.add_argument("--output", required=True, help="output directory for clip JSON")
    parser.add_argument("--actions", help="comma-separated exact action names; default: all")
    parser.add_argument("--armature", help="exact imported armature object name")
    args = parser.parse_args(argv)
    names = None if args.actions is None else [name.strip() for name in args.actions.split(",") if name.strip()]
    for path, frames, tracks in export_actions(args.input, args.output, names, args.armature):
        print("%s: %d frames, %d tracks" % (path, frames, tracks))


if __name__ == "__main__":
    if "--" not in sys.argv:
        raise SystemExit("pass converter options after Blender's --")
    main(sys.argv[sys.argv.index("--") + 1:])
