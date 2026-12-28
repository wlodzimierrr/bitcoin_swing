"""POSTP1-001V2R1 stage 4a: the ETF roster and the window adapter, fixed at origin.

Design references: Q2 and DR7 (the endpoint and the walk come from the closure
table), Q7 and RR8 (a frozen, dated roster), Q10 and R2-2 (the per-window cohort and
the adapter over the flow owner's own helpers), R3-5 and Q15 (T2 through the
ledger), Q47 (the roster is synthetic now, real later) and Q49 (each publication
day's windows are fixed at their origin).

- **The roster** (Q7, Q47) is a sealed record: each fund with its first session, any
  end session, and its citations to issuer or exchange publications. R1 freezes its
  schema, validation and hash binding; the real roster is a separately reviewed child
  supplied before collection. A fund is required for every session of its life, and
  the plan's ETF identities name exactly the roster's funds.
- **The native record** is one raw ``etf_flows`` row as the certified table holds it,
  built from the owner's ``EtfFlow``, with its observation date's UTC midnight as the
  capture key's time.
- **The window adapter** (R2-2) takes, per window, the cohort of roster funds active in
  at least one of its sessions (Q10). Record choice is the owner's
  ``_latest_available_flows_by_fund_date``, over records admitted as one per raw key;
  the sessions are the closure-table walk from the scheduled endpoint; each cohort
  fund's AUM is the owner's ``_latest_aum_by_fund`` at the earlier of the endpoint and
  its end session, summed in the owner's own order. The owner's summation, zero-AUM
  and reason-code rules are unchanged. When every cohort fund is active through the
  whole window, the result equals ``etf_flow_window`` with ``funds`` set to the cohort.
- **The census scope** of one decision expects, per planned fund, the 20-session
  window's sessions inside its life and the epoch. Every record of a planned fund dated
  through the day before the decision is examined, the AUM evidence preceding the window
  included (RR8): one dated off the epoch's sessions, or outside its fund's life, refuses
  the scope wherever it falls (S4R1-3, S4R1-5). A fund the roster does not list is
  audited out of scope and unused until a new roster version lists it (Q7, Q52). The
  walk is the census's own, from the closure calendar and the decision's receipt; no
  caller supplies one (S4R1-2).
- **Fixed at origin (Q49).** Each daily decision's windows are derived once, under its
  own receipt, and sealed; a store of them, complete from the genesis, is verified by
  re-derivation. At a decision the current windows are fresh, and each earlier
  publication day of the epoch, from the current walk's own session list, contributes
  the record of its own origin, the first decision whose endpoint it is; a day whose
  origin refused contributes no windows, and the days before it still count (S4R1-4).
  A later restatement never rewrites an earlier day.
"""

from __future__ import annotations

import copy
import json
from collections.abc import Mapping, Sequence
from dataclasses import InitVar, dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any

from btc_predictor.data import EtfFlow
from btc_predictor.db import raw as _raw
from btc_predictor.features import flow as _flow
from btc_predictor.features.flow import EtfFlowFeatureResult
from btc_predictor.research import prospective_integration_corpus as _v1
from btc_predictor.research import prospective_r1_calendar as K
from btc_predictor.research import prospective_r1_capture as C
from btc_predictor.research import prospective_r1_drift as D
from btc_predictor.research import prospective_r1_sql as S

ROSTER_VERSION = "PROSPECTIVE_ETF_ROSTER_V1"
DECISION_VERSION = "PROSPECTIVE_ETF_DECISION_WINDOWS_V1"
ETF_CONTRACT_VERSION = "PROSPECTIVE_R1_ETF_WINDOWS_V1"

OUTCOME_DERIVED = "DERIVED"
OUTCOME_REFUSED = "REFUSED"

CAUSE_OUTSIDE_LIFE = "ETF_FLOW_OUTSIDE_ROSTER_LIFE"
REASON_INPUT_MISSING = "ETF_FLOW_INPUT_MISSING"  # the owner's own reason codes
REASON_AUM_MISSING = "ETF_FLOW_AUM_MISSING"

CITATION_FIELDS = ("document_title", "publisher", "retrieved_at", "retrieved_sha256", "url")
FUND_FIELDS = ("citations", "end_session", "first_session", "fund")
_WINDOWS = {
    _flow.FIVE_DAY_ETF_FLOW_WINDOW_DAYS: (_flow.FIVE_DAY_ETF_FLOW_FEATURE_ID, _flow.FIVE_DAY_ETF_NORM_FEATURE_ID),
    _flow.TWENTY_DAY_ETF_FLOW_WINDOW_DAYS: (_flow.TWENTY_DAY_ETF_FLOW_FEATURE_ID, _flow.TWENTY_DAY_ETF_NORM_FEATURE_ID),
}
_FIVE, _TWENTY = sorted(_WINDOWS)
_DAY = timedelta(days=1)
_HEX = frozenset("0123456789abcdef")


