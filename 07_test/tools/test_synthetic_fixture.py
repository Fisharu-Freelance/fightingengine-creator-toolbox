"""Run Lantern Loom through the engine-free parts of the stage contracts.

1: diagnose, route rejection, provenance, checkpoint and export inventory.
2: glb_import.py normalizes the original rig and motion.
3: validate.py and build_character.read_moves validate and translate the table.
5: gen_fe.state_text renders attack states; no project assembly.
6: mechanics.py applies the gauge setting and supers.price prices a move.

Not covered: 0 is manual intake; 1 has no real archive or game-specific
extractor; 2's Blender model and weight checks need Blender and a mesh;
3's game-specific spec builders need their source formats and data;
4 needs Blender and the editor; 5's project assembly and project lint
need a FightingEngine sheet and editor import (even build_character --check
requires an import); 6's full rules and playback need a generated project
and engine; 7's simulator, regressions and editor checks need FightingEngine.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "fixtures/synthetic"


def load_json(path):
    return json.loads(path.read_bytes())


def write_glb(path, doc, data=b""):
    """Serialize fixture source, not a normalized clip or generated state."""
    raw = json.dumps(doc).encode("utf-8")
    raw += b" " * (-len(raw) % 4)
    chunks = struct.pack("<I4s", len(raw), b"JSON") + raw
    if data:
        chunks += struct.pack("<I4s", len(data), b"BIN\0") + data
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks)


class SyntheticFixtureTest(unittest.TestCase):
    def run_tool(self, tool, *args, expected=0):
        command = [sys.executable, "-B", "-S", str(ROOT / tool), *map(str, args)]
        result = subprocess.run(command, cwd=self.work, capture_output=True, text=True, timeout=30)
        self.assertEqual(expected, result.returncode, result.stdout + result.stderr)
        return result.stdout

    def test_from_original_sources_to_attack_states(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        raw = self.work / "raw"
        motions = raw / "motions"
        motions.mkdir(parents=True)
        game = load_json(FIXTURE / "game.json")
        rig = load_json(FIXTURE / "rig.json")
        motion = load_json(FIXTURE / "motion.json")
        body, animated, moves = raw / "body.glb", motions / "bow.glb", raw / "moves.csv"
        write_glb(body, rig)
        times = motion["seconds"]
        positions = [v for point in motion["positions"] for v in point]
        data = struct.pack(f"<{len(times) + len(positions)}f", *times, *positions)
        joint = next(i for i, node in enumerate(rig["nodes"]) if node["name"] == motion["joint"])
        rig.update(
            buffers=[dict(byteLength=len(data))],
            bufferViews=[dict(buffer=0, byteOffset=0, byteLength=4 * len(times)),
                         dict(buffer=0, byteOffset=4 * len(times), byteLength=4 * len(positions))],
            accessors=[dict(bufferView=0, componentType=5126, count=len(times), type="SCALAR"),
                       dict(bufferView=1, componentType=5126, count=len(times), type="VEC3")],
            animations=[dict(name=motion["name"],
                             samplers=[dict(input=0, output=1, interpolation="LINEAR")],
                             channels=[dict(sampler=0, target=dict(node=joint, path="translation"))])],
        )
        write_glb(animated, rig, data)
        shutil.copyfile(FIXTURE / moves.name, moves)

        self.assertIn("Source: exported assets", self.run_tool("01_extract/diagnose.py", raw))
        self.assertIn("BLOCKED: no verified route for lantern_loom",
                      self.run_tool("01_extract/routes.py", "import", "lantern_loom", raw, expected=1))
        inventory = raw / "manifest.json"
        inventory_tool = ROOT / "01_extract/build_manifest.py"
        args = ("extract", "--input", raw, "--input", inventory_tool, "--output", inventory,
                "--output", raw / "missing.md", "--", sys.executable, "-B", "-S", inventory_tool, raw)
        self.assertIn("extract complete", self.run_tool("01_extract/checkpoint.py", *args))
        self.assertIn("extract verified, skipping", self.run_tool("01_extract/checkpoint.py", *args))
        self.assertEqual({"body.glb", "motions/bow.glb", "moves.csv"},
                         {row["path"] for row in load_json(inventory)["files"]})

        normalized = self.work / "normalized"
        evidence = self.work / "provenance.json"
        self.run_tool("01_extract/provenance.py", evidence, "--input", "body", body,
                      "--statement", game["source"], "--platform", "Synthetic", "--release", game["title"],
                      "--tool", "GLB serializer", "2.0", "--output", normalized, "--confirm-local-use")
        self.assertEqual(hashlib.sha256(body.read_bytes()).hexdigest(),
                         load_json(evidence)["inputs"]["body"]["sha256"])
        report = json.loads(self.run_tool("02_normalize/tools/glb_import.py", body, motions, normalized, "--json"))
        self.assertEqual([], report["problems"])
        skeleton = normalized / "skeleton.json"
        bones = load_json(skeleton)
        self.assertEqual([("base", -1), ("stem", 0), ("spark", 1)],
                         [(b["name"], b["parent"]) for b in bones])
        clip_path, = (normalized / "clips").glob("*.json")
        clip = load_json(clip_path)
        self.assertEqual(("bow", 61), (clip["name"], clip["frames"]))

        recipe_path = self.work / "recipe.json"
        assets = dict(skeleton=str(skeleton), clips=[str(clip_path)])
        recipe = dict(game="lantern_loom", name=game["fighter"], rig={}, model=dict(assets, parts=[str(body)]),
                      sheet=dict(assets, project=game["fighter"], moves=str(moves), fill="fightman",
                                 **{"import": game["fighter"] + "Import"}))
        recipe_path.write_text(json.dumps(recipe), encoding="utf-8")
        self.assertEqual([], json.loads(self.run_tool("_shared/tools/validate.py", recipe_path, "--json")))
        self.run_tool("_shared/tools/mechanics.py", "add", recipe_path, "power_gauge", "bars=4")
        self.assertEqual(4, load_json(recipe_path)["sheet"]["power"]["bars"])

        spec = importlib.util.spec_from_file_location("build_character", ROOT / "05_generate/tools/build_character.py")
        builder = importlib.util.module_from_spec(spec)
        with patch.object(sys, "path", sys.path.copy()):
            spec.loader.exec_module(builder)
        states, problems = builder.read_moves(moves, {clip["name"]: clip}, {b["name"] for b in bones})
        self.assertEqual([], problems)
        self.assertEqual(10, len({state["state"] for state in states}))
        self.assertEqual(10, len(states))
        builder.supers.price(states, {"d,df,f+2": 1})
        arc, = [state for state in states if state.get("_cost")]
        self.assertEqual(("Lantern Arc", 1), (arc["label"], arc["_cost"]))
        self.assertEqual([28, 34], arc["hits"][0]["active"])
        for state in states:
            with self.subTest(state=state["state"]):
                rendered = builder.G.state_text(state)
                self.assertIn(f"[State {state['state']}]", rendered)
                self.assertIn("frames = 61", rendered)
                self.assertIn(f"level = {state['level']}", rendered)


if __name__ == "__main__":
    unittest.main()
