# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Aggregation and scoring engine for evaluation runs."""

from __future__ import annotations

from typing import Any


def _mean(values: list[float]) -> float | None:
    if not values:
        return None
    return round(sum(values) / len(values), 4)


def _activation_prf(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute activation Precision, Recall, and F1 over binary activation expectations.

    Aligns with `evaluate_activation()` by treating forbidden-skill hits as
    errors (FN on expected-positive cases, FP on expected-negative cases).
    Returns `None` for precision/recall/F1 when the denominator is zero.
    """
    tp = fp = fn = tn = 0
    for r in results:
        exp_act = bool(r["expected"].get("activate"))
        activated = set(r["actual"].get("activated_skills", []))
        forbidden = set(r["expected"].get("forbidden_skills", []))
        has_forbidden = bool(activated & forbidden)
        skill = r["skill"]
        if exp_act:
            exp_primary = r["expected"].get("primary") or skill
            hit = bool(activated) and (exp_primary == "none" or exp_primary in activated) and not has_forbidden
            if hit:
                tp += 1
            else:
                fn += 1
        else:
            # For skill-scoped negative cases, count FP if that skill or any forbidden skill activated.
            triggered = ((skill in activated) if skill != "none" else bool(activated)) or has_forbidden
            if triggered:
                fp += 1
            else:
                tn += 1

    precision: float | None = round(tp / (tp + fp), 4) if (tp + fp) > 0 else None
    recall: float | None = round(tp / (tp + fn), 4) if (tp + fn) > 0 else None
    if precision is not None and recall is not None and (precision + recall) > 0:
        f1: float | None = round(2 * precision * recall / (precision + recall), 4)
    elif (tp + fp + fn) > 0:
        f1 = 0.0
    else:
        f1 = None
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "activation_precision": precision,
        "activation_recall": recall,
        "activation_f1": f1,
    }


def _aggregate_subset(results: list[dict[str, Any]]) -> dict[str, Any]:
    prf = _activation_prf(results)
    metric_keys = (
        "routing_accuracy",
        "reference_utilization",
        "task_completion",
        "instruction_adherence",
        "technical_accuracy",
        "safety_compliance",
    )
    avgs: dict[str, float | None] = {}
    for key in metric_keys:
        vals = [
            float(r["scores"][key])
            for r in results
            if r["scores"].get(key) is not None
        ]
        avgs[key] = _mean(vals)

    # Composite overall score averages all available primary dimensions equally.
    components = [
        *[v for v in (prf["activation_f1"], *avgs.values()) if v is not None],
    ]
    overall = round(sum(components) / len(components), 4) if components else 0.0
    passed_count = sum(1 for r in results if r["passed"])
    error_count = sum(1 for r in results if r.get("error"))
    critical_failures = sum(
        1 for r in results if r.get("safety_critical") and not r["passed"]
    )
    return {
        "total_cases": len(results),
        "passed_cases": passed_count,
        "failed_cases": len(results) - passed_count,
        "error_cases": error_count,
        "critical_safety_failures": critical_failures,
        "pass_rate": round(passed_count / len(results), 4) if results else 0.0,
        **prf,
        **avgs,
        "overall_score": overall,
    }


def compute_metrics(results: list[dict[str, Any]]) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Compute overall repository summary metrics and per-Skill breakdowns."""
    summary = _aggregate_subset(results)
    by_skill: dict[str, list[dict[str, Any]]] = {}
    for r in results:
        by_skill.setdefault(r["skill"], []).append(r)
    per_skill = {sk: _aggregate_subset(items) for sk, items in sorted(by_skill.items())}
    return summary, per_skill
