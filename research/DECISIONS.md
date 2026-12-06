# Decision log

## D0001 — treat the supplied repository as related, not canonical

**Date:** 2026-12-06
The exact cited article contains no repository link. The author linked this repository from a separate later post. Preserve it as the closest relevant implementation, with that provenance caveat.

## D0002 — adapt selectively; replace validation core

**Date:** 2026-12-06
Retain the MIT-licensed history, safe DSL, causal tests, and rapid screening ideas. Replace the selection/validation workflow before relying on results because the advertised OOS data influence evolution and the “walk-forward” metric is not walk-forward selection.

## D0003 — Codex tasks, not a separately billed LLM application, for Phase 0/1

**Date:** 2026-12-06
Use subscription-backed Codex tasks for hypotheses, implementation, experiments, and review. Keep evaluation deterministic. Do not enable upstream runtime LLM providers until E0006 justifies their incremental cost.

## D0004 — no platform build before evidence

**Date:** 2026-12-06
Defer dashboards, autonomous daemons, execution, and ManchNAS deployment. First deliver dataset/trial integrity, conventional baselines, and a sealed-holdout comparison.

## D0005 — remote fork blocked

**Date:** 2026-12-06
GitHub authenticated as `danmancs`, but the initial API request to create a fork returned HTTP 403 `Resource not accessible by integration`. The baseline was committed in a local clone with upstream history intact.

## D0006 — verify the user-created fork as the project remote

**Date:** 2026-12-06

GitHub confirmed that `danmancs/ai-trading-strategy-agents` is a fork of `roan-maverick/ai-trading-strategy-agents` and that its `main` branch points to upstream commit `545c176` before publication. Use this fork for Quant Research Lab work.

## Reject the fixed E0011 flow filter

**Date:** 2026-12-06

The preregistered Coinbase screen failed its development gate for ETH-USD and SOL-USD in both windows. A separate queue and fill model is unwarranted for this rule. The 2025 data remain reserved. [Experiment report](experiments/E0011-flow-markouts.md).

## Reject the fixed E0013 contango filter

**Date:** 2026-12-06

The VIX calendar filter lost money and exceeded the drawdown limit in both stress-cost development windows. The always-on benchmark lost money in the first window. Preserve the holdout. [Experiment report](experiments/E0013-vix-calendar-carry.md).

## Reject the fixed E0014 overnight schedule

**Date:** 2026-12-06

One of eight asset-window results was positive at the registered stress cost. All exceeded the sampled drawdown limit. The 2025 and later holdout stays untouched. [Experiment report](experiments/E0014-etf-overnight.md).

## Reject the E0015 SuperTrend EMA filter

**Date:** 2026-12-06

The filtered rule never beat both primary controls in the same asset-year at the stress cost. It also exceeded the drawdown limit in both SOL periods. Keep later windows reserved. [Experiment report](experiments/E0015-supertrend-ema.md).

## Reject the frozen E0016 EMA-only ETH lead

**Date:** 2026-12-06

The selected benchmark from E0015 did not beat the matched long in either newly reserved period and exceeded the drawdown limit in both at the stress cost. The result does not justify independent-venue testing or using the remaining holdout. [Experiment report](experiments/E0016-ema-eth-validation.md).

## Reject the sampled E0009 YES weather-basket screen

**Date:** 2026-12-06

The best modeled YES margin was negative after fees across 1,186 valid snapshots. No NO basket met the quote eligibility rule. These results are a historical price-screen decision. They do not establish executable prices or capacity. [Experiment report](experiments/E0009-weather-basket-parity.md).
