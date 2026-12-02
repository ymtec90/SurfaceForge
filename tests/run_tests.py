# SPDX-License-Identifier: GPL-3.0-or-later
"""Headless Blender test runner for SurfaceForge (``blender --background --python tests/run_tests.py``)."""

from __future__ import annotations

import argparse
import sys
import unittest
from pathlib import Path

SUITE_MAP = {
    "core": "tests.test_core",
    "textures": "tests.test_textures",
    "nodes": "tests.test_nodes",
    "masks": "tests.test_masks",
    "printing": "tests.test_printing",
    "ui": "tests.test_ui",
}


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parent.parent
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    parser = argparse.ArgumentParser(description="SurfaceForge headless test runner")
    parser.add_argument(
        "--suite",
        choices=sorted(SUITE_MAP.keys()),
        help="Optional single test suite to run",
    )
    args, _unknown = parser.parse_known_args(argv)

    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    if args.suite:
        suite.addTests(loader.loadTestsFromName(SUITE_MAP[args.suite]))
    else:
        for mod_name in SUITE_MAP.values():
            suite.addTests(loader.loadTestsFromName(mod_name))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raw_argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    raise SystemExit(main(raw_argv))
