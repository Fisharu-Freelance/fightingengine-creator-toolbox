"""Three synthetic joints, no external assets."""
import importlib.util
import json
import math
from pathlib import Path
import struct
import tempfile
import unittest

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
