# SPDX-License-Identifier: GPL-3.0-or-later
"""Unified procedural pattern compiler shared by Geometry Nodes and Shader Preview."""

from __future__ import annotations

import math
from typing import Any

from ..core.compat import configure_map_range_node, configure_mix_node
from .catalog import TexturePreset


def _add_node(node_tree: Any, node_type: str) -> Any:
    return node_tree.nodes.new(node_type)


def _link(node_tree: Any, out_sock: Any, in_sock: Any) -> None:
    node_tree.links.new(out_sock, in_sock)


def _math(node_tree: Any, op: str, a: Any, b: Any = None, clamp: bool = False) -> Any:
    node = _add_node(node_tree, "ShaderNodeMath")
    node.operation = op
    node.use_clamp = clamp
    if isinstance(a, (int, float)):
        node.inputs[0].default_value = float(a)
    elif a is not None:
        _link(node_tree, a, node.inputs[0])
    if b is not None:
        if isinstance(b, (int, float)):
            node.inputs[1].default_value = float(b)
        else:
            _link(node_tree, b, node.inputs[1])
    return node.outputs["Value"]


def _vec_math(
    node_tree: Any,
    op: str,
    a: Any,
    b: Any = None,
    scale: float | None = None,
) -> tuple[Any, Any]:
    node = _add_node(node_tree, "ShaderNodeVectorMath")
    node.operation = op
    if isinstance(a, (tuple, list)):
        node.inputs[0].default_value = tuple(a)
    elif a is not None:
        _link(node_tree, a, node.inputs[0])
    if b is not None:
        if isinstance(b, (tuple, list)):
            node.inputs[1].default_value = tuple(b)
        else:
            _link(node_tree, b, node.inputs[1])
    if scale is not None and "Scale" in node.inputs:
        node.inputs["Scale"].default_value = float(scale)
    vec_out = node.outputs.get("Vector", None)
    val_out = node.outputs.get("Value", None)
    return vec_out, val_out


def _separate_xyz(node_tree: Any, vec: Any) -> tuple[Any, Any, Any]:
    node = _add_node(node_tree, "ShaderNodeSeparateXYZ")
    _link(node_tree, vec, node.inputs["Vector"])
    return node.outputs["X"], node.outputs["Y"], node.outputs["Z"]


def _combine_xyz(node_tree: Any, x: Any, y: Any, z: Any) -> Any:
    node = _add_node(node_tree, "ShaderNodeCombineXYZ")
    for idx, val in enumerate((x, y, z)):
        if isinstance(val, (int, float)):
            node.inputs[idx].default_value = float(val)
        elif val is not None:
            _link(node_tree, val, node.inputs[idx])
    return node.outputs["Vector"]


def _rotate_z(node_tree: Any, vec: Any, angle_deg: float) -> Any:
    if abs(angle_deg) < 1e-4:
        return vec
    node = _add_node(node_tree, "ShaderNodeVectorRotate")
    node.rotation_type = "Z_AXIS"
    _link(node_tree, vec, node.inputs["Vector"])
    node.inputs["Angle"].default_value = math.radians(angle_deg)
    return node.outputs["Vector"]


def _map_range(
    node_tree: Any,
    val: Any,
    fmin: float,
    fmax: float,
    tmin: float,
    tmax: float,
    interp: str = "LINEAR",
    clamp: bool = True,
) -> Any:
    node = _add_node(node_tree, "ShaderNodeMapRange")
    v_sock, fm_sock, fx_sock, tm_sock, tx_sock, res = configure_map_range_node(
        node, data_type="FLOAT", interpolation_type=interp, clamp=clamp
    )
    _link(node_tree, val, v_sock)
    fm_sock.default_value = float(fmin)
    fx_sock.default_value = float(fmax)
    tm_sock.default_value = float(tmin)
    tx_sock.default_value = float(tmax)
    return res


def _mix_float(
    node_tree: Any,
    factor: Any,
    a: Any,
    b: Any,
    blend_type: str = "MIX",
    clamp_result: bool = True,
) -> Any:
    node = _add_node(node_tree, "ShaderNodeMix")
    f_sock, a_sock, b_sock, res = configure_mix_node(
        node, data_type="FLOAT", blend_type=blend_type, clamp_factor=True, clamp_result=clamp_result
    )
    if isinstance(factor, (int, float)):
        f_sock.default_value = float(factor)
    else:
        _link(node_tree, factor, f_sock)
    if isinstance(a, (int, float)):
        a_sock.default_value = float(a)
    else:
        _link(node_tree, a, a_sock)
    if isinstance(b, (int, float)):
        b_sock.default_value = float(b)
    else:
        _link(node_tree, b, b_sock)
    return res


