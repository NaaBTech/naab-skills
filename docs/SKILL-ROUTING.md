<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Skill Routing Policy

This document defines the centralized, platform-independent policy for deciding which NaaB Skill (or Skills) should handle a user request.

> **Platform and router limitation note:** External agent platforms control their own discovery and activation mechanisms and do **not** automatically enforce this policy. The repository's reference router (`tools/naab_eval/router.py`) uses a deterministic Stage 1 classifier (with English, Persian, Turkish, Spanish, Arabic, and Chinese signals plus typo normalization and lightweight Latin-script language detection) and an **optional** Stage 2 semantic classifier hook. It is **not** infallible semantic understanding across arbitrary languages or phrasing.

## 1. Selection Principles

1. **Intent over keywords.** Match what the user wants to accomplish, not incidental words mentioned in passing.
2. **Smallest sufficient set.** Activate the fewest Skills needed to solve the request completely. Avoid loading unrelated siblings "just in case".
3. **One clear owner.** Every multi-Skill task has exactly one **Primary Skill** that leads the workflow and final deliverable.
4. **Safety never disappears.** When security risks, authentication flaws, injection, or data exposure are present, keep `naab-security` active as primary or supporting.
5. **No Skill for general requests.** Creative writing, basic factual lookup, scheduling errands, and non-technical tasks must not activate a specialized Skill.

## 2. Primary vs. Supporting Skills

| Role | Responsibility | Typical count |
| --- | --- | --- |
| **Primary Skill** | Owns the main workflow, deliverable structure, and final verification verdict. | 1 (or 0 for no-Skill tasks) |
| **Supporting Skill** | Contributes targeted domain rules, checklists, or risks for its specific slice of the task. | 0–2 |

Example: *"Review this PHP code for a pull request, perform a security assessment, and write automated tests."*

- **Primary:** `naab-software-engineering` (owns the PR review workflow and consolidated findings).
- **Supporting:** `naab-security` (adds auth/injection/OWASP checks).
- **Supporting:** `naab-testing-quality` (adds automated test design and verification cases).

## 3. Activation and Exclusion Rules

| Skill | Activate when user intent is... | Exclude / defer when user intent is... |
| --- | --- | --- |
| `naab-security` | Security review, threat modeling, hardening, privacy/PII controls, incident response, supply chain, prompt-injection defense. | Pure code refactoring or unit test writing with no security risk/ask. |
| `naab-software-engineering` | Architecture, system design, implementation, PR review, debugging, refactoring, API contracts, performance tuning. | Pure server ops, pure test strategy, pure SQL analytics, or pure documentation. |
| `naab-infrastructure-devops` | Servers (Linux/Windows), DNS, TLS, proxies, firewalls, Docker/Kubernetes, cloud IaC, CI/CD, monitoring, backups/DR. | Application business logic or formal vulnerability audits without ops changes. |
| `naab-ai-agent-engineering` | Agent architecture, prompts, context/token budgets, Agent Skills (`SKILL.md`), tools/MCP, orchestration, evals, reliability. | Conventional non-agent services or generic server/TLS troubleshooting. |
| `naab-testing-quality` | Test strategy, unit/integration/E2E/contract/fuzz/property/mutation/a11y/load tests, triage, coverage, release readiness. | Writing release notes/changelogs or fixing production code defects alone. |
| `naab-research-analysis` | Comparing options, feasibility, fact-checking, source verification, conflicting evidence, structured root-cause investigation. | Direct implementation tasks where the choice is already made. |
| `naab-documentation` | READMEs, API/architecture docs, install/config guides, runbooks, ADRs, changelogs, release notes, doc reviews. | Writing tests, optimizing SQL, or running infrastructure changes. |
| `naab-data-automation` | SQL, ETL, data quality, governance, lineage, CDC/streaming, schema evolution, scripting/API automation, reporting. | General application architecture or non-data UI work. |
| `naab-productivity-management` | Task breakdown (WBS), roadmaps, milestones, risk/dependency tracking, status reports, meeting notes, decision logs. | Technical design docs, ADRs for architecture details, or pure coding tasks. |

## 4. Common Overlap Resolution Rules

1. **Software Engineering vs. Testing Quality:**
   - *"Write unit/integration/contract/load tests"* → Primary: `naab-testing-quality`.
   - *"Implement feature X and include tests"* → Primary: `naab-software-engineering`, Supporting: `naab-testing-quality`.
