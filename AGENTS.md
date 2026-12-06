# Quant Research Lab agent instructions

## Mission

Find a small number of repeatable, capacity-appropriate market inefficiencies. The product is validated net alpha, not an agent demo, a high backtest count, or an attractive dashboard.

Keep testing distinct sources of return across markets until a candidate has credible evidence of consistent net revenue. Completion requires positive performance after realistic costs on an untouched holdout, independent replication, risk and capacity checks, and prospective no-order evidence. The daily E0010 evaluator observes fixed controls and is an intermediate milestone.

## Current status

- Quant Research Lab lives in `danmancs/ai-trading-strategy-agents`, a GitHub fork of `roan-maverick/ai-trading-strategy-agents` based on upstream commit `545c176`.
- The upstream software is useful as an auditable prototype and strategy-DSL test harness, but is not accepted as the statistical foundation. Read `docs/quant-research-lab/INITIAL_ASSESSMENT.md` before changing it.
- The current out-of-sample claim is invalid for iterative discovery because OOS results are used to rank and evolve later candidates. Treat all existing results as development results.
- No strategy has demonstrated commercial viability. Experiment E0001 rejected all 35 candidates.

## Hard constraints

- Do not place real or paper orders, create exchange or broker credentials, buy data, or incur external cost without explicit user approval. Initial work is offline historical research only.
- AI may propose hypotheses, write code, and interpret results. Deterministic code must compute every signal, fill, cost, metric, and statistical test.
- Never use a sealed holdout for selection, prompting, ranking, mutation, threshold setting, debugging, or stopping decisions. An experiment that touches it is finished; record the result and define a new future holdout before further development.
- Register every trial, including failures and parameter variants, before viewing its validation result. Never delete an unsuccessful experiment.
- Synthetic data proves software behavior only. It is never evidence of market profitability.
- Report net results after fees, spread, slippage, funding/borrow, latency assumptions, and realistic size constraints.
- Prefer simple benchmarks and conventional systematic searches before adding an LLM or multi-agent layer.

## Required workflow

1. Select an item from `research/BACKLOG.md` and add a pre-registration entry to `research/EXPERIMENTS.md`.
2. Record the hypothesis, economic mechanism, universe, point-in-time data, decision timestamps, cost model, benchmarks, metrics, rejection thresholds, and the exact development/validation/holdout split.
3. Pin code and data provenance. Store large data outside Git; commit manifests, checksums, acquisition scripts, schemas, and small fixtures.
4. Add tests for causality, timestamp alignment, corporate actions where applicable, and cost accounting before running a large search.
5. Compare against buy-and-hold/cash and at least one simple strategy-family benchmark.
6. Apply search-aware inference across the complete trial family. Prefer PBO/CSCV plus Deflated Sharpe or a stationary-bootstrap SPA/Reality Check; do not treat a nominal Sharpe threshold as significance.
7. Commit the immutable experiment configuration, results, diagnostics, and decision. Update the backlog and decision log.

## Engineering standards

- Python 3.10+; use the repository virtual environment when present.
- Run `.venv/bin/pytest -q` and `.venv/bin/ruff check .` before claiming completion.
- Keep research, data, execution, and reporting modules separable. Do not build production execution or a dashboard during Phase 0/1.
- Favor small, reviewable changes. Preserve the MIT license and upstream history.
- Never put secrets, raw credentials, or large market datasets in Git.

## Coordination across Codex tasks

- One task owns one experiment ID or one scoped infrastructure change.
- Use a branch named `experiment/E####-short-name` or `infra/I####-short-name`.
- The experiment register is append-only. Merge shared schema/test changes before launching dependent parallel experiments.
- An independent reviewer task should challenge timestamp alignment, leakage, costs, multiple testing, and reproducibility before an experiment is promoted.
- Commit often; a new cloud task has a separate workspace and cannot see another task's uncommitted files.
