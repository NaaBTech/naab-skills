#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Zero-dependency SPDX/REUSE metadata checker.

Complements the official `reuse lint` CLI (which runs in the `reuse` job of
`.github/workflows/validate.yml`). Verifies that every tracked-style repository
file has either explicit SPDX copyright/license headers or a matching
`REUSE.toml` rule, and that every referenced SPDX license text exists in
`LICENSES/`.
"""

from __future__ import annotations

import contextlib
import fnmatch
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
REUSE_TOML = REPO_ROOT / "REUSE.toml"
LICENSES_DIR = REPO_ROOT / "LICENSES"
IGNORED_PARTS = {".git", "__pycache__", ".freebuff", ".ruff_cache", ".pytest_cache", "dist"}
# Generated platform export copies (gitignored) are not canonical sources.
# Keep in sync with the generated-export entries in .gitignore.
IGNORED_PREFIXES = (
    ".claude/skills/", ".opencode/skills/", ".cursor/skills/", ".cursor/rules/",
    ".github/skills/", ".gemini/skills/", ".cline/skills/", ".roo/skills/",
    ".devin/skills/", ".continue/skills/", ".codex/skills/", ".windsurf/skills/",
    ".clinerules/skills/", ".freebuff/",
)
# Sanity floor for license texts: a gutted or placeholder LICENSES file must
# fail even though it exists. (minimum bytes, required key phrases)
LICENSE_TEXT_CHECKS = {
    "Apache-2.0": (5000, ("Apache License", "Version 2.0", "TERMS AND CONDITIONS")),
    "CC-BY-4.0": (5000, ("Attribution 4.0 International", "Creative Commons")),
}
ALLOWED_COPYRIGHTS = {
    "2026 NaaB Skills contributors",
    "2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors",
}


def expected_license(rel: str) -> str:
    """License split from LICENSE/README: Apache for code, CC-BY for content."""
    if rel.startswith(".agents/skills/"):
        return "CC-BY-4.0"
    if rel.startswith(("tools/", ".github/")):
        return "Apache-2.0"
    if rel.startswith("tests/") and rel.endswith(".py"):
        return "Apache-2.0"
    if rel in ("tests/activation/cases.json", "VERSION", "REUSE.toml",
               ".gitignore", ".gitattributes", ".editorconfig",
               ".claude-plugin/marketplace.json"):
        return "Apache-2.0"
    if rel.startswith("tests/eval/") and rel.endswith(".json"):
        return "Apache-2.0"
    return "CC-BY-4.0"


def _parse_reuse_annotations(text: str) -> list[tuple[str, str]]:
    """Minimal parser for `REUSE.toml` `[[annotations]]` path + license pairs."""
    pairs: list[tuple[str, str]] = []
    cur_path: str | None = None
    cur_lic: str | None = None
    for line in text.splitlines():
        s = line.strip()
        if s == "[[annotations]]":
            if cur_path and cur_lic:
                pairs.append((cur_path, cur_lic))
            cur_path = None
            cur_lic = None
            continue
        m_p = re.match(r'''^path\s*=\s*["']([^"']+)["']$''', s)
        if m_p:
            cur_path = m_p.group(1)
        m_l = re.match(r'''^SPDX-License-Identifier\s*=\s*["']([^"']+)["']$''', s)
        if m_l:
            cur_lic = m_l.group(1)
    if cur_path and cur_lic:
        pairs.append((cur_path, cur_lic))
    return pairs


def _matches_reuse_glob(rel: str, pattern: str) -> bool:
    if pattern.endswith("/**"):
        prefix = pattern[:-3].rstrip("/") + "/"
        return rel.startswith(prefix)
    return fnmatch.fnmatch(rel, pattern)


def main() -> int:
    problems: list[str] = []
    if not REUSE_TOML.is_file():
        print("FAIL: missing REUSE.toml")
        return 1
    annotations = _parse_reuse_annotations(REUSE_TOML.read_text(encoding="utf-8"))
    if not annotations:
        problems.append("REUSE.toml has no parseable [[annotations]] entries")

    available_licenses = {p.stem for p in LICENSES_DIR.glob("*.txt")} if LICENSES_DIR.is_dir() else set()
    used_licenses: set[str] = set()
    checked = 0

    for path in sorted(REPO_ROOT.rglob("*")):
        if any(part in IGNORED_PARTS for part in path.parts) or path.is_dir():
            continue
        rel = path.relative_to(REPO_ROOT).as_posix()
        if rel.startswith("LICENSES/") or rel.startswith(IGNORED_PREFIXES):
            continue
        checked += 1
        try:
            head = "\n".join(path.read_text(encoding="utf-8").splitlines()[:10])
        except UnicodeDecodeError:
            head = ""
        # REUSE-IgnoreStart
        m_copy = re.search(r"SPDX-FileCopyrightText:\s*(.+?)\s*(?:-->)?\s*$", head, re.MULTILINE)
        m_lic = re.search(r"SPDX-License-Identifier:\s*([A-Za-z0-9.+-]+(?:\s+(?:AND|OR)\s+[A-Za-z0-9.+-]+)*)", head)
        # REUSE-IgnoreEnd
        expected = expected_license(rel)
        if m_copy and m_lic:
            if m_copy.group(1).strip() not in ALLOWED_COPYRIGHTS:
                problems.append(f"{rel}: unexpected copyright holder {m_copy.group(1).strip()!r}")
            if m_lic.group(1).strip() != expected:
                problems.append(f"{rel}: license {m_lic.group(1).strip()!r} != expected {expected!r} (license split)")
            used_licenses.add(expected)
            continue
        matched_lic = next(
            (lic for pat, lic in annotations if _matches_reuse_glob(rel, pat)),
            None,
        )
        if matched_lic:
            if matched_lic != expected:
                problems.append(f"{rel}: REUSE.toml license {matched_lic!r} != expected {expected!r}")
            used_licenses.add(matched_lic)
            continue
        problems.append(f"{rel}: missing SPDX header and not covered by REUSE.toml")

    for lic in sorted(used_licenses):
        if lic not in available_licenses:
            problems.append(f"SPDX license '{lic}' has no corresponding text file in LICENSES/{lic}.txt")

    for lic in sorted(available_licenses):
        lic_path = LICENSES_DIR / f"{lic}.txt"
        lic_text = lic_path.read_text(encoding="utf-8", errors="replace")
        min_bytes, phrases = LICENSE_TEXT_CHECKS.get(lic, (1000, ()))
        if len(lic_text.encode("utf-8")) < min_bytes:
            problems.append(
                f"LICENSES/{lic}.txt: license text is only "
                f"{len(lic_text.encode('utf-8'))} bytes (< {min_bytes}); gutted or placeholder?"
            )
        for phrase in phrases:
            if phrase not in lic_text:
                problems.append(f"LICENSES/{lic}.txt: missing key phrase {phrase!r}")

    if problems:
        print(f"FAIL: {len(problems)} SPDX/REUSE problem(s):")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(
        f"PASS: {checked} files carry SPDX headers or REUSE.toml coverage; "
        f"licenses verified in LICENSES/: {sorted(used_licenses)}."
    )
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError, ValueError):
            _stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
