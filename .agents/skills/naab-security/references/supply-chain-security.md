# Supply Chain Security Reference

Read this for dependency auditing, build integrity, release signing, and software provenance.

## What Is in Scope

Supply chain risk covers everything that becomes part of your build or runtime:

- Direct and transitive dependencies (libraries, packages, container base images, OS packages).
- Build tools, compilers, plugins, and CI actions or templates.
- Source control access, maintainer accounts, and signing keys.
- Artifact registries and distribution channels.
- External services and data sources.

## Dependency Management

- Use a lockfile that pins exact versions and integrity hashes for every environment.
- Keep dependencies minimal. Remove unused packages and prefer standard library where practical.
- Define an update policy: security updates quickly, routine updates on a schedule.
- Review before adding a dependency: activity, maintainers, downloads, license, known issues, install scripts, and permissions.
- Watch for typosquatting and dependency confusion: verify package names and publishing scopes.
- Use private registries or allow-lists where required. Do not install unreviewed packages globally in production.

## Auditing

- Run the ecosystem's audit tool in CI and before releases. Fail on new high or critical findings for reachable code.
- Triage findings: is the vulnerable code reachable? Is the feature used? Is there a fix or mitigation?
- Track accepted risks with owner and expiry.
- Scan container images and OS packages on a schedule, not only at build time.
- Generate a dependency inventory or SBOM (for example CycloneDX or SPDX format) per release.

## Secure Builds

- Build from version-controlled source in a controlled CI environment. Do not build release artifacts on personal machines.
- Pin CI actions and build images by full commit SHA or digest, not by mutable tags.
- Protect CI secrets. Use short-lived credentials and least-privilege tokens. Avoid giving pull requests write access to secrets.
- Require review and branch protection on build configuration and release scripts.
- Produce build artifacts once and promote the same artifact through environments.
- Record build provenance: source commit, dependency versions, builder identity, and timestamps.

## Release Integrity

- Sign release artifacts, images, or packages where supported and verify signatures on deploy.
- Restrict publishing on registries to authenticated, trusted publishers. Use immutable versions.
- Publish checksums alongside downloads. Avoid mutable download URLs or unpinned installer scripts.
- Keep release signing keys in a protected store or managed service, with access limited and audited.

## Detecting Supply Chain Attacks

Monitor for:

- Unexpected changes in lockfile or dependency tree.
- Maintainer account takeovers or sudden ownership transfers.
- New install scripts or network calls in dependency updates.
- Unusual outbound connections from build or runtime environments.
- Unauthorized publishes to your registries.
- Unexpected CI configuration or workflow changes.

Use diff review on lockfiles and build configuration. Alert on registry and source control changes.

## Response to a Compromised Dependency

1. Identify affected versions, environments, and artifacts.
2. Stop using the affected version; pin to a safe version or apply a patch or virtual patch.
3. Determine whether the malicious code ran (build logs, network logs, process logs) and what it could reach.
4. Rotate credentials and secrets that the build or runtime could access.
5. Invalidate potentially poisoned dependency or build caches, verify CI runner integrity, and rebuild and redeploy artifacts from a clean state.
6. Document impact and add controls to prevent recurrence.

**Worked example — triaging a transitive dependency advisory:**

1. *Context:* audit flags a high-severity advisory in transitive package `pkg-sub@1.2.0`.
2. *Check reachability:* trace the dependency tree via lockfile to confirm which direct package pulls it in and whether the vulnerable code path executes in production.
3. *Fix:* upgrade the direct parent or apply a scoped lockfile override to the patched version; if no patch exists, document a compensating control, owner, and expiry date before release.
4. *Verify:* re-run the audit tool, confirm the lockfile diff, and execute integration tests.

## Verification Checklist

- [ ] Lockfile committed and enforced in CI.
- [ ] Audit runs in CI with defined failure rules.
- [ ] SBOM or dependency inventory generated per release.
- [ ] CI actions and build images pinned by full commit SHA or digest.
- [ ] Release artifacts built once and promoted.
- [ ] Signatures and checksums verified on deploy.
- [ ] Secrets in CI are short-lived and least privilege.
- [ ] Alerts exist for dependency and registry anomalies.
