"""Tests the prototyper's parts against FORMATS.md. Standard library only; needs only this folder.

    python check.py 1        one task (1 to 5)
    python check.py all      every task

Prints PASS or FAIL with the reasons. Uses a changed copy of the sample too, so an answer written into the code does not pass.
"""
import copy
import http.client
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
STYLES = ("rushdown", "grappler", "long_range", "all_round")
bad = []


def need(ok, text):
    if not ok:
        bad.append(text)
    return ok


def load(*p):
    with open(os.path.join(HERE, *p), encoding="utf-8") as f:
        return json.load(f)


def write(path, x):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(x, f)


def run(*args, cwd=HERE):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([sys.executable] + list(args), cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, env=env)


def exists(name):
    return need(os.path.exists(os.path.join(HERE, name)), name + " is not there")


def module(name):
    sys.path.insert(0, HERE)
    sys.dont_write_bytecode = True
    return __import__(name)


def compare(got, want, what):
    """clips.json against the expected one, with readable differences"""
    if not need(isinstance(got, dict) and got.get("format") == 1 and isinstance(got.get("clips"), list), what + ": not {\"format\": 1, \"clips\": [...]}"):
        return
    g, w = [c.get("id") for c in got["clips"]], [c["id"] for c in want["clips"]]
    if not need(g == w, "%s: clips or their order differ\n      wanted %s\n      got    %s" % (what, w, g)):
        return
    for a, b in zip(got["clips"], want["clips"]):
        for k in b:
            need(k in a and a[k] == b[k] and type(a[k]) is type(b[k]), "%s: %s, %s: wanted %r, got %r" % (what, b["id"], k, b[k], a.get(k, "nothing")))


def t1():
    if not exists("clip_index.py"):
        return
    tool, want = os.path.join(HERE, "clip_index.py"), load("sample", "clips.json")
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "out.json")
        r = run(tool, "sample/source.json", "-o", out)
        if not need(r.returncode == 0 and os.path.exists(out), "the sample does not run: " + (r.stderr or r.stdout)[-400:]):
            return
        compare(json.load(open(out, encoding="utf-8")), want, "sample")
        need("%d clips" % len(want["clips"]) in r.stdout, "the last line does not name the number of clips")
        # other names, numbers and order than the sample
        src, spec = load("sample", "source.json"), load("sample", "spec.json")
        src.update(character="other", health=None, spec="spec2.json")
        spec["states"]["Jab"]["hits"][0]["active"] = [31, 33]
        spec["states"]["Elbow"]["hits"][0]["segments"][0]["bone"] = "Spine1"
        del spec["states"]["Elbow"]["reaction"]
        write(os.path.join(d, "s2.json"), src)
        write(os.path.join(d, "spec2.json"), spec)
        w2 = copy.deepcopy(want)
        for c in w2["clips"]:
            c.update(id=c["id"].replace("testa/", "other/"), picture=c["picture"].replace("testa/", "other/"), character="other", damage_percent=None)
            if c["id"] == "other/Jab":
                c.update(hit_frame=31, hit_end=33)
            if c["id"] == "other/Elbow":
                c.update(limb="body", reaction=None)
        w2["clips"].sort(key=lambda c: (c["hit_frame"], c["id"]))
        r = run(tool, "s2.json", "-o", "o2.json", cwd=d)
        if need(r.returncode == 0 and os.path.exists(os.path.join(d, "o2.json")), "changed sample does not run: " + r.stderr[-400:]):
            compare(json.load(open(os.path.join(d, "o2.json"), encoding="utf-8")), w2, "changed sample")
        for args, what in ((["s2.json", "s2.json"], "the same source twice"), (["none.json"], "missing file")):
            r = run(tool, *args, "-o", "o3.json", cwd=d)
            need(r.returncode == 1 and not os.path.exists(os.path.join(d, "o3.json")), what + ": must end with code 1 and write nothing")
            need("Traceback" not in r.stderr, what + ": shows a traceback instead of a message")
    text = open(tool, encoding="utf-8").read().lower()
    need(not re.search(r"paul|tekken|testa|sample_game", text), "the code names a certain game or fighter")


