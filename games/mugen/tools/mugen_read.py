"""Reads a MUGEN character: commands, states with their hits, animations with hit boxes, sprites and sounds. Only reads the files, runs nothing.

    python mugen_read.py <folder with the .def> [OUTPUT.json]     prints an overview; with OUTPUT also everything as JSON
    python mugen_read.py <folder with the .def> --wav FOLDER      the sounds as 16-bit .wav, s<group>_<number>.wav
Text is CP932 (Japanese) or UTF-8. One tick = 1/60 s. Formats: MUGEN 1.0 documentation (CNS, AIR, CMD) and the headers of SFF v1 / SND.
"""
import glob
import json
import os
import re
import struct
import sys


def text(p):
    b = open(p, "rb").read()
    for enc in ("utf-8-sig", "cp932", "latin-1"):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            pass


def sections(p):
    """[(title, [(key, value)], [plain lines])]; comments cut off"""
    out = []
    for line in text(p).splitlines():
        line = re.sub(r';.*', '', line).strip()
        m = re.match(r"\[(.*)\]$", line)
        if m:
            out.append((m[1].strip(), [], []))
        elif line and out:
            k, eq, v = line.partition("=")
            (out[-1][1].append((k.strip().lower(), v.strip())) if eq and not re.match(r"-?\d", line) else out[-1][2].append(line))
    return out


def animations(p):
    A, cur, sticky = {}, None, {}
    for title, keys, lines in sections(p):
        m = re.match(r"begin action\s+(-?\d+)", title, re.I)
        if not m:
            continue
        cur = A[int(m[1])] = {"frames": [], "ticks": 0, "attack": []}
        every, once, want = {}, {}, None
        rows = [("%s=%s" % kv) for kv in keys]
        raw = [r for r in re.split(r"\r?\n", block(p, title))]
        for r in raw:
            r = re.sub(r";.*", "", r).strip()
            m = re.match(r"clsn([12])(default)?\s*:", r, re.I)
            if m:
                want = (m[1], bool(m[2]))
                (every if want[1] else once)[m[1]] = []
                continue
            m = re.match(r"clsn([12])\[\d+\]\s*=\s*(.*)", r, re.I)
            if m and want:
                (every if want[1] else once)[m[1]].append([int(float(x)) for x in m[2].split(",")[:4]])
                continue
            m = re.match(r"(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(-?\d+)", r)
            if m:
                g, i, x, y, t = map(int, m.groups())
                box = {k: once.get(k, every.get(k, [])) for k in "12"}
                if box["1"]:
                    cur["attack"].append([cur["ticks"] + 1, t, box["1"]])
                cur["frames"].append([g, i, x, y, t])
                cur["ticks"] += max(t, 0)
                once = {}
    return A


BLOCKS = {}


def block(p, title):
    if p not in BLOCKS:
        BLOCKS[p] = {m[1].strip(): m[2] for m in re.finditer(r"(?m)^\s*\[([^\]\n]*)\][^\n]*\n((?:(?!^\s*\[).*\n?)*)", text(p))}
    return BLOCKS[p].get(title, "")


def states(files):
    S, now = {}, None
    for f in files:
        for title, keys, _ in sections(f):
            m = re.match(r"statedef\s+(-?\d+)", title, re.I)
            if m:
                now = S.setdefault(int(m[1]), {"def": dict(keys), "controllers": []})
            elif now is not None and re.match(r"state\b", title, re.I):
                d = {}
                for k, v in keys:
                    d[k] = d[k] + " ;; " + v if k in d else v
                now["controllers"].append(dict(d, _title=title))
    return S


def sprites(p):
    b = open(p, "rb").read()
    if b[:11] != b"ElecbyteSpr" or b[15] != 1:
        return {"version": b[15] if b[:11] == b"ElecbyteSpr" else "unknown"}
    groups, images, at = *struct.unpack_from("<II", b, 16), struct.unpack_from("<I", b, 24)[0]
    out = []
    while at and at < len(b) and len(out) < images:
        nxt, size, x, y, g, i, link, same = struct.unpack_from("<IIhhHHHB", b, at)
        out.append([g, i, x, y, at + 32, size, link])
        at = nxt
    return {"version": 1, "groups": groups, "images": out}


