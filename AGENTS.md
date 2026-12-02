# SurfaceForge — Engineering Guide (`AGENTS.md`)

> Authoritative instructions for AI coding agents and contributors working in this repository.
> Full product specification: [`docs/PRD.md`](docs/PRD.md) (PT-BR).

## 1. Mission & Product Identity

**SurfaceForge** is a professional **open-source Blender Extension** targeting **Blender 4.2 LTS+** (4.2 LTS, 4.5 LTS, and 5.x). It achieves full functional parity with *Surface Lab - 3D Print Textures* (non-destructive displacement without UVs, layer stack, Asset Browser drag-and-drop, external heightmaps) and surpasses it with native **additive manufacturing intelligence**:
- Real-time **3D Print Protections** (Build Plate Z margin, Overhang angle guard, Sharp Edge / tolerance guard).
- **Auto-Prep** topology pipeline (*Subdivide*, *Voxel Remesh*, *Localized Mask Subdivision*).
- **Dual-Mode Preview** (*Shader Preview* ↔ *Viewport Geometry* ↔ *Print Resolution*).
- **Physical Printer Profiles** (FDM 0.4 mm, FDM Fine 0.2 mm, Resin SLA/MSLA), `bmesh` **Manifold Validation**, and direct export to **STL (binary), OBJ, and pure-Python 3MF**.

**Licensing:**
- All Python source code: `GNU GPL-3.0-or-later` (`SPDX:GPL-3.0-or-later`).
- All built-in procedural presets, thumbnails, fixtures, and bundled assets: `CC0-1.0`.
- Never add proprietary assets, obfuscated blobs, or non-GPL-compatible dependencies.

---

## 2. Repository Layout & Module Boundaries

```text
.
├── docs/PRD.md                    # Complete Product Requirements Document
├── schemas/texture-pack.schema.json  # JSON Schema for community Texture Packs
├── scripts/extract_changelog.py   # SemVer/manifest parity gate & changelog extractor
├── .agents/skills/*/SKILL.md      # Specialized task runbooks (progressive disclosure)
├── .github/workflows/             # ci.yml (PR/main) & release.yml (tag vX.Y.Z)
├── surfaceforge/                  # Blender Extension root (contains blender_manifest.toml)
│   ├── core/                      # Units (mm), compat (4.2/4.5/5.x), node versioning, state
│   ├── nodes/                     # Programmatic Geometry Nodes builders + Shader Preview sync
│   ├── textures/                  # 42+ procedural presets + heightmap & Texture Pack loader
│   ├── masks/                     # Manual masks + real-time 3D Print protection masks
│   ├── printing/                  # Printer profiles, bmesh manifold validator, STL/OBJ/3MF export
│   ├── ui/                        # N-Panel, UIList, previews, 3D Gizmo Empty, Asset Browser
│   ├── i18n/                      # bpy.app.translations (EN default + PT-BR)
│   └── assets/                    # CC0 thumbnails & Asset Browser catalog
└── tests/                         # Headless tests (blender --background --python tests/run_tests.py)
```

**Dependency rules:**
- `core/` must never import `ui/` or `printing/`.
- `nodes/` and `textures/` must remain headless-safe (no `bpy.context.area` assumptions).
- `printing/` operates on evaluated/copied `bmesh` data and must never mutate the user's original parametric object.

---

## 3. Non-Negotiable Technical Invariants

1. **Physical Millimeter Precision (`RNF-004`):**
   - Every `Depth`, `Scale`, `Voxel Size`, `Target Edge Length`, and `Margin` exposed in UI operates in **real millimeters**.
   - Always normalize through `core/units.py` using `scene.unit_settings.scale_length` and compensate/warn for unapplied non-uniform `obj.scale != (1, 1, 1)`.
2. **Non-Destructive Guarantee (`RF-001`, `RF-040`):**
   - Base mesh vertices, UVs, and materials must remain untouched when disabling SurfaceForge, switching Dual-Mode states, or exporting STL/OBJ/3MF.
   - Any temporary `Shader Preview` bump overlay must restore the user's exact original material links when leaving `Shader Preview`.
3. **Programmatic Geometry Nodes (`Section 6.3`):**
   - Never commit binary `.blend` node-group templates for core modifiers. Build and update node trees deterministically in Python (`surfaceforge/nodes/`).
   - Tag every generated node group with `sf_node_version` and provide non-destructive migration when upgrading saved `.blend` scenes.
