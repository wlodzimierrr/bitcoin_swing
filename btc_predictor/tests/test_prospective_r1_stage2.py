"""POSTP1-001V2R1 stage 2: canonical-bar origins, the edge rule and the liquidation path.

Deterministic and offline. OHLCV hours are the owner's ``OhlcvBar``; liquidation
evidence is built with V1's own stream fixtures. Each derived result is compared
with the owner or V1 function run directly on the same inputs.
"""

from __future__ import annotations

import dataclasses
import json
import random
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest

from btc_predictor.data.ohlcv import OhlcvBar, build_canonical_market_bars
from btc_predictor.features import volatility
from btc_predictor.research import prospective_integration_corpus as v1
from btc_predictor.research import prospective_r1_bars as B
from btc_predictor.research import prospective_r1_capture as C
from btc_predictor.research import prospective_r1_ledger as L
from btc_predictor.research import prospective_r1_liquidation as Q
from btc_predictor.research import prospective_source_integrity as si
from btc_predictor.tests.test_prospective_integration_corpus import _event, _stream_interval

PLAN = C.build_capture_plan("synthetic-stage2-plan", C.frozen_plan_facts())
LEDGER_HEAD = L.ledger_head([L.genesis_release()[2]])
EPOCH = "synthetic-epoch-stage2"
HOUR = timedelta(hours=1)
DELAY = v1.DECISION_DELAY
PROVIDERS = tuple(identity["provider"] for identity in C.plan_identities(PLAN, C.FAMILY_OHLCV))


def _chain(groups: dict[datetime, list], *, genesis: datetime, head: datetime) -> C.VerifiedReceiptChain:
    """Hourly receipts from genesis to head; ``groups`` maps a cutoff to what it commits."""

    receipts, previous, cutoff = [], None, genesis
    while cutoff <= head:
        receipt = C.build_receipt(
            epoch_id=EPOCH,
            capture_plan_sha256=PLAN["record_sha256"],
            sequence=len(receipts),
            cutoff=cutoff,
            previous_receipt_sha256=previous,
            attempt_sha256s=[a["record_sha256"] for a in groups.get(cutoff, [])],
            ledger_head_sha256=LEDGER_HEAD,
        )
        receipts.append(receipt)
        previous = receipt["record_sha256"]
        cutoff += HOUR
    placed = {C._parse(r["cutoff"]) for r in receipts}
    assert set(groups) <= placed, "an attempt group falls outside the chain"
    return C.verify_receipt_chain(
        receipts,
        authorized_head_sha256=previous,
        epoch_id=EPOCH,
        capture_plan_sha256=PLAN["record_sha256"],
        genesis_cutoff=genesis,
    )


def _attempt(record, tag: str, *, family: str, key: str | None = None):
    if key is None:
        identity = {field: record[field] for field in C.IDENTITY_FIELDS[family]}
        key = C.key_id(family, identity, record["observation_time"])
    return C.build_attempt(attempt_id=f"{family}-{tag}-{record['record_sha256'][:12]}", family=family,
                           kind=C.ATTEMPT_OBSERVATION, covered_key_ids=[key],
                           native_record_sha256=record["record_sha256"])


def _by_sha(attempt_groups) -> dict[str, dict]:
    return {a["record_sha256"]: a for group in attempt_groups.values() for a in group}


# --------------------------------------------------------------------------- #
# The hourly OHLCV record
# --------------------------------------------------------------------------- #


def _bar(provider: str, stamp: datetime, close: str, *, ingested=timedelta(minutes=1), open_=None,
         high=None, low=None) -> OhlcvBar:
    price = Decimal(close)
    return OhlcvBar(
        timestamp=stamp, exchange=f"{provider}-venue", symbol="BTC/USD", timeframe="1h",
        open=Decimal(open_) if open_ else price, high=Decimal(high) if high else price + 2,
        low=Decimal(low) if low else price - 2, close=price, volume=Decimal("1.5"),
        provider=provider, ingested_at=stamp + HOUR + ingested,
    )


def test_an_ohlcv_hour_restates_v1s_point_in_time_rule() -> None:
    stamp = datetime(2026, 4, 7, 3, tzinfo=UTC)
    on_time = B.build_ohlcv_hour(_bar(PROVIDERS[0], stamp, "100"))
    assert on_time["available_at"] == stamp + HOUR + timedelta(minutes=1)
    early = B.build_ohlcv_hour(_bar(PROVIDERS[0], stamp, "100", ingested=-timedelta(minutes=30)))
    assert early["available_at"] == stamp + HOUR  # the bar's close bounds it, not an early ingestion
    resolver = si.PersistedEvidenceResolver(records={on_time["record_sha256"]: on_time})
    assert B.replay_ohlcv_hour(on_time["record_sha256"], resolver) == on_time
    tampered = L._sealed({**{k: v for k, v in on_time.items() if k != "record_sha256"},
                          "available_at": stamp + HOUR})
    resolver = si.PersistedEvidenceResolver(records={tampered["record_sha256"]: tampered})
    with pytest.raises(C.CaptureRefused, match="normalized owner bar"):
        B.replay_ohlcv_hour(tampered["record_sha256"], resolver)


@pytest.mark.parametrize("change", ["off_hour", "daily", "float", "nan", "empty_provider"])
def test_an_invalid_ohlcv_bar_is_refused_at_capture(change: str) -> None:
    stamp = datetime(2026, 4, 7, 3, tzinfo=UTC)
    bar = _bar(PROVIDERS[0], stamp, "100")
    fields = bar.as_record()
    if change == "off_hour":
        fields["timestamp"] = stamp + timedelta(minutes=30)
    elif change == "daily":
        fields["timeframe"] = "1d"
    elif change == "float":
        fields["close"] = 100.0
    elif change == "nan":
        fields["close"] = Decimal("NaN")
    else:
        fields["provider"] = ""
    with pytest.raises(C.CaptureRefused):
        B.build_ohlcv_hour(OhlcvBar(**fields))


# --------------------------------------------------------------------------- #
# Session origins (R2-5, Q12, Q19)
# --------------------------------------------------------------------------- #

DAY_START = datetime(2026, 4, 7, tzinfo=UTC)  # a Tuesday
ORIGIN = DAY_START + timedelta(days=1) + DELAY


def test_each_session_originates_five_minutes_after_it_closes() -> None:
    assert B.session_origin("1d", DAY_START) == ORIGIN
    assert ORIGIN == v1.decision_time_for(DAY_START, v1.STRATEGY_DAILY_CADENCE)
    # the day's last hourly decision shares the daily origin and so its receipt
    assert ORIGIN == v1.decision_time_for(DAY_START + 23 * HOUR, v1.STOP_HOURLY_CADENCE)
    monday = datetime(2026, 4, 6, tzinfo=UTC)
    assert B.session_origin("1w", monday) == datetime(2026, 4, 13, 0, 5, tzinfo=UTC)
    assert len(B.session_hours("1w", monday)) == 168
    assert B.session_origin("1mo", datetime(2026, 2, 1, tzinfo=UTC)) == datetime(2026, 3, 1, 0, 5, tzinfo=UTC)
    assert len(B.session_hours("1mo", datetime(2026, 2, 1, tzinfo=UTC))) == 28 * 24
    assert len(B.session_hours("1mo", datetime(2026, 3, 1, tzinfo=UTC))) == 31 * 24


@pytest.mark.parametrize("timeframe,start", [
    ("1d", DAY_START + HOUR), ("1w", DAY_START), ("1mo", DAY_START), ("1h", DAY_START), ("4h", DAY_START),
])
def test_a_session_that_is_not_canonical_refuses(timeframe: str, start: datetime) -> None:
    with pytest.raises(C.CaptureRefused):
        B.session_origin(timeframe, start)


def _capture(first: datetime, count: int, *, providers=PROVIDERS, admit=None, closes=None):
    """Hourly records for each provider, each committed at its own hourly decision unless
    ``admit`` maps (provider, hour index) to another cutoff."""

    records, groups = [], {}
    for p_index, provider in enumerate(providers):
        for index in range(count):
            stamp = first + index * HOUR
            close = str(closes(provider, index) if closes else 100 + index + 10 * p_index)
            record = B.build_ohlcv_hour(_bar(provider, stamp, close))
            records.append(record)
            at = (admit or {}).get((provider, index), stamp + HOUR + DELAY)
            groups.setdefault(at, []).append(_attempt(record, f"{p_index}-{index}", family=C.FAMILY_OHLCV))
    return records, groups


def _resolver(records):
    return si.PersistedEvidenceResolver(records={r["record_sha256"]: r for r in records})


def _derive(timeframe, start, records, groups, chain):
    return B.derive_session_bars(timeframe=timeframe, session_start=start, plan=PLAN, chain=chain,
                                 attempts=_by_sha(groups), resolver=_resolver(records))


def _direct(records, provider, timeframe, cutoff):
    source = [B.ohlcv_bar_from_record(r) for r in records if r["provider"] == provider]
    return build_canonical_market_bars(source, data_available_at=cutoff, timeframes=(timeframe,))


def test_a_daily_session_is_derived_at_its_origin_as_the_owner_derives_it() -> None:
    records, groups = _capture(DAY_START, 24)
    chain = _chain(groups, genesis=DAY_START + HOUR + DELAY, head=ORIGIN)
    derivation = _derive("1d", DAY_START, records, groups, chain)
    assert derivation["origin_cutoff"] == C._iso(ORIGIN)
    assert derivation["receipt_sha256"] == chain.receipt_at(ORIGIN)["record_sha256"]
    assert derivation["scope_outcome"] == C.SCOPE_SELECTED
    for provider in PROVIDERS:
        (bar,) = _direct(records, provider, "1d", ORIGIN)
        assert derivation["providers"][provider]["bar"] == C._jsonable_output(bar.as_record())
        assert len(derivation["providers"][provider]["constituent_native_sha256s"]) == 24
    assert B.verify_session_derivation(derivation, plan=PLAN, chain=chain, attempts=_by_sha(groups),
                                       resolver=_resolver(records)) == derivation


