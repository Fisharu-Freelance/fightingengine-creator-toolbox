"""Print a Tekken move's raw cancel list: command, requirement, input window, start frame, option, target.
    python dump_cancels.py <TK8 folder> <kamui data.json> <move name> [<move name> ...]
e.g. python dump_cancels.py TK8_PAUL kamui-hashes/data.json Pl_lp00F Pl_sway00B"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "games", "tekken8", "adapter"))
import stance_follow as SF
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "games", "tekken8", "adapter"))
import tk8movelist_map as T

mp = T.Mapper(sys.argv[1], sys.argv[2])
idx = {n: i for i, n in reversed(list(enumerate(mp.names)))}
for n in sys.argv[3:]:
    i = idx[n]; x = mp.moves[i]
    nxt = mp.names[x["transition"]] if x["transition"] < len(mp.names) else hex(x["transition"])
    print("==", n, i, "len", x["anim_len"], "startup", x["startup"], "->", nxt)
    for c in mp.m.cancels(x["cancel_idx"]):
        t = c["move_id"]; tn = mp.names[t] if t < len(mp.names) else hex(t)
        lab = "GROUP list %d" % t if c["command"] == 0x8012 else SF.lab(mp, c)
        print("  cmd %016x req %5d win %5d-%-5d start %3d opt %4d -> %-18s %s" % (
            c["command"], c["req_idx"], c["window"][0], c["window"][1], c["start_frame"], c["option"], tn, lab))
