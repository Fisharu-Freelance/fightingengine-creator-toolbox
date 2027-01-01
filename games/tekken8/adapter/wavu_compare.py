"""Match Wavu-style notation rows to motbin moves via per-state follow-up lists.
python wavu_compare.py <TK8 folder> <kamui.json> <wavu rows> <out.json>"""
import sys, os, re, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "02_normalize", "tools"))
import tk8movelist_map as T
from stance_follow import follow

D = {"u": 0x100, "f": 0x40, "d": 0x4, "b": 0x10, "uf": 0x200, "ub": 0x80, "df": 0x8, "db": 0x2, "n": 0x20}
STATE = {"": "Pl_sKAM00_", "CS.": "Pl_hadoh02", "DPD.": "Pl_hadoh_3", "SWA.": "Pl_sway00B",
         "FC.": "Pl_cKAM00_", "ws": "Pl_cKAM00_", "SS.": "sSIDEL00Rv", "H.": "Pl_sKAM00_", "R.": "Pl_sKAM00_"}

def tok(t):
    t = t.strip().replace("*", "").replace("ws", "")
    m = re.match(r"^([a-zA-Z]*)\+?([1-4](?:\+[1-4])*)?$", t)
    if not m:
        return None
    d, b = m.group(1).lower(), m.group(2)
    bits = 0
    for x in (b or "").split("+"):
        if x:
            bits |= 1 << (int(x) - 1)
    return (D.get(d, 0) if d else 0), bits

def parse(note):
    for p in ("CS.", "DPD.", "SWA.", "FC.", "SS.", "H.", "R.", "ws"):
        if note.startswith(p):
            rest = note[len(p):]
            if p == "H." and rest.startswith("CS."):
                p, rest = "CS.", rest[3:]
            break
    else:
        p, rest = "", note
    parts = [tok(x) for x in rest.split(",")]
    if None in parts:
        return p, None
    if p == "ws":
        parts = [(0x20, parts[0][1])] + parts[1:]
    steps, pre = [], []
    for d, b in parts:          # bare directions belong to the next button press (motion / dash)
        if b == 0:
            pre.append(d)
            continue
        steps.append((pre + [d], b))
        pre = []
    return p, steps

def pick(mp, rows, dirs, btn, want):
    best, score = None, -99
    motion = [x for x in dirs if x not in (0,)]
    for r in rows:
        c = r["cmd"]; lo, hi = c & 0xFFFFFFFF, c >> 32
        if hi == 0 and 0x8014 <= lo < 0x8014 + len(mp.seqs):      # input sequence
            if len(motion) < 2:
                continue
            seq = [(a, b) for a, b in mp.seqs[lo - 0x8014]["inputs"] if a != 0x20]
            if len(seq) != len(motion) or (seq[-1][1] & 0xF) != btn:
                continue
            if not all(a & w for (a, _), w in zip(seq, motion)):
                continue
            s = 4
        else:
            if not hi & 0x40000000 or (hi & 0xF) != btn:
                continue
            d = dirs[-1]
            if d == 0:
                s = 3 if lo in (0, 0x20) else (2 if lo & 0x20 else 0)
            else:
                s = 3 if lo == d else (1 if lo & d else 0)
            if s == 0:
                continue
            if len(motion) > 1:
                s -= 1
        if want and r["startup"]:
            s += 2 if abs(r["startup"] - want) <= 2 else -3
        if r["src"] == "own":
            s += 0.5
        if s > score:
            best, score = r, s
    return best

def main(folder, kamui, rows_path, out):
    mp = T.Mapper(folder, kamui)
    idx = {n: i for i, n in reversed(list(enumerate(mp.names)))}
    res = []
    for line in open(rows_path, encoding="utf-8"):
        note, su, lvl, dmg = line.strip().split("|")
        want = int(re.findall(r"\d+", su)[0])
        p, steps = parse(note)
        entry = {"wavu": note, "startup": su, "level": lvl, "damage": dmg, "moves": [], "status": "missing"}
        if steps is None:
            res.append(entry); continue
        cur = idx[STATE[p]]
        ok = True
        for k, (dirs, btn) in enumerate(steps):
            rows = follow(mp, cur, groups=True)
            last = k == len(steps) - 1
            r = pick(mp, rows, dirs, btn, want if last else None)
            if r is None and len(dirs) > 1:   # dash / motion: take the movement first, then the button
                r = pick(mp, follow(mp, idx["Pl_sDASHF"], groups=True), [dirs[-1]], btn, want if last else None) if dirs[:-1] == [0x40] else None
            if r is None:
                ok = False; break
            entry["moves"].append({k2: r[k2] for k2 in ("move", "idx", "anim", "startup", "frames", "input")})
            cur = r["idx"]
        if ok:
            su_game = entry["moves"][-1]["startup"]
            entry["status"] = "match" if abs(su_game - want) <= 2 else "startup differs (game i%d)" % su_game
        res.append(entry)
    json.dump(res, open(out, "w"), indent=1)
    for e in res:
        print("%-18s %-6s %-3s | %-28s | %s" % (e["wavu"], e["startup"], e["level"], e["status"],
              " > ".join("%s(a%s,i%s)" % (m["move"], m["anim"], m["startup"]) for m in e["moves"])))
    from collections import Counter
    print(Counter(e["status"].split(" (")[0] for e in res))

if __name__ == "__main__":
    main(*sys.argv[1:5])