def test_weekly_and_monthly_sessions_are_derived_at_their_origins() -> None:
    monday = datetime(2026, 4, 6, tzinfo=UTC)
    records, groups = _capture(monday, 168, providers=PROVIDERS[:1])
    origin = B.session_origin("1w", monday)
    chain = _chain(groups, genesis=monday + HOUR + DELAY, head=origin)
    weekly = _derive("1w", monday, records, groups, chain)
    (bar,) = _direct(records, PROVIDERS[0], "1w", origin)
    assert weekly["providers"][PROVIDERS[0]]["bar"] == C._jsonable_output(bar.as_record())
    assert weekly["providers"][PROVIDERS[1]]["bar"] is None  # a provider never captured has no bar

    february = datetime(2026, 2, 1, tzinfo=UTC)
    records, groups = _capture(february, 28 * 24, providers=PROVIDERS[:1])
    origin = B.session_origin("1mo", february)
    chain = _chain(groups, genesis=february + HOUR + DELAY, head=origin)
    monthly = _derive("1mo", february, records, groups, chain)
    (bar,) = _direct(records, PROVIDERS[0], "1mo", origin)
    assert monthly["providers"][PROVIDERS[0]]["bar"] == C._jsonable_output(bar.as_record())
    assert monthly["origin_cutoff"] == "2026-03-01T00:05:00Z"


def test_a_bar_absent_at_its_origin_stays_absent() -> None:
    """R3-4 and Q13: a late hour never rederives the bar fixed at its origin."""

    late = ORIGIN + HOUR
    records, groups = _capture(DAY_START, 24, admit={(PROVIDERS[0], 23): late})
    later = ORIGIN + 2 * HOUR
    chain = _chain(groups, genesis=DAY_START + HOUR + DELAY, head=later)
    derivation = _derive("1d", DAY_START, records, groups, chain)
    assert derivation["providers"][PROVIDERS[0]]["bar"] is None
    assert derivation["providers"][PROVIDERS[1]]["bar"] is not None
    # derived afresh with the later cutoff, the bar would exist ...
    assert len(_direct(records, PROVIDERS[0], "1d", later)) == 1
    # ... but the later decision reads the fixed record, which reproduces at its origin
    fixed = B.fix_session_bars([derivation], timeframe="1d", plan=PLAN, chain=chain,
                               attempts=_by_sha(groups), resolver=_resolver(records))
    (read,) = B.read_fixed_session_bars(fixed, decision_time=later, chain=chain)
    assert read == derivation
    assert read["providers"][PROVIDERS[0]]["bar"] is None


def test_a_later_legal_derivation_is_distinguished_from_a_retroactive_insertion() -> None:
    """RR6: a later session is invisible to an earlier decision; a rederived one refuses."""

    records, groups = _capture(DAY_START, 48, admit={(PROVIDERS[0], 23): ORIGIN + HOUR})
    second_origin = ORIGIN + timedelta(days=1)
    chain = _chain(groups, genesis=DAY_START + HOUR + DELAY, head=second_origin)
    first = _derive("1d", DAY_START, records, groups, chain)
    second = _derive("1d", DAY_START + timedelta(days=1), records, groups, chain)
    fixed = B.fix_session_bars([second, first], timeframe="1d", plan=PLAN, chain=chain,
                               attempts=_by_sha(groups), resolver=_resolver(records))
    assert B.read_fixed_session_bars(fixed, decision_time=ORIGIN + 3 * HOUR, chain=chain) == (first,)
    assert B.read_fixed_session_bars(fixed, decision_time=second_origin, chain=chain) == (first, second)

    # a retroactive insertion: the first session rederived with a later cutoff, presented as fixed
    (fresh,) = (bar for bar in _direct(records, PROVIDERS[0], "1d", second_origin) if bar.timestamp == DAY_START)
    providers = dict(first["providers"])
    providers[PROVIDERS[0]] = {"bar": C._jsonable_output(fresh.as_record()),
                               "constituent_native_sha256s": sorted(
                                   r["record_sha256"] for r in records
                                   if r["provider"] == PROVIDERS[0] and r["observation_time"] < ORIGIN - DELAY)}
    forged = L._sealed({**{k: v for k, v in first.items() if k != "record_sha256"}, "providers": providers})
    with pytest.raises(C.CaptureRefused, match="does not reproduce at its origin"):
        B.fix_session_bars([forged], timeframe="1d", plan=PLAN, chain=chain, attempts=_by_sha(groups),
                           resolver=_resolver(records))
    moved = L._sealed({**{k: v for k, v in first.items() if k != "record_sha256"},
                       "origin_cutoff": C._iso(second_origin)})
    with pytest.raises(C.CaptureRefused, match="not made at its session's origin"):
        B.fix_session_bars([moved], timeframe="1d", plan=PLAN, chain=chain, attempts=_by_sha(groups),
                           resolver=_resolver(records))
    with pytest.raises(C.CaptureRefused, match="derived twice"):
        B.fix_session_bars([first, first], timeframe="1d", plan=PLAN, chain=chain,
                           attempts=_by_sha(groups), resolver=_resolver(records))


def test_an_omitted_session_refuses_and_a_store_holds_one_timeframe() -> None:
    """A store that leaves out a derivable session refuses, so an omission never shortens a lookback."""

    records, groups = _capture(DAY_START, 48)
    second_origin = ORIGIN + timedelta(days=1)
    chain = _chain(groups, genesis=DAY_START + HOUR + DELAY, head=second_origin)
    first = _derive("1d", DAY_START, records, groups, chain)
    second = _derive("1d", DAY_START + timedelta(days=1), records, groups, chain)
    only_second = B.fix_session_bars([second], timeframe="1d", plan=PLAN, chain=chain,
                                     attempts=_by_sha(groups), resolver=_resolver(records))
    for decision in (ORIGIN, ORIGIN + 3 * HOUR, second_origin):
        with pytest.raises(C.CaptureRefused, match=f"omit {C._iso(DAY_START)}"):
            B.read_fixed_session_bars(only_second, decision_time=decision, chain=chain)
    only_first = B.fix_session_bars([first], timeframe="1d", plan=PLAN, chain=chain,
                                    attempts=_by_sha(groups), resolver=_resolver(records))
    assert B.read_fixed_session_bars(only_first, decision_time=ORIGIN + 3 * HOUR, chain=chain) == (first,)
    with pytest.raises(C.CaptureRefused, match=f"omit {C._iso(DAY_START + timedelta(days=1))}"):
        B.read_fixed_session_bars(only_first, decision_time=second_origin, chain=chain)
    # a session originating before the genesis is not derivable and not needed
    late_genesis = ORIGIN + HOUR  # the first day's origin precedes it
    late_groups = {at: group for at, group in groups.items() if at >= late_genesis}
    late_chain = _chain(late_groups, genesis=late_genesis, head=second_origin)
    late_second = _derive("1d", DAY_START + timedelta(days=1), records, late_groups, late_chain)
    assert late_second["providers"][PROVIDERS[0]]["bar"] is not None
    late_store = B.fix_session_bars([late_second], timeframe="1d", plan=PLAN, chain=late_chain,
                                    attempts=_by_sha(late_groups), resolver=_resolver(records))
    assert B.read_fixed_session_bars(late_store, decision_time=second_origin, chain=late_chain) == (late_second,)
    relabelled = B.FixedSessionBars("1w", only_first._records_json, _mint=B._MINT)  # a defect, simulated
    with pytest.raises(C.CaptureRefused, match="held as 1w"):
        B.read_fixed_session_bars(relabelled, decision_time=ORIGIN, chain=chain)


def test_a_fixed_derivation_must_belong_to_the_consuming_chain() -> None:
    records, groups = _capture(DAY_START, 24)
    chain = _chain(groups, genesis=DAY_START + HOUR + DELAY, head=ORIGIN)
    derivation = _derive("1d", DAY_START, records, groups, chain)
    fixed = B.fix_session_bars([derivation], timeframe="1d", plan=PLAN, chain=chain,
                               attempts=_by_sha(groups), resolver=_resolver(records))
    other_groups = dict(groups)
    other_groups[ORIGIN] = []  # the same evidence, but a different receipt at the origin
    other = _chain(other_groups, genesis=DAY_START + HOUR + DELAY, head=ORIGIN)
    with pytest.raises(C.CaptureRefused, match="authorized receipt at its origin"):
        B.read_fixed_session_bars(fixed, decision_time=ORIGIN, chain=other)
    with pytest.raises(C.CaptureRefused, match="fix_session_bars"):
        B.read_fixed_session_bars((derivation,), decision_time=ORIGIN, chain=chain)


def test_a_duplicate_ohlcv_hour_refuses_as_the_owner_refuses() -> None:
    records, groups = _capture(DAY_START, 24)
    stamp = DAY_START + 5 * HOUR
    twin = B.build_ohlcv_hour(_bar(PROVIDERS[1], stamp, "777"))
    groups[stamp + HOUR + DELAY].append(_attempt(twin, "twin", family=C.FAMILY_OHLCV))
    chain = _chain(groups, genesis=DAY_START + HOUR + DELAY, head=ORIGIN)
    derivation = _derive("1d", DAY_START, [*records, twin], groups, chain)
    assert derivation["scope_outcome"] == C.SCOPE_INTEGRITY_REFUSED
    assert "Duplicate OHLCV source timestamp" in derivation["scope_reason"]
    assert derivation["providers"] == {}

    # a distinct duplicate not yet available at the origin does not refuse it
    late_twin = B.build_ohlcv_hour(_bar(PROVIDERS[1], stamp, "777", ingested=timedelta(days=2)))
    records2, groups2 = _capture(DAY_START, 24)
    groups2[ORIGIN].append(_attempt(late_twin, "late-twin", family=C.FAMILY_OHLCV))
    chain2 = _chain(groups2, genesis=DAY_START + HOUR + DELAY, head=ORIGIN)
    derivation2 = _derive("1d", DAY_START, [*records2, late_twin], groups2, chain2)
    assert derivation2["scope_outcome"] == C.SCOPE_SELECTED
    census = B.ohlcv_census(plan=PLAN, chain=chain2, cutoff=ORIGIN, attempts=_by_sha(groups2),
                            resolver=_resolver([*records2, late_twin]), first_hour=DAY_START, hour_count=24)
    key = C.key_id(C.FAMILY_OHLCV, {"provider": PROVIDERS[1], "timeframe": "1h"}, stamp)
    assert census.key_outcomes[key] == C.OUTCOME_ELIGIBLE_USABLE
    assert len(census.attempts_by_key[key]) == 2


