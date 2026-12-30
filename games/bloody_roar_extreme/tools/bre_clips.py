"""Step 3: animations as JSON, one file per clip, at 60 frames a second.

  python bre_clips.py raw/ali/0000.mot raw/ali/0000.dat OUTPUT_FOLDER             all clips, for the human skeleton
  python bre_clips.py raw/cmn/0000.mot raw/ali/0000.dat OUTPUT_FOLDER --only 33   one clip of the shared set

The .dat gives the skeleton the clips are written for (its .jcv must lie beside it). Rotations are local to the parent
bone. Use a clip only with the skeleton .json of the same model.
"""
import argparse
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from bre_common import Problem, need_file, run, write_json
from bre_hsd import Dat, jcv, joints
from bre_model import Z_UP, conv_p, conv_q

MOVE, TURN, SIZE, EVENTS = 0x21, 0x28, 0x22, 0x40          # kinds of track


def _half(b, o, n):
    """Numbers stored as the upper 16 bits of a 32-bit float."""
    return np.frombuffer(b, "<u2", n, o).astype("<u4").__lshift__(16).astype("<u4").view("<f4")


class Mot:
    def __init__(self, path):
        with open(need_file(path, "animation file"), "rb") as f:
            self.b = f.read()
        n = struct.unpack_from("<H", self.b, 6)[0] if len(self.b) > 16 else 0
        if not n or struct.unpack_from("<I", self.b, 8)[0] != 16:
            raise Problem("%s is not an animation file of this game" % os.path.basename(path))
        self.offsets = struct.unpack_from("<%dI" % n, self.b, 16)

    def ids(self):
        return [i for i, o in enumerate(self.offsets) if o]

    def clip(self, i):
        if i >= len(self.offsets) or i < 0 or not self.offsets[i]:
            return None
        b, o = self.b, self.offsets[i]
        _, n, head, blend, length = struct.unpack_from("<HHIff", b, o)
        tracks = []
        for k in range(n):
            kind, _, role, keys, _, _, t, v = struct.unpack_from("<HHhHffII", b, o + head + 32 * k)
            times = np.frombuffer(b, "<f4", keys, o + t) * 60
            tracks.append((kind, role, times, _half(b, o + v, 4 * keys).reshape(-1, 4) if v else None))
        return dict(frames=max(1, round(length * 60)), blend=round(blend * 60), tracks=tracks)


def turn(v, twist):
    """The bone's X axis points along v; twist (degrees) turns it around that axis."""
    v = v / max(np.linalg.norm(v), 1e-9)
    if v[0] < -0.99999:
        r = np.diag([-1.0, -1.0, 1.0])
    else:
        a = np.array([0, -v[2], v[1]])
        k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
        r = np.eye(3) + k + k @ k / (1 + v[0])
    c, s = np.cos(np.radians(twist)), np.sin(np.radians(twist))
    return r @ np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def clip_json(c, name, index, J, roles, stats=None):
    """The pipeline's clip format (see _shared/spec_format.md). Sample k of a track is game frame k + 1."""
    stats = {} if stats is None else stats
    tracks = {}
    for kind, role, times, v in c["tracks"]:
        if kind == EVENTS or v is None:
            continue
        j = roles[role] if 0 <= role < len(roles) else -1
        if j < 0:
            stats["no_bone"] = stats.get("no_bone", 0) + 1
            continue
        if kind not in (MOVE, TURN):
            stats["size"] = stats.get("size", 0) + 1
            continue
        bone = J[j]
        up = Z_UP if bone["parent"] < 0 else np.eye(3)
        t = tracks.setdefault(bone["name"], {})
        s = [np.interp(np.arange(1, c["frames"] + 1), times, v[:, k]) for k in range(4)]
        s = np.stack(s, 1)
        if kind == TURN:
            t["q"] = [conv_q(up @ bone["rot"] @ turn(q[:3], q[3])) for q in s]
        else:
            t["p"] = [conv_p(up @ (bone["pos"] + bone["rot"] @ q[:3])) for q in s]
    for j in J:                                                 # the format always wants a rotation
        t = tracks.get(j["name"])
        if t is not None and "q" not in t:
            t["q"] = [conv_q((Z_UP if j["parent"] < 0 else np.eye(3)) @ j["rot"])] * c["frames"]
    return dict(index=index, move=name, name=name, frames=c["frames"], fps=60, blend=c["blend"], hand_events=[], tracks=tracks)


def convert(mot, dat, outdir, prefix, only=None):
    m = Mot(mot)
    roles = jcv(os.path.splitext(dat)[0] + ".jcv")
    J = joints(Dat(dat), roles)
    ids = m.ids()
    if only:
        lost = [i for i in only if i not in ids]
        if lost:
            raise Problem("clip %s does not exist in %s" % (", ".join(map(str, lost)), os.path.basename(mot)))
        ids = only
    os.makedirs(outdir, exist_ok=True)
    stats = {}
    for i in ids:
        name = "%s_%04d" % (prefix, i)
        write_json(os.path.join(outdir, name + ".json"), clip_json(m.clip(i), name, i, J, roles, stats))
    return len(ids), stats


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("mot", help="animation file, 0000.mot")
    a.add_argument("dat", help="model file whose skeleton is used, for example 0000.dat")
    a.add_argument("outdir", help="folder to write to")
    a.add_argument("--only", type=int, nargs="+", metavar="N", help="only these clip numbers")
    a = a.parse_args()
    n, stats = convert(a.mot, a.dat, a.outdir, os.path.basename(os.path.dirname(os.path.abspath(a.mot))), a.only)
    print("%d clips written to %s" % (n, a.outdir))
    if stats:
        print("left out: %d size tracks, %d tracks without a bone" % (stats.get("size", 0), stats.get("no_bone", 0)))


if __name__ == "__main__":
    run(main)
