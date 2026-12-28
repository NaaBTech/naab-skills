<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Quick Start

This short guide shows how to start using NaaB Skills on each platform. For full discovery rules and verification status, see [PLATFORM-COMPATIBILITY.md](PLATFORM-COMPATIBILITY.md).

Persian version: [QUICKSTART.fa.md](QUICKSTART.fa.md).

## 0. Check the repository (optional)

You need Python 3.9 or newer. No external packages are required.

```bash
python tools/naab-skills.py validate
python tools/naab-skills.py doctor
```

`validate` checks the canonical Skills in `.agents/skills/`. `doctor` shows which local install or export folders exist, whether they contain all nine Skills, and whether any present copy differs from the canonical source (drift exits 1; refresh with `--force`).

## 1. Platforms that read `.agents/skills/` directly

These platforms need no copy: OpenAI Codex CLI, Google Antigravity, Gemini CLI, GitHub Copilot, Cursor, Windsurf, OpenCode, Roo Code, and Freebuff Desktop. Keep the `.agents/skills/` folder in your repository and start the agent from that repository.

Start with a clear prompt:

- "Review this login handler for SQL injection and weak password hashing."
- "Write a README with install steps and a troubleshooting section."
- "Build a project plan with milestones, risks, and a weekly status report."

The router is English-first with extra Persian, Turkish, Spanish, Arabic, and Chinese signals. If a prompt does not route correctly, name the Skill in the prompt (for example, "Use naab-security to review this API").

## 2. Install for all projects on your machine

This serves platforms that read `~/.agents/skills/`; Antigravity's global path is `~/.gemini/config/skills/` (copy there instead) and Freebuff has no documented global `~/.agents/skills/` discovery.

```bash
python tools/naab-skills.py install
```

This copies the Skills to `~/.agents/skills/` with preflight, staging, and rollback safety. Use `--target <dir>` for another folder and `--force` to replace differing copies. If `~/.agents` is a symlink (common in dotfiles setups), `install` refuses by design; pass the real directory with `--target` instead.

Run `python tools/naab-skills.py doctor` to confirm that the folder contains all nine Skills; it exits 1 when a copy has drifted, is incomplete, or cannot be checked.

## 3. Export for platforms that need another folder

| Platform | Command |
|---|---|
| Claude Code | `python tools/naab-skills.py export --platform claude-code` |
| Cline | `python tools/naab-skills.py export --platform cline` |
| Continue | `python tools/naab-skills.py export --platform continue` |
| Claude.ai / Claude Desktop | `python tools/naab-skills.py export --platform claude-ai` |

`claude-ai` builds one ZIP per Skill. Upload one ZIP per Skill in Claude.ai or Claude Desktop (ZIP only there). For ChatGPT, use `python tools/naab-skills.py package --skill <name>`; a single `SKILL.md` upload is supported by Freebuff and ChatGPT, and each Skill file works alone for basic tasks. See [EXPORT-AND-RELEASE.md](EXPORT-AND-RELEASE.md) for safety details.

## 4. Check quality locally (contributors)

```bash
python tests/validation/run_validation.py
python tools/naab-eval.py run --mode offline --baseline tests/eval/baselines/offline-v0.2.1.json --fail-on-regression
python tools/build_release.py --check-only
```

See [../CONTRIBUTING.md](../CONTRIBUTING.md), [EVALUATION.md](EVALUATION.md), and [SKILL-ROUTING.md](SKILL-ROUTING.md).

## Current Limits

- Runtime checks exist only for Freebuff Desktop, OpenCode, Google Antigravity, and a Muse manual session (all partial; Muse does not natively discover repository Skills). See [tests/compatibility/runtime-results.md](../tests/compatibility/runtime-results.md) and [tests/compatibility/runtime-checklist.md](../tests/compatibility/runtime-checklist.md).
- Manual upload was not tested in this repository.
- The router uses keyword signals. Novel paraphrases or languages without signals can route incorrectly; name the Skill when routing matters.