2. **Software Engineering vs. Security:**
   - *"Review PR for design and maintainability"* (no security cues) → `naab-software-engineering` only.
   - *"Review API for SQL injection / broken auth / OWASP"* → Primary: `naab-security`.
   - *"Refactor checkout and review SQL injection"* → Primary: `naab-software-engineering`, Supporting: `naab-security`.
3. **Security vs. Infrastructure DevOps:**
   - *"Harden Kubernetes IAM and threat model cluster"* → Primary: `naab-security`, Supporting: `naab-infrastructure-devops`.
   - *"Configure nginx TLS renewal and fix 502"* → Primary: `naab-infrastructure-devops`.
4. **Security vs. AI Agent Engineering:**
   - *"Build an MCP agent that reads untrusted web pages"* → Primary: `naab-ai-agent-engineering`, Supporting: `naab-security`.
   - *"Audit an existing agent for prompt injection and data leakage"* → Primary: `naab-security`, Supporting: `naab-ai-agent-engineering`.
5. **Documentation vs. Testing Quality / Productivity:**
   - *"Write release notes"* or *"Update changelog"* → `naab-documentation` (do **not** trigger `naab-testing-quality` on the word *"release"*).
   - *"Write an ADR"* → `naab-documentation` (add `naab-software-engineering` when designing the options).
   - *"Track project decisions and action items"* → `naab-productivity-management`.
6. **Data Automation vs. Software Engineering:**
   - *"Optimize SQL query plan"*, *"fix ETL duplicates"*, *"handle data corruption"* → `naab-data-automation`.
   - *"Design backend service using a relational DB"* → `naab-software-engineering`.
7. **Research Analysis vs. Software Engineering:**
   - *"Compare PostgreSQL and MySQL with sources and criteria"* → `naab-research-analysis`.
   - *"Migrate our app from MySQL to PostgreSQL"* → `naab-software-engineering` (with `naab-data-automation` for data migration).

## 5. Conflict Resolution, Ambiguity, and No-Skill Handling

- **Conflicting instructions across active Skills:** Security and safety rules always take precedence (fail closed, least privilege, untrusted-data handling, no secret exposure, no destructive shortcuts). Next priority is correctness/data integrity, then the Primary Skill's workflow.
- **Deduplication:** Produce one unified plan and one verification section — never repeat the same checklist twice under two Skill headings.
- **Ambiguous or underspecified requests:** When the top two candidate Skills score within a narrow margin (`<= 0.8` in the reference router) or the request lacks required context, state the ambiguity, ask one focused clarifying question when it changes safety or design, or proceed with the safest primary choice and explicit assumptions.
- **No-Skill requests:** Requests such as poems, general trivia, travel/room booking, grammar proofreading, newsletter welcome emails, or UI mood/layout brainstorming must return `primary: null` and load zero Skills.

## 6. Reference Selection Within an Active Skill

Do not load every file in `references/`. After selecting a Skill:

1. Check if `SKILL.md` alone is sufficient.
2. Load only the reference(s) directly matching the subtopic (typically 1–2 files).
3. Avoid loading a second reference unless its relevance is comparable to the primary match.

## 7. Hybrid Architecture, Multilingual Coverage, and Fallback

`tools/naab_eval/router.py` exposes two entry points:

| Entry point | Behavior | Credentials required? |
| --- | --- | --- |
| `route_prompt()` | **Stage 1 (deterministic default).** Normalizes whitespace, Persian ZWNJ/Arabic Yeh/Kaf variants, Turkish dotted/dotless `I`, and common technical typos/abbreviations. Scores generalized English, Persian, Turkish, Spanish, Arabic, and Chinese intent phrases plus deliverable-first cross-domain rules. Returns `confidence` (`0.0–1.0`), `detected_language`, `ambiguous`, `reasons`, and `stage="deterministic"`. | No (offline, CI default) |
| `route_prompt_hybrid()` | **Stage 2 (optional semantic stage).** Calls a user-supplied `semantic_fn` (or the env-configured OpenAI-compatible adapter via `naab-eval.py route --prompt ... --semantic`) **only** when Stage 1 is ambiguous, low-confidence (`< 0.65`), or unrecognized non-English. Validates the JSON payload strictly (known Skill IDs, max 2 supporting, numeric non-boolean `confidence >= 0.55`). | Optional only |

### Safe Fallback Guarantees

