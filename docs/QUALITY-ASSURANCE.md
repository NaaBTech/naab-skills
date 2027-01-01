<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Quality Assurance

A Skill is complete only when structure, activation data, behavior, security, and compatibility are checked. This document describes the process and the results of the Phase 2 validation (2026-12-20), the 2026-12-23 refresh, the 2026-12-27 follow-up, and the 2026-12-28 review rounds.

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
- On 2026-12-27, Freebuff Desktop listed all nine project Skills from `.agents/skills/` and loaded `naab-security` `SKILL.md` by name. An OpenCode desktop workspace session the same day also listed all nine Skills in its session catalog and ran the full CLI check suite successfully; explicit loading there was not separately exercised. A Google Antigravity desktop session the same day discovered all nine Skills natively from `.agents/skills/` within the active customization context budget and explicitly read `naab-security/SKILL.md` and one reference file. Product-level implicit activation from an unnamed prompt has not been performed on any platform; a Muse manual session on 2026-12-28 measured description-based selection from a manually supplied catalog instead (3/3 domain prompts correct, negative prompt selected none, reference read on demand, installed copy byte-identical). Procedure is in `tests/behavior/scenarios.md` and `tests/compatibility/runtime-results.md`.

## 5. Behavioral Evaluation

Files: `tests/behavior/scenarios/*.md` (90 scenarios: 45 positive, 27 negative/out-of-scope, 18 complex), `tests/behavior/check_behavior_cases.py` (structure only), `tests/behavior/behavioral-results.md` (results).

Phase 2 results:

- Scenario suite structure: passed (9 files, 90 scenarios, required fields present).
- Real model evaluation (authoring agent, same session as author; condensed outputs preserved): Round 1 (2026-12-20) evaluated 27 scenarios (one positive, one negative, one complex per Skill): 26 Pass; 1 Partial (`DAT-C2`) found a gap in `naab-data-automation`, which was fixed and re-checked as Pass.
- Round 2 (2026-12-27) evaluated the remaining 63 scenarios by the same authoring agent: 63 Pass, no new gap. All 90 scenarios now have recorded results; the output is self-evaluated, not independent.
- Product-level automatic activation and independent review: **Not Tested** (Muse description-based selection in a manual session is recorded in section 7; it is not product auto-activation).

## 6. Security Testing

Tools: `python tests/security/run_security_checks.py`; report: `tests/security/manual-audit.md`.

Automated scan (139 files: Skills, `tools/`, `docs/`, `tests/`, `.github/`, and root docs):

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
- Runtime checks: **Freebuff Desktop partially verified** on 2026-12-27 (discovery of all 9 Skills, explicit `SKILL.md` loading, reference path resolution); **OpenCode partially verified** the same day (session-catalog discovery and workspace CLI checks; explicit loading not exercised); **Google Antigravity partially verified** the same day (native discovery within context budget, explicit `SKILL.md` and reference reads). **Muse partially verified (manual)** on 2026-12-28 (manual catalog, explicit load, description-based selection, negative prompt, reference reading, installed copy; no native discovery). Product-level implicit activation, upload, and all other platforms: **Not Tested**. No platform is labelled fully Tested.

## 8. Current QA Results

Commands run on 2026-12-27 and refreshed on 2026-12-28 (follow-up to the 2026-12-20 Phase 2 run and the 2026-12-23 refresh) with the recorded results:

| Check | Command | Result |
|---|---|---|
| Structural validation | `python tools/naab-skills.py validate` | Passed: 9 skills, 39 references, 0 problems |
| Validation inventory | `python tests/validation/run_validation.py` | Passed |
| Tool regression & safety | `python tests/validation/check_tool.py` | Passed |
| Reference integrity | `python tests/validation/check_references.py` | Passed: 39 references, 0 duplicates |
| Doc link check | `python tests/validation/check_links.py` | Passed: 240 local links and backticked repo paths, no URLs in Skills |
| Activation data | `python tests/activation/check_activation.py` | Passed: 45 positive, 27 negative prompts (data check only) |
| Behavioral structure | `python tests/behavior/check_behavior_cases.py` | Passed: 90 scenarios |
| Behavioral model evaluation | Manual; see `tests/behavior/behavioral-results.md` | Self-evaluated: 27 of 90 in Round 1 (1 gap fixed); remaining 63 in Round 2; all 90 Pass with independent review Not Tested |
| Security scan | `python tests/security/run_security_checks.py` | Passed: 139 files |
| Manual security audit | `tests/security/manual-audit.md` | Completed; licensing resolved (split Apache-2.0 / CC BY 4.0); Freebuff Desktop, OpenCode, Google Antigravity, and Muse (manual) partial runtime checks recorded; other runtime testing remains Not Tested |
| Compatibility and export | `python tests/compatibility/check_compatibility.py` | Passed (static): 14 platforms documented, 90 export/package checks |
| Evaluation engine tests | `python tests/eval/test_eval_engine.py` | Passed: 42 tests (including Anthropic/Gemini adapter shape tests) |
| Routing suite | `python tools/naab-eval.py route` | Passed: 21/21 routing cases |
| Held-out routing | `python tools/naab-eval.py route --routing tests/eval/routing_heldout.json` | Passed: 78/78 cases (Spanish, Arabic, Chinese positives; uncovered-language probes) |
| Fresh held-out routing (frozen 2027-01-01) | `python tools/naab-eval.py route --routing tests/eval/routing_heldout_2027_01_01.json` | First post-freeze measurement: 22/63 (0.349); synthetic/project-authored, not independent validation; router not tuned to it |
| Install and `doctor` commands | `python tests/validation/check_tool.py` | Passed: `install` copies Skills to a target and refuses canonical-root overlap; `doctor` checks canonical health and install targets and exits 1 on drift, incomplete, or uncheckable copies |
| Offline evaluation | `python tools/naab-eval.py run --mode offline --baseline tests/eval/baselines/offline-v0.2.1.json --fail-on-regression` | Passed: 85/85 cases, benchmark unchanged vs baseline |
| Release packaging | `python tools/build_release.py --check-only` | Passed: 13 release artifacts built and verified with SHA256SUMS.txt |
| REUSE compliance (zero-dependency) | `python tests/validation/check_reuse.py` | Passed: 137 files carry SPDX headers or REUSE.toml coverage; license texts in `LICENSES/` sanity-checked |
| Official REUSE lint | `reuse lint` (REUSE 6.3.0, installed in a temporary environment; CI `reuse` job added) | Passed on a clean copy without local-only files on 2026-12-27 (119/119 files compliant with REUSE 3.3 at that time; files added since are covered by `check_reuse.py` and the CI `reuse` job); `check_reuse.py` regex strings carry REUSE-Ignore markers |
| Runtime platform tests | `tests/compatibility/runtime-results.md` | Partial: Freebuff Desktop (discovery, `SKILL.md` load, reference path), OpenCode (catalog discovery, workspace CLI checks), and Google Antigravity (native discovery within context budget, explicit `SKILL.md`/reference reads) verified 2026-12-27, plus Muse manual-session checks 2026-12-28; product-level implicit activation, upload, and other platforms Not Tested |

REUSE compliance note: the zero-dependency `tests/validation/check_reuse.py` verifies SPDX headers or `REUSE.toml` coverage and license-text sanity on the current tree (137 files). Official `reuse lint` (REUSE 6.3.0) verifies file-level metadata against REUSE Specification 3.3; it passed in a temporary environment on 2026-12-27 and now runs in the `reuse` job of `.github/workflows/validate.yml`, installed with `pip install --require-hashes -r .github/requirements-ci.txt` (`reuse[charset-normalizer]==6.3.0` plus all transitive dependencies version- and hash-pinned; Dependabot covers the `pip` ecosystem for that file). Neither check verifies legal ownership or the origin of content; those points need owner review.

## 9. Evaluation Engine, Routing, Benchmarking, and Release Checks

Added after the Phase 2 baseline:

- **Evaluation engine (`tools/naab_eval/`, `tools/naab-eval.py`):** offline deterministic evaluation (85 cases across 9 Skills in `tests/eval/cases.json`) and optional live-model adapter (see [EVALUATION.md](EVALUATION.md)).
- **Routing policy & benchmark (`docs/SKILL-ROUTING.md`, `tests/eval/routing_cases.json`):** 21 routing cases covering primary/supporting selection, keyword traps, security preservation, and no-Skill requests. A 78-case held-out set (`tests/eval/routing_heldout.json`) is exercised by `tests/eval/test_eval_engine.py` (report/threshold check, not a generalization proof once tuned against).
- **Benchmarking & regression (`tests/eval/baselines/offline-v0.2.1.json`, `tests/eval/regression_policy.json`):** version-to-version comparisons with configurable thresholds (see [BENCHMARKING.md](BENCHMARKING.md)).
- **Single-source version & REUSE checks:** `tests/validation/check_version.py` and `tests/validation/check_reuse.py` (zero-dependency complement to official `reuse lint`).
- **Release packaging & CI/CD:** `tools/build_release.py` builds verified ZIP bundles + `manifest.json` + `SHA256SUMS.txt`. Workflows: `.github/workflows/validate.yml`, `.github/workflows/live-eval.yml` (manual only), and `.github/workflows/release.yml` (artifact build only; see [EXPORT-AND-RELEASE.md](EXPORT-AND-RELEASE.md)).

