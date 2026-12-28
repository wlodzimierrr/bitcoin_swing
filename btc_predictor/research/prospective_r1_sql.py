"""POSTP1-001V2R1 stage 4a: the SQL key projection.

Design references: RR2 (each family's certified selector is run, not described),
R2-6, R3-6 and R4-6 (the key projection), RR1 and Q6 (a missing expected observation
is recorded, never imputed), census step 3 (the certified queries).

The families are funding, open interest, futures basis and perp volume, through
``latest_derivatives_available_at``, and the generic series, through
``latest_generic_series_available_at``.

- **The native record** is one raw point-in-time row, exactly as the certified raw
  table holds it, sealed. It is built from the owner's own row type and replays
  only by rebuilding from it. Each value must be one the certified column holds
  exactly: a string within its length, a Decimal within its precision and scale,
  a UTC instant, and the row must satisfy the table's own CHECK constraints
  (S4R1-9). A futures expiry, part of the basis identity, is held as UTC text so
  the plan can name it.
- **The scope** is per identity, from each plan entry's own schedule: every
  scheduled observation from the epoch's first through the decision (the
  certified query's ``observation_time <= decision``), and for a futures contract
  through its expiry. Every record of a planned identity observed at or before the
  decision is examined, and one off its schedule refuses the scope wherever it falls
  (S4R1-5); two records under one raw primary key refuse it, as the raw table would.
  A record of an identity the plan does not name is audited out of scope, as in
  stages 1-3 (Q52).
- **The query.** The certified ``Select`` builders run unchanged on in-memory
  SQLite. The certified ``raw`` schema is attached as an in-memory database named
  ``raw``, and its table is created from the certified ``Table`` object and filled
  with every admitted row, so the table's own constraints apply. SQLite stores
  each UTC instant as fixed-width microsecond text, whose order is chronological,
  and compares revision texts by code point (``BINARY``), the order R3-6 freezes.
  No numeric column takes part in selection.
- **Reading results:** only each result's primary-key columns are read. Their
  datetimes come back naive and are rebuilt as UTC (R4-6). Every value is then
  taken from the admitted original under that key, never from SQLite.
- **The order** of the selected rows, which the query leaves unordered, is
  ascending primary key in the raw table's own key order, a scoped R1
  clarification: only a sum's rounding beyond the Decimal context can depend on it.
"""

from __future__ import annotations

import copy
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, fields
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import Date, DateTime, Numeric, Select, String, Table, create_engine, event, insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import StaticPool

from btc_predictor.data import derivatives as _derivatives
from btc_predictor.data import generic_series as _generic
from btc_predictor.db import raw as _raw
from btc_predictor.research import prospective_r1_calendar as K
from btc_predictor.research import prospective_r1_capture as C
from btc_predictor.research import prospective_r1_drift as D

SQL_PROJECTION_VERSION = "PROSPECTIVE_R1_SQL_KEY_PROJECTION_V1"

CAUSE_OFF_SCHEDULE = "CAPTURE_OFF_SCHEDULE_OBSERVATION"
CAUSE_KEY_COLLISION = "RAW_PRIMARY_KEY_COLLISION"
CAUSE_TABLE_CONSTRAINT = "RAW_TABLE_CONSTRAINT"

_UNIX = datetime(1970, 1, 1, tzinfo=UTC)
_SECOND = timedelta(seconds=1)
_PERP_PERIODS = {"1h": 3600, "1d": 86400}


@dataclass(frozen=True)
class SqlFamily:
    family: str
    schema_version: str
    table: Table
    primary_key: tuple[str, ...]
    row_type: type
    select: Callable[[datetime], Select]
    text_times: tuple[str, ...]  # identity datetimes held as UTC text: the futures expiry
    schedule_kinds: tuple[str, ...]


def _derivatives_select(feed: str) -> Callable[[datetime], Select]:
    return lambda decision: _derivatives.latest_derivatives_available_at(decision)[feed]


