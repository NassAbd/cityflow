# Provider budgets

CityFlow runs one provider session per mission. Its local ledger starts with the reservations carried over through the end of Phase 1.1. These figures are conservative upper bounds. The usage counters in a mission describe only the requests made during that mission.

| Resource | Overall cap | Opening reservations | Opening headroom | Per mission |
| --- | ---: | ---: | ---: | ---: |
| Nebius credit value | $0.15 | $0.1053386 | $0.0446614 | Limited by available credit and reserved tokens |
| Nebius generations | 245 | 245 | 0 | 9 |
| Nebius tokens | 1,400,000 | 972,602 | 427,398 | 65,000 |
| Tavily Basic actions | 30 | 24 | 6 | 4 |

The first exhausted limit wins. The ten manual generations approved after Phase 1 have been consumed. Model and quota metadata requests are separate from generation and search usage. A reservation remains spent after a failed request, including a timeout, since the provider may already have processed it.

## Local and remote checks

Use private runtime environment variables. The [example file](../.env.example) contains placeholders and the ceiling defaults. The program never needs credentials in the browser or in a mission request.

From the project directory, check local configuration and remaining reservations without contacting either service.

```sh
uv run --locked python -c 'from src.providers import Providers; print(Providers().local_status())'
```

With a verified configuration, check the selected model and the free search quota.

```sh
uv run --locked python -c 'from src.providers import Providers; print(Providers().preflight())'
```

Each service reports its own readiness and a short explanation. A missing credential blocks that service locally. Neither check requests a generation, a search or an extraction. The local check cannot establish availability on the provider’s servers.

### Nebius Token Factory

The client uses the OpenAI SDK against the fixed Token Factory endpoint with automatic retries, redirects and environment proxies disabled. The model must appear in the authenticated model list. The session caches that check for the current credential. It uses `Qwen/Qwen3-30B-A3B-Instruct-2507` with the Phase 0.2 rates of $0.10 per million input tokens and $0.30 per million output tokens. Any configured rate change blocks inference until the reservation formula is reviewed.

The account holder must confirm that billing beyond existing credits is disabled, verify the remaining grant and its expiry, and confirm the applicable rates. The application validates that attestation locally. It cannot independently inspect payment settings. The required settings are as follows.

- `NEBIUS_API_KEY` supplies the credential to the server process.
- `NEBIUS_GRANT_ONLY=1` attests that the account cannot bill beyond the grant.
- `NEBIUS_GRANT_USD` is the current verified balance in US dollars. Only half of it can cover new reservations. With $0.15 verified, the allowable cumulative amount is the smaller of $0.15 and $0.1053386 + $0.075.
- `NEBIUS_CHECKED_AT` must be a timezone-aware ISO timestamp from the last hour. A future timestamp fails validation.
- `NEBIUS_GRANT_EXPIRES` must specify a timezone-aware expiry more than two minutes away. Use `no-expiry` only for confirmed non-expiring credits.
- `NEBIUS_INPUT_USD_PER_M` and `NEBIUS_OUTPUT_USD_PER_M` default to the two model rates above.

Before sending a request, CityFlow reserves the UTF-8 byte length of its serialized body plus 2,048 input units and the requested output allowance. This input estimate provides headroom for prompt formatting. The maximum output is 1,024 tokens per generation. The application uses integer units of $0.0000001 to account for the two rates. Tokens reported in the response contribute to `tokens_in`, `tokens_out` and the estimated `cost_usd`. Only the provider’s statement confirms an actual charge. Missing or out-of-range usage interrupts the service for that mission.

### Tavily

The server requires `TAVILY_API_KEY` and checks the account and key quotas through the usage endpoint. It accepts a free or Researcher plan with zero pay-as-you-go usage. The pay-as-you-go limit must be zero. A null limit requires the explicit `TAVILY_PAYGO_OFF=1` attestation after checking the account settings. Missing quota fields, paid plans and insufficient balances stop the request.

