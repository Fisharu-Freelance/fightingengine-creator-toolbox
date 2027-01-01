"""Is anything in here that must not become public? Game files, engine files, personal data, very large files.

    python check_submission.py FILE_OR_FOLDER ...        checks files (as `pipeline submit` does before it sends anything)
    python check_submission.py --commits BASE HEAD       checks every file version that commits after BASE bring in (GitHub does this)
    ... --owner                                          the owner's own push: our drawings and .github/ are fine too

Only plain text of known types passes: the safe side is to refuse. The rules are at the top of this file.
"""
import os
import re
import subprocess
import sys

TEXT = {".md", ".py", ".json", ".csv", ".html", ".txt", ".cmd"}
ALSO = {".gitignore", "LICENSE"}
GLB_ALLOWED = {"characters/jessica/jessica_game.glb": 10_000_000}   # the one approved binary (Meshy, CC BY 4.0; see ASSET_LICENSES.md)
LARGEST = 300_000                                                    # bytes
LARGER = {"03_spec/character_spec.json": 1_500_000}                  # our own large files
PRIVATE = ("01_extract/raw/", "02_normalize/anim", "04_blender/paul_retro_build", "04_blender/renders/", "05_generate/audio/", "07_test/stages/", "reference material/",
           "claude outputs/", "claude work/", "qa packages/", "ui/", "projects/", "matchpack/", "stages/", "screenpacks/", ".claude/")
CONTENT = [
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}", re.I), "an email address"),
    (re.compile(r"[a-z]:[\\/]+users[\\/]+(?!public\b|you\b|name\b|<)[^\\/\s\"'<>|%*$]+|/(?:c/users|home)/(?!you\b|name\b|runner\b|<)[\w.-]+", re.I), "a path with somebody's user name"),
    (re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}|sk-[A-Za-z0-9_-]{30,}|AKIA[0-9A-Z]{16})\b|-----BEGIN [A-Z ]*PRIVATE KEY"), "a password or access key"),
    (re.compile(r"\b0x[0-9a-f]{64}\b", re.I), "something that looks like a decryption key"),
]
ALLOWED_MAIL = re.compile(r"@(?:users\.noreply\.github\.com|anthropic\.com|example\.(?:com|org))$", re.I)


def problems(name, data, owner=False):
    """name = path inside the repository; data = the file's bytes. -> list of reasons in plain words, empty = fine"""
    name = name.replace("\\", "/")
    low, base = name.lower(), name.rsplit("/", 1)[-1]
    out = []
    if any(low.startswith(p) for p in PRIVATE):
        out.append("is in a private folder")
    if low.startswith("05_generate/art/") and low.endswith(".png") and data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) <= LARGEST:
        return out + ([] if owner else ["is a picture: only the owner adds those"])
    if low in GLB_ALLOWED:
        # one approved binary: the GLB header, a size cap, and the JSON part scanned like text
        if data[:4] != b"glTF" or len(data) > GLB_ALLOWED[low]:
            return out + ["is not the approved GLB, or is too large"]
        json_len = int.from_bytes(data[12:16], "little")
        json_part = data[20:20 + json_len].decode("utf-8", "replace")
        for rule, what in CONTENT:
            if rule.search(json_part):
                out.append("holds %s in its JSON part" % what)
        return out
    if os.path.splitext(low)[1] not in TEXT and base not in ALSO and not (owner and low.startswith(".github/") and (low.endswith(".yml") or low == ".github/codeowners")):
        return out + ["is not a type of file we take (%s)" % ", ".join(sorted(TEXT))]
    if len(data) > LARGER.get(name, LARGEST):
        out.append("is too large (%d KB, at most %d)" % (len(data) // 1000, LARGER.get(name, LARGEST) // 1000))
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return out + ["is not plain text (UTF-8)"]
    if "\0" in text:
        return out + ["is not plain text"]
    share = sum(c in "0123456789.,-+eE[] \t\r\n" for c in text) / max(1, len(text))
    if name not in LARGER and (low.endswith(".json") and len(text) > 800 and share > 0.67        # measured: motions 0.70 and more, our own .json 0.63 and less
                               or low.endswith((".csv", ".txt")) and len(text) > 20_000 and share > 0.85):
        out.append("holds almost only numbers, like a model or a motion of a game")
    if re.search(r"[A-Za-z0-9+/=]{4000}", text):
        out.append("holds a packed file as text")
    for rule, what in CONTENT:
        for m in rule.finditer(text):
            if what == "an email address" and ALLOWED_MAIL.search(m.group()):
                continue
            out.append("holds %s, line %d" % (what, text.count("\n", 0, m.start()) + 1))      # the line, never the text itself: this log is public
            break
    return out


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, check=True).stdout


def commits(base, head, owner=False):
    """every file version that is new between base and head, also one that a later commit deleted again"""
    seen = {}
    for c in git("rev-list", "%s..%s" % (base, head)).decode().split():
        for row in git("diff-tree", "-r", "-m", "--root", "--no-commit-id", "--no-renames", "-z", c).split(b"\0:"):
            meta, _, path = row.lstrip(b":").partition(b"\0")
            f = meta.split()
            if len(f) == 5 and f[4] != b"D":
                seen[(path.rstrip(b"\0").decode("utf-8", "replace"), f[3].decode(), f[1].decode())] = c
    old = set(git("ls-tree", "-r", "--format=%(objectname)", base).decode().split())
    for (path, blob, mode), c in sorted(seen.items()):
        if blob in old:
            continue
        if mode not in ("100644", "100755"):
            yield path, c, ["is a link or another repository, not a file"]
        else:
            yield path, c, problems(path, git("cat-file", "blob", blob), owner) + (["changes GitHub's checks: only the owner does that"] if path.startswith(".github/") and not owner else [])


def files(paths):
    for p in paths:
        for f in ([p] if os.path.isfile(p) else [os.path.join(b, x) for b, _, fs in os.walk(p) for x in fs]):
            with open(f, "rb") as h:
                yield os.path.relpath(f), None, problems(os.path.relpath(f), h.read())


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--owner"]
    owner = "--owner" in sys.argv
    if not a or a[0] == "--commits" and len(a) != 3:
        sys.exit(__doc__)
    n = bad = 0
    for path, commit, why in (commits(*a[1:], owner) if a[0] == "--commits" else files(a)):
        n += 1
        bad += bool(why)
        for w in why:
            print("REFUSED  %s %s%s" % (ascii(path)[1:-1], w, " (commit %s)" % commit[:8] if commit else ""))
    print("%d files checked, %d refused" % (n, bad))
    sys.exit(bool(bad))
