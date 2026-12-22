"""POSTP1-001V2R1 stage 1: the capture contract and the closure-table release ledger.

Deterministic and offline. CVD and market-cap evidence is built with V1's own
fixture helpers, and every scope result is compared with V1's certified
selector run directly on the same inputs.
"""

from __future__ import annotations

import random
from datetime import UTC, date, datetime, timedelta

import pytest

from btc_predictor.research import prospective_integration_corpus as v1
from btc_predictor.research import prospective_r1_capture as C
from btc_predictor.research import prospective_r1_ledger as L
from btc_predictor.research import prospective_source_integrity as si
from btc_predictor.research import us_equity_market_closures_v2 as t2
from btc_predictor.tests.test_prospective_integration_corpus import (
    _cvd_hour_completeness,
    _market_cap_request,
    _prospective_cvd_pair,
    _prospective_market_cap,
    _stream_interval,
)

# --------------------------------------------------------------------------- #
# The closure-table release ledger
# --------------------------------------------------------------------------- #

T2_SHA = L.GENESIS_DEFINITION_SHA256
GENESIS_PAYLOAD, GENESIS_REVIEW, GENESIS_ENTRY = L.genesis_release()


def _row(day: date, *, closure_type: str = "SCHEDULED_HOLIDAY", agreement: str = "ALL_VENUES_CLOSED"):
    """A synthetic frozen row, in the closure table's row shape."""

    venue_status = {venue: "CLOSED" for venue in t2.LISTING_VENUES}
    if agreement == "VENUE_DISAGREEMENT":
        venue_status["NASDAQ"] = "OPEN_OR_NOT_LISTED"
    return {"agreement": agreement, "closure_type": closure_type, "date": day.isoformat(),
            "official_name": "Synthetic", "venue_citations": {}, "venue_status": venue_status,
            "weekday": day.strftime("%A").upper()}


def _rows_lookup(tables: dict[str, tuple[dict, ...]]):
    def lookup(definition_sha256: str, start: date, end: date):
        if definition_sha256 == T2_SHA:
            return L.genesis_rows(definition_sha256, start, end)
        return tuple(row for row in tables[definition_sha256]
                     if start <= date.fromisoformat(row["date"]) <= end)

    return lookup


def _closure_dates(rows) -> frozenset[date]:
    return frozenset(date.fromisoformat(row["date"]) for row in rows if row["agreement"] == "ALL_VENUES_CLOSED")


def _release(
    sequence: int,
    *,
    version_id: str,
    predecessor: str,
    definition: str,
    start: date,
    end: date,
    kind: str,
    epoch: str,
    supersedes: str | None = None,
    verdict: str = L.VERDICT_PASS,
):
    payload = L.release_payload(
        version_id=version_id,
        predecessor_version_id=predecessor,
        definition_sha256=definition,
        coverage_start=start,
        coverage_end=end,
        kind=kind,
        epoch=epoch,
        supersedes_version_id=supersedes,
    )
    review = L.review_record(
        payload=payload,
        verdict=verdict,
        ticket=f"REVIEW-{version_id}",
        review_date="2027-06-01",
        review_session="synthetic",
    )
    return payload, review, L.ledger_entry(sequence=sequence, payload=payload, review=review)


T2_ROWS = L.genesis_rows(T2_SHA, date(2023, 1, 1), date(2027, 12, 31))
ROWS_2028 = tuple(_row(day) for day in (date(2028, 1, 17), date(2028, 4, 14), date(2028, 12, 25)))
T3_SHA, T4_SHA, A1_SHA, X1_SHA = ("3" * 64, "4" * 64, "a" * 64, "b" * 64)
EXTRA_2026 = date(2026, 10, 12)  # a synthetic in-coverage correction


def _ledger(*extra):
    entries = [GENESIS_ENTRY] + [entry for _, _, entry in extra]
    reviews = {GENESIS_REVIEW["record_sha256"]: GENESIS_REVIEW}
    reviews.update({review["record_sha256"]: review for _, review, _ in extra})
    return entries, reviews


def _verify(entries, reviews, tables=None, authorized=None):
    return L.verify_ledger(
        entries,
        review_records=reviews,
        authorized_review_sha256s=frozenset(authorized if authorized is not None else reviews),
        rows=_rows_lookup(tables or {}),
    )


T3 = _release(1, version_id="T3", predecessor=L.GENESIS_VERSION_ID, definition=T3_SHA,
              start=date(2023, 1, 1), end=date(2028, 12, 31), kind=L.KIND_EXTENSION, epoch=L.GENESIS_EPOCH)
T4 = _release(2, version_id="T4", predecessor="T3", definition=T4_SHA,
              start=date(2023, 1, 1), end=date(2028, 12, 31), kind=L.KIND_EXTENSION, epoch=L.GENESIS_EPOCH)
TABLES = {T3_SHA: T2_ROWS + ROWS_2028, T4_SHA: T2_ROWS + ROWS_2028}


def test_the_genesis_binds_the_reviewed_closure_table_v2() -> None:
    assert T2_SHA == t2.DEFINITION_SHA256
    assert L.GENESIS_VERSION_ID == t2.TABLE_VERSION
    assert (L.GENESIS_COVERAGE_START, L.GENESIS_COVERAGE_END) == (t2.COVERAGE_START, t2.COVERAGE_END)
    assert GENESIS_REVIEW["verdict"] == L.VERDICT_PASS
    assert GENESIS_REVIEW["ticket"] == "POSTP1-002V2A-T2"
    assert GENESIS_PAYLOAD["kind"] == L.KIND_GENESIS and GENESIS_PAYLOAD["epoch"] == L.GENESIS_EPOCH
    verified = _verify(*_ledger())
    assert [release.version_id for release in verified.releases] == [t2.TABLE_VERSION]


def test_the_digests_are_made_in_dependency_order() -> None:
    """R7-1: payload, then the review record, then the entry; no cycle."""

    assert GENESIS_REVIEW["release_payload_sha256"] == GENESIS_PAYLOAD["record_sha256"]
    assert GENESIS_REVIEW["definition_sha256"] == GENESIS_PAYLOAD["definition_sha256"]
    assert "entry_sha256" not in GENESIS_REVIEW and "ledger_entry_sha256" not in GENESIS_REVIEW
    assert GENESIS_ENTRY["review_record_sha256"] == GENESIS_REVIEW["record_sha256"]
    assert GENESIS_ENTRY["payload"] == GENESIS_PAYLOAD


@pytest.mark.parametrize(
    "case",
    ["unauthorized", "fail_verdict", "other_table", "other_payload", "not_genesis_first"],
)
def test_a_release_without_its_own_passing_review_refuses(case: str) -> None:
    payload, review, entry = T3
    entries, reviews = _ledger(T3)
    authorized = set(reviews)
    if case == "unauthorized":
        authorized.discard(review["record_sha256"])
    elif case == "fail_verdict":
        _, review, entry = _release(1, version_id="T3", predecessor=L.GENESIS_VERSION_ID,
                                    definition=T3_SHA, start=date(2023, 1, 1), end=date(2028, 12, 31),
                                    kind=L.KIND_EXTENSION, epoch=L.GENESIS_EPOCH, verdict=L.VERDICT_FAIL)
        entries, reviews = [GENESIS_ENTRY, entry], {**reviews, review["record_sha256"]: review}
        authorized = set(reviews)
    elif case == "other_table":
        other = L.review_record(payload={**payload}, verdict=L.VERDICT_PASS, ticket="X",
                                review_date="2027-06-01", review_session="s")
        forged = {**other, "definition_sha256": "9" * 64}
        forged = L._sealed(forged)
        entry = L.ledger_entry(sequence=1, payload=payload, review=forged)
        entries, reviews = [GENESIS_ENTRY, entry], {**reviews, forged["record_sha256"]: forged}
        authorized = set(reviews)
    elif case == "other_payload":
        other_payload = L.release_payload(version_id="T3x", predecessor_version_id=L.GENESIS_VERSION_ID,
                                          definition_sha256=T3_SHA, coverage_start=date(2023, 1, 1),
                                          coverage_end=date(2028, 12, 31), kind=L.KIND_EXTENSION,
                                          epoch=L.GENESIS_EPOCH)
        wrong = L.review_record(payload=other_payload, verdict=L.VERDICT_PASS, ticket="X",
                                review_date="2027-06-01", review_session="s")
        entry = L.ledger_entry(sequence=1, payload=payload, review=wrong)
        entries, reviews = [GENESIS_ENTRY, entry], {**reviews, wrong["record_sha256"]: wrong}
        authorized = set(reviews)
    elif case == "not_genesis_first":
        entries = [L.ledger_entry(sequence=0, payload=payload, review=review)]
    with pytest.raises(L.LedgerRefused):
        _verify(entries, reviews, TABLES, authorized)


def test_an_extension_must_reproduce_its_epochs_earlier_rows() -> None:
    _verify(*_ledger(T3), TABLES)
    dropped = {T3_SHA: tuple(r for r in T2_ROWS if r["date"] != "2026-12-25") + ROWS_2028}
    with pytest.raises(L.LedgerRefused, match="does not reproduce"):
        _verify(*_ledger(T3), dropped)


def test_an_extension_changing_a_row_but_not_its_date_refuses() -> None:
    """S1-5: continuity compares frozen rows, not closure dates."""

    retyped = tuple(
        {**row, "closure_type": "UNSCHEDULED_CLOSURE"} if row["date"] == "2026-12-25" else row
        for row in T2_ROWS
    )
    assert _closure_dates(retyped) == _closure_dates(T2_ROWS)  # same closure dates
    with pytest.raises(L.LedgerRefused, match="does not reproduce"):
        _verify(*_ledger(T3), {T3_SHA: retyped + ROWS_2028})


def test_identical_venue_disagreement_rows_compare_as_reproduced() -> None:
    disagreement = _row(date(2028, 7, 3), agreement="VENUE_DISAGREEMENT")
    base = T2_ROWS + ROWS_2028 + (disagreement,)
    t5 = _release(2, version_id="T5", predecessor="T3", definition="5" * 64,
                  start=date(2023, 1, 1), end=date(2029, 12, 31), kind=L.KIND_EXTENSION, epoch=L.GENESIS_EPOCH)
    tables = {T3_SHA: base, "5" * 64: base + (_row(date(2029, 1, 1)),)}
    _verify(*_ledger(T3, t5), tables)  # rows, not a decision-time closure lookup, are compared


