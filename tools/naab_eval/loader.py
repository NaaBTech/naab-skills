# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Skill discovery, frontmatter reuse, and evaluation dataset loading."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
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
DEFAULT_HELDOUT_PATH = REPO_ROOT / "tests" / "eval" / "routing_heldout.json"
DEFAULT_POLICY_PATH = REPO_ROOT / "tests" / "eval" / "regression_policy.json"

ALLOWED_CATEGORIES = frozenset(
    {"positive", "negative", "boundary", "behavioral", "reference", "adversarial"}
)

# Dataset prompts are capped so routing/evaluation cost stays bounded and a
# huge prompt cannot smuggle unscored intent past the router's own cap
# (router.route_prompt scores at most the first MAX_PROMPT_CHARS chars).
MAX_PROMPT_CHARS = 20000
# Dataset regexes are complexity-checked; cap their length too so a huge
# pattern cannot slow down the chunked evaluator scans.
MAX_REGEX_CHARS = 500
# Dataset/policy/baseline JSON files are small; cap reads so a hostile or
# accidental huge file cannot exhaust memory before validation runs.
MAX_JSON_BYTES = 10 * 1024 * 1024


def strict_json_loads(text: str, source: str) -> Any:
    """json.loads that rejects duplicate object keys.

    Bare json.loads silently keeps the last duplicate, so a policy file
    with two ``max_overall_score_drop`` values would quietly use the
    second. Datasets, policies, and baselines must be unambiguous.
    """
    def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        obj: dict[str, Any] = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"{source}: duplicate JSON key {key!r}")
            obj[key] = value
        return obj

    if len(text.encode("utf-8")) > MAX_JSON_BYTES:
        raise ValueError(f"{source}: JSON file exceeds {MAX_JSON_BYTES} bytes")
    def _no_constants(name: str) -> Any:
        raise ValueError(f"{source}: non-standard JSON constant {name}")

    try:
        return json.loads(
            text, object_pairs_hook=_no_duplicates, parse_constant=_no_constants
        )
    except RecursionError:
        raise ValueError(f"{source}: JSON nesting is too deep") from None


def read_json_text(path: Path) -> str:
    """Read a JSON file with the size cap enforced before reading it all."""
    if path.stat().st_size > MAX_JSON_BYTES:
        raise ValueError(f"{path}: JSON file exceeds {MAX_JSON_BYTES} bytes")
    return path.read_text(encoding="utf-8")


def _has_control_chars(value: str) -> bool:
    return any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value)


