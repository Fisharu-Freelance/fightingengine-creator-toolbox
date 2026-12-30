"""Your own title screen, logo, fonts, colours, menus and fight bars, without programming (_shared/ui_customisation.md).

    pipeline ui new NAME          makes the folder ui/NAME with a settings file, empty folders and the originals to look at
    pipeline ui check NAME        says in plain words what is wrong with your files
    pipeline ui build NAME        makes a complete theme in ui/NAME/build and lets the engine's own checker test it
    pipeline ui preview NAME PACK takes a picture of the title screen with your theme (PACK = folder of an exported match pack)
    pipeline ui install NAME      copies the finished theme into the engine's Screenpacks folder, next to Default
    pipeline ui remove NAME       takes it out again; the engine's own theme is never touched

A file you leave out stays as it is in the engine's theme, so one logo is enough to start. What you make belongs to you; ui/ is not part of the public repository.
Needs the Python that comes with FightingEngine (it has Pillow). By hand: the section "By hand" of _shared/ui_customisation.md.
"""
import configparser
import difflib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import wave

PIPE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FE = os.environ.get("FE_DIR") or os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "FightingEngine", "0.1.0")
DEFAULT = os.path.join(FE, "Screenpacks", "Default")
CHECKER = os.path.join(FE, "Runtime", "bin", "check_screen_pack.exe")
PLAYER = os.path.join(FE, "Runtime", "Player", "fightingengine_sokol.exe")
MARK = "made-by-ui_theme.txt"
W, H = 1280, 720

# your file: (file in the theme, what it is). Same shape as the original, any size.
PICTURES = {
    "menus/panel.png": ("menu-panel.png", "strip behind titles and menus, repeats sideways"),
    "menus/band.png": ("menu-band.png", "moving strip on top of the panel, repeats sideways"),
    "menus/cell.png": ("menu-cell.png", "one square of the character select"),
    "menus/p1_cursor.png": ("menu-p1-on.png", "player 1's frame"), "menus/p1_done.png": ("menu-p1-done.png", "player 1 has chosen"),
    "menus/p2_cursor.png": ("menu-p2-on.png", "player 2's frame"), "menus/p2_done.png": ("menu-p2-done.png", "player 2 has chosen"),
    "menus/vs.png": ("menu-vs.png", "the VS sign"),
    "fight/health.png": ("health.png", "health, stretched over the bar"), "fight/lost.png": ("lost.png", "health just lost"), "fight/empty.png": ("empty.png", "empty bar"),
    "fight/gauge.png": ("gauge-empty.png", "empty gauge"), "fight/gauge_fill.png": ("gauge-fill.png", "full gauge; the fighter's own colour is multiplied with it, so white or grey shows it best"),
    "fight/win_on.png": ("win-on.png", "round won"), "fight/win_off.png": ("win-off.png", "round not won"),
    "fight/counter.png": ("callout-counter.png", "COUNTER sign"), "fight/punish.png": ("callout-punish.png", "PUNISH sign"),
    "banners/ready.png": ("ready.png", ""), "banners/fight.png": ("fight.png", ""), "banners/ko.png": ("ko.png", ""), "banners/double_ko.png": ("double-ko.png", ""),
    "banners/time_up.png": ("time-up.png", ""), "banners/ring_out.png": ("ring-out.png", ""), "banners/perfect.png": ("perfect.png", "")}
FREE = {"title/background.png": "picture behind all menus, best 1280 x 720 or larger, 16:9", "title/logo.png": "your logo with a transparent background, any size"}
SOUNDS = {"sounds/move.wav": "move", "sounds/confirm.wav": "confirm", "sounds/back.wav": "back"}
FONTS = {"fonts/main.ttf": None, "fonts/menu.ttf": ("heading", "text", "small", "command", "command_small", "tile", "menu", "hud_arcade_menu", "hud_arcade_small", "address"),
         "fonts/fight.ttf": ("display", "banner", "clock", "number", "plate", "hud_arcade_clock", "hud_arcade_plate", "hud_arcade_number")}
INI = """; Settings of your theme. Lines that start with ; are explanations. Remove a value to keep the engine's own.
[theme]
name = %s
author =
; for example: CC0, CC-BY 4.0, all rights reserved. It is written into the theme.
license =

[title]
; the largest box the logo may fill, and its middle, on a screen of 1280 x 720. The menu starts at 420.
logo_box = 760, 300
logo_middle = 640, 235
; yes = the engine's name stays at the top of the title screen
show_engine_name = no

[colours]
; red, green, blue from 0 to 255
;text = 255, 255, 255
;selected = 255, 240, 25
;p1 = 255, 240, 25
;p2 = 255, 92, 77
;panel = 41, 41, 56
"""


def folder(name):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", name):
        raise SystemExit("use letters, digits, - and _ for the name of the theme")
    return os.path.join(PIPE, "ui", name)


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write(path, data):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)


