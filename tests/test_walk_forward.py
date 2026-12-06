import numpy as np
import pytest

from atsa.backtest import walk_forward
from atsa.data import Bars


def bars(closes, opens=None):
    close = np.asarray(closes, dtype=float)
    open_ = close if opens is None else np.asarray(opens, dtype=float)
    return Bars("TEST", "1d", np.arange(len(close)) * 86_400_000, open_, np.maximum(open_, close),
                np.minimum(open_, close), close, np.ones(len(close)))


def evaluate(data, rules=None, test_bars=2):
    return walk_forward.run(
        data, rules or {"long": "True", "flat": "False"}, {"control": "True"},
        warmup=1, train_bars=4, embargo_bars=1, test_bars=test_bars, cost_bps=10, periods_per_year=365,
    )


def test_choices_ignore_embargo_and_future_prices():
    a, b = (
        evaluate(bars([100, 101, 102, 104, 108, 109, *tail]), test_bars=3)[0]
        for tail in ([110, 120, 135], [85, 60, 50])
    )
    assert a.selected == b.selected == "long"
    assert a.train_sharpe == b.train_sharpe
    assert a.start == b.start == 6
    assert a.returns["long"][-1] > 0 > b.returns["long"][-1]
    assert a.hindsight == "long"
    assert b.hindsight == "flat"
    revised_gap = evaluate(bars([100, 101, 102, 104, 108, 70, 110, 120, 135]), test_bars=3)[0]
    assert revised_gap.train_sharpe == a.train_sharpe


def test_fold_starts_flat_fills_at_open_and_pays_closing_cost():
    fold = evaluate(bars([100, 101, 102, 104, 108, 130, 110, 132],
                         [100, 100, 100, 100, 100, 100, 100, 121]))[0]
    # Ignore the pre-fold gap, buy at 100, hold through the gap to 121, close at 132.
    assert fold.returns["control"] == pytest.approx([0.999 * 1.1 - 1, 1.2 * 0.999 - 1])
    assert fold.returns["flat"] == pytest.approx([0, 0])
    assert fold.stressed_selected_returns == pytest.approx([0.998 * 1.1 - 1, 1.2 * 0.998 - 1])


def test_later_training_rolls_and_partial_terminal_fold_is_ignored():
    data = bars([100, 101, 102, 104, 108, 109, 110, 120, 80, 60, 50])
    assert [(f.train_start, f.train_stop, f.start, f.stop) for f in evaluate(data)] == [
        (1, 5, 6, 8), (3, 7, 8, 10),
    ]


def test_rejects_insufficient_bars_instead_of_emitting_empty_report():
    with pytest.raises(ValueError, match="complete fold"):
        evaluate(bars([100, 101, 102, 104, 108, 109, 110]))


def test_respects_signal_lag_at_fold_boundary():
    fold = evaluate(bars([100, 101, 102, 104, 108, 130, 110, 132],
                         [100, 100, 100, 100, 100, 100, 100, 121]),
                    {"threshold": "close > 120"})[0]
    assert fold.returns["threshold"] == pytest.approx([0.999 * 1.1 - 1, 1.1 * 0.999 - 1])
