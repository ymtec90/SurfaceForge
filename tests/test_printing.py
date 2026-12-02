# SPDX-License-Identifier: GPL-3.0-or-later
"""Integration tests for Printer Profiles, bmesh Manifold validation, Auto-Repair, and STL/OBJ/3MF export."""

from __future__ import annotations

import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import bmesh
import bpy

import surfaceforge
from surfaceforge.nodes.master import sync_surfaceforge_node_tree
from surfaceforge.printing.export_pipeline import bake_copy_to_scene, export_object
from surfaceforge.printing.profiles import PRINTER_PROFILES, apply_printer_profile
from surfaceforge.printing.validator import auto_repair_bmesh, validate_evaluated_object
from tests.fixtures.meshes import (
    clear_scene,
    create_cube_mm,
    create_inverted_normal_cube,
    create_open_non_manifold_cube,
)


class TestPrintingAndExport(unittest.TestCase):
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

    def test_printer_profiles(self) -> None:
        self.assertIn("FDM_STANDARD", PRINTER_PROFILES)
        self.assertIn("FDM_FINE", PRINTER_PROFILES)
        self.assertIn("RESIN_SLA", PRINTER_PROFILES)
        self.assertIn("CUSTOM", PRINTER_PROFILES)

        cube = create_cube_mm("ProfCube", size_mm=40.0)
        apply_printer_profile(cube, "RESIN_SLA")
        self.assertAlmostEqual(cube.surfaceforge.target_edge_mm, 0.05, places=3)
        self.assertAlmostEqual(cube.surfaceforge.overhang_angle_deg, 55.0, places=1)

    def test_manifold_validator_and_auto_repair(self) -> None:
        clean = create_cube_mm("CleanManifold", size_mm=40.0)
        rep_clean = validate_evaluated_object(clean, bpy.context.scene)
        self.assertTrue(rep_clean.is_manifold)
        self.assertFalse(rep_clean.inverted_normals)
        self.assertAlmostEqual(rep_clean.dimensions_mm[0], 40.0, delta=0.1)

        open_cube = create_open_non_manifold_cube("OpenCube")
        rep_open = validate_evaluated_object(open_cube, bpy.context.scene)
        self.assertFalse(rep_open.is_manifold)
        self.assertEqual(rep_open.boundary_edges, 4)

        inv_cube = create_inverted_normal_cube("InvCube")
        rep_inv = validate_evaluated_object(inv_cube, bpy.context.scene)
        self.assertTrue(rep_inv.inverted_normals)

        bm = bmesh.new()
        try:
            bm.from_mesh(inv_cube.data)
            stats = auto_repair_bmesh(bm)
            self.assertGreater(stats["flipped_normals"], 0)
            self.assertGreater(bm.calc_volume(signed=True), 0.0)
        finally:
            bm.free()

    def test_non_destructive_export_3mf_stl_obj_and_decimate(self) -> None:
        cube = create_cube_mm("ExportCube", size_mm=50.0, subdivisions=6)
        orig_vert_count = len(cube.data.vertices)
        sf = cube.surfaceforge
        sf.enabled = True
        sf.preview_mode = "SHADER"
        sf.prep_mode = "SUBDIVIDE_SIMPLE"
        sf.subdiv_levels = 1
        layer = sf.layers.add()
        layer.preset_id = "diamond_knurling"
        layer.depth_mm = 0.40
        sync_surfaceforge_node_tree(cube, bpy.context.scene)

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            p_3mf = out_dir / "model.3mf"
            p_3mf_dec = out_dir / "model_dec.3mf"
            p_stl = out_dir / "model.stl"
            p_obj = out_dir / "model.obj"

            rep_3mf = export_object(cube, bpy.context.scene, str(p_3mf), "3MF")
            rep_dec = export_object(
                cube,
                bpy.context.scene,
                str(p_3mf_dec),
                "3MF",
                apply_decimate=True,
                decimate_ratio=0.40,
            )
            export_object(cube, bpy.context.scene, str(p_stl), "STL")
            export_object(cube, bpy.context.scene, str(p_obj), "OBJ")

            self.assertTrue(p_3mf.is_file() and p_3mf.stat().st_size > 500)
            self.assertTrue(p_stl.is_file() and p_stl.stat().st_size > 500)
            self.assertTrue(p_obj.is_file() and p_obj.stat().st_size > 500)
            self.assertLess(rep_dec.triangle_count, rep_3mf.triangle_count)

            # Inspect 3MF core XML spec compliance & exact mm bounding box
            with zipfile.ZipFile(p_3mf, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("[Content_Types].xml", names)
                self.assertIn("_rels/.rels", names)
                self.assertIn("3D/3dmodel.model", names)
                root = ET.fromstring(zf.read("3D/3dmodel.model"))
                self.assertEqual(root.attrib.get("unit"), "millimeter")
                ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
                xs = [float(v.attrib["x"]) for v in root.findall(".//m:vertex", ns)]
                ys = [float(v.attrib["y"]) for v in root.findall(".//m:vertex", ns)]
                zs = [float(v.attrib["z"]) for v in root.findall(".//m:vertex", ns)]
                self.assertAlmostEqual(max(xs) - min(xs), 50.0, delta=1.5)
                self.assertAlmostEqual(max(ys) - min(ys), 50.0, delta=1.5)
                self.assertAlmostEqual(max(zs) - min(zs), 50.0, delta=1.5)

        # Original object must remain completely untouched and still in SHADER mode
        self.assertEqual(len(cube.data.vertices), orig_vert_count)
        self.assertEqual(cube.surfaceforge.preview_mode, "SHADER")

    def test_bake_copy_to_scene(self) -> None:
        cube = create_cube_mm("SrcBake", size_mm=30.0, subdivisions=3)
        orig_verts = len(cube.data.vertices)
        cube.surfaceforge.enabled = True
        cube.surfaceforge.prep_mode = "SUBDIVIDE_SIMPLE"
        cube.surfaceforge.subdiv_levels = 1
        cube.surfaceforge.layers.add()
        sync_surfaceforge_node_tree(cube, bpy.context.scene)

        baked = bake_copy_to_scene(cube, bpy.context.scene, hide_original=True)
        self.assertEqual(len(baked.modifiers), 0)
        self.assertGreater(len(baked.data.vertices), orig_verts)
        self.assertEqual(len(cube.data.vertices), orig_verts)
        self.assertIn("SurfaceForge", cube.modifiers)
