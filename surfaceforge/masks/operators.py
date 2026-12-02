# SPDX-License-Identifier: GPL-3.0-or-later
"""Masking operators: Quick Mask Brush (Weight Paint), Face Selection, and Preview Mask."""

from __future__ import annotations

from typing import Any

import bpy
from bpy.props import BoolProperty, StringProperty

from ..core.properties import suspend_property_updates
from ..nodes.master import sync_surfaceforge_node_tree


def _ensure_vertex_group(obj: Any, group_name: str) -> str:
    name = group_name.strip() or "SF_Mask"
    vgroup = obj.vertex_groups.get(name)
    if vgroup is None:
        vgroup = obj.vertex_groups.new(name=name)
        # Initialize all vertices to 0.0 so the user paints in the masked region
        all_indices = [v.index for v in obj.data.vertices]
        if all_indices:
            vgroup.add(all_indices, 0.0, "REPLACE")
    obj.vertex_groups.active_index = vgroup.index
    return vgroup.name


class SURFACEFORGE_OT_quick_mask_brush(bpy.types.Operator):
    """Create/select a Vertex Group mask and enter Weight Paint mode in 1 click"""

    bl_idname = "surfaceforge.quick_mask_brush"
    bl_label = "Quick Mask Brush"
    bl_options = {"REGISTER", "UNDO"}

    target_global: BoolProperty(
        name="Target Global Mask",
        default=False,
    )
    group_name: StringProperty(
        name="Vertex Group Name",
        default="SF_Mask",
    )

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH"

    def execute(self, context: Any) -> set[str]:
        obj = context.object
        sf = obj.surfaceforge

        with suspend_property_updates():
            if self.target_global:
                vg_name = _ensure_vertex_group(obj, sf.global_mask_vgroup or self.group_name)
                sf.global_mask_type = "VERTEX_GROUP"
                sf.global_mask_vgroup = vg_name
            elif sf.layers:
                layer = sf.layers[min(sf.active_layer_index, len(sf.layers) - 1)]
                vg_name = _ensure_vertex_group(
                    obj, layer.mask_vertex_group or f"SF_Layer_{sf.active_layer_index + 1}"
                )
                layer.mask_type = "VERTEX_GROUP"
                layer.mask_vertex_group = vg_name
            else:
                vg_name = _ensure_vertex_group(obj, self.group_name)
                sf.global_mask_type = "VERTEX_GROUP"
                sf.global_mask_vgroup = vg_name

        if sf.enabled:
            sync_surfaceforge_node_tree(obj, context.scene)

        # Switch to Weight Paint mode when running in an interactive session
        if not bpy.app.background and hasattr(bpy.ops.object, "mode_set"):
            try:
                if obj.mode != "WEIGHT_PAINT":
                    bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
                tool_settings = getattr(context.scene, "tool_settings", None)
                if tool_settings and getattr(tool_settings, "weight_paint", None):
                    brush = tool_settings.weight_paint.brush
                    if brush is not None:
                        brush.weight = 1.0
                        brush.strength = 0.85
            except RuntimeError:
                pass

        self.report({"INFO"}, f"Active Weight Paint mask: {vg_name}")
        return {"FINISHED"}


class SURFACEFORGE_OT_save_face_selection_mask(bpy.types.Operator):
    """Save current mesh face selection into a boolean attribute mask"""

    bl_idname = "surfaceforge.save_face_selection_mask"
    bl_label = "Save Face Selection Mask"
    bl_options = {"REGISTER", "UNDO"}

    attr_name: StringProperty(name="Attribute Name", default="sf_face_mask")

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH"

    def execute(self, context: Any) -> set[str]:
        obj = context.object
        mesh = obj.data
        was_edit = obj.mode == "EDIT"
        if was_edit and not bpy.app.background:
            bpy.ops.object.mode_set(mode="OBJECT")

        name = self.attr_name.strip() or "sf_face_mask"
        attr = mesh.attributes.get(name)
        if attr is not None:
            mesh.attributes.remove(attr)
        attr = mesh.attributes.new(name=name, type="FLOAT", domain="FACE")

        selected_flags = [1.0 if p.select else 0.0 for p in mesh.polygons]
        if not any(selected_flags):
            selected_flags = [1.0] * len(mesh.polygons)
        if selected_flags:
            attr.data.foreach_set("value", selected_flags)

        sf = obj.surfaceforge
        with suspend_property_updates():
            if sf.layers:
                layer = sf.layers[min(sf.active_layer_index, len(sf.layers) - 1)]
                layer.mask_type = "FACE_ATTR"
                layer.mask_face_attr = name
            else:
                sf.global_mask_type = "FACE_ATTR"
                sf.global_mask_face_attr = name

        if sf.enabled:
            sync_surfaceforge_node_tree(obj, context.scene)

        self.report({"INFO"}, f"Saved face mask attribute '{name}'")
        return {"FINISHED"}


class SURFACEFORGE_OT_toggle_preview_mask(bpy.types.Operator):
    """Toggle high-contrast Viewport mask visualization"""

    bl_idname = "surfaceforge.toggle_preview_mask"
    bl_label = "Preview Mask"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH" and obj.surfaceforge.enabled

    def execute(self, context: Any) -> set[str]:
        obj = context.object
        obj.surfaceforge.preview_mask_mode = not obj.surfaceforge.preview_mask_mode
        sync_surfaceforge_node_tree(obj, context.scene)
        return {"FINISHED"}


_CLASSES = (
    SURFACEFORGE_OT_quick_mask_brush,
    SURFACEFORGE_OT_save_face_selection_mask,
    SURFACEFORGE_OT_toggle_preview_mask,
)


def register() -> None:
    """Register SurfaceForge mask operators."""
    for cls in _CLASSES:
        bpy.utils.register_class(cls)


def unregister() -> None:
    """Unregister SurfaceForge mask operators."""
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
