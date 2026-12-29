"""A fighter's own voice and move sounds. Called by build_character.py.

Recipe, sheet: "voice": {
    "folder": folder with .wav files (16-bit), relative to the pipeline
    "hurt": [names], "heavy": [names], "ko": [names]       pain, strong pain, knockout; names are the files without .wav
    "attacks": [[6, "voice_00"], [12, "voice_02"], [99, "voice_04"]]     shout by the attack's damage in the table (up to 6, up to 12, ...),
                                                           two frames before it hits; for every move without a line in `moves`
    "moves": {"d,df,f+1": "go@1 swish@8", "air 1": "", "throw 1": "ha@2"}   sounds at frames; the row's path in the table ("1 > 1" for strings), empty = none
    "states": {"round_win": "win_1@20"}                    sounds of any other state; those that were there go
}
By hand: import the .wav files as a sound bank, add a sound to the state's timeline; pain and knockout are in the rules under Voices.
"""
import json
import os
import re
import shutil

import gen_fe as G


def write(path, text, sounds):
    text = re.sub(r"(?ms)^\[Sound \d+\]\n.*?(?=^\[|\Z)", "", text).rstrip("\n") + "\n"
    G.write(path, text + "".join("\n[Sound %d]\nframe = %d\nsound = own:%s\n" % (k, f, n) for k, (n, f) in enumerate(sounds, 1)))


def parse(text):
    out = []
    for x in text.split():
        name, _, f = x.partition("@")
        out.append((name, int(f or 1)))
    return out


def apply(out, conf, moves, grabs, root):
    import make_sound_bank
    src, to = os.path.join(root, conf["folder"]), os.path.join(out, "audio", "own")
    os.makedirs(to, exist_ok=True)
    for f in sorted(os.listdir(src)):
        if f.endswith(".wav"):
            shutil.copyfile(os.path.join(src, f), os.path.join(to, f))
    make_sound_bank.main(to)
    there, used = set(json.load(open(os.path.join(to, "bank.json"), encoding="utf-8"))["sounds"]), set()

    def rules(name, change):
        p = os.path.join(out, "internal", "rules", name)
        d = json.load(open(p, encoding="utf-8"))
        change(d["data"])
        G.write(p, json.dumps(d, indent=1))

    def put(path, sounds):
        used.update(n for n, _ in sounds)
        write(path, open(path, encoding="utf-8").read(), sounds)
    own = dict(conf.get("moves", {}))
    for m in moves:
        key = ("air " if m["_air"] else "") + m["_path"]
        say = own.pop(key, None)
        if say is None:
            name = next((n for top, n in conf.get("attacks", []) if m["damage"] <= top), None)
            say = "%s@%d" % (name, max(1, m["hits"][0]["active"][0] - 2)) if name and not m["_idle"] else ""
        put(os.path.join(out, "attacks", m["state"] + ".festate"), [(n, min(f, m["frames"])) for n, f in parse(say)])
    for i, state in enumerate(dict.fromkeys(m["state"] for m in grabs), 1):
        say = own.pop("throw %d" % i, None)
        if say:
            put(os.path.join(out, "attacks", state + ".festate"), parse(say))
    if own:
        raise SystemExit("voice: no such move: %s" % ", ".join(own))
    for state, say in conf.get("states", {}).items():
        put(os.path.join(out, "states", state + ".festate"), parse(say))
    pick = lambda k: ["own:" + n for n in conf.get(k, [])]
    used |= {n for k in ("hurt", "heavy", "ko") for n in conf.get(k, [])}
    if used - there:                                            # the engine says nothing about a missing sound
        raise SystemExit("voice: not in %s: %s" % (src, " ".join(sorted(used - there))))
    rules("04-audio.ferules", lambda d: d["audio"]["banks"].update(own="audio/own/bank.json"))

    def change(d):
        d["voices"].pop("attack", None)
        d["voices"]["hurt"].update(light=pick("hurt"), heavy=pick("heavy") or pick("hurt"))
        d["voices"]["ko"]["sounds"] = pick("ko")
    rules("33-voices.ferules", change)
