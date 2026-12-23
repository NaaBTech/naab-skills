#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Zero-dependency SPDX/REUSE metadata checker.

Complements the official `reuse lint` CLI (which is optional and not required
to be installed in CI). Verifies that every tracked-style repository file has
either explicit SPDX copyright/license headers or a matching `REUSE.toml` rule,
and that every referenced SPDX license text exists in `LICENSES/`.
"""

from __future__ import annotations

import fnmatch
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
REUSE_TOML = REPO_ROOT / "REUSE.toml"
LICENSES_DIR = REPO_ROOT / "LICENSES"
IGNORED_PARTS = {".git", "__pycache__", ".freebuff", ".ruff_cache", ".pytest_cache", "dist"}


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
        m_p = re.match(r'^path\s*=\s*"([^"]+)"$', s)
        if m_p:
            cur_path = m_p.group(1)
        m_l = re.match(r'^SPDX-License-Identifier\s*=\s*"([^"]+)"$', s)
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
        if rel.startswith("LICENSES/"):
            continue
        checked += 1
        try:
            head = "\n".join(path.read_text(encoding="utf-8").splitlines()[:5])
        except UnicodeDecodeError:
            head = ""
        has_copy = "SPDX-FileCopyrightText:" in head
        m_lic = re.search(r"SPDX-License-Identifier:\s*(\S+)", head)
        if has_copy and m_lic:
            used_licenses.add(m_lic.group(1))
            continue
        matched_lic = next(
            (lic for pat, lic in annotations if _matches_reuse_glob(rel, pat)),
            None,
        )
        if matched_lic:
            used_licenses.add(matched_lic)
            continue
        problems.append(f"{rel}: missing SPDX header and not covered by REUSE.toml")

    for lic in sorted(used_licenses):
        if lic not in available_licenses:
            problems.append(f"SPDX license '{lic}' has no corresponding text file in LICENSES/{lic}.txt")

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
    sys.exit(main())
