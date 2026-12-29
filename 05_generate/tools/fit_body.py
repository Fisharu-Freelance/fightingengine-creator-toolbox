"""Fit FightMan's (and Paul's) body data to a skeleton with other bone names. Called by build_character.py; does nothing
when the model has their names already (Tekken).

1 Every bone named in the rules (hit, hurt and push shapes, trails) becomes the model's bone for the same body part. An offset
  that is not zero is turned with the limb, because bones of another game point another way.
2 Floor points (what may touch the ground: head, hands, shins, feet) are spots on FightMan's skin. They are measured anew on
  the model's own skin: the outermost vertices of each part.
3 The foot that feels the floor at the end of a jump (landing_probe in the states) becomes the model's foot.
"""
import json
import os
import re

import numpy as np

import add_clips as A

NEXT = {"upperarm": "forearm", "forearm": "hand", "thigh": "shin", "shin": "foot", "pelvis": "chest", "spine": "chest", "chest": "neck", "neck": "head"}
BEFORE = {"hand": "forearm", "foot": "shin", "head": "neck"}
FLOOR = ["head", "hand_left", "hand_right", "shin_left", "shin_right", "foot_left", "foot_right"]
POINTS = 60                       # directions tried per part; FightMan has 30-100 points on each


def model(folder, vertices=False):
    text = open(os.path.join(folder, "fighter.json"), encoding="utf-8").read()
    nodes, joints, inv = (A._section(text, k)[0] for k in ("nodes", "joints", "inverse_bind"))
    names = [n["name"] for n in nodes]
    bind = {names[j]: np.linalg.inv(np.array(m, float).reshape(4, 4).T) for j, m in zip(joints, inv)}
    out = {"names": names, "parent": [n["parent"] for n in nodes], "bind": bind, "joints": joints}
    if vertices:
        out["vertices"] = A._section(text, "vertices")[0]
    return out


def limb(m, roles, role):
    """Direction of a body part in the rest pose."""
    part, _, side = role.partition("_")
    at = lambda p: m["bind"][roles.get(p + ("_" + side if side else ""), roles.get(p))][:3, 3]
    if part in NEXT:
        d = at(NEXT[part]) - at(part)
    elif part in BEFORE:
        d = at(part) - at(BEFORE[part])
    else:
        return None
    return d / np.linalg.norm(d)


def between(a, b):
    """The smallest turn that takes direction a to b."""
    v, c = np.cross(a, b), float(a @ b)
    if c < -0.9999:
        return np.diag([-1.0, -1.0, 1.0])
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def floor_points(m, roles):
    """Outermost skin vertices of head, hands, shins and feet, in the space of the bone that moves them."""
    own = {roles[r]: r for r in FLOOR if r in roles}
    group = {}                                             # every bone below the part belongs to it, up to the next part
    for i, n in enumerate(m["names"]):
        p = m["parent"][i]
        group[n] = own.get(n) or (group.get(m["names"][p]) if p >= 0 else None)
    parts = {}
    for v in m["vertices"]:
        w = max(range(len(v["weights"])), key=lambda i: v["weights"][i])
        n = m["names"][m["joints"][v["joints"][w]]]
        if v["weights"][w] >= 0.5 and group.get(n) and n in m["bind"]:
            parts.setdefault(group[n], []).append((n, v["position"]))
    k = np.arange(POINTS) + 0.5                              # evenly spread directions
    z, a = 1 - 2 * k / POINTS, k * np.pi * (1 + 5 ** 0.5)
    dirs = np.stack([np.sqrt(1 - z * z) * np.cos(a), z, np.sqrt(1 - z * z) * np.sin(a)], 1)
    out = []
    for r in FLOOR:
        if r not in parts:
            continue
        pos = np.array([p for _, p in parts[r]], float)
        for i in sorted(set((pos @ dirs.T).argmax(0))):
            n = parts[r][i][0]
            local = np.linalg.inv(m["bind"][n]) @ np.append(pos[i], 1)
            out.append({"bone": n, "offset": [round(float(x), 6) for x in local[:3]]})
    return out


def fit(out, source, root_bone):
    """out = the built project, source = FightMan's folder."""
    rules = os.path.join(out, "internal", "rules")
    load = lambda folder, f: json.load(open(os.path.join(folder, "internal", "rules", f), encoding="utf-8"))
    old, new = (load(f, "15-humanoid.ferules")["data"]["humanoid"] for f in (source, out))
    m = model(out)
    if all(b in m["names"] for b in old.values()):
        return 0
    m, s = model(out, True), model(source)
    role = {b: r for r, b in old.items()}
    name = {b: new[r] for r, b in old.items() if r in new}
    name[s["names"][0]] = root_bone
    for side, r in (("L", "left"), ("R", "right")):         # parts without a body role go to the nearest one
        name[side + "_Toe"] = new["foot_" + r]
        name[side + "_HandVolume"] = new["hand_" + r]
    known, unknown, turned = set(m["names"]), set(), 0

    def turn(bone, target, offset):
        r = role.get(bone)
        a, b = (limb(s, old, r), limb(m, new, r)) if r else (None, None)
        if a is None:
            return offset
        size = np.linalg.norm(np.array(offset, float))
        world = between(a, b) @ A._unit(s["bind"][bone][:3, :3]) @ np.array(offset, float)
        local = A._unit(m["bind"][target][:3, :3]).T @ world
        return [round(float(x), 6) for x in local * (size / max(np.linalg.norm(local), 1e-9))]

    def walk(x):
        nonlocal turned
        if isinstance(x, list):
            for y in x:
                walk(y)
        elif isinstance(x, dict):
            for key, end in (("bone", ("a", "offset")), ("end_bone", ("b",))):
                b = x.get(key)
                if isinstance(b, str) and b in name:           # also with the same name: its axes can still differ
                    for e in end:
                        if x.get("space") != "world_offset" and any(x.get(e) or []):
                            x[e] = turn(b, name[b], x[e])
                            turned += 1
                    x[key] = name[b]
                elif isinstance(b, str) and b not in known:
                    unknown.add(b)
            for y in x.values():
                walk(y)

    for f in sorted(os.listdir(rules)):
        if not f.endswith(".ferules"):
            continue
        d = load(out, f)
        if "floor_support_points" in d["data"]:
            d["data"]["floor_support_points"] = floor_points(m, new)
            points = len(d["data"]["floor_support_points"])
        elif re.search(r'"(end_)?bone"', json.dumps(d)):
            walk(d["data"])
        else:
            continue
        json.dump(d, open(os.path.join(rules, f), "w", encoding="utf-8", newline="\n"), indent=1)
    states = os.path.join(out, "states")
    for f in sorted(os.listdir(states)):                    # the foot that feels the floor at the end of a jump
        if f.endswith(".festate"):
            path = os.path.join(states, f)
            text = open(path, encoding="utf-8").read()
            fixed = re.sub(r"(?m)^(airborne\.landing_probe\.bone = )(\S+)", lambda x: x[1] + name.get(x[2], x[2]), text)
            if fixed != text:
                open(path, "w", encoding="utf-8", newline="\n").write(fixed)
    print("body data fitted to the model's bones | floor points: %d | offsets turned: %d%s"
          % (points, turned, " | no match for: " + ", ".join(sorted(unknown)) if unknown else ""))
    return len(unknown)