def settings(d):
    c = configparser.ConfigParser()
    c.read(os.path.join(d, "theme.ini"), encoding="utf-8-sig")
    return c


def numbers(text, n):
    v = [float(x) for x in re.split(r"[,\s]+", text.strip())]
    if len(v) != n:
        raise ValueError
    return v


def family(path):
    """The name a font gives itself (table `name`, entry 1): the engine asks for the font by it."""
    b = open(path, "rb").read()
    if b[:4] not in (b"\0\1\0\0", b"true"):
        raise ValueError("not a TrueType font (.ttf)")
    for i in range(struct.unpack_from(">H", b, 4)[0]):
        tag, _, at, _ = struct.unpack_from(">4s3I", b, 12 + 16 * i)
        if tag == b"name":
            _, n, texts = struct.unpack_from(">3H", b, at)
            for k in range(n):
                platform, _, _, what, size, off = struct.unpack_from(">6H", b, at + 6 + 12 * k)
                if what == 1:
                    raw = b[at + texts + off:at + texts + off + size]
                    return raw.decode("utf-16-be" if platform in (0, 3) else "latin-1")
    raise ValueError("this font has no name inside")


def new(name):
    d = folder(name)
    if os.path.exists(d):
        raise SystemExit("ui/%s exists already" % name)
    from PIL import Image
    known = {**{k: v[0] for k, v in PICTURES.items()}, "title/background.png": "sky.png"}
    sheet = ["# Your files", "", "Put a file with one of these names into its folder. What you leave out stays as it is. The originals are in `originals/`.", "",
             "Pictures are PNG files; transparent where nothing should be seen. Twice or four times the original size is good, as long as the shape stays the same.", "",
             "| File | Original | What it is |", "|---|---|---|"]
    for k in [*FREE, *PICTURES, *SOUNDS, *FONTS]:
        os.makedirs(os.path.join(d, os.path.dirname(k)), exist_ok=True)
        size = ""
        if k in known:
            to = os.path.join(d, "originals", k)
            os.makedirs(os.path.dirname(to), exist_ok=True)
            shutil.copy2(os.path.join(DEFAULT, known[k]), to)
            size = "%d x %d" % Image.open(to).size if k in PICTURES else "moving sky"
        what = FREE.get(k) or (PICTURES[k][1] if k in PICTURES else "menu sound, WAV, 16 bit" if k in SOUNDS else
                               {"fonts/main.ttf": "font for everything", "fonts/menu.ttf": "only the menus", "fonts/fight.ttf": "only the fight: names, clock, numbers"}[k])
        sheet.append("| `%s` | %s | %s |" % (k, size or "-", what or "sign in the middle of the screen"))
    sheet += ["", "Then: `.\\pipeline ui check %s`, `.\\pipeline ui build %s`." % (name, name)]
    open(os.path.join(d, "FILES.md"), "w", encoding="utf-8", newline="\n").write("\n".join(sheet) + "\n")
    open(os.path.join(d, "theme.ini"), "w", encoding="utf-8", newline="\n").write(INI % name)
    print("made ui/%s. Put your pictures in; FILES.md there lists the names and sizes. Then: .\\pipeline ui check %s" % (name, name))
    return 0


