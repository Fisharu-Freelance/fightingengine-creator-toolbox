"""Build character_spec.json: everything the FightingEngine generator needs, from game data + Wavu.

    python build_spec.py <TK8 folder> <kamui.json> <movelist.json> <wavu_full.txt> <out.json>

Per state: motion clip, frames, hits (active frames + segments on bones), damage/level (Wavu first),
reaction keys (from Wavu on-hit notes), and commands into other selected states (from the game's own
cancel lists, with real windows). Frames are 1-based and inclusive, as in FightingEngine state files.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tk8movelist_map as T  # noqa: E402
from stance_follow import follow  # noqa: E402
from tk8motbin import _u32, _i32, MOVE_SIZE  # noqa: E402
import struct  # noqa: E402

# Tekken hitbox limb index -> Paul / FightMan bone (joint at the bone head)
LIMB = {0x01: "Hip", 0x02: "Spine1", 0x03: "Spine2", 0x04: "Neck", 0x05: "Head",
        0x06: "R_Shoulder", 0x07: "R_UpperArm", 0x08: "R_LowerArm", 0x09: "R_Hand",
        0x0A: "L_Shoulder", 0x0B: "L_UpperArm", 0x0C: "L_LowerArm", 0x0D: "L_Hand",
        0x0E: "R_UpperLeg", 0x0F: "R_LowerLeg", 0x10: "R_Foot",
        0x11: "L_UpperLeg", 0x12: "L_LowerLeg", 0x13: "L_Foot"}
DEFAULT_RADIUS = {"Hand": 0.12, "Foot": 0.13, "LowerLeg": 0.12, "LowerArm": 0.11}
NUMPAD = {0x2: 1, 0x4: 2, 0x8: 3, 0x10: 4, 0x20: 5, 0x40: 6, 0x80: 7, 0x100: 8, 0x200: 9}
BUTTON = {1: 64, 2: 32, 4: 16, 8: 128}           # Tekken 1-4 -> FE B7 (D key), B6 (F), B5 (C), B8 (V): a 2x2 square
LEVEL = {"h": "high", "m": "mid", "M": "mid", "l": "low", "L": "low", "sl": "low", "s": "special_mid",
         "m!": "unblockable", "t": "throw"}


def snake(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def wavu_table(path):
    rows = {}
    for line in open(path, encoding="utf-8"):
        if not line.strip():
            continue
        f = line.rstrip("\n").split("|")
        rows[f[0]] = {"startup": f[1], "level": f[2], "damage": f[3], "block": f[4], "hit": f[5]}
    return rows


def norm_input(s):
    s = re.sub(r"\s*\(.*?\)", "", s).strip()
    return s.split(" / ")[0].strip()


NOTES = {}                 # Wavu on-hit notes with counter-hit column and tags (wavu_paul_notes.json, next to the wavu text)


def pick_reaction(lvl, note):
    """FightMan reaction key for one Wavu advantage such as "+26a (-10) FDFA".
    a = airborne: a combo launch only when the opponent cannot tech away; otherwise they are knocked away.
    d = down: face down (FDFA), blown away (a tech leaves them far behind, e.g. -19) or an ordinary knockdown."""
    m = re.match(r"([+-]?\d+)([a-z]*)\s*(?:\(([+-]?\d+)\))?", note.strip())
    adv, kind, tech = (int(m.group(1)), m.group(2), int(m.group(3)) if m.group(3) else None) if m else (0, "", None)
    if "a" in kind:
        if tech is not None:
            return "upper_launch" if tech >= 15 else "launch" if tech >= 10 else "blowback"
        return "upper_launch" if adv >= 27 else "launch" if adv >= 18 and "FUFA" not in note else "knockdown"
    if "d" in kind:
        if tech is not None and tech <= -15 and adv > 0:
            return "blowback"
        return "back_fall" if "FDFA" in note else "knockdown"
    return {"high": "hit_high", "low": "hit_low"}.get(lvl, "hit_mid")


def reactions(level, hit, inp=None):
    """Reaction keys FightMan understands, chosen from Wavu's on-hit notes for normal and counter hits."""
    lvl = LEVEL.get(level, "mid")
    n = NOTES.get(inp)
    if n:
        normal, ch = n["hit"], n.get("ch", "")
    else:
        m = re.search(r"CH ([^)]*(?:\([^)]*\))?)\)", hit or "")
        normal, ch = re.sub(r"\(CH .*", "", hit or ""), m.group(1) if m else ""
    r = {"reaction": pick_reaction(lvl, normal),
         "guard_reaction": {"high": "guard_high", "low": "guard_low"}.get(lvl, "guard_mid"),
         "counter_reaction": pick_reaction(lvl, ch or normal),
         "air_reaction": "air_hit"}
    for tag in (n or {}).get("tags", []):
        r[tag] = True
    return r


