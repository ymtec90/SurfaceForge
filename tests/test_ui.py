# SPDX-License-Identifier: GPL-3.0-or-later
"""Headless UI registration, preview lifecycle, Asset Browser FileHandler, and i18n tests."""

from __future__ import annotations

import unittest
from types import SimpleNamespace

import bpy

import surfaceforge
from surfaceforge.core.properties import (
    SURFACEFORGE_PG_preferences,
    suspend_property_updates,
)
from surfaceforge.i18n.translations import TRANSLATIONS_DICT
from surfaceforge.ui.previews import get_thumbnail_items, preview_collections
from tests.fixtures.meshes import clear_scene, create_cube_mm


class _StrictOperatorProps:
    """Validate operator property assignments against Blender's live operator RNA."""

    def __init__(self, op_id: str, valid_props: set[str], assigned: dict[str, object]) -> None:
        object.__setattr__(self, "_op_id", op_id)
        object.__setattr__(self, "_valid_props", valid_props)
        object.__setattr__(self, "_assigned", assigned)

    def __setattr__(self, name: str, value: object) -> None:
        valid_props = object.__getattribute__(self, "_valid_props")
        if name not in valid_props:
            op_id = object.__getattribute__(self, "_op_id")
            raise AttributeError(f"Operator '{op_id}' has no RNA property '{name}'")
        object.__getattribute__(self, "_assigned")[name] = value


