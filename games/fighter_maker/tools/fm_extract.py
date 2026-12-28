"""Fighter Maker (PlayStation): everything of one fighter in one go. The disc image is only read, never changed.

    python fm_extract.py "<...(Track 1).bin>" <fighter code> <name> <raw folder>
    python fm_extract.py "D:/.../Fighter Maker (USA) (Track 1).bin" SKULLO skullomania 01_extract/raw/fighter_maker

Makes <raw folder>/disc (the game's files) and <raw folder>/<name> (models, textures, clips, moves, sounds, preview, SUMMARY.txt).
The fighter code: SKULLO, or STYLE=BODY where the names differ (KARATE=<name in disc/FIGURE0>). Style = the part after D_ in
disc/DAGEKI. Any style works on any body. Needs Python 3 with numpy and Pillow; about one minute.
"""
import os
import sys

import fm_disc
import fm_model
import fm_motion
import fm_moves
import fm_preview
import fm_sound


def main(a):
    if len(a) != 4:
        raise SystemExit(__doc__)
    image, code, name, raw = a
    disc, out = os.path.join(raw, "disc"), os.path.join(raw, name)
    if not os.path.isfile(os.path.join(disc, "SLUS_006.41")):
        fm_disc.main(["extract", image, disc])
    lines = ["Fighter Maker (USA, SLUS-00641), fighter %s" % code]
    for title, job in (("Model", fm_model.convert), ("Motion", fm_motion.convert), ("Moves", fm_moves.convert)):
        got = job(disc, code, out)
        print(title + ": " + "; ".join(got))
        lines += ["", title] + ["  " + x for x in got]
    got = fm_sound.convert(disc, os.path.join(out, "sounds"))
    print("Sounds: " + got[0])
    lines += ["", "Sounds (one bank for all fighters)", "  " + got[0]]
    with open(os.path.join(out, "SUMMARY.txt"), "w", encoding="utf-8") as w:
        w.write("\n".join(lines) + "\n")
    fm_preview.main([out])


if __name__ == "__main__":
    main(sys.argv[1:])
