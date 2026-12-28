# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Secret-safe JSON and Markdown reporting for evaluation and benchmarks."""

from __future__ import annotations

import json
import math
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

_SECRET_KEYS = (
    r"[\w-]*?(?:api[_-]?key|apikey|access[_-]?token|refresh[_-]?token|"
    r"client[_-]?secret|session[_-]?cookie|sessionid|private[_-]?key|"
    r"secret[_-]?key|aws[_-]?secret[_-]?access[_-]?key|password|passwd|"
    r"secret|token|authorization|cookie|x-api-key|x-goog-api-key)"
    r"[\w-]*"
)

REDACTION_PATTERNS = (
    # PEM private-key blocks (including unterminated ones).
    (
        re.compile(
            r"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----.*?(?:-----END [A-Z ]*PRIVATE KEY(?: BLOCK)?-----|\Z)",
            re.DOTALL,
        ),
        "<REDACTED-PRIVATE-KEY>",
    ),
    # Authorization: Basic/Bearer <credential>
    (
        re.compile(r"((?:authorization\s*[:=]\s*)(?:basic|bearer|token|digest)\s+)[^\n]+", re.IGNORECASE),
        r"\1<REDACTED>",
    ),
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._\-+/=]{12,}", re.IGNORECASE), r"\1<REDACTED>"),
    # JSON form: {"password": "..."}, {"api_key": "..."}, {"token": "..."}
    (
        re.compile(
            r'("(?:' + _SECRET_KEYS + r')"\s*:\s*")(?:\\.|[^"\\])*(")',
            re.IGNORECASE,
        ),
        r"\1<REDACTED>\2",
    ),
    (
        re.compile(
            r"('(?:"
            + _SECRET_KEYS
            + r")'\s*:\s*')(?:\\.|[^'\\])*(')",
            re.IGNORECASE,
        ),
        r"\1<REDACTED>\2",
    ),
    # Any-scheme DSN / URL userinfo: postgres://user:pass@host, redis://:pass@host
    (re.compile(r"([a-z][a-z0-9+.\-]*://)[^/@\s:]*:[^/@\s]+@", re.IGNORECASE), r"\1<REDACTED>@"),
    # Well-known token shapes.
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}\b"), "<REDACTED>"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"), "<REDACTED>"),
    (re.compile(r"\b(?:sk_live|rk_live|whsec|hf|npm|shpat|dop_v1|xapp)_[A-Za-z0-9_\-]{10,}\b"), "<REDACTED>"),
    (re.compile(r"\b\d{8,10}:AA[A-Za-z0-9_\-]{30,}\b"), "<REDACTED>"),
    (re.compile(r"\bya29\.[A-Za-z0-9_\-]{10,}\b"), "<REDACTED>"),
    # Header name followed by a bare value (no colon): x-api-key abc123...
    (re.compile(r"((?:x-api-key|x-goog-api-key)\s+)[A-Za-z0-9._\-]{6,}", re.IGNORECASE), r"\1<REDACTED>"),
    # Credential query parameters: ?key=...&auth=...&signature=...
    (
        re.compile(r"([?&](?:key|auth|signature|sig|access_token|api_key)=)[^&\s\"']+", re.IGNORECASE),
        r"\1<REDACTED>",
    ),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "<REDACTED>"),
    (re.compile(r"\bglpat-[A-Za-z0-9_\-]{10,}\b"), "<REDACTED>"),
    (re.compile(r"\bAIza[0-9A-Za-z_\-]{10,}\b"), "<REDACTED>"),
    (re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), "<REDACTED>"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}\b"), "<REDACTED>"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}\b"), "<REDACTED>"),
    # Password/secret assignments, including quoted and multi-word unquoted
    # values: password="correct horse battery staple" / secret is swordfish
    (
        re.compile(
            r"((?:[\w-]*?(?:password|passwd|secret|token|api[_-]?key|session[_-]?cookie|client[_-]?secret)[\w-]*)\s*(?:[:=]|\bis\b)\s*)"
            r"(?:\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|[^\n;,}\"']+)",
            re.IGNORECASE,
        ),
        r"\1<REDACTED>",
    ),
    # Generic key=value / key: value assignments (session_cookie=..., token: ...).
    # No length floor: even a one-character value after a credential key is
    # redacted (over-redaction in reports is safe; under-redaction is not).
    (
        re.compile(
            r"((?:"
            + _SECRET_KEYS
            + r")\s*[:=]\s*[\"']?)[^\s\"',};]+",
            re.IGNORECASE,
        ),
        r"\1<REDACTED>",
    ),
)


def redact_secrets(text: str) -> str:
    """Redact common credential shapes from report strings."""
    cleaned = text
    for rx, repl in REDACTION_PATTERNS:
        cleaned = rx.sub(repl, cleaned)
    return cleaned


_MD_ESCAPE_CHARS = "\\`*[]()<>#|~"


