"""Read the game's program as text. It still holds the names of all functions and tables, so rules can be looked up.

  python kofmi_code.py GAME.iso names WORD           every function or table with WORD in its name
  python kofmi_code.py GAME.iso code NAME [NAME ..]  the function as MIPS instructions, names filled in
  python kofmi_code.py GAME.iso dump NAME [FORMAT]   a table: FORMAT is h, H, i, I, f, b, B or p (names); default h

GAME.iso may also be a copy of SLUS_209.23.
"""
import bisect
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kofmi_disc import Disc

R = "zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra".split()
SPEC = {0: "sll", 2: "srl", 3: "sra", 4: "sllv", 6: "srlv", 7: "srav", 8: "jr", 9: "jalr", 10: "movz", 11: "movn", 13: "break", 15: "sync",
        16: "mfhi", 17: "mthi", 18: "mflo", 19: "mtlo", 20: "dsllv", 22: "dsrlv", 23: "dsrav", 24: "mult", 25: "multu", 26: "div", 27: "divu",
        32: "add", 33: "addu", 34: "sub", 35: "subu", 36: "and", 37: "or", 38: "xor", 39: "nor", 42: "slt", 43: "sltu", 44: "dadd", 45: "daddu",
        46: "dsub", 47: "dsubu", 56: "dsll", 58: "dsrl", 59: "dsra", 60: "dsll32", 62: "dsrl32", 63: "dsra32"}
IMM = {8: "addi", 9: "addiu", 10: "slti", 11: "sltiu", 12: "andi", 13: "ori", 14: "xori", 24: "daddi", 25: "daddiu"}
MEM = {26: "ldl", 27: "ldr", 30: "lq", 31: "sq", 32: "lb", 33: "lh", 34: "lwl", 35: "lw", 36: "lbu", 37: "lhu", 38: "lwr", 39: "lwu", 40: "sb",
       41: "sh", 42: "swl", 43: "sw", 44: "sdl", 45: "sdr", 46: "swr", 49: "lwc1", 54: "lqc2", 55: "ld", 57: "swc1", 62: "sqc2", 63: "sd"}
FPU = {0: "add.s", 1: "sub.s", 2: "mul.s", 3: "div.s", 4: "sqrt.s", 5: "abs.s", 6: "mov.s", 7: "neg.s", 22: "rsqrt.s", 24: "adda.s", 25: "suba.s",
       26: "mula.s", 28: "madd.s", 29: "msub.s", 30: "madda.s", 31: "msuba.s", 36: "cvt.w.s", 40: "max.s", 41: "min.s", 48: "c.f.s", 50: "c.eq.s",
       52: "c.lt.s", 54: "c.le.s"}


