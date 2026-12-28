<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Contribution Guidelines

This document gives the detailed review standard for NaaB Skills contributions. The short process is in [CONTRIBUTING.md](../CONTRIBUTING.md).

## Principles

1. Quality over quantity. One strong Skill is better than five thin ones.
2. One Skill per broad domain. Add references instead of new narrow Skills.
3. Keep one canonical source in `.agents/skills/`.
4. Change only what the contribution needs.
5. Keep content evidence-based and current.

## Content Review Standard

Reviewers check:

- **Accuracy:** claims match current official specifications and documentation. Time-sensitive facts are dated.
- **Specificity:** workflow, decision rules, and verification steps are concrete. No motivational filler.
- **Self-containment:** `SKILL.md` works without references.
- **Progressive disclosure:** detail lives in focused references, each linked with a "read when" note.
- **Neutrality:** no assumption of one language, OS, vendor, or agent platform.
- **Security:** trust boundaries, secrets, safe execution, and authorization are covered.
- **Activation:** description is clear, has keywords, and has test cases.

## Citation of Sources

- Use official specifications and vendor documentation first.
- Record the source and review date for compatibility or standards claims.
- Do not copy third-party Skill content without checking its license.
- Do not put external URLs in Skill files; put source links in project docs.

## Review Checklist

- [ ] `python -m compileall -q tools tests` passes.
- [ ] `python tools/naab-skills.py validate` passes.
- [ ] `python tools/naab-skills.py list` passes.
- [ ] `python tests/validation/run_validation.py` passes.
- [ ] `python tests/validation/check_version.py` passes.
- [ ] `python tests/validation/check_reuse.py` passes.
- [ ] `python tests/validation/check_tool.py` passes.
- [ ] `python tests/validation/check_references.py` passes.
- [ ] `python tests/validation/check_links.py` passes.
- [ ] `python tests/activation/check_activation.py` passes.
- [ ] `python tests/behavior/check_behavior_cases.py` passes.
- [ ] `python tests/security/run_security_checks.py` passes.
- [ ] `python tests/compatibility/check_compatibility.py` passes.
- [ ] `python tests/eval/test_eval_engine.py` passes.
- [ ] `python tools/naab-eval.py validate-dataset` passes.
- [ ] `python tools/naab-eval.py route` passes.
- [ ] `python tools/naab-eval.py run --mode offline --baseline tests/eval/baselines/offline-v0.2.1.json --fail-on-regression` passes.
- [ ] `python tools/build_release.py --check-only` passes.
- [ ] SPDX headers and `REUSE.toml` are current; `reuse lint` passes (run by the CI `reuse` job).
- [ ] `CATALOG.md` and `CHANGELOG.md` are updated.
- [ ] New references are linked from `SKILL.md`.
- [ ] New activation cases exist.
- [ ] No secrets, hidden characters, or external URLs in Skills.

## Commit and Pull Request Style

- One topic per pull request.
- Describe what changed and why.
- Mention which checks were run.
- Do not include generated platform exports; they are git-ignored.
