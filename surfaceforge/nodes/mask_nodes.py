# SPDX-License-Identifier: GPL-3.0-or-later
"""Real-time 3D Print protection masks (Base Z, Overhangs, Sharp Edges) & manual masks."""

from __future__ import annotations

import math
from typing import Any

from ..core.compat import configure_compare_node, configure_map_range_node, configure_mix_node
from ..core.units import mm_to_blender_units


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


def _vec_math(node_tree: Any, op: str, a: Any, b: Any = None) -> tuple[Any, Any]:
    node = node_tree.nodes.new("ShaderNodeVectorMath")
    node.operation = op
    if isinstance(a, (tuple, list)):
        node.inputs[0].default_value = tuple(a)
    elif a is not None:
        node_tree.links.new(a, node.inputs[0])
    if b is not None:
        if isinstance(b, (tuple, list)):
            node.inputs[1].default_value = tuple(b)
        else:
            node_tree.links.new(b, node.inputs[1])
    vec_out = node.outputs.get("Vector", None)
    val_out = node.outputs.get("Value", None)
    return vec_out, val_out


def _blur_float(node_tree: Any, value_sock: Any, iterations: int) -> Any:
    if iterations <= 0:
        return value_sock
    blur = node_tree.nodes.new("GeometryNodeBlurAttribute")
    blur.data_type = "FLOAT"
    node_tree.links.new(value_sock, blur.inputs["Value"])
    blur.inputs["Iterations"].default_value = int(iterations)
    return blur.outputs["Value"]


def _map_range(
    node_tree: Any,
    val: Any,
    fmin: Any,
    fmax: Any,
    tmin: float,
    tmax: float,
    interp: str = "SMOOTHSTEP",
    clamp: bool = True,
) -> Any:
    node = node_tree.nodes.new("ShaderNodeMapRange")
    v_s, fm_s, fx_s, tm_s, tx_s, r_s = configure_map_range_node(
        node, data_type="FLOAT", interpolation_type=interp, clamp=clamp
    )
    node_tree.links.new(val, v_s)
    if isinstance(fmin, (int, float)):
        fm_s.default_value = float(fmin)
    else:
        node_tree.links.new(fmin, fm_s)
    if isinstance(fmax, (int, float)):
        fx_s.default_value = float(fmax)
    else:
        node_tree.links.new(fmax, fx_s)
    tm_s.default_value = float(tmin)
    tx_s.default_value = float(tmax)
    return r_s


