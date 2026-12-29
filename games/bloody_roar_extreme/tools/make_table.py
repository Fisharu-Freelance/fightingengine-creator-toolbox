"""Step 7: the fighter's move table for the pipeline, from what bre_moves.py read. Edit the result by hand as you like: the build only reads
the tables, and this script does not overwrite them without --force.

    python games/bloody_roar_extreme/tools/make_table.py 01_extract/raw/bloody_roar_extreme/ali characters/alice [--force]

Writes moves.csv, strings.csv, throws.csv, voices.csv and effects.csv. Columns of moves.csv (games/bloody_roar_extreme/tools/bre_system.py reads them):
  id        number of the action in the game's script          input     the game's own notation; motions with spaces: 2 3 6 P
  from      stand, dash, run, crouch, jump, air, lying, back (turned), floor (opponent on the ground), motion; empty = only inside strings
  form      any, or beast                                      clip      animation, frames = its length, one frame more than the move lasts
  start,end active frames of the first hit, damage and stun    more_hits further hits: 26-29:10/10
            in the game's own units, *_beast if a beast has other numbers
  level     high, mid, low, any (stands and crouchers block it)
  limb      punch, kick, throw                                 bones     what hits: bone:radius in mm
  push      size of the push back (empty = from the stun)      launch    height/distance in metres, if it launches
  effect    launch, trip, blow, slam, stagger, down on a normal hit; counter = the same on a counter hit only
  flags     break (guard break; break_beast = only as a beast), oiuchi (made for opponents on the ground), command / g (cancels), drive (Beast Drive)
strings.csv: after = ids played before, input, move = id, until = last frame for the button, starts = frame the next move begins (frames from 1).
"""
import argparse
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bre_moves as M

EFFECT = (("UKI", "launch"), ("FURI", "launch"), ("KORO", "trip"), ("TATA", "slam"), ("BUTT", "blow"), ("YORO", "stagger"), ("DOWN", "down"), ("TDOWN", "down"))
PLACE = {0: "stand", 1: "stand", 2: "stand", 3: "stand", 4: "stand", 5: "stand", 6: "dash", 7: "run", 10: "lying", 11: "back", 12: "back"}


def attributes(seq):
    """Attack flags per action; the newer way of writing them keeps two words, one per form."""
    out = {}
    for n in range(M.ATTACKS, len(seq.actions)):
        try:
            a, e = seq.span(n)
        except (IndexError, ValueError):
            continue
        o, v = a, []
        while o < min(e, a + 64):
            if seq.b[o:o + 3] == b"\x24\x1a\x12":
                v.append(seq.u32(o + 4))
                o += 4
            o += 4
        if v:
            out[n] = [[f for i, f in enumerate(M.FLAGS) if x >> i & 1] for x in v]
    return out


