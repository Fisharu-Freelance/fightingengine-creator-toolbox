"""Fold Tekken 8 helper-bone weights into the main animated bones.

The game drives ADR_* twist/muscle/half bones with its runtime rig; the animation
data only covers the main skeleton. FightingEngine retargets only main bones, so
helper weights must be merged into the bone each helper belongs to or the mesh
stretches. Rules are by name; anything unmatched falls back to the nearest
animated ancestor and is reported.
"""
import re
from collections import defaultdict

# Bones that carry animation in the fullbody pool (from tk8anim decode of Paul).
ANIMATED = {
    "BASE", "Top", "Trans", "Rot", "Hip", "C_Leg", "Spine1", "Spine2", "Neck", "Head", "MUKI",
    "KOSI_NULL2", "MUNE_jnt", "HARA_ROT1", "BUKI_1_jnt", "BUKI_2_jnt",
}
for s in ("L", "R"):
    ANIMATED |= {f"{s}_{b}" for b in ("Shoulder", "UpperArm", "LowerArm", "Hand", "Have", "Have2",
                                       "UpperLeg", "LowerLeg", "Foot", "Toe")}
    ANIMATED |= {f"PMP_{s}_{b}" for b in ("Chest", "LowerArm", "LowerArm_fore", "LowerLeg", "Shoulder",
                                           "UpperArm", "UpperLeg")}

# (regex on helper name, [(main bone template, share)]); {s} = side letter
RULES = [
    (r"(Thumb|Index|Middle|Ring|Pinky)\d", None),  # handled in _finger_target
    (r"UpperArm|Bicep|Tricep|Deltoid|Armpit|Brachialis", [("{s}_UpperArm", 1.0)]),
    (r"Elbow", [("{s}_UpperArm", 0.5), ("{s}_LowerArm", 0.5)]),
    (r"Forearm", [("{s}_LowerArm", 1.0)]),
    (r"Wrist", [("{s}_LowerArm", 0.5), ("{s}_Hand", 0.5)]),
    (r"Thigh|Hamstring|Quad", [("{s}_UpperLeg", 1.0)]),
    (r"Knee", [("{s}_UpperLeg", 0.5), ("{s}_LowerLeg", 0.5)]),
    (r"Shin|Calf", [("{s}_LowerLeg", 1.0)]),
    (r"Ankle", [("{s}_LowerLeg", 0.5), ("{s}_Foot", 0.5)]),
    (r"Pelvis|Glute|Butt|Hip", [("Hip", 0.5), ("{s}_UpperLeg", 0.5)]),
    (r"Shoulder|Clavicle|Scapula|Traps", [("{s}_Shoulder", 0.5), ("Spine2", 0.5)]),
    (r"Lat|Pec|Chest|Rib|Back|Breast", [("Spine2", 1.0)]),
    (r"Abs|Belly|Waist|Oblique|Stomach", [("Spine1", 1.0)]),
    (r"Head_bnd_hlf|Nape|Throat", [("Neck", 0.5), ("Head", 0.5)]),
    (r"Neck", [("Neck", 1.0)]),
]


def _side(name):
    m = re.search(r"(?:^|_)([LR])_", name)
    return m.group(1) if m else None


def _finger_target(name, side):
    """Finger helpers. *Up_mus / *_hlf sit across a knuckle: split half to the
    previous segment and half to the named one. Others go 100% to the segment."""
    m = re.search(r"(Thumb|Index|Middle|Ring|Pinky)(\d)", name)
    if not (m and side):
        return None
    f, n = m.group(1), int(m.group(2))
    me = f"{side}_{f}{n}"
    if re.search(r"Up_mus|_hlf", name) and n > 0:
        prev = f"{side}_{f}{n-1}"
        return [(prev, 0.5), (me, 0.5)]
    return [(me, 1.0)]


def _nearest_animated(bone):
    p = bone.parent
    while p is not None and p.name not in ANIMATED:
        p = p.parent
    return p.name if p else None


def plan(arm, group_names):
    """Return {helper: [(main, share)]} and list of fallbacks used."""
    out, fallbacks = {}, []
    for g in group_names:
        if g in ANIMATED:
            continue
        bone = arm.data.bones.get(g)
        if bone is None:
            continue
        if not g.startswith("ADR_"):
            # non-helper bones (fingers, face, hair, cloth) follow their parents in Blender
            continue
        side = _side(g)
        target = None
        for pat, dests in RULES:
            if re.search(pat, g):
                if dests is None:
                    target = _finger_target(g, side)
                    break
                if any("{s}" in d for d, _ in dests) and side is None:
                    continue
                target = [(d.format(s=side), w) for d, w in dests]
                break
        if target is None or not all(arm.data.bones.get(d) for d, _ in target):
            anc = _nearest_animated(bone)
            target = [(anc, 1.0)] if anc else None
            fallbacks.append((g, anc))
        if target:
            out[g] = target
    return out, fallbacks


