"""Sends test results or changes to the project as a pull request. Nothing leaves this computer without --send, and never a refused file.

    submit.py results <QA package folder> <name shown to others>      your marks and notes from a QA package
    submit.py changes "<what you changed>"                            changed scripts and documents of this clone of the repository
    ... --send                                                        really sends it. Without it you only see the list

In the repository also as `pipeline submit ...`. Needs Git, and for --send GitHub's program `gh`, signed in once with: gh auth login
What it takes: marks (test_results.json) and notes (Checklists/notes_*.md, Results/*.md, *.txt), or in a clone everything git sees as changed.
It makes ONE new commit from the files as they are now: older commits of yours, and the email address in them, are not sent.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_submission  # noqa: E402

REPO = os.environ.get("SUBMIT_REPO", "Fisharu-Freelance/fightingengine-character-pipeline-v1")
URL = os.environ.get("SUBMIT_URL", "https://github.com/%s.git" % REPO)              # another address (a folder) only for trying this out
TRIAL = "SUBMIT_URL" in os.environ
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def run(*cmd, cwd=None, data=None, env=None, must=True):
    try:
        r = subprocess.run(cmd, cwd=cwd, input=data, capture_output=True, env={**os.environ, **(env or {})})
    except FileNotFoundError:
        raise SystemExit("%s is missing. Install it with: winget install %s" % (cmd[0], {"git": "Git.Git", "gh": "GitHub.cli"}.get(cmd[0], cmd[0])))
    if must and r.returncode:
        raise SystemExit("%s %s did not work:\n%s" % (cmd[0], cmd[1], r.stderr.decode("utf-8", "replace").strip()[-800:]))
    return r.stdout.decode("utf-8", "replace").strip() if must else r


def results(package, name):
    """-> {path in the repository: bytes}, text for the pull request"""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,38}", name):
        raise SystemExit("name: letters, digits, - and _ only. Everybody can read it; it needn't be your real name.")
    lists = os.path.join(package, "Checklists")
    try:
        version = open(os.path.join(lists, "VERSION.txt"), encoding="utf-8").readline().strip()
        number = re.match(r"QA (\w+)", version).group(1)
    except (OSError, AttributeError):
        raise SystemExit("%s is not a QA package (no Checklists/VERSION.txt)" % package)
    to, out, table = "testing/qa-%s/%s/" % (number, name), {}, []
    chars = os.path.join(lists, "characters")
    for c in sorted(os.listdir(chars)):
        f = os.path.join(chars, c, "test_results.json")
        if os.path.exists(f):
            marks = json.load(open(f, encoding="utf-8"))
            if any(not k.startswith("_") for k in marks):
                out[to + c + ".json"] = (json.dumps(marks, ensure_ascii=False, indent=1) + "\n").encode()
                table.append("- %s: %d entries" % (c, sum(not k.startswith("_") for k in marks)))
    for d, ok in ((lists, lambda f: f.startswith("notes_")), (os.path.join(package, "Results"), lambda f: True)):
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if ok(f) and f.lower().endswith((".md", ".txt")):
                out[to + f] = open(os.path.join(d, f), "rb").read()
                table.append("- notes: " + f)
    if not out:
        raise SystemExit("no marks and no notes in %s yet" % package)
    return out, "Test results from %s, %s.\n\n%s\n" % (name, version, "\n".join(table))


def changes(title):
    """-> {path: bytes, or None for a deleted file}, text, base commit"""
    if not os.path.exists(os.path.join(ROOT, ".git")):
        raise SystemExit("%s is not a clone of the repository" % ROOT)
    run("git", "fetch", "-q", URL, "main", cwd=ROOT)
    base = run("git", "merge-base", "HEAD", "FETCH_HEAD", cwd=ROOT)
    names = lambda *a: [x for x in run("git", "-c", "core.quotepath=off", *a, "-z", cwd=ROOT).split("\0") if x]
    out = {}
    for f in names("diff", "--name-only", "--no-renames", base) + names("ls-files", "--others", "--exclude-standard"):
        full = os.path.join(ROOT, f)
        if os.path.islink(full):
            raise SystemExit("%s is a link; only plain files can be sent" % f)
        data = open(full, "rb").read() if os.path.isfile(full) else None
        out[f] = data if data is None or b"\0" in data else data.replace(b"\r\n", b"\n")
    if not out:
        raise SystemExit("nothing is changed here")
    return out, title + "\n", base


def commit(repo, base, files, message, who):
    """one commit on top of base, without touching the working folder or the branch"""
    with tempfile.TemporaryDirectory() as t:
        env = {"GIT_INDEX_FILE": os.path.join(t, "index")}
        run("git", "read-tree", base, cwd=repo, env=env)
        rows = b""
        for path, data in files.items():
            if data is None:
                rows += b"0 %s\t%s\0" % (b"0" * 40, path.encode())
            else:
                rows += b"100644 %s\t%s\0" % (run("git", "hash-object", "-w", "--stdin", cwd=repo, data=data).encode(), path.encode())
        run("git", "update-index", "-z", "--index-info", cwd=repo, env=env, data=rows)
        tree = run("git", "write-tree", cwd=repo, env=env)
        ident = {"GIT_%s_%s" % (a, b): v for a in ("AUTHOR", "COMMITTER") for b, v in (("NAME", who[0]), ("EMAIL", who[1]))}
        return run("git", "commit-tree", tree, "-p", base, cwd=repo, env=ident, data=message.encode())


def send(repo, base, files, title, body):
    if TRIAL:
        login, number, target, head = "tester", 1, URL, ""
    else:
        if run("gh", "auth", "status", "--hostname", "github.com", must=False).returncode:
            raise SystemExit("Sign in to GitHub first (you do that yourself): gh auth login")
        me = json.loads(run("gh", "api", "user"))
        login, number = me["login"], me["id"]
        target, head = URL, ""
        if run("gh", "api", "repos/" + REPO, "--jq", ".permissions.push") != "true":       # no write access: your own copy on GitHub
            fork = json.loads(run("gh", "api", "-X", "POST", "repos/%s/forks" % REPO))["full_name"]
            target, head = "https://github.com/%s.git" % fork, login + ":"
            for _ in range(20):
                if not run("gh", "api", "repos/%s/git/ref/heads/main" % fork, must=False).returncode:
                    break
                time.sleep(3)
    branch = "tester/%s/%s" % (login, time.strftime("%Y%m%d-%H%M%S"))
    c = commit(repo, base, files, title + "\n\n" + body, (login, "%d+%s@users.noreply.github.com" % (number, login)))
    key = [] if TRIAL else ["-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential"]
    run("git", *key, "push", "-q", target, "%s:refs/heads/%s" % (c, branch), cwd=repo)
    if TRIAL:
        print("trial: pushed %s to %s, no pull request made" % (branch, target))
        return
    r = run("gh", "pr", "create", "--repo", REPO, "--base", "main", "--head", head + branch, "--title", title, "--body", body, must=False)
    if r.returncode:
        raise SystemExit("The files are on GitHub in the branch %s, but the pull request was not made:\n%s" % (branch, r.stderr.decode("utf-8", "replace").strip()))
    print("Sent:", r.stdout.decode().strip())


def main(a):
    go, a = "--send" in a, [x for x in a if x != "--send"]
    if len(a) == 3 and a[0] == "results":
        files, body = results(a[1], a[2])
        title, base = body.split(".\n")[0], None
    elif len(a) == 2 and a[0] == "changes" and a[1].strip():
        files, body, base = changes(a[1].strip())
        title = a[1].strip().split("\n")[0][:100]
    else:
        print(__doc__)
        return 2
    bad = 0
    print(title + "\n")
    for f, data in files.items():
        why = check_submission.problems(f, data) if data is not None else []
        if f.startswith(".github/"):
            why = why + ["changes GitHub's checks: only the owner does that"]
        bad += bool(why)
        print("  %s  %s%s" % ("REFUSED" if why else "ok     ", f, " (deleted)" if data is None else "  %d KB" % (len(data) // 1000 + 1)))
        for w in why:
            print("           " + w)
    if bad:
        print("\nNothing was sent: %d of %d files are refused. Take them out or correct them, then try again." % (bad, len(files)))
        return 1
    if not go:
        print("\nNothing was sent yet. Everybody will be able to read these files, also after the pull request is closed.\nLook at them, then run the same command again with --send at the end.")
        return 0
    if base:
        send(ROOT, base, files, title, body)
    else:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:                  # a tester has no clone: a small one for the moment
            run("git", "clone", "-q", "--bare", "--depth", "1", "--branch", "main", URL, os.path.join(t, "r"))
            repo = os.path.join(t, "r")
            send(repo, run("git", "rev-parse", "HEAD", cwd=repo), files, title, body)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
