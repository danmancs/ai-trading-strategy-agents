# E0016 frozen EMA-only ETH validation

Reject the two-hour EMA-only ETH rule for promotion. The frozen rule underperformed the one-entry long benchmark in both previously unscored periods. It lost money in 2023 at both cost assumptions and exceeded 20% sampled drawdown in both periods at the registered stress cost.

| Nine-month window | EMA net at 8 bps | EMA net at 20 bps | Matched long net at 20 bps | EMA max drawdown at 20 bps | Long max drawdown at 20 bps |
|---|---:|---:|---:|---:|---:|
| January–September 2021 | +19.90% | +10.87% | +65.07% | 22.59% | 47.80% |
| January–September 2023 | −3.68% | −10.91% | +9.70% | 20.18% | 12.89% |

Returns are compound net over each window, with costs per traded side. The matched long starts at the same 30% notional allocation and holds a fixed quantity. Cash returned zero under the model. EMA-only entered 108 times in each window. At 20 bps it incurred $1,379 in modeled fill costs and $1,169 in observed-rate funding debits per $10,000 starting in 2021. The corresponding 2023 costs were $1,254 and $66. The liquidity and collateral proxies passed in both windows. They do not establish order-book execution or capital capacity.

The rule was originally selected after seeing the E0015 benchmark results for 2022 and 2024. This test held the signal, thresholds, exposure and accounting fixed on two newly reserved historical periods. It reused the same venue and execution model. No independent-venue confirmation, prospective evidence, final holdout access or orders were needed for the rejection.

## Reproduction

See the [preregistration](E0016-protocol.md) and [result ledger](E0016-results.json) for the rule, costs, benchmark returns, quarterly results and archive fingerprints. Each period has 3,276 evaluation bars and 819 checked funding events. The 59 source archives include the documented daily replacement for the missing February 24, 2023 monthly mark bars. Two complete replays matched byte for byte.

```sh
set -e
mkdir -p data/cache/e0016
jq -r '.source_archives | to_entries[] | [.key, .value.url, .value.sha256] | @tsv' research/experiments/E0016-results.json |
while IFS="$(printf '\t')" read -r name url sha; do
  path="data/cache/e0016/$name"
  curl -fsSL "$url" -o "$path" || exit 1
  printf '%s  %s\n' "$sha" "$path" | sha256sum -c - || exit 1
  printf '%s  %s\n' "$sha" "$name" > "$path.CHECKSUM"
done
python research/experiments/E0016-replay.py data/cache/e0016 /tmp/e0016-replay.json
cmp /tmp/e0016-replay.json research/experiments/E0016-results.json
```
