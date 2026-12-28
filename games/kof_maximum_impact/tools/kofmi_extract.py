"""Everything for one fighter in one go: models, textures, clips, move tables, sounds, check pictures, SUMMARY.txt.

  python kofmi_extract.py GAME.iso OUTPUT_FOLDER te
  python kofmi_extract.py GAME.iso OUTPUT_FOLDER te --pieces RULES.json    with moving hair, cap and jacket (kofmi_pieces.py);
                                                                          RULES.json is made if it is not there yet

voice_japanese/ = Japanese, voice/ = English.

A step that fails is written to SUMMARY.txt; the others still run.
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("iso")
    a.add_argument("outdir")
    a.add_argument("code")
    a.add_argument("--pieces", metavar="RULES.json")
    a = a.parse_args()
    if not os.path.isfile(a.iso):
        raise SystemExit("ERROR: disc image not found: " + a.iso)
    os.makedirs(a.outdir, exist_ok=True)
    o = lambda *p: os.path.join(a.outdir, *p)
    steps = [("kofmi_model.py", [a.iso, a.outdir, a.code, "--all-colours"]), ("kofmi_clips.py", [a.iso, o("clips"), a.code]),
             ("kofmi_clips.py", [a.iso, o("clips_poses"), a.code, "--set", "0"]), ("kofmi_moves.py", [a.iso, o("moves"), a.code]),
             ("kofmi_sound.py", [a.iso, o("voice_japanese"), a.code, "--japanese"]), ("kofmi_sound.py", [a.iso, o("voice"), a.code])]
    if a.pieces:
        if not os.path.isfile(a.pieces):
            steps.append(("kofmi_pieces.py", ["rules", a.iso, a.code, a.pieces]))
        steps += [("kofmi_pieces.py", ["model", a.iso, a.outdir, a.code]), ("kofmi_pieces.py", ["clips", a.outdir, a.pieces])]
    steps.append(("kofmi_preview.py", [a.outdir]))
    text, bad = [], 0
    for tool, args in steps:
        print(tool)
        r = subprocess.run([sys.executable, os.path.join(HERE, tool)] + args, capture_output=True, text=True)
        out = r.stdout.replace(a.outdir, ".").strip()
        text.append("%s: %s\n%s" % (tool, "done" if r.returncode == 0 else "FAILED", out if r.returncode == 0 else (r.stderr.strip().splitlines() or ["?"])[-1]))
        bad += r.returncode != 0
        print(text[-1])
    with open(o("SUMMARY.txt"), "w", encoding="utf-8") as f:
        f.write("KOF: Maximum Impact, fighter '%s'\nThese files come from your own disc. Keep them on your computer: do not upload or share them.\n\n" % a.code + "\n\n".join(text) + "\n")
    return bad > 0


if __name__ == "__main__":
    sys.exit(main())
