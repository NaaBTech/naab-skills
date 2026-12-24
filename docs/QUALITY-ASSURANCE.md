<!-- SPDX-FileCopyrightText: 2026 NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Quality Assurance

A Skill is complete only when structure, activation data, behavior, security, and compatibility are checked. This document describes the process and the results of the Phase 2 validation (2026-12-20, results refreshed 2026-12-23).

## 1. Structural Validation (Automated)

Tools: `python tools/naab-skills.py validate`, `python tests/validation/run_validation.py`, and `python tests/validation/check_tool.py`

Checks: strict folder layout (`SKILL.md` plus direct lowercase kebab-case `references/*.md` files only), YAML frontmatter (only `name` and `description`, with quoted-string unescaping), naming rules including the `naab-` prefix, directory/name match, description quality and length, required sections present once and in standard order (including duplicate detection when another section is missing), body size limits (under 24,000 bytes, 500 lines), relative links stay inside the Skill folder with forward slashes and exact case matching, no external URLs, every reference is linked, no nested `SKILL.md`, no duplicate names, no symbolic links/junctions or hidden/unexpected entries in Skill folders or the skills root, safe non-overlapping export/package targets, reproducible atomic ZIP builds, and the expected inventory of 9 Skills with at least 3 references each.

## 2. Reference Integrity (Automated)

Tool: `python tests/validation/check_references.py`

Checks all 39 references: existence, link from parent `SKILL.md`, descriptive link text, a "Read ..." usage note, scope note at the top of each reference, minimum useful size, local link resolution, no duplicate or near-duplicate content, and that references are linked only from the References section so the main `SKILL.md` stays independently usable.

## 3. Documentation Link Check (Automated)

Tool: `python tests/validation/check_links.py`

Checks local links in `README.md`, `CATALOG.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `SECURITY.md`, `LICENSE`, `docs/*.md`, and `tests/**/*.md`. Also confirms canonical Skills contain no external URLs (case-insensitive, including `ftp://`, `file://`, and protocol-relative links).

## 4. Activation Testing

Files: `tests/activation/cases.json`, `tests/activation/check_activation.py`

- Each Skill has positive and negative prompts (45 positive and 27 negative in total).
- The checker confirms coverage and performs a lexical sanity check between prompts and descriptions. **This is not a model activation test.**
- Real activation in a platform runtime has not been performed (no agent runtime installed). Procedure is in `tests/behavior/scenarios.md` and `tests/compatibility/runtime-results.md`.

## 5. Behavioral Evaluation

Files: `tests/behavior/scenarios/*.md` (90 scenarios: 45 positive, 27 negative/out-of-scope, 18 complex), `tests/behavior/check_behavior_cases.py` (structure only), `tests/behavior/behavioral-results.md` (results).

Phase 2 results:

- Scenario suite structure: passed (9 files, 90 scenarios, required fields present).
- Real model evaluation (Freebuff agent, same session as author; condensed outputs preserved): 27 of 90 scenarios evaluated (one positive, one negative, one complex per Skill). 26 Pass; 1 Partial (`DAT-C2`) found a gap in `naab-data-automation`, which was fixed and re-checked as Pass.
- Remaining 63 scenarios: **Not Tested**.
- Automatic activation and independent review: **Not Tested**.

## 6. Security Testing

Tools: `python tests/security/run_security_checks.py`; report: `tests/security/manual-audit.md`.

Automated scan (118 files: Skills, `tools/`, `docs/`, `tests/`, `.github/`, and root docs):

- Credential and private-key patterns (including `api_key`, `client_secret`, `auth_token`, long bearer tokens in authorization headers, and common provider key shapes).
- Dangerous command patterns (including `rm -rf /` flag/wildcard variants).
- Prompt-injection markers in Skill and tool content (scanner regex definitions exempt).
- Hidden Unicode characters (including Trojan Source bidirectional override/isolate controls).
- External URLs (`http`, `https`, `ftp`, `file`) in Skills and tooling; documentation, workflow, and test-record URLs parsed structurally and restricted to allow-listed hosts without userinfo.
- Unexpected files, symbolic links or junctions (including broken links), or hidden paths in the canonical layout (only `SKILL.md` and direct `references/*.md` files allowed).
- Oversized files.

Manual audit findings: symlink handling in the validator (fixed), Cline/Continue compatibility misclassification (fixed), missing corruption-recovery guidance in `naab-data-automation` (fixed), documentation scan coverage (improved), license pending (resolved by the split license in `LICENSE`), runtime claims (documented as not tested). No critical code or content vulnerability was found. Automated checks cannot replace manual review; their limits are listed in the audit.

## 7. Platform Compatibility Testing

Tools: `python tests/compatibility/check_compatibility.py`; matrix: `docs/PLATFORM-COMPATIBILITY.md`; runtime record: `tests/compatibility/runtime-results.md`.

- All 13 registry platforms (plus ChatGPT as an import-only platform) have documented rows with allowed status labels.
- Cline and Continue corrected to `Adapter Required`; they do not read `.agents/skills/`.
- Static export checks: 90 export/package outputs matched the canonical source byte for byte; second export of identical content did not fail; every packaged ZIP has the Skill folder as root and contains all canonical files with matching bytes.
- Runtime tests: **Not Tested** for every platform. No platform is labelled Tested.