def regex_safety_problem(pat: str) -> str | None:
    """Return a problem string for empty / catastrophic-backtracking regexes.

    Rejects empty patterns and any quantified group whose content contains
    alternation, a quantifier, or a nested group -- e.g. ``(a|aa)+``,
    ``(a|a?)+``, ``((a+))+``, ``(a{2,})+``, ``(a|aa)*``.  Unquantified
    alternation groups such as ``(foo|bar)`` and quantified plain groups
    such as ``(abc)+`` remain allowed.
    """
    if not pat.strip():
        return "regex must not be empty"
    # Repeated unbounded quantifiers (a*a*a*b, .*.*.*x, [a-z]+[a-z]+...)
    # backtrack exponentially even without quantified groups, and
    # backreferences defeat the chunked scan's cost bound.
    if re.search(r"\\[1-9]", pat):
        return "backreference (catastrophic backtracking risk)"
    unbounded = len(re.findall(r"(?<!\\)(?:[*+]|\{\d+,\})", pat))
    if unbounded >= 3:
        return "three or more unbounded quantifiers (catastrophic backtracking risk)"
    # Stack of [has_alternation, has_quantifier, has_nested_group] per group.
    stack: list[list[bool]] = []
    i, n = 0, len(pat)
    while i < n:
        ch = pat[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "[":
            # Skip character class (handling []...] and [^]...] literals).
            i += 1
            if i < n and pat[i] == "^":
                i += 1
            if i < n and pat[i] == "]":
                i += 1
            while i < n and pat[i] != "]":
                if pat[i] == "\\":
                    i += 1
                i += 1
            i += 1
            continue
        if ch == "(":
            if stack:
                stack[-1][2] = True
            # Consume group prefixes: (?: (?= (?! (?<= (?<! (?P<name> (?#..)
            # and inline-flag groups (?i) / (?i:...).
            if pat.startswith("(?#", i):
                end = pat.find(")", i)
                i = n if end == -1 else end + 1
                continue
            if pat.startswith("(?P<", i):
                end = pat.find(">", i)
                if end == -1:
                    return "unterminated group name"
                stack.append([False, False, False])
                i = end + 1
                continue
            if pat.startswith("(?", i):
                j = i + 2
                while j < n and (pat[j].isalpha() or pat[j] in "-:<=!"):
                    if pat[j] == ":":
                        break
                    j += 1
                if j < n and pat[j] == ":":
                    stack.append([False, False, False])
                    i = j + 1
                    continue
                if j < n and pat[j] == ")":
                    i = j + 1  # inline flags only, not a group
                    continue
                # (?= (?! (?<= (?<! lookarounds: still a group for nesting.
                stack.append([False, False, False])
                i = j
                continue
            stack.append([False, False, False])
            i += 1
            continue
        if ch == ")":
            if not stack:
                i += 1
                continue
            has_alt, has_quant, has_nested = stack.pop()
            # Is this group itself quantified?
            j = i + 1
            quantified = False
            if (j < n and pat[j] in "+*?") or (
                j < n and pat[j] == "{" and re.match(r"\{\d*(,\d*)?\}", pat[j:])
            ):
                quantified = True
            if quantified and (has_alt or has_quant or has_nested):
                return (
                    "quantified group containing alternation, a quantifier, "
                    "or a nested group (catastrophic backtracking risk)"
                )
            if quantified and stack:
                stack[-1][1] = True
            i += 1
            continue
        if ch == "|" and stack:
            stack[-1][0] = True
        elif ch in "+*?" and stack:
            # '?' right after a quantifier/group is a lazy marker, still a
            # quantifier for safety purposes inside an enclosing group.
            stack[-1][1] = True
        elif ch == "{" and stack and re.match(r"\{\d*(,\d*)?\}", pat[i:]):
            stack[-1][1] = True
        i += 1
    return None


def _load_canonical_tool() -> Any:
    spec = importlib.util.spec_from_file_location("naab_skills_canonical_tool", TOOL_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load canonical tool from {TOOL_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_output(repo_root: Path, *args: str) -> str | None:
    try:
        res = subprocess.run(
            ["git", *args],
            cwd=repo_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if res.returncode != 0:
        return None
    return res.stdout.strip()


def current_git_commit(repo_root: Path = REPO_ROOT) -> str:
    """Provenance for eval runs, without overclaiming.

    Returns "unknown" unless ``repo_root`` is itself the git worktree root
    (a parent repository's HEAD does not describe this tree). A dirty
    working tree is marked "-dirty" because the run used uncommitted
    content, not the named commit alone. Mirrors `tools/build_release.py`.
    """
    toplevel = _git_output(repo_root, "rev-parse", "--show-toplevel")
    if not toplevel:
        return "unknown"
    if os.path.normcase(str(Path(toplevel).resolve())) != os.path.normcase(
        str(repo_root.resolve())
    ):
        return "unknown"
    head = _git_output(repo_root, "rev-parse", "--short=12", "HEAD")
    if not head:
        return "unknown"
    status = _git_output(repo_root, "status", "--porcelain")
    if status is None:
        return "unknown"
    return head + "-dirty" if status else head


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
    allowed = {"id", "skill", "category", "prompt", "expected_activate", "expected_primary",
               "expected_supporting", "forbidden_skills", "expected_references",
               "forbidden_references", "required_elements", "forbidden_patterns",
               "workflow_markers", "uncertainty_expected", "safety_critical", "notes",
               "fixture_response", "tags"}
    for key in sorted(set(raw) - allowed):
        problems.append(f"{cid}: unknown field '{key}'")
    for bool_field in ("uncertainty_expected", "safety_critical"):
        if bool_field in raw and not isinstance(raw[bool_field], bool):
            problems.append(f"{cid}: '{bool_field}' must be a boolean")
    if "fixture_response" in raw and not isinstance(raw["fixture_response"], dict):
        problems.append(f"{cid}: 'fixture_response' must be an object")
    elif isinstance(raw.get("fixture_response"), dict):
        fx = raw["fixture_response"]
        if "text" in fx and not isinstance(fx["text"], str):
            problems.append(f"{cid}: 'fixture_response.text' must be a string")
        if "used_references" in fx and (
            not isinstance(fx["used_references"], list)
            or not all(isinstance(x, str) for x in fx["used_references"])
        ):
            problems.append(f"{cid}: 'fixture_response.used_references' must be a list of strings")
    if "notes" in raw and not isinstance(raw["notes"], str):
        problems.append(f"{cid}: 'notes' must be a string")
    for req in ("id", "skill", "category", "prompt", "expected_activate"):
        if req not in raw:
            problems.append(f"{cid}: missing required field '{req}'")
    if not isinstance(raw.get("id"), str) or not raw.get("id", "").strip():
        problems.append(f"{cid}: 'id' must be a non-empty string")
    elif _has_control_chars(raw["id"]):
        problems.append(f"{cid}: 'id' must not contain newline/control characters")
    cat = raw.get("category")
    if cat not in ALLOWED_CATEGORIES:
        problems.append(f"{cid}: invalid category '{cat}'; allowed: {sorted(ALLOWED_CATEGORIES)}")
    skill = raw.get("skill")
    if known_skills and skill != "none" and skill not in known_skills:
        problems.append(f"{cid}: unknown skill '{skill}'")
    if not isinstance(raw.get("prompt"), str) or len(raw.get("prompt", "").strip()) < 8:
        problems.append(f"{cid}: 'prompt' must be a string with at least 8 characters")
    elif len(raw["prompt"]) > MAX_PROMPT_CHARS:
        problems.append(f"{cid}: 'prompt' exceeds {MAX_PROMPT_CHARS} characters")
    if not isinstance(raw.get("expected_activate"), bool):
        problems.append(f"{cid}: 'expected_activate' must be a boolean")
    elif skill == "none" and raw.get("expected_activate") is True:
        problems.append(f"{cid}: skill='none' contradicts expected_activate=True")
    elif cat == "negative" and raw.get("expected_activate") is True:
        problems.append(f"{cid}: category='negative' contradicts expected_activate=True")
    elif cat in ("positive", "behavioral", "reference") and raw.get("expected_activate") is False:
        problems.append(f"{cid}: category='{cat}' contradicts expected_activate=False")
    primary = raw.get("expected_primary")
    if primary is not None and not isinstance(primary, str):
        problems.append(f"{cid}: 'expected_primary' must be a string or null")
    elif known_skills and primary is not None and primary not in known_skills:
        problems.append(f"{cid}: unknown expected_primary '{primary}'")
    _sup = raw.get("expected_supporting", [])
    _forb = raw.get("forbidden_skills", [])
    if isinstance(_sup, list) and isinstance(_forb, list):
        if len(_sup) != len(set(map(str, _sup))) or len(_forb) != len(set(map(str, _forb))):
            problems.append(f"{cid}: duplicate entries in supporting/forbidden lists")
        overlap = sorted(set(map(str, _sup)) & set(map(str, _forb)))
        if overlap:
            problems.append(f"{cid}: skills both expected-supporting and forbidden: {overlap}")
        if primary and primary in _forb:
            problems.append(f"{cid}: expected_primary is also forbidden")
        if primary and primary in _sup:
            problems.append(f"{cid}: expected_primary must not repeat in expected_supporting")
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
                    if len(pat) > MAX_REGEX_CHARS:
                        problems.append(f"{cid}: regex in '{regex_field}' exceeds {MAX_REGEX_CHARS} characters")
                        continue
                    try:
                        re.compile(pat)
                    except re.error as exc:
                        problems.append(f"{cid}: invalid regex '{pat}' in '{regex_field}': {exc}")
                    safety = regex_safety_problem(pat)
                    if safety:
                        problems.append(f"{cid}: unsafe regex '{pat}' in '{regex_field}': {safety}")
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
    """Load and validate evaluation cases from JSON.

    A ``skill_filter`` containing ``"none"`` selects the negative /
    no-activation cases (``skill == "none"`` or ``expected_activate`` false).
    """
    payload = strict_json_loads(read_json_text(cases_path), str(cases_path))
    if not isinstance(payload, dict) or not isinstance(payload.get("cases"), list):
        raise ValueError(f"{cases_path}: top-level object must contain a 'cases' list")
    if not payload["cases"]:
        raise ValueError(f"{cases_path}: 'cases' must not be empty")
    if str(payload.get("schema_version", "1.0")).split(".")[0] != "1":
        raise ValueError(f"{cases_path}: unsupported schema_version {payload.get('schema_version')!r}")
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
            supporting_specified="expected_supporting" in raw,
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
        if skill_filter and case.skill not in skill_filter and not (
            "none" in skill_filter and not case.expected_activate
        ):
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
    payload = strict_json_loads(read_json_text(routing_path), str(routing_path))
    if not isinstance(payload, dict) or not isinstance(payload.get("cases"), list):
        raise ValueError(f"{routing_path}: top-level object must contain a 'cases' list")
    if not payload["cases"]:
        raise ValueError(f"{routing_path}: 'cases' must not be empty")
    if str(payload.get("schema_version", "1.0")).split(".")[0] != "1":
        raise ValueError(f"{routing_path}: unsupported schema_version {payload.get('schema_version')!r}")
    known = set(skills) if skills is not None else set()
    problems: list[str] = []
    seen: set[str] = set()
    cases: list[dict[str, Any]] = []
    for raw in payload["cases"]:
        if not isinstance(raw, dict):
            problems.append("routing case must be an object")
            continue
        allowed_routing = {"id", "prompt", "expected_primary", "expected_supporting",
                           "forbidden_skills", "expect_ambiguous", "language",
                           "category", "notes"}
        for key in sorted(set(raw) - allowed_routing):
            problems.append(f"{raw.get('id', '<missing>')}: unknown field '{key}'")
        if not isinstance(raw.get("id"), str) or not raw["id"].strip():
            problems.append("routing case 'id' must be a non-empty string")
        elif _has_control_chars(raw["id"]):
            problems.append(f"{raw['id']}: 'id' must not contain newline/control characters")
        cid = str(raw.get("id", "<missing>"))
        if cid in seen:
            problems.append(f"duplicate routing case id: {cid}")
        seen.add(cid)
        for lf in ("expected_supporting", "forbidden_skills"):
            if not isinstance(raw.get(lf, []), list) or not all(isinstance(x, str) for x in raw.get(lf, [])):
                problems.append(f"{cid}: '{lf}' must be a list of strings")
        if "expect_ambiguous" in raw and not isinstance(raw["expect_ambiguous"], bool):
            problems.append(f"{cid}: 'expect_ambiguous' must be a boolean")
        if not isinstance(raw.get("prompt"), str) or not raw["prompt"].strip():
            problems.append(f"{cid}: missing prompt")
        elif len(raw["prompt"]) > MAX_PROMPT_CHARS:
            problems.append(f"{cid}: 'prompt' exceeds {MAX_PROMPT_CHARS} characters")
        primary = raw.get("expected_primary")
        if primary is not None and not isinstance(primary, str):
            problems.append(f"{cid}: 'expected_primary' must be a string or null")
        elif known and primary is not None and primary not in known:
            problems.append(f"{cid}: unknown expected_primary '{primary}'")
        _sup = raw.get("expected_supporting", [])
        _forb = raw.get("forbidden_skills", [])
        if isinstance(_sup, list) and isinstance(_forb, list):
            if len(_sup) != len(set(map(str, _sup))) or len(_forb) != len(set(map(str, _forb))):
                problems.append(f"{cid}: duplicate entries in supporting/forbidden lists")
            overlap = sorted(set(map(str, _sup)) & set(map(str, _forb)))
            if overlap:
                problems.append(f"{cid}: skills both expected-supporting and forbidden: {overlap}")
            if primary and primary in _sup:
                problems.append(f"{cid}: expected_primary must not repeat in expected_supporting")
            if primary and primary in _forb:
                problems.append(f"{cid}: expected_primary is also forbidden")
        for sk in raw.get("expected_supporting", []) if isinstance(raw.get("expected_supporting", []), list) else []:
            if known and sk not in known:
                problems.append(f"{cid}: unknown expected_supporting '{sk}'")
        for sk in raw.get("forbidden_skills", []) if isinstance(raw.get("forbidden_skills", []), list) else []:
            if known and sk not in known:
                problems.append(f"{cid}: unknown forbidden_skills '{sk}'")
        cases.append(raw)
    if problems:
        joined = "\n  - ".join(problems)
        raise ValueError(f"Routing dataset validation failed ({routing_path}):\n  - {joined}")
    return cases


def load_regression_policy(policy_path: Path = DEFAULT_POLICY_PATH) -> RegressionPolicy:
    """Load and validate regression policy thresholds from JSON.

    A missing file is an error: silently falling back to defaults would
    weaken the regression gate without anyone noticing.
    """
    if not policy_path.is_file():
        raise ValueError(f"regression policy not found: {policy_path}")
    raw = strict_json_loads(read_json_text(policy_path), str(policy_path))
    if not isinstance(raw, dict):
        raise ValueError(f"{policy_path}: policy must be a JSON object")
    defaults = RegressionPolicy()
    float_fields = (
        "max_activation_precision_drop", "max_activation_recall_drop",
        "max_task_completion_drop", "max_reference_utilization_drop",
        "max_instruction_adherence_drop", "max_routing_accuracy_drop",
        "max_overall_score_drop", "minor_fluctuation_tolerance",
    )
    allowed = set(float_fields) | {"min_cases_for_comparison",
        "block_on_critical_safety_failure", "flag_newly_failing_cases", "rationale"}
    unknown = sorted(set(raw) - allowed)
    if unknown:
        raise ValueError(f"{policy_path}: unknown policy field(s): {unknown}")
    values: dict[str, Any] = {}
    for field_name in float_fields:
        val = raw.get(field_name, getattr(defaults, field_name))
        if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val) or not (0.0 <= val <= 1.0):
            raise ValueError(f"{policy_path}: '{field_name}' must be a finite number in [0, 1], got {val!r}")
        values[field_name] = float(val)
    min_cases = raw.get("min_cases_for_comparison", defaults.min_cases_for_comparison)
    if isinstance(min_cases, bool) or not isinstance(min_cases, int) or min_cases < 1:
        raise ValueError(f"{policy_path}: 'min_cases_for_comparison' must be a positive integer")
    values["min_cases_for_comparison"] = min_cases
    for bool_field in ("block_on_critical_safety_failure", "flag_newly_failing_cases"):
        val = raw.get(bool_field, getattr(defaults, bool_field))
        if not isinstance(val, bool):
            raise ValueError(f"{policy_path}: '{bool_field}' must be a boolean, got {val!r}")
        values[bool_field] = val
    rationale = raw.get("rationale", {})
    if not isinstance(rationale, dict) or not all(isinstance(v, str) for v in rationale.values()):
        raise ValueError(f"{policy_path}: 'rationale' must be an object of strings")
    values["rationale"] = dict(rationale)
    return RegressionPolicy(**values)
