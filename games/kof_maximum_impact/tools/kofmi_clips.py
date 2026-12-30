"""Animations as JSON, one file per clip, 60 frames a second (format: _shared/spec_format.md).

  python kofmi_clips.py GAME.iso OUTPUT_FOLDER te                 all fighting animations (set 1)
  python kofmi_clips.py GAME.iso OUTPUT_FOLDER te --only 0 7 195  only these numbers
  python kofmi_clips.py GAME.iso OUTPUT_FOLDER te --set 0         another set (0 to 6; 0 = intro and win poses)

The numbers are the game's own and the same as in moves.csv. Rotations are local to the parent bone. Sample k of a
track is game frame k + 1. The clip's travel across the floor is not in the animation: it is in the move script
(this tool puts it on the bone Root and lists it under "travel" (X forward, Y up, Z side, cm, hip position).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kofmi_disc import Disc
from kofmi_model import Z_UP, bone_name, conv_p, conv_q, find, rot, write_json
from kofmi_moves import script
from kofmi_pack import Archive, parts
from kofmi_rw import Bad, animation, model, skeleton


def slerp(q, t, at):
    """Quaternions q at times t, read at the times at."""
    q = q.copy()
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0:
            q[i] = -q[i]
    if len(q) == 1:
        return np.repeat(q, len(at), 0)
    i = np.clip(np.searchsorted(t, at, "right") - 1, 0, len(t) - 2)
    f = np.clip((at - t[i]) / np.maximum(t[i + 1] - t[i], 1e-9), 0, 1)[:, None]
    a, b = q[i], q[i + 1]
    d = np.clip((a * b).sum(1, keepdims=True), -1, 1)
    w = np.arccos(d)
    s = np.sin(w)
    lin = s < 1e-4
    s = np.where(lin, 1, s)
    r = np.where(lin, a + f * (b - a), (np.sin((1 - f) * w) * a + np.sin(f * w) * b) / s)
    return r / np.linalg.norm(r, axis=1, keepdims=True)


def clip_json(data, S, index, name, path=None):
    a = animation(data)
    if len(a["tracks"]) != len(S):
        raise Bad("clip %d has %d bones, the skeleton %d" % (index, len(a["tracks"]), len(S)))
    n = max(1, round(a["duration"] * 60))
    at = np.arange(1, n + 1) / 60.0
    tracks = {}
    for j, (t, q, p) in zip(S, a["tracks"]):
        up = Z_UP if j["parent"] < 0 else np.eye(3)
        e = tracks[bone_name(j["name"])] = dict(q=[conv_q(up @ rot(v)) for v in slerp(q, t, at)])
        pos = np.stack([np.interp(at, t, p[:, k]) for k in range(3)], 1)
        if np.ptp(pos, 0).max() > 0.05 or abs(pos[0] - j["pos"]).max() > 0.05:
            e["p"] = [conv_p(up @ v) for v in pos]
    out = dict(index=index, move=name, name=name, frames=n, fps=60, blend=0, hand_events=[], tracks=tracks)
    if path:                                    # hip height is in the animation already
        root = bone_name(S[0]["name"])
        tracks[root]["p"] = [conv_p(Z_UP @ np.array([x, 0, z])) for x, _, z in path]
        out["travel"] = path
    return out


def travel(data, duration):
    """Position per frame from the move script: X forward, Y up, Z side, in cm."""
    frames = max(1, round(duration * 60))
    got = {f: p for f, n, m, p in script(data) if n == "move" and len(p) >= 12}
    if not got:
        return None
    out, at = [], [0.0, 0.0, 0.0]
    for f in range(1, frames + 1):
        if f in got:
            ahead, side, up = np.frombuffer(got[f][:12], "<f4").tolist()
            at = [ahead, up, -side]             # the animation's X, Y, Z; the script counts sideways the other way
        out.append([round(v, 3) for v in at])
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("iso")
    a.add_argument("outdir")
    a.add_argument("code")
    a.add_argument("--only", type=int, nargs="+", metavar="N")
    a.add_argument("--set", type=int, default=1)
    a = a.parse_args()
    ar = Archive(Disc(a.iso))
    S = skeleton(model(parts(ar.read(find(ar, a.code, "00c")))[1]))
    P = parts(ar.read(find(ar, a.code, "00m%d" % a.set)))
    M = parts(ar.read(find(ar, a.code, "00a"))) if a.set == 1 else {}
    lost = [i for i in a.only or [] if i not in P]
    if lost:
        raise Bad("no clip %s in set %d" % (", ".join(map(str, lost)), a.set))
    os.makedirs(a.outdir, exist_ok=True)
    done, bad = 0, []
    for i in a.only or sorted(P):
        name = "%s_%03d" % (a.code, i) if a.set == 1 else "%s_set%d_%03d" % (a.code, a.set, i)
        try:
            t = travel(M[i], animation(P[i])["duration"]) if i in M else None
            c = clip_json(P[i], S, i, name, t)
        except Bad as e:
            bad.append("%s: %s" % (name, e))
            continue
        write_json(os.path.join(a.outdir, name + ".json"), c)
        done += 1
    print("%d clips written to %s" % (done, a.outdir))
    for b in bad:
        print("left out: " + b)


if __name__ == "__main__":
    try:
        main()
    except (Bad, OSError) as e:
        sys.exit("ERROR: %s" % e)