def check(name, quiet=False):
    """-> number of mistakes"""
    from PIL import Image
    d = folder(name)
    if not os.path.exists(os.path.join(d, "theme.ini")):
        raise SystemExit("ui/%s has no theme.ini. Start with: .\\pipeline ui new %s" % (name, name))
    bad, note, known, found = [], [], {**FREE, **PICTURES, **SOUNDS, **FONTS}, 0
    for b, dirs, files in os.walk(d):
        dirs[:] = [x for x in dirs if not (b == d and x in ("originals", "build", "preview"))]
        for f in files:
            k = os.path.relpath(os.path.join(b, f), d).replace("\\", "/")
            if k in ("theme.ini", "FILES.md"):
                continue
            path = os.path.join(b, f)
            if k not in known:
                near = difflib.get_close_matches(k.lower(), known, 1, 0.5)
                bad.append("%s: this name is not used.%s" % (k, " Did you mean %s?" % near[0] if near else " FILES.md lists the names."))
                continue
            found += 1
            try:
                if k.endswith(".png"):
                    im = Image.open(path)
                    im.load()
                    if im.format != "PNG":
                        bad.append("%s is really a %s file. Save it as PNG." % (k, im.format))
                    clear = im.mode in ("RGBA", "LA", "PA") and im.convert("RGBA").getextrema()[3][0] < 255 or "transparency" in im.info
                    if k == "title/logo.png" and not clear:
                        note.append("%s has no transparent parts, so it will be a rectangle." % k)
                    if k == "title/background.png" and (im.width < W or abs(im.width / im.height - W / H) > 0.02):
                        note.append("%s is %d x %d. Best is 1280 x 720 or larger with the same shape; it will be stretched." % (k, *im.size))
                    if max(im.size) > 4096:
                        bad.append("%s is %d x %d. Keep both sides at 4096 or less." % (k, *im.size))
                    if k in PICTURES:
                        o = Image.open(os.path.join(DEFAULT, PICTURES[k][0])).size
                        if abs(im.width / im.height / (o[0] / o[1]) - 1) > 0.05:
                            note.append("%s is %d x %d; the original's shape is %d x %d. It will be stretched." % (k, *im.size, *o))
                elif k.endswith(".wav"):
                    with wave.open(path) as w:
                        if w.getsampwidth() != 2 or w.getnchannels() > 2:
                            bad.append("%s: save it as 16 bit, one or two channels (PCM)." % k)
                elif k.endswith(".ttf"):
                    family(path)
            except (OSError, ValueError, wave.Error, struct.error, IndexError) as e:
                bad.append("%s can't be read: %s" % (k, e))
    try:
        c = settings(d)
        for key, value in (c.items("colours") if c.has_section("colours") else []):
            if key not in read(os.path.join(DEFAULT, "system.json"))["palette"]:
                bad.append("theme.ini: no colour called %s" % key)
            try:
                if value and not all(0 <= x <= 255 for x in numbers(value, 3)):
                    raise ValueError
            except ValueError:
                bad.append("theme.ini: %s needs three numbers from 0 to 255, like 255, 240, 25" % key)
        for key in ("logo_box", "logo_middle"):
            try:
                value = c.get("title", key, fallback="")
                if not value:
                    continue
                pair = numbers(value, 2)
                if not all(map(math.isfinite, pair)):
                    raise ValueError
                if key == "logo_box" and min(pair) <= 0:
                    bad.append("theme.ini: logo_box width and height must be positive")
            except ValueError:
                bad.append("theme.ini: %s needs two finite numbers" % key)
    except configparser.Error as e:
        bad.append("theme.ini: %s" % str(e).replace("\n", " "))
    if not quiet or bad:
        print("%d of your files found." % found)
        for x in bad:
            print("  WRONG  " + x)
        for x in note:
            print("  look   " + x)
        print("Nothing is wrong." if not bad else "%d to correct." % len(bad))
    return len(bad)


def screens(system, use):
    for s in system["screens"].values():
        if isinstance(s.get("elements"), list):
            s["elements"] = use(s["elements"])


def build(name):
    from PIL import Image
    if check(name, True):
        return 1
    d, c = folder(name), settings(folder(name))
    out = os.path.join(d, "build")
    if os.path.exists(out):
        if not os.path.exists(os.path.join(out, MARK)):
            raise SystemExit("%s was not made by this tool; move it away first" % out)
        shutil.rmtree(out)
    shutil.copytree(DEFAULT, out)
    open(os.path.join(out, MARK), "w").write("Made by pipeline ui build. Change the files in the folder above and build again.\n")
    have = lambda k: os.path.exists(os.path.join(d, k))
    system, fight, pack = (read(os.path.join(out, f)) for f in ("system.json", "fight.json", "screenpack.json"))
    title = c.get("theme", "name", fallback="") or name
    system["info"].update(name=title, author=c.get("theme", "author", fallback=""))
    pack["name"] = title
    if c.get("theme", "license", fallback=""):
        pack["license"] = "%s: %s. Rest: %s" % (title, c.get("theme", "license"), pack["license"])
    for k, (to, _) in PICTURES.items():
        if have(k):
            shutil.copy2(os.path.join(d, k), os.path.join(out, to))
            for t in fight["textures"].values():
                if t["file"] == to:
                    t["width"], t["height"] = Image.open(os.path.join(d, k)).size
    for k, key in SOUNDS.items():
        if have(k):
            shutil.copy2(os.path.join(d, k), os.path.join(out, "own-%s.wav" % key))
            system["files"]["sounds"][key] = "own-%s.wav" % key
    for k, roles in FONTS.items():                              # main first, then the two special ones over it
        if have(k):
            to = "fonts/own-" + os.path.basename(k)
            shutil.copy2(os.path.join(d, k), os.path.join(out, to))
            for role, f in system["files"]["fonts"].items():
                if roles is None or role in roles:
                    f.update(family=family(os.path.join(d, k)), file=to)
    if c.has_section("colours"):
        for key, value in c.items("colours"):
            if value:
                system["palette"][key] = [round(x / 255, 4) for x in numbers(value, 3)] + system["palette"][key][3:]
    if have("title/background.png"):
        shutil.copy2(os.path.join(d, "title/background.png"), os.path.join(out, "background.png"))
        one = {"type": "image", "image": "background.png", "x": 0, "y": 0, "width": W, "height": H, "smooth": True}
        screens(system, lambda els: [dict(one) if e.get("image") == "sky.png" else e for e in els if e.get("image") not in ("snow-0.png", "snow-1.png")])
    els = system["screens"]["title"]["elements"]
    if have("title/logo.png"):
        shutil.copy2(os.path.join(d, "title/logo.png"), os.path.join(out, "logo.png"))
        w, h = Image.open(os.path.join(out, "logo.png")).size
        (bw, bh), (mx, my) = (numbers(c.get("title", k, fallback=v) or v, 2) for k, v in (("logo_box", "760, 300"), ("logo_middle", "640, 235")))
        s = min(bw / w, bh / h)
        els.append({"type": "image", "image": "logo.png", "x": round(mx - w * s / 2), "y": round(my - h * s / 2), "width": round(w * s), "height": round(h * s), "smooth": True})
        if c.get("title", "show_engine_name", fallback="no").strip().lower() not in ("yes", "1", "true"):
            els[:] = [e for e in els if e.get("text") != "FIGHTING ENGINE"]
    for f, data in (("system.json", system), ("fight.json", fight), ("screenpack.json", pack)):
        write(os.path.join(out, f), data)
    if os.path.exists(CHECKER):
        r = subprocess.run([CHECKER, out], capture_output=True, text=True, errors="replace")
        print("engine's checker:", (r.stdout + r.stderr).strip()[-600:])
        if r.returncode:
            return 1
    print("built %s\nUse it: editor, File > Export Match Pack... > Screenpack > Change... > %s" % (out, os.path.join(out, "screenpack.json")))
    return 0


