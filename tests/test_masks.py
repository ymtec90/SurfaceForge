# SPDX-License-Identifier: GPL-3.0-or-later
"""Integration tests for 3D Print Protections (Base Z, Overhangs, Sharp Edges) & manual masks."""

from __future__ import annotations

import math
import unittest

import bpy

import surfaceforge
from surfaceforge.core.units import blender_units_to_mm
from surfaceforge.nodes.master import sync_surfaceforge_node_tree
from tests.fixtures.meshes import clear_scene, create_cube_mm, create_overhang_wedge_mm


def _eval_mesh(obj):
    deps = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(deps)
    return ev, ev.to_mesh()


class TestMasks(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        surfaceforge.register()

    @classmethod
    def tearDownClass(cls) -> None:
        clear_scene()
        surfaceforge.unregister()

    def setUp(self) -> None:
        clear_scene()
        bpy.context.scene.unit_settings.scale_length = 1.0

    def test_base_z_protection_keeps_bottom_flat(self) -> None:
        cube = create_cube_mm("BaseCube", size_mm=40.0, subdivisions=10)
        sf = cube.surfaceforge
        sf.enabled = True
        sf.preview_mode = "PRINT"
        sf.prep_mode = "NONE"
        sf.protect_base_z = True
        sf.base_margin_mm = 2.0
        sf.base_feather_mm = 1.0
        sf.protect_overhangs = False
        sf.protect_sharp_edges = False

        layer = sf.layers.add()
        layer.preset_id = "classic_fuzzy_skin"
        layer.depth_mm = 0.60
        layer.scale_mm = 2.0
        sync_surfaceforge_node_tree(cube, bpy.context.scene)

        orig_coords = [(v.co.x, v.co.y, v.co.z) for v in cube.data.vertices]
        z_min_bu = min(c[2] for c in orig_coords)

        ev, mesh = _eval_mesh(cube)
        try:
            bottom_deltas = []
            top_deltas = []
            for idx, v in enumerate(mesh.vertices):
                ox, oy, oz = orig_coords[idx]
                delta = math.sqrt((v.co.x - ox) ** 2 + (v.co.y - oy) ** 2 + (v.co.z - oz) ** 2)
                z_rel_mm = blender_units_to_mm(oz - z_min_bu, bpy.context.scene)
                if z_rel_mm <= 1.99:
                    bottom_deltas.append(delta)
                elif z_rel_mm >= 39.9:
                    top_deltas.append(delta)

            self.assertGreater(len(bottom_deltas), 10)
            self.assertLess(
                max(bottom_deltas), 1e-6, "Vertices inside Base Margin must have zero displacement"
            )
            self.assertGreater(
                max(top_deltas), 1e-4, "Top vertices outside Base Margin must displace"
            )
        finally:
            ev.to_mesh_clear()

    def test_overhang_protection_attenuates_steep_downward_faces(self) -> None:
        block = create_overhang_wedge_mm("OHBlock", overhang_from_vertical_deg=65.0)
        sf = block.surfaceforge
        sf.enabled = True
        sf.preview_mode = "PRINT"
        sf.prep_mode = "NONE"
        sf.protect_base_z = False
        sf.protect_overhangs = True
        sf.overhang_angle_deg = 45.0
        sf.overhang_feather_deg = 5.0
        sf.protect_sharp_edges = False

        layer = sf.layers.add()
        layer.preset_id = "square_grid_emboss"
        layer.depth_mm = 0.50
        layer.scale_mm = 4.0
        sync_surfaceforge_node_tree(block, bpy.context.scene)

        orig_verts = list(block.data.vertices)
        ev, mesh = _eval_mesh(block)
        try:
            down_deltas = []
            up_deltas = []
            for idx, v in enumerate(mesh.vertices):
                ov = orig_verts[idx]
                delta = (v.co - ov.co).length
                if ov.normal.z < -0.85:
                    down_deltas.append(delta)
                elif ov.normal.z > 0.85:
                    up_deltas.append(delta)

            self.assertGreater(len(down_deltas), 5)
            self.assertGreater(len(up_deltas), 5)
            self.assertLess(
                max(down_deltas), 1e-6, "Steep downward overhang faces must be protected"
            )
            self.assertGreater(max(up_deltas), 1e-4, "Upward faces must still displace")
        finally:
            ev.to_mesh_clear()

    def test_sharp_edge_protection_attenuates_corners(self) -> None:
        cube = create_cube_mm("EdgeCube", size_mm=40.0, subdivisions=10)
        sf = cube.surfaceforge
        sf.enabled = True
        sf.preview_mode = "PRINT"
        sf.prep_mode = "NONE"
        sf.protect_base_z = False
        sf.protect_overhangs = False
        sf.protect_sharp_edges = True
        sf.sharp_edge_angle_deg = 35.0
        sf.sharp_edge_buffer_mm = 1.0

        layer = sf.layers.add()
        layer.preset_id = "classic_fuzzy_skin"
        layer.depth_mm = 0.50
        sync_surfaceforge_node_tree(cube, bpy.context.scene)

        orig_verts = list(cube.data.vertices)
        ev, mesh = _eval_mesh(cube)
        try:
            # Corner vertices sit on 90-degree edges where |x|, |y|, |z| are all near 0.02 BU
            corner_deltas = []
            center_face_deltas = []
            for idx, v in enumerate(mesh.vertices):
                ov = orig_verts[idx]
                delta = (v.co - ov.co).length
                near_bounds = sum(
                    1 for c in (abs(ov.co.x), abs(ov.co.y), abs(ov.co.z)) if abs(c - 0.02) < 1e-5
                )
                if near_bounds >= 2:
                    corner_deltas.append(delta)
                elif (
                    near_bounds == 1
                    and max(abs(ov.co.x), abs(ov.co.y), abs(ov.co.z)) > 0.019
                    and (abs(ov.co.x) < 0.01 and abs(ov.co.y) < 0.01)
                ):
                    center_face_deltas.append(delta)

            self.assertGreater(len(corner_deltas), 4)
            self.assertLess(
                max(corner_deltas), 1e-5, "Sharp 90-degree cube edges must be protected"
            )
            if center_face_deltas:
                self.assertGreater(max(center_face_deltas), 1e-5)
        finally:
            ev.to_mesh_clear()

    def test_manual_masks_and_preview_mask_mode(self) -> None:
        cube = create_cube_mm("MaskCube", size_mm=40.0, subdivisions=6)
        sf = cube.surfaceforge
        sf.enabled = True
        sf.preview_mode = "PRINT"
        sf.prep_mode = "NONE"
        sf.protect_base_z = False
        sf.protect_overhangs = False
        sf.protect_sharp_edges = False
        layer = sf.layers.add()
        layer.preset_id = "diamond_knurling"
        layer.depth_mm = 0.40

        # Quick Mask Brush operator
        res = bpy.ops.surfaceforge.quick_mask_brush()
        self.assertEqual(res, {"FINISHED"})
        self.assertEqual(layer.mask_type, "VERTEX_GROUP")
        self.assertTrue(bool(layer.mask_vertex_group))

        # 3D Proximity Empty mask
        empty = bpy.data.objects.new("ProxEmpty", None)
        bpy.context.scene.collection.objects.link(empty)
        layer.mask_type = "PROXIMITY"
        layer.mask_proximity_object = empty
        layer.mask_proximity_radius_mm = 15.0
        layer.mask_invert = True
        sync_surfaceforge_node_tree(cube, bpy.context.scene)

        # Toggle Preview Mask and restore cleanly
        res_pm = bpy.ops.surfaceforge.toggle_preview_mask()
        self.assertEqual(res_pm, {"FINISHED"})
        self.assertTrue(sf.preview_mask_mode)
        self.assertGreater(len(cube.data.materials), 0)

        bpy.ops.surfaceforge.toggle_preview_mask()
        self.assertFalse(sf.preview_mask_mode)
        self.assertEqual(len(cube.data.materials), 0)
