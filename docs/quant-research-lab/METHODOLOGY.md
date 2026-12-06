# Experimental methodology

## Unit of evidence

An experiment is an immutable tuple of hypothesis, economic rationale, data manifest, universe, timestamps, feature code revision, strategy family, parameter/search budget, cost model, split plan, random seeds, metrics, and decision thresholds. Changing any element creates a new experiment or registered child trial.

## Data and time

- Store event time, receive/availability time, decision time, and assumed fill time separately.
- Use only information available by decision time. Join news/fundamentals by availability time, never calendar date alone.
- Construct universes point-in-time. Include delisted assets and venue failures where the question requires them.
- Raw data are immutable. Canonical transformations are versioned and content-addressed.
- Fail on duplicates, non-monotonic timestamps, impossible OHLC, missing intervals above tolerance, timezone ambiguity, and checksum drift.

## Splits

Use three conceptual layers:

1. **Development:** exploratory analysis and implementation.
2. **Rolling validation:** model/parameter selection using train -> embargo -> validation folds. Retrain or reselect exactly as the future operational process would.
3. **Sealed holdout:** final period or venue unavailable to all selection logic. Open once after code/config freeze.

Purging and embargo must cover maximum feature lookback, label horizon, and holding period. Cross-sectional experiments split by both time and asset/venue where possible.

## Trial accounting and inference

- Log every candidate before its validation result is observed: valid, invalid, failed, abandoned, manually proposed, AI-generated, and all parameter variants.
- Define the trial family before the run. Never reset trial counts between agent generations or Codex tasks.
- Report nominal Sharpe with block-bootstrap confidence intervals, Probabilistic/Deflated Sharpe, and PBO via combinatorially symmetric cross-validation when the number of configurations permits it.
- For families of return forecasts, use a stationary-bootstrap Superior Predictive Ability or White Reality Check against the benchmark.
- Do not assume IID returns. Select block length before viewing results and show sensitivity.
- Report sensitivity to one additional failed/unreported trial and to plausible correlation among trials.

## Backtest mechanics

- Signals calculated at bar close may fill no earlier than the next executable quote/open.
- Fees are per venue/tier/side. Include bid/ask spread, slippage, funding, borrow, rebates, transfer/inventory costs, latency, and impact where relevant.
- Model partial fills, minimum sizes, precision, leverage/liquidation, and venue outages before calling a strategy deployable.
- Same-bar stop/target ambiguity must use event data or a conservative deterministic rule.
- Capacity analysis reports turnover, participation, order size versus displayed/traded volume, and performance by capital tier.

## Benchmarks

Every experiment includes cash, buy-and-hold or beta-matched exposure, and a simple conventional strategy in the same family. AI comparisons receive equal data, wall time/compute budget, trial count, and implementation support.

## Required metrics

- Net annualised return, volatility, Sharpe, Sortino, Calmar, max drawdown, time under water.
- Trade count, turnover, exposure, win/loss distribution, tail loss, profit factor.
- Alpha and factor/beta exposure where applicable.
- Validation and sealed-holdout metrics by regime, asset, venue, and seed.
- Break-even all-in cost, estimated capacity, compute/research cost, and failure/invalid rate.

## Phase-gate criteria

Thresholds must be registered per experiment. Default minimums for promotion to independent reproduction are:

- positive net return in at least 70% of rolling validation folds and no single fold supplies more than half of total profit;
- lower 90% block-bootstrap bound for mean excess return above zero, or pre-registered equivalent;
- DSR >= 0.95 and PBO <= 0.20 for the complete search family;
- max drawdown and capacity within the declared commercial constraint;
- survives 2x base costs and one material adverse execution scenario;
- economic mechanism remains plausible and results are not dependent on one asset, date boundary, or narrow parameter value.

Promotion to paper trading additionally requires a positive sealed holdout, independent reproduction in a second engine, and no unresolved high-severity audit finding. These are research gates, not guarantees.

