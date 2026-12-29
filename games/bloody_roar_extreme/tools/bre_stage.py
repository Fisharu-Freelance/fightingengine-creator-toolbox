"""Bloody Roar Extreme (Xbox): the ten stages as one GLB each, one mesh per piece, with their textures.

    python bre_stage.py GAME.iso OUTPUT_FOLDER [1 2 ...]
"""
import os
import re
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "_shared", "tools")]
import bre_model as M  # noqa: E402
from bre_disc import Disc  # noqa: E402
from bre_hsd import Dat, joints  # noqa: E402
from static_glb import write  # noqa: E402


def convert(disc, n, out):
    base, name = "eng/stg/%03d/" % n, "stage_%02d" % n
    meshes, pics, notes = [], {}, []
    for f in sorted(x for x in disc.files if x.startswith(base) and x.endswith(".dat")):
        code = os.path.basename(f)[:-4]
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, code + ".dat")
            with open(p, "wb") as h:
                h.write(disc.read(f))
            try:
                x = Dat(p)
                parts = M.pieces(x, joints(x, []), notes)
            except Exception as e:                            # some .dat files are lights or motions
                print("  %s left out: %s" % (f, str(e)[:80]))
                continue
        groups = {}
        for q in parts:
            key = None
            if q["image"] is not None:
                key = "%s_%x_%x" % (code, q["image"], q["palette"] or 0)
                if key not in pics:
                    try:
                        px = np.ascontiguousarray(M.texture(x, q["image"], q["palette"]))
                    except Exception as e:
                        notes.append(str(e))
                        px = None
                    if px is not None and not q["see_through"]:
                        px = np.dstack([px[..., :3], np.full(px.shape[:2], 255, np.uint8)])
                    pics[key] = px
            groups.setdefault(q["number"], []).append(dict(pos=q["pos"] * M.SCALE, nrm=q["nrm"], uv=q["uv"], tris=q["tris"][:, ::-1], picture=key, color=q["color"][:3]))
        meshes += [("%s_%03d" % (code, k), v) for k, v in sorted(groups.items())]
    if not meshes:
        return print(name, "holds no mesh")
    os.makedirs(os.path.join(out, name), exist_ok=True)
    for k, v in pics.items():
        if v is not None:
            Image.fromarray(v).save(os.path.join(out, name, k + ".png"))
    print("%s: %d meshes, %d textures, %d triangles; %s" % (name, len(meshes), len(pics), write(os.path.join(out, name + ".glb"), meshes, pics), "; ".join(sorted({re.sub(r"\d+", "#", s) for s in notes}))[:200]))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    d = Disc(sys.argv[1])
    for n in map(int, sys.argv[3:] or range(1, 11)):
        convert(d, n, sys.argv[2])
