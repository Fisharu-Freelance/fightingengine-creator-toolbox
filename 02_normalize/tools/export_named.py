"""Export named Tekken moves (any move, not only the move list) as importer JSON.
    python export_named.py <TK8 folder> <kamui data.json> <outdir> --skeleton s.json NAME [NAME...]"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "games", "tekken8", "adapter"))
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "games", "tekken8", "adapter"))
import tk8movelist_map as T
from export_moves import Hands
from export_throws import track_json
def main(folder, kamui, outdir, names, skeleton=None):
    os.makedirs(outdir, exist_ok=True)
    mp = T.Mapper(folder, kamui)
    rest = {}
    if skeleton:
        for b in json.load(open(skeleton)):
            q = b["rot"]; rest[b["name"]] = [q[0], -q[1], q[2], -q[3]]
    hands = Hands(mp.a, rest)
    for n in names:
        i = mp.names.index(n); an = mp.anim_for(i); A = mp.a.animation(0, an)
        fn = "move_%04d_%s.json" % (i, n)
        json.dump(track_json(n, i, an, A["bones"], A["frames"], hands, mp.m), open(os.path.join(outdir, fn), "w"), separators=(",", ":"))
        print(fn, A["frames"])
if __name__ == "__main__":
    a = sys.argv[1:]; sk = None
    if "--skeleton" in a:
        k = a.index("--skeleton"); sk = a[k + 1]; del a[k:k + 2]
    main(a[0], a[1], a[2], a[3:], sk)
