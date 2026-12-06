"""Evaluate fixed ETF session exposure from a checksum-pinned daily archive."""

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

from atsa.backtest.etf_rotation import adjusted_opens
from atsa.backtest.etf_sessions import session_multipliers
from atsa.backtest.metrics import max_drawdown, sharpe

SYMBOLS = ("SPY", "QQQ", "IWM", "EFA")
WINDOWS = ((2009, 2016), (2017, 2024))
COSTS = (0, 1, 3)
PRICE_COLUMNS = ("open", "high", "low", "close", "adj_close")


def load_market(path, digest):
    checksum = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            checksum.update(block)
    if checksum.hexdigest() != digest:
        raise ValueError("Price archive did not match the registered SHA-256")
    panel = (
        pl.scan_parquet(path)
        .select(pl.col("date").cast(pl.Date), "ticker", *PRICE_COLUMNS, "volume", "dividends", "stock_splits", "source")
        .filter(pl.col("ticker").is_in(SYMBOLS) &
                pl.col("date").is_between(date(2008, 1, 1), date(2024, 12, 31)))
        .sort("date")
        .collect()
    )
    calendar, assets = None, {}
    for symbol in SYMBOLS:
        frame = panel.filter(pl.col("ticker") == symbol)
        days = frame["date"].to_list()
        if not days or len(set(days)) != len(days) or any(day.weekday() >= 5 for day in days):
            raise ValueError(f"{symbol} has missing, duplicated or weekend prices")
        if calendar is not None and days != calendar:
            raise ValueError(f"{symbol} does not share SPY's trading sessions")
        calendar = days
        prices = frame.select(PRICE_COLUMNS).to_numpy()
        if not np.all(np.isfinite(prices) & (prices > 0)):
            raise ValueError(f"{symbol} contains invalid price data")
        opening, high, low, close, adjusted_close = prices.T
        if np.any((opening > high) | (opening < low) | (close > high) | (close < low)):
            raise ValueError(f"{symbol} contains inconsistent OHLC rows")
        volume, dividends, splits = frame.select("volume", "dividends", "stock_splits").to_numpy().T
        if not np.all(np.isfinite([volume, dividends, splits])) or np.any(
            (volume <= 0) | (dividends < 0) | (splits < 0)
        ):
            raise ValueError(f"{symbol} contains invalid volume or corporate actions")
        assets[symbol] = {
            "opens": adjusted_opens(opening, close, adjusted_close),
            "closes": adjusted_close,
            "dollar_volume": close * volume,
            "ex_dividend": dividends > 0,
            "split_rows": int(np.count_nonzero(splits)),
            "providers": dict(frame.group_by("source").len().sort("source").iter_rows()),
        }
    years = np.array([day.year for day in calendar])
    counts = {str(year): int(np.count_nonzero(years == year)) for year in range(2008, 2025)}
    if any(not 245 <= count <= 255 for count in counts.values()):
        raise ValueError(f"Unexpected calendar coverage: {counts}")
    return years, assets, counts


def summarize(multipliers, years):
    annual = {str(year): float(np.prod(multipliers[years == year]) - 1) for year in np.unique(years)}
    equity = np.r_[1.0, np.cumprod(multipliers)]
    return {
        "net_return": float(equity[-1] - 1),
        "annualized_return": float(equity[-1] ** (1 / len(annual)) - 1),
        "annual_net": annual,
        "sampled_max_drawdown": max_drawdown(equity),
        "annualized_sharpe": sharpe(multipliers - 1, 252),
    }


def score(asset, years, first, last):
    selected = np.flatnonzero((years >= first) & (years <= last))
    start, stop = selected[0], selected[-1] + 1
    if start < 2:
        raise ValueError("Missing lagged session inputs")
    opens = asset["opens"][start:stop]
    closes = asset["closes"][start - 1:stop]
    ex_dividend = asset["ex_dividend"][start:stop]
    volume = asset["dollar_volume"][start - 2:stop - 2]
    scores = {
        str(cost): {arm: summarize(multipliers, years[start:stop])
                    for arm, multipliers in session_multipliers(opens, closes, ex_dividend, cost).items()}
        for cost in COSTS
    }
    gross = session_multipliers(opens, closes, ex_dividend, 0)
    break_even = {
        arm: float(10_000 * np.tanh(np.mean(np.log(gross[arm])) / 2))
        for arm in ("overnight", "daytime")
    }
    return {
        "scores": scores,
        "per_side_break_even_bps": break_even,
        "max_lagged_dollar_volume_fraction": float(np.max(10_000 / volume)),
        "ex_dividend_sessions": int(np.count_nonzero(ex_dividend)),
    }


def gate(result):
    stress = result["scores"]["3"]
    trial = stress["overnight"]
    return {
        "positive_net": trial["net_return"] > 0,
        "beats_daytime": trial["net_return"] > stress["daytime"]["net_return"],
        "six_positive_years": sum(value > 0 for value in trial["annual_net"].values()) >= 6,
        "drawdown_under_20pct": trial["sampled_max_drawdown"] < 0.20,
        "positive_ex_dividend_excluded": stress["overnight_ex_dividend_excluded"]["net_return"] > 0,
        "volume_limit": result["max_lagged_dollar_volume_fraction"] < 0.0001,
    }


def replay(path, digest):
    years, assets, sessions = load_market(path, digest)
    results, gates = {}, {}
    for first, last in WINDOWS:
        key = f"{first}-{last}"
        results[key] = {symbol: score(asset, years, first, last) for symbol, asset in assets.items()}
        gates[key] = {symbol: gate(result) for symbol, result in results[key].items()}
    return {
        "source_sha256": digest,
        "asset_sources": {symbol: {"providers": asset["providers"], "split_rows": asset["split_rows"]}
                          for symbol, asset in assets.items()},
        "session_counts": sessions,
        "results": results,
        "gate": gates,
        "advanced": all(all(checks.values()) for window in gates.values() for checks in window.values()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    source = json.loads(Path(__file__).with_name("E0012-source.json").read_text())
    result = replay(args.archive, source["sha256"])
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")
