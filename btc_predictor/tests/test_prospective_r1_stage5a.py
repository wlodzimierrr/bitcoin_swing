"""POSTP1-001V2R1 stage 5a: the metric layer, the two-tier acceptance graph and the closure matrix."""

from __future__ import annotations

import copy
import dataclasses
import json
import re
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from btc_predictor.config import load_strategy_config
from btc_predictor.research import prospective_integration_corpus as v1
from btc_predictor.research import prospective_r1_acceptance as A
from btc_predictor.research import prospective_r1_bars as B
from btc_predictor.research import prospective_r1_capture as C
from btc_predictor.research import prospective_r1_chronology as X
from btc_predictor.research import prospective_r1_composition as M
from btc_predictor.research import prospective_r1_etf as E
from btc_predictor.research import prospective_r1_ledger as L
from btc_predictor.research import prospective_r1_metrics as T

HOUR = timedelta(hours=1)
CONTROL = v1.CONTROL_REFERENCE_ROLE
CANDIDATE = v1.CANDIDATE_REFERENCE_ROLE
ALL = v1.UNIVERSE_ALL_SCHEDULED
STOP_ACTIVE = v1.UNIVERSE_STOP_ACTIVE_SLOTS


def _iso(value: datetime) -> str:
    return M._jsonable(value)


def _resealed(record: dict) -> dict:
    return M.sealed({key: value for key, value in record.items() if key != M.DIGEST_FIELD})


@pytest.fixture(scope="module")
def graph():
    build = A.build_acceptance()
    built = build.graph
    replayed = A.replay_acceptance_graph(built, build.histories)
    assert replayed.histories_json == build.histories_json
    return built, replayed, A.metric_replay_closure_matrix(replayed)


@pytest.fixture(scope="module")
def tier2():
    source = A.EvaluableSource(A.EvaluableMarket())
    chronologies, evidence, _ = A._run_tier(A.TIER_EVALUABLE, source)
    return source, chronologies, evidence


@pytest.fixture(scope="module")
def tier1():
    source = A.chain_source()
    chronologies, evidence, chain = A._run_tier(A.TIER_CHAIN, source)
    return source, chronologies, evidence, chain


def _stop_slot(evidence: dict, hour: datetime) -> dict:
    return next(slot for slot in evidence["stop_slots"] if slot["observation_time"] == _iso(hour))


def _daily_slot(evidence: dict, decision: datetime) -> dict:
    return next(slot for slot in evidence["daily_slots"] if slot["decision_time"] == _iso(decision))


def _entry(chronology: X.TrackChronology, decision: datetime) -> dict:
    return next(e for e in chronology.entries if e["decision_time"] == _iso(decision))


def _records(evidence: dict):
    for kind in ("daily_slots", "stop_slots"):
        for slot in evidence[kind]:
            yield from slot["metrics"].items()


# --------------------------------------------------------------------------- #
# A. The acceptance graph and the closure matrix (F4a, Q57)
# --------------------------------------------------------------------------- #


def test_the_graph_replays_in_every_field_and_every_metric_is_replayable(graph) -> None:
    built, replayed, matrix = graph
    assert type(replayed) is A.AcceptanceReplay and replayed.graph == json.loads(M.canonical_json(built))
    record = replayed.record
    assert record["graph_sha256"] == built[M.DIGEST_FIELD]
    assert all(item["replayed_and_agreed"] is True for item in record["tiers"].values())
    assert matrix["replayable_ratio"] == "8/8" and matrix["replay_sha256"] == record[M.DIGEST_FIELD]
    for metric, row in matrix["rows"].items():
        chain, evaluable = row["tiers"][A.TIER_CHAIN], row["tiers"][A.TIER_EVALUABLE]
        assert row["replayable"] == "YES" and chain["excluded_slots"] > 0, metric
        # Q57: tier 2 itself shows each metric's real inclusions and exclusions
        assert evaluable["included_slots"] > 0 and evaluable["excluded_slots"] > 0, metric
        assert row["universe"] == v1.metric_evidence_contracts()["contracts"][metric]["universe"]


def test_tier_one_is_the_chain_path_and_shows_real_exclusions(graph) -> None:
    built, _, _ = graph
    tier = built["tiers"][A.TIER_CHAIN]
    aggregates = tier["metric_evidence"]["aggregates"]
    for metric in T.DAILY_METRICS:
        # no history before the epoch (Q12): every decision is unresolved in both tracks
        assert (aggregates[metric]["included_slots"], aggregates[metric]["excluded_slots"]) == (0, 3), metric
        assert aggregates[metric]["excluded_by_state_and_reason"] == {
            "NOT_COMPARABLE:CANDIDATE_TRACK_NOT_EVALUABLE": 3, "NOT_COMPARABLE:CONTROL_TRACK_NOT_EVALUABLE": 3}
    for metric in T.STOP_METRICS:
        assert aggregates[metric]["excluded_by_state_and_reason"] == {"NOT_COMPARABLE:CONTROL_TRACK_HAS_NO_ACTIVE_STOP": 49}
    assert tier["chronologies"][CONTROL]["entry_count"] == 49
    # S5A-8: each daily decision's stage-4 evidence, the generic series' selection included
    records = tier["chain_evidence"]["stage4_records"]
    assert [record["decision_time"] for record in records] == [_iso(A.CHAIN_GENESIS + k * timedelta(days=1)) for k in range(3)]
    assert all("generic_series" in record["selections"] for record in records)
    assert records[-1]["selections"]["generic_series"]["scope_outcome"] == "SELECTED"


def test_tier_one_runs_every_family_through_the_receipts(tier1) -> None:
    source, chronologies, _, chain = tier1
    selections = chain[-1]["selections"]
    # the funding instant captured twice under one raw key refuses its scope; the others select
    assert selections["derivatives_funding"]["scope_outcome"] != "SELECTED"
    assert selections["derivatives_open_interest"]["scope_outcome"] == "SELECTED"
    _, shared = source.daily_inputs(A.CHAIN_HEAD, CONTROL)
    assert shared.funding_rates == () and shared.open_interest and shared.futures_basis and shared.perp_volumes
    assert shared.market_caps == () and shared.cvd_observations == ()  # adverse and failed attempts: missing
    assert [day.observation_date.isoformat() for day in shared.etf_days] == ["2026-04-08", "2026-04-07", "2026-04-06"]
    assert chronologies[CONTROL].entries[-1]["decision"]["shared_inputs_sha256"] == shared.sha256
    late = next(e for e in chronologies[CONTROL].entries if e["observation_time"] == _iso(A.CHAIN_LATE_HOUR))
    assert late["bar"] == X.SLOT_BAR_ABSENT  # the late hour is absent at its own origin


def test_the_chain_is_admitted_against_the_frozen_authorized_head() -> None:
    """R3-1 (XR1-2): tier 1's receipts verify against the frozen head the acceptance contract binds,
    never against their own computed head, so a consistently rehashed substitute prefix refuses."""

    plan = A._chain_plan()
    _, groups = A._chain_captures(plan)
    chain = A._verified_chain(plan, A._chain_receipts(plan, groups))
    assert chain.head_sha256 == A.CHAIN_AUTHORIZED_HEAD_SHA256
    assert A.acceptance_contract()["tiers"][A.TIER_CHAIN]["authorized_head_sha256"] == A.CHAIN_AUTHORIZED_HEAD_SHA256
    # the substitute: one committed attempt dropped, every receipt from its cutoff on rebuilt consistently
    first = min(cutoff for cutoff, group in groups.items() if group)
    substitute = {cutoff: list(group) for cutoff, group in groups.items()}
    substitute[first] = substitute[first][1:]
    with pytest.raises(C.CaptureRefused, match="does not end at the authorized head"):
        A._verified_chain(plan, A._chain_receipts(plan, substitute))


def test_tier_two_shows_each_stop_class_at_its_planted_hour(tier2) -> None:
    _, _, evidence = tier2
    isolated = _stop_slot(evidence, datetime(2025, 5, 8, 12, tzinfo=UTC))
    assert isolated["anchor"]["classification"]["classification"] == v1.EVENT_ISOLATED_VENUE
    assert isolated["metrics"][v1.ISOLATED_VENUE_METRIC]["in_denominator"] is True
    assert isolated["metrics"][v1.ISOLATED_VENUE_METRIC]["numerator_hit"] is True  # the candidate does not reach it
    cross = isolated["metrics"][v1.CROSS_MARKET_METRIC]
    assert (cross["state"], cross["in_universe"]) == (v1.STATE_EVALUATED, False)  # classified, another class
    assert cross["universe_path"] == [[ALL, True], [STOP_ACTIVE, True], [v1.UNIVERSE_CROSS_MARKET_EVENTS, False]]
    gap = _stop_slot(evidence, datetime(2025, 5, 12, 10, tzinfo=UTC))
    assert gap["anchor"]["classification"]["classification"] == v1.EVENT_CROSS_MARKET
    assert gap["anchor"]["classification"]["gap_through_state"] == v1.GAP_THROUGH_EVENT
    for metric in (v1.CROSS_MARKET_METRIC, v1.GAP_THROUGH_METRIC):
        assert gap["metrics"][metric]["in_denominator"] is True and gap["metrics"][metric]["numerator_hit"] is True
    # Q59: one venue late, the quorum met, so the class cannot be established
    blocked = _stop_slot(evidence, datetime(2025, 5, 7, 15, tzinfo=UTC))
    codes = blocked["anchor"]["classification"]["reason_codes"]
    assert "REQUIRED_PROVIDER_MISSING" in codes and blocked["anchor"]["classification"]["classification"] == v1.EVENT_NOT_CLASSIFIABLE
    for metric in T.STOP_METRICS:
        assert (blocked["metrics"][metric]["state"], blocked["metrics"][metric]["reason_codes"]) == (
            v1.STATE_NOT_EVALUABLE, ["REQUIRED_INPUT_MISSING"]), metric
    absent = _stop_slot(evidence, datetime(2025, 5, 9, 8, tzinfo=UTC))
    for metric in T.STOP_METRICS:
        assert (absent["metrics"][metric]["state"], absent["metrics"][metric]["reason_codes"]) == (
            v1.STATE_NOT_COMPARABLE, ["PROVIDER_QUORUM_ABSENT"]), metric
    after = _stop_slot(evidence, datetime(2025, 5, 9, 9, tzinfo=UTC))
    assert after["metrics"][v1.GAP_THROUGH_METRIC]["reason_codes"] == ["NO_PRIOR_OBSERVABLE_REFERENCE_PRICE", "PRIOR_REFERENCE_SESSION_MISSING"]
    assert after["metrics"][v1.CROSS_MARKET_METRIC]["state"] == v1.STATE_EVALUATED
    flat = _stop_slot(evidence, datetime(2025, 5, 13, 10, tzinfo=UTC))  # after the gap's stop-out
    assert flat["anchor"] is None and flat["inputs"] is None
    assert flat["metrics"][v1.CROSS_MARKET_METRIC]["reason_codes"] == ["CONTROL_TRACK_HAS_NO_ACTIVE_STOP"]
    assert flat["metrics"][v1.CROSS_MARKET_METRIC]["universe_path"] == [[ALL, True], [STOP_ACTIVE, False]]


