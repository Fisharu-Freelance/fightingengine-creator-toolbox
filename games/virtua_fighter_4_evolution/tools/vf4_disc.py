"""Virtua Fighter 4 Evolution (PS2, SLUS-20616): lists and unpacks the disc. The .CVM containers are plain ISO volumes inside the ISO.

    python vf4_disc.py "<game>.iso" [TEXT]                 files with TEXT in their path (size, path)
    python vf4_disc.py "<game>.iso" TEXT --to FOLDER       unpack them (into a folder with enough space)
"""
import os
import struct
import sys

SEC = 2048


class Disc:
    def __init__(self, path):
        self.f = open(path, "rb")
        self.files = {}
        self.volume(0, "")
        for p, (at, size) in list(self.files.items()):
            if p.upper().endswith(".CVM"):
                for k in range(16, 64):                         # the inner volume descriptor lies a few sectors into the container
                    if self.at(at + k * SEC, 6)[1:6] == b"CD001":
                        self.volume(at + (k - 16) * SEC, p + ":")
                        break

    def at(self, offset, size):
        self.f.seek(offset)
        return self.f.read(size)

    def volume(self, base, prefix):
        v = self.at(base + 16 * SEC, SEC)
        if v[1:6] == b"CD001":
            self.folder(base, struct.unpack_from("<I", v, 158)[0], struct.unpack_from("<I", v, 166)[0], prefix + "/")

    def folder(self, base, sector, size, path):
        b, i = self.at(base + sector * SEC, size), 0
        while i < len(b):
            n = b[i]
            if not n:
                i = (i // SEC + 1) * SEC
                continue
            e = b[i:i + n]
            name, where, length = e[33:33 + e[32]], struct.unpack_from("<I", e, 2)[0], struct.unpack_from("<I", e, 10)[0]
            if name not in (b"\0", b"\1"):
                name = name.decode("latin-1").split(";")[0]
                if e[25] & 2:
                    self.folder(base, where, length, path + name + "/")
                else:
                    self.files[path + name] = (base + where * SEC, length)
            i += n

    def read(self, path):
        return self.at(*self.files[path])


def main(args):
    to = None
    if "--to" in args:
        i = args.index("--to")
        to = args[i + 1]
        del args[i:i + 2]
    if not args:
        raise SystemExit(__doc__)
    d = Disc(args[0])
    for p, (_, size) in d.files.items():
        if len(args) < 2 or args[1].lower() in p.lower():
            print("%11d  %s" % (size, p))
            if to:
                q = os.path.join(to, *[x.strip(":") for x in p.split("/") if x.strip(":")])
                os.makedirs(os.path.dirname(q), exist_ok=True)
                with open(q, "wb") as f:
                    f.write(d.read(p))


if __name__ == "__main__":
    main(sys.argv[1:])
