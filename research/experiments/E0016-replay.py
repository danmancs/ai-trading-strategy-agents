"""Validate the frozen ETH EMA-only baseline on newly reserved historical periods."""

import argparse
import json
import runpy
from pathlib import Path

import numpy as np

from atsa.backtest.supertrend_replay import PRINCIPAL, backtest
from atsa.dsl.indicators import ema

E0015 = runpy.run_path(str(Path(__file__).with_name("E0015-replay.py")))
YEARS = (2021, 2023)
SYMBOL = "ETHUSDT"


def evaluate(cache, year, sources):
    midnight, step = E0015["midnight"], E0015["STEP"]
    start = midnight(year)
    grid = np.arange(midnight(year - 1, 12), midnight(year, 10), step)
    warmup = int(np.searchsorted(grid, start))
    months = [f"{year}-{month:02d}" for month in range(1, 10)]
    archive_months = [f"{year - 1}-12", *months]
    load = E0015["load_prices"]
    price, volume = load(cache, SYMBOL, archive_months, "klines", grid, sources)
    repairs = ("2023-02-24",) if year == 2023 else ()
    mark, _ = load(cache, SYMBOL, archive_months, "markPriceKlines", grid, sources, repairs=repairs)
    funding, count = E0015["funding_rates"](cache, SYMBOL, months, start, len(grid) - warmup, sources)
    quarters = (grid[warmup:].astype("datetime64[ms]").astype("datetime64[M]").astype(int) % 12) // 3 + 1
    opens, _, _, closes = price.T
    direction = np.sign(closes - ema(closes, 200))[warmup - 1:-1]
    if not np.isfinite(direction).all():
        raise ValueError("EMA warmup is incomplete")
    targets = {"ema_only": direction, "long": np.ones_like(direction), "cash": np.zeros_like(direction)}
    metrics = {
        str(cost): {
            arm: E0015["result_metrics"](
                backtest(path, opens, closes, mark, volume, funding, warmup, cost), quarters,
            )
            for arm, path in targets.items()
        }
        for cost in E0015["COSTS"]
    }
    stress = metrics["20"]["ema_only"]
    gate = {
        "positive_net": stress["net_return"] > 0,
        "beats_matched_long": stress["net_return"] > metrics["20"]["long"]["net_return"],
        "two_positive_quarters": sum(value > 0 for value in stress["quarter_return"].values()) >= 2,
        "drawdown_under_20pct": stress["max_drawdown"] < 0.20,
        "collateral_limit": stress["minimum_intrabar_equity_usd"] >= PRINCIPAL / 2,
        "volume_limit": stress["max_prior_quote_volume_fraction"] <= 0.005,
    }
    return {"test_bars": len(quarters), "funding_events": count, "metrics": metrics, "gate": gate}


def replay(cache):
    sources = {}
    results = {str(year): evaluate(cache, year, sources) for year in YEARS}
    return {
        "results": results,
        "source_archives": sources,
        "advanced": all(all(window["gate"].values()) for window in results.values()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(replay(args.cache), sort_keys=True, indent=2, allow_nan=False) + "\n")
