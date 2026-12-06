"""Deterministic development replay for registered VIX calendar carry."""

import argparse
import csv
import hashlib
import io
import json
from collections import defaultdict
from datetime import date
from pathlib import Path

from atsa.backtest.vix_carry import Bar, daily_mark, target_spread, trade_sizes

INVENTORY_COMMIT = "4d2a3e7f4d1a7d13a2b8c052295ec10e23dc50d8"
CBOE = "https://cdn.cboe.com/data/us/futures/market_statistics/historical_data/VX"
WINDOWS = (("2015-01-02", "2019-12-31"), ("2020-01-02", "2023-12-29"))
STRESS = ("2018-02-05", "2018-02-06", "2020-03-16")
PRINCIPAL = 100_000
FINAL = date.fromisoformat(WINDOWS[-1][1])


def load_market(cache):
    expiries = [date.fromisoformat(value) for value in (cache / "expiries.txt").read_text().splitlines()]
    months = [(day.year, day.month) for day in expiries]
    expected = [(year, month) for year in range(2015, 2025) for month in range(1, 13)
                if (year, month) <= (2024, 3)]
    if months != expected:
        raise ValueError("Monthly contract inventory differs from the registered range")
    quotes, volumes, sources = defaultdict(dict), defaultdict(dict), {}
    for expiry in expiries:
        path = cache / f"VX_{expiry}.csv"
        content = path.read_bytes()
        count = 0
        for row in csv.DictReader(io.StringIO(content.decode("utf-8-sig"))):
            day = date.fromisoformat(row["Trade Date"])
            if day > FINAL:
                continue
            if row["Futures"][1:] != expiry.strftime(" (%b %Y)"):
                raise ValueError(f"Unexpected contract label {row['Futures']} in {path.name}")
            if day > expiry or day.weekday() >= 5 or expiry in quotes[day]:
                raise ValueError(f"Invalid or repeated trade date {day} in {path.name}")
            quotes[day][expiry] = Bar(*(float(row[key]) for key in ("Open", "High", "Low", "Settle")))
            volumes[day][expiry] = int(row["Total Volume"])
            count += 1
        if not count:
            raise ValueError(f"No development data in {path.name}")
        sources[str(expiry)] = {
            "sha256": hashlib.sha256(content).hexdigest(),
            "url": f"{CBOE}/{path.name}",
            "development_rows": count,
        }
    return expiries, dict(quotes), dict(volumes), sources


def evaluate(expiries, quotes, volumes, start, end, side_cost, threshold):
    dates = sorted(quotes)
    first, last = dates.index(start), dates.index(end)
    if not first:
        raise ValueError("No previous trading session")
    positions, yearly, stress = {}, defaultdict(float), {}
    equity = peak = minimum = PRINCIPAL
    max_drawdown = worst_day = max_participation = total_cost = 0.0
    for index in range(first, last + 1):
        day, previous_day = dates[index], dates[index - 1]
        previous = {leg: bar.settlement for leg, bar in quotes[previous_day].items()}
        try:
            target = {} if day == end else target_spread(day, expiries, previous, threshold)
            gap, cost, intraday, worst = daily_mark(positions, target, previous, quotes[day], side_cost)
            for leg, size in trade_sizes(positions, target).items():
                prior_volume = volumes[previous_day][leg]
                if prior_volume <= 0:
                    raise ValueError(f"No prior volume for traded contract {leg}")
                max_participation = max(max_participation, size / prior_volume)
        except (ValueError, KeyError) as error:
            raise ValueError(f"{day} in {start}–{end}: {error}") from error
        opening_equity = equity + gap - cost
        equity = opening_equity + intraday
        minimum = min(minimum, opening_equity, opening_equity + worst, equity)
        peak = max(peak, equity)
        max_drawdown = max(max_drawdown, (peak - equity) / peak)
        day_pnl = gap + intraday - cost
        worst_day = min(worst_day, day_pnl)
        yearly[day.year] += day_pnl
        total_cost += cost
        if str(day) in STRESS:
            stress[str(day)] = day_pnl
        positions = target
    return {
        "sessions": last - first + 1,
        "net_usd": equity - PRINCIPAL,
        "annual_net_usd": dict(yearly),
        "worst_day_usd": worst_day,
        "stress_day_usd": stress,
        "max_settlement_drawdown": max_drawdown,
        "minimum_collateral_usd": minimum,
        "max_prior_volume_fraction": max_participation,
        "total_cost_usd": total_cost,
    }


def replay(cache):
    expiries, quotes, volumes, sources = load_market(cache)
    scores, gates = {}, {}
    for (start, end), required_years in zip(WINDOWS, (4, 3), strict=True):
        key = f"{start}/{end}"
        scores[key] = {
            str(cost): {
                "filtered": evaluate(expiries, quotes, volumes, date.fromisoformat(start), date.fromisoformat(end),
                                     cost, 0.05),
                "always_on": evaluate(expiries, quotes, volumes, date.fromisoformat(start), date.fromisoformat(end),
                                      cost, None),
                "cash_net_usd": 0,
            }
            for cost in (60, 110)
        }
        stress = scores[key]["110"]
        rule = stress["filtered"]
        gates[key] = {
            "positive": rule["net_usd"] > 0,
            "beats_always_on": rule["net_usd"] > stress["always_on"]["net_usd"],
            "positive_years": sum(value > 0 for value in rule["annual_net_usd"].values()) >= required_years,
            "drawdown_limit": rule["max_settlement_drawdown"] < 0.20,
            "collateral_limit": rule["minimum_collateral_usd"] >= 50_000,
            "volume_limit": rule["max_prior_volume_fraction"] <= 0.01,
        }
    return {
        "inventory_commit": INVENTORY_COMMIT,
        "source_contracts": sources,
        "scores": scores,
        "gate": gates,
        "advanced": all(all(checks.values()) for checks in gates.values()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(replay(args.cache), indent=2, sort_keys=True, allow_nan=False) + "\n")
