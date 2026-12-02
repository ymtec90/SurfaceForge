# SPDX-License-Identifier: GPL-3.0-or-later
"""Non-destructive export pipeline (STL binary, OBJ, 3MF), Decimate, and Scene Bake."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import bmesh
import bpy
from bpy.props import BoolProperty, EnumProperty, StringProperty
from bpy_extras.io_utils import ExportHelper

from ..core.compat import export_obj_mesh, export_stl_binary
from ..core.properties import suspend_property_updates
from ..core.units import get_scene_unit_scale
from ..nodes.master import sync_surfaceforge_node_tree
from .exporter_3mf import write_3mf_from_bmesh
from .validator import (
    ValidationReport,
    auto_repair_bmesh,
    validate_bmesh,
    validate_evaluated_object,
)


def _ensure_temp_export_object(
    obj: Any,
    scene: Any,
    apply_decimate: bool = False,
    decimate_ratio: float = 0.80,
    auto_repair: bool = False,
    merge_distance_mm: float = 0.001,
) -> tuple[Any, ValidationReport]:
    """Create a temporary world-baked mesh object for export without mutating ``obj``."""
    target_scene = scene or bpy.context.scene
    sf = getattr(obj, "surfaceforge", None)
    orig_mode = sf.preview_mode if sf is not None else "VIEWPORT"
    switched = False
    unit_scale = get_scene_unit_scale(target_scene)

    try:
        if sf is not None and sf.enabled and orig_mode != "PRINT":
            with suspend_property_updates():
                sf.preview_mode = "PRINT"
            sync_surfaceforge_node_tree(obj, target_scene)
            switched = True

        depsgraph = bpy.context.evaluated_depsgraph_get()
        eval_obj = obj.evaluated_get(depsgraph)
        eval_mesh = eval_obj.to_mesh()
        bm = bmesh.new()
        try:
            bm.from_mesh(eval_mesh)
            bm.transform(obj.matrix_world)
            if auto_repair:
                auto_repair_bmesh(
                    bm,
                    merge_distance_mm=merge_distance_mm,
                    unit_scale_length=unit_scale,
                )
            temp_mesh = bpy.data.meshes.new(name=f"SF_ExportTemp_{obj.name}")
            bm.to_mesh(temp_mesh)
        finally:
            bm.free()
            eval_obj.to_mesh_clear()

        temp_obj = bpy.data.objects.new(name=f"SF_ExportTemp_{obj.name}", object_data=temp_mesh)
        target_scene.collection.objects.link(temp_obj)

        if apply_decimate and 0.05 <= float(decimate_ratio) < 0.999:
            dec_mod = temp_obj.modifiers.new(name="SF_ExportDecimate", type="DECIMATE")
            dec_mod.decimate_type = "COLLAPSE"
            dec_mod.ratio = float(decimate_ratio)
            # Bake decimate into temp_mesh
            deps_dec = bpy.context.evaluated_depsgraph_get()
            eval_dec = temp_obj.evaluated_get(deps_dec)
            dec_mesh = eval_dec.to_mesh()
            bm_dec = bmesh.new()
            try:
                bm_dec.from_mesh(dec_mesh)
                bm_dec.to_mesh(temp_mesh)
            finally:
                bm_dec.free()
                eval_dec.to_mesh_clear()
            temp_obj.modifiers.remove(dec_mod)

        bm_val = bmesh.new()
        try:
            bm_val.from_mesh(temp_mesh)
            report = validate_bmesh(bm_val, unit_scale_length=unit_scale)
        finally:
            bm_val.free()

        return temp_obj, report
    finally:
        if switched and sf is not None:
            with suspend_property_updates():
                sf.preview_mode = orig_mode
            sync_surfaceforge_node_tree(obj, target_scene)


def _cleanup_temp_object(temp_obj: Any) -> None:
    if temp_obj is None:
        return
    temp_mesh = getattr(temp_obj, "data", None)
    bpy.data.objects.remove(temp_obj, do_unlink=True)
    if temp_mesh is not None and temp_mesh.users == 0:
        bpy.data.meshes.remove(temp_mesh)


def export_object(
    obj: Any,
    scene: Any,
    filepath: str,
    fmt: str,
    apply_decimate: bool = False,
    decimate_ratio: float = 0.80,
    auto_repair: bool = False,
    merge_distance_mm: float = 0.001,
) -> ValidationReport:
    """Export ``obj`` non-destructively in exact millimeters to ``STL``, ``OBJ``, or ``3MF``."""
    target_scene = scene or bpy.context.scene
    unit_scale = get_scene_unit_scale(target_scene)
    fmt_upper = fmt.upper()
    temp_obj, report = _ensure_temp_export_object(
        obj,
        target_scene,
        apply_decimate=apply_decimate,
        decimate_ratio=decimate_ratio,
        auto_repair=auto_repair,
        merge_distance_mm=merge_distance_mm,
    )

    view_layer = bpy.context.view_layer
    prev_active = view_layer.objects.active
    prev_selected = [o for o in view_layer.objects if o.select_get()]

    try:
        out_path = Path(filepath)
        out_path.parent.mkdir(parents=True, exist_ok=True)

        if fmt_upper == "3MF":
            bm = bmesh.new()
            try:
                bm.from_mesh(temp_obj.data)
                write_3mf_from_bmesh(
                    bm,
                    out_path,
                    unit_scale_length=unit_scale,
                    object_name=obj.name,
                )
            finally:
                bm.free()
        else:
            for o in view_layer.objects:
                o.select_set(False)
            temp_obj.select_set(True)
            view_layer.objects.active = temp_obj
            mm_scale = float(unit_scale) * 1000.0
            if fmt_upper == "STL":
                export_stl_binary(str(out_path), global_scale=mm_scale, use_selection=True)
            elif fmt_upper == "OBJ":
                export_obj_mesh(str(out_path), global_scale=mm_scale, use_selection=True)
            else:
                raise ValueError(f"Unsupported export format: {fmt}")

        return report
    finally:
        for o in view_layer.objects:
            o.select_set(False)
        for o in prev_selected:
            if o.name in bpy.data.objects:
                o.select_set(True)
        if prev_active is not None and prev_active.name in bpy.data.objects:
            view_layer.objects.active = prev_active
        _cleanup_temp_object(temp_obj)


def bake_copy_to_scene(obj: Any, scene: Any = None, hide_original: bool = True) -> Any:
    """Bake a non-destructive copy of ``obj`` at Print Resolution into ``SurfaceForge Baked``."""
    target_scene = scene or bpy.context.scene
    sf = getattr(obj, "surfaceforge", None)
    orig_mode = sf.preview_mode if sf is not None else "VIEWPORT"
    switched = False

    try:
        if sf is not None and sf.enabled and orig_mode != "PRINT":
            with suspend_property_updates():
                sf.preview_mode = "PRINT"
            sync_surfaceforge_node_tree(obj, target_scene)
            switched = True

        depsgraph = bpy.context.evaluated_depsgraph_get()
        eval_obj = obj.evaluated_get(depsgraph)
        eval_mesh = eval_obj.to_mesh()
        baked_mesh = bpy.data.meshes.new(name=f"{obj.name}_Baked")
        bm = bmesh.new()
        try:
            bm.from_mesh(eval_mesh)
            bm.to_mesh(baked_mesh)
        finally:
            bm.free()
            eval_obj.to_mesh_clear()

        baked_obj = bpy.data.objects.new(name=f"{obj.name}_Baked", object_data=baked_mesh)
        baked_obj.matrix_world = obj.matrix_world.copy()

        col_name = "SurfaceForge Baked"
        baked_col = bpy.data.collections.get(col_name)
        if baked_col is None:
            baked_col = bpy.data.collections.new(col_name)
            target_scene.collection.children.link(baked_col)
        baked_col.objects.link(baked_obj)

        if hide_original:
            obj.hide_set(True)

        return baked_obj
    finally:
        if switched and sf is not None:
            with suspend_property_updates():
                sf.preview_mode = orig_mode
            sync_surfaceforge_node_tree(obj, target_scene)


class SURFACEFORGE_OT_check_mesh(bpy.types.Operator):
    """Validate evaluated Print Resolution mesh for manifoldness and mm dimensions"""

    bl_idname = "surfaceforge.check_mesh"
    bl_label = "Check Mesh"
    bl_options = {"REGISTER"}

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH"

    def execute(self, context: Any) -> set[str]:
        obj = context.object
        report = validate_evaluated_object(obj, context.scene, force_print_resolution=True)
        sf = obj.surfaceforge
        sf.last_check_manifold = report.is_manifold and not report.inverted_normals
        sf.last_check_summary = report.summary_text()
        sf.last_dims_mm = f"{report.dimensions_mm[0]:.1f} x {report.dimensions_mm[1]:.1f} x {report.dimensions_mm[2]:.1f} mm"
        sf.last_tri_count = report.triangle_count
        level = "INFO" if sf.last_check_manifold else "WARNING"
        self.report({level}, f"{report.summary_text()} | {sf.last_dims_mm}")
        return {"FINISHED"}


class SURFACEFORGE_OT_bake_copy(bpy.types.Operator):
    """Create a baked copy in the 'SurfaceForge Baked' collection keeping original intact"""

    bl_idname = "surfaceforge.bake_copy"
    bl_label = "Bake Copy to Scene"
    bl_options = {"REGISTER", "UNDO"}

    hide_original: BoolProperty(name="Hide Original", default=True)

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH"

    def execute(self, context: Any) -> set[str]:
        baked = bake_copy_to_scene(context.object, context.scene, hide_original=self.hide_original)
        self.report({"INFO"}, f"Baked copy created: {baked.name}")
        return {"FINISHED"}


class SURFACEFORGE_OT_export_mesh(bpy.types.Operator, ExportHelper):
    """Non-destructively export the textured mesh in real millimeters (STL, OBJ, or 3MF)"""

    bl_idname = "surfaceforge.export_mesh"
    bl_label = "Export 3D Print Mesh"
    bl_options = {"REGISTER"}

    filename_ext = ".3mf"
    filter_glob: StringProperty(
        default="*.3mf;*.stl;*.obj",
        options={"HIDDEN"},
    )
    export_format: EnumProperty(
        name="Format",
        items=[
            ("3MF", "3MF (.3mf)", "Pure-Python 3MF archive in millimeters"),
            ("STL", "STL Binary (.stl)", "Binary STL in millimeters"),
            ("OBJ", "OBJ (.obj)", "Wavefront OBJ in millimeters"),
        ],
        default="3MF",
    )
    filepath: StringProperty(subtype="FILE_PATH")

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH"

    def invoke(self, context: Any, event: Any) -> set[str]:
        ext_map = {"3MF": ".3mf", "STL": ".stl", "OBJ": ".obj"}
        self.filename_ext = ext_map.get(self.export_format, ".3mf")
        obj = context.object
        self.filepath = f"{obj.name}_textured{self.filename_ext}"
        return super().invoke(context, event)

    def execute(self, context: Any) -> set[str]:
        obj = context.object
        sf = obj.surfaceforge
        ext_map = {"3MF": ".3mf", "STL": ".stl", "OBJ": ".obj"}
        target_ext = ext_map.get(self.export_format, ".3mf")
        path = Path(self.filepath)
        if path.suffix.lower() not in {".3mf", ".stl", ".obj"}:
            path = path.with_suffix(target_ext)

        report = export_object(
            obj=obj,
            scene=context.scene,
            filepath=str(path),
            fmt=self.export_format,
            apply_decimate=sf.export_decimate_enabled,
            decimate_ratio=sf.export_decimate_ratio,
            auto_repair=sf.export_auto_repair,
            merge_distance_mm=sf.export_merge_distance_mm,
        )
        sf.last_check_manifold = report.is_manifold and not report.inverted_normals
        sf.last_check_summary = report.summary_text()
        sf.last_dims_mm = f"{report.dimensions_mm[0]:.1f} x {report.dimensions_mm[1]:.1f} x {report.dimensions_mm[2]:.1f} mm"
        sf.last_tri_count = report.triangle_count
        self.report({"INFO"}, f"Exported {path.name} ({report.triangle_count:,} tris)")
        return {"FINISHED"}


_CLASSES = (
    SURFACEFORGE_OT_check_mesh,
    SURFACEFORGE_OT_bake_copy,
    SURFACEFORGE_OT_export_mesh,
)


def register() -> None:
    """Register SurfaceForge printing and export operators."""
    for cls in _CLASSES:
        bpy.utils.register_class(cls)


def unregister() -> None:
    """Unregister SurfaceForge printing and export operators."""
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
