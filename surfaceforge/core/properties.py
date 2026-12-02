# SPDX-License-Identifier: GPL-3.0-or-later
"""Blender PropertyGroups and Add-on Preferences for SurfaceForge."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

import bpy
from bpy.props import (
    BoolProperty,
    CollectionProperty,
    EnumProperty,
    FloatProperty,
    FloatVectorProperty,
    IntProperty,
    PointerProperty,
    StringProperty,
)

# Callback hooks injected by UI / Node engine during registration to keep core decoupled.
_sync_callback: Callable[[Any, Any], None] | None = None
_gallery_items_callback: Callable[[Any, Any], list[tuple[str, str, str, int, int]]] | None = None
_suspend_updates_depth: int = 0


def set_sync_callback(fn: Callable[[Any, Any], None] | None) -> None:
    """Register the function called when SurfaceForge object properties change."""
    global _sync_callback
    _sync_callback = fn


def set_gallery_items_callback(
    fn: Callable[[Any, Any], list[tuple[str, str, str, int, int]]] | None,
) -> None:
    """Register the dynamic EnumProperty items callback for the thumbnail gallery."""
    global _gallery_items_callback
    _gallery_items_callback = fn


@contextmanager
def suspend_property_updates() -> Iterator[None]:
    """Temporarily suppress automatic node-tree rebuilds during batch property updates."""
    global _suspend_updates_depth
    _suspend_updates_depth += 1
    try:
        yield
    finally:
        _suspend_updates_depth = max(0, _suspend_updates_depth - 1)


def _find_owner_mesh_object(context: Any, id_data: Any) -> Any:
    """Resolve the owning Mesh object from ``id_data`` or ``context``."""
    if id_data is not None and getattr(id_data, "type", None) == "MESH":
        return id_data
    if context is not None and getattr(context, "object", None) is not None:
        obj = context.object
        if getattr(obj, "type", None) == "MESH":
            return obj
    return None


def _on_property_update(self: Any, context: Any) -> None:
    """Trigger live Geometry Nodes / Shader Preview sync when enabled."""
    if _suspend_updates_depth > 0 or _sync_callback is None:
        return
    obj = _find_owner_mesh_object(context, getattr(self, "id_data", None))
    if obj is None:
        return
    sf = getattr(obj, "surfaceforge", None)
    if sf is None or not sf.enabled:
        return
    scene = getattr(context, "scene", None) if context is not None else None
    _sync_callback(obj, scene)


def _dynamic_gallery_items(self: Any, context: Any) -> list[tuple[str, str, str, int, int]]:
    """Delegate gallery items lookup to the registered previews callback."""
    if _gallery_items_callback is not None:
        items = _gallery_items_callback(self, context)
        if items:
            return items
    return [("diamond_knurling", "Diamond Knurling", "Default preset", 0, 0)]


BLEND_MODE_ITEMS = [
    ("ADD", "Add", "Add layer height to previous layers"),
    ("SUBTRACT", "Subtract", "Subtract layer height from previous layers"),
    ("MIX", "Mix", "Linearly blend layer height with previous layers"),
    ("MULTIPLY", "Multiply", "Multiply previous height by normalized layer height"),
    ("MIN", "Min", "Take minimum height between layers"),
    ("MAX", "Max", "Take maximum height between layers"),
    ("OVERLAY", "Overlay", "High-contrast overlay blend"),
]

DIRECTION_ITEMS = [
    ("EMBOSS", "Emboss", "Displace outward along surface normal"),
    ("DEBOSS", "Deboss", "Displace inward into the surface"),
    ("CENTERED", "Centered", "Displace symmetrically around midlevel"),
]

PROJECTION_ITEMS = [
    ("TRIPLANAR", "Triplanar (No UV)", "Seamless box projection without UVs"),
    ("PROCEDURAL_3D", "Procedural 3D", "Continuous 3D object-space coordinates"),
    ("CYLINDRICAL", "Cylindrical", "Cylindrical wrap around chosen axis"),
    ("SPHERICAL", "Spherical", "Spherical projection around object center"),
    ("UV", "UV Map", "Use an explicit mesh UV map"),
]

AXIS_ITEMS = [
    ("Z", "Z Axis", "Project along Z axis"),
    ("Y", "Y Axis", "Project along Y axis"),
    ("X", "X Axis", "Project along X axis"),
]

MASK_TYPE_ITEMS = [
    ("NONE", "None", "No manual mask"),
    ("VERTEX_GROUP", "Vertex Group", "Mask using a Vertex Group (Weight Paint)"),
    ("FACE_SET", "Face Set", "Mask using a Sculpt Face Set ID"),
    ("FACE_ATTR", "Face Selection Attr", "Mask using a saved boolean face attribute"),
    ("MATERIAL", "Material Slot", "Restrict to a specific material slot index"),
    ("PROXIMITY", "3D Object Proximity", "Mask by distance to a target object or Empty"),
]

MASK_COMBINE_ITEMS = [
    ("MULTIPLY", "Multiply", "Multiply mask with combined protections"),
    ("ADD", "Add", "Add mask contribution (clamped to 1.0)"),
    ("SUBTRACT", "Subtract", "Subtract mask contribution (clamped to 0.0)"),
    ("INTERSECT", "Intersect (Min)", "Take minimum of masks"),
]

PRINTER_PROFILE_ITEMS = [
    ("FDM_STANDARD", "FDM Standard (0.4 mm)", "Standard 0.4 mm nozzle FDM profile"),
    ("FDM_FINE", "FDM Fine (0.2 mm)", "High-detail 0.2 mm nozzle FDM profile"),
    ("RESIN_SLA", "Resin SLA/MSLA", "High-resolution 4K-12K resin profile"),
    ("CUSTOM", "Custom", "User-defined custom print parameters"),
]

PREVIEW_MODE_ITEMS = [
    ("SHADER", "Shader", "Instant bump/normal preview without heavy geometry"),
    ("VIEWPORT", "Viewport", "Live geometry displacement at reduced viewport density"),
    ("PRINT", "Print", "Full physical print resolution in millimeters"),
]

PREP_MODE_ITEMS = [
    ("NONE", "None (Use Existing Mesh)", "Do not subdivide or remesh before displacement"),
    ("SUBDIVIDE_SIMPLE", "Subdivide (Simple)", "Uniform simple mesh subdivision"),
    ("SUBDIVIDE_CATMULL", "Subdivide (Catmull-Clark)", "Smooth Catmull-Clark subdivision"),
    ("VOXEL_REMESH", "Voxel Remesh (mm)", "Watertight voxel remesh ideal for raw CAD/STL"),
    ("LOCALIZED", "Localized Mask Subdiv", "Subdivide only faces inside active masks"),
]

CATEGORY_FILTER_ITEMS = [
    ("ALL", "All Categories", "Show all texture presets"),
    ("fabrics", "Fabrics", "Woven textiles, knits, and carbon fiber"),
    ("wood_organic", "Wood & Organic", "Wood grains, bark, leather, and scales"),
    ("industrial_grip", "Industrial & Grip", "Knurling, dimples, and technical grips"),
    ("stone_concrete", "Stone & Concrete", "Concrete, plaster, rock, and stone"),
    ("geometric", "Geometric", "Honeycombs, ripples, grids, and tessellations"),
    ("fuzzy_noise", "Fuzzy & Noise", "Controlled fuzzy skin, stippling, and noise"),
    ("custom", "Community Packs", "External heightmaps and community texture packs"),
]


class SURFACEFORGE_PG_layer(bpy.types.PropertyGroup):
    """Single non-destructive texture layer in the SurfaceForge stack."""

    name: StringProperty(name="Name", default="Diamond Knurling")
    preset_id: StringProperty(
        name="Preset ID", default="diamond_knurling", update=_on_property_update
    )
    source_type: EnumProperty(
        name="Source Type",
        items=[
            ("PROCEDURAL", "Procedural", "Built-in or pack procedural node generator"),
            ("HEIGHTMAP", "Heightmap Image", "External 8/16/32-bit heightmap texture"),
        ],
        default="PROCEDURAL",
        update=_on_property_update,
    )
    enabled: BoolProperty(name="Enabled", default=True, update=_on_property_update)
    solo: BoolProperty(name="Solo", default=False, update=_on_property_update)
    blend_mode: EnumProperty(
        name="Blend Mode",
        items=BLEND_MODE_ITEMS,
        default="ADD",
        update=_on_property_update,
    )
    opacity: FloatProperty(
        name="Opacity",
        default=1.0,
        min=0.0,
        max=1.0,
        subtype="FACTOR",
        update=_on_property_update,
    )

    direction: EnumProperty(
        name="Direction",
        items=DIRECTION_ITEMS,
        default="EMBOSS",
        update=_on_property_update,
    )
    midlevel: FloatProperty(
        name="Midlevel",
        default=0.5,
        min=0.0,
        max=1.0,
        subtype="FACTOR",
        update=_on_property_update,
    )
    invert: BoolProperty(name="Invert Height", default=False, update=_on_property_update)

    depth_mm: FloatProperty(
        name="Depth (mm)",
        description="Physical displacement depth in millimeters",
        default=0.35,
        min=0.01,
        max=10.0,
        precision=3,
        update=_on_property_update,
    )
    scale_mm: FloatProperty(
        name="Scale (mm)",
        description="Physical pattern repeat size in millimeters",
        default=4.0,
        min=0.05,
        max=1000.0,
        precision=2,
        update=_on_property_update,
    )
    offset_mm: FloatProperty(
        name="Offset (mm)",
        description="Constant height offset in millimeters",
        default=0.0,
        min=-5.0,
        max=5.0,
        precision=3,
        update=_on_property_update,
    )

    contrast: FloatProperty(
        name="Contrast",
        default=1.0,
        min=0.1,
        max=5.0,
        update=_on_property_update,
    )
    gamma: FloatProperty(
        name="Gamma",
        default=1.0,
        min=0.2,
        max=5.0,
        update=_on_property_update,
    )
    clamp_min: FloatProperty(
        name="Clamp Min",
        default=0.0,
        min=0.0,
        max=1.0,
        subtype="FACTOR",
        update=_on_property_update,
    )
    clamp_max: FloatProperty(
        name="Clamp Max",
        default=1.0,
        min=0.0,
        max=1.0,
        subtype="FACTOR",
        update=_on_property_update,
    )
    smooth_iterations: IntProperty(
        name="Pre-Smooth",
        description="Blur iterations applied to pattern height before displacement",
        default=0,
        min=0,
        max=16,
        update=_on_property_update,
    )

    projection: EnumProperty(
        name="Projection",
        items=PROJECTION_ITEMS,
        default="TRIPLANAR",
        update=_on_property_update,
    )
    triplanar_blend: FloatProperty(
        name="Triplanar Blend",
        default=0.35,
        min=0.0,
        max=1.0,
        subtype="FACTOR",
        update=_on_property_update,
    )
    projection_axis: EnumProperty(
        name="Axis",
        items=AXIS_ITEMS,
        default="Z",
        update=_on_property_update,
    )
    uv_map_name: StringProperty(
        name="UV Map",
        default="UVMap",
        update=_on_property_update,
    )

    location_mm: FloatVectorProperty(
        name="Location (mm)",
        size=3,
        default=(0.0, 0.0, 0.0),
        update=_on_property_update,
    )
    rotation_euler: FloatVectorProperty(
        name="Rotation",
        size=3,
        default=(0.0, 0.0, 0.0),
        subtype="EULER",
        update=_on_property_update,
    )
    tile_stretch: FloatVectorProperty(
        name="Tile Stretch",
        size=2,
        default=(1.0, 1.0),
        min=0.05,
        max=50.0,
        update=_on_property_update,
    )
    gizmo_object: PointerProperty(
        name="3D Gizmo Empty",
        type=bpy.types.Object,
        update=_on_property_update,
    )

    heightmap_image: PointerProperty(
        name="Heightmap Image",
        type=bpy.types.Image,
        update=_on_property_update,
    )
    heightmap_path: StringProperty(
        name="Heightmap Path",
        subtype="FILE_PATH",
        default="",
    )
    heightmap_normalize: BoolProperty(
        name="Normalize [0..1]",
        default=True,
        update=_on_property_update,
    )
    heightmap_pre_smooth: IntProperty(
        name="8-Bit Anti-Stairstep Blur",
        default=1,
        min=0,
        max=8,
        update=_on_property_update,
    )

    # Generic slots mapped dynamically to the active preset's 2-6 ParamSpecs
    param_1: FloatProperty(name="Param 1", default=0.5, update=_on_property_update)
    param_2: FloatProperty(name="Param 2", default=0.5, update=_on_property_update)
    param_3: FloatProperty(name="Param 3", default=0.5, update=_on_property_update)
    param_4: FloatProperty(name="Param 4", default=0.5, update=_on_property_update)
    param_5: FloatProperty(name="Param 5", default=0.5, update=_on_property_update)
    param_6: FloatProperty(name="Param 6", default=0.5, update=_on_property_update)
    seed: IntProperty(name="Seed", default=0, min=0, max=9999, update=_on_property_update)

    # Per-layer manual mask
    mask_type: EnumProperty(
        name="Layer Mask",
        items=MASK_TYPE_ITEMS,
        default="NONE",
        update=_on_property_update,
    )
    mask_vertex_group: StringProperty(
        name="Vertex Group",
        default="",
        update=_on_property_update,
    )
    mask_face_set_id: IntProperty(
        name="Face Set ID",
        default=1,
        min=0,
        update=_on_property_update,
    )
    mask_face_attr: StringProperty(
        name="Face Attribute",
        default="sf_face_mask",
        update=_on_property_update,
    )
    mask_material_index: IntProperty(
        name="Material Slot",
        default=0,
        min=0,
        update=_on_property_update,
    )
    mask_proximity_object: PointerProperty(
        name="Proximity Object",
        type=bpy.types.Object,
        update=_on_property_update,
    )
    mask_proximity_radius_mm: FloatProperty(
        name="Radius (mm)",
        default=8.0,
        min=0.05,
        max=500.0,
        update=_on_property_update,
    )
    mask_proximity_falloff_mm: FloatProperty(
        name="Falloff (mm)",
        default=3.0,
        min=0.0,
        max=200.0,
        update=_on_property_update,
    )
    mask_invert: BoolProperty(name="Invert Mask", default=False, update=_on_property_update)
    mask_feather_mm: FloatProperty(
        name="Feather (mm)",
        default=0.5,
        min=0.0,
        max=50.0,
        update=_on_property_update,
    )
    mask_combine_mode: EnumProperty(
        name="Combine Mode",
        items=MASK_COMBINE_ITEMS,
        default="MULTIPLY",
        update=_on_property_update,
    )


class SURFACEFORGE_PG_settings(bpy.types.PropertyGroup):
    """Root SurfaceForge settings attached to every Mesh Object."""

    enabled: BoolProperty(name="SurfaceForge Enabled", default=False)
    printer_profile: EnumProperty(
        name="Printer Profile",
        items=PRINTER_PROFILE_ITEMS,
        default="FDM_STANDARD",
    )
    preview_mode: EnumProperty(
        name="Preview Mode",
        items=PREVIEW_MODE_ITEMS,
        default="VIEWPORT",
    )

    prep_mode: EnumProperty(
        name="Auto-Prep",
        items=PREP_MODE_ITEMS,
        default="SUBDIVIDE_SIMPLE",
        update=_on_property_update,
    )
    subdiv_levels: IntProperty(
        name="Subdiv Levels",
        default=2,
        min=0,
        max=5,
        update=_on_property_update,
    )
    viewport_resolution_multiplier: FloatProperty(
        name="Viewport Multiplier",
        description="Edge length multiplier used in Viewport Geometry mode for faster feedback",
        default=2.0,
        min=1.0,
        max=4.0,
        update=_on_property_update,
    )
    target_edge_mm: FloatProperty(
        name="Target Edge (mm)",
        description="Physical target edge or voxel size in millimeters for Print Resolution",
        default=0.25,
        min=0.02,
        max=2.0,
        precision=3,
        update=_on_property_update,
    )
    max_safe_vertices: IntProperty(
        name="Max Safe Vertices",
        default=2_500_000,
        min=100_000,
        max=10_000_000,
    )
    allow_high_vertex_count: BoolProperty(
        name="Confirm High Vertex Count",
        default=False,
    )

    # Real-time 3D Print Protections
    protect_base_z: BoolProperty(
        name="Base / Build Plate Z",
        description="Keep bottom contact faces flat on the print bed",
        default=True,
        update=_on_property_update,
    )
    base_margin_mm: FloatProperty(
        name="Base Margin (mm)",
        default=1.20,
        min=0.0,
        max=50.0,
        precision=2,
        update=_on_property_update,
    )
    base_feather_mm: FloatProperty(
        name="Base Feather (mm)",
        default=0.80,
        min=0.0,
        max=20.0,
        precision=2,
        update=_on_property_update,
    )

    protect_overhangs: BoolProperty(
        name="Overhang Guard",
        description="Attenuate displacement on steep downward-facing overhangs",
        default=True,
        update=_on_property_update,
    )
    overhang_angle_deg: FloatProperty(
        name="Max Overhang Angle",
        default=45.0,
        min=5.0,
        max=85.0,
        precision=1,
        update=_on_property_update,
    )
    overhang_feather_deg: FloatProperty(
        name="Overhang Feather (deg)",
        default=8.0,
        min=1.0,
        max=30.0,
        precision=1,
        update=_on_property_update,
    )

    protect_sharp_edges: BoolProperty(
        name="Sharp Edge / Holes Guard",
        description="Preserve mechanical chamfers, holes, and sharp/creased edges",
        default=True,
        update=_on_property_update,
    )
    sharp_edge_angle_deg: FloatProperty(
        name="Edge Angle Threshold",
        default=35.0,
        min=10.0,
        max=120.0,
        precision=1,
        update=_on_property_update,
    )
    sharp_edge_buffer_mm: FloatProperty(
        name="Edge Buffer (mm)",
        default=0.80,
        min=0.0,
        max=10.0,
        precision=2,
        update=_on_property_update,
    )

    # Global manual mask
    global_mask_type: EnumProperty(
        name="Global Mask",
        items=MASK_TYPE_ITEMS,
        default="NONE",
        update=_on_property_update,
    )
    global_mask_vgroup: StringProperty(
        name="Global Vertex Group",
        default="",
        update=_on_property_update,
    )
    global_mask_face_set_id: IntProperty(
        name="Global Face Set ID",
        default=1,
        min=0,
        update=_on_property_update,
    )
    global_mask_face_attr: StringProperty(
        name="Global Face Attr",
        default="sf_global_face_mask",
        update=_on_property_update,
    )
    global_mask_material_index: IntProperty(
        name="Global Material Slot",
        default=0,
        min=0,
        update=_on_property_update,
    )
    global_mask_proximity_object: PointerProperty(
        name="Global Proximity Object",
        type=bpy.types.Object,
        update=_on_property_update,
    )
    global_mask_proximity_radius_mm: FloatProperty(
        name="Global Proximity Radius (mm)",
        default=8.0,
        min=0.05,
        max=500.0,
        update=_on_property_update,
    )
    global_mask_proximity_falloff_mm: FloatProperty(
        name="Global Proximity Falloff (mm)",
        default=3.0,
        min=0.0,
        max=200.0,
        update=_on_property_update,
    )
    global_mask_combine_mode: EnumProperty(
        name="Global Mask Combine",
        items=MASK_COMBINE_ITEMS,
        default="MULTIPLY",
        update=_on_property_update,
    )
    global_mask_invert: BoolProperty(
        name="Invert Global Mask",
        default=False,
        update=_on_property_update,
    )
    global_mask_feather_mm: FloatProperty(
        name="Global Feather (mm)",
        default=0.5,
        min=0.0,
        max=50.0,
        update=_on_property_update,
    )

    preview_mask_mode: BoolProperty(
        name="Preview Mask",
        default=False,
        update=_on_property_update,
    )

    # UI Gallery filters
    gallery_category: EnumProperty(
        name="Category",
        items=CATEGORY_FILTER_ITEMS,
        default="ALL",
    )
    gallery_search: StringProperty(
        name="Search",
        description="Filter textures by name or tag",
        default="",
    )
    gallery_selected: EnumProperty(
        name="Texture Preset",
        items=_dynamic_gallery_items,
    )

    # Layer Stack
    layers: CollectionProperty(type=SURFACEFORGE_PG_layer)
    active_layer_index: IntProperty(name="Active Layer", default=0)

    # Cached diagnostic & validation strings
    topology_health_status: StringProperty(default="OK")
    topology_health_summary: StringProperty(default="Not analyzed yet")
    estimated_print_verts: IntProperty(default=0)
    last_check_manifold: BoolProperty(default=True)
    last_check_summary: StringProperty(default="Run 'Check Mesh' to validate manifoldness")
    last_dims_mm: StringProperty(default="-")
    last_tri_count: IntProperty(default=0)

    # Export controls
    export_decimate_enabled: BoolProperty(name="Decimate Export", default=False)
    export_decimate_ratio: FloatProperty(
        name="Decimate Ratio",
        default=0.80,
        min=0.10,
        max=1.00,
        subtype="FACTOR",
    )
    export_auto_repair: BoolProperty(name="Auto-Repair Non-Manifold", default=False)
    export_merge_distance_mm: FloatProperty(
        name="Merge Tolerance (mm)",
        default=0.001,
        min=0.0001,
        max=0.1,
        precision=4,
    )


class SURFACEFORGE_PG_preferences(bpy.types.AddonPreferences):
    """Extension preferences for SurfaceForge."""

    bl_idname = __package__.split(".")[0] if __package__ else "surfaceforge"

    extra_pack_directories: StringProperty(
        name="Community Texture Pack Directories",
        description="Semicolon-separated paths to folders containing community pack.json packs",
        default="",
    )
    default_max_safe_vertices: IntProperty(
        name="Default Max Safe Vertices",
        default=2_500_000,
        min=100_000,
        max=10_000_000,
    )
    auto_register_asset_library: BoolProperty(
        name="Auto-Register Asset Library",
        default=True,
    )

    def draw(self, context: Any) -> None:
        layout = self.layout
        layout.prop(self, "extra_pack_directories")
        layout.prop(self, "default_max_safe_vertices")
        layout.prop(self, "auto_register_asset_library")
        layout.operator("surfaceforge.refresh_packs", icon="FILE_REFRESH")


_CLASSES = (
    SURFACEFORGE_PG_layer,
    SURFACEFORGE_PG_settings,
    SURFACEFORGE_PG_preferences,
)


def register() -> None:
    """Register SurfaceForge property groups and attach ``Object.surfaceforge``."""
    # Ensure bl_idname matches root extension package when installed as bl_ext.<repo>.surfaceforge
    pkg_root = (__package__ or "surfaceforge").rsplit(".core", 1)[0]
    SURFACEFORGE_PG_preferences.bl_idname = pkg_root
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Object.surfaceforge = PointerProperty(type=SURFACEFORGE_PG_settings)


def unregister() -> None:
    """Unregister SurfaceForge property groups cleanly."""
    if hasattr(bpy.types.Object, "surfaceforge"):
        del bpy.types.Object.surfaceforge
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
