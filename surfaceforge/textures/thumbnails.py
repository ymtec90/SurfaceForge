# SPDX-License-Identifier: GPL-3.0-or-later
"""Pure-Python CC0 256x256 PNG thumbnail generator, pack.json & Asset Browser catalog writer."""

from __future__ import annotations

import json
import struct
import zlib
from pathlib import Path
from typing import Any

from .catalog import BUILTIN_PRESETS, TexturePreset

try:
    import numpy as np
except ModuleNotFoundError:  # pragma: no cover - Blender always ships numpy
    np = None  # type: ignore[assignment]

CATEGORY_TITLES = {
    "fabrics": "Fabrics",
    "wood_organic": "Wood & Organic",
    "industrial_grip": "Industrial & Grip",
    "stone_concrete": "Stone & Concrete",
    "geometric": "Geometric",
    "fuzzy_noise": "Fuzzy & Noise",
}

CATEGORY_UUIDS = {
    "fabrics": "9f6b4b31-1f8e-4c6a-92a1-100000000001",
    "wood_organic": "9f6b4b31-1f8e-4c6a-92a1-100000000002",
    "industrial_grip": "9f6b4b31-1f8e-4c6a-92a1-100000000003",
    "stone_concrete": "9f6b4b31-1f8e-4c6a-92a1-100000000004",
    "geometric": "9f6b4b31-1f8e-4c6a-92a1-100000000005",
    "fuzzy_noise": "9f6b4b31-1f8e-4c6a-92a1-100000000006",
}


def _write_png_rgb(filepath: Path, rgb_uint8: Any) -> None:
    """Encode an ``(H, W, 3)`` uint8 array to an uncompressed-overhead minimal PNG."""
    height, width, _ = rgb_uint8.shape
    raw_rows = b"".join(b"\x00" + rgb_uint8[y].tobytes() for y in range(height))
    compressed = zlib.compress(raw_rows, level=9)

    def chunk(tag: bytes, payload: bytes) -> bytes:
        return (
            struct.pack(">I", len(payload))
            + tag
            + payload
            + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", compressed)
        + chunk(b"IEND", b"")
    )
    filepath.parent.mkdir(parents=True, exist_ok=True)
    filepath.write_bytes(png_bytes)


def _hash_noise_2d(x: Any, y: Any, seed: int = 0) -> Any:
    """Deterministic smooth value noise in numpy for fast preview rendering."""
    xi = np.floor(x).astype(np.int32)
    yi = np.floor(y).astype(np.int32)
    xf = x - xi
    yf = y - yi
    u = xf * xf * (3.0 - 2.0 * xf)
    v = yf * yf * (3.0 - 2.0 * yf)

    def h(ix: Any, iy: Any) -> Any:
        n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0x7FFFFFFF
        n = (n ^ (n >> 13)) * 1274126177
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0

    a = h(xi, yi)
    b = h(xi + 1, yi)
    c = h(xi, yi + 1)
    d = h(xi + 1, yi + 1)
    return (a * (1.0 - u) + b * u) * (1.0 - v) + (c * (1.0 - u) + d * u) * v


