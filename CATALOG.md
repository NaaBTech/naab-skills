<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# NaaB Skills Catalog

Version: **0.2.1**  
All Skills are in `.agents/skills/`. Each Skill has one `SKILL.md` and a `references/` folder that the agent reads only when needed.

## `naab-security`

- **Domain:** Security and privacy
- **Description:** Provides security guidance: authentication, OWASP, threat modeling, secrets, privacy, supply chain, incident response, prompt injection, and hardening across applications, infrastructure, cloud, and AI agents. Use when assessing security risks, implementing security controls, reviewing vulnerabilities, or investigating security incidents. Not for pure refactoring or test writing without a security ask.
- **Main capabilities:** Secure coding and OWASP-aligned review; authentication, authorization, and IAM; Linux, Windows, network, cloud, and container hardening; data protection and privacy; secrets management; AI agent and prompt-injection defense; threat modeling; vulnerability assessment; security testing; incident response; monitoring; supply chain and dependency auditing; risk remediation.
- **Activation scenarios:** Security review of code, APIs, or configuration; hardening a server, container, or cloud account; designing auth; threat modeling a feature; handling a suspected incident; auditing dependencies; reviewing an AI agent for injection and data-leak risks.
- **Status:** v0.2.1 — complete, structurally validated.

## `naab-software-engineering`

- **Domain:** Software development and engineering
- **Description:** Provides guidance for software architecture, system design, coding, code review, debugging, refactoring, APIs, backend and frontend work, databases, and performance. Use when designing, building, reviewing, debugging, or changing software, or when choosing technical approaches.
- **Main capabilities:** Architecture and system design; SOLID and design patterns; clean code; code review; debugging; legacy analysis; safe refactoring; API and backend development; frontend engineering; database integration; performance optimization; scalability; maintainability; version control practice; technical decision-making.
- **Activation scenarios:** Designing a system or feature; reviewing a pull request; debugging a failure; refactoring legacy code; choosing a library or pattern; tuning performance; integrating a database.
- **Status:** v0.2.1 — complete, structurally validated.

## `naab-infrastructure-devops`

- **Domain:** Infrastructure, systems administration, and DevOps
- **Description:** Provides guidance for Linux and Windows server administration, networking, DNS, firewalls, SSH, TLS certificates, containers, cloud infrastructure, CI/CD pipelines, monitoring, backups, and deployments. Use when configuring, deploying, hardening, troubleshooting, or operating servers, networks, delivery pipelines, or cloud resources.
- **Main capabilities:** Linux and Windows Server administration; server configuration; networking, DNS, firewalls; SSH and TLS; Docker and container operations; cloud infrastructure; CI/CD; infrastructure automation; monitoring and observability; performance troubleshooting; resource management; backup and disaster recovery; high availability; deployment and maintenance.
- **Activation scenarios:** Setting up or fixing a server; configuring a reverse proxy, TLS, or DNS; building a CI/CD pipeline; writing deployment automation; investigating production incidents; planning backups or high availability.
- **Status:** v0.2.1 — complete, structurally validated.

## `naab-ai-agent-engineering`

- **Domain:** AI and agent engineering
- **Description:** Provides guidance for designing and building AI agents: agent architecture, prompt engineering, context engineering, Agent Skills, tool integration, MCP, multi-agent orchestration, memory, evaluation, and reliability. Use when building, debugging, evaluating, or improving AI agents, prompts, tools, or agent workflows.
- **Main capabilities:** Agent architecture; prompt and context engineering; designing Agent Skills; tool and MCP integration; multi-agent systems and orchestration; memory and state; agent workflows and autonomy; evaluation; output verification; context optimization; performance; failure handling; reliability.
- **Activation scenarios:** Designing a new agent; improving prompts or context usage; adding tools or MCP servers; building multi-agent flows; evaluating agent quality; fixing agent failures or loops.
- **Status:** v0.2.1 — complete, structurally validated.

## `naab-testing-quality`

