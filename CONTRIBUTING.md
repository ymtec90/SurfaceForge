# Contributing to SurfaceForge

Thank you for contributing to **SurfaceForge**! Whether you are fixing a Geometry Nodes edge case, adding a new procedural texture preset, authoring a CC0 Texture Pack, or translating the UI, this guide covers the setup, standards, and verification gates required for every Pull Request.

---

## 1. Prerequisites

- **Blender 4.2 LTS+** (4.2 LTS, 4.5 LTS, or 5.x) installed and available on your `PATH` (or via full binary path on macOS/Windows).
- **Python 3.11+** (bundled inside Blender, or system Python for running `scripts/extract_changelog.py`).
- **Ruff** (`pip install ruff` or `brew install ruff`) for linting and formatting.
- **Git** for version control.

---

## 2. Local Development Setup

Clone the repository and inspect the layout:

```bash
git clone https://github.com/ymtec90/SurfaceForge.git
cd SurfaceForge
```

### Installing Locally in Blender for Interactive Testing

To test changes live inside Blender's 3D Viewport:

1. Build an extension `.zip` locally:
   ```bash
   blender --command extension build --source-dir ./surfaceforge --output-dir ./dist
   ```
2. In Blender (`4.2 LTS+`), go to **Edit > Preferences > Get Extensions**, click the top-right dropdown (**Install from Disk...**), and select `./dist/surfaceforge-1.0.0.zip`.
3. Alternatively, symlink `./surfaceforge` into your local Blender user extensions directory during active development.

---

## 3. Repository & Add-on Structure

- [`surfaceforge/`](surfaceforge/): Packable Blender Extension root (`blender_manifest.toml`).
  - `core/` — Unit conversions (`mm` <-> Blender Units), Blender 4.2/4.5/5.x compatibility, node versioning, PropertyGroups.
  - `textures/` — 42+ procedural presets, unified GN/Shader pattern compiler, external 8/16/32-bit heightmaps, Texture Pack validator/loader.
  - `nodes/` — Programmatic Geometry Nodes builders (`SF_Master_SurfaceForge_v1`), projections, Auto-Prep, 3D Print protection masks, Dual-Mode shader sync.
  - `masks/` — Weight Paint Quick Mask Brush, Face Selection saver, and Mask Preview operators.
  - `printing/` — FDM/Resin Printer Profiles, `bmesh` manifold validator & auto-repair, pure-Python 3MF / STL / OBJ exporters.
  - `ui/` — N-Panel (`SurfaceForge`), Layer Stack `UIList`, `bpy.utils.previews` gallery, 3D Gizmo Empty, Asset Browser drag-and-drop.
  - `i18n/` — English base UI strings and Brazilian Portuguese (`pt_BR`) dictionary.
- [`tests/`](tests/): Headless Blender unit & integration suite (`tests/run_tests.py`).
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md): Deep technical architecture, math formulas, and module dependency rules.
- [`docs/TEXTURE_PACKS.md`](docs/TEXTURE_PACKS.md): Guide for creating & validating CC0 Texture Packs without Python.
- [`docs/PRD.md`](docs/PRD.md): Complete Product Requirements Document (PT-BR).

---

## 4. Non-Negotiable Engineering Rules

1. **Physical Millimeter Precision:** Never hardcode raw Blender Units (`0.001`). Always route millimeter inputs (`depth_mm`, `scale_mm`, `base_margin_mm`, `target_edge_mm`) through `surfaceforge/core/units.py` so `scene.unit_settings.scale_length` and non-uniform `obj.scale` are honored.
2. **Non-Destructive Guarantee:** Never mutate the user's base mesh vertices, UVs, or original material links permanently. `Shader Preview` and `Preview Mask` must snapshot and restore exact original material links, and printing/export pipelines must operate on temporary evaluated copies cleaned up in `finally` blocks.
3. **Programmatic Geometry Nodes Only:** Never commit binary `.blend` node-group templates for core modifiers. Build trees deterministically in Python under `surfaceforge/nodes/` using Blender 4.2 LTS+ `NodeTreeInterface` APIs (`core/compat.py`).
4. **Module Boundaries:** `core/` must never import `ui/` or `printing/`. `core/`, `textures/`, `nodes/`, `masks/`, and `printing/` must remain headless-safe (zero `bpy.context.area` assumptions).
5. **Relative Imports Inside `surfaceforge/`:** Always use relative imports (`from ..core.units import ...`) so the extension works both under `bl_ext.<repo>.surfaceforge` and in headless tests.
6. **Zero Runtime Network Calls or Pip Dependencies:** Comply strictly with `extensions.blender.org` offline policies.

---

## 5. Common Contribution Workflows

### Adding a New Procedural Texture Preset
1. Add a `TexturePreset` entry in [`surfaceforge/textures/catalog.py`](surfaceforge/textures/catalog.py) with 2–6 semantic `ParamSpec`s.
2. If introducing a new generator family, implement it in [`surfaceforge/textures/procedural_builder.py`](surfaceforge/textures/procedural_builder.py) using only nodes valid in both `GeometryNodeTree` and `ShaderNodeTree`.
3. Add heightfield synthesis support in [`surfaceforge/textures/thumbnails.py`](surfaceforge/textures/thumbnails.py) and regenerate `surfaceforge/assets/thumbnails/*.png` and `surfaceforge/assets/pack.json`.
4. Run `tests/run_tests.py -- --suite textures` to verify Geometry Node build, Shader Node build, thumbnail PNG validity, and `pack.json` schema compliance.

### Contributing a Community Texture Pack (No Python Required)
See [`docs/TEXTURE_PACKS.md`](docs/TEXTURE_PACKS.md) for the directory layout, `pack.json` format, `schemas/texture-pack.schema.json` constraints, and local validation commands.

### Adding or Updating Translations (`i18n`)
1. Keep all Python UI labels, tooltips, and operator reports in clear **English**.
2. Add or update translations in [`surfaceforge/i18n/translations.py`](surfaceforge/i18n/translations.py) under the appropriate locale key (e.g. `"pt_BR"`, `"es"`, `"de"`).

---

## 6. Mandatory Verification Gates Before Opening a PR

All Pull Requests must pass CI (`.github/workflows/ci.yml`). Run these locally before pushing:

```bash
# 1. Lint & formatting
ruff check surfaceforge tests scripts
ruff format --check surfaceforge tests scripts

# 2. Validate JSON schemas and built-in pack.json
python3 -m json.tool schemas/texture-pack.schema.json > /dev/null
python3 -m json.tool surfaceforge/assets/pack.json > /dev/null

# 3. Validate Blender Extension manifest and packaging rules
blender --command extension validate ./surfaceforge

# 4. Run full headless Blender test suite
blender --background --factory-startup --python tests/run_tests.py

# 5. Test local extension build
blender --command extension build --source-dir ./surfaceforge --output-dir ./dist
```

---

## 7. Licensing

By submitting a contribution to this repository, you agree to license your work under SurfaceForge's dual open-source structure:
- **Python source code & tests:** `GNU GPL-3.0-or-later` (`SPDX-License-Identifier: GPL-3.0-or-later`)
- **Built-in presets, thumbnails, and bundled assets:** `CC0-1.0`

Never submit proprietary assets, obfuscated code, or third-party textures without explicit compatible open-source licensing.
