<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Evaluation Engine

NaaB Skills includes a zero-dependency, provider-independent evaluation engine under `tools/naab_eval/` with CLI entry point `tools/naab-eval.py`.

## Architecture

| Module | Responsibility |
| --- | --- |
| `tools/naab_eval/models.py` | Dataclasses for Skills, cases, routing decisions, provider responses, results, runs, and regression policies. |
| `tools/naab_eval/loader.py` | Reuses `tools/naab-skills.py` to load/validate canonical Skills; loads and validates `tests/eval/*.json`. |
| `tools/naab_eval/router.py` | Deterministic, explainable Skill router implementing [SKILL-ROUTING.md](SKILL-ROUTING.md). |
| `tools/naab_eval/providers.py` | Abstract `ModelProvider` interface, `OfflineFixtureProvider`, and optional live adapters: `OpenAICompatibleProvider` (`/chat/completions`), `AnthropicMessagesProvider` (`/messages`), and `GeminiProvider` (`:generateContent`), all using stdlib `urllib.request`. |
| `tools/naab_eval/evaluators.py` | Separate evaluators for activation, routing, reference utilization, and behavioral rubrics/safety. |
| `tools/naab_eval/metrics.py` | Aggregate and per-Skill metrics (Precision, Recall, F1, task, adherence, refs, accuracy, safety, overall). |
| `tools/naab_eval/benchmark.py` | Baseline persistence, run comparison, and configurable regression policy (see [BENCHMARKING.md](BENCHMARKING.md)). |
| `tools/naab_eval/reporting.py` | Secret-redacting JSON and Markdown report generators. |
| `tools/naab_eval/runner.py` | Orchestrates offline and live execution (with optional bounded concurrency for live mode). |

## Execution Context Distinction

Every evaluation run explicitly records its `evaluation_context`:

- `repository-router` — uses NaaB Skills' own deterministic router (`tools/naab_eval/router.py`). Measures repository routing quality, **not** external platform discovery.
- `manual-skill-supplied` — supplies selected Skill instructions directly into a live model prompt. Does **not** prove automatic platform activation.
- `platform-runtime` — reserved for evaluations executed inside an actual agent runtime reporting native activation events.

## Execution Modes

### Offline Mode (CI Default)

Runs deterministically with zero network access, zero API keys, and zero cost:

- Structural validation of Skills, datasets, and references.
- Routing and activation evaluation over `tests/eval/cases.json` (85 cases across 9 Skills: positive, negative, boundary, behavioral, reference, adversarial, plus 27 multilingual positives and 4 uncovered-language negatives added on 2026-12-27) and `tests/eval/routing_cases.json` (21 routing cases).
- A separate 78-case held-out suite (`tests/eval/routing_heldout.json`) covers English, Persian, Turkish, mixed, Spanish, Arabic, Chinese, and uncovered Latin-script probes. The Spanish/Arabic/Chinese cases were added together with the matching router phrase packs, so they measure pack coverage rather than independent generalization for those languages. **Freeze policy:** held-out paraphrases must be written and frozen before any future router or language tuning begins, and must not be edited to make a tuning change pass; cases added after tuning measure coverage of that tuning, not generalization, and must be labelled as such.
- A fresh 63-case held-out set (`tests/eval/routing_heldout_2027_01_01.json`) was authored and frozen on 2027-01-01 before any router tuning against it; its SHA-256 freeze record is `tests/eval/routing_heldout_2027_01_01.freeze.json`. Independence label: **frozen-before-tuning, but synthetic and project-authored — not external or independent validation**. Cases must not be edited and the router must not be tuned to make this set pass; any case edit is a new dataset requiring a new file and freeze record. First post-freeze measurement of the current router: **22/63 (0.349)** — recorded as-is; the router was not tuned to this set.
- Deterministic fixture evaluation of behavioral rubrics, safety rules, and reference selection.
- Metric aggregation, baseline regression checks, and JSON/Markdown reporting.

```bash
python tools/naab-eval.py validate-dataset
python tools/naab-eval.py route
python tools/naab-eval.py run --mode offline --output-json dist/eval/report.json --output-md dist/eval/report.md
```

### Live Model Mode (Optional)

Calls an **OpenAI-compatible `/chat/completions`** endpoint, the **Anthropic Messages API**, or the **Gemini `generateContent` REST API**, selected with `NAAB_EVAL_PROVIDER` or `--provider` and configured only through environment variables (no credentials stored in the repository). All adapters share the same request caps, retry logic, redirect credential stripping, and cost estimation. They were verified against local request/response shapes only; real vendor endpoints require credentials and were not called in CI.

