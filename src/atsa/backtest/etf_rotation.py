"""Fixed monthly ETF allocation rules and adjusted execution prices."""

import numpy as np


def adjusted_opens(opens: np.ndarray, closes: np.ndarray, adjusted_closes: np.ndarray) -> np.ndarray:
    """Apply the archive's same-session adjustment factor to its reported open."""
    if not opens.size or any(x.shape != opens.shape for x in (closes, adjusted_closes)):
        raise ValueError("ETF price arrays must be nonempty and aligned")
    if not all(np.all(np.isfinite(x) & (x > 0)) for x in (opens, closes, adjusted_closes)):
        raise ValueError("ETF prices must be positive and finite")
    return opens * (adjusted_closes / closes)


def target_allocations(closes: np.ndarray, day: int) -> dict[str, np.ndarray]:
    """Weights for five risk sleeves plus short-term Treasuries at the next open."""
    if closes.ndim != 2 or closes.shape[1] != 6 or not 200 <= day < len(closes):
        raise ValueError("Six assets and 200 prior sessions are required")
    history = closes[day - 200:day]
    if not np.all(np.isfinite(history) & (history > 0)):
        raise ValueError("Historical adjusted closes must be positive and finite")
    prior = history[-1]
    trend = np.r_[(prior[:-1] > history[:, :-1].mean(axis=0)) / 5, 0.0]
    trend[-1] = 1 - trend[:-1].sum()

    momentum = prior / history[-127] - 1
    rank = np.argsort(-momentum[:-1], kind="stable")
    picks = rank[momentum[rank] > momentum[-1]][:2]
    rotation = np.zeros(6)
    rotation[picks] = 0.5
    rotation[-1] = 1 - rotation[:-1].sum()
    return {
        "trend": trend,
        "rotation": rotation,
        "equal_weight": np.array([0.2] * 5 + [0.0]),
        "sixty_forty": np.array([0.6, 0.0, 0.4, 0.0, 0.0, 0.0]),
        "short_treasuries": np.array([0.0] * 5 + [1.0]),
    }
