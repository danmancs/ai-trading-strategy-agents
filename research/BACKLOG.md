# Research backlog

Priority order is a decision, not a promise that every item will be performed.

| ID | Priority | Item | Exit condition |
|---|---:|---|---|
| I0001 | P0 | Repair research validity: immutable trial ledger, nested rolling selection, sealed holdout, purging/embargo | Tests prove selection code cannot read holdout; terminology corrected |
| I0002 | P0 | Dataset manifest/checksum tooling and data-quality report | Re-fetch reproduces hashes or records upstream revision |
| E0002 | P0 | Reproduce upstream fixed-seed results on pinned Binance data | Same code/data/config gives identical ledgers and metrics |
| E0003 | P0 | Compare hindsight and rolling selection | [Development replay complete](experiments/E0003-rolling-validation.md). Matched legacy-swarm comparison remains open. |
| E0004 | P0 | Conventional crypto baseline family | [Fixed five-asset development replay complete](experiments/E0004-multi-asset.md). Broader point-in-time universe and separate funding/basis validation remain open. |
| E0005 | P0 | Fees, spread, funding, slippage and capacity sensitivity | Break-even cost/capital curves for every survivor |
| E0006 | P1 | AI incremental-value ablation | AI vs conventional arms compared on untouched windows under equal budget |
| E0007 | P1 | Second-venue replication | Frozen rule reproduced on Kraken/Coinbase or rejected |
| E0008 | P1 | Spot-perpetual basis/funding family | Point-in-time derivative data and liquidation-aware simulation |
| E0009 | P2 | Prediction-market relative-value feasibility | [Historical feasibility complete](experiments/E0009-weather-basket-parity.md). Reject the sampled YES weather-basket screen. NO coverage was insufficient. |
| E0011 | P2 | Market-making adverse-selection filter | [Development complete](experiments/E0011-flow-markouts.md). The Coinbase midpoint screen rejected the fixed imbalance rule. |
| E0012 | P1 | Cross-asset ETF trend and rotation | [Development complete](experiments/E0012-cross-asset-etf.md). Neither rule advanced. Original commodity/T-bill variant awaits suitable OHLC. |
| E0013 | P1 | Volatility futures calendar carry | [Development complete](experiments/E0013-vix-calendar-carry.md). The fixed contango filter failed in both windows. |
| E0014 | P1 | ETF overnight versus daytime returns | [Development complete](experiments/E0014-etf-overnight.md). Reject the fixed daily schedule after stress costs and drawdown checks. |
| E0015 | P1 | SuperTrend EMA confirmation | [Development complete](experiments/E0015-supertrend-ema.md). Filter rejected. The EMA-only ETH benchmark is an exploratory lead for a separately registered comparison. |
| E0016 | P1 | EMA-only ETH historical validation | [Validation complete](experiments/E0016-ema-eth-validation.md). Frozen lead rejected in two previously unscored windows. |
| I0003 | P2 | Independent NautilusTrader reproduction adapter | Trade ledger reconciles within declared tolerance |
| I0004 | Deferred | Dashboard and orchestration | Only after a Phase 2 survivor |
| I0005 | Deferred | Paper/live execution | Separate explicit authorisation required |
