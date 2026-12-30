"""Step 4: the fighter's voice as .wav files, and which move calls which file.

  python bre_voice.py raw/ali/3000.xwb OUTPUT_FOLDER
  python bre_voice.py raw/ali/3000.xwb OUTPUT_FOLDER --calls GAME.iso raw/ali/0000.seq       also voices.csv: action, form, frame, file

Works on eng/game/3000.xwb (hits, blocks, steps of all fighters), 3001.xwb (announcer) and eng/cmn/3000.xwb (menus) too.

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


STEP = [7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143, 157, 173, 190, 209,
        230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024,
        3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086,
        29794, 32767]
TURN = (-1, -1, -1, -1, 2, 4, 6, 8)


def adpcm(b):
    """Xbox ADPCM, one channel: blocks of 36 bytes, 4 with the start value and 32 with 64 samples of 4 bits (IMA)."""
    out = []
    for at in range(0, len(b) - 35, 36):
        now, i = struct.unpack_from("<hB", b, at)
        i = min(i, 88)
        for x in b[at + 4:at + 36]:
            for n in (x & 15, x >> 4):
                d = STEP[i] >> 3
                d += (STEP[i] if n & 4 else 0) + (STEP[i] >> 1 if n & 2 else 0) + (STEP[i] >> 2 if n & 1 else 0)
                now = max(-32768, min(32767, now - d if n & 8 else now + d))
                i = max(0, min(88, i + TURN[n & 7]))
                out.append(now)
    return struct.pack("<%dh" % len(out), *out)


def convert(xwb, outdir, name="voice"):
    """Returns (written, list of skipped sounds with the reason)."""
    with open(need_file(xwb, "sound file"), "rb") as f:
        b = f.read()
    if b[:4] != b"WBND" or struct.unpack_from("<I", b, 4)[0] not in (2, 3):
        raise Problem("%s is not a sound bank of this game" % os.path.basename(xwb))
    _, _, entries, size, _, _, data, _ = struct.unpack_from("<8I", b, 8)
    os.makedirs(outdir, exist_ok=True)
    done, skipped = 0, []
    for i in range(size // 24):
        _, fmt, at, length, _, _ = struct.unpack_from("<6I", b, entries + 24 * i)
        sound, packed = b[data + at:data + at + length], fmt & 3 == 1 and fmt >> 2 & 7 == 1
        if fmt & 3 and not packed:
            skipped.append("sound %d: compressed (kind %d), not supported" % (i, fmt & 3))
            continue
        with wave.open(os.path.join(outdir, "%s_%02d.wav" % (name, i)), "wb") as w:
            w.setnchannels(fmt >> 2 & 7)
            w.setsampwidth(2 if fmt >> 31 or packed else 1)
            w.setframerate(fmt >> 5 & 0x3FFFF)
            w.writeframes(adpcm(sound) if packed else sound)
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


def effect_calls(seq_path):
    """[{action, frame, kind, number}] of the sounds that are not a voice. kind 0: number = file of game/3000.xwb; the program picks the file for
    the others: 1 being hit, 2 swing of an attack (0 small, 1 middle, 2 big), 5 dash, 8 step, 9 fall to the floor."""
    from bre_moves import Seq
    s, out = Seq(seq_path), []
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
            elif h[:2] == b"\x24\x17" and h[2] in (0, 1, 2, 5, 8, 9) and h[3] == 0 and b[o + 5] < 2:
                row = dict(action=n, frame=now + 1, kind=h[2], number=b[o + 4])
                if row not in out[-4:]:
                    out.append(row)
    return out


def write_calls(rows, folder, name="voices.csv"):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def effects(iso, seq, xwb, sounds, tables):
    from bre_disc import Disc
    if not os.path.exists(xwb):
        with open(xwb, "wb") as f:
            f.write(Disc(iso).read("eng/game/3000.xwb"))
    rows = effect_calls(seq)
    write_calls(rows, tables, "effects.csv")
    return convert(xwb, sounds, "effect")[0], len(rows)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("xwb", help="sound bank, 3000.xwb")
    a.add_argument("outdir", help="folder to write to")
    a.add_argument("--calls", nargs=2, metavar=("ISO", "SEQ"), help="also write voices.csv; the fighter's folder name tells who it is")
    a.add_argument("--effects", nargs=2, metavar=("ISO", "SEQ"), help="instead: the sounds of hits, swings and steps, and effects.csv: which action calls which (xwb: any new file name)")
    a = a.parse_args()
    if a.effects:
        n, rows = effects(a.effects[0], a.effects[1], a.xwb, a.outdir, a.outdir)
        return print("%d effects, effects.csv: %d calls" % (n, rows))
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
