"""Put a held thing (a sword, a giant fry, ...) into a finished fighter folder.

The thing is glued to one bone of the fighter, usually a hand, so it goes where
the hand goes. It can only be seen in the frames you name; everywhere else it
is shrunk to a thousandth of its size.

    python held.py <folder> <key> <glb> <bone> <clip>:<first>-<last> [...]
                   [--turn x y z] [--shift x y z]

    folder   the fighter folder (the one with fighter.json)
    key      a short name for the thing, for example fry
    glb      the 3D model of the thing
    bone     the bone that holds it, for example r_hand
    clip     an animation, with the first and last frame (counted from 1)
             in which the thing is visible
    --turn   rotate the thing in the hand, in degrees (x, then y, then z)
    --shift  move the thing in the hand, in metres, along the hand's own axes

Example:
    python held.py fighters/donald fry giant_fry.glb r_hand dn_guard:3-20

The folder is changed in place, so keep a copy. A key can be used only once:
to try another turn or shift, start again from the copy.
"""
import json
import os
import struct
import sys

import numpy as np

SMALL = 0.001
# All matrices here are ordinary 4x4 numpy matrices (translation in the last
# column). The files store them column by column, hence order="F" and the
# transposes when reading and writing.


def matrix(translation=(0, 0, 0), rotation=(0, 0, 0, 1), scale=(1, 1, 1)):
    """Move * rotate (quaternion x, y, z, w) * scale."""
    x, y, z, w = np.array(rotation, float) / np.linalg.norm(rotation)
    m = np.eye(4)
    m[:3, :3] = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ]) * np.array(scale, float)
    m[:3, 3] = translation
    return m


def quaternion(turn):
    """Degrees around x, then y, then z (fixed axes) as x, y, z, w."""
    (sx, sy, sz), (cx, cy, cz) = (f(np.radians(turn) / 2) for f in (np.sin, np.cos))
    return [float(v) for v in (
        sx * cy * cz - cx * sy * sz,
        cx * sy * cz + sx * cy * sz,
        cx * cy * sz - sx * sy * cz,
        cx * cy * cz + sx * sy * sz)]


