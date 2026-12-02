---
name: surfaceforge-geometry-nodes
description: >-
  Use when implementing or modifying SurfaceForge Geometry Nodes node groups,
  programmatic node-tree builders, version migration, Triplanar/Cylindrical/Spherical/UV
  projections, Auto-Prep (Subdivide, Voxel Remesh, Localized Mask Subdiv), 3D Print
  protection masks (Base Z, Overhangs, Sharp Edges, Proximity), or Dual-Mode Shader Preview sync.
---

# SurfaceForge Geometry Nodes & Dual-Mode Engine

## Purpose

Implement and maintain the non-destructive Geometry Nodes and Dual-Mode preview architecture defined in [`docs/PRD.md`](../../../docs/PRD.md) (Modules A, C, D and Sections 6.3–6.4).

## Architectural Rules

1. **Programmatic Node Construction Only:**
   - Build all core node groups (`SF_Master_SurfaceForge_v1`, `SF_AutoPrep_v1`, `SF_Projection_*`, `SF_Mask_3DPrint_v1`, `SF_Layer_Evaluator_v1`) in Python under `surfaceforge/nodes/`.
   - Never rely on committed binary `.blend` node-group templates for core modifiers.
   - Store `node_group["sf_node_version"] = CURRENT_NODE_VERSION` and implement idempotent upgrades when opening older `.blend` scenes.
2. **Blender 4.2 LTS+ API Compatibility:**
   - Use `node_tree.interface.new_socket(...)` (Blender 4.x `NodeTreeInterface`), never deprecated `inputs.new` / `outputs.new` on node groups.
   - Route any version-specific node types or socket identifiers between Blender 4.2, 4.5, and 5.x through `surfaceforge/core/compat.py`.
3. **Physical Millimeters Everywhere:**
   - Convert all user-facing millimeter values (`depth_mm`, `scale_mm`, `base_margin_mm`, `feather_mm`, `target_edge_mm`) via `core/units.py` before feeding `Set Position` or texture coordinate scaling.
   - Account for `scene.unit_settings.scale_length` and non-uniform `obj.scale`.

## Step-by-Step Procedures

### 1. Projections (`RF-009` to `RF-011`)
- **Triplanar (No UV):** Evaluate 3 orthogonal projections (XY, XZ, YZ) from object-space position divided by `scale_mm`; compute blend weights from `abs(Normal) ** blend_sharpness`, normalize weights to sum to `1.0`.
- **Procedural 3D:** Feed object-space position (with optional 3D Transform Empty offset/rotation/scale) directly into 3D procedural textures for zero-seam evaluation.
- **Cylindrical / Spherical:** Compute atan2/azimuth and height/elevation around configurable axis (`X`/`Y`/`Z`) with seam mitigation (`cos`/`sin` or periodic noise wrapping for procedurals).
- **UV Map:** Read named UV attribute via `Named Attribute` (`FLOAT_VECTOR`) when explicitly chosen.

### 2. Auto-Prep & Dual-Mode (`RF-016` to `RF-022`)
- **Topology Health Diagnostic:** Inspect polygon count, face-area variance (flagging long CAD triangles), unapplied scale, and open edges before enabling heavy displacement.
- **Localized Mask Subdivision:** Compute final mask scalar `> threshold` (expanded slightly for feather boundary) and pass selection into `GeometryNodeSubdivideMesh` before `Set Position` so flat unmasked zones stay lightweight.
- **Dual-Mode Switching:**
  - `SHADER`: Keep `Set Position` offset at `0.0` (disable heavy prep subdivs) and attach non-destructive `SF_Preview_Bump_Overlay` synced from the same preset spec; restore original material cleanly when exiting `SHADER`.
  - `VIEWPORT`: Apply real `Set Position` at reduced resolution multiplier (e.g., `2x` edge length).
  - `PRINT`: Apply real `Set Position` at physical `target_edge_mm` from the active Printer Profile, checking the `2.5M` vertex safety guardrail first.

### 3. Real-Time 3D Print Protection Masks (`RF-026` to `RF-029`)
- **Base / Build Plate Z Guard:** Use `Bounding Box (Min.Z)` + `Position.Z`; map `[Z_min + base_margin, Z_min + base_margin + feather]` to `[0.0, 1.0]` with smoothstep.
- **Overhang Guard:** Compute angle between `Normal` and `(0, 0, -1)` via `arccos(clamp(dot(N, -Z), -1, 1))`; attenuate displacement smoothly as angle enters unsafe overhang zone (`> max_overhang_deg`).
- **Sharp Edge / Tolerance Guard:** Evaluate edge dihedral angle (`Edge Angle`) or `sharp_edge` / `bevel_weight` attributes, blur/spread across `edge_buffer_mm` on point domain, and multiply `0.0` around protected mechanical features.
- **Mask Combiner:** Compose manual masks (`Vertex Group`, `Face Set`, `Material Slot`, `Object Proximity`) and 3D Print guards via `Add`, `Subtract`, `Intersect`, `Multiply`, `Invert`, and `Feather`.

## Verification

Run headless Geometry Nodes checks via:
```bash
blender --background --factory-startup --python tests/run_tests.py -- --suite nodes
```
Verify:
1. All node groups build cleanly on Blender 4.2 LTS+ with zero orphan sockets or invalid links.
2. Displacement magnitude in meters equals `depth_mm * 0.001 / scale_length` within `<= 2%`.
3. `Base Protection` keeps vertices within `Z_min + base_margin_mm` strictly un-displaced (`delta == 0`).
