"""POSTP1-001V2R1 stage 5a: the metric layer, the two-tier acceptance graph and the closure matrix."""

from __future__ import annotations

import copy
import dataclasses
import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from btc_predictor.research import prospective_integration_corpus as v1
from btc_predictor.research import prospective_r1_acceptance as A
from btc_predictor.research import prospective_r1_bars as B
from btc_predictor.research import prospective_r1_chronology as X
from btc_predictor.research import prospective_r1_composition as M
from btc_predictor.research import prospective_r1_metrics as T

HOUR = timedelta(hours=1)
CONTROL = v1.CONTROL_REFERENCE_ROLE
CANDIDATE = v1.CANDIDATE_REFERENCE_ROLE


def _iso(value: datetime) -> str:
    return M._jsonable(value)


def _resealed(record: dict) -> dict:
    body = {key: value for key, value in record.items() if key != M.DIGEST_FIELD}
    return M.sealed(body)


@pytest.fixture(scope="module")
def graph():
    built = A.build_acceptance_graph()
    replay = A.replay_acceptance_graph(built)
    return built, replay, A.metric_replay_closure_matrix(built, replay)


@pytest.fixture(scope="module")
def tier2():
    source = A.EvaluableSource(A.EvaluableMarket())
    chronologies, evidence = A._run_tier(A.TIER_EVALUABLE, source)
    return source, chronologies, evidence


@pytest.fixture(scope="module")
def tier1():
    source = A.chain_source()
    chronologies, evidence = A._run_tier(A.TIER_CHAIN, source)
    return source, chronologies, evidence


def _stop_slot(evidence: dict, hour: datetime) -> dict:
    return next(slot for slot in evidence["stop_slots"] if slot["observation_time"] == _iso(hour))


def _daily_slot(evidence: dict, decision: datetime) -> dict:
    return next(slot for slot in evidence["daily_slots"] if slot["decision_time"] == _iso(decision))


def _entry(chronology: X.TrackChronology, decision: datetime) -> dict:
    return next(e for e in chronology.entries if e["decision_time"] == _iso(decision))


# --------------------------------------------------------------------------- #
# A. The acceptance graph and the closure matrix (F4a, Q57)
# --------------------------------------------------------------------------- #


def test_the_graph_replays_and_every_metric_is_replayable_with_inclusion_and_exclusion(graph) -> None:
    built, replay, matrix = graph
    assert replay["graph_sha256"] == built[M.DIGEST_FIELD]
    assert all(item["replayed_and_agreed"] is True for item in replay["tiers"].values())
    assert matrix["replayable_ratio"] == "8/8" and matrix["replayable_count"] == 8
    for metric, row in matrix["rows"].items():
        assert row["replayable"] == "YES" and row["replay_ran_and_agreed"] is True, metric
        assert row["included_slots"] > 0 and row["excluded_slots"] > 0, metric
        assert row["universe"] == v1.metric_evidence_contracts()["contracts"][metric]["universe"]
    assert matrix["v1_metric_contracts_sha256"] == v1.metric_evidence_contracts()["definition_sha256"]


def test_tier_one_is_the_chain_path_and_shows_real_exclusions(graph) -> None:
    built, _, _ = graph
    tier = built["tiers"][A.TIER_CHAIN]
    aggregates = tier["metric_evidence"]["aggregates"]
    for metric in T.DAILY_METRICS:
        # no history before the epoch (Q12): every decision is unresolved in both tracks
        assert aggregates[metric]["counts"] == {T.EXCLUDED: 3, T.IN_DENOMINATOR: 0, T.NOT_IN_UNIVERSE: 0}, metric
        assert aggregates[metric]["excluded_by_state_and_reason"] == {
            "NOT_COMPARABLE:CANDIDATE_TRACK_NOT_EVALUABLE": 3, "NOT_COMPARABLE:CONTROL_TRACK_NOT_EVALUABLE": 3}
    for metric in T.STOP_METRICS:
        assert aggregates[metric]["excluded_by_state_and_reason"] == {"NOT_COMPARABLE:CONTROL_TRACK_HAS_NO_ACTIVE_STOP": 49}
    assert tier["chronologies"][CONTROL]["entry_count"] == 49
    assert built["acceptance_contract_sha256"] == A.acceptance_contract()[M.DIGEST_FIELD]


