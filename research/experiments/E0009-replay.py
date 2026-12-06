"""Reproduce the registered no-order Kalshi weather basket quote screen."""

import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from atsa.backtest.prediction_parity import CENT, ONE, net_payout, verify_partition

BASE = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = "KXHIGHNY"
MONTHS = (6, 9)


def load(cache, name, route, download):
    url = BASE + route
    path = cache / (name + ".json")
    if download and not path.exists():
        for attempt in range(3):
            try:
                with urlopen(url, timeout=12) as response:
                    raw = response.read()
                json.loads(raw)
                path.write_bytes(raw)
                break
            except URLError as error:
                if attempt == 2 or (isinstance(error, HTTPError) and error.code not in (429, 500, 502, 503, 504)):
                    raise
                sleep(2 ** attempt)
    raw = path.read_bytes()
    return json.loads(raw), {"url": url, "sha256": hashlib.sha256(raw).hexdigest()}


def quote(candle):
    items = [candle[side][point] for side, point in (
        ("yes_bid", "close"), ("yes_ask", "close"), ("yes_bid", "low"), ("yes_ask", "high"),
    )]
    if any(item is None for item in items):
        return None
    bid, ask, low_bid, high_ask = (Decimal(item) for item in items)
    if not 0 <= low_bid <= bid <= ask <= high_ask <= 1 or not 0 < ask < 1:
        return None
    no = (ONE - bid, min(ONE, ONE - low_bid + CENT)) if bid > 0 else (None, None)
    return ask, no[0], min(ONE, high_ask + CENT), no[1]


def summarize(values):
    if not values:
        return {"gross_positive_minutes": 0, "net_positive_minutes": 0, "best_net_usd": None}
    return {
        "gross_positive_minutes": sum(gross > 0 for gross, _ in values),
        "net_positive_minutes": sum(net > 0 for _, net in values),
        "best_net_usd": str(max(net for _, net in values)),
    }


def score_event(cache, month, day, download):
    date = datetime(2026, month, day, tzinfo=timezone.utc)
    ticker = f"{SERIES}-{date:%y%b%d}".upper()
    sources = {}
    event, sources[ticker + "-event"] = load(cache, ticker + "-event", f"/events/{ticker}", download)
    discovery, sources[ticker + "-markets"] = load(
        cache, ticker + "-markets", f"/historical/markets?event_ticker={ticker}&limit=100", download,
    )
    markets = sorted(discovery["markets"], key=lambda market: market["ticker"])
    legs = [market["ticker"] for market in markets]
    scopes = {market["rules_primary"].rsplit(" is ", 1)[0] for market in markets}
    authorities = {
        provider
        for market in markets
        for provider in ("National Weather Service", "The Weather Company")
        if provider in market["rules_primary"]
    }
    if discovery["cursor"] or len(set(legs)) != len(legs) or not event["event"]["mutually_exclusive"]:
        raise ValueError(f"Unverified exclusivity or incomplete listing for {ticker}")
    if (len(scopes) != 1 or len(authorities) != 1
            or not any(station in next(iter(scopes)) for station in ("Central Park", "New York City (CLINYC)"))):
        raise ValueError(f"Underlying or resolution mismatch for {ticker}: {scopes}")
    verify_partition(markets)
    first = int(date.replace(hour=12).timestamp())
    stop = int(date.replace(hour=20).timestamp())
    params = urlencode({"start_ts": first, "end_ts": stop, "period_interval": 1})
    polls = {}
    for market in markets:
        leg = market["ticker"]
        opened = datetime.fromisoformat(market["open_time"].replace("Z", "+00:00")).timestamp()
        closed = datetime.fromisoformat(market["close_time"].replace("Z", "+00:00")).timestamp()
        if market["event_ticker"] != ticker or not opened <= first < stop < closed:
            raise ValueError(f"{leg} incomplete or outside the scheduled sample")
        data, sources[leg + "-candles"] = load(
            cache, leg + "-candles", f"/historical/markets/{leg}/candlesticks?{params}", download,
        )
        candles = data["candlesticks"]
        polls[leg] = {row["end_period_ts"]: row for row in candles}
        if data["ticker"] != leg or len(polls[leg]) != len(candles):
            raise ValueError(f"Unexpected or duplicated candles for {leg}")

    missing = invalid = 0
    results = {"close_yes": [], "close_no": [], "stressed_yes": [], "stressed_no": []}
    for minute in range(first + 60, stop + 1, 60):
        candles = [polls[leg].get(minute) for leg in legs]
        if any(candle is None for candle in candles):
            missing += 1
            continue
        prices = [quote(candle) for candle in candles]
        if any(price is None for price in prices):
            invalid += 1
            continue
        for (arm, scores), quotes in zip(results.items(), zip(*prices, strict=True), strict=True):
            if any(price is None for price in quotes):
                continue
            payout = ONE if arm.endswith("yes") else Decimal(len(legs) - 1)
            scores.append(net_payout(quotes, payout))

    return date.date().isoformat(), {
        "legs": legs,
        "settlement_source": next(iter(authorities)),
        "eligible_yes_minutes": len(results["close_yes"]),
        "eligible_no_minutes": len(results["close_no"]),
        "eligible_two_sided_minutes": len(results["close_no"]),
        "missing_quote_minutes": missing,
        "invalid_quote_minutes": invalid,
        "basket_metrics": {arm: summarize(scores) for arm, scores in results.items()},
    }, sources


def replay(cache, download):
    series, captured = load(cache, SERIES, f"/series/{SERIES}", download)
    if series["series"]["fee_multiplier"] != 1 or series["series"]["fee_type"] != "quadratic":
        raise ValueError("Series fees differ from the registered schedule")
    sources = {SERIES: captured}
    fee_history, sources[SERIES + "-fee-history"] = load(
        cache, SERIES + "-fee-history", f"/series/fee_changes?series_ticker={SERIES}&show_historical=true", download,
    )
    if fee_history["series_fee_change_arr"]:
        raise ValueError("Series fee history requires date-specific fee verification")
    with ThreadPoolExecutor(max_workers=3) as workers:
        futures = [workers.submit(score_event, cache, month, day, download)
                   for month in MONTHS for day in range(1, 8)]
        events = {}
        for future in futures:
            date, event, captured = future.result()
            events[date] = event
            sources.update(captured)
    weekly = {}
    for month in MONTHS:
        week = f"2026-{month:02d}"
        subset = [event for date, event in events.items() if date.startswith(week)]
        weekly[week] = {
            "eligible_yes_minutes": sum(event["eligible_yes_minutes"] for event in subset),
            "eligible_no_minutes": sum(event["eligible_no_minutes"] for event in subset),
            "positive_stress_days": sum(any(event["basket_metrics"][arm]["net_positive_minutes"] > 0
                                            for arm in ("stressed_yes", "stressed_no")) for event in subset),
        }
    return {"events": events, "weeks": weekly, "source_responses": sources,
            "advanced": all(week["positive_stress_days"] >= 2 for week in weekly.values())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--download", action="store_true", help="Retrieve missing public historical responses")
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(replay(args.cache, args.download), indent=2, sort_keys=True) + "\n")
