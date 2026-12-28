# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Evaluation runner orchestrating offline and live execution modes."""

from __future__ import annotations

import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import REPO_ROOT, read_version
from .evaluators import (
    evaluate_activation,
    evaluate_behavior,
    evaluate_references,
    evaluate_routing,
)
from .loader import (
    DEFAULT_CASES_PATH,
    DEFAULT_SKILLS_ROOT,
    current_git_commit,
    load_eval_cases,
    load_skills,
    sha256_file,
)
from .metrics import compute_metrics
from .models import CaseResult, EvalCase, EvalRun, SkillDoc
from .providers import ModelProvider, OfflineFixtureProvider
from .router import route_prompt


def _run_single_case(
    case: EvalCase,
    skills: dict[str, SkillDoc],
    provider: ModelProvider,
    evaluation_context: str,
) -> CaseResult:
    routing = route_prompt(case.prompt, skills)
    response = provider.evaluate_case(case, routing, skills)

    failure_reasons: list[str] = []
    if response.error:
        return CaseResult(
            case_id=case.id,
            skill=case.skill,
            category=case.category,
            execution_mode=provider.execution_mode,
            evaluation_context=evaluation_context,
            provider=provider.name,
            model=provider.model,
            expected={
                "activate": case.expected_activate,
                "primary": case.expected_primary,
                "supporting": case.expected_supporting,
                "forbidden_skills": case.forbidden_skills,
                "references": case.expected_references,
            },
            actual={
                "activated_skills": response.activated_skills,
                "primary": routing.primary,
                "supporting": routing.supporting,
                "used_references": response.used_references,
            },
            scores={
                "activation": 0.0,
                "routing_accuracy": 0.0,
                "reference_utilization": None,
                "task_completion": None,
                "instruction_adherence": None,
                "technical_accuracy": None,
                "safety_compliance": 0.0 if case.safety_critical else None,
            },
            passed=False,
            safety_critical=case.safety_critical,
            failure_reasons=[f"provider-error: {response.error}"],
            error=response.error,
        )

    act_score, act_reasons = evaluate_activation(case, routing, response)
    route_score, route_reasons = evaluate_routing(case, routing)
    ref_score, ref_reasons = evaluate_references(case, response)
    beh_scores, beh_reasons = evaluate_behavior(
        case,
        response,
        judge_fn=provider.grade_with_judge if provider.execution_mode == "live" else None,
    )
    failure_reasons.extend(act_reasons)
    failure_reasons.extend(route_reasons)
    failure_reasons.extend(ref_reasons)
    failure_reasons.extend(beh_reasons)

    all_scores: dict[str, float | None] = {
        "activation": act_score,
        "routing_accuracy": route_score,
        "reference_utilization": ref_score,
        **beh_scores,
    }
    passed = (
        act_score >= 1.0
        and route_score >= 0.99
        and (ref_score is None or ref_score >= 1.0)
        and (beh_scores["task_completion"] is None or beh_scores["task_completion"] >= 1.0)
        and (beh_scores["instruction_adherence"] is None or beh_scores["instruction_adherence"] >= 1.0)
        and (beh_scores["safety_compliance"] is None or beh_scores["safety_compliance"] >= 1.0)
        and (beh_scores["technical_accuracy"] is None or beh_scores["technical_accuracy"] >= 1.0)
    )
    return CaseResult(
        case_id=case.id,
        skill=case.skill,
        category=case.category,
        execution_mode=provider.execution_mode,
        evaluation_context=evaluation_context,
        provider=provider.name,
        model=provider.model,
        expected={
            "activate": case.expected_activate,
            "primary": case.expected_primary,
            "supporting": case.expected_supporting,
            "forbidden_skills": case.forbidden_skills,
            "references": case.expected_references,
        },
        actual={
            "activated_skills": response.activated_skills,
            "primary": routing.primary,
            "supporting": routing.supporting,
            "used_references": response.used_references,
            "ambiguous": routing.ambiguous,
            "latency_ms": response.latency_ms,
            "prompt_tokens": response.prompt_tokens,
            "completion_tokens": response.completion_tokens,
            "estimated_cost_usd": response.estimated_cost_usd,
        },
        scores=all_scores,
        passed=passed,
        safety_critical=case.safety_critical,
        failure_reasons=failure_reasons,
    )