def test_the_active_stop_identity_is_one_per_installed_stop(tier2) -> None:
    _, _, evidence = tier2
    anchors = [slot["anchor"] for slot in evidence["stop_slots"] if slot["anchor"] is not None]
    first, second = (_stop_slot(evidence, datetime(2025, 5, 4, hour, tzinfo=UTC))["anchor"] for hour in (2, 3))
    assert first["control_state_sha256"] != second["control_state_sha256"]  # marked NAV moves the state
    assert first["active_stop_identity"] == second["active_stop_identity"]  # S5A-5: one stop, one identity
    assert {anchor["active_stop_identity"] for anchor in anchors} == {first["active_stop_identity"]}
    assert first["active_stop_identity"] == T.active_stop_identity(first["installer"], first["stop_price"], "long", v1.CONTROL_TRACK)


def test_tier_two_shows_the_decision_metrics_inclusions_and_exclusions(tier2) -> None:
    _, _, evidence = tier2
    entry = _daily_slot(evidence, datetime(2025, 5, 4, 0, 5, tzinfo=UTC))["metrics"]
    assert entry[v1.RISK_SIZE_METRIC]["in_denominator"] is True  # both tracks permit, each with a positive size
    notionals = entry[v1.RISK_SIZE_METRIC]["evidence"]["position_notional"]
    assert Decimal(notionals[CONTROL]) > 0 and Decimal(notionals[CANDIDATE]) > 0
    assert entry[v1.TRADE_ELIGIBILITY_METRIC]["numerator_hit"] is False
    warm = _daily_slot(evidence, datetime(2025, 4, 25, 0, 5, tzinfo=UTC))["metrics"]
    assert warm[v1.REGIME_METRIC]["in_denominator"] is True  # the fixture's history before its start
    setup = warm[v1.SETUP_METRIC]
    assert setup["reason_codes"] == ["CANDIDATE_TRACK_NOT_EVALUABLE", "CONTROL_TRACK_NOT_EVALUABLE"]  # Q27's window
    # S5A-R1-3: the setup owner's required inputs are not all present, so the slot is not data-valid
    assert setup["universe_path"] == [[ALL, True], [v1.UNIVERSE_DATA_VALID, False]]
    missing = _daily_slot(evidence, datetime(2025, 5, 21, 0, 5, tzinfo=UTC))["metrics"]
    for metric in T.DAILY_METRICS:
        assert missing[metric]["state"] == v1.STATE_REFERENCE_UNAVAILABLE and missing[metric]["reason_codes"] == ["CANDIDATE_REFERENCE_UNAVAILABLE"]
        assert missing[metric]["universe_path"] == [[ALL, True], [v1.UNIVERSE_DATA_VALID, False]]
    held = _daily_slot(evidence, datetime(2025, 5, 6, 0, 5, tzinfo=UTC))["metrics"][v1.RISK_SIZE_METRIC]
    assert (held["state"], held["in_universe"]) == (v1.STATE_EVALUATED, False)  # both in position, neither permits
    assert held["universe_path"][-1] == [v1.UNIVERSE_TRADE_ELIGIBLE, False]
    aggregates = evidence["aggregates"]
    assert aggregates[v1.RISK_SIZE_METRIC]["statistic"]["statistic"] == v1.RISK_SIZE_STATISTIC
    assert aggregates[v1.REGIME_METRIC]["statistic"]["synthetic"] is True


def test_every_record_takes_one_v1_state_and_v1_reasons(tier1, tier2) -> None:
    """S5A-6 and S5A-7."""

    vocabulary = {*v1.OBSERVATION_REASON_VOCABULARY, v1.EXOGENOUS_DIVERGENCE_REASON}
    for evidence in (tier1[2], tier2[2]):
        for metric, record in _records(evidence):
            assert record["state"] in v1.OBSERVATION_STATES, metric
            assert set(record["reason_codes"]) <= vocabulary, (metric, record["reason_codes"])
            assert (record["state"] == v1.STATE_EVALUATED) == (not record["reason_codes"])
            chain = T.universe_chain(metric)
            path = record["universe_path"]
            assert [name for name, _ in path] == list(chain[: len(path)]) and path[0] == [ALL, True]
            assert all(member for _, member in path[:-1]) and record["in_universe"] == (path[-1][1] and len(path) == len(chain))
            assert record["in_denominator"] == (record["in_universe"] and record["state"] == v1.STATE_EVALUATED)
            assert isinstance(record["numerator_hit"], bool) == record["in_denominator"]


def test_a_session_whose_hour_arrives_after_its_origin_is_absent_whatever_planted_it() -> None:
    """S5A-R1-4: an unplanted constituent one second late leaves the session absent."""

    market = A.EvaluableMarket()
    day = datetime(2025, 3, 11, tzinfo=UTC)
    origin = B.session_origin("1d", day)
    hours = [bar for bar in market._reference(CONTROL, A.CONTROL_PROVIDER, observed=True) if day <= bar.timestamp < day + timedelta(days=1)]
    assert len(hours) == 24 and all((A.CONTROL_PROVIDER, bar.timestamp) not in A.PLANTED_HOURS for bar in hours)
    (session,) = market._sessions(tuple(hours), "1d")
    assert (session.timestamp, session.ingested_at) == (day, origin)
    late = [*hours[:-1], dataclasses.replace(hours[-1], ingested_at=origin + timedelta(seconds=1))]
    assert market._sessions(tuple(late), "1d") == ()
    on_time = [*hours[:-1], dataclasses.replace(hours[-1], ingested_at=origin)]
    assert market._sessions(tuple(on_time), "1d") == (session,)


def test_tier_two_sessions_are_derived_at_their_origins() -> None:
    market = A.EvaluableMarket()
    candidate = {bar.timestamp: bar for bar in market.sessions[CANDIDATE]["1d"]}
    control = {bar.timestamp: bar for bar in market.sessions[CONTROL]["1d"]}
    day = datetime(2025, 5, 20, tzinfo=UTC)
    assert day in control and day not in candidate  # its 23:00 hour arrived after the day's origin
    week = {bar.timestamp: bar for bar in market.sessions[CANDIDATE]["1w"]}
    assert datetime(2025, 5, 19, tzinfo=UTC) in week  # it arrived before the week's origin
    assert datetime(2025, 5, 9, tzinfo=UTC) in candidate  # a late hour admitted by its day's origin
    for bars in (market.sessions[CANDIDATE]["1d"], market.sessions[CONTROL]["1w"]):
        assert all(bar.ingested_at == B.session_origin(bar.timeframe, bar.timestamp) for bar in bars)
    assert datetime(2025, 5, 20, 23, tzinfo=UTC) not in market.index[CANDIDATE]  # no engine bar at its origin


def test_the_closure_matrix_reads_only_a_replayed_graph_and_applies_each_tiers_requirement(graph) -> None:
    built, replayed, _ = graph
    record = replayed.record
    verified = replayed.graph
    for tier, field, metric in ((A.TIER_EVALUABLE, "included_slots", v1.RISK_SIZE_METRIC),
                                (A.TIER_EVALUABLE, "excluded_slots", v1.REGIME_METRIC),
                                (A.TIER_CHAIN, "excluded_slots", v1.ISOLATED_VENUE_METRIC)):
        starved = copy.deepcopy(verified)
        starved["tiers"][tier]["metric_evidence"]["aggregates"][metric][field] = 0
        with pytest.raises(A.AcceptanceRefused, match=f"7/8 metrics are replayable: \\['{metric}'\\]"):
            A._closure_matrix(starved, record)
    disagreed = copy.deepcopy(record)
    disagreed["tiers"][A.TIER_CHAIN]["replayed_and_agreed"] = False
    with pytest.raises(A.AcceptanceRefused, match="0/8"):
        A._closure_matrix(verified, disagreed)
    for presented in (built, {"graph": built, "record": record}):
        with pytest.raises(A.AcceptanceRefused, match="replayed acceptance graph"):
            A.metric_replay_closure_matrix(presented)
    with pytest.raises(A.AcceptanceRefused, match="only from replay_acceptance_graph"):
        A.AcceptanceReplay(M.canonical_json(built), M.canonical_json(record), replayed.histories_json)


