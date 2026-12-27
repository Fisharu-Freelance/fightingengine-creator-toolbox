"""Sounds made from what is already there, written into the generated project's audio/paul:
short win quotes without the silence the game's files start with, and a synthesized twinkle for perfect inputs
(a stand-in: the game's own is a common sound and not in Paul's bank)."""
import json
import os
import sys
import wave

import numpy as np

WIN = {"win_short_00": "vo_grf_win_00", "win_short_01": "vo_grf_win_01", "win_short_03": "vo_grf_win_03"}   # 02 and 04 are the long ones
QUIET = 500                                       # of 32767


def save(path, a, rate):
    with wave.open(path, "wb") as w:
        w.setnchannels(a.shape[1])
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(np.clip(a, -32767, 32767).astype("<i2").tobytes())


def trimmed(path):
    with wave.open(path) as w:
        a, rate = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()), w.getframerate()
    loud = np.nonzero(np.abs(a.astype(int)).max(1) > QUIET)[0]
    return a[max(0, loud[0] - rate // 50):loud[-1] + rate // 10], rate


def twinkle(rate=48000, length=0.55):
    t = np.arange(int(rate * length)) / rate
    out = np.zeros_like(t)
    for start, hz, vol in ((0.0, 2637, 1.0), (0.035, 3520, 0.8), (0.07, 4186, 0.7), (0.11, 5274, 0.6)):
        u = np.maximum(t - start, 0)
        out += vol * (t >= start) * np.minimum(u * 400, 1) * np.exp(-u * 11) * (np.sin(2 * np.pi * hz * u) + 0.35 * np.sin(2 * np.pi * hz * 2.76 * u))
    return (out / np.abs(out).max() * 15000)[:, None], rate


def main(folder):
    bank = json.load(open(os.path.join(folder, "bank.json")))
    for new, src in WIN.items():
        save(os.path.join(folder, new + ".wav"), *trimmed(os.path.join(folder, src + ".wav")))
        bank["sounds"][new] = dict(bank["sounds"][src], wav=new + ".wav")
    save(os.path.join(folder, "perfect_twinkle.wav"), *twinkle())
    bank["sounds"]["perfect_twinkle"] = {"wav": "perfect_twinkle.wav", "gain": 1.0, "pitch": 1}
    json.dump(bank, open(os.path.join(folder, "bank.json"), "w"), indent=2)


if __name__ == "__main__":
    main(sys.argv[1])
