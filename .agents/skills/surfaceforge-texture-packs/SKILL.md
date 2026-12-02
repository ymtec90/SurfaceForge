---
name: surfaceforge-texture-packs
description: >-
  Use when authoring, validating, or loading SurfaceForge's 42+ built-in procedural
  texture presets, external 8/16/32-bit heightmaps, CC0 thumbnails, Asset Browser
  entries, or community Texture Packs validated against schemas/texture-pack.schema.json.
---

# SurfaceForge Texture Catalog & Community Packs

## Purpose

Manage the **Procedural-First** texture library (`RF-012` to `RF-015`, `Section 4.1`, `Section 7.2`) and ensure every built-in preset and community Texture Pack is lightweight, resolution-independent, properly licensed (`CC0-1.0` / `CC-BY-4.0` / `GPL-3.0-or-later`), and schema-valid.

## Built-In Procedural Catalog Targets (v1.0 Minimum: 42 Presets)

Maintain balanced coverage across all 6 required categories:
1. `Fabrics` (min 8): Plain Linen Weave, Denim Twill, Canvas Coarse, Knit Sweater, Carbon Fiber Weave, Burlap/Jute, Microfiber Felt, Quilted Diamond.
2. `Wood & Organic` (min 8): Wood Grain Fine, Rough Bark, Driftwood, Pebbled Leather, Reptile/Dragon Scales, Coral/Reaction-Diffusion, Organic Cell/Voronoi Skin, Hammered Bone.
3. `Industrial & Grip` (min 8): Diamond Knurling, Straight Knurling, Hexagon Grip, Micro-Dimples, Brushed Metal, Cast Iron/Sandcast, Tread Plate/Checker, Ribbed Grip.
4. `Stone & Concrete` (min 7): Raw Concrete, Chipped Plaster/Stucco, Sandstone, Slate/Layered Rock, Cobblestone/Cracked, Pumice/Porous, Travertine.
5. `Geometric` (min 6): Voronoi Crackle, Hexagonal Honeycomb, Concentric Ripples, Wave Fluting, Square Grid Emboss, Triangular Tessellation.
6. `Fuzzy & Noise` (min 5): Classic Fuzzy Skin (Controlled), Directional Fuzzy, Micro-Stipple (Resin), Paper/Matte Grain, Perlin Eroded Noise.

## Authoring Rules

1. **Unified Declarative Spec:**
   - Every procedural preset exposes 2–6 semantic parameters (e.g., `density`, `stretch`, `randomness`, `angle_deg`, `seed`) and compiles identically for both Geometry Nodes and Shader Preview bump.
   - Default `default_depth_mm` and `default_scale_mm` must produce crisp, printable relief without sharp 1-pixel spikes.
2. **External Heightmap Loader (`RF-013`):**
   - Support PNG, TIFF, EXR, TGA, and JPG (8/16/32-bit).
   - Provide optional pre-displacement smoothing/blur and value normalization (`[0..1]`) to eliminate 8-bit stair-stepping artifacts on curved prints.
3. **Community Texture Packs (`RF-014`):**
   - Every external or bundled pack must include a `pack.json` conforming strictly to [`schemas/texture-pack.schema.json`](../../../schemas/texture-pack.schema.json).
   - Thumbnails should be `256x256` PNGs (compressed cleanly) to keep extension size well under `15 MB`.
   - Never bundle unlicensed third-party textures; verify explicit `CC0-1.0` or compatible open license metadata in `pack.json`.

## Validation Steps

1. Validate JSON syntax and schema compliance:
   ```bash
   python3 -m json.tool schemas/texture-pack.schema.json > /dev/null
   ```
   When `jsonschema` is available or via the test runner, validate every `pack.json` against `schemas/texture-pack.schema.json`.
2. Run headless preset build & thumbnail checks:
   ```bash
   blender --background --factory-startup --python tests/run_tests.py -- --suite textures
   ```
3. Verify total built-in extension package size remains `< 15 MB` (`RNF-007`).
