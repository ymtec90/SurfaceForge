# SPDX-License-Identifier: GPL-3.0-or-later
"""Multi-layer texture stack evaluation, height profiling, and blend modes."""

from __future__ import annotations

from typing import Any

from ..core.compat import configure_map_range_node, configure_mix_node
from ..textures.catalog import get_preset, preset_param_values
from ..textures.heightmap import build_heightmap_sampler, load_heightmap_image
from ..textures.procedural_builder import build_procedural_pattern
from .mask_nodes import build_manual_mask
from .projections import build_coordinate_space, evaluate_projected_pattern


def _const_float(node_tree: Any, val: float) -> Any:
    node = node_tree.nodes.new("ShaderNodeValue")
    node.outputs[0].default_value = float(val)
    return node.outputs[0]


def _math(node_tree: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    node = node_tree.nodes.new("ShaderNodeMath")
    node.operation = op
    node.use_clamp = clamp
    if isinstance(a, (int, float)):
        node.inputs[0].default_value = float(a)
    elif a is not None:
        node_tree.links.new(a, node.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)):
            node.inputs[1].default_value = float(b)
        else:
            node_tree.links.new(b, node.inputs[1])
    return node.outputs["Value"]


def _mix_float(
    node_tree: Any, factor: Any, a: Any, b: Any, blend_type: str = "MIX", clamp_result: bool = False
) -> Any:
    node = node_tree.nodes.new("ShaderNodeMix")
    f_s, a_s, b_s, r_s = configure_mix_node(
        node, data_type="FLOAT", blend_type=blend_type, clamp_factor=True, clamp_result=clamp_result
    )
    if isinstance(factor, (int, float)):
        f_s.default_value = float(factor)
    else:
        node_tree.links.new(factor, f_s)
    if isinstance(a, (int, float)):
        a_s.default_value = float(a)
    else:
        node_tree.links.new(a, a_s)
    if isinstance(b, (int, float)):
        b_s.default_value = float(b)
    else:
        node_tree.links.new(b, b_s)
    return r_s


def get_active_layers(settings: Any) -> list[Any]:
    """Return ordered list of layers that should contribute (respecting Solo & Enabled)."""
    layers = list(getattr(settings, "layers", []))
    solo_layers = [lyr for lyr in layers if getattr(lyr, "solo", False)]
    if solo_layers:
        return solo_layers
    return [lyr for lyr in layers if getattr(lyr, "enabled", True)]


