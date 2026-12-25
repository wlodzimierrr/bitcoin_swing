"""Deterministic synthetic inputs for the POSTP1-001V2R1 stage-3 tests.

No randomness, clock, network or database: every series is a closed-form
function of its index. Each daily input is built from typed owner records, as
the R1 producers hand them over: reference sessions fixed at their own origins,
the Phase-1 flow owner's ETF windows, and shared exogenous rows that are
byte-identical for both tracks.
"""

from __future__ import annotations

import bisect
import dataclasses
import math
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from functools import cached_property

from btc_predictor.config import load_strategy_config
from btc_predictor.data import EtfFlow, FundingRate, FuturesBasis, OhlcvBar, OpenInterest, PerpVolume
from btc_predictor.data.ohlcv import build_canonical_market_bars, next_bar_timestamp
from btc_predictor.features.flow import CvdObservation, five_day_etf_flow, twenty_day_etf_flow
from btc_predictor.features.positioning import MarketCapObservation
from btc_predictor.research import prospective_integration_corpus as v1
from btc_predictor.research import prospective_r1_composition as M
from btc_predictor.research import prospective_r1_reference as R
from btc_predictor.research.us_equity_market_closures_v2 import load_closures

CONFIG = load_strategy_config()
HOUR = timedelta(hours=1)
DAY = timedelta(days=1)
DELAY = v1.DECISION_DELAY
CONTROL = v1.CONTROL_REFERENCE_ROLE
CANDIDATE = v1.CANDIDATE_REFERENCE_ROLE
CLOSURES = load_closures(date(2023, 1, 1), date(2027, 12, 31))


def utc(year: int, month: int, day: int, hour: int = 0) -> datetime:
    return datetime(year, month, day, hour, tzinfo=UTC)


def q(value: float, places: str = "0.01") -> Decimal:
    return Decimal(repr(value)).quantize(Decimal(places))


def wave(index: float, period: float, phase: float = 0.0) -> float:
    return math.sin(2 * math.pi * (index + phase) / period)


def trending_close(base: float = 30000.0, daily_drift: float = 0.0006, cycle_days: float = 47.0, amplitude: float = 0.07) -> Callable[[int], float]:
    def close_at(hour: int) -> float:
        day = hour / 24.0
        trend = base * math.exp(daily_drift * day)
        cycle = 1.0 + amplitude * wave(day, cycle_days) + 0.02 * wave(day, 9.0, 0.3)
        noise = 1.0 + 0.002 * wave(hour, 5.0) + 0.001 * wave(hour, 13.0, 0.7)
        return trend * cycle * noise

    return close_at


def _hourly(start: datetime, hours: int, close_at: Callable[[int], float], *, exchange: str, provider: str, symbol: str,
            ingested: Callable[[datetime], datetime], volume_at: Callable[[int], float] | None = None,
            missing: frozenset[datetime] = frozenset(), spread: float = 0.002) -> tuple[OhlcvBar, ...]:
    bars = []
    previous = close_at(0)
    for index in range(hours):
        stamp = start + index * HOUR
        close = close_at(index)
        if stamp in missing:
            previous = close
            continue
        volume = volume_at(index) if volume_at is not None else 4.0 + 1.5 * wave(index, 37) + 0.75 * wave(index, 11)
        bars.append(
            OhlcvBar(
                timestamp=stamp, exchange=exchange, symbol=symbol, timeframe="1h",
                open=q(previous), high=q(max(previous, close) * (1 + spread)), low=q(min(previous, close) * (1 - spread)),
                close=q(close), volume=q(volume, "0.0001"), provider=provider, ingested_at=ingested(stamp),
            )
        )
        previous = close
    return tuple(bars)


def engine_ingested(stamp: datetime) -> datetime:
    return stamp + HOUR  # the engine's close clock (Q42)


def _sessions_at_origin(hourly: tuple[OhlcvBar, ...], timeframe: str) -> tuple[OhlcvBar, ...]:
    """Each canonical session as derived at its own origin (five minutes after it closes)."""

    source = [dataclasses.replace(bar, ingested_at=bar.timestamp + HOUR) for bar in hourly]
    far = hourly[-1].timestamp + 400 * DAY
    derived = build_canonical_market_bars(source, data_available_at=far, timeframes=(timeframe,))
    return tuple(
        dataclasses.replace(bar, ingested_at=next_bar_timestamp(bar.timestamp, timeframe) + DELAY) for bar in derived
    )


