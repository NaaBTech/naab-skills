#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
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
    "LicenseRef-NaaB-Tech-Brand-Asset": (300, ("NaaB Tech", "All rights reserved", "trademark")),
}
ALLOWED_COPYRIGHTS = {
    "2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors",
    "2026 NaaB Tech <https://naabtech.ir>",
}


def expected_license(rel: str) -> str:
    """License split from LICENSE/README: Apache for code, CC-BY for content,
    reserved brand-asset terms for NaaB Tech logos."""
    if rel.startswith("docs/assets/brand/"):
        return "LicenseRef-NaaB-Tech-Brand-Asset"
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


# Only these annotation paths are part of the licensing design; a new
# broad annotation (e.g. docs/**) must be a deliberate, reviewed change
# here, not a silent way to drop per-file headers.
ALLOWED_ANNOTATION_PATHS = {
    ".agents/skills/**",
    "docs/assets/**",
    "docs/assets/brand/**",
    "tests/activation/cases.json",
    "tests/eval/**",
    "VERSION",
    ".claude-plugin/marketplace.json",
}


def _parse_reuse_annotations(
    text: str,
) -> tuple[list[tuple[str, str, str | None]], list[str]]:
    """Minimal strict parser for `REUSE.toml` `[[annotations]]` entries.

    Returns ((path, license, copyright) triples, problems). Malformed or
    incomplete annotations are problems, never silently dropped.
    """
    triples: list[tuple[str, str, str | None]] = []
    problems: list[str] = []
    cur: dict[str, str] | None = None

    def flush() -> None:
        if cur is None:
            return
        for key in ("path", "SPDX-License-Identifier", "SPDX-FileCopyrightText"):
            if key not in cur:
                problems.append(f"REUSE.toml annotation missing {key}: {cur!r}")
        expected_prec = "override" if cur.get("path") == "docs/assets/brand/**" else "aggregate"
        if cur.get("precedence") != expected_prec:
            problems.append(
                f"REUSE.toml annotation {cur.get('path')!r}: precedence must be "
                f"{expected_prec!r}, got {cur.get('precedence')!r}"
            )
        if cur.get("path") not in ALLOWED_ANNOTATION_PATHS:
            problems.append(
                f"REUSE.toml annotation path {cur.get('path')!r} is not an "
                "allowed annotation path"
            )
        if "path" in cur and "SPDX-License-Identifier" in cur:
            triples.append(
                (cur["path"], cur["SPDX-License-Identifier"],
                 cur.get("SPDX-FileCopyrightText"))
            )

    for line in text.splitlines():
        s = line.strip()
        if s == "[[annotations]]":
            flush()
            cur = {}
            continue
        if cur is None:
            continue
        m = re.match(r'''^([A-Za-z-]+)\s*=\s*["']([^"']*)["']$''', s)
        if not m:
            if s and not s.startswith("#"):
                problems.append(f"REUSE.toml: unparseable annotation line {s!r}")
            continue
        if m.group(1) in cur:
            problems.append(f"REUSE.toml annotation: duplicate key {m.group(1)!r}")
        cur[m.group(1)] = m.group(2)
    flush()
    return triples, problems


def _matches_reuse_glob(rel: str, pattern: str) -> bool:
    if pattern.endswith("/**"):
        prefix = pattern[:-3].rstrip("/") + "/"
        return rel.startswith(prefix)
    # fnmatch's * crosses '/', which would let docs/* cover docs/sub/x.md;
    # require the same number of path segments for non-** patterns.
    if rel.count("/") != pattern.count("/"):
        return False
    return fnmatch.fnmatch(rel, pattern)


