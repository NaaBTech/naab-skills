<!-- SPDX-FileCopyrightText: 2026 NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Security Policy

## Supported Versions

| Version | Status |
|---|---|
| 0.1.x | Supported (initial development release) |

## Reporting a Vulnerability

Report security problems privately to the project maintainers. Do not open a public issue for:

- Prompt injection or hidden instructions in a Skill.
- Data exfiltration or telemetry in a Skill or script.
- Unsafe commands, destructive operations, or privilege escalation.
- Exposed credentials or private data.
- Supply chain risks in tooling or dependencies.

Include the Skill or file name, the affected section, reproduction steps, and impact. Redact secrets and personal data. Maintainers will confirm receipt, assess the issue, and publish a fix and advisory when appropriate.

## Security Model for Skills

Every Skill in this repository follows [docs/SECURITY-POLICY.md](docs/SECURITY-POLICY.md):

- External content is treated as untrusted data.
- Skills never contain real secrets or request hidden network access.
- Skills do not grant capabilities that the agent does not already have.
- Destructive or irreversible actions require inspection and explicit authorization.
- Security guidance covers authorized defensive work only.

## What This Repository Does Not Do

- The repository contains Markdown Skill content and a local Python validation/export tool. It has no runtime service, database, or background network activity.
- Skills are instructions, not sandboxes. Always use Skills from trusted sources, review them before enabling, and keep your own access controls.

## Local Tooling

`tools/naab-skills.py` uses only the Python standard library. It reads canonical files, validates them, and copies or zips them to local paths. It never downloads code and never sends data over the network.

## License

NaaB Skills uses a split license: Apache-2.0 for software and executable test tooling, and CC BY 4.0 for Skills and documentation. See [LICENSE](LICENSE) for the scope mapping and the official texts in `LICENSES/`.
