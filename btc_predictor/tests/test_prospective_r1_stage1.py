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


def _closures_lookup(tables: dict[str, frozenset[date]]):
    def lookup(definition_sha256: str, start: date, end: date) -> frozenset[date]:
        if definition_sha256 == T2_SHA:
            return t2.load_closures(start, end)
        return frozenset(day for day in tables[definition_sha256] if start <= day <= end)

    return lookup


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


T2_ROWS = t2.load_closures(date(2023, 1, 1), date(2027, 12, 31))
ROWS_2028 = frozenset({date(2028, 1, 17), date(2028, 4, 14), date(2028, 12, 25)})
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
        closures=_closures_lookup(tables or {}),
    )


T3 = _release(1, version_id="T3", predecessor=L.GENESIS_VERSION_ID, definition=T3_SHA,
              start=date(2023, 1, 1), end=date(2028, 12, 31), kind=L.KIND_EXTENSION, epoch=L.GENESIS_EPOCH)
T4 = _release(2, version_id="T4", predecessor="T3", definition=T4_SHA,
              start=date(2023, 1, 1), end=date(2028, 12, 31), kind=L.KIND_EXTENSION, epoch=L.GENESIS_EPOCH)
TABLES = {T3_SHA: T2_ROWS | ROWS_2028, T4_SHA: T2_ROWS | ROWS_2028}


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
    altered = {T3_SHA: (T2_ROWS - {date(2026, 12, 25)}) | ROWS_2028}
    with pytest.raises(L.LedgerRefused, match="does not reproduce"):
        _verify(*_ledger(T3), altered)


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
    tables = {A1_SHA: T2_ROWS | {EXTRA_2026}, X1_SHA: T2_ROWS | {EXTRA_2026} | ROWS_2028}
    ledger = _verify(*_ledger(a1, x1), tables)
    head = ledger.heads[-1]
    in_new = L.select_version(ledger, head=head, epoch="EPOCH_1",
                              consulted_start=date(2026, 10, 1), consulted_end=date(2026, 10, 30))
    in_old = L.select_version(ledger, head=head, epoch=L.GENESIS_EPOCH,
                              consulted_start=date(2026, 10, 1), consulted_end=date(2026, 10, 30))
    assert in_new.version_id == "A1" and in_old.version_id == t2.TABLE_VERSION
    lookup = _closures_lookup(tables)
    assert EXTRA_2026 in lookup(in_new.definition_sha256, date(2026, 10, 1), date(2026, 10, 30))
    assert EXTRA_2026 not in lookup(in_old.definition_sha256, date(2026, 10, 1), date(2026, 10, 30))
    # an extension in the new epoch must reproduce the amended rows, not T2's
    stale = {**tables, X1_SHA: T2_ROWS | ROWS_2028}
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
        {"cadence": "PT1H", "family": "nonexistent", "identity": {"provider": "p"}},
        {"cadence": "PT5M", "family": C.FAMILY_FUNDING,
         "identity": {"exchange": "e", "instrument": "i", "provider": "p", "symbol": "s"}},
        {"cadence": "PT1H", "family": C.FAMILY_FUNDING, "identity": {"provider": "p"}},
    ],
)
def test_an_invalid_plan_entry_refuses(entry) -> None:
    with pytest.raises(C.CaptureRefused):
        C.build_capture_plan("bad", [*C.frozen_plan_facts(), entry])


def test_a_plan_instance_may_add_entries_for_silent_families() -> None:
    funding = {"cadence": "PT1H", "family": C.FAMILY_FUNDING,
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


def _chain(attempt_groups, *, genesis=DECISION, plan=PLAN):
    receipts, previous = [], None
    for sequence, group in enumerate(attempt_groups):
        receipt = C.build_receipt(
            epoch_id=EPOCH,
            capture_plan_sha256=plan["record_sha256"],
            sequence=sequence,
            cutoff=C.scheduled_cutoff(genesis, sequence),
            previous_receipt_sha256=previous,
            attempt_sha256s=[a["record_sha256"] for a in group],
            ledger_head_sha256=LEDGER_HEAD,
        )
        receipts.append(receipt)
        previous = receipt["record_sha256"]
    return receipts


def _verified(receipts, *, genesis=DECISION, plan=PLAN, head=None):
    return C.verify_receipt_chain(
        receipts,
        authorized_head_sha256=head or receipts[-1]["record_sha256"],
        epoch_id=EPOCH,
        capture_plan_sha256=plan["record_sha256"],
        genesis_cutoff=genesis,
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
    chain = _verified(_chain(groups or [attempts]))
    return C.run_census(
        family=C.FAMILY_CVD, plan=PLAN, chain=chain, cutoff=cutoff,
        attempts={a["record_sha256"]: a for a in attempts}, resolver=resolver,
        scope_times=C.cvd_scope_times(CURRENT),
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
                     scope_times=C.cvd_scope_times(CURRENT),
                     scope_arguments={"current_observation_time": CURRENT})


def test_an_attempt_admitted_later_is_not_seen_at_an_earlier_cutoff() -> None:
    natives = _cvd_natives()
    attempts = [_observation(native, n) for n, native in enumerate(natives)]
    late_attempt = attempts[10]
    early = [a for a in attempts if a is not late_attempt]
    genesis = DECISION
    receipts = _chain([early, [late_attempt]], genesis=genesis)
    chain = _verified(receipts)
    resolver = si.PersistedEvidenceResolver.from_objects(*natives)
    census = C.run_census(family=C.FAMILY_CVD, plan=PLAN, chain=chain, cutoff=DECISION,
                          attempts={a["record_sha256"]: a for a in attempts}, resolver=resolver,
                          scope_times=C.cvd_scope_times(CURRENT),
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
        _chain([attempts], genesis=MCAP_DECISION),
        authorized_head_sha256=_chain([attempts], genesis=MCAP_DECISION)[-1]["record_sha256"],
        epoch_id=EPOCH, capture_plan_sha256=PLAN["record_sha256"], genesis_cutoff=MCAP_DECISION,
    )
    census = C.run_census(family=C.FAMILY_MARKET_CAP, plan=PLAN, chain=chain, cutoff=MCAP_DECISION,
                          attempts={a["record_sha256"]: a for a in attempts}, resolver=resolver,
                          scope_times=C.market_cap_scope_times(MCAP_DECISION, 3))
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
