"""Add Tekken's cancel timing to character_spec.json commands.

Each Tekken cancel has an input window (start..end) and a start frame: input given early is held until that
frame, then the follow-up begins. build_spec.py kept only the window, so every follow-up fired the moment
its button was pressed and cut the previous hit off. This adds "game_execute" (the start frame) and, when
the game lists the same follow-up again with a later window (a delay window), widens "end" to cover it.

    python add_cancel_timing.py <TK8 folder> <kamui data.json> <spec in> <spec out>
"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "games", "tekken8", "adapter"))
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "games", "tekken8", "adapter"))
import tk8movelist_map as T


def main(folder, kamui, spec_in, spec_out):
    mp = T.Mapper(folder, kamui)
    spec = json.load(open(spec_in))
    idx = {n: i for i, n in reversed(list(enumerate(mp.names)))}
    game_of = {st["state"]: st.get("game_move", k) for k, st in spec["states"].items()}
    n_exec = n_wide = 0
    for key, st in spec["states"].items():
        g = st.get("game_move", key)
        if g not in idx:
            continue
        rows = []
        for c in mp.m.cancels(mp.moves[idx[g]]["cancel_idx"]):
            if c["command"] == 0x8012:
                rows += list(mp.m.cancels(c["move_id"], group=True))
                continue
            rows.append(c)
        anim_len = mp.moves[idx[g]]["anim_len"]
        for cmd in st.get("commands", []):
            tg = game_of.get(cmd["target"])
            if tg not in idx:
                continue
            same = [r for r in rows if r["move_id"] == idx[tg] and r["req_idx"] == cmd.get("game_req", 0)]
            first = [r for r in same if max(1, r["window"][0]) == cmd["start"]]
            if not first:
                continue
            r0 = first[0]
            cmd["game_execute"] = max(cmd["start"], r0["start_frame"])
            n_exec += 1
            later = [r for r in same if r["command"] == r0["command"] and r["window"][0] > r0["window"][0]]
            for r in later:
                e = anim_len if r["window"][1] >= 32767 else r["window"][1]
                if e > cmd["end"]:
                    cmd["end"] = min(e, st["frames"])
                    n_wide += 1
    json.dump(spec, open(spec_out, "w"), indent=1)
    print("execute frames added: %d, delay windows widened: %d" % (n_exec, n_wide))


if __name__ == "__main__":
    main(*sys.argv[1:5])