def evaluate_layer_scalar(
    node_tree: Any,
    layer: Any,
    pos_socket: Any,
    normal_world: Any,
    obj_scale: tuple[float, float, float],
    unit_scale: float,
) -> Any:
    """Evaluate a single layer's normalized ``[0..1]`` pattern scalar in Geometry Nodes."""
    preset = get_preset(getattr(layer, "preset_id", "diamond_knurling"))
    coord_vec = build_coordinate_space(
        node_tree=node_tree,
        pos_socket=pos_socket,
        scale_mm=float(getattr(layer, "scale_mm", 4.0)),
        obj_scale=obj_scale,
        unit_scale=unit_scale,
        loc_mm=tuple(getattr(layer, "location_mm", (0.0, 0.0, 0.0))),
        rot_euler=tuple(getattr(layer, "rotation_euler", (0.0, 0.0, 0.0))),
        tile_stretch=tuple(getattr(layer, "tile_stretch", (1.0, 1.0))),
        gizmo_obj=getattr(layer, "gizmo_object", None),
    )

    is_heightmap = getattr(layer, "source_type", "PROCEDURAL") == "HEIGHTMAP" or (
        preset is not None and preset.source_type == "heightmap"
    )
    image = getattr(layer, "heightmap_image", None)
    if is_heightmap and image is None:
        hm_path = getattr(layer, "heightmap_path", "") or (preset.heightmap_file if preset else "")
        if hm_path:
            try:
                image = load_heightmap_image(hm_path)
                layer.heightmap_image = image
            except (FileNotFoundError, ValueError):
                image = None

    def _pattern_fn(vec_sock: Any) -> Any:
        if is_heightmap and image is not None:
            return build_heightmap_sampler(
                node_tree,
                vec_sock,
                image,
                normalize=bool(getattr(layer, "heightmap_normalize", True)),
            )
        if preset is not None:
            params = preset_param_values(preset, layer)
            return build_procedural_pattern(
                node_tree,
                vec_sock,
                preset,
                params=params,
                seed=int(getattr(layer, "seed", 0)),
            )
        return _const_float(node_tree, 0.5)

    val = evaluate_projected_pattern(
        node_tree=node_tree,
        projection_mode=getattr(layer, "projection", "TRIPLANAR"),
        pattern_fn=_pattern_fn,
        coord_vec=coord_vec,
        normal_world=normal_world,
        triplanar_blend=float(getattr(layer, "triplanar_blend", 0.35)),
        axis=getattr(layer, "projection_axis", "Z"),
        uv_map_name=getattr(layer, "uv_map_name", "UVMap"),
        tile_stretch=tuple(getattr(layer, "tile_stretch", (1.0, 1.0))),
        scale_mm=float(getattr(layer, "scale_mm", 4.0)),
    )

    # Pre-smoothing (helps prevent 8-bit heightmap stair-stepping or sharp noise spikes)
    smooth_iters = int(getattr(layer, "smooth_iterations", 0))
    if is_heightmap:
        smooth_iters = max(smooth_iters, int(getattr(layer, "heightmap_pre_smooth", 0)))
    if smooth_iters > 0 and node_tree.bl_idname == "GeometryNodeTree":
        blur = node_tree.nodes.new("GeometryNodeBlurAttribute")
        blur.data_type = "FLOAT"
        node_tree.links.new(val, blur.inputs["Value"])
        blur.inputs["Iterations"].default_value = smooth_iters
        val = blur.outputs["Value"]

    if getattr(layer, "invert", False):
        val = _math(node_tree, "SUBTRACT", 1.0, val, clamp=True)

    gamma = float(getattr(layer, "gamma", 1.0))
    if abs(gamma - 1.0) > 1e-3:
        val = _math(node_tree, "POWER", _math(node_tree, "MAXIMUM", val, 0.0), gamma, clamp=True)

    contrast = float(getattr(layer, "contrast", 1.0))
    if abs(contrast - 1.0) > 1e-3:
        centered = _math(node_tree, "SUBTRACT", val, 0.5)
        scaled = _math(node_tree, "MULTIPLY", centered, contrast)
        val = _math(node_tree, "ADD", scaled, 0.5, clamp=True)

    cmin = float(getattr(layer, "clamp_min", 0.0))
    cmax = float(getattr(layer, "clamp_max", 1.0))
    if cmin > 0.001 or cmax < 0.999:
        mr = node_tree.nodes.new("ShaderNodeMapRange")
        v_s, fm_s, fx_s, tm_s, tx_s, r_s = configure_map_range_node(mr, clamp=True)
        node_tree.links.new(val, v_s)
        fm_s.default_value = min(cmin, cmax - 1e-4)
        fx_s.default_value = max(cmax, cmin + 1e-4)
        tm_s.default_value = 0.0
        tx_s.default_value = 1.0
        val = r_s

    return val


def _apply_direction_mm(node_tree: Any, scalar_01: Any, layer: Any) -> Any:
    """Convert ``[0..1]`` scalar into signed millimeters according to Direction, Depth, and Offset."""
    direction = getattr(layer, "direction", "EMBOSS")
    depth_mm = float(getattr(layer, "depth_mm", 0.35))
    midlevel = float(getattr(layer, "midlevel", 0.5))
    offset_mm = float(getattr(layer, "offset_mm", 0.0))

    if direction == "DEBOSS":
        signed_unit = _math(node_tree, "MULTIPLY", scalar_01, -1.0)
    elif direction == "CENTERED":
        signed_unit = _math(node_tree, "SUBTRACT", scalar_01, midlevel)
    else:
        signed_unit = scalar_01

    disp_mm = _math(node_tree, "MULTIPLY", signed_unit, depth_mm)
    if abs(offset_mm) > 1e-5:
        disp_mm = _math(node_tree, "ADD", disp_mm, offset_mm)
    return disp_mm


