from datetime import date

import pytest

from atsa.backtest.vix_carry import Bar, daily_mark, target_spread


def test_curve_uses_previous_settlements_and_rolls_before_expiry():
    first, second, third = (date(2024, m, 17) for m in (1, 2, 3))
    settlements = {first: 20, second: 21.1, third: 21.2}
    assert target_spread(date(2024, 1, 9), list(settlements), settlements, 0.05) == {first: -1, second: 1}
    assert target_spread(date(2024, 1, 10), list(settlements), settlements, 0.05) == {}


def test_calendar_roll_marks_each_contract_and_pays_four_sides():
    first, second, third = (date(2024, m, 17) for m in (1, 2, 3))
    old, new = {first: -1, second: 1}, {second: -1, third: 1}
    previous = {first: 20, second: 22, third: 23}
    bars = {first: Bar(21, 22, 20, 21), second: Bar(22, 24, 21, 23), third: Bar(24, 25, 22, 25)}
    overnight, cost, settlement, worst = daily_mark(old, new, previous, bars, 60)
    assert (overnight, cost, settlement, worst) == pytest.approx((-1000, 240, 0, -4000))
