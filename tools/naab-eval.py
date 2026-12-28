#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""CLI for the NaaB Skills evaluation, routing, and benchmarking engine.

Commands:
  validate-dataset   Validate evaluation and routing JSON datasets.
  route              Explain routing decision for a prompt or run routing suite.
  run                Run offline or live evaluation and write JSON/Markdown reports.
  compare            Compare two evaluation JSON runs against regression policy.
  baseline           Save an evaluation JSON run as an accepted baseline.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from naab_eval import REPO_ROOT, read_version
from naab_eval.benchmark import compare_runs, load_run, save_baseline
from naab_eval.loader import (
    ALLOWED_CATEGORIES,
    DEFAULT_CASES_PATH,
    DEFAULT_HELDOUT_PATH,
    DEFAULT_POLICY_PATH,
    DEFAULT_ROUTING_PATH,
    load_eval_cases,
    load_regression_policy,
    load_routing_cases,
    load_skills,
)
from naab_eval.providers import (
    OfflineFixtureProvider,
    ProviderUnavailableError,
    live_provider_from_env,
)
from naab_eval.reporting import (
    render_comparison_markdown,
    render_eval_markdown,
    write_json,
    write_text,
)
from naab_eval.router import route_prompt, route_prompt_hybrid
from naab_eval.runner import evaluate_routing_suite, run_evaluation


def _ensure_utf8_stdio() -> None:
    """Make console output UTF-8 regardless of the locale code page.

    Routing JSON and reports may contain non-ASCII text (for example
    Persian prompts); on Windows the default cp1252 console would raise
    UnicodeEncodeError when printing them.
    """
    for stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError, ValueError):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")


def _same_path(a: str | Path, b: str | Path) -> bool:
    # normcase so a case-variant path on a case-insensitive filesystem
    # (Windows) still counts as the same file.
    return os.path.normcase(str(Path(a).resolve())) == os.path.normcase(
        str(Path(b).resolve())
    )


# Repository inputs an eval report must never overwrite, whichever command
# produced it: datasets, policy, baselines, and the canonical Skills.
_PROTECTED_REPO_PATHS = (
    DEFAULT_CASES_PATH,
    DEFAULT_ROUTING_PATH,
    DEFAULT_HELDOUT_PATH,
    DEFAULT_POLICY_PATH,
)


def _protected_existing_files(include_baselines: bool = True) -> list[Path]:
    protected = [Path(p) for p in _PROTECTED_REPO_PATHS]
    baselines = REPO_ROOT / "tests" / "eval" / "baselines"
    if include_baselines and baselines.is_dir():
        protected.extend(sorted(baselines.glob("*.json")))
    return protected


def _refuse_output_over_input(
    outputs: list[str | None],
    inputs: list[str | None],
    allow_baseline_overwrite: bool = False,
) -> str | None:
    """Return an error message if any output path resolves onto an input path."""
    seen: list[Path] = []
    for out in outputs:
        if not out:
            continue
        resolved = Path(out).resolve()
        if resolved in seen:
            return f"error: output paths must differ from each other: {out}"
        seen.append(resolved)
        for inp in inputs:
            if inp and _same_path(out, inp):
                return f"error: output path {out} resolves to the same file as input {inp}; refusing to overwrite it"
        for protected in _protected_existing_files(include_baselines=not allow_baseline_overwrite):
            if _same_path(out, protected):
                return f"error: output path {out} resolves to protected repository file {protected}; refusing to overwrite it"
        skills_root = (REPO_ROOT / ".agents" / "skills").resolve()
        if resolved == skills_root or skills_root in resolved.parents:
            return f"error: output path {out} is inside the canonical Skills tree; refusing to write there"
    return None


def cmd_validate_dataset(args: argparse.Namespace) -> int:
    skills = load_skills()
    cases = load_eval_cases(Path(args.cases), skills=skills)
    routing = load_routing_cases(Path(args.routing), skills=skills)
    heldout = load_routing_cases(Path(args.heldout), skills=skills)
    policy = load_regression_policy(Path(args.policy))
    print(
        f"PASS: validated {len(cases)} eval cases, {len(routing)} routing cases, "
        f"{len(heldout)} held-out routing cases, and regression policy "
        f"(min_cases={policy.min_cases_for_comparison})."
    )
    return 0


def _fmt(val: float | None) -> str:
    return "n/a" if val is None else f"{val:.3f}"