def level(flags):
    k = [x for x in ("LOW", "MIDDLE", "HIGH") if x in flags]
    return {"LOW": "low", "MIDDLE": "mid", "HIGH": "high", "LOW MIDDLE": "any", "MIDDLE HIGH": "mid"}.get(" ".join(k), "mid")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder")
    p.add_argument("out")
    p.add_argument("--force", action="store_true")
    a = p.parse_args()
    seq = M.Seq(next(os.path.join(b, "0000.seq") for b, _, f in os.walk(os.path.join(a.folder, "raw")) if "0000.seq" in f and os.path.basename(b) != "cmn"))
    attr = attributes(seq)
    read = lambda n: list(csv.DictReader(open(os.path.join(a.folder, "moves", n), encoding="utf-8")))
    strings, listed = read("strings.csv"), {int(r["action"]): r for r in read("moves.csv")}
    inputs = [r for r in read("inputs.csv") if int(r["action"]) < 384]
    # which attack a button gives: fixed places, the input list, the string lists. moves.csv lists actions with the same content once,
    # under the first number
    want = {}
    for block, button in M.BLOCKS:
        for place, d in M.PLACES.items():
            want[M.ATTACKS + block + place] = (PLACE[place], (d if place < 6 else "2" if place == 12 else "") + button)
        want[192 + block // 16] = ("floor", "2" + button)
    extra = {}
    for r in inputs:
        n, w = int(r["action"]), r["when"]
        kind = "jump" if w.startswith("jump") else "air" if w.startswith("in the air") else "motion"
        inp = "8" + r["input"] if kind == "jump" else r["input"]
        if n in want or n in extra:
            extra[n][1].append(inp)
        else:
            extra[n] = (kind, [inp])
    want.update({n: (k, " | ".join(i)) for n, (k, i) in extra.items()})
    for r in strings:
        want.setdefault(int(r["action"]), ("", ""))
    rows = []
    for n in sorted(want):
        same = seq.actions.index(seq.actions[n])                      # not the nearest number before it: 5B and j.6B got a wrong move that way
        if same not in listed:
            print("not readable, left out:", n, *want[n])
            continue
        r = listed[same]
        where, inp = want[n]
        if not r["active"] and n != 281:
            print("no active frames, left out:", n, where, inp)
            continue
        two = attr.get(n) or attr.get(same) or [[]]
        f = two[0]
        spans = [tuple(map(int, x.split("-"))) for x in r["active"].split()]
        power, beast = [x.replace("*gauge", "") for x in r["power"].split()], [x.replace("*gauge", "") for x in r["power_beast"].split()]
        good = [(s, w) for s, w in zip(spans, power) if s[0] <= s[1] and w != "0/0" and "/" in w]
        if n == 281:
            good = []
        eff = lambda fl: next((e for x, e in EFFECT if x in fl), "")
        e = eff(f)
        launch = r["launch_m"].split()
        if e == "down" and launch:
            e = "launch"
        if len(two) > 1 and "UKI" in f:
            m = re.search(r"0x(\w+)", r["push"])
            launch = ["%.2f/%.2f" % M.launch(int(m.group(1), 16))] if m else launch
        d, st = good[0][1].split("/") if good else ("0", "0")
        bd, bs = beast[0].split("/") if beast and "/" in beast[0] else ("", "")
        bones = sorted({b for b in r["hit_bones_radius"].split()}, key=lambda x: r["hit_bones_radius"].index(x))
        flags = [t for x, t in (("BREAK", "break"), ("OIUCHI", "oiuchi"), ("BDRIVE", "drive"), ("COMBO", "")) if x in f and t] + [x.lower() for x in r["cancel"].split("+") if x]
        if len(two) > 1:                                             # flags of the newer kind: one set as a human, one as a beast
            flags += ["break_beast"] if "BREAK" in two[1] and "BREAK" not in f else []
            flags += ["g"] if {"CANCEL", "SPECIAL"} <= set(f) and "g" not in flags else []
            flags += ["command"] if "ATKCAN" in f and "command" not in flags else []
        rows.append(dict(id=n, input=inp, **{"from": where}, form="beast" if "BEAST" in f or r["form"] == "beast" else "any",
                         name=("run " if where == "run" else "66" if where == "dash" else where + " " if where in ("air", "lying", "back") else "") + inp.split(" | ")[0]
                         if inp else r["input"].split(" | ")[0], clip=r["clip_file"], frames=r["clip_frames"], start=good[0][0][0] if good else "", end=good[0][0][1] if good else "",
                         level=level(f), limb="punch" if "PUNCH" in f else "kick" if "KICK" in f else "", damage=d, stun=st, damage_beast=bd, stun_beast=bs,
                         more_hits=" ".join("%d-%d:%s" % (s[0], s[1], w) for s, w in good[1:]), bones=" ".join(bones),
                         effect="" if "COUNTER" in f else e, counter=e if "COUNTER" in f else "",
                         launch=launch[0] if launch and e == "launch" else "", flags=" ".join(flags)))
    out = {"moves.csv": rows,
           "strings.csv": [dict(after=" ".join((s + " " + r["after"]).split()), input=r["input"], move=r["action"], until=r["press_until"], starts=r["next_starts"])
                           for r in strings for s in r["start_actions"].split()],
           "throws.csv": [r for r in read("throws.csv")], "voices.csv": [r for r in read("voices.csv")], "effects.csv": [r for r in read("effects.csv")]}
    os.makedirs(a.out, exist_ok=True)
    for name, x in out.items():
        path = os.path.join(a.out, name)
        if os.path.exists(path) and not a.force:
            print("exists, left alone (use --force to write it again):", path)
            continue
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, list(x[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(x)
        print("%s: %d rows" % (path, len(x)))


if __name__ == "__main__":
    main()
