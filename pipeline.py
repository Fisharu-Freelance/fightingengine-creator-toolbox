"""The pipeline step by step, for a person without an AI assistant (an assistant can use it the same way).

    pipeline                          checks the programs you need and lists the characters
    pipeline diagnose <source>        check local source names and extraction tools without extracting
    pipeline route [game]             list routes or show one manual extraction card
    pipeline import <game> <source>   diagnose and plan only, without extracting
    pipeline new <name> <game>        starts a character: makes characters/<name>/ from the template
    pipeline status <name>            which steps are done, and what to do next
    pipeline log <name>               recent step attempts, newest first
    pipeline validate <file>          validate a supported JSON or CSV file against its schema
    pipeline show <name> <step>       what one step does, with its exact command
    pipeline run <name> <step>        runs one step (only steps marked "command")
    pipeline fairness                 damage factor of each game (settings: _shared/fairness/settings.json)
    pipeline fairness check <a> <b>   plays two built fighters against each other and compares their damage
    pipeline qa <number>              makes the package for testers (match pack, projects, stages, checklists) in "QA packages"
    pipeline items [id]               open items anyone can take, alone or with an AI assistant; with an id: the whole task; --mac: what a Mac can do
    pipeline submit changes "<title>"  shows what a pull request with your changes would hold and refuses game files; --send sends it
    pipeline ui new <theme>           your own logo, title picture, fonts, colours and fight bars; then ui check, build, preview, install, remove
    pipeline system                   looks at this PC and says how to test on it (--measure, --apply, --engines N)
    pipeline table [name]             writes characters/<name>/remake.md: sources, files, settings, moves; every build does it by itself
    pipeline dummy                    builds a training dummy that needs no game files: Projects/TrainingDummy, with defence drills
    pipeline prototype <name>         starts the local move picker and prints its save location
    pipeline prototype <name> check   resolves saved picks against the active index without building
    pipeline prototype <name> handoff reports blockers for recipe and move generation
    pipeline backup                   second copy of the whole project on another drive (--to FOLDER the first time, --check, --hook CLONE)
    pipeline checklist                opens the test checklists; every mark is saved in characters/<name>/test_results.json
    pipeline fresh-check              checks files for the no-game run (_shared/fresh_user_no_assets_test.md)

On Windows type  .\\pipeline  in PowerShell in this folder; it finds the right Python by itself. Guide: _shared/by_hand.md
Steps come from the .json file named under "steps" in characters/<name>/recipe.json.
"""
from datetime import datetime, timezone
import glob
from importlib import import_module
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

PIPE = os.path.dirname(os.path.abspath(__file__))
FE = os.environ.get("FE_DIR") or os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "FightingEngine", "0.1.0")


