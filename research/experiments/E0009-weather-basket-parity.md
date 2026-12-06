# E0009 Kalshi weather basket quote screen

The six-outcome New York daily-high baskets did not clear fees. Of 6,720 scheduled minute snapshots across 14 events, 1,186 had usable YES asks for every outcome. Two YES baskets appeared cheaper than the ordinary $1 payout before fees. Both were negative after fees, and the best after-fee margin across the entire sample was **−$0.06 per six-contract basket**. No stressed snapshot passed.

| Window | Scheduled minutes | Complete YES snapshots | Gross-positive YES snapshots | Net-positive YES snapshots | Complete NO snapshots |
|---|---:|---:|---:|---:|---:|
| June 1–7, 2026 UTC | 3,360 | 822 | 1 | 0 | 0 |
| September 1–7, 2026 UTC | 3,360 | 364 | 1 | 0 | 0 |

The original two-sided screen had zero eligible minutes. In every complete minute, at least one leg had a zero YES bid, so the NO-side basket could not be priced under the stated rules. A separate directional eligibility variant was committed before computing any basket margins. That variant used all six displayed YES asks and kept the original dates, fee schedule and adverse price comparison.

The exchange metadata confirmed nonoverlapping whole-degree ranges and one recorded YES settlement for each event. June's market rules named the National Weather Service. September's market rules named The Weather Company. The pricing assumes ordinary settlement within each event. The general contract terms permit alternate settlement if underlying data are unavailable. The replay applied the published 7% quadratic taker fee rounded up per leg; the series reported multiplier one and no series-specific fee-history entries.

Identical minute-end timestamps identify the same time bucket. They do not establish simultaneous quotes, available depth, or the ability to fill the whole basket before prices change. Missing candles excluded 5,534 minutes. The visible YES sample failed the feasibility gate. Leave the NO basket unassessed because none of its snapshots qualified. This result does not warrant prospective data collection for this exact screen.

Sources were public and accessed without accounts, credentials, or orders. Real trading eligibility was outside this no-order historical test. Kalshi states that trading access is subject to its member agreement and regional eligibility. [Market data schema](https://docs.kalshi.com/api-reference/historical/get-historical-market-candlesticks) · [Contract terms](https://assets.kalshi.com/contract_terms/GLOBALTEMPERATURE.pdf) · [Fee schedule](https://kalshi.com/fee-schedule) · [Access terms summary](https://help.kalshi.com/en/articles/14026044-can-i-trade-on-kalshi-from-outside-the-united-states)

## Reproduction

The [registered protocol](E0009-protocol.md) and [result ledger](E0009-results.json) provide the fixed windows, scoring rules, daily outcomes and SHA-256 fingerprints for 114 public API responses. Two runs over the cached responses matched byte for byte. Fresh downloads can be compared against those fingerprints.

```sh
python research/experiments/E0009-replay.py data/cache/e0009 /tmp/e0009-replay.json --download
cmp /tmp/e0009-replay.json research/experiments/E0009-results.json
```
