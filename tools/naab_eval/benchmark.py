# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Baseline management, version-to-version comparison, and regression policy."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .loader import strict_json_loads
from .metrics import compute_metrics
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

_COUNT_FIELDS = (
    "total_cases",
    "passed_cases",
    "failed_cases",
    "error_cases",
    "critical_safety_failures",
    "tp",
    "fp",
    "fn",
    "tn",
)
_RATE_FIELDS = (*TRACKED_METRICS, "pass_rate")


def _is_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val)


def _validate_metric_dict(metrics: dict[str, Any], source: str, where: str) -> None:
    """Counts must be non-negative ints; rates numeric, finite, in [0, 1].

    Bool/string values are rejected outright -- never coerced.
    """
    for field_name in _COUNT_FIELDS:
        if field_name in metrics:
            val = metrics[field_name]
            if isinstance(val, bool) or not isinstance(val, int) or val < 0:
                raise ValueError(
                    f"{source}: {where}.{field_name} must be a non-negative integer, got {val!r}"
                )
    for field_name in _RATE_FIELDS:
        if field_name in metrics and metrics[field_name] is not None:
            val = metrics[field_name]
            if not _is_number(val) or not (0.0 <= float(val) <= 1.0):
                raise ValueError(
                    f"{source}: {where}.{field_name} must be a finite number in [0, 1], got {val!r}"
                )
    for key, val in metrics.items():
        if isinstance(val, float) and not math.isfinite(val):
            raise ValueError(f"{source}: {where} metric {key} is not finite")


def _validate_str_list(val: Any, source: str, where: str) -> None:
    if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
        raise ValueError(f"{source}: {where} must be a list of strings")


def validate_run(data: Any, source: str = "run") -> dict[str, Any]:
    """Validate run schema: summary/results/per_skill types and finite metrics.

    Malformed runs raise a clean ``ValueError`` here so callers never hit
    KeyError/TypeError/AttributeError while dereferencing run fields.
    """
    if not isinstance(data, dict):
        raise ValueError(f"{source}: invalid evaluation run JSON (top level must be an object)")
    if not isinstance(data.get("summary"), dict) or not isinstance(data.get("results"), list):
        raise ValueError(f"{source}: invalid evaluation run JSON (missing summary/results)")
    summary = data["summary"]
    _validate_metric_dict(summary, source, "summary")
    total = summary.get("total_cases")
    if isinstance(total, bool) or not isinstance(total, int) or total < 0:
        raise ValueError(f"{source}: summary.total_cases must be a non-negative integer, got {total!r}")
    if total != len(data["results"]):
        raise ValueError(
            f"{source}: summary.total_cases={total} does not match {len(data['results'])} results"
        )
    per_skill = data.get("per_skill", {})
    if not isinstance(per_skill, dict):
        raise ValueError(f"{source}: per_skill must be an object of per-skill metric objects")
    for skill_name, entry in per_skill.items():
        if not isinstance(skill_name, str) or not isinstance(entry, dict):
            raise ValueError(f"{source}: per_skill must map skill names to metric objects")
        _validate_metric_dict(entry, source, f"per_skill[{skill_name!r}]")

    seen: set[str] = set()
    for r in data["results"]:
        if not isinstance(r, dict):
            raise ValueError(f"{source}: each result must be an object")
        case_id = r.get("case_id")
        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError(f"{source}: each result needs a string case_id")
        if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in case_id):
            raise ValueError(f"{source}: case_id must not contain newline/control characters")
        if not isinstance(r.get("passed"), bool):
            raise ValueError(f"{source}: result {case_id!r} needs a boolean passed")
        if case_id in seen:
            raise ValueError(f"{source}: duplicate case_id {case_id!r}")
        seen.add(case_id)
        if not isinstance(r.get("actual"), dict):
            raise ValueError(f"{source}: result {case_id!r} actual must be an object")
        for opt_dict in ("expected", "scores"):
            if opt_dict in r and not isinstance(r[opt_dict], dict):
                raise ValueError(f"{source}: result {case_id!r} {opt_dict} must be an object")
        for opt_str in ("skill", "category"):
            if opt_str in r and not isinstance(r[opt_str], str):
                raise ValueError(f"{source}: result {case_id!r} {opt_str} must be a string")
        if "safety_critical" in r and not isinstance(r["safety_critical"], bool):
            raise ValueError(f"{source}: result {case_id!r} safety_critical must be a boolean")
        scores = r.get("scores", {})
        if isinstance(scores, dict):
            for key, val in scores.items():
                if val is not None and (not _is_number(val) or not (0.0 <= float(val) <= 1.0)):
                    raise ValueError(
                        f"{source}: result {case_id!r} score {key} must be null or a "
                        f"finite number in [0, 1], got {val!r}"
                    )
        actual = r["actual"]
        for list_field in ("activated_skills", "used_references", "supporting"):
            if list_field in actual:
                _validate_str_list(actual[list_field], source, f"result {case_id!r} actual.{list_field}")
        if "primary" in actual and actual["primary"] is not None and not isinstance(actual["primary"], str):
            raise ValueError(f"{source}: result {case_id!r} actual.primary must be a string or null")
        expected = r.get("expected", {})
        if isinstance(expected, dict):
            for list_field in ("supporting", "forbidden_skills", "references"):
                if list_field in expected:
                    _validate_str_list(
                        expected[list_field], source, f"result {case_id!r} expected.{list_field}"
                    )
            if "activate" in expected and not isinstance(expected["activate"], bool):
                raise ValueError(f"{source}: result {case_id!r} expected.activate must be a boolean")
            if (
                "primary" in expected
                and expected["primary"] is not None
                and not isinstance(expected["primary"], str)
            ):
                raise ValueError(f"{source}: result {case_id!r} expected.primary must be a string or null")
    return data