def test_the_derivation_does_not_depend_on_attempt_or_receipt_order() -> None:
    records, groups = _capture(DAY_START, 24)
    chain = _chain(groups, genesis=DAY_START + HOUR + DELAY, head=ORIGIN)
    baseline = _derive("1d", DAY_START, records, groups, chain)
    everything = [a for group in groups.values() for a in group]
    random.Random(7).shuffle(everything)
    shuffled = _chain({ORIGIN: everything}, genesis=DAY_START + HOUR + DELAY, head=ORIGIN)
    reversed_records = list(reversed(records))
    other = B.derive_session_bars(timeframe="1d", session_start=DAY_START, plan=PLAN, chain=shuffled,
                                  attempts=_by_sha({ORIGIN: everything}), resolver=_resolver(reversed_records))
    assert other["providers"] == baseline["providers"]  # the receipts differ, the bars do not


# --------------------------------------------------------------------------- #
# Raw hourly reads: the stop classifier's prior hour (R3-4, Q13)
# --------------------------------------------------------------------------- #

SLOT = datetime(2026, 4, 7, 14, tzinfo=UTC)
SLOT_DECISION = v1.decision_time_for(SLOT, v1.STOP_HOURLY_CADENCE)


def _stop_capture(prior_admitted_at: datetime):
    records, groups = [], {}
    for p_index, provider in enumerate(PROVIDERS):
        # the prior hour is ingested after its own decision (SLOT + 5 min)
        prior = B.build_ohlcv_hour(_bar(provider, SLOT - HOUR, "105", open_="105", high="106", low="104",
                                        ingested=timedelta(minutes=30)))
        current = B.build_ohlcv_hour(_bar(provider, SLOT, "97", open_="98", high="99", low="96"))
        records.extend([prior, current])
        groups.setdefault(prior_admitted_at, []).append(_attempt(prior, f"prior-{p_index}", family=C.FAMILY_OHLCV))
        groups.setdefault(SLOT_DECISION, []).append(_attempt(current, f"cur-{p_index}", family=C.FAMILY_OHLCV))
    return records, groups


def _classify(records, groups, chain):
    census, inputs = B.stop_slot_observations(observation_time=SLOT, plan=PLAN, chain=chain,
                                              attempts=_by_sha(groups), resolver=_resolver(records))
    providers, prior = inputs
    slot = v1.StopEvaluationSlot(
        observation_time=SLOT, track=v1.CONTROL_TRACK, direction="long", active_stop=Decimal("100"),
        active_stop_identity="synthetic-control-stop", control_position_state="OPEN_INITIAL",
        candidate_position_state="OPEN_INITIAL", providers=providers, prior_providers=prior,
    )
    return v1.classify_stop_event(slot)


def test_a_prior_hour_admitted_after_its_own_decision_is_read_under_the_current_receipt() -> None:
    # the prior hour is committed after its own decision (SLOT + 5 min), in this decision's receipt
    records, groups = _stop_capture(prior_admitted_at=SLOT_DECISION)
    chain = _chain(groups, genesis=SLOT - HOUR + DELAY, head=SLOT_DECISION)
    result = _classify(records, groups, chain)
    assert result["gap_through_state"] == v1.GAP_THROUGH_EVENT


def test_a_prior_hour_admitted_after_the_current_decision_is_not_read() -> None:
    records, groups = _stop_capture(prior_admitted_at=SLOT_DECISION + HOUR)
    chain = _chain(groups, genesis=SLOT - HOUR + DELAY, head=SLOT_DECISION + HOUR)
    result = _classify(records, groups, chain)
    assert result["gap_through_state"] == v1.GAP_THROUGH_NOT_EVALUABLE


# --------------------------------------------------------------------------- #
# The census adapter seam
# --------------------------------------------------------------------------- #


def test_a_companion_family_needs_its_adapter_and_cannot_replace_a_wired_one() -> None:
    records, groups = _capture(DAY_START, 1)
    chain = _chain(groups, genesis=DAY_START + HOUR + DELAY, head=DAY_START + HOUR + DELAY)
    arguments = dict(plan=PLAN, chain=chain, cutoff=DAY_START + HOUR + DELAY, attempts=_by_sha(groups),
                     resolver=_resolver(records), scope_arguments={"first_hour": DAY_START, "hour_count": 1})
    with pytest.raises(C.CaptureRefused, match="no selector is wired"):
        C.run_census(family=C.FAMILY_OHLCV, **arguments)
    with pytest.raises(C.CaptureRefused, match="companion adapter"):
        C.run_census(family=C.FAMILY_CVD, adapter=B.OHLCV_ADAPTER, **arguments)
    with pytest.raises(C.CaptureRefused, match="companion adapter"):
        C.run_census(family=C.FAMILY_LIQUIDATIONS, adapter=B.OHLCV_ADAPTER, **arguments)
    assert C.run_census(family=C.FAMILY_OHLCV, adapter=B.OHLCV_ADAPTER, **arguments).scope.refused is False


def test_the_bars_contract_is_deterministic() -> None:
    contract = B.bars_contract()
    assert contract == B.bars_contract()
    rules = {rule["edge"]: rule["rule"] for rule in contract["edge_rules"]}
    assert rules["a canonical session bar feeding a lookback"] == B.EDGE_FIXED
    assert rules["a raw hourly OHLCV read, including the stop classifier's current and prior hours"] == B.EDGE_FRESH
    assert set(rules.values()) == {B.EDGE_FIXED, B.EDGE_FRESH}
    assert contract["session_timeframes"] == ["1d", "1w", "1mo"]


# --------------------------------------------------------------------------- #
# The liquidation path (R8-1, R8-2, R9-1, R9-2, R10-1, Q28, Q29)
# --------------------------------------------------------------------------- #

LIQ_DAY = date(2026, 5, 12)
LIQ_START = datetime(2026, 5, 12, tzinfo=UTC)
LIQ_ORIGIN = Q.day_origin(LIQ_DAY)
LIQ_GENESIS = LIQ_START + HOUR + DELAY
LIQ_IDENTITY = {"instrument": v1.LIQUIDATION_INSTRUMENT, "provider": v1.LIQUIDATION_PROVIDER_ID,
                "timeframe": "1h"}


def _completeness(stamp: datetime, *, quantities=(), finalized_at=None, tag="a"):
    events = tuple(
        _event(v1.CVD_PERPETUAL_PROVIDER_ID, stamp, value, event_id=f"uid-{tag}-{n}", event_type="liquidation",
               raw_digest=f"{n + 1:x}".rjust(64, "e"), sequence_number=n + 1)
        for n, value in enumerate(quantities)
    )
    return _stream_interval(v1.CVD_PERPETUAL_PROVIDER_ID, stamp, events=events, finalized_at=finalized_at)


def _revision(stamp: datetime, revision: str, **kwargs):
    """A captured revision, its hourly surface classified at its hourly decision's cutoff."""

    hour = si.VerifiedLiquidationHour(completeness=_completeness(stamp, **kwargs),
                                      decision_time=Q.hourly_cutoff(stamp))
    records = hour.evidence_records()
    native = Q.build_liquidation_revision(hour.as_record(), revision=revision)
    records[native["record_sha256"]] = native
    return native, records


def _liq_attempt(native, tag):
    return _attempt(native, tag, family=C.FAMILY_LIQUIDATIONS)


def _liq_day(extra=None, *, skip=(), admit=None, head=None):
    """24 hourly revisions of one day, each committed at its own hourly decision; ``extra`` adds
    (native, records, cutoff) entries."""

    natives, records, groups = [], {}, {}
    for index in range(24):
        if index in skip:
            continue
        stamp = LIQ_START + index * HOUR
        native, evidence = _revision(stamp, "1", quantities=("5",) if index % 3 == 0 else ())
        natives.append(native)
        records.update(evidence)
        at = (admit or {}).get(index, Q.hourly_cutoff(stamp))
        groups.setdefault(at, []).append(_liq_attempt(native, f"h{index}"))
    for native, evidence, at in extra or ():
        natives.append(native)
        records.update(evidence)
        groups.setdefault(at, []).append(_liq_attempt(native, f"x{len(natives)}"))
    chain = _chain(groups, genesis=LIQ_GENESIS, head=head or LIQ_ORIGIN)
    return natives, si.PersistedEvidenceResolver(records=records), groups, chain


def _derive_day(resolver, groups, chain, day=LIQ_DAY):
    return Q.derive_liquidation_day(day=day, plan=PLAN, chain=chain, attempts=_by_sha(groups), resolver=resolver)


def test_a_complete_day_reduces_as_v1_reduces() -> None:
    natives, resolver, groups, chain = _liq_day()
    day = _derive_day(resolver, groups, chain)
    assert day["scope_outcome"] == C.SCOPE_SELECTED
    assert day["day_census"]["census_status"] == "COMPLETE"
    assert day["causes"] == []
    assert {interval["outcome"] for interval in day["selection"]} == {Q.SELECTION_SELECTED}
    # V1's reducer run directly on the same hours, classified at the daily cutoff
    surfaces, evidence = [], dict(resolver.records)
    for native in natives:
        hourly = resolver.resolve(native["surface_sha256"])
        completeness = si.replay_stream_interval_completeness(hourly["completeness_evidence_sha256"], resolver)
        hour = si.VerifiedLiquidationHour(completeness=completeness, decision_time=LIQ_ORIGIN)
        evidence.update(hour.evidence_records())
        surfaces.append(hour.as_record())
    direct = si.aggregate_liquidation_utc_day(LIQ_DAY, surfaces, resolver=si.PersistedEvidenceResolver(records=evidence))
    assert day["day_census"] == C._jsonable_output(direct)
    assert Decimal(day["day_census"]["total_liquidation_notional_usd"]) == Decimal("40")
    assert Q.verify_liquidation_day(day, plan=PLAN, chain=chain, attempts=_by_sha(groups), resolver=resolver) == day