def apply(mesh, mapping):
    """Merge helper vertex groups into their main bones; remove the helpers."""
    vg = mesh.vertex_groups
    idx = {g.index: g.name for g in vg}
    adds = defaultdict(lambda: defaultdict(float))
    for v in mesh.data.vertices:
        for ge in v.groups:
            n = idx[ge.group]
            if n in mapping and ge.weight > 0:
                for dest, share in mapping[n]:
                    adds[dest][v.index] += ge.weight * share
    for dest, per_vert in adds.items():
        g = vg.get(dest) or vg.new(name=dest)
        for vi, w in per_vert.items():
            g.add([vi], w, "ADD")
    for n in mapping:
        g = vg.get(n)
        if g:
            vg.remove(g)
    return len(mapping)


def fix_knuckle_pad(mesh, arm, seed_vertex, side, blend_half_width=0.012):
    """Re-weight a glove's knuckle pad (one mesh island) so the part past the
    knuckles follows the proximal finger bones (X1).

    In Paul's red dogi the pad island is weighted mostly to Hand/X0, so in a
    fist it stays straight while the fingers curl out from under it. For each
    pad vertex: interpolate between the two nearest fingers across the hand,
    then blend from the old weights to X1 with a smoothstep centred on that
    finger's knuckle (MCP) line. seed_vertex is any vertex on the pad island
    (Paul: R 31137, L 30669).
    """
    import bmesh
    inv = mesh.matrix_world.inverted() @ arm.matrix_world
    B = arm.data.bones
    h = lambda n: inv @ B[n].head_local
    bm = bmesh.new(); bm.from_mesh(mesh.data); bm.verts.ensure_lookup_table()
    seen = {seed_vertex}; st = [bm.verts[seed_vertex]]
    while st:
        x = st.pop()
        for e in x.link_edges:
            y = e.other_vert(x)
            if y.index not in seen:
                seen.add(y.index); st.append(y)
    bm.free()
    hand = h(f"{side}_Hand")
    fwd = (h(f"{side}_Middle1") - hand).normalized()
    sd = (h(f"{side}_Index1") - h(f"{side}_Pinky1")).normalized()
    fingers = ["Index", "Middle", "Ring", "Pinky"]
    lat = {f: (h(f"{side}_{f}1") - hand).dot(sd) for f in fingers}
    mcp = {f: (h(f"{side}_{f}1") - hand).dot(fwd) for f in fingers}
    order = sorted(fingers, key=lambda f: lat[f])
    VG = mesh.vertex_groups
    sm = lambda x: (lambda c: c * c * (3 - 2 * c))(max(0.0, min(1.0, x)))
    changed = 0
    for i in seen:
        v = mesh.data.vertices[i]; d = v.co - hand
        x, z = d.dot(sd), d.dot(fwd)
        if x <= lat[order[0]]:
            fw = {order[0]: 1.0}
        elif x >= lat[order[-1]]:
            fw = {order[-1]: 1.0}
        else:
            for a_, b_ in zip(order, order[1:]):
                if lat[a_] <= x <= lat[b_]:
                    u = (x - lat[a_]) / (lat[b_] - lat[a_]); fw = {a_: 1 - u, b_: u}; break
        zm = sum(mcp[f] * w for f, w in fw.items())
        t = sm((z - (zm - blend_half_width)) / (2 * blend_half_width))
        if t <= 0:
            continue
        old = {g.group: g.weight for g in v.groups}
        tot = sum(old.values()) or 1.0
        for gi, w in old.items():
            VG[gi].add([i], w / tot * (1 - t), "REPLACE")
        for f, w in fw.items():
            g = VG.get(f"{side}_{f}1") or VG.new(name=f"{side}_{f}1")
            cur = next((gg.weight for gg in v.groups if gg.group == g.index), 0.0)
            g.add([i], cur + w * t, "REPLACE")
        changed += 1
    mesh.data.update()
    return changed


def shrink_knuckle_pad(mesh, seeds, skin_material="hand_skin", keep=0.012, factor=0.25):
    """Pull a glove's knuckle pad in towards the hand.

    Paul's dogi pad stands up to 6.5 cm off the skin in the bind pose; in game the
    runtime rig squashes it, which FightingEngine does not reproduce. Every pad
    vertex further than `keep` metres from the hand skin is moved so the extra
    distance is multiplied by `factor` (6.5 cm -> 2.6 cm). seeds: one vertex per pad
    island (Paul: 31137 right, 30669 left).
    """
    import bmesh
    from mathutils.bvhtree import BVHTree
    me = mesh.data
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    skin = [[v.index for v in f.verts] for f in bm.faces if skin_material in me.materials[f.material_index].name]
    bvh = BVHTree.FromPolygons([v.co.copy() for v in bm.verts], skin)
    moved = 0
    for seed in seeds:
        seen = {seed}; st = [bm.verts[seed]]
        while st:
            x = st.pop()
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen:
                    seen.add(y.index); st.append(y)
        for i in seen:
            v = bm.verts[i]
            loc, _, _, d = bvh.find_nearest(v.co)
            if loc is None or d <= keep:
                continue
            v.co = loc + (v.co - loc).normalized() * (keep + (d - keep) * factor)
            moved += 1
    bm.to_mesh(me); bm.free(); me.update()
    return moved
