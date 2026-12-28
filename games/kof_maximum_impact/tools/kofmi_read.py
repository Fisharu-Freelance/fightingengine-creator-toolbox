"""Show a function of the game's program in short, readable form (not exact C, but the same steps and numbers).

  python kofmi_read.py GAME.iso NAME [NAME ..]

  L36eb70:   a place other lines jump to        w[x+0x30]   the 32-bit value at x+0x30 (b/B 8 bit, h/H 16 bit, f float)
  a0 a1 ..   what the function is called with   v0          what it returns
"""
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kofmi_code import FPU, IMM, MEM, R, SPEC, Program

LOAD = {32: "b", 33: "h", 35: "w", 36: "B", 37: "H", 39: "w", 55: "d", 30: "q", 49: "f"}
STORE = {40: "b", 41: "h", 43: "w", 57: "f"}
SAVED = {16, 17, 18, 19, 20, 21, 22, 23, 30, 29, 28}
OP = {"addu": "+", "daddu": "+", "dadd": "+", "add": "+", "subu": "-", "sub": "-", "dsubu": "-", "and": "&", "or": "|", "xor": "^", "slt": "<", "sltu": "<", "mult": "*",
      "multu": "*", "mult1": "*", "add.s": "+", "sub.s": "-", "mul.s": "*", "div.s": "/", "adda.s": "+", "mula.s": "*"}


def s16(w):
    return ((w & 0xFFFF) ^ 0x8000) - 0x8000


