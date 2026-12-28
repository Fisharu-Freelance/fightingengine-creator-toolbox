"""Recovery and stun as in Tekken 8: when Paul can act after a move, and how long the opponent is stunned by it.

The length of a Tekken clip is not the length of the move: control returns about 10 frames before its end (jab: 39 frames, free after
10 + 19 = 29). The wiki has that number for nearly every move (`recv`, 03_spec/wavu_paul_recovery.json).
    move length = first active frame of the last hit + recovery
    stun        = recovery + advantage       jab: 19 + 1 on block, 19 + 8 on hit
Without this Paul was 8-10 frames slower than in Tekken after everything he did, and early button presses fell out of the input buffer.
The rest of the clip is left out; `idle` blends over it (IDLE_BLEND).
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(os.path.dirname(os.path.dirname(HERE)), "03_spec", "wavu_paul_recovery.json")
USUAL = 9                                          # frames the clip goes on, for moves the wiki gives no recovery for
IDLE_BLEND = 10
LONGEST_CUT = 26                                   # more than that means the wiki's number is about something else (ends lying ...)


def plain(text):
    """Advantage from "+8", "-14c", "+4 (CH +17g)"; None for knockdowns and launches ("+33a", "+20d")."""
    m = re.match(r"([+-]?\d+)(c|g)?(?:\s|$)", text or "")
    return int(m[1]) if m else None


def apply(states, keep=()):
    """Sets `frames`, and `combat_rules` with the two stuns. keep: states with a length of their own."""
    recv = json.load(open(FILE, encoding="utf-8"))["moves"]
    report = []
    for st in states:
        w = st.get("wavu")
        if not w or not st.get("hits") or st.get("level") == "throw":
            continue
        a, old = st["hits"][-1]["active"][0], st["frames"]
        rest = old - a
        m = re.match(r"r(\d+)", recv.get(w["input"]) or "")
        r = int(m[1]) if m else rest - USUAL
        if st["next"] != "idle" or st["state"] in keep or not 0 <= rest - r <= LONGEST_CUT:
            r = rest
        st["frames"] = a + r
        for c in st["commands"]:                   # a follow-up may not wait longer than the move lasts
            c["end"] = min(c["end"], st["frames"])
            c["execute"] = min(c["execute"], st["frames"])
        rules = {}
        block, hit = plain(w["block"]), plain(w["hit"])
        if block is not None and "d" not in w["block"]:
            rules["block_stun"] = max(5, r + block)
        ch = re.search(r"CH \+(\d+)([acdg]?)", w["hit"])
        if hit is not None:
            n = max(5, r + hit)
            # 0 = the reaction's own length. In the air always: a stun would end the flight half-way and drop the body to the floor
            rules["hit_stun"] = "hit.in_air ? 0 : " + (str(n) if not ch else "(hit.counter ? %d : %d)" % (r + int(ch[1]) if ch[2] not in ("a", "d") else 0, n))
        if rules:
            st.setdefault("extra_fields", {}).setdefault("combat_rules", json.dumps(rules, separators=(",", ":")))
        report.append((w["input"], st["state"], old, st["frames"], rules))
    return report


def smooth_idle(folder):
    """The stance blends in over the part of the clip that is left out."""
    import tekken_floor as F
    F.put_clip(folder, "idle", re.sub(r"(?m)^blend_frames = \d+", "blend_frames = %d" % IDLE_BLEND, F.clip_block(folder, "idle")))
