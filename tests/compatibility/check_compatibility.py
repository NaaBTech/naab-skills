#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Compatibility and export integrity checks.

1. Every platform in the tool registry appears in docs/PLATFORM-COMPATIBILITY.md
   with an allowed status label.
2. Exporting to each adapter platform produces files byte-identical to the
   canonical source.
3. Packaging produces a ZIP whose root is the skill folder name.
"""

from __future__ import annotations

import contextlib
import importlib.util
import re
import sys
import tempfile
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL_PATH = REPO_ROOT / "tools" / "naab-skills.py"
MATRIX_PATH = REPO_ROOT / "docs" / "PLATFORM-COMPATIBILITY.md"
README_PATH = REPO_ROOT / "README.md"
CATALOG_PATH = REPO_ROOT / "CATALOG.md"
ALLOWED_STATUSES = {
    "Native", "Importable", "Adapter Required", "Documentation Verified", "Tested", "Unknown",
}


README_PLATFORM_KEYS = {
    "Claude Code": "claude-code",
    "Claude.ai / Claude Desktop": "claude-ai",
    "ChatGPT Desktop": "chatgpt",
    "OpenAI Codex CLI": "codex",
    "Google Antigravity": "antigravity",
    "Gemini CLI": "gemini-cli",
    "GitHub Copilot": "copilot",
    "Cursor": "cursor",
    "Windsurf (Devin Cascade)": "windsurf",
    "OpenCode": "opencode",
    "Cline": "cline",
    "Roo Code": "roo",
    "Continue": "continue",
    "Freebuff": "freebuff",
}


def load_tool():
    spec = importlib.util.spec_from_file_location("naab_skills_tool", TOOL_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load tool from {TOOL_PATH}")
    module = importlib.util.module_from_spec(spec)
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
    if "## Compatibility Matrix" not in matrix:
        print("FAIL: docs/PLATFORM-COMPATIBILITY.md has no '## Compatibility Matrix' section")
        return 1
    matrix_section = matrix.split("## Compatibility Matrix", 1)[1].split("\n## ", 1)[0]
    rows: dict[str, tuple[str, str]] = {}
    for line in matrix_section.splitlines():
        match = re.match(
            r"^\|\s*`([a-z0-9-]+)`[^|]*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|",
            line,
        )
        if match:
            if match.group(1) in rows:
                problems.append(f"duplicate compatibility matrix row: '{match.group(1)}'")
            rows[match.group(1)] = (match.group(3), line)

    expected_platforms = [*tool.PLATFORMS, "chatgpt"]
    for platform in sorted(set(rows) - set(expected_platforms)):
        problems.append(f"unknown platform row in compatibility matrix: '{platform}'")
    if "chatgpt" in rows and rows["chatgpt"][0] != "Importable":
        problems.append("platform 'chatgpt': status must stay 'Importable' (manual import only)")
    for platform in expected_platforms:
        if platform not in rows:
            problems.append(f"platform '{platform}' is missing from PLATFORM-COMPATIBILITY.md")
    for platform, spec in tool.PLATFORMS.items():
        if platform not in rows:
            continue
        status, _ = rows[platform]
        if status != spec["status"]:
            problems.append(
                f"platform '{platform}': status '{spec['status']}' does not match compatibility row '{status}'"
            )
    for platform, (status, row) in rows.items():
        if status not in ALLOWED_STATUSES:
            problems.append(f"platform '{platform}': unknown status label '{status}'")
        if "Tested" in row and "Not tested" not in row and "not been tested" not in row:
            problems.append(f"platform '{platform}': row claims 'Tested' without evidence")

    # Matrix rows must name the tool's export target; export table modes and
    # .gitignore must agree with the registry.
    for platform, spec in tool.PLATFORMS.items():
        if platform in rows and spec["mode"] == "copy" and f"`{spec['target']}/`" not in rows[platform][1] and f"`{spec['target']}" not in rows[platform][1]:
            problems.append(
                f"platform '{platform}': matrix row does not mention export target {spec['target']}/"
            )

    # Parse the Export Targets table and compare mode + target path against
    # the registry; a wrong mode or target in the docs must fail.
    if "## Export Targets" not in matrix:
        problems.append("docs/PLATFORM-COMPATIBILITY.md has no '## Export Targets' section")
        export_section = ""
    else:
        export_section = matrix.split("## Export Targets", 1)[1].split("\n## ", 1)[0]
    export_rows: dict[str, tuple[str, str]] = {}
    for line in export_section.splitlines():
        match = re.match(
            r"^\|\s*(?:`([a-z0-9-]+)`|(ChatGPT[^|]*?))\s*\|\s*([a-z]+)\s*\|\s*([^|]+?)\s*\|",
            line,
        )
        if not match:
            continue
        key = match.group(1) or "chatgpt"
        if key in export_rows:
            problems.append(f"duplicate export-targets row: '{key}'")
        export_rows[key] = (match.group(3), match.group(4))
    for platform in sorted(set(export_rows) - set(expected_platforms)):
        problems.append(f"unknown platform row in export targets table: '{platform}'")
    if "chatgpt" not in export_rows:
        problems.append("export targets table is missing the ChatGPT manual-import row")
    elif export_rows["chatgpt"][0] != "manual":
        problems.append(
            f"platform 'chatgpt': export mode '{export_rows['chatgpt'][0]}' != 'manual'"
        )
    for platform, spec in tool.PLATFORMS.items():
        if platform not in export_rows:
            problems.append(f"platform '{platform}' is missing from the export targets table")
            continue
        mode, output = export_rows[platform]
        if mode != spec["mode"]:
            problems.append(
                f"platform '{platform}': export mode '{mode}' != registry mode '{spec['mode']}'"
            )
        if spec["mode"] == "copy" and output.strip().strip("`") != spec["target"] + "/":
            problems.append(
                f"platform '{platform}': export target '{output.strip()}' "
                f"!= registry target '{spec['target']}/'"
            )
        elif spec["mode"] == "package" and (
            f"{spec['target']}/" not in output or f"-{tool.VERSION}.zip" not in output
        ):
            problems.append(
                f"platform '{platform}': package output '{output.strip()}' does not name "
                f"'{spec['target']}/...-{tool.VERSION}.zip'"
            )
        elif spec["mode"] == "native" and f"`{spec['target']}/`" not in output:
            problems.append(
                f"platform '{platform}': native export row does not name '{spec['target']}/'"
            )
    gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8") if (REPO_ROOT / ".gitignore").is_file() else ""
    for platform, spec in tool.PLATFORMS.items():
        if spec["mode"] == "copy" and f"{spec['target']}/" not in gitignore:
            problems.append(f".gitignore does not cover export target {spec['target']}/ ({platform})")

    # Check README platform table stays aligned with the compatibility matrix.
    readme_text = README_PATH.read_text(encoding="utf-8")
    if "## Supported Platforms" not in readme_text:
        problems.append("README.md has no '## Supported Platforms' section")
        readme_section = ""
    else:
        readme_section = readme_text.split("## Supported Platforms", 1)[1].split("\n## ", 1)[0]
    if re.search(r"(?i)runtime[- ]tested|tested on (claude|codex|cursor|copilot|gemini)", readme_text):
        problems.append("README.md claims runtime testing; update runtime-results.md evidence first")
    readme_rows: dict[str, str] = {}
    for line in readme_section.splitlines():
        if line.startswith("| ") and not line.startswith("| Platform") and not line.startswith("|---"):
            cols = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cols) == 3:
                readme_rows[cols[0]] = cols[2]
    if len(readme_rows) != len(expected_platforms):
        problems.append(
            f"README.md Supported Platforms has {len(readme_rows)} rows; expected {len(expected_platforms)}"
        )
    for label, status in readme_rows.items():
        if status not in ALLOWED_STATUSES:
            problems.append(f"README.md platform '{label}': unexpected status label '{status}'")
        key = README_PLATFORM_KEYS.get(label)
        if not key:
            problems.append(f"README.md platform '{label}': unmapped platform label in check_compatibility.py")
        elif key in rows and status != rows[key][0]:
            problems.append(
                f"README.md platform '{label}': status '{status}' differs from matrix status '{rows[key][0]}'"
            )
    if set(README_PLATFORM_KEYS) != set(readme_rows):
        missing_rm = sorted(set(README_PLATFORM_KEYS) - set(readme_rows))
        if missing_rm:
            problems.append(f"README.md Supported Platforms is missing rows: {missing_rm}")

    # Check CATALOG.md lists every canonical skill with matching frontmatter description.
    catalog_text = CATALOG_PATH.read_text(encoding="utf-8")
    catalog_skills = set(re.findall(r"^## `(naab-[a-z0-9-]+)`\s*$", catalog_text, re.MULTILINE))
    canonical_skills = {info["name"] for info in infos}
    if catalog_skills != canonical_skills:
        missing_cat = sorted(canonical_skills - catalog_skills)
        extra_cat = sorted(catalog_skills - canonical_skills)
        if missing_cat:
            problems.append(f"CATALOG.md is missing canonical skills: {missing_cat}")
        if extra_cat:
            problems.append(f"CATALOG.md lists unknown skills: {extra_cat}")
    for info in infos:
        name = info["name"]
        m = re.search(rf"## `{re.escape(name)}`.*?- \*\*Description:\*\* (.+)", catalog_text, re.DOTALL)
        if not m:
            problems.append(f"CATALOG.md is missing Description for '{name}'")
            continue
        cat_desc = m.group(1).splitlines()[0].strip()
        if cat_desc != info["meta"]["description"]:
            problems.append(f"CATALOG.md description differs from SKILL.md for '{name}'")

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
        f"PASS: {len(expected_platforms)} platforms documented ({len(tool.PLATFORMS)} in tool registry + chatgpt); "
        f"{checked} export/package checks matched the canonical source byte for byte."
    )
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError, ValueError):
            _stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
