# SPDX-License-Identifier: GPL-3.0-or-later
"""N-Panel 3D Viewport UI panels and Layer Stack UIList."""

from __future__ import annotations

from typing import Any

import bpy

from ..core.units import has_unapplied_scale
from ..textures.catalog import get_preset


class SURFACEFORGE_UL_layers(bpy.types.UIList):
    """Layer Stack row displaying mute, solo, name, blend mode, and millimeter depth."""

    def draw_item(
        self,
        context: Any,
        layout: Any,
        data: Any,
        item: Any,
        icon: int,
        active_data: Any,
        active_propname: str,
        index: int = 0,
    ) -> None:
        if self.layout_type in {"DEFAULT", "COMPACT"}:
            row = layout.row(align=True)
            row.prop(
                item,
                "enabled",
                text="",
                icon="HIDE_OFF" if item.enabled else "HIDE_ON",
                emboss=False,
            )
            row.prop(
                item,
                "solo",
                text="",
                icon="SOLO_ON" if item.solo else "SOLO_OFF",
                emboss=False,
            )
            row.prop(item, "name", text="", emboss=False)
            sub = row.row(align=True)
            sub.scale_x = 0.65
            sub.prop(item, "blend_mode", text="")
            sub.prop(item, "depth_mm", text="")
        elif self.layout_type == "GRID":
            layout.alignment = "CENTER"
            layout.prop(item, "name", text="", emboss=False)


class _SurfaceForgePanelBase(bpy.types.Panel):
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "SurfaceForge"

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH"


class SURFACEFORGE_PT_main(_SurfaceForgePanelBase):
    """Quick setup, Printer Profile, Topology Health, and Dual-Mode switcher."""

    bl_label = "SurfaceForge Setup & Resolution"
    bl_idname = "SURFACEFORGE_PT_main"

    def draw(self, context: Any) -> None:
        layout = self.layout
        obj = context.object
        sf = obj.surfaceforge

        # Activation header
        row = layout.row(align=True)
        row.scale_y = 1.25
        if sf.enabled:
            row.operator("surfaceforge.disable", text="Disable SurfaceForge", icon="X")
        else:
            row.operator("surfaceforge.enable", text="Enable SurfaceForge", icon="MOD_DISPLACE")

        # Printer Profile
        box_prof = layout.box()
        row = box_prof.row(align=True)
        row.prop(sf, "printer_profile", text="Profile")
        op = row.operator("surfaceforge.apply_profile", text="", icon="CHECKMARK")
        op.profile_id = sf.printer_profile

        # Unapplied scale warning
        if has_unapplied_scale(obj):
            warn = layout.box()
            wrow = warn.row(align=True)
            wrow.alert = True
            wrow.label(text="Unapplied non-uniform scale detected", icon="ERROR")
            wrow.operator("surfaceforge.apply_scale", text="Apply Scale")

        # Dual-Mode switcher
        box_mode = layout.box()
        box_mode.label(text="Dual-Mode Preview", icon="SHADING_RENDERED")
        row = box_mode.row(align=True)
        for mode_id, label in (("SHADER", "Shader"), ("VIEWPORT", "Viewport"), ("PRINT", "Print")):
            op_m = row.operator(
                "surfaceforge.set_preview_mode",
                text=label,
                depress=(sf.preview_mode == mode_id),
            )
            op_m.mode = mode_id

        # Auto-Prep & Topology Health
        box_prep = layout.box()
        hrow = box_prep.row(align=True)
        health_icon = "CHECKMARK" if sf.topology_health_status == "OK" else "ERROR"
        hrow.label(text=sf.topology_health_summary, icon=health_icon)
        hrow.operator("surfaceforge.refresh_diagnostics", text="", icon="FILE_REFRESH")

        box_prep.prop(sf, "prep_mode")
        if sf.prep_mode in {"SUBDIVIDE_SIMPLE", "SUBDIVIDE_CATMULL", "LOCALIZED"}:
            box_prep.prop(sf, "subdiv_levels")
        if sf.prep_mode in {"VOXEL_REMESH", "LOCALIZED"} or sf.preview_mode == "PRINT":
            box_prep.prop(sf, "target_edge_mm")
        if sf.preview_mode == "VIEWPORT":
            box_prep.prop(sf, "viewport_resolution_multiplier")

        if sf.estimated_print_verts > sf.max_safe_vertices:
            grow = box_prep.row(align=True)
            grow.alert = True
            grow.prop(sf, "allow_high_vertex_count")


