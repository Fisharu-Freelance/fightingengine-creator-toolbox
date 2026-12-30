"""Fighter Maker (PlayStation): convert a fighter's model archive to GLB + pipeline skeleton + PNG textures.

    python fm_model.py <disc folder> <fighter code> <out folder>        e.g. SKULLO

Needs numpy and Pillow. Reads FIGURE0/<code>.AOZ (costume 1) and FIGURE1/<code>2.AOZ (costume 2).
Writes <code>_c1.glb, <code>_c2.glb (body with hand shape 0), <code>_c1_hands.glb (all 5 shapes of both hands),
<code>_skeleton.json (pipeline format: cm, Y mirrored) and textures/.

The model is a set of stiff parts (PlayStation TMD, 23 objects), one part per bone and no weights: every corner is tied 100% to
its own bone, and neighbouring parts overlap at the joints as in the original game.
Game axes: X = the fighter's left, Y = DOWN, toes to -Z. Output: X = left, Y = up, faces +Z (x, -y, -z).
Size: the game states no body height; HEIGHT below is a choice, everything scales with it.
"""
import io
import json
import os
import struct
import sys

import numpy as np
from PIL import Image

import fm_aoz

HEIGHT = 1.80                                    # metres, sole to top of head in the rest pose (our choice, not in the game)
BONES = ["Pelvis", "Chest", "Head", "L_UpperArm", "L_ForeArm", "L_Hand", "R_UpperArm", "R_ForeArm", "R_Hand",
         "L_Thigh", "L_Shin", "L_Foot", "R_Thigh", "R_Shin", "R_Foot"]
PARENT = [-1, 0, 1, 1, 3, 4, 1, 6, 7, 0, 9, 10, 0, 12, 13]
L_HAND, R_HAND = 5, 8
FLIP = np.array([1.0, -1.0, -1.0])


def hand_part(side, shape):
    """logical part number of a hand shape 0-4; side 0 = left, 1 = right"""
    return (R_HAND if side else L_HAND) if shape == 0 else 15 + 2 * (shape - 1) + side


def read_tmd(d):
    """[(vertices, [(corner numbers, uvs, palette number, texture page, normal)])] by object"""
    if struct.unpack_from("<I", d)[0] != 0x41:
        raise SystemExit("not a TMD model")
    out = []
    for i in range(struct.unpack_from("<I", d, 8)[0]):
        vo, nv, no, nn, po, npr, _ = struct.unpack_from("<7I", d, 12 + 28 * i)
        v = np.array([struct.unpack_from("<3h", d, 12 + vo + 8 * k) for k in range(nv)], float).reshape(-1, 3)
        n = np.array([struct.unpack_from("<3h", d, 12 + no + 8 * k) for k in range(nn)], float).reshape(-1, 3) / 4096
        p, faces = 12 + po, []
        for _ in range(npr):
            _, ilen, _, mode = d[p:p + 4]
            c = {0x24: 3, 0x2C: 4}.get(mode & 0xFC)
            if c is None:
                raise SystemExit("face type 0x%02x is not known to this tool" % mode)
            uv = [(d[p + 4 + 4 * k], d[p + 5 + 4 * k]) for k in range(c)]
            clut, page = struct.unpack_from("<H", d, p + 6)[0], struct.unpack_from("<H", d, p + 10)[0]
            q = p + 4 + 4 * c
            ni, *vi = struct.unpack_from("<%dH" % (c + 1), d, q)
            faces.append((vi, uv, clut, page, n[ni]))
            p += 4 + 4 * ilen
        out.append((v, faces))
    return out