SHOTS = {"title": (0, 60)}                       # picture: (times Enter, frames until the photo). Character select stays empty with --ui-key: _shared/handoff/ui_themes.md


def preview(name, pack):
    from PIL import Image
    d, pack = folder(name), os.path.abspath(pack)
    theme = os.path.join(d, "build")
    if not os.path.exists(os.path.join(theme, MARK)):
        raise SystemExit("build it first: .\\pipeline ui build %s" % name)
    if not os.path.exists(os.path.join(pack, "roster.json")):
        raise SystemExit("%s is not an exported match pack (no roster.json)" % pack)
    os.makedirs(os.path.join(d, "preview"), exist_ok=True)
    failed = 0
    for shot, (steps, frames) in SHOTS.items():
        bmp = os.path.join(d, "preview", shot + ".bmp")
        cmd = [PLAYER, "--title", "Preview", "--assets", pack, "--roster", os.path.join(pack, "roster.json"), "--gpu-skin", "--screenpack", theme, "--log", bmp + ".log",
               "--render-size", "1280x720", "--capture-after-frame", str(frames), "--capture-frame", bmp]
        if steps:
            cmd += ["--ui-key", "confirm", "--ui-steps", str(steps)]
        try:
            subprocess.run(cmd, cwd=pack, timeout=240)
        except subprocess.TimeoutExpired:
            pass
        if os.path.exists(bmp):
            Image.open(bmp).convert("RGB").save(bmp[:-3] + "png")
            os.remove(bmp)
            print("picture:", bmp[:-3] + "png")
        else:
            failed = 1
            print("no picture of the %s screen; the reason is in %s.log" % (shot, bmp))
    return failed


def installed(name):
    return os.path.join(FE, "Screenpacks", name)


def install(name):
    theme, to = os.path.join(folder(name), "build"), installed(name)
    if not os.path.exists(os.path.join(theme, MARK)):
        raise SystemExit("build it first: .\\pipeline ui build %s" % name)
    if name.lower() == "default" or os.path.exists(to) and not os.path.exists(os.path.join(to, MARK)):
        raise SystemExit("%s is not a theme of this tool; choose another name" % to)
    if os.path.exists(to):
        shutil.rmtree(to)
    shutil.copytree(theme, to)
    print("installed in %s. Choose it with Screenpack > Change... when you export a match pack." % to)
    return 0


def remove(name):
    folder(name)
    to = installed(name)
    if not os.path.exists(os.path.join(to, MARK)):
        raise SystemExit("no theme of this tool at " + to)
    shutil.rmtree(to)
    print("removed %s. Your files in ui/%s are still there." % (to, name))
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    jobs = {"new": (new, 1), "check": (lambda n: 1 if check(n) else 0, 1), "build": (build, 1), "preview": (preview, 2), "install": (install, 1), "remove": (remove, 1)}
    if not a or a[0] not in jobs or len(a) != jobs[a[0]][1] + 1:
        print(__doc__)
        sys.exit(2)
    if not os.path.isdir(DEFAULT):
        sys.exit("FightingEngine 0.1.0 not found at %s. Set FE_DIR to its folder." % FE)
    sys.exit(jobs[a[0]][0](*a[1:]))