def hitbox_floats(m, idx, h):
    o = m.moves_off + idx * MOVE_SIZE + 0x160 + h * 0x30
    return list(struct.unpack_from("<8f", m.d, o + 0x0C))


def segments(mp, idx):
    """Group the move's hitboxes into hits: same active window -> one hit with several segments."""
    x = mp.moves[idx]
    hits = {}
    for h, hb in enumerate(x["hitboxes"]):
        loc = int(hb["location"], 16)
        if loc == 0:
            continue
        a, b = (loc >> 8) & 0xFF, loc & 0xFF
        bone_a = LIMB.get(a) or LIMB.get(b)
        bone_b = LIMB.get(b) or bone_a
        if not bone_b:
            continue
        fl = hitbox_floats(mp.m, idx, h)
        r = fl[0] / 1000.0 if fl[0] > 0 else next((v for k, v in DEFAULT_RADIUS.items() if bone_b.endswith(k)), 0.12)
        key = (hb["start"], hb["last"])
        seg = {"name": "seg%d" % (len(hits.get(key, [])) + 1), "bone": bone_a if a else bone_b,
               "end_bone": bone_b, "radius": round(r, 3)}
        hits.setdefault(key, [])
        if seg["bone"] + seg["end_bone"] not in [s["bone"] + s["end_bone"] for s in hits[key]]:
            hits[key].append(seg)
    out = [{"active": [s, l], "segments": segs} for (s, l), segs in sorted(hits.items()) if segs]
    # merge overlapping windows (FightingEngine hits cannot overlap)
    merged = []
    for hgt in out:
        if merged and hgt["active"][0] <= merged[-1]["active"][1]:
            merged[-1]["active"][1] = max(merged[-1]["active"][1], hgt["active"][1])
            for s in hgt["segments"]:
                if s["bone"] + s["end_bone"] not in [t["bone"] + t["end_bone"] for t in merged[-1]["segments"]]:
                    merged[-1]["segments"].append(dict(s, name="seg%d" % (len(merged[-1]["segments"]) + 1)))
        else:
            merged.append(hgt)
    return merged


def fe_input(mp, cmd):
    lo, hi = cmd & 0xFFFFFFFF, cmd >> 32
    if hi == 0 and 0x8014 <= lo < 0x8014 + len(mp.seqs):
        seq = mp.seqs[lo - 0x8014]
        steps = []
        for d, b in seq["inputs"]:
            dirs = [n for bit, n in NUMPAD.items() if d & bit]
            st = {"directions": dirs}
            btn = sum(v for bit, v in BUTTON.items() if b & bit)
            if btn:
                st["buttons"] = btn
            steps.append(st)
        return {"window": max(1, min(64, seq["window"] or 20)), "steps": steps}
    if not hi & 0x40000000:
        return None                                   # held/automatic transitions are not player commands
    btn = sum(v for bit, v in BUTTON.items() if hi & bit)
    if not btn:
        return None
    dirs = [n for bit, n in NUMPAD.items() if lo & bit]
    return {"directions": dirs, "buttons": btn}


