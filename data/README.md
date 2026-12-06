# Market data policy

Large market datasets are not committed to Git.

For every dataset, commit an acquisition script and a manifest containing source URL/API, retrieval timestamp, venue, instruments, fields, time coverage, timezone, adjustment rules, missing-data policy, upstream terms/licence link, file sizes, and SHA-256 hashes. Raw files are immutable; derived files reference parent hashes and transformation commit.

Preferred no-cost starting sources:

- Binance public archives for spot/futures klines, trades and aggregate trades.
- Kraken downloadable trades/OHLCVT for second-venue confirmation.
- Exchange public APIs only for bounded refreshes, not undocumented bulk scraping.

Use `data/raw/`, `data/canonical/`, and `data/cache/` locally or on ManchNAS. These directories must remain ignored. Commit only small test fixtures whose redistribution terms allow it.

