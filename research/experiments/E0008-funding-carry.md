# E0008 spot–perpetual funding carry

Neither tested rule passed the registered development gate. Both variants earned positive pooled returns at base costs in 2024 and lost money in 2022. At double costs with adverse funding charged on uncertain boundary fills, every asset lost money in both periods.

| Rule | 2022 base | 2022 stress | 2024 base | 2024 stress |
|---|---:|---:|---:|---:|
| Constant carry | −5.94% | −9.44% | +1.64% | −2.25% |
| Trailing-funding filter | −0.71% | −2.11% | +2.03% | −1.06% |
| Cash | 0.00% | 0.00% | 0.00% | 0.00% |

Figures are net compounded results averaged across three independent, equally funded sleeves. Each year has 25 complete 14-day blocks after warmup. The filter reduced the number of active blocks and simulated losses under stress. It does not justify promoting the rule to independent replication.

## Accounting and data checks

- Spot and perpetual orders use the same base quantity at common eight-hour opens. The accounting includes both legs' basis P&L and entry and exit costs. Cash earns zero. The simulated short receives positive funding and pays negative funding.
- The base case excludes funding on entry and exit boundaries. The stress case includes debits on both boundaries and excludes credits there. The signal uses only realized rates before the entry boundary.
- The archive contains settlements on two-, four-, and eight-hour schedules. Funding uses the observed mark open at the nominal UTC settlement hour as a proxy. Daily source archives supplied 96 missing hourly marks and 15 missing SOL perpetual trade bars. The loader checks completeness, ordering, duplicate timestamps, and SHA-256 checksums. The eight-hour mark archives remain pinned for provenance and were replaced for pricing by the hourly marks.
- Block-close drawdown omits intrablock portfolio fluctuations. The separate collateral diagnostic uses hourly perp mark highs, assigns initial collateral equal to short notional, and models no transfers from the spot leg. The lowest stressed ratio was 28.69% on SOL in 2024. This metric does not determine venue liquidation, fill quality, financing cost, or capacity.

## Reproduce

The [result ledger](E0008-results.json) includes every registered block and the leave-one-asset-out checks. Two runs against the checksum-verified cache produced byte-identical outputs. No final holdout was accessed.

```sh
python research/experiments/E0008-replay.py /tmp/qrl-e0008.json
cmp /tmp/qrl-e0008.json research/experiments/E0008-results.json
```

The rules and costs tested here can remain as controls. A separately registered source of return is preferable to adjusting the thresholds after these results.
