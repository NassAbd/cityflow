# Historical benchmark results

**The fixed workflow B matched both agentic workflows on the 20 final requests.** Each returned 15 valid plans, handled four of five requests requiring a refusal or clarification, and solved all 12 cases that required extra information. B made one model call per mission. C averaged 5.50 calls and D averaged 2.05.

All three missed F18. The shared extraction turned one dance performance into two goals and added a 60-minute minimum. The guard stopped the mission before the conflicting schedules could be examined. This counted as a failure even though the system avoided confirming an unsupported event.

## Reproduce the tables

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

| Included data | Original internal report | Transformation |
|---|---|---|
| [Phase 0.1](../datasets/phase-0.1.csv) | `cityflow-phase0.1/reports/benchmark.csv` | 60 measurements, LF line endings |
| [Phase 0.2](../datasets/phase-0.2.csv) | `cityflow-phase0.2/reports/benchmark.csv` | 120 measurements, free-text reason and trigger removed, LF line endings |

SHA-256 of the included files, in the same order as the table.

```text
484582809fc82a6b099847810c73a24b809ae9c3a7927bbe44dfe5095fdc7877  datasets/phase-0.1.csv
02ba469faea57f94c77228eeaf6c7e1015569687a6d37ff0b8f3e476b2c1f333  datasets/phase-0.2.csv
```
