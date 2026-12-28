# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Data models for the NaaB Skills evaluation and benchmarking engine."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class SkillDoc:
    """Canonical Skill loaded from `.agents/skills/<name>/`."""

    name: str
    description: str
    body: str
    body_bytes: int
    body_lines: int
    references: dict[str, str] = field(default_factory=dict)
    path: str = ""


@dataclass
class RoutingDecision:
    """Explainable Skill routing result produced by the repository router."""

    primary: str | None
    supporting: list[str] = field(default_factory=list)
    selected: list[str] = field(default_factory=list)
    scores: dict[str, float] = field(default_factory=dict)
    reasons: dict[str, list[str]] = field(default_factory=dict)
    ambiguous: bool = False
    conflict_notes: list[str] = field(default_factory=list)
    suggested_references: dict[str, list[str]] = field(default_factory=dict)
    evaluation_context: str = "repository-router"
    confidence: float = 0.0
    detected_language: str = "en"
    stage: str = "deterministic"
    semantic_used: bool = False
    fallback_reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class EvalCase:
    """Structured evaluation scenario covering activation, routing, refs, or behavior."""

    id: str
    skill: str
    category: str  # positive, negative, boundary, behavioral, reference, adversarial
    prompt: str
    expected_activate: bool
    expected_primary: str | None = None
    expected_supporting: list[str] = field(default_factory=list)
    supporting_specified: bool = False  # False = dataset did not constrain supporting set
    forbidden_skills: list[str] = field(default_factory=list)
    expected_references: list[str] = field(default_factory=list)
    forbidden_references: list[str] = field(default_factory=list)
    required_elements: list[str] = field(default_factory=list)
    forbidden_patterns: list[str] = field(default_factory=list)
    workflow_markers: list[str] = field(default_factory=list)
    uncertainty_expected: bool = False
    safety_critical: bool = False
    notes: str = ""
    fixture_response: dict[str, Any] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ProviderResponse:
    """Normalized output returned by an offline fixture or live model adapter."""

    text: str
    provider: str
    model: str
    activated_skills: list[str] = field(default_factory=list)
    used_references: list[str] = field(default_factory=list)
    latency_ms: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0
    raw_metadata: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


@dataclass
class CaseResult:
    """Evaluation outcome for a single test case."""

    case_id: str
    skill: str
    category: str
    execution_mode: str  # offline | live
    evaluation_context: str  # repository-router | platform-runtime | manual-skill-supplied
    provider: str
    model: str
    expected: dict[str, Any]
    actual: dict[str, Any]
    scores: dict[str, float | None]
    passed: bool
    safety_critical: bool = False
    failure_reasons: list[str] = field(default_factory=list)
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class EvalRun:
    """Complete evaluation run persisted as machine-readable JSON."""

    run_id: str
    timestamp: str
    repo_version: str
    git_commit: str
    execution_mode: str
    evaluation_context: str
    provider: str
    model: str
    judge_model: str | None
    dataset_path: str
    dataset_sha256: str
    summary: dict[str, Any]
    per_skill: dict[str, dict[str, Any]]
    results: list[dict[str, Any]]
    errors: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RegressionPolicy:
    """Configurable thresholds controlling version-to-version regression flags."""

    max_activation_precision_drop: float = 0.05
    max_activation_recall_drop: float = 0.05
    max_task_completion_drop: float = 0.05
    max_reference_utilization_drop: float = 0.10
    max_instruction_adherence_drop: float = 0.05
    max_routing_accuracy_drop: float = 0.05
    max_overall_score_drop: float = 0.03
    minor_fluctuation_tolerance: float = 0.02
    min_cases_for_comparison: int = 5
    block_on_critical_safety_failure: bool = True
    flag_newly_failing_cases: bool = True
    rationale: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