def test_selection_takes_the_earliest_covering_version_within_the_bound_prefix() -> None:
    ledger = _verify(*_ledger(T3, T4), TABLES)
    genesis_head, t3_head, t4_head = ledger.heads
    pick = L.select_version(ledger, head=t4_head, epoch=L.GENESIS_EPOCH,
                            consulted_start=date(2028, 1, 3), consulted_end=date(2028, 2, 1))
    assert pick.version_id == "T3"  # earliest admissible covering version, not the newest
    pick_2026 = L.select_version(ledger, head=t4_head, epoch=L.GENESIS_EPOCH,
                                 consulted_start=date(2026, 3, 1), consulted_end=date(2026, 4, 1))
    assert pick_2026.version_id == t2.TABLE_VERSION
    with pytest.raises(L.BeyondCoverage, match="never implied open"):
        L.select_version(ledger, head=genesis_head, epoch=L.GENESIS_EPOCH,
                         consulted_start=date(2028, 1, 3), consulted_end=date(2028, 2, 1))


def test_omitting_a_release_changes_the_head_and_refuses() -> None:
    """With T3 omitted, T4 cannot stand in: the receipt's head no longer matches."""

    full = _verify(*_ledger(T3, T4), TABLES)
    receipt_head = full.heads[2]
    t4_without_t3 = _release(1, version_id="T4", predecessor=L.GENESIS_VERSION_ID, definition=T4_SHA,
                             start=date(2023, 1, 1), end=date(2028, 12, 31), kind=L.KIND_EXTENSION,
                             epoch=L.GENESIS_EPOCH)
    partial = _verify(*_ledger(t4_without_t3), TABLES)
    with pytest.raises(L.LedgerRefused, match="not a prefix"):
        partial.prefix_length(receipt_head)


def test_a_later_release_never_changes_an_earlier_refusal() -> None:
    ledger = _verify(*_ledger(T3), TABLES)
    assert L.verify_receipt_ledger_heads(ledger, [ledger.heads[0], ledger.heads[1]]) == (1, 2)
    with pytest.raises(L.BeyondCoverage):  # the earlier receipt bound only the genesis
        L.select_version(ledger, head=ledger.heads[0], epoch=L.GENESIS_EPOCH,
                         consulted_start=date(2028, 1, 3), consulted_end=date(2028, 1, 4))


@pytest.mark.parametrize("case", ["regress", "fork"])
def test_a_regressed_or_forked_receipt_head_refuses(case: str) -> None:
    ledger = _verify(*_ledger(T3), TABLES)
    if case == "regress":
        heads = [ledger.heads[1], ledger.heads[0]]
    else:
        forked = _release(1, version_id="T3-fork", predecessor=L.GENESIS_VERSION_ID, definition=T4_SHA,
                          start=date(2023, 1, 1), end=date(2028, 12, 31), kind=L.KIND_EXTENSION,
                          epoch=L.GENESIS_EPOCH)
        heads = [ledger.heads[0], L.ledger_head([GENESIS_ENTRY, forked[2]])]
    with pytest.raises(L.LedgerRefused):
        L.verify_receipt_ledger_heads(ledger, heads)


def test_an_amendment_becomes_its_new_epochs_baseline() -> None:
    a1 = _release(1, version_id="A1", predecessor=L.GENESIS_VERSION_ID, definition=A1_SHA,
                  start=date(2023, 1, 1), end=date(2027, 12, 31), kind=L.KIND_AMENDMENT,
                  epoch="EPOCH_1", supersedes=L.GENESIS_VERSION_ID)
    x1 = _release(2, version_id="X1", predecessor="A1", definition=X1_SHA,
                  start=date(2023, 1, 1), end=date(2028, 12, 31), kind=L.KIND_EXTENSION, epoch="EPOCH_1")
    tables = {A1_SHA: T2_ROWS + (_row(EXTRA_2026, closure_type="UNSCHEDULED_CLOSURE"),),
              X1_SHA: T2_ROWS + (_row(EXTRA_2026, closure_type="UNSCHEDULED_CLOSURE"),) + ROWS_2028}
    ledger = _verify(*_ledger(a1, x1), tables)
    head = ledger.heads[-1]
    in_new = L.select_version(ledger, head=head, epoch="EPOCH_1",
                              consulted_start=date(2026, 10, 1), consulted_end=date(2026, 10, 30))
    in_old = L.select_version(ledger, head=head, epoch=L.GENESIS_EPOCH,
                              consulted_start=date(2026, 10, 1), consulted_end=date(2026, 10, 30))
    assert in_new.version_id == "A1" and in_old.version_id == t2.TABLE_VERSION
    lookup = _rows_lookup(tables)
    assert EXTRA_2026 in _closure_dates(lookup(in_new.definition_sha256, date(2026, 10, 1), date(2026, 10, 30)))
    assert EXTRA_2026 not in _closure_dates(lookup(in_old.definition_sha256, date(2026, 10, 1), date(2026, 10, 30)))
    # an extension in the new epoch must reproduce the amended rows, not T2's
    stale = {**tables, X1_SHA: T2_ROWS + ROWS_2028}
    with pytest.raises(L.LedgerRefused, match="does not reproduce"):
        _verify(*_ledger(a1, x1), stale)


def test_the_ledger_contract_is_deterministic() -> None:
    assert si.digest(L.ledger_contract()) == si.digest(L.ledger_contract())
    assert L.ledger_contract()["genesis"]["entry"] == GENESIS_ENTRY


# --------------------------------------------------------------------------- #
# The capture plan
# --------------------------------------------------------------------------- #


PLAN = C.build_capture_plan("synthetic-acceptance-plan", C.frozen_plan_facts())


def test_every_plan_carries_the_facts_v1_states() -> None:
    families = sorted({fact["family"] for fact in C.frozen_plan_facts()})
    assert families == [C.FAMILY_MARKET_CAP, C.FAMILY_LIQUIDATIONS, C.FAMILY_OHLCV, C.FAMILY_CVD]
    ohlcv = {fact["identity"]["provider"] for fact in C.frozen_plan_facts() if fact["family"] == C.FAMILY_OHLCV}
    assert ohlcv == {"bitstamp", "coinbase", "bitfinex"}
    with pytest.raises(C.CaptureRefused, match="omits facts V1 states"):
        C.build_capture_plan("missing", C.frozen_plan_facts()[1:])


@pytest.mark.parametrize(
    "entry",
    [
        {"schedule": C.hourly_schedule(), "family": "nonexistent", "identity": {"provider": "p"}},
        {"schedule": {"kind": "INTERVAL", "period_seconds": 3600, "phase_seconds": 3600},
         "family": C.FAMILY_FUNDING,
         "identity": {"exchange": "e", "instrument": "i", "provider": "p", "symbol": "s"}},
        {"schedule": {"kind": "WEEKLY"}, "family": C.FAMILY_FUNDING,
         "identity": {"exchange": "e", "instrument": "i", "provider": "p", "symbol": "s"}},
        {"schedule": C.hourly_schedule(), "family": C.FAMILY_FUNDING, "identity": {"provider": "p"}},
    ],
)
def test_an_invalid_plan_entry_refuses(entry) -> None:
    with pytest.raises(C.CaptureRefused):
        C.build_capture_plan("bad", [*C.frozen_plan_facts(), entry])


def test_a_plan_instance_may_add_entries_for_silent_families() -> None:
    funding = {"schedule": {"kind": "INTERVAL", "period_seconds": 28800, "phase_seconds": 0},
               "family": C.FAMILY_FUNDING,
               "identity": {"exchange": "e", "instrument": "i", "provider": "p", "symbol": "s"}}
    plan = C.build_capture_plan("with-funding", [*C.frozen_plan_facts(), funding])
    assert len(plan["entries"]) == len(C.frozen_plan_facts()) + 1
    with pytest.raises(C.CaptureRefused, match="duplicate"):
        C.build_capture_plan("dup", [*C.frozen_plan_facts(), funding, funding])


# --------------------------------------------------------------------------- #
# The receipt chain
# --------------------------------------------------------------------------- #


START = datetime(2026, 1, 1, tzinfo=UTC)
CURRENT = START + timedelta(hours=20)
DECISION = CURRENT + timedelta(hours=1, minutes=5)
LEDGER_HEAD = L.ledger_head([GENESIS_ENTRY])
EPOCH = "synthetic-epoch-1"


# the epoch's genesis for the CVD fixtures: the hourly decision of the grid's first
# hour, so every fixture hour is in the epoch (Q32)
CVD_EPOCH = v1.decision_time_for(START, v1.STOP_HOURLY_CADENCE)


def _chain(attempt_groups, *, genesis=DECISION, plan=PLAN, epoch=None):
    """Hourly receipts from the epoch's genesis (``epoch``, by default ``genesis``):
    empty ones until ``genesis``, then one per attempt group."""

    start = genesis if epoch is None else epoch
    lead = int((genesis - start) / timedelta(hours=1))
    receipts, previous = [], None
    for sequence, group in enumerate([*([[]] * lead), *attempt_groups]):
        receipt = C.build_receipt(
            epoch_id=EPOCH,
            capture_plan_sha256=plan["record_sha256"],
            sequence=sequence,
            cutoff=C.scheduled_cutoff(start, sequence),
            previous_receipt_sha256=previous,
            attempt_sha256s=[a["record_sha256"] for a in group],
            ledger_head_sha256=LEDGER_HEAD,
        )
        receipts.append(receipt)
        previous = receipt["record_sha256"]
    return receipts


def _verified(receipts, *, genesis=None, plan=PLAN, head=None):
    return C.verify_receipt_chain(
        receipts,
        authorized_head_sha256=head or receipts[-1]["record_sha256"],
        epoch_id=EPOCH,
        capture_plan_sha256=plan["record_sha256"],
        genesis_cutoff=genesis if genesis is not None else C._parse(receipts[0]["cutoff"]),
    )


def _failure(n: int, key: str):
    return C.build_attempt(attempt_id=f"failure-{n}", family=C.FAMILY_CVD, kind=C.ATTEMPT_FAILURE,
                           covered_key_ids=[key], stage="TRANSPORT", reason="TIMEOUT")


def test_the_receipt_chain_verifies_against_the_authorized_head() -> None:
    key = C.key_id(C.FAMILY_CVD, C.plan_identities(PLAN, C.FAMILY_CVD)[0], CURRENT)
    groups = [[_failure(1, key)], [], [_failure(2, key)]]
    genesis = DECISION - timedelta(hours=2)
    chain = _verified(_chain(groups, genesis=genesis), genesis=genesis)
    assert len(chain.admitted_attempts(DECISION - timedelta(hours=2))) == 1
    assert len(chain.admitted_attempts(DECISION)) == 2
    assert chain.receipts[1]["attempt_sha256s"] == []  # an empty receipt is explicit


def test_a_rehashed_substitute_prefix_refuses_at_the_authorized_head() -> None:
    key = C.key_id(C.FAMILY_CVD, C.plan_identities(PLAN, C.FAMILY_CVD)[0], CURRENT)
    genesis = DECISION - timedelta(hours=1)
    honest = _chain([[_failure(1, key)], [_failure(2, key)]], genesis=genesis)
    substitute = _chain([[], [_failure(2, key)]], genesis=genesis)  # one attempt omitted, all rehashed
    _verified(substitute, genesis=genesis)  # internally consistent on its own
    with pytest.raises(C.CaptureRefused, match="authorized head"):
        _verified(substitute, genesis=genesis, head=honest[-1]["record_sha256"])


