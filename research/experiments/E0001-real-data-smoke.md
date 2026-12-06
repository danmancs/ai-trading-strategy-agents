# E0001 — upstream real-data smoke test

## Purpose

Verify that the upstream program installs, retrieves real data, executes its deterministic backtester, and produces a report. This was an exploratory smoke test, not a pre-registered commercial experiment. Its OOS metrics are development metrics because the audited pipeline can select on them.

## Environment

- Upstream commit: `545c176`
- Python: 3.12 virtual environment
- Install: `pip install -e '.[dev]'`
- Verification: 53 Pytest tests passed; Ruff passed

## Command

```bash
atsa run --provider offline --source binance --symbols BTCUSDT \
  --interval 1d --start 2018-01-01 --generations 1
```

## Data and configuration

- Binance public REST klines, BTCUSDT daily
- 3,260 closed bars, 1 January 2018 through 4 December 2026
- Default 5 bps fee + 5 bps slippage per side
- Offline deterministic template provider, six roles, one generation
- 36 proposals, 35 unique evaluated strategies

The upstream cache did not create a committed source checksum or immutable manifest. This is a reproducibility defect to fix in I0002.

## Result

- Passed all upstream gates: **0 / 35**
- Best reported OOS Sharpe: 0.74, but max drawdown 58% and DSR 0.33
- Other near misses had drawdowns of 48–71% and DSR of 0.03–0.22

## Decision

All candidates rejected. The run shows that the program operates and that its gate can reject candidates. It provides no evidence of commercial alpha and cannot validate the OOS claim because the same segment is available to selection logic.

