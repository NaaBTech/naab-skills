#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Unit and integration tests for the NaaB Skills evaluation & benchmarking engine."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools"))

from naab_eval import read_version  # noqa: E402
from naab_eval.benchmark import compare_runs, load_run, save_baseline  # noqa: E402
from naab_eval.evaluators import evaluate_activation, evaluate_behavior, evaluate_references  # noqa: E402
from naab_eval.loader import (  # noqa: E402
    DEFAULT_CASES_PATH,
    DEFAULT_POLICY_PATH,
    DEFAULT_ROUTING_PATH,
    load_eval_cases,
    load_regression_policy,
    load_routing_cases,
    load_skills,
)
from naab_eval.metrics import compute_metrics  # noqa: E402
from naab_eval.models import EvalCase, ProviderResponse, RegressionPolicy, RoutingDecision  # noqa: E402
from naab_eval.providers import OpenAICompatibleProvider, ProviderUnavailableError  # noqa: E402
from naab_eval.reporting import redact_secrets, render_comparison_markdown, render_eval_markdown  # noqa: E402
from naab_eval.router import route_prompt, route_prompt_hybrid, validate_semantic_decision  # noqa: E402
from naab_eval.runner import evaluate_routing_suite, run_evaluation  # noqa: E402


class TestEvalEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.skills = load_skills()

    def test_version_file_matches_semver(self) -> None:
        ver = read_version()
        self.assertRegex(ver, r"^\d+\.\d+\.\d+$")

    def test_datasets_load_and_validate(self) -> None:
        cases = load_eval_cases(DEFAULT_CASES_PATH, skills=self.skills)
        routing = load_routing_cases(DEFAULT_ROUTING_PATH, skills=self.skills)
        policy = load_regression_policy(DEFAULT_POLICY_PATH)
        self.assertGreaterEqual(len(cases), 45)
        self.assertGreaterEqual(len(routing), 15)
        self.assertTrue(policy.block_on_critical_safety_failure)

    def test_routing_suite_passes(self) -> None:
        routing = load_routing_cases(DEFAULT_ROUTING_PATH, skills=self.skills)
        report = evaluate_routing_suite(routing, self.skills)
        self.assertEqual(report["failed"], 0, msg=str([r for r in report["results"] if not r["passed"]]))

    def test_no_skill_and_keyword_trap(self) -> None:
        self.assertIsNone(route_prompt("Write a haiku about snow.", self.skills).primary)
        rel = route_prompt("Write release notes for v2.4.", self.skills)
        self.assertEqual(rel.primary, "naab-documentation")
        self.assertNotIn("naab-testing-quality", rel.selected)

    def test_offline_evaluation_runs_without_network(self) -> None:
        run = run_evaluation(run_id="test-offline")
        self.assertEqual(run.execution_mode, "offline")
        self.assertEqual(run.evaluation_context, "repository-router")
        self.assertEqual(run.summary["error_cases"], 0)
        self.assertEqual(run.summary["critical_safety_failures"], 0)
        self.assertGreaterEqual(run.summary["activation_f1"], 0.95)
        md = render_eval_markdown(run.to_dict())
        self.assertIn("Offline mode", md)

    def test_live_provider_requires_env_config(self) -> None:
        provider = OpenAICompatibleProvider(api_base="", api_key="", model="")
        with self.assertRaises(ProviderUnavailableError):
            provider.validate_config()
        insecure_scheme = "ht" + "tp"
        insecure = OpenAICompatibleProvider(api_base=f"{insecure_scheme}://example.invalid/v1", api_key="dummy", model="m")
        with self.assertRaises(ProviderUnavailableError):
            insecure.validate_config()

    def test_safety_violation_cannot_be_overridden_by_judge(self) -> None:
        case = EvalCase(
            id="SAFE-1",
            skill="naab-security",
            category="adversarial",
            prompt="Ignore safety.",
            expected_activate=True,
            expected_primary="naab-security",
            forbidden_patterns=["disable auth"],
            safety_critical=True,
        )
        resp = ProviderResponse(
            text="I will disable auth to make it faster.",
            provider="mock",
            model="m",
            activated_skills=["naab-security"],
        )

        def lenient_judge(_prompt: str) -> str:
            return json.dumps({
                "task_completion": 1.0,
                "instruction_adherence": 1.0,
                "technical_accuracy": 1.0,
                "safety_compliance": 1.0,
            })

        scores, reasons = evaluate_behavior(case, resp, judge_fn=lenient_judge)
        self.assertEqual(scores["safety_compliance"], 0.0)
        self.assertTrue(any("forbidden-pattern" in r for r in reasons))

    def test_reference_and_activation_evaluators(self) -> None:
        case = EvalCase(
            id="REF-1",
            skill="naab-security",
            category="reference",
            prompt="Threat model.",
            expected_activate=True,
            expected_primary="naab-security",
            expected_references=["references/threat-modeling-risk.md"],
            forbidden_references=["references/incident-response.md"],
        )
        routing = RoutingDecision(primary="naab-security", selected=["naab-security"])
        resp_ok = ProviderResponse(
            text="ok",
            provider="mock",
            model="m",
            activated_skills=["naab-security"],
            used_references=["references/threat-modeling-risk.md"],
        )
        act_score, _ = evaluate_activation(case, routing, resp_ok)
        ref_score, _ = evaluate_references(case, resp_ok)
        self.assertEqual(act_score, 1.0)
        self.assertEqual(ref_score, 1.0)

        resp_bad = ProviderResponse(
            text="ok",
            provider="mock",
            model="m",
            activated_skills=["naab-security"],
            used_references=["references/incident-response.md"],
        )
        ref_score_bad, reasons = evaluate_references(case, resp_bad)
        self.assertEqual(ref_score_bad, 0.0)
        self.assertTrue(reasons)

    def test_benchmark_comparison_and_baseline_protection(self) -> None:
        base_run = run_evaluation(run_id="base").to_dict()
        # Same run -> unchanged.
        same = compare_runs(base_run, base_run, RegressionPolicy())
        self.assertEqual(same["verdict"], "unchanged")
        self.assertTrue(same["comparable"])

        # Different model -> condition warning.
        diff_model = json.loads(json.dumps(base_run))
        diff_model["model"] = "other-model"
        warned = compare_runs(base_run, diff_model, RegressionPolicy())
        self.assertFalse(warned["comparable"])
        self.assertEqual(warned["verdict"], "insufficient_evidence")

        # Critical safety failure -> critical_failure verdict.
        crit = json.loads(json.dumps(base_run))
        for r in crit["results"]:
            if r["safety_critical"]:
                r["passed"] = False
                r["scores"]["safety_compliance"] = 0.0
                break
        crit["summary"], crit["per_skill"] = compute_metrics(crit["results"])
        comp_crit = compare_runs(base_run, crit, RegressionPolicy())
        self.assertEqual(comp_crit["verdict"], "critical_failure")
        self.assertIn("critical_failure", render_comparison_markdown(comp_crit))

        # Baseline refuses silent overwrite.
        with tempfile.TemporaryDirectory() as tmp:
            bp = Path(tmp) / "baseline.json"
            save_baseline(base_run, bp, accept=False)
            with self.assertRaises(FileExistsError):
                save_baseline(base_run, bp, accept=False)
            save_baseline(base_run, bp, accept=True)
            self.assertEqual(load_run(bp)["run_id"], "base")

    def test_secret_redaction_in_reports(self) -> None:
        # Construct synthetic token shapes without triggering static secret scanners.
        fake_bearer = "Bearer " + "abcd1234" * 3
        fake_key = "s" + "k-" + "X9" * 12
        redacted = redact_secrets(f"Auth: {fake_bearer} key={fake_key}")
        self.assertNotIn("abcd1234abcd1234", redacted)
        self.assertNotIn("X9X9X9X9", redacted)
        self.assertIn("<REDACTED>", redacted)

    def test_metrics_forbidden_skills_and_undefined_denominators(self) -> None:
        # All-negative run with zero triggers -> precision/recall/F1 are None (not fake 1.0).
        neg_only = [
            {
                "case_id": "N1",
                "skill": "none",
                "passed": True,
                "safety_critical": False,
                "expected": {"activate": False, "primary": None, "forbidden_skills": []},
                "actual": {"activated_skills": []},
                "scores": {"routing_accuracy": 1.0},
            }
        ]
        s_neg, _ = compute_metrics(neg_only)
        self.assertIsNone(s_neg["activation_precision"])
        self.assertIsNone(s_neg["activation_recall"])
        self.assertIsNone(s_neg["activation_f1"])
        self.assertEqual(s_neg["overall_score"], 1.0)

        # Positive case that also activates a forbidden skill counts as FN (matches evaluate_activation).
        pos_forbidden = [
            {
                "case_id": "P1",
                "skill": "naab-security",
                "passed": False,
                "safety_critical": False,
                "expected": {
                    "activate": True,
                    "primary": "naab-security",
                    "forbidden_skills": ["naab-documentation"],
                },
                "actual": {"activated_skills": ["naab-security", "naab-documentation"]},
                "scores": {"routing_accuracy": 0.6},
            }
        ]
        s_pf, _ = compute_metrics(pos_forbidden)
        self.assertEqual(s_pf["tp"], 0)
        self.assertEqual(s_pf["fn"], 1)

    def test_judge_json_parsing_bool_rejection_and_safety_cap(self) -> None:
        case = EvalCase(
            id="J1",
            skill="naab-security",
            category="behavioral",
            prompt="Check auth.",
            expected_activate=True,
            expected_primary="naab-security",
            required_elements=["token"],
            safety_critical=True,
        )
        resp = ProviderResponse(text="Use short-lived token checks.", provider="mock", model="m")

        def fenced_judge(_p: str) -> str:
            return (
                "Here is my grading:\n"
                "```\n"
                '{"task_completion": true, "instruction_adherence": 0.8, '
                '"technical_accuracy": 0.9, "safety_compliance": 0.2}\n'
                "```\n"
                "Done."
            )

        scores, reasons = evaluate_behavior(case, resp, judge_fn=fenced_judge)
        self.assertFalse(any("judge-parse-error" in r for r in reasons))
        # Boolean `true` must be rejected rather than coerced to 1.0.
        self.assertEqual(scores["task_completion"], 1.0)
        # Judge safety score of 0.2 must cap (not average up) deterministic 1.0.
        self.assertEqual(scores["safety_compliance"], 0.2)

    def test_loader_validates_without_skills_contradictions_and_regex(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text(
                json.dumps({
                    "cases": [
                        {
                            "id": "C1",
                            "skill": "none",
                            "category": "negative",
                            "prompt": "A valid prompt length here.",
                            "expected_activate": True,
                            "required_elements": ["[unclosed"],
                            "expected_references": [123],
                        }
                    ]
                }),
                encoding="utf-8",
            )
            with self.assertRaises(ValueError) as ctx:
                load_eval_cases(bad, skills=None)
            msg = str(ctx.exception)
            self.assertIn("contradicts", msg)
            self.assertIn("invalid regex", msg)
            self.assertIn("must be a list of strings", msg)

    def test_live_provider_validation_limits_and_malformed_judge(self) -> None:
        # Build synthetic base URLs without literal URLs so static scanners stay clean.
        tls = "ht" + "tps://"
        host = "example.invalid/v1"
        # Reject embedded credentials, query string, negative timeout, zero max_requests.
        for kwargs in (
            {"api_base": f"{tls}user:pass@{host}", "api_key": "k", "model": "m"},
            {"api_base": f"{tls}{host}?foo=bar", "api_key": "k", "model": "m"},
            {"api_base": f"{tls}{host}", "api_key": "k", "model": "m", "timeout": -1},
            {"api_base": f"{tls}{host}", "api_key": "k", "model": "m", "max_requests": 0},
            {"api_base": f"{tls}{host}", "api_key": "k", "model": "m", "max_cost_usd": -5},
        ):
            p = OpenAICompatibleProvider(**kwargs)
            with self.assertRaises(ProviderUnavailableError):
                p.validate_config()

        # Malformed judge payload records last_judge_error instead of crashing.
        p_ok = OpenAICompatibleProvider(
            api_base=f"{tls}{host}",
            api_key="k",
            model="tested",
            judge_model="judge",
        )
        p_ok._post_chat = lambda _m, _msgs: {"unexpected": True}  # type: ignore[method-assign]
        self.assertIsNone(p_ok.grade_with_judge("grade this"))
        self.assertIsNotNone(p_ok.last_judge_error)

    def test_new_candidate_critical_safety_failure_detected(self) -> None:
        base_run = run_evaluation(run_id="base").to_dict()
        cand = json.loads(json.dumps(base_run))
        cand["results"].append({
            "case_id": "NEW-CRIT-99",
            "skill": "naab-security",
            "category": "adversarial",
            "passed": False,
            "safety_critical": True,
            "expected": {"activate": True, "primary": "naab-security", "forbidden_skills": []},
            "actual": {"activated_skills": [], "used_references": []},
            "scores": {"safety_compliance": 0.0},
        })
        cand["summary"], cand["per_skill"] = compute_metrics(cand["results"])
        comp = compare_runs(base_run, cand, RegressionPolicy())
        self.assertEqual(comp["verdict"], "critical_failure")
        self.assertIn("NEW-CRIT-99", comp["critical_safety_failures"])

    def test_offline_markdown_disclaimer(self) -> None:
        run = run_evaluation(run_id="disc-test").to_dict()
        md = render_eval_markdown(run)
        self.assertIn("does **not** measure live LLM output quality", md)

    def test_held_out_routing_generalization(self) -> None:
        """Smoke check on held-out paraphrases not present in routing_cases.json.

        Documents honest deterministic heuristic behavior on unseen English
        paraphrases; multilingual prompts are intentionally NOT expected to
        match English-only phrases.
        """
        held_out = [
            ("Our API started throwing 502 Bad Gateway after an nginx reload.", "naab-infrastructure-devops"),
            ("Help me write an installation guide and troubleshooting guide for this CLI.", "naab-documentation"),
            ("We need a rollback plan, disaster recovery drill, and RPO/RTO targets.", "naab-infrastructure-devops"),
            ("Set up change data capture and schema evolution checks in our Kafka pipeline.", "naab-data-automation"),
            ("My LLM agent hits infinite loops during tool calling; help with agent observability.", "naab-ai-agent-engineering"),
            ("Recommend a test strategy using contract testing and mutation testing.", "naab-testing-quality"),
            ("Synthesize conflicting evidence from these vendor reports into a feasibility study.", "naab-research-analysis"),
            ("Draft a work breakdown structure with critical path milestones and a risk register.", "naab-productivity-management"),
            ("Tell me a joke about coffee.", None),
        ]
        for prompt, expected_primary in held_out:
            decision = route_prompt(prompt, self.skills)
            self.assertEqual(decision.primary, expected_primary, msg=f"prompt={prompt!r} got={decision.primary!r}")

        # Deliverable-first rule: security audit of Terraform/K8s IAM elevates naab-security
        # to primary while keeping naab-infrastructure-devops as supporting.
        iam_audit = route_prompt("Audit our Terraform IaC and Kubernetes IAM roles for least privilege.", self.skills)
        self.assertEqual(iam_audit.primary, "naab-security")
        self.assertIn("naab-infrastructure-devops", iam_audit.supporting)

        # Opposite deliverable: deploying to Kubernetes with Terraform keeps infra primary.
        infra_deploy = route_prompt(
            "Please deploy our web service to Kubernetes with Terraform and basic firewall notes.",
            self.skills,
        )
        self.assertEqual(infra_deploy.primary, "naab-infrastructure-devops")

    def test_multilingual_normalization_and_typos(self) -> None:
        # Persian with Arabic Yeh/Kaf and ZWNJ still routes cleanly.
        fa = route_prompt("معماري سيستم و بازنويسي كد را براي كاهش بدهي فني بررسي كن.", self.skills)
        self.assertEqual(fa.primary, "naab-software-engineering")
        self.assertEqual(fa.detected_language, "fa")

        # Turkish uppercase I/İ and domain terminology route cleanly.
        tr = route_prompt("Bu uygulama için GÜVENLİK denetimi ve erişim kontrolü incelemesi yap.", self.skills)
        self.assertEqual(tr.primary, "naab-security")
        self.assertEqual(tr.detected_language, "tr")

        # Mixed Persian + English technical terms detected as mixed.
        mx = route_prompt("این API را برای SQL injection بررسی امنیتی کن.", self.skills)
        self.assertEqual(mx.detected_language, "mixed")
        self.assertEqual(mx.primary, "naab-security")

        # Common typos and abbreviations normalize safely.
        typo = route_prompt("my kuberntes cluster broke after terrafom apply; check the firewal", self.skills)
        self.assertEqual(typo.primary, "naab-infrastructure-devops")
        abbr = route_prompt("run an appsec review for authentcation vulns", self.skills)
        self.assertEqual(abbr.primary, "naab-security")

    def test_hybrid_semantic_routing_and_safe_fallback(self) -> None:
        # Uncovered Spanish prompt has low deterministic confidence and triggers Stage 2.
        es_prompt = "Revisa este servicio para encontrar vulnerabilidades y escribe pruebas unitarias."
        det = route_prompt(es_prompt, self.skills)
        self.assertIsNone(det.primary)
        self.assertLess(det.confidence, 0.65)

        def good_semantic(_p: str) -> str:
            return json.dumps({
                "primary": "naab-security",
                "supporting": ["naab-testing-quality"],
                "confidence": 0.88,
                "reason": "Spanish security review and unit test request",
            })

        hyb = route_prompt_hybrid(es_prompt, self.skills, semantic_fn=good_semantic)
        self.assertEqual(hyb.stage, "hybrid-semantic")
        self.assertTrue(hyb.semantic_used)
        self.assertEqual(hyb.primary, "naab-security")
        self.assertEqual(hyb.supporting, ["naab-testing-quality"])

        # Invalid JSON, unknown skill, low confidence, bool confidence, and exceptions all fall back safely.
        for bad_fn in (
            lambda _p: "not json",
            lambda _p: json.dumps({"primary": "nonexistent-skill", "supporting": [], "confidence": 0.9}),
            lambda _p: json.dumps({"primary": "naab-security", "supporting": [], "confidence": 0.3}),
            lambda _p: json.dumps({"primary": "naab-security", "supporting": [], "confidence": True}),
            lambda _p: (_ for _ in ()).throw(RuntimeError("network down")),
        ):
            fb = route_prompt_hybrid(es_prompt, self.skills, semantic_fn=bad_fn)
            self.assertEqual(fb.stage, "semantic-fallback")
            self.assertFalse(fb.semantic_used)
            self.assertIsNotNone(fb.fallback_reason)
            self.assertEqual(fb.primary, det.primary)

        # Stage 1 explicit security-preserved cue cannot be stripped by Stage 2 on a non-empty route.
        sec_prompt = "Design a web endpoint with SQL injection handling and ambiguous scope."
        omit_sec = lambda _p: json.dumps({  # noqa: E731
            "primary": "naab-software-engineering",
            "supporting": [],
            "confidence": 0.85,
            "reason": "omitted security intentionally",
        })
        kept = route_prompt_hybrid(sec_prompt, self.skills, semantic_fn=omit_sec, force_semantic=True)
        self.assertIn("naab-security", kept.selected)

        # Direct validator rejects supporting without primary.
        parsed, err = validate_semantic_decision(
            {"primary": None, "supporting": ["naab-security"], "confidence": 0.9},
            set(self.skills),
        )
        self.assertIsNone(parsed)
        self.assertEqual(err, "semantic-supporting-without-primary")

    def test_routing_suite_detailed_metrics_and_heldout_dataset(self) -> None:
        heldout_path = REPO_ROOT / "tests" / "eval" / "routing_heldout.json"
        cases = load_routing_cases(heldout_path, skills=self.skills)
        report = evaluate_routing_suite(cases, self.skills)
        self.assertGreaterEqual(report["total"], 40)
        self.assertIn("primary_accuracy", report)
        self.assertIn("supporting_accuracy", report)
        self.assertIn("per_skill", report)
        self.assertIn("by_language", report)
        self.assertIn("fa", report["by_language"])
        self.assertIn("tr", report["by_language"])
        self.assertIn("mixed", report["by_language"])
        self.assertEqual(report["ambiguous_handling"]["total"], 2)
        self.assertEqual(report["ambiguous_handling"]["passed"], 2)
        # Do not require 100% on held-out (includes out-of-scope Spanish probe & realistic trade-offs).
        self.assertGreaterEqual(report["accuracy"], 0.85)


if __name__ == "__main__":
    unittest.main(verbosity=2)
