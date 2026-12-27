"""Play inputs through FightingEngine's own headless match checker and print what both fighters did.

    python simulate.py "d:3 df:3 f+2:3 n:70"                    one test
    python simulate.py --far 1.0 --p2 u "n:14 db+2:3 n:110"     half the start distance in metres, P2 holds up
    python simulate.py --list tests.txt                         lines "name = inputs"
    python simulate.py --player "<path>\\character.fedef" "n:14 1:3 n:80"        another fighter than Paul as P1
    python simulate.py --opponent dummy "n:97 3:3 n:150 | df+2:3 n:250"     P1 inputs | P2 inputs, against TekkenDummy

    python simulate.py --stage cage --shift 2.7 "n:14 df+2:3 n:200"     walls 4 m from the centre (07_test/stages/TestCage);
                                                                shift moves both fighters towards the opponent's wall

After "|" come the opponent's own inputs over time; f and b are from its side. --opponent takes fightman (default), dummy
or a path to a character.fedef.

Inputs: tokens "keys:frames". Directions u d f b (df = down-forward), n = nothing, buttons 1 2 3 4 = LP RP LK RK
joined with "+". The round needs about 60 frames to start; those are added in front.
Output per fighter: state[frames shown h=highest pelvis in metres]. "hits" counts Paul's hits.
Only what the engine computes is checked (states, hits, positions, health): not looks, sound or feel.
"""
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

FE = os.environ.get("FE_DIR") or os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser(r"~\AppData\Local")),
                                              "Programs", "FightingEngine", "0.1.0")
BUTTONS = {"1": 64, "2": 32, "3": 16, "4": 128, "A": 1, "S": 2, "Z": 4}            # A S Z: added buttons (keys A S Z in the editor)
KEYS = {"d": "down", "u": "up", "f": "right", "b": "left"}
START = 62


DOJO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "stages", "Dojo", "stage.json")
CAGE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "stages", "TestCage", "stage.json")


def scene(p1, p2, half, stage=None, shift=0.0, intro=1, ready=1):
    p1d, p2d = os.path.dirname(p1), os.path.dirname(p2)
    s = {"schema": 1, "characters": [os.path.join(p1d, "fighter.json"), os.path.join(p2d, "fighter.json")],
         "rounds": {"wins_required": 2, "ready_frames": ready, "time_limit_frames": 3600, "result_frames": 300,
                    "result_motion": True, "intro_frames": intro},
         "actors": [{"character": 0, "position": [shift - half, 0, 0], "yaw": 1.5707963267948966},
                    {"character": 1, "position": [shift + half, 0, 0], "yaw": -1.5707963267948966}],
         "combat_packages": [p1, p2],
         "arena": {"half_x": 30, "half_z": 30}}
    if stage:
        j = json.load(open(stage, encoding="utf-8"))          # floor and walls, damage zones, ledges and the ring
        s.update({k: j[k] for k in ("arena", "hazards", "motions", "ring") if k in j})
    for i, d in enumerate((p1d, p2d)):                   # every other form of a fighter has its own model
        c = os.path.join(d, "character.json")
        forms = json.load(open(c, encoding="utf-8")).get("forms", {}) if os.path.exists(c) else {}
        for name, f in forms.items():
            s["characters"].append(os.path.join(d, f))
            s["actors"][i].setdefault("forms", {})[name] = len(s["characters"]) - 1
    return s


def keys(tok, flip=False):
    out, b = {}, 0
    for part in tok.split("+"):
        if part in BUTTONS:
            b |= BUTTONS[part]
        elif part != "n":
            for ch in part:
                k = KEYS[ch]
                out[{"left": "right", "right": "left"}.get(k, k) if flip else k] = True
    if b:
        out["buttons"] = b
    return out


def two_sided(a, b):
    def frames(text, flip):
        out = [{}] * START
        for tok in text.split():
            k, _, n = tok.partition(":")
            out += [keys(k, flip)] * int(n or 3)
        return out
    a, b = frames(a, False), frames(b, True)
    size = max(len(a), len(b))
    out = []
    for x, y in zip(a + [{}] * (size - len(a)), b + [{}] * (size - len(b))):
        now = dict({"p1": x} if x else {}, **({"p2": y} if y else {}))
        if out and out[-1][1] == now:
            out[-1][0] += 1
        else:
            out.append([1, now])
    return [dict(now, frames=n) for n, now in out]


