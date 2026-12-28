"""Look inside a disc image (.iso) of KOF: Maximum Impact (PlayStation 2) and copy files out of it.

  python kofmi_disc.py list GAME.iso                     every file with its place and size
  python kofmi_disc.py copy GAME.iso OUTPUT_FOLDER NAME  copy the files whose name contains NAME

The disc image is only ever opened for reading.
"""
import os
import struct
import sys


class Disc:
    def __init__(self, path):
        self.f = open(path, "rb")
        self.f.seek(16 * 2048)
        pvd = self.f.read(2048)
        if pvd[1:6] != b"CD001":
            raise SystemExit("this is not a plain .iso disc image")
        self.volume = pvd[40:72].decode("latin1").strip()
        self.files = {}
        lba, size = struct.unpack_from("<I", pvd, 158)[0], struct.unpack_from("<I", pvd, 166)[0]
        self._walk(lba, size, "")

    def _walk(self, lba, size, path):
        d = self.raw(lba * 2048, size)
        o = 0
        while o < len(d):
            n = d[o]
            if n == 0:
                o = (o // 2048 + 1) * 2048
                continue
            at, z = struct.unpack_from("<I", d, o + 2)[0], struct.unpack_from("<I", d, o + 10)[0]
            name = d[o + 33:o + 33 + d[o + 32]]
            if name not in (b"\0", b"\1"):
                name = path + name.decode("latin1").split(";")[0]
                if d[o + 25] & 2:
                    self._walk(at, z, name + "/")
                else:
                    self.files[name] = (at * 2048, z)
            o += n

    def raw(self, at, size):
        self.f.seek(at)
        return self.f.read(size)

    def read(self, name, start=0, size=None):
        at, z = self.files[name]
        return self.raw(at + start, z - start if size is None else size)


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("list", "copy") or (a[0] == "copy" and len(a) != 4):
        raise SystemExit(__doc__)
    disc = Disc(a[1])
    if a[0] == "list":
        print("volume %s, %d files" % (disc.volume, len(disc.files)))
        for n, (at, z) in disc.files.items():
            print("%10x %10d  %s" % (at, z, n))
        return
    os.makedirs(a[2], exist_ok=True)
    for n in disc.files:
        if a[3].lower() in n.lower():
            with open(os.path.join(a[2], os.path.basename(n)), "wb") as f:
                f.write(disc.read(n))
            print("copied", n)


if __name__ == "__main__":
    main()
