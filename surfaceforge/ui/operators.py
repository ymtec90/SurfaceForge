# SPDX-License-Identifier: GPL-3.0-or-later
"""Core UI operators: Enable/Disable, Layer Stack CRUD, Dual-Mode, Gizmo Empty, Packs."""

from __future__ import annotations

import contextlib
from typing import Any

import bpy
from bpy.props import BoolProperty, EnumProperty, StringProperty
from bpy_extras.io_utils import ImportHelper

from ..core.properties import suspend_property_updates
from ..core.units import check_vertex_budget, estimate_vertex_count
from ..nodes.master import (
    refresh_topology_diagnostics,
    remove_surfaceforge_modifier,
    sync_surfaceforge_node_tree,
)
from ..printing.profiles import apply_printer_profile, get_printer_profile
from ..textures.catalog import clear_external_presets, get_preset
from ..textures.heightmap import load_heightmap_image
from ..textures.pack_loader import discover_and_load_packs
from .previews import reload_previews


def apply_preset_to_layer(
    layer: Any, preset_id: str, printer_profile_id: str = "FDM_STANDARD"
) -> None:
    """Configure ``layer`` properties and semantic parameters from ``preset_id``."""
    preset = get_preset(preset_id)
    if preset is None:
        return
    profile = get_printer_profile(printer_profile_id)
    layer.preset_id = preset.id
    layer.name = preset.name
    layer.source_type = "HEIGHTMAP" if preset.source_type == "heightmap" else "PROCEDURAL"
    layer.projection = preset.default_projection
    layer.scale_mm = preset.default_scale_mm
    layer.depth_mm = max(
        profile.depth_min_mm,
        min(profile.depth_max_mm, float(preset.default_depth_mm)),
    )
    if preset.heightmap_file:
        layer.heightmap_path = preset.heightmap_file
        with contextlib.suppress(FileNotFoundError, ValueError):
            layer.heightmap_image = load_heightmap_image(preset.heightmap_file)

    for idx in range(1, 7):
        if idx <= len(preset.params):
            setattr(layer, f"param_{idx}", float(preset.params[idx - 1].default))
        else:
            setattr(layer, f"param_{idx}", 0.5)


class SURFACEFORGE_OT_enable(bpy.types.Operator):
    """Enable non-destructive SurfaceForge modifier and create initial texture layer"""

    bl_idname = "surfaceforge.enable"
    bl_label = "Enable SurfaceForge"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH"

    def execute(self, context: Any) -> set[str]:
        obj = context.object
        sf = obj.surfaceforge
        with suspend_property_updates():
            sf.enabled = True
            apply_printer_profile(obj, sf.printer_profile, update_layer_depths=False)
            if not sf.layers:
                layer = sf.layers.add()
                selected = (
                    sf.gallery_selected if sf.gallery_selected != "__none__" else "diamond_knurling"
                )
                apply_preset_to_layer(layer, selected, sf.printer_profile)
                sf.active_layer_index = 0

        refresh_topology_diagnostics(obj, context.scene)
        sync_surfaceforge_node_tree(obj, context.scene)
        return {"FINISHED"}


class SURFACEFORGE_OT_disable(bpy.types.Operator):
    """Disable SurfaceForge and restore the untouched base mesh and original materials"""

    bl_idname = "surfaceforge.disable"
    bl_label = "Disable SurfaceForge"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH" and obj.surfaceforge.enabled

    def execute(self, context: Any) -> set[str]:
        obj = context.object
        with suspend_property_updates():
            obj.surfaceforge.enabled = False
            obj.surfaceforge.preview_mask_mode = False
        remove_surfaceforge_modifier(obj)
        return {"FINISHED"}


class SURFACEFORGE_OT_apply_scale(bpy.types.Operator):
    """Apply object scale cleanly so millimeter displacements remain isotropic"""

    bl_idname = "surfaceforge.apply_scale"
    bl_label = "Apply Object Scale"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH"

    def execute(self, context: Any) -> set[str]:
        obj = context.object
        if hasattr(bpy.ops.object, "transform_apply"):
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        refresh_topology_diagnostics(obj, context.scene)
        if obj.surfaceforge.enabled:
            sync_surfaceforge_node_tree(obj, context.scene)
        return {"FINISHED"}


class SURFACEFORGE_OT_apply_profile(bpy.types.Operator):
    """Apply selected Printer Profile defaults and refresh node tree"""

    bl_idname = "surfaceforge.apply_profile"
    bl_label = "Apply Printer Profile"
    bl_options = {"REGISTER", "UNDO"}

    profile_id: StringProperty(default="")
    clamp_depths: BoolProperty(default=True)

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH"

    def execute(self, context: Any) -> set[str]:
        obj = context.object
        pid = self.profile_id or obj.surfaceforge.printer_profile
        apply_printer_profile(obj, pid, update_layer_depths=self.clamp_depths)
        refresh_topology_diagnostics(obj, context.scene)
        if obj.surfaceforge.enabled:
            sync_surfaceforge_node_tree(obj, context.scene)
        return {"FINISHED"}


