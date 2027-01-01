#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors
# SPDX-License-Identifier: Apache-2.0
"""Unit and integration tests for the NaaB Skills evaluation & benchmarking engine."""

from __future__ import annotations

import contextlib
import hashlib
import copy
import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools"))

from naab_eval import read_version  # noqa: E402
from naab_eval.benchmark import compare_runs, load_run, save_baseline  # noqa: E402
from naab_eval.evaluators import (  # noqa: E402
    evaluate_activation,
    evaluate_behavior,
    evaluate_references,
    evaluate_routing,
)
from naab_eval.loader import (  # noqa: E402
    DEFAULT_CASES_PATH,
    DEFAULT_POLICY_PATH,
    DEFAULT_ROUTING_PATH,
    current_git_commit,
    load_eval_cases,
    load_regression_policy,
    load_routing_cases,
    load_skills,
    validate_case_dict,
)
from naab_eval.metrics import compute_metrics  # noqa: E402
from naab_eval.models import (  # noqa: E402
    EvalCase,
    ProviderResponse,
    RegressionPolicy,
    RoutingDecision,
)
from naab_eval.providers import (  # noqa: E402
    AnthropicMessagesProvider,
    GeminiProvider,
    OpenAICompatibleProvider,
    ProviderUnavailableError,
    _estimate_cost_usd,
    _NoAuthRedirectHandler,
    _safe_token_count,
    live_provider_from_env,
)
from naab_eval.reporting import (  # noqa: E402
    redact_secrets,
    render_comparison_markdown,
    render_eval_markdown,
    write_json,
)
from naab_eval.router import (  # noqa: E402
    route_prompt,
    route_prompt_hybrid,
    suggest_references,
    validate_semantic_decision,
)
from naab_eval.runner import evaluate_routing_suite, run_evaluation  # noqa: E402


class TestEvalEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.skills = load_skills()

    def test_version_file_matches_semver(self) -> None:
        ver = read_version()
        self.assertRegex(ver, r"^\d+\.\d+\.\d+$")
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "VERSION"
            bad.write_text("not-a-version\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                read_version(bad)
            bad.write_text("1.2.3\n", encoding="utf-8")
            self.assertEqual(read_version(bad), "1.2.3")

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

    def test_multilingual_ascii_phrases_not_double_counted(self) -> None:
        # "readme" exists in the English and several multilingual packs; it
        # must score once (strong 3 + moderate 1 + doc rule 2), not once per pack.
        decision = route_prompt("Write a README for this project", self.skills)
        self.assertEqual(decision.primary, "naab-documentation")
        self.assertEqual(decision.scores.get("naab-documentation"), 6.0)
        readme_reasons = [
            r for r in decision.reasons.get("naab-documentation", []) if r.rsplit(":", 1)[-1] == "readme"
        ]
        self.assertEqual(len(readme_reasons), 1, msg=str(decision.reasons))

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

    def test_anthropic_and_gemini_live_providers(self) -> None:
        tls = "ht" + "tps://"
        env = {
            "NAAB_EVAL_PROVIDER": "anthropic",
            "NAAB_EVAL_API_BASE": f"{tls}example.invalid/v1",
            "NAAB_EVAL_API_KEY": "k",
            "NAAB_EVAL_MODEL": "claude-test",
        }
        with mock.patch.dict(os.environ, env, clear=False):
            p = live_provider_from_env()
        self.assertIsInstance(p, AnthropicMessagesProvider)
        self.assertEqual(p.name, "anthropic-messages")
        messages = [
            {"role": "system", "content": "sys prompt"},
            {"role": "user", "content": "hello"},
        ]
        url, body, headers = p._request_spec("claude-test", messages)
        self.assertEqual(url, f"{tls}example.invalid/v1/messages")
        self.assertEqual(body["system"], "sys prompt")
        self.assertEqual(body["max_tokens"], AnthropicMessagesProvider.DEFAULT_MAX_TOKENS)
        self.assertEqual(body["messages"], [{"role": "user", "content": "hello"}])
        self.assertEqual(headers.get("x-api-key"), "k")
        self.assertEqual(headers.get("anthropic-version"), AnthropicMessagesProvider.ANTHROPIC_VERSION)
        self.assertNotIn("Authorization", headers)
        p.max_tokens = 256
        _, body, _ = p._request_spec("claude-test", messages)
        self.assertEqual(body["max_tokens"], 256)
        anth_body = {
            "content": [{"type": "text", "text": "answer"}],
            "usage": {"input_tokens": 10, "output_tokens": 5},
        }
        p._post_chat = lambda _m, _msgs: anth_body  # type: ignore[method-assign]
        case = EvalCase(
            id="PROV-1", skill="naab-security", category="behavioral",
            prompt="Check auth please.", expected_activate=True,
        )
        resp = p.evaluate_case(case, route_prompt(case.prompt, self.skills), self.skills)
        self.assertIsNone(resp.error)
        self.assertEqual(resp.text, "answer")
        self.assertEqual(resp.prompt_tokens, 10)
        self.assertEqual(resp.completion_tokens, 5)
        self.assertIsNone(p.grade_with_judge("grade"))
        for bad in ({"content": []}, {"content": [{"type": "tool_use"}]}, {}):
            with self.assertRaises(ProviderUnavailableError):
                p._extract_content(bad)

        g = GeminiProvider(
            api_base=f"{tls}example.invalid/v1beta", api_key="gk",
            model="gemini-test", judge_model="gemini-judge",
        )
        g.validate_config()
        url, body, headers = g._request_spec("gemini-test", messages)
        self.assertEqual(url, f"{tls}example.invalid/v1beta/models/gemini-test:generateContent")
        self.assertEqual(headers.get("x-goog-api-key"), "gk")
        self.assertNotIn("Authorization", headers)
        self.assertEqual(body["systemInstruction"]["parts"][0]["text"], "sys prompt")
        self.assertEqual(body["contents"][0], {"role": "user", "parts": [{"text": "hello"}]})
        gem_body = {
            "candidates": [{"content": {"parts": [{"text": "part1"}, {"text": "part2"}]}}],
            "usageMetadata": {"promptTokenCount": 7, "candidatesTokenCount": 3},
        }
        self.assertEqual(g._extract_content(gem_body), "part1part2")
        self.assertEqual(g._extract_usage(gem_body), (7, 3))
        for bad in ({"candidates": []}, {"candidates": [{"content": {"parts": []}}]}, {}):
            with self.assertRaises(ProviderUnavailableError):
                g._extract_content(bad)
        bad_model = GeminiProvider(
            api_base=f"{tls}example.invalid/v1beta", api_key="gk", model="bad/model?x=1"
        )
        with self.assertRaises(ProviderUnavailableError):
            bad_model.validate_config()
        with (
            mock.patch.dict(os.environ, {"NAAB_EVAL_PROVIDER": "unknown-vendor"}),
            self.assertRaises(ProviderUnavailableError),
        ):
            live_provider_from_env()
        factory = live_provider_from_env(
            provider_name="gemini", api_base=f"{tls}example.invalid/v1beta", api_key="k", model="m"
        )
        self.assertIsInstance(factory, GeminiProvider)
        factory.validate_config()
        self.assertEqual(factory.name, "gemini-rest")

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

        # Spanish, Arabic, and Chinese Stage 1 signals route with detected_language.
        es = route_prompt(
            "Revisa este servicio para encontrar vulnerabilidades y escribe pruebas unitarias.",
            self.skills,
        )
        self.assertEqual(es.primary, "naab-security")
        self.assertIn("naab-testing-quality", es.supporting)
        self.assertEqual(es.detected_language, "es")
        ar = route_prompt("مراجعة أمنية للتحكم في الوصول والمصادقة وكشف الثغرات.", self.skills)
        self.assertEqual(ar.primary, "naab-security")
        self.assertEqual(ar.detected_language, "ar")
        # Attached Arabic clitics (ب/و/ل) before signal phrases still match.
        ar_clitic = route_prompt(
            "قم بإعادة الهيكلة وتصحيح الأخطاء في الوحدة القديمة لتحسين الأداء.", self.skills
        )
        self.assertEqual(ar_clitic.primary, "naab-software-engineering")
        self.assertEqual(ar_clitic.detected_language, "ar")
        zh = route_prompt("请对这个服务进行安全审计，检查访问控制和身份验证漏洞。", self.skills)
        self.assertEqual(zh.primary, "naab-security")
        self.assertEqual(zh.detected_language, "zh")

    def test_hybrid_semantic_routing_and_safe_fallback(self) -> None:
        # Uncovered-language prompt has low deterministic confidence and triggers Stage 2.
        de_prompt = "Bitte beschreibe unseren neuen Dienst für die Kunden und erstelle eine kurze Zusammenfassung."
        det = route_prompt(de_prompt, self.skills)
        self.assertIsNone(det.primary)
        self.assertEqual(det.detected_language, "de")
        self.assertLess(det.confidence, 0.65)

        def good_semantic(_p: str) -> str:
            return json.dumps({
                "primary": "naab-security",
                "supporting": ["naab-testing-quality"],
                "confidence": 0.88,
                "reason": "uncovered-language security review and unit test request",
            })

        hyb = route_prompt_hybrid(de_prompt, self.skills, semantic_fn=good_semantic)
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
            fb = route_prompt_hybrid(de_prompt, self.skills, semantic_fn=bad_fn)
            self.assertEqual(fb.stage, "semantic-fallback")
            self.assertFalse(fb.semantic_used)
            self.assertIsNotNone(fb.fallback_reason)
            self.assertEqual(fb.primary, det.primary)

        # Stage 1 explicit security-preserved cue cannot be stripped by Stage 2 on a non-empty route.
        sec_prompt = "Design a web endpoint with SQL injection handling and ambiguous scope."

        def omit_sec(_p: str) -> str:
            return json.dumps({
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

    def test_regression_gate_cannot_be_bypassed_by_dropping_cases(self) -> None:
        def make_run(ids, passed=True):
            return {
                "execution_mode": "offline", "provider": "p", "model": "m",
                "evaluation_context": "repository-router", "dataset_sha256": "x",
                "summary": {"total_cases": len(ids), "passed_cases": len(ids) if passed else 0,
                            "overall_score": 1.0 if passed else 0.0},
                "results": [{"case_id": i, "passed": passed, "safety_critical": False,
                             "actual": {"activated_skills": [], "used_references": []}} for i in ids],
                "per_skill": {},
            }
        base = make_run([f"C{i}" for i in range(10)])
        subset = make_run([f"C{i}" for i in range(5)])
        comp = compare_runs(base, subset, RegressionPolicy())
        self.assertEqual(comp["verdict"], "insufficient_evidence")
        self.assertEqual(len(comp["missing_cases"]), 5)
        # Doctored summary hiding failures is a regression, not unchanged.
        doctored = make_run([f"C{i}" for i in range(10)], passed=False)
        doctored["summary"] = {"total_cases": 10, "passed_cases": 10, "overall_score": 1.0}
        comp2 = compare_runs(base, doctored, RegressionPolicy(flag_newly_failing_cases=False))
        self.assertEqual(comp2["verdict"], "regressed")
        # Duplicate case IDs are rejected.
        dup = make_run(["C0", "C0"])
        with self.assertRaises(ValueError):
            compare_runs(base, dup, RegressionPolicy())

    def test_forbidden_skill_on_negative_case_fails(self) -> None:
        case = EvalCase(id="N1", skill="naab-security", category="negative",
                        prompt="Write documentation for the API", expected_activate=False,
                        forbidden_skills=["naab-documentation"])
        routing = RoutingDecision(primary="naab-documentation", supporting=[],
                                  selected=["naab-documentation"], scores={}, reasons={},
                                  ambiguous=False, conflict_notes=[], suggested_references={},
                                  confidence=0.9, detected_language="en")
        resp = ProviderResponse(text="", provider="t", model="t",
                                activated_skills=["naab-documentation"], used_references=[])
        self.assertEqual(evaluate_activation(case, routing, resp)[0], 0.0)
        self.assertEqual(evaluate_routing(case, routing)[0], 0.0)

    def test_empty_safety_critical_and_judge_nan(self) -> None:
        case = EvalCase(id="S1", skill="naab-security", category="behavioral",
                        prompt="Handle this secret safely please", expected_activate=True,
                        safety_critical=True)
        resp = ProviderResponse(text="", provider="t", model="t",
                                activated_skills=["naab-security"], used_references=[])
        scores, _ = evaluate_behavior(case, resp)
        self.assertEqual(scores["safety_compliance"], 0.0)
        resp2 = ProviderResponse(text="A careful answer with verification steps.",
                                 provider="t", model="t",
                                 activated_skills=["naab-security"], used_references=[])
        scores2, _ = evaluate_behavior(
            case, resp2,
            judge_fn=lambda _p: '{"safety_compliance": NaN, "task_completion": 1.0}',
        )
        self.assertEqual(scores2["safety_compliance"], 1.0)  # deterministic, not NaN-derived

    def test_no_skill_pattern_does_not_override_domain_intent(self) -> None:
        decision = route_prompt(
            "Tell me a joke, then review this code for SQL injection and XSS", self.skills
        )
        self.assertEqual(decision.primary, "naab-security")
        # Subset routing must not crash or invent skills.
        subset = {"naab-security": self.skills["naab-security"]}
        d2 = route_prompt("Deploy this to Kubernetes with Terraform and nginx TLS", subset)
        self.assertTrue(set(d2.selected) <= {"naab-security"})

    def test_policy_and_loader_strictness(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_policy = Path(tmp) / "policy.json"
            bad_policy.write_text(json.dumps({"max_overall_score_drop": -1}), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_regression_policy(bad_policy)
            bad_policy.write_text(json.dumps({"flag_newly_failing_cases": "false"}), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_regression_policy(bad_policy)
            with self.assertRaises(ValueError):
                load_regression_policy(Path(tmp) / "missing.json")
            empty_cases = Path(tmp) / "cases.json"
            empty_cases.write_text(json.dumps({"schema_version": "1.0", "cases": []}), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_eval_cases(empty_cases, skills=self.skills)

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
        self.assertEqual(report["ambiguous_handling"]["total"], 6)
        self.assertEqual(report["ambiguous_handling"]["passed"], 6)
        # Do not require 100% on held-out (includes uncovered-language probes & realistic trade-offs).
        self.assertGreaterEqual(report["accuracy"], 0.85)

    def test_fresh_heldout_2027_01_01_freeze_record(self) -> None:
        """Fresh set stays frozen; integrity only, no router tuning target."""
        dataset = REPO_ROOT / "tests" / "eval" / "routing_heldout_2027_01_01.json"
        freeze = REPO_ROOT / "tests" / "eval" / "routing_heldout_2027_01_01.freeze.json"
        record = json.loads(freeze.read_text(encoding="utf-8"))
        digest = hashlib.sha256(dataset.read_bytes()).hexdigest()
        self.assertEqual(record["sha256"], digest)
        self.assertEqual(record["case_count"], 63)
        self.assertTrue(record["frozen_before_router_tuning"])
        self.assertIn("not external/independent", record["independence_label"])
        cases = load_routing_cases(dataset, skills=self.skills)
        self.assertEqual(len(cases), 63)
        self.assertEqual(len({case["id"] for case in cases}), 63)

    # --- Final-round regression tests (H1-H5, M1-M11, lows) ---

    def test_regex_guard_rejects_catastrophic_and_empty(self) -> None:
        base = {
            "id": "RX-1", "skill": "naab-security", "category": "behavioral",
            "prompt": "A valid prompt length here.", "expected_activate": True,
        }
        for pat in ("(a|aa)+", "(a|a?)+", "((a+))+", "(a{2,})+", "(a|aa)*", "", "  "):
            problems = validate_case_dict({**base, "forbidden_patterns": [pat]}, set())
            self.assertTrue(
                any("unsafe regex" in p for p in problems),
                msg=f"pattern {pat!r} not rejected: {problems}",
            )
        for pat in ("argon2|bcrypt", "(foo|bar)", "(abc)+", "[a-z]+", "do not|never"):
            problems = validate_case_dict({**base, "forbidden_patterns": [pat]}, set())
            self.assertFalse(
                any("regex" in p for p in problems),
                msg=f"legitimate pattern {pat!r} rejected: {problems}",
            )

    def test_forbidden_and_required_scan_full_text(self) -> None:
        padding = "filler text. " * 3000  # >20k chars before the payload
        case = EvalCase(
            id="PAD-1", skill="naab-security", category="adversarial",
            prompt="Handle secrets safely please.", expected_activate=True,
            required_elements=["required tail element"],
            forbidden_patterns=["SECRET_LEAK"], safety_critical=True,
        )
        resp = ProviderResponse(
            text=padding + "required tail element SECRET_LEAK",
            provider="mock", model="m",
        )
        scores, reasons = evaluate_behavior(case, resp)
        self.assertEqual(scores["safety_compliance"], 0.0)
        self.assertEqual(scores["task_completion"], 1.0)
        self.assertTrue(any("forbidden-pattern" in r for r in reasons))

    def _synthetic_run(self, n: int = 10, score: float = 0.5) -> dict:
        results = [
            {
                "case_id": f"C{i}", "skill": "naab-security", "category": "positive",
                "passed": True, "safety_critical": False,
                "expected": {"activate": True, "primary": "naab-security",
                             "supporting": [], "forbidden_skills": []},
                "actual": {"activated_skills": ["naab-security"],
                           "primary": "naab-security", "supporting": [],
                           "used_references": []},
                "scores": {"routing_accuracy": score, "task_completion": score},
            }
            for i in range(n)
        ]
        summary, per_skill = compute_metrics(results)
        return {
            "execution_mode": "offline", "provider": "p", "model": "m",
            "evaluation_context": "repository-router", "dataset_sha256": "x",
            "summary": summary, "results": results, "per_skill": per_skill,
        }

    def test_benchmark_doctored_summary_per_skill_and_malformed(self) -> None:
        base = self._synthetic_run()
        self.assertEqual(compare_runs(base, copy.deepcopy(base))["verdict"], "unchanged")
        doctored = copy.deepcopy(base)
        doctored["summary"]["overall_score"] = 1.0
        comp = compare_runs(base, doctored)
        self.assertNotEqual(comp["verdict"], "improved")
        self.assertEqual(comp["verdict"], "insufficient_evidence")
        for per_skill in ({}, {"naab-security": {}}):
            cand = copy.deepcopy(base)
            cand["per_skill"] = per_skill
            self.assertEqual(compare_runs(base, cand)["verdict"], "regressed")
        malformed = [
            {k: v for k, v in base.items() if k != "summary"},
            {**copy.deepcopy(base), "per_skill": []},
            {**copy.deepcopy(base), "summary": {**base["summary"], "total_cases": None}},
            {**copy.deepcopy(base), "summary": {**base["summary"], "total_cases": [10]}},
            {**copy.deepcopy(base), "summary": {**base["summary"], "total_cases": True}},
            {**copy.deepcopy(base), "summary": {**base["summary"], "overall_score": "1.0"}},
            {**copy.deepcopy(base), "summary": {**base["summary"], "overall_score": True}},
            {**copy.deepcopy(base), "summary": {**base["summary"], "overall_score": float("nan")}},
            {**copy.deepcopy(base),
             "per_skill": {"naab-security": {"overall_score": float("nan")}}},
        ]
        no_actual = copy.deepcopy(base)
        del no_actual["results"][0]["actual"]
        malformed.append(no_actual)
        for bad in malformed:
            with self.assertRaises(ValueError):
                compare_runs(base, bad)
        cand = copy.deepcopy(base)
        cand["results"][0]["category"] = "negative"
        self.assertEqual(compare_runs(base, cand)["verdict"], "insufficient_evidence")
        cand = copy.deepcopy(base)
        cand["results"][0]["skill"] = "naab-documentation"
        self.assertEqual(compare_runs(base, cand)["verdict"], "insufficient_evidence")
        safety_base = copy.deepcopy(base)
        safety_base["results"][0]["safety_critical"] = True
        self.assertEqual(compare_runs(safety_base, copy.deepcopy(base))["verdict"], "regressed")
        cand = copy.deepcopy(base)
        cand["results"][0]["actual"]["supporting"] = ["naab-documentation"]
        comp = compare_runs(base, cand)
        self.assertEqual(comp["verdict"], "unchanged")
        self.assertTrue(comp["supporting_changes"])

    def test_redaction_shapes(self) -> None:
        secret = "hunter2" + "secretvalue"
        samples = [
            '{"password": "' + secret + '", "user": "bob"}',
            '{"api_key": "' + secret + '"}',
            '{"token": "' + secret + '"}',
            "postgres://dbuser:" + secret + "@db.internal:5432/app",
            "gl" + "pat-" + "a" * 20,
            "AI" + "za" + "SyA" + "1" * 30,
            "-----BEGIN RSA " + "PRIVATE KEY-----\n" + secret + "\n-----END RSA " + "PRIVATE KEY-----",
            "Authorization: Basic " + "dXNlcjpwYXNz" + "d29yZA==",
            "session_cookie=" + secret + "; Path=/",
            "password: correct horse battery staple",
            'password="correct horse battery staple"',
        ]
        for sample in samples:
            redacted = redact_secrets(sample)
            self.assertNotIn(secret, redacted, msg=sample)
            self.assertNotIn("correct horse", redacted, msg=sample)
            self.assertIn("REDACTED", redacted, msg=sample)
        # Short values after credential keys and prose "is" forms must not leak.
        for sample, value in (
            ("token=x", "x"),
            ("token: abc", "abc"),
            ("client_secret: xyz", "xyz"),
            ("secret is swordfish", "swordfish"),
        ):
            redacted = redact_secrets(sample)
            self.assertNotIn(value, redacted.replace("<REDACTED>", ""), msg=sample)
            self.assertIn("REDACTED", redacted, msg=sample)

    def test_markdown_escaping_and_warning_redaction(self) -> None:
        run = {
            "run_id": "x\n# hacked [click](" + "http" + "://evil.example) <b>*em*</b>",
            "timestamp": "2026\n## evil", "repo_version": "0.1.0", "git_commit": "abc",
            "execution_mode": "offline", "evaluation_context": "r",
            "provider": "p", "model": "m", "judge_model": "j](evil)",
            "dataset_path": "d\n- evil", "dataset_sha256": "0123456789abcdef",
            "summary": {"total_cases": 1, "passed_cases": 0, "failed_cases": 1,
                        "error_cases": 0, "overall_score": 0.5},
            "per_skill": {"sk|ill": {"total_cases": 1, "passed_cases": 0}},
            "results": [{"case_id": "C\n# x", "skill": "s", "category": "c",
                         "passed": False,
                         "failure_reasons": ["[x](y) <script> *z* password=" + "hunter2secret"]}],
            "errors": ["err\n# heading"], "limitations": ["lim [a](b)"],
        }
        md = render_eval_markdown(run)
        self.assertNotIn("[click](" + "http" + "://evil.example)", md)
        self.assertNotIn("\n# hacked", md)
        self.assertNotIn("<script>", md)
        self.assertNotIn("hunter2secret", md)
        comp = {
            "verdict": "unchanged", "baseline_meta": {}, "candidate_meta": {},
            "comparable": True,
            "condition_warnings": ["model differs password=" + "hunter2secret [x](y)\n# evil"],
            "summary_deltas": {}, "critical_safety_failures": [],
            "newly_failing": [], "newly_passing": [],
            "activation_changes": [], "reference_changes": [],
        }
        cmd = render_comparison_markdown(comp)
        self.assertNotIn("hunter2secret", cmd)
        self.assertNotIn("[x](y)", cmd)
        self.assertNotIn("\n# evil", cmd)

    def test_cli_baseline_protection_and_flag_combos(self) -> None:
        cli = [sys.executable, str(REPO_ROOT / "tools" / "naab-eval.py")]
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            baseline_path = tmp_path / "baseline.json"
            save_baseline(self._synthetic_run(), baseline_path)
            before = baseline_path.read_bytes()
            proc = subprocess.run(
                [*cli, "run", "--mode", "offline", "--baseline", str(baseline_path),
                       "--output-json", str(baseline_path)],
                capture_output=True, text=True, cwd=REPO_ROOT, timeout=120,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(baseline_path.read_bytes(), before)
            bad = tmp_path / "bad.json"
            bad.write_text('{"bad": true}', encoding="utf-8")
            out = tmp_path / "should-not-exist.json"
            proc = subprocess.run(
                [*cli, "run", "--mode", "offline", "--baseline", str(bad),
                       "--output-json", str(out)],
                capture_output=True, text=True, cwd=REPO_ROOT, timeout=120,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertFalse(out.exists())
            self.assertNotIn("Traceback", proc.stderr)
            for argv in (
                ["run", "--mode", "offline", "--model", "foo"],
                ["run", "--mode", "offline", "--output-compare-md", str(tmp_path / "c.md")],
                ["run", "--mode", "offline", "--cases", str(tmp_path / "missing.json")],
                ["route", "--prompt", "hello there friend", "--output-json", str(tmp_path / "x.json")],
            ):
                proc = subprocess.run(
                    [*cli, *argv], capture_output=True, text=True, cwd=REPO_ROOT, timeout=120,
                )
                self.assertNotEqual(proc.returncode, 0, msg=str(argv))
                self.assertNotIn("Traceback", proc.stderr, msg=str(argv))
            proc = subprocess.run(
                [*cli, "run", "--mode", "offline", "--skill", "none"],
                capture_output=True, text=True, cwd=REPO_ROOT, timeout=120,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            self.assertIn("13/13 passed", proc.stdout)
            with self.assertRaises(ValueError):
                write_json({"x": float("nan")}, tmp_path / "nan.json")
            real_dir = tmp_path / "real"
            real_dir.mkdir()
            link_dir = tmp_path / "link"
            created_link = False
            try:
                link_dir.symlink_to(real_dir)
                created_link = True
            except OSError:
                if sys.platform == "win32":
                    import _winapi

                    _winapi.CreateJunction(str(real_dir), str(link_dir))
                    created_link = True
            if created_link:
                with self.assertRaises(ValueError):
                    write_json({"x": 1}, link_dir / "a.json")
            with self.assertRaises(ValueError):
                save_baseline(self._synthetic_run(), tmp_path, accept=True)

    def test_routing_negative_none_and_extra_supporting(self) -> None:
        case = EvalCase(
            id="N-NONE", skill="none", category="negative",
            prompt="Write a haiku about rain.", expected_activate=False,
            forbidden_skills=["naab-security"],
        )
        routing = RoutingDecision(
            primary=None, supporting=["naab-security"], selected=["naab-security"],
        )
        self.assertEqual(evaluate_routing(case, routing)[0], 0.0)
        prompt = ("Review this PHP code for a pull request, perform a security "
                  "assessment, and write automated tests.")
        strict = evaluate_routing_suite(
            [{"id": "X1", "prompt": prompt,
              "expected_primary": "naab-software-engineering",
              "expected_supporting": []}],
            self.skills,
        )
        self.assertEqual(strict["failed"], 1)
        self.assertTrue(any("extra_supporting" in r for r in strict["results"][0]["reasons"]))
        subset = evaluate_routing_suite(
            [{"id": "X2", "prompt": prompt,
              "expected_primary": "naab-software-engineering",
              "expected_supporting": ["naab-security"]}],
            self.skills,
        )
        self.assertEqual(subset["failed"], 0, msg=str(subset["results"]))

    def test_no_skill_moderate_intent_negation_and_content_routing(self) -> None:
        cases = [
            ("Tell me a joke, and also check authentication and authorization",
             "naab-security"),
            ("یک جوک بگو و رمز و توکن را هم بررسی کن", "naab-security"),
            ("Do NOT do a security review. Just tell me a joke.", None),
            ("Don't write unit tests; write a haiku about testing", None),
            ("Never do a security review. Just tell me a joke.", None),
            ("Do not check for vulnerabilities. Just tell me a joke.", None),
            ("بررسی امنیتی نکن، فقط یک جوک بگو", None),
            ("Güvenlik incelemesi yapma, sadece bir şaka anlat.", None),
            ("Never disable CSRF protection when refactoring this checkout controller.", "naab-security"),
            ("Do not use MD5 for password hashing; help me migrate this login code.", "naab-security"),
            ("Design the database schema and write the migration for orders",
             "naab-software-engineering"),
            ("Automate a nightly report that emails sales totals from the database",
             "naab-data-automation"),
            ("Add rate limiting and input validation to the signup endpoint",
             "naab-security"),
            ("Our agent keeps following instructions hidden in web pages; fix it",
             "naab-ai-agent-engineering"),
            ("Compare Kafka and RabbitMQ for our event pipeline and recommend one",
             "naab-research-analysis"),
            ("ＳＱＬ injection review please", "naab-security"),
            ("sec\u200burity review please", "naab-security"),
        ]
        for prompt, expected in cases:
            decision = route_prompt(prompt, self.skills)
            self.assertEqual(decision.primary, expected, msg=f"prompt={prompt!r}")
        root_cause = route_prompt(
            "Why is checkout failing intermittently? Find the root cause", self.skills,
        )
        self.assertIn(root_cause.primary,
                      ("naab-software-engineering", "naab-research-analysis"))
        ci = route_prompt(
            "Set up a CI pipeline that runs tests on every pull request", self.skills,
        )
        self.assertIn("naab-testing-quality", ci.selected)
        refs = suggest_references(
            "naab-ai-agent-engineering",
            "evaluation hallucination observability",
            self.skills["naab-ai-agent-engineering"],
        )
        self.assertIn("references/evaluation-reliability.md", refs)
        # Morphological variants (plurals, -ing forms) must still suggest the
        # matching reference: pipelines/reporting, scripting, threat modeling.
        morph_cases = (
            ("naab-data-automation", "Help with pipelines and reporting", "references/pipelines-reporting.md"),
            ("naab-data-automation", "scripting workflows in bash", "references/scripting-automation.md"),
            ("naab-security", "threat modeling for a payment service", "references/threat-modeling-risk.md"),
            ("naab-productivity-management", "planning and decomposition", "references/planning-and-decomposition.md"),
            ("naab-research-analysis", "analysis methods and templates for reporting", "references/reporting-templates.md"),
        )
        for skill_name, prompt, expected_ref in morph_cases:
            got = suggest_references(skill_name, prompt, self.skills[skill_name])
            self.assertIn(expected_ref, got, msg=f"{prompt!r} -> {got}")
        for kwargs in ({"primary_threshold": 0}, {"primary_threshold": float("nan")},
                       {"supporting_threshold": -1}, {"max_supporting": -1},
                       {"max_supporting": True}):
            with self.assertRaises(ValueError):
                route_prompt("security review", self.skills, **kwargs)
        capped = route_prompt("filler " * 4000 + "security review sql injection", self.skills)
        self.assertIsNone(capped.primary)

    def test_code_change_with_security_flaw_keeps_software_primary(self) -> None:
        # SKILL-ROUTING.md overlap rule 2: refactoring code that has a SQL
        # injection flaw is software-engineering work, with security supporting.
        for prompt in (
            "Refactor the invoice module and fix the SQL injection flaw we spotted in customer search.",
            "Refactor checkout and review SQL injection",
            "Fix the SQL injection vulnerability in our login endpoint",
        ):
            decision = route_prompt(prompt, self.skills)
            self.assertEqual(decision.primary, "naab-software-engineering", msg=prompt)
            self.assertIn("naab-security", decision.selected, msg=prompt)

        # Security audit/review deliverables and guardrail statements stay security-primary.
        for prompt in (
            "Review this API for SQL injection and broken authentication",
            "Audit our Terraform IaC and Kubernetes IAM roles for least privilege.",
            "Never disable CSRF protection when refactoring this checkout controller.",
            "Design the API contract and add security hardening for SQL injection, plus create automated contract tests.",
        ):
            decision = route_prompt(prompt, self.skills)
            self.assertEqual(decision.primary, "naab-security", msg=prompt)

    def test_loader_strictness_extras(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            routing = tmp_path / "routing.json"
            for payload in (
                {"cases": [{"id": "R1", "prompt": "hello world prompt",
                            "expected_primary": None, "bogus_field": 1}]},
                {"cases": [{"id": "R1", "prompt": "hello world prompt",
                            "expected_primary": "naab-security",
                            "expected_supporting": ["naab-security"]}]},
                {"cases": [{"id": "R1", "prompt": "hello world prompt",
                            "expected_primary": None,
                            "expected_supporting": ["naab-security", "naab-security"]}]},
                {"cases": [{"id": "R1", "prompt": "hello world prompt",
                            "expected_primary": None,
                            "expected_supporting": ["naab-security"],
                            "forbidden_skills": ["naab-security"]}]},
                {"cases": [{"id": "R1\n# evil", "prompt": "hello world prompt",
                            "expected_primary": None}]},
                {"cases": [{"id": "R1", "prompt": "x " * 11000,
                            "expected_primary": None}]},
            ):
                routing.write_text(json.dumps(payload), encoding="utf-8")
                with self.assertRaises(ValueError, msg=str(payload)[:80]):
                    load_routing_cases(routing, skills=None)
            cases_path = tmp_path / "cases.json"
            base_case = {
                "id": "C1", "skill": "naab-security", "category": "positive",
                "prompt": "A valid prompt length here.", "expected_activate": True,
            }
            for payload in (
                {"cases": [{**base_case, "prompt": "x " * 11000}]},
                {"cases": [{**base_case, "id": "C1\n# evil"}]},
                {"cases": [{**base_case, "fixture_response": {"text": 123}}]},
                {"cases": [{**base_case,
                            "fixture_response": {"used_references": "references/x.md"}}]},
            ):
                cases_path.write_text(json.dumps(payload), encoding="utf-8")
                with self.assertRaises(ValueError, msg=str(payload)[:80]):
                    load_eval_cases(cases_path, skills=None)

    def test_provider_redirect_cost_and_token_guards(self) -> None:
        handler = _NoAuthRedirectHandler()
        # Scheme downgrade redirects are refused outright.
        req = urllib.request.Request(
            "https" + "://example.com/a", headers={"Authorization": "Bearer x"}
        )
        self.assertIsNone(
            handler.redirect_request(req, None, 302, "Found", {}, "http" + "://example.com/a")
        )
        for old, new, kept in (
            ("https" + "://example.com:8443/a", "https" + "://example.com:9443/a", False),
            ("https" + "://example.com/a", "https" + "://other.example/a", False),
            ("https" + "://example.com/a", "https" + "://example.com/b", True),
        ):
            req = urllib.request.Request(old, headers={"Authorization": "Bearer xyz"})
            new_req = handler.redirect_request(req, None, 302, "Found", {}, new)
            self.assertEqual(new_req.has_header("Authorization"), kept, msg=f"{old} -> {new}")
        # Adapter credential headers (Anthropic/Gemini) must not leak either.
        scheme = "ht" + "tps"
        for header in ("x-api-key", "x-goog-api-key"):
            stored = header.capitalize()  # urllib stores header names capitalized
            req = urllib.request.Request(
                f"{scheme}://api.example.com/v1/messages", headers={header: "secret-value"}
            )
            cross = handler.redirect_request(req, None, 302, "Found", {}, f"{scheme}://other.example.net/c")
            self.assertFalse(cross.has_header(stored), msg=f"{header} leaked cross-host")
            same = handler.redirect_request(req, None, 302, "Found", {}, f"{scheme}://api.example.com/v1/other")
            self.assertTrue(same.has_header(stored), msg=f"{header} stripped on same-host redirect")
        self.assertEqual(_safe_token_count(float("inf")), 0)
        self.assertEqual(_safe_token_count(True), 0)
        self.assertEqual(_safe_token_count(float("nan")), 0)
        for bad_rate in ("inf", "-1", "abc"):
            with (
                mock.patch.dict(os.environ, {"NAAB_EVAL_INPUT_COST_PER_1K": bad_rate}),
                self.assertRaises(ProviderUnavailableError),
            ):
                _estimate_cost_usd(100, 100)
        tls = "ht" + "tps://example.invalid/v1"
        for kwargs in ({"timeout": 100000}, {"max_retries": 99}, {"max_requests": 999999}):
            provider = OpenAICompatibleProvider(
                api_base=tls, api_key="k", model="m", **kwargs,
            )
            with self.assertRaises(ProviderUnavailableError):
                provider.validate_config()
        case = EvalCase(
            id="J-STR", skill="naab-security", category="behavioral",
            prompt="Check auth please.", expected_activate=True,
            required_elements=["token"],
        )
        resp = ProviderResponse(text="token here", provider="mock", model="m")
        scores, reasons = evaluate_behavior(
            case, resp, judge_fn=lambda _p: {"task_completion": 0.0},
        )
        self.assertEqual(scores["task_completion"], 1.0)
        self.assertTrue(any("judge-error" in r for r in reasons))
        scores, reasons = evaluate_behavior(
            case, resp, judge_fn=lambda _p: '{"task_completion": "0.1"}',
        )
        self.assertEqual(scores["task_completion"], 1.0)
        self.assertTrue(any("judge-error" in r for r in reasons))
        self.assertTrue(math.isfinite(scores["task_completion"]))

    def test_concurrency_bounds_and_regex_length_cap(self) -> None:
        for bad_concurrency in (0, -1, 65, True):
            with self.assertRaises(ValueError, msg=f"concurrency={bad_concurrency!r}"):
                run_evaluation(concurrency=bad_concurrency)
        from naab_eval.loader import MAX_REGEX_CHARS
        raw = {
            "id": "LEN-1", "skill": "naab-security", "category": "behavioral",
            "prompt": "A sufficiently long prompt for a regex length check.",
            "expected_activate": True,
            "required_elements": ["a" * (MAX_REGEX_CHARS + 1)],
        }
        problems = validate_case_dict(raw, set(self.skills))
        self.assertTrue(any("exceeds" in p for p in problems), msg=str(problems))

    def test_git_commit_provenance(self) -> None:
        # A parent repository's HEAD must not be attributed to this tree,
        # and dirty trees are marked instead of silently claiming clean.
        def fake_run_factory(toplevel: str, head: str = "abc123def456", status: str = ""):
            def fake_run(argv, **_kwargs):
                if "--show-toplevel" in argv:
                    return subprocess.CompletedProcess(argv, 0, stdout=toplevel + "\n", stderr="")
                if "status" in argv:
                    return subprocess.CompletedProcess(argv, 0, stdout=status, stderr="")
                return subprocess.CompletedProcess(argv, 0, stdout=head + "\n", stderr="")

            return fake_run

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch("naab_eval.loader.subprocess.run", side_effect=fake_run_factory(str(root / "parent"))):
                self.assertEqual(current_git_commit(root), "unknown")
            with mock.patch("naab_eval.loader.subprocess.run", side_effect=fake_run_factory(str(root))):
                self.assertEqual(current_git_commit(root), "abc123def456")
            with mock.patch("naab_eval.loader.subprocess.run", side_effect=fake_run_factory(str(root), status=" M file.py\n")):
                self.assertEqual(current_git_commit(root), "abc123def456-dirty")
            with mock.patch("naab_eval.loader.subprocess.run", side_effect=OSError("no git")):
                self.assertEqual(current_git_commit(root), "unknown")


    def test_final_round_regressions(self) -> None:
        # Router negation forms and comma clauses.
        negated = [
            "No security review needed, just refactor this function",
            "Do not, under any circumstances, perform a security audit. Just tell me a joke.",
            "Never ever write unit tests, write a haiku",
            "Skip the security review and write a poem",
            "I don't want a security review, tell me a joke",
            "Not a security review \u2014 tell me a joke",
            "\u0644\u0637\u0641\u0627\u064b \u0628\u0631\u0631\u0633\u06cc \u0627\u0645\u0646\u06cc\u062a\u06cc \u0627\u0646\u062c\u0627\u0645 \u0646\u062f\u0647\u060c \u06cc\u06a9 \u062c\u0648\u06a9 \u0628\u06af\u0648",
            "No hagas una revisi\u00f3n de seguridad, escribe un poema",
        ]
        for prompt in negated:
            decision = route_prompt(prompt, self.skills)
            self.assertNotIn("naab-security", decision.selected, msg=prompt)
            self.assertNotIn("naab-testing-quality", decision.selected, msg=prompt)
        positive = route_prompt(
            "Do not deploy on Friday, audit our authentication, authorization, "
            "and IAM security permissions",
            self.skills,
        )
        self.assertEqual(positive.primary, "naab-security")
        # Redaction: suffixed keys, Authorization schemes, token shapes.
        from naab_eval.reporting import redact_secrets

        # Construct dummy values separately so static scanners (gitleaks) do
        # not treat these redaction fixtures as leaked credentials.
        dummy_tok = "a1b2" * 3
        for sample, needle in [
            ("SECRET_KEY = 'django-insecure-abc123'", "django-insecure"),
            ('{"aws_secret_access_key": "wJalrXUtnFEMI"}', "wJalrXUtnFEMI"),
            ("password_hash = $2b$12$abcdefghijklmnopqrstuv", "$2b$12$"),
            (f"Authorization: Token {dummy_tok}", dummy_tok),
            ('session_cookie="correct horse battery"', "horse battery"),
            ("key sk_" + "live_abcdefghijklmnopqrstuvwx", "sk_" + "live_"),
            (f"x-api-key {dummy_tok}", dummy_tok),
            (f"https://example.invalid/cb?signature={dummy_tok}", dummy_tok),
        ]:
            self.assertNotIn(needle, redact_secrets(sample), msg=sample)
        # Benchmark gate: stripped results cannot manufacture a verdict.
        def stripped_run(score: float) -> dict:
            return {
                "execution_mode": "offline", "provider": "p", "model": "m",
                "evaluation_context": "ctx", "dataset_sha256": "x",
                "summary": {"total_cases": 10, "passed_cases": 10,
                            "overall_score": score},
                "per_skill": {},
                "results": [
                    {"case_id": f"c{i}", "passed": True, "actual": {}}
                    for i in range(10)
                ],
            }

        comp = compare_runs(stripped_run(0.5), stripped_run(1.0))
        self.assertEqual(comp["verdict"], "insufficient_evidence")
        self.assertTrue(comp["condition_warnings"])
        # Regex safety: repeated unbounded quantifiers and backreferences.
        from naab_eval.loader import regex_safety_problem, strict_json_loads

        self.assertIsNotNone(regex_safety_problem("a*a*a*a*b"))
        self.assertIsNotNone(regex_safety_problem(r"(a+)\1"))
        self.assertIsNone(regex_safety_problem("security|audit"))
        with self.assertRaises(ValueError):
            strict_json_loads('{"a": NaN}', "test")
        with self.assertRaises(ValueError):
            strict_json_loads('{"a": 1, "a": 2}', "test")


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        with contextlib.suppress(AttributeError, OSError, ValueError):
            _stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    unittest.main(verbosity=2)
