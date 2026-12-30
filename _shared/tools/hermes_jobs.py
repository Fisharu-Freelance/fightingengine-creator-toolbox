"""Optional: hands reading and research jobs to Hermes (Nous account), one after the other. Standard library only.
Give it only copies of files you may share: the text is sent to Nous. Folder: hermes_jobs here, or the variable HERMES_JOBS.

    python hermes_jobs.py --status        limits of the Nous account, free models, state of every job
    python hermes_jobs.py [--free]        run what is waiting; --free = only jobs a free model can do

A job = a folder in JOBS with task.txt, job.json {"order": 1, "model": "...", "free": false, "tools": "file", "turns": 14} and copies of the files it needs.
Answer: answer.md in the folder. A folder with answer.md is done; failed.txt = tried, no answer (delete it to try again).
Stops when the month's allowance is over MAX_MONTH percent. Never prints names, mail or tokens.
"""
import glob, json, os, shutil, subprocess, sys, time
JOBS = os.environ.get("HERMES_JOBS") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "hermes_jobs")
HOME = os.path.join(os.environ["LOCALAPPDATA"], "hermes")
HERMES = shutil.which("hermes") or next(iter(glob.glob(os.path.join(HOME, "bin", "hermes*"))), "hermes")
MAX_MONTH = 60
FREE = "upstage/solar-mini-4-5:free"
ASK = """
import json
from hermes_cli.nous_account import get_nous_portal_account_info as f
from hermes_cli.models_pricing import get_pricing_for_provider as g
u=(getattr(f(force_fresh=True),"raw_account",None) or {}).get("usage_window") or {}
p={k:(v if isinstance(v,dict) else vars(v)) for k,v in g("nous").items()}
print("LIMITS"+json.dumps({"used":{x.get("label"):x.get("used_bp",0)/100 for x in u.get("gauges",[])},"free":[k for k,v in p.items() if k.endswith(":free")]}))
"""


def limits():
    py = glob.glob(os.path.join(HOME, "installs", "*", "environments", "*", "venv", "Scripts", "python.exe"))[0]
    out = subprocess.run([py, "-I", "-c", ASK], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120).stdout
    return json.loads(next(l for l in out.splitlines() if l.startswith("LIMITS"))[6:])


def jobs():
    for d in sorted(glob.glob(os.path.join(JOBS, "*", ""))):
        if os.path.exists(d + "task.txt") and os.path.exists(d + "job.json"):
            with open(d + "job.json", encoding="utf-8") as f:
                j = json.load(f)
            state = "done" if os.path.exists(d + "answer.md") else "failed" if os.path.exists(d + "failed.txt") else "waiting"
            yield j.get("order", 99), d, j, state


def log(text):
    print(text, flush=True)
    with open(os.path.join(JOBS, "log.txt"), "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M ") + text + "\n")


def main():
    now = limits()
    if "--status" in sys.argv:
        print("Nous, percent used:", now["used"], "| free models:", now["free"])
        for o, d, j, s in sorted(jobs(), key=lambda x: x[0]):
            print("%-8s %-32s %s" % (s, os.path.basename(d[:-1]), FREE if j.get("free") else j["model"]))
        return
    for o, d, j, s in sorted(jobs(), key=lambda x: x[0]):
        if s != "waiting" or ("--free" in sys.argv and not j.get("free")):
            continue
        name, model = os.path.basename(d[:-1]), j["model"]
        month = limits()["used"].get("This month", 100)
        if month >= MAX_MONTH:
            if not (j.get("free") and FREE in now["free"]):
                log("%s: not started, month at %.0f %%" % (name, month))
                continue
            model = FREE
        elif j.get("free") and FREE in now["free"]:
            model = FREE
        log("%s: started with %s" % (name, model))
        try:
            r = subprocess.run([HERMES, "chat", "-Q", "--safe-mode", "--provider", "nous", "-m", model, "-t", j.get("tools", "file"), "--max-turns", str(j.get("turns", 14)), "--oneshot", "--query-file", "task.txt"],
                               cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=j.get("minutes", 15) * 60)
            text, why = r.stdout.strip(), "exit %s %s" % (r.returncode, r.stderr[-300:])
        except subprocess.TimeoutExpired:
            text, why = "", "no answer in time"
        ok = len(text) > 200
        with open(d + ("answer.md" if ok else "failed.txt"), "w", encoding="utf-8") as f:
            f.write(text if ok else why + "\n" + text)
        log("%s: %s" % (name, "answer.md, %d characters" % len(text) if ok else "failed, " + why[:120]))


if __name__ == "__main__":
    main()