FAMILIES: dict[str, SqlFamily] = {
    C.FAMILY_FUNDING: SqlFamily(
        C.FAMILY_FUNDING, C.FUNDING_RATE_SCHEMA_VERSION, _raw.funding_rates, _raw.FUNDING_RATES_PRIMARY_KEY,
        _derivatives.FundingRate, _derivatives_select("funding_rates"), (), (C.SCHEDULE_INTERVAL,),
    ),
    C.FAMILY_OPEN_INTEREST: SqlFamily(
        C.FAMILY_OPEN_INTEREST, C.OPEN_INTEREST_SCHEMA_VERSION, _raw.open_interest, _raw.OPEN_INTEREST_PRIMARY_KEY,
        _derivatives.OpenInterest, _derivatives_select("open_interest"), (), (C.SCHEDULE_INTERVAL,),
    ),
    C.FAMILY_BASIS: SqlFamily(
        C.FAMILY_BASIS, C.FUTURES_BASIS_SCHEMA_VERSION, _raw.futures_basis, _raw.FUTURES_BASIS_PRIMARY_KEY,
        _derivatives.FuturesBasis, _derivatives_select("futures_basis"), ("expiry",), (C.SCHEDULE_INTERVAL,),
    ),
    C.FAMILY_PERP_VOLUME: SqlFamily(
        C.FAMILY_PERP_VOLUME, C.PERP_VOLUME_SCHEMA_VERSION, _raw.perp_volume, _raw.PERP_VOLUME_PRIMARY_KEY,
        _derivatives.PerpVolume, _derivatives_select("perp_volume"), (), (C.SCHEDULE_INTERVAL,),
    ),
    C.FAMILY_GENERIC: SqlFamily(
        C.FAMILY_GENERIC, C.GENERIC_SERIES_SCHEMA_VERSION, _raw.generic_series, _raw.GENERIC_SERIES_PRIMARY_KEY,
        _generic.GenericSeriesObservation, lambda decision: _generic.latest_generic_series_available_at(decision),
        (), (C.SCHEDULE_INTERVAL, C.SCHEDULE_PUBLICATION_DAY),
    ),
}


def _spec(family: str) -> SqlFamily:
    spec = FAMILIES.get(family)
    if spec is None:
        raise C.CaptureRefused(f"{family} is not a family of the SQL key projection")
    return spec


# ---------------------------------------------------------------------------
# The raw row as the certified table holds it
# ---------------------------------------------------------------------------


@D.pinned
def fits_numeric(value: Any, precision: int, scale: int) -> bool:
    """A finite Decimal the column ``numeric(precision, scale)`` holds without rounding."""

    if type(value) is not Decimal or not value.is_finite():
        return False
    if value.is_zero():
        return True
    _, digits, exponent = value.as_tuple()
    digits = list(digits)
    while exponent < 0 and len(digits) > 1 and digits[-1] == 0:  # trailing fractional zeros hold no place
        digits.pop()
        exponent += 1
    return exponent >= -scale and len(digits) + exponent <= precision - scale


# The certified raw tables' CHECK constraints, restated by name and text; a test holds
# them equal to the tables' own, so a changed constraint is never silently skipped (S4R1-9).
TABLE_CHECKS: dict[str, dict[str, tuple[str, Callable[[Mapping[str, Any]], bool]]]] = {
    "funding_rates": {
        "ck_funding_rates_funding_interval_hours_positive": (
            "funding_interval_hours > 0", lambda row: row["funding_interval_hours"] > 0,
        ),
    },
    "open_interest": {
        "ck_open_interest_open_interest_non_negative": ("open_interest >= 0", lambda row: row["open_interest"] >= 0),
    },
    "futures_basis": {},
    "perp_volume": {
        "ck_perp_volume_perp_volume_non_negative": ("volume >= 0", lambda row: row["volume"] >= 0),
        "ck_perp_volume_perp_volume_notional_usd_non_negative": (
            "notional_usd is null or notional_usd >= 0", lambda row: row["notional_usd"] is None or row["notional_usd"] >= 0,
        ),
    },
    "etf_flows": {
        "ck_etf_flows_etf_flows_aum_usd_non_negative": (
            "aum_usd is null or aum_usd >= 0", lambda row: row["aum_usd"] is None or row["aum_usd"] >= 0,
        ),
    },
    "generic_series": {
        "ck_generic_series_generic_series_type_valid": (
            "series_type in ('macro', 'liquidity', 'onchain', 'market_proxy')",
            lambda row: row["series_type"] in ("macro", "liquidity", "onchain", "market_proxy"),
        ),
    },
}


