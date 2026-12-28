"""POSTP1-001V2R1 stage 4a: the families — the SQL key projection, the closure calendar,
the ETF roster and window adapter fixed at origin, and the chain source's stage-4 inputs.

Deterministic and offline. Rows are the owners' own row types; the closure table is
T2 through the ledger (synthetic successors from stage 1's helpers); the ETF roster is
synthetic (owner ruling Q47). Each selection is compared with the certified owner, or
a direct reference of the certified query, run on the same inputs.
"""

from __future__ import annotations

import dataclasses
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any

import pytest

from btc_predictor.data import EtfFlow
from btc_predictor.data.derivatives import FundingRate, FuturesBasis, OpenInterest, PerpVolume
from btc_predictor.data.generic_series import GenericSeriesObservation
from btc_predictor.features import flow as flow_owner
from btc_predictor.research import prospective_integration_corpus as v1
from btc_predictor.research import prospective_r1_calendar as K
from btc_predictor.research import prospective_r1_capture as C
from btc_predictor.research import prospective_r1_etf as E
from btc_predictor.research import prospective_r1_ledger as L
from btc_predictor.research import prospective_r1_sql as S
from btc_predictor.research import prospective_source_integrity as si
from btc_predictor.research import us_equity_market_closures_v2 as t2
from btc_predictor.tests.test_prospective_r1_stage1 import ROWS_2028, T3, TABLES, _ledger, _release, _row, _rows_lookup

HOUR = timedelta(hours=1)
DAY = timedelta(days=1)
DELAY = v1.DECISION_DELAY
GENESIS_HEAD = L.ledger_head([L.genesis_release()[2]])
EPOCH = L.GENESIS_EPOCH  # a capture chain's epoch id is its ledger epoch's (Q51)

FUNDING_ID = {"exchange": "binance", "instrument": "BTC-PERP", "provider": "binance", "symbol": "BTCUSDT"}
OI_ID = {"exchange": "binance", "instrument": "BTC-PERP", "provider": "binance", "symbol": "BTCUSDT"}
EXPIRY = "2026-06-26T08:00:00Z"
BASIS_ID = {"exchange": "deribit", "expiry": EXPIRY, "instrument": "BTC-26JUN26", "provider": "deribit", "symbol": "BTC"}
PERP_ID = {"exchange": "binance", "provider": "binance", "symbol": "BTCUSDT", "timeframe": "1h"}
VIX_ID = {"provider": "macro", "series_id": "VIX", "series_type": "macro"}
SOPR_ID = {"provider": "chain", "series_id": "SOPR", "series_type": "onchain"}
EIGHT_HOURS = {"kind": C.SCHEDULE_INTERVAL, "period_seconds": 8 * 3600, "phase_seconds": 0}
HOURLY = {"kind": C.SCHEDULE_INTERVAL, "period_seconds": 3600, "phase_seconds": 0}
DAILY = {"kind": C.SCHEDULE_INTERVAL, "period_seconds": 86400, "phase_seconds": 0}
PUBLICATION = {"kind": C.SCHEDULE_PUBLICATION_DAY}


def _plan(name: str, *entries) -> dict:
    return C.build_capture_plan(name, [*C.frozen_plan_facts(), *(C._plan_entry(family, identity, schedule) for family, identity, schedule in entries)])


def _chain(plan, groups, *, genesis, head, heads=None, epoch=EPOCH):
    """Hourly receipts; ``heads`` maps a cutoff to the ledger head bound from it on."""

    receipts, previous, cutoff, bound = [], None, genesis, GENESIS_HEAD
    while cutoff <= head:
        bound = (heads or {}).get(cutoff, bound)
        receipt = C.build_receipt(epoch_id=epoch, capture_plan_sha256=plan["record_sha256"], sequence=len(receipts), cutoff=cutoff,
                                  previous_receipt_sha256=previous, attempt_sha256s=[a["record_sha256"] for a in groups.get(cutoff, [])],
                                  ledger_head_sha256=bound)
        receipts.append(receipt)
        previous = receipt["record_sha256"]
        cutoff += HOUR
    assert set(groups) <= {genesis + k * HOUR for k in range(len(receipts))}
    return C.verify_receipt_chain(receipts, authorized_head_sha256=previous, epoch_id=epoch,
                                  capture_plan_sha256=plan["record_sha256"], genesis_cutoff=genesis)


def _receipt(decision: datetime, *, head: str = GENESIS_HEAD, genesis: datetime | None = None, epoch: str = EPOCH) -> dict:
    """A receipt at a decision, for a walk read directly; its sequence places its genesis."""

    sequence = int((decision - (genesis or decision)) / HOUR)
    return C.build_receipt(epoch_id=epoch, capture_plan_sha256="0" * 64, sequence=sequence, cutoff=decision,
                           previous_receipt_sha256=None if sequence == 0 else "0" * 64, attempt_sha256s=[], ledger_head_sha256=head)


def _commit(available: datetime) -> datetime:
    """The first scheduled cutoff at or after an availability."""

    cutoff = available.replace(minute=5, second=0, microsecond=0)
    return cutoff if cutoff >= available else cutoff + HOUR


def _attempt(family: str, record: dict, *, key: str | None = None) -> dict:
    if key is None:
        identity = {name: record[name] for name in C.IDENTITY_FIELDS[family]}
        key = C.key_id(family, identity, record["observation_time"])
    return C.build_attempt(attempt_id=f"{family}-{record['record_sha256'][:16]}", family=family, kind=C.ATTEMPT_OBSERVATION,
                           covered_key_ids=[key], native_record_sha256=record["record_sha256"])


def _world(plan, captured, *, genesis, head, heads=None):
    """``captured``: (family, native record) pairs, each committed once available."""

    groups: dict[datetime, list] = {}
    records = {}
    for family, record, *cutoff in captured:
        records[record["record_sha256"]] = record
        groups.setdefault(cutoff[0] if cutoff else max(_commit(record["available_at"]), genesis), []).append(_attempt(family, record))
    chain = _chain(plan, groups, genesis=genesis, head=head, heads=heads)
    attempts = {a["record_sha256"]: a for group in groups.values() for a in group}
    return dict(plan=plan, chain=chain, attempts=attempts, resolver=si.PersistedEvidenceResolver(records=records))


def _funding(stamp: datetime, rate: str, **changes) -> FundingRate:
    values = dict(observation_time=stamp, **FUNDING_ID, funding_rate=Decimal(rate), funding_interval_hours=Decimal("8"), source="fixture",
                  available_at=stamp + timedelta(minutes=1), ingested_at=stamp + timedelta(minutes=1))
    values.update(changes)
    return FundingRate(**values)


def _generic(identity, stamp: datetime, value: str, *, revision="initial", available=None) -> GenericSeriesObservation:
    available = available or stamp + HOUR
    return GenericSeriesObservation(series_id=identity["series_id"], series_type=identity["series_type"], observation_time=stamp,
                                    value=Decimal(value), unit="x", provider=identity["provider"], source="fixture", revision=revision,
                                    available_at=available, ingested_at=available)


# --------------------------------------------------------------------------- #
# A. The census extension: per-identity scopes and exact selection binding
# --------------------------------------------------------------------------- #


G0 = datetime(2026, 4, 7, 0, 5, tzinfo=UTC)


def test_a_per_identity_scope_maps_each_identity_to_its_own_times_and_reads_the_census_plan() -> None:
    plan = _plan("per-identity", (C.FAMILY_GENERIC, VIX_ID, DAILY), (C.FAMILY_GENERIC, SOPR_ID, EIGHT_HOURS))
    world = _world(plan, [], genesis=G0, head=G0 + DAY)
    census = S.select_family(C.FAMILY_GENERIC, decision_time=G0 + DAY, **world).census
    keys = {C.key_id(C.FAMILY_GENERIC, VIX_ID, datetime(2026, 4, 7, tzinfo=UTC)), C.key_id(C.FAMILY_GENERIC, VIX_ID, datetime(2026, 4, 8, tzinfo=UTC))}
    keys |= {C.key_id(C.FAMILY_GENERIC, SOPR_ID, datetime(2026, 4, 7, tzinfo=UTC) + k * 8 * HOUR) for k in range(4)}
    assert set(census.scope_keys) == keys  # never one identity at the other's times
    adapter = S.ADAPTERS[C.FAMILY_GENERIC]
    common = dict(family=C.FAMILY_GENERIC, cutoff=G0 + DAY, adapter=adapter, **world)
    for supplied in ({"plan": plan}, {"receipt": world["chain"].receipt_at(G0 + DAY)}, {"chain": world["chain"]}):
        with pytest.raises(C.CaptureRefused, match="census's own plan, chain and receipt"):
            C.run_census(scope_arguments=supplied, **common)
    with pytest.raises(C.CaptureRefused, match="do not fit"):  # an argument the scope does not take is typed
        C.run_census(scope_arguments={"walk": {}}, **common)
    vix = C.identity_sha256(C.FAMILY_GENERIC, VIX_ID)
    for bad in (C.IdentityScope({"0" * 64: ()}, G0 + DAY), C.IdentityScope({vix: (G0 + HOUR, G0)}, G0 + DAY),
                C.IdentityScope({vix: (G0 + DAY,)}, G0), C.IdentityScope({}, G0 + 2 * DAY), {vix: ()}):
        broken = dataclasses.replace(adapter, scope_times=lambda *args, bad=bad, **kwargs: bad)
        with pytest.raises(C.CaptureRefused, match="companion module's own adapter"):  # S4R1-2: no substitute adapter
            C.run_census(scope_arguments={}, **{**common, "adapter": broken})
        with _registered(broken):
            with pytest.raises(C.CaptureRefused, match="per-identity"):
                C.run_census(scope_arguments={}, **{**common, "adapter": broken})


class _registered:
    """Stand a test's adapter in for its family's companion module's own adapter (patching the
    module, out of scope as Q46 rules), to exercise the census's own checks."""

    def __init__(self, adapter):
        self.adapter = adapter

    def __enter__(self):
        import importlib

        self.adapters = importlib.import_module(C.COMPANION_MODULES[self.adapter.family]).COMPANION_ADAPTERS
        self.saved = self.adapters[self.adapter.family]
        self.adapters[self.adapter.family] = self.adapter
        return self.adapter

    def __exit__(self, *exc):
        self.adapters[self.adapter.family] = self.saved
        return False


def test_a_selector_naming_its_winners_is_bound_to_exactly_those_records() -> None:
    plan = _plan("named", (C.FAMILY_FUNDING, FUNDING_ID, EIGHT_HOURS))
    rows = [_funding(datetime(2026, 4, 7, tzinfo=UTC), "0.0001"), _funding(datetime(2026, 4, 7, 8, tzinfo=UTC), "0.0002")]
    records = [S.build_row_record(C.FAMILY_FUNDING, row) for row in rows]
    world = _world(plan, [(C.FAMILY_FUNDING, record) for record in records], genesis=G0, head=G0 + 9 * HOUR)
    census = S.select_family(C.FAMILY_FUNDING, decision_time=G0 + 9 * HOUR, **world).census
    assert list(census.selected_native_sha256s) == sorted(record["record_sha256"] for record in records)
    adapter = S.ADAPTERS[C.FAMILY_FUNDING]
    real = adapter.run_scope
    common = dict(family=C.FAMILY_FUNDING, cutoff=G0 + 9 * HOUR, scope_arguments={}, **world)

    def swapped(*args, **kwargs):
        result = real(*args, **kwargs)
        return dataclasses.replace(result, selected_native_sha256s=tuple(reversed(result.selected_native_sha256s)))

    def short(*args, **kwargs):
        result = real(*args, **kwargs)
        return dataclasses.replace(result, selected_native_sha256s=result.selected_native_sha256s[:1])

    for run in (swapped, short):
        broken = dataclasses.replace(adapter, run_scope=run)
        with _registered(broken), pytest.raises(C.CaptureRefused, match="one native record|one record per"):
            C.run_census(adapter=broken, **common)


def test_a_named_winner_must_be_the_record_its_output_came_from() -> None:
    """S4R1-2: two generic revisions tied on identity, time and availability; the certified
    query selects revision 'a'; a selector naming 'B' for that output refuses."""

    stamp = datetime(2026, 4, 7, tzinfo=UTC)
    tie = stamp + 2 * HOUR
    rows = [_generic(VIX_ID, stamp, "20.1", revision="B", available=tie), _generic(VIX_ID, stamp, "20.2", revision="a", available=tie)]
    records = [S.build_row_record(C.FAMILY_GENERIC, row) for row in rows]
    plan = _plan("tied", (C.FAMILY_GENERIC, VIX_ID, DAILY))
    world = _world(plan, [(C.FAMILY_GENERIC, r) for r in records], genesis=G0, head=G0 + DAY)
    genuine = S.select_family(C.FAMILY_GENERIC, decision_time=G0 + DAY, **world)
    assert genuine.rows == (rows[1],) and genuine.census.selected_native_sha256s == (records[1]["record_sha256"],)
    adapter = S.ADAPTERS[C.FAMILY_GENERIC]

    def renamed(*args, **kwargs):
        result = adapter.run_scope(*args, **kwargs)
        return dataclasses.replace(result, selected_native_sha256s=(records[0]["record_sha256"],))

    broken = dataclasses.replace(adapter, run_scope=renamed)
    with _registered(broken), pytest.raises(C.CaptureRefused, match="not the named native record's own"):
        C.run_census(family=C.FAMILY_GENERIC, cutoff=G0 + DAY, scope_arguments={}, adapter=broken, **world)


# --------------------------------------------------------------------------- #
# B. The raw row as the certified table holds it
# --------------------------------------------------------------------------- #


def test_each_sql_family_row_type_carries_exactly_its_tables_columns() -> None:
    for family, spec in S.FAMILIES.items():
        assert {item.name for item in dataclasses.fields(spec.row_type)} == {column.name for column in spec.table.columns}, family
        assert set(C.IDENTITY_FIELDS[family]) <= set(spec.primary_key) | {"series_type"}, family
        assert spec.schema_version in C.NATIVE_SCHEMA_FAMILIES and C.NATIVE_SCHEMA_FAMILIES[spec.schema_version] == family
    assert {column.name for column in E._raw.etf_flows.columns} == set(EtfFlow.__dataclass_fields__)


@pytest.mark.parametrize(
    "value, fits",
    [("0.000000000000000001", True), ("0.0000000000000000001", False), ("1.500000000000000000000", True),
     ("99999999999999999999.999999999999999999", True), ("100000000000000000000", False), ("0E-30", True), ("NaN", False)],
)
def test_a_numeric_value_must_fit_its_column_exactly(value: str, fits: bool) -> None:
    assert S.fits_numeric(Decimal(value), 38, 18) is fits


