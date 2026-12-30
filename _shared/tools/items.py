"""Open items other people can take: _shared/open_items.json.

    pipeline items          the list, with what each one needs; also says who is already on it (asks GitHub, if gh is there)
    pipeline items --mac    only what can be done on a Mac (there: python3 pipeline.py items --mac)
    pipeline items P1       the whole task
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REPO = "Fisharu-Freelance/fightingengine-character-pipeline-v1"


def taken():
    """{item id: address} of open pull requests whose title starts with [id]; None when GitHub can't be asked"""
    try:
        r = subprocess.run(["gh", "pr", "list", "-R", REPO, "--state", "open", "--limit", "100", "--json", "title,url"], capture_output=True, text=True, encoding="utf-8", timeout=20)
        rows = json.loads(r.stdout) if r.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        rows = None
    if rows is None:
        return None
    return {m[1].upper(): x["url"] for x in rows for m in [re.match(r"\s*\[(\w+)\]", x["title"])] if m}


def main(a):
    with open(os.path.join(ROOT, "_shared", "open_items.json"), encoding="utf-8") as f:
        groups = json.load(f)["groups"]
    items = [x for g in groups for x in g["items"]]
    busy = taken()
    if a and a[0] == "--mac":
        for title, test in (("Completely on a Mac", lambda m: m == "yes"), ("Partly on a Mac, the rest needs Windows", lambda m: m.startswith("part"))):
            print("\n" + title)
            for x in items:
                if test(x.get("mac", "")):
                    print("  %-4s %-62s %-7s needs: %s%s" % (x["id"], x["title"], x["size"], x["needs"], "   TAKEN " + busy[x["id"]] if busy and x["id"] in busy else ""))
                    if x["mac"] != "yes":
                        print("       " + x["mac"][6:])
        print("\nEverything else needs FightingEngine, which runs on Windows. One of them:  python3 pipeline.py items T1")
        return 0
    if not a:
        for x in items:
            for g in groups:
                if g["items"][0] is x:
                    print("\n" + g["name"])
            print("  %-4s %-62s %-7s needs: %s%s" % (x["id"], x["title"], x["size"], x["needs"], "   TAKEN " + busy[x["id"]] if busy and x["id"] in busy else ""))
        print("\nOne of them:  .\\pipeline items P1      How it works: CONTRIBUTE_WITH_CLAUDE.md")
        if busy is None:
            print("Could not ask GitHub what is already taken; look at https://github.com/%s/pulls" % REPO)
        return 0
    x = next((x for x in items if x["id"] == a[0].upper()), None)
    if not x:
        raise SystemExit("no item %s. The list: .\\pipeline items" % a[0])
    print("%s  %s\n\nNeeds:  %s\nSize:   %s\nRead:   %s\n\nTask:   %s\n\nDone when: %s" % (x["id"], x["title"], x["needs"], x["size"], ", ".join(x["read"]), x["task"], x["done"]))
    if busy and x["id"] in busy:
        print("\nSomebody is on it already:", busy[x["id"]])
    print('\nSend it: .\\pipeline submit changes "[%s] what you did"   shows the list; with --send at the end it goes out.' % x["id"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
