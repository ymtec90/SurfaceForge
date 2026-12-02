# SPDX-License-Identifier: GPL-3.0-or-later
"""Strict JSON schema validator and loader for community Texture Packs."""

from __future__ import annotations

import json
import re
import tempfile
import zipfile
from pathlib import Path
from typing import Any

from .catalog import ParamSpec, TexturePreset, register_external_presets

PACK_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,48}[a-z0-9]$")
SEMVER_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?$")
BLENDER_VER_RE = re.compile(r"^\d+\.\d+\.\d+$")
TEX_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_]{1,62}[a-z0-9]$")
HEIGHTMAP_REL_RE = re.compile(r"^[^/\\].*\.(png|tif|tiff|exr|tga|jpg|jpeg)$")
THUMB_REL_RE = re.compile(r"^[^/\\].*\.(png|jpg|jpeg|webp)$")

ALLOWED_LICENSES = {"CC0-1.0", "CC-BY-4.0", "GPL-3.0-or-later"}
ALLOWED_CATEGORIES = {
    "fabrics",
    "wood_organic",
    "industrial_grip",
    "stone_concrete",
    "geometric",
    "fuzzy_noise",
    "custom",
}
ALLOWED_PROJECTIONS = {"triplanar", "procedural_3d", "cylindrical", "spherical", "uv"}
ALLOWED_PROFILES = {"FDM_STANDARD", "FDM_FINE", "RESIN_SLA", "CUSTOM"}

TOP_REQUIRED = {
    "schema_version",
    "pack_id",
    "name",
    "version",
    "author",
    "license",
    "blender_version_min",
    "textures",
}
TOP_ALLOWED = TOP_REQUIRED | {"description", "website"}

TEX_REQUIRED = {
    "id",
    "name",
    "category",
    "type",
    "default_projection",
    "default_depth_mm",
    "default_scale_mm",
    "thumbnail",
}
TEX_ALLOWED = TEX_REQUIRED | {
    "description",
    "procedural_generator",
    "heightmap_file",
    "bit_depth",
    "recommended_profiles",
    "tags",
    "parameters",
}


def _is_safe_relative_path(base_dir: Path, rel_path: str) -> bool:
    """Prevent path traversal outside ``base_dir``."""
    if ".." in Path(rel_path).parts:
        return False
    resolved_base = base_dir.resolve()
    resolved_target = (base_dir / rel_path).resolve()
    try:
        resolved_target.relative_to(resolved_base)
        return True
    except ValueError:
        return False