def t2():
    if not exists("suggest.py"):
        return
    suggest, clips, slots = module("suggest").suggest, load("sample", "clips.json")["clips"], load("slots.json")
    want = load("sample", "suggestions.json")
    for s in STYLES:
        got = suggest(copy.deepcopy(clips), copy.deepcopy(slots), s)
        for x in slots["slots"]:
            need(isinstance(got, dict) and got.get(x["id"]) == want[s][x["id"]], "%s, %s: wanted %s, got %s" % (s, x["id"], want[s][x["id"]], got.get(x["id"], "nothing") if isinstance(got, dict) else got))
    base = dict(clips[0], follow_up=False, limb="arm")
    mini = {"format": 1, "style_shift": {"all_round": 0}, "slots": [{"id": i, "target_frame": 10, "must": {"limb": ["arm"]}, "warn": {}} for i in ("a", "b", "c")]}
    make = lambda i, f, d, **k: dict(base, id=i, hit_frame=f, damage=d, **k)
    pool = [make("z", 11, 5), make("y", 9, 5), make("x", 9, None), make("w", 9, 5), make("v", 10, 1, follow_up=True), make("u", 10, 1, limb="leg")]
    need(suggest(pool, mini, "all_round") == {"a": ["w", "z", "x"], "b": ["y", "z", "x"], "c": ["z", "w", "x"]}, "small case with equal clips: order, null damage or the rule for near-equal clips is wrong")
    low = copy.deepcopy(mini)
    low["slots"][0]["prefer_damage"] = "low"
    need(suggest(pool, low, "all_round")["a"] == ["x", "w", "z"], "prefer_damage low: the lower damage must come first")
    need(suggest(pool[:1], mini, "all_round") == {"a": ["z"], "b": [], "c": []}, "one clip for three slots: only the first may get it")
    try:
        suggest(clips, slots, "nonsense")
        need(False, "unknown style: no ValueError")
    except ValueError:
        pass
    r = run("suggest.py", "sample/clips.json", "rushdown")
    try:
        need(json.loads(r.stdout) == want["rushdown"], "as a command: other result")
    except ValueError:
        need(False, "as a command: prints no JSON: " + (r.stdout + r.stderr)[-300:])
    r = run("suggest.py", "sample/clips.json", "nonsense")
    need(r.returncode == 1 and "Traceback" not in r.stderr, "as a command with an unknown style: needs a message and code 1")


def t3():
    if not exists("tune.py"):
        return
    m = module("tune")
    slot = {"id": "s", "label": "S", "warn": {"hit_frame_min": 12, "damage_percent_max": 14}}
    clip = {"id": "c", "hit_frame": 12, "damage_percent": 14.0}
    for tune, n, words in (({}, 0, ()), ({"hit_frame": 8}, 1, ("8", "12")), ({"damage_percent": 20.5}, 1, ("20.5", "14")), ({"hit_frame": 11, "damage_percent": 15}, 2, ()), ({"hit_frame": 12}, 0, ()), ({"reach": 1.5}, 0, ())):
        w = m.warnings(slot, clip, tune)
        need(isinstance(w, list) and len(w) == n and all(any(x in t for t in w) for x in words), "warnings for %s: wanted %d naming %s, got %r" % (tune, n, words, w))
    need(m.warnings(slot, dict(clip, hit_frame=8, damage_percent=None), {}) != [], "the clip's own value is not checked")
    need(m.warnings(slot, dict(clip, damage_percent=None), {}) == [], "a null value must not warn")
    need(m.warnings(dict(slot, warn={}), dict(clip, hit_frame=1), {}) == [], "a slot without limits must not warn")
    clips, slots = load("sample", "clips.json")["clips"], load("slots.json")
    good = {"format": 1, "name": "mia_2", "style": "rushdown", "weight": "light", "picks": {"stand_lp": {"clip": "testa/Jab", "suggested": True, "tune": {"hit_frame": 9, "reach": 1.2, "on_block": -3, "damage_percent": 4.5}}, "super": None}}
    need(m.problems(good, clips, slots) == [], "a valid prototype is refused: %r" % m.problems(good, clips, slots))

    def broken(what, **k):
        try:
            r = m.problems(dict(good, **k), clips, slots)
            need(isinstance(r, list) and r and all(isinstance(x, str) for x in r), "not noticed: " + what)
        except Exception as e:
            need(False, "%s: raises %r" % (what, e))
    pick = good["picks"]["stand_lp"]
    for n in ("", "Mia", "2mia", "../x", "a b", "a" * 41, "mia\n", None, 5):
        broken("name %r" % n, name=n)
    broken("style", style="fast")
    broken("weight", weight=None)
    broken("picks is a list", picks=[])
    broken("unknown slot", picks={"nose": pick})
    broken("pick is a text", picks={"stand_lp": "testa/Jab"})
    broken("unknown clip", picks={"stand_lp": dict(pick, clip="testa/None")})
    broken("clip is a list", picks={"stand_lp": dict(pick, clip=[1])})
    broken("suggested is no true/false", picks={"stand_lp": dict(pick, suggested="yes")})
    for t in ({"speed": 1}, {"hit_frame": 0}, {"hit_frame": 121}, {"hit_frame": 9.5}, {"hit_frame": True}, {"damage_percent": 101}, {"damage_percent": "5"}, {"reach": 0.4}, {"on_block": -41}, {"on_block": 21}, [1]):
        broken("tune %r" % (t,), picks={"stand_lp": dict(pick, tune=t)})
    for x in ([], 3, None, {}, "text"):
        try:
            need(m.problems(x, clips, slots), "not noticed: the whole file is %r" % (x,))
        except Exception as e:
            need(False, "whole file %r: raises %r" % (x, e))