def test_a_tampered_graph_refuses_its_replay(graph) -> None:
    built, replayed, _ = graph
    histories = replayed.histories
    unsealed = copy.deepcopy(built)
    unsealed["tiers"][A.TIER_CHAIN]["last_decision"] = "2026-04-10T00:05:00+00:00"
    with pytest.raises(A.AcceptanceRefused, match="digest"):
        A.replay_acceptance_graph(unsealed, histories)
    with pytest.raises(A.AcceptanceRefused, match="exactly its contract, schema, tiers and digest"):
        A.replay_acceptance_graph(_resealed({**built, "extra": 1}), histories)
    for root in ([], 1, None, "graph"):
        with pytest.raises(A.AcceptanceRefused, match="is a JSON object"):
            A.replay_acceptance_graph(root, histories)
    floated = copy.deepcopy(built)
    floated["tiers"][A.TIER_CHAIN]["metric_evidence"]["aggregates"][v1.REGIME_METRIC]["included_slots"] = 0.0
    with pytest.raises(A.AcceptanceRefused, match="holds a float"):
        A.replay_acceptance_graph(floated, histories)
    # resealed: tier 1 replays first, so these refuse before tier 2 runs (S5A-2, S5A-3)
    for change, path in (
        (lambda tier: tier.update(last_decision="2026-04-10T00:05:00+00:00"), "/last_decision"),
        (lambda tier: tier.update(note="x"), "/note"),
        (lambda tier: tier["chronologies"][CONTROL].update(head_sha256="0" * 64), "/chronologies/CONTROL_REFERENCE/head_sha256"),
        (lambda tier: tier["metric_evidence"].update(synthetic=1), "/metric_evidence/synthetic"),
        (lambda tier: tier["chain_evidence"]["stage4_records"].pop(), "/chain_evidence/stage4_records\\[len\\]"),
    ):
        tampered = copy.deepcopy(built)
        change(tampered["tiers"][A.TIER_CHAIN])
        with pytest.raises(A.AcceptanceRefused, match=f"TIER_1_CHAIN_PATH record differs from the recomputation at {path}"):
            A.replay_acceptance_graph(_resealed(tampered), histories)
    with pytest.raises(A.AcceptanceRefused, match="exactly the tiers"):
        A.replay_acceptance_graph(_resealed({**built, "tiers": {A.TIER_CHAIN: built["tiers"][A.TIER_CHAIN]}}), histories)
    with pytest.raises(A.AcceptanceRefused, match="this contract's"):
        A.replay_acceptance_graph(_resealed({**built, "acceptance_contract_sha256": "0" * 64}), histories)


# --------------------------------------------------------------------------- #
# B. Each metric's replay refuses tampered evidence (F4)
# --------------------------------------------------------------------------- #


def _replay(tier, evidence):
    source, chronologies = tier[0], tier[1]
    return T.replay_metric_evidence(evidence, control=chronologies[CONTROL], candidate=chronologies[CANDIDATE], stop_source=source,
                                    synthetic=True)


@pytest.mark.parametrize("metric", sorted(v1.TARGET_METRICS))
def test_each_metrics_replay_refuses_its_own_tampered_slot(tier2, metric: str) -> None:
    _, _, evidence = tier2
    slots = "daily_slots" if metric in T.DAILY_METRICS else "stop_slots"
    index = next(i for i, slot in enumerate(evidence[slots]) if slot["metrics"][metric]["in_denominator"])
    for field, value in (("numerator_hit", None), ("in_denominator", False), ("state", v1.STATE_NOT_COMPARABLE)):
        tampered = copy.deepcopy(evidence)
        item = tampered[slots][index]["metrics"][metric]
        item[field] = (not item[field]) if value is None else value
        with pytest.raises(T.MetricRefused, match=f"/{slots}\\[{index}\\]/metrics/{metric}/{field}"):
            _replay(tier2, tampered)


def test_a_tampered_field_of_another_type_or_an_aggregate_refuses(tier2) -> None:
    _, _, evidence = tier2
    assert _replay(tier2, evidence) == evidence
    for path, value in ((("synthetic",), 1), (("aggregates", v1.REGIME_METRIC, "numerator"), 0), (("universes", v1.REGIME_METRIC), "X")):
        tampered = copy.deepcopy(evidence)
        target = tampered
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        with pytest.raises(T.MetricRefused, match="/" + "/".join(path)):
            _replay(tier2, tampered)
    assert X.first_difference({"a": [True]}, {"a": [1]}) == "/a[0]" and X.first_difference({"a": 1}, {"a": 1}) is None
    assert X.first_difference({"a": "0.1"}, {"a": 0.1}) == "/a"
    for root in ([], 1, None):
        with pytest.raises(T.MetricRefused, match="differs from the recomputation at /"):
            _replay(tier2, root)
    # S5A-R1-1: a JSON number in place of a decimal text, or a Decimal object, refuses before any comparison
    hour = next(slot for slot in evidence["stop_slots"] if slot["inputs"] is not None)
    index = evidence["stop_slots"].index(hour)
    for value in (float(hour["inputs"]["references"][CONTROL]["open"]), Decimal(hour["inputs"]["references"][CONTROL]["open"])):
        tampered = copy.deepcopy(evidence)
        tampered["stop_slots"][index]["inputs"]["references"][CONTROL]["open"] = value
        with pytest.raises(T.MetricRefused, match=f"holds a {type(value).__name__}"):
            _replay(tier2, tampered)


def test_a_chronology_presenting_a_field_of_another_type_refuses(tier1) -> None:
    source, chronologies, _, _ = tier1
    kwargs = dict(role=CONTROL, genesis_cutoff=A.CHAIN_GENESIS, last_decision=A.CHAIN_HEAD, inputs=source, config=A.load_strategy_config())
    index = next(i for i, entry in enumerate(chronologies[CONTROL].entries) if entry["decision"] is not None)
    presented = chronologies[CONTROL].entries
    assert presented[index]["decision"]["envelope"]["complete"] is False
    presented[index]["decision"]["envelope"]["complete"] = 0  # equal to False, of another type (S5A-3)
    with pytest.raises(X.ChronologyRefused, match=f"at slot {index}"):
        X.verify_track_chronology(presented, **kwargs)
    # S5A-R1-1: a JSON number in place of the decimal text it reads as
    presented = chronologies[CONTROL].entries
    price = presented[index]["decision"]["price"]
    presented[index]["decision"]["price"] = float(price)
    with pytest.raises(X.ChronologyRefused, match="holds a float"):
        X.verify_track_chronology(presented, **kwargs)
    for root in (None, 1, {"entries": []}):
        with pytest.raises(X.ChronologyRefused, match="sequence of entries"):
            X.verify_track_chronology(root, **kwargs)
    assert X.verify_track_chronology(chronologies[CONTROL].entries, **kwargs).head_sha256 == chronologies[CONTROL].head_sha256


def test_tracks_run_under_different_configurations_are_never_compared(tier1) -> None:
    """S5A-R1-2: the strategy configuration is a shared exogenous input (V1)."""

    source, chronologies, _, _ = tier1
    config = A.load_strategy_config()
    other = dataclasses.replace(config, identity=dataclasses.replace(config.identity, parameter_set_id="synthetic_other_parameters"))
    assert chronologies[CONTROL].as_record()["strategy_config_sha256"] == M.digest(config)
    candidate = X.run_track_chronology(role=CANDIDATE, genesis_cutoff=A.CHAIN_GENESIS, last_decision=A.CHAIN_HEAD, inputs=source, config=other)
    assert candidate.strategy_config_sha256 == M.digest(other) != M.digest(config)
    assert candidate.entries[-1]["decision"]["shared_inputs_sha256"] == chronologies[CONTROL].entries[-1]["decision"]["shared_inputs_sha256"]
    evidence = T.build_metric_evidence(control=chronologies[CONTROL], candidate=candidate, stop_source=source, synthetic=True)
    for metric, record in _records(evidence):
        # the flat control track has no stop in force, which stays recorded beside the divergence (S5A-R2-3)
        reasons = [v1.EXOGENOUS_DIVERGENCE_REASON] if metric in T.DAILY_METRICS else ["CONTROL_TRACK_HAS_NO_ACTIVE_STOP", v1.EXOGENOUS_DIVERGENCE_REASON]
        assert (record["state"], record["reason_codes"]) == (v1.STATE_NOT_COMPARABLE, reasons), metric
        assert record["universe_path"] == [[ALL, True], [T.universe_chain(metric)[1], False]]
    assert all(slot["inputs"] is None for slot in evidence["stop_slots"])  # nothing is read for a diverged pair


class _DivergedSource:
    """Tier 1's chain source, with the candidate's shared inputs changed at one daily decision."""

    def __init__(self, inner, decision):
        self.inner, self.decision = inner, decision

    def engine_bars(self, role, *, genesis_cutoff, last_decision):
        return self.inner.engine_bars(role, genesis_cutoff=genesis_cutoff, last_decision=last_decision)

    def daily_inputs(self, decision_time, role):
        track, shared = self.inner.daily_inputs(decision_time, role)
        if decision_time == self.decision:
            shared = dataclasses.replace(shared, liquidation_percentile={
                "decision_time": X.C._iso(decision_time), "liquidation_percentile": "50.00", "reason_codes": []})
        return track, shared


def test_shared_inputs_diverged_at_a_decision_also_exclude_the_hourly_slot_decided_then(tier1) -> None:
    """S5A-R2-1: V1's rule holds at the decision instant, for the hourly slot decided there too."""

    source, chronologies, _, _ = tier1
    decision = A.CHAIN_GENESIS + timedelta(days=1)
    candidate = X.run_track_chronology(role=CANDIDATE, genesis_cutoff=A.CHAIN_GENESIS, last_decision=A.CHAIN_HEAD,
                                       inputs=_DivergedSource(source, decision), config=A.load_strategy_config())
    assert candidate.strategy_config_sha256 == chronologies[CONTROL].strategy_config_sha256
    evidence = T.build_metric_evidence(control=chronologies[CONTROL], candidate=candidate, stop_source=source, synthetic=True)
    for slot in evidence["daily_slots"]:
        diverged = slot["decision_time"] == _iso(decision)
        assert (v1.EXOGENOUS_DIVERGENCE_REASON in slot["metrics"][v1.REGIME_METRIC]["reason_codes"]) is diverged
    for slot in evidence["stop_slots"]:
        reasons = slot["metrics"][v1.CROSS_MARKET_METRIC]["reason_codes"]
        assert (v1.EXOGENOUS_DIVERGENCE_REASON in reasons) is (slot["decision_time"] == _iso(decision)), slot["decision_time"]