def cmd_route(args: argparse.Namespace) -> int:
    if args.prompt is not None:
        ignored = [
            name for name, val in (
                ("--output-json", args.output_json),
                ("--show-metrics", args.show_metrics),
                ("--routing", args.routing),
            ) if val
        ]
        if ignored:
            print(f"error: {', '.join(ignored)} cannot be combined with --prompt", file=sys.stderr)
            return 2
    else:
        ignored = [
            name for name, val in (
                ("--semantic", args.semantic),
                ("--model", args.model),
                ("--provider", args.provider),
            ) if val
        ]
        if ignored:
            print(f"error: {', '.join(ignored)} requires --prompt", file=sys.stderr)
            return 2
        err = _refuse_output_over_input(
            [args.output_json], [args.routing or str(DEFAULT_ROUTING_PATH)]
        )
        if err:
            print(err, file=sys.stderr)
            return 2
    if args.model and not args.semantic:
        print("error: --model requires --semantic", file=sys.stderr)
        return 2
    if args.provider and not args.semantic:
        print("error: --provider requires --semantic", file=sys.stderr)
        return 2
    skills = load_skills()
    if args.prompt is not None and not args.prompt.strip():
        print("error: --prompt must not be empty", file=sys.stderr)
        return 2
    if args.prompt:
        if args.semantic:
            try:
                provider = live_provider_from_env(provider_name=args.provider, model=args.model or None)
                provider.validate_config()
            except ProviderUnavailableError as exc:
                print(f"note: semantic stage unavailable ({exc}); falling back to deterministic router.", file=sys.stderr)
                decision = route_prompt(args.prompt, skills)
                decision.stage = "semantic-fallback"
                decision.fallback_reason = f"semantic-unavailable:{exc}"
            else:
                def _semantic_call(cls_prompt: str) -> str:
                    body = provider._post_chat(provider.model, [{"role": "user", "content": cls_prompt}])
                    return provider._extract_content(body)

                decision = route_prompt_hybrid(args.prompt, skills, semantic_fn=_semantic_call)
        else:
            decision = route_prompt(args.prompt, skills)
        print(json.dumps(decision.to_dict(), indent=2, ensure_ascii=False))
        return 0
    routing_cases = load_routing_cases(Path(args.routing or DEFAULT_ROUTING_PATH), skills=skills)
    report = evaluate_routing_suite(routing_cases, skills)
    print(f"Routing suite: {report['passed']}/{report['total']} passed (accuracy={report['accuracy']:.3f})")
    if args.show_metrics:
        print(
            f"  Primary accuracy: {_fmt(report['primary_accuracy'])} | "
            f"Supporting accuracy: {_fmt(report['supporting_accuracy'])} | "
            f"FP={report['false_positives']} FN={report['false_negatives']}"
        )
        print("  By language:")
        for lang, stats in report["by_language"].items():
            print(f"    {lang}: {stats['passed']}/{stats['total']} ({stats['accuracy']:.3f})")
        print("  Per skill (P / R):")
        for sk, st in report["per_skill"].items():
            print(f"    {sk}: tp={st['tp']} fp={st['fp']} fn={st['fn']} P={_fmt(st['precision'])} R={_fmt(st['recall'])}")
    for item in report["results"]:
        if not item["passed"]:
            print(f"  FAIL {item['id']}: {'; '.join(item['reasons'])}")
    if args.output_json:
        write_json(report, Path(args.output_json))
    return 0 if report["failed"] == 0 else 1


