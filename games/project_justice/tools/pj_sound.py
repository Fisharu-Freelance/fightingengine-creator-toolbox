"""Project Justice: a fighter's voice as .wav files. Layout: format.md, "Sounds".

    python pj_sound.py "<...(Track 3).bin>" 22 OUTPUT_FOLDER       numbers of the fighters: NAMES in pj_read.py

YPLPACK.AFS holds one Capcom sound pack ("DTPK") per fighter. Written is one file per voice number the program asks for (voice_00.wav ...);
numbers that point to the pack's silent sample are left out. 4-bit Yamaha ADPCM, 22050 Hz.
"""
import os
import struct
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pj_read import NAMES, Disc                                 # noqa: E402

STEP = (230, 230, 230, 230, 307, 409, 512, 614)


def adpcm(b):
    """AICA ADPCM -> list of 16-bit values, low half of each byte first"""
    out, value, step = [], 0, 127
    for x in b:
        for n in (x & 15, x >> 4):
            d = step * (2 * (n & 7) + 1) >> 3
            value = max(-32768, min(32767, value + (-d if n & 8 else d)))
            step = max(127, min(24576, step * STEP[n & 7] >> 8))
            out.append(value)
    return out


def pack(p):
    """{voice number: (sample number, bytes)}"""
    if p[:4] != b"DTPK":
        raise SystemExit("no DTPK sound pack")
    head = struct.unpack_from("<16I", p, 0)
    seq, tone, table = head[11], head[12], head[15]
    count = struct.unpack_from("<I", p, table)[0] + 1
    samples = []
    for k in range(count):
        a, _, _, size = struct.unpack_from("<4I", p, table + 4 + 16 * k)
        samples.append(p[a & 0xFFFFFF:(a & 0xFFFFFF) + size])
    first = p.index(b"\x00\x80", tone)
    program = {}
    for k in range(256):
        q = first + 0x40 * k
        if q + 4 > table or p[q] != k:
            break
        program[k] = p[q + 2]
    n = struct.unpack_from("<I", p, seq + 12)[0]
    out = {}
    for i, o in enumerate(struct.unpack_from("<%dI" % (n + 1), p, seq + 16)):
        e = p[seq + o:seq + o + 6]
        s = program.get(e[2]) if e[:2] == b"\xc0\xdf" else None
        if s:
            out[i] = s, samples[s]
    return out


def main(a):
    if len(a) != 3:
        raise SystemExit(__doc__)
    b, n = Disc(a[0]).file("YPLPACK.AFS"), int(a[1])
    at, size = struct.unpack_from("<2I", b, 8 + 8 * n)
    os.makedirs(a[2], exist_ok=True)
    for i, (s, data) in pack(b[at:at + size]).items():
        v = adpcm(data)
        with wave.open(os.path.join(a[2], "voice_%02d.wav" % i), "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(22050)
            w.writeframes(struct.pack("<%dh" % len(v), *v))
        print("voice %2d  sample %2d  %.2f s  loudest %d" % (i, s, len(v) / 22050, max(map(abs, v))))
    print(NAMES[n])


if __name__ == "__main__":
    main(sys.argv[1:])
