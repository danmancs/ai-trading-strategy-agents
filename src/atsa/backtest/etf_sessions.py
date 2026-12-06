"""Fixed daytime and overnight ETF allocations with proportional fill costs."""

import numpy as np


def session_multipliers(opens, closes, ex_dividend, cost_bps):
    """Use one preceding close in addition to the aligned session prices."""
    cost = cost_bps / 10_000
    round_trip = (1 - cost) / (1 + cost)
    overnight = opens / closes[:-1] * round_trip
    daytime = closes[1:] / opens * round_trip
    held = closes[1:] / closes[:-1]
    held[0] /= 1 + cost
    held[-1] *= 1 - cost
    return {
        "overnight": overnight,
        "daytime": daytime,
        "buy_and_hold": held,
        "overnight_ex_dividend_excluded": np.where(ex_dividend, 1.0, overnight),
    }
