"""POSTP1-001V2R1 stage 3: ``PROSPECTIVE_DAILY_COMPOSITION_V1``, one track's daily decision.

Design references: Q3, Q5, RR3, R2-3 with Q8 and Q11, R3-2, R4-2 with Q16 and
Q19, Q20-Q27, R5-2, R5-3, R6-2, R6-3, R7-3, R8-3, R3-3 with Q14, R4-3 with Q17,
and the stage-3 rulings Q35-Q40.

R1 writes its own wiring from V1's frozen contract text
(``TRADE_ACTION_COMPARISON_OWNER_V1``, ``TRADE_ELIGIBILITY_COMPOSITE_OWNER_V1``)
and the Phase-1 owners' public functions (Q5). It adds no formula: every number
comes from an owner call or from a rule EPIC X adopted. EPIC Y's composers are
a reference only; no EPIC Y module is imported.

**The order (R2-3), at a daily decision ``t`` (``00:05`` UTC, R2-5):**

1. Inputs: the track's reference bars, fixed at their origins, and the shared
   exogenous inputs, byte-identical in both tracks; then the 33 features.
2. Regime: score, smoothing over the previous decision's fixed smoothed score,
   classification; the STRESS, CROWDING, CAPITULATION and EUPHORIA flags.
3. Entry conviction, which does not depend on the setup.
4. Per-setup geometry, for all four setups (R3-2, R4-2): one set of levels,
   clusters, ATR and entry price; each owner's own setup rules then.
5. All four detectors; the full vector enters V1's setup metric, with
   ``SETUP_DETECTOR_EVALUABLE_V1`` (R6-2, Q20, Q25).
6. Q8's selection over the three long setups; the bearish setup is compared
   only (Q11).
7. Sizing and exposure for the selected setup, from the pre-slot NAV marked at
   the decision bar, as the Phase-1 engine sizes an entry.
8. The data-quality evaluation, then no-chase, the hard veto, the
   data-quality gate and eligibility permission.
9. An open position: ``EXIT`` > ``TRIM`` > ``TRAIL``/``ADD`` (Q14), the add
   evaluated on the accepted state before this decision's stop move, held for
   its trail (R4-3); suppressed outputs kept in the envelope (Q17).
10. The ordered envelope, V1's vocabulary. The lifecycle owner then accepts or
    refuses each element at execution, in separate records (RR3).

**EPIC X's own rules, which win (Q35):** decisions at ``00:05`` (R2-5); range
highs empty (Q21); no measured move (Q16); swings and breakouts as the level
families (Q19); weekly and monthly swing highs filtered by
``MAJOR_REWARD_TIMEFRAMES`` as tier-2 rewards (R4-2); the bearish detector's two
flags inert (Q20); severe crowding the ``CROWDING`` flag (Q24); the local high
the 52-week high (Q23); the capitulation episode over 15 cutoffs (Q27, R7-3,
R8-3); management timing (Q14, R3-3, R4-3); core ETF flow (Q37); Bitstamp
volume for level volume and SPOT_DOMINANCE (Q36, Q38); a flat track is
pre-position (Q39); ``WATCH`` (Q40).

**EPIC Y's composition rules adopted where EPIC X is silent (Q35):** the
completion spec's ``UNIFORM_ZSCORE_V1`` and ``UNIFORM_PERCENTILE_V1``, its
trend and ETF z inputs, ``RANGE_PERCENTILE``, the signed ``R_7`` return,
level reaction and level volume, the hold, add and exit predicates, the
three positioning zero-variance guards; and the RBT-004/RBT-005 rulings: the
entry zone ``[P_t, P_t]``, the last completed UTC day for data quality, the
no-stop cause rule, fresh triggers, native-cadence reset histories, the
invalidation-selected no-chase zone, the V4 STRESS and CAPITULATION mappings,
the trail buffer of a point structure, sizing as the engine sizes, and the
Rulebook 24 NO ADDING flags.

Nothing is zero-filled. A missing input propagates as its owner defines it.
"""

from __future__ import annotations

import dataclasses
import functools
import hashlib
import json
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any, Mapping, Sequence

from btc_predictor.backtest.engine import ADD_ACTION, ARM_ENTRY_ACTION, EXIT_ACTION, TRAIL_ACTION, TRIM_ACTION, BacktestIntent
from btc_predictor.config.strategy import STRUCTURE_SCORE_CONTRACT_VERSION, StrategyConfig
from btc_predictor.data import FundingRate, FuturesBasis, OhlcvBar, OpenInterest, PerpVolume
from btc_predictor.data.ohlcv import next_bar_timestamp
from btc_predictor.data.quality import validate_derivatives_quality, validate_ohlcv_quality
from btc_predictor.features.add import AddScoreInput, calculate_add_score, risk_improvement_component_score
from btc_predictor.features.entry import EntryConvictionInput, calculate_entry_conviction, classify_entry_action
from btc_predictor.features.flow import (
    CvdObservation,
    EtfFlowFeatureResult,
    FlowScoreInput,
    calculate_flow_score,
    etf_flow_acceleration,
    spot_perp_cvd_spread,
    spot_perp_participation_from_rows,
)
from btc_predictor.features.hold import HoldScoreInput, calculate_hold_score
from btc_predictor.features.momentum import (
    four_week_momentum_from_daily_bars,
    price_momentum_from_daily_bars,
    twelve_week_momentum_from_daily_bars,
)
from btc_predictor.features.positioning import (
    CrowdingFlagInput,
    MarketCapObservation,
    PositioningScoreInput,
    _aggregate_open_interest_by_time,
    _funding_average_history,
    _funding_averages_by_time,
    _futures_basis_averages_by_time,
    _futures_basis_history,
    _oi_growth_history,
    _open_interest_growth_by_time,
    calculate_crowding_flag,
    calculate_positioning_score,
    funding_health,
    futures_basis_health,
    open_interest_growth_health,
    open_interest_intensity,
)
from btc_predictor.features.regime import (
    RegimeScoreInput,
    RegimeSmoothingInput,
    calculate_regime_classification,
    calculate_regime_score,
    calculate_regime_smoothing,
)
from btc_predictor.features.rolling import rolling_percentile, rolling_zscore, true_ranges
from btc_predictor.features.setup import (
    BEARISH_DISTRIBUTION_SETUP,
    BULL_TREND_CONTINUATION_SETUP,
    BULLISH_RESET_SETUP,
    CAPITULATION_REVERSAL_SETUP,
    BearishDistributionInput,
    BullishResetInput,
    BullTrendContinuationInput,
    CapitulationReversalInput,
    detect_bearish_distribution,
    detect_bull_trend_continuation,
    detect_bullish_reset,
    detect_capitulation_reversal,
)
from btc_predictor.features.structure import calculate_structure_score_from_clusters
from btc_predictor.features.trend import (
    TrendScoreInput,
    calculate_trend_score,
    classify_weekly_structure_from_weekly_bars,
    fifty_two_week_high_distance_from_weekly_bars,
    twenty_week_ma_distance_from_weekly_bars,
)
from btc_predictor.features.volatility import (
    DEFAULT_VOLATILITY_PERCENTILE_WINDOW_DAYS,
    CapitulationFlagInput,
    EuphoriaFlagInput,
    OrderlinessScoreInput,
    StressFlagInput,
    VolatilityScoreInput,
    calculate_capitulation_flag,
    calculate_euphoria_flag,
    calculate_orderliness_score,
    calculate_stress_flag,
    calculate_volatility_score,
    realized_volatility_from_daily_bars,
    volatility_compression_ratio_from_results,
    volatility_percentile,
)
from btc_predictor.levels.breakout import RECLAIM_LEVEL_TYPE, detect_breakout_reclaim_levels
from btc_predictor.levels.clustering import cluster_price_levels
from btc_predictor.levels.strength import calculate_level_strength_from_cluster
from btc_predictor.levels.swing import (
    MONTHLY_SWING_HIGH,
    MONTHLY_SWING_LEVEL_FEATURE_ID,
    WEEKLY_SWING_HIGH,
    WEEKLY_SWING_LEVEL_FEATURE_ID,
    WEEKLY_SWING_LOW,
    detect_monthly_swing_levels,
    detect_weekly_swing_levels,
)
from btc_predictor.portfolio.state_machine import ADD, ENTER, STOP_MOVE, PositionLifecycle
from btc_predictor.quant.comparisons import decision_greater_equal
from btc_predictor.quant.transforms import normal_cdf_score
from btc_predictor.research import prospective_integration_corpus as _v1
from btc_predictor.research import prospective_r1_drift as D
from btc_predictor.research.feature_matrix import INITIAL_FEATURE_NAMES
from btc_predictor.risk.budget import calculate_risk_budget
from btc_predictor.risk.buffer import atr_from_daily_bars, volatility_buffer_for_invalidation
from btc_predictor.risk.exposure import calculate_risk_at_stop
from btc_predictor.risk.invalidation import select_structural_invalidation
from btc_predictor.risk.reward import MAJOR_REWARD_TIMEFRAMES, reward_risk_for_stop
from btc_predictor.risk.sizing import initial_position_size_for_trade
from btc_predictor.risk.stop import initial_stop_for_setup
from btc_predictor.risk.trailing import HIGHER_LOW, ConfirmedTrailingStructure, trail_stop_for_position
from btc_predictor.risk.tranches import calculate_tranche_size, next_tranche_for_position
from btc_predictor.signals.add_requirements import add_requirements_from_results
from btc_predictor.signals.data_quality import apply_data_quality_gate, failures_from_quality_reports
from btc_predictor.signals.exit_rules import exit_rules_for_position
from btc_predictor.signals.hard_veto import HardVetoInput, evaluate_hard_veto
from btc_predictor.signals.higher_low import evaluate_higher_low_trigger
from btc_predictor.signals.no_chase import apply_no_chase_filter
from btc_predictor.signals.reclaim import evaluate_reclaim_trigger
from btc_predictor.signals.trim import trim_rules_from_results

COMPOSITION_VERSION = "PROSPECTIVE_DAILY_COMPOSITION_V1"
DECISION_RECORD_VERSION = "PROSPECTIVE_DAILY_DECISION_V1"
ADD_FOLLOWUP_VERSION = "PROSPECTIVE_ADD_FOLLOWUP_V1"
INPUTS_RECORD_VERSION = "PROSPECTIVE_DAILY_COMPOSITION_INPUTS_V1"
SETUP_EVALUABILITY_RULE = "SETUP_DETECTOR_EVALUABLE_V1"
DIGEST_FIELD = "record_sha256"

# --- adopted under Q35 (CHAMPION_COMPLETION_SPEC_V1's uniform rules) ---------------
UNIFORM_ZSCORE_WINDOW_OBSERVATIONS = 20
UNIFORM_ZSCORE_MIN_OBSERVATIONS = 20
UNIFORM_PERCENTILE_WINDOW_DAYS = 730
UNIFORM_PERCENTILE_MIN_OBSERVATIONS = 365
RETURN_HORIZON_DAILY_BARS = 7
# the inventory's pinned open-interest unit, adopted with the RBT-004 composition
OPEN_INTEREST_UNIT = "USD"
FLOW_SUPPORTIVE_MIN = Decimal("60")  # FLOW_SUPPORTIVE_PREDICATE (Rulebook 6.2 'Supportive')
REGIME_SUPPORTIVE_LABELS = ("STRONG_BULL", "BULL")  # REGIME_SUPPORTIVE_PREDICATE
REGIME_BEAR_LABELS = ("MILD_BEAR", "BEAR", "STRONG_BEAR")  # REGIME_INVALIDATION_PREDICATE
DATA_RISK_EXIT_REQUIRED = False  # DATA_RISK_EXIT_PREDICATE

# --- V1 and EPIC X ------------------------------------------------------------------
FEATURE_NAMES = tuple(INITIAL_FEATURE_NAMES)
COMPONENT_NAMES = ("trend", "flow", "positioning", "volatility", "structure")
LONG_SETUPS = (BULL_TREND_CONTINUATION_SETUP, BULLISH_RESET_SETUP, CAPITULATION_REVERSAL_SETUP)  # Q8's order
SETUPS = (*LONG_SETUPS, BEARISH_DISTRIBUTION_SETUP)
_SHARED_GEOMETRY_SETUPS = frozenset({BULL_TREND_CONTINUATION_SETUP, BULLISH_RESET_SETUP})
TRADE_BAND_ACTIONS = ("VALID", "STRONG", "EXCEPTIONAL")
WATCH_BUCKET = "WATCH"
_STOP_DATA_CAUSES = frozenset(
    {"STRUCTURAL_INVALIDATION_INPUT_MISSING", "VOLATILITY_BUFFER_INPUT_MISSING", "INITIAL_STOP_INPUT_MISSING"}
)
# R6-2: inputs whose absence alone leaves a detector evaluable
_INERT_BEARISH_INPUTS = frozenset({"distribution_flagged", "short_trigger_confirmed"})  # Q20

# V1's TRADE_ELIGIBILITY_COMPOSITE_OWNER_V1 inputs, each with a producer in PRODUCERS
TRADE_ELIGIBILITY_INPUTS = tuple(_v1.TRADE_ELIGIBILITY_COMPOSITE_CONTRACT["authoritative_inputs"])

PERMITTED = "PERMITTED"
NOT_PERMITTED = "NOT_PERMITTED"
NOT_COMPARABLE = "NOT_COMPARABLE"
DETECTED = "DETECTED"
NOT_DETECTED = "NOT_DETECTED"

# the ordered envelope's element states (Q17: a suppressed element is an element)
ELEMENT_EMITTED = "EMITTED"
ELEMENT_SUPPRESSED = "SUPPRESSED"
ELEMENT_PENDING_TRAIL = "PENDING_TRAIL"
_ACTION_EVENT = {
    "ENTER": ENTER,
    "ADD": ADD,
    "STOP_MOVE": STOP_MOVE,
    "TRIM": "TRIM",
    "EXIT": "EXIT",
    "HOLD": "HOLD",
    "WATCH": None,
    "NO_TRADE": None,
}

REASON_NO_VALID_STRUCTURAL_STOP = "NO_VALID_STRUCTURAL_STOP"
REASON_NO_SETUP_DETECTED = "NO_SETUP_DETECTED"
REASON_SETUP_GEOMETRY_CONFLICT = "SETUP_GEOMETRY_CONFLICT"
REASON_POSITION_OPEN = "POSITION_OPEN"
REASON_REFERENCE_UNAVAILABLE = "REFERENCE_UNAVAILABLE"
REASON_ENTRY_CONVICTION_BELOW_TRADE_BAND = "ENTRY_CONVICTION_BELOW_TRADE_BAND"
REASON_HARD_VETO = "HARD_VETO"
REASON_DATA_QUALITY_GATE = "DATA_QUALITY_GATE"
REASON_NO_POSITIVE_SIZE = "RISK_CAPACITY_NO_POSITIVE_SIZE"
REASON_EXPOSURE_ABOVE_MAXIMUM = "RISK_CAPACITY_ABOVE_MAXIMUM"
REASON_NO_MANAGEMENT_ACTION = "NO_MANAGEMENT_ACTION"
REASON_HOLD_INCOMPLETE = "HOLD_INCOMPLETE"
REASON_UNRESOLVED = "ENTRY_INPUT_UNRESOLVED"

REASON_RULEBOOK_24_NO_ADDING = "RULEBOOK_24_NO_ADDING_ENFORCED"
REASON_RULEBOOK_24_FLAG_UNKNOWN = "RULEBOOK_24_FLAG_STATE_UNKNOWN"
REASON_ADD_DATA_QUALITY_GATE = "ADD_DATA_QUALITY_GATE"
REASON_ADD_SUPPRESSED_BY_EXIT = "ADD_SUPPRESSED_BY_EXIT"
REASON_ADD_SUPPRESSED_BY_TRIM = "ADD_SUPPRESSED_BY_TRIM"
REASON_ADD_NO_FURTHER_TRANCHE = "ADD_NO_FURTHER_TRANCHE"
REASON_ADD_PENDING_TRAIL = "ADD_PENDING_TRAIL"
REASON_TRAIL_DEFERRED_BY_EXIT = "TRAIL_DEFERRED_BY_EXIT"
REASON_TRAIL_DEFERRED_BY_TRIM = "TRAIL_DEFERRED_BY_TRIM"
REASON_TRIM_SUPPRESSED_BY_EXIT = "TRIM_SUPPRESSED_BY_EXIT"

FOLLOWUP_ADD_EMITTED = "ADD_EMITTED"
FOLLOWUP_ADD_DROPPED = "ADD_DROPPED"
DROP_SUPERSEDED_BY_DECISION = "ADD_SUPERSEDED_BY_DECISION"
DROP_POSITION_CLOSED = "ADD_POSITION_CLOSED"
DROP_POSITION_CHANGED = "ADD_POSITION_CHANGED"
DROP_TRAIL_NOT_APPLIED = "ADD_TRAIL_NOT_APPLIED"
DROP_RISK_EXCEEDED_AT_CALLBACK = "ADD_RISK_AT_STOP_EXCEEDED_AT_CALLBACK"
DROP_RISK_RECHECK_INCOMPLETE = "ADD_RISK_RECHECK_INCOMPLETE"

_DAY = timedelta(days=1)
_HOUR = timedelta(hours=1)


class CompositionRefused(ValueError):
    """A daily composition R1 refuses to make."""


# ---------------------------------------------------------------------------
# Serialization
# ---------------------------------------------------------------------------


def _jsonable(value: Any) -> Any:
    kind = type(value)
    if value is None or kind is str or kind is bool or kind is int:
        return value
    if kind is Decimal:
        if not value.is_finite():
            raise CompositionRefused("a non-finite Decimal has no record form")
        return format(value, "f")
    if kind is datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise CompositionRefused("a naive datetime has no record form")
        return value.astimezone(UTC).isoformat()
    if kind is dict:
        return {str(key): _jsonable(item) for key, item in value.items()}
    if kind is list or kind is tuple:
        return [_jsonable(item) for item in value]
    if isinstance(value, bool) or isinstance(value, int) or isinstance(value, str):
        return value
    if isinstance(value, Decimal):
        return _jsonable(Decimal(value))
    if isinstance(value, datetime):
        return _jsonable(value.astimezone(UTC))
    if isinstance(value, date):
        return value.isoformat()
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        if hasattr(value, "as_record"):
            return _jsonable(value.as_record())
        return _jsonable(dataclasses.asdict(value))
    if isinstance(value, Mapping):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (set, frozenset)):
        return sorted((_jsonable(item) for item in value), key=lambda item: json.dumps(item, sort_keys=True))
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    if isinstance(value, float):
        return repr(value)
    raise CompositionRefused(f"{type(value).__name__} has no record form")


