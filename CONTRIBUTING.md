<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Contributing to NaaB Skills

Thank you for improving NaaB Skills. Follow these rules so the library stays consistent, safe, and portable.

## Before You Start

1. Read [docs/AUTHORING-STANDARD.md](docs/AUTHORING-STANDARD.md) and [docs/SECURITY-POLICY.md](docs/SECURITY-POLICY.md).
2. Follow organization defaults from [`NaaBTech/.github`](https://github.com/NaaBTech/.github/blob/main/CONTRIBUTING.md) for branch naming, Conventional Commits, [Code of Conduct](https://github.com/NaaBTech/.github/blob/main/CODE_OF_CONDUCT.md), and [Support](https://github.com/NaaBTech/.github/blob/main/SUPPORT.md) where this file is silent.
3. Check existing Skills in `.agents/skills/` and open issues before adding a new Skill.
4. Keep the library **one Skill per broad domain**. Add depth as a reference inside the existing Skill unless the topic is a new major domain.

## Change Workflow

1. Edit files under `.agents/skills/<skill>/`. This is the only place where Skill content lives.
2. Do not add platform-specific frontmatter, platform folders, or copies of Skills.
3. If you add or rename a reference, link it from `SKILL.md` with a note on when to read it.
4. Add activation cases to `tests/activation/cases.json` for new Skills and changed descriptions.
5. Update `CATALOG.md` and `CHANGELOG.md`.
6. Run all checks:

```bash
python -m compileall -q tools tests
python tools/naab-skills.py validate
python tools/naab-skills.py list
python tests/validation/run_validation.py
python tests/validation/check_version.py
python tests/validation/check_reuse.py
python tests/validation/check_tool.py
python tests/validation/check_references.py
python tests/validation/check_links.py
python tests/activation/check_activation.py
python tests/behavior/check_behavior_cases.py
python tests/security/run_security_checks.py
python tests/compatibility/check_compatibility.py
python tests/eval/test_eval_engine.py
python tools/naab-eval.py validate-dataset
python tools/naab-eval.py route
python tools/naab-eval.py run --mode offline --baseline tests/eval/baselines/offline-v0.2.1.json --fail-on-regression
python tools/build_release.py --check-only
```

## Review Requirements

A change is accepted when:

- Automated checks pass.
- The `SKILL.md` is self-contained and follows the standard section structure.
- The description states both capability and activation conditions.
- No secrets, real customer data, external URLs, dangerous commands, or hidden instructions are present.
- Any script or command is justified, minimal, and uses standard tools.
- Security guidance applies defensive, authorized use only.
- Facts that change over time are checked against current official sources.

## Adding a New Domain Skill

1. Choose a lowercase kebab-case name with the `naab-` prefix.
2. Create `.agents/skills/<name>/SKILL.md` and `.agents/skills/<name>/references/*.md`.
3. Keep the body under 24,000 bytes and 500 lines.
4. Add the Skill to `CATALOG.md`, `README.md` (catalog table), `tests/activation/cases.json`, and `tests/behavior/scenarios/<name>.md`.
5. Update `EXPECTED_SKILLS` in both `tests/validation/run_validation.py` and `tests/behavior/check_behavior_cases.py`.
6. Update `docs/PLATFORM-COMPATIBILITY.md` only if platform behavior changed.

## Reporting Problems

- Bugs and content errors: open an issue with the Skill name, section, and expected behavior.
- Security problems: follow [SECURITY.md](SECURITY.md).
- Do not include credentials, private data, or unredacted logs in issues.

## License

NaaB Skills uses a split license. The full scope mapping is in [LICENSE](LICENSE).

- Content under `.agents/skills/` and project documentation (including this file, `README.md`, `CATALOG.md`, `docs/`, and written test scenarios) is licensed under [CC BY 4.0](LICENSES/CC-BY-4.0.txt).
- Software and executable test code under `tools/` and `tests/**/*.py` (including executable test data, `.github/` automation, and repository tooling configuration `REUSE.toml`, `.gitignore`, `.gitattributes`, and `.editorconfig`) is licensed under [Apache-2.0](LICENSES/Apache-2.0.txt).

By contributing, you agree that your contribution is licensed under the license that applies to the files you change (inbound = outbound). Do not add third-party content unless its license allows it. Keep the original license and attribution notice, and record the item in `LICENSE`. Do not relicense third-party material. Do not copy or adapt content that you do not have the right to license.

If a new file type does not fit the mapping in `LICENSE`, state its license in the pull request and update `LICENSE`.

Keep the machine-readable metadata correct. Add `SPDX-FileCopyrightText` and `SPDX-License-Identifier` header lines to new Markdown and Python files. Files that cannot contain comment headers must be covered by an annotation in `REUSE.toml`. Run `reuse lint` when you change file paths or licensing metadata.
