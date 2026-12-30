"""Fighter Maker (PlayStation): the fight sound bank to WAV.

    python fm_sound.py <disc folder> <out folder>

Reads MISC2/FIGHT.VH + FIGHT.VB (Sony VAB: 46 programs of one tone each, ADPCM). Writes sound_<program>.wav, 44100 Hz mono: the
program number is the number that the move records use (see moves.csv). The bank is shared by all fighters; the disc holds no
separate voice files. 44100 Hz = the game plays note 60 and every tone has its centre at 60.
"""
import os
import struct
import sys
import wave

FILTER = [(0, 0), (60, 0), (115, -52), (98, -55), (122, -60)]


def adpcm(d):
    a = b = 0
    out = []
    for p in range(0, len(d) - 15, 16):
        shift, f = d[p] & 15, FILTER[min(d[p] >> 4, 4)]
        if d[p + 1] == 7:                                         # end marker block, silent
            break
        for x in d[p + 2:p + 16]:
            for n in (x & 15, x >> 4):
                s = ((n - 16 if n > 7 else n) << 12 >> min(shift, 12)) + (a * f[0] + b * f[1] + 32) // 64
                s = max(-32768, min(32767, s))
                out.append(s)
                a, b = s, a
        if d[p + 1] & 1:
            break
    return struct.pack("<%dh" % len(out), *out)


def convert(disc, out):
    h = open(os.path.join(disc, "MISC2", "FIGHT.VH"), "rb").read()
    v = open(os.path.join(disc, "MISC2", "FIGHT.VB"), "rb").read()
    if h[:4] != b"pBAV":
        raise SystemExit("FIGHT.VH is not a VAB sound bank")
    count = struct.unpack_from("<H", h, 0x12)[0]
    tones, sizes = 0x20 + 128 * 16, 0x20 + 128 * 16 + count * 512
    size = [8 * s for s in struct.unpack_from("<256H", h, sizes)]
    os.makedirs(out, exist_ok=True)
    programs, lines = [i for i in range(128) if h[0x20 + 16 * i]], []
    for k, prog in enumerate(programs):
        number = struct.unpack_from("<H", h, tones + 512 * k + 22)[0]
        at = sum(size[:number])
        pcm = adpcm(v[at:at + size[number]])
        with wave.open(os.path.join(out, "sound_%02d.wav" % prog), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(44100)
            w.writeframes(pcm)
        lines.append((prog, len(pcm) / 88200))
    if sum(size) > len(v):
        raise SystemExit("FIGHT.VB is shorter than FIGHT.VH says")
    return ["%d sounds, %.1f seconds together, longest %.2f s" % (len(lines), sum(x[1] for x in lines), max(x[1] for x in lines))]


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    print("\n".join(convert(*sys.argv[1:3])))
