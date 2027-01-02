"""Per-state follow-up tables: python stance_follow.py <TK8 folder> <kamui.json> state1 state2 ..."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "games", "tekken8", "adapter"))
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "games", "tekken8", "adapter"))
import tk8movelist_map as T
from tk8motbin import label

def lab(mp, c):
    lo, hi = c["command"] & 0xFFFFFFFF, c["command"] >> 32
    if hi == 0 and 0x8014 <= lo < 0x8014 + len(mp.seqs):
        return "SEQ[" + " ".join(label(a, b) for a, b in mp.seqs[lo - 0x8014]["inputs"] if a != 0x20 or b) + "]"
    return label(lo, hi & 0xF) if hi & 0x40000000 else "hold " + label(lo, hi & 0xF)

def follow(mp, move, groups=False):
    rows = []
    for c in mp.m.cancels(mp.moves[move]["cancel_idx"]):
        if c["command"] == 0x8012:
            if groups:
                rows += [(r, "shared") for r in mp.m.cancels(c["move_id"], group=True)]
            continue
        rows.append((c, "own"))
    out = []
    for c, src in rows:
        t = c["move_id"]
        if t >= len(mp.moves):
            continue
        x = mp.moves[t]
        out.append(dict(cmd=c["command"], input=lab(mp, c), move=mp.names[t], idx=t, anim=mp.anim_for(t), startup=x["startup"],
                        frames=x["anim_len"], window=c["window"], start_frame=c["start_frame"], req=c["req_idx"], src=src))
    return out

if __name__ == "__main__":
    mp = T.Mapper(sys.argv[1], sys.argv[2])
    idx = {n: i for i, n in reversed(list(enumerate(mp.names)))}
    for n in sys.argv[3:]:
        i = idx[n]
        print("== %s (#%d, anim %s, %d f, -> %s)" % (n, i, mp.anim_for(i), mp.moves[i]["anim_len"],
              mp.names[mp.moves[i]["transition"]] if mp.moves[i]["transition"] < len(mp.names) else hex(mp.moves[i]["transition"])))
        for r in follow(mp, i):
            print("   %-22s %-20s anim %-5s i%-3s %3sf win %s req %s" % (r["input"], r["move"], r["anim"], r["startup"], r["frames"], r["window"], r["req"]))
