# SPDX-License-Identifier: GPL-3.0-or-later
"""Headless UI registration, preview lifecycle, Asset Browser FileHandler, and i18n tests."""

from __future__ import annotations

import unittest

import bpy

import surfaceforge
from surfaceforge.i18n.translations import TRANSLATIONS_DICT
from surfaceforge.ui.previews import get_thumbnail_items, preview_collections
from tests.fixtures.meshes import clear_scene, create_cube_mm


class TestUI(unittest.TestCase):
    def setUp(self) -> None:
        clear_scene()

    def tearDown(self) -> None:
        clear_scene()

    def test_register_unregister_idempotent_and_no_preview_leaks(self) -> None:
        surfaceforge.register()
        surfaceforge.unregister()
        self.assertEqual(len(preview_collections), 0)
        self.assertFalse(hasattr(bpy.types.Object, "surfaceforge"))

        # Re-register and verify all UI classes & dynamic gallery items
        surfaceforge.register()
        try:
            self.assertTrue(hasattr(bpy.types.Object, "surfaceforge"))
            self.assertTrue(hasattr(bpy.types, "SURFACEFORGE_PT_main"))
            self.assertTrue(hasattr(bpy.types, "SURFACEFORGE_PT_layers"))
            self.assertTrue(hasattr(bpy.types, "SURFACEFORGE_PT_layer_settings"))
            self.assertTrue(hasattr(bpy.types, "SURFACEFORGE_PT_masks"))
            self.assertTrue(hasattr(bpy.types, "SURFACEFORGE_PT_export"))
            self.assertTrue(hasattr(bpy.types, "SURFACEFORGE_UL_layers"))
            self.assertTrue(hasattr(bpy.types, "SURFACEFORGE_FH_drop_texture"))

            cube = create_cube_mm("UICube", size_mm=20.0)
            items = get_thumbnail_items(cube.surfaceforge, bpy.context)
            self.assertGreaterEqual(len(items), 42)

            # Enable & Disable operator round-trip
            self.assertEqual(bpy.ops.surfaceforge.enable(), {"FINISHED"})
            self.assertTrue(cube.surfaceforge.enabled)
            self.assertIn("SurfaceForge", cube.modifiers)
            self.assertEqual(bpy.ops.surfaceforge.disable(), {"FINISHED"})
            self.assertFalse(cube.surfaceforge.enabled)
            self.assertNotIn("SurfaceForge", cube.modifiers)
        finally:
            surfaceforge.unregister()
            self.assertEqual(len(preview_collections), 0)

    def test_pt_br_translations_populated(self) -> None:
        self.assertIn("pt_BR", TRANSLATIONS_DICT)
        self.assertGreater(len(TRANSLATIONS_DICT["pt_BR"]), 40)
        self.assertIn(("*", "Enable SurfaceForge"), TRANSLATIONS_DICT["pt_BR"])
