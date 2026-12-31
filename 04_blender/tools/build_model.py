"""Build the character's Blender file from its exported parts: one skeleton, clean weights, plain materials, right height, clips.

    blender --factory-startup -b --python 04_blender/tools/build_model.py -- characters/<name>/recipe.json [--no-clips] [--out FILE]

Replaces nothing by hand: run it again after changing the recipe. It writes a new .blend (block "model" in the recipe: parts,
skeleton, height, textures, clips, out) and refuses to write over a file it did not make. After it, open the file in Blender and
do the FE tab by hand (_shared/by_hand.md, step 4): the add-on wants a person to look at the bone roles and the poses.

Parts: .uemodel (needs the add-on "UEFormat", import_uemodel) or .glb/.gltf (Blender's own importer).
What it does: 1 imports the parts, 2 hangs all of them on the first part's skeleton, 3 removes faces of materials that are listed under
"drop_materials", 4 folds helper bones into the bones the clips move (Tekken: tk8_weights.py; "weights": "tk8"), 5 removes bones nothing
needs, 6 makes plain materials from the baked textures (materials.json of bake_textures.py), 7 scales to "height" metres
(measured on the mesh, or up to the bone "height_bone"), 8 adds the clips
(single files, or folders: every clip in them).
"""
import importlib
import importlib.util
import json
import os
import sys

import bpy
import mathutils

HERE = os.path.dirname(os.path.abspath(__file__))
PIPE = os.path.dirname(os.path.dirname(HERE))
ADAPTER = os.path.join(PIPE, "games", "tekken8", "adapter")
MARK = "built_by_build_model"


