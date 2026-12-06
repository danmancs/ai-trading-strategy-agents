# Experimental architecture and deployment boundary

## Phase 0/1 components

| Component | Responsibility | Initial implementation |
|---|---|---|
| Acquisition | Download immutable public data and metadata | Small idempotent Python CLIs; Binance/Kraken first |
| Manifest | Hash files, record URLs, retrieval time, schema, licences/terms | JSON/YAML committed to Git |
| Canonical store | Normalised point-in-time tables | Partitioned Parquet outside Git |
| Hypothesis spec | Economic rationale, rules, search space, timestamps | Versioned YAML plus experiment record |
| Screening | Fast deterministic candidate evaluation | Retain/adapt current DSL/Numba code or vectorised NumPy/Polars |
| Validation | Nested rolling splits, purging/embargo, PBO/DSR/bootstrap | New independent module; never import selection state |
| Reproduction | Confirm finalists in different simulator | Freqtrade first; NautilusTrader for event/order-book work |
| Reporting | Immutable metrics, plots, diagnostics, provenance | Markdown + JSON/Parquet artifacts |

## Interfaces

- Acquisition emits `dataset_manifest.json` and raw/canonical content hashes.
- A strategy is a pure function from timestamped inputs to desired position/order intent.
- A simulator consumes frozen strategy code, a manifest, and an execution config; it emits event/trade/return ledgers.
- Validation consumes ledgers for the complete registered trial family; it cannot generate or mutate strategies.
- Reports contain code commit, environment lock hash, data hashes, configuration, seeds, full trial count, and rejection reason.

## Explicit non-goals

No production broker adapter, live order placement, comprehensive dashboard, autonomous daemon, distributed orchestrator, or permanent LLM service during Phase 0/1.

## Codex Cloud

Use for repository work, bounded downloads, historical runs, documentation, and review. Each task owns a branch and experiment ID. Git commits are the handoff protocol.

## ManchNAS

Later Docker services may own object/Parquet storage, scheduled ingestion, an experiment database, paper-trading event capture, secrets, monitoring, and execution. Promote only deterministic, pinned artifacts. The NAS should not depend on an open Codex conversation or ephemeral cloud workspace.

