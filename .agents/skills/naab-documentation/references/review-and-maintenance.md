# Documentation Review and Maintenance Reference

Read this when reviewing documentation, planning maintenance, or organizing a knowledge base.

## Review Checklist

### Accuracy

- [ ] Commands, paths, options, defaults, and limits match the current code or product.
- [ ] Examples are valid and produce the described result.
- [ ] Version and platform scope are correct.
- [ ] Error messages and troubleshooting entries match real behavior.
- [ ] No features are documented that do not exist, and no required steps are missing.
- [ ] Untested commands or examples are explicitly labeled rather than presented as verified.
- [ ] No personal data, internal hosts, or sensitive operational access paths appear in public docs.
- [ ] Links and cross-references point to existing content.

### Completeness

- [ ] The reader can complete the task from start to finish.
- [ ] Prerequisites, permissions, and configuration are stated.
- [ ] Verification and expected output are included.
- [ ] Failure paths, rollback, or troubleshooting are covered.
- [ ] Security notes are present where relevant.

### Clarity

- [ ] Title and purpose are clear in the first lines.
- [ ] Steps are ordered and each does one thing.
- [ ] Terms are defined or linked.
- [ ] No filler, repetition, or vague statements like "simply configure it".
- [ ] Headings are scannable and consistent.
- [ ] Code blocks have language labels and placeholders for secrets.

### Structure and Placement

- [ ] The document type fits the content (guide, reference, runbook, ADR, changelog).
- [ ] Information is in one canonical place, with links to related documents.
- [ ] Long documents are split by task or topic.
- [ ] Ownership and review date are visible for volatile content.

## Review Severity

- **Incorrect:** wrong command, wrong value, misleading behavior → fix before merge.
- **Missing:** required step or prerequisite absent → fix before merge.
- **Unclear:** ambiguous instruction or term → fix or clarify.
- **Outdated:** stale version or deprecated feature → update or archive.
- **Minor:** style and consistency → optional.

## Freshness Practices

- Date documents that describe versions, prices, limits, or supported products.
- Assign an owner or team for operational and reference documents.
- Trigger documentation updates from code changes: when an API, configuration option, command, or workflow changes, update its docs in the same change.
- Review critical runbooks and guides on a schedule (for example every few months) and after incidents.
- Mark deprecated content with a pointer to the replacement, then remove it after a reasonable period.
- Use link checks in CI when the project has them. Remove dead links.

**Update decision rule:**

- *Active feature changed behavior:* update the canonical doc in place in the same PR.
- *Option/endpoint deprecated but still supported:* keep with a dated `Deprecated` banner linking to the replacement.
- *Feature removed:* archive only if historical decisions matter (ADR/changelog); otherwise delete conflicting instructions so search finds only current guidance.

## Preventing Documentation Drift

- Keep docs close to the code or clearly linked from code comments and README.
- Generate API or reference docs from the source when possible and keep generated output reviewed.
- Treat documentation changes as part of the feature or fix definition of done.
- Prefer short, task-focused pages that are easy to update over one large manual.
- Remove duplicate explanations: keep one source of truth and link to it.

## Knowledge Base Organization

- Organize by reader task or domain, not by team structure alone.
- Use consistent naming and tags. One canonical article per topic.
- Include a short summary at the top of each article.
- Provide a clear owner and feedback path (issue link or contact).
- Archive instead of deleting if history matters, with a clear archived label and replacement link.

## Review Output Template

**Document:** path or title  
**Scope:** what was reviewed  
**Findings:**

| Location | Severity | Issue | Suggested fix |
|---|---|---|---|

**Verified:** commands or links tested  
**Not verified:** gaps  
**Verdict:** ready, fix required, or major rewrite needed
