"""Step 5: the move table. Active frames, level, limb and power of every attack, special inputs and strings.

  python bre_moves.py raw/ali/0000.seq OUTPUT_FOLDER                moves.csv, inputs.csv, strings.csv
  python bre_moves.py raw/ali/0000.seq --show 144                   print the script of action 144 (for research)

The .mot of the fighter must lie beside the .seq, and the shared one in ../cmn, to fill in the clip lengths.
"""
import argparse
import csv
import math
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bre_clips import Mot
from bre_common import Problem, need_file, role_name, run

# Bits of the attack word, bit 0 first. The names come from a table in the game's own program.
FLAGS = ("REPLAY BDRIVE BIT2 POW_W POW_M POW_S LOW MIDDLE HIGH PUNCH KICK THROW OIUCHI SPECIAL NOGUARD TDOWN COUNTER BREAK COMBO "
         "DOWN YORO BUTT UKI FURI KORO REACH_L TATA HENSIN BEAST FREEZE CANCEL ATKCAN").split()
WEIGHT = 650                                                     # of the one who is hit; Alice's (bre_stats.py)
PLAY = struct.pack("<I", 0xBA0)                                  # script routine "play this clip", the same in all fighters
DIRECTIONS = {1: "6", 2: "4", 4: "8", 5: "9", 6: "7", 8: "2", 9: "3", 10: "1"}
BUTTONS = ((0x10, "P"), (0x20, "K"), (0x40, "B"), (0x200, "G"))
TABLE = 0x30


class Seq:
    def __init__(self, path):
        with open(need_file(path, "script file"), "rb") as f:
            self.b = f.read()
        if self.b[0x18:0x1F] != b"chr_tbl":
            raise Problem("%s is not a fighter script (use 0000.seq)" % os.path.basename(path))
        self.actions, at = [], TABLE
        while self.u32(at) != 0xFFFFFFFF:
            self.actions.append(self.u32(at))
            at += 4
        self.starts = sorted(set(self.actions)) + [len(self.b)]

    def u32(self, o):
        return struct.unpack_from("<I", self.b, o)[0]

    def u16(self, o):
        return struct.unpack_from("<H", self.b, o)[0]

    def span(self, n):
        t = self.actions[n]
        return t, min(self.starts[self.starts.index(t) + 1], t + 1500)


def read_attack(s, n, clips):
    b = s.b
    at, end = s.span(n)
    clip = attr = None
    active, limbs, power, push = [], [], [], []
    for o in range(at, min(end, len(b) - 12), 4):
        h = b[o:o + 4]
        if h == b"\x04\x02\x02\x3f" and b[o + 8:o + 12] == b"\x01\x3c\0\0" and b[o + 12:o + 16] == PLAY and clip is None:
            clip = s.u32(o + 4)
        elif h == b"\x24\x1a\x12\0" and attr is None:
            attr = s.u32(o + 4)
        elif h[0] == 0x21 and h[2:] == b"\0\x26":
            p, q = s.u16(o + 4), s.u16(o + 6)
            if h[1] == 7:
                active.append((p, q - 1))                        # the script names the first frame after the hit
            elif h[1] == 4:
                limbs.append("%s:%d" % (role_name(p), q))
            elif h[1] == 5:
                power.append("%d/%d" % (p, q))
            elif h[1] == 6:
                push.append(p)
    if attr is None and not active:
        return None
    source, frames = "", ""
    if clip is not None:
        for source, m in clips:
            c = m.clip(clip)
            if c:
                frames = c["frames"]
                break
        else:
            source = "missing"
    names = [f for i, f in enumerate(FLAGS) if attr and attr >> i & 1]
    cancel = (["command"] if "ATKCAN" in names else []) + (["G"] if {"CANCEL", "SPECIAL"} <= set(names) else [])   # see system_mechanics.md, Cancels
    check = []
    if not frames:
        check.append("clip not found")
    if not active:
        check.append("no active frames found")
    if len(active) > 1 or len(power) > 1:
        check.append("several hits: check by hand")
    if frames and active and max(q for _, q in active) > frames:
        check.append("active frames past the end of the clip")
    if any(p > q for p, q in active):
        check.append("active frames look wrong")
    return dict(action=n, clip=clip if clip is not None else "", clip_file="%s_%04d" % (source, clip) if frames else "", clip_frames=frames,
                form="beast" if "BEAST" in names else "human", level="+".join(f.lower() for f in names if f in ("LOW", "MIDDLE", "HIGH")),
                limb="+".join(f.lower() for f in names if f in ("PUNCH", "KICK", "THROW")),
                active=" ".join("%d-%d" % a for a in active), power=" ".join(power),
                push=" ".join("0x%04x" % p for p in push), launch_m=" ".join("%.2f/%.2f" % launch(p) for p in push) if {"UKI", "FURI", "DOWN"} & set(names) else "", cancel="+".join(cancel), flags=" ".join(names),
                hit_bones_radius=" ".join(limbs), check="; ".join(check))