def test_tier_one_runs_every_family_through_the_receipts(tier1) -> None:
    source, chronologies, _ = tier1
    record = source.stage4_record(A.CHAIN_HEAD)
    selections = record["selections"]
    # the funding instant captured twice under one raw key refuses its scope; the others select
    assert selections["derivatives_funding"]["scope_outcome"] != "SELECTED"
    assert selections["derivatives_open_interest"]["scope_outcome"] == "SELECTED"
    assert selections["generic_series"]["scope_outcome"] == "SELECTED"
    _, shared = source.daily_inputs(A.CHAIN_HEAD, CONTROL)
    assert shared.funding_rates == () and shared.open_interest and shared.futures_basis and shared.perp_volumes
    assert shared.market_caps == () and shared.cvd_observations == ()  # adverse and failed attempts: missing
    assert [day.observation_date.isoformat() for day in shared.etf_days] == ["2026-04-08", "2026-04-07", "2026-04-06"]
    final = chronologies[CONTROL].entries[-1]
    assert final["decision"]["shared_inputs_sha256"] == shared.sha256
    late = next(e for e in chronologies[CONTROL].entries if e["observation_time"] == _iso(A.CHAIN_LATE_HOUR))
    assert late["bar"] == X.SLOT_BAR_ABSENT  # the late hour is absent at its own origin


def test_tier_two_shows_each_stop_class_at_its_planted_hour(tier2) -> None:
    _, _, evidence = tier2
    isolated = _stop_slot(evidence, datetime(2025, 5, 8, 12, tzinfo=UTC))
    assert isolated["anchor"]["classification"]["classification"] == v1.EVENT_ISOLATED_VENUE
    assert isolated["metrics"][v1.ISOLATED_VENUE_METRIC]["disposition"] == T.IN_DENOMINATOR
    assert isolated["metrics"][v1.ISOLATED_VENUE_METRIC]["numerator_hit"] is True  # the candidate does not reach it
    assert isolated["metrics"][v1.CROSS_MARKET_METRIC]["outside_universe"] == T.OUTSIDE_NO_EVENT
    gap = _stop_slot(evidence, datetime(2025, 5, 12, 10, tzinfo=UTC))
    assert gap["anchor"]["classification"]["classification"] == v1.EVENT_CROSS_MARKET
    assert gap["anchor"]["classification"]["gap_through_state"] == v1.GAP_THROUGH_EVENT
    for metric in (v1.CROSS_MARKET_METRIC, v1.GAP_THROUGH_METRIC):
        assert gap["metrics"][metric]["disposition"] == T.IN_DENOMINATOR and gap["metrics"][metric]["numerator_hit"] is True
    absent = _stop_slot(evidence, datetime(2025, 5, 9, 8, tzinfo=UTC))
    for metric in T.STOP_METRICS:
        assert absent["metrics"][metric]["disposition"] == T.EXCLUDED
        assert "PROVIDER_QUORUM_ABSENT" in absent["metrics"][metric]["reason_codes"]
    after = _stop_slot(evidence, datetime(2025, 5, 9, 9, tzinfo=UTC))
    assert after["metrics"][v1.GAP_THROUGH_METRIC]["reason_codes"] == ["NO_PRIOR_OBSERVABLE_REFERENCE_PRICE", "PRIOR_REFERENCE_SESSION_MISSING"]
    assert after["metrics"][v1.CROSS_MARKET_METRIC]["outside_universe"] == T.OUTSIDE_NO_EVENT
    flat = _stop_slot(evidence, datetime(2025, 5, 13, 10, tzinfo=UTC))  # after the gap's stop-out
    assert flat["anchor"] is None and flat["inputs"] is None
    assert flat["metrics"][v1.CROSS_MARKET_METRIC]["reason_codes"] == ["CONTROL_TRACK_HAS_NO_ACTIVE_STOP"]


