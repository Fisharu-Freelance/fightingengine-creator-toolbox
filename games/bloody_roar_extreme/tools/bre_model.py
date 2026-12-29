"""Step 2: model with skeleton and weights (.glb), skeleton for the pipeline (.json) and textures (.png).

  python bre_model.py raw/ali/0000.dat OUTPUT_FOLDER            one model; 0000.jcv must lie beside it
  python bre_model.py raw/ali/0000.dat OUTPUT_FOLDER --outline  also write the dark shadow model as its own .glb

A .glb file opens in Blender: File > Import > glTF 2.0. It holds mesh, bones, weights and textures.
"""
import argparse
import io
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
from bre_common import Problem, model_name, run, write_json
from bre_hsd import Dat, jcv, joints, quat

SCALE = 0.1          # metres per game unit. An assumption: it makes Alice 1.68 m tall.


# ---- textures ------------------------------------------------------------------------------------------------
def _unswizzle(w, h):
    """The Xbox stores uncompressed textures in a zigzag order; this gives each pixel's place in it."""
    ys, xs = np.mgrid[0:h, 0:w]
    out = np.zeros((h, w), int)
    s = b = 0
    while (1 << b) < max(w, h):
        if (1 << b) < w:
            out |= ((xs >> b) & 1) << s
            s += 1
        if (1 << b) < h:
            out |= ((ys >> b) & 1) << s
            s += 1
        b += 1
    return out