@D.pinned
def canonical_json(value: Any) -> str:
    return json.dumps(_jsonable(value), sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


@D.pinned
def digest(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("ascii")).hexdigest()


@D.pinned
def sealed(payload: Mapping[str, Any]) -> dict[str, Any]:
    body = json.loads(canonical_json(payload))
    if DIGEST_FIELD in body:
        raise CompositionRefused("a payload cannot carry its own digest")
    return {**body, DIGEST_FIELD: digest(body)}


def _bar_record(bar: OhlcvBar) -> dict[str, Any]:
    """An owner bar's fields, as its ``as_record`` states them, without revalidation."""

    return {
        "close": bar.close,
        "exchange": bar.exchange,
        "high": bar.high,
        "ingested_at": bar.ingested_at,
        "low": bar.low,
        "open": bar.open,
        "provider": bar.provider,
        "symbol": bar.symbol,
        "timeframe": bar.timeframe,
        "timestamp": bar.timestamp,
        "volume": bar.volume,
    }


def _summary(result: Any) -> dict[str, Any]:
    return {
        "complete": bool(getattr(result, "complete", True)),
        "feature_id": getattr(result, "feature_id", None),
        "reason_codes": list(getattr(result, "reason_codes", ()) or ()),
    }


def _utc(value: Any, name: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise CompositionRefused(f"{name} must be a timezone-aware datetime")
    return value.astimezone(UTC)


@D.pinned
def is_daily_decision_instant(instant: datetime) -> bool:
    """A daily decision runs five minutes after the UTC day closes (R2-5)."""

    moment = _utc(instant, "instant")
    return (moment.hour, moment.minute, moment.second, moment.microsecond) == (0, 5, 0, 0)


def _day_close(decision_time: datetime) -> datetime:
    return decision_time - _v1.DECISION_DELAY


# ---------------------------------------------------------------------------
# The inputs (RR3: every owner input has a named producer)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class EtfPublicationDay:
    """One US publication day's ETF windows, as the flow owner computed them."""

    observation_date: date
    five_day: EtfFlowFeatureResult | None
    twenty_day: EtfFlowFeatureResult | None


_IMMUTABLE_SCALARS = (str, int, bool, Decimal, date, datetime, type(None))


def _utc_instant(value: datetime) -> datetime:
    """A timestamp on the immutable UTC singleton: a caller's own ``tzinfo`` object could
    change its offset after the digest (S3R2-2)."""

    if value.tzinfo is None or value.utcoffset() is None:
        raise CompositionRefused("an input holds a naive datetime")
    return value if value.tzinfo is UTC else value.astimezone(UTC)


def _immutable_value(value: Any) -> Any:
    if isinstance(value, datetime):
        return _utc_instant(value)
    if isinstance(value, _IMMUTABLE_SCALARS):
        return value
    if isinstance(value, (list, tuple)):
        return tuple(_immutable_value(item) for item in value)
    raise CompositionRefused(f"an input holds a {type(value).__name__}, which can change under its digest")


def _immutable_row(row: Any, kind: type) -> Any:
    """An exact-type frozen owner record whose every field is immutable, rebuilt with
    tuples where a caller passed lists (S3R1-3)."""

    if type(row) is not kind:
        raise CompositionRefused(f"{kind.__name__} records only")
    changes = {}
    for item in dataclasses.fields(row):
        value = getattr(row, item.name)
        frozen = _immutable_value(value)
        if frozen is not value:
            changes[item.name] = frozen
    return dataclasses.replace(row, **changes) if changes else row


_SHARED_ROW_TYPES = {
    "funding_rates": FundingRate,
    "futures_basis": FuturesBasis,
    "open_interest": OpenInterest,
    "perp_volumes": PerpVolume,
    "market_caps": MarketCapObservation,
    "cvd_observations": CvdObservation,
    "spot_bars": OhlcvBar,
}


@dataclass(frozen=True)
class SharedInputs:
    """The exogenous inputs, byte-identical in both tracks (V1's shared-input rule).

    Each family's producer: funding, basis, open interest and perp volume are the
    derivatives selector's rows (stage 4); market caps are V1's market-cap
    selector's observations; CVD is V1's contiguous-window selection; the ETF days
    are the window adapter's results (stage 4), newest first, the first being the
    schedule endpoint D; the liquidation percentile is stage 2's fixed-origin
    record; the Bitstamp hourly volume (Q36) and spot bars (Q38) are the provider
    hours the decision's receipt admits; the reference availability is each
    role's decision bar at its origin.
    """

    decision_time: datetime
    funding_rates: tuple[FundingRate, ...] = ()
    futures_basis: tuple[FuturesBasis, ...] = ()
    open_interest: tuple[OpenInterest, ...] = ()
    perp_volumes: tuple[PerpVolume, ...] = ()
    market_caps: tuple[MarketCapObservation, ...] = ()
    cvd_observations: tuple[CvdObservation, ...] = ()
    etf_days: tuple[EtfPublicationDay, ...] = ()
    liquidation_percentile: Mapping[str, Any] | str | None = None  # held as canonical JSON text
    bitstamp_hourly_volume: tuple[tuple[datetime, Decimal], ...] = ()
    spot_bars: tuple[OhlcvBar, ...] = ()
    reference_available: tuple[tuple[str, bool], ...] = ()

    @D.pinned
    def __post_init__(self) -> None:
        decision = _utc(self.decision_time, "decision_time")
        if not is_daily_decision_instant(decision):
            raise CompositionRefused("shared inputs belong to a daily decision instant")
        object.__setattr__(self, "decision_time", decision)
        # S3-4: nothing a caller holds can change these inputs after their digest: every
        # family is a tuple of frozen owner records, and stage 2's mapping is held as text
        for name, kind in _SHARED_ROW_TYPES.items():
            try:
                rows = tuple(_immutable_row(row, kind) for row in getattr(self, name))
            except CompositionRefused as exc:
                raise CompositionRefused(f"{name}: {exc}") from exc
            object.__setattr__(self, name, rows)
        days = []
        for day in tuple(self.etf_days):
            if type(day) is not EtfPublicationDay or not isinstance(day.observation_date, date) or isinstance(day.observation_date, datetime):
                raise CompositionRefused("ETF days are EtfPublicationDay records")
            windows = [None if window is None else _immutable_row(window, EtfFlowFeatureResult) for window in (day.five_day, day.twenty_day)]
            days.append(EtfPublicationDay(day.observation_date, *windows))
        days = tuple(days)
        object.__setattr__(self, "etf_days", days)
        dates = [day.observation_date for day in days]
        if any(newer <= older for newer, older in zip(dates, dates[1:])):
            raise CompositionRefused("ETF publication days run newest first, one each")
        liquidation = self.liquidation_percentile
        if liquidation is not None:
            if isinstance(liquidation, str):
                text = liquidation
            elif isinstance(liquidation, Mapping):
                text = canonical_json(dict(liquidation))
            else:
                raise CompositionRefused("the liquidation percentile is stage 2's record")
            if not isinstance(json.loads(text), dict):
                raise CompositionRefused("the liquidation percentile is stage 2's record")
            object.__setattr__(self, "liquidation_percentile", text)
        available = tuple((role, value) for role, value in self.reference_available)
        if sorted(role for role, _ in available) != sorted(_v1.REFERENCE_ROLES) or any(type(value) is not bool for _, value in available):
            raise CompositionRefused("reference availability names both roles")
        object.__setattr__(self, "reference_available", available)
        volumes = tuple((_utc_instant(hour), value) for hour, value in self.bitstamp_hourly_volume)
        hours = [hour for hour, _ in volumes]
        if len(set(hours)) != len(hours) or hours != sorted(hours) or any(type(value) is not Decimal for _, value in volumes):
            raise CompositionRefused("Bitstamp hourly volume runs oldest first, one Decimal per hour")
        object.__setattr__(self, "bitstamp_hourly_volume", volumes)
        # Q44: one perp-volume timeframe per plan, and Q38's spot side at that timeframe
        perp = {row.timeframe for row in self.perp_volumes}
        if len(perp) > 1:
            raise CompositionRefused("the perp-volume rows mix timeframes; the plan names exactly one (Q44)")
        spot = {bar.timeframe for bar in self.spot_bars}
        if perp and spot and spot != perp:
            raise CompositionRefused("SPOT_DOMINANCE's spot bars are at the perp-volume rows' timeframe (Q38)")

    @property
    def liquidation_record(self) -> dict[str, Any] | None:
        """A fresh copy of stage 2's percentile record."""

        return None if self.liquidation_percentile is None else json.loads(self.liquidation_percentile)

    @D.pinned
    def as_record(self) -> dict[str, Any]:
        return sealed(
            {
                "bitstamp_hourly_volume": [[hour, value] for hour, value in self.bitstamp_hourly_volume],
                "cvd_observations": [item.as_record() for item in self.cvd_observations],
                "decision_time": self.decision_time,
                "etf_days": [
                    {
                        "five_day": day.five_day.as_record() if day.five_day is not None else None,
                        "observation_date": day.observation_date,
                        "twenty_day": day.twenty_day.as_record() if day.twenty_day is not None else None,
                    }
                    for day in self.etf_days
                ],
                "funding_rates": [row.as_record() for row in self.funding_rates],
                "futures_basis": [row.as_record() for row in self.futures_basis],
                "liquidation_percentile": self.liquidation_record,
                "market_caps": [row.as_record() for row in self.market_caps],
                "open_interest": [row.as_record() for row in self.open_interest],
                "perp_volumes": [row.as_record() for row in self.perp_volumes],
                "reference_available": dict(self.reference_available),
                "schema_version": INPUTS_RECORD_VERSION,
                "spot_bars": [_bar_record(bar) for bar in self.spot_bars],
            }
        )

    @functools.cached_property
    def sha256(self) -> str:
        return self.as_record()[DIGEST_FIELD]


@dataclass(frozen=True)
class TrackInputs:
    """One track's reference price inputs at a daily decision.

    ``decision_bar`` is the engine bar of the hour closing at the day's close,
    fixed at its own hourly decision (this instant) and presented on the close
    clock (Q42); ``P_t`` is its close.
    ``quality_hours`` are the last completed UTC day's reference hours as this
    decision's receipt admits them (Q13). The sessions are the fixed derivations
    whose origin is at or before the decision, oldest first (RR6).
    """

    role: str
    decision_time: datetime
    decision_bar: OhlcvBar
    quality_hours: tuple[OhlcvBar, ...]
    daily: tuple[OhlcvBar, ...]
    weekly: tuple[OhlcvBar, ...]
    monthly: tuple[OhlcvBar, ...]

    @D.pinned
    def __post_init__(self) -> None:
        object.__setattr__(self, "decision_time", _utc(self.decision_time, "decision_time"))
        for name in ("quality_hours", "daily", "weekly", "monthly"):
            bars = tuple(_immutable_row(bar, OhlcvBar) for bar in getattr(self, name))
            object.__setattr__(self, name, bars)
        object.__setattr__(self, "decision_bar", _immutable_row(self.decision_bar, OhlcvBar))
        decision = _utc(self.decision_time, "decision_time")
        if not is_daily_decision_instant(decision):
            raise CompositionRefused("track inputs belong to a daily decision instant")
        if self.role not in _v1.REFERENCE_ROLES:
            raise CompositionRefused(f"a track's role is one of {_v1.REFERENCE_ROLES}")
        bar = self.decision_bar
        if bar.timeframe != "1h" or bar.timestamp != _day_close(decision) - _HOUR or bar.ingested_at != _day_close(decision):
            raise CompositionRefused("the decision bar is the day's last hour, fixed at this decision, on the close clock")
        for name, bars, timeframe in (("daily", self.daily, "1d"), ("weekly", self.weekly, "1w"), ("monthly", self.monthly, "1mo")):
            stamps = [item.timestamp for item in bars]
            if stamps != sorted(set(stamps)) or any(item.timeframe != timeframe for item in bars):
                raise CompositionRefused(f"the {name} sessions run oldest first, one per session")
            if any(max(next_bar_timestamp(item.timestamp, timeframe), item.ingested_at) > decision for item in bars):
                raise CompositionRefused(f"a {name} session is not visible at the decision")
        start = _day_close(decision) - _DAY
        if any(not start <= item.timestamp < _day_close(decision) or item.timeframe != "1h" for item in self.quality_hours):
            raise CompositionRefused("the quality hours are the last completed UTC day's")

    @D.pinned
    def as_record(self) -> dict[str, Any]:
        return sealed(
            {
                "daily": [_bar_record(bar) for bar in self.daily],
                "decision_bar": _bar_record(self.decision_bar),
                "decision_time": self.decision_time,
                "monthly": [_bar_record(bar) for bar in self.monthly],
                "quality_hours": [_bar_record(bar) for bar in self.quality_hours],
                "role": self.role,
                "schema_version": INPUTS_RECORD_VERSION,
                "weekly": [_bar_record(bar) for bar in self.weekly],
            }
        )

    @functools.cached_property
    def sha256(self) -> str:
        return self.as_record()[DIGEST_FIELD]


@dataclass(frozen=True)
class ArmedEntry:
    """The ARM_ENTRY decision a position came from: ``K_entry`` and the engine's size."""

    source_id: str
    decision_time: datetime
    entry_regime: str | None
    risk_budget: Any
    position_size: Any


@dataclass(frozen=True)
class PreSlotState:
    """The track's state before the slot, from its recomputed chronology (RR3, R2-4).

    ``nav`` and ``lifecycle`` are the engine's at the decision bar's close. The
    histories are earlier decisions' outputs fixed at their own decisions (RR6):
    keyed by daily decision instant, an absent instant is unknown.
    """

    nav: Decimal
    lifecycle: PositionLifecycle
    previous_smoothed_regime: Decimal | None = None
    capitulation_flags: Mapping[datetime, bool | None] = field(default_factory=dict)
    funding_health: Mapping[datetime, Decimal | None] = field(default_factory=dict)
    oi_health: Mapping[datetime, Decimal | None] = field(default_factory=dict)
    prior_flow: Any | None = None
    armed: Mapping[str, ArmedEntry] = field(default_factory=dict)

    @D.pinned
    def as_record(self) -> dict[str, Any]:
        return sealed(
            {
                "armed": {
                    key: {
                        "decision_time": item.decision_time,
                        "entry_regime": item.entry_regime,
                        "position_size": item.position_size.as_record(),
                        "risk_budget": item.risk_budget.as_record(),
                        "source_id": item.source_id,
                    }
                    for key, item in sorted(self.armed.items())
                },
                "capitulation_flags": {_jsonable(k): v for k, v in sorted(self.capitulation_flags.items())},
                "funding_health": {_jsonable(k): v for k, v in sorted(self.funding_health.items())},
                "lifecycle": self.lifecycle.as_record(),
                "nav": self.nav,
                "oi_health": {_jsonable(k): v for k, v in sorted(self.oi_health.items())},
                "previous_smoothed_regime": self.previous_smoothed_regime,
                "prior_flow": self.prior_flow.as_record() if self.prior_flow is not None else None,
                "schema_version": INPUTS_RECORD_VERSION,
            }
        )


@dataclass(frozen=True)
class PendingAdd:
    """An ADD held for its TRAIL (Q14, R4-3)."""

    decision_time: datetime
    intent: BacktestIntent
    trail_eligible_bar: datetime
    stop_price: Decimal
    opened_at: datetime | None
    quantity: Decimal
    armed: ArmedEntry


@dataclass(frozen=True)
class DailyDecision:
    """One sealed decision record, its engine intent, and what later decisions read."""

    record: dict[str, Any]
    intent: BacktestIntent | None
    pending_add: PendingAdd | None
    capitulation_flag: bool | None
    funding_health: Decimal | None
    oi_health: Decimal | None
    flow: Any
    smoothed_regime: Decimal | None
    armed: ArmedEntry | None
    # a TRAIL's owner inputs, so the hand-off can stamp it at the engine's queue time (Q42)
    trail_inputs: tuple[Any, Any, Decimal] | None = None


# ---------------------------------------------------------------------------
# The uniform rules (Q35, CHAMPION_COMPLETION_SPEC_V1 section 2)
# ---------------------------------------------------------------------------


@D.pinned
def uniform_zscore(series: Sequence[Decimal | None], *, input_id: str) -> tuple[Decimal | None, str | None]:
    """``UNIFORM_ZSCORE_V1``: the last 20 defined prior native observations, minimum 20,
    population SD, an exactly constant history refused before any float conversion."""

    if not series or series[-1] is None:
        return None, f"{input_id}_INPUT_MISSING"
    current = series[-1]
    history = tuple(value for value in series[:-1] if value is not None)[-UNIFORM_ZSCORE_WINDOW_OBSERVATIONS:]
    if len(history) < UNIFORM_ZSCORE_MIN_OBSERVATIONS:
        return None, f"{input_id}_INSUFFICIENT_HISTORY"
    if all(value == history[0] for value in history):
        return None, f"{input_id}_ZERO_VARIANCE"
    value = rolling_zscore((*history, current), window=len(history), min_periods=UNIFORM_ZSCORE_MIN_OBSERVATIONS, sample=False)[-1]
    if value is None:
        return None, f"{input_id}_ZERO_VARIANCE"
    return value, None


@D.pinned
def uniform_percentile(observations: Sequence[tuple[datetime, Decimal | None]], *, input_id: str) -> tuple[Decimal | None, str | None]:
    """``UNIFORM_PERCENTILE_V1``: history selected by time in ``[D - 730 days, D)``, at
    least 365 defined observations, then the owner's helper."""

    when, current = observations[-1]
    if current is None:
        return None, f"{input_id}_INPUT_MISSING"
    start = when - timedelta(days=UNIFORM_PERCENTILE_WINDOW_DAYS)
    history = tuple(value for moment, value in observations[:-1] if start <= moment < when and value is not None)
    if len(history) < UNIFORM_PERCENTILE_MIN_OBSERVATIONS:
        return None, f"{input_id}_INSUFFICIENT_HISTORY"
    value = rolling_percentile((*history, current), window=len(history), min_periods=UNIFORM_PERCENTILE_MIN_OBSERVATIONS)[-1]
    return value, (None if value is not None else f"{input_id}_INPUT_MISSING")


# ---------------------------------------------------------------------------
# SETUP_DETECTOR_EVALUABLE_V1 (R6-2, Q20, Q25)
# ---------------------------------------------------------------------------


@D.pinned
def detector_missing_inputs(result: Any) -> tuple[str, ...]:
    return tuple(
        sorted(item.name for item in dataclasses.fields(result.inputs) if getattr(result.inputs, item.name) is None)
    )


@D.pinned
def ratio_resolved_without_value(geometry_item: Mapping[str, Any]) -> bool:
    """Q41: a setup's missing ``risk_reward`` is a resolved geometry outcome when its
    reward owner is complete with no ratio (no reward reference, or an invalid
    risk: the owner's own filter failure), or when its stop is missing for a
    geometry cause, none of RBT-004 ruling 4's data causes."""

    reward, stop = geometry_item["reward_risk"], geometry_item["stop"]
    if reward.complete and reward.reward_risk is None:
        return True
    if not stop.complete:
        codes = {code for key in ("invalidation", "buffer", "stop") for code in geometry_item[key].reason_codes}
        return not codes & _STOP_DATA_CAUSES
    return False


def _incompleteness_codes(result: Any) -> set[str]:
    """The owner's own completeness markers: a detector is incomplete exactly when it
    reports an ``_INPUT_MISSING`` or a ``_HISTORY_INSUFFICIENT`` code."""

    return {code for code in result.reason_codes if code.endswith("_INPUT_MISSING") or code.endswith("_HISTORY_INSUFFICIENT")}


@D.pinned
def detector_evaluable(result: Any, *, ratio_resolved: bool = False) -> bool:
    """``SETUP_DETECTOR_EVALUABLE_V1``. A detector is evaluable when its owner result is
    complete, or when its only incompleteness is its own ``_INPUT_MISSING`` and the
    only missing inputs are the bearish detector's two inert flags (Q20), a
    capitulation time made inapplicable by a resolved ``False`` flag, a confirmation
    time made inapplicable by a resolved ``False`` confirmation (Q25), or a
    ``risk_reward`` its geometry resolved without a value (Q41). A short or partly
    unknown history is never admitted (S3-5). Its state is then the owner's,
    ``NOT_DETECTED``."""

    if result.complete:
        return True
    codes = _incompleteness_codes(result)
    if len(codes) != 1 or not next(iter(codes)).endswith("_INPUT_MISSING"):
        return False
    missing = set(detector_missing_inputs(result))
    allowed: set[str] = set()
    if result.setup == BEARISH_DISTRIBUTION_SETUP:
        allowed |= _INERT_BEARISH_INPUTS
    if result.setup == CAPITULATION_REVERSAL_SETUP:
        if result.inputs.capitulation_flagged is False:
            allowed.add("capitulation_detected_at")
        if result.inputs.confirmation_triggered is False:
            allowed.add("confirmation_at")
    if ratio_resolved:
        allowed.add("risk_reward")
    return bool(missing) and missing <= allowed


@D.pinned
def capitulation_episode(
    flags: Mapping[datetime, bool | None], decision_time: datetime, current: bool | None, *, lag_days: int
) -> tuple[bool | None, datetime | None]:
    """Q27, R7-3, R8-3: ``(capitulation_flagged, capitulation_detected_at)`` over the
    ``lag_days + 1`` scheduled daily cutoffs from ``t - lag_days`` through ``t``.

    A flag in the window is flagged; the episode starts at the first day of the
    consecutive flagged run ending at the latest flag, the walk continuing before
    the window while days stay flagged; an unknown day just before the run gives
    no start (``None``). With no flag, a fully known window is ``False``, otherwise
    unknown. A day with no daily decision, or an incomplete flag, is unknown.
    """

    states = dict(flags)
    states[decision_time] = current
    window = [decision_time - days_back * _DAY for days_back in range(lag_days, -1, -1)]
    flagged = [instant for instant in window if states.get(instant) is True]
    if not flagged:
        return (None if any(states.get(instant) is None for instant in window) else False), None
    start = flagged[-1]
    while states.get(start - _DAY) is True:
        start -= _DAY
    if states.get(start - _DAY) is None:
        return True, None
    return True, start


@D.pinned
def detector_state(result: Any) -> str:
    return DETECTED if result.detected else NOT_DETECTED


# ---------------------------------------------------------------------------
# The decision run (R2-3)
# ---------------------------------------------------------------------------


class _DailyRun:
    @D.pinned
    def __init__(
        self,
        track: TrackInputs,
        shared: SharedInputs,
        state: PreSlotState,
        config: StrategyConfig,
        rv20_cache: dict[tuple[Any, ...], Any] | None = None,
    ) -> None:
        if not isinstance(track, TrackInputs) or not isinstance(shared, SharedInputs) or not isinstance(state, PreSlotState):
            raise CompositionRefused("a composition takes TrackInputs, SharedInputs and PreSlotState")
        if not isinstance(config, StrategyConfig):
            raise CompositionRefused("a composition takes the frozen StrategyConfig")
        if track.decision_time != shared.decision_time:
            raise CompositionRefused("the track and shared inputs belong to one decision")
        self.track = track
        self.shared = shared
        self.state = state
        self.config = config
        self.metadata = dict(config.run_metadata())
        self.t = _utc(track.decision_time, "decision_time")
        self.role = track.role
        self.price = track.decision_bar.close
        self.daily = track.daily
        self.weekly = track.weekly
        self.monthly = track.monthly
        self.results: dict[str, Any] = {}
        self.causes: dict[str, list[str]] = {}
        self.guard_refusals: list[dict[str, Any]] = []
        self.features: dict[str, Decimal | None] = {name: None for name in FEATURE_NAMES}
        # RV_20 at an earlier session is a pure function of the fixed sessions up to
        # it (RR6), so one track's chronology may share it between its decisions
        self.rv20_memo: dict[tuple[Any, ...], Any] = rv20_cache if rv20_cache is not None else {}

    def _keep(self, label: str, result: Any) -> Any:
        self.results[label] = result
        return result

    def _cause(self, component: str, code: str) -> None:
        self.causes.setdefault(component, [])
        if code not in self.causes[component]:
            self.causes[component].append(code)

    # -- run ------------------------------------------------------------------------

    @D.pinned
    def run(self) -> DailyDecision:
        self.quality = self._data_quality()
        trend = self._trend()
        flow = self._flow()
        positioning = self._positioning()
        volatility = self._volatility()
        regime = self._regime(trend, flow, volatility, positioning)
        flags = self._flags()
        geometry = self._geometry()
        self.ratio_resolved = {setup: ratio_resolved_without_value(geometry["per_setup"][setup]) for setup in SETUPS}
        structure = self._structure(geometry)
        conviction = self._keep(
            "entry_conviction",
            calculate_entry_conviction(
                EntryConvictionInput(
                    trend_score=trend,
                    flow_score=flow,
                    positioning_score=positioning,
                    volatility_score=volatility,
                    structure_score=structure,
                ),
                strategy_config=self.config,
            ),
        )
        bucket = self._keep("entry_action", classify_entry_action(conviction.score, strategy_config=self.config))
        components = dict(zip(COMPONENT_NAMES, (trend, flow, positioning, volatility, structure)))
        self.features.update(
            {
                "TREND_SCORE": trend,
                "FLOW_SCORE": flow,
                "POSITIONING_SCORE": positioning,
                "VOLATILITY_SCORE": volatility,
                "STRUCTURE_SCORE": structure,
            }
        )
        setups = self._setups(geometry, structure, conviction)
        selection = self._selection(setups)
        sizing = self._sizing(selection, geometry, conviction)
        gates = self._gates(selection, geometry, setups)
        permission = self._permission(setups, selection, conviction, bucket, regime, geometry, gates, sizing)
        open_position = self.state.lifecycle.quantity > 0
        management = None
        pending_add = None
        if open_position:
            management, intent, pending_add = _ManagementRun(self).run()
            envelope = management["envelope"]
        else:
            envelope, intent = self._entry_envelope(permission, components, geometry, selection, conviction, bucket)
        armed = None
        if intent is not None and intent.action == ARM_ENTRY_ACTION:
            armed = ArmedEntry(
                source_id=intent.source_id,
                decision_time=self.t,
                entry_regime=regime["classification"] if regime["complete"] else None,
                risk_budget=sizing["budget"],
                position_size=sizing["size"],
            )
        record = sealed(
            {
                "components": components,
                "composition_version": COMPOSITION_VERSION,
                "causes": {key: list(value) for key, value in sorted(self.causes.items())},
                "data_quality": self.quality_record,
                "decision_bar": self.track.decision_bar.as_record(),
                "decision_time": self.t,
                "entry_action": {"bucket": bucket.action, "complete": bucket.complete, "score": conviction.score},
                "envelope": envelope,
                "features": self.features,
                "flags": flags,
                "gates": gates["record"],
                "geometry": geometry["record"],
                "guard_refusals": self.guard_refusals,
                "intent": intent.as_record() if intent is not None else None,
                "management": management["record"] if management is not None else None,
                "owner_results": {label: _summary(result) for label, result in sorted(self.results.items())},
                "pending_add": pending_add.intent.as_record() if pending_add is not None else None,
                "permission": permission,
                "pre_slot_state_sha256": self.state.as_record()[DIGEST_FIELD],
                "price": self.price,
                "regime": regime,
                "role": self.role,
                "schema_version": DECISION_RECORD_VERSION,
                "selection": selection["record"],
                "setups": {
                    setup: {
                        "evaluable": detector_evaluable(result, ratio_resolved=self.ratio_resolved[setup]),
                        "ratio_resolved_without_value": self.ratio_resolved[setup],
                        "missing_inputs": list(detector_missing_inputs(result)),
                        "record": result.as_record(),
                        "state": detector_state(result),
                    }
                    for setup, result in setups.items()
                },
                "shared_inputs_sha256": self.shared.sha256,
                "sizing": sizing["record"],
                # the resolved strategy configuration, a shared exogenous input (V1, S5A-R1-2)
                "strategy_config_sha256": digest(self.config),
                "track_inputs_sha256": self.track.sha256,
            }
        )
        return DailyDecision(
            record=record,
            intent=intent,
            pending_add=pending_add,
            capitulation_flag=self.capitulation_now,
            funding_health=self.funding_score,
            oi_health=self.growth_score,
            flow=self.flow_result,
            smoothed_regime=regime["smoothed_score"],
            armed=armed,
            trail_inputs=management.get("trail_inputs") if management is not None else None,
        )

    # -- data quality (RBT-004 ruling 3, adapted to R2-5: the last completed UTC day) --

    def _data_quality(self) -> dict[str, Any]:
        end = _day_close(self.t)
        start = end - _DAY
        ohlcv = validate_ohlcv_quality(self.track.quality_hours, start=start, end=end - _HOUR, timeframe="1h", as_of=self.t)
        rows = tuple(
            row
            for family in (self.shared.funding_rates, self.shared.open_interest, self.shared.perp_volumes)
            for row in family
            if row.available_at <= self.t and start < row.observation_time <= end
        )
        derivatives = validate_derivatives_quality(rows, as_of=self.t)
        self.quality_failures = failures_from_quality_reports({"ohlcv_1h": ohlcv, "derivatives": derivatives})
        self.quality_record = {
            "data_quality_fail": bool(self.quality_failures),
            "failures": [
                {"reason_codes": list(failure.reason_codes), "source_component": failure.source_component}
                for failure in self.quality_failures
            ],
            "window_end": end,
            "window_start": start,
        }
        return self.quality_record

    # -- trend ------------------------------------------------------------------------

    def _trend(self) -> Decimal | None:
        m4 = four_week_momentum_from_daily_bars(self.daily)
        m12 = twelve_week_momentum_from_daily_bars(self.daily)
        d20 = twenty_week_ma_distance_from_weekly_bars(self.weekly)
        h52 = fifty_two_week_high_distance_from_weekly_bars(self.weekly)
        structure = classify_weekly_structure_from_weekly_bars(self.weekly)
        self.high_distance = h52[-1] if h52 else None
        self.features.update(
            {
                "MOMENTUM_4W": m4[-1] if m4 else None,
                "MOMENTUM_12W": m12[-1] if m12 else None,
                "MA_DISTANCE_20W": d20[-1] if d20 else None,
                "HIGH_DISTANCE_52W": self.high_distance,
            }
        )
        values: dict[str, Decimal | None] = {}
        for input_id, series in (("TREND_Z_M4", m4), ("TREND_Z_M12", m12), ("TREND_Z_20W", d20), ("TREND_Z_52H", h52)):
            values[input_id], cause = uniform_zscore(series, input_id=input_id)
            if cause is not None:
                self._cause("trend", cause)
        self.trend_z = values
        structure_score = structure[-1].raw_score if structure and structure[-1] is not None else None
        if structure_score is None:
            self._cause("trend", "WEEKLY_STRUCTURE_INSUFFICIENT_HISTORY")
        if any(value is None for value in values.values()) or structure_score is None:
            return None  # TrendScoreInput has no None path; never zero-filled
        result = self._keep(
            "trend_score",
            calculate_trend_score(
                TrendScoreInput(
                    z_m4=values["TREND_Z_M4"],
                    z_m12=values["TREND_Z_M12"],
                    z_20w=values["TREND_Z_20W"],
                    structure_score=structure_score,
                    z_52h=values["TREND_Z_52H"],
                )
            ),
        )
        return result.score

    # -- flow: core ETF (Q37); CVD_SPREAD and SPOT_DOMINANCE recorded ----------------

    def _flow(self) -> Decimal | None:
        cvd = self._keep("cvd_spread", spot_perp_cvd_spread(self.shared.cvd_observations, as_of=self.t))
        self.features["CVD_SPREAD"] = cvd.cvd_spread
        participation = self._keep(
            "spot_perp_participation",
            spot_perp_participation_from_rows(self.shared.spot_bars, self.shared.perp_volumes, as_of=self.t),
        )
        self.features["SPOT_DOMINANCE"] = participation.spot_dominance
        z_values = self._flow_zscores()
        self.flow_z = z_values
        result = self._keep(
            "flow_score",
            calculate_flow_score(
                FlowScoreInput(
                    etf_norm_5_zscore=z_values["FLOW_Z_ETF_NORM_5D"],
                    etf_norm_20_zscore=z_values["FLOW_Z_ETF_NORM_20D"],
                    flow_accel_zscore=z_values["FLOW_Z_FLOW_ACCEL"],
                    cvd_spread_zscore=None,  # Q37: no z window exists for the P1 inputs
                    spot_dominance_zscore=None,
                ),
                core_weights=dict(self.config.scoring_weights.core_flow),
                full_weights=dict(self.config.scoring_weights.full_flow),
                config_metadata=self.metadata,
            ),
        )
        self.flow_result = result
        return result.score if result.complete else None

    def _flow_zscores(self) -> dict[str, Decimal | None]:
        days = self.shared.etf_days
        improving = int(self.config.setup_requirements.bullish_reset["flow_accel_improving_days"])
        series: dict[str, list[Decimal | None]] = {"5": [], "20": [], "accel": []}
        native_accel: list[Decimal | None] = []
        for index, day in enumerate(days):
            five, twenty = day.five_day, day.twenty_day
            n5 = five.normalized_flow if five is not None and five.complete else None
            n20 = twenty.normalized_flow if twenty is not None and twenty.complete else None
            accel_value = None
            if five is not None and twenty is not None:
                accel = etf_flow_acceleration(five, twenty)
                if index == 0:
                    self._keep("etf_flow_acceleration", accel)
                accel_value = accel.acceleration if accel.complete else None
            if index == 0:
                if five is not None:
                    self._keep("etf_flow_5d", five)
                if twenty is not None:
                    self._keep("etf_flow_20d", twenty)
                self.features.update({"ETF_NORM_5D": n5, "ETF_NORM_20D": n20, "FLOW_ACCEL": accel_value})
            for key, value in (("5", n5), ("20", n20), ("accel", accel_value)):
                series[key].append(value)
            if len(native_accel) <= improving:
                native_accel.append(accel_value)
        # chronological: prior publication days, then D (RBT-004 ruling 7, native cadence)
        self.flow_accel_native = tuple(reversed(native_accel))
        z_values: dict[str, Decimal | None] = {}
        for input_id, key in (("FLOW_Z_ETF_NORM_5D", "5"), ("FLOW_Z_ETF_NORM_20D", "20"), ("FLOW_Z_FLOW_ACCEL", "accel")):
            chronological = tuple(reversed(series[key]))
            z_values[input_id], cause = uniform_zscore(chronological, input_id=input_id)
            if cause is not None:
                self._cause("flow", cause)
        return z_values

    # -- positioning and the three zero-variance guards (Q35) --------------------------

    def _visible(self, rows: Sequence[Any]) -> tuple[Any, ...]:
        return tuple(row for row in rows if row.available_at <= self.t)

    def _owner_visible(self, rows: Sequence[Any], unit: str | None = None) -> tuple[Any, ...]:
        return tuple(
            row
            for row in rows
            if (unit is None or row.open_interest_unit == unit)
            and row.as_record()["available_at"] <= self.t
            and row.as_record()["observation_time"] <= self.t
        )

    def _positioning(self) -> Decimal | None:
        funding_rows = self._visible(self.shared.funding_rates)
        basis_rows = self._visible(self.shared.futures_basis)
        oi_rows = self._visible(self.shared.open_interest)
        caps = tuple(cap for cap in self.shared.market_caps if cap.available_at <= self.t)
        funding = self._keep("funding_health", funding_health(funding_rows, as_of=self.t))
        basis = self._keep("futures_basis_health", futures_basis_health(basis_rows, as_of=self.t))
        growth = self._keep(
            "open_interest_growth_health",
            open_interest_growth_health(oi_rows, as_of=self.t, open_interest_unit=OPEN_INTEREST_UNIT),
        )
        intensity = self._keep(
            "open_interest_intensity",
            open_interest_intensity(oi_rows, caps, as_of=self.t, open_interest_unit=OPEN_INTEREST_UNIT),
        )
        funding_refused = self._guard_funding(funding_rows, funding)
        basis_refused = self._guard_basis(basis_rows, basis)
        growth_refused = self._guard_growth(oi_rows, growth)
        self.funding_z = None if funding_refused else funding.funding_zscore
        self.basis_z = None if basis_refused else basis.annualized_basis_zscore
        self.oi_growth_z = None if growth_refused else growth.oi_growth_zscore
        self.oi_intensity_percentile = intensity.oi_intensity_percentile
        self.funding_score = None if funding_refused else funding.health_score
        basis_score = None if basis_refused else basis.health_score
        self.growth_score = None if growth_refused else growth.health_score
        self.features.update(
            {
                "FUNDING_7D_AVG": funding.funding_7d_avg,
                "FUNDING_ZSCORE_180D": self.funding_z,
                "FUNDING_HEALTH": self.funding_score,
                "OI_GROWTH_7D": growth.oi_growth,
                "OI_GROWTH_ZSCORE_180D": self.oi_growth_z,
                "OI_GROWTH_HEALTH": self.growth_score,
                "OI_INTENSITY": intensity.oi_intensity,
                "OI_INTENSITY_PERCENTILE_180D": intensity.oi_intensity_percentile,
                "FUTURES_BASIS_AVG": basis.annualized_basis_rate_avg,
                "FUTURES_BASIS_ZSCORE_180D": self.basis_z,
                "FUTURES_BASIS_HEALTH": basis_score,
            }
        )
        result = self._keep(
            "positioning_score",
            calculate_positioning_score(
                PositioningScoreInput(
                    funding_health=self.funding_score,
                    oi_health=self.growth_score,
                    basis_health=basis_score,
                    leverage_health=intensity.health_score,
                ),
                weights=dict(self.config.scoring_weights.positioning),
                config_metadata=self.metadata,
            ),
        )
        self.positioning_score = result.score if result.complete else None
        return self.positioning_score

    def _refuse(self, guard_id: str, owner: str, code: str, result: Any) -> bool:
        self.guard_refusals.append(
            {
                "guard_id": guard_id,
                "history_observation_count": result.history_observation_count,
                "observation_time": result.observation_time,
                "owner": owner,
                "reason_code": code,
            }
        )
        self._cause("positioning", code)
        return True

    def _check_history(self, history: tuple[Decimal, ...], latest: datetime | None, result: Any) -> None:
        if len(history) != result.history_observation_count or latest != result.observation_time:
            raise CompositionRefused(f"{result.feature_id}: the guard's history disagrees with the owner result")

    def _guard_funding(self, rows: tuple[Any, ...], result: Any) -> bool:
        if result.funding_zscore is None:
            return False
        averages = _funding_averages_by_time(self._owner_visible(rows), average_window_days=result.average_window_days)
        history = _funding_average_history(averages, observation_time=result.observation_time, zscore_window_days=result.zscore_window_days)
        self._check_history(history, max(averages) if averages else None, result)
        if all(value == history[0] for value in history):
            return self._refuse("FUNDING_HEALTH_ZERO_VARIANCE_GUARD_V1", "funding_health", "FUNDING_HEALTH_ZERO_VARIANCE", result)
        return False

    def _guard_basis(self, rows: tuple[Any, ...], result: Any) -> bool:
        if result.annualized_basis_zscore is None:
            return False
        averages = _futures_basis_averages_by_time(self._owner_visible(rows))
        history = _futures_basis_history(averages, observation_time=result.observation_time, zscore_window_days=result.zscore_window_days)
        self._check_history(history, max(averages) if averages else None, result)
        if all(value == history[0] for value in history):
            return self._refuse("FUTURES_BASIS_ZERO_VARIANCE_GUARD_V1", "futures_basis_health", "FUTURES_BASIS_ZERO_VARIANCE", result)
        return False

    def _guard_growth(self, rows: tuple[Any, ...], result: Any) -> bool:
        if result.oi_growth_zscore is None:
            return False
        aggregate = _aggregate_open_interest_by_time(self._owner_visible(rows, unit=result.open_interest_unit))
        growth = _open_interest_growth_by_time(aggregate, growth_window_days=result.growth_window_days)
        history = _oi_growth_history(growth, observation_time=result.observation_time, zscore_window_days=result.zscore_window_days)
        self._check_history(history, max(aggregate) if aggregate else None, result)
        if all(value == history[0] for value in history):
            return self._refuse("OI_GROWTH_ZERO_VARIANCE_GUARD_V1", "open_interest_growth_health", "OI_GROWTH_ZERO_VARIANCE", result)
        return False

    # -- volatility -------------------------------------------------------------------

    def _volatility(self) -> Decimal | None:
        daily = self.daily
        rv = {}
        for window, name in ((7, "RV_7"), (20, "RV_20"), (60, "RV_60")):
            rv[name] = self._keep(name.lower(), realized_volatility_from_daily_bars(daily, as_of=self.t, window_days=window))
            self.features[name] = rv[name].realized_volatility
        history_start = daily[-1].timestamp - timedelta(days=DEFAULT_VOLATILITY_PERCENTILE_WINDOW_DAYS + 1) if daily else self.t
        # RV_20 at each earlier session's own origin, from the same fixed sessions (RR6)
        rv20_history = tuple(self._rv20_at(index) for index, bar in enumerate(daily[:-1]) if bar.timestamp >= history_start)
        percentile = self._keep("volatility_percentile", volatility_percentile((*rv20_history, rv["RV_20"]), as_of=self.t))
        compression = self._keep("volatility_compression", volatility_compression_ratio_from_results((rv["RV_7"], rv["RV_60"])))
        self.volatility_percentile_value = percentile.volatility_percentile
        self.features["VOL_PERCENTILE_2Y"] = percentile.volatility_percentile
        self.features["VOL_COMPRESSION_RATIO"] = compression.compression_ratio
        self.range_percentile, cause = self._range_percentile()
        if cause is not None:
            self._cause("volatility", cause)
        returns = price_momentum_from_daily_bars(daily, lookback_periods=RETURN_HORIZON_DAILY_BARS)
        self.seven_day_return = returns[-1] if returns else None
        if self.seven_day_return is None:
            self._cause("volatility", "DOWNSIDE_RETURN_INPUT_MISSING")
        self.liquidation_percentile = self._liquidation_percentile()
        orderliness = self._keep(
            "orderliness",
            calculate_orderliness_score(
                OrderlinessScoreInput(
                    range_percentile=self.range_percentile,
                    downside_return=self.seven_day_return,
                    liquidation_percentile=self.liquidation_percentile,
                    volatility_percentile=percentile.volatility_percentile,
                ),
                config_metadata=self.metadata,
            ),
        )
        self.features["ORDERLINESS_SCORE"] = orderliness.score
        result = self._keep(
            "volatility_score",
            calculate_volatility_score(
                VolatilityScoreInput(
                    compression_ratio=compression.compression_ratio,
                    orderliness_score=orderliness.score,
                    volatility_percentile=percentile.volatility_percentile,
                ),
                config_metadata=self.metadata,
            ),
        )
        return result.score if result.complete else None

    def _rv20_at(self, index: int) -> Any:
        """RV_20 as of an earlier session's own origin. A later session is not visible
        then (its origin follows), so the prefix through that session is the owner's
        complete input."""

        bar = self.daily[index]
        key = (self.role, bar.timestamp, bar.ingested_at, bar.close, index)
        if key not in self.rv20_memo:
            self.rv20_memo[key] = realized_volatility_from_daily_bars(self.daily[: index + 1], as_of=bar.ingested_at, window_days=20)
        return self.rv20_memo[key]

    def _range_percentile(self) -> tuple[Decimal | None, str | None]:
        """RANGE_PERCENTILE: UNIFORM_PERCENTILE_V1 of TR(d) / close(d - 1 day)."""

        daily = self.daily
        if not daily:
            return None, "RANGE_PERCENTILE_INPUT_MISSING"
        ranges = true_ranges(daily)
        observations: list[tuple[datetime, Decimal | None]] = []
        for index, bar in enumerate(daily):
            value = ranges[index] / daily[index - 1].close if index > 0 and ranges[index] is not None else None
            observations.append((bar.timestamp, value))
        return uniform_percentile(observations, input_id="RANGE_PERCENTILE")

    def _liquidation_percentile(self) -> Decimal | None:
        """Stage 2's percentile, of the day whose origin is this decision (Q28)."""

        record = self.shared.liquidation_record
        if record is None:
            self._cause("volatility", "LIQUIDATION_PERCENTILE_INPUT_MISSING")
            return None
        try:
            stamped = _utc(datetime.fromisoformat(record.get("decision_time")), "liquidation decision time")
        except (TypeError, ValueError) as exc:
            raise CompositionRefused("the liquidation percentile names no decision") from exc
        if stamped != self.t:
            raise CompositionRefused("the liquidation percentile belongs to another decision")
        value = record.get("liquidation_percentile")
        if value is None:
            for code in record.get("reason_codes") or ["LIQUIDATION_PERCENTILE_INPUT_MISSING"]:
                self._cause("volatility", code)
            return None
        return Decimal(value)

    # -- regime and flags ---------------------------------------------------------------

    def _regime(self, trend: Decimal | None, flow: Decimal | None, volatility: Decimal | None, positioning: Decimal | None) -> dict[str, Any]:
        score = self._keep(
            "regime_score",
            calculate_regime_score(
                RegimeScoreInput(trend_score=trend, flow_score=flow, volatility_score=volatility, positioning_score=positioning),
                core_weights=dict(self.config.scoring_weights.core_regime),
                full_weights=dict(self.config.scoring_weights.full_regime),
                config_metadata=self.metadata,
            ),
        )
        previous = self.state.previous_smoothed_regime
        smoothed = self._keep(
            "regime_smoothing",
            calculate_regime_smoothing(
                RegimeSmoothingInput(previous_smoothed_score=previous, new_regime_score=score.score),
                previous_weight=self.config.regime_smoothing.previous_weight,
                new_weight=self.config.regime_smoothing.new_weight,
                config_metadata=self.metadata,
            ),
        )
        classification = self._keep(
            "regime_classification",
            calculate_regime_classification(smoothed.score, thresholds=self.config.regime_thresholds, config_metadata=self.metadata),
        )
        self.features["REGIME_SCORE"] = score.score
        self.features["REGIME_SMOOTHED_SCORE"] = smoothed.score
        self.regime_smoothed = smoothed.score
        self.regime_classification = classification
        return {
            "classification": classification.regime,
            "complete": classification.complete,
            "model": score.regime_model,
            "previous_smoothed_score": previous,
            "score": score.score,
            "smoothed_score": smoothed.score,
        }

    def _flags(self) -> dict[str, Any]:
        stress_config = self.config.volatility_flags.stress
        stress_inputs = (self.volatility_percentile_value, self.liquidation_percentile, self.seven_day_return, self.funding_z, self.basis_z)
        stress = self._keep(
            "stress",
            calculate_stress_flag(
                StressFlagInput(
                    volatility_percentile=self.volatility_percentile_value,
                    liquidation_percentile=self.liquidation_percentile,
                    downside_return=self.seven_day_return,
                    funding_zscore=self.funding_z,
                    basis_zscore=self.basis_z,
                    systemic_shock=None,
                ),
                volatility_percentile_min=stress_config.volatility_percentile_min,
                liquidation_percentile_min=stress_config.liquidation_percentile_min,
                downside_return_min=stress_config.downside_return_min,
                funding_abs_zscore_min=stress_config.funding_abs_zscore_min,
                basis_abs_zscore_min=stress_config.basis_abs_zscore_min,
                max_exposure_multiplier=stress_config.max_exposure_multiplier,
                block_new_trades=stress_config.block_new_trades,
                config_metadata=self.metadata,
            ),
        )
        # the V4 mapping: flagged when only the DISCRETIONARY systemic_shock is missing
        self.stress_flagged = stress.flagged if all(value is not None for value in stress_inputs) else None
        crowding_config = self.config.positioning_flags.crowding
        crowding = self._keep(
            "crowding",
            calculate_crowding_flag(
                CrowdingFlagInput(funding_zscore=self.funding_z, basis_zscore=self.basis_z, oi_intensity_percentile=self.oi_intensity_percentile),
                funding_zscore_min=crowding_config.funding_zscore_min,
                basis_zscore_min=crowding_config.basis_zscore_min,
                oi_intensity_percentile_min=crowding_config.oi_intensity_percentile_min,
                entry_quality_penalty=crowding_config.entry_quality_penalty,
                config_metadata=self.metadata,
            ),
        )
        self.severe_crowding = crowding.flagged if crowding.complete else None  # Q24
        capitulation_config = self.config.volatility_flags.capitulation
        capitulation_inputs = (self.range_percentile, self.seven_day_return, self.liquidation_percentile, self.volatility_percentile_value, self.funding_z)
        capitulation = self._keep(
            "capitulation",
            calculate_capitulation_flag(
                CapitulationFlagInput(
                    range_percentile=self.range_percentile,
                    downside_return=self.seven_day_return,
                    liquidation_percentile=self.liquidation_percentile,
                    volatility_percentile=self.volatility_percentile_value,
                    funding_zscore=self.funding_z,
                    systemic_shock=None,
                ),
                range_percentile_min=capitulation_config.range_percentile_min,
                downside_return_min=capitulation_config.downside_return_min,
                liquidation_percentile_min=capitulation_config.liquidation_percentile_min,
                volatility_percentile_min=capitulation_config.volatility_percentile_min,
                funding_zscore_max=capitulation_config.funding_zscore_max,
                config_metadata=self.metadata,
            ),
        )
        self.capitulation_now = capitulation.flagged if all(value is not None for value in capitulation_inputs) else None
        euphoria_config = self.config.volatility_flags.euphoria
        euphoria = self._keep(
            "euphoria",
            calculate_euphoria_flag(
                EuphoriaFlagInput(
                    range_percentile=self.range_percentile,
                    upside_return=self.seven_day_return,
                    funding_zscore=self.funding_z,
                    basis_zscore=self.basis_z,
                    oi_intensity_percentile=self.oi_intensity_percentile,
                    volatility_percentile=self.volatility_percentile_value,
                    systemic_euphoria=None,
                ),
                range_percentile_min=euphoria_config.range_percentile_min,
                upside_return_min=euphoria_config.upside_return_min,
                funding_zscore_min=euphoria_config.funding_zscore_min,
                basis_zscore_min=euphoria_config.basis_zscore_min,
                oi_intensity_percentile_min=euphoria_config.oi_intensity_percentile_min,
                volatility_percentile_min=euphoria_config.volatility_percentile_min,
                config_metadata=self.metadata,
            ),
        )
        self.stress_result = stress
        self.crowding_result = crowding
        self.euphoria_result = euphoria
        return {
            "capitulation": {"complete": capitulation.complete, "flagged": capitulation.flagged, "mapped": self.capitulation_now, "reason_codes": list(capitulation.reason_codes)},
            "crowding": {"complete": crowding.complete, "flagged": crowding.flagged, "reason_codes": list(crowding.reason_codes), "severe_crowding_state": self.severe_crowding},
            "euphoria": {"complete": euphoria.complete, "flagged": euphoria.flagged, "reason_codes": list(euphoria.reason_codes)},
            "stress": {"complete": stress.complete, "flagged": stress.flagged, "mapped": self.stress_flagged, "reason_codes": list(stress.reason_codes)},
        }

    # -- levels and the per-setup geometry (R3-2, R4-2, Q16, Q19, Q21) -------------------

    def _geometry(self) -> dict[str, Any]:
        levels_config = self.config.price_levels
        weekly_levels = detect_weekly_swing_levels(
            self.weekly, as_of=self.t, left_bars=levels_config.swing_window_weeks, right_bars=levels_config.swing_window_weeks
        )
        monthly_levels = detect_monthly_swing_levels(
            self.monthly, as_of=self.t, left_bars=levels_config.swing_window_months, right_bars=levels_config.swing_window_months
        )
        breakout_levels = detect_breakout_reclaim_levels(
            (*weekly_levels, *monthly_levels),
            self.daily,
            as_of=self.t,
            breakout_close_buffer_fraction=levels_config.breakout_close_buffer_fraction,
            reclaim_close_buffer_fraction=levels_config.reclaim_close_buffer_fraction,
        )
        clusters = self._keep(
            "clusters",
            cluster_price_levels(
                (*weekly_levels, *monthly_levels, *breakout_levels),
                as_of=self.t,
                reference_price=self.price,
                cluster_distance_fraction=levels_config.cluster_distance_fraction,
                minimum_level_strength=levels_config.minimum_level_strength,
            ),
        )
        atr = atr_from_daily_bars(self.daily, window=self.config.stop_buffers.atr_period)
        self.weekly_levels = weekly_levels
        self.breakout_levels = breakout_levels
        self.clusters = clusters
        self.atr = atr
        # tier 2: the weekly and monthly swing highs, filtered by the owner's major timeframes (R4-2)
        swing_highs = tuple(
            level
            for level in (*weekly_levels, *monthly_levels)
            if level.level_type in (WEEKLY_SWING_HIGH, MONTHLY_SWING_HIGH)
            and level.timeframe in MAJOR_REWARD_TIMEFRAMES
        )
        per_setup: dict[str, dict[str, Any]] = {}
        for setup in SETUPS:
            invalidation = self._keep(
                f"invalidation:{setup}",
                select_structural_invalidation(clusters, setup=setup, entry_price=self.price, as_of=self.t, atr=atr, config_metadata=self.metadata),
            )
            buffer = self._keep(
                f"buffer:{setup}",
                volatility_buffer_for_invalidation(
                    invalidation,
                    atr=atr,
                    atr_multiplier=self.config.stop_buffers.atr_multiplier,
                    atr_window=self.config.stop_buffers.atr_period,
                    config_metadata=self.metadata,
                ),
            )
            stop = self._keep(f"stop:{setup}", initial_stop_for_setup(invalidation, buffer, config_metadata=self.metadata))
            reward = self._keep(
                f"reward_risk:{setup}",
                reward_risk_for_stop(
                    stop,
                    resistance_clusters=clusters.clusters,
                    swing_highs=swing_highs,
                    range_highs=(),  # Q21: tier 3 empty
                    measured_move=None,  # Q16
                    as_of=self.t,
                    setup=setup,
                    config=self.config,
                    config_metadata=self.metadata,
                ),
            )
            per_setup[setup] = {"buffer": buffer, "invalidation": invalidation, "reward_risk": reward, "stop": stop}
        complete = [setup for setup in LONG_SETUPS if per_setup[setup]["stop"].complete]
        no_stop_cause = None
        if not complete:
            codes = {
                code
                for setup in LONG_SETUPS
                for key in ("invalidation", "buffer", "stop")
                for code in per_setup[setup][key].reason_codes
            }
            no_stop_cause = "DATA" if codes & _STOP_DATA_CAUSES else "GEOMETRY"
        record = {
            "atr": atr,
            "no_stop_cause": no_stop_cause,
            "per_setup": {
                setup: {
                    "invalidation": item["invalidation"].as_record(),
                    "reward_risk": item["reward_risk"].as_record(),
                    "stop": item["stop"].as_record(),
                }
                for setup, item in per_setup.items()
            },
            "tier2_swing_high_count": len(swing_highs),
        }
        return {"complete_stop_setups": tuple(complete), "no_stop_cause": no_stop_cause, "per_setup": per_setup, "record": record}

    # -- structure, after the stop ------------------------------------------------------

    def _structure_score(self, stop_price: Decimal, strength: Any = None) -> Any:
        """The structure owner at P_t under ``stop_price``, every argument explicit (S3R3-4)."""

        return calculate_structure_score_from_clusters(
            self.clusters,
            entry_price=self.price,
            stop_price=stop_price,
            version=STRUCTURE_SCORE_CONTRACT_VERSION,
            level_strength_result=strength,
            weights=dict(self.config.scoring_weights.structure_score),
            entry_location_full_score_distance_fraction=self.config.price_levels.entry_location_full_score_distance_fraction,
            entry_location_zero_score_distance_fraction=self.config.price_levels.entry_location_zero_score_distance_fraction,
            rr_minimum=self.config.price_levels.rr_minimum,
            rr_preferred_min=self.config.price_levels.rr_preferred_min,
            rr_preferred_max=self.config.price_levels.rr_preferred_max,
            config_metadata=self.metadata,
        )

    def _structure(self, geometry: dict[str, Any]) -> Decimal | None:
        complete = geometry["complete_stop_setups"]
        if not complete:
            data = geometry["no_stop_cause"] == "DATA"
            for setup in LONG_SETUPS:
                item = geometry["per_setup"][setup]
                for key in ("invalidation", "buffer", "stop"):
                    for code in item[key].reason_codes:
                        if not item[key].complete and (code in _STOP_DATA_CAUSES) == data:
                            self._cause("structure", code)
            return None
        first_stop = geometry["per_setup"][complete[0]]["stop"].stop_price
        probe, strength, causes = self.support_structure(first_stop)
        self._keep("structure_selection", probe)
        for cause in causes:
            self._cause("structure", cause)
        if strength is not None:
            self._keep("level_strength", strength)
        scores = set()
        for setup in complete:
            result = self._keep(
                f"structure:{setup}",
                self._structure_score(geometry["per_setup"][setup]["stop"].stop_price, strength),
            )
            scores.add(result.score if result.complete else None)
        if len(scores) != 1:
            raise CompositionRefused("STRUCTURE_SCORE_V1_2 differs between the long setups' stops")
        return scores.pop()

    @D.pinned
    def support_structure(self, stop_price: Decimal) -> tuple[Any, Any | None, tuple[str, ...]]:
        """The structure owner's own support selection at ``stop_price``, then the level
        inputs and level strength for that support (Q35: level reaction and volume)."""

        probe = self._structure_score(stop_price)
        support_id = probe.selection.support_cluster_id
        support = next((cluster for cluster in self.clusters.clusters if cluster.cluster_id == support_id), None)
        if support is None:
            return probe, None, ()
        reaction, reaction_cause = self._level_reaction(support)
        volume, volume_cause = self._level_volume(support)
        causes = tuple(cause for cause in (reaction_cause, volume_cause) if cause is not None)
        levels_config = self.config.price_levels
        strength = calculate_level_strength_from_cluster(
            support,
            reaction_magnitude_fraction=reaction,
            volume_percentile=volume,
            weights=dict(levels_config.level_strength_weights),
            timeframe_scores=dict(levels_config.level_strength_timeframe_scores),
            touch_count_full=levels_config.level_strength_touch_count_full,
            reaction_full_fraction=levels_config.level_strength_reaction_full_fraction,
            config_metadata=self.metadata,
        )
        return probe, strength, causes

    @D.pinned
    def structure_score_at(self, stop_price: Decimal) -> tuple[Any, Any | None, Any, tuple[str, ...]]:
        probe, strength, causes = self.support_structure(stop_price)
        result = self._structure_score(stop_price, strength)
        return probe, strength, result, causes

    def _swing_members(self, cluster: Any) -> list[Any]:
        return [member for member in cluster.members if member.feature_id in (WEEKLY_SWING_LEVEL_FEATURE_ID, MONTHLY_SWING_LEVEL_FEATURE_ID)]

    def _level_reaction(self, cluster: Any) -> tuple[Decimal | None, str | None]:
        """LEVEL_REACTION_MAGNITUDE: the minimum net reaction over the cluster's swing members."""

        members = self._swing_members(cluster)
        if not members:
            return None, "LEVEL_REACTION_MAGNITUDE_NO_SWING_MEMBER"
        values = []
        for member in members:
            bars = self.weekly if member.source_timeframe == "1w" else self.monthly if member.source_timeframe == "1mo" else ()
            timestamps = [bar.timestamp for bar in bars]
            if member.source_timestamp not in timestamps:
                return None, "LEVEL_REACTION_MAGNITUDE_INPUT_MISSING"
            index = timestamps.index(member.source_timestamp) + int(member.source_record["right_bars"])
            if index >= len(bars):
                return None, "LEVEL_REACTION_MAGNITUDE_INPUT_MISSING"
            close = bars[index].close
            price = member.price
            values.append((close - price) / price if member.level_type == WEEKLY_SWING_LOW else (price - close) / price)
        return min(values), None

    def _level_volume(self, cluster: Any) -> tuple[Decimal | None, str | None]:
        """LEVEL_VOLUME_PERCENTILE over Bitstamp's admitted hourly volume (Q36)."""

        members = self._swing_members(cluster)
        if not members:
            return None, "LEVEL_VOLUME_PERCENTILE_NO_SWING_MEMBER"
        volumes = dict(self.shared.bitstamp_hourly_volume)
        values = []
        for member in members:
            value, cause = self._member_volume_percentile(member, volumes)
            if value is None:
                return None, cause
            values.append(value)
        return min(values), None

    def _member_volume_percentile(self, member: Any, volumes: Mapping[datetime, Decimal]) -> tuple[Decimal | None, str | None]:
        start = member.source_timestamp
        end = next_bar_timestamp(start, member.source_timeframe)
        hours = int((end - start) / _HOUR)
        window_start = end - timedelta(days=UNIFORM_PERCENTILE_WINDOW_DAYS)
        observations: list[tuple[datetime, Decimal | None]] = []
        day = window_start
        while day < end:
            observations.append((day, _volume_sum(volumes, day, hours)))
            day += _DAY
        observations.append((end, _volume_sum(volumes, end, hours)))
        return uniform_percentile(observations, input_id="LEVEL_VOLUME_PERCENTILE")

    # -- triggers and the detectors ------------------------------------------------------

    def _reclaim_trigger(self) -> bool | None:
        reclaims = [level for level in self.breakout_levels if level.level_type == RECLAIM_LEVEL_TYPE and level.detected_at <= self.t]
        if not reclaims:
            return False
        level = max(reclaims, key=lambda item: (item.detected_at, item.confirmation_timestamp, item.level_timestamp, item.price))
        reclaim_config = self.config.entry_triggers.reclaim
        result = self._keep(
            "reclaim_trigger",
            evaluate_reclaim_trigger(
                level,
                (*self.daily, *self.weekly, *self.monthly),
                as_of=self.t,
                confirmation_bars=reclaim_config.confirmation_bars,
                hold_buffer_fraction=reclaim_config.hold_buffer_fraction,
                close_buffer_fraction=reclaim_config.close_buffer_fraction,
                config_metadata=self.metadata,
            ),
        )
        if not result.complete:
            return None
        return bool(result.triggered and result.detected_at == self.t)  # fresh at the decision

    @D.pinned
    def latest_higher_low(self) -> Any | None:
        """The higher-low trigger on the latest weekly swing low visible at t (R7-3)."""

        lows = [level for level in self.weekly_levels if level.level_type == WEEKLY_SWING_LOW and level.detected_at <= self.t]
        if not lows:
            return None
        source = max(lows, key=lambda item: (item.detected_at, item.level_timestamp))
        config = self.config.entry_triggers.higher_low
        return evaluate_higher_low_trigger(
            source,
            self.daily,
            as_of=self.t,
            pivot_left_bars=config.pivot_left_bars,
            pivot_right_bars=config.pivot_right_bars,
            higher_low_left_bars=config.higher_low_left_bars,
            higher_low_right_bars=config.higher_low_right_bars,
            max_pattern_bars=config.max_pattern_bars,
            max_breakout_bars=config.max_breakout_bars,
            higher_low_buffer_fraction=config.higher_low_buffer_fraction,
            pivot_break_buffer_fraction=config.pivot_break_buffer_fraction,
            config_metadata=self.metadata,
        )

    def _confirmation(self) -> tuple[bool | None, datetime | None]:
        """R7-3: no visible swing low, False; a missing source bar, unknown; otherwise True
        only when it triggers at the decision."""

        result = self.latest_higher_low()
        if result is None:
            return False, None
        self._keep("higher_low_trigger", result)
        if "HIGHER_LOW_SOURCE_BAR_MISSING" in result.reason_codes:
            return None, None
        if result.triggered and result.detected_at == self.t:
            return True, result.detected_at
        return False, None

    def _capitulation_episode(self) -> tuple[bool | None, datetime | None]:
        lag = int(self.config.setup_requirements.capitulation_reversal["max_confirmation_lag_days"])
        return capitulation_episode(self.state.capitulation_flags, self.t, self.capitulation_now, lag_days=lag)

    def _health_history(self, history: Mapping[datetime, Decimal | None], current: Decimal | None, lookback: int) -> tuple[Decimal | None, ...]:
        """Health at the prior daily decisions, fixed at their own decisions (native cadence)."""

        values = [history.get(self.t - days_back * _DAY) for days_back in range(lookback, 0, -1)]
        return (*values, current)

    def _setups(self, geometry: dict[str, Any], structure: Decimal | None, conviction: Any) -> dict[str, Any]:
        requirements = self.config.setup_requirements
        per_setup = geometry["per_setup"]
        trend = self.features["TREND_SCORE"]
        flow = self.features["FLOW_SCORE"]
        positioning = self.features["POSITIONING_SCORE"]
        smoothed = self.regime_smoothed

        def rr(setup: str) -> Decimal | None:
            return per_setup[setup]["reward_risk"].reward_risk

        setup_a = detect_bull_trend_continuation(
            BullTrendContinuationInput(
                regime_score=smoothed,
                trend_score=trend,
                flow_score=flow,
                positioning_score=positioning,
                structure_score=structure,
                stress_flagged=self.stress_flagged,
                severe_crowding_flagged=self.severe_crowding,
                risk_reward=rr(BULL_TREND_CONTINUATION_SETUP),
            ),
            requirements=requirements.bull_trend_continuation,
            config_metadata=self.metadata,
        )
        correction = -self.high_distance if self.high_distance is not None else None  # Q23
        if correction is None:
            self._cause("setups", "CORRECTION_FROM_LOCAL_HIGH_INPUT_MISSING")
        reset = requirements.bullish_reset
        setup_b = detect_bullish_reset(
            BullishResetInput(
                regime_score=smoothed,
                trend_score=trend,
                correction_from_local_high_fraction=correction,
                funding_health_history=self._health_history(self.state.funding_health, self.funding_score, int(reset["funding_health_improving_days"])),
                oi_health_history=self._health_history(self.state.oi_health, self.growth_score, int(reset["oi_health_stable_days"])),
                flow_accel_history=tuple(self.flow_accel_native),
                structure_score=structure,
                entry_trigger_confirmed=self._reclaim_trigger(),
                entry_conviction_score=conviction.score,
                risk_reward=rr(BULLISH_RESET_SETUP),
            ),
            requirements=reset,
            config_metadata=self.metadata,
        )
        capitulation_flagged, capitulation_at = self._capitulation_episode()
        confirmed, confirmed_at = self._confirmation()
        self.capitulation_episode = {"capitulation_detected_at": capitulation_at, "capitulation_flagged": capitulation_flagged, "confirmation_at": confirmed_at, "confirmation_triggered": confirmed}
        setup_c = detect_capitulation_reversal(
            CapitulationReversalInput(
                capitulation_flagged=capitulation_flagged,
                capitulation_detected_at=capitulation_at,
                confirmation_triggered=confirmed,
                confirmation_at=confirmed_at,
                structure_score=structure,
                entry_conviction_score=conviction.score,
                risk_reward=rr(CAPITULATION_REVERSAL_SETUP),
            ),
            requirements=requirements.capitulation_reversal,
            config_metadata=self.metadata,
        )
        setup_d = detect_bearish_distribution(
            BearishDistributionInput(
                regime_score=smoothed,
                trend_score=trend,
                flow_score=flow,
                positioning_score=positioning,
                structure_score=structure,
                entry_conviction_score=conviction.score,
                risk_reward=rr(BEARISH_DISTRIBUTION_SETUP),
                distribution_flagged=None,  # Q20: inert
                short_trigger_confirmed=None,
                stress_flagged=self.stress_flagged,
            ),
            requirements=requirements.bearish_distribution,
            config_metadata=self.metadata,
        )
        results = {
            BULL_TREND_CONTINUATION_SETUP: setup_a,
            BULLISH_RESET_SETUP: setup_b,
            CAPITULATION_REVERSAL_SETUP: setup_c,
            BEARISH_DISTRIBUTION_SETUP: setup_d,
        }
        for setup, result in results.items():
            self._keep(f"setup:{setup}", result)
        return results

    def _selection(self, setups: Mapping[str, Any]) -> dict[str, Any]:
        """Q8 over the three long setups; the bearish setup never selects or vetoes (Q11)."""

        detected = tuple(setup for setup in LONG_SETUPS if setups[setup].detected)
        conflict = CAPITULATION_REVERSAL_SETUP in detected and bool(set(detected) & _SHARED_GEOMETRY_SETUPS)
        selected = None if not detected or conflict else detected[0]
        return {
            "conflict": conflict,
            "detected": detected,
            "record": {"conflict": conflict, "detected": list(detected), "selected": selected},
            "selected": selected,
        }

    # -- sizing and exposure (R2-3 step 7) ------------------------------------------------

    def _sizing(self, selection: dict[str, Any], geometry: dict[str, Any], conviction: Any) -> dict[str, Any]:
        """As the Phase-1 engine sizes an entry: the risk budget from the pre-slot NAV
        marked at the decision bar, the initial size, the first tranche at ``P_t``, and
        the projected risk at the stop."""

        setup = selection["selected"]
        empty = {"budget": None, "exposure": None, "record": None, "size": None, "tranche": None}
        if setup is None:
            return empty
        stop = geometry["per_setup"][setup]["stop"]
        budget = self._keep("risk_budget", calculate_risk_budget(entry_conviction=conviction.score, nav=self.state.nav, config=self.config))
        size = self._keep("position_size", initial_position_size_for_trade(budget, stop, config_metadata=self.metadata))
        tranche = None
        exposure = None
        if size.complete and size.position_notional is not None and stop.complete:
            tranche = self._keep(
                "initial_tranche",
                calculate_tranche_size(
                    tranche_number=1,
                    final_position_notional=size.position_notional,
                    entry_price=stop.entry_price,
                    config=self.config,
                    config_metadata=self.metadata,
                ),
            )
            if tranche.complete and tranche.allocation is not None and tranche.allocation.quantity is not None:
                exposure = self._keep(
                    "exposure",
                    calculate_risk_at_stop(
                        ({"tranche_id": "initial", "quantity": tranche.allocation.quantity, "entry_price": stop.entry_price},),
                        stop_price=stop.stop_price,
                        nav=self.state.nav,
                        direction=stop.direction,
                        config=self.config,
                        config_metadata=self.metadata,
                    ),
                )
        record = {
            "budget": budget.as_record(),
            "exposure": exposure.as_record() if exposure is not None else None,
            "nav": self.state.nav,
            "setup": setup,
            "size": size.as_record(),
            "tranche": tranche.as_record() if tranche is not None else None,
        }
        return {"budget": budget, "exposure": exposure, "record": record, "size": size, "tranche": tranche}

    # -- no-chase, hard veto, data-quality gate (R2-3 step 9) ----------------------------

    def _gates(self, selection: dict[str, Any], geometry: dict[str, Any], setups: Mapping[str, Any]) -> dict[str, Any]:
        # R2-3's order: no-chase, the hard veto, then the data-quality gate (S3R1-7)
        setup = selection["selected"]
        if setup is None:
            dq_gate = apply_data_quality_gate("ENTER", self.quality_failures)
            record = {"data_quality_gate": {"action": dq_gate.action, "data_quality_fail": dq_gate.data_quality_fail}}
            return {"dq_gate": dq_gate, "no_chase": None, "record": {**record, "hard_veto": None, "no_chase": None}, "veto": None}
        item = geometry["per_setup"][setup]
        stop, reward, invalidation = item["stop"], item["reward_risk"], item["invalidation"]
        zone = next((cluster for cluster in self.clusters.clusters if cluster.cluster_id == invalidation.selected_cluster_id), None)
        no_chase = None
        if zone is not None:
            config = self.config.entry_triggers.no_chase
            atr_mode = config.distance_mode == "atr"
            no_chase = self._keep(
                "no_chase",
                apply_no_chase_filter(
                    zone,
                    current_price=self.price,
                    current_price_available_at=self.t,
                    as_of=self.t,
                    direction="long",
                    distance_mode=config.distance_mode,
                    max_distance_atr=config.max_distance_atr,
                    max_distance_fraction=config.max_distance_fraction,
                    atr=self.atr if atr_mode else None,
                    atr_available_at=self.t if atr_mode and self.atr is not None else None,
                    config_metadata=self.metadata,
                ),
            )
        veto = self._keep(
            "hard_veto",
            evaluate_hard_veto(
                HardVetoInput(
                    data_quality_fail=bool(self.quality_failures),
                    valid_structural_stop=True if stop.complete else None,
                    reward_risk_passes=reward.passes if reward.complete else None,
                    stress_flagged=self.stress_flagged,
                    severe_crowding_flagged=self.severe_crowding,
                    no_chase_blocked=no_chase.blocked if no_chase is not None and no_chase.complete else None,
                    setup=setup,
                    source_reason_codes={
                        "data_quality_fail": tuple(code for failure in self.quality_failures for code in failure.reason_codes),
                        "valid_structural_stop": tuple(stop.reason_codes),
                        "reward_risk_passes": tuple(reward.reason_codes),
                        "stress_flagged": tuple(self.stress_result.reason_codes),
                        "severe_crowding_flagged": tuple(self.crowding_result.reason_codes),
                        "no_chase_blocked": tuple(no_chase.reason_codes) if no_chase is not None else ("NO_CHASE_ZONE_MISSING",),
                        "setup": tuple(setups[setup].reason_codes),
                    },
                ),
                strategy_config=self.config,
            ),
        )
        dq_gate = apply_data_quality_gate("ENTER", self.quality_failures)
        record = {
            "data_quality_gate": {"action": dq_gate.action, "data_quality_fail": dq_gate.data_quality_fail},
            "hard_veto": veto.as_record(),
            "no_chase": no_chase.as_record() if no_chase is not None else None,
        }
        return {"dq_gate": dq_gate, "no_chase": no_chase, "record": record, "veto": veto}

    # -- TRADE_ELIGIBILITY_COMPOSITE_OWNER_V1 -----------------------------------------------

    def _permission(self, setups, selection, conviction, bucket, regime, geometry, gates, sizing) -> dict[str, Any]:
        """V1's eligibility composite, with Q39 (a flat track is pre-position).

        An open position is NOT_PERMITTED, deterministically. Otherwise an unresolved
        input is NOT_COMPARABLE, never false; a fully resolved gate is PERMITTED only
        when every condition holds, and the first failing owner is blocking.
        """

        open_position = self.state.lifecycle.quantity > 0
        references = dict(self.shared.reference_available)
        vector = {setup: detector_evaluable(result, ratio_resolved=self.ratio_resolved[setup]) for setup, result in setups.items()}
        setup = selection["selected"]
        sources: dict[str, Any] = {
            "entry_conviction": {"bucket": bucket.action, "complete": bucket.complete, "reason_codes": list(bucket.reason_codes)},
            "lifecycle_state": {"open_quantity": self.state.lifecycle.quantity, "state": self.state.lifecycle.state},
            "reference_availability": references,
            "regime_context": {
                "classification": regime["classification"],
                "complete": regime["complete"],
                "severe_crowding": self.severe_crowding,
                "stress": self.stress_flagged,
            },
            "setup_eligibility": {
                "evaluable": vector,
                "selected": setup,
                "states": {name: detector_state(result) for name, result in setups.items()},
            },
        }
        if open_position:
            return {"blocking_owner": "lifecycle_state", "failing": ["lifecycle_state"], "reasons": {"lifecycle_state": REASON_POSITION_OPEN}, "sources": sources, "state": NOT_PERMITTED, "unresolved": [], "watch": False}
        unresolved = []
        if not all(references.get(role) is True for role in _v1.REFERENCE_ROLES):
            unresolved.append("reference_availability")  # V1: both authorized roles usable
        if not all(vector.values()):
            unresolved.append("setup_eligibility")
        if not bucket.complete:
            unresolved.append("entry_conviction")
        if not regime["complete"] or self.stress_flagged is None or self.severe_crowding is None:
            unresolved.append("regime_context")
        failing: list[str] = []
        reasons: dict[str, str] = {}
        if setup is None:
            failing.append("setup_eligibility")
            reasons["setup_eligibility"] = REASON_SETUP_GEOMETRY_CONFLICT if selection["conflict"] else REASON_NO_SETUP_DETECTED
        else:
            reward = geometry["per_setup"][setup]["reward_risk"]
            veto, no_chase, dq_gate = gates["veto"], gates["no_chase"], gates["dq_gate"]
            sources["reward_risk"] = {"complete": reward.complete, "passes": reward.passes, "reason_codes": list(reward.reason_codes)}
            sources["hard_veto"] = {"blocked": veto.blocked, "complete": veto.complete, "reason_codes": list(veto.reason_codes)}
            sources["no_chase"] = (
                {"blocked": no_chase.blocked, "complete": no_chase.complete, "reason_codes": list(no_chase.reason_codes)}
                if no_chase is not None
                else {"blocked": None, "complete": False, "reason_codes": ["NO_CHASE_ZONE_MISSING"]}
            )
            sources["data_quality"] = {"action": dq_gate.action, "data_quality_fail": dq_gate.data_quality_fail}
            if not reward.complete:
                unresolved.append("reward_risk")
            if not veto.complete:
                unresolved.append("hard_veto")
            if no_chase is None or not no_chase.complete:
                unresolved.append("no_chase")
            if bucket.action not in TRADE_BAND_ACTIONS:
                failing.append("entry_conviction")
                reasons["entry_conviction"] = REASON_ENTRY_CONVICTION_BELOW_TRADE_BAND
            if veto.blocked:
                failing.append("hard_veto")
                reasons["hard_veto"] = REASON_HARD_VETO
            if dq_gate.action != "ENTER":
                failing.append("data_quality")
                reasons["data_quality"] = REASON_DATA_QUALITY_GATE
            if bucket.action in TRADE_BAND_ACTIONS:
                size, exposure = sizing["size"], sizing["exposure"]
                sources["risk_capacity"] = {
                    "exposure_complete": exposure.complete if exposure is not None else False,
                    "position_notional": size.position_notional,
                    "size_complete": size.complete,
                    "within_maximum": exposure.within_maximum if exposure is not None else None,
                }
                if not size.complete:
                    unresolved.append("risk_capacity")
                elif size.position_notional is None or size.position_notional <= 0:
                    failing.append("risk_capacity")
                    reasons["risk_capacity"] = REASON_NO_POSITIVE_SIZE
                elif exposure is None or not exposure.complete:
                    unresolved.append("risk_capacity")
                elif not exposure.within_maximum:
                    failing.append("risk_capacity")
                    reasons["risk_capacity"] = REASON_EXPOSURE_ABOVE_MAXIMUM
        if unresolved:
            return {"blocking_owner": unresolved[0], "failing": failing, "reasons": reasons, "sources": sources, "state": NOT_COMPARABLE, "unresolved": unresolved, "watch": False}
        # Q40: WATCH when the setup is ready but the bucket is WATCH; the budget owner
        # gives no budget below the lowest band, so risk capacity is not a WATCH condition
        watch = setup is not None and failing == ["entry_conviction"] and bucket.action == WATCH_BUCKET
        state = PERMITTED if not failing else NOT_PERMITTED
        return {"blocking_owner": failing[0] if failing else None, "failing": failing, "reasons": reasons, "sources": sources, "state": state, "unresolved": [], "watch": watch}

    # -- the flat envelope ------------------------------------------------------------------

    def _entry_envelope(self, permission, components, geometry, selection, conviction, bucket) -> tuple[dict[str, Any], BacktestIntent | None]:
        if permission["state"] == PERMITTED:
            setup = selection["selected"]
            stop = geometry["per_setup"][setup]["stop"]
            if stop.direction != "long" or stop.entry_price != self.price or dict(stop.config_metadata) != self.metadata:
                raise CompositionRefused("the initial stop does not match the decision price and the champion identity")
            intent = BacktestIntent(
                action=ARM_ENTRY_ACTION,
                direction="long",
                entry_zone_lower=self.price,
                entry_zone_upper=self.price,
                initial_stop=stop,
                entry_conviction=conviction.score,
                source_id=f"r1:{self.role}:entry:{self.t.isoformat()}",
            )
            return _envelope([_element("ENTER", "TRADE_ELIGIBILITY_COMPOSITE_OWNER_V1", ELEMENT_EMITTED, (setup,))]), intent
        if permission["watch"]:
            return _envelope([_element("WATCH", "TRADE_ELIGIBILITY_COMPOSITE_OWNER_V1", ELEMENT_EMITTED, (selection["selected"], bucket.action))]), None
        if permission["state"] == NOT_PERMITTED:
            codes = tuple(permission["reasons"][name] for name in permission["failing"])
            return _envelope([_element("NO_TRADE", permission["blocking_owner"], ELEMENT_EMITTED, codes)]), None
        # NOT_COMPARABLE; RBT-004 ruling 4: a geometry-caused missing stop is a resolved NO_TRADE
        missing = [name for name, value in components.items() if value is None]
        # the structure owner needs a stop, so conviction and the detector vector are unresolved with it
        if (
            missing == ["structure"]
            and geometry["no_stop_cause"] == "GEOMETRY"
            and set(permission["unresolved"]) <= {"setup_eligibility", "entry_conviction"}
        ):
            return _envelope([_element("NO_TRADE", "btc_predictor.risk.stop", ELEMENT_EMITTED, (REASON_NO_VALID_STRUCTURAL_STOP,))]), None
        return _envelope([], complete=False, reason_codes=(REASON_UNRESOLVED, *permission["unresolved"])), None


def _volume_sum(volumes: Mapping[datetime, Decimal], boundary: datetime, hours: int) -> Decimal | None:
    """``Q_L(d)``: Bitstamp volume over ``[d - L, d)``, only when every hour is present."""

    total = Decimal("0")
    for offset in range(hours, 0, -1):
        value = volumes.get(boundary - offset * _HOUR)
        if value is None:
            return None
        total += value
    return total


def _element(action: str, owner: str | None, state: str, reason_codes: Sequence[str | None]) -> dict[str, Any]:
    if action not in _v1.TRADE_ACTION_VOCABULARY:
        raise CompositionRefused(f"{action} is not in V1's action vocabulary")
    return {
        "action": action,
        "lifecycle_event": _ACTION_EVENT[action],
        "owner": owner,
        "reason_codes": [code for code in reason_codes if code is not None],
        "state": state,
    }


def _envelope(elements: Sequence[Mapping[str, Any]], *, complete: bool = True, reason_codes: Sequence[str] = ()) -> dict[str, Any]:
    return {"complete": complete, "elements": [dict(item) for item in elements], "reason_codes": list(reason_codes)}


# ---------------------------------------------------------------------------
# The open position: EXIT > TRIM > TRAIL/ADD (Q14, R3-3, R4-3)
# ---------------------------------------------------------------------------


class _ManagementRun:
    @D.pinned
    def __init__(self, run: _DailyRun) -> None:
        self.run_ = run
        self.t = run.t
        self.config = run.config
        self.metadata = run.metadata
        self.lifecycle = run.state.lifecycle
        self.nav = run.state.nav
        self.price = run.price
        self.results: dict[str, Any] = {}
        self.causes: dict[str, list[str]] = {}
        entered = [item for item in self.lifecycle.transitions if item.event == ENTER and item.accepted]
        if len(entered) != 1 or entered[0].source_record_id not in run.state.armed:
            raise CompositionRefused("the open position did not come from an ARM_ENTRY this track recorded")
        self.armed = run.state.armed[entered[0].source_record_id]

    def _keep(self, label: str, result: Any) -> Any:
        self.results[label] = result
        return result

    def _cause(self, component: str, code: str) -> None:
        self.causes.setdefault(component, [])
        if code not in self.causes[component]:
            self.causes[component].append(code)

    @D.pinned
    def run(self) -> tuple[dict[str, Any], BacktestIntent | None, PendingAdd | None]:
        self.gate = apply_data_quality_gate(ADD, self.run_.quality_failures)
        self.gate_codes = tuple(reason.code for reason in self.gate.reason_codes)
        hold = self._hold()
        exit_signal = self._exit(hold)
        trim = self._trim(hold)
        trail = self._trail()
        add = self._add(trail)

        intent = None
        pending = None
        elements: list[dict[str, Any]] = []
        add_record = add["record"]
        complete = True
        if exit_signal.signal:
            intent = self._intent(EXIT_ACTION, exit_reason=exit_signal.exit_reasons[0])
            # S3N1-2: every element keeps its owner's complete reason-code sequence (V1's reason semantics)
            elements.append(_element("EXIT", "btc_predictor.signals.exit_rules", ELEMENT_EMITTED, tuple(exit_signal.reason_codes)))
            if trim.signal:
                elements.append(_element("TRIM", "btc_predictor.signals.trim", ELEMENT_SUPPRESSED, (*trim.reason_codes, REASON_TRIM_SUPPRESSED_BY_EXIT)))
            if trail.advanced:
                elements.append(_element("STOP_MOVE", "btc_predictor.risk.trailing", ELEMENT_SUPPRESSED, (*trail.reason_codes, REASON_TRAIL_DEFERRED_BY_EXIT)))
            if add["go"]:
                add_record = {**add_record, "outcome": ELEMENT_SUPPRESSED, "reasons": [*add_record["reasons"], REASON_ADD_SUPPRESSED_BY_EXIT]}
                elements.append(_element("ADD", "btc_predictor.signals.add_requirements", ELEMENT_SUPPRESSED, (*add["owner_codes"], REASON_ADD_SUPPRESSED_BY_EXIT)))
        elif trim.signal:
            intent = self._intent(TRIM_ACTION, trim_signal=trim)
            elements.append(_element("TRIM", "btc_predictor.signals.trim", ELEMENT_EMITTED, tuple(trim.reason_codes)))
            if trail.advanced:
                elements.append(_element("STOP_MOVE", "btc_predictor.risk.trailing", ELEMENT_SUPPRESSED, (*trail.reason_codes, REASON_TRAIL_DEFERRED_BY_TRIM)))
            if add["go"]:
                add_record = {**add_record, "outcome": ELEMENT_SUPPRESSED, "reasons": [*add_record["reasons"], REASON_ADD_SUPPRESSED_BY_TRIM]}
                elements.append(_element("ADD", "btc_predictor.signals.add_requirements", ELEMENT_SUPPRESSED, (*add["owner_codes"], REASON_ADD_SUPPRESSED_BY_TRIM)))
        elif trail.advanced:
            intent = self._intent(TRAIL_ACTION, trailing_stop=trail)
            elements.append(_element("STOP_MOVE", "btc_predictor.risk.trailing", ELEMENT_EMITTED, tuple(trail.reason_codes)))
            if add["go"]:
                add_intent = self._intent(ADD_ACTION, requirements=self.results["add_requirements"])
                pending = PendingAdd(
                    decision_time=self.t,
                    intent=add_intent,
                    trail_eligible_bar=_next_hour_boundary(self.t),
                    stop_price=trail.stop_price,
                    opened_at=self.lifecycle.opened_at,
                    quantity=self.lifecycle.quantity,
                    armed=self.armed,
                )
                add_record = {**add_record, "outcome": ELEMENT_PENDING_TRAIL, "intent": add_intent.as_record()}
                elements.append(_element("ADD", "btc_predictor.signals.add_requirements", ELEMENT_PENDING_TRAIL, (*add["owner_codes"], REASON_ADD_PENDING_TRAIL)))
        elif hold.complete:
            elements.append(_element("HOLD", "btc_predictor.features.hold", ELEMENT_EMITTED, (*hold.reason_codes, REASON_NO_MANAGEMENT_ACTION)))
        else:
            complete = False
        envelope = _envelope(elements, complete=complete, reason_codes=() if complete else (REASON_HOLD_INCOMPLETE,))
        record = {
            "add": add_record,
            "causes": {key: list(value) for key, value in sorted(self.causes.items())},
            "exit": exit_signal.as_record(),
            "hold": self.hold_record,
            "owner_results": {label: _summary(result) for label, result in sorted(self.results.items())},
            "position": {
                "armed_source_id": self.armed.source_id,
                "entry_regime": self.armed.entry_regime,
                "opened_at": self.lifecycle.opened_at,
                "quantity": self.lifecycle.quantity,
                "state": self.lifecycle.state,
                "stop_price": self.lifecycle.stop_price,
            },
            "regime": self.regime_record,
            "trail": self._trail_record(trail, exit_signal.signal, trim.signal),
            "trim": trim.as_record(),
        }
        trail_inputs = None
        if intent is not None and intent.action == TRAIL_ACTION:
            trail_inputs = (self.structure, self.results["trailing_buffer"], self.price)
        return {"envelope": envelope, "record": record, "trail_inputs": trail_inputs}, intent, pending

    def _intent(
        self, action: str, *, exit_reason: str | None = None, trim_signal: Any = None, trailing_stop: Any = None, requirements: Any = None
    ) -> BacktestIntent:
        # every field explicit, so the producer inventory reads each one (S3R3-4)
        return BacktestIntent(
            action=action,
            direction=self.lifecycle.direction,
            exit_reason=exit_reason,
            trim_signal=trim_signal,
            trailing_stop=trailing_stop,
            requirements=requirements,
            source_id=f"r1:{self.run_.role}:{action.lower()}:{self.t.isoformat()}",
        )

    def _structure_at(self, label: str, stop_price: Decimal, component: str) -> Decimal | None:
        probe, strength, result, causes = self.run_.structure_score_at(stop_price)
        self._keep(f"{label}_selection", probe)
        if strength is not None:
            self._keep(f"{label}_level_strength", strength)
        self._keep(label, result)
        for cause in causes:
            self._cause(component, cause)
        return result.score if result.complete else None

    def _normal_score(self, z_input: str, input_id: str, component: str) -> Decimal | None:
        z = self.run_.trend_z[z_input]
        if z is None:
            self._cause(component, f"{input_id}_INPUT_MISSING")
            return None
        return Decimal(str(normal_cdf_score(float(z))))

    def _hold(self) -> Any:
        run = self.run_
        structure = self._structure_at("hold_structure", self.lifecycle.stop_price, "hold")
        persistence = self._normal_score("TREND_Z_M12", "MOMENTUM_PERSISTENCE_SCORE", "hold")
        flow = run.flow_result.score if run.flow_result.complete else None
        inputs = HoldScoreInput(
            trend_score=run.features["TREND_SCORE"],
            flow_score=flow,
            positioning_score=run.positioning_score,
            structure_score=structure,
            momentum_persistence_score=persistence,
        )
        hold = self._keep("hold_score", calculate_hold_score(inputs, strategy_config=self.config))
        self.hold_record = {
            "complete": hold.complete,
            "inputs": {"flow": flow, "momentum_persistence": persistence, "positioning": run.positioning_score, "structure": structure, "trend": run.features["TREND_SCORE"]},
            "reason_codes": list(hold.reason_codes),
            "score": hold.score,
        }
        return hold

    def _exit(self, hold: Any) -> Any:
        current = self.run_.regime_classification
        entry_regime = self.armed.entry_regime
        if not current.complete or entry_regime is None:
            invalidated = None
            self._cause("exit", "REGIME_INVALIDATION_PREDICATE_INPUT_MISSING")
        else:
            invalidated = current.regime in REGIME_BEAR_LABELS and entry_regime not in REGIME_BEAR_LABELS
        self.regime_record = {
            "classification": current.regime if current.complete else None,
            "complete": current.complete,
            "entry_classification": entry_regime,
            "invalidated": invalidated,
        }
        return self._keep(
            "exit",
            exit_rules_for_position(
                lifecycle=self.lifecycle,
                current_price=self.run_.track.decision_bar.low,
                hold_score=hold,
                regime_invalidated=invalidated,
                data_risk_exit_required=DATA_RISK_EXIT_REQUIRED,
                manual_research_override=None,
                manual_override_reason=None,
                strategy_config=self.config,
                evaluated_at=self.t,
                source_reason_codes={"data_quality_gate": self.gate_codes},
            ),
        )

    def _trim(self, hold: Any) -> Any:
        run = self.run_
        prior_flow = run.state.prior_flow
        if prior_flow is None:
            # the prior decision composed no flow: the owner's own result with every input missing
            self._cause("trim", "PRIOR_FLOW_UNAVAILABLE")
            prior_flow = self._keep(
                "trim_prior_flow_unavailable",
                calculate_flow_score(
                    FlowScoreInput(etf_norm_5_zscore=None, etf_norm_20_zscore=None, flow_accel_zscore=None, cvd_spread_zscore=None, spot_dominance_zscore=None),
                    core_weights=dict(self.config.scoring_weights.core_flow),
                    full_weights=dict(self.config.scoring_weights.full_flow),
                    config_metadata=self.metadata,
                ),
            )
        return self._keep(
            "trim",
            trim_rules_from_results(
                lifecycle=self.lifecycle,
                hold_score=hold,
                euphoria=run.euphoria_result,
                crowding=run.crowding_result,
                current_flow=run.flow_result,
                prior_flow=prior_flow,
                strategy_config=self.config,
            ),
        )

    def _trail(self) -> Any:
        higher_low = self.run_.latest_higher_low()
        self.structure_data_cause = False
        structure = None
        if higher_low is not None:
            self._keep("trailing_higher_low", higher_low)
            if "HIGHER_LOW_SOURCE_BAR_MISSING" in higher_low.reason_codes:
                self.structure_data_cause = True
            elif higher_low.triggered:
                structure = ConfirmedTrailingStructure(
                    structure_id=f"{higher_low.feature_id}:{higher_low.higher_low_timestamp.isoformat()}",
                    source_feature_id=higher_low.feature_id,
                    direction=self.lifecycle.direction,
                    structure_type=HIGHER_LOW,
                    price=higher_low.higher_low_price,
                    level_timestamp=higher_low.higher_low_timestamp,
                    detected_at=higher_low.detected_at,
                    config_metadata=self.metadata,
                    reason_codes=tuple(higher_low.reason_codes),
                )
        self.structure = structure
        stop_buffers = self.config.stop_buffers
        buffer = self._keep(
            "trailing_buffer",
            volatility_buffer_for_invalidation(
                {},  # a higher low is a point: no zone, the owner's ATR-only buffer
                atr=self.run_.atr,
                atr_multiplier=stop_buffers.atr_multiplier,
                atr_window=stop_buffers.atr_period,
                config_metadata=self.metadata,
            ),
        )
        return self._keep("trailing_stop", trail_stop_for_position(self.lifecycle, structure=structure, buffer=buffer, current_price=self.price, as_of=self.t))

    def _trail_record(self, trail: Any, exit_signal: bool, trim_signal: bool) -> dict[str, Any]:
        record = {
            "advanced": trail.advanced,
            "candidate_stop": trail.candidate_stop,
            "complete": trail.complete,
            "previous_stop": trail.previous_stop,
            "reason_codes": list(trail.reason_codes),
            "stage": trail.stage,
            "stop_price": trail.stop_price,
            "structure": self.structure.as_record() if self.structure is not None else None,
        }
        if trail.advanced and (exit_signal or trim_signal):
            record["deferred"] = REASON_TRAIL_DEFERRED_BY_EXIT if exit_signal else REASON_TRAIL_DEFERRED_BY_TRIM
        return record

    def _add(self, trail: Any) -> dict[str, Any]:
        run = self.run_
        reasons: list[str] = []
        confirmation = self._new_structural_confirmation(trail)
        momentum = self._normal_score("TREND_Z_M4", "ADD_MOMENTUM_SCORE", "add")
        new_structure = self._structure_at("add_structure", trail.stop_price, "add")
        if new_structure is None:
            self._cause("add", "NEW_STRUCTURE_SCORE_INPUT_MISSING")
        current = self._keep("risk_at_stop_current", self._risk_at_stop(self.lifecycle.tranches, self.lifecycle.stop_price))
        proposed = self._keep(
            "risk_at_stop_proposed",
            self._risk_at_stop(self.lifecycle.tranches, trail.stop_price),
        )
        tranche = self._keep(
            "add_tranche",
            next_tranche_for_position(self.lifecycle, self.armed.position_size, entry_price=self.price, config=self.config, config_metadata=self.metadata),
        )
        flags = self._no_adding_flags()
        record: dict[str, Any] = {
            "data_quality_gate": {"action": self.gate.action, "data_quality_fail": self.gate.data_quality_fail},
            "evaluated": False,
            "new_structural_confirmation": confirmation,
            "rulebook_24": flags,
        }
        if not current.complete or not proposed.complete or tranche.allocation is None:
            if tranche.allocation is None:
                reasons.extend((REASON_ADD_NO_FURTHER_TRANCHE, *tranche.reason_codes))
            for result in (current, proposed):
                if not result.complete:
                    reasons.extend(code for code in result.reason_codes if code not in reasons)
            return {"go": False, "owner_codes": (), "record": {**record, "outcome": "NOT_EVALUATED", "reasons": reasons}}
        improvement = risk_improvement_component_score(current_risk=current.risk_at_stop, proposed_risk=proposed.risk_at_stop)
        flow = run.flow_result.score if run.flow_result.complete else None
        add_score = self._keep(
            "add_score",
            calculate_add_score(
                AddScoreInput(
                    new_structure_score=new_structure,
                    flow_score=flow,
                    positioning_score=run.positioning_score,
                    momentum_score=momentum,
                    risk_improvement_score=improvement.score,
                ),
                strategy_config=self.config,
            ),
        )
        projected = self._keep(
            "risk_at_stop_projected",
            self._risk_at_stop(
                (*self.lifecycle.tranches, {"tranche_id": "projected_add", "quantity": tranche.allocation.quantity, "entry_price": self.price}),
                trail.stop_price,
            ),
        )
        requirements = self._keep(
            "add_requirements",
            add_requirements_from_results(
                lifecycle=self.lifecycle,
                current_price=self.price,
                add_score=add_score,
                risk_improvement=improvement,
                projected_risk_at_stop=projected,
                new_structural_confirmation=confirmation,
                regime_supportive=self._regime_supportive(),
                flow_supportive=self._flow_supportive(),
                positioning_healthy=self._positioning_healthy(),
                strategy_config=self.config,
                source_reason_codes={"data_quality_gate": self.gate_codes},
            ),
        )
        if requirements.blocked:
            reasons.extend(requirements.reason_codes)
        if self.gate.action != ADD:
            reasons.append(REASON_ADD_DATA_QUALITY_GATE)
        if any(state is True for state in flags.values()):
            reasons.append(REASON_RULEBOOK_24_NO_ADDING)
        if any(state is None for state in flags.values()):
            reasons.append(REASON_RULEBOOK_24_FLAG_UNKNOWN)
        go = not reasons
        owner_codes = tuple(requirements.reason_codes)
        record = {
            **record,
            "add_score": add_score.score,
            "evaluated": True,
            "momentum_score": momentum,
            "new_structure_score": new_structure,
            "outcome": "PERMITTED" if go else "BLOCKED",
            "projected_risk_fraction_nav": projected.risk_fraction_nav,
            "reasons": reasons,
            "requirements_blocked": requirements.blocked,
            "risk_improvement": {
                "current_risk": improvement.current_risk,
                "proposed_risk": improvement.proposed_risk,
                "score": improvement.score,
                "signed_improvement": improvement.signed_improvement,
            },
            "tranche_number": tranche.tranche_number,
        }
        return {"go": go, "owner_codes": owner_codes, "record": record}

    def _new_structural_confirmation(self, trail: Any) -> bool | None:
        if not trail.complete or self.structure_data_cause:
            self._cause("add", "NEW_STRUCTURAL_CONFIRMATION_INPUT_MISSING")
            return None
        entered = [item.event_time for item in self.lifecycle.transitions if item.accepted and item.event in (ENTER, ADD)]
        latest = max(entered)
        return bool(trail.advanced and trail.structure_type == HIGHER_LOW and trail.structure_level_timestamp > latest)

    def _risk_at_stop(self, tranches: Any, stop_price: Decimal) -> Any:
        return calculate_risk_at_stop(tranches, stop_price=stop_price, nav=self.nav, direction=self.lifecycle.direction, config=self.config, config_metadata=self.metadata)

    def _regime_supportive(self) -> bool | None:
        current = self.run_.regime_classification
        if not current.complete:
            self._cause("add", "REGIME_SUPPORTIVE_PREDICATE_INPUT_MISSING")
            return None
        return current.regime in REGIME_SUPPORTIVE_LABELS

    def _flow_supportive(self) -> bool | None:
        flow = self.run_.flow_result
        if not flow.complete:
            self._cause("add", "FLOW_SUPPORTIVE_PREDICATE_INPUT_MISSING")
            return None
        return bool(decision_greater_equal(flow.score, FLOW_SUPPORTIVE_MIN))

    def _positioning_healthy(self) -> bool | None:
        crowding = self.run_.crowding_result
        return (not crowding.flagged) if crowding.complete else None

    def _no_adding_flags(self) -> dict[str, bool | None]:
        """Rulebook 24 NO ADDING, each flag as the hard veto reads it."""

        crowding = self.run_.crowding_result
        euphoria = self.run_.euphoria_result
        inputs = euphoria.inputs
        measured = all(
            value is not None
            for value in (inputs.range_percentile, inputs.upside_return, inputs.funding_zscore, inputs.basis_zscore, inputs.oi_intensity_percentile, inputs.volatility_percentile)
        )
        return {
            "crowding": crowding.flagged if crowding.complete else None,
            "euphoria": euphoria.flagged if measured else None,
            "stress": self.run_.stress_flagged,
        }


def _next_hour_boundary(instant: datetime) -> datetime:
    """The engine's first eligible hourly bar after a decision instant."""

    floor = instant.replace(minute=0, second=0, microsecond=0)
    return floor if floor == instant else floor + _HOUR


# ---------------------------------------------------------------------------
# Public entry points
# ---------------------------------------------------------------------------


@D.pinned
def compose_daily_decision(
    track: TrackInputs,
    shared: SharedInputs,
    state: PreSlotState,
    *,
    config: StrategyConfig,
    rv20_cache: dict[tuple[Any, ...], Any] | None = None,
) -> DailyDecision:
    """``PROSPECTIVE_DAILY_COMPOSITION_V1`` at one daily decision of one track.

    ``rv20_cache`` is an optional memo owned by one track's chronology; it never
    changes a result.
    """

    return _DailyRun(track, shared, state, config, rv20_cache).run()


@D.pinned
def resolve_pending_add(
    pending: PendingAdd,
    *,
    bar: OhlcvBar,
    as_of: datetime,
    lifecycle: PositionLifecycle,
    nav: Decimal,
    config: StrategyConfig,
) -> tuple[dict[str, Any] | None, BacktestIntent | None, bool]:
    """The deferred ADD at one engine callback (Q14, R4-3).

    Returns ``(follow-up record or None, the ADD intent or None, still pending)``.
    The ADD waits for the callback on its trail's eligible bar. There it is
    dropped if that callback is itself a daily decision instant, the position
    closed or changed, or the trail was not applied; otherwise its projected risk
    is recomputed at that bar's close with the installed stop and the NAV, and it
    is dropped if the ceiling is crossed or an input is incomplete.
    """

    as_of = _utc(as_of, "as_of")
    metadata = dict(config.run_metadata())
    if is_daily_decision_instant(as_of):
        return _followup(pending, as_of, FOLLOWUP_ADD_DROPPED, (DROP_SUPERSEDED_BY_DECISION,), None, None), None, False
    if bar.timestamp < pending.trail_eligible_bar:
        return None, None, True
    later = [item for item in lifecycle.transitions if item.accepted and item.event_time > pending.decision_time]
    moved = [item for item in later if item.event == STOP_MOVE and item.stop_price == pending.stop_price]
    if lifecycle.quantity <= 0 or lifecycle.opened_at != pending.opened_at:
        reason = DROP_POSITION_CLOSED
    elif lifecycle.quantity != pending.quantity or len(later) != len(moved):
        reason = DROP_POSITION_CHANGED
    elif not moved or lifecycle.stop_price != pending.stop_price:
        reason = DROP_TRAIL_NOT_APPLIED
    else:
        reason = None
    if reason is not None:
        return _followup(pending, as_of, FOLLOWUP_ADD_DROPPED, (reason,), None, None), None, False
    price = bar.close
    tranche = next_tranche_for_position(lifecycle, pending.armed.position_size, entry_price=price, config=config, config_metadata=metadata)
    results: dict[str, Any] = {"recheck_tranche": tranche}
    risk = None
    if tranche.allocation is not None:
        risk = calculate_risk_at_stop(
            (*lifecycle.tranches, {"tranche_id": "projected_add", "quantity": tranche.allocation.quantity, "entry_price": price}),
            stop_price=lifecycle.stop_price,
            nav=nav,
            direction=lifecycle.direction,
            config=config,
            config_metadata=metadata,
        )
        results["recheck_risk_at_stop"] = risk
    recheck = {
        "bar_timestamp": bar.timestamp,
        "nav": nav,
        "owner_results": {label: _summary(result) for label, result in sorted(results.items())},
        "price": price,
        "projected_risk_fraction_nav": risk.risk_fraction_nav if risk is not None else None,
        "stop_price": lifecycle.stop_price,
        "within_maximum": risk.within_maximum if risk is not None else None,
    }
    if risk is None or not tranche.complete or not risk.complete:
        codes = tuple(dict.fromkeys(code for result in results.values() for code in result.reason_codes))
        return _followup(pending, as_of, FOLLOWUP_ADD_DROPPED, (DROP_RISK_RECHECK_INCOMPLETE, *codes), None, recheck), None, False
    if not risk.within_maximum:
        return _followup(pending, as_of, FOLLOWUP_ADD_DROPPED, (DROP_RISK_EXCEEDED_AT_CALLBACK,), None, recheck), None, False
    return _followup(pending, as_of, FOLLOWUP_ADD_EMITTED, (), pending.intent, recheck), pending.intent, False


@D.pinned
def retime_trail(intent: BacktestIntent, trail_inputs: tuple[Any, Any, Decimal], lifecycle: PositionLifecycle, *, as_of: datetime) -> BacktestIntent | None:
    """The decided TRAIL, re-evaluated by the trailing owner at the engine's queue time.

    The frozen engine applies a trailing result only when it was evaluated at the
    instant the intent is queued, which under Q42 is the hand-off one bar after the
    decision. The owner runs again on the decision's own structure, buffer and price
    and the unchanged lifecycle; the result must be the decided one in everything
    but its evaluation time, or there is no TRAIL to hand over (``None``).
    """

    structure, buffer, price = trail_inputs
    result = trail_stop_for_position(lifecycle, structure=structure, buffer=buffer, current_price=price, as_of=_utc(as_of, "as_of"))
    decided = intent.trailing_stop
    # every field but the evaluation time, the structure's provenance and the price included (S3R1-5)
    mine = {key: value for key, value in result.as_record().items() if key != "evaluated_at"}
    theirs = {key: value for key, value in decided.as_record().items() if key != "evaluated_at"}
    if mine != theirs or decided.evaluated_at > result.evaluated_at:
        return None
    return dataclasses.replace(intent, trailing_stop=result)


def _followup(pending: PendingAdd, as_of: datetime, outcome: str, reasons: Sequence[str], intent: BacktestIntent | None, recheck: Mapping[str, Any] | None) -> dict[str, Any]:
    return sealed(
        {
            "decision_time": pending.decision_time,
            "intent": intent.as_record() if intent is not None else None,
            "outcome": outcome,
            "reasons": list(reasons),
            "recheck": recheck,
            "resolved_at": as_of,
            "schema_version": ADD_FOLLOWUP_VERSION,
        }
    )


# Q43: the executed order, R2-3 clarified by the owners' own inputs (conviction needs
# the structure score, and the structure owner needs a stop)
COMPOSITION_ORDER = (
    "inputs: the track's reference bars fixed at their origins and the shared exogenous inputs",
    "data quality: the last completed UTC day's reference hours and derivatives rows",
    "features: trend, flow (core, Q37), positioning with the three zero-variance guards, volatility",
    "regime: score, smoothing over the previous decision's fixed smoothed score, classification",
    "flags: STRESS and CAPITULATION (V4 mapping), CROWDING (severe, Q24), EUPHORIA",
    "geometry: levels (Q19), clusters, ATR, then per setup (all four) invalidation, buffer, stop, reward/risk",
    "structure: at the first complete long stop, with level reaction and level volume",
    "entry conviction and its bucket",
    "detectors: all four, with SETUP_DETECTOR_EVALUABLE_V1 (Q20, Q25, Q41)",
    "selection: Q8 over the long setups; the bearish setup compared only (Q11)",
    "sizing and exposure for the selected setup, from the pre-slot NAV",
    "gates: no-chase, the hard veto, the data-quality gate",
    "permission: TRADE_ELIGIBILITY_COMPOSITE_OWNER_V1 with Q39 and Q40",
    "open position: hold, exit, trim, trail, add; EXIT > TRIM > TRAIL/ADD (Q14)",
    "the ordered envelope (Q17), then the engine's lifecycle owner at execution (Q42 hand-off)",
)

_T = "the track's fixed sessions visible at the decision"
_CFG = "the frozen strategy configuration"
_META = "the frozen configuration's run metadata"
_DEFAULT = "the owner's default"
_S = "the shared inputs"
# RR3/R2-3: every owner input and its named producer, field by field
PRODUCERS: dict[str, str] = {
    "TrendScoreInput.z_m4": "UNIFORM_ZSCORE_V1 over four_week_momentum_from_daily_bars on " + _T,
    "TrendScoreInput.z_m12": "UNIFORM_ZSCORE_V1 over twelve_week_momentum_from_daily_bars on " + _T,
    "TrendScoreInput.z_20w": "UNIFORM_ZSCORE_V1 over twenty_week_ma_distance_from_weekly_bars on " + _T,
    "TrendScoreInput.z_52h": "UNIFORM_ZSCORE_V1 over fifty_two_week_high_distance_from_weekly_bars on " + _T,
    "TrendScoreInput.structure_score": "classify_weekly_structure_from_weekly_bars' last raw score on " + _T,
    "FlowScoreInput.etf_norm_5_zscore": "UNIFORM_ZSCORE_V1 over the five-day windows' normalized flow per publication day (" + _S + ")",
    "FlowScoreInput.etf_norm_20_zscore": "UNIFORM_ZSCORE_V1 over the twenty-day windows' normalized flow per publication day (" + _S + ")",
    "FlowScoreInput.flow_accel_zscore": "UNIFORM_ZSCORE_V1 over etf_flow_acceleration per publication day (" + _S + ")",
    "FlowScoreInput.cvd_spread_zscore": "None (Q37: core ETF flow)",
    "FlowScoreInput.spot_dominance_zscore": "None (Q37: core ETF flow)",
    "PositioningScoreInput.funding_health": "funding_health on the funding rows, withheld by its zero-variance guard",
    "PositioningScoreInput.oi_health": "open_interest_growth_health on the OI rows (USD), withheld by its guard",
    "PositioningScoreInput.basis_health": "futures_basis_health on the basis rows, withheld by its guard",
    "PositioningScoreInput.leverage_health": "open_interest_intensity's health score on the OI rows and V1's market caps",
    "OrderlinessScoreInput.range_percentile": "RANGE_PERCENTILE: UNIFORM_PERCENTILE_V1 of TR(d) / close(d - 1) on " + _T,
    "OrderlinessScoreInput.downside_return": "R_7: price_momentum_from_daily_bars(lookback 7) on " + _T,
    "OrderlinessScoreInput.liquidation_percentile": "stage 2's liquidation_percentile at this decision",
    "OrderlinessScoreInput.volatility_percentile": "volatility_percentile over RV_20 at each earlier session's origin and now",
    "VolatilityScoreInput.compression_ratio": "volatility_compression_ratio_from_results on RV_7 and RV_60",
    "VolatilityScoreInput.orderliness_score": "calculate_orderliness_score",
    "VolatilityScoreInput.volatility_percentile": "volatility_percentile, as above",
    "RegimeScoreInput.trend_score": "calculate_trend_score",
    "RegimeScoreInput.flow_score": "calculate_flow_score, when complete",
    "RegimeScoreInput.volatility_score": "calculate_volatility_score, when complete",
    "RegimeScoreInput.positioning_score": "calculate_positioning_score, when complete",
    "RegimeScoreInput.macro_score": "None: no Phase-1 producer (core regime model)",
    "RegimeScoreInput.onchain_score": "None: no Phase-1 producer (core regime model)",
    "RegimeScoreInput.liquidity_score": "None: no Phase-1 producer (core regime model)",
    "RegimeSmoothingInput.previous_smoothed_score": "the previous daily decision's smoothed score, fixed at it (RR6); None when absent",
    "RegimeSmoothingInput.new_regime_score": "calculate_regime_score",
    "StressFlagInput.volatility_percentile": "volatility_percentile",
    "StressFlagInput.liquidation_percentile": "stage 2's liquidation_percentile",
    "StressFlagInput.downside_return": "R_7",
    "StressFlagInput.funding_zscore": "funding_health's z-score, unless guarded",
    "StressFlagInput.basis_zscore": "futures_basis_health's z-score, unless guarded",
    "StressFlagInput.systemic_shock": "None (discretionary; the V4 mapping)",
    "CrowdingFlagInput.funding_zscore": "funding_health's z-score, unless guarded",
    "CrowdingFlagInput.basis_zscore": "futures_basis_health's z-score, unless guarded",
    "CrowdingFlagInput.oi_intensity_percentile": "open_interest_intensity's percentile",
    "CapitulationFlagInput.range_percentile": "RANGE_PERCENTILE",
    "CapitulationFlagInput.downside_return": "R_7",
    "CapitulationFlagInput.liquidation_percentile": "stage 2's liquidation_percentile",
    "CapitulationFlagInput.volatility_percentile": "volatility_percentile",
    "CapitulationFlagInput.funding_zscore": "funding_health's z-score, unless guarded",
    "CapitulationFlagInput.systemic_shock": "None (discretionary; the V4 mapping)",
    "EuphoriaFlagInput.range_percentile": "RANGE_PERCENTILE",
    "EuphoriaFlagInput.upside_return": "R_7",
    "EuphoriaFlagInput.funding_zscore": "funding_health's z-score, unless guarded",
    "EuphoriaFlagInput.basis_zscore": "futures_basis_health's z-score, unless guarded",
    "EuphoriaFlagInput.oi_intensity_percentile": "open_interest_intensity's percentile",
    "EuphoriaFlagInput.volatility_percentile": "volatility_percentile",
    "EuphoriaFlagInput.systemic_euphoria": "None (discretionary)",
    "EntryConvictionInput.trend_score": "calculate_trend_score",
    "EntryConvictionInput.flow_score": "calculate_flow_score, when complete",
    "EntryConvictionInput.positioning_score": "calculate_positioning_score, when complete",
    "EntryConvictionInput.volatility_score": "calculate_volatility_score, when complete",
    "EntryConvictionInput.structure_score": "calculate_structure_score_from_clusters at the first complete long stop",
    "BullTrendContinuationInput.regime_score": "the smoothed regime score",
    "BullTrendContinuationInput.trend_score": "calculate_trend_score",
    "BullTrendContinuationInput.flow_score": "calculate_flow_score, when complete",
    "BullTrendContinuationInput.positioning_score": "calculate_positioning_score, when complete",
    "BullTrendContinuationInput.structure_score": "the structure score",
    "BullTrendContinuationInput.stress_flagged": "STRESS, V4 mapping",
    "BullTrendContinuationInput.severe_crowding_flagged": "SEVERE_CROWDING_STATE (Q24)",
    "BullTrendContinuationInput.risk_reward": "reward_risk_for_stop for the setup",
    "BullishResetInput.regime_score": "the smoothed regime score",
    "BullishResetInput.trend_score": "calculate_trend_score",
    "BullishResetInput.correction_from_local_high_fraction": "-HIGH_DISTANCE_52W (Q23)",
    "BullishResetInput.funding_health_history": "funding health at the prior daily decisions, fixed at them, and now",
    "BullishResetInput.oi_health_history": "OI growth health at the prior daily decisions, fixed at them, and now",
    "BullishResetInput.flow_accel_history": "flow acceleration at the prior publication days and D",
    "BullishResetInput.structure_score": "the structure score",
    "BullishResetInput.entry_trigger_confirmed": "evaluate_reclaim_trigger on the latest reclaim, fresh at the decision",
    "BullishResetInput.entry_conviction_score": "calculate_entry_conviction",
    "BullishResetInput.risk_reward": "reward_risk_for_stop for the setup",
    "CapitulationReversalInput.capitulation_flagged": "the episode over 15 cutoffs (Q27, R7-3, R8-3)",
    "CapitulationReversalInput.capitulation_detected_at": "the episode's first flagged day",
    "CapitulationReversalInput.confirmation_triggered": "evaluate_higher_low_trigger on the latest weekly swing low, fresh at the decision",
    "CapitulationReversalInput.confirmation_at": "that trigger's detection time",
    "CapitulationReversalInput.structure_score": "the structure score",
    "CapitulationReversalInput.entry_conviction_score": "calculate_entry_conviction",
    "CapitulationReversalInput.risk_reward": "reward_risk_for_stop for the setup",
    "BearishDistributionInput.regime_score": "the smoothed regime score",
    "BearishDistributionInput.trend_score": "calculate_trend_score",
    "BearishDistributionInput.flow_score": "calculate_flow_score, when complete",
    "BearishDistributionInput.positioning_score": "calculate_positioning_score, when complete",
    "BearishDistributionInput.structure_score": "the structure score",
    "BearishDistributionInput.entry_conviction_score": "calculate_entry_conviction",
    "BearishDistributionInput.risk_reward": "reward_risk_for_stop for the setup",
    "BearishDistributionInput.distribution_flagged": "None (Q20: inert)",
    "BearishDistributionInput.short_trigger_confirmed": "None (Q20: inert)",
    "BearishDistributionInput.stress_flagged": "STRESS, V4 mapping",
    "HardVetoInput.data_quality_fail": "the data-quality evaluation",
    "HardVetoInput.valid_structural_stop": "the selected setup's stop, True when complete",
    "HardVetoInput.reward_risk_passes": "the selected setup's reward/risk, when complete",
    "HardVetoInput.stress_flagged": "STRESS, V4 mapping",
    "HardVetoInput.severe_crowding_flagged": "SEVERE_CROWDING_STATE (Q24)",
    "HardVetoInput.no_chase_blocked": "apply_no_chase_filter, when complete",
    "HardVetoInput.setup": "the selected setup",
    "HardVetoInput.source_reason_codes": "each input's owner reason codes",
    "HoldScoreInput.trend_score": "calculate_trend_score",
    "HoldScoreInput.flow_score": "calculate_flow_score, when complete",
    "HoldScoreInput.positioning_score": "calculate_positioning_score, when complete",
    "HoldScoreInput.structure_score": "the structure owner at P_t under the standing stop",
    "HoldScoreInput.momentum_persistence_score": "100 * Phi(TREND_Z_M12)",
    "AddScoreInput.new_structure_score": "the structure owner at P_t under the raised stop",
    "AddScoreInput.flow_score": "calculate_flow_score, when complete",
    "AddScoreInput.positioning_score": "calculate_positioning_score, when complete",
    "AddScoreInput.momentum_score": "100 * Phi(TREND_Z_M4)",
    "AddScoreInput.risk_improvement_score": "risk_improvement_component_score on the risk at the standing and the raised stop",
    "permission.reference_availability": "each role's reference hour of the day's last hour at its own origin (both roles, V1)",
    "permission.lifecycle_state": "the engine's lifecycle at the decision bar's close; a flat track is pre-position (Q39)",
    "permission.setup_eligibility": "the four detector states under SETUP_DETECTOR_EVALUABLE_V1 and Q8's selection",
    "permission.entry_conviction": 'classify_entry_action on the entry conviction',
    "permission.regime_context": 'the regime classification, STRESS (V4 mapping) and SEVERE_CROWDING_STATE',
    "permission.reward_risk": "the selected setup's reward_risk_for_stop",
    "permission.hard_veto": 'evaluate_hard_veto',
    "permission.data_quality": 'apply_data_quality_gate for ENTER',
    "permission.no_chase": 'apply_no_chase_filter',
    "permission.risk_capacity": 'initial_position_size_for_trade and calculate_risk_at_stop for the selected setup',
    "detect_weekly_swing_levels.bars": _T + ' (1w)',
    "detect_weekly_swing_levels.as_of": 'the decision',
    "detect_weekly_swing_levels.left_bars": _CFG + ' price_levels.swing_window_weeks',
    "detect_weekly_swing_levels.right_bars": _CFG + ' price_levels.swing_window_weeks',
    "detect_monthly_swing_levels.bars": _T + ' (1mo)',
    "detect_monthly_swing_levels.as_of": 'the decision',
    "detect_monthly_swing_levels.left_bars": _CFG + ' price_levels.swing_window_months',
    "detect_monthly_swing_levels.right_bars": _CFG + ' price_levels.swing_window_months',
    "detect_breakout_reclaim_levels.source_levels": 'the weekly and monthly swing levels',
    "detect_breakout_reclaim_levels.bars": _T + ' (1d)',
    "detect_breakout_reclaim_levels.as_of": 'the decision',
    "detect_breakout_reclaim_levels.breakout_close_buffer_fraction": _CFG + ' price_levels.breakout_close_buffer_fraction',
    "detect_breakout_reclaim_levels.reclaim_close_buffer_fraction": _CFG + ' price_levels.reclaim_close_buffer_fraction',
    "cluster_price_levels.levels": 'the weekly, monthly and breakout/reclaim levels (Q19)',
    "cluster_price_levels.as_of": 'the decision',
    "cluster_price_levels.reference_price": 'P_t',
    "cluster_price_levels.cluster_distance_fraction": _CFG + ' price_levels.cluster_distance_fraction',
    "cluster_price_levels.cluster_atr": _DEFAULT + ' (None, RBT-004 ruling 8)',
    "cluster_price_levels.cluster_atr_distance_threshold": _DEFAULT,
    "cluster_price_levels.minimum_level_strength": _CFG + ' price_levels.minimum_level_strength',
    "atr_from_daily_bars.bars": _T + ' (1d)',
    "atr_from_daily_bars.window": _CFG + ' stop_buffers.atr_period',
    "select_structural_invalidation.clusters": 'cluster_price_levels',
    "select_structural_invalidation.setup": 'each of the four setups',
    "select_structural_invalidation.entry_price": 'P_t',
    "select_structural_invalidation.as_of": 'the decision',
    "select_structural_invalidation.atr": 'atr_from_daily_bars',
    "select_structural_invalidation.max_distance_fraction": _DEFAULT,
    "select_structural_invalidation.min_confluence": _DEFAULT,
    "select_structural_invalidation.min_member_count": _DEFAULT,
    "select_structural_invalidation.config_metadata": _META,
    "volatility_buffer_for_invalidation.invalidation": 'select_structural_invalidation; for the trail, none (a point structure)',
    "volatility_buffer_for_invalidation.atr": 'atr_from_daily_bars',
    "volatility_buffer_for_invalidation.atr_multiplier": _CFG + ' stop_buffers.atr_multiplier',
    "volatility_buffer_for_invalidation.atr_window": _CFG + ' stop_buffers.atr_period',
    "volatility_buffer_for_invalidation.config_metadata": _META,
    "initial_stop_for_setup.invalidation": 'select_structural_invalidation',
    "initial_stop_for_setup.buffer": 'volatility_buffer_for_invalidation',
    "initial_stop_for_setup.config_metadata": _META,
    "reward_risk_for_stop.stop": 'initial_stop_for_setup',
    "reward_risk_for_stop.resistance_clusters": "cluster_price_levels' clusters (tier 1)",
    "reward_risk_for_stop.swing_highs": 'the weekly and monthly swing highs in MAJOR_REWARD_TIMEFRAMES (tier 2, R4-2)',
    "reward_risk_for_stop.range_highs": '() (Q21)',
    "reward_risk_for_stop.measured_move": 'None (Q16)',
    "reward_risk_for_stop.as_of": 'the decision',
    "reward_risk_for_stop.setup": 'the setup',
    "reward_risk_for_stop.minimum_reward_risk": _DEFAULT + " (the configuration's per-setup minimum)",
    "reward_risk_for_stop.config": _CFG,
    "reward_risk_for_stop.config_metadata": _META,
    "calculate_structure_score_from_clusters.clusters": 'cluster_price_levels',
    "calculate_structure_score_from_clusters.entry_price": 'P_t',
    "calculate_structure_score_from_clusters.stop_price": "each complete long setup's own stop (the structure score per setup, which must agree); the first complete long stop (the support-selection probe); the standing stop (hold); the raised stop (add)",
    "calculate_structure_score_from_clusters.version": 'STRUCTURE_SCORE_CONTRACT_VERSION',
    "calculate_structure_score_from_clusters.level_strength_score": _DEFAULT,
    "calculate_structure_score_from_clusters.level_strength_result": "None for the support-selection probe; then calculate_level_strength_from_cluster on the probe's own support selection",
    "calculate_structure_score_from_clusters.weights": _CFG + ' scoring_weights.structure_score',
    "calculate_structure_score_from_clusters.entry_location_full_score_distance_fraction": _CFG + ' price_levels',
    "calculate_structure_score_from_clusters.entry_location_zero_score_distance_fraction": _CFG + ' price_levels',
    "calculate_structure_score_from_clusters.rr_minimum": _CFG + ' price_levels.rr_minimum',
    "calculate_structure_score_from_clusters.rr_preferred_min": _CFG + ' price_levels.rr_preferred_min',
    "calculate_structure_score_from_clusters.rr_preferred_max": _CFG + ' price_levels.rr_preferred_max',
    "calculate_structure_score_from_clusters.config_metadata": _META,
    "calculate_level_strength_from_cluster.cluster": "the structure owner's selected support cluster",
    "calculate_level_strength_from_cluster.touch_count": _DEFAULT + " (the cluster's own)",
    "calculate_level_strength_from_cluster.reaction_magnitude_fraction": 'LEVEL_REACTION_MAGNITUDE',
    "calculate_level_strength_from_cluster.volume_percentile": 'LEVEL_VOLUME_PERCENTILE (Bitstamp, Q36)',
    "calculate_level_strength_from_cluster.weights": _CFG + ' price_levels.level_strength_weights',
    "calculate_level_strength_from_cluster.timeframe_scores": _CFG + ' price_levels.level_strength_timeframe_scores',
    "calculate_level_strength_from_cluster.touch_count_full": _CFG + ' price_levels.level_strength_touch_count_full',
    "calculate_level_strength_from_cluster.reaction_full_fraction": _CFG + ' price_levels.level_strength_reaction_full_fraction',
    "calculate_level_strength_from_cluster.config_metadata": _META,
    "evaluate_reclaim_trigger.reclaim_level": 'the latest reclaim level detected by the decision',
    "evaluate_reclaim_trigger.bars": 'the daily, weekly and monthly sessions',
    "evaluate_reclaim_trigger.as_of": 'the decision',
    "evaluate_reclaim_trigger.confirmation_bars": _CFG + ' entry_triggers.reclaim',
    "evaluate_reclaim_trigger.hold_buffer_fraction": _CFG + ' entry_triggers.reclaim',
    "evaluate_reclaim_trigger.close_buffer_fraction": _CFG + ' entry_triggers.reclaim',
    "evaluate_reclaim_trigger.config_metadata": _META,
    "evaluate_higher_low_trigger.source_swing_low": 'the latest weekly swing low visible at the decision (R7-3)',
    "evaluate_higher_low_trigger.daily_bars": _T + ' (1d)',
    "evaluate_higher_low_trigger.as_of": 'the decision',
    "evaluate_higher_low_trigger.pivot_left_bars": _CFG + ' entry_triggers.higher_low',
    "evaluate_higher_low_trigger.pivot_right_bars": _CFG + ' entry_triggers.higher_low',
    "evaluate_higher_low_trigger.higher_low_left_bars": _CFG + ' entry_triggers.higher_low',
    "evaluate_higher_low_trigger.higher_low_right_bars": _CFG + ' entry_triggers.higher_low',
    "evaluate_higher_low_trigger.max_pattern_bars": _CFG + ' entry_triggers.higher_low',
    "evaluate_higher_low_trigger.max_breakout_bars": _CFG + ' entry_triggers.higher_low',
    "evaluate_higher_low_trigger.higher_low_buffer_fraction": _CFG + ' entry_triggers.higher_low',
    "evaluate_higher_low_trigger.pivot_break_buffer_fraction": _CFG + ' entry_triggers.higher_low',
    "evaluate_higher_low_trigger.config_metadata": _META,
    "calculate_risk_budget.entry_conviction": 'calculate_entry_conviction',
    "calculate_risk_budget.nav": "the pre-slot NAV marked at the decision bar's close",
    "calculate_risk_budget.config": _CFG,
    "calculate_risk_budget.schedule": _DEFAULT + " (the configuration's)",
    "calculate_risk_budget.maximum_risk_fraction_nav": _DEFAULT + " (the configuration's)",
    "calculate_risk_budget.config_metadata": _DEFAULT,
    "initial_position_size_for_trade.risk_budget": 'calculate_risk_budget',
    "initial_position_size_for_trade.stop": "the selected setup's initial_stop_for_setup",
    "initial_position_size_for_trade.maximum_notional_fraction_nav": _DEFAULT,
    "initial_position_size_for_trade.config_metadata": _META,
    "calculate_tranche_size.tranche_number": '1',
    "calculate_tranche_size.final_position_notional": "initial_position_size_for_trade's position notional",
    "calculate_tranche_size.entry_price": "the stop's entry price, P_t",
    "calculate_tranche_size.schedule": _DEFAULT + " (the configuration's)",
    "calculate_tranche_size.config": _CFG,
    "calculate_tranche_size.config_metadata": _META,
    "calculate_risk_at_stop.tranches": "the projected first tranche (entry); the lifecycle's tranches, with the projected add (management)",
    "calculate_risk_at_stop.stop_price": 'the selected stop (entry); the standing, raised or installed stop (management)',
    "calculate_risk_at_stop.nav": "the pre-slot NAV; at the hand-off recheck, that callback's NAV",
    "calculate_risk_at_stop.direction": "the stop's or the lifecycle's direction",
    "calculate_risk_at_stop.convention": _DEFAULT,
    "calculate_risk_at_stop.target_fraction_nav": _DEFAULT + " (the configuration's)",
    "calculate_risk_at_stop.maximum_fraction_nav": _DEFAULT + " (the configuration's)",
    "calculate_risk_at_stop.config": _CFG,
    "calculate_risk_at_stop.config_metadata": _META,
    "apply_no_chase_filter.entry_zone": 'the invalidation-selected support cluster (RBT-004 ruling 8)',
    "apply_no_chase_filter.current_price": 'P_t',
    "apply_no_chase_filter.current_price_available_at": 'the decision',
    "apply_no_chase_filter.as_of": 'the decision',
    "apply_no_chase_filter.direction": 'long',
    "apply_no_chase_filter.distance_mode": _CFG + ' entry_triggers.no_chase.distance_mode',
    "apply_no_chase_filter.max_distance_atr": _CFG + ' entry_triggers.no_chase.max_distance_atr',
    "apply_no_chase_filter.max_distance_fraction": _CFG + ' entry_triggers.no_chase.max_distance_fraction',
    "apply_no_chase_filter.atr": 'atr_from_daily_bars, in ATR mode only',
    "apply_no_chase_filter.atr_available_at": 'the decision, in ATR mode only',
    "apply_no_chase_filter.config_metadata": _META,
    "apply_data_quality_gate.requested_action": 'ENTER (entry) or ADD (management)',
    "apply_data_quality_gate.failures": 'failures_from_quality_reports on the OHLCV and derivatives reports',
    "apply_data_quality_gate.existing_position_state": _DEFAULT,
    "exit_rules_for_position.lifecycle": "the engine's lifecycle at the decision bar's close",
    "exit_rules_for_position.current_price": "the decision bar's low",
    "exit_rules_for_position.hold_score": 'calculate_hold_score',
    "exit_rules_for_position.regime_invalidated": "REGIME_INVALIDATION_PREDICATE against the armed entry's regime",
    "exit_rules_for_position.data_risk_exit_required": 'False (DATA_RISK_EXIT_PREDICATE)',
    "exit_rules_for_position.manual_research_override": 'None',
    "exit_rules_for_position.manual_override_reason": 'None',
    "exit_rules_for_position.strategy_config": _CFG,
    "exit_rules_for_position.evaluated_at": 'the decision',
    "exit_rules_for_position.source_reason_codes": "the ADD data-quality gate's codes",
    "trim_rules_from_results.lifecycle": "the engine's lifecycle at the decision bar's close",
    "trim_rules_from_results.hold_score": 'calculate_hold_score',
    "trim_rules_from_results.euphoria": 'calculate_euphoria_flag',
    "trim_rules_from_results.crowding": 'calculate_crowding_flag',
    "trim_rules_from_results.current_flow": 'calculate_flow_score at this decision',
    "trim_rules_from_results.prior_flow": "the previous daily decision's flow, fixed at it; the owner's all-missing result when absent",
    "trim_rules_from_results.strategy_config": _CFG,
    "trail_stop_for_position.lifecycle": "the engine's lifecycle at the decision bar's close",
    "trail_stop_for_position.structure": 'ConfirmedTrailingStructure from the higher-low trigger, when it triggered',
    "trail_stop_for_position.buffer": 'volatility_buffer_for_invalidation with no zone (ATR only)',
    "trail_stop_for_position.current_price": 'P_t',
    "trail_stop_for_position.as_of": "the decision; at the Q42 hand-off, the engine's queue time (retime_trail)",
    "add_requirements_from_results.lifecycle": "the engine's lifecycle, before this decision's stop move",
    "add_requirements_from_results.current_price": 'P_t',
    "add_requirements_from_results.add_score": 'calculate_add_score',
    "add_requirements_from_results.risk_improvement": 'risk_improvement_component_score',
    "add_requirements_from_results.projected_risk_at_stop": 'calculate_risk_at_stop on the projected post-add book at the raised stop',
    "add_requirements_from_results.new_structural_confirmation": 'NEW_STRUCTURAL_CONFIRMATION',
    "add_requirements_from_results.regime_supportive": 'REGIME_SUPPORTIVE_PREDICATE',
    "add_requirements_from_results.flow_supportive": 'FLOW_SUPPORTIVE_PREDICATE',
    "add_requirements_from_results.positioning_healthy": 'not CROWDING.flagged, when complete',
    "add_requirements_from_results.strategy_config": _CFG,
    "add_requirements_from_results.source_reason_codes": "the ADD data-quality gate's codes",
    "next_tranche_for_position.lifecycle": "the engine's lifecycle",
    "next_tranche_for_position.position_size": "the armed entry's initial position size",
    "next_tranche_for_position.entry_price": "P_t; at the hand-off recheck, that callback's bar close",
    "next_tranche_for_position.schedule": _DEFAULT + " (the configuration's)",
    "next_tranche_for_position.config": _CFG,
    "next_tranche_for_position.config_metadata": _META,
    "risk_improvement_component_score.current_risk": 'calculate_risk_at_stop at the standing stop',
    "risk_improvement_component_score.proposed_risk": 'calculate_risk_at_stop at the raised stop',
    # every other parameter of the owners the composition calls, as the call passes it (S3R2-5)
    "BacktestIntent.action": 'ARM_ENTRY_ACTION; action',
    "BacktestIntent.direction": "'long'; lifecycle.direction",
    "BacktestIntent.entry_conviction": "conviction.score; the owner's default",
    "BacktestIntent.entry_zone_lower": "P_t; the owner's default",
    "BacktestIntent.entry_zone_upper": "P_t; the owner's default",
    "BacktestIntent.exit_reason": "the owner's default (entry); exit_rules_for_position's first exit reason (EXIT)",
    "BacktestIntent.initial_stop": "stop; the owner's default",
    "BacktestIntent.requirements": "the owner's default (entry); add_requirements_from_results (ADD)",
    "BacktestIntent.source_id": "f'r1:{role}:entry:{the decision.isoformat()}'; f'r1:{the decision's role}:{action.lower()}:{the decision.isoformat()}'",
    "BacktestIntent.trailing_stop": "the owner's default (entry); trail_stop_for_position (TRAIL), stamped at the hand-off by retime_trail (Q42)",
    "BacktestIntent.trim_fraction": "the owner's default",
    "BacktestIntent.trim_signal": "the owner's default (entry); trim_rules_from_results (TRIM)",
    "ConfirmedTrailingStructure.config_metadata": "the frozen configuration's run metadata",
    "ConfirmedTrailingStructure.detected_at": 'higher_low.detected_at',
    "ConfirmedTrailingStructure.direction": 'lifecycle.direction',
    "ConfirmedTrailingStructure.level_timestamp": 'higher_low.higher_low_timestamp',
    "ConfirmedTrailingStructure.price": 'higher_low.higher_low_price',
    "ConfirmedTrailingStructure.reason_codes": 'tuple(higher_low.reason_codes)',
    "ConfirmedTrailingStructure.source_feature_id": 'higher_low.feature_id',
    "ConfirmedTrailingStructure.structure_id": "f'{higher_low.feature_id}:{higher_low.higher_low_timestamp.isoformat()}'",
    "ConfirmedTrailingStructure.structure_type": 'HIGHER_LOW',
    "_aggregate_open_interest_by_time.open_interest_rows": '_owner_visible(rows, unit=result.open_interest_unit)',
    "_funding_average_history.funding_averages": 'averages',
    "_funding_average_history.observation_time": 'result.observation_time',
    "_funding_average_history.zscore_window_days": 'result.zscore_window_days',
    "_funding_averages_by_time.average_window_days": 'result.average_window_days',
    "_funding_averages_by_time.funding_rates": '_owner_visible(rows)',
    "_futures_basis_averages_by_time.futures_basis_rows": '_owner_visible(rows)',
    "_futures_basis_history.averages_by_time": 'averages',
    "_futures_basis_history.observation_time": 'result.observation_time',
    "_futures_basis_history.zscore_window_days": 'result.zscore_window_days',
    "_oi_growth_history.growth_by_time": 'growth',
    "_oi_growth_history.observation_time": 'result.observation_time',
    "_oi_growth_history.zscore_window_days": 'result.zscore_window_days',
    "_open_interest_growth_by_time.aggregate_by_time": 'aggregate',
    "_open_interest_growth_by_time.growth_window_days": 'result.growth_window_days',
    "calculate_add_score.inputs": 'AddScoreInput(new_structure_score=new_structure, flow_score=flow, positioning_score=run.positioning_score, momentum_score=momentum, risk_improvement_score=improvement.score)',
    "calculate_add_score.strategy_config": 'config',
    "calculate_capitulation_flag.config_metadata": "the frozen configuration's run metadata",
    "calculate_capitulation_flag.downside_return_min": 'capitulation_config.downside_return_min',
    "calculate_capitulation_flag.funding_zscore_max": 'capitulation_config.funding_zscore_max',
    "calculate_capitulation_flag.inputs": 'CapitulationFlagInput(range_percentile=range_percentile, downside_return=seven_day_return, liquidation_percentile=liquidation_percentile, volatility_percentile=volatility_percentile_value, funding_zscore=funding_z, systemic_shock=None)',
    "calculate_capitulation_flag.liquidation_percentile_min": 'capitulation_config.liquidation_percentile_min',
    "calculate_capitulation_flag.range_percentile_min": 'capitulation_config.range_percentile_min',
    "calculate_capitulation_flag.volatility_percentile_min": 'capitulation_config.volatility_percentile_min',
    "calculate_crowding_flag.basis_zscore_min": 'crowding_config.basis_zscore_min',
    "calculate_crowding_flag.config_metadata": "the frozen configuration's run metadata",
    "calculate_crowding_flag.entry_quality_penalty": 'crowding_config.entry_quality_penalty',
    "calculate_crowding_flag.funding_zscore_min": 'crowding_config.funding_zscore_min',
    "calculate_crowding_flag.inputs": 'CrowdingFlagInput(funding_zscore=funding_z, basis_zscore=basis_z, oi_intensity_percentile=oi_intensity_percentile)',
    "calculate_crowding_flag.oi_intensity_percentile_min": 'crowding_config.oi_intensity_percentile_min',
    "calculate_entry_conviction.inputs": 'EntryConvictionInput(trend_score=trend, flow_score=flow, positioning_score=positioning, volatility_score=volatility, structure_score=structure)',
    "calculate_entry_conviction.strategy_config": 'config',
    "calculate_euphoria_flag.basis_zscore_min": 'euphoria_config.basis_zscore_min',
    "calculate_euphoria_flag.config_metadata": "the frozen configuration's run metadata",
    "calculate_euphoria_flag.funding_zscore_min": 'euphoria_config.funding_zscore_min',
    "calculate_euphoria_flag.inputs": 'EuphoriaFlagInput(range_percentile=range_percentile, upside_return=seven_day_return, funding_zscore=funding_z, basis_zscore=basis_z, oi_intensity_percentile=oi_intensity_percentile, volatility_percentile=volatility_percentile_value, systemic_euphoria=None)',
    "calculate_euphoria_flag.oi_intensity_percentile_min": 'euphoria_config.oi_intensity_percentile_min',
    "calculate_euphoria_flag.range_percentile_min": 'euphoria_config.range_percentile_min',
    "calculate_euphoria_flag.upside_return_min": 'euphoria_config.upside_return_min',
    "calculate_euphoria_flag.volatility_percentile_min": 'euphoria_config.volatility_percentile_min',
    "calculate_flow_score.config_metadata": "the frozen configuration's run metadata",
    "calculate_flow_score.core_weights": "the frozen strategy configuration's scoring_weights.core_flow",
    "calculate_flow_score.full_weights": "the frozen strategy configuration's scoring_weights.full_flow",
    "calculate_flow_score.inputs": "FlowScoreInput(etf_norm_5_zscore=None, etf_norm_20_zscore=None, flow_accel_zscore=None, cvd_spread_zscore=None, spot_dominance_zscore=None); FlowScoreInput(etf_norm_5_zscore=z_values['FLOW_Z_ETF_NORM_5D'], etf_norm_20_zscore=z_values['FLOW_Z_ETF_NORM_20D'], flow_accel_zscore=z_values['FLOW_Z_FLOW_ACCEL'], cvd_spread_zscore=None, spot_dominance_zscore=None)",
    "calculate_hold_score.inputs": 'inputs',
    "calculate_hold_score.strategy_config": 'config',
    "calculate_orderliness_score.config_metadata": "the frozen configuration's run metadata",
    "calculate_orderliness_score.downside_return_min": "the owner's default",
    "calculate_orderliness_score.inputs": 'OrderlinessScoreInput(range_percentile=range_percentile, downside_return=seven_day_return, liquidation_percentile=liquidation_percentile, volatility_percentile=percentile.volatility_percentile)',
    "calculate_orderliness_score.liquidation_percentile_max": "the owner's default",
    "calculate_orderliness_score.range_percentile_max": "the owner's default",
    "calculate_orderliness_score.volatility_percentile_max": "the owner's default",
    "calculate_orderliness_score.weights": "the owner's default",
    "calculate_positioning_score.config_metadata": "the frozen configuration's run metadata",
    "calculate_positioning_score.inputs": 'PositioningScoreInput(funding_health=funding_score, oi_health=growth_score, basis_health=basis_score, leverage_health=intensity.health_score)',
    "calculate_positioning_score.weights": "the frozen strategy configuration's scoring_weights.positioning",
    "calculate_regime_classification.config_metadata": "the frozen configuration's run metadata",
    "calculate_regime_classification.score": 'smoothed.score',
    "calculate_regime_classification.thresholds": "the frozen strategy configuration's regime_thresholds",
    "calculate_regime_score.config_metadata": "the frozen configuration's run metadata",
    "calculate_regime_score.core_weights": "the frozen strategy configuration's scoring_weights.core_regime",
    "calculate_regime_score.full_weights": "the frozen strategy configuration's scoring_weights.full_regime",
    "calculate_regime_score.inputs": 'RegimeScoreInput(trend_score=trend, flow_score=flow, volatility_score=volatility, positioning_score=positioning)',
    "calculate_regime_smoothing.config_metadata": "the frozen configuration's run metadata",
    "calculate_regime_smoothing.inputs": 'RegimeSmoothingInput(previous_smoothed_score=previous, new_regime_score=score.score)',
    "calculate_regime_smoothing.new_weight": "the frozen strategy configuration's regime_smoothing.new_weight",
    "calculate_regime_smoothing.previous_weight": "the frozen strategy configuration's regime_smoothing.previous_weight",
    "calculate_stress_flag.basis_abs_zscore_min": 'stress_config.basis_abs_zscore_min',
    "calculate_stress_flag.block_new_trades": 'stress_config.block_new_trades',
    "calculate_stress_flag.config_metadata": "the frozen configuration's run metadata",
    "calculate_stress_flag.downside_return_min": 'stress_config.downside_return_min',
    "calculate_stress_flag.funding_abs_zscore_min": 'stress_config.funding_abs_zscore_min',
    "calculate_stress_flag.inputs": 'StressFlagInput(volatility_percentile=volatility_percentile_value, liquidation_percentile=liquidation_percentile, downside_return=seven_day_return, funding_zscore=funding_z, basis_zscore=basis_z, systemic_shock=None)',
    "calculate_stress_flag.liquidation_percentile_min": 'stress_config.liquidation_percentile_min',
    "calculate_stress_flag.max_exposure_multiplier": 'stress_config.max_exposure_multiplier',
    "calculate_stress_flag.volatility_percentile_min": 'stress_config.volatility_percentile_min',
    "calculate_trend_score.inputs": "TrendScoreInput(z_m4=values['TREND_Z_M4'], z_m12=values['TREND_Z_M12'], z_20w=values['TREND_Z_20W'], structure_score=structure_score, z_52h=values['TREND_Z_52H'])",
    "calculate_trend_score.weights": "the owner's default",
    "calculate_volatility_score.compressed_percentile_max": "the owner's default",
    "calculate_volatility_score.config_metadata": "the frozen configuration's run metadata",
    "calculate_volatility_score.disorderly_score_max": "the owner's default",
    "calculate_volatility_score.elevated_percentile_max": "the owner's default",
    "calculate_volatility_score.full_score_ratio": "the owner's default",
    "calculate_volatility_score.inputs": 'VolatilityScoreInput(compression_ratio=compression.compression_ratio, orderliness_score=orderliness.score, volatility_percentile=percentile.volatility_percentile)',
    "calculate_volatility_score.normal_percentile_max": "the owner's default",
    "calculate_volatility_score.weights": "the owner's default",
    "calculate_volatility_score.zero_score_ratio": "the owner's default",
    "classify_entry_action.score": 'conviction.score',
    "classify_entry_action.strategy_config": 'config',
    "classify_weekly_structure_from_weekly_bars.bars": "the track's fixed weekly sessions",
    "decision_greater_equal.left": 'flow.score',
    "decision_greater_equal.right": 'FLOW_SUPPORTIVE_MIN',
    "detect_bearish_distribution.config_metadata": "the frozen configuration's run metadata",
    "detect_bearish_distribution.inputs": 'BearishDistributionInput(regime_score=smoothed, trend_score=trend, flow_score=flow, positioning_score=positioning, structure_score=structure, entry_conviction_score=conviction.score, risk_reward=rr(BEARISH_DISTRIBUTION_SETUP), distribution_flagged=None, short_trigger_confirmed=None, stress_flagged=stress_flagged)',
    "detect_bearish_distribution.requirements": 'requirements.bearish_distribution',
    "detect_bull_trend_continuation.config_metadata": "the frozen configuration's run metadata",
    "detect_bull_trend_continuation.inputs": 'BullTrendContinuationInput(regime_score=smoothed, trend_score=trend, flow_score=flow, positioning_score=positioning, structure_score=structure, stress_flagged=stress_flagged, severe_crowding_flagged=severe_crowding, risk_reward=rr(BULL_TREND_CONTINUATION_SETUP))',
    "detect_bull_trend_continuation.requirements": 'requirements.bull_trend_continuation',
    "detect_bullish_reset.config_metadata": "the frozen configuration's run metadata",
    "detect_bullish_reset.inputs": "BullishResetInput(regime_score=smoothed, trend_score=trend, correction_from_local_high_fraction=correction, funding_health_history=_health_history(state.funding_health, funding_score, int(reset['funding_health_improving_days'])), oi_health_history=_health_history(state.oi_health, growth_score, int(reset['oi_health_stable_days'])), flow_accel_history=tuple(flow_accel_native), structure_score=structure, entry_trigger_confirmed=_reclaim_trigger(), entry_conviction_score=conviction.score, risk_reward=rr(BULLISH_RESET_SETUP))",
    "detect_bullish_reset.requirements": 'reset',
    "detect_capitulation_reversal.config_metadata": "the frozen configuration's run metadata",
    "detect_capitulation_reversal.inputs": 'CapitulationReversalInput(capitulation_flagged=capitulation_flagged, capitulation_detected_at=capitulation_at, confirmation_triggered=confirmed, confirmation_at=confirmed_at, structure_score=structure, entry_conviction_score=conviction.score, risk_reward=rr(CAPITULATION_REVERSAL_SETUP))',
    "detect_capitulation_reversal.requirements": 'requirements.capitulation_reversal',
    "etf_flow_acceleration.five_day_flow": 'five',
    "etf_flow_acceleration.twenty_day_flow": 'twenty',
    "evaluate_hard_veto.inputs": "HardVetoInput(data_quality_fail=bool(quality_failures), valid_structural_stop=True if stop.complete else None, reward_risk_passes=reward.passes if reward.complete else None, stress_flagged=stress_flagged, severe_crowding_flagged=severe_crowding, no_chase_blocked=no_chase.blocked if no_chase is not None and no_chase.complete else None, setup=setup, source_reason_codes={'data_quality_fail': tuple((code for failure in quality_failures for code in failure.reason_codes)), 'valid_structural_stop': tuple(stop.reason_codes), 'reward_risk_passes': tuple(reward.reason_codes), 'stress_flagged': tuple(stress_result.reason_codes), 'severe_crowding_flagged': tuple(crowding_result.reason_codes), 'no_chase_blocked': tuple(no_chase.reason_codes) if no_chase is not None else ('NO_CHASE_ZONE_MISSING',), 'setup': tuple(setups[setup].reason_codes)})",
    "evaluate_hard_veto.strategy_config": 'config',
    "failures_from_quality_reports.reports": "{'ohlcv_1h': ohlcv, 'derivatives': derivatives}",
    "fifty_two_week_high_distance_from_weekly_bars.bars": "the track's fixed weekly sessions",
    "four_week_momentum_from_daily_bars.bars": "the track's fixed daily sessions",
    "funding_health.as_of": 'the decision',
    "funding_health.average_window_days": "the owner's default",
    "funding_health.funding_rates": 'funding_rows',
    "funding_health.min_zscore_observations": "the owner's default",
    "funding_health.preferred_zscore": "the owner's default",
    "funding_health.zscore_width": "the owner's default",
    "funding_health.zscore_window_days": "the owner's default",
    "futures_basis_health.as_of": 'the decision',
    "futures_basis_health.basis_zscore_width": "the owner's default",
    "futures_basis_health.futures_basis_rows": 'basis_rows',
    "futures_basis_health.min_zscore_observations": "the owner's default",
    "futures_basis_health.preferred_basis_zscore": "the owner's default",
    "futures_basis_health.zscore_window_days": "the owner's default",
    "next_bar_timestamp.timeframe": 'member.source_timeframe; timeframe',
    "next_bar_timestamp.timestamp": 'item.timestamp; start',
    "normal_cdf_score.maximum": "the owner's default",
    "normal_cdf_score.mean": "the owner's default",
    "normal_cdf_score.minimum": "the owner's default",
    "normal_cdf_score.nan_policy": "the owner's default",
    "normal_cdf_score.standard_deviation": "the owner's default",
    "normal_cdf_score.values": 'float(z)',
    "open_interest_growth_health.as_of": 'the decision',
    "open_interest_growth_health.growth_window_days": "the owner's default",
    "open_interest_growth_health.growth_zscore_width": "the owner's default",
    "open_interest_growth_health.min_zscore_observations": "the owner's default",
    "open_interest_growth_health.open_interest_rows": 'oi_rows',
    "open_interest_growth_health.open_interest_unit": 'OPEN_INTEREST_UNIT',
    "open_interest_growth_health.preferred_growth_zscore": "the owner's default",
    "open_interest_growth_health.zscore_window_days": "the owner's default",
    "open_interest_intensity.as_of": 'the decision',
    "open_interest_intensity.market_caps": 'caps',
    "open_interest_intensity.min_percentile_observations": "the owner's default",
    "open_interest_intensity.open_interest_rows": 'oi_rows',
    "open_interest_intensity.open_interest_unit": 'OPEN_INTEREST_UNIT',
    "open_interest_intensity.percentile_window_days": "the owner's default",
    "price_momentum_from_daily_bars.bars": 'daily',
    "price_momentum_from_daily_bars.lookback_periods": 'RETURN_HORIZON_DAILY_BARS',
    "realized_volatility_from_daily_bars.annualization_periods": "the owner's default",
    "realized_volatility_from_daily_bars.as_of": 'bar.ingested_at; the decision',
    "realized_volatility_from_daily_bars.bars": "daily; the track's fixed daily sessions[:index + 1]",
    "realized_volatility_from_daily_bars.window_days": '20; window',
    "rolling_percentile.min_periods": 'UNIFORM_PERCENTILE_MIN_OBSERVATIONS',
    "rolling_percentile.values": '(*history, current)',
    "rolling_percentile.window": 'len(history)',
    "rolling_zscore.min_periods": 'UNIFORM_ZSCORE_MIN_OBSERVATIONS',
    "rolling_zscore.sample": 'False',
    "rolling_zscore.values": '(*history, current)',
    "rolling_zscore.window": 'len(history)',
    "spot_perp_cvd_spread.as_of": 'the decision',
    "spot_perp_cvd_spread.min_zscore_periods": "the owner's default",
    "spot_perp_cvd_spread.observations": 'shared.cvd_observations',
    "spot_perp_cvd_spread.zscore_window_periods": "the owner's default",
    "spot_perp_participation_from_rows.as_of": 'the decision',
    "spot_perp_participation_from_rows.growth_window_periods": "the owner's default",
    "spot_perp_participation_from_rows.min_zscore_periods": "the owner's default",
    "spot_perp_participation_from_rows.perp_volumes": 'shared.perp_volumes',
    "spot_perp_participation_from_rows.spot_bars": 'shared.spot_bars',
    "spot_perp_participation_from_rows.zscore_window_periods": "the owner's default",
    "true_ranges.bars": 'daily',
    "twelve_week_momentum_from_daily_bars.bars": "the track's fixed daily sessions",
    "twenty_week_ma_distance_from_weekly_bars.bars": "the track's fixed weekly sessions",
    "validate_derivatives_quality.as_of": 'the decision',
    "validate_derivatives_quality.config": "the owner's default",
    "validate_derivatives_quality.rows": 'rows',
    "validate_ohlcv_quality.as_of": 'the decision',
    "validate_ohlcv_quality.bars": 'track.quality_hours',
    "validate_ohlcv_quality.config": "the owner's default",
    "validate_ohlcv_quality.end": 'end - _HOUR',
    "validate_ohlcv_quality.start": 'start',
    "validate_ohlcv_quality.timeframe": "'1h'",
    "volatility_compression_ratio_from_results.results": "(rv['RV_7'], rv['RV_60'])",
    "volatility_percentile.as_of": 'the decision',
    "volatility_percentile.min_percentile_observations": "the owner's default",
    "volatility_percentile.percentile_window_days": "the owner's default",
    "volatility_percentile.results": "(*rv20_history, rv['RV_20'])",
    "volatility_percentile.source_feature_id": "the owner's default",
}


# S3R4-3, S3R5-2, S3R6-3, S3R7-2: every call expression in this module, in source
# order, with its complete argument binding. Where the callee resolves (an owner, a
# function or class this module defines, its constructor included, or one of its
# methods) each parameter is named, with the exact expression passed, or
# ``<default>`` where the call leaves it out; every other call is named by its callee
# expression, its arguments by position, keyword, ``*`` or ``**``. Mechanically derived
# from this module's source and checked against it by the stage-3 tests, so a change to
# any call's arguments changes the contract. (A statement that is not a call is outside
# it; the stage-5 freeze binds the exact module bytes.)
CALL_SITES: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    ('Decimal', (('#0', "'60'"),)),
    ('tuple', (('#0', 'INITIAL_FEATURE_NAMES'),)),
    ('frozenset', (('#0', '{BULL_TREND_CONTINUATION_SETUP, BULLISH_RESET_SETUP}'),)),
    ('frozenset', (('#0', "{'STRUCTURAL_INVALIDATION_INPUT_MISSING', 'VOLATILITY_BUFFER_INPUT_MISSING', 'INITIAL_STOP_INPUT_MISSING'}"),)),
    ('frozenset', (('#0', "{'distribution_flagged', 'short_trigger_confirmed'}"),)),
    ('tuple', (('#0', "_v1.TRADE_ELIGIBILITY_COMPOSITE_CONTRACT['authoritative_inputs']"),)),
    ('timedelta', (('days', '1'),)),
    ('timedelta', (('hours', '1'),)),
    ('type', (('#0', 'value'),)),
    ('value.is_finite', ()),
    ('CompositionRefused', (('#0', "'a non-finite Decimal has no record form'"),)),
    ('format', (('#0', 'value'), ('#1', "'f'"))),
    ('value.utcoffset', ()),
    ('CompositionRefused', (('#0', "'a naive datetime has no record form'"),)),
    ('value.astimezone', (('#0', 'UTC'),)),
    ('value.astimezone(UTC).isoformat', ()),
    ('str', (('#0', 'key'),)),
    ('_jsonable', (('value', 'item'),)),
    ('value.items', ()),
    ('_jsonable', (('value', 'item'),)),
    ('isinstance', (('#0', 'value'), ('#1', 'bool'))),
    ('isinstance', (('#0', 'value'), ('#1', 'int'))),
    ('isinstance', (('#0', 'value'), ('#1', 'str'))),
    ('isinstance', (('#0', 'value'), ('#1', 'Decimal'))),
    ('_jsonable', (('value', 'Decimal(value)'),)),
    ('Decimal', (('#0', 'value'),)),
    ('isinstance', (('#0', 'value'), ('#1', 'datetime'))),
    ('_jsonable', (('value', 'value.astimezone(UTC)'),)),
    ('value.astimezone', (('#0', 'UTC'),)),
    ('isinstance', (('#0', 'value'), ('#1', 'date'))),
    ('value.isoformat', ()),
    ('dataclasses.is_dataclass', (('#0', 'value'),)),
    ('isinstance', (('#0', 'value'), ('#1', 'type'))),
    ('hasattr', (('#0', 'value'), ('#1', "'as_record'"))),
    ('_jsonable', (('value', 'value.as_record()'),)),
    ('value.as_record', ()),
    ('_jsonable', (('value', 'dataclasses.asdict(value)'),)),
    ('dataclasses.asdict', (('#0', 'value'),)),
    ('isinstance', (('#0', 'value'), ('#1', 'Mapping'))),
    ('str', (('#0', 'key'),)),
    ('_jsonable', (('value', 'item'),)),
    ('value.items', ()),
    ('isinstance', (('#0', 'value'), ('#1', '(set, frozenset)'))),
    ('sorted', (('#0', '(_jsonable(item) for item in value)'), ('key', 'lambda item: json.dumps(item, sort_keys=True)'))),
    ('_jsonable', (('value', 'item'),)),
    ('json.dumps', (('#0', 'item'), ('sort_keys', 'True'))),
    ('isinstance', (('#0', 'value'), ('#1', '(list, tuple)'))),
    ('_jsonable', (('value', 'item'),)),
    ('isinstance', (('#0', 'value'), ('#1', 'float'))),
    ('repr', (('#0', 'value'),)),
    ('CompositionRefused', (('#0', "f'{type(value).__name__} has no record form'"),)),
    ('type', (('#0', 'value'),)),
    ('json.dumps', (('#0', '_jsonable(value)'), ('sort_keys', 'True'), ('separators', "(',', ':')"), ('ensure_ascii', 'True'), ('allow_nan', 'False'))),
    ('_jsonable', (('value', 'value'),)),
    ('hashlib.sha256', (('#0', "canonical_json(value).encode('ascii')"),)),
    ("hashlib.sha256(canonical_json(value).encode('ascii')).hexdigest", ()),
    ('canonical_json', (('value', 'value'),)),
    ('canonical_json(value).encode', (('#0', "'ascii'"),)),
    ('json.loads', (('#0', 'canonical_json(payload)'),)),
    ('canonical_json', (('value', 'payload'),)),
    ('CompositionRefused', (('#0', "'a payload cannot carry its own digest'"),)),
    ('digest', (('value', 'body'),)),
    ('bool', (('#0', "getattr(result, 'complete', True)"),)),
    ('getattr', (('#0', 'result'), ('#1', "'complete'"), ('#2', 'True'))),
    ('getattr', (('#0', 'result'), ('#1', "'feature_id'"), ('#2', 'None'))),
    ('list', (('#0', "getattr(result, 'reason_codes', ()) or ()"),)),
    ('getattr', (('#0', 'result'), ('#1', "'reason_codes'"), ('#2', '()'))),
    ('isinstance', (('#0', 'value'), ('#1', 'datetime'))),
    ('value.utcoffset', ()),
    ('CompositionRefused', (('#0', "f'{name} must be a timezone-aware datetime'"),)),
    ('value.astimezone', (('#0', 'UTC'),)),
    ('_utc', (('value', 'instant'), ('name', "'instant'"))),
    ('dataclass', (('frozen', 'True'),)),
    ('type', (('#0', 'None'),)),
    ('value.utcoffset', ()),
    ('CompositionRefused', (('#0', "'an input holds a naive datetime'"),)),
    ('value.astimezone', (('#0', 'UTC'),)),
    ('isinstance', (('#0', 'value'), ('#1', 'datetime'))),
    ('_utc_instant', (('value', 'value'),)),
    ('isinstance', (('#0', 'value'), ('#1', '_IMMUTABLE_SCALARS'))),
    ('isinstance', (('#0', 'value'), ('#1', '(list, tuple)'))),
    ('tuple', (('#0', '(_immutable_value(item) for item in value)'),)),
    ('_immutable_value', (('value', 'item'),)),
    ('CompositionRefused', (('#0', "f'an input holds a {type(value).__name__}, which can change under its digest'"),)),
    ('type', (('#0', 'value'),)),
    ('type', (('#0', 'row'),)),
    ('CompositionRefused', (('#0', "f'{kind.__name__} records only'"),)),
    ('dataclasses.fields', (('#0', 'row'),)),
    ('getattr', (('#0', 'row'), ('#1', 'item.name'))),
    ('_immutable_value', (('value', 'value'),)),
    ('dataclasses.replace', (('#0', 'row'), ('**', 'changes'))),
    ('dataclass', (('frozen', 'True'),)),
    ('_utc', (('value', 'self.decision_time'), ('name', "'decision_time'"))),
    ('is_daily_decision_instant', (('instant', 'decision'),)),
    ('CompositionRefused', (('#0', "'shared inputs belong to a daily decision instant'"),)),
    ('object.__setattr__', (('#0', 'self'), ('#1', "'decision_time'"), ('#2', 'decision'))),
    ('_SHARED_ROW_TYPES.items', ()),
    ('tuple', (('#0', '(_immutable_row(row, kind) for row in getattr(self, name))'),)),
    ('_immutable_row', (('row', 'row'), ('kind', 'kind'))),
    ('getattr', (('#0', 'self'), ('#1', 'name'))),
    ('CompositionRefused', (('#0', "f'{name}: {exc}'"),)),
    ('object.__setattr__', (('#0', 'self'), ('#1', 'name'), ('#2', 'rows'))),
    ('tuple', (('#0', 'self.etf_days'),)),
    ('type', (('#0', 'day'),)),
    ('isinstance', (('#0', 'day.observation_date'), ('#1', 'date'))),
    ('isinstance', (('#0', 'day.observation_date'), ('#1', 'datetime'))),
    ('CompositionRefused', (('#0', "'ETF days are EtfPublicationDay records'"),)),
    ('_immutable_row', (('row', 'window'), ('kind', 'EtfFlowFeatureResult'))),
    ('days.append', (('#0', 'EtfPublicationDay(day.observation_date, *windows)'),)),
    ('EtfPublicationDay', (('#0', 'day.observation_date'), ('*', 'windows'))),
    ('tuple', (('#0', 'days'),)),
    ('object.__setattr__', (('#0', 'self'), ('#1', "'etf_days'"), ('#2', 'days'))),
    ('any', (('#0', '(newer <= older for newer, older in zip(dates, dates[1:]))'),)),
    ('zip', (('#0', 'dates'), ('#1', 'dates[1:]'))),
    ('CompositionRefused', (('#0', "'ETF publication days run newest first, one each'"),)),
    ('isinstance', (('#0', 'liquidation'), ('#1', 'str'))),
    ('isinstance', (('#0', 'liquidation'), ('#1', 'Mapping'))),
    ('canonical_json', (('value', 'dict(liquidation)'),)),
    ('dict', (('#0', 'liquidation'),)),
    ('CompositionRefused', (('#0', '"the liquidation percentile is stage 2\'s record"'),)),
    ('isinstance', (('#0', 'json.loads(text)'), ('#1', 'dict'))),
    ('json.loads', (('#0', 'text'),)),
    ('CompositionRefused', (('#0', '"the liquidation percentile is stage 2\'s record"'),)),
    ('object.__setattr__', (('#0', 'self'), ('#1', "'liquidation_percentile'"), ('#2', 'text'))),
    ('tuple', (('#0', '((role, value) for role, value in self.reference_available)'),)),
    ('sorted', (('#0', '(role for role, _ in available)'),)),
    ('sorted', (('#0', '_v1.REFERENCE_ROLES'),)),
    ('any', (('#0', '(type(value) is not bool for _, value in available)'),)),
    ('type', (('#0', 'value'),)),
    ('CompositionRefused', (('#0', "'reference availability names both roles'"),)),
    ('object.__setattr__', (('#0', 'self'), ('#1', "'reference_available'"), ('#2', 'available'))),
    ('tuple', (('#0', '((_utc_instant(hour), value) for hour, value in self.bitstamp_hourly_volume)'),)),
    ('_utc_instant', (('value', 'hour'),)),
    ('len', (('#0', 'set(hours)'),)),
    ('set', (('#0', 'hours'),)),
    ('len', (('#0', 'hours'),)),
    ('sorted', (('#0', 'hours'),)),
    ('any', (('#0', '(type(value) is not Decimal for _, value in volumes)'),)),
    ('type', (('#0', 'value'),)),
    ('CompositionRefused', (('#0', "'Bitstamp hourly volume runs oldest first, one Decimal per hour'"),)),
    ('object.__setattr__', (('#0', 'self'), ('#1', "'bitstamp_hourly_volume'"), ('#2', 'volumes'))),
    ('len', (('#0', 'perp'),)),
    ('CompositionRefused', (('#0', "'the perp-volume rows mix timeframes; the plan names exactly one (Q44)'"),)),
    ('CompositionRefused', (('#0', '"SPOT_DOMINANCE\'s spot bars are at the perp-volume rows\' timeframe (Q38)"'),)),
    ('json.loads', (('#0', 'self.liquidation_percentile'),)),
    ('sealed', (('payload', "{'bitstamp_hourly_volume': [[hour, value] for hour, value in self.bitstamp_hourly_volume], 'cvd_observations': [item.as_record() for item in self.cvd_observations], 'decision_time': self.decision_time, 'etf_days': [{'five_day': day.five_day.as_record() if day.five_day is not None else None, 'observation_date': day.observation_date, 'twenty_day': day.twenty_day.as_record() if day.twenty_day is not None else None} for day in self.etf_days], 'funding_rates': [row.as_record() for row in self.funding_rates], 'futures_basis': [row.as_record() for row in self.futures_basis], 'liquidation_percentile': self.liquidation_record, 'market_caps': [row.as_record() for row in self.market_caps], 'open_interest': [row.as_record() for row in self.open_interest], 'perp_volumes': [row.as_record() for row in self.perp_volumes], 'reference_available': dict(self.reference_available), 'schema_version': INPUTS_RECORD_VERSION, 'spot_bars': [_bar_record(bar) for bar in self.spot_bars]}"),)),
    ('item.as_record', ()),
    ('day.five_day.as_record', ()),
    ('day.twenty_day.as_record', ()),
    ('row.as_record', ()),
    ('row.as_record', ()),
    ('row.as_record', ()),
    ('row.as_record', ()),
    ('row.as_record', ()),
    ('dict', (('#0', 'self.reference_available'),)),
    ('_bar_record', (('bar', 'bar'),)),
    ('SharedInputs.as_record', ()),
    ('dataclass', (('frozen', 'True'),)),
    ('object.__setattr__', (('#0', 'self'), ('#1', "'decision_time'"), ('#2', "_utc(self.decision_time, 'decision_time')"))),
    ('_utc', (('value', 'self.decision_time'), ('name', "'decision_time'"))),
    ('tuple', (('#0', '(_immutable_row(bar, OhlcvBar) for bar in getattr(self, name))'),)),
    ('_immutable_row', (('row', 'bar'), ('kind', 'OhlcvBar'))),
    ('getattr', (('#0', 'self'), ('#1', 'name'))),
    ('object.__setattr__', (('#0', 'self'), ('#1', 'name'), ('#2', 'bars'))),
    ('object.__setattr__', (('#0', 'self'), ('#1', "'decision_bar'"), ('#2', '_immutable_row(self.decision_bar, OhlcvBar)'))),
    ('_immutable_row', (('row', 'self.decision_bar'), ('kind', 'OhlcvBar'))),
    ('_utc', (('value', 'self.decision_time'), ('name', "'decision_time'"))),
    ('is_daily_decision_instant', (('instant', 'decision'),)),
    ('CompositionRefused', (('#0', "'track inputs belong to a daily decision instant'"),)),
    ('CompositionRefused', (('#0', 'f"a track\'s role is one of {_v1.REFERENCE_ROLES}"'),)),
    ('_day_close', (('decision_time', 'decision'),)),
    ('_day_close', (('decision_time', 'decision'),)),
    ('CompositionRefused', (('#0', '"the decision bar is the day\'s last hour, fixed at this decision, on the close clock"'),)),
    ('sorted', (('#0', 'set(stamps)'),)),
    ('set', (('#0', 'stamps'),)),
    ('any', (('#0', '(item.timeframe != timeframe for item in bars)'),)),
    ('CompositionRefused', (('#0', "f'the {name} sessions run oldest first, one per session'"),)),
    ('any', (('#0', '(max(next_bar_timestamp(item.timestamp, timeframe), item.ingested_at) > decision for item in bars)'),)),
    ('max', (('#0', 'next_bar_timestamp(item.timestamp, timeframe)'), ('#1', 'item.ingested_at'))),
    ('next_bar_timestamp', (('timestamp', 'item.timestamp'), ('timeframe', 'timeframe'))),
    ('CompositionRefused', (('#0', "f'a {name} session is not visible at the decision'"),)),
    ('_day_close', (('decision_time', 'decision'),)),
    ('any', (('#0', "(not start <= item.timestamp < _day_close(decision) or item.timeframe != '1h' for item in self.quality_hours)"),)),
    ('_day_close', (('decision_time', 'decision'),)),
    ('CompositionRefused', (('#0', '"the quality hours are the last completed UTC day\'s"'),)),
    ('sealed', (('payload', "{'daily': [_bar_record(bar) for bar in self.daily], 'decision_bar': _bar_record(self.decision_bar), 'decision_time': self.decision_time, 'monthly': [_bar_record(bar) for bar in self.monthly], 'quality_hours': [_bar_record(bar) for bar in self.quality_hours], 'role': self.role, 'schema_version': INPUTS_RECORD_VERSION, 'weekly': [_bar_record(bar) for bar in self.weekly]}"),)),
    ('_bar_record', (('bar', 'bar'),)),
    ('_bar_record', (('bar', 'self.decision_bar'),)),
    ('_bar_record', (('bar', 'bar'),)),
    ('_bar_record', (('bar', 'bar'),)),
    ('_bar_record', (('bar', 'bar'),)),
    ('TrackInputs.as_record', ()),
    ('dataclass', (('frozen', 'True'),)),
    ('dataclass', (('frozen', 'True'),)),
    ('field', (('default_factory', 'dict'),)),
    ('field', (('default_factory', 'dict'),)),
    ('field', (('default_factory', 'dict'),)),
    ('field', (('default_factory', 'dict'),)),
    ('sealed', (('payload', "{'armed': {key: {'decision_time': item.decision_time, 'entry_regime': item.entry_regime, 'position_size': item.position_size.as_record(), 'risk_budget': item.risk_budget.as_record(), 'source_id': item.source_id} for key, item in sorted(self.armed.items())}, 'capitulation_flags': {_jsonable(k): v for k, v in sorted(self.capitulation_flags.items())}, 'funding_health': {_jsonable(k): v for k, v in sorted(self.funding_health.items())}, 'lifecycle': self.lifecycle.as_record(), 'nav': self.nav, 'oi_health': {_jsonable(k): v for k, v in sorted(self.oi_health.items())}, 'previous_smoothed_regime': self.previous_smoothed_regime, 'prior_flow': self.prior_flow.as_record() if self.prior_flow is not None else None, 'schema_version': INPUTS_RECORD_VERSION}"),)),
    ('item.position_size.as_record', ()),
    ('item.risk_budget.as_record', ()),
    ('sorted', (('#0', 'self.armed.items()'),)),
    ('self.armed.items', ()),
    ('_jsonable', (('value', 'k'),)),
    ('sorted', (('#0', 'self.capitulation_flags.items()'),)),
    ('self.capitulation_flags.items', ()),
    ('_jsonable', (('value', 'k'),)),
    ('sorted', (('#0', 'self.funding_health.items()'),)),
    ('self.funding_health.items', ()),
    ('self.lifecycle.as_record', ()),
    ('_jsonable', (('value', 'k'),)),
    ('sorted', (('#0', 'self.oi_health.items()'),)),
    ('self.oi_health.items', ()),
    ('self.prior_flow.as_record', ()),
    ('dataclass', (('frozen', 'True'),)),
    ('dataclass', (('frozen', 'True'),)),
    ('tuple', (('#0', '(value for value in series[:-1] if value is not None)'),)),
    ('len', (('#0', 'history'),)),
    ('all', (('#0', '(value == history[0] for value in history)'),)),
    ('rolling_zscore', (('values', '(*history, current)'), ('window', 'len(history)'), ('min_periods', 'UNIFORM_ZSCORE_MIN_OBSERVATIONS'), ('sample', 'False'))),
    ('len', (('#0', 'history'),)),
    ('timedelta', (('days', 'UNIFORM_PERCENTILE_WINDOW_DAYS'),)),
    ('tuple', (('#0', '(value for moment, value in observations[:-1] if start <= moment < when and value is not None)'),)),
    ('len', (('#0', 'history'),)),
    ('rolling_percentile', (('values', '(*history, current)'), ('window', 'len(history)'), ('min_periods', 'UNIFORM_PERCENTILE_MIN_OBSERVATIONS'))),
    ('len', (('#0', 'history'),)),
    ('tuple', (('#0', 'sorted((item.name for item in dataclasses.fields(result.inputs) if getattr(result.inputs, item.name) is None))'),)),
    ('sorted', (('#0', '(item.name for item in dataclasses.fields(result.inputs) if getattr(result.inputs, item.name) is None)'),)),
    ('dataclasses.fields', (('#0', 'result.inputs'),)),
    ('getattr', (('#0', 'result.inputs'), ('#1', 'item.name'))),
    ('code.endswith', (('#0', "'_INPUT_MISSING'"),)),
    ('code.endswith', (('#0', "'_HISTORY_INSUFFICIENT'"),)),
    ('_incompleteness_codes', (('result', 'result'),)),
    ('len', (('#0', 'codes'),)),
    ('next', (('#0', 'iter(codes)'),)),
    ('next(iter(codes)).endswith', (('#0', "'_INPUT_MISSING'"),)),
    ('iter', (('#0', 'codes'),)),
    ('set', (('#0', 'detector_missing_inputs(result)'),)),
    ('detector_missing_inputs', (('result', 'result'),)),
    ('set', ()),
    ('allowed.add', (('#0', "'capitulation_detected_at'"),)),
    ('allowed.add', (('#0', "'confirmation_at'"),)),
    ('allowed.add', (('#0', "'risk_reward'"),)),
    ('bool', (('#0', 'missing'),)),
    ('dict', (('#0', 'flags'),)),
    ('range', (('#0', 'lag_days'), ('#1', '-1'), ('#2', '-1'))),
    ('states.get', (('#0', 'instant'),)),
    ('any', (('#0', '(states.get(instant) is None for instant in window)'),)),
    ('states.get', (('#0', 'instant'),)),
    ('states.get', (('#0', 'start - _DAY'),)),
    ('states.get', (('#0', 'start - _DAY'),)),
    ('isinstance', (('#0', 'track'), ('#1', 'TrackInputs'))),
    ('isinstance', (('#0', 'shared'), ('#1', 'SharedInputs'))),
    ('isinstance', (('#0', 'state'), ('#1', 'PreSlotState'))),
    ('CompositionRefused', (('#0', "'a composition takes TrackInputs, SharedInputs and PreSlotState'"),)),
    ('isinstance', (('#0', 'config'), ('#1', 'StrategyConfig'))),
    ('CompositionRefused', (('#0', "'a composition takes the frozen StrategyConfig'"),)),
    ('CompositionRefused', (('#0', "'the track and shared inputs belong to one decision'"),)),
    ('dict', (('#0', 'config.run_metadata()'),)),
    ('config.run_metadata', ()),
    ('_utc', (('value', 'track.decision_time'), ('name', "'decision_time'"))),
    ('self.causes.setdefault', (('#0', 'component'), ('#1', '[]'))),
    ('self.causes[component].append', (('#0', 'code'),)),
    ('_DailyRun._data_quality', ()),
    ('_DailyRun._trend', ()),
    ('_DailyRun._flow', ()),
    ('_DailyRun._positioning', ()),
    ('_DailyRun._volatility', ()),
    ('_DailyRun._regime', (('trend', 'trend'), ('flow', 'flow'), ('volatility', 'volatility'), ('positioning', 'positioning'))),
    ('_DailyRun._flags', ()),
    ('_DailyRun._geometry', ()),
    ('ratio_resolved_without_value', (('geometry_item', "geometry['per_setup'][setup]"),)),
    ('_DailyRun._structure', (('geometry', 'geometry'),)),
    ('_DailyRun._keep', (('label', "'entry_conviction'"), ('result', 'calculate_entry_conviction(EntryConvictionInput(trend_score=trend, flow_score=flow, positioning_score=positioning, volatility_score=volatility, structure_score=structure), strategy_config=self.config)'))),
    ('calculate_entry_conviction', (('inputs', 'EntryConvictionInput(trend_score=trend, flow_score=flow, positioning_score=positioning, volatility_score=volatility, structure_score=structure)'), ('strategy_config', 'self.config'))),
    ('EntryConvictionInput', (('trend_score', 'trend'), ('flow_score', 'flow'), ('positioning_score', 'positioning'), ('volatility_score', 'volatility'), ('structure_score', 'structure'))),
    ('_DailyRun._keep', (('label', "'entry_action'"), ('result', 'classify_entry_action(conviction.score, strategy_config=self.config)'))),
    ('classify_entry_action', (('score', 'conviction.score'), ('strategy_config', 'self.config'))),
    ('dict', (('#0', 'zip(COMPONENT_NAMES, (trend, flow, positioning, volatility, structure))'),)),
    ('zip', (('#0', 'COMPONENT_NAMES'), ('#1', '(trend, flow, positioning, volatility, structure)'))),
    ('self.features.update', (('#0', "{'TREND_SCORE': trend, 'FLOW_SCORE': flow, 'POSITIONING_SCORE': positioning, 'VOLATILITY_SCORE': volatility, 'STRUCTURE_SCORE': structure}"),)),
    ('_DailyRun._setups', (('geometry', 'geometry'), ('structure', 'structure'), ('conviction', 'conviction'))),
    ('_DailyRun._selection', (('setups', 'setups'),)),
    ('_DailyRun._sizing', (('selection', 'selection'), ('geometry', 'geometry'), ('conviction', 'conviction'))),
    ('_DailyRun._gates', (('selection', 'selection'), ('geometry', 'geometry'), ('setups', 'setups'))),
    ('_DailyRun._permission', (('setups', 'setups'), ('selection', 'selection'), ('conviction', 'conviction'), ('bucket', 'bucket'), ('regime', 'regime'), ('geometry', 'geometry'), ('gates', 'gates'), ('sizing', 'sizing'))),
    ('_ManagementRun', (('run', 'self'),)),
    ('_ManagementRun.run', ()),
    ('_DailyRun._entry_envelope', (('permission', 'permission'), ('components', 'components'), ('geometry', 'geometry'), ('selection', 'selection'), ('conviction', 'conviction'), ('bucket', 'bucket'))),
    ('ArmedEntry', (('source_id', 'intent.source_id'), ('decision_time', 'self.t'), ('entry_regime', "regime['classification'] if regime['complete'] else None"), ('risk_budget', "sizing['budget']"), ('position_size', "sizing['size']"))),
    ('sealed', (('payload', "{'components': components, 'composition_version': COMPOSITION_VERSION, 'causes': {key: list(value) for key, value in sorted(self.causes.items())}, 'data_quality': self.quality_record, 'decision_bar': self.track.decision_bar.as_record(), 'decision_time': self.t, 'entry_action': {'bucket': bucket.action, 'complete': bucket.complete, 'score': conviction.score}, 'envelope': envelope, 'features': self.features, 'flags': flags, 'gates': gates['record'], 'geometry': geometry['record'], 'guard_refusals': self.guard_refusals, 'intent': intent.as_record() if intent is not None else None, 'management': management['record'] if management is not None else None, 'owner_results': {label: _summary(result) for label, result in sorted(self.results.items())}, 'pending_add': pending_add.intent.as_record() if pending_add is not None else None, 'permission': permission, 'pre_slot_state_sha256': self.state.as_record()[DIGEST_FIELD], 'price': self.price, 'regime': regime, 'role': self.role, 'schema_version': DECISION_RECORD_VERSION, 'selection': selection['record'], 'setups': {setup: {'evaluable': detector_evaluable(result, ratio_resolved=self.ratio_resolved[setup]), 'ratio_resolved_without_value': self.ratio_resolved[setup], 'missing_inputs': list(detector_missing_inputs(result)), 'record': result.as_record(), 'state': detector_state(result)} for setup, result in setups.items()}, 'shared_inputs_sha256': self.shared.sha256, 'sizing': sizing['record'], 'strategy_config_sha256': digest(self.config), 'track_inputs_sha256': self.track.sha256}"),)),
    ('list', (('#0', 'value'),)),
    ('sorted', (('#0', 'self.causes.items()'),)),
    ('self.causes.items', ()),
    ('self.track.decision_bar.as_record', ()),
    ('intent.as_record', ()),
    ('_summary', (('result', 'result'),)),
    ('sorted', (('#0', 'self.results.items()'),)),
    ('self.results.items', ()),
    ('pending_add.intent.as_record', ()),
    ('self.state.as_record', ()),
    ('detector_evaluable', (('result', 'result'), ('ratio_resolved', 'self.ratio_resolved[setup]'))),
    ('list', (('#0', 'detector_missing_inputs(result)'),)),
    ('detector_missing_inputs', (('result', 'result'),)),
    ('result.as_record', ()),
    ('detector_state', (('result', 'result'),)),
    ('setups.items', ()),
    ('digest', (('value', 'self.config'),)),
    ('DailyDecision', (('record', 'record'), ('intent', 'intent'), ('pending_add', 'pending_add'), ('capitulation_flag', 'self.capitulation_now'), ('funding_health', 'self.funding_score'), ('oi_health', 'self.growth_score'), ('flow', 'self.flow_result'), ('smoothed_regime', "regime['smoothed_score']"), ('armed', 'armed'), ('trail_inputs', "management.get('trail_inputs') if management is not None else None"))),
    ('management.get', (('#0', "'trail_inputs'"),)),
    ('_day_close', (('decision_time', 'self.t'),)),
    ('validate_ohlcv_quality', (('bars', 'self.track.quality_hours'), ('start', 'start'), ('end', 'end - _HOUR'), ('timeframe', "'1h'"), ('as_of', 'self.t'), ('config', '<default>'))),
    ('tuple', (('#0', '(row for family in (self.shared.funding_rates, self.shared.open_interest, self.shared.perp_volumes) for row in family if row.available_at <= self.t and start < row.observation_time <= end)'),)),
    ('validate_derivatives_quality', (('rows', 'rows'), ('as_of', 'self.t'), ('config', '<default>'))),
    ('failures_from_quality_reports', (('reports', "{'ohlcv_1h': ohlcv, 'derivatives': derivatives}"),)),
    ('bool', (('#0', 'self.quality_failures'),)),
    ('list', (('#0', 'failure.reason_codes'),)),
    ('four_week_momentum_from_daily_bars', (('bars', 'self.daily'),)),
    ('twelve_week_momentum_from_daily_bars', (('bars', 'self.daily'),)),
    ('twenty_week_ma_distance_from_weekly_bars', (('bars', 'self.weekly'),)),
    ('fifty_two_week_high_distance_from_weekly_bars', (('bars', 'self.weekly'),)),
    ('classify_weekly_structure_from_weekly_bars', (('bars', 'self.weekly'),)),
    ('self.features.update', (('#0', "{'MOMENTUM_4W': m4[-1] if m4 else None, 'MOMENTUM_12W': m12[-1] if m12 else None, 'MA_DISTANCE_20W': d20[-1] if d20 else None, 'HIGH_DISTANCE_52W': self.high_distance}"),)),
    ('uniform_zscore', (('series', 'series'), ('input_id', 'input_id'))),
    ('_DailyRun._cause', (('component', "'trend'"), ('code', 'cause'))),
    ('_DailyRun._cause', (('component', "'trend'"), ('code', "'WEEKLY_STRUCTURE_INSUFFICIENT_HISTORY'"))),
    ('any', (('#0', '(value is None for value in values.values())'),)),
    ('values.values', ()),
    ('_DailyRun._keep', (('label', "'trend_score'"), ('result', "calculate_trend_score(TrendScoreInput(z_m4=values['TREND_Z_M4'], z_m12=values['TREND_Z_M12'], z_20w=values['TREND_Z_20W'], structure_score=structure_score, z_52h=values['TREND_Z_52H']))"))),
    ('calculate_trend_score', (('inputs', "TrendScoreInput(z_m4=values['TREND_Z_M4'], z_m12=values['TREND_Z_M12'], z_20w=values['TREND_Z_20W'], structure_score=structure_score, z_52h=values['TREND_Z_52H'])"), ('weights', '<default>'))),
    ('TrendScoreInput', (('z_m4', "values['TREND_Z_M4']"), ('z_m12', "values['TREND_Z_M12']"), ('z_20w', "values['TREND_Z_20W']"), ('structure_score', 'structure_score'), ('z_52h', "values['TREND_Z_52H']"))),
    ('_DailyRun._keep', (('label', "'cvd_spread'"), ('result', 'spot_perp_cvd_spread(self.shared.cvd_observations, as_of=self.t)'))),
    ('spot_perp_cvd_spread', (('observations', 'self.shared.cvd_observations'), ('as_of', 'self.t'), ('zscore_window_periods', '<default>'), ('min_zscore_periods', '<default>'))),
    ('_DailyRun._keep', (('label', "'spot_perp_participation'"), ('result', 'spot_perp_participation_from_rows(self.shared.spot_bars, self.shared.perp_volumes, as_of=self.t)'))),
    ('spot_perp_participation_from_rows', (('spot_bars', 'self.shared.spot_bars'), ('perp_volumes', 'self.shared.perp_volumes'), ('as_of', 'self.t'), ('growth_window_periods', '<default>'), ('zscore_window_periods', '<default>'), ('min_zscore_periods', '<default>'))),
    ('_DailyRun._flow_zscores', ()),
    ('_DailyRun._keep', (('label', "'flow_score'"), ('result', "calculate_flow_score(FlowScoreInput(etf_norm_5_zscore=z_values['FLOW_Z_ETF_NORM_5D'], etf_norm_20_zscore=z_values['FLOW_Z_ETF_NORM_20D'], flow_accel_zscore=z_values['FLOW_Z_FLOW_ACCEL'], cvd_spread_zscore=None, spot_dominance_zscore=None), core_weights=dict(self.config.scoring_weights.core_flow), full_weights=dict(self.config.scoring_weights.full_flow), config_metadata=self.metadata)"))),
    ('calculate_flow_score', (('inputs', "FlowScoreInput(etf_norm_5_zscore=z_values['FLOW_Z_ETF_NORM_5D'], etf_norm_20_zscore=z_values['FLOW_Z_ETF_NORM_20D'], flow_accel_zscore=z_values['FLOW_Z_FLOW_ACCEL'], cvd_spread_zscore=None, spot_dominance_zscore=None)"), ('core_weights', 'dict(self.config.scoring_weights.core_flow)'), ('full_weights', 'dict(self.config.scoring_weights.full_flow)'), ('config_metadata', 'self.metadata'))),
    ('FlowScoreInput', (('etf_norm_5_zscore', "z_values['FLOW_Z_ETF_NORM_5D']"), ('etf_norm_20_zscore', "z_values['FLOW_Z_ETF_NORM_20D']"), ('flow_accel_zscore', "z_values['FLOW_Z_FLOW_ACCEL']"), ('cvd_spread_zscore', 'None'), ('spot_dominance_zscore', 'None'))),
    ('dict', (('#0', 'self.config.scoring_weights.core_flow'),)),
    ('dict', (('#0', 'self.config.scoring_weights.full_flow'),)),
    ('int', (('#0', "self.config.setup_requirements.bullish_reset['flow_accel_improving_days']"),)),
    ('enumerate', (('#0', 'days'),)),
    ('etf_flow_acceleration', (('five_day_flow', 'five'), ('twenty_day_flow', 'twenty'))),
    ('_DailyRun._keep', (('label', "'etf_flow_acceleration'"), ('result', 'accel'))),
    ('_DailyRun._keep', (('label', "'etf_flow_5d'"), ('result', 'five'))),
    ('_DailyRun._keep', (('label', "'etf_flow_20d'"), ('result', 'twenty'))),
    ('self.features.update', (('#0', "{'ETF_NORM_5D': n5, 'ETF_NORM_20D': n20, 'FLOW_ACCEL': accel_value}"),)),
    ('series[key].append', (('#0', 'value'),)),
    ('len', (('#0', 'native_accel'),)),
    ('native_accel.append', (('#0', 'accel_value'),)),
    ('tuple', (('#0', 'reversed(native_accel)'),)),
    ('reversed', (('#0', 'native_accel'),)),
    ('tuple', (('#0', 'reversed(series[key])'),)),
    ('reversed', (('#0', 'series[key]'),)),
    ('uniform_zscore', (('series', 'chronological'), ('input_id', 'input_id'))),
    ('_DailyRun._cause', (('component', "'flow'"), ('code', 'cause'))),
    ('tuple', (('#0', '(row for row in rows if row.available_at <= self.t)'),)),
    ('tuple', (('#0', "(row for row in rows if (unit is None or row.open_interest_unit == unit) and row.as_record()['available_at'] <= self.t and (row.as_record()['observation_time'] <= self.t))"),)),
    ('row.as_record', ()),
    ('row.as_record', ()),
    ('_DailyRun._visible', (('rows', 'self.shared.funding_rates'),)),
    ('_DailyRun._visible', (('rows', 'self.shared.futures_basis'),)),
    ('_DailyRun._visible', (('rows', 'self.shared.open_interest'),)),
    ('tuple', (('#0', '(cap for cap in self.shared.market_caps if cap.available_at <= self.t)'),)),
    ('_DailyRun._keep', (('label', "'funding_health'"), ('result', 'funding_health(funding_rows, as_of=self.t)'))),
    ('funding_health', (('funding_rates', 'funding_rows'), ('as_of', 'self.t'), ('average_window_days', '<default>'), ('zscore_window_days', '<default>'), ('min_zscore_observations', '<default>'), ('preferred_zscore', '<default>'), ('zscore_width', '<default>'))),
    ('_DailyRun._keep', (('label', "'futures_basis_health'"), ('result', 'futures_basis_health(basis_rows, as_of=self.t)'))),
    ('futures_basis_health', (('futures_basis_rows', 'basis_rows'), ('as_of', 'self.t'), ('zscore_window_days', '<default>'), ('min_zscore_observations', '<default>'), ('preferred_basis_zscore', '<default>'), ('basis_zscore_width', '<default>'))),
    ('_DailyRun._keep', (('label', "'open_interest_growth_health'"), ('result', 'open_interest_growth_health(oi_rows, as_of=self.t, open_interest_unit=OPEN_INTEREST_UNIT)'))),
    ('open_interest_growth_health', (('open_interest_rows', 'oi_rows'), ('as_of', 'self.t'), ('open_interest_unit', 'OPEN_INTEREST_UNIT'), ('growth_window_days', '<default>'), ('zscore_window_days', '<default>'), ('min_zscore_observations', '<default>'), ('preferred_growth_zscore', '<default>'), ('growth_zscore_width', '<default>'))),
    ('_DailyRun._keep', (('label', "'open_interest_intensity'"), ('result', 'open_interest_intensity(oi_rows, caps, as_of=self.t, open_interest_unit=OPEN_INTEREST_UNIT)'))),
    ('open_interest_intensity', (('open_interest_rows', 'oi_rows'), ('market_caps', 'caps'), ('as_of', 'self.t'), ('open_interest_unit', 'OPEN_INTEREST_UNIT'), ('percentile_window_days', '<default>'), ('min_percentile_observations', '<default>'))),
    ('_DailyRun._guard_funding', (('rows', 'funding_rows'), ('result', 'funding'))),
    ('_DailyRun._guard_basis', (('rows', 'basis_rows'), ('result', 'basis'))),
    ('_DailyRun._guard_growth', (('rows', 'oi_rows'), ('result', 'growth'))),
    ('self.features.update', (('#0', "{'FUNDING_7D_AVG': funding.funding_7d_avg, 'FUNDING_ZSCORE_180D': self.funding_z, 'FUNDING_HEALTH': self.funding_score, 'OI_GROWTH_7D': growth.oi_growth, 'OI_GROWTH_ZSCORE_180D': self.oi_growth_z, 'OI_GROWTH_HEALTH': self.growth_score, 'OI_INTENSITY': intensity.oi_intensity, 'OI_INTENSITY_PERCENTILE_180D': intensity.oi_intensity_percentile, 'FUTURES_BASIS_AVG': basis.annualized_basis_rate_avg, 'FUTURES_BASIS_ZSCORE_180D': self.basis_z, 'FUTURES_BASIS_HEALTH': basis_score}"),)),
    ('_DailyRun._keep', (('label', "'positioning_score'"), ('result', 'calculate_positioning_score(PositioningScoreInput(funding_health=self.funding_score, oi_health=self.growth_score, basis_health=basis_score, leverage_health=intensity.health_score), weights=dict(self.config.scoring_weights.positioning), config_metadata=self.metadata)'))),
    ('calculate_positioning_score', (('inputs', 'PositioningScoreInput(funding_health=self.funding_score, oi_health=self.growth_score, basis_health=basis_score, leverage_health=intensity.health_score)'), ('weights', 'dict(self.config.scoring_weights.positioning)'), ('config_metadata', 'self.metadata'))),
    ('PositioningScoreInput', (('funding_health', 'self.funding_score'), ('oi_health', 'self.growth_score'), ('basis_health', 'basis_score'), ('leverage_health', 'intensity.health_score'))),
    ('dict', (('#0', 'self.config.scoring_weights.positioning'),)),
    ('self.guard_refusals.append', (('#0', "{'guard_id': guard_id, 'history_observation_count': result.history_observation_count, 'observation_time': result.observation_time, 'owner': owner, 'reason_code': code}"),)),
    ('_DailyRun._cause', (('component', "'positioning'"), ('code', 'code'))),
    ('len', (('#0', 'history'),)),
    ('CompositionRefused', (('#0', 'f"{result.feature_id}: the guard\'s history disagrees with the owner result"'),)),
    ('_funding_averages_by_time', (('funding_rates', 'self._owner_visible(rows)'), ('average_window_days', 'result.average_window_days'))),
    ('_DailyRun._owner_visible', (('rows', 'rows'), ('unit', '<default>'))),
    ('_funding_average_history', (('funding_averages', 'averages'), ('observation_time', 'result.observation_time'), ('zscore_window_days', 'result.zscore_window_days'))),
    ('_DailyRun._check_history', (('history', 'history'), ('latest', 'max(averages) if averages else None'), ('result', 'result'))),
    ('max', (('#0', 'averages'),)),
    ('all', (('#0', '(value == history[0] for value in history)'),)),
    ('_DailyRun._refuse', (('guard_id', "'FUNDING_HEALTH_ZERO_VARIANCE_GUARD_V1'"), ('owner', "'funding_health'"), ('code', "'FUNDING_HEALTH_ZERO_VARIANCE'"), ('result', 'result'))),
    ('_futures_basis_averages_by_time', (('futures_basis_rows', 'self._owner_visible(rows)'),)),
    ('_DailyRun._owner_visible', (('rows', 'rows'), ('unit', '<default>'))),
    ('_futures_basis_history', (('averages_by_time', 'averages'), ('observation_time', 'result.observation_time'), ('zscore_window_days', 'result.zscore_window_days'))),
    ('_DailyRun._check_history', (('history', 'history'), ('latest', 'max(averages) if averages else None'), ('result', 'result'))),
    ('max', (('#0', 'averages'),)),
    ('all', (('#0', '(value == history[0] for value in history)'),)),
    ('_DailyRun._refuse', (('guard_id', "'FUTURES_BASIS_ZERO_VARIANCE_GUARD_V1'"), ('owner', "'futures_basis_health'"), ('code', "'FUTURES_BASIS_ZERO_VARIANCE'"), ('result', 'result'))),
    ('_aggregate_open_interest_by_time', (('open_interest_rows', 'self._owner_visible(rows, unit=result.open_interest_unit)'),)),
    ('_DailyRun._owner_visible', (('rows', 'rows'), ('unit', 'result.open_interest_unit'))),
    ('_open_interest_growth_by_time', (('aggregate_by_time', 'aggregate'), ('growth_window_days', 'result.growth_window_days'))),
    ('_oi_growth_history', (('growth_by_time', 'growth'), ('observation_time', 'result.observation_time'), ('zscore_window_days', 'result.zscore_window_days'))),
    ('_DailyRun._check_history', (('history', 'history'), ('latest', 'max(aggregate) if aggregate else None'), ('result', 'result'))),
    ('max', (('#0', 'aggregate'),)),
    ('all', (('#0', '(value == history[0] for value in history)'),)),
    ('_DailyRun._refuse', (('guard_id', "'OI_GROWTH_ZERO_VARIANCE_GUARD_V1'"), ('owner', "'open_interest_growth_health'"), ('code', "'OI_GROWTH_ZERO_VARIANCE'"), ('result', 'result'))),
    ('_DailyRun._keep', (('label', 'name.lower()'), ('result', 'realized_volatility_from_daily_bars(daily, as_of=self.t, window_days=window)'))),
    ('name.lower', ()),
    ('realized_volatility_from_daily_bars', (('bars', 'daily'), ('as_of', 'self.t'), ('window_days', 'window'), ('annualization_periods', '<default>'))),
    ('timedelta', (('days', 'DEFAULT_VOLATILITY_PERCENTILE_WINDOW_DAYS + 1'),)),
    ('tuple', (('#0', '(self._rv20_at(index) for index, bar in enumerate(daily[:-1]) if bar.timestamp >= history_start)'),)),
    ('_DailyRun._rv20_at', (('index', 'index'),)),
    ('enumerate', (('#0', 'daily[:-1]'),)),
    ('_DailyRun._keep', (('label', "'volatility_percentile'"), ('result', "volatility_percentile((*rv20_history, rv['RV_20']), as_of=self.t)"))),
    ('volatility_percentile', (('results', "(*rv20_history, rv['RV_20'])"), ('as_of', 'self.t'), ('source_feature_id', '<default>'), ('percentile_window_days', '<default>'), ('min_percentile_observations', '<default>'))),
    ('_DailyRun._keep', (('label', "'volatility_compression'"), ('result', "volatility_compression_ratio_from_results((rv['RV_7'], rv['RV_60']))"))),
    ('volatility_compression_ratio_from_results', (('results', "(rv['RV_7'], rv['RV_60'])"),)),
    ('_DailyRun._range_percentile', ()),
    ('_DailyRun._cause', (('component', "'volatility'"), ('code', 'cause'))),
    ('price_momentum_from_daily_bars', (('bars', 'daily'), ('lookback_periods', 'RETURN_HORIZON_DAILY_BARS'))),
    ('_DailyRun._cause', (('component', "'volatility'"), ('code', "'DOWNSIDE_RETURN_INPUT_MISSING'"))),
    ('_DailyRun._liquidation_percentile', ()),
    ('_DailyRun._keep', (('label', "'orderliness'"), ('result', 'calculate_orderliness_score(OrderlinessScoreInput(range_percentile=self.range_percentile, downside_return=self.seven_day_return, liquidation_percentile=self.liquidation_percentile, volatility_percentile=percentile.volatility_percentile), config_metadata=self.metadata)'))),
    ('calculate_orderliness_score', (('inputs', 'OrderlinessScoreInput(range_percentile=self.range_percentile, downside_return=self.seven_day_return, liquidation_percentile=self.liquidation_percentile, volatility_percentile=percentile.volatility_percentile)'), ('weights', '<default>'), ('range_percentile_max', '<default>'), ('downside_return_min', '<default>'), ('liquidation_percentile_max', '<default>'), ('volatility_percentile_max', '<default>'), ('config_metadata', 'self.metadata'))),
    ('OrderlinessScoreInput', (('range_percentile', 'self.range_percentile'), ('downside_return', 'self.seven_day_return'), ('liquidation_percentile', 'self.liquidation_percentile'), ('volatility_percentile', 'percentile.volatility_percentile'))),
    ('_DailyRun._keep', (('label', "'volatility_score'"), ('result', 'calculate_volatility_score(VolatilityScoreInput(compression_ratio=compression.compression_ratio, orderliness_score=orderliness.score, volatility_percentile=percentile.volatility_percentile), config_metadata=self.metadata)'))),
    ('calculate_volatility_score', (('inputs', 'VolatilityScoreInput(compression_ratio=compression.compression_ratio, orderliness_score=orderliness.score, volatility_percentile=percentile.volatility_percentile)'), ('weights', '<default>'), ('full_score_ratio', '<default>'), ('zero_score_ratio', '<default>'), ('compressed_percentile_max', '<default>'), ('normal_percentile_max', '<default>'), ('elevated_percentile_max', '<default>'), ('disorderly_score_max', '<default>'), ('config_metadata', 'self.metadata'))),
    ('VolatilityScoreInput', (('compression_ratio', 'compression.compression_ratio'), ('orderliness_score', 'orderliness.score'), ('volatility_percentile', 'percentile.volatility_percentile'))),
    ('realized_volatility_from_daily_bars', (('bars', 'self.daily[:index + 1]'), ('as_of', 'bar.ingested_at'), ('window_days', '20'), ('annualization_periods', '<default>'))),
    ('true_ranges', (('bars', 'daily'),)),
    ('enumerate', (('#0', 'daily'),)),
    ('observations.append', (('#0', '(bar.timestamp, value)'),)),
    ('uniform_percentile', (('observations', 'observations'), ('input_id', "'RANGE_PERCENTILE'"))),
    ('_DailyRun._cause', (('component', "'volatility'"), ('code', "'LIQUIDATION_PERCENTILE_INPUT_MISSING'"))),
    ('_utc', (('value', "datetime.fromisoformat(record.get('decision_time'))"), ('name', "'liquidation decision time'"))),
    ('datetime.fromisoformat', (('#0', "record.get('decision_time')"),)),
    ('record.get', (('#0', "'decision_time'"),)),
    ('CompositionRefused', (('#0', "'the liquidation percentile names no decision'"),)),
    ('CompositionRefused', (('#0', "'the liquidation percentile belongs to another decision'"),)),
    ('record.get', (('#0', "'liquidation_percentile'"),)),
    ('record.get', (('#0', "'reason_codes'"),)),
    ('_DailyRun._cause', (('component', "'volatility'"), ('code', 'code'))),
    ('Decimal', (('#0', 'value'),)),
    ('_DailyRun._keep', (('label', "'regime_score'"), ('result', 'calculate_regime_score(RegimeScoreInput(trend_score=trend, flow_score=flow, volatility_score=volatility, positioning_score=positioning), core_weights=dict(self.config.scoring_weights.core_regime), full_weights=dict(self.config.scoring_weights.full_regime), config_metadata=self.metadata)'))),
    ('calculate_regime_score', (('inputs', 'RegimeScoreInput(trend_score=trend, flow_score=flow, volatility_score=volatility, positioning_score=positioning)'), ('core_weights', 'dict(self.config.scoring_weights.core_regime)'), ('full_weights', 'dict(self.config.scoring_weights.full_regime)'), ('config_metadata', 'self.metadata'))),
    ('RegimeScoreInput', (('trend_score', 'trend'), ('flow_score', 'flow'), ('volatility_score', 'volatility'), ('positioning_score', 'positioning'), ('macro_score', '<default>'), ('onchain_score', '<default>'), ('liquidity_score', '<default>'))),
    ('dict', (('#0', 'self.config.scoring_weights.core_regime'),)),
    ('dict', (('#0', 'self.config.scoring_weights.full_regime'),)),
    ('_DailyRun._keep', (('label', "'regime_smoothing'"), ('result', 'calculate_regime_smoothing(RegimeSmoothingInput(previous_smoothed_score=previous, new_regime_score=score.score), previous_weight=self.config.regime_smoothing.previous_weight, new_weight=self.config.regime_smoothing.new_weight, config_metadata=self.metadata)'))),
    ('calculate_regime_smoothing', (('inputs', 'RegimeSmoothingInput(previous_smoothed_score=previous, new_regime_score=score.score)'), ('previous_weight', 'self.config.regime_smoothing.previous_weight'), ('new_weight', 'self.config.regime_smoothing.new_weight'), ('config_metadata', 'self.metadata'))),
    ('RegimeSmoothingInput', (('previous_smoothed_score', 'previous'), ('new_regime_score', 'score.score'))),
    ('_DailyRun._keep', (('label', "'regime_classification'"), ('result', 'calculate_regime_classification(smoothed.score, thresholds=self.config.regime_thresholds, config_metadata=self.metadata)'))),
    ('calculate_regime_classification', (('score', 'smoothed.score'), ('thresholds', 'self.config.regime_thresholds'), ('config_metadata', 'self.metadata'))),
    ('_DailyRun._keep', (('label', "'stress'"), ('result', 'calculate_stress_flag(StressFlagInput(volatility_percentile=self.volatility_percentile_value, liquidation_percentile=self.liquidation_percentile, downside_return=self.seven_day_return, funding_zscore=self.funding_z, basis_zscore=self.basis_z, systemic_shock=None), volatility_percentile_min=stress_config.volatility_percentile_min, liquidation_percentile_min=stress_config.liquidation_percentile_min, downside_return_min=stress_config.downside_return_min, funding_abs_zscore_min=stress_config.funding_abs_zscore_min, basis_abs_zscore_min=stress_config.basis_abs_zscore_min, max_exposure_multiplier=stress_config.max_exposure_multiplier, block_new_trades=stress_config.block_new_trades, config_metadata=self.metadata)'))),
    ('calculate_stress_flag', (('inputs', 'StressFlagInput(volatility_percentile=self.volatility_percentile_value, liquidation_percentile=self.liquidation_percentile, downside_return=self.seven_day_return, funding_zscore=self.funding_z, basis_zscore=self.basis_z, systemic_shock=None)'), ('volatility_percentile_min', 'stress_config.volatility_percentile_min'), ('liquidation_percentile_min', 'stress_config.liquidation_percentile_min'), ('downside_return_min', 'stress_config.downside_return_min'), ('funding_abs_zscore_min', 'stress_config.funding_abs_zscore_min'), ('basis_abs_zscore_min', 'stress_config.basis_abs_zscore_min'), ('max_exposure_multiplier', 'stress_config.max_exposure_multiplier'), ('block_new_trades', 'stress_config.block_new_trades'), ('config_metadata', 'self.metadata'))),
    ('StressFlagInput', (('volatility_percentile', 'self.volatility_percentile_value'), ('liquidation_percentile', 'self.liquidation_percentile'), ('downside_return', 'self.seven_day_return'), ('funding_zscore', 'self.funding_z'), ('basis_zscore', 'self.basis_z'), ('systemic_shock', 'None'))),
    ('all', (('#0', '(value is not None for value in stress_inputs)'),)),
    ('_DailyRun._keep', (('label', "'crowding'"), ('result', 'calculate_crowding_flag(CrowdingFlagInput(funding_zscore=self.funding_z, basis_zscore=self.basis_z, oi_intensity_percentile=self.oi_intensity_percentile), funding_zscore_min=crowding_config.funding_zscore_min, basis_zscore_min=crowding_config.basis_zscore_min, oi_intensity_percentile_min=crowding_config.oi_intensity_percentile_min, entry_quality_penalty=crowding_config.entry_quality_penalty, config_metadata=self.metadata)'))),
    ('calculate_crowding_flag', (('inputs', 'CrowdingFlagInput(funding_zscore=self.funding_z, basis_zscore=self.basis_z, oi_intensity_percentile=self.oi_intensity_percentile)'), ('funding_zscore_min', 'crowding_config.funding_zscore_min'), ('basis_zscore_min', 'crowding_config.basis_zscore_min'), ('oi_intensity_percentile_min', 'crowding_config.oi_intensity_percentile_min'), ('entry_quality_penalty', 'crowding_config.entry_quality_penalty'), ('config_metadata', 'self.metadata'))),
    ('CrowdingFlagInput', (('funding_zscore', 'self.funding_z'), ('basis_zscore', 'self.basis_z'), ('oi_intensity_percentile', 'self.oi_intensity_percentile'))),
    ('_DailyRun._keep', (('label', "'capitulation'"), ('result', 'calculate_capitulation_flag(CapitulationFlagInput(range_percentile=self.range_percentile, downside_return=self.seven_day_return, liquidation_percentile=self.liquidation_percentile, volatility_percentile=self.volatility_percentile_value, funding_zscore=self.funding_z, systemic_shock=None), range_percentile_min=capitulation_config.range_percentile_min, downside_return_min=capitulation_config.downside_return_min, liquidation_percentile_min=capitulation_config.liquidation_percentile_min, volatility_percentile_min=capitulation_config.volatility_percentile_min, funding_zscore_max=capitulation_config.funding_zscore_max, config_metadata=self.metadata)'))),
    ('calculate_capitulation_flag', (('inputs', 'CapitulationFlagInput(range_percentile=self.range_percentile, downside_return=self.seven_day_return, liquidation_percentile=self.liquidation_percentile, volatility_percentile=self.volatility_percentile_value, funding_zscore=self.funding_z, systemic_shock=None)'), ('range_percentile_min', 'capitulation_config.range_percentile_min'), ('downside_return_min', 'capitulation_config.downside_return_min'), ('liquidation_percentile_min', 'capitulation_config.liquidation_percentile_min'), ('volatility_percentile_min', 'capitulation_config.volatility_percentile_min'), ('funding_zscore_max', 'capitulation_config.funding_zscore_max'), ('config_metadata', 'self.metadata'))),
    ('CapitulationFlagInput', (('range_percentile', 'self.range_percentile'), ('downside_return', 'self.seven_day_return'), ('liquidation_percentile', 'self.liquidation_percentile'), ('volatility_percentile', 'self.volatility_percentile_value'), ('funding_zscore', 'self.funding_z'), ('systemic_shock', 'None'))),
    ('all', (('#0', '(value is not None for value in capitulation_inputs)'),)),
    ('_DailyRun._keep', (('label', "'euphoria'"), ('result', 'calculate_euphoria_flag(EuphoriaFlagInput(range_percentile=self.range_percentile, upside_return=self.seven_day_return, funding_zscore=self.funding_z, basis_zscore=self.basis_z, oi_intensity_percentile=self.oi_intensity_percentile, volatility_percentile=self.volatility_percentile_value, systemic_euphoria=None), range_percentile_min=euphoria_config.range_percentile_min, upside_return_min=euphoria_config.upside_return_min, funding_zscore_min=euphoria_config.funding_zscore_min, basis_zscore_min=euphoria_config.basis_zscore_min, oi_intensity_percentile_min=euphoria_config.oi_intensity_percentile_min, volatility_percentile_min=euphoria_config.volatility_percentile_min, config_metadata=self.metadata)'))),
    ('calculate_euphoria_flag', (('inputs', 'EuphoriaFlagInput(range_percentile=self.range_percentile, upside_return=self.seven_day_return, funding_zscore=self.funding_z, basis_zscore=self.basis_z, oi_intensity_percentile=self.oi_intensity_percentile, volatility_percentile=self.volatility_percentile_value, systemic_euphoria=None)'), ('range_percentile_min', 'euphoria_config.range_percentile_min'), ('upside_return_min', 'euphoria_config.upside_return_min'), ('funding_zscore_min', 'euphoria_config.funding_zscore_min'), ('basis_zscore_min', 'euphoria_config.basis_zscore_min'), ('oi_intensity_percentile_min', 'euphoria_config.oi_intensity_percentile_min'), ('volatility_percentile_min', 'euphoria_config.volatility_percentile_min'), ('config_metadata', 'self.metadata'))),
    ('EuphoriaFlagInput', (('range_percentile', 'self.range_percentile'), ('upside_return', 'self.seven_day_return'), ('funding_zscore', 'self.funding_z'), ('basis_zscore', 'self.basis_z'), ('oi_intensity_percentile', 'self.oi_intensity_percentile'), ('volatility_percentile', 'self.volatility_percentile_value'), ('systemic_euphoria', 'None'))),
    ('list', (('#0', 'capitulation.reason_codes'),)),
    ('list', (('#0', 'crowding.reason_codes'),)),
    ('list', (('#0', 'euphoria.reason_codes'),)),
    ('list', (('#0', 'stress.reason_codes'),)),
    ('detect_weekly_swing_levels', (('bars', 'self.weekly'), ('as_of', 'self.t'), ('left_bars', 'levels_config.swing_window_weeks'), ('right_bars', 'levels_config.swing_window_weeks'))),
    ('detect_monthly_swing_levels', (('bars', 'self.monthly'), ('as_of', 'self.t'), ('left_bars', 'levels_config.swing_window_months'), ('right_bars', 'levels_config.swing_window_months'))),
    ('detect_breakout_reclaim_levels', (('source_levels', '(*weekly_levels, *monthly_levels)'), ('bars', 'self.daily'), ('as_of', 'self.t'), ('breakout_close_buffer_fraction', 'levels_config.breakout_close_buffer_fraction'), ('reclaim_close_buffer_fraction', 'levels_config.reclaim_close_buffer_fraction'))),
    ('_DailyRun._keep', (('label', "'clusters'"), ('result', 'cluster_price_levels((*weekly_levels, *monthly_levels, *breakout_levels), as_of=self.t, reference_price=self.price, cluster_distance_fraction=levels_config.cluster_distance_fraction, minimum_level_strength=levels_config.minimum_level_strength)'))),
    ('cluster_price_levels', (('levels', '(*weekly_levels, *monthly_levels, *breakout_levels)'), ('as_of', 'self.t'), ('reference_price', 'self.price'), ('cluster_distance_fraction', 'levels_config.cluster_distance_fraction'), ('cluster_atr', '<default>'), ('cluster_atr_distance_threshold', '<default>'), ('minimum_level_strength', 'levels_config.minimum_level_strength'))),
    ('atr_from_daily_bars', (('bars', 'self.daily'), ('window', 'self.config.stop_buffers.atr_period'))),
    ('tuple', (('#0', '(level for level in (*weekly_levels, *monthly_levels) if level.level_type in (WEEKLY_SWING_HIGH, MONTHLY_SWING_HIGH) and level.timeframe in MAJOR_REWARD_TIMEFRAMES)'),)),
    ('_DailyRun._keep', (('label', "f'invalidation:{setup}'"), ('result', 'select_structural_invalidation(clusters, setup=setup, entry_price=self.price, as_of=self.t, atr=atr, config_metadata=self.metadata)'))),
    ('select_structural_invalidation', (('clusters', 'clusters'), ('setup', 'setup'), ('entry_price', 'self.price'), ('as_of', 'self.t'), ('atr', 'atr'), ('max_distance_fraction', '<default>'), ('min_confluence', '<default>'), ('min_member_count', '<default>'), ('config_metadata', 'self.metadata'))),
    ('_DailyRun._keep', (('label', "f'buffer:{setup}'"), ('result', 'volatility_buffer_for_invalidation(invalidation, atr=atr, atr_multiplier=self.config.stop_buffers.atr_multiplier, atr_window=self.config.stop_buffers.atr_period, config_metadata=self.metadata)'))),
    ('volatility_buffer_for_invalidation', (('invalidation', 'invalidation'), ('atr', 'atr'), ('atr_multiplier', 'self.config.stop_buffers.atr_multiplier'), ('atr_window', 'self.config.stop_buffers.atr_period'), ('config_metadata', 'self.metadata'))),
    ('_DailyRun._keep', (('label', "f'stop:{setup}'"), ('result', 'initial_stop_for_setup(invalidation, buffer, config_metadata=self.metadata)'))),
    ('initial_stop_for_setup', (('invalidation', 'invalidation'), ('buffer', 'buffer'), ('config_metadata', 'self.metadata'))),
    ('_DailyRun._keep', (('label', "f'reward_risk:{setup}'"), ('result', 'reward_risk_for_stop(stop, resistance_clusters=clusters.clusters, swing_highs=swing_highs, range_highs=(), measured_move=None, as_of=self.t, setup=setup, config=self.config, config_metadata=self.metadata)'))),
    ('reward_risk_for_stop', (('stop', 'stop'), ('resistance_clusters', 'clusters.clusters'), ('swing_highs', 'swing_highs'), ('range_highs', '()'), ('measured_move', 'None'), ('as_of', 'self.t'), ('setup', 'setup'), ('minimum_reward_risk', '<default>'), ('config', 'self.config'), ('config_metadata', 'self.metadata'))),
    ("item['invalidation'].as_record", ()),
    ("item['reward_risk'].as_record", ()),
    ("item['stop'].as_record", ()),
    ('per_setup.items', ()),
    ('len', (('#0', 'swing_highs'),)),
    ('tuple', (('#0', 'complete'),)),
    ('calculate_structure_score_from_clusters', (('clusters', 'self.clusters'), ('entry_price', 'self.price'), ('stop_price', 'stop_price'), ('version', 'STRUCTURE_SCORE_CONTRACT_VERSION'), ('level_strength_score', '<default>'), ('level_strength_result', 'strength'), ('weights', 'dict(self.config.scoring_weights.structure_score)'), ('entry_location_full_score_distance_fraction', 'self.config.price_levels.entry_location_full_score_distance_fraction'), ('entry_location_zero_score_distance_fraction', 'self.config.price_levels.entry_location_zero_score_distance_fraction'), ('rr_minimum', 'self.config.price_levels.rr_minimum'), ('rr_preferred_min', 'self.config.price_levels.rr_preferred_min'), ('rr_preferred_max', 'self.config.price_levels.rr_preferred_max'), ('config_metadata', 'self.metadata'))),
    ('dict', (('#0', 'self.config.scoring_weights.structure_score'),)),
    ('_DailyRun._cause', (('component', "'structure'"), ('code', 'code'))),
    ('_DailyRun.support_structure', (('stop_price', 'first_stop'),)),
    ('_DailyRun._keep', (('label', "'structure_selection'"), ('result', 'probe'))),
    ('_DailyRun._cause', (('component', "'structure'"), ('code', 'cause'))),
    ('_DailyRun._keep', (('label', "'level_strength'"), ('result', 'strength'))),
    ('set', ()),
    ('_DailyRun._keep', (('label', "f'structure:{setup}'"), ('result', "self._structure_score(geometry['per_setup'][setup]['stop'].stop_price, strength)"))),
    ('_DailyRun._structure_score', (('stop_price', "geometry['per_setup'][setup]['stop'].stop_price"), ('strength', 'strength'))),
    ('scores.add', (('#0', 'result.score if result.complete else None'),)),
    ('len', (('#0', 'scores'),)),
    ('CompositionRefused', (('#0', '"STRUCTURE_SCORE_V1_2 differs between the long setups\' stops"'),)),
    ('scores.pop', ()),
    ('_DailyRun._structure_score', (('stop_price', 'stop_price'), ('strength', '<default>'))),
    ('next', (('#0', '(cluster for cluster in self.clusters.clusters if cluster.cluster_id == support_id)'), ('#1', 'None'))),
    ('_DailyRun._level_reaction', (('cluster', 'support'),)),
    ('_DailyRun._level_volume', (('cluster', 'support'),)),
    ('tuple', (('#0', '(cause for cause in (reaction_cause, volume_cause) if cause is not None)'),)),
    ('calculate_level_strength_from_cluster', (('cluster', 'support'), ('touch_count', '<default>'), ('reaction_magnitude_fraction', 'reaction'), ('volume_percentile', 'volume'), ('weights', 'dict(levels_config.level_strength_weights)'), ('timeframe_scores', 'dict(levels_config.level_strength_timeframe_scores)'), ('touch_count_full', 'levels_config.level_strength_touch_count_full'), ('reaction_full_fraction', 'levels_config.level_strength_reaction_full_fraction'), ('config_metadata', 'self.metadata'))),
    ('dict', (('#0', 'levels_config.level_strength_weights'),)),
    ('dict', (('#0', 'levels_config.level_strength_timeframe_scores'),)),
    ('_DailyRun.support_structure', (('stop_price', 'stop_price'),)),
    ('_DailyRun._structure_score', (('stop_price', 'stop_price'), ('strength', 'strength'))),
    ('_DailyRun._swing_members', (('cluster', 'cluster'),)),
    ('timestamps.index', (('#0', 'member.source_timestamp'),)),
    ('int', (('#0', "member.source_record['right_bars']"),)),
    ('len', (('#0', 'bars'),)),
    ('values.append', (('#0', '(close - price) / price if member.level_type == WEEKLY_SWING_LOW else (price - close) / price'),)),
    ('min', (('#0', 'values'),)),
    ('_DailyRun._swing_members', (('cluster', 'cluster'),)),
    ('dict', (('#0', 'self.shared.bitstamp_hourly_volume'),)),
    ('_DailyRun._member_volume_percentile', (('member', 'member'), ('volumes', 'volumes'))),
    ('values.append', (('#0', 'value'),)),
    ('min', (('#0', 'values'),)),
    ('next_bar_timestamp', (('timestamp', 'start'), ('timeframe', 'member.source_timeframe'))),
    ('int', (('#0', '(end - start) / _HOUR'),)),
    ('timedelta', (('days', 'UNIFORM_PERCENTILE_WINDOW_DAYS'),)),
    ('observations.append', (('#0', '(day, _volume_sum(volumes, day, hours))'),)),
    ('_volume_sum', (('volumes', 'volumes'), ('boundary', 'day'), ('hours', 'hours'))),
    ('observations.append', (('#0', '(end, _volume_sum(volumes, end, hours))'),)),
    ('_volume_sum', (('volumes', 'volumes'), ('boundary', 'end'), ('hours', 'hours'))),
    ('uniform_percentile', (('observations', 'observations'), ('input_id', "'LEVEL_VOLUME_PERCENTILE'"))),
    ('max', (('#0', 'reclaims'), ('key', 'lambda item: (item.detected_at, item.confirmation_timestamp, item.level_timestamp, item.price)'))),
    ('_DailyRun._keep', (('label', "'reclaim_trigger'"), ('result', 'evaluate_reclaim_trigger(level, (*self.daily, *self.weekly, *self.monthly), as_of=self.t, confirmation_bars=reclaim_config.confirmation_bars, hold_buffer_fraction=reclaim_config.hold_buffer_fraction, close_buffer_fraction=reclaim_config.close_buffer_fraction, config_metadata=self.metadata)'))),
    ('evaluate_reclaim_trigger', (('reclaim_level', 'level'), ('bars', '(*self.daily, *self.weekly, *self.monthly)'), ('as_of', 'self.t'), ('confirmation_bars', 'reclaim_config.confirmation_bars'), ('hold_buffer_fraction', 'reclaim_config.hold_buffer_fraction'), ('close_buffer_fraction', 'reclaim_config.close_buffer_fraction'), ('config_metadata', 'self.metadata'))),
    ('bool', (('#0', 'result.triggered and result.detected_at == self.t'),)),
    ('max', (('#0', 'lows'), ('key', 'lambda item: (item.detected_at, item.level_timestamp)'))),
    ('evaluate_higher_low_trigger', (('source_swing_low', 'source'), ('daily_bars', 'self.daily'), ('as_of', 'self.t'), ('pivot_left_bars', 'config.pivot_left_bars'), ('pivot_right_bars', 'config.pivot_right_bars'), ('higher_low_left_bars', 'config.higher_low_left_bars'), ('higher_low_right_bars', 'config.higher_low_right_bars'), ('max_pattern_bars', 'config.max_pattern_bars'), ('max_breakout_bars', 'config.max_breakout_bars'), ('higher_low_buffer_fraction', 'config.higher_low_buffer_fraction'), ('pivot_break_buffer_fraction', 'config.pivot_break_buffer_fraction'), ('config_metadata', 'self.metadata'))),
    ('_DailyRun.latest_higher_low', ()),
    ('_DailyRun._keep', (('label', "'higher_low_trigger'"), ('result', 'result'))),
    ('int', (('#0', "self.config.setup_requirements.capitulation_reversal['max_confirmation_lag_days']"),)),
    ('capitulation_episode', (('flags', 'self.state.capitulation_flags'), ('decision_time', 'self.t'), ('current', 'self.capitulation_now'), ('lag_days', 'lag'))),
    ('history.get', (('#0', 'self.t - days_back * _DAY'),)),
    ('range', (('#0', 'lookback'), ('#1', '0'), ('#2', '-1'))),
    ('detect_bull_trend_continuation', (('inputs', 'BullTrendContinuationInput(regime_score=smoothed, trend_score=trend, flow_score=flow, positioning_score=positioning, structure_score=structure, stress_flagged=self.stress_flagged, severe_crowding_flagged=self.severe_crowding, risk_reward=rr(BULL_TREND_CONTINUATION_SETUP))'), ('requirements', 'requirements.bull_trend_continuation'), ('config_metadata', 'self.metadata'))),
    ('BullTrendContinuationInput', (('regime_score', 'smoothed'), ('trend_score', 'trend'), ('flow_score', 'flow'), ('positioning_score', 'positioning'), ('structure_score', 'structure'), ('stress_flagged', 'self.stress_flagged'), ('severe_crowding_flagged', 'self.severe_crowding'), ('risk_reward', 'rr(BULL_TREND_CONTINUATION_SETUP)'))),
    ('rr', (('#0', 'BULL_TREND_CONTINUATION_SETUP'),)),
    ('_DailyRun._cause', (('component', "'setups'"), ('code', "'CORRECTION_FROM_LOCAL_HIGH_INPUT_MISSING'"))),
    ('detect_bullish_reset', (('inputs', "BullishResetInput(regime_score=smoothed, trend_score=trend, correction_from_local_high_fraction=correction, funding_health_history=self._health_history(self.state.funding_health, self.funding_score, int(reset['funding_health_improving_days'])), oi_health_history=self._health_history(self.state.oi_health, self.growth_score, int(reset['oi_health_stable_days'])), flow_accel_history=tuple(self.flow_accel_native), structure_score=structure, entry_trigger_confirmed=self._reclaim_trigger(), entry_conviction_score=conviction.score, risk_reward=rr(BULLISH_RESET_SETUP))"), ('requirements', 'reset'), ('config_metadata', 'self.metadata'))),
    ('BullishResetInput', (('regime_score', 'smoothed'), ('trend_score', 'trend'), ('correction_from_local_high_fraction', 'correction'), ('funding_health_history', "self._health_history(self.state.funding_health, self.funding_score, int(reset['funding_health_improving_days']))"), ('oi_health_history', "self._health_history(self.state.oi_health, self.growth_score, int(reset['oi_health_stable_days']))"), ('flow_accel_history', 'tuple(self.flow_accel_native)'), ('structure_score', 'structure'), ('entry_trigger_confirmed', 'self._reclaim_trigger()'), ('entry_conviction_score', 'conviction.score'), ('risk_reward', 'rr(BULLISH_RESET_SETUP)'))),
    ('_DailyRun._health_history', (('history', 'self.state.funding_health'), ('current', 'self.funding_score'), ('lookback', "int(reset['funding_health_improving_days'])"))),
    ('int', (('#0', "reset['funding_health_improving_days']"),)),
    ('_DailyRun._health_history', (('history', 'self.state.oi_health'), ('current', 'self.growth_score'), ('lookback', "int(reset['oi_health_stable_days'])"))),
    ('int', (('#0', "reset['oi_health_stable_days']"),)),
    ('tuple', (('#0', 'self.flow_accel_native'),)),
    ('_DailyRun._reclaim_trigger', ()),
    ('rr', (('#0', 'BULLISH_RESET_SETUP'),)),
    ('_DailyRun._capitulation_episode', ()),
    ('_DailyRun._confirmation', ()),
    ('detect_capitulation_reversal', (('inputs', 'CapitulationReversalInput(capitulation_flagged=capitulation_flagged, capitulation_detected_at=capitulation_at, confirmation_triggered=confirmed, confirmation_at=confirmed_at, structure_score=structure, entry_conviction_score=conviction.score, risk_reward=rr(CAPITULATION_REVERSAL_SETUP))'), ('requirements', 'requirements.capitulation_reversal'), ('config_metadata', 'self.metadata'))),
    ('CapitulationReversalInput', (('capitulation_flagged', 'capitulation_flagged'), ('capitulation_detected_at', 'capitulation_at'), ('confirmation_triggered', 'confirmed'), ('confirmation_at', 'confirmed_at'), ('structure_score', 'structure'), ('entry_conviction_score', 'conviction.score'), ('risk_reward', 'rr(CAPITULATION_REVERSAL_SETUP)'))),
    ('rr', (('#0', 'CAPITULATION_REVERSAL_SETUP'),)),
    ('detect_bearish_distribution', (('inputs', 'BearishDistributionInput(regime_score=smoothed, trend_score=trend, flow_score=flow, positioning_score=positioning, structure_score=structure, entry_conviction_score=conviction.score, risk_reward=rr(BEARISH_DISTRIBUTION_SETUP), distribution_flagged=None, short_trigger_confirmed=None, stress_flagged=self.stress_flagged)'), ('requirements', 'requirements.bearish_distribution'), ('config_metadata', 'self.metadata'))),
    ('BearishDistributionInput', (('regime_score', 'smoothed'), ('trend_score', 'trend'), ('flow_score', 'flow'), ('positioning_score', 'positioning'), ('structure_score', 'structure'), ('entry_conviction_score', 'conviction.score'), ('risk_reward', 'rr(BEARISH_DISTRIBUTION_SETUP)'), ('distribution_flagged', 'None'), ('short_trigger_confirmed', 'None'), ('stress_flagged', 'self.stress_flagged'))),
    ('rr', (('#0', 'BEARISH_DISTRIBUTION_SETUP'),)),
    ('results.items', ()),
    ('_DailyRun._keep', (('label', "f'setup:{setup}'"), ('result', 'result'))),
    ('tuple', (('#0', '(setup for setup in LONG_SETUPS if setups[setup].detected)'),)),
    ('bool', (('#0', 'set(detected) & _SHARED_GEOMETRY_SETUPS'),)),
    ('set', (('#0', 'detected'),)),
    ('list', (('#0', 'detected'),)),
    ('_DailyRun._keep', (('label', "'risk_budget'"), ('result', 'calculate_risk_budget(entry_conviction=conviction.score, nav=self.state.nav, config=self.config)'))),
    ('calculate_risk_budget', (('entry_conviction', 'conviction.score'), ('nav', 'self.state.nav'), ('config', 'self.config'), ('schedule', '<default>'), ('maximum_risk_fraction_nav', '<default>'), ('config_metadata', '<default>'))),
    ('_DailyRun._keep', (('label', "'position_size'"), ('result', 'initial_position_size_for_trade(budget, stop, config_metadata=self.metadata)'))),
    ('initial_position_size_for_trade', (('risk_budget', 'budget'), ('stop', 'stop'), ('maximum_notional_fraction_nav', '<default>'), ('config_metadata', 'self.metadata'))),
    ('_DailyRun._keep', (('label', "'initial_tranche'"), ('result', 'calculate_tranche_size(tranche_number=1, final_position_notional=size.position_notional, entry_price=stop.entry_price, config=self.config, config_metadata=self.metadata)'))),
    ('calculate_tranche_size', (('tranche_number', '1'), ('final_position_notional', 'size.position_notional'), ('entry_price', 'stop.entry_price'), ('schedule', '<default>'), ('config', 'self.config'), ('config_metadata', 'self.metadata'))),
    ('_DailyRun._keep', (('label', "'exposure'"), ('result', "calculate_risk_at_stop(({'tranche_id': 'initial', 'quantity': tranche.allocation.quantity, 'entry_price': stop.entry_price},), stop_price=stop.stop_price, nav=self.state.nav, direction=stop.direction, config=self.config, config_metadata=self.metadata)"))),
    ('calculate_risk_at_stop', (('tranches', "({'tranche_id': 'initial', 'quantity': tranche.allocation.quantity, 'entry_price': stop.entry_price},)"), ('stop_price', 'stop.stop_price'), ('nav', 'self.state.nav'), ('direction', 'stop.direction'), ('convention', '<default>'), ('target_fraction_nav', '<default>'), ('maximum_fraction_nav', '<default>'), ('config', 'self.config'), ('config_metadata', 'self.metadata'))),
    ('budget.as_record', ()),
    ('exposure.as_record', ()),
    ('size.as_record', ()),
    ('tranche.as_record', ()),
    ('apply_data_quality_gate', (('requested_action', "'ENTER'"), ('failures', 'self.quality_failures'), ('existing_position_state', '<default>'))),
    ('next', (('#0', '(cluster for cluster in self.clusters.clusters if cluster.cluster_id == invalidation.selected_cluster_id)'), ('#1', 'None'))),
    ('_DailyRun._keep', (('label', "'no_chase'"), ('result', "apply_no_chase_filter(zone, current_price=self.price, current_price_available_at=self.t, as_of=self.t, direction='long', distance_mode=config.distance_mode, max_distance_atr=config.max_distance_atr, max_distance_fraction=config.max_distance_fraction, atr=self.atr if atr_mode else None, atr_available_at=self.t if atr_mode and self.atr is not None else None, config_metadata=self.metadata)"))),
    ('apply_no_chase_filter', (('entry_zone', 'zone'), ('current_price', 'self.price'), ('current_price_available_at', 'self.t'), ('as_of', 'self.t'), ('direction', "'long'"), ('distance_mode', 'config.distance_mode'), ('max_distance_atr', 'config.max_distance_atr'), ('max_distance_fraction', 'config.max_distance_fraction'), ('atr', 'self.atr if atr_mode else None'), ('atr_available_at', 'self.t if atr_mode and self.atr is not None else None'), ('config_metadata', 'self.metadata'))),
    ('_DailyRun._keep', (('label', "'hard_veto'"), ('result', "evaluate_hard_veto(HardVetoInput(data_quality_fail=bool(self.quality_failures), valid_structural_stop=True if stop.complete else None, reward_risk_passes=reward.passes if reward.complete else None, stress_flagged=self.stress_flagged, severe_crowding_flagged=self.severe_crowding, no_chase_blocked=no_chase.blocked if no_chase is not None and no_chase.complete else None, setup=setup, source_reason_codes={'data_quality_fail': tuple((code for failure in self.quality_failures for code in failure.reason_codes)), 'valid_structural_stop': tuple(stop.reason_codes), 'reward_risk_passes': tuple(reward.reason_codes), 'stress_flagged': tuple(self.stress_result.reason_codes), 'severe_crowding_flagged': tuple(self.crowding_result.reason_codes), 'no_chase_blocked': tuple(no_chase.reason_codes) if no_chase is not None else ('NO_CHASE_ZONE_MISSING',), 'setup': tuple(setups[setup].reason_codes)}), strategy_config=self.config)"))),
    ('evaluate_hard_veto', (('inputs', "HardVetoInput(data_quality_fail=bool(self.quality_failures), valid_structural_stop=True if stop.complete else None, reward_risk_passes=reward.passes if reward.complete else None, stress_flagged=self.stress_flagged, severe_crowding_flagged=self.severe_crowding, no_chase_blocked=no_chase.blocked if no_chase is not None and no_chase.complete else None, setup=setup, source_reason_codes={'data_quality_fail': tuple((code for failure in self.quality_failures for code in failure.reason_codes)), 'valid_structural_stop': tuple(stop.reason_codes), 'reward_risk_passes': tuple(reward.reason_codes), 'stress_flagged': tuple(self.stress_result.reason_codes), 'severe_crowding_flagged': tuple(self.crowding_result.reason_codes), 'no_chase_blocked': tuple(no_chase.reason_codes) if no_chase is not None else ('NO_CHASE_ZONE_MISSING',), 'setup': tuple(setups[setup].reason_codes)})"), ('strategy_config', 'self.config'))),
    ('HardVetoInput', (('data_quality_fail', 'bool(self.quality_failures)'), ('valid_structural_stop', 'True if stop.complete else None'), ('reward_risk_passes', 'reward.passes if reward.complete else None'), ('stress_flagged', 'self.stress_flagged'), ('severe_crowding_flagged', 'self.severe_crowding'), ('no_chase_blocked', 'no_chase.blocked if no_chase is not None and no_chase.complete else None'), ('setup', 'setup'), ('source_reason_codes', "{'data_quality_fail': tuple((code for failure in self.quality_failures for code in failure.reason_codes)), 'valid_structural_stop': tuple(stop.reason_codes), 'reward_risk_passes': tuple(reward.reason_codes), 'stress_flagged': tuple(self.stress_result.reason_codes), 'severe_crowding_flagged': tuple(self.crowding_result.reason_codes), 'no_chase_blocked': tuple(no_chase.reason_codes) if no_chase is not None else ('NO_CHASE_ZONE_MISSING',), 'setup': tuple(setups[setup].reason_codes)}"))),
    ('bool', (('#0', 'self.quality_failures'),)),
    ('tuple', (('#0', '(code for failure in self.quality_failures for code in failure.reason_codes)'),)),
    ('tuple', (('#0', 'stop.reason_codes'),)),
    ('tuple', (('#0', 'reward.reason_codes'),)),
    ('tuple', (('#0', 'self.stress_result.reason_codes'),)),
    ('tuple', (('#0', 'self.crowding_result.reason_codes'),)),
    ('tuple', (('#0', 'no_chase.reason_codes'),)),
    ('tuple', (('#0', 'setups[setup].reason_codes'),)),
    ('apply_data_quality_gate', (('requested_action', "'ENTER'"), ('failures', 'self.quality_failures'), ('existing_position_state', '<default>'))),
    ('veto.as_record', ()),
    ('no_chase.as_record', ()),
    ('dict', (('#0', 'self.shared.reference_available'),)),
    ('detector_evaluable', (('result', 'result'), ('ratio_resolved', 'self.ratio_resolved[setup]'))),
    ('setups.items', ()),
    ('list', (('#0', 'bucket.reason_codes'),)),
    ('detector_state', (('result', 'result'),)),
    ('setups.items', ()),
    ('all', (('#0', '(references.get(role) is True for role in _v1.REFERENCE_ROLES)'),)),
    ('references.get', (('#0', 'role'),)),
    ('unresolved.append', (('#0', "'reference_availability'"),)),
    ('all', (('#0', 'vector.values()'),)),
    ('vector.values', ()),
    ('unresolved.append', (('#0', "'setup_eligibility'"),)),
    ('unresolved.append', (('#0', "'entry_conviction'"),)),
    ('unresolved.append', (('#0', "'regime_context'"),)),
    ('failing.append', (('#0', "'setup_eligibility'"),)),
    ('list', (('#0', 'reward.reason_codes'),)),
    ('list', (('#0', 'veto.reason_codes'),)),
    ('list', (('#0', 'no_chase.reason_codes'),)),
    ('unresolved.append', (('#0', "'reward_risk'"),)),
    ('unresolved.append', (('#0', "'hard_veto'"),)),
    ('unresolved.append', (('#0', "'no_chase'"),)),
    ('failing.append', (('#0', "'entry_conviction'"),)),
    ('failing.append', (('#0', "'hard_veto'"),)),
    ('failing.append', (('#0', "'data_quality'"),)),
    ('unresolved.append', (('#0', "'risk_capacity'"),)),
    ('failing.append', (('#0', "'risk_capacity'"),)),
    ('unresolved.append', (('#0', "'risk_capacity'"),)),
    ('failing.append', (('#0', "'risk_capacity'"),)),
    ('dict', (('#0', 'stop.config_metadata'),)),
    ('CompositionRefused', (('#0', "'the initial stop does not match the decision price and the champion identity'"),)),
    ('BacktestIntent', (('action', 'ARM_ENTRY_ACTION'), ('direction', "'long'"), ('entry_zone_lower', 'self.price'), ('entry_zone_upper', 'self.price'), ('initial_stop', 'stop'), ('entry_conviction', 'conviction.score'), ('requirements', '<default>'), ('trim_signal', '<default>'), ('trim_fraction', '<default>'), ('trailing_stop', '<default>'), ('exit_reason', '<default>'), ('source_id', "f'r1:{self.role}:entry:{self.t.isoformat()}'"))),
    ('self.t.isoformat', ()),
    ('_envelope', (('elements', "[_element('ENTER', 'TRADE_ELIGIBILITY_COMPOSITE_OWNER_V1', ELEMENT_EMITTED, (setup,))]"), ('complete', '<default>'), ('reason_codes', '<default>'))),
    ('_element', (('action', "'ENTER'"), ('owner', "'TRADE_ELIGIBILITY_COMPOSITE_OWNER_V1'"), ('state', 'ELEMENT_EMITTED'), ('reason_codes', '(setup,)'))),
    ('_envelope', (('elements', "[_element('WATCH', 'TRADE_ELIGIBILITY_COMPOSITE_OWNER_V1', ELEMENT_EMITTED, (selection['selected'], bucket.action))]"), ('complete', '<default>'), ('reason_codes', '<default>'))),
    ('_element', (('action', "'WATCH'"), ('owner', "'TRADE_ELIGIBILITY_COMPOSITE_OWNER_V1'"), ('state', 'ELEMENT_EMITTED'), ('reason_codes', "(selection['selected'], bucket.action)"))),
    ('tuple', (('#0', "(permission['reasons'][name] for name in permission['failing'])"),)),
    ('_envelope', (('elements', "[_element('NO_TRADE', permission['blocking_owner'], ELEMENT_EMITTED, codes)]"), ('complete', '<default>'), ('reason_codes', '<default>'))),
    ('_element', (('action', "'NO_TRADE'"), ('owner', "permission['blocking_owner']"), ('state', 'ELEMENT_EMITTED'), ('reason_codes', 'codes'))),
    ('components.items', ()),
    ('set', (('#0', "permission['unresolved']"),)),
    ('_envelope', (('elements', "[_element('NO_TRADE', 'btc_predictor.risk.stop', ELEMENT_EMITTED, (REASON_NO_VALID_STRUCTURAL_STOP,))]"), ('complete', '<default>'), ('reason_codes', '<default>'))),
    ('_element', (('action', "'NO_TRADE'"), ('owner', "'btc_predictor.risk.stop'"), ('state', 'ELEMENT_EMITTED'), ('reason_codes', '(REASON_NO_VALID_STRUCTURAL_STOP,)'))),
    ('_envelope', (('elements', '[]'), ('complete', 'False'), ('reason_codes', "(REASON_UNRESOLVED, *permission['unresolved'])"))),
    ('Decimal', (('#0', "'0'"),)),
    ('range', (('#0', 'hours'), ('#1', '0'), ('#2', '-1'))),
    ('volumes.get', (('#0', 'boundary - offset * _HOUR'),)),
    ('CompositionRefused', (('#0', 'f"{action} is not in V1\'s action vocabulary"'),)),
    ('dict', (('#0', 'item'),)),
    ('list', (('#0', 'reason_codes'),)),
    ('len', (('#0', 'entered'),)),
    ('CompositionRefused', (('#0', "'the open position did not come from an ARM_ENTRY this track recorded'"),)),
    ('self.causes.setdefault', (('#0', 'component'), ('#1', '[]'))),
    ('self.causes[component].append', (('#0', 'code'),)),
    ('apply_data_quality_gate', (('requested_action', 'ADD'), ('failures', 'self.run_.quality_failures'), ('existing_position_state', '<default>'))),
    ('tuple', (('#0', '(reason.code for reason in self.gate.reason_codes)'),)),
    ('_ManagementRun._hold', ()),
    ('_ManagementRun._exit', (('hold', 'hold'),)),
    ('_ManagementRun._trim', (('hold', 'hold'),)),
    ('_ManagementRun._trail', ()),
    ('_ManagementRun._add', (('trail', 'trail'),)),
    ('_ManagementRun._intent', (('action', 'EXIT_ACTION'), ('exit_reason', 'exit_signal.exit_reasons[0]'), ('trim_signal', '<default>'), ('trailing_stop', '<default>'), ('requirements', '<default>'))),
    ('elements.append', (('#0', "_element('EXIT', 'btc_predictor.signals.exit_rules', ELEMENT_EMITTED, tuple(exit_signal.reason_codes))"),)),
    ('_element', (('action', "'EXIT'"), ('owner', "'btc_predictor.signals.exit_rules'"), ('state', 'ELEMENT_EMITTED'), ('reason_codes', 'tuple(exit_signal.reason_codes)'))),
    ('tuple', (('#0', 'exit_signal.reason_codes'),)),
    ('elements.append', (('#0', "_element('TRIM', 'btc_predictor.signals.trim', ELEMENT_SUPPRESSED, (*trim.reason_codes, REASON_TRIM_SUPPRESSED_BY_EXIT))"),)),
    ('_element', (('action', "'TRIM'"), ('owner', "'btc_predictor.signals.trim'"), ('state', 'ELEMENT_SUPPRESSED'), ('reason_codes', '(*trim.reason_codes, REASON_TRIM_SUPPRESSED_BY_EXIT)'))),
    ('elements.append', (('#0', "_element('STOP_MOVE', 'btc_predictor.risk.trailing', ELEMENT_SUPPRESSED, (*trail.reason_codes, REASON_TRAIL_DEFERRED_BY_EXIT))"),)),
    ('_element', (('action', "'STOP_MOVE'"), ('owner', "'btc_predictor.risk.trailing'"), ('state', 'ELEMENT_SUPPRESSED'), ('reason_codes', '(*trail.reason_codes, REASON_TRAIL_DEFERRED_BY_EXIT)'))),
    ('elements.append', (('#0', "_element('ADD', 'btc_predictor.signals.add_requirements', ELEMENT_SUPPRESSED, (*add['owner_codes'], REASON_ADD_SUPPRESSED_BY_EXIT))"),)),
    ('_element', (('action', "'ADD'"), ('owner', "'btc_predictor.signals.add_requirements'"), ('state', 'ELEMENT_SUPPRESSED'), ('reason_codes', "(*add['owner_codes'], REASON_ADD_SUPPRESSED_BY_EXIT)"))),
    ('_ManagementRun._intent', (('action', 'TRIM_ACTION'), ('exit_reason', '<default>'), ('trim_signal', 'trim'), ('trailing_stop', '<default>'), ('requirements', '<default>'))),
    ('elements.append', (('#0', "_element('TRIM', 'btc_predictor.signals.trim', ELEMENT_EMITTED, tuple(trim.reason_codes))"),)),
    ('_element', (('action', "'TRIM'"), ('owner', "'btc_predictor.signals.trim'"), ('state', 'ELEMENT_EMITTED'), ('reason_codes', 'tuple(trim.reason_codes)'))),
    ('tuple', (('#0', 'trim.reason_codes'),)),
    ('elements.append', (('#0', "_element('STOP_MOVE', 'btc_predictor.risk.trailing', ELEMENT_SUPPRESSED, (*trail.reason_codes, REASON_TRAIL_DEFERRED_BY_TRIM))"),)),
    ('_element', (('action', "'STOP_MOVE'"), ('owner', "'btc_predictor.risk.trailing'"), ('state', 'ELEMENT_SUPPRESSED'), ('reason_codes', '(*trail.reason_codes, REASON_TRAIL_DEFERRED_BY_TRIM)'))),
    ('elements.append', (('#0', "_element('ADD', 'btc_predictor.signals.add_requirements', ELEMENT_SUPPRESSED, (*add['owner_codes'], REASON_ADD_SUPPRESSED_BY_TRIM))"),)),
    ('_element', (('action', "'ADD'"), ('owner', "'btc_predictor.signals.add_requirements'"), ('state', 'ELEMENT_SUPPRESSED'), ('reason_codes', "(*add['owner_codes'], REASON_ADD_SUPPRESSED_BY_TRIM)"))),
    ('_ManagementRun._intent', (('action', 'TRAIL_ACTION'), ('exit_reason', '<default>'), ('trim_signal', '<default>'), ('trailing_stop', 'trail'), ('requirements', '<default>'))),
    ('elements.append', (('#0', "_element('STOP_MOVE', 'btc_predictor.risk.trailing', ELEMENT_EMITTED, tuple(trail.reason_codes))"),)),
    ('_element', (('action', "'STOP_MOVE'"), ('owner', "'btc_predictor.risk.trailing'"), ('state', 'ELEMENT_EMITTED'), ('reason_codes', 'tuple(trail.reason_codes)'))),
    ('tuple', (('#0', 'trail.reason_codes'),)),
    ('_ManagementRun._intent', (('action', 'ADD_ACTION'), ('exit_reason', '<default>'), ('trim_signal', '<default>'), ('trailing_stop', '<default>'), ('requirements', "self.results['add_requirements']"))),
    ('PendingAdd', (('decision_time', 'self.t'), ('intent', 'add_intent'), ('trail_eligible_bar', '_next_hour_boundary(self.t)'), ('stop_price', 'trail.stop_price'), ('opened_at', 'self.lifecycle.opened_at'), ('quantity', 'self.lifecycle.quantity'), ('armed', 'self.armed'))),
    ('_next_hour_boundary', (('instant', 'self.t'),)),
    ('add_intent.as_record', ()),
    ('elements.append', (('#0', "_element('ADD', 'btc_predictor.signals.add_requirements', ELEMENT_PENDING_TRAIL, (*add['owner_codes'], REASON_ADD_PENDING_TRAIL))"),)),
    ('_element', (('action', "'ADD'"), ('owner', "'btc_predictor.signals.add_requirements'"), ('state', 'ELEMENT_PENDING_TRAIL'), ('reason_codes', "(*add['owner_codes'], REASON_ADD_PENDING_TRAIL)"))),
    ('elements.append', (('#0', "_element('HOLD', 'btc_predictor.features.hold', ELEMENT_EMITTED, (*hold.reason_codes, REASON_NO_MANAGEMENT_ACTION))"),)),
    ('_element', (('action', "'HOLD'"), ('owner', "'btc_predictor.features.hold'"), ('state', 'ELEMENT_EMITTED'), ('reason_codes', '(*hold.reason_codes, REASON_NO_MANAGEMENT_ACTION)'))),
    ('_envelope', (('elements', 'elements'), ('complete', 'complete'), ('reason_codes', '() if complete else (REASON_HOLD_INCOMPLETE,)'))),
    ('list', (('#0', 'value'),)),
    ('sorted', (('#0', 'self.causes.items()'),)),
    ('self.causes.items', ()),
    ('exit_signal.as_record', ()),
    ('_summary', (('result', 'result'),)),
    ('sorted', (('#0', 'self.results.items()'),)),
    ('self.results.items', ()),
    ('_ManagementRun._trail_record', (('trail', 'trail'), ('exit_signal', 'exit_signal.signal'), ('trim_signal', 'trim.signal'))),
    ('trim.as_record', ()),
    ('BacktestIntent', (('action', 'action'), ('direction', 'self.lifecycle.direction'), ('entry_zone_lower', '<default>'), ('entry_zone_upper', '<default>'), ('initial_stop', '<default>'), ('entry_conviction', '<default>'), ('requirements', 'requirements'), ('trim_signal', 'trim_signal'), ('trim_fraction', '<default>'), ('trailing_stop', 'trailing_stop'), ('exit_reason', 'exit_reason'), ('source_id', "f'r1:{self.run_.role}:{action.lower()}:{self.t.isoformat()}'"))),
    ('action.lower', ()),
    ('self.t.isoformat', ()),
    ('_DailyRun.structure_score_at', (('stop_price', 'stop_price'),)),
    ('_ManagementRun._keep', (('label', "f'{label}_selection'"), ('result', 'probe'))),
    ('_ManagementRun._keep', (('label', "f'{label}_level_strength'"), ('result', 'strength'))),
    ('_ManagementRun._keep', (('label', 'label'), ('result', 'result'))),
    ('_ManagementRun._cause', (('component', 'component'), ('code', 'cause'))),
    ('_ManagementRun._cause', (('component', 'component'), ('code', "f'{input_id}_INPUT_MISSING'"))),
    ('Decimal', (('#0', 'str(normal_cdf_score(float(z)))'),)),
    ('str', (('#0', 'normal_cdf_score(float(z))'),)),
    ('normal_cdf_score', (('values', 'float(z)'), ('mean', '<default>'), ('standard_deviation', '<default>'), ('minimum', '<default>'), ('maximum', '<default>'), ('nan_policy', '<default>'))),
    ('float', (('#0', 'z'),)),
    ('_ManagementRun._structure_at', (('label', "'hold_structure'"), ('stop_price', 'self.lifecycle.stop_price'), ('component', "'hold'"))),
    ('_ManagementRun._normal_score', (('z_input', "'TREND_Z_M12'"), ('input_id', "'MOMENTUM_PERSISTENCE_SCORE'"), ('component', "'hold'"))),
    ('HoldScoreInput', (('trend_score', "run.features['TREND_SCORE']"), ('flow_score', 'flow'), ('positioning_score', 'run.positioning_score'), ('structure_score', 'structure'), ('momentum_persistence_score', 'persistence'))),
    ('_ManagementRun._keep', (('label', "'hold_score'"), ('result', 'calculate_hold_score(inputs, strategy_config=self.config)'))),
    ('calculate_hold_score', (('inputs', 'inputs'), ('strategy_config', 'self.config'))),
    ('list', (('#0', 'hold.reason_codes'),)),
    ('_ManagementRun._cause', (('component', "'exit'"), ('code', "'REGIME_INVALIDATION_PREDICATE_INPUT_MISSING'"))),
    ('_ManagementRun._keep', (('label', "'exit'"), ('result', "exit_rules_for_position(lifecycle=self.lifecycle, current_price=self.run_.track.decision_bar.low, hold_score=hold, regime_invalidated=invalidated, data_risk_exit_required=DATA_RISK_EXIT_REQUIRED, manual_research_override=None, manual_override_reason=None, strategy_config=self.config, evaluated_at=self.t, source_reason_codes={'data_quality_gate': self.gate_codes})"))),
    ('exit_rules_for_position', (('lifecycle', 'self.lifecycle'), ('current_price', 'self.run_.track.decision_bar.low'), ('hold_score', 'hold'), ('regime_invalidated', 'invalidated'), ('data_risk_exit_required', 'DATA_RISK_EXIT_REQUIRED'), ('manual_research_override', 'None'), ('manual_override_reason', 'None'), ('strategy_config', 'self.config'), ('evaluated_at', 'self.t'), ('source_reason_codes', "{'data_quality_gate': self.gate_codes}"))),
    ('_ManagementRun._cause', (('component', "'trim'"), ('code', "'PRIOR_FLOW_UNAVAILABLE'"))),
    ('_ManagementRun._keep', (('label', "'trim_prior_flow_unavailable'"), ('result', 'calculate_flow_score(FlowScoreInput(etf_norm_5_zscore=None, etf_norm_20_zscore=None, flow_accel_zscore=None, cvd_spread_zscore=None, spot_dominance_zscore=None), core_weights=dict(self.config.scoring_weights.core_flow), full_weights=dict(self.config.scoring_weights.full_flow), config_metadata=self.metadata)'))),
    ('calculate_flow_score', (('inputs', 'FlowScoreInput(etf_norm_5_zscore=None, etf_norm_20_zscore=None, flow_accel_zscore=None, cvd_spread_zscore=None, spot_dominance_zscore=None)'), ('core_weights', 'dict(self.config.scoring_weights.core_flow)'), ('full_weights', 'dict(self.config.scoring_weights.full_flow)'), ('config_metadata', 'self.metadata'))),
    ('FlowScoreInput', (('etf_norm_5_zscore', 'None'), ('etf_norm_20_zscore', 'None'), ('flow_accel_zscore', 'None'), ('cvd_spread_zscore', 'None'), ('spot_dominance_zscore', 'None'))),
    ('dict', (('#0', 'self.config.scoring_weights.core_flow'),)),
    ('dict', (('#0', 'self.config.scoring_weights.full_flow'),)),
    ('_ManagementRun._keep', (('label', "'trim'"), ('result', 'trim_rules_from_results(lifecycle=self.lifecycle, hold_score=hold, euphoria=run.euphoria_result, crowding=run.crowding_result, current_flow=run.flow_result, prior_flow=prior_flow, strategy_config=self.config)'))),
    ('trim_rules_from_results', (('lifecycle', 'self.lifecycle'), ('hold_score', 'hold'), ('euphoria', 'run.euphoria_result'), ('crowding', 'run.crowding_result'), ('current_flow', 'run.flow_result'), ('prior_flow', 'prior_flow'), ('strategy_config', 'self.config'))),
    ('_DailyRun.latest_higher_low', ()),
    ('_ManagementRun._keep', (('label', "'trailing_higher_low'"), ('result', 'higher_low'))),
    ('ConfirmedTrailingStructure', (('structure_id', "f'{higher_low.feature_id}:{higher_low.higher_low_timestamp.isoformat()}'"), ('source_feature_id', 'higher_low.feature_id'), ('direction', 'self.lifecycle.direction'), ('structure_type', 'HIGHER_LOW'), ('price', 'higher_low.higher_low_price'), ('level_timestamp', 'higher_low.higher_low_timestamp'), ('detected_at', 'higher_low.detected_at'), ('config_metadata', 'self.metadata'), ('reason_codes', 'tuple(higher_low.reason_codes)'))),
    ('higher_low.higher_low_timestamp.isoformat', ()),
    ('tuple', (('#0', 'higher_low.reason_codes'),)),
    ('_ManagementRun._keep', (('label', "'trailing_buffer'"), ('result', 'volatility_buffer_for_invalidation({}, atr=self.run_.atr, atr_multiplier=stop_buffers.atr_multiplier, atr_window=stop_buffers.atr_period, config_metadata=self.metadata)'))),
    ('volatility_buffer_for_invalidation', (('invalidation', '{}'), ('atr', 'self.run_.atr'), ('atr_multiplier', 'stop_buffers.atr_multiplier'), ('atr_window', 'stop_buffers.atr_period'), ('config_metadata', 'self.metadata'))),
    ('_ManagementRun._keep', (('label', "'trailing_stop'"), ('result', 'trail_stop_for_position(self.lifecycle, structure=structure, buffer=buffer, current_price=self.price, as_of=self.t)'))),
    ('trail_stop_for_position', (('lifecycle', 'self.lifecycle'), ('structure', 'structure'), ('buffer', 'buffer'), ('current_price', 'self.price'), ('as_of', 'self.t'))),
    ('list', (('#0', 'trail.reason_codes'),)),
    ('self.structure.as_record', ()),
    ('_ManagementRun._new_structural_confirmation', (('trail', 'trail'),)),
    ('_ManagementRun._normal_score', (('z_input', "'TREND_Z_M4'"), ('input_id', "'ADD_MOMENTUM_SCORE'"), ('component', "'add'"))),
    ('_ManagementRun._structure_at', (('label', "'add_structure'"), ('stop_price', 'trail.stop_price'), ('component', "'add'"))),
    ('_ManagementRun._cause', (('component', "'add'"), ('code', "'NEW_STRUCTURE_SCORE_INPUT_MISSING'"))),
    ('_ManagementRun._keep', (('label', "'risk_at_stop_current'"), ('result', 'self._risk_at_stop(self.lifecycle.tranches, self.lifecycle.stop_price)'))),
    ('_ManagementRun._risk_at_stop', (('tranches', 'self.lifecycle.tranches'), ('stop_price', 'self.lifecycle.stop_price'))),
    ('_ManagementRun._keep', (('label', "'risk_at_stop_proposed'"), ('result', 'self._risk_at_stop(self.lifecycle.tranches, trail.stop_price)'))),
    ('_ManagementRun._risk_at_stop', (('tranches', 'self.lifecycle.tranches'), ('stop_price', 'trail.stop_price'))),
    ('_ManagementRun._keep', (('label', "'add_tranche'"), ('result', 'next_tranche_for_position(self.lifecycle, self.armed.position_size, entry_price=self.price, config=self.config, config_metadata=self.metadata)'))),
    ('next_tranche_for_position', (('lifecycle', 'self.lifecycle'), ('position_size', 'self.armed.position_size'), ('entry_price', 'self.price'), ('schedule', '<default>'), ('config', 'self.config'), ('config_metadata', 'self.metadata'))),
    ('_ManagementRun._no_adding_flags', ()),
    ('reasons.extend', (('#0', '(REASON_ADD_NO_FURTHER_TRANCHE, *tranche.reason_codes)'),)),
    ('reasons.extend', (('#0', '(code for code in result.reason_codes if code not in reasons)'),)),
    ('risk_improvement_component_score', (('current_risk', 'current.risk_at_stop'), ('proposed_risk', 'proposed.risk_at_stop'))),
    ('_ManagementRun._keep', (('label', "'add_score'"), ('result', 'calculate_add_score(AddScoreInput(new_structure_score=new_structure, flow_score=flow, positioning_score=run.positioning_score, momentum_score=momentum, risk_improvement_score=improvement.score), strategy_config=self.config)'))),
    ('calculate_add_score', (('inputs', 'AddScoreInput(new_structure_score=new_structure, flow_score=flow, positioning_score=run.positioning_score, momentum_score=momentum, risk_improvement_score=improvement.score)'), ('strategy_config', 'self.config'))),
    ('AddScoreInput', (('new_structure_score', 'new_structure'), ('flow_score', 'flow'), ('positioning_score', 'run.positioning_score'), ('momentum_score', 'momentum'), ('risk_improvement_score', 'improvement.score'))),
    ('_ManagementRun._keep', (('label', "'risk_at_stop_projected'"), ('result', "self._risk_at_stop((*self.lifecycle.tranches, {'tranche_id': 'projected_add', 'quantity': tranche.allocation.quantity, 'entry_price': self.price}), trail.stop_price)"))),
    ('_ManagementRun._risk_at_stop', (('tranches', "(*self.lifecycle.tranches, {'tranche_id': 'projected_add', 'quantity': tranche.allocation.quantity, 'entry_price': self.price})"), ('stop_price', 'trail.stop_price'))),
    ('_ManagementRun._keep', (('label', "'add_requirements'"), ('result', "add_requirements_from_results(lifecycle=self.lifecycle, current_price=self.price, add_score=add_score, risk_improvement=improvement, projected_risk_at_stop=projected, new_structural_confirmation=confirmation, regime_supportive=self._regime_supportive(), flow_supportive=self._flow_supportive(), positioning_healthy=self._positioning_healthy(), strategy_config=self.config, source_reason_codes={'data_quality_gate': self.gate_codes})"))),
    ('add_requirements_from_results', (('lifecycle', 'self.lifecycle'), ('current_price', 'self.price'), ('add_score', 'add_score'), ('risk_improvement', 'improvement'), ('projected_risk_at_stop', 'projected'), ('new_structural_confirmation', 'confirmation'), ('regime_supportive', 'self._regime_supportive()'), ('flow_supportive', 'self._flow_supportive()'), ('positioning_healthy', 'self._positioning_healthy()'), ('strategy_config', 'self.config'), ('source_reason_codes', "{'data_quality_gate': self.gate_codes}"))),
    ('_ManagementRun._regime_supportive', ()),
    ('_ManagementRun._flow_supportive', ()),
    ('_ManagementRun._positioning_healthy', ()),
    ('reasons.extend', (('#0', 'requirements.reason_codes'),)),
    ('reasons.append', (('#0', 'REASON_ADD_DATA_QUALITY_GATE'),)),
    ('any', (('#0', '(state is True for state in flags.values())'),)),
    ('flags.values', ()),
    ('reasons.append', (('#0', 'REASON_RULEBOOK_24_NO_ADDING'),)),
    ('any', (('#0', '(state is None for state in flags.values())'),)),
    ('flags.values', ()),
    ('reasons.append', (('#0', 'REASON_RULEBOOK_24_FLAG_UNKNOWN'),)),
    ('tuple', (('#0', 'requirements.reason_codes'),)),
    ('_ManagementRun._cause', (('component', "'add'"), ('code', "'NEW_STRUCTURAL_CONFIRMATION_INPUT_MISSING'"))),
    ('max', (('#0', 'entered'),)),
    ('bool', (('#0', 'trail.advanced and trail.structure_type == HIGHER_LOW and (trail.structure_level_timestamp > latest)'),)),
    ('calculate_risk_at_stop', (('tranches', 'tranches'), ('stop_price', 'stop_price'), ('nav', 'self.nav'), ('direction', 'self.lifecycle.direction'), ('convention', '<default>'), ('target_fraction_nav', '<default>'), ('maximum_fraction_nav', '<default>'), ('config', 'self.config'), ('config_metadata', 'self.metadata'))),
    ('_ManagementRun._cause', (('component', "'add'"), ('code', "'REGIME_SUPPORTIVE_PREDICATE_INPUT_MISSING'"))),
    ('_ManagementRun._cause', (('component', "'add'"), ('code', "'FLOW_SUPPORTIVE_PREDICATE_INPUT_MISSING'"))),
    ('bool', (('#0', 'decision_greater_equal(flow.score, FLOW_SUPPORTIVE_MIN)'),)),
    ('decision_greater_equal', (('left', 'flow.score'), ('right', 'FLOW_SUPPORTIVE_MIN'))),
    ('all', (('#0', '(value is not None for value in (inputs.range_percentile, inputs.upside_return, inputs.funding_zscore, inputs.basis_zscore, inputs.oi_intensity_percentile, inputs.volatility_percentile))'),)),
    ('instant.replace', (('minute', '0'), ('second', '0'), ('microsecond', '0'))),
    ('_DailyRun', (('track', 'track'), ('shared', 'shared'), ('state', 'state'), ('config', 'config'), ('rv20_cache', 'rv20_cache'))),
    ('_DailyRun.run', ()),
    ('_utc', (('value', 'as_of'), ('name', "'as_of'"))),
    ('dict', (('#0', 'config.run_metadata()'),)),
    ('config.run_metadata', ()),
    ('is_daily_decision_instant', (('instant', 'as_of'),)),
    ('_followup', (('pending', 'pending'), ('as_of', 'as_of'), ('outcome', 'FOLLOWUP_ADD_DROPPED'), ('reasons', '(DROP_SUPERSEDED_BY_DECISION,)'), ('intent', 'None'), ('recheck', 'None'))),
    ('len', (('#0', 'later'),)),
    ('len', (('#0', 'moved'),)),
    ('_followup', (('pending', 'pending'), ('as_of', 'as_of'), ('outcome', 'FOLLOWUP_ADD_DROPPED'), ('reasons', '(reason,)'), ('intent', 'None'), ('recheck', 'None'))),
    ('next_tranche_for_position', (('lifecycle', 'lifecycle'), ('position_size', 'pending.armed.position_size'), ('entry_price', 'price'), ('schedule', '<default>'), ('config', 'config'), ('config_metadata', 'metadata'))),
    ('calculate_risk_at_stop', (('tranches', "(*lifecycle.tranches, {'tranche_id': 'projected_add', 'quantity': tranche.allocation.quantity, 'entry_price': price})"), ('stop_price', 'lifecycle.stop_price'), ('nav', 'nav'), ('direction', 'lifecycle.direction'), ('convention', '<default>'), ('target_fraction_nav', '<default>'), ('maximum_fraction_nav', '<default>'), ('config', 'config'), ('config_metadata', 'metadata'))),
    ('_summary', (('result', 'result'),)),
    ('sorted', (('#0', 'results.items()'),)),
    ('results.items', ()),
    ('tuple', (('#0', 'dict.fromkeys((code for result in results.values() for code in result.reason_codes))'),)),
    ('dict.fromkeys', (('#0', '(code for result in results.values() for code in result.reason_codes)'),)),
    ('results.values', ()),
    ('_followup', (('pending', 'pending'), ('as_of', 'as_of'), ('outcome', 'FOLLOWUP_ADD_DROPPED'), ('reasons', '(DROP_RISK_RECHECK_INCOMPLETE, *codes)'), ('intent', 'None'), ('recheck', 'recheck'))),
    ('_followup', (('pending', 'pending'), ('as_of', 'as_of'), ('outcome', 'FOLLOWUP_ADD_DROPPED'), ('reasons', '(DROP_RISK_EXCEEDED_AT_CALLBACK,)'), ('intent', 'None'), ('recheck', 'recheck'))),
    ('_followup', (('pending', 'pending'), ('as_of', 'as_of'), ('outcome', 'FOLLOWUP_ADD_EMITTED'), ('reasons', '()'), ('intent', 'pending.intent'), ('recheck', 'recheck'))),
    ('trail_stop_for_position', (('lifecycle', 'lifecycle'), ('structure', 'structure'), ('buffer', 'buffer'), ('current_price', 'price'), ('as_of', "_utc(as_of, 'as_of')"))),
    ('_utc', (('value', 'as_of'), ('name', "'as_of'"))),
    ('result.as_record', ()),
    ('result.as_record().items', ()),
    ('decided.as_record', ()),
    ('decided.as_record().items', ()),
    ('dataclasses.replace', (('#0', 'intent'), ('trailing_stop', 'result'))),
    ('sealed', (('payload', "{'decision_time': pending.decision_time, 'intent': intent.as_record() if intent is not None else None, 'outcome': outcome, 'reasons': list(reasons), 'recheck': recheck, 'resolved_at': as_of, 'schema_version': ADD_FOLLOWUP_VERSION}"),)),
    ('intent.as_record', ()),
    ('list', (('#0', 'reasons'),)),
    ('sealed', (('payload', "{'adopted_constants': {'data_risk_exit_required': DATA_RISK_EXIT_REQUIRED, 'flow_supportive_min': FLOW_SUPPORTIVE_MIN, 'open_interest_unit': OPEN_INTEREST_UNIT, 'regime_bear_labels': list(REGIME_BEAR_LABELS), 'regime_supportive_labels': list(REGIME_SUPPORTIVE_LABELS), 'return_horizon_daily_bars': RETURN_HORIZON_DAILY_BARS, 'uniform_percentile_min_observations': UNIFORM_PERCENTILE_MIN_OBSERVATIONS, 'uniform_percentile_window_days': UNIFORM_PERCENTILE_WINDOW_DAYS, 'uniform_zscore_min_observations': UNIFORM_ZSCORE_MIN_OBSERVATIONS, 'uniform_zscore_window_observations': UNIFORM_ZSCORE_WINDOW_OBSERVATIONS}, 'action_vocabulary': list(_v1.TRADE_ACTION_VOCABULARY), 'composition_version': COMPOSITION_VERSION, 'eligibility_owner': _v1.TRADE_ELIGIBILITY_COMPOSITE_OWNER_VERSION, 'envelope_owner': _v1.TRADE_ACTION_COMPARISON_OWNER_VERSION, 'feature_names': list(FEATURE_NAMES), 'long_setup_order': list(LONG_SETUPS), 'order': list(COMPOSITION_ORDER), 'call_sites': [[callee, [list(pair) for pair in arguments]] for callee, arguments in CALL_SITES], 'producers': dict(sorted(PRODUCERS.items())), 'setups': list(SETUPS), 'setup_evaluability_rule': SETUP_EVALUABILITY_RULE, 'trade_band': list(TRADE_BAND_ACTIONS), 'watch_bucket': WATCH_BUCKET}"),)),
    ('list', (('#0', 'REGIME_BEAR_LABELS'),)),
    ('list', (('#0', 'REGIME_SUPPORTIVE_LABELS'),)),
    ('list', (('#0', '_v1.TRADE_ACTION_VOCABULARY'),)),
    ('list', (('#0', 'FEATURE_NAMES'),)),
    ('list', (('#0', 'LONG_SETUPS'),)),
    ('list', (('#0', 'COMPOSITION_ORDER'),)),
    ('list', (('#0', 'pair'),)),
    ('dict', (('#0', 'sorted(PRODUCERS.items())'),)),
    ('sorted', (('#0', 'PRODUCERS.items()'),)),
    ('PRODUCERS.items', ()),
    ('list', (('#0', 'SETUPS'),)),
    ('list', (('#0', 'TRADE_BAND_ACTIONS'),)),
)


@D.pinned
def composition_contract() -> dict[str, Any]:
    return sealed(
        {
            "adopted_constants": {
                "data_risk_exit_required": DATA_RISK_EXIT_REQUIRED,
                "flow_supportive_min": FLOW_SUPPORTIVE_MIN,
                "open_interest_unit": OPEN_INTEREST_UNIT,
                "regime_bear_labels": list(REGIME_BEAR_LABELS),
                "regime_supportive_labels": list(REGIME_SUPPORTIVE_LABELS),
                "return_horizon_daily_bars": RETURN_HORIZON_DAILY_BARS,
                "uniform_percentile_min_observations": UNIFORM_PERCENTILE_MIN_OBSERVATIONS,
                "uniform_percentile_window_days": UNIFORM_PERCENTILE_WINDOW_DAYS,
                "uniform_zscore_min_observations": UNIFORM_ZSCORE_MIN_OBSERVATIONS,
                "uniform_zscore_window_observations": UNIFORM_ZSCORE_WINDOW_OBSERVATIONS,
            },
            "action_vocabulary": list(_v1.TRADE_ACTION_VOCABULARY),
            "composition_version": COMPOSITION_VERSION,
            "eligibility_owner": _v1.TRADE_ELIGIBILITY_COMPOSITE_OWNER_VERSION,
            "envelope_owner": _v1.TRADE_ACTION_COMPARISON_OWNER_VERSION,
            "feature_names": list(FEATURE_NAMES),
            "long_setup_order": list(LONG_SETUPS),
            "order": list(COMPOSITION_ORDER),
            "call_sites": [[callee, [list(pair) for pair in arguments]] for callee, arguments in CALL_SITES],
            "producers": dict(sorted(PRODUCERS.items())),
            "setups": list(SETUPS),
            "setup_evaluability_rule": SETUP_EVALUABILITY_RULE,
            "trade_band": list(TRADE_BAND_ACTIONS),
            "watch_bucket": WATCH_BUCKET,
        }
    )
