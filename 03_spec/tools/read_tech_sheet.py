"""Read one character's tab of Applay's Tekken 8 Library: key moves, punishers, combos, guaranteed follow-ups, wall combos.
    python read_tech_sheet.py             list the characters
    python read_tech_sheet.py Paul        print the tab, one line per row; the number is the column (cells that span rows show their span)

The sheet lives on the web and is read fresh each time: its author asks people not to pass on copies, so don't save one into the project.
Use it as a list of what must connect, and turn those combos into tests (07_test/tools/regression.py).
"""
import html
import re
import sys
import urllib.request

URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vTsgbCJNSTKajMNlJvQleJOl0eTiEcV-PbeU0obDg1lsSqmz0lTtcD2k6NzfTPt7Db9Ua2dz1o_34Sv/pubhtml"


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=40).read().decode("utf-8")


def tabs():
    return dict(re.findall(r'name: "([^"]+)", pageUrl: "[^"]*?gid(?:=|\\x3d)(\d+)', get(URL)))


def rows(gid):
    """(row, [(column, rows it spans, text)]) with merged cells put where they belong."""
    taken = set()
    for i, r in enumerate(get("%s/sheet?headers=false&gid=%s" % (URL, gid)).split("<tr")[1:]):
        c, line = 0, []
        for attrs, body in re.findall(r"<td([^>]*)>(.*?)</td>", r, re.S):
            while (i, c) in taken:
                c += 1
            w, h = (int((re.search(k + r'="(\d+)"', attrs) or [0, 1])[1]) for k in ("colspan", "rowspan"))
            taken |= {(i + a, c + b) for a in range(h) for b in range(w)}
            text = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br\s*/?>", " / ", body))).strip()
            if text:
                line.append((c, h, text))
            c += w
        if line:
            yield i, line


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    t = tabs()
    if len(sys.argv) < 2:
        print("\n".join(t))
    else:
        name = next((n for n in t if n.lower().startswith(sys.argv[1].lower())), None)
        if not name:
            raise SystemExit("no tab for %s; run without a name for the list" % sys.argv[1])
        for i, line in rows(t[name]):
            print(i, " | ".join("%d%s: %s" % (c, "x%d" % h if h > 1 else "", x) for c, h, x in line))