@pytest.mark.parametrize("case", ["gap", "other_plan", "other_epoch", "unbound", "twice"])
def test_a_broken_receipt_chain_refuses(case: str) -> None:
    key = C.key_id(C.FAMILY_CVD, C.plan_identities(PLAN, C.FAMILY_CVD)[0], CURRENT)
    genesis = DECISION - timedelta(hours=2)
    first, second = _failure(1, key), _failure(2, key)
    receipts = _chain([[first], [second], []], genesis=genesis)
    kwargs = {"genesis": genesis}
    if case == "gap":
        receipts = [receipts[0], receipts[2]]
    elif case == "other_plan":
        other = C.build_capture_plan("other", C.frozen_plan_facts())
        receipts = _chain([[first]], genesis=genesis, plan=other)
    elif case == "other_epoch":
        receipts[0] = L._sealed({**receipts[0], "epoch_id": "another-epoch"})
    elif case == "unbound":
        receipts[1] = L._sealed({**receipts[1], "previous_receipt_sha256": "0" * 64})
    elif case == "twice":
        receipts = _chain([[first], [first]], genesis=genesis)
    with pytest.raises(C.CaptureRefused):
        _verified(receipts, **kwargs)


def test_a_receipt_off_the_decision_schedule_refuses() -> None:
    with pytest.raises(C.CaptureRefused, match="HH:05"):
        C.build_receipt(epoch_id=EPOCH, capture_plan_sha256=PLAN["record_sha256"], sequence=0,
                        cutoff=DECISION + timedelta(minutes=1), previous_receipt_sha256=None,
                        attempt_sha256s=[], ledger_head_sha256=LEDGER_HEAD)


# --------------------------------------------------------------------------- #
# The CVD census against V1's certified selector
# --------------------------------------------------------------------------- #


def _cvd_identity(market_type: str) -> dict[str, str]:
    return {
        "instrument": v1.CVD_INSTRUMENT_BY_MARKET_TYPE[market_type],
        "market_type": market_type,
        "provider": v1.CVD_PROVIDER_BY_MARKET_TYPE[market_type],
    }


def _cvd_key(market_type: str, stamp: datetime) -> str:
    return C.key_id(C.FAMILY_CVD, _cvd_identity(market_type), stamp)


def _observation(native, n: int, family=C.FAMILY_CVD, key=None):
    record = native.as_record()
    if key is None:
        key = (_cvd_key(record["market_type"], record["observation_time"]) if family == C.FAMILY_CVD
               else _mcap_key(record["observation_time"]))
    return C.build_attempt(attempt_id=f"obs-{n}", family=family, kind=C.ATTEMPT_OBSERVATION,
                           covered_key_ids=[key], native_record_sha256=record["record_sha256"])


def _cvd_natives(*, late_spot_hour=None, skip=None, reconnect_spot_hour=None):
    natives = []
    for index in range(21):
        stamp = START + timedelta(hours=index)
        if index == skip:
            continue
        available = None
        if index == late_spot_hour:
            available = DECISION + timedelta(minutes=30)
        spot, perp = _prospective_cvd_pair(stamp, str(index + 1), str(-(index + 1)), available_at=available)
        if index == reconnect_spot_hour:
            completeness = v1.CvdHourCompleteness(
                spot=_stream_interval(v1.CVD_SPOT_PROVIDER_ID, stamp,
                                      epoch_ended_at=stamp + timedelta(minutes=59), end_reason="RECONNECT"),
                perp=_cvd_hour_completeness(stamp, spot_value="1", perp_value=str(-(index + 1))).perp,
            )
            spot = v1.ProspectiveCvdAggregateObservation(completeness=completeness, market_type="spot", revision=1)
        natives.extend([spot, perp])
    return natives


def _census(natives, attempts, *, extra_records=None, cutoff=DECISION, groups=None):
    resolver = si.PersistedEvidenceResolver.from_objects(*natives)
    if extra_records:
        resolver = si.PersistedEvidenceResolver(records={**resolver.records, **extra_records})
    chain = _verified(_chain(groups or [attempts], epoch=CVD_EPOCH))
    return C.run_census(
        family=C.FAMILY_CVD, plan=PLAN, chain=chain, cutoff=cutoff,
        attempts={a["record_sha256"]: a for a in attempts}, resolver=resolver,
        scope_arguments={"current_observation_time": CURRENT},
    ), resolver


def _direct_cvd(natives, resolver):
    return v1.select_contiguous_cvd_window(natives, current_observation_time=CURRENT,
                                           decision_time=DECISION, resolver=resolver)


def test_a_complete_cvd_grid_is_selected_as_v1_selects_it() -> None:
    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    census, resolver = _census(natives, attempts)
    assert census.scope.refused is False
    assert census.scope.outputs == _direct_cvd(natives, resolver)
    assert len(census.key_outcomes) == 42
    assert set(census.key_outcomes.values()) == {C.OUTCOME_ELIGIBLE_USABLE}
    assert set(census.key_roles.values()) == {C.ROLE_SELECTED}


def test_one_late_key_is_not_yet_available_and_the_window_refuses_natively() -> None:
    natives = _cvd_natives(late_spot_hour=7)
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    census, resolver = _census(natives, attempts)
    late = _cvd_key("spot", START + timedelta(hours=7))
    assert census.key_outcomes[late] == C.OUTCOME_NOT_YET_AVAILABLE
    assert census.scope.refused and "CVD_CONTIGUOUS_GRID_INCOMPLETE" in census.scope.reason
    with pytest.raises(v1.ProspectiveCorpusError, match="CVD_CONTIGUOUS_GRID_INCOMPLETE"):
        _direct_cvd(natives, resolver)
    assert census.key_roles[late] == C.ROLE_SCOPE_REFUSED


def test_a_failure_then_a_successful_retry_is_observed_with_the_failure_kept() -> None:
    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    key = _cvd_key("spot", START + timedelta(hours=3))
    failure = _failure(99, key)
    census, _ = _census(natives, [failure, *attempts])
    assert census.key_outcomes[key] == C.OUTCOME_ELIGIBLE_USABLE
    assert failure["record_sha256"] in census.attempts_by_key[key]
    assert census.scope.refused is False


def test_a_contradictory_revision_refuses_the_scope_as_v1_does() -> None:
    """R7-2: the label never filters; V1's own replay refuses the window."""

    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    target = natives[6].as_record()  # spot, hour 3
    tampered = {k: v for k, v in target.items() if k != "record_sha256"}
    tampered["revision"] = 2
    tampered["cvd_usd"] = "123456"
    tampered_sha = si.digest(tampered)
    bad = C.build_attempt(attempt_id="obs-bad", family=C.FAMILY_CVD, kind=C.ATTEMPT_OBSERVATION,
                          covered_key_ids=[_cvd_key("spot", START + timedelta(hours=3))],
                          native_record_sha256=tampered_sha)
    census, resolver = _census(natives, [*attempts, bad],
                               extra_records={tampered_sha: {**tampered, "record_sha256": tampered_sha}})
    key = _cvd_key("spot", START + timedelta(hours=3))
    assert census.scope.refused
    assert census.key_outcomes[key] == C.OUTCOME_ELIGIBLE_USABLE
    assert census.key_roles[key] == C.ROLE_SCOPE_REFUSED
    assert census.contradictory_attempts == (bad["record_sha256"],)
    with pytest.raises((v1.ProspectiveCorpusError, si.ProspectiveSourceIntegrityError)):
        v1.select_contiguous_cvd_window([*natives, C._NativeRecord({**tampered, "record_sha256": tampered_sha})],
                                        current_observation_time=CURRENT, decision_time=DECISION,
                                        resolver=resolver)


def test_a_key_with_only_a_contradictory_record_is_contradictory() -> None:
    natives = _cvd_natives(skip=5)
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    key = _cvd_key("spot", START + timedelta(hours=5))
    bad = C.build_attempt(attempt_id="obs-bad", family=C.FAMILY_CVD, kind=C.ATTEMPT_OBSERVATION,
                          covered_key_ids=[key], native_record_sha256="e" * 64)
    census, _ = _census(natives, [*attempts, bad])
    assert census.key_outcomes[key] == C.OUTCOME_CONTRADICTORY
    assert census.scope.refused and "UNRESOLVABLE" in census.scope.reason


def test_a_reconnect_hour_is_eligible_but_unusable() -> None:
    natives = _cvd_natives(reconnect_spot_hour=9)
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    census, resolver = _census(natives, attempts)
    key = _cvd_key("spot", START + timedelta(hours=9))
    assert census.key_outcomes[key] == C.OUTCOME_ELIGIBLE_UNUSABLE
    assert census.scope.refused and "CVD_CONTIGUOUS_GRID_INCOMPLETE" in census.scope.reason
    with pytest.raises(v1.ProspectiveCorpusError, match="CVD_CONTIGUOUS_GRID_INCOMPLETE"):
        _direct_cvd(natives, resolver)


def test_a_winning_tie_refuses_the_scope_as_v1_does() -> None:
    natives = _cvd_natives()
    stamp = START + timedelta(hours=12)
    original_available = natives[24].as_record()["available_at"]
    spot2, perp2 = _prospective_cvd_pair(stamp, "777", "-777", available_at=original_available, revision=2)
    natives = [*natives, spot2, perp2]
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    census, resolver = _census(natives, attempts)
    assert census.scope.refused and "share one available_at" in census.scope.reason
    with pytest.raises(v1.ProspectiveCorpusError, match="share one available_at"):
        _direct_cvd(natives, resolver)


def test_adverse_and_unattempted_keys() -> None:
    natives = _cvd_natives(skip=4)
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    adverse = C.build_attempt(attempt_id="adv", family=C.FAMILY_CVD, kind=C.ATTEMPT_ADVERSE,
                              covered_key_ids=[_cvd_key("spot", START + timedelta(hours=4))],
                              native_record_sha256=None, reason="PROVIDER_REFUSED")
    census, _ = _census(natives, [*attempts, adverse])
    assert census.key_outcomes[_cvd_key("spot", START + timedelta(hours=4))] == C.OUTCOME_ADVERSE
    assert census.key_outcomes[_cvd_key("perp", START + timedelta(hours=4))] == C.OUTCOME_UNATTEMPTED
    assert census.key_roles[_cvd_key("perp", START + timedelta(hours=4))] == C.ROLE_SCOPE_REFUSED


def test_the_census_does_not_depend_on_attempt_or_receipt_order() -> None:
    natives = _cvd_natives(late_spot_hour=2)
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    first, _ = _census(natives, attempts)
    shuffled = attempts[:]
    random.Random(8675309).shuffle(shuffled)
    second, _ = _census(natives, shuffled)
    assert first.as_record() == second.as_record()


