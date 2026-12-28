"""Move data as tables: frames, damage, levels, invincible parts, cancels, chains and inputs.

  python kofmi_moves.py GAME.iso OUTPUT_FOLDER te      one fighter: moves.csv, inputs.csv, chains.csv, states.csv, effects.csv, attack_rows.csv
  python kofmi_moves.py GAME.iso OUTPUT_FOLDER all     moves.csv for every fighter (<code>_moves.csv) and antiair.csv

Frames count from 1. The columns are explained in EXTRACT.md. Animation numbers are the same as in the clips.
"""
import argparse
import csv
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kofmi_code import Program
from kofmi_disc import Disc
from kofmi_pack import Archive, parts
from kofmi_read import Fold

FIGHTERS = dict(ky="kyo", ma="maxima", kd="kd", te="terry", ry="ryo", ra="ralf", cl="clark", ki="chaelim", sh="mai", at="athena", yu="yuri", io="iori",
                se="seth", ro="rock", le="leona", al="alba", so="soiree", li="lien", mi="mingnon", du="duke")
COMMANDS = ("loop chain atk clsn move morph cancel comb end pose snd down throw tbreak neck efct fade camT camC cam voice zanzo oline eq locus "
            "danger spmeter counter blur bg vib dkvoice objdisp tecap ccadd").split()
# Body parts in the order of the collision shapes; left and right checked with the clips of LP, HP, LK and d+LK.
PART = "hip belly chest head R_upperarm R_forearm R_hand L_upperarm L_forearm L_hand R_thigh R_calf R_foot L_thigh L_calf L_foot".split()
NORMALS = dict(l_punch="LP", h_punch="HP", l_kick="LK", h_kick="HK", l_crpunch="d+LP", h_crpunch="d+HP", l_crkick="d+LK", h_crkick="d+HK", l_vjpunch="jump up LP",
               h_vjpunch="jump up HP", l_vjkick="jump up LK", h_vjkick="jump up HK", l_jpunch="jump f/b LP", h_jpunch="jump f/b HP", l_jkick="jump f/b LK",
               h_jkick="jump f/b HK", blow="HP+HK", jblow="air HP+HK")
MOTION = [("d df f d df f", "236236"), ("d db b db f", "21416"), ("d db b d* f", "2141236"), ("d df f", "236"), ("d db b", "214"), ("f d df", "623"), ("b d db", "421"),
          ("b db d df f", "41236"), ("f df d db b", "63214")]
DIR = {0: "", 0x10: "u", 0x20: "f", 0x40: "d", 0x80: "b", 0x60: "df", 0xC0: "db", 0x30: "uf", 0x90: "ub"}
BUTTON = {0x8000: "LP", 0x4000: "LK", 0x1000: "HP", 0x2000: "HK"}
LEVEL = {0: "any", 1: "overhead", 2: "low"}
WHO = {1: "command normals", 2: "specials", 4: "supers", 8: "all"}


def script(b):
    """(frame, command, mode, data); mode 1 = start, 0 = end, -1 = goes on"""
    o = 0
    while True:
        f, n, size = struct.unpack_from("<HHI", b, o)
        p = o + 8
        for _ in range(n):
            z, i, m = struct.unpack_from("<Hbb", b, p)
            yield f, COMMANDS[i] if 0 <= i < len(COMMANDS) else str(i), m, b[p + 4:p + z]
            p += z
        if not size:
            return
        o += size


def spans(cmds, name, last):
    """[(first frame, last frame, data)] for a command with a start and an end"""
    out, on = [], []
    for f, n, m, p in cmds:
        if n != name:
            continue
        if m == 1:
            on.append((f, p))
        elif m == 0 and on:
            k = next((i for i, x in enumerate(on) if x[1][:4] == p[:4]), 0)
            s, q = on.pop(k)
            out.append((s + 1, f, q))
    return sorted(out + [(s + 1, last, q) for s, q in on], key=lambda x: x[0])


def body(p, bit):
    k = [i for i in range(16) if p[i] & bit]
    if len(k) == 16:
        return "all"
    return " ".join(PART[i] for i in k)