def _noise(
    node_tree: Any,
    vec: Any,
    scale: float = 1.0,
    detail: float = 4.0,
    roughness: float = 0.5,
    distortion: float = 0.0,
    dims: str = "3D",
) -> Any:
    node = _add_node(node_tree, "ShaderNodeTexNoise")
    node.noise_dimensions = dims
    node.normalize = True
    _link(node_tree, vec, node.inputs["Vector"])
    node.inputs["Scale"].default_value = float(scale)
    node.inputs["Detail"].default_value = float(detail)
    node.inputs["Roughness"].default_value = float(roughness)
    node.inputs["Distortion"].default_value = float(distortion)
    return node.outputs["Fac"]


def _voronoi(
    node_tree: Any,
    vec: Any,
    scale: float = 1.0,
    randomness: float = 1.0,
    feature: str = "F1",
    smoothness: float = 0.5,
    dims: str = "3D",
) -> tuple[Any, Any]:
    node = _add_node(node_tree, "ShaderNodeTexVoronoi")
    node.voronoi_dimensions = dims
    node.feature = feature
    _link(node_tree, vec, node.inputs["Vector"])
    node.inputs["Scale"].default_value = float(scale)
    node.inputs["Randomness"].default_value = float(randomness)
    if "Smoothness" in node.inputs:
        node.inputs["Smoothness"].default_value = float(smoothness)
    dist_out = node.outputs.get("Distance", None)
    col_out = node.outputs.get("Color", None)
    return dist_out, col_out


def _wave(
    node_tree: Any,
    vec: Any,
    scale: float = 1.0,
    distortion: float = 0.0,
    detail: float = 2.0,
    wave_type: str = "BANDS",
    profile: str = "SIN",
    bands_dir: str = "X",
    rings_dir: str = "Z",
) -> Any:
    node = _add_node(node_tree, "ShaderNodeTexWave")
    node.wave_type = wave_type
    node.wave_profile = profile
    node.bands_direction = bands_dir
    node.rings_direction = rings_dir
    _link(node_tree, vec, node.inputs["Vector"])
    node.inputs["Scale"].default_value = float(scale)
    node.inputs["Distortion"].default_value = float(distortion)
    node.inputs["Detail"].default_value = float(detail)
    return node.outputs["Fac"]


def _warp_vec(node_tree: Any, vec: Any, amount: float, scale: float = 1.2) -> Any:
    if abs(amount) < 1e-4:
        return vec
    nx = _noise(node_tree, vec, scale=scale, detail=3.0, roughness=0.5)
    offset_vec, _ = _vec_math(node_tree, "ADD", vec, (13.7, 7.1, 19.3))
    ny = _noise(node_tree, offset_vec, scale=scale, detail=3.0, roughness=0.5)
    nz_vec, _ = _vec_math(node_tree, "ADD", vec, (31.1, 43.7, 5.9))
    nz = _noise(node_tree, nz_vec, scale=scale, detail=3.0, roughness=0.5)
    n_vec = _combine_xyz(
        node_tree,
        _math(node_tree, "SUBTRACT", nx, 0.5),
        _math(node_tree, "SUBTRACT", ny, 0.5),
        _math(node_tree, "SUBTRACT", nz, 0.5),
    )
    scaled_n, _ = _vec_math(node_tree, "SCALE", n_vec, scale=amount)
    warped, _ = _vec_math(node_tree, "ADD", vec, scaled_n)
    return warped


