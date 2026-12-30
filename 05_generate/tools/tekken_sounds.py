"""Tekken 8's own hit, block, counter, grab, fall and wall sounds.

  python tekken_sounds.py "<FModel Output>/Exports/Polaris/Content/Sound/BattleCom"     once: writes 05_generate/audio/paul/tk_*.wav and bank.json

The export: FModel, Load, folder Polaris/Content/Sound/BattleCom, right click, Export Folder, Audio.
rebuild_paul.py calls apply() at the end; without the files the engine's standard sounds stay.
The game builds one hit from layers (the blow, a low part, a sub bass); they are mixed here to one mono file. The files' names give the strengths
(WK, MD, SG, LT = weak to strongest). Which strength a move has is not in the exported files: the limits by damage in STRENGTH are ours."""
import glob
import json
import os
import re
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "..", "audio", "paul")
RATE = 48000
# new name: (longest length in seconds, [(file, part of the mix)])
MIX = {
    "tk_punch_1": (0.6, [("pch_03_WK_PCH_NEW_Y03FX_cs_Polaris_Re_01", 1), ("RES_BANK_PCH_WK02_Lo", 1)]),
    "tk_punch_2": (0.7, [("pch_MD_PCH_Y02_FX_cs_Polaris_Re_01", 1), ("RES_BANK_PCH_MD01_Lo", 1)]),
    "tk_punch_3": (0.9, [("pch_SG_PCH_Y03FX_cs_Polaris_Re_01", 1), ("RES_BANK_PCH_SG01_Lo", 1), ("RES_BANK_PCH_SG01_LFE", 0.5)]),
    "tk_punch_4": (1.2, [("PCH_LT01_04", 1), ("RES_BANK_PCH_LT01_Lo", 1), ("RES_BANK_PCH_LT01_LFE", 0.5)]),
    "tk_kick_1": (0.7, [("kck_WK_KCK_Y05_t6_cs_Polaris_Re_02", 1), ("RES_BANK_KCK_WK01_Lo", 1)]),
    "tk_kick_2": (0.9, [("kck_SG_KCK_Y07_t6_cs_Polaris_Re_02", 1), ("RES_BANK_KCK_SG01_Lo", 1)]),
    "tk_kick_3": (1.2, [("kck_LT_KCK_Y08_t6_cs_Polaris_Re_02", 1), ("RES_BANK_KCK_LT01_Lo", 1), ("RES_BANK_KCK_LT01_LFE", 0.5)]),
    "tk_guard_1": (0.7, [("GUARD_Y09_Polaris_Re_01", 1)]),
    "tk_guard_2": (0.7, [("GUARD_Y09_3_d", 1)]),
    "tk_counter": (1.5, [("SE_Critical_Counter_Hit", 1)]),
    "tk_grab": (0.6, [("SE_Nage_Grab", 1)]),
    "tk_fall": (0.9, [("DOWN_cs", 1)]),
    "tk_wall": (1.5, [("SE_Wall_Hit", 1)]),
}
STRENGTH = {"punch": (6, 10, 16), "kick": (8, 15)}            # highest damage (in the project's numbers) of each strength but the last
LOUD = 12500                                                  # mean of the loudest fifth, like the engine's strike sounds
STANDARD = r'\["reel:strike_1", ?"reel:strike_2", ?"reel:strike_3"\]'


def read(path):
    with wave.open(path) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float).reshape(-1, w.getnchannels()).mean(1)
        rate = w.getframerate()
    return np.interp(np.arange(0, len(a) / rate, 1 / RATE), np.arange(len(a)) / rate, a)


def make(folder):
    files = {os.path.basename(f).replace(" (SFX).wav", ""): f for f in glob.glob(os.path.join(folder, "**", "*.wav"), recursive=True)}
    path = os.path.join(AUDIO, "bank.json")
    bank = json.load(open(path, encoding="utf-8"))
    for name, (longest, parts) in MIX.items():
        lost = [p for p, _ in parts if p not in files]
        if lost:
            raise SystemExit("ERROR: not in the export: " + ", ".join(lost))
        out = np.zeros(int(RATE * longest))
        for p, part in parts:
            a = read(files[p])[:len(out)]
            out[:len(a)] += a * part
        out *= np.minimum(1, np.arange(len(out))[::-1] / (0.15 * RATE))                    # no click at the end
        first = np.sort(np.abs(out[:int(0.4 * RATE)]))[::-1]
        out *= LOUD / first[:len(first) // 5].mean()
        out = np.tanh(out / 30000) * 30000                                                 # peaks rounded instead of cut
        with wave.open(os.path.join(AUDIO, name + ".wav"), "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE)
            w.writeframes(out.astype("<i2").tobytes())
        bank["sounds"][name] = {"wav": name + ".wav", "gain": 1.0, "pitch": 1}
    json.dump(bank, open(path, "w", encoding="utf-8"), indent=1)
    print("%d sounds written to %s" % (len(MIX), os.path.normpath(AUDIO)))


def apply(out):
    if not os.path.exists(os.path.join(out, "audio", "paul", "tk_punch_1.wav")):
        return 0
    rules = json.load(open(os.path.join(out, "internal", "rules", "05-colliders.ferules"), encoding="utf-8"))["data"]["colliders"]
    bone = {c["name"]: c.get("end_bone") or c.get("bone") or "" for c in rules}
    count = 0
    for f in glob.glob(os.path.join(out, "**", "*.festate"), recursive=True):
        old = open(f, encoding="utf-8").read()
        t = old
        name = os.path.basename(f)
        dmg = re.search(r"(?m)^damage = (\d+)", t)
        boxes = re.search(r"(?m)^hitboxes = (\[.*?\])", t)
        kind = "kick" if boxes and re.search("Leg|Foot|Toe", bone.get(json.loads(boxes[1])[0], "")) else "punch"
        n = 1 + sum(int(dmg[1]) > x for x in STRENGTH[kind]) if dmg else 1
        sound = "tk_grab" if re.search(r"(?m)^throw = ", t) else "tk_%s_%d" % (kind, n)
        t = re.sub(r"(?m)^hit_sound = " + STANDARD, 'hit_sound = ["paul:%s"]' % sound, t)
        t = re.sub(r'(?m)^guard_sound = \["reel:guard_1", ?"reel:guard_2"\]', 'guard_sound = ["paul:tk_guard_1","paul:tk_guard_2"]', t)
        t = re.sub(r"(?m)^counter_sound = reel:accent", "counter_sound = paul:tk_counter", t)
        t = t.replace("sound = reel:strike_2", "sound = paul:tk_punch_2").replace("sound = reel:strike_3", "sound = paul:tk_punch_3").replace("sound = reel:guard_1", "sound = paul:tk_guard_1")
        t = t.replace("sound = ground:fall", "sound = paul:%s" % ("tk_wall" if name.startswith(("tk_wall_splat", "wall_bounce")) else "tk_fall"))
        if t != old:
            open(f, "w", encoding="utf-8", newline="\n").write(t)
            count += 1
    return count


if __name__ == "__main__":
    make(sys.argv[1])
