"""High and low crush: when does a move count as crouching (highs miss) or as jumping (lows miss, a hit juggles)? Read from the game.

    python 03_spec/tools/add_crush.py <moveset folder>        after build_spec.py; writes "body" into 03_spec/character_spec.json

Every move of Tekken 8 has a status (`vuln` in the moveset); property 0x81FC changes it at a frame; a jumping move has its first and last airborne
frame. Bits, read from moves whose state is known (d/b+1, crouch dash, hopkick, jump): 0x1 = crouching, 0xC000 together = jumping.
"body" is a list of {"frames": [first, last], "is": "crouching" or "jumping"}, frames from 1; "no_low" = last frame on which lows miss, if earlier.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "games", "tekken8", "adapter"))
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "games", "tekken8", "adapter"))
import tk8motbin as T

SPEC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "character_spec.json")
CHANGE = 0x81FC
# Last frame of the low crush where it ends before the juggle state does: not found in the moveset, so from Wavu's "js" and "fs" tags
# (js9~29 fs30~32). Wavu counts CS and DPD moves one frame later than the game. Moves that are not listed: the same as the airborne frames.
LOW_CRUSH_END = {"Co_jprk00F": 29, "pol_sjk00F": 29, "pol_ki00": 30, "Pl_abise": 31, "Pl_hadoh_3WK": 34, "pol_ki01": 15, "pol_sjk10F": 15}
ALWAYS = {0, 1100}                                               # requirement 0 = always, 1100 = end of the list


def status(v):
    return "jumping" if v & 0xC000 == 0xC000 else "crouching" if v & 1 else ""


def body(mb, index, frames):
    m = mb.move(index)
    now, at, out = status(m["vuln"]), 1, []
    air = m["airborne"]
    steps = [(max(1, x["frame"] & 0x3FFF), x["value"]) for x in T.extraprops(mb, index)
             if x["id"] == CHANGE and {r[0] for r in mb.requirements(x["req"])} <= ALWAYS]
    for frame, v in sorted(steps) + [(frames + 1, None)]:
        a, b = (max(at, air[0]), min(frame - 1, air[1])) if now == "jumping" else (at, frame - 1)
        if now and a <= min(b, frames):
            out.append({"frames": [a, min(b, frames)], "is": now})
        now, at = status(v or 0), frame
    return out


def main(folder):
    mb = T.Motbin(os.path.join(folder, "moveset.motbin"))
    spec = json.load(open(SPEC, encoding="utf-8"))
    n = 0
    for name, st in spec["states"].items():
        st.pop("body", None)
        b = body(mb, st["game_index"], st["frames"]) if st.get("game_index") is not None else []
        for x in b:
            if x["is"] == "jumping" and name in LOW_CRUSH_END:
                x["no_low"] = LOW_CRUSH_END[name]
        if b:
            st["body"], n = b, n + 1
            print("%-16s %-14s %s" % (name, (st.get("wavu") or {}).get("input") or "", ", ".join("%s %d-%d" % (x["is"], *x["frames"]) for x in b)))
    json.dump(spec, open(SPEC, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("%d states crouch or jump" % n)


if __name__ == "__main__":
    main(sys.argv[1])
