# SurfaceForge — 3D Print Surface Textures for Blender

[![CI](https://img.shields.io/badge/CI-GitHub%20Actions-blue)](#cicd--automated-releases)
[![Blender](https://img.shields.io/badge/Blender-4.2%20LTS%2B-orange)](https://www.blender.org/)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
[![Assets: CC0](https://img.shields.io/badge/Assets-CC0-lightgrey.svg)](LICENSE)

**SurfaceForge** is an open-source **Blender 4.2 LTS+ Extension** for applying non-destructive, physical surface displacement textures optimized for **3D printing (FDM & SLA/MSLA Resin)** — without requiring UV unwrapping.

It delivers full functional parity with *Surface Lab - 3D Print Textures* and adds native additive-manufacturing intelligence: real-time **Build Plate (Z) protection**, **Overhang angle attenuation**, **Sharp Edge / mechanical tolerance guards**, **Auto-Prep topology tools** (*Voxel Remesh* & *Localized Mask Subdivision*), **Dual-Mode preview** (*Shader Preview* ↔ *Viewport Geometry* ↔ *Print Resolution*), **Printer Profiles**, **Manifold Validation**, and direct **STL / OBJ / pure-Python 3MF** export.

---

## Key Capabilities

- **Non-Destructive Layer Stack:** Stack unlimited texture layers with blend modes (`Add`, `Subtract`, `Mix`, `Multiply`, `Min`, `Max`, `Overlay`), real **mm** depth, `Emboss`/`Deboss`/`Midlevel`, and 3D Transform Empty/Gizmo controls.
- **No UV Unwrapping Required:** Triplanar (Box), Procedural 3D, Cylindrical, Spherical, and optional UV projections.
- **Procedural-First Catalog (42+ Presets):** Infinite-resolution textures across 6 categories (*Fabrics*, *Wood & Organic*, *Industrial & Grip*, *Stone & Concrete*, *Geometric*, *Fuzzy & Noise*), plus 8/16/32-bit external heightmap import and community **Texture Packs** ([`schemas/texture-pack.schema.json`](schemas/texture-pack.schema.json)).
- **Dual-Mode & Auto-Prep:** Switch instantaneously between 60 FPS *Shader/Bump Preview*, *Viewport Geometry*, and *Print Resolution* with built-in *Subdivide*, *Voxel Remesh* (for messy CAD/STL meshes), and *Localized Mask Subdivision*.
- **Native 3D Print Protections:** Real-time Geometry Nodes masks for Build Plate Z margin, Overhang angle cutoff, and Sharp Edges/holes, alongside Weight Paint (*Quick Mask Brush*), Face Sets, Material Slots, and 3D Object Proximity.
- **Asset Browser & i18n:** Drag-and-Drop Asset Browser library and native `bpy.app.translations` support (English default + Portuguese `pt_BR`).
- **Printer Profiles & Direct Export:** Presets for *FDM Standard (0.4 mm)*, *FDM Fine (0.2 mm)*, and *Resin SLA/MSLA*, `bmesh` Manifold check, optional Decimate, and direct export to **STL (binary)**, **OBJ**, and **3MF**.

---

## Project Documentation & Agent Guidance

| Document | Purpose |
| :--- | :--- |
| [`docs/PRD.md`](docs/PRD.md) | Complete Product Requirements Document (in Portuguese), functional/non-functional specs, architecture, wireframes, and roadmap |
| [`AGENTS.md`](AGENTS.md) | Engineering rules, technical invariants, milestone plan (M0–M6), verification gates, and release checklist |
| [`.agents/skills/`](.agents/skills/) | Modular agent runbooks for Geometry Nodes, Texture Packs, 3D Print Export, Blender UI, and Release CI/CD |
| [`schemas/texture-pack.schema.json`](schemas/texture-pack.schema.json) | Official JSON Schema (Draft 2020-12) for community Texture Packs |
| [`CHANGELOG.md`](CHANGELOG.md) | Keep a Changelog history used directly by automated release publishing |

---

## CI/CD & Automated Releases

- **Continuous Integration ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)):** Validates JSON schemas, `scripts/extract_changelog.py`, `ruff` lint/format, `blender --command extension validate`, headless Blender 4.2 LTS tests, and produces test `.zip` artifacts.
- **Automated Releases ([`.github/workflows/release.yml`](.github/workflows/release.yml)):** Triggered by pushing a SemVer tag (`vX.Y.Z`):
  1. Verifies tag `vX.Y.Z` matches `surfaceforge/blender_manifest.toml` via [`scripts/extract_changelog.py`](scripts/extract_changelog.py).
  2. Extracts release notes from [`CHANGELOG.md`](CHANGELOG.md).
  3. Runs Blender 4.2 LTS `extension validate` and headless test suite.
  4. Builds the distributable `.zip` with `blender --command extension build` and generates `SHA256SUMS.txt`.
  5. Publishes the GitHub Release (automatically flagging `-alpha`, `-beta`, or `-rc` tags as pre-releases).

---

## Contributing & License

Contributions are welcome! Please read [`AGENTS.md`](AGENTS.md) and [`docs/PRD.md`](docs/PRD.md) before submitting Pull Requests.

- Code: **GNU GPLv3 or later** (`GPL-3.0-or-later`)
- Presets & Assets: **CC0 1.0 Universal** (`CC0-1.0`) — see [`LICENSE`](LICENSE).
