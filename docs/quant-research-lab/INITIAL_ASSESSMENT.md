# Quant Research Lab: initial assessment

**Assessment date:** 6 December 2026 (Australia/Brisbane)  
**Decision:** proceed with a constrained research programme, not an autonomous trading platform.  
**Confidence:** high that the proposed workflow can accelerate research; low that AI-generated strategies currently provide independent alpha.

## Executive conclusion

The underlying premise is unproven. AI is plausibly valuable as a research assistant that generates hypotheses, implements tests, documents failures, and challenges results. There is no credible evidence in the source material or supplied repository that a multi-agent LLM system creates commercially exploitable alpha. The strongest recent look-ahead-free benchmark found no significant alpha from six LLM trading agents across multiple regimes; market exposure explained most returns and repeated seeds were materially noisy ([Wang et al., 2026](https://arxiv.org/abs/2611.19530)).

Use Codex Cloud as a sequence of bounded, reproducible research tasks. Use deterministic statistical software for evaluation. Do not build an always-on agent swarm, dashboard, or execution engine until at least one simple strategy survives a sealed holdout and realistic paper trading.

## 1. Source material and claim assessment

### What the cited post actually links

The [5 December 2026 X post](https://x.com/RohOnChain/status/2129215678280593735) promotes a nine-page article titled *How to Use Grok Bot to Build a Team of AI Trading Agents*. The linked article was originally published on 3 November 2026. It describes a six-bot workflow (chief of staff, scout, chart analyst, strategist, risk officer, trader), TradingView access, Alpaca paper trading, scheduled routines, and a journal. It gives sensible operational cautions—separate roles, limit permissions, keep a journal, use paper trading, and acknowledge that an LLM cannot manufacture an edge—but supplies no code, immutable dataset, experiment manifest, trade ledger, or independently reproducible performance result.

The supplied repository is relevant but is not the canonical code for that article. The author linked `roan-maverick/ai-trading-strategy-agents` from a separate 27 November 2026 post about a Gemini agent swarm. GitHub shows the repository was created on 27 November and its three current commits were all made that day. It is therefore a later, related implementation rather than the code behind the 3 November article.

### Critical assessment

- Claims such as “fastest way to make millions,” “the price of one monthly subscription,” and a desk that researches and trades while the owner sleeps are marketing claims, not evidence.
- Role separation improves process discipline but does not create statistical independence. Several agents reading the same public data and prompts can produce correlated variants and amplify confirmation bias.
- “Three years,” “30 trades,” “positive most recent year,” and two weeks of paper trading are weak universal gates. Required sample size depends on turnover, serial dependence, tail risk, regime coverage, and the full number of tried specifications.
- A generic request to “backtest with real fees and slippage” is underspecified. It omits point-in-time universe construction, market impact, bid/ask state, funding/borrow, queue position, latency, delistings, and capacity.
- TradingView charts plus public news are unlikely to yield durable informational advantage in liquid markets. The recent look-ahead-free evidence is specifically cautionary about news-driven LLM agents ([Wang et al., 2026](https://arxiv.org/abs/2611.19530)).
- The article's strongest contribution is an operating pattern—specialisation, vetoes, logging, and human approval—not an alpha-discovery method.

## 2. Repository audit and foundation decision

### Verified facts

- Upstream: `roan-maverick/ai-trading-strategy-agents`, MIT licence, commit `545c176`.
- Size: about 5,000 Python lines, five test modules, Python 3.10–3.13 CI.
- Local verification: 53 tests passed; Ruff passed; CLI loaded successfully.
- Components: OHLCV loaders (Binance REST, Yahoo via `yfinance`, CSV/Parquet), safe expression DSL, Numba bar backtester, LLM providers, parallel ideation, SQLite storage, reports, TUI/dashboard.
- E0001 fetched 3,260 daily BTCUSDT bars from 1 January 2018 through 4 December 2026, tested 35 offline-template candidates, and accepted zero.

### Material weaknesses

1. **The advertised OOS set is not unseen.** `raw_score()` includes OOS Sharpe; the pipeline ranks all evaluations and sends leaders/failures back to the next generation. Repeated generations therefore select on the stated OOS period.
2. **“Walk-forward” is mislabeled.** The implementation splits one already-selected strategy's returns into equal chunks. It does not train/select on a rolling window and evaluate on the next untouched window.
3. **The DSR is insufficient as implemented.** It is calculated on full-sample returns after iterative selection. Trial counting is correlation-clustered heuristically and does not capture all human/agent decisions across runs, symbols, prompts, thresholds, and discarded experiments.
4. **Execution fidelity is preliminary.** Bars, next-open fills, fixed basis-point costs, and conservative same-bar stop ordering are reasonable for screening, but there is no spread series, funding/borrow, impact, latency, queue model, partial fills, venue outages, leverage/liquidation, or capacity model.
5. **Data provenance is weak.** No immutable manifest/checksum is written for downloaded data; Yahoo is unsuitable as a production-quality point-in-time equities source; Binance support is spot OHLCV only and is capped at 200,000 bars.
6. **Reproducibility is incomplete.** Dependencies have lower bounds but no lock file. There are no tagged releases or published real-data experiment artifacts.
7. **The impressive demo is synthetic by design.** The generator plants calendar, rebound, and regime effects. It tests machinery, not market viability.

### Adopt, fork, adapt, or replace?

**Recommendation: fork for provenance and audit; adapt selectively; replace the validation core.** Retain the safe DSL, causal-indicator tests, experiment reporting ideas, and perhaps the fast bar screener. Do not treat its swarm, robustness gate, or dashboard as the Quant Research Lab foundation.

For early crypto research, use a small custom research harness plus a mature engine for independent reproduction:

- **Freqtrade** is the most practical low-cost crypto baseline and includes explicit look-ahead analysis ([documentation](https://www.freqtrade.io/en/latest/lookahead-analysis/)).
- **NautilusTrader** is the preferred later high-fidelity engine for event-driven replay, order books, configurable fill/fee/latency models, and matching backtest/live semantics ([overview](https://nautilustrader.io/docs/latest/concepts/overview/)).
- **LEAN** is the best broad multi-asset alternative, is Apache-2.0, and supports local research/backtest/live workflows ([official repository](https://github.com/QuantConnect/Lean)).
- **vectorbt** is useful for rapid vectorised screening, but its Commons Clause licence needs legal review before commercial product use ([licence](https://github.com/polakowo/vectorbt/blob/master/LICENSE.md)).
- **TradingAgents/FinGPT** are research comparators, not validation engines. TradingAgents reports multi-agent improvements ([paper](https://openreview.net/pdf/bf4d31f6b4162b5b1618ab5db04a32aec0bcbc25.pdf)), while the newer look-ahead-free benchmark materially weakens the inference that role-playing agents create alpha.

## 3. Codex Cloud suitability and limitations

Codex Cloud is well suited to bounded research, code changes, data acquisition, backtests that fit one task, independent reviews, and committing results. Each task uses an isolated workspace; new tasks cannot recover another task's uncommitted changes. Saved VM state is normally recoverable for up to seven days after the last start/resume, so Git is the durable system of record ([OpenAI: Using Codex Cloud](https://help.openai.com/en/articles/20001545-using-codex-cloud)).

It is not an indefinite daemon, scheduler, market-data recorder, or reliable long-running trading host. Compute shape, task duration, and concurrency should be treated as service constraints rather than contractual research capacity. Network access and secrets are environment-controlled. Usage is variable, may have five-hour and weekly allowances, and cloud tasks can consume more allowance than local work; API use is separately billed ([OpenAI usage guidance](https://help.openai.com/en/articles/20001516-managing-usage-with-gpt-6-astra-in-work-and-codex)).

Practical model:

- One task = one pre-registered experiment or one infrastructure change.
- Commit configurations and results at every terminal state.
- Parallel tasks use separate branches and non-overlapping experiment IDs.
- A reviewer task audits another task's committed result.
- Scheduling and continuous ingestion belong on ManchNAS or an external scheduler, not an interactive Codex task.
- `AGENTS.md` provides durable repository instructions and is an officially recommended place for project context ([OpenAI workflow guidance](https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex)).

This workflow can use the existing Codex subscription for research tasks without an application-level LLM API. The upstream program's own runtime LLM calls are different: running its OpenAI/Gemini/Anthropic providers requires separately billed API credentials. Start with Codex-authored hypotheses written to Git and deterministic local backtests; add API-driven generation only if a controlled comparison shows incremental value.

## 4. Ranked research directions

Scores are 1 (poor) to 5 (strong). Commercial potential is risk-adjusted and capacity-appropriate, not maximum theoretical return.

| Rank | Direction | Commercial | Feasibility | Data | Cost | Rationale |
|---:|---|---:|---:|---:|---:|---|
| 1 | Liquid crypto spot/perpetual cross-sectional momentum and short-horizon reversal, with funding/turnover constraints | 3 | 5 | 5 | 5 | Simple, falsifiable, broad free data, conventional baseline; likely crowded but suitable for testing the research process. |
| 2 | Crypto spot–perpetual basis/funding and relative-value carry | 4 | 4 | 4 | 4 | Clear economic mechanism and market-neutral potential; needs derivative/funding history, venue and liquidation-risk modelling. |
| 3 | Cross-venue crypto price/liquidity dislocations at small capacity | 4 | 2 | 3 | 3 | Small operator may exploit fragmented venues; realistic latency, transfer, inventory, fee tier, and fill data are essential. |
| 4 | Prediction-market relative value and logical consistency | 4 | 3 | 3 | 4 | Niche and capacity-limited, where small capital may help; legal/access, resolution, oracle, and thin-book risks are substantial. |
| 5 | Intraday crypto seasonality/event effects | 3 | 4 | 5 | 5 | Cheap to test and transparent; high multiple-testing danger and rapid decay require strict pre-registration. |
| 6 | Medium-frequency ETF/futures trend and carry | 2 | 4 | 3 | 3 | Robust conventional benchmark but unlikely to be proprietary; good control group for AI value. |
| 7 | LLM news/sentiment directional equity trading | 1 | 2 | 2 | 2 | Point-in-time news is costly and recent look-ahead-free results find beta rather than alpha. Defer. |
| 8 | HFT/market making | 2 | 1 | 1 | 1 | Infrastructure, queue data, fees, and latency dominate; not credible in Codex Cloud or with bar data. |

## 5. Experimental architecture

Keep the first phase intentionally small:

```text
acquisition scripts -> immutable raw files outside Git -> versioned manifests/checksums
                    -> canonical Parquet tables -> deterministic feature/signal functions
                    -> fast screening engine -> sealed validation runner
                    -> independent mature-engine reproduction -> immutable result bundle
                    -> experiment register / decision log / report
```

Required modules are data provenance, strategy specification, deterministic backtest, validation, and reporting. Portfolio construction, paper trading, execution, dashboards, agent orchestration, and live monitoring remain out of scope until a strategy passes Phase 2.

See `ARCHITECTURE.md` for interfaces and deployment boundaries.

## 6. Methodology and success criteria

The complete protocol is in `METHODOLOGY.md`. Core requirements:

- Point-in-time data and a timestamped decision/fill model.
- Development data for hypothesis work, rolling validation for selection, and a sealed final holdout used once.
- Purging/embargo where labels or holdings overlap splits.
- Trial-family accounting across every strategy, parameter, prompt, seed, universe, and rerun.
- Search-aware inference: Deflated Sharpe plus PBO/CSCV or a stationary-bootstrap SPA/Reality Check. DSR was specifically designed to address selection bias and non-normal returns ([Bailey & López de Prado](https://doi.org/10.2139/ssrn.2460551)); PBO directly estimates backtest-overfit risk ([Bailey et al.](https://escholarship.org/uc/item/4w1110bb)); Harvey, Liu and Zhu show why finance requires higher discovery hurdles under multiple testing ([NBER](https://www.nber.org/papers/w20592)).
- Net performance across regimes and seeds, with uncertainty intervals and capacity/cost sensitivity.

A concept only advances to paper trading if it meets all pre-registered thresholds, including positive sealed-holdout net return, probabilistic/search-adjusted evidence, stability across regimes/venues, acceptable drawdown, and a plausible economic mechanism. AI only “adds value” if the AI arm beats a time- and trial-budget-matched conventional search arm on untouched data across repeated experiment families.

## 7. Phased plan

### Phase 0 — integrity foundation (now)

Freeze provenance, correct validation terminology, implement immutable dataset/trial manifests, and establish deterministic benchmarks. No LLM API, dashboard, or execution.

### Phase 1 — cheap falsification

Run E0002–E0006 from the experiment register: reproduce upstream results on immutable data, benchmark simple crypto strategies, implement proper nested walk-forward/PBO, estimate realistic costs, and compare single-agent/AI/conventional search under equal budgets.

### Phase 2 — independent confirmation

Reproduce any survivor in Freqtrade or NautilusTrader; test a second venue, regime, and cost model; then open the sealed holdout exactly once. Reject aggressively.

### Phase 3 — paper observation

Move only surviving code and manifests to ManchNAS. Collect live market data and shadow signals for at least 8–12 weeks or enough independent decisions to meet the pre-registered power target. Compare realised fills and costs with assumptions.

### Phase 4 — tiny-capital live trial

Requires a separate user decision and risk plan. Start with hard exchange-side limits, kill switches, human approval, and capital small enough that total loss is acceptable.

## 8. Codex Cloud versus ManchNAS

**Keep in Codex Cloud:** literature/source review, hypotheses, code, unit/property tests, bounded data pulls, historical experiments, report generation, code review, and independent red-team tasks.

**Move to ManchNAS only after merit is shown:** bulk immutable data lake, scheduled ingestion, databases, long optimisations, continuous paper trading, live feed capture, monitoring, secrets, exchange adapters, and eventual execution. Containerise the deterministic components; do not deploy the Codex chat/task itself as a service.

## 9. Successive and parallel Codex tasks

Use an append-only experiment registry and branch ownership. A coordinator task assigns IDs; worker tasks commit one bounded result; reviewer tasks audit committed artifacts. Shared data manifests are content-addressed, so tasks can identify identical inputs without committing raw files. Merge common schema/test work before launching dependent experiments. Never have multiple tasks edit the same register row or central module concurrently.

Parallelism increases hypothesis throughput, which increases false-discovery risk. The trial ledger must count every parallel branch, including abandoned and invalid candidates. Consolidation is a statistical operation, not merely a Git merge.

## 10. First inexpensive experiments

1. **E0002 — upstream reproducibility:** pin one Binance dataset and rerun fixed seeds/configurations; verify hashes and compare outputs.
2. **E0003 — validation repair:** demonstrate OOS contamination in the current loop, implement nested rolling selection plus a sealed holdout, and quantify performance decay.
3. **E0004 — conventional baselines:** grid a small pre-registered family of time-series momentum, cross-sectional momentum, mean reversion, and buy/hold/cash controls.
4. **E0005 — cost/capacity stress:** use observed spreads/funding where available and conservative impact tiers; find break-even cost and capital.
5. **E0006 — AI incremental-value ablation:** equalise wall time and trial count across random/grid/Bayesian conventional search, one Codex hypothesis task, and role-separated Codex tasks. Judge only on untouched windows.
6. **E0007 — second-venue confirmation:** reproduce any survivor on Kraken or Coinbase with identical frozen rules.

Free initial crypto data are practical: Binance publishes daily/monthly public archives with checksums ([official repository](https://github.com/binance/binance-public-data)); Kraken provides full trade and OHLCVT downloads through 30 September 2026 ([Kraken trade history](https://support.kraken.com/articles/360047543791-downloadable-historical-market-data-time-and-sales-), [OHLCVT](https://support.kraken.com/au/articles/360047124832-downloadable-historical-ohlcvt-open-high-low-close-volume-trades-data)). Paid depth data should be deferred; Databento supports metered cost estimates before download if later required ([documentation](https://databento.com/docs/api-historical/basics/metered-pricing?lang=python)).

## Bottom line

Proceed, but change the question from “can an agent swarm find profitable strategies?” to “does a controlled, fully logged AI-assisted research arm produce more sealed-holdout net alpha per dollar and per trial than conventional research?” The upstream project is a useful prototype to falsify and improve, not evidence that the answer is yes.

