"""Replay the preregistered SOL and ETH SuperTrend comparison."""

import argparse
import csv
import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from atsa.backtest.metrics import max_drawdown, sharpe
from atsa.backtest.supertrend_replay import PRINCIPAL, backtest, target_paths, trend_states

BASE = "https://data.binance.vision/data/futures/um"
YEARS = (2022, 2024)
SYMBOLS = ("SOLUSDT", "ETHUSDT")
STEP = 7_200_000
COSTS = (8, 20)
REPAIRS = {
    ("SOLUSDT", "klines"): ("2022-02-26", "2022-02-27", "2022-02-28", "2022-04-01", "2022-04-02"),
    ("SOLUSDT", "markPriceKlines"): ("2022-10-02",),
    ("ETHUSDT", "markPriceKlines"): ("2022-10-02",),
}


def midnight(year, month=1):
    return int(datetime(year, month, 1, tzinfo=timezone.utc).timestamp() * 1000)


def archive(cache, symbol, month, kind, manifest, cadence="monthly"):
    funding = kind == "fundingRate"
    label = kind if funding else "2h"
    filename = f"{symbol}-{label}-{month}.zip"
    directory = f"{kind}/{symbol}" + ("" if funding else "/2h")
    prefix = "daily-" if cadence == "daily" else ""
    path = cache / f"{prefix}{kind}-{filename}"
    expected = Path(f"{path}.CHECKSUM").read_text().split()[0].lower()
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != expected:
        raise ValueError(f"Checksum mismatch for {path}")
    manifest[path.name] = {"sha256": digest, "url": f"{BASE}/{cadence}/{directory}/{filename}"}
    with ZipFile(path) as bundle:
        with bundle.open(bundle.namelist()[0]) as stream:
            rows = list(csv.reader(io.TextIOWrapper(stream, encoding="utf-8-sig")))
    if rows and rows[0][0] in {"open_time", "calc_time"}:
        rows.pop(0)
    if not rows:
        raise ValueError(f"No data in {path}")
    return rows


def load_prices(cache, symbol, months, kind, grid, manifest, repairs=None):
    rows = [row for month in months for row in archive(cache, symbol, month, kind, manifest)]
    monthly_stamps = np.array([int(row[0]) for row in rows])
    if np.any(np.diff(monthly_stamps) <= 0):
        raise ValueError(f"Unordered or duplicated {symbol} {kind} monthly bars")
    if repairs is None:
        repairs = REPAIRS.get((symbol, kind), ()) if months[0] == "2021-12" else ()
    if repairs:
        daily_rows = [row for day in repairs for row in archive(cache, symbol, day, kind, manifest, cadence="daily")]
        rows = sorted(rows + daily_rows, key=lambda row: int(row[0]))
    stamps = np.array([int(row[0]) for row in rows], dtype=np.int64)
    closes = np.array([int(row[6]) for row in rows], dtype=np.int64)
    if not np.array_equal(stamps, grid) or not np.array_equal(closes, grid + STEP - 1):
        raise ValueError(f"Missing, unordered or invalid {symbol} {kind} candles")
    values = np.asarray([[float(row[index]) for index in (1, 2, 3, 4)] for row in rows])
    if not np.all(np.isfinite(values) & (values > 0)):
        raise ValueError(f"Invalid OHLC in {symbol} {kind}")
    opening, high, low, close = values.T
    if np.any((high < opening) | (high < close) | (low > opening) | (low > close)):
        raise ValueError(f"Inconsistent OHLC in {symbol} {kind}")
    volume = np.array([float(row[7]) for row in rows])
    if kind == "klines" and not np.all(np.isfinite(volume) & (volume > 0)):
        raise ValueError(f"Invalid quote volume in {symbol} {kind}")
    return values, volume


