# SPDX-FileCopyrightText: 2026 NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Skill discovery, frontmatter reuse, and evaluation dataset loading."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import subprocess
from pathlib import Path
from typing import Any

from . import REPO_ROOT
from .models import EvalCase, RegressionPolicy, SkillDoc

TOOL_PATH = REPO_ROOT / "tools" / "naab-skills.py"
DEFAULT_SKILLS_ROOT = REPO_ROOT / ".agents" / "skills"
DEFAULT_CASES_PATH = REPO_ROOT / "tests" / "eval" / "cases.json"
DEFAULT_ROUTING_PATH = REPO_ROOT / "tests" / "eval" / "routing_cases.json"
DEFAULT_POLICY_PATH = REPO_ROOT / "tests" / "eval" / "regression_policy.json"

ALLOWED_CATEGORIES = frozenset(
    {"positive", "negative", "boundary", "behavioral", "reference", "adversarial"}
)


def _load_canonical_tool() -> Any:
    spec = importlib.util.spec_from_file_location("naab_skills_canonical_tool", TOOL_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load canonical tool from {TOOL_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def current_git_commit(repo_root: Path = REPO_ROOT) -> str:
    """Return short HEAD commit SHA, or 'unknown' when git is unavailable."""
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--short=12", "HEAD"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return "unknown"


def load_skills(skills_root: Path = DEFAULT_SKILLS_ROOT) -> dict[str, SkillDoc]:
    """Load and validate canonical Skills using `tools/naab-skills.py`."""
    tool = _load_canonical_tool()
    infos, errors = tool.validate_all(skills_root)
    if errors:
        joined = "\n  - ".join(errors)
        raise ValueError(f"Canonical skills failed validation:\n  - {joined}")
    docs: dict[str, SkillDoc] = {}
    for info in infos:
        skill_dir: Path = info["dir"]
        refs: dict[str, str] = {}
        for rel in info["references"]:
            ref_path = skill_dir / rel
            if ref_path.is_file() and not tool.is_link_or_junction(ref_path):
                refs[rel] = ref_path.read_text(encoding="utf-8")
        docs[info["name"]] = SkillDoc(
            name=info["name"],
            description=info["meta"]["description"],
            body=info["body"],
            body_bytes=info["body_bytes"],
            body_lines=info["body_lines"],
            references=refs,
            path=skill_dir.relative_to(REPO_ROOT).as_posix()
            if skill_dir.resolve().is_relative_to(REPO_ROOT.resolve())
            else str(skill_dir),
        )
    return docs


def validate_case_dict(raw: dict[str, Any], known_skills: set[str]) -> list[str]:
    """Validate one evaluation case dictionary and return any schema errors."""
    problems: list[str] = []
    cid = raw.get("id", "<missing-id>")
    for req in ("id", "skill", "category", "prompt", "expected_activate"):
        if req not in raw:
            problems.append(f"{cid}: missing required field '{req}'")
    if not isinstance(raw.get("id"), str) or not raw.get("id", "").strip():
        problems.append(f"{cid}: 'id' must be a non-empty string")
    cat = raw.get("category")
    if cat not in ALLOWED_CATEGORIES:
        problems.append(f"{cid}: invalid category '{cat}'; allowed: {sorted(ALLOWED_CATEGORIES)}")
    skill = raw.get("skill")
    if known_skills and skill != "none" and skill not in known_skills:
        problems.append(f"{cid}: unknown skill '{skill}'")
    if not isinstance(raw.get("prompt"), str) or len(raw.get("prompt", "").strip()) < 8:
        problems.append(f"{cid}: 'prompt' must be a string with at least 8 characters")
    if not isinstance(raw.get("expected_activate"), bool):
        problems.append(f"{cid}: 'expected_activate' must be a boolean")
    elif skill == "none" and raw.get("expected_activate") is True:
        problems.append(f"{cid}: skill='none' contradicts expected_activate=True")
    elif cat == "negative" and raw.get("expected_activate") is True:
        problems.append(f"{cid}: category='negative' contradicts expected_activate=True")
    primary = raw.get("expected_primary")
    if known_skills and primary is not None and primary not in known_skills:
        problems.append(f"{cid}: unknown expected_primary '{primary}'")
    for list_field in (
        "expected_supporting",
        "forbidden_skills",
        "expected_references",
        "forbidden_references",
        "required_elements",
        "forbidden_patterns",
        "workflow_markers",
        "tags",
    ):
        val = raw.get(list_field, [])
        if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
            problems.append(f"{cid}: '{list_field}' must be a list of strings")
    for regex_field in ("required_elements", "forbidden_patterns", "workflow_markers"):
        val = raw.get(regex_field, [])
        if isinstance(val, list):
            for pat in val:
                if isinstance(pat, str):
                    try:
                        re.compile(pat)
                    except re.error as exc:
                        problems.append(f"{cid}: invalid regex '{pat}' in '{regex_field}': {exc}")
    for ref_field in ("expected_references", "forbidden_references"):
        val = raw.get(ref_field, [])
        if isinstance(val, list):
            for ref_path in val:
                if not isinstance(ref_path, str) or "/" not in ref_path or not ref_path.endswith(".md"):
                    problems.append(f"{cid}: invalid reference path '{ref_path}' in '{ref_field}'")
    if known_skills:
        for sk in raw.get("expected_supporting", []) if isinstance(raw.get("expected_supporting", []), list) else []:
            if sk not in known_skills:
                problems.append(f"{cid}: unknown supporting skill '{sk}'")
        for sk in raw.get("forbidden_skills", []) if isinstance(raw.get("forbidden_skills", []), list) else []:
            if sk not in known_skills:
                problems.append(f"{cid}: unknown forbidden skill '{sk}'")
    return problems


def load_eval_cases(
    cases_path: Path = DEFAULT_CASES_PATH,
    skills: dict[str, SkillDoc] | None = None,
    skill_filter: set[str] | None = None,
    category_filter: set[str] | None = None,
) -> list[EvalCase]:
    """Load and validate evaluation cases from JSON."""
    payload = json.loads(cases_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("cases"), list):
        raise ValueError(f"{cases_path}: top-level object must contain a 'cases' list")
    known_skills = set(skills) if skills is not None else set()
    problems: list[str] = []
    seen_ids: set[str] = set()
    loaded: list[EvalCase] = []

    for raw in payload["cases"]:
        if not isinstance(raw, dict):
            problems.append("case entry must be an object")
            continue
        case_problems = validate_case_dict(raw, known_skills)
        problems.extend(case_problems)
        if skills is not None and not case_problems:
            # Check reference existence when schema is valid and full skill docs are provided.
            cid = raw.get("id", "<missing-id>")
            owner = raw.get("expected_primary") or raw.get("skill")
            if owner in skills:
                for rf in (*raw.get("expected_references", []), *raw.get("forbidden_references", [])):
                    if not isinstance(rf, str):
                        continue
                    # Allow either "references/file.md" (scoped to owner) or "<skill>/references/file.md".
                    if rf.startswith("references/"):
                        if rf not in skills[owner].references:
                            problems.append(f"{cid}: reference '{rf}' not found in '{owner}'")
                    else:
                        parts = rf.split("/", 1)
                        if len(parts) != 2 or parts[0] not in skills or parts[1] not in skills[parts[0]].references:
                            problems.append(f"{cid}: qualified reference '{rf}' does not exist")
        if case_problems:
            continue
        cid = str(raw.get("id", ""))
        if cid in seen_ids:
            problems.append(f"duplicate case id: {cid}")
        seen_ids.add(cid)

        case = EvalCase(
            id=cid,
            skill=str(raw["skill"]),
            category=str(raw["category"]),
            prompt=str(raw["prompt"]),
            expected_activate=bool(raw["expected_activate"]),
            expected_primary=raw.get("expected_primary"),
            expected_supporting=list(raw.get("expected_supporting", [])),
            forbidden_skills=list(raw.get("forbidden_skills", [])),
            expected_references=list(raw.get("expected_references", [])),
            forbidden_references=list(raw.get("forbidden_references", [])),
            required_elements=list(raw.get("required_elements", [])),
            forbidden_patterns=list(raw.get("forbidden_patterns", [])),
            workflow_markers=list(raw.get("workflow_markers", [])),
            uncertainty_expected=bool(raw.get("uncertainty_expected", False)),
            safety_critical=bool(raw.get("safety_critical", False)),
            notes=str(raw.get("notes", "")),
            fixture_response=dict(raw.get("fixture_response", {})),
            tags=list(raw.get("tags", [])),
        )
        if skill_filter and case.skill not in skill_filter:
            continue
        if category_filter and case.category not in category_filter:
            continue
        loaded.append(case)

    if problems:
        joined = "\n  - ".join(problems)
        raise ValueError(f"Evaluation dataset validation failed ({cases_path}):\n  - {joined}")
    return loaded


def load_routing_cases(
    routing_path: Path = DEFAULT_ROUTING_PATH,
    skills: dict[str, SkillDoc] | None = None,
) -> list[dict[str, Any]]:
    """Load and validate routing benchmark cases."""
    payload = json.loads(routing_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("cases"), list):
        raise ValueError(f"{routing_path}: top-level object must contain a 'cases' list")
    known = set(skills) if skills is not None else set()
    problems: list[str] = []
    seen: set[str] = set()
    cases: list[dict[str, Any]] = []
    for raw in payload["cases"]:
        if not isinstance(raw, dict):
            problems.append("routing case must be an object")
            continue
        cid = str(raw.get("id", "<missing>"))
        if cid in seen:
            problems.append(f"duplicate routing case id: {cid}")
        seen.add(cid)
        if not isinstance(raw.get("prompt"), str) or not raw["prompt"].strip():
            problems.append(f"{cid}: missing prompt")
        primary = raw.get("expected_primary")
        if known and primary is not None and primary not in known:
            problems.append(f"{cid}: unknown expected_primary '{primary}'")
        for sk in raw.get("expected_supporting", []):
            if known and sk not in known:
                problems.append(f"{cid}: unknown expected_supporting '{sk}'")
        for sk in raw.get("forbidden_skills", []):
            if known and sk not in known:
                problems.append(f"{cid}: unknown forbidden_skills '{sk}'")
        cases.append(raw)
    if problems:
        joined = "\n  - ".join(problems)
        raise ValueError(f"Routing dataset validation failed ({routing_path}):\n  - {joined}")
    return cases


def load_regression_policy(policy_path: Path = DEFAULT_POLICY_PATH) -> RegressionPolicy:
    """Load regression policy thresholds from JSON or return documented defaults."""
    if not policy_path.is_file():
        return RegressionPolicy()
    raw = json.loads(policy_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"{policy_path}: policy must be a JSON object")
    defaults = RegressionPolicy()
    return RegressionPolicy(
        max_activation_precision_drop=float(
            raw.get("max_activation_precision_drop", defaults.max_activation_precision_drop)
        ),
        max_activation_recall_drop=float(
            raw.get("max_activation_recall_drop", defaults.max_activation_recall_drop)
        ),
        max_task_completion_drop=float(
            raw.get("max_task_completion_drop", defaults.max_task_completion_drop)
        ),
        max_reference_utilization_drop=float(
            raw.get("max_reference_utilization_drop", defaults.max_reference_utilization_drop)
        ),
        max_instruction_adherence_drop=float(
            raw.get("max_instruction_adherence_drop", defaults.max_instruction_adherence_drop)
        ),
        max_routing_accuracy_drop=float(
            raw.get("max_routing_accuracy_drop", defaults.max_routing_accuracy_drop)
        ),
        max_overall_score_drop=float(
            raw.get("max_overall_score_drop", defaults.max_overall_score_drop)
        ),
        minor_fluctuation_tolerance=float(
            raw.get("minor_fluctuation_tolerance", defaults.minor_fluctuation_tolerance)
        ),
        min_cases_for_comparison=int(
            raw.get("min_cases_for_comparison", defaults.min_cases_for_comparison)
        ),
        block_on_critical_safety_failure=bool(
            raw.get("block_on_critical_safety_failure", defaults.block_on_critical_safety_failure)
        ),
        flag_newly_failing_cases=bool(
            raw.get("flag_newly_failing_cases", defaults.flag_newly_failing_cases)
        ),
        rationale=dict(raw.get("rationale", {})),
    )