def commands(b):
    """[(input, action number, cancel class, priority)] from the command tree"""
    out = []

    def key(k):
        return DIR.get(k & 0xF0, "?") + "".join("+" + BUTTON[x] for x in BUTTON if k & x)

    def walk(o, path):
        for i in range(struct.unpack_from("<H", b, o)[0]):
            k, f, nx, act, prio, _, _ = struct.unpack_from("<HHiBBBB", b, o + 4 + 12 * i)
            if nx != -1 and act == 255:
                walk(o + 4 + 12 * i + nx, path + [key(k)])
            else:
                out.append((" ".join([x for x in path if x] + [key(k)]), act, f, prio))
    walk(0, [])
    return out


def actions(prog, name):
    """{action number: (function, animation number or None)}"""
    out, t = {}, prog.table(name + "_act_lst", "I")
    for i in range(len(t) // 2):
        f = prog.name(t[2 * i])
        if not f or "+" in f or f == "player_default":
            continue
        m = re.search(r"w\[sp\+[^\]]*\] = (\d+)$", "\n".join(Fold(prog, f).run()), re.M) if f.startswith(name) else None
        out[i] = (f, int(m.group(1)) if m and 195 <= int(m.group(1)) < 394 else None)
    return out


class Fighter:
    def __init__(self, archive, prog, code):
        n = next(x for x in archive.order if re.match(r"[0-9a-f]{2}%s00a\.pak$" % code, x))
        head = n[:4]
        self.code, self.name = code, FIGHTERS[code]
        self.scripts = {i: list(script(b)) for i, b in parts(archive.read(n)).items()}
        self.last = {i: max(x[0] for x in c) for i, c in self.scripts.items() if c}
        atk = next(x for x in archive.order if x.startswith(head + "atk0"))
        d = archive.read(atk)
        self.atk = parts(d)[0] if d[:4] != b"" and atk.endswith(".pak") else d
        self.inputs = {prog.table(k + "_chain_anim", "H")[0]: v for k, v in NORMALS.items()}
        self.commands = []
        k = next((x for x in archive.order if x == head + "00k.pak"), None)
        if k:
            acts = actions(prog, self.name)
            for text, act, flags, prio in commands(parts(archive.read(k))[0]):
                f, anim = acts.get(act, ("", None))
                self.commands.append((text, act, f, anim, prio))
                if anim is not None:
                    self.inputs.setdefault(anim, text)

    def attack(self, i):
        b = self.atk[16 * i:16 * i + 16]
        return dict(level="unblockable" if b[4] == 1 else LEVEL.get(b[0], str(b[0])), hit_height=["high", "mid", "low"][b[1]] if b[1] < 3 else b[1], reaction=b[2],
                    damage=b[5], chip=b[6], push=struct.unpack("b", b[8:9])[0], slow=b[9], guard_damage=b[10], meter=b[11])

    def rows(self):
        for i, c in sorted(self.scripts.items()):
            last = self.last.get(i, 0)
            hits = spans(c, "atk", last)
            if not hits:
                continue
            clsn = spans(c, "clsn", last)
            for k, (s, e, p) in enumerate(hits):
                n, mask = struct.unpack_from("<HH", p)
                x = self.attack(n)
                yield dict(anim=i, input=self.inputs.get(i, ""), hit=k + 1, start=s, end=e, total=last,
                           **{q: x[q] for q in ("level", "hit_height", "damage", "chip", "guard_damage", "push", "meter", "reaction", "slow")},
                           hits_with=" ".join(PART[j] for j in range(16) if mask >> j & 1),
                           invincible=self._parts(clsn, 1), swallows=self._parts(clsn, 2), guard_point=self._parts(clsn, 4 | 8 | 16),
                           counter_window=" ".join("%d-%d" % (a, b) for a, b, _ in spans(c, "counter", last)),
                           cancel="; ".join("%d-%d%s: %s" % (a, b, " after contact" if struct.unpack_from("<H", q)[0] & 0x100 else "", self._who(struct.unpack_from("<H", q)[0]))
                                            for a, b, q in spans(c, "cancel", last)),
                           chains=" ".join(str(struct.unpack_from("<h", q)[0]) for _, _, q in spans(c, "comb", last)), attack_index=n)

    @staticmethod
    def _who(f):
        if f & 15 == 15:
            return "everything"
        return ", ".join(v for k, v in WHO.items() if f & k) or "nothing"

    @staticmethod
    def _parts(clsn, bit):
        return "; ".join("%d-%d %s" % (s, e, body(p, bit)) for s, e, p in clsn if any(x & bit for x in p[:16]))

    def chains(self):
        """Stylish moves: which animation may follow, with which input and in which frames"""
        for i, c in sorted(self.scripts.items()):
            for s, e, p in spans(c, "comb", self.last.get(i, 0)):
                nxt, _, _, keys, flags, act = struct.unpack_from("<hhfHHb", p)
                yield dict(anim=i, input=self.inputs.get(i, ""), then=(DIR.get(keys & 0xF0, "?") + "".join("+" + BUTTON[x] for x in BUTTON if keys & x)).strip("+"),
                           first=s, last=e, to=nxt, only_after_contact=int(bool(flags & 1)), needs_hit=int(bool(flags & 2)), needs="0x%x" % flags)

    def effects(self):
        """Commands that start an effect with a place or a number: waves, geysers. One of the numbers is the row of the attack table (attack_rows.csv)."""
        for i, c in sorted(self.scripts.items()):
            for f, n, m, p in c:
                if n == "efct" and m == 1:
                    v = [round(x, 3) for x in struct.unpack_from("<%df" % ((len(p) - 4) // 4), p, 4)]
                    if any(v[4:]):                             # v[0:4]: to the side or front, up; from v[4] the effect's own numbers
                        yield dict(anim=i, input=self.inputs.get(i, ""), frame=f, group=p[0], effect=p[1], total=self.last.get(i, 0), numbers=" ".join("%g" % x for x in v),
                                   cancel="; ".join("%d-%d%s: %s" % (a, b, " after contact" if struct.unpack_from("<H", q)[0] & 0x100 else "", self._who(struct.unpack_from("<H", q)[0]))
                                                    for a, b, q in spans(c, "cancel", self.last.get(i, 0))))

    def states(self):
        """Every other animation with a protected or cancellable phase: steps, rolls, hit reactions"""
        for i, c in sorted(self.scripts.items()):
            last = self.last.get(i, 0)
            if any(n == "atk" for _, n, _, _ in c) or not last:
                continue
            clsn, can = spans(c, "clsn", last), spans(c, "cancel", last)
            mv = [struct.unpack_from("<3f", p) for f, n, m, p in c if n == "move" and len(p) >= 12]
            if clsn or can or mv:
                yield dict(anim=i, total=last, invincible=self._parts(clsn, 1), free_from=can[0][0] if can else "",
                           forward="%.0f" % (mv[-1][0] - IDLE[0]) if mv else "", side="%.0f" % (mv[-1][1] - IDLE[1]) if mv else "")


IDLE = (-6.5, 5.0)                              # where Terry's hip is while standing; steps are measured from there


def save(path, rows):
    rows = list(rows)
    if rows:
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    return len(rows)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("iso")
    a.add_argument("outdir")
    a.add_argument("code", help="two-letter code of the fighter, or all")
    a = a.parse_args()
    if a.code != "all" and a.code not in FIGHTERS:
        raise SystemExit("ERROR: unknown fighter. Codes: " + ", ".join("%s %s" % x for x in FIGHTERS.items()))
    os.makedirs(a.outdir, exist_ok=True)
    ar, prog = Archive(Disc(a.iso)), Program(a.iso)
    if a.code != "all":
        f = Fighter(ar, prog, a.code)
        n = [save(os.path.join(a.outdir, "moves.csv"), f.rows()), save(os.path.join(a.outdir, "chains.csv"), f.chains()), save(os.path.join(a.outdir, "states.csv"), f.states()),
             save(os.path.join(a.outdir, "effects.csv"), f.effects()), save(os.path.join(a.outdir, "attack_rows.csv"), (dict(row=i, **f.attack(i)) for i in range(len(f.atk) // 16))),
             save(os.path.join(a.outdir, "inputs.csv"), (dict(input=t, action=k, function=fn, anim="" if an is None else an, priority=p) for t, k, fn, an, p in f.commands))]
        print("%d attack windows, %d chain steps, %d other animations, %d effects, %d attack rows, %d inputs written to %s" % (*n, a.outdir))
        return
    anti = []
    for c, name in FIGHTERS.items():
        try:
            rows = list(Fighter(ar, prog, c).rows())
        except (StopIteration, KeyError) as e:
            print("%s: skipped (%r)" % (name, e))
            continue
        save(os.path.join(a.outdir, c + "_moves.csv"), rows)
        anti += [dict(fighter=name, **r) for r in rows if r["invincible"] or r["guard_point"] or r["swallows"]]
        print("%s: %d attack windows" % (name, len(rows)))
    save(os.path.join(a.outdir, "antiair.csv"), anti)


if __name__ == "__main__":
    main()