@D.pinned
def table_check_texts(table: Table) -> dict[str, str]:
    """The table's own CHECK constraints, by name and SQL text."""

    return {
        constraint.name: str(constraint.sqltext)
        for constraint in table.constraints
        if constraint.__class__.__name__ == "CheckConstraint"
    }


@D.pinned
def check_columns(table: Table, record: Mapping[str, Any], *, text_times: Sequence[str] = ()) -> None:
    """Every column of the certified table, each value one the column holds exactly, and
    the table's own CHECK constraints."""

    if set(record) != {column.name for column in table.columns}:
        raise C.CaptureRefused(f"a {table.name} row does not carry exactly the table's columns")
    for column in table.columns:
        value = record[column.name]
        if value is None:
            if not column.nullable:
                raise C.CaptureRefused(f"the {table.name} column {column.name} is not nullable")
            continue
        kind = column.type
        if column.name in text_times:
            if not isinstance(value, str) or C._iso(C._parse(value)) != value:
                raise C.CaptureRefused(f"the {table.name} column {column.name} is held as UTC text")
        elif isinstance(kind, DateTime):
            if type(value) is not datetime or value.tzinfo is not UTC:
                raise C.CaptureRefused(f"the {table.name} column {column.name} is a UTC datetime")
        elif isinstance(kind, Date):
            if type(value) is not date:
                raise C.CaptureRefused(f"the {table.name} column {column.name} is a date")
        elif isinstance(kind, Numeric):
            if not fits_numeric(value, kind.precision, kind.scale):
                raise C.CaptureRefused(
                    f"the {table.name} column {column.name} holds numeric({kind.precision}, {kind.scale}) exactly"
                )
        elif isinstance(kind, String):
            if type(value) is not str or (kind.length is not None and len(value) > kind.length):
                raise C.CaptureRefused(f"the {table.name} column {column.name} is a string of at most {kind.length}")
        else:  # pragma: no cover - every certified column is one of the kinds above
            raise C.CaptureRefused(f"the {table.name} column {column.name} has an unknown type")
    checks = TABLE_CHECKS.get(table.name)
    if checks is None or {name: text for name, (text, _) in checks.items()} != table_check_texts(table):
        raise C.CaptureRefused(f"the {table.name} table's CHECK constraints are not the restated ones")
    for name, (text, holds) in sorted(checks.items()):
        if not holds(record):
            raise C.CaptureRefused(f"the {table.name} row fails its CHECK constraint {name} ({text})")


@D.pinned
def build_row_record(family: str, row: Any) -> dict[str, Any]:
    """The sealed native record of one raw row, built from the owner's own row type."""

    spec = _spec(family)
    if type(row) is not spec.row_type:
        raise C.CaptureRefused(f"a {family} row is the owner's {spec.row_type.__name__}")
    try:
        record = dict(row.as_record())  # the owner's own UTC and availability rules
    except (TypeError, ValueError, AttributeError) as exc:
        raise C.CaptureRefused(f"the owner refuses the {family} row: {exc}") from exc
    for name in spec.text_times:
        record[name] = C._iso(record[name])
    for name, value in list(record.items()):
        if isinstance(value, datetime) and name not in spec.text_times:
            record[name] = value.astimezone(UTC)
    check_columns(spec.table, record, text_times=spec.text_times)
    for name in C.IDENTITY_FIELDS[family]:
        if not record[name]:
            raise C.CaptureRefused(f"the {family} identity field {name} is empty")
    return C._sealed({**record, "schema_version": spec.schema_version})


