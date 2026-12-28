"""POSTP1-001V2R1 stage 2: canonical-bar origins and the fresh/fixed edge rule.

Design references: RR6, R2-5 and Q12, R3-4 and Q13, and Q19's monthly sessions.

- **Hourly OHLCV bars** are captured as sealed native records,
  ``PROSPECTIVE_OHLCV_HOUR_V1``, and admitted through the stage-1 capture
  contract like every family. A record is the owner's ``OhlcvBar`` with its
  ``observation_time`` and an ``available_at`` that restates V1's point-in-time
  rule exactly: the later of the bar's close and its ingestion.
- **The OHLCV selector** is the owner's own eligibility and series checks from
  ``btc_predictor.data.ohlcv``: the bar-close and ingestion rule, one source
  series per provider, and one bar per source hour.
- **Each canonical session** (``1d``, ``1w``, ``1mo``) originates at one
  decision, five minutes after it closes (R2-5, Q12, Q19). For a daily session
  that is V1's ``STRATEGY_DAILY`` decision, shared with the day's last hourly
  decision; a weekly session's is the Monday ``00:05`` daily decision; a monthly
  session's is the first daily decision of the next month.
- **The derivation** runs ``build_canonical_market_bars`` once, at the origin,
  on the receipt-admitted constituent hours, with ``data_available_at`` equal to
  the origin's cutoff. Its sealed record binds the origin receipt and the census.
- **Later decisions** read the fixed record, bound by its identity, its origin
  cutoff and the authorized receipt chain. They never rederive it with a later
  cutoff, so a bar absent at its origin stays absent (RR6, R3-4).
- **Raw hourly reads,** such as the stop classifier's current and prior hours,
  follow the consuming decision's own receipt, as V1 does (Q13).
- **No history before the epoch** (R2-5, Q12, Q32): an hour whose own hourly
  decision precedes the chain's genesis is outside every OHLCV scope, whenever
  it is committed, so a session straddling the genesis has no bar.
- **The store** of fixed derivations comes only from verification (S2-1), is
  read only at a decision the chain admits (S2-4), and must hold every session
  the chain can derive.
"""

from __future__ import annotations

import copy
import json
from dataclasses import InitVar, dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Mapping, Sequence

from btc_predictor.data import ohlcv as _ohlcv
from btc_predictor.data.ohlcv import OhlcvBar
from btc_predictor.research import prospective_integration_corpus as _v1
from btc_predictor.research import prospective_r1_capture as C
from btc_predictor.research import prospective_r1_drift as D

OHLCV_HOUR_VERSION = C.OHLCV_HOUR_SCHEMA_VERSION  # registered with its family in the capture contract
SESSION_DERIVATION_VERSION = "PROSPECTIVE_CANONICAL_SESSION_DERIVATION_V1"
BARS_CONTRACT_VERSION = "PROSPECTIVE_R1_CANONICAL_BAR_ORIGINS_V1"

SOURCE_TIMEFRAME = _ohlcv.CANONICAL_BTC_MARKET_BAR_SESSION.source_timeframe
SESSION_TIMEFRAMES = tuple(_ohlcv.CANONICAL_MARKET_BAR_TIMEFRAMES)
_HOUR = timedelta(hours=1)
_PRICE_FIELDS = ("open", "high", "low", "close", "volume")
_TEXT_FIELDS = ("exchange", "provider", "symbol")


# ---------------------------------------------------------------------------
# The hourly OHLCV native record
# ---------------------------------------------------------------------------


