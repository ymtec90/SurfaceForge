# SPDX-License-Identifier: GPL-3.0-or-later
"""Node-group schema versioning and non-destructive scene migration."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

CURRENT_NODE_VERSION = 1
NODE_VERSION_PROP = "sf_node_version"
SURFACEFORGE_MODIFIER_NAME = "SurfaceForge"


def tag_node_group(node_group: Any, version: int = CURRENT_NODE_VERSION) -> None:
    """Store ``sf_node_version`` on a Geometry Nodes group."""
    if node_group is not None:
        node_group[NODE_VERSION_PROP] = int(version)


def get_node_group_version(node_group: Any) -> int:
    """Return stored ``sf_node_version`` or ``0`` if untagged."""
    if node_group is None:
        return 0
    try:
        return int(node_group.get(NODE_VERSION_PROP, 0))
    except (TypeError, ValueError):
        return 0


def needs_migration(node_group: Any) -> bool:
    """Return True if ``node_group`` version is older than ``CURRENT_NODE_VERSION``."""
    return get_node_group_version(node_group) < CURRENT_NODE_VERSION


def migrate_object_if_needed(
    obj: Any,
    scene: Any = None,
    rebuild_fn: Callable[[Any, Any], Any] | None = None,
) -> bool:
    """Upgrade an object's SurfaceForge modifier node tree if outdated, preserving all settings."""
    if obj is None or getattr(obj, "type", None) != "MESH":
        return False
    sf = getattr(obj, "surfaceforge", None)
    if sf is None or not sf.enabled:
        return False

    mod = obj.modifiers.get(SURFACEFORGE_MODIFIER_NAME)
    if mod is None or getattr(mod, "type", None) != "NODES":
        if rebuild_fn is not None:
            rebuild_fn(obj, scene)
            return True
        return False

    ng = getattr(mod, "node_group", None)
    if ng is None or needs_migration(ng):
        if rebuild_fn is not None:
            rebuild_fn(obj, scene)
        elif ng is not None:
            tag_node_group(ng, CURRENT_NODE_VERSION)
        return True
    return False