def _render_height_field(preset: TexturePreset, size: int = 256) -> Any:
    """Synthesize a clean 2D heightfield array ``[0..1]`` representing ``preset``."""
    lin = np.linspace(0.0, 1.0, size, endpoint=False)
    xx, yy = np.meshgrid(lin, lin)
    seed = sum(ord(c) for c in preset.id)
    gen = preset.generator

    if gen in {"weave", "twill", "knit", "quilted_diamond"}:
        if gen == "weave":
            s1 = np.sin(xx * 2.0 * np.pi * 10.0)
            s2 = np.sin(yy * 2.0 * np.pi * 10.0)
            h = 0.5 + 0.35 * np.maximum(s1, s2)
        elif gen == "twill":
            h = 0.5 + 0.4 * np.sin((xx + yy) * 2.0 * np.pi * 8.0) * np.cos((xx - yy) * np.pi * 8.0)
        elif gen == "knit":
            vs = np.abs(np.sin(xx * np.pi * 8.0))
            h = 0.5 + 0.4 * np.sin(yy * 2.0 * np.pi * 7.0 + vs * 2.5)
        else:
            rx = np.abs(np.mod((xx + yy) * 4.0, 1.0) - 0.5)
            ry = np.abs(np.mod((xx - yy) * 4.0, 1.0) - 0.5)
            h = np.clip(1.0 - np.maximum(rx, ry) * 1.8, 0.0, 1.0)
    elif gen in {
        "knurling_diamond",
        "knurling_straight",
        "ribbed",
        "tread_plate",
        "square_grid",
        "triangular_grid",
    }:
        if gen == "knurling_diamond":
            a = np.abs(np.sin((xx + yy) * np.pi * 10.0))
            b = np.abs(np.sin((xx - yy) * np.pi * 10.0))
            h = np.minimum(a, b)
        elif gen in {"knurling_straight", "ribbed"}:
            h = 0.5 + 0.5 * np.sin(xx * 2.0 * np.pi * 10.0)
        elif gen == "tread_plate":
            chk = (np.floor(xx * 6.0) + np.floor(yy * 6.0)) % 2
            l1 = np.abs(np.sin((xx + yy) * np.pi * 12.0))
            l2 = np.abs(np.sin((xx - yy) * np.pi * 12.0))
            h = np.where(chk > 0.5, l1, l2)
        elif gen == "square_grid":
            gx = np.abs(np.mod(xx * 6.0, 1.0) - 0.5)
            gy = np.abs(np.mod(yy * 6.0, 1.0) - 0.5)
            h = np.clip((0.5 - np.maximum(gx, gy)) * 6.0, 0.0, 1.0)
        else:
            s1 = np.abs(np.sin(xx * np.pi * 7.0))
            s2 = np.abs(np.sin((0.5 * xx + 0.866 * yy) * np.pi * 7.0))
            s3 = np.abs(np.sin((-0.5 * xx + 0.866 * yy) * np.pi * 7.0))
            h = np.minimum(np.minimum(s1, s2), s3)
    elif gen in {"hex_cells", "dimples", "micro_stipple"}:
        freq = 7.0 if gen != "micro_stipple" else 14.0
        gx = xx * freq
        gy = yy * freq + 0.5 * (np.floor(xx * freq) % 2)
        dx = np.mod(gx, 1.0) - 0.5
        dy = np.mod(gy, 1.0) - 0.5
        r = np.sqrt(dx * dx + dy * dy)
        h = np.clip(1.0 - r * 2.1, 0.0, 1.0) if gen != "dimples" else np.clip(r * 2.1, 0.0, 1.0)
    elif gen in {"concentric_ripples", "wave_fluting"}:
        if gen == "concentric_ripples":
            r = np.sqrt((xx - 0.5) ** 2 + (yy - 0.5) ** 2)
            h = 0.5 + 0.5 * np.sin(r * 2.0 * np.pi * 8.0)
        else:
            h = 0.5 + 0.5 * np.sin((xx + 0.05 * np.sin(yy * 6.28)) * 2.0 * np.pi * 6.0)
    elif gen in {"wood_grain", "bark", "driftwood", "sandstone", "travertine", "brushed"}:
        n = _hash_noise_2d(xx * 6.0, yy * 2.0, seed)
        h = 0.5 + 0.5 * np.sin((xx * 10.0 + n * 2.5) * np.pi)
    else:
        n1 = _hash_noise_2d(xx * 8.0, yy * 8.0, seed)
        n2 = _hash_noise_2d(xx * 16.0, yy * 16.0, seed + 7)
        n3 = _hash_noise_2d(xx * 32.0, yy * 32.0, seed + 13)
        h = 0.55 * n1 + 0.30 * n2 + 0.15 * n3
        if gen in {"voronoi_crackle", "cobblestone", "slate"}:
            h = np.abs(h - 0.5) * 2.0

    return np.clip(h, 0.0, 1.0)


