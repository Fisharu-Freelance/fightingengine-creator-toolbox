"""Step 1: look inside a Bloody Roar Extreme disc image (Xbox) and copy one fighter's files out of it.

  python bre_disc.py list    GAME.iso                       all fighter codes on the disc
  python bre_disc.py list    GAME.iso --out files.txt       every file on the disc, as a text file
  python bre_disc.py extract GAME.iso ali OUTPUT_FOLDER      the files of fighter 'ali' and the shared ones

The disc image is only ever opened for reading.
"""
import argparse
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bre_common import Problem, need_file, run

SECTOR = 2048
MAGIC = b"MICROSOFT*XBOX*MEDIA"
# Where the game partition can start: small "xiso" images, full Redump images, and two other known layouts.
BASES = (0, 0x18300000, 0xFD90000, 0x2080000)
NAMES = {"ali": "Alice", "bak": "Bakuryu", "cmn": "shared files"}      # the others are only known by code


class Disc:
    def __init__(self, path):
        self.path = need_file(path, "disc image")
        self.f = open(path, "rb")
        self.base = self._partition()
        self.files = {}
        self._walk()

    def _partition(self):
        head = self.f.read(0x20)
        if head[0x1C:0x20] == b"\xc2\x33\x9f\x3d":
            raise Problem("this is a GameCube disc image. These tools read the Xbox version of Bloody Roar Extreme only.")
        kinds = {b"RVZ\x01": "a Dolphin RVZ file (GameCube or Wii)", b"WIA\x01": "a WIA file (GameCube or Wii)",
                 b"CISO": "a CISO file", b"PK\x03\x04": "a ZIP archive: unpack it first", b"7z\xbc\xaf": "a 7z archive: unpack it first",
                 b"Rar!": "a RAR archive: unpack it first", b"XBEH": "an Xbox program (.xbe), not a disc image"}
        for k, v in kinds.items():
            if head.startswith(k):
                raise Problem("this is not a plain Xbox disc image but %s." % v)
        for b in BASES:
            self.f.seek(b + 0x10000)
            if self.f.read(20) == MAGIC:
                return b
        raise Problem("no Xbox file system found in %s. It is the wrong file, or damaged, or packed." % os.path.basename(self.path))

    def _walk(self):
        self.f.seek(self.base + 0x10000 + 20)
        todo = [struct.unpack("<II", self.f.read(8)) + ("",)]
        while todo:
            sec, size, path = todo.pop()
            self.f.seek(self.base + sec * SECTOR)
            d = self.f.read(size)
            stack, seen = [0], set()
            while stack:
                o = stack.pop()
                if o in seen or o + 14 > len(d):
                    continue
                seen.add(o)
                left, right, s, z, attr, n = struct.unpack_from("<HHIIBB", d, o)
                if left == 0xFFFF:
                    continue
                name = path + d[o + 14:o + 14 + n].decode("latin1")
                if attr & 0x10:
                    if z:
                        todo.append((s, z, name + "/"))
                else:
                    self.files[name] = (self.base + s * SECTOR, z)
                stack += [x * 4 for x in (left, right) if x]
        if not any(re.search(r"(^|/)chr/[a-z]{3}/0000\.mot$", n) for n in self.files):
            raise Problem("this is an Xbox disc, but not Bloody Roar Extreme: it has no chr/<fighter> folders.")

    def languages(self):
        return sorted({n.split("chr/")[0].rstrip("/") for n in self.files if re.search(r"(^|/)chr/[a-z]{3}/0000\.mot$", n)})

    def prefix(self, language):
        have = self.languages()
        lang = language if language in have else None
        if lang is None:
            if language not in (None, "eng"):
                raise Problem("no language folder '%s' on this disc. There are: %s" % (language, ", ".join(have) or "none"))
            lang = have[0]
        return lang + "/" if lang else ""

    def fighters(self, language=None):
        p = re.escape(self.prefix(language))
        return sorted({m.group(1) for n in self.files for m in [re.match(p + r"chr/([a-z]{3})/0000\.dat$", n)] if m})

    def read(self, name):
        at, size = self.files[name]
        self.f.seek(at)
        d = self.f.read(size)
        if len(d) != size:
            raise Problem("the disc image ends in the middle of %s. The copy is incomplete." % name)
        return d

    def extract(self, code, out, language="eng"):
        """Copy the fighter's files to out/<code> and the shared ones to out/cmn. Returns the number of files."""
        code = code.lower()
        have = self.fighters(language)
        if code not in have:
            raise Problem("unknown fighter code '%s'. This disc has: %s" % (code, " ".join(have)))
        out = os.path.abspath(out)
        iso_dir = os.path.dirname(os.path.abspath(self.path))
        if os.path.normcase(out + os.sep).startswith(os.path.normcase(iso_dir.rstrip("\\/") + os.sep)):
            raise Problem("the output folder is inside the folder of the disc image. Choose another place, so the image stays safe.")
        n = 0
        for who in (code, "cmn"):
            p = self.prefix(language) + "chr/" + who + "/"
            for name in sorted(x for x in self.files if x.startswith(p)):
                q = os.path.join(out, who, os.path.basename(name))
                os.makedirs(os.path.dirname(q), exist_ok=True)
                with open(q, "wb") as f:
                    f.write(self.read(name))
                n += 1
        return n


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="what", required=True, metavar="list | extract")
    p = s.add_parser("list", help="show the fighter codes, or write a list of all files")
    p.add_argument("iso", help="your disc image (.iso)")
    p.add_argument("--out", help="write the full file list to this text file")
    p = s.add_parser("extract", help="copy one fighter's files out of the image")
    p.add_argument("iso", help="your disc image (.iso)")
    p.add_argument("fighter", help="three-letter fighter code, for example ali")
    p.add_argument("outdir", help="folder to write to")
    p.add_argument("--language", default="eng", help="eng, fre, ger, ita or spa (default: eng)")
    a = a.parse_args()
    d = Disc(a.iso)
    if a.what == "list":
        print("Xbox disc image of Bloody Roar Extreme. %d files, languages: %s" % (len(d.files), ", ".join(d.languages())))
        print("Fighter codes: " + " ".join(d.fighters()))
        if a.out:
            if os.path.exists(a.out):
                raise Problem("%s already exists. Choose a new name." % a.out)
            with open(a.out, "w", encoding="utf-8") as f:
                f.writelines("%11d  %s\n" % (d.files[n][1], n) for n in sorted(d.files))
            print("Full list written to " + a.out)
    else:
        print("%d files written to %s" % (d.extract(a.fighter, a.outdir, a.language), a.outdir))


if __name__ == "__main__":
    run(main)
