# Sector Rotation Engine

Open-source quantitative sector rotation and relative strength engine for Indian stock markets. A dependency-free Python starter with a browser dashboard and CSV output.

## Quick start (Python 3.10+)

```bash
python engine.py
python -m unittest discover -s tests -v
```

Open `output/dashboard.html` in a browser. Windows users may also double-click `run_demo.bat`. Demo data is synthetic, not actual NSE prices.

## Your own data

Supply a UTF-8 CSV with one positive closing value per symbol and trading date:

```csv
date,symbol,close
2026-01-01,NIFTY500,1000
2026-01-01,NIFTY IT,1000
```

Use at least 64 trading sessions, aligned to the benchmark's calendar. For real-world comparisons, use consistently adjusted or total-return series as appropriate. Keep the data within the permissions of your provider; no licensed exchange/broker data is bundled.

```bash
python engine.py --input my_prices.csv --benchmark NIFTY500 --sectors "NIFTY IT" "NIFTY BANK" --out research
```

Omit `--sectors` to rank all non-benchmark series in the input. Additional benchmark indices may be analyzed in separate runs. Index names are user-defined; the starter does not ship an official NSE universe or constituent mapping.

## Methodology

- 1D/1W/1M/3M = 1/5/21/63 trading-session close-to-close percentage returns.
- Relative return = 100 × (sector gross return / benchmark gross return − 1).
- Strength = 21-session relative return; momentum = change in strength over five sessions, in percentage points.
- Leading (strength ≥ 0, momentum ≥ 0), Weakening (strength ≥ 0, momentum < 0), Improving (strength < 0, momentum ≥ 0), Lagging (both < 0). These are custom research quadrants, not the proprietary RRG methodology.
- Ranking = 20% weekly + 40% monthly + 40% quarterly relative return. Weights are initial heuristics, not empirically optimized.
- Incomplete series are excluded and reported, not forward-filled. Latest date is the latest benchmark session in the input.

## Roadmap

1. Validated Nifty 50, Nifty 500, Bank Nifty, midcap, smallcap and microcap overview charts.
2. Configurable expanded sector/industry universe (target: 81 groups, subject to a validated taxonomy and data rights).
3. Provider adapters for permitted broker APIs; user-owned credentials and rate limits. Do not commit credentials or redistributable-restricted data.
4. Historical rotation trails, constituent breadth, stock leadership, and optional volume analytics. Volume is not proof of institutional accumulation.
5. Walk-forward validation, timestamped universe membership, transaction cost models, and optional alerting.

No live API, institutional flow feed, stock recommendations, execution or backtested alpha claims are included in v0.1. This is research software, not financial advice.

## Contributions

Issues and pull requests are welcome. Include tests for calculations and never submit API credentials, personal information or restricted market data. Licensed under MIT; see LICENSE. The name does not imply affiliation with NSE or any broker.