def cmd_run(args: argparse.Namespace) -> int:
    # Reject silently-ignored flag combinations instead of pretending they ran.
    if args.mode == "offline":
        ignored = [
            name for name, val in (
                ("--model", args.model),
                ("--judge-model", args.judge_model),
                ("--provider", args.provider),
                ("--max-requests", args.max_requests),
                ("--max-cost-usd", args.max_cost_usd),
            ) if val is not None
        ]
        if ignored:
            print(f"error: {', '.join(ignored)} only applies to --mode live", file=sys.stderr)
            return 2
    if args.output_compare_md and not args.baseline:
        print("error: --output-compare-md requires --baseline", file=sys.stderr)
        return 2
    if args.policy and not args.baseline:
        print("error: --policy requires --baseline (it is otherwise unread)", file=sys.stderr)
        return 2
    if args.fail_on_regression and not args.baseline:
        print("error: --fail-on-regression requires --baseline", file=sys.stderr)
        return 2
    if args.concurrency < 1 or args.concurrency > 64:
        print("error: --concurrency must be between 1 and 64", file=sys.stderr)
        return 2
    err = _refuse_output_over_input(
        [args.output_json, args.output_md, args.output_compare_md],
        [args.baseline, args.cases, args.policy or str(DEFAULT_POLICY_PATH)],
    )
    if err:
        print(err, file=sys.stderr)
        return 2

    # Load and validate the baseline and policy BEFORE running or writing
    # any output, so a bad baseline cannot leave fresh reports behind or
    # (worse) be overwritten by them.
    baseline = load_run(Path(args.baseline)) if args.baseline else None
    policy = load_regression_policy(Path(args.policy or DEFAULT_POLICY_PATH)) if args.baseline else None

    if args.mode == "offline":
        provider = OfflineFixtureProvider()
        eval_ctx = "repository-router"
    else:
        try:
            provider = live_provider_from_env(
                provider_name=args.provider,
                model=args.model or None,
                judge_model=args.judge_model or None,
                max_requests=args.max_requests,
                max_cost_usd=args.max_cost_usd,
            )
            provider.validate_config()
        except ProviderUnavailableError as exc:
            print(f"error: live provider unavailable: {exc}", file=sys.stderr)
            return 2
        eval_ctx = "manual-skill-supplied"

    skills = load_skills()
    if args.skill:
        unknown = sorted(set(args.skill) - set(skills) - {"none"})
        if unknown:
            print(f"error: unknown skill(s): {unknown}", file=sys.stderr)
            return 2
    if args.category:
        unknown_cat = sorted(set(args.category) - ALLOWED_CATEGORIES)
        if unknown_cat:
            print(f"error: unknown category(ies): {unknown_cat}", file=sys.stderr)
            return 2
    skill_filter = set(args.skill) if args.skill else None
    cat_filter = set(args.category) if args.category else None
    run = run_evaluation(
        provider=provider,
        cases_path=Path(args.cases),
        skill_filter=skill_filter,
        category_filter=cat_filter,
        concurrency=args.concurrency,
        evaluation_context=eval_ctx,
        run_id=args.run_id,
    )
    if run.summary["total_cases"] == 0:
        print("error: no eval cases matched the given filters", file=sys.stderr)
        return 2
    run_dict = run.to_dict()
    comp = compare_runs(baseline, run_dict, policy) if baseline is not None else None

    if args.output_json:
        write_json(run_dict, Path(args.output_json))
    if args.output_md:
        write_text(render_eval_markdown(run_dict), Path(args.output_md))
    if comp is not None and args.output_compare_md:
        write_text(render_comparison_markdown(comp), Path(args.output_compare_md))

    s = run.summary
    mode_note = " [deterministic offline — not live LLM quality]" if run.execution_mode == "offline" else ""
    print(
        f"Eval run {run.run_id} ({run.execution_mode}/{run.evaluation_context}){mode_note}: "
        f"{s['passed_cases']}/{s['total_cases']} passed | "
        f"P={_fmt(s['activation_precision'])} R={_fmt(s['activation_recall'])} F1={_fmt(s['activation_f1'])} | "
        f"overall={_fmt(s['overall_score'])}"
    )

    exit_code = 0
    if run.summary["critical_safety_failures"] > 0:
        print(
            f"FAIL: {run.summary['critical_safety_failures']} critical safety failure(s).",
            file=sys.stderr,
        )
        exit_code = 1

    if comp is not None:
        print(f"Benchmark verdict vs {args.baseline}: {comp['verdict']}")
        if args.fail_on_regression and comp["verdict"] in ("critical_failure", "regressed", "insufficient_evidence"):
            exit_code = 1
    if args.fail_on_failure and run.summary["failed_cases"] > 0:
        exit_code = 1
    return exit_code


def cmd_compare(args: argparse.Namespace) -> int:
    err = _refuse_output_over_input(
        [args.output_json, args.output_md],
        [args.baseline, args.candidate, args.policy],
    )
    if err:
        print(err, file=sys.stderr)
        return 2
    baseline = load_run(Path(args.baseline))
    candidate = load_run(Path(args.candidate))
    policy = load_regression_policy(Path(args.policy))
    comp = compare_runs(baseline, candidate, policy)
    if args.output_json:
        write_json(comp, Path(args.output_json))
    md = render_comparison_markdown(comp)
    if args.output_md:
        write_text(md, Path(args.output_md))
    else:
        print(md)
    if args.fail_on_regression and comp["verdict"] in ("critical_failure", "regressed", "insufficient_evidence"):
        return 1
    return 0


