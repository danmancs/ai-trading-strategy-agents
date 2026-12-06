"""Deterministic, long-only portfolio fills and daily mark-to-market accounting."""

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class PortfolioResult:
    equity: np.ndarray
    returns: np.ndarray
    traded_notional: np.ndarray
    cash: np.ndarray


def _rebalance(
    holdings: np.ndarray, cash: float, weights: np.ndarray, cost: float,
) -> tuple[np.ndarray, float, float]:
    equity = cash + holdings.sum()
    # Solve post-fee NAV = pre-fee NAV - fee * sum(abs(target - holdings)).
    # The residual increases monotonically for long-only weights and cost < 1.
    low, high = 0.0, equity
    for _ in range(52):
        middle = (low + high) / 2
        if middle + cost * np.abs(middle * weights - holdings).sum() <= equity:
            low = middle
        else:
            high = middle
    target = low * weights
    traded = float(np.abs(target - holdings).sum())
    return target, max(0.0, equity - target.sum() - cost * traded), traded


def simulate(
    open_: np.ndarray, close: np.ndarray, targets: Mapping[int, np.ndarray], *, cost_bps: float, liquidate: bool = True,
) -> PortfolioResult:
    """Start in cash and execute precomputed targets at the specified opens."""
    if open_.ndim != 2 or open_.shape != close.shape or not all(open_.shape):
        raise ValueError("Open and close need matching, nonempty day-by-asset matrices")
    if any(not np.all(np.isfinite(prices) & (prices > 0)) for prices in (open_, close)):
        raise ValueError("Prices must be finite and positive")
    if not 0 <= cost_bps < 10_000:
        raise ValueError("Cost must be in [0, 10000) basis points")
    days, assets = open_.shape
    for day, weights in targets.items():
        if not isinstance(day, (int, np.integer)) or not 0 <= day < days:
            raise ValueError("Target index outside price matrix")
        if weights.shape != (assets,) or not np.all(np.isfinite(weights) & (weights >= 0)) or weights.sum() > 1 + 1e-12:
            raise ValueError("Target weights must be finite, nonnegative and sum to at most one")

    cost = cost_bps / 10_000
    units = np.zeros(assets)
    cash = 1.0
    equity = np.ones(days + 1)
    cash_daily = np.ones(days)
    traded = np.zeros(days)
    for day in range(days):
        if day in targets:
            weights = targets[day]
            values, cash, traded[day] = _rebalance(
                units * open_[day], cash, weights / max(1.0, weights.sum()), cost,
            )
            units = values / open_[day]
        close_value = units @ close[day]
        if liquidate and day == days - 1:
            traded[day] += close_value
            cash += close_value * (1 - cost)
            close_value = 0.0
        cash_daily[day] = cash
        equity[day + 1] = cash + close_value
    return PortfolioResult(equity, np.diff(equity) / equity[:-1], traded, cash_daily)
