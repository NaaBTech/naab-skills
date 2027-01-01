<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Changelog

All notable changes to NaaB Skills are recorded here. This project follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- **Fresh frozen held-out routing set (2027-01-01):**
  `tests/eval/routing_heldout_2027_01_01.json` (63 synthetic,
  project-authored cases) was frozen by SHA-256 before any router
  tuning against it, with the freeze record in
  `tests/eval/routing_heldout_2027_01_01.freeze.json`. It is
  frozen-before-tuning, not external/independent validation; cases
  must not be edited and the router must not be tuned to pass it.
  First post-freeze measurement: 22/63 (0.349), recorded as-is.

- **Evaluation independence plan and adapter verification (2027-01-01):**
  `docs/EVALUATION.md` now records the freeze-by-hash, blinded,
  independent-reviewer procedure required before any claim beyond
  self-evaluation (project stays Beta until then), with the current
  dataset SHA-256 hashes. `docs/DISTRIBUTION.md` records the locally
  verified Claude Code/Cline/Continue adapter exports (9 Skills,
  48 files, byte-identical to canonical; platform runtime still Not
  Tested) and the deliberate decision not to publish npm/PyPI/GitHub
  Action packages without measured demand.
- **Org consistency pass (2026-12-28):** README carries the NaaBTech
  brand-kit logo (`docs/assets/brand/naab-skills-logo-light.svg` /
  `-dark.svg`, centered `<picture>` width 520) and a "Part of NaaB Tech"
  footer; `check_links.py` now verifies HTML `<img>`/`<source>` references
  and the security scanner enforces the logo/footer presence, inert local
  SVG assets (no script/foreignObject/external href), and raster assets
  ending at their format terminator (no appended payload). Documentation
  counts refreshed (security scan 135 files, REUSE coverage 133 files,
  local doc links 226).

## [0.2.1] - 2026-12-28

### Fixed

