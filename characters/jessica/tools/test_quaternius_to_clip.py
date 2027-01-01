"""Run with Blender: blender --background --factory-startup --python this_file.py"""
import json
import math
import os
import sys
import tempfile
import unittest

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quaternius_to_clip as converter


class ConverterTests(unittest.TestCase):
    def setUp(self):
        data = bpy.data.armatures.new("ConverterTestRig")
        self.armature = bpy.data.objects.new("ConverterTestRig", data)
        bpy.context.scene.collection.objects.link(self.armature)
        bpy.context.view_layer.objects.active = self.armature
        self.armature.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bone = data.edit_bones.new("Root")
        bone.head = (0, 0, 0)
        bone.tail = (0, 0, 1)
        bpy.ops.object.mode_set(mode="OBJECT")

        self.scene = bpy.context.scene
        self.scene.render.fps = 30
        self.scene.render.fps_base = 1
        self.action = bpy.data.actions.new("TestMove")
        self.armature.animation_data_create()
        self.armature.animation_data.action = self.action
        root = self.armature.pose.bones["Root"]
        root.rotation_mode = "QUATERNION"
        self.scene.frame_set(1)
        root.location = (0, 0, 0)
        root.rotation_quaternion = (1, 0, 0, 0)
        root.keyframe_insert("location", frame=1, group="Root")
        root.keyframe_insert("rotation_quaternion", frame=1, group="Root")
        self.scene.frame_set(3)
        root.location = (0.01, 0, 0)
        root.rotation_quaternion = (math.sqrt(0.5), 0, 0, math.sqrt(0.5))
        root.keyframe_insert("location", frame=3, group="Root")
        root.keyframe_insert("rotation_quaternion", frame=3, group="Root")

    def test_samples_action_at_60_fps_and_writes_centimetres(self):
        clip = converter.convert_action(self.scene, self.armature, self.action)

        self.assertEqual(clip["name"], self.action.name)
        self.assertEqual(clip["fps"], 60)
        self.assertEqual(clip["frames"], 5)
        self.assertEqual(len(clip["tracks"]["Root"]["q"]), 5)
        self.assertEqual(len(clip["tracks"]["Root"]["p"]), 5)
        self.assertAlmostEqual(clip["tracks"]["Root"]["p"][-1][0], 1.0, places=4)
        self.assertAlmostEqual(clip["tracks"]["Root"]["q"][-1][3], math.sqrt(0.5), places=4)

    def test_exports_selected_action_from_local_glb(self):
        action_name = self.action.name
        mesh = bpy.data.meshes.new("TestMesh")
        mesh.from_pydata([(0, 0, 0), (0.1, 0, 0), (0, 0.1, 0)], [], [(0, 1, 2)])
        mesh_object = bpy.data.objects.new("TestMesh", mesh)
        self.scene.collection.objects.link(mesh_object)
        mesh_object.parent = self.armature
        group = mesh_object.vertex_groups.new(name="Root")
        group.add([0, 1, 2], 1.0, "REPLACE")
        modifier = mesh_object.modifiers.new("Armature", "ARMATURE")
        modifier.object = self.armature

        with tempfile.TemporaryDirectory() as temp_dir:
            source = os.path.join(temp_dir, "synthetic.glb")
            output = os.path.join(temp_dir, "clips")
            bpy.ops.object.select_all(action="DESELECT")
            self.armature.select_set(True)
            mesh_object.select_set(True)
            bpy.context.view_layer.objects.active = self.armature
            bpy.ops.export_scene.gltf(
                filepath=source,
                export_format="GLB",
                use_selection=True,
                export_animations=True,
                export_skins=True,
            )

            armature_data = self.armature.data
            bpy.data.objects.remove(mesh_object, do_unlink=True)
            bpy.data.meshes.remove(mesh)
            bpy.data.objects.remove(self.armature, do_unlink=True)
            bpy.data.armatures.remove(armature_data)
            bpy.data.actions.remove(self.action)
            self.armature = None
            self.action = None

            written = converter.export_actions(
                source, output, [action_name], armature_name="ConverterTestRig"
            )
            self.assertEqual(len(written), 1)
            with open(written[0][0], encoding="utf-8") as clip_file:
                clip = json.load(clip_file)
            self.assertEqual(clip["fps"], 60)
            self.assertEqual(clip["frames"], 5)
            self.assertIn("Root", clip["tracks"])

    def tearDown(self):
        if self.armature is not None:
            armature_data = self.armature.data
            bpy.data.objects.remove(self.armature, do_unlink=True)
            bpy.data.armatures.remove(armature_data)
        if self.action is not None:
            bpy.data.actions.remove(self.action)


sys.argv = [sys.argv[0]]
result = unittest.main(exit=False)
if not result.result.wasSuccessful():
    raise SystemExit(1)
