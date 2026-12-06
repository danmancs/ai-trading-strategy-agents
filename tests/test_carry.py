import numpy as np
import pytest

from atsa.backtest.carry import simulate


def sample(funding, **options):
    return simulate(
        spot=np.array([100, 100, 100, 100, 110, 120], dtype=float),
        perpetual=np.array([110, 110, 110, 110, 120, 125], dtype=float),
        mark=np.array([110, 110, 110, 110, 120, 125], dtype=float),
        mark_high=np.array([110, 110, 110, 140, 120, 125], dtype=float),
        funding=np.array(funding, dtype=float),
        lookback=3, block_size=2, spot_cost_bps=10, perp_cost_bps=7, **options,
    )[0]


def test_two_leg_pnl_fees_and_interior_funding():
    result = sample([0, 0, 0, 0.05, 0.01, 0.05])
    units = 0.45 / 110
    assert result.funding_pnl == pytest.approx(units * 1.2)
    assert result.basis_pnl == pytest.approx(units * 5)
    assert result.cost == pytest.approx(units * (0.22 + 0.1645))
    assert result.net == pytest.approx(units * (1.2 + 5 - 0.3845))


def test_decision_cannot_see_entry_or_later_funding():
    result = sample([0, 0, 0, 0.1, 0.1, 0.1], min_signal=0.001)
    assert not result.entered
    assert result.net == 0
    result = sample([0, 0, 0.002, -0.1, -0.1, -0.1], min_signal=0.001)
    assert result.entered
    assert result.funding_pnl < 0


def test_adverse_boundary_counts_only_debits_and_mark_high_stresses_short():
    result = sample([0, 0, 0, -0.01, 0, 0.02], adverse_boundary=True)
    assert result.funding_pnl == pytest.approx(-0.0045)
    assert result.min_short_collateral_ratio == pytest.approx((110 - 0.077 - 1.1 - 30) / 140)


def test_rejects_missing_values_instead_of_imputing_funding():
    with pytest.raises(ValueError, match="finite"):
        sample([0, 0, 0, 0, float("nan"), 0])
