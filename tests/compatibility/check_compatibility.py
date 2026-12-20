#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Compatibility and export integrity checks.

1. Every platform in the tool registry appears in docs/PLATFORM-COMPATIBILITY.md
   with an allowed status label.
2. Exporting to each adapter platform produces files byte-identical to the
   canonical source.
3. Packaging produces a ZIP whose root is the skill folder name.
"""

from __future__ import annotations

import importlib.util
import re
import tempfile
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL_PATH = REPO_ROOT / "tools" / "naab-skills.py"
MATRIX_PATH = REPO_ROOT / "docs" / "PLATFORM-COMPATIBILITY.md"
ALLOWED_STATUSES = {
    "Native", "Importable", "Adapter Required", "Documentation Verified", "Tested", "Unknown",
}


def load_tool():
    spec = importlib.util.spec_from_file_location("naab_skills_tool", TOOL_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def main() -> int:
    tool = load_tool()
    problems: list[str] = []
    infos, errors = tool.validate_all()
    if errors:
        print("FAIL: canonical validation errors prevent compatibility checks")
        for e in errors:
            print(f"  - {e}")
        return 1

    matrix = MATRIX_PATH.read_text(encoding="utf-8")
    matrix_section = matrix.split("## Compatibility Matrix", 1)[1].split("\n## ", 1)[0]
    rows: dict[str, tuple[str, str]] = {}
    for line in matrix_section.splitlines():
        match = re.match(
            r"^\|\s*`([a-z0-9-]+)`[^|]*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|",
            line,
        )
        if match:
            rows[match.group(1)] = (match.group(3), line)

    expected_platforms = list(tool.PLATFORMS) + ["chatgpt"]
    for platform in expected_platforms:
        if platform not in rows:
            problems.append(f"platform '{platform}' is missing from PLATFORM-COMPATIBILITY.md")
    for platform, spec in tool.PLATFORMS.items():
        if platform not in rows:
            continue
        status, row = rows[platform]
        if status != spec["status"]:
            problems.append(
                f"platform '{platform}': status '{spec['status']}' does not match compatibility row '{status}'"
            )
        if "Tested" in row and "Not tested" not in row and "not been tested" not in row:
            problems.append(f"platform '{platform}': row claims 'Tested' without evidence")
    for platform, (status, _) in rows.items():
        if status not in ALLOWED_STATUSES:
            problems.append(f"platform '{platform}': unknown status label '{status}'")

    checked = 0
    with tempfile.TemporaryDirectory(prefix="naab-export-") as tmp:
        tmp_path = Path(tmp)
        for platform, spec in tool.PLATFORMS.items():
            if spec["mode"] == "native":
                continue
            target = tmp_path / platform
            if spec["mode"] == "copy":
                for info in infos:
                    rc = tool.export_copy([info], target, force=False)
                    if rc != 0:
                        problems.append(f"export failed for {platform}/{info['name']}")
                        continue
                    dest = target / info["name"]
                    for src_file in tool.iter_skill_files(info["dir"]):
                        rel = src_file.relative_to(info["dir"])
                        out = dest / rel
                        if not out.is_file() or tool.sha256_file(out) != tool.sha256_file(src_file):
                            problems.append(f"{platform}/{info['name']}/{rel.as_posix()}: exported file differs")
                    checked += 1
            elif spec["mode"] == "package":
                for info in infos:
                    zip_path = tool.build_zip(info["dir"], target)
                    expected_files = {
                        f"{info['name']}/{src_file.relative_to(info['dir']).as_posix()}": src_file
                        for src_file in tool.iter_skill_files(info["dir"])
                    }
                    with zipfile.ZipFile(zip_path) as zf:
                        names = zf.namelist()
                        if zf.testzip() is not None:
                            problems.append(f"{platform}/{info['name']}: ZIP archive integrity check failed")
                        if sorted(names) != sorted(expected_files):
                            missing = sorted(set(expected_files) - set(names))
                            extra = sorted(set(names) - set(expected_files))
                            problems.append(
                                f"{platform}/{info['name']}: ZIP entry mismatch; missing={missing}, extra={extra}"
                            )
                        for arc, src_file in expected_files.items():
                            if arc in names and zf.read(arc) != src_file.read_bytes():
                                problems.append(f"{platform}/{info['name']}: ZIP entry differs: {arc}")
                        if any(not name.startswith(f"{info['name']}/") for name in names):
                            problems.append(f"{platform}/{info['name']}: ZIP root must be the skill folder")
                    checked += 1

        # Re-export without --force must not fail when content is identical.
        for platform, spec in tool.PLATFORMS.items():
            if spec["mode"] == "copy":
                rc = tool.export_copy(infos, tmp_path / platform, force=False)
                if rc != 0:
                    problems.append(f"re-export of identical content failed for {platform}")

    if problems:
        print(f"FAIL: {len(problems)} compatibility problem(s)")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(
        f"PASS: {len(tool.PLATFORMS)} platforms documented; "
        f"{checked} export/package checks matched the canonical source byte for byte."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
