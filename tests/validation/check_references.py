#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Reference integrity and standalone-SKILL.md checks.

Checks all reference files for existence, linking quality, path resolution,
duplication, and that references are only mentioned in the References section
of the parent SKILL.md (so the main file stays independently usable).
"""

from __future__ import annotations

import contextlib
import hashlib
import os
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SKILLS_ROOT = REPO_ROOT / ".agents" / "skills"
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
# References must stay self-contained: no external URLs in any form
# (standalone parity with the validator/security scan).
EXTERNAL_URL_RE = re.compile(
    r"(?:https?|ftp|file)://|\]\(\s*//|\bwww\.[A-Za-z0-9-]+\.[A-Za-z]{2,}",
    re.IGNORECASE,
)


def shingles(text: str, size: int = 5) -> set[tuple[str, ...]]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {tuple(words[i : i + size]) for i in range(max(0, len(words) - size + 1))}


DELIM_RE = re.compile(r"^---(?:[ \t]+#.*|[ \t]*)$")


def is_link_or_junction(path: Path) -> bool:
    if path.is_symlink():
        return True
    is_junction = getattr(path, "is_junction", None)
    if is_junction and is_junction():
        return True
    if os.name == "nt":
        try:
            attrs = os.lstat(path).st_file_attributes  # type: ignore[attr-defined]
            if attrs & 0x400:  # FILE_ATTRIBUTE_REPARSE_POINT
                return True
        except (OSError, AttributeError):
            pass
    return False


def strip_frontmatter(text: str) -> str:
    if text.startswith("\ufeff"):
        text = text[1:]
    lines = text.splitlines()
    if lines and DELIM_RE.match(lines[0]):
        for i in range(1, len(lines)):
            if DELIM_RE.match(lines[i]):
                return "\n".join(lines[i + 1 :])
    return text


def split_references_section(body: str) -> tuple[str, str] | None:
    """Split body at the real '## References' heading outside fenced code blocks."""
    in_fence = False
    lines = body.splitlines()
    for i, line in enumerate(lines):
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if not in_fence and re.match(r"^## +References\s*$", line):
            return "\n".join(lines[:i]), "\n".join(lines[i + 1 :])
    return None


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
    ref_infos: list[dict] = []
    for skill_dir in sorted(
        p
        for p in SKILLS_ROOT.iterdir()
        if p.is_dir() and not p.name.startswith(".") and not is_link_or_junction(p)
    ):
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            problems.append(f"{skill_dir.name}: missing SKILL.md")
            continue
        body = strip_frontmatter(skill_md.read_text(encoding="utf-8"))
        split = split_references_section(body)
        if split is None:
            problems.append(f"{skill_dir.name}: missing '## References' section")
            continue
        before_refs, refs_section = split

        linked = {}
        for text, target in LINK_RE.findall(refs_section):
            target = target.split("#", 1)[0].strip()
            if target.startswith("<") and ">" in target:
                target = target[1:target.index(">")].strip()
            else:
                target = re.split(r'\s+["\']', target, maxsplit=1)[0].strip()
            if target.startswith("./"):
                target = target[2:]
            if target.startswith("references/"):
                linked[target] = (text.strip(), refs_section)
                if not re.search(re.escape(target) + r"[^\n]*\bRead\b", refs_section):
                    problems.append(f"{skill_dir.name}: link to {target} has no 'Read ...' guidance")
                if len(text.strip()) < 8:
                    problems.append(f"{skill_dir.name}: link text for {target} is not descriptive")
                if not has_exact_case_file(skill_dir, target):
                    problems.append(f"{skill_dir.name}: link target case or path does not exist: {target}")

        # Ignore fenced code examples when scanning for early mentions.
        _in_fence = False
        _before_lines = []
        for _line in before_refs.splitlines():
            if _line.lstrip().startswith(("```", "~~~")):
                _in_fence = not _in_fence
                continue
            if not _in_fence:
                _before_lines.append(_line)
        before_refs = "\n".join(_before_lines)
        for _text, target in LINK_RE.findall(before_refs):
            _t = target.strip()
            if _t.startswith("./"):
                _t = _t[2:]
            if _t.startswith("references/"):
                problems.append(
                    f"{skill_dir.name}: reference {target} is mentioned before the References section; "
                    "the main file should stay usable alone"
                )
        for bare in re.findall(r"(?<![\w/.-])references/[A-Za-z0-9._-]+\.md", before_refs):
            problems.append(
                f"{skill_dir.name}: reference path {bare} is mentioned before the References section; "
                "the main file should stay usable alone"
            )

        ref_dir = skill_dir / "references"
        files = (
            sorted(f for f in ref_dir.glob("*.md") if not is_link_or_junction(f))
            if ref_dir.is_dir() and not is_link_or_junction(ref_dir)
            else []
        )
        rel_names = {f"references/{f.name}" for f in files}
        for missing in sorted(set(linked) - rel_names):
            problems.append(f"{skill_dir.name}: linked reference does not exist: {missing}")
        for extra in sorted(rel_names - set(linked)):
            problems.append(f"{skill_dir.name}: reference file is not linked from SKILL.md: {extra}")

        for f in files:
            text = f.read_text(encoding="utf-8")
            lines = text.splitlines()
            rel = f.relative_to(REPO_ROOT).as_posix()
            if len(lines) < 30 or len(text.encode("utf-8")) < 1500:
                problems.append(f"{rel}: reference is too small to add real depth ({len(lines)} lines)")
            if not lines or not lines[0].startswith("# "):
                problems.append(f"{rel}: reference must start with a level-1 heading")
            if "Read this" not in text[:400]:
                problems.append(f"{rel}: reference should open with a short 'Read this ...' scope note")
            if f.name == "SKILL.md":
                problems.append(f"{rel}: reference must not be named SKILL.md")
            for line_no, line in enumerate(lines, 1):
                if EXTERNAL_URL_RE.search(line):
                    problems.append(f"{rel}:{line_no}: external URL in reference content")
            for _, target in LINK_RE.findall(text):
                target = target.strip().split("#", 1)[0]
                if target and not target.lower().startswith(("http://", "https://", "mailto:")):
                    resolved = (f.parent / target).resolve()
                    try:
                        resolved.relative_to(skill_dir.resolve())
                    except ValueError:
                        problems.append(f"{rel}: local link escapes skill directory: {target}")
                        continue
                    if not resolved.is_file() or not has_exact_case_file(f.parent, target):
                        problems.append(f"{rel}: broken local link: {target}")
            ref_infos.append(
                {
                    "skill": skill_dir.name,
                    "rel": rel,
                    "lines": len(lines),
                    "bytes": len(text.encode("utf-8")),
                    "sha": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                    "shingles": shingles(text),
                }
            )

    # Exact duplicates and near duplicates across all references.
    seen: dict[str, str] = {}
    for info in ref_infos:
        if info["sha"] in seen:
            problems.append(f"duplicate reference content: {info['rel']} == {seen[info['sha']]}")
        seen[info["sha"]] = info["rel"]
    for i, a in enumerate(ref_infos):
        for b in ref_infos[i + 1 :]:
            union = a["shingles"] | b["shingles"]
            if not union:
                continue
            similarity = len(a["shingles"] & b["shingles"]) / len(union)
            if similarity > 0.5:
                problems.append(
                    f"near-duplicate references ({similarity:.0%} shingle overlap): {a['rel']} and {b['rel']}"
                )

    if problems:
        print(f"FAIL: {len(problems)} reference problem(s)")
        for p in problems:
            print(f"  - {p}")
        return 1
    total_lines = sum(i["lines"] for i in ref_infos)
    print(
        f"PASS: {len(ref_infos)} references exist, are linked with guidance, resolve locally, "
        f"are not duplicated, and main SKILL.md files link references only in References ({total_lines} lines total)."
    )
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError, ValueError):
            _stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
