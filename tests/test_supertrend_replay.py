import numpy as np
import pytest

from atsa.backtest.supertrend_replay import backtest, target_paths, trend_states


def test_filter_does_not_enter_late_in_the_same_trend():
    direction = np.array([-1, 1, 1, -1, -1, 1])
    above = np.array([-1, -1, 1, -1, 1, 1])
    paths = target_paths(direction, above, 1)
    np.testing.assert_array_equal(paths["unfiltered"], [0, 1, 1, -1, -1])
    np.testing.assert_array_equal(paths["filtered"], [0, 0, 0, -1, -1])


def test_funding_is_charged_to_the_position_held_before_reversal():
    prices = np.full(4, 100.0)
    marks = np.tile([100.0, 100.0, 100.0, 100.0], (4, 1))
    funding = np.array([0.0, 0.001, 0.0])
    result = backtest(np.array([1, -1, 0]), prices, prices, marks, prices * 10_000, funding, 1, 0)
    assert result["funding_usd"] == pytest.approx(-3.0)
    assert result["entries"] == 2
    assert result["equity"][-1] == pytest.approx(9997.0)


def test_future_candles_cannot_change_completed_signals():
    close = 100 + 4 * np.sin(np.arange(240) / 3)
    prices = (close + 1, close - 1, close)
    original = trend_states(*prices)
    prefix = trend_states(*(series[:220] for series in prices))
    for complete, shorter in zip(original, prefix, strict=True):
        np.testing.assert_array_equal(complete[:220], shorter)
