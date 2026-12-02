---
name: surfaceforge-blender-ui
description: >-
  Use when implementing or modifying SurfaceForge's Blender 3D Viewport N-Panel,
  Layer Stack UIList, bpy.utils.previews thumbnail gallery, Quick Mask Brush operator,
  3D Transform Empty/Gizmo, Asset Browser drag-and-drop hooks, or i18n (EN/PT-BR).
---

# SurfaceForge UX/UI, Asset Browser & Localization

## Purpose

Build an intuitive, artist- and maker-friendly Blender interface matching `docs/PRD.md` Section 8 (`RF-032` to `RF-036`) while preserving clean headless testability and `extensions.blender.org` compliance.

## UI Architecture Rules

1. **Dedicated N-Panel (`3D Viewport > N > SurfaceForge`):**
   Organize into clear, collapsible sub-panels matching the user workflow order:
   - `SURFACEFORGE_PT_main` — Active Printer Profile, Dual-Mode switcher (`Shader` / `Viewport` / `Print`), Topology Health & Auto-Prep.
   - `SURFACEFORGE_PT_layers` — Category filter, search box, `bpy.utils.previews` thumbnail gallery, `UIList` Layer Stack (mute/solo/reorder/blend mode/depth mm), Add / Import Heightmap / Duplicate buttons.
   - `SURFACEFORGE_PT_layer_settings` — Projection mode, `Emboss`/`Deboss`/`Midlevel`, `Depth (mm)`, `Scale (mm)`, Contrast/Smoothing, preset-specific parameters, and 3D Transform Empty/Gizmo controls.
   - `SURFACEFORGE_PT_masks` — 3D Print Protections (Base Z, Overhangs, Sharp Edges) + Layer Masks (Vertex Group + **Quick Mask Brush**, Face Sets, Material Slots, 3D Object Proximity) + `Preview Mask` toggle.
   - `SURFACEFORGE_PT_export` — Manifold status report, dimensions in `mm`, optional Decimate ratio, `Check Mesh`, `Bake Copy`, and 1-click `STL` / `OBJ` / `3MF`.
2. **Icon & Preview Lifecycle (`bpy.utils.previews`):**
   - Load thumbnails lazily or on `register()`, store in a module-level `preview_collections` dict, and always call `bpy.utils.previews.remove(pcoll)` in `unregister()` to prevent Blender memory leaks.
3. **Quick Mask Brush (`RF-023`):**
   - Create/activate the target `Vertex Group` on the active object, switch mode cleanly to `WEIGHT_PAINT`, and configure a sensible soft brush without failing if the user is already in Edit/Sculpt mode.
4. **3D Transform Empty / Gizmo (`RF-007`):**
   - Create or select a linked `Empty` (`PLAIN_AXES` or `CUBE`, parented optionally to the target object) and bind its object transforms directly to the active layer's projection coordinates in Geometry Nodes.
5. **Asset Browser Drag-and-Drop (`RF-034`):**
   - Register the built-in `SurfaceForge Library` path cleanly via preferences/startup hook and implement a safe `FileHandler` / `Drop` operator so dragging a preset onto any mesh in the 3D Viewport creates/updates a texture layer automatically.
6. **i18n (`bpy.app.translations`, `RF-035`):**
   - Author all strings in clear English.
   - Register/unregister `surfaceforge/i18n/translations.py` (`pt_BR` dictionary) in `__init__.py`; avoid dynamic f-strings inside `layout.label(text=...)` for translatable captions so `bpy.app.translations` matches keys reliably.

## Verification

1. Headless UI registration smoke test (register + unregister without errors in Blender 4.2 LTS+):
   ```bash
   blender --background --factory-startup --python tests/run_tests.py -- --suite ui
   ```
2. Verify `blender --command extension validate ./surfaceforge` reports zero UI/namespace/registration warnings.