def test_a_row_the_certified_table_cannot_hold_exactly_is_refused_at_capture() -> None:
    stamp = datetime(2026, 4, 7, tzinfo=UTC)
    record = S.build_row_record(C.FAMILY_FUNDING, _funding(stamp, "0.000123456789012345678"[:20]))
    assert record["schema_version"] == C.FUNDING_RATE_SCHEMA_VERSION and record["observation_time"].tzinfo is UTC
    for changes, match in (
        ({"funding_rate": Decimal("0.0000000000000000001")}, "numeric"),
        ({"funding_interval_hours": Decimal("8.00001")}, "numeric"),
        ({"symbol": "X" * 33}, "at most 32"),
        ({"funding_rate": 0.0001}, "numeric"),
        ({"exchange": ""}, "empty"),
        ({"available_at": stamp - HOUR}, "owner refuses"),
        ({"observation_time": datetime(2026, 4, 7, 2, tzinfo=timezone_plus_two())}, "owner refuses"),
    ):
        with pytest.raises(C.CaptureRefused, match=match):
            S.build_row_record(C.FAMILY_FUNDING, _funding(stamp, "0.0001", **changes))
    with pytest.raises(C.CaptureRefused, match="owner's FundingRate"):
        S.build_row_record(C.FAMILY_FUNDING, dict(_funding(stamp, "0.0001").as_record()))
    basis = FuturesBasis(observation_time=stamp, exchange="deribit", symbol="BTC", instrument="BTC-26JUN26",
                         expiry=datetime(2026, 6, 26, 8, tzinfo=UTC), basis_rate=Decimal("0.01"), annualized_basis_rate=Decimal("0.05"),
                         provider="deribit", source="fixture", available_at=stamp, ingested_at=stamp)
    held = S.build_row_record(C.FAMILY_BASIS, basis)
    assert held["expiry"] == EXPIRY  # the identity names its expiry as UTC text
    resolver = si.PersistedEvidenceResolver(records={held["record_sha256"]: held})
    assert S.replay_row(C.FAMILY_BASIS, held["record_sha256"], resolver) == (basis, held)
    tampered = C._sealed({**{k: v for k, v in held.items() if k != "record_sha256"}, "expiry": "2026-06-26T08:00:00+00:00"})
    with pytest.raises(C.CaptureRefused):
        S.replay_row(C.FAMILY_BASIS, tampered["record_sha256"], si.PersistedEvidenceResolver(records={tampered["record_sha256"]: tampered}))


def timezone_plus_two():
    from datetime import timezone

    return timezone(timedelta(hours=2))


# --------------------------------------------------------------------------- #
# C. The SQL key projection (R2-6, R3-6, R4-6)
# --------------------------------------------------------------------------- #


def _reference_derivatives(rows, decision):
    """A direct reference of ``latest_derivatives_available_at``: both point-in-time filters."""

    return sorted((row for row in rows if row.available_at <= decision and row.observation_time <= decision), key=lambda row: (row.observation_time,))


def _reference_generic(rows, decision, series_types=None):
    """A direct reference of ``latest_generic_series_available_at``: rank 1 per (series,
    time, provider) by available_at, then revision by code point, both descending."""

    eligible = [row for row in rows if row.available_at <= decision and row.observation_time <= decision]
    if series_types is not None:
        eligible = [row for row in eligible if row.series_type in series_types]
    best = {}
    for row in eligible:
        key = (row.series_id, row.observation_time, row.provider)
        if key not in best or (row.available_at, row.revision) > (best[key].available_at, best[key].revision):
            best[key] = row
    return best


def test_the_derivatives_query_selects_every_point_in_time_row_with_values_from_the_originals() -> None:
    """Parity with a direct reference at the cutoff, to the microsecond, and values that
    differ in the 18th decimal place come back exactly."""

    plan = _plan("funding", (C.FAMILY_FUNDING, FUNDING_ID, EIGHT_HOURS))
    decision = G0 + DAY  # 2026-04-08 00:05
    base = datetime(2026, 4, 7, tzinfo=UTC)
    rows = [
        _funding(base, "0.000000000000000001"),
        _funding(base + 8 * HOUR, "0.000000000000000002"),
        _funding(base + 16 * HOUR, "0.0003", available_at=decision, ingested_at=decision),  # available at the cutoff exactly
        _funding(base + DAY, "0.0004", available_at=decision + timedelta(microseconds=1), ingested_at=decision),  # one microsecond late
    ]
    records = [S.build_row_record(C.FAMILY_FUNDING, row) for row in rows]
    world = _world(plan, [(C.FAMILY_FUNDING, r, decision) for r in records], genesis=G0, head=decision)
    selection = S.select_family(C.FAMILY_FUNDING, decision_time=decision, **world)
    assert selection.rows == tuple(_reference_derivatives(rows, decision)) == tuple(rows[:3])
    assert [row.funding_rate for row in selection.rows][:2] == [Decimal("0.000000000000000001"), Decimal("0.000000000000000002")]
    late = C.key_id(C.FAMILY_FUNDING, FUNDING_ID, base + DAY)
    assert selection.census.key_outcomes[late] == C.OUTCOME_NOT_YET_AVAILABLE
    assert selection.census.key_roles[late] == C.ROLE_NOT_ELIGIBLE
    # the keys come back naive from SQLite and are rebuilt as UTC; each equals the admitted original
    keys = S.project_keys(C.FAMILY_FUNDING, rows, decision)
    assert keys == tuple(sorted(S.primary_key(C.FAMILY_FUNDING, record) for record in records[:3]))
    assert all(part.tzinfo is UTC for key in keys for part in key if isinstance(part, datetime))


def test_a_futures_expiry_key_is_rebuilt_as_utc_and_the_contract_is_expected_through_its_expiry() -> None:
    expiry = datetime(2026, 4, 7, 16, tzinfo=UTC)
    identity = {**BASIS_ID, "expiry": C._iso(expiry)}
    plan = _plan("basis", (C.FAMILY_BASIS, identity, EIGHT_HOURS))
    stamp = datetime(2026, 4, 7, 8, tzinfo=UTC)
    row = FuturesBasis(observation_time=stamp, exchange="deribit", symbol="BTC", instrument="BTC-26JUN26", expiry=expiry,
                       basis_rate=Decimal("0.01"), annualized_basis_rate=Decimal("0.05"), provider="deribit", source="fixture",
                       available_at=stamp, ingested_at=stamp)
    record = S.build_row_record(C.FAMILY_BASIS, row)
    world = _world(plan, [(C.FAMILY_BASIS, record)], genesis=G0, head=G0 + 2 * DAY)
    selection = S.select_family(C.FAMILY_BASIS, decision_time=G0 + 2 * DAY, **world)
    assert selection.rows == (row,) and selection.rows[0].expiry == expiry
    expected = {C.key_id(C.FAMILY_BASIS, identity, datetime(2026, 4, 7, h, tzinfo=UTC)) for h in (0, 8, 16)}
    assert set(selection.census.scope_keys) == expected  # nothing is expected after the contract expires
    with pytest.raises(C.CaptureRefused, match="UTC text"):
        S.check_plan(_plan("basis-bad", (C.FAMILY_BASIS, {**BASIS_ID, "expiry": "2026-06-26"}, EIGHT_HOURS)))


def test_generic_revisions_rank_by_availability_then_code_point_and_a_type_filter_applies() -> None:
    """Revision texts whose code-point and locale orders differ; a type filter; a native-key collision."""

    decision = G0 + DAY
    stamp = datetime(2026, 4, 7, tzinfo=UTC)
    tie = stamp + 2 * HOUR
    rows = [
        _generic(VIX_ID, stamp, "20.1", revision="B", available=tie),
        _generic(VIX_ID, stamp, "20.2", revision="a", available=tie),  # 'a' (97) beats 'B' (66) by code point
        _generic(VIX_ID, stamp, "20.3", revision="z", available=tie - HOUR),  # earlier availability loses
        _generic(SOPR_ID, stamp, "1.01"),
    ]
    assert sorted(["B", "a"], key=str.lower) == ["a", "B"]  # a locale-like order would pick 'B'
    keys = S.project_keys(C.FAMILY_GENERIC, rows, decision)
    reference = _reference_generic(rows, decision)
    assert keys == tuple(sorted(S.primary_key(C.FAMILY_GENERIC, row.as_record()) for row in reference.values()))
    winner = reference[("VIX", stamp, "macro")]
    assert winner.revision == "a" and winner.value == Decimal("20.2")
    # the certified query's own type filter, run unchanged
    from btc_predictor.data.generic_series import latest_generic_series_available_at

    spec = S.FAMILIES[C.FAMILY_GENERIC]
    filtered = dataclasses.replace(spec, select=lambda t: latest_generic_series_available_at(t, series_types=("onchain",)))
    S.FAMILIES[C.FAMILY_GENERIC] = filtered
    try:
        assert S.project_keys(C.FAMILY_GENERIC, rows, decision) == (S.primary_key(C.FAMILY_GENERIC, rows[3].as_record()),)
    finally:
        S.FAMILIES[C.FAMILY_GENERIC] = spec
    assert _reference_generic(rows, decision, ("onchain",)).keys() == {("SOPR", stamp, "chain")}
    # through the census: the plan's two series, the VIX winner by code point
    plan = _plan("generic", (C.FAMILY_GENERIC, VIX_ID, DAILY), (C.FAMILY_GENERIC, SOPR_ID, DAILY))
    records = [S.build_row_record(C.FAMILY_GENERIC, row) for row in rows]
    world = _world(plan, [(C.FAMILY_GENERIC, r) for r in records], genesis=G0, head=decision)
    selection = S.select_family(C.FAMILY_GENERIC, decision_time=decision, **world)
    assert set(selection.rows) == {winner, rows[3]}
    vix_key = C.key_id(C.FAMILY_GENERIC, VIX_ID, stamp)
    assert selection.census.key_roles[vix_key] == C.ROLE_SELECTED
    # one raw primary key twice (the series type is not part of it) refuses the scope
    clash = S.build_row_record(C.FAMILY_GENERIC, dataclasses.replace(rows[1], series_type="market_proxy", value=Decimal("9")))
    clash_plan = _plan("generic-clash", (C.FAMILY_GENERIC, VIX_ID, DAILY), (C.FAMILY_GENERIC, {**VIX_ID, "series_type": "market_proxy"}, DAILY))
    world = _world(clash_plan, [(C.FAMILY_GENERIC, records[1]), (C.FAMILY_GENERIC, clash)], genesis=G0, head=decision)
    refused = S.select_family(C.FAMILY_GENERIC, decision_time=decision, **world)
    assert refused.census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED and S.CAUSE_KEY_COLLISION in refused.census.scope.reason
    assert refused.rows == ()


def test_two_derivative_rows_under_one_raw_key_refuse_and_one_row_named_twice_is_one_row() -> None:
    plan = _plan("collision", (C.FAMILY_FUNDING, FUNDING_ID, EIGHT_HOURS))
    stamp = datetime(2026, 4, 7, 8, tzinfo=UTC)
    first = S.build_row_record(C.FAMILY_FUNDING, _funding(stamp, "0.0001"))
    second = S.build_row_record(C.FAMILY_FUNDING, _funding(stamp, "0.0002"))
    decision = G0 + DAY
    world = _world(plan, [(C.FAMILY_FUNDING, first), (C.FAMILY_FUNDING, second)], genesis=G0, head=decision)
    refused = S.select_family(C.FAMILY_FUNDING, decision_time=decision, **world)
    assert refused.census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED and S.CAUSE_KEY_COLLISION in refused.census.scope.reason
    twice = _world(plan, [(C.FAMILY_FUNDING, first)], genesis=G0, head=decision)
    again = C.build_attempt(attempt_id="funding-again", family=C.FAMILY_FUNDING, kind=C.ATTEMPT_OBSERVATION,
                            covered_key_ids=[C.key_id(C.FAMILY_FUNDING, FUNDING_ID, stamp)], native_record_sha256=first["record_sha256"])
    groups = {_commit(first["available_at"]): list(twice["attempts"].values()), G0 + 12 * HOUR: [again]}
    chain = _chain(plan, groups, genesis=G0, head=decision)
    named = S.select_family(C.FAMILY_FUNDING, decision_time=decision, plan=plan, chain=chain,
                            attempts={a["record_sha256"]: a for g in groups.values() for a in g}, resolver=twice["resolver"])
    assert named.rows == (_funding(stamp, "0.0001"),)


def test_a_row_the_raw_tables_constraint_refuses_is_refused_at_capture_and_never_usable() -> None:
    """S4R1-9: the table's own CHECK constraints, restated and held equal to the tables'; a
    violating row is refused when built, and one sealed around the builder is contradictory."""

    for family, spec in S.FAMILIES.items():
        assert {name: text for name, (text, _) in S.TABLE_CHECKS[spec.table.name].items()} == S.table_check_texts(spec.table), family
    assert {name: text for name, (text, _) in S.TABLE_CHECKS["etf_flows"].items()} == S.table_check_texts(E._raw.etf_flows)
    plan = _plan("oi", (C.FAMILY_OPEN_INTEREST, OI_ID, EIGHT_HOURS))
    stamp = datetime(2026, 4, 7, 8, tzinfo=UTC)
    negative = OpenInterest(observation_time=stamp, **OI_ID, open_interest=Decimal("-1"), open_interest_unit="BTC", source="fixture",
                            available_at=stamp, ingested_at=stamp)
    with pytest.raises(C.CaptureRefused, match="CHECK constraint ck_open_interest_open_interest_non_negative"):
        S.build_row_record(C.FAMILY_OPEN_INTEREST, negative)
    record = C._sealed({**negative.as_record(), "schema_version": C.OPEN_INTEREST_SCHEMA_VERSION})  # around the builder
    world = _world(plan, [(C.FAMILY_OPEN_INTEREST, record)], genesis=G0, head=G0 + DAY)
    refused = S.select_family(C.FAMILY_OPEN_INTEREST, decision_time=G0 + DAY, **world)
    assert refused.census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED
    key = C.key_id(C.FAMILY_OPEN_INTEREST, OI_ID, stamp)
    assert refused.census.key_outcomes[key] == C.OUTCOME_CONTRADICTORY and refused.census.contradictory_attempts
    with pytest.raises(C.CaptureRefused, match="CHECK"):
        E.build_flow_record(_flow("AAA", date(2026, 4, 7), "1", "-1"))


def test_an_observation_off_its_entrys_schedule_refuses_the_scope_and_one_before_the_epoch_is_outside_it() -> None:
    plan = _plan("schedule", (C.FAMILY_FUNDING, FUNDING_ID, EIGHT_HOURS))
    decision = G0 + DAY
    on = S.build_row_record(C.FAMILY_FUNDING, _funding(datetime(2026, 4, 7, 8, tzinfo=UTC), "0.0001"))
    off = S.build_row_record(C.FAMILY_FUNDING, _funding(datetime(2026, 4, 7, 9, tzinfo=UTC), "0.0002"))
    world = _world(plan, [(C.FAMILY_FUNDING, on), (C.FAMILY_FUNDING, off)], genesis=G0, head=decision)
    refused = S.select_family(C.FAMILY_FUNDING, decision_time=decision, **world)
    assert refused.census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED
    assert refused.census.scope.reason == f"CaptureRefused: {S.CAUSE_OFF_SCHEDULE}: {off['record_sha256']}"
    # Q32's instant rule: an observation whose first cutoff precedes the genesis is outside the epoch
    early = S.build_row_record(C.FAMILY_FUNDING, _funding(datetime(2026, 4, 6, 16, tzinfo=UTC), "0.0003"))
    world = _world(plan, [(C.FAMILY_FUNDING, on), (C.FAMILY_FUNDING, early, G0)], genesis=G0, head=decision)
    kept = S.select_family(C.FAMILY_FUNDING, decision_time=decision, **world)
    assert kept.rows == (_funding(datetime(2026, 4, 7, 8, tzinfo=UTC), "0.0001"),)
    assert kept.census.pre_epoch_attempts == tuple(sha for sha, a in world["attempts"].items() if a["native_record_sha256"] == early["record_sha256"])
    assert C.instant_in_epoch(G0 - HOUR + timedelta(microseconds=1), G0) and not C.instant_in_epoch(G0 - HOUR, G0)