def phases(text, p2=""):
    if "|" in text:
        return two_sided(*text.split("|", 1))
    hold = keys(p2, True) if p2 else None
    out = []
    for tok in ["n:%d" % START] + text.split():
        k, _, n = tok.partition(":")
        ph = {"frames": int(n or 3)}
        if keys(k):
            ph["p1"] = keys(k)
        if hold:
            ph["p2"] = hold
        out.append(ph)
    return out


def run(tests, half=0.6, p2_holds="", p1=None, p2=None, jobs=4, stage=None, shift=0.0, sounds=False):
    """{name: inputs} -> {name: engine report with a trace per frame}. sounds: also what would be played, in "presentation_sounds" """
    p1 = p1 or os.path.join(FE, "Projects", "Paul", "character.fedef")
    p2 = p2 or os.path.join(FE, "Characters", "FightMan", "character.fedef")
    items = list(tests.items())

    def part(chunk):
        with tempfile.TemporaryDirectory() as d:
            sf, cf, of = (os.path.join(d, n) for n in ("scene.json", "cases.json", "out.json"))
            json.dump(scene(p1, p2, half, stage, shift), open(sf, "w"))
            cases = []
            for name, text in chunk:
                ph = phases(text, p2_holds)
                cases.append({"name": name, "frames": sum(x["frames"] for x in ph), "full_trace": True, "phases": ph,
                              "expect": {"p1_states": ["idle"]}})
            json.dump({"version": 1, "cases": cases}, open(cf, "w"))
            r = subprocess.run([os.path.join(FE, "Runtime", "bin", "check_match_playback.exe"), sf, p1, p2, cf, of] + (["--sound-trace"] if sounds else []),
                               capture_output=True, text=True)
            if not os.path.exists(of):
                raise SystemExit("engine (code %d): %s" % (r.returncode, (r.stdout + r.stderr)[-800:]))
            return json.load(open(of))["cases"]
    chunks = [items[i::jobs] for i in range(jobs) if items[i::jobs]]
    with ThreadPoolExecutor(jobs) as ex:
        done = {c["name"]: c for cs in ex.map(part, chunks) for c in cs}
    return {n: done[n] for n in tests}


def summary(case, who):
    out = []
    for t in case["trace"]:
        f = t["fighters"][who]
        if not out or out[-1][0] != f["state"]:
            out.append([f["state"], 0, 0.0])
        out[-1][1] += 1
        out[-1][2] = max(out[-1][2], f["humanoid_points"]["pelvis"][1])
    return " > ".join("%s[%d h%.2f]" % tuple(x) for x in out if x[0] != "idle")


def opponent(name):
    return {"fightman": os.path.join(FE, "Characters", "FightMan", "character.fedef"),
            "dummy": os.path.join(FE, "Projects", "TekkenDummy", "character.fedef")}.get(name, name)


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = {}
    while a and a[0].startswith("--"):
        opt[a[0][2:]] = a[1]
        a = a[2:]
    T = {x: x for x in a}
    if "list" in opt:
        T.update((x.split("=", 1)[0].strip(), x.split("=", 1)[1].strip()) for x in open(opt["list"], encoding="utf-8") if "=" in x)
    if not T:
        raise SystemExit(__doc__)
    for n, r in run(T, float(opt.get("far", 0.6)), opt.get("p2", ""), p1=opponent(opt["player"]) if "player" in opt else None, p2=opponent(opt.get("opponent", "fightman")),
                    stage={"cage": CAGE, "dojo": DOJO}.get(opt.get("stage"), opt.get("stage")), shift=float(opt.get("shift", 0))).items():
        print("%s\n  hits %d, health P1 %.0f P2 %.0f\n  P1 %s\n  P2 %s" % (
            n, r["hits"][0], r["trace"][-1]["fighters"][0]["health"], r["trace"][-1]["fighters"][1]["health"], summary(r, 0), summary(r, 1)))
