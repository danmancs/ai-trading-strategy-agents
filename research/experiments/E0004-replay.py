"""Replay the registered five-asset conventional benchmark."""

import csv
import hashlib
import json
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

import numpy as np

from atsa.backtest.metrics import max_drawdown, sharpe
from atsa.backtest.portfolio import simulate

SOURCE = "https://data.binance.vision/data/spot/monthly/klines"
SYMBOLS = ("ADAUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT")
YEARS = (2022, 2024)
RULES = ("trend_sma60", "momentum_top2_30d", "reversal_bottom2_3d")
COSTS = (10, 20)
DAY_MS = 86_400_000


def fetch_archive(item):
    name, digest = item
    symbol = name.split("-", 1)[0]
    with urlopen(f"{SOURCE}/{symbol}/1d/{name}", timeout=20) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Archive hash changed: {name}")
    with zipfile.ZipFile(BytesIO(data)) as archive:
        raw = archive.read(name.removesuffix(".zip") + ".csv")
    return name, list(csv.reader(raw.decode("ascii").splitlines()))


def load_panels():
    lines = Path(__file__).with_name("E0004-binance-sha256.txt").read_text().splitlines()
    expected_names = {
        f"{symbol}-1d-{year}-{month:02}.zip"
        for symbol in SYMBOLS for year in YEARS for month in range(1, 13)
    }
    manifest = {}
    for line in lines:
        digest, name = line.split()
        if name in manifest:
            raise ValueError(f"Duplicate archive in the manifest: {name}")
        manifest[name] = digest
    if manifest.keys() != expected_names:
        raise ValueError("Archive manifest does not match the registered panel")
    with ThreadPoolExecutor(max_workers=8) as pool:
        archives = dict(pool.map(fetch_archive, sorted(manifest.items())))
    panels = {}
    for year in YEARS:
        first_ms = int(datetime(year, 1, 1, tzinfo=timezone.utc).timestamp()) * 1000
        count = (date(year + 1, 1, 1) - date(year, 1, 1)).days
        open_, close = np.empty((count, len(SYMBOLS))), np.empty((count, len(SYMBOLS)))
        for column, symbol in enumerate(SYMBOLS):
            rows = [row for month in range(1, 13) for row in archives[f"{symbol}-1d-{year}-{month:02}.zip"]]
            if len(rows) != count:
                raise ValueError(f"{symbol} {year} has {len(rows)} bars, expected {count}")
            for index, (ts, o, h, low, c, v, end, *_) in enumerate(rows):
                timestamp = first_ms + index * DAY_MS
                o, h, low, c, v = map(float, (o, h, low, c, v))
                if int(ts) != timestamp or int(end) != timestamp + DAY_MS - 1:
                    raise ValueError(f"Unaligned candle: {symbol} {ts}")
                if not (np.all(np.isfinite([o, h, low, c, v])) and 0 < low <= min(o, c) <= max(o, c) <= h and v >= 0):
                    raise ValueError(f"Invalid OHLCV: {symbol} {ts}")
                open_[index, column], close[index, column] = o, c
        panels[year] = (open_, close)
    return panels


def make_targets(close, days):
    """Monday targets derived from the prior Sunday close and earlier history."""
    width = close.shape[1]
    targets = {name: {} for name in (*RULES, "equal_weight", "cash")}
    first = days[0]
    for day in days:
        prior = close[day - 1]
        targets["trend_sma60"][day - first] = (prior > close[day - 60:day].mean(axis=0)) / width
        for name, lookback, direction in ((RULES[1], 30, -1), (RULES[2], 3, 1)):
            score = prior / close[day - 1 - lookback] - 1
            eligible = np.argsort(direction * score, kind="stable")[:2]
            weights = np.zeros(width)
            weights[eligible] = 0.5
            targets[name][day - first] = weights
        targets["equal_weight"][day - first] = np.full(width, 1 / width)
    return targets


def evaluate(panels, columns):
    results = {}
    for year, (all_opens, all_closes) in panels.items():
        open_, close = all_opens[:, columns], all_closes[:, columns]
        weekday = date(year, 1, 1).weekday()
        days = [day for day in range(60, len(close)) if (weekday + day) % 7 == 0]
        targets = make_targets(close, days)
        costs = {}
        for cost in COSTS:
            costs[str(cost)] = {}
            for name, weights in targets.items():
                outcome = simulate(open_[days[0]:], close[days[0]:], weights, cost_bps=cost)
                costs[str(cost)][name] = {
                    "net_return": float(outcome.equity[-1] - 1),
                    "sharpe": sharpe(outcome.returns, 365),
                    "max_drawdown": max_drawdown(outcome.equity),
                    "turnover": float(np.sum(outcome.traded_notional / outcome.equity[:-1])),
                }
        results[str(year)] = {"first_trade_index": days[0], "test_days": len(close) - days[0], "costs": costs}
    return results


def relative_return(periods, name):
    gross = [1 + row["costs"]["20"][name]["net_return"] for row in periods]
    benchmark = [1 + row["costs"]["20"]["equal_weight"]["net_return"] for row in periods]
    return float(np.prod(gross) - np.prod(benchmark))


def experiment():
    panels = load_panels()
    columns = list(range(len(SYMBOLS)))
    full = evaluate(panels, columns)
    reduced = {symbol: evaluate(panels, [index for index in columns if index != omitted])
               for omitted, symbol in enumerate(SYMBOLS)}
    gate = {}
    for name in RULES:
        annual = {year: relative_return([row], name) for year, row in full.items()}
        by_omission = {symbol: relative_return(rows.values(), name) for symbol, rows in reduced.items()}
        gate[name] = {
            "annual_excess_20bps": annual,
            "pooled_excess_by_omission_20bps": by_omission,
            "advanced": all(value > 0 for value in (*annual.values(), *by_omission.values())),
        }
    return {"symbols": SYMBOLS, "full_panel": full, "reduced_panels": reduced, "gate": gate}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Provide an output JSON filename")
    Path(sys.argv[1]).write_text(json.dumps(experiment(), indent=2, sort_keys=True, allow_nan=False) + "\n")