def test_the_census_refuses_a_plan_the_chain_does_not_bind() -> None:
    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    other = C.build_capture_plan("other", C.frozen_plan_facts())
    chain = _verified(_chain([attempts]))
    with pytest.raises(C.CaptureRefused, match="not the plan"):
        C.run_census(family=C.FAMILY_CVD, plan=other, chain=chain, cutoff=DECISION,
                     attempts={a["record_sha256"]: a for a in attempts},
                     resolver=si.PersistedEvidenceResolver.from_objects(*natives),
                     scope_arguments={"current_observation_time": CURRENT})


def test_an_attempt_admitted_later_is_not_seen_at_an_earlier_cutoff() -> None:
    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    late_attempt = attempts[10]
    early = [a for a in attempts if a is not late_attempt]
    genesis = DECISION
    receipts = _chain([early, [late_attempt]], genesis=genesis, epoch=CVD_EPOCH)
    chain = _verified(receipts)
    resolver = si.PersistedEvidenceResolver.from_objects(*natives)
    census = C.run_census(family=C.FAMILY_CVD, plan=PLAN, chain=chain, cutoff=DECISION,
                          attempts={a["record_sha256"]: a for a in attempts}, resolver=resolver,
                          scope_arguments={"current_observation_time": CURRENT})
    missing_key = late_attempt["covered_key_ids"][0]
    assert census.key_outcomes[missing_key] == C.OUTCOME_UNATTEMPTED
    assert census.scope.refused


# --------------------------------------------------------------------------- #
# The market-cap census against V1's certified selector
# --------------------------------------------------------------------------- #


MCAP_IDENTITY = {
    "provider": v1.MARKET_CAP_PROVIDER_ID,
    "series_id": v1.MARKET_CAP_SERIES_ID,
    "series_type": v1.MARKET_CAP_SERIES_TYPE,
}
MCAP_DECISION = datetime(2026, 3, 10, 1, 5, tzinfo=UTC)
# the epoch's genesis for the market-cap fixtures: its first required date is the
# oldest fixture date, so every fixture date is in the epoch (Q32)
MCAP_EPOCH = MCAP_DECISION - timedelta(days=2)


def _mcap_key(stamp: datetime) -> str:
    return C.key_id(C.FAMILY_MARKET_CAP, MCAP_IDENTITY, stamp)


def _mcap_natives(*, late_required=False):
    required = v1.required_market_cap_observation_time(MCAP_DECISION)
    natives = []
    for offset in range(3):
        stamp = required - timedelta(days=offset)
        available = stamp + timedelta(days=1, minutes=46)
        if offset == 0 and late_required:
            # a valid response from the next day's 00:45 poll cycle, after the decision
            available = stamp + timedelta(days=2, minutes=46)
        natives.append(_prospective_market_cap(stamp, str(1_000_000_000 + offset), available_at=available))
    return required, natives


def _mcap_census(natives):
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    resolver = si.PersistedEvidenceResolver.from_objects(*natives)
    chain = C.verify_receipt_chain(
        _chain([attempts], genesis=MCAP_DECISION, epoch=MCAP_EPOCH),
        authorized_head_sha256=_chain([attempts], genesis=MCAP_DECISION, epoch=MCAP_EPOCH)[-1]["record_sha256"],
        epoch_id=EPOCH, capture_plan_sha256=PLAN["record_sha256"], genesis_cutoff=MCAP_EPOCH,
    )
    census = C.run_census(family=C.FAMILY_MARKET_CAP, plan=PLAN, chain=chain, cutoff=MCAP_DECISION,
                          attempts={a["record_sha256"]: a for a in attempts}, resolver=resolver,
                          scope_arguments={})
    return census, resolver


def test_the_market_cap_census_selects_as_v1_selects() -> None:
    required, natives = _mcap_natives()
    census, resolver = _mcap_census(natives)
    assert census.scope.refused is False
    direct = v1.select_market_cap_revisions_for_decision(natives, decision_time=MCAP_DECISION,
                                                         resolver=resolver)
    assert census.scope.outputs == direct
    assert census.key_roles[_mcap_key(required)] == C.ROLE_SELECTED


def test_a_late_only_required_market_cap_observation() -> None:
    required, natives = _mcap_natives(late_required=True)
    census, resolver = _mcap_census(natives)
    assert census.key_outcomes[_mcap_key(required)] == C.OUTCOME_NOT_YET_AVAILABLE
    assert census.scope.refused and "MARKET_CAP_REQUIRED_OBSERVATION_MISSING" in census.scope.reason
    with pytest.raises(v1.ProspectiveCorpusError, match="MARKET_CAP_REQUIRED_OBSERVATION_MISSING"):
        v1.select_market_cap_revisions_for_decision(natives, decision_time=MCAP_DECISION, resolver=resolver)


def test_the_capture_contract_is_deterministic_and_states_the_trust_obligation() -> None:
    contract = C.capture_contract()
    assert si.digest(contract) == si.digest(C.capture_contract())
    assert "POSTP1-004" in contract["trust_obligation"]
    assert contract["capture_outcomes_in_order"][0] == C.OUTCOME_ELIGIBLE_USABLE
    assert contract["capture_outcomes_in_order"][-1] == C.OUTCOME_UNATTEMPTED
    assert "_market_cap_request" in globals()  # the V1 fixture builders are reused, not copied


# --------------------------------------------------------------------------- #
# Stage 1 review findings S1-1..S1-7
# --------------------------------------------------------------------------- #


def test_a_verified_chain_ignores_later_changes_to_the_callers_objects() -> None:
    """S1-1: the authority check binds the exact content later consumed."""

    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    late = attempts[10]
    receipts = _chain([[a for a in attempts if a is not late], [late]])
    chain = _verified(receipts)
    before = chain.admitted_attempts(DECISION)
    receipts[0]["attempt_sha256s"].append(late["record_sha256"])  # mutate the caller's copy
    exposed = chain.receipt_at(DECISION)
    exposed["attempt_sha256s"].append("f" * 64)  # mutate a returned copy
    assert chain.admitted_attempts(DECISION) == before
    assert late["record_sha256"] not in chain.admitted_attempts(DECISION)


def test_an_edited_plan_carrying_its_old_digest_refuses_at_use() -> None:
    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    edited = {**PLAN, "entries": [e for e in PLAN["entries"]
                                  if not (e["family"] == C.FAMILY_CVD and e["identity"]["market_type"] == "spot")]}
    with pytest.raises(C.CaptureRefused, match="does not reproduce"):
        C.run_census(family=C.FAMILY_CVD, plan=edited, chain=_verified(_chain([attempts])), cutoff=DECISION,
                     attempts={a["record_sha256"]: a for a in attempts},
                     resolver=si.PersistedEvidenceResolver.from_objects(*natives),
                     scope_arguments={"current_observation_time": CURRENT})


def test_an_observation_bound_to_the_wrong_key_refuses_the_scope() -> None:
    """S1-2: a native record not observing its committed key reaches the scope's integrity result."""

    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    wrong = _observation(natives[6], 6, key=_cvd_key("spot", START + timedelta(hours=4)))  # hour 3 record
    attempts[6] = wrong
    census, _ = _census(natives, attempts)
    assert census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED
    assert census.scope.reason.startswith("CAPTURE_KEY_MISMATCH")
    assert census.key_mismatch_attempts == (wrong["record_sha256"],)


def test_the_census_and_the_selector_share_one_derived_scope() -> None:
    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    census, _ = _census(natives, attempts)
    assert len(census.scope_keys) == 42 == len(census.selected_native_sha256s)
    with pytest.raises(TypeError):
        C.run_census(family=C.FAMILY_CVD, plan=PLAN, chain=_verified(_chain([attempts])), cutoff=DECISION,
                     attempts={}, resolver=si.PersistedEvidenceResolver.from_objects(*natives),
                     scope_arguments={"current_observation_time": CURRENT},
                     scope_times=C.cvd_scope_times(DECISION, current_observation_time=CURRENT))


def test_two_attempts_naming_one_native_revision_refuse_as_v1_does() -> None:
    """S1-3: no deduplication; V1's duplicate-revision rule decides."""

    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    again = C.build_attempt(attempt_id="obs-again", family=C.FAMILY_CVD, kind=C.ATTEMPT_OBSERVATION,
                            covered_key_ids=attempts[8]["covered_key_ids"],
                            native_record_sha256=attempts[8]["native_record_sha256"])
    census, resolver = _census(natives, [*attempts, again])
    assert census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED
    assert "duplicate CVD revision identity" in census.scope.reason
    with pytest.raises(v1.ProspectiveCorpusError, match="duplicate CVD revision identity"):
        v1.select_contiguous_cvd_window([*natives, natives[8]], current_observation_time=CURRENT,
                                        decision_time=DECISION, resolver=resolver)


def test_a_native_record_under_an_adverse_label_still_reaches_the_selector() -> None:
    """S1-3: a collector's label never decides whether native evidence is checked."""

    required, natives = _mcap_natives()
    tie = _prospective_market_cap(required, "2000000000",
                                  available_at=natives[0].as_record()["available_at"], revision="2")
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    adverse = C.build_attempt(attempt_id="adv-native", family=C.FAMILY_MARKET_CAP, kind=C.ATTEMPT_ADVERSE,
                              covered_key_ids=[_mcap_key(required)],
                              native_record_sha256=tie.as_record()["record_sha256"], reason="COLLECTOR_SAID_ADVERSE")
    resolver = si.PersistedEvidenceResolver.from_objects(*natives, tie)
    all_attempts = [*attempts, adverse]
    receipts = _chain([all_attempts], genesis=MCAP_DECISION, epoch=MCAP_EPOCH)
    chain = C.verify_receipt_chain(receipts, authorized_head_sha256=receipts[-1]["record_sha256"], epoch_id=EPOCH,
                                   capture_plan_sha256=PLAN["record_sha256"], genesis_cutoff=MCAP_EPOCH)
    census = C.run_census(family=C.FAMILY_MARKET_CAP, plan=PLAN, chain=chain, cutoff=MCAP_DECISION,
                          attempts={a["record_sha256"]: a for a in all_attempts}, resolver=resolver,
                          scope_arguments={})
    assert census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED and "share one available_at" in census.scope.reason
    with pytest.raises(v1.ProspectiveCorpusError, match="share one available_at"):
        v1.select_market_cap_revisions_for_decision([*natives, tie], decision_time=MCAP_DECISION, resolver=resolver)


