"""Makes one folder with everything a tester needs: match pack, projects for the editor, stages, checklists, guide, checksums.

    pipeline qa <number>                       about 10 minutes, result: QA packages/QA-<number>
    pipeline qa <number> --pack <folder>       uses a match pack that make_match_pack.py has just made
Reads the projects, never changes them. Fighters and stages: at the top of make_match_pack.py.
"""
import hashlib
import json
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_match_pack as P  # noqa: E402

CHECKLISTS = ["paul", "alice", "terry"]
CMD = """@echo off
setlocal
set "FE=%FE_DIR%"
if "%FE%"=="" set "FE=%LOCALAPPDATA%\\Programs\\FightingEngine\\0.1.0"
set "PY=%FE%\\Runtime\\python\\python.exe"
if not exist "%PY%" (
  echo FightingEngine 0.1.0 was not found in "%FE%".
  echo Install it first, or set the variable FE_DIR to its folder.
  pause
  exit /b 1
)
"""


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for part in iter(lambda: f.read(1 << 20), b""):
            h.update(part)
    return h.hexdigest()


def write(path, text, eol="\n"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline=eol) as f:
        f.write(text)


def main(number, pack=None):
    out = P.PIPE / "QA packages" / ("QA-" + number)
    if out.exists():
        raise SystemExit("%s exists already. Choose another number." % out)
    projects = [P.FE / "Projects" / n for n, _ in P.FIGHTERS]
    if pack:                                                   # a pack older than a project would test something else
        made = os.path.getmtime(os.path.join(pack, "roster.json"))
        late = [str(p) for p in projects if max(f.stat().st_mtime for f in p.rglob("*") if f.is_file()) > made]
        if late:
            raise SystemExit("changed after this match pack was made, make a new one: " + ", ".join(late))
        shutil.copytree(pack, out / "MatchPack")
    else:
        P.main(out / "MatchPack")
    skip = shutil.ignore_patterns("*.bak", "__pycache__")
    for p in projects:
        shutil.copytree(p, out / "Projects" / p.name, ignore=skip)
    for s, _ in P.STAGES:
        if P.PIPE in s.parents:                                # the others come with FightingEngine
            shutil.copytree(s, out / "Stages" / s.name, ignore=skip)
    lists = out / "Checklists"
    for n in CHECKLISTS:                                       # without anybody's earlier marks
        os.makedirs(lists / "characters" / n)
        shutil.copy2(P.PIPE / "characters" / n / "test_checklist.html", lists / "characters" / n)
        shutil.copy2(P.PIPE / "characters" / n / "README.md", out / ("How to play %s.md" % n.capitalize()))
    os.makedirs(lists / "program" / "tools")
    shutil.copy2(P.PIPE / "07_test/tools/checklist.py", lists / "program" / "tools")
    ffs = json.load(open(P.FE / "Projects" / "Paul" / "fairness.json", encoding="utf-8"))["version"]
    line = "QA %s, %s, Fisharu Fairness System %s, FightingEngine %s" % (number, time.strftime("%Y-%m-%d %H:%M"), ffs, P.FE.name)
    write(out / "Checklists" / "VERSION.txt", line + "\n")
    guide = open(P.PIPE / "07_test/qa/START_HERE.html", encoding="utf-8").read()
    write(out / "START HERE.html", guide.replace("@@VERSION@@", line))
    write(out / "Open checklists.cmd", CMD + '"%PY%" -I "%~dp0Checklists\\program\\tools\\checklist.py" --open\npause\n', "\r\n")
    write(out / "Check files.cmd", CMD + '"%PY%" -I "%~dp0Checklists\\program\\tools\\check_files.py"\npause\n', "\r\n")
    write(lists / "program" / "tools" / "check_files.py", CHECK)
    files = sorted(f for f in out.rglob("*") if f.is_file())
    write(lists / "program" / "checksums.txt", "".join("%s  %s\n" % (sha(f), f.relative_to(out).as_posix()) for f in files))
    print("made", out, "| %d files, %d MB |" % (len(files) + 1, sum(f.stat().st_size for f in files) / 1e6), line)


CHECK = '''"""Did every file arrive complete? Compares this package with its checksums."""
import hashlib, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
bad, n = [], 0
for line in open(os.path.join(os.path.dirname(HERE), "checksums.txt"), encoding="utf-8"):
    want, name = line.rstrip("\\n").split("  ", 1)
    n += 1
    try:
        with open(os.path.join(ROOT, name), "rb") as f:
            ok = hashlib.sha256(f.read()).hexdigest() == want
    except OSError:
        ok = False
    if not ok:
        bad.append(name)
print("%d files checked. " % n + ("All complete." if not bad else "%d missing or changed. Copy the folder again:" % len(bad)))
print("\\n".join("  " + b for b in bad[:20]))
'''

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or not a[0].isalnum() or (a[1:] and (len(a) != 3 or a[1] != "--pack")):
        raise SystemExit(__doc__)
    main(a[0], a[2] if a[1:] else None)