def _hour_payload(bar: OhlcvBar) -> dict[str, Any]:
    if not isinstance(bar, OhlcvBar):
        raise C.CaptureRefused("an OHLCV hour is built from the owner's OhlcvBar")
    record = bar.as_record()
    timestamp = C._utc(record["timestamp"], "OHLCV timestamp")
    if timestamp != C._floor_hour(timestamp):
        raise C.CaptureRefused("an OHLCV hour starts on an exact UTC hour")
    if record["timeframe"] != SOURCE_TIMEFRAME:
        raise C.CaptureRefused(f"an OHLCV hour has the {SOURCE_TIMEFRAME} source timeframe")
    for field in _PRICE_FIELDS:
        value = record[field]
        if not isinstance(value, Decimal) or not value.is_finite():
            raise C.CaptureRefused(f"the OHLCV {field} must be a finite Decimal")
    for field in _TEXT_FIELDS:
        if not isinstance(record[field], str) or not record[field]:
            raise C.CaptureRefused(f"the OHLCV {field} must be a non-empty string")
    ingested_at = C._utc(record["ingested_at"], "OHLCV ingested_at")
    closed_at = _ohlcv.next_bar_timestamp(timestamp, SOURCE_TIMEFRAME)
    return {
        # V1's raw_provider_ohlcv rule is "bar close <= decision_time and
        # ingested_at <= decision_time"; the later of the two restates it exactly
        "available_at": max(closed_at, ingested_at),
        "close": record["close"],
        "exchange": record["exchange"],
        "high": record["high"],
        "ingested_at": ingested_at,
        "low": record["low"],
        "observation_time": timestamp,
        "open": record["open"],
        "provider": record["provider"],
        "schema_version": OHLCV_HOUR_VERSION,
        "symbol": record["symbol"],
        "timeframe": record["timeframe"],
        "volume": record["volume"],
    }


@D.pinned
def build_ohlcv_hour(bar: OhlcvBar) -> dict[str, Any]:
    """The sealed native record of one captured hourly bar."""

    return C._sealed(_hour_payload(bar))


@D.pinned
def ohlcv_bar_from_record(record: Mapping[str, Any]) -> OhlcvBar:
    return OhlcvBar(
        timestamp=record["observation_time"],
        exchange=record["exchange"],
        symbol=record["symbol"],
        timeframe=record["timeframe"],
        open=record["open"],
        high=record["high"],
        low=record["low"],
        close=record["close"],
        volume=record["volume"],
        provider=record["provider"],
        ingested_at=record["ingested_at"],
    )


@D.pinned
def replay_ohlcv_hour(record_sha256: str, resolver: Any) -> dict[str, Any]:
    """Resolve one hourly record and rebuild it from the owner's bar; any difference refuses."""

    persisted = resolver.resolve(record_sha256, schema_version=OHLCV_HOUR_VERSION)
    derived = build_ohlcv_hour(ohlcv_bar_from_record(persisted))
    if derived != persisted:
        raise C.CaptureRefused("an OHLCV hour differs from its normalized owner bar")
    return derived


# ---------------------------------------------------------------------------
# The OHLCV family adapter
# ---------------------------------------------------------------------------


@D.pinned
def ohlcv_scope_times(
    decision_time: datetime,
    *,
    epoch_genesis: datetime,
    declared_times_list: Sequence[datetime],
    first_hour: datetime,
    hour_count: int,
) -> tuple[datetime, ...]:
    """An OHLCV scope is a run of exact hours, a session's constituents or a raw read,
    less any hour before the epoch (Q32): a session straddling the genesis has no
    bar, as warmup."""

    return tuple(
        hour
        for hour in _requested_hours(decision_time, first_hour=first_hour, hour_count=hour_count)
        if C.hour_in_epoch(hour, epoch_genesis)
    )


def _requested_hours(decision_time: datetime, *, first_hour: datetime, hour_count: int) -> tuple[datetime, ...]:
    first = C._utc(first_hour, "first hour")
    if first != C._floor_hour(first):
        raise C.CaptureRefused("an OHLCV scope starts on an exact UTC hour")
    if not isinstance(hour_count, int) or isinstance(hour_count, bool) or hour_count < 1:
        raise C.CaptureRefused("an OHLCV scope covers at least one hour")
    hours = tuple(first + offset * _HOUR for offset in range(hour_count))
    if hours[-1] + _HOUR > C._utc(decision_time, "decision time"):
        raise C.CaptureRefused("an OHLCV scope covers only hours closed by the decision")
    return hours


def _verify_ohlcv(native_sha256: str, resolver: Any) -> C.VerifiedObservation:
    record = replay_ohlcv_hour(native_sha256, resolver)
    return C.VerifiedObservation(
        native=record,
        identity={"provider": record["provider"], "timeframe": record["timeframe"]},
        observation_time=record["observation_time"],
        available_at=record["available_at"],
        usable=True,
        unusable_reason=None,
    )