PAUL_ID = 0                                       # requirement 220 = "character id is"
REQ_CHARACTER = 220
# direction-only cancels (no button) kept from the game's lists: stance -> Deep Dive, and leaving Deep Dive.
# Pl_sway_3 is Deep Dive entered from Sway; it has the same follow-ups as Pl_hadoh_3 and no clip of its own here.
HOLD_ALIAS = {"Pl_sway_3": "Pl_hadoh_3"}
HOLD_TARGETS = {"Pl_hadoh_3": None, "cr2st_00B": "movement_set_crouch_end_back"}   # None = the spec's own state
HOLD_SOURCES = {"Pl_sway00B", "Pl_4WK", "Pl_6WK", "Pl_hadoh00", "Pl_hadoh02", "Pl_3WK", "Pl_hadoh_3"}
# cancel lists of states that have no clip in the spec but whose follow-ups FightMan's movement states need
MOVEMENT_LISTS = {"sidestep_left": "sSTEP_01L", "sidestep_right": "sSTEP_01R"}


def commands_for(mp, idx, selected, fe_name, is_idle=False):
    """Player commands of one game move into selected states: its own cancels and every shared group list
    (command 0x8012), in the game's order, which is also its priority."""
    x = mp.moves[idx]
    cmds, seen, blocked = [], set(), []
    for r in follow(mp, idx, groups=True):
        if r["src"] == "shared" and any(q[0] == REQ_CHARACTER and q[1] != PAUL_ID for q in mp.m.requirements(r["req"])):
            continue                                  # another character's entry in a common list
        s, e2 = r["window"]
        start = max(1, s)
        end = max(start, x["anim_len"] if e2 >= 32767 or e2 > x["anim_len"] else e2)
        lo, hi = r["cmd"] & 0xFFFFFFFF, r["cmd"] >> 32
        target, move = None, HOLD_ALIAS.get(r["move"], r["move"])
        if hi == 0 and 0 < lo < 0x8000:
            if mp.names[idx] not in HOLD_SOURCES or move not in HOLD_TARGETS or move == mp.names[idx]:
                continue
            target = HOLD_TARGETS[move] or fe_name[move]
            inp = {"directions": [n for bit, n in NUMPAD.items() if lo & bit]}
            execute = max(start, r["start_frame"])    # stance changes wait for the game's start frame
        else:
            inp = fe_input(mp, r["cmd"])
            if inp is None:
                continue
            execute = start
            if move not in selected:
                # not ported: remember its directions so a later any-direction entry does not take the input.
                # Conditional entries (back turned, items ...) do not count: they rarely apply.
                if inp.get("directions") and not is_idle and r["src"] == "shared" and r["req"] == 0:
                    blocked.append((inp["buttons"], set(inp["directions"]), start, end))
                continue
            if move == mp.names[idx] and is_idle:
                continue
            target = fe_name[move]
            if inp.get("directions") == [] and not is_idle and r["src"] == "shared":
                taken = set()
                for b, dirs, s0, e0 in blocked:
                    if b == inp["buttons"] and s0 <= end and start <= e0:
                        taken |= dirs
                if taken and len(taken) < 9:
                    inp = dict(inp, directions=[d for d in range(1, 10) if d not in taken])
        key = (json.dumps(inp, sort_keys=True), target)
        if key in seen:
            continue
        seen.add(key)
        c = {"target": target, "start": start, "end": end, "execute": execute, "input": inp, "game_req": r["req"]}
        if r["src"] == "shared" and not is_idle:
            c["shared"] = True
        cmds.append(c)
    return cmds


