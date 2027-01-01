"""POSTP1-001V2R1 stage 5a: the acceptance graph in two tiers (Q57), and the closure matrix it yields.

Design references: F4a (the closure matrix is a result: each metric's replay runs on the
acceptance graph, and a metric counts as replayable only when its replay ran and agreed), Q3
and DR2 (every metric shows real inclusion and exclusion), Q57 (two tiers) and Q58.

**Synthetic acceptance evidence only.** Every record here is a closed-form function of its
index, under synthetic plan, epoch, roster and reference identities, with no randomness,
clock, network or database. None of it is production evidence: a production chain is verified
against an authorized head supplied out of band (R3-1), which no record here has.

- **Tier 1, the chain path.** A two-day epoch from 2026-04-07 00:05 through the full chain:
  every family's attempts are committed in the hourly receipts and read through the capture
  census. OHLCV, the derivatives, perp volume, the generic series and ETF flows are captured as
  observations; CVD, market cap and the liquidation census as the collector's failure and
  adverse attempts. Both tracks run on ``ChainInputSource``. It shows the chain-bound path and
  real exclusions: warmup (no history before the epoch, Q12), missing inputs, a late hour and a
  refused scope.
- **Tier 2, the evaluable run.** Daily decisions from 2025-04-19 through 2025-06-19, on a
  fixture source with closed-form history from 2023-01-02, through the same composition,
  chronology, stop classifier and metric layer. Three raw venues (Bitstamp, Coinbase,
  Bitfinex); the synthetic references pass Bitstamp's and Coinbase's hours through, as their
  identities say (RR4), each hour fixed at its own decision and each session derived by the
  owner at its origin (R2-5, RR6). Planted hours give the stop classifier its classes: a
  single-venue wick, one venue and then two venues arriving after their hour's decision, a gap
  through the stop on every venue, and the candidate reference's decision hour arriving after
  its decision.
- **The graph** holds, per tier, both tracks' chronology records and the metric evidence.
- **The persisted records** (Q65, Q66) are children beside the graph, in its canonical compact
  form. Tier 1 persists its captured history (the plan, the receipts, the attempts and the native
  records, under the frozen authorized head, and the synthetic ETF roster), what that history
  gives at each daily decision (the censuses, the ETF decision records, the fixed liquidation
  days, the inputs), and both chronologies whole. Tier 2 persists both chronologies whole and the
  input records of each paired sizing opportunity. Each chronology holds the frozen flat state
  before its genesis.
- **Replay** builds tier 1's source from its persisted history alone, verified against the frozen
  authorized head (XR1-2), and tier 2's from its closed-form market. It recomputes both tracks, the
  metric evidence and every persisted record, compares every field, and resolves each digest a
  tier names inside its persisted records, every field holding a digest classified (XR1-R1-1).
- **The closure matrix** is computed from a replayed graph: per metric, whether its replay ran
  and agreed in both tiers, and its inclusion and exclusion counts. A metric is replayable only
  when its replay agreed and it shows at least one included and one excluded slot.
- **The obligation witnesses** (stage 5b, Q62, Q63) are checked at replay, on the recomputed
  tracks and sources, and recorded in the replay record: predecessor links and transitions, the
  root opening and active-stop membership by traversal, V1's classifier rerun, the sizing
  bindings, and on the chain path the persisted history and every family's census.
"""

from __future__ import annotations

import dataclasses
from dataclasses import InitVar, dataclass
import json
import math
import re
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any, Mapping, Sequence

from btc_predictor.backtest.engine import (
    ADD_ACTION, APPLIED, ARM_ENTRY_ACTION, EXECUTED, EXIT_ACTION, QUEUED, RESTING, TRAIL_ACTION, TRIM_ACTION,
)
from btc_predictor.config import load_strategy_config
from btc_predictor.data import EtfFlow, FundingRate, FuturesBasis, OhlcvBar, OpenInterest, PerpVolume
from btc_predictor.data.generic_series import GenericSeriesObservation
from btc_predictor.data.ohlcv import build_canonical_market_bars
from btc_predictor.features.flow import CvdObservation, five_day_etf_flow, twenty_day_etf_flow
from btc_predictor.features.positioning import MarketCapObservation
from btc_predictor.portfolio.state_machine import (
    ADD, ENTER, EXIT, PRE_POSITION_STATES, STOP_MOVE, TERMINAL_POSITION_STATES, TRIM, WATCH, restore_position_lifecycle,
)
from btc_predictor.quant.portfolio import unrealized_pnl
from btc_predictor.risk.trailing import TRAILING_STOP_FEATURE_ID
from btc_predictor.research import prospective_integration_corpus as _v1
from btc_predictor.research import prospective_r1_bars as B
from btc_predictor.research import prospective_r1_calendar as K
from btc_predictor.research import prospective_r1_capture as C
from btc_predictor.research import prospective_r1_chronology as X
from btc_predictor.research import prospective_r1_composition as M
from btc_predictor.research import prospective_r1_drift as D
from btc_predictor.research import prospective_r1_etf as E
from btc_predictor.research import prospective_r1_ledger as L
from btc_predictor.research import prospective_r1_liquidation as Q
from btc_predictor.research import prospective_r1_metrics as T
from btc_predictor.research import prospective_r1_reference as R
from btc_predictor.research import prospective_r1_sql as S
from btc_predictor.research import prospective_source_integrity as _source_integrity
from btc_predictor.research.us_equity_market_closures_v2 import load_closures

ACCEPTANCE_VERSION = "PROSPECTIVE_R1_ACCEPTANCE_GRAPH_V1"
CLOSURE_MATRIX_VERSION = "PROSPECTIVE_R1_METRIC_REPLAY_CLOSURE_MATRIX_V1"
DIGEST_FIELD = M.DIGEST_FIELD

TIER_CHAIN = "TIER_1_CHAIN_PATH"
TIER_EVALUABLE = "TIER_2_EVALUABLE_RUN"
TIERS = (TIER_CHAIN, TIER_EVALUABLE)

CONTROL = _v1.CONTROL_REFERENCE_ROLE
CANDIDATE = _v1.CANDIDATE_REFERENCE_ROLE
CONTROL_PROVIDER = "bitstamp"
CANDIDATE_PROVIDER = "coinbase"
THIRD_PROVIDER = "bitfinex"
IDENTITIES = (
    R.synthetic_single_provider(CONTROL, CONTROL_PROVIDER),
    R.synthetic_single_provider(CANDIDATE, CANDIDATE_PROVIDER),
)

_HOUR = timedelta(hours=1)
_DAY = timedelta(days=1)
_DELAY = _v1.DECISION_DELAY
_LATE = "LATE"
_LATE_ARRIVAL = timedelta(hours=3)  # after the hour's own decision, before the next day's origin


class AcceptanceRefused(ValueError):
    """The acceptance graph refused its inputs or a presented record."""


def _utc(year: int, month: int, day: int, hour: int = 0) -> datetime:
    return datetime(year, month, day, hour, tzinfo=UTC)


def _q(value: float, places: str = "0.01") -> Decimal:
    return Decimal(repr(value)).quantize(Decimal(places))


def _wave(index: float, period: float, phase: float = 0.0) -> float:
    return math.sin(2 * math.pi * (index + phase) / period)


# ---------------------------------------------------------------------------
# Tier 2: the evaluable run, on a closed-form market with history before its start
# ---------------------------------------------------------------------------

EVALUABLE_HISTORY_START = _utc(2023, 1, 2)
EVALUABLE_END = _utc(2025, 7, 3)
EVALUABLE_GENESIS = datetime(2025, 4, 19, 0, 5, tzinfo=UTC)
EVALUABLE_LAST = datetime(2025, 6, 19, 0, 5, tzinfo=UTC)  # 62 daily decisions, about two months (Q57)
EVALUABLE_DERIVATIVES_START = _utc(2024, 6, 1)
EVALUABLE_FUNDS = (
    ("IBIT", date(2024, 1, 11), 2_000_000_000.0, 40_000_000.0),
    ("FBTC", date(2024, 1, 11), 1_500_000_000.0, 30_000_000.0),
    ("ARKB", date(2024, 2, 12), 400_000_000.0, 8_000_000.0),
)
EVALUABLE_FLOW_PHASE = 4.0
# each venue's closed-form close: Bitstamp the control's, Coinbase the candidate's
_VENUE_BASE = {CONTROL_PROVIDER: 30000.0, CANDIDATE_PROVIDER: 30010.0, THIRD_PROVIDER: 29995.0}
_SPREAD = 0.002
# the planted hours, by venue: their prices (open, high, low, close), or missing. The control
# track holds a position from 2025-05-04 01:00 with its stop at about 51,524.6 (in the run
# without plantings) until the gap below.
PLANTED_HOURS: dict[tuple[str, datetime], tuple[str, str, str, str] | str] = {
    # a single-venue wick through the control stop: ISOLATED_VENUE_STOP_EVENT
    (THIRD_PROVIDER, _utc(2025, 5, 8, 12)): ("54548.30", "54800.00", "51500.00", "54665.60"),
    # one venue arriving after the hour's decision, the quorum met: the class cannot be
    # established, NOT_EVALUABLE with REQUIRED_INPUT_MISSING (Q59)
    (THIRD_PROVIDER, _utc(2025, 5, 7, 15)): _LATE,
    # two venues arriving after the hour's decision: below the provider quorum, and no prior
    # consensus the hour after; the candidate's engine bar is absent, its session forms later
    (CANDIDATE_PROVIDER, _utc(2025, 5, 9, 8)): _LATE,
    (THIRD_PROVIDER, _utc(2025, 5, 9, 8)): _LATE,
    # a gap through the stop on every venue: CROSS_MARKET_CONFIRMED and GAP_THROUGH at once
    (CONTROL_PROVIDER, _utc(2025, 5, 12, 10)): ("51400.00", "51480.00", "51300.00", "51450.00"),
    (CANDIDATE_PROVIDER, _utc(2025, 5, 12, 10)): ("51410.00", "51490.00", "51310.00", "51460.00"),
    (THIRD_PROVIDER, _utc(2025, 5, 12, 10)): ("51395.00", "51475.00", "51295.00", "51445.00"),
    # the candidate reference's decision hour arriving after its decision: REFERENCE_UNAVAILABLE
    # at 2025-05-21 00:05, and that day's session absent at its origin
    (CANDIDATE_PROVIDER, _utc(2025, 5, 20, 23)): _LATE,
}


def _close(provider: str, index: int) -> float:
    """A trending, cycling close per venue (the stage-3 fixture's market)."""

    day = index / 24.0
    trend = _VENUE_BASE[provider] * math.exp(0.0006 * day)
    cycle = 1.0 + 0.07 * _wave(day, 47.0) + 0.02 * _wave(day, 9.0, 0.3)
    noise = 1.0 + 0.002 * _wave(index, 5.0) + 0.001 * _wave(index, 13.0, 0.7)
    return trend * cycle * noise


def _session_start(hour: datetime, timeframe: str) -> datetime:
    """The canonical UTC session an hour belongs to: its day, its Monday week, its month."""

    day = hour.replace(hour=0, minute=0, second=0, microsecond=0)
    if timeframe == "1d":
        return day
    if timeframe == "1w":
        return day - timedelta(days=day.weekday())
    if timeframe == "1mo":
        return day.replace(day=1)
    raise AcceptanceRefused(f"no canonical session {timeframe!r}")


def _trading_days(first: date, last: date, closures: frozenset[date]) -> list[date]:
    days, day = [], first
    while day <= last:
        if day.weekday() < 5 and day not in closures:
            days.append(day)
        day += _DAY
    return days