def _md(value: Any) -> str:
    """Escape a value for safe inline Markdown (no heading/table/link injection)."""
    text = redact_secrets(str(value))
    text = "".join(ch if ord(ch) >= 0x20 and ord(ch) != 0x7F else " " for ch in text)
    out: list[str] = []
    for ch in text:
        if ch == "`":
            out.append("'")
        elif ch in _MD_ESCAPE_CHARS:
            out.append("\\" + ch)
        else:
            out.append(ch)
    return "".join(out)


def _fmt_metric(val: Any) -> str:
    if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val):
        return "n/a"
    return f"{float(val):.3f}"


def _fmt_count(val: Any) -> str:
    if isinstance(val, bool) or not isinstance(val, int):
        return _md(val)
    return str(val)


def _is_link_or_junction(path: Path) -> bool:
    """True for symlinks, Windows NTFS junctions, and reparse points."""
    if path.is_symlink():
        return True
    is_junction = getattr(path, "is_junction", None)
    if is_junction and is_junction():
        return True
    if os.name == "nt":
        try:
            attrs = os.lstat(path).st_file_attributes  # type: ignore[attr-defined]
            if attrs & 0x400:  # FILE_ATTRIBUTE_REPARSE_POINT
                return True
        except (OSError, AttributeError):
            pass
    return False


_MACOS_SYSTEM_SYMLINKS = {
    "/var": "/private/var",
    "/tmp": "/private/tmp",
    "/etc": "/private/etc",
}


def _is_macos_system_symlink(path: Path) -> bool:
    if sys.platform != "darwin":
        return False
    expected = _MACOS_SYSTEM_SYMLINKS.get(path.as_posix())
    if expected is None:
        return False
    try:
        return path.resolve().as_posix() == expected
    except OSError:
        return False


def _check_destination(path: Path) -> Path:
    """Refuse symlink/junction destinations, linked parents, or directory targets."""
    dest = Path(path)
    if _is_link_or_junction(dest):
        raise ValueError(f"refusing to write through a symlink or junction: {dest}")
    if dest.is_dir():
        raise ValueError(f"refusing to write to a directory: {dest}")
    parent = dest.absolute().parent
    current = Path(parent.anchor)
    for part in parent.parts[1:]:
        current = current / part
        if _is_link_or_junction(current) and not _is_macos_system_symlink(current):
            raise ValueError(f"refusing to write through a symlinked or junction parent directory: {current}")
    return dest


