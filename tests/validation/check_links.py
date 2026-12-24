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
    *sorted((REPO_ROOT / "docs").rglob("*.md")),
    *sorted((REPO_ROOT / "tests").rglob("*.md")),
    *sorted((REPO_ROOT / ".github").rglob("*.md")),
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


def _slug(heading: str) -> str:
    slug = re.sub(r"[^a-z0-9 \-]", "", heading.strip().lower())
    return re.sub(r"\s+", "-", slug)


def _anchors(path: Path) -> set[str]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return set()
    return {_slug(m.group(1)) for m in re.finditer(r"^#{1,6}\s+(.+?)\s*#*\s*$", text, re.MULTILINE)}


def _clean_target(raw: str) -> str:
    target = raw.strip()
    if target.startswith("<") and ">" in target:
        return target[1:target.index(">")].strip()
    return re.split(r'\s+["\']', target, maxsplit=1)[0].strip()


def main() -> int:
    problems: list[str] = []
    checked = 0
    for path in DOC_FILES:
        if not path.is_file():
            problems.append(f"missing doc file: {path.name}")
            continue
        text = path.read_text(encoding="utf-8")
        raw_targets = [t for _, t in LINK_RE.findall(text)]
        raw_targets += re.findall(r"^\[[^\]]+\]:\s*(\S+)", text, re.MULTILINE)
        for raw_target in raw_targets:
            cleaned = _clean_target(raw_target)
            target, _, anchor = cleaned.partition("#")
            if cleaned.lower().startswith(("http://", "https://", "mailto:")):
                continue
            if not target and anchor:
                checked += 1
                if anchor.lower() not in _anchors(path):
                    problems.append(f"{path.relative_to(REPO_ROOT).as_posix()}: broken anchor: #{anchor}")
                continue
            if not target:
                continue
            checked += 1
            resolved = (path.parent / target).resolve()
            if resolved.is_dir():
                pass  # directory links are valid on GitHub
            elif not resolved.is_file():
                problems.append(f"{path.relative_to(REPO_ROOT).as_posix()}: broken local link: {target}")
            elif not has_exact_case_file(path.parent, target):
                problems.append(f"{path.relative_to(REPO_ROOT).as_posix()}: local link case mismatch: {target}")
            elif anchor and resolved.suffix == ".md" and anchor.lower() not in _anchors(resolved):
                problems.append(f"{path.relative_to(REPO_ROOT).as_posix()}: broken anchor: {target}#{anchor}")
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