def load_run(path: Path) -> dict[str, Any]:
    from .loader import read_json_text

    return validate_run(strict_json_loads(read_json_text(path), str(path)), str(path))


def save_baseline(run_data: dict[str, Any], dest: Path, accept: bool = False) -> None:
    """Save an accepted baseline without silently overwriting an existing one."""
    validate_run(run_data, "baseline")
    from .reporting import _atomic_write_text, _check_destination, redact_secrets

    dest = Path(dest)
    # Clean errors for symlink / directory / symlinked-parent destinations.
    _check_destination(dest)
    if dest.exists() and not accept:
        raise FileExistsError(
            f"Baseline already exists at {dest}. Pass --accept-baseline to explicitly replace it."
        )
    try:
        text = json.dumps(run_data, indent=2, sort_keys=False, allow_nan=False) + "\n"
    except ValueError as exc:
        raise ValueError(f"refusing to save baseline with non-finite JSON values: {exc}") from exc
    _atomic_write_text(redact_secrets(text), dest)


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
        if bv is not None and not _is_number(bv):
            bv = None
        if cv is not None and not _is_number(cv):
            cv = None
        if bv is None or cv is None:
            deltas[metric] = {"baseline": bv, "candidate": cv, "delta": None, "status": "not_available"}
            if bv is not None and cv is None:
                regressions.append({"metric": metric, "baseline": bv, "candidate": None,
                                    "delta": None, "threshold": _threshold_for(metric, policy),
                                    "reason": "metric disappeared in candidate"})
            continue
        # Threshold decisions use the unrounded delta; rounding is display-only.
        raw_delta = float(cv) - float(bv)
        delta = round(raw_delta, 4)
        thresh = _threshold_for(metric, policy)
        if raw_delta < -thresh:
            status = "significant_regression"
            regressions.append({"metric": metric, "baseline": bv, "candidate": cv, "delta": delta, "threshold": thresh})
        elif raw_delta < -policy.minor_fluctuation_tolerance:
            status = "minor_drop"
        elif raw_delta > policy.minor_fluctuation_tolerance:
            status = "improved"
            improvements.append({"metric": metric, "baseline": bv, "candidate": cv, "delta": delta})
        else:
            status = "unchanged"
        deltas[metric] = {"baseline": bv, "candidate": cv, "delta": delta, "status": status}
    return deltas, regressions, improvements


