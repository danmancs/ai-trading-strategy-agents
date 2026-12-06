# E0013 VIX futures calendar carry

The fixed 5% contango filter failed the development gate. It lost money in every calendar year at the higher cost and lagged the always-on spread in both windows. It also exceeded the 20% settlement drawdown limit in each window. The always-on comparison lost money in the first window.

| Window | Rule | Net at $60 per contract-side | Net at $110 per contract-side | Max drawdown at $110 |
|---|---|---:|---:|---:|
| 2015–2019 | 5% filter | −$15,630 | −$30,630 | 32.25% |
| 2015–2019 | Always on | −$210 | −$12,410 | 18.78% |
| 2020–2023 | 5% filter | −$19,060 | −$33,060 | 34.83% |
| 2020–2023 | Always on | +$18,980 | +$9,180 | 18.24% |

Cash returned zero under the fixed zero-interest assumption. Each book started with $100,000 per window. The filter stayed flat on the three prespecified stress days. It nevertheless accumulated losses, including $33,000 and $30,800 in assumed costs at the higher rate. The filter cleared the fixed collateral and volume screens. At $110, minimum conservatively marked collateral was $67,640 and $65,510, and the largest execution was below 0.012% of that contract's prior-day volume. The screen uses daily opens and range bounds without historical broker margins, opening quote depth or matched intraday leg prices.

Reject the filtered trial. The always-on spread was a benchmark and its loss in the earlier window rules it out under the same consistency requirement. Two independent replays of the same data matched byte for byte. 2025 and later holdout data were untouched. No orders were placed.

## Data and replay

The [preregistered protocol](E0013-protocol.md) fixes the two windows, signal, costs and gate. It uses 111 standard monthly VX files from [Cboe](https://www.cboe.com/markets/us/futures/market-statistics/historical-data/futures/), including contracts listed ahead of their expiration. The independent vix_utils inventory provided dates, while all prices used in the replay came directly from Cboe. The [ledger](E0013-results.json) gives daily-series summaries, annual breakdowns, stress-day outcomes, contract URLs and SHA-256 hashes. The source hash covers each full file. The loader skips observations after 2023-12-29 before reading their prices.

From the repository root, fetch the recorded inputs and check their fingerprints before replaying:

```sh
set -e
mkdir -p data/cache/e0013
jq -r '.source_contracts | keys[]' research/experiments/E0013-results.json > data/cache/e0013/expiries.txt
jq -r '.source_contracts[] | [.url, .sha256] | @tsv' research/experiments/E0013-results.json |
while IFS="$(printf '\t')" read -r url digest; do
  path="data/cache/e0013/${url##*/}"
  curl -fsSL "$url" -o "$path" || exit 1
  printf '%s  %s\n' "$digest" "$path" | sha256sum -c - || exit 1
done
python research/experiments/E0013-replay.py data/cache/e0013 /tmp/e0013-replay.json
cmp /tmp/e0013-replay.json research/experiments/E0013-results.json
```
