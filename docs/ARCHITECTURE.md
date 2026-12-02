# SurfaceForge Architecture (`v1.0.0`)

This document describes the internal architecture, module boundaries, Geometry Nodes generation pipeline, Dual-Mode Shader synchronization, physical millimeter math, and 3D-print export internals of **SurfaceForge**.

For product requirements, personas, and functional specifications, see [`docs/PRD.md`](PRD.md).

---

## 1. Module Map & Dependency Boundaries

All add-on code lives under [`surfaceforge/`](../surfaceforge/) so that `blender --command extension build` packages a clean, self-contained Blender 4.2 LTS+ Extension.

```text
surfaceforge/
├── blender_manifest.toml   # Official Blender Extension manifest (GPL-3.0-or-later)
├── __init__.py             # Lifecycle register()/unregister() + .blend load_post migrator
├── core/
│   ├── compat.py           # Blender 4.2 / 4.5 / 5.x node-socket & exporter adapters
│   ├── units.py            # Physical mm <-> BU conversions, scale compensation, vertex budget
│   ├── versioning.py       # sf_node_version tagging & non-destructive node-tree migration
│   └── properties.py       # PropertyGroups (Object.surfaceforge, layers, AddonPreferences)
├── textures/
│   ├── catalog.py          # 42+ procedural TexturePreset specs (2-6 semantic params each)
│   ├── procedural_builder.py # Shared GN & Shader node compiler per generator family
│   ├── heightmap.py        # External 8/16/32-bit Non-Color loader & [0..1] normalizer
│   ├── pack_loader.py      # Pure-Python schemas/texture-pack.schema.json validator & loader
│   └── thumbnails.py       # CC0 256x256 PNG thumbnail & pack.json / Asset Catalog generator
├── nodes/
│   ├── projections.py      # Triplanar (No UV), Procedural 3D, Cylindrical, Spherical, UV
│   ├── autoprep.py         # Topology health diagnostic + Subdivide / Voxel Remesh / Localized
│   ├── layer_engine.py     # Multi-layer stack evaluation, profiles, and 7 blend modes
│   ├── mask_nodes.py       # Real-time 3D Print guards (Base Z, Overhang, Sharp Edge) + manual masks
│   ├── shader_sync.py      # Non-destructive Dual-Mode Bump & Mask Preview overlay + link restore
│   └── master.py           # SF_Master_SurfaceForge_v1 orchestrator & Set Position offset
├── masks/
│   └── operators.py        # Quick Mask Brush (Weight Paint), Face Selection saver, Mask Preview
├── printing/
│   ├── profiles.py         # FDM Standard (0.4mm), FDM Fine (0.2mm), Resin SLA/MSLA, Custom
│   ├── validator.py        # bmesh manifold checker, dimensions (mm), lightweight auto-repair
│   ├── exporter_3mf.py     # Pure-Python 3MF Core Spec 1.2.3 writer (zipfile + ElementTree)
│   └── export_pipeline.py  # Non-destructive STL/OBJ/3MF export, optional Decimate & Scene Bake
├── ui/
│   ├── previews.py         # bpy.utils.previews lifecycle manager
│   ├── operators.py        # Setup, Dual-Mode, Layer Stack CRUD, Gizmo Empty, Copy Stack
│   ├── panels.py           # 3D Viewport N-Panel (5 collapsible sub-panels) & UIList
│   └── asset_browser.py    # Asset Library registration & 3D Viewport FileHandler drag-and-drop
├── i18n/
│   └── translations.py     # bpy.app.translations dictionary (EN default + pt_BR)
└── assets/                 # 42 CC0 PNG thumbnails, pack.json, blender_assets.cats.txt
```

### Strict Dependency Rules

1. **`core/`** never imports `ui/` or `printing/`.
2. **`core/`, `textures/`, `nodes/`, `masks/`, and `printing/`** are headless-safe and make zero assumptions about `bpy.context.area`.
3. **`printing/`** never mutates the user's original parametric object; all validation, auto-repair, decimation, and export run on temporary evaluated mesh copies cleaned up in `finally` blocks.
4. All internal package imports use relative imports (`from ..core import ...`) so the extension works identically under `bl_ext.<repo>.surfaceforge` and direct test imports.

---

## 2. Physical Millimeter & Non-Uniform Scale Math (`core/units.py`)