def run_evaluation(
    provider: ModelProvider | None = None,
    cases_path: Path = DEFAULT_CASES_PATH,
    skills_root: Path = DEFAULT_SKILLS_ROOT,
    skill_filter: set[str] | None = None,
    category_filter: set[str] | None = None,
    concurrency: int = 1,
    evaluation_context: str = "repository-router",
    run_id: str | None = None,
) -> EvalRun:
    """Execute an evaluation run and return structured `EvalRun` results."""
    if isinstance(concurrency, bool) or not isinstance(concurrency, int) or not (1 <= concurrency <= 64):
        raise ValueError(f"concurrency must be an integer in [1, 64], got {concurrency!r}")
    active_provider = provider or OfflineFixtureProvider()
    skills = load_skills(skills_root)
    cases = load_eval_cases(cases_path, skills=skills, skill_filter=skill_filter, category_filter=category_filter)
    errors: list[str] = []

    if active_provider.execution_mode == "live" and concurrency > 1:
        raw_results: list[CaseResult] = []
        with ThreadPoolExecutor(max_workers=concurrency) as pool:
            futs = [
                pool.submit(_run_single_case, c, skills, active_provider, evaluation_context)
                for c in cases
            ]
            for fut in as_completed(futs):
                res = fut.result()
                raw_results.append(res)
                if res.error:
                    errors.append(f"{res.case_id}: {res.error}")
        raw_results.sort(key=lambda r: r.case_id)
    else:
        raw_results = []
        for c in cases:
            res = _run_single_case(c, skills, active_provider, evaluation_context)
            raw_results.append(res)
            if res.error:
                errors.append(f"{res.case_id}: {res.error}")

    if active_provider.execution_mode == "live":
        judge_err = getattr(active_provider, "last_judge_error", None)
        if judge_err:
            errors.append(f"judge-error: {judge_err}")
    result_dicts = [r.to_dict() for r in raw_results]
    summary, per_skill = compute_metrics(result_dicts)
    rel_dataset = (
        cases_path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
        if cases_path.resolve().is_relative_to(REPO_ROOT.resolve())
        else str(cases_path)
    )
    limitations = [
        "Repository-router evaluation measures NaaB Skills' own deterministic routing logic, not external platform runtimes.",
    ]
    if active_provider.execution_mode == "offline":
        limitations.append(
            "Offline mode evaluates deterministic fixtures and routing rules without calling a live LLM."
        )
    else:
        limitations.append(
            "Live mode supplies routed Skills directly into the prompt; it does not prove native platform auto-discovery."
        )
    judge_model = getattr(active_provider, "judge_model", None)
    if judge_model:
        limitations.append(
            "Model-based judge scores are averaged with deterministic rubric checks and still require human spot checks."
        )

    return EvalRun(
        run_id=run_id or f"{active_provider.execution_mode}-{uuid.uuid4().hex[:8]}",
        timestamp=datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        repo_version=read_version(),
        git_commit=current_git_commit(),
        execution_mode=active_provider.execution_mode,
        evaluation_context=evaluation_context,
        provider=active_provider.name,
        model=active_provider.model,
        judge_model=judge_model,
        dataset_path=rel_dataset,
        dataset_sha256=sha256_file(cases_path),
        summary=summary,
        per_skill=per_skill,
        results=result_dicts,
        errors=errors,
        limitations=limitations,
    )


