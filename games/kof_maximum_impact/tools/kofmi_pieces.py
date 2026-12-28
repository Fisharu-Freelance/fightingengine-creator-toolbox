"""Loose pieces of the fight models (hair, cap, lower jacket): model with bones for them, and their motion in the clips.

  python kofmi_pieces.py rules GAME.iso te RULES.json      the game's own rule and values for this fighter -> RULES.json
  python kofmi_pieces.py model GAME.iso FOLDER te          costume1_moving.glb, costume2_moving.glb and their skeletons
  python kofmi_pieces.py clips FOLDER RULES.json           FOLDER/clips -> FOLDER/clips_moving, pieces included
                               [--only te_000 te_287]      only these clips

FOLDER is where kofmi_model.py and kofmi_clips.py wrote. The game stores no motion for the pieces: it calculates it 60 times a
second (functions PlayerItemTaskProcBoneFormMemory = "spring", PlayerItemTaskProcBoneGravity = "weight"). This is the same
calculation, written into the clips as normal bone turns. Clips hold the pieces of both costumes; a model uses its own.
Not from the game: where a clip starts (pieces at rest), "max_turn" (takes out sudden snaps; 0 = off) and "loops" in RULES.json (the clips that repeat, and the speed the
game moves the fighter during them). Change any value in RULES.json and run "clips" again.
"""
import argparse
import glob
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kofmi_code import Program
from kofmi_disc import Disc
from kofmi_model import bind, bone_name, conv_q, find, pieces, pipeline_skeleton, rot, world_of, write_glb, write_json
from kofmi_pack import Archive, parts
from kofmi_preview import TO_MODEL, Model
from kofmi_rw import Bad, model, skeleton, textures

# Bones in one strand, by the piece's type number (PlayerItemTaskInitBone). Types that are not listed: all bones are one strand.
STRAND = {4: 3, 5: 4, 6: 5, 7: 3, 8: 5, 9: 6, 10: 3, 11: 4, 12: 3, 13: 3, 14: 4, 16: 4, 17: 5, 18: 4, 19: 5, 20: 6, 21: 4, 22: 3, 23: 4, 24: 5, 25: 4, 26: 5, 27: 3, 28: 4}
LOOPS = {0: [0, 0], 5: [0, 0], 7: [5, 0], 8: [-4, 0], 15: [0, 2.5], 16: [0, -2.5], 18: [10, 0]}     # idle, crouch, walk, sidewalk, run
RENAME = {"Bone01": "hairLf_bone09"}            # the last bone of a strand, unnamed in the game


def item_files(prog, disc, code, costume):
    """The pieces a fighter wears: [(file, type, address of the limits)]"""
    ar = Archive(disc, "ITM.AFS")
    n = int(find(Archive(disc), code, "00c")[:2], 16)
    at, = struct.unpack("<I", prog.data(prog.sym["DefItmAdrTbl"][0] + 4 * (23 * costume + n), 4))
    out = []
    while True:
        kind, _, group, nr, limits = struct.unpack("<iiiiI", prog.data(at, 20))
        if kind < 0:
            return ar, n, out
        out.append(("%02x%s%02di_%02d%02d.pak" % (n, code, costume, group, nr), kind, group, limits))
        at += 20


def rules(disc_path, code):
    disc, prog = Disc(disc_path), Program(disc_path)
    chars = Archive(disc)
    out = dict(about="How the loose pieces move. Numbers from the game's program unless a line says otherwise. Lengths in cm, angles in degrees, per frame at 60 fps.",
               fighter=code, max_turn_about="Ours, not from the game: a joint turns at most this many degrees in one frame, so hair does not snap. 0 = off, exactly the game's rule.",
               max_turn=15, costumes={}, loops_about="Not from the game's tables: clips that repeat, and the fighter's own speed (forward, side) during them.",
               loops={"%s_%03d" % (code, i): v for i, v in LOOPS.items()})
    for c in (0, 1):
        ar, n, items = item_files(prog, disc, code, c)
        ids = {f["id"]: bone_name(f["name"].replace("k'_bip", "Bip01")).replace("ForeArm", "Forearm") for f in model(parts(chars.read(find(chars, code, "0%dc" % c)))[2])["frames"] if f["id"] is not None}
        ps = []
        for name, kind, group, limits in items:
            p = dict(file=name, type=kind, moves="spring" if 3 <= kind <= 14 else "weight" if 15 <= kind <= 28 else "stiff" if kind in (0, 1, 33) else None, on=ids[group])
            if p["moves"] is None:
                raise Bad("%s: pieces of type %d are not supported" % (name, kind))
            if p["moves"] != "stiff":
                p["bones"] = len(skeleton(model(parts(ar.read(name))[0]))) - 1
                v = struct.unpack("<i12f", prog.data(limits, 52))
                p.update(strand=STRAND.get(kind, 0), stiff_bones=v[0], keep_speed=0.5,
                         first_joint=dict(pitch=[v[4] + 0, v[1]], yaw=[v[5], v[2]]), other_joints=dict(pitch=[v[10] + 0, v[7]], yaw=[v[11], v[8]]))
                p.update(dict(spring=8) if p["moves"] == "spring" else dict(fall=1.63333))
            ps.append(p)
        count, at = struct.unpack("<iI", prog.data(prog.sym["PlayerItemColTbl"][0] + 8 * (23 * c + n), 8))
        col = []
        for i in range(count):
            shape, b, x, y, z, r = struct.unpack("<hh4f", prog.data(at + 28 * i, 20))
            if shape not in (0, 1):
                raise Bad("collision shape %d is not supported" % shape)
            col.append(dict(bone=ids[b], to=ids[b + 1] if shape else None, offset=[x, y, z], radius=r))
        out["costumes"][str(c + 1)] = dict(floor=1, pieces=ps, body=col)
    return out


