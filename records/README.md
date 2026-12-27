# CityFlow evidence archive

All captures date from **26 December 2026 UTC**. The requested outings take place in January or February 2027, in Europe/Paris local time. Each plan reflects the information available at capture time. Check the linked municipal event pages before travelling. No booking was made and no ticket availability was established.

## Data attribution

- **Events and venues.** Direction de la Communication, Ville de Paris, [Que Faire à Paris ? — Évènements et activités](https://opendata.paris.fr/explore/dataset/que-faire-a-paris-/information/), [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The municipal database portions of this archive remain under ODbL 1.0. CityFlow filtered the records by date and Paris postcode, retained selected fields, split occurrences into sessions and flagged possible admission restrictions. Each retained event URL points to its municipal listing. Individual page content remains subject to [Paris.fr terms](https://www.paris.fr/pages/mentions-legales-235).
- **Walking routes and address lookup.** IGN Géoplateforme supplied pedestrian durations and distances using [IGN BD TOPO®](https://www.data.gouv.fr/datasets/bd-topo-r) and geocoded Place du Châtelet using the [Base Adresse Nationale](https://www.data.gouv.fr/datasets/base-adresse-nationale). Both datasets use the [Etalab Open Licence 2.0](https://www.data.gouv.fr/pages/legal/licences/etalab-2-0). CityFlow rounds each walk up to the next whole minute and adds five minutes. The geocoding extracts omit the BAN edition. The links provide publisher metadata.
- **Model and search records.** The structured model responses came from Qwen3-30B-A3B-Instruct-2507 via Nebius Token Factory. The separate evidence check used Tavily Search. The archive retains measured usage and factual outcomes. The hosted services have their own terms.

Keep this notice, source links and licence links with copies of the archive. See [data and third-party credits](../docs/attribution.md) for publication and reuse guidance.

## Replay inputs

[Prompts](prompts.json) maps the original French requests to M1 and M3. Each directory pairs a recorded structured response and usage in `intent.json` with reduced public API responses keyed by request URL in `public.json`. Both Paris Data catalog snapshots report a last update of **2026-12-26 15:15:10 UTC**. Individual listings carry their own `updated_at` values.

| Case and requested day | Public API capture window, UTC | Coverage and graph dates | Phase 0.2 origin under `evidence/` |
| --- | --- | --- | --- |
| [M1](M1/public.json) · 6 February 2027 | 16:39:38–16:39:43 | First 300 of 338 catalogue matches, IGN graphs dated 25 and 26 December 2026 | [Intent](M1/intent.json) from `intents/M1/calls.json`, data from `missions/M1/D/public.json` |
| [M3](M3/public.json) · 29 January 2027 | 16:41:07–16:41:08 | 96 catalogue matches, IGN graph dated 26 December 2026 | [Intent](M3/intent.json) from `intents/M3/calls.json`, data from `missions/M3-R/D/public.json` |

M3 preserves the original model error. The model proposed 28 January. The initial evaluation stopped at that point. The separate M3-R diagnostic reused the response, checked the explicit date against Friday in the request and proceeded with 29 January. The current replay performs that check again. Catalogue match counts include listings later excluded during occurrence validation.

From the project root, with the locked development environment already synchronized, run the replay and calendar checks offline.

```sh
uv run --offline --locked --no-sync pytest -q tests/test_flow.py tests/test_calendar.py
```

These tests rerun local validation, planning and calendar export against the saved inputs. They require no credentials. Current execution time and calendar generation timestamps will differ. A recorded model charge belongs to the original capture.

## Live run history

The following files are frozen outcomes. Read each JSON file directly for its original request, status, tool trace, observed usage and any published plan. The start times below are UTC on 26 December 2026.

| Capture | Requested day | Outcome |
| --- | --- | --- |
| [20:32:02 standard](live-standard.json) · [ICS](live-standard.ics) | 6 February 2027 | Two activities after a second catalogue page. The live search stopped once it found a valid plan, so its first activity differs from the three-page M1 replay. |
| [20:32:17 agentic](live-agentic.json) | 23 January 2027 | Intent classified as unsupported before any tool call. |
| [20:33:24 retry](live-agentic-retry.json) and [20:33:59 bounded](live-agentic-bounded.json) | 23 January 2027 | Both attempts requested clarification after using 300 output tokens each. Neither reached event search. |
| [20:37:03 compact](live-agentic-compact.json) · [ICS](live-agentic-compact.ics) | 23 January 2027 | One exhibition after a fixed pagination step. The dynamic selector remained inactive. |
| [20:40:02 separate evidence check](evidence-check.json) | 23 January 2027 | One model decision selected Tavily Search from five allowed actions. No returned link matched the four discarded listings. All four schedules remained uncertain. The earlier plan was unchanged. |

The two archived calendars predate the expanded attribution in current exports. Their PRODID identifies the reused Phase 0.2 exporter. Current exports use the version-independent CityFlow identifier. Keep this notice with them. The live JSON summaries omit the routing graph editions and catalogue modification timestamps. Their capture times cannot establish those dates. Preserve the originals, including failed attempts. Store any new live evidence separately. The live summaries alone do not contain the full response sets required for offline replay.
