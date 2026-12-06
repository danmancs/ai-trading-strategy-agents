# Experiment register

Append-only. Register an experiment before observing validation results.

| ID | Status | Date | Hypothesis / purpose | Data | Selection budget | Decision |
|---|---|---|---|---|---|---|
| E0001 | Complete | 2026-12-06 | Smoke-test upstream software on real BTCUSDT daily data; not a pre-registered alpha claim | Binance REST, BTCUSDT 1d, 2018-01-01 to 2026-12-04, 3,260 bars | Offline provider, 6 agents, 1 generation, 35 unique candidates | Reject all; 0 passed. See `experiments/E0001-real-data-smoke.md`. |
| E0002 | Proposed | 2026-12-06 | Establish deterministic reproducibility with an immutable dataset manifest | To be frozen | Fixed seeds/configs; no parameter adaptation | Pending pre-registration |
| E0003 | Proposed | 2026-12-06 | Measure inflation caused by using the advertised OOS set during evolution | Same frozen data as E0002 | Matched candidate family and seeds | Pending pre-registration |
| E0004 | Proposed | 2026-12-06 | Test whether simple conventional crypto factors survive nested validation | Binance + Kraken daily/4h | Fixed family declared before validation | Pending pre-registration |
| E0005 | Proposed | 2026-12-06 | Determine break-even costs and capacity for E0004 survivors | E0004 ledgers + venue costs | No new strategy selection | Pending E0004 |
| E0006 | Proposed | 2026-12-06 | Test whether AI improves sealed-holdout results per trial/dollar over conventional search | E0002 manifest | Equal wall time, trials and data | Pending I0001 |
| E0002 | Registered | 2026-12-06 | Verify deterministic replay of the upstream research pipeline and reconcile long-only buy-and-hold with independent arithmetic | Binance Spot BTCUSDT daily, UTC 2024-01-01 through 2024-12-31, all development data | One generation, six default roles, six proposals each, offline seed 7, one worker, long only, 5 bps fee and 5 bps slippage per side. No tuning. | Pass reproducibility if fresh runs agree on every candidate ledger and independently calculated cash/buy-and-hold equity agrees with the engine. No alpha decision. |
| E0002 | Complete | 2026-12-06 | Verify replay and benchmark accounting | Registered 366-bar archive | Registered fixed configuration | Two runs matched across all evaluated specifications, scorecards and return-series hashes. Cash and buy-and-hold reconciled. 0 of 31 passed the legacy gate. See [record](experiments/E0002-pinned-baseline.md). |
