#!/usr/bin/env python3
"""Validate Blender Extension manifest version parity and extract release notes.

Zero-dependency Python 3.11+ CLI used locally and by GitHub Actions workflows
to enforce SemVer parity between Git tags, `blender_manifest.toml`, and
`CHANGELOG.md` (Keep a Changelog format).
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path
from typing import Any

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover - Python <3.11 fallback
    tomllib = None  # type: ignore[assignment]

SEMVER_RE = re.compile(
    r"^v?(?P<version>(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)"
    r"(?:-(?P<prerelease>[0-9A-Za-z.-]+))?)$"
)

REQUIRED_MANIFEST_KEYS = (
    "schema_version",
    "id",
    "version",
    "name",
    "tagline",
    "maintainer",
    "type",
    "blender_version_min",
    "license",
)


def parse_semver(raw_tag: str) -> tuple[str, bool]:
    """Validate a tag or version string and return (clean_version, is_prerelease)."""
    match = SEMVER_RE.match(raw_tag.strip())
    if not match:
        raise ValueError(
            f"Invalid SemVer tag/version '{raw_tag}'. Expected format: vX.Y.Z or vX.Y.Z-rc.1"
        )
    version = match.group("version")
    prerelease = match.group("prerelease")
    is_prerelease = bool(
        prerelease
        and any(marker in prerelease.lower() for marker in ("alpha", "beta", "rc"))
    )
    return version, is_prerelease


def _parse_toml_fallback(text: str) -> dict[str, Any]:
    """Parse a minimal subset of TOML (tables, strings, string lists) for Python <3.11."""
    root: dict[str, Any] = {}
    current = root
    lines = text.splitlines()
    idx = 0
    while idx < len(lines):
        line = lines[idx].strip()
        idx += 1
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section_name = line[1:-1].strip()
            target = root
            for part in section_name.split("."):
                target = target.setdefault(part.strip(), {})
            current = target
            continue
        if "=" not in line:
            continue
        key, raw_val = (piece.strip() for piece in line.split("=", 1))
        # Handle multiline arrays `[ ... ]`
        if raw_val.startswith("[") and not raw_val.endswith("]"):
            buf = [raw_val]
            while idx < len(lines):
                nxt = lines[idx].strip()
                idx += 1
                if nxt and not nxt.startswith("#"):
                    buf.append(nxt)
                    if nxt.endswith("]"):
                        break
            raw_val = " ".join(buf)
        # Strip trailing inline comments outside quotes conservatively
        try:
            current[key] = ast.literal_eval(raw_val)
        except (SyntaxError, ValueError):
            current[key] = raw_val.strip("\"'")
    return root


def load_and_validate_manifest(manifest_path: Path) -> dict[str, Any]:
    """Load `blender_manifest.toml` and verify required Blender Extension keys."""
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")

    if tomllib is not None:
        with manifest_path.open("rb") as handle:
            data = tomllib.load(handle)
    else:
        data = _parse_toml_fallback(manifest_path.read_text(encoding="utf-8"))

    missing = [key for key in REQUIRED_MANIFEST_KEYS if key not in data or not data[key]]
    if missing:
        raise ValueError(
            f"Manifest '{manifest_path}' is missing required keys: {', '.join(missing)}"
        )

    parse_semver(str(data["version"]))
    return data


def extract_changelog_section(changelog_path: Path, version: str) -> str:
    """Extract the Keep a Changelog section body for `## [X.Y.Z]`."""
    if not changelog_path.is_file():
        raise FileNotFoundError(f"Changelog not found: {changelog_path}")

    lines = changelog_path.read_text(encoding="utf-8").splitlines()
    heading_re = re.compile(rf"^##\s+\[{re.escape(version)}\](?:\s+-.*)?\s*$")
    next_section_re = re.compile(r"^##\s+\[")

    start_idx: int | None = None
    end_idx: int | None = None

    for idx, line in enumerate(lines):
        if start_idx is None:
            if heading_re.match(line):
                start_idx = idx + 1
        elif next_section_re.match(line):
            end_idx = idx
            break

    if start_idx is None:
        raise ValueError(
            f"Version section '## [{version}]' not found in {changelog_path}."
        )

    body = "\n".join(lines[start_idx:end_idx]).strip()
    if not body:
        raise ValueError(
            f"Version section '## [{version}]' in {changelog_path} is empty."
        )
    return body + "\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate SurfaceForge release metadata and extract CHANGELOG notes."
    )
    parser.add_argument(
        "--tag",
        help="Git tag or version string (e.g. v1.0.0 or 1.0.0-rc.1).",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("surfaceforge/blender_manifest.toml"),
        help="Path to blender_manifest.toml.",
    )
    parser.add_argument(
        "--require-manifest",
        action="store_true",
        help="Fail if the manifest file does not exist.",
    )
    parser.add_argument(
        "--validate-manifest-only",
        action="store_true",
        help="Only validate blender_manifest.toml structure and exit.",
    )
    parser.add_argument(
        "--changelog",
        type=Path,
        default=Path("CHANGELOG.md"),
        help="Path to CHANGELOG.md.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional output path to write extracted release notes.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.validate_manifest_only:
            manifest_data = load_and_validate_manifest(args.manifest)
            print(
                f"Manifest OK: id={manifest_data['id']} version={manifest_data['version']}"
            )
            return 0

        if not args.tag:
            parser.error("--tag is required unless --validate-manifest-only is set.")

        version, is_prerelease = parse_semver(args.tag)

        if args.manifest.is_file() or args.require_manifest:
            manifest_data = load_and_validate_manifest(args.manifest)
            manifest_version = str(manifest_data["version"]).strip()
            if manifest_version != version:
                raise ValueError(
                    f"Version mismatch: tag resolves to '{version}', "
                    f"but {args.manifest} declares '{manifest_version}'."
                )

        notes = extract_changelog_section(args.changelog, version)

        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(notes, encoding="utf-8")
        else:
            sys.stdout.write(notes)

        print(
            f"Release gate passed: version={version} prerelease={str(is_prerelease).lower()}",
            file=sys.stderr,
        )
        return 0
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        if tomllib is not None and isinstance(exc, tomllib.TOMLDecodeError):
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        raise


if __name__ == "__main__":
    raise SystemExit(main())