class SURFACEFORGE_PT_layers(_SurfaceForgePanelBase):
    """Texture gallery with thumbnails and non-destructive Layer Stack."""

    bl_label = "Texture Gallery & Layer Stack"
    bl_idname = "SURFACEFORGE_PT_layers"

    def draw(self, context: Any) -> None:
        layout = self.layout
        obj = context.object
        sf = obj.surfaceforge

        # Gallery filter & thumbnail grid
        box_gal = layout.box()
        row = box_gal.row(align=True)
        row.prop(sf, "gallery_search", text="", icon="VIEWZOOM")
        row.prop(sf, "gallery_category", text="")
        box_gal.template_icon_view(
            sf, "gallery_selected", show_labels=True, scale=5.0, scale_popup=4.5
        )

        act_row = box_gal.row(align=True)
        act_row.operator("surfaceforge.add_layer", text="Add Layer", icon="ADD")
        if sf.layers:
            act_row.operator(
                "surfaceforge.apply_preset_to_active", text="Replace Active", icon="FILE_REFRESH"
            )
        act_row.operator("surfaceforge.import_heightmap", text="Heightmap", icon="IMAGE_DATA")

        # Layer Stack UIList
        row = layout.row()
        row.template_list(
            "SURFACEFORGE_UL_layers",
            "",
            sf,
            "layers",
            sf,
            "active_layer_index",
            rows=4,
        )
        col = row.column(align=True)
        col.operator("surfaceforge.duplicate_layer", icon="DUPLICATE", text="")
        col.operator("surfaceforge.remove_layer", icon="REMOVE", text="")
        col.separator()
        up = col.operator("surfaceforge.move_layer", icon="TRIA_UP", text="")
        up.direction = "UP"
        dn = col.operator("surfaceforge.move_layer", icon="TRIA_DOWN", text="")
        dn.direction = "DOWN"

        if sf.layers:
            layout.operator("surfaceforge.copy_stack_to_selected", icon="COPYDOWN")


class SURFACEFORGE_PT_layer_settings(_SurfaceForgePanelBase):
    """Active layer projection, physical mm depth/scale, preset parameters, and 3D Gizmo."""

    bl_label = "Active Layer Settings"
    bl_idname = "SURFACEFORGE_PT_layer_settings"

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH" and len(obj.surfaceforge.layers) > 0

    def draw(self, context: Any) -> None:
        layout = self.layout
        sf = context.object.surfaceforge
        layer = sf.layers[min(sf.active_layer_index, len(sf.layers) - 1)]

        box_disp = layout.box()
        box_disp.prop(layer, "projection")
        if layer.projection == "TRIPLANAR":
            box_disp.prop(layer, "triplanar_blend")
        elif layer.projection == "CYLINDRICAL":
            box_disp.prop(layer, "projection_axis")
        elif layer.projection == "UV":
            box_disp.prop(layer, "uv_map_name")

        row = box_disp.row(align=True)
        row.prop(layer, "direction", text="")
        row.prop(layer, "invert", text="Invert", toggle=True)
        if layer.direction == "CENTERED":
            box_disp.prop(layer, "midlevel")

        col = box_disp.column(align=True)
        col.prop(layer, "depth_mm")
        col.prop(layer, "scale_mm")
        col.prop(layer, "opacity")
        col.prop(layer, "offset_mm")

        # Profile shaping
        box_prof = layout.box()
        box_prof.label(text="Height Shaping", icon="RNDCURVE")
        row = box_prof.row(align=True)
        row.prop(layer, "contrast")
        row.prop(layer, "gamma")
        row = box_prof.row(align=True)
        row.prop(layer, "clamp_min")
        row.prop(layer, "clamp_max")
        box_prof.prop(layer, "smooth_iterations")

        # Preset or heightmap parameters
        if layer.source_type == "HEIGHTMAP":
            box_hm = layout.box()
            box_hm.label(text="Heightmap Options", icon="IMAGE_DATA")
            box_hm.prop(layer, "heightmap_image")
            box_hm.prop(layer, "heightmap_normalize")
            box_hm.prop(layer, "heightmap_pre_smooth")
        else:
            preset = get_preset(layer.preset_id)
            if preset is not None and preset.params:
                box_p = layout.box()
                box_p.label(text="Preset Parameters", icon="PREFERENCES")
                for idx, spec in enumerate(preset.params[:6], start=1):
                    box_p.prop(layer, f"param_{idx}", text=spec.label)
                box_p.prop(layer, "seed")

        # 3D Transform & Gizmo
        box_tx = layout.box()
        box_tx.label(text="3D Transform & Gizmo", icon="GIZMO")
        box_tx.prop(layer, "location_mm")
        box_tx.prop(layer, "rotation_euler")
        box_tx.prop(layer, "tile_stretch")
        row = box_tx.row(align=True)
        row.prop(layer, "gizmo_object", text="Gizmo")
        row.operator("surfaceforge.create_gizmo", text="Create / Select", icon="EMPTY_AXIS")