def test_a_track_lacking_its_owners_inputs_is_not_data_valid(graph) -> None:
    """S5A-R1-3: at tier 1's genesis no component score exists, so no daily metric's slot is data-valid."""

    built, _, _ = graph
    first = built["tiers"][A.TIER_CHAIN]["metric_evidence"]["daily_slots"][0]["metrics"]
    for metric in T.DAILY_METRICS:
        assert first[metric]["universe_path"] == [[ALL, True], [v1.UNIVERSE_DATA_VALID, False]], metric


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
    source, chronologies, evidence, _ = tier1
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
    after = T._daily_slot(control, changed)
    for metric in (v1.REGIME_METRIC, v1.SETUP_METRIC):
        assert after[metric]["in_denominator"] is base[metric]["in_denominator"] is True, metric
        assert after[metric]["universe_path"] == base[metric]["universe_path"], metric
        assert after[metric]["numerator_hit"] is True and base[metric]["numerator_hit"] is False, metric
    held_control, held_candidate = _pair(tier2, HELD_DAY)
    held = T._daily_slot(held_control, held_candidate)[v1.TRADE_ELIGIBILITY_METRIC]
    assert held["in_denominator"] is True and held["numerator_hit"] is False


def test_the_regime_evidence_holds_both_scores_beside_the_compared_label(tier2) -> None:
    """V1's regime contract (XR1-3): each track's raw and smoothed scores are persisted beside the
    categorical label, exactly its decision record's, and never compared."""

    _, chronologies, evidence = tier2
    decisions = {role: {entry["decision_time"]: entry["decision"] for entry in chronologies[role].entries if entry["decision"]}
                 for role in (CONTROL, CANDIDATE)}
    included = [slot for slot in evidence["daily_slots"] if slot["metrics"][v1.REGIME_METRIC]["in_denominator"]]
    assert included
    for slot in included:
        for role in (CONTROL, CANDIDATE):
            regime = decisions[role][slot["decision_time"]]["regime"]
            held = slot["metrics"][v1.REGIME_METRIC]["evidence"][role]
            assert held == {"classification": regime["classification"], "complete": regime["complete"], "score": regime["score"],
                            "smoothed_score": regime["smoothed_score"]}
            assert held["score"] is not None and held["smoothed_score"] is not None
    control, candidate = _pair(tier2, ENTRY_DAY)
    base = T._daily_slot(control, candidate)[v1.REGIME_METRIC]
    rescored = copy.deepcopy(candidate)
    rescored["decision"]["regime"]["score"] = str(Decimal(rescored["decision"]["regime"]["score"]) + 1)
    after = T._daily_slot(control, rescored)[v1.REGIME_METRIC]
    assert after["numerator_hit"] is base["numerator_hit"] and after["universe_path"] == base["universe_path"]
    assert after["evidence"][CANDIDATE]["score"] != base["evidence"][CANDIDATE]["score"]
    assert "evidence_beside" in T.metric_layer_contract() and v1.REGIME_METRIC in T.metric_layer_contract()["evidence_beside"]


def test_the_trade_action_evidence_holds_v1s_reproduction_evidence(tier2) -> None:
    """V1's trade-action contract (XR1-4): each track's reproduction evidence at each daily decision,
    beside the compared envelope: the state before, the envelope's lifecycle events, and the state once
    every intent the decision issued has ended, at the later entry recording it (Q42)."""

    _, chronologies, evidence = tier2
    entries = {role: list(chronologies[role].entries) for role in (CONTROL, CANDIDATE)}
    by_digest = {role: {entry[M.DIGEST_FIELD]: entry for entry in entries[role]} for role in (CONTROL, CANDIDATE)}
    keys = {CONTROL: "control_entry_sha256", CANDIDATE: "candidate_entry_sha256"}
    seen, resolved = set(), set()
    for slot in evidence["daily_slots"]:
        assert slot["metrics"][v1.TRADE_ACTION_METRIC]["evidence"] is not None
        for role in (CONTROL, CANDIDATE):
            record, entry = slot["trade_action_reproduction"][role], by_digest[role][slot[keys[role]]]
            if entry["decision"] is None:
                assert record is None
                continue
            assert record["before"]["state_sha256"] == entry["state"][M.DIGEST_FIELD]
            assert record["pre_slot_state_sha256"] == entry["decision"]["pre_slot_state_sha256"]
            assert record["lifecycle_event"] == [item["lifecycle_event"] for item in entry["decision"]["envelope"]["elements"]]
            assert record["lifecycle_state_before"] == record["before"]["lifecycle_state"]
            seen.add(record["resolution"])
            if record["resolution"] == T.REPRODUCTION_NO_INTENT:
                assert record["after"] == record["before"] and record["intents"] == []
            # XR1-R1-2: an intent the engine ends resolves at its event's own time, the bar's close (Q42)
            for intent in record["intents"]:
                if intent["outcome"] in T.RESOLVING_EVENT_STATUSES:
                    ending = by_digest[role][intent["entry_sha256"]]
                    (event,) = [item for item in ending["events"] if item["source_id"] == intent["source_id"]
                                and item["status"] == intent["outcome"]]
                    assert intent["resolved_at"] == event["occurred_at"] == _iso(datetime.fromisoformat(ending["observation_time"]) + HOUR)
                    resolved.add((role, intent["source_id"]))
    assert seen == {T.REPRODUCTION_NO_INTENT, T.REPRODUCTION_RESOLVED} and resolved
    # the entry: decided in WATCH, filled at the first full bar after its hand-off, OPEN_INITIAL after
    slot = next(item for item in evidence["daily_slots"] if item["decision_time"] == _iso(ENTRY_DAY))
    record = slot["trade_action_reproduction"][CONTROL]
    assert record["lifecycle_event"] == ["ENTER"]
    assert (record["lifecycle_state_before"], record["lifecycle_state_after"]) == ("WATCH", "OPEN_INITIAL")
    (intent,) = record["intents"]
    assert (intent["kind"], intent["outcome"]) == ("intent", "EXECUTED")
    filled = by_digest[CONTROL][intent["entry_sha256"]]
    # handed over at the next slot, filled on the first full bar after it, at that bar's close (Q42)
    assert filled["observation_time"] == _iso(ENTRY_DAY - v1.DECISION_DELAY + HOUR)
    assert intent["resolved_at"] == _iso(ENTRY_DAY - v1.DECISION_DELAY + 2 * HOUR)
    assert record["after"]["state_sha256"] == filled["state"][M.DIGEST_FIELD] and record["after"]["tranches"]
    assert record["after"]["nav"] == filled["state"]["nav"] and record["after"]["active_stop"] == filled["state"]["stop_price"]
    index = next(i for i, entry in enumerate(entries[CONTROL]) if entry["decision_time"] == _iso(ENTRY_DAY))
    # a hand-off recorded stale ends the intent there
    stale = copy.deepcopy(entries[CONTROL])
    assert stale[index + 1]["handoff"]["outcome"] == X.HANDOFF_HANDED
    stale[index + 1]["handoff"]["outcome"] = X.HANDOFF_STALE
    ended = T._reproduction(stale, index)
    assert ended["intents"][0]["outcome"] == "HANDOFF_STALE" and ended["after"]["state_sha256"] == stale[index + 1]["state"][M.DIGEST_FIELD]
    assert ended["intents"][0]["resolved_at"] == stale[index + 1]["decision_time"]  # the slot recording the hand-off
    # an intent the chronology never ends is unresolved, with no state after
    cut = T._reproduction(entries[CONTROL][: entries[CONTROL].index(filled)], index)
    assert cut["resolution"] == T.REPRODUCTION_UNRESOLVED and cut["after"] is None and cut["lifecycle_state_after"] is None
    # a pending ADD ends at its dropped follow-up
    pending = copy.deepcopy(entries[CONTROL])
    pending[index]["decision"]["intent"] = None
    pending[index]["decision"]["pending_add"] = {"source_id": "pending-add"}
    pending[index + 2]["followup"] = {"decision_time": pending[index]["decision_time"], "outcome": M.FOLLOWUP_ADD_DROPPED,
                                      "resolved_at": pending[index + 2]["decision_time"]}
    dropped = T._reproduction(pending, index)
    assert [(item["kind"], item["outcome"], item["resolved_at"]) for item in dropped["intents"]] == [
        ("pending_add", M.FOLLOWUP_ADD_DROPPED, pending[index + 2]["decision_time"])]
    assert v1.TRADE_ACTION_METRIC in T.metric_layer_contract()["evidence_beside"]


def test_one_suppressed_element_on_one_track_is_an_action_disagreement(tier2) -> None:
    """Q17: both tracks emit the same element; one also records a suppressed one."""

    control, candidate = _pair(tier2, HELD_DAY)
    assert control["decision"]["envelope"]["elements"] == candidate["decision"]["envelope"]["elements"]
    assert T._daily_slot(control, candidate)[v1.TRADE_ACTION_METRIC]["numerator_hit"] is False
    suppressed = copy.deepcopy(candidate)
    suppressed["decision"]["envelope"]["elements"].append(
        {"action": "ADD", "lifecycle_event": "ADD", "owner": "btc_predictor.signals.add_requirements", "reason_codes": ["ADD_SUPPRESSED_BY_TRIM"],
         "state": M.ELEMENT_SUPPRESSED})
    outcome = T._daily_slot(control, suppressed)[v1.TRADE_ACTION_METRIC]
    assert outcome["in_denominator"] is True and outcome["numerator_hit"] is True