def blender():
    if os.environ.get("BLENDER"):
        return os.environ["BLENDER"]
    found = glob.glob(os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Blender Foundation", "Blender *", "blender.exe"))
    return max(found, key=lambda p: [int(x) for x in re.findall(r"\d+", os.path.basename(os.path.dirname(p)))], default="")


def blender_python():
    return next(iter(glob.glob(os.path.join(os.path.dirname(blender()) or "-", "*", "python", "bin", "python.exe"))), "")


def addon(name):
    base = os.path.join(os.environ.get("APPDATA", ""), "Blender Foundation", "Blender")
    return bool(glob.glob(os.path.join(base, "*", "extensions", "*", name)) + glob.glob(os.path.join(base, "*", "scripts", "addons", name)))


def check():
    rows = [("FightingEngine 0.1.0", os.path.exists(os.path.join(FE, "Editor.exe")), "install it, or set the variable FE_DIR to its folder"),
            ("Blender", os.path.exists(blender()), "install Blender 4.4 or newer, or set the variable BLENDER to blender.exe"),
            ("Blender add-on: FightingEngine Rig & Reactions", addon("fightingengine_rig"), "comes with FightingEngine; needed for step 'rig'"),
            ("Blender add-on: UEFormat", addon("io_scene_ueformat"), "only for Unreal games such as Tekken 8 (.uemodel files)")]
    try:
        import numpy, PIL  # noqa: F401,E401
        rows.append(("Python packages numpy and Pillow", True, ""))
    except ImportError:
        rows.append(("Python packages numpy and Pillow", False, "start this with .\\pipeline, which uses FightingEngine's own Python"))
    for name, ok, hint in rows:
        print("  [%s] %s%s" % ("ok" if ok else "--", name, "" if ok else ": " + hint))


def fresh_check():
    """Read-only file inventory. Existing projects cannot prove a clean run."""
    missing = 0
    for base, files_to_check in (
        (FE, ("Editor.exe", "Runtime/python/python.exe", "Runtime/bin/check_match_playback.exe",
              "Characters/FightMan/character.json", "Characters/FightMan/character.fedef",
              "Characters/FightMan/fighter.json", "Characters/FightMan/internal/rules/01-_info.ferules")),
        (PIPE, ("05_generate/tools/build_dummy.py", "07_test/tools/test_training_dummy.py",
                "07_test/tools/simulate.py", "07_test/tools/check_system.py", "07_test/tools/checklist.py",
                "characters/paul/test_checklist.html", "_shared/fresh_user_no_assets_test.md")),
    ):
        for name in files_to_check:
            if not os.path.isfile(os.path.join(base, name)):
                print("Missing:", os.path.join(base, name))
                missing += 1
    print("Setup files missing:", missing)
    print("File check only. Follow _shared/fresh_user_no_assets_test.md for build and editor checks.")
    return int(bool(missing))


def prototype(a):
    """Open or check picks using the local index when available, otherwise the sample."""
    if not a or a[1:] not in ([], ["check"], ["handoff"]) or not re.fullmatch(r"[a-z][a-z0-9_]{0,39}", a[0]):
        raise SystemExit("use: pipeline prototype <name> [check|handoff] (small letters, digits and _; 1-40 characters)")
    name = a[0]
    real = os.path.join(PIPE, "01_extract", "raw", "prototyper")
    sample = os.path.join(PIPE, "_shared", "prototyper", "sample")
    work = real if os.path.isfile(os.path.join(real, "clips.json")) else sample
    print("Picker data:", os.path.relpath(work, PIPE), flush=True)
    if len(a) == 2:
        script = os.path.join(PIPE, "_shared", "prototyper", "check_picks.py")
        return subprocess.run([sys.executable, script, work, name, a[1]]).returncode
    os.makedirs(os.path.join(work, name), exist_ok=True)
    print("Save location:", os.path.relpath(os.path.join(work, name, "prototype.json"), PIPE))
    return subprocess.run([sys.executable, os.path.join(PIPE, "_shared", "prototyper", "picker_server.py"), work]).returncode


def names():
    return sorted(d for d in os.listdir(os.path.join(PIPE, "characters")) if os.path.isdir(os.path.join(PIPE, "characters", d)) and d != "_template")


def load(name):
    name = name.lower()
    path = os.path.join(PIPE, "characters", name, "recipe.json")
    if not os.path.exists(path):
        raise SystemExit("characters/%s/recipe.json is missing. Known characters: %s. Start one with: pipeline new <name> <game>" % (name, ", ".join(names())))
    try:
        r = json.load(open(path, encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SystemExit("characters/%s/recipe.json, line %d: %s (often a missing comma, or a \\ that must be /)" % (name, e.lineno, e.msg))
    v = {"name": name, "Name": r.get("name", name), "game": r.get("game", ""), "py": sys.executable, "blender": blender(), "blender_py": blender_python(),
         "projects": os.path.join(FE, "Projects"), "fe": FE, "recipe": "characters/%s/recipe.json" % name,
         "model": r.get("model", {}).get("out", ""), "pack": os.path.splitext(r.get("model", {}).get("out", ""))[0] + "_pack", "import": r.get("sheet", {}).get("import", ""), "project": r.get("sheet", {}).get("project", "")}
    v.update(r.get("vars", {}))
    steps = json.load(open(os.path.join(PIPE, r.get("steps", "_shared/steps.json")), encoding="utf-8"))["steps"]
    return steps, v


def fill(text, v):
    return re.sub(r"\{(\w+)\}", lambda m: str(v.get(m.group(1), m.group(0))), text)


def files(patterns, v):
    """[(pattern, newest file or None)]"""
    out = []
    for p in patterns:
        p = fill(p, v)
        hit = glob.glob(p if os.path.isabs(p) else os.path.join(PIPE, p))
        out.append((p, max(hit, key=os.path.getmtime) if hit else None))
    return out


def state(step, v, record=None):
    if record is not None:
        if record["result"] != "pass":
            return "to do"
        current = fingerprints(step.get("needs", []), v)
        made = files(step.get("makes", []), v)
        if any(f is None for _, f in made):
            return "to do"
        if None in current.values() or current != record["inputs"]:
            return "old"
        return "done"
    made = files(step.get("makes", []), v)
    if not made:
        return "by eye"
    if any(f is None for _, f in made):
        return "to do"
    need = [f for _, f in files(step.get("needs", []), v) if f]
    if need and max(map(os.path.getmtime, need)) > min(os.path.getmtime(f) for _, f in made) + 2:
        return "old"
    return "done"


def show(step, v, st):
    print("\n%s  (%s, %s)\n" % (fill(step["title"], v), step["id"], "a command" if step.get("run") else "you do this by hand"))
    for line in step.get("how", []):
        print("  " + fill(line, v))
    for title, key in (("Needs", "needs"), ("Makes", "makes")):
        for p, f in files(step.get(key, []), v):
            print("  %s: %s%s" % (title, p, "" if f else "   <- not there yet"))
    if step.get("check"):
        print("  Check: " + fill(step["check"], v))
    if step.get("run"):
        print("\n  Run it:  .\\pipeline run %s %s" % (v["name"], step["id"]))
        for c in command(step, v):
            print("  (this starts: %s)" % subprocess.list2cmdline(c))
    print("\n  State:", st)


def command(step, v):
    runs = step["run"] if isinstance(step["run"][0], list) else [step["run"]]
    out = []
    for r in runs:
        c = []
        for a in r:
            if a.startswith("*"):                       # "*names" = a list from the recipe's vars
                c += [fill(str(x), v) for x in v.get(a[1:], [])]
            else:
                c.append(fill(a, v))
        out.append(c)
    return out


def fingerprints(patterns, v):
    checkpoint = import_module("01_extract.checkpoint")
    out = {}
    for pattern in patterns:
        path = os.path.abspath(os.path.join(PIPE, fill(pattern, v)))
        for hit in glob.glob(path) or [path]:
            try:
                out[hit] = checkpoint.snapshot([Path(hit)])["sha256"]
            except (OSError, checkpoint.StageError):
                out[hit] = None
    return out


def run_step(step, v):
    from _shared.tools import ledger

    started = time.monotonic()
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    inputs = fingerprints(step.get("needs", []), v)
    commands = []
    result = "fail"
    try:
        commands = command(step, v)
        gone = [p for p, f in files(step.get("needs", []), v) if f is None]
        if gone:
            raise SystemExit("this step needs files that are not there yet:\n  " + "\n  ".join(gone))
        for c in commands:
            left = [x for x in c if re.search(r"\{\w+\}", x) or x == ""]
            if left:
                raise SystemExit("not set in the recipe or not installed: %s" % (left if left != [""] else "a program path; run .\\pipeline to check"))
            print(">", subprocess.list2cmdline(c), flush=True)
            r = subprocess.run(c, cwd=PIPE)
            if r.returncode:
                print("\nThis step stopped with an error. The last lines above say why.")
                return r.returncode
        missing = [p for p, f in files(step.get("makes", []), v) if f is None]
        if missing:
            print("\nThis step reported success but did not make:")
            print("  " + "\n  ".join(missing))
            return 1
        if step["id"] == "build":  # keeps characters/<name>/remake.md up to date
            subprocess.run([sys.executable, os.path.join(PIPE, "_shared", "tools", "remake_table.py"), v["name"]], cwd=PIPE)
        print("\nFinished: %s." % step["id"], "Check: " + fill(step["check"], v) if step.get("check") else "", "\nNext: .\\pipeline status", v["name"])
        result = "pass"
        return 0
    finally:
        try:
            version = subprocess.run(["git", "rev-parse", "HEAD"], cwd=PIPE,
                                     capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            version = None  # ZIP distributions have no Git checkout.
        stages = (m.group(1) for c in commands for arg in c
                  if (m := re.search(r"(?:^|[/\\])(0[1-7]_[a-z]+)[/\\]", arg)))
        ledger.append(v["name"], {"time": stamp, "stage": next(stages, None),
                      "step": step["id"], "command": commands, "inputs": inputs,
                      "outputs": fingerprints(step.get("makes", []), v),
                      "version": version, "result": result,
                      "duration": round(time.monotonic() - started, 3)}, root=Path(PIPE))


def main(a):
    if not a or a[0] in ("-h", "--help", "help"):
        print(__doc__)
        print("Programs:")
        check()
        print("\nCharacters:", ", ".join(names()) or "none yet")
        return 0
    if a[0] == "new" and len(a) == 3:
        name, game = a[1].lower(), a[2]
        if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
            raise SystemExit("use small letters, digits and _ for the name")
        if not os.path.isdir(os.path.join(PIPE, "games", game)):
            raise SystemExit("games/%s does not exist. Known games: %s. For a new game copy games/_template first (_shared/new_character.md)."
                             % (game, ", ".join(sorted(x for x in os.listdir(os.path.join(PIPE, "games")) if x != "_template"))))
        dst = os.path.join(PIPE, "characters", name)
        os.makedirs(dst, exist_ok=True)
        for f in os.listdir(os.path.join(PIPE, "characters", "_template")):
            if os.path.exists(os.path.join(dst, f)):
                print("kept", f)
                continue
            shutil.copy2(os.path.join(PIPE, "characters", "_template", f), dst)
            if f == "recipe.json":
                p = os.path.join(dst, f)
                t = open(p, encoding="utf-8").read().replace("<name>", name).replace("<Name>", name.capitalize()).replace("<game>", game)
                open(p, "w", encoding="utf-8", newline="\n").write(t)
        print("made characters/%s. Next: .\\pipeline status %s" % (name, name))
        return 0
    if a[0] == "validate":
        from _shared.tools.schema import main as validate_file

        return validate_file(a[1:])
    if a[0] == "log" and len(a) == 2:
        from _shared.tools import ledger

        records = ledger.read(a[1].lower(), root=Path(PIPE))
        if not records:
            print("No run history for", a[1])
            return 0
        row = "{:<26}  {:<14}  {:<14}  {:<6}  {:>8}  {}"
        print(row.format("TIME (UTC)", "STAGE", "STEP", "RESULT", "SECONDS", "TOOLBOX"))
        for r in reversed(records):
            print(row.format(r["time"], r["stage"] or "-", r["step"], r["result"],
                             "%.3f" % r["duration"], (r["version"] or "unknown")[:12]))
        return 0
    if a[0] == "status" and len(a) == 2:
        from _shared.tools import ledger

        steps, v = load(a[1])
        latest = {r["step"]: r for r in ledger.read(v["name"], root=Path(PIPE))}
        nxt = None
        print("%s\n" % v["Name"])
        for n, s in enumerate(steps, 1):
            st = state(s, v, latest.get(s["id"]))
            waits = [p for p, f in files(s.get("needs", []), v) if f is None]
            if st in ("to do", "old") and not s.get("optional") and nxt is None:
                nxt = (s, st)
            print("  %2d. [%s] %-10s %s%s" % (n, {"done": "x", "to do": " ", "old": "~", "by eye": "?"}[st], s["id"], fill(s["title"], v),
                  (" (optional)" if s.get("optional") else "") + (" - waits for " + waits[0] if st == "to do" and waits else "")))
        print("\n  x done   ~ inputs changed or could not be verified   ? only you can tell")
        if nxt:
            show(nxt[0], v, nxt[1])
        else:
            print("\nEvery step that leaves a file is done.")
        return 0
    if a[0] in ("show", "run") and len(a) == 3:
        steps, v = load(a[1])
        step = next((s for s in steps if s["id"] == a[2]), None)
        if not step:
            raise SystemExit("no step %r. Steps: %s" % (a[2], ", ".join(s["id"] for s in steps)))
        if a[0] == "show" or not step.get("run"):
            from _shared.tools import ledger

            record = next((r for r in reversed(ledger.read(v["name"], root=Path(PIPE)))
                           if r["step"] == step["id"]), None)
            show(step, v, state(step, v, record))
            return 0
        return run_step(step, v)
    if a[0] == "fairness" and (len(a) == 1 or a[1] == "check"):
        tool = [os.path.join(PIPE, "_shared", "fairness", "fairness.py")] if len(a) == 1 else [os.path.join(PIPE, "_shared", "fairness", "fairness_check.py")] + a[2:]
        return subprocess.run([sys.executable] + tool).returncode
    if a[0] == "qa" and len(a) >= 2:
        return subprocess.run([sys.executable, os.path.join(PIPE, "07_test", "tools", "qa_package.py")] + a[1:]).returncode
    if a[0] == "items":
        return subprocess.run([sys.executable, os.path.join(PIPE, "_shared", "tools", "items.py")] + a[1:]).returncode
    if a[0] == "submit":
        return subprocess.run([sys.executable, os.path.join(PIPE, "07_test", "tools", "submit.py")] + a[1:]).returncode
    if a[0] == "ui":
        return subprocess.run([sys.executable, os.path.join(PIPE, "05_generate", "tools", "ui_theme.py")] + a[1:]).returncode
    if a[0] == "prototype":
        return prototype(a[1:])
    if a[0] == "backup":
        return subprocess.run([sys.executable, os.path.join(PIPE, "_shared", "tools", "backup.py")] + a[1:]).returncode
    if a[0] in ("route", "import"):
        return subprocess.run([sys.executable, "-B", os.path.join(PIPE, "01_extract", "routes.py")] + a).returncode
    if a[0] == "diagnose":
        return subprocess.run([sys.executable, os.path.join(PIPE, "01_extract", "diagnose.py")] + a[1:]).returncode
    if a[0] == "system":
        return subprocess.run([sys.executable, os.path.join(PIPE, "07_test", "tools", "check_system.py")] + a[1:]).returncode
    if a[0] == "table":
        return subprocess.run([sys.executable, os.path.join(PIPE, "_shared", "tools", "remake_table.py")] + a[1:]).returncode
    if a == ["fresh-check"]:
        return fresh_check()
    if a == ["dummy"]:
        return subprocess.run([sys.executable, os.path.join(PIPE, "05_generate", "tools", "build_dummy.py"), "--free"]).returncode
    if a == ["checklist"]:
        return subprocess.run([sys.executable, os.path.join(PIPE, "07_test", "tools", "checklist.py")]).returncode
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
