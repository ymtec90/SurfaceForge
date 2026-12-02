# SPDX-License-Identifier: GPL-3.0-or-later
"""Physical millimeter unit conversions, scale compensation, and vertex budget safety."""

from __future__ import annotations

import math
from typing import Any

import bmesh
import bpy

DEFAULT_MAX_SAFE_VERTICES = 2_500_000


def get_scene_unit_scale(scene: Any = None) -> float:
    """Return ``scene.unit_settings.scale_length`` (meters per Blender Unit), defaulting to 1.0."""
    target_scene = scene or getattr(bpy.context, "scene", None)
    if target_scene is None or not hasattr(target_scene, "unit_settings"):
        return 1.0
    scale_len = float(target_scene.unit_settings.scale_length)
    return scale_len if scale_len > 1e-9 else 1.0


def mm_to_blender_units(mm: float, scene: Any = None) -> float:
    """Convert real millimeters to internal Blender Units."""
    scale_length = get_scene_unit_scale(scene)
    return (float(mm) * 0.001) / scale_length


def blender_units_to_mm(bu: float, scene: Any = None) -> float:
    """Convert internal Blender Units to real millimeters."""
    scale_length = get_scene_unit_scale(scene)
    return float(bu) * scale_length * 1000.0


def get_object_world_scale(obj: Any) -> tuple[float, float, float]:
    """Return strictly positive ``(sx, sy, sz)`` world scale components for ``obj``."""
    if obj is None or not hasattr(obj, "matrix_world"):
        return (1.0, 1.0, 1.0)
    scale = obj.matrix_world.to_scale()
    return (
        max(abs(float(scale.x)), 1e-6),
        max(abs(float(scale.y)), 1e-6),
        max(abs(float(scale.z)), 1e-6),
    )


def get_scale_compensation_vector(obj: Any) -> tuple[float, float, float]:
    """Return ``(1/sx, 1/sy, 1/sz)`` to normalize object-space displacements to world scale."""
    sx, sy, sz = get_object_world_scale(obj)
    return (1.0 / sx, 1.0 / sy, 1.0 / sz)


def has_unapplied_scale(obj: Any, tolerance: float = 1e-3) -> bool:
    """Return True if ``obj.scale`` deviates from ``(1.0, 1.0, 1.0)`` beyond tolerance."""
    if obj is None or not hasattr(obj, "scale"):
        return False
    sx, sy, sz = (float(obj.scale.x), float(obj.scale.y), float(obj.scale.z))
    return abs(sx - 1.0) > tolerance or abs(sy - 1.0) > tolerance or abs(sz - 1.0) > tolerance


def estimate_mesh_surface_area_mm2(obj: Any, scene: Any = None) -> float:
    """Compute physical surface area of ``obj`` in square millimeters."""
    if obj is None or getattr(obj, "type", None) != "MESH" or obj.data is None:
        return 0.0
    bm = bmesh.new()
    try:
        bm.from_mesh(obj.data)
        bm.transform(obj.matrix_world)
        area_bu2 = sum(face.calc_area() for face in bm.faces)
    finally:
        bm.free()
    bu_to_mm = blender_units_to_mm(1.0, scene)
    return float(area_bu2) * (bu_to_mm * bu_to_mm)


def estimate_vertex_count(
    obj: Any,
    scene: Any,
    prep_mode: str,
    target_edge_mm: float,
    subdiv_levels: int,
    masked_fraction: float = 1.0,
) -> int:
    """Estimate resulting vertex count for the configured Auto-Prep & resolution mode."""
    if obj is None or getattr(obj, "type", None) != "MESH" or obj.data is None:
        return 0
    base_verts = len(obj.data.vertices)
    base_polys = max(len(obj.data.polygons), 1)
    levels = max(0, int(subdiv_levels))

    if prep_mode == "NONE":
        return base_verts
    if prep_mode in {"SUBDIVIDE_SIMPLE", "SUBDIVIDE_CATMULL"}:
        return int(base_verts * (4**levels))
    if prep_mode == "LOCALIZED":
        frac = min(max(float(masked_fraction), 0.05), 1.0)
        sub_verts = int(base_polys * frac * (4**levels))
        unsub_verts = int(base_verts * (1.0 - frac))
        return max(base_verts, sub_verts + unsub_verts)
    if prep_mode == "VOXEL_REMESH":
        area_mm2 = estimate_mesh_surface_area_mm2(obj, scene)
        edge = max(float(target_edge_mm), 0.02)
        # Approximate surface quads -> vertices ~ area / (edge^2)
        est = int(math.ceil(area_mm2 / (edge * edge)))
        return max(est, 8)
    return base_verts


def check_vertex_budget(
    estimated_verts: int,
    max_safe_verts: int = DEFAULT_MAX_SAFE_VERTICES,
) -> tuple[bool, str]:
    """Return ``(is_safe, message)`` against the configured vertex safety guardrail."""
    limit = max(int(max_safe_verts), 10_000)
    if estimated_verts > limit:
        return (
            False,
            f"Estimated {estimated_verts:,} vertices exceeds safety limit ({limit:,}).",
        )
    return (True, f"Estimated {estimated_verts:,} vertices (within {limit:,} limit).")