def validate_pack_dict(data: Any, pack_dir: Path | None = None) -> list[str]:
    """Validate a parsed ``pack.json`` dictionary against ``schemas/texture-pack.schema.json``."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["Root pack.json value must be a JSON object."]

    unknown_top = set(data.keys()) - TOP_ALLOWED
    if unknown_top:
        errors.append(f"Unexpected top-level properties: {sorted(unknown_top)}")

    missing_top = TOP_REQUIRED - set(data.keys())
    if missing_top:
        errors.append(f"Missing required top-level properties: {sorted(missing_top)}")

    if data.get("schema_version") != "1.0.0":
        errors.append("schema_version must equal '1.0.0'.")

    pack_id = data.get("pack_id", "")
    if not isinstance(pack_id, str) or not PACK_ID_RE.match(pack_id):
        errors.append(f"Invalid pack_id '{pack_id}'.")

    name = data.get("name", "")
    if not isinstance(name, str) or not (2 <= len(name) <= 64):
        errors.append("name must be a string between 2 and 64 characters.")

    version = data.get("version", "")
    if not isinstance(version, str) or not SEMVER_RE.match(version):
        errors.append(f"Invalid SemVer version '{version}'.")

    author = data.get("author", "")
    if not isinstance(author, str) or not (1 <= len(author) <= 100):
        errors.append("author must be a non-empty string up to 100 characters.")

    if data.get("license") not in ALLOWED_LICENSES:
        errors.append(f"license must be one of {sorted(ALLOWED_LICENSES)}.")

    bver = data.get("blender_version_min", "")
    if not isinstance(bver, str) or not BLENDER_VER_RE.match(bver):
        errors.append(f"Invalid blender_version_min '{bver}'.")

    textures = data.get("textures")
    if not isinstance(textures, list) or len(textures) < 1:
        errors.append("textures must be a non-empty list.")
        return errors

    seen_ids: set[str] = set()
    for idx, tex in enumerate(textures):
        prefix = f"textures[{idx}]"
        if not isinstance(tex, dict):
            errors.append(f"{prefix}: entry must be a JSON object.")
            continue

        unknown_t = set(tex.keys()) - TEX_ALLOWED
        if unknown_t:
            errors.append(f"{prefix}: unexpected properties {sorted(unknown_t)}.")

        missing_t = TEX_REQUIRED - set(tex.keys())
        if missing_t:
            errors.append(f"{prefix}: missing required properties {sorted(missing_t)}.")

        tid = tex.get("id", "")
        if not isinstance(tid, str) or not TEX_ID_RE.match(tid):
            errors.append(f"{prefix}: invalid id '{tid}'.")
        elif tid in seen_ids:
            errors.append(f"{prefix}: duplicate texture id '{tid}'.")
        else:
            seen_ids.add(tid)

        tname = tex.get("name", "")
        if not isinstance(tname, str) or not (2 <= len(tname) <= 64):
            errors.append(f"{prefix}: name must be 2-64 chars.")

        if tex.get("category") not in ALLOWED_CATEGORIES:
            errors.append(f"{prefix}: invalid category '{tex.get('category')}'.")

        ttype = tex.get("type")
        if ttype not in {"procedural", "heightmap"}:
            errors.append(f"{prefix}: type must be 'procedural' or 'heightmap'.")
        elif ttype == "procedural" and not tex.get("procedural_generator"):
            errors.append(f"{prefix}: procedural_generator is required when type == 'procedural'.")
        elif ttype == "heightmap":
            hm = tex.get("heightmap_file", "")
            if not isinstance(hm, str) or not HEIGHTMAP_REL_RE.match(hm):
                errors.append(f"{prefix}: valid relative heightmap_file is required for heightmap.")
            elif pack_dir is not None and (
                not _is_safe_relative_path(pack_dir, hm) or not (pack_dir / hm).is_file()
            ):
                errors.append(f"{prefix}: heightmap_file '{hm}' does not exist safely in pack.")

        if "bit_depth" in tex and tex["bit_depth"] not in {8, 16, 32}:
            errors.append(f"{prefix}: bit_depth must be 8, 16, or 32.")

        if tex.get("default_projection") not in ALLOWED_PROJECTIONS:
            errors.append(
                f"{prefix}: invalid default_projection '{tex.get('default_projection')}'."
            )

        depth = tex.get("default_depth_mm")
        if (
            not isinstance(depth, (int, float))
            or isinstance(depth, bool)
            or not (0.01 <= depth <= 10.0)
        ):
            errors.append(f"{prefix}: default_depth_mm must be within [0.01, 10.0].")

        scale = tex.get("default_scale_mm")
        if (
            not isinstance(scale, (int, float))
            or isinstance(scale, bool)
            or not (0.05 <= scale <= 1000.0)
        ):
            errors.append(f"{prefix}: default_scale_mm must be within [0.05, 1000.0].")

        if "recommended_profiles" in tex:
            profs = tex["recommended_profiles"]
            if not isinstance(profs, list) or any(p not in ALLOWED_PROFILES for p in profs):
                errors.append(f"{prefix}: invalid recommended_profiles.")

        thumb = tex.get("thumbnail", "")
        if not isinstance(thumb, str) or not THUMB_REL_RE.match(thumb):
            errors.append(f"{prefix}: invalid thumbnail relative path '{thumb}'.")
        elif pack_dir is not None and (
            not _is_safe_relative_path(pack_dir, thumb) or not (pack_dir / thumb).is_file()
        ):
            errors.append(f"{prefix}: thumbnail '{thumb}' missing or escapes pack directory.")

        if "tags" in tex:
            tags = tex["tags"]
            if (
                not isinstance(tags, list)
                or len(tags) > 12
                or any(not isinstance(t, str) or not (1 <= len(t) <= 32) for t in tags)
            ):
                errors.append(f"{prefix}: tags must be <= 12 strings (1-32 chars each).")

        if "parameters" in tex:
            params = tex["parameters"]
            if not isinstance(params, dict) or any(
                not isinstance(v, (int, float, bool, str)) for v in params.values()
            ):
                errors.append(f"{prefix}: parameters values must be primitives.")

    return errors


def _entry_to_preset(pack_id: str, pack_dir: Path, entry: dict[str, Any]) -> TexturePreset:
    """Convert a validated ``pack.json`` texture entry into a ``TexturePreset``."""
    raw_params = entry.get("parameters") or {}
    param_specs: list[ParamSpec] = []
    for k, v in list(raw_params.items())[:6]:
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            val = float(v)
            param_specs.append(
                ParamSpec(
                    name=str(k),
                    label=str(k).replace("_", " ").title(),
                    default=val,
                    min_val=min(0.0, val * 0.1),
                    max_val=max(10.0, val * 4.0),
                )
            )
    thumb_path = str((pack_dir / entry["thumbnail"]).resolve())
    hm_path = (
        str((pack_dir / entry["heightmap_file"]).resolve()) if entry["type"] == "heightmap" else ""
    )
    return TexturePreset(
        id=f"{pack_id}__{entry['id']}" if entry["id"] else entry["id"],
        name=str(entry["name"]),
        category=str(entry["category"]),
        description=str(entry.get("description", "")),
        generator=str(entry.get("procedural_generator", "perlin_eroded")),
        default_projection=str(entry["default_projection"]).upper(),
        default_depth_mm=float(entry["default_depth_mm"]),
        default_scale_mm=float(entry["default_scale_mm"]),
        recommended_profiles=tuple(entry.get("recommended_profiles") or ("FDM_STANDARD",)),
        tags=tuple(entry.get("tags") or ()),
        params=tuple(param_specs),
        thumbnail=thumb_path,
        source_type="heightmap" if entry["type"] == "heightmap" else "procedural",
        heightmap_file=hm_path,
        pack_id=pack_id,
        extra_params=dict(raw_params),
    )


def load_texture_pack(pack_path: Path) -> tuple[list[TexturePreset], list[str]]:
    """Load and validate a directory or ``.zip`` Texture Pack."""
    path = Path(pack_path)
    if path.is_file() and path.suffix.lower() == ".zip":
        extract_root = Path(tempfile.mkdtemp(prefix="sf_pack_"))
        with zipfile.ZipFile(path, "r") as zf:
            for member in zf.infolist():
                member_path = Path(member.filename)
                if member_path.is_absolute() or ".." in member_path.parts:
                    return ([], [f"Unsafe zip member path: {member.filename}"])
            zf.extractall(extract_root)
        pack_dir = extract_root
        if not (pack_dir / "pack.json").is_file():
            subdirs = [p for p in pack_dir.iterdir() if p.is_dir() and (p / "pack.json").is_file()]
            if subdirs:
                pack_dir = subdirs[0]
    else:
        pack_dir = path

    manifest_file = pack_dir / "pack.json"
    if not manifest_file.is_file():
        return ([], [f"Missing pack.json in {pack_dir}"])

    try:
        data = json.loads(manifest_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return ([], [f"Invalid JSON in {manifest_file}: {exc}"])

    errors = validate_pack_dict(data, pack_dir=pack_dir)
    if errors:
        return ([], errors)

    pack_id = str(data["pack_id"])
    presets = [_entry_to_preset(pack_id, pack_dir, entry) for entry in data["textures"]]
    return (presets, [])


def discover_and_load_packs(extra_dirs: list[str] | None = None) -> list[TexturePreset]:
    """Discover and register community Texture Packs from configured directories."""
    loaded: list[TexturePreset] = []
    for raw_dir in extra_dirs or []:
        if not raw_dir.strip():
            continue
        base = Path(raw_dir.strip()).expanduser()
        if not base.exists():
            continue
        if (base / "pack.json").is_file() or (base.is_file() and base.suffix.lower() == ".zip"):
            presets, errors = load_texture_pack(base)
            if not errors:
                loaded.extend(presets)
        elif base.is_dir():
            for child in sorted(base.iterdir()):
                if (
                    child.is_dir()
                    and (child / "pack.json").is_file()
                    or child.is_file()
                    and child.suffix.lower() == ".zip"
                ):
                    presets, errors = load_texture_pack(child)
                    if not errors:
                        loaded.extend(presets)
    register_external_presets(loaded)
    return loaded
