"""Fighter Maker (PlayStation): a fighter's move list as tables.

    python fm_moves.py <disc folder> <fighter code> <out folder>             e.g. SKULLO

Writes <out>/moves/moves.csv (strikes, with the raw bytes in the last column), throws.csv, and pipeline_moves.csv: a first draft in
the column layout of characters/<name>/moves.csv. What each byte means and how sure that is: games/fighter_maker/game.md.
"""
import csv
import os
import struct
import sys

import fm_model
import fm_motion

BUTTON = {0x10: "H", 0x80: "M", 0x40: "L", 0x18: "H+R1", 0x48: "L+R1", 0x88: "M+R1"}      # pad bits: triangle, square, cross, R1
LEVEL = {0x10: "high", 0x80: "mid", 0x40: "low"}
STEP = {2: "d", 4: "b", 6: "f", 8: "u", 0x18: "run"}               # number-pad directions; 0x18 = while running (guess)
BREAK = {0: "", 1: "unguardable", 2: "breaks standing guard", 3: "breaks crouching guard"}


def command(r):
    n = r[0x1C]                                                   # inputs in the command: 1 = button, 2 = one direction, 3 = two
    if n not in (1, 2, 3):
        return ""
    d = [STEP.get(x, "?%d" % x) for x in (r[0x18], r[0x19])][3 - n:]
    return ",".join(d) + ("+" if d else "") + BUTTON.get(r[0x1A], "?%02x" % r[0x1A])


def condition(st):
    """when a move can be used, from its entry step (8006e294)"""
    if st.any:
        return "follow-up"
    return "back turned" if abs(fm_motion.short(st.turn)) >= 1024 else "crouching" if st.base == 2 else "standing"


def reaction(n):
    return fm_motion.REACT[n].replace(" ", "_") if 0 <= n < 29 else str(n)


def strikes(disc, code):
    mo = fm_motion.load(disc, code, "strike")
    f = fm_model.Fighter(fm_model.archives(disc, code)[0])
    cm = f.scale * 100
    out = []
    names = fm_motion.names("strike", mo)
    for m in range(40):
        r = mo.head[100 * m:100 * m + 100]
        if r[:4] == b"HIT " or not mo.poses_of(m):
            continue
        s16 = lambda o: struct.unpack_from("<h", r, o)[0]
        s8 = lambda o: struct.unpack_from("<b", r, o)[0]
        dmg, start, active, rec = r[0x1F], s16(0x24), r[0x28], r[0x20]
        free = start + active + rec - 1 if rec else ""            # 80058058
        react = [s16(o) for o in (0x30, 0x32, 0x34, 0x36)]        # front, back + counter, back, front + counter
        links = []
        for k in range(3):
            p, poses = s8(0x44 + 4 * k), r[0x45 + 4 * k]
            if p >= 0:
                at = mo.rows[p][2].frames + sum(q.frames for q in mo.poses_of(p)[:poses - 1])
                links.append((names[p], at, at + r[0x1D]))
        hits = dmg > 0
        standing = lambda n: 4 <= n < 16
        out.append(dict(
            number=m, name=names[m], input=command(r), when=condition(mo.rows[m][2]), after=" | ".join(x[0] for x in links), link_frame=" | ".join(str(x[1]) for x in links),
            link_input_until=" | ".join(str(x[2]) for x in links), clip="strike_%02d_%s" % (m, fm_motion.slug(names[m])), clip_frames=mo.length(m),
            start=start if hits else "", end=start + active - 1 if hits else "", free_at=free, level=LEVEL.get(r[0x1A] & 0xF0, "") if hits else "",
            guard=BREAK.get(r[0x53], "code %d" % r[0x53]), damage=dmg, block_stun=dmg * 3 // 2 if hits else "",
            hit_stun=2 * dmg if hits and standing(react[0]) else "", on_block=start + dmg * 3 // 2 - free if hits and rec and r[0x53] != 1 else "",
            on_hit=start + 2 * dmg - free if hits and rec and standing(react[0]) else "",
            bone=fm_model.BONES[r[0x27]] if hits else "", radius_cm=round(r[0x26] / 4 * cm, 1) if hits else "",
            offset_cm=" ".join("%.0f" % (s16(o) / 4 * cm * s) for o, s in ((0x2A, 1), (0x2C, -1), (0x2E, -1))) if hits else "",
            front=reaction(react[0]), front_counter=reaction(react[3]), back=reaction(react[2]), back_counter=reaction(react[1]),
            throw_xyz=" ".join(str(s8(o)) for o in (0x38, 0x39, 0x3A)), throw_counter_xyz=" ".join(str(s8(o)) for o in (0x40, 0x41, 0x42)),
            sounds=" ".join("%d:%d" % (s16(a), s8(b)) for a, b in ((0x54, 0x58), (0x56, 0x59)) if s16(a) >= 0 and s8(b) > 0),
            hit_sound=r[0x5A] if hits else "", counter_sound=r[0x5B] if hits else "", raw=r[24:].hex()))
    return out


def throws(disc, code):
    mo = fm_motion.load(disc, code, "throw")
    out = []
    for i in range(6):
        r = mo.head[64 * i:64 * i + 64]
        name = r[:24].decode("ascii", "replace").strip()
        if name.startswith("THROW 0"):
            continue
        out.append(dict(number=i, name=name, input=command(r), damage=r[0x1D], clip="throw_%02d_%s_a" % (2 * i, fm_motion.slug(name)),
                        victim_clip="throw_%02d_%s_b" % (2 * i + 1, fm_motion.slug(name)), frames=mo.length(2 * i), victim_frames=mo.length(2 * i + 1),
                        numbers_20=" ".join(map(str, struct.unpack_from("<3H", r, 0x20))), raw=r[24:].hex()))
    return out


def save(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as w:
        d = csv.DictWriter(w, list(rows[0]))
        d.writeheader()
        d.writerows(rows)


def convert(disc, code, out):
    folder = os.path.join(out, "moves")
    os.makedirs(folder, exist_ok=True)
    S, T = strikes(disc, code), throws(disc, code)
    save(os.path.join(folder, "moves.csv"), S)
    if T:
        save(os.path.join(folder, "throws.csv"), T)
    P, parent = [], dict(zip(fm_model.BONES, [None if p < 0 else fm_model.BONES[p] for p in fm_model.PARENT]))
    for s in S:
        when = {"back turned": "BT ", "crouching": "WC "}.get(s["when"], "")
        P.append({"input": when + s["input"], "after": s["after"], "cancel": s["link_frame"], "name": s["name"].title(), "clip": s["clip"],
                  "frames": s["clip_frames"], "start": s["start"], "end": s["end"], "level": "unblockable" if s["guard"] == "unguardable" else s["level"],
                  "damage": s["damage"], "bone": s["bone"], "from_bone": parent.get(s["bone"]) or "", "radius": s["radius_cm"],
                  "reaction": s["front"], "counter": s["front_counter"], "air": ""})
    save(os.path.join(folder, "pipeline_moves.csv"), P)
    return ["%d strikes, %d throws" % (len(S), len(T))]


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    print("\n".join(convert(*sys.argv[1:4])))