def read_tim(d):
    """(pixel numbers 252x256, palettes [n,16,4], palette block x, y, w)"""
    magic, flag = struct.unpack_from("<II", d)
    if magic != 0x10 or flag != 8:
        raise SystemExit("expected a 4-bit TIM picture with palettes")
    n, x, y, w, h = struct.unpack_from("<IHHHH", d, 8)
    c = np.frombuffer(d, "<u2", w * h, 20).reshape(-1, 16).astype(int)
    rgb = np.stack([(c >> s & 31) * 255 // 31 for s in (0, 5, 10)] + [np.where(c == 0, 0, 255)], -1).astype(np.uint8)
    _, _, _, iw, ih = struct.unpack_from("<IHHHH", d, 8 + n)
    b = np.frombuffer(d, np.uint8, iw * 2 * ih, 8 + n + 12).reshape(ih, -1)
    return np.stack([b & 15, b >> 4], -1).reshape(ih, -1), rgb, x, y, w


def atlas(tim):
    """One picture holding the texture page once for every palette (4 x 4 tiles): each face then needs only shifted UVs."""
    px, pal, *_ = tim
    rows = int(np.ceil(len(pal) / 4))
    out = np.zeros((rows * 256, 1024, 4), np.uint8)
    for i, p in enumerate(pal):
        out[i // 4 * 256:i // 4 * 256 + 256, i % 4 * 256:i % 4 * 256 + 256][:len(px)] = p[px]
    return out


class Fighter:
    """Everything of one costume, in game units and game axes."""

    def __init__(self, archive):
        f = {os.path.splitext(k.lower())[1]: v for k, v in fm_aoz.unpack(open(archive, "rb").read()).items()}
        self.objects, self.tim = read_tmd(f[".tmd"]), read_tim(f[".tim"])
        n = len(self.objects)
        lab = np.frombuffer(f[".lab"], "<i2", 4 * n).reshape(n, 4)
        self.kob = np.frombuffer(f[".kob"], "<u2", n).tolist()          # logical part -> object number
        self.offset = np.array([lab[self.kob[i], 1:] for i in range(15)], float)
        self.offset[0] = 0                                               # the pelvis height comes from the animation
        for i in range(1, 15):
            if self.kob.index(int(lab[self.kob[i], 0])) != PARENT[i]:
                raise SystemExit("unexpected skeleton: part %s" % BONES[i])
        self.rest = np.zeros((15, 3))
        for i in range(1, 15):
            self.rest[i] = self.rest[PARENT[i]] + self.offset[i]
        top = min((self.objects[self.kob[i]][0][:, 1] + self.rest[i, 1]).min() for i in range(15))
        self.sole = max((self.objects[self.kob[i]][0][:, 1] + self.rest[i, 1]).max() for i in range(15))
        self.units = self.sole - top                                     # body height in game units
        self.scale = HEIGHT / self.units
        self.atlas = atlas(self.tim)

    def triangles(self, hands=(0, 0), only=None):
        """corner arrays: position in part space, uv (0-1 in the atlas), normal, bone; three rows a triangle"""
        P, U, N, B = [], [], [], []
        parts = [(i, self.kob[i]) for i in range(15) if i not in (L_HAND, R_HAND)]
        parts += [(L_HAND, self.kob[hand_part(0, hands[0])]), (R_HAND, self.kob[hand_part(1, hands[1])])]
        _, _, cx, cy, cw = self.tim
        H, W = self.atlas.shape[:2]
        for bone, o in parts:
            if only is not None and bone not in only:
                continue
            v, faces = self.objects[o]
            for vi, uv, clut, page, n in faces:
                pal = ((clut >> 6) - cy) * (cw // 16) + (clut & 63) - cx // 16
                if not 0 <= pal < len(self.tim[1]):
                    raise SystemExit("face with a palette outside the picture")
                t = [((u + 0.5 + pal % 4 * 256) / W, (w + 0.5 + pal // 4 * 256) / H) for u, w in uv]
                for tri in ((0, 1, 2),) if len(vi) == 3 else ((0, 1, 2), (1, 3, 2)):
                    a, b, c = (v[vi[k]] for k in tri)
                    if np.dot(np.cross(b - a, c - a), n) < 0:             # front side = where the stored normal points
                        tri = tri[0], tri[2], tri[1]
                    P += [v[vi[k]] for k in tri]
                    U += [t[k] for k in tri]
                    N += [n] * 3
                    B += [bone] * 3
        return np.array(P), np.array(U), np.array(N), np.array(B)


class Glb:
    def __init__(self):
        self.bin, self.g = bytearray(), dict(
            asset=dict(version="2.0", generator="fm_model.py"), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], skins=[],
            accessors=[], bufferViews=[], materials=[], textures=[], images=[], samplers=[])

    def view(self, data):
        self.bin += b"\0" * (-len(self.bin) % 4)
        self.g["bufferViews"].append(dict(buffer=0, byteOffset=len(self.bin), byteLength=len(data)))
        self.bin += data
        return len(self.g["bufferViews"]) - 1

    def array(self, a, kind, comp, bounds=False):
        d = dict(bufferView=self.view(a.tobytes()), componentType=comp, count=a.size if kind == "SCALAR" else len(a), type=kind)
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
            f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(bn)))
            f.write(struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(bn), b"BIN\0") + bn)


def bones(f):
    """[(name, parent, offset in metres, Y up)]; Root is a bone we add on the floor to carry the travel"""
    hip = f.sole * f.scale
    out = [("Root", -1, np.zeros(3)), ("Pelvis", 0, np.array([0, hip, 0]))]
    return out + [(BONES[i], PARENT[i] + 1, f.offset[i] * FLIP * f.scale) for i in range(1, 15)]


def write_glb(path, name, f, meshes):
    """meshes: [(name, triangles())]"""
    b, J = Glb(), bones(f)
    g, world = b.g, []
    for i, (n, p, o) in enumerate(J):
        g["nodes"].append(dict(name=n, rotation=[0, 0, 0, 1], translation=(o + 0.0).tolist(), scale=[1, 1, 1]))
        world.append(o + (world[p] if p >= 0 else 0))
        if p >= 0:
            g["nodes"][p].setdefault("children", []).append(i)
    g["scenes"][0]["nodes"].append(0)
    inv = np.zeros((len(J), 16), "<f4")
    inv[:, [0, 5, 10, 15]] = 1
    inv[:, 12:15] = -np.array(world)
    g["skins"].append(dict(joints=list(range(len(J))), skeleton=0, inverseBindMatrices=b.array(inv, "MAT4", 5126)))
    png = io.BytesIO()
    Image.fromarray(f.atlas).save(png, "PNG")
    g["images"].append(dict(name=name, mimeType="image/png", bufferView=b.view(png.getvalue())))
    g["samplers"].append(dict(magFilter=9728, minFilter=9728, wrapS=33071, wrapT=33071))        # sharp pixels, as on the console
    g["textures"].append(dict(source=0, sampler=0))
    g["materials"].append(dict(name="mat_" + name, doubleSided=False, alphaMode="MASK", alphaCutoff=0.5,
                               pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=1, baseColorTexture=dict(index=0))))
    for mn, rows in meshes:
        table = np.concatenate([np.asarray(r, float).reshape(len(rows[0]), -1) for r in rows], 1).round(6)
        table, index = np.unique(table, axis=0, return_inverse=True)     # corners used by several triangles are stored once
        P, U, N, B = table[:, :3], table[:, 3:5], table[:, 5:8], table[:, 8].astype(int)
        pos = (P * FLIP * f.scale + np.array(world)[B + 1]).astype("<f4")
        joints, w = np.zeros((len(P), 4), "<u2"), np.zeros((len(P), 4), "<f4")
        joints[:, 0], w[:, 0] = B + 1, 1
        nrm = N * FLIP
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-6)
        g["meshes"].append(dict(name=mn, primitives=[dict(material=0, indices=b.array(index.reshape(-1).astype("<u4"), "SCALAR", 5125), attributes=dict(
            POSITION=b.array(pos, "VEC3", 5126, True), NORMAL=b.array(nrm.astype("<f4"), "VEC3", 5126),
            TEXCOORD_0=b.array(U.astype("<f4"), "VEC2", 5126), JOINTS_0=b.array(joints, "VEC4", 5123),
            WEIGHTS_0=b.array(w, "VEC4", 5126)))]))
        g["nodes"].append(dict(name=mn, mesh=len(g["meshes"]) - 1, skin=0))
        g["scenes"][0]["nodes"].append(len(g["nodes"]) - 1)
    b.save(path)


def skeleton(f):
    """The pipeline's skeleton list: cm, Y mirrored, the first bone turned from Y up to Z up (as bre_model.py writes it)."""
    out = []
    for n, p, o in bones(f):
        rot = [0.0, 0.0, 0.0, 1.0] if p >= 0 else [-0.707107, 0.0, 0.0, 0.707107]
        out.append(dict(name=n, parent=p, pos=[round(float(x) * 100 * s + 0.0, 4) for x, s in zip(o, (1, -1, 1))], rot=rot))
    return out


def archives(disc, code):
    """code: SKULLO, or STYLE=BODY where the two names differ; the body counts here"""
    code, out = code.split("=")[-1], []
    for i, suffix in ((0, ""), (1, "2")):
        p = os.path.join(disc, "FIGURE%d" % i, code.upper() + suffix + ".AOZ")
        if os.path.exists(p):
            out.append(p)
    if not out:
        raise SystemExit("no model archive for %s in %s" % (code, disc))
    return out


def convert(disc, code, out):
    """Returns summary lines."""
    os.makedirs(os.path.join(out, "textures"), exist_ok=True)
    name, notes = code.split("=")[-1].lower(), []
    for i, a in enumerate(archives(disc, code), 1):
        f = Fighter(a)
        n = "%s_c%d" % (name, i)
        body = f.triangles()
        write_glb(os.path.join(out, n + ".glb"), n, f, [(n, body)])
        Image.fromarray(f.atlas).save(os.path.join(out, "textures", n + "_atlas.png"))
        if i == 1:
            hands = [("%s_Hand_%d" % ("LR"[s], k), f.triangles((k, k), (R_HAND if s else L_HAND,))) for s in (0, 1) for k in range(5)]
            write_glb(os.path.join(out, n + "_hands.glb"), n, f, hands)
            with open(os.path.join(out, name + "_skeleton.json"), "w", encoding="utf-8") as w:
                json.dump(skeleton(f), w, indent=1)
        notes.append("costume %d: %d triangles, %d stiff parts, %d palettes; %d game units = %.2f m (chosen), %.4f mm a unit" % (
            i, len(body[0]) // 3, len(f.objects), len(f.tim[1]), f.units, HEIGHT, f.scale * 1000))
    return notes


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    print("\n".join(convert(*sys.argv[1:4])))