def sounds(p):
    b = open(p, "rb").read()
    n, at = struct.unpack_from("<II", b, 16)
    out = []
    while at and at < len(b) and len(out) < n:
        nxt, size, g, i = struct.unpack_from("<IIII", b, at)
        out.append([g, i, at + 16, size])
        at = nxt
    return out


def wavs(p, to):
    """The sounds as 16-bit .wav, the only kind the engine takes."""
    import io
    import wave
    b = open(p, "rb").read()
    os.makedirs(to, exist_ok=True)
    for g, i, at, size in sounds(p):
        with wave.open(io.BytesIO(b[at:at + size])) as w:
            data, kind = w.readframes(w.getnframes()), w.getparams()
        if kind.sampwidth == 1:
            data = b"".join(struct.pack("<h", (x - 128) * 256) for x in data)
        with wave.open(os.path.join(to, "s%d_%d.wav" % (g, i)), "wb") as w:
            w.setnchannels(kind.nchannels), w.setsampwidth(2), w.setframerate(kind.framerate)
            w.writeframes(data)
        print("s%d_%d  %.2f s" % (g, i, kind.nframes / kind.framerate))


def read(folder):
    d = next(p for p in sorted(glob.glob(os.path.join(folder, "*.def"))) if re.search(r"(?im)^\s*cmd\s*=", text(p)))
    k = {a: v.strip('"') for _, keys, _ in sections(d) for a, v in keys}
    here = lambda n: os.path.join(folder, k[n])
    cns = []
    for n in ["cns"] + sorted(x for x in k if re.match(r"st\d*$", x)):
        if os.path.exists(here(n)) and here(n) not in cns:
            cns.append(here(n))
    data = {t.lower(): dict(keys) for t, keys, _ in sections(cns[0]) if t.lower() in ("data", "size", "velocity", "movement")}
    commands = [dict(keys) for t, keys, _ in sections(here("cmd")) if t.lower() == "command"]
    return {"name": k.get("name"), "author": k.get("author"), "date": k.get("versiondate"), "data": data, "commands": commands, "entry": states([here("cmd")]).get(-1, {}).get("controllers", []),
            "states": states(cns), "animations": animations(here("anim")), "sprites": sprites(here("sprite")), "sounds": sounds(here("sound")) if "sound" in k else []}


def main(args):
    if not args:
        raise SystemExit(__doc__)
    if args[1:2] == ["--wav"]:
        return wavs(next(iter(sorted(glob.glob(os.path.join(args[0], "*.snd"))))), args[2])
    C = read(args[0])
    print("%s by %s, %s | life %s | %d states, %d animations, %s sprites, %d sounds" % (C["name"], C["author"], C["date"], C["data"].get("data", {}).get("life"), len(C["states"]), len(C["animations"]),
          len(C["sprites"].get("images", [])), len(C["sounds"])))
    motion = {}
    for c in C["commands"]:
        motion.setdefault(c.get("name", "").strip('"'), c.get("command"))
    for e in C["entry"]:
        if e.get("type", "").lower() != "changestate" or not re.match(r"\d+$", e.get("value", "")):
            continue
        n = int(e["value"])
        s = C["states"].get(n)
        a = C["animations"].get(int(s["def"]["anim"])) if s and re.match(r"\d+$", s["def"].get("anim", "")) else None
        hits = [c.get("damage", "?") for c in (s or {}).get("controllers", []) if c.get("type", "").lower() in ("hitdef", "projectile")]
        asked = re.findall(r'command\s*=\s*"([^"]+)"', " ".join(v for q, v in e.items() if q.startswith("trigger")), re.I)
        print("%5d %-26s %-34s %s ticks, first hit box %s, damage %s" % (n, e["_title"].split(",", 1)[-1].strip()[:26], " / ".join("%s" % motion.get(q, q) for q in asked[:3])[:34], a and a["ticks"], a and a["attack"] and a["attack"][0][0], hits[:6]))
    if len(args) > 1:
        json.dump(C, open(args[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