def _run_ohlcv_scope(
    natives: Sequence[Mapping[str, Any]],
    *,
    decision_time: datetime,
    resolver: Any,
    first_hour: datetime,
    hour_count: int,
) -> C.ScopeResult:
    """The owner's own checks, per provider: point-in-time eligibility, then one
    source series and one bar per source hour among the eligible bars, exactly as
    ``build_canonical_market_bars`` applies them."""

    # the census passes only the scope's records, the epoch's hours among these
    hours = set(_requested_hours(decision_time, first_hour=first_hour, hour_count=hour_count))
    by_provider: dict[str, list[OhlcvBar]] = {}
    for native in natives:
        record = replay_ohlcv_hour(native[C.DIGEST_FIELD], resolver)
        if record["observation_time"] not in hours:
            raise C.CaptureRefused("an OHLCV record outside the scope reached its selector")
        by_provider.setdefault(record["provider"], []).append(ohlcv_bar_from_record(record))
    selected: list[tuple[str, datetime, datetime]] = []
    outputs: list[dict[str, Any]] = []
    for provider in sorted(by_provider):
        eligible = sorted(
            (
                bar
                for bar in by_provider[provider]
                if _ohlcv._source_bar_is_point_in_time_available(bar, decision_time, SOURCE_TIMEFRAME)
            ),
            key=lambda bar: bar.timestamp,
        )
        _ohlcv._validate_single_source_series(eligible)
        _ohlcv._validate_unique_source_hours(eligible)
        identity = C.identity_sha256(C.FAMILY_OHLCV, {"provider": provider, "timeframe": SOURCE_TIMEFRAME})
        for bar in eligible:
            record = build_ohlcv_hour(bar)
            selected.append((identity, record["observation_time"], record["available_at"]))
            outputs.append(record)
    return C.ScopeResult(C.SCOPE_SELECTED, None, tuple(selected), tuple(outputs))


def _ohlcv_selector_eligible(native: Mapping[str, Any], decision: datetime) -> bool:
    """The owner's bar-close and ingestion rule, as the record's ``available_at`` states it."""

    return native.get("available_at") <= decision


OHLCV_ADAPTER = C.FamilyAdapter(
    C.FAMILY_OHLCV,
    ohlcv_scope_times,
    _verify_ohlcv,
    _run_ohlcv_scope,
    (),  # an absent hour is an explicit gap, never a refusal: the owner emits no bar
    _ohlcv_selector_eligible,
    C._floor_hour,
)
COMPANION_ADAPTERS = {C.FAMILY_OHLCV: OHLCV_ADAPTER}  # the census takes no other (S4R2-2)


@D.pinned
def ohlcv_census(
    *,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    cutoff: datetime,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
    first_hour: datetime,
    hour_count: int,
) -> C.CensusResult:
    return C.run_census(
        family=C.FAMILY_OHLCV,
        plan=plan,
        chain=chain,
        cutoff=cutoff,
        attempts=attempts,
        resolver=resolver,
        scope_arguments={"first_hour": first_hour, "hour_count": hour_count},
        adapter=OHLCV_ADAPTER,
    )


# ---------------------------------------------------------------------------
# Session origins (R2-5, Q12, Q19)
# ---------------------------------------------------------------------------


@D.pinned
def session_hours(timeframe: str, session_start: datetime) -> tuple[datetime, ...]:
    """The constituent source hours of one canonical session, by the owner's boundaries."""

    if timeframe not in SESSION_TIMEFRAMES:
        raise C.CaptureRefused(f"a canonical session has one of the timeframes {SESSION_TIMEFRAMES}")
    start = C._utc(session_start, "session start")
    if _ohlcv._bucket_start(start, timeframe) != start:
        raise C.CaptureRefused(f"{C._iso(start)} does not start a canonical {timeframe} session")
    end = _ohlcv.next_bar_timestamp(start, timeframe)
    return tuple(start + offset * _HOUR for offset in range(int((end - start) / _HOUR)))


@D.pinned
def session_origin(timeframe: str, session_start: datetime) -> datetime:
    """The one decision at which a session is derived: five minutes after it closes."""

    hours = session_hours(timeframe, session_start)
    origin = hours[-1] + _HOUR + _v1.DECISION_DELAY
    if timeframe == "1d" and origin != _v1.decision_time_for(hours[0], _v1.STRATEGY_DAILY_CADENCE):
        raise C.CaptureRefused("a daily session originates at V1's STRATEGY_DAILY decision")
    return origin