def _dxt1(d, w, h):
    n = (w // 4) * (h // 4)
    c = np.frombuffer(d, "<u2", n * 4).reshape(n, 4)
    c0, c1 = c[:, 0].astype(int), c[:, 1].astype(int)
    bits = c[:, 2].astype(np.int64) | (c[:, 3].astype(np.int64) << 16)
    a, b = [np.stack([(v >> 11) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v & 31) * 255 // 31], 1) for v in (c0, c1)]
    four = (c0 > c1)[:, None]
    pal = np.stack([a, b, np.where(four, (2 * a + b) // 3, (a + b) // 2), np.where(four, (a + 2 * b) // 3, 0)], 1)
    alpha = np.full((n, 4), 255)
    alpha[:, 3] = np.where(four[:, 0], 255, 0)
    ix = np.stack([(bits >> (2 * i)) & 3 for i in range(16)], 1)
    k = np.arange(n)[:, None]
    px = np.concatenate([pal[k, ix], alpha[k, ix][..., None]], 2)
    return px.reshape(h // 4, w // 4, 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(h, w, 4).astype(np.uint8)


def texture(x, image, palette):
    """RGBA array. Formats: DXT1, 32-bit, 16-bit 4444, 8-bit grey, 8-bit with palette."""
    w, h = struct.unpack_from("<2H", x.d, image + 4)
    fmt = x.u32(image + 8)
    at = x.u32(x.u32(image) + 0x20)
    if fmt == 0xC:
        return _dxt1(x.d[at:], w, h)
    s = _unswizzle(w, h)
    if fmt == 6:
        return np.frombuffer(x.d, np.uint8, w * h * 4, at).reshape(-1, 4)[s][..., [2, 1, 0, 3]]
    if fmt == 4:
        v = np.frombuffer(x.d, "<u2", w * h, at)[s]
        return (np.stack([v >> 8 & 15, v >> 4 & 15, v & 15, v >> 12], -1) * 17).astype(np.uint8)
    if fmt == 0:
        v = np.frombuffer(x.d, np.uint8, w * h, at)[s]
        return np.stack([v, v, v, np.full_like(v, 255)], -1)
    if fmt == 0xB and palette is not None:
        p = np.frombuffer(x.d, np.uint8, 1024, x.u32(x.u32(palette) + 0x20)).reshape(256, 4)[:, [2, 1, 0, 3]]
        return p[np.frombuffer(x.d, np.uint8, w * h, at)[s]]
    raise Problem("texture format 0x%x is not supported" % fmt)


# ---- mesh ----------------------------------------------------------------------------------------------------
def _right(J, i):
    """Mesh hung on joint i: matrix from its own space to model space. None when it is already model space."""
    return None if J[i]["flags"] & 2 else J[i]["bind"]


def pieces(x, J, notes):
    """Mesh pieces in model space with up to 4 weights a vertex."""
    at = {j["o"]: i for i, j in enumerate(J)}
    out, number = [], 0                           # number: counts the mesh objects of the model
    for owner, joint in enumerate(J):
        d = None if joint["flags"] & 0x4020 else joint["mesh"]        # 0x4020: particles and curves, not a mesh
        right = _right(J, owner)
        while d is not None:
            m = x.ptr(d + 8)
            t, mat = x.ptr(m + 8), x.ptr(m + 12)
            look = dict(number=number, color=tuple(x.d[mat + 4:mat + 8]), alpha=x.f(mat + 12, 1)[0], image=None, palette=None, wrap=(1, 1), see_through=False, layers=0)
            if t is not None and x.ptr(t + 0x4C) is not None:
                look.update(image=x.ptr(t + 0x4C), palette=x.ptr(t + 0x50), wrap=struct.unpack_from("<2I", x.d, t + 0x34),
                            # The texture says itself whether its alpha channel is transparency (these 4 bits are not 0).
                            # If not, the channel holds something else (shine), and the piece is solid.
                            see_through=bool(x.u32(t + 0x40) >> 20 & 15))
                while t is not None:
                    look["layers"] += 1
                    t = x.ptr(t + 4)
            p = x.ptr(d + 12)
            while p is not None:
                _piece(x, J, at, p, owner, right, look, out, notes)
                p = x.ptr(p + 4)
            d = x.ptr(d + 4)
            number += 1
    return out


def _piece(x, J, at, p, owner, right, look, out, notes):
    flags, chunks = struct.unpack_from("<HH", x.d, p + 12)
    attr = x.u32(x.ptr(p + 8))                    # which values each vertex has, one bit per value
    if attr & 0x800:
        notes.append("a small mesh piece colored by its corners instead of a texture was left out (%d strips)" % chunks)
        return
    if (flags & 0x3000) != 0x2000 or attr & ~0x200E603 or not attr & 0x200 or not attr & 1:
        notes.append("a mesh piece of an unknown kind was left out (flags 0x%x, attributes 0x%x)" % (flags, attr))
        return
    env, e = [], x.ptr(p + 20)
    while x.ptr(e) is not None:
        q, w = x.ptr(e), []
        while x.ptr(q) is not None:
            w.append((at[x.ptr(q)], x.f(q + 4, 1)[0]))
            q += 8
        env.append(w)
        e += 4
    dl = x.ptr(p + 16)
    base, stride = x.ptr(dl + 40), x.d[dl + 33]
    # order in a vertex: position, matrix number, [second matrix number], then normal, uv sets
    # or, when the vertex has tangents: uv sets, normal, two tangents
    first, uvs = 4 + bool(attr & 2), 2 * sum(bool(attr & k) for k in (0x2000, 0x4000, 0x8000))
    if attr & 0x2000000:
        c_uv, c_nrm, size = first, first + uvs, first + uvs + 9
    else:
        c_nrm, c_uv = first, first + (3 if attr & 0x400 else 0)
        size = c_uv + uvs
    if 4 * size != stride:
        notes.append("a mesh piece with an unexpected vertex size (%d) was left out" % stride)
        return
    tris, o = [], 0
    for k in range(chunks):
        _, _, n, kind, _ = struct.unpack_from("<2B3H", x.d, dl + 44 * k + 32)
        if kind == 5:                             # separate triangles
            tris += [(o + i, o + i + 1, o + i + 2) for i in range(0, n - 2, 3)]
        elif kind == 6:                           # strip
            tris += [(o + i, o + i + 1 + (i & 1), o + i + 2 - (i & 1)) for i in range(n - 2)]
        elif kind == 8:                           # four-sided faces
            tris += [t for i in range(0, n - 3, 4) for t in ((o + i, o + i + 1, o + i + 2), (o + i, o + i + 2, o + i + 3))]
        else:
            notes.append("a chunk of an unknown face kind (%d) was left out" % kind)
        o += n
    v = np.frombuffer(x.d, "<f4", o * stride // 4, base + 32).reshape(o, -1)
    idx = np.rint(v[:, 3] / 3).astype(int)
    pos = v[:, :3].astype(float)
    has_nrm = bool(attr & 0x2000400)
    nrm = v[:, c_nrm:c_nrm + 3].astype(float) if has_nrm else np.zeros((o, 3))
    if has_nrm and np.abs(np.linalg.norm(nrm, axis=1) - 1).mean() > 0.05:
        notes.append("a mesh piece has strange normals; its shading and texture may be wrong (attributes 0x%x)" % attr)
    ji, jw = np.zeros((o, 4), np.uint16), np.zeros((o, 4), np.float32)
    P, N = np.empty_like(pos), np.empty_like(nrm)
    for k in np.unique(idx):
        sel = idx == k
        w = sorted(env[k], key=lambda z: -z[1])[:4]
        m = right if right is not None else J[w[0][0]]["bind"] if len(w) == 1 else np.eye(4)
        P[sel] = pos[sel] @ m[:3, :3].T + m[:3, 3]
        N[sel] = nrm[sel] @ m[:3, :3].T
        total = sum(z[1] for z in w)
        for c, (j, z) in enumerate(w):
            ji[sel, c], jw[sel, c] = j, z / total
    tris = np.array(tris, int).reshape(-1, 3)
    if not has_nrm:                               # none stored: take them from the faces
        face = -np.cross(P[tris[:, 1]] - P[tris[:, 0]], P[tris[:, 2]] - P[tris[:, 0]])
        for c in range(3):
            np.add.at(N, tris[:, c], face)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    N[np.linalg.norm(N, axis=1) < 0.5] = (0, 1, 0)
    a, b, c = P[tris[:, 0]], P[tris[:, 1]], P[tris[:, 2]]
    tris = tris[np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-9]
    if len(tris):
        out.append(dict(look, pos=P, nrm=N, uv=v[:, c_uv:c_uv + 2] if attr & 0x2000 else None, joints=ji, weights=jw,
                        tris=tris, one_sided=bool(flags & 0xC000), owner=owner))


def split_outline(parts):
    """(body, outline). The "outline" is the game's shadow model, always the first mesh object: dark, without texture, about as big as the body.
    Its color is not always pure black, and small black pieces elsewhere (eyes, for example) belong to the body."""
    first = [p for p in parts if p["number"] == 0]
    rest = [p for p in parts if p["number"] != 0]
    if not first or not rest or any(p["image"] is not None or max(p["color"][:3]) > 64 for p in first):
        return parts, []
    a, b = np.vstack([p["pos"] for p in first]), np.vstack([p["pos"] for p in rest])
    share = (a.max(0) - a.min(0)) / np.maximum(b.max(0) - b.min(0), 1e-6)
    return (rest, first) if (share > 0.45).sum() >= 2 else (parts, [])


# ---- glTF ----------------------------------------------------------------------------------------------------
class Glb:
    def __init__(self):
        self.bin = bytearray()
        self.g = dict(asset=dict(version="2.0", generator="bre_model.py"), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[],
                      skins=[], accessors=[], bufferViews=[], materials=[], textures=[], images=[], samplers=[])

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
        g = {k: v for k, v in self.g.items() if v != []}
        js = json.dumps(g, separators=(",", ":")).encode()
        js += b" " * (-len(js) % 4)
        bn = bytes(self.bin) + b"\0" * (-len(self.bin) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(bn)))
            f.write(struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(bn), b"BIN\0") + bn)


def write_glb(path, name, J, parts, images, flip=True):
    b = Glb()
    g = b.g
    for j in J:
        g["nodes"].append(dict(name=j["name"], rotation=quat(j["rot"]).tolist(), translation=(j["pos"] * SCALE).tolist(), scale=j["scale"].tolist()))
    for i, j in enumerate(J):
        if j["parent"] >= 0:
            g["nodes"][j["parent"]].setdefault("children", []).append(i)
        else:
            g["scenes"][0]["nodes"].append(i)
    inv = []
    for j in J:
        m = j["bind"].copy()
        m[:3, 3] *= SCALE
        k = np.linalg.inv(m)
        k[3] = [0, 0, 0, 1]
        inv.append(k.T.reshape(16))
    g["skins"].append(dict(joints=list(range(len(J))), inverseBindMatrices=b.array(np.array(inv, "<f4"), "MAT4", 5126)))
    tex, mats, prims = {}, {}, []
    for p in parts:
        im = images.get(p["image"])
        key = (p["image"] if im else None, p["color"], round(p["alpha"], 3), p["wrap"], p["one_sided"], p["see_through"])
        if key not in mats:
            mats[key] = len(g["materials"])
            pbr = dict(metallicFactor=0, roughnessFactor=1)
            m = dict(name="mat_%02d" % mats[key], pbrMetallicRoughness=pbr, doubleSided=not p["one_sided"])
            if im:
                tk = (im["file"], p["wrap"])
                if tk not in tex:
                    wrap = {1: 10497, 2: 33648}
                    g["samplers"].append(dict(wrapS=wrap.get(p["wrap"][0], 33071), wrapT=wrap.get(p["wrap"][1], 33071)))
                    g["images"].append(dict(name=im["file"][:-4], mimeType="image/png", bufferView=b.view(im["png"])))
                    g["textures"].append(dict(source=len(g["images"]) - 1, sampler=len(g["samplers"]) - 1))
                    tex[tk] = len(g["textures"]) - 1
                pbr["baseColorTexture"] = dict(index=tex[tk])
                m["name"] += "_" + im["file"][:-4]
                if im["soft"] and p["see_through"]:
                    m.update(alphaMode="BLEND")
                elif im["alpha"] and p["see_through"]:
                    m.update(alphaMode="MASK", alphaCutoff=0.5)
            else:
                pbr["baseColorFactor"] = [(c / 255.0) ** 2.2 for c in p["color"][:3]] + [1.0]
            g["materials"].append(m)
        at = dict(POSITION=b.array((p["pos"] * SCALE).astype("<f4"), "VEC3", 5126, True), NORMAL=b.array(p["nrm"].astype("<f4"), "VEC3", 5126),
                  JOINTS_0=b.array(p["joints"], "VEC4", 5123), WEIGHTS_0=b.array(p["weights"].astype("<f4"), "VEC4", 5126))
        if p["uv"] is not None:
            at["TEXCOORD_0"] = b.array(p["uv"].astype("<f4"), "VEC2", 5126)
        t = p["tris"][:, [0, 2, 1]] if flip else p["tris"]         # the game's front faces turn the other way than glTF's
        prims.append(dict(attributes=at, indices=b.array(t.astype("<u4").reshape(-1), "SCALAR", 5125), material=mats[key]))
    g["meshes"].append(dict(name=name, primitives=prims))
    g["nodes"].append(dict(name=name, mesh=0, skin=0))
    g["scenes"][0]["nodes"].append(len(g["nodes"]) - 1)
    b.save(path)


# ---- pipeline skeleton ---------------------------------------------------------------------------------------
Z_UP = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)        # game (Y up) -> pipeline (Z up)


def conv_q(m):
    """The pipeline's files store rotations and positions with Y mirrored."""
    x, y, z, w = quat(m)
    return [round(float(v), 6) for v in (-x, y, -z, w)]


def conv_p(p):
    return [round(float(v) * SCALE * 100, 4) for v in (p[0], -p[1], p[2])]


def pipeline_skeleton(J):
    out = []
    for j in J:
        r, p = (Z_UP @ j["rot"], Z_UP @ j["pos"]) if j["parent"] < 0 else (j["rot"], j["pos"])
        out.append(dict(name=j["name"], parent=j["parent"], pos=conv_p(p), rot=conv_q(r)))
    return out


def convert(dat, outdir, outline=False):
    """Returns a dict with numbers for the summary."""
    code = os.path.splitext(os.path.basename(dat))[0]
    x = Dat(dat)
    J = joints(x, jcv(os.path.splitext(dat)[0] + ".jcv"))
    notes = []
    parts = pieces(x, J, notes)
    if not parts:
        raise Problem("%s holds no mesh" % os.path.basename(dat))
    name = model_name(code)
    tdir = os.path.join(outdir, "textures", name)
    os.makedirs(tdir, exist_ok=True)
    images, by_data = {}, {}
    for p in parts:
        im = p["image"]
        if im is None or im in images:
            continue
        key = (x.u32(im), x.d[im + 4:im + 12], p["palette"])
        if key not in by_data:
            try:
                px = texture(x, im, p["palette"])
            except Problem as e:
                notes.append(str(e))
                by_data[key] = None
            else:
                fn = "tex_%02d.png" % sum(v is not None for v in by_data.values())
                alpha = bool((px[..., 3] < 128).any())
                f = io.BytesIO()
                Image.fromarray(px if (px[..., 3] < 255).any() else px[..., :3]).save(f, "PNG")
                with open(os.path.join(tdir, fn), "wb") as h:
                    h.write(f.getvalue())
                by_data[key] = dict(file=fn, png=f.getvalue(), alpha=alpha, soft=bool(((px[..., 3] > 8) & (px[..., 3] < 247)).mean() > 0.03))
        images[im] = by_data[key]
    body, line = split_outline(parts)
    layers = sum(p["layers"] > 1 for p in body)
    if layers:
        notes.append("%d mesh pieces have extra texture layers (shine, reflections); only the first layer is used" % layers)
    hidden = sum(p["alpha"] < 0.01 for p in body)
    if hidden:
        notes.append("%d mesh pieces that the game stores as invisible are shown solid here" % hidden)
    write_glb(os.path.join(outdir, name + ".glb"), name, J, body, images)
    write_json(os.path.join(outdir, name + "_skeleton.json"), pipeline_skeleton(J))
    if outline and line:
        write_glb(os.path.join(outdir, name + "_outline.glb"), name + "_outline", J, line, images, flip=False)
    v = np.vstack([p["pos"] for p in body])
    off = max(np.abs(j["world"][:3, 3] - j["bind"][:3, 3]).max() for j in J)
    return dict(name=name, joints=len(J), triangles=sum(len(p["tris"]) for p in body), vertices=len(v), height=float(v[:, 1].max() - v[:, 1].min()) * SCALE,
                textures=sum(i is not None for i in by_data.values()), outline=len(line), outline_written=bool(outline and line),
                constrained=sum(j["constrained"] for j in J), bind_offset=float(off) * SCALE * 100, notes=sorted(set(notes)))


def describe(r):
    s = "%s: %d bones, %d triangles, %d textures, %.2f m tall" % (r["name"], r["joints"], r["triangles"], r["textures"], r["height"])
    return "\n    ".join([s] + ["note: " + n for n in r["notes"]])


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("dat", help="model file: 0000.dat human, 0010.dat beast, 0100.dat and 0110.dat second costume")
    a.add_argument("outdir", help="folder to write to")
    a.add_argument("--outline", action="store_true", help="also write the dark shadow model as a separate .glb")
    a = a.parse_args()
    print(describe(convert(a.dat, a.outdir, a.outline)))


if __name__ == "__main__":
    run(main)