def costume_model(chars, items, outdir, code, c):
    P = parts(chars.read(find(chars, code, "0%dc" % c)))
    m = model(P[1])
    J, B = bind(m)
    body = [p for p in pieces(m, B) if not p["extra"]]
    n0, tris0, worst = len(J), sum(len(p["tris"]) for p in body), 0
    names = {j["name"]: i for i, j in enumerate(J)}
    for name, moves, on in items[1]:
        q = model(parts(items[0].read(name))[0])
        S = skeleton(q)                         # bone 0 is the attachment itself
        home = names[on]
        place = {0: home}
        for i, j in enumerate(S):
            if i and moves != "stiff":
                k = RENAME.get(j["name"], j["name"])
                if k in names or c and k.startswith("suso"):
                    k = "c%d_%s" % (c + 1, k)
                place[i] = names[k] = len(J)
                J.append(dict(name=k, parent=place[j["parent"]], rot=j["rot"], pos=j["pos"]))
        W = world_of(J)
        rel = world_of([dict(j, rot=np.eye(3), pos=np.zeros(3)) if not i else j for i, j in enumerate(S)])
        for g_frame, gi, _ in q["atomics"]:
            g = q["geometry"][gi]
            if g["inv"] is not None:
                up = np.array([W[place[i]] @ g["inv"][i] for i in range(len(S))])
                w = g["weights"] / np.maximum(g["weights"].sum(1, keepdims=True), 1e-9)
                all_ = np.einsum("bij,nj->nbi", up[:, :3, :3], g["pos"]) + up[None, :, :3, 3]
                pos = np.einsum("nk,nki->ni", w, np.take_along_axis(all_, g["joints"][:, :, None].astype(int), 1))
                worst = max(worst, np.abs(all_ - pos[:, None])[np.arange(len(pos)), g["joints"][:, 0]].max())
                R = up[int(g["joints"][0, 0]), :3, :3]
                jo = np.vectorize(place.get)(np.where(w > 0, g["joints"], 0)).astype("<u2")
            else:
                i = next(i for i, j in enumerate(S) if j["frame"] == g_frame)
                M = B[home] @ rel[i]
                pos, R = g["pos"] @ M[:3, :3].T + M[:3, 3], M[:3, :3]
                jo = np.tile([home, 0, 0, 0], (len(pos), 1)).astype("<u2")
                w = np.tile([1., 0, 0, 0], (len(pos), 1))
            nrm = g["nrm"] @ R.T if g["nrm"] is not None else np.tile([0., 1, 0], (len(pos), 1))
            nrm = nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
            for k, t in enumerate(g["textures"]):
                tr = g["tris"][g["mat"] == k]
                if len(tr):
                    used, tr = np.unique(tr, return_inverse=True)
                    body.append(dict(texture=t["texture"], pos=pos[used], nrm=nrm[used], uv=None if g["uv"] is None else g["uv"][used], joints=jo[used], weights=w[used], tris=tr.reshape(-1, 3)))
    images = textures(P[0])
    lost = {p["texture"] for p in body} - set(images)
    if lost:
        raise Bad("textures not found: %s" % lost)
    out = "costume%d_moving" % (c + 1)
    write_glb(os.path.join(outdir, out + ".glb"), out, J, body, images)
    write_json(os.path.join(outdir, out + "_skeleton.json"), pipeline_skeleton(J))
    print("%s: %d bones (%d for pieces), %d triangles (%d for pieces), skin and bones agree to %.3f cm" % (out, len(J), len(J) - n0, sum(len(p["tris"]) for p in body), sum(len(p["tris"]) for p in body) - tris0, worst))