def read_glb(path):
    """Return positions, normals, uv, triangle indices, color, picture, type."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] != b"glTF":
        raise ValueError(path + " is not a .glb file")
    size = struct.unpack_from("<I", data, 12)[0]
    g = json.loads(data[20:20 + size])
    binary = data[28 + size:]

    def view(number):
        v = g["bufferViews"][number]
        start = v.get("byteOffset", 0)
        return binary[start:start + v["byteLength"]], v.get("byteStride")

    def accessor(number):
        a = g["accessors"][number]
        kind = np.dtype({5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2",
                         5125: "<u4", 5126: "<f4"}[a["componentType"]])
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
        raw, stride = view(a["bufferView"])
        item = kind.itemsize * width
        stride = stride or item
        start = a.get("byteOffset", 0)
        packed = b"".join(raw[start + i * stride:start + i * stride + item]
                          for i in range(a["count"]))
        values = np.frombuffer(packed, kind).reshape(a["count"], width)
        if a.get("normalized"):
            return np.maximum(values / np.iinfo(kind).max, -1.0)
        return values

    meshes = [i for i, n in enumerate(g["nodes"]) if "mesh" in n]
    if len(meshes) != 1 or len(g["meshes"][g["nodes"][meshes[0]]["mesh"]]["primitives"]) != 1:
        raise ValueError("the .glb must hold exactly one mesh in one piece")
    number, world = meshes[0], np.eye(4)
    while number is not None:  # the node's own transform, then its parents'
        node = g["nodes"][number]
        if "matrix" in node:
            local = np.array(node["matrix"], float).reshape(4, 4, order="F")
        else:
            local = matrix(*(node.get(k, d) for k, d in (
                ("translation", (0, 0, 0)), ("rotation", (0, 0, 0, 1)),
                ("scale", (1, 1, 1)))))
        world = local @ world
        number = next((i for i, n in enumerate(g["nodes"])
                       if number in n.get("children", [])), None)

    part = g["meshes"][g["nodes"][meshes[0]]["mesh"]]["primitives"][0]
    if part.get("mode", 4) != 4:
        raise ValueError("the .glb mesh must be made of plain triangles")
    positions, normals, uv = (accessor(part["attributes"][k]).astype(float)
                              for k in ("POSITION", "NORMAL", "TEXCOORD_0"))
    indices = (accessor(part["indices"]).ravel().astype(int)
               if "indices" in part else np.arange(len(positions)))
    pbr = g["materials"][part["material"]]["pbrMetallicRoughness"]
    image = g["images"][g["textures"][pbr["baseColorTexture"]["index"]]["source"]]
    positions = positions @ world[:3, :3].T + world[:3, 3]
    normals = normals @ np.linalg.inv(world[:3, :3])  # inverse transpose
    ending = {"image/png": ".png", "image/jpeg": ".jpg"}[image["mimeType"]]
    return (positions, normals, uv, indices, np.linalg.det(world[:3, :3]) < 0,
            pbr.get("baseColorFactor", [1, 1, 1, 1]),
            view(image["bufferView"])[0], ending)


def read_pose(path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"FEPOSE01":
        raise ValueError(path + " is not a pose file")
    frames, bones, fps = struct.unpack_from("<III", data, 8)
    at, names = 20, []
    for _ in range(bones):
        length = struct.unpack_from("<I", data, at)[0]
        names.append(data[at + 4:at + 4 + length].decode("utf-8"))
        at += 4 + length
    values = np.frombuffer(data, "<f4", offset=at).reshape(frames, bones, 16)
    return fps, names, values


def pose_bytes(fps, names, values):
    out = b"FEPOSE01" + struct.pack("<III", len(values), len(names), fps)
    for name in names:
        raw = name.encode("utf-8")
        out += struct.pack("<I", len(raw)) + raw
    return out + values.astype("<f4").tobytes()


def model(folder, glb, spin=0, frames=60, scale=1):
    """A thrown thing as its own small model: folder/fighter.json, turning
    `spin` degrees a frame around its side axis (0 = it does not turn)."""
    positions, normals, uv, indices, mirrored, color, picture, ending = read_glb(glb)
    if mirrored:
        indices = indices.reshape(-1, 3)[:, [0, 2, 1]].ravel()
    normals = normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    positions = positions * scale
    poses = np.array([[matrix(rotation=quaternion((spin * f, 0, 0))).T.ravel()] for f in range(frames)])
    one = np.eye(4).ravel().tolist()
    texture = "textures/texture-0000" + ending
    d = {"schema": 1, "nodes": [{"name": "Root", "parent": -1, "translation": [0, 0, 0],
                                 "rotation": [0, 0, 0, 1], "scale": [1, 1, 1]}],
         "joints": [0], "inverse_bind": [one],
         "vertices": [{"position": p, "normal": n, "uv": t, "joints": [0], "weights": [1.0]}
                      for p, n, t in zip(positions.tolist(), normals.tolist(), uv.tolist())],
         "indices": indices.tolist(), "parts": [{"start": 0, "count": len(indices), "material": 0}],
         "materials": [{"name": "thing", "texture": texture, "base_color": color, "alpha_mode": "OPAQUE",
                        "alpha_cutoff": 0.5, "double_sided": True}],
         "texture": texture, "clips": [{"name": "fly", "tracks": [], "pose_file": "pose-0000.fepose"}],
         "pose_budget_bytes": 67108864}
    os.makedirs(os.path.join(folder, "textures"), exist_ok=True)
    for name, data in ((texture, picture), ("pose-0000.fepose", pose_bytes(60, ["Root"], poses)),
                       ("fighter.json", json.dumps(d, separators=(",", ":")).encode())):
        with open(os.path.join(folder, name), "wb") as f:
            f.write(data)


def put(folder, key, glb, bone, clips, turn=(0, 0, 0), shift=(0, 0, 0)):
    """Add the thing. Returns the pose files that had to be left alone.

    Everything is read and checked first; files are written at the very end.
    """
    model_path = os.path.join(folder, "fighter.json")
    with open(model_path, encoding="utf-8") as f:
        model = json.load(f)
    nodes, joints = model["nodes"], model["joints"]
    name = "held_" + key
    names = [n["name"] for n in nodes]
    if name in names:
        raise ValueError(f"{name} exists already. Start again from a copy "
                         "of the folder without it, or use another key.")
    if names.count(bone) != 1:
        raise ValueError(f"need exactly one bone called {bone}, "
                         f"found {names.count(bone)}")
    held_bone = names.index(bone)

    def rest(node):
        inverse = model["inverse_bind"][joints.index(node)]
        return np.linalg.inv(np.array(inverse, float).reshape(4, 4, order="F"))

    rotation = quaternion(turn)
    shift = [float(v) for v in shift]
    grip = matrix(shift, rotation)
    held_rest = rest(held_bone) @ grip

    # Which frames of which pose file show the thing
    by_name = {c["name"]: c for c in model["clips"]}
    for clip in clips:
        if clip not in by_name or not by_name[clip].get("pose_file"):
            raise ValueError(f"no clip called {clip} with a pose file")
    wanted = {}
    for c in model["clips"]:
        if c.get("pose_file"):
            span = tuple(clips[c["name"]]) if c["name"] in clips else None
            if wanted.setdefault(c["pose_file"], span) != span:
                raise ValueError(
                    f"{c['pose_file']} is shared by several clips; give all of "
                    "them the same frames (clip " + c["name"] + " differs)")

    output, skipped = {}, []
    for pose_file, span in wanted.items():
        path = os.path.join(folder, pose_file)
        fps, bones, values = read_pose(path)
        if name in bones:
            raise ValueError(f"{pose_file} already contains {name}")
        if span and not 1 <= span[0] <= span[1] <= len(values):
            raise ValueError(f"frames {span[0]}-{span[1]} do not fit "
                             f"{pose_file}, which has {len(values)} frames")
        near = held_bone  # the bone itself, or its nearest parent in the file
        while near >= 0 and nodes[near]["name"] not in bones:
            near = nodes[near]["parent"]
        if near < 0:
            skipped.append(pose_file)
            continue
        column = bones.index(nodes[near]["name"])
        frames = values[:, column].reshape(-1, 4, 4).transpose(0, 2, 1)
        below = np.linalg.inv(rest(near)) @ rest(held_bone)
        sizes = np.full(len(values), SMALL)
        if span:
            sizes[span[0] - 1:span[1]] = 1.0
        new = frames @ below @ grip
        new[:, :, :3] *= sizes[:, None, None]  # scale in the thing's own space
        new = new.transpose(0, 2, 1).reshape(len(values), 1, 16)
        output[path] = pose_bytes(fps, bones + [name],
                                  np.concatenate([values, new], axis=1))

    positions, normals, uv, indices, mirrored, color, picture, ending = read_glb(glb)
    positions = positions @ held_rest[:3, :3].T + held_rest[:3, 3]
    normals = normals @ np.linalg.inv(held_rest[:3, :3])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    if mirrored != (np.linalg.det(held_rest[:3, :3]) < 0):
        indices = indices.reshape(-1, 3)[:, [0, 2, 1]].ravel()

    number = 0
    used = {m.get("texture") for m in model["materials"]}
    while any(t in used or os.path.exists(os.path.join(folder, t))
              for t in (f"textures/texture-{number:04d}{e}"
                        for e in (".png", ".jpg"))):
        number += 1
    texture = f"textures/texture-{number:04d}{ending}"
    output[os.path.join(folder, texture)] = picture

    joint = len(joints)
    joints.append(len(nodes))
    nodes.append({"name": name, "parent": held_bone, "translation": shift,
                  "rotation": rotation, "scale": [SMALL] * 3})
    model["inverse_bind"].append(
        np.linalg.inv(held_rest).ravel(order="F").tolist())
    first_vertex = len(model["vertices"])
    model["parts"].append({"start": len(model["indices"]),
                           "count": len(indices),
                           "material": len(model["materials"])})
    model["materials"].append({
        "name": name, "texture": texture, "base_color": color,
        "alpha_mode": "OPAQUE", "alpha_cutoff": 0.5, "double_sided": True})
    model["vertices"] += [
        {"position": p, "normal": n, "uv": t, "joints": [joint],
         "weights": [1.0]}
        for p, n, t in zip(positions.tolist(), normals.tolist(), uv.tolist())]
    model["indices"] += (indices + first_vertex).tolist()
    output[model_path] = json.dumps(model, separators=(",", ":")).encode()

    # Write beside the originals first, so a full disk damages nothing
    os.makedirs(os.path.join(folder, "textures"), exist_ok=True)
    for path, data in output.items():
        with open(path + ".tmp", "wb") as f:
            f.write(data)
    for path in output:
        os.replace(path + ".tmp", path)
    return skipped


def main(args):
    words, options = [], {"--turn": (0, 0, 0), "--shift": (0, 0, 0)}
    try:
        while args:
            word = args.pop(0)
            if word in options:
                options[word] = [float(args.pop(0)) for _ in range(3)]
            else:
                words.append(word)
        folder, key, glb, bone, *spans = words
        clips = {}
        for span in spans:
            clip, frames = span.rsplit(":", 1)
            first, last = frames.split("-")
            if clip in clips:
                raise ValueError
            clips[clip] = [int(first), int(last)]
        if not clips:
            raise ValueError
    except (ValueError, IndexError):
        sys.exit(__doc__)
    try:
        skipped = put(folder, key, glb, bone, clips,
                      options["--turn"], options["--shift"])
    except (ValueError, KeyError, OSError) as error:
        sys.exit(f"Not done: {error}")
    for pose_file in skipped:
        print(f"Left alone: {pose_file} has neither {bone} nor a parent of it")
    print(f"Added held_{key} to {folder}")


if __name__ == "__main__":
    main(sys.argv[1:])
