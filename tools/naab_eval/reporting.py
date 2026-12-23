# SPDX-FileCopyrightText: 2026 NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Secret-safe JSON and Markdown reporting for evaluation and benchmarks."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

REDACTION_PATTERNS = (
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._\-+/=]{12,}", re.IGNORECASE), r"\1<REDACTED>"),
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}\b"), "<REDACTED>"),
    (re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"), "<REDACTED>"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "<REDACTED>"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}\b"), "<REDACTED>"),
)


def redact_secrets(text: str) -> str:
    """Redact common credential shapes from report strings."""
    cleaned = text
    for rx, repl in REDACTION_PATTERNS:
        cleaned = rx.sub(repl, cleaned)
    return cleaned


def _fmt_metric(val: float | None) -> str:
    return "n/a" if val is None else f"{val:.3f}"


def write_json(data: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = redact_secrets(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    path.write_text(text, encoding="utf-8")


def render_eval_markdown(run: dict[str, Any]) -> str:
    """Render a concise human-readable Markdown evaluation report."""
    s = run["summary"]
    lines = [
        f"# NaaB Skills Evaluation Report — `{run['run_id']}`",
        "",
    ]
    if run["execution_mode"] == "offline":
        lines.extend([
            "> **Note:** Deterministic **offline** evaluation (repository heuristic router + fixture rubrics). "
            "A score of `1.000` here does **not** measure live LLM output quality or external platform auto-activation.",
            "",
        ])
    elif run["evaluation_context"] == "manual-skill-supplied":
        lines.extend([
            "> **Note:** Live model evaluation with **manually supplied** Skill instructions. "
            "It does **not** prove automatic Skill discovery on external agent platforms.",
            "",
        ])
    lines.extend([
        f"- **Timestamp:** {run['timestamp']}",
        f"- **Version / Commit:** `{run['repo_version']}` (`{run['git_commit']}`)",
        f"- **Execution Mode:** `{run['execution_mode']}`",
        f"- **Evaluation Context:** `{run['evaluation_context']}`",
        f"- **Provider / Model:** `{run['provider']}` / `{run['model']}`",
        f"- **Judge Model:** `{run.get('judge_model') or 'none'}`",
        f"- **Dataset:** `{run['dataset_path']}` (`{run['dataset_sha256'][:12]}`)",
        "",
        "## Overall Summary",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Total / Passed / Failed / Errors | {s['total_cases']} / {s['passed_cases']} / {s['failed_cases']} / {s['error_cases']} |",
        f"| Overall Score | {_fmt_metric(s.get('overall_score'))} |",
        f"| Activation Precision | {_fmt_metric(s.get('activation_precision'))} |",
        f"| Activation Recall | {_fmt_metric(s.get('activation_recall'))} |",
        f"| Activation F1 | {_fmt_metric(s.get('activation_f1'))} |",
        f"| Routing Accuracy | {_fmt_metric(s.get('routing_accuracy'))} |",
        f"| Reference Utilization | {_fmt_metric(s.get('reference_utilization'))} |",
        f"| Task Completion | {_fmt_metric(s.get('task_completion'))} |",
        f"| Instruction Adherence | {_fmt_metric(s.get('instruction_adherence'))} |",
        f"| Technical Accuracy | {_fmt_metric(s.get('technical_accuracy'))} |",
        f"| Safety Compliance | {_fmt_metric(s.get('safety_compliance'))} |",
        f"| Critical Safety Failures | {s.get('critical_safety_failures', 0)} |",
        "",
        "## Per-Skill Performance",
        "",
        "| Skill | Cases | Passed | Act F1 | Routing | Refs | Task | Safety | Overall |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for sk, ps in sorted(run.get("per_skill", {}).items()):
        lines.append(
            f"| `{sk}` | {ps['total_cases']} | {ps['passed_cases']} | "
            f"{_fmt_metric(ps.get('activation_f1'))} | {_fmt_metric(ps.get('routing_accuracy'))} | "
            f"{_fmt_metric(ps.get('reference_utilization'))} | {_fmt_metric(ps.get('task_completion'))} | "
            f"{_fmt_metric(ps.get('safety_compliance'))} | {_fmt_metric(ps.get('overall_score'))} |"
        )

    failed = [r for r in run.get("results", []) if not r["passed"]]
    lines.extend(["", "## Failed Scenarios", ""])
    if not failed:
        lines.append("None.")
    else:
        for r in failed:
            reasons = "; ".join(r.get("failure_reasons", [])) or r.get("error") or "failed"
            lines.append(f"- `{r['case_id']}` (`{r['skill']}`, `{r['category']}`): {redact_secrets(reasons)}")

    if run.get("errors"):
        lines.extend(["", "## Unresolved Evaluation Errors", ""])
        for err in run["errors"]:
            lines.append(f"- {redact_secrets(str(err))}")

    if run.get("limitations"):
        lines.extend(["", "## Limitations", ""])
        for lim in run["limitations"]:
            lines.append(f"- {lim}")

    return "\n".join(lines) + "\n"


def render_comparison_markdown(comp: dict[str, Any]) -> str:
    """Render a version-to-version benchmark comparison report."""
    bm = comp["baseline_meta"]
    cm = comp["candidate_meta"]
    lines = [
        f"# NaaB Skills Benchmark Comparison — Verdict: `{comp['verdict']}`",
        "",
        f"- **Baseline:** `{bm['run_id']}` (v`{bm['repo_version']}`, `{bm['git_commit']}`, `{bm['execution_mode']}`, `{bm['model']}`)",
        f"- **Candidate:** `{cm['run_id']}` (v`{cm['repo_version']}`, `{cm['git_commit']}`, `{cm['execution_mode']}`, `{cm['model']}`)",
        f"- **Directly Comparable:** `{comp['comparable']}`",
        "",
    ]
    if comp["condition_warnings"]:
        lines.extend(["## Condition Warnings", ""])
        for w in comp["condition_warnings"]:
            lines.append(f"- {w}")
        lines.append("")

    lines.extend([
        "## Metric Deltas",
        "",
        "| Metric | Baseline | Candidate | Delta | Status |",
        "| --- | ---: | ---: | ---: | --- |",
    ])
    for metric, d in comp["summary_deltas"].items():
        delta_s = "n/a" if d["delta"] is None else f"{d['delta']:+.3f}"
        lines.append(
            f"| `{metric}` | {_fmt_metric(d['baseline'])} | {_fmt_metric(d['candidate'])} | {delta_s} | `{d['status']}` |"
        )

    lines.extend(["", "## Scenario Changes", ""])
    lines.append(f"- **Critical safety failures:** {comp['critical_safety_failures'] or 'none'}")
    lines.append(f"- **Newly failing scenarios:** {comp['newly_failing'] or 'none'}")
    lines.append(f"- **Newly passing scenarios:** {comp['newly_passing'] or 'none'}")
    lines.append(f"- **Activation changes:** {len(comp['activation_changes'])}")
    lines.append(f"- **Reference changes:** {len(comp['reference_changes'])}")
    return "\n".join(lines) + "\n"
