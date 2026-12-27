"""Step 4: the fighter's voice as .wav files, and which move calls which file.

  python bre_voice.py raw/ali/3000.xwb OUTPUT_FOLDER
  python bre_voice.py raw/ali/3000.xwb OUTPUT_FOLDER --calls GAME.iso raw/ali/0000.seq       also voices.csv: action, form, frame, file

A script calls a voice by a number (step 24 17 0b). The program has one list per fighter, in alphabetical order, that turns it into the place in
the sound bank. Read from the program; which sounds the program itself plays for pain and knockout is not known.
"""
import argparse
import csv
import os
import struct
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bre_common import Problem, need_file, run


def convert(xwb, outdir):
    """Returns (written, list of skipped sounds with the reason)."""
    with open(need_file(xwb, "sound file"), "rb") as f:
        b = f.read()
    if b[:4] != b"WBND" or struct.unpack_from("<I", b, 4)[0] != 3:
        raise Problem("%s is not a sound bank of this game" % os.path.basename(xwb))
    _, _, entries, size, _, _, data, _ = struct.unpack_from("<8I", b, 8)
    os.makedirs(outdir, exist_ok=True)
    done, skipped = 0, []
    for i in range(size // 24):
        _, fmt, at, length, _, _ = struct.unpack_from("<6I", b, entries + 24 * i)
        if fmt & 3:
            skipped.append("sound %d: compressed (kind %d), not supported" % (i, fmt & 3))
            continue
        with wave.open(os.path.join(outdir, "voice_%02d.wav" % i), "wb") as w:
            w.setnchannels(fmt >> 2 & 7)
            w.setsampwidth(2 if fmt >> 31 else 1)
            w.setframerate(fmt >> 5 & 0x3FFFF)
            w.writeframes(b[data + at:data + at + length])
        done += 1
    return done, skipped


LISTS, LOADED = 0x9A95CC, 0x10440                               # default.xbe: 17 pointers to the lists; memory address minus place in the file
FIGHTERS = "ali bak bus chr fan gad gan jen koh lon mar she stu uli ura xio yug".split()
PLAY = struct.pack("<I", 0xBA0)
FORM = {b"\x24\x07\x07\x08": "beast", b"\x24\x07\x08\x08": "human"}    # the step before: who says it


def numbers(program, code):
    """{number in the scripts: file number} of one fighter. After the 17 pointers come a zero and 17 numbers: each fighter's first sound."""
    at = [p - LOADED for p in struct.unpack_from("<17I", program, LISTS)]
    if code not in FIGHTERS or not all(LISTS - 0x2000 < p < LISTS for p in at):
        raise Problem("the voice lists are not where they are in the European version")
    k = FIGHTERS.index(code)
    end = min([p for p in at if p > at[k]] + [LISTS])
    first = struct.unpack_from("<i", program, LISTS + 72 + 4 * k)[0]
    return {i: x - first for i, x in enumerate(struct.unpack_from("<%di" % ((end - at[k]) // 4), program, at[k])) if x >= first}


def calls(seq_path, program, code):
    """[{action, form, frame, voice}]: frame counts from 1. Only the first version of a move with several."""
    from bre_moves import Seq
    s, table, out = Seq(seq_path), numbers(program, code), []
    b = s.b
    for n in range(len(s.actions)):
        at, end = s.span(n)
        now = clips = 0
        for o in range(at, min(end, len(b) - 16), 4):
            h = b[o:o + 4]
            if h == b"\x04\x02\x02\x3f" and b[o + 8:o + 16] == b"\x01\x3c\0\0" + PLAY:
                clips, now = clips + 1, 0
                if clips > 1:
                    break
            elif h[:2] == b"\x01\0" and s.u16(o + 2) < 0x400:
                now += s.u16(o + 2)
            elif h == b"\x24\x17\x0b\0" and b[o + 5] == 2 and b[o + 4] in table:
                out.append(dict(action=n, form=FORM.get(b[o - 4:o], "any"), frame=now + 1, voice=table[b[o + 4]]))
    return out


def write_calls(rows, folder):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "voices.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["action", "form", "frame", "voice"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("xwb", help="sound bank, 3000.xwb")
    a.add_argument("outdir", help="folder to write to")
    a.add_argument("--calls", nargs=2, metavar=("ISO", "SEQ"), help="also write voices.csv; the fighter's folder name tells who it is")
    a = a.parse_args()
    n, skipped = convert(a.xwb, a.outdir)
    print("%d sounds written to %s" % (n, a.outdir))
    print("\n".join(skipped)) if skipped else None
    if a.calls:
        from bre_disc import Disc
        rows = calls(a.calls[1], Disc(a.calls[0]).read("default.xbe"), os.path.basename(os.path.dirname(os.path.abspath(a.calls[1]))))
        write_calls(rows, a.outdir)
        print("voices.csv: %d calls" % len(rows))


if __name__ == "__main__":
    run(main)