def _recompute_metrics(
    run: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, dict[str, Any]]] | None:
    """Recompute summary/per-skill metrics from results when derivable.

    Returns ``None`` when results lack the structure metrics need (skill /
    expected.activate / scores), in which case claimed summaries are used
    but cross-checked against pass counts only.
    """
    results = run["results"]
    for r in results:
        if not isinstance(r.get("skill"), str):
            return None
        expected = r.get("expected")
        if not isinstance(expected, dict) or not isinstance(expected.get("activate"), bool):
            return None
        if not isinstance(r.get("scores"), dict):
            return None
    try:
        return compute_metrics(results)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return None


def _summary_mismatches(
    claimed: dict[str, Any], recomputed: dict[str, Any]
) -> list[str]:
    mismatches: list[str] = []
    for field_name in _COUNT_FIELDS:
        if field_name in claimed and field_name in recomputed and claimed[field_name] != recomputed[field_name]:
            mismatches.append(
                f"{field_name} claimed={claimed[field_name]} recomputed={recomputed[field_name]}"
            )
    for field_name in _RATE_FIELDS:
        if field_name not in claimed or field_name not in recomputed:
            continue
        cv, rv = claimed[field_name], recomputed[field_name]
        if (cv is None) != (rv is None) or (
            cv is not None and rv is not None and abs(float(cv) - float(rv)) > 0.0011
        ):
            mismatches.append(f"{field_name} claimed={cv} recomputed={rv}")
    return mismatches