def test_a_plan_cannot_change_a_family_v1_fixes() -> None:
    """S1-4: V1's stated families are frozen exactly."""

    extra_cvd = {"family": C.FAMILY_CVD, "schedule": C.hourly_schedule(),
                 "identity": {"instrument": "XBT/EUR", "market_type": "spot", "provider": "other"}}
    with pytest.raises(C.CaptureRefused, match="changes a family V1 fixes"):
        C.build_capture_plan("extra", [*C.frozen_plan_facts(), extra_cvd])
    bitstamp = next(f for f in C.frozen_plan_facts()
                    if f["family"] == C.FAMILY_OHLCV and f["identity"]["provider"] == "bitstamp")
    second = {**bitstamp, "schedule": {"kind": "INTERVAL", "period_seconds": 86400, "phase_seconds": 0}}
    with pytest.raises(C.CaptureRefused, match="two schedules"):
        C.build_capture_plan("second", [*C.frozen_plan_facts(), second])


def test_the_plan_schedules_express_v1s_poll_clock_and_any_interval() -> None:
    mcap = next(f for f in C.frozen_plan_facts() if f["family"] == C.FAMILY_MARKET_CAP)
    assert mcap["schedule"] == {
        "attempt_offsets_minutes": [0, 5, 10], "hard_cutoff_minute": 56, "kind": "DAILY_POLL",
        "poll_hour": 0, "poll_minute": 45, "response_timeout_seconds": 45,
    }
    assert mcap["schedule"]["poll_minute"] == v1.MARKET_CAP_POLL_MINUTE
    bad_poll = {"family": C.FAMILY_GENERIC, "identity": {"provider": "p", "series_id": "VIX", "series_type": "macro"},
                "schedule": {**C.market_cap_poll_schedule(), "poll_minute": 30}}
    with pytest.raises(C.CaptureRefused, match="poll clock"):
        C.build_capture_plan("bad-poll", [*C.frozen_plan_facts(), bad_poll])
    eight_hours = {"family": C.FAMILY_FUNDING, "schedule": {"kind": "INTERVAL", "period_seconds": 28800,
                                                            "phase_seconds": 0},
                   "identity": {"exchange": "e", "instrument": "i", "provider": "p", "symbol": "s"}}
    C.build_capture_plan("funding-8h", [*C.frozen_plan_facts(), eight_hours])


def test_the_census_record_carries_the_selected_evidence_and_its_provenance() -> None:
    """S1-6: different selections and attempts give different records."""

    required, natives = _mcap_natives()
    first, _ = _mcap_census(natives)
    changed = [_prospective_market_cap(required, "1234567890",
                                       available_at=natives[0].as_record()["available_at"]), *natives[1:]]
    second, _ = _mcap_census(changed)
    a, b = first.as_record(), second.as_record()
    assert a["scope_outcome"] == C.SCOPE_SELECTED
    assert a["selected_native_sha256s"] == sorted(n.as_record()["record_sha256"] for n in natives)
    assert a["receipt_sha256"] and a["plan_sha256"] == PLAN["record_sha256"]
    assert a["record_sha256"] != b["record_sha256"]
    assert a["scope_outputs"] != b["scope_outputs"]


def test_missing_input_and_integrity_refusals_are_typed() -> None:
    _, late = _mcap_natives(late_required=True)
    missing, _ = _mcap_census(late)
    assert missing.scope.outcome == C.SCOPE_MISSING_INPUT
    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    again = C.build_attempt(attempt_id="obs-again", family=C.FAMILY_CVD, kind=C.ATTEMPT_OBSERVATION,
                            covered_key_ids=attempts[8]["covered_key_ids"],
                            native_record_sha256=attempts[8]["native_record_sha256"])
    integrity, _ = _census(natives, [*attempts, again])
    assert integrity.scope.outcome == C.SCOPE_INTEGRITY_REFUSED


def test_a_malformed_sealed_native_record_is_a_typed_refusal() -> None:
    """S1-7: nothing escapes the census as an untyped exception."""

    required, natives = _mcap_natives()
    record = natives[0].as_record()
    body = {k: v for k, v in record.items() if k not in ("record_sha256", "validated_response_sha256")}
    malformed_sha = si.digest(body)
    malformed = {**body, "record_sha256": malformed_sha}
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives[1:], 1)]
    bad = C.build_attempt(attempt_id="obs-malformed", family=C.FAMILY_MARKET_CAP, kind=C.ATTEMPT_OBSERVATION,
                          covered_key_ids=[_mcap_key(required)], native_record_sha256=malformed_sha)
    all_attempts = [*attempts, bad]
    base = si.PersistedEvidenceResolver.from_objects(*natives)
    resolver = si.PersistedEvidenceResolver(records={**base.records, malformed_sha: malformed})
    receipts = _chain([all_attempts], genesis=MCAP_DECISION, epoch=MCAP_EPOCH)
    chain = C.verify_receipt_chain(receipts, authorized_head_sha256=receipts[-1]["record_sha256"], epoch_id=EPOCH,
                                   capture_plan_sha256=PLAN["record_sha256"], genesis_cutoff=MCAP_EPOCH)
    census = C.run_census(family=C.FAMILY_MARKET_CAP, plan=PLAN, chain=chain, cutoff=MCAP_DECISION,
                          attempts={a["record_sha256"]: a for a in all_attempts}, resolver=resolver,
                          scope_arguments={})
    assert census.key_outcomes[_mcap_key(required)] == C.OUTCOME_CONTRADICTORY
    assert census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED
    assert bad["record_sha256"] in census.contradictory_attempts


# --------------------------------------------------------------------------- #
# Stage 1 re-review 1 findings S1R1-1..S1R1-5
# --------------------------------------------------------------------------- #


def _mcap_run(natives, attempts, *, extra_records=None, epoch=MCAP_EPOCH):
    resolver = si.PersistedEvidenceResolver.from_objects(*natives)
    if extra_records:
        resolver = si.PersistedEvidenceResolver(records={**resolver.records, **extra_records})
    receipts = _chain([attempts], genesis=MCAP_DECISION, epoch=epoch)
    chain = C.verify_receipt_chain(receipts, authorized_head_sha256=receipts[-1]["record_sha256"], epoch_id=EPOCH,
                                   capture_plan_sha256=PLAN["record_sha256"], genesis_cutoff=epoch)
    return C.run_census(family=C.FAMILY_MARKET_CAP, plan=PLAN, chain=chain, cutoff=MCAP_DECISION,
                        attempts={a["record_sha256"]: a for a in attempts}, resolver=resolver,
                        scope_arguments={}), resolver


def test_an_older_date_in_scope_still_reaches_the_certified_selector() -> None:
    """S1R1-1: V1 receives every admitted native record through the required date."""

    required, natives = _mcap_natives()
    older = required - timedelta(days=2)
    tie = _prospective_market_cap(older, "1999999999",
                                  available_at=natives[2].as_record()["available_at"], revision="2")
    natives = [*natives, tie]
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    census, resolver = _mcap_run(natives, attempts)
    assert census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED and "share one available_at" in census.scope.reason
    with pytest.raises(v1.ProspectiveCorpusError, match="share one available_at"):
        v1.select_market_cap_revisions_for_decision(natives, decision_time=MCAP_DECISION, resolver=resolver)


def test_an_unusable_twin_does_not_block_binding_a_valid_winner() -> None:
    """S1R1-2: the winner is bound under V1's own eligibility rules."""

    natives = _cvd_natives()
    stamp = START + timedelta(hours=11)
    winner = natives[22].as_record()  # spot, hour 11
    completeness = v1.CvdHourCompleteness(
        spot=_stream_interval(v1.CVD_SPOT_PROVIDER_ID, stamp, epoch_ended_at=stamp + timedelta(minutes=59),
                              end_reason="RECONNECT", finalized_at=winner["available_at"]),
        perp=_cvd_hour_completeness(stamp, spot_value="1", perp_value="-12",
                                    finalized_at=winner["available_at"]).perp,
    )
    twin = v1.ProspectiveCvdAggregateObservation(completeness=completeness, market_type="spot", revision=2)
    assert twin.as_record()["available_at"] == winner["available_at"]
    natives = [*natives, twin]
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    census, resolver = _census(natives, attempts)
    assert census.scope.outcome == C.SCOPE_SELECTED
    assert len(_direct_cvd(natives, resolver)) == 42
    assert winner["record_sha256"] in census.selected_native_sha256s
    assert twin.as_record()["record_sha256"] not in census.selected_native_sha256s


def test_an_attempt_declaring_a_false_extra_key_refuses_the_scope() -> None:
    """S1R1-3: a wired native record's attempt declares exactly its key."""

    required, natives = _mcap_natives()
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    padded = C.build_attempt(attempt_id="obs-padded", family=C.FAMILY_MARKET_CAP, kind=C.ATTEMPT_OBSERVATION,
                             covered_key_ids=[_mcap_key(required), _mcap_key(required + timedelta(days=5))],
                             native_record_sha256=attempts[0]["native_record_sha256"])
    attempts[0] = padded
    census, _ = _mcap_run(natives, attempts)
    assert census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED and census.scope.reason.startswith("CAPTURE_KEY_MISMATCH")
    assert census.key_mismatch_attempts == (padded["record_sha256"],)


def test_a_sealed_observation_without_its_native_record_refuses_the_scope() -> None:
    required, natives = _mcap_natives()
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    hollow = L._sealed({**{k: v for k, v in attempts[1].items() if k != "record_sha256"},
                        "attempt_id": "obs-hollow", "native_record_sha256": None})
    census, _ = _mcap_run(natives, [*attempts, hollow])
    assert census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED
    assert census.scope.reason.startswith("CAPTURE_ATTEMPT_MALFORMED")
    assert census.malformed_attempts == (hollow["record_sha256"],)


def test_changing_a_returned_fact_never_changes_the_frozen_schedule() -> None:
    """S1R1-4: the poll clock's authority is V1's constants; exports are detached."""

    fact = next(f for f in C.frozen_plan_facts() if f["family"] == C.FAMILY_MARKET_CAP)
    fact["schedule"]["attempt_offsets_minutes"].append(11)
    C.market_cap_poll_schedule()["attempt_offsets_minutes"].append(12)
    assert C.market_cap_poll_schedule()["attempt_offsets_minutes"] == [0, 5, 10]
    with pytest.raises(C.CaptureRefused):
        C.build_capture_plan("mutated", [*(f for f in C.frozen_plan_facts() if f["family"] != C.FAMILY_MARKET_CAP),
                                         fact])
    C.build_capture_plan("still-valid", C.frozen_plan_facts())


def test_a_later_receipt_never_changes_an_earlier_census() -> None:
    """S1R1-5: the census binds its own receipt, not the chain's later tip."""

    required, natives = _mcap_natives()
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    resolver = si.PersistedEvidenceResolver.from_objects(*natives)
    records = []
    for groups in ([attempts], [attempts, []]):
        receipts = _chain(groups, genesis=MCAP_DECISION, epoch=MCAP_EPOCH)
        chain = C.verify_receipt_chain(receipts, authorized_head_sha256=receipts[-1]["record_sha256"],
                                       epoch_id=EPOCH, capture_plan_sha256=PLAN["record_sha256"],
                                       genesis_cutoff=MCAP_EPOCH)
        census = C.run_census(family=C.FAMILY_MARKET_CAP, plan=PLAN, chain=chain, cutoff=MCAP_DECISION,
                              attempts={a["record_sha256"]: a for a in attempts}, resolver=resolver,
                              scope_arguments={})
        records.append(census.as_record())
    assert records[0] == records[1]


