"""Makes the first move table out of the game's data: standing and crouching normals, command normals, the cancels between them.

    python games/project_justice/tools/pj_table.py zaki            -> characters/zaki/moves.csv, 01_extract/raw/project_justice/zaki/clips_moves/

Needs the output of pj_extract.py. Inputs: 1 2 3 4 = light punch, heavy punch, light kick, heavy kick (P1 P2 K1 K2).
- The game blends into a move for a few ticks before the clip runs (start-up = first tick + blend). The clips here have these frames baked in, from the standing pose.
- What hits: the hand or foot that is furthest in front on the first hitting frame (measured, the game stores no limb).
- Level: only crouching guard = low, only standing guard = overhead, both = any (as the wiki's move lists have it).
- Air attacks (rules = air): one button in a jump. What each goes into is printed; it belongs in `chains` of the recipe.
- characters/<name>/strings.csv adds specials and strings: input, after ("d,db,b+1 > 1"), cancel, state (address in moves.json), name, rules;
  then = clips that program code plays after the first one, "1133@111-175" = part of one; cut = part of the first clip, "18-37";
  boxes, flight, leap, safe, freeze = as in the move table (build_character.py); first, active, damage, level only where the hit comes from program code (level none = no hit).
- Moves that run from program code (specials) are not in it: their order in time is not read. It stops if moves.csv was edited by hand; delete that file to start over.
"""
import csv
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PIPE = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
MARK = "#made by pj_table.py"
EXTRA = ("boxes", "flight", "leap", "safe", "freeze")               # columns of strings.csv that go into the move table as they are
DIRS = {"5": "", "6": "f+", "4": "b+", "3": "df+", "2": "d+", "8": "u+"}
BUTTON = {"P1": "1", "P2": "2", "K1": "3", "K2": "4"}
LIMB = {"L_Hand": "L_Forearm", "R_Hand": "R_Forearm", "L_Foot": "L_Shin", "R_Foot": "R_Shin"}


