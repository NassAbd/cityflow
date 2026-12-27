# Phase 1 implementation and validation

**Decision on 26 December 2026 — ship the local portfolio demo with Standard selected.** Keep Agentic as an opt-in comparison. Two live requests reached calendar export. Both were solved with one structured model call and deterministic pagination. A separate authentic function choice tested the fallback. No additional event time was established. These observations cannot establish a quality benefit for a more autonomous policy.

## Live trials

All runs used Qwen/Qwen3-30B-A3B-Instruct-2507 through Nebius Token Factory. The first five calls went through the local FastAPI mission API with real provider access. The sixth was an isolated tool-selection test. The two successful plans used Paris Data and IGN with shared caching. Only the diagnostic used Tavily Search in Phase 1. Extract was exercised with controlled responses in this version. All five mission outcomes, including intermediate schema revisions, are preserved.

| Evidence | Outcome | ms | LLM | Tool steps | Input / output tokens | Estimated USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [Standard](../records/live-standard.json) | Two sessions and [calendar](../records/live-standard.ics) | 3,425 | 1 | 10 | 308 / 167 | 0.0000809 |
| [Agentic, first](../records/live-agentic.json) | Incorrect scope rejection | 1,171 | 1 | 0 | 292 / 166 | 0.0000790 |
| [Same request, retry](../records/live-agentic-retry.json) | Clarification at output limit | 1,548 | 1 | 0 | 348 / 300 | 0.0001248 |
| [Bounded variant](../records/live-agentic-bounded.json) | Clarification at output limit | 1,539 | 1 | 0 | 348 / 300 | 0.0001248 |
| [Compact contract](../records/live-agentic-compact.json) | Exhibition and [calendar](../records/live-agentic-compact.ics) | 2,171 | 1 | 9 | 197 / 65 | 0.0000392 |
| [Isolated tool choice](../records/evidence-check.json) | One Tavily Search, no matching listing | 1,768 | 1 | 3 | 549 / 22 | 0.0000615 |

Tool steps count logical tool invocations and include cached reads. They exclude validation, model requests and provider metadata probes. The diagnostic included two cached catalogue page reads and one new web search. Tool selection took 406 ms and the search took 799 ms. The same exhibition request was retained throughout the four attempts. The live trials used different prompts and contract versions across modes. Do not rank the modes by these durations.

### The two plans

- **6 February 2027, 09:00 to 22:00** · Two free cultural activities with at least 30 minutes per activity. The live planner returned *Plume à la page, spécial « Prix des lecteurs et lectrices »* from 10:30 to 12:00 and *Une journée à Versailles* from 16:00 to 17:30 in Paris. It estimated a return to Châtelet at 18:09. The similarly named offline case has a different first session because its saved catalogue spanned an additional page.
- **23 January 2027, 10:00 to 20:00** · A free exhibition. The compact schema returned 65 output tokens. *Vernissage d’exposition « La Ville » – restitution de résidence artistique* ran in the published 17:00–18:00 window. Estimated return was 19:13. Both plans had zero activity and walking costs. These are published sessions, with no promise of admission.

The separate investigation considered four records whose explicit local time was missing or insufficient. Nebius could choose one of four official extractions or a targeted search. It selected Search. No exact official URL matched. The four schedules remained unknown. The investigation did not modify the successful plan.

## Budget reconciliation

Nebius reported **2,042 input tokens and 1,020 output tokens** for six generations. At the validated rates of $0.10 and $0.30 per million, this represents **$0.0005102** in existing credits. The conservative reservation increased by $0.0031979 and 28,739 token units. These are upper-bound allowances. They do not measure actual charges. Tavily reported one credit. One local unit was reserved. The remote monthly counter was never treated as proof of unused allowance.

The owner confirmed existing credit coverage and disabled automatic billing. No subscription, deployment or new funds were used. Additional spending was **€0** under those controls. No independent billing statement was retrieved.

| Cumulative resource | Start of trials | End of trials | Ceiling at handover |
| --- | ---: | ---: | ---: |
| Generations | 229 | 235 | 245 |
| Reserved tokens | 903,651 | 932,390 | 1,400,000 |
| Reserved USD | 0.0975915 | 0.1007894 | 0.15 |
| Tavily units | 19 | 20 | 30 |

After the 235th call, the owner explicitly approved ten more generations for local manual use. All ten remained at handover. The [ledger rules](budgets.md) prevent automatic reset on restart.

## Validation coverage

| Check | Result |
| --- | --- |
| Python | 241 pytest cases passed, including frozen evidence and calendar reconciliation |
| Static analysis | ty, Ruff, TypeScript strict mode and ESLint passed |
| UI | Two Vitest checks and six Chrome integration tests passed |
| Delivery | Vite production build succeeded. Desktop and mobile reviewed, including widths from 320 to 1440 px |
| Historical analysis | Rebuilt [benchmark tables](benchmarks.md) from frozen scores without new inference |

Run `uv run --locked --offline pytest -q tests/test_archive.py` to check the totals and reread the eight live calendar entries against their captured segments. The two [offline inputs](../records/README.md) run through both policies and prove fast-path non-activation. Controlled tests cover multiple tool choices, a failed search followed by extraction, contradictions, injected text, invalid arguments, API errors, HTTP 429, concurrent reservations, expiry and stopping limits. Synthetic recovery measures the program’s behavior with controlled facts. No live adaptive recovery was observed.

## Remaining limits

- The final compact contract succeeded live on one exhibition. The standard two-event live capture predates this change. Additional French phrasing checks, strict return boundaries, provenance and UI adjustments were subsequently tested offline. No further inference was run against the manual allowance.
- The parser supports French cultural outings, concerts, exhibitions, workshops and dance. Venue, genre, walking limits and other requirements outside this contract may need clarification. Arbitrary natural language cannot be exhaustively validated.
- Municipal records and routing times can change. Searches use bounded batches and may miss a feasible combination. No direct ticket inventory, guaranteed opening status or booking capability is available.
- Source records are never allowed to set tools, destinations or prices directly. The app relies on explicit evidence. Incomplete evidence reduces recall.
- The local proof of concept assumes one trusted operating-system user. Before considering a public service, design identity, quota isolation and a privacy review. Keep any future evaluation focused on genuinely unresolved evidence gaps.
