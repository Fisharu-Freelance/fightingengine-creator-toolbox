"""Second form of a fighter (transformation): puts a finished character folder into another one as a form.

    merge(out, tmp, form, pre, keep, skip, back, test)

Both folders come out of build_character.py's steps: `out` is the fighter, `tmp` the same fighter built with the other form's model and
moves. Every state that can be reached in `tmp` from `roots` is copied as <pre><name> with `form = <form>`; the model becomes
<form>.json with its own clips. Hit reactions stay the first form's (the engine moves them onto the form's skeleton); at their end the
first form's `idle`, `down` ... send the fighter on to the copies as long as `test` is true (an event on the state's first frame).
"""
import json
import os
import re
import shutil

import gen_fe as G
import tekken_floor as F

ROOTS = ["idle", "guard_ready", "movement_set_crouch", "movement_set_turn_idle", "movement_set_turn_crouch", "movement_set_jump_land", "down", "down_prone",
         "down_after_air", "air_land", "movement_set_jump_fall", "round_win", "round_lose", "guard_high_hit", "guard_hit", "guard_crouch_hit"]
JSON = lambda p: json.load(open(p, encoding="utf-8"))


def sections(folder):
    """{state: (sub folder, text of its section)}"""
    out = {}
    for sub in ("states", "reactions", "attacks"):
        d = os.path.join(folder, sub)
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if f.endswith(".festate"):
                t = open(os.path.join(d, f), encoding="utf-8").read()
                for m in re.finditer(r"(?ms)^\[State ([^\]]+)\].*?(?=^\[State |\Z)", t):
                    out[m[1]] = (sub, m[0].rstrip() + "\n")
    return out


FIELD = re.compile(r'(?m)^((?:next|airborne\.landing|goto|target)\s*=\s*)([\w.]+)')
THROW = re.compile(r'("attacker"\s*:\s*")([\w.]+)(")')


def reach(folder, states, roots, stop):
    seen, todo = set(), [r for r in roots if r in states]
    while todo:
        s = todo.pop()
        if s in seen or s in stop:
            continue
        seen.add(s)
        t = states[s][1]
        p = os.path.join(folder, "commands", s + ".fecmd")
        if os.path.exists(p):
            t += open(p, encoding="utf-8").read()
        todo += [x for x in [m[2] for m in FIELD.finditer(t)] + [m[2] for m in THROW.finditer(t)] if x in states and x not in seen]
    return seen


