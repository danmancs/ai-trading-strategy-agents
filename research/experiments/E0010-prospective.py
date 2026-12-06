"""Evaluate frozen strategy rules on public spot candles without order access."""

import argparse
import hashlib
import json
import runpy
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import httpx
import numpy as np

from atsa.backtest.metrics import max_drawdown
from atsa.backtest.portfolio import simulate

SOURCE = "https://data-api.binance.vision/api/v3/klines"
START = date(2026, 12, 7)
WARMUP = 60
DAY_MS = 86_400_000
BASELINE = runpy.run_path(str(Path(__file__).with_name("E0004-replay.py")))


def midnight_ms(day):
    return int(datetime.combine(day, time(), timezone.utc).timestamp()) * 1000


def validated_prices(rows, start, stop):
    count = (stop - start).days
    if len(rows) != count:
        raise ValueError(f"Got {len(rows)} candles, expected {count}")
    prices = np.empty((count, 2))
    first = midnight_ms(start)
    for index, (stamp, o, h, low, c, volume, end, *_) in enumerate(rows):
        expected = first + index * DAY_MS
        if int(stamp) != expected or int(end) != expected + DAY_MS - 1:
            raise ValueError(f"Candle is not aligned to UTC day at {stamp}")
        o, h, low, c, volume = map(float, (o, h, low, c, volume))
        if not (np.all(np.isfinite([o, h, low, c, volume])) and 0 < low <= min(o, c) <= max(o, c) <= h and volume >= 0):
            raise ValueError(f"Invalid OHLCV at {stamp}")
        prices[index] = (o, c)
    return prices


def fetch_panel(start, stop):
    warmup_start = start - timedelta(days=WARMUP)
    rows_by_symbol = {}
    panels = []
    with httpx.Client(timeout=20.0) as client:
        for symbol in BASELINE["SYMBOLS"]:
            rows = []
            page_start = warmup_start
            while page_start < stop:
                page_end = min(page_start + timedelta(days=1000), stop)
                response = client.get(SOURCE, params={
                    "symbol": symbol, "interval": "1d", "startTime": midnight_ms(page_start),
                    "endTime": midnight_ms(page_end) - 1, "limit": 1000,
                })
                response.raise_for_status()
                page = response.json()
                validated_prices(page, page_start, page_end)
                rows.extend(page)
                page_start = page_end
            panels.append(validated_prices(rows, warmup_start, stop))
            rows_by_symbol[symbol] = hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()
    return np.stack(panels, axis=1), rows_by_symbol


def evaluate(open_, close, start):
    if start.weekday() != 0 or len(close) <= WARMUP:
        raise ValueError("Evaluation requires a Monday start, warmup and a completed observation day")
    days = list(range(WARMUP, len(close), 7))
    targets = BASELINE["make_targets"](close, days)
    results = {}
    for cost in BASELINE["COSTS"]:
        arms = {}
        for name, weights in targets.items():
            run = simulate(open_[WARMUP:], close[WARMUP:], weights, cost_bps=cost, liquidate=False)
            arms[name] = {
                "equity": run.equity.tolist(),
                "net_return": float(run.equity[-1] - 1),
                "max_drawdown": max_drawdown(run.equity),
                "turnover": float(np.sum(run.traded_notional / run.equity[:-1])),
            }
        results[str(cost)] = arms
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--historical-smoke", action="store_true")
    args = parser.parse_args()
    today = datetime.now(timezone.utc).date()
    start, stop = (date(2024, 3, 4), date(2024, 4, 2)) if args.historical_smoke else (START, today)
    status = "observing" if stop > start else "waiting_for_first_close"
    panel, hashes = fetch_panel(start, stop)
    report = {
        "mode": "historical_smoke" if args.historical_smoke else "prospective",
        "status": status,
        "observation_start_utc": str(start),
        "data_through_utc": str(stop - timedelta(days=1)),
        "observation_days": max(0, (stop - start).days),
        "source": SOURCE,
        "data_sha256_by_symbol": hashes,
        "metrics": evaluate(panel[:, :, 0], panel[:, :, 1], start) if stop > start else {},
    }
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(f"{report['mode']}: {status}, {report['observation_days']} scored days through {report['data_through_utc']} UTC")


if __name__ == "__main__":
    main()