# ---------------------------------------------------------------------------
# The roster (Q7, Q47)
# ---------------------------------------------------------------------------


def _session(value: Any, what: str) -> date:
    if not isinstance(value, str):
        raise C.CaptureRefused(f"{what} is an ISO date")
    try:
        day = date.fromisoformat(value)
    except ValueError as exc:
        raise C.CaptureRefused(f"{what} is an ISO date") from exc
    if day.isoformat() != value:
        raise C.CaptureRefused(f"{what} is an ISO date")
    return day


def _check_citation(citation: Any, fund: str) -> None:
    if not isinstance(citation, Mapping) or tuple(sorted(citation)) != CITATION_FIELDS:
        raise C.CaptureRefused(f"a citation of {fund} carries exactly {list(CITATION_FIELDS)}")
    if not all(isinstance(citation[name], str) and citation[name] for name in CITATION_FIELDS):
        raise C.CaptureRefused(f"a citation of {fund} has an empty field")
    digest = citation["retrieved_sha256"]
    if len(digest) != 64 or not set(digest) <= _HEX:
        raise C.CaptureRefused(f"a citation of {fund} binds its retrieved copy by SHA-256")
    try:
        if C._iso(C._parse(citation["retrieved_at"])) != citation["retrieved_at"]:
            raise ValueError(citation["retrieved_at"])
    except (TypeError, ValueError) as exc:
        raise C.CaptureRefused(f"a citation of {fund} names its retrieval as UTC text") from exc


@D.pinned
def validate_roster(roster: Any) -> dict[str, Any]:
    """Schema, dated lives and citations; the funds sorted, each once."""

    sealed = C._check_sealed(copy.deepcopy(roster), ROSTER_VERSION, "ETF roster")
    if set(sealed) != {"funds", "roster_id", "schema_version", C.DIGEST_FIELD}:
        raise C.CaptureRefused("the ETF roster carries exactly its funds, its id and its version")
    if not isinstance(sealed["roster_id"], str) or not sealed["roster_id"]:
        raise C.CaptureRefused("the ETF roster names its id")
    funds = sealed["funds"]
    if not isinstance(funds, list) or not funds:
        raise C.CaptureRefused("the ETF roster lists at least one fund")
    names: list[str] = []
    fund_column = _raw.etf_flows.c.fund.type.length
    for entry in funds:
        if not isinstance(entry, Mapping) or tuple(sorted(entry)) != FUND_FIELDS:
            raise C.CaptureRefused(f"a roster fund carries exactly {list(FUND_FIELDS)}")
        fund = entry["fund"]
        if not isinstance(fund, str) or not fund or len(fund) > fund_column:
            raise C.CaptureRefused(f"a roster fund is named by a string of at most {fund_column}")
        first = _session(entry["first_session"], f"{fund}'s first session")
        if entry["end_session"] is not None and _session(entry["end_session"], f"{fund}'s end session") < first:
            raise C.CaptureRefused(f"{fund}'s end session precedes its first")
        if not isinstance(entry["citations"], list) or not entry["citations"]:
            raise C.CaptureRefused(f"{fund} cites at least one issuer or exchange publication")
        for citation in entry["citations"]:
            _check_citation(citation, fund)
        names.append(fund)
    if names != sorted(set(names)):
        raise C.CaptureRefused("the ETF roster lists its funds sorted, each once")
    return sealed