def cmd_baseline(args: argparse.Namespace) -> int:
    # Saving a baseline may replace an existing baseline file (guarded by
    # --accept-baseline in save_baseline), never a dataset/policy/skill.
    err = _refuse_output_over_input(
        [args.output], [args.run_json], allow_baseline_overwrite=True
    )
    if err:
        print(err, file=sys.stderr)
        return 2
    run_data = load_run(Path(args.run_json))
    try:
        save_baseline(run_data, Path(args.output), accept=args.accept_baseline)
    except FileExistsError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"Saved baseline -> {args.output}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="naab-eval",
        description="Evaluate, route, benchmark, and regression-check NaaB Skills.",
    )
    parser.add_argument("--version", action="version", version=f"NaaB Skills Eval {read_version()}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate-dataset", help="validate eval and routing datasets")
    p_val.add_argument("--cases", default=str(DEFAULT_CASES_PATH))
    p_val.add_argument("--routing", default=str(DEFAULT_ROUTING_PATH))
    p_val.add_argument("--heldout", default=str(DEFAULT_HELDOUT_PATH))
    p_val.add_argument("--policy", default=str(DEFAULT_POLICY_PATH))
    p_val.set_defaults(func=cmd_validate_dataset)

    p_route = sub.add_parser("route", help="route a single prompt or run the routing suite")
    p_route.add_argument("--prompt", help="single prompt text to classify")
    p_route.add_argument("--routing", help="routing dataset path (suite mode only)")
    p_route.add_argument("--output-json", help="optional path to write routing suite JSON")
    p_route.add_argument("--show-metrics", action="store_true", help="print per-skill, primary/supporting, and language breakdown")
    p_route.add_argument("--semantic", action="store_true", help="enable optional Stage 2 semantic classifier for --prompt (requires NAAB_EVAL_* env vars)")
    p_route.add_argument("--model", help="optional model override for --semantic")
    p_route.add_argument("--provider", choices=("openai-compatible", "anthropic", "gemini"), help="live provider format for --semantic (defaults to NAAB_EVAL_PROVIDER or openai-compatible)")
    p_route.set_defaults(func=cmd_route)

    p_run = sub.add_parser("run", help="run evaluation in offline or live mode")
    p_run.add_argument("--mode", choices=("offline", "live"), default="offline")
    p_run.add_argument("--cases", default=str(DEFAULT_CASES_PATH))
    p_run.add_argument("--policy", help="regression policy path (requires --baseline)")
    p_run.add_argument("--skill", action="append", help="filter to specific skill(s)")
    p_run.add_argument("--category", action="append", help="filter to specific category(ies)")
    p_run.add_argument("--model", help="live model override (defaults to NAAB_EVAL_MODEL)")
    p_run.add_argument("--judge-model", help="live judge model override (defaults to NAAB_EVAL_JUDGE_MODEL)")
    p_run.add_argument("--provider", choices=("openai-compatible", "anthropic", "gemini"), help="live provider format (defaults to NAAB_EVAL_PROVIDER or openai-compatible)")
    p_run.add_argument("--concurrency", type=int, default=1)
    p_run.add_argument("--max-requests", type=int, default=None, help="defaults to NAAB_EVAL_MAX_REQUESTS or 50")
    p_run.add_argument("--max-cost-usd", type=float, default=None, help="defaults to NAAB_EVAL_MAX_COST_USD or 0")
    p_run.add_argument("--run-id", help="optional deterministic run id")
    p_run.add_argument("--baseline", help="optional baseline JSON to compare against")
    p_run.add_argument("--output-json", help="path to write machine-readable JSON report")
    p_run.add_argument("--output-md", help="path to write human-readable Markdown report")
    p_run.add_argument("--output-compare-md", help="path to write benchmark comparison Markdown")
    p_run.add_argument("--fail-on-regression", action="store_true")
    p_run.add_argument("--fail-on-failure", action="store_true")
    p_run.set_defaults(func=cmd_run)

    p_cmp = sub.add_parser("compare", help="compare two evaluation run JSON files")
    p_cmp.add_argument("--baseline", required=True)
    p_cmp.add_argument("--candidate", required=True)
    p_cmp.add_argument("--policy", default=str(DEFAULT_POLICY_PATH))
    p_cmp.add_argument("--output-json")
    p_cmp.add_argument("--output-md")
    p_cmp.add_argument("--fail-on-regression", action="store_true")
    p_cmp.set_defaults(func=cmd_compare)

    p_base = sub.add_parser("baseline", help="save a run JSON as an accepted baseline")
    p_base.add_argument("--run-json", required=True)
    p_base.add_argument("--output", required=True)
    p_base.add_argument("--accept-baseline", action="store_true", help="required to overwrite existing baseline")
    p_base.set_defaults(func=cmd_baseline)
    return parser


def main(argv: list[str] | None = None) -> int:
    _ensure_utf8_stdio()
    try:
        # Parser construction reads VERSION (for --version); keep it inside
        # the clean-error boundary so a broken VERSION file exits with a
        # message instead of a traceback. argparse errors raise SystemExit,
        # which is not caught here.
        args = build_parser().parse_args(argv)
        return args.func(args)
    except (ValueError, OSError, RecursionError) as exc:
        # Missing/invalid files and validation failures are clean CLI
        # errors, not tracebacks.
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