def t4():
    if not all([exists("picker_server.py"), exists("suggest.py"), exists("tune.py")]):
        return
    page, made = os.path.join(HERE, "picker.html"), False
    if not os.path.exists(page):                                    # task 5 comes later
        made = True
        with open(page, "w", encoding="utf-8") as f:
            f.write("<!DOCTYPE html><title>stand-in</title>")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    d = tempfile.TemporaryDirectory()
    work = os.path.join(d.name, "work")
    os.makedirs(os.path.join(work, "pictures", "testa"))
    write(os.path.join(work, "clips.json"), load("sample", "clips.json"))
    for p, b in ((("pictures", "testa", "Jab.webp"), b"RIFFpicture"), (("secret.webp",), b"SECRET")):
        with open(os.path.join(work, *p), "wb") as f:
            f.write(b)
    log = open(os.path.join(d.name, "log.txt"), "w+", encoding="utf-8")
    proc = subprocess.Popen([sys.executable, os.path.join(HERE, "picker_server.py"), work, str(port)], stdout=log, stderr=log, cwd=d.name)
    home = "127.0.0.1:%d" % port

    def ask(method, path, body=None, host=home, origin="http://" + home):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        try:
            c.putrequest(method, path, skip_host=True)
            c.putheader("Host", host)
            if origin and method == "POST":
                c.putheader("Origin", origin)
            data = body if isinstance(body, bytes) else json.dumps(body).encode() if body is not None else b""
            if method == "POST":
                c.putheader("Content-Length", str(len(data)))
            c.endheaders()
            try:
                c.send(data)
            except OSError:
                pass                                                # refused before the body was read
            r = c.getresponse()
            return r.status, r.read()
        except (OSError, http.client.HTTPException) as e:
            return 0, repr(e).encode()
        finally:
            c.close()

    def js(answer):
        try:
            return json.loads(answer[1])
        except ValueError:
            return {}
    try:
        for _ in range(50):
            if ask("GET", "/")[0]:
                break
            time.sleep(0.1)
        if not need(ask("GET", "/")[0] == 200, "GET / does not answer 200"):
            log.seek(0)
            bad.append("the server says: " + log.read()[-400:])
            return
        x = js(ask("GET", "/api/data?style=rushdown"))
        need(x.get("suggestions") == load("sample", "suggestions.json")["rushdown"], "/api/data: suggestions for rushdown are wrong or missing")
        need(x.get("slots") == load("slots.json") and x.get("clips") == load("sample", "clips.json")["clips"], "/api/data: slots or clips are wrong")
        need("saved" in x and x["saved"] is None, "/api/data without a name: saved must be null")
        need(js(ask("GET", "/api/data")).get("suggestions") == load("sample", "suggestions.json")["all_round"], "/api/data without a style is not all_round")
        need(ask("GET", "/pictures/testa/Jab.webp") == (200, b"RIFFpicture"), "a picture does not arrive")
        for p in ("/pictures/../secret.webp", "/pictures/%2e%2e/secret.webp", "/pictures/..%5csecret.webp", "/pictures/testa/None.webp", "/clips.json", "/nothing"):
            a = ask("GET", p)
            need(a[0] in (400, 403, 404) and b"SECRET" not in a[1], "GET %s: must be refused, got %d" % (p, a[0]))
        for p in ("/api/data?style=nonsense", "/api/data?name=..%2Fx"):
            need(ask("GET", p)[0] == 400, "GET %s: must be 400" % p)
        need(ask("GET", "/api/data", host="evil.example")[0] == 403, "a foreign Host is not refused")
        good = {"format": 1, "name": "mia", "style": "rushdown", "weight": "light", "picks": {"stand_lp": {"clip": "testa/Jab", "suggested": True, "tune": {}}}}
        for o in ("http://evil.example", None, "null"):
            need(ask("POST", "/api/save", good, origin=o)[0] == 403, "save with Origin %s is not refused" % o)
        need(not os.path.exists(os.path.join(work, "mia")), "a refused save wrote something")
        a = ask("POST", "/api/save", good)
        need(a[0] == 200 and "saved" in js(a), "a good prototype is not saved: %d %r" % (a[0], a[1][:200]))
        f = os.path.join(work, "mia", "prototype.json")
        if need(os.path.exists(f), "mia/prototype.json is not in the work folder"):
            need(json.load(open(f, encoding="utf-8")) == good, "the saved file differs from what was sent")
            need(os.listdir(os.path.dirname(f)) == ["prototype.json"], "leftover files next to prototype.json")
        need(js(ask("GET", "/api/data?name=mia")).get("saved") == good, "a saved prototype does not come back")
        a = ask("POST", "/api/save", dict(good, name="../out"))
        need(a[0] == 400 and js(a).get("problems") and not os.path.exists(os.path.join(d.name, "out")), "name ../out: must be 400 with problems")
        for b in (b"{broken", b"[]", b"\xff\xfe"):
            need(ask("POST", "/api/save", b)[0] == 400, "body %r: must be 400" % b)
        need(ask("POST", "/api/save", b"x" * 1100000)[0] in (413, 0), "a body over 1 MB is not refused")
        a = ask("POST", "/api/warn", {"slot": "launcher", "clip": "testa/Rise", "tune": {"hit_frame": 5}})
        need(a[0] == 200 and len(js(a).get("warnings", [])) == 1, "/api/warn: wanted one warning, got %d %r" % (a[0], a[1][:200]))
        for b in ({"slot": "nose", "clip": "testa/Rise", "tune": {}}, {"slot": "launcher", "clip": "none", "tune": {}}, {}, []):
            need(ask("POST", "/api/warn", b)[0] == 400, "/api/warn with %s: must be 400" % b)
        need(ask("GET", "/")[0] == 200, "the server no longer answers after the bad requests")
    finally:
        proc.kill()
        proc.wait()
        log.close()
        d.cleanup()
        if made:
            os.remove(page)