def main() -> int:
    problems: list[str] = []
    if not REUSE_TOML.is_file():
        print("FAIL: missing REUSE.toml")
        return 1
    annotations, annotation_problems = _parse_reuse_annotations(
        REUSE_TOML.read_text(encoding="utf-8")
    )
    problems.extend(annotation_problems)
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
            full_text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            full_text = ""
        head = "\n".join(full_text.splitlines()[:10])
        expected = expected_license(rel)
        # Every SPDX tag anywhere in the file must be canonical, not just
        # the first header pair: an extra wrong holder/license line later
        # in the body (or in an annotation-covered file) is drift.
        # REUSE-IgnoreStart
        for m in re.finditer(
            r"SPDX-FileCopyrightText:\s*(.+?)\s*(?:-->)?\s*$",
            full_text, re.MULTILINE,
        ):
            value = m.group(1).strip().strip('\"').rstrip(",")
            # Checker/tooling source contains the tag inside regexes and
            # string literals (REUSE-Ignore regions); those are not headers.
            if "\\" in value or value.endswith('":') or "{" in value:
                continue
            if value not in ALLOWED_COPYRIGHTS:
                problems.append(
                    f"{rel}: unexpected copyright holder {value!r}"
                )
        for m in re.finditer(
            r"SPDX-License-Identifier:\s*([^\s\"']+(?:\s+(?:AND|OR)\s+[^\s\"']+)*)",
            full_text,
        ):
            value = m.group(1).strip()
            if "\\" in value or "{" in value or value.startswith("["):
                continue
            if value != expected:
                problems.append(
                    f"{rel}: license {value!r} != expected {expected!r} (license split)"
                )
        m_copy = re.search(
            r"^(?:#|<!--)\s*SPDX-FileCopyrightText:\s*(.+?)\s*(?:-->)?\s*$",
            head, re.MULTILINE,
        )
        m_lic = re.search(
            r"^(?:#|<!--)\s*SPDX-License-Identifier:\s*([A-Za-z0-9.+-]+)\s*(?:-->)?\s*$",
            head, re.MULTILINE,
        )
        # REUSE-IgnoreEnd
        if m_copy and m_lic:
            used_licenses.add(expected)
            continue
        # More specific REUSE.toml annotations (e.g. docs/assets/brand/**
        # with precedence="override") must win over broader ones like
        # docs/assets/**.
        matched_lic = next(
            (lic for pat, lic, _copy in sorted(annotations, key=lambda a: len(a[0]), reverse=True)
             if _matches_reuse_glob(rel, pat)),
            None,
        )
        if matched_lic:
            if matched_lic != expected:
                problems.append(f"{rel}: REUSE.toml license {matched_lic!r} != expected {expected!r}")
            used_licenses.add(matched_lic)
            continue
        problems.append(f"{rel}: missing SPDX header and not covered by REUSE.toml")

    # Every annotation must name an allowed copyright holder and match at
    # least one real file; a stale path (e.g. a deleted manifest) or a
    # doctored holder must not pass silently.
    all_rels = [
        path.relative_to(REPO_ROOT).as_posix()
        for path in REPO_ROOT.rglob("*")
        if path.is_file()
        and not any(part in IGNORED_PARTS for part in path.parts)
        and not path.relative_to(REPO_ROOT).as_posix().startswith("LICENSES/")
        and not path.relative_to(REPO_ROOT).as_posix().startswith(IGNORED_PREFIXES)
    ]
    # Ignored export trees must actually be gitignored, or a force-added
    # file there would be invisible to every checker.
    gitignore = REPO_ROOT / ".gitignore"
    gitignore_text = gitignore.read_text(encoding="utf-8") if gitignore.is_file() else ""
    for prefix in IGNORED_PREFIXES:
        if prefix.rstrip("/") not in gitignore_text:
            problems.append(f".gitignore does not cover ignored prefix {prefix!r}")
    for pat, _lic, copy_text in annotations:
        if copy_text is None or copy_text.strip() not in ALLOWED_COPYRIGHTS:
            problems.append(
                f"REUSE.toml annotation {pat!r}: unexpected copyright holder {copy_text!r}"
            )
        if not any(_matches_reuse_glob(rel, pat) for rel in all_rels):
            problems.append(f"REUSE.toml annotation {pat!r}: matches no file in the repository")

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