class EvaluableMarket:
    """Tier 2's closed-form market: three venues, the two synthetic references, one shared world."""

    @D.pinned
    def __init__(self) -> None:
        self.hours = int((EVALUABLE_END - EVALUABLE_HISTORY_START) / _HOUR)
        self.closures = frozenset(load_closures(date(2023, 1, 1), date(2027, 12, 31)))
        self.venues = {provider: self._venue(provider) for provider in sorted(_VENUE_BASE)}
        self.venue_index = {provider: {bar.timestamp: bar for bar in bars} for provider, bars in self.venues.items()}
        passed = {CONTROL: self._reference(CONTROL, CONTROL_PROVIDER), CANDIDATE: self._reference(CANDIDATE, CANDIDATE_PROVIDER)}
        self.provider_of = {CONTROL: CONTROL_PROVIDER, CANDIDATE: CANDIDATE_PROVIDER}
        # an engine bar is its hour fixed at the hour's own decision (R2-5): one arriving later is absent
        self.references = {role: tuple(bar for bar in bars if self._arrived(role, bar.timestamp, bar.timestamp + _HOUR + _DELAY))
                           for role, bars in passed.items()}
        self.sessions = {role: {tf: self._sessions(self._reference(role, self.provider_of[role], observed=True), tf)
                                for tf in B.SESSION_TIMEFRAMES} for role in passed}
        self.index = {role: {bar.timestamp: bar for bar in bars} for role, bars in self.references.items()}
        self.passed_index = {role: {bar.timestamp: bar for bar in bars} for role, bars in passed.items()}
        self.etf_flows = self._etf_flows()
        self.funding = self._series(timedelta(hours=8), self._funding_row)
        self.open_interest = self._series(_DAY, self._open_interest_row)
        self.basis = self._series(_DAY, self._basis_row)
        self.perp_volumes = self._series(_HOUR, self._perp_row)
        self.market_caps = tuple(
            MarketCapObservation(observation_time=EVALUABLE_HISTORY_START + k * _DAY,
                                 market_cap_usd=_q(_close(CONTROL_PROVIDER, k * 24) * 19_500_000.0),
                                 provider=_v1.MARKET_CAP_PROVIDER_ID, available_at=EVALUABLE_HISTORY_START + (k + 2) * _DAY)
            for k in range(int((EVALUABLE_END - EVALUABLE_HISTORY_START) / _DAY))
        )
        self.cvd = tuple(
            CvdObservation(observation_time=EVALUABLE_HISTORY_START + k * _HOUR, market_type=market,
                           cvd_usd=_q(scale * 1_000_000.0 * _wave(k, 17.0, 0.1 * scale)),
                           provider=_v1.CVD_PROVIDER_BY_MARKET_TYPE[market],
                           available_at=EVALUABLE_HISTORY_START + (k + 1) * _HOUR + timedelta(minutes=2))
            for k in range(self.hours)
            for market, scale in (("spot", 1.0), ("perp", 1.4))
        )
        self.cvd_index: dict[datetime, list[CvdObservation]] = {}
        for row in self.cvd:
            self.cvd_index.setdefault(row.observation_time, []).append(row)

    def _venue(self, provider: str) -> tuple[OhlcvBar, ...]:
        bars = []
        previous = _close(provider, 0)
        for index in range(self.hours):
            stamp = EVALUABLE_HISTORY_START + index * _HOUR
            close = _close(provider, index)
            planted = PLANTED_HOURS.get((provider, stamp))
            volume = 4.0 + 1.5 * _wave(index, 37) + 0.75 * _wave(index, 11)
            if planted is None or planted == _LATE:
                prices = (_q(previous), _q(max(previous, close) * (1 + _SPREAD)), _q(min(previous, close) * (1 - _SPREAD)), _q(close))
            else:
                prices = tuple(Decimal(value) for value in planted)
            arrival = stamp + _LATE_ARRIVAL if planted == _LATE else stamp + _HOUR + timedelta(minutes=1)
            bars.append(
                OhlcvBar(timestamp=stamp, exchange=f"{provider}-venue", symbol="BTC/USD", timeframe="1h",
                         open=prices[0], high=prices[1], low=prices[2], close=prices[3], volume=_q(volume, "0.0001"),
                         provider=provider, ingested_at=arrival)
            )
            previous = close
        return tuple(bars)

    def _reference(self, role: str, provider: str, *, observed: bool = False) -> tuple[OhlcvBar, ...]:
        """The synthetic single-provider reference: the venue's hour, passed through (RR4), on
        the engine's close clock (Q42), or with its observed availability, the venue's arrival,
        as a session constituent (``reference_source_bar``)."""

        return tuple(
            dataclasses.replace(bar, exchange=R.REFERENCE_EXCHANGE, symbol=R.REFERENCE_SYMBOL, volume=R.REFERENCE_VOLUME,
                                provider=role, ingested_at=bar.ingested_at if observed else bar.timestamp + _HOUR)
            for bar in self.venues[provider]
        )

    def _arrived(self, role: str, hour: datetime, by: datetime) -> bool:
        bar = self.venue_index[self.provider_of[role]].get(hour)
        return bar is not None and bar.ingested_at <= by

    def _sessions(self, observed: tuple[OhlcvBar, ...], timeframe: str) -> tuple[OhlcvBar, ...]:
        """Each canonical session derived once, at its own origin five minutes after it closes, by
        the owner on its constituent hours with their observed availability: an hour arriving
        after the origin leaves the session absent, and it stays absent (R2-5, RR6, S5A-9)."""

        by_hour = {bar.timestamp: bar for bar in observed}
        starts = sorted({_session_start(bar.timestamp, timeframe) for bar in observed})
        kept = []
        for start in starts:
            origin = B.session_origin(timeframe, start)
            constituents = [by_hour[hour] for hour in B.session_hours(timeframe, start) if hour in by_hour]
            derived = build_canonical_market_bars(constituents, data_available_at=origin, timeframes=(timeframe,))
            if len(derived) > 1 or any(bar.timestamp != start for bar in derived):
                raise AcceptanceRefused(f"a {timeframe} session at {C._iso(start)} derives one bar or none")
            kept.extend(dataclasses.replace(bar, ingested_at=origin) for bar in derived)
        return tuple(kept)

    def _etf_flows(self) -> tuple[EtfFlow, ...]:
        rows = []
        last = (EVALUABLE_END - _DAY).date()
        for fund, launch, aum, scale in EVALUABLE_FUNDS:
            for index, day in enumerate(_trading_days(launch, last, self.closures)):
                flow = scale * (0.6 + _wave(index, 23.0, EVALUABLE_FLOW_PHASE) + 0.4 * _wave(index, 7.0, 0.2))
                stamp = datetime(day.year, day.month, day.day, 22, tzinfo=UTC)
                rows.append(EtfFlow(fund=fund, observation_date=day, flow_usd=_q(flow), aum_usd=_q(aum * (1.0 + 0.004 * index)),
                                    provider="fixture-etf", source="fixture-etf-source", revision="final",
                                    available_at=stamp, ingested_at=stamp))
        return tuple(sorted(rows, key=lambda row: (row.available_at, row.fund)))

    def _series(self, step: timedelta, row) -> tuple[Any, ...]:
        rows, instant, index = [], EVALUABLE_DERIVATIVES_START, 0
        while instant < EVALUABLE_END:
            rows.append(row(instant, index))
            instant += step
            index += 1
        return tuple(rows)

    @staticmethod
    def _funding_row(instant: datetime, index: int) -> FundingRate:
        rate = 0.0001 * (1.0 + 0.6 * _wave(index, 31.0) + 0.2 * _wave(index, 5.0))
        return FundingRate(observation_time=instant, exchange="binance", symbol="BTCUSDT", instrument="BTCUSDT-PERP",
                           funding_rate=_q(rate, "0.00000001"), funding_interval_hours=Decimal("8"), provider="binance",
                           source="fixture-derivatives", available_at=instant + timedelta(minutes=1),
                           ingested_at=instant + timedelta(minutes=1))

    @staticmethod
    def _open_interest_row(instant: datetime, index: int) -> OpenInterest:
        value = 9_000_000_000.0 * (1.0 + 0.0007 * index) * (1.0 + 0.05 * _wave(index, 17.0))
        return OpenInterest(observation_time=instant, exchange="binance", symbol="BTCUSDT", instrument="BTCUSDT-PERP",
                            open_interest=_q(value), open_interest_unit="USD", provider="binance", source="fixture-derivatives",
                            available_at=instant + timedelta(minutes=1), ingested_at=instant + timedelta(minutes=1))

    @staticmethod
    def _basis_row(instant: datetime, index: int) -> FuturesBasis:
        annualized = 0.08 * (1.0 + 0.5 * _wave(index, 29.0) + 0.1 * _wave(index, 6.0))
        return FuturesBasis(observation_time=instant, exchange="binance", symbol="BTCUSD", instrument="BTCUSD-QUARTERLY",
                            expiry=instant + timedelta(days=60), basis_rate=_q(annualized * 60 / 365.0, "0.00000001"),
                            annualized_basis_rate=_q(annualized, "0.00000001"), provider="binance", source="fixture-derivatives",
                            available_at=instant + timedelta(minutes=1), ingested_at=instant + timedelta(minutes=1))

    @staticmethod
    def _perp_row(instant: datetime, index: int) -> PerpVolume:
        return PerpVolume(observation_time=instant, exchange="binance", symbol="BTCUSDT", timeframe="1h", volume=Decimal("10.5"),
                          volume_unit="BTC", notional_usd=_q(650000.0 * (1.0 + 0.1 * _wave(index, 19.0))), provider="binance",
                          source="fixture-derivatives", available_at=instant + _HOUR + timedelta(minutes=1),
                          ingested_at=instant + _HOUR + timedelta(minutes=1))

    # -- per decision ---------------------------------------------------------------------

    def _visible(self, rows: Sequence[Any], decision: datetime) -> tuple[Any, ...]:
        return tuple(row for row in rows if row.available_at <= decision)

    def _etf_days(self, decision: datetime, count: int = 45) -> tuple[M.EtfPublicationDay, ...]:
        visible = self._visible(self.etf_flows, decision)
        days = _trading_days(date(2024, 1, 11), (decision - _DELAY - _DAY).date(), self.closures)
        out = []
        for day in reversed(days[-count:]):
            funds = tuple(sorted(fund for fund, launch, _, _ in EVALUABLE_FUNDS if launch <= day))
            five = five_day_etf_flow(visible, as_of=decision, funds=funds, market_holidays=self.closures, end_date=day)
            twenty = twenty_day_etf_flow(visible, as_of=decision, funds=funds, market_holidays=self.closures, end_date=day)
            out.append(M.EtfPublicationDay(observation_date=day, five_day=five, twenty_day=twenty))
        return tuple(out)

    def _liquidation(self, decision: datetime) -> dict[str, Any]:
        index = int((decision - EVALUABLE_HISTORY_START) / _DAY)
        value = 45.0 + 20.0 * _wave(index, 13.0)
        # shaped as stage 2's PROSPECTIVE_LIQUIDATION_PERCENTILE_V1 record states it
        return {"decision_time": decision.strftime("%Y-%m-%dT%H:%M:%SZ"), "liquidation_percentile": str(_q(value)), "reason_codes": []}

    @D.pinned
    def decision_bar(self, role: str, decision: datetime) -> OhlcvBar | None:
        return self.index[role].get(decision - _DELAY - _HOUR)

    @D.pinned
    def shared(self, decision: datetime) -> M.SharedInputs:
        start = decision - 800 * _DAY
        bitstamp = tuple(bar for bar in self.venues[CONTROL_PROVIDER] if bar.ingested_at <= decision and bar.timestamp >= start)
        references = {role: self.decision_bar(role, decision) is not None for role in (CONTROL, CANDIDATE)}
        cvd_hours = [decision - _DELAY - k * _HOUR for k in range(21, 0, -1)]
        return M.SharedInputs(
            decision_time=decision,
            funding_rates=self._visible(self.funding, decision),
            futures_basis=self._visible(self.basis, decision),
            open_interest=self._visible(self.open_interest, decision),
            perp_volumes=self._visible(self.perp_volumes, decision),
            market_caps=self._visible(self.market_caps, decision),
            cvd_observations=tuple(row for hour in cvd_hours for row in self.cvd_index.get(hour, ())),
            etf_days=self._etf_days(decision),
            liquidation_percentile=self._liquidation(decision),
            bitstamp_hourly_volume=tuple((bar.timestamp, bar.volume) for bar in bitstamp),
            spot_bars=bitstamp,
            reference_available=tuple(sorted(references.items())),
        )

    @D.pinned
    def track(self, role: str, decision: datetime) -> M.TrackInputs:
        day_end = decision - _DELAY
        sessions = self.sessions[role]

        def visible(bars: Sequence[OhlcvBar]) -> tuple[OhlcvBar, ...]:
            return tuple(bar for bar in bars if bar.ingested_at <= decision)

        # the last completed day's reference hours as this decision admits them (Q13)
        hours = [day_end - _DAY + k * _HOUR for k in range(24)]
        quality = tuple(self.passed_index[role][hour] for hour in hours
                        if hour in self.passed_index[role] and self._arrived(role, hour, decision))
        return M.TrackInputs(role=role, decision_time=decision, decision_bar=self.decision_bar(role, decision), quality_hours=quality,
                             daily=visible(sessions["1d"]), weekly=visible(sessions["1w"]), monthly=visible(sessions["1mo"]))


class EvaluableSource:
    """Tier 2's ``DailyInputSource`` and stop source over the evaluable market."""

    @D.pinned
    def __init__(self, market: EvaluableMarket) -> None:
        if type(market) is not EvaluableMarket:
            raise AcceptanceRefused("tier 2 reads the evaluable market")
        self._market = market
        self._shared: dict[datetime, M.SharedInputs] = {}

    @D.pinned
    def engine_bars(self, role: str, *, genesis_cutoff: datetime, last_decision: datetime) -> tuple[OhlcvBar, ...]:
        first = genesis_cutoff - _DELAY - _HOUR
        last = last_decision - _DELAY - _HOUR
        return tuple(bar for bar in self._market.references[role] if first <= bar.timestamp <= last)

    @D.pinned
    def daily_inputs(self, decision_time: datetime, role: str) -> tuple[M.TrackInputs, M.SharedInputs]:
        if decision_time not in self._shared:  # one shared object for both tracks, as V1 requires
            self._shared[decision_time] = self._market.shared(decision_time)
        return self._market.track(role, decision_time), self._shared[decision_time]

    @D.pinned
    def stop_inputs(self, observation_time: datetime) -> X.StopInputs:
        """The venues' rows of the hour and the hour before, each as available at the slot's
        hourly decision, and each role's reference hour (its venue's hour passed through)."""

        hour = M._utc(observation_time, "observation time")
        decision = _v1.decision_time_for(hour, _v1.STOP_HOURLY_CADENCE)

        def rows(at: datetime) -> tuple[Any, ...]:
            out = []
            for provider in _v1.REQUIRED_PROVIDER_IDS:
                bar = self._market.venue_index[provider].get(at)
                if bar is not None and bar.ingested_at <= decision:
                    out.append(_v1.ProviderObservation(provider_id=provider, observation_time=at, available_at=bar.ingested_at,
                                                       open=bar.open, high=bar.high, low=bar.low, close=bar.close))
            return tuple(out)

        references: dict[str, dict[str, Any] | None] = {}
        for identity in IDENTITIES:
            bar = self._market.venue_index[identity.settings["provider"]].get(hour)
            if bar is None or bar.ingested_at > decision:
                references[identity.role] = None
                continue
            record = {"close": str(bar.close), "high": str(bar.high), "identity_sha256": identity.identity_sha256, "low": str(bar.low),
                      "observed_available_at": C._iso(bar.ingested_at), "open": str(bar.open)}
            record["record_sha256"] = M.digest(record)
            references[identity.role] = record
        return X.build_stop_inputs(observation_time=hour, providers=rows(hour), prior_providers=rows(hour - _HOUR),
                                   references=references, evidence={"source": TIER_EVALUABLE, "venues": list(_v1.REQUIRED_PROVIDER_IDS)},
                                   refusal=None)


# ---------------------------------------------------------------------------
# Tier 1: the chain path, a two-day epoch through the full chain
# ---------------------------------------------------------------------------

CHAIN_DAY_START = _utc(2026, 4, 7)  # a Tuesday
CHAIN_GENESIS = CHAIN_DAY_START + _DELAY
CHAIN_HEAD = CHAIN_DAY_START + 2 * _DAY + _DELAY
# Bitstamp's hour 2026-04-08 06:00 arrives after its own decision, before the next daily cutoff
CHAIN_LATE_HOUR = CHAIN_DAY_START + 30 * _HOUR
CHAIN_LATE_COMMIT = CHAIN_DAY_START + 47 * _HOUR + _DELAY
CHAIN_EXPIRY = "2026-06-26T08:00:00Z"
_FUNDING_ID = {"exchange": "binance", "instrument": "BTC-PERP", "provider": "binance", "symbol": "BTCUSDT"}
_BASIS_ID = {"exchange": "deribit", "expiry": CHAIN_EXPIRY, "instrument": "BTC-26JUN26", "provider": "deribit", "symbol": "BTC"}
_PERP_ID = {"exchange": "binance", "provider": "binance", "symbol": "BTCUSDT", "timeframe": "1h"}
_VIX_ID = {"provider": "macro", "series_id": "VIX", "series_type": "macro"}
_SOPR_ID = {"provider": "chain", "series_id": "SOPR", "series_type": "onchain"}
_EIGHT_HOURS = {"kind": C.SCHEDULE_INTERVAL, "period_seconds": 8 * 3600, "phase_seconds": 0}
_HOURLY = {"kind": C.SCHEDULE_INTERVAL, "period_seconds": 3600, "phase_seconds": 0}
_DAILY = {"kind": C.SCHEDULE_INTERVAL, "period_seconds": 86400, "phase_seconds": 0}
_PUBLICATION = {"kind": C.SCHEDULE_PUBLICATION_DAY}
_CITATION = {"document_title": "Synthetic prospectus", "publisher": "Synthetic issuer", "retrieved_at": "2026-12-30T00:00:00Z",
             "retrieved_sha256": "0" * 64, "url": "https://example.invalid/synthetic"}
CHAIN_FUNDS = (("AAA", "2024-01-11", None), ("BBB", "2024-01-11", "2026-03-20"), ("CCC", "2026-03-25", None))
# R3-1 (XR1-2): the acceptance fixture's authorized receipt-chain head, a frozen constant supplied out of
# band, as a production head comes from POSTP1-004's attested store. The chain the fixture builds is
# verified against it, never against its own computed head, so a consistently rehashed substitute
# prefix refuses
CHAIN_AUTHORIZED_HEAD_SHA256 = "1cf3aba711b2048f1f39f9e5d7be6f60fcea95022b44cec36c39d44528c3bdd5"


def _chain_plan() -> dict[str, Any]:
    return C.build_capture_plan(
        "synthetic-acceptance-tier1",
        [
            *C.frozen_plan_facts(),
            C._plan_entry(C.FAMILY_FUNDING, _FUNDING_ID, _EIGHT_HOURS),
            C._plan_entry(C.FAMILY_OPEN_INTEREST, _FUNDING_ID, _EIGHT_HOURS),
            C._plan_entry(C.FAMILY_BASIS, _BASIS_ID, _EIGHT_HOURS),
            C._plan_entry(C.FAMILY_PERP_VOLUME, _PERP_ID, _HOURLY),
            C._plan_entry(C.FAMILY_GENERIC, _VIX_ID, _PUBLICATION),
            C._plan_entry(C.FAMILY_GENERIC, _SOPR_ID, _DAILY),
            *(C._plan_entry(C.FAMILY_ETF, {"fund": fund, "provider": "prov"}, _PUBLICATION) for fund, _, _ in CHAIN_FUNDS),
        ],
    )


def _commit(available: datetime) -> datetime:
    """The first scheduled cutoff at or after an availability, never before the genesis."""

    cutoff = available.replace(minute=5, second=0, microsecond=0)
    cutoff = cutoff if cutoff >= available else cutoff + _HOUR
    return max(cutoff, CHAIN_GENESIS)


def _observation_attempt(family: str, record: Mapping[str, Any], tag: str) -> dict[str, Any]:
    identity = {name: record[name] for name in C.IDENTITY_FIELDS[family]}
    key = C.key_id(family, identity, record["observation_time"])
    return C.build_attempt(attempt_id=f"{family}-{tag}-{record['record_sha256'][:12]}", family=family, kind=C.ATTEMPT_OBSERVATION,
                           covered_key_ids=[key], native_record_sha256=record["record_sha256"])


