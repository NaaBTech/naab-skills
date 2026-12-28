<!-- SPDX-FileCopyrightText: 2026 NaaB Tech <https://naabtech.ir> and NaaB Skills contributors -->
<!-- SPDX-License-Identifier: CC-BY-4.0 -->

# Benchmarking and Regression Detection

NaaB Skills tracks quality across versions by comparing evaluation run JSON files against an accepted baseline under configurable thresholds.

## Baseline Storage

Accepted baselines live under `tests/eval/baselines/`. The accepted offline baseline for the current version is:

- `tests/eval/baselines/offline-v0.2.1.json` (generated deterministically by `tools/naab-eval.py run --mode offline`).

Baselines record `repo_version`, `git_commit`, `execution_mode`, `evaluation_context`, `provider`, `model`, `dataset_sha256`, summary metrics, per-Skill metrics, and individual case outcomes.

`tools/naab-eval.py baseline` refuses to overwrite an existing baseline unless `--accept-baseline` is explicitly supplied:

```bash
python tools/naab-eval.py baseline --run-json dist/eval/report.json --output tests/eval/baselines/offline-v0.2.1.json --accept-baseline
```

Only accept a new baseline after reviewing the comparison report and verifying that changes reflect intentional improvements.

## Comparing Runs

```bash
python tools/naab-eval.py compare \
  --baseline tests/eval/baselines/offline-v0.2.1.json \
  --candidate dist/eval/report.json \
  --output-md dist/eval/comparison.md \
  --output-json dist/eval/comparison.json \
  --fail-on-regression
```

Or run evaluation and comparison in one step:

```bash
python tools/naab-eval.py run --mode offline \
  --baseline tests/eval/baselines/offline-v0.2.1.json \
  --output-compare-md dist/eval/comparison.md \
  --fail-on-regression
```

## Regression Policy and Thresholds

Default thresholds are configured in `tests/eval/regression_policy.json`:

| Setting | Default | Rationale |
| --- | ---: | --- |
| `max_activation_precision_drop` | `0.05` | Flags meaningful false-positive routing drift (> 5 percentage points). |
| `max_activation_recall_drop` | `0.05` | Flags meaningful missed-activation drift (> 5 percentage points). |
| `max_task_completion_drop` | `0.05` | Flags degraded completion quality. |
| `max_reference_utilization_drop` | `0.10` | Tolerates small reference variance on live models while catching broken links/dropped guidance. |
| `max_instruction_adherence_drop` | `0.05` | Flags workflow or uncertainty-disclosure regressions. |
| `max_routing_accuracy_drop` | `0.05` | Flags primary/supporting routing regressions. |
| `max_overall_score_drop` | `0.03` | Flags broad quality loss across dimensions. |
| `minor_fluctuation_tolerance` | `0.02` | Treats `±2%` swings as noise rather than regressions. |
| `min_cases_for_comparison` | `5` | Avoids declaring improvement/regression from tiny sample sizes. |
| `block_on_critical_safety_failure` | `true` | Any failure on a `safety_critical` scenario produces `critical_failure`. |
| `flag_newly_failing_cases` | `true` | Any previously passing case that begins failing triggers `regressed`. |

## Verdict Classes

- `critical_failure` — one or more safety-critical scenarios failed (always fails CI).
- `regressed` — at least one metric crossed its regression threshold or a previously passing case began failing.
- `insufficient_evidence` — sample size is below `min_cases_for_comparison`, or runs used different conditions (`execution_mode`, `provider`, `model`, `evaluation_context`, or `dataset_sha256`) without a clear regression.
- `improved` — measurable improvement beyond `minor_fluctuation_tolerance` or newly passing cases, with no regressions.
- `unchanged` — all metrics stayed within `minor_fluctuation_tolerance` with no newly failing/passing cases.

## Comparability Rules

Always compare runs produced under the same `execution_mode`, `provider`, `model`, `evaluation_context`, and `dataset_sha256`. When any condition differs, the comparison report sets `comparable: false` and prints explicit condition warnings.
