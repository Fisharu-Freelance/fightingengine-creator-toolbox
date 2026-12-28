"""Which voice file belongs to which animation, as a table.

  python kofmi_voices.py GAME.iso te OUTPUT.csv

Read from the move scripts (command "snd", bank 1 = the fighter's voice) and the sound list in the Japanese sound file; the
numbers are the same in both languages. Columns: action = animation number, input (from the move table), frame (from 1),
voice = number of the .wav file, chance in percent, ko = 1: at a knockout the KO cry (last row) is played instead.
"""
import csv
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kofmi_code import Program
from kofmi_disc import Disc
from kofmi_model import find
from kofmi_moves import Fighter, script
from kofmi_pack import Archive, parts


def voice_files(P):
    """{the game's voice number: sample number}. A sequence plays a note, a note picks a sample (50 bytes per note)."""
    head = next(x for x in P.values() if x[:8] == b"IECSsreV" and b"IECSbteS" in x)
    seq = next(x for x in P.values() if x[:8] == b"IECSsreV" and b"IECSqseS" in x)
    q = seq[seq.index(b"IECSqseS"):]
    o = struct.unpack_from("<I", q, 0x24)[0]                # second list = voice
    n = struct.unpack_from("<I", q, o)[0] + 1
    h = head[head.index(b"IECSbteS"):]
    first = h.index(b"\x0a\xff\xff\x01\x0f\xff\x80") - 9
    out = {}
    for i, at in enumerate(struct.unpack_from("<%dI" % n, q, o + 16)):
        if at != 0xFFFFFFFF:
            out[i] = struct.unpack_from("<H", h, first + 50 * q[at + 19])[0]
    return out


def main():
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    iso, code, path = sys.argv[1:]
    ar = Archive(Disc(iso))
    files = voice_files(parts(ar.read(next(n for n in ar.order if n.startswith("se_p") and n[6:] == code + ".pak"))))
    inputs = {int(r["anim"]): r["input"] for r in Fighter(ar, Program(iso), code).rows() if r["input"]}
    P, rows = parts(ar.read(find(ar, code, "00a"))), []
    for a in sorted(P):
        for f, name, _, p in script(P[a]):
            if name == "snd" and p[1] == 1 and p[0] in files:
                rows.append([a, inputs.get(a, ""), f + 1, files[p[0]], p[3], int(bool(p[2] & 2))])
    rows.append(["ko", "", "", files[7], 100, 0])           # SePlay(263) in anmcmd_sndset
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow("action input frame voice chance ko".split())
        w.writerows(rows)
    print("%d rows written to %s; voice files without a move: %s" % (len(rows), path, sorted(set(files.values()) - {r[3] for r in rows})))


if __name__ == "__main__":
    main()