def test_tier_two_shows_the_decision_metrics_inclusions_and_exclusions(tier2) -> None:
    _, _, evidence = tier2
    entry = _daily_slot(evidence, datetime(2025, 5, 4, 0, 5, tzinfo=UTC))["metrics"]
    assert entry[v1.RISK_SIZE_METRIC]["disposition"] == T.IN_DENOMINATOR  # both tracks permit, each with a positive size
    notionals = entry[v1.RISK_SIZE_METRIC]["evidence"]["position_notional"]
    assert Decimal(notionals[CONTROL]) > 0 and Decimal(notionals[CANDIDATE]) > 0
    assert entry[v1.TRADE_ELIGIBILITY_METRIC]["numerator_hit"] is False
    warm = _daily_slot(evidence, datetime(2025, 4, 25, 0, 5, tzinfo=UTC))["metrics"]
    assert warm[v1.REGIME_METRIC]["disposition"] == T.IN_DENOMINATOR  # the fixture's history before its start
    assert warm[v1.SETUP_METRIC]["reason_codes"] == ["CANDIDATE_TRACK_NOT_EVALUABLE", "CONTROL_TRACK_NOT_EVALUABLE"]  # Q27's window
    missing = _daily_slot(evidence, datetime(2025, 5, 21, 0, 5, tzinfo=UTC))["metrics"]
    for metric in T.DAILY_METRICS:
        assert missing[metric]["state"] == v1.STATE_REFERENCE_UNAVAILABLE and missing[metric]["reason_codes"] == ["CANDIDATE_REFERENCE_UNAVAILABLE"]
    held = _daily_slot(evidence, datetime(2025, 5, 6, 0, 5, tzinfo=UTC))["metrics"]
    assert held[v1.RISK_SIZE_METRIC]["outside_universe"] == T.OUTSIDE_NEITHER_PERMITS  # both in position
    aggregates = evidence["aggregates"]
    assert aggregates[v1.RISK_SIZE_METRIC]["statistic"]["statistic"] == v1.RISK_SIZE_STATISTIC
    assert aggregates[v1.REGIME_METRIC]["statistic"]["synthetic"] is True


def test_the_closure_matrix_is_a_result_and_refuses_below_eight(graph) -> None:
    built, replay, _ = graph
    for metric in (v1.RISK_SIZE_METRIC, v1.ISOLATED_VENUE_METRIC):
        starved = copy.deepcopy(built)
        for tier in A.TIERS:
            starved["tiers"][tier]["metric_evidence"]["aggregates"][metric]["counts"][T.IN_DENOMINATOR] = 0
        with pytest.raises(A.AcceptanceRefused, match=f"7/8 metrics are replayable: \\['{metric}'\\]"):
            A.metric_replay_closure_matrix(starved, replay)
    with pytest.raises(A.AcceptanceRefused, match="not this graph's"):
        A.metric_replay_closure_matrix(built, {**replay, "graph_sha256": "0" * 64})
    disagreed = copy.deepcopy(replay)
    disagreed["tiers"][A.TIER_CHAIN]["replayed_and_agreed"] = False
    with pytest.raises(A.AcceptanceRefused, match="0/8"):
        A.metric_replay_closure_matrix(built, disagreed)


def test_a_tampered_graph_refuses_its_replay(graph) -> None:
    built, _, _ = graph
    unsealed = copy.deepcopy(built)
    unsealed["tiers"][A.TIER_CHAIN]["last_decision"] = "2026-04-10T00:05:00+00:00"
    with pytest.raises(A.AcceptanceRefused, match="digest"):
        A.replay_acceptance_graph(unsealed)
    # resealed: tier 1 replays first, so these refuse before tier 2 runs
    head = copy.deepcopy(built)
    head["tiers"][A.TIER_CHAIN]["chronologies"][CONTROL]["head_sha256"] = "0" * 64
    with pytest.raises(A.AcceptanceRefused, match="TIER_1_CHAIN_PATH CONTROL_REFERENCE chronology differs"):
        A.replay_acceptance_graph(_resealed(head))
    flipped = copy.deepcopy(built)
    slot = flipped["tiers"][A.TIER_CHAIN]["metric_evidence"]["daily_slots"][0]["metrics"][v1.REGIME_METRIC]
    slot["reason_codes"] = ["CONTROL_TRACK_NOT_EVALUABLE"]
    with pytest.raises(A.AcceptanceRefused, match="TIER_1_CHAIN_PATH metric evidence does not replay.*daily_slots\\[0\\]"):
        A.replay_acceptance_graph(_resealed(flipped))
    with pytest.raises(A.AcceptanceRefused, match="exactly the tiers"):
        A.replay_acceptance_graph(_resealed({**built, "tiers": {A.TIER_CHAIN: built["tiers"][A.TIER_CHAIN]}}))
    with pytest.raises(A.AcceptanceRefused, match="this contract's"):
        A.replay_acceptance_graph(_resealed({**built, "acceptance_contract_sha256": "0" * 64}))


