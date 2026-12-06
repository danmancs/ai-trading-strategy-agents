"""Rolling chronological evaluation for fixed long-or-cash close rules."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from math import isfinite

import numpy as np

from ..data.base import Bars
from ..dsl.expr import Evaluator, max_lookback
from .metrics import sharpe


@dataclass(frozen=True)
class Fold:
    train_start: int
    train_stop: int
    start: int
    stop: int
    selected: str
    hindsight: str
    train_sharpe: dict[str, float]
    returns: dict[str, np.ndarray]
    stressed_selected_returns: np.ndarray


def _returns(evaluator: Evaluator, rule: str, start: int, cost: float) -> np.ndarray:
    bars = evaluator.bars
    # The preceding close supplies the first order. Start the window flat.
    position = evaluator.condition(rule)[start - 1:-1].astype(float)
    previous = np.r_[0.0, position[:-1]]
    open_ = bars.open[start:]
    close = bars.close[start:]
    overnight = 1 + previous * (open_ / bars.close[start - 1:-1] - 1)
    intraday = 1 + position * (close / open_ - 1)
    gross = overnight * (1 - cost * np.abs(position - previous)) * intraday
    gross[-1] *= 1 - cost * position[-1]
    return gross - 1


def run(
    development: Bars,
    candidates: Mapping[str, str],
    benchmarks: Mapping[str, str],
    *,
    warmup: int,
    train_bars: int,
    embargo_bars: int,
    test_bars: int,
    cost_bps: float,
    periods_per_year: float,
) -> list[Fold]:
    """Select by net training Sharpe, then score on nonoverlapping later blocks.

    Supply development data only. Each training or test block starts flat and
    liquidates at its scheduled final close. Earlier bars warm the indicators.
    The hindsight pick is a development diagnostic with access to the test block.
    """
    if not candidates or candidates.keys() & benchmarks.keys():
        raise ValueError("Provide candidates with names distinct from benchmarks")
    if warmup < 1 or train_bars < 3 or embargo_bars < 0 or test_bars < 2:
        raise ValueError("Invalid rolling window lengths")
    if not (0 <= cost_bps < 5000 and isfinite(periods_per_year) and periods_per_year > 0):
        raise ValueError("Invalid cost or annualization")
    rules = {**candidates, **benchmarks}
    if any(not rule.strip() or max_lookback(rule) > warmup for rule in rules.values()):
        raise ValueError("Each rule must be nonempty and fit the warmup")
    if np.any(development.ts[1:] <= development.ts[:-1]):
        raise ValueError("Development timestamps must be strictly increasing")
    for column in (development.open, development.close):
        if not np.all(np.isfinite(column) & (column > 0)):
            raise ValueError("Open and close prices must be positive and finite")

    first_test = warmup + train_bars + embargo_bars
    if first_test + test_bars > len(development):
        raise ValueError("Development data must contain a complete fold")
    folds = []
    cost = cost_bps / 10_000
    for start in range(first_test, len(development) - test_bars + 1, test_bars):
        train_stop = start - embargo_bars
        train_start = train_stop - train_bars
        train = Evaluator(development.slice(0, train_stop))
        scores = {
            name: sharpe(_returns(train, rule, train_start, cost), periods_per_year)
            for name, rule in candidates.items()
        }
        selected = min(scores, key=lambda name: (-scores[name], name))

        stop = start + test_bars
        test = Evaluator(development.slice(0, stop))
        returns = {name: _returns(test, rule, start, cost) for name, rule in rules.items()}
        hindsight = min(candidates, key=lambda name: (-sharpe(returns[name], periods_per_year), name))
        stressed = _returns(test, candidates[selected], start, 2 * cost)
        folds.append(Fold(train_start, train_stop, start, stop, selected, hindsight, scores, returns, stressed))
    return folds