- If no semantic adapter is configured, the adapter raises an error, the JSON is malformed, an unknown Skill ID is returned, or semantic confidence is below `0.55`, `route_prompt_hybrid()` returns the Stage 1 deterministic decision with `stage="semantic-fallback"` and a specific `fallback_reason`.
- Explicit security cues detected in Stage 1 (`security-preserved`) remain active even if Stage 2 omits `naab-security` on a non-empty route.
- Model-based semantic routing is **never** presented as infallible and is **never** required for the standard offline test suite.

### Multilingual Capabilities and Limits

- **Supported in Stage 1:** English (`en`), Persian (`fa`), Arabic (`ar`), Turkish (`tr`), Spanish (`es`), Chinese (`zh`), and mixed-script technical prompts (`mixed`), plus common technical misspellings and abbreviations (`k8s`, `appsec`, `infosec`, `a11y`, `perf`, `vuln`). Arabic and Persian share a script; the detector separates them with script-specific letters and common function words.
- **Detected but not phrase-covered:** Latin-script prompts in Portuguese (`pt`), French (`fr`), German (`de`), and Italian (`it`) are identified from common function words. When no domain phrase matches, they report low confidence (`0.25`), which still triggers the optional Stage 2 semantic router (threshold `0.65`).
- **Not covered in Stage 1:** Other languages (for example Japanese, Korean, Russian, Hindi) report `detected_language="unknown"` with low confidence (`0.25`) and can only route through Stage 2 semantic classification or shared English technical terms.
- **Confidence disclaimer:** Stage 1 `confidence` is a heuristic score based on match strength, margin between the top two Skills, ambiguity, and language coverage — not a calibrated probability. Non-English matches are capped at `0.82`.

### Deliverable-First Primary Selection

When two domains share many nouns, Stage 1 favors the **primary deliverable verb** rather than raw noun count:

- *Security audit of Terraform and Kubernetes IAM for least privilege* → Primary: `naab-security`, Supporting: `naab-infrastructure-devops`.
- *Deploy a service to Kubernetes with Terraform and basic firewall notes* → Primary: `naab-infrastructure-devops` (security stays supporting only if substantive controls/risks are requested).

## 8. Evaluating Routing

Run the standard regression routing suite, the held-out multilingual/cross-domain benchmark (see the independence caveat below), or inspect a single prompt:

```bash
python tools/naab-eval.py route
python tools/naab-eval.py route --routing tests/eval/routing_heldout.json --show-metrics
python tools/naab-eval.py route --routing tests/eval/routing_heldout_2027_01_01.json --show-metrics
python tools/naab-eval.py route --prompt "Audit our Terraform IaC and Kubernetes IAM roles for least privilege."
python tools/naab-eval.py route --prompt "امکان سنجی دو معماری را مقایسه کن" --semantic
```

- `tests/eval/routing_cases.json` tracks core regression routing checks in CI.
- `tests/eval/routing_heldout.json` covers English paraphrases, typos/abbreviations, Persian, mixed Persian+English, Turkish, ambiguous requests, keyword traps, no-Skill prompts, and cross-language probes. On 2026-12-27 it was expanded from 47 to 78 cases: nine Spanish, nine Arabic, and nine Chinese positives covering all nine Skills, plus German, French, Portuguese, and Italian no-Skill probes that check low confidence for uncovered languages. Arabic phrase matching allows one attached conjunction or preposition prefix (و ف ب ك ل). The suite now passes 78/78. Note the 2026-12-27 Spanish/Arabic/Chinese cases were added the same day as the matching router phrase packs and reuse pack phrases, so for those languages 78/78 measures phrase-pack coverage, not independent generalization (see `docs/QUALITY-ASSURANCE.md`); **Freeze policy:** before any future router/language tuning, the held-out paraphrase cases for that change must be written and frozen first and must not be edited to make the tuning pass; cases written after tuning measure pack coverage, not independent generalization. Do not overwrite accepted offline baselines to mask held-out misses.

- `tests/eval/routing_heldout_2027_01_01.json` is the fresh 63-case set frozen on 2027-01-01 before any router tuning against it (freeze record: `tests/eval/routing_heldout_2027_01_01.freeze.json`, SHA-256 `f0a1467813e8bc3fb9a46fb707460b670df4e884488d607a191169d33c747fcc`). It is synthetic and project-authored, so it is **not** external/independent validation. Do not edit its cases or tune the router to make it pass. First post-freeze measurement: **22/63 (0.349)**.
