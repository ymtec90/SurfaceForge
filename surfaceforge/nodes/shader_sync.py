# SPDX-License-Identifier: GPL-3.0-or-later
"""Dual-Mode Shader Preview bump sync and Mask Preview overlay with clean restore."""

from __future__ import annotations

from typing import Any

import bpy

from ..core.units import get_scene_unit_scale, mm_to_blender_units
from ..textures.catalog import get_preset, preset_param_values
from ..textures.heightmap import build_heightmap_sampler
from ..textures.procedural_builder import build_procedural_pattern
from .layer_engine import get_active_layers
from .projections import build_coordinate_space, evaluate_projected_pattern

_PREVIEW_NODE_PREFIX = "SF_Preview_"
_TEMP_MAT_PROP = "sf_temp_preview_mat"
_ORIG_NORMAL_NODE_PROP = "sf_orig_normal_from_node"
_ORIG_NORMAL_SOCK_PROP = "sf_orig_normal_from_socket"
_ORIG_SURF_NODE_PROP = "sf_orig_surface_from_node"
_ORIG_SURF_SOCK_PROP = "sf_orig_surface_from_socket"


def _find_material_output(nt: Any) -> Any:
    for node in nt.nodes:
        if node.type == "OUTPUT_MATERIAL" and getattr(node, "is_active_output", True):
            return node
    for node in nt.nodes:
        if node.type == "OUTPUT_MATERIAL":
            return node
    return None


def _find_principled_bsdf(nt: Any) -> Any:
    for node in nt.nodes:
        if node.type == "BSDF_PRINCIPLED":
            return node
    return None


def _snapshot_link(mat: Any, target_socket: Any, node_prop: str, sock_prop: str) -> None:
    if node_prop in mat:
        return
    if target_socket.is_linked:
        link = target_socket.links[0]
        mat[node_prop] = link.from_node.name
        mat[sock_prop] = link.from_socket.name
    else:
        mat[node_prop] = ""
        mat[sock_prop] = ""


def _restore_socket_link(
    mat: Any, nt: Any, target_socket: Any, node_prop: str, sock_prop: str
) -> None:
    if node_prop not in mat:
        return
    # Remove any preview links currently attached to target_socket
    for link in list(target_socket.links):
        if link.from_node.name.startswith(_PREVIEW_NODE_PREFIX):
            nt.links.remove(link)

    orig_node_name = str(mat.get(node_prop, ""))
    orig_sock_name = str(mat.get(sock_prop, ""))
    if orig_node_name and orig_sock_name:
        orig_node = nt.nodes.get(orig_node_name)
        if orig_node is not None and orig_sock_name in orig_node.outputs:
            nt.links.new(orig_node.outputs[orig_sock_name], target_socket)

    del mat[node_prop]
    if sock_prop in mat:
        del mat[sock_prop]


def _remove_preview_nodes(nt: Any) -> None:
    for node in list(nt.nodes):
        if node.name.startswith(_PREVIEW_NODE_PREFIX):
            nt.nodes.remove(node)


def restore_original_materials(obj: Any) -> None:
    """Remove all SurfaceForge temporary shader/mask overlays and restore exact original links."""
    if obj is None or getattr(obj, "type", None) != "MESH" or obj.data is None:
        return

    mats_to_drop: list[int] = []
    for idx, mat in enumerate(list(obj.data.materials)):
        if mat is None:
            continue
        if mat.get(_TEMP_MAT_PROP, False):
            mats_to_drop.append(idx)
            continue
        if not mat.use_nodes or mat.node_tree is None:
            continue
        nt = mat.node_tree
        out_node = _find_material_output(nt)
        if out_node is not None and "Surface" in out_node.inputs:
            _restore_socket_link(
                mat, nt, out_node.inputs["Surface"], _ORIG_SURF_NODE_PROP, _ORIG_SURF_SOCK_PROP
            )
        bsdf = _find_principled_bsdf(nt)
        if bsdf is not None and "Normal" in bsdf.inputs:
            _restore_socket_link(
                mat, nt, bsdf.inputs["Normal"], _ORIG_NORMAL_NODE_PROP, _ORIG_NORMAL_SOCK_PROP
            )
        _remove_preview_nodes(nt)

    for idx in reversed(mats_to_drop):
        mat = obj.data.materials[idx]
        obj.data.materials.pop(index=idx)
        if mat is not None and mat.users == 0:
            bpy.data.materials.remove(mat)


def _ensure_material(obj: Any) -> Any:
    for mat in obj.data.materials:
        if mat is not None:
            if not mat.use_nodes:
                mat.use_nodes = True
            return mat
    mat = bpy.data.materials.new(name=f"SF_Preview_{obj.name}")
    mat.use_nodes = True
    mat[_TEMP_MAT_PROP] = True
    obj.data.materials.append(mat)
    return mat


def _tag_new_nodes(nt: Any, existing_names: set[str]) -> None:
    for node in nt.nodes:
        if node.name not in existing_names and not node.name.startswith(_PREVIEW_NODE_PREFIX):
            node.name = f"{_PREVIEW_NODE_PREFIX}{node.name}"