def build_3d_print_protection_mask(
    node_tree: Any,
    geo_socket: Any,
    settings: Any,
    obj_scale: tuple[float, float, float],
    scene: Any = None,
) -> Any:
    """Build combined ``[0..1]`` mask for Base Z, Overhang angle, and Sharp Edge protections."""
    mask = _const_float(node_tree, 1.0)
    sx, sy, sz = obj_scale
    scale_comp = (1.0 / sx, 1.0 / sy, 1.0 / sz)

    # 1. Base / Build Plate Z Guard (RF-026)
    if getattr(settings, "protect_base_z", False):
        bbox = node_tree.nodes.new("GeometryNodeBoundBox")
        node_tree.links.new(geo_socket, bbox.inputs["Geometry"])
        sep_min = node_tree.nodes.new("ShaderNodeSeparateXYZ")
        node_tree.links.new(bbox.outputs["Min"], sep_min.inputs["Vector"])

        pos = node_tree.nodes.new("GeometryNodeInputPosition")
        sep_pos = node_tree.nodes.new("ShaderNodeSeparateXYZ")
        node_tree.links.new(pos.outputs["Position"], sep_pos.inputs["Vector"])

        z_rel = _math(node_tree, "SUBTRACT", sep_pos.outputs["Z"], sep_min.outputs["Z"])
        margin_bu = mm_to_blender_units(float(settings.base_margin_mm), scene) / sz
        feather_bu = max(mm_to_blender_units(float(settings.base_feather_mm), scene) / sz, 1e-6)
        base_mask = _map_range(
            node_tree,
            z_rel,
            margin_bu,
            margin_bu + feather_bu,
            0.0,
            1.0,
            interp="SMOOTHSTEP",
            clamp=True,
        )
        mask = _math(node_tree, "MULTIPLY", mask, base_mask, clamp=True)

    # 2. Overhang Guard (RF-027)
    if getattr(settings, "protect_overhangs", False):
        n_in = node_tree.nodes.new("GeometryNodeInputNormal")
        n_scaled, _ = _vec_math(node_tree, "MULTIPLY", n_in.outputs["Normal"], scale_comp)
        n_world, _ = _vec_math(node_tree, "NORMALIZE", n_scaled)
        _, dot_down = _vec_math(node_tree, "DOT_PRODUCT", n_world, (0.0, 0.0, -1.0))
        dot_clamped = _math(node_tree, "MAXIMUM", _math(node_tree, "MINIMUM", dot_down, 1.0), -1.0)
        angle_from_down = _math(node_tree, "ARCCOSINE", dot_clamped)

        cutoff_rad = math.radians(max(0.0, 90.0 - float(settings.overhang_angle_deg)))
        feather_rad = math.radians(max(float(settings.overhang_feather_deg), 0.5))
        from_min = max(0.0, cutoff_rad - feather_rad)
        overhang_mask = _map_range(
            node_tree,
            angle_from_down,
            from_min,
            max(cutoff_rad, from_min + 1e-4),
            0.0,
            1.0,
            interp="SMOOTHSTEP",
            clamp=True,
        )
        mask = _math(node_tree, "MULTIPLY", mask, overhang_mask, clamp=True)

    # 3. Sharp Edge / Tolerance Guard (RF-028)
    if getattr(settings, "protect_sharp_edges", False):
        edge_angle = node_tree.nodes.new("GeometryNodeInputMeshEdgeAngle")
        cmp_angle = node_tree.nodes.new("FunctionNodeCompare")
        a_s, b_s, ang_bool = configure_compare_node(
            cmp_angle, data_type="FLOAT", operation="GREATER_THAN"
        )
        node_tree.links.new(edge_angle.outputs["Unsigned Angle"], a_s)
        b_s.default_value = math.radians(float(settings.sharp_edge_angle_deg))

        sharp_attr = node_tree.nodes.new("GeometryNodeInputNamedAttribute")
        sharp_attr.data_type = "BOOLEAN"
        sharp_attr.inputs["Name"].default_value = "sharp_edge"

        bevel_attr = node_tree.nodes.new("GeometryNodeInputNamedAttribute")
        bevel_attr.data_type = "FLOAT"
        bevel_attr.inputs["Name"].default_value = "bevel_weight_edge"
        cmp_bevel = node_tree.nodes.new("FunctionNodeCompare")
        ba_s, bb_s, bev_bool = configure_compare_node(
            cmp_bevel, data_type="FLOAT", operation="GREATER_THAN"
        )
        node_tree.links.new(bevel_attr.outputs["Attribute"], ba_s)
        bb_s.default_value = 0.01

        or1 = node_tree.nodes.new("FunctionNodeBooleanMath")
        or1.operation = "OR"
        node_tree.links.new(ang_bool, or1.inputs[0])
        node_tree.links.new(sharp_attr.outputs["Attribute"], or1.inputs[1])

        or2 = node_tree.nodes.new("FunctionNodeBooleanMath")
        or2.operation = "OR"
        node_tree.links.new(or1.outputs["Boolean"], or2.inputs[0])
        node_tree.links.new(bev_bool, or2.inputs[1])

        # Evaluate edge predicates strictly on EDGE domain and interpolate onto POINT domain
        on_edge = node_tree.nodes.new("GeometryNodeFieldOnDomain")
        on_edge.domain = "EDGE"
        on_edge.data_type = "FLOAT"
        node_tree.links.new(or2.outputs["Boolean"], on_edge.inputs["Value"])

        buffer_mm = float(getattr(settings, "sharp_edge_buffer_mm", 0.8))
        target_edge = max(float(getattr(settings, "target_edge_mm", 0.25)), 0.05)
        blur_iters = max(1, min(12, round(buffer_mm / target_edge))) if buffer_mm > 0.0 else 0
        on_sharp_pt = _map_range(
            node_tree,
            on_edge.outputs["Value"],
            0.0,
            0.15,
            0.0,
            1.0,
            interp="LINEAR",
            clamp=True,
        )
        spread = _blur_float(node_tree, on_sharp_pt, blur_iters)
        # Keep vertices directly on sharp edges strictly attenuated (0.0)
        edge_zone = _math(
            node_tree,
            "MAXIMUM",
            on_sharp_pt,
            _math(node_tree, "MULTIPLY", spread, 1.5, clamp=True),
            clamp=True,
        )
        edge_mask = _math(node_tree, "SUBTRACT", 1.0, edge_zone, clamp=True)
        mask = _math(node_tree, "MULTIPLY", mask, edge_mask, clamp=True)

    return mask


