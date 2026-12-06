"""Fixed, no-fill adverse-selection screen for capture-time market events."""

import numpy as np

SECOND = 1_000_000


def markouts(quotes: np.ndarray, trades: np.ndarray, grid: np.ndarray) -> np.ndarray:
    """Return imbalance-signed markout, last-trade markout and spread, all in bps.

    Quotes are capture time, ask and bid. Trades are capture time, aggressor
    sign, price and size. Inputs are in stable capture-time order.
    """
    now = np.searchsorted(quotes[:, 0], grid, side="left") - 1
    later = grid + 5 * SECOND
    end = np.searchsorted(quotes[:, 0], later, side="left") - 1
    right = np.searchsorted(trades[:, 0], grid, side="left")
    left = np.searchsorted(trades[:, 0], grid - 5 * SECOND, side="left")
    available = (now >= 0) & (end >= 0) & (right - left >= 5)
    now, end = quotes[now[available]], quotes[end[available]]
    grid, later, left, right = grid[available], later[available], left[available], right[available]
    timely = (grid - now[:, 0] <= SECOND) & (later - end[:, 0] <= SECOND)
    valid = timely & (now[:, 1] >= now[:, 2]) & (end[:, 1] >= end[:, 2])
    valid &= (now[:, 2] > 0) & (end[:, 2] > 0)
    now, end, left, right = now[valid], end[valid], left[valid], right[valid]

    notional = trades[:, 2] * trades[:, 3]
    total = np.r_[0, np.cumsum(notional)]
    signed = np.r_[0, np.cumsum(notional * trades[:, 1])]
    imbalance = (signed[right] - signed[left]) / (total[right] - total[left])
    triggers = np.abs(imbalance) >= 0.60
    mid = now[:, 1:].mean(axis=1)
    forward = (end[:, 1:].mean(axis=1) - mid) / mid * 10_000
    spread = (now[:, 1] - now[:, 2]) / mid * 10_000
    return np.column_stack((forward * np.sign(imbalance), forward * trades[right - 1, 1], spread))[triggers]
