# Evaluation

**The fixed workflow B matched both agentic workflows on the 20 final requests.** Each returned 15 valid plans, handled four of five requests requiring a refusal or clarification, and solved all 12 cases that required extra information. B made one model call per mission. C averaged 5.50 calls and D averaged 2.05.

All three missed F18. The shared extraction turned one dance performance into two goals and added a 60-minute minimum. The guard stopped the mission before the conflicting schedules could be examined. This counted as a failure even though the system avoided confirming an unsupported event.

## Reproduce the synthetic benchmark tables

From the repository root, run the following command.

```sh
uv run python -m src.benchmark
```

With a synchronized environment, `uv run --offline --locked --no-sync python -m src.benchmark` works offline. The script reads two local CSV files, checks the expected case IDs and measured trials, verifies the historical Nebius token cost, and recalculates aggregates from the recorded per-mission judgments. It requires no credentials or provider requests. The underlying model decisions and the original scoring of each itinerary remain frozen. To verify the published totals, run `uv run pytest -q tests/test_benchmark.py`.

## What was compared

- **A** used a deterministic grammar and a fixed tool sequence. The grammar handled the eight templated requests in the first test set.
- **B** used one structured model extraction followed by fixed tool selection. Phase 0.2 added targeted fallback searches.
- **C** used model extraction and dynamic tool selection.
- **D** used a fixed path and called the agent when additional investigation was warranted.

Phase 0.1 used local Qwen2.5 3B Q4_K_M via Ollama for B and C. Phase 0.2 used Qwen3-30B-A3B-Instruct-2507 via Nebius Token Factory for B, C and D. The 20 regression cases T01–T20 repeat the Phase 0.1 test set. The 20 final cases F01–F20 were a separate set of free-form requests frozen before the Phase 0.2 run. The model, prompts and orchestration changed between phases. Comparisons within one phase and one set are the most informative.

| Phase and set | Arm | Tasks | Valid plans | Correct refusals or clarifications | Median ms | Model calls | Mean API cost in USD |
|---|---|---:|---:|---:|---:|---:|---:|
| 0.1 test | A | 8/20 | 6/13 | 2/7 | <1 | 0 | 0 |
| 0.1 test | B | 17/20 | 11/13 | 6/7 | 1,439.5 | 20 | 0 |
| 0.1 test | C | 17/20 | 11/13 | 6/7 | 2,245 | 61 | 0 |
| 0.2 regression | B | 18/20 | 12/13 | 6/7 | 942 | 20 | 0.000069845 |
| 0.2 regression | C | 17/20 | 11/13 | 6/7 | 1,778.5 | 69 | 0.000178880 |
| 0.2 regression | D | 18/20 | 12/13 | 6/7 | 941.5 | 20 | 0.000069845 |
| 0.2 final | B | 19/20 | 15/15 | 4/5 | 805 | 20 | 0.000069360 |
| 0.2 final | C | 19/20 | 15/15 | 4/5 | 2,368.5 | 110 | 0.000289450 |
| 0.2 final | D | 19/20 | 15/15 | 4/5 | 1,193 | 41 | 0.000132885 |

Dates, prices, event catalogs, supplementary web evidence and walking times were synthetic. Model responses were real. The 12 rescue cases deliberately made the first catalog insufficient. B used 17 simulated reads across the final set, C and D used 21 each. This benchmark consumes zero Tavily credits. It provides no estimate of the prevalence of missing data in Paris.

Task success requires an accurate interpretation plus either a verified plan or the annotated reason for refusing. The CLI reports constraints and false confirmations over confirmed plans only. Each final arm had 0 false confirmations out of 15. Evidence accuracy requires matching all expected evidence statuses for a case. Tool accuracy compares the executed set of tools. Empty cells indicate inapplicable judgments and are excluded from the corresponding denominator. An em dash marks a metric with no eligible cases.

The API cost estimate uses the recorded Phase 0.2 prices of USD 0.10 per million input tokens and USD 0.30 per million output tokens. Each arm includes the same shared extraction, so summing arm totals would count it repeatedly. Local compute and electricity are outside the API cost metric. Millisecond rounding accounts for the zero median of immediate deterministic refusals.

## Data provenance and rights

Both files contain CityFlow's own measurements and scores from 26 December 2026 UTC. They contain synthetic case IDs, categorical outcomes, boolean judgments and numeric measurements. Prompts, provider messages, event listings, personal data and private credentials are excluded. The source reports specify no separate open-data license for these benchmark exports. References to model providers identify the evaluation environment. No model weights or third-party event databases are distributed in these CSVs.

The two [local-model](../datasets/phase-0.1.csv) and [hosted-model](../datasets/phase-0.2.csv) tables contain 60 and 120 arm-level measurements respectively.

## Live trials and offline replay

The first MVP trials yielded two calendars. An unsupported request and two truncated or incomplete interpretations stopped before planning. The two successful runs used deterministic transitions. Captured inputs and failed outcomes are indexed in the [record catalogue](../records/README.md).

The next study paired Standard and Hybrid on four real requests. Both produced a calendar on A by reading another page deterministically. On E the hybrid policy made two actual Tavily decisions without confirming an additional time. No further calendars appeared. Each arm used its own real inference. Shared REST caches can affect latency. A supplementary restrictive case used a historic catalogue and a synthetic model. It is excluded from the eight live outcomes.

Run these from the repository root after installation:

```sh
uv run --locked --offline python -m src.benchmark
PYTHONPATH=. uv run --locked --offline python validation/phase1.1/replay.py
uv run --locked --offline python validation/phase1.1/audit.py
```

Replay compares decisions, final segments and calendars with recorded outputs. The audit reconciles trace metrics with recorded per-mission reservation deltas and historical UI readouts. It rewrites [results.csv](../validation/phase1.1/results.csv) deterministically. Absolute account totals have been removed from the public inputs. The paired requests and expected constraints are in [cases.json](../validation/phase1.1/cases.json).

## First documented autonomous recovery

A subsequent personal live mission succeeded after the model chose the second catalogue page. The first page supplied the literary event. The jazz session needed for the eventual itinerary came from the second. The independent validator accepted the plan and all five exported intervals matched the original trace. The orange validation indicator preserves the first failed solver attempt. The final validation step succeeded.

The [published trace extract](../records/recovery.json) contains selected operational fields and source links. The screenshots in the README use the original read-only archive. This is a retrospective case study. The full personal archive stays local and there was no paired Standard run on that request.
