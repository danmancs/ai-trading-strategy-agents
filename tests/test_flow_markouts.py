import numpy as np

from atsa.backtest.flow_markouts import markouts


def test_markouts_respect_capture_time_at_signal_and_outcome():
    quotes = np.array([
        [9_500_000, 101, 99],
        [10_000_000, 121, 119],
        [14_500_000, 102, 100],
        [15_000_000, 201, 199],
    ])
    trades = np.array([[stamp, 1, 100, 1] for stamp in [5_000_000, 6_000_000, 7_000_000, 8_000_000, 9_000_000]])
    trades = np.vstack((trades, [9_999_999, -1, 100, 1], [10_000_000, -1, 100, 500]))

    np.testing.assert_allclose(markouts(quotes, trades, np.array([10_000_000])), [[100, -100, 200]])


def test_markouts_skip_stale_quotes_and_ineligible_flow():
    quotes = np.array([[8_999_999, 101, 99], [14_500_000, 102, 100]])
    trades = np.array([[stamp, 1, 100, 1] for stamp in [5_000_000, 6_000_000, 7_000_000, 8_000_000, 9_000_000]])

    assert markouts(quotes, trades, np.array([10_000_000])).shape == (0, 3)
    quotes[0, 0] = 9_000_000
    assert markouts(quotes, trades[:-1], np.array([10_000_000])).shape == (0, 3)