# --------------------------------------------------------------------------- #
# B. Each metric's replay refuses tampered evidence (F4)
# --------------------------------------------------------------------------- #


def _replay(tier, evidence):
    source, chronologies, _ = tier
    return T.replay_metric_evidence(evidence, control=chronologies[CONTROL], candidate=chronologies[CANDIDATE], stop_source=source,
                                    synthetic=True)


@pytest.mark.parametrize("metric", sorted(v1.TARGET_METRICS))
def test_each_metrics_replay_refuses_its_own_tampered_slot(tier2, metric: str) -> None:
    _, _, evidence = tier2
    slots = "daily_slots" if metric in T.DAILY_METRICS else "stop_slots"
    index = next(i for i, slot in enumerate(evidence[slots]) if slot["metrics"][metric]["disposition"] == T.IN_DENOMINATOR)
    for change in ("numerator", "disposition"):
        tampered = copy.deepcopy(evidence)
        item = tampered[slots][index]["metrics"][metric]
        if change == "numerator":
            item["numerator_hit"] = not item["numerator_hit"]
        else:
            tampered[slots][index]["metrics"][metric] = {**item, "disposition": T.EXCLUDED, "state": v1.STATE_NOT_COMPARABLE,
                                                         "numerator_hit": None, "reason_codes": ["CONTROL_TRACK_NOT_EVALUABLE"]}
        with pytest.raises(T.MetricRefused, match=f"/{slots}\\[{index}\\]/metrics/{metric}"):
            _replay(tier2, tampered)


def test_a_tampered_aggregate_or_header_refuses(tier2) -> None:
    _, _, evidence = tier2
    assert _replay(tier2, evidence) == evidence
    for path, value in ((("aggregates", v1.REGIME_METRIC, "numerator"), 0), (("synthetic",), False), (("universes", v1.REGIME_METRIC), "X")):
        tampered = copy.deepcopy(evidence)
        target = tampered
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        with pytest.raises(T.MetricRefused, match="differs from the recomputation"):
            _replay(tier2, tampered)


class _AlteredSource:
    """The tier-2 source with one hour's reads changed: the wick's venue dropped."""

    def __init__(self, inner, hour):
        self.inner, self.hour = inner, hour

    def stop_inputs(self, observation_time):
        inputs = self.inner.stop_inputs(observation_time)
        if observation_time != self.hour:
            return inputs
        record = inputs.as_record()
        return X.build_stop_inputs(observation_time=observation_time,
                                   providers=tuple(row for row in inputs.providers if row.provider_id != A.THIRD_PROVIDER),
                                   prior_providers=inputs.prior_providers, references=record["references"],
                                   evidence=record["evidence"], refusal=None)


def test_changed_stop_reads_refuse_the_replay(tier2) -> None:
    source, chronologies, evidence = tier2
    hour = datetime(2025, 5, 8, 12, tzinfo=UTC)
    # the dropped venue makes the wick's slot unclassifiable, which moves the stop metrics' counts
    with pytest.raises(T.MetricRefused, match="differs from the recomputation at /aggregates/cross_market"):
        T.replay_metric_evidence(evidence, control=chronologies[CONTROL], candidate=chronologies[CANDIDATE],
                                 stop_source=_AlteredSource(source, hour), synthetic=True)
    with pytest.raises(T.MetricRefused, match="control chronology is the CONTROL_REFERENCE"):
        T.replay_metric_evidence(evidence, control=chronologies[CANDIDATE], candidate=chronologies[CONTROL], stop_source=source,
                                 synthetic=True)


