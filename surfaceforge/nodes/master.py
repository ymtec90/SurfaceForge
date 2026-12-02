# SPDX-License-Identifier: GPL-3.0-or-later
"""Master Geometry Nodes modifier builder, Dual-Mode orchestration, and live sync."""

from __future__ import annotations

from typing import Any

import bpy

from ..core.compat import ensure_interface_socket
from ..core.units import get_object_world_scale, get_scale_compensation_vector, get_scene_unit_scale
from ..core.versioning import CURRENT_NODE_VERSION, SURFACEFORGE_MODIFIER_NAME, tag_node_group
from .autoprep import analyze_mesh_topology, build_autoprep_stage
from .layer_engine import build_layer_stack
from .mask_nodes import build_3d_print_protection_mask, build_manual_mask, combine_masks
from .shader_sync import restore_original_materials, sync_mask_preview_shader, sync_shader_preview

COMBINED_MASK_ATTR = "sf_combined_mask"


def _node_group_name(obj: Any) -> str:
    return f"SF_Master_SurfaceForge_v{CURRENT_NODE_VERSION}_{obj.name}"


def _clear_node_tree(nt: Any) -> None:
    nt.nodes.clear()


def _vec_math(
    nt: Any, op: str, a: Any, b: Any = None, scale: float | None = None
) -> tuple[Any, Any]:
    node = nt.nodes.new("ShaderNodeVectorMath")
    node.operation = op
    if isinstance(a, (tuple, list)):
        node.inputs[0].default_value = tuple(a)
    elif a is not None:
        nt.links.new(a, node.inputs[0])
    if b is not None:
        if isinstance(b, (tuple, list)):
            node.inputs[1].default_value = tuple(b)
        else:
            nt.links.new(b, node.inputs[1])
    if scale is not None and "Scale" in node.inputs:
        node.inputs["Scale"].default_value = float(scale)
    vec_out = node.outputs.get("Vector", None)
    val_out = node.outputs.get("Value", None)
    return vec_out, val_out


def ensure_surfaceforge_modifier(obj: Any, scene: Any = None) -> Any:
    """Create or retrieve the ``SurfaceForge`` Geometry Nodes modifier and its node group."""
    mod = obj.modifiers.get(SURFACEFORGE_MODIFIER_NAME)
    if mod is None or mod.type != "NODES":
        if mod is not None:
            obj.modifiers.remove(mod)
        mod = obj.modifiers.new(name=SURFACEFORGE_MODIFIER_NAME, type="NODES")

    ng_name = _node_group_name(obj)
    ng = mod.node_group
    if ng is None or ng.bl_idname != "GeometryNodeTree":
        ng = bpy.data.node_groups.get(ng_name)
        if ng is None or ng.bl_idname != "GeometryNodeTree":
            ng = bpy.data.node_groups.new(ng_name, "GeometryNodeTree")
        mod.node_group = ng
    ensure_interface_socket(ng, "Geometry", "INPUT", "NodeSocketGeometry")
    ensure_interface_socket(ng, "Geometry", "OUTPUT", "NodeSocketGeometry")
    tag_node_group(ng, CURRENT_NODE_VERSION)
    return mod


def remove_surfaceforge_modifier(obj: Any) -> None:
    """Remove the SurfaceForge modifier and clean up temporary preview materials."""
    if obj is None or getattr(obj, "type", None) != "MESH":
        return
    restore_original_materials(obj)
    mod = obj.modifiers.get(SURFACEFORGE_MODIFIER_NAME)
    if mod is not None:
        ng = getattr(mod, "node_group", None)
        obj.modifiers.remove(mod)
        if ng is not None and ng.users == 0:
            bpy.data.node_groups.remove(ng)


