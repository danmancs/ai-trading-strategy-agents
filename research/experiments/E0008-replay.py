"""Replay the registered Binance spot–perpetual carry screening experiment."""

import argparse
import csv
import hashlib
import json
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import date
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen

import numpy as np

from atsa.backtest.carry import simulate
from atsa.backtest.metrics import max_drawdown

SOURCE = "https://data.binance.vision/data"
HOUR_MS = 3_600_000
SYMBOLS = ("BTCUSDT", "ETHUSDT", "SOLUSDT")
YEARS = (2022, 2024)
ARMS = {"constant": None, "filtered": 0.001}
REPAIR_DAYS = {
    ("mark", "BTCUSDT"): ("2022-07-31", "2022-10-02"),
    ("mark", "ETHUSDT"): ("2022-10-02",),
    ("mark", "SOLUSDT"): ("2022-10-02",),
    ("perpetual", "SOLUSDT"): ("2022-02-26", "2022-02-27", "2022-02-28", "2022-04-01", "2022-04-02"),
}
STREAMS = {
    "spot": ("spot/monthly/klines", "8h", 8),
    "perpetual": ("futures/um/monthly/klines", "8h", 8),
    "mark_8h": ("futures/um/monthly/markPriceKlines", "8h", 8),
    "mark": ("futures/um/monthly/markPriceKlines", "1h", 1),
    "funding": ("futures/um/monthly/fundingRate", "fundingRate", 0),
}


def filename(symbol, year, month, stream):
    directory, interval, step = STREAMS[stream]
    folder = f"{directory}/{symbol}/{interval}" if step else f"{directory}/{symbol}"
    return f"{folder}/{symbol}-{interval}-{year}-{month:02}.zip"


def repair_file(stream, symbol, day):
    directory, interval, _ = STREAMS[stream]
    directory = directory.replace("/monthly/", "/daily/")
    return f"{directory}/{symbol}/{interval}/{symbol}-{interval}-{day}.zip"


def load_rows(path, digest, cache):
    local = cache / path.replace("/", "_")
    if local.exists():
        payload = local.read_bytes()
    else:
        with urlopen(f"{SOURCE}/{path}", timeout=25) as response:
            payload = response.read()
    if hashlib.sha256(payload).hexdigest() != digest:
        raise ValueError(f"Archive checksum changed: {path}")
    if not local.exists():
        local.write_bytes(payload)
    with zipfile.ZipFile(BytesIO(payload)) as archive:
        raw = archive.read(Path(path).with_suffix(".csv").name)
    rows = list(csv.reader(raw.decode("ascii").splitlines()))
    return rows[1:] if rows and not rows[0][0].isdigit() else rows


def parse_bars(rows, midnight, hours, hours_per_bar):
    step = HOUR_MS * hours_per_bar
    if len(rows) != hours // hours_per_bar:
        raise ValueError("Price series does not cover the full UTC calendar year")
    opens, highs = [], []
    for index, row in enumerate(rows):
        stamp = midnight + index * step
        if int(row[0]) != stamp or int(row[6]) != stamp + step - 1:
            raise ValueError(f"Price series missing or misaligned at {stamp}")
        o, h, low, c = map(float, row[1:5])
        if not (np.all(np.isfinite([o, h, low, c])) and 0 < low <= min(o, c) <= max(o, c) <= h):
            raise ValueError(f"Invalid OHLC at {stamp}")
        opens.append(o)
        highs.append(h)
    return np.asarray(opens), np.asarray(highs)