def _bar_record(bar: OhlcvBar) -> dict[str, Any]:
    return C._jsonable_output(bar.as_record())


@D.pinned
def derive_session_bars(
    *,
    timeframe: str,
    session_start: datetime,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
) -> dict[str, Any]:
    """The fixed derivation of one session at its origin, sealed.

    The OHLCV census runs at the origin over the session's constituent hours; for
    every planned provider the owner derives the session bar from the selected
    hours, with ``data_available_at`` equal to the origin's cutoff. A provider
    whose session is incomplete at the origin has no bar, explicitly.
    """

    hours = session_hours(timeframe, session_start)
    origin = session_origin(timeframe, session_start)
    census = ohlcv_census(
        plan=plan,
        chain=chain,
        cutoff=origin,
        attempts=attempts,
        resolver=resolver,
        first_hour=hours[0],
        hour_count=len(hours),
    )
    receipt = chain.receipt_at(origin)
    providers: dict[str, dict[str, Any]] = {}
    if not census.scope.refused:
        by_provider: dict[str, list[dict[str, Any]]] = {}
        for record in census.scope.outputs:
            by_provider.setdefault(record["provider"], []).append(record)
        for identity in C.plan_identities(C.validate_capture_plan(copy.deepcopy(dict(plan))), C.FAMILY_OHLCV):
            provider = identity["provider"]
            source = by_provider.get(provider, [])
            derived = _ohlcv.build_canonical_market_bars(
                [ohlcv_bar_from_record(record) for record in source],
                data_available_at=origin,
                timeframes=(timeframe,),
            )
            bars = [bar for bar in derived if bar.timestamp == hours[0]]
            providers[provider] = {
                "bar": _bar_record(bars[0]) if bars else None,
                "constituent_native_sha256s": sorted(record[C.DIGEST_FIELD] for record in source),
            }
    return C._sealed(
        {
            "census_sha256": census.as_record()[C.DIGEST_FIELD],
            "origin_cutoff": C._iso(origin),
            "providers": dict(sorted(providers.items())),
            "receipt_sequence": receipt["sequence"],
            "receipt_sha256": receipt[C.DIGEST_FIELD],
            "schema_version": SESSION_DERIVATION_VERSION,
            "scope_outcome": census.scope.outcome,
            "scope_reason": census.scope.reason,
            "session_definition": _ohlcv.CANONICAL_BTC_MARKET_BAR_SESSION.as_record(),
            "session_start": C._iso(hours[0]),
            "timeframe": timeframe,
        }
    )


def _check_record(record: Any) -> tuple[dict[str, Any], datetime, datetime]:
    """Schema, seal and origin of one fixed derivation, without the chain."""

    sealed = C._check_sealed(copy.deepcopy(record), SESSION_DERIVATION_VERSION, "session derivation")
    try:
        start = C._parse(sealed["session_start"])
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise C.CaptureRefused("a session derivation does not name its session") from exc
    origin = session_origin(sealed.get("timeframe"), start)
    if sealed.get("origin_cutoff") != C._iso(origin):
        raise C.CaptureRefused("a session derivation was not made at its session's origin")
    return sealed, start, origin


def _check_receipt(sealed: Mapping[str, Any], origin: datetime, chain: C.VerifiedReceiptChain) -> None:
    receipt = chain.receipt_at(origin)
    if (sealed.get("receipt_sha256"), sealed.get("receipt_sequence")) != (
        receipt[C.DIGEST_FIELD],
        receipt["sequence"],
    ):
        raise C.CaptureRefused("a session derivation is not bound to the authorized receipt at its origin")


@D.pinned
def verify_session_derivation(
    record: Mapping[str, Any],
    *,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
) -> dict[str, Any]:
    """Replay: the record is re-derived at its own origin, never at a later cutoff."""

    sealed, start, origin = _check_record(record)
    _check_receipt(sealed, origin, chain)
    derived = derive_session_bars(
        timeframe=sealed["timeframe"],
        session_start=start,
        plan=plan,
        chain=chain,
        attempts=attempts,
        resolver=resolver,
    )
    if derived != sealed:
        raise C.CaptureRefused("a session derivation does not reproduce at its origin")
    return derived


_MINT = object()  # held by fix_session_bars alone (S2-1)


