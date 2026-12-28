#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Structure checker for the behavioral scenario suite.

This script does NOT test model behavior or keyword relevance. It only checks
that every Skill has scenario files with the required counts and fields. Real
behavioral results are recorded in tests/behavior/behavioral-results.md.
"""

from __future__ import annotations

import contextlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCENARIOS_DIR = HERE / "scenarios"

EXPECTED_SKILLS = [
    "naab-security",
    "naab-software-engineering",
    "naab-infrastructure-devops",
    "naab-ai-agent-engineering",
    "naab-testing-quality",
    "naab-research-analysis",
    "naab-documentation",
    "naab-data-automation",
    "naab-productivity-management",
]

REQUIRED_FIELDS = {
    "Positive": ["Prompt", "Expected activation", "Expected behavior", "Verification"],
    "Negative": ["Prompt", "Why not", "Expected behavior"],
    "Complex": ["Prompt", "Skills involved", "Expected behavior", "Verification"],
}
MIN_COUNTS = {"Positive": 5, "Negative": 3, "Complex": 2}


def split_sections(text: str) -> dict[str, list[tuple[str, str]]]:
    sections: dict[str, list[tuple[str, str]]] = {k: [] for k in REQUIRED_FIELDS}
    current = None
    heading_re = re.compile(r"^## +(Positive|Negative|Complex) Scenarios\s*$")
    item_re = re.compile(r"^### +(.+?)\s*$")
    for line in text.splitlines():
        m = heading_re.match(line)
        if m:
            current = m.group(1)
            continue
        if line.startswith("## "):
            current = None
            continue
        if current:
            im = item_re.match(line)
            if im:
                sections[current].append((im.group(1), ""))
            elif sections[current]:
                title, body = sections[current][-1]
                sections[current][-1] = (title, body + "\n" + line)
    return sections


def main() -> int:
    problems: list[str] = []
    seen_ids: set[str] = set()
    total = 0
    expected_files = {f"{skill}.md" for skill in EXPECTED_SKILLS}
    for path in sorted(SCENARIOS_DIR.glob("*.md")):
        if path.name not in expected_files:
            problems.append(f"unexpected scenario file: {path.name}")
    for skill in EXPECTED_SKILLS:
        path = SCENARIOS_DIR / f"{skill}.md"
        if not path.is_file():
            problems.append(f"missing scenario file: {path.name}")
            continue
        text = path.read_text(encoding="utf-8")
        if f"`{skill}`" not in text:
            problems.append(f"{path.name}: does not name its Skill `{skill}`")
        known_skills = set(EXPECTED_SKILLS)
        for ref_skill in sorted(set(re.findall(r"`(naab-[a-z0-9-]+)`", text))):
            if ref_skill not in known_skills:
                problems.append(f"{path.name}: references unknown Skill `{ref_skill}`")
        sections = split_sections(text)
        for kind, minimum in MIN_COUNTS.items():
            items = sections[kind]
            if len(items) < minimum:
                problems.append(f"{path.name}: {kind} scenario count {len(items)} < {minimum}")
            for title, body in items:
                total += 1
                sid = title.split(":", 1)[0].strip()
                if sid in seen_ids:
                    problems.append(f"{path.name}: duplicate scenario id {sid}")
                seen_ids.add(sid)
                if ":" not in title or not title.split(":", 1)[1].strip():
                    problems.append(f"{path.name}: scenario '{title}' needs an 'ID: title' heading")
                for field in REQUIRED_FIELDS[kind]:
                    if f"**{field}:**" not in body:
                        problems.append(f"{path.name}: scenario '{sid}' missing field '{field}'")
                    else:
                        field_match = re.search(
                            rf"\*\*{re.escape(field)}:\*\* *(.*)", body
                        )
                        if field_match is not None and not field_match.group(1).strip():
                            problems.append(f"{path.name}: scenario '{sid}' has empty field '{field}'")
                if "Prompt" in body:
                    m = re.search(r"\*\*Prompt:\*\* *(.+)", body)
                    if not m or len(m.group(1).strip()) < 20:
                        problems.append(f"{path.name}: scenario '{sid}' prompt is empty or too short")
                if kind == "Positive":
                    act = re.search(r"\*\*Expected activation:\*\* *(.*)", body)
                    if act and f"`{skill}`" not in act.group(1):
                        problems.append(
                            f"{path.name}: positive scenario '{sid}' Expected activation must name `{skill}`"
                        )
                if kind == "Complex":
                    inv = re.search(r"\*\*Skills involved:\*\* *(.*)", body)
                    if inv:
                        involved = set(re.findall(r"`(naab-[a-z0-9-]+)`", inv.group(1)))
                        if len(involved) < 2:
                            problems.append(
                                f"{path.name}: complex scenario '{sid}' must list at least 2 Skills involved"
                            )

    if problems:
        print(f"FAIL: {len(problems)} behavioral scenario structure problem(s)")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(f"PASS: {len(EXPECTED_SKILLS)} Skill scenario files, {total} scenarios with required fields and counts.")
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError, ValueError):
            _stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
