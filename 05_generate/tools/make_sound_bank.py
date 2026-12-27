"""List a folder of WAV files for the engine.  python make_sound_bank.py <folder with .wav files>

Writes bank.json next to them (name -> file, volume 1, pitch 1). Volumes and pitches already in an older bank.json are kept.
The engine wants 16-bit PCM WAV; other files are named and left out.
"""
import json
import os
import sys
import wave


def main(folder):
    path = os.path.join(folder, "bank.json")
    old = json.load(open(path, encoding="utf-8"))["sounds"] if os.path.exists(path) else {}
    sounds, bad = {}, []
    for f in sorted(os.listdir(folder)):
        if not f.lower().endswith(".wav"):
            continue
        try:
            with wave.open(os.path.join(folder, f)) as w:
                if w.getsampwidth() != 2:
                    raise wave.Error("%d-bit" % (8 * w.getsampwidth()))
        except (wave.Error, EOFError) as e:
            bad.append("%s (%s)" % (f, e))
            continue
        sounds[f[:-4]] = old.get(f[:-4], {"wav": f, "gain": 1.0, "pitch": 1})
    json.dump({"sounds": sounds}, open(path, "w", encoding="utf-8"), indent=1)
    print("%d sounds listed in %s" % (len(sounds), path))
    if bad:
        print("not 16-bit PCM, left out:\n  " + "\n  ".join(bad))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