@D.pinned
def row_from_record(family: str, record: Mapping[str, Any]) -> Any:
    spec = _spec(family)
    values = {item.name: record[item.name] for item in fields(spec.row_type)}
    for name in spec.text_times:
        values[name] = C._parse(values[name])
    return spec.row_type(**values)


@D.pinned
def replay_row(family: str, record_sha256: str, resolver: Any) -> tuple[Any, dict[str, Any]]:
    """Resolve one native row and rebuild it from the owner's row type; any difference refuses."""

    spec = _spec(family)
    persisted = resolver.resolve(record_sha256, schema_version=spec.schema_version)
    try:
        row = row_from_record(family, persisted)
    except (KeyError, TypeError, ValueError) as exc:
        raise C.CaptureRefused(f"a {family} record is not the owner's row: {exc}") from exc
    derived = build_row_record(family, row)
    if derived != persisted:
        raise C.CaptureRefused(f"a {family} record differs from its owner row")
    return row, derived


@D.pinned
def primary_key(family: str, record: Mapping[str, Any]) -> tuple[Any, ...]:
    """A native record's raw primary key, its datetimes as UTC instants."""

    spec = _spec(family)
    return tuple(C._parse(record[name]) if name in spec.text_times else record[name] for name in spec.primary_key)


# ---------------------------------------------------------------------------
# Schedules (Q6, Q31): each plan entry's own
# ---------------------------------------------------------------------------


def _seconds(instant: datetime) -> tuple[int, bool]:
    offset = C._utc(instant, "instant") - _UNIX
    return offset // _SECOND, offset % _SECOND == timedelta(0)


@D.pinned
def interval_instants(schedule: Mapping[str, Any], *, after: datetime, through: datetime) -> tuple[datetime, ...]:
    """The schedule's instants in ``(after, through]``."""

    period, phase = schedule["period_seconds"], schedule["phase_seconds"]
    low, _ = _seconds(after)
    high, _ = _seconds(through)
    first = (low - phase) // period + 1
    last = (high - phase) // period
    return tuple(_UNIX + (phase + index * period) * _SECOND for index in range(first, last + 1))


@D.pinned
def on_interval(schedule: Mapping[str, Any], instant: datetime) -> bool:
    seconds, whole = _seconds(instant)
    return whole and (seconds - schedule["phase_seconds"]) % schedule["period_seconds"] == 0


def _midnight(day: date) -> datetime:
    return datetime(day.year, day.month, day.day, tzinfo=UTC)


@D.pinned
def check_plan(plan: Mapping[str, Any]) -> None:
    """Each SQL family's plan entries carry a schedule this projection keeps.

    Derivatives and perp volume observe on an INTERVAL; perp volume's interval is its
    own timeframe at phase 0; a futures expiry is UTC text; a generic series observes on
    an INTERVAL or on US publication days.
    """

    for family, spec in FAMILIES.items():
        for entry in plan["entries"]:
            if entry["family"] != family:
                continue
            schedule, identity = entry["schedule"], entry["identity"]
            if schedule["kind"] not in spec.schedule_kinds:
                raise C.CaptureRefused(f"a {family} entry observes on {schedule['kind']}, not {list(spec.schedule_kinds)}")
            if family == C.FAMILY_PERP_VOLUME and (
                _PERP_PERIODS.get(identity["timeframe"]) != schedule["period_seconds"] or schedule["phase_seconds"] != 0
            ):
                raise C.CaptureRefused("a perp-volume entry observes at its own timeframe, at phase 0")
            for name in spec.text_times:
                try:
                    if C._iso(C._parse(identity[name])) != identity[name]:
                        raise ValueError(identity[name])
                except (TypeError, ValueError) as exc:
                    raise C.CaptureRefused(f"a {family} entry's {name} is UTC text") from exc


def _entries(plan: Mapping[str, Any], family: str) -> list[dict[str, Any]]:
    return [entry for entry in plan["entries"] if entry["family"] == family]


