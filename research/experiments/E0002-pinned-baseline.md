# E0002 — pinned BTCUSDT development replay

## Data and protocol

The source is the [Binance Spot public archive](https://github.com/binance/binance-public-data). Twelve monthly BTCUSDT daily archives cover 1 January through 31 December 2024 UTC. The [manifest](E0002-binance-sha256.txt) pins the SHA-256 digests advertised by the source. The replay verifies all downloads, checks daily open and close timestamps and OHLCV bounds, and requires exactly 366 contiguous bars. The canonical CSV SHA-256 is `ac3b5e2f6e734e22bf25de760745e9d408ae50d7ef689c6cc698a7ec14cbd33b`. Raw data are fetched on demand and stay outside Git. [Source terms](https://github.com/binance/binance-public-data/blob/master/TERMS_AND_CONDITIONS.md).

The full year is development data and overlaps E0001. The replay uses the offline template provider, seed 7, one generation, six default roles with six proposals each, and one worker. Spot is long-only. Costs are 5 bps fees plus 5 bps slippage per side, and daily Sharpe uses 365 periods per year.

## Results

- 31 unique candidates entered evaluation. Thirty produced scorecards, and one was rejected because its 200-bar indicator lookback exceeds the engine's limit for a 366-bar input. Zero passed the legacy gate.
- The highest late-sample Sharpe was 3.81 for ROC(60) momentum. Its early-sample Sharpe was −1.29, it had 13 trades, and its reported Deflated Sharpe was 0.21. The late-sample result is a screening statistic.
- Cash returned 0%. Buy-and-hold returned 111.60% after the modeled entry cost, marked at the final close without liquidation or an exit fee. A separate arithmetic calculation matched the engine at every daily mark, with maximum absolute equity difference below `4e-15`.
- Before the replay, three regression cases showed that the engine discarded a signal on the first candle's close. The fix allows it to fill at the next open and retains the pending intent if there is only one candle.

Two fresh processes independently downloaded and checked the archives, created separate temporary run databases, and produced byte-identical [result JSON](E0002-results.json). The JSON preserves each evaluated strategy's specification, reported metrics, rejection reasons, and return-series checksum where evaluation succeeded. It does not include a transaction-level execution ledger.

## Reproduction

The observed environment used Python 3.12.14 on Linux with the [recorded dependency versions](E0002-requirements.txt). Run from the repository root after installing the project with those versions.

```sh
python research/experiments/E0002-replay.py /tmp/qrl-e0002.json
cmp /tmp/qrl-e0002.json research/experiments/E0002-results.json
```

Exact byte equality was verified in the recorded environment. Different numerical libraries or platforms may produce floating-point differences. This run establishes replay and benchmark consistency on one development slice. Nested rolling selection, a sealed holdout, and independent execution-engine replication remain open.
