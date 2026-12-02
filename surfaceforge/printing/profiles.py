# SPDX-License-Identifier: GPL-3.0-or-later
"""Physical 3D printer profiles (FDM 0.4mm, FDM 0.2mm, Resin SLA/MSLA, Custom)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..core.properties import suspend_property_updates


@dataclass(frozen=True)
class PrinterProfile:
    """Physical manufacturing constraints and recommended defaults for a printer class."""

    id: str
    name: str
    target_edge_mm: float
    depth_min_mm: float
    depth_max_mm: float
    default_depth_mm: float
    base_margin_mm: float
    overhang_angle_deg: float
    sharp_edge_angle_deg: float


PRINTER_PROFILES: dict[str, PrinterProfile] = {
    "FDM_STANDARD": PrinterProfile(
        id="FDM_STANDARD",
        name="FDM Standard (0.4 mm)",
        target_edge_mm=0.25,
        depth_min_mm=0.20,
        depth_max_mm=0.80,
        default_depth_mm=0.35,
        base_margin_mm=1.20,
        overhang_angle_deg=45.0,
        sharp_edge_angle_deg=35.0,
    ),
    "FDM_FINE": PrinterProfile(
        id="FDM_FINE",
        name="FDM Fine (0.2 mm)",
        target_edge_mm=0.12,
        depth_min_mm=0.10,
        depth_max_mm=0.45,
        default_depth_mm=0.20,
        base_margin_mm=0.80,
        overhang_angle_deg=45.0,
        sharp_edge_angle_deg=35.0,
    ),
    "RESIN_SLA": PrinterProfile(
        id="RESIN_SLA",
        name="Resin SLA/MSLA (4K-12K)",
        target_edge_mm=0.05,
        depth_min_mm=0.04,
        depth_max_mm=0.30,
        default_depth_mm=0.12,
        base_margin_mm=0.50,
        overhang_angle_deg=55.0,
        sharp_edge_angle_deg=35.0,
    ),
    "CUSTOM": PrinterProfile(
        id="CUSTOM",
        name="Custom",
        target_edge_mm=0.20,
        depth_min_mm=0.01,
        depth_max_mm=10.0,
        default_depth_mm=0.25,
        base_margin_mm=1.00,
        overhang_angle_deg=45.0,
        sharp_edge_angle_deg=35.0,
    ),
}


def get_printer_profile(profile_id: str) -> PrinterProfile:
    """Return the ``PrinterProfile`` matching ``profile_id`` (falling back to ``FDM_STANDARD``)."""
    return PRINTER_PROFILES.get(profile_id, PRINTER_PROFILES["FDM_STANDARD"])


def apply_printer_profile(
    obj: Any,
    profile_id: str,
    update_layer_depths: bool = False,
) -> PrinterProfile:
    """Apply physical defaults from ``profile_id`` to ``obj.surfaceforge``."""
    profile = get_printer_profile(profile_id)
    sf = getattr(obj, "surfaceforge", None)
    if sf is None:
        return profile

    with suspend_property_updates():
        sf.printer_profile = profile.id
        if profile.id != "CUSTOM":
            sf.target_edge_mm = profile.target_edge_mm
            sf.base_margin_mm = profile.base_margin_mm
            sf.overhang_angle_deg = profile.overhang_angle_deg
            sf.sharp_edge_angle_deg = profile.sharp_edge_angle_deg
        if update_layer_depths:
            for layer in sf.layers:
                layer.depth_mm = max(
                    profile.depth_min_mm,
                    min(profile.depth_max_mm, float(layer.depth_mm)),
                )
    return profile