class SURFACEFORGE_PT_masks(_SurfaceForgePanelBase):
    """Real-time 3D Print protections (Base Z, Overhangs, Sharp Edges) & manual masks."""

    bl_label = "3D Print Protections & Masks"
    bl_idname = "SURFACEFORGE_PT_masks"

    def draw(self, context: Any) -> None:
        layout = self.layout
        sf = context.object.surfaceforge

        # 3D Print Guards
        box_3dp = layout.box()
        box_3dp.label(text="Real-Time 3D Print Protections", icon="MOD_SOLIDIFY")

        col = box_3dp.column(align=True)
        col.prop(sf, "protect_base_z")
        if sf.protect_base_z:
            row = col.row(align=True)
            row.prop(sf, "base_margin_mm", text="Margin")
            row.prop(sf, "base_feather_mm", text="Feather")

        col = box_3dp.column(align=True)
        col.prop(sf, "protect_overhangs")
        if sf.protect_overhangs:
            row = col.row(align=True)
            row.prop(sf, "overhang_angle_deg", text="Max Angle")
            row.prop(sf, "overhang_feather_deg", text="Feather")

        col = box_3dp.column(align=True)
        col.prop(sf, "protect_sharp_edges")
        if sf.protect_sharp_edges:
            row = col.row(align=True)
            row.prop(sf, "sharp_edge_angle_deg", text="Angle")
            row.prop(sf, "sharp_edge_buffer_mm", text="Buffer")

        # Active Layer Mask
        if sf.layers:
            layer = sf.layers[min(sf.active_layer_index, len(sf.layers) - 1)]
            box_lm = layout.box()
            box_lm.label(text="Active Layer Mask", icon="MOD_MASK")
            box_lm.prop(layer, "mask_type", text="Type")
            if layer.mask_type == "VERTEX_GROUP":
                row = box_lm.row(align=True)
                row.prop_search(
                    layer, "mask_vertex_group", context.object, "vertex_groups", text="Group"
                )
                op_qb = row.operator("surfaceforge.quick_mask_brush", text="", icon="BRUSH_DATA")
                op_qb.target_global = False
            elif layer.mask_type == "FACE_SET":
                box_lm.prop(layer, "mask_face_set_id")
            elif layer.mask_type == "FACE_ATTR":
                row = box_lm.row(align=True)
                row.prop(layer, "mask_face_attr", text="Attr")
                row.operator(
                    "surfaceforge.save_face_selection_mask", text="Save Sel", icon="FACESEL"
                )
            elif layer.mask_type == "MATERIAL":
                box_lm.prop(layer, "mask_material_index")
            elif layer.mask_type == "PROXIMITY":
                box_lm.prop(layer, "mask_proximity_object")
                row = box_lm.row(align=True)
                row.prop(layer, "mask_proximity_radius_mm")
                row.prop(layer, "mask_proximity_falloff_mm")

            if layer.mask_type != "NONE":
                row = box_lm.row(align=True)
                row.prop(layer, "mask_feather_mm")
                row.prop(layer, "mask_invert", toggle=True)

        # Global Mask + Preview Mask toggle
        box_gm = layout.box()
        box_gm.label(text="Global Mask & Preview", icon="OVERLAY")
        box_gm.prop(sf, "global_mask_type", text="Global")
        if sf.global_mask_type == "VERTEX_GROUP":
            row = box_gm.row(align=True)
            row.prop_search(sf, "global_mask_vgroup", context.object, "vertex_groups", text="Group")
            op_qg = row.operator("surfaceforge.quick_mask_brush", text="", icon="BRUSH_DATA")
            op_qg.target_global = True
        elif sf.global_mask_type == "PROXIMITY":
            box_gm.prop(sf, "global_mask_proximity_object")
        elif sf.global_mask_type == "MATERIAL":
            box_gm.prop(sf, "global_mask_material_index")

        if sf.global_mask_type != "NONE":
            row = box_gm.row(align=True)
            row.prop(sf, "global_mask_combine_mode", text="Op")
            row.prop(sf, "global_mask_invert", text="Invert", toggle=True)

        row = layout.row(align=True)
        row.operator("surfaceforge.quick_mask_brush", text="Quick Mask Brush", icon="BRUSH_DATA")
        row.operator(
            "surfaceforge.toggle_preview_mask",
            text="Preview Mask",
            icon="HIDE_OFF" if sf.preview_mask_mode else "RESTRICT_VIEW_OFF",
            depress=sf.preview_mask_mode,
        )