def parse_funding(rows, midnight, hours):
    rates = np.zeros(hours)
    previous = -1
    previous_interval = None
    for timestamp, interval, rate in rows:
        index = (int(timestamp) - midnight + HOUR_MS // 2) // HOUR_MS
        hours_per_event = int(interval)
        value = float(rate)
        if (not previous < index < hours or abs(midnight + index * HOUR_MS - int(timestamp)) > 1000
                or hours_per_event not in (2, 4, 8) or not np.isfinite(value)):
            raise ValueError(f"Invalid or duplicate funding timestamp: {timestamp}")
        if previous >= 0 and index - previous not in (hours_per_event, previous_interval):
            raise ValueError(f"Funding interval missing or inconsistent at {timestamp}")
        if previous < 0 and index >= 8:
            raise ValueError("Funding data miss the first eight hours")
        rates[index] = value
        previous, previous_interval = index, hours_per_event
    if previous < hours - 8:
        raise ValueError("Funding data miss the end of the year")
    return rates


def read_panel(year, symbol, data):
    def stream_rows(stream):
        rows = [row for month in range(1, 13) for row in data[filename(symbol, year, month, stream)]]
        for day in REPAIR_DAYS.get((stream, symbol), ()):
            if day.startswith(str(year)):
                rows.extend(data[repair_file(stream, symbol, day)])
        return sorted(rows, key=lambda row: int(row[0]))

    midnight = (date(year, 1, 1) - date(1970, 1, 1)).days * 24 * HOUR_MS
    hours = (date(year + 1, 1, 1) - date(year, 1, 1)).days * 24
    spot, _ = parse_bars(stream_rows("spot"), midnight, hours, 8)
    perpetual, _ = parse_bars(stream_rows("perpetual"), midnight, hours, 8)
    mark, high = parse_bars(stream_rows("mark"), midnight, hours, 1)
    # Trade quotes are used only on actual 8h open boundaries, at block entry and exit.
    return {"spot": np.repeat(spot, 8), "perpetual": np.repeat(perpetual, 8), "mark": mark,
            "mark_high": high, "funding": parse_funding(stream_rows("funding"), midnight, hours)}


def metrics(blocks):
    equity = np.r_[1.0, np.cumprod([1 + block.net for block in blocks])]
    entered = [block for block in blocks if block.entered]
    return {"net_return": float(equity[-1] - 1), "max_drawdown_block_close": max_drawdown(equity),
            "blocks": len(blocks), "entered": len(entered), "positive_blocks": sum(b.net > 0 for b in entered),
            "min_short_collateral_ratio": min((b.min_short_collateral_ratio for b in entered), default=None)}


def replay(cache):
    manifest = {}
    for suffix in ("binance-sha256", "hourly-mark-sha256", "daily-repairs-sha256"):
        path = Path(__file__).with_name(f"E0008-{suffix}.txt")
        for line in path.read_text().splitlines():
            digest, name = line.split()
            if name in manifest:
                raise ValueError(f"Duplicate archive {name}")
            manifest[name] = digest
    expected = {filename(symbol, year, month, stream) for symbol in SYMBOLS for year in YEARS
                for month in range(1, 13) for stream in STREAMS}
    expected.update(repair_file(stream, symbol, day) for (stream, symbol), days in REPAIR_DAYS.items() for day in days)
    if manifest.keys() != expected:
        raise ValueError("Manifest does not match registered symbols, years and streams")
    cache.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        data = dict(zip(manifest, pool.map(lambda p: load_rows(p, manifest[p], cache), manifest), strict=True))
    report = {}
    for year in YEARS:
        report[str(year)] = {}
        for symbol in SYMBOLS:
            panel = read_panel(year, symbol, data)
            report[str(year)][symbol] = {}
            for arm, threshold in ARMS.items():
                scenarios = {}
                for name, multiplier, adverse in (("base", 1, False), ("double_cost_adverse_funding", 2, True)):
                    blocks = simulate(
                        **panel, lookback=7 * 24, block_size=14 * 24, min_signal=threshold,
                        spot_cost_bps=10 * multiplier, perp_cost_bps=7 * multiplier, adverse_boundary=adverse,
                    )
                    scenarios[name] = {"metrics": metrics(blocks), "ledger": [asdict(b) | {"net": b.net} for b in blocks]}
                report[str(year)][symbol][arm] = scenarios
    gate = {}
    for arm in ARMS:
        yearly = {}
        for year, result in report.items():
            asset_returns = {symbol: strategies[arm]["double_cost_adverse_funding"]["metrics"]["net_return"]
                             for symbol, strategies in result.items()}
            full = float(np.mean(list(asset_returns.values())))
            omissions = {symbol: float(np.mean([value for name, value in asset_returns.items() if name != symbol]))
                         for symbol in asset_returns}
            yearly[year] = {"net_equal_sleeves": full, "net_leave_one_out": omissions,
                            "positive_assets": sum(value > 0 for value in asset_returns.values())}
        gate[arm] = {"years": yearly, "advanced": all(
            entry["net_equal_sleeves"] > 0 and entry["positive_assets"] >= 2
            and min(entry["net_leave_one_out"].values()) > 0 for entry in yearly.values()
        )}
    return {"archive_count": len(manifest), "cash_return": 0, "gate": gate, "results": report}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--cache", type=Path, default=Path("data/cache/e0008/archives"))
    arguments = parser.parse_args()
    arguments.output.write_text(json.dumps(replay(arguments.cache), indent=2, sort_keys=True, allow_nan=False) + "\n")
