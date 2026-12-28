#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Structural validation test for the NaaB Skills repository.

Runs the canonical validator and checks repository-level expectations that go
beyond a single skill (skill inventory, reference counts, section coverage).
"""

from __future__ import annotations

import contextlib
import importlib.util
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOL_PATH = REPO_ROOT / "tools" / "naab-skills.py"

EXPECTED_SKILLS = {
    "naab-security",
    "naab-software-engineering",
    "naab-infrastructure-devops",
    "naab-ai-agent-engineering",
    "naab-testing-quality",
    "naab-research-analysis",
    "naab-documentation",
    "naab-data-automation",
    "naab-productivity-management",
}


def load_tool():
    spec = importlib.util.spec_from_file_location("naab_skills_tool", TOOL_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def main() -> int:
    tool = load_tool()
    infos, errors = tool.validate_all(REPO_ROOT / ".agents" / "skills")
    problems = list(errors)

    names = {info["name"] for info in infos}
    missing = EXPECTED_SKILLS - names
    extra = names - EXPECTED_SKILLS
    if missing:
        problems.append(f"missing expected skills: {sorted(missing)}")
    if extra:
        problems.append(f"unexpected skills: {sorted(extra)}")

    # CATALOG descriptions must match SKILL.md frontmatter verbatim; even a
    # one-word drift fails.
    catalog_path = REPO_ROOT / "CATALOG.md"
    catalog_text = catalog_path.read_text(encoding="utf-8") if catalog_path.is_file() else ""
    catalog_descriptions = {}
    for section in re.split(r"^## `", catalog_text, flags=re.MULTILINE)[1:]:
        name_match = re.match(r"(naab-[a-z0-9-]+)`", section)
        desc_match = re.search(r"^- \*\*Description:\*\* (.+)$", section, re.MULTILINE)
        if name_match and desc_match:
            catalog_descriptions[name_match.group(1)] = desc_match.group(1).strip()
    for info in infos:
        catalog_desc = catalog_descriptions.get(info["name"])
        if catalog_desc is None:
            problems.append(f"CATALOG.md: missing Description for '{info['name']}'")
        elif catalog_desc != info["meta"]["description"].strip():
            problems.append(
                f"CATALOG.md: description for '{info['name']}' differs from SKILL.md frontmatter"
            )

    for info in infos:
        if len(info["references"]) < 3:
            problems.append(f"{info['name']}: expected at least 3 references, found {len(info['references'])}")
        if info.get("body_lines", 0) < 80:
            problems.append(f"{info['name']}: SKILL.md body is too short ({info.get('body_lines', 0)} lines)")

    if problems:
        print(f"FAIL: {len(problems)} problem(s)")
        for p in problems:
            print(f"  - {p}")
        return 1

    refs = sum(len(i["references"]) for i in infos)
    print(f"PASS: {len(infos)} skills validated, {refs} references, all required sections present.")
    for info in infos:
        print(
            f"  {info['name']}: {info['body_lines']} lines, "
            f"{info['body_bytes']} bytes, {len(info['references'])} references"
        )
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError, ValueError):
            _stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