def merge(out, tmp, form, rename, stop=(), roots=(), test="beast > 0", special=None):
    states = sections(tmp)
    mine = reach(tmp, states, ROOTS + list(roots), set(stop))
    name = lambda s: rename(s) if s in mine else s

    def turn(t):
        return THROW.sub(lambda m: m[1] + name(m[2]) + m[3], FIELD.sub(lambda m: m[1] + name(m[2]), t))
    for s in sorted(mine):
        sub, t = states[s]
        t = re.sub(r"(?m)^(\[State )[^\]]+(\][^\n]*\n)", lambda m: m[1] + name(s) + m[2] + "form = %s\n" % form, turn(t), count=1)
        F.put_state(out, sub, name(s), G.HEADER_STATE.rstrip("\n") + "\n" + t)
        F.put_clip(out, name(s), F.clip_block(tmp, s))
        p = os.path.join(tmp, "commands", s + ".fecmd")
        if os.path.exists(p):
            G.write(os.path.join(out, "commands", name(s) + ".fecmd"), re.sub(r"(?m)^\[State [^\]]+\]", "[State %s]" % name(s), turn(open(p, encoding="utf-8").read())))
            G.add_to_files_list(os.path.join(out, "character.fecmd"), ["commands/%s.fecmd" % name(s)])
    # labels, move list
    p, q = (os.path.join(x, "internal", "character.festate") for x in (out, tmp))
    d, e = JSON(p), JSON(q)
    d["data"]["moves"].update({name(s): v for s, v in e["data"]["moves"].items() if s in mine})
    G.write(p, json.dumps(d, indent=1))
    p, q = (os.path.join(x, "internal", "rules", "00-_command_list.ferules") for x in (out, tmp))
    d, e = JSON(p), JSON(q)
    for r in e["data"]["_command_list"]:
        if r["from"] in mine and r["target"] in mine:
            r = json.loads(json.dumps(r))
            r["from"], r["target"], r["context"] = name(r["from"]), name(r["target"]), form + ", " + r.get("context", "")
            r["match"]["target"] = r["target"]
            d["data"]["_command_list"].append(r)
    G.write(p, json.dumps(d, indent=1))
    # the model
    t = open(os.path.join(tmp, "fighter.json"), encoding="utf-8").read()
    os.makedirs(os.path.join(out, "textures"), exist_ok=True)
    for f in os.listdir(os.path.join(tmp, "textures")):
        shutil.copy2(os.path.join(tmp, "textures", f), os.path.join(out, "textures", form + "_" + f))
    for f in os.listdir(tmp):
        if re.match(r"pose-\d+\.fepose$", f):
            shutil.copy2(os.path.join(tmp, f), os.path.join(out, form + "-" + f))
    t = t.replace('"textures/', '"textures/%s_' % form).replace('"pose-', '"%s-pose-' % form)
    G.write(os.path.join(out, form + ".json"), t)
    p = os.path.join(out, "character.json")
    d = JSON(p)
    d.setdefault("forms", {})[form] = form + ".json"
    G.write(p, json.dumps(d, indent=2))
    # its body
    rule = lambda n: JSON(os.path.join(tmp, "internal", "rules", n + ".ferules"))["data"]
    lying = {k: [name(s) for s in v if s in mine] for k, v in rule("24-receiver")["receiver"]["lying"].items()}
    body = {"humanoid": rule("15-humanoid")["humanoid"], "retarget_reference": rule("25-retarget_reference")["retarget_reference"],
            "floor_support_bones": rule("10-floor_support_bones").get("floor_support_bones", []), "floor_support_points": rule("11-floor_support_points")["floor_support_points"], "colliders": rule("05-colliders")["colliders"],
            "receiver": dict({k: name(v) for k, v in rule("24-receiver")["receiver"].items() if isinstance(v, str)},      # also roles of one's own
                             landing=name("air_land"), knockdown=name("down"), down=name("air_rise"), lying=lying)}
    p = os.path.join(out, "internal", "rules", "12-forms.ferules")
    d = JSON(p) if os.path.exists(p) else {"format": "fightingengine.rules", "version": 1, "data": {"forms": {}}}
    d["data"]["forms"][form] = body
    G.write(p, json.dumps(d, indent=1))
    p = os.path.join(out, "internal", "character.ferules")
    d = JSON(p)
    d["files"]["forms"] = "rules/12-forms.ferules"
    G.write(p, json.dumps(d, indent=2))
    # the first form's states that a reaction can end in
    import tekken_heat as H
    base, n = sections(out), 0
    for s in sorted(mine):
        if s not in base or name(s) == s or states[s][0] == "attacks" or base[s][0] == "attacks":
            continue
        own = os.path.join(out, base[s][0], s + ".festate")
        if os.path.exists(own) and "\ncustom_state = " in open(own, encoding="utf-8").read():
            continue                                                 # always played by the opponent, who has no forms of ours
        rows = (special or {}).get(s, [("Stays in the form: %s" % form, {"frame": 0, "clock": "state", "when": {"test": test}, "goto": name(s)})])
        for sub in ("states", "reactions"):
            for f in os.listdir(os.path.join(out, sub)):
                p = os.path.join(out, sub, f)
                if f.endswith(".festate"):
                    t = open(p, encoding="utf-8").read()
                    m = re.search(r"(?ms)^\[State %s\].*?(?=^\[State |\Z)" % re.escape(s), t)
                    if m and rows:
                        G.write(p, t[:m.start()] + H.events(m[0], rows).rstrip() + "\n\n" + t[m.end():])
                        n += 1
    print("form %s: %d states, %d ways into it" % (form, len(mine), n))
    return sorted(name(s) for s in mine)


def even(out, forms):
    """Every model gets the same number of bones. A form with fewer bones than the first model crashed the engine ("invalid vector
    subscript") when a state lent by the opponent ended in `idle`. The added bones sit in the origin and carry nothing."""
    import struct
    import numpy as np
    files = {"fighter.json": "pose-"}
    files.update({f + ".json": f + "-pose-" for f in forms})
    models = {f: json.load(open(os.path.join(out, f), encoding="utf-8")) for f in files}
    most = max(len(m["nodes"]) for m in models.values())
    for f, m in models.items():
        k, have = most - len(m["nodes"]), len(m["nodes"])
        if not k:
            continue
        names = ["Unused_%d" % i for i in range(k)]
        m["nodes"] += [{"name": n, "parent": 0, "translation": [0, 0, 0], "rotation": [0, 0, 0, 1], "scale": [1, 1, 1]} for n in names]
        size = 0
        for pose in {c["pose_file"] for c in m["clips"] if c.get("pose_file")}:
            p = os.path.join(out, pose)
            d = open(p, "rb").read()
            frames, bones, fps = struct.unpack_from("<3I", d, 8)
            o = 20
            for _ in range(bones):
                o += 4 + struct.unpack_from("<I", d, o)[0]
            if bones != have:
                raise SystemExit("%s: %d bones, the model has %d" % (pose, bones, have))
            a = np.frombuffer(d[o:], "<f4").reshape(frames, bones, 16)
            a = np.concatenate([a, np.repeat(a[:, :1], k, 1)], 1)
            head = b"FEPOSE01" + struct.pack("<3I", frames, bones + k, fps) + d[20:o] + b"".join(struct.pack("<I", len(n)) + n.encode() for n in names)
            open(p, "wb").write(head + a.tobytes())
            size += len(head) + a.nbytes - len(d)
        if "pose_budget_bytes" in m:
            m["pose_budget_bytes"] += size
        json.dump(m, open(os.path.join(out, f), "w", encoding="utf-8", newline="\n"), separators=(",", ":"))
        print("%s: %d unused bones added" % (f, k))