def sync_shader_preview(obj: Any, scene: Any = None) -> None:
    """Attach non-destructive Shader Bump overlay matching active SurfaceForge layers."""
    if obj is None or getattr(obj, "type", None) != "MESH" or obj.data is None:
        return
    sf = getattr(obj, "surfaceforge", None)
    if sf is None:
        return

    restore_original_materials(obj)
    active_layers = get_active_layers(sf)
    if not active_layers:
        return

    mat = _ensure_material(obj)
    nt = mat.node_tree
    bsdf = _find_principled_bsdf(nt)
    if bsdf is None:
        return

    existing_names = {n.name for n in nt.nodes}
    _snapshot_link(mat, bsdf.inputs["Normal"], _ORIG_NORMAL_NODE_PROP, _ORIG_NORMAL_SOCK_PROP)

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    unit_scale = get_scene_unit_scale(scene)
    sx, sy, sz = (
        max(abs(float(obj.scale.x)), 1e-6),
        max(abs(float(obj.scale.y)), 1e-6),
        max(abs(float(obj.scale.z)), 1e-6),
    )

    layer = active_layers[0]
    preset = get_preset(getattr(layer, "preset_id", "diamond_knurling"))
    coord_vec = build_coordinate_space(
        node_tree=nt,
        pos_socket=tex_coord.outputs["Object"],
        scale_mm=float(getattr(layer, "scale_mm", 4.0)),
        obj_scale=(sx, sy, sz),
        unit_scale=unit_scale,
        loc_mm=tuple(getattr(layer, "location_mm", (0.0, 0.0, 0.0))),
        rot_euler=tuple(getattr(layer, "rotation_euler", (0.0, 0.0, 0.0))),
        tile_stretch=tuple(getattr(layer, "tile_stretch", (1.0, 1.0))),
        gizmo_obj=None,
    )

    is_hm = getattr(layer, "source_type", "PROCEDURAL") == "HEIGHTMAP"
    image = getattr(layer, "heightmap_image", None)

    def _pattern_fn(vec_sock: Any) -> Any:
        if is_hm and image is not None:
            return build_heightmap_sampler(
                nt, vec_sock, image, normalize=bool(getattr(layer, "heightmap_normalize", True))
            )
        if preset is not None:
            params = preset_param_values(preset, layer)
            return build_procedural_pattern(
                nt, vec_sock, preset, params=params, seed=int(getattr(layer, "seed", 0))
            )
        val = nt.nodes.new("ShaderNodeValue")
        val.outputs[0].default_value = 0.5
        return val.outputs[0]

    height_scalar = evaluate_projected_pattern(
        node_tree=nt,
        projection_mode=getattr(layer, "projection", "TRIPLANAR"),
        pattern_fn=_pattern_fn,
        coord_vec=coord_vec,
        normal_world=tex_coord.outputs["Normal"],
        triplanar_blend=float(getattr(layer, "triplanar_blend", 0.35)),
        axis=getattr(layer, "projection_axis", "Z"),
        uv_map_name=getattr(layer, "uv_map_name", "UVMap"),
        tile_stretch=tuple(getattr(layer, "tile_stretch", (1.0, 1.0))),
        scale_mm=float(getattr(layer, "scale_mm", 4.0)),
    )

    bump = nt.nodes.new("ShaderNodeBump")
    bump.invert = getattr(layer, "direction", "EMBOSS") == "DEBOSS"
    bump.inputs["Strength"].default_value = float(getattr(layer, "opacity", 1.0))
    bump.inputs["Distance"].default_value = mm_to_blender_units(
        float(getattr(layer, "depth_mm", 0.35)), scene
    )
    nt.links.new(height_scalar, bump.inputs["Height"])

    orig_node_name = str(mat.get(_ORIG_NORMAL_NODE_PROP, ""))
    orig_sock_name = str(mat.get(_ORIG_NORMAL_SOCK_PROP, ""))
    if orig_node_name and orig_sock_name:
        orig_node = nt.nodes.get(orig_node_name)
        if orig_node is not None and orig_sock_name in orig_node.outputs:
            nt.links.new(orig_node.outputs[orig_sock_name], bump.inputs["Normal"])

    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    _tag_new_nodes(nt, existing_names)


def sync_mask_preview_shader(obj: Any) -> None:
    """Attach a high-contrast emission overlay displaying the combined ``sf_combined_mask``."""
    if obj is None or getattr(obj, "type", None) != "MESH" or obj.data is None:
        return
    restore_original_materials(obj)
    mat = _ensure_material(obj)
    nt = mat.node_tree
    out_node = _find_material_output(nt)
    if out_node is None:
        return

    existing_names = {n.name for n in nt.nodes}
    _snapshot_link(mat, out_node.inputs["Surface"], _ORIG_SURF_NODE_PROP, _ORIG_SURF_SOCK_PROP)

    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "sf_combined_mask"

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.08, 0.14, 0.45, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.15, 0.95, 0.35, 1.0)
    nt.links.new(attr.outputs["Fac"], ramp.inputs["Fac"])

    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out_node.inputs["Surface"])

    _tag_new_nodes(nt, existing_names)
