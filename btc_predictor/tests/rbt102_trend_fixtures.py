"""Synthetic fixtures for RBT-102's trend-core tests: one venue's replay bars, built by hand.

No real-data value is read or computed. Each day's 24 hourly bars are flat at
the day's close, except the first hour, which opens at the day's open (by
default the previous day's close), so a decision's fill price, a day's carry
and its day-end NAV can be computed by hand.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from btc_predictor.backtest.costs import CostProfile, cost_profile
from btc_predictor.data import BITSTAMP_BTC_USD_SYMBOL, BITSTAMP_EXCHANGE, BITSTAMP_PROVIDER_ID, OhlcvBar
from btc_predictor.data import COINBASE_BTC_USD_SYMBOL, COINBASE_EXCHANGE, COINBASE_PROVIDER_ID
from btc_predictor.portfolio.account import ExecutionCosts

HOUR = timedelta(hours=1)
DAY = timedelta(days=1)
START = date(2020, 1, 1)
BITSTAMP = (BITSTAMP_EXCHANGE, BITSTAMP_BTC_USD_SYMBOL, BITSTAMP_PROVIDER_ID)
COINBASE = (COINBASE_EXCHANGE, COINBASE_BTC_USD_SYMBOL, COINBASE_PROVIDER_ID)


def D(value: str | int) -> Decimal:
    return Decimal(str(value))


def utc(year: int, month: int, day: int, hour: int = 0) -> datetime:
    return datetime(year, month, day, hour, tzinfo=UTC)


def midnight(day: date) -> datetime:
    return datetime(day.year, day.month, day.day, tzinfo=UTC)


def hourly_bar(start: datetime, open_: Decimal, close: Decimal, venue: tuple[str, str, str] = BITSTAMP, *, timeframe: str = "1h") -> OhlcvBar:
    exchange, symbol, provider = venue
    return OhlcvBar(
        start, exchange, symbol, timeframe, open_, max(open_, close), min(open_, close), close, D(1), provider, start + HOUR
    )


def daily_bar(day: date, close: Decimal, venue: tuple[str, str, str] = BITSTAMP) -> OhlcvBar:
    """A complete daily bar as the BTC-040 owner derives it in replay: available when its last hour closes."""

    exchange, symbol, provider = venue
    start = midnight(day)
    return OhlcvBar(start, exchange, symbol, "1d", close, close, close, close, D(24), provider, start + DAY)


def daily_series(closes: Sequence[Decimal | int | str], *, start: date = START, missing: Iterable[int] = (), venue: tuple[str, str, str] = BITSTAMP) -> list[OhlcvBar]:
    """Daily bars on consecutive days from ``start``; the day indexes in ``missing`` are left out (incomplete)."""

    gaps = set(missing)
    return [daily_bar(start + DAY * index, D(close), venue) for index, close in enumerate(closes) if index not in gaps]


def hourly_series(
    closes: Sequence[Decimal | int | str],
    *,
    start: date = START,
    opens: Mapping[int, Decimal | int | str] | None = None,
    missing_hours: Iterable[datetime] = (),
    venue: tuple[str, str, str] = BITSTAMP,
) -> list[OhlcvBar]:
    """24 hourly bars a day: day ``i`` closes at ``closes[i]``; its first hour opens at ``opens[i]`` (by default the
    previous close, or the day's own close on the first day). The hours in ``missing_hours`` are left out."""

    gone = set(missing_hours)
    opening = {index: D(value) for index, value in (opens or {}).items()}
    bars: list[OhlcvBar] = []
    previous: Decimal | None = None
    for index, value in enumerate(closes):
        close = D(value)
        first_open = opening.get(index, previous if previous is not None else close)
        day = midnight(start + DAY * index)
        for hour in range(24):
            instant = day + HOUR * hour
            if instant not in gone:
                bars.append(hourly_bar(instant, first_open if hour == 0 else close, close, venue))
        previous = close
    return bars


def costs_profile(rung: str = "stress", *, fee_bps: str = "0", slippage_bps: str = "0", funding_bps: str = "0") -> CostProfile:
    """A cost profile with chosen rates, built on the BTC-181 owner's resolved rung so its evidence checks hold."""

    base = cost_profile(rung)
    costs = ExecutionCosts(base.costs.policy_version, D(fee_bps), D(slippage_bps), D(funding_bps))
    return CostProfile(base.feature_id, base.policy_version, base.parameter_status, base.profile, costs, base.config_metadata, base.reason_codes)