def test_a_real_aggregate_refuses_before_the_lifecycle_permits_one(tier1) -> None:
    source, chronologies, evidence = tier1
    with pytest.raises(v1.CollectionNotAuthorizedError):
        T.build_metric_evidence(control=chronologies[CONTROL], candidate=chronologies[CANDIDATE], stop_source=source, synthetic=False)
    with pytest.raises(T.MetricRefused, match="explicit boolean"):
        T.build_metric_evidence(control=chronologies[CONTROL], candidate=chronologies[CANDIDATE], stop_source=source, synthetic=1)
    again = T.build_metric_evidence(control=chronologies[CONTROL], candidate=chronologies[CANDIDATE], stop_source=source, synthetic=True)
    assert again == evidence  # deterministic


# --------------------------------------------------------------------------- #
# C. The predicates: membership never reads a comparison outcome (DR2)
# --------------------------------------------------------------------------- #


def _pair(tier2, decision):
    _, chronologies, _ = tier2
    return copy.deepcopy(_entry(chronologies[CONTROL], decision)), copy.deepcopy(_entry(chronologies[CANDIDATE], decision))


ENTRY_DAY = datetime(2025, 5, 4, 0, 5, tzinfo=UTC)
HELD_DAY = datetime(2025, 5, 6, 0, 5, tzinfo=UTC)


def test_changing_a_compared_outcome_moves_the_numerator_never_the_membership(tier2) -> None:
    control, candidate = _pair(tier2, ENTRY_DAY)
    base = T._daily_slot(control, candidate)
    changed = copy.deepcopy(candidate)
    decision = changed["decision"]
    decision["regime"]["classification"] = "BEAR" if decision["regime"]["classification"] != "BEAR" else "BULL"
    first = next(iter(T.SETUP_ORDER))
    decision["setups"][first]["state"] = M.NOT_DETECTED if decision["setups"][first]["state"] == M.DETECTED else M.DETECTED
    decision["envelope"]["elements"][0]["state"] = M.ELEMENT_SUPPRESSED  # Q17: an acceptance state difference counts
    after = T._daily_slot(control, changed)
    for metric in (v1.REGIME_METRIC, v1.SETUP_METRIC, v1.TRADE_ACTION_METRIC):
        assert after[metric]["disposition"] == base[metric]["disposition"] == T.IN_DENOMINATOR, metric
        assert after[metric]["numerator_hit"] is True and base[metric]["numerator_hit"] is False, metric
    held_control, held_candidate = _pair(tier2, HELD_DAY)
    held = T._daily_slot(held_control, held_candidate)[v1.TRADE_ELIGIBILITY_METRIC]
    assert held["disposition"] == T.IN_DENOMINATOR and held["numerator_hit"] is False


