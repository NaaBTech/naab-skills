<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Manual Security Audit

Date: 2026-12-20. Auditor: the authoring coding agent, in the same session that wrote the project (self-review; see limitations).

Re-audit notes (2026-12-23 and 2026-12-28): scope, file counts, external-URL count, and the tool inventory below were refreshed against the current tree. The original findings, severities, and statuses are retained unchanged as the dated record; this note does not claim a fresh line-by-line re-read of every file.

## Scope

- All 9 canonical `SKILL.md` files under `.agents/skills/`.
- All 39 reference files under `.agents/skills/*/references/`.
- `tools/naab-skills.py` (validation, export, packaging).
- `tools/naab-eval.py` and `tools/naab_eval/` (offline evaluation, routing, benchmarking; opt-in live-model provider).
- `tools/build_release.py` (release ZIP bundles, manifest, checksums).
- Test scripts under `tests/`.
- Project docs, installation instructions, external links, distribution workflow, and the license status.

## Method

1. Read the tool source line by line and check all file operations, path handling, and subprocess/network use.
2. Read every Skill and reference for instruction safety, conflicting guidance, secrets, dangerous commands, and external links. Spot-read every reference file; automated checks covered all 39 files.
3. Ran `tests/security/run_security_checks.py` (118 files at the 2026-12-23 refresh; 127 files after adding quick-start docs, the runtime checklist, the independent-review template, `docs/DISTRIBUTION.md`, `.claude-plugin/marketplace.json`, `.github/requirements-ci.txt`, and the v0.2.1 offline baseline; 135 files after the 2026-12-28 org consistency pass added the README preview/badges and brand logos — CodeQL Default Setup (`python`, `actions`) is verified active and passing on GitHub without a duplicate `codeql.yml` as of 2026-12-29 (previous Alert #1 `py/overly-large-range` is `fixed`; 0 open Dependabot or secret-scanning alerts): Skills, `tools/`, `docs/`, `tests/`, `.github/`, root docs, `LICENSES/`) and `tests/validation/check_links.py`. The `doctor` command only reads local folders and prints status text; it adds no network, write, or delete behavior beyond `validate_all` and directory listing.
4. Listed all 37 unique external URLs in root docs, `docs/*.md`, `CHANGELOG.md`, and `LICENSE` (count refreshed 2026-12-28). They point to official specifications, vendor documentation, official repositories (including the NaaBTech organization community files), `semver.org`, the project's release/compare URLs, the project's social links (LinkedIn, X, Telegram, Instagram), its `skills.sh` listing, or the CC BY 4.0 license link in `LICENSE`. No links were found in canonical Skill content.
5. Checked that no Skill directory contains scripts, executables, or symlinks: 0 non-Markdown files, 0 symlinks.
6. Checked the export workflow for overwrite protection, path validation, and canonical-content preservation.
7. Checked copyright and licensing status.

## Findings

| ID | Severity | Area | Issue | Status |
|---|---|---|---|---|
| MA-01 | Medium | Validator / export safety | Canonical Skill folders could contain symbolic links, which `export` would follow and copy (could carry files from outside the Skill folder). | **Fixed.** `validate_all` now rejects symlinks in Skill directories. Repository contains 0 symlinks. |
| MA-02 | Medium | Compatibility docs | Cline and Continue were classified as Native/Unknown even though they do not read `.agents/skills/` (Cline official docs: `.cline/skills`, `.clinerules/skills`, `.claude/skills`; Continue source: `.continue/skills`, `.claude/skills`, `$CONTINUE_HOME/skills`). This could mislead users about installation. | **Fixed.** Both now require export (`Adapter Required`) in tool and docs. |
| MA-03 | Medium | Skill content | `naab-data-automation` lacked an explicit safety procedure for suspected data corruption. | **Fixed.** Added a workflow section: stop writes, preserve evidence, scope with read-only queries, restore or review repair on a copy, verify. |
| MA-04 | Info | Automated scanner scope | Scanner covered Skills and tooling only; docs were not scanned. | **Fixed.** Scanner now covers `docs/` and root docs, plus an allow-list for documentation link hosts. |
| MA-05 | Info | Policy docs | `docs/QUALITY-ASSURANCE.md`, `docs/SECURITY-POLICY.md`, and `SECURITY.md` contain the literal phrase for prompt-injection patterns and "exfiltration" while describing what to forbid. | **Reviewed, not a vulnerability.** Scanner applies prompt-injection patterns to instruction content (Skills/tools) only; these are descriptive policy text. |
| MA-06 | Info | Export safety (resolved earlier) | Tool source contained `http://` scheme strings and triggered the URL scan. | **Fixed in v0.1.0.** Replaced with scheme prefixes (`http:`, `https:`, `mailto:`, later extended with `ftp:`, `file:`). |
| MA-07 | Info | File placement (resolved earlier) | `ai-agent-security.md` was briefly in the wrong Skill folder during v0.1.0 creation. | **Fixed in v0.1.0.** Moved to `naab-security/references/` and validated. |
| MA-08 | High (process) | Licensing | No license is selected. Until one is chosen, third parties have no granted right to copy, modify, or redistribute the project. | **Resolved.** Owner approved a split license: Apache-2.0 for software and executable tooling, CC BY 4.0 for Skills and documentation. Full texts are in `LICENSES/`; scope mapping is in `LICENSE`. |
| MA-09 | Info | Compatibility claims | Compatibility is documentation-based; Phase 2 could not run agent runtimes. | **Partially resolved and documented.** `runtime-results.md` records partial runtime evidence for Freebuff Desktop (discovery, explicit `SKILL.md` loading, reference path), OpenCode (session-catalog discovery, workspace CLI checks), Google Antigravity (native discovery within context budget, explicit `SKILL.md`/reference reads), all 2026-12-27, and a Muse manual session on 2026-12-28 (manual catalog, description-based selection, negative prompt, reference reading, installed copy; no native discovery); other checks remain Not Tested / Blocked and no platform is claimed as fully Tested. |
| MA-10 | Info | Time-sensitive content | Security and platform guidance references named standards and limits without pinning every version. | **Accepted with review cadence.** Docs require official-source checks when updating; platform matrix has a research date (2026-12-20). |
| MA-11 | Low | Validator / export hardening | Validator did not reject unexpected files or directories in a Skill, symlinked skill directories, names without the `naab-` prefix, or out-of-order required sections; copy export could follow a symlinked destination; compatibility checks did not validate every matrix status label or full ZIP contents. | **Fixed.** Validator enforces strict canonical layout, prefix, section order, and rejects symlinks and unexpected entries; copy export refuses symlinked destinations; compatibility checks validate all statuses and every ZIP entry. |

No critical findings remain open. MA-08 and MA-09 are project-process items, not code vulnerabilities.

## Manual Content Review Notes

### Skills and references

- No real secrets, tokens, or private data occur anywhere. Examples use placeholders such as `<YOUR_TOKEN>`.
- No Skill contains a shell command that deletes data or disables protection. Guidance covers inspection, backups, transactions, and authorization before destructive steps.
- Security guidance is defensive only. The security Skill requires ownership or explicit authorization and refuses intrusion, credential theft, and evasion.
- No Skill instructs an agent to hide actions, skip approval, widen permissions, or contact external services. AI agent guidance explicitly requires untrusted content to be treated as data and sensitive tool calls to require confirmation.
- No Skill contains external URLs. References cite standards and tools by name; the Security Policy requires verification against current official sources.
- No reference contains unrelated instructions or executable scripts. All references are Markdown; cross-links resolve locally.
- Reference guidance is consistent with parent Skills; no contradictory recommendations found in the spot-read sample or structural checks.

### Tool: `tools/naab-skills.py`

- Imports: `argparse`, `contextlib`, `hashlib`, `io`, `os`, `re`, `shutil`, `sys`, `tempfile`, `zipfile`, `pathlib`. No network libraries, no subprocess, no `eval`/`exec`.
- The wider tooling added after the original audit was included in the 2026-12-23 scope refresh: `tools/naab-eval.py` with `tools/naab_eval/` (offline evaluation and routing; the live-model provider in `providers.py` is opt-in, environment-configured, and is the only network code, via `urllib.request`) and `tools/build_release.py` (release packaging). The only subprocess use in either is a fixed `git rev-parse` call to record the commit id, with a timeout and no shell.
- Validation runs before every export and package. Export copies byte for byte and never edits canonical files.
- Existing differing destination files cause an error unless `--force` is supplied. Identical files are left unchanged.
- Link checking in validation rejects relative links that escape the Skill folder.
- Validation enforces the canonical layout, `naab-` prefix, required section order, reference names, and rejects symlinks and hidden/unexpected entries.
- Copy export refuses a symlinked/junction destination or any target overlapping `.agents/skills/`. `--force` deletion uses `shutil.rmtree`/`unlink` only on the destination Skill folder chosen by the user; this is the documented overwrite behavior.
- Packaging builds reproducible ZIPs atomically via a temporary file and `os.replace()`, refuses symlink/overlapping output paths, and keeps the Skill folder as ZIP root.
- No hidden characters or undocumented behavior found.

### Tests

- Test scripts read files and create temporary directories only. No destructive commands, no network access.
- `tests/activation/cases.json` and scenario files contain benign prompts only.

### Installation instructions and distribution

- Installation steps copy or export Skill folders; no download-and-execute (pipe-to-shell) commands.
- Exports are git-ignored and never hand-edited.
- Claude.ai ZIP flow requires one Skill folder per ZIP and no secrets in content.
- Marketplace/directory publishing is documented in `docs/DISTRIBUTION.md`; the Claude Code plugin manifest (`.claude-plugin/marketplace.json`) references the canonical Skill folders and is covered by the version, REUSE, and security checks. No publishing step runs from this repository's tooling.

### External links reviewed

37 unique URLs across root docs, `docs/*.md`, `CHANGELOG.md`, and `LICENSE` (count refreshed 2026-12-28). They are official specification or vendor documentation pages, official repositories (`github.com/continuedev/continue` and the NaaBTech organization community files), `semver.org`, the project's own release/compare URLs, its social links (LinkedIn, X, Telegram, Instagram), its `skills.sh` listing, and the CC BY 4.0 license link in `LICENSE`. No tracking or redirect links found. Link availability was checked by fetching the primary documentation pages during research on 2026-12-20; URLs were not re-fetched individually at the 2026-12-23 or 2026-12-28 refreshes.

### Copyright and licensing

- All Skill, reference, documentation, and test text was written for this project. No third-party Skill content was copied. External repositories were reviewed only for patterns and as discovery sources.
- A split license is applied: Apache-2.0 for software and executable tooling (`tools/`, `tests/**/*.py`, `tests/activation/cases.json`, `tests/eval/**`, `VERSION`, `REUSE.toml`, `.github/`, `.claude-plugin/marketplace.json`, and root config files), CC BY 4.0 for Skills and documentation (`.agents/skills/`, docs, README, catalog, written scenarios and reports). `LICENSE` maps every component to a license, `README.md`, `CONTRIBUTING.md`, and `SECURITY.md` document the policy, and SPDX copyright and license headers are in Markdown and Python files; `REUSE.toml` covers canonical Skill files, `tests/activation/cases.json`, `tests/eval/**`, `VERSION`, and `.claude-plugin/marketplace.json`, which cannot contain comment headers. Third-party material keeps its own license; none is currently included.

## Limitations of the Automated Checks

- Regular-expression scans cannot detect paraphrased, obfuscated, encoded, or semantically disguised prompt injection.
- Scans cannot judge whether advice is technically correct, current, or safe for a specific system; manual review and source verification are required.
- The URL allow-list checks host names, not page content, redirects, or availability.
- Markdown and link checks confirm path resolution, not that documentation is accurate.
- No Skill or tool code was executed in a sandbox against hostile inputs (for example malformed YAML, zip bombs, or crafted skill folders). `validate` rejects non-kebab names and symlinks, but adversarial fuzzing was not performed.
- This audit was performed by the same model that wrote the project. Independent review is still recommended.
