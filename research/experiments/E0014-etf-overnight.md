# E0014 overnight ETF return screen

The fixed overnight strategy failed. At 3 basis points per side, only IWM in 2017–2024 made money. It returned 2.00% annualized with 34.13% sampled drawdown and four positive years out of eight. All eight asset-window comparisons exceeded the 20% drawdown limit at that cost.

| Window | Fund | Gross overnight | Overnight at 1 bp | Overnight at 3 bps | Daytime at 3 bps | Buy and hold at 3 bps | Overnight break-even per side |
|---|---|---:|---:|---:|---:|---:|---:|
| 2009–2016 | SPY | 6.17% | 0.96% | −8.71% | −7.39% | 14.35% | 1.19 bps |
| 2009–2016 | QQQ | 11.63% | 6.15% | −4.02% | −7.48% | 20.11% | 2.18 bps |
| 2009–2016 | IWM | 9.12% | 3.76% | −6.18% | −9.31% | 15.08% | 1.73 bps |
| 2009–2016 | EFA | −4.46% | −9.16% | −17.86% | −4.29% | 6.34% | Below zero |
| 2017–2024 | SPY | 11.11% | 5.66% | −4.45% | −11.23% | 14.69% | 2.09 bps |
| 2017–2024 | QQQ | 13.43% | 7.86% | −2.46% | −8.34% | 20.89% | 2.50 bps |
| 2017–2024 | IWM | 18.61% | 12.79% | 2.00% | −21.88% | 7.74% | 3.39 bps |
| 2017–2024 | EFA | 1.36% | −3.61% | −12.83% | −9.64% | 6.50% | 0.27 bps |

Returns are compound annualized. Daily strategies pay per side on every executed round trip. Buy and hold pays on entry and final liquidation only. Skipping ex-dividend exits and their costs did not reverse the decisions. The one positive 3 bps result, IWM in 2017–2024, remained positive at 2.20% annualized in that diagnostic.

The reproducible result uses 4,279 common weekday sessions from the [pinned archive](E0012-source.json), including 2008 warmup. All four price series are Yahoo-sourced within that third-party release. Auction execution, intraholding drawdowns and capacity require separate data. The IWM volume screen flagged a July 30, 2019 archived volume of 1,200 shares, or roughly $189,408 in lagged dollar volume. Treat that standalone observation as an unverified source anomaly. The IWM rule also failed the required risk and year-consistency gates.

Two replays matched byte for byte. The final holdout from 2025 onward was untouched. Reject the fixed overnight rule. See the [protocol](E0014-protocol.md) and [detailed ledger](E0014-results.json).

```sh
python research/experiments/E0014-replay.py /path/to/prices.parquet /tmp/e0014-results.json
cmp /tmp/e0014-results.json research/experiments/E0014-results.json
```
