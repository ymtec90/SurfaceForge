# SPDX-License-Identifier: GPL-3.0-or-later
"""SurfaceForge — Non-destructive 3D print surface textures Blender Extension."""

from __future__ import annotations

from typing import Any

import bpy
from bpy.app.handlers import persistent

from . import core, i18n, masks, nodes, printing, textures, ui
from .core.properties import set_sync_callback
from .core.versioning import migrate_object_if_needed
from .nodes.master import sync_surfaceforge_node_tree
from .textures.catalog import clear_external_presets
from .textures.pack_loader import discover_and_load_packs

_IS_REGISTERED = False

__all__ = [
    "core",
    "i18n",
    "masks",
    "nodes",
    "printing",
    "register",
    "textures",
    "ui",
    "unregister",
]


@persistent
def _on_load_post(_dummy: Any) -> None:
    """Migrate outdated SurfaceForge node groups automatically when loading saved .blend files."""
    scene = getattr(bpy.context, "scene", None)
    for obj in list(bpy.data.objects):
        if getattr(obj, "type", None) == "MESH":
            migrate_object_if_needed(obj, scene=scene, rebuild_fn=sync_surfaceforge_node_tree)


def _load_configured_packs() -> None:
    """Load any community Texture Packs listed in Add-on Preferences."""
    pkg_root = (__package__ or "surfaceforge").split(".")[0]
    prefs_map = getattr(getattr(bpy.context, "preferences", None), "addons", None)
    if prefs_map is None:
        return
    addon_entry = prefs_map.get(pkg_root)
    if addon_entry is None or not hasattr(addon_entry, "preferences"):
        return
    raw_dirs = getattr(addon_entry.preferences, "extra_pack_directories", "")
    dirs = [d.strip() for d in raw_dirs.split(";") if d.strip()]
    if dirs:
        discover_and_load_packs(dirs)


def register() -> None:
    """Register all SurfaceForge property groups, operators, panels, and translations."""
    global _IS_REGISTERED
    if _IS_REGISTERED:
        unregister()

    core.properties.register()
    set_sync_callback(sync_surfaceforge_node_tree)
    _load_configured_packs()

    masks.operators.register()
    printing.export_pipeline.register()
    ui.previews.register()
    ui.operators.register()
    ui.panels.register()
    ui.asset_browser.register()
    i18n.translations.register()

    if _on_load_post not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load_post)

    _IS_REGISTERED = True


def unregister() -> None:
    """Unregister all SurfaceForge classes, previews, handlers, and translations."""
    global _IS_REGISTERED
    if _on_load_post in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load_post)

    set_sync_callback(None)
    clear_external_presets()

    i18n.translations.unregister()
    ui.asset_browser.unregister()
    ui.panels.unregister()
    ui.operators.unregister()
    ui.previews.unregister()
    printing.export_pipeline.unregister()
    masks.operators.unregister()
    core.properties.unregister()

    _IS_REGISTERED = False


__all__ = [
    "core",
    "i18n",
    "masks",
    "nodes",
    "printing",
    "register",
    "textures",
    "ui",
    "unregister",
]


if __name__ == "__main__":
    register()
