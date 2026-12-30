"""Health, attack, defence and Hyper abilities of a fighter, from the script file 0000.seq.

  python bre_stats.py raw/ali/0000.seq [more .seq files]

Rules these numbers go into: games/bloody_roar_extreme/system_mechanics.md
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bre_common import Problem, need_file, run

HEALTH = bytes.fromhex("04026600500200004200000000000000")       # "health = first value of the list", the list's address stands 4 bytes before
FORMS = ("human", "human_strong", "beast", "hyper")
FIELDS = ("abilities", "heal_period", "weight", "unknown", "attack", "defence")


def stats(path):
    b = open(need_file(path, "script file"), "rb").read()
    at = b.find(HEALTH)
    if at < 8 or b[at - 8:at - 4] != b"\x09\x08\x02\x3f":
        raise Problem("no health and form list found in " + path)
    v = struct.unpack_from("<25i", b, struct.unpack_from("<I", b, at - 4)[0])
    return dict(health=v[0], **{f: dict(zip(FIELDS, v[1 + 6 * i:7 + 6 * i])) for i, f in enumerate(FORMS)})


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        raise Problem(__doc__)
    print("%-10s %6s %6s  %s   hyper abilities" % ("fighter", "health", "weight", "  ".join("%-22s" % (f + " atk/def/heal") for f in FORMS)))
    for p in sys.argv[1:]:
        s = stats(p)
        print("%-10s %6d %6d  %s   0x%x" % (os.path.basename(os.path.dirname(os.path.abspath(p))), s["health"], s["human"]["weight"],
              "  ".join("%-22s" % ("x%.2f x%.2f %d" % (s[f]["attack"] / 256, s[f]["defence"] / 256, s[f]["heal_period"])) for f in FORMS), s["hyper"]["abilities"] & 0xffffffff))


if __name__ == "__main__":
    run(main)
