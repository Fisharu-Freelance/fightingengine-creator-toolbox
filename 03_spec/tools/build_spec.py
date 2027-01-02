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
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "games", "tekken8", "adapter"))
from stance_follow import follow  # noqa: E402
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "games", "tekken8", "adapter"))
import tk8movelist_map as T  # noqa: E402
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
HOLD_ALIAS = {"Pl_sway_3": "Pl_hadoh_3",
              # same clip, listed under another name (jump direction, stance the kick comes from)
              "pol_sjk00": "pol_sjk00F", "pol_sjk00B": "pol_sjk00F", "Co_jprk00": "Co_jprk00F", "Co_jprk00B": "Co_jprk00F",
              "Co_syalkF": "Co_syalkF_", "Co_syalk00": "Co_syalk00_", "Co_syark00": "Co_syark00_",
              "Co_syalp00": "Co_t_slp00", "Co_syarp00": "Pl_t_srp00"}
HOLD_TARGETS = {"Pl_hadoh_3": None, "cr2st_00B": "movement_set_crouch_end_back"}   # None = the spec's own state
HOLD_SOURCES = {"Pl_sway00B", "Pl_4WK", "Pl_6WK", "Pl_hadoh00", "Pl_hadoh02", "Pl_3WK", "Pl_hadoh_3", "Pl_lrp_4", "Pl_lrp_6",
                "Pl_9rp_3", "Pl_6wp_3"}
# Moves outside the move list that its moves pass through or end in: game move -> (section, name, Wavu input or None, own values)
EXTRA_MOVES = {
    "Pl_hazlp01": ("Strings", "Juggernaut (2/2)", "f,F+2,1", {}),
    "k_rakuyo": ("Strings", "Hang Over (3/3)", "d+1,4,2", {}),
    "Pl_raklpW_f2p": ("Strings", "Demolition Man, perfect input (3/3)", "d+4,2,1+2", {"damage": 30}),
    "Pl_hadoh03nmis": ("Throws", "Kongo Blast > Phoenix Smasher (3/3)", "df+1+3,qcf+2", {"damage": 15}),
    "Pl_spfk_hold": ("Standing", "Wrecking Ball (held)", "ub+2*", {}),
    "Pl_2wk_rp_EX": ("Heat", "Demolition Ball (2/3)", None, {"damage": 23, "level": "mid", "reaction": "stun", "counter_reaction": "stun"}),
    "Pl_2wk_rp_wp_EX": ("Heat", "Demolition Ball (3/3)", None, {"damage": 25, "level": "mid", "reaction": "blowback", "counter_reaction": "blowback"}),
    "Pl_lkrpSwy": ("Stance & movement", "Sway (from 3,2)", None, {}), "Bodyswy": ("Stance & movement", "Sway (from df+1)", None, {}),
    "Pl_s_tlprp_sway": ("Stance & movement", "Sway (from ws1,2)", None, {}), "Pl_lrp_4": ("Stance & movement", "Sway (from 1+2)", None, {}),
    "Pl_lrp_6": ("Stance & movement", "Cormorant Step (from 1+2)", None, {}),
    "Pl_9rp_3": ("Stance & movement", "Deep Dive (from uf+2)", None, {}), "Pl_6wp_3": ("Stance & movement", "Deep Dive (from f+1+2)", None, {}),
    "Pl_hazlp01cn": ("Stance & movement", "Juggernaut cancel", None, {}), "tekki_cl": ("Stance & movement", "Bulldozer cancel", None, {}),
    "Pl_namatekkican": ("Stance & movement", "Gunba cancel", None, {}), "pol_kawaraE": ("Stance & movement", "Hammer Punch to crouch", None, {}),
    "Pl_23rp": ("Crouching", "Elbow", "f,F+2", {}), "Pl_Crh3RK": ("Crouching", "Eigetsu", "DPD.df+4", {}),
    "Co_syalkF_": ("Crouching", "Crouch side kick", None, {"level": "low", "ground": True, "reaction": "hit_low", "counter_reaction": "hit_low"}),
    "Co_syalk00_": ("Crouching", "Crouch spin kick", None, {"level": "low", "ground": True, "reaction": "hit_low", "counter_reaction": "hit_low"}),
    "Co_syark00_": ("Crouching", "Crouch shin kick", "db+4", {})}
