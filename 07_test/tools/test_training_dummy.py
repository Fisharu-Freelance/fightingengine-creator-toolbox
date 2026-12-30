"""Run after pipeline dummy. Both fighters use the free project."""
import os
import sys
import unittest

# FightingEngine's embedded Python omits the script directory.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "05_generate", "tools"))
import simulate
import training_drills


class TrainingDummyTest(unittest.TestCase):
    def test_free_drill_manifest_has_no_silent_skips(self):
        report = training_drills.diagnose(os.path.join(simulate.FE, "Projects", "TrainingDummy"), free=True)
        self.assertEqual(len(training_drills.FREE_DRILLS), report["requested"])
        self.assertEqual(report["requested"], report["generated"])
        self.assertEqual([], report["skipped"])

    def test_free_dummy_has_low_parry_states(self):
        folder = os.path.join(simulate.FE, "Projects", "TrainingDummy")
        for state in ("tk_parry_crouch", "tk_parry_crouch2", "tk_low_parry"):
            with self.subTest(state=state):
                self.assertTrue(os.path.isfile(os.path.join(folder, "states", state + ".festate")))

    def test_sample_moves(self):
        project = os.path.join(simulate.FE, "Projects", "TrainingDummy", "character.fedef")
        next_drill = "H:2 n:2 "
        # Input, P1 reaction or move, P2 move or reaction, final health.
        cases = {
            "throw": (next_drill * 6 + "n:180", "slam_front", "dummy_push", [88, 100]),
            "break": (next_drill * 6 + "n:85 1:3 n:90", "hit_mid", "tk_throw_broken", [100, 100]),
            "launcher": (next_drill * 7 + "n:180", "fm_launch", "dummy_launcher", [84, 100]),
            "manual": ("n:10 df+2:3 n:130", "dummy_launcher", "fm_launch", [100, 84]),
            "low": ("n:90 3:3 n:60 | n:10 1+3:3 n:140", "dummy_low", "hit_low", [88, 88]),
            "mid": ("n:90 4:3 n:60 | n:10 2+4:3 n:140", "dummy_mid", "ws_kick_hit", [88, 84]),
        }
        inputs = {name: row[0] for name, row in cases.items()}
        results = simulate.run(inputs, p1=project, p2=project, jobs=1)
        for name, (_, first, second, health) in cases.items():
            with self.subTest(name=name):
                trace = results[name]["trace"]
                for side, state in enumerate((first, second)):
                    self.assertIn(state, {t["fighters"][side]["state"] for t in trace})
                self.assertEqual(health, [f["health"] for f in trace[-1]["fighters"]])


if __name__ == "__main__":
    unittest.main()