def test_a_legitimate_restatement_is_selected_and_the_day_is_complete() -> None:
    """R8-1: the latest available revision is selected before the reducer runs."""

    stamp = LIQ_START + 4 * HOUR
    restated, evidence = _revision(stamp, "2", quantities=("5", "8"), finalized_at=stamp + HOUR + timedelta(minutes=40),
                                   tag="b")
    natives, resolver, groups, chain = _liq_day([(restated, evidence, Q.hourly_cutoff(stamp) + HOUR)])
    day = _derive_day(resolver, groups, chain)
    assert day["day_census"]["census_status"] == "COMPLETE"
    (interval,) = [i for i in day["selection"] if i["interval_start"] == C._iso(stamp)]
    assert interval["outcome"] == Q.SELECTION_SELECTED
    assert interval["selected_revision_sha256"] == restated["record_sha256"]
    assert Decimal(day["day_census"]["total_liquidation_notional_usd"]) == Decimal("53")  # 40 + 5 + 8
    # handing both revisions to the reducer instead would refuse the day
    original = next(n for n in natives if n["observation_time"] == stamp and n["revision"] == "1")
    both = [resolver.resolve(original["surface_sha256"]), resolver.resolve(restated["surface_sha256"])]
    assert si.aggregate_liquidation_utc_day(LIQ_DAY, both, resolver=resolver)["census_status"] == "INVALID"


def test_a_conflicting_duplicate_makes_the_day_invalid_in_either_order() -> None:
    """R9-2 and R10-1: a conflict reaches the reducer, sorted, and the day is INVALID."""

    stamp = LIQ_START + 7 * HOUR
    conflicting, evidence = _revision(stamp, "1", quantities=("9",), tag="c")
    natives, resolver, groups, chain = _liq_day([(conflicting, evidence, Q.hourly_cutoff(stamp))])
    day = _derive_day(resolver, groups, chain)
    assert day["day_census"]["census_status"] == "INVALID"
    assert "DUPLICATE_INTERVAL_IDENTITY" in day["day_census"]["reason_codes"]
    assert day["causes"] == [Q.CAUSE_REVISION_CONFLICT]
    (interval,) = [i for i in day["selection"] if i["interval_start"] == C._iso(stamp)]
    assert interval["outcome"] == Q.SELECTION_REVISION_CONFLICT
    assert interval["reason"] == Q.CAUSE_REVISION_CONFLICT
    assert len(interval["conflicting_revision_sha256s"]) == 2
    surfaces = [d["surface_sha256"] for d in day["derivations"]
                if d["source_revision_sha256"] in interval["conflicting_revision_sha256s"]]
    assert surfaces == sorted(surfaces)
    # the reducer keeps the first surface per interval, so its input order matters ...
    serving = Q.daily_cutoff_resolver(resolver, chain=chain, plan=PLAN, attempts=_by_sha(groups),
                                      derivations=day["derivations"])
    ordered = [serving.resolve(d["surface_sha256"]) for d in day["derivations"]]
    position = [n for n, d in enumerate(day["derivations"])
                if d["source_revision_sha256"] in interval["conflicting_revision_sha256s"]]
    swapped = list(ordered)
    swapped[position[0]], swapped[position[1]] = ordered[position[1]], ordered[position[0]]
    forward = si.aggregate_liquidation_utc_day(LIQ_DAY, ordered, resolver=serving)
    backward = si.aggregate_liquidation_utc_day(LIQ_DAY, swapped, resolver=serving)
    assert forward["hourly_record_digests"] != backward["hourly_record_digests"]
    # ... and R1 hands it the conflicting surfaces sorted, whatever order its inputs arrive in
    reversed_attempts = dict(reversed(list(_by_sha(groups).items())))
    reversed_resolver = si.PersistedEvidenceResolver(records=dict(reversed(list(resolver.records.items()))))
    again = Q.derive_liquidation_day(day=LIQ_DAY, plan=PLAN, chain=chain, attempts=reversed_attempts,
                                     resolver=reversed_resolver)
    assert json.dumps(again, sort_keys=True) == json.dumps(day, sort_keys=True)
    assert day["day_census"] == C._jsonable_output(forward)


def test_a_winning_tie_refuses_the_hour_and_the_day_is_incomplete() -> None:
    """Q29: distinct revisions sharing the winning availability refuse the hour."""

    stamp = LIQ_START + 9 * HOUR
    tied, evidence = _revision(stamp, "2", quantities=("3",), tag="d")
    natives, resolver, groups, chain = _liq_day([(tied, evidence, Q.hourly_cutoff(stamp))])
    day = _derive_day(resolver, groups, chain)
    assert day["day_census"]["census_status"] == "INCOMPLETE"
    assert "EXACT_24_HOUR_CENSUS_MISMATCH" in day["day_census"]["reason_codes"]
    assert day["causes"] == [Q.CAUSE_REVISION_TIE]
    (interval,) = [i for i in day["selection"] if i["interval_start"] == C._iso(stamp)]
    assert interval["outcome"] == Q.SELECTION_REVISION_TIE
    assert interval["reason"] == Q.CAUSE_REVISION_TIE
    assert len(interval["tied_revision_sha256s"]) == 2


def test_one_raw_evidence_gives_two_surfaces_late_hourly_and_usable_daily() -> None:
    """R9-1 and Q28: the hour counts for the day though it was late for its own hour."""

    stamp = LIQ_START + 2 * HOUR
    late, evidence = _revision(stamp, "1", finalized_at=stamp + HOUR + timedelta(minutes=30), tag="e")
    natives, resolver, groups, chain = _liq_day([(late, evidence, Q.hourly_cutoff(stamp) + HOUR)], skip=(2,))
    hourly = resolver.resolve(late["surface_sha256"])
    assert hourly["feed_status"] == si.FEED_STATUS_LATE
    day = _derive_day(resolver, groups, chain)
    assert day["day_census"]["census_status"] == "COMPLETE"
    (derivation,) = [d for d in day["derivations"] if d["source_revision_sha256"] == late["record_sha256"]]
    assert derivation["surface_sha256"] != hourly["record_sha256"]
    daily = Q.rederive_daily_cutoff_surface(derivation, resolver, chain=chain, plan=PLAN, attempts=_by_sha(groups))
    assert daily["feed_status"] == si.FEED_STATUS_OBSERVED_ZERO_EVENTS
    assert daily["completeness_evidence_sha256"] == hourly["completeness_evidence_sha256"]
    # the hourly decision's own output stays fixed: the revision was not yet admitted there
    output = Q.hourly_liquidation_output(observation_time=stamp, plan=PLAN, chain=chain,
                                         attempts=_by_sha(groups), resolver=resolver)
    assert output["selection"]["outcome"] == Q.SELECTION_NONE
    assert output["surface_sha256"] is None


def test_the_hourly_output_is_the_surface_at_its_hourly_cutoff() -> None:
    stamp = LIQ_START + 3 * HOUR
    natives, resolver, groups, chain = _liq_day()
    output = Q.hourly_liquidation_output(observation_time=stamp, plan=PLAN, chain=chain,
                                         attempts=_by_sha(groups), resolver=resolver)
    native = next(n for n in natives if n["observation_time"] == stamp)
    assert output["surface_sha256"] == native["surface_sha256"]
    assert output["feed_status"] == si.FEED_STATUS_OBSERVED_WITH_EVENTS
    assert output["cutoff"] == C._iso(Q.hourly_cutoff(stamp))
    assert output["receipt_sha256"] == chain.receipt_at(Q.hourly_cutoff(stamp))["record_sha256"]


def test_a_surface_classified_at_another_cutoff_refuses() -> None:
    """R8-2: the stored decision time must be the hourly decision's receipt cutoff."""

    stamp = LIQ_START + 6 * HOUR
    hour = si.VerifiedLiquidationHour(completeness=_completeness(stamp, tag="f"),
                                      decision_time=Q.hourly_cutoff(stamp) + HOUR)
    evidence = hour.evidence_records()
    native = Q.build_liquidation_revision(hour.as_record(), revision="2")
    evidence[native["record_sha256"]] = native
    natives, resolver, groups, chain = _liq_day([(native, evidence, Q.hourly_cutoff(stamp) + HOUR)])
    with pytest.raises(C.CaptureRefused, match="hourly decision's receipt"):
        Q.replay_liquidation_revision(native["record_sha256"], resolver)
    day = _derive_day(resolver, groups, chain)
    assert day["scope_outcome"] == C.SCOPE_INTEGRITY_REFUSED
    assert day["day_census"] is None


def _resealed_day(day, derivation_index, **changes):
    derivations = [dict(d) for d in day["derivations"]]
    body = {k: v for k, v in derivations[derivation_index].items() if k != "record_sha256"}
    derivations[derivation_index] = L._sealed({**body, **changes})
    return L._sealed({**{k: v for k, v in day.items() if k != "record_sha256"}, "derivations": derivations})


def test_a_daily_cutoff_surface_claiming_another_cutoff_refuses() -> None:
    natives, resolver, groups, chain = _liq_day()
    day = _derive_day(resolver, groups, chain)
    moved = _resealed_day(day, 0, daily_cutoff=C._iso(LIQ_ORIGIN - HOUR))
    with pytest.raises(C.CaptureRefused, match="other than its bound receipt"):
        Q.verify_liquidation_day(moved, plan=PLAN, chain=chain, attempts=_by_sha(groups), resolver=resolver)


def test_a_prebuilt_surface_that_does_not_rederive_refuses() -> None:
    natives, resolver, groups, chain = _liq_day()
    day = _derive_day(resolver, groups, chain)
    hourly = natives[0]["surface_sha256"]  # a real surface, but classified at another cutoff
    prebuilt = _resealed_day(day, 0, surface_sha256=hourly)
    with pytest.raises(C.CaptureRefused, match="does not re-derive"):
        Q.verify_liquidation_day(prebuilt, plan=PLAN, chain=chain, attempts=_by_sha(groups), resolver=resolver)
    # R1's resolver is never built over a derivation it does not reproduce
    derivation = prebuilt["derivations"][0]
    with pytest.raises(C.CaptureRefused, match="does not re-derive"):
        Q.daily_cutoff_resolver(resolver, chain=chain, plan=PLAN, attempts=_by_sha(groups), derivations=[derivation])


