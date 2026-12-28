"""Voice and move sounds of a fighter as .wav.

  python kofmi_sound.py GAME.iso OUTPUT_FOLDER te             the USA version's voices (English where the game has them)
  python kofmi_sound.py GAME.iso OUTPUT_FOLDER te --japanese  the other sound file of the disc

The number in the file name is the sample's place in the sound bank.
"""
import argparse
import os
import struct
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kofmi_disc import Disc
from kofmi_pack import Archive, parts

FILTER = [(0, 0), (60, 0), (115, -52), (98, -55), (122, -60)]


def adpcm(d):
    """PlayStation ADPCM: 16 bytes -> 28 samples"""
    out, a, b = [], 0, 0
    for o in range(0, len(d) - 15, 16):
        shift, f = d[o] & 15, d[o] >> 4
        if d[o + 1] == 7 or f > 4:
            break
        p, q = FILTER[f]
        for c in d[o + 2:o + 16]:
            for n in (c & 15, c >> 4):
                s = ((n - 16 if n > 7 else n) << 12 >> shift) + ((a * p + b * q + 32) >> 6)
                b, a = a, max(-32768, min(32767, s))
                out.append(a)
        if d[o + 1] & 1:
            break
    return np.array(out, "<i2")


def bank(head, data):
    """[(number, sample rate, sound data)]"""
    p = head.find(b"IECSigaV")
    if p < 0:
        raise ValueError("no sample list in the sound bank")
    n = struct.unpack_from("<I", head, p + 12)[0] + 1
    s = []
    for i, o in enumerate(struct.unpack_from("<%dI" % n, head, p + 16)):
        if o != 0xFFFFFFFF:
            at, rate = struct.unpack_from("<IH", head, p + o)
            s.append((at, i, rate))
    ends = sorted({x[0] for x in s} | {len(data)})
    return [(i, r, data[at:next(e for e in ends if e > at)]) for at, i, r in s if at < len(data)]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("iso")
    a.add_argument("outdir")
    a.add_argument("code")
    a.add_argument("--japanese", action="store_true")
    a = a.parse_args()
    ar = Archive(Disc(a.iso))
    end = a.code + (".pak" if a.japanese else "_u.pak")
    name = next((n for n in ar.order if n.startswith("se_p") and n[6:] == end), None)
    if not name:
        raise SystemExit("ERROR: no sound file for " + a.code)
    P = list(parts(ar.read(name)).values())
    head = next(x for x in P if x[:8] == b"IECSsreV")
    body = max(P, key=len)
    os.makedirs(a.outdir, exist_ok=True)
    n = 0
    for i, rate, raw in bank(head, body):
        pcm = adpcm(raw)
        if len(pcm):
            with wave.open(os.path.join(a.outdir, "%s_%03d.wav" % (a.code, i)), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes(pcm.tobytes())
            n += 1
    print("%d sounds from %s written to %s" % (n, name, a.outdir))


if __name__ == "__main__":
    main()