def matrix(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def places(bones, clip, f):
    """{bone: place in the game's centimetres}, x to the side, +y forward, z up"""
    out = {}
    for i, b in enumerate(bones):
        t = clip["tracks"].get(b["name"], {})
        at = lambda k, rest: t[k][min(f, len(t[k]) - 1)] if t.get(k) else rest
        m, p = matrix(at("q", b["rot"])), np.array(at("p", b["pos"]), float)
        if b["parent"] >= 0:
            pm, pp = out[bones[b["parent"]]["name"]]
            m, p = pm @ m, pp + pm @ p
        out[b["name"]] = (m, p)
    return {k: v[1] for k, v in out.items()}


def blended(clip, idle, blend, start):
    """The clip from `start`, with `blend` frames from the standing pose in front"""
    new = dict(clip, tracks={})
    for b, t in clip["tracks"].items():
        new["tracks"][b] = {}
        for k, rows in t.items():
            a = np.array(rows[min(start, len(rows) - 1)], float)
            z = np.array(idle["tracks"].get(b, {}).get(k, [a])[0], float)
            if k == "q" and np.dot(a, z) < 0:
                z = -z
            head = []
            for i in range(blend):
                v = z + (a - z) * i / blend
                head.append([round(float(x), 6) for x in (v / np.linalg.norm(v) if k == "q" else v)])
            new["tracks"][b][k] = head + rows[start:]
    new["frames"] = clip["frames"] - start + blend
    return new


def main(name):
    raw = os.path.join(PIPE, "01_extract", "raw", "project_justice", name)
    load = lambda p: json.load(open(os.path.join(raw, p), encoding="utf-8"))
    M, bones, idle = load("moves.json"), load(name.replace("powered_akira", "p_akira") + "_skeleton.json"), load("clips/own_1001.json")
    states, table, out, seen = M["states"], os.path.join(PIPE, "characters", name, "moves.csv"), os.path.join(raw, "clips_moves"), {}
    if os.path.exists(table):
        text = open(table, encoding="utf-8").read()
        rows = [r for r in text.splitlines()[1:] if r and not r.lstrip('"').startswith("#")]
        if rows and MARK not in text:
            raise SystemExit("%s was written by hand; not replaced" % table)
    os.makedirs(out, exist_ok=True)
    rows = []

    def add(key, button, after="", cancel="", rules="", own=None, then=(), cut=None):
        s = states.get(key)
        hit = own or (s and (s.get("hit") or next((h for h in s.get("chain", []) if "first" in h), None)))
        if not hit or not s.get("clip"):
            return None
        chain, b, st = not s.get("hit") and not own, s["blend"], s["start"]
        clip = load("clips/own_%04d.json" % s["clip"])
        a, z = cut or (0, clip["frames"] - 1)
        if cut:                                                 # only a part of the clip
            clip = dict(clip, frames=z - a + 1, tracks={n: {k: v[a:z + 1] or v[-1:] for k, v in t.items()} for n, t in clip["tracks"].items()})
            st = 0
        first = 1 if own and own["level"] == "none" else max(2, hit["first"] - st + b)     # frame 1 is too early for the swap standing / crouching guard
        new = "%s_%04d_b%d" % (name, s["clip"], b) + ("_%d_%d" % cut if cut else "") + "".join("_" + x.replace("@", "_").replace("-", "_") for x in then)
        c = blended(clip, idle, b, st)
        for x in then:                                          # program code plays another clip after it
            x, _, part = x.partition("@")
            d = load("clips/own_%04d.json" % int(x))
            if part:
                a, z = (int(v) for v in part.split("-"))
                d = dict(d, frames=z - a + 1, tracks={n: {k: v[a:z + 1] or v[-1:] for k, v in t.items()} for n, t in d["tracks"].items()})
            for bone, t in d["tracks"].items():
                old = c["tracks"].setdefault(bone, {})
                for k, values in t.items():
                    old[k] = (old.get(k) or [values[0]] * c["frames"])[:c["frames"]]
                    old[k] += old[k][-1:] * (c["frames"] - len(old[k])) + values
            c["frames"] += d["frames"]
        c["name"] = c["move"] = new
        json.dump(c, open(os.path.join(out, new + ".json"), "w"))
        P = places(bones, c, first)
        limb = "R_Hand" if chain else max(LIMB, key=lambda k: P[k][1])
        up = P[limb][2]
        level = "any" if chain else {"crouch": "low", "stand": "overhead"}.get(hit["guard"], "any")     # guard in the chain records is misread: players block both standing or crouching
        rows.append([button, after, cancel, "%s clip %d%s" % (M["name"], s["clip"], " (chain)" if chain else ""), new, c["frames"], first, first + hit["frames"] - 1, level, hit["damage"], limb, LIMB[limb], 0.35 if chain else "", "", "", "", rules])
        return s
    for q in M["commands"]:
        d, b = q["input"][:1], q["input"][1:]
        if q["conditions"] not in ("00000001", "00000002", "00000003") or b not in BUTTON or d not in DIRS or q.get("to") not in states:
            continue
        if q["stance"] == "crouch":
            d = "2"
        key = DIRS[d] + BUTTON[b]
        if key in seen:
            continue
        s = add(q["to"], key)
        if s:
            seen[key] = s
    air = {}                                                   # one button in a jump; their cancels go in the recipe's `chains`
    for q in M["commands"]:
        b = q["input"][1:]
        if q["stance"] == "air" and q["input"][:1] == "5" and b in BUTTON and b not in air and not q["gauge"] and q.get("to") in states:
            air[b] = add(q["to"], BUTTON[b], rules="air")
    links = {BUTTON[b]: sorted({BUTTON[c["input"][1:]] for c in s.get("cancels", []) if c.get("input", "")[:1] == "5" and c["input"][1:] in BUTTON}) for b, s in air.items() if s}
    for key, s in list(seen.items()):
        done = set()
        for c in s.get("cancels", []):
            d, b = c.get("input", "")[:1], c.get("input", "")[1:]
            if d == "5" and b in BUTTON and b not in done and c["to"] in states:
                done.add(b)
                add(c["to"], BUTTON[b], key, c["first"] + s["blend"])
    more = os.path.join(PIPE, "characters", name, "strings.csv")
    if os.path.exists(more):                                  # specials and long strings, by hand: which state, and its hit where program code makes it
        for r in csv.DictReader(l for l in open(more, encoding="utf-8") if not l.startswith("#")):
            own = {"first": int(r["first"] or 0), "frames": int(r["active"] or 1), "damage": r["damage"] or 0, "guard": "", "level": r["level"]} if r["level"] else None
            s = add(r["state"], r["input"], r["after"], r["cancel"], r["rules"], own, (r.get("then") or "").split(), tuple(int(x) for x in r["cut"].split("-")) if r.get("cut") else None)
            if not s:
                raise SystemExit("strings.csv: %s after %s: state %s has no hit data; fill in first, active, damage, level" % (r["input"], r["after"], r["state"]))
            if own:
                rows[-1][8] = r["level"]
            rows[-1] += [r.get(k) or "" for k in EXTRA]
            if r["name"]:
                rows[-1][3] = r["name"]
    with open(table, "w", encoding="utf-8", newline="") as f:
        f.write("input,after,cancel,name,clip,frames,start,end,level,damage,bone,from_bone,radius,reaction,counter,air,rules,%s\n%s: normals and their cancels straight from the game's data; the chain's reach (radius 0.35) is a stand-in\n" % (",".join(EXTRA), MARK))
        csv.writer(f, lineterminator="\n").writerows(r + [""] * (17 + len(EXTRA) - len(r)) for r in rows)
    print("%s: %d moves, %d of them cancels" % (name, len(rows), sum(bool(r[1]) for r in rows)))
    print("in the air, goes into:", links)
    for r in rows:
        print("  ", *[str(x) for x in r[:13]])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
