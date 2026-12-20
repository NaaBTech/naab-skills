<!-- SPDX-FileCopyrightText: 2026 NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Changelog

All notable changes to NaaB Skills are recorded here. This project follows [Semantic Versioning](https://semver.org/).

## [Unreleased] - Phase 2 validation

### Added

- Behavioral scenario suite: 90 scenarios across 9 files in `tests/behavior/scenarios/` (5 positive, 3 negative, 2 complex per Skill) and `tests/behavior/check_behavior_cases.py` structure checker.
- `tests/behavior/behavioral-results.md`: 27 evaluated scenarios with condensed representative outputs and limitations.
- Deep content and technical accuracy audit across all 39 reference files: fixed broken Markdown tables (`document-types.md`, `reporting-templates.md`), `EXPLAIN ANALYZE` execution hazard and stale-write/tie-breaker SQL issues (`sql-and-databases.md`), DNSSEC vs domain-hijacking and SSH/firewall anti-lockout guidance (`infrastructure-network-security.md`), SQL output-encoding contradiction and OWASP/CSRF alignment (`application-security.md`), unsalted identifier hashing (`privacy-data-protection.md`), prompt-injection delimiter breakout and MCP tool-poisoning notes (`prompt-context-engineering.md`, `tools-mcp-orchestration.md`), Kubernetes Secret base64/stateful-firewall/exec-form clarifications (`containers-cloud.md`, `networking-tls.md`, `cicd-monitoring-reliability.md`), Bash `pipefail`/PowerShell strict mode (`scripting-automation.md`), fact-check verdict taxonomy alignment across `naab-research-analysis`, and standardized security/test-data gates across `naab-testing-quality`.
- `tests/security/manual-audit.md`: updated scanned file count (`83`), `tools/naab-skills.py` imports, and export/ZIP safety notes.
- `tests/validation/check_references.py`: reference existence, link guidance, local resolution, duplication, and standalone-SKILL checks.
- `tests/validation/check_links.py`: local documentation link check and no-external-URL check for Skills.
- `tests/validation/check_tool.py`: regression and safety test suite for `tools/naab-skills.py` covering YAML unescaping, validation edge cases, symlink/junction handling, export overlap/drift protection, reproducible atomic ZIP builds, and `list` exit code behavior.
- Runtime test record in `tests/compatibility/runtime-results.md` with environment inventory.

### Changed

- Platform lists and documentation ordered by popularity while keeping vendor platforms grouped (Claude Code/Claude.ai, ChatGPT/OpenAI Codex CLI, Google Antigravity/Gemini CLI, and so on).
- **Licensing metadata hardened for REUSE:** added `REUSE.toml` for canonical Skill files and `tests/activation/cases.json`; added `SPDX-FileCopyrightText` lines to Markdown and Python headers; removed the non-standard `spdxLicense` key from `tests/activation/cases.json`; mapped `REUSE.toml` and `.gitignore` to Apache-2.0 in `LICENSE`. `reuse lint` (REUSE 6.3.0) reports zero problems.
- **Licensing adopted (owner-approved split license):** Apache-2.0 for software and executable tooling (`tools/`, `tests/**/*.py`, `tests/activation/cases.json`); CC BY 4.0 for Skills and documentation (`.agents/skills/`, docs, README, catalog, written behavioral scenarios and reports). Official texts added as `LICENSES/Apache-2.0.txt` and `LICENSES/CC-BY-4.0.txt`; `LICENSE` now gives the scope mapping, attribution example, and third-party rules; README, CONTRIBUTING, SECURITY, and architecture docs updated; SPDX identifiers added to source files.
- Compatibility correction: Cline and Continue changed from Native/Unknown to `Adapter Required` (neither reads `.agents/skills/` per official docs/source).
- `docs/PLATFORM-COMPATIBILITY.md`: re-verified 13 platforms against current official documentation; distinguished native discovery, adapter export, and manual upload; ChatGPT upload details updated.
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
- Documentation fixes: scanner scope in `docs/SECURITY-POLICY.md`, full check lists in `CONTRIBUTING.md` and `docs/CONTRIBUTION-GUIDELINES.md`, ChatGPT export guidance in `docs/PLATFORM-COMPATIBILITY.md`, `--force` and package behavior in `README.md`, and external-link count and list in `tests/security/manual-audit.md`.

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
