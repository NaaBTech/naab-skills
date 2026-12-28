#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Activation test data checker for NaaB Skills.

The cases file holds positive and negative prompts per skill. This script
checks coverage and runs a deterministic lexical relevance check between each
prompt and the skill description. Real model activation tests remain a manual
step (see tests/behavior/scenarios.md).
"""

from __future__ import annotations

import contextlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
CASES_PATH = HERE / "cases.json"
SKILLS_ROOT = REPO_ROOT / ".agents" / "skills"

STOPWORDS = {
    "about", "after", "also", "and", "are", "before", "build", "building", "when",
    "with", "that", "this", "from", "into", "their", "they", "them", "then", "than",
    "your", "yours", "have", "has", "should", "would", "could", "need", "needs",
    "provide", "provides", "guidance", "comprehensive", "expert", "use", "used",
    "using", "only", "what", "which", "will", "must", "each", "other",
    "review", "reviewing", "work", "workflows", "task", "tasks", "project", "projects",
}


def tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if len(w) >= 4 and w not in STOPWORDS}


def load_descriptions() -> dict[str, str]:
    import importlib.util

    spec = importlib.util.spec_from_file_location("naab_tool", REPO_ROOT / "tools" / "naab-skills.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    infos, errors = module.validate_all(SKILLS_ROOT)
    if errors:
        raise SystemExit("Canonical skills are invalid; run validate first.")
    return {i["name"]: i["meta"]["description"] for i in infos}


def main() -> int:
    def _no_duplicates(pairs: list) -> dict:
        obj: dict = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate JSON key {key!r}")
            obj[key] = value
        return obj

    cases = json.loads(
        CASES_PATH.read_text(encoding="utf-8"), object_pairs_hook=_no_duplicates
    )
    descriptions = load_descriptions()
    problems: list[str] = []
    stats = {"positive": 0, "negative": 0}
    seen_prompts: dict[str, str] = {}

    extra_top = set(cases) - {"description", "skills"}
    if extra_top:
        problems.append(f"unexpected top-level keys in cases.json: {sorted(extra_top)}")
    if not isinstance(cases.get("skills"), dict):
        problems.append("cases.json 'skills' must be an object")
        print(f"FAIL: {len(problems)} problem(s)")
        for p in problems:
            print(f"  - {p}")
        return 1

    for skill, payload in cases["skills"].items():
        if skill not in descriptions:
            problems.append(f"cases reference unknown skill: {skill}")
            continue
        if not isinstance(payload, dict):
            problems.append(f"{skill}: payload must be an object")
            continue
        extra_keys = set(payload) - {"positive", "negative"}
        if extra_keys:
            problems.append(f"{skill}: unexpected keys in cases.json: {sorted(extra_keys)}")
        desc_tokens = tokens(descriptions[skill])
        positives = payload.get("positive", [])
        negatives = payload.get("negative", [])
        if len(positives) < 3:
            problems.append(f"{skill}: needs at least 3 positive cases")
        if len(negatives) < 3:
            problems.append(f"{skill}: needs at least 3 negative cases")
        for kind, prompts in (("positive", positives), ("negative", negatives)):
            for prompt in prompts:
                if not isinstance(prompt, str) or not prompt.strip():
                    problems.append(f"{skill}: empty or non-string {kind} prompt")
                    continue
                norm = prompt.strip().lower()
                if norm in seen_prompts:
                    problems.append(
                        f"{skill}: duplicate {kind} prompt (already in {seen_prompts[norm]}): {prompt!r}"
                    )
                seen_prompts[norm] = f"{skill}/{kind}"
                stats[kind] += 1
                overlap = tokens(prompt) & desc_tokens
                if kind == "positive" and len(overlap) < 2:
                    problems.append(f"{skill}: positive prompt has weak description overlap: {prompt!r}")
                if kind == "negative" and len(overlap) > 1:
                    problems.append(
                        f"{skill}: negative prompt overlaps description too much ({sorted(overlap)}): {prompt!r}"
                    )

    missing = set(descriptions) - set(cases["skills"])
    if missing:
        problems.append(f"skills without activation cases: {sorted(missing)}")

    if problems:
        print(f"FAIL: {len(problems)} problem(s)")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(
        f"PASS: activation cases cover {len(cases['skills'])} skills "
        f"({stats['positive']} positive, {stats['negative']} negative prompts)."
    )
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError, ValueError):
            _stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
