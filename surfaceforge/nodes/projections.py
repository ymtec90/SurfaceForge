# SPDX-License-Identifier: GPL-3.0-or-later
"""Coordinate transforms and UV-free projections (Triplanar, 3D, Cylindrical, Spherical, UV)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ..core.compat import configure_mix_node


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


def _vec_math(
    node_tree: Any,
    op: str,
    a: Any,
    b: Any = None,
    scale: float | None = None,
) -> tuple[Any, Any]:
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
    if scale is not None and "Scale" in node.inputs:
        node.inputs["Scale"].default_value = float(scale)
    vec_out = node.outputs.get("Vector", None)
    val_out = node.outputs.get("Value", None)
    return vec_out, val_out


def _sep(node_tree: Any, vec: Any) -> tuple[Any, Any, Any]:
    node = node_tree.nodes.new("ShaderNodeSeparateXYZ")
    node_tree.links.new(vec, node.inputs["Vector"])
    return node.outputs["X"], node.outputs["Y"], node.outputs["Z"]


def _comb(node_tree: Any, x: Any, y: Any, z: Any) -> Any:
    node = node_tree.nodes.new("ShaderNodeCombineXYZ")
    for idx, val in enumerate((x, y, z)):
        if isinstance(val, (int, float)):
            node.inputs[idx].default_value = float(val)
        elif val is not None:
            node_tree.links.new(val, node.inputs[idx])
    return node.outputs["Vector"]


def build_coordinate_space(
    node_tree: Any,
    pos_socket: Any,
    scale_mm: float,
    obj_scale: tuple[float, float, float],
    unit_scale: float,
    loc_mm: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
    tile_stretch: tuple[float, float] = (1.0, 1.0),
    gizmo_obj: Any = None,
) -> Any:
    """Transform object-space position into normalized layer pattern space (in ``scale_mm`` units)."""
    bu_to_mm = float(unit_scale) * 1000.0
    sx, sy, sz = obj_scale
    cur = pos_socket

    # Optional 3D Gizmo Empty transform (GeometryNodeTree only)
    if gizmo_obj is not None and node_tree.bl_idname == "GeometryNodeTree":
        oinfo = node_tree.nodes.new("GeometryNodeObjectInfo")
        oinfo.transform_space = "RELATIVE"
        oinfo.inputs["Object"].default_value = gizmo_obj

        sub_v, _ = _vec_math(node_tree, "SUBTRACT", cur, oinfo.outputs["Location"])
        rot = node_tree.nodes.new("ShaderNodeVectorRotate")
        rot.rotation_type = "EULER_XYZ"
        rot.invert = True
        node_tree.links.new(sub_v, rot.inputs["Vector"])
        node_tree.links.new(oinfo.outputs["Rotation"], rot.inputs["Rotation"])

        # Avoid division by zero if gizmo scale has a zero axis
        safe_scale, _ = _vec_math(node_tree, "MAXIMUM", oinfo.outputs["Scale"], (1e-4, 1e-4, 1e-4))
        cur, _ = _vec_math(node_tree, "DIVIDE", rot.outputs["Vector"], safe_scale)

    # Convert object BU -> physical world millimeters
    mm_factor = (sx * bu_to_mm, sy * bu_to_mm, sz * bu_to_mm)
    pos_mm, _ = _vec_math(node_tree, "MULTIPLY", cur, mm_factor)

    # Subtract layer Location (mm)
    if any(abs(v) > 1e-5 for v in loc_mm):
        pos_mm, _ = _vec_math(node_tree, "SUBTRACT", pos_mm, tuple(float(v) for v in loc_mm))

    # Apply inverse layer Rotation
    if any(abs(v) > 1e-5 for v in rot_euler):
        rot_node = node_tree.nodes.new("ShaderNodeVectorRotate")
        rot_node.rotation_type = "EULER_XYZ"
        rot_node.invert = True
        node_tree.links.new(pos_mm, rot_node.inputs["Vector"])
        rot_node.inputs["Rotation"].default_value = tuple(float(v) for v in rot_euler)
        pos_mm = rot_node.outputs["Vector"]

    # Divide by physical pattern Scale (mm) and multiply by Tile Stretch
    inv_scale = 1.0 / max(float(scale_mm), 0.01)
    tx, ty = float(tile_stretch[0]), float(tile_stretch[1])
    scaled, _ = _vec_math(
        node_tree,
        "MULTIPLY",
        pos_mm,
        (inv_scale * tx, inv_scale * ty, inv_scale),
    )
    return scaled


def _blend_weighted_three(
    node_tree: Any,
    p_yz: Any,
    p_xz: Any,
    p_xy: Any,
    weights_vec: Any,
) -> Any:
    """Compute ``wx * p_yz + wy * p_xz + wz * p_xy``."""
    wx, wy, wz = _sep(node_tree, weights_vec)
    t1 = _math(node_tree, "MULTIPLY", wx, p_yz)
    t2 = _math(node_tree, "MULTIPLY", wy, p_xz)
    t3 = _math(node_tree, "MULTIPLY", wz, p_xy)
    return _math(node_tree, "ADD", _math(node_tree, "ADD", t1, t2), t3, clamp=True)


def evaluate_projected_pattern(
    node_tree: Any,
    projection_mode: str,
    pattern_fn: Callable[[Any], Any],
    coord_vec: Any,
    normal_world: Any,
    triplanar_blend: float = 0.35,
    axis: str = "Z",
    uv_map_name: str = "UVMap",
    tile_stretch: tuple[float, float] = (1.0, 1.0),
    scale_mm: float = 4.0,
) -> Any:
    """Evaluate ``pattern_fn`` using the chosen projection mode."""
    mode = projection_mode.upper()

    if mode == "PROCEDURAL_3D":
        return pattern_fn(coord_vec)

    if mode == "TRIPLANAR":
        x, y, z = _sep(node_tree, coord_vec)
        coord_yz = _comb(node_tree, y, z, 0.0)
        coord_xz = _comb(node_tree, x, z, 0.0)
        coord_xy = _comb(node_tree, x, y, 0.0)

        p_yz = pattern_fn(coord_yz)
        p_xz = pattern_fn(coord_xz)
        p_xy = pattern_fn(coord_xy)

        abs_n, _ = _vec_math(node_tree, "ABSOLUTE", normal_world)
        sharpness = 1.0 + max(0.0, min(1.0, float(triplanar_blend))) * 15.0
        nx, ny, nz = _sep(node_tree, abs_n)
        px = _math(node_tree, "POWER", nx, sharpness)
        py = _math(node_tree, "POWER", ny, sharpness)
        pz = _math(node_tree, "POWER", nz, sharpness)
        total = _math(
            node_tree, "MAXIMUM", _math(node_tree, "ADD", _math(node_tree, "ADD", px, py), pz), 1e-6
        )
        weights = _comb(
            node_tree,
            _math(node_tree, "DIVIDE", px, total),
            _math(node_tree, "DIVIDE", py, total),
            _math(node_tree, "DIVIDE", pz, total),
        )
        return _blend_weighted_three(node_tree, p_yz, p_xz, p_xy, weights)

    if mode == "CYLINDRICAL":
        x, y, z = _sep(node_tree, coord_vec)
        if axis == "X":
            a, b, h = y, z, x
        elif axis == "Y":
            a, b, h = x, z, y
        else:
            a, b, h = x, y, z
        theta = _math(node_tree, "ARCTAN2", b, a)
        # Seam-free periodic cylinder embedding in 3D space (cos(theta), sin(theta), h)
        u_cos = _math(node_tree, "COSINE", theta)
        v_sin = _math(node_tree, "SINE", theta)
        cyl_vec = _comb(
            node_tree,
            _math(node_tree, "MULTIPLY", u_cos, 1.5),
            _math(node_tree, "MULTIPLY", v_sin, 1.5),
            h,
        )
        return pattern_fn(cyl_vec)

    if mode == "SPHERICAL":
        _, length = _vec_math(node_tree, "LENGTH", coord_vec)
        norm_dir, _ = _vec_math(node_tree, "NORMALIZE", coord_vec)
        dx, dy, dz = _sep(node_tree, norm_dir)
        # Unit direction preserves seamless spherical wrapping while length adds radial scale
        sph_vec = _comb(
            node_tree,
            _math(node_tree, "MULTIPLY", dx, 2.0),
            _math(node_tree, "MULTIPLY", dy, 2.0),
            _math(
                node_tree,
                "ADD",
                _math(node_tree, "MULTIPLY", dz, 2.0),
                _math(node_tree, "MULTIPLY", length, 0.25),
            ),
        )
        return pattern_fn(sph_vec)

    if mode == "UV":
        is_geo = node_tree.bl_idname == "GeometryNodeTree"
        uv_scale = 10.0 / max(float(scale_mm), 0.05)
        uv_mul = (uv_scale * float(tile_stretch[0]), uv_scale * float(tile_stretch[1]), 1.0)
        if is_geo:
            named = node_tree.nodes.new("GeometryNodeInputNamedAttribute")
            named.data_type = "FLOAT_VECTOR"
            named.inputs["Name"].default_value = uv_map_name or "UVMap"
            scaled_uv, _ = _vec_math(node_tree, "MULTIPLY", named.outputs["Attribute"], uv_mul)

            sw = node_tree.nodes.new("GeometryNodeSwitch")
            sw.input_type = "VECTOR"
            node_tree.links.new(named.outputs["Exists"], sw.inputs["Switch"])
            node_tree.links.new(coord_vec, sw.inputs["False"])
            node_tree.links.new(scaled_uv, sw.inputs["True"])
            return pattern_fn(sw.outputs["Output"])
        tex_coord = node_tree.nodes.new("ShaderNodeTexCoord")
        scaled_uv, _ = _vec_math(node_tree, "MULTIPLY", tex_coord.outputs["UV"], uv_mul)
        return pattern_fn(scaled_uv)

    return pattern_fn(coord_vec)


def mix_scalar(
    node_tree: Any, factor: Any, a: Any, b: Any, blend_type: str = "MIX", clamp_result: bool = True
) -> Any:
    """Helper to mix two scalar sockets cleanly."""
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
