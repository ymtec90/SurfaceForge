---
name: surfaceforge-3d-print-export
description: >-
  Use when implementing or modifying SurfaceForge Printer Profiles (FDM/Resin),
  bmesh Manifold Validation, lightweight auto-repair, optional Decimate, non-destructive
  scene bake, or direct export to binary STL, OBJ, and pure-Python 3MF.
---

# SurfaceForge 3D Print Validation & Export Pipeline

## Purpose

Ensure every textured model leaves Blender watertight, accurately scaled in millimeters, and ready for OrcaSlicer, PrusaSlicer, Bambu Studio, or Chitubox (`RF-037` to `RF-044`, `Section 7.3`, `Section 9`).

## Printer Profiles (`RF-037`)

Maintain physical defaults in `surfaceforge/printing/profiles.py`:

| Profile ID | Target Edge (`mm`) | Depth Range (`mm`) | Default Depth (`mm`) | Base Margin (`mm`) | Overhang Cutoff |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `FDM_STANDARD` | `0.25` | `0.20–0.80` | `0.35` | `1.20` | `45°` |
| `FDM_FINE` | `0.12` | `0.10–0.45` | `0.20` | `0.80` | `45°` |
| `RESIN_SLA` | `0.05` | `0.04–0.30` | `0.12` | `0.50` | `55°` |
| `CUSTOM` | user (`0.02–2.00`) | user (`0.01–10.00`) | user | user | user |

## Validation & Export Workflow

1. **Non-Destructive Evaluation:**
   - Switch temporary evaluation to `Print Resolution` (or evaluate evaluated depsgraph on a temporary duplicate mesh datablock).
   - **Never** mutate or apply modifiers directly on the user's original parametric object unless executing `Bake Copy to Scene`, which creates a duplicate in a dedicated collection and keeps the original intact.
2. **Manifold Validation (`bmesh`, `RF-038`):**
   - Check `not edge.is_manifold` (open boundaries and >2-face non-manifold edges).
   - Check loose vertices (`not vert.link_edges`), zero-area/degenerate faces (`face.calc_area() < 1e-10`), and outward normal consistency.
   - Report physical bounding box (`X × Y × Z` in `mm`) and triangle count.
3. **Optional Lightweight Auto-Repair (`RF-039`):**
   - When requested by the user: remove loose geometry, merge by tiny tolerance (`<= 0.001 mm`), and `bmesh.ops.recalc_face_normals`.
4. **Optional Decimate (`RF-041`):**
   - Apply `DECIMATE` (`COLLAPSE`, configurable `ratio` `0.1–1.0`) only on the temporary export mesh, never on the live modifier stack.
5. **Exporters (`RF-040`):**
   - **STL (binary):** Write or invoke Blender's native STL exporter (`wm.stl_export` in 4.2+, wrapped via `core/compat.py`) ensuring `1 unit = 1 mm` (`global_scale` adjusted for `scene.unit_settings.scale_length`).
   - **OBJ:** Export via `wm.obj_export` with millimeter scaling.
   - **3MF (Pure Python, Zero External Add-ons):** Generate a valid `.3mf` archive using Python stdlib `zipfile` + `xml.etree.ElementTree` conforming to *3MF Core Specification 1.2.3*:
     - `[Content_Types].xml`
     - `_rels/.rels`
     - `3D/3dmodel.model` with `unit="millimeter"`, `<vertices>`, and `<triangles>` (100% triangulated).

## Verification

```bash
blender --background --factory-startup --python tests/run_tests.py -- --suite printing
```
Verify:
1. Manifold validator catches intentional open-edge and inverted-normal fixtures.
2. Exported `.stl`, `.obj`, and `.3mf` files are non-empty, `.3mf` unpacks cleanly as ZIP with valid XML and `unit="millimeter"`, and bounding boxes match expected mm dimensions within `<= 0.1%`.
3. Original object modifier stack and vertex count remain untouched after export.
