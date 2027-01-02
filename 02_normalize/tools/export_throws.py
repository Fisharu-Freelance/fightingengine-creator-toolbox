"""Export Tekken 8 throw pairs (thrower *_n + victim *_y) as importer JSON, re-rooted for FightingEngine.

    python export_throws.py <TK8 folder> <kamui data.json> <outdir> [--skeleton skeleton.json]

Tekken authors both halves of a throw in one shared space: the victim stands at the
origin and the thrower's Top bone starts some distance away (e.g. 75.8 cm). Facing
lives in the Rot bone. FightingEngine plays a throw with anchor = "attacker": the
attacker's clip starts at its own root, and the victim is placed `distance` metres in
front of the attacker, turned to face it.

So each clip is re-expressed in its FightingEngine root frame (a rigid yaw + offset
applied to the Top position track and the Rot rotation track, nothing else):
  thrower: origin = thrower's frame-0 Top, forward = towards the victim
  victim : origin = victim's frame-0 Top,  forward = towards the thrower
and distance = |victim - thrower| at frame 0, in metres on Paul's scale.

Writes <outdir>/move_XXXX_<name>.json for both halves plus throws.json (metadata).
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "games", "tekken8", "adapter"))
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "games", "tekken8", "adapter"))
import tk8anim  # noqa: E402
import tk8movelist_map as T  # noqa: E402
from export_moves import FINGERS, ROOT_MOTION_BONES, Hands, conv_p, conv_q  # noqa: E402
from tk8motbin import extraprops  # noqa: E402

# Paul scale: importer root_scale 1.04, object scale 0.985663 (187 cm lore height), cm -> m
CM_TO_M = 0.01 * 1.04 * 0.985663

# name stem, what it is (initiators decide which one plays; see mechanics_paul.json)
PAIRS = [
    "V_pljn", "asagao", "Pl_8kyo9", "Pl_body", "tomo", "st4", "kotekubi",   # front
    "H_armscr", "J_oosoto",                                                    # left / right side
    "usiro", "Pl_Rusiro",                                                      # back
    "Pl_6rp", "Pl_666rp",                                                      # hit-grabs: f+2 on a front hit, f,f,F+2 on an airborne hit
]
VICTIM_END = {0x8001: "standing", 0x8004: "lying", 0x8006: "lying", 0x8008: "lying"}


def qmul(a, b):  # (x, y, z, w) Hamilton
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return [aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz]


def qyaw(phi):
    return [0.0, math.sin(phi / 2), 0.0, math.cos(phi / 2)]


def qrot(q, v):
    p = qmul(qmul(q, [v[0], v[1], v[2], 0.0]), [-q[0], -q[1], -q[2], q[3]])
    return p[:3]


def reroot(bones, origin, phi):
    """Apply yaw(-phi) about origin to the Top position track and the Rot rotation track."""
    inv = qyaw(-phi)
    out = {k: [dict(s) for s in v] for k, v in bones.items()}
    for s in out.get("Top", []):
        p = s["p"]
        s["p"] = qrot(inv, [p[0] - origin[0], p[1], p[2] - origin[2]])
    for s in out.get("Rot", []):
        s["q"] = qmul(inv, s["q"])
    return out


def landing_frame(victim_bones, frames):
    """First frame (0-based) the victim's Trans height drops below 40 cm after the first 10%."""
    tr = victim_bones.get("Trans")
    if not tr:
        return int(frames * 0.4)
    for f in range(max(1, frames // 10), len(tr)):
        if tr[f]["p"][1] < 40.0:
            return f
    return int(frames * 0.4)


def track_json(move_name, idx, anim_idx, bones, frames, hands, m):
    tracks = {}
    for bname, samples in bones.items():
        if any(bname.endswith("_" + f) for f in FINGERS):
            continue
        t = {"q": [[round(x, 6) for x in conv_q(s["q"])] for s in samples]}
        if bname in ROOT_MOTION_BONES:
            t["p"] = [[round(x, 4) for x in conv_p(s["p"])] for s in samples]
        tracks[bname] = t
    hev = [x for x in extraprops(m, idx) if 0x860A <= x["id"] <= 0x8611]
    for b, qs in hands.bake(hev, frames).items():
        tracks[b] = {"q": [[round(x, 6) for x in conv_q(q)] for q in qs]}
    return {"index": anim_idx, "move": move_name, "name": move_name, "frames": frames, "fps": 60,
            "hand_events": [[x["frame"], hex(x["id"]), hex(x["value"])] for x in hev], "tracks": tracks}


def main(folder, kamui, outdir, skeleton=None):
    os.makedirs(outdir, exist_ok=True)
    mp = T.Mapper(folder, kamui)
    a, m = mp.a, mp.m
    rest = {}
    if skeleton:
        for b in json.load(open(skeleton)):
            q = b["rot"]
            rest[b["name"]] = [q[0], -q[1], q[2], -q[3]]
    hands = Hands(a, rest)
    meta = {}
    for stem in PAIRS:
        i_n, i_y = mp.names.index(stem + "_n"), mp.names.index(stem + "_y")
        an_n, an_y = mp.anim_for(i_n), mp.anim_for(i_y)
        A, V = a.animation(0, an_n), a.animation(0, an_y)
        T0, V0 = A["bones"]["Top"][0]["p"], V["bones"]["Top"][0]["p"]
        f = [V0[0] - T0[0], 0.0, V0[2] - T0[2]]
        d = math.hypot(f[0], f[2])
        phi_t = math.atan2(f[0], f[2])
        phi_v = math.atan2(-f[0], -f[2])
        A_b = reroot(A["bones"], T0, phi_t)
        V_b = reroot(V["bones"], V0, phi_v)
        # sanity: thrower's re-rooted frame-0 view of the victim must be straight ahead
        chk = qrot(qyaw(-phi_t), f)
        assert abs(chk[0]) < 1e-3 and chk[2] > 0, (stem, chk)
        for name, idx, an, bones, fr in ((stem + "_n", i_n, an_n, A_b, A["frames"]), (stem + "_y", i_y, an_y, V_b, V["frames"])):
            fn = "move_%04d_%s.json" % (idx, name)
            json.dump(track_json(name, idx, an, bones, fr, hands, m), open(os.path.join(outdir, fn), "w"), separators=(",", ":"))
        tr_y = mp.moves[i_y]["transition"]
        rot_y0 = V_b["Rot"][0]["q"] if "Rot" in V_b else [0, 0, 0, 1]
        meta[stem] = {
            "thrower": {"move": stem + "_n", "idx": i_n, "anim": an_n, "frames": A["frames"]},
            "victim": {"move": stem + "_y", "idx": i_y, "anim": an_y, "frames": V["frames"],
                       "transition": hex(tr_y), "ends": VICTIM_END.get(tr_y, "lying"),
                       "then": None if tr_y >= 0x8000 else mp.names[tr_y],
                       "body_yaw_deg": round(math.degrees(2 * math.atan2(rot_y0[1], rot_y0[3])), 1)},
            "distance_cm": round(d, 2), "distance_m": round(d * CM_TO_M, 3),
            "thrower_start_cm": [round(x, 2) for x in T0], "victim_start_cm": [round(x, 2) for x in V0],
            "damage_frame": landing_frame(V["bones"], V["frames"]),
        }
        print("%-10s d=%.1f cm (%.3f m)  victim ends %-8s body yaw %6.1f  damage_frame %d" % (
            stem, d, d * CM_TO_M, meta[stem]["victim"]["ends"], meta[stem]["victim"]["body_yaw_deg"], meta[stem]["damage_frame"]))
    json.dump({"_about": __doc__.strip().splitlines()[0], "cm_to_m": CM_TO_M, "anchor": "attacker", "pairs": meta},
              open(os.path.join(outdir, "throws.json"), "w"), indent=1)


if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    sk = sys.argv[sys.argv.index("--skeleton") + 1] if "--skeleton" in sys.argv else None
    if sk in args:
        args.remove(sk)
    main(*args[:3], skeleton=sk)
