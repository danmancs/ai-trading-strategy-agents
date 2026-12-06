"""Replay the registered Coinbase midpoint screen from the free daily samples."""

import argparse
import gzip
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from atsa.backtest.flow_markouts import SECOND, markouts

YEARS = (2023, 2024)
SYMBOLS = ("ETH-USD", "SOL-USD")
MONTHS = (1, 3, 5, 7, 9, 11)
SOURCE = "https://datasets.tardis.dev/v1/coinbase"
COLS = {"quotes": (3, 5, 6), "trades": (3, 5, 6, 7)}
HEADER = {
    "quotes": "exchange,symbol,timestamp,local_timestamp,ask_amount,ask_price,bid_price,bid_amount",
    "trades": "exchange,symbol,timestamp,local_timestamp,id,side,price,amount",
}


def read(cache, symbol, year, month, kind):
    name = f"{year}-{month:02d}-{symbol}-{kind}.csv.gz"
    path = cache / name
    url = f"{SOURCE}/{kind}/{year}/{month:02d}/01/{symbol}.csv.gz"
    digest = hashlib.sha256()
    with path.open("rb") as compressed:
        for chunk in iter(lambda: compressed.read(1024 * 1024), b""):
            digest.update(chunk)
    with gzip.open(path, "rt", encoding="ascii") as dataset:
        if dataset.readline().strip() != HEADER[kind]:
            raise ValueError(f"Unrecognized header in {name}")
        first_row = dataset.readline()
        if not first_row.startswith(f"coinbase,{symbol},"):
            raise ValueError(f"Unexpected exchange or symbol in {name}")
        dataset.seek(0)
        if kind == "trades":
            converters = {5: {"buy": 1, "sell": -1}.__getitem__}
        else:
            converters = {5: lambda v: float(v or "nan"), 6: lambda v: float(v or "nan")}
        rows = np.loadtxt(
            dataset, delimiter=",", encoding="ascii", skiprows=1,
            usecols=COLS[kind], converters=converters, ndmin=2,
        )
    if not len(rows) or not np.isfinite(rows[:, 0]).all():
        raise ValueError(f"Missing events or invalid capture timestamps in {name}")
    if kind == "trades" and (not np.isfinite(rows).all() or np.any(rows[:, 2:] <= 0)):
        raise ValueError(f"Invalid trade data in {name}")
    ordered = rows[np.argsort(rows[:, 0], kind="stable")]
    return ordered, {"url": url, "sha256": digest.hexdigest(), "rows": len(rows)}


def day_result(cache, symbol, year, month, manifest):
    day = f"{year}-{month:02d}-01"
    start = int(datetime(year, month, 1, tzinfo=timezone.utc).timestamp()) * SECOND
    stop = start + 86_400 * SECOND
    grid = np.arange(start + 30 * SECOND, stop, 30 * SECOND)
    events = {}
    for kind in COLS:
        data, record = read(cache, symbol, year, month, kind)
        events[kind] = data[(data[:, 0] >= start) & (data[:, 0] < stop)]
        record["outside_capture_day"] = len(data) - len(events[kind])
        if kind == "quotes":
            ask, bid = events[kind][:, 1:].T
            record["invalid_quotes"] = int(np.count_nonzero(~np.isfinite(ask + bid) | (ask < bid) | (bid <= 0)))
        manifest[f"{day}/{symbol}/{kind}"] = record
    marks = markouts(events["quotes"], events["trades"], grid)
    return day, np.r_[len(marks), marks.sum(axis=0)]


def summarize(totals):
    count, mark, last, spread = totals.tolist()
    result = {"triggers": int(count)}
    if count:
        result.update({
            "imbalance_bps": mark / count,
            "last_trade_bps": last / count,
            "paired_improvement_bps": (mark - last) / count,
            "quoted_spread_bps": spread / count,
            "no_direction_bps": 0.0,
        })
    return result


def bootstrap(totals):
    if np.any(totals[..., 0] == 0):
        return {}
    rng = np.random.default_rng(1101)
    draws = rng.integers(0, len(MONTHS), size=(5_000, len(YEARS), len(MONTHS)))
    summed = np.stack([totals[index][:, draws[:, index], :].sum(axis=2) for index in range(len(YEARS))])
    denominator = summed[..., 0]
    intervals = {}
    for name, numerator in {
        "imbalance_bps": summed[..., 1],
        "paired_improvement_bps": summed[..., 1] - summed[..., 2],
    }.items():
        pooled = (numerator / denominator).mean(axis=(0, 1))
        intervals[name] = np.quantile(pooled, [0.025, 0.975]).tolist()
    return intervals


def replay(cache):
    manifest, daily, groups = {}, {}, {}
    totals = np.empty((len(YEARS), len(SYMBOLS), len(MONTHS), 4))
    for year_index, year in enumerate(YEARS):
        for symbol_index, symbol in enumerate(SYMBOLS):
            key = f"{year}/{symbol}"
            daily[key] = {}
            for month_index, month in enumerate(MONTHS):
                day, result = day_result(cache, symbol, year, month, manifest)
                totals[year_index, symbol_index, month_index] = result
                daily[key][day] = summarize(result)
            group = summarize(totals[year_index, symbol_index].sum(axis=0))
            group["coverage_days"] = sum(item["triggers"] > 0 for item in daily[key].values())
            group["passes"] = (
                group["coverage_days"] == len(MONTHS)
                and group["triggers"] >= 500
                and group["imbalance_bps"] >= 0.10
                and group["paired_improvement_bps"] > 0
            )
            groups[key] = group
    intervals = bootstrap(totals)
    return {
        "numpy_version": np.__version__,
        "groups": groups,
        "daily": daily,
        "pooled_intervals_95pct_bps": intervals,
        "advanced": all(group["passes"] for group in groups.values())
        and len(intervals) == 2 and all(bounds[0] > 0 for bounds in intervals.values()),
        "sources": manifest,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(replay(args.cache), indent=2, sort_keys=True, allow_nan=False) + "\n")
