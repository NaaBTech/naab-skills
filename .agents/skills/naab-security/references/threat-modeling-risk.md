# Threat Modeling and Risk Assessment Reference

Read this for design reviews, security architecture, and risk registers.

## When to Threat Model

Threat model when a system is new, a major change crosses a trust boundary, new data or identities are introduced, or the system becomes public or higher risk. Keep it lightweight for small features (30–60 minutes) and thorough for critical systems.

**Depth decision tree:**

- **Internal low-risk tweak (no new trust boundary or sensitive data):** 10-minute review checklist (authz, validation, logging).
- **New feature touching existing auth/API/data:** lightweight STRIDE + concrete attack paths (30–60 minutes).
- **New public service, payment flow, multi-tenant store, or AI agent with write tools:** full data-flow diagram, STRIDE, attack paths, owner-signed residual risks, and regression tests for critical mitigations.

## Lightweight Procedure

1. **Scope.** Name the system, its users, the data it handles, and the boundaries of the analysis.
2. **Assets.** List what matters: data, identities, money, availability, reputation, and safety.
3. **Data flow.** Draw or list each flow: caller -> entry point -> service -> store -> external system. Mark trust boundaries where data crosses actors or privilege levels.
4. **Threats.** For each boundary and asset, ask the STRIDE questions below.
5. **Controls.** For each credible threat, note the existing control and whether it is sufficient.
6. **Gaps and actions.** Turn gaps into actions with owner, priority, and a verification method.
7. **Residual risk.** State what remains after planned mitigations and who accepts it.

## STRIDE Questions

| Threat | Question | Typical controls |
|---|---|---|
| Spoofing | Can someone pretend to be another user or service? | Strong authentication, mutual TLS, signed requests, MFA |
| Tampering | Can data or code be changed in transit or at rest? | Integrity checks, signatures, access control, versioning |
| Repudiation | Can an action be denied later? | Audit logs, signed actions, timestamps |
| Information disclosure | Can data be read by the wrong party? | Encryption, access control, redaction, minimization |
| Denial of service | Can availability or cost be exhausted? | Rate limits, quotas, timeouts, auto-scaling, input size limits |
| Elevation of privilege | Can a lower role gain higher access? | Least privilege, server-side authorization checks, isolation |

## Attack Path Thinking

Write each significant threat as a short path:

1. **Entry:** how the attacker reaches the system.
2. **Precondition:** what access or knowledge is needed.
3. **Action:** what the attacker does.
4. **Impact:** what they gain or break.

Rank paths by impact and likelihood, not by number of threats. A realistic high-impact path matters more than many theoretical low-impact ones.

## Risk Scoring

Simple scoring works for most teams. Use a consistent scale and explain the rating.

| Likelihood | Description |
|---|---|
| High | Likely to be attempted or easy to exploit; few preconditions |
| Medium | Requires some access, knowledge, or timing |
| Low | Difficult, requires privileged access or unlikely conditions |

| Impact | Description |
|---|---|
| High | Full compromise, large data exposure, safety, financial or legal harm |
| Medium | Limited data or one account or service affected |
| Low | Minor disruption or hard-to-exploit issue |

Combine likelihood and impact into a priority (for example high-high = critical, one high and one medium = high, medium-medium = medium, low-low = low). Adjust for exposure and data sensitivity. Accept that scoring is a judgment; record the reason.

## Mitigation Selection

- **Prevent:** remove the path or require stronger proof (auth, validation, permission check).
- **Detect:** add logs, alerts, or anomaly checks.
- **Limit impact:** segment access, limit blast radius, keep backups, rate-limit.
- **Recover:** restore and rollback procedures.
- Prefer fixes at the boundary or in shared libraries over scattered per-endpoint patches.

## Review Questions

- What is the most valuable asset, and who can reach it?
- Which flow crosses from less trusted to more trusted?
- What happens if each credential or token is stolen?
- Can an unauthenticated or low-privilege user reach an admin function?
- What is the blast radius if one service or tenant is compromised?
- Where can untrusted content enter an agent, template, query, or command?
- What data leaves the system to third parties?
- What would an auditor or attacker notice as the weakest point?

## Output Template

**System and scope:** one paragraph.  
**Assets:** list.  
**Data flows and boundaries:** list or simple diagram in text.  
**Threats:** table with path, existing controls, gap, severity.  
**Actions:** ordered list with owner and verification.  
**Residual risk and assumptions:** short list.

## Verification

- Confirm every high and critical threat has a concrete attack path, an assigned mitigation, and a test or check proving the mitigation works.
- Confirm residual risks are explicitly recorded and accepted by the appropriate owner.
- Confirm the threat model is scheduled for review whenever trust boundaries, data classes, or integrations change.

## Pitfalls

- Listing threat categories without concrete paths.
- Ignoring business logic abuse (fraud, abuse of legitimate features).
- Forgetting third-party dependencies and integrations.
- Treating the threat model as a one-time document. Update it when the design changes.