# --------------------------------------------------------------------------- #
# Stage 1 re-review 2 findings S1R2-1..S1R2-4
# --------------------------------------------------------------------------- #


def test_every_selected_market_cap_date_has_a_key() -> None:
    """S1R2-1: the census keys span every date through the required date."""

    required, natives = _mcap_natives()
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    census, _ = _mcap_run(natives, attempts)
    assert census.scope.outcome == C.SCOPE_SELECTED
    assert len(census.selected_native_sha256s) == 3 == len(census.scope_keys)
    for offset in range(3):
        assert census.key_roles[_mcap_key(required - timedelta(days=offset))] == C.ROLE_SELECTED


def test_an_old_cvd_contradiction_outside_the_grid_does_not_refuse_a_later_window() -> None:
    """S1R2-2: CVD's scope is its 21-hour grid."""

    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    earlier = START - timedelta(hours=1)
    spot_old, _ = _prospective_cvd_pair(earlier, "5", "-5")
    old = spot_old.as_record()
    tampered = {k: v for k, v in old.items() if k != "record_sha256"}
    tampered["cvd_usd"] = "999999"
    tampered_sha = si.digest(tampered)
    bad = C.build_attempt(attempt_id="obs-old-bad", family=C.FAMILY_CVD, kind=C.ATTEMPT_OBSERVATION,
                          covered_key_ids=[_cvd_key("spot", earlier)], native_record_sha256=tampered_sha)
    resolver = si.PersistedEvidenceResolver.from_objects(*natives, spot_old)
    resolver = si.PersistedEvidenceResolver(records={**resolver.records,
                                                     tampered_sha: {**tampered, "record_sha256": tampered_sha}})
    genesis = DECISION - timedelta(hours=1)
    # the epoch starts at the older hour's own origin: the hour is in the epoch but
    # outside the grid, so only the grid boundary is tested here (S2R1-5)
    older_origin = v1.decision_time_for(earlier, v1.STOP_HOURLY_CADENCE)
    receipts = _chain([[bad], attempts], genesis=genesis, epoch=older_origin)
    chain = _verified(receipts)
    assert chain.genesis_cutoff == older_origin
    census = C.run_census(family=C.FAMILY_CVD, plan=PLAN, chain=chain, cutoff=DECISION,
                          attempts={a["record_sha256"]: a for a in [bad, *attempts]}, resolver=resolver,
                          scope_arguments={"current_observation_time": CURRENT})
    assert census.scope.outcome == C.SCOPE_SELECTED
    assert len(census.selected_native_sha256s) == 42 == len(_direct_cvd(natives, resolver))
    assert bad["record_sha256"] in census.contradictory_attempts
    assert census.pre_epoch_attempts == ()
    assert bad["record_sha256"] in census.out_of_scope_attempts


@pytest.mark.parametrize("covered", [[{}], None, "omit"])
def test_a_malformed_key_list_is_a_typed_refusal(covered) -> None:
    """S1R2-3: no malformed envelope aborts replay."""

    required, natives = _mcap_natives()
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    body = {k: v for k, v in attempts[1].items() if k != "record_sha256"}
    body["attempt_id"] = "obs-broken"
    if covered == "omit":
        body.pop("covered_key_ids")
    else:
        body["covered_key_ids"] = covered
    broken = L._sealed(body)
    census, _ = _mcap_run(natives, [*attempts, broken])
    assert census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED
    assert census.malformed_attempts == (broken["record_sha256"],)


def test_a_hollow_observation_marks_its_key_contradictory_not_unattempted() -> None:
    required, natives = _mcap_natives()
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    older = required - timedelta(days=1)
    kept = [a for a in attempts if a["covered_key_ids"] != [_mcap_key(older)]]
    hollow = L._sealed({"attempt_id": "obs-hollow", "covered_key_ids": [_mcap_key(older)],
                        "family": C.FAMILY_MARKET_CAP, "kind": C.ATTEMPT_OBSERVATION,
                        "native_record_sha256": None, "reason": None, "schema_version": C.ATTEMPT_VERSION,
                        "stage": None})
    remaining = [n for n in natives if n.as_record()["observation_time"] != older]
    census, _ = _mcap_run(remaining, [*kept, hollow])
    assert census.key_outcomes[_mcap_key(older)] == C.OUTCOME_CONTRADICTORY
    assert hollow["record_sha256"] in census.attempts_by_key[_mcap_key(older)]


def test_the_census_keeps_the_native_usability_reason() -> None:
    """S1R2-4: ELIGIBLE_UNUSABLE carries its native reason, and the plan names the predicates."""

    natives = _cvd_natives(reconnect_spot_hour=9)
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    census, _ = _census(natives, attempts)
    key = _cvd_key("spot", START + timedelta(hours=9))
    assert census.key_outcomes[key] == C.OUTCOME_ELIGIBLE_UNUSABLE
    assert census.as_record()["key_native_reasons"][key] == ["SPOT_INTERVAL_INCOMPLETE"]
    assert PLAN["usability_predicates"] == C.USABILITY_PREDICATES
    stripped = L._sealed({k: v for k, v in PLAN.items() if k not in ("record_sha256", "usability_predicates")})
    with pytest.raises(C.CaptureRefused, match="usability predicates"):
        C.validate_capture_plan(stripped)


# --------------------------------------------------------------------------- #
# Stage 1 re-review 3 findings S1R3-1..S1R3-4
# --------------------------------------------------------------------------- #


def _tampered(native, **changes):
    record = native.as_record()
    body = {k: v for k, v in record.items() if k != "record_sha256"}
    body.update(changes)
    sha = si.digest(body)
    return sha, {**body, "record_sha256": sha}


def test_an_older_contradictory_market_cap_date_stays_in_scope() -> None:
    """S1R3-1: membership follows the declared date, not verification success."""

    required, natives = _mcap_natives()
    older_date = required - timedelta(days=3)
    older = _prospective_market_cap(older_date, "1500000000",
                                    available_at=older_date + timedelta(days=1, minutes=46))
    sha, bad_record = _tampered(older, market_cap_usd="1")
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    bad = C.build_attempt(attempt_id="obs-older-bad", family=C.FAMILY_MARKET_CAP, kind=C.ATTEMPT_OBSERVATION,
                          covered_key_ids=[_mcap_key(older_date)], native_record_sha256=sha)
    # the epoch reaches the older date, so it is in scope (Q32)
    census, resolver = _mcap_run([*natives, older], [*attempts, bad], extra_records={sha: bad_record},
                                 epoch=MCAP_DECISION - timedelta(days=3))
    assert _mcap_key(older_date) in census.scope_keys
    assert census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED
    with pytest.raises((v1.ProspectiveCorpusError, si.ProspectiveSourceIntegrityError)):
        v1.select_market_cap_revisions_for_decision([*natives, C._NativeRecord(bad_record)],
                                                    decision_time=MCAP_DECISION, resolver=resolver)


def _cvd_run(natives, attempts, extra_records=None):
    return _census(natives, attempts, extra_records=extra_records)[0]


def test_an_in_grid_contradiction_claiming_an_old_key_still_refuses() -> None:
    """S1R3-2: a record declaring an in-grid hour is the grid's evidence, whatever it claims."""

    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    sha, bad_record = _tampered(natives[8], cvd_usd="424242", revision=7)  # spot, hour 4
    bad = C.build_attempt(attempt_id="obs-claims-old", family=C.FAMILY_CVD, kind=C.ATTEMPT_OBSERVATION,
                          covered_key_ids=[_cvd_key("spot", START - timedelta(hours=3))], native_record_sha256=sha)
    census = _cvd_run(natives, [*attempts, bad], extra_records={sha: bad_record})
    assert census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED


def test_problem_attempts_outside_the_grid_are_recorded_but_never_refuse_it() -> None:
    """S1R3-2: an old mismatched or malformed attempt does not refuse a later complete grid."""

    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    old_spot, _ = _prospective_cvd_pair(START - timedelta(hours=2), "3", "-3")
    mismatched = C.build_attempt(attempt_id="obs-old-mismatch", family=C.FAMILY_CVD, kind=C.ATTEMPT_OBSERVATION,
                                 covered_key_ids=[_cvd_key("spot", START - timedelta(hours=5))],
                                 native_record_sha256=old_spot.as_record()["record_sha256"])
    hollow = L._sealed({"attempt_id": "obs-old-hollow", "covered_key_ids": [_cvd_key("spot", START - timedelta(hours=6))],
                        "family": C.FAMILY_CVD, "kind": C.ATTEMPT_OBSERVATION, "native_record_sha256": None,
                        "reason": None, "schema_version": C.ATTEMPT_VERSION, "stage": None})
    resolver_natives = [*natives, old_spot]
    census = _cvd_run(resolver_natives, [*attempts, mismatched, hollow])
    assert census.scope.outcome == C.SCOPE_SELECTED
    assert census.key_mismatch_attempts == (mismatched["record_sha256"],)
    assert hollow["record_sha256"] in census.malformed_attempts


@pytest.mark.parametrize("missing", ["native_record_sha256", "family"])
def test_an_attempt_missing_a_field_is_typed_never_raised(missing: str) -> None:
    """S1R3-3: every admitted attempt is checked; none aborts replay or vanishes."""

    required, natives = _mcap_natives()
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    failure = C.build_attempt(attempt_id="fail-x", family=C.FAMILY_MARKET_CAP, kind=C.ATTEMPT_FAILURE,
                              covered_key_ids=[_mcap_key(required)], stage="TRANSPORT", reason="TIMEOUT")
    broken = L._sealed({k: v for k, v in failure.items() if k not in ("record_sha256", missing)})
    census, _ = _mcap_run(natives, [*attempts, broken])
    # it claims the required key, so it is the scope's evidence whatever its label (S1R4-2)
    assert census.malformed_attempts == (broken["record_sha256"],)
    assert census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED
    assert census.unassigned_attempts == ()