def test_each_exclusion_takes_v1s_state_and_reason(tier2) -> None:
    control, candidate = _pair(tier2, ENTRY_DAY)
    absent = {**copy.deepcopy(candidate), "decision": None, "daily": {**candidate["daily"], "outcome": X.DAILY_REFERENCE_BAR_MISSING}}
    for metric, outcome in T._daily_slot(control, absent).items():
        assert (outcome["state"], outcome["reason_codes"]) == (v1.STATE_REFERENCE_UNAVAILABLE, ["CANDIDATE_REFERENCE_UNAVAILABLE"]), metric
    incomplete = copy.deepcopy(control)
    incomplete["decision"]["regime"]["complete"] = False
    assert T._daily_slot(incomplete, candidate)[v1.REGIME_METRIC]["reason_codes"] == ["CONTROL_TRACK_NOT_EVALUABLE"]
    unresolved = copy.deepcopy(candidate)
    permission = unresolved["decision"]["permission"]
    permission.update(state=M.NOT_COMPARABLE, unresolved=["reference_availability"])
    permission["sources"]["reference_availability"] = {CONTROL: True, CANDIDATE: False}
    outcome = T._daily_slot(control, unresolved)
    assert outcome[v1.TRADE_ELIGIBILITY_METRIC]["state"] == v1.STATE_REFERENCE_UNAVAILABLE
    assert outcome[v1.TRADE_ELIGIBILITY_METRIC]["reason_codes"] == ["CANDIDATE_REFERENCE_UNAVAILABLE", "CANDIDATE_TRACK_NOT_EVALUABLE"]
    assert outcome[v1.RISK_SIZE_METRIC] == outcome[v1.TRADE_ELIGIBILITY_METRIC]
    # one track permitting while the other holds a position, or while its size is not positive
    held_control, _ = _pair(tier2, HELD_DAY)
    held_control["decision"]["setups"] = copy.deepcopy(control["decision"]["setups"])
    assert T._daily_slot(held_control, candidate)[v1.RISK_SIZE_METRIC]["reason_codes"] == ["ONE_TRACK_POSITION_ACTIVE_ONE_TRACK_FLAT"]
    unsized = copy.deepcopy(candidate)
    unsized["decision"]["permission"].update(state=M.NOT_PERMITTED, failing=["risk_capacity"], reasons={"risk_capacity": M.REASON_NO_POSITIVE_SIZE})
    assert T._daily_slot(control, unsized)[v1.RISK_SIZE_METRIC]["reason_codes"] == ["ONE_TRACK_PRODUCED_NO_POSITIVE_RISK_SIZE"]
    vetoed = copy.deepcopy(candidate)
    vetoed["decision"]["permission"].update(state=M.NOT_PERMITTED, failing=["hard_veto"], reasons={"hard_veto": M.REASON_HARD_VETO})
    assert T._daily_slot(control, vetoed)[v1.RISK_SIZE_METRIC]["outside_universe"] == T.OUTSIDE_ONE_NOT_PERMITTED
    with pytest.raises(T.MetricRefused, match="unknown daily outcome"):
        T._daily_slot(control, {**candidate, "daily": {**candidate["daily"], "outcome": "X"}})
    with pytest.raises(T.MetricRefused, match="carries its decision record"):
        T._daily_slot(control, {**candidate, "decision": None})


class _FixedSource:
    def __init__(self, inputs):
        self.inputs, self.calls = inputs, []

    def stop_inputs(self, observation_time):
        self.calls.append(observation_time)
        return self.inputs


def _row(provider: str, hour: datetime, open_: str, low: str, close: str = "54000") -> v1.ProviderObservation:
    high = max(Decimal(open_), Decimal(close)) + 10
    return v1.ProviderObservation(provider_id=provider, observation_time=hour, available_at=hour + HOUR, open=Decimal(open_),
                                  high=high, low=Decimal(low), close=Decimal(close))


def _reference(row: v1.ProviderObservation) -> dict:
    record = {"close": str(row.close), "high": str(row.high), "identity_sha256": "0" * 64, "low": str(row.low),
              "observed_available_at": X.C._iso(row.available_at), "open": str(row.open)}
    return {**record, "record_sha256": M.digest(record)}


