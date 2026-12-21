#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Check local Markdown links in project docs and check no external links exist in canonical Skills."""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
DOC_FILES = [
    REPO_ROOT / "README.md",
    REPO_ROOT / "CATALOG.md",
    REPO_ROOT / "CONTRIBUTING.md",
    REPO_ROOT / "CHANGELOG.md",
    REPO_ROOT / "SECURITY.md",
    REPO_ROOT / "LICENSE",
    *sorted((REPO_ROOT / "docs").glob("*.md")),
    *sorted((REPO_ROOT / "tests").rglob("*.md")),
]


def has_exact_case_file(base: Path, rel_posix: str) -> bool:
    current = base.resolve()
    for part in [p for p in rel_posix.split("/") if p and p != "."]:
        if part == "..":
            current = current.parent
            continue
        try:
            if part not in {e.name for e in current.iterdir()}:
                return False
        except OSError:
            return False
        current = current / part
    return current.is_file()


def main() -> int:
    problems: list[str] = []
    checked = 0
    for path in DOC_FILES:
        if not path.is_file():
            problems.append(f"missing doc file: {path.name}")
            continue
        text = path.read_text(encoding="utf-8")
        for _, target in LINK_RE.findall(text):
            target = target.strip().split("#", 1)[0]
            if not target or target.lower().startswith(("http://", "https://", "mailto:")):
                continue
            checked += 1
            resolved = (path.parent / target).resolve()
            if not resolved.is_file():
                problems.append(f"{path.relative_to(REPO_ROOT).as_posix()}: broken local link: {target}")
            elif not has_exact_case_file(path.parent, target):
                problems.append(f"{path.relative_to(REPO_ROOT).as_posix()}: local link case mismatch: {target}")
            try:
                resolved.relative_to(REPO_ROOT)
            except ValueError:
                problems.append(f"{path.relative_to(REPO_ROOT).as_posix()}: link escapes repository: {target}")

    # Canonical Skills must not contain external URLs or non-portable scheme links.
    for skill_file in sorted((REPO_ROOT / ".agents" / "skills").rglob("*.md")):
        text = skill_file.read_text(encoding="utf-8")
        for i, line in enumerate(text.splitlines(), 1):
            if re.search(r"(?:https?|ftp|file)://", line, re.IGNORECASE):
                problems.append(
                    f"{skill_file.relative_to(REPO_ROOT).as_posix()}:{i}: external URL in canonical Skill content"
                )
            for _, target in LINK_RE.findall(line):
                if target.strip().startswith("//"):
                    problems.append(
                        f"{skill_file.relative_to(REPO_ROOT).as_posix()}:{i}: protocol-relative link in canonical Skill content"
                    )

    if problems:
        print(f"FAIL: {len(problems)} link problem(s)")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(f"PASS: {checked} local documentation links resolve; no external URLs in canonical Skills.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
