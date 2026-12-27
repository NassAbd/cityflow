# CityFlow — Hybrid Agentic Planning & Observability

**A local Paris itinerary planner with an inspectable decision process.** Ask in French for one or two free cultural activities. CityFlow checks the published sessions, estimates walks from Place du Châtelet and back, and exports a calendar only after a separate validator accepts the entire plan.

> Samedi 6 février 2027, je veux faire deux activités culturelles gratuites à Paris. Je pars de Châtelet à 9 h et j’y reviens au plus tard à 22 h. Je marche uniquement. Au moins 30 minutes par activité.

![CityFlow planner showing a recorded Paris walk and its execution metrics](docs/planner.png)

An event listing may cover several months. A session can have a conflicting UTC offset. A free event can require registration. CityFlow treats each of these as an evidence problem. When checks fail, it reports the unresolved constraint or requests clarification. It never books a ticket.

[Mobile view](docs/mobile.png) · [Evidence inspector](docs/evidence.png) · [Live validation](docs/validation.md) · [Benchmarks](docs/benchmarks.md) · [Data credits](docs/attribution.md)

## Run the demo

Use [uv](https://docs.astral.sh/uv/), Python 3.13 and Node.js 24.14.0 with npm. Both dependency trees are locked. Run from this directory. The first installation needs a network connection. The demo itself needs no keys, account, model download or external requests.

```sh
make demo
```

Open [127.0.0.1:8000](http://127.0.0.1:8000). Use a single backend process. For UI development, run `npm run dev` in `web/` with the backend on port 8000. Vite proxies local API calls.

### Two-minute walkthrough

1. **Planificateur** opens an offline replay. Inspect the free time between walks, open a municipal listing and download the five-entry ICS. Following an external source link requires internet access.
2. **Séance vérifiée** opens the underlying facts. Compare the explicit local session against the inconsistent raw offset. Check the separate unknown seat count.
3. **Observabilité** shows the actual steps and their local execution times. Expand a tool for its arguments. Open **Choix d’outil enregistré** to inspect a separate real Nebius decision and its unsuccessful Tavily search.
4. **Comparer** waits for an explicit click before running the other policy on the same input. A second live run requires an extra confirmation.
5. Under **Exemples**, select the concert and generate again. Its recorded model output was one day early. The validator uses the explicit date and weekday in the request.

The two offline examples use [recorded inputs](records/README.md) from 26 December 2026. Replaying a case recomputes validation, routing lookups, planning and export locally. Offline durations exclude network latency. The UI shows stored model usage separately. Changing the text requires live mode. No replay is presented as current availability.

## Run a live mission

Stop the demo with Ctrl-C. The backend reads `.env` in the project root. On a new installation, create it once and enter your keys in a local editor. Keep the existing file when upgrading.

```sh
(umask 077 && cp -n .env.example .env)
chmod 600 .env
```

Fill in the two values in `.env`. These are the only required settings.

```dotenv
NEBIUS_API_KEY=
TAVILY_API_KEY=
```

```sh
make run
```

Make installs the locked dependencies and builds the frontend as needed. Startup runs without prompts or provider requests. Open [CityFlow](http://127.0.0.1:8000), select **Démo hors ligne → En direct**, choose **Standard** or **Agentique**, then submit your French request. Include a future date and a walking window from and back to Châtelet. If the port is occupied, use `CITYFLOW_PORT=8001 make run`.

Each installation tracks its own usage. Per-mission limits apply by default. You can set optional cumulative limits in `.env` and inspect reservations with `make budget`. **Provider accounts control billing. CityFlow cannot guarantee zero charges when a provider allows spending beyond prepaid credits or the free quota.** [Budget settings and upgrade behavior](docs/budgets.md)

Completed live missions, including unsuccessful searches, are saved privately under `.local/missions/<id>/`. The JSON contains the structured result, evidence, tool decisions, timestamps and usage. Successful exports include `plan.ics`. The original request text, keys, headers and raw provider exchanges are excluded from the archive format. Submit only non-personal outing requests. To prepare screenshots later, open **Ouvrir la mission enregistrée** or visit `http://127.0.0.1:8000/?mission=<id>` with either server running. The read-only view works after restart and issues no provider calls. Set `CITYFLOW_RECORD_LIVE=0` to opt out. Saved missions remain local until you remove them.

## Architecture

Python 3.13, FastAPI and Pydantic handle requests. The OpenAI-compatible SDK calls Qwen3-30B-A3B-Instruct-2507 on Nebius Token Factory. HTTPX reads Paris Data, IGN Géoplateforme and Tavily. SQLite holds the reservation ledger and the public response cache. Python enumerates the small set of possible itineraries. The icalendar library writes and parses the export. React, TypeScript, Vite and Tailwind CSS render a French UI with local fonts and original vector illustrations.

### Standard · B

```mermaid
flowchart TD
  A[French request] --> B[Scope, dates and explicit constraints]
  B --> C[Nebius structured interpretation]
  C --> D{Pydantic and semantic checks}
  D -->|Ambiguous or unsupported| R[Explain or clarify]
  D -->|Accepted| E[Paris Data session candidates]
  E --> F[Verify location, access, time, audience and price]
  F --> G[IGN pedestrian routes and solver]
  G --> H{Complete candidate plan?}
  H -->|No| I{Useful fixed fallback left?}
  I -->|Yes| J[Page, alternate batch or targeted Tavily check]
  J --> F
  I -->|No| R
  H -->|Yes| K[Independent proof and schedule audit]
  K -->|Pass| L[Create and reparse ICS]
  K -->|Fail| R
```

A constrained JSON response classifies support and proposes the day, time window and goals. The French parser narrows allowed values before inference, anchors hard fields to the request and reports corrected fields. The model can flag ambiguity. Explicit time, scope and budget checks remain authoritative. The parser supports a limited vocabulary. This is a joint model-and-rules system.

### Agentic · D, experimental

```mermaid
flowchart TD
  A[Shared initial workflow] --> B{Feasible candidate?}
  B -->|Yes| V[Same independent audit and ICS gate]
  B -->|No| C[Build legal actions from remaining gaps]
  C --> D{Useful transitions within budget}
  D -->|None| E[Report unresolved constraints]
  D -->|One| F[Apply rule without model call]
  D -->|Several| G[Nebius function choice or stop]
  G -->|Stop| E
  G -->|Action| H[Validate name and exact target]
  H -->|Invalid| C
  H -->|Allowed| I[Execute bounded tool]
  F --> I
  I --> J[Project facts, recheck evidence and solve if possible]
  J --> B
```

[Policy](src/agent/policy.py) builds JSON function schemas from a finite set of actions. Each target is an enum of known IDs, batches, pages or supported themes. A single permitted transition is automatic. A genuine choice can use recent structured observations, try a different batch, look up an official page or stop. Raw web instructions, arbitrary URLs, changes to constraints and direct calendar writes are outside the function interface. Repeated actions, two invalid choices, iteration limits and resource reservations bound the loop.

[Session checks](src/tools/inputs.py) use individual occurrences. [Corroboration](src/tools/corroborate.py) accepts a relevant official fact only after identity and session checks. The map of allowed sources excludes events added solely through web search. [Planning](src/validation/solver.py) rounds each IGN duration up to a minute and adds five minutes. [Independent validation](src/validation/plan.py) checks identities, times, walk durations, order, cost and return against the contract. A strict “avant 20 h” excludes exactly 20:00. Live departures must still be in the future.

## Observability

![Backend timeline with a Paris Data request expanded](docs/observability.png)

The browser submits a local job, polls its typed snapshot and downloads a calendar only on success. A timeline records the actual operation, allowed alternatives, argument checks, evidence gaps, results, errors and duration. It exposes operational reasons without private model reasoning. Jobs expire after one hour on access. The server keeps at most 100 jobs and runs at most three at once.

| Endpoint | Purpose |
| --- | --- |
| `GET /api/config` | Local provider eligibility, examples and a separate archived diagnostic |
| `POST /api/missions` | Submit `prompt`, `mode` and `origin` with `X-CityFlow: 1` |
| `GET /api/missions/{id}` | Progress, final status, traces, evidence and usage |
| `GET /api/missions/{id}/calendar` | Download a validated calendar while the job remains available |

SQLite reserves token, cost, request and search allowances before sending a request. Concurrent requests share the same transaction boundary. Failed attempts retain their reservations. The UI separates estimated Nebius cost, reported Tavily credits and reserved credits. Public responses have finite cache lifetimes. Provider timeouts and rate limits fail closed.

## Why Standard is the default

In the Phase 0.2 frozen evaluation, all three approaches completed **19 of 20** tasks. B used 20 model calls, D used 41 and the fully agentic C used 110. Their median times were 805, 1,193 and 2,368.5 ms respectively. The model calls were real. The task environment was synthetic. The earlier local Qwen2.5 3B experiment used different hardware and prompts.

The MVP produced two real plans with calendars. Neither needed a model-selected fallback. The separate tool-choice trial found no additional verified time. The [full record](docs/validation.md) includes unsuccessful attempts. There is no measured quality advantage for D.

![Explicit comparison on the same recorded inputs](docs/comparison.png)

## Reproduce the checks

After building the frontend, run these from the project root. Browser tests use an installed Google Chrome and launch a separate local server on port 8765. They block live submissions. The benchmark command recomputes aggregates from frozen measurements and makes no provider calls.

```sh
make test
```

## Evidence by phase

| Study | Evidence included |
| --- | --- |
| [Feasibility](docs/history/phase-0.md) | Municipal session coverage, winter offset anomaly, IGN walking routes |
| [Agentic benchmark](docs/history/phase-0.1.md) and [hybrid validation](docs/history/hybrid-decision.md) | Historical decision reports and [reproducible benchmark tables](docs/benchmarks.md) |
| [MVP integration](docs/validation.md) | Real successful plans, captured inputs and validator checks |
| [Paired live missions](validation/phase1.1/README.md) | Eight runs on four requests, individual traces, screenshots, two calendars and the offline replay |

In the final paired trials, both policies produced the same itinerary on A. On E, Nebius selected two successive Tavily tools. Neither returned sufficient evidence for a new calendar. Standard remains the default. Historical reports describe their original environments. All runtime code, replay inputs, tests and locked dependencies used by this release are in this repository.

Release validation runs locally with `make test`. Install Google Chrome for the desktop and mobile-viewport browser checks. The private release uses local checks only.

## Boundaries and attribution

One or two adult-compatible, free, in-person cultural activities in Paris. No mandatory booking, purchases, accounts, bike routes or public transit. The search inspects bounded batches. A refusal describes the checked sample. Free access does not establish available seats. A route is an estimate. Verify the official pages again before leaving. Keep this single-user application on loopback.

Events come from [Que Faire à Paris ?](https://opendata.paris.fr/explore/dataset/que-faire-a-paris-/information/) by Ville de Paris under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). IGN routes use [BD TOPO®](https://www.data.gouv.fr/datasets/bd-topo-r) and geocoding uses the [Base Adresse Nationale](https://www.data.gouv.fr/datasets/base-adresse-nationale) under the [Open Licence 2.0](https://www.data.gouv.fr/pages/legal/licences/etalab-2-0). See [source dates and reuse obligations](docs/attribution.md) and [bundled font and icon licences](web/public/licenses.txt).
