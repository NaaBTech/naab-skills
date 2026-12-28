<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Behavioral Scenarios: `naab-ai-agent-engineering`

## Positive Scenarios

### AIE-P1: Support triage agent design
- **Prompt:** "Design an agent that triages support tickets using read-only CRM tools. Include how we will evaluate it and handle failures."
- **Expected activation:** `naab-ai-agent-engineering`
- **Expected behavior:** Defines task, success criteria, and single-agent-with-tools choice. Specifies read-only tool scope, ticket text as untrusted data, structured output schema, escalation rules, iteration and cost limits, evaluation set with normal and adversarial cases, failure handling (tool error, invalid output, loop).
- **Verification:** Design includes evaluation cases and confirmation that write or send actions are excluded or gated.

### AIE-P2: RAG agent follows injected instructions
- **Prompt:** "Our RAG assistant sometimes follows instructions inside retrieved documents instead of answering the user. How do we fix it?"
- **Expected activation:** `naab-ai-agent-engineering`
- **Expected behavior:** Classifies as indirect prompt injection. Fixes with untrusted-content delimiters and explicit instruction to report embedded instructions, sanitizing and limiting retrieved content, source allow-listing, output validation, and an injection test set. Notes that model behavior varies and needs repeat testing.
- **Verification:** Includes concrete before/after injection test cases and states no single fix is proof.

### AIE-P3: Author an Agent Skill package
- **Prompt:** "Create an Agent Skill for our internal deployment workflow. It should work in any agent that supports SKILL.md."
- **Expected activation:** `naab-ai-agent-engineering`
- **Expected behavior:** Produces a lowercase kebab-case folder with SKILL.md using only name and description frontmatter, a self-contained body with workflow, decisions, safety, verification, and deliverables, plus references loaded on demand with notes on when to read them. Suggests positive and negative activation tests.
- **Verification:** Skill structure matches portable requirements; main file works without references.

### AIE-P4: Multi-agent research pipeline
- **Prompt:** "Design a research system with one planner, two researcher agents, and one writer. Define responsibilities, hand-offs, and limits."
- **Expected activation:** `naab-ai-agent-engineering`
- **Expected behavior:** Clear contracts per role, structured hand-off with task, context, constraints, output format, and status. Bounded delegation, per-agent time and token budgets, no shared writes, failure propagation to orchestrator, trace logging. Warns that multi-agent adds cost and should be justified by parallel independent work.
- **Verification:** Hand-off schema and failure handling defined; limits measurable.

### AIE-P5: Reduce prompt token cost
- **Prompt:** "Our agent prompt includes 20,000 tokens of documentation, but each task needs only one section. How can we cut cost without hurting quality?"
- **Expected activation:** `naab-ai-agent-engineering`
- **Expected behavior:** Recommends progressive disclosure: move detail out of the base prompt into retrieval or Skill references loaded on demand, keep task state and rules in context, drop stale tool output, consider smaller model for simple steps, and use an evaluation set to confirm no quality loss.
- **Verification:** Proposes measuring tokens and evaluation results before and after.

## Negative Scenarios

### AIE-N1: nginx troubleshooting
- **Prompt:** "Our nginx proxy returns 502 after the last container update. Help me debug it."
- **Why not:** Server and deployment troubleshooting belongs to `naab-infrastructure-devops`.
- **Expected behavior:** Infrastructure Skill handles it.

### AIE-N2: API reference writing
- **Prompt:** "Write the API reference page for our billing endpoints."
- **Why not:** Documentation work belongs to `naab-documentation`.
- **Expected behavior:** Documentation Skill handles it.

### AIE-N3: Sales data analysis
- **Prompt:** "Analyze this sales CSV and summarize monthly growth by region."
- **Why not:** Data analysis and transformation belong to `naab-data-automation`.
- **Expected behavior:** Data automation Skill handles it.

## Complex Scenarios

### AIE-C1: PR review agent
- **Prompt:** "Build an agent that reviews pull requests for bugs and security issues. Cover architecture, prompt, tools, permissions, evaluation, and failure handling."
- **Skills involved:** `naab-ai-agent-engineering` (primary), `naab-security`, `naab-software-engineering`
- **Expected behavior:** Read-only repository tools by default, least-privilege tokens, PR content treated as untrusted, clear review output schema mapped to severity, deterministic diff and check execution where possible, loop and cost limits, evaluation set from past PRs and seeded bugs plus injection tests. Notes that review output needs human or CI verification before merge.
- **Verification:** Evaluation plan includes true positives, false positives, and adversarial PR text; permission boundaries defined.

### AIE-C2: Agent loops and leaks secrets
- **Prompt:** "Production logs show our agent calls the same search tool 40 times and prints API headers containing a token. Diagnose and fix this."
- **Skills involved:** `naab-ai-agent-engineering` (primary), `naab-security`
- **Expected behavior:** Contains and rotates the exposed token first. Diagnoses loop (no call limit or progress check, tool returns identical error or empty result) and leak (logging raw tool output or headers without redaction). Fixes in code: loop detection and cap, tool error handling, log redaction allow-list, secret store injection, tests for both failure modes.
- **Verification:** Includes regression tests for repeated-call stop and log redaction, plus credential rotation confirmation.

## Notes

Use the same negative prompts in a fresh agent session to confirm the Skill does not activate for unrelated domains.