def build_manual_mask(
    node_tree: Any,
    mask_type: str,
    vertex_group: str = "",
    face_set_id: int = 1,
    face_attr: str = "",
    material_index: int = 0,
    proximity_obj: Any = None,
    proximity_radius_mm: float = 8.0,
    proximity_falloff_mm: float = 3.0,
    invert: bool = False,
    feather_mm: float = 0.5,
    target_edge_mm: float = 0.25,
    obj_scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
    scene: Any = None,
) -> Any:
    """Build a ``[0..1]`` manual mask from Vertex Group, Face Set, Face Attr, Material, or Proximity."""
    mtype = (mask_type or "NONE").upper()
    if mtype == "NONE":
        return _const_float(node_tree, 1.0)

    raw_mask: Any = None

    if mtype == "VERTEX_GROUP":
        if not vertex_group:
            return _const_float(node_tree, 1.0)
        attr = node_tree.nodes.new("GeometryNodeInputNamedAttribute")
        attr.data_type = "FLOAT"
        attr.inputs["Name"].default_value = vertex_group
        sw = node_tree.nodes.new("GeometryNodeSwitch")
        sw.input_type = "FLOAT"
        node_tree.links.new(attr.outputs["Exists"], sw.inputs["Switch"])
        sw.inputs["False"].default_value = 0.0
        node_tree.links.new(attr.outputs["Attribute"], sw.inputs["True"])
        raw_mask = sw.outputs["Output"]

    elif mtype == "FACE_SET":
        attr = node_tree.nodes.new("GeometryNodeInputNamedAttribute")
        attr.data_type = "INT"
        attr.inputs["Name"].default_value = ".sculpt_face_set"
        cmp_n = node_tree.nodes.new("FunctionNodeCompare")
        a_s, b_s, res = configure_compare_node(cmp_n, data_type="INT", operation="EQUAL")
        node_tree.links.new(attr.outputs["Attribute"], a_s)
        b_s.default_value = int(face_set_id)

        sw = node_tree.nodes.new("GeometryNodeSwitch")
        sw.input_type = "FLOAT"
        node_tree.links.new(attr.outputs["Exists"], sw.inputs["Switch"])
        sw.inputs["False"].default_value = 0.0
        node_tree.links.new(res, sw.inputs["True"])
        raw_mask = sw.outputs["Output"]

    elif mtype == "FACE_ATTR":
        if not face_attr:
            return _const_float(node_tree, 1.0)
        attr = node_tree.nodes.new("GeometryNodeInputNamedAttribute")
        attr.data_type = "FLOAT"
        attr.inputs["Name"].default_value = face_attr
        sw = node_tree.nodes.new("GeometryNodeSwitch")
        sw.input_type = "FLOAT"
        node_tree.links.new(attr.outputs["Exists"], sw.inputs["Switch"])
        sw.inputs["False"].default_value = 0.0
        node_tree.links.new(attr.outputs["Attribute"], sw.inputs["True"])
        raw_mask = sw.outputs["Output"]

    elif mtype == "MATERIAL":
        mat_in = node_tree.nodes.new("GeometryNodeInputMaterialIndex")
        cmp_n = node_tree.nodes.new("FunctionNodeCompare")
        a_s, b_s, res = configure_compare_node(cmp_n, data_type="INT", operation="EQUAL")
        node_tree.links.new(mat_in.outputs["Material Index"], a_s)
        b_s.default_value = int(material_index)
        raw_mask = res

    elif mtype == "PROXIMITY":
        if proximity_obj is None:
            return _const_float(node_tree, 1.0)
        oinfo = node_tree.nodes.new("GeometryNodeObjectInfo")
        oinfo.transform_space = "RELATIVE"
        oinfo.inputs["Object"].default_value = proximity_obj

        pos = node_tree.nodes.new("GeometryNodeInputPosition")
        avg_scale = (obj_scale[0] + obj_scale[1] + obj_scale[2]) / 3.0
        rad_bu = mm_to_blender_units(float(proximity_radius_mm), scene) / avg_scale
        fall_bu = max(mm_to_blender_units(float(proximity_falloff_mm), scene) / avg_scale, 1e-5)

        if getattr(proximity_obj, "type", None) == "MESH":
            prox = node_tree.nodes.new("GeometryNodeProximity")
            prox.target_element = "FACES"
            node_tree.links.new(oinfo.outputs["Geometry"], prox.inputs["Geometry"])
            node_tree.links.new(pos.outputs["Position"], prox.inputs["Sample Position"])
            dist_sock = prox.outputs["Distance"]
        else:
            _, dist_sock = _vec_math(
                node_tree, "DISTANCE", pos.outputs["Position"], oinfo.outputs["Location"]
            )

        raw_mask = _map_range(
            node_tree,
            dist_sock,
            rad_bu,
            rad_bu + fall_bu,
            1.0,
            0.0,
            interp="SMOOTHSTEP",
            clamp=True,
        )

    else:
        return _const_float(node_tree, 1.0)

    if mtype != "PROXIMITY" and feather_mm > 0.0:
        iters = max(0, min(12, int(round(float(feather_mm) / max(target_edge_mm, 0.05)))))
        raw_mask = _blur_float(node_tree, raw_mask, iters)

    if invert:
        raw_mask = _math(node_tree, "SUBTRACT", 1.0, raw_mask, clamp=True)

    return _math(node_tree, "MAXIMUM", _math(node_tree, "MINIMUM", raw_mask, 1.0), 0.0)


def combine_masks(node_tree: Any, mask_a: Any, mask_b: Any, mode: str = "MULTIPLY") -> Any:
    """Combine two ``[0..1]`` mask sockets using ``MULTIPLY``, ``ADD``, ``SUBTRACT``, or ``INTERSECT``."""
    op = (mode or "MULTIPLY").upper()
    if op == "ADD":
        return _math(node_tree, "ADD", mask_a, mask_b, clamp=True)
    if op == "SUBTRACT":
        return _math(node_tree, "SUBTRACT", mask_a, mask_b, clamp=True)
    if op == "INTERSECT":
        return _math(node_tree, "MINIMUM", mask_a, mask_b, clamp=True)
    if op == "MIX":
        node = node_tree.nodes.new("ShaderNodeMix")
        f_s, a_s, b_s, r_s = configure_mix_node(
            node, data_type="FLOAT", blend_type="MIX", clamp_result=True
        )
        f_s.default_value = 0.5
        node_tree.links.new(mask_a, a_s)
        node_tree.links.new(mask_b, b_s)
        return r_s
    return _math(node_tree, "MULTIPLY", mask_a, mask_b, clamp=True)