for _n, _label in (("jplp0", "Jump punch"), ("jprp0", "Jump right punch"), ("jplk0", "Jump kick"), ("jprk0", "Jump right kick")):
    for _k, _when in (("1", "rising"), ("2", "peak"), ("3", "falling"), ("4", "falling")):
        if (_n, _k) in (("jplp0", "4"), ("jprp0", "1"), ("jprp0", "2"), ("jprp0", "4"), ("jplk0", "3"), ("jprk0", "3")):
            continue
        for _d, _dir in (("", ""), ("F", " forward"), ("B", " back")):
            EXTRA_MOVES["Co_%s%s%s" % (_n, _k, _d)] = ("Jumping", "%s%s (%s)" % (_label, _dir, _when), None,
                                                        {"level": "mid"} if "k" in _n else {"level": "high"})
# moves that play another move's animation (same animation key in the game), so that clip is exported only once
SAME_CLIP = {"k_rakuyo": "rakuyo2JST", "Pl_raklpW_f2p": "Pl_raklpW", "Pl_hadoh03nmis": "Pl_hadoh03n"}
DROPPED = {"Pl_harp01Err01", "Pl_harp01_reserve_WP", "kawa_rakG"}          # in-between moves, see THROUGH
# An early or held input makes the game swap to a copy of the move that later goes on by itself: copy -> (real follow-up, frame)
THROUGH = {"Pl_harp01Err01": ("Pl_hazlp01", 18), "Pl_harp01Err": ("Pl_hazlp01", 17), "Pl_harp01_reserve_WP": ("Pl_66RPWP_heat", 18),
           "Pl_23rp_reserve_WP": ("Pl_66RPWP_heat", 17), "kawa_rakG": ("k_rakuyo", 19), "rakuyo2JST0": ("rakuyo2JST", 16),
           "Pl_t_slpFRv": ("Bodyswy", 16)}
# held-direction cancels out of attacks (3,2~b, df+1~b ...)
CANCEL_TARGETS = {"Bodyswy", "Pl_lkrpSwy", "Pl_hazlp01cn", "tekki_cl", "Pl_namatekkican", "pol_kawaraE", "Pl_9rp_3", "Pl_6wp_3",
                  "Pl_lrp_4", "Pl_lrp_6"}
