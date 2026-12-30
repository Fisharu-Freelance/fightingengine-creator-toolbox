"""Model with skeleton, weights and textures (.glb), its skeleton for the pipeline (.json) and the textures (.png).

  python kofmi_model.py GAME.iso OUTPUT_FOLDER te                 costume 1 and 2: first colour, and "full"
  python kofmi_model.py GAME.iso OUTPUT_FOLDER te --all-colours   the other two colours as well
  python kofmi_model.py GAME.iso OUTPUT_FOLDER te --low           also the low-detail model

"full" is the game's display model: cap, long hair and whole jacket are part of the mesh. In the other models the game
hangs these on as separate moving pieces, so they are missing there; kofmi_pieces.py makes the model with moving pieces.
te is the fighter's two-letter code (see game.md). A .glb opens in Blender: File > Import > glTF 2.0.
"""
import argparse
import io
import json
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
from kofmi_disc import Disc
from kofmi_pack import Archive, parts
from kofmi_rw import SCALE, Bad, model, skeleton, textures

JAPANESE = {"\u810a\u690e": "Spine", "\u9996": "Neck"}
Z_UP = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)        # game (Y up) -> pipeline (Z up)


def bone_name(n):
    # The root prefix is a two-digit hexadecimal archive id (Leona uses 0e_le,
    # while some fighters use decimal-looking prefixes such as 00_te).
    if re.match(r"[0-9a-fA-F]{2}_", n):
        return "Root"
    n = (n.split("Bip01")[-1].strip() or "Bip01").replace("ForeArm", "Forearm")      # Terry's second costume writes it with a capital A
    for a, b in JAPANESE.items():
        n = n.replace(a, b)
    return n


def quat(m):
    """Column rotation matrix -> x y z w"""
    k = np.array([[m[0, 0] - m[1, 1] - m[2, 2], 0, 0, 0], [m[0, 1] + m[1, 0], m[1, 1] - m[0, 0] - m[2, 2], 0, 0],
                  [m[0, 2] + m[2, 0], m[1, 2] + m[2, 1], m[2, 2] - m[0, 0] - m[1, 1], 0],
                  [m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], m[0, 0] + m[1, 1] + m[2, 2]]])
    v = np.linalg.eigh(k)[1][:, -1]
    return v if v[3] >= 0 else -v


def rot(q):
    x, y, z, w = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def conv_q(m):
    """The pipeline's files store rotations and positions with Y mirrored."""
    x, y, z, w = quat(m)
    return [round(float(v), 6) for v in (-x, y, -z, w)]


def conv_p(p):
    return [round(float(v) * SCALE * 100, 4) for v in (p[0], -p[1], p[2])]


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))


def bind(m, names=None, hip_at=None):
    """Skeleton in the pose the skin was made in, and the world matrix of every bone in that pose."""
    S = skeleton(m)
    world = []
    for j in S:
        t = np.eye(4)
        t[:3, :3], t[:3, 3] = j["rot"], j["pos"]
        world.append(t if j["parent"] < 0 else world[j["parent"]] @ t)
    inv = next(g["inv"] for g in m["geometry"] if g["inv"] is not None)
    if len(inv) != len(S):
        raise Bad("skin and skeleton have different numbers of bones")
    if names is not None and len(names) != len(S):
        raise Bad("unnamed skeleton with %d bones" % len(S))
    hip = next(i for i, j in enumerate(S) if (j["name"] if names is None else names[i]).endswith("Pelvis"))
    up = (world[hip] if hip_at is None else hip_at) @ inv[hip]
    B = [up @ np.linalg.inv(k) for k in inv]
    for i in range(hip):                        # bones above the hip carry no skin: keep the model's own pose
        B[i] = world[i]
    out = []
    for i, j in enumerate(S):
        l = B[i] if j["parent"] < 0 else np.linalg.inv(B[j["parent"]]) @ B[i]
        u, _, v = np.linalg.svd(l[:3, :3])
        out.append(dict(name=bone_name(j["name"]) if names is None else names[i], parent=j["parent"], rot=u @ v, pos=l[:3, 3]))
    return out, B


def world_of(J):
    W = []
    for j in J:
        t = np.eye(4)
        t[:3, :3], t[:3, 3] = j["rot"], j["pos"]
        W.append(t if j["parent"] < 0 else W[j["parent"]] @ t)
    return W


