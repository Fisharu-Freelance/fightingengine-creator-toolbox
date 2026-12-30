"""Writes a GLB of things that don't move (stages). write(path, [(name, [piece])], pictures); metres, Y up.
piece = dict(pos, nrm, uv, tris, picture = key in pictures or None, color = (r, g, b) 0-255); pictures = {key: RGBA array}."""
import io
import os
import sys

import numpy as np
from PIL import Image

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "games", "fighter_maker", "tools"))
from fm_model import Glb  # noqa: E402


def write(path, meshes, pictures):
    b, looks, count = Glb(), {}, 0
    g = b.g
    g["samplers"].append(dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497))

    def look(key, color):
        if (key, color) not in looks:
            m = dict(name=str(key or "color_%d" % len(looks)), doubleSided=True, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=1))
            if pictures.get(key) is None:
                m["pbrMetallicRoughness"]["baseColorFactor"] = [(c / 255) ** 2.2 for c in color] + [1]
            else:
                f = io.BytesIO()
                Image.fromarray(pictures[key]).save(f, "PNG")
                g["images"].append(dict(name=str(key), mimeType="image/png", bufferView=b.view(f.getvalue())))
                g["textures"].append(dict(source=len(g["images"]) - 1, sampler=0))
                m["pbrMetallicRoughness"]["baseColorTexture"] = dict(index=len(g["textures"]) - 1)
                if (pictures[key][..., 3] < 128).any():
                    m.update(alphaMode="MASK", alphaCutoff=0.5)
            g["materials"].append(m)
            looks[key, color] = len(g["materials"]) - 1
        return looks[key, color]
    for name, parts in meshes:
        prims = []
        for p in parts:
            n = len(p["pos"])
            uv = p["uv"] if p["uv"] is not None else np.zeros((n, 2))
            prims.append(dict(material=look(p.get("picture"), tuple(p.get("color", (200, 200, 200)))[:3]),
                              indices=b.array(np.asarray(p["tris"]).reshape(-1).astype("<u4"), "SCALAR", 5125),
                              attributes=dict(POSITION=b.array(np.asarray(p["pos"], "<f4"), "VEC3", 5126, True), NORMAL=b.array(np.asarray(p["nrm"], "<f4"), "VEC3", 5126),
                                              TEXCOORD_0=b.array(np.asarray(uv, "<f4"), "VEC2", 5126))))
            count += len(p["tris"])
        if prims:
            g["meshes"].append(dict(name=name, primitives=prims))
            g["nodes"].append(dict(name=name, mesh=len(g["meshes"]) - 1))
            g["scenes"][0]["nodes"].append(len(g["nodes"]) - 1)
    b.save(path)
    return count
