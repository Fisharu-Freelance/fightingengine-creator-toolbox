"""Take one fighter out of your own Bloody Roar Extreme disc image (Xbox): model, textures, animations, voice, moves.

  python extract_character.py GAME.iso FIGHTER OUTPUT_FOLDER

Everything goes to OUTPUT_FOLDER/FIGHTER. Read SUMMARY.txt there first, then look at the pictures in preview/.
The disc image is only read, never changed. For the list of fighter codes: python bre_disc.py list GAME.iso
Each step can also run alone: bre_disc.py, bre_model.py, bre_clips.py, bre_voice.py, bre_moves.py, bre_preview.py
"""
import argparse
import glob
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bre_clips
import bre_disc
import bre_model
import bre_moves
import bre_preview
import bre_voice
from bre_common import Problem, run
from bre_hsd import GameCubeModel

MARK = "SUMMARY.txt"


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("iso", help="your own disc image (.iso) of the Xbox version")
    a.add_argument("fighter", help="three-letter fighter code, for example ali for Alice")
    a.add_argument("outdir", help="folder to write to; it is made if needed")
    a.add_argument("--replace", action="store_true", help="write again over an earlier result of this tool")
    a.add_argument("--outline", action="store_true", help="also write the black cartoon outline as separate .glb files")
    a.add_argument("--no-preview", action="store_true", help="skip the preview pictures (faster)")
    a.add_argument("--language", default="eng", help="language folder on the disc (default: eng)")
    a = a.parse_args()
    t0 = time.time()
    code = a.fighter.lower()
    out = os.path.join(os.path.abspath(a.outdir), code)
    print("1/6 Reading the disc image")
    disc = bre_disc.Disc(a.iso)
    if code not in disc.fighters(a.language):
        raise Problem("unknown fighter code '%s'. This disc has: %s" % (code, " ".join(disc.fighters(a.language))))
    if os.path.isdir(out) and os.listdir(out):
        if not a.replace:
            raise Problem("%s is not empty. Choose another output folder, or add --replace to write over it." % out)
        if not os.path.isfile(os.path.join(out, MARK)):
            raise Problem("%s was not made by this tool, so --replace will not touch it. Choose another folder." % out)
    n = disc.extract(code, os.path.join(out, "raw"), a.language)
    with open(os.path.join(out, MARK), "w", encoding="utf-8") as f:
        f.write("Not finished. If you read this after the tool stopped, something went wrong: run it again with --replace.\n")
    print("    %d files copied" % n)
    raw, cmn = os.path.join(out, "raw", code), os.path.join(out, "raw", "cmn")
    done = ["raw/: %d original files (the fighter's and the shared ones)" % n]
    skipped, failed = [], []

    print("2/6 Models and textures")
    models = []
    for dat in sorted(glob.glob(os.path.join(raw, "0[0-9][0-9]0.dat"))):
        fn = os.path.basename(dat)
        try:
            r = bre_model.convert(dat, out, a.outline)
        except GameCubeModel as e:
            skipped.append(str(e))
            continue
        except Exception as e:
            failed.append("model %s: %s" % (fn, e))
            print("    FAILED %s: %s" % (fn, e))
            continue
        models.append((fn, r))
        print("    " + bre_model.describe(r))
        done.append("%s.glb and %s_skeleton.json: %d bones, %d triangles, %d textures, %.2f m tall" % (r["name"], r["name"], r["joints"], r["triangles"], r["textures"], r["height"]))
        skipped += ["%s: %s" % (r["name"], x) for x in r["notes"]]
        if r["outline"] and not r["outline_written"]:
            skipped.append("%s: the dark cartoon outline around the body, %d pieces (add --outline to get it)" % (r["name"], r["outline"]))

    print("3/6 Animations")
    for form, dat in (("human", "0000.dat"), ("beast", "0010.dat")):
        if dat not in [m[0] for m in models]:
            continue
        for who, folder in ((code, raw), ("cmn", cmn)):
            try:
                n, st = bre_clips.convert(os.path.join(folder, "0000.mot"), os.path.join(raw, dat), os.path.join(out, "clips_" + form), who)
            except Exception as e:
                failed.append("clips %s for %s: %s" % (who, form, e))
                continue
            print("    clips_%s: %d clips from %s" % (form, n, who))
            done.append("clips_%s/%s_*.json: %d animations" % (form, who, n))
            if st:
                skipped.append("clips_%s, %s: %d size tracks and %d tracks for bones this model lacks" % (form, who, st.get("size", 0), st.get("no_bone", 0)))

    print("4/6 Voice")
    try:
        n, sk = bre_voice.convert(os.path.join(raw, "3000.xwb"), os.path.join(out, "voice"))
        print("    %d sounds" % n)
        done.append("voice/: %d sounds (.wav)" % n)
        skipped += sk
        rows = bre_voice.calls(os.path.join(raw, "0000.seq"), disc.read("default.xbe"), code)
        bre_voice.write_calls(rows, os.path.join(out, "moves"))
        done.append("moves/voices.csv: %d places where a move calls a voice" % len(rows))
        n, calls = bre_voice.effects(a.iso, os.path.join(raw, "0000.seq"), os.path.join(raw, "game3000.xwb"), os.path.join(out, "effects"), os.path.join(out, "moves"))
        done.append("effects/: %d sounds of hits, swings and steps; moves/effects.csv: %d calls" % (n, calls))
    except Exception as e:
        failed.append("voice: %s" % e)

    print("5/6 Moves")
    try:
        r = bre_moves.convert(os.path.join(raw, "0000.seq"), os.path.join(out, "moves"))
        print("    %d attacks, %d special inputs, %d string steps" % (r["attacks"], r["inputs"], r["strings"]))
        done.append("moves/moves.csv: %d attacks, %d of them marked in the column 'check'" % (r["attacks"], r["check"]))
        done.append("moves/inputs.csv: %d special inputs; moves/strings.csv: %d string steps; moves/throws.csv: %d throws" % (r["inputs"], r["strings"], r["throws"]))
        skipped += r["notes"] + (["%d string lists could not be read" % r["unread"]] if r["unread"] else [])
    except Exception as e:
        failed.append("moves: %s" % e)

    print("6/6 Preview pictures")
    if a.no_preview:
        skipped.append("preview pictures (you asked for --no-preview)")
        print("    skipped")
    else:
        try:
            done.append("preview/: " + ", ".join(bre_preview.standard(out, lambda s: print("  " + s))))
        except Exception as e:
            failed.append("preview: %s" % e)

    text = ["Bloody Roar Extreme, fighter '%s'" % code, "", "WRITTEN"] + ["- " + x for x in done]
    text += ["", "SKIPPED"] + (["- " + x for x in skipped] or ["- nothing"])
    text += ["", "FAILED"] + (["- " + x for x in failed] or ["- nothing"])
    text += ["", "NOT SOLVED FOR ANY FIGHTER (these are not in the files above)",
             "- finger and face movement: the bones are there, the clips do not move them",
             "- helper bones that the game turns by rules (constraints) stay still in the clips",
             "", "Sizes assume 1 game unit = 10 cm."]
    with open(os.path.join(out, MARK), "w", encoding="utf-8") as f:
        f.write("\n".join(text) + "\n")
    print("Done in %d seconds. Read %s" % (time.time() - t0, os.path.join(out, MARK)))
    if failed:
        print("%d part(s) FAILED:\n  %s" % (len(failed), "\n  ".join(failed)), file=sys.stderr)
        return 1


if __name__ == "__main__":
    run(main)
