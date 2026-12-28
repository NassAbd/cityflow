# CityFlow — Hybrid Agentic Planning & Observability

CityFlow turns a French-language request into a verified walking itinerary in Paris. It plans one or two free cultural activities, starts and ends at Châtelet, and exports a calendar only after checking the whole route. When the evidence falls short, the planner can investigate or explain why it stopped.

## Preview

**A recorded live itinerary.** Two activities, three walks and a return to Châtelet at 21:23. The screenshots show the original mission in read-only view.

[![CityFlow itinerary with the jazz session, literary event, walking legs and execution summary](docs/images/planner.png)](docs/images/planner.png)

**Inside the recovery.** The trace records the unsuccessful first solve, Nebius’s choice to fetch another page and the final calendar export.

[![Execution timeline with the model-selected action expanded](docs/images/timeline.png)](docs/images/timeline.png)

[Inspect the evidence panel](docs/images/evidence.png) · [Read the selected trace fields](records/recovery.json)

## Key features

- **Intent understanding.** Nebius produces structured intent. Pydantic and semantic checks anchor dates, times, goals and scope to the request.
- **Hybrid planning.** A deterministic solver tries the verified candidates first. A bounded fallback gives Nebius a dynamic choice of relevant tools when multiple actions could repair a gap.
- **Real-world evidence.** Paris Data supplies event occurrences, IGN supplies walking estimates and targeted Tavily lookups can corroborate an official listing. Unknown access, prices or ambiguous hours can disqualify an activity.
- **Observable execution.** Inspect tool inputs, decisions, evidence, errors, timing, tokens and estimated cost. A private local snapshot preserves completed live missions for later viewing.
- **Cost controls and calendar export.** Per-mission limits and optional cumulative budgets bound API use. A separate validator checks activity identity, hours, budget, walks and return time before generating an ICS file.

## Architecture

```mermaid
flowchart TD
    U[User request] --> N[Nebius structured intent]
    N --> I{Contract and scope valid?}
    I -->|No| X[Clarification or explained refusal]
    I -->|Yes| P[Paris Data catalogue]
    P --> V[Verify individual occurrences]
    V --> R[IGN walking routes and deterministic solver]
    R -->|Feasible| A[Independent plan validation]
    R -->|Gap or impasse| F{Useful action within limits?}
    F -->|None| X
    F -->|One| T[Run allowed tool]
    F -->|Several| M[Nebius function choice]
    M -->|Stop| X
    M -->|Validated arguments| T
    T -->|Next page or alternate candidates| P
    T -->|Tavily Search or Extract| V
    T -->|Recalculate| R
    A -->|Pass| C[Calendar export and ICS readback]
    A -->|Fail| X
    N -.-> O[Execution trace and evidence panel]
    R -.-> O
    M -.-> O
    T -.-> O
    A -.-> O
    C -.-> O
```

## Agentic execution example

In the first documented end-to-end live recovery, the first 100 catalogue listings yielded 40 matching sessions and three eligible candidates. The solver could not fit two activities into the requested day. Nebius could fetch page two, inspect an official event page or stop. It chose `next_page(2)`.

Page two added 23 matching sessions, including the jazz master class needed to pair with a literary event on page one. Two more route calculations produced a feasible itinerary. Independent validation succeeded and the exporter read back five calendar entries. The initial solver warning is preserved in the timeline.

| Original wall time | Nebius calls | Tool calls | Tokens | Estimated inference cost | Tavily credits |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 3.08 s | 2 | 11 | 865 | USD 0.0001039 | 0 |

This mission demonstrates successful model-selected pagination. Its comparative advantage is unmeasured because the same request had no paired fixed-workflow run. [Mission evidence](records/recovery.json)

## Quick start

Install Git, Make, uv and Node.js 24 with npm. The Python project uses Python 3.13. The first launch installs locked dependencies and builds the frontend.

```sh
git clone https://github.com/NassAbd/cityflow.git
cd cityflow
cp .env.example .env
```

Enter your two keys in the local `.env` file:

```dotenv
NEBIUS_API_KEY=
TAVILY_API_KEY=
```

Run `make run`, open [CityFlow on localhost](http://127.0.0.1:8000), select **En direct** and submit a future date and time window. For example, “Samedi prochain, je souhaite visiter une exposition gratuite. Je pars de Châtelet à 10 h et je veux y revenir à pied avant 18 h.”

**Key-free demo.** From the cloned directory, run `make demo` and choose one of the recorded requests. The demo recomputes the itinerary locally from captured responses. A saved live mission opens a read-only snapshot of its original execution. [Demo data and provenance](records/README.md)

## Tech stack

Python, FastAPI, Pydantic, SQLite, the OpenAI-compatible Nebius client, HTTPX and icalendar power the backend. React, TypeScript, Vite and Tailwind CSS power the interface. Pytest, Vitest and Playwright check the planning rules and browser experience.

## Evaluation

On 20 frozen synthetic tasks using real Nebius inference, the fixed, fully agentic and hybrid policies each succeeded on **19/20**. They used 20, 110 and 41 model calls respectively. On four paired real requests, the fixed and hybrid policies produced the same single successful itinerary. The subsequent live recovery above came from a separate request. The product uses one hybrid workflow so straightforward missions can finish on the deterministic path and genuine gaps can trigger investigation.

Run `make install` and `make test` to reproduce the checks, benchmark aggregates and eight historical mission replays. Browser tests require Google Chrome. The evaluation uses local recordings and fixtures. [Methods, failures and detailed results](docs/evaluation.md)

## Limitations

The supported outing is a free, adult-compatible activity in Paris with no mandatory booking. Seat availability remains unknown. Official listings can change and estimated walking times include a five-minute margin. Searches inspect bounded batches and cannot establish that every possible itinerary has been exhausted. Confirm time-sensitive details on the linked official pages.

Each installation tracks its own reservations. Actual charges depend on provider billing settings. Configure provider-side spending controls for a zero-additional-spend account. [Optional budgets](docs/budgets.md)

## License & data attribution

The application is available for authorized local evaluation under its [license](LICENSE). Paris event data remain under ODbL 1.0. IGN BD TOPO® and Base Adresse Nationale data use the Etalab Open Licence 2.0. Font and icon notices accompany the frontend. [Source credits and reuse terms](docs/attribution.md)
