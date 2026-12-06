"""Evaluate a pre-registered conventional search on the E0002 development data."""

import json
import runpy
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

import numpy as np

from atsa.backtest.metrics import max_drawdown, sharpe
from atsa.backtest.walk_forward import run
from atsa.data.sources import read_ohlcv_file

CANDIDATES = {
    f"{family}_{period}": f"close {operator} sma(close,{period})"
    for family, operator in (("momentum", ">"), ("reversal", "<"))
    for period in (20, 60)
}
BENCHMARKS = {"cash": "False", "buy_hold": "True", "sma30": "close > sma(close,30)"}
SETTINGS = {"warmup": 61, "train_bars": 120, "embargo_bars": 7, "test_bars": 42,
            "cost_bps": 10, "periods_per_year": 365}


def score(parts):
    daily = np.concatenate(parts)
    equity = np.r_[1.0, np.cumprod(1 + daily)]
    return {"net_return": float(equity[-1] - 1), "sharpe": sharpe(daily, 365),
            "max_drawdown": max_drawdown(equity)}


def difference(left, right):
    """Paired seven-day moving-block bootstrap, stratified by test fold."""
    rng = np.random.default_rng(7)
    paired = [a - b for a, b in zip(left, right, strict=True)]
    samples = []
    for delta in paired:
        starts = rng.integers(0, len(delta) - 6, size=(10_000, len(delta) // 7))
        samples.append(delta[starts[..., None] + np.arange(7)].reshape(10_000, -1))
    boot = np.concatenate(samples, axis=1).mean(axis=1) * 10_000
    return {"mean_daily_bps": float(np.concatenate(paired).mean() * 10_000),
            "bootstrap_90pct_bps": np.quantile(boot, [0.05, 0.95]).tolist()}


def experiment():
    replay = runpy.run_path(str(Path(__file__).with_name("E0002-replay.py")))
    data = replay["verified_csv"]()
    with tempfile.TemporaryDirectory(prefix="qrl-e0003-") as directory:
        path = Path(directory) / "BTCUSDT.csv"
        path.write_bytes(data)
        bars = read_ohlcv_file(path, "BTCUSDT", "1d")
    folds = run(bars, CANDIDATES, BENCHMARKS, **SETTINGS)
    selected = [fold.returns[fold.selected] for fold in folds]
    hindsight = [fold.returns[fold.hindsight] for fold in folds]
    bench = {name: [fold.returns[name] for fold in folds] for name in BENCHMARKS}
    arms = {"rolling": selected, "hindsight": hindsight,
            "rolling_2x_cost": [fold.stressed_selected_returns for fold in folds], **bench}
    return {
        "data_sha256": sha256(data).hexdigest(),
        "settings": SETTINGS,
        "candidates": CANDIDATES,
        "benchmarks": BENCHMARKS,
        "metrics": {name: score(parts) for name, parts in arms.items()},
        "mean_differences": {
            "hindsight_minus_rolling": difference(hindsight, selected),
            "rolling_minus_buy_hold": difference(selected, bench["buy_hold"]),
            "rolling_minus_sma30": difference(selected, bench["sma30"]),
        },
        "folds": [{
            "training_first_day": bars.slice(fold.train_start, fold.train_stop).start_date,
            "training_last_day": bars.slice(fold.train_start, fold.train_stop).end_date,
            "test_first_day": bars.slice(fold.start, fold.stop).start_date,
            "test_last_day": bars.slice(fold.start, fold.stop).end_date,
            "rolling_pick": fold.selected,
            "hindsight_pick": fold.hindsight,
            "train_sharpe": fold.train_sharpe,
            "test_daily_returns": {name: values.tolist() for name, values in fold.returns.items()},
            "stressed_selected_daily_returns": fold.stressed_selected_returns.tolist(),
        } for fold in folds],
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Provide an output JSON filename")
    Path(sys.argv[1]).write_text(json.dumps(experiment(), indent=2, sort_keys=True, allow_nan=False) + "\n")
