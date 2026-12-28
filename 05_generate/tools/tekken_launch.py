"""Launches stay in the air as long as in Tekken 8, instead of FightMan's 48 frames for every launcher.

The wiki gives the attacker's advantage on hit, for example df+2: +33a. The attacker still has (move length - active frame) frames to go, so
    frames from the hit until the opponent can act = move length - first active frame + advantage        (df+2: 49 - 15 + 33 = 67)
The body touches the floor LAND frames before that. Height and poses are FightMan's upper_launch (2 m); only the time is stretched.
One state per length in steps of STEP frames: tk_launch_<frames in the air>.
"""
import json
import os
import re

import gen_fe as G
import tekken_floor as F

SOURCE, AIR, END = "upper_launch", 49, 68          # FightMan's clip: frame of the landing, length
LAND, TUMBLE, STEP = 5, 10, 5                      # TUMBLE: frames for rolling out on the floor (19 in the clip)
SHORT, LONG = 45, 75                               # frames in the air; longer ones (tornado moves: +59a, +71a) would only float


NOTES = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "03_spec", "wavu_paul_notes.json")


def on_counter(move):
    """The wiki's advantage on counter hit, for moves whose table row in the spec doesn't have it."""
    if not hasattr(on_counter, "moves"):
        on_counter.moves = json.load(open(NOTES, encoding="utf-8"))["moves"]
    return "CH " + on_counter.moves.get(move, {}).get("ch", "")


def air_time(st, counter=False):
    """Frames in the air after this move, or None if the wiki gives no airborne advantage."""
    w = st.get("wavu") or {}
    text = w.get("hit") or ""
    ch = re.search(r"CH \+(\d+)a", text) or re.search(r"CH \+(\d+)a", on_counter(w.get("input")))
    m = ch if counter and ch else re.match(r"\+(\d+)a", text)
    if not m or not st.get("hits"):
        return None
    t = st["frames"] - st["hits"][0]["active"][0] + int(m[1]) - LAND
    return max(SHORT, min(LONG, STEP * round(t / STEP)))


def assign(states):
    """Gives every launcher its own length."""
    for st in states:
        for key in ("reaction", "counter_reaction"):
            t = air_time(st, key == "counter_reaction") if st.get(key) == SOURCE else None
            if t:
                st[key] = "tk_launch_%d" % t


def add(folder):
    lengths = set()
    for f in os.listdir(os.path.join(folder, "attacks")):
        lengths |= {int(x) for x in re.findall(r"reaction = tk_launch_(\d+)", open(os.path.join(folder, "attacks", f), encoding="utf-8").read())}
    text = open(os.path.join(folder, "reactions", SOURCE + ".festate"), encoding="utf-8").read()
    block = re.sub(r"(?m)^pose_times = .*\n?", "", F.clip_block(folder, SOURCE))
    labels = {}
    for air in sorted(lengths):
        name, n = "tk_launch_%d" % air, air + TUMBLE
        t = text.replace(SOURCE, name)
        for a, b in ((r"(?m)^frames = \d+", "frames = %d" % n), (r"(?m)^air_hold_frame = \d+", "air_hold_frame = %d" % air),
                     (r"(?m)^air_frames = .*$", "air_frames = 1, %d" % air), (r"(?m)^frame = 48$", "frame = %d" % (air - 1))):
            t, k = re.subn(a, b, t)
            if k != 1:
                raise SystemExit("tekken_launch: %s changed, %r not found once" % (SOURCE, a))
        F.put_state(folder, "reactions", name, t)
        times = [i * AIR / air if i <= air else AIR + (i - air) * (END - AIR) / TUMBLE for i in range(n)]
        F.put_clip(folder, name, block.strip() + "\npose_times = " + ", ".join("%.6g" % (x / 60) for x in times))
        F.add_reaction(folder, name)
        labels[name] = "Launch, %d frames in the air" % air
    return labels