def test_each_exclusion_takes_v1s_state_reason_and_universe(tier2) -> None:
    control, candidate = _pair(tier2, ENTRY_DAY)
    absent = {**copy.deepcopy(candidate), "decision": None, "daily": {**candidate["daily"], "outcome": X.DAILY_REFERENCE_BAR_MISSING}}
    for metric, outcome in T._daily_slot(control, absent).items():
        assert (outcome["state"], outcome["reason_codes"]) == (v1.STATE_REFERENCE_UNAVAILABLE, ["CANDIDATE_REFERENCE_UNAVAILABLE"]), metric
    # S5A-R2-2: a configuration divergence the chronologies show is recorded beside the missing reference
    for metric, outcome in T._daily_slot(control, absent, {CONTROL: "a" * 64, CANDIDATE: "b" * 64}).items():
        assert (outcome["state"], outcome["reason_codes"]) == (
            v1.STATE_REFERENCE_UNAVAILABLE, ["CANDIDATE_REFERENCE_UNAVAILABLE", v1.EXOGENOUS_DIVERGENCE_REASON]), metric
    diverged = copy.deepcopy(candidate)
    diverged["decision"]["shared_inputs_sha256"] = "0" * 64
    for metric, outcome in T._daily_slot(control, diverged).items():  # S5A-4
        assert (outcome["state"], outcome["reason_codes"]) == (v1.STATE_NOT_COMPARABLE, [v1.EXOGENOUS_DIVERGENCE_REASON]), metric
        assert outcome["universe_path"] == [[ALL, True], [v1.UNIVERSE_DATA_VALID, False]]
    incomplete = copy.deepcopy(control)
    incomplete["decision"]["regime"]["complete"] = False
    regime = T._daily_slot(incomplete, candidate)[v1.REGIME_METRIC]
    assert regime["reason_codes"] == ["CONTROL_TRACK_NOT_EVALUABLE"] and regime["universe_path"] == [[ALL, True], [v1.UNIVERSE_DATA_VALID, False]]
    unresolved = copy.deepcopy(candidate)
    permission = unresolved["decision"]["permission"]
    permission.update(state=M.NOT_COMPARABLE, unresolved=["reference_availability"])
    permission["sources"]["reference_availability"] = {CONTROL: True, CANDIDATE: False}
    outcome = T._daily_slot(control, unresolved)
    assert outcome[v1.TRADE_ELIGIBILITY_METRIC]["state"] == v1.STATE_REFERENCE_UNAVAILABLE
    assert outcome[v1.TRADE_ELIGIBILITY_METRIC]["reason_codes"] == ["CANDIDATE_REFERENCE_UNAVAILABLE", "CANDIDATE_TRACK_NOT_EVALUABLE"]
    assert outcome[v1.RISK_SIZE_METRIC]["reason_codes"] == outcome[v1.TRADE_ELIGIBILITY_METRIC]["reason_codes"]
    # one track permitting while the other holds a position, or while its size is not positive
    held_control, _ = _pair(tier2, HELD_DAY)
    held_control["decision"]["setups"] = copy.deepcopy(control["decision"]["setups"])
    held_control["decision"]["shared_inputs_sha256"] = candidate["decision"]["shared_inputs_sha256"]
    risk = T._daily_slot(held_control, candidate)[v1.RISK_SIZE_METRIC]
    assert risk["reason_codes"] == ["ONE_TRACK_POSITION_ACTIVE_ONE_TRACK_FLAT"] and risk["universe_path"][-1] == [v1.UNIVERSE_TRADE_ELIGIBLE, False]
    unsized = copy.deepcopy(candidate)
    unsized["decision"]["permission"].update(state=M.NOT_PERMITTED, failing=["risk_capacity"], reasons={"risk_capacity": M.REASON_NO_POSITIVE_SIZE})
    assert T._daily_slot(control, unsized)[v1.RISK_SIZE_METRIC]["reason_codes"] == ["ONE_TRACK_PRODUCED_NO_POSITIVE_RISK_SIZE"]
    vetoed = copy.deepcopy(candidate)
    vetoed["decision"]["permission"].update(state=M.NOT_PERMITTED, failing=["hard_veto"], reasons={"hard_veto": M.REASON_HARD_VETO})
    outside = T._daily_slot(control, vetoed)[v1.RISK_SIZE_METRIC]
    assert (outside["state"], outside["in_universe"]) == (v1.STATE_EVALUATED, False)
    with pytest.raises(T.MetricRefused, match="unknown daily outcome"):
        T._daily_slot(control, {**candidate, "daily": {**candidate["daily"], "outcome": "X"}})
    with pytest.raises(T.MetricRefused, match="carries its decision record"):
        T._daily_slot(control, {**candidate, "decision": None})
    with pytest.raises(T.MetricRefused, match="V1's vocabulary"):
        T._outcome(v1.REGIME_METRIC, [ALL], reasons=["REQUIRED_PROVIDER_MISSING"], member=False)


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
    assert crossed[v1.CROSS_MARKET_METRIC]["numerator_hit"] is True and crossed[v1.ISOLATED_VENUE_METRIC]["in_universe"] is False
    gapped_rows = {p: _row(p, hour, below, str(level - 100), below) for p in v1.REQUIRED_PROVIDER_IDS}
    gapped = run(tuple(gapped_rows.values()), {CONTROL: _reference(gapped_rows["bitstamp"]), CANDIDATE: _reference(rows["coinbase"])})
    assert gapped[v1.GAP_THROUGH_METRIC]["in_denominator"] is True
    assert gapped[v1.GAP_THROUGH_METRIC]["numerator_hit"] is False  # the candidate's open is above the stop
    unavailable = run(tuple(wick.values()), {**refs, CANDIDATE: None})
    isolated_unavailable = unavailable[v1.ISOLATED_VENUE_METRIC]
    assert isolated_unavailable["reason_codes"] == ["CANDIDATE_REFERENCE_UNAVAILABLE"] and isolated_unavailable["in_universe"] is True
    # Q59: the quorum met with one venue missing, against below the quorum
    blocked = run((rows["bitstamp"], wick["bitfinex"]), refs)
    assert {(m, r["state"], tuple(r["reason_codes"])) for m, r in blocked.items()} == {
        (m, v1.STATE_NOT_EVALUABLE, ("REQUIRED_INPUT_MISSING",)) for m in T.STOP_METRICS}
    lone = run((rows["bitstamp"],), refs)
    assert {(r["state"], tuple(r["reason_codes"])) for r in lone.values()} == {(v1.STATE_NOT_COMPARABLE, ("PROVIDER_QUORUM_ABSENT",))}
    # no open control position reads nothing; an open one without its installer has no identity
    flat_hour = datetime(2025, 5, 13, 10, tzinfo=UTC)
    source = _FixedSource(None)
    anchor, inputs, outcome = T._stop_slot(flat_hour, *opens[flat_hour], candidates[flat_hour], None, source)
    assert (anchor, inputs, source.calls) == (None, None, [])
    assert outcome[v1.GAP_THROUGH_METRIC]["reason_codes"] == ["CONTROL_TRACK_HAS_NO_ACTIVE_STOP"]

    def resealed(record: dict, **changes) -> dict:
        return M.sealed({key: value for key, value in {**record, **changes}.items() if key != M.DIGEST_FIELD})

    def own_stop(control: dict) -> dict:
        return X._stop_record(control, hour, X.TRACK_BY_ROLE[CONTROL])

    # an open stop whose state names no installer contradicts its own lifecycle, whose ENTER installs
    # one, so it refuses before any slot is decided (S5B-R1-7): a consistent open state always has one
    orphan = resealed(state, stop_installer=None)
    with pytest.raises(T.MetricRefused, match="position fields are not its lifecycle's"):
        T._stop_slot(hour, orphan, own_stop(orphan), candidates[hour], None, source)
    # S5B-7: the control stop is its state's own, field for field, before anything is decided
    for field, value in (("installer", None), ("stop_price", "1"), ("open_quantity", "0"), ("track", CANDIDATE), ("bar_start", flat_hour)):
        with pytest.raises(T.MetricRefused, match="the control stop is its own state's"):
            T._stop_slot(hour, state, {**stop, field: value}, candidates[hour], None, source)
    # S5A-R3-1: a candidate still at its frozen flat genesis has no lifecycle; the control stop places the slot
    genesis = next(state for start, state, _ in X.states_at_slot_opens(chronologies[CANDIDATE]))
    assert genesis["lifecycle"] is None and Decimal(genesis["open_quantity"]) == 0
    anchor, inputs, outcome = T._stop_slot(hour, state, stop, genesis, None, source, {CONTROL: "a" * 64, CANDIDATE: "b" * 64})
    assert inputs is None and source.calls == [] and anchor["active_stop_identity"]
    assert {tuple(map(tuple, r["universe_path"]))[:2] for r in outcome.values()} == {((ALL, True), (STOP_ACTIVE, True))}
    classified = _FixedSource(X.build_stop_inputs(observation_time=hour, providers=tuple(wick.values()), prior_providers=prior,
                                                  references=refs, evidence={}, refusal=None))
    anchor, _, outcome = T._stop_slot(hour, state, stop, genesis, None, classified)
    assert anchor["candidate_position_state"] == anchor["classification"]["candidate_position_state"] == "WATCH"
    assert outcome[v1.ISOLATED_VENUE_METRIC]["in_denominator"] is True
    # S5A-R4-1: each track's state is its sealed record, exactly the flat genesis or with the owner's whole lifecycle
    assert genesis == X.flat_genesis_state()
    held = next(state for _, state, _ in X.states_at_slot_opens(chronologies[CANDIDATE]) if state["lifecycle"] is not None)
    life = held["lifecycle"]
    malformed = [
        ({**genesis, "extra": None}, "position-state record"),
        ({**genesis, "cash": "1"}, "sealed by its own digest"),
        (resealed(genesis, open_quantity="1"), "frozen flat genesis"),
        (resealed(genesis, cash="1", nav="1"), "frozen flat genesis"),
        (resealed(genesis, stop_price="1"), "frozen flat genesis"),
        (resealed(held, lifecycle="WATCH"), "complete record"),
        (resealed(held, lifecycle={"direction": life["direction"], "state": life["state"]}), "complete record"),
        (resealed(held, lifecycle={**life, "state": "NOT_A_STATE"}), "state and direction"),
        (resealed(held, lifecycle={**life, "direction": "sideways"}), "state and direction"),
        # S5B-7: the lifecycle owner's own restore replays every lifecycle and must reproduce it exactly
        (resealed(held, lifecycle={**life, "transitions": None}), "not one the lifecycle owner restores"),
        (resealed(held, lifecycle={**life, "quantity": "999"}), "not one the lifecycle owner restores"),
        (resealed(held, lifecycle={**life, "tranche_count": bool(life["tranche_count"])}), "not the record its own transitions replay to"),
        # S5B-R1-7: a valid lifecycle inside outer fields that contradict it
        (resealed(held, open_quantity="1", stop_price="50000"), "position fields are not its lifecycle's"),
        (resealed(held, average_entry_price="1"), "position fields are not its lifecycle's"),
    ]
    for candidate, reason in malformed:
        with pytest.raises(T.MetricRefused, match=reason):
            T._stop_slot(hour, state, stop, candidate, None, classified)
        # a diverged slot reads no candidate state (S5A-R3-1)
        assert T._stop_slot(hour, state, stop, candidate, None, classified, None, True)[1] is None
    control_life = state["lifecycle"]
    for control, reason in ((resealed(state, lifecycle={"state": life["state"]}), "complete record"),
                            ({**state, "nav": "1"}, "sealed by its own digest"),
                            (resealed(state, lifecycle={**control_life, "transitions": None}), "not one the lifecycle owner restores")):
        with pytest.raises(T.MetricRefused, match=reason):
            T._stop_slot(hour, control, {**stop, "state_sha256": control[M.DIGEST_FIELD]}, held, None, classified)
    # S5B-7: checked before the early returns too: a slot with no active stop still checks its control state
    flat_state, _ = opens[flat_hour]
    assert flat_state["lifecycle"] is not None and Decimal(flat_state["open_quantity"]) == 0
    broken = resealed(flat_state, lifecycle={**flat_state["lifecycle"], "transitions": None})
    with pytest.raises(T.MetricRefused, match="not one the lifecycle owner restores"):
        T._stop_slot(flat_hour, broken, X._stop_record(broken, flat_hour, X.TRACK_BY_ROLE[CONTROL]), candidates[flat_hour], None, source)
    with pytest.raises(T.MetricRefused, match="its own state"):
        T._stop_slot(hour, state, {**stop, "state_sha256": "0" * 64}, held, None, classified)
    # S5A-R2-1 and S5A-R2-3: a diverged pair keeps the open control stop's membership and reads nothing
    for configurations, shared in (({CONTROL: "a" * 64, CANDIDATE: "b" * 64}, False), (None, True)):
        anchor, inputs, outcome = T._stop_slot(hour, state, stop, candidates[hour], None, source, configurations, shared)
        assert inputs is None and source.calls == [] and anchor["active_stop_identity"] and anchor["classification"] is None
        for metric, record in outcome.items():
            assert (record["state"], record["reason_codes"]) == (v1.STATE_NOT_COMPARABLE, [v1.EXOGENOUS_DIVERGENCE_REASON])
            assert record["universe_path"] == [[ALL, True], [STOP_ACTIVE, True], [T.universe_chain(metric)[-1], False]]
    with pytest.raises(T.MetricRefused, match="own StopInputs"):
        T._stop_slot(hour, state, stop, candidates[hour], None, _FixedSource(object()))


