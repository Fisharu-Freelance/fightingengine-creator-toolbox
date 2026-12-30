"""KOF: Maximum Impact: the stages (st01a.pak ... st20c.pak in ALL.AFS; a, b, c = times of day or variants) as one GLB each.

    python kofmi_stage.py GAME.iso OUTPUT_FOLDER [st01a st04a ...]
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "_shared", "tools")]
import kofmi_rw as R  # noqa: E402
from kofmi_disc import Disc  # noqa: E402
from kofmi_model import SCALE  # noqa: E402
from kofmi_pack import Archive, kind, parts  # noqa: E402
from static_glb import write  # noqa: E402


def convert(archive, name, out):
    pics, meshes, notes = {}, [], {}
    P = parts(archive.read(name + ".pak"))
    for i, b in P.items():
        if kind(b) == "txd":
            try:
                pics.update(R.textures(b))
            except Exception as e:
                notes[str(e)[:60]] = notes.get(str(e)[:60], 0) + 1
    for i, b in P.items():
        if kind(b) != "dff":
            continue
        try:
            m = R.model(b)
        except Exception as e:
            notes[str(e)[:60]] = notes.get(str(e)[:60], 0) + 1
            continue
        world = []
        for f in m["frames"]:
            r, t = f["rot"], f["pos"]
            if f["parent"] >= 0:
                a, c = world[f["parent"]]
                r, t = a @ r, a @ t + c
            world.append((r, t))
        got = []
        for frame, gi, _ in m["atomics"]:
            g, (r, t) = m["geometry"][gi], world[frame]
            if "pos" not in g:
                continue
            nrm = g["nrm"] if g["nrm"] is not None else np.tile([0.0, 1, 0], (len(g["pos"]), 1))
            for k, x in enumerate(g["textures"]):
                tris = g["tris"][g["mat"] == k]
                if len(tris):
                    used, tr = np.unique(tris, return_inverse=True)
                    got.append(dict(pos=(g["pos"][used] @ r.T + t) * SCALE, nrm=nrm[used] @ r.T, uv=None if g["uv"] is None else g["uv"][used], tris=tr.reshape(-1, 3), picture=x["texture"], color=x["color"][:3]))
        meshes.append(("%s_%03d" % (name, i), got))
    os.makedirs(os.path.join(out, name), exist_ok=True)
    for k, v in pics.items():
        Image.fromarray(v).save(os.path.join(out, name, k + ".png"))
    print("%s: %d meshes, %d textures, %d triangles %s" % (name, len(meshes), len(pics), write(os.path.join(out, name + ".glb"), meshes, pics), notes or ""))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    a = Archive(Disc(sys.argv[1]))
    for n in sys.argv[3:] or sorted(x[:-4] for x in a.order if x.startswith("st") and x[2:4].isdigit()):
        convert(a, n, sys.argv[2])
