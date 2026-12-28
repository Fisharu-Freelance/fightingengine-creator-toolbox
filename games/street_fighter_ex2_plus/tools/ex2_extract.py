"""Street Fighter EX2 Plus (PlayStation, USA): everything at once.

    python ex2_extract.py "<disc image .bin>" <out folder> [fighter number in hex, 06 = Skullomania]

Copies the needed files from the image (read only) to <out folder>/disc, then runs ex2_sound, ex2_motion and ex2_moves.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))                      # the engine's own Python does not do this
import ex2_motion                                                                  # noqa: E402
import ex2_moves                                                                   # noqa: E402
import ex2_sound                                                                  # also makes fighter_maker/tools importable
import fm_disc


def main(image, out, who="06"):
    who, disc = who.upper(), os.path.join(out, "disc")
    fm_disc.main(["extract", image, disc, "SLUS_011.05", "PL/P%sX.PAC" % who, "PL2/BAS.PAC", "PLSND/P%sS.PAC" % who,
                  "PLWSND/P%sW.PAC" % who, "SND3/PLAY.PAC"])
    ex2_sound.main(disc, os.path.join(out, "sounds"), who)
    ex2_motion.main(disc, out, who)
    ex2_moves.main(disc, os.path.join(out, "moves"), who)


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