- **Report redaction short values:** credential assignments with short values (`token=x`, `client_secret: xyz`) and prose forms (`secret is swordfish`) are now redacted from evaluation reports instead of leaking through the previous 4-character floor.
- **Concurrency bound:** `naab-eval.py run --concurrency` and `run_evaluation(concurrency=...)` now require an integer in [1, 64] instead of accepting unbounded values (which could exhaust threads/sockets in live mode).
- **Dataset regex length cap:** evaluation-case regexes longer than 500 characters are rejected at load time.
- **Security supported versions:** `SECURITY.md` now lists 0.2.x as supported and 0.1.x as superseded (it still said 0.1.x after the version bump).
- **`doctor` incomplete copies:** `tools/naab-skills.py doctor` now exits 1 when an existing install/export folder is missing Skills (`INCOMPLETE`) or cannot be listed (`ERROR`); only a wholly missing optional folder (`MISSING`) still exits 0. Regression-tested in `tests/validation/check_tool.py`.
- **Version checker coverage:** `tests/validation/check_version.py` now requires `.claude-plugin/marketplace.json` to exist with the current version (deleting it no longer passes silently), reports malformed baseline/marketplace JSON as a check failure instead of a traceback, and scans `CONTRIBUTING.md`, both quick starts, `docs/DISTRIBUTION.md`, `docs/EXPORT-AND-RELEASE.md`, and `docs/QUALITY-ASSURANCE.md` for stale version strings.
- **Persian quick start orthography:** `docs/QUICKSTART.fa.md` now uses proper ZWNJ (U+200C) Persian spelling; the security scanner allows U+200C in documentation/test records while keeping canonical Skills and tooling strict against hidden characters.
- **Documentation counts refreshed:** security scan (127 files), REUSE coverage (125 files), local doc links and backticked repo paths (218), and external URL inventory (37) are now recorded consistently in `docs/QUALITY-ASSURANCE.md` and `tests/security/manual-audit.md`; Google Antigravity and Muse partial runtime evidence are recorded in the summary docs and both quick starts.
- **Release staging cleanup safety:** `tools/build_release.py` no longer deletes arbitrary `.naab-release-*` directories next to the output (or in the system temp directory during `--check-only`); only staging directories carrying this tool's own marker file, or a completed release manifest, are cleaned up. Foreign directories are left in place with a warning.
- **Router negation restored:** explicitly negated requests (`Never do a security review`, `Do not check for vulnerabilities`, Persian `نکن`, Turkish `yapma`) no longer activate Skills; guardrail phrasing (`never disable CSRF protection`, `do not use MD5`) still keeps its security signal. Regression cases added to `tests/eval/test_eval_engine.py`.
- **Relative target symlink refusal:** relative `--target`/`--output` paths for `export`, `install`, `doctor`, `package`, and `build_release.py` are no longer resolved before the symlink-ancestor check, so a relative path through a symlinked ancestor is refused like the absolute form. Empty `--target ""`/`--output ""` now errors instead of silently using the default location.
- **Report redaction header keys:** JSON forms of the Anthropic/Gemini credential headers (`{"x-api-key": ...}`, `{"x-goog-api-key": ...}`) are now redacted from evaluation reports.
- **Eval output cannot overwrite the regression policy:** `naab-eval.py run` and `compare` refuse output paths that would replace the `--policy` file, matching the existing baseline/candidate/cases protection.
- **Strict JSON loading:** dataset, routing, policy, and baseline/run JSON files reject duplicate object keys (previously last-wins silently), files over 10 MiB, and excessive nesting with a clean error instead of a traceback.
- **Provider config hardening:** invalid ports and hostnames in `NAAB_EVAL_API_BASE` are rejected at validation, Gemini model names such as `..` are rejected, an unknown `NAAB_EVAL_PROVIDER` value is no longer echoed into errors/reports, and HTTPS-to-HTTP redirect downgrades are refused instead of followed without credentials.
- **YAML plain-scalar guard:** frontmatter values that YAML parsers resolve as timestamps (`2026-01-01`) or sexagesimal numbers (`1:30`) are now rejected unquoted, matching the existing boolean/number guard.
- **Checker coverage:** `validate-dataset` also validates the held-out routing set; `check_links.py` verifies backticked repo-relative paths exist; `check_reuse.py` validates `REUSE.toml` annotation copyrights and that every annotation path matches a real file; `LICENSE` scope tables now list the marketplace manifest and the two new test documents.
- **Held-out set wording:** `docs/SKILL-ROUTING.md` and `docs/EVALUATION.md` now state that the Spanish/Arabic/Chinese held-out cases were added alongside the router phrase packs and measure pack coverage, not independent generalization.
- **Documentation consistency:** Antigravity partial runtime evidence added to the remaining summary docs; behavioral Round 2 duplicate rows removed (63 unique scenarios, matching the recorded counts); `docs/ARCHITECTURE.md` command table and layout include `install`, `doctor`, and the marketplace manifest; distribution evidence limits noted in `docs/DISTRIBUTION.md`.
- **Final fresh-eyes round (2026-12-28):** router negation expanded (English `no ... needed`/`skip`/`avoid`/`without`/`don't want` forms, Persian `نده`/`نمیخواهم`/`بدون`, Turkish `yapmayınız`, Spanish/Arabic/Chinese negations, comma-clause handling so positive clauses after a negated one still route); report redaction covers suffixed credential keys (`SECRET_KEY`, `aws_secret_access_key`, `password_hash`), `Authorization: Token`/`Digest`, quoted `session_cookie`, more token shapes (`sk_live_`, `whsec_`, `gho_`/`ghs_`, `hf_`, `npm_`, Telegram, `ya29.`, `ASIA`), bare `x-api-key` values, and credential query parameters; eval outputs can no longer overwrite any dataset/policy/baseline/canonical Skill file (case-insensitive path comparison included); the regression gate treats stripped results (no skill/expected/scores) as insufficient evidence instead of trusting claimed summaries; dataset regex safety rejects repeated unbounded quantifiers and backreferences, and the chunked evaluator overlap covers longer spanning matches; strict JSON (duplicate keys, `NaN`/`Infinity`) now also applies to semantic/judge payloads, the release manifest, marketplace manifest, and activation cases, with size caps enforced before reading; provider base URLs reject percent-encoded hosts, port 0, dot segments, and control characters, and expanded IPv6 loopback is accepted for local HTTP; release staging/manifest markers are verified by exact content and shape before any deletion; Skill validation rejects bare `mailto:`/`data:`/`javascript:` schemes, entity-obfuscated schemes, unquoted `href`/`src`, and more hidden characters, and `export` re-checks the canonical layout at copy time; checkers hardened (`check_reuse.py` validates every SPDX tag in every file and strict annotation parsing, `check_version.py` validates marketplace identity/skills/repository and wider stale-version patterns, `check_links.py` covers HTML/autolink/backticked `.agents`/`.github` paths, security scanner anchors the SPDX-header exemption to header position and flags obfuscated URLs in instruction content). Regression tests added (41 eval-engine tests); documentation consistency fixes across README, PLATFORM-COMPATIBILITY, QUALITY-ASSURANCE, EVALUATION, SKILL-ROUTING, both quick starts, manual audit, runtime checklist/results, and behavioral results.

