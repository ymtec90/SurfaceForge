# Changelog

All notable changes to **SurfaceForge** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.0.1] - 2026-12-03

### Fixed
- **N-Panel Dual-Mode Preview crash (`SURFACEFORGE_PT_main.draw`):** Fixed `AttributeError: 'UILayout' object has no attribute 'depress'` raised when rendering the *SurfaceForge Setup & Resolution* panel in the 3D Viewport N-Panel. Replaced the invalid `sub.depress = ...` assignment on a `UILayout` row with the supported `depress=(sf.preview_mode == mode_id)` keyword argument directly on `row.operator("surfaceforge.set_preview_mode", ...)`.
- **Headless UI draw regression coverage:** Added RNA-backed `UILayout` draw validation tests in `tests/test_ui.py` exercising all SurfaceForge panels, conditional branches, `UIList` layouts, and preferences against Blender's live `UILayout.bl_rna` schema.

## [1.0.0] - 2026-12-02

### Added
- **Core Blender 4.2 LTS+ Extension (`surfaceforge/`):** Official `blender_manifest.toml` (`GPL-3.0-or-later`), physical millimeter unit engine (`core/units.py`) with `scene.unit_settings.scale_length` and non-uniform `obj.scale` compensation, Blender 4.2/4.5/5.x compatibility layer (`core/compat.py`), and `sf_node_version` non-destructive `.blend` migration (`core/versioning.py`).
- **Programmatic Geometry Nodes & Layer Stack (`nodes/`):** `SF_Master_SurfaceForge_v1` modifier builder supporting unlimited non-destructive texture layers, 7 blend modes (`Add`, `Subtract`, `Mix`, `Multiply`, `Min`, `Max`, `Overlay`), `Emboss`/`Deboss`/`Centered` direction, height shaping (`Contrast`, `Gamma`, `Clamp`, `Pre-Smooth`), and stack copy across selected meshes.
- **UV-Free Projections & Dual-Mode Preview:** Triplanar (Box), Procedural 3D, Cylindrical, Spherical, and optional UV projections; 1-click switching between *Shader Preview* (non-destructive bump overlay restoring exact original material links), *Viewport Geometry*, and *Print Resolution* (with configurable `2.5M` vertex safety guardrail).
- **Auto-Prep Topology Pipeline:** Automatic topology health diagnostics (detecting stretched CAD triangles, unapplied scale, and open edges) plus *Subdivide (Simple/Catmull-Clark)*, *Voxel Remesh (mm)*, and *Localized Mask Subdivision*.
- **42 Procedural Presets + Heightmaps + Community Texture Packs (`textures/`):** Complete procedural catalog across 6 categories (8 *Fabrics*, 8 *Wood & Organic*, 8 *Industrial & Grip*, 7 *Stone & Concrete*, 6 *Geometric*, 5 *Fuzzy & Noise*), 8/16/32-bit external heightmap loader, 256×256 CC0 PNG thumbnails, and strict `schemas/texture-pack.schema.json` loader for folder and `.zip` packs.
- **Real-Time 3D Print Protections & Manual Masks (`masks/`):** Geometry Nodes guards for *Base / Build Plate Z*, *Overhang Angle*, and *Sharp Edges / Mechanical Tolerances*, plus Vertex Group (*Quick Mask Brush* 1-click Weight Paint), Sculpt Face Sets, Face Selection attributes, Material Slots, 3D Object Proximity, Boolean mask combiners, and *Preview Mask* viewport toggle.
- **Printer Profiles, Manifold Validation & Direct Export (`printing/`):** *FDM Standard (0.4 mm)*, *FDM Fine (0.2 mm)*, *Resin SLA/MSLA*, and *Custom* profiles; `bmesh` manifold validator & lightweight auto-repair; optional pre-export *Decimate*; *Bake Copy to Scene*; and non-destructive millimeter export to **STL (binary)**, **OBJ**, and **pure-Python 3MF** (*3MF Core Spec 1.2.3*).
- **N-Panel UI, 3D Gizmos, Asset Browser & i18n (`ui/`, `i18n/`):** 5 collapsible N-Panel sub-panels, `UIList` Layer Stack, `bpy.utils.previews` thumbnail gallery, 3D Transform Empty/Gizmo, Asset Library registration & Viewport drag-and-drop `FileHandler`, and English + Brazilian Portuguese (`pt_BR`) translations.
- **Headless Test Suite & Documentation:** 26 automated headless Blender tests (`tests/run_tests.py`), [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`CONTRIBUTING.md`](CONTRIBUTING.md), [`docs/TEXTURE_PACKS.md`](docs/TEXTURE_PACKS.md), [`docs/PRD.md`](docs/PRD.md), and CI/CD release automation (`.github/workflows/ci.yml`, `.github/workflows/release.yml`, `scripts/extract_changelog.py`).