def _publication_identities(plan: Mapping[str, Any], family: str) -> set[str]:
    return {
        C.identity_sha256(family, entry["identity"])
        for entry in _entries(plan, family)
        if entry["schedule"]["kind"] == C.SCHEDULE_PUBLICATION_DAY
    }


def _publication_days(
    family: str, plan: Mapping[str, Any], *, decision: datetime, chain: C.VerifiedReceiptChain, calendar: Any,
    receipt: Mapping[str, Any], declared_slots: Sequence[tuple[str, datetime]],
) -> tuple[frozenset[date], frozenset[date]] | None:
    """The epoch's sessions and unsettled dates through the decision's own date, for a family
    with publication-day entries, in one consultation under the decision's receipt; None
    when the family has none. The chain's epoch is checked from its genesis first (S4R3-1);
    a refusal is the calendar's own, raised typed (S4R3-2).

    The consultation starts on the epoch's first date whose midnight is in the epoch, or on
    the date holding the epoch's lower bound when a publication-day record of the epoch is
    declared on it (S4R5-1); an empty partial date adds no dependence on coverage (S4R6-1)."""

    publication = _publication_identities(plan, family)
    if not publication:
        return None
    if not isinstance(calendar, K.ClosureCalendar):
        raise C.CaptureRefused(f"a {family} entry on US publication days needs the closure calendar")
    calendar.check_chain(chain)  # Q51, S4R2-1, S4R3-1
    floor = chain.genesis_cutoff - C.RECEIPT_INTERVAL  # the instant rule's open lower bound (Q32)
    partial = any(
        sha in publication
        and slot.date() == floor.date()
        and C.instant_in_epoch(slot, chain.genesis_cutoff)
        and slot <= decision  # within the scope's examination bound, never a future record (Q52, S4R7-1)
        for sha, slot in declared_slots
    )
    first, last = floor.date() + (timedelta(0) if partial else timedelta(days=1)), decision.date()
    if first > last:
        return frozenset(), frozenset()
    _, sessions, unsettled = calendar.settled_sessions(calendar.head_of(receipt), first, last)
    return frozenset(sessions), frozenset(unsettled)


def _identity_times(
    family: str, entry: Mapping[str, Any], *, decision: datetime, genesis: datetime, days: tuple[frozenset[date], frozenset[date]] | None
) -> tuple[datetime, ...]:
    spec = _spec(family)
    schedule, identity = entry["schedule"], entry["identity"]
    floor = genesis - C.RECEIPT_INTERVAL  # the instant rule's open lower bound (Q32)
    through = decision
    for name in spec.text_times:
        through = min(through, C._parse(identity[name]))  # a futures contract is observed through its expiry
    if schedule["kind"] == C.SCHEDULE_INTERVAL:
        times = interval_instants(schedule, after=floor, through=through) if through > floor else ()
    else:
        times = tuple(_midnight(day) for day in sorted(days[0]) if _midnight(day) <= through)
    epoch_rule = C.EPOCH_GRIDS[family][1]
    return tuple(time for time in times if epoch_rule(time, genesis))


# ---------------------------------------------------------------------------
# The family adapters
# ---------------------------------------------------------------------------


