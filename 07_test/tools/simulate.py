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
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

LOCK = threading.Lock()
STAGE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETTINGS = os.path.join(STAGE, "system.json")          # this PC: written by check_system.py and regression.py
JOBS = 4                                               # one group of tests is split into this many engine starts


def settings():
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_settings(conf):
    with open(SETTINGS, "w", encoding="utf-8", newline="\n") as f:
        json.dump(conf, f, indent=1)


ENGINE_GB, KEEP_GB = 4, 6                              # one engine process at its peak; what stays free for everything else


def memory():
    """(all, free, free including the page file) in GB; None if this system can't be asked"""
    if os.name != "nt":
        return None
    import ctypes
    m = (ctypes.c_ulonglong * 8)()                     # MEMORYSTATUSEX: two 32-bit fields (size, load), then total, available, page file total, page file available ...
    m[0] = 64
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
        return None
    return m[1] / 2 ** 30, m[2] / 2 ** 30, m[4] / 2 ** 30


def engines():
    """How many engine processes fit into the free memory. Too many, and Windows moves memory to the disk: the whole PC stalls.
    Fewer on request: "engines" in system.json (pipeline system --engines 2)."""
    cap = settings().get("engines") or 99
    m = memory()
    if not m:
        return min(cap, 2)
    return max(1, min(cap, (os.cpu_count() or 4) // 2, int((m[1] - KEEP_GB) / ENGINE_GB)))


LIMIT = engines()
SLOTS = threading.Semaphore(LIMIT)                 # shared by everything one script starts
LEAST_GB, WAIT, GROW = 2, 600, 25                  # free memory that must be left after one more engine; seconds to wait for it; seconds an engine needs to reach its full size
_starts, _gate = [], threading.Lock()


def room(wait=None):
    """Called before every engine start: waits until one more engine fits, also in the middle of a long run (the user may have opened a game).
    Stops with a message instead of filling the memory. Engines started a moment ago count with their full size."""
    until, told = time.time() + (WAIT if wait is None else wait), False
    while True:
        with _gate:
            m = memory()
            _starts[:] = [t for t in _starts if time.time() - t < GROW]
            coming = len(_starts) * ENGINE_GB
            if not m or min(m[1], m[2]) - coming >= ENGINE_GB + LEAST_GB:
                _starts.append(time.time())
                return
        if time.time() > until:
            raise SystemExit("Stopped to protect this PC: %.1f GB of memory are free and one test engine needs %d, with %d to spare. Close other programs and start again."
                             % (min(m[1], m[2]), ENGINE_GB, LEAST_GB))
        if not told and not coming:
            print("waiting: only %.1f GB of memory free. Close other programs to go on." % min(m[1], m[2]), file=sys.stderr, flush=True)
            told = True
        time.sleep(3)


def preflight(full=False):
    """Is this PC up to it? -> (reasons not to start, things to know). full: the whole regression."""
    stop, note = [], []
    m = memory()
    if m:
        if min(m[1], m[2]) < ENGINE_GB + LEAST_GB:
            stop.append("%.1f GB of memory are free (of %.0f). One test engine needs %d, and %d must stay free. Close other programs first." % (min(m[1], m[2]), m[0], ENGINE_GB, LEAST_GB))
        note.append("memory: %.0f of %.0f GB free, so at most %d engine%s at once; checked again before every start" % (m[1], m[0], LIMIT, "" if LIMIT == 1 else "s"))
    if os.name == "nt":
        r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq check_match_playback.exe", "/NH"], capture_output=True, text=True, errors="replace")
        n = r.stdout.count("check_match_playback")
        if n and full:
            stop.append("%d other test engine%s running already. Let them finish: two test runs at once overload the PC and disturb each other." % (n, " is" if n == 1 else "s are"))
        import ctypes
        b = (ctypes.c_ubyte * 12)()                    # SYSTEM_POWER_STATUS: mains (0 = battery), flags, percent ...
        if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(b)) and b[0] == 0:
            (stop if full else note).append("this PC runs on battery (%d%%). Plug it in for a long run." % b[2])
    for what, folder in {"temporary files": tempfile.gettempdir(), "test copy": copy_folder()}.items():
        while folder and not os.path.isdir(folder) and os.path.dirname(folder) != folder:
            folder = os.path.dirname(folder)
        if folder and shutil.disk_usage(folder).free < 3 * 2 ** 30:
            stop.append("less than 3 GB free on the drive for %s (%s)" % (what, os.path.splitdrive(folder)[0]))
    return stop, note

FE = os.environ.get("FE_DIR") or os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser(r"~\AppData\Local")),
                                              "Programs", "FightingEngine", "0.1.0")
FAST = os.path.join(STAGE, "test_engine.txt")          # optional, see fast_copy()
MARK = "made by simulate.py.txt"                       # only a folder with this file is ever overwritten
_copied = {}


def copy_folder():
    if not os.path.exists(FAST):
        return ""
    with open(FAST, encoding="utf-8") as f:
        return f.read().strip()


def set_copy_folder(path):
    with open(FAST, "w", encoding="utf-8", newline="\n") as f:
        f.write(path + "\n")


