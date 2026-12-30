"""Project Justice: a fighter's moves out of the program file. Layout: games/project_justice/format.md, "Moves".

    python pj_moves.py "<...(Track 3).bin>" 22            table on the screen (numbers of the fighters: NAMES in pj_read.py)
    python pj_moves.py "<...(Track 3).bin>" 22 moves.json everything, for the next steps
"""
import json
import struct
import sys

from pj_read import NAMES, PROGRAM, Disc

TABLE, CHAIN = 0x183C80, 0x17DD50                    # addresses of the fighters' records; Zaki's chain attacks
WAY = {0: "5", 0x1000: "2", 0x1400: "3", 0x1800: "1", 0x400: "6", 0x800: "4", 0x2000: "8", 0x2400: "9", 0x2800: "7"}
BUTTON = {0x200: "P1", 0x100: "P2", 0x40: "K1", 0x20: "K2", 0x8000: "taunt"}   # light and heavy punch, light and heavy kick
PLAY, HIT, CHAINED = 0x9A606, 0x9A9BE, 0x7367C       # routines: play a clip, use a hit, send out the chain


class Program:
    def __init__(self, disc):
        self.x = disc.file("1ST_READ.BIN")

    def get(self, form, p):
        return struct.unpack_from("<" + form, self.x, p)

    def at(self, v):
        """address in memory -> place in the file, or None"""
        return v - PROGRAM if PROGRAM + 0x1000 <= v < PROGRAM + len(self.x) else None

    def input(self, v):
        """'236P1' (numpad directions) of a command's input value"""
        def one(v):
            return "+".join(n for b, n in BUTTON.items() if v & b)
        if v >> 24 == 0xFF:
            return WAY.get(v & 0x3C00, "?") + (one(v) or "?%x" % (v & 0xC3FF))
        p = self.at(v)
        if p is None:
            return one(v) or ("" if not v else hex(v))
        n = self.get("H", p)[0]
        w = self.get("%dH" % min(n + 1, 12), p + 8)
        return "".join(WAY.get(a, "(%x)" % a) for a in w[:-1]) + one(w[-1])

    def commands(self, p):
        out = []
        while len(out) < 200:
            w = self.get("14I", p)
            if w[0] & 0xFFFF == 0xFFFF:
                break
            out.append(w)
            p += 0x38
        return out

    def hit(self, table, n):
        h = self.x[table + 24 * n:table + 24 * n + 24]
        return dict(number=n, first=h[0], frames=h[1], damage=h[2], reaction=h[3], stun=h[4],
                    guard="stand" if h[5] & 0x80 else "crouch" if h[5] & 0x40 else "any", lift=struct.unpack("b", h[7:8])[0],
                    angle=h[8], height=h[9], raw=h.hex())

    def calls(self, a, end):
        """Follows the SH-4 code from a to end in a straight line; (routine, r5, r6, r7) of every call, None = not known.
        Branches are not followed: the list holds all calls, not their order in time."""
        R, out, p = {}, [], a

        def step(p):
            w = self.get("H", p)[0]
            o, n, m, s8 = w >> 12, w >> 8 & 15, w >> 4 & 15, ((w & 255) ^ 128) - 128
            if o == 13:
                R[n] = self.get("I", (p & ~3) + 4 + (w & 255) * 4)[0]
            elif o == 9:
                R[n] = self.get("h", p + 4 + (w & 255) * 2)[0]
            elif o == 14:
                R[n] = s8
            elif o == 7 and n in R:
                R[n] += s8
            elif o == 6 and w & 15 == 3 and m in R:
                R[n] = R[m]
            elif o in (3, 5, 6) or o == 0 and w & 15 in (12, 13, 14):
                R.pop(n, None)
        while p < end:
            w = self.get("H", p)[0]
            if w & 0xF0FF in (0x400B, 0x402B) or w >> 12 == 11:
                t = R.get(w >> 8 & 15, PROGRAM) - PROGRAM if w >> 12 != 11 else p + 4 + 2 * (((w & 0xFFF) ^ 0x800) - 0x800)
                step(p + 2)                                     # the instruction behind a jump runs before it
                out.append((t, R.get(5), R.get(6), R.get(7)))
                for k in range(8):
                    R.pop(k, None)
                p += 4
                continue
            step(p)
            p += 2
        return out