- **Domain:** Software testing and quality engineering
- **Description:** Provides guidance for software testing and quality assurance: test strategy, test planning, unit, integration, system, end-to-end, regression, performance, load, security, and acceptance testing, test automation, defect analysis, coverage, and release readiness. Use when planning, writing, running, or reviewing tests, or when assessing product quality.
- **Main capabilities:** Test strategy and planning; unit, integration, system, and end-to-end testing; regression; test automation; performance and load testing; security and reliability testing; acceptance testing; defect analysis; coverage assessment; continuous testing; release readiness.
- **Activation scenarios:** Creating a test plan; writing or fixing tests; triaging failures; designing performance tests; judging if a release is ready; improving coverage.
- **Status:** v0.2.1 — complete, structurally validated.

## `naab-research-analysis`

- **Domain:** Research and analytical reasoning
- **Description:** Provides guidance for research and analysis: information gathering, source verification, fact checking, technology evaluation, comparative and feasibility analysis, root cause analysis, and evidence-based reporting. Use when investigating questions, comparing options, verifying claims, diagnosing root causes, or producing analytical reports.
- **Main capabilities:** Technical research; information gathering; source verification and fact checking; evidence-based reasoning; technology evaluation; comparative and feasibility analysis; root cause analysis; handling conflicting information; stating uncertainty and limitations; structured analytical reports.
- **Activation scenarios:** Comparing tools or vendors; checking whether a claim is true; researching a current standard; diagnosing why an incident happened; writing an evidence-backed recommendation.
- **Status:** v0.2.1 — complete, structurally validated.

## `naab-documentation`

- **Domain:** Documentation and knowledge management
- **Description:** Provides guidance for technical writing and knowledge management: README files, API and architecture documentation, installation and configuration guides, runbooks, troubleshooting guides, architecture decision records, changelogs, release notes, and documentation review. Use when writing, updating, reviewing, or organizing documentation.
- **Main capabilities:** Technical and user documentation; READMEs; API and architecture docs; installation and configuration guides; operational runbooks; troubleshooting guides; ADRs; changelogs and release notes; knowledge bases; documentation review and maintenance.
- **Activation scenarios:** Writing or updating a README; documenting an API or system; writing on-call runbooks; recording decisions; releasing notes; reviewing docs for accuracy.
- **Status:** v0.2.1 — complete, structurally validated.

## `naab-data-automation`

- **Domain:** Data engineering and automation
- **Description:** Provides guidance for data engineering and automation: SQL, database operations, data analysis, data transformation, validation, data quality, ETL workflows, data pipelines, scripting, workflow and API automation, and reporting. Use when writing SQL, transforming or validating data, building pipelines, or automating repetitive workflows.
- **Main capabilities:** SQL and database operations; data analysis and transformation; validation and data quality; ETL and integration; processing; scripting; workflow automation; API automation; structured data formats; reporting; pipelines; automation reliability.
- **Activation scenarios:** Writing or optimizing SQL; cleaning or validating a dataset; building an ETL job; automating a recurring report; scripting an API workflow.
- **Status:** v0.2.1 — complete, structurally validated.

## `naab-productivity-management`

- **Domain:** Productivity and management
- **Description:** Provides guidance for planning and managing work: task decomposition, project planning, prioritization, milestones, risk management, dependency tracking, progress reporting, decision tracking, action items, and delivery coordination. Use when planning projects, breaking down tasks, tracking risks or dependencies, reporting progress, or coordinating delivery.
- **Main capabilities:** Task decomposition; project and product planning; prioritization; workflow optimization; milestones; risk and dependency management; progress reporting; meeting and decision management; action items; delivery and resource coordination; project documentation.
- **Activation scenarios:** Breaking down a project; building a roadmap; prioritizing a backlog; tracking risks; preparing status reports; running effective meetings; coordinating delivery.
- **Status:** v0.2.1 — complete, structurally validated.

## How Skills Work Together

Each Skill covers one broad domain. When a task spans domains, activate the primary Skill and bring in a second Skill only for its part of the task. Example: "Deploy a hardened service and prove it is ready" uses `naab-infrastructure-devops` for deployment, `naab-security` for hardening, and `naab-testing-quality` for release readiness.
