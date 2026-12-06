import runpy
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pytest

RUNNER = Path(__file__).resolve().parents[1] / "research/experiments/E0010-prospective.py"


def test_rejects_missing_or_partially_closed_candles():
    start = date(2024, 1, 1)
    stop = start + timedelta(days=1)
    epoch = 1704067200000
    validate = runpy.run_path(str(RUNNER))["validated_prices"]
    row = [epoch, "100", "110", "90", "105", "12", epoch + 86399999]
    assert validate([row], start, stop).tolist() == [[100, 105]]
    with pytest.raises(ValueError, match="aligned"):
        validate([[*row[:-1], epoch + 86399000]], start, stop)
    with pytest.raises(ValueError, match="expected 1"):
        validate([], start, stop)


def test_appending_candles_preserves_existing_marks():
    replay = runpy.run_path(str(RUNNER))["evaluate"]
    first_day = date(2024, 3, 4)
    prices = np.tile(np.linspace(100, 180, 70)[:, None], (1, 5))
    early = replay(prices[:63], prices[:63], first_day)["10"]["equal_weight"]
    extended = replay(prices, prices, first_day)["10"]["equal_weight"]
    assert early["equity"] == pytest.approx(extended["equity"][:4])