def fighter(prog, n):
    """{sizes, hits, commands: [{input, stance, gauge, priority, state, ...}]}; states hold clip, hit, follow-ups"""
    r = prog.at(prog.get("I", TABLE + 4 * n)[0])
    commands, hits = (prog.at(v) for v in (prog.get("I", r + 4)[0], prog.get("I", r + 16)[0]))
    top = prog.commands(commands)
    known, busy = {}, set()

    def state(v):
        p = prog.at(v)
        if p is None:
            return dict(program=v & 0xFF) if v >> 24 == 0xFF else None      # one of the program's own: walk, guard, ...
        an, blend, start, hit, stance, speed, _, code, arg, cancels = prog.get("HbBhHHH3I", p)
        s = dict(address="%x" % p, clip=an, blend=blend, start=start, stance=stance)
        if hit > 0:
            s["hit"] = prog.hit(hits, hit)
            s["startup"] = s["hit"]["first"] + blend - start
        if prog.at(code):
            s["code"], s["argument"] = "%x" % prog.at(code), arg
        q = prog.at(arg)
        if code == 0xFF000005 and q:                              # a throw that has caught someone
            s["throw"] = script(q)
        if prog.at(cancels) and p not in busy:
            busy.add(p)
            s["cancels"] = [row(w) for w in prog.commands(prog.at(cancels))]
            busy.discard(p)
        return s

    def script(q):
        victim, _, _, steps = prog.get("4I", q)
        out, p = [], prog.at(steps)
        while p and len(out) < 40:
            t, v, what = prog.get("hhI", p)
            if t == -1:
                break
            if what in (0xFF000001, 0xFF000005):
                out.append(dict(frame=t, damage=v & 0xFF))
            p += 8
        v = prog.at(victim)
        return dict(victim_clip=prog.get("H", v)[0] if v else None, damage=out)

    def row(w):
        c = dict(input=prog.input(w[2]), stance="".join(s for b, s in ((1, "stand "), (2, "crouch "), (4, "air "), (8, "down ")) if w[4] & b).strip(),
                 gauge=2 if w[4] >> 31 else 1 if w[4] >> 29 & 1 else 0, conditions="%08x" % w[4], priority=w[0] & 0xFFFF, first=w[3] >> 16 & 0xFF, frames=w[3] >> 24)
        if w[7] in known:
            c["to"] = known[w[7]]
        elif prog.at(w[7]) or w[7] >> 24 == 0xFF:
            known[w[7]] = "%x" % (w[7] - PROGRAM) if prog.at(w[7]) else "program %d" % (w[7] & 0xFF)
            states[known[w[7]]] = state(w[7])
            c["to"] = known[w[7]]
        return c

    states = {}
    rows = [row(w) for w in top]
    # what the special moves' own code adds: later clips, later hits, chain attacks
    codes = sorted({int(s["code"], 16) for s in states.values() if s and "code" in s})
    for s in states.values():
        if s and "code" in s:
            a = int(s["code"], 16)
            end = min([c for c in codes if c > a] + [a + 0x500])
            L = prog.calls(a, min(end, a + 0x500))
            s["code_clips"] = sorted({c[1] for c in L if c[0] == PLAY and c[1] and 0 < c[1] < 4000})
            s["code_hits"] = [prog.hit(hits, c[1]) for c in L if c[0] == HIT and c[1]]
            chain = sorted({c[1] for c in L if c[0] == CHAINED and c[1] is not None and 0 <= c[1] < 20})
            if not chain and any(c[0] == CHAINED for c in L):      # the number comes with the state: tick * 256 + attack
                chain = [s["argument"] & 0xFF] if s["argument"] & 0xFF < 20 else []
                s["chain_tick"] = s["argument"] >> 8
            if chain:
                s["chain"] = [dict(attack=k, **(prog.hit(hits, prog.get("H", CHAIN + 20 * k)[0]) if prog.get("H", CHAIN + 20 * k)[0] else {})) for k in chain]
    return dict(number=n, name=NAMES[n] if n < len(NAMES) else str(n), record="%x" % r, commands=rows, states=states)


def table(f):
    seen = set()
    for c in f["commands"]:
        s = f["states"].get(c.get("to")) or {}
        if "clip" not in s or s["clip"] < 1000:
            continue
        k = (c["input"], c["stance"], c["gauge"], s["address"])
        if k in seen:
            continue
        seen.add(k)
        h = [s["hit"]] if "hit" in s else []
        text = ["%s-%s: %d %s" % (s["startup"], s["startup"] + h[0]["frames"] - 1, h[0]["damage"], h[0]["guard"])] if h else []
        text += ["chain %d: %s %s" % (q["attack"], q.get("damage", "-"), q.get("guard", "")) for q in s.get("chain", [])]
        text += ["then hits " + " ".join(str(q["damage"]) for q in s["code_hits"])] if s.get("code_hits") else []
        go = sorted({q["input"] for q in s.get("cancels", []) if q["input"]})
        yield "%-10s %-13s gauge %d | clip %d | %s | leads to %s" % (c["input"], c["stance"], c["gauge"], s["clip"], ", ".join(text) or "-", " ".join(go) or "-")


def main(a):
    if len(a) < 2:
        raise SystemExit(__doc__)
    f = fighter(Program(Disc(a[0])), int(a[1]))
    if len(a) > 2:
        with open(a[2], "w", encoding="utf-8") as w:
            json.dump(f, w, indent=1)
        print("written", a[2])
    else:
        print(f["name"], "\n" + "\n".join(table(f)))


if __name__ == "__main__":
    main(sys.argv[1:])
