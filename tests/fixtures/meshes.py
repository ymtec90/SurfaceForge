# SPDX-License-Identifier: GPL-3.0-or-later
"""Deterministic mesh, heightmap, and Texture Pack test fixtures."""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path
from typing import Any

import bmesh
import bpy


def clear_scene() -> None:
    """Reset the active Blender scene to an empty clean state."""
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for ng in list(bpy.data.node_groups):
        bpy.data.node_groups.remove(ng)
    for img in list(bpy.data.images):
        bpy.data.images.remove(img)


def create_cube_mm(
    name: str = "TestCube",
    size_mm: float = 40.0,
    subdivisions: int = 0,
    scene: Any = None,
) -> Any:
    """Create a closed manifold cube of physical ``size_mm`` in the active scene."""
    target_scene = scene or bpy.context.scene
    scale_len = float(target_scene.unit_settings.scale_length)
    size_bu = (size_mm * 0.001) / max(scale_len, 1e-9)

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    try:
        bmesh.ops.create_cube(bm, size=size_bu)
        if subdivisions > 0:
            bmesh.ops.subdivide_edges(
                bm, edges=list(bm.edges), cuts=subdivisions, use_grid_fill=True
            )
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()

    obj = bpy.data.objects.new(name, mesh)
    target_scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


def create_cad_stretched_cube_mm(
    name: str = "CADCube",
    size_mm: float = 40.0,
    scene: Any = None,
) -> Any:
    """Create a triangulated cube with intentionally extreme stretched CAD triangles."""
    target_scene = scene or bpy.context.scene
    scale_len = float(target_scene.unit_settings.scale_length)
    half = ((size_mm * 0.001) / max(scale_len, 1e-9)) * 0.5

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    try:
        bmesh.ops.create_cube(bm, size=half * 2.0)
        # Subdivide only along one long strip so aspect ratio becomes extreme
        top_edges = [
            e
            for e in bm.edges
            if abs(e.verts[0].co.z - half) < 1e-5 and abs(e.verts[1].co.z - half) < 1e-5
        ]
        if top_edges:
            bmesh.ops.subdivide_edges(bm, edges=top_edges[:1], cuts=20, use_grid_fill=False)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()

    obj = bpy.data.objects.new(name, mesh)
    target_scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    return obj


def create_cylinder_mm(
    name: str = "TestCylinder",
    diameter_mm: float = 30.0,
    height_mm: float = 40.0,
    segments: int = 32,
    scene: Any = None,
) -> Any:
    """Create a closed manifold cylinder in millimeters."""
    target_scene = scene or bpy.context.scene
    scale_len = float(target_scene.unit_settings.scale_length)
    rad_bu = ((diameter_mm * 0.5) * 0.001) / max(scale_len, 1e-9)
    depth_bu = (height_mm * 0.001) / max(scale_len, 1e-9)

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    try:
        bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=False,
            segments=segments,
            radius1=rad_bu,
            radius2=rad_bu,
            depth=depth_bu,
        )
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()

    obj = bpy.data.objects.new(name, mesh)
    target_scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    return obj


def create_overhang_wedge_mm(
    name: str = "OverhangBlock",
    overhang_from_vertical_deg: float = 65.0,
    scene: Any = None,
) -> Any:
    """Create a subdivided slanted block whose underside has a known steep overhang angle."""
    target_scene = scene or bpy.context.scene
    scale_len = float(target_scene.unit_settings.scale_length)
    bu = 0.001 / max(scale_len, 1e-9)

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    try:
        bmesh.ops.create_cube(bm, size=40.0 * bu)
        # Tilt top-outward along +X so the +X side becomes a steep downward-facing overhang
        shift_x = math.tan(math.radians(overhang_from_vertical_deg)) * (40.0 * bu)
        for v in bm.verts:
            if v.co.z > 0 and v.co.x > 0:
                v.co.x += shift_x
        bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=6, use_grid_fill=True)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()

    obj = bpy.data.objects.new(name, mesh)
    target_scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    return obj


def create_open_non_manifold_cube(name: str = "OpenCube", scene: Any = None) -> Any:
    """Create a cube missing its top face (4 open boundary edges)."""
    target_scene = scene or bpy.context.scene
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    try:
        bmesh.ops.create_cube(bm, size=0.04)
        top_faces = [f for f in bm.faces if f.normal.z > 0.9]
        bmesh.ops.delete(bm, geom=top_faces, context="FACES")
        bm.to_mesh(mesh)
    finally:
        bm.free()

    obj = bpy.data.objects.new(name, mesh)
    target_scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    return obj


def create_inverted_normal_cube(name: str = "InvertedCube", scene: Any = None) -> Any:
    """Create a closed cube with all face normals pointing inward."""
    target_scene = scene or bpy.context.scene
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    try:
        bmesh.ops.create_cube(bm, size=0.04)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()

    obj = bpy.data.objects.new(name, mesh)
    target_scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    return obj


def write_test_grayscale_png(filepath: Path, width: int = 32, height: int = 32) -> Path:
    """Write a deterministic gradient PNG heightmap with zero external dependencies."""
    rows = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            val = int(((x + y) / max(width + height - 2, 1)) * 255)
            row.extend((val, val, val))
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(tag: bytes, payload: bytes) -> bytes:
        return (
            struct.pack(">I", len(payload))
            + tag
            + payload
            + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw))
        + chunk(b"IEND", b"")
    )
    filepath.parent.mkdir(parents=True, exist_ok=True)
    filepath.write_bytes(png)
    return filepath
