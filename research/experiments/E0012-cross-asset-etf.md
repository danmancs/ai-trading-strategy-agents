# E0012 monthly cross-asset ETF screen

Neither rule passed the development gate. Trend reduced drawdown in both windows, while giving up annualized return to both risky-asset benchmarks. Relative momentum also trailed both benchmarks and breached the 20% drawdown limit in both windows.

| Rule | 2009–2016 annualized net | Max drawdown | 2017–2024 annualized net | Max drawdown |
|---|---:|---:|---:|---:|
| 200-session trend | 5.39% | 9.16% | 4.55% | 14.80% |
| 126-session relative momentum | 7.59% | 20.81% | 7.09% | 24.73% |
| Equal-weight risky basket | 9.20% | 19.84% | 7.77% | 22.30% |
| 60/40 SPY/IEF | 10.06% | 17.76% | 9.13% | 21.22% |
| SHY | 0.74% | 1.32% | 1.39% | 5.71% |

The table uses 15 basis points per traded dollar including entry and terminal liquidation. Both strategy rules had seven positive calendar years in the first window and six in the second. Both failed the excess-return requirement. The [result ledger](E0012-results.json) records both cost assumptions and every registered check.

## Data and methods

The versioned [December 2026 archive](https://github.com/Johnbrick123/sp500-data/releases/tag/snapshot-2026-12) matched the release's SHA-256. All six selected funds had the same 4,279 observed U.S. market session dates from 2008 through 2024 and came from the archive's Yahoo-sourced records. The archive lacked DBC and BIL, so a variant with VNQ and SHY was registered before scoring. VNQ adds listed real estate and SHY carries interest-rate risk. The original commodity/T-bill variant remains unscored.

The simulation uses prior-session total-return close data for weights and scales the following open by the archive's same-session adjusted-close ratio. This approximates distribution reinvestment and does not model exact dividend payment dates, taxes, or execution queues. As a source sanity check, the uncosted SHY adjusted-close return from 29 December 2023 to 31 December 2024 was 3.91%, compared with 3.92% in the [issuer's market-price performance table](https://www.ishares.com/us/products/239452/ishares-1-3-year-treasury-bond-etf-shy). This is a spot check, with no claim of independent replication across all funds.

Two runs from the checksum-verified archive matched byte-for-byte. No final holdout was accessed. Both fixed rules are rejected for promotion. The drawdown improvement is evidence about defensive exposure, with insufficient net return for the registered goal.

```sh
python research/experiments/E0012-replay.py /path/to/prices.parquet /tmp/e0012.json
cmp /tmp/e0012.json research/experiments/E0012-results.json
```
