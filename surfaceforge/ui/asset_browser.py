# SPDX-License-Identifier: GPL-3.0-or-later
"""Asset Browser library registration and 3D Viewport drag-and-drop FileHandler."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import bpy
from bpy.props import StringProperty

from ..core.properties import suspend_property_updates
from ..nodes.master import refresh_topology_diagnostics, sync_surfaceforge_node_tree
from ..textures.catalog import get_preset
from ..textures.heightmap import is_supported_heightmap, load_heightmap_image
from ..textures.pack_loader import load_texture_pack
from .operators import apply_preset_to_layer
from .previews import reload_previews

ASSET_LIBRARY_NAME = "SurfaceForge Library"


def ensure_asset_library_registered(context: Any = None) -> bool:
    """Register ``surfaceforge/assets`` as a Blender Asset Library when running interactively."""
    try:
        prefs = context.preferences if context else bpy.context.preferences
        libs = prefs.filepaths.asset_libraries
    except AttributeError:
        return False

    assets_dir = str((Path(__file__).resolve().parent.parent / "assets").resolve())
    for lib in libs:
        if lib.name == ASSET_LIBRARY_NAME or Path(lib.path).resolve() == Path(assets_dir):
            lib.path = assets_dir
            return True

    new_lib = libs.new(name=ASSET_LIBRARY_NAME, directory=assets_dir)
    return new_lib is not None


class SURFACEFORGE_OT_apply_preset_drop(bpy.types.Operator):
    """Apply or append a SurfaceForge preset dropped onto a target mesh object"""

    bl_idname = "surfaceforge.apply_preset_drop"
    bl_label = "Drop SurfaceForge Preset"
    bl_options = {"REGISTER", "UNDO"}

    preset_id: StringProperty(name="Preset ID", default="diamond_knurling")
    target_object: StringProperty(name="Target Object", default="")

    def execute(self, context: Any) -> set[str]:
        obj = (
            bpy.data.objects.get(self.target_object)
            if self.target_object
            else getattr(context, "object", None)
        )
        if obj is None or obj.type != "MESH":
            self.report({"WARNING"}, "Drop onto a Mesh object.")
            return {"CANCELLED"}

        preset = get_preset(self.preset_id)
        if preset is None:
            self.report({"ERROR"}, f"Unknown preset '{self.preset_id}'")
            return {"CANCELLED"}

        sf = obj.surfaceforge
        with suspend_property_updates():
            sf.enabled = True
            layer = sf.layers.add()
            apply_preset_to_layer(layer, preset.id, sf.printer_profile)
            sf.active_layer_index = len(sf.layers) - 1
            if len(sf.layers) > 1:
                layer.blend_mode = "ADD"

        refresh_topology_diagnostics(obj, context.scene)
        sync_surfaceforge_node_tree(obj, context.scene)
        self.report({"INFO"}, f"Added SurfaceForge layer '{preset.name}' to {obj.name}")
        return {"FINISHED"}


class SURFACEFORGE_OT_drop_texture(bpy.types.Operator):
    """Handle dropping a heightmap image or Texture Pack JSON onto the 3D Viewport"""

    bl_idname = "surfaceforge.drop_texture"
    bl_label = "Drop Heightmap or Texture Pack"
    bl_options = {"REGISTER", "UNDO"}

    filepath: StringProperty(subtype="FILE_PATH", options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context: Any) -> bool:
        obj = getattr(context, "object", None)
        return obj is not None and obj.type == "MESH"

    def execute(self, context: Any) -> set[str]:
        path = Path(self.filepath)
        obj = context.object
        sf = obj.surfaceforge

        if path.suffix.lower() == ".json":
            presets, errors = load_texture_pack(path.parent)
            if errors:
                self.report({"ERROR"}, "; ".join(errors[:3]))
                return {"CANCELLED"}
            from ..textures.catalog import register_external_presets

            register_external_presets(presets)
            reload_previews()
            if presets:
                with suspend_property_updates():
                    sf.enabled = True
                    layer = sf.layers.add()
                    apply_preset_to_layer(layer, presets[0].id, sf.printer_profile)
                    sf.active_layer_index = len(sf.layers) - 1
                sync_surfaceforge_node_tree(obj, context.scene)
            self.report({"INFO"}, f"Loaded pack with {len(presets)} texture(s)")
            return {"FINISHED"}

        if is_supported_heightmap(path):
            image = load_heightmap_image(str(path))
            with suspend_property_updates():
                sf.enabled = True
                layer = sf.layers.add()
                layer.name = image.name
                layer.source_type = "HEIGHTMAP"
                layer.heightmap_image = image
                layer.heightmap_path = str(path)
                layer.projection = "TRIPLANAR"
                layer.scale_mm = 10.0
                sf.active_layer_index = len(sf.layers) - 1
            sync_surfaceforge_node_tree(obj, context.scene)
            self.report({"INFO"}, f"Applied heightmap '{image.name}' to {obj.name}")
            return {"FINISHED"}

        return {"CANCELLED"}


class SURFACEFORGE_FH_drop_texture(bpy.types.FileHandler):
    """Drag-and-Drop FileHandler for heightmaps and Texture Packs in the 3D Viewport."""

    bl_idname = "SURFACEFORGE_FH_drop_texture"
    bl_label = "SurfaceForge Heightmap / Pack"
    bl_import_operator = "surfaceforge.drop_texture"
    bl_file_extensions = ".png;.tif;.tiff;.exr;.tga;.jpg;.jpeg;.json"

    @classmethod
    def poll_drop(cls, context: Any) -> bool:
        area = getattr(context, "area", None)
        obj = getattr(context, "object", None)
        return (
            area is not None and area.type == "VIEW_3D" and obj is not None and obj.type == "MESH"
        )


_CLASSES = (
    SURFACEFORGE_OT_apply_preset_drop,
    SURFACEFORGE_OT_drop_texture,
    SURFACEFORGE_FH_drop_texture,
)


def register() -> None:
    """Register Asset Browser operators and FileHandler."""
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    if not bpy.app.background:
        ensure_asset_library_registered()


def unregister() -> None:
    """Unregister Asset Browser operators and FileHandler."""
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