def pieces(m, B):
    """One piece per geometry and texture, in the bind pose, game units."""
    out = []
    for n, (frame, gi, _) in enumerate(m["atomics"]):
        g = m["geometry"][gi]
        if g["joints"] is None:
            continue
        w = g["weights"] / np.maximum(g["weights"].sum(1, keepdims=True), 1e-9)
        k = int(g["joints"].reshape(-1)[np.argmax(w)])
        up = B[k] @ g["inv"][k]                 # every mesh has its own origin (body, hands, face)
        pos = g["pos"] @ up[:3, :3].T + up[:3, 3]
        nrm = g["nrm"] @ up[:3, :3].T if g["nrm"] is not None else np.tile([0, 1, 0], (len(pos), 1))
        nrm = nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
        j = np.where(w > 0, g["joints"], 0).astype("<u2")
        for k, t in enumerate(g["textures"]):
            tris = g["tris"][g["mat"] == k]
            if len(tris):
                used, tr = np.unique(tris, return_inverse=True)
                out.append(dict(part=n, extra=bool(t["texture"] and t["texture"].endswith("_itm")), texture=t["texture"], pos=pos[used], nrm=nrm[used], uv=None if g["uv"] is None else g["uv"][used],
                                joints=j[used], weights=w[used], tris=tr.reshape(-1, 3)))
    return out


class Glb:
    def __init__(self):
        self.bin = bytearray()
        self.g = dict(asset=dict(version="2.0", generator="kofmi_model.py"), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[],
                      skins=[], accessors=[], bufferViews=[], materials=[], textures=[], images=[], samplers=[dict(wrapS=10497, wrapT=10497)])

    def view(self, data):
        self.bin += b"\0" * (-len(self.bin) % 4)
        self.g["bufferViews"].append(dict(buffer=0, byteOffset=len(self.bin), byteLength=len(data)))
        self.bin += data
        return len(self.g["bufferViews"]) - 1

    def array(self, a, kind, comp, bounds=False):
        d = dict(bufferView=self.view(a.tobytes()), componentType=comp, count=len(a) if kind != "SCALAR" else a.size, type=kind)
        if bounds:
            d.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        self.g["accessors"].append(d)
        return len(self.g["accessors"]) - 1

    def save(self, path):
        self.g["buffers"] = [dict(byteLength=len(self.bin))]
        js = json.dumps({k: v for k, v in self.g.items() if v != []}, separators=(",", ":")).encode()
        js += b" " * (-len(js) % 4)
        bn = bytes(self.bin) + b"\0" * (-len(self.bin) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(bn)) + struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(bn), b"BIN\0") + bn)


def write_glb(path, name, J, body, images):
    b = Glb()
    g = b.g
    for i, j in enumerate(J):
        g["nodes"].append(dict(name=j["name"], rotation=quat(j["rot"]).tolist(), translation=(j["pos"] * SCALE).tolist(), scale=[1, 1, 1]))
        if j["parent"] < 0:
            g["scenes"][0]["nodes"].append(i)
        else:
            g["nodes"][j["parent"]].setdefault("children", []).append(i)
    inv = []
    for w in world_of(J):
        w = w.copy()
        w[:3, 3] *= SCALE
        k = np.linalg.inv(w)
        k[3] = [0, 0, 0, 1]
        inv.append(k.T.reshape(16))
    g["skins"].append(dict(joints=list(range(len(J))), inverseBindMatrices=b.array(np.array(inv, "<f4"), "MAT4", 5126)))
    mats, prims = {}, []
    for p in body:
        t = p["texture"]
        if t not in mats:
            mats[t] = len(g["materials"])
            m = dict(name=t or "plain", pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=1), doubleSided=True)
            if t in images:
                f = io.BytesIO()
                im = images[t]
                Image.fromarray(im).save(f, "PNG")
                g["images"].append(dict(name=t, mimeType="image/png", bufferView=b.view(f.getvalue())))
                g["textures"].append(dict(source=len(g["images"]) - 1, sampler=0))
                m["pbrMetallicRoughness"]["baseColorTexture"] = dict(index=len(g["textures"]) - 1)
                if (im[..., 3] < 128).any():
                    m.update(alphaMode="MASK", alphaCutoff=0.5)
            g["materials"].append(m)
        at = dict(POSITION=b.array((p["pos"] * SCALE).astype("<f4"), "VEC3", 5126, True), NORMAL=b.array(p["nrm"].astype("<f4"), "VEC3", 5126),
                  JOINTS_0=b.array(p["joints"], "VEC4", 5123), WEIGHTS_0=b.array(p["weights"].astype("<f4"), "VEC4", 5126))
        if p["uv"] is not None:
            at["TEXCOORD_0"] = b.array(p["uv"].astype("<f4"), "VEC2", 5126)
        prims.append(dict(attributes=at, indices=b.array(p["tris"].astype("<u4").reshape(-1), "SCALAR", 5125), material=mats[t]))
    g["meshes"].append(dict(name=name, primitives=prims))
    g["nodes"].append(dict(name=name, mesh=0, skin=0))
    g["scenes"][0]["nodes"].append(len(g["nodes"]) - 1)
    b.save(path)


