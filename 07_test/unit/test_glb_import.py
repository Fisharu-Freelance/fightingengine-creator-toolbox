"""Three synthetic joints, no external assets."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

tool = Path(__file__).resolve().parents[2] / "02_normalize/tools/glb_import.py"
spec = importlib.util.spec_from_file_location("glb_import", tool)
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)


def fixture(path, animated):
    nodes = [dict(name="base", children=[1]),
             dict(name="arm", children=[2], translation=[0, 1, 0]),
             dict(name="tip", translation=[0, .5, 0])]
    doc = dict(asset=dict(version="2.0"), nodes=nodes, skins=[dict(joints=[2, 0, 1])],
               accessors=[], bufferViews=[], scenes=[dict(nodes=[0])])
    data = bytearray()

    def keys(kind, count, values):
        raw = struct.pack(f"<{len(values)}f", *values)
        index = len(doc["accessors"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=len(raw)))
        data.extend(raw)
        doc["accessors"].append(dict(bufferView=index, componentType=5126, count=count, type=kind))
        return index

    if animated:
        times = keys("SCALAR", 2, [0, 1])
        zero = [0, 0, 0]
        samplers, channels = [], []
        for node, prop, mode, output in [
            (0, "translation", "CUBICSPLINE",
             keys("VEC3", 6, zero + zero + [2, 0, 0] + zero + [1, 0, 0] + zero)),
            (1, "rotation", "LINEAR",
             keys("VEC4", 2, [0, 0, 0, 1, 0, 0, -math.sqrt(.5), -math.sqrt(.5)])),
            (2, "translation", "STEP", keys("VEC3", 2, [0, .5, 0, 0, 1, 0])),
        ]:
            channels.append(dict(sampler=len(samplers), target=dict(node=node, path=prop)))
            samplers.append(dict(input=times, output=output, interpolation=mode))
        doc["animations"] = [dict(name="reach", samplers=samplers, channels=channels)]
        doc["buffers"] = [dict(byteLength=len(data))]
    raw = json.dumps(doc).encode()
    raw += b" " * (-len(raw) % 4)
    chunks = struct.pack("<I4s", len(raw), b"JSON") + raw
    if data:
        chunks += struct.pack("<I4s", len(data), b"BIN\0") + data
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, len(chunks)+12) + chunks)


class ExtractionTest(unittest.TestCase):
    def test_intake_to_spec(self):
        repo = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            game = root / "games/toy"
            fighter = root / "characters/peg"
            raw = root / "raw/toy/peg"
            for directory in (game, fighter, raw / "motions"):
                directory.mkdir(parents=True)
            (game / "game.md").write_text(
                "# Toy\nGLB rig and motion, CSV frame data. No geometry, textures or sound.\n")
            sources = {"Skeleton": "body.glb", "Animations": "motions/reach.glb",
                       "Moves": "moves.csv"}
            (fighter / "intake.md").write_text(
                "# Intake: Peg (Toy)\nOne rig, button 1 reaches. No guard or costumes.\n"
                "| Part | File | Notes |\n|---|---|---|\n" +
                "".join(f"| {part} | {path} | synthetic |\n" for part, path in sources.items()))
            fixture(raw / sources["Skeleton"], False)
            fixture(raw / sources["Animations"], True)
            (raw / sources["Moves"]).write_bytes(
                b"input,name,clip,start,end,level,damage,bone,from_bone\n"
                b"1,Reach,reach,30,32,mid,5,tip,arm\n")

            command = [sys.executable, "-B", str(repo / "01_extract/build_manifest.py"), str(raw)]
            manifest = raw / "manifest.json"
            missing = raw / "missing.md"
            subprocess.run(command, check=True, stdout=subprocess.PIPE)
            first = manifest.read_bytes(), missing.read_bytes()
            subprocess.run(command, check=True, stdout=subprocess.PIPE)
            self.assertEqual(first, (manifest.read_bytes(), missing.read_bytes()))
            inventory = json.loads(manifest.read_bytes())
            self.assertEqual(inventory["counts"], {"mesh": 2, "other": 1})
            files = {entry["path"]: raw / entry["path"] for entry in inventory["files"]}
            self.assertEqual(set(files), set(sources.values()))
            for entry in inventory["files"]:
                data = files[entry["path"]].read_bytes()
                self.assertEqual(entry["size"], len(data))
                self.assertEqual(entry["sha1"], hashlib.sha1(data).hexdigest())
            for kind in ("anim", "texture", "audio"):
                self.assertIn(f"- No {kind} files found", missing.read_text())

            out = root / "anim_peg"
            report = reader.import_folder(files[sources["Skeleton"]],
                                          files[sources["Animations"]].parent, out)
            self.assertEqual(report["problems"], [])
            bones = json.loads((out / "skeleton.json").read_bytes())
            # Isolate build_character's module search path changes from other tests.
            builder = repo / "05_generate/tools/build_character.py"
            module = importlib.util.spec_from_file_location("build_character", builder)
            sheet = importlib.util.module_from_spec(module)
            with patch.object(sys, "path", sys.path.copy()):
                module.loader.exec_module(sheet)
            clip_path, = (out / "clips").glob("*.json")
            clip = json.loads(clip_path.read_bytes())
            clips = {clip["name"]: clip}
            self.assertEqual((clip["name"], clip["fps"]), ("reach", 60))
            states, errors = sheet.read_moves(files[sources["Moves"]], clips,
                                             {bone["name"] for bone in bones})
            self.assertEqual(errors, [])
            state, = states
            self.assertEqual((state["clip"], state["frames"], state["level"]), ("reach", 61, "mid"))
            hit, = state["hits"]
            self.assertEqual(hit["active"], [30, 32])
            segment, = hit["segments"]
            self.assertEqual((segment["bone"], segment["end_bone"]), ("arm", "tip"))


class ImportTest(unittest.TestCase):
    def test_joint_positions(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            body, clips, out = root/"body.glb", root/"clips", root/"out"
            clips.mkdir()
            fixture(body, False)
            fixture(clips/"move.glb", True)
            report = reader.import_folder(body, clips, out)
            self.assertEqual(report["problems"], [])
            self.assertEqual(report["height_m"], 1.5)
            bones = json.loads((out/"skeleton.json").read_text())
            self.assertEqual([b["parent"] for b in bones], [-1, 0, 1])
            self.assertEqual(bones[1]["pos"], [0, -100, 0])
            self.assertAlmostEqual(bones[0]["rot"][0], -math.sqrt(.5))
            clip = json.loads((out/"clips/clip_0000.json").read_text())
            self.assertEqual((clip["name"], clip["frames"], clip["fps"]), ("reach", 61, 60))
            tracks = clip["tracks"]
            for frame in range(61):
                # Undo Rig.bake's mirror and scale, then rotate the tip about Z.
                def local(name):
                    return [a*b for a, b in zip(tracks[name]["p"][frame], (.0104, -.0104, .0104))]

                base = local("base")
                arm = [a+b for a, b in zip(base, local("arm"))]
                _, length, _ = local("tip")
                _, _, z, w = tracks["arm"]["q"][frame]
                tip = [arm[0]+2*z*w*length, arm[1]+(1-2*z*z)*length, arm[2]]
                t = frame/60
                x = 2*t-t*t
                angle = math.pi*t/2
                radius = 1 if frame == 60 else .5
                self.assertLess(math.dist(base, [x, 0, 0]), .001)
                self.assertLess(math.dist(arm, [x, 1, 0]), .001)
                self.assertLess(math.dist(tip, [x-radius*math.sin(angle),
                                                1+radius*math.cos(angle), 0]), .001)

    def test_unsupported(self):
        for suffix in ("fbx", "vrm", "bvh"):
            with self.assertRaisesRegex(ValueError, "export as GLB from Blender"):
                reader.read_glb(Path("body." + suffix))