def test_a_later_revisions_reason_never_attaches_to_a_timely_outcome() -> None:
    """S1R3-4: the reason comes from the timely observation that supports the outcome."""

    natives = _cvd_natives(reconnect_spot_hour=9)
    stamp = START + timedelta(hours=9)
    later_completeness = v1.CvdHourCompleteness(
        spot=_cvd_hour_completeness(stamp, spot_value="9", perp_value="-9",
                                    finalized_at=DECISION + timedelta(minutes=30)).spot,
        perp=_stream_interval(v1.CVD_PERPETUAL_PROVIDER_ID, stamp, epoch_ended_at=stamp + timedelta(minutes=59),
                              end_reason="RECONNECT", finalized_at=DECISION + timedelta(minutes=30)),
    )
    later = v1.ProspectiveCvdAggregateObservation(completeness=later_completeness, market_type="spot", revision=2)
    assert later.as_record()["available_at"] > DECISION
    natives = [*natives, later]
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    census = _cvd_run(natives, attempts)
    key = _cvd_key("spot", stamp)
    assert census.key_outcomes[key] == C.OUTCOME_ELIGIBLE_UNUSABLE
    assert census.key_native_reasons[key] == ("SPOT_INTERVAL_INCOMPLETE",)


# --------------------------------------------------------------------------- #
# Stage 1 re-review 4 findings S1R4-1..S1R4-4
# --------------------------------------------------------------------------- #


def test_an_off_grid_declaration_never_moves_the_market_cap_key_grid() -> None:
    """S1R4-1: declared times are floored to the family's grid."""

    required, natives = _mcap_natives()
    older_date = required - timedelta(days=3)
    older = _prospective_market_cap(older_date, "1500000000",
                                    available_at=older_date + timedelta(days=1, minutes=46))
    sha, noon = _tampered(older, observation_time=older_date.replace(hour=12))
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    bad = C.build_attempt(attempt_id="obs-noon", family=C.FAMILY_MARKET_CAP, kind=C.ATTEMPT_OBSERVATION,
                          covered_key_ids=[_mcap_key(older_date)], native_record_sha256=sha)
    # the epoch reaches the older date, so its midnight key is in scope (Q32)
    census, _ = _mcap_run([*natives, older], [*attempts, bad], extra_records={sha: noon},
                          epoch=MCAP_DECISION - timedelta(days=3))
    for offset in range(4):
        assert _mcap_key(required - timedelta(days=offset)) in census.scope_keys  # midnight keys kept
    assert census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED


def test_a_wrong_family_label_never_hides_an_in_scope_attempt() -> None:
    """S1R4-2: membership follows the claimed key; a disagreeing label is malformed."""

    required, natives = _mcap_natives()
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    relabelled = L._sealed({**{k: v for k, v in attempts[0].items() if k != "record_sha256"},
                            "attempt_id": "obs-relabelled", "family": C.FAMILY_CVD})
    census, _ = _mcap_run(natives, [*attempts, relabelled])
    assert census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED
    assert relabelled["record_sha256"] in census.malformed_attempts


def test_a_mislabelled_failure_alone_on_a_key_reads_contradictory() -> None:
    required, natives = _mcap_natives()
    older = required - timedelta(days=1)
    kept = [n for n in natives if n.as_record()["observation_time"] != older]
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(kept)]
    failure = C.build_attempt(attempt_id="fail-y", family=C.FAMILY_MARKET_CAP, kind=C.ATTEMPT_FAILURE,
                              covered_key_ids=[_mcap_key(older)], stage="TRANSPORT", reason="TIMEOUT")
    mislabelled = L._sealed({**{k: v for k, v in failure.items() if k != "record_sha256"}, "family": C.FAMILY_CVD})
    census, _ = _mcap_run(kept, [*attempts, mislabelled])
    assert census.key_outcomes[_mcap_key(older)] == C.OUTCOME_CONTRADICTORY
    assert census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED


@pytest.mark.parametrize("stored", [None, [1, 2]])
def test_an_unreadable_stored_native_record_is_typed(stored) -> None:
    """S1R4-3: reading a declaration never raises; in scope it refuses, out of scope it is recorded."""

    required, natives = _mcap_natives()
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    ghost = "9" * 64
    in_scope = C.build_attempt(attempt_id="obs-ghost-in", family=C.FAMILY_MARKET_CAP, kind=C.ATTEMPT_OBSERVATION,
                               covered_key_ids=[_mcap_key(required)], native_record_sha256=ghost)
    census, _ = _mcap_run(natives, [*attempts, in_scope], extra_records={ghost: stored})
    assert census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED
    out_scope = C.build_attempt(attempt_id="obs-ghost-out", family=C.FAMILY_MARKET_CAP, kind=C.ATTEMPT_OBSERVATION,
                                covered_key_ids=[_mcap_key(required + timedelta(days=30))],
                                native_record_sha256=ghost)
    census, _ = _mcap_run(natives, [*attempts, out_scope], extra_records={ghost: stored})
    assert census.scope.outcome == C.SCOPE_SELECTED
    assert out_scope["record_sha256"] in census.contradictory_attempts


@pytest.mark.parametrize("field,value", [("attempt_id", None), ("stage", False), ("reason", ["TIMEOUT"])])
def test_an_envelope_field_with_an_invalid_value_is_malformed(field, value) -> None:
    """S1R4-4: presence is not enough; values are checked too."""

    required, natives = _mcap_natives()
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    failure = C.build_attempt(attempt_id="fail-z", family=C.FAMILY_MARKET_CAP, kind=C.ATTEMPT_FAILURE,
                              covered_key_ids=[_mcap_key(required)], stage="TRANSPORT", reason="TIMEOUT")
    broken = L._sealed({**{k: v for k, v in failure.items() if k != "record_sha256"}, field: value})
    census, _ = _mcap_run(natives, [*attempts, broken])
    assert broken["record_sha256"] in census.malformed_attempts
    assert census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED


# --------------------------------------------------------------------------- #
# Stage 1 re-review 5 findings S1R5-1..S1R5-3
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("version", [None, "omit", "PROSPECTIVE_CAPTURE_ATTEMPT_V9"])
def test_a_wrong_schema_version_out_of_scope_never_aborts_a_census(version) -> None:
    """S1R5-1: the schema is judged after membership; out of scope it is only recorded."""

    required, natives = _mcap_natives()
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    other = C.build_attempt(attempt_id="cvd-fail", family=C.FAMILY_CVD, kind=C.ATTEMPT_FAILURE,
                            covered_key_ids=[_cvd_key("spot", START)], stage="TRANSPORT", reason="TIMEOUT")
    body = {k: v for k, v in other.items() if k != "record_sha256"}
    if version == "omit":
        body.pop("schema_version")
    else:
        body["schema_version"] = version
    odd = {**body, "record_sha256": si.digest(body)}
    census, _ = _mcap_run(natives, [*attempts, odd])
    assert census.scope.outcome == C.SCOPE_SELECTED


def test_a_wrong_schema_version_in_scope_refuses_it() -> None:
    required, natives = _mcap_natives()
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    failure = C.build_attempt(attempt_id="fail-v", family=C.FAMILY_MARKET_CAP, kind=C.ATTEMPT_FAILURE,
                              covered_key_ids=[_mcap_key(required)], stage="TRANSPORT", reason="TIMEOUT")
    body = {k: v for k, v in failure.items() if k != "record_sha256"}
    body["schema_version"] = None
    odd = {**body, "record_sha256": si.digest(body)}
    census, _ = _mcap_run(natives, [*attempts, odd])
    assert census.scope.outcome == C.SCOPE_INTEGRITY_REFUSED
    assert odd["record_sha256"] in census.malformed_attempts


def test_an_out_of_scope_mislabelled_attempt_stays_in_the_audit() -> None:
    """S1R5-2: a record declaring the family's identity is the family's evidence wherever it falls."""

    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    old_spot, _ = _prospective_cvd_pair(START - timedelta(hours=4), "2", "-2")
    funding = C.build_attempt(attempt_id="obs-funding-label", family=C.FAMILY_FUNDING, kind=C.ATTEMPT_OBSERVATION,
                              covered_key_ids=[_cvd_key("spot", START - timedelta(hours=4))],
                              native_record_sha256=old_spot.as_record()["record_sha256"])
    census = _cvd_run([*natives, old_spot], [*attempts, funding])
    assert census.scope.outcome == C.SCOPE_SELECTED
    assert funding["record_sha256"] in census.malformed_attempts


@pytest.mark.parametrize("field", ["attempt_id", "stage"])
def test_the_builder_applies_replays_envelope_rules(field) -> None:
    """S1R5-3: a record the builder seals is one replay accepts."""

    kwargs = dict(attempt_id="fail-w", family=C.FAMILY_MARKET_CAP, kind=C.ATTEMPT_FAILURE,
                  covered_key_ids=[_mcap_key(MCAP_DECISION.replace(hour=0, minute=0))], stage="TRANSPORT",
                  reason="TIMEOUT")
    kwargs[field] = ""
    with pytest.raises(C.CaptureRefused):
        C.build_attempt(**kwargs)


# --------------------------------------------------------------------------- #
# Stage 1 re-review 6 findings S1R6-1..S1R6-2
# --------------------------------------------------------------------------- #


def test_a_declared_identity_without_a_timestamp_stays_in_the_audit() -> None:
    """S1R6-1: audit inclusion needs the declared identity alone."""

    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    old_spot, _ = _prospective_cvd_pair(START - timedelta(hours=4), "2", "-2")
    sha, timeless = _tampered(old_spot, observation_time=None)
    funding = C.build_attempt(attempt_id="obs-timeless", family=C.FAMILY_FUNDING, kind=C.ATTEMPT_OBSERVATION,
                              covered_key_ids=[_cvd_key("spot", START - timedelta(hours=4))], native_record_sha256=sha)
    census = _cvd_run(natives, [*attempts, funding], extra_records={sha: timeless})
    assert census.scope.outcome == C.SCOPE_SELECTED
    assert funding["record_sha256"] in census.malformed_attempts


@pytest.mark.parametrize("covered", [[{}], ["a" * 64, 7]])
def test_the_builder_refuses_a_malformed_key_list_with_a_typed_error(covered) -> None:
    """S1R6-2: no raw exception before the shared validation."""

    with pytest.raises(C.CaptureRefused):
        C.build_attempt(attempt_id="fail-k", family=C.FAMILY_MARKET_CAP, kind=C.ATTEMPT_FAILURE,
                        covered_key_ids=covered, stage="TRANSPORT", reason="TIMEOUT")


def test_the_builder_accepts_any_string_sequence() -> None:
    """S1R7-1: any Sequence[str] that is not itself a string builds the same envelope."""

    from collections import UserList

    key = _mcap_key(MCAP_DECISION.replace(hour=0, minute=0))
    kwargs = dict(attempt_id="fail-s", family=C.FAMILY_MARKET_CAP, kind=C.ATTEMPT_FAILURE,
                  stage="TRANSPORT", reason="TIMEOUT")
    expected = C.build_attempt(covered_key_ids=[key], **kwargs)
    assert C.build_attempt(covered_key_ids=UserList([key]), **kwargs) == expected
    assert C.build_attempt(covered_key_ids=(key,), **kwargs) == expected
    with pytest.raises(C.CaptureRefused):
        C.build_attempt(covered_key_ids=key, **kwargs)