def load(name):
    folder = ADAPTER if name in ("tk8_anim_import", "tk8_weights") else HERE
    spec = importlib.util.spec_from_file_location(name, os.path.join(folder, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def full(p):
    return p if os.path.isabs(p) else os.path.join(PIPE, p)


def is_clip(path):
    """index.json and the like lie in the same folders."""
    d = json.load(open(path, encoding="utf-8"))
    return isinstance(d, dict) and "tracks" in d and "name" in d


def stop(text):
    print("\nSTOPPED:", text)
    sys.stdout.flush()
    os._exit(2)


def import_part(path):
    before = set(bpy.data.objects)
    if path.lower().endswith(".uemodel"):
        import addon_utils
        name = next((m.__name__ for m in addon_utils.modules(refresh=False) if m.__name__.endswith("io_scene_ueformat")), None)
        if not name:
            stop("the Blender add-on UEFormat is not installed (it reads .uemodel files)")
        addon_utils.enable(name, default_set=False)
        ue = importlib.import_module(name + ".importer.import_context")
        opt = importlib.import_module(name + ".options")
        o = opt.UEModelOptions(link=True, scale_factor=0.01, import_sockets=False, import_morph_targets=False)
        ue.UEFormatImport(o).import_file(path)
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    arms, meshes = [o for o in new if o.type == "ARMATURE"], [o for o in new if o.type == "MESH" and o.vertex_groups]
    for o in new:
        if o not in arms and o not in meshes:
            bpy.data.objects.remove(o)
    if len(arms) != 1 or not meshes:
        stop("%s: expected one skeleton with skinned meshes, found %d skeletons, %d meshes" % (path, len(arms), len(meshes)))
    return arms[0], meshes


def only(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def merge_skeletons(main, other, meshes):
    """Fit a part to the body's skeleton. The same bone can rest elsewhere in the part's file (Tekken's faces have another neck
    length), so every vertex follows its bones from there to the body's rest pose. Bones only the part has are added."""
    move = {}
    for b in other.data.bones:                      # parents come first
        m = main.data.bones.get(b.name)
        if m:
            move[b.name] = m.matrix_local @ b.matrix_local.inverted()
        else:
            move[b.name] = move[b.parent.name] if b.parent else mathutils.Matrix.Identity(4)
    far = 0.0
    for o in meshes:
        names = [g.name for g in o.vertex_groups]
        inv, w = o.matrix_world.inverted(), o.matrix_world.copy()
        for v in o.data.vertices:
            gs = [(move[names[g.group]], g.weight) for g in v.groups if g.weight > 0 and names[g.group] in move]
            total = sum(x for _, x in gs)
            if total:
                p = w @ v.co
                q = sum(((m @ p) * x for m, x in gs), mathutils.Vector((0, 0, 0))) / total
                far = max(far, (q - p).length)
                v.co = inv @ q
        o.data.update()
    print("  %s: fitted to the body, moved by up to %.1f cm" % (meshes[0].name, far * 100))
    extra = [(b.name, b.parent.name if b.parent else None, move[b.name] @ b.matrix_local, b.length) for b in other.data.bones if b.name not in main.data.bones]
    if extra:
        only(main)
        bpy.ops.object.mode_set(mode="EDIT")
        for name, parent, m, length in extra:
            e = main.data.edit_bones.new(name)
            e.head, e.tail = (0, 0, 0), (0, length, 0)
            e.matrix = m
            e.parent = main.data.edit_bones.get(parent) if parent else None
        bpy.ops.object.mode_set(mode="OBJECT")
    for o in meshes:
        adopt(main, o)
    bpy.data.objects.remove(other)


def adopt(arm, mesh):
    w = mesh.matrix_world.copy()
    mesh.parent, mesh.parent_type = arm, "OBJECT"
    mesh.matrix_world = w
    for m in list(mesh.modifiers):
        mesh.modifiers.remove(m)
    mesh.modifiers.new("Armature", "ARMATURE").object = arm


def drop_faces(mesh, words):
    import bmesh
    bad = {i for i, m in enumerate(mesh.data.materials) if m and any(w in m.name for w in words)}
    if not bad:
        return 0
    bm = bmesh.new()
    bm.from_mesh(mesh.data)
    faces = [f for f in bm.faces if f.material_index in bad]
    bmesh.ops.delete(bm, geom=faces, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(mesh.data)
    bm.free()
    for i in sorted(bad, reverse=True):
        mesh.data.materials.pop(index=i)
    return len(faces)


def prune_bones(arm, meshes, extra):
    """Keep bones with weight, the ones asked for, and everything above them."""
    used = set(extra)
    for o in meshes:
        names = [g.name for g in o.vertex_groups]
        weighted = {names[g.group] for v in o.data.vertices for g in v.groups if g.weight > 0}
        for n in names:
            if n not in weighted or n not in arm.data.bones:
                o.vertex_groups.remove(o.vertex_groups[n])
        used |= weighted
    keep = set()
    for n in used:
        b = arm.data.bones.get(n)
        while b:
            keep.add(b.name)
            b = b.parent
    only(arm)
    bpy.ops.object.mode_set(mode="EDIT")
    for e in list(arm.data.edit_bones):
        if e.name not in keep:
            arm.data.edit_bones.remove(e)
    bpy.ops.object.mode_set(mode="OBJECT")


def material(mat, maps, folder, settings):
    mat.use_nodes = True
    t = mat.node_tree
    t.nodes.clear()
    out, b = t.nodes.new("ShaderNodeOutputMaterial"), t.nodes.new("ShaderNodeBsdfPrincipled")
    t.links.new(b.outputs[0], out.inputs[0])
    b.inputs["Roughness"].default_value = settings.get("roughness", 0.55)
    b.inputs["Metallic"].default_value = 0.0
    if "color" in settings:
        b.inputs["Base Color"].default_value = settings["color"] + [1.0]
    for key, sock in (("base", "Base Color"), ("rough", "Roughness"), ("metal", "Metallic"), ("normal", "Normal")):
        if key not in maps:
            continue
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(folder, maps[key]), check_existing=True)
        if key != "base":
            n.image.colorspace_settings.name = "Non-Color"
        if key == "normal":
            nm = t.nodes.new("ShaderNodeNormalMap")
            t.links.new(n.outputs[0], nm.inputs["Color"])
            t.links.new(nm.outputs[0], b.inputs["Normal"])
        else:
            t.links.new(n.outputs[0], b.inputs[sock])
        if key == "base" and settings.get("alpha"):
            t.links.new(n.outputs["Alpha"], b.inputs["Alpha"])


def materials(meshes, conf):
    """materials.json names the maps; "like" borrows another material's maps; "alpha" lists materials with cut-out edges."""
    if not conf.get("textures"):
        return []
    folder = full(conf["textures"])
    table = json.load(open(os.path.join(folder, "materials.json"), encoding="utf-8"))
    rules, missing = conf.get("materials", {}), []
    for mat in {m for o in meshes for m in o.data.materials if m}:
        name = mat.name.split(".")[0]
        s = rules.get(name, {})
        maps = table.get(s.get("like", name))
        if maps is None and "color" not in s:
            missing.append(name)
        material(mat, maps or {}, folder, s)
    return missing


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not args:
        stop("no recipe given")
    recipe = json.load(open(full(args[0]), encoding="utf-8"))["model"]
    out = full(args[args.index("--out") + 1] if "--out" in args else recipe["out"])
    if os.path.exists(out) and not os.path.exists(out + "." + MARK):
        stop("%s exists and was not made by this tool. Choose another name under model.out in the recipe." % out)
    missing = [p for p in recipe["parts"] + ([recipe["skeleton"]] if recipe.get("skeleton") else []) if not os.path.exists(full(p))]
    if missing:
        stop("files not found:\n  " + "\n  ".join(missing))
    bpy.ops.wm.read_factory_settings(use_empty=True)

    print("1/6 import", len(recipe["parts"]), "parts")
    arm, meshes = import_part(full(recipe["parts"][0]))
    for o in meshes:
        adopt(arm, o)
    for p in recipe["parts"][1:]:
        a, ms = import_part(full(p))
        merge_skeletons(arm, a, ms)
        meshes += ms
    arm.name = recipe.get("name", "Character") + "_Skeleton"

    dropped = sum(drop_faces(o, recipe.get("drop_materials", [])) for o in meshes)
    print("2/6 weights |", dropped, "faces of unwanted materials removed")
    clips = [] if "--no-clips" in args else [full(c) for c in recipe.get("clips", [])]
    files = [f for c in clips if os.path.exists(c) or stop("clip folder not found: " + c)
             for f in (sorted(os.path.join(c, x) for x in os.listdir(c) if x.endswith(".json") and is_clip(os.path.join(c, x))) if os.path.isdir(c) else [c])]
    clips = list({json.load(open(f))["name"]: f for f in files}.values())         # the same clip twice: the later folder wins
    if recipe.get("weights") == "tk8":
        W = load("tk8_weights")
        for o in meshes:
            plan, fallbacks = W.plan(arm, [g.name for g in o.vertex_groups])
            W.apply(o, plan)
            if fallbacks:
                print("  %s: helper bones without a rule, given to the nearest moving bone:" % o.name, ", ".join("%s -> %s" % f for f in fallbacks[:8]))
        pads = recipe.get("knuckle_pads")               # a glove's hard pad: {"mesh": part of its name, "R": vertex, "L": vertex}
        if pads:
            glove = next(o for o in meshes if pads["mesh"] in o.name)
            for side in "RL":
                W.fix_knuckle_pad(glove, arm, pads[side], side)
            W.shrink_knuckle_pad(glove, [pads["R"], pads["L"]])
    prune_bones(arm, meshes, recipe.get("keep_bones", []))
    print("  bones left:", len(arm.data.bones))

    print("3/6 materials")
    for m in materials(meshes, recipe):
        print("  no texture known for", m, "- add it to materials in the recipe")

    zs = [(o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices]
    top, low = max(zs), min(zs)
    if recipe.get("height_bone"):                    # a bone at the top of the skull: tall hair or a hat must not make the body smaller
        top, low = (arm.matrix_world @ arm.data.bones[recipe["height_bone"]].head_local).z, 0.0
    s = recipe["height"] / (top - low) if recipe.get("height") else 1.0
    arm.scale = [x * s for x in arm.scale]
    print("4/6 height %.2f m -> %.2f m" % (top - low, (top - low) * s))

    print("5/6 clips:", len(clips))
    if clips:
        T = load("tk8_anim_import")
        bpy.context.scene.render.fps = 60
        for c in clips:
            a = T.import_anim_to(arm, full(recipe["skeleton"]), c, root_scale=recipe.get("root_scale", 1.0))
            a.use_fake_user = True
        arm.animation_data.action = None
        for pb in arm.pose.bones:
            pb.matrix_basis.identity()
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    open(out + "." + MARK, "w").write("made by 04_blender/tools/build_model.py; safe to build again\n")
    print("6/6 saved", out)


if __name__ == "__main__":
    main()
