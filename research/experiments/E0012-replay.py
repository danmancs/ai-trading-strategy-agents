"""Run the registered monthly ETF development screen on a pinned release snapshot."""

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

from atsa.backtest.etf_rotation import adjusted_opens, target_allocations
from atsa.backtest.metrics import max_drawdown, sharpe
from atsa.backtest.portfolio import simulate

SYMBOLS = ("SPY", "EFA", "IEF", "GLD", "VNQ", "SHY")
WINDOWS = ((2009, 2016), (2017, 2024))
COSTS = (5, 15)


def load(path, expected_sha):
    with path.open("rb") as handle:
        actual_sha = hashlib.file_digest(handle, "sha256").hexdigest()
    if actual_sha != expected_sha:
        raise ValueError("Archive SHA-256 does not match the recorded source")
    panel = (
        pl.scan_parquet(path)
        .filter(pl.col("ticker").is_in(SYMBOLS))
        .select(pl.col("date").cast(pl.Date), "ticker", "open", "close", "adj_close", "source")
        .filter(pl.col("date").is_between(date(2008, 1, 1), date(2024, 12, 31)))
        .sort("date")
        .collect()
    )
    dates, open_, close_, sources = None, [], [], {}
    for symbol in SYMBOLS:
        asset = panel.filter(pl.col("ticker") == symbol)
        days = asset["date"].to_list()
        if not days or len(days) != len(set(days)) or any(day.weekday() >= 5 for day in days):
            raise ValueError(f"{symbol} missing, duplicated, or contains weekend sessions")
        if dates is None:
            dates = days
        elif dates != days:
            raise ValueError(f"{symbol} calendar differs from SPY")
        bars = asset["adj_close"].to_numpy()
        open_.append(adjusted_opens(asset["open"].to_numpy(), asset["close"].to_numpy(), bars))
        close_.append(bars)
        sources[symbol] = dict(asset.group_by("source").len().sort("source").iter_rows())
    years = np.array([day.year for day in dates])
    counts = {int(year): int(np.sum(years == year)) for year in range(2008, 2025)}
    if any(not 245 <= count <= 255 for count in counts.values()):
        raise ValueError(f"Expected complete calendar years, got {counts}")
    return dates, np.column_stack(open_), np.column_stack(close_), sources, counts


def period(dates, open_, closes, first, last, cost):
    selected = [index for index, day in enumerate(dates) if first <= day.year <= last]
    start, stop = selected[0], selected[-1] + 1
    month_starts = [index for index in selected if index == start or dates[index].month != dates[index - 1].month]
    targets = {}
    for index in month_starts:
        for name, allocation in target_allocations(closes, index).items():
            targets.setdefault(name, {})[index - start] = allocation
    years = np.array([day.year for day in dates[start:stop]])
    output = {}
    for name, weights in targets.items():
        result = simulate(open_[start:stop], closes[start:stop], weights, cost_bps=cost)
        annual = {str(year): float(np.prod(1 + result.returns[years == year]) - 1) for year in range(first, last + 1)}
        output[name] = {
            "net_return": float(result.equity[-1] - 1),
            "annualized_return": float(result.equity[-1] ** (1 / len(annual)) - 1),
            "annualized_sharpe": sharpe(result.returns, 252),
            "max_drawdown": max_drawdown(result.equity),
            "calendar_returns": annual,
            "annual_turnover": float(np.sum(result.traded_notional / result.equity[:-1]) / len(annual)),
        }
    return output


def replay(path, digest):
    dates, opens, closes, sources, counts = load(path, digest)
    results = {f"{first}-{last}": {str(cost): period(dates, opens, closes, first, last, cost) for cost in COSTS}
               for first, last in WINDOWS}
    gate = {}
    for name in ("trend", "rotation"):
        by_window = {}
        for window, costs in results.items():
            scores = costs["15"]
            trial = scores[name]
            checks = {
                "positive_net": trial["net_return"] > 0,
                "positive_in_six_calendar_years": sum(x > 0 for x in trial["calendar_returns"].values()) >= 6,
                "drawdown_under_20pct": trial["max_drawdown"] < 0.20,
                "beats_equal_weight": trial["net_return"] > scores["equal_weight"]["net_return"],
                "beats_sixty_forty": trial["net_return"] > scores["sixty_forty"]["net_return"],
            }
            by_window[window] = checks
        gate[name] = {"advanced": all(all(checks.values()) for checks in by_window.values()), "windows": by_window}
    return {"source_sha256": digest, "source_counts": sources, "session_counts": counts, "gate": gate, "results": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = json.loads(Path(__file__).with_name("E0012-source.json").read_text())
    args.output.write_text(json.dumps(replay(args.archive, source["sha256"]), sort_keys=True, indent=2) + "\n")