class _StrictUILayout:
    """Strict mock of ``bpy.types.UILayout`` backed by Blender's ``UILayout.bl_rna``."""

    def __init__(
        self,
        ui_props: set[str],
        ui_funcs: dict[str, set[str]],
        valid_icons: set[str],
        recorded_ops: list[tuple[str, dict[str, object], dict[str, object]]],
    ) -> None:
        object.__setattr__(self, "_ui_props", ui_props)
        object.__setattr__(self, "_ui_funcs", ui_funcs)
        object.__setattr__(self, "_valid_icons", valid_icons)
        object.__setattr__(self, "_recorded_ops", recorded_ops)

    def __setattr__(self, name: str, value: object) -> None:
        ui_props = object.__getattribute__(self, "_ui_props")
        if name not in ui_props:
            raise AttributeError(f"'UILayout' object has no attribute '{name}'")

    def __getattr__(self, name: str) -> object:
        ui_props = object.__getattribute__(self, "_ui_props")
        if name in ui_props:
            return None
        ui_funcs = object.__getattribute__(self, "_ui_funcs")
        if name not in ui_funcs:
            raise AttributeError(f"'UILayout' object has no attribute '{name}'")

        params = ui_funcs[name]
        valid_icons = object.__getattribute__(self, "_valid_icons")
        recorded_ops = object.__getattribute__(self, "_recorded_ops")

        def _invoke(*args: object, **kwargs: object) -> object:
            for key, val in kwargs.items():
                if key not in params:
                    raise TypeError(f"UILayout.{name}() got unexpected keyword argument '{key}'")
                if key == "icon" and val not in valid_icons:
                    raise ValueError(f"Invalid icon '{val}' in UILayout.{name}()")

            if name == "operator":
                op_id = str(args[0])
                cat, op_name = op_id.split(".", 1)
                op_fn = getattr(getattr(bpy.ops, cat), op_name)
                rna = op_fn.get_rna_type()
                assigned: dict[str, object] = {}
                recorded_ops.append((op_id, dict(kwargs), assigned))
                return _StrictOperatorProps(op_id, set(rna.properties.keys()), assigned)

            if name in {"prop", "template_icon_view"}:
                data, prop_name = args[0], str(args[1])
                if prop_name not in data.bl_rna.properties:
                    raise AttributeError(f"{type(data).__name__} has no RNA property '{prop_name}'")

            if name == "prop_search":
                data, prop_name, sdata, sprop = args[0], str(args[1]), args[2], str(args[3])
                if prop_name not in data.bl_rna.properties:
                    raise AttributeError(f"{type(data).__name__} has no RNA property '{prop_name}'")
                if sprop not in sdata.bl_rna.properties:
                    raise AttributeError(f"{type(sdata).__name__} has no RNA property '{sprop}'")

            if name == "template_list":
                ul_name = str(args[0])
                if not hasattr(bpy.types, ul_name):
                    raise AttributeError(f"UIList '{ul_name}' is not registered")

            return _StrictUILayout(ui_props, ui_funcs, valid_icons, recorded_ops)

        return _invoke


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

    def test_all_panels_and_uilist_draw_against_uilayout_rna(self) -> None:
        surfaceforge.register()
        try:
            ui_rna = bpy.types.UILayout.bl_rna
            ui_props = set(ui_rna.properties.keys())
            ui_funcs = {
                fn.identifier: {param.identifier for param in fn.parameters}
                for fn in ui_rna.functions
            }
            valid_icons = set(ui_rna.functions["label"].parameters["icon"].enum_items.keys())

            def make_layout(
                recorded_ops: list[tuple[str, dict[str, object], dict[str, object]]] | None = None,
            ) -> _StrictUILayout:
                ops_log = recorded_ops if recorded_ops is not None else []
                return _StrictUILayout(ui_props, ui_funcs, valid_icons, ops_log)

            cube = create_cube_mm("DrawAuditCube", size_mm=20.0)
            sf = cube.surfaceforge
            ctx = SimpleNamespace(
                object=cube,
                scene=bpy.context.scene,
                view_layer=bpy.context.view_layer,
            )

            # Disabled state & 0 layers
            bpy.types.SURFACEFORGE_PT_main.draw(SimpleNamespace(layout=make_layout()), ctx)
            bpy.types.SURFACEFORGE_PT_layers.draw(SimpleNamespace(layout=make_layout()), ctx)

            # Enable & populate initial layer
            self.assertEqual(bpy.ops.surfaceforge.enable(), {"FINISHED"})
            layer = sf.layers[0]

            with suspend_property_updates():
                # SURFACEFORGE_PT_main: unapplied scale, preview modes, prep modes, vertex budget
                cube.scale = (2.0, 1.0, 1.0)
                bpy.context.view_layer.update()
                sf.estimated_print_verts = sf.max_safe_vertices + 1

                for mode in ("SHADER", "VIEWPORT", "PRINT"):
                    sf.preview_mode = mode
                    for prep in (
                        "NONE",
                        "SUBDIVIDE_SIMPLE",
                        "SUBDIVIDE_CATMULL",
                        "VOXEL_REMESH",
                        "LOCALIZED",
                    ):
                        sf.prep_mode = prep
                        recorded: list[tuple[str, dict[str, object], dict[str, object]]] = []
                        bpy.types.SURFACEFORGE_PT_main.draw(
                            SimpleNamespace(layout=make_layout(recorded)), ctx
                        )
                        mode_calls = [
                            (kwargs, assigned)
                            for op_id, kwargs, assigned in recorded
                            if op_id == "surfaceforge.set_preview_mode"
                        ]
                        self.assertEqual(len(mode_calls), 3)
                        for kwargs, assigned in mode_calls:
                            expected_depress = assigned["mode"] == mode
                            self.assertEqual(kwargs.get("depress"), expected_depress)

                # SURFACEFORGE_PT_layers with populated stack
                bpy.types.SURFACEFORGE_PT_layers.draw(SimpleNamespace(layout=make_layout()), ctx)

                # SURFACEFORGE_PT_layer_settings across projections, directions, source_types
                for proj in ("TRIPLANAR", "PROCEDURAL_3D", "CYLINDRICAL", "SPHERICAL", "UV"):
                    layer.projection = proj
                    bpy.types.SURFACEFORGE_PT_layer_settings.draw(
                        SimpleNamespace(layout=make_layout()), ctx
                    )
                for direction in ("EMBOSS", "DEBOSS", "CENTERED"):
                    layer.direction = direction
                    bpy.types.SURFACEFORGE_PT_layer_settings.draw(
                        SimpleNamespace(layout=make_layout()), ctx
                    )
                for source_type in ("PROCEDURAL", "HEIGHTMAP"):
                    layer.source_type = source_type
                    bpy.types.SURFACEFORGE_PT_layer_settings.draw(
                        SimpleNamespace(layout=make_layout()), ctx
                    )

                # SURFACEFORGE_PT_masks across all mask types & preview_mask_mode states
                for mask_type in (
                    "NONE",
                    "VERTEX_GROUP",
                    "FACE_SET",
                    "FACE_ATTR",
                    "MATERIAL",
                    "PROXIMITY",
                ):
                    layer.mask_type = mask_type
                    sf.global_mask_type = mask_type
                    sf.preview_mask_mode = mask_type != "NONE"
                    bpy.types.SURFACEFORGE_PT_masks.draw(SimpleNamespace(layout=make_layout()), ctx)

                # SURFACEFORGE_PT_export across decimate & manifold states
                for decimate in (False, True):
                    sf.export_decimate_enabled = decimate
                    sf.last_check_manifold = not decimate
                    bpy.types.SURFACEFORGE_PT_export.draw(
                        SimpleNamespace(layout=make_layout()), ctx
                    )

                # SURFACEFORGE_UL_layers across all layout types & mute/solo states
                for layout_type in ("DEFAULT", "COMPACT", "GRID"):
                    for enabled in (True, False):
                        layer.enabled = enabled
                        layer.solo = not enabled
                        bpy.types.SURFACEFORGE_UL_layers.draw_item(
                            SimpleNamespace(layout_type=layout_type),
                            ctx,
                            make_layout(),
                            sf,
                            layer,
                            0,
                            sf,
                            "active_layer_index",
                            0,
                        )

                # SURFACEFORGE_PG_preferences.draw
                prefs_dummy = SimpleNamespace(
                    layout=make_layout(),
                    bl_rna=SURFACEFORGE_PG_preferences.bl_rna,
                )
                SURFACEFORGE_PG_preferences.draw(prefs_dummy, ctx)
        finally:
            surfaceforge.unregister()
            self.assertEqual(len(preview_collections), 0)

    def test_pt_br_translations_populated(self) -> None:
        self.assertIn("pt_BR", TRANSLATIONS_DICT)
        self.assertGreater(len(TRANSLATIONS_DICT["pt_BR"]), 40)
        self.assertIn(("*", "Enable SurfaceForge"), TRANSLATIONS_DICT["pt_BR"])