def test_a_missing_expected_observation_is_recorded_and_never_imputed() -> None:
    plan = _plan("sparse", (C.FAMILY_FUNDING, FUNDING_ID, EIGHT_HOURS))
    decision = G0 + DAY
    present = S.build_row_record(C.FAMILY_FUNDING, _funding(datetime(2026, 4, 7, tzinfo=UTC), "0.0001"))
    world = _world(plan, [(C.FAMILY_FUNDING, present)], genesis=G0, head=decision)
    selection = S.select_family(C.FAMILY_FUNDING, decision_time=decision, **world)
    assert selection.rows == (_funding(datetime(2026, 4, 7, tzinfo=UTC), "0.0001"),)
    outcomes = sorted(selection.census.key_outcomes.values())
    assert outcomes == [C.OUTCOME_ELIGIBLE_USABLE] + [C.OUTCOME_UNATTEMPTED] * 3
    unplanned = S.select_family(C.FAMILY_OPEN_INTEREST, decision_time=decision, **world)
    assert unplanned.rows == () and unplanned.census.scope_keys == () and unplanned.census.scope.outcome == C.SCOPE_SELECTED


def test_perp_volume_observes_at_its_own_timeframe() -> None:
    S.check_plan(_plan("perp-1h", (C.FAMILY_PERP_VOLUME, PERP_ID, HOURLY)))
    with pytest.raises(C.CaptureRefused, match="own timeframe"):
        S.check_plan(_plan("perp-mismatch", (C.FAMILY_PERP_VOLUME, PERP_ID, DAILY)))
    with pytest.raises(C.CaptureRefused, match="observes on"):
        S.check_plan(_plan("funding-days", (C.FAMILY_FUNDING, FUNDING_ID, PUBLICATION)))


def test_a_publication_day_series_follows_the_closure_table() -> None:
    """A generic series on US publication days expects each session, skips Good Friday,
    and refuses a weekend observation."""

    genesis = datetime(2026, 4, 1, 0, 5, tzinfo=UTC)
    decision = datetime(2026, 4, 7, 0, 5, tzinfo=UTC)
    plan = _plan("vix-days", (C.FAMILY_GENERIC, VIX_ID, PUBLICATION))
    days = [date(2026, 4, 1), date(2026, 4, 2), date(2026, 4, 6)]
    records = [S.build_row_record(C.FAMILY_GENERIC, _generic(VIX_ID, datetime.combine(day, datetime.min.time(), UTC), "20")) for day in days]
    world = _world(plan, [(C.FAMILY_GENERIC, r) for r in records], genesis=genesis, head=decision)
    calendar = K.genesis_calendar()
    with pytest.raises(C.CaptureRefused, match="closure calendar"):
        S.select_family(C.FAMILY_GENERIC, decision_time=decision, **world)
    selection = S.select_family(C.FAMILY_GENERIC, decision_time=decision, calendar=calendar, **world)
    expected = {C.key_id(C.FAMILY_GENERIC, VIX_ID, datetime.combine(day, datetime.min.time(), UTC)) for day in (*days, date(2026, 4, 7))}
    assert set(selection.census.scope_keys) == expected  # Good Friday 2026-04-03 and the weekend are not expected
    assert len(selection.rows) == 3
    weekend = S.build_row_record(C.FAMILY_GENERIC, _generic(VIX_ID, datetime(2026, 4, 4, tzinfo=UTC), "21"))
    world = _world(plan, [*((C.FAMILY_GENERIC, r) for r in records), (C.FAMILY_GENERIC, weekend)], genesis=genesis, head=decision)
    refused = S.select_family(C.FAMILY_GENERIC, decision_time=decision, calendar=calendar, **world)
    assert refused.census.scope.reason == f"CaptureRefused: {S.CAUSE_OFF_SCHEDULE}: {weekend['record_sha256']}"


def test_the_selected_rows_follow_the_raw_tables_primary_key_order() -> None:
    plan = _plan("order", (C.FAMILY_FUNDING, FUNDING_ID, EIGHT_HOURS), (C.FAMILY_FUNDING, {**FUNDING_ID, "exchange": "aardvark"}, EIGHT_HOURS))
    stamp = datetime(2026, 4, 7, 8, tzinfo=UTC)
    rows = [_funding(stamp, "0.0001"), _funding(stamp, "0.0002", exchange="aardvark"), _funding(stamp - 8 * HOUR, "0.0003")]
    records = [S.build_row_record(C.FAMILY_FUNDING, row) for row in rows]
    world = _world(plan, [(C.FAMILY_FUNDING, r) for r in records], genesis=G0, head=G0 + DAY)
    selection = S.select_family(C.FAMILY_FUNDING, decision_time=G0 + DAY, **world)
    assert selection.rows == (rows[2], rows[1], rows[0])  # observation time, then exchange


# --------------------------------------------------------------------------- #
# D. The closure calendar (Q2, R3-5, R4-4, RR8)
# --------------------------------------------------------------------------- #


def test_the_walk_ends_at_the_last_session_before_the_decision_date_and_matches_the_owners_walk() -> None:
    calendar = K.genesis_calendar()
    walk = calendar.walk(_receipt(datetime(2026, 4, 6, 0, 5, tzinfo=UTC)), datetime(2026, 4, 6, 0, 5, tzinfo=UTC))  # Monday
    assert walk["endpoint"] == "2026-04-02"
    five = K.walk_sessions(walk, 5)
    assert five == (date(2026, 3, 27), date(2026, 3, 30), date(2026, 3, 31), date(2026, 4, 1), date(2026, 4, 2))
    twenty = K.walk_sessions(walk, 20)
    closures = t2.load_closures(date(2026, 2, 1), date(2026, 4, 5))
    assert twenty == flow_owner._trailing_publication_dates(date(2026, 4, 2), window_days=20, market_holidays=closures)
    assert walk["consulted_start"] == twenty[0].isoformat() and walk["consulted_end"] == "2026-04-05"
    assert (walk["ledger_version_id"], walk["definition_sha256"]) == (t2.TABLE_VERSION, L.GENESIS_DEFINITION_SHA256)
    assert K.check_walk(walk, datetime(2026, 4, 6, 0, 5, tzinfo=UTC)) == walk
    with pytest.raises(C.CaptureRefused, match="another decision"):
        K.check_walk(walk, datetime(2026, 4, 7, 0, 5, tzinfo=UTC))
    with pytest.raises(C.CaptureRefused, match="closure_calendar"):
        K.ClosureCalendar(L.GENESIS_EPOCH, calendar._ledger, calendar._rows)


def _successor_calendar(*extra, tables=TABLES):
    entries, reviews = _ledger(*extra)
    return K.closure_calendar(entries, review_records=reviews, authorized_review_sha256s=frozenset(reviews), rows=_rows_lookup(tables))


def test_past_the_admissible_coverage_a_walk_refuses_typed_and_a_reviewed_successor_extends_it() -> None:
    decision = datetime(2028, 1, 19, 0, 5, tzinfo=UTC)
    with pytest.raises(K.CalendarRefused) as refused:
        K.genesis_calendar().walk(_receipt(decision), decision)
    assert refused.value.reason == K.REASON_BEYOND_COVERAGE
    calendar = _successor_calendar(T3)
    t3_head = calendar._ledger.heads[1]
    walk = calendar.walk(_receipt(decision, head=t3_head), decision)
    assert walk["ledger_version_id"] == "T3" and walk["endpoint"] == "2028-01-18"
    assert date(2028, 1, 17) not in K.walk_sessions(walk, 20)  # T3's 2028 closure
    with pytest.raises(K.CalendarRefused):  # the receipt bound only the genesis: the later release changes nothing
        calendar.walk(_receipt(decision), decision)
    in_2027 = calendar.walk(_receipt(datetime(2027, 6, 1, 0, 5, tzinfo=UTC), head=t3_head), datetime(2027, 6, 1, 0, 5, tzinfo=UTC))
    assert in_2027["ledger_version_id"] == t2.TABLE_VERSION  # the earliest covering version


def test_a_venue_disagreement_inside_the_consulted_range_refuses_and_outside_it_does_not() -> None:
    disagreement = _row(date(2028, 1, 10), agreement="VENUE_DISAGREEMENT")
    t5_sha = "5" * 64
    t5 = _release(1, version_id="T5", predecessor=L.GENESIS_VERSION_ID, definition=t5_sha, start=date(2023, 1, 1),
                  end=date(2028, 12, 31), kind=L.KIND_EXTENSION, epoch=L.GENESIS_EPOCH)
    calendar = _successor_calendar(t5, tables={t5_sha: L.genesis_rows(L.GENESIS_DEFINITION_SHA256, date(2023, 1, 1), date(2027, 12, 31)) + ROWS_2028 + (disagreement,)})
    head = calendar._ledger.heads[1]
    with pytest.raises(K.CalendarRefused) as refused:
        calendar.walk(_receipt(datetime(2028, 1, 19, 0, 5, tzinfo=UTC), head=head), datetime(2028, 1, 19, 0, 5, tzinfo=UTC))
    assert refused.value.reason == K.REASON_VENUE_DISAGREEMENT
    later_at = datetime(2028, 3, 1, 0, 5, tzinfo=UTC)
    later = calendar.walk(_receipt(later_at, head=head), later_at)  # the 20 sessions no longer reach it
    assert date.fromisoformat(later["consulted_start"]) > date(2028, 1, 10)


def test_the_chains_ledger_heads_must_follow_the_calendars_ledger() -> None:
    plan = _plan("heads")
    genesis = datetime(2028, 1, 4, 0, 5, tzinfo=UTC)
    calendar = _successor_calendar(T3)
    chain = _chain(plan, {}, genesis=genesis, head=genesis + 2 * HOUR, heads={genesis + HOUR: calendar._ledger.heads[1]})
    calendar.check_chain(chain)
    with pytest.raises(C.CaptureRefused, match="ledger heads"):
        K.genesis_calendar().check_chain(chain)
    regress = _chain(plan, {}, genesis=genesis, head=genesis + 2 * HOUR,
                     heads={genesis: calendar._ledger.heads[1], genesis + HOUR: GENESIS_HEAD})
    with pytest.raises(C.CaptureRefused, match="ledger heads"):
        calendar.check_chain(regress)


# --------------------------------------------------------------------------- #
# E. The ETF roster (Q7, Q47)
# --------------------------------------------------------------------------- #


CITATION = {"document_title": "Synthetic prospectus", "publisher": "Synthetic issuer", "retrieved_at": "2026-12-26T00:00:00Z",
            "retrieved_sha256": "0" * 64, "url": "https://example.invalid/synthetic"}


def _fund(fund, first, end=None):
    return {"citations": [dict(CITATION)], "end_session": end, "first_session": first, "fund": fund}


ROSTER = E.build_roster("synthetic-roster-stage4", [_fund("AAA", "2024-01-11"), _fund("BBB", "2024-01-11", "2026-03-20"),
                                                    _fund("CCC", "2026-03-25")])


def test_the_roster_is_validated_and_bound_by_its_digest() -> None:
    assert E.validate_roster(ROSTER) == ROSTER
    assert ROSTER["record_sha256"] != E.build_roster("synthetic-roster-stage4", [_fund("AAA", "2024-01-11")])["record_sha256"]
    for funds, match in (
        ([], "at least one fund"),
        ([_fund("AAA", "2024-01-11"), _fund("AAA", "2024-02-01")], "each once"),
        ([_fund("AAA", "2024-01-11", "2023-12-29")], "precedes its first"),
        ([{**_fund("AAA", "2024-01-11"), "citations": []}], "at least one issuer"),
        ([{**_fund("AAA", "2024-01-11"), "citations": [{**CITATION, "retrieved_sha256": "x"}]}], "SHA-256"),
        ([{**_fund("AAA", "2024-01-11"), "citations": [{**CITATION, "retrieved_at": "2026-12-26"}]}], "UTC text"),
        ([{**_fund("AAA", "2024-01-11"), "extra": 1}], "exactly"),
        ([_fund("AAA", "2024-1-11")], "ISO date"),
        ([_fund("A" * 65, "2024-01-11")], "at most 64"),
    ):
        with pytest.raises(C.CaptureRefused, match=match):
            E.build_roster("bad", funds)
    tampered = {**ROSTER, "roster_id": "other"}
    with pytest.raises(C.CaptureRefused, match="digest"):
        E.validate_roster(tampered)
    with pytest.raises(C.CaptureRefused, match="not the roster's"):
        E.check_plan_roster(_etf_plan("AAA", "BBB"), ROSTER)
    with pytest.raises(C.CaptureRefused, match="publication days"):
        E.check_plan_roster(_plan("etf-interval", *((C.FAMILY_ETF, {"fund": f, "provider": "prov"}, DAILY) for f in ("AAA", "BBB", "CCC"))), ROSTER)


# --------------------------------------------------------------------------- #
# F. The window adapter (R2-2, Q10)
# --------------------------------------------------------------------------- #


def _etf_plan(*funds, providers=("prov",)):
    return _plan("etf-" + "-".join(funds), *((C.FAMILY_ETF, {"fund": f, "provider": p}, PUBLICATION) for f in funds for p in providers))


def _flow(fund: str, day: date, flow: str, aum: str | None, *, revision="initial", provider="prov", available=None) -> EtfFlow:
    available = available or datetime.combine(day, datetime.min.time(), UTC) + 22 * HOUR
    return EtfFlow(fund=fund, observation_date=day, flow_usd=Decimal(flow), aum_usd=None if aum is None else Decimal(aum),
                   provider=provider, source="fixture", revision=revision, available_at=available, ingested_at=available)


def _sessions(start: date, end: date) -> list[date]:
    closures = t2.load_closures(start, end)
    return [start + k * DAY for k in range((end - start).days + 1) if (start + k * DAY).weekday() < 5 and start + k * DAY not in closures]


SESSIONS = _sessions(date(2026, 3, 2), date(2026, 4, 7))
LIVES = {"AAA": (date(2024, 1, 11), None), "BBB": (date(2024, 1, 11), date(2026, 3, 20)), "CCC": (date(2026, 3, 25), None)}


def _flows(*, skip=()) -> list[EtfFlow]:
    flows = []
    for index, day in enumerate(SESSIONS):
        for fund, (first, end) in LIVES.items():
            if first <= day and (end is None or day <= end) and (fund, day) not in skip:
                flows.append(_flow(fund, day, f"{(index % 7) - 3}.5", f"{1000 + index}.25"))
    return flows


ENDPOINT = date(2026, 4, 7)
AS_OF = datetime(2026, 4, 8, 0, 5, tzinfo=UTC)
ETF_GENESIS = datetime(2026, 3, 2, 0, 5, tzinfo=UTC)
WALK = K.genesis_calendar().walk(_receipt(AS_OF, genesis=ETF_GENESIS), AS_OF)


def test_a_window_whose_cohort_is_active_throughout_equals_the_owners_window() -> None:
    sessions = K.walk_sessions(WALK, 5)
    result, read = E.roster_window(_flows(), as_of=AS_OF, endpoint=ENDPOINT, sessions=sessions, roster=ROSTER)
    assert result.funds == ("AAA", "CCC")  # BBB ended on 2026-03-20, before the window
    owner = flow_owner.etf_flow_window(
        _flows(), as_of=AS_OF, window_days=5, funds=result.funds, market_holidays=t2.load_closures(date(2026, 3, 1), ENDPOINT),
        end_date=ENDPOINT, feature_id=flow_owner.FIVE_DAY_ETF_FLOW_FEATURE_ID, normalized_feature_id=flow_owner.FIVE_DAY_ETF_NORM_FEATURE_ID,
    )
    assert result == owner and result.complete
    assert len(read) == 5 * 2 + 2  # the window's rows and each fund's AUM row


