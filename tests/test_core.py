# SPDX-License-Identifier: GPL-3.0-or-later
"""Unit tests for core units, scale compensation, vertex budget, versioning, and release scripts."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import bpy

import surfaceforge
from surfaceforge.core.units import (
    DEFAULT_MAX_SAFE_VERTICES,
    blender_units_to_mm,
    check_vertex_budget,
    estimate_vertex_count,
    get_scale_compensation_vector,
    has_unapplied_scale,
    mm_to_blender_units,
)
from surfaceforge.core.versioning import (
    CURRENT_NODE_VERSION,
    NODE_VERSION_PROP,
    get_node_group_version,
    migrate_object_if_needed,
    needs_migration,
)
from surfaceforge.nodes.master import sync_surfaceforge_node_tree
from tests.fixtures.meshes import clear_scene, create_cube_mm


class TestCore(unittest.TestCase):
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

    def test_unit_conversions_multiple_scales(self) -> None:
        scene = bpy.context.scene
        for unit_scale in (1.0, 0.01, 0.001):
            scene.unit_settings.scale_length = unit_scale
            bu = mm_to_blender_units(25.0, scene)
            mm_back = blender_units_to_mm(bu, scene)
            self.assertAlmostEqual(mm_back, 25.0, places=5)
            # In meters (scale_length=1.0), 25 mm == 0.025 BU; in mm (scale_length=0.001), 25 mm == 25.0 BU
            expected_bu = 0.025 / unit_scale
            self.assertAlmostEqual(bu, expected_bu, places=5)

    def test_non_uniform_scale_compensation(self) -> None:
        cube = create_cube_mm("ScaleCube", size_mm=20.0)
        self.assertFalse(has_unapplied_scale(cube))
        cube.scale = (2.0, 1.0, 0.5)
        bpy.context.view_layer.update()
        self.assertTrue(has_unapplied_scale(cube))
        cx, cy, cz = get_scale_compensation_vector(cube)
        self.assertAlmostEqual(cx, 0.5, places=4)
        self.assertAlmostEqual(cy, 1.0, places=4)
        self.assertAlmostEqual(cz, 2.0, places=4)

    def test_vertex_budget_guardrail(self) -> None:
        cube = create_cube_mm("BudgetCube", size_mm=200.0)
        est = estimate_vertex_count(
            cube,
            bpy.context.scene,
            prep_mode="VOXEL_REMESH",
            target_edge_mm=0.05,
            subdiv_levels=2,
        )
        self.assertGreater(est, DEFAULT_MAX_SAFE_VERTICES)
        ok, msg = check_vertex_budget(est, DEFAULT_MAX_SAFE_VERTICES)
        self.assertFalse(ok)
        self.assertIn("exceeds", msg)

        ok_low, _ = check_vertex_budget(12_000, DEFAULT_MAX_SAFE_VERTICES)
        self.assertTrue(ok_low)

    def test_node_versioning_and_migration(self) -> None:
        cube = create_cube_mm("MigCube", size_mm=30.0)
        cube.surfaceforge.enabled = True
        layer = cube.surfaceforge.layers.add()
        layer.preset_id = "hexagon_grip"
        layer.depth_mm = 0.42
        mod = sync_surfaceforge_node_tree(cube, bpy.context.scene)
        ng = mod.node_group
        self.assertEqual(get_node_group_version(ng), CURRENT_NODE_VERSION)
        self.assertFalse(needs_migration(ng))

        # Simulate opening an older .blend scene
        ng[NODE_VERSION_PROP] = 0
        self.assertTrue(needs_migration(ng))
        migrated = migrate_object_if_needed(
            cube, bpy.context.scene, rebuild_fn=sync_surfaceforge_node_tree
        )
        self.assertTrue(migrated)
        self.assertEqual(
            get_node_group_version(cube.modifiers["SurfaceForge"].node_group), CURRENT_NODE_VERSION
        )
        self.assertEqual(cube.surfaceforge.layers[0].preset_id, "hexagon_grip")
        self.assertAlmostEqual(cube.surfaceforge.layers[0].depth_mm, 0.42, places=3)

    def test_extract_changelog_manifest_validation(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        script = repo_root / "scripts" / "extract_changelog.py"
        manifest = repo_root / "surfaceforge" / "blender_manifest.toml"
        proc = subprocess.run(
            [sys.executable, str(script), "--validate-manifest-only", "--manifest", str(manifest)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)

        # Also check mismatch failure
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "notes.md"
            bad = subprocess.run(
                [
                    sys.executable,
                    str(script),
                    "--tag",
                    "v9.9.9",
                    "--manifest",
                    str(manifest),
                    "--require-manifest",
                    "--output",
                    str(out),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(bad.returncode, 0)