def _scope_times(family: str) -> Callable[..., dict[str, tuple[datetime, ...]]]:
    def scope_times(
        decision_time: datetime,
        *,
        plan: Mapping[str, Any],
        receipt: Mapping[str, Any],
        chain: C.VerifiedReceiptChain,
        epoch_genesis: datetime,
        declared_times_list: Sequence[datetime],
        declared_slots: Sequence[tuple[str, datetime]],
        calendar: Any = None,
    ) -> C.IdentityScope:
        check_plan(plan)
        try:
            days = _publication_days(
                family, plan, decision=decision_time, chain=chain, calendar=calendar, receipt=receipt, declared_slots=declared_slots
            )
        except K.CalendarRefused as exc:
            # S4R2-5: the calendar itself refused; nothing is expected or examined, and every
            # attempt of the family, unplanned ones included, is audited out of scope (Q52)
            return C.IdentityScope(times={}, examined_through=epoch_genesis - C.RECEIPT_INTERVAL, consultation={"refusal": exc.reason})
        return C.IdentityScope(
            times={
                C.identity_sha256(family, entry["identity"]): _identity_times(
                    family, entry, decision=decision_time, genesis=epoch_genesis, days=days
                )
                for entry in _entries(plan, family)
            },
            examined_through=decision_time,  # the certified query's observation_time <= decision
            # Q53: a publication-day identity's record on a date the table cannot settle is outside
            # the scope: audited, never selected; an interval identity keeps its own schedule (S4R4-2)
            unsettled={
                C.identity_sha256(family, entry["identity"]): tuple(sorted(days[1]))
                for entry in _entries(plan, family)
                if days is not None and entry["schedule"]["kind"] == C.SCHEDULE_PUBLICATION_DAY
            },
            consultation={"days": days, "refusal": None},
        )

    return scope_times


def _verify(family: str) -> Callable[[str, Any], C.VerifiedObservation]:
    def verify(native_sha256: str, resolver: Any) -> C.VerifiedObservation:
        _, record = replay_row(family, native_sha256, resolver)
        return C.VerifiedObservation(
            native=record,
            identity={name: record[name] for name in C.IDENTITY_FIELDS[family]},
            observation_time=record["observation_time"],
            available_at=record["available_at"],
            usable=True,
            unusable_reason=None,
        )

    return verify


def _eligible(native: Mapping[str, Any], decision: datetime) -> bool:
    """The certified query's two point-in-time filters."""

    return native.get("available_at") <= decision and native.get("observation_time") <= decision


def _attach_raw(dbapi_connection: Any, _record: Any) -> None:
    dbapi_connection.execute(f"ATTACH DATABASE ':memory:' AS {_raw.RAW_SCHEMA}")


@D.pinned
def project_keys(family: str, rows: Sequence[Any], decision_time: datetime) -> tuple[tuple[Any, ...], ...]:
    """Run the certified query over the rows on in-memory SQLite; return the selected
    rows' primary keys alone, rebuilt as UTC (R3-6, R4-6), in the frozen order."""

    spec = _spec(family)
    engine = create_engine("sqlite://", poolclass=StaticPool)
    event.listen(engine, "connect", _attach_raw)
    try:
        spec.table.metadata.create_all(engine, tables=[spec.table])
        with engine.begin() as connection:
            if rows:
                try:
                    connection.execute(insert(spec.table), [row.as_record() for row in rows])
                except IntegrityError as exc:
                    raise C.CaptureRefused(f"{CAUSE_TABLE_CONSTRAINT}: the certified {spec.table.name} table refuses a row") from exc
            result = connection.execute(spec.select(decision_time)).mappings().all()
            keys = [tuple(_key_value(spec.table.c[name], item[name]) for name in spec.primary_key) for item in result]
    finally:
        engine.dispose()
    if len(set(keys)) != len(keys):
        raise C.CaptureRefused(f"the certified {family} query returned a key twice")
    return tuple(sorted(keys))


def _key_value(column: Any, value: Any) -> Any:
    if isinstance(column.type, DateTime):
        if type(value) is not datetime or value.tzinfo is not None:
            raise C.CaptureRefused("an SQLite key datetime does not come back naive")
        return value.replace(tzinfo=UTC)  # the frozen UTC rule (R4-6)
    if isinstance(column.type, Date):
        if type(value) is not date:
            raise C.CaptureRefused("an SQLite key date does not come back a date")
        return value
    if type(value) is not str:
        raise C.CaptureRefused("an SQLite key text does not come back a string")
    return value