class SURFACEFORGE_PT_export(_SurfaceForgePanelBase):
    """Manifold validation, Decimate, Scene Bake, and direct STL / OBJ / 3MF export."""

    bl_label = "Validate & Export (Non-Destructive)"
    bl_idname = "SURFACEFORGE_PT_export"

    def draw(self, context: Any) -> None:
        layout = self.layout
        sf = context.object.surfaceforge

        box_val = layout.box()
        status_icon = "CHECKMARK" if sf.last_check_manifold else "ERROR"
        box_val.label(text=sf.last_check_summary, icon=status_icon)
        box_val.label(text=f"Bounds: {sf.last_dims_mm}")
        row = box_val.row(align=True)
        row.operator("surfaceforge.check_mesh", icon="VIEWZOOM")
        row.operator("surfaceforge.bake_copy", text="Bake Copy", icon="DUPLICATE")

        box_opt = layout.box()
        box_opt.prop(sf, "export_auto_repair")
        row = box_opt.row(align=True)
        row.prop(sf, "export_decimate_enabled", text="Decimate")
        if sf.export_decimate_enabled:
            row.prop(sf, "export_decimate_ratio", text="Ratio")

        row = layout.row(align=True)
        row.scale_y = 1.2
        op_3mf = row.operator("surfaceforge.export_mesh", text="Export 3MF", icon="EXPORT")
        op_3mf.export_format = "3MF"
        op_stl = row.operator("surfaceforge.export_mesh", text="STL")
        op_stl.export_format = "STL"
        op_obj = row.operator("surfaceforge.export_mesh", text="OBJ")
        op_obj.export_format = "OBJ"


_CLASSES = (
    SURFACEFORGE_UL_layers,
    SURFACEFORGE_PT_main,
    SURFACEFORGE_PT_layers,
    SURFACEFORGE_PT_layer_settings,
    SURFACEFORGE_PT_masks,
    SURFACEFORGE_PT_export,
)


def register() -> None:
    """Register SurfaceForge UI panels and UIList."""
    for cls in _CLASSES:
        bpy.utils.register_class(cls)


def unregister() -> None:
    """Unregister SurfaceForge UI panels and UIList."""
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
