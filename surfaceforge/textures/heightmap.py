# SPDX-License-Identifier: GPL-3.0-or-later
"""External 8/16/32-bit heightmap image loader and Geometry/Shader sampler."""

from __future__ import annotations

import contextlib
from pathlib import Path
from typing import Any

import bpy

from ..core.compat import configure_map_range_node

SUPPORTED_HEIGHTMAP_EXTENSIONS = (".png", ".tif", ".tiff", ".exr", ".tga", ".jpg", ".jpeg")


def is_supported_heightmap(filepath: str | Path) -> bool:
    """Return True if ``filepath`` has a supported heightmap image extension."""
    return Path(filepath).suffix.lower() in SUPPORTED_HEIGHTMAP_EXTENSIONS


def load_heightmap_image(filepath: str) -> Any:
    """Load an external heightmap image cleanly as Non-Color data."""
    path = Path(filepath).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Heightmap file not found: {path}")
    if not is_supported_heightmap(path):
        raise ValueError(f"Unsupported heightmap extension '{path.suffix}'")

    image = bpy.data.images.load(str(path), check_existing=True)
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        image.colorspace_settings.name = "Non-Color"
    return image


def compute_image_min_max(image: Any) -> tuple[float, float]:
    """Compute approximate min/max luminance of ``image`` for ``[0..1]`` normalization."""
    if image is None or not hasattr(image, "pixels") or len(image.pixels) == 0:
        return (0.0, 1.0)
    # Sample every Nth pixel to keep large 4K/8K maps fast
    total_floats = len(image.pixels)
    channels = max(int(getattr(image, "channels", 4)), 1)
    total_pixels = total_floats // channels
    step = max(1, total_pixels // 4096) * channels
    pixels = image.pixels
    lo = 1.0
    hi = 0.0
    for idx in range(0, total_floats, step):
        val = float(pixels[idx])
        if val < lo:
            lo = val
        if val > hi:
            hi = val
    if hi - lo < 1e-5:
        return (0.0, 1.0)
    return (lo, hi)


def build_heightmap_sampler(
    node_tree: Any,
    vector_socket: Any,
    image: Any,
    normalize: bool = True,
) -> Any:
    """Build a heightmap sampler compatible with both ``GeometryNodeTree`` and ``ShaderNodeTree``."""
    is_geo = node_tree.bl_idname == "GeometryNodeTree"
    if is_geo:
        tex_node = node_tree.nodes.new("GeometryNodeImageTexture")
        tex_node.interpolation = "Cubic" if hasattr(tex_node, "interpolation") else "Linear"
        tex_node.extension = "REPEAT"
        if image is not None:
            tex_node.inputs["Image"].default_value = image
        node_tree.links.new(vector_socket, tex_node.inputs["Vector"])
        color_out = tex_node.outputs["Color"]
    else:
        tex_node = node_tree.nodes.new("ShaderNodeTexImage")
        tex_node.interpolation = "Cubic"
        tex_node.extension = "REPEAT"
        if image is not None:
            tex_node.image = image
        node_tree.links.new(vector_socket, tex_node.inputs["Vector"])
        color_out = tex_node.outputs["Color"]

    # Extract scalar intensity (red channel / luminance average via SeparateXYZ or RGB->BW)
    sep = node_tree.nodes.new("ShaderNodeSeparateXYZ")
    node_tree.links.new(color_out, sep.inputs["Vector"])
    height_out = sep.outputs["X"]

    if normalize and image is not None:
        lo, hi = compute_image_min_max(image)
        if lo > 0.01 or hi < 0.99:
            mr = node_tree.nodes.new("ShaderNodeMapRange")
            v_sock, fm_sock, fx_sock, tm_sock, tx_sock, res = configure_map_range_node(
                mr, data_type="FLOAT", interpolation_type="LINEAR", clamp=True
            )
            node_tree.links.new(height_out, v_sock)
            fm_sock.default_value = lo
            fx_sock.default_value = hi
            tm_sock.default_value = 0.0
            tx_sock.default_value = 1.0
            return res

    return height_out
