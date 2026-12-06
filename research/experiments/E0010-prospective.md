# E0010 daily prospective evaluation

The first observation starts at the 7 December 2026 UTC open. The fixed E0004 universe, rules and benchmarks are evaluated at 10 and 20 basis points per traded dollar. The run uses completed public Binance Spot candles with a 60-day warmup and rejects incomplete or unaligned input. Each snapshot reconstructs marks from the same opening date and keeps simulated positions open at the current data cutoff. It places no paper or live orders.

The GitHub Actions workflow is configured to run daily at 00:37 UTC (10:37 am Brisbane). GitHub starts scheduled workflows from the default branch. Each successful run has a JSON artifact with 30-day retention and contains the cumulative equity series, costs, and source-response hashes. Keeping a snapshot from an earlier run makes upstream revisions observable by comparing overlapping marks. The workflow requires only public data and read-only repository permissions. A failed download fails the run.

The 12-week review gate is an observation period for fixed controls. E0004 rejected all three rules for promotion. E0010 tracks their forward behavior alongside equal weight and cash while other strategy families can be investigated separately. Historical smoke reports carry a distinct mode and have no prospective evidentiary value.

```sh
python research/experiments/E0010-prospective.py /tmp/e0010-smoke.json --historical-smoke
python research/experiments/E0010-prospective.py /tmp/e0010-result.json
```