# ... and the one the game switches on with a flag instead of a cancel entry
FLAG_CANCELS = {"Pl_s_tlprp": ("Pl_s_tlprp_sway", 19, 24, [1, 4])}
# strict timing: the window is never widened. PERFECT also gets the blue spark, twinkle and its own voice line
PERFECT = {"Pl_hazlpJST", "Pl_raklpW_f2p", "Pl_hadoh03n"}
EXACT = PERFECT | {"Pl_hazlp01", "Pl_hadoh03nmis"}
PERFECT_DAMAGE = {"Pl_hadoh03n": 20}
# sways reached by a cancel follow the normal Sway from this frame on
SWAY_FROM = {"Bodyswy": 14, "Pl_lkrpSwy": 16, "Pl_s_tlprp_sway": 14, "Pl_lrp_4": 14}
# button still held on this frame -> charged version, hitting on the third number
CHARGED = {"Pl_spfk": (11, 32, "Pl_spfk_hold", 18), "Pl_midlp": (14, 96, "Pl_midlp_hold", 20)}
WAVU_OF = {"Pl_lrp1": "1+2", "Pl_lrp2": "1+2*", "Pl_lrp": "1+2**", "Pl_4rplp": "b+2,1*", "Pl_midlp_hold": "f+1+2*"}
HITS_DOWN_TOO = {"Pl_senoulk"}                    # ends like DPD.df+2,3, which Wavu lists as M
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
        begins = r["start_frame"]
        if move in THROUGH and r["src"] == "own":
            move, begins = THROUGH[move]
        if hi == 0 and 0 < lo < 0x8000 and move in CANCEL_TARGETS and r["src"] == "own":
            target, execute = fe_name[move], max(start, begins)
            inp = {"directions": [n for bit, n in NUMPAD.items() if lo & bit]}
        elif hi == 0 and 0 < lo < 0x8000:
            if mp.names[idx] not in HOLD_SOURCES or move not in HOLD_TARGETS or move == mp.names[idx]:
                continue
            target = HOLD_TARGETS[move] or fe_name[move]
            inp = {"directions": [n for bit, n in NUMPAD.items() if lo & bit]}
            execute = max(start, r["start_frame"])    # stance changes wait for the game's start frame
        else:
            inp = fe_input(mp, r["cmd"] | (0x40000000 << 32) if move in PERFECT and 0 < hi < 16 else r["cmd"])
            if inp is None:
                continue
            execute = max(start, begins) if move != HOLD_ALIAS.get(r["move"], r["move"]) or move in EXACT else start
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
            if r["src"] == "own":                     # the same follow-up again right after (early copy, then the real entry)
                for o in cmds:
                    if (json.dumps(o["input"], sort_keys=True), o["target"]) == key and start <= o["end"] + 3:
                        o["end"] = max(o["end"], end)
            continue
        seen.add(key)
        c = {"target": target, "start": start, "end": end, "execute": execute, "input": inp, "game_req": r["req"]}
        if r["src"] == "shared" and not is_idle:
            c["shared"] = True
        if move in EXACT:
            c["exact"] = True
        cmds.append(c)
    # a perfect input is only read in its own frames, so it goes ahead of the ordinary follow-up on the same button
    cmds.sort(key=lambda c: 0 if c.get("exact") and any(c["target"] == fe_name.get(p) for p in PERFECT) else 1)
    name = mp.names[idx]
    if name in FLAG_CANCELS:
        t, a, b, dirs = FLAG_CANCELS[name]
        cmds.append({"target": fe_name[t], "start": a, "end": b, "execute": b, "input": {"directions": dirs}, "game_req": 0, "exact": True})
    if name in CHARGED:
        at, mask, t, _ = CHARGED[name]
        cmds.append({"target": fe_name[t], "start": at, "end": at, "execute": at, "input": {"held": mask}, "game_req": 0, "exact": True})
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
    for m in DROPPED:
        states.pop(m, None)
    for m, (sec, name, inp, own) in EXTRA_MOVES.items():
        states[m] = {"section": sec}
        label_of[m] = name
        if inp in W:
            wavu_of[m] = (inp, W[inp])
    for m, inp in WAVU_OF.items():
        if inp in W:
            wavu_of[m] = (inp, W[inp])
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
              "clip": SAME_CLIP.get(m, m), "frames": x["anim_len"], "game_startup": x["startup"], "hits": hits,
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
            st.update({k: v for k, v in EXTRA_MOVES.get(m, (0, 0, 0, {}))[3].items()})
            if m in PERFECT:
                st["perfect"] = True
                st["damage"] = PERFECT_DAMAGE.get(m, st["damage"])
            if (w and w[1]["level"].split(",")[0].strip() in ("L", "M")) or m in HITS_DOWN_TOO:   # capital = also hits grounded
                st["ground"] = True
        # commands into other selected states, from the game's own lists and the shared group lists
        st["commands"] = commands_for(mp, idx, selected, fe_name, m == IDLE)
        spec["states"][m] = st
    for m, first in SWAY_FROM.items():
        n = spec["states"][m]["frames"]
        spec["states"][m]["commands"] = [dict(c, start=1, end=n, execute=first) for c in spec["states"]["Pl_sway00B"]["commands"]
                                          if c["end"] == spec["states"]["Pl_sway00B"]["frames"]]
    for m, (at, _, t, hit) in CHARGED.items():      # charged: the rest of the clip, slower up to the hit (derived_clips.py)
        st, first = spec["states"][t], spec["states"][t]["hits"][0]["active"][0]
        gain = (hit - at) - first
        st["clip"] = m + "_charged"
        for h in st["hits"]:
            h["active"] = [x + gain for x in h["active"]]
        st["frames"] += gain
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