def t5():
    if not exists("picker.html"):
        return
    h = open(os.path.join(HERE, "picker.html"), encoding="utf-8").read()
    for i in ("name", "style", "weight", "trial", "save"):
        need(re.search(r"""\bid=["']?%s\b""" % i, h), "no element with id=\"%s\"" % i)
    for a, b in (("data-slot", "dataset.slot"), ("data-clip", "dataset.clip")):
        need(a in h or b in h, "no " + a)
    for a in ("/api/data", "/api/warn", "/api/save"):
        need(a in h, "never asks " + a)
    need("confirm('Load saved picks for ' + name" in h, "no confirmation before replacing current picks")
    need("statusLine.textContent = 'Loaded ' + name" in h, "accepting the load does not report Loaded status")
    need("checkedName = name" in h, "loaded name is not marked as checked")
    need(not re.search(r"(?:https?:)?//(?!127\.0\.0\.1|localhost|www\.w3\.org)[a-z0-9-]+\.[a-z]{2,}", h), "names an address outside the server")
    need(not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", h), "uses innerHTML or the like: use textContent")
    need("beforeunload" in h, "no question when leaving with unsaved changes")
    print("  This looks at the text of the page only. The list at the end of tasks/5_page.md has to be done by a person.")


def main(a):
    tasks = {"1": t1, "2": t2, "3": t3, "4": t4, "5": t5}
    pick = list(tasks) if a == ["all"] else a
    if not pick or any(x not in tasks for x in pick):
        print(__doc__)
        return 2
    failed = False
    for n in pick:
        bad.clear()
        try:
            tasks[n]()
        except Exception as e:                                      # the tested program broke in an unexpected way
            bad.append("stopped with %s: %s" % (type(e).__name__, e))
        print("Task %s: %s" % (n, "FAIL" if bad else "PASS"))
        for b in bad[:12]:
            print("  - " + b)
        if len(bad) > 12:
            print("  ... and %d more" % (len(bad) - 12))
        failed = failed or bool(bad)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