def test_a_launch_and_an_exit_inside_the_window_and_a_cohort_per_window() -> None:
    five, _ = E.roster_window(_flows(), as_of=AS_OF, endpoint=ENDPOINT, sessions=K.walk_sessions(WALK, 5), roster=ROSTER)
    twenty, read = E.roster_window(_flows(), as_of=AS_OF, endpoint=ENDPOINT, sessions=K.walk_sessions(WALK, 20), roster=ROSTER)
    assert five.funds == ("AAA", "CCC") and twenty.funds == ("AAA", "BBB", "CCC")  # Q10: each window its own cohort
    sessions = K.walk_sessions(WALK, 20)
    active = [(f, d) for f in twenty.funds for d in sessions if LIVES[f][0] <= d and (LIVES[f][1] is None or d <= LIVES[f][1])]
    assert twenty.source_record_count == len(active) and twenty.complete
    flows = {(row.fund, row.observation_date): row for row in _flows()}
    assert twenty.flow_sum_usd == sum((flows[pair].flow_usd for pair in active), Decimal("0"))
    # BBB's AUM is its latest at its end session; AAA's and CCC's at the endpoint
    aum = flows[("BBB", date(2026, 3, 20))].aum_usd + flows[("AAA", ENDPOINT)].aum_usd + flows[("CCC", ENDPOINT)].aum_usd
    assert twenty.total_aum_usd == aum and twenty.normalized_flow == twenty.flow_sum_usd / aum
    assert flows[("BBB", date(2026, 3, 20))] in read


def test_a_missing_active_session_makes_the_window_missing() -> None:
    gap = _flows(skip={("CCC", date(2026, 3, 26))})
    five, _ = E.roster_window(gap, as_of=AS_OF, endpoint=ENDPOINT, sessions=K.walk_sessions(WALK, 5), roster=ROSTER)
    twenty, _ = E.roster_window(gap, as_of=AS_OF, endpoint=ENDPOINT, sessions=K.walk_sessions(WALK, 20), roster=ROSTER)
    assert five.complete  # the gap is outside the five-session window
    assert not twenty.complete and twenty.flow_sum_usd is None and twenty.reason_codes == (E.REASON_INPUT_MISSING,)
    owner = flow_owner.etf_flow_window(gap, as_of=AS_OF, window_days=20, funds=("AAA", "CCC"), market_holidays=t2.load_closures(date(2026, 3, 1), ENDPOINT),
                                       end_date=ENDPOINT, feature_id=flow_owner.TWENTY_DAY_ETF_FLOW_FEATURE_ID,
                                       normalized_feature_id=flow_owner.TWENTY_DAY_ETF_NORM_FEATURE_ID)
    assert not owner.complete and "ETF_FLOW_INPUT_MISSING" in owner.reason_codes  # the owner, for a fixed list, refuses too


def test_aum_evidence_preceding_the_window_and_the_owners_revision_order_apply() -> None:
    # AAA reports no AUM inside the five-session window: its latest is the session before it (RR8)
    flows = [row if row.observation_date < date(2026, 3, 31) or row.fund != "AAA" else dataclasses.replace(row, aum_usd=None) for row in _flows()]
    five, _ = E.roster_window(flows, as_of=AS_OF, endpoint=ENDPOINT, sessions=K.walk_sessions(WALK, 5), roster=ROSTER)
    earlier = next(row for row in flows if row.fund == "AAA" and row.observation_date == date(2026, 3, 30))
    assert earlier.observation_date < K.walk_sessions(WALK, 5)[0] and five.complete
    later_ccc = next(row for row in flows if row.fund == "CCC" and row.observation_date == ENDPOINT)
    assert five.total_aum_usd == earlier.aum_usd + later_ccc.aum_usd
    restated = _flow("AAA", ENDPOINT, "99", "5000", revision="r2", available=AS_OF - HOUR)
    future = _flow("AAA", ENDPOINT, "77", "6000", revision="r3", available=AS_OF + HOUR)
    seen, read = E.roster_window([*_flows(), restated, future], as_of=AS_OF, endpoint=ENDPOINT, sessions=K.walk_sessions(WALK, 5), roster=ROSTER)
    assert restated in read and future not in read  # the greatest (available_at, revision, provider) available at the cutoff


def test_a_window_record_rebuilds_the_owners_result_exactly() -> None:
    result, _ = E.roster_window(_flows(), as_of=AS_OF, endpoint=ENDPOINT, sessions=K.walk_sessions(WALK, 20), roster=ROSTER)
    assert E.result_from_record(result.as_record()) == result
    with pytest.raises(C.CaptureRefused):
        E.result_from_record({**result.as_record(), "flow_sum_usd": "1.0", "normalized_flow": "x"})


# --------------------------------------------------------------------------- #
# G. ETF windows through the census, fixed at origin (Q49)
# --------------------------------------------------------------------------- #


ETF_HEAD = datetime(2026, 4, 8, 0, 5, tzinfo=UTC)
ETF_PLAN = _etf_plan("AAA", "BBB", "CCC")
RESTATED = _flow("AAA", date(2026, 3, 31), "42", "9999.5", revision="r2", available=datetime(2026, 4, 2, 6, tzinfo=UTC))


def _etf_world(flows, *, plan=ETF_PLAN, genesis=ETF_GENESIS, head=ETF_HEAD, heads=None, extra=()):
    captured = [(C.FAMILY_ETF, E.build_flow_record(row)) for row in flows] + list(extra)
    return _world(plan, captured, genesis=genesis, head=head, heads=heads)


@pytest.fixture(scope="module")
def etf_world():
    world = _etf_world([*_flows(), RESTATED])
    calendar = K.genesis_calendar()
    decisions = [ETF_GENESIS + k * DAY for k in range((ETF_HEAD - ETF_GENESIS).days)]
    records = [E.derive_etf_decision(decision_time=t, roster=ROSTER, calendar=calendar, **world) for t in decisions]
    fixed = E.fix_etf_decisions(records, roster=ROSTER, calendar=calendar, **world)
    return {"world": world, "calendar": calendar, "records": records, "fixed": fixed}


def test_a_decisions_etf_windows_come_from_the_census_over_each_funds_life(etf_world) -> None:
    world, calendar = etf_world["world"], etf_world["calendar"]
    current = E.derive_etf_decision(decision_time=ETF_HEAD, roster=ROSTER, calendar=calendar, **world)
    assert current["outcome"] == E.OUTCOME_DERIVED and current["scope_outcome"] == C.SCOPE_SELECTED
    assert current["walk"] == WALK
    five, twenty = E.result_from_record(current["five_day"]), E.result_from_record(current["twenty_day"])
    flows = [row for row in [*_flows(), RESTATED]]
    assert five == E.roster_window(sorted(flows, key=lambda r: E.build_flow_record(r)["record_sha256"]), as_of=ETF_HEAD, endpoint=ENDPOINT,
                                   sessions=K.walk_sessions(WALK, 5), roster=ROSTER)[0]
    assert twenty.complete and five.complete
    census = C.run_census(family=C.FAMILY_ETF, cutoff=ETF_HEAD, scope_arguments={"calendar": calendar, "roster": ROSTER},
                          adapter=E.ETF_ADAPTER, **world)
    assert census.as_record()["record_sha256"] == current["census_sha256"]
    # S4R1-2: the walk is the census's own; a caller cannot hand it another decision's
    with pytest.raises(C.CaptureRefused, match="do not fit"):
        C.run_census(family=C.FAMILY_ETF, cutoff=ETF_HEAD, scope_arguments={"calendar": calendar, "roster": ROSTER, "walk": WALK},
                     adapter=E.ETF_ADAPTER, **world)
    sessions = K.walk_sessions(WALK, 20)
    expected = {C.key_id(C.FAMILY_ETF, {"fund": f, "provider": "prov"}, datetime.combine(d, datetime.min.time(), UTC))
                for f, (first, end) in LIVES.items() for d in sessions if first <= d and (end is None or d <= end)}
    assert set(census.scope_keys) == expected  # each fund's own life, never a session outside it
    assert C.ROLE_SELECTED in census.key_roles.values()


def test_a_flow_off_the_sessions_before_its_funds_launch_or_under_one_raw_key_twice_refuses(etf_world) -> None:
    calendar = etf_world["calendar"]
    for bad, cause in (
        (_flow("AAA", date(2026, 4, 3), "1", "1"), S.CAUSE_OFF_SCHEDULE),  # Good Friday
        (_flow("CCC", date(2026, 3, 24), "1", "1"), E.CAUSE_OUTSIDE_LIFE),  # the day before its first session
    ):
        world = _etf_world([*_flows(), bad])
        record = E.derive_etf_decision(decision_time=ETF_HEAD, roster=ROSTER, calendar=calendar, **world)
        assert record["scope_outcome"] == C.SCOPE_INTEGRITY_REFUSED and record["scope_reason"].startswith(f"CaptureRefused: {cause}: ")
        assert record["five_day"] is None and record["twenty_day"] is None
    same_key = dataclasses.replace(_flows()[-1], flow_usd=Decimal("123"))
    world = _etf_world([*_flows(), same_key])
    record = E.derive_etf_decision(decision_time=ETF_HEAD, roster=ROSTER, calendar=calendar, **world)
    assert record["scope_reason"].startswith(f"CaptureRefused: {S.CAUSE_KEY_COLLISION}: ")
    with pytest.raises(C.CaptureRefused, match="not the roster's"):
        E.derive_etf_decision(decision_time=ETF_HEAD, roster=ROSTER, calendar=calendar, **{**etf_world["world"], "plan": _etf_plan("AAA", "BBB")})


def test_each_earlier_day_reads_its_windows_as_fixed_at_its_origin_and_only_the_current_is_fresh(etf_world) -> None:
    world, calendar, fixed = etf_world["world"], etf_world["calendar"], etf_world["fixed"]
    current = E.derive_etf_decision(decision_time=ETF_HEAD, roster=ROSTER, calendar=calendar, **world)
    read_current, days = E.read_publication_days(decision_time=ETF_HEAD, fixed=fixed, roster=ROSTER, calendar=calendar, **world)
    assert read_current == current  # the reader derives the decision's own windows (S4R2-6)
    sessions = [day for day, _, _ in days]
    assert sessions == sorted((s for s in SESSIONS if E.origin(s) >= ETF_GENESIS), reverse=True)  # newest first, to the epoch
    by_day = {day: (five, twenty) for day, five, twenty in days}
    # the restatement of 2026-03-31, available after that day's origin, never rewrites it
    origin_record = next(r for r in etf_world["records"] if r["decision_time"] == C._iso(E.origin(date(2026, 3, 31))))
    assert by_day[date(2026, 3, 31)][0] == E.result_from_record(origin_record["five_day"])
    original = next(row for row in _flows() if (row.fund, row.observation_date) == ("AAA", date(2026, 3, 31)))
    assert original.flow_usd != RESTATED.flow_usd
    at_origin = E.roster_window(_flows(), as_of=E.origin(date(2026, 3, 31)), endpoint=date(2026, 3, 31),
                                sessions=K.walk_sessions(origin_record["walk"], 5), roster=ROSTER)[0]
    restated_view = E.roster_window([*_flows(), RESTATED], as_of=ETF_HEAD, endpoint=date(2026, 3, 31),
                                    sessions=K.walk_sessions(origin_record["walk"], 5), roster=ROSTER)[0]
    assert by_day[date(2026, 3, 31)][0] == at_origin != restated_view  # a later restatement never rewrites the day
    fresh = E.result_from_record(current["five_day"])
    assert fresh.flow_sum_usd == by_day[ENDPOINT][0].flow_sum_usd
    without = E.roster_window(_flows(), as_of=ETF_HEAD, endpoint=ENDPOINT, sessions=K.walk_sessions(WALK, 5), roster=ROSTER)[0]
    assert fresh.flow_sum_usd - without.flow_sum_usd == RESTATED.flow_usd - original.flow_usd  # the current window is fresh
    # warmup: the epoch's first windows reach sessions before it, so they are missing
    first = by_day[min(by_day)]
    assert first[0] is not None and not first[0].complete and E.REASON_INPUT_MISSING in first[0].reason_codes


def test_the_fixed_store_is_complete_from_the_genesis_verified_and_minted(etf_world) -> None:
    world, calendar, records = etf_world["world"], etf_world["calendar"], etf_world["records"]
    current = E.derive_etf_decision(decision_time=ETF_HEAD, roster=ROSTER, calendar=calendar, **world)
    gap = E.fix_etf_decisions([r for r in records if r["decision_time"] != "2026-03-17T00:05:00Z"], roster=ROSTER, calendar=calendar, **world)
    with pytest.raises(C.CaptureRefused, match="omits the decision 2026-03-17"):
        E.read_publication_days(decision_time=ETF_HEAD, fixed=gap, roster=ROSTER, calendar=calendar, **world)
    with pytest.raises(C.CaptureRefused, match="offered twice"):
        E.fix_etf_decisions([records[0], records[0]], roster=ROSTER, calendar=calendar, **world)
    tampered = C._sealed({**{k: v for k, v in records[2].items() if k != "record_sha256"}, "five_day": records[3]["five_day"]})
    assert records[2]["five_day"] != records[3]["five_day"]  # Wednesday and Thursday name different endpoints
    with pytest.raises(C.CaptureRefused, match="does not reproduce"):
        E.fix_etf_decisions([tampered], roster=ROSTER, calendar=calendar, **world)
    with pytest.raises(C.CaptureRefused, match="fix_etf_decisions"):
        E.FixedEtfDecisions(ROSTER["record_sha256"], ())
    other = E.build_roster("other", [_fund("AAA", "2024-01-11"), _fund("BBB", "2024-01-11", "2026-03-20"), _fund("CCC", "2026-03-25")])
    with pytest.raises(C.CaptureRefused, match="follow this roster"):
        E.etf_inputs(roster=other, fixed=etf_world["fixed"])
    # a record does not re-derive from other evidence under the same chain
    dropped = next(sha for sha, record in world["resolver"].records.items()
                   if record.get("fund") == "AAA" and record.get("observation_date") == date(2026, 3, 10))
    short = {**world, "resolver": si.PersistedEvidenceResolver(records={k: v for k, v in world["resolver"].records.items() if k != dropped})}
    with pytest.raises(C.CaptureRefused, match="does not reproduce"):
        E.verify_etf_decision(next(r for r in records if r["decision_time"] == "2026-03-11T00:05:00Z"), roster=ROSTER, calendar=calendar, **short)