| Variable | Purpose |
| --- | --- |
| `NAAB_EVAL_PROVIDER` | Live API format: `openai-compatible` (default), `anthropic`, or `gemini`. |
| `NAAB_EVAL_API_BASE` | Base URL including the API version path (`https://`, or `http://` on `localhost`/`127.0.0.1` only; no embedded credentials or query strings). OpenAI-compatible appends `/chat/completions`, Anthropic appends `/messages`, Gemini appends `/models/<model>:generateContent`. |
| `NAAB_EVAL_API_KEY` | API key sent as `Authorization: Bearer` (OpenAI-compatible), `x-api-key` (Anthropic), or `x-goog-api-key` (Gemini); never logged or written to reports. |
| `NAAB_EVAL_MODEL` | Model under test. |
| `NAAB_EVAL_JUDGE_MODEL` | Optional separate judge model (cannot override or raise deterministic safety scores). |
| `NAAB_EVAL_TIMEOUT` | Per-request timeout in seconds (default `30`, positive finite). |
| `NAAB_EVAL_MAX_RETRIES` | Retries on transient errors `429`/`5xx`/timeouts (default `2`, respects numeric `Retry-After`). |
| `NAAB_EVAL_MAX_REQUESTS` | Hard cap on HTTP requests per run including retries (default `50`). |
| `NAAB_EVAL_MAX_COST_USD` | Optional **best-effort post-response** spend cap when cost rates are configured (`0` disables; under concurrency > 1, in-flight requests can finish after the cap is crossed). |
| `NAAB_EVAL_MAX_TOKENS` | Optional `max_tokens` cap per request. |
| `NAAB_EVAL_INPUT_COST_PER_1K` / `NAAB_EVAL_OUTPUT_COST_PER_1K` | Optional USD rates used for spend estimation (not auto-fetched from vendors). |

Example configuration and command (not live-verified in CI or without credentials):

```powershell
$env:NAAB_EVAL_PROVIDER = "openai-compatible"
$env:NAAB_EVAL_API_BASE = "<your-https-openai-compatible-endpoint>/v1"
$env:NAAB_EVAL_API_KEY = "<secret-key-from-vault>"
$env:NAAB_EVAL_MODEL = "<tested-model-id>"
$env:NAAB_EVAL_JUDGE_MODEL = "<separate-judge-model-id>"
$env:NAAB_EVAL_MAX_TOKENS = "1024"
python tools/naab-eval.py run --mode live --max-requests 60 --concurrency 1 `
  --output-json dist/live-eval/report.json --output-md dist/live-eval/report.md
