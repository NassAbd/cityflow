# Provider accounts, usage and spending limits

The backend loads the two API keys from the project-root `.env` when you run `make run`. The app contacts providers when you submit a live mission. Demo runs and saved mission views work offline after installation. Keep keys on the server and keep the service on loopback.

## Billing responsibility

Your provider accounts determine what you can spend. For a zero-additional-spend setup, disable paid overages, automatic top-ups and automatic payments at the providers and verify the usable credit balance and expiry there. CityFlow cannot guarantee zero charges if the provider permits spending beyond available credits. A cumulative dollar limit bounds CityFlow's estimate at the configured model's reference rates. It cannot inspect invoices, grant expiry or consumption by other clients.

## Optional cumulative limits

New installations start at zero consumption. With just the two keys, each mission has bounded calls and tokens and the installation has no lifetime cap. To set a personal envelope, add any of the following settings to `.env` and restart the server. These examples are lifetime totals including historical reservations.

```dotenv
CITYFLOW_MAX_USD=0.15
CITYFLOW_MAX_TAVILY=30
CITYFLOW_TAVILY_FREE_ONLY=1
```

| Variable | Unit and effect |
| --- | --- |
| `CITYFLOW_MAX_USD` | Maximum cumulative estimated Nebius cost in USD, up to seven decimal places |
| `CITYFLOW_MAX_TAVILY` | Cumulative Tavily Basic credits reserved |
| `CITYFLOW_MAX_CALLS` | Cumulative Nebius generation attempts |
| `CITYFLOW_MAX_TOKENS` | Cumulative Nebius input and output tokens reserved |
| `CITYFLOW_TAVILY_FREE_ONLY` | Set to 1 to check the free/Researcher plan, available included quota and key limit before search or extraction. Default 0 uses the account behind the key. |

An omitted cumulative limit is unbounded. Zero blocks the corresponding resource. Invalid values stop reservations. When the free-tier check is enabled, positive pay-as-you-go usage or a positive pay-as-you-go limit blocks the request. A null overage limit does not establish a provider billing block. A quota response may be cached for up to 60 seconds when it covers the entire remaining local credit ceiling.

**Upgrading an existing installation.** Keep `.local/budget.sqlite3`. All previous reservations continue to count. The current process reads its ceilings from configuration, including when a previous release wrote experimental ceilings into SQLite. Put the limits you want to keep into `.env` before upgrading. Run a single server with that configuration and restart it after editing. Removing a limit lifts that constraint while preserving its counter. Run `make budget` from the project root for the local totals. The old hourly attestations and generation-renewal command are retired.

## Per-mission protections

| Setting | Default and maximum |
| --- | ---: |
| `CITYFLOW_MISSION_CALLS` | 9 Nebius generations |
| `CITYFLOW_MISSION_TOKENS` | 65,000 reserved tokens |
| `CITYFLOW_MISSION_TAVILY` | 4 Basic actions |
| `CITYFLOW_NEBIUS_TIMEOUT` | 30 seconds per network operation |
| `CITYFLOW_TAVILY_TIMEOUT` | 20 seconds per network operation |

The hybrid loop defaults to five decisions and 40 tool executions. Its controls are `CITYFLOW_MAX_ITERATIONS` and `CITYFLOW_MAX_TOOLS`. Repeated actions are rejected. Paris Data and IGN default to a 10-second network timeout each. The deterministic path and the conditional agent loop share public-response caching and provider retry controls.

SQLite reserves every attempt before sending it. A transaction checks the configured limits and increments all affected counters together. A failed request retains its reservation. An HTTP 429 or timeout pauses the affected provider across missions. Credit and quota refusals stop the corresponding operation and appear in the trace. There is no automatic top-up or automatic inference retry.

Nebius reservations use the serialized request size in UTF-8 bytes plus 2,048 input units and the requested output limit. The rates used for estimates are USD 0.10 per million input tokens and USD 0.30 per million output tokens for Qwen3-30B-A3B-Instruct-2507. The trace uses provider-reported token counts for the post-call estimate. The ledger reports conservative reservations. Final charges come from the provider. Tavily reserves one credit per Basic request and the mission trace shows the credits returned in the response. [Nebius model and pricing](https://nebius.com/models/Qwen/Qwen3-30B-A3B-Instruct-2507) · [Tavily usage endpoint](https://docs.tavily.com/documentation/api-reference/endpoint/usage)