# --------------------------------------------------------------------------- #
# Owner ruling Q32 (stage-2 review): inputs before the epoch are outside every scope
# --------------------------------------------------------------------------- #


def test_a_cvd_grid_straddling_the_genesis_is_incomplete_whatever_is_committed() -> None:
    """Q32: an hour whose hourly decision precedes the genesis is outside the scope, even
    committed in the epoch's first receipt, so the grid is incomplete, as warmup."""

    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    resolver = si.PersistedEvidenceResolver.from_objects(*natives)
    epoch = CVD_EPOCH + timedelta(hours=5)  # hours 0-4 of the grid precede it
    chain = _verified(_chain([attempts], epoch=epoch))
    census = C.run_census(family=C.FAMILY_CVD, plan=PLAN, chain=chain, cutoff=DECISION,
                          attempts={a["record_sha256"]: a for a in attempts}, resolver=resolver,
                          scope_arguments={"current_observation_time": CURRENT})
    assert census.scope.outcome == C.SCOPE_MISSING_INPUT
    assert census.scope.reason.startswith("CVD_CONTIGUOUS_GRID_INCOMPLETE")
    assert len(census.scope_keys) == 2 * 16
    pre_epoch = {_cvd_key(market_type, START + timedelta(hours=hour))
                 for market_type in ("spot", "perp") for hour in range(5)}
    assert not pre_epoch & set(census.scope_keys)
    assert census.selected_native_sha256s == ()
    assert census.contradictory_attempts == () and census.malformed_attempts == ()
    # the excluded attempts stay in the census audit (S2R1-3)
    excluded = {a["record_sha256"] for a in attempts[:10]}
    assert set(census.pre_epoch_attempts) == excluded == set(census.out_of_scope_attempts)
    # V1's selector given the epoch's hours alone refuses in the same way
    in_epoch = natives[10:]
    assert {native.as_record()["observation_time"] for native in in_epoch} == {
        START + timedelta(hours=hour) for hour in range(5, 21)}
    with pytest.raises(v1.ProspectiveCorpusError, match="CVD_CONTIGUOUS_GRID_INCOMPLETE"):
        v1.select_contiguous_cvd_window(in_epoch, current_observation_time=CURRENT, decision_time=DECISION,
                                        resolver=resolver)
    # the same commitments with the whole grid in the epoch are selected
    assert _census(natives, attempts)[0].scope.outcome == C.SCOPE_SELECTED


def test_a_market_cap_date_before_the_epochs_first_required_date_is_outside_the_scope() -> None:
    """Q32: the keys start at the epoch's first required date; an earlier admitted date, even
    one V1 would refuse, never reaches the selector and is only recorded."""

    required, natives = _mcap_natives()
    older = required - timedelta(days=3)  # before MCAP_EPOCH's first required date
    available = older + timedelta(days=1, minutes=46)
    twins = [_prospective_market_cap(older, "1500000000", available_at=available),
             _prospective_market_cap(older, "1500000001", available_at=available, revision="2")]
    every = [*natives, *twins]
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(every)]
    census, resolver = _mcap_run(every, attempts)
    assert census.scope.outcome == C.SCOPE_SELECTED
    assert set(census.scope_keys) == {_mcap_key(required - timedelta(days=offset)) for offset in range(3)}
    assert census.scope.outputs == v1.select_market_cap_revisions_for_decision(
        natives, decision_time=MCAP_DECISION, resolver=resolver)
    twin_shas = {twin.as_record()["record_sha256"] for twin in twins}
    assert not twin_shas & set(census.selected_native_sha256s)
    with pytest.raises(v1.ProspectiveCorpusError, match="share one available_at"):
        v1.select_market_cap_revisions_for_decision(every, decision_time=MCAP_DECISION, resolver=resolver)
    # with the epoch reaching that date, the twins are in scope and refuse it, as V1 does
    reaching, _ = _mcap_run(every, attempts, epoch=MCAP_DECISION - timedelta(days=3))
    assert reaching.scope.outcome == C.SCOPE_INTEGRITY_REFUSED and "share one available_at" in reaching.scope.reason


def test_a_pre_epoch_record_claiming_a_current_cvd_key_never_refuses_the_grid() -> None:
    """S2R1-1: a record declaring an hour before the epoch is outside the scope whatever key
    it claims; its false claim is audit evidence, never a refusal."""

    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    old_hour = START - timedelta(hours=1)  # its hourly decision precedes CVD_EPOCH
    old_spot, _ = _prospective_cvd_pair(old_hour, "7", "-7")
    false_claim = C.build_attempt(attempt_id="obs-old-claims-current", family=C.FAMILY_CVD,
                                  kind=C.ATTEMPT_OBSERVATION, covered_key_ids=[_cvd_key("spot", START + timedelta(hours=4))],
                                  native_record_sha256=old_spot.as_record()["record_sha256"])
    own_claim = C.build_attempt(attempt_id="obs-old-own-key", family=C.FAMILY_CVD, kind=C.ATTEMPT_OBSERVATION,
                                covered_key_ids=[_cvd_key("spot", old_hour)],
                                native_record_sha256=old_spot.as_record()["record_sha256"])
    census, resolver = _census([*natives, old_spot], [*attempts, false_claim, own_claim])
    assert census.scope.outcome == C.SCOPE_SELECTED
    assert census.scope.outputs == _direct_cvd(natives, resolver)
    assert set(census.pre_epoch_attempts) == {false_claim["record_sha256"], own_claim["record_sha256"]}
    assert set(census.pre_epoch_attempts) <= set(census.out_of_scope_attempts)
    assert false_claim["record_sha256"] in census.key_mismatch_attempts
    assert not set(census.pre_epoch_attempts) & {sha for shas in census.attempts_by_key.values() for sha in shas}
    assert set(census.key_outcomes.values()) == {C.OUTCOME_ELIGIBLE_USABLE}


def test_a_pre_epoch_record_claiming_the_required_market_cap_key_never_refuses() -> None:
    """S2R1-1: the same for market cap: a date before the epoch's first required date claiming
    the required key is outside the scope and audited."""

    required, natives = _mcap_natives()
    older = required - timedelta(days=3)
    old = _prospective_market_cap(older, "1600000000", available_at=older + timedelta(days=1, minutes=46))
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    false_claim = C.build_attempt(attempt_id="obs-old-claims-required", family=C.FAMILY_MARKET_CAP,
                                  kind=C.ATTEMPT_OBSERVATION, covered_key_ids=[_mcap_key(required)],
                                  native_record_sha256=old.as_record()["record_sha256"])
    census, resolver = _mcap_run([*natives, old], [*attempts, false_claim])
    assert census.scope.outcome == C.SCOPE_SELECTED
    assert census.scope.outputs == v1.select_market_cap_revisions_for_decision(
        natives, decision_time=MCAP_DECISION, resolver=resolver)
    assert census.pre_epoch_attempts == (false_claim["record_sha256"],)
    assert false_claim["record_sha256"] in census.key_mismatch_attempts
    assert false_claim["record_sha256"] not in census.attempts_by_key.get(_mcap_key(required), ())
    assert census.key_outcomes[_mcap_key(required)] == C.OUTCOME_ELIGIBLE_USABLE
    assert census.key_roles[_mcap_key(required)] == C.ROLE_SELECTED


def test_a_pre_epoch_record_of_another_family_claiming_a_current_key_never_refuses() -> None:
    """S2R2-1: a record's own origin, read from its own schema, decides in every census, whichever
    family's key it claims."""

    from decimal import Decimal

    from btc_predictor.data.ohlcv import OhlcvBar
    from btc_predictor.research import prospective_r1_bars as B

    required, natives = _mcap_natives()
    attempts = [_observation(native, n, family=C.FAMILY_MARKET_CAP) for n, native in enumerate(natives)]
    old_hour = datetime(2026, 3, 7, 22, tzinfo=UTC)  # its hourly decision, 23:05, precedes MCAP_EPOCH
    assert not C.hour_in_epoch(old_hour, MCAP_EPOCH)
    one = Decimal("1")
    old = B.build_ohlcv_hour(OhlcvBar(
        timestamp=old_hour, exchange="synthetic", symbol="BTC/USD", timeframe="1h", open=one, high=one, low=one,
        close=one, volume=one, provider=C.plan_identities(PLAN, C.FAMILY_OHLCV)[0]["provider"],
        ingested_at=old_hour + timedelta(hours=1, minutes=1)))
    claim = C.build_attempt(attempt_id="ohlcv-old-claims-mcap", family=C.FAMILY_MARKET_CAP,
                            kind=C.ATTEMPT_OBSERVATION, covered_key_ids=[_mcap_key(required)],
                            native_record_sha256=old["record_sha256"])
    extra = {old["record_sha256"]: old}
    census, resolver = _mcap_run(natives, [*attempts, claim], extra_records=extra)
    assert census.scope.outcome == C.SCOPE_SELECTED
    assert census.scope.outputs == v1.select_market_cap_revisions_for_decision(
        natives, decision_time=MCAP_DECISION, resolver=resolver)
    assert census.pre_epoch_attempts == (claim["record_sha256"],)
    assert claim["record_sha256"] in census.out_of_scope_attempts
    assert claim["record_sha256"] not in census.attempts_by_key[_mcap_key(required)]
    assert census.key_roles[_mcap_key(required)] == C.ROLE_SELECTED
    # inside the epoch the same claim is an in-scope contradiction and refuses, as before Q32
    reaching, _ = _mcap_run(natives, [*attempts, claim], extra_records=extra, epoch=MCAP_DECISION - timedelta(days=3))
    assert reaching.scope.outcome == C.SCOPE_INTEGRITY_REFUSED
    assert reaching.pre_epoch_attempts == ()


@pytest.mark.parametrize("epoch", ["early", "inside"])
def test_an_off_grid_cvd_request_refuses_whatever_the_genesis(epoch: str) -> None:
    """S2R3-2: V1's grid is exact hours, so an off-grid current hour refuses at scope
    construction, never emitting off-grid keys, wherever the genesis falls."""

    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    genesis = CVD_EPOCH if epoch == "early" else DECISION - timedelta(hours=3)
    chain = _verified(_chain([attempts], epoch=genesis))
    with pytest.raises(C.CaptureRefused, match="exact UTC hour"):
        C.run_census(family=C.FAMILY_CVD, plan=PLAN, chain=chain, cutoff=DECISION,
                     attempts={a["record_sha256"]: a for a in attempts},
                     resolver=si.PersistedEvidenceResolver.from_objects(*natives),
                     scope_arguments={"current_observation_time": CURRENT + timedelta(minutes=30)})
    with pytest.raises(C.CaptureRefused, match="exact UTC hour"):
        C.hour_in_epoch(CURRENT + timedelta(minutes=30), genesis)