4. **Vertex Budget Safety (`RF-022`, `RNF-003`):**
   - Estimate surface area and vertex count before executing `Print Resolution` or `Voxel Remesh`. Require explicit confirmation above `2,500,000` vertices (configurable).
5. **Blender Extensions Compliance (`RNF-008`):**
   - Zero unsolicited network calls, zero runtime `pip install`, zero compiled native binaries.
   - Prefix all `PropertyGroup`, `Operator`, `Panel`, `UIList`, and `NodeGroup` identifiers with `SURFACEFORGE_` / `surfaceforge.` / `SF_`.
6. **Pure-Python 3MF Exporter (`Section 9`):**
   - Implement `.3mf` export using Python stdlib (`zipfile` + `xml.etree.ElementTree`, *3MF Core Spec 1.2.3*, unit `millimeter`). Do not depend on third-party 3MF add-ons.
7. **Blender Multi-Version Compatibility (`RNF-005`):**
   - Minimum supported version is **Blender 4.2.0**. Route version-sensitive Geometry Nodes sockets or export operators through `surfaceforge/core/compat.py`.
8. **i18n Discipline (`RF-035`):**
   - All UI labels, tooltips, and operator reports are written in **English** in source code and registered in `surfaceforge/i18n/pt_BR.py` via `bpy.app.translations`.

---

## 4. Phased Implementation Roadmap

Follow this milestone order when building `surfaceforge/`:

- **M0 — Extension Skeleton & Core (`surfaceforge/`, `tests/`):**
  `blender_manifest.toml`, `core/units.py`, `core/compat.py`, `core/versioning.py`, headless test runner (`tests/run_tests.py`), initial CI green with `extension validate`.
- **M1 — Geometry Nodes Engine & Dual-Mode:**
  `SF_Master_SurfaceForge_v1`, Triplanar / Procedural 3D / Cylindrical / Spherical / UV projections, Layer Stack blending (`Add`, `Subtract`, `Mix`, `Multiply`, `Min`, `Max`, `Overlay`), Auto-Prep (`Subdivide`, `Voxel Remesh`, `Localized Mask Subdiv`), and `Shader Preview` bump sync.
- **M2 — Procedural Catalog (42+ Presets) & Texture Packs:**
  Implement all 6 texture categories (8 Fabrics, 8 Wood & Organic, 8 Industrial & Grip, 7 Stone & Concrete, 6 Geometric, 5 Fuzzy & Noise), 8/16/32-bit heightmap importer, CC0 thumbnail generator, and `schemas/texture-pack.schema.json` loader.
- **M3 — Masking & 3D Print Intelligence (v1.0):**
  Manual masks (Vertex Group + 1-click Quick Weight Paint Brush, Face Sets, Material Slots, 3D Object Proximity) + real-time Geometry Nodes guards (Base Z, Overhang angle, Sharp Edge/Crease) + Boolean mask combiner + `Preview Mask` toggle.
- **M4 — UX/UI, Gizmos & Asset Browser:**
  Complete N-Panel (`SurfaceForge`), thumbnail gallery (`bpy.utils.previews`), `UIList` Layer Stack, 3D Transform Empty/Gizmo, Asset Browser Drag-and-Drop operator, and `PT-BR` translations.
- **M5 — Printer Profiles, Manifold Validator & Export:**
  `FDM_STANDARD`, `FDM_FINE`, `RESIN_SLA`, `CUSTOM` profiles, `bmesh` manifold checker & lightweight auto-repair, optional Decimate, binary STL / OBJ / pure-Python 3MF export.
- **M6 — v1.1 Post-MVP Enhancements:**
  Raycast Thin-Wall Protection (`RF-030`), Printability Heatmap (`RF-031`), Curvature/Mask-aware adaptive decimation (`RF-043`), and direct Slicer CLI launch (`RF-044`).

---

## 5. Quality Gates & Local Verification

Run these checks before opening a PR or tagging a release:

