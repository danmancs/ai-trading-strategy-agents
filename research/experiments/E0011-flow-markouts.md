# E0011 Coinbase aggressive-flow screen

The fixed imbalance rule failed in all four symbol-year groups. Its five-second midpoint markout missed the registered 0.10 bps threshold in every group. The equal-weight paired improvement over the last-trade-direction baseline was negative, with a day-bootstrap 95% interval of −0.256 to −0.051 bps. The pooled imbalance markout interval was −0.125 to +0.079 bps.

| Symbol | Window | Triggers | Imbalance markout | Last-trade markout | Paired difference | Quoted spread |
|---|---:|---:|---:|---:|---:|---:|
| ETH-USD | 2023 | 8,407 | +0.025 | +0.021 | +0.004 | 0.354 |
| SOL-USD | 2023 | 2,034 | −0.241 | +0.429 | −0.670 | 5.012 |
| ETH-USD | 2024 | 8,393 | −0.007 | −0.043 | +0.036 | 0.571 |
| SOL-USD | 2024 | 6,610 | −0.019 | +0.086 | −0.105 | 1.539 |

Markouts, differences and spreads are in basis points. Every group had eligible triggers on all six registered days. The replay processed 75,037,834 quote records and 4,137,292 trades. It found no invalid or out-of-day quote records or out-of-day trades. Two runs produced identical JSON.

Reject the frozen rule for execution research. The experiment measures hypothetical midpoint movement before fees and models no orders or fills. It leaves 2025 reserved and does not evaluate venue replication, net P&L or capacity.

## Data and reproduction

The [registered protocol](E0011-protocol.md) fixed one threshold, one horizon, two symbols and twelve dates before scoring. The data consist of 48 free Coinbase Spot sample files from Tardis. Tardis documents the trade-side field as aggressor direction and its local timestamp as message arrival. The replay uses that capture clock for both signal and markout visibility. Sparse first-of-month sampling, one venue, and absent disconnect markers limit the scope of inference. See the [source documentation](https://docs.tardis.dev/downloadable-csv-files) and [result ledger](E0011-results.json) for daily outcomes, row counts, source URLs and compressed-file SHA-256 digests.

From the repository root, populate a local directory from the ledger, verify each checksum and compare a replay with the committed output:

```sh
mkdir -p data/cache/e0011
jq -r '.sources | to_entries[] | [.key, .value.url, .value.sha256] | @tsv' \
  research/experiments/E0011-results.json |
while IFS="$(printf '\t')" read -r key url digest; do
  day=${key%%/*}
  symbol_and_kind=${key#*/}
  path="data/cache/e0011/${day%-01}-${symbol_and_kind%/*}-${symbol_and_kind#*/}.csv.gz"
  curl -fsSL "$url" -o "$path" || exit 1
  printf '%s  %s\n' "$digest" "$path" | sha256sum -c - || exit 1
done
python research/experiments/E0011-replay.py data/cache/e0011 /tmp/e0011-results.json
cmp /tmp/e0011-results.json research/experiments/E0011-results.json
```
