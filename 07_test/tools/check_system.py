"""Looks at this PC and says how to test on it: how many engines at once, which tests when, and what would make them faster.

    pipeline system              the report. Reads only; changes nothing
    pipeline system --measure    also starts the engine twice (about a minute) and works out how long the tests take here
    pipeline system --apply      also sets up the test copy on an SSD, if the report recommends one (07_test/test_engine.txt)
    pipeline system --engines 2  never more than this many engines at once (0 = decide by free memory, the default)

What it finds and what you set is kept in 07_test/system.json, on this PC only. simulate.py and regression.py read it.
"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import simulate as M  # noqa: E402

PIPE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COPY_GB, SPARE_GB = 1.0, 3.0                           # size of the test copy; what must stay free on that drive
ASK = r"""
$ErrorActionPreference='SilentlyContinue'
$drives=@(Get-Partition | ? DriveLetter | % { $p=$_; $d=Get-PhysicalDisk | ? DeviceId -eq "$($p.DiskNumber)"; $v=Get-Volume -DriveLetter $p.DriveLetter
  [pscustomobject]@{letter="$($p.DriveLetter)";disk=$p.DiskNumber;type="$($d.MediaType)";bus="$($d.BusType)";fixed=("$($v.DriveType)" -eq 'Fixed');free=$v.SizeRemaining/1GB;size=$v.Size/1GB} })
$c=Get-CimInstance Win32_Processor | select -First 1; $o=Get-CimInstance Win32_OperatingSystem
$bad=@(Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='disk';Id=7,11,51,153;StartTime=(Get-Date).AddDays(-30)} | % { if($_.Message -match 'Harddisk(\d+)'){$Matches[1]} } | group | % { [pscustomobject]@{disk=[int]$_.Name;count=$_.Count} })
$b=Get-CimInstance Win32_Battery
[pscustomobject]@{cpu="$($c.Name)".Trim();cores=$c.NumberOfCores;threads=$c.NumberOfLogicalProcessors;ram=$o.TotalVisibleMemorySize/1MB;free=$o.FreePhysicalMemory/1MB;
  drives=$drives;errors=$bad;battery=[bool]($b -and $b.BatteryStatus -eq 1)} | ConvertTo-Json -Depth 4 -Compress
