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


def reactions(level, hit):
    """Reaction keys FightMan understands, chosen from Wavu's on-hit note (a=airborne, d=down, c=crouch)."""
    lvl = LEVEL.get(level, "mid")
    normal = (hit or "").split("(")[0]
    ch = re.search(r"CH ([^)]*)\)", hit or "")
    def pick(note):
        if "a" in note:
            return "upper_launch" if lvl in ("mid", "special_mid") else "launch"
        if "d" in note:
            return "knockdown"
        return {"high": "hit_high", "low": "hit_low"}.get(lvl, "hit_mid")
    r = {"reaction": pick(normal),
         "guard_reaction": {"high": "guard_high", "low": "guard_low"}.get(lvl, "guard_mid"),
         "counter_reaction": pick(ch.group(1)) if ch else pick(normal),
         "air_reaction": "air_hit"}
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


def main(folder, kamui, movelist, wavu, out):
    mp = T.Mapper(folder, kamui)
    W = wavu_table(wavu)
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
                st.update(reactions(lv, w[1]["hit"]))
            else:
                st["level"] = "mid"
                st.update(reactions("m", ""))
        # commands into other selected states, from the game's own lists (shared group lists only for idle)
        cmds, seen = [], set()
        for r in follow(mp, idx, groups=(m == IDLE)):
            if r["move"] not in selected or r["move"] == m and m == IDLE:
                continue
            inp = fe_input(mp, r["cmd"])
            if inp is None:
                continue
            key = (json.dumps(inp, sort_keys=True), r["move"])
            if key in seen:
                continue
            seen.add(key)
            s, e2 = r["window"]
            end = x["anim_len"] if e2 >= 32767 or e2 > x["anim_len"] else e2
            cmds.append({"target": fe_name[r["move"]], "start": max(1, s), "end": max(max(1, s), end),
                         "execute": max(1, s), "input": inp, "game_req": r["req"]})
        st["commands"] = cmds
        spec["states"][m] = st
    json.dump(spec, open(out, "w"), indent=1)
    n_hit = sum(1 for s in spec["states"].values() if s["hits"])
    n_cmd = sum(len(s["commands"]) for s in spec["states"].values())
    print(len(spec["states"]), "states,", n_hit, "with hits,", n_cmd, "commands")


if __name__ == "__main__":
    main(*sys.argv[1:6])