def _chain_captures(plan: Mapping[str, Any]) -> tuple[dict[str, dict[str, Any]], dict[datetime, list[dict[str, Any]]]]:
    """Every family's attempts, each committed at the first cutoff that may admit it."""

    records: dict[str, dict[str, Any]] = {}
    groups: dict[datetime, list[dict[str, Any]]] = {}

    def commit(at: datetime, attempt: dict[str, Any], record: Mapping[str, Any] | None = None) -> None:
        if record is not None:
            records[record["record_sha256"]] = dict(record)
        groups.setdefault(at, []).append(attempt)

    # OHLCV: each venue's hour at its own hourly decision; one Bitstamp hour arrives late
    venues = tuple(identity["provider"] for identity in C.plan_identities(plan, C.FAMILY_OHLCV))
    for p_index, provider in enumerate(venues):
        for index in range(2 * 24 + 1):
            stamp = CHAIN_DAY_START - _HOUR + index * _HOUR
            price = Decimal(100 + index + 10 * p_index)
            bar = OhlcvBar(timestamp=stamp, exchange=f"{provider}-venue", symbol="BTC/USD", timeframe="1h", open=price,
                           high=price + 2, low=price - 2, close=price, volume=Decimal("1.5"), provider=provider,
                           ingested_at=stamp + _HOUR + timedelta(minutes=1))
            record = B.build_ohlcv_hour(bar)
            at = CHAIN_LATE_COMMIT if (provider, stamp) == (CONTROL_PROVIDER, CHAIN_LATE_HOUR) else max(stamp + _HOUR + _DELAY, CHAIN_GENESIS)
            commit(at, _observation_attempt(C.FAMILY_OHLCV, record, f"{p_index}-{index}"), record)
    # the derivatives every eight hours; one funding instant twice under one raw key, which refuses its scope
    for k in range(6):
        stamp = CHAIN_DAY_START + k * 8 * _HOUR
        minute = stamp + timedelta(minutes=1)
        rows = [
            (C.FAMILY_FUNDING, FundingRate(observation_time=stamp, **_FUNDING_ID, funding_rate=Decimal(f"0.000{k + 1}"),
                                           funding_interval_hours=Decimal("8"), source="fixture", available_at=minute, ingested_at=minute)),
            (C.FAMILY_OPEN_INTEREST, OpenInterest(observation_time=stamp, **_FUNDING_ID, open_interest=Decimal(1000 + k),
                                                  open_interest_unit="USD", source="fixture", available_at=minute, ingested_at=minute)),
            (C.FAMILY_BASIS, FuturesBasis(observation_time=stamp, exchange="deribit", symbol="BTC", instrument="BTC-26JUN26",
                                          expiry=C._parse(CHAIN_EXPIRY), basis_rate=Decimal("0.01"), annualized_basis_rate=Decimal("0.05"),
                                          provider="deribit", source="fixture", available_at=minute, ingested_at=minute)),
        ]
        if k == 4:
            rows.append((C.FAMILY_FUNDING, FundingRate(observation_time=stamp, **_FUNDING_ID, funding_rate=Decimal("0.0099"),
                                                       funding_interval_hours=Decimal("8"), source="fixture", available_at=minute,
                                                       ingested_at=minute)))
        for n, (family, row) in enumerate(rows):
            record = S.build_row_record(family, row)
            commit(_commit(record["available_at"]), _observation_attempt(family, record, f"d{k}-{n}"), record)
    # perp volume every hour, and one VIX publication observation
    for h in range(46):
        stamp = CHAIN_DAY_START + h * _HOUR
        record = S.build_row_record(C.FAMILY_PERP_VOLUME, PerpVolume(
            observation_time=stamp, **_PERP_ID, volume=Decimal("10"), volume_unit="BTC", notional_usd=Decimal("650000"),
            source="fixture", available_at=stamp + _HOUR, ingested_at=stamp + _HOUR))
        commit(_commit(record["available_at"]), _observation_attempt(C.FAMILY_PERP_VOLUME, record, f"p{h}"), record)
    vix = S.build_row_record(C.FAMILY_GENERIC, GenericSeriesObservation(
        series_id="VIX", series_type="macro", observation_time=CHAIN_DAY_START, value=Decimal("20"), unit="x", provider="macro",
        source="fixture", revision="initial", available_at=CHAIN_DAY_START + _HOUR, ingested_at=CHAIN_DAY_START + _HOUR))
    commit(_commit(vix["available_at"]), _observation_attempt(C.FAMILY_GENERIC, vix, "vix"), vix)
    # ETF flows of two funds on three sessions
    for fund in ("AAA", "CCC"):
        for day in (date(2026, 4, 6), date(2026, 4, 7), date(2026, 4, 8)):
            available = datetime.combine(day, datetime.min.time(), UTC) + 22 * _HOUR
            record = E.build_flow_record(EtfFlow(fund=fund, observation_date=day, flow_usd=Decimal("2"), aum_usd=Decimal("500"),
                                                 provider="prov", source="fixture", revision="initial", available_at=available,
                                                 ingested_at=available))
            commit(_commit(record["available_at"]), _observation_attempt(C.FAMILY_ETF, record, f"{fund}-{day}"), record)
    # CVD and the liquidation census: the collector's transport failures, one per hour and family
    for family in (C.FAMILY_CVD, C.FAMILY_LIQUIDATIONS):
        identities = C.plan_identities(plan, family)
        for index in range(48):
            stamp = CHAIN_DAY_START + index * _HOUR
            keys = [C.key_id(family, identity, stamp) for identity in identities]
            attempt = C.build_attempt(attempt_id=f"{family}-failure-{index}", family=family, kind=C.ATTEMPT_FAILURE,
                                      covered_key_ids=keys, stage="TRANSPORT", reason="SYNTHETIC_TIMEOUT")
            commit(max(stamp + _HOUR + _DELAY, CHAIN_GENESIS), attempt)
    # market cap: the provider's adverse answer for each required date
    (identity,) = C.plan_identities(plan, C.FAMILY_MARKET_CAP)
    for day in range(3):
        decision = CHAIN_GENESIS + day * _DAY
        required = _v1.required_market_cap_observation_time(decision)
        attempt = C.build_attempt(attempt_id=f"market-cap-adverse-{day}", family=C.FAMILY_MARKET_CAP, kind=C.ATTEMPT_ADVERSE,
                                  covered_key_ids=[C.key_id(C.FAMILY_MARKET_CAP, identity, required)], reason="SYNTHETIC_PROVIDER_ERROR")
        commit(decision, attempt)
    return records, groups


def _chain_receipts(plan: Mapping[str, Any], groups: Mapping[datetime, Sequence[Mapping[str, Any]]]) -> list[dict[str, Any]]:
    """The fixture's hourly receipts from the genesis to the head, each committing its cutoff's attempts."""

    head = L.ledger_head([L.genesis_release()[2]])
    receipts, previous, cutoff = [], None, CHAIN_GENESIS
    while cutoff <= CHAIN_HEAD:
        receipt = C.build_receipt(epoch_id=L.GENESIS_EPOCH, capture_plan_sha256=plan[DIGEST_FIELD], sequence=len(receipts), cutoff=cutoff,
                                  previous_receipt_sha256=previous, attempt_sha256s=[a[DIGEST_FIELD] for a in groups.get(cutoff, ())],
                                  ledger_head_sha256=head)
        receipts.append(receipt)
        previous = receipt[DIGEST_FIELD]
        cutoff += _HOUR
    if not set(groups) <= {CHAIN_GENESIS + k * _HOUR for k in range(len(receipts))}:
        raise AcceptanceRefused("an attempt group falls outside the tier-1 chain")
    return receipts


def _verified_chain(plan: Mapping[str, Any], receipts: Sequence[Mapping[str, Any]]) -> C.VerifiedReceiptChain:
    """R3-1 (XR1-2): the receipts verified against the frozen authorized head, never against their own."""

    return C.verify_receipt_chain(list(receipts), authorized_head_sha256=CHAIN_AUTHORIZED_HEAD_SHA256, epoch_id=L.GENESIS_EPOCH,
                                  capture_plan_sha256=plan[DIGEST_FIELD], genesis_cutoff=CHAIN_GENESIS)


# ---------------------------------------------------------------------------
# Tier 1's persisted history (Q65): the captured records, in a lossless persisted form
# ---------------------------------------------------------------------------

HISTORY_VERSION = "PROSPECTIVE_R1_PERSISTED_HISTORY_V1"
CAPTURED_FIELDS = ("attempts", "authorized_head_sha256", "native_records", "plan", "receipts", "roster")
_NATIVE_JSON_TYPES = {"str": str, "bool": bool, "int": int}


@D.pinned
def persisted_native(record: Mapping[str, Any]) -> list[list[Any]]:
    """A native record's lossless persisted form: each field in its record's own order, as
    ``[name, type, canonical text]``. A string, Boolean or integer stands as itself; a Decimal, a UTC
    timestamp and a date as their canonical text; ``None`` as null."""

    fields: list[list[Any]] = []
    for name, value in record.items():
        kind = type(value)
        if value is None:
            fields.append([name, "null", None])
        elif kind in (str, bool, int):
            fields.append([name, kind.__name__, value])
        elif kind is Decimal and value.is_finite():
            fields.append([name, "decimal", str(value)])
        elif kind is datetime:
            try:
                fields.append([name, "datetime", C._iso(value)])
            except C.CaptureRefused as exc:
                raise AcceptanceRefused(f"a native record's {name} is not a UTC timestamp") from exc
        elif kind is date:
            fields.append([name, "date", value.isoformat()])
        else:
            raise AcceptanceRefused(f"a native record's {name} has no persisted form: {kind.__name__}")
    return fields


@D.pinned
def native_from_persisted(fields: Any) -> dict[str, Any]:
    """The native record a persisted form gives. Each field's type and text must be its own canonical
    form, so the record persists to exactly the form presented."""

    if type(fields) is not list:
        raise AcceptanceRefused("a persisted native record is a list of fields")
    record: dict[str, Any] = {}
    for item in fields:
        # XR1-R1-3: the name and the type tag are strings before either is looked up
        if type(item) is not list or len(item) != 3 or type(item[0]) is not str or type(item[1]) is not str or item[0] in record:
            raise AcceptanceRefused("a persisted native field is one named [name, type, text] triple")
        name, kind, text = item
        try:
            if kind == "null" and text is None:
                value = None
            elif kind in _NATIVE_JSON_TYPES and type(text) is _NATIVE_JSON_TYPES[kind]:
                value = text
            elif kind == "decimal" and type(text) is str:
                value = Decimal(text)
            elif kind == "datetime" and type(text) is str:
                value = C._parse(text)
            elif kind == "date" and type(text) is str:
                value = date.fromisoformat(text)
            else:
                raise AcceptanceRefused(f"the persisted native field {name} has no type {kind!r} holding {type(text).__name__}")
        except (ArithmeticError, ValueError) as exc:
            if isinstance(exc, AcceptanceRefused):
                raise
            raise AcceptanceRefused(f"the persisted native field {name} is not a {kind}: {exc}") from exc
        record[name] = value
    if persisted_native(record) != fields:
        raise AcceptanceRefused("a persisted native record is not in its own canonical form")
    return record


_SQL_NATIVE_FAMILIES = (C.FAMILY_BASIS, C.FAMILY_FUNDING, C.FAMILY_GENERIC, C.FAMILY_OPEN_INTEREST, C.FAMILY_PERP_VOLUME)


def _owner_rebuild(record: Mapping[str, Any]) -> dict[str, Any]:
    """The native record its family's owner builds from the record's own row: the OHLCV hour from its
    bar, an ETF flow from its row, a derivatives or generic-series row from its certified table row."""

    schema = record.get("schema_version")
    family = C.NATIVE_SCHEMA_FAMILIES.get(schema)
    try:
        if schema == C.OHLCV_HOUR_SCHEMA_VERSION:
            return B.build_ohlcv_hour(B.ohlcv_bar_from_record(record))
        if schema == C.ETF_FLOW_SCHEMA_VERSION:
            return E.build_flow_record(EtfFlow(**{name: record[name] for name in EtfFlow.__dataclass_fields__}))
        if family in _SQL_NATIVE_FAMILIES:
            return S.build_row_record(family, S.row_from_record(family, record))
    except (C.CaptureRefused, KeyError, TypeError, ValueError, AttributeError) as exc:
        raise AcceptanceRefused(f"a persisted {schema} record is not its owner's own record: {type(exc).__name__}: {exc}") from exc
    raise AcceptanceRefused(f"tier 1 captures no native records of the schema {schema!r}")


def _captured(plan: Mapping[str, Any], receipts: Sequence[Mapping[str, Any]], attempts: Sequence[Mapping[str, Any]],
              records: Sequence[Mapping[str, Any]], roster: Mapping[str, Any]) -> dict[str, Any]:
    """The captured history's canonical form: the receipts in their sequence, the attempts and the
    native records each in digest order, so the form never depends on the order they were captured in,
    and the ETF roster the source reads its funds from (XR1-R1-1)."""

    return json.loads(M.canonical_json({
        "attempts": [dict(item) for item in sorted(attempts, key=lambda item: item[DIGEST_FIELD])],
        "authorized_head_sha256": CHAIN_AUTHORIZED_HEAD_SHA256,
        "native_records": [persisted_native(item) for item in sorted(records, key=lambda item: item["record_sha256"])],
        "plan": dict(plan),
        "receipts": [dict(item) for item in receipts],
        "roster": dict(roster),
    }))


def _chain_roster() -> dict[str, Any]:
    """The fixture's synthetic ETF roster, its owner's own record: each fund of ``CHAIN_FUNDS`` with
    the fixture's citation."""

    return E.build_roster("synthetic-acceptance-roster",
                          [{"citations": [dict(_CITATION)], "end_session": end, "first_session": first, "fund": fund}
                           for fund, first, end in CHAIN_FUNDS])


@D.pinned
def chain_captured() -> dict[str, Any]:
    """Tier 1's captured history as the fixture captures it, in its canonical persisted form: the plan,
    the hourly receipts, the attempts, the native records and the synthetic ETF roster."""

    plan = _chain_plan()
    records, groups = _chain_captures(plan)
    attempts = [attempt for group in groups.values() for attempt in group]
    return _captured(plan, _chain_receipts(plan, groups), attempts, list(records.values()), _chain_roster())


def _chain_source(plan: Mapping[str, Any], chain: C.VerifiedReceiptChain, attempts: Mapping[str, Mapping[str, Any]],
                  records: Mapping[str, Mapping[str, Any]], roster: Mapping[str, Any]) -> X.ChainInputSource:
    """Tier 1's chain-bound source over verified history: the fixed stores derived at their origins,
    the ETF decisions over the history's own roster (XR1-R1-1)."""

    resolver = _source_integrity.PersistedEvidenceResolver(records=dict(records))
    kwargs = dict(plan=dict(plan), chain=chain, attempts=dict(attempts), resolver=resolver)
    starts = [CHAIN_DAY_START - _DAY + k * _DAY for k in range(3)]
    daily = [R.derive_reference_sessions(IDENTITIES, timeframe="1d", session_start=start, **kwargs) for start in starts]
    sessions = {tf: R.fix_reference_sessions(daily if tf == "1d" else [], IDENTITIES, timeframe=tf, **kwargs) for tf in B.SESSION_TIMEFRAMES}
    liquidation = Q.fix_liquidation_days([Q.derive_liquidation_day(day=start.date(), **kwargs) for start in starts], **kwargs)
    roster = dict(roster)
    calendar = K.genesis_calendar()
    decisions = [CHAIN_GENESIS + k * _DAY for k in range((CHAIN_HEAD - CHAIN_GENESIS).days)]
    fixed = E.fix_etf_decisions([E.derive_etf_decision(decision_time=t, roster=roster, calendar=calendar, **kwargs) for t in decisions],
                                roster=roster, calendar=calendar, **kwargs)
    return X.ChainInputSource(IDENTITIES, sessions=sessions, liquidation_days=liquidation, etf=E.etf_inputs(roster=roster, fixed=fixed),
                              calendar=calendar, **kwargs)


def _chain_from_history(captured: Any) -> tuple[X.ChainInputSource, dict[str, Any]]:
    """Tier 1's source built from a persisted history alone (Q65), and that history in its canonical
    form, rebuilt from what was verified:
    - the receipts verify against the frozen authorized head, binding the plan, every attempt and,
      through the attempts, every native record (XR1-2);
    - the attempts reproduce their digests and are exactly the ones the receipts admit;
    - the native records are exactly the ones the attempts name, each reproducing its digest and each
      exactly its family owner's own record, every field of its owner's type, since a digest alone
      does not tell a Decimal from its text;
    - the attempts and the native records are each listed once, in digest order;
    - the ETF roster is exactly its owner's own record, the source reading its funds from it
      (XR1-R1-1).

    A history malformed in its structure refuses as a typed refusal, as every other presented record
    does (XR1-R1-3)."""

    try:
        plan, chain, attempts, records, roster = _verified_history(captured)
    except (AttributeError, IndexError, KeyError, TypeError) as exc:
        raise AcceptanceRefused(f"a persisted chain history is malformed: {type(exc).__name__}: {exc}") from exc
    canonical = _captured(plan, chain.receipts, list(attempts.values()), list(records.values()), roster)
    return _chain_source(plan, chain, attempts, records, roster), canonical


