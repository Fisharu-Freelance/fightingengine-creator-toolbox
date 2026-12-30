"""Open the packed files inside ALL.AFS, the big archive on the disc of KOF: Maximum Impact.

  python kofmi_pack.py list GAME.iso [WORD]                files in the archive whose name contains WORD
  python kofmi_pack.py unpack GAME.iso OUTPUT_FOLDER NAME  one .pak file, each part unpacked as NAME_<number>.<kind>

A .pak file: 4 letters, a number, 0, number of parts, then one offset per part (0 = empty).
A part that starts with "PK 00 xx" is packed: xx = 0 not at all, 2 = LZ (all others on this disc).
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kofmi_disc import Disc


def unlz(d, o, size):
    """The game's Decode_LZS. Flag bits come from the top of a byte: 1 = one plain byte; 01 = long copy; 00 = short copy."""
    out = bytearray()
    flags = d[o]
    o += 1
    left = 8

    def bit():
        nonlocal flags, left, o
        if not left:
            flags, left = d[o], 8
            o += 1
        left -= 1
        return (flags >> left) & 1

    while True:
        if bit():
            out.append(d[o])
            o += 1
            continue
        if bit():
            w = d[o] << 8 | d[o + 1]
            o += 2
            back, n = 2048 - (w >> 5), (w & 31) + 2
            if n == 2:
                n = d[o] + 1
                o += 1
                if n == 1:
                    break
        else:
            n = bit() << 1
            n = (n | bit()) + 2
            back = 256 - d[o]
            o += 1
        for _ in range(n):
            out.append(out[-back])
    if len(out) != size:
        raise ValueError("unpacked %d bytes instead of %d" % (len(out), size))
    return bytes(out)


def unpack(d, o=0):
    if d[o:o + 3] != b"PK\0":
        return d[o:]
    kind, size = d[o + 3], struct.unpack_from("<I", d, o + 4)[0]
    if kind == 0:
        return d[o + 16:o + 16 + size]
    if kind == 2:
        return unlz(d, o + 16, size)
    raise ValueError("packing method %d is not known" % kind)


def offsets(d):
    n = struct.unpack_from("<I", d, 12)[0]
    return struct.unpack_from("<%dI" % n, d, 16)


def parts(d):
    """{number: bytes} of a .pak file."""
    if d[:3] == b"PK\0":
        return {0: unpack(d)}
    offs = offsets(d)
    ends = sorted({o for o in offs if o} | {len(d)})
    return {i: unpack(d[o:min(e for e in ends if e > o)]) for i, o in enumerate(offs) if o and o < len(d)}


class Archive:
    def __init__(self, disc, name="ALL.AFS"):
        self.disc, self.name = disc, name
        n = struct.unpack_from("<I", disc.read(name, 0, 8), 4)[0]
        t = disc.read(name, 8, 8 * (n + 1))
        e = [struct.unpack_from("<II", t, 8 * i) for i in range(n + 1)]
        nm = disc.read(name, *e[n])
        self.order = [nm[48 * i:48 * i + 32].split(b"\0")[0].decode("latin1") for i in range(n)]
        self.files = dict(zip(self.order, e))

    def read(self, name):
        return self.disc.read(self.name, *self.files[name])


def kind(b):
    return {b"UVDB": "uvd", b"TXTD": "txtd"}.get(b[:4], {0x10: "dff", 0x16: "txd", 0x1B: "anm"}.get(b[0] if len(b) > 12 and b[1:4] == b"\0\0\0" else -1, "bin"))


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("list", "unpack") or (a[0] == "unpack" and len(a) != 4):
        raise SystemExit(__doc__)
    arc = Archive(Disc(a[1]))
    if a[0] == "list":
        for i, n in enumerate(arc.order):
            if len(a) < 3 or a[2].lower() in n.lower():
                print("%4d %9d  %s" % (i, arc.files[n][1], n))
        return
    if a[3] not in arc.files:
        raise SystemExit("no file %s in the archive; use 'list'" % a[3])
    os.makedirs(a[2], exist_ok=True)
    for i, b in parts(arc.read(a[3])).items():
        n = "%s_%03d.%s" % (a[3].rsplit(".", 1)[0], i, kind(b))
        with open(os.path.join(a[2], n), "wb") as f:
            f.write(b)
        print(n, len(b))


if __name__ == "__main__":
    main()
