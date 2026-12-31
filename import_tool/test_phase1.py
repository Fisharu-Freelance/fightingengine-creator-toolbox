"""Synthetic fixtures only. Run python -m unittest import_tool.test_phase1."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from importlib.util import find_spec

if find_spec("PIL") is None:
    raise unittest.SkipTest("needs Pillow")

from PIL import Image

from .check import FILES, fighter, read
from .install import CUSTOM, DEFAULT, GROUPS, Importer, save


def snapshot(folder):
    return {p.relative_to(folder): p.read_bytes() if p.is_file() else None
            for p in folder.rglob("*")}


def image(path, size=(2, 2), color="red"):
    Image.new("RGB", size, color).save(path)


class PhaseOne(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root = base / "Game"
        (self.root / "Characters").mkdir(parents=True)
        self.tool = Importer(self.root, base / "state")
        self.roster = self.root / "roster.json"
        self.scene = self.root / "scene.json"
        save(self.roster, dict(fighters=[dict(name="FightMan")] * 2,
                               match=dict(rounds={}, spawn_distance=1.5)))
        save(self.scene, dict(rounds=dict(result_motion=True),
                              actors=[dict(position=[x, 1, 2]) for x in (-.75, .75)]))
        self.src = base / "Nova"
        (self.src / "portraits").mkdir(parents=True)
        save(self.src / "fighter.json", {})
        (self.src / "character.fedef").write_text("[Data]")
        for key in ("portrait", "portrait_large"):
            image(self.src / FILES[key])
        self.stock = self.root / DEFAULT
        self.custom = self.root / CUSTOM
        self.stock.mkdir(parents=True)
        save(self.stock / "system.json", dict(info={}))
        save(self.stock / "screenpack.json", {})
        for file in ("LICENSE.txt", "NOTICE.txt"):
            (self.stock / file).write_text("keep")
        textures = {}
        for group, size in zip(GROUPS, [(4, 15), (4, 6), (192, 33)]):
            for key in GROUPS[group]:
                file = key + ".png"
                textures[key] = dict(file=file, width=size[0], height=size[1])
                image(self.stock / file, size)
                image(self.src / file, size, "blue")
        save(self.stock / "fight.json", dict(textures=textures, damage=dict(low=.25, critical=.1)))

    def test_check(self):
        cmd = [sys.executable, "-m", "import_tool.check", str(self.src)]
        self.assertEqual(subprocess.check_output(cmd).strip(), b"PASS")
        for file in FILES.values():
            path = self.src / file
            data = path.read_bytes()
            path.unlink()
            self.assertEqual(fighter(self.src)[0]["id"], "FILES")
            path.write_bytes(data)
        (self.src / "fighter.json").write_text("bad")
        self.assertEqual(subprocess.run(cmd + ["--json"], capture_output=True).returncode, 1)

    def test_fighters(self):
        for name in ("..", "A/B", "CON", "?", ""):
            self.assertEqual(self.tool.add(self.src, "Demo", name)[0]["id"], "NAME")
        add = self.tool.add
        self.assertEqual(add(self.src, "Demo"), [])
        self.assertEqual(add(self.src, "Demo")[0]["id"], "DUPLICATE")
        self.assertEqual(add(self.src, "Demo", "FightMan", True)[0]["id"], "DUPLICATE")
        self.assertEqual(add(self.src, "Demo", replace=True), [])
        self.assertEqual(len(read(self.roster)["fighters"]), 3)
        self.assertEqual(self.tool.remove("Nova"), [])
        self.assertFalse((self.root / "Characters/Nova").exists())
        self.assertEqual(self.tool.undo(), [])
        self.assertEqual(snapshot(self.root / "Characters/Nova"), snapshot(self.src))
        self.assertEqual(self.tool.restore("fighter:Nova"), [])
        self.assertEqual(read(self.roster)["fighters"], [{"name": "FightMan"}] * 2)

    def test_rules(self):
        before = snapshot(self.root)
        self.assertEqual(self.tool.restore("rules")[0]["id"], "BACKUP")
        for wins, spawn in [(0, 0), (10, 11), (True, float("nan"))]:
            issues = self.tool.rules(wins, 0, .5, "1", False, spawn)
            self.assertEqual([i["id"] for i in issues],
                             ["RULE_WINS"] + ["RULE_TIME"] * 4 + ["RULE_SPAWN"])
        self.assertEqual(before, snapshot(self.root))
        for wins, spawn in [(1, .01), (9, 10)]:
            self.assertEqual(self.tool.rules(wins, 1, 1.5, 1, 60, spawn), [])
            scene = read(self.scene)
            match = read(self.roster)["match"]
            self.assertEqual(scene["actors"][0]["position"], [-spawn / 2, 1, 2])
            self.assertEqual(match["spawn_distance"], spawn)
            self.assertTrue(scene["rounds"].pop("result_motion"))
            self.assertEqual(scene["rounds"], match["rounds"])
            self.assertEqual(scene["rounds"]["intro_frames"], 90)
        self.assertEqual(self.tool.add(self.src, "Demo"), [])
        self.assertEqual(self.tool.restore("rules"), [])
        self.assertEqual(len(read(self.roster)["fighters"]), 3)
        self.assertEqual(read(self.scene)["rounds"], dict(result_motion=True))

    def test_images(self):
        stock = snapshot(self.stock)
        for group, keys in GROUPS.items():
            for key in keys:
                file = key + ".png"
                path = self.src / file
                data = path.read_bytes()
                for problem in ("SIZE", "PNG"):
                    if problem == "SIZE":
                        image(path)
                    else:
                        path.write_bytes(b"broken")
                    self.assertEqual(self.tool.images(group, self.src)[0]["id"], problem)
                path.write_bytes(data)
            self.assertEqual(self.tool.images(group, self.src), [])
            self.assertEqual((self.custom / file).read_bytes(), data)
            self.assertEqual(self.tool.restore(group), [])
            self.assertEqual((self.custom / file).read_bytes(), (self.stock / file).read_bytes())
        self.assertEqual(snapshot(self.stock), stock)
        for file in ("LICENSE.txt", "NOTICE.txt"):
            self.assertEqual((self.custom / file).read_text(), "keep")

    def test_thresholds(self):
        for low, critical in [(1.1, .1), (.2, -.1), (.1, .1), (.1, .2), (True, 0)]:
            self.assertEqual(self.tool.thresholds(low, critical)[0]["id"], "THRESHOLD")
        self.assertEqual(self.tool.thresholds(1, 0), [])
        self.assertEqual(read(self.custom / "fight.json")["damage"]["low"], 1)
        self.assertEqual(self.tool.restore("thresholds"), [])
        self.assertEqual(read(self.custom / "fight.json"), read(self.stock / "fight.json"))

    def test_mid_write(self):
        before = snapshot(self.root)
        replace = os.replace
        seen = []

        def fail(src, dst):
            if dst == self.scene and src.parent.name == "new":
                seen.append(self.roster.read_bytes() != before[Path("roster.json")])
                raise OSError("forced mid-write failure")
            replace(src, dst)

        with patch("os.replace", side_effect=fail):
            issues = self.tool.rules(3, 1, 1, 1, 20, 2)
        self.assertEqual(seen, [True])
        self.assertEqual(issues[0]["id"], "WRITE")
        self.assertEqual(snapshot(self.root), before)
        self.assertEqual(self.tool.undo()[0]["id"], "BACKUP")
