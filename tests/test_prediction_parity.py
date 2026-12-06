from decimal import Decimal

import pytest

from atsa.backtest.prediction_parity import net_payout, verify_partition


def test_fee_rounding_per_leg_eliminates_small_gross_discount():
    prices = [Decimal("0.20"), Decimal("0.35"), Decimal("0.43")]
    assert net_payout(prices, 1) == (Decimal("0.02"), Decimal("-0.04"))


def test_partition_checks_integer_coverage_and_recorded_settlement():
    def leg(strike, floor, cap, settlement):
        return {"strike_type": strike, "floor_strike": floor, "cap_strike": cap,
                "settlement_value_dollars": settlement}

    legs = [leg("less", None, 70, "0.00"), leg("between", 70, 71, "1.00"), leg("greater", 71, None, "0.00")]
    verify_partition(legs)
    legs[1]["floor_strike"] = 71
    with pytest.raises(ValueError, match="partition"):
        verify_partition(legs)