def _blend_height_mm(
    node_tree: Any,
    prev_mm: Any,
    layer_mm: Any,
    layer_scalar_01: Any,
    weight: Any,
    blend_mode: str,
) -> Any:
    """Blend ``layer_mm`` onto ``prev_mm`` with ``weight`` (``opacity * layer_mask``)."""
    mode = (blend_mode or "ADD").upper()
    if mode == "ADD":
        delta = _math(node_tree, "MULTIPLY", layer_mm, weight)
        return _math(node_tree, "ADD", prev_mm, delta)
    if mode == "SUBTRACT":
        delta = _math(node_tree, "MULTIPLY", layer_mm, weight)
        return _math(node_tree, "SUBTRACT", prev_mm, delta)
    if mode == "MIX":
        return _mix_float(node_tree, weight, prev_mm, layer_mm, blend_type="MIX")
    if mode == "MULTIPLY":
        scaled_prev = _math(node_tree, "MULTIPLY", prev_mm, layer_scalar_01)
        return _mix_float(node_tree, weight, prev_mm, scaled_prev, blend_type="MIX")
    if mode == "MIN":
        min_val = _math(node_tree, "MINIMUM", prev_mm, layer_mm)
        return _mix_float(node_tree, weight, prev_mm, min_val, blend_type="MIX")
    if mode == "MAX":
        max_val = _math(node_tree, "MAXIMUM", prev_mm, layer_mm)
        return _mix_float(node_tree, weight, prev_mm, max_val, blend_type="MIX")
    if mode == "OVERLAY":
        # High-contrast signed overlay around mid-displacement
        centered = _math(
            node_tree, "MULTIPLY", _math(node_tree, "SUBTRACT", layer_scalar_01, 0.5), 2.0
        )
        boosted = _math(
            node_tree,
            "ADD",
            prev_mm,
            _math(node_tree, "MULTIPLY", centered, _math(node_tree, "ABSOLUTE", prev_mm)),
        )
        return _mix_float(node_tree, weight, prev_mm, boosted, blend_type="MIX")
    return _math(node_tree, "ADD", prev_mm, _math(node_tree, "MULTIPLY", layer_mm, weight))


def build_layer_stack(
    node_tree: Any,
    settings: Any,
    pos_socket: Any,
    normal_world: Any,
    obj_scale: tuple[float, float, float],
    unit_scale: float,
    scene: Any = None,
) -> tuple[Any, Any]:
    """Compile all active layers into ``(combined_height_mm, union_layer_mask)``."""
    active_layers = get_active_layers(settings)
    if not active_layers:
        return (_const_float(node_tree, 0.0), _const_float(node_tree, 0.0))

    accum_mm = _const_float(node_tree, 0.0)
    union_mask = _const_float(node_tree, 0.0)
    target_edge = float(getattr(settings, "target_edge_mm", 0.25))

    for idx, layer in enumerate(active_layers):
        scalar_01 = evaluate_layer_scalar(
            node_tree=node_tree,
            layer=layer,
            pos_socket=pos_socket,
            normal_world=normal_world,
            obj_scale=obj_scale,
            unit_scale=unit_scale,
        )
        layer_mm = _apply_direction_mm(node_tree, scalar_01, layer)
        layer_mask = build_manual_mask(
            node_tree=node_tree,
            mask_type=getattr(layer, "mask_type", "NONE"),
            vertex_group=getattr(layer, "mask_vertex_group", ""),
            face_set_id=int(getattr(layer, "mask_face_set_id", 1)),
            face_attr=getattr(layer, "mask_face_attr", ""),
            material_index=int(getattr(layer, "mask_material_index", 0)),
            proximity_obj=getattr(layer, "mask_proximity_object", None),
            proximity_radius_mm=float(getattr(layer, "mask_proximity_radius_mm", 8.0)),
            proximity_falloff_mm=float(getattr(layer, "mask_proximity_falloff_mm", 3.0)),
            invert=bool(getattr(layer, "mask_invert", False)),
            feather_mm=float(getattr(layer, "mask_feather_mm", 0.5)),
            target_edge_mm=target_edge,
            obj_scale=obj_scale,
            scene=scene,
        )
        opacity = float(getattr(layer, "opacity", 1.0))
        weight = _math(node_tree, "MULTIPLY", layer_mask, opacity, clamp=True)
        union_mask = _math(node_tree, "MAXIMUM", union_mask, weight, clamp=True)

        if idx == 0 and getattr(layer, "blend_mode", "ADD") in {"MIX", "ADD"}:
            accum_mm = _math(node_tree, "MULTIPLY", layer_mm, weight)
        else:
            accum_mm = _blend_height_mm(
                node_tree=node_tree,
                prev_mm=accum_mm,
                layer_mm=layer_mm,
                layer_scalar_01=scalar_01,
                weight=weight,
                blend_mode=getattr(layer, "blend_mode", "ADD"),
            )

    return (accum_mm, union_mask)