@dataclass(frozen=True)
class FixedSessionBars:
    """Session derivations, each verified once at its own origin (RR6).

    Built only by ``fix_session_bars``: a direct construction, or a copy made by
    ``dataclasses.replace``, lacks its private token and refuses (S2-1). The
    records are held as canonical JSON, so nothing can change them afterwards; a
    later decision reads them and never rederives them.
    """

    timeframe: str
    _records_json: tuple[str, ...]
    _mint: InitVar[object] = None

    @D.pinned
    def __post_init__(self, _mint: object) -> None:
        if _mint is not _MINT:
            raise C.CaptureRefused("fixed session bars come only from fix_session_bars")

    @property
    def records(self) -> tuple[dict[str, Any], ...]:
        return tuple(json.loads(text) for text in self._records_json)


@D.pinned
def fix_session_bars(
    derivations: Sequence[Mapping[str, Any]],
    *,
    timeframe: str,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
) -> FixedSessionBars:
    """Verify each derivation at its own origin, once; one session derived twice refuses."""

    if timeframe not in SESSION_TIMEFRAMES:
        raise C.CaptureRefused(f"a canonical session has one of the timeframes {SESSION_TIMEFRAMES}")
    by_start: dict[datetime, dict[str, Any]] = {}
    for record in derivations:
        verified = verify_session_derivation(record, plan=plan, chain=chain, attempts=attempts, resolver=resolver)
        if verified["timeframe"] != timeframe:
            raise C.CaptureRefused(f"a {verified['timeframe']} derivation was offered as {timeframe}")
        start = C._parse(verified["session_start"])
        if start in by_start:
            raise C.CaptureRefused(f"the {timeframe} session {C._iso(start)} is derived twice")
        by_start[start] = verified
    return FixedSessionBars(
        timeframe, tuple(json.dumps(by_start[start], sort_keys=True) for start in sorted(by_start)), _mint=_MINT
    )


@D.pinned
def read_fixed_session_bars(
    fixed: FixedSessionBars,
    *,
    decision_time: datetime,
    chain: C.VerifiedReceiptChain,
) -> tuple[dict[str, Any], ...]:
    """The fixed derivations a decision reads, oldest first (RR6).

    The consuming decision must hold its own receipt in the chain (RR6, S2-4). A
    session whose origin follows the decision is a later legal derivation, which
    this decision never sees. Each visible record must be bound to the receipt the
    consuming chain holds at its origin. Every session the chain can derive, from
    the first whose origin is at or after the chain's genesis through the last
    whose origin is at or before the decision, must be present: an omitted
    session refuses and never shortens a lookback. A session originating before
    the genesis is not derivable, so the history starts with the epoch.
    """

    if not isinstance(fixed, FixedSessionBars):
        raise C.CaptureRefused("fixed session bars come only from fix_session_bars")
    decision = C._require_decision_instant(decision_time)
    chain.receipt_at(decision)  # the consuming decision is admitted by the chain (S2-4)
    visible: list[dict[str, Any]] = []
    for record in fixed.records:
        sealed, _, origin = _check_record(record)
        if sealed["timeframe"] != fixed.timeframe:
            raise C.CaptureRefused(f"a {sealed['timeframe']} derivation is held as {fixed.timeframe}")
        if origin > decision:
            continue
        _check_receipt(sealed, origin, chain)
        visible.append(sealed)
    present = {sealed["session_start"] for sealed in visible}
    # the first derivable session closes at or after the genesis's own hour
    start = _ohlcv._bucket_start(chain.genesis_cutoff - _v1.DECISION_DELAY - _HOUR, fixed.timeframe)
    while session_origin(fixed.timeframe, start) <= decision:
        if C._iso(start) not in present:
            raise C.CaptureRefused(f"the fixed {fixed.timeframe} sessions omit {C._iso(start)}")
        start = _ohlcv.next_bar_timestamp(start, fixed.timeframe)
    return tuple(visible)


# ---------------------------------------------------------------------------
# Raw hourly reads (R3-4, Q13)
# ---------------------------------------------------------------------------


