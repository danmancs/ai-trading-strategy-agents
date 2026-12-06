# E0003 — chronological selection versus hindsight

On the same 168 test days, chronological selection returned **10.37%** after modeled costs and hindsight selection returned **66.89%**. The latter chooses its rule after seeing each test block. The 56.52 percentage-point gap illustrates selection bias in this experiment. It does not estimate the bias of the upstream agent pipeline, which uses a different discovery loop.

| Arm | Net return | Annualized daily Sharpe | Maximum drawdown |
|---|---:|---:|---:|
| Chronological selection | 10.37% | 0.80 | 17.34% |
| Chronological selection, double costs | 9.27% | 0.73 | 17.34% |
| Hindsight selection | 66.89% | 2.71 | 12.34% |
| Buy-and-hold, reset each fold | 65.75% | 2.37 | 21.09% |
| Fixed SMA30 trend | 31.06% | 1.67 | 19.95% |
| Cash | 0.00% | 0.00 | 0.00% |

Chronological selection trailed buy-and-hold by 26.32 bps per day on average. The paired 90% moving-block interval was −43.96 to −3.66 bps/day. The hindsight gap averaged 25.78 bps/day, with a descriptive interval of 10.29 to 38.64 bps/day. These intervals condition on the observed folds and realized picks. They do not rerun selection, adjust for data snooping, or establish significance for a deployment decision.

## Protocol and verification

The [registered configuration](../EXPERIMENTS.md) uses the checksum-verified E0002 BTCUSDT spot year, all classified as development. Test dates run from 7 July through 21 December 2024 UTC in four contiguous 42-day blocks. Each fold ranks the same four long-or-cash rules on the previous 120 training days, excluding the seven days immediately preceding the test. Prior prices can warm the causal indicators and supply the first test order. They cannot carry an existing position into the fold.

Orders use the following open. Each block starts flat and liquidates at its final close. Both sides pay 10 bps per fill under the base assumptions, and 20 bps under stress with the original choices frozen. The single spot instrument and coarse costs exclude actual spread and depth, taxes, and capacity constraints. The reported buy-and-hold control uses the same scheduled entries and exits as the other arms. The cash return is zero by assumption.

Regression tests verify that rewriting later bars and embargo prices does not change the first fold's training ranks, that later folds roll the training window, and that the ledger applies the signal lag, start-flat boundary, and both costs. The reported intervals use 10,000 paired seven-day moving-block resamples drawn within folds with seed 7.

Run with the E0002 Python environment from the repository root.

```sh
python research/experiments/E0003-replay.py /tmp/qrl-e0003.json
cmp /tmp/qrl-e0003.json research/experiments/E0003-results.json
```

Two fresh runs produced identical [JSON](E0003-results.json), including all candidate rules, training scores, fold dates, and daily test returns.

## Decision

Advance the rolling evaluation software. Keep the tested strategy family in development. The rolling arm underperformed both actionable controls on this sample. A new comparison across more market regimes and a separately reserved final holdout are still required before judging conventional or AI-assisted strategy discovery.
