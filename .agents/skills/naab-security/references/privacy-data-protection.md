# Privacy and Data Protection Reference

Read this when handling personal, confidential, or regulated data, designing logging, or performing a privacy review.

## Data Classification

Classify data before designing controls:

| Class | Examples | Typical controls |
|---|---|---|
| Public | Published docs, marketing | Integrity controls |
| Internal | Internal docs, non-sensitive metrics | Access control, no public exposure |
| Confidential | Business plans, contracts, source code | Need-to-know access, encryption, audit |
| Restricted | Credentials, personal data, health or financial data, secrets | Strong encryption, minimization, strict access, retention limits, monitoring |

Rules apply to copies: backups, logs, analytics, test data, caches, and exports have the same class as the source.

## Core Privacy Principles

1. **Lawful basis and purpose.** Collect and use data only for a stated, legitimate purpose. When unsure, ask the owner or privacy specialist.
2. **Minimization.** Collect the fewest fields and keep them for the shortest useful time.
3. **Transparency.** Users should know what is collected and why, at the level required by the organization or regulation.
4. **Access control.** Only authorized roles and services can access personal data. Use least privilege and log access.
5. **Accuracy.** Provide ways to correct data and keep processing rules consistent.
6. **Retention and deletion.** Define retention periods and delete or anonymize data when no longer needed. Include backups and derived datasets.
7. **Security.** Protect data with encryption, access control, and monitoring.
8. **Accountability.** Record data flows and owners. Answer requests for access, export, or deletion through a defined process.

## Practical Controls

### Collection and storage

- Remove unused fields from forms, APIs, and schemas. Question each new personal data field.
- Keep identifiers separate from content where possible (pseudonymization). Keep the mapping protected.
- Encrypt at rest and in transit. Manage keys separately from data.
- Use tokenization for payment card data to reduce scope. Never store card details you do not need.

### Logging and monitoring

- Never log passwords, tokens, private keys, full card numbers, or government IDs.
- Mask or use a keyed hash (HMAC) or salted hash for identifiers such as email addresses, phone numbers, and user IDs where possible (plain unsalted hashes of low-entropy values can be reversed; treat hashed identifiers as pseudonymous, not anonymous).
- Prefer structured logs with an allow-list of fields rather than dumping full request or response bodies.
- Set log retention limits. Restrict who can read logs.
- Redact data in error messages and crash reports.

### Analytics and third parties

- Avoid sending personal data to analytics or external tools. If required, minimize fields and get authorization.
- Document every third-party processor, what data it receives, and the legal basis.
- Disable unnecessary data sharing and review vendor settings.

### Test and development data

- Use synthetic data for tests and demos. If real data is required, use masked (pseudonymized, not anonymized) or truly anonymized copies with approval, and keep pseudonymized copies under the same controls as personal data.
- Do not copy production databases to developer laptops without controls.
- Clean up test data after use.

### Backups and exports

- Apply the same encryption and access rules to backups and exports.
- Include backups in deletion and retention processes, or document why not.
- Restrict bulk export capabilities and log their use.

### Deletion

- Define what deletion means for each store: hard delete, expire and overwrite, or anonymize.
- Propagate deletion to caches, search indexes, analytics, and derived tables.
- Verify deletion on a sample. Document the procedure and record the request.

## Privacy Review Procedure

1. **Map the data flow.** What data is collected, from whom, why, where it is stored, who can access it, and where it is sent.
2. **Classify the data.** Identify restricted and personal fields.
3. **Check purpose and authorization.** Confirm a legitimate purpose and owner for each field.
4. **Check minimization.** Propose fields to drop, mask, or shorten retention.
5. **Check controls.** Access, encryption, logging, vendor sharing, retention, and deletion.
6. **Check user rights.** Access, correction, export, and deletion paths.
7. **List risks and fixes.** Rank by impact on individuals and legal or contractual exposure.
8. **Recommend follow-ups.** Update the inventory, notices, and data processing agreements through the proper owner.

## Common Mistakes

- Logging full request bodies "for debugging" in production.
- Copying production data to staging or test environments.
- Keeping personal data forever "just in case".
- Sending identifiers to third-party analytics without review.
- Treating hashed identifiers as anonymous when they can be linked back.
- Forgetting backups, search indexes, and caches during deletion.

## Verification

- Inspect sample logs, error responses, and telemetry payloads to confirm no secrets, tokens, or unredacted personal data appear.
- Test access controls with an unauthorized and a restricted role against sensitive records and exports.
- Confirm encryption at rest and in transit is enabled on data stores and backups.
- Check outbound analytics or third-party integrations for unintended personal identifiers.
- Verify retention and deletion rules on a test record across primary storage, caches, indexes, and exports.

## Boundaries

Privacy law is jurisdiction-specific. Do not give legal conclusions. State the technical facts, reference the organization's policy, and ask a privacy or legal owner to confirm obligations when needed.
