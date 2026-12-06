import numpy as np

from atsa.backtest.etf_sessions import session_multipliers


def test_overnight_precedes_daytime_and_round_trips_pay_both_fills():
    opens = np.array([110.0, 90.0])
    closes = np.array([100.0, 120.0, 105.0])
    cost = 0.0003
    factor = (1 - cost) / (1 + cost)
    arms = session_multipliers(opens, closes, np.array([False, True]), 3)

    np.testing.assert_allclose(arms["overnight"], np.array([1.10, 0.75]) * factor)
    np.testing.assert_allclose(arms["daytime"], np.array([120 / 110, 105 / 90]) * factor)
    np.testing.assert_allclose(arms["overnight_ex_dividend_excluded"], [1.10 * factor, 1.0])
    np.testing.assert_allclose(arms["buy_and_hold"], [1.20 / (1 + cost), 0.875 * (1 - cost)])


def test_gross_daytime_and_overnight_reconcile_to_total_return():
    opens = np.array([110.0, 90.0])
    closes = np.array([100.0, 120.0, 105.0])
    arms = session_multipliers(opens, closes, np.zeros(2, dtype=bool), 0)

    np.testing.assert_allclose(arms["overnight"] * arms["daytime"], arms["buy_and_hold"])