### Changed

- **CI supply chain:** the official REUSE tool in `.github/workflows/validate.yml` is now installed from `.github/requirements-ci.txt` with `pip install --require-hashes` (reuse 6.3.0 and all transitive dependencies version- and hash-pinned); Dependabot now also covers the `pip` ecosystem for that file in addition to `github-actions`, and the security scanner fails if a requirement loses its pin/hash or the workflow stops using `--require-hashes`.
- **Security scanner allowlist path-scoped:** social/directory hosts (`instagram.com`, `linkedin.com`, `t.me`, `x.com`, `skills.sh`, and `github.com`) are now allowed only for the project's own account paths (plus the documented `continuedev/continue` repository), not for any path on those hosts.
- **Held-out freeze policy:** `docs/EVALUATION.md` and `docs/SKILL-ROUTING.md` now record that held-out paraphrases must be frozen before any future router/language tuning, so held-out results stay an honest measurement instead of a tuning target.
- **Distribution evidence levels:** the repository is public (verified 2026-12-28) and private vulnerability reporting plus the `skills.sh` listing (https://www.skills.sh/naabtech/naab-skills) are owner-confirmed as of 2026-12-28; the `gh skill` dry-run and CodeQL Default Setup remain unverified (owner believes both are in place but could not confirm), and the Claude Code marketplace runtime remains Not Tested. See `docs/DISTRIBUTION.md`.
- **Copyright holder unified:** every SPDX copyright header and `REUSE.toml` annotation now uses the single holder form `2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors`; `check_reuse.py` accepts only that form so the wording cannot drift again, and the security scanner exempts only that exact SPDX header line in tooling.

### Added

- **Muse runtime checks:** a Muse manual session (2026-12-28) passed manual-catalog discovery of all 9 Skills, explicit `naab-security` loading, description-based selection for three unnamed domain prompts with a negative prompt selecting no Skill, on-demand reference reading, and a byte-identical installed copy; recorded with its limits (no native repository discovery) in `tests/compatibility/runtime-results.md` and the summary docs.

## [0.2.0] - 2026-12-27

### Added

- **Modular Evaluation Engine (`tools/naab_eval/`, `tools/naab-eval.py`):** provider-independent evaluation system with separate evaluators for activation, routing, reference utilization, and behavioral/safety rubrics; deterministic offline mode (CI-safe) and optional live OpenAI-compatible HTTP adapter configured via environment variables (no hardcoded credentials, separate judge model, request/cost caps). See `docs/EVALUATION.md`.
- **Evaluation & Routing Datasets (`tests/eval/`):** 85 structured evaluation cases across all 9 Skills (`cases.json`: positive, negative, boundary, behavioral, reference, adversarial, including multilingual cases added in follow-up 2), 21 routing benchmark cases (`routing_cases.json`), configurable regression thresholds (`regression_policy.json`), accepted offline baseline (`baselines/offline-v0.1.0.json`, later regenerated as `baselines/offline-v0.2.0.json` for this release; the v0.1.0 baseline is kept as the historical record of the 54-case dataset), and unit/integration test suite (`test_eval_engine.py`).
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

### Added (follow-up, 2026-12-27)

- **Router language coverage:** Stage 1 now has Spanish, Arabic, and Chinese intent signals for all nine Skills, Arabic/Persian script separation, and lightweight stopword detection for Latin-script languages (`es`, `pt`, `fr`, `de`, `it`). Uncovered non-English prompts report low confidence (`0.25`) and route to the optional Stage 2 semantic stage. Held-out routing is now 47/47, including `HO-OTHER-01`.
- **Live provider adapters:** `AnthropicMessagesProvider` (Messages API) and `GeminiProvider` (`generateContent` REST API) share the existing request caps, retries, redirect safety, and cost estimation. Select them with `NAAB_EVAL_PROVIDER` or `--provider`; `live-eval.yml` gained a `provider` input. Tests use mocked request/response shapes only (no vendor calls).
- **`install` command:** `tools/naab-skills.py install [--target DIR] [--force]` copies canonical Skills to `~/.agents/skills/` by default with the existing preflight/staging/rollback safety. Regression-tested in `check_tool.py`.
- **CI hardening:** Python 3.14 added to the `validate.yml` matrix (Linux, macOS, Windows); a separate `reuse` job runs official `reuse lint` (REUSE 6.3.0); CodeQL analysis (`actions`, `python`) runs via GitHub Default Setup (no duplicate `.github/workflows/codeql.yml` added).
- **Freebuff Desktop runtime evidence (partial):** a 2026-12-27 check confirmed the session listed all nine project Skills from `.agents/skills/`, loaded the canonical `naab-security` `SKILL.md` by name, and resolved its reference files from the reported base directory. Implicit activation and upload remain Not Tested.
- **Behavioral evaluation completed (self-evaluated):** the remaining 63 scenarios were evaluated by the same authoring agent, so all 90 scenarios now have recorded results. Independent review and automatic activation remain Not Tested.

### Added (follow-up 2, 2026-12-27)

- **Quick start and limitations:** added `docs/QUICKSTART.md` and Persian `docs/QUICKSTART.fa.md` with setup steps for native readers, install, adapter exports, upload surfaces, and local checks. Added a "Known Limitations" section to `README.md`.
- **Runtime verification checklist:** added `tests/compatibility/runtime-checklist.md` with required checks, optional upload checks, a result template, and platform groups.
- **Independent review template:** added `tests/behavior/independent-review-template.md` with procedure, rubric, score sheet, and summary fields so a reviewer other than the author model can score scenarios.
- **`doctor` command:** `tools/naab-skills.py doctor [--target DIR]` reports canonical skill health and the status of local install or export folders. Missing optional folders are reported as MISSING and do not fail the command; canonical validation errors return exit code 1.
- **Python 3.9 syntax guard:** `tests/validation/check_tool.py` now parses every shipped Python file under `tools/` and `tests/` with `ast.parse(..., feature_version=(3, 9))`.
- **Live smoke runs:** `live-eval.yml` gained an optional `category` input; `docs/EVALUATION.md` documents a small live smoke-run command.
- **Evaluation dataset expanded (54 to 85 cases):** added 27 multilingual positive cases (nine each in Spanish, Arabic, and Chinese, one per Skill) and 4 uncovered-language negative cases (`de`, `fr`, `pt`, `it`). Regenerated the accepted offline baseline; it passes 85/85 with verdict `unchanged`.
- **Held-out routing expanded (47 to 78 cases):** added nine Spanish, nine Arabic, and nine Chinese positives plus four uncovered-language no-Skill probes. Arabic phrase matching now allows one attached conjunction/preposition prefix (`و ف ب ك ل`). Held-out routing passes 78/78.
- **Release verification guidance:** `docs/EXPORT-AND-RELEASE.md` now documents checksum verification and states that external signing (Sigstore/SLSA) is not implemented.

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

### Fixed (final review, 2026-12-27)

- **Router overlap rule:** code-change requests that name a concrete security flaw (for example "Refactor the invoice module and fix the SQL injection flaw") now keep `naab-software-engineering` as primary with `naab-security` supporting, matching `docs/SKILL-ROUTING.md` overlap rule 2. Audit/review/hardening deliverables and guardrail statements ("never disable CSRF protection") stay security-primary. This also fixes held-out case `HO-EN-06`.
- **Hidden-character policy:** the canonical validator now rejects Unicode directional isolate controls (`U+2066`–`U+2069`) and line/paragraph separators (`U+2028`, `U+2029`), matching the documented hidden-character policy and the security scanner. The security scanner rejects the same separator characters. Frontmatter parsing now splits only on LF/CRLF/CR, so Unicode line/paragraph separators and C0 separators cannot hide by becoming silent line breaks.
- **Junction handling:** the security scanner and reference checker detect Windows NTFS junctions/reparse points on all Python versions (not only 3.12+), matching the canonical validator.
- **Reference checker:** frontmatter stripping accepts UTF-8 BOM and `--- # comment` delimiters, matching the validator.
- **Release verification:** `tools/build_release.py` now verifies the fixed `0644` ZIP entry permissions in addition to checksums, bytes, timestamps, and entry ordering.

### Fixed (encoding, credential-redirect, and YAML-decode review, 2026-12-27)

- **Console encoding:** all three CLIs (`tools/naab-skills.py`, `tools/naab-eval.py`, `tools/build_release.py`) now reconfigure stdout/stderr to UTF-8 (`errors="backslashreplace"`) at startup. On Windows the default cp1252 console previously crashed with `UnicodeEncodeError` when printing non-ASCII output such as Persian routing JSON or non-ASCII paths.
- **Redirect credential leak:** `_NoAuthRedirectHandler` now strips `x-api-key` (Anthropic) and `x-goog-api-key` (Gemini) in addition to `Authorization` on cross-host/scheme-downgrade/port-change redirects; urllib copies those headers onto redirected requests, so adapter keys previously leaked to the redirect target.
- **Frontmatter fidelity:** folded block scalars (`>`) with leading blank lines now decode with the leading line break a YAML parser produces (previously one newline was dropped). Plain (unquoted) frontmatter scalars that YAML would resolve to null/boolean/number (`123`, `yes`, `null`, `~`, `1.5`, `0x1F`, `.inf`, ...) are now rejected with a "quote it" error instead of being silently read as strings by the validator but as typed values by agent platforms.
- **Eval-run provenance:** `naab_eval.loader.current_git_commit` now mirrors `build_release.current_commit` — a parent repository's HEAD is reported as `unknown` for nested checkouts and dirty trees are marked `-dirty` — and both git helpers decode subprocess output as UTF-8 with replacement instead of the locale encoding. Router-language mentions in `README.md` and the quick starts now include Persian and Turkish.

### Fixed (second deep-review round, 2026-12-27)

- **Router double-counting:** ASCII intent phrases repeated across language packs (for example `readme` or `xss`) now score once per Skill instead of once per pack; routing suites, the held-out set, and the 85-case offline evaluation still pass with the accepted baseline verdict `unchanged`.
- **`doctor` drift detection:** `naab-skills.py doctor` now byte-compares present install/export copies against the canonical source, reports `DRIFT`, and exits 1 when a copy differs (previously it only checked folder presence). Missing optional folders still do not fail.
- **Version validation in the eval engine:** `naab_eval.read_version` rejects non-SemVer `VERSION` content, and `naab-eval.py` reports a broken `VERSION` file as a clean CLI error instead of a traceback.
- **Console encoding in test scripts:** every `tests/` entry script now reconfigures stdout/stderr to UTF-8 at startup, matching the CLIs, so contributors on Windows code pages can run the checks locally with non-ASCII paths.
- **Anchor checking:** `tests/validation/check_links.py` now uses GitHub-style heading slugs (inline Markdown stripped, duplicate headings suffixed `-1`/`-2`, non-ASCII letters kept) and ignores headings inside fenced code blocks.

### Fixed (third deep-review round, 2026-12-27)

- **Release CLI flag combination:** `tools/build_release.py --check-only --output <dir>` now exits 2 with a clear error instead of silently ignoring `--output`; `--output` defaults to `dist/release` only when not given.

### Added (OpenCode verification and de-branding, 2026-12-27)

- **OpenCode workspace verification:** the full check suite was run from an OpenCode desktop workspace session (Windows, Python 3.14.7 via the `py` launcher; the `opencode` CLI binary is not on PATH there) and passed end to end. Recorded as partial evidence (session-catalog discovery and workspace CLI checks; explicit Skill loading and implicit activation not exercised) in `tests/compatibility/runtime-results.md`, with matching summary lines in `README.md`, `docs/PLATFORM-COMPATIBILITY.md`, `docs/EVALUATION.md`, `docs/QUALITY-ASSURANCE.md`, both quick starts, and `tests/compatibility/runtime-checklist.md`.
- **De-branding:** removed the local `.freebuff/` tool-state folder from the workspace at that time (it is local, gitignored state that Freebuff may recreate on later runs; its presence is not tracked content) and replaced author-agent brand mentions ("Freebuff coding agent (Buffy)" and similar) with neutral "authoring agent" wording in the behavioral/security/QA records, `README.md`, and the historical changelog lines. The `freebuff` platform registry entry, compatibility matrix row, and Freebuff Desktop runtime-evidence record are unchanged because they describe a supported platform and factual test evidence.

### Fixed (final review round, 2026-12-27)

- **Reference suggestion morphology:** `suggest_references` now also matches stemmed prompt/cue tokens (plurals and `-ing`/`-ed` forms such as pipelines/reporting, scripting, planning, threat modeling), so natural phrasings suggest the intended reference instead of none. Nine references that previously never triggered on their own title phrasing now do; three additional in-skill cues were added (`reliability`/`security testing`, `analysis`/`methods`, `reporting`/`decision`). Routing suites, the held-out set, and the 85-case offline evaluation still pass with the accepted baseline verdict `unchanged`.

### Added (final distribution & alignment, 2026-12-27)

- **Organization alignment (`NaaBTech/.github`):** updated `LICENSE`, `REUSE.toml`, `README.md`, `SECURITY.md`, and `tests/security/run_security_checks.py` with `NaaB Tech` (`https://naabtech.ir`) ownership, official channels, and GitHub-native `Validate` badge; trimmed duplicate `macos-latest` Python `3.13` CI matrix entry while keeping `macos-latest` `3.14`.
- **Distribution manifest and guide:** added `.claude-plugin/marketplace.json` referencing canonical `./.agents/skills/naab-*` directories (covered by `REUSE.toml`, `check_reuse.py`, `check_version.py`, and `run_security_checks.py`) and `docs/DISTRIBUTION.md` documenting verified publishing paths for `skills.sh`, Claude Code marketplace, `clawhub.ai`, `gh skill`, and third-party directories.

### Pending / Not Tested

- Only Freebuff Desktop (discovery, `SKILL.md` loading, reference path), OpenCode (session-catalog discovery, workspace CLI checks), and Google Antigravity (native discovery within context budget, explicit `SKILL.md`/reference reads) have partial runtime checks. Implicit activation, manual upload, and all other platforms remain Not Tested.
- All 90 behavioral scenarios have been evaluated by the same authoring agent (self-evaluation); independent evaluation, automatic activation, and live-source verification for research scenarios remain Not Tested.
- License decision resolved in the licensing update in this release (split Apache-2.0 / CC BY 4.0).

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
- License was not selected at the time of 0.1.0; resolved in the licensing update in 0.2.0.

[Unreleased]: https://github.com/NaaBTech/naab-skills/compare/v0.2.1...HEAD
[0.2.1]: https://github.com/NaaBTech/naab-skills/releases/tag/v0.2.1
[0.2.0]: https://github.com/NaaBTech/naab-skills/releases/tag/v0.2.0
[0.1.0]: https://github.com/NaaBTech/naab-skills/releases/tag/v0.1.0
