"""Conditional basket payouts for exclusive binary prediction markets."""

from decimal import ROUND_CEILING, Decimal

CENT = Decimal("0.01")
ONE = Decimal(1)
FEE_RATE = Decimal("0.07")


def net_payout(prices, payout):
    gross = payout - sum(prices)
    fees = sum((FEE_RATE * price * (ONE - price)).quantize(CENT, rounding=ROUND_CEILING) for price in prices)
    return gross, gross - fees


def strike_boundary(market, field):
    boundary = Decimal(str(market[field]))
    if not boundary.is_finite() or boundary != boundary.to_integral_value():
        raise ValueError("Strike partition does not use whole degrees")
    return int(boundary)


def verify_partition(markets):
    low_tails, high_tails, middle = [], [], []
    settlements = [Decimal(market["settlement_value_dollars"]) for market in markets]
    if any(value not in (0, 1) for value in settlements) or sum(settlements) != 1:
        raise ValueError("Settlement does not verify the ordinary one-dollar basket payout")
    for market in markets:
        match market["strike_type"]:
            case "less":
                low_tails.append(strike_boundary(market, "cap_strike"))
            case "greater":
                high_tails.append(strike_boundary(market, "floor_strike"))
            case "between":
                middle.append((strike_boundary(market, "floor_strike"), strike_boundary(market, "cap_strike")))
            case _:
                raise ValueError("Unsupported strike partition type")
    if len(low_tails) != 1 or len(high_tails) != 1:
        raise ValueError("Strike partition lacks exactly one tail on each side")
    next_floor = low_tails[0]
    for floor, cap in sorted(middle):
        if floor != next_floor or cap < floor:
            raise ValueError("Strike partition contains a gap or an overlap")
        next_floor = cap + 1
    if next_floor != high_tails[0] + 1:
        raise ValueError("Strike partition does not join the upper tail")
