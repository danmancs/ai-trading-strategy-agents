import numpy as np
import pytest

from atsa.backtest.etf_rotation import adjusted_opens, target_allocations


def test_adjusted_open_uses_same_price_scale_as_its_session_close():
    opens = adjusted_opens(
        np.array([100.0, 98.0, 101.0]), np.array([100.0, 99.0, 102.0]), np.array([98.0, 99.0, 102.0]),
    )
    assert opens.tolist() == pytest.approx([98.0, 98.0, 101.0])


def test_split_changes_quantity_without_creating_a_return():
    opens = adjusted_opens(
        np.array([100.0, 50.0]), np.array([100.0, 50.0]), np.array([50.0, 50.0]),
    )
    assert opens.tolist() == [50.0, 50.0]


def test_rotation_uses_prior_close_and_unallocated_sleeve_earns_short_treasuries():
    prices = np.full((202, 6), 100.0)
    prices[199] = [110, 90, 90, 95, 100, 101]
    before = target_allocations(prices, 200)
    prices[200:] *= [0.01, 25, 25, 25, 25, 25]
    after = target_allocations(prices, 200)
    assert before["rotation"] == pytest.approx([0.5, 0, 0, 0, 0, 0.5])
    assert before["trend"] == pytest.approx([0.2, 0, 0, 0, 0, 0.8])
    for key in before:
        np.testing.assert_array_equal(before[key], after[key])
