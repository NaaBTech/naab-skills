<!-- SPDX-FileCopyrightText: 2026 NaaB Skills contributors -->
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

> **Platform atomicity caveat:** Multi-directory export cannot be single-syscall atomic on Linux, macOS, or Windows. Per-directory `os.replace()` on the same filesystem plus backup-and-rollback minimizes partial-state risk; on Windows, antivirus or open file handles can still cause a swap failure, in which case rollback restores prior destinations.

## Packaging and Release Artifacts (`tools/build_release.py`)

Build and verify all release packages with SHA-256 checksums:

```bash
# Dry-run check in a temporary directory (used in CI)
python tools/build_release.py --check-only

# Produce artifacts under dist/release/
python tools/build_release.py --output dist/release
```

Generated artifacts (all deterministic ZIPs with fixed timestamp and permissions, verified entry-by-entry against canonical files):

- `skills/<skill>-<version>.zip` — per-skill upload ZIPs (root = Skill folder name).
- `naab-skills-canonical-<version>.zip` — full `.agents/skills/` bundle.
- `naab-skills-<platform>-<version>.zip` — adapter bundles for `Adapter Required` platforms (`claude-code`, `cline`, `continue`).
- `manifest.json` — version, git commit SHA, artifact sizes, and SHA-256 hashes.
- `SHA256SUMS.txt` — standard checksum file verifiable with `sha256sum --check --strict SHA256SUMS.txt`.

## CI/CD Workflows

| Workflow | Trigger | Purpose |
| --- | --- | --- |
| `.github/workflows/validate.yml` | `push` (`main`), `pull_request` | Compile check, Skill/version/REUSE/tool/reference/link/activation/behavior/security/compatibility checks, eval unit tests, dataset validation, routing suite, offline baseline regression check, release-packaging dry run (`ubuntu-24.04` 3.9, `ubuntu-latest` 3.10/3.11/3.12/3.13, `macos-latest` 3.13, `windows-latest` 3.9 & 3.13), plus reusable `gitleaks` and `actionlint` from `NaaBTech/.github`. |
| `.github/workflows/live-eval.yml` | `workflow_dispatch` only | Optional live-model evaluation using repository secrets/variables (`NAAB_EVAL_API_BASE`, `NAAB_EVAL_API_KEY`). Uploads redacted report artifacts. Never blocks PRs. |
| `.github/workflows/release.yml` | `workflow_dispatch`, tag `v*` | Runs full offline validation + regression baseline check, builds release packages and `SHA256SUMS.txt`, verifies checksums, and uploads artifacts. Does **not** auto-publish releases. |
| `.github/dependabot.yml` | Weekly | Updates pinned `github-actions` dependencies with 7-day cooldown. |

## SPDX and REUSE Verification

- `tests/validation/check_reuse.py` provides a zero-dependency SPDX/REUSE metadata verifier that runs in CI on every platform.
- Official `reuse lint` remains the authoritative optional check when installed locally.
