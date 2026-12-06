"""Causal SuperTrend comparison and fixed-size USD-M perpetual accounting."""

import numpy as np

from atsa.dsl.indicators import atr, ema

PRINCIPAL = 10_000.0


def trend_states(high, low, close):
    midpoint = (high + low) / 2
    distance = 3 * atr(high, low, close, 10)
    upper, lower = midpoint + distance, midpoint - distance
    direction = np.full(len(close), -1, dtype=int)
    for index in range(10, len(close)):
        previous = index - 1
        if close[previous] <= upper[previous]:
            upper[index] = min(upper[index], upper[previous])
        if close[previous] >= lower[previous]:
            lower[index] = max(lower[index], lower[previous])
        direction[index] = direction[previous]
        if direction[previous] < 0 and close[index] > upper[index]:
            direction[index] = 1
        elif direction[previous] > 0 and close[index] < lower[index]:
            direction[index] = -1
    above = np.sign(np.nan_to_num(close - ema(close, 200))).astype(int)
    return direction, above


def target_paths(direction, above, start):
    unfiltered, filtered = np.zeros(len(direction) - start, dtype=int), np.zeros(len(direction) - start, dtype=int)
    raw = confirmed = 0
    for index, signal in enumerate(range(start - 1, len(direction) - 1)):
        if signal > 0 and direction[signal] != direction[signal - 1]:
            raw = direction[signal]
            confirmed = raw if raw == above[signal] else 0
        unfiltered[index], filtered[index] = raw, confirmed
    return {"unfiltered": unfiltered, "filtered": filtered, "ema_only": above[start - 1:-1],
            "long": np.ones_like(filtered), "cash": np.zeros_like(filtered)}


def backtest(targets, opens, closes, mark, quote_volume, funding, start, cost_bps):
    cost_rate = cost_bps / 10_000
    equity = np.empty(len(targets) + 1)
    equity[0] = cash = minimum = PRINCIPAL
    units = total_funding = fees = participation = 0.0
    entries = 0
    for day, target in enumerate(targets):
        index = start + day
        price = opens[index]
        mark_open, mark_high, mark_low, mark_close = mark[index]
        funded = -units * mark_open * funding[day]
        total_funding += funded
        cash += funded
        minimum = min(minimum, cash + units * mark_open)
        if target != np.sign(units):
            traded = abs(units) * price
            cash += units * price - traded * cost_rate
            units = target * max(cash, 0) * 0.30 / price
            opened = abs(units) * price
            cash -= units * price + opened * cost_rate
            fees += (traded + opened) * cost_rate
            participation = max(participation, traded / quote_volume[index - 1], opened / quote_volume[index - 1])
            entries += int(units != 0)
        adverse = mark_low if units >= 0 else mark_high
        minimum = min(minimum, cash + units * adverse)
        equity[day + 1] = cash + units * mark_close
    liquidation = units * closes[-1]
    fees += abs(liquidation) * cost_rate
    participation = max(participation, abs(liquidation) / quote_volume[-2])
    equity[-1] = cash + liquidation - abs(liquidation) * cost_rate
    minimum = min(minimum, equity[-1])
    return {
        "equity": equity,
        "minimum_intrabar_equity_usd": float(minimum),
        "max_prior_quote_volume_fraction": float(participation),
        "funding_usd": float(total_funding),
        "fill_cost_usd": float(fees),
        "entries": entries,
    }