def test_a_restatement_after_a_days_origin_leaves_its_fixed_value_unchanged() -> None:
    stamp = LIQ_START + 4 * HOUR
    restated, evidence = _revision(stamp, "2", quantities=("5", "8"),
                                   finalized_at=LIQ_ORIGIN + timedelta(minutes=20), tag="g")
    later = LIQ_ORIGIN + 2 * HOUR
    natives, resolver, groups, chain = _liq_day([(restated, evidence, LIQ_ORIGIN + HOUR)], head=later)
    day = _derive_day(resolver, groups, chain)
    assert Decimal(day["day_census"]["total_liquidation_notional_usd"]) == Decimal("40")  # the original hour
    # a fresh selection at the later cutoff would take the restatement ...
    census = Q.liquidation_census(plan=PLAN, chain=chain, cutoff=later, attempts=_by_sha(groups),
                                  resolver=resolver, first_hour=stamp, hour_count=1)
    assert census.scope.outputs[0]["selected_revision_sha256"] == restated["record_sha256"]
    # ... but the day fixed at its origin reproduces unchanged and is what history reads
    fixed = Q.fix_liquidation_days([day], plan=PLAN, chain=chain, attempts=_by_sha(groups), resolver=resolver)
    assert fixed.records == (day,)


# --------------------------------------------------------------------------- #
# The percentile, over day values fixed at their origins
# --------------------------------------------------------------------------- #

HISTORY_START = date(2025, 1, 1)


def _synthetic_day(day: date, chain, *, total: str | None, status: str = "COMPLETE"):
    origin = Q.day_origin(day)
    receipt = chain.receipt_at(origin)
    census = {"available_at": C._iso(origin - timedelta(minutes=4)), "census_status": status,
              "total_liquidation_notional_usd": total}
    return L._sealed({"causes": [], "census_sha256": "0" * 64, "date": day.isoformat(), "day_census": census,
                      "derivations": [], "origin_cutoff": C._iso(origin), "receipt_sequence": receipt["sequence"],
                      "receipt_sha256": receipt["record_sha256"], "schema_version": Q.LIQUIDATION_DAY_VERSION,
                      "scope_outcome": C.SCOPE_SELECTED, "scope_reason": None, "selection": []})


@pytest.fixture(scope="module")
def long_chain():
    current = HISTORY_START + timedelta(days=400)
    # the chain runs past two years, so a day before the window is still in the epoch (Q33)
    head = Q.day_origin(HISTORY_START + timedelta(days=735))
    return _chain({}, genesis=Q.day_origin(HISTORY_START), head=head), current


def _fixed(records, monkeypatch):
    # the synthetic history is accepted as verified; the verification itself is tested above
    monkeypatch.setattr(Q, "verify_liquidation_day", lambda record, **_: dict(record))
    return Q.fix_liquidation_days(records, plan=PLAN, chain=None, attempts={}, resolver=None)


def test_the_percentile_follows_v1s_adapter_contract(long_chain, monkeypatch) -> None:
    chain, current = long_chain
    values = {HISTORY_START + timedelta(days=n): str((n * 37) % 101) for n in range(400)}
    days = [_synthetic_day(day, chain, total=value) for day, value in values.items()]
    days.append(_synthetic_day(current, chain, total="50"))
    days.append(_synthetic_day(current + timedelta(days=1), chain, total="1"))  # later: invisible
    fixed = _fixed(days, monkeypatch)
    result = Q.liquidation_percentile(decision_time=Q.day_origin(current), fixed=fixed, chain=chain)
    window = [Decimal(values[day]) for day in sorted(values) if current - timedelta(days=730) <= day < current]
    assert result["history_observation_count"] == len(window) == 400
    assert Decimal(result["liquidation_percentile"]) == volatility._percentile_rank(Decimal("50"), window)
    assert result["reason_codes"] == []


def test_short_history_and_an_incomplete_current_day_give_no_value(long_chain, monkeypatch) -> None:
    chain, current = long_chain
    start = current - timedelta(days=364)
    # the epoch's earlier days are fixed too, but not complete
    days = [_synthetic_day(HISTORY_START + timedelta(days=n), chain, total=None, status="INCOMPLETE")
            for n in range((start - HISTORY_START).days)]
    days += [_synthetic_day(start + timedelta(days=n), chain, total="10") for n in range(364)]
    days.append(_synthetic_day(current, chain, total="20"))
    result = Q.liquidation_percentile(decision_time=Q.day_origin(current), fixed=_fixed(days, monkeypatch), chain=chain)
    assert result["liquidation_percentile"] is None
    assert result["reason_codes"] == [Q.REASON_INSUFFICIENT_HISTORY]

    days[-1] = _synthetic_day(current, chain, total=None, status="INCOMPLETE")
    result = Q.liquidation_percentile(decision_time=Q.day_origin(current), fixed=_fixed(days, monkeypatch), chain=chain)
    assert result["value"] is None and result["liquidation_percentile"] is None
    assert result["reason_codes"] == [Q.REASON_FEED_UNAVAILABLE]


def test_incomplete_and_invalid_days_never_enter_the_history(long_chain, monkeypatch) -> None:
    chain, current = long_chain
    days = [_synthetic_day(current - timedelta(days=n), chain, total="10") for n in range(1, 380)]
    days[5] = _synthetic_day(current - timedelta(days=6), chain, total=None, status="INCOMPLETE")
    days[6] = _synthetic_day(current - timedelta(days=7), chain, total=None, status="INVALID")
    days += [_synthetic_day(HISTORY_START + timedelta(days=n), chain, total=None, status="INCOMPLETE")
             for n in range((current - timedelta(days=379) - HISTORY_START).days)]
    days.append(_synthetic_day(current, chain, total="10"))
    result = Q.liquidation_percentile(decision_time=Q.day_origin(current), fixed=_fixed(days, monkeypatch), chain=chain)
    assert result["history_observation_count"] == 377
    assert days[5]["record_sha256"] not in result["history_day_sha256s"]
    assert days[6]["record_sha256"] not in result["history_day_sha256s"]
    assert result["liquidation_percentile"] == "50.0"


def test_the_percentile_refuses_unbound_or_missing_days(long_chain, monkeypatch) -> None:
    chain, current = long_chain
    with pytest.raises(C.CaptureRefused, match="own liquidation day is missing"):
        Q.liquidation_percentile(decision_time=Q.day_origin(current),
                                 fixed=_fixed([_synthetic_day(current - timedelta(days=1), chain, total="1")],
                                              monkeypatch), chain=chain)
    with pytest.raises(C.CaptureRefused, match="daily decision"):
        Q.liquidation_percentile(decision_time=Q.day_origin(current) + HOUR,
                                 fixed=_fixed([_synthetic_day(current, chain, total="1")], monkeypatch), chain=chain)
    other = _chain({Q.day_origin(current): []}, genesis=Q.day_origin(current), head=Q.day_origin(current))
    with pytest.raises(C.CaptureRefused, match="authorized receipt at its origin"):
        Q.liquidation_percentile(decision_time=Q.day_origin(current),
                                 fixed=_fixed([_synthetic_day(current, chain, total="1")], monkeypatch), chain=other)
    with pytest.raises(C.CaptureRefused, match="fix_liquidation_days"):
        Q.liquidation_percentile(decision_time=Q.day_origin(current),
                                 fixed=(_synthetic_day(current, chain, total="1"),), chain=chain)
    # S2-4: the consuming decision must hold its own receipt
    beyond = C._parse(chain.receipts[-1]["cutoff"]) + timedelta(days=1)
    assert beyond == Q.day_origin(HISTORY_START + timedelta(days=736))
    with pytest.raises(C.CaptureRefused, match="no receipt in the chain"):
        Q.liquidation_percentile(decision_time=beyond,
                                 fixed=_fixed([_synthetic_day(current, chain, total="1")], monkeypatch), chain=chain)


def test_an_omitted_day_of_the_epoch_refuses_and_days_before_it_are_not_needed(long_chain, monkeypatch) -> None:
    """A fixed history that leaves out a derivable day refuses, so an omission never moves the
    percentile; the window's days before the epoch's genesis are not derivable and not needed."""

    chain, current = long_chain
    assert current - timedelta(days=730) < HISTORY_START  # the window starts before the epoch
    days = [_synthetic_day(HISTORY_START + timedelta(days=n), chain, total=str(n % 7)) for n in range(400)]
    days.append(_synthetic_day(current, chain, total="3"))
    assert Q.liquidation_percentile(decision_time=Q.day_origin(current), fixed=_fixed(days, monkeypatch),
                                    chain=chain)["history_observation_count"] == 400
    for dropped in (0, 123, 399):
        remaining = days[:dropped] + days[dropped + 1:]
        missing = (HISTORY_START + timedelta(days=dropped)).isoformat()
        with pytest.raises(C.CaptureRefused, match=f"omits the liquidation day {missing}"):
            Q.liquidation_percentile(decision_time=Q.day_origin(current), fixed=_fixed(remaining, monkeypatch),
                                     chain=chain)


