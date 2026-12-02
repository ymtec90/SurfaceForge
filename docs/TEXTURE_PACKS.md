# Community Texture Packs Guide

**SurfaceForge** supports modular community **Texture Packs** without writing any Python code. Packs can distribute procedural preset configurations or external 8/16/32-bit heightmaps under open licenses (`CC0-1.0`, `CC-BY-4.0`, or `GPL-3.0-or-later`).

Every pack is validated against [`schemas/texture-pack.schema.json`](../schemas/texture-pack.schema.json).

---

## 1. Directory Layout

A Texture Pack can be a folder or a `.zip` archive containing a root `pack.json` manifest:

```text
my-maker-pack/
├── pack.json
├── thumbnails/
│   ├── tactical_hex.png      # 256x256 PNG thumbnail
│   └── bark_scan_16bit.png
└── maps/
    └── bark_scan_16bit.tiff  # Optional 8/16/32-bit heightmap (PNG, TIFF, EXR, TGA, JPG)
```

> [!IMPORTANT]
> All relative paths inside `pack.json` (`thumbnail` and `heightmap_file`) must stay inside the pack directory. Path traversal (`..`) or absolute paths are rejected by the pack loader.

---

## 2. Annotated `pack.json` Example

```json
{
  "schema_version": "1.0.0",
  "pack_id": "maker-tactical-grips",
  "name": "Maker Tactical Grips",
  "description": "CC0 ergonomic grip textures tuned for 0.4mm FDM nozzles.",
  "version": "1.0.0",
  "author": "Your Name / Handle",
  "website": "https://github.com/your-org/maker-tactical-grips",
  "license": "CC0-1.0",
  "blender_version_min": "4.2.0",
  "textures": [
    {
      "id": "deep_diamond_grip",
      "name": "Deep Diamond Grip",
      "description": "High-traction diamond knurling for tool handles.",
      "category": "industrial_grip",
      "type": "procedural",
      "procedural_generator": "knurling_diamond",
      "default_projection": "triplanar",
      "default_depth_mm": 0.45,
      "default_scale_mm": 4.0,
      "recommended_profiles": ["FDM_STANDARD", "FDM_FINE"],
      "thumbnail": "thumbnails/tactical_hex.png",
      "tags": ["grip", "handle", "knurling"],
      "parameters": {
        "density": 1.2,
        "angle_deg": 45.0,
        "groove_width": 0.35
      }
    },
    {
      "id": "bark_scan_16bit",
      "name": "Bark Scan 16-bit",
      "description": "Seamless 16-bit organic bark heightmap.",
      "category": "wood_organic",
      "type": "heightmap",
      "heightmap_file": "maps/bark_scan_16bit.tiff",
      "bit_depth": 16,
      "default_projection": "triplanar",
      "default_depth_mm": 0.40,
      "default_scale_mm": 12.0,
      "recommended_profiles": ["FDM_STANDARD", "RESIN_SLA"],
      "thumbnail": "thumbnails/bark_scan_16bit.png",
      "tags": ["bark", "heightmap", "16bit"]
    }
  ]
}
```

---

## 3. Field Reference & Constraints

- **`pack_id`**: lowercase slug matching `^[a-z0-9][a-z0-9-]{1,48}[a-z0-9]$`.
- **`license`**: must be `"CC0-1.0"`, `"CC-BY-4.0"`, or `"GPL-3.0-or-later"`.
- **`textures[].id`**: unique within the pack, matching `^[a-z0-9][a-z0-9_]{1,62}[a-z0-9]$`.
- **`textures[].category`**: `"fabrics"`, `"wood_organic"`, `"industrial_grip"`, `"stone_concrete"`, `"geometric"`, `"fuzzy_noise"`, or `"custom"`.
- **`textures[].type`**:
  - `"procedural"` requires `procedural_generator` (e.g., `knurling_diamond`, `weave`, `twill`, `hex_cells`, `voronoi_crackle`, `coral`, `perlin_eroded`).
  - `"heightmap"` requires `heightmap_file` (`.png`, `.tif`, `.tiff`, `.exr`, `.tga`, `.jpg`, `.jpeg`).
- **`default_depth_mm`**: physical range `0.01` to `10.0` mm.
- **`default_scale_mm`**: physical repeat range `0.05` to `1000.0` mm.

---

## 4. Heightmap & Thumbnail Best Practices

- **Prefer 16-bit PNG/TIFF or 32-bit EXR** for smooth curved reliefs; 8-bit images can introduce layer stair-stepping unless *8-Bit Anti-Stairstep Blur* is enabled.
- **Seamless tiling:** ensure heightmaps tile cleanly along X and Y so Triplanar projection blends without seams.
- **Thumbnails:** use compressed `256x256` PNG images (`<= 50 KB` each) to keep packs fast to load and lightweight.

---

## 5. Loading & Validating Locally

1. **Validate JSON syntax:**
   ```bash
   python3 -m json.tool my-maker-pack/pack.json > /dev/null
   ```
2. **Validate with SurfaceForge's pack loader inside Blender:**
   ```bash
   blender --background --factory-startup --python-expr "
   import pathlib, surfaceforge
   from surfaceforge.textures.pack_loader import load_texture_pack
   presets, errors = load_texture_pack(pathlib.Path('my-maker-pack'))
   print('Loaded:', len(presets), 'Errors:', errors)
   "
   ```
3. **Install in Blender:** Open `Edit > Preferences > Get Extensions / Add-ons > SurfaceForge`, add your packs folder path under **Community Texture Pack Directories** (semicolon-separated for multiple folders), and click **Reload Texture Packs** — or simply drag and drop `pack.json` directly into the 3D Viewport!