def test_the_stop_metrics_anchor_to_the_control_stop_and_compare_the_candidate_reference(tier2) -> None:
    _, chronologies, _ = tier2
    hour = datetime(2025, 5, 8, 12, tzinfo=UTC)
    opens = {start: (state, stop) for start, state, stop in X.states_at_slot_opens(chronologies[CONTROL])}
    candidates = {start: state for start, state, _ in X.states_at_slot_opens(chronologies[CANDIDATE])}
    state, stop = opens[hour]
    level = Decimal(stop["stop_price"])
    above, below = str(level + 500), str(level - 50)
    prior = tuple(_row(p, hour - HOUR, "55000", "54900", "55000") for p in v1.REQUIRED_PROVIDER_IDS)

    def run(rows, references):
        inputs = X.build_stop_inputs(observation_time=hour, providers=rows, prior_providers=prior, references=references,
                                     evidence={}, refusal=None)
        return T._stop_slot(hour, state, stop, candidates[hour], None, _FixedSource(inputs))[2]

    rows = {p: _row(p, hour, "55000", above) for p in v1.REQUIRED_PROVIDER_IDS}
    wick = {**rows, "bitfinex": _row("bitfinex", hour, "55000", below)}
    refs = {CONTROL: _reference(rows["bitstamp"]), CANDIDATE: _reference(rows["coinbase"])}
    isolated = run(tuple(wick.values()), refs)
    assert isolated[v1.ISOLATED_VENUE_METRIC]["numerator_hit"] is True  # suppressed by the candidate
    touched = {**refs, CANDIDATE: _reference(_row("coinbase", hour, "55000", below))}
    crossed = run(tuple({**wick, "coinbase": _row("coinbase", hour, "55000", below)}.values()), touched)
    assert crossed[v1.CROSS_MARKET_METRIC]["numerator_hit"] is True and crossed[v1.ISOLATED_VENUE_METRIC]["outside_universe"]
    gapped_rows = {p: _row(p, hour, below, str(level - 100), below) for p in v1.REQUIRED_PROVIDER_IDS}
    gapped = run(tuple(gapped_rows.values()), {CONTROL: _reference(gapped_rows["bitstamp"]), CANDIDATE: _reference(rows["coinbase"])})
    assert gapped[v1.GAP_THROUGH_METRIC]["disposition"] == T.IN_DENOMINATOR
    assert gapped[v1.GAP_THROUGH_METRIC]["numerator_hit"] is False  # the candidate's open is above the stop
    unavailable = run(tuple(wick.values()), {**refs, CANDIDATE: None})
    assert unavailable[v1.ISOLATED_VENUE_METRIC]["reason_codes"] == ["CANDIDATE_REFERENCE_UNAVAILABLE"]
    # no open control position reads nothing; an open one without its installer has no identity
    flat_hour = datetime(2025, 5, 13, 10, tzinfo=UTC)
    source = _FixedSource(None)
    anchor, inputs, outcome = T._stop_slot(flat_hour, *opens[flat_hour], candidates[flat_hour], None, source)
    assert (anchor, inputs, source.calls) == (None, None, [])
    assert outcome[v1.GAP_THROUGH_METRIC]["reason_codes"] == ["CONTROL_TRACK_HAS_NO_ACTIVE_STOP"]
    orphan = {**stop, "installer": None}
    outcome = T._stop_slot(hour, state, orphan, candidates[hour], None, source)[2]
    assert outcome[v1.CROSS_MARKET_METRIC]["reason_codes"] == ["CONTROL_STOP_IDENTITY_UNAVAILABLE"]
    with pytest.raises(T.MetricRefused, match="own StopInputs"):
        T._stop_slot(hour, state, stop, candidates[hour], None, _FixedSource(object()))


# --------------------------------------------------------------------------- #
# D. The stop reads (Q13, R3-4, RR4)
# --------------------------------------------------------------------------- #


def test_the_chain_source_reads_each_stop_slot_under_its_own_receipt(tier1) -> None:
    source, _, _ = tier1
    late = source.stop_inputs(A.CHAIN_LATE_HOUR)
    assert sorted(row.provider_id for row in late.providers) == ["bitfinex", "coinbase"]  # Bitstamp's hour came later
    assert late.references[CONTROL] is None and late.references[CANDIDATE] is not None
    after = source.stop_inputs(A.CHAIN_LATE_HOUR + HOUR)
    assert "bitstamp" not in {row.provider_id for row in after.prior_providers}
    hour = A.CHAIN_DAY_START + 10 * HOUR
    inputs = source.stop_inputs(hour)
    census, (providers, prior) = B.stop_slot_observations(observation_time=hour, plan=source.plan, chain=source._chain,
                                                          attempts=source._attempts, resolver=source._evidence)
    assert inputs.providers == providers and inputs.prior_providers == prior and len(providers) == 3
    reference = inputs.references[CONTROL]
    bitstamp = next(row for row in providers if row.provider_id == "bitstamp")
    assert (Decimal(reference["low"]), Decimal(reference["open"])) == (bitstamp.low, bitstamp.open)
    assert inputs.as_record()["evidence"]["stop_census_sha256"] == census.as_record()[M.DIGEST_FIELD]
    with pytest.raises(X.ChronologyRefused, match="inside the chain's epoch"):
        source.stop_inputs(A.CHAIN_GENESIS - 2 * HOUR)


