"""Keeps a second copy of the whole project folder, game files included, on another drive.

    pipeline backup --to "D:\\somewhere\\my backup"    choose the folder once (kept in backup.json, not in the repository), then back up
    pipeline backup                                   bring the backup up to date
    pipeline backup --check                           compare the contents of every file (minutes); changes nothing
    pipeline backup --hook <clone>                    from now on every "git push" from that clone does it by itself

In the backup folder: "current" = the project as it is now; "older/<date time>" = files that were changed or deleted since, as they were before.
Nothing in "older" is ever removed by itself: delete old dates by hand when they take too much room.
To restore, copy "current" back. A file you lost earlier: look into the newest "older" folder that has it.
It stops if the project has lost more than a fifth of its files since the last backup (--anyway if that is right).
"""
import hashlib
import json
import os
import shutil
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONF = os.path.join(ROOT, "backup.json")
SKIP = {"__pycache__"}


def long(p):
    p = os.path.abspath(p)
    return "\\\\?\\" + p if os.name == "nt" and not p.startswith("\\\\") else p


def scan(root):
    """{path inside: (size, time)}"""
    out, root = {}, long(root)

    def fail(e):
        raise SystemExit("backup: can't read %s (%s). Nothing was changed." % (e.filename, e.strerror))
    for d, ds, fs in os.walk(root, onerror=fail):
        ds[:] = [x for x in ds if x not in SKIP]
        for f in fs:
            p = os.path.join(d, f)
            try:
                s = os.stat(p)
            except FileNotFoundError:                         # a test's temporary file, gone again
                continue
            out[os.path.relpath(p, root)] = (s.st_size, s.st_mtime)
    return out


def same(a, b):
    return a[0] == b[0] and abs(a[1] - b[1]) < 2.1            # some drives store the time in steps of 2 seconds


def digest(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.digest()


def check(source, now):
    a, b = scan(source), scan(now)
    bad = ["missing in the backup: " + k for k in sorted(a.keys() - b.keys())] + ["only in the backup: " + k for k in sorted(b.keys() - a.keys())]
    for k in sorted(a.keys() & b.keys()):
        try:
            if digest(os.path.join(long(source), k)) != digest(os.path.join(long(now), k)):
                bad.append("different: " + k)
        except OSError as e:
            bad.append("can't read: %s (%s)" % (k, e.strerror))
    print("\n".join(bad[:40]))
    print("backup check: %d files, %d not the same%s" % (len(a), len(bad), " (files changed since the last backup count too)" if bad else ""))
    return 1 if bad else 0


def update(source, target, anyway=False):
    now, began = os.path.join(target, "current"), time.time()
    os.makedirs(long(now), exist_ok=True)
    a, b = scan(source), scan(now)
    if len(b) > 50 and len(a) < 0.8 * len(b) and not anyway:
        raise SystemExit("backup: stopped, nothing changed. The project has %d files, the backup %d. If that is right: --anyway" % (len(a), len(b)))
    write, gone = [k for k in a if k not in b or not same(a[k], b[k])], [k for k in b if k not in a]
    need, free = sum(a[k][0] for k in write), shutil.disk_usage(long(now)).free
    if need > free - 5 * 2 ** 30:
        raise SystemExit("backup: stopped, nothing changed. It needs %.1f GB, %.1f GB are free (5 GB stay free)" % (need / 2 ** 30, free / 2 ** 30))
    older, failed, done = os.path.join(target, "older", time.strftime("%Y-%m-%d %H%M%S")), [], 0

    def aside(k):
        p = os.path.join(long(older), k)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        os.replace(os.path.join(long(now), k), p)
    for k in write:
        dst = os.path.join(long(now), k)
        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(os.path.join(long(source), k), dst + ".part")      # complete first, then in place
            if k in b:
                aside(k)
            os.replace(dst + ".part", dst)
            done += 1
        except OSError as e:
            failed.append("%s (%s)" % (k, e.strerror))
            if os.path.exists(dst + ".part"):
                os.remove(dst + ".part")
    for k in gone:
        try:
            aside(k)
        except OSError as e:
            failed.append("%s (%s)" % (k, e.strerror))
    json.dump({"source": source, "files": len(a), "failed": len(failed), "time": time.strftime("%Y-%m-%d %H:%M:%S")},
              open(os.path.join(target, "last_backup.json"), "w", encoding="utf-8"), indent=1)
    print("backup: %d files, %d copied (%.1f MB), %d deleted ones set aside, %.0f s -> %s" % (len(a), done, need / 1e6, len(gone), time.time() - began, now))
    if failed:
        print("backup: NOT COMPLETE, %d files failed:\n  %s" % (len(failed), "\n  ".join(failed[:20])))
    return 1 if failed else 0


def hook(clone):
    d = os.path.join(clone, ".git", "hooks")
    if not os.path.isdir(d):
        raise SystemExit("%s is not a git clone" % clone)
    p = os.path.join(d, "pre-push")
    if os.path.exists(p) and "backup.py" not in open(p, encoding="utf-8").read():
        raise SystemExit("%s exists already and is not ours: add the line yourself" % p)
    line = '"%s" "%s" 1>&2 || echo "BACKUP FAILED, the push goes on" >&2' % (sys.executable.replace("\\", "/"), os.path.abspath(__file__).replace("\\", "/"))
    open(p, "w", encoding="utf-8", newline="\n").write("#!/bin/sh\n# made by pipeline backup --hook\n%s\nexit 0\n" % line)
    os.chmod(p, 0o755)
    print("every push from %s now updates the backup" % clone)
    return 0


def main(a):
    if "-h" in a or "--help" in a:
        print(__doc__)
        return 0
    if "--hook" in a:
        return hook(a[a.index("--hook") + 1])
    if "--to" in a:
        t = os.path.abspath(a[a.index("--to") + 1])
        if os.path.normcase(t + os.sep).startswith(os.path.normcase(ROOT + os.sep)):
            raise SystemExit("the backup can't be inside the project")
        if os.path.isdir(t) and os.listdir(t) and not os.path.isdir(os.path.join(t, "current")):
            raise SystemExit("%s holds other things: choose a new or empty folder" % t)
        json.dump({"to": t}, open(CONF, "w", encoding="utf-8"), indent=1)
    if not os.path.exists(CONF):
        raise SystemExit('no backup folder chosen yet: pipeline backup --to "<folder on another drive>"')
    target = json.load(open(CONF, encoding="utf-8"))["to"]
    if "--check" in a:
        return check(ROOT, os.path.join(target, "current"))
    os.makedirs(target, exist_ok=True)
    lock = os.path.join(target, "running.lock")
    if os.path.exists(lock) and time.time() - os.path.getmtime(lock) > 3 * 3600:         # left behind by a crash
        os.remove(lock)
    try:
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
    except FileExistsError:
        raise SystemExit("backup: another one is running (%s)" % lock)
    try:
        return update(ROOT, target, "--anyway" in a)
    finally:
        os.remove(lock)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