def test_a_day_whose_origin_walk_refused_contributes_no_windows() -> None:
    """R4-4: past the admissible coverage an ETF-dependent slot refuses and never infers;
    once a reviewed successor is bound, the next decision walks it, and the refused day
    stays without windows."""

    calendar = _successor_calendar(T3)
    t3_head = calendar._ledger.heads[1]
    genesis = datetime(2028, 1, 4, 0, 5, tzinfo=UTC)
    head = genesis + DAY
    flows = [_flow(f, d, "1", "100") for f in ("AAA", "CCC") for d in (date(2028, 1, 3), date(2028, 1, 4))]
    world = _etf_world(flows, genesis=genesis, head=head, heads={genesis + HOUR: t3_head})
    refused = E.derive_etf_decision(decision_time=genesis, roster=ROSTER, calendar=calendar, **world)
    assert refused["outcome"] == E.OUTCOME_REFUSED and refused["reason"] == K.REASON_BEYOND_COVERAGE and refused["walk"] is None
    fixed = E.fix_etf_decisions([refused], roster=ROSTER, calendar=calendar, **world)
    current = E.derive_etf_decision(decision_time=head, roster=ROSTER, calendar=calendar, **world)
    assert current["walk"]["ledger_version_id"] == "T3"
    _, days = E.read_publication_days(decision_time=head, fixed=fixed, roster=ROSTER, calendar=calendar, **world)
    assert [(day, five is None, twenty is None) for day, five, twenty in days] == [(date(2028, 1, 4), False, False), (date(2028, 1, 3), True, True)]
    empty = E.fix_etf_decisions([], roster=ROSTER, calendar=calendar, **world)
    assert E.read_publication_days(decision_time=genesis, fixed=empty, roster=ROSTER, calendar=calendar, **world) == (refused, ())


# --------------------------------------------------------------------------- #
# H. The chain source's stage-4 inputs
# --------------------------------------------------------------------------- #


from btc_predictor.research import prospective_r1_chronology as X  # noqa: E402
from btc_predictor.research import prospective_r1_composition as M  # noqa: E402
from btc_predictor.tests import test_prospective_r1_stage3 as T3S  # noqa: E402


def _stage4_world():
    """Stage 3's chain world, its plan widened to every stage-4 family, with captured rows."""

    start = T3S.DAY_START  # 2026-04-07, a Tuesday
    plan = C.build_capture_plan(
        "synthetic-stage4-chain",
        [
            *C.frozen_plan_facts(),
            C._plan_entry(C.FAMILY_FUNDING, FUNDING_ID, EIGHT_HOURS),
            C._plan_entry(C.FAMILY_OPEN_INTEREST, OI_ID, EIGHT_HOURS),
            C._plan_entry(C.FAMILY_BASIS, BASIS_ID, EIGHT_HOURS),
            C._plan_entry(C.FAMILY_PERP_VOLUME, PERP_ID, HOURLY),
            C._plan_entry(C.FAMILY_GENERIC, VIX_ID, PUBLICATION),
            C._plan_entry(C.FAMILY_GENERIC, SOPR_ID, DAILY),
            *(C._plan_entry(C.FAMILY_ETF, {"fund": f, "provider": "prov"}, PUBLICATION) for f in ("AAA", "BBB", "CCC")),
        ],
    )
    rows = []
    for k in range(6):
        stamp = start + k * 8 * HOUR
        rows.append((C.FAMILY_FUNDING, S.build_row_record(C.FAMILY_FUNDING, _funding(stamp, f"0.000{k + 1}"))))
        rows.append((C.FAMILY_OPEN_INTEREST, S.build_row_record(C.FAMILY_OPEN_INTEREST, OpenInterest(
            observation_time=stamp, **OI_ID, open_interest=Decimal(1000 + k), open_interest_unit="USD", source="fixture",
            available_at=stamp + timedelta(minutes=1), ingested_at=stamp + timedelta(minutes=1)))))
        rows.append((C.FAMILY_BASIS, S.build_row_record(C.FAMILY_BASIS, FuturesBasis(
            observation_time=stamp, exchange="deribit", symbol="BTC", instrument="BTC-26JUN26", expiry=C._parse(EXPIRY),
            basis_rate=Decimal("0.01"), annualized_basis_rate=Decimal("0.05"), provider="deribit", source="fixture",
            available_at=stamp + timedelta(minutes=1), ingested_at=stamp + timedelta(minutes=1)))))
    for h in range(46):
        stamp = start + h * HOUR
        rows.append((C.FAMILY_PERP_VOLUME, S.build_row_record(C.FAMILY_PERP_VOLUME, PerpVolume(
            observation_time=stamp, **PERP_ID, volume=Decimal("10"), volume_unit="BTC", notional_usd=Decimal("650000"),
            source="fixture", available_at=stamp + HOUR, ingested_at=stamp + HOUR))))
    rows.append((C.FAMILY_GENERIC, S.build_row_record(C.FAMILY_GENERIC, _generic(VIX_ID, start, "20"))))
    flows = [_flow(f, d, "2", "500") for f in ("AAA", "CCC") for d in (date(2026, 4, 6), date(2026, 4, 7), date(2026, 4, 8))]
    rows += [(C.FAMILY_ETF, E.build_flow_record(row)) for row in flows]
    extra = [(record, T3S._attempt(record, "s4", family=family), max(_commit(record["available_at"]), T3S.CHAIN_GENESIS)) for family, record in rows]
    world = T3S._build_world(plan, extra=extra, epoch=L.GENESIS_EPOCH)
    calendar = K.genesis_calendar()
    decisions = [T3S.CHAIN_GENESIS + k * DAY for k in range((T3S.CHAIN_HEAD - T3S.CHAIN_GENESIS).days)]
    records = [E.derive_etf_decision(decision_time=t, roster=ROSTER, calendar=calendar, **world["kwargs"]) for t in decisions]
    fixed = E.fix_etf_decisions(records, roster=ROSTER, calendar=calendar, **world["kwargs"])
    return world, calendar, E.etf_inputs(roster=ROSTER, fixed=fixed), rows


@pytest.fixture(scope="module")
def stage4_world():
    return _stage4_world()


def _source(world, calendar, etf, **changes):
    values = dict(sessions=world["sessions"], liquidation_days=world["liquidation"], etf=etf, calendar=calendar, **world["kwargs"])
    values.update(changes)
    return X.ChainInputSource(T3S.IDENTITIES, **values)


def test_the_chain_source_reads_each_stage4_family_from_its_own_evidence(stage4_world) -> None:
    world, calendar, etf, rows = stage4_world
    source = _source(world, calendar, etf)
    decision = T3S.CHAIN_HEAD
    _, shared = source.daily_inputs(decision, T3S.CONTROL)
    natives = {family: [r for f, r in rows if f == family] for family in S.FAMILIES}
    for family, name in X._STAGE4_SHARED.items():
        expected = tuple(sorted((S.row_from_record(family, r) for r in natives[family]
                                 if r["available_at"] <= decision and r["observation_time"] <= decision),
                                key=lambda row: S.primary_key(family, S.build_row_record(family, row))))
        assert getattr(shared, name) == expected, family
    assert [day.observation_date for day in shared.etf_days] == [date(2026, 4, 8), date(2026, 4, 7), date(2026, 4, 6)]
    assert shared.etf_days[0].five_day.funds == ("AAA", "CCC") and not shared.etf_days[0].five_day.complete  # warmup
    record = source.stage4_record(decision)
    assert sorted(record["selections"]) == sorted([*X._STAGE4_SHARED, C.FAMILY_GENERIC])
    generic = record["selections"][C.FAMILY_GENERIC]
    assert generic["scope_outcome"] == C.SCOPE_SELECTED and generic["row_count"] == 1
    assert record["etf_days"] == ["2026-04-08", "2026-04-07", "2026-04-06"] and len(record["fixed_etf_sha256s"]) == 2
    chronology = X.run_track_chronology(role=T3S.CONTROL, genesis_cutoff=T3S.CHAIN_GENESIS, last_decision=decision, inputs=source, config=T3S.F.CONFIG)
    assert chronology.entries[-1]["decision"]["shared_inputs_sha256"] == shared.sha256


def test_the_chain_source_reads_fixed_etf_decisions_only_once_they_rederive_from_its_evidence(stage4_world, monkeypatch) -> None:
    world, calendar, etf, rows = stage4_world
    seen = []
    real = E.verify_etf_decision

    def spy(record, **kwargs):
        seen.append(record["decision_time"])
        return real(record, **kwargs)

    monkeypatch.setattr(E, "verify_etf_decision", spy)
    source = _source(world, calendar, etf)
    source.daily_inputs(T3S.CHAIN_HEAD, T3S.CONTROL)
    source._etf_days(T3S.CHAIN_HEAD)
    assert sorted(seen) == ["2026-04-07T00:05:00Z", "2026-04-08T00:05:00Z"]  # each once
    monkeypatch.setattr(E, "verify_etf_decision", lambda record, **kwargs: (_ for _ in ()).throw(C.CaptureRefused("no")))
    with pytest.raises(X.ChronologyRefused, match="fixed etf derivation does not re-derive"):
        _source(world, calendar, etf).daily_inputs(T3S.CHAIN_HEAD, T3S.CONTROL)


def test_the_chain_source_refuses_stage4_inputs_that_do_not_follow_its_plan(stage4_world, monkeypatch) -> None:
    world, calendar, etf, rows = stage4_world
    with pytest.raises(X.ChronologyRefused, match="needs the ETF inputs"):
        _source(world, calendar, None)
    with pytest.raises(X.ChronologyRefused, match="needs the ETF inputs"):
        _source(world, None, etf)
    with pytest.raises(X.ChronologyRefused, match="closure_calendar"):
        _source(world, object(), etf)
    two = E.etf_inputs(roster=E.build_roster("two", [_fund("AAA", "2024-01-11"), _fund("CCC", "2026-03-25")]),
                       fixed=E.fix_etf_decisions([], roster=E.build_roster("two", [_fund("AAA", "2024-01-11"), _fund("CCC", "2026-03-25")]),
                                                 calendar=calendar, **world["kwargs"]))
    with pytest.raises(X.ChronologyRefused, match="not the roster's"):
        _source(world, calendar, two)
    successor = _successor_calendar(T3)
    successor.check_chain(world["kwargs"]["chain"])  # the genesis head is a prefix of the longer ledger
    # Q44's guard stays: rows at a timeframe the plan does not name never reach the composition
    source = _source(world, calendar, etf)
    real = S.select_family

    def daily_rows(family, **kwargs):
        selection = real(family, **kwargs)
        if family != C.FAMILY_PERP_VOLUME:
            return selection
        return dataclasses.replace(selection, rows=tuple(dataclasses.replace(row, timeframe="1d") for row in selection.rows))

    monkeypatch.setattr(S, "select_family", daily_rows)
    with pytest.raises(X.ChronologyRefused, match="does not name"):
        source.daily_inputs(T3S.CHAIN_HEAD, T3S.CONTROL)
    # an incomplete fixed history refuses at the decision
    monkeypatch.setattr(S, "select_family", real)
    short = E.etf_inputs(roster=ROSTER, fixed=E.fix_etf_decisions(etf.fixed.records[:1], roster=ROSTER, calendar=calendar, **world["kwargs"]))
    with pytest.raises(X.ChronologyRefused, match="omits the decision"):
        _source(world, calendar, short).daily_inputs(T3S.CHAIN_HEAD, T3S.CONTROL)


def test_the_stage4_contracts_are_sealed() -> None:
    for contract in (K.calendar_contract(), S.sql_projection_contract(), E.etf_contract()):
        assert C._check_sealed(contract, contract["schema_version"], "contract") == contract
    assert C.USABILITY_PREDICATES[C.FAMILY_ETF] == "V1_RAW_PIT_TABLE_ROW_IS_USABLE"


def test_a_record_of_another_familys_schema_declares_nothing_here_though_its_fields_coincide() -> None:
    """Funding and open interest name one venue's instrument alike, and a perp venue can
    share an OHLCV provider's name and timeframe: each record is its own schema's family,
    so neither refuses the other's scope (the census reads a declared identity only from
    a record of the family's own schema, or of none registered)."""

    stamp = datetime(2026, 4, 7, 8, tzinfo=UTC)
    shared_venue = {**FUNDING_ID}
    assert shared_venue == OI_ID
    plan = _plan("shared-venue", (C.FAMILY_FUNDING, shared_venue, EIGHT_HOURS), (C.FAMILY_OPEN_INTEREST, OI_ID, EIGHT_HOURS))
    funding = S.build_row_record(C.FAMILY_FUNDING, _funding(stamp, "0.0001"))
    oi = S.build_row_record(C.FAMILY_OPEN_INTEREST, OpenInterest(observation_time=stamp, **OI_ID, open_interest=Decimal("5"),
                                                                 open_interest_unit="USD", source="fixture", available_at=stamp, ingested_at=stamp))
    world = _world(plan, [(C.FAMILY_FUNDING, funding), (C.FAMILY_OPEN_INTEREST, oi)], genesis=G0, head=G0 + DAY)
    for family, record in ((C.FAMILY_FUNDING, funding), (C.FAMILY_OPEN_INTEREST, oi)):
        selection = S.select_family(family, decision_time=G0 + DAY, **world)
        assert selection.census.scope.outcome == C.SCOPE_SELECTED and selection.census.selected_native_sha256s == (record["record_sha256"],)
    bitfinex = next(identity["provider"] for identity in C.plan_identities(plan, C.FAMILY_OHLCV) if identity["provider"] == "bitfinex")
    perp = S.build_row_record(C.FAMILY_PERP_VOLUME, PerpVolume(
        observation_time=stamp, exchange=bitfinex, symbol="BTCF0:USTF0", timeframe="1h", volume=Decimal("1"), volume_unit="BTC",
        notional_usd=None, provider=bitfinex, source="fixture", available_at=stamp + HOUR, ingested_at=stamp + HOUR))
    assert C._declared(_attempt(C.FAMILY_PERP_VOLUME, perp), si.PersistedEvidenceResolver(records={perp["record_sha256"]: perp}),
                       C.FAMILY_OHLCV) == (None, None)
    unregistered = C._sealed({**{k: v for k, v in perp.items() if k not in ("record_sha256", "schema_version")}, "schema_version": "OTHER"})
    resolver = si.PersistedEvidenceResolver(records={unregistered["record_sha256"]: unregistered})
    assert C._declared(_attempt(C.FAMILY_PERP_VOLUME, unregistered), resolver, C.FAMILY_OHLCV)[0] == {"provider": bitfinex, "timeframe": "1h"}


# --------------------------------------------------------------------------- #
# I. The stage-4a review's findings (S4R1-1..S4R1-9) and rulings Q51-Q52
# --------------------------------------------------------------------------- #


def test_s4r1_1_a_chain_reads_only_the_ledger_epoch_its_epoch_id_names() -> None:
    """Q51: an amendment closing 2026-04-07 opens EPOCH_1; an EPOCH_0 chain keeps T2's
    endpoint, an EPOCH_1 chain takes the amendment's, and neither calendar serves the other."""

    from btc_predictor.tests.test_prospective_r1_stage1 import A1_SHA, T2_ROWS

    a1 = _release(1, version_id="A1", predecessor=L.GENESIS_VERSION_ID, definition=A1_SHA, start=date(2023, 1, 1),
                  end=date(2027, 12, 31), kind=L.KIND_AMENDMENT, epoch="EPOCH_1", supersedes=L.GENESIS_VERSION_ID)
    entries, reviews = _ledger(a1)
    tables = {A1_SHA: T2_ROWS + (_row(date(2026, 4, 7), closure_type="UNSCHEDULED_CLOSURE"),)}
    calendars = {epoch: K.closure_calendar(entries, review_records=reviews, authorized_review_sha256s=frozenset(reviews),
                                           rows=_rows_lookup(tables), epoch=epoch) for epoch in (L.GENESIS_EPOCH, "EPOCH_1")}
    decision = datetime(2026, 4, 8, 0, 5, tzinfo=UTC)
    head = calendars["EPOCH_1"]._ledger.heads[1]
    assert calendars[L.GENESIS_EPOCH].walk(_receipt(decision, head=head), decision)["endpoint"] == "2026-04-07"
    assert calendars["EPOCH_1"].walk(_receipt(decision, head=head, epoch="EPOCH_1"), decision)["endpoint"] == "2026-04-06"
    with pytest.raises(C.CaptureRefused, match="Q51"):
        calendars["EPOCH_1"].walk(_receipt(decision, head=head), decision)
    plan = _plan("epochs")
    for epoch, other in ((L.GENESIS_EPOCH, "EPOCH_1"), ("EPOCH_1", L.GENESIS_EPOCH)):
        chain = _chain(plan, {}, genesis=decision, head=decision, heads={decision: head}, epoch=epoch)
        calendars[epoch].check_chain(chain)
        with pytest.raises(C.CaptureRefused, match="Q51"):
            calendars[other].check_chain(chain)


