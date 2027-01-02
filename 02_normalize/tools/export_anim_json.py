"""Write skeleton.json and per-animation JSON for the Blender importer.

Values are converted into the coordinate convention FModel uses in .uemodel
files: position (x, -y, z) in cm, quaternion (x, -y, z, -w).

    python export_anim_json.py <moveset.anmbin> <skeleton.uemodel> <kamui.json> <moves.json> <outdir> idx [idx ...]
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "games", "tekken8", "adapter"))
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "games", "tekken8", "adapter"))
import tk8anim  # noqa: E402
import uemodel  # noqa: E402

ROOT_MOTION_BONES = {"Top", "Trans"}  # only these use animated translation


def conv_q(q):
    return [q[0], -q[1], q[2], -q[3]]


def conv_p(p):
    return [p[0], -p[1], p[2]]


def main(argv):
    anm_path, skel_path, kamui_path, moves_path, outdir = argv[1:6]
    indices = [int(x) for x in argv[6:]]
    os.makedirs(outdir, exist_ok=True)

    _, bones = uemodel.bones(skel_path)
    with open(os.path.join(outdir, "skeleton.json"), "w") as f:
        json.dump([{"name": b["name"], "parent": b["parent"], "pos": b["pos"], "rot": b["rot"]} for b in bones], f)

    kamui = {int(k): v for k, v in json.load(open(kamui_path)).items()}
    move_keys = json.load(open(moves_path))["name_keys"]
    a = tk8anim.Anmbin(anm_path)
    # name each pool animation after the first move that uses it
    pool_index = {a.entry(0, i)[0]: i for i in range(a.pool_counts[0])}
    anim_name = {}
    for m, h in enumerate(move_keys):
        if m >= a.move_counts[0]:
            break
        p = pool_index.get(a.move_hash(0, m))
        if p is not None and p not in anim_name and h in kamui:
            anim_name[p] = kamui[h]

    bone_names = {b["name"] for b in bones}
    for idx in indices:
        anim = a.animation(0, idx)
        name = anim_name.get(idx, "anim_%d" % idx)
        tracks = {}
        for bname, samples in anim["bones"].items():
            if bname not in bone_names:
                continue
            t = {"q": [conv_q(s["q"]) for s in samples]}
            if bname in ROOT_MOTION_BONES:
                t["p"] = [conv_p(s["p"]) for s in samples]
            tracks[bname] = t
        out = {"index": idx, "name": name, "frames": anim["frames"], "fps": 60, "tracks": tracks}
        fn = os.path.join(outdir, "anim_%04d_%s.json" % (idx, name))
        with open(fn, "w") as f:
            json.dump(out, f)
        print(fn, anim["frames"], "frames,", len(tracks), "tracks")


if __name__ == "__main__":
    main(sys.argv)
