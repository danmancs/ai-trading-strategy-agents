"""Contract-level daily accounting for a VIX futures calendar spread."""

from dataclasses import dataclass
from datetime import date

MULTIPLIER = 1000


@dataclass(frozen=True)
class Bar:
    open: float
    high: float
    low: float
    settlement: float


def target_spread(day, expiries, settlements, threshold):
    front, second = [expiry for expiry in expiries if (expiry - day).days > 7][:2]
    if min(settlements[front], settlements[second]) <= 0:
        raise ValueError(f"Invalid previous settlement for the active pair on {day}")
    contango = (settlements[second] - settlements[front]) / settlements[front]
    return {front: -1, second: 1} if threshold is None or contango >= threshold else {}


def trade_sizes(old: dict[date, int], new: dict[date, int]) -> dict[date, int]:
    return {
        leg: abs(new.get(leg, 0) - old.get(leg, 0))
        for leg in sorted(old.keys() | new.keys())
        if old.get(leg, 0) != new.get(leg, 0)
    }


def daily_mark(old, new, previous, bars, per_side):
    traded = trade_sizes(old, new)
    for leg in old.keys() | new.keys():
        bar = bars[leg]
        if bar.low <= 0 or not bar.low <= bar.open <= bar.high or bar.settlement <= 0:
            raise ValueError(f"Invalid active-contract prices for {leg}: {bar}")
    overnight = sum(qty * (bars[leg].open - previous[leg]) for leg, qty in old.items())
    intraday = sum(qty * (bars[leg].settlement - bars[leg].open) for leg, qty in new.items())
    worst = sum(qty * ((bars[leg].high if qty < 0 else bars[leg].low) - bars[leg].open)
                for leg, qty in new.items())
    return overnight * MULTIPLIER, sum(traded.values()) * per_side, intraday * MULTIPLIER, worst * MULTIPLIER
