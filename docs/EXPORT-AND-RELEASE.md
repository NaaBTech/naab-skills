<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Export, Packaging, Versioning, and Release

This document describes how NaaB Skills handles safe exports, single-source versioning, release packaging, and CI/CD quality gates.

## Authoritative Version Source

The root file `VERSION` is the single authoritative version string (SemVer).

- `tools/naab-skills.py` and `tools/naab_eval` read `VERSION` dynamically at runtime.
- `tools/build_release.py` labels every bundle, per-skill ZIP, and `manifest.json` from `VERSION`.
- `tests/validation/check_version.py` enforces consistency across `VERSION`, tooling, `README.md`, `CATALOG.md`, `docs/PLATFORM-COMPATIBILITY.md`, and the current offline baseline metadata.

## Safe Export Behavior (`tools/naab-skills.py export`)

Copy-mode exports execute three phases:

1. **Full preflight validation (`_preflight_export`):** before modifying any file or creating any staging directory, the tool validates every selected Skill, checks symlink/junction safety on target and destinations, verifies target does not overlap `.agents/skills/`, checks nearest existing parent writability, and detects all existing differing destinations (including file-vs-directory conflicts). If any check fails, the entire export aborts with **zero destination changes**.
2. **Staging and verification:** skills that need writing are copied into a temporary staging directory under `target_root` (`.naab-stage-*`, same filesystem so swaps stay on-device). Every staged tree is hash-verified byte-for-byte against its canonical source before swapping begins.
3. **Swap with rollback:** each destination is swapped via `os.replace()`. When `--force` replaces an existing directory or file, the old target is moved into a backup slot inside the staging directory first. If any swap fails, every completed swap in the batch is rolled back, new destinations are removed, backups are restored, and temporary directories are cleaned up in `finally`. If a rollback itself fails, the backup directory is **preserved** (never deleted) and its exact path is printed for manual recovery.

Unrelated sibling folders and files in `target_root` are never deleted or modified.

`tools/naab-skills.py install` uses the same safe copy path with the default target `~/.agents/skills/` (override with `--target`). It refuses targets that overlap the canonical `.agents/skills/` root. Use `tools/naab-skills.py doctor` to check canonical health and detect missing copies, byte drift, regular-file collisions (`ERROR`), or symlink/junction targets (`DRIFT`) across local install and export directories.

> **Platform atomicity caveat:** Multi-directory export cannot be single-syscall atomic on Linux, macOS, or Windows. Per-directory `os.replace()` on the same filesystem plus backup-and-rollback minimizes partial-state risk; on Windows, antivirus or open file handles can still cause a swap failure, in which case rollback restores prior destinations.

## Packaging and Release Artifacts (`tools/build_release.py`)

Build and verify all release packages with SHA-256 checksums:

```bash
# Dry-run check in a temporary directory (used in CI)
python tools/build_release.py --check-only

# Produce artifacts under dist/release/
python tools/build_release.py --output dist/release
```

Generated artifacts (13 deterministic ZIPs with fixed timestamp and permissions, verified entry-by-entry against canonical files, plus `manifest.json` and `SHA256SUMS.txt`):

- `skills/<skill>-<version>.zip` — per-skill upload ZIPs (root = Skill folder name).
- `naab-skills-canonical-<version>.zip` — full `.agents/skills/` bundle.
- `naab-skills-<platform>-<version>.zip` — adapter bundles for `Adapter Required` platforms (`claude-code`, `cline`, `continue`).
- `manifest.json` — version, git commit SHA, artifact sizes, and SHA-256 hashes.
- `SHA256SUMS.txt` — standard checksum file verifiable with `sha256sum --check --strict SHA256SUMS.txt`.

## CI/CD Workflows

| Workflow | Trigger | Purpose |
| --- | --- | --- |
| `.github/workflows/validate.yml` | `push` (`main`), `pull_request` | Compile check, Skill/version/REUSE/tool/reference/link/activation/behavior/security/compatibility checks, eval unit tests, dataset validation, routing suite, offline baseline regression check, release-packaging dry run (`ubuntu-24.04` 3.9, `ubuntu-latest` 3.10/3.11/3.12/3.13/3.14, `macos-15-intel` 3.14, `windows-latest` 3.9/3.13/3.14), a separate job that installs hash-pinned `reuse[charset-normalizer]==6.3.0` from `.github/requirements-ci.txt` and runs `reuse lint`, plus reusable `gitleaks` and `actionlint` from `NaaBTech/.github`. |
| GitHub CodeQL (Default Setup) | `push` (`main`), `pull_request`, weekly schedule | CodeQL static analysis (`actions`, `python`) is active and passing via GitHub Default Setup (verified via GitHub API on 2026-12-29; no custom `.github/workflows/codeql.yml` is committed, to avoid conflicting with Default Setup). |
| `.github/workflows/live-eval.yml` | `workflow_dispatch` only | Optional live-model evaluation using repository secrets/variables (`NAAB_EVAL_API_BASE`, `NAAB_EVAL_API_KEY`) with a `provider` choice (`openai-compatible`, `anthropic`, `gemini`) and an optional `category` filter for small smoke runs. Uploads redacted report artifacts. Never blocks PRs. |
| `.github/workflows/release.yml` | `workflow_dispatch`, tag `v*` | Runs full offline validation + regression baseline check, builds release packages and `SHA256SUMS.txt`, verifies checksums, and uploads artifacts. Does **not** auto-publish releases. |
| `.github/dependabot.yml` | Weekly | Updates pinned `github-actions` dependencies and hash-pinned `pip` CI dependencies (`.github/requirements-ci.txt`) with 7-day cooldown. |

## Verifying a Release

1. Download every artifact from the same release or workflow run.
2. Verify the manifest checksums with `sha256sum -c SHA256SUMS.txt` on Linux or macOS. On Windows, compare each file with `certutil -hashfile <file> SHA256`.
3. Confirm that `manifest.json` lists the same files and versions as the downloaded set.

`SHA256SUMS.txt` detects changed or incomplete downloads. It does not prove who built the files. External signing (for example Sigstore or SLSA provenance) is not implemented; add it before publishing releases that need publisher identity checks.

## SPDX and REUSE Verification

- `tests/validation/check_reuse.py` provides a zero-dependency SPDX/REUSE metadata verifier that runs in CI on every platform.
- Official `reuse lint` (REUSE 6.3.0) is the authoritative check and runs in the `reuse` job of `validate.yml`. Install it locally with `pip install "reuse[charset-normalizer]==6.3.0"`.

## Distribution Channels

For publishing and indexing instructions covering `skills.sh`, Claude Code plugin marketplace (`.claude-plugin/marketplace.json`), `clawhub.ai`, `gh skill`, and third-party directories, see [DISTRIBUTION.md](DISTRIBUTION.md).