def test_a_stop_slots_reads_are_validated() -> None:
    hour = datetime(2026, 4, 7, 10, tzinfo=UTC)
    good = _row("bitstamp", hour, "100", "98", "100")
    refs = {CONTROL: _reference(good), CANDIDATE: None}
    kwargs = dict(observation_time=hour, providers=(good,), prior_providers=(), references=refs, evidence={}, refusal=None)
    assert X.build_stop_inputs(**kwargs).references[CANDIDATE] is None
    late = dataclasses.replace(good, available_at=hour + 2 * HOUR)
    bad_reference = {**_reference(good), "low": "200"}
    for change, match in (
        ({"providers": ({"provider_id": "x"},)}, "ProviderObservation"),
        ({"providers": (_row("bitstamp", hour - HOUR, "1", "1", "1"),)}, "exact hour"),
        ({"providers": (late,)}, "not all available at the slot's hourly decision"),
        ({"providers": (good, good)}, "each provider once"),
        ({"references": {CONTROL: None}}, "each reference role exactly once"),
        ({"references": {**refs, CANDIDATE: {**_reference(good), "extra": 1}}}, "carries exactly"),
        ({"references": {**refs, CANDIDATE: bad_reference}}, "do not form a bar"),
        ({"references": {**refs, CANDIDATE: {**_reference(good), "observed_available_at": X.C._iso(hour + 3 * HOUR)}}}, "was not available"),
        ({"refusal": "REFUSED"}, "hands the classifier nothing"),
        ({"observation_time": hour + timedelta(minutes=5)}, "exact UTC hour"),
    ):
        with pytest.raises(X.ChronologyRefused, match=match):
            X.build_stop_inputs(**{**kwargs, **change})
    with pytest.raises(X.ChronologyRefused, match="only from build_stop_inputs"):
        X.StopInputs(hour, hour, (), (), "{}", "{}", None)


def test_the_one_pass_states_follow_stop_in_force(tier1, tier2) -> None:
    for chronology in (*tier1[1].values(), tier2[1][CONTROL]):
        opens = X.states_at_slot_opens(chronology)
        assert len(opens) == len(chronology.entries)
        sample = opens if len(opens) < 100 else [item for item in opens if item[0].hour in (0, 10, 23) and item[0].day in (4, 8, 12, 13)]
        for start, state, stop in sample:
            assert json.loads(M.canonical_json(stop)) == json.loads(M.canonical_json(X.stop_in_force(chronology, start))), start
            assert stop["state_sha256"] == state[M.DIGEST_FIELD]


# --------------------------------------------------------------------------- #
# E. The contracts
# --------------------------------------------------------------------------- #


def test_the_contracts_are_sealed_and_bind_v1s() -> None:
    layer = T.metric_layer_contract()
    assert layer == T.metric_layer_contract() and layer[M.DIGEST_FIELD] == M.digest({k: v for k, v in layer.items() if k != M.DIGEST_FIELD})
    assert layer["v1_metric_contracts_sha256"] == v1.metric_evidence_contracts()["definition_sha256"]
    assert layer["v1_stop_event_taxonomy_sha256"] == v1.stop_event_taxonomy()["definition_sha256"]
    assert sorted(layer["daily_metrics"]) == sorted(T.DAILY_METRICS) and sorted(layer["stop_metrics"]) == sorted(T.STOP_METRICS)
    assert layer["setup_order"] == [name.removeprefix("SETUP_") for name in v1._SETUP_DETECTORS]
    acceptance = A.acceptance_contract()
    assert acceptance["metric_layer_contract_sha256"] == layer[M.DIGEST_FIELD]
    assert len(acceptance["planted_hours"]) == len(A.PLANTED_HOURS)
    assert acceptance["identities"] == [identity.as_record() for identity in A.IDENTITIES]
    with pytest.raises(A.AcceptanceRefused, match="evaluable market"):
        A.EvaluableSource(object())
    with pytest.raises(A.AcceptanceRefused, match="unknown tier"):
        A._tier_source("TIER_3")
