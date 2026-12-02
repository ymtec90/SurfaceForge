# SPDX-License-Identifier: GPL-3.0-or-later
"""Blender 4.2 LTS / 4.5 LTS / 5.x compatibility adapters for nodes and exporters."""

from __future__ import annotations

from typing import Any

import bpy


def blender_version() -> tuple[int, int, int]:
    """Return the running Blender version tuple ``(major, minor, patch)``."""
    ver = bpy.app.version
    return (int(ver[0]), int(ver[1]), int(ver[2]))


def get_enabled_socket(sockets: Any, name: str) -> Any:
    """Find the first enabled socket with matching name, falling back to any match."""
    for sock in sockets:
        if sock.name == name and getattr(sock, "enabled", True):
            return sock
    for sock in sockets:
        if sock.name == name:
            return sock
    raise KeyError(f"Socket '{name}' not found in {[s.name for s in sockets]}")


def configure_mix_node(
    node: Any,
    data_type: str = "FLOAT",
    blend_type: str = "MIX",
    clamp_factor: bool = True,
    clamp_result: bool = False,
) -> tuple[Any, Any, Any, Any]:
    """Configure a ``ShaderNodeMix`` and return ``(factor, a, b, result)`` sockets."""
    node.data_type = data_type
    if hasattr(node, "blend_type"):
        node.blend_type = blend_type
    if hasattr(node, "clamp_factor"):
        node.clamp_factor = clamp_factor
    if hasattr(node, "clamp_result"):
        node.clamp_result = clamp_result
    factor = get_enabled_socket(node.inputs, "Factor")
    a_sock = get_enabled_socket(node.inputs, "A")
    b_sock = get_enabled_socket(node.inputs, "B")
    result = get_enabled_socket(node.outputs, "Result")
    return factor, a_sock, b_sock, result


def configure_map_range_node(
    node: Any,
    data_type: str = "FLOAT",
    interpolation_type: str = "LINEAR",
    clamp: bool = True,
) -> tuple[Any, Any, Any, Any, Any, Any]:
    """Configure a ``ShaderNodeMapRange`` and return ``(value, from_min, from_max, to_min, to_max, result)``."""
    node.data_type = data_type
    node.interpolation_type = interpolation_type
    node.clamp = clamp
    value_sock = get_enabled_socket(node.inputs, "Value" if data_type == "FLOAT" else "Vector")
    from_min = get_enabled_socket(node.inputs, "From Min")
    from_max = get_enabled_socket(node.inputs, "From Max")
    to_min = get_enabled_socket(node.inputs, "To Min")
    to_max = get_enabled_socket(node.inputs, "To Max")
    result = get_enabled_socket(node.outputs, "Result" if data_type == "FLOAT" else "Vector")
    return value_sock, from_min, from_max, to_min, to_max, result


def configure_compare_node(
    node: Any,
    data_type: str = "FLOAT",
    operation: str = "GREATER_THAN",
) -> tuple[Any, Any, Any]:
    """Configure a ``FunctionNodeCompare`` and return ``(a, b, result)`` sockets."""
    node.data_type = data_type
    node.operation = operation
    a_sock = get_enabled_socket(node.inputs, "A")
    b_sock = get_enabled_socket(node.inputs, "B")
    result = get_enabled_socket(node.outputs, "Result")
    return a_sock, b_sock, result


def add_capture_attribute_item(node: Any, data_type: str, name: str) -> tuple[Any, Any]:
    """Add an attribute capture item on Blender 4.2+ and return ``(input_socket, output_socket)``."""
    if hasattr(node, "capture_items"):
        node.capture_items.new(data_type, name=name)
        in_sock = node.inputs[name] if name in node.inputs else node.inputs[-2]
        out_sock = node.outputs[name] if name in node.outputs else node.outputs[-2]
        return in_sock, out_sock
    # Legacy fallback (pre-4.2, unreachable in 4.2+ but kept defensive)
    node.data_type = data_type
    return node.inputs[1], node.outputs[1]


def ensure_interface_socket(
    node_tree: Any,
    name: str,
    in_out: str,
    socket_type: str,
    default_value: Any = None,
    min_value: float | None = None,
    max_value: float | None = None,
    subtype: str | None = None,
    description: str = "",
) -> Any:
    """Create or retrieve a ``NodeTreeInterfaceSocket`` on Blender 4.2+."""
    interface = node_tree.interface
    for item in interface.items_tree:
        if (
            getattr(item, "item_type", None) == "SOCKET"
            and item.name == name
            and item.in_out == in_out
        ):
            return item
    sock = interface.new_socket(
        name=name,
        description=description,
        in_out=in_out,
        socket_type=socket_type,
    )
    if default_value is not None and hasattr(sock, "default_value"):
        sock.default_value = default_value
    if min_value is not None and hasattr(sock, "min_value"):
        sock.min_value = min_value
    if max_value is not None and hasattr(sock, "max_value"):
        sock.max_value = max_value
    if subtype is not None and hasattr(sock, "subtype"):
        sock.subtype = subtype
    return sock


def set_modifier_input(mod: Any, socket_identifier: str, value: Any) -> bool:
    """Assign a modifier input socket by identifier if present."""
    try:
        mod[socket_identifier] = value
        return True
    except (KeyError, TypeError, AttributeError):
        return False


def _filter_operator_kwargs(op: Any, raw_kwargs: dict[str, Any]) -> dict[str, Any]:
    """Filter keyword arguments against the operator's actual RNA properties."""
    valid_props = {prop.identifier for prop in op.get_rna_type().properties}
    return {key: val for key, val in raw_kwargs.items() if key in valid_props}


def export_stl_binary(
    filepath: str,
    global_scale: float = 1.0,
    use_selection: bool = True,
) -> set[str]:
    """Export mesh to binary STL using Blender 4.2+ ``wm.stl_export``."""
    op = bpy.ops.wm.stl_export
    kwargs = _filter_operator_kwargs(
        op,
        {
            "filepath": str(filepath),
            "check_existing": False,
            "ascii_format": False,
            "export_selected_objects": use_selection,
            "use_scene_unit": False,
            "global_scale": float(global_scale),
            "apply_modifiers": True,
        },
    )
    return op(**kwargs)


def export_obj_mesh(
    filepath: str,
    global_scale: float = 1.0,
    use_selection: bool = True,
) -> set[str]:
    """Export mesh to OBJ using Blender 4.2+ ``wm.obj_export``."""
    op = bpy.ops.wm.obj_export
    kwargs = _filter_operator_kwargs(
        op,
        {
            "filepath": str(filepath),
            "check_existing": False,
            "export_selected_objects": use_selection,
            "global_scale": float(global_scale),
            "apply_modifiers": True,
            "export_triangulated_mesh": False,
            "export_materials": False,
        },
    )
    return op(**kwargs)