## 9a. Follow-Up Improvements (2026-12-27, Muse item added 2026-12-28)

- **Router languages:** Spanish, Arabic, and Chinese Stage 1 signals for all nine Skills; Arabic/Persian script separation; Latin-script detection for `es`, `pt`, `fr`, `de`, `it`; non-English confidence handling; held-out suite 47/47.
- **Live providers:** Anthropic Messages and Gemini REST adapters with `NAAB_EVAL_PROVIDER` / `--provider`, mock-backed request/response tests, and a `provider` input in `live-eval.yml`.
- **Install command:** `naab-skills.py install` copies Skills to `~/.agents/skills/` with preflight/staging/rollback and is regression-tested.
- **CI:** Python 3.14 added to the validation matrix; official `reuse lint` job (hash-pinned via `.github/requirements-ci.txt`, Dependabot covers `pip` and `github-actions`); GitHub CodeQL Default Setup (`actions`, `python`) verified active and passing on 2026-12-29.
- **Runtime and behavior evidence:** Freebuff Desktop, OpenCode, Google Antigravity, and Muse (manual) partial runtime checks recorded; all remaining 63 behavioral scenarios evaluated (self-evaluated; see the limits in `tests/behavior/behavioral-results.md`).
- **Documentation:** README, routing, evaluation, export/release, compatibility, QA, changelog, and held-out dataset metadata updated.

## 9b. Follow-Up Improvements (Second Round, 2026-12-27)

- **Onboarding and limits:** `docs/QUICKSTART.md`, `docs/QUICKSTART.fa.md`, and a "Known Limitations" section in `README.md`. `docs/PLATFORM-COMPATIBILITY.md` links to quick start and the runtime checklist.
- **Runtime checklist:** `tests/compatibility/runtime-checklist.md` gives required and optional checks, a result template, and platform groups for closing the Not Tested gaps.
- **Independent review template:** `tests/behavior/independent-review-template.md` gives the procedure, rubric, score sheet, and summary fields for a reviewer other than the author model.
- **`doctor` command and Python 3.9 guard:** `naab-skills.py doctor` checks canonical health and local install/export folders; `check_tool.py` parses all shipped Python files with `feature_version=(3, 9)`.
- **Dataset and held-out expansion:** evaluation cases 54 to 85 (multilingual positives and uncovered-language negatives); accepted offline baseline regenerated (85/85, verdict `unchanged`). Held-out routing 47 to 78 (Spanish/Arabic/Chinese positives and uncovered Latin-script probes; 78/78). Arabic phrase matching allows one attached clitic (`و ف ب ك ل`).
- **Live smoke run and release verification:** `live-eval.yml` optional `category` input; `docs/EVALUATION.md` smoke-run example; `docs/EXPORT-AND-RELEASE.md` checksum verification steps with the external-signing gap stated.

## 10. Definition of Done for a Release

1. All automated checks pass.
2. Manual content and security review complete.
3. Activation and behavior tested on at least one real platform runtime and recorded.
4. Remaining limitations documented.
5. License decision recorded as approved or explicitly left pending with owner sign-off.
6. CHANGELOG, CATALOG, and compatibility docs updated.

Current status: items 1, 2, 4 are done for the validation scope; item 3 is partially done (Freebuff Desktop discovery, `SKILL.md` loading, and reference path were verified on 2026-12-27, OpenCode catalog discovery plus workspace CLI checks, and Google Antigravity native discovery plus explicit `SKILL.md`/reference reads were verified the same day; product-level implicit activation and all other platforms remain Not Tested; Muse manual-session checks were added 2026-12-28); item 5 is done (split license approved by the owner: Apache-2.0 for software and executable tooling, CC BY 4.0 for Skills and documentation); item 6 is updated through the 2026-12-28 Muse follow-up. The project is not fully runtime-verified.