def test_conflicted_and_tied_days_from_the_full_path_never_enter_the_history() -> None:
    """R9-2: along the full path, neither a conflicted nor a tied day is an observation."""

    stamp = LIQ_START + 7 * HOUR
    conflicting, evidence = _revision(stamp, "1", quantities=("9",), tag="h")
    tied, tied_evidence = _revision(LIQ_START + timedelta(days=1, hours=9), "2", quantities=("3",), tag="i")
    head = Q.day_origin(LIQ_DAY + timedelta(days=2))
    natives, records, groups = [], {}, {}
    for day_offset in range(3):
        for index in range(24):
            hour = LIQ_START + timedelta(days=day_offset, hours=index)
            native, hour_evidence = _revision(hour, "1", tag=f"k{day_offset}-{index}")
            records.update(hour_evidence)
            groups.setdefault(Q.hourly_cutoff(hour), []).append(_liq_attempt(native, f"d{day_offset}h{index}"))
    for native, hour_evidence in ((conflicting, evidence), (tied, tied_evidence)):
        records.update(hour_evidence)
        groups.setdefault(Q.hourly_cutoff(native["observation_time"]), []).append(_liq_attempt(native, "extra"))
    chain = _chain(groups, genesis=LIQ_GENESIS, head=head)
    resolver = si.PersistedEvidenceResolver(records=records)
    days = [_derive_day(resolver, groups, chain, day=LIQ_DAY + timedelta(days=n)) for n in range(3)]
    assert [d["day_census"]["census_status"] for d in days] == ["INVALID", "INCOMPLETE", "COMPLETE"]
    fixed = Q.fix_liquidation_days(days, plan=PLAN, chain=chain, attempts=_by_sha(groups), resolver=resolver)
    result = Q.liquidation_percentile(decision_time=head, fixed=fixed, chain=chain)
    assert result["history_day_sha256s"] == []
    assert result["value"] == "0"
    assert result["reason_codes"] == [Q.REASON_INSUFFICIENT_HISTORY]


def test_the_liquidation_contract_is_deterministic() -> None:
    contract = Q.liquidation_contract()
    assert contract == Q.liquidation_contract()
    assert contract["selection_outcomes"] == sorted(contract["selection_outcomes"])
    assert contract["percentile_adapter_definition_sha256"] == (
        v1.prospective_liquidation_percentile_adapter_contract()["definition_sha256"]
    )


# --------------------------------------------------------------------------- #
# Stage 2 review fixes S2-1..S2-6 and owner rulings Q32-Q33
# --------------------------------------------------------------------------- #


def test_the_stores_and_the_chain_come_only_from_their_verifying_factories() -> None:
    """S2-1: a directly built store or chain, or a replaced copy, refuses; the readers
    therefore see only records their factories verified."""

    records, groups = _capture(DAY_START, 24)
    chain = _chain(groups, genesis=DAY_START + HOUR + DELAY, head=ORIGIN)
    derivation = _derive("1d", DAY_START, records, groups, chain)
    fixed = B.fix_session_bars([derivation], timeframe="1d", plan=PLAN, chain=chain,
                               attempts=_by_sha(groups), resolver=_resolver(records))
    providers = dict(derivation["providers"])
    providers[PROVIDERS[0]] = {**providers[PROVIDERS[0]],
                               "bar": {**providers[PROVIDERS[0]]["bar"], "close": "999"}}
    assert providers[PROVIDERS[0]]["bar"] != derivation["providers"][PROVIDERS[0]]["bar"]
    forged = L._sealed({**{k: v for k, v in derivation.items() if k != "record_sha256"}, "providers": providers})
    with pytest.raises(C.CaptureRefused, match="does not reproduce at its origin"):
        B.fix_session_bars([forged], timeframe="1d", plan=PLAN, chain=chain, attempts=_by_sha(groups),
                           resolver=_resolver(records))
    forged_json = (json.dumps(forged, sort_keys=True),)
    with pytest.raises(C.CaptureRefused, match="come only from fix_session_bars"):
        B.FixedSessionBars("1d", forged_json)
    with pytest.raises(C.CaptureRefused, match="come only from fix_session_bars"):
        dataclasses.replace(fixed, _records_json=forged_json)

    natives, resolver, liq_groups, liq_chain = _liq_day()
    day = _derive_day(resolver, liq_groups, liq_chain)
    days = Q.fix_liquidation_days([day], plan=PLAN, chain=liq_chain, attempts=_by_sha(liq_groups),
                                  resolver=resolver)
    census = {**day["day_census"], "total_liquidation_notional_usd": "999"}
    inflated = L._sealed({**{k: v for k, v in day.items() if k != "record_sha256"}, "day_census": census})
    with pytest.raises(C.CaptureRefused, match="does not reproduce at its origin"):
        Q.fix_liquidation_days([inflated], plan=PLAN, chain=liq_chain, attempts=_by_sha(liq_groups),
                               resolver=resolver)
    with pytest.raises(C.CaptureRefused, match="come only from fix_liquidation_days"):
        Q.FixedLiquidationDays((json.dumps(inflated, sort_keys=True),))
    with pytest.raises(C.CaptureRefused, match="come only from fix_liquidation_days"):
        dataclasses.replace(days, _records_json=(json.dumps(inflated, sort_keys=True),))

    with pytest.raises(C.CaptureRefused, match="only from verify_receipt_chain"):
        C.VerifiedReceiptChain(epoch_id=chain.epoch_id, capture_plan_sha256=chain.capture_plan_sha256,
                               genesis_cutoff=chain.genesis_cutoff, _receipts_json=chain._receipts_json)
    with pytest.raises(C.CaptureRefused, match="only from verify_receipt_chain"):
        dataclasses.replace(chain, _receipts_json=chain._receipts_json[:-1])


def test_the_daily_cutoff_resolver_enforces_its_binding_itself() -> None:
    """S2-2 and R9-1: each served surface is re-derived against the authorized chain, under
    its own digest; nothing else of the hourly schema is served."""

    later = LIQ_ORIGIN + HOUR
    stamp = LIQ_START + 2 * HOUR
    pending, pending_evidence = _revision(stamp, "2", finalized_at=LIQ_ORIGIN + timedelta(minutes=30), tag="n")
    natives, resolver, groups, chain = _liq_day([(pending, pending_evidence, later)], head=later)
    day = _derive_day(resolver, groups, chain)
    assert day["day_census"]["census_status"] == "COMPLETE"
    derivation = day["derivations"][4]
    serving = Q.daily_cutoff_resolver(resolver, chain=chain, plan=PLAN, attempts=_by_sha(groups),
                                      derivations=day["derivations"])
    served = serving.resolve(derivation["surface_sha256"], schema_version=si.VERIFIED_LIQUIDATION_HOUR_VERSION)
    assert served["record_sha256"] == derivation["surface_sha256"]
    source = derivation["source_revision_sha256"]

    def refused(bad, match, *, on=chain):
        with pytest.raises(C.CaptureRefused, match=match):
            Q.daily_cutoff_resolver(resolver, chain=on, plan=PLAN, attempts=_by_sha(groups), derivations=[bad])

    # classified an hour late while citing the origin's receipt
    stale, _ = Q._daily_cutoff_surface(source, resolver, cutoff=later, receipt=chain.receipt_at(LIQ_ORIGIN))
    refused(stale, "other than its bound receipt's")
    # bound to its own receipt, but not at its day's origin
    moved, _ = Q._daily_cutoff_surface(source, resolver, cutoff=later, receipt=chain.receipt_at(later))
    refused(moved, "other than its day's origin")
    # a revision not yet available at the cutoff
    early, _ = Q._daily_cutoff_surface(pending["record_sha256"], resolver, cutoff=LIQ_ORIGIN,
                                       receipt=chain.receipt_at(LIQ_ORIGIN))
    refused(early, "not yet available at its cutoff")
    # an hour before the epoch of the consuming chain
    late_epoch = _chain({}, genesis=LIQ_START + 6 * HOUR + DELAY, head=LIQ_ORIGIN)  # hour 4 precedes it
    pre_epoch, _ = Q._daily_cutoff_surface(source, resolver, cutoff=LIQ_ORIGIN,
                                           receipt=late_epoch.receipt_at(LIQ_ORIGIN))
    refused(pre_epoch, "before the epoch", on=late_epoch)
    # a surface is served only under its own re-derived digest: nothing else is held
    with pytest.raises(si.ProspectiveSourceIntegrityError):
        serving.resolve("f" * 64)
    with pytest.raises(C.CaptureRefused, match="a sequence of derivation records"):
        Q.daily_cutoff_resolver(resolver, chain=chain, plan=PLAN, attempts=_by_sha(groups),
                                derivations={"f" * 64: derivation})
    # and it comes only from its factory
    with pytest.raises(C.CaptureRefused, match="only from daily_cutoff_resolver"):
        Q.DailyCutoffResolver(((derivation["surface_sha256"], served),))
    # a prebuilt hourly surface in the base is never passed through
    hourly = natives[4]["surface_sha256"]
    assert resolver.resolve(hourly)["schema_version"] == si.VERIFIED_LIQUIDATION_HOUR_VERSION
    for kwargs in ({}, {"schema_version": si.VERIFIED_LIQUIDATION_HOUR_VERSION}):
        with pytest.raises(si.ProspectiveSourceIntegrityError, match="only by re-derivation"):
            serving.resolve(hourly, **kwargs)
    # other evidence still comes from the base
    evidence = derivation["completeness_evidence_sha256"]
    assert serving.resolve(evidence) == resolver.resolve(evidence)


def test_a_session_straddling_the_genesis_has_no_bar_whatever_is_committed() -> None:
    """S2-3 and Q32: an hour whose own decision precedes the genesis is outside the scope, even
    committed in the epoch's first receipt, so the straddling session has no bar."""

    records, _ = _capture(DAY_START, 24)
    groups = {ORIGIN: [_attempt(record, f"first-{n}", family=C.FAMILY_OHLCV) for n, record in enumerate(records)]}
    chain = _chain(groups, genesis=ORIGIN, head=ORIGIN)
    census = B.ohlcv_census(plan=PLAN, chain=chain, cutoff=ORIGIN, attempts=_by_sha(groups),
                            resolver=_resolver(records), first_hour=DAY_START, hour_count=24)
    last = DAY_START + 23 * HOUR  # the one hour whose decision is the genesis
    assert census.scope_keys == tuple(sorted(
        C.key_id(C.FAMILY_OHLCV, {"provider": provider, "timeframe": "1h"}, last) for provider in PROVIDERS))
    assert census.contradictory_attempts == () and census.malformed_attempts == ()
    # the excluded attempts stay in the census audit (S2R1-3)
    excluded = {a["record_sha256"] for a in groups[ORIGIN] if a["covered_key_ids"][0] not in census.scope_keys}
    assert len(excluded) == 23 * len(PROVIDERS)
    assert set(census.pre_epoch_attempts) == excluded == set(census.out_of_scope_attempts)
    # a request wholly before the epoch is an empty scope, not an error (S2R1-4)
    early = B.ohlcv_census(plan=PLAN, chain=chain, cutoff=ORIGIN, attempts=_by_sha(groups),
                           resolver=_resolver(records), first_hour=DAY_START, hour_count=2)
    assert early.scope_keys == () and early.scope.outcome == C.SCOPE_SELECTED and early.scope.outputs == ()
    assert len(early.pre_epoch_attempts) == 23 * len(PROVIDERS)
    derivation = _derive("1d", DAY_START, records, groups, chain)
    assert derivation["scope_outcome"] == C.SCOPE_SELECTED
    for provider in PROVIDERS:
        assert derivation["providers"][provider]["bar"] is None
        assert len(derivation["providers"][provider]["constituent_native_sha256s"]) == 1
    # the owner itself would have built the bar from all 24 hours
    assert len(_direct(records, PROVIDERS[0], "1d", ORIGIN)) == 1
    fixed = B.fix_session_bars([derivation], timeframe="1d", plan=PLAN, chain=chain,
                               attempts=_by_sha(groups), resolver=_resolver(records))
    assert B.read_fixed_session_bars(fixed, decision_time=ORIGIN, chain=chain) == (derivation,)


