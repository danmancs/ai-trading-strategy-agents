# E0015 SuperTrend and EMA confirmation

Reject the fixed EMA-confirmed SuperTrend rule. It improved zero-to-end return over unfiltered SuperTrend in two of four asset-years, exceeded the 20% drawdown threshold in both SOL years, and lost money on SOL in 2024 at both cost assumptions. It never beat both primary controls in the same asset-year.

| Asset | Year | Filtered at 8 bps | Filtered at 20 bps | Unfiltered at 20 bps | EMA-only at 20 bps | Filtered drawdown at 20 bps |
|---|---:|---:|---:|---:|---:|---:|
| SOLUSDT | 2022 | +16.58% | +12.87% | +20.66% | −5.43% | 26.14% |
| SOLUSDT | 2024 | −16.30% | −20.22% | −35.88% | −15.42% | 21.68% |
| ETHUSDT | 2022 | +6.43% | +2.21% | −13.27% | +20.45% | 16.66% |
| ETHUSDT | 2024 | +9.82% | +6.54% | +8.34% | +17.52% | 11.68% |

Returns include per-side trading costs and realized funding. The filter took 42–66 entries per asset-year. Its modeled funding was a net debit in all four cases, ranging from $35 to $166 per $10,000 initial balance at 20 bps. All four passed the declared prior-volume and collateral checks. Order-book depth and venue liquidation mechanics were outside the test scope.

EMA-only ETH was profitable in both development years at 20 bps, with 18.31% and 17.33% sampled drawdown. Because it was observed as a benchmark in this experiment and failed on both SOL windows, treat it as a hypothesis for a separately registered primary test. It has no holdout, independent-venue or prospective evidence from this experiment.

The [article](https://teapawt.net/Argona0x/article/2128113962096935411) reports tuning on a later SOL year and running the strategy on a different venue. This is an independent implementation and equal-exposure development test on different market history. The article's return is not directly reconciled with this ledger.

## Reproduction

The [protocol](E0015-protocol.md) and [result ledger](E0015-results.json) give the rules, all cost and control results, verified exchange checksums and URLs. The replay used 159 Binance archives including seven registered daily gap-fill files. Two replays matched byte for byte. No 2025 or 2026 data were accessed, and no orders were submitted.

```sh
set -e
mkdir -p data/cache/e0015
jq -r '.source_archives | to_entries[] | [.key, .value.url, .value.sha256] | @tsv' research/experiments/E0015-results.json |
while IFS="$(printf '\t')" read -r name url sha; do
  path="data/cache/e0015/$name"
  curl -fsSL "$url" -o "$path" || exit 1
  printf '%s  %s\n' "$sha" "$path" | sha256sum -c - || exit 1
  printf '%s  %s\n' "$sha" "$name" > "$path.CHECKSUM"
done
python research/experiments/E0015-replay.py data/cache/e0015 /tmp/e0015-replay.json
cmp /tmp/e0015-replay.json research/experiments/E0015-results.json
```
