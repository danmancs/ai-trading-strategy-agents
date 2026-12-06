# E0004 multi-asset benchmark

None of the three registered rules passed the development gate. The 30-day cross-sectional momentum rule beat equal weight in both periods at 20 basis points per traded dollar. Its pooled excess return turned negative when BTC, ETH, or XRP was individually omitted and the ranks were recomputed. Trend and reversal beat equal weight in 2022 and trailed it in 2024.

| Rule | 2022 net at 20 bps | 2024 net at 20 bps | Lowest pooled excess after one omission |
|---|---:|---:|---:|
| 60-day trend | −36.31% | +12.52% | +4.85 pp |
| 30-day relative momentum | −58.39% | +100.10% | −7.10 pp |
| 3-day relative reversal | −47.93% | +43.48% | −3.23 pp |
| Weekly equal weight | −65.01% | +67.48% | — |
| Cash | 0.00% | 0.00% | — |

Results cover 300 and 303 days respectively after independent warmups. The first rebalance was 7 March 2022 and 4 March 2024. Each year starts in cash and liquidates on its final close. Pooled comparisons compound the two observed periods without imputing a return for 2023. Cash earns zero. Returns are USD-stablecoin-quoted and use full fills with flat trading costs, excluding market impact, venue risk, and conversion costs. Outperformance in a down year can still leave a large absolute loss.

## Provenance and replay

The [Binance Spot monthly archive](https://github.com/binance/binance-public-data) supplied 120 pinned daily OHLCV archives for five fixed USDT pairs. The loader verifies hashes and rejects gaps, duplicates, unaligned timestamps and invalid prices. The panel was fixed retrospectively and contains surviving assets. It cannot support an exchange-wide or holdout claim. The registered gate is a descriptive development filter. No significance, AI incremental value, or expected revenue is established here.

The simulator charges each traded dollar from the same capital pool, including both legs when switching assets. The next Monday open uses only prior closes. Stressed costs use the same target rules. The [result file](E0004-results.json) includes both cost levels, drawdowns, Sharpe, turnover, and results for all reduced universes.

Reproduce from the repository root with the E0002 environment.

```sh
python research/experiments/E0004-replay.py /tmp/qrl-e0004.json
cmp /tmp/qrl-e0004.json research/experiments/E0004-results.json
```

Two independent downloads and replays matched exactly. The fixed panel and rule family are suitable as controls for prospective observation or broader replication. All three remain excluded from strategy promotion.