def test_a_day_straddling_the_genesis_is_incomplete_whatever_is_committed() -> None:
    """S2-3 and Q32: the liquidation hours before the genesis are NONE, so the day is incomplete."""

    records, groups = {}, {}
    for index in range(24):
        native, evidence = _revision(LIQ_START + index * HOUR, "1", tag=f"q{index}")
        records.update(evidence)
        groups.setdefault(LIQ_ORIGIN, []).append(_liq_attempt(native, f"q{index}"))
    chain = _chain(groups, genesis=LIQ_ORIGIN, head=LIQ_ORIGIN)
    resolver = si.PersistedEvidenceResolver(records=records)
    day = _derive_day(resolver, groups, chain)
    assert day["day_census"]["census_status"] == "INCOMPLETE"
    assert "EXACT_24_HOUR_CENSUS_MISMATCH" in day["day_census"]["reason_codes"]
    outcomes = {interval["interval_start"]: interval["outcome"] for interval in day["selection"]}
    assert outcomes.pop(C._iso(LIQ_START + 23 * HOUR)) == Q.SELECTION_SELECTED
    assert set(outcomes.values()) == {Q.SELECTION_NONE}
    assert len(day["derivations"]) == 1
    with pytest.raises(C.CaptureRefused, match="no receipt in the chain"):
        Q.hourly_liquidation_output(observation_time=LIQ_START, plan=PLAN, chain=chain,
                                    attempts=_by_sha(groups), resolver=resolver)
    # at an authorized cutoff, a request wholly before the epoch is an empty scope (S2R1-4)
    early = Q.liquidation_census(plan=PLAN, chain=chain, cutoff=LIQ_ORIGIN, attempts=_by_sha(groups),
                                 resolver=resolver, first_hour=LIQ_START, hour_count=1)
    assert early.scope_keys == () and early.scope.outcome == C.SCOPE_SELECTED
    assert [interval["outcome"] for interval in early.scope.outputs] == [Q.SELECTION_NONE]
    # the excluded attempts stay in the census audit (S2R1-3)
    assert len(early.pre_epoch_attempts) == 23
    assert len(early.out_of_scope_attempts) == 24  # hour 23 is in the epoch but outside this request


def test_a_prior_hour_before_the_genesis_is_never_read() -> None:
    """Q32: the prior hour's own decision precedes the genesis, so the stop classifier never
    reads it, though it is committed in the epoch's first receipt."""

    records, groups = _stop_capture(prior_admitted_at=SLOT_DECISION)
    chain = _chain(groups, genesis=SLOT_DECISION, head=SLOT_DECISION)
    census, (providers, prior) = B.stop_slot_observations(observation_time=SLOT, plan=PLAN, chain=chain,
                                                          attempts=_by_sha(groups), resolver=_resolver(records))
    assert prior == () and len(providers) == len(PROVIDERS)
    assert _classify(records, groups, chain)["gap_through_state"] == v1.GAP_THROUGH_NOT_EVALUABLE


def test_fixed_bars_are_read_only_at_a_decision_the_chain_admits() -> None:
    """S2-4 and RR6: the consuming decision's own receipt is required, as each origin's is."""

    records, groups = _capture(DAY_START, 24)
    chain = _chain(groups, genesis=DAY_START + HOUR + DELAY, head=ORIGIN)
    derivation = _derive("1d", DAY_START, records, groups, chain)
    fixed = B.fix_session_bars([derivation], timeframe="1d", plan=PLAN, chain=chain,
                               attempts=_by_sha(groups), resolver=_resolver(records))
    assert B.read_fixed_session_bars(fixed, decision_time=ORIGIN, chain=chain) == (derivation,)
    with pytest.raises(C.CaptureRefused, match="no receipt in the chain"):
        B.read_fixed_session_bars(fixed, decision_time=ORIGIN + HOUR, chain=chain)


def test_a_returned_contract_shares_nothing_with_the_next() -> None:
    """S2-5: changing a returned contract never changes a later one."""

    bars, liquidation = B.bars_contract(), Q.liquidation_contract()
    returned = B.bars_contract()
    returned["edge_rules"][0]["design"].append("TAMPERED")
    returned["edge_rules"][1]["statement"] = "changed"
    returned["session_timeframes"].append("2d")
    returned_liquidation = Q.liquidation_contract()
    returned_liquidation["selection_outcomes"].append("TAMPERED")
    returned_liquidation["selection_causes"]["TAMPERED"] = "changed"
    assert B.bars_contract() == bars
    assert Q.liquidation_contract() == liquidation


def test_a_restatement_carries_along_the_full_path_into_the_percentile(monkeypatch) -> None:
    """S2-6 and R8-1: from receipts to the percentile, the selected restatement's day enters the
    history with its restated total."""

    stamp = LIQ_START + 4 * HOUR
    restated, restated_evidence = _revision(stamp, "2", quantities=("5", "8"),
                                            finalized_at=stamp + HOUR + timedelta(minutes=40), tag="r")
    head = Q.day_origin(LIQ_DAY + timedelta(days=1))
    records, groups = {}, {}
    for day_offset in range(2):
        for index in range(24):
            hour = LIQ_START + timedelta(days=day_offset, hours=index)
            native, evidence = _revision(hour, "1", quantities=("5",) if index % 3 == 0 else (),
                                         tag=f"p{day_offset}-{index}")
            records.update(evidence)
            groups.setdefault(Q.hourly_cutoff(hour), []).append(_liq_attempt(native, f"p{day_offset}h{index}"))
    records.update(restated_evidence)
    groups.setdefault(Q.hourly_cutoff(stamp) + HOUR, []).append(_liq_attempt(restated, "restated"))
    chain = _chain(groups, genesis=LIQ_GENESIS, head=head)
    resolver = si.PersistedEvidenceResolver(records=records)
    days = [_derive_day(resolver, groups, chain, day=LIQ_DAY + timedelta(days=n)) for n in range(2)]
    assert [d["day_census"]["census_status"] for d in days] == ["COMPLETE", "COMPLETE"]
    (interval,) = [i for i in days[0]["selection"] if i["interval_start"] == C._iso(stamp)]
    assert interval["selected_revision_sha256"] == restated["record_sha256"]
    restated_total = Decimal(days[0]["day_census"]["total_liquidation_notional_usd"])
    assert restated_total == Decimal("53")  # 40 + 5 + 8
    fixed = Q.fix_liquidation_days(days, plan=PLAN, chain=chain, attempts=_by_sha(groups), resolver=resolver)
    result = Q.liquidation_percentile(decision_time=head, fixed=fixed, chain=chain)
    current = Decimal(days[1]["day_census"]["total_liquidation_notional_usd"])
    assert result["history_day_sha256s"] == [days[0]["record_sha256"]]
    assert result["value"] == str(current)
    assert result["reason_codes"] == [Q.REASON_INSUFFICIENT_HISTORY]
    # with V1's minimum lowered to this one day, the rank is the owner's midrank over the restated total
    monkeypatch.setattr(v1, "LIQUIDATION_PERCENTILE_MIN_OBSERVATIONS", 1)
    ranked = Q.liquidation_percentile(decision_time=head, fixed=fixed, chain=chain)
    assert ranked["reason_codes"] == []
    assert Decimal(ranked["liquidation_percentile"]) == volatility._percentile_rank(current, [restated_total])


def test_the_liquidation_store_is_complete_from_the_genesis_not_only_the_window(long_chain, monkeypatch) -> None:
    """Q33: a day the chain can derive must be present even before the 730-day window."""

    chain, _ = long_chain
    current = HISTORY_START + timedelta(days=733)
    assert current - timedelta(days=730) > HISTORY_START  # the window starts inside the epoch
    days = [_synthetic_day(HISTORY_START + timedelta(days=n), chain, total=str(n % 11)) for n in range(733)]
    days.append(_synthetic_day(current, chain, total="5"))
    result = Q.liquidation_percentile(decision_time=Q.day_origin(current), fixed=_fixed(days, monkeypatch),
                                      chain=chain)
    assert result["history_observation_count"] == 730
    for dropped in (0, 2):  # both before the window
        remaining = days[:dropped] + days[dropped + 1:]
        missing = (HISTORY_START + timedelta(days=dropped)).isoformat()
        with pytest.raises(C.CaptureRefused, match=f"omits the liquidation day {missing}"):
            Q.liquidation_percentile(decision_time=Q.day_origin(current), fixed=_fixed(remaining, monkeypatch),
                                     chain=chain)