class SURFACEFORGE_OT_set_preview_mode(bpy.types.Operator):
    """Switch Dual-Mode state (Shader Preview, Viewport Geometry, or Print Resolution)"""

    bl_idname = "surfaceforge.set_preview_mode"
    bl_label = "Set Preview Mode"
    bl_options = {"REGISTER", "UNDO"}

    mode: EnumProperty(
        name="Mode",
        items=[
            ("SHADER", "Shader", "Fast bump preview"),
            ("VIEWPORT", "Viewport", "Reduced geometry displacement"),
            ("PRINT", "Print", "Full millimeter print resolution"),
        ],
        default="VIEWPORT",
    )
    force_confirm: BoolProperty(default=False)

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH"

    def execute(self, context: Any) -> set[str]:
        obj = context.object
        sf = obj.surfaceforge
        if self.mode == "PRINT":
            est = estimate_vertex_count(
                obj=obj,
                scene=context.scene,
                prep_mode=sf.prep_mode,
                target_edge_mm=sf.target_edge_mm,
                subdiv_levels=sf.subdiv_levels,
            )
            sf.estimated_print_verts = est
            safe, msg = check_vertex_budget(est, sf.max_safe_vertices)
            if not safe and not (self.force_confirm or sf.allow_high_vertex_count):
                self.report(
                    {"WARNING"},
                    f"{msg} Enable 'Confirm High Vertex Count' or use Localized Subdiv.",
                )
                return {"CANCELLED"}

        with suspend_property_updates():
            sf.preview_mode = self.mode
        if sf.enabled:
            sync_surfaceforge_node_tree(obj, context.scene)
        return {"FINISHED"}


class SURFACEFORGE_OT_add_layer(bpy.types.Operator):
    """Add a new texture layer using the selected gallery preset"""

    bl_idname = "surfaceforge.add_layer"
    bl_label = "Add Texture Layer"
    bl_options = {"REGISTER", "UNDO"}

    preset_id: StringProperty(default="")

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH"

    def execute(self, context: Any) -> set[str]:
        obj = context.object
        sf = obj.surfaceforge
        chosen = self.preset_id or (
            sf.gallery_selected if sf.gallery_selected != "__none__" else "diamond_knurling"
        )
        with suspend_property_updates():
            if not sf.enabled:
                sf.enabled = True
            layer = sf.layers.add()
            apply_preset_to_layer(layer, chosen, sf.printer_profile)
            sf.active_layer_index = len(sf.layers) - 1
            if len(sf.layers) > 1:
                layer.blend_mode = "ADD"

        sync_surfaceforge_node_tree(obj, context.scene)
        return {"FINISHED"}


class SURFACEFORGE_OT_apply_preset_to_active(bpy.types.Operator):
    """Assign the selected gallery preset onto the active texture layer"""

    bl_idname = "surfaceforge.apply_preset_to_active"
    bl_label = "Apply Preset to Active Layer"
    bl_options = {"REGISTER", "UNDO"}

    preset_id: StringProperty(default="")

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH" and len(obj.surfaceforge.layers) > 0

    def execute(self, context: Any) -> set[str]:
        obj = context.object
        sf = obj.surfaceforge
        idx = min(sf.active_layer_index, len(sf.layers) - 1)
        chosen = self.preset_id or (
            sf.gallery_selected if sf.gallery_selected != "__none__" else "diamond_knurling"
        )
        with suspend_property_updates():
            apply_preset_to_layer(sf.layers[idx], chosen, sf.printer_profile)
        if sf.enabled:
            sync_surfaceforge_node_tree(obj, context.scene)
        return {"FINISHED"}


class SURFACEFORGE_OT_remove_layer(bpy.types.Operator):
    """Remove the active texture layer from the stack"""

    bl_idname = "surfaceforge.remove_layer"
    bl_label = "Remove Layer"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH" and len(obj.surfaceforge.layers) > 0

    def execute(self, context: Any) -> set[str]:
        obj = context.object
        sf = obj.surfaceforge
        idx = min(sf.active_layer_index, len(sf.layers) - 1)
        with suspend_property_updates():
            sf.layers.remove(idx)
            sf.active_layer_index = max(0, min(idx, len(sf.layers) - 1))
        if sf.enabled:
            sync_surfaceforge_node_tree(obj, context.scene)
        return {"FINISHED"}


