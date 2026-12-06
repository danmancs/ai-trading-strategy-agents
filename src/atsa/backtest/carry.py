"""Fixed-block accounting for matched long-spot and short-linear-perp positions."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class CarryBlock:
    start: int
    stop: int
    entered: bool
    past_funding: float
    funding_pnl: float = 0.0
    basis_pnl: float = 0.0
    cost: float = 0.0
    min_short_collateral_ratio: float | None = None

    @property
    def net(self) -> float:
        return self.funding_pnl + self.basis_pnl - self.cost


def simulate(
    *,
    spot: np.ndarray,
    perpetual: np.ndarray,
    mark: np.ndarray,
    mark_high: np.ndarray,
    funding: np.ndarray,
    lookback: int,
    block_size: int,
    spot_cost_bps: float,
    perp_cost_bps: float,
    min_signal: float | None = None,
    adverse_boundary: bool = False,
) -> list[CarryBlock]:
    """Evaluate complete nonoverlapping blocks on aligned price and event arrays.

    Funding is expressed as a fraction of short notional. Positive rates pay the
    short. Intrabar highs are a collateral stress proxy, without margin transfers.
    """
    if spot.ndim != 1 or any(x.shape != spot.shape for x in (perpetual, mark, mark_high, funding)):
        raise ValueError("Inputs must be aligned one-dimensional arrays")
    if not all(np.all(np.isfinite(x)) for x in (spot, perpetual, mark, mark_high, funding)):
        raise ValueError("Inputs must be finite")
    if any(np.any(x <= 0) for x in (spot, perpetual, mark, mark_high)) or np.any(mark_high < mark):
        raise ValueError("Prices must be positive and mark highs cannot be below their opens")
    if lookback < 1 or block_size < 2 or lookback + block_size >= len(spot):
        raise ValueError("Data must cover the lookback and one complete block")
    if not all(0 <= x < 10_000 for x in (spot_cost_bps, perp_cost_bps)):
        raise ValueError("Costs must be in [0, 10000) basis points")

    spot_cost, perp_cost = spot_cost_bps / 10_000, perp_cost_bps / 10_000
    blocks = []
    for start in range(lookback, len(spot) - block_size, block_size):
        stop = start + block_size
        signal = float(funding[start - lookback:start].sum())
        if min_signal is not None and signal <= min_signal:
            blocks.append(CarryBlock(start, stop, False, signal))
            continue

        units = 0.45 / max(spot[start], perpetual[start])
        payments = (funding[start:stop + 1] * mark[start:stop + 1]).copy()
        payments[[0, -1]] = np.minimum(payments[[0, -1]], 0) if adverse_boundary else 0
        basis = units * ((spot[stop] - spot[start]) - (perpetual[stop] - perpetual[start]))
        cost = units * (spot_cost * (spot[start] + spot[stop]) + perp_cost * (perpetual[start] + perpetual[stop]))
        worst_marks = np.r_[mark_high[start:stop], mark[stop]]
        collateral_per_unit = perpetual[start] * (1 - perp_cost) + payments.cumsum() + perpetual[start] - worst_marks
        blocks.append(CarryBlock(
            start, stop, True, signal, float(units * payments.sum()), float(basis), float(cost),
            float(np.min(collateral_per_unit / worst_marks)),
        ))
    return blocks
