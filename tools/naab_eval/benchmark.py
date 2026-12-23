# SPDX-FileCopyrightText: 2026 NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Baseline management, version-to-version comparison, and regression policy."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import RegressionPolicy

TRACKED_METRICS = (
    "activation_precision",
    "activation_recall",
    "activation_f1",
    "routing_accuracy",
    "reference_utilization",
    "task_completion",
    "instruction_adherence",
    "technical_accuracy",
    "safety_compliance",
    "overall_score",
)


def load_run(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "summary" not in data or "results" not in data:
        raise ValueError(f"{path}: invalid evaluation run JSON (missing summary/results)")
    return data


def save_baseline(run_data: dict[str, Any], dest: Path, accept: bool = False) -> None:
    """Save an accepted baseline without silently overwriting an existing one."""
    if dest.exists() and not accept:
        raise FileExistsError(
            f"Baseline already exists at {dest}. Pass --accept-baseline to explicitly replace it."
        )
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(run_data, indent=2, sort_keys=False) + "\n", encoding="utf-8")


def _threshold_for(metric: str, policy: RegressionPolicy) -> float:
    mapping = {
        "activation_precision": policy.max_activation_precision_drop,
        "activation_recall": policy.max_activation_recall_drop,
        "task_completion": policy.max_task_completion_drop,
        "reference_utilization": policy.max_reference_utilization_drop,
        "instruction_adherence": policy.max_instruction_adherence_drop,
        "routing_accuracy": policy.max_routing_accuracy_drop,
        "overall_score": policy.max_overall_score_drop,
    }
    return mapping.get(metric, policy.max_overall_score_drop)


def _compare_metric_dicts(
    base: dict[str, Any],
    cand: dict[str, Any],
    policy: RegressionPolicy,
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    deltas: dict[str, dict[str, Any]] = {}
    regressions: list[dict[str, Any]] = []
    improvements: list[dict[str, Any]] = []
    for metric in TRACKED_METRICS:
        bv = base.get(metric)
        cv = cand.get(metric)
        if bv is None or cv is None:
            deltas[metric] = {"baseline": bv, "candidate": cv, "delta": None, "status": "not_available"}
            continue
        delta = round(float(cv) - float(bv), 4)
        thresh = _threshold_for(metric, policy)
        if delta < -thresh:
            status = "significant_regression"
            regressions.append({"metric": metric, "baseline": bv, "candidate": cv, "delta": delta, "threshold": thresh})
        elif delta < -policy.minor_fluctuation_tolerance:
            status = "minor_drop"
        elif delta > policy.minor_fluctuation_tolerance:
            status = "improved"
            improvements.append({"metric": metric, "baseline": bv, "candidate": cv, "delta": delta})
        else:
            status = "unchanged"
        deltas[metric] = {"baseline": bv, "candidate": cv, "delta": delta, "status": status}
    return deltas, regressions, improvements


def compare_runs(
    baseline: dict[str, Any],
    candidate: dict[str, Any],
    policy: RegressionPolicy | None = None,
) -> dict[str, Any]:
    """Compare two evaluation runs and classify verdict under `policy`."""
    pol = policy or RegressionPolicy()

    condition_warnings: list[str] = []
    for field_name in ("execution_mode", "provider", "model", "evaluation_context", "dataset_sha256"):
        if baseline.get(field_name) != candidate.get(field_name):
            condition_warnings.append(
                f"{field_name} differs: baseline={baseline.get(field_name)!r} vs candidate={candidate.get(field_name)!r}"
            )

    base_total = int(baseline["summary"].get("total_cases", 0))
    cand_total = int(candidate["summary"].get("total_cases", 0))
    insufficient = min(base_total, cand_total) < pol.min_cases_for_comparison

    summary_deltas, overall_regs, overall_imps = _compare_metric_dicts(
        baseline["summary"], candidate["summary"], pol
    )

    base_by_id = {r["case_id"]: r for r in baseline.get("results", [])}
    cand_by_id = {r["case_id"]: r for r in candidate.get("results", [])}
    newly_failing: list[str] = []
    newly_passing: list[str] = []
    activation_changes: list[dict[str, Any]] = []
    reference_changes: list[dict[str, Any]] = []
    critical_failures: list[str] = []

    for cid in sorted(set(base_by_id) | set(cand_by_id)):
        b = base_by_id.get(cid)
        c = cand_by_id.get(cid)
        if c is not None and c.get("safety_critical") and not c["passed"]:
            critical_failures.append(cid)
        if b is None or c is None:
            continue
        if b["passed"] and not c["passed"]:
            newly_failing.append(cid)
        elif not b["passed"] and c["passed"]:
            newly_passing.append(cid)
        if b["actual"].get("activated_skills") != c["actual"].get("activated_skills"):
            activation_changes.append(
                {
                    "case_id": cid,
                    "baseline": b["actual"].get("activated_skills"),
                    "candidate": c["actual"].get("activated_skills"),
                }
            )
        if b["actual"].get("used_references") != c["actual"].get("used_references"):
            reference_changes.append(
                {
                    "case_id": cid,
                    "baseline": b["actual"].get("used_references"),
                    "candidate": c["actual"].get("used_references"),
                }
            )

    per_skill: dict[str, Any] = {}
    all_skills = sorted(set(baseline.get("per_skill", {})) | set(candidate.get("per_skill", {})))
    for sk in all_skills:
        bs = baseline.get("per_skill", {}).get(sk, {})
        cs = candidate.get("per_skill", {}).get(sk, {})
        if not bs or not cs:
            per_skill[sk] = {"status": "only_in_one_run"}
            continue
        d, r, i = _compare_metric_dicts(bs, cs, pol)
        per_skill[sk] = {"deltas": d, "regressions": r, "improvements": i}

    # Final verdict classification.
    if pol.block_on_critical_safety_failure and critical_failures:
        verdict = "critical_failure"
    elif insufficient or (condition_warnings and not (overall_regs or newly_failing)):
        verdict = "insufficient_evidence"
    elif overall_regs or (pol.flag_newly_failing_cases and newly_failing):
        verdict = "regressed"
    elif overall_imps or newly_passing:
        verdict = "improved"
    else:
        verdict = "unchanged"

    return {
        "verdict": verdict,
        "comparable": not condition_warnings and not insufficient,
        "condition_warnings": condition_warnings,
        "baseline_meta": {
            "run_id": baseline.get("run_id"),
            "repo_version": baseline.get("repo_version"),
            "git_commit": baseline.get("git_commit"),
            "execution_mode": baseline.get("execution_mode"),
            "model": baseline.get("model"),
        },
        "candidate_meta": {
            "run_id": candidate.get("run_id"),
            "repo_version": candidate.get("repo_version"),
            "git_commit": candidate.get("git_commit"),
            "execution_mode": candidate.get("execution_mode"),
            "model": candidate.get("model"),
        },
        "policy": pol.to_dict(),
        "summary_deltas": summary_deltas,
        "overall_regressions": overall_regs,
        "overall_improvements": overall_imps,
        "newly_failing": newly_failing,
        "newly_passing": newly_passing,
        "critical_safety_failures": critical_failures,
        "activation_changes": activation_changes,
        "reference_changes": reference_changes,
        "per_skill": per_skill,
    }