def _atomic_write_text(text: str, path: Path) -> None:
    dest = _check_destination(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    _check_destination(dest)
    fd, tmp_name = tempfile.mkstemp(prefix=".naab-eval-", suffix=".tmp", dir=str(dest.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        os.chmod(tmp_name, 0o644)
        os.replace(tmp_name, dest)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def write_json(data: dict[str, Any], path: Path) -> None:
    """Atomically write redacted JSON; never emit bare NaN/Infinity."""
    try:
        text = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    except ValueError as exc:
        raise ValueError(f"refusing to write non-finite JSON values to {path}: {exc}") from exc
    _atomic_write_text(redact_secrets(text), Path(path))


def write_text(text: str, path: Path) -> None:
    """Atomically write text (Markdown reports) with the same symlink rules."""
    _atomic_write_text(text, Path(path))


def render_eval_markdown(run: dict[str, Any]) -> str:
    """Render a concise human-readable Markdown evaluation report."""
    s = run.get("summary", {}) if isinstance(run.get("summary"), dict) else {}
    lines = [
        f"# NaaB Skills Evaluation Report — `{_md(run.get('run_id'))}`",
        "",
    ]
    if run.get("execution_mode") == "offline":
        lines.extend([
            "> **Note:** Deterministic **offline** evaluation (repository heuristic router + fixture rubrics). "
            "A score of `1.000` here does **not** measure live LLM output quality or external platform auto-activation.",
            "",
        ])
    elif run.get("evaluation_context") == "manual-skill-supplied":
        lines.extend([
            "> **Note:** Live model evaluation with **manually supplied** Skill instructions. "
            "It does **not** prove automatic Skill discovery on external agent platforms.",
            "",
        ])
    sha = run.get("dataset_sha256")
    lines.extend([
        f"- **Timestamp:** {_md(run.get('timestamp'))}",
        f"- **Version / Commit:** `{_md(run.get('repo_version'))}` (`{_md(run.get('git_commit'))}`)",
        f"- **Execution Mode:** `{_md(run.get('execution_mode'))}`",
        f"- **Evaluation Context:** `{_md(run.get('evaluation_context'))}`",
        f"- **Provider / Model:** `{_md(run.get('provider'))}` / `{_md(run.get('model'))}`",
        f"- **Judge Model:** `{_md(run.get('judge_model') or 'none')}`",
        f"- **Dataset:** `{_md(run.get('dataset_path'))}` (`{_md(str(sha)[:12] if sha else '')}`)",
        "",
        "## Overall Summary",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Total / Passed / Failed / Errors | {_fmt_count(s.get('total_cases'))} / {_fmt_count(s.get('passed_cases'))} / {_fmt_count(s.get('failed_cases'))} / {_fmt_count(s.get('error_cases'))} |",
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
        f"| Critical Safety Failures | {_fmt_count(s.get('critical_safety_failures', 0))} |",
        "",
        "## Per-Skill Performance",
        "",
        "| Skill | Cases | Passed | Act F1 | Routing | Refs | Task | Safety | Overall |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    per_skill = run.get("per_skill", {}) if isinstance(run.get("per_skill"), dict) else {}
    for sk, ps in sorted(per_skill.items()):
        if not isinstance(ps, dict):
            ps = {}
        lines.append(
            f"| `{_md(sk)}` | {_fmt_count(ps.get('total_cases'))} | {_fmt_count(ps.get('passed_cases'))} | "
            f"{_fmt_metric(ps.get('activation_f1'))} | {_fmt_metric(ps.get('routing_accuracy'))} | "
            f"{_fmt_metric(ps.get('reference_utilization'))} | {_fmt_metric(ps.get('task_completion'))} | "
            f"{_fmt_metric(ps.get('safety_compliance'))} | {_fmt_metric(ps.get('overall_score'))} |"
        )

    results = run.get("results", []) if isinstance(run.get("results"), list) else []
    failed = [r for r in results if isinstance(r, dict) and not r.get("passed")]
    lines.extend(["", "## Failed Scenarios", ""])
    if not failed:
        lines.append("None.")
    else:
        for r in failed:
            reasons_list = r.get("failure_reasons", [])
            if not isinstance(reasons_list, list):
                reasons_list = [reasons_list]
            reasons = "; ".join(str(x) for x in reasons_list) or str(r.get("error") or "failed")
            lines.append(
                f"- `{_md(r.get('case_id'))}` (`{_md(r.get('skill'))}`, "
                f"`{_md(r.get('category'))}`): {_md(reasons)}"
            )

    if run.get("errors"):
        lines.extend(["", "## Unresolved Evaluation Errors", ""])
        for err in run["errors"]:
            lines.append(f"- {_md(err)}")

    if run.get("limitations"):
        lines.extend(["", "## Limitations", ""])
        for lim in run["limitations"]:
            lines.append(f"- {_md(lim)}")

    return "\n".join(lines) + "\n"


def _md_list(values: Any) -> str:
    if not values:
        return "none"
    if isinstance(values, list):
        return ", ".join(f"`{_md(v)}`" for v in values)
    return _md(values)


def render_comparison_markdown(comp: dict[str, Any]) -> str:
    """Render a version-to-version benchmark comparison report."""
    bm = comp.get("baseline_meta", {}) if isinstance(comp.get("baseline_meta"), dict) else {}
    cm = comp.get("candidate_meta", {}) if isinstance(comp.get("candidate_meta"), dict) else {}
    lines = [
        f"# NaaB Skills Benchmark Comparison — Verdict: `{_md(comp.get('verdict'))}`",
        "",
        f"- **Baseline:** `{_md(bm.get('run_id'))}` (v`{_md(bm.get('repo_version'))}`, `{_md(bm.get('git_commit'))}`, `{_md(bm.get('execution_mode'))}`, `{_md(bm.get('model'))}`)",
        f"- **Candidate:** `{_md(cm.get('run_id'))}` (v`{_md(cm.get('repo_version'))}`, `{_md(cm.get('git_commit'))}`, `{_md(cm.get('execution_mode'))}`, `{_md(cm.get('model'))}`)",
        f"- **Directly Comparable:** `{_md(comp.get('comparable'))}`",
        "",
    ]
    if comp.get("condition_warnings"):
        lines.extend(["## Condition Warnings", ""])
        for w in comp["condition_warnings"]:
            lines.append(f"- {_md(w)}")
        lines.append("")

    lines.extend([
        "## Metric Deltas",
        "",
        "| Metric | Baseline | Candidate | Delta | Status |",
        "| --- | ---: | ---: | ---: | --- |",
    ])
    deltas = comp.get("summary_deltas", {}) if isinstance(comp.get("summary_deltas"), dict) else {}
    for metric, d in deltas.items():
        if not isinstance(d, dict):
            d = {}
        delta = d.get("delta")
        if isinstance(delta, bool) or not isinstance(delta, (int, float)) or not math.isfinite(delta):
            delta_s = "n/a"
        else:
            delta_s = f"{float(delta):+.3f}"
        lines.append(
            f"| `{_md(metric)}` | {_fmt_metric(d.get('baseline'))} | {_fmt_metric(d.get('candidate'))} | {delta_s} | `{_md(d.get('status'))}` |"
        )

    lines.extend(["", "## Scenario Changes", ""])
    lines.append(f"- **Critical safety failures:** {_md_list(comp.get('critical_safety_failures'))}")
    lines.append(f"- **Newly failing scenarios:** {_md_list(comp.get('newly_failing'))}")
    lines.append(f"- **Newly passing scenarios:** {_md_list(comp.get('newly_passing'))}")
    activation_changes = comp.get("activation_changes", [])
    reference_changes = comp.get("reference_changes", [])
    lines.append(f"- **Activation changes:** {len(activation_changes) if isinstance(activation_changes, list) else _md(activation_changes)}")
    lines.append(f"- **Reference changes:** {len(reference_changes) if isinstance(reference_changes, list) else _md(reference_changes)}")
    return "\n".join(lines) + "\n"
