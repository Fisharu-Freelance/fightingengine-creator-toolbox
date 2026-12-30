"""Step 6: pictures for checking by eye, without Blender. Reads only the files the other steps wrote.

  python bre_preview.py CHARACTER_FOLDER                        all standard pictures
  python bre_preview.py CHARACTER_FOLDER --clip ali_0144        one clip as a row of six moments
  python bre_preview.py CHARACTER_FOLDER --clip ali_0200 --model beast_costume1
"""
import argparse
import csv
import glob
import io
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
from bre_common import Problem, need_file, run


def rot(q):
    x, y, z, w = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


TO_MODEL = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)      # pipeline Z up -> model Y up


class Model:
    """A .glb written by bre_model.py."""

    def __init__(self, path):
        with open(need_file(path, "model"), "rb") as f:
            b = f.read()
        n = struct.unpack_from("<I", b, 12)[0]
        g = self.g = json.loads(b[20:20 + n])
        self.bin = b[28 + n:]
        self.nodes = g["nodes"]
        skin = g["skins"][0]
        self.nj = len(skin["joints"])
        self.parent = [-1] * self.nj
        for i, k in enumerate(self.nodes[:self.nj]):
            for c in k.get("children", []):
                self.parent[c] = i
        self.inv = self.array(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
        self.names = [k["name"] for k in self.nodes[:self.nj]]
        self.prims, tex = [], {}
        for p in g["meshes"][0]["primitives"]:
            a = p["attributes"]
            m = g["materials"][p["material"]]
            t = m["pbrMetallicRoughness"].get("baseColorTexture")
            if t and t["index"] not in tex:
                v = g["bufferViews"][g["images"][g["textures"][t["index"]]["source"]]["bufferView"]]
                tex[t["index"]] = np.array(Image.open(io.BytesIO(self.bin[v["byteOffset"]:v["byteOffset"] + v["byteLength"]])).convert("RGBA"))
            color = [int(255 * c ** (1 / 2.2)) for c in m["pbrMetallicRoughness"].get("baseColorFactor", [1, 1, 1])[:3]]
            self.prims.append(dict(pos=self.array(a["POSITION"]), uv=self.array(a["TEXCOORD_0"]) if "TEXCOORD_0" in a else None, j=self.array(a["JOINTS_0"]).astype(int),
                                   w=self.array(a["WEIGHTS_0"]), tris=self.array(p["indices"]).reshape(-1, 3), two=m["doubleSided"], tex=tex[t["index"]] if t else None, color=color,
                                   cut={"MASK": 127, "BLEND": 50}.get(m.get("alphaMode"), -1)))

    def array(self, i):
        a = self.g["accessors"][i]
        kind = {5126: "<f4", 5123: "<u2", 5125: "<u4"}[a["componentType"]]
        n = a["count"] * {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        v = np.frombuffer(self.bin, kind, n, self.g["bufferViews"][a["bufferView"]]["byteOffset"])
        return v if a["type"] == "SCALAR" else v.reshape(a["count"], -1)

    def pose(self, clip=None, k=0):
        """Vertices per piece and the pelvis position. clip = parsed clip JSON, k = sample number."""
        W = []
        for i, nd in enumerate(self.nodes[:self.nj]):
            m = np.eye(4)
            r, t = rot(nd["rotation"]), np.array(nd["translation"], float)
            c = clip["tracks"].get(nd["name"]) if clip else None
            if c:
                up = TO_MODEL if self.parent[i] < 0 else np.eye(3)
                x, y, z, w = c["q"][min(k, len(c["q"]) - 1)]
                r = up @ rot((-x, y, -z, w))
                if "p" in c:
                    x, y, z = c["p"][min(k, len(c["p"]) - 1)]
                    t = up @ np.array([x, -y, z]) / 100
            m[:3, :3], m[:3, 3] = r * np.array(nd["scale"]), t
            W.append(m if self.parent[i] < 0 else W[self.parent[i]] @ m)
        S = np.array(W) @ self.inv if clip else np.repeat(np.eye(4)[None], self.nj, 0)
        out = []
        for p in self.prims:
            A = np.einsum("nk,nkij->nij", p["w"], S[p["j"]])
            out.append(np.einsum("nij,nj->ni", A[:, :3, :3], p["pos"]) + A[:, :3, 3])
        mid = W[self.names.index("Pelvis")][:3, 3] if "Pelvis" in self.names else np.zeros(3)
        return out, mid


def draw(model, verts, angle, size, center=(0, 0), scale=None, text=""):
    w, h = size
    a = np.radians(angle)
    R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    scale = scale or h / 2.2
    img, zb = np.full((h, w, 3), 70, np.uint8), np.full((h, w), -1e9)
    for p, v in zip(model.prims, verts):
        q = (v - [center[0], 0, center[1]]) @ R.T
        X, Y, Z = w / 2 + q[:, 0] * scale, h * 0.95 - q[:, 1] * scale, q[:, 2]
        for t in p["tris"]:
            x, y, z = X[t], Y[t], Z[t]
            d = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
            if abs(d) < 1e-6 or (d > 0 and not p["two"]):
                continue
            x0, x1, y0, y1 = int(max(x.min(), 0)), int(min(x.max() + 1, w - 1)), int(max(y.min(), 0)), int(min(y.max() + 1, h - 1))
            if x1 < x0 or y1 < y0:
                continue
            gy, gx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
            u = ((gx - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (gy - y[0])) / d
            s = ((x[1] - x[0]) * (gy - y[0]) - (gx - x[0]) * (y[1] - y[0])) / d
            zz = z[0] + u * (z[1] - z[0]) + s * (z[2] - z[0])
            ok = (u >= 0) & (s >= 0) & (u + s <= 1) & (zz > zb[y0:y1 + 1, x0:x1 + 1])
            if not ok.any():
                continue
            n = np.cross(q[t[1]] - q[t[0]], q[t[2]] - q[t[0]])
            light = 0.55 + 0.45 * abs(n[2]) / (np.linalg.norm(n) + 1e-12)
            if p["tex"] is not None and p["uv"] is not None:
                T, U = p["tex"], p["uv"][t]
                uv = U[0] + u[..., None] * (U[1] - U[0]) + s[..., None] * (U[2] - U[0])
                c = T[np.floor(uv[..., 1] * T.shape[0]).astype(int) % T.shape[0], np.floor(uv[..., 0] * T.shape[1]).astype(int) % T.shape[1]]
                ok &= c[..., 3] > p["cut"]
                c = c[..., :3]
            else:
                c = np.broadcast_to(p["color"], ok.shape + (3,))
            img[y0:y1 + 1, x0:x1 + 1][ok] = (c * light)[ok].astype(np.uint8)
            zb[y0:y1 + 1, x0:x1 + 1][ok] = zz[ok]
    im = Image.fromarray(img)
    ImageDraw.Draw(im).text((5, 4), text, fill=(255, 235, 60))
    return im


def grid(rows, path):
    w, h = rows[0][0].size
    c = Image.new("RGB", (w * max(map(len, rows)), h * len(rows)), (40, 40, 40))
    for y, r in enumerate(rows):
        for x, im in enumerate(r):
            c.paste(im, (x * w, y * h))
    c.save(path)


def load_clip(folder, name, form):
    with open(need_file(os.path.join(folder, "clips_" + form, name + ".json"), "clip"), encoding="utf-8") as f:
        return json.load(f)


def strip(model, clip, samples, label, size=(230, 300)):
    out = []
    for i, k in enumerate(samples):
        v, mid = model.pose(clip, k)
        out.append(draw(model, v, 70, size, (mid[0], mid[2]), text=(label + "\n" if not i else "") + "frame %d" % (k + 1)))
    return out


def throw_strips(model, folder, form):
    """Thrower and victim together. Both clips have the thrower's place as their origin; a victim that faces the thrower has to be turned around."""
    with open(os.path.join(folder, "moves", "throws.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    class Pair:
        prims = model.prims * 2
    out = []
    for r in rows:
        if not r["input"]:
            continue
        a, b = load_clip(folder, r["clip_file"], form), load_clip(folder, r["victim_clip_file"], form)
        turn = np.array([-1, 1, -1]) if model.pose(b, 0)[1][2] < 0 else np.ones(3)
        strip_ = []
        for i, k in enumerate(np.linspace(0, min(a["frames"], b["frames"]) - 1, 7).astype(int)):
            (va, ma), (vb, mb) = model.pose(a, k), model.pose(b, k)
            mid = (ma + mb * turn) / 2
            strip_.append(draw(Pair, va + [v * turn for v in vb], 80, (300, 260), (mid[0], mid[2]), 80, ("" if i else "%s  %s + %s\n" % (r["input"], r["clip_file"], r["victim_clip_file"])) + "frame %d" % (k + 1)))
        out.append(strip_)
    return out


def standard(folder, say=print):
    """model_*.png, clips_*.png, attacks_*.png and throws.png in <folder>/preview. Returns the file names."""
    out, done = os.path.join(folder, "preview"), []
    os.makedirs(out, exist_ok=True)
    cache = {}
    for f in sorted(glob.glob(os.path.join(folder, "*.glb"))):
        name = os.path.splitext(os.path.basename(f))[0]
        if name.endswith("_outline"):
            continue
        m = cache[name] = Model(f)
        v, _ = m.pose()
        top = max(p[:, 1].max() for p in v)
        side = max(np.abs(p[:, [0, 2]]).max() for p in v)
        s = min(520 / (max(top, 0.1) * 1.08), 210 / side)
        grid([[draw(m, v, a, (430, 560), scale=s, text=t) for a, t in ((0, name + ", front"), (90, "side"), (180, "back"))]], os.path.join(out, "model_%s.png" % name))
        done.append("model_%s.png" % name)
        say("  model_%s.png" % name)
    rows = []
    if os.path.isfile(os.path.join(folder, "moves", "moves.csv")):
        with open(os.path.join(folder, "moves", "moves.csv"), encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    for form in ("human", "beast"):
        m = cache.get(form + "_costume1")
        if m is None or not os.path.isdir(os.path.join(folder, "clips_" + form)):
            continue
        pics = []
        names = sorted(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(folder, "clips_" + form, "*.json")))
        own = [n for n in names if not n.startswith("cmn_") and int(n[-4:]) >= (0 if form == "human" else 200)][:4]
        for n in own:
            c = load_clip(folder, n, form)
            pics.append(strip(m, c, np.linspace(0, c["frames"] - 1, 6).astype(int), n))
        if pics:
            grid(pics, os.path.join(out, "clips_%s.png" % form))
            done.append("clips_%s.png" % form)
            say("  clips_%s.png" % form)
        pics = []
        for r in [r for r in rows if r["form"] == form and r["clip_file"] and r["active"] and not r["check"] and r["limb" if form == "human" else "level"]][:6]:
            c = load_clip(folder, r["clip_file"], form)
            a, b = map(int, r["active"].split()[0].split("-"))
            pics.append(strip(m, c, [0, max(a - 1, 0), max(b - 1, 0), c["frames"] - 1], "action %s  %s %s  active %s" % (r["action"], r["level"], r["limb"], r["active"])))
        if pics:
            grid(pics, os.path.join(out, "attacks_%s.png" % form))
            done.append("attacks_%s.png" % form)
            say("  attacks_%s.png" % form)
    m = cache.get("human_costume1")
    if m is not None and os.path.isfile(os.path.join(folder, "moves", "throws.csv")) and os.path.isdir(os.path.join(folder, "clips_human")):
        pics = throw_strips(m, folder, "human")
        if pics:
            grid(pics, os.path.join(out, "throws.png"))
            done.append("throws.png")
            say("  throws.png")
    return done


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("folder", help="a folder written by extract_character.py")
    a.add_argument("--clip", help="one clip name, for example ali_0144")
    a.add_argument("--model", default="human_costume1", help="model for --clip (default: human_costume1)")
    a = a.parse_args()
    if not os.path.isdir(a.folder):
        raise Problem("folder not found: " + a.folder)
    if not a.clip:
        if not standard(a.folder):
            raise Problem("there is no model (.glb) in this folder")
        return
    m = Model(os.path.join(a.folder, a.model + ".glb"))
    c = load_clip(a.folder, a.clip, a.model.split("_")[0])
    os.makedirs(os.path.join(a.folder, "preview"), exist_ok=True)
    p = os.path.join(a.folder, "preview", "%s_%s.png" % (a.clip, a.model))
    grid([strip(m, c, np.linspace(0, c["frames"] - 1, 6).astype(int), a.clip)], p)
    print("written: " + p)


if __name__ == "__main__":
    run(main)