"""


def look():
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ASK], capture_output=True, text=True, timeout=60)
    try:
        pc = json.loads(r.stdout)
    except ValueError:
        raise SystemExit("Windows did not answer: " + (r.stderr or r.stdout)[-300:])
    for k in ("drives", "errors"):                     # one entry comes without a list
        pc[k] = pc.get(k) or []
        pc[k] = pc[k] if isinstance(pc[k], list) else [pc[k]]
    return pc


def drive(pc, path):
    letter = os.path.splitdrive(os.path.abspath(path))[0][:1].upper()
    return next((d for d in pc["drives"] if d["letter"].upper() == letter), {"letter": letter, "type": "", "free": 0, "disk": -1})


def kind(d):
    return {"SSD": "SSD", "HDD": "hard disk"}.get(d["type"], "type unknown")


def running():
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq check_match_playback.exe", "/NH"], capture_output=True, text=True)
    return "check_match_playback" in r.stdout


def areas():
    """{area: (test cases, engine starts)} of the regression; the area is what --only takes."""
    import regression
    out = {}
    all_suites = regression.suites()
    try:
        for tests, *_ in all_suites:
            for name in tests:
                w = name.split()
                key = " ".join(w[:2]) if len(w) > 2 and w[1] in ("floor", "tech", "wall", "break", "carry", "grounded", "tornado", "tailspin", "combo", "guard", "parry", "heat", "buffer", "special") \
                    else ("dummy" if w[0] == "dummy" else "paul (single moves)")
                out[key] = out.get(key, 0) + 1
        starts = {k: min(4, n) for k, n in out.items()}
        total_starts = sum(min(M.JOBS, len(t[0])) for t in all_suites)
        return {k: (n, starts[k]) for k, n in out.items()}, total_starts
    finally:
        regression.close_suites(all_suites)


def measure(conf):
    if running():
        raise SystemExit("Tests are running. Measure when they are done, or the times will be wrong.")
    dummy = M.opponent("dummy")
    dummy = dummy if os.path.exists(dummy) else M.opponent("fightman")
    if not os.path.exists(os.path.join(M.FE, "Projects", "Paul", "character.fedef")):
        raise SystemExit("Projects\\Paul is not built yet, so there is nothing to measure with.")
    M.fast_copy()                                      # not part of the time
    print("  measuring: two engine starts, about a minute ...", flush=True)
    took = []
    for n in (1, 8):                                   # start-up alone, then the time each further case adds
        t = time.time()
        M.run({"case %d" % i: "1:3 n:200" for i in range(n)}, 0.5, p2=dummy, jobs=1)
        took.append(time.time() - t)
    conf["case_seconds"] = round(max(0.0, (took[1] - took[0]) / 7), 2)
    conf["start_seconds"] = round(max(0.5, took[0] - conf["case_seconds"]), 1)


def minutes(s):
    return "%d min" % max(1, round(s / 60)) if s >= 50 else "%d s" % round(s)


def main(a):
    if "--help" in a or "-h" in a:
        print(__doc__)
        return 0
    if os.name != "nt":
        raise SystemExit("FightingEngine 0.1.0 is a Windows program, and so is this check.")
    conf = M.settings()
    if "--engines" in a:
        try:
            conf["engines"] = max(0, int(a[a.index("--engines") + 1]))
        except (IndexError, ValueError):
            raise SystemExit("--engines needs a number, for example: pipeline system --engines 2")
        M.save_settings(conf)
    pc = look()
    busy = running()
    at = M.engines()
    home, copy = drive(pc, M.FE), M.copy_folder()
    here = drive(pc, copy) if copy else home
    print("This PC\n  %s, %d cores, %d threads" % (pc["cpu"], pc["cores"], pc["threads"]))
    print("  %.0f GB memory, %.0f GB free now" % (pc["ram"], pc["free"]))
    print("  FightingEngine on %s: (%s), project on %s: (%s)" % (home["letter"], kind(home), drive(pc, PIPE)["letter"], kind(drive(pc, PIPE))))
    print("  tests load from %s: (%s)%s\n" % (here["letter"], kind(here), ", the test copy in " + copy if copy else ""))

    if "--measure" in a:
        measure(conf)
        M.save_settings(conf)
        print()
    try:
        groups, starts = areas()
    except (OSError, ValueError, KeyError) as e:       # a project without Paul's files
        groups, starts = {}, 0
        print("  (no list of tests: %s)\n" % e)
    n_cases = sum(n for n, _ in groups.values())
    guess = None
    if conf.get("start_seconds") and starts:
        guess = (starts * conf["start_seconds"] + n_cases * conf["case_seconds"]) / at
    full = conf.get("full_seconds") if conf.get("full_engines") == at else None
    long = full or guess

    print("How to test on it")
    print("  Engines at once: %d%s" % (at, " (your setting)" if conf.get("engines") else ", by free memory: %d GB each, %d GB kept free" % (M.ENGINE_GB, M.KEEP_GB)))
    if long:
        print("  Full regression: about %s (%s)" % (minutes(long), "your last full run" if full else "estimate from the measurement"))
    else:
        print("  Full regression: time unknown. Run  pipeline system --measure  once")
    if at >= 4 and (not long or long <= 20 * 60):
        print("""
  Plan FULL: this PC can run everything after each batch of changes.
    1. While you work on a move: simulate.py with that move.
    2. After every rebuild: the whole regression. You can keep reading and writing meanwhile;
       don't play in the editor or rebuild until it is done.""")
    elif at >= 2 and (not long or long <= 60 * 60):
        print("""
  Plan AREA FIRST: the full run takes a while here.
    1. While you work on a move: simulate.py with that move.
    2. After a rebuild: only the areas you touched, for example  regression.py --only "paul heat"
    3. At the end of a batch, before you push or share: the whole regression, during a break.""")
    else:
        print("""
  Plan SMALL STEPS: one engine at a time, or a very long full run.
    1. Collect several changes before you rebuild.
    2. After the rebuild: only the areas you touched, for example  regression.py --only "paul heat"
    3. The whole regression when you leave the PC (over night), always before you push or share.
    Close the browser, games and the editor first: more free memory means more engines at once.""")
    print("\n  The full run is never optional before --accept, a push or a tester package: areas alone miss side effects.")
    if groups:
        print("\n  Areas for --only%s" % ("" if not guess else " (time here)"))
        for k, (n, st) in sorted(groups.items()):
            word = k if "(" not in k else "paul <move>"
            t = "" if not guess else ", " + minutes(-(-st // at) * conf["start_seconds"] + n * conf["case_seconds"] / min(at, st))
            print("    %-22s %3d tests%s" % (word, n, t))

    todo = []
    ssd = [d for d in pc["drives"] if d["type"] == "SSD" and d.get("fixed") and d["free"] >= COPY_GB + SPARE_GB]
    best = max(ssd, key=lambda d: d["free"], default=None)
    if here["type"] == "HDD" and best:
        target = "%s:\\FightingEngine test copy" % best["letter"]
        if "--apply" in a and not copy:
            M.set_copy_folder(target)
            print("\n  Set up: the tests now run from a copy in %s (1 GB, made at the next test)." % target)
        else:
            todo.append("The tests load from a hard disk. Put a copy on the SSD:  pipeline system --apply  (uses %s, 1 GB)" % target)
    elif here["type"] == "HDD":
        todo.append("The tests load from a hard disk, and no SSD has %d GB free. Free some space there, then run this again." % (COPY_GB + SPARE_GB))
    if at == 1 and not conf.get("engines"):
        todo.append("Only one engine fits into the free memory (%.0f GB). Close other programs first." % pc["free"])
    for d in pc["drives"]:
        if d.get("fixed") and d["free"] < 10 and d["letter"] in (here["letter"], drive(pc, PIPE)["letter"], home["letter"]):
            todo.append("Drive %s: has only %.0f GB free. Builds and packages need room; Windows gets slow on a full drive." % (d["letter"], d["free"]))
    for e in pc["errors"]:
        names = ", ".join(d["letter"] + ":" for d in pc["drives"] if d["disk"] == e["disk"])
        todo.append("Windows logged %d disk error(s) in 30 days on the disk with %s. Back up, then check it with the maker's tool or CrystalDiskInfo." % (e["count"], names or "no letter"))
    if pc.get("battery"):
        todo.append("Running on battery: the engine is slower. Plug in for the full regression.")
    if busy:
        todo.append("Tests are running right now, so free memory and the number of engines look lower than they are. Run this again afterwards.")
    if todo:
        print("\nWorth doing")
        for t in todo:
            print("  - " + t)
    print("\n  Slow PC during tests? Lower the number of engines:  pipeline system --engines 2")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