# --------------------------------------------------------------------------- #
# D. The stop reads (Q13, R3-4, RR4)
# --------------------------------------------------------------------------- #


def test_the_chain_source_reads_each_stop_slot_under_its_own_receipt(tier1) -> None:
    source = tier1[0]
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
    assert layer["reason_vocabulary"] == sorted({*v1.OBSERVATION_REASON_VOCABULARY, v1.EXOGENOUS_DIVERGENCE_REASON})
    universes = v1.decision_universe_contract()["universes"]
    for metric, chain in layer["universe_chains"].items():
        assert chain[-1] == v1.metric_evidence_contracts()["contracts"][metric]["universe"]
        assert all(universes[child]["parent_universe"] == parent for parent, child in zip(chain, chain[1:]))
    acceptance = A.acceptance_contract()
    assert acceptance["metric_layer_contract_sha256"] == layer[M.DIGEST_FIELD]
    assert len(acceptance["planted_hours"]) == len(A.PLANTED_HOURS)
    assert acceptance["identities"] == [identity.as_record() for identity in A.IDENTITIES]
    with pytest.raises(A.AcceptanceRefused, match="evaluable market"):
        A.EvaluableSource(object())
    with pytest.raises(A.AcceptanceRefused, match="unknown tier"):
        A._tier_source("TIER_3")


# --------------------------------------------------------------------------- #
# E. The persisted records (Q65, Q66, XR1-1)
# --------------------------------------------------------------------------- #


def _natives(captured: dict) -> list[dict]:
    return [A.native_from_persisted(fields) for fields in captured["native_records"]]


def _recaptured(captured: dict, **changes) -> dict:
    """A captured history with its attempts, native records, receipts or roster replaced, in its canonical form."""

    plan, receipts = captured["plan"], captured["receipts"]
    attempts = changes.get("attempts", captured["attempts"])
    records = changes.get("records", _natives(captured))
    return A._captured(plan, changes.get("receipts", receipts), attempts, records, changes.get("roster", captured["roster"]))


def test_a_native_record_persists_losslessly_and_only_in_its_owners_own_form() -> None:
    plan = A._chain_plan()
    records, _ = A._chain_captures(plan)
    for record in records.values():
        again = A.native_from_persisted(A.persisted_native(record))
        assert again == record and list(again) == list(record)
        assert [type(value) for value in again.values()] == [type(value) for value in record.values()]
    captured = A.chain_captured()
    assert captured == json.loads(M.canonical_json(captured))
    assert [A.persisted_native(record) for record in sorted(records.values(), key=lambda r: r["record_sha256"])] == captured["native_records"]
    sample = next(fields for fields in captured["native_records"] if any(kind == "decimal" for _, kind, _ in fields))
    at = {kind: next(i for i, field in enumerate(sample) if field[1] == kind) for kind in ("decimal", "datetime")}

    def swapped(index: int, field: list) -> list:
        changed = copy.deepcopy(sample)
        changed[index] = field
        return changed

    name, _, text = sample[at["decimal"]]
    for fields, match in (
        (swapped(at["decimal"], [name, "decimal", "+" + text]), "canonical form"),  # a text Decimal reads but never writes
        (swapped(at["decimal"], [name, "decimal", "NaN"]), "no persisted form"),
        (swapped(at["decimal"], [name, "float", 1.5]), "no type 'float'"),
        (swapped(at["decimal"], [name, "decimal", "x"]), "is not a decimal"),
        (swapped(at["datetime"], [sample[at["datetime"]][0], "datetime", sample[at["datetime"]][2].replace("Z", "+00:00")]),
         "canonical form"),
        (sample + [sample[0]], "one named"),
        ({"fields": sample}, "a list of fields"),
        # XR1-R1-3: a type tag that is not a string refuses before it is looked up
        (swapped(at["decimal"], [name, ["decimal"], text]), "one named"),
        (swapped(at["decimal"], [name, {"decimal": text}, text]), "one named"),
    ):
        with pytest.raises(A.AcceptanceRefused, match=match):
            A.native_from_persisted(fields)
    # a Decimal persisted as its text: the digest cannot tell them apart, its owner can
    retyped = copy.deepcopy(captured)
    index = retyped["native_records"].index(sample)
    retyped["native_records"][index][at["decimal"]][1] = "str"
    assert A.native_from_persisted(retyped["native_records"][index])[name] == text
    with pytest.raises(A.AcceptanceRefused, match="is not its owner's own record"):
        A.chain_source_from_history(retyped)