def _run_scope(family: str) -> Callable[..., C.ScopeResult]:
    def run_scope(
        natives: Sequence[Mapping[str, Any]],
        *,
        decision_time: datetime,
        resolver: Any,
        plan: Mapping[str, Any],
        receipt: Mapping[str, Any],
        chain: C.VerifiedReceiptChain,
        scope: C.IdentityScope,
        calendar: Any = None,
    ) -> C.ScopeResult:
        # the census hands back this family's own scope, so the selector reads the very
        # consultation that fixed it and never consults again (S4R6-1)
        if type(scope) is not C.IdentityScope or not isinstance(scope.consultation, dict):
            raise C.CaptureRefused(f"a {family} selector reads its own scope's consultation")
        refusal = scope.consultation.get("refusal")
        if refusal is not None:
            if natives:
                raise C.CaptureRefused(f"a {family} record reached a scope the calendar refused")
            return C.ScopeResult(C.SCOPE_MISSING_INPUT, f"{refusal}: the closure table cannot answer this scope", (), (), ())
        days = scope.consultation.get("days")
        sessions = frozenset() if days is None else days[0]
        distinct = {native[C.DIGEST_FIELD]: native for native in natives}  # one record named twice is one row
        by_identity = {C.identity_sha256(family, entry["identity"]): entry for entry in _entries(plan, family)}
        replayed: list[tuple[str, Any, dict[str, Any], dict[str, Any]]] = []
        for sha in sorted(distinct):
            row, record = replay_row(family, sha, resolver)
            entry = by_identity.get(C.identity_sha256(family, {name: record[name] for name in C.IDENTITY_FIELDS[family]}))
            if entry is None:
                raise C.CaptureRefused(f"a {family} row of an identity the plan does not name reached its selector")
            replayed.append((sha, row, record, entry))
        originals: dict[tuple[Any, ...], tuple[Any, dict[str, Any]]] = {}
        off_schedule: list[str] = []
        for sha, row, record, entry in replayed:
            if not _scheduled(family, entry, record["observation_time"], sessions):
                off_schedule.append(sha)
            key = primary_key(family, record)
            if key in originals:
                raise C.CaptureRefused(f"{CAUSE_KEY_COLLISION}: two {family} rows share one raw primary key")
            originals[key] = (row, record)
        if off_schedule:
            raise C.CaptureRefused(f"{CAUSE_OFF_SCHEDULE}: " + ", ".join(off_schedule))
        ordered = [originals[key][0] for key in sorted(originals)]
        selected_keys = project_keys(family, ordered, decision_time)
        missing = [key for key in selected_keys if key not in originals]
        if missing:
            raise C.CaptureRefused(f"the certified {family} query returned a key no admitted row holds")
        chosen = [originals[key] for key in selected_keys]
        return C.ScopeResult(
            C.SCOPE_SELECTED,
            None,
            tuple(
                (
                    C.identity_sha256(family, {name: record[name] for name in C.IDENTITY_FIELDS[family]}),
                    record["observation_time"],
                    record["available_at"],
                )
                for _, record in chosen
            ),
            tuple(row for row, _ in chosen),
            tuple(record[C.DIGEST_FIELD] for _, record in chosen),
        )

    return run_scope


def _scheduled(family: str, entry: Mapping[str, Any], observation_time: datetime, sessions: frozenset[date]) -> bool:
    schedule = entry["schedule"]
    for name in _spec(family).text_times:
        if observation_time > C._parse(entry["identity"][name]):
            return False  # a futures contract is observed through its expiry, never after
    if schedule["kind"] == C.SCHEDULE_INTERVAL:
        return on_interval(schedule, observation_time)
    # an unsettled date never reaches here: it is outside the scope (Q53)
    return observation_time == _midnight(observation_time.date()) and observation_time.date() in sessions


def _binds_output(family: str) -> Callable[[Mapping[str, Any], Any], bool]:
    def binds(record: Mapping[str, Any], output: Any) -> bool:
        return row_from_record(family, record) == output  # the output is the named record's own row (S4R1-2)

    return binds