def _verified_history(captured: Any) -> tuple[dict[str, Any], C.VerifiedReceiptChain, dict[str, dict[str, Any]],
                                              dict[str, dict[str, Any]], dict[str, Any]]:
    """The checks of ``_chain_from_history``, on the history as presented."""

    if type(captured) is not dict or sorted(captured) != sorted(CAPTURED_FIELDS):
        raise AcceptanceRefused(f"a persisted chain history holds exactly {list(CAPTURED_FIELDS)}")
    if captured["authorized_head_sha256"] != CHAIN_AUTHORIZED_HEAD_SHA256:
        raise AcceptanceRefused("a persisted chain history names another authorized head")
    if any(type(captured[name]) is not list for name in ("attempts", "native_records", "receipts")):
        raise AcceptanceRefused("a persisted chain history's receipts, attempts and native records are lists")
    try:
        plan = C.validate_capture_plan(json.loads(json.dumps(captured["plan"])))
        chain = _verified_chain(plan, captured["receipts"])
        attempts: dict[str, dict[str, Any]] = {}
        for item in captured["attempts"]:
            attempt = C._check_sealed(item, C.ATTEMPT_VERSION, "a persisted attempt")
            if attempts and attempt[DIGEST_FIELD] <= list(attempts)[-1]:
                raise AcceptanceRefused("the persisted attempts are not listed once each, in digest order")
            attempts[attempt[DIGEST_FIELD]] = attempt
        if sorted(attempts) != sorted(chain.admitted_attempts(CHAIN_HEAD)):
            raise AcceptanceRefused("the persisted attempts are not exactly the ones the receipts admit")
    except C.CaptureRefused as exc:
        raise AcceptanceRefused(f"the persisted chain history does not verify: {exc}") from exc
    records: dict[str, dict[str, Any]] = {}
    for fields in captured["native_records"]:
        record = native_from_persisted(fields)
        sha = record.get("record_sha256")
        body = {key: value for key, value in record.items() if key != "record_sha256"}
        if type(sha) is not str or _source_integrity.digest(body) != sha:
            raise AcceptanceRefused("a persisted native record does not reproduce its digest")
        rebuilt = _owner_rebuild(record)
        if list(rebuilt) != list(record) or any(type(rebuilt[name]) is not type(value) or rebuilt[name] != value
                                                for name, value in record.items()):
            raise AcceptanceRefused(f"a persisted {record.get('schema_version')} record is not its owner's own record, "
                                    "field for field and type for type")
        if records and sha <= list(records)[-1]:
            raise AcceptanceRefused("the persisted native records are not listed once each, in digest order")
        records[sha] = record
    named = {attempt["native_record_sha256"] for attempt in attempts.values() if attempt["native_record_sha256"] is not None}
    if set(records) != named:
        raise AcceptanceRefused("the persisted native records are not exactly the ones the attempts name")
    try:
        roster = E.validate_roster(json.loads(json.dumps(captured["roster"])))
        own = json.loads(M.canonical_json(E.build_roster(roster["roster_id"], roster["funds"])))
    except C.CaptureRefused as exc:
        raise AcceptanceRefused(f"the persisted ETF roster is not its owner's own record: {exc}") from exc
    if X.first_difference(own, captured["roster"]) is not None:  # exactly, every JSON type included
        raise AcceptanceRefused("the persisted ETF roster is not its owner's own record")
    return plan, chain, attempts, records, own


@D.pinned
def chain_source_from_history(captured: Any) -> X.ChainInputSource:
    """Tier 1's chain-bound source, built from a persisted history alone (Q65)."""

    return _chain_from_history(captured)[0]


@D.pinned
def chain_source() -> X.ChainInputSource:
    """Tier 1's chain-bound source, built from the fixture's history in its persisted form."""

    return chain_source_from_history(chain_captured())


# ---------------------------------------------------------------------------
# The graph, its replay and the closure matrix
# ---------------------------------------------------------------------------

_TIER_BOUNDS = {TIER_CHAIN: (CHAIN_GENESIS, CHAIN_HEAD), TIER_EVALUABLE: (EVALUABLE_GENESIS, EVALUABLE_LAST)}


def _tier_source(tier: str) -> Any:
    if tier == TIER_CHAIN:
        return chain_source()
    if tier == TIER_EVALUABLE:
        return EvaluableSource(EvaluableMarket())
    raise AcceptanceRefused(f"unknown tier {tier!r}")


def _run_tier(tier: str, source: Any) -> tuple[dict[str, X.TrackChronology], dict[str, Any], list[dict[str, Any]] | None]:
    """Both tracks recomputed on the tier's source, the metric evidence, and, on the chain path,
    each daily decision's stage-4 evidence, the generic series' selection included (S5A-8)."""

    genesis, last = _TIER_BOUNDS[tier]
    config = load_strategy_config()
    chronologies = {
        role: X.run_track_chronology(role=role, genesis_cutoff=genesis, last_decision=last, inputs=source, config=config)
        for role in (CONTROL, CANDIDATE)
    }
    evidence = T.build_metric_evidence(control=chronologies[CONTROL], candidate=chronologies[CANDIDATE], stop_source=source,
                                       synthetic=True)
    chain = None
    if tier == TIER_CHAIN:
        decisions = [C._parse(entry["decision_time"]) for entry in chronologies[CONTROL].entries if entry["daily"] is not None]
        chain = [source.stage4_record(decision) for decision in decisions]
    return chronologies, evidence, chain


def _tier_record(tier: str, chronologies: Mapping[str, X.TrackChronology], evidence: Mapping[str, Any],
                 chain: Sequence[Mapping[str, Any]] | None) -> dict[str, Any]:
    genesis, last = _TIER_BOUNDS[tier]
    record = {
        "chronologies": {role: chronologies[role].as_record() for role in (CONTROL, CANDIDATE)},
        "genesis_cutoff": genesis,
        "last_decision": last,
        "metric_evidence": dict(evidence),
    }
    if tier == TIER_CHAIN:
        record["chain_evidence"] = {"stage4_records": [dict(item) for item in chain or ()]}
    return json.loads(M.canonical_json(record))