def test_s4r1_3_an_off_session_record_before_the_window_refuses_and_never_supplies_aum(etf_world) -> None:
    flows = [dataclasses.replace(row, aum_usd=None) if row.fund == "AAA" else row for row in _flows()]
    calendar = etf_world["calendar"]
    missing = E.derive_etf_decision(decision_time=ETF_HEAD, roster=ROSTER, calendar=calendar, **_etf_world(flows))
    assert not E.result_from_record(missing["twenty_day"]).complete  # AAA has no AUM anywhere
    sunday = _flow("AAA", date(2026, 3, 8), "0", "9999")  # before the 20-session window, which starts 2026-03-10
    record = E.derive_etf_decision(decision_time=ETF_HEAD, roster=ROSTER, calendar=calendar, **_etf_world([*flows, sunday]))
    assert record["scope_outcome"] == C.SCOPE_INTEGRITY_REFUSED and record["twenty_day"] is None
    assert record["scope_reason"].startswith(f"CaptureRefused: {S.CAUSE_OFF_SCHEDULE}: ")


def test_s4r1_4_a_refusal_longer_than_the_window_keeps_the_fixed_history_before_it() -> None:
    """The epoch starts in December 2027 under T2 alone; walks reaching 2028 refuse until a
    reviewed successor is bound on 2028-02-03; the next decision's history still holds every
    December day's fixed windows."""

    calendar = _successor_calendar(T3)
    t3_head = calendar._ledger.heads[1]
    genesis = datetime(2027, 12, 1, 0, 5, tzinfo=UTC)
    switch = datetime(2028, 2, 3, 0, 5, tzinfo=UTC)
    head = switch + DAY
    days = [genesis.date() + k * DAY for k in range((head - genesis).days)]
    sessions = [d for d in days if d.weekday() < 5 and d not in {date(2027, 12, 24), date(2028, 1, 17)}]
    flows = [_flow(f, d, "1", "100") for f in ("AAA", "CCC") for d in sessions]
    world = _etf_world(flows, genesis=genesis, head=head, heads={switch: t3_head})
    decisions = [genesis + k * DAY for k in range((head - genesis).days)]
    records = [E.derive_etf_decision(decision_time=t, roster=ROSTER, calendar=calendar, **world) for t in decisions]
    refused = [r for r in records if r["outcome"] == E.OUTCOME_REFUSED]
    assert len(refused) > 20  # a refusal longer than the 20-session window
    fixed = E.fix_etf_decisions(records, roster=ROSTER, calendar=calendar, **world)
    current = E.derive_etf_decision(decision_time=head, roster=ROSTER, calendar=calendar, **world)
    _, read = E.read_publication_days(decision_time=head, fixed=fixed, roster=ROSTER, calendar=calendar, **world)
    by_day = {day: five for day, five, _ in read}
    december = [d for d in sessions if d.month == 12 and d >= date(2027, 12, 1)]
    assert all(by_day[d] is not None for d in december if E.origin(d) >= genesis)
    assert any(by_day[d] is None for d in by_day if d.year == 2028 and d < date(2028, 2, 3))
    # the epoch's first publication date is 2027-11-30, whose origin is the genesis
    assert sorted(by_day) == [d for d in [date(2027, 11, 30), *sessions] if E.origin(d) >= genesis and d <= date(2028, 2, 3)]


def test_s4r1_5_every_observable_record_of_a_planned_identity_is_judged_and_unplanned_ones_are_audited(etf_world) -> None:
    decision = datetime(2026, 4, 7, 0, 5, tzinfo=UTC)
    plan = _plan("trailing", (C.FAMILY_FUNDING, FUNDING_ID, EIGHT_HOURS))
    on = S.build_row_record(C.FAMILY_FUNDING, _funding(datetime(2026, 4, 7, tzinfo=UTC), "0.0001"))
    trailing = S.build_row_record(C.FAMILY_FUNDING, _funding(datetime(2026, 4, 7, 0, 3, tzinfo=UTC), "0.0002"))
    world = _world(plan, [(C.FAMILY_FUNDING, on, decision), (C.FAMILY_FUNDING, trailing, decision)], genesis=G0, head=decision)
    refused = S.select_family(C.FAMILY_FUNDING, decision_time=decision, **world)
    assert refused.census.scope.reason == f"CaptureRefused: {S.CAUSE_OFF_SCHEDULE}: {trailing['record_sha256']}"
    # a futures contract observed after its expiry is off its schedule
    expiry = datetime(2026, 4, 7, 8, tzinfo=UTC)
    identity = {**BASIS_ID, "expiry": C._iso(expiry)}
    late = FuturesBasis(observation_time=expiry + 8 * HOUR, exchange="deribit", symbol="BTC", instrument="BTC-26JUN26", expiry=expiry,
                        basis_rate=Decimal("0.01"), annualized_basis_rate=Decimal("0.05"), provider="deribit", source="fixture",
                        available_at=expiry + 8 * HOUR, ingested_at=expiry + 8 * HOUR)
    basis_world = _world(_plan("expired", (C.FAMILY_BASIS, identity, EIGHT_HOURS)), [(C.FAMILY_BASIS, S.build_row_record(C.FAMILY_BASIS, late))],
                         genesis=G0, head=G0 + DAY)
    expired = S.select_family(C.FAMILY_BASIS, decision_time=G0 + DAY, **basis_world)
    assert expired.census.scope.reason.startswith(f"CaptureRefused: {S.CAUSE_OFF_SCHEDULE}: ")
    # Q52: a generic type the plan does not name, under a planned record's raw key, is audited; the planned one is selected
    stamp = datetime(2026, 4, 7, tzinfo=UTC)
    macro = S.build_row_record(C.FAMILY_GENERIC, _generic(VIX_ID, stamp, "20"))
    proxy = S.build_row_record(C.FAMILY_GENERIC, dataclasses.replace(_generic(VIX_ID, stamp, "21"), series_type="market_proxy"))
    generic_world = _world(_plan("q52", (C.FAMILY_GENERIC, VIX_ID, DAILY)), [(C.FAMILY_GENERIC, macro), (C.FAMILY_GENERIC, proxy)],
                           genesis=G0, head=G0 + DAY)
    audited = S.select_family(C.FAMILY_GENERIC, decision_time=G0 + DAY, **generic_world)
    proxy_attempt = next(sha for sha, a in generic_world["attempts"].items() if a["native_record_sha256"] == proxy["record_sha256"])
    assert audited.rows == (_generic(VIX_ID, stamp, "20"),) and proxy_attempt in audited.census.out_of_scope_attempts
    # a planned fund's flow after its end session refuses; a fund the roster does not list is audited (Q7, Q52)
    calendar = etf_world["calendar"]
    after_end = _flow("BBB", date(2026, 3, 23), "1", "1")
    closed = E.derive_etf_decision(decision_time=ETF_HEAD, roster=ROSTER, calendar=calendar, **_etf_world([*_flows(), after_end]))
    assert closed["scope_reason"].startswith(f"CaptureRefused: {E.CAUSE_OUTSIDE_LIFE}: ")
    newcomer = _flow("NEW", date(2026, 4, 7), "500", "500")
    unlisted = _etf_world([*_flows(), newcomer])
    record = E.derive_etf_decision(decision_time=ETF_HEAD, roster=ROSTER, calendar=calendar, **unlisted)
    plain = E.derive_etf_decision(decision_time=ETF_HEAD, roster=ROSTER, calendar=calendar, **_etf_world(_flows()))
    assert record["scope_outcome"] == C.SCOPE_SELECTED and record["twenty_day"] == plain["twenty_day"]
    census = C.run_census(family=C.FAMILY_ETF, cutoff=ETF_HEAD, scope_arguments={"calendar": calendar, "roster": ROSTER},
                          adapter=E.ETF_ADAPTER, **unlisted)
    newcomer_attempt = next(sha for sha, a in unlisted["attempts"].items()
                            if a["native_record_sha256"] == E.build_flow_record(newcomer)["record_sha256"])
    assert newcomer_attempt in census.out_of_scope_attempts


def test_s4r1_6_an_attempt_of_a_family_the_plan_does_not_name_is_still_audited() -> None:
    stamp = datetime(2026, 4, 7, 8, tzinfo=UTC)
    perp = S.build_row_record(C.FAMILY_PERP_VOLUME, PerpVolume(
        observation_time=stamp, exchange="bitfinex", symbol="BTCF0:USTF0", timeframe="1h", volume=Decimal("1"), volume_unit="BTC",
        notional_usd=None, provider="bitfinex", source="fixture", available_at=stamp + HOUR, ingested_at=stamp + HOUR))
    mislabelled = C.build_attempt(attempt_id="mislabelled", family=C.FAMILY_FUNDING, kind=C.ATTEMPT_OBSERVATION,
                                  covered_key_ids=[C.key_id(C.FAMILY_FUNDING, FUNDING_ID, stamp)], native_record_sha256=perp["record_sha256"])
    stray = C.build_attempt(attempt_id="stray-etf", family=C.FAMILY_ETF, kind=C.ATTEMPT_FAILURE,
                            covered_key_ids=[C.key_id(C.FAMILY_ETF, {"fund": "AAA", "provider": "prov"}, stamp)],
                            stage="transport", reason="timeout")
    plan = _plan("neither")
    groups = {_commit(stamp + HOUR): [mislabelled, stray]}
    chain = _chain(plan, groups, genesis=G0, head=G0 + DAY)
    world = dict(plan=plan, chain=chain, attempts={a["record_sha256"]: a for a in groups[_commit(stamp + HOUR)]},
                 resolver=si.PersistedEvidenceResolver(records={perp["record_sha256"]: perp}))
    funding = S.select_family(C.FAMILY_FUNDING, decision_time=G0 + DAY, **world)
    assert mislabelled["record_sha256"] in funding.census.out_of_scope_attempts and funding.rows == ()
    audit = E.audit_etf(decision_time=G0 + DAY, **world)
    assert stray["record_sha256"] in audit.out_of_scope_attempts and audit.scope_keys == ()


def test_s4r1_7_a_covered_walk_near_the_coverage_start_does_not_refuse() -> None:
    calendar = K.genesis_calendar()
    decision = datetime(2023, 2, 15, 0, 5, tzinfo=UTC)
    walk = calendar.walk(_receipt(decision), decision)
    assert walk["consulted_start"] == "2023-01-18" and walk["endpoint"] == "2023-02-14"
    early = datetime(2023, 1, 20, 0, 5, tzinfo=UTC)  # its window reaches December 2022, outside T2
    with pytest.raises(K.CalendarRefused) as refused:
        calendar.walk(_receipt(early), early)
    assert refused.value.reason == K.REASON_BEYOND_COVERAGE


def test_s4r1_8_malformed_schema_metadata_is_read_as_declaring_nothing_typed() -> None:
    stamp = datetime(2026, 4, 7, 8, tzinfo=UTC)
    odd = C._sealed({"observation_time": stamp, "provider": "bitstamp", "schema_version": ["list"], "timeframe": "1h"})
    attempt = C.build_attempt(attempt_id="odd", family=C.FAMILY_OHLCV, kind=C.ATTEMPT_OBSERVATION,
                              covered_key_ids=[C.key_id(C.FAMILY_OHLCV, {"provider": "bitstamp", "timeframe": "1h"}, stamp)],
                              native_record_sha256=odd["record_sha256"])
    resolver = si.PersistedEvidenceResolver(records={odd["record_sha256"]: odd})
    assert C._declared(attempt, resolver, C.FAMILY_FUNDING)[0] is None  # no TypeError; it declares no funding identity
    assert C._declared(attempt, resolver, C.FAMILY_OHLCV) == ({"provider": "bitstamp", "timeframe": "1h"}, stamp)


# --------------------------------------------------------------------------- #
# J. Re-review 1's findings (S4R2-1..S4R2-6)
# --------------------------------------------------------------------------- #


def _amendment_calendar():
    from btc_predictor.tests.test_prospective_r1_stage1 import A1_SHA, T2_ROWS

    a1 = _release(1, version_id="A1", predecessor=L.GENESIS_VERSION_ID, definition=A1_SHA, start=date(2023, 1, 1),
                  end=date(2027, 12, 31), kind=L.KIND_AMENDMENT, epoch="EPOCH_1", supersedes=L.GENESIS_VERSION_ID)
    entries, reviews = _ledger(a1)
    tables = {A1_SHA: T2_ROWS + (_row(date(2026, 4, 7), closure_type="UNSCHEDULED_CLOSURE"),)}
    return K.closure_calendar(entries, review_records=reviews, authorized_review_sha256s=frozenset(reviews),
                              rows=_rows_lookup(tables), epoch="EPOCH_1")


def test_s4r2_1_a_capture_epoch_cannot_begin_before_its_ledger_epoch_opens() -> None:
    calendar = _amendment_calendar()
    opened = calendar._ledger.heads[1]
    genesis = datetime(2026, 4, 7, 0, 5, tzinfo=UTC)
    plan = _plan("early-epoch", (C.FAMILY_GENERIC, VIX_ID, PUBLICATION))
    early = _chain(plan, {}, genesis=genesis, head=genesis + DAY, heads={genesis: GENESIS_HEAD, genesis + HOUR: opened}, epoch="EPOCH_1")
    with pytest.raises(C.CaptureRefused, match="not open"):
        calendar.check_chain(early)
    world = dict(plan=plan, chain=early, attempts={}, resolver=si.PersistedEvidenceResolver(records={}))
    with pytest.raises(C.CaptureRefused, match="not open"):
        S.select_family(C.FAMILY_GENERIC, decision_time=genesis + DAY, calendar=calendar, **world)
    etf = dict(plan=ETF_PLAN, chain=_chain(ETF_PLAN, {}, genesis=genesis, head=genesis + DAY,
                                          heads={genesis: GENESIS_HEAD, genesis + HOUR: opened}, epoch="EPOCH_1"),
               attempts={}, resolver=si.PersistedEvidenceResolver(records={}))
    with pytest.raises(C.CaptureRefused, match="not open"):
        E.derive_etf_decision(decision_time=genesis + DAY, roster=ROSTER, calendar=calendar, **etf)
    on_time = _chain(plan, {}, genesis=genesis, head=genesis + DAY, heads={genesis: opened}, epoch="EPOCH_1")
    calendar.check_chain(on_time)  # opened at the genesis receipt: served


