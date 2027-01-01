"""Add Tekken clips to an assembled project without Blender or a new editor import.

    python add_clips.py <project folder> <skeleton.json> <clip.json> [<clip.json> ...]

clip.json  = output of 02_normalize/tools (export_throws.py / export_moves.py)
skeleton   = 02_normalize/anim_test/skeleton_grf_red_dogi.json (Paul's own bind pose)
A .fepose file is: "FEPOSE01", u32 frames, u32 bones, u32 fps, the bone names (u32 length + text), then one
4x4 world matrix (float32, translation in the last row) per bone per frame. Each bone's game-to-model rotation
offset comes from the two bind poses, exactly as games/tekken8/adapter/tk8_anim_import.py does it in Blender.
"""
import json
import os
import re
import struct
import sys

import numpy as np

ROOT_SCALE = 1.04 * 0.01          # Top / Trans: the build's root scale, cm -> m


def _rot(q):
    """(x, y, z, w) as exported -> rotation matrix with the importer's mirror applied."""
    q = np.asarray(q, float)
    x, y, z, w = -q[..., 0], q[..., 1], -q[..., 2], q[..., 3]
    n = np.sqrt(x * x + y * y + z * z + w * w)
    x, y, z, w = x / n, y / n, z / n, w / n
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w),
                     2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w),
                     2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(q.shape[:-1] + (3, 3))


def _unit(m):
    u, _, v = np.linalg.svd(m)
    return u @ v


def _section(text, key):
    at = re.search(r'"%s"\s*:\s*(?=[\[{])' % key, text).end()
    val, end = json.JSONDecoder().raw_decode(text, at)
    return val, at, end


class Rig:
    def __init__(self, text, skeleton):
        nodes = _section(text, "nodes")[0]
        joints = _section(text, "joints")[0]
        inv = _section(text, "inverse_bind")[0]
        self.names = [n["name"] for n in nodes]
        self.parent = [n["parent"] for n in nodes]
        nb = len(nodes)
        self.rest = np.zeros((nb, 4, 4))
        for i, n in enumerate(nodes):
            m = np.eye(4)
            x, y, z, w = n["rotation"]
            m[:3, :3] = _rot([-x, y, -z, w]) * np.array(n["scale"])
            m[:3, 3] = n["translation"]
            self.rest[i] = m
        bind = {}
        for j, m in zip(joints, inv):
            bind[self.names[j]] = np.linalg.inv(np.array(m, float).reshape(4, 4).T)
        world = {}
        for b in skeleton:
            r = _rot(b["rot"])
            world[b["name"]] = r if b["parent"] < 0 else world[skeleton[b["parent"]]["name"]] @ r
        # model = C . game . offset ; the common C cancels between a bone and its parent
        up = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)       # Blender Z up -> model Y up
        self.up = up
        self.offset = {n: world[n].T @ up.T @ _unit(bind[n][:3, :3]) for n in bind if n in world}

    def bake(self, clip):
        fr, nb = clip["frames"], len(self.names)
        local = np.repeat(self.rest[None], fr, 0)
        for i, n in enumerate(self.names):
            t = clip["tracks"].get(n)
            if t is None or n not in self.offset:
                continue
            q = np.array(t["q"], float)
            q = q[np.minimum(np.arange(fr), len(q) - 1)]
            p = self.parent[i]
            a = self.offset[self.names[p]].T if p >= 0 else self.up                 # a bone without a parent: nothing cancels C
            scale = np.linalg.norm(self.rest[i][:3, :3], axis=0)
            local[:, i, :3, :3] = (a @ _rot(q) @ self.offset[n]) * scale
            if "p" in t:
                v = np.array(t["p"], float)[np.minimum(np.arange(fr), len(t["p"]) - 1)] * [1, -1, 1] * ROOT_SCALE
                local[:, i, :3, 3] = v @ a.T
        out = np.zeros_like(local)
        for i, p in enumerate(self.parent):
            out[:, i] = local[:, i] if p < 0 else out[:, p] @ local[:, i]
        return out

    def write(self, path, world, fps=60):
        fr, nb = world.shape[:2]
        head = b"FEPOSE01" + struct.pack("<3I", fr, nb, fps)
        for n in self.names:
            b = n.encode()
            head += struct.pack("<I", len(b)) + b
        with open(path, "wb") as f:
            f.write(head + world.transpose(0, 1, 3, 2).astype("<f4").tobytes())


def add(project, skeleton, clips):
    fj = os.path.join(project, "fighter.json")
    text = open(fj, encoding="utf-8").read()
    rig = Rig(text, json.load(open(skeleton)))
    have, at, end = _section(text, "clips")
    size = 0
    for path in clips:
        c = path if isinstance(path, dict) else json.load(open(path))          # a file, or a clip made in memory
        if any(h["name"] == c["name"] for h in have):
            continue
        fn = "pose-%04d.fepose" % len(have)
        while os.path.exists(os.path.join(project, fn)):
            fn = "pose-%04d.fepose" % (int(fn[5:9]) + 1)
        rig.write(os.path.join(project, fn), rig.bake(c), c.get("fps", 60))
        size += os.path.getsize(os.path.join(project, fn))
        have.append({"name": c["name"], "tracks": [], "pose_file": fn})
        print("added clip %s (%d frames)" % (c["name"], c["frames"]))
    text = text[:at] + json.dumps(have, separators=(",", ":")) + text[end:]
    text = re.sub(r'("pose_budget_bytes"\s*:\s*)(\d+)', lambda m: m.group(1) + str(int(m.group(2)) + size), text)
    with open(fj, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


if __name__ == "__main__":
    add(sys.argv[1], sys.argv[2], sys.argv[3:])
