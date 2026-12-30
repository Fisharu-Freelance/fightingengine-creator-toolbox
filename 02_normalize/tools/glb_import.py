"""Import glTF 2 binary animations for add_clips.py.

GLB local coordinates are Y-up metres. As in pj_extract, rotate the root
+90 degrees about X into Z-up, then mirror Y (xyzw becomes -x,y,-z,w).
Skeleton offsets are centimetres. Track positions divide by an additional
1.04 to cancel Rig.bake's ROOT_SCALE and preserve actual GLB distances.
Height is the vertical span of rest joints, excluding mesh geometry.
"""
import argparse
import bisect
import json
import math
from pathlib import Path
import struct
import sys

UP = (math.sqrt(.5), 0, 0, math.sqrt(.5))


def read_glb(path):
    if path.suffix.lower() != ".glb":
        raise ValueError("Unsupported file type. Please export as GLB from Blender")
    data = path.read_bytes()
    if struct.unpack_from("<4sII", data) != (b"glTF", 2, len(data)):
        raise ValueError("Expected a complete GLB version 2 file")
    chunks = {}
    offset = 12
    while offset < len(data):
        size, kind = struct.unpack_from("<I4s", data, offset)
        offset += 8
        if offset + size > len(data) or size % 4:
            raise ValueError("Invalid GLB chunk length")
        chunks[kind] = data[offset:offset + size]
        offset += size
    return json.loads(chunks[b"JSON"]), chunks.get(b"BIN\0", b"")


def accessor(doc, data, index):
    a = doc["accessors"][index]
    view = doc["bufferViews"][a["bufferView"]]
    if view["buffer"] != 0 or a["componentType"] != 5126 or "sparse" in a:
        raise ValueError("Animation keys need dense, embedded float data")
    row = struct.Struct("<" + "f" * {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]])
    base = view.get("byteOffset", 0)
    start = base + a.get("byteOffset", 0)
    stride = view.get("byteStride", row.size)
    count = a["count"]
    end = start + stride * (count - 1) + row.size
    if not (0 <= base <= start and count > 0 and stride >= row.size
            and end <= min(len(data), base + view["byteLength"])):
        raise ValueError("Animation keys extend outside their buffer")
    return list(row.iter_unpack(data[start:end])) if stride == row.size else [
        row.unpack_from(data, start + i * stride) for i in range(count)]


def unit(q):
    length = math.hypot(*q)
    if not length:
        raise ValueError("Zero rotation quaternion")
    return [x / length for x in q]


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def multiply(a, b):
    x, y, z, w = a
    i, j, k, r = b
    return [w*i+x*r+y*k-z*j, w*j+y*r+z*i, w*k+z*r+x*j, w*r-x*i-y*j-z*k]


def convert(p, q, root):
    x, y, z = p
    if root:
        y, z = -z, y
        q = multiply(UP, q)
    i, j, k, w = unit(q)
    return [100*x, -100*y, 100*z], [-i, j, -k, w]


def skeleton(doc):
    nodes = doc["nodes"]
    parents = {child: i for i, n in enumerate(nodes) for child in n.get("children", [])}
    bones, indices, world = [], {}, []

    def visit(i, ancestors):
        if i in indices:
            return indices[i]
        if i in ancestors:
            raise ValueError("Cycle in the bone hierarchy")
        parent = visit(parents[i], ancestors | {i}) if i in parents else -1
        node = nodes[i]
        if "matrix" in node:
            raise ValueError("Export bone transforms as translation, rotation and scale")
        name = node.get("name") or f"bone_{i}"
        p = node.get("translation", [0, 0, 0])
        q = unit(node.get("rotation", [0, 0, 0, 1]))
        pos, rot = convert(p, q, parent < 0)
        bones.append(dict(name=name, parent=parent, pos=pos, rot=rot))
        scale = node.get("scale", [1, 1, 1])
        if parent >= 0:
            origin, (x, y, z, w), s = world[parent]
            v = [a*b for a, b in zip(p, s)] + [0]
            delta = multiply(multiply([x, y, z, w], v), [-x, -y, -z, w])
            p = [a+b for a, b in zip(origin, delta)]
            q = multiply([x, y, z, w], q)
            scale = [a*b for a, b in zip(scale, s)]
        world.append((p, q, scale))
        indices[i] = len(bones) - 1
        return indices[i]

    for skin in doc.get("skins", []):
        for joint in skin["joints"]:
            visit(joint, set())
    if not bones or len({b["name"] for b in bones}) != len(bones):
        raise ValueError("Expected a skin with uniquely named bones")
    heights = [p[1] for p, _, _ in world]
    return bones, max(heights) - min(heights)