def test_s4r2_2_only_the_companion_modules_own_adapter_is_taken_and_every_output_is_bound() -> None:
    assert not hasattr(C, "register_companion")  # authority is the module's own path, never registration order
    assert C.companion_adapter(C.FAMILY_FUNDING) is S.ADAPTERS[C.FAMILY_FUNDING]
    assert C.companion_adapter(C.FAMILY_ETF) is E.ETF_ADAPTER and C.companion_adapter(C.FAMILY_CVD) is None
    plan = _plan("caller", (C.FAMILY_FUNDING, FUNDING_ID, EIGHT_HOURS))
    world = _world(plan, [], genesis=G0, head=G0 + DAY)
    caller = dataclasses.replace(S.ADAPTERS[C.FAMILY_FUNDING],
                                 run_scope=lambda *a, **k: C.ScopeResult(C.SCOPE_SELECTED, None, (), ("caller-output",), ()))
    common = dict(family=C.FAMILY_FUNDING, cutoff=G0 + DAY, scope_arguments={}, **world)
    with pytest.raises(C.CaptureRefused, match="companion module's own adapter"):
        C.run_census(adapter=caller, **common)
    with _registered(caller), pytest.raises(C.CaptureRefused, match="not the named native record's own"):
        C.run_census(adapter=caller, **common)  # no record selected, one output: refused before any loop


def test_s4r2_3_a_historical_venue_disagreement_is_unsettled_and_never_refuses_a_later_window() -> None:
    disagreement = date(2028, 1, 10)
    t5_sha = "5" * 64
    t5 = _release(1, version_id="T5", predecessor=L.GENESIS_VERSION_ID, definition=t5_sha, start=date(2023, 1, 1),
                  end=date(2028, 12, 31), kind=L.KIND_EXTENSION, epoch=L.GENESIS_EPOCH)
    rows = L.genesis_rows(L.GENESIS_DEFINITION_SHA256, date(2023, 1, 1), date(2027, 12, 31)) + ROWS_2028 + (_row(disagreement, agreement="VENUE_DISAGREEMENT"),)
    calendar = _successor_calendar(t5, tables={t5_sha: rows})
    head = calendar._ledger.heads[1]
    genesis = datetime(2028, 1, 4, 0, 5, tzinfo=UTC)
    decision = datetime(2028, 3, 1, 0, 5, tzinfo=UTC)
    days = [date(2028, 1, 3) + k * DAY for k in range((decision.date() - date(2028, 1, 3)).days)]
    dates = [d for d in days if d.weekday() < 5 and d not in {date(2028, 1, 17)}]  # the disagreement day's flows too
    flows = [_flow(f, d, "1", "10") for f in ("AAA", "CCC") for d in dates]
    world = _etf_world(flows, genesis=genesis, head=decision, heads={genesis: head})
    inside = E.derive_etf_decision(decision_time=datetime(2028, 1, 12, 0, 5, tzinfo=UTC), roster=ROSTER, calendar=calendar, **world)
    assert inside["outcome"] == E.OUTCOME_REFUSED and inside["reason"] == K.REASON_VENUE_DISAGREEMENT  # inside a window: refused
    record = E.derive_etf_decision(decision_time=decision, roster=ROSTER, calendar=calendar, **world)
    assert record["outcome"] == E.OUTCOME_DERIVED and record["scope_outcome"] == C.SCOPE_SELECTED
    walk = record["walk"]
    assert K.history_unsettled(walk) == (disagreement,) and disagreement not in K.history_sessions(walk)
    census = C.run_census(family=C.FAMILY_ETF, cutoff=decision, adapter=E.ETF_ADAPTER, scope_arguments={"calendar": calendar, "roster": ROSTER}, **world)
    on_the_day = {sha for sha, a in world["attempts"].items()
                  if world["resolver"].records[a["native_record_sha256"]]["observation_date"] == disagreement}
    assert on_the_day and on_the_day <= set(census.out_of_scope_attempts)  # Q53: audited, never used
    twenty = E.result_from_record(record["twenty_day"])
    owner = flow_owner.etf_flow_window(flows, as_of=decision, window_days=20, funds=twenty.funds,
                                       market_holidays={date(2028, 1, 17)}, end_date=date(2028, 2, 29),  # the successor's closures
                                       feature_id=flow_owner.TWENTY_DAY_ETF_FLOW_FEATURE_ID,
                                       normalized_feature_id=flow_owner.TWENTY_DAY_ETF_NORM_FEATURE_ID)
    assert twenty.complete and twenty == owner


def test_s4r2_4_a_decision_before_the_coverage_refuses_typed_and_is_fixed_as_refused() -> None:
    decision = datetime(2023, 1, 1, 0, 5, tzinfo=UTC)
    with pytest.raises(K.CalendarRefused) as refused:
        K.genesis_calendar().walk(_receipt(decision), decision)
    assert refused.value.reason == K.REASON_BEYOND_COVERAGE
    world = _etf_world([], genesis=decision, head=decision)
    record = E.derive_etf_decision(decision_time=decision, roster=ROSTER, calendar=K.genesis_calendar(), **world)
    assert record["outcome"] == E.OUTCOME_REFUSED and record["reason"] == K.REASON_BEYOND_COVERAGE
    assert record["scope_outcome"] == C.SCOPE_MISSING_INPUT
    fixed = E.fix_etf_decisions([record], roster=ROSTER, calendar=K.genesis_calendar(), **world)
    assert [r["record_sha256"] for r in fixed.records] == [record["record_sha256"]]


def test_s4r2_5_a_calendar_refusal_still_audits_every_attempt() -> None:
    genesis = datetime(2028, 1, 10, 0, 5, tzinfo=UTC)
    calendar = K.genesis_calendar()
    newcomer = _flow("NEW", date(2028, 1, 7), "1", "1")
    world = _etf_world([newcomer, _flow("AAA", date(2028, 1, 7), "1", "1")], genesis=genesis, head=genesis)
    record = E.derive_etf_decision(decision_time=genesis, roster=ROSTER, calendar=calendar, **world)
    assert record["outcome"] == E.OUTCOME_REFUSED and record["census_sha256"] is not None
    audit = C.run_census(family=C.FAMILY_ETF, cutoff=genesis, adapter=E.ETF_ADAPTER,
                         scope_arguments={"calendar": calendar, "roster": ROSTER}, **world)  # the adapter's own refusal
    assert audit.as_record()["record_sha256"] == record["census_sha256"] and audit.scope_keys == ()
    assert audit.scope.outcome == C.SCOPE_MISSING_INPUT and audit.scope.reason.startswith(f"{K.REASON_BEYOND_COVERAGE}: ")
    assert set(world["attempts"]) <= set(audit.out_of_scope_attempts)  # the unlisted fund's and the planned fund's alike
    plan = _plan("vix-2028", (C.FAMILY_GENERIC, VIX_ID, PUBLICATION))
    sopr = S.build_row_record(C.FAMILY_GENERIC, _generic(SOPR_ID, datetime(2028, 1, 7, tzinfo=UTC), "1"))
    generic_world = _world(plan, [(C.FAMILY_GENERIC, sopr)], genesis=genesis, head=genesis)
    selection = S.select_family(C.FAMILY_GENERIC, decision_time=genesis, calendar=calendar, **generic_world)
    assert selection.refusal == K.REASON_BEYOND_COVERAGE and selection.census.scope.outcome == C.SCOPE_MISSING_INPUT
    assert set(generic_world["attempts"]) <= set(selection.census.out_of_scope_attempts)


def test_s4r2_6_the_history_reader_derives_the_decisions_own_windows() -> None:
    assert not hasattr(E, "publication_days")  # no public reader takes a supplied current record
    import inspect

    assert "current" not in inspect.signature(E.read_publication_days).parameters


# --------------------------------------------------------------------------- #
# K. Re-review 2's findings (S4R3-1..S4R3-5) and ruling Q53
# --------------------------------------------------------------------------- #


def test_s4r3_1_the_census_itself_refuses_a_chain_whose_epoch_opens_late() -> None:
    calendar = _amendment_calendar()
    opened = calendar._ledger.heads[1]
    genesis = datetime(2026, 4, 8, 0, 5, tzinfo=UTC)
    plan = _plan("late-epoch", (C.FAMILY_GENERIC, VIX_ID, PUBLICATION))
    vix = S.build_row_record(C.FAMILY_GENERIC, _generic(VIX_ID, datetime(2026, 4, 7, tzinfo=UTC), "20"))
    heads = {genesis: GENESIS_HEAD, genesis + HOUR: opened}
    world = _world(plan, [(C.FAMILY_GENERIC, vix, genesis)], genesis=genesis, head=genesis + DAY, heads=heads)
    world["chain"] = _chain(plan, {genesis: list(world["attempts"].values())}, genesis=genesis, head=genesis + DAY, heads=heads, epoch="EPOCH_1")
    with pytest.raises(C.CaptureRefused, match="not open"):
        C.run_census(family=C.FAMILY_GENERIC, cutoff=genesis + DAY, adapter=S.ADAPTERS[C.FAMILY_GENERIC],
                     scope_arguments={"calendar": calendar}, **world)
    etf = dict(plan=ETF_PLAN, chain=_chain(ETF_PLAN, {}, genesis=genesis, head=genesis + DAY, heads=heads, epoch="EPOCH_1"),
               attempts={}, resolver=si.PersistedEvidenceResolver(records={}))
    with pytest.raises(C.CaptureRefused, match="not open"):
        C.run_census(family=C.FAMILY_ETF, cutoff=genesis + DAY, adapter=E.ETF_ADAPTER,
                     scope_arguments={"calendar": calendar, "roster": ROSTER}, **etf)


def test_s4r3_2_no_caller_can_declare_a_calendar_refusal() -> None:
    plan = _plan("no-refusal", (C.FAMILY_FUNDING, FUNDING_ID, EIGHT_HOURS))
    record = S.build_row_record(C.FAMILY_FUNDING, _funding(datetime(2026, 4, 7, tzinfo=UTC), "0.0001"))
    world = _world(plan, [(C.FAMILY_FUNDING, record)], genesis=G0, head=G0 + DAY)
    assert S.select_family(C.FAMILY_FUNDING, decision_time=G0 + DAY, **world).rows == (_funding(datetime(2026, 4, 7, tzinfo=UTC), "0.0001"),)
    for adapter, arguments in ((S.ADAPTERS[C.FAMILY_FUNDING], {}), (E.ETF_ADAPTER, {"roster": ROSTER, "calendar": K.genesis_calendar()})):
        with pytest.raises(C.CaptureRefused, match="do not fit"):
            C.run_census(family=adapter.family, cutoff=G0 + DAY, adapter=adapter,
                         scope_arguments={**arguments, "refusal": K.REASON_BEYOND_COVERAGE},
                         **(world if adapter.family == C.FAMILY_FUNDING else {**world, "plan": plan}))


def _disagreement_world(flows, decision, *, plan=ETF_PLAN, captured=None):
    disagreement = date(2028, 1, 10)
    t5_sha = "5" * 64
    t5 = _release(1, version_id="T5", predecessor=L.GENESIS_VERSION_ID, definition=t5_sha, start=date(2023, 1, 1),
                  end=date(2028, 12, 31), kind=L.KIND_EXTENSION, epoch=L.GENESIS_EPOCH)
    rows = L.genesis_rows(L.GENESIS_DEFINITION_SHA256, date(2023, 1, 1), date(2027, 12, 31)) + ROWS_2028 + (_row(disagreement, agreement="VENUE_DISAGREEMENT"),)
    calendar = _successor_calendar(t5, tables={t5_sha: rows})
    genesis = datetime(2028, 1, 4, 0, 5, tzinfo=UTC)
    heads = {genesis: calendar._ledger.heads[1]}
    if captured is not None:
        return calendar, _world(plan, captured, genesis=genesis, head=decision, heads=heads)
    return calendar, _etf_world(flows, plan=plan, genesis=genesis, head=decision, heads=heads)


def test_s4r3_3_q53_an_unsettled_dates_record_supplies_no_aum() -> None:
    decision = datetime(2028, 3, 1, 0, 5, tzinfo=UTC)
    days = [date(2028, 1, 3) + k * DAY for k in range((decision.date() - date(2028, 1, 3)).days)]
    sessions = [d for d in days if d.weekday() < 5 and d not in {date(2028, 1, 10), date(2028, 1, 17)}]
    flows = [_flow(f, d, "1", None if f == "AAA" else "10") for f in ("AAA", "CCC") for d in sessions]
    calendar, world = _disagreement_world(flows, decision)
    without = E.derive_etf_decision(decision_time=decision, roster=ROSTER, calendar=calendar, **world)
    assert not E.result_from_record(without["twenty_day"]).complete  # AAA has no AUM on any settled session
    unsettled_aum = _flow("AAA", date(2028, 1, 10), "0", "9999")
    calendar, world = _disagreement_world([*flows, unsettled_aum], decision)
    record = E.derive_etf_decision(decision_time=decision, roster=ROSTER, calendar=calendar, **world)
    twenty = E.result_from_record(record["twenty_day"])
    assert not twenty.complete and E.REASON_AUM_MISSING in twenty.reason_codes and record["twenty_day"] == without["twenty_day"]
    census = C.run_census(family=C.FAMILY_ETF, cutoff=decision, adapter=E.ETF_ADAPTER, scope_arguments={"calendar": calendar, "roster": ROSTER}, **world)
    sha = E.build_flow_record(unsettled_aum)["record_sha256"]
    attempt = next(a for a, att in world["attempts"].items() if att["native_record_sha256"] == sha)
    assert attempt in census.out_of_scope_attempts and sha not in census.selected_native_sha256s


def test_s4r3_4_a_publication_day_series_never_selects_an_unsettled_dates_row() -> None:
    decision = datetime(2028, 1, 12, 0, 5, tzinfo=UTC)
    plan = _plan("vix-unsettled", (C.FAMILY_GENERIC, VIX_ID, PUBLICATION))
    rows = [_generic(VIX_ID, datetime(2028, 1, day, tzinfo=UTC), "20") for day in (4, 10, 11)]
    records = [S.build_row_record(C.FAMILY_GENERIC, row) for row in rows]
    calendar, world = _disagreement_world(None, decision, plan=plan, captured=[(C.FAMILY_GENERIC, r) for r in records])
    selection = S.select_family(C.FAMILY_GENERIC, decision_time=decision, calendar=calendar, **world)
    assert selection.census.scope.outcome == C.SCOPE_SELECTED and selection.rows == (rows[0], rows[2])
    assert C.key_id(C.FAMILY_GENERIC, VIX_ID, datetime(2028, 1, 10, tzinfo=UTC)) not in selection.census.scope_keys
    attempt = next(a for a, att in world["attempts"].items() if att["native_record_sha256"] == records[1]["record_sha256"])
    assert attempt in selection.census.out_of_scope_attempts and records[1]["record_sha256"] not in selection.census.selected_native_sha256s