def _graph(tiers: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    return M.sealed({"acceptance_contract_sha256": acceptance_contract()[DIGEST_FIELD], "schema_version": ACCEPTANCE_VERSION,
                     "tiers": {tier: dict(tiers[tier]) for tier in TIERS}})


# ---------------------------------------------------------------------------
# The persisted records (Q65, Q66): children beside the graph, in its canonical compact form
# ---------------------------------------------------------------------------

CHAIN_HISTORY = "acceptance_history_chain_path"
EVALUABLE_HISTORIES = {CONTROL: "acceptance_history_evaluable_control", CANDIDATE: "acceptance_history_evaluable_candidate"}
SIZING_INPUTS = "acceptance_history_evaluable_sizing_inputs"
HISTORY_CHILDREN = tuple(sorted([CHAIN_HISTORY, SIZING_INPUTS, *EVALUABLE_HISTORIES.values()]))
PERSISTED_CHAIN_SOURCE = "PERSISTED_CHAIN_HISTORY"
CLOSED_FORM_SOURCE = "CLOSED_FORM_MARKET"


def _persisted_chronology(chronology: X.TrackChronology) -> dict[str, Any]:
    """One track's chronology whole: its record, the frozen flat state it holds before its genesis (the
    state in force at its first slot, XR1-R1-1), every entry and each daily decision's pre-slot state."""

    return {"chronology": chronology.as_record(), "entries": list(chronology.entries), "genesis_state": X.flat_genesis_state(),
            "pre_slot_states": chronology.pre_slot_states}


def _daily_decisions(chronology: X.TrackChronology) -> list[datetime]:
    return [datetime.fromisoformat(entry["decision_time"]) for entry in chronology.entries if entry["daily"] is not None]


def _served_inputs(source: Any, chronologies: Mapping[str, X.TrackChronology], decisions: Sequence[datetime]) -> dict[str, Any]:
    """The input records the source served each track at each of these decisions it decided, and the
    one shared record of each decision."""

    track, shared = [], []
    for decision in decisions:
        records = {}
        for role in (CONTROL, CANDIDATE):
            entry = next(item for item in chronologies[role].entries if item["decision_time"] == decision.isoformat())
            if entry["decision"] is None:
                continue
            inputs, common = source.daily_inputs(decision, role)
            track.append({"decision_time": decision, "record": inputs.as_record(), "role": role})
            records[role] = common.as_record()
        if len({record[DIGEST_FIELD] for record in records.values()}) > 1:
            raise AcceptanceRefused(f"the tracks were served different shared inputs at {decision.isoformat()}")
        if records:
            shared.append({"decision_time": decision, "record": next(iter(records.values()))})
    return {"shared": shared, "track": track}


def _chain_derived(source: X.ChainInputSource, chronologies: Mapping[str, X.TrackChronology]) -> dict[str, Any]:
    """What tier 1's captured history gives at its daily decisions: every family's census, the ETF
    decision records (each decision's own and the fixed ones), any ETF audit census, the fixed
    liquidation days the inputs read and each day's own census (XR1-R1-1), and the inputs."""

    decisions = _daily_decisions(chronologies[CONTROL])
    censuses = [{"census": _family_census(source, family, decision).as_record(), "decision_time": decision, "family": family}
                for decision in decisions for family in C.FAMILIES]
    etf: dict[str, dict[str, Any]] = {}
    audits = []
    for decision in decisions:
        current = source._stage4_families(decision)["current_etf"]
        if current is not None:
            etf.setdefault(current[DIGEST_FIELD], dict(current))
        if source._etf is None:
            audits.append({"census": E.audit_etf(decision_time=decision, **source._evidence_kwargs()).as_record(),
                           "decision_time": decision})
    if source._etf is not None:
        for record in source._etf.fixed.records:
            etf.setdefault(record[DIGEST_FIELD], dict(record))
    days = [dict(record) for record in source._liquidation_days.records]
    day_censuses = []
    for record in days:  # each fixed day's own census, of its 24 hours at its origin, by its owner's rerun
        day = date.fromisoformat(record["date"])
        census = Q.liquidation_census(cutoff=Q.day_origin(day), first_hour=datetime(day.year, day.month, day.day, tzinfo=UTC),
                                      hour_count=24, **source._evidence_kwargs()).as_record()
        if census[DIGEST_FIELD] != record["census_sha256"]:
            raise AcceptanceRefused(f"the fixed liquidation day {record['date']}'s census is not its owner's rerun")
        day_censuses.append({"census": census, "date": record["date"]})
    return {"censuses": censuses, "etf_audits": audits, "etf_decisions": [etf[key] for key in sorted(etf)],
            "inputs": _served_inputs(source, chronologies, decisions), "liquidation_day_censuses": day_censuses,
            "liquidation_days": days}


def _sizing_inputs(source: Any, chronologies: Mapping[str, X.TrackChronology], evidence: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Q66: the input records each paired sizing opportunity binds."""

    decisions = [datetime.fromisoformat(slot["decision_time"]) for slot in evidence["daily_slots"]
                 if slot["metrics"][_v1.RISK_SIZE_METRIC]["in_denominator"] is True]
    served = _served_inputs(source, chronologies, decisions)
    return [{"decision_time": decision,
             "shared_inputs": next(item["record"] for item in served["shared"] if item["decision_time"] == decision),
             "track_inputs": {item["role"]: item["record"] for item in served["track"] if item["decision_time"] == decision}}
            for decision in decisions]


def _histories(tier: str, source: Any, chronologies: Mapping[str, X.TrackChronology], evidence: Mapping[str, Any],
               captured: Mapping[str, Any] | None) -> dict[str, dict[str, Any]]:
    """The tier's persisted records, each a sealed child in canonical JSON (Q65, Q66)."""

    if tier == TIER_CHAIN:
        records = {CHAIN_HISTORY: {
            "captured": dict(captured or {}),
            "chronologies": {role: _persisted_chronology(chronologies[role]) for role in (CONTROL, CANDIDATE)},
            "derived": _chain_derived(source, chronologies),
            "schema_version": HISTORY_VERSION,
            "tier": tier,
        }}
    else:
        records = {EVALUABLE_HISTORIES[role]: {**_persisted_chronology(chronologies[role]), "role": role, "schema_version": HISTORY_VERSION,
                                               "tier": tier} for role in (CONTROL, CANDIDATE)}
        records[SIZING_INPUTS] = {"opportunities": _sizing_inputs(source, chronologies, evidence), "schema_version": HISTORY_VERSION,
                                  "tier": tier}
    return {name: json.loads(M.canonical_json(M.sealed(record))) for name, record in records.items()}


# XR1-R1-1: every field of a tier's graph record and persisted records that holds a digest, by what the
# digest names. A record must be held inside the tier's persisted records (or its graph record); a
# child is one the parent binds; a bound value is its owner's; an identifier names no record. Q66's
# rerun applies to tier 2's two input fields alone. A field holding a digest outside the table refuses.
REFERENCE_RECORD, REFERENCE_CHILD, REFERENCE_BOUND, REFERENCE_IDENTIFIER, REFERENCE_RERUN = (
    "record", "child", "bound", "identifier", "rerun")
RECORD_REFERENCES = frozenset({
    "attempt_sha256s", "attempts_by_key", "authorized_head_sha256", "candidate_entry_sha256", "capture_plan_sha256",
    "census_sha256", "control_entry_sha256", "control_state_sha256", "current_day_sha256", "current_etf_sha256", "entry_sha256",
    "fixed_etf_sha256s", "head_sha256", "inputs_sha256", "native_record_sha256", "out_of_scope_attempts", "plan_sha256",
    "pre_slot_state_sha256", "previous_entry_sha256", "previous_receipt_sha256", "receipt_sha256", "roster_sha256",
    "selected_native_sha256s", "shared_inputs_sha256", "state_sha256", "track_inputs_sha256",
})
IDENTIFIER_FIELDS = frozenset({"active_stop_identity", "covered_key_ids", "daily_slot_id", "event_id", "scope_keys", "slot_id"})
RERUN_FIELDS = frozenset({"shared_inputs_sha256", "track_inputs_sha256"})  # Q66, tier 2 only
_HEX_DIGEST = re.compile(r"[0-9a-f]{64}")


def _bound_references() -> dict[str, tuple[str, frozenset[str]]]:
    """The fields naming a bound child or a bound owner's value, each with the values it may hold."""

    _, _, entry = L.genesis_release()
    return {
        "acceptance_contract_sha256": (REFERENCE_CHILD, frozenset({acceptance_contract()[DIGEST_FIELD]})),
        "definition_sha256": (REFERENCE_BOUND, frozenset({L.GENESIS_DEFINITION_SHA256})),
        "identity_sha256": (REFERENCE_BOUND, frozenset(identity.identity_sha256 for identity in IDENTITIES)),
        "layer_contract_sha256": (REFERENCE_CHILD, frozenset({T.metric_layer_contract()[DIGEST_FIELD]})),
        "ledger_entry_sha256": (REFERENCE_BOUND, frozenset({entry[L.DIGEST_FIELD]})),
        "ledger_head_sha256": (REFERENCE_BOUND, frozenset({L.ledger_head([entry])})),
        # a roster citation's retrieved document, outside the corpus: the fixture's own citation
        "retrieved_sha256": (REFERENCE_BOUND, frozenset({_CITATION["retrieved_sha256"]})),
        "strategy_config_sha256": (REFERENCE_BOUND, frozenset({M.digest(load_strategy_config())})),
        "v1_metric_contracts_sha256": (REFERENCE_BOUND, frozenset({_v1.metric_evidence_contracts()["definition_sha256"]})),
    }


def _is_digest(value: Any) -> bool:
    return type(value) is str and _HEX_DIGEST.fullmatch(value) is not None


def _decoded(node: Any) -> Any:
    """A tier 1 history with its native records decoded, so their fields are walked as a record's."""

    if type(node) is dict and "captured" in node:
        captured = {**node["captured"], "native_records": [native_from_persisted(fields) for fields in node["captured"]["native_records"]]}
        return {**node, "captured": captured}
    return node


def _held(node: Any, held: set[str]) -> set[str]:
    """Every record's own digest, at any depth."""

    if type(node) is dict:
        if _is_digest(node.get(DIGEST_FIELD)):
            held.add(node[DIGEST_FIELD])
        for value in node.values():
            _held(value, held)
    elif type(node) is list:
        for value in node:
            _held(value, held)
    return held


def _references(node: Any, field: str | None = None) -> Any:
    """Every ``(field, digest)`` a record names, at any depth, each digest under its nearest field, a
    record's own digest aside. A mapping keyed by identifiers names its values by its own field."""

    if type(node) is dict:
        for key, value in node.items():
            if key != DIGEST_FIELD:
                yield from _references(value, field if _is_digest(key) else key)
    elif type(node) is list:
        for value in node:
            yield from _references(value, field)
    elif _is_digest(node):
        yield field, node


def _reference_census(tier: str, tier_record: Mapping[str, Any], histories: Mapping[str, Mapping[str, Any]]) -> dict[str, int]:
    """XR1-R1-1: every digest the tier's graph record and persisted records name, classified and
    resolved: each record held inside them, each child and bound value its owner's, and on tier 2 the
    input digests outside its sizing opportunities counted as resolved by the rerun (Q66)."""

    walked = [tier_record, *(_decoded(histories[name]) for name in sorted(histories))]
    held: set[str] = set()
    for node in walked:
        _held(node, held)
    bound = _bound_references()
    counts = dict.fromkeys((REFERENCE_BOUND, REFERENCE_CHILD, REFERENCE_IDENTIFIER, REFERENCE_RECORD, REFERENCE_RERUN), 0)
    for node in walked:
        for field, digest in _references(node):
            if field in IDENTIFIER_FIELDS:
                counts[REFERENCE_IDENTIFIER] += 1
            elif field in bound:
                kind, values = bound[field]
                if digest not in values:
                    raise AcceptanceRefused(f"the {tier} {field} {digest} is not its bound owner's value")
                counts[kind] += 1
            elif field in RECORD_REFERENCES:
                if digest in held:
                    counts[REFERENCE_RECORD] += 1
                elif tier == TIER_EVALUABLE and field in RERUN_FIELDS:
                    counts[REFERENCE_RERUN] += 1
                else:
                    raise AcceptanceRefused(f"the {tier} {field} {digest} does not resolve inside the persisted records")
            else:
                raise AcceptanceRefused(f"the {tier} field {field} holds a digest the reference table does not classify")
    return counts


def _resolution_witness(tier: str, tier_record: Mapping[str, Any], histories: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """Q65: every record the tier's graph and persisted entries name by digest resolves inside the
    persisted children, except tier 2's inputs outside its sizing opportunities, which resolve only by
    rerunning its closed-form market (Q66). The named relationships are checked as relationships (a
    predecessor is the entry before, a head the last entry), and every digest of every field is
    classified and resolved by the reference census (XR1-R1-1)."""

    if tier == TIER_CHAIN:
        history = histories[CHAIN_HISTORY]
        chronologies = history["chronologies"]
        derived = history["derived"]
        inputs = {item["record"][DIGEST_FIELD] for item in derived["inputs"]["track"] + derived["inputs"]["shared"]}
        sizing: set[str] = set()
    else:
        chronologies = {role: histories[EVALUABLE_HISTORIES[role]] for role in (CONTROL, CANDIDATE)}
        opportunities = histories[SIZING_INPUTS]["opportunities"]
        inputs = set()
        sizing = {record[DIGEST_FIELD] for item in opportunities for record in (item["shared_inputs"], *item["track_inputs"].values())}
    resolved, by_rerun = 0, 0

    def resolve(digest: str | None, among: set[str], what: str) -> None:
        nonlocal resolved
        if digest not in among:
            raise AcceptanceRefused(f"the {tier} {what} {digest} does not resolve inside the persisted records")
        resolved += 1

    entries, states = {}, {}
    for role in (CONTROL, CANDIDATE):
        held = chronologies[role]
        digests = [entry[DIGEST_FIELD] for entry in held["entries"]]
        entries[role] = set(digests)
        states[role] = {entry["state"][DIGEST_FIELD] for entry in held["entries"]}
        pre_slots = {record[DIGEST_FIELD] for record in held["pre_slot_states"].values()}
        resolve(tier_record["chronologies"][role]["head_sha256"], {digests[-1]}, f"{role} chronology head")
        if held["chronology"] != tier_record["chronologies"][role]:
            raise AcceptanceRefused(f"the persisted {tier} {role} chronology is not the graph's")
        for previous, entry in zip([None, *digests], held["entries"]):
            resolve(entry["previous_entry_sha256"], {previous}, f"{role} entry's predecessor")
            decision = entry["decision"]
            if decision is None:
                continue
            resolve(decision["pre_slot_state_sha256"], pre_slots, f"{role} pre-slot state")
            for field in ("track_inputs_sha256", "shared_inputs_sha256"):
                if decision[field] in inputs or decision[field] in sizing:
                    resolved += 1
                elif tier == TIER_EVALUABLE:
                    by_rerun += 1
                else:
                    resolve(decision[field], inputs, f"{role} decision's {field}")
    evidence = tier_record["metric_evidence"]
    for slot in evidence["daily_slots"]:
        for role, key in ((CONTROL, "control_entry_sha256"), (CANDIDATE, "candidate_entry_sha256")):
            resolve(slot[key], entries[role], f"{role} daily slot's entry")
            reproduction = slot["trade_action_reproduction"][role]
            if reproduction is None:
                continue
            for view in (reproduction["before"], reproduction["after"]):
                if view is not None:
                    resolve(view["state_sha256"], states[role], f"{role} reproduction state")
            for intent in reproduction["intents"]:
                if intent["entry_sha256"] is not None:
                    resolve(intent["entry_sha256"], entries[role], f"{role} intent's resolving entry")
        if slot["metrics"][_v1.RISK_SIZE_METRIC]["in_denominator"] is True and tier == TIER_EVALUABLE:
            for role, key in ((CONTROL, "control_entry_sha256"), (CANDIDATE, "candidate_entry_sha256")):
                decision = next(entry for entry in chronologies[role]["entries"] if entry[DIGEST_FIELD] == slot[key])["decision"]
                for field in ("track_inputs_sha256", "shared_inputs_sha256"):
                    resolve(decision[field], sizing, f"sizing opportunity's {role} {field}")
    out: dict[str, Any] = {"digests_resolved": resolved,
                           "entries": {role: len(chronologies[role]["entries"]) for role in (CONTROL, CANDIDATE)},
                           "pre_slot_states": {role: len(chronologies[role]["pre_slot_states"]) for role in (CONTROL, CANDIDATE)}}
    if tier == TIER_CHAIN:
        captured = history["captured"]
        named = {item["census"][DIGEST_FIELD] for item in derived["censuses"]}
        etf = {record[DIGEST_FIELD] for record in derived["etf_decisions"]}
        audits = {item["census"][DIGEST_FIELD] for item in derived["etf_audits"]}
        natives = {dict((field[0], field[2]) for field in record)["record_sha256"] for record in captured["native_records"]}
        for record in tier_record["chain_evidence"]["stage4_records"]:
            for selection in record["selections"].values():
                if selection["census_sha256"] is not None:
                    resolve(selection["census_sha256"], named, "stage-4 selection's census")
            if record["current_etf_sha256"] is not None:
                resolve(record["current_etf_sha256"], etf, "stage-4 record's ETF decision")
            for sha in record["fixed_etf_sha256s"]:
                resolve(sha, etf, "stage-4 record's fixed ETF decision")
            if record["etf_audit_census_sha256"] is not None:
                resolve(record["etf_audit_census_sha256"], audits, "stage-4 record's ETF audit")
        for item in derived["censuses"]:
            for sha in item["census"]["selected_native_sha256s"]:
                resolve(sha, natives, "census's selected native record")
        out.update({"attempts": len(captured["attempts"]), "authorized_head_sha256": captured["authorized_head_sha256"],
                    "censuses": len(derived["censuses"]), "digests_resolved": resolved, "etf_decisions": len(derived["etf_decisions"]),
                    "liquidation_days": len(derived["liquidation_days"]), "roster_sha256": captured["roster"][DIGEST_FIELD],
                    "native_records": len(captured["native_records"]), "receipts": len(captured["receipts"]),
                    "shared_inputs": len(derived["inputs"]["shared"]), "source": PERSISTED_CHAIN_SOURCE,
                    "track_inputs": len(derived["inputs"]["track"])})
    else:
        out.update({"digests_resolved": resolved, "input_digests_resolved_by_rerun": by_rerun,
                    "sizing_opportunities": len(histories[SIZING_INPUTS]["opportunities"]), "source": CLOSED_FORM_SOURCE})
    # after the named relationships: every digest of every field, classified and resolved (XR1-R1-1)
    out["references"] = _reference_census(tier, tier_record, histories)
    return out


_BUILD_MINT = object()  # held by build_acceptance alone


@dataclass(frozen=True)
class AcceptanceBuild:
    """The acceptance graph and its persisted records, each as its canonical JSON. Built only by
    ``build_acceptance``."""

    graph_json: str
    histories_json: tuple[tuple[str, str], ...]
    _mint: InitVar[object] = None

    @D.pinned
    def __post_init__(self, _mint: object) -> None:
        if _mint is not _BUILD_MINT:
            raise AcceptanceRefused("an acceptance build comes only from build_acceptance")

    @property
    def graph(self) -> dict[str, Any]:
        return json.loads(self.graph_json)

    @property
    def histories(self) -> dict[str, dict[str, Any]]:
        return {name: json.loads(text) for name, text in self.histories_json}


def _tier_run(tier: str, captured: Any) -> tuple[Any, dict[str, X.TrackChronology], dict[str, Any], dict[str, Any],
                                                 dict[str, dict[str, Any]]]:
    """One tier from its source: tier 1's built from a persisted history alone (Q65), tier 2's from its
    closed-form market. Returns the source, both chronologies, the metric evidence, the graph's tier
    record and the tier's persisted records."""

    if tier == TIER_CHAIN:
        source, canonical = _chain_from_history(captured)
    elif tier == TIER_EVALUABLE:
        source, canonical = EvaluableSource(EvaluableMarket()), None
    else:
        raise AcceptanceRefused(f"unknown tier {tier!r}")
    chronologies, evidence, chain = _run_tier(tier, source)
    record = _tier_record(tier, chronologies, evidence, chain)
    return source, chronologies, evidence, record, _histories(tier, source, chronologies, evidence, canonical)


@D.pinned
def build_acceptance() -> AcceptanceBuild:
    """Both tiers, each with both tracks' chronologies and the metric evidence, tier 1's chain
    evidence, and the persisted records (Q65, Q66). Tier 1 runs on its history as persisted."""

    tiers, histories = {}, {}
    for tier in TIERS:
        _, _, _, tiers[tier], persisted = _tier_run(tier, chain_captured() if tier == TIER_CHAIN else None)
        histories.update(persisted)
    return AcceptanceBuild(graph_json=M.canonical_json(_graph(tiers)),
                           histories_json=tuple((name, M.canonical_json(histories[name])) for name in HISTORY_CHILDREN),
                           _mint=_BUILD_MINT)


# ---------------------------------------------------------------------------
# The obligation witnesses (Q62, Q63, Q64): each obligation's relationship, checked at replay
# ---------------------------------------------------------------------------
#
# Each witness ties every field its obligation names, by exact identity, to the recomputed or re-read
# source record or to an owner's own rerun. None re-implements an owner's internal logic or R1's
# reviewed census and selection code (each family's scope derivation, a selector's ordering, the
# liquidation rule); the drift binding and those stages' reviews cover them (Q64).

WITNESS_VERSION = "PROSPECTIVE_R1_OBLIGATION_WITNESSES_V1"
_DERIVATIVES_QUERY = "btc_predictor.data.derivatives.latest_derivatives_available_at"
# F2 and DR4: each family's certified selector, which the census's own trace must show deciding at
# every tier-1 decision; the liquidation census selects by R1's own rule, which no owner states
CERTIFIED_SELECTORS: dict[str, tuple[str, ...]] = {
    C.FAMILY_BASIS: (_DERIVATIVES_QUERY,),
    C.FAMILY_CVD: ("btc_predictor.research.prospective_integration_corpus.select_contiguous_cvd_window",),
    C.FAMILY_ETF: ("btc_predictor.features.flow._latest_available_flows_by_fund_date",),
    C.FAMILY_FUNDING: (_DERIVATIVES_QUERY,),
    C.FAMILY_GENERIC: ("btc_predictor.data.generic_series.latest_generic_series_available_at",),
    C.FAMILY_LIQUIDATIONS: (),
    C.FAMILY_MARKET_CAP: ("btc_predictor.research.prospective_integration_corpus.select_market_cap_revisions_for_decision",),
    C.FAMILY_OHLCV: ("btc_predictor.data.ohlcv._source_bar_is_point_in_time_available",
                     "btc_predictor.data.ohlcv._validate_unique_source_hours"),
    C.FAMILY_OPEN_INTEREST: (_DERIVATIVES_QUERY,),
    C.FAMILY_PERP_VOLUME: (_DERIVATIVES_QUERY,),
}
# V2_1 (S5B-R1-1): the composition's owners at a daily decision. The core runs at every decision; each
# conditional group runs whole or not at all, and its absence is explained by the decision itself
_SETUPS = ("BEARISH_DISTRIBUTION", "BULLISH_RESET", "BULL_TREND_CONTINUATION", "CAPITULATION_REVERSAL")
_LONG_SETUPS = ("BULLISH_RESET", "BULL_TREND_CONTINUATION", "CAPITULATION_REVERSAL")
CORE_OWNERS: frozenset[str] = frozenset({
    *(f"{kind}:{setup}" for kind in ("buffer", "invalidation", "reward_risk", "setup", "stop") for setup in _SETUPS),
    "capitulation", "clusters", "crowding", "cvd_spread", "entry_action", "entry_conviction", "etf_flow_20d", "etf_flow_5d",
    "etf_flow_acceleration", "euphoria", "flow_score", "funding_health", "futures_basis_health", "open_interest_growth_health",
    "open_interest_intensity", "orderliness", "positioning_score", "regime_classification", "regime_score", "regime_smoothing",
    "rv_20", "rv_60", "rv_7", "spot_perp_participation", "stress", "volatility_compression", "volatility_percentile",
    "volatility_score",
})
# each group: its owners, and what explains its absence: a decision's own causes, or no selected setup
OWNER_GROUPS: tuple[tuple[str, frozenset[str], str], ...] = (
    ("trend", frozenset({"trend_score"}), "causes:trend"),
    ("structure", frozenset({"level_strength", "structure_selection", *(f"structure:{setup}" for setup in _LONG_SETUPS)}),
     "causes:structure"),
    ("higher_low", frozenset({"higher_low_trigger"}), "causes:structure"),
    ("sizing", frozenset({"exposure", "hard_veto", "initial_tranche", "no_chase", "position_size", "risk_budget"}),
     "selection:none"),
)
# V2_3 (S5B-R1-3): each engine event that changes the lifecycle, and the transition it appends
_TRANSITION_OF = {"ENTRY_EXECUTION": ENTER, "ADD_EXECUTION": ADD, "TRIM_EXECUTION": TRIM, "STOP_EXECUTION": EXIT,
                  "EXIT_EXECUTION": EXIT, "TRAILING_STOP": STOP_MOVE}
_FILLS = frozenset({"ENTRY_EXECUTION", "ADD_EXECUTION", "TRIM_EXECUTION", "STOP_EXECUTION", "EXIT_EXECUTION"})
# S5B-R2-3: the action the engine records on each lifecycle-changing event
_ACTION_OF = {"ENTRY_EXECUTION": ARM_ENTRY_ACTION, "ADD_EXECUTION": ADD_ACTION, "TRIM_EXECUTION": TRIM_ACTION,
              "STOP_EXECUTION": EXIT_ACTION, "EXIT_EXECUTION": EXIT_ACTION, "TRAILING_STOP": TRAIL_ACTION}
_ELIGIBLE = (C.OUTCOME_ELIGIBLE_USABLE, C.OUTCOME_ELIGIBLE_UNUSABLE)
_REASON_CODE = re.compile(r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b")  # a refusal's own reason code


def _sealed_digest(record: Mapping[str, Any]) -> str:
    return M.digest({key: value for key, value in record.items() if key != DIGEST_FIELD})


def _same(mine: Any, theirs: Any) -> bool:
    """Exact identity of two records as canonical JSON, every field and type included."""

    return X.first_difference(json.loads(M.canonical_json(mine)), json.loads(M.canonical_json(theirs))) is None


def _lifecycle_restores(lifecycle: Mapping[str, Any], what: str) -> None:
    try:
        restored = restore_position_lifecycle(lifecycle)
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise AcceptanceRefused(f"{what}: the lifecycle owner does not restore its lifecycle: {exc}") from exc
    if not _same(restored.as_record(), lifecycle):
        raise AcceptanceRefused(f"{what}: its lifecycle is not the record its transitions replay to")


def _marked(lifecycle: Mapping[str, Any] | None, close: Decimal) -> Decimal:
    """The open position's unrealized P&L at a close, by the owner's own mark, as the engine marks it."""

    if lifecycle is None:
        return Decimal(0)
    quantity, average = Decimal(lifecycle["quantity"]), lifecycle["average_entry_price"]
    if quantity <= 0 or average is None:
        return Decimal(0)
    return Decimal(str(unrealized_pnl(float(Decimal(average)), float(close), float(quantity), side=lifecycle["direction"])))


def _cash_after(cash: Decimal, event: Mapping[str, Any], what: str) -> Decimal:
    """The cash after one engine event, from the event's own recorded economics: a fill charges its
    fee, a trim settles its realized P&L and an exit its gross, and funding charges its cost."""

    kind, status, evidence = event["event_type"], event["status"], event["evidence"]
    if status == EXECUTED and kind in ("ENTRY_EXECUTION", "ADD_EXECUTION"):
        return cash - Decimal(evidence["fee"])
    if status == EXECUTED and kind == "TRIM_EXECUTION":
        fee = Decimal(evidence["fee"])
        return (cash - fee) + (Decimal(evidence["realized_pnl"]) + fee)
    if status == EXECUTED and kind in ("STOP_EXECUTION", "EXIT_EXECUTION"):
        return (cash - Decimal(evidence["fee"])) + Decimal(evidence["gross_pnl"])
    if status == APPLIED and kind == "FUNDING":
        return cash - Decimal(evidence["funding_cost"])
    if status in (EXECUTED, APPLIED) and kind != "TRAILING_STOP":
        raise AcceptanceRefused(f"{what} holds an engine event the witness does not reconcile: {kind} {status}")
    return cash


def _transition_is_event(transition: Mapping[str, Any], event: Mapping[str, Any], what: str) -> None:
    """V2_3 (S5B-R1-3, S5B-R2-3): a new transition is its engine event's own, by exact identity:
    - every kind: the transition's event is the one the event's type appends, accepted, at the
      event's time, and the event carries the engine's own action for its type;
    - a fill: the transition names the execution the event records (its id, the event's source, and
      its feature), at the fill's price and quantity;
    - a trailing stop: the transition names the structure the event's trailing-stop result selected,
      as the trailing-stop owner records it, at that result's stop, the result having advanced."""

    kind, evidence = event["event_type"], event["evidence"]
    if (transition["accepted"] is not True or transition["event"] != _TRANSITION_OF[kind]
            or transition["event_time"] != event["occurred_at"] or event["action"] != _ACTION_OF[kind]):
        raise AcceptanceRefused(f"{what}'s {transition['event']} transition is not the engine's {kind} event")
    if kind in _FILLS:
        if (transition["source_record_id"] != event["source_id"] or evidence["intent"]["execution_id"] != event["source_id"]
                or transition["source_feature_id"] != evidence["feature_id"]):
            raise AcceptanceRefused(f"{what}'s {transition['event']} transition does not name its execution")
        if (Decimal(evidence["average_fill_price"]) != Decimal(transition["price"])
                or Decimal(evidence["filled_quantity"]) != abs(Decimal(transition["quantity_delta"]))):
            raise AcceptanceRefused(f"{what}'s {transition['event']} transition is not its fill's price and quantity")
        return
    if (evidence["advanced"] is not True or transition["source_feature_id"] != TRAILING_STOP_FEATURE_ID
            or transition["source_record_id"] != evidence["structure_id"]
            or Decimal(transition["stop_price"]) != Decimal(evidence["stop_price"])):
        raise AcceptanceRefused(f"{what}'s {transition['event']} transition is not its trailing-stop result's structure and stop")


def _chain_witness(role: str, chronology: X.TrackChronology, entries: Sequence[Mapping[str, Any]],
                   bars: Mapping[str, Any]) -> dict[str, Any]:
    """V2_3: every resulting state proves its predecessor and the transition that produced it.

    - Each entry reproduces its digest and names its predecessor's; each state is sealed.
    - A state without a lifecycle is the frozen flat genesis, and a lifecycle never disappears.
    - Each lifecycle is the owner's own replay of its transitions, which extend the predecessor's or
      begin afresh after a terminal state (Q39); its outer position fields are its own.
    - Each new transition is one engine event's own at that slot, by its type, time and source, and
      a fill's by its price and quantity; each event changing the lifecycle appends one (S5B-R1-3).
    - A slot without its bar carries its predecessor's state whole. At every other slot the NAV is the
      cash and the position marked at the bar's close by the owner's mark, and the cash is the
      predecessor's after the slot's own engine events (S5B-R1-3)."""

    genesis = X.flat_genesis_state()
    previous: str | None = None
    before: Mapping[str, Any] | None = None
    prior_state: Mapping[str, Any] = genesis
    counts = {"absent_bars_carried": 0, "cash_reconciled": 0, "fresh_lifecycles": 0, "lifecycles_restored": 0,
              "lifecycles_started": 0, "links_verified": 0, "navs_marked": 0, "transitions_appended": 0,
              "transitions_identified": 0, "unchanged_lifecycles": 0}
    by_event: dict[str, int] = {}
    for index, entry in enumerate(entries):
        what = f"the {role} slot {index}"
        if entry[DIGEST_FIELD] != _sealed_digest(entry) or entry["previous_entry_sha256"] != previous:
            raise AcceptanceRefused(f"{what} does not reproduce its digest or name its predecessor's")
        state = entry["state"]
        if state[DIGEST_FIELD] != _sealed_digest(state):
            raise AcceptanceRefused(f"{what}'s state is not sealed by its own digest")
        lifecycle = state["lifecycle"]
        new: Sequence[Mapping[str, Any]] = ()
        started = False
        if lifecycle is None:
            if before is not None or not _same(genesis, state):
                raise AcceptanceRefused(f"{what} has no lifecycle but is not the frozen flat genesis")
        else:
            _lifecycle_restores(lifecycle, what)
            counts["lifecycles_restored"] += 1
            if not X.position_fields_match(state):
                raise AcceptanceRefused(f"{what}'s position fields are not its lifecycle's")
            prior = before["transitions"] if before is not None else []
            if before is not None and X.first_difference(prior, lifecycle["transitions"][: len(prior)]) is None:
                new = lifecycle["transitions"][len(prior):]
            elif before is None or before["state"] in TERMINAL_POSITION_STATES:
                # the owner's lifecycle begins: at the track's first callback, or afresh after a
                # close or a missed fill (Q39); its restore above checked it begins pre-position
                counts["lifecycles_started" if before is None else "fresh_lifecycles"] += 1
                started, new = True, lifecycle["transitions"]
            else:
                raise AcceptanceRefused(f"{what}'s transitions do not extend its predecessor's")
        events = entry["events"]
        changing = [event for event in events if event["event_type"] in _TRANSITION_OF and event["status"] in (EXECUTED, APPLIED)]
        if len(changing) != len(new):
            raise AcceptanceRefused(f"{what}'s new transitions are not its own engine events'")
        for transition, event in zip(new, changing, strict=True):  # the engine appends in its event order
            _transition_is_event(transition, event, what)
            counts["transitions_identified"] += 1
        if not new and lifecycle is not None and not started:
            if X.first_difference(before, lifecycle) is not None:
                raise AcceptanceRefused(f"{what}'s lifecycle changed without a transition")
            counts["unchanged_lifecycles"] += 1
        for item in new:
            by_event[item["event"]] = by_event.get(item["event"], 0) + 1
        counts["transitions_appended"] += len(new)
        bar = bars.get(entry["observation_time"])
        if entry["bar"] not in (X.SLOT_BAR_ABSENT, X.SLOT_BAR_PRESENT) or (entry["bar"] == X.SLOT_BAR_PRESENT) != (bar is not None):
            raise AcceptanceRefused(f"{what} is marked {entry['bar']} where the source serves {'a' if bar is not None else 'no'} bar")
        if entry["bar"] == X.SLOT_BAR_ABSENT:
            if events or not _same(prior_state, state):
                raise AcceptanceRefused(f"{what} has no bar but does not carry its predecessor's state")
            counts["absent_bars_carried"] += 1
        else:
            if Decimal(str(state["nav"])) != Decimal(str(state["cash"])) + _marked(lifecycle, bar.close):
                raise AcceptanceRefused(f"{what}'s NAV is not its cash and its position marked at the bar's close")
            counts["navs_marked"] += 1
        cash = Decimal(str(prior_state["cash"]))
        for event in events:
            cash = _cash_after(cash, event, what)
        if cash != Decimal(str(state["cash"])):
            raise AcceptanceRefused(f"{what}'s cash is not its predecessor's after the slot's own engine events")
        counts["cash_reconciled"] += 1
        counts["links_verified"] += 1
        previous, before, prior_state = entry[DIGEST_FIELD], lifecycle, state
    if previous != chronology.head_sha256:
        raise AcceptanceRefused(f"the {role} chain does not end at its head")
    return {**counts, "entries": len(entries), "head_sha256": chronology.head_sha256,
            "transitions_by_event": dict(sorted(by_event.items()))}


def _opening(role: str, entries: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
    """V2_4's root opening: the first slot whose state holds a position, by traversal, and its one
    accepted ENTER from a pre-position state."""

    if entries[0]["previous_entry_sha256"] is not None:
        raise AcceptanceRefused(f"the {role} chain's root names a predecessor")
    for entry in entries:
        if Decimal(str(entry["state"]["open_quantity"])) > 0:
            enters = [item for item in entry["state"]["lifecycle"]["transitions"] if item["event"] == ENTER and item["accepted"] is True]
            if len(enters) != 1 or enters[0]["from_state"] not in PRE_POSITION_STATES:
                raise AcceptanceRefused(f"the {role} track's first position does not open by one ENTER from a pre-position state")
            enter = enters[0]
            return {"event_time": enter["event_time"], "from_state": enter["from_state"], "observation_time": entry["observation_time"],
                    "sequence": enter["sequence"], "slot_id": entry["slot_id"], "to_state": enter["to_state"]}
    return None


def _in_force(entries: Sequence[Mapping[str, Any]]) -> dict[str, Mapping[str, Any]]:
    """Each slot's state at its bar's open, by the hour before (``stop_in_force``'s rule): the
    entry of the previous hour, or the frozen flat genesis before the root."""

    by_hour = {entry["observation_time"]: entry["state"] for entry in entries}
    first, out = entries[0]["observation_time"], {}
    for entry in entries:
        hour = entry["observation_time"]
        previous = (datetime.fromisoformat(hour) - _HOUR).isoformat()
        if hour == first:
            out[hour] = X.flat_genesis_state()
        elif previous in by_hour:
            out[hour] = by_hour[previous]
        else:
            raise AcceptanceRefused(f"the slot at {hour} has no entry an hour before it")
    return out


def _lifecycle_state(state: Mapping[str, Any]) -> str:
    return WATCH if state["lifecycle"] is None else state["lifecycle"]["state"]


def _stop_witness(source: Any, entries: Mapping[str, Sequence[Mapping[str, Any]]], evidence: Mapping[str, Any]) -> dict[str, Any]:
    """V2_4 and F4c. Each stop slot's STOP_ACTIVE_EVALUATION_SLOTS membership is the traversal's:
    the control state in force holds a position, its stop and its installer. An active slot's anchor
    is that state's own stop, direction, installer, track, digest and identity (S5B-R1-5). Each
    classified slot is classified again by V1's classifier on the stop source's own reads of the
    slot, the recorded reads being exactly those (S5B-R2-4), with both tracks' position states in
    force and the first divergence of those traversed states (S5B-R2-4), and must equal the recorded
    classification."""

    in_force = {role: _in_force(entries[role]) for role in (CONTROL, CANDIDATE)}
    opens = {role: [(datetime.fromisoformat(entry["observation_time"]), in_force[role][entry["observation_time"]], None)
                    for entry in entries[role]] for role in (CONTROL, CANDIDATE)}
    # S5B-R2-4: the first divergence of the traversed states, by the metric layer's own rule
    divergences = dict(zip((entry["observation_time"] for entry in entries[CONTROL]),
                           T._first_divergences(opens[CONTROL], opens[CANDIDATE]), strict=True))
    slots = evidence["stop_slots"]
    if [slot["slot_id"] for slot in slots] != [entry["slot_id"] for entry in entries[CONTROL]]:
        raise AcceptanceRefused("the stop slots are exactly the scheduled slots")
    track = X.TRACK_BY_ROLE[CONTROL]
    members, anchors, reruns, classes = 0, 0, 0, {}
    for slot in slots:
        hour = slot["observation_time"]
        state = in_force[CONTROL][hour]
        active = Decimal(str(state["open_quantity"])) > 0 and state["stop_price"] is not None and state["stop_installer"] is not None
        if {tuple(record["universe_path"][1]) for record in slot["metrics"].values()} != {(T.STOP_ACTIVE, active)}:
            raise AcceptanceRefused(f"the stop slot at {hour} is not where the traversal places it")
        members += int(active)
        anchor = slot["anchor"]
        if (anchor is not None) != active:
            raise AcceptanceRefused(f"the stop slot at {hour} is anchored where the traversal finds no active stop, or not where it does")
        if anchor is None:
            continue
        stop, direction, installer = str(Decimal(str(state["stop_price"]))), state["lifecycle"]["direction"], state["stop_installer"]
        own = {"active_stop_identity": T.active_stop_identity(installer, stop, direction, track),
               "control_state_sha256": state[DIGEST_FIELD], "direction": direction, "installer": installer, "stop_price": stop,
               "track": track}
        if not _same(own, {key: anchor[key] for key in own}):
            raise AcceptanceRefused(f"the stop slot at {hour} is anchored to another stop than the traversed state's")
        anchors += 1
        if anchor["classification"] is None:
            continue
        recorded = anchor["classification"]
        if (recorded["control_position_state"], anchor["candidate_position_state"]) != (
                _lifecycle_state(state), _lifecycle_state(in_force[CANDIDATE][hour])):
            raise AcceptanceRefused(f"the stop slot at {hour} was classified with other position states than those in force")
        observation = datetime.fromisoformat(hour)
        inputs = source.stop_inputs(observation)
        if not _same(inputs.as_record(), slot["inputs"]):  # S5B-R2-4: the whole record, not its digest alone
            raise AcceptanceRefused(f"the stop slot at {hour} was classified on other reads than its source's")
        divergence = divergences[hour]
        again = _v1.classify_stop_event(_v1.StopEvaluationSlot(
            observation_time=observation, track=_v1.CONTROL_TRACK, direction=direction, active_stop=Decimal(stop),
            active_stop_identity=own["active_stop_identity"], control_position_state=_lifecycle_state(state),
            candidate_position_state=_lifecycle_state(in_force[CANDIDATE][hour]),
            providers=inputs.providers, prior_providers=inputs.prior_providers,
            first_divergence_decision_time=divergence))
        if not _same(again, recorded):
            raise AcceptanceRefused(f"V1's classifier rerun at {hour} differs from the recorded classification")
        reruns += 1
        classes[recorded["classification"]] = classes.get(recorded["classification"], 0) + 1
    return {
        "anchors_verified": anchors,
        "classifier": _v1.STOP_EVENT_CLASSIFIER_OWNER,
        "classifier_reruns_agreed": reruns,
        "classifier_reruns_by_class": dict(sorted(classes.items())),
        "openings": {role: _opening(role, entries[role]) for role in (CONTROL, CANDIDATE)},
        "stop_active_members": members,
        "stop_active_non_members": len(slots) - members,
        "stop_slots": len(slots),
    }


def _sizing_witness(source: Any, chronologies: Mapping[str, X.TrackChronology], entries: Mapping[str, Sequence[Mapping[str, Any]]],
                    evidence: Mapping[str, Any]) -> dict[str, Any]:
    """F4d: each paired sizing opportunity binds, for each track: its entry at the decision; its
    reference bar, exactly the bar the source serves (S5B-R1-4); its pre-slot state, the record the
    composition read, whose NAV and lifecycle are the track's own state at the decision (S5B-R1-4);
    every input the source serves; and the notional compared. Both tracks share one input set and
    one configuration."""

    by_digest = {role: {entry[DIGEST_FIELD]: entry for entry in entries[role]} for role in (CONTROL, CANDIDATE)}
    pre_slots = {role: chronologies[role].pre_slot_states for role in (CONTROL, CANDIDATE)}
    bound = 0
    for slot in evidence["daily_slots"]:
        record = slot["metrics"][_v1.RISK_SIZE_METRIC]
        if record["in_denominator"] is not True:
            continue
        when = slot["decision_time"]
        decision_time = datetime.fromisoformat(when)
        decisions = {}
        for role, key in ((CONTROL, "control_entry_sha256"), (CANDIDATE, "candidate_entry_sha256")):
            entry = by_digest[role].get(slot[key])
            decision = None if entry is None else entry["decision"]
            if decision is None or entry["decision_time"] != when or decision["role"] != role:
                raise AcceptanceRefused(f"the sizing opportunity at {when} does not bind the {role} track's decision")
            track, shared = source.daily_inputs(decision_time, role)
            if not _same(track.decision_bar.as_record(), decision["decision_bar"]):
                raise AcceptanceRefused(f"the sizing opportunity at {when} does not bind the {role} reference bar served")
            pre_slot = pre_slots[role].get(when)
            if (pre_slot is None or pre_slot[DIGEST_FIELD] != _sealed_digest(pre_slot)
                    or pre_slot[DIGEST_FIELD] != decision["pre_slot_state_sha256"]):
                raise AcceptanceRefused(f"the sizing opportunity at {when} does not bind the {role} pre-slot state read")
            if not _same(pre_slot["lifecycle"], entry["state"]["lifecycle"]) or Decimal(str(pre_slot["nav"])) != Decimal(
                    str(entry["state"]["nav"])):
                raise AcceptanceRefused(f"the {role} pre-slot state at {when} is not the track's own state there")
            if (decision["track_inputs_sha256"], decision["shared_inputs_sha256"]) != (track.sha256, shared.sha256):
                raise AcceptanceRefused(f"the sizing opportunity at {when} does not bind the {role} inputs served")
            if Decimal(str(decision["sizing"]["size"]["position_notional"])) != Decimal(record["evidence"]["position_notional"][role]):
                raise AcceptanceRefused(f"the sizing opportunity at {when} compares another {role} notional")
            decisions[role] = decision
        if len({decisions[role]["shared_inputs_sha256"] for role in decisions}) != 1 or len(
                {decisions[role]["strategy_config_sha256"] for role in decisions}) != 1:
            raise AcceptanceRefused(f"the sizing opportunity at {when} does not share one input set and configuration")
        bound += 1
    return {"opportunities_bound": bound,
            "binding": ["both entries", "both reference bars served", "both pre-slot states read, the tracks' own",
                        "every input served", "one shared input set", "one configuration", "both notionals"]}


_STAGE4_FIELDS = frozenset({DIGEST_FIELD, "current_etf_sha256", "decision_time", "etf_audit_census_sha256", "etf_days",
                            "fixed_etf_sha256s", "schema_version", "selections"})


def _owner_census(decision: Mapping[str, Any], what: str) -> None:
    """V2_1 (S5B-R1-1): the decision holds every core owner's result, each conditional group whole or
    not at all, and every absent group explained by the decision itself."""

    labels = set(decision["owner_results"])
    grouped = set().union(*(members for _, members, _ in OWNER_GROUPS))
    if not CORE_OWNERS <= labels or labels - CORE_OWNERS - grouped:
        raise AcceptanceRefused(f"{what} does not hold exactly the composition's owners: "
                                f"missing {sorted(CORE_OWNERS - labels)}, unknown {sorted(labels - CORE_OWNERS - grouped)}")
    for name, members, explanation in OWNER_GROUPS:
        present = labels & members
        if present and present != members:
            raise AcceptanceRefused(f"{what} holds the {name} owners only in part: missing {sorted(members - present)}")
        kind, _, key = explanation.partition(":")
        if kind == "causes":
            wrong = not present and not decision["causes"].get(key)  # absent only with the decision's own causes
        else:
            wrong = bool(present) != (decision["selection"]["selected"] is not None)  # present exactly with a selected setup
        if wrong:
            raise AcceptanceRefused(f"{what}'s {name} owners are absent without their reason, or present without their setup")


def _history_witness(source: X.ChainInputSource, entries: Mapping[str, Sequence[Mapping[str, Any]]],
                     stage4: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """V2_1 under Q63: tier 1's chain-served records are the exact persisted history. At each daily
    decision, for each track:
    - every core owner's result and each conditional group whole, or its absence explained, each a
      typed result, its completeness and its reasons, never a Boolean (S5B-R1-1);
    - the track's inputs are exactly those the chain source serves;
    - every shared input is its persisted origin's, re-read: the derivative rows the stage-4
      selections', the market caps and CVD their censuses' outputs, the ETF days the persisted
      decision records' windows, the liquidation percentile the fixed days', the Bitstamp volume and
      spot bars the OHLCV census's, the reference availability each role's decision hour;
    - each stage-4 selection is exactly the persisted stage-4 record's, every field, its census
      binding the decision's own receipt and plan, and the ETF records are the persisted ones;
    - every other field of the persisted stage-4 record is its origin's (S5B-R2-2): its publication
      days the decision's windows' own days, its ETF audit, its schema and its own digest, and the
      persisted records are exactly one per daily decision."""

    records = {record["decision_time"]: record for record in stage4}
    daily = {entry["decision_time"] for entry in entries[CONTROL] if entry["daily"] is not None}
    if len(records) != len(stage4) or set(records) != daily:
        raise AcceptanceRefused("the persisted stage-4 records are not exactly one per daily decision")
    chain, plan = source._chain, source.plan
    counts = {"decisions": 0, "family_ties": 0, "input_ties": 0, "owner_censuses": 0, "owner_results_incomplete": 0,
              "owner_results_typed": 0, "shared_ties": 0}
    reasons: dict[str, int] = {}
    for control, candidate in zip(entries[CONTROL], entries[CANDIDATE], strict=True):
        if (control["decision"] is None) != (candidate["decision"] is None):
            raise AcceptanceRefused(f"the tracks do not decide together at {control['decision_time']}")
        if control["decision"] is None:
            continue
        when = control["decision_time"]
        decision_time = datetime.fromisoformat(when)
        record = records.get(when)
        if record is None:
            raise AcceptanceRefused(f"the decision at {when} has no persisted stage-4 record")
        families = source._stage4_families(decision_time)
        receipt = chain.receipt_at(decision_time)
        selections = {**families["selections"], C.FAMILY_GENERIC: source._select(C.FAMILY_GENERIC, decision_time)}
        if sorted(selections) != sorted(record["selections"]):
            raise AcceptanceRefused(f"the stage-4 record at {when} names other selections")
        for family, selection in selections.items():
            census = selection.census
            if (census is None or census.receipt_sha256 != receipt[DIGEST_FIELD] or census.plan_sha256 != plan[DIGEST_FIELD]
                    or not _same(selection.as_record(), record["selections"][family])):
                raise AcceptanceRefused(f"the {family} selection at {when} is not its persisted record's")
        current = families["current_etf"]
        etf = source._etf
        fixed = [] if etf is None else sorted(item[DIGEST_FIELD] for item in etf.fixed.records if E.check_decision_record(item)[1] < decision_time)
        if record["current_etf_sha256"] != (None if current is None else current[DIGEST_FIELD]) or record["fixed_etf_sha256s"] != fixed:
            raise AcceptanceRefused(f"the ETF records at {when} are not the persisted ones")
        days = () if current is None else E._publication_days(decision_time=decision_time, current=current, fixed=etf.fixed, chain=chain)
        # S5B-R2-2: the persisted record's every other field, against its origin
        audit = None if etf is not None else E.audit_etf(decision_time=decision_time, **source._evidence_kwargs()).as_record()[DIGEST_FIELD]
        if (set(record) != _STAGE4_FIELDS or record[DIGEST_FIELD] != _sealed_digest(record) or record["schema_version"] != X.STAGE4_RECORD_VERSION
                or record["etf_audit_census_sha256"] != audit
                or record["etf_days"] != json.loads(M.canonical_json([day for day, _, _ in days]))):
            raise AcceptanceRefused(f"the persisted stage-4 record at {when} is not its origin's: its publication days, its audit, "
                                    "its schema or its digest")
        caps = _family_census(source, C.FAMILY_MARKET_CAP, decision_time)
        cvd = _family_census(source, C.FAMILY_CVD, decision_time)
        ohlcv = _family_census(source, C.FAMILY_OHLCV, decision_time)
        bitstamp = () if ohlcv.scope.refused else tuple(
            B.ohlcv_bar_from_record(item) for item in ohlcv.scope.outputs if item["provider"] == X.BITSTAMP_PROVIDER)
        spot = source._bitstamp_daily(decision_time) if source.perp_timeframe == "1d" else bitstamp
        percentile = Q.liquidation_percentile(decision_time=decision_time, fixed=source._liquidation_days, chain=chain)
        hour = source._decision_hour(decision_time)
        available = tuple(sorted((role, next(iter(hour.by_role[role].values())) is not None) for role in _v1.REFERENCE_ROLES))
        for entry in (control, candidate):
            decision, role = entry["decision"], entry["role"]
            what = f"the {role} decision at {when}"
            track, shared = source.daily_inputs(decision_time, role)
            if (decision["track_inputs_sha256"], decision["shared_inputs_sha256"]) != (track.sha256, shared.sha256):
                raise AcceptanceRefused(f"{what} was not made on the served history")
            rows = {C.FAMILY_FUNDING: shared.funding_rates, C.FAMILY_BASIS: shared.futures_basis,
                    C.FAMILY_OPEN_INTEREST: shared.open_interest, C.FAMILY_PERP_VOLUME: shared.perp_volumes}
            for family, served in rows.items():
                if tuple(served) != tuple(selections[family].rows):
                    raise AcceptanceRefused(f"{what}: the {family} rows are not the stage-4 selection's")
                counts["family_ties"] += 1
            origins = (
                ("market caps", tuple(shared.market_caps), () if caps.scope.refused else tuple(caps.scope.outputs)),
                ("CVD", tuple(shared.cvd_observations), () if cvd.scope.refused else tuple(cvd.scope.outputs)),
                ("ETF days", tuple((day.observation_date, day.five_day, day.twenty_day) for day in shared.etf_days), tuple(days)),
                ("liquidation percentile", None if shared.liquidation_percentile is None else json.loads(shared.liquidation_percentile),
                 None if percentile is None else json.loads(M.canonical_json(percentile))),
                ("Bitstamp volume", tuple(shared.bitstamp_hourly_volume), tuple((bar.timestamp, bar.volume) for bar in bitstamp)),
                ("spot bars", tuple(shared.spot_bars), tuple(spot)),
                ("reference availability", tuple(shared.reference_available), available),
            )
            for name, served, persisted in origins:
                if served != persisted:
                    raise AcceptanceRefused(f"{what}: the {name} served are not their persisted origin's")
                counts["shared_ties"] += 1
            counts["input_ties"] += 1
            _owner_census(decision, what)
            counts["owner_censuses"] += 1
            for owner, result in decision["owner_results"].items():
                if type(result) is not dict or type(result.get("complete")) is not bool or type(result.get("reason_codes")) is not list:
                    raise AcceptanceRefused(f"the {role} owner result {owner} at {when} is not a typed result")
                counts["owner_results_typed"] += 1
                if not result["complete"]:
                    counts["owner_results_incomplete"] += 1
                    for reason in result["reason_codes"]:
                        reasons[reason] = reasons.get(reason, 0) + 1
        counts["decisions"] += 1
    return {**counts, "incomplete_reasons": dict(sorted(reasons.items()))}


def _family_census(source: X.ChainInputSource, family: str, decision: datetime) -> C.CensusResult:
    """The family's census at a tier-1 decision, as the chain source runs it."""

    kwargs = source._evidence_kwargs()
    first = X.first_slot_hour(source._chain.genesis_cutoff)
    last = decision - _DELAY - _HOUR
    hours = int((last - first) / _HOUR) + 1
    if family in (C.FAMILY_BASIS, C.FAMILY_FUNDING, C.FAMILY_GENERIC, C.FAMILY_OPEN_INTEREST, C.FAMILY_PERP_VOLUME):
        return S.select_family(family, decision_time=decision, calendar=source._calendar, **kwargs).census
    if family == C.FAMILY_MARKET_CAP:
        return C.run_census(family=family, cutoff=decision, scope_arguments={}, **kwargs)
    if family == C.FAMILY_CVD:
        return C.run_census(family=family, cutoff=decision, scope_arguments={"current_observation_time": last}, **kwargs)
    if family == C.FAMILY_OHLCV:
        return B.ohlcv_census(cutoff=decision, first_hour=first, hour_count=hours, **kwargs)
    if family == C.FAMILY_LIQUIDATIONS:
        return Q.liquidation_census(cutoff=decision, first_hour=first, hour_count=hours, **kwargs)
    if family == C.FAMILY_ETF:
        return C.run_census(family=family, cutoff=decision, scope_arguments={"calendar": source._calendar, "roster": source._etf.roster},
                            adapter=E.ETF_ADAPTER, **kwargs)
    raise AcceptanceRefused(f"no census is wired for {family}")


def _adapter(family: str) -> C.FamilyAdapter:
    """The family's own adapter, whose verification judges each of its records."""

    return C.FAMILY_ADAPTERS.get(family) or C.companion_adapter(family)


def _key_outcome(family: str, adapter: C.FamilyAdapter, key: str, shas: Sequence[str], attempts: Mapping[str, Mapping[str, Any]],
                 resolver: Any, decision: datetime) -> tuple[str, frozenset[str]]:
    """V2_2 and F3 (S5B-R1-2): a key's outcome from its own attempts, re-read: each attempt carrying a
    native record judged by the family's own verification of that record, any other by its kind.
    With it, the key's usable records (S5B-R2-1): each native record verified as the key's own,
    available by the decision and usable, record by record."""

    matching, contradictory, usable = [], False, set()
    for sha in sorted(shas):
        record = attempts[sha]
        if C._attempt_envelope_problem(record) is not None or record.get("family") != family:
            contradictory = True
            continue
        native = record.get("native_record_sha256")
        if native is None:
            continue
        try:
            result = adapter.verify(native, resolver)
        except C._NATIVE_FAILURES:
            contradictory = True
            continue
        if C._native_key(family, result) != key:
            contradictory = True
            continue
        matching.append(result)
        if result.available_at <= decision and result.usable:
            usable.add(native)
    if usable:
        return C.OUTCOME_ELIGIBLE_USABLE, frozenset(usable)
    if any(result.available_at <= decision for result in matching):
        return C.OUTCOME_ELIGIBLE_UNUSABLE, frozenset()
    if matching:
        return C.OUTCOME_NOT_YET_AVAILABLE, frozenset()
    if contradictory:
        return C.OUTCOME_CONTRADICTORY, frozenset()
    kinds = {attempts[sha].get("kind") for sha in shas}
    if C.ATTEMPT_ADVERSE in kinds:
        return C.OUTCOME_ADVERSE, frozenset()
    if C.ATTEMPT_FAILURE in kinds:
        return C.OUTCOME_FAILED, frozenset()
    return C.OUTCOME_UNATTEMPTED, frozenset()


def _census_witness(source: X.ChainInputSource, decisions: Sequence[datetime]) -> dict[str, Any]:
    """V2_2, F2 and F3 on tier 1's chain path, for every family at every daily decision:
    - V2_2: every scheduled key has exactly one outcome; its attempts are exactly the in-scope
      attempts the receipts admit claiming it; every attempt of the family the receipts admit is
      accounted for; and the census binds the decision's own receipt;
    - F3 (S5B-R1-2, S5B-R2-1): every key's outcome, whatever it is, is derived again from its own
      attempts and its records' own verification, and each selected record is itself a record its
      key's verification finds usable and available by the decision;
    - F2: the family's certified selector decided, under the frozen Decimal context, as the census's
      own trace shows. That its result is the selection rests on R1's reviewed selection code (Q64)."""

    kwargs = source._evidence_kwargs()
    chain, attempts, resolver = kwargs["chain"], kwargs["attempts"], kwargs["resolver"]
    families, outcomes = {}, {}
    totals = {"admitted_attempts": 0, "accounted_attempts": 0, "censuses": 0, "keys_rederived": 0, "scope_keys": 0,
              "selections_identified": 0}
    for family in C.FAMILIES:
        adapter = _adapter(family)
        scopes: dict[str, int] = {}
        decided = 0
        for decision in decisions:
            census, calls = D.trace_owner_calls(_family_census, source, family, decision)
            where = f"the {family} census at {decision.isoformat()}"
            if sorted(census.key_outcomes) != sorted(census.scope_keys) or census.receipt_sha256 != chain.receipt_at(decision)[DIGEST_FIELD]:
                raise AcceptanceRefused(f"{where} leaves a scheduled key without an outcome, or binds another receipt")
            admitted_all = chain.admitted_attempts(decision)
            admitted = {sha for sha in admitted_all if attempts[sha]["family"] == family}
            accounted = {sha for shas in census.attempts_by_key.values() for sha in shas}
            for listed in (census.unassigned_attempts, census.out_of_scope_attempts, census.pre_epoch_attempts, census.malformed_attempts,
                           census.contradictory_attempts, census.key_mismatch_attempts):
                accounted.update(listed)
            if not admitted <= accounted:
                raise AcceptanceRefused(f"{where} does not account for every attempt the receipts admit")
            traced = {f"{module}.{name}" for module, name, _ in calls}
            if not all(pinned for _, _, pinned in calls):
                raise AcceptanceRefused(f"{where} invoked an owner outside the frozen Decimal context")
            # an integrity refusal stops the scope before any selector; every other scope is the selector's
            if census.scope.outcome != C.SCOPE_INTEGRITY_REFUSED:
                if not set(CERTIFIED_SELECTORS[family]) <= traced:
                    raise AcceptanceRefused(f"{where} was not decided by the family's certified selector")
                decided += 1
            outside = set(census.out_of_scope_attempts) | set(census.pre_epoch_attempts)
            usable_natives = set()
            for key in census.scope_keys:
                claiming = sorted(sha for sha in admitted_all if sha not in outside and key in (attempts[sha].get("covered_key_ids") or ()))
                if sorted(census.attempts_by_key.get(key, ())) != claiming:
                    raise AcceptanceRefused(f"{where}: the key {key}'s attempts are not those the receipts admit claiming it")
                derived, usable = _key_outcome(family, adapter, key, claiming, attempts, resolver, decision)
                if derived != census.key_outcomes[key]:
                    raise AcceptanceRefused(f"{where}: the key {key} is {census.key_outcomes[key]}, but its attempts give {derived}")
                outcomes[derived] = outcomes.get(derived, 0) + 1
                totals["keys_rederived"] += 1
                usable_natives.update(usable)  # S5B-R2-1: record by record, never the key's every record
            if census.selected_native_sha256s and not set(census.selected_native_sha256s) <= usable_natives:
                raise AcceptanceRefused(f"{where} selected a record that is no usable record of its scope: not one its key's "
                                        "verification finds available by the decision and usable")
            totals["selections_identified"] += len(census.selected_native_sha256s)
            code = None if census.scope.reason is None else _REASON_CODE.search(census.scope.reason)
            scope = census.scope.outcome if code is None else f"{census.scope.outcome}: {code.group(0)}"
            scopes[scope] = scopes.get(scope, 0) + 1
            totals["admitted_attempts"] += len(admitted)
            totals["accounted_attempts"] += len(admitted & accounted)
            totals["censuses"] += 1
            totals["scope_keys"] += len(census.scope_keys)
        if not decided:
            raise AcceptanceRefused(f"the {family} selector decided at no tier-1 decision")
        families[family] = {"certified_selectors": list(CERTIFIED_SELECTORS[family]), "decisions": len(decisions),
                            "selector_decided": decided, "scope_outcomes": dict(sorted(scopes.items()))}
    return {**totals, "families": families, "key_outcomes": dict(sorted(outcomes.items()))}


def _witnesses(tier: str, source: Any, chronologies: Mapping[str, X.TrackChronology], tier_record: Mapping[str, Any]) -> dict[str, Any]:
    """Every obligation witness a tier supports, each refusing the replay when its relationship fails."""

    entries = {role: chronologies[role].entries for role in (CONTROL, CANDIDATE)}
    evidence = tier_record["metric_evidence"]
    chains = {}
    for role in (CONTROL, CANDIDATE):
        chronology = chronologies[role]
        bars = {bar.timestamp.isoformat(): bar for bar in source.engine_bars(
            role, genesis_cutoff=chronology.genesis_cutoff, last_decision=chronology.last_decision)}
        chains[role] = _chain_witness(role, chronology, entries[role], bars)
    out = {
        "chains": chains,
        "sizing": _sizing_witness(source, chronologies, entries, evidence),
        "stops": _stop_witness(source, entries, evidence),
    }
    if tier == TIER_CHAIN:
        decisions = [datetime.fromisoformat(entry["decision_time"]) for entry in entries[CONTROL] if entry["daily"] is not None]
        out["history"] = _history_witness(source, entries, tier_record["chain_evidence"]["stage4_records"])
        out["census"] = _census_witness(source, decisions)
    return {**out, "schema_version": WITNESS_VERSION}


_REPLAY_MINT = object()  # held by replay_acceptance_graph alone


@dataclass(frozen=True)
class AcceptanceReplay:
    """A graph and its persisted records whose replay ran and agreed in every field, with the replay's
    record. Built only by ``replay_acceptance_graph``, so the closure matrix reads verified facts alone
    (S5A-1)."""

    graph_json: str
    record_json: str
    histories_json: tuple[tuple[str, str], ...]
    _mint: InitVar[object] = None

    @D.pinned
    def __post_init__(self, _mint: object) -> None:
        if _mint is not _REPLAY_MINT:
            raise AcceptanceRefused("an acceptance replay comes only from replay_acceptance_graph")

    @property
    def graph(self) -> dict[str, Any]:
        return json.loads(self.graph_json)

    @property
    def record(self) -> dict[str, Any]:
        return json.loads(self.record_json)

    @property
    def histories(self) -> dict[str, dict[str, Any]]:
        return {name: json.loads(text) for name, text in self.histories_json}


def _offered_histories(presented: Any) -> dict[str, dict[str, Any]]:
    """The persisted records as presented: exactly the children, each a sealed canonical JSON record."""

    if not isinstance(presented, Mapping) or sorted(presented) != list(HISTORY_CHILDREN):
        raise AcceptanceRefused(f"the persisted records are exactly the children {list(HISTORY_CHILDREN)}")
    offered = {}
    for name in HISTORY_CHILDREN:
        try:
            record = X.strict_json(presented[name], name)
        except X.ChronologyRefused as exc:
            raise AcceptanceRefused(f"the persisted {name} is not a canonical JSON record: {exc}") from exc
        if type(record) is not dict or record.get(DIGEST_FIELD) != M.digest({k: v for k, v in record.items() if k != DIGEST_FIELD}):
            raise AcceptanceRefused(f"the persisted {name} does not reproduce its digest")
        if record.get("schema_version") != HISTORY_VERSION:
            raise AcceptanceRefused(f"the persisted {name} is not a {HISTORY_VERSION} record")
        offered[name] = record
    captured = offered[CHAIN_HISTORY].get("captured")
    if not isinstance(captured, dict):
        raise AcceptanceRefused("the persisted chain history holds its captured records")
    return offered


@D.pinned
def replay_acceptance_graph(presented: Mapping[str, Any], histories: Mapping[str, Any]) -> AcceptanceReplay:
    """Rebuild each tier's source, recompute both tracks, the metric evidence and the chain evidence,
    rebuild the whole graph and every persisted record, and compare each with the one presented, every
    field and JSON type included (S5A-2, S5A-3, S5A-R1-1). Tier 1's source is built from the presented
    persisted history alone, its receipts verified against the frozen authorized head (Q65, XR1-2);
    tier 2's from its closed-form market. Each tier's obligation witnesses are checked on the recomputed
    tracks and sources and recorded (Q62), with every digest the tier names resolved inside the
    persisted records (Q65, Q66)."""

    try:
        offered = X.strict_json(presented, "acceptance graph")
    except X.ChronologyRefused as exc:
        raise AcceptanceRefused(f"the presented acceptance graph is not a canonical JSON record: {exc}") from exc
    if type(offered) is not dict:
        raise AcceptanceRefused("the presented acceptance graph is a JSON object")  # S5A-R2-4
    body = {key: value for key, value in offered.items() if key != DIGEST_FIELD}
    if offered.get(DIGEST_FIELD) != M.digest(body):
        raise AcceptanceRefused("the presented acceptance graph does not reproduce its digest")
    if offered.get("schema_version") != ACCEPTANCE_VERSION or offered.get("acceptance_contract_sha256") != acceptance_contract()[DIGEST_FIELD]:
        raise AcceptanceRefused("the presented acceptance graph is not this contract's")
    if sorted(offered) != sorted([DIGEST_FIELD, "acceptance_contract_sha256", "schema_version", "tiers"]):
        raise AcceptanceRefused("the presented acceptance graph holds exactly its contract, schema, tiers and digest")
    if not isinstance(offered.get("tiers"), dict) or sorted(offered["tiers"]) != sorted(TIERS):
        raise AcceptanceRefused(f"the acceptance graph holds exactly the tiers {list(TIERS)}")
    persisted = _offered_histories(histories)
    tiers, replayed, rebuilt = {}, {}, {}
    for tier in TIERS:  # tier 1 first: it is the cheaper to recompute
        captured = persisted[CHAIN_HISTORY]["captured"] if tier == TIER_CHAIN else None
        source, chronologies, _, tiers[tier], expected = _tier_run(tier, captured)
        found = X.first_difference(tiers[tier], offered["tiers"][tier])
        if found is not None:
            raise AcceptanceRefused(f"the {tier} record differs from the recomputation at {found}")
        for name, record in sorted(expected.items()):
            found = X.first_difference(record, persisted[name])
            if found is not None:
                raise AcceptanceRefused(f"the persisted {name} differs from the recomputation at {found}")
        rebuilt.update(expected)
        replayed[tier] = {"chronology_heads": {role: chronologies[role].head_sha256 for role in (CONTROL, CANDIDATE)},
                          "metric_evidence_sha256": tiers[tier]["metric_evidence"][DIGEST_FIELD], "replayed_and_agreed": True,
                          # Q65, Q66: what the tier persists, every digest it names resolved inside it
                          "persisted_history": _resolution_witness(tier, tiers[tier], expected),
                          # Q62: each obligation's relationship, checked on the recomputed tracks and sources
                          "obligation_witnesses": _witnesses(tier, source, chronologies, tiers[tier])}
    expected = _graph(tiers)
    found = X.first_difference(expected, offered)
    if found is not None:
        raise AcceptanceRefused(f"the presented acceptance graph differs from the recomputation at {found}")
    record = M.sealed({"graph_sha256": expected[DIGEST_FIELD], "schema_version": ACCEPTANCE_VERSION + "_REPLAY", "tiers": replayed})
    return AcceptanceReplay(graph_json=M.canonical_json(expected), record_json=M.canonical_json(record),
                            histories_json=tuple((name, M.canonical_json(rebuilt[name])) for name in HISTORY_CHILDREN), _mint=_REPLAY_MINT)


# Q57: tier 1 shows the chain path's real exclusions; tier 2 each metric's real inclusions and exclusions
_TIER_REQUIREMENTS = {TIER_CHAIN: ("excluded",), TIER_EVALUABLE: ("included", "excluded")}


def _closure_matrix(graph: Mapping[str, Any], record: Mapping[str, Any]) -> dict[str, Any]:
    contracts = _v1.metric_evidence_contracts()["contracts"]
    rows = {}
    for metric in _v1.TARGET_METRICS:
        per_tier = {}
        for tier in TIERS:
            aggregate = graph["tiers"][tier]["metric_evidence"]["aggregates"][metric]
            agreed = record["tiers"][tier]["replayed_and_agreed"] is True
            counts = {"excluded": aggregate["excluded_slots"], "included": aggregate["included_slots"]}
            per_tier[tier] = {
                "evaluated_outside_universe_by_universe": aggregate["evaluated_outside_universe_by_universe"],
                "excluded_by_state_and_reason": aggregate["excluded_by_state_and_reason"],
                "excluded_slots": counts["excluded"],
                "included_slots": counts["included"],
                "meets_tier_requirement": agreed and all(counts[name] > 0 for name in _TIER_REQUIREMENTS[tier]),
                "replayed_and_agreed": agreed,
                "requirement": list(_TIER_REQUIREMENTS[tier]),
                "slot_count": aggregate["slot_count"],
                "states": aggregate["states"],
                "statistic": aggregate["statistic"],
            }
        replayable = all(item["meets_tier_requirement"] for item in per_tier.values())
        rows[metric] = {
            "cadence": contracts[metric]["cadence"],
            "replay_ran_and_agreed": all(item["replayed_and_agreed"] for item in per_tier.values()),
            "replayable": "YES" if replayable else "NO",
            "tiers": per_tier,
            "universe": contracts[metric]["universe"],
        }
    replayable = sum(1 for row in rows.values() if row["replayable"] == "YES")
    if replayable != len(_v1.TARGET_METRICS):
        missing = sorted(metric for metric, row in rows.items() if row["replayable"] != "YES")
        raise AcceptanceRefused(f"only {replayable}/{len(_v1.TARGET_METRICS)} metrics are replayable: {missing}")
    return M.sealed(
        {
            "graph_sha256": graph[DIGEST_FIELD],
            "metric_count": len(rows),
            "replay_sha256": record[DIGEST_FIELD],
            "replayable_count": replayable,
            "replayable_ratio": f"{replayable}/{len(_v1.TARGET_METRICS)}",
            "rows": rows,
            "schema_version": CLOSURE_MATRIX_VERSION,
            "tier_requirements": {tier: list(names) for tier, names in _TIER_REQUIREMENTS.items()},
            "v1_metric_contracts_sha256": _v1.metric_evidence_contracts()["definition_sha256"],
        }
    )


@D.pinned
def metric_replay_closure_matrix(replayed: AcceptanceReplay) -> dict[str, Any]:
    """F4a's closure matrix as a result, from a graph whose replay ran and agreed: per metric, both
    tiers replayed, tier 1 shows real exclusions and tier 2 real inclusions and exclusions (Q57).
    Refuses below 8/8."""

    if type(replayed) is not AcceptanceReplay:
        raise AcceptanceRefused("the closure matrix reads a replayed acceptance graph")
    graph, record = replayed.graph, replayed.record
    if record["graph_sha256"] != graph[DIGEST_FIELD]:
        raise AcceptanceRefused("the replay record is not this graph's")
    return _closure_matrix(graph, record)


@D.pinned
def acceptance_contract() -> dict[str, Any]:
    return M.sealed(
        {
            "certified_selectors": {family: list(names) for family, names in sorted(CERTIFIED_SELECTORS.items())},
            "closure_rule": "the matrix reads only a graph whose replay ran and agreed in every field; a metric is "
            "replayable only when tier 1 shows at least one excluded slot and tier 2 at least one included and one "
            "excluded slot; it refuses below 8/8",
            "evidence_class": "SYNTHETIC_ACCEPTANCE_ONLY: closed-form records under synthetic identities, never admitted "
            "under an authorized production head",
            "identities": [identity.as_record() for identity in IDENTITIES],
            "metric_layer_contract_sha256": T.metric_layer_contract()[DIGEST_FIELD],
            "history_schema_version": HISTORY_VERSION,
            "persisted_children": {
                CHAIN_HISTORY: "tier 1: the captured history (the plan, the receipts, the attempts and the native records in "
                "their lossless persisted form, under the frozen authorized head, and the synthetic ETF roster, its owner's own "
                "record), what it gives at each daily decision (every family's census, the ETF decision records, any ETF "
                "audit, the fixed liquidation days, the inputs served), and both chronologies whole, with the frozen flat "
                "state before their genesis",
                EVALUABLE_HISTORIES[CONTROL]: "tier 2: the control chronology whole, its entries, its pre-slot states and the "
                "frozen flat state before its genesis",
                EVALUABLE_HISTORIES[CANDIDATE]: "tier 2: the candidate chronology whole, its entries, its pre-slot states and the "
                "frozen flat state before its genesis",
                SIZING_INPUTS: "tier 2: the input records each paired sizing opportunity binds",
            },
            "persisted_history_rule": "tier 1's chain-served records are the exact persisted history (Q63): at each daily "
            "decision each track's owner results are typed results, never Booleans, computed on exactly the inputs the "
            "chain source serves, whose shared rows are the stage-4 selections and whose censuses bind the decision's own "
            "receipt and plan, as its persisted stage-4 record names them. That history is persisted in the namespace "
            "(Q65): the replay builds tier 1's source from the persisted captured records alone, their receipts verified "
            "against the frozen authorized head and its ETF roster read from them, and every record it recomputes must "
            "equal its persisted one; tier 2's replay must reproduce its persisted chronologies; every digest a tier names "
            "resolves inside its persisted records: each field holding a digest is classified, a record held inside them, "
            "a bound child or owner value its owner's, an identifier naming no record, and an unclassified field refuses; "
            "except tier 2's inputs outside its paired sizing opportunities, which resolve by rerunning its closed-form "
            "market (Q66)",
            "planted_hours": [
                {"hour": C._iso(hour), "prices": planted if planted == _LATE else list(planted), "provider": provider}
                for (provider, hour), planted in sorted(PLANTED_HOURS.items(), key=lambda item: (item[0][1], item[0][0]))
            ],
            "schema_version": ACCEPTANCE_VERSION,
            "witness_rule": "each obligation's relationship is checked at replay on the recomputed tracks and sources, "
            "refusing the replay when it fails, and recorded in the replay record (Q62): each track's chain of predecessor "
            "links, lifecycle transitions identified with their engine events, and its cash and marked NAV; the root opening, "
            "active-stop membership and each anchor by traversal, and V1's classifier rerun on every classified slot; each "
            "paired sizing opportunity's bindings; and, on the chain path, the persisted history with its owner census and "
            "every family's census, its certified selector and every key's derived outcome. Each witness ties every field "
            "its obligation names, by exact identity, to the recomputed or re-read source record or to an owner's own rerun; "
            "none re-implements an owner's internal logic or R1's reviewed census and selection code",
            "witness_owner_census": {"core": sorted(CORE_OWNERS),
                                     "groups": {name: {"absent_when": explanation, "owners": sorted(members)}
                                                for name, members, explanation in OWNER_GROUPS}},
            "witness_schema_version": WITNESS_VERSION,
            "tiers": {
                TIER_CHAIN: {"authorized_head_sha256": CHAIN_AUTHORIZED_HEAD_SHA256,
                             "genesis_cutoff": C._iso(CHAIN_GENESIS), "last_decision": C._iso(CHAIN_HEAD),
                             "late_hour": C._iso(CHAIN_LATE_HOUR), "plan_sha256": _chain_plan()[DIGEST_FIELD],
                             "source": "prospective_r1_chronology.ChainInputSource"},
                TIER_EVALUABLE: {"genesis_cutoff": C._iso(EVALUABLE_GENESIS), "history_start": C._iso(EVALUABLE_HISTORY_START),
                                 "last_decision": C._iso(EVALUABLE_LAST), "source": "prospective_r1_acceptance.EvaluableSource",
                                 "venues": dict(sorted(_VENUE_BASE.items()))},
            },
        }
    )
