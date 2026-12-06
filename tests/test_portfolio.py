import numpy as np
import pytest

from atsa.backtest import portfolio


def test_full_investment_and_final_sale_charge_both_sides():
    open_ = np.array([[100.0], [120.0], [150.0]])
    close = np.array([[110.0], [140.0], [160.0]])
    result = portfolio.simulate(open_, close, {1: np.array([1.0])}, cost_bps=100)
    # Buy at 120 with a 1% fee on the actual trade, then sell at 160 with the same fee.
    assert result.equity == pytest.approx([1, 1, 140 / 121.2, 160 * 0.99 / 121.2])
    assert result.traded_notional == pytest.approx([0, 1 / 1.01, 160 / 121.2])


def test_switch_charges_both_legs_and_keeps_cash_nonnegative():
    prices = np.full((3, 2), 100.0)
    result = portfolio.simulate(
        prices, prices, {0: np.array([1.0, 0.0]), 1: np.array([0.0, 1.0])}, cost_bps=100,
    )
    assert result.equity == pytest.approx([1, 1 / 1.01, 0.99 / 1.01**2, 0.99**2 / 1.01**2])
    assert min(result.cash) >= 0


def test_unallocated_weight_stays_in_cash():
    open_ = np.array([[100.0, 200.0]])
    close = np.array([[120.0, 180.0]])
    result = portfolio.simulate(open_, close, {0: np.array([0.5, 0.0])}, cost_bps=0)
    assert result.returns == pytest.approx([0.10])
    assert result.cash[-1] == pytest.approx(1.10)


def test_open_positions_are_carried_when_marking_a_live_snapshot():
    result = portfolio.simulate(
        np.array([[100.0]]), np.array([[110.0]]), {0: np.array([1.0])},
        cost_bps=100, liquidate=False,
    )
    assert result.equity[-1] == pytest.approx(110 / 101)
    assert result.traded_notional[0] == pytest.approx(1 / 1.01)


@pytest.mark.parametrize("weights", [[0.8, 0.4], [-0.1, 0.2], [float("nan"), 0], [1]])
def test_rejects_invalid_weights(weights):
    prices = np.ones((3, 2))
    with pytest.raises(ValueError, match="weights"):
        portfolio.simulate(prices, prices, {0: np.asarray(weights)}, cost_bps=10)
