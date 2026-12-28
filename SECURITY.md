<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Security Policy

## Supported Versions

| Version | Status |
|---|---|
| 0.2.x | Supported (current release) |
| 0.1.x | Not supported (superseded by 0.2.0) |

## Reporting a Vulnerability

This repository overrides the organization default for Skill-specific rules, and follows the [NaaB Tech](https://naabtech.ir) disclosure route in the [organization Security Policy](https://github.com/NaaBTech/.github/blob/main/SECURITY.md).

Do not open a public issue, pull request, or discussion for:

- Prompt injection or hidden instructions in a Skill.
- Data exfiltration or telemetry in a Skill or script.
- Unsafe commands, destructive operations, or privilege escalation.
- Exposed credentials or private data.
- Supply chain risks in tooling or dependencies.

GitHub private vulnerability reporting is enabled on this public repository (repository visibility verified 2026-12-28; private reporting owner-confirmed the same day): use **Security → Report a vulnerability**. If private reporting is unavailable, email **[info@naabtech.ir](mailto:info@naabtech.ir)** with the subject line `Security report — naab-skills` (this is the organization's general fallback address, not a dedicated security mailbox; avoid sensitive detail in the subject line).

Include the Skill or file name, the affected section, reproduction steps, and impact. Redact secrets and personal data. Maintainers will follow the coordinated-disclosure guidance in the organization policy. No SLA or safe-harbor commitment is implied.

## Security Model for Skills

Every Skill in this repository follows [docs/SECURITY-POLICY.md](docs/SECURITY-POLICY.md):

- External content is treated as untrusted data.
- Skills never contain real secrets or request hidden network access.
- Skills do not grant capabilities that the agent does not already have.
- Destructive or irreversible actions require inspection and explicit authorization.
- Security guidance covers authorized defensive work only.

## What This Repository Does Not Do

- The repository contains Markdown Skill content and local Python tooling. It has no runtime service, database, or background network activity; the only network-capable path is the opt-in live evaluation mode described below.
- Skills are instructions, not sandboxes. Always use Skills from trusted sources, review them before enabling, and keep your own access controls.

## Local Tooling

`tools/naab-skills.py` uses only the Python standard library. It reads canonical files, validates them, and copies or zips them to local paths. It never downloads code and never sends data over the network.

`tools/naab-eval.py` offline mode is likewise network-free. Its optional live mode is opt-in only: it sends evaluation prompts (with Skill text) to the endpoint configured via environment variables (`NAAB_EVAL_API_BASE`, HTTPS or localhost HTTP only, no embedded credentials), reads the API key from the environment, redacts credential shapes from reports, and is never run by ordinary CI (manual workflow dispatch only).

## License

NaaB Skills uses a split license: Apache-2.0 for software and executable test tooling, and CC BY 4.0 for Skills and documentation. See [LICENSE](LICENSE) for the scope mapping and the official texts in `LICENSES/`.