def launch(push, weight=WEIGHT, combo=1):
    """Height and distance in metres of a launch (flags UKI, FURI, DOWN), first hit of a combo. From the program, address 4b3d0; not measured in the running game."""
    push = push or 0x4000                                        # the program's default
    a = (abs(push if push < 0x8000 else push - 0x10000) * 6 // 8 + 0x2000) * (65 - combo) / 64 * 2 * math.pi / 0x10000
    k = 4800 / (4000 + weight)
    up, back = -1.015625 * math.cos(a) * k, 0.390625 * math.sin(a) * k
    return (max(up, 0) ** 2 / (2 * 0.048828) * 0.1, abs(back) * max(up, 0) * 2 / 0.048828 * 0.1)


def button(v):
    d = v & 15
    return (DIRECTIONS.get(d, "?") if d else "") + "+".join(n for k, n in BUTTONS if v & k)


def find_lists(s):
    m = re.search(rb"\x09\x08\x02\x3f(....)\x04\x02\x66\x00\x88\x07\0\0\x02\0\0\0\x09\x08\x02\x3f(....)\x04\x02\x66\x00\xfc\x04\0\0\x02\0\0\0", s.b, re.S)
    if not m:
        raise Problem("the input tables were not found in this script")
    return [struct.unpack("<I", g)[0] for g in m.groups()]


def read_inputs(s, at):
    out = []
    while s.u32(at + 16) and s.u32(at + 16) < len(s.b):
        q, steps = s.u32(at + 16), []
        for _ in range(8):                                       # a step: 1, window, kind, mask, value
            if s.u16(q) != 1:
                break
            steps.append((s.u16(q + 2), button(s.u16(q + 8))))
            q += 10
        out.append(dict(action=s.u16(at + 4), input=" ".join(x for _, x in steps), windows=" ".join(str(w) for w, _ in steps)))
        at += 20
    return out


def read_strings(s, at):
    out, unread, seen, k = [], 0, set(), 0
    while at < s.u32(at) < len(s.b):
        q = s.u32(at)
        at += 4
        k += 1
        if q in seen:
            continue
        seen.add(q)
        start, path, window, need = [], [], ("", ""), []
        while True:
            op = s.u16(q)
            if op == 0:
                break
            if op == 1:
                n = s.u16(q + 2)
                if n & 0x4000:                                   # several moves can start this list
                    n &= 0xFF
                    start = [str(s.u16(q + 4 + 2 * i)) for i in range(n)]
                    q += 4 + 2 * n
                else:
                    start = [str(n)]
                    q += 4
            elif op == 4:
                window = struct.unpack_from("<2h", s.b, q + 2)
                q += 6
            elif op == 2:
                need.append(button(s.u16(q + 8)))
                q += 10
            elif op == 3:
                a = s.u16(q + 2) & 0x1FFF
                out.append(dict(list=k - 1, start_actions=" ".join(start), after=" ".join(path), input=" ".join(need),
                                window_a=window[0], window_b=window[1], action=a))
                path.append(str(a))
                window, need = ("", ""), []
                q += 4
            else:
                unread += 1
                break
    return out, unread


def _write(path, rows):
    if rows:
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(rows[0]))
            w.writeheader()
            w.writerows(rows)


