"""Street Fighter EX2 Plus (PlayStation, USA): the hit data of a fighter as a table.

    python ex2_moves.py <disc folder> <out folder> [fighter number in hex, 06 = Skullomania]

One row per attack window: motion number, first and last active frame (counted from 1), length, damage at the middle strength level out
of 200 health, how it may be blocked, gauge gain, and the frames in which body parts cannot be hit. For Skullomania the moves are named.
"""
import csv
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))                      # the engine's own Python does not do this
import ex2_motion as motion                                                        # noqa: E402

DAMAGE = 0x801D83E8 - motion.PROGRAM
NAMES = {0x200: "LP", 0x300: "MP", 0x301: "HP", 0x302: "LK", 0x303: "MK", 0x304: "HK", 0x305: "f+MP Step In Upper",
         0x306: "f+MK Dangerous Heel", 0x307: "Crouching LP", 0x205: "Crouching MP", 0x207: "Crouching HP", 0x208: "Crouching LK",
         0x209: "Crouching MK", 0x20A: "Crouching HK", 0x20B: "Jumping LP", 0x20C: "Jumping MP", 0x20D: "Jumping HP", 0x309: "Jumping LK",
         0x20E: "Jumping MK", 0x30A: "Jumping HK", 0x31F: "Skullo Head (LP)", 0x320: "Skullo Head (MP)", 0x321: "Skullo Head (HP)",
         0x31C: "Skullo Dive", 0x31D: "(special 7, no command found)", 0x31E: "Dive landing slide", 0x312: "Skullo Crasher, start",
         0x313: "Skullo Crasher, flight", 0x317: "Skullo Slider (LK)", 0x318: "Skullo Slider (MK)", 0x319: "Skullo Slider (HK)",
         0x310: "(special 4, no command found)", 0x323: "Guard Break", 0x335: "Super Skullo Slider", 0x338: "Super Skullo Crasher",
         0x355: "Super Skullo Crasher (air)", 0x353: "Skullo Energy", 0x376: "Meteor: Super Skullo Energy"}


def hits(section, number):
    at = struct.unpack_from("<I", section, 4 * number)[0]
    if not at:
        return None
    head, p, lists = section[at:at + 13], at + 13, []
    for _ in range(3):
        rows = []
        while section[p] != 0xFF:
            rows.append(tuple(section[p:p + 3]))
            p += 3
        p += 1
        lists.append(rows)
    return head, lists


def main(disc, out, who="06"):
    who = who.upper()
    exe = open(os.path.join(disc, "SLUS_011.05"), "rb").read()
    s = motion.sections(open(os.path.join(disc, "PL", "P%sX.PAC" % who), "rb").read(), 5)
    bank = motion.banks(disc, who)
    rows = []
    for number in range(0x200, 0x400):
        h = hits(s[1], number)
        m = motion.decode(bank[number >> 8], number & 255) if h else None
        if not h or not m:
            continue
        head, (active, _, safe) = h
        for start, length, mask in active:
            slot = mask >> 6
            if slot > 2:
                continue
            r = s[0][0xA0 + 32 * head[slot]:0xC0 + 32 * head[slot]]
            flags = struct.unpack_from("<H", r, 12)[0]
            rows.append({"motion": "%03x" % number, "name": NAMES.get(number, "") if who == "06" else "",
                         "from": start + 1, "to": start + length + 1, "length": sum(f["ticks"] for f in m["frames"]), "then": m["end"],
                         "damage": struct.unpack_from("<34B", exe, DAMAGE + 34 * r[1])[2 + 16] if r[1] < 52 else "",
                         "block": ["any", "crouching fails", "standing fails", "cannot"][r[2] & 3], "gauge": r[9] & 31,
                         "beats_projectiles": bool(flags & 0x1000), "throw": bool(flags & 0x60 and flags & 2 and not flags & 1),
                         "cannot_be_hit": " ".join("%d-%d:%s" % (a + 1, a + b + 1, "all" if c == 127 else "part") for a, b, c in safe)})
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "moves.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("%d attack windows in %d motions" % (len(rows), len({r["motion"] for r in rows})))


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
