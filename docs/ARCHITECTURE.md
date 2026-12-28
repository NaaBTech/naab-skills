<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# NaaB Skills Architecture

## Goals

1. One canonical source for every Skill.
2. Broad compatibility through the Agent Skills open standard.
3. Progressive disclosure: small metadata, focused main instructions, on-demand references.
4. Simple tooling with no external dependencies.
5. Stable extension: new Skills fit the same structure without changing the core.

## Repository Layout

```text
<project root>/
├── .agents/
│   └── skills/                       Canonical source (only place Skills are edited)
│       └── naab-<domain>/
│           ├── SKILL.md              Required: frontmatter + instructions
│           └── references/           Optional: focused Markdown references
├── .claude-plugin/marketplace.json  Claude Code plugin marketplace manifest (references canonical Skills)
├── docs/                             Project standards and policies
├── .github/                          CI workflows and Dependabot config
├── tests/
│   ├── validation/                   Structural, version, REUSE, tool, reference, and link checks
│   ├── activation/                   Positive/negative activation cases and checker
│   ├── behavior/                     Behavioral scenarios, structure checker, and results
│   ├── eval/                         Evaluation datasets, routing suite, regression policy, baselines, unit tests
│   ├── security/                     Static security scan and manual audit
│   └── compatibility/                Export integrity and compatibility checks
├── tools/
│   ├── naab-skills.py                List, validate, safe export, package, install, doctor
│   ├── naab-eval.py                  Evaluation, routing, and benchmarking CLI
│   ├── naab_eval/                    Modular evaluation engine (models, loader, router, providers, metrics, benchmark, reporting, runner)
│   └── build_release.py              Deterministic release bundles and SHA-256 checksums
├── VERSION                           Single authoritative SemVer version source
├── README.md
├── CATALOG.md
├── CONTRIBUTING.md
├── CHANGELOG.md
├── SECURITY.md
├── LICENSE                           License scope mapping
├── LICENSES/                         Official license texts (Apache-2.0, CC BY 4.0)
├── REUSE.toml                        Machine-readable copyright and license metadata
├── .gitattributes                    LF line-ending normalization
├── .editorconfig                     Editor formatting defaults
└── .gitignore
```

## Single Source of Truth

- All Skill content lives in `.agents/skills/`.
- Platform directories (`.claude/skills/`, `.gemini/skills/`, `.github/skills/`, `.cursor/skills/`, `.devin/skills/`, `.opencode/skills/`, `.cline/skills/`, `.roo/skills/`, `.continue/skills/`) are generated copies. They are git-ignored and never edited by hand.
- Export copies files byte for byte. Canonical content is never rewritten during export.
- Each Skill directory contains exactly one `SKILL.md`. References use the `.md` extension without the `SKILL.md` name, so no reference becomes a discoverable Skill.

## Why `.agents/skills/`

The `.agents/skills/` convention is the cross-tool interoperability path used by Codex CLI, Antigravity, Gemini CLI, GitHub Copilot, Cursor, Windsurf, OpenCode, Roo Code, and Freebuff Desktop. Platforms that use a different path (Claude Code, Cline, Continue) receive exported copies.

See [PLATFORM-COMPATIBILITY.md](PLATFORM-COMPATIBILITY.md) for evidence and official links.

## Skill Anatomy

- **`SKILL.md`** — YAML frontmatter with only `name` and `description`, followed by a Markdown body with a fixed set of sections. Must be self-contained.
- **`references/`** — deeper material for specific subtopics. Each reference is linked from `SKILL.md` with a note that says when to read it.
- No `scripts/` directory in canonical Skills in v0.2.1: the Skills are guidance-only and do not need executable code. If a future Skill needs a script, it must be reviewed and justified under the security policy.

## Frontmatter

Only common fields are allowed:

```yaml
---
name: naab-example
description: >-
  ...
---
```

Platform-specific metadata (for example Cursor `paths` or OpenAI `agents/openai.yaml`) is intentionally left out of canonical files. If a platform later needs extra metadata, an adapter should generate it during export instead of adding it to the source.

## Distribution Tool

`tools/naab-skills.py` is one file, standard library only, cross-platform.

| Command | Purpose |
|---|---|
| `list` | Show Skill names, body size, reference count |
| `validate` | Check frontmatter, names, descriptions, sections, links, size limits, duplicates |
| `export --platform <p>` | Copy Skills to a platform directory or build ZIP packages for `claude-ai` |
| `install [--target <dir>]` | Install Skills to the user-level `~/.agents/skills/` (or a chosen target) |
| `doctor [--target <dir>]` | Report canonical health and drift/missing state of install/export copies |
| `package --skill <name>` | Build one ZIP with the Skill folder as ZIP root |

Safety behavior during export (full details in [EXPORT-AND-RELEASE.md](EXPORT-AND-RELEASE.md)):

- Canonical Skills are validated first, and `_preflight_export()` verifies all sources, destinations, symlink/junction safety, overlaps, and conflicts before modifying anything.
- Existing identical files are left unchanged and reported as unchanged.
- Existing differing copy-export files (including extra files, empty directories, or symlinks inside the destination) abort preflight unless `--force` is given.
- Replacements are staged and hash-verified in a temporary directory under `target_root`, then swapped via `os.replace()` with backup and automatic rollback on failure. Unrelated sibling files are never deleted.
- ZIP package builds write reproducibly (fixed metadata) and atomically via a temporary file, refuse symlink/junction or overlapping output paths, and preserve the file structure under the Skill folder.

Evaluation, routing, and benchmarking architecture are documented in [EVALUATION.md](EVALUATION.md), [SKILL-ROUTING.md](SKILL-ROUTING.md), and [BENCHMARKING.md](BENCHMARKING.md).

The baseline architecture listed `tools/validate/` and `tools/export/` as separate directories. One CLI file was chosen instead because it removes duplication and keeps the dependency-free tool easy to audit. This is the documented deviation from the baseline.

## Extension Points

Add a new domain Skill:

1. Create `.agents/skills/naab-<domain>/SKILL.md` and references.
2. Add activation cases and catalog entries.
3. Run the automated tests.

Add a new platform:

1. Verify the discovery path in official vendor documentation.
2. Add an entry to `PLATFORMS` in `tools/naab-skills.py`.
3. Add a row to `docs/PLATFORM-COMPATIBILITY.md` with an allowed status.
4. Re-run compatibility checks.

## Explicit Non-Goals

No self-hosted marketplace, web app, desktop app, database, hosted service, package manager, or per-vendor Skill forks. Listing the canonical Skills in external directories/marketplaces (see [DISTRIBUTION.md](DISTRIBUTION.md)) is distribution metadata only, not a product surface.