def pipeline_skeleton(J):
    out = []
    for j in J:
        r, p = (Z_UP @ j["rot"], Z_UP @ j["pos"]) if j["parent"] < 0 else (j["rot"], j["pos"])
        out.append(dict(name=j["name"], parent=j["parent"], pos=conv_p(p), rot=conv_q(r)))
    return out


def find(archive, code, tail):
    """Name of the fighter's file, for example 03te00c.pak."""
    r = re.compile(r"[0-9a-f]{2}%s%s\.pak$" % (re.escape(code), tail), re.I)
    hit = [n for n in archive.order if r.match(n)]
    if not hit:
        raise Bad("no file *%s%s.pak in ALL.AFS" % (code, tail))
    return hit[0]


def convert(archive, outdir, code, costume, colour, low=False):
    name = "costume%d_%s" % (costume + 1, "full" if colour == 3 else "colour%d" % (colour + 1))
    P = parts(archive.read(find(archive, code, "0%dc%s" % (costume, ["", "b", "c", "d"][colour]))))
    images = textures(P[0])
    d = os.path.join(outdir, "textures", name)
    os.makedirs(d, exist_ok=True)
    for t, im in images.items():
        Image.fromarray(im).save(os.path.join(d, t + ".png"))
    lines = []
    names = hip_at = None
    if colour == 3:                             # variant d has a smaller skeleton without names: same order, no chest bones
        first = skeleton(model(parts(archive.read(find(archive, code, "0%dc" % costume)))[1]))
        hip_at = bind(model(parts(archive.read(find(archive, code, "0%dc" % costume)))[1]))[1][2]
        names = [n for n in (bone_name(j["name"]) for j in first) if not n.startswith("mune")]
    for part, tail in [(1, "")] + ([(4, "_low")] if low and colour < 3 else []):
        m = model(P[part])
        J, B = bind(m, names, hip_at)
        body = pieces(m, B)
        extra = [p for p in body if p["extra"]]         # the unlockable accessory
        body = [p for p in body if not p["extra"]]
        write_glb(os.path.join(outdir, name + tail + ".glb"), name + tail, J, body, images)
        if extra and colour == 0:
            write_glb(os.path.join(outdir, name + "_accessory.glb"), name + "_accessory", J, extra, images)
        if colour in (0, 3):
            write_json(os.path.join(outdir, name + tail + "_skeleton.json"), pipeline_skeleton(J))
        v = np.vstack([p["pos"] for p in body])
        lines.append("%s%s: %d bones, %d triangles, %d textures, %.2f m tall" % (name, tail, len(J), sum(len(p["tris"]) for p in body), len(images), np.ptp(v[:, 1]) * SCALE))
    return lines


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("iso")
    a.add_argument("outdir")
    a.add_argument("code", help="fighter's two-letter code, for example te")
    a.add_argument("--all-colours", action="store_true")
    a.add_argument("--low", action="store_true")
    a = a.parse_args()
    ar = Archive(Disc(a.iso))
    for c in (0, 1):
        for k in (0, 1, 2, 3) if a.all_colours else (0, 3):
            print("\n".join(convert(ar, a.outdir, a.code, c, k, a.low)))


if __name__ == "__main__":
    try:
        main()
    except (Bad, OSError) as e:
        sys.exit("ERROR: %s" % e)