class Fold:
    def __init__(self, p, name):
        self.p, self.name = p, name
        v, size, _ = p.sym[name]
        self.v, self.w = v, struct.unpack("<%dI" % (size // 4), p.data(v, size))
        self.n = len(self.w)

    def ends(self, i):
        """(kind, target index) of a jump at i, or None."""
        w = self.w[i]
        op, rs, rt, fn = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 63
        if op in (4, 5, 6, 7, 20, 21, 22, 23) or (op == 1 and rt in (0, 1, 2, 3)) or (op == 17 and rs == 8):
            always = op == 4 and rs == rt
            return ("goto" if always else "if", i + 1 + s16(w))
        if op == 2:
            t = (((w & 0x3FFFFFF) << 2) - self.v) // 4
            return ("goto", t) if 0 <= t < self.n else ("tail", None)
        if op == 0 and fn == 8:
            return ("ret" if rs == 31 else "switch", None)
        return None

    def uses(self, i):
        """registers read and written, for the liveness check. 32.. = float registers."""
        w = self.w[i]
        op, rs, rt, rd, sa, fn = w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, (w >> 6) & 31, w & 63
        if w == 0:
            return set(), set()
        if op == 0:
            if fn == 9:
                return {rs, 4, 5, 6, 7, 44, 45, 46}, {2, 3, 32}
            if fn in (24, 25, 26, 27):
                return {rs, rt}, {rd, 98, 99}
            if fn in (16, 18):
                return {98, 99}, {rd}
            if fn in (10, 11):
                return {rs, rt, rd}, {rd}
            return {rs, rt}, {rd}
        if op == 3:
            return {4, 5, 6, 7, 44, 45, 46}, {2, 3, 32}
        if op in IMM or op == 15:
            return {rs}, {rt}
        if op in LOAD:
            return {rs}, {rt + 32 if op == 49 else rt}
        if op in STORE or op in MEM:
            return {rs, rt + 32 if op == 57 else rt}, set()
        if op == 17:
            if rs == 16:
                if 48 <= fn < 64:
                    return {rd + 32, rt + 32}, {97}
                if fn in (24, 25, 26):
                    return {rd + 32, rt + 32}, {96}
                if fn in (28, 29):
                    return {rd + 32, rt + 32, 96}, {sa + 32}
                return {rd + 32, rt + 32}, {sa + 32}
            if rs == 20:
                return {rd + 32}, {sa + 32}
            if rs == 0:
                return {rd + 32}, {rt}
            if rs == 4:
                return {rt}, {rd + 32}
            if rs == 8:
                return {97}, set()
        if op == 28:
            return {rs, rt}, {rd, 98, 99}
        return {rs, rt}, set()

    def tables(self):
        """Targets of switch tables: words in data that point into this function."""
        out = {}
        for i, w in enumerate(self.w):
            if w >> 26 == 0 and w & 63 == 8 and (w >> 21) & 31 != 31:
                hi = {}
                for k in range(max(0, i - 12), i):
                    x = self.w[k]
                    if x >> 26 == 15:
                        hi[(x >> 16) & 31] = (x & 0xFFFF) << 16
                    elif x >> 26 == 9 and (x >> 21) & 31 in hi:
                        a = (hi[(x >> 21) & 31] + s16(x)) & 0xFFFFFFFF
                        t = []
                        while len(t) < 256:
                            y = struct.unpack("<I", self.p.data(a + 4 * len(t), 4))[0]
                            if not self.v <= y < self.v + 4 * self.n or (t and self.p.name(a + 4 * len(t)).find("+") < 0):
                                break
                            t.append((y - self.v) // 4)
                        out[i] = t
        return out

    def run(self):
        sw = self.tables()
        heads, succ = {0}, {}
        for i in range(self.n):
            e = self.ends(i)
            if e:
                heads.add(i + 2)
                if e[1] is not None:
                    heads.add(e[1])
        for t in sw.values():
            heads |= set(t)
        heads = sorted(h for h in heads if 0 <= h < self.n)
        blocks = {}
        for h, nx in zip(heads, heads[1:] + [self.n]):
            end = nx
            for i in range(h, nx):
                if self.ends(i):
                    end = min(self.n, i + 2)
                    break
            blocks[h] = end
        for h, end in blocks.items():
            e, nx = None, end
            for i in range(h, end):
                e = self.ends(i) or e
                j = i if self.ends(i) else None
                if j is not None:
                    break
            s = []
            if e is None:
                s = [nx]
            elif e[0] == "if":
                s = [e[1], nx]
            elif e[0] == "goto":
                s = [e[1]]
            elif e[0] == "switch":
                s = sw.get(j, [])
            succ[h] = [x for x in s if x in blocks]
            blocks[h] = (end, e, j if e else None)
        use, df = {}, {}
        for h, (end, e, j) in blocks.items():
            u, d = set(), set()
            for i in range(h, end):
                a, b = self.uses(i)
                u |= a - d
                d |= b
            if e and e[0] in ("ret", "tail"):
                u |= ({2, 32} if e[0] == "ret" else {4, 5, 6, 7}) - d
            use[h], df[h] = u, d
        live = {h: set() for h in blocks}
        ch = True
        while ch:
            ch = False
            for h in reversed(list(blocks)):
                o = set()
                for x in succ[h]:
                    o |= use[x] | (live[x] - df[x])
                if o != live[h]:
                    live[h], ch = o, True
        wanted = {x for s in succ for x in succ[s]}
        out = ["== %s(%x)" % (self.name, self.v)]
        order = list(blocks)
        for k, h in enumerate(order):
            end, e, j = blocks[h]
            nx = order[k + 1] if k + 1 < len(order) else None
            jumped = any(h in succ[x] and not (x == (order[k - 1] if k else None) and blocks[x][1] is None) for x in blocks)
            lines = self.block(h, end, e, j, live[h], sw, nx)
            if h and jumped:
                out.append("L%x:" % (self.v + 4 * h))
            out += ["    " + x for x in lines]
        return out

    def block(self, h, end, e, j, live, sw, nx):
        p, lines, val = self.p, [], {}

        def rn(r):
            return R[r] if r < 32 else "f%d" % (r - 32) if r < 64 else {96: "acc", 97: "cond"}.get(r, "hi")

        def g(r):
            return 0 if r == 0 else val.get(r, self.p.gp if r == 28 else rn(r))

        def s(x):
            return (str(x) if abs(x) < 4096 else hex(x)) if isinstance(x, int) else x

        def add(a, b):
            if isinstance(a, int) and isinstance(b, int):
                return (a + b) & 0xFFFFFFFF if a + b > 0xFFFF else a + b
            if a == 0:
                return b
            if b == 0:
                return a
            if isinstance(a, int):
                a, b = b, a
            if isinstance(b, int):
                m = re.match(r"^(.*)\+(0x[0-9a-f]+|\d+)$", a)
                if m and m.group(1).count("(") == m.group(1).count(")") and m.group(1).count("[") == m.group(1).count("]"):
                    return add(m.group(1), int(m.group(2), 0) + b)
                nm = p.name(b) if b > 0x100000 else ""
                return "%s+%s" % (a, nm or (hex(b) if b >= 0 else "%d" % b))
            m = re.match(r"^\((.*)\)\*(\d+)$", a) or re.match(r"^([\w\[\]+]*)\*(\d+)$", a)
            if m and m.group(1) == b:
                return mul(b, int(m.group(2)) + 1)
            return "%s+%s" % (a, b)

        def mul(a, n):
            if isinstance(a, int):
                return a * n & 0xFFFFFFFF
            m = re.match(r"^(\(.*\)|[^()+]*)\*(\d+)$", a)
            if m and m.group(1).count("(") == m.group(1).count(")") and not re.match(r"^\([^()]*\).*\(", m.group(1)):
                return "%s*%d" % (m.group(1), int(m.group(2)) * n)
            return "%s*%d" % (a if re.match(r"^[\w.]+$|^\w\[[^\[\]]*\]$", a) else "(" + a + ")", n)

        def mem(t, a):
            if isinstance(a, int):
                return "%s[%s]" % (t, p.name(a) or hex(a))
            return "%s[%s]" % (t, a)

        def setr(r, x):
            if r:
                val[r] = x

        def par(x):
            x = s(x)
            return x if re.match(r"^-?[\w.]+$|^\w\[[^\[\]]*\]$", x) else "(" + x + ")"

        def step(i):
            w = self.w[i]
            op, rs, rt, rd, sa, fn = w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, (w >> 6) & 31, w & 63
            im = s16(w)
            if w == 0 or self.ends(i):
                return
            if op == 0:
                m = SPEC.get(fn, "?%d" % fn)
                if fn in (0, 56):
                    setr(rd, mul(g(rt), 1 << sa))
                elif fn in (2, 3, 58, 59):
                    setr(rd, g(rt) if sa == 0 else "%s>>%d" % (par(g(rt)), sa))
                elif fn == 60:
                    val[rd] = ("x32", sa, g(rt))
                elif fn in (62, 63):
                    x = val.get(rt)
                    setr(rd, x[2] if isinstance(x, tuple) else "%s>>%d" % (par(g(rt)), 32 + sa))
                elif fn == 9:
                    lines.append("v0 = call(%s)(%s)" % (s(g(rs)), ", ".join(s(g(r)) for r in (4, 5, 6, 7) if r in val)))
                    clear()
                elif fn in (33, 45, 44, 32):
                    setr(rd, add(g(rs), g(rt)))
                elif m in OP and rd:
                    if m == "or" and (g(rs) == 0 or g(rt) == 0):
                        setr(rd, g(rs) or g(rt))
                    else:
                        setr(rd, "%s %s %s" % (par(g(rs)), OP[m], par(g(rt))))
                elif fn in (24, 25):
                    val[98] = "%s*%s" % (par(g(rs)), par(g(rt)))
                    val[99] = "hi(%s)" % val[98]
                elif fn in (26, 27):
                    val[98], val[99] = "%s/%s" % (par(g(rs)), par(g(rt))), "%s%%%s" % (par(g(rs)), par(g(rt)))
                elif fn == 18:
                    setr(rd, val.get(98, "lo"))
                elif fn == 16:
                    setr(rd, val.get(99, "hi"))
                elif fn in (10, 11):
                    setr(rd, "(%s %s 0 ? %s : %s)" % (par(g(rt)), "==" if fn == 10 else "!=", s(g(rs)), s(g(rd))))
                elif m in ("sllv", "srlv", "srav"):
                    setr(rd, "%s %s %s" % (par(g(rs)), "<<" if fn == 4 else ">>", par(g(rt))) if False else "%s %s %s" % (par(g(rt)), "<<" if fn == 4 else ">>", par(g(rs))))
                elif fn not in (13, 15):
                    setr(rd, "%s(%s,%s)" % (m, s(g(rs)), s(g(rt))))
            elif op == 3:
                t = (w & 0x3FFFFFF) << 2
                a = [s(g(r)) for r in (4, 5, 6, 7) if r in val] + [s(g(r)) for r in (44, 45) if r in val]
                lines.append("v0 = %s(%s)" % (p.name(t) or hex(t), ", ".join(a)))
                clear()
            elif op == 15:
                setr(rt, (w & 0xFFFF) << 16)
            elif op in (9, 25):
                setr(rt, add(g(rs), im))
            elif op in IMM:
                u = w & 0xFFFF if op in (12, 13, 14) else im
                x = g(rs)
                if op == 13 and isinstance(x, int):
                    setr(rt, x | u)
                elif op == 12 and u in (255, 65535) and not isinstance(x, int):
                    setr(rt, x)
                else:
                    setr(rt, "%s %s %s" % (par(x), {10: "<", 11: "<", 12: "&", 13: "|", 14: "^"}.get(op, "+"), u if u < 10 else hex(u)))
            elif op in LOAD:
                a = add(g(rs), im)
                x = mem(LOAD[op], a)
                if isinstance(a, int) and p.name(a) and (op == 49 or op == 35) and ("@" in p.name(a) or p.name(a).startswith("k")):
                    f = struct.unpack("<f", p.data(a, 4))[0]
                    x += "{%.5g}" % f
                if rs == 29 and op in (55, 30):
                    return
                setr(rt + 32 if op == 49 else rt, x)
            elif op in STORE or op in (31, 63):
                if rs == 29 and op in (31, 63):
                    return
                r = rt + 32 if op == 57 else rt
                a = add(g(rs), im)
                lines.append("%s = %s" % (mem(STORE.get(op, "q"), a), s(g(r)) if not isinstance(g(r), tuple) else "?"))
            elif op == 17:
                if rs == 16:
                    m = FPU.get(fn, "?")
                    a, b = g(rd + 32), g(rt + 32)
                    if m == "mov.s":
                        val[sa + 32] = a
                    elif m in ("cvt.w.s",):
                        val[sa + 32] = "int(%s)" % s(a)
                    elif m in ("adda.s", "mula.s"):
                        val[96] = "%s %s %s" % (par(a), OP[m], par(b))
                    elif m in ("madd.s", "msub.s"):
                        val[sa + 32] = "%s %s %s*%s" % (s(g(96)), "+" if m == "madd.s" else "-", par(a), par(b))
                    elif m in OP:
                        val[sa + 32] = "%s %s %s" % (par(a), OP[m], par(b))
                    elif 48 <= fn:
                        val[97] = "%s %s %s" % (par(a), {50: "==", 52: "<", 54: "<="}.get(fn, "?"), par(b))
                    else:
                        val[sa + 32] = "%s(%s)" % (m, s(a) if fn != 4 else s(b))
                elif rs == 20:
                    val[sa + 32] = g(rd + 32) if not isinstance(g(rd + 32), int) else "%d.0" % g(rd + 32)
                elif rs == 0:
                    setr(rt, g(rd + 32))
                elif rs == 4:
                    x = g(rt)
                    if isinstance(x, int):
                        x = "%.6g" % struct.unpack("<f", struct.pack("<I", x & 0xFFFFFFFF))[0] if x > 0xFFFF else x
                    val[rd + 32] = x
            elif op == 28:
                setr(rd, "%s %s %s" % (par(g(rs)), "*" if fn in (24, 25) else "mmi%d" % fn, par(g(rt))))
            else:
                lines.append("?? %08x" % w)

        def clear():
            for r in list(val):
                if r not in SAVED and not 52 <= r < 64:
                    del val[r]

        cond = None
        for i in range(h, end):
            if i == j:
                w = self.w[i]
                op, rs, rt = w >> 26, (w >> 21) & 31, (w >> 16) & 31
                if e[0] == "if":
                    a, b = par(g(rs)), par(g(rt))
                    if op == 17:
                        cond = ("" if rt & 1 else "not ") + "(" + s(g(97)) + ")"
                    elif op == 1:
                        cond = "%s %s 0" % (a, ">=" if rt & 1 else "<")
                    else:
                        cond = "%s %s %s" % (a, {4: "==", 5: "!=", 6: "<=", 7: ">"}[op & 7], b if op & 7 < 6 else 0)
                    if op in (20, 21, 22, 23) or (op == 1 and rt in (2, 3)) or (op == 17 and rt & 2):
                        cond += " [next line only if so]"
                elif e[0] == "switch":
                    cond = s(g(rs))
                continue
            step(i)
        for r in sorted(val):
            if (r in live or (e and e[0] == "ret" and r in (2, 32))) and r not in (29, 98, 99, 28) and val[r] != rn(r) and not isinstance(val[r], tuple):
                lines.append("%s = %s" % (rn(r), (p.name(val[r]) if isinstance(val[r], int) and val[r] > 0x100000 else 0) or s(val[r])))
        if e:
            t = "L%x" % (self.v + 4 * e[1]) if e[1] is not None else ""
            if e[0] == "if":
                lines.append("if %s goto %s" % (cond, t))
            elif e[0] == "goto":
                if e[1] != nx:
                    lines.append("goto " + t)
            elif e[0] == "switch":
                lines.append("switch %s: %s" % (cond, " ".join("%d:L%x" % (a, self.v + 4 * b) for a, b in enumerate(sw.get(j, [])))))
            else:
                lines.append({"ret": "return", "tail": "jump away"}[e[0]])
        return lines


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        raise SystemExit(__doc__)
    p = Program(a[0])
    for n in a[1:]:
        if n not in p.sym:
            raise SystemExit("no such name: " + n)
        print("\n".join(Fold(p, n).run()))


if __name__ == "__main__":
    main()