def test_tier_one_is_built_from_its_persisted_history_alone() -> None:
    """Q65: the persisted captured history verifies against the frozen head (XR1-2), its attempts are
    exactly the ones the receipts admit and its records exactly the ones the attempts name."""

    captured = A.chain_captured()
    assert captured["authorized_head_sha256"] == A.CHAIN_AUTHORIZED_HEAD_SHA256
    assert sorted(captured) == list(A.CAPTURED_FIELDS)
    source, canonical = A._chain_from_history(captured)
    assert canonical == captured and isinstance(source, X.ChainInputSource)
    natives = _natives(captured)
    observed = next(a for a in captured["attempts"] if a["native_record_sha256"] is not None)
    cases = [
        ({**captured, "authorized_head_sha256": "0" * 64}, "another authorized head"),
        ({**captured, "note": 1}, "holds exactly"),
        ({**captured, "receipts": {}}, "are lists"),
        (_recaptured(captured, attempts=captured["attempts"][1:]), "not exactly the ones the receipts admit"),
        (_recaptured(captured, records=[r for r in natives if r["record_sha256"] != observed["native_record_sha256"]]),
         "not exactly the ones the attempts name"),
        ({**captured, "attempts": list(reversed(captured["attempts"]))}, "in digest order"),
        ({**captured, "native_records": list(reversed(captured["native_records"]))}, "in digest order"),
        ({**captured, "attempts": [{**captured["attempts"][0], "reason": "another"}] + captured["attempts"][1:]},
         "does not reproduce its digest"),
    ]
    # a native record changed in value: its digest no longer reproduces
    changed = copy.deepcopy(captured)
    field = next(item for item in changed["native_records"][0] if item[1] == "decimal")
    field[2] = str(Decimal(field[2]) + 1)
    cases.append((changed, "does not reproduce its digest"))
    # an extra record, its owner's own, that no attempt names
    hour = next(r for r in natives if r["schema_version"] == C.OHLCV_HOUR_SCHEMA_VERSION)
    extra = B.build_ohlcv_hour(B.ohlcv_bar_from_record({**hour, "volume": hour["volume"] + 1}))
    cases.append((_recaptured(captured, records=[*natives, extra]), "not exactly the ones the attempts name"))
    # a substitute history: one attempt dropped and every receipt rebuilt consistently, under the frozen head
    plan = A._chain_plan()
    _, groups = A._chain_captures(plan)
    first = min(cutoff for cutoff, group in groups.items() if group)
    dropped = groups[first][0]
    substitute = {cutoff: [a for a in group if a is not dropped] for cutoff, group in groups.items()}
    cases.append((_recaptured(captured, receipts=A._chain_receipts(plan, substitute),
                              attempts=[a for a in captured["attempts"] if a[M.DIGEST_FIELD] != dropped[M.DIGEST_FIELD]]),
                  "does not end at the authorized head"))
    # XR1-R1-1: the ETF roster is persisted, exactly its owner's own record
    roster = captured["roster"]
    cases += [
        ({key: value for key, value in captured.items() if key != "roster"}, "holds exactly"),
        ({**captured, "roster": {**roster, "roster_id": "another"}}, "the persisted ETF roster is not its owner's own record"),
        ({**captured, "roster": C._sealed({**{k: v for k, v in roster.items() if k != M.DIGEST_FIELD}, "note": 1})},
         "the persisted ETF roster is not its owner's own record"),
    ]
    for presented, match in cases:
        with pytest.raises(A.AcceptanceRefused, match=match):
            A.chain_source_from_history(presented)
    # the source reads its funds from the persisted roster, never from the fixture's
    other = E.build_roster(roster["roster_id"], [{**fund, "citations": [{**fund["citations"][0], "retrieved_sha256": "1" * 64}]}
                                                 for fund in roster["funds"]])
    source, canonical = A._chain_from_history(_recaptured(captured, roster=other))
    assert source._etf.roster[M.DIGEST_FIELD] == other[M.DIGEST_FIELD] == canonical["roster"][M.DIGEST_FIELD] != roster[M.DIGEST_FIELD]


def test_a_malformed_persisted_history_is_a_typed_refusal(monkeypatch) -> None:
    """XR1-R1-3: a persisted history malformed in its structure refuses as a typed refusal, never as
    an untyped error: each malformed shape by its own check, and any structural error inside the
    checks by the boundary."""

    captured = A.chain_captured()
    cases = []
    for index, tag in ((0, ["decimal"]), (1, {"decimal": 1})):
        changed = copy.deepcopy(captured)
        changed["native_records"][index][1][1] = tag
        cases.append((changed, "one named"))
    cases += [
        ({**captured, "attempts": [[1, 2], *captured["attempts"][1:]]}, "a persisted attempt is not a record"),
        ({**captured, "receipts": ["x", *captured["receipts"][1:]]}, "receipt 0 is not a record"),
        ({**captured, "plan": [1]}, "capture plan is not a record"),
    ]
    for presented, match in cases:
        with pytest.raises(A.AcceptanceRefused, match=match):
            A.chain_source_from_history(presented)

    def structural(*args, **kwargs):
        raise TypeError("unhashable type: 'list'")

    monkeypatch.setattr(C, "_check_sealed", structural)
    with pytest.raises(A.AcceptanceRefused, match="a persisted chain history is malformed: TypeError: unhashable"):
        A.chain_source_from_history(captured)


def test_the_replay_refuses_persisted_records_that_are_not_the_recomputed_ones(graph) -> None:
    """The persisted children as presented, then each tier-1 record: every one the replay recomputes
    must equal its persisted one; tier 1 replays first, so these refuse before tier 2 runs."""

    built, replayed, _ = graph
    histories = replayed.histories
    assert sorted(histories) == list(A.HISTORY_CHILDREN)
    for presented, match in (
        ({name: histories[name] for name in A.HISTORY_CHILDREN[1:]}, "exactly the children"),
        ({**histories, "extra": {}}, "exactly the children"),
        ({**histories, A.CHAIN_HISTORY: {**histories[A.CHAIN_HISTORY], "tier": "x"}}, "does not reproduce its digest"),
        ({**histories, A.SIZING_INPUTS: _resealed({**histories[A.SIZING_INPUTS], "schema_version": "X"})}, "is not a"),
        ({**histories, A.CHAIN_HISTORY: _resealed({k: v for k, v in histories[A.CHAIN_HISTORY].items() if k != "captured"})},
         "holds its captured records"),
    ):
        with pytest.raises(A.AcceptanceRefused, match=match):
            A.replay_acceptance_graph(built, presented)
    chain = histories[A.CHAIN_HISTORY]
    for change, path in (
        (lambda record: record["chronologies"][CONTROL]["entries"][-1].update(bar="ABSENT"), "/chronologies/CONTROL_REFERENCE/entries"),
        (lambda record: record["chronologies"][CANDIDATE]["pre_slot_states"].popitem(), "/chronologies/CANDIDATE_REFERENCE/pre_slot_states"),
        (lambda record: record["derived"]["censuses"].pop(), "/derived/censuses"),
        (lambda record: record["derived"]["inputs"]["track"].pop(), "/derived/inputs/track"),
        (lambda record: record["derived"]["etf_decisions"].pop(), "/derived/etf_decisions"),
        # XR1-R1-1: the fixed liquidation days, each day's census and the flat genesis state are persisted records
        (lambda record: record["derived"]["liquidation_days"].pop(), "/derived/liquidation_days"),
        (lambda record: record["derived"]["liquidation_day_censuses"].pop(), "/derived/liquidation_day_censuses"),
        (lambda record: record["chronologies"][CONTROL]["genesis_state"].update(nav="1"), "/chronologies/CONTROL_REFERENCE/genesis_state"),
    ):
        tampered = copy.deepcopy(chain)
        change(tampered)
        with pytest.raises(A.AcceptanceRefused, match=f"the persisted {A.CHAIN_HISTORY} differs from the recomputation at {path}"):
            A.replay_acceptance_graph(built, {**histories, A.CHAIN_HISTORY: _resealed(tampered)})
    # tier 1 runs on the persisted roster: another owner-built roster gives another tier record
    roster = chain["captured"]["roster"]
    other = E.build_roster(roster["roster_id"], [{**fund, "citations": [{**fund["citations"][0], "retrieved_sha256": "1" * 64}]}
                                                 for fund in roster["funds"]])
    tampered = copy.deepcopy(chain)
    tampered["captured"] = _recaptured(chain["captured"], roster=other)
    with pytest.raises(A.AcceptanceRefused, match=f"the {A.TIER_CHAIN} record differs from the recomputation at"):
        A.replay_acceptance_graph(built, {**histories, A.CHAIN_HISTORY: _resealed(tampered)})


def test_tier_one_replays_without_the_fixture_and_tier_two_reproduces_its_records(graph, monkeypatch) -> None:
    """Q65: with the fixture's captures unavailable, tier 1 still replays, from the persisted history;
    tier 2 then refuses a persisted entry its replay does not reproduce."""

    built, replayed, _ = graph
    histories = replayed.histories
    record = replayed.record["tiers"]
    chain, evaluable = record[A.TIER_CHAIN]["persisted_history"], record[A.TIER_EVALUABLE]["persisted_history"]
    assert chain["source"] == A.PERSISTED_CHAIN_SOURCE and chain["authorized_head_sha256"] == A.CHAIN_AUTHORIZED_HEAD_SHA256
    assert (chain["receipts"], chain["censuses"], chain["shared_inputs"], chain["track_inputs"]) == (49, 30, 3, 6)
    assert chain["attempts"] > 0 and chain["native_records"] > 0 and chain["digests_resolved"] > 0
    assert chain["liquidation_days"] == 3 and chain["roster_sha256"] == histories[A.CHAIN_HISTORY]["captured"]["roster"][M.DIGEST_FIELD]
    assert chain["references"][A.REFERENCE_RERUN] == 0 and chain["references"][A.REFERENCE_RECORD] > 0
    assert evaluable["references"][A.REFERENCE_RERUN] == evaluable["input_digests_resolved_by_rerun"]
    assert evaluable["source"] == A.CLOSED_FORM_SOURCE and evaluable["sizing_opportunities"] == 1
    assert evaluable["entries"] == {CONTROL: 1465, CANDIDATE: 1465} and evaluable["input_digests_resolved_by_rerun"] > 0
    # the sizing opportunity's persisted inputs are the ones its decisions bind (Q66)
    (opportunity,) = histories[A.SIZING_INPUTS]["opportunities"]
    for role in (CONTROL, CANDIDATE):
        entries = histories[A.EVALUABLE_HISTORIES[role]]["entries"]
        decision = next(e for e in entries if e["decision_time"] == opportunity["decision_time"])["decision"]
        assert decision["track_inputs_sha256"] == opportunity["track_inputs"][role][M.DIGEST_FIELD]
        assert decision["shared_inputs_sha256"] == opportunity["shared_inputs"][M.DIGEST_FIELD]
    monkeypatch.setattr(A, "chain_captured", lambda: pytest.fail("the replay read the fixture's history"))
    monkeypatch.setattr(A, "_chain_captures", lambda plan: pytest.fail("the replay read the fixture's captures"))
    tampered = copy.deepcopy(histories[A.EVALUABLE_HISTORIES[CANDIDATE]])
    tampered["entries"][700]["bar"] = "ABSENT" if tampered["entries"][700]["bar"] != "ABSENT" else "PRESENT"
    name = A.EVALUABLE_HISTORIES[CANDIDATE]
    with pytest.raises(A.AcceptanceRefused, match=f"the persisted {name} differs from the recomputation at /entries"):
        A.replay_acceptance_graph(built, {**histories, name: _resealed(tampered)})