def test_s4r3_5_the_public_reader_rederives_every_fixed_record_from_its_own_evidence(etf_world) -> None:
    world, calendar = etf_world["world"], etf_world["calendar"]
    dropped = next(sha for sha, record in world["resolver"].records.items()
                   if record.get("fund") == "AAA" and record.get("observation_date") == date(2026, 3, 9))
    short = {**world, "resolver": si.PersistedEvidenceResolver(records={k: v for k, v in world["resolver"].records.items() if k != dropped})}
    decisions = [ETF_GENESIS + k * DAY for k in range((ETF_HEAD - ETF_GENESIS).days)]
    records = [E.derive_etf_decision(decision_time=t, roster=ROSTER, calendar=calendar, **short) for t in decisions]
    fixed = E.fix_etf_decisions(records, roster=ROSTER, calendar=calendar, **short)
    E.read_publication_days(decision_time=ETF_HEAD, fixed=fixed, roster=ROSTER, calendar=calendar, **short)  # its own evidence
    with pytest.raises(C.CaptureRefused, match="does not reproduce"):
        E.read_publication_days(decision_time=ETF_HEAD, fixed=fixed, roster=ROSTER, calendar=calendar, **world)


# --------------------------------------------------------------------------- #
# L. Re-review 3's findings (S4R4-1..S4R4-4): Q53 per identity, by date, whatever is claimed
# --------------------------------------------------------------------------- #


def test_s4r4_1_an_unsettled_dates_record_stays_outside_whatever_key_it_claims() -> None:
    decision = datetime(2028, 3, 1, 0, 5, tzinfo=UTC)
    days = [date(2028, 1, 3) + k * DAY for k in range((decision.date() - date(2028, 1, 3)).days)]
    sessions = [d for d in days if d.weekday() < 5 and d not in {date(2028, 1, 10), date(2028, 1, 17)}]
    flows = [_flow(f, d, "1", "10") for f in ("AAA", "CCC") for d in sessions]
    on_the_day = E.build_flow_record(_flow("AAA", date(2028, 1, 10), "5", "50"))
    settled_key = C.key_id(C.FAMILY_ETF, {"fund": "AAA", "provider": "prov"}, datetime(2028, 2, 29, tzinfo=UTC))
    claim = C.build_attempt(attempt_id="claims-a-settled-key", family=C.FAMILY_ETF, kind=C.ATTEMPT_OBSERVATION,
                            covered_key_ids=[settled_key], native_record_sha256=on_the_day["record_sha256"])
    calendar, world = _disagreement_world(flows, decision)
    plain = E.derive_etf_decision(decision_time=decision, roster=ROSTER, calendar=calendar, **world)
    attempts = {**world["attempts"], claim["record_sha256"]: claim}
    groups = {}
    for sha, attempt in attempts.items():
        native = {**world["resolver"].records, on_the_day["record_sha256"]: on_the_day}[attempt["native_record_sha256"]]
        groups.setdefault(max(_commit(native["available_at"]), datetime(2028, 1, 4, 0, 5, tzinfo=UTC)), []).append(attempt)
    world = {**world, "attempts": attempts, "resolver": si.PersistedEvidenceResolver(records={**world["resolver"].records, on_the_day["record_sha256"]: on_the_day}),
             "chain": _chain(ETF_PLAN, groups, genesis=datetime(2028, 1, 4, 0, 5, tzinfo=UTC), head=decision,
                             heads={datetime(2028, 1, 4, 0, 5, tzinfo=UTC): calendar._ledger.heads[1]})}
    record = E.derive_etf_decision(decision_time=decision, roster=ROSTER, calendar=calendar, **world)
    assert record["scope_outcome"] == C.SCOPE_SELECTED and record["twenty_day"] == plain["twenty_day"]
    assert E.result_from_record(record["twenty_day"]).complete
    census = C.run_census(family=C.FAMILY_ETF, cutoff=decision, adapter=E.ETF_ADAPTER, scope_arguments={"calendar": calendar, "roster": ROSTER}, **world)
    assert claim["record_sha256"] in census.out_of_scope_attempts and claim["record_sha256"] in census.key_mismatch_attempts


def test_s4r4_2_an_interval_series_keeps_its_own_schedule_beside_a_publication_day_series() -> None:
    decision = datetime(2028, 1, 12, 0, 5, tzinfo=UTC)
    sopr_midnight = S.build_row_record(C.FAMILY_GENERIC, _generic(SOPR_ID, datetime(2028, 1, 10, tzinfo=UTC), "1"))
    mixed = _plan("mixed", (C.FAMILY_GENERIC, VIX_ID, PUBLICATION), (C.FAMILY_GENERIC, SOPR_ID, DAILY))
    calendar, world = _disagreement_world(None, decision, plan=mixed, captured=[(C.FAMILY_GENERIC, sopr_midnight)])
    selection = S.select_family(C.FAMILY_GENERIC, decision_time=decision, calendar=calendar, **world)
    assert selection.census.scope.outcome == C.SCOPE_SELECTED
    assert selection.census.selected_native_sha256s == (sopr_midnight["record_sha256"],)  # the interval's own midnight key
    assert C.key_id(C.FAMILY_GENERIC, SOPR_ID, datetime(2028, 1, 10, tzinfo=UTC)) in selection.census.scope_keys
    shifted = _plan("mixed-shifted", (C.FAMILY_GENERIC, VIX_ID, PUBLICATION),
                    (C.FAMILY_GENERIC, SOPR_ID, {"kind": C.SCHEDULE_INTERVAL, "period_seconds": 86400, "phase_seconds": 3600}))
    calendar, world = _disagreement_world(None, decision, plan=shifted, captured=[(C.FAMILY_GENERIC, sopr_midnight)])
    refused = S.select_family(C.FAMILY_GENERIC, decision_time=decision, calendar=calendar, **world)
    assert refused.census.scope.reason == f"CaptureRefused: {S.CAUSE_OFF_SCHEDULE}: {sopr_midnight['record_sha256']}"


def test_s4r4_3_every_record_on_an_unsettled_publication_date_is_outside_whatever_its_time() -> None:
    decision = datetime(2028, 1, 12, 0, 5, tzinfo=UTC)
    plan = _plan("vix-one-am", (C.FAMILY_GENERIC, VIX_ID, PUBLICATION))
    one_am = S.build_row_record(C.FAMILY_GENERIC, _generic(VIX_ID, datetime(2028, 1, 10, 1, tzinfo=UTC), "21"))
    settled = S.build_row_record(C.FAMILY_GENERIC, _generic(VIX_ID, datetime(2028, 1, 11, tzinfo=UTC), "22"))
    calendar, world = _disagreement_world(None, decision, plan=plan, captured=[(C.FAMILY_GENERIC, one_am), (C.FAMILY_GENERIC, settled)])
    selection = S.select_family(C.FAMILY_GENERIC, decision_time=decision, calendar=calendar, **world)
    assert selection.census.scope.outcome == C.SCOPE_SELECTED and selection.census.selected_native_sha256s == (settled["record_sha256"],)
    attempt = next(a for a, att in world["attempts"].items() if att["native_record_sha256"] == one_am["record_sha256"])
    assert attempt in selection.census.out_of_scope_attempts
    off_hour = S.build_row_record(C.FAMILY_GENERIC, _generic(VIX_ID, datetime(2028, 1, 11, 1, tzinfo=UTC), "23"))
    calendar, world = _disagreement_world(None, decision, plan=plan, captured=[(C.FAMILY_GENERIC, off_hour)])
    refused = S.select_family(C.FAMILY_GENERIC, decision_time=decision, calendar=calendar, **world)
    assert refused.census.scope.reason == f"CaptureRefused: {S.CAUSE_OFF_SCHEDULE}: {off_hour['record_sha256']}"  # a settled date


def test_s4r4_4_the_public_reader_refuses_an_unminted_store_typed(etf_world) -> None:
    for fixed in (None, object()):
        with pytest.raises(C.CaptureRefused, match="fix_etf_decisions"):
            E.read_publication_days(decision_time=ETF_HEAD, fixed=fixed, roster=ROSTER, calendar=etf_world["calendar"], **etf_world["world"])


def test_s4r5_1_the_epochs_first_partial_date_is_consulted_and_its_unsettled_record_audited() -> None:
    """A genesis at 08:05 on the unsettled 2028-01-10: a VIX record at 08:00 that day is in the
    epoch and is audited out of scope (Q53); the settled 2028-01-11 record is selected."""

    disagreement = date(2028, 1, 10)
    t5_sha = "5" * 64
    t5 = _release(1, version_id="T5", predecessor=L.GENESIS_VERSION_ID, definition=t5_sha, start=date(2023, 1, 1),
                  end=date(2028, 12, 31), kind=L.KIND_EXTENSION, epoch=L.GENESIS_EPOCH)
    rows = L.genesis_rows(L.GENESIS_DEFINITION_SHA256, date(2023, 1, 1), date(2027, 12, 31)) + ROWS_2028 + (_row(disagreement, agreement="VENUE_DISAGREEMENT"),)
    calendar = _successor_calendar(t5, tables={t5_sha: rows})
    genesis = datetime(2028, 1, 10, 8, 5, tzinfo=UTC)
    decision = datetime(2028, 1, 12, 0, 5, tzinfo=UTC)
    plan = _plan("partial-first-date", (C.FAMILY_GENERIC, VIX_ID, PUBLICATION))
    first_day = S.build_row_record(C.FAMILY_GENERIC, _generic(VIX_ID, datetime(2028, 1, 10, 8, tzinfo=UTC), "20", available=genesis))
    settled = S.build_row_record(C.FAMILY_GENERIC, _generic(VIX_ID, datetime(2028, 1, 11, tzinfo=UTC), "21"))
    assert C.instant_in_epoch(first_day["observation_time"], genesis)
    world = _world(plan, [(C.FAMILY_GENERIC, first_day, genesis), (C.FAMILY_GENERIC, settled)], genesis=genesis, head=decision,
                   heads={genesis: calendar._ledger.heads[1]})
    selection = S.select_family(C.FAMILY_GENERIC, decision_time=decision, calendar=calendar, **world)
    assert selection.census.scope.outcome == C.SCOPE_SELECTED and selection.census.selected_native_sha256s == (settled["record_sha256"],)
    attempt = next(a for a, att in world["attempts"].items() if att["native_record_sha256"] == first_day["record_sha256"])
    assert attempt in selection.census.out_of_scope_attempts
    keys = {C.key_id(C.FAMILY_GENERIC, VIX_ID, datetime(2028, 1, day, tzinfo=UTC)) for day in (11, 12)}
    assert set(selection.census.scope_keys) == keys  # the first partial date's midnight is before the epoch


def test_s4r6_1_an_empty_partial_first_date_adds_no_coverage_dependence() -> None:
    """A genesis at 2023-01-01 00:05: the epoch's lower bound falls on 2022-12-31, before T2.
    With no record on that date the covered VIX scope selects; a record of the epoch on it
    still refuses, typed, with its audit."""

    genesis = datetime(2023, 1, 1, 0, 5, tzinfo=UTC)
    decision = datetime(2023, 1, 4, 0, 5, tzinfo=UTC)
    plan = _plan("vix-2023", (C.FAMILY_GENERIC, VIX_ID, PUBLICATION))
    covered = S.build_row_record(C.FAMILY_GENERIC, _generic(VIX_ID, datetime(2023, 1, 3, tzinfo=UTC), "20"))
    world = _world(plan, [(C.FAMILY_GENERIC, covered)], genesis=genesis, head=decision)
    selection = S.select_family(C.FAMILY_GENERIC, decision_time=decision, calendar=K.genesis_calendar(), **world)
    assert selection.census.scope.outcome == C.SCOPE_SELECTED and selection.refusal is None
    assert selection.rows == (_generic(VIX_ID, datetime(2023, 1, 3, tzinfo=UTC), "20"),)
    assert set(selection.census.scope_keys) == {C.key_id(C.FAMILY_GENERIC, VIX_ID, datetime(2023, 1, d, tzinfo=UTC)) for d in (3, 4)}
    late_evening = S.build_row_record(C.FAMILY_GENERIC, _generic(VIX_ID, datetime(2022, 12, 31, 23, 30, tzinfo=UTC), "19", available=genesis))
    assert C.instant_in_epoch(late_evening["observation_time"], genesis)
    world = _world(plan, [(C.FAMILY_GENERIC, covered), (C.FAMILY_GENERIC, late_evening, genesis)], genesis=genesis, head=decision)
    refused = S.select_family(C.FAMILY_GENERIC, decision_time=decision, calendar=K.genesis_calendar(), **world)
    assert refused.refusal == K.REASON_BEYOND_COVERAGE and refused.census.scope.outcome == C.SCOPE_MISSING_INPUT
    assert set(world["attempts"]) <= set(refused.census.out_of_scope_attempts)


def test_s4r7_1_a_future_record_on_the_partial_date_never_widens_the_consultation() -> None:
    """Genesis and decision at 2022-12-31 08:05: a VIX record dated 09:00, committed now, lies
    after the decision; it is audited out of scope and the valid SOPR hour is selected."""

    genesis = decision = datetime(2022, 12, 31, 8, 5, tzinfo=UTC)
    hourly_sopr = {"kind": C.SCHEDULE_INTERVAL, "period_seconds": 3600, "phase_seconds": 0}
    plan = _plan("future-partial", (C.FAMILY_GENERIC, VIX_ID, PUBLICATION), (C.FAMILY_GENERIC, SOPR_ID, hourly_sopr))
    sopr = S.build_row_record(C.FAMILY_GENERIC, _generic(SOPR_ID, datetime(2022, 12, 31, 8, tzinfo=UTC), "1", available=decision))
    future = S.build_row_record(C.FAMILY_GENERIC, _generic(VIX_ID, datetime(2022, 12, 31, 9, tzinfo=UTC), "20",
                                                           available=datetime(2022, 12, 31, 9, tzinfo=UTC)))
    world = _world(plan, [(C.FAMILY_GENERIC, sopr, decision), (C.FAMILY_GENERIC, future, decision)], genesis=genesis, head=decision)
    selection = S.select_family(C.FAMILY_GENERIC, decision_time=decision, calendar=K.genesis_calendar(), **world)
    assert selection.census.scope.outcome == C.SCOPE_SELECTED and selection.refusal is None
    assert selection.census.selected_native_sha256s == (sopr["record_sha256"],)
    attempt = next(a for a, att in world["attempts"].items() if att["native_record_sha256"] == future["record_sha256"])
    assert attempt in selection.census.out_of_scope_attempts


def test_an_epoch_beginning_at_the_coverage_start_walks_without_its_uncovered_weekend() -> None:
    """A genesis at 2023-01-01 00:05: the epoch's first publication date is 2022-12-31, a
    Saturday before T2, never a session and needing no table. A walk T2 covers succeeds; a
    window reaching an uncovered weekday still refuses."""

    genesis = datetime(2023, 1, 1, 0, 5, tzinfo=UTC)
    decision = datetime(2023, 2, 15, 0, 5, tzinfo=UTC)
    walk = K.genesis_calendar().walk(_receipt(decision, genesis=genesis), decision)
    assert walk["history_from"] == "2022-12-31" and walk["consulted_start"] == "2023-01-01"
    assert K.history_sessions(walk)[0] == date(2023, 1, 3)  # 2023-01-02 is T2's New Year closure
    early = datetime(2023, 1, 20, 0, 5, tzinfo=UTC)
    with pytest.raises(K.CalendarRefused):
        K.genesis_calendar().walk(_receipt(early, genesis=genesis), early)
    weekday_genesis = datetime(2022, 12, 31, 0, 5, tzinfo=UTC)  # first date 2022-12-30, a Friday before T2
    with pytest.raises(K.CalendarRefused) as refused:
        K.genesis_calendar().walk(_receipt(decision, genesis=weekday_genesis), decision)
    assert refused.value.reason == K.REASON_BEYOND_COVERAGE
