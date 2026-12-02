# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for the 42+ procedural presets, thumbnails, heightmaps, and Texture Pack validation."""

from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import bpy

from surfaceforge.textures.catalog import BUILTIN_PRESETS, get_preset
from surfaceforge.textures.heightmap import build_heightmap_sampler, load_heightmap_image
from surfaceforge.textures.pack_loader import load_texture_pack, validate_pack_dict
from surfaceforge.textures.procedural_builder import build_procedural_pattern
from tests.fixtures.meshes import clear_scene, write_test_grayscale_png


class TestTextures(unittest.TestCase):
    def tearDown(self) -> None:
        clear_scene()

    def test_builtin_catalog_counts_and_params(self) -> None:
        self.assertGreaterEqual(len(BUILTIN_PRESETS), 42)
        counts: dict[str, int] = {}
        for preset in BUILTIN_PRESETS:
            counts[preset.category] = counts.get(preset.category, 0) + 1
            self.assertGreaterEqual(len(preset.params), 2, f"{preset.id} has < 2 params")
            self.assertLessEqual(len(preset.params), 6, f"{preset.id} has > 6 params")

        expected_mins = {
            "fabrics": 8,
            "wood_organic": 8,
            "industrial_grip": 8,
            "stone_concrete": 7,
            "geometric": 6,
            "fuzzy_noise": 5,
        }
        for cat, minimum in expected_mins.items():
            self.assertGreaterEqual(counts.get(cat, 0), minimum, f"Category {cat} below {minimum}")

    def test_all_42_presets_build_in_geometry_and_shader_trees(self) -> None:
        for preset in BUILTIN_PRESETS:
            # GeometryNodeTree
            gnt = bpy.data.node_groups.new(f"TestGN_{preset.id}", "GeometryNodeTree")
            pos = gnt.nodes.new("GeometryNodeInputPosition")
            out_g = build_procedural_pattern(gnt, pos.outputs["Position"], preset)
            self.assertIsNotNone(out_g, f"GN failed for {preset.id}")
            self.assertGreater(len(gnt.nodes), 0)

            # ShaderNodeTree
            mat = bpy.data.materials.new(f"TestSH_{preset.id}")
            mat.use_nodes = True
            snt = mat.node_tree
            tc = snt.nodes.new("ShaderNodeTexCoord")
            out_s = build_procedural_pattern(snt, tc.outputs["Object"], preset)
            self.assertIsNotNone(out_s, f"Shader failed for {preset.id}")

    def test_builtin_pack_json_and_thumbnails_valid(self) -> None:
        assets_dir = Path(__file__).resolve().parent.parent / "surfaceforge" / "assets"
        pack_file = assets_dir / "pack.json"
        self.assertTrue(pack_file.is_file(), "surfaceforge/assets/pack.json must exist")
        data = json.loads(pack_file.read_text(encoding="utf-8"))
        errors = validate_pack_dict(data, pack_dir=assets_dir)
        self.assertEqual(errors, [], f"Builtin pack.json validation errors: {errors}")

        for preset in BUILTIN_PRESETS:
            thumb = assets_dir / "thumbnails" / f"{preset.id}.png"
            self.assertTrue(thumb.is_file(), f"Missing thumbnail: {thumb}")
            raw = thumb.read_bytes()
            self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"), f"Invalid PNG header: {thumb}")

    def test_community_pack_validation_and_zip_load(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pack_dir = Path(tmp) / "maker-pack"
            (pack_dir / "thumbnails").mkdir(parents=True)
            (pack_dir / "maps").mkdir(parents=True)
            write_test_grayscale_png(pack_dir / "thumbnails" / "grip.png", 16, 16)
            write_test_grayscale_png(pack_dir / "maps" / "grip_16.png", 32, 32)

            pack_doc = {
                "schema_version": "1.0.0",
                "pack_id": "maker-community-pack",
                "name": "Maker Community Pack",
                "version": "1.0.0",
                "author": "Community Maker",
                "license": "CC0-1.0",
                "blender_version_min": "4.2.0",
                "textures": [
                    {
                        "id": "custom_knurl_map",
                        "name": "Custom Knurl Map",
                        "category": "custom",
                        "type": "heightmap",
                        "heightmap_file": "maps/grip_16.png",
                        "bit_depth": 16,
                        "default_projection": "triplanar",
                        "default_depth_mm": 0.35,
                        "default_scale_mm": 5.0,
                        "thumbnail": "thumbnails/grip.png",
                        "tags": ["grip", "community"],
                    }
                ],
            }
            (pack_dir / "pack.json").write_text(json.dumps(pack_doc), encoding="utf-8")

            presets, errors = load_texture_pack(pack_dir)
            self.assertEqual(errors, [])
            self.assertEqual(len(presets), 1)
            self.assertEqual(presets[0].source_type, "heightmap")

            # Zip pack test
            zip_path = Path(tmp) / "maker-community-pack.zip"
            with zipfile.ZipFile(zip_path, "w") as zf:
                for file_path in pack_dir.rglob("*"):
                    if file_path.is_file():
                        zf.write(file_path, file_path.relative_to(pack_dir))
            z_presets, z_errors = load_texture_pack(zip_path)
            self.assertEqual(z_errors, [])
            self.assertEqual(len(z_presets), 1)

            # Invalid path traversal rejection
            bad_doc = dict(pack_doc)
            bad_doc["textures"] = [dict(pack_doc["textures"][0], thumbnail="../escape.png")]
            bad_errors = validate_pack_dict(bad_doc, pack_dir=pack_dir)
            self.assertGreater(len(bad_errors), 0)

    def test_external_heightmap_load_and_sampler(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            hm_path = write_test_grayscale_png(Path(tmp) / "test_height.png", 32, 32)
            img = load_heightmap_image(str(hm_path))
            self.assertEqual(img.colorspace_settings.name, "Non-Color")

            gnt = bpy.data.node_groups.new("HMTest", "GeometryNodeTree")
            pos = gnt.nodes.new("GeometryNodeInputPosition")
            out = build_heightmap_sampler(gnt, pos.outputs["Position"], img, normalize=True)
            self.assertIsNotNone(out)
            self.assertIsNotNone(get_preset("diamond_knurling"))