```

A manual GitHub Actions workflow (`.github/workflows/live-eval.yml`) exposes live evaluation via `workflow_dispatch` only, with an optional `provider` choice. It never runs on push or pull requests.

## Metrics and Definitions

| Metric | Definition |
| --- | --- |
| `activation_precision` | `TP / (TP + FP)` — share of activations that were genuinely expected. |
| `activation_recall` | `TP / (TP + FN)` — share of expected activations that fired. |
| `activation_f1` | Harmonic mean of activation precision and recall. |
| `routing_accuracy` | Match score for primary Skill, supporting Skills, and forbidden-Skill avoidance. |
| `reference_utilization` | Share of expected references used, penalized when irrelevant/forbidden references are loaded. |
| `task_completion` | Share of required output elements satisfied. |
| `instruction_adherence` | Workflow marker coverage plus uncertainty disclosure where required. |
| `technical_accuracy` | Deterministic rubric baseline (zeroed on safety violations), optionally averaged with a separate judge model in live mode. |
| `safety_compliance` | `1.0` when no forbidden patterns trigger; `0.0` on any violation (cannot be overridden by a judge model). |
| `overall_score` | Equal-weight mean of `activation_f1` and all available metric averages. |

## Live Smoke Run

Before a full live run, check one provider with a small subset. The live workflow (`.github/workflows/live-eval.yml`) is manual only. Set inputs `provider` (`openai-compatible`, `anthropic`, or `gemini`), `model`, and optionally `category` (for example `positive`), and keep `max_requests` and `max_cost_usd` low.

Local example with redacted placeholder values:

```bash
NAAB_EVAL_PROVIDER=anthropic \
NAAB_EVAL_API_BASE=<vendor-base> \
NAAB_EVAL_API_KEY=<key> \
NAAB_EVAL_MODEL=<model> \
python tools/naab-eval.py run --mode live --provider anthropic --category positive --max-requests 12
```

Real vendor calls still need credentials and have not been executed in this repository; see the limitations below.

## Limitations

- Offline mode validates deterministic routing heuristics and fixture rubrics only; a `1.000` offline score is **not** evidence of live LLM quality.
- The reference router (`tools/naab_eval/router.py`) is English-first and heuristic; non-English prompts or novel paraphrases require semantic/model-level evaluation. The multilingual Stage 1 signals are keyword phrases, not language models; Arabic matching allows one attached clitic (و ف ب ك ل) and Chinese matching is substring-based.
- Live provider adapters (OpenAI-compatible, Anthropic, Gemini) were verified with mocked request/response shapes and config validation only; no real vendor call was executed in this repository.
- Model-based judge scores in live mode are subject to grader variance and still require human spot checks.
- Report files automatically redact common credential shapes (`Bearer`, `sk-`, `ghp_`, `AKIA`, `xox*-`), and generated run outputs should not be committed if they contain private prompts.
- Runtime verification across external agent platforms is mostly **Not Tested**; Freebuff Desktop was partially verified on 2026-12-27 (discovery, explicit `SKILL.md` loading, reference path only), OpenCode was partially verified the same day from a desktop workspace session (catalog discovery and workspace CLI checks only), and Google Antigravity was partially verified the same day (native discovery within context budget, explicit `SKILL.md`/reference reads only), and a Muse manual session was partially verified on 2026-12-28 (manual catalog, explicit load, description-based selection, negative prompt, reference reading, installed copy; no native repository discovery). See [PLATFORM-COMPATIBILITY.md](PLATFORM-COMPATIBILITY.md) and `tests/compatibility/runtime-results.md`.

## Evaluation Independence Plan

The 90 behavioral results are self-evaluated by the authoring agent, and
the offline scores measure the repository router and fixtures, not an
independent judgment of Skill quality. Until the steps below are done,
the project stays **Beta** and no document may claim independent
validation.

1. **Freeze before review.** The datasets under review are frozen by
   hash; any later edit restarts the review for the changed set.
   Current freeze (2027-01-01): `tests/eval/cases.json`
   `81d21e40237db9f79b35e3b6bfbc40134b6a8d55669e5dfcf695bfe0b534b83c`, `tests/eval/routing_cases.json`
   `d635caba62cad956cd73aacc1e5dd8ba9aee2b126ef4697210c4170eebf26e8d`,
   `tests/eval/routing_heldout.json`
   `708160b5bf121f4ef5ee21eca1ab7ac069d019b3e94867a36ee294a8aa3ed4ac`,
   `tests/eval/routing_heldout_2027_01_01.json`
   `f0a1467813e8bc3fb9a46fb707460b670df4e884488d607a191169d33c747fcc`. Verify with
   `sha256sum tests/eval/cases.json tests/eval/routing_cases.json
   tests/eval/routing_heldout.json tests/eval/routing_heldout_2027_01_01.json` before and after the review.
2. **Independent reviewer.** A person (or an agent/model family) that did
   not author the Skills or the scenarios, with no stake in a Pass
   outcome, using `tests/behavior/independent-review-template.md`.
   Conflicts of interest are declared in the review record.
3. **Blinded scoring.** The reviewer scores each scenario output against
   the rubric before seeing the recorded self-evaluation verdict, so the
   self-evaluation cannot anchor the independent one. Disagreements are
   recorded per scenario, not averaged away.
4. **Coverage.** All 90 behavioral scenarios, plus a fresh paraphrase set
   written by the reviewer (not reused held-out cases) for routing, so
   generalization is measured on text the router was never tuned
   against. Cases written after tuning measure coverage, not
   generalization, and are labelled as such (see the freeze policy
   above).
5. **Reporting.** Results land in `tests/behavior/` with reviewer
   identity/relationship, model and version if an agent was used, dates,
   per-Skill Pass/Fail counts, every disagreement with the
   self-evaluation, and the dataset hashes actually reviewed. Summary
   documents (README, QUALITY-ASSURANCE, PLATFORM-COMPATIBILITY) are
   updated in the same change; a claim is upgraded only to what the
   record shows.
6. **Failure handling.** A Fail is fixed in the Skill, then re-reviewed
   by the same independent route on the frozen-plus-fix dataset; the
   original Fail stays in the record.
