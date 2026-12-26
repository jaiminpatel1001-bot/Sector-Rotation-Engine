# Data input and integration

Keep personal, licensed or exchange-restricted datasets out of this public repository. The engine is offline and accepts files supplied on your own device. Real member assignment and adjustment quality are your responsibility.

## Closing prices CSV

```csv
date,symbol,close,volume
2026-01-01,NIFTY500,1000,
2026-01-01,NIFTY50,1000,
2026-01-01,EXAMPLE_A,100,20000
2026-01-01,EXAMPLE_B,150,12000
```

These are fictional rows illustrating the input format; 253 benchmark sessions are needed for all metrics. Dates are ISO YYYY-MM-DD, symbol identifiers must match the memberships file exactly, closes finite and positive, and optional volume non-negative. Duplicate symbol/date observations are rejected. Use consistent price adjustments, currency, session/calendar and volume convention. Never forward-fill missing constituent history. No real historical data is included.

Use these fixed identifiers for market overview, with the benchmark defaulting to NIFTY500:

| Identifier | Index |
|---|---|
| NIFTY50 | Nifty 50 |
| NIFTY500 | Nifty 500 |
| BANKNIFTY | Nifty Bank |
| NIFTYMIDCAP150 | Nifty Midcap 150 |
| NIFTYSMALLCAP250 | Nifty Smallcap 250 |
| NIFTYMICROCAP250 | Nifty Microcap 250 |

Other benchmark IDs may be selected with `--benchmark`. Missing market indices appear as unavailable.

## Membership CSV

```csv
symbol,primary_group,themes
EXAMPLE_A,14,16
EXAMPLE_B,46,55
EXAMPLE_C,19,21|25
EXAMPLE_D,28,
```

For real company assignments, use the [evidence-first classification workflow](classification.md) to generate an analyst-reviewed local mapping and provenance audit. Use IDs in [the catalog](../data/industry_groups.csv). Each stock has exactly one primary group; optional theme IDs 16, 21, 25, 55 can be separated with a vertical bar. These examples are fictional. Do not include benchmark or market indices as constituents. The 81 names are a custom universe, and actual mappings should be independently reviewed against the business activity of each company. If a company cannot be assigned reliably, omit it and document coverage rather than guessing.

## Run

```bash
python rotation.py --prices private_data/prices.csv --memberships private_data/memberships.csv --out research
```

Use `--min-members` (default 2) and `--min-coverage` (default 0.8) to adjust eligibility explicitly. Data without required benchmark history is rejected. The report renders all 81 names even if some have insufficient coverage.

## Providers

Future adapters can convert data from an authorized broker or data source into the same CSV schema. Broker-specific tokens, static IP restrictions, API endpoint availability, data entitlements, rate limits, corporate-action adjustments and redistribution restrictions must be independently checked before developing or operating an integration. The repository has no broker credentials, API adapters or licensed market data.

A safe adapter should fetch only authorized history, keep secrets in environment variables or an OS secret store, honor rate limits and retry rules, preserve timestamps and symbol mapping, and validate all records before export. This is a research engine, not an automated trading system.
