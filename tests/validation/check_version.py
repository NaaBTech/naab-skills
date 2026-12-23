#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Verify that the authoritative root VERSION matches tooling, docs, and baselines."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
VERSION_FILE = REPO_ROOT / "VERSION"
TOOL_PATH = REPO_ROOT / "tools" / "naab-skills.py"


def load_tool():
    spec = importlib.util.spec_from_file_location("naab_skills_tool", TOOL_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    problems: list[str] = []
    if not VERSION_FILE.is_file():
        print("FAIL: missing root VERSION file")
        return 1
    version = VERSION_FILE.read_text(encoding="utf-8").strip()
    if not re.match(r"^\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.-]+)?$", version):
        problems.append(f"VERSION is not valid SemVer: {version!r}")

    tool = load_tool()
    if version != tool.VERSION:
        problems.append(f"tools/naab-skills.py VERSION={tool.VERSION!r} != VERSION file {version!r}")

    # Check documented current version references.
    checks = [
        (REPO_ROOT / "README.md", f"Current release: **v{version}**"),
        (REPO_ROOT / "CATALOG.md", f"Version: **{version}**"),
        (REPO_ROOT / "docs" / "PLATFORM-COMPATIBILITY.md", f"-{version}.zip"),
    ]
    for path, expected_snippet in checks:
        text = path.read_text(encoding="utf-8")
        if expected_snippet not in text:
            problems.append(f"{path.relative_to(REPO_ROOT).as_posix()}: missing expected version string {expected_snippet!r}")

    # Check baseline metadata matches current version if named for current version.
    baseline_path = REPO_ROOT / "tests" / "eval" / "baselines" / f"offline-v{version}.json"
    if baseline_path.is_file():
        data = json.loads(baseline_path.read_text(encoding="utf-8"))
        if data.get("repo_version") != version:
            problems.append(
                f"{baseline_path.relative_to(REPO_ROOT).as_posix()}: repo_version={data.get('repo_version')!r} != {version!r}"
            )

    if problems:
        print(f"FAIL: {len(problems)} version consistency problem(s):")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(f"PASS: repository version v{version} is consistent across VERSION, tooling, docs, and baseline.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