```bash
# 1. Lint & formatting (when Python sources exist under surfaceforge/ or tests/)
ruff check surfaceforge tests scripts
ruff format --check surfaceforge tests scripts

# 2. Validate JSON Schemas and Texture Packs
python3 -m json.tool schemas/texture-pack.schema.json > /dev/null

# 3. Validate Blender Extension manifest & packaging rules (Blender 4.2 LTS+)
blender --command extension validate ./surfaceforge

# 4. Run headless Blender test suite
blender --background --factory-startup --python tests/run_tests.py

# 5. Test local extension build
blender --command extension build --source-dir ./surfaceforge --output-dir ./dist
```

---

## 6. CI/CD & Automated Release Protocol

The repository uses two GitHub Actions workflows:
- [`.github/workflows/ci.yml`](.github/workflows/ci.yml): runs on `push` to `main`, `pull_request`, and `workflow_dispatch`. Validates JSON files, `scripts/extract_changelog.py`, `ruff` (when code exists), headless Blender 4.2 LTS tests, and `blender --command extension validate` + test `.zip` build.
- [`.github/workflows/release.yml`](.github/workflows/release.yml): runs on `push` of SemVer tags `v*.*.*` (or manual `workflow_dispatch` with `dry_run` option).

### Mandatory Release Checklist (Never Skip Steps)
1. **Verify clean branch & green CI** on `main`.
2. **Bump version** in `surfaceforge/blender_manifest.toml` to `X.Y.Z` (matching SemVer).
3. **Update `CHANGELOG.md`**: move items from `## [Unreleased]` into `## [X.Y.Z] - YYYY-MM-DD` following *Keep a Changelog*.
4. **Run local parity & changelog extraction gate:**
   ```bash
   python3 scripts/extract_changelog.py \
     --tag vX.Y.Z \
     --manifest surfaceforge/blender_manifest.toml \
     --require-manifest \
     --changelog CHANGELOG.md \
     --output /tmp/RELEASE_NOTES.md
   ```
5. **Run full Blender validation & headless tests** (`extension validate`, `tests/run_tests.py`, `extension build`).
6. **Commit & tag:**
   ```bash
   git add surfaceforge/blender_manifest.toml CHANGELOG.md
   git commit -m "chore(release): prepare vX.Y.Z"
   git tag -a vX.Y.Z -m "Release vX.Y.Z"
   git push origin main --tags
   ```
7. **Verify GitHub Release:** confirm `.github/workflows/release.yml` finishes green and attaches `surfaceforge-X.Y.Z.zip` + `SHA256SUMS.txt` (pre-releases `-alpha`/`-beta`/`-rc` are marked automatically).

---

## 7. Workspace Skills Index

Load the relevant skill under `.agents/skills/` before working in that subsystem:

| Skill | Path | Activate When Working On |
| :--- | :--- | :--- |
| `surfaceforge-geometry-nodes` | [`.agents/skills/surfaceforge-geometry-nodes/SKILL.md`](.agents/skills/surfaceforge-geometry-nodes/SKILL.md) | Geometry Nodes builders, version migration, projections, Auto-Prep, 3D print mask nodes, Dual-Mode shader sync |
| `surfaceforge-texture-packs` | [`.agents/skills/surfaceforge-texture-packs/SKILL.md`](.agents/skills/surfaceforge-texture-packs/SKILL.md) | 42+ procedural presets, external 8/16/32-bit heightmaps, `schemas/texture-pack.schema.json`, CC0 thumbnails |
| `surfaceforge-3d-print-export` | [`.agents/skills/surfaceforge-3d-print-export/SKILL.md`](.agents/skills/surfaceforge-3d-print-export/SKILL.md) | Printer profiles, `bmesh` manifold checks, Decimate, binary STL / OBJ / pure-Python 3MF export |
| `surfaceforge-blender-ui` | [`.agents/skills/surfaceforge-blender-ui/SKILL.md`](.agents/skills/surfaceforge-blender-ui/SKILL.md) | N-Panel layout, `UIList` Layer Stack, `bpy.utils.previews`, Quick Mask Brush, 3D Gizmo Empty, Asset Browser, i18n |
| `surfaceforge-release-ci` | [`.agents/skills/surfaceforge-release-ci/SKILL.md`](.agents/skills/surfaceforge-release-ci/SKILL.md) | `ci.yml`, `release.yml`, `scripts/extract_changelog.py`, SemVer tagging, `.zip` validation & release publishing |