@D.pinned
def stop_slot_observations(
    *,
    observation_time: datetime,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
) -> tuple[C.CensusResult, tuple[tuple[Any, ...], tuple[Any, ...]] | None]:
    """The stop classifier's raw reads, under the hourly decision's own receipt (Q13).

    The current and the prior hour are one OHLCV census at the decision, so a prior
    hour admitted after its own decision but before this one is read. Returns the
    census and V1's ``(providers, prior_providers)``, or ``None`` when the census
    refuses.
    """

    hour = C._utc(observation_time, "observation time")
    decision = _v1.decision_time_for(hour, _v1.STOP_HOURLY_CADENCE)
    census = ohlcv_census(
        plan=plan,
        chain=chain,
        cutoff=decision,
        attempts=attempts,
        resolver=resolver,
        first_hour=hour - _v1.PRIOR_OBSERVABLE_MAXIMUM_GAP,
        hour_count=2,
    )
    if census.scope.refused:
        return census, None

    def observations(at: datetime) -> tuple[Any, ...]:
        return tuple(
            _v1.ProviderObservation(
                provider_id=record["provider"],
                observation_time=record["observation_time"],
                available_at=record["available_at"],
                open=record["open"],
                high=record["high"],
                low=record["low"],
                close=record["close"],
            )
            for record in census.scope.outputs
            if record["observation_time"] == at
        )

    return census, (observations(hour), observations(hour - _v1.PRIOR_OBSERVABLE_MAXIMUM_GAP))


# ---------------------------------------------------------------------------
# The fresh/fixed edge rule (RR6, R3-4, Q13, R8-2, Q28)
# ---------------------------------------------------------------------------

EDGE_FRESH = "FRESH_AT_THE_CONSUMING_DECISION"
EDGE_FIXED = "FIXED_AT_ITS_ORIGIN"

EDGE_RULES: tuple[dict[str, Any], ...] = (
    {
        "design": ["RR6", "R2-5", "Q12", "Q19"],
        "edge": "a canonical session bar ending at the decision (1d, 1w, 1mo)",
        "rule": EDGE_FRESH,
        "statement": "derived at its origin, which is this decision, from the hours this receipt admits",
    },
    {
        "design": ["RR6", "R2-5", "R3-4", "Q13"],
        "edge": "a canonical session bar feeding a lookback",
        "rule": EDGE_FIXED,
        "statement": "the derivation fixed at its origin, bound by its identity, cutoff and receipt; "
        "never rederived, so a bar absent at its origin stays absent",
    },
    {
        "design": ["R3-4", "Q13"],
        "edge": "a raw hourly OHLCV read, including the stop classifier's current and prior hours",
        "rule": EDGE_FRESH,
        "statement": "read under the consuming decision's own receipt",
    },
    {
        "design": ["RR6", "R3-4", "Q13"],
        "edge": "an earlier decision's feature values and smoothed states",
        "rule": EDGE_FIXED,
        "statement": "the outputs fixed at their own decisions",
    },
    {
        "design": ["R8-2", "Q28"],
        "edge": "the hourly liquidation surface of an hourly decision",
        "rule": EDGE_FIXED,
        "statement": "classified at that hourly decision's receipt cutoff",
    },
    {
        "design": ["R8-2", "R9-1", "Q28"],
        "edge": "the daily liquidation value originating at a daily decision",
        "rule": EDGE_FRESH,
        "statement": "built from surfaces re-derived at the daily decision's receipt cutoff",
    },
    {
        "design": ["R8-2", "Q28"],
        "edge": "the liquidation percentile history",
        "rule": EDGE_FIXED,
        "statement": "each earlier day's value as fixed at its own origin",
    },
)


@D.pinned
def bars_contract() -> dict[str, Any]:
    return C._sealed(
        {
            "edge_rules": copy.deepcopy([dict(rule) for rule in EDGE_RULES]),  # nothing shared (S2-5)
            "ohlcv_hour_schema_version": OHLCV_HOUR_VERSION,
            "ohlcv_point_in_time_rule": _v1.PRICE_INPUT_SOURCES[C.FAMILY_OHLCV]["pit_rule"],
            "origin_rule": "a canonical session originates at the decision five minutes after it "
            "closes: STRATEGY_DAILY for a day, Monday 00:05 UTC for a week, the first daily decision "
            "of the next month for a month",
            "schema_version": BARS_CONTRACT_VERSION,
            "session_definition": _ohlcv.CANONICAL_BTC_MARKET_BAR_SESSION.as_record(),
            "session_derivation_schema_version": SESSION_DERIVATION_VERSION,
            "session_timeframes": list(SESSION_TIMEFRAMES),
        }
    )