A quota check is cached for up to 60 seconds within a mission only if both applicable remaining quotas cover the entire 30-credit campaign. A key change or a change to the attestation invalidates this cache. Each Basic action reserves one credit, including an extraction whose reported cost can be zero. `tavily_reserved` counts these reservations and `tavily_credits` sums reported usage. Search targets paris.fr. Extraction accepts one canonical Paris municipal event page at a time.

## Per-mission limits and timeouts

The server reads these optional limits from its process environment. Each default is also the maximum. A malformed or excessive value stops that provider before network access. Set a count or token limit to zero to disable the corresponding service. Reservation counters reset for each new mission. The overall budget still applies.

| Variable | Maximum | Scope |
| --- | ---: | --- |
| `CITYFLOW_MISSION_CALLS` | 9 | Nebius generations |
| `CITYFLOW_MISSION_TOKENS` | 65,000 | Reserved input and output tokens |
| `CITYFLOW_MISSION_TAVILY` | 4 | Search and Extract combined |
| `CITYFLOW_NEBIUS_TIMEOUT` | 30 | Seconds per HTTP operation, including the model list |
| `CITYFLOW_TAVILY_TIMEOUT` | 20 | Seconds per HTTP operation, including the quota check |

Use unsigned decimal integers without grouping for counts and tokens. Timeouts accept positive fractional seconds. The clients apply them to individual network operations such as connecting or waiting for the next chunk. The elapsed time for a complete mission may be longer.

## Persistent limits and recovery

All workers must use the same project-local `.local/budget.sqlite3`. SQLite serializes reservations using an immediate transaction. It commits the generation count, token estimate and credit estimate together before sending. A failed limit check leaves all consumption counters unchanged. Configured reductions persist across restarts. The following settings can only lower the cumulative limits.

| Variable | Unit |
| --- | --- |
| `CITYFLOW_MAX_USD` | US dollars, seven fractional digits at most |
| `CITYFLOW_MAX_CALLS` | Generations |
| `CITYFLOW_MAX_TOKENS` | Reserved input and output tokens |
| `CITYFLOW_MAX_TAVILY` | Basic actions |

Keep this ledger across restarts and upgrades. Copies on independent hosts cannot share the same cumulative budget. A timeout or HTTP 429 pauses the affected service for at least 60 seconds across workers. A longer numeric Retry-After value takes precedence. The other service retains its own budget. The provider code logs no request bodies, response bodies, headers or keys. Errors sent to the caller use a bounded French explanation.

Run the offline checks with `uv run --locked pytest -q tests/test_providers.py`. The tests use isolated temporary databases and simulated responses, including an SDK transport check.

## Manual session

The original development ceiling of 235 generations was reached with six MVP calls. The account holder then approved **ten more for manual local testing**. The SQLite ceiling for generations was updated once to 245, preserving every reservation. All financial, token and Tavily caps stayed in force. Phase 1.1 subsequently used the ten generations and reserved four additional Tavily units. These end balances seed new installations. Existing personal ledgers stay local and remain authoritative. Keep the same working copy for live trials.

`make run` reads the project-root `.env` and checks generation headroom before requesting a fresh one-hour billing attestation. With the current cap it stops before any remote request. Use `make demo` to replay the recorded missions.

The optional loop controls default to five decisions and 40 tool executions per mission. Respectively, `CITYFLOW_MAX_ITERATIONS` and `CITYFLOW_MAX_TOOLS` limit these counts. Public timeouts default to 10 seconds per operation via `CITYFLOW_PARIS_TIMEOUT` and `CITYFLOW_IGN_TIMEOUT`. The client allows one to fifteen seconds. The public cache retains Paris responses for ten minutes and IGN responses for 24 hours. API credentials and user prompts are excluded from this cache. Tavily page content stays in memory during the mission. CityFlow keeps only the relevant projected facts in the mission output.