## 8. Current QA Results

Commands run on 2026-12-23 (refresh of the 2026-12-20 Phase 2 run) with the recorded results:

| Check | Command | Result |
|---|---|---|
| Structural validation | `python tools/naab-skills.py validate` | Passed: 9 skills, 39 references, 0 problems |
| Validation inventory | `python tests/validation/run_validation.py` | Passed |
| Tool regression & safety | `python tests/validation/check_tool.py` | Passed |
| Reference integrity | `python tests/validation/check_references.py` | Passed: 39 references, 0 duplicates |
| Doc link check | `python tests/validation/check_links.py` | Passed: 42 local links, no URLs in Skills |
| Activation data | `python tests/activation/check_activation.py` | Passed: 45 positive, 27 negative prompts (data check only) |
| Behavioral structure | `python tests/behavior/check_behavior_cases.py` | Passed: 90 scenarios |
| Behavioral model evaluation | Manual; see `tests/behavior/behavioral-results.md` | Partially Passed: 27 of 90 evaluated; 1 gap fixed |
| Security scan | `python tests/security/run_security_checks.py` | Passed: 118 files |
| Manual security audit | `tests/security/manual-audit.md` | Completed; licensing resolved (split Apache-2.0 / CC BY 4.0); runtime testing remains Not Tested |
| Compatibility and export | `python tests/compatibility/check_compatibility.py` | Passed (static): 14 platforms documented, 90 export/package checks |
| Evaluation engine tests | `python tests/eval/test_eval_engine.py` | Passed: 35 tests |
| Routing suite | `python tools/naab-eval.py route` | Passed: 21/21 routing cases |
| Offline evaluation | `python tools/naab-eval.py run --mode offline --baseline tests/eval/baselines/offline-v0.1.0.json --fail-on-regression` | Passed: 54/54 cases, benchmark unchanged vs baseline |
| Release packaging | `python tools/build_release.py --check-only` | Passed: 13 release artifacts built and verified with SHA256SUMS.txt |
| REUSE compliance | `python tests/validation/check_reuse.py` | Passed: 116 files carry SPDX headers or REUSE.toml coverage; license texts in `LICENSES/` sanity-checked. Official `reuse lint` not re-run (`reuse` CLI not installed) |
| Runtime platform tests | `tests/compatibility/runtime-results.md` | Not Tested (no agent runtime installed) |

REUSE compliance note: the zero-dependency `tests/validation/check_reuse.py` verifies SPDX headers or `REUSE.toml` coverage and license-text sanity on the current tree (116 files). The official `reuse lint` (REUSE 6.3.0, run in a temporary Python environment during Phase 2) verifies file-level metadata against REUSE Specification 3.3; it was not re-run at the 2026-12-23 refresh because the `reuse` CLI is not installed. Neither check verifies legal ownership or the origin of content; those points need owner review.

## 9. Evaluation Engine, Routing, Benchmarking, and Release Checks

Added after the Phase 2 baseline:

- **Evaluation engine (`tools/naab_eval/`, `tools/naab-eval.py`):** offline deterministic evaluation (54 cases across 9 Skills in `tests/eval/cases.json`) and optional live-model adapter (see [EVALUATION.md](EVALUATION.md)).
- **Routing policy & benchmark (`docs/SKILL-ROUTING.md`, `tests/eval/routing_cases.json`):** 21 routing cases covering primary/supporting selection, keyword traps, security preservation, and no-Skill requests. A 47-case held-out set (`tests/eval/routing_heldout.json`) is exercised by `tests/eval/test_eval_engine.py` (report/threshold check, not a generalization proof once tuned against).
- **Benchmarking & regression (`tests/eval/baselines/offline-v0.1.0.json`, `tests/eval/regression_policy.json`):** version-to-version comparisons with configurable thresholds (see [BENCHMARKING.md](BENCHMARKING.md)).
- **Single-source version & REUSE checks:** `tests/validation/check_version.py` and `tests/validation/check_reuse.py` (zero-dependency complement to official `reuse lint`).
- **Release packaging & CI/CD:** `tools/build_release.py` builds verified ZIP bundles + `manifest.json` + `SHA256SUMS.txt`. Workflows: `.github/workflows/validate.yml`, `.github/workflows/live-eval.yml` (manual only), and `.github/workflows/release.yml` (artifact build only; see [EXPORT-AND-RELEASE.md](EXPORT-AND-RELEASE.md)).

## 10. Definition of Done for a Release

1. All automated checks pass.
2. Manual content and security review complete.
3. Activation and behavior tested on at least one real platform runtime and recorded.
4. Remaining limitations documented.
5. License decision recorded as approved or explicitly left pending with owner sign-off.
6. CHANGELOG, CATALOG, and compatibility docs updated.

Current status: items 1, 2, 4 are done for the validation scope; item 3 is not done (no runtime available); item 5 is done (split license approved by the owner: Apache-2.0 for software and executable tooling, CC BY 4.0 for Skills and documentation); item 6 is updated with Phase 2 findings and the licensing change. The project is not runtime-verified.
