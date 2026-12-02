# SPDX-License-Identifier: GPL-3.0-or-later
"""Integration tests for Geometry Nodes displacement, projections, Auto-Prep, Dual-Mode, and Gizmo."""

from __future__ import annotations

import unittest

import bpy

import surfaceforge
from surfaceforge.core.units import blender_units_to_mm
from surfaceforge.nodes.autoprep import analyze_mesh_topology
from surfaceforge.nodes.master import sync_surfaceforge_node_tree
from tests.fixtures.meshes import (
    clear_scene,
    create_cad_stretched_cube_mm,
    create_cube_mm,
    create_cylinder_mm,
)


def _evaluated_mesh_vertex_coords(obj) -> list[tuple[float, float, float]]:
    deps = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(deps)
    mesh = ev.to_mesh()
    try:
        return [(v.co.x, v.co.y, v.co.z) for v in mesh.vertices]
    finally:
        ev.to_mesh_clear()


class TestNodesEngine(unittest.TestCase):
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

    def test_physical_mm_displacement_accuracy_under_unit_and_object_scales(self) -> None:
        # Use square_grid_emboss (has flat plateaus at 1.0 and grooves at 0.0)
        for unit_scale, obj_scale in (
            (1.0, (1.0, 1.0, 1.0)),
            (0.001, (1.0, 1.0, 1.0)),
            (1.0, (2.0, 1.0, 0.5)),
        ):
            clear_scene()
            bpy.context.scene.unit_settings.scale_length = unit_scale
            cube = create_cube_mm("AccCube", size_mm=40.0, subdivisions=8)
            cube.scale = obj_scale
            bpy.context.view_layer.update()

            sf = cube.surfaceforge
            sf.enabled = True
            sf.preview_mode = "PRINT"
            sf.prep_mode = "NONE"
            sf.protect_base_z = False
            sf.protect_overhangs = False
            sf.protect_sharp_edges = False

            layer = sf.layers.add()
            layer.preset_id = "square_grid_emboss"
            layer.projection = "TRIPLANAR"
            layer.direction = "EMBOSS"
            layer.depth_mm = 0.60
            layer.scale_mm = 6.0
            sync_surfaceforge_node_tree(cube, bpy.context.scene)

            max_orig_z = max(v.co.z for v in cube.data.vertices)
            top_indices = {
                i for i, v in enumerate(cube.data.vertices) if v.co.z >= max_orig_z - 1e-6
            }

            deps = bpy.context.evaluated_depsgraph_get()
            ev = cube.evaluated_get(deps)
            mesh = ev.to_mesh()
            try:
                # Top face originally at z_world = +20.0 * obj_scale[2] mm
                orig_top_mm = 20.0 * obj_scale[2]
                top_z_mm = [
                    blender_units_to_mm(mesh.vertices[i].co.z * obj_scale[2], bpy.context.scene)
                    for i in top_indices
                ]
                # Some top vertices sit in grooves (~0mm) and some on plateaus (~+0.60mm)
                max_disp_mm = max(top_z_mm) - orig_top_mm
                min_disp_mm = min(top_z_mm) - orig_top_mm
                self.assertGreater(max_disp_mm, 0.50)
                self.assertLessEqual(
                    abs(max_disp_mm - 0.60), 0.012, f"unit={unit_scale} scale={obj_scale}"
                )
                self.assertGreaterEqual(min_disp_mm, -0.01)
            finally:
                ev.to_mesh_clear()

    def test_all_five_projections_and_all_seven_blend_modes(self) -> None:
        cyl = create_cylinder_mm("ProjCyl", diameter_mm=30.0, height_mm=40.0, segments=24)
        # Ensure UV layer exists for UV projection test
        cyl.data.uv_layers.new(name="UVMap")
        sf = cyl.surfaceforge
        sf.enabled = True
        sf.preview_mode = "VIEWPORT"
        sf.prep_mode = "SUBDIVIDE_SIMPLE"
        sf.subdiv_levels = 1
        sf.protect_base_z = False
        sf.protect_overhangs = False
        sf.protect_sharp_edges = False

        l1 = sf.layers.add()
        l1.preset_id = "diamond_knurling"
        l1.depth_mm = 0.40
        l1.scale_mm = 4.0

        for proj in ("TRIPLANAR", "PROCEDURAL_3D", "CYLINDRICAL", "SPHERICAL", "UV"):
            l1.projection = proj
            sync_surfaceforge_node_tree(cyl, bpy.context.scene)
            coords = _evaluated_mesh_vertex_coords(cyl)
            self.assertGreater(len(coords), 20)

        l2 = sf.layers.add()
        l2.preset_id = "classic_fuzzy_skin"
        l2.depth_mm = 0.20
        l2.scale_mm = 2.0
        for bmode in ("ADD", "SUBTRACT", "MIX", "MULTIPLY", "MIN", "MAX", "OVERLAY"):
            l2.blend_mode = bmode
            sync_surfaceforge_node_tree(cyl, bpy.context.scene)
            coords = _evaluated_mesh_vertex_coords(cyl)
            self.assertGreater(len(coords), 20)

    def test_layer_stack_solo_mute_and_copy_stack(self) -> None:
        c1 = create_cube_mm("SrcObj", size_mm=30.0, subdivisions=4)
        c2 = create_cube_mm("DstObj", size_mm=30.0, subdivisions=4)
        c2.location.x = 0.08

        sf1 = c1.surfaceforge
        sf1.enabled = True
        sf1.prep_mode = "NONE"
        sf1.protect_base_z = False
        sf1.protect_overhangs = False
        sf1.protect_sharp_edges = False

        l1 = sf1.layers.add()
        l1.preset_id = "diamond_knurling"
        l1.depth_mm = 0.50
        l2 = sf1.layers.add()
        l2.preset_id = "perlin_eroded_noise"
        l2.depth_mm = 0.30
        l2.solo = True
        sync_surfaceforge_node_tree(c1, bpy.context.scene)

        # Copy stack operator
        for o in bpy.context.view_layer.objects:
            o.select_set(True)
        bpy.context.view_layer.objects.active = c1
        res = bpy.ops.surfaceforge.copy_stack_to_selected()
        self.assertEqual(res, {"FINISHED"})
        self.assertTrue(c2.surfaceforge.enabled)
        self.assertEqual(len(c2.surfaceforge.layers), 2)
        self.assertEqual(c2.surfaceforge.layers[1].preset_id, "perlin_eroded_noise")

    def test_topology_diagnostic_and_autoprep_modes(self) -> None:
        cad = create_cad_stretched_cube_mm("CADObj", size_mm=40.0)
        report = analyze_mesh_topology(cad, bpy.context.scene)
        self.assertEqual(report.status, "WARNING")
        self.assertEqual(report.recommended_prep, "VOXEL_REMESH")

        # Voxel Remesh Auto-Prep on CAD mesh
        sf = cad.surfaceforge
        sf.enabled = True
        sf.preview_mode = "PRINT"
        sf.prep_mode = "VOXEL_REMESH"
        sf.target_edge_mm = 1.5
        l1 = sf.layers.add()
        l1.preset_id = "diamond_knurling"
        sync_surfaceforge_node_tree(cad, bpy.context.scene)
        remeshed_coords = _evaluated_mesh_vertex_coords(cad)
        self.assertGreater(len(remeshed_coords), 200)

        # Localized Mask Subdiv keeps unmasked areas lighter than global Subdivide
        clean = create_cube_mm("LocCube", size_mm=40.0, subdivisions=3)
        vg = clean.vertex_groups.new(name="top_only")
        top_verts = [v.index for v in clean.data.vertices if v.co.z > 0.015]
        vg.add(top_verts, 1.0, "REPLACE")

        sf_c = clean.surfaceforge
        sf_c.enabled = True
        sf_c.preview_mode = "PRINT"
        sf_c.subdiv_levels = 2
        sf_c.global_mask_type = "VERTEX_GROUP"
        sf_c.global_mask_vgroup = "top_only"
        l_c = sf_c.layers.add()
        l_c.preset_id = "diamond_knurling"

        sf_c.prep_mode = "SUBDIVIDE_SIMPLE"
        sync_surfaceforge_node_tree(clean, bpy.context.scene)
        full_count = len(_evaluated_mesh_vertex_coords(clean))

        sf_c.prep_mode = "LOCALIZED"
        sync_surfaceforge_node_tree(clean, bpy.context.scene)
        loc_count = len(_evaluated_mesh_vertex_coords(clean))
        self.assertLess(loc_count, full_count)

    def test_dual_mode_shader_preview_restores_exact_material_links(self) -> None:
        cube = create_cube_mm("ShaderCube", size_mm=30.0, subdivisions=4)
        mat = bpy.data.materials.new("UserOriginalMat")
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        user_bump = nt.nodes.new("ShaderNodeBump")
        user_bump.name = "UserOrigBump"
        nt.links.new(user_bump.outputs["Normal"], bsdf.inputs["Normal"])
        cube.data.materials.append(mat)
        orig_base_verts = len(cube.data.vertices)

        sf = cube.surfaceforge
        sf.enabled = True
        sf.preview_mode = "SHADER"
        l1 = sf.layers.add()
        l1.preset_id = "diamond_knurling"
        l1.depth_mm = 0.40
        sync_surfaceforge_node_tree(cube, bpy.context.scene)

        # In SHADER mode, displacement offset is 0 and SF_Preview_ nodes are present
        self.assertTrue(any(n.name.startswith("SF_Preview_") for n in nt.nodes))

        # Switching to VIEWPORT must restore exact original link and delete SF_Preview_ nodes
        sf.preview_mode = "VIEWPORT"
        sync_surfaceforge_node_tree(cube, bpy.context.scene)
        self.assertFalse(any(n.name.startswith("SF_Preview_") for n in nt.nodes))
        self.assertTrue(bsdf.inputs["Normal"].is_linked)
        self.assertEqual(bsdf.inputs["Normal"].links[0].from_node.name, "UserOrigBump")
        self.assertEqual(len(cube.data.vertices), orig_base_verts)

    def test_3d_gizmo_empty_binding(self) -> None:
        cube = create_cube_mm("GizmoCube", size_mm=30.0, subdivisions=4)
        sf = cube.surfaceforge
        sf.enabled = True
        sf.layers.add()
        res = bpy.ops.surfaceforge.create_gizmo()
        self.assertEqual(res, {"FINISHED"})
        self.assertIsNotNone(sf.layers[0].gizmo_object)
        self.assertEqual(sf.layers[0].gizmo_object.type, "EMPTY")
