"""Step 4: the fighter's voice as .wav files.

  python bre_voice.py raw/ali/3000.xwb OUTPUT_FOLDER
"""
import argparse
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


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("xwb", help="sound bank, 3000.xwb")
    a.add_argument("outdir", help="folder to write to")
    a = a.parse_args()
    n, skipped = convert(a.xwb, a.outdir)
    print("%d sounds written to %s" % (n, a.outdir))
    print("\n".join(skipped)) if skipped else None


if __name__ == "__main__":
    run(main)