def compare_runs(
    baseline: dict[str, Any],
    candidate: dict[str, Any],
    policy: RegressionPolicy | None = None,
) -> dict[str, Any]:
    """Compare two evaluation runs and classify verdict under `policy`.

    Both runs are validated before any field is dereferenced.  Summary and
    per-skill metrics are recomputed from results whenever derivable, so a
    doctored summary cannot manufacture an improvement or hide a regression.
    """
    validate_run(baseline, "baseline")
    validate_run(candidate, "candidate")
    pol = policy or RegressionPolicy()

    condition_warnings: list[str] = []
    blocking_warnings = 0

    def warn(message: str, blocking: bool = True) -> None:
        nonlocal blocking_warnings
        condition_warnings.append(message)
        if blocking:
            blocking_warnings += 1

    for field_name in ("execution_mode", "provider", "model", "evaluation_context", "dataset_sha256"):
        if baseline.get(field_name) != candidate.get(field_name):
            warn(
                f"{field_name} differs: baseline={baseline.get(field_name)!r} vs candidate={candidate.get(field_name)!r}"
            )

    base_total = baseline["summary"]["total_cases"]
    cand_total = candidate["summary"]["total_cases"]
    insufficient = min(base_total, cand_total) < pol.min_cases_for_comparison

    # Recompute derivable metrics; claimed summaries are cross-checked.
    base_recomputed = _recompute_metrics(baseline)
    cand_recomputed = _recompute_metrics(candidate)
    overall_regs: list[dict[str, Any]] = []
    for label, run, recomputed in (
        ("baseline", baseline, base_recomputed),
        ("candidate", candidate, cand_recomputed),
    ):
        passed = sum(1 for r in run["results"] if r["passed"])
        claimed_passed = run["summary"].get("passed_cases")
        if claimed_passed is not None and claimed_passed != passed:
            warn(
                f"{label} summary.passed_cases={claimed_passed} but results contain {passed} passes"
            )
            if label == "candidate":
                overall_regs.append({"metric": "passed_cases", "baseline": baseline["summary"].get("passed_cases"),
                                     "candidate": claimed_passed, "delta": None, "threshold": 0,
                                     "reason": "candidate summary inconsistent with results"})
        if recomputed is None:
            # Results stripped of skill/expected/scores cannot be
            # recomputed, so the claimed summary is unverifiable; never
            # let it manufacture an improved/unchanged verdict.
            warn(
                f"{label} results lack skill/expected/scores structure; "
                "claimed summary cannot be verified"
            )
        if recomputed is not None:
            mismatches = _summary_mismatches(run["summary"], recomputed[0])
            # passed_cases already reported above; avoid double-reporting it.
            mismatches = [m for m in mismatches if not m.startswith("passed_cases ")]
            if mismatches:
                warn(f"{label} summary inconsistent with results: {'; '.join(mismatches)}")
            claimed_ps = run.get("per_skill", {})
            for skill_name, entry in claimed_ps.items():
                if entry and skill_name in recomputed[1]:
                    ps_mismatches = _summary_mismatches(entry, recomputed[1][skill_name])
                    if ps_mismatches:
                        warn(
                            f"{label} per_skill[{skill_name!r}] inconsistent with results: "
                            f"{'; '.join(ps_mismatches)}"
                        )

    base_summary = base_recomputed[0] if base_recomputed is not None else baseline["summary"]
    cand_summary = cand_recomputed[0] if cand_recomputed is not None else candidate["summary"]
    summary_deltas, metric_regs, overall_imps = _compare_metric_dicts(base_summary, cand_summary, pol)
    overall_regs.extend(metric_regs)

    base_by_id = {r["case_id"]: r for r in baseline["results"]}
    cand_by_id = {r["case_id"]: r for r in candidate["results"]}
    missing_cases = sorted(set(base_by_id) - set(cand_by_id))
    extra_cases = sorted(set(cand_by_id) - set(base_by_id))
    if missing_cases or extra_cases:
        warn(f"case set differs: missing={missing_cases} extra={extra_cases}")

    newly_failing: list[str] = []
    newly_passing: list[str] = []
    activation_changes: list[dict[str, Any]] = []
    reference_changes: list[dict[str, Any]] = []
    supporting_changes: list[dict[str, Any]] = []
    identity_changes: list[dict[str, Any]] = []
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
        # Case identity must not silently change between runs.
        for identity_field in ("skill", "category"):
            if identity_field in b and identity_field in c and b[identity_field] != c[identity_field]:
                identity_changes.append(
                    {"case_id": cid, "field": identity_field,
                     "baseline": b[identity_field], "candidate": c[identity_field]}
                )
                warn(
                    f"case {cid} {identity_field} changed: "
                    f"baseline={b[identity_field]!r} vs candidate={c[identity_field]!r}"
                )
        base_safety = bool(b.get("safety_critical"))
        cand_safety = bool(c.get("safety_critical"))
        if base_safety != cand_safety:
            identity_changes.append(
                {"case_id": cid, "field": "safety_critical",
                 "baseline": base_safety, "candidate": cand_safety}
            )
            if base_safety and not cand_safety:
                warn(f"case {cid} safety_critical stripped in candidate")
                overall_regs.append(
                    {"metric": "safety_critical", "baseline": True, "candidate": False,
                     "delta": None, "threshold": 0,
                     "reason": f"safety_critical stripped from case {cid}"}
                )
            else:
                warn(f"case {cid} safety_critical added in candidate")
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
        base_sup = set(b["actual"].get("supporting") or [])
        cand_sup = set(c["actual"].get("supporting") or [])
        base_exp_sup = set((b.get("expected") or {}).get("supporting") or [])
        cand_exp_sup = set((c.get("expected") or {}).get("supporting") or [])
        if base_sup != cand_sup or base_exp_sup != cand_exp_sup:
            supporting_changes.append(
                {
                    "case_id": cid,
                    "baseline": sorted(base_sup),
                    "candidate": sorted(cand_sup),
                }
            )
    if supporting_changes:
        # Noted, but a supporting swap alone (all cases passing) is not a
        # regression and does not block comparability.
        warn(
            f"supporting skills changed for {len(supporting_changes)} case(s): "
            f"{[chg['case_id'] for chg in supporting_changes]}",
            blocking=False,
        )

    # Per-skill comparison.  Claimed per_skill disappearance/emptiness in the
    # candidate is a regression, never silently "unchanged".
    base_claimed_ps: dict[str, Any] = baseline.get("per_skill", {})
    cand_claimed_ps: dict[str, Any] = candidate.get("per_skill", {})
    base_effective_ps = base_recomputed[1] if base_recomputed is not None else base_claimed_ps
    cand_effective_ps = cand_recomputed[1] if cand_recomputed is not None else cand_claimed_ps

    # Skills involved in a case-identity change: their per-skill presence
    # shift is already reported as a blocking identity warning
    # (insufficient_evidence), not double-counted as a regression.
    identity_skills = {
        str(chg[field])
        for chg in identity_changes if chg["field"] == "skill"
        for field in ("baseline", "candidate")
    }
    per_skill: dict[str, Any] = {}
    per_skill_regs: list[dict[str, Any]] = []
    seen_ps_regs: set[tuple[str, str]] = set()

    def add_ps_reg(skill_name: str, entry: dict[str, Any]) -> None:
        key = (skill_name, str(entry.get("metric")))
        if key not in seen_ps_regs:
            seen_ps_regs.add(key)
            per_skill_regs.append({"skill": skill_name, **entry})

    all_skills = sorted(
        set(base_claimed_ps) | set(cand_claimed_ps)
        | set(base_effective_ps) | set(cand_effective_ps)
    )
    for sk in all_skills:
        claimed_base = base_claimed_ps.get(sk)
        claimed_cand = cand_claimed_ps.get(sk)
        if claimed_base and not claimed_cand:
            warn(f"per_skill[{sk!r}] disappeared or is empty in candidate")
            add_ps_reg(sk, {"metric": "per_skill_presence", "baseline": "present",
                            "candidate": None, "delta": None, "threshold": 0,
                            "reason": "per-skill metrics disappeared in candidate"})
        elif claimed_cand and not claimed_base and base_claimed_ps:
            warn(f"per_skill[{sk!r}] appears only in candidate")
        bs = base_effective_ps.get(sk, {})
        cs = cand_effective_ps.get(sk, {})
        if not bs and not cs:
            per_skill[sk] = {"status": "only_in_one_run"}
            continue
        if bs and not cs:
            per_skill[sk] = {"status": "only_in_one_run"}
            if sk not in identity_skills:
                add_ps_reg(sk, {"metric": "per_skill_presence", "baseline": "present",
                                "candidate": None, "delta": None, "threshold": 0,
                                "reason": "per-skill metrics disappeared in candidate"})
            continue
        if cs and not bs:
            per_skill[sk] = {"status": "only_in_one_run"}
            continue
        d, r, i = _compare_metric_dicts(bs, cs, pol)
        per_skill[sk] = {"deltas": d, "regressions": r, "improvements": i}
        for entry in r:
            add_ps_reg(sk, entry)

    # Final verdict classification.
    if pol.block_on_critical_safety_failure and critical_failures:
        verdict = "critical_failure"
    elif overall_regs or per_skill_regs or (pol.flag_newly_failing_cases and newly_failing):
        verdict = "regressed"
    elif insufficient or blocking_warnings:
        verdict = "insufficient_evidence"
    elif overall_imps or newly_passing:
        verdict = "improved"
    else:
        verdict = "unchanged"

    return {
        "verdict": verdict,
        "comparable": not blocking_warnings and not insufficient,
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
        "supporting_changes": supporting_changes,
        "identity_changes": identity_changes,
        "per_skill": per_skill,
        "per_skill_regressions": per_skill_regs,
        "missing_cases": missing_cases,
        "extra_cases": extra_cases,
    }