def fast_copy():
    """Folder for the tests on a fast drive, or None. If 07_test/test_engine.txt holds a folder path, the parts of the engine that the tests
    load are copied there (only what changed since the last time) and the tests run on that copy. The installed engine is only read."""
    if "to" not in _copied:
        to = copy_folder()
        if to and os.path.isdir(to) and os.listdir(to) and not os.path.exists(os.path.join(to, MARK)):
            raise SystemExit("%s (from 07_test/test_engine.txt) holds other files. The test copy replaces what is in its folder, so name a new or empty one." % to)
        if to:
            os.makedirs(to, exist_ok=True)
            with open(os.path.join(to, MARK), "w", encoding="utf-8") as f:
                f.write("Copy of parts of FightingEngine for the tests. It is replaced automatically; keep nothing here.\n")
        for part in ("Runtime", os.path.join("Characters", "FightMan"), os.path.join("Projects", "Paul"), os.path.join("Projects", "TekkenDummy")) if to else ():
            if os.path.isdir(os.path.join(FE, part)):
                r = subprocess.run(["robocopy", os.path.join(FE, part), os.path.join(to, part), "/MIR", "/MT:4", "/R:1", "/W:1", "/NFL", "/NDL", "/NJH", "/NJS"],
                                   capture_output=True, text=True)
                if r.returncode >= 8:
                    raise SystemExit("copying the engine to %s failed: %s" % (to, r.stdout[-500:]))
        if to:
            os.makedirs(os.path.join(to, "temp"), exist_ok=True)
        _copied["to"] = to or None
    return _copied["to"]


def on_fast(path, to):
    """The same file in the copy, if it is one of those."""
    rel = os.path.relpath(path, FE) if os.path.splitdrive(os.path.abspath(path))[0].lower() == os.path.splitdrive(FE)[0].lower() else ".."
    new = os.path.join(to, rel)
    return new if not rel.startswith("..") and os.path.exists(new) else path


BUTTONS = {"1": 64, "2": 32, "3": 16, "4": 128, "A": 1, "S": 2, "Z": 4, "H": 8192, "T": 16384, "Y": 32768}            # A S Z: added buttons (keys in the editor)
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
        with open(stage, encoding="utf-8") as f:
            j = json.load(f)                                  # floor and walls, damage zones, ledges and the ring
        s.update({k: j[k] for k in ("arena", "hazards", "motions", "ring") if k in j})
    for i, d in enumerate((p1d, p2d)):                   # every other form of a fighter has its own model
        c = os.path.join(d, "character.json")
        if os.path.exists(c):
            with open(c, encoding="utf-8") as f:
                forms = json.load(f).get("forms", {})
        else:
            forms = {}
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


def run(tests, half=0.6, p2_holds="", p1=None, p2=None, jobs=JOBS, stage=None, shift=0.0, sounds=False):
    """{name: inputs} -> {name: engine report with a trace per frame}. sounds: also what would be played, in "presentation_sounds" """
    p1 = p1 or os.path.join(FE, "Projects", "Paul", "character.fedef")
    p2 = p2 or os.path.join(FE, "Characters", "FightMan", "character.fedef")
    with LOCK:                                             # the regression calls this from several threads
        to = fast_copy()
    engine = os.path.join(to or FE, "Runtime", "bin", "check_match_playback.exe")
    if to:
        p1, p2 = on_fast(p1, to), on_fast(p2, to)
    items = list(tests.items())

    def part(chunk):
        with tempfile.TemporaryDirectory(dir=os.path.join(to, "temp") if to else None) as d:
            sf, cf, of = (os.path.join(d, n) for n in ("scene.json", "cases.json", "out.json"))
            with open(sf, "w", encoding="utf-8") as f:
                json.dump(scene(p1, p2, half, stage, shift), f)
            cases = []
            for name, text in chunk:
                ph = phases(text, p2_holds)
                cases.append({"name": name, "frames": sum(x["frames"] for x in ph), "full_trace": True, "phases": ph,
                              "expect": {"p1_states": ["idle"]}})
            with open(cf, "w", encoding="utf-8") as f:
                json.dump({"version": 1, "cases": cases}, f)
            with SLOTS:
                room()
                r = subprocess.run([engine, sf, p1, p2, cf, of] + (["--sound-trace"] if sounds else []),
                                   capture_output=True, text=True, creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0))
            if not os.path.exists(of):
                raise SystemExit("engine (code %d): %s" % (r.returncode, (r.stdout + r.stderr)[-800:]))
            with open(of, encoding="utf-8") as f:
                return json.load(f)["cases"]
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
        T.update((x.split("=", 1)[0].strip(), x.split("=", 1)[1].strip()) for x in open(opt["list"], encoding="utf-8") if "=" in x and x[0] != "#")
    if not T:
        raise SystemExit(__doc__)
    for n, r in run(T, float(opt.get("far", 0.6)), opt.get("p2", ""), p1=opponent(opt["player"]) if "player" in opt else None, p2=opponent(opt.get("opponent", "fightman")),
                    stage={"cage": CAGE, "dojo": DOJO}.get(opt.get("stage"), opt.get("stage")), shift=float(opt.get("shift", 0))).items():
        print("%s\n  hits %d, health P1 %.0f P2 %.0f\n  P1 %s\n  P2 %s" % (
            n, r["hits"][0], r["trace"][-1]["fighters"][0]["health"], r["trace"][-1]["fighters"][1]["health"], summary(r, 0), summary(r, 1)))
