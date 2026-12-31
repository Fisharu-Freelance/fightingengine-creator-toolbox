"""Real engine checks in disposable sample copies. Run from the repository root."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import ROOT, build

sys.path.insert(0, str(ROOT / "07_test/tools"))
import simulate

SUPER = "d:2 df:2 f:2 d:2 df:2 f+2:2 n:52"
CASES = {
    "light_punch": "1:2 n:35",
    "heavy_punch": "2:2 n:40",
    "j_hop": "u:2 n:50",
    "j_jump": "u:10 n:50",
    "j_run": "f:2 n:2 f:16 n:20",
    "short": SUPER,
}
for button, strength in enumerate(("light", "heavy"), 1):
    motion = f"d:2 db:2 b+{button}:2 n:60"
    CASES["harbor_" + strength] = motion
    CASES["guard_" + strength] = motion + " | b:68"


def play(power, cases, half=.45):
    with TemporaryDirectory() as temp:
        folder = Path(temp) / "Jessica"
        build(folder, power)
        results = simulate.run(cases, half, p1=str(folder / "character.fedef"), jobs=1)
        for name, case in results.items():
            print(name, case["hits"][0], simulate.summary(case, 0), "/", simulate.summary(case, 1), flush=True)
        return results


def states(case):
    return [frame["fighters"][0]["state"] for frame in case["trace"]]


@unittest.skipUnless((Path(simulate.FE) / "Runtime/bin/check_match_playback.exe").is_file(), "needs FightingEngine")
class JessicaJ1Tests(unittest.TestCase):
    def test_j1(self):
        results = play(99, CASES)
        assert "tidal_break" not in states(results["short"])
        for move in ("light_punch", "heavy_punch", "harbor_light", "harbor_heavy"):
            assert move in states(results[move]) and results[move]["hits"][0] == 1, move
        for move in ("j_hop", "j_jump", "j_run"):
            path = states(results[move])
            assert move in path and path[-1] == "idle", move
        assert states(results["j_hop"]).count("j_hop") < states(results["j_jump"]).count("j_jump")

        misses = play(0, {k: v for k, v in CASES.items() if k.startswith("harbor_")}, half=2)
        for strength in ("light", "heavy"):
            move = "harbor_" + strength
            guard = results["guard_" + strength]
            assert move in states(guard) and "rb_pp_guard" in simulate.summary(guard, 1)
            assert move in states(misses[move]) and misses[move]["hits"][0] == 0
            assert "guard" not in simulate.summary(misses[move], 1)

        paid = play(100, {"tidal_break": SUPER + " " + SUPER})["tidal_break"]
        path = states(paid)
        assert "tidal_break" in path and "heavy_punch" in path[path.index("tidal_break"):]
        print("J1 passed")


if __name__ == "__main__":
    unittest.main()