class SURFACEFORGE_OT_duplicate_layer(bpy.types.Operator):
    """Duplicate the active texture layer"""

    bl_idname = "surfaceforge.duplicate_layer"
    bl_label = "Duplicate Layer"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH" and len(obj.surfaceforge.layers) > 0

    def execute(self, context: Any) -> set[str]:
        obj = context.object
        sf = obj.surfaceforge
        src = sf.layers[min(sf.active_layer_index, len(sf.layers) - 1)]
        with suspend_property_updates():
            dst = sf.layers.add()
            for prop in src.bl_rna.properties:
                pid = prop.identifier
                if pid in {"rna_type"} or prop.is_readonly:
                    continue
                setattr(dst, pid, getattr(src, pid))
            dst.name = f"{src.name} Copy"
            sf.active_layer_index = len(sf.layers) - 1
        if sf.enabled:
            sync_surfaceforge_node_tree(obj, context.scene)
        return {"FINISHED"}


class SURFACEFORGE_OT_move_layer(bpy.types.Operator):
    """Move active texture layer up or down in the stack"""

    bl_idname = "surfaceforge.move_layer"
    bl_label = "Move Layer"
    bl_options = {"REGISTER", "UNDO"}

    direction: EnumProperty(
        items=[("UP", "Up", "Move layer up"), ("DOWN", "Down", "Move layer down")],
        default="UP",
    )

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH" and len(obj.surfaceforge.layers) > 1

    def execute(self, context: Any) -> set[str]:
        obj = context.object
        sf = obj.surfaceforge
        idx = min(sf.active_layer_index, len(sf.layers) - 1)
        new_idx = idx - 1 if self.direction == "UP" else idx + 1
        if not (0 <= new_idx < len(sf.layers)):
            return {"CANCELLED"}
        with suspend_property_updates():
            sf.layers.move(idx, new_idx)
            sf.active_layer_index = new_idx
        if sf.enabled:
            sync_surfaceforge_node_tree(obj, context.scene)
        return {"FINISHED"}


class SURFACEFORGE_OT_import_heightmap(bpy.types.Operator, ImportHelper):
    """Import an external 8/16/32-bit heightmap image as a new texture layer"""

    bl_idname = "surfaceforge.import_heightmap"
    bl_label = "Import Heightmap"
    bl_options = {"REGISTER", "UNDO"}

    filter_glob: StringProperty(
        default="*.png;*.tif;*.tiff;*.exr;*.tga;*.jpg;*.jpeg",
        options={"HIDDEN"},
    )
    filepath: StringProperty(subtype="FILE_PATH")

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH"

    def execute(self, context: Any) -> set[str]:
        obj = context.object
        sf = obj.surfaceforge
        try:
            image = load_heightmap_image(self.filepath)
        except (FileNotFoundError, ValueError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}

        with suspend_property_updates():
            if not sf.enabled:
                sf.enabled = True
            layer = sf.layers.add()
            layer.name = image.name
            layer.source_type = "HEIGHTMAP"
            layer.heightmap_image = image
            layer.heightmap_path = self.filepath
            layer.projection = "TRIPLANAR"
            layer.depth_mm = get_printer_profile(sf.printer_profile).default_depth_mm
            layer.scale_mm = 10.0
            sf.active_layer_index = len(sf.layers) - 1

        sync_surfaceforge_node_tree(obj, context.scene)
        self.report({"INFO"}, f"Imported heightmap: {image.name}")
        return {"FINISHED"}


class SURFACEFORGE_OT_copy_stack_to_selected(bpy.types.Operator):
    """Copy SurfaceForge layers and protections from active object to selected meshes"""

    bl_idname = "surfaceforge.copy_stack_to_selected"
    bl_label = "Copy Stack to Selected"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH" and len(obj.surfaceforge.layers) > 0

    def execute(self, context: Any) -> set[str]:
        src_obj = context.object
        src_sf = src_obj.surfaceforge
        targets = [o for o in context.selected_objects if o != src_obj and o.type == "MESH"]
        if not targets:
            self.report({"WARNING"}, "Select at least one additional mesh object.")
            return {"CANCELLED"}

        scalar_fields = (
            "printer_profile",
            "preview_mode",
            "prep_mode",
            "subdiv_levels",
            "viewport_resolution_multiplier",
            "target_edge_mm",
            "protect_base_z",
            "base_margin_mm",
            "base_feather_mm",
            "protect_overhangs",
            "overhang_angle_deg",
            "overhang_feather_deg",
            "protect_sharp_edges",
            "sharp_edge_angle_deg",
            "sharp_edge_buffer_mm",
        )

        for dst_obj in targets:
            dst_sf = dst_obj.surfaceforge
            with suspend_property_updates():
                dst_sf.enabled = True
                for field_name in scalar_fields:
                    setattr(dst_sf, field_name, getattr(src_sf, field_name))
                dst_sf.layers.clear()
                for src_layer in src_sf.layers:
                    dst_layer = dst_sf.layers.add()
                    for prop in src_layer.bl_rna.properties:
                        pid = prop.identifier
                        if pid in {"rna_type"} or prop.is_readonly:
                            continue
                        setattr(dst_layer, pid, getattr(src_layer, pid))
                dst_sf.active_layer_index = min(
                    src_sf.active_layer_index, max(0, len(dst_sf.layers) - 1)
                )
            sync_surfaceforge_node_tree(dst_obj, context.scene)

        self.report({"INFO"}, f"Copied SurfaceForge stack to {len(targets)} object(s)")
        return {"FINISHED"}