def sample(times, values, mode, rotation, t):
    i = bisect.bisect_right(times, t + 1e-8) - 1
    cubic = mode == "CUBICSPLINE"
    if i < 0 or i == len(times)-1 or mode == "STEP":
        i = max(i, 0)
        return values[3*i+1 if cubic else i]
    dt = times[i+1] - times[i]
    u = max(0, (t-times[i])/dt)
    if cubic:
        # Tangents are derivatives per second. Keep authored quaternion signs.
        a, outgoing, incoming, b = values[3*i+1:3*i+5]
        weights = (1-3*u*u+2*u**3, dt*u*(1-u)**2, dt*u*u*(u-1), 3*u*u-2*u**3)
        return [dot(weights, v) for v in zip(a, outgoing, incoming, b)]
    a, b = values[i:i+2]
    left, right = 1-u, u
    if rotation:
        a, b = unit(a), unit(b)
        cosine = dot(a, b)
        if cosine < 0:
            b = [-x for x in b]
        if abs(cosine) < .9995:
            angle = math.acos(abs(cosine))
            left, right = [math.sin(v*angle)/math.sin(angle) for v in (left, right)]
    return [left*x + right*y for x, y in zip(a, b)]


def bake(doc, data, animation, bones, name, index):
    channels = {}
    names = {b["name"] for b in bones}
    duration = 0
    for channel in animation["channels"]:
        target = channel["target"]
        i, path = target["node"], target["path"]
        bone = doc["nodes"][i].get("name") or f"bone_{i}"
        if bone not in names or path == "weights":
            continue
        sampler = animation["samplers"][channel["sampler"]]
        mode = sampler.get("interpolation", "LINEAR")
        times = [t for t, in accessor(doc, data, sampler["input"])]
        values = accessor(doc, data, sampler["output"])
        if path == "scale" and all(v == (1, 1, 1) for v in values):
            continue
        if path not in ("translation", "rotation") or mode not in ("STEP", "LINEAR", "CUBICSPLINE"):
            raise ValueError(f"Unsupported {path} or interpolation on {bone}")
        if (len(values) != len(times)*(3 if mode == "CUBICSPLINE" else 1)
                or any(a >= b for a, b in zip(times, times[1:]))):
            raise ValueError(f"Invalid key count or time order on {bone}")
        channels[bone, path] = times, values, mode, path == "rotation"
        duration = max(duration, times[-1])
    if not channels:
        raise ValueError(f"No matching bone channels in {name}")
    frames = round(duration*60) + 1
    tracks = {}
    for bone in bones:
        key = bone["name"]
        track = tracks[key] = dict(q=[], p=[])
        for frame in range(frames):
            t = duration if frame == frames-1 else frame/60
            p, q = bone["pos"], bone["rot"]
            if (key, "translation") in channels:
                v = sample(*channels[key, "translation"], t)
                p, _ = convert(v, [0, 0, 0, 1], bone["parent"] < 0)
            if (key, "rotation") in channels:
                v = sample(*channels[key, "rotation"], t)
                _, q = convert([0, 0, 0], v, bone["parent"] < 0)
            if frame and dot(track["q"][-1], q) < 0:
                q = [-x for x in q]
            track["q"].append(q)
            track["p"].append([x/1.04 for x in p])
    return dict(index=index, move=name, name=name, frames=frames, fps=60,
                blend=3, hand_events=[], tracks=tracks)


def import_folder(body, clips, out):
    problems, lengths = [], {}
    report = dict(problems=problems, clips=lengths)
    source = body
    errors = (OSError, ValueError, TypeError, KeyError, IndexError, struct.error, OverflowError)

    def problem(error):
        problems.append(dict(id="GLB_IMPORT", level="error", where=str(source),
                             what=str(error), why="The rig or animation could not be imported.",
                             fix="Check the paths and bone names, then export as GLB from Blender."))

    try:
        doc, data = read_glb(body)
        bones, height = skeleton(doc)
        roots = [b["name"] for b in bones if b["parent"] < 0]
        report.update(bones=[b["name"] for b in bones], root=roots[0],
                      roots=roots, height_m=height)
        source = clips
        paths = sorted(clips.iterdir())
        source = out
        dest = out / "clips"
        dest.mkdir(parents=True, exist_ok=True)
        (out / "skeleton.json").write_text(json.dumps(bones, indent=2, allow_nan=False))
    except errors as error:
        problem(error)
        return report

    for source in [body] + paths:
        if source.suffix.lower() not in (".glb", ".fbx", ".vrm", ".bvh"):
            continue
        try:
            if source != body:
                doc, data = read_glb(source)
        except errors as error:
            problem(error)
            continue
        for i, animation in enumerate(doc.get("animations", [])):
            try:
                name = animation.get("name") or f"{source.stem}_{i+1}"
                if name in lengths:
                    raise ValueError(f"Duplicate animation name {name}")
                clip = bake(doc, data, animation, bones, name, len(lengths))
                # Animation names may contain path separators.
                path = dest / f"clip_{len(lengths):04d}.json"
                path.write_text(json.dumps(clip, allow_nan=False))
                lengths[name] = dict(frames=clip["frames"], seconds=(clip["frames"]-1)/60)
            except errors as error:
                problem(error)
    if not lengths and not problems:
        source = clips
        problem("No animations found")
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("body", "clips", "out"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--json", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit as exit_status:
        return exit_status.code
    report = import_folder(args.body, args.clips, args.out)
    print(json.dumps(report, indent=None if args.json else 2))
    return int(bool(report["problems"]))


if __name__ == "__main__":
    sys.exit(main())
