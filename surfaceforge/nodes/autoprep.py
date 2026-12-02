# SPDX-License-Identifier: GPL-3.0-or-later
"""Mesh topology health diagnostic and Auto-Prep stages (Subdivide, Voxel Remesh, Localized)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import bmesh

from ..core.compat import configure_compare_node
from ..core.units import has_unapplied_scale, mm_to_blender_units


@dataclass(frozen=True)
class TopologyReport:
    """Summary of base mesh topology quality and recommended Auto-Prep strategy."""

    status: str  # "OK", "WARNING", "CRITICAL"
    poly_count: int
    vertex_count: int
    has_unapplied_scale: bool
    has_ngons: bool
    stretched_ratio: float
    open_edges: int
    degenerate_faces: int
    recommended_prep: str
    summary: str


def analyze_mesh_topology(obj: Any, scene: Any = None) -> TopologyReport:
    """Analyze base mesh polygon quality, CAD triangle stretching, scale, and manifoldness."""
    if obj is None or getattr(obj, "type", None) != "MESH" or obj.data is None:
        return TopologyReport(
            status="CRITICAL",
            poly_count=0,
            vertex_count=0,
            has_unapplied_scale=False,
            has_ngons=False,
            stretched_ratio=1.0,
            open_edges=0,
            degenerate_faces=0,
            recommended_prep="NONE",
            summary="No valid mesh object selected",
        )

    bm = bmesh.new()
    try:
        bm.from_mesh(obj.data)
        poly_count = len(bm.faces)
        vert_count = len(bm.verts)
        has_ngons = any(len(f.verts) > 4 for f in bm.faces)
        open_edges = sum(1 for e in bm.edges if e.is_boundary)
        degenerate_faces = sum(1 for f in bm.faces if f.calc_area() < 1e-10)

        areas = [f.calc_area() for f in bm.faces if f.calc_area() > 1e-10]
        aspect_stretched = 0
        for f in bm.faces:
            lengths = [e.calc_length() for e in f.edges]
            if lengths:
                mn = max(min(lengths), 1e-9)
                mx = max(lengths)
                if mx / mn > 8.0:
                    aspect_stretched += 1
        area_ratio = (max(areas) / max(min(areas), 1e-10)) if areas else 1.0
        stretched_frac = aspect_stretched / max(poly_count, 1)
    finally:
        bm.free()

    unapplied = has_unapplied_scale(obj)
    issues: list[str] = []

    if unapplied:
        issues.append("Unapplied scale")
    if stretched_frac > 0.15 or area_ratio > 80.0:
        issues.append("Stretched CAD triangles")
    if open_edges > 0:
        issues.append(f"{open_edges} open edge(s)")
    if degenerate_faces > 0:
        issues.append(f"{degenerate_faces} degenerate face(s)")
    if has_ngons:
        issues.append("N-gons present")

    if stretched_frac > 0.15 or area_ratio > 80.0 or poly_count < 64:
        rec = "VOXEL_REMESH" if (stretched_frac > 0.15 or area_ratio > 80.0) else "SUBDIVIDE_SIMPLE"
    elif poly_count < 5000:
        rec = "SUBDIVIDE_SIMPLE"
    else:
        rec = "LOCALIZED"

    if open_edges > 0 or degenerate_faces > 0 or stretched_frac > 0.15 or unapplied or has_ngons:
        status = "WARNING"
    else:
        status = "OK"

    summary = "; ".join(issues) if issues else f"Clean topology ({poly_count:,} faces)"
    return TopologyReport(
        status=status,
        poly_count=poly_count,
        vertex_count=vert_count,
        has_unapplied_scale=unapplied,
        has_ngons=has_ngons,
        stretched_ratio=float(area_ratio),
        open_edges=open_edges,
        degenerate_faces=degenerate_faces,
        recommended_prep=rec,
        summary=summary,
    )


def build_autoprep_stage(
    node_tree: Any,
    geo_socket: Any,
    settings: Any,
    preview_mode: str,
    prelim_mask_socket: Any,
    obj_scale: tuple[float, float, float],
    scene: Any = None,
) -> Any:
    """Build Auto-Prep topology refinement nodes before physical displacement."""
    if preview_mode == "SHADER":
        return geo_socket

    prep_mode = getattr(settings, "prep_mode", "NONE")
    if prep_mode == "NONE":
        return geo_socket

    levels = int(getattr(settings, "subdiv_levels", 2))
    vp_mult = max(1.0, float(getattr(settings, "viewport_resolution_multiplier", 2.0)))
    if preview_mode == "VIEWPORT":
        levels = max(0, levels - (1 if vp_mult >= 1.5 else 0))

    if prep_mode == "SUBDIVIDE_SIMPLE":
        if levels <= 0:
            return geo_socket
        sub = node_tree.nodes.new("GeometryNodeSubdivideMesh")
        node_tree.links.new(geo_socket, sub.inputs["Mesh"])
        sub.inputs["Level"].default_value = levels
        return sub.outputs["Mesh"]

    if prep_mode == "SUBDIVIDE_CATMULL":
        if levels <= 0:
            return geo_socket
        sub = node_tree.nodes.new("GeometryNodeSubdivisionSurface")
        node_tree.links.new(geo_socket, sub.inputs["Mesh"])
        sub.inputs["Level"].default_value = levels
        return sub.outputs["Mesh"]

    if prep_mode == "VOXEL_REMESH":
        target_mm = float(getattr(settings, "target_edge_mm", 0.25))
        if preview_mode == "VIEWPORT":
            target_mm *= vp_mult
        avg_scale = (obj_scale[0] + obj_scale[1] + obj_scale[2]) / 3.0
        voxel_bu = max(mm_to_blender_units(target_mm, scene) / avg_scale, 1e-5)

        m2v = node_tree.nodes.new("GeometryNodeMeshToVolume")
        m2v.resolution_mode = "VOXEL_SIZE"
        node_tree.links.new(geo_socket, m2v.inputs["Mesh"])
        m2v.inputs["Voxel Size"].default_value = voxel_bu
        m2v.inputs["Interior Band Width"].default_value = voxel_bu * 3.0

        v2m = node_tree.nodes.new("GeometryNodeVolumeToMesh")
        v2m.resolution_mode = "GRID"
        node_tree.links.new(m2v.outputs["Volume"], v2m.inputs["Volume"])
        v2m.inputs["Threshold"].default_value = 0.1
        v2m.inputs["Adaptivity"].default_value = 0.0
        return v2m.outputs["Mesh"]

    if prep_mode == "LOCALIZED":
        if levels <= 0:
            return geo_socket
        blur = node_tree.nodes.new("GeometryNodeBlurAttribute")
        blur.data_type = "FLOAT"
        node_tree.links.new(prelim_mask_socket, blur.inputs["Value"])
        blur.inputs["Iterations"].default_value = 2

        cmp_n = node_tree.nodes.new("FunctionNodeCompare")
        a_s, b_s, sel_bool = configure_compare_node(
            cmp_n, data_type="FLOAT", operation="GREATER_THAN"
        )
        node_tree.links.new(blur.outputs["Value"], a_s)
        b_s.default_value = 0.001

        sep = node_tree.nodes.new("GeometryNodeSeparateGeometry")
        sep.domain = "FACE"
        node_tree.links.new(geo_socket, sep.inputs["Geometry"])
        node_tree.links.new(sel_bool, sep.inputs["Selection"])

        sub = node_tree.nodes.new("GeometryNodeSubdivideMesh")
        node_tree.links.new(sep.outputs["Selection"], sub.inputs["Mesh"])
        sub.inputs["Level"].default_value = levels

        join = node_tree.nodes.new("GeometryNodeJoinGeometry")
        node_tree.links.new(sep.outputs["Inverted"], join.inputs["Geometry"])
        node_tree.links.new(sub.outputs["Mesh"], join.inputs["Geometry"])

        merge = node_tree.nodes.new("GeometryNodeMergeByDistance")
        node_tree.links.new(join.outputs["Geometry"], merge.inputs["Geometry"])
        merge.inputs["Distance"].default_value = 1e-5
        return merge.outputs["Geometry"]

    return geo_socket