_DIGEST = re.compile(r"[0-9a-f]{64}")


def _digests_named(node, field=None):
    """This test's own walk: every digest string at any depth, under its nearest field, a record's own aside."""

    if isinstance(node, dict):
        for key, value in node.items():
            if key != M.DIGEST_FIELD:
                yield from _digests_named(value, field if _DIGEST.fullmatch(key) else key)
    elif isinstance(node, list):
        for value in node:
            yield from _digests_named(value, field)
    elif isinstance(node, str) and _DIGEST.fullmatch(node):
        yield field, node


def _records_held(node, held):
    if isinstance(node, dict):
        if isinstance(node.get(M.DIGEST_FIELD), str):
            held.add(node[M.DIGEST_FIELD])
        for value in node.values():
            _records_held(value, held)
    elif isinstance(node, list):
        for value in node:
            _records_held(value, held)
    return held


def test_every_digest_a_tier_names_resolves_inside_its_persisted_records(graph) -> None:
    """Q65, Q66, XR1-R1-1: every digest a tier's graph record and persisted records name, walked by this
    test on its own, is a record they hold, a bound owner's value, an identifier, or on tier 2 one of
    Q66's rerun inputs; and a record a tier names that its persisted records do not hold refuses."""

    _, replayed, _ = graph
    histories, tiers = replayed.histories, replayed.graph["tiers"]
    _, _, ledger_entry = L.genesis_release()
    owners = {"definition_sha256": {L.GENESIS_DEFINITION_SHA256}, "identity_sha256": {i.identity_sha256 for i in A.IDENTITIES},
              "layer_contract_sha256": {T.metric_layer_contract()[M.DIGEST_FIELD]}, "ledger_entry_sha256": {ledger_entry[L.DIGEST_FIELD]},
              "ledger_head_sha256": {L.ledger_head([ledger_entry])}, "retrieved_sha256": {A._CITATION["retrieved_sha256"]},
              "strategy_config_sha256": {M.digest(load_strategy_config())},
              "v1_metric_contracts_sha256": {v1.metric_evidence_contracts()["definition_sha256"]}}
    identifiers = {"active_stop_identity", "covered_key_ids", "daily_slot_id", "event_id", "scope_keys", "slot_id"}
    for tier in A.TIERS:
        names = [name for name in A.HISTORY_CHILDREN if (name == A.CHAIN_HISTORY) == (tier == A.TIER_CHAIN)]
        expected = {name: histories[name] for name in names}
        assert A._resolution_witness(tier, tiers[tier], expected) == replayed.record["tiers"][tier]["persisted_history"]
        nodes = [tiers[tier], *expected.values()]
        if tier == A.TIER_CHAIN:
            nodes.append([A.native_from_persisted(fields) for fields in expected[A.CHAIN_HISTORY]["captured"]["native_records"]])
        held = set()
        for node in nodes:
            _records_held(node, held)
        rerun = 0
        for node in nodes:
            for field, digest in _digests_named(node):
                if digest in held or field in identifiers or digest in owners.get(field, ()):
                    continue
                assert tier == A.TIER_EVALUABLE and field in ("shared_inputs_sha256", "track_inputs_sha256"), (tier, field, digest)
                rerun += 1
        assert rerun == (242 if tier == A.TIER_EVALUABLE else 0)
        # the review's five: each stop path's first slot names the flat genesis state, now held
        genesis = X.flat_genesis_state()[M.DIGEST_FIELD]
        first = tiers[tier]["metric_evidence"]["stop_slots"][0]["metrics"]
        assert {item["evidence"]["control_state_sha256"] for item in first.values()} == {genesis}
        assert all(record["genesis_state"][M.DIGEST_FIELD] == genesis for record in
                   ([expected[A.CHAIN_HISTORY]["chronologies"][role] for role in (CONTROL, CANDIDATE)] if tier == A.TIER_CHAIN
                    else [expected[A.EVALUABLE_HISTORIES[role]] for role in (CONTROL, CANDIDATE)]))
    chain = histories[A.CHAIN_HISTORY]
    days = {record[M.DIGEST_FIELD] for record in chain["derived"]["liquidation_days"]}
    assert {item["record"]["liquidation_percentile"]["current_day_sha256"] for item in chain["derived"]["inputs"]["shared"]} <= days
    assert len(days) == 3
    assert {record["census_sha256"] for record in chain["derived"]["liquidation_days"]} == {
        item["census"][M.DIGEST_FIELD] for item in chain["derived"]["liquidation_day_censuses"]}
    assert {record["roster_sha256"] for record in chain["derived"]["etf_decisions"]} == {chain["captured"]["roster"][M.DIGEST_FIELD]}
    # the census refuses a record its persisted records lack, a value not its owner's, and a field it cannot classify
    for change, match in (
        (lambda record: record["derived"].update(liquidation_days=[]), "current_day_sha256 .* does not resolve"),
        (lambda record: record["derived"].update(liquidation_day_censuses=[]), "census_sha256 .* does not resolve"),
        (lambda record: record["captured"].update(roster={**record["captured"]["roster"], M.DIGEST_FIELD: "0" * 64}),
         "roster_sha256 .* does not resolve"),
        (lambda record: [record["chronologies"][role].pop("genesis_state") for role in (CONTROL, CANDIDATE)],
         "control_state_sha256 .* does not resolve"),
        (lambda record: record["captured"]["receipts"][0].update(ledger_head_sha256="0" * 64), "ledger_head_sha256 .* bound owner's value"),
        (lambda record: record["derived"].update(note_sha256="a" * 64), "field note_sha256 holds a digest the reference table does not classify"),
    ):
        tampered = copy.deepcopy(chain)
        change(tampered)
        with pytest.raises(A.AcceptanceRefused, match=match):
            A._resolution_witness(A.TIER_CHAIN, tiers[A.TIER_CHAIN], {A.CHAIN_HISTORY: tampered})
    evaluable = {name: copy.deepcopy(histories[name]) for name in A.HISTORY_CHILDREN if name != A.CHAIN_HISTORY}
    evaluable[A.EVALUABLE_HISTORIES[CANDIDATE]]["genesis_state"][M.DIGEST_FIELD] = "0" * 64
    evaluable[A.EVALUABLE_HISTORIES[CONTROL]]["genesis_state"][M.DIGEST_FIELD] = "0" * 64
    with pytest.raises(A.AcceptanceRefused, match=f"the {A.TIER_EVALUABLE} control_state_sha256 .* does not resolve"):
        A._resolution_witness(A.TIER_EVALUABLE, tiers[A.TIER_EVALUABLE], evaluable)
    chain = copy.deepcopy(histories[A.CHAIN_HISTORY])
    chain["chronologies"][CONTROL]["pre_slot_states"].popitem()
    with pytest.raises(A.AcceptanceRefused, match="CONTROL_REFERENCE pre-slot state .* does not resolve"):
        A._resolution_witness(A.TIER_CHAIN, tiers[A.TIER_CHAIN], {A.CHAIN_HISTORY: chain})
    chain = copy.deepcopy(histories[A.CHAIN_HISTORY])
    named = tiers[A.TIER_CHAIN]["chain_evidence"]["stage4_records"][0]["selections"]["derivatives_open_interest"]["census_sha256"]
    chain["derived"]["censuses"] = [item for item in chain["derived"]["censuses"] if item["census"][M.DIGEST_FIELD] != named]
    with pytest.raises(A.AcceptanceRefused, match="stage-4 selection's census .* does not resolve"):
        A._resolution_witness(A.TIER_CHAIN, tiers[A.TIER_CHAIN], {A.CHAIN_HISTORY: chain})
    chain = copy.deepcopy(histories[A.CHAIN_HISTORY])
    chain["derived"]["inputs"]["shared"].pop()
    with pytest.raises(A.AcceptanceRefused, match="shared_inputs_sha256 .* does not resolve"):
        A._resolution_witness(A.TIER_CHAIN, tiers[A.TIER_CHAIN], {A.CHAIN_HISTORY: chain})
    evaluable = {name: copy.deepcopy(histories[name]) for name in A.HISTORY_CHILDREN if name != A.CHAIN_HISTORY}
    evaluable[A.SIZING_INPUTS]["opportunities"][0]["track_inputs"][CONTROL][M.DIGEST_FIELD] = "0" * 64
    with pytest.raises(A.AcceptanceRefused, match="sizing opportunity's CONTROL_REFERENCE track_inputs_sha256 .* does not resolve"):
        A._resolution_witness(A.TIER_EVALUABLE, tiers[A.TIER_EVALUABLE], evaluable)
    evaluable = {name: copy.deepcopy(histories[name]) for name in A.HISTORY_CHILDREN if name != A.CHAIN_HISTORY}
    evaluable[A.EVALUABLE_HISTORIES[CANDIDATE]]["entries"].pop()
    with pytest.raises(A.AcceptanceRefused, match="CANDIDATE_REFERENCE chronology head .* does not resolve"):
        A._resolution_witness(A.TIER_EVALUABLE, tiers[A.TIER_EVALUABLE], evaluable)
