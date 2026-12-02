---
name: surfaceforge-release-ci
description: >-
  Use when maintaining GitHub Actions CI/CD workflows (.github/workflows/ci.yml,
  release.yml), running scripts/extract_changelog.py, bumping SemVer versions in
  blender_manifest.toml and CHANGELOG.md, validating Blender Extension .zip packages,
  or publishing automated GitHub Releases.
---

# SurfaceForge CI/CD & Automated Release Runbook

## Purpose

Keep continuous integration green on every PR/commit and guarantee deterministic, error-free automated releases whenever a SemVer tag (`vX.Y.Z` or `vX.Y.Z-rc.1`) is pushed.

## Workflow & Script Inventory

- [`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml): Runs on `push` to `main`, `pull_request` to `main`, and `workflow_dispatch`. Validates JSON schemas, `scripts/extract_changelog.py`, `ruff` lint/format (when Python sources exist), `blender --command extension validate`, headless `tests/run_tests.py`, and builds a QA `.zip` artifact.
- [`.github/workflows/release.yml`](../../../.github/workflows/release.yml): Runs on `push: tags: ['v*.*.*']` and `workflow_dispatch` (`tag` + `dry_run` inputs). Enforces SemVer parity, extracts release notes, runs Blender validation + tests, builds the `.zip` extension package, generates `SHA256SUMS.txt`, and publishes the GitHub Release (auto-marking `-alpha`/`-beta`/`-rc` tags as `prerelease`).
- [`scripts/extract_changelog.py`](../../../scripts/extract_changelog.py): Zero-dependency Python 3.11+ script enforcing SemVer tag syntax, `blender_manifest.toml` version parity, and non-empty `CHANGELOG.md` section extraction.

## Pre-Release Checklist (Execute in Order)

1. **Ensure `main` is clean and CI is green.**
2. **Update `surfaceforge/blender_manifest.toml`:**
   - Set `version = "X.Y.Z"` (must match the Git tag `vX.Y.Z` without the `v`).
3. **Update `CHANGELOG.md`:**
   - Follow *Keep a Changelog* format.
   - Move released entries out of `## [Unreleased]` under `## [X.Y.Z] - YYYY-MM-DD`.
4. **Run local parity & changelog extraction gate:**
   ```bash
   python3 scripts/extract_changelog.py \
     --tag vX.Y.Z \
     --manifest surfaceforge/blender_manifest.toml \
     --require-manifest \
     --changelog CHANGELOG.md \
     --output /tmp/RELEASE_NOTES.md
   cat /tmp/RELEASE_NOTES.md
   ```
5. **Run local lint, Blender validation, tests, and package build:**
   ```bash
   ruff check surfaceforge tests scripts
   ruff format --check surfaceforge tests scripts
   blender --command extension validate ./surfaceforge
   blender --background --factory-startup --python tests/run_tests.py
   blender --command extension build --source-dir ./surfaceforge --output-dir ./dist
   ```
6. **Inspect `./dist/*.zip`** to verify no `__pycache__`, `.DS_Store`, `.blend1`, or oversized binaries crept in (`< 15 MB` target).
7. **Commit and push SemVer tag:**
   ```bash
   git add surfaceforge/blender_manifest.toml CHANGELOG.md
   git commit -m "chore(release): prepare vX.Y.Z"
   git tag -a vX.Y.Z -m "Release vX.Y.Z"
   git push origin main --tags
   ```
8. **Verify Release Workflow:**
   - Watch `.github/workflows/release.yml` on GitHub Actions.
   - Confirm the GitHub Release contains `RELEASE_NOTES.md` content, the extension `.zip`, and `SHA256SUMS.txt`.
   - Use the released `.zip` directly for submission to `extensions.blender.org`.

## Troubleshooting Gates

- **`Version mismatch` error:** `blender_manifest.toml` `version` does not match `vX.Y.Z` tag. Fix the manifest on `main` and re-tag before publishing.
- **`Missing changelog section` error:** Ensure `CHANGELOG.md` uses an exact level-2 heading `## [X.Y.Z]` (optionally followed by ` - YYYY-MM-DD`) with non-empty release notes below it.
- **`blender --command extension validate` failure:** Check `blender_manifest.toml` fields (`schema_version = "1.0.0"`, valid SPDX license `SPDX:GPL-3.0-or-later`, `blender_version_min = "4.2.0"`, no disallowed file extensions).
