#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Check local Markdown links in project docs and check no external links exist in canonical Skills."""

from __future__ import annotations

import contextlib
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
    """GitHub-style heading slug: lowercase, strip inline Markdown, keep
    letters (including non-ASCII), digits, spaces, hyphens, underscores."""
    text = heading.strip().lower()
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("`", "").replace("*", "").replace("~", "")
    text = "".join(ch for ch in text if ch.isalnum() or ch in " -_")
    return re.sub(r"\s", "-", text)


def _anchors(path: Path) -> set[str]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return set()
    anchors: set[str] = set()
    counts: dict[str, int] = {}
    fence_char = ""
    fence_len = 0
    for line in lines:
        fence_match = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if fence_char:
            if (
                fence_match
                and fence_match.group(1)[0] == fence_char
                and len(fence_match.group(1)) >= fence_len
                and not line[fence_match.end():].strip()
            ):
                fence_char = ""
            continue
        if fence_match:
            fence_char = fence_match.group(1)[0]
            fence_len = len(fence_match.group(1))
            continue
        m = re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", line)
        if not m:
            continue
        base = _slug(m.group(1))
        seen = counts.get(base, 0)
        counts[base] = seen + 1
        anchors.add(base if seen == 0 else f"{base}-{seen}")
    return anchors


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
        raw_targets += re.findall(
            r"<a\s[^>]*href\s*=\s*[\"']([^\"']+)[\"']", text, re.IGNORECASE
        )
        # HTML image references (README logo <picture>/<img>) are local
        # files too; a renamed logo must fail here, not render broken.
        raw_targets += re.findall(
            r"<(?:img|source)\s[^>]*\bsrc\s*=\s*[\"']([^\"']+)[\"']",
            text, re.IGNORECASE,
        )
        for srcset in re.findall(
            r"<(?:img|source)\s[^>]*\bsrcset\s*=\s*[\"']([^\"']+)[\"']",
            text, re.IGNORECASE,
        ):
            raw_targets += [
                candidate.strip().split()[0]
                for candidate in srcset.split(",")
                if candidate.strip()
            ]
        raw_targets += re.findall(
            r"<([A-Za-z0-9_./-]+\.(?:md|py|json|toml|yml|yaml|txt))>", text
        )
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
                if anchor:
                    problems.append(
                        f"{path.relative_to(REPO_ROOT).as_posix()}: "
                        f"anchor on directory link: {target}#{anchor}"
                    )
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
        # Backticked repo-relative paths are documentation references too:
        # `docs/NOPE.md` must not pass just because it is not a []() link.
        # CHANGELOG.md is exempt (it records historical paths).
        if path.name != "CHANGELOG.md":
            for m in re.finditer(
                r"`((?:\.agents|\.github|\.claude-plugin|docs|tests|tools)/[\w./-]+"
                r"\.(?:md|py|json|toml|yml|yaml|txt))`", text
            ):
                rel = m.group(1)
                # "no custom `.github/workflows/codeql.yml` is committed"
                # names an intentionally absent file.
                line_start = text.rfind("\n", 0, m.start()) + 1
                if re.search(r"\bno (?:custom )?$", text[line_start:m.start()]):
                    continue
                checked += 1
                if not has_exact_case_file(REPO_ROOT, rel):
                    problems.append(
                        f"{path.relative_to(REPO_ROOT).as_posix()}: "
                        f"backticked path does not exist: {rel}"
                    )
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
    for _stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError, ValueError):
            _stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
