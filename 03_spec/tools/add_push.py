"""Add to every attack in character_spec.json how far it pushes the opponent, from a Tekken 8 .motbin.

    python add_push.py <moveset.motbin> <character_spec.json>          run it again after build_spec.py

Adds "push": {"block": [metres, frames], "hit": [...], "counter": [...]}; positive = away from the attacker.
In the file: a move points to hit conditions (0x18 bytes: requirement, damage, reaction list); the last one, without a requirement, is the
ordinary hit. A reaction list (0x70) holds 7 pushback numbers: front, back, left, right, front counter hit, lying, block. A pushback
(0x10): frames, distance per frame during them, number of frames after that, first row in the table of their distances (int16, mm).
"""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "games", "tekken8", "adapter"))
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "games", "tekken8", "adapter"))
from tk8motbin import BASE, Motbin, _i16, _u16, _u32, _u64  # noqa: E402

NONE = 0xFFFFFFFFFFFFFFFF


class Push:
    def __init__(self, m):
        self.m, d = m, m.d
        self.lists, self.push, self.rows = (_u64(d, o) + BASE for o in (0x168, 0x1B0, 0x1C0))
        self.n_lists, self.n_push, self.n_rows = (_u64(d, o) for o in (0x178, 0x1B8, 0x1C8))

    def curve(self, i):
        d, o = self.m.d, self.push + i * 0x10
        n, first, more, row = _u16(d, o), _i16(d, o + 2), _u32(d, o + 4), _u64(d, o + 8)
        return [first] * n + [_i16(d, self.rows + 2 * (row + k)) for k in range(more)]

    def conditions(self, start):
        """(requirements, damage, reaction list) for each hit condition of a move"""
        out, i = [], start
        while start != NONE and i < self.m.n_hitconds:
            o = self.m.hitcond_off + i * 0x18
            req = self.m.requirements(_u64(self.m.d, o))
            out.append((req, _u32(self.m.d, o + 8), _u64(self.m.d, o + 0x10)))
            if not req or req[0][0] == 1100:            # no requirement: the list ends here
                break
            i += 1
        return out

    def row(self, k):
        o = self.lists + k * 0x70
        return struct.unpack_from("<7Q", self.m.d, o), struct.unpack_from("<28H", self.m.d, o + 0x38)


def main(path, spec_path):
    m = Motbin(path)
    spec = json.load(open(spec_path, encoding="utf-8"))
    p, n = Push(m), 0
    for s in spec["states"].values():
        s.pop("push", None)
        i = s.get("game_index")
        c = p.conditions(m.move(i)["hitcond_idx"]) if i is not None and s.get("hits") and s.get("level") != "throw" else None
        if c:
            row = p.row(c[-1][2])[0]
            s["push"] = {k: [round(sum(p.curve(row[j])) / 1000, 3), len(p.curve(row[j]))] for k, j in (("block", 6), ("hit", 0), ("counter", 4))}
            n += 1
    json.dump(spec, open(spec_path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("push added to", n, "moves")


if __name__ == "__main__":
    main(*sys.argv[1:]) if len(sys.argv) == 3 else sys.exit(__doc__)