class Program:
    def __init__(self, path):
        with open(path, "rb") as f:
            is_elf = f.read(4) == b"\x7fELF"
        if is_elf:
            with open(path, "rb") as f:
                b = f.read()
        else:
            b = Disc(path).read("SLUS_209.23")
        self.b = b
        sh = struct.unpack_from("<I", b, 32)[0]
        n = struct.unpack_from("<H", b, 48)[0]
        sec = [struct.unpack_from("<10I", b, sh + 40 * i) for i in range(n)]
        main = next(s for s in sec if s[1] == 1 and s[3] == 0x100000)
        self.base, self.at, self.size = main[3], main[4], main[5]
        sym = next(s for s in sec if s[1] == 2)
        names = sec[sym[6]][4]
        self.sym, self.objects = {}, []
        for i in range(sym[5] // 16):
            nm, v, size, info, _, _ = struct.unpack_from("<IIIBBH", b, sym[4] + 16 * i)
            if (info & 15) in (1, 2) and size:
                s = b[names + nm:b.index(b"\0", names + nm)].decode("latin1")
                self.sym.setdefault(s, (v, size, info & 15))
                self.objects.append((v, size, s))
        self.objects.sort()
        self.starts = [x[0] for x in self.objects]
        rg = next(s for s in sec if s[1] == 0x70000006)
        self.gp = struct.unpack_from("<I", b, rg[4] + 20)[0]

    def data(self, address, size):
        o = self.at + address - self.base
        return self.b[o:o + size]

    def table(self, name, fmt="h"):
        v, size, _ = self.sym[name]
        n = size // struct.calcsize(fmt)
        return struct.unpack("<%d%s" % (n, fmt), self.data(v, n * struct.calcsize(fmt)))

    def name(self, a):
        i = bisect.bisect_right(self.starts, a) - 1
        if i >= 0:
            v, size, s = self.objects[i]
            if a < v + size:
                return s if a == v else "%s+0x%x" % (s, a - v)
        return ""

    def value(self, a):
        """What a loaded address holds: a name, a number or text."""
        n = self.name(a)
        t = []
        if n:
            t.append(n)
        if self.base <= a < self.base + self.size - 4 and not a & 3:
            w = struct.unpack("<I", self.data(a, 4))[0]
            t.append("=%d/%.6g" % (w, struct.unpack("<f", struct.pack("<I", w))[0]))
            s = self.data(a, 24).split(b"\0")[0]
            if len(s) > 3 and all(32 <= c < 127 for c in s):
                t.append(repr(s.decode()))
        return " ".join(t)

    def code(self, name):
        v, size, _ = self.sym[name]
        words = struct.unpack("<%dI" % (size // 4), self.data(v, size))
        targets = set()
        for i, w in enumerate(words):
            op = w >> 26
            if op in (1, 4, 5, 6, 7, 20, 21, 22, 23) or (op == 17 and (w >> 21) & 31 == 8):
                targets.add(v + 4 * i + 4 + (((w & 0xFFFF) ^ 0x8000) - 0x8000) * 4)
        hi, out = {28: self.gp}, []
        for i, w in enumerate(words):
            pc = v + 4 * i
            op, rs, rt, rd, sa, fn = w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, (w >> 6) & 31, w & 63
            im = ((w & 0xFFFF) ^ 0x8000) - 0x8000
            b = "%x" % (pc + 4 + im * 4)
            t = "?? %08x op%d" % (w, op)
            if pc in targets:
                hi = {28: self.gp}
            if w == 0:
                t = "nop"
            elif op == 0:
                m = SPEC.get(fn, "spec%d" % fn)
                if fn in (0, 2, 3, 56, 58, 59, 60, 62, 63):
                    t = "%s %s,%s,%d" % (m, R[rd], R[rt], sa)
                elif fn == 8:
                    t = "jr " + R[rs]
                else:
                    t = "%s %s,%s,%s" % (m, R[rd], R[rs], R[rt])
                if fn == 33 and (rs in hi) != (rt in hi) and rd:
                    hi[rd] = hi.get(rs, hi.get(rt))
                else:
                    hi.pop(rd, None)
            elif op in (2, 3):
                a = (w & 0x3FFFFFF) << 2
                t = "%s %s" % ("j" if op == 2 else "jal", self.name(a) or "%x" % a)
                if op == 3:
                    hi = {k: x for k, x in hi.items() if 16 <= k <= 23 or k == 28}
            elif op == 1:
                t = "%s %s,%s" % ({0: "bltz", 1: "bgez", 2: "bltzl", 3: "bgezl", 17: "bgezal"}.get(rt, "regimm%d" % rt), R[rs], b)
            elif op in (4, 5, 20, 21):
                t = "%s %s,%s,%s" % ({4: "beq", 5: "bne", 20: "beql", 21: "bnel"}[op], R[rs], R[rt], b)
            elif op in (6, 7, 22, 23):
                t = "%s %s,%s" % ({6: "blez", 7: "bgtz", 22: "blezl", 23: "bgtzl"}[op], R[rs], b)
            elif op == 15:
                hi[rt] = (w & 0xFFFF) << 16
                t = "lui %s,0x%x (%g)" % (R[rt], w & 0xFFFF, struct.unpack("<f", struct.pack("<I", hi[rt]))[0])
            elif op in IMM:
                u = w & 0xFFFF if op in (12, 13, 14) else im
                t = "%s %s,%s,%d" % (IMM[op], R[rt], R[rs], u)
                if op in (9, 13) and rs in hi:
                    hi[rt] = (hi[rs] + u) & 0xFFFFFFFF
                    t += "   ; %x %s" % (hi[rt], self.value(hi[rt]))
                else:
                    hi.pop(rt, None)
            elif op in MEM:
                r = "f%d" % rt if op in (49, 57) else "vf%d" % rt if op in (54, 62) else R[rt]
                t = "%s %s,0x%x(%s)" % (MEM[op], r, im, R[rs]) if im >= 0 else "%s %s,-0x%x(%s)" % (MEM[op], r, -im, R[rs])
                if rs in hi:
                    a = (hi[rs] + im) & 0xFFFFFFFF
                    t += "   ; %x %s" % (a, self.value(a))
                if op in (32, 33, 35, 36, 37, 39, 55, 30):
                    hi.pop(rt, None)
            elif op == 17:
                if rs == 16:
                    t = "%s f%d,f%d,f%d" % (FPU.get(fn, "fpu%d" % fn), sa, rd, rt)
                elif rs == 20:
                    t = "cvt.s.w f%d,f%d" % (sa, rd)
                elif rs == 8:
                    t = "%s %s" % (["bc1f", "bc1t", "bc1fl", "bc1tl"][rt & 3], b)
                else:
                    t = "%s %s,f%d" % ({0: "mfc1", 4: "mtc1", 2: "cfc1", 6: "ctc1"}.get(rs, "cop1_%d" % rs), R[rt], rd)
            elif op == 28 and fn in (24, 25, 26, 27, 0, 1):
                t = "%s %s,%s,%s" % ({24: "mult1", 25: "multu1", 26: "div1", 27: "divu1", 0: "madd", 1: "maddu"}[fn], R[rd], R[rs], R[rt])
            elif op == 28:
                t = "mmi%d.%d %s,%s,%s" % (fn, sa, R[rd], R[rs], R[rt])
                hi.pop(rd, None)
            out.append("%s%06x  %s" % (">" if pc in targets else " ", pc, t))
        return out


def main():
    a = sys.argv[1:]
    if len(a) < 3 or a[1] not in ("names", "code", "dump"):
        raise SystemExit(__doc__)
    p = Program(a[0])
    if a[1] == "names":
        for s, (v, size, kind) in sorted(p.sym.items(), key=lambda x: x[1]):
            if a[2].lower() in s.lower():
                print("%08x %6d %s %s" % (v, size, "table" if kind == 1 else "code ", s))
        return
    for s in a[2:] if a[1] == "code" else a[2:3]:
        if s not in p.sym:
            raise SystemExit("no such name: " + s)
        if a[1] == "code":
            print("== %s" % s)
            print("\n".join(p.code(s)))
        else:
            f = a[3] if len(a) > 3 else "h"
            t = p.table(s, "I" if f == "p" else f)
            step = 4 if f == "p" else 16
            for i in range(0, len(t), step):
                print(i, *[(p.name(x) or hex(x)) if f == "p" else "%.6g" % x if f == "f" else x for x in t[i:i + step]])


if __name__ == "__main__":
    main()