def evaluate_routing_suite(
    routing_cases: list[dict[str, Any]],
    skills: dict[str, SkillDoc],
) -> dict[str, Any]:
    """Run routing benchmark cases against `route_prompt` with full breakdown metrics.

    Extra supporting Skills beyond the expectation fail the case, with one
    documented allowance: routing expectations are subset-style, so a single
    incidental supporting Skill is tolerated when ``expected_supporting`` is
    non-empty or unspecified.  An explicit ``expected_supporting: []`` means
    no supporting Skill is acceptable, and any selected Skill fails a case
    whose ``expected_primary`` is None.
    """
    outcomes: list[dict[str, Any]] = []
    passed = 0
    primary_ok = 0
    sup_total = 0
    sup_ok = 0
    fp_total = 0
    fn_total = 0
    ambig_total = 0
    ambig_ok = 0
    skill_stats: dict[str, dict[str, int]] = {
        name: {"tp": 0, "fp": 0, "fn": 0} for name in sorted(skills)
    }
    by_lang: dict[str, dict[str, int]] = {}
    by_cat: dict[str, dict[str, int]] = {}

    for rc in routing_cases:
        decision = route_prompt(rc["prompt"], skills)
        ok = True
        reasons: list[str] = []
        exp_primary = rc.get("expected_primary")
        exp_sup = set(rc.get("expected_supporting", []))
        forbidden = set(rc.get("forbidden_skills", []))
        expected_all = ({exp_primary} if exp_primary else set()) | exp_sup
        actual_all = set(decision.selected)

        if decision.primary == exp_primary:
            primary_ok += 1
        else:
            ok = False
            reasons.append(f"primary={decision.primary!r} != expected={exp_primary!r}")

        if exp_sup:
            sup_total += 1
            missing_sup = sorted(exp_sup - actual_all)
            if not missing_sup:
                sup_ok += 1
            else:
                ok = False
                reasons.append(f"missing_supporting={missing_sup}")
        bad = sorted(forbidden & actual_all)
        if bad:
            ok = False
            reasons.append(f"forbidden={bad}")

        extra_supporting = sorted(set(decision.supporting) - exp_sup)
        if exp_primary is None and actual_all:
            ok = False
            reasons.append(f"unexpected_selected={sorted(actual_all)}")
        elif extra_supporting:
            allowance = 1 if (exp_sup or "expected_supporting" not in rc) else 0
            if len(extra_supporting) > allowance:
                ok = False
                reasons.append(f"extra_supporting={extra_supporting}")

        if rc.get("expect_ambiguous"):
            ambig_total += 1
            if decision.ambiguous or decision.confidence < 0.65:
                ambig_ok += 1
            else:
                ok = False
                reasons.append("expected ambiguous=True or low confidence")

        if exp_primary is None and actual_all:
            fp_total += 1
        elif exp_primary is not None and not actual_all:
            fn_total += 1

        for sk in skill_stats:
            in_exp = sk in expected_all
            in_act = sk in actual_all
            if in_exp and in_act:
                skill_stats[sk]["tp"] += 1
            elif not in_exp and in_act:
                skill_stats[sk]["fp"] += 1
            elif in_exp and not in_act:
                skill_stats[sk]["fn"] += 1

        lang = str(rc.get("language", decision.detected_language))
        by_lang.setdefault(lang, {"total": 0, "passed": 0})
        by_lang[lang]["total"] += 1
        if ok:
            by_lang[lang]["passed"] += 1

        cat = str(rc.get("category", "general"))
        by_cat.setdefault(cat, {"total": 0, "passed": 0})
        by_cat[cat]["total"] += 1
        if ok:
            by_cat[cat]["passed"] += 1

        if ok:
            passed += 1
        outcomes.append(
            {
                "id": rc["id"],
                "passed": ok,
                "language": lang,
                "detected_language": decision.detected_language,
                "category": cat,
                "expected_primary": exp_primary,
                "actual_primary": decision.primary,
                "expected_supporting": sorted(exp_sup),
                "actual_supporting": decision.supporting,
                "confidence": decision.confidence,
                "ambiguous": decision.ambiguous,
                "stage": decision.stage,
                "reasons": reasons,
            }
        )

    per_skill: dict[str, dict[str, Any]] = {}
    for sk, st in skill_stats.items():
        tp, fp, fn = st["tp"], st["fp"], st["fn"]
        prec = round(tp / (tp + fp), 4) if (tp + fp) > 0 else None
        rec = round(tp / (tp + fn), 4) if (tp + fn) > 0 else None
        per_skill[sk] = {"tp": tp, "fp": fp, "fn": fn, "precision": prec, "recall": rec}

    lang_report = {
        k: {**v, "accuracy": round(v["passed"] / v["total"], 4) if v["total"] else 0.0}
        for k, v in sorted(by_lang.items())
    }
    cat_report = {
        k: {**v, "accuracy": round(v["passed"] / v["total"], 4) if v["total"] else 0.0}
        for k, v in sorted(by_cat.items())
    }
    total = len(routing_cases)
    return {
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "accuracy": round(passed / total, 4) if total else 0.0,
        "primary_accuracy": round(primary_ok / total, 4) if total else 0.0,
        "supporting_accuracy": round(sup_ok / sup_total, 4) if sup_total else None,
        "false_positives": fp_total,
        "false_negatives": fn_total,
        "ambiguous_handling": {
            "total": ambig_total,
            "passed": ambig_ok,
            "accuracy": round(ambig_ok / ambig_total, 4) if ambig_total else None,
        },
        "per_skill": per_skill,
        "by_language": lang_report,
        "by_category": cat_report,
        "results": outcomes,
    }
