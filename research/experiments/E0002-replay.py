"""Reproduce the registered, development-only E0002 run."""

import asyncio
import csv
import hashlib
import io
import json
import math
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

import numpy as np

from atsa.backtest import run_backtest
from atsa.config import Settings
from atsa.data import load_bars
from atsa.dsl import Strategy
from atsa.pipeline import Pipeline

SOURCE = "https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d"
DAY_MS = 86_400_000


def verified_csv():
    manifest = Path(__file__).with_name("E0002-binance-sha256.txt")
    rows = []
    for line in manifest.read_text().splitlines():
        checksum, name = line.split()
        with urlopen(f"{SOURCE}/{name}", timeout=20) as response:
            payload = response.read()
        if hashlib.sha256(payload).hexdigest() != checksum:
            raise ValueError(f"Archive checksum changed: {name}")
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            raw = archive.read(name.removesuffix(".zip") + ".csv")
        for ts, open_, high, low, close, volume, end, *_ in csv.reader(raw.decode("ascii").splitlines()):
            expected = int(datetime(2024, 1, 1, tzinfo=timezone.utc).timestamp()) * 1000 + len(rows) * DAY_MS
            o, h, low_, c, v = map(float, (open_, high, low, close, volume))
            if int(ts) != expected or int(end) != expected + DAY_MS - 1:
                raise ValueError(f"Missing, duplicate or misaligned UTC candle: {ts}")
            if not all(map(math.isfinite, (o, h, low_, c, v))) or not (0 < low_ <= min(o, c) <= max(o, c) <= h and v >= 0):
                raise ValueError(f"Invalid OHLCV: {ts}")
            rows.append((ts, open_, high, low, close, volume))
    if len(rows) != 366:
        raise ValueError(f"Expected 366 completed UTC days, got {len(rows)}")
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(("ts", "open", "high", "low", "close", "volume"))
    writer.writerows(rows)
    return output.getvalue().encode("ascii")


def run():
    data = verified_csv()
    with tempfile.TemporaryDirectory(prefix="qrl-e0002-") as directory:
        path = Path(directory)
        (path / "BTCUSDT.csv").write_bytes(data)
        settings = Settings.model_validate({
            "llm": {"provider": "offline"},
            "data": {"source": "csv", "symbols": ["BTCUSDT"], "interval": "1d",
                     "path": str(path / "BTCUSDT.csv"), "periods_per_year": 365},
            "swarm": {"seed": 7, "generations": 1},
            "backtest": {"allow_short": False, "fee_bps": 5, "slippage_bps": 5},
            "runtime": {"workers": 1, "db_path": str(path / "run.db"), "reports_dir": str(path / "reports")},
        })
        bars = load_bars(settings.data, "BTCUSDT")
        # Independent accounting: one entry at the second open and mark to each close.
        expected = np.r_[1.0, (1 - 0.001) * bars.close[1:] / bars.open[1]]
        buy_hold = run_backtest(bars, Strategy(entry_long="close > 0"), 5, 5, False)
        cash = run_backtest(bars, Strategy(entry_long="close < 0"), 5, 5, False)
        np.testing.assert_allclose(buy_hold.equity, expected, rtol=1e-12)
        np.testing.assert_array_equal(cash.equity, np.ones(len(bars)))
        pipeline = Pipeline(settings, quiet=True)
        try:
            cycle = asyncio.run(pipeline.run_cycle())
        finally:
            pipeline.close()
        if len(cycle.symbols) != 1 or not cycle.tested:
            raise RuntimeError("Expected a completed BTCUSDT candidate family")
        symbol = cycle.symbols[0]
        trials = []
        for evaluation in symbol.evaluations:
            item = evaluation.to_dict()
            if evaluation.returns is not None:
                item["returns_sha256"] = hashlib.sha256(evaluation.returns.astype("<f8").tobytes()).hexdigest()
            trials.append(item)
        return {
            "data_sha256": hashlib.sha256(data).hexdigest(),
            "rows": len(bars),
            "first_day": bars.start_date,
            "last_day": bars.end_date,
            "baseline_net_return": {"cash": 0.0, "buy_hold_marked": float(expected[-1] - 1)},
            "max_benchmark_equity_difference": float(np.max(np.abs(buy_hold.equity - expected))),
            "tested": cycle.tested,
            "passed_legacy_gate": len(cycle.winners),
            "invalid": symbol.invalid,
            "agent_errors": symbol.agent_errors,
            "trials": trials,
        }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Provide an output JSON filename")
    Path(sys.argv[1]).write_text(json.dumps(run(), indent=2, sort_keys=True, allow_nan=False) + "\n")