def sync_surfaceforge_node_tree(obj: Any, scene: Any = None) -> Any:
    """Rebuild the programmatic Geometry Nodes tree and Dual-Mode preview for ``obj``."""
    if obj is None or getattr(obj, "type", None) != "MESH" or obj.data is None:
        return None
    sf = getattr(obj, "surfaceforge", None)
    if sf is None or not sf.enabled:
        return None

    target_scene = scene or getattr(bpy.context, "scene", None)
    mod = ensure_surfaceforge_modifier(obj, target_scene)
    ng = mod.node_group
    _clear_node_tree(ng)

    g_in = ng.nodes.new("NodeGroupInput")
    g_out = ng.nodes.new("NodeGroupOutput")

    unit_scale = get_scene_unit_scale(target_scene)
    obj_scale = get_object_world_scale(obj)
    scale_comp = get_scale_compensation_vector(obj)
    preview_mode = getattr(sf, "preview_mode", "VIEWPORT")

    # Preliminary mask (for Localized Mask Subdivision before Auto-Prep)
    prelim_print_mask = build_3d_print_protection_mask(
        node_tree=ng,
        geo_socket=g_in.outputs["Geometry"],
        settings=sf,
        obj_scale=obj_scale,
        scene=target_scene,
    )
    prelim_global = build_manual_mask(
        node_tree=ng,
        mask_type=getattr(sf, "global_mask_type", "NONE"),
        vertex_group=getattr(sf, "global_mask_vgroup", ""),
        face_set_id=int(getattr(sf, "global_mask_face_set_id", 1)),
        face_attr=getattr(sf, "global_mask_face_attr", ""),
        material_index=int(getattr(sf, "global_mask_material_index", 0)),
        proximity_obj=getattr(sf, "global_mask_proximity_object", None),
        proximity_radius_mm=float(getattr(sf, "global_mask_proximity_radius_mm", 8.0)),
        proximity_falloff_mm=float(getattr(sf, "global_mask_proximity_falloff_mm", 3.0)),
        invert=bool(getattr(sf, "global_mask_invert", False)),
        feather_mm=float(getattr(sf, "global_mask_feather_mm", 0.5)),
        target_edge_mm=float(getattr(sf, "target_edge_mm", 0.25)),
        obj_scale=obj_scale,
        scene=target_scene,
    )
    prelim_mask = combine_masks(
        ng, prelim_print_mask, prelim_global, getattr(sf, "global_mask_combine_mode", "MULTIPLY")
    )

    # Auto-Prep stage (Subdivide / Voxel Remesh / Localized)
    prepped_geo = build_autoprep_stage(
        node_tree=ng,
        geo_socket=g_in.outputs["Geometry"],
        settings=sf,
        preview_mode=preview_mode,
        prelim_mask_socket=prelim_mask,
        obj_scale=obj_scale,
        scene=target_scene,
    )

    # Re-evaluate geometry fields on post-prep geometry
    pos_node = ng.nodes.new("GeometryNodeInputPosition")
    n_in = ng.nodes.new("GeometryNodeInputNormal")
    n_scaled, _ = _vec_math(ng, "MULTIPLY", n_in.outputs["Normal"], scale_comp)
    n_world, _ = _vec_math(ng, "NORMALIZE", n_scaled)

    # Layer Stack
    combined_height_mm, union_layer_mask = build_layer_stack(
        node_tree=ng,
        settings=sf,
        pos_socket=pos_node.outputs["Position"],
        normal_world=n_world,
        obj_scale=obj_scale,
        unit_scale=unit_scale,
        scene=target_scene,
    )

    # Global 3D Print Protections + Global Manual Mask on prepped geometry
    print_mask = build_3d_print_protection_mask(
        node_tree=ng,
        geo_socket=prepped_geo,
        settings=sf,
        obj_scale=obj_scale,
        scene=target_scene,
    )
    global_manual = build_manual_mask(
        node_tree=ng,
        mask_type=getattr(sf, "global_mask_type", "NONE"),
        vertex_group=getattr(sf, "global_mask_vgroup", ""),
        face_set_id=int(getattr(sf, "global_mask_face_set_id", 1)),
        face_attr=getattr(sf, "global_mask_face_attr", ""),
        material_index=int(getattr(sf, "global_mask_material_index", 0)),
        proximity_obj=getattr(sf, "global_mask_proximity_object", None),
        proximity_radius_mm=float(getattr(sf, "global_mask_proximity_radius_mm", 8.0)),
        proximity_falloff_mm=float(getattr(sf, "global_mask_proximity_falloff_mm", 3.0)),
        invert=bool(getattr(sf, "global_mask_invert", False)),
        feather_mm=float(getattr(sf, "global_mask_feather_mm", 0.5)),
        target_edge_mm=float(getattr(sf, "target_edge_mm", 0.25)),
        obj_scale=obj_scale,
        scene=target_scene,
    )
    final_mask = combine_masks(
        ng, print_mask, global_manual, getattr(sf, "global_mask_combine_mode", "MULTIPLY")
    )

    # Multiply combined height (mm) by final_mask
    mul_height = ng.nodes.new("ShaderNodeMath")
    mul_height.operation = "MULTIPLY"
    ng.links.new(combined_height_mm, mul_height.inputs[0])
    ng.links.new(final_mask, mul_height.inputs[1])

    # Store combined mask for Preview Mask shader & debugging
    vis_mask = ng.nodes.new("ShaderNodeMath")
    vis_mask.operation = "MULTIPLY"
    vis_mask.use_clamp = True
    ng.links.new(final_mask, vis_mask.inputs[0])
    ng.links.new(union_layer_mask, vis_mask.inputs[1])

    store_mask = ng.nodes.new("GeometryNodeStoreNamedAttribute")
    store_mask.data_type = "FLOAT"
    store_mask.domain = "POINT"
    ng.links.new(prepped_geo, store_mask.inputs["Geometry"])
    store_mask.inputs["Name"].default_value = COMBINED_MASK_ATTR
    ng.links.new(vis_mask.outputs["Value"], store_mask.inputs["Value"])

    # Convert physical mm height to Blender Units and compensate object scale
    mm_to_bu = 0.001 / unit_scale
    disp_active = 0.0 if preview_mode == "SHADER" else 1.0
    bu_height = ng.nodes.new("ShaderNodeMath")
    bu_height.operation = "MULTIPLY"
    ng.links.new(mul_height.outputs["Value"], bu_height.inputs[0])
    bu_height.inputs[1].default_value = mm_to_bu * disp_active

    disp_world, _ = _vec_math(ng, "SCALE", n_world)
    ng.links.new(bu_height.outputs["Value"], disp_world.node.inputs["Scale"])
    disp_obj, _ = _vec_math(ng, "MULTIPLY", disp_world, scale_comp)

    set_pos = ng.nodes.new("GeometryNodeSetPosition")
    ng.links.new(store_mask.outputs["Geometry"], set_pos.inputs["Geometry"])
    ng.links.new(disp_obj, set_pos.inputs["Offset"])
    ng.links.new(set_pos.outputs["Geometry"], g_out.inputs["Geometry"])

    tag_node_group(ng, CURRENT_NODE_VERSION)

    # Dual-Mode Shader / Mask Preview sync
    if getattr(sf, "preview_mask_mode", False):
        sync_mask_preview_shader(obj)
    elif preview_mode == "SHADER":
        sync_shader_preview(obj, target_scene)
    else:
        restore_original_materials(obj)

    return mod


def refresh_topology_diagnostics(obj: Any, scene: Any = None) -> None:
    """Update cached topology health and estimated vertex counts on ``obj.surfaceforge``."""
    if obj is None or getattr(obj, "type", None) != "MESH":
        return
    sf = getattr(obj, "surfaceforge", None)
    if sf is None:
        return
    report = analyze_mesh_topology(obj, scene)
    sf.topology_health_status = report.status
    sf.topology_health_summary = report.summary
    from ..core.units import estimate_vertex_count

    sf.estimated_print_verts = estimate_vertex_count(
        obj=obj,
        scene=scene,
        prep_mode=sf.prep_mode,
        target_edge_mm=sf.target_edge_mm,
        subdiv_levels=sf.subdiv_levels,
    )