ADAPTERS: dict[str, C.FamilyAdapter] = {
    family: C.FamilyAdapter(
        family, _scope_times(family), _verify(family), _run_scope(family), (), _eligible, C._exact,
        per_identity=True, binds_output=_binds_output(family),
    )
    for family in FAMILIES
}
COMPANION_ADAPTERS = ADAPTERS  # the census takes no other (S4R2-2)


@dataclass(frozen=True)
class FamilySelection:
    """One family's selection at one decision: its census, its rows, or a typed refusal."""

    family: str
    census: C.CensusResult | None
    rows: tuple[Any, ...]
    refusal: str | None

    @D.pinned
    def as_record(self) -> dict[str, Any]:
        return C._sealed(
            {
                "census_sha256": None if self.census is None else self.census.as_record()[C.DIGEST_FIELD],
                "family": self.family,
                "refusal": self.refusal,
                "row_count": len(self.rows),
                "schema_version": SQL_PROJECTION_VERSION,
                "scope_outcome": None if self.census is None else self.census.scope.outcome,
                "scope_reason": None if self.census is None else self.census.scope.reason,
            }
        )


@D.pinned
def select_family(
    family: str,
    *,
    decision_time: datetime,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
    calendar: K.ClosureCalendar | None = None,
) -> FamilySelection:
    """The certified query's rows at one decision, through the capture census.

    A family the plan names no entry for has nothing expected and nothing selected; its
    census still runs, so every attempt labelled with it is audited (S4R1-6). A refused
    scope hands its owner nothing, so the owner reports the input missing (RR1, Q6). A
    publication-day scope past the closure table's coverage refuses, typed.
    """

    decision = C._require_decision_instant(decision_time)
    arguments: dict[str, Any] = {}
    if any(entry["schedule"]["kind"] == C.SCHEDULE_PUBLICATION_DAY for entry in _entries(plan, family)):
        arguments = {"calendar": calendar}
    census = C.run_census(
        family=family, plan=copy.deepcopy(dict(plan)), chain=chain, cutoff=decision, attempts=attempts,
        resolver=resolver, scope_arguments=arguments, adapter=ADAPTERS[family],
    )
    # S4R2-5: a calendar refusal is the adapter's own, recorded with its audit census (Q52)
    reason = census.scope.reason or ""
    refusal = next(
        (code for code in K.REFUSAL_REASONS if census.scope.outcome == C.SCOPE_MISSING_INPUT and reason.startswith(f"{code}: ")),
        None,
    )
    return FamilySelection(family, census, () if census.scope.refused else tuple(census.scope.outputs), refusal)


@D.pinned
def sql_projection_contract() -> dict[str, Any]:
    return C._sealed(
        {
            "families": {
                family: {
                    "primary_key": list(spec.primary_key),
                    "query": "btc_predictor.data.generic_series.latest_generic_series_available_at"
                    if family == C.FAMILY_GENERIC
                    else "btc_predictor.data.derivatives.latest_derivatives_available_at",
                    "row_type": f"{spec.row_type.__module__}.{spec.row_type.__name__}",
                    "schedule_kinds": list(spec.schedule_kinds),
                    "schema_version": spec.schema_version,
                    "table": f"{_raw.RAW_SCHEMA}.{spec.table.name}",
                    "text_times": list(spec.text_times),
                }
                for family, spec in sorted(FAMILIES.items())
            },
            "key_rule": "only primary-key columns are read; naive datetimes are rebuilt as UTC; values come from "
            "the admitted original under that key",
            "refusal_causes": [CAUSE_KEY_COLLISION, CAUSE_OFF_SCHEDULE, CAUSE_TABLE_CONSTRAINT],
            "revision_order": "Unicode code point (SQLite BINARY, PostgreSQL C)",
            "row_order": "ascending primary key, in the raw table's own key order",
            "table_checks": {table: {name: text for name, (text, _) in checks.items()} for table, checks in sorted(TABLE_CHECKS.items())},
            "unplanned_rule": "a record of an identity the plan does not name is audited out of scope (Q52)",
            "schema_version": SQL_PROJECTION_VERSION,
        }
    )