Every user-facing length (`Depth`, `Scale`, `Offset`, `Base Margin`, `Target Edge`, `Sharp Edge Buffer`) is authored in **real millimeters**:

$$\text{BU} = \frac{\text{mm} \times 0.001}{\text{scene.unit\_settings.scale\_length}}$$

When an object has unapplied or non-uniform scale $\mathbf{s} = (s_x, s_y, s_z)$ from `obj.matrix_world.to_scale()`, Geometry Nodes operates in **object space**. To guarantee isotropic world-space relief:

1. **World Normal Recovery:** $\hat{\mathbf{n}}_{\text{world}} = \text{normalize}(\mathbf{n}_{\text{obj}} \odot \mathbf{s}^{-1})$
2. **Coordinate Space:** $\mathbf{p}_{\text{mm}} = \mathbf{p}_{\text{obj}} \odot (\mathbf{s} \cdot \text{scale\_length} \cdot 1000)$
3. **Displacement Offset:** $\Delta \mathbf{p}_{\text{obj}} = \left(\hat{\mathbf{n}}_{\text{world}} \cdot h_{\text{BU}}\right) \odot \mathbf{s}^{-1}$

---

## 3. Programmatic Geometry Nodes & Versioning (`nodes/` & `core/versioning.py`)

SurfaceForge never commits binary `.blend` templates for core modifiers. Instead, `sync_surfaceforge_node_tree()` deterministically builds `SF_Master_SurfaceForge_v1_<object>` in Python using Blender 4.2 LTS+ `NodeTreeInterface` sockets.

Each generated node group stores `sf_node_version = CURRENT_NODE_VERSION`. On file load (`bpy.app.handlers.load_post`), `migrate_object_if_needed()` upgrades older node groups non-destructively while preserving every layer, parameter, and mask setting stored in `Object.surfaceforge`.

---

## 4. Dual-Mode Preview Pipeline (`nodes/shader_sync.py`)

1. **`SHADER` Mode:** `Set Position` displacement is multiplied by `0.0` and heavy Auto-Prep subdivision is bypassed. `build_procedural_pattern()` (shared with Geometry Nodes!) compiles the active layer directly into a temporary `ShaderNodeBump` overlay (`SF_Preview_*`) after snapshotting existing `Principled BSDF.Normal` links into material custom properties.
2. **`VIEWPORT` / `PRINT` Modes:** `restore_original_materials()` removes all `SF_Preview_*` nodes and restores the exact original material links (or deletes temporary preview materials if the object originally had none).
3. **`PRINT` Safety Guardrail:** Switching to `PRINT` estimates resulting vertices from surface area and target edge length and blocks unconfirmed execution above `max_safe_vertices` (`2,500,000` default).

---

## 5. Real-Time 3D Print Protections (`nodes/mask_nodes.py`)

- **Base / Build Plate Z Guard:** Uses `GeometryNodeBoundBox.Min.Z` to compute $z_{\text{rel}} = p_z - Z_{\min}$ and maps $[M, M + F]$ with `SMOOTHSTEP` so all vertices within `Base Margin (mm)` have strictly zero displacement.
- **Overhang Guard:** Evaluates $\theta = \arccos(\text{clamp}(\hat{\mathbf{n}}_{\text{world}} \cdot (0, 0, -1), -1, 1))$ and smoothly attenuates displacement as faces enter the downward overhang cutoff zone.
- **Sharp Edge / Tolerance Guard:** Evaluates `EdgeAngle`, `sharp_edge`, and `bevel_weight_edge` strictly on the `EDGE` domain (`GeometryNodeFieldOnDomain(domain='EDGE')`), propagates to vertices, and blurs across `Sharp Edge Buffer (mm)` to protect mechanical chamfers and screw holes.

---

## 6. Pure-Python 3MF & Non-Destructive Export (`printing/`)

`exporter_3mf.py` writes valid *3MF Core Specification 1.2.3* archives using only Python's stdlib `zipfile` and `xml.etree.ElementTree`, declaring `unit="millimeter"` and triangulating all faces via `bmesh.ops.triangulate`. Binary STL and OBJ exports wrap `bpy.ops.wm.stl_export` and `bpy.ops.wm.obj_export` through `core/compat.py` with millimeter `global_scale`.