def rx(axis, deg):
    a, i = np.radians(deg), "xyz".index(axis)
    c, s, m = np.cos(a), np.sin(a), np.eye(3)
    j, k = (i + 1) % 3, (i + 2) % 3
    m[j, j] = m[k, k] = c
    m[j, k], m[k, j] = -s, s
    return m


def mat(r, t):
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = r, t
    return m


def unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def push_out(p, shapes):
    """The game tests every shape against the same point; the last one that is hit wins."""
    out = p
    for a, b, r in shapes:
        q = None
        if b is None:
            q = a if np.linalg.norm(p - a) < r else None
        elif np.linalg.norm(p - b) < r:
            q = b
        elif np.linalg.norm(p - a) < r:
            q = a
        else:
            d = unit(b - a)
            t = (p - a) @ d
            if t >= -r and t * t <= (b - a) @ (b - a) and np.linalg.norm(p - a - d * t) < r:
                q = a + d * t
        if q is not None:
            out = q + unit(p - q) * r
    return out


def slow(a, b, most):
    """Turn b, but at most so many degrees away from turn a. 0 = no limit."""
    if a is None or not most:
        return b
    d = a.T @ b
    ang = np.degrees(np.arccos(np.clip((np.trace(d) - 1) / 2, -1, 1)))
    if ang <= most:
        return b
    ax = np.array([d[2, 1] - d[1, 2], d[0, 2] - d[2, 0], d[1, 0] - d[0, 1]])
    if np.linalg.norm(ax) < 1e-6:               # half a turn: no single axis
        return a
    x, y, z = unit(ax)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    t = np.radians(most)
    return a @ (np.eye(3) + np.sin(t) * k + (1 - np.cos(t)) * k @ k)


