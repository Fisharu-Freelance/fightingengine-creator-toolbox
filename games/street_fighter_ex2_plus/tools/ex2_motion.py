"""Street Fighter EX2 Plus (PlayStation, USA): motions of a fighter to clip files.

    python ex2_motion.py <disc folder> <out folder> [fighter number in hex, 06 = Skullomania]

Reads PL/PxxX.PAC (own motions, numbers 0x300 up), PL2/BAS.PAC (motions all fighters share, 0x000-0x2ff) and the bone lengths in the
main program (SLUS_011.05). Writes skeleton.json and clips/m_<number>.json: 19 bones, one rotation (quaternion x,y,z,w, relative to the
parent) and the hip position per game frame. Units: the game's own, Y down, he looks along +X. Format: ../knowledge.md.
"""
import json
import math
import os
import struct
import sys

BONES = ["Hip", "Spine", "Chest", "Head", "L_Collar", "L_UpperArm", "L_ForeArm", "L_Hand", "R_Collar", "R_UpperArm", "R_ForeArm",
         "R_Hand", "Pelvis", "L_Thigh", "L_Shin", "L_Foot", "R_Thigh", "R_Shin", "R_Foot"]      # sides: by offset sign, not seen in the game
PROGRAM, SKELETONS = 0x80130000 - 0x800, 0x801D6CA8


def s8(x):
    return x - 256 if x & 128 else x


def sections(data, n):
    o = list(struct.unpack_from("<%dI" % n, data)) + [len(data)]
    return [data[o[i]:o[i + 1]] for i in range(n)]


def banks(disc, who):
    own = open(os.path.join(disc, "PL", "P%sX.PAC" % who), "rb").read()
    shared = open(os.path.join(disc, "PL2", "BAS.PAC"), "rb").read()
    return sections(shared, 4)[:3] + [sections(own, 5)[3]]


def table(bank):
    return struct.unpack_from("<%dI" % (min(struct.unpack_from("<4I", bank)) // 4), bank)


def skeleton(disc, who):
    exe = open(os.path.join(disc, "SLUS_011.05"), "rb").read()
    at = SKELETONS - PROGRAM + 12 * int(who, 16)
    offsets, links = (x - PROGRAM for x in struct.unpack_from("<2I", exe, at))
    pos = [[v * 15 / 128 for v in struct.unpack_from("<3h", exe, offsets + 6 * i)] for i in range(19)]
    parent = [-1] * 19
    for i in range(19):
        n = exe[links + 8 * i]
        for c in exe[links + 8 * i + 1:links + 8 * i + 1 + n]:
            if c < 19:
                parent[c] = i
    return [{"name": BONES[i], "parent": parent[i], "pos": pos[i]} for i in range(19)]


def decode(bank, number):
    """{'frames': [{'ticks', 'hand', 'root', 'hip', 'rot'}], 'end': 'stop' | 'loop' | motion number} or None"""
    t = table(bank)
    if number >= len(t) or t[number] >= len(bank):
        return None
    p = t[number]
    flags = struct.unpack_from("<I", bank, p + 4)[0]
    travel, held, shift = flags & 1, flags & 2, flags >> 2 & 3
    p, out, rot, hip = p + 8, [], [[0, 0, 0] for _ in range(19)], [0, 0, 0]
    while True:
        half, word = struct.unpack_from("<HI", bank, p + 2)
        if word & 0x08000000:
            kind = word & 3
            return {"frames": out, "end": "stop" if kind == 0 else "loop" if kind == 1 else struct.unpack_from("<H", bank, p + 12)[0]}
        q, mask, root = word & 0xFFFFF, half << 16 | word >> 16, [0, 0, 0]
        if not out:
            if travel:
                root, q = list(struct.unpack_from(">3h", bank, q)), q + 6
            hip, q = list(struct.unpack_from(">3h", bank, q)), q + 6
        else:
            if travel:
                root, q = [s8(x) << shift for x in bank[q:q + 3]], q + 3
            hip, q = [hip[i] + s8(bank[q + i]) for i in range(3)], q + 3
        for n in range(19):
            if not out or not mask >> (31 - n) & 1:
                a, b, c, d = bank[q:q + 4]
                rot[n], q = [((a >> 5) << 8 | b) * 2, ((a << 6) & 0x700 | c) * 2, ((a & 3) << 8 | d) * 4], q + 4
            elif bank[q] & 0x80:
                v, q = bank[q] << 8 | bank[q + 1], q + 2
                rot[n] = [rot[n][0] + ((v & 0x7C00) >> 9) - 32, rot[n][1] + ((v & 0x3E0) >> 4) - 32, rot[n][2] + ((v & 0x1F) << 2) - 64]
            else:
                q += 1
        out.append({"ticks": bank[p] if held else 1, "hand": bank[p + 1], "root": root, "hip": hip[:], "rot": [r[:] for r in rot]})
        p += 8
        if len(out) > 1000:
            raise ValueError("motion does not end")


def quaternion(r):
    """Angles (4096 = one turn) to x,y,z,w for the matrix Z * Y * X."""
    h = [v * math.pi / 4096 for v in r]
    (sx, sy, sz), (cx, cy, cz) = map(math.sin, h), map(math.cos, h)
    return [round(v, 6) for v in (sx * cy * cz - cx * sy * sz, cx * sy * cz + sx * cy * sz, cx * cy * sz - sx * sy * cz,
                                  cx * cy * cz + sx * sy * sz)]


def main(disc, out, who="06"):
    who = who.upper()
    os.makedirs(os.path.join(out, "clips"), exist_ok=True)
    json.dump(skeleton(disc, who), open(os.path.join(out, "skeleton.json"), "w"), indent=1)
    count, rows = 0, []
    for b, bank in enumerate(banks(disc, who)):
        for n in range(len(table(bank))):
            m = decode(bank, n)
            if not m or not m["frames"]:
                continue
            f = m["frames"]
            number = b << 8 | n
            data = {"motion": number, "end": m["end"], "fps": 60, "ticks": [x["ticks"] for x in f], "hands": [x["hand"] for x in f],
                    "travel": [x["root"] for x in f], "hip": [x["hip"] for x in f],
                    "tracks": {BONES[i]: [quaternion(x["rot"][i]) for x in f] for i in range(19)}}
            json.dump(data, open(os.path.join(out, "clips", "m_%03x.json" % number), "w"))
            rows.append("%03x,%d,%d,%s\n" % (number, len(f), sum(data["ticks"]), m["end"]))
            count += 1
    open(os.path.join(out, "clips", "index.csv"), "w").write("motion,poses,frames,then\n" + "".join(rows))
    print("%d motions, %d poses" % (count, sum(int(r.split(",")[1]) for r in rows)))


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