def test_a_pre_epoch_record_claiming_a_current_key_never_refuses_a_session_or_a_day() -> None:
    """S2R1-1: in OHLCV and liquidations, a record declaring an hour before the epoch is outside
    the scope whatever key it claims; the false claim is audit evidence, never a refusal."""

    records, groups = _capture(DAY_START, 24)
    old = B.build_ohlcv_hour(_bar(PROVIDERS[0], DAY_START - HOUR, "55"))  # decision precedes the genesis
    current_key = C.key_id(C.FAMILY_OHLCV, {"provider": PROVIDERS[0], "timeframe": "1h"}, DAY_START + 3 * HOUR)
    false_claim = _attempt(old, "old-claims-current", family=C.FAMILY_OHLCV, key=current_key)
    groups[ORIGIN].append(false_claim)
    chain = _chain(groups, genesis=DAY_START + HOUR + DELAY, head=ORIGIN)
    every = [*records, old]
    derivation = _derive("1d", DAY_START, every, groups, chain)
    assert derivation["scope_outcome"] == C.SCOPE_SELECTED
    (bar,) = _direct(records, PROVIDERS[0], "1d", ORIGIN)
    assert derivation["providers"][PROVIDERS[0]]["bar"] == C._jsonable_output(bar.as_record())
    census = B.ohlcv_census(plan=PLAN, chain=chain, cutoff=ORIGIN, attempts=_by_sha(groups),
                            resolver=_resolver(every), first_hour=DAY_START, hour_count=24)
    assert census.pre_epoch_attempts == (false_claim["record_sha256"],)
    assert false_claim["record_sha256"] in census.key_mismatch_attempts

    old_hour = LIQ_START - HOUR  # its hourly decision precedes LIQ_GENESIS
    old_revision, old_evidence = _revision(old_hour, "1", quantities=("9",), tag="old")
    claimed = C.key_id(C.FAMILY_LIQUIDATIONS, LIQ_IDENTITY, LIQ_START + 5 * HOUR)
    liq_claim = _attempt(old_revision, "old-claims-hour-5", family=C.FAMILY_LIQUIDATIONS, key=claimed)
    natives, resolver, liq_groups, liq_chain = _liq_day([(old_revision, old_evidence, LIQ_ORIGIN)])
    liq_groups[LIQ_ORIGIN] = [a for a in liq_groups[LIQ_ORIGIN] if a["native_record_sha256"] != old_revision["record_sha256"]]
    liq_groups[LIQ_ORIGIN].append(liq_claim)
    liq_chain = _chain(liq_groups, genesis=LIQ_GENESIS, head=LIQ_ORIGIN)
    day = _derive_day(resolver, liq_groups, liq_chain)
    assert day["day_census"]["census_status"] == "COMPLETE"
    assert Decimal(day["day_census"]["total_liquidation_notional_usd"]) == Decimal("40")
    liq_census = Q.liquidation_census(plan=PLAN, chain=liq_chain, cutoff=LIQ_ORIGIN, attempts=_by_sha(liq_groups),
                                      resolver=resolver, first_hour=LIQ_START, hour_count=24)
    assert liq_census.pre_epoch_attempts == (liq_claim["record_sha256"],)
    assert liq_claim["record_sha256"] in liq_census.key_mismatch_attempts


def test_the_daily_resolver_serves_only_what_the_days_own_selection_hands_over() -> None:
    """S2R1-2 and R9-1: a revision available by its timestamp but committed after the cutoff,
    or one refused by a tie, is never served; the resolver runs the day's selection itself."""

    stamp = LIQ_START + 2 * HOUR
    later = LIQ_ORIGIN + HOUR
    # available well before the origin, but first committed an hour after it
    unadmitted, unadmitted_evidence = _revision(stamp, "2", quantities=("4",),
                                                finalized_at=stamp + HOUR + timedelta(minutes=40), tag="u")
    tied_stamp = LIQ_START + 9 * HOUR
    tied, tied_evidence = _revision(tied_stamp, "2", quantities=("3",), tag="t")  # ties revision "1"
    natives, resolver, groups, chain = _liq_day(
        [(unadmitted, unadmitted_evidence, later), (tied, tied_evidence, Q.hourly_cutoff(tied_stamp))], head=later)
    assert unadmitted["available_at"] <= LIQ_ORIGIN
    day = _derive_day(resolver, groups, chain)
    (interval,) = [i for i in day["selection"] if i["interval_start"] == C._iso(stamp)]
    assert interval["selected_revision_sha256"] != unadmitted["record_sha256"]
    (tie,) = [i for i in day["selection"] if i["interval_start"] == C._iso(tied_stamp)]
    assert tie["outcome"] == Q.SELECTION_REVISION_TIE
    for source in (unadmitted["record_sha256"], tied["record_sha256"]):
        derivation, _ = Q._daily_cutoff_surface(source, resolver, cutoff=LIQ_ORIGIN,
                                                receipt=chain.receipt_at(LIQ_ORIGIN))
        with pytest.raises(C.CaptureRefused, match="does not hand to the reducer"):
            Q.daily_cutoff_resolver(resolver, chain=chain, plan=PLAN, attempts=_by_sha(groups),
                                    derivations=[derivation])
        with pytest.raises(C.CaptureRefused, match="does not hand to the reducer"):
            Q.rederive_daily_cutoff_surface(derivation, resolver, chain=chain, plan=PLAN, attempts=_by_sha(groups))
    # the selected revision of the same hour is served
    (served,) = [d for d in day["derivations"] if d["source_revision_sha256"] == interval["selected_revision_sha256"]]
    probe = Q.daily_cutoff_resolver(resolver, chain=chain, plan=PLAN, attempts=_by_sha(groups),
                                    derivations=[served])
    assert probe.resolve(served["surface_sha256"])["record_sha256"] == served["surface_sha256"]


def test_a_built_daily_resolver_is_a_snapshot_that_no_read_order_or_later_change_moves() -> None:
    """S2R2-2: the resolver verifies everything when it is built; two built from the same inputs
    serve the same surfaces in any order, and later changes to the caller's mappings move nothing."""

    natives, resolver, groups, chain = _liq_day()
    day = _derive_day(resolver, groups, chain)
    attempts = _by_sha(groups)
    plan = json.loads(json.dumps(PLAN))
    first = Q.daily_cutoff_resolver(resolver, chain=chain, plan=plan, attempts=attempts, derivations=day["derivations"])
    second = Q.daily_cutoff_resolver(resolver, chain=chain, plan=plan, attempts=attempts,
                                     derivations=list(reversed(day["derivations"])))
    shas = [d["surface_sha256"] for d in day["derivations"]]
    forward = [first.resolve(sha) for sha in shas]
    backward = [second.resolve(sha) for sha in reversed(shas)][::-1]
    assert forward == backward
    # later changes to the caller's objects reach nothing the resolver holds
    removed = day["derivations"][0]["source_revision_sha256"]
    for sha in [sha for sha, attempt in attempts.items() if attempt["native_record_sha256"] == removed]:
        del attempts[sha]
    plan["entries"] = []
    served = first.resolve(shas[0])
    served["feed_status"] = "TAMPERED"
    assert [first.resolve(sha) for sha in shas] == forward
    # a resolver built from the changed inputs refuses at once, never on some later read
    with pytest.raises(C.CaptureRefused):
        Q.daily_cutoff_resolver(resolver, chain=chain, plan=plan, attempts=attempts, derivations=day["derivations"])


def test_the_daily_resolver_holds_the_evidence_its_reducer_replays(monkeypatch) -> None:
    """S2R3-1: the snapshot covers V1's reducer replay too, so neither a change to a returned
    completeness record nor the loss of one from the caller's store moves the day."""

    natives, resolver, groups, chain = _liq_day()
    day = _derive_day(resolver, groups, chain)
    backing = dict(resolver.records)
    base = si.PersistedEvidenceResolver(records=backing)
    serving = Q.daily_cutoff_resolver(base, chain=chain, plan=PLAN, attempts=_by_sha(groups),
                                      derivations=day["derivations"])
    surfaces = [serving.resolve(d["surface_sha256"]) for d in day["derivations"]]

    def reduce():
        return si.aggregate_liquidation_utc_day(LIQ_DAY, [dict(s) for s in surfaces], resolver=serving)

    reduced = reduce()
    assert reduced["census_status"] == "COMPLETE"
    assert C._jsonable_output(reduced) == day["day_census"]
    evidence = surfaces[0]["completeness_evidence_sha256"]
    returned = serving.resolve(evidence)
    for value in returned.values():
        if isinstance(value, list):
            value.clear()  # a change to a returned record ...
    del backing[evidence]  # ... and the loss of the record from the caller's store
    with pytest.raises(si.ProspectiveSourceIntegrityError):
        base.resolve(evidence)
    assert C._jsonable_output(reduce()) == day["day_census"]  # ... move nothing
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="not in the resolver's verified snapshot"):
        serving.resolve(next(sha for sha in resolver.records if sha not in dict(serving._records)))


def test_an_unrelated_record_at_the_last_representable_hour_never_aborts_a_census() -> None:
    """S2R2-3: an extreme declared timestamp is a typed audit entry, never an untyped abort."""

    records, groups = _capture(DAY_START, 24)
    body = {k: v for k, v in records[0].items() if k != "record_sha256"}
    extreme = L._sealed({**body, "observation_time": datetime(9999, 12, 31, 23, 30, tzinfo=UTC)})
    groups[ORIGIN].append(_attempt(extreme, "extreme", family=C.FAMILY_OHLCV))
    chain = _chain(groups, genesis=DAY_START + HOUR + DELAY, head=ORIGIN)
    census = B.ohlcv_census(plan=PLAN, chain=chain, cutoff=ORIGIN, attempts=_by_sha(groups),
                            resolver=_resolver([*records, extreme]), first_hour=DAY_START, hour_count=24)
    assert census.scope.outcome == C.SCOPE_SELECTED
    (sha,) = [a["record_sha256"] for a in groups[ORIGIN] if a["native_record_sha256"] == extreme["record_sha256"]]
    assert sha in census.contradictory_attempts and sha in census.out_of_scope_attempts
    assert sha not in census.pre_epoch_attempts
    derivation = _derive("1d", DAY_START, [*records, extreme], groups, chain)
    for provider in PROVIDERS:
        (bar,) = _direct(records, provider, "1d", ORIGIN)
        assert derivation["providers"][provider]["bar"] == C._jsonable_output(bar.as_record())
