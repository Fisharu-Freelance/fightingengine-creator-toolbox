"""Street Fighter EX2 Plus (PlayStation, USA): voices and fight sounds to WAV.

    python ex2_sound.py <disc folder> <out folder> [fighter number in hex, 06 = Skullomania]

Reads PLSND/PxxS.PAC (voice in the fight), PLWSND/PxxW.PAC (after a win) and SND3/PLAY.PAC (hits, blocks, whiffs; shared by all).
A .PAC here = two offsets, then a Sony VAB header and its ADPCM data. The rate of each sound comes from its tone (centre note and shift).
"""
import os
import struct
import sys
import wave

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fighter_maker", "tools"))
from fm_sound import adpcm                                                         # noqa: E402

TONES = 0x20 + 128 * 16


def convert(pac, out, prefix):
    d = open(pac, "rb").read()
    a, b = struct.unpack_from("<2I", d)
    h, v = d[a:b], d[b:]
    if h[:4] != b"pBAV":
        raise SystemExit(pac + " holds no VAB sound bank")
    progs, _, count = struct.unpack_from("<3H", h, 0x12)
    size = [8 * x for x in struct.unpack_from("<256H", h, TONES + progs * 512)]
    os.makedirs(out, exist_ok=True)
    rows, seen = [], set()
    used = [i for i in range(128) if h[0x20 + 16 * i]]
    for k, prog in enumerate(used):
        for t in range(h[0x20 + 16 * prog]):
            tone = TONES + 512 * k + 32 * t
            center, shift, number = h[tone + 4], h[tone + 5], struct.unpack_from("<H", h, tone + 22)[0]
            if not 1 <= number <= count or number in seen:
                continue
            seen.add(number)
            rate = round(44100 * 2 ** ((60 - center + shift / 128) / 12))
            at = sum(size[:number])
            pcm = adpcm(v[at:at + size[number]])
            name = "%s_p%d_t%02d.wav" % (prefix, prog, t)
            with wave.open(os.path.join(out, name), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes(pcm)
            rows.append((name, rate, len(pcm) / 2 / rate))
    short = sum(size) - len(v)
    print("%s: %d of %d sounds, %.1f seconds%s" % (prefix, len(rows), count, sum(r[2] for r in rows),
                                                 ", WARNING: file %d bytes shorter than its table" % short if short > 0 else ""))
    return rows


def main(disc, out, who="06"):
    rows = []
    for folder, letter, name in (("PLSND", "S", "voice"), ("PLWSND", "W", "win")):
        rows += convert(os.path.join(disc, folder, "P%s%s.PAC" % (who.upper(), letter)), out, name)
    rows += convert(os.path.join(disc, "SND3", "PLAY.PAC"), out, "shared")
    with open(os.path.join(out, "index.csv"), "w", encoding="utf-8") as f:
        f.write("file,rate,seconds\n" + "".join("%s,%d,%.3f\n" % r for r in rows))


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
