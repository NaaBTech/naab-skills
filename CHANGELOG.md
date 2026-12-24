<!-- SPDX-FileCopyrightText: 2026 NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Changelog

All notable changes to NaaB Skills are recorded here. This project follows [Semantic Versioning](https://semver.org/).

## [Unreleased] - Phase 2 validation

### Added

- **Modular Evaluation Engine (`tools/naab_eval/`, `tools/naab-eval.py`):** provider-independent evaluation system with separate evaluators for activation, routing, reference utilization, and behavioral/safety rubrics; deterministic offline mode (CI-safe) and optional live OpenAI-compatible HTTP adapter configured via environment variables (no hardcoded credentials, separate judge model, request/cost caps). See `docs/EVALUATION.md`.
- **Evaluation & Routing Datasets (`tests/eval/`):** 54 structured evaluation cases across all 9 Skills (`cases.json`: positive, negative, boundary, behavioral, reference, adversarial), 21 routing benchmark cases (`routing_cases.json`), configurable regression thresholds (`regression_policy.json`), accepted offline baseline (`baselines/offline-v0.1.0.json`), and unit/integration test suite (`test_eval_engine.py`).
- **Centralized Skill Routing Policy (`docs/SKILL-ROUTING.md`):** platform-independent primary/supporting Skill selection, overlap resolution, conflict priority (security preserved), ambiguity handling, and no-Skill rules.
- **Benchmarking & Regression Detection (`tools/naab_eval/benchmark.py`, `docs/BENCHMARKING.md`):** explicit baseline protection, version-to-version comparison with condition warnings, and verdict classification (`critical_failure`, `regressed`, `insufficient_evidence`, `improved`, `unchanged`).
- **Authoritative `VERSION` file & CI/CD checks:** root `VERSION` file loaded dynamically by tooling, `tests/validation/check_version.py`, zero-dependency `tests/validation/check_reuse.py`, deterministic release packager `tools/build_release.py` with `manifest.json` + `SHA256SUMS.txt`, manual `.github/workflows/live-eval.yml`, and build-only `.github/workflows/release.yml`. See `docs/EXPORT-AND-RELEASE.md`.
- **Hardened Export (`tools/naab-skills.py`):** full preflight validation before touching any destination, staging + byte-for-byte hash verification, backup/rollback on swap failure, preservation of unrelated sibling files, and expanded regression tests in `tests/validation/check_tool.py`.
- **Technical Domain Depth & Operational Workflows:** added targeted, non-redundant guidance across all 9 Skills' `references/` (distributed systems/saga/circuit breaker, OpenAPI contract design, dependency management, technical debt; 9-step backup/change/rollback, OpenTelemetry, drift detection, FinOps; data governance, lineage, CDC/streaming, schema evolution, quality monitoring; contract, fuzz, property-based, mutation, accessibility/WCAG testing, test data management; model selection/cost optimization, checkpointing/recovery, tool-calling reliability, agent observability; evidence grading, systematic research protocol, reproducibility/traceability; transitive advisory triage; threat-model depth tree; doc update/deprecation rule; planning granularity tree).
- Behavioral scenario suite: 90 scenarios across 9 files in `tests/behavior/scenarios/` (5 positive, 3 negative, 2 complex per Skill) and `tests/behavior/check_behavior_cases.py` structure checker.
- `tests/behavior/behavioral-results.md`: 27 evaluated scenarios with condensed representative outputs and limitations.
- Deep content and technical accuracy audit across all 39 reference files: fixed broken Markdown tables (`document-types.md`, `reporting-templates.md`), `EXPLAIN ANALYZE` execution hazard and stale-write/tie-breaker SQL issues (`sql-and-databases.md`), DNSSEC vs domain-hijacking and SSH/firewall anti-lockout guidance (`infrastructure-network-security.md`), SQL output-encoding contradiction and OWASP/CSRF alignment (`application-security.md`), unsalted identifier hashing (`privacy-data-protection.md`), prompt-injection delimiter breakout and MCP tool-poisoning notes (`prompt-context-engineering.md`, `tools-mcp-orchestration.md`), Kubernetes Secret base64/stateful-firewall/exec-form clarifications (`containers-cloud.md`, `networking-tls.md`, `cicd-monitoring-reliability.md`), Bash `pipefail`/PowerShell strict mode (`scripting-automation.md`), fact-check verdict taxonomy alignment across `naab-research-analysis`, and standardized security/test-data gates across `naab-testing-quality`.
- `tests/security/manual-audit.md`: updated scanned file count, `tools/naab-skills.py` imports, and export/ZIP safety notes.
- `tests/validation/check_references.py`: reference existence, link guidance, local resolution, duplication, and standalone-SKILL checks.
- `tests/validation/check_links.py`: local documentation link check and no-external-URL check for Skills.
- `.github/workflows/validate.yml`: read-only, SHA-pinned CI workflow running the full validation, tool, reference, link, activation, behavior, security, compatibility, and eval checks across Linux, Windows, and macOS (Python 3.9-3.13), plus reusable `gitleaks` and `actionlint` jobs pinned to `NaaBTech/.github`.
- `.github/dependabot.yml`: weekly Dependabot updates for `github-actions` matching `NaaBTech/.github` (`cooldown` 7 days, `build` prefix).
- `.gitattributes` and `.editorconfig`: LF line-ending normalization, binary rules, and editor formatting defaults aligned with `NaaBTech/.github`.
- `tests/validation/check_tool.py`: regression and safety test suite for `tools/naab-skills.py` covering YAML unescaping, validation edge cases, symlink/junction handling, normalized `./references/` links, `ftp://` rejection, export overlap/drift protection, reproducible atomic ZIP builds, and `list` exit code behavior.
- Runtime test record in `tests/compatibility/runtime-results.md` with environment inventory.

### Changed

- Platform lists and documentation ordered by popularity while keeping vendor platforms grouped (Claude Code/Claude.ai, ChatGPT/OpenAI Codex CLI, Google Antigravity/Gemini CLI, and so on).
- **Licensing metadata hardened for REUSE:** added `REUSE.toml` for canonical Skill files and `tests/activation/cases.json`; added `SPDX-FileCopyrightText` lines to Markdown and Python headers; removed the non-standard `spdxLicense` key from `tests/activation/cases.json`; mapped `REUSE.toml` and `.gitignore` to Apache-2.0 in `LICENSE`. `reuse lint` (REUSE 6.3.0) reports zero problems.
- **Licensing adopted (owner-approved split license):** Apache-2.0 for software and executable tooling (`tools/`, `tests/**/*.py`, `tests/activation/cases.json`); CC BY 4.0 for Skills and documentation (`.agents/skills/`, docs, README, catalog, written behavioral scenarios and reports). Official texts added as `LICENSES/Apache-2.0.txt` and `LICENSES/CC-BY-4.0.txt`; `LICENSE` now gives the scope mapping, attribution example, and third-party rules; README, CONTRIBUTING, SECURITY, and architecture docs updated; SPDX identifiers added to source files.
- Compatibility correction: Cline and Continue changed from Native/Unknown to `Adapter Required` (neither reads `.agents/skills/` per official docs/source).
- `docs/PLATFORM-COMPATIBILITY.md`: re-verified 13 tool-registry platforms (plus ChatGPT as import-only) against current official documentation; distinguished native discovery, adapter export, and manual upload; ChatGPT upload details updated.
- `docs/QUALITY-ASSURANCE.md`: updated methods, results, and remaining gaps.
- Security scanner now covers documentation and root docs with an allow-list of documentation link hosts; prompt-injection patterns apply to Skill and tool content.
- Validator now rejects symbolic links in canonical Skill folders.
- `naab-data-automation`: added a workflow for suspected data corruption (stop writes, preserve evidence, scope, restore or reviewed repair, verify).
- README platform table and license notice updated to reflect the approved split license.

### Fixed

- Validator now enforces the `naab-` prefix, required section order, and strict canonical layout (`SKILL.md` plus direct lowercase kebab-case `references/*.md` files). It rejects symbolic links, hidden paths, and unexpected files or directories in the skills root and skill folders.
- Copy export refuses to overwrite a destination that is a symbolic link. `compatibility` checks now verify every compatibility-matrix status label (including ChatGPT), require documented rows for all platforms, and check every entry in packaged ZIPs.
- `tests/behavior/check_behavior_cases.py` rejects unexpected scenario files and empty required fields. `tests/activation/check_activation.py` has a duplicate stopword removed.
- Security scan rejects hidden paths in the canonical Skill layout.
- `naab-testing-quality`: added trust-boundary guidance in `Security and Safety` (treat test logs, bug reports, fixtures, and external artifacts as untrusted data).
- `tests/compatibility/check_compatibility.py`: added per-platform status cross-checking for `README.md` against `docs/PLATFORM-COMPATIBILITY.md`; `tests/validation/check_links.py`: added exact-case checking for local doc links.
- `tests/security/run_security_checks.py`: extended scanning to `.github/` and root files, NTFS junctions, and `ftp://`/`file://` URLs.
- Aligned `SECURITY.md`, `README.md`, `CONTRIBUTING.md`, and `LICENSE` with `NaaBTech/.github` organization defaults (disclosure route `info@naabtech.ir` for private repos, `CODE_OF_CONDUCT.md`, `SUPPORT.md`, branch/commit defaults, and Apache-2.0 scope for `.github/`, `.gitattributes`, and `.editorconfig`).
- Documentation fixes: scanner scope in `docs/SECURITY-POLICY.md`, full check lists (including `list` and `check_tool.py`) in `README.md`, `CONTRIBUTING.md`, and `docs/CONTRIBUTION-GUIDELINES.md`, ChatGPT export guidance in `docs/PLATFORM-COMPATIBILITY.md`, `--force` and package behavior in `README.md`, layout and export safety in `docs/ARCHITECTURE.md`, negative desk-check note in `tests/behavior/behavioral-results.md`, and external-link count and list in `tests/security/manual-audit.md`.

### Fixed (deep review)

- **Regression gate hardening:** `compare_runs` now requires identical case sets, rejects duplicate case IDs, detects doctored summaries, counts per-Skill regressions and disappeared metrics, and `--fail-on-regression` also fails on `insufficient_evidence`. Baselines are schema-validated, secret-redacted, and written atomically without following symlinks.
- **Evaluator correctness:** forbidden Skills fail negative cases; empty responses fail safety-critical cases; technical accuracy gates passing; judge `NaN`/exceptions no longer inflate or crash scores; dataset regexes are length-capped and nested-quantifier patterns are rejected at load.
- **Router robustness:** no-Skill patterns no longer override strong domain intent; subset routing cannot crash or invent Skills; security preservation respects the supporting cap (including semantic null primary); phrase regexes are precompiled (routing suite ~25x faster).
- **Loader/policy strictness:** empty datasets, unknown fields, contradictory expectations, malformed fixture/policy values, and missing policy files are validation errors instead of silent defaults or tracebacks.
- **Provider safety:** invalid numeric env config raises a clean provider error; token counts are sanitized; non-text content is rejected; redirects strip `Authorization` cross-host.
- **Skill validator:** frontmatter parsing now rejects values a real YAML parser would reject or read differently (colon/comment in plain scalars, unclosed quotes, unknown escapes; `\u003c` decodes before the `<` ban), accepts BOM/`>+`/`--- # comment`, validates reference file contents (UTF-8, external URLs, escaping links, size), ignores fenced-code headings, and rejects empty required sections, Windows reserved reference names, and hidden characters.
- **Export/package/release:** `package`/`export` ZIP overwrite requires `--force`; native-platform `--target`/`--force` misuse errors instead of silently doing nothing; symlinked ancestors are refused; ZIP bytes are platform-deterministic (`create_system`, pinned compression, 0644 outputs, LF manifest/checksums); `build_release` builds in staging and swaps atomically so stale artifacts and checksum files for failed builds cannot survive.
- **Checkers/CI:** REUSE checker ignores generated export copies and verifies the license split per path; version checker requires the accepted baseline and scans CATALOG/workflow version strings; link checker validates anchors and reference-style links; security scanner covers modern credential shapes (`sk-proj-`, `github_pat_`, JWT), JSON/unquoted credentials, and root/config files; compatibility checker verifies export targets, `.gitignore` coverage, and unknown/duplicate platform rows; release workflow verifies the tag matches `VERSION`; live-eval caps are numeric, bounded, and serialized with a concurrency group.
- **Content/docs:** `naab-security` description gained trigger terms and a negative boundary, and its body no longer claims near-universal activation; masked test data guidance aligned with the privacy reference; stale QA counts corrected; `SECURITY.md` now documents the opt-in live evaluation network path; CRLF files normalized to LF.
- **Final-round adversarial fixes:** alternation/nested-group dataset regexes rejected; forbidden-pattern scan covers full response text; benchmark summary/per-Skill metrics recomputed from results (doctored/NaN/disappearing metrics cannot pass); report redaction covers JSON credential forms and DSNs; baseline cannot be overwritten by its own run outputs; `build_release --output` refuses non-release directories; frontmatter delimiters must be column-0 and block scalars decode faithfully; hidden/control characters and external URLs (including fenced/protocol-relative/www) rejected in Skills and references; package export preflights all ZIPs; checkers mutation-tested (secret shapes, workflow version scan, export-target table, CATALOG/frontmatter sync); router handles negation, moderate intent after no-Skill phrases, Unicode normalization, and schema/migration, root-cause, nightly-report, rate-limiting, hidden-instruction, and comparison prompts. Eval tests now 35.

### Pending / Not Tested

- No runtime platform tests were performed (no agent CLIs installed on the validation machine). All platforms remain Not Tested.
- 63 of 90 behavioral scenarios were not executed; automatic activation was not tested.
- License decision resolved in the licensing update under Unreleased (split Apache-2.0 / CC BY 4.0).

## [0.1.0] - 2026-12-20

Initial development release. Not yet platform-tested.

### Added

- Repository architecture with one canonical Skill source in `.agents/skills/`.
- Nine comprehensive domain Skills, each with a self-contained `SKILL.md` and focused `references/` documents:
  - `naab-security` (8 references)
  - `naab-software-engineering` (4 references)
  - `naab-infrastructure-devops` (4 references)
  - `naab-ai-agent-engineering` (4 references)
  - `naab-testing-quality` (4 references)
  - `naab-research-analysis` (3 references)
  - `naab-documentation` (4 references)
  - `naab-data-automation` (4 references)
  - `naab-productivity-management` (4 references)
- `tools/naab-skills.py` — standard-library Python tool with `list`, `validate`, `export --platform`, and `package --skill` commands.
- Project documentation: `README.md`, `CATALOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, `docs/ARCHITECTURE.md`, `docs/AUTHORING-STANDARD.md`, `docs/QUALITY-ASSURANCE.md`, `docs/SECURITY-POLICY.md`, `docs/PLATFORM-COMPATIBILITY.md`, `docs/CONTRIBUTION-GUIDELINES.md`.
- Automated tests:
  - `tests/validation/run_validation.py` — structural validation.
  - `tests/activation/cases.json` and `tests/activation/check_activation.py` — positive and negative activation scenarios.
  - `tests/behavior/scenarios.md` — manual behavioral evaluation protocol.
  - `tests/security/run_security_checks.py` — static security pattern scan.
  - `tests/compatibility/check_compatibility.py` — documentation and export integrity checks.
- Platform compatibility matrix covering Antigravity, OpenCode, Freebuff, Claude Code, Claude.ai, Codex CLI, ChatGPT Desktop, Cursor, Gemini CLI, GitHub Copilot, Windsurf, Cline, Roo Code, and Continue.

### Known Limitations

- No runtime testing on any agent platform has been performed. All compatibility claims are documentation-based.
- Activation and behavioral checks use structured test data and static checks; real model evaluation is still manual.
- License was not selected at the time of 0.1.0; resolved in the licensing update under Unreleased.

[0.1.0]: https://github.com/NaaBTech/naab-skills/releases/tag/v0.1.0