def convert(seq, outdir):
    s = Seq(seq)
    here = os.path.dirname(os.path.abspath(seq))
    clips = [(os.path.basename(p), Mot(os.path.join(p, "0000.mot"))) for p in (here, os.path.join(os.path.dirname(here), "cmn"))
             if os.path.isfile(os.path.join(p, "0000.mot"))]
    os.makedirs(outdir, exist_ok=True)
    rows, seen = [], set()
    for n, t in enumerate(s.actions):
        if t in seen or not 0 < t < len(s.b):
            continue
        seen.add(t)
        r = read_attack(s, n, clips)
        if r:
            rows.append(r)
    _write(os.path.join(outdir, "moves.csv"), rows)
    res = dict(rows=rows, attacks=len(rows), check=sum(bool(r["check"]) for r in rows), inputs=0, strings=0, unread=0, notes=[])
    try:
        strings, inputs = find_lists(s)
        i = read_inputs(s, inputs)
        t, unread = read_strings(s, strings)
        _write(os.path.join(outdir, "inputs.csv"), i)
        _write(os.path.join(outdir, "strings.csv"), t)
        res.update(inputs=len(i), strings=len(t), unread=unread)
    except Problem as e:
        res["notes"].append(str(e))
    return res


def show(s, n):
    """A rough listing. Only a few operations are understood."""
    if not 0 <= n < len(s.actions):
        raise Problem("there is no action %d (0 to %d)" % (n, len(s.actions) - 1))
    at, end = s.span(n)
    known = {b"\x01\x32": "jump", b"\x01\x33": "jump if", b"\x01\x34": "jump if not", b"\x01\x3c": "call"}
    ops = {4: "touch: bone, radius", 5: "power", 6: "push direction", 7: "active: first, first after"}
    o = at
    while o < end:
        h, t = s.b[o:o + 4], ""
        size = 4
        if h[:2] in known:
            t, size = "%s 0x%x" % (known[h[:2]], s.u32(o + 4)), 8
        elif h[:2] == b"\x01\0":
            t = "wait %d" % s.u16(o + 2)
        elif h == b"\x04\x02\x02\x3f":
            t, size = "value %d" % s.u32(o + 4), 8
        elif h == b"\x24\x1a\x12\0":
            t, size = "attack word 0x%x" % s.u32(o + 4), 8
        elif h[0] == 0x21 and h[2:] == b"\0\x26" and h[1] in ops:
            t, size = "%s = %d, %d" % (ops[h[1]], s.u16(o + 4), s.u16(o + 6)), 8
        print("0x%05x  %-17s %s" % (o, s.b[o:o + size].hex(" ", 4), t))
        o += size


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("seq", help="script file, 0000.seq")
    a.add_argument("outdir", nargs="?", help="folder to write to")
    a.add_argument("--show", type=int, metavar="ACTION", help="print one action's script instead")
    a = a.parse_args()
    if a.show is not None:
        return show(Seq(a.seq), a.show)
    if not a.outdir:
        raise Problem("give an output folder, or --show ACTION")
    r = convert(a.seq, a.outdir)
    print("%d attacks (%d marked 'check'), %d special inputs, %d string steps, %d string lists not read" %
          (r["attacks"], r["check"], r["inputs"], r["strings"], r["unread"]))
    print("\n".join(r["notes"])) if r["notes"] else None


if __name__ == "__main__":
    run(main)