@D.pinned
def build_roster(roster_id: str, funds: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    roster = C._sealed(
        {
            "funds": sorted((copy.deepcopy(dict(entry)) for entry in funds), key=lambda entry: str(entry.get("fund"))),
            "roster_id": roster_id,
            "schema_version": ROSTER_VERSION,
        }
    )
    return validate_roster(roster)


def _lives(roster: Mapping[str, Any]) -> dict[str, tuple[date, date | None]]:
    return {
        entry["fund"]: (
            date.fromisoformat(entry["first_session"]),
            None if entry["end_session"] is None else date.fromisoformat(entry["end_session"]),
        )
        for entry in roster["funds"]
    }


def _active(life: tuple[date, date | None], session: date) -> bool:
    first, end = life
    return first <= session and (end is None or session <= end)


@D.pinned
def check_plan_roster(plan: Mapping[str, Any], roster: Mapping[str, Any]) -> None:
    """The plan's ETF identities name exactly the roster's funds (Q7)."""

    planned = {identity["fund"] for identity in C.plan_identities(plan, C.FAMILY_ETF)}
    listed = {entry["fund"] for entry in roster["funds"]}
    if planned != listed:
        raise C.CaptureRefused(
            f"the plan's ETF funds {sorted(planned)} are not the roster's {sorted(listed)}"
        )
    for entry in plan["entries"]:
        if entry["family"] == C.FAMILY_ETF and entry["schedule"]["kind"] != C.SCHEDULE_PUBLICATION_DAY:
            raise C.CaptureRefused("an ETF entry observes on US publication days")


# ---------------------------------------------------------------------------
# The native record
# ---------------------------------------------------------------------------


def _midnight(day: date) -> datetime:
    return datetime(day.year, day.month, day.day, tzinfo=UTC)


@D.pinned
def build_flow_record(flow: Any) -> dict[str, Any]:
    """The sealed native record of one raw ``etf_flows`` row, from the owner's ``EtfFlow``."""

    if type(flow) is not EtfFlow:
        raise C.CaptureRefused("an ETF flow row is the owner's EtfFlow")
    try:
        record = dict(flow.as_record())  # the owner's own UTC rule
    except (TypeError, ValueError, AttributeError) as exc:
        raise C.CaptureRefused(f"the owner refuses the ETF flow row: {exc}") from exc
    for name in ("available_at", "ingested_at"):
        record[name] = record[name].astimezone(UTC)
    S.check_columns(_raw.etf_flows, record)  # the columns and the table's own CHECK constraints
    for name in C.IDENTITY_FIELDS[C.FAMILY_ETF]:
        if not record[name]:
            raise C.CaptureRefused(f"the ETF identity field {name} is empty")
    return C._sealed(
        {**record, "observation_time": _midnight(record["observation_date"]), "schema_version": C.ETF_FLOW_SCHEMA_VERSION}
    )


@D.pinned
def replay_flow(record_sha256: str, resolver: Any) -> tuple[EtfFlow, dict[str, Any]]:
    persisted = resolver.resolve(record_sha256, schema_version=C.ETF_FLOW_SCHEMA_VERSION)
    try:
        flow = EtfFlow(**{name: persisted[name] for name in EtfFlow.__dataclass_fields__})
    except (KeyError, TypeError) as exc:
        raise C.CaptureRefused(f"an ETF flow record is not the owner's row: {exc}") from exc
    derived = build_flow_record(flow)
    if derived != persisted:
        raise C.CaptureRefused("an ETF flow record differs from its owner row")
    return flow, derived


def _raw_key(flow: EtfFlow) -> tuple[Any, ...]:
    record = flow.as_record()
    return tuple(record[name] for name in _raw.ETF_FLOWS_PRIMARY_KEY)


# ---------------------------------------------------------------------------
# The window adapter (R2-2, Q10)
# ---------------------------------------------------------------------------


@D.pinned
def roster_window(
    flows: Sequence[EtfFlow],
    *,
    as_of: datetime,
    endpoint: date,
    sessions: Sequence[date],
    roster: Mapping[str, Any],
) -> tuple[EtfFlowFeatureResult, tuple[EtfFlow, ...]]:
    """One window over the roster's per-window cohort; the result and the rows it read."""

    window_days = len(sessions)
    if window_days not in _WINDOWS or tuple(sessions) != tuple(sorted(set(sessions))) or sessions[-1] != endpoint:
        raise C.CaptureRefused("an ETF window is the 5 or 20 sessions ending at its endpoint")
    feature_id, normalized_feature_id = _WINDOWS[window_days]
    lives = _lives(roster)
    cohort = tuple(sorted(fund for fund, life in lives.items() if any(_active(life, day) for day in sessions)))
    available = (
        _flow._latest_available_flows_by_fund_date(flows, as_of=as_of, funds=cohort, end_date=endpoint) if cohort else {}
    )
    active = [(fund, day) for fund in cohort for day in sessions if _active(lives[fund], day)]
    window_rows = tuple(available[pair] for pair in active if pair in available)
    missing = [pair for pair in active if pair not in available]
    reason_codes = []
    if missing or not cohort:
        reason_codes.append(REASON_INPUT_MISSING)
    flow_sum_usd = sum((row.flow_usd for row in window_rows), Decimal("0")) if not missing and cohort else None
    # Q10: each fund's AUM at the earlier of the endpoint and its end session
    bounds = {fund: endpoint if lives[fund][1] is None else min(endpoint, lives[fund][1]) for fund in cohort}
    by_fund: dict[str, Decimal] = {}
    for fund in cohort:
        by_fund.update(_flow._latest_aum_by_fund(available.values(), funds=(fund,), observation_date=bounds[fund]))
    # the owner sums its AUM in the order it first meets each fund among the available rows
    order: list[str] = []
    for row in available.values():
        if row.fund in by_fund and row.fund not in order and row.observation_date <= bounds[row.fund] and row.aum_usd is not None:
            order.append(row.fund)
    latest_aum = {fund: by_fund[fund] for fund in order}
    missing_aum = bool(cohort) and set(latest_aum) != set(cohort)
    total_aum_usd = sum(latest_aum.values(), Decimal("0")) if latest_aum and not missing_aum else None
    if total_aum_usd == 0:
        total_aum_usd = None
    if total_aum_usd is None:
        reason_codes.append(REASON_AUM_MISSING)
    normalized = flow_sum_usd / total_aum_usd if flow_sum_usd is not None and total_aum_usd is not None else None
    aum_rows = []
    for fund in order:
        candidates = [
            row for row in available.values()
            if row.fund == fund and row.observation_date <= bounds[fund] and row.aum_usd is not None
        ]
        chosen = max(candidates, key=lambda row: (row.observation_date, *_flow._flow_revision_sort_key(row)))
        if chosen.aum_usd != latest_aum[fund]:
            raise C.CaptureRefused("the AUM row does not reproduce the owner's AUM")
        aum_rows.append(chosen)
    result = EtfFlowFeatureResult(
        feature_id=feature_id,
        normalized_feature_id=normalized_feature_id,
        window_days=window_days,
        observation_date=endpoint,
        included_observation_dates=tuple(sessions),
        funds=cohort,
        flow_sum_usd=flow_sum_usd,
        total_aum_usd=total_aum_usd,
        normalized_flow=normalized,
        source_record_count=len(window_rows),
        complete=not reason_codes,
        reason_codes=tuple(reason_codes),
    )
    return result, (*window_rows, *aum_rows)


@D.pinned
def result_from_record(record: Any) -> EtfFlowFeatureResult | None:
    """The owner's result rebuilt from its own ``as_record``, exactly."""

    if record is None:
        return None
    try:
        result = EtfFlowFeatureResult(
            feature_id=record["feature_id"],
            normalized_feature_id=record["normalized_feature_id"],
            window_days=record["window_days"],
            observation_date=date.fromisoformat(record["observation_date"]),
            included_observation_dates=tuple(date.fromisoformat(day) for day in record["included_observation_dates"]),
            funds=tuple(record["funds"]),
            flow_sum_usd=None if record["flow_sum_usd"] is None else Decimal(record["flow_sum_usd"]),
            total_aum_usd=None if record["total_aum_usd"] is None else Decimal(record["total_aum_usd"]),
            normalized_flow=None if record["normalized_flow"] is None else Decimal(record["normalized_flow"]),
            source_record_count=record["source_record_count"],
            complete=record["complete"],
            reason_codes=tuple(record["reason_codes"]),
        )
    except (KeyError, TypeError, ValueError, ArithmeticError) as exc:
        raise C.CaptureRefused(f"an ETF window record is not the owner's result: {exc}") from exc
    if result.as_record() != record:
        raise C.CaptureRefused("an ETF window record does not rebuild the owner's result exactly")
    return result


# ---------------------------------------------------------------------------
# The ETF family adapter
# ---------------------------------------------------------------------------


def _examined_through(decision: datetime) -> datetime:
    """The last date a decision's ETF census examines: the day before its own date, the
    consulted range's end; a later date is not yet a completed session."""

    return _midnight(decision.date() - _DAY)


def _walk(
    plan: Mapping[str, Any], receipt: Mapping[str, Any], chain: Any, roster: Any, calendar: Any, decision: datetime
) -> tuple[dict[str, Any], dict[str, Any]]:
    """The census's own walk, from the closure calendar and the decision's own receipt
    (S4R1-2), once the chain's epoch is the calendar's from its genesis (S4R3-1). A
    refusal is the calendar's own, raised typed (S4R3-2)."""

    roster = validate_roster(roster)
    check_plan_roster(plan, roster)
    if not isinstance(calendar, K.ClosureCalendar):
        raise C.CaptureRefused("ETF windows walk the closure calendar")
    calendar.check_chain(chain)
    return calendar.walk(receipt, decision), roster


def _scope_times(
    decision_time: datetime,
    *,
    plan: Mapping[str, Any],
    receipt: Mapping[str, Any],
    chain: Any,
    epoch_genesis: datetime,
    declared_times_list: Sequence[datetime],
    declared_slots: Sequence[tuple[str, datetime]],
    roster: Any = None,
    calendar: Any = None,
) -> C.IdentityScope:
    through = _examined_through(decision_time)
    if not C.plan_identities(plan, C.FAMILY_ETF):
        return C.IdentityScope(times={}, examined_through=through)  # an audit: nothing expected (S4R1-6)
    try:
        walk, roster = _walk(plan, receipt, chain, roster, calendar, decision_time)
    except K.CalendarRefused:
        # S4R2-5: the calendar itself refused; nothing is expected or examined, and every ETF
        # attempt, an unlisted fund's included, is audited out of scope (Q52)
        return C.IdentityScope(times={}, examined_through=_midnight(K.first_publication_date(epoch_genesis) - _DAY))
    lives = _lives(roster)
    sessions = K.walk_sessions(walk, _TWENTY)
    return C.IdentityScope(
        times={
            C.identity_sha256(C.FAMILY_ETF, identity): tuple(
                _midnight(day)
                for day in sessions
                if _active(lives[identity["fund"]], day) and C.publication_date_in_epoch(_midnight(day), epoch_genesis)
            )
            for identity in C.plan_identities(plan, C.FAMILY_ETF)
        },
        examined_through=through,
        # Q53: a fund's record on a date the table cannot settle is outside the scope, whatever
        # key it claims: audited, never judged, never a source of flow or AUM (S4R4-1)
        unsettled={
            C.identity_sha256(C.FAMILY_ETF, identity): K.history_unsettled(walk)
            for identity in C.plan_identities(plan, C.FAMILY_ETF)
        },
    )


def _verify(native_sha256: str, resolver: Any) -> C.VerifiedObservation:
    _, record = replay_flow(native_sha256, resolver)
    return C.VerifiedObservation(
        native=record,
        identity={name: record[name] for name in C.IDENTITY_FIELDS[C.FAMILY_ETF]},
        observation_time=record["observation_time"],
        available_at=record["available_at"],
        usable=True,
        unusable_reason=None,
    )


def _eligible(native: Mapping[str, Any], decision: datetime) -> bool:
    """The owner's record choice: available at or before the decision."""

    return native.get("available_at") <= decision


def _run_scope(
    natives: Sequence[Mapping[str, Any]],
    *,
    decision_time: datetime,
    resolver: Any,
    plan: Mapping[str, Any],
    receipt: Mapping[str, Any],
    chain: Any,
    scope: C.IdentityScope,
    roster: Any = None,
    calendar: Any = None,
) -> C.ScopeResult:
    if not C.plan_identities(plan, C.FAMILY_ETF):
        if natives:
            raise C.CaptureRefused("an ETF record reached a scope that expects none")
        return C.ScopeResult(C.SCOPE_SELECTED, None, (), (), ())
    try:
        walk, roster = _walk(plan, receipt, chain, roster, calendar, decision_time)
    except K.CalendarRefused as exc:
        if natives:
            raise C.CaptureRefused("an ETF record reached a scope the calendar refused") from exc
        return C.ScopeResult(C.SCOPE_MISSING_INPUT, f"{exc.reason}: the closure table cannot answer this decision's walk", (), (), ())
    lives = _lives(roster)
    planned = {C.identity_sha256(C.FAMILY_ETF, identity) for identity in C.plan_identities(plan, C.FAMILY_ETF)}
    sessions = K.walk_sessions(walk, _TWENTY)
    epoch_sessions = {*K.history_sessions(walk), *sessions}  # an unsettled date never reaches here (Q53)
    history_from = date.fromisoformat(walk["history_from"])
    last = date.fromisoformat(walk["consulted_end"])
    endpoint = date.fromisoformat(walk["endpoint"])
    distinct = {native[C.DIGEST_FIELD]: native for native in natives}  # one record named twice is one row
    by_key: dict[tuple[Any, ...], tuple[EtfFlow, dict[str, Any]]] = {}
    off_schedule: list[str] = []
    outside: list[str] = []
    for sha in sorted(distinct):
        flow, record = replay_flow(sha, resolver)
        if C.identity_sha256(C.FAMILY_ETF, {name: record[name] for name in C.IDENTITY_FIELDS[C.FAMILY_ETF]}) not in planned:
            raise C.CaptureRefused("an ETF flow of an identity the plan does not name reached its selector")
        day = flow.observation_date
        if history_from <= day <= last and day not in epoch_sessions:
            off_schedule.append(sha)  # off the epoch's sessions, before or inside the window (S4R1-3)
        if not _active(lives[flow.fund], day):
            outside.append(sha)  # a launch or a closure needs a new roster version before use (Q7, S4R1-5)
        key = _raw_key(flow)
        if key in by_key:
            raise C.CaptureRefused(f"{S.CAUSE_KEY_COLLISION}: two ETF flow rows share one raw primary key")
        by_key[key] = (flow, record)
    if off_schedule:
        raise C.CaptureRefused(f"{S.CAUSE_OFF_SCHEDULE}: " + ", ".join(off_schedule))
    if outside:
        raise C.CaptureRefused(f"{CAUSE_OUTSIDE_LIFE}: " + ", ".join(outside))
    flows = [flow for flow, _ in sorted(by_key.values(), key=lambda pair: pair[1][C.DIGEST_FIELD])]
    results = []
    read: dict[str, dict[str, Any]] = {}
    for count in (_FIVE, _TWENTY):
        result, rows = roster_window(
            flows, as_of=decision_time, endpoint=endpoint, sessions=K.walk_sessions(walk, count), roster=roster
        )
        results.append(result)
        for row in rows:
            record = by_key[_raw_key(row)][1]
            read[record[C.DIGEST_FIELD]] = record
    chosen = [read[sha] for sha in sorted(read)]
    return C.ScopeResult(
        C.SCOPE_SELECTED,
        None,
        tuple(
            (
                C.identity_sha256(C.FAMILY_ETF, {name: record[name] for name in C.IDENTITY_FIELDS[C.FAMILY_ETF]}),
                record["observation_time"],
                record["available_at"],
            )
            for record in chosen
        ),
        tuple(results),
        tuple(record[C.DIGEST_FIELD] for record in chosen),
    )


ETF_ADAPTER = C.FamilyAdapter(C.FAMILY_ETF, _scope_times, _verify, _run_scope, (), _eligible, C._floor_day, per_identity=True)
COMPANION_ADAPTERS = {C.FAMILY_ETF: ETF_ADAPTER}  # the census takes no other (S4R2-2)


# ---------------------------------------------------------------------------
# Each daily decision's windows, fixed at that decision (Q49)
# ---------------------------------------------------------------------------


def _daily(decision_time: datetime) -> datetime:
    decision = C._require_decision_instant(decision_time)
    if (decision.hour, decision.minute) != (0, 5):
        raise C.CaptureRefused("ETF windows belong to a daily decision instant")
    return decision


@D.pinned
def origin(session: date) -> datetime:
    """A publication day's origin: the first decision whose endpoint it is, five minutes
    after its UTC date closes."""

    return _v1.decision_time_for(_midnight(session), _v1.STRATEGY_DAILY_CADENCE)


@D.pinned
def derive_etf_decision(
    *,
    decision_time: datetime,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
    roster: Mapping[str, Any],
    calendar: K.ClosureCalendar,
) -> dict[str, Any]:
    """One daily decision's 5- and 20-session windows, under its own receipt, sealed.

    The walk binds the closure-table version the decision's own receipt selects. A
    walk the table cannot answer, past its admissible coverage or across a venue
    disagreement, makes a refused record with its reason, never an inferred window.
    """

    decision = _daily(decision_time)
    roster = validate_roster(roster)
    plan = C.validate_capture_plan(copy.deepcopy(dict(plan)))
    check_plan_roster(plan, roster)
    if not isinstance(calendar, K.ClosureCalendar):
        raise C.CaptureRefused("ETF windows walk the closure calendar")
    calendar.check_chain(chain)  # the chain's epoch is the calendar's, open from its genesis (Q51, S4R2-1)
    receipt = chain.receipt_at(decision)
    record: dict[str, Any] = {
        "census_sha256": None,
        "decision_time": C._iso(decision),
        "five_day": None,
        "outcome": OUTCOME_DERIVED,
        "reason": None,
        "receipt_sequence": receipt["sequence"],
        "receipt_sha256": receipt[C.DIGEST_FIELD],
        "roster_sha256": roster[C.DIGEST_FIELD],
        "schema_version": DECISION_VERSION,
        "scope_outcome": None,
        "scope_reason": None,
        "twenty_day": None,
        "walk": None,
    }
    def census() -> C.CensusResult:
        return C.run_census(
            family=C.FAMILY_ETF, plan=plan, chain=chain, cutoff=decision, attempts=attempts, resolver=resolver,
            scope_arguments={"calendar": calendar, "roster": roster}, adapter=ETF_ADAPTER,
        )

    try:
        walk = calendar.walk(receipt, decision)
    except K.CalendarRefused as exc:
        # S4R2-5: the refused record carries the census's own audit of every ETF attempt (Q52)
        audit = census()
        return C._sealed(
            {
                **record,
                "census_sha256": audit.as_record()[C.DIGEST_FIELD],
                "outcome": OUTCOME_REFUSED,
                "reason": exc.reason,
                "scope_outcome": audit.scope.outcome,
                "scope_reason": audit.scope.reason,
            }
        )
    census = census()
    five = twenty = None
    if not census.scope.refused:
        five, twenty = census.scope.outputs
    return C._sealed(
        {
            **record,
            "census_sha256": census.as_record()[C.DIGEST_FIELD],
            "five_day": None if five is None else five.as_record(),
            "scope_outcome": census.scope.outcome,
            "scope_reason": census.scope.reason,
            "twenty_day": None if twenty is None else twenty.as_record(),
            "walk": walk,
        }
    )


@D.pinned
def check_decision_record(record: Any) -> tuple[dict[str, Any], datetime]:
    sealed = C._check_sealed(copy.deepcopy(record), DECISION_VERSION, "ETF decision record")
    try:
        decision = _daily(C._parse(sealed["decision_time"]))
    except (KeyError, TypeError, ValueError) as exc:
        raise C.CaptureRefused("an ETF decision record does not name its decision") from exc
    if sealed.get("outcome") not in (OUTCOME_DERIVED, OUTCOME_REFUSED):
        raise C.CaptureRefused("an ETF decision record is derived or refused")
    if sealed["outcome"] == OUTCOME_DERIVED:
        K.check_walk(sealed.get("walk"), decision)
    return sealed, decision


def _check_receipt(sealed: Mapping[str, Any], decision: datetime, chain: C.VerifiedReceiptChain) -> None:
    receipt = chain.receipt_at(decision)
    if (sealed.get("receipt_sha256"), sealed.get("receipt_sequence")) != (receipt[C.DIGEST_FIELD], receipt["sequence"]):
        raise C.CaptureRefused("an ETF decision record is not bound to the authorized receipt at its decision")


@D.pinned
def verify_etf_decision(
    record: Mapping[str, Any],
    *,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
    roster: Mapping[str, Any],
    calendar: K.ClosureCalendar,
) -> dict[str, Any]:
    """Re-derive at the record's own decision; any difference refuses."""

    sealed, decision = check_decision_record(record)
    _check_receipt(sealed, decision, chain)
    derived = derive_etf_decision(
        decision_time=decision, plan=plan, chain=chain, attempts=attempts, resolver=resolver, roster=roster, calendar=calendar
    )
    if derived != sealed:
        raise C.CaptureRefused("an ETF decision record does not reproduce at its decision")
    return derived


_MINT = object()  # held by fix_etf_decisions alone (S2-1)


@dataclass(frozen=True)
class FixedEtfDecisions:
    """Daily decisions' windows, each verified once at its own decision (Q49).

    Built only by ``fix_etf_decisions``; held as canonical JSON, so a later decision
    reads them and never re-derives them.
    """

    roster_sha256: str
    _records_json: tuple[str, ...]
    _mint: InitVar[object] = None

    @D.pinned
    def __post_init__(self, _mint: object) -> None:
        if _mint is not _MINT:
            raise C.CaptureRefused("fixed ETF decisions come only from fix_etf_decisions")

    @property
    def records(self) -> tuple[dict[str, Any], ...]:
        return tuple(json.loads(text) for text in self._records_json)


@D.pinned
def fix_etf_decisions(
    records: Sequence[Mapping[str, Any]],
    *,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
    roster: Mapping[str, Any],
    calendar: K.ClosureCalendar,
) -> FixedEtfDecisions:
    """Verify each record at its own decision, once; one decision offered twice refuses."""

    roster = validate_roster(roster)
    by_decision: dict[datetime, dict[str, Any]] = {}
    for record in records:
        verified = verify_etf_decision(
            record, plan=plan, chain=chain, attempts=attempts, resolver=resolver, roster=roster, calendar=calendar
        )
        decision = C._parse(verified["decision_time"])
        if decision in by_decision:
            raise C.CaptureRefused(f"the ETF decision {C._iso(decision)} is offered twice")
        by_decision[decision] = verified
    return FixedEtfDecisions(
        roster[C.DIGEST_FIELD],
        tuple(json.dumps(by_decision[decision], sort_keys=True) for decision in sorted(by_decision)),
        _mint=_MINT,
    )


def _first_daily(genesis: datetime) -> datetime:
    first = genesis.replace(hour=0, minute=5, second=0, microsecond=0)
    return first if first >= genesis else first + _DAY


@D.pinned
def read_publication_days(
    *,
    decision_time: datetime,
    fixed: FixedEtfDecisions,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
    roster: Mapping[str, Any],
    calendar: K.ClosureCalendar,
) -> tuple[dict[str, Any], tuple[tuple[date, EtfFlowFeatureResult | None, EtfFlowFeatureResult | None], ...]]:
    """A decision's own windows, derived here and never supplied (S4R2-6), and the
    publication days it reads. Every fixed record before the decision must re-derive from
    this same evidence, as Q49 requires (S4R3-5)."""

    if not isinstance(fixed, FixedEtfDecisions):  # typed, before anything reads it (S4R4-4)
        raise C.CaptureRefused("fixed ETF decisions come only from fix_etf_decisions")
    evidence = {"plan": plan, "chain": chain, "attempts": attempts, "resolver": resolver, "roster": roster, "calendar": calendar}
    current = derive_etf_decision(decision_time=decision_time, **evidence)
    for record in fixed.records:
        if check_decision_record(record)[1] < current_decision(current):
            verify_etf_decision(record, **evidence)
    return current, _publication_days(decision_time=decision_time, current=current, fixed=fixed, chain=chain)


@D.pinned
def current_decision(record: Mapping[str, Any]) -> datetime:
    return check_decision_record(record)[1]


def _publication_days(
    *,
    decision_time: datetime,
    current: Mapping[str, Any],
    fixed: FixedEtfDecisions,
    chain: C.VerifiedReceiptChain,
) -> tuple[tuple[date, EtfFlowFeatureResult | None, EtfFlowFeatureResult | None], ...]:
    """The publication days a decision reads, newest first: its own fresh windows, then
    each earlier day's windows as fixed at that day's origin (Q49). ``current`` is the
    decision's own derivation; ``read_publication_days`` is the reader.

    - Every daily decision from the genesis's first through the day before must have a
      fixed record (Q33), each bound to the receipt the chain holds at its decision.
    - The days are the current walk's own sessions of the epoch, its first publication
      date through the endpoint, so the history runs to the epoch's start across any
      refusal, however long (S4R1-4); an unsettled date is not a day (S4R2-3).
    - A day whose origin record refused contributes no windows; it is never inferred.
    """

    decision = _daily(decision_time)
    if not isinstance(fixed, FixedEtfDecisions):
        raise C.CaptureRefused("fixed ETF decisions come only from fix_etf_decisions")
    now, now_decision = check_decision_record(current)
    if now_decision != decision:
        raise C.CaptureRefused("the current ETF windows belong to another decision")
    _check_receipt(now, decision, chain)
    if now["roster_sha256"] != fixed.roster_sha256:
        raise C.CaptureRefused("the fixed ETF decisions follow another roster")
    visible: dict[datetime, dict[str, Any]] = {}
    for record in fixed.records:
        sealed, at = check_decision_record(record)
        if at >= decision:
            continue  # the decision's own windows are fresh; later ones are never visible
        _check_receipt(sealed, at, chain)
        visible[at] = sealed
    instant = _first_daily(chain.genesis_cutoff)
    while instant < decision:
        if instant not in visible:
            raise C.CaptureRefused(f"the fixed ETF history omits the decision {C._iso(instant)}")
        instant += _DAY
    if now["outcome"] == OUTCOME_REFUSED:
        return ()
    endpoint = date.fromisoformat(now["walk"]["endpoint"])
    days = [(endpoint, result_from_record(now["five_day"]), result_from_record(now["twenty_day"]))]
    for session in reversed(K.history_sessions(now["walk"])):
        if session >= endpoint:
            continue
        at = origin(session)
        if at < chain.genesis_cutoff:  # pragma: no cover - the walk's history starts at the epoch
            raise C.CaptureRefused("the walk's history reaches before the epoch")
        record = visible[at]
        if record["outcome"] == OUTCOME_REFUSED:
            days.append((session, None, None))
            continue
        if record["walk"]["endpoint"] != session.isoformat():
            raise C.CaptureRefused(f"the decision at {session.isoformat()}'s origin names another endpoint")
        days.append((session, result_from_record(record["five_day"]), result_from_record(record["twenty_day"])))
    return tuple(days)


_INPUTS_MINT = object()


@dataclass(frozen=True)
class EtfInputs:
    """The roster and the fixed decisions a chain source reads, checked together."""

    _roster_json: str
    fixed: FixedEtfDecisions
    _mint: InitVar[object] = None

    @D.pinned
    def __post_init__(self, _mint: object) -> None:
        if _mint is not _INPUTS_MINT:
            raise C.CaptureRefused("ETF inputs come only from etf_inputs")

    @property
    def roster(self) -> dict[str, Any]:
        return json.loads(self._roster_json)


@D.pinned
def etf_inputs(*, roster: Mapping[str, Any], fixed: FixedEtfDecisions) -> EtfInputs:
    roster = validate_roster(roster)
    if not isinstance(fixed, FixedEtfDecisions) or fixed.roster_sha256 != roster[C.DIGEST_FIELD]:
        raise C.CaptureRefused("the fixed ETF decisions follow this roster")
    return EtfInputs(json.dumps(roster, sort_keys=True), fixed, _mint=_INPUTS_MINT)


@D.pinned
def audit_etf(
    *,
    decision_time: datetime,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
) -> C.CensusResult:
    """The ETF census of a plan without ETF entries: nothing expected, every attempt
    labelled with the family or claiming its keys audited (S4R1-6)."""

    if C.plan_identities(plan, C.FAMILY_ETF):
        raise C.CaptureRefused("a plan with ETF entries derives its windows, not an audit")
    return C.run_census(
        family=C.FAMILY_ETF, plan=plan, chain=chain, cutoff=_daily(decision_time), attempts=attempts,
        resolver=resolver, scope_arguments={}, adapter=ETF_ADAPTER,
    )


@D.pinned
def etf_contract() -> dict[str, Any]:
    return C._sealed(
        {
            "aum_rule": "each cohort fund's latest non-null AUM at or before the earlier of the endpoint and its end "
            "session (_latest_aum_by_fund), summed in the owner's own order",
            "citation_fields": list(CITATION_FIELDS),
            "cohort_rule": "each window takes every roster fund active in at least one of its sessions (Q10)",
            "decision_schema_version": DECISION_VERSION,
            "fixed_rule": "each daily decision's windows are derived once under its own receipt; an earlier day "
            "contributes the record of its origin, the first decision whose endpoint it is (Q49)",
            "native_schema_version": C.ETF_FLOW_SCHEMA_VERSION,
            "outcomes": [OUTCOME_DERIVED, OUTCOME_REFUSED],
            "record_choice": "btc_predictor.features.flow._latest_available_flows_by_fund_date",
            "refusal_causes": [CAUSE_OUTSIDE_LIFE, S.CAUSE_KEY_COLLISION, S.CAUSE_OFF_SCHEDULE],
            "unplanned_rule": "a fund the roster does not list is audited out of scope and unused until a new "
            "roster version lists it (Q7, Q52)",
            "roster_fund_fields": list(FUND_FIELDS),
            "roster_schema_version": ROSTER_VERSION,
            "schema_version": ETF_CONTRACT_VERSION,
            "window_sessions": sorted(_WINDOWS),
        }
    )
