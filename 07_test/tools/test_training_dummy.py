"""Run after pipeline dummy. Both fighters use the free project."""
import os
from itertools import groupby
from pathlib import Path
import sys
import unittest

# FightingEngine's embedded Python omits the script directory.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "05_generate", "tools"))
import simulate
import training_drills


class EditorChecklistTest(unittest.TestCase):
    def test_free_drill_rows(self):
        checklist = Path(__file__).resolve().parents[1] / "qa" / "CT-003-004.md"
        lines = checklist.read_text(encoding="utf-8").splitlines()
        header = "| # | Drill name | What to try and observe | Result |"
        self.assertIn(header, lines)
        start = lines.index(header) + 1
        self.assertEqual("|---|---|---|---|", lines[start])
        rows = lines[start + 1:]
        rows = rows[:rows.index("")] if "" in rows else rows
        self.assertEqual(len(training_drills.FREE_DRILLS), len(rows))
        for number, (name, _) in enumerate(training_drills.FREE_DRILLS, 1):
            with self.subTest(drill=number, name=name):
                row = rows[number - 1].strip()
                self.assertTrue(row.startswith("|") and row.endswith("|"), row)
                cells = [cell.strip() for cell in row[1:-1].split("|")]
                self.assertEqual(4, len(cells), row)
                self.assertEqual([str(number), name], cells[:2])
                self.assertTrue(cells[2], "Missing editor instructions")
                # The result stays blank until someone plays the drill.


@unittest.skipUnless((Path(simulate.FE) / "Runtime/bin/check_match_playback.exe").is_file(),
                     "needs FightingEngine")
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

    def test_drill_controls_and_attacks(self):
        project = os.path.join(simulate.FE, "Projects", "TrainingDummy", "character.fedef")
        step = "H:2 n:2 "
        # Expected P2 transitions after removing idle and approach frames, and P1 health.
        cases = {
            "jab": (step, ["nj_p"], 95),
            "mid": (step * 2, ["elbow"], 88),
            "low": (step * 3, ["low_kick16"], 88),
            "string": (step * 5, ["nj_p", "nj_pp"], 89),
            "repeat": (step * 8, ["nj_p"] * 4, 80),
            "previous_from_off": ("Y:2 ", ["movement_set_crouch_start", "movement_set_crouch"], 100),
            "off_before_jab": (step + "T:2 ", [], 100),
        }
        inputs = {name: keys + "n:145" for name, (keys, _, _) in cases.items()}
        results = simulate.run(inputs, p1=project, p2=project, jobs=1)
        for name, (_, expected, health) in cases.items():
            with self.subTest(name=name):
                trace = results[name]["trace"]
                states = (t["fighters"][1]["state"] for t in trace)
                moves = [s for s, _ in groupby(states) if s not in ("idle", "movement_set_dash_forward")]
                self.assertEqual(expected, moves)
                self.assertAlmostEqual(health, trace[-1]["fighters"][0]["health"], places=4)

    def test_sample_moves(self):
        project = os.path.join(simulate.FE, "Projects", "TrainingDummy", "character.fedef")
        next_drill = "H:2 n:2 "
        # Input, P1 reaction or move, P2 move or reaction, final health.
        cases = {
            "throw": (next_drill * 6 + "n:180", "slam_front", "dummy_push", [88, 100]),
            "break": (next_drill * 6 + "n:85 1:3 n:90", "hit_mid", "tk_throw_broken", [100, 100]),
            "break_2": (next_drill * 6 + "n:85 2:3 n:90", "hit_mid", "tk_throw_broken", [100, 100]),
            "launcher": (next_drill * 7 + "n:180", "fm_launch", "dummy_launcher", [84, 100]),
            "manual": ("n:10 df+2:3 n:130", "dummy_launcher", "fm_launch", [100, 84]),
            "low": ("n:90 3:3 n:60 | n:10 1+3:3 n:140", "dummy_low", "hit_low", [88, 88]),
            "mid": ("n:90 4:3 n:60 | n:10 2+4:3 n:140", "dummy_mid", "ws_kick_hit", [88, 84]),
            "late_low": ("n:145 3:3 n:70 | n:10 1+3:3 n:205", "dummy_low", "hit_low", [88, 88]),
        }
        inputs = {name: row[0] for name, row in cases.items()}
        results = simulate.run(inputs, p1=project, p2=project, jobs=1)
        for name, (_, first, second, health) in cases.items():
            with self.subTest(name=name):
                trace = results[name]["trace"]
                if name == "late_low":
                    states = [t["fighters"][0]["state"] for t in trace]
                    self.assertIn("down_hold", states[:states.index(first)])
                for side, state in enumerate((first, second)):
                    self.assertIn(state, {t["fighters"][side]["state"] for t in trace})
                self.assertEqual(health, [f["health"] for f in trace[-1]["fighters"]])


if __name__ == "__main__":
    unittest.main()