class Look:
    """One costume: its model and the rule for each piece."""

    def __init__(self, folder, number, rule, max_turn=0):
        self.max_turn = max_turn
        self.m = Model(os.path.join(folder, "costume%s_moving.glb" % number))
        nodes, par, names = self.m.nodes, self.m.parent, self.m.names
        self.rest = [mat(rot(n["rotation"]), np.array(n["translation"]) * 100) for n in nodes[:self.m.nj]]
        self.rule = rule
        first = min(i for i in range(self.m.nj) if "bone" in names[i] and not names[i].startswith("mune"))
        self.body = range(first)
        self.strands, i = [], first
        for p in (p for p in rule["pieces"] if p["moves"] != "stiff"):
            home, own = names.index(p["on"]), range(i, i + p["bones"])
            starts = [k for k in own if par[k] == home]     # a strand starts at the body bone
            for k, e in zip(starts, starts[1:] + [own.stop]):
                if p["strand"] and e - k != p["strand"]:
                    raise Bad("a strand of %d bones at %s, the rule says %d" % (e - k, names[k], p["strand"]))
                self.strands.append((p, list(range(k, e))))
            i = own.stop
        if i != self.m.nj:
            raise Bad("%d bones without a rule" % (self.m.nj - i))

    def pose(self, clip, k):
        W = []
        for i in self.body:
            r = self.rest[i]
            t = clip["tracks"].get(self.m.names[i])
            if t:
                up = TO_MODEL if self.m.parent[i] < 0 else np.eye(3)
                x, y, z, w = t["q"][k]
                r = mat(up @ rot((-x, y, -z, w)), r[:3, 3])
                if "p" in t:
                    x, y, z = t["p"][k]
                    r[:3, 3] = up @ np.array([x, -y, z])
            W.append(r if self.m.parent[i] < 0 else W[self.m.parent[i]] @ r)
        return W

    def shapes(self, W):
        ix = self.m.names.index
        out = []
        for s in self.rule["body"]:
            A = W[ix(s["bone"])]
            a = A[:3, :3] @ s["offset"] + A[:3, 3]
            out.append((a, a - A[:3, 3] + W[ix(s["to"])][:3, 3] if s["to"] else None, s["radius"]))
        return out

    def run(self, poses, loop=False, speed=(0, 0), settle=150):
        """Turn of every piece bone for every frame: {name: [3x3 per frame]}, and the largest seam of a loop in degrees."""
        speed = np.array([speed[0], 0, speed[1]], float)
        order = [0] * settle + list(range(len(poses))) if not loop else list(range(len(poses))) * 13
        cycle = None
        if loop:                                # the way the clip itself travels in one round
            cycle = (poses[-1][0][:3, 3] - poses[0][0][:3, 3]) * [1, 0, 1]
        state, got = {}, []
        for step, k in enumerate(order):
            W = [w.copy() for w in poses[k]]
            drift = speed * step + (cycle * (step // len(poses)) if loop else 0)
            for w in W:
                w[:3, 3] += drift
            shapes, turn = self.shapes(W), {}
            for p, bones in self.strands:
                home = W[self.m.parent[bones[0]]]
                M, base = [], []
                for n, i in enumerate(bones):
                    up = M[-1] if n else home
                    base.append((base[-1] if n else home) @ self.rest[i])
                    turn[i] = np.eye(3)
                    if n >= p["stiff_bones"] and n:
                        if step == 0:
                            at = base[n][:3, 3].copy()
                        else:
                            at = state[i][0] + state[i][1] - [0, p.get("fall", 0), 0]
                        at[1] = max(at[1], self.rule["floor"])
                        at = push_out(at, shapes)
                        x, y, z = unit(up[:3, :3].T @ (at - up[:3, 3]))
                        lim = p["first_joint"] if n == p["stiff_bones"] else p["other_joints"]
                        yaw = np.degrees(np.arctan2(-z, x))
                        pitch, yaw = np.clip(np.degrees(np.arcsin(np.clip(y, -1, 1))), *lim["pitch"]), np.clip(yaw, *lim["yaw"])
                        # the first joint also twists by the yaw angle, as in the game
                        R = rx("y", yaw) @ rx("z", pitch) @ (rx("x", yaw) if n == p["stiff_bones"] else np.eye(3))
                        R = turn[bones[n - 1]] = slow(state.get(("turn", bones[n - 1])), R, self.max_turn)
                        state["turn", bones[n - 1]] = R
                        up = M[-1] = up @ mat(R, np.zeros(3))
                    M.append(up @ self.rest[i])
                    now = M[-1][:3, 3]
                    v = np.zeros(3)
                    if step and n >= p["stiff_bones"] and n:
                        v = now - state[i][0]
                        if "spring" in p:
                            v = v - (now - base[n][:3, 3]) / (n + p["spring"])
                    state[i] = (now, v * p["keep_speed"])
            got.append({i: self.rest[i][:3, :3] @ r for i, r in turn.items()})
        seam = 0
        if loop:
            a, b = got[-len(poses) - 1], got[-1]
            seam = max(np.degrees(np.arccos(np.clip((np.trace(a[i].T @ b[i]) - 1) / 2, -1, 1))) for i in a)
        got = got[-len(poses):]
        return {self.m.names[i]: [g[i] for g in got] for i in got[0]}, seam


def bake(folder, rule, only=None):
    looks = [Look(folder, c, r, rule.get("max_turn", 0)) for c, r in sorted(rule["costumes"].items())]
    out = os.path.join(folder, "clips_moving")
    os.makedirs(out, exist_ok=True)
    files = sorted(glob.glob(os.path.join(folder, "clips", "*.json")))
    if only:
        files = [f for f in files if os.path.splitext(os.path.basename(f))[0] in only]
    worst = 0
    for f in files:
        with open(f, encoding="utf-8") as h:
            c = json.load(h)
        loop = rule["loops"].get(c["name"])
        for look in looks:
            turns, seam = look.run([look.pose(c, k) for k in range(c["frames"])], loop is not None, loop or (0, 0))
            worst = max(worst, seam)
            for n, r in turns.items():
                q = [conv_q(m) for m in r]
                c["tracks"][n] = dict(q=q if any(x != q[0] for x in q) else q[:1])
        write_json(os.path.join(out, os.path.basename(f)), c)
    print("%d clips written to %s; loops repeat to within %.2f degrees" % (len(files), out, worst))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("what", choices=["rules", "model", "clips"])
    a.add_argument("paths", nargs="+")
    a.add_argument("--only", nargs="+")
    a = a.parse_args()
    if len(a.paths) != (2 if a.what == "clips" else 3):
        raise SystemExit(__doc__)
    if a.what == "clips":
        with open(a.paths[1], encoding="utf-8") as f:
            bake(a.paths[0], json.load(f), a.only)
    elif a.what == "rules":
        r = rules(a.paths[0], a.paths[1])
        if os.path.exists(a.paths[2]):          # keep the hand-made list
            with open(a.paths[2], encoding="utf-8") as f:
                r["loops"] = json.load(f).get("loops", r["loops"])
        with open(a.paths[2], "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(r, indent=1) + "\n")
        print("written to " + a.paths[2])
    else:
        disc, prog = Disc(a.paths[0]), Program(a.paths[0])
        r = rules(a.paths[0], a.paths[2])
        for c in (0, 1):
            items = [(p["file"], p["moves"], p["on"]) for p in r["costumes"][str(c + 1)]["pieces"]]
            costume_model(Archive(disc), (Archive(disc, "ITM.AFS"), items), a.paths[1], a.paths[2], c)


if __name__ == "__main__":
    try:
        main()
    except (Bad, OSError) as e:
        sys.exit("ERROR: %s" % e)
