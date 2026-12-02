# SPDX-License-Identifier: GPL-3.0-or-later
"""bmesh manifold validation, dimensional reporting, and lightweight auto-repair."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import bmesh
import bpy

from ..core.units import get_scene_unit_scale


@dataclass(frozen=True)
class ValidationReport:
    """Comprehensive pre-export printability and manifoldness check result."""

    is_manifold: bool
    non_manifold_edges: int
    boundary_edges: int
    multi_face_edges: int
    wire_edges: int
    loose_vertices: int
    degenerate_faces: int
    inverted_normals: bool
    signed_volume_mm3: float
    dimensions_mm: tuple[float, float, float]
    vertex_count: int
    triangle_count: int
    warnings: tuple[str, ...]

    def summary_text(self) -> str:
        """Return a concise single-line human-readable status summary."""
        if self.is_manifold and not self.inverted_normals and self.degenerate_faces == 0:
            return f"Manifold ({self.triangle_count:,} tris)"
        issues: list[str] = []
        if self.boundary_edges:
            issues.append(f"{self.boundary_edges} open edges")
        if self.multi_face_edges:
            issues.append(f"{self.multi_face_edges} >2-face edges")
        if self.loose_vertices:
            issues.append(f"{self.loose_vertices} loose verts")
        if self.degenerate_faces:
            issues.append(f"{self.degenerate_faces} degenerate faces")
        if self.inverted_normals:
            issues.append("inverted normals")
        return "Issues: " + ", ".join(issues)


def validate_bmesh(bm: bmesh.types.BMesh, unit_scale_length: float = 1.0) -> ValidationReport:
    """Analyze a ``bmesh`` (assumed in world space) for manifoldness and print dimensions."""
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    boundary_edges = 0
    multi_face_edges = 0
    wire_edges = 0
    non_manifold_edges = 0

    for edge in bm.edges:
        if edge.is_wire:
            wire_edges += 1
        if edge.is_boundary:
            boundary_edges += 1
        if len(edge.link_faces) > 2:
            multi_face_edges += 1
        if not edge.is_manifold:
            non_manifold_edges += 1

    loose_vertices = sum(1 for v in bm.verts if not v.link_edges)
    degenerate_faces = sum(1 for f in bm.faces if f.calc_area() < 1e-10)

    bu_to_mm = float(unit_scale_length) * 1000.0
    if bm.verts:
        xs = [v.co.x for v in bm.verts]
        ys = [v.co.y for v in bm.verts]
        zs = [v.co.z for v in bm.verts]
        dims_mm = (
            (max(xs) - min(xs)) * bu_to_mm,
            (max(ys) - min(ys)) * bu_to_mm,
            (max(zs) - min(zs)) * bu_to_mm,
        )
    else:
        dims_mm = (0.0, 0.0, 0.0)

    try:
        signed_vol_bu3 = float(bm.calc_volume(signed=True))
    except (RuntimeError, ValueError):
        signed_vol_bu3 = 0.0
    signed_vol_mm3 = signed_vol_bu3 * (bu_to_mm**3)

    is_closed = (
        boundary_edges == 0 and multi_face_edges == 0 and wire_edges == 0 and len(bm.faces) >= 4
    )
    inverted_normals = bool(is_closed and signed_vol_mm3 < -1e-6)

    triangle_count = sum(max(1, len(f.verts) - 2) for f in bm.faces)
    is_manifold = (
        non_manifold_edges == 0 and wire_edges == 0 and loose_vertices == 0 and len(bm.faces) > 0
    )

    warnings: list[str] = []
    if boundary_edges:
        warnings.append(f"{boundary_edges} boundary (open) edges")
    if multi_face_edges:
        warnings.append(f"{multi_face_edges} non-manifold (>2 face) edges")
    if wire_edges:
        warnings.append(f"{wire_edges} wire edges")
    if loose_vertices:
        warnings.append(f"{loose_vertices} loose vertices")
    if degenerate_faces:
        warnings.append(f"{degenerate_faces} degenerate zero-area faces")
    if inverted_normals:
        warnings.append("Outward normals are inverted (negative signed volume)")

    return ValidationReport(
        is_manifold=is_manifold,
        non_manifold_edges=non_manifold_edges,
        boundary_edges=boundary_edges,
        multi_face_edges=multi_face_edges,
        wire_edges=wire_edges,
        loose_vertices=loose_vertices,
        degenerate_faces=degenerate_faces,
        inverted_normals=inverted_normals,
        signed_volume_mm3=signed_vol_mm3,
        dimensions_mm=dims_mm,
        vertex_count=len(bm.verts),
        triangle_count=triangle_count,
        warnings=tuple(warnings),
    )


def auto_repair_bmesh(
    bm: bmesh.types.BMesh,
    merge_distance_mm: float = 0.001,
    unit_scale_length: float = 1.0,
) -> dict[str, int]:
    """Perform lightweight non-destructive repair on an export/validation ``bmesh`` copy."""
    stats = {
        "removed_loose_verts": 0,
        "removed_wire_edges": 0,
        "merged_verts": 0,
        "dissolved_degenerate": 0,
        "flipped_normals": 0,
    }

    wire_edges = [e for e in bm.edges if e.is_wire]
    if wire_edges:
        bmesh.ops.delete(bm, geom=wire_edges, context="EDGES")
        stats["removed_wire_edges"] = len(wire_edges)

    loose_verts = [v for v in bm.verts if not v.link_edges]
    if loose_verts:
        bmesh.ops.delete(bm, geom=loose_verts, context="VERTS")
        stats["removed_loose_verts"] = len(loose_verts)

    merge_bu = (float(merge_distance_mm) * 0.001) / max(float(unit_scale_length), 1e-9)
    if merge_bu > 0.0 and len(bm.verts) > 0:
        before_v = len(bm.verts)
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=merge_bu)
        stats["merged_verts"] = max(0, before_v - len(bm.verts))

    degen_edges = [e for e in bm.edges if e.calc_length() < 1e-8]
    if degen_edges:
        bmesh.ops.collapse(bm, edges=degen_edges)
        stats["dissolved_degenerate"] = len(degen_edges)

    if len(bm.faces) > 0:
        prev_normals = [f.normal.copy() for f in bm.faces]
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        flipped = sum(
            1 for f, old_n in zip(bm.faces, prev_normals, strict=False) if f.normal.dot(old_n) < 0.0
        )
        try:
            if float(bm.calc_volume(signed=True)) < 0.0:
                bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
                flipped = len(bm.faces)
        except (RuntimeError, ValueError):
            flipped = max(flipped, 0)
        stats["flipped_normals"] = flipped

    return stats


def validate_evaluated_object(
    obj: Any,
    scene: Any = None,
    force_print_resolution: bool = False,
) -> ValidationReport:
    """Evaluate ``obj`` with its active modifiers non-destructively and return ``ValidationReport``."""
    from ..core.properties import suspend_property_updates
    from ..nodes.master import sync_surfaceforge_node_tree

    target_scene = scene or getattr(bpy.context, "scene", None)
    sf = getattr(obj, "surfaceforge", None)
    orig_mode = sf.preview_mode if sf is not None else "VIEWPORT"
    switched = False

    try:
        if force_print_resolution and sf is not None and sf.enabled and orig_mode != "PRINT":
            with suspend_property_updates():
                sf.preview_mode = "PRINT"
            sync_surfaceforge_node_tree(obj, target_scene)
            switched = True

        depsgraph = bpy.context.evaluated_depsgraph_get()
        eval_obj = obj.evaluated_get(depsgraph)
        eval_mesh = eval_obj.to_mesh()
        bm = bmesh.new()
        try:
            bm.from_mesh(eval_mesh)
            bm.transform(obj.matrix_world)
            unit_scale = get_scene_unit_scale(target_scene)
            return validate_bmesh(bm, unit_scale_length=unit_scale)
        finally:
            bm.free()
            eval_obj.to_mesh_clear()
    finally:
        if switched and sf is not None:
            with suspend_property_updates():
                sf.preview_mode = orig_mode
            sync_surfaceforge_node_tree(obj, target_scene)
