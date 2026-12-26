# Research methodology

## Universe and calendar

The 81 groups in `data/industry_groups.csv` are a custom research taxonomy, not a set of official NSE indices. It has 77 primary industries and four overlapping themes (16, 21, 25, 55). Theme baskets may include multiple primary industries; primary and thematic ranks are separate. Market overview indices are separate from these groups.

The latest 253 available benchmark sessions form the comparison calendar. Missing benchmark dates are not guessed; use a reliable exchange-session calendar. All eligible constituents must contain a valid positive closing value on every selected date. Default group eligibility: at least two aligned members and 80% of mapped members. Insufficient groups are shown as unavailable, not zero. A shorter supplied history produces unavailable longer-window metrics. Counts and excluded names are exported to audit coverage.

## Price and ratio series

The industry price proxy starts at 100 and is daily rebalanced to equal weights: new level = previous level × the mean of constituents' close-to-close gross returns. It ignores dividends unless input is adjusted accordingly, transaction costs, taxes, capacity, slippage, market capitalization weighting and turnover. Do not compare it directly to official index levels. Constituent membership is a user-provided fixed snapshot; past estimates may suffer survivorship and look-ahead bias.

Ratio = 100 × (industry level / benchmark level) / (initial industry level / initial benchmark level). A rising ratio represents outperformance, not necessarily a positive price return.

## Returns, momentum and scores

| Period | Trading sessions |
|---|---:|
| 1D | 1 |
| 1W | 5 |
| 1M | 21 |
| 3M | 63 |
| 6M | 126 |
| 1Y | 252 |

Return % = 100 × (latest / earlier − 1).
Relative return % = 100 × (industry gross return / benchmark gross return − 1).

Strength = 21-session relative return. Momentum (percentage points) = current strength − strength five benchmark sessions earlier.

| Phase | Strength | Momentum |
|---|---|---|
| Leading | non-negative | non-negative |
| Weakening | non-negative | negative |
| Improving | negative | non-negative |
| Lagging | negative | negative |

These custom four quadrants are not a proprietary RRG calculation. Ranking score = 0.2 × weekly + 0.4 × monthly + 0.4 × quarterly relative return. Weights are transparent heuristics, not validated forecasts. If any component is unavailable, rank is unavailable. Ties break by group ID.

## Breadth, volume and stock leadership

For each 20, 50, or 200-session window, the share of eligible members whose last close is strictly greater than the simple average of the last n closes (including the last close) is reported as a percentage. For volume, use individual constituent ratios for the latest session divided by the previous 20-session mean. Zero baseline or missing history yields unavailable. Report the median valid ratio, the share at least 1.5x, and the number of valid-volume constituents. These measurements do not identify buyer/seller direction, institutional holdings or notional net inflows. Market indices generally have no comparable share volume and are not included in group breadth.

Stock leadership ranks eligible members by 63-session benchmark-relative return, breaking ties by symbol. It is a historical statistic, not a recommended trade.

## Rotation history and circular radar

The daily phase history is built from the fixed eligible basket within the benchmark window, beginning once 26 prior sessions exist. The radar's angle is fixed by industry ID and category; radial distance represents 21-session relative return. The dashed reference ring is zero; inner and outer rings represent negative and positive relative return. Its scale uses the maximum absolute relative return in the displayed six-session trail across groups, with a minimum of 1%. The historical marker and line trace the same group over five sessions. Gray means unavailable.

The transition matrix counts changes from the phase five sessions earlier to today's phase among primary industries with adequate history. The leadership migration panel averages percentage-point changes across primary industries by category, weighting each group equally. These are price-based comparisons and cannot establish directed money transfer, buyer/seller identity, or the amount of actual cash movement. Actual fund flow requires independently authorized transaction or holdings data and a methodology appropriate to the source.

## Limitations

Synthetic mode is entirely fictional. User data is not independently verified. Past returns are not forecasts. No investment recommendation, strategy-specific signal, live brokerage connection, redistribution, or institutional flow claims are included. Use point-in-time classifications and separately licensed data for serious backtests.
