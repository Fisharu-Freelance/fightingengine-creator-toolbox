"""Fighter Maker (PlayStation): list and extract the files of the disc image. Read-only on the image.

    python fm_disc.py list    "<...Track 1).bin>"
    python fm_disc.py extract "<...Track 1).bin>" <out folder> [name part ...]

Track 1 holds all data (raw 2352-byte sectors, MODE2); track 2 is music as CD audio. An .iso with 2048-byte sectors works too.
XA/form 2 files (sectors of 2324 bytes) are marked in the list; they are extracted with 2324 bytes a sector.
"""
import os
import struct
import sys


class Disc:
    def __init__(self, path):
        self.f = open(path, "rb")                       # never opened for writing
        head = self.f.read(16)
        self.raw = head[:12] == b"\0" + b"\xff" * 10 + b"\0"
        self.size = os.path.getsize(path) // (2352 if self.raw else 2048)
        pvd = self.sector(16)
        if pvd[1:6] != b"CD001":
            raise SystemExit("no ISO 9660 file system found: is this track 1 of the game?")
        self.volume = pvd[40:72].decode("ascii", "replace").strip()
        self.root = struct.unpack_from("<I", pvd, 158)[0], struct.unpack_from("<I", pvd, 166)[0]

    def sector(self, n, form2=False):
        if not self.raw:
            self.f.seek(n * 2048)
            return self.f.read(2048)
        self.f.seek(n * 2352)
        s = self.f.read(2352)
        if len(s) > 15 and s[15] == 1:
            return s[16:16 + 2048]
        return s[24:24 + (2324 if form2 and s[18] & 0x20 else 2048)]

    def read(self, lba, size):
        return b"".join(self.sector(lba + i) for i in range((size + 2047) // 2048))[:size]

    def is_form2(self, lba):
        if not self.raw:
            return False
        self.f.seek(lba * 2352)
        s = self.f.read(24)
        return len(s) == 24 and s[15] == 2 and bool(s[18] & 0x20)

    def files(self, where=None, prefix=""):
        """[(path, lba, size, form2)]"""
        lba, size = where or self.root
        data, out, p = self.read(lba, size), [], 0
        while p < len(data):
            n = data[p]
            if n == 0:
                p = (p // 2048 + 1) * 2048
                continue
            e, s = struct.unpack_from("<I", data, p + 2)[0], struct.unpack_from("<I", data, p + 10)[0]
            name = data[p + 33:p + 33 + data[p + 32]]
            if name not in (b"\0", b"\1"):
                name = prefix + name.decode("ascii", "replace").split(";")[0]
                if data[p + 25] & 2:
                    out += self.files((e, s), name + "/")
                else:
                    out.append((name, e, s, self.is_form2(e)))
            p += n
        return out

    def get(self, name):
        for n, lba, size, _ in self.files():
            if n.upper() == name.upper():
                return self.read(lba, size)
        raise SystemExit("not on the disc: " + name)


def main(a):
    if len(a) < 2 or a[0] not in ("list", "extract") or (a[0] == "extract" and len(a) < 3):
        raise SystemExit(__doc__)
    d = Disc(a[1])
    rows = d.files()
    if a[0] == "list":
        print("Volume %r, %d sectors, %d files" % (d.volume, d.size, len(rows)))
        for n, lba, size, form2 in sorted(rows, key=lambda r: r[1]):
            print("%8d %10d  %s%s" % (lba, size, n, "  [XA/form 2]" if form2 else "  [music, on track 2]" if lba >= d.size else ""))
        return
    out = os.path.abspath(a[2])
    if out.startswith(os.path.dirname(os.path.abspath(a[1])) + os.sep):
        raise SystemExit("choose an output folder outside the folder of the disc image")
    count = music = 0
    for n, lba, size, form2 in rows:
        if a[3:] and not any(x.upper() in n.upper() for x in a[3:]):
            continue
        if lba >= d.size:                               # the music: CD audio on track 2
            music += 1
            continue
        p = os.path.join(out, *n.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as w:
            w.write(b"".join(d.sector(lba + i, True) for i in range((size + 2047) // 2048)) if form2 else d.read(lba, size))
        count += 1
    print("wrote %d files to %s%s" % (count, out, "; skipped %d music entries (they are on track 2)" % music if music else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