def build_procedural_pattern(
    node_tree: Any,
    vector_socket: Any,
    preset: TexturePreset,
    params: dict[str, float] | None = None,
    seed: int = 0,
) -> Any:
    """Compile a ``TexturePreset`` into a ``[0..1]`` scalar node output in any GN/Shader tree."""
    p = {spec.name: spec.default for spec in preset.params}
    if params:
        p.update(params)

    # Apply deterministic seed offset so different seeds shift pattern phase cleanly
    seed_offset = (seed * 17.31, seed * 29.73, seed * 11.17)
    coord, _ = _vec_math(node_tree, "ADD", vector_socket, seed_offset)
    gen = preset.generator

    # -------------------------------------------------------------------------
    # FABRICS & QUILTED
    # -------------------------------------------------------------------------
    if gen == "weave":
        dens = p.get("density", 2.0) * 6.283185
        width = p.get("thread_width", 0.55)
        slub = p.get("micro_slub", 0.15)
        wcoord = _warp_vec(node_tree, coord, amount=slub * 0.25, scale=2.5)
        x, y, _ = _separate_xyz(node_tree, wcoord)
        sx = _math(node_tree, "SINE", _math(node_tree, "MULTIPLY", x, dens))
        sy = _math(node_tree, "SINE", _math(node_tree, "MULTIPLY", y, dens))
        hx = _map_range(node_tree, sx, -width, width, 0.0, 1.0, interp="SMOOTHSTEP")
        hy = _map_range(node_tree, sy, -width, width, 0.0, 1.0, interp="SMOOTHSTEP")
        over_under = _math(node_tree, "MAXIMUM", hx, hy, clamp=True)
        if slub > 0.01:
            micro = _noise(node_tree, wcoord, scale=18.0, detail=4.0, roughness=0.6)
            return _mix_float(node_tree, slub * 0.25, over_under, micro)
        return over_under

    if gen == "twill":
        dens = p.get("density", 2.5) * 4.0
        ang = p.get("angle_deg", 45.0)
        rough = p.get("roughness", 0.15)
        rcoord = _rotate_z(node_tree, coord, ang)
        w1 = _wave(node_tree, rcoord, scale=dens, wave_type="BANDS", profile="SIN", bands_dir="X")
        w2 = _wave(
            node_tree, rcoord, scale=dens * 0.5, wave_type="BANDS", profile="SAW", bands_dir="Y"
        )
        twill = _mix_float(node_tree, 0.45, w1, w2)
        if rough > 0.01:
            grit = _noise(node_tree, coord, scale=16.0, detail=4.0, roughness=0.7)
            return _mix_float(node_tree, rough * 0.25, twill, grit)
        return twill

    if gen == "knit":
        dens = p.get("density", 1.5) * 6.283185
        loop_d = p.get("loop_depth", 0.7)
        fuzz = p.get("fuzz", 0.18)
        x, y, _ = _separate_xyz(node_tree, coord)
        v_shift = _math(
            node_tree, "ABSOLUTE", _math(node_tree, "SINE", _math(node_tree, "MULTIPLY", x, dens))
        )
        y_warped = _math(
            node_tree,
            "ADD",
            _math(node_tree, "MULTIPLY", y, dens),
            _math(node_tree, "MULTIPLY", v_shift, 2.2),
        )
        loops = _map_range(
            node_tree,
            _math(node_tree, "SINE", y_warped),
            -1.0,
            1.0,
            1.0 - loop_d,
            1.0,
            interp="SMOOTHSTEP",
        )
        ribs = _math(
            node_tree,
            "MULTIPLY",
            loops,
            _map_range(node_tree, v_shift, 0.0, 1.0, 0.35, 1.0),
            clamp=True,
        )
        if fuzz > 0.01:
            n = _noise(node_tree, coord, scale=14.0, detail=5.0, roughness=0.8)
            return _mix_float(node_tree, fuzz * 0.22, ribs, n)
        return ribs

    if gen == "quilted_diamond":
        dens = p.get("density", 1.0)
        pillow = p.get("pillow", 0.65)
        seam = p.get("seam_width", 0.15)
        rcoord = _rotate_z(node_tree, coord, 45.0)
        x, y, _ = _separate_xyz(node_tree, rcoord)
        fx = _math(
            node_tree,
            "ABSOLUTE",
            _math(
                node_tree,
                "SUBTRACT",
                _math(node_tree, "FRACT", _math(node_tree, "MULTIPLY", x, dens)),
                0.5,
            ),
        )
        fy = _math(
            node_tree,
            "ABSOLUTE",
            _math(
                node_tree,
                "SUBTRACT",
                _math(node_tree, "FRACT", _math(node_tree, "MULTIPLY", y, dens)),
                0.5,
            ),
        )
        edge_dist = _math(
            node_tree,
            "MINIMUM",
            _math(node_tree, "SUBTRACT", 0.5, fx),
            _math(node_tree, "SUBTRACT", 0.5, fy),
        )
        dome = _map_range(node_tree, edge_dist, seam * 0.5, 0.5, 0.0, 1.0, interp="SMOOTHSTEP")
        return _math(node_tree, "POWER", dome, max(0.25, 1.3 - pillow * 0.8), clamp=True)

    # -------------------------------------------------------------------------
    # INDUSTRIAL & GRIP
    # -------------------------------------------------------------------------
    if gen == "knurling_diamond":
        dens = p.get("density", 1.0) * 6.283185
        ang = p.get("angle_deg", 45.0)
        gw = p.get("groove_width", 0.40)
        c1 = _rotate_z(node_tree, coord, ang)
        c2 = _rotate_z(node_tree, coord, -ang)
        x1, _, _ = _separate_xyz(node_tree, c1)
        x2, _, _ = _separate_xyz(node_tree, c2)
        g1 = _math(
            node_tree, "ABSOLUTE", _math(node_tree, "SINE", _math(node_tree, "MULTIPLY", x1, dens))
        )
        g2 = _math(
            node_tree, "ABSOLUTE", _math(node_tree, "SINE", _math(node_tree, "MULTIPLY", x2, dens))
        )
        pyramids = _math(node_tree, "MINIMUM", g1, g2)
        return _map_range(node_tree, pyramids, gw * 0.4, 1.0, 0.0, 1.0, interp="SMOOTHSTEP")

    if gen == "knurling_straight":
        dens = p.get("density", 1.5) * 6.283185
        ang = p.get("angle_deg", 0.0)
        gw = p.get("groove_width", 0.45)
        rcoord = _rotate_z(node_tree, coord, ang)
        x, _, _ = _separate_xyz(node_tree, rcoord)
        s = _math(
            node_tree, "ABSOLUTE", _math(node_tree, "SINE", _math(node_tree, "MULTIPLY", x, dens))
        )
        return _map_range(node_tree, s, 0.2, 0.3 + gw * 0.65, 0.0, 1.0, interp="SMOOTHSTEP")

    if gen == "hex_cells":
        dens = p.get("density", 1.3) * 2.5
        gap = p.get("gap_width", 0.22)
        bevel = p.get("bevel", 0.4)
        dist, _ = _voronoi(
            node_tree, coord, scale=dens, randomness=0.05, feature="DISTANCE_TO_EDGE"
        )
        return _map_range(
            node_tree,
            dist,
            gap * 0.25,
            gap * 0.25 + bevel * 0.35 + 0.05,
            0.0,
            1.0,
            interp="SMOOTHSTEP",
        )

    if gen == "dimples":
        dens = p.get("density", 1.5) * 3.0
        rad = p.get("radius", 0.42)
        rand = p.get("randomness", 0.05)
        dist, _ = _voronoi(node_tree, coord, scale=dens, randomness=rand, feature="F1")
        return _map_range(node_tree, dist, 0.0, rad, 0.0, 1.0, interp="SMOOTHSTEP")

    if gen == "brushed":
        dens = p.get("density", 3.5)
        stretch = p.get("stretch", 14.0)
        rough = p.get("roughness", 0.45)
        x, y, z = _separate_xyz(node_tree, coord)
        sc = _combine_xyz(
            node_tree,
            _math(node_tree, "MULTIPLY", x, 1.0 / max(stretch, 1.0)),
            _math(node_tree, "MULTIPLY", y, dens * 4.0),
            _math(node_tree, "MULTIPLY", z, dens * 4.0),
        )
        return _noise(node_tree, sc, scale=2.0, detail=6.0, roughness=rough)

    if gen == "sandcast":
        dens = p.get("density", 2.5) * 4.0
        rough = p.get("roughness", 0.72)
        pit = p.get("pitting", 0.35)
        base = _noise(node_tree, coord, scale=dens, detail=8.0, roughness=rough)
        v_dist, _ = _voronoi(node_tree, coord, scale=dens * 0.6, randomness=0.9, feature="F1")
        pits = _map_range(node_tree, v_dist, 0.05, 0.35, 0.0, 1.0, interp="SMOOTHSTEP")
        return _mix_float(node_tree, pit * 0.45, base, _math(node_tree, "MULTIPLY", base, pits))

    if gen == "tread_plate":
        dens = p.get("density", 1.2) * 2.0
        lug = p.get("lug_length", 0.65)
        bevel = p.get("bevel", 0.35)
        c1 = _rotate_z(node_tree, coord, 45.0)
        c2 = _rotate_z(node_tree, coord, -45.0)
        checker = _add_node(node_tree, "ShaderNodeTexChecker")
        _link(node_tree, coord, checker.inputs["Vector"])
        checker.inputs["Scale"].default_value = dens
        w1 = _wave(node_tree, c1, scale=dens * 2.0, wave_type="BANDS", profile="SIN", bands_dir="X")
        w2 = _wave(node_tree, c2, scale=dens * 2.0, wave_type="BANDS", profile="SIN", bands_dir="X")
        lugs = _mix_float(node_tree, checker.outputs["Fac"], w1, w2)
        return _map_range(
            node_tree,
            lugs,
            1.0 - lug,
            1.0 - lug + bevel * 0.4 + 0.05,
            0.0,
            1.0,
            interp="SMOOTHSTEP",
        )

    if gen == "ribbed":
        dens = p.get("density", 1.2) * 6.283185
        ang = p.get("angle_deg", 0.0)
        ratio = p.get("rib_ratio", 0.50)
        rcoord = _rotate_z(node_tree, coord, ang)
        x, _, _ = _separate_xyz(node_tree, rcoord)
        s = _math(node_tree, "SINE", _math(node_tree, "MULTIPLY", x, dens))
        return _map_range(node_tree, s, -ratio, ratio, 0.0, 1.0, interp="SMOOTHSTEP")

    # -------------------------------------------------------------------------
    # WOOD & ORGANIC
    # -------------------------------------------------------------------------
    if gen == "wood_grain":
        rings = p.get("ring_density", 2.5)
        dist = p.get("distortion", 1.8)
        stretch = p.get("stretch", 4.0)
        x, y, z = _separate_xyz(node_tree, coord)
        sc = _combine_xyz(node_tree, x, y, _math(node_tree, "MULTIPLY", z, 1.0 / max(stretch, 1.0)))
        return _wave(
            node_tree,
            sc,
            scale=rings,
            distortion=dist * 2.0,
            detail=4.0,
            wave_type="RINGS",
            rings_dir="Z",
        )

    if gen == "bark":
        dens = p.get("fissure_density", 2.0)
        stretch = p.get("stretch", 4.5)
        rough = p.get("roughness", 0.75)
        x, y, z = _separate_xyz(node_tree, coord)
        sc = _combine_xyz(node_tree, x, y, _math(node_tree, "MULTIPLY", z, 1.0 / max(stretch, 1.0)))
        w = _warp_vec(node_tree, sc, amount=0.6, scale=1.5)
        v_edge, _ = _voronoi(
            node_tree, w, scale=dens * 2.5, randomness=0.85, feature="DISTANCE_TO_EDGE"
        )
        n = _noise(node_tree, sc, scale=dens * 5.0, detail=6.0, roughness=rough)
        ridge = _map_range(node_tree, v_edge, 0.02, 0.35, 0.0, 1.0, interp="SMOOTHSTEP")
        return _mix_float(node_tree, 0.35, ridge, n)

    if gen == "driftwood":
        dens = p.get("density", 2.0)
        erosion = p.get("erosion", 2.4)
        stretch = p.get("stretch", 5.0)
        x, y, z = _separate_xyz(node_tree, coord)
        sc = _combine_xyz(node_tree, x, _math(node_tree, "MULTIPLY", y, 1.0 / max(stretch, 1.0)), z)
        return _wave(
            node_tree,
            sc,
            scale=dens * 1.5,
            distortion=erosion * 2.5,
            detail=5.0,
            wave_type="BANDS",
            bands_dir="X",
        )

    if gen == "pebbled_leather":
        dens = p.get("density", 2.2) * 3.0
        rand = p.get("randomness", 0.85)
        sharp = p.get("crease_sharpness", 0.65)
        dist, _ = _voronoi(node_tree, coord, scale=dens, randomness=rand, feature="F1")
        inv = _map_range(node_tree, dist, 0.0, 0.65, 1.0, 0.0, interp="SMOOTHSTEP")
        return _math(node_tree, "POWER", inv, max(0.3, 1.6 - sharp), clamp=True)

    if gen == "scales":
        dens = p.get("density", 1.5) * 2.2
        rand = p.get("randomness", 0.35)
        ridge = p.get("ridge", 0.70)
        x, y, z = _separate_xyz(node_tree, coord)
        sc = _combine_xyz(node_tree, x, _math(node_tree, "MULTIPLY", y, 1.4), z)
        dist, _ = _voronoi(node_tree, sc, scale=dens, randomness=rand * 0.45, feature="F1")
        inv = _map_range(node_tree, dist, 0.0, 0.75, 1.0, 0.0, interp="SMOOTHSTEP")
        return _math(node_tree, "POWER", inv, max(0.35, 1.5 - ridge * 0.9), clamp=True)

    if gen == "coral":
        dens = p.get("density", 1.8)
        warp = p.get("warp", 2.5)
        rw = p.get("ridge_width", 0.65)
        w = _warp_vec(node_tree, coord, amount=warp * 0.4, scale=dens * 1.2)
        n = _noise(node_tree, w, scale=dens * 2.5, detail=3.0, roughness=0.45)
        folded = _math(node_tree, "ABSOLUTE", _math(node_tree, "SUBTRACT", n, 0.5))
        return _map_range(
            node_tree, folded, 0.0, max(0.08, 0.35 * rw), 1.0, 0.0, interp="SMOOTHSTEP"
        )

    if gen == "voronoi_organic":
        dens = p.get("density", 1.6) * 2.2
        rand = p.get("randomness", 0.90)
        smooth = p.get("smoothness", 0.45)
        dist, _ = _voronoi(
            node_tree, coord, scale=dens, randomness=rand, feature="SMOOTH_F1", smoothness=smooth
        )
        return _map_range(node_tree, dist, 0.0, 0.75, 1.0, 0.0, interp="SMOOTHSTEP")

    if gen == "hammered":
        dens = p.get("density", 1.8) * 2.0
        rand = p.get("randomness", 0.75)
        micro = p.get("micro_grain", 0.25)
        dist, _ = _voronoi(node_tree, coord, scale=dens, randomness=rand, feature="F1")
        dents = _map_range(node_tree, dist, 0.0, 0.75, 0.0, 1.0, interp="SMOOTHSTEP")
        if micro > 0.01:
            grain = _noise(node_tree, coord, scale=dens * 6.0, detail=4.0, roughness=0.6)
            return _mix_float(node_tree, micro * 0.25, dents, grain)
        return dents

    # -------------------------------------------------------------------------
    # STONE & CONCRETE
    # -------------------------------------------------------------------------
    if gen == "concrete":
        dens = p.get("density", 2.0) * 3.0
        rough = p.get("roughness", 0.68)
        pock = p.get("pockmarks", 0.35)
        base = _noise(node_tree, coord, scale=dens, detail=8.0, roughness=rough)
        v_dist, _ = _voronoi(node_tree, coord, scale=dens * 0.8, randomness=0.95, feature="F1")
        holes = _map_range(node_tree, v_dist, 0.05, 0.22, 0.0, 1.0, interp="SMOOTHSTEP")
        return _mix_float(node_tree, pock * 0.55, base, _math(node_tree, "MINIMUM", base, holes))

    if gen == "plaster":
        dens = p.get("density", 1.5) * 2.0
        rough = p.get("roughness", 0.60)
        chip = p.get("chipping", 0.55)
        macro = _noise(node_tree, coord, scale=dens, detail=5.0, roughness=rough)
        flake = _map_range(
            node_tree,
            macro,
            0.42 - chip * 0.15,
            0.58 + (1.0 - chip) * 0.1,
            0.0,
            1.0,
            interp="SMOOTHSTEP",
        )
        fine = _noise(node_tree, coord, scale=dens * 5.0, detail=6.0, roughness=0.7)
        return _mix_float(node_tree, 0.25, flake, fine)

    if gen == "sandstone":
        strata = p.get("strata_density", 2.0)
        grit = p.get("grit", 0.50)
        warp = p.get("warp", 1.4)
        bands = _wave(
            node_tree,
            coord,
            scale=strata,
            distortion=warp * 2.0,
            detail=4.0,
            wave_type="BANDS",
            bands_dir="Z",
        )
        grain = _noise(node_tree, coord, scale=strata * 7.0, detail=6.0, roughness=0.75)
        return _mix_float(node_tree, grit * 0.45, bands, grain)

    if gen == "slate":
        dens = p.get("density", 1.6)
        steps = max(2.0, p.get("steps", 5.0))
        warp = p.get("warp", 1.2)
        w = _warp_vec(node_tree, coord, amount=warp * 0.35, scale=dens)
        n = _noise(node_tree, w, scale=dens * 1.5, detail=5.0, roughness=0.55)
        # Quantized terraces via stepped map range
        node = _add_node(node_tree, "ShaderNodeMapRange")
        v_sock, fm_sock, fx_sock, tm_sock, tx_sock, res = configure_map_range_node(
            node, data_type="FLOAT", interpolation_type="STEPPED", clamp=True
        )
        _link(node_tree, n, v_sock)
        fm_sock.default_value = 0.15
        fx_sock.default_value = 0.85
        tm_sock.default_value = 0.0
        tx_sock.default_value = 1.0
        node.inputs["Steps"].default_value = steps
        return res

    if gen == "cobblestone":
        dens = p.get("density", 1.3) * 1.8
        rand = p.get("randomness", 0.78)
        mw = p.get("mortar_width", 0.22)
        edge_d, _ = _voronoi(
            node_tree, coord, scale=dens, randomness=rand, feature="DISTANCE_TO_EDGE"
        )
        stones = _map_range(
            node_tree, edge_d, mw * 0.2, mw * 0.2 + 0.22, 0.0, 1.0, interp="SMOOTHSTEP"
        )
        grit = _noise(node_tree, coord, scale=dens * 4.0, detail=4.0, roughness=0.6)
        return _mix_float(node_tree, 0.15, stones, grit)

    if gen == "pumice":
        dens = p.get("density", 2.2) * 3.0
        porosity = p.get("pore_ratio", 0.55)
        rough = p.get("roughness", 0.65)
        v1, _ = _voronoi(node_tree, coord, scale=dens, randomness=0.95, feature="F1")
        v2, _ = _voronoi(node_tree, coord, scale=dens * 2.3, randomness=0.95, feature="F1")
        pores = _math(node_tree, "MINIMUM", v1, v2)
        pitted = _map_range(node_tree, pores, 0.12 * porosity, 0.45, 0.0, 1.0, interp="SMOOTHSTEP")
        grit = _noise(node_tree, coord, scale=dens * 3.0, detail=6.0, roughness=rough)
        return _mix_float(node_tree, 0.25, pitted, grit)

    if gen == "travertine":
        dens = p.get("density", 1.8)
        stretch = p.get("stretch", 5.5)
        cav = p.get("cavity_depth", 0.45)
        x, y, z = _separate_xyz(node_tree, coord)
        sc = _combine_xyz(node_tree, _math(node_tree, "MULTIPLY", x, 1.0 / max(stretch, 1.0)), y, z)
        bands = _wave(
            node_tree,
            sc,
            scale=dens * 1.8,
            distortion=1.6,
            detail=3.0,
            wave_type="BANDS",
            bands_dir="Z",
        )
        pores = _noise(node_tree, sc, scale=dens * 4.0, detail=5.0, roughness=0.6)
        pitted = _map_range(node_tree, pores, 0.35, 0.58, 0.0, 1.0, interp="SMOOTHSTEP")
        return _mix_float(node_tree, cav * 0.65, bands, pitted)

    # -------------------------------------------------------------------------
    # GEOMETRIC
    # -------------------------------------------------------------------------
    if gen == "voronoi_crackle":
        dens = p.get("density", 1.5) * 2.0
        rand = p.get("randomness", 0.85)
        ew = p.get("edge_width", 0.25)
        edge_d, _ = _voronoi(
            node_tree, coord, scale=dens, randomness=rand, feature="DISTANCE_TO_EDGE"
        )
        return _map_range(
            node_tree, edge_d, ew * 0.15, ew * 0.55 + 0.05, 0.0, 1.0, interp="SMOOTHSTEP"
        )

    if gen == "concentric_ripples":
        dens = p.get("density", 1.5) * 1.5
        dist = p.get("distortion", 0.15)
        sharp = p.get("sharpness", 0.50)
        w = _wave(
            node_tree,
            coord,
            scale=dens,
            distortion=dist * 3.0,
            detail=2.0,
            wave_type="RINGS",
            rings_dir="SPHERICAL",
        )
        return _math(node_tree, "POWER", w, max(0.35, 1.5 - sharp * 0.8), clamp=True)

    if gen == "wave_fluting":
        dens = p.get("density", 1.2) * 2.0
        ang = p.get("angle_deg", 0.0)
        dist = p.get("distortion", 0.25)
        rcoord = _rotate_z(node_tree, coord, ang)
        return _wave(
            node_tree,
            rcoord,
            scale=dens,
            distortion=dist * 2.0,
            detail=2.0,
            wave_type="BANDS",
            profile="SIN",
            bands_dir="X",
        )

    if gen == "square_grid":
        dens = p.get("density", 1.2)
        gap = p.get("gap_width", 0.14)
        bevel = p.get("bevel", 0.25)
        x, y, _ = _separate_xyz(node_tree, coord)
        fx = _math(
            node_tree,
            "ABSOLUTE",
            _math(
                node_tree,
                "SUBTRACT",
                _math(node_tree, "FRACT", _math(node_tree, "MULTIPLY", x, dens)),
                0.5,
            ),
        )
        fy = _math(
            node_tree,
            "ABSOLUTE",
            _math(
                node_tree,
                "SUBTRACT",
                _math(node_tree, "FRACT", _math(node_tree, "MULTIPLY", y, dens)),
                0.5,
            ),
        )
        edge = _math(
            node_tree,
            "MINIMUM",
            _math(node_tree, "SUBTRACT", 0.5, fx),
            _math(node_tree, "SUBTRACT", 0.5, fy),
        )
        return _map_range(
            node_tree,
            edge,
            gap * 0.5,
            gap * 0.5 + bevel * 0.25 + 0.02,
            0.0,
            1.0,
            interp="SMOOTHSTEP",
        )

    if gen == "triangular_grid":
        dens = p.get("density", 1.2) * 1.8
        bevel = p.get("bevel", 0.25)
        var = p.get("variation", 0.35)
        # Skewed 60-degree grid produces crisp equilateral triangle tessellation
        c1 = coord
        c2 = _rotate_z(node_tree, coord, 60.0)
        c3 = _rotate_z(node_tree, coord, 120.0)
        x1, _, _ = _separate_xyz(node_tree, c1)
        x2, _, _ = _separate_xyz(node_tree, c2)
        x3, _, _ = _separate_xyz(node_tree, c3)
        s1 = _math(
            node_tree,
            "ABSOLUTE",
            _math(node_tree, "SINE", _math(node_tree, "MULTIPLY", x1, dens * 3.14159)),
        )
        s2 = _math(
            node_tree,
            "ABSOLUTE",
            _math(node_tree, "SINE", _math(node_tree, "MULTIPLY", x2, dens * 3.14159)),
        )
        s3 = _math(
            node_tree,
            "ABSOLUTE",
            _math(node_tree, "SINE", _math(node_tree, "MULTIPLY", x3, dens * 3.14159)),
        )
        tri = _math(node_tree, "MINIMUM", _math(node_tree, "MINIMUM", s1, s2), s3)
        facets = _map_range(node_tree, tri, 0.05, 0.15 + bevel * 0.5, 0.0, 1.0, interp="SMOOTHSTEP")
        if var > 0.01:
            jitter = _noise(node_tree, coord, scale=dens * 1.5, detail=1.0, roughness=0.0)
            return _mix_float(node_tree, var * 0.35, facets, jitter)
        return facets

    # -------------------------------------------------------------------------
    # FUZZY & NOISE
    # -------------------------------------------------------------------------
    if gen == "fuzzy_classic":
        dens = p.get("density", 2.0) * 4.0
        rough = p.get("roughness", 0.65)
        detail = p.get("detail", 3.0)
        return _noise(node_tree, coord, scale=dens, detail=detail, roughness=rough)

    if gen == "fuzzy_directional":
        dens = p.get("density", 2.5) * 3.5
        stretch = p.get("stretch", 4.0)
        rough = p.get("roughness", 0.60)
        x, y, z = _separate_xyz(node_tree, coord)
        sc = _combine_xyz(node_tree, _math(node_tree, "MULTIPLY", x, 1.0 / max(stretch, 1.0)), y, z)
        return _noise(node_tree, sc, scale=dens, detail=5.0, roughness=rough)

    if gen == "micro_stipple":
        dens = p.get("density", 3.0) * 4.5
        rand = p.get("randomness", 0.90)
        sharp = p.get("sharpness", 0.60)
        dist, _ = _voronoi(node_tree, coord, scale=dens, randomness=rand, feature="F1")
        return _map_range(
            node_tree, dist, 0.0, max(0.2, 0.9 - sharp * 0.5), 1.0, 0.0, interp="SMOOTHSTEP"
        )

    if gen == "paper_grain":
        dens = p.get("density", 2.5) * 3.0
        rough = p.get("roughness", 0.55)
        dist = p.get("distortion", 0.40)
        return _noise(node_tree, coord, scale=dens, detail=6.0, roughness=rough, distortion=dist)

    if gen == "perlin_eroded":
        dens = p.get("density", 1.8) * 1.8
        dist = p.get("distortion", 1.6)
        rough = p.get("roughness", 0.65)
        return _noise(node_tree, coord, scale=dens, detail=7.0, roughness=rough, distortion=dist)

    # Safe fallback for unknown generators
    return _noise(node_tree, coord, scale=2.0, detail=4.0, roughness=0.5)