class SURFACEFORGE_OT_create_gizmo(bpy.types.Operator):
    """Create or select a 3D Empty Gizmo controlling the active layer's transform"""

    bl_idname = "surfaceforge.create_gizmo"
    bl_label = "Create / Select 3D Gizmo"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH" and len(obj.surfaceforge.layers) > 0

    def execute(self, context: Any) -> set[str]:
        obj = context.object
        sf = obj.surfaceforge
        layer = sf.layers[min(sf.active_layer_index, len(sf.layers) - 1)]
        gizmo = layer.gizmo_object
        if gizmo is None:
            gizmo = bpy.data.objects.new(name=f"SF_Gizmo_{obj.name}", object_data=None)
            gizmo.empty_display_type = "PLAIN_AXES"
            gizmo.empty_display_size = 0.02
            gizmo.parent = obj
            context.scene.collection.objects.link(gizmo)
            with suspend_property_updates():
                layer.gizmo_object = gizmo
            if sf.enabled:
                sync_surfaceforge_node_tree(obj, context.scene)

        if not bpy.app.background:
            for o in context.view_layer.objects:
                o.select_set(False)
            gizmo.select_set(True)
            context.view_layer.objects.active = gizmo

        self.report({"INFO"}, f"3D Gizmo ready: {gizmo.name}")
        return {"FINISHED"}


class SURFACEFORGE_OT_refresh_packs(bpy.types.Operator):
    """Reload community Texture Packs from Add-on Preferences directories"""

    bl_idname = "surfaceforge.refresh_packs"
    bl_label = "Reload Texture Packs"
    bl_options = {"REGISTER"}

    def execute(self, context: Any) -> set[str]:
        pkg_root = (__package__ or "surfaceforge").rsplit(".ui", 1)[0]
        prefs = context.preferences.addons.get(pkg_root)
        raw_dirs = prefs.preferences.extra_pack_directories if prefs else ""
        dirs = [d.strip() for d in raw_dirs.split(";") if d.strip()]
        clear_external_presets()
        loaded = discover_and_load_packs(dirs)
        reload_previews()
        self.report({"INFO"}, f"Loaded {len(loaded)} community pack texture(s)")
        return {"FINISHED"}


class SURFACEFORGE_OT_refresh_diagnostics(bpy.types.Operator):
    """Re-run topology health diagnostics on the active mesh"""

    bl_idname = "surfaceforge.refresh_diagnostics"
    bl_label = "Analyze Topology"
    bl_options = {"REGISTER"}

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH"

    def execute(self, context: Any) -> set[str]:
        refresh_topology_diagnostics(context.object, context.scene)
        return {"FINISHED"}


_CLASSES = (
    SURFACEFORGE_OT_enable,
    SURFACEFORGE_OT_disable,
    SURFACEFORGE_OT_apply_scale,
    SURFACEFORGE_OT_apply_profile,
    SURFACEFORGE_OT_set_preview_mode,
    SURFACEFORGE_OT_add_layer,
    SURFACEFORGE_OT_apply_preset_to_active,
    SURFACEFORGE_OT_remove_layer,
    SURFACEFORGE_OT_duplicate_layer,
    SURFACEFORGE_OT_move_layer,
    SURFACEFORGE_OT_import_heightmap,
    SURFACEFORGE_OT_copy_stack_to_selected,
    SURFACEFORGE_OT_create_gizmo,
    SURFACEFORGE_OT_refresh_packs,
    SURFACEFORGE_OT_refresh_diagnostics,
)


def register() -> None:
    """Register SurfaceForge UI operators."""
    for cls in _CLASSES:
        bpy.utils.register_class(cls)


def unregister() -> None:
    """Unregister SurfaceForge UI operators."""
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