def main(folder, kamui, movelist, wavu, out):
    mp = T.Mapper(folder, kamui)
    W = wavu_table(wavu)
    notes = os.path.join(os.path.dirname(os.path.abspath(wavu)), "wavu_paul_notes.json")
    if os.path.exists(notes):
        NOTES.update(json.load(open(notes))["moves"])
    ml = json.load(open(movelist))
    entries = ml["moves"] if isinstance(ml, dict) else ml
    IDLE = "Pl_sKAM00_"
    states, label_of, wavu_of = {}, {}, {}
    for e in entries:
        inp = norm_input(e["input"])
        parts = e["parts"]
        toks = [t for t in inp.split(",")]
        for k, p in enumerate(parts):
            label_of.setdefault(p["move"], e["name"] if len(parts) == 1 else "%s (%d/%d)" % (e["name"], k + 1, len(parts)))
            if k == len(parts) - 1 and inp in W:
                wavu_of[p["move"]] = (inp, W[inp])
            elif len(toks) >= k + 1 and ",".join(toks[:k + 1]) in W and p["move"] not in wavu_of:
                pre = ",".join(toks[:k + 1])
                wavu_of[p["move"]] = (pre, W[pre])
            states.setdefault(p["move"], {"section": e["section"]})
    selected = set(states) | {IDLE}
    fe_name = {m: ("idle" if m == IDLE else "p_" + snake(m)) for m in selected}
    spec = {"character": "Paul Phoenix (Tekken 8)", "fps": 60, "buttons": {"LP": 64, "RP": 32, "LK": 16, "RK": 128}, "keys": {"LP": "D", "RP": "F", "LK": "C", "RK": "V"},
            "button_names": ["Dash", "Backdash", "Step L", "Step R", "LK", "RP", "LP", "RK", "B9", "P", "G", "B12", "K", "B14", "B15", "B16"],
            "states": {}}
    for m in sorted(selected, key=lambda n: mp.names.index(n)):
        idx = mp.names.index(m)
        x = mp.moves[idx]
        w = wavu_of.get(m)
        hits = segments(mp, idx)
        st = {"state": fe_name[m], "game_move": m, "game_index": idx, "label": label_of.get(m, m),
              "section": states.get(m, {}).get("section", "Stance & movement"),
              "clip": m, "frames": x["anim_len"], "game_startup": x["startup"], "hits": hits,
              "next": "idle"}
        tr = x["transition"]
        if tr < len(mp.names) and mp.names[tr] in selected and mp.names[tr] != m:
            st["next"] = fe_name[mp.names[tr]]
        if hits:
            dmg = mp.m.hit_damage(x["hitcond_idx"])
            st["damage"] = dmg if dmg < 1000 else 0
            if w:
                st["wavu"] = {"input": w[0], **w[1]}
                lv = w[1]["level"].split(",")[0].strip()
                d = re.findall(r"\d+", w[1]["damage"])
                if d:
                    st["damage"] = int(d[-1]) if "," in w[1]["damage"] else int(d[0])
                st["level"] = LEVEL.get(lv, "mid")
                st.update(reactions(lv, w[1]["hit"], w[0]))
            else:
                st["level"] = "mid"
                st.update(reactions("m", ""))
        # commands into other selected states, from the game's own lists and the shared group lists
        st["commands"] = commands_for(mp, idx, selected, fe_name, m == IDLE)
        spec["states"][m] = st
    spec["movement_lists"] = {}
    for fm, g in MOVEMENT_LISTS.items():
        i = mp.names.index(g)
        cmds = commands_for(mp, i, selected, fe_name)
        starts = {}
        for r in follow(mp, i, groups=True):
            starts.setdefault((r["move"], max(1, r["window"][0])), r["start_frame"])
        for c in cmds:                                # these lists are not states, so add_cancel_timing skips them
            mv = next(k for k, v in fe_name.items() if v == c["target"])
            c["execute"] = max(c["execute"], starts.get((mv, c["start"]), 1))
        spec["movement_lists"][fm] = {"game_move": g, "frames": mp.moves[i]["anim_len"], "commands": cmds}
    json.dump(spec, open(out, "w"), indent=1)
    n_hit = sum(1 for s in spec["states"].values() if s["hits"])
    n_cmd = sum(len(s["commands"]) for s in spec["states"].values())
    print(len(spec["states"]), "states,", n_hit, "with hits,", n_cmd, "commands")


if __name__ == "__main__":
    main(*sys.argv[1:6])