def us_trading_days(first: date, last: date) -> list[date]:
    days, day = [], first
    while day <= last:
        if day.weekday() < 5 and day not in CLOSURES:
            days.append(day)
        day += DAY
    return days


@dataclass(frozen=True)
class FundSpec:
    fund: str
    launch: date
    aum_base: float
    flow_scale: float


DEFAULT_FUNDS = (
    FundSpec("IBIT", date(2024, 1, 11), 2_000_000_000.0, 40_000_000.0),
    FundSpec("FBTC", date(2024, 1, 11), 1_500_000_000.0, 30_000_000.0),
    FundSpec("ARKB", date(2024, 2, 12), 400_000_000.0, 8_000_000.0),
)


@dataclass
class Market:
    """A synthetic market with two reference roles and one shared exogenous world."""

    start: datetime = field(default_factory=lambda: utc(2023, 1, 2))
    end: datetime = field(default_factory=lambda: utc(2025, 6, 3))
    control_close: Callable[[int], float] = field(default_factory=trending_close)
    candidate_close: Callable[[int], float] = field(default_factory=lambda: trending_close(base=30010.0))
    funds: tuple[FundSpec, ...] = DEFAULT_FUNDS
    derivatives_start: datetime = field(default_factory=lambda: utc(2024, 6, 1))
    missing: dict[str, frozenset[datetime]] = field(default_factory=dict)
    liquidation_at: Callable[[int], float] | None = None
    flow_phase: float = 0.0
    funding_at: Callable[[int], float] | None = None

    @property
    def hours(self) -> int:
        return int((self.end - self.start) / HOUR)

    def _close(self, role: str) -> Callable[[int], float]:
        return self.control_close if role == CONTROL else self.candidate_close

    @cached_property
    def engine_bars(self) -> dict[str, tuple[OhlcvBar, ...]]:
        return {
            role: _hourly(self.start, self.hours, self._close(role), exchange=R.REFERENCE_EXCHANGE, provider=role,
                          symbol=R.REFERENCE_SYMBOL, ingested=engine_ingested, volume_at=lambda _: 0.0,
                          missing=self.missing.get(role, frozenset()))
            for role in (CONTROL, CANDIDATE)
        }

    @cached_property
    def sessions(self) -> dict[str, dict[str, tuple[OhlcvBar, ...]]]:
        return {
            role: {tf: _sessions_at_origin(bars, tf) for tf in ("1d", "1w", "1mo")}
            for role, bars in self.engine_bars.items()
        }

    @cached_property
    def bitstamp(self) -> tuple[OhlcvBar, ...]:
        return _hourly(self.start, self.hours, self.control_close, exchange="bitstamp-venue", provider="bitstamp",
                       symbol="BTC/USD", ingested=lambda stamp: stamp + HOUR + timedelta(minutes=1))

    @cached_property
    def etf_flows(self) -> tuple[EtfFlow, ...]:
        rows = []
        last = (self.end - DAY).date()
        for spec in self.funds:
            for index, day in enumerate(us_trading_days(spec.launch, last)):
                flow = spec.flow_scale * (0.6 + wave(index, 23.0, self.flow_phase) + 0.4 * wave(index, 7.0, 0.2))
                stamp = datetime(day.year, day.month, day.day, 22, tzinfo=UTC)
                rows.append(EtfFlow(fund=spec.fund, observation_date=day, flow_usd=q(flow), aum_usd=q(spec.aum_base * (1.0 + 0.004 * index)),
                                    provider="fixture-etf", source="fixture-etf-source", revision="final",
                                    available_at=stamp, ingested_at=stamp))
        return tuple(sorted(rows, key=lambda row: (row.available_at, row.fund)))

    @cached_property
    def funding(self) -> tuple[FundingRate, ...]:
        rows, instant, index = [], self.derivatives_start, 0
        while instant < self.end:
            rate = self.funding_at(index) if self.funding_at else 0.0001 * (1.0 + 0.6 * wave(index, 31.0) + 0.2 * wave(index, 5.0))
            rows.append(FundingRate(observation_time=instant, exchange="binance", symbol="BTCUSDT", instrument="BTCUSDT-PERP",
                                    funding_rate=q(rate, "0.00000001"), funding_interval_hours=Decimal("8"), provider="binance",
                                    source="fixture-derivatives", available_at=instant + timedelta(minutes=1),
                                    ingested_at=instant + timedelta(minutes=1)))
            instant += timedelta(hours=8)
            index += 1
        return tuple(rows)

    @cached_property
    def open_interest(self) -> tuple[OpenInterest, ...]:
        rows, instant, index = [], self.derivatives_start, 0
        while instant < self.end:
            value = 9_000_000_000.0 * (1.0 + 0.0007 * index) * (1.0 + 0.05 * wave(index, 17.0))
            rows.append(OpenInterest(observation_time=instant, exchange="binance", symbol="BTCUSDT", instrument="BTCUSDT-PERP",
                                     open_interest=q(value), open_interest_unit="USD", provider="binance", source="fixture-derivatives",
                                     available_at=instant + timedelta(minutes=1), ingested_at=instant + timedelta(minutes=1)))
            instant += DAY
            index += 1
        return tuple(rows)

    @cached_property
    def basis(self) -> tuple[FuturesBasis, ...]:
        rows, instant, index = [], self.derivatives_start, 0
        while instant < self.end:
            annualized = 0.08 * (1.0 + 0.5 * wave(index, 29.0) + 0.1 * wave(index, 6.0))
            rows.append(FuturesBasis(observation_time=instant, exchange="binance", symbol="BTCUSD", instrument="BTCUSD-QUARTERLY",
                                     expiry=instant + timedelta(days=60), basis_rate=q(annualized * 60 / 365.0, "0.00000001"),
                                     annualized_basis_rate=q(annualized, "0.00000001"), provider="binance", source="fixture-derivatives",
                                     available_at=instant + timedelta(minutes=1), ingested_at=instant + timedelta(minutes=1)))
            instant += DAY
            index += 1
        return tuple(rows)

    @cached_property
    def perp_volumes(self) -> tuple[PerpVolume, ...]:
        rows, instant, index = [], self.derivatives_start, 0
        while instant < self.end:
            rows.append(PerpVolume(observation_time=instant, exchange="binance", symbol="BTCUSDT", timeframe="1h", volume=Decimal("10.5"),
                                   volume_unit="BTC", notional_usd=q(650000.0 * (1.0 + 0.1 * wave(index, 19.0))), provider="binance",
                                   source="fixture-derivatives", available_at=instant + HOUR + timedelta(minutes=1),
                                   ingested_at=instant + HOUR + timedelta(minutes=1)))
            instant += HOUR
            index += 1
        return tuple(rows)

    @cached_property
    def market_caps(self) -> tuple[MarketCapObservation, ...]:
        rows, instant, index = [], self.start, 0
        while instant < self.end:
            rows.append(MarketCapObservation(observation_time=instant, market_cap_usd=q(self.control_close(index * 24) * 19_500_000.0),
                                             provider=v1.MARKET_CAP_PROVIDER_ID, available_at=instant + 2 * DAY))
            instant += DAY
            index += 1
        return tuple(rows)

    @cached_property
    def cvd(self) -> tuple[CvdObservation, ...]:
        rows = []
        for index in range(self.hours):
            stamp = self.start + index * HOUR
            for market, scale in (("spot", 1.0), ("perp", 1.4)):
                rows.append(CvdObservation(observation_time=stamp, market_type=market, cvd_usd=q(scale * 1_000_000.0 * wave(index, 17.0, 0.1 * scale)),
                                           provider=v1.CVD_PROVIDER_BY_MARKET_TYPE[market], available_at=stamp + HOUR + timedelta(minutes=2)))
        return tuple(rows)

    # -- per decision -------------------------------------------------------------------

    def liquidation(self, decision: datetime) -> dict:
        index = int((decision - self.start) / DAY)
        value = self.liquidation_at(index) if self.liquidation_at else 45.0 + 20.0 * wave(index, 13.0)
        # shaped as stage 2's PROSPECTIVE_LIQUIDATION_PERCENTILE_V1 record states it
        return {"decision_time": decision.strftime("%Y-%m-%dT%H:%M:%SZ"), "liquidation_percentile": str(q(value)), "reason_codes": []}

    def etf_days(self, decision: datetime, count: int = 45) -> tuple[M.EtfPublicationDay, ...]:
        visible = tuple(row for row in self.etf_flows if row.available_at <= decision)
        if not visible:
            return ()
        days = [day for day in us_trading_days(date(2024, 1, 11), (decision - DELAY - DAY).date())]
        out = []
        for day in reversed(days[-count:]):
            funds = tuple(sorted(spec.fund for spec in self.funds if spec.launch <= day))
            five = five_day_etf_flow(visible, as_of=decision, funds=funds, market_holidays=CLOSURES, end_date=day)
            twenty = twenty_day_etf_flow(visible, as_of=decision, funds=funds, market_holidays=CLOSURES, end_date=day)
            out.append(M.EtfPublicationDay(observation_date=day, five_day=five, twenty_day=twenty))
        return tuple(out)

    def _visible(self, rows, decision, *, key=lambda row: row.available_at):
        return tuple(row for row in rows if key(row) <= decision)

    def shared(self, decision: datetime, *, available: dict[str, bool] | None = None, **changes) -> M.SharedInputs:
        start = decision - 800 * DAY
        bitstamp = tuple(bar for bar in self.bitstamp if bar.ingested_at <= decision and bar.timestamp >= start)
        references = available or {role: self.decision_bar(role, decision) is not None for role in (CONTROL, CANDIDATE)}
        values = dict(
            decision_time=decision,
            funding_rates=self._visible(self.funding, decision),
            futures_basis=self._visible(self.basis, decision),
            open_interest=self._visible(self.open_interest, decision),
            perp_volumes=self._visible(self.perp_volumes, decision),
            market_caps=self._visible(self.market_caps, decision),
            cvd_observations=tuple(row for row in self.cvd if decision - DELAY - 21 * HOUR <= row.observation_time <= decision - DELAY - HOUR),
            etf_days=self.etf_days(decision),
            liquidation_percentile=self.liquidation(decision),
            bitstamp_hourly_volume=tuple((bar.timestamp, bar.volume) for bar in bitstamp),
            spot_bars=bitstamp,
            reference_available=tuple(sorted(references.items())),
        )
        values.update(changes)
        return M.SharedInputs(**values)

    def _near(self, role: str, decision: datetime) -> tuple[OhlcvBar, ...]:
        bars = self.engine_bars[role]
        stamps = [bar.timestamp for bar in bars]
        index = bisect.bisect_left(stamps, decision - DELAY - 2 * HOUR)
        return bars[index:index + 4]

    def decision_bar(self, role: str, decision: datetime) -> OhlcvBar | None:
        hour = decision - DELAY - HOUR
        return next((bar for bar in self._near(role, decision) if bar.timestamp == hour), None)

    def track(self, role: str, decision: datetime, **changes) -> M.TrackInputs:
        day_end = decision - DELAY
        sessions = self.sessions[role]

        def visible(bars):
            return tuple(bar for bar in bars if bar.ingested_at <= decision)

        quality = tuple(dataclasses.replace(bar, ingested_at=bar.timestamp + HOUR) for bar in self.engine_bars[role]
                        if day_end - DAY <= bar.timestamp < day_end)
        values = dict(role=role, decision_time=decision, decision_bar=self.decision_bar(role, decision), quality_hours=quality,
                      daily=visible(sessions["1d"]), weekly=visible(sessions["1w"]), monthly=visible(sessions["1mo"]))
        values.update(changes)
        return M.TrackInputs(**values)


class MarketSource:
    """A ``DailyInputSource`` over a synthetic market."""

    def __init__(self, market: Market, **shared_changes) -> None:
        self.market = market
        self.shared_changes = shared_changes
        self.calls: list[tuple[datetime, str]] = []
        self._shared: dict[datetime, M.SharedInputs] = {}

    def engine_bars(self, role: str, *, genesis_cutoff: datetime, last_decision: datetime) -> tuple[OhlcvBar, ...]:
        first = genesis_cutoff - DELAY - HOUR
        last = last_decision - DELAY - HOUR
        return tuple(bar for bar in self.market.engine_bars[role] if first <= bar.timestamp <= last)

    def daily_inputs(self, decision_time: datetime, role: str):
        self.calls.append((decision_time, role))
        if decision_time not in self._shared:  # one shared object for both tracks, as V1 requires
            self._shared[decision_time] = self.market.shared(decision_time, **self.shared_changes)
        return self.market.track(role, decision_time), self._shared[decision_time]
