"""Map Tekken 8 Practice move-list rows (.mvl) to motbin moves and anmbin animations.

    python tk8movelist_map.py <TK8_folder> <kamui.json> <out.json>
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tk8motbin import Motbin, input_sequences, label  # noqa: E402
from tk8anim import Anmbin  # noqa: E402
import tk8mvl  # noqa: E402

MVL_DIR = {"U": 0x100, "F": 0x40, "D": 0x4, "B": 0x10, "U/F": 0x200, "U/B": 0x80,
           "F/D": 0x8, "D/B": 0x2, "N": 0x20}
PRESS = 0x40000000
GROUP = 0x8012
SEQ_BASE = 0x8014


def parse_token(tok):
    tok = tok.strip()
    if "+" in tok and tok.split("+")[0] in MVL_DIR:
        d, rest = tok.split("+", 1)
        dbits = MVL_DIR[d]
    elif tok in MVL_DIR:
        return MVL_DIR[tok], 0
    else:
        dbits, rest = 0, tok
    bbits = 0
    for b in rest.split("+"):
        if b in ("1", "2", "3", "4"):
            bbits |= 1 << (int(b) - 1)
    return dbits, bbits


class Mapper:
    def __init__(self, folder, kamui_path):
        self.m = Motbin(os.path.join(folder, "moveset.motbin"))
        self.a = Anmbin(os.path.join(folder, "moveset.anmbin"))
        self.seqs = input_sequences(self.m)
        kamui = {int(k): v for k, v in json.load(open(kamui_path)).items()}
        self.moves = [self.m.move(i) for i in range(self.m.n_moves)]
        self.names = [kamui.get(x["name_key"], "move_%d" % i) for i, x in enumerate(self.moves)]
        self.pool = {self.a.entry(0, i)[0]: i for i in range(self.a.pool_counts[0])}
        self.stance = self.names.index("Pl_sKAM00_")

    def candidates(self, move):
        out = []
        for c in self.m.cancels(self.moves[move]["cancel_idx"]):
            if c["command"] == GROUP:
                out.extend(self.m.cancels(c["move_id"], group=True))
            elif c["move_id"] != 0x8000:
                out.append(c)
        return [c for c in out if c["move_id"] < len(self.moves)]

    def match(self, move, dirs, final_btn):
        """dirs: list of direction bits before/with the button (motion); final_btn bits."""
        cands = self.candidates(move)
        if len(dirs) > 1:  # motion input -> input sequence
            want = [x for x in dirs]
            for c in cands:
                cmd = c["command"] & 0xFFFFFFFF
                if cmd < SEQ_BASE or (c["command"] >> 32) or cmd - SEQ_BASE >= len(self.seqs):
                    continue
                seq = [(d, b) for d, b in self.seqs[cmd - SEQ_BASE]["inputs"] if d != 0x20 or b]
                if len(seq) != len(want):
                    continue
                if all(sd & wd for (sd, _), wd in zip(seq, want)) and (seq[-1][1] & 0xF) == final_btn:
                    return c
            return None
        d = dirs[0] if dirs else 0
        exact, loose = None, None
        for c in cands:
            lo, hi = c["command"] & 0xFFFFFFFF, c["command"] >> 32
            if not (hi & PRESS) or (hi & 0xF) != final_btn:
                continue
            if (d == 0 and lo in (0, 0x20)) or lo == d:
                exact = exact or c
            elif d and lo & d:
                loose = loose or c
        return exact or loose

    def anim_for(self, move):
        if move >= self.a.move_counts[0]:
            return None
        return self.pool.get(self.a.move_hash(0, move))

    def resolve(self, demo_cmd):
        toks = [t for t in demo_cmd.split(",") if t.strip()]
        if not toks:
            return None
        parsed = [parse_token(t) for t in toks]
        steps, cur, i = [], self.stance, 0
        while i < len(parsed):
            # gather motion: leading direction-only tokens followed by a button token
            j = i
            while j < len(parsed) and parsed[j][1] == 0:
                j += 1
            if j >= len(parsed):
                return {"steps": steps, "complete": False}
            dirs = [p[0] for p in parsed[i:j]] + ([parsed[j][0]] if parsed[j][0] else [])
            c = self.match(cur, dirs if len(dirs) > 1 else dirs, parsed[j][1])
            if c is None and len(dirs) > 1:
                c = self.match(cur, [parsed[j][0]] if parsed[j][0] else [], parsed[j][1])
            if c is None:
                return {"steps": steps, "complete": False, "failed_at": toks[i:j + 1]}
            mv = c["move_id"]
            steps.append(mv)
            cur, i = mv, j + 1
        return {"steps": steps, "complete": True}

    def describe(self, move):
        x = self.moves[move]
        chain, seen, t = [], {move}, x["transition"]
        while t < len(self.moves) and t not in seen and t != self.stance and len(chain) < 4:
            chain.append(t)
            seen.add(t)
            t = self.moves[t]["transition"]
        return {
            "move": move, "name": self.names[move], "startup": x["startup"], "recovery": x["recovery"],
            "anim_len": x["anim_len"], "hitboxes": x["hitboxes"], "anim": self.anim_for(move),
            "damage": self.m.hit_damage(x["hitcond_idx"]),
            "then": [{"move": c, "name": self.names[c], "anim": self.anim_for(c), "anim_len": self.moves[c]["anim_len"]}
                     for c in chain],
        }


def main(folder, kamui, out):
    mp = Mapper(folder, kamui)
    rows = tk8mvl.load(os.path.join(folder, "moveset.mvl"))
    result = []
    for r in rows:
        if r["kind"] != "move" or not r["demo_cmd"]:
            continue
        res = mp.resolve(r["demo_cmd"])
        entry = {"row": r["i"], "jp": r["jp"][0] if r["jp"] else "", "keys": r["keys"][:2], "command": r["demo_cmd"],
                 "complete": bool(res and res["complete"]),
                 "moves": [mp.describe(s) for s in (res["steps"] if res else [])]}
        if res and not res["complete"]:
            entry["failed_at"] = res.get("failed_at")
        result.append(entry)
    json.dump(result, open(out, "w"), ensure_ascii=False, indent=1)
    ok = sum(e["complete"] for e in result)
    print("rows", len(result), "fully resolved", ok)


if __name__ == "__main__":
    main(*sys.argv[1:4])
