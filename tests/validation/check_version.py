#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Verify that the authoritative root VERSION matches tooling, docs, and baselines."""

from __future__ import annotations

import contextlib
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
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load tool from {TOOL_PATH}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    problems: list[str] = []
    if not VERSION_FILE.is_file():
        print("FAIL: missing root VERSION file")
        return 1
    version = VERSION_FILE.read_text(encoding="utf-8").strip()
    semver = (r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
              r"(?:-((?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
              r"(?:\+([0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$")
    if not re.match(semver, version):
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
    if not baseline_path.is_file():
        problems.append(f"missing accepted baseline for current version: {baseline_path.relative_to(REPO_ROOT).as_posix()}")
    else:
        data = json.loads(baseline_path.read_text(encoding="utf-8"))
        if data.get("repo_version") != version:
            problems.append(
                f"{baseline_path.relative_to(REPO_ROOT).as_posix()}: repo_version={data.get('repo_version')!r} != {version!r}"
            )

    # Check Claude Code plugin marketplace manifest version if present.
    marketplace_path = REPO_ROOT / ".claude-plugin" / "marketplace.json"
    if marketplace_path.is_file():
        mp = json.loads(marketplace_path.read_text(encoding="utf-8"))
        mp_meta_ver = (mp.get("metadata") or {}).get("version")
        if mp_meta_ver != version:
            problems.append(
                f".claude-plugin/marketplace.json: metadata.version={mp_meta_ver!r} != {version!r}"
            )
        for plugin in mp.get("plugins") or []:
            if plugin.get("version") != version:
                problems.append(
                    f".claude-plugin/marketplace.json: plugin {plugin.get('name')!r} "
                    f"version={plugin.get('version')!r} != {version!r}"
                )

    # CATALOG per-skill status lines and workflow/docs baseline paths.
    catalog = (REPO_ROOT / "CATALOG.md").read_text(encoding="utf-8")
    for m in re.finditer(r"Status:[^\n]*?v(\d+\.\d+\.\d+)", catalog):
        if m.group(1) != version:
            problems.append(f"CATALOG.md: skill status version v{m.group(1)} != v{version}")
    # Scan every workflow (including release.yml), not a hardcoded subset,
    # plus docs that name the baseline or a versioned release artifact.
    workflow_dir = REPO_ROOT / ".github" / "workflows"
    scan_paths = sorted(workflow_dir.glob("*.yml")) + sorted(workflow_dir.glob("*.yaml"))
    scan_paths += [REPO_ROOT / rel for rel in
                   ("docs/BENCHMARKING.md", "docs/EVALUATION.md", "README.md")]
    version_patterns = (
        (r"offline-v(\d+\.\d+\.\d+)\.json", "baseline path offline-v{}.json"),
        (r"-(\d+\.\d+\.\d+)\.zip\b", "release artifact -{}.zip"),
        (r"naab-skills[- ]v(\d+\.\d+\.\d+)\b", "naab-skills v{}"),
    )
    for path in scan_paths:
        if not path.is_file():
            continue
        rel = path.relative_to(REPO_ROOT).as_posix()
        text = path.read_text(encoding="utf-8")
        for pattern, label in version_patterns:
            for m in re.finditer(pattern, text):
                if m.group(1) != version:
                    problems.append(
                        f"{rel}: {label.format(m.group(1))} != current v{version}"
                    )

    # CHANGELOG must carry a section for the current version; an
    # [Unreleased] section may exist alongside it.
    changelog_path = REPO_ROOT / "CHANGELOG.md"
    if not changelog_path.is_file():
        problems.append("missing CHANGELOG.md")
    elif not re.search(
        r"^## \[" + re.escape(version) + r"\]", changelog_path.read_text(encoding="utf-8"), re.MULTILINE
    ):
        problems.append(f"CHANGELOG.md: missing '## [{version}]' section for current version")

    if problems:
        print(f"FAIL: {len(problems)} version consistency problem(s):")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(f"PASS: repository version v{version} is consistent across VERSION, tooling, docs, and baseline.")
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError, ValueError):
            _stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
