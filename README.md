# Sector Rotation Engine

**v0.2.1 · Open-source quantitative sector rotation and relative strength engine for Indian stock markets.**

A transparent, dependency-free Python research workspace for comparing market indices, primary industries and overlapping investment themes. Built for developers, students and independent researchers who need reproducible calculations rather than black-box scores.

![Synthetic circular rotation radar: 81 numbered industry groups with relative-strength and momentum trails](docs/rotation-radar.svg)

> This preview and the default dashboard use **fictional companies, prices and volumes**. The radial map measures changing relative returns; it cannot identify rupee flows or institutional transactions.

## Quick start (Python 3.10+)

```bash
git clone https://github.com/jaiminpatel1001-bot/Sector-Rotation-Engine.git
cd Sector-Rotation-Engine
python rotation.py
```

Open `output/dashboard.html` in your browser, or double-click `run_demo.bat` on Windows. Everything runs locally; no API key, subscription, external JavaScript, or server is necessary. To run the original 8-sector v0.1 demo instead, use `python engine.py --out output/v01`.

## What's in v0.2

| Feature | Implementation |
|---|---|
| Industry universe | 81 custom groups: 77 mutually exclusive primary groups, four optional overlapping themes, nine categories |
| Market overview | Six separate Nifty 50, Nifty 500, Bank Nifty, Midcap 150, Smallcap 250 and Microcap 250 charts |
| Returns | 1D, 1W, 1M, 3M, 6M, 1Y aligned trading-session returns |
| Relative strength | Benchmark-relative returns; independent group price-index and benchmark-ratio charts |
| Rotation radar | Circular 81-group map with phase colours, directional five-session trails, clickable group charts and group highlight |
| Leadership migration | Phase transition matrix and mean category momentum; price-based rotation proxy, not cash flow |
| Breadth | Percentage of eligible constituents above 20/50/200-session simple moving averages |
| Volume | Median current volume divided by previous 20-session average; share of valid-volume constituents at or above 1.5x |
| Stock leadership | Up to five constituents ranked by 63-session relative return |
| History | Daily relative strength, change and phase history within a 253-session window |
| Dashboard | Offline browser dashboard: group search, category/kind/phase filters, sortable rankings, individual charts |
| Exports | Rankings, leaders, market overview, rotation history and excluded-constituent CSV files |
| Coverage controls | Missing histories excluded, minimum coverage and minimum member thresholds; no fabricated fill values |

## Independent stock classification (v0.2.1)

Build your own stock-to-industry mappings using business activity and revenue evidence. The local classifier covers all 81 groups, produces unapproved suggestions, requires a documented manual review for every included stock, and exports a private audit trail. It does not scrape or ship an external membership list. See [classification workflow](docs/classification.md) and [public data policy](DATA_POLICY.md).

## Run with your own data

```bash
python rotation.py --prices private_data/prices.csv --memberships private_data/memberships.csv --benchmark NIFTY500 --out research
```

See [Data format and provider integration](docs/data-guide.md). The engine accepts user-authorized historical closing prices and optional share volume. It does not fetch or redistribute exchange/broker feeds. No actual constituent list is bundled; generate the membership CSV using the evidence-first classifier and a validated mapping and the [81-group catalog](data/industry_groups.csv). Index identifiers are documented in the data guide.

Every input stock must have one primary group; add optional theme tags separately. Themes are ranked separately, so they do not inflate aggregate primary-sector counts. Use consistent split/dividend adjustment conventions and dates. No live broker API or order execution is implemented.

## How the radar works

- Each numbered dot represents one group; its angle stays fixed.
- The dashed middle ring is zero 21-session relative return. Outer = benchmark outperformance; inner = underperformance.
- Colour shows the four relative-strength/momentum phases.
- The hollow historical dot and arrow show the same group's relative-strength movement over five sessions, **not money transferred between groups**.
- Select a group for its details and price/ratio charts. The transition matrix counts primary industries shifting phases.

Read [Methodology](docs/methodology.md) for definitions, thresholds and caveats.

## Test and contribute

```bash
python -m unittest discover -s tests -v
```

The repository includes a GitHub Actions workflow for Python 3.10 and 3.12; it checks the original and new engines. Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), and the [roadmap](docs/roadmap.md). Report missing groups, data-quality issues, calculation discrepancies or accessibility problems through GitHub issues, with a small reproducible artificial example.

Original code and documentation licensed under [MIT](LICENSE); no third-party data rights are granted. See [data policy](DATA_POLICY.md). Independently developed; not endorsed by NSE or any broker. No trading recommendations, promised returns, or measured institutional money flow. This is research software and historical group membership/data-provider validation remains future work.
