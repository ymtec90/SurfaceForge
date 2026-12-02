# SPDX-License-Identifier: GPL-3.0-or-later
"""Thumbnail preview management using ``bpy.utils.previews`` with leak-free cleanup."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy.utils.previews

from ..core.properties import set_gallery_items_callback
from ..textures.catalog import get_presets_by_category

preview_collections: dict[str, Any] = {}
_ENUM_ITEMS_CACHE: list[tuple[str, str, str, int, int]] = []


def _assets_thumbnails_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "assets" / "thumbnails"


def ensure_preview_collection() -> Any:
    """Create or return the main SurfaceForge ``ImagePreviewCollection``."""
    pcoll = preview_collections.get("main")
    if pcoll is None:
        pcoll = bpy.utils.previews.new()
        preview_collections["main"] = pcoll
    return pcoll


def load_preset_icon_id(preset_id: str, explicit_thumb_path: str = "") -> int:
    """Load and cache the thumbnail icon ID for ``preset_id``, returning ``0`` if missing."""
    pcoll = ensure_preview_collection()
    if preset_id in pcoll:
        return int(pcoll[preset_id].icon_id)

    thumb_path = (
        Path(explicit_thumb_path)
        if explicit_thumb_path
        else (_assets_thumbnails_dir() / f"{preset_id}.png")
    )
    if thumb_path.is_file():
        try:
            preview = pcoll.load(preset_id, str(thumb_path), "IMAGE")
            return int(preview.icon_id)
        except Exception:
            return 0
    return 0


def reload_previews() -> None:
    """Clear and reinitialize cached preview icons."""
    clear_previews()
    ensure_preview_collection()


def clear_previews() -> None:
    """Free all ``bpy.utils.previews`` collections to avoid Blender memory leaks."""
    for pcoll in preview_collections.values():
        bpy.utils.previews.remove(pcoll)
    preview_collections.clear()
    _ENUM_ITEMS_CACHE.clear()


def get_thumbnail_items(self: Any, context: Any) -> list[tuple[str, str, str, int, int]]:
    """Build dynamic EnumProperty items for the filtered SurfaceForge texture gallery."""
    category = getattr(self, "gallery_category", "ALL") if self is not None else "ALL"
    search = getattr(self, "gallery_search", "") if self is not None else ""
    presets = get_presets_by_category(category=category, search=search)

    items: list[tuple[str, str, str, int, int]] = []
    for idx, preset in enumerate(presets):
        icon_id = load_preset_icon_id(preset.id, preset.thumbnail)
        items.append((preset.id, preset.name, preset.description, icon_id, idx))

    if not items:
        items.append(("__none__", "No Matching Textures", "Clear search or category filter", 0, 0))

    # Keep a module-level reference so Blender's C layer never reads freed strings
    _ENUM_ITEMS_CACHE.clear()
    _ENUM_ITEMS_CACHE.extend(items)
    return _ENUM_ITEMS_CACHE


def register() -> None:
    """Initialize preview collection and hook dynamic gallery callback."""
    ensure_preview_collection()
    set_gallery_items_callback(get_thumbnail_items)


def unregister() -> None:
    """Unhook gallery callback and remove all preview collections."""
    set_gallery_items_callback(None)
    clear_previews()