def _shade_heightfield(h: Any, category: str) -> Any:
    """Apply clean directional studio hill-shading so 256x256 PNGs look crisp and tactile."""
    dy, dx = np.gradient(h)
    nx = -dx * 12.0
    ny = -dy * 12.0
    nz = np.ones_like(h)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz)
    lx, ly, lz = (-0.45, -0.55, 0.70)
    diffuse = np.clip((nx * lx + ny * ly + nz * lz) / norm, 0.15, 1.0)
    shade = np.clip(0.30 * h + 0.70 * diffuse, 0.0, 1.0)

    tints = {
        "fabrics": (0.86, 0.89, 0.94),
        "wood_organic": (0.92, 0.84, 0.74),
        "industrial_grip": (0.82, 0.86, 0.90),
        "stone_concrete": (0.86, 0.85, 0.83),
        "geometric": (0.80, 0.88, 0.96),
        "fuzzy_noise": (0.90, 0.90, 0.92),
    }
    tint = tints.get(category, (0.88, 0.88, 0.88))
    rgb = np.stack(
        [
            np.clip(shade * tint[0] * 255.0, 0, 255),
            np.clip(shade * tint[1] * 255.0, 0, 255),
            np.clip(shade * tint[2] * 255.0, 0, 255),
        ],
        axis=-1,
    ).astype(np.uint8)
    return rgb


def generate_all_builtin_thumbnails(output_dir: Path, size: int = 256) -> list[Path]:
    """Generate CC0 256x256 PNG thumbnails for all built-in presets."""
    if np is None:
        raise RuntimeError("numpy is required to generate built-in thumbnails.")
    created: list[Path] = []
    for preset in BUILTIN_PRESETS:
        height = _render_height_field(preset, size=size)
        rgb = _shade_heightfield(height, preset.category)
        out_path = output_dir / f"{preset.id}.png"
        _write_png_rgb(out_path, rgb)
        created.append(out_path)
    return created


def generate_builtin_pack_json(assets_dir: Path) -> Path:
    """Write ``surfaceforge/assets/pack.json`` conforming to ``schemas/texture-pack.schema.json``."""
    textures_list: list[dict[str, Any]] = []
    for preset in BUILTIN_PRESETS:
        textures_list.append(
            {
                "id": preset.id,
                "name": preset.name,
                "description": preset.description,
                "category": preset.category,
                "type": "procedural",
                "procedural_generator": preset.generator,
                "default_projection": preset.default_projection.lower(),
                "default_depth_mm": preset.default_depth_mm,
                "default_scale_mm": preset.default_scale_mm,
                "recommended_profiles": list(preset.recommended_profiles),
                "thumbnail": f"thumbnails/{preset.id}.png",
                "tags": list(preset.tags[:12]),
                "parameters": {spec.name: spec.default for spec in preset.params},
            }
        )

    pack_doc = {
        "schema_version": "1.0.0",
        "pack_id": "surfaceforge-core",
        "name": "SurfaceForge Core Procedural Library",
        "description": "42 CC0-1.0 procedural surface displacement presets for FDM and Resin 3D printing.",
        "version": "1.0.0",
        "author": "SurfaceForge Contributors",
        "website": "https://github.com/ymtec90/SurfaceForge",
        "license": "CC0-1.0",
        "blender_version_min": "4.2.0",
        "textures": textures_list,
    }
    out_file = assets_dir / "pack.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(pack_doc, indent=2) + "\n", encoding="utf-8")
    return out_file


def generate_asset_catalog_file(assets_dir: Path) -> Path:
    """Write ``blender_assets.cats.txt`` for the built-in Asset Browser library."""
    lines = [
        "# This is an Asset Catalog Definition file for SurfaceForge.",
        "VERSION 1",
        "",
    ]
    for slug, title in CATEGORY_TITLES.items():
        uid = CATEGORY_UUIDS[slug]
        lines.append(f"{uid}:SurfaceForge/{title}:{title}")
    out_file = assets_dir / "blender_assets.cats.txt"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_file