def funding_rates(cache, symbol, months, start, count, manifest):
    rows = [row for month in months for row in archive(cache, symbol, month, "fundingRate", manifest)]
    rates = np.zeros(count)
    previous, previous_interval = -1, None
    for stamp, hours, rate in rows:
        delta, interval, value = int(stamp) - start, int(hours) // 2, float(rate)
        index = (delta + STEP // 2) // STEP
        if not (previous < index < count and abs(delta - index * STEP) <= 5_000
                and int(hours) in (2, 4, 8) and np.isfinite(value)):
            raise ValueError(f"Unexpected funding timestamp or rate for {symbol}: {stamp}, {hours}, {rate}")
        if previous < 0 and index >= 4:
            raise ValueError(f"Missing first funding event for {symbol}: {stamp}")
        if previous >= 0 and index - previous not in (interval, previous_interval):
            raise ValueError(f"Missing funding event for {symbol}: {stamp}")
        rates[index] = value
        previous, previous_interval = index, interval
    if count - previous > 4:
        raise ValueError(f"Missing year-end funding data for {symbol}")
    return rates, len(rows)


def result_metrics(output, quarters):
    equity = output.pop("equity")
    starts = np.r_[0, np.flatnonzero(quarters[1:] != quarters[:-1]) + 1]
    stops = np.r_[starts[1:], len(quarters)]
    return output | {
        "net_return": float(equity[-1] / PRINCIPAL - 1),
        "max_drawdown": max_drawdown(equity),
        "annualized_sharpe": sharpe(equity[1:] / equity[:-1] - 1, 365 * 12),
        "quarter_return": {str(quarters[first]): float(equity[last] / equity[first] - 1)
                           for first, last in zip(starts, stops, strict=True)},
    }


def evaluate(cache, symbol, year, manifest):
    months = [f"{year}-{month:02d}" for month in range(1, 13)]
    history = [f"{year - 1}-12", *months]
    start = midnight(year)
    grid = np.arange(midnight(year - 1, 12), midnight(year + 1), STEP)
    warmup = int(np.searchsorted(grid, start))
    trade, volume = load_prices(cache, symbol, history, "klines", grid, manifest)
    mark, _ = load_prices(cache, symbol, history, "markPriceKlines", grid, manifest)
    funding, funding_events = funding_rates(cache, symbol, months, start, len(grid) - warmup, manifest)
    quarters = (grid[warmup:].astype("datetime64[ms]").astype("datetime64[M]").astype(int) % 12) // 3 + 1
    opens, high, low, closes = trade.T
    signals = target_paths(*trend_states(high, low, closes), warmup)
    metrics = {
        str(cost): {arm: result_metrics(backtest(path, opens, closes, mark, volume, funding, warmup, cost), quarters)
                    for arm, path in signals.items()}
        for cost in COSTS
    }
    trial = metrics["20"]["filtered"]
    gates = {
        "positive_net": trial["net_return"] > 0,
        "beats_unfiltered": trial["net_return"] > metrics["20"]["unfiltered"]["net_return"],
        "beats_ema_only": trial["net_return"] > metrics["20"]["ema_only"]["net_return"],
        "three_positive_quarters": sum(value > 0 for value in trial["quarter_return"].values()) >= 3,
        "drawdown_under_20pct": trial["max_drawdown"] < 0.20,
        "collateral_limit": trial["minimum_intrabar_equity_usd"] >= PRINCIPAL / 2,
        "volume_limit": trial["max_prior_quote_volume_fraction"] <= 0.005,
    }
    return {"warmup_bars": warmup, "test_bars": len(quarters), "funding_events": funding_events,
            "metrics": metrics, "gate": gates}


def replay(cache):
    manifest = {}
    results = {str(year): {symbol: evaluate(cache, symbol, year, manifest) for symbol in SYMBOLS} for year in YEARS}
    return {"results": results, "source_archives": manifest,
            "advanced": all(all(trial["gate"].values()) for year in results.values() for trial in year.values())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(replay(args.cache), sort_keys=True, indent=2, allow_nan=False) + "\n")
