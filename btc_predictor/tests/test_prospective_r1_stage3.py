"""POSTP1-001V2R1 stage 3: the reference interface, the daily composition and the track chronology.

Deterministic and offline. The reference tests capture provider hours through the
stage-1 contract; the composition and chronology tests run the Phase-1 owners on
a closed-form synthetic market (``r1_stage3_fixtures``). Owner results are
compared with the owner called directly on the same inputs.
"""

from __future__ import annotations

import dataclasses
import json
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest

from btc_predictor.data.ohlcv import build_canonical_market_bars
from btc_predictor.features import flow as flow_owner
from btc_predictor.features.setup import (
    BEARISH_DISTRIBUTION_SETUP,
    BULL_TREND_CONTINUATION_SETUP,
    CAPITULATION_REVERSAL_SETUP,
    BearishDistributionInput,
    CapitulationReversalInput,
    detect_bearish_distribution,
    detect_capitulation_reversal,
)
from btc_predictor.portfolio.state_machine import CLOSED, ENTER, EXIT, apply_position_event, start_position_lifecycle
from btc_predictor.research import prospective_integration_corpus as v1
from btc_predictor.research import prospective_r1_bars as B
from btc_predictor.research import prospective_r1_capture as C
from btc_predictor.research import prospective_r1_chronology as X
from btc_predictor.research import prospective_r1_composition as M
from btc_predictor.research import prospective_r1_liquidation as Q
from btc_predictor.research import prospective_r1_reference as R
from btc_predictor.tests import r1_stage3_fixtures as F
from btc_predictor.tests.test_prospective_r1_stage2 import PLAN, PROVIDERS, _attempt, _bar, _by_sha, _capture, _chain, _resolver

HOUR = timedelta(hours=1)
DAY = timedelta(days=1)
DELAY = v1.DECISION_DELAY
CONTROL = v1.CONTROL_REFERENCE_ROLE
CANDIDATE = v1.CANDIDATE_REFERENCE_ROLE
CONTROL_ID = R.synthetic_single_provider(CONTROL, "bitstamp")
CANDIDATE_ID = R.synthetic_single_provider(CANDIDATE, "coinbase")
IDENTITIES = (CONTROL_ID, CANDIDATE_ID)


# --------------------------------------------------------------------------- #
# A. The reference interface (RR4)
# --------------------------------------------------------------------------- #


def test_a_reference_identity_is_frozen_synthetic_and_hashed() -> None:
    assert CONTROL_ID.as_record()["synthetic"] is True
    assert CONTROL_ID.identity_sha256 == R.synthetic_single_provider(CONTROL, "bitstamp").identity_sha256
    assert CONTROL_ID.identity_sha256 != R.synthetic_single_provider(CONTROL, "coinbase").identity_sha256
    with pytest.raises(R.ReferenceRefused, match="role"):
        R.synthetic_single_provider("ROLE_X", "bitstamp")
    with pytest.raises(R.ReferenceRefused, match="synthetic"):
        R.ReferenceIdentity(CONTROL, "AUTHORIZED_MEDIAN_V1", json.dumps({"provider": "bitstamp"}))
    with pytest.raises(R.ReferenceRefused, match="exactly one provider"):
        R.ReferenceIdentity(CONTROL, R.BUILDER_SINGLE_PROVIDER, json.dumps({"provider": "bitstamp", "x": 1}, sort_keys=True))
    with pytest.raises(R.ReferenceRefused, match="canonical JSON"):
        R.ReferenceIdentity(CONTROL, R.BUILDER_SINGLE_PROVIDER, '{"provider":  "bitstamp"}')
    with pytest.raises(R.ReferenceRefused, match="one identity"):
        R._check_identities((CONTROL_ID, R.synthetic_single_provider(CONTROL, "coinbase")), PLAN)
    with pytest.raises(R.ReferenceRefused, match="outside the capture plan"):
        R._check_identities((R.synthetic_single_provider(CONTROL, "kraken"),), PLAN)
    contract = R.reference_contract()
    assert contract["synthetic_only"] is True and contract["reference_volume"] == "0"
    assert contract["reference_identity_requirements"] == list(v1.REFERENCE_IDENTITY_REQUIREMENTS)


DAY_START = datetime(2026, 4, 7, tzinfo=UTC)  # a Tuesday
ORIGIN = DAY_START + DAY + DELAY


def test_a_reference_hour_passes_its_provider_hour_and_availability_through() -> None:
    records, groups = _capture(DAY_START, 3)
    chain = _chain(groups, genesis=DAY_START + HOUR + DELAY, head=DAY_START + 3 * HOUR + DELAY)
    built = R.reference_hours(IDENTITIES, cutoff=DAY_START + 3 * HOUR + DELAY, first_hour=DAY_START, hour_count=3,
                              plan=PLAN, chain=chain, attempts=_by_sha(groups), resolver=_resolver(records))
    for identity in IDENTITIES:
        provider = identity.settings["provider"]
        for hour, record in built.by_role[identity.role].items():
            (source,) = [r for r in records if r["provider"] == provider and r["observation_time"] == hour]
            assert [record[f] for f in ("open", "high", "low", "close")] == [str(source[f]) for f in ("open", "high", "low", "close")]
            assert record["observed_available_at"] == C._iso(source["available_at"])
            assert record["source_native_sha256s"] == [source["record_sha256"]]
            assert record["identity_sha256"] == identity.identity_sha256
    assert built.by_role[CONTROL][DAY_START] != built.by_role[CANDIDATE][DAY_START]


def test_an_engine_bar_is_fixed_at_its_hours_origin_on_the_close_clock() -> None:
    late = DAY_START + 2 * HOUR + DELAY  # bitstamp's first hour arrives an hour after its own decision
    records, groups = _capture(DAY_START, 2, admit={("bitstamp", 0): late})
    chain = _chain(groups, genesis=DAY_START + HOUR + DELAY, head=late)
    kwargs = dict(plan=PLAN, chain=chain, attempts=_by_sha(groups), resolver=_resolver(records))
    first = R.engine_hour(IDENTITIES, hour=DAY_START, **kwargs)
    assert first.by_role[CONTROL][DAY_START] is None  # absent at its origin: no engine bar, ever
    assert first.by_role[CANDIDATE][DAY_START] is not None
    bar = R.engine_bar(first.by_role[CANDIDATE][DAY_START])
    assert bar.ingested_at == DAY_START + HOUR and bar.volume == 0 and bar.provider == CANDIDATE
    # a later census sees the late hour, but the engine bar is the origin's
    later = R.reference_hours(IDENTITIES, cutoff=late, first_hour=DAY_START, hour_count=1, **kwargs)
    assert later.by_role[CONTROL][DAY_START] is not None
    with pytest.raises(R.ReferenceRefused, match="its own hourly decision"):
        R.engine_bar(later.by_role[CONTROL][DAY_START])
    bars = X.chain_engine_bars(IDENTITIES, CONTROL, genesis_cutoff=DAY_START + HOUR + DELAY, last_decision=late, **kwargs)
    assert [b.timestamp for b in bars] == [DAY_START + HOUR]


def _session_chain(count: int = 24, admit=None, skip=None):
    records, groups = _capture(DAY_START, count, admit=admit)
    if skip:
        drop = {r["record_sha256"] for r in records if (r["provider"], r["observation_time"]) in skip}
        groups = {k: [a for a in v if a["native_record_sha256"] not in drop] for k, v in groups.items()}
        groups = {k: v for k, v in groups.items() if v}
    chain = _chain(groups, genesis=DAY_START + HOUR + DELAY, head=ORIGIN + 2 * HOUR)
    return records, groups, chain


def test_a_reference_session_is_derived_at_its_origin_from_its_reference_hours() -> None:
    late = ORIGIN - HOUR  # an hour admitted after its own decision but before the session's origin counts
    records, groups, chain = _session_chain(admit={("bitstamp", 5): late})
    derivation = R.derive_reference_sessions(IDENTITIES, timeframe="1d", session_start=DAY_START, plan=PLAN, chain=chain,
                                             attempts=_by_sha(groups), resolver=_resolver(records))
    assert derivation["origin_cutoff"] == C._iso(ORIGIN)
    for identity in IDENTITIES:
        provider = identity.settings["provider"]
        source = [B.ohlcv_bar_from_record(r) for r in records if r["provider"] == provider]
        (direct,) = build_canonical_market_bars(source, data_available_at=ORIGIN, timeframes=("1d",))
        bar = derivation["roles"][identity.role]["bar"]
        assert [bar[f] for f in ("open", "high", "low", "close")] == [str(getattr(direct, f)) for f in ("open", "high", "low", "close")]
        assert bar["volume"] == "0" and bar["ingested_at"] == C._iso(ORIGIN)
        assert len(derivation["roles"][identity.role]["constituent_reference_hour_sha256s"]) == 24
    kwargs = dict(plan=PLAN, chain=chain, attempts=_by_sha(groups), resolver=_resolver(records))
    assert R.verify_reference_session_derivation(derivation, IDENTITIES, **kwargs) == derivation
    tampered = C._sealed({**{k: v for k, v in derivation.items() if k != "record_sha256"}, "scope_reason": "x"})
    with pytest.raises(R.ReferenceRefused, match="reproduce"):
        R.verify_reference_session_derivation(tampered, IDENTITIES, **kwargs)
    with pytest.raises(R.ReferenceRefused, match="reproduce"):
        R.verify_reference_session_derivation(derivation, (CONTROL_ID,), **kwargs)


def test_a_reference_session_missing_an_hour_at_its_origin_has_no_bar() -> None:
    records, groups, chain = _session_chain(skip={("bitstamp", DAY_START + 7 * HOUR)})
    derivation = R.derive_reference_sessions(IDENTITIES, timeframe="1d", session_start=DAY_START, plan=PLAN, chain=chain,
                                             attempts=_by_sha(groups), resolver=_resolver(records))
    assert derivation["roles"][CONTROL]["bar"] is None
    assert derivation["roles"][CANDIDATE]["bar"] is not None


def test_fixed_reference_sessions_are_minted_complete_and_read_at_admitted_decisions() -> None:
    records, groups, chain = _session_chain()
    kwargs = dict(plan=PLAN, chain=chain, attempts=_by_sha(groups), resolver=_resolver(records))
    derivation = R.derive_reference_sessions(IDENTITIES, timeframe="1d", session_start=DAY_START, **kwargs)
    fixed = R.fix_reference_sessions([derivation], IDENTITIES, timeframe="1d", **kwargs)
    with pytest.raises(R.ReferenceRefused, match="come only from"):
        R.FixedReferenceSessions("1d", fixed.identity_sha256s, fixed._records_json)
    with pytest.raises(R.ReferenceRefused, match="come only from"):
        dataclasses.replace(fixed)
    with pytest.raises(R.ReferenceRefused, match="derived twice"):
        R.fix_reference_sessions([derivation, derivation], IDENTITIES, timeframe="1d", **kwargs)
    assert R.read_fixed_reference_sessions(fixed, decision_time=ORIGIN - HOUR, chain=chain) == ()
    (visible,) = R.read_fixed_reference_sessions(fixed, decision_time=ORIGIN, chain=chain)
    (bar,) = R.session_bars([visible], CANDIDATE)
    assert bar.timeframe == "1d" and bar.ingested_at == ORIGIN
    empty = R.fix_reference_sessions([], IDENTITIES, timeframe="1d", **kwargs)
    with pytest.raises(R.ReferenceRefused, match="omit"):
        R.read_fixed_reference_sessions(empty, decision_time=ORIGIN, chain=chain)
    with pytest.raises(C.CaptureRefused):
        R.read_fixed_reference_sessions(fixed, decision_time=ORIGIN + 5 * HOUR, chain=chain)


# --------------------------------------------------------------------------- #
# B. The uniform rules and the adopted constants (Q35)
# --------------------------------------------------------------------------- #


def test_the_adopted_constants_equal_epic_ys_completion_spec() -> None:
    from btc_predictor.research_backtest import completion_spec as spec  # the reference text, never an R1 import

    assert M.UNIFORM_ZSCORE_WINDOW_OBSERVATIONS == spec.UNIFORM_ZSCORE_WINDOW_OBSERVATIONS
    assert M.UNIFORM_ZSCORE_MIN_OBSERVATIONS == spec.UNIFORM_ZSCORE_MIN_OBSERVATIONS
    assert M.UNIFORM_PERCENTILE_WINDOW_DAYS == spec.UNIFORM_PERCENTILE_WINDOW_DAYS
    assert M.UNIFORM_PERCENTILE_MIN_OBSERVATIONS == spec.UNIFORM_PERCENTILE_MIN_OBSERVATIONS
    assert M.RETURN_HORIZON_DAILY_BARS == spec.RETURN_HORIZON_DAILY_BARS
    assert M.FEATURE_NAMES == tuple(v1.INITIAL_FEATURE_NAMES) and len(M.FEATURE_NAMES) == 33


def test_uniform_zscore_takes_twenty_defined_prior_values_and_refuses_a_constant_history() -> None:
    history = [Decimal(i % 7) for i in range(25)]
    value, cause = M.uniform_zscore([*history[:10], None, *history[10:], Decimal("9")], input_id="X")
    assert cause is None
    from btc_predictor.features.rolling import rolling_zscore

    window = history[-20:]
    assert value == rolling_zscore((*window, Decimal("9")), window=20, min_periods=20, sample=False)[-1]
    assert M.uniform_zscore([*history[:19], Decimal("1")], input_id="X") == (None, "X_INSUFFICIENT_HISTORY")
    assert M.uniform_zscore([Decimal("2")] * 20 + [Decimal("2")], input_id="X") == (None, "X_ZERO_VARIANCE")
    assert M.uniform_zscore([*history, None], input_id="X") == (None, "X_INPUT_MISSING")


def test_uniform_percentile_selects_by_time_first() -> None:
    start = datetime(2024, 1, 1, tzinfo=UTC)
    observations = [(start + i * DAY, Decimal(i)) for i in range(800)]
    value, cause = M.uniform_percentile(observations, input_id="P")
    assert cause is None and value == Decimal("100")
    sparse = [(start + i * DAY, Decimal(i) if i % 3 else None) for i in range(500)]
    assert M.uniform_percentile(sparse, input_id="P") == (None, "P_INSUFFICIENT_HISTORY")


# --------------------------------------------------------------------------- #
# C. SETUP_DETECTOR_EVALUABLE_V1 (R6-2, Q20, Q25, Q41) and the capitulation episode
# --------------------------------------------------------------------------- #


def _bearish(**changes):
    values = dict(regime_score=Decimal(40), trend_score=Decimal(40), flow_score=Decimal(40), positioning_score=Decimal(40),
                  structure_score=Decimal(40), entry_conviction_score=Decimal(70), risk_reward=Decimal("2.5"),
                  distribution_flagged=None, short_trigger_confirmed=None, stress_flagged=False)
    values.update(changes)
    return detect_bearish_distribution(BearishDistributionInput(**values), requirements=F.CONFIG.setup_requirements.bearish_distribution)


def _capitulation(**changes):
    values = dict(capitulation_flagged=False, capitulation_detected_at=None, confirmation_triggered=False, confirmation_at=None,
                  structure_score=Decimal(70), entry_conviction_score=Decimal(85), risk_reward=Decimal("3"))
    values.update(changes)
    return detect_capitulation_reversal(CapitulationReversalInput(**values), requirements=F.CONFIG.setup_requirements.capitulation_reversal)


def test_the_evaluability_rule_admits_only_the_named_inapplicable_inputs() -> None:
    inert = _bearish()
    assert not inert.complete and M.detector_evaluable(inert) and M.detector_state(inert) == M.NOT_DETECTED
    assert not M.detector_evaluable(_bearish(structure_score=None))  # a real missing input still excludes
    assert not M.detector_evaluable(_bearish(risk_reward=None))
    assert M.detector_evaluable(_bearish(risk_reward=None), ratio_resolved=True)  # Q41
    resolved = _capitulation()
    assert not resolved.complete and M.detector_evaluable(resolved)  # Q25: no capitulation, no confirmation
    assert not M.detector_evaluable(_capitulation(capitulation_flagged=None))  # an unknown flag excludes
    assert not M.detector_evaluable(_capitulation(capitulation_flagged=True))  # a start is then required
    assert not M.detector_evaluable(_capitulation(risk_reward=None))
    assert M.detector_evaluable(_capitulation(risk_reward=None), ratio_resolved=True)


def test_q41_a_ratio_is_resolved_only_by_geometry_never_by_missing_data() -> None:
    class Result:
        def __init__(self, complete, reason_codes=(), reward_risk=None):
            self.complete, self.reason_codes, self.reward_risk = complete, reason_codes, reward_risk

    def item(reward, stop_complete=True, codes=()):
        return {"reward_risk": reward, "stop": Result(stop_complete, codes), "invalidation": Result(True, codes), "buffer": Result(True)}

    assert M.ratio_resolved_without_value(item(Result(True, ("REWARD_RISK_NO_REWARD_REFERENCE",))))
    assert not M.ratio_resolved_without_value(item(Result(True, ("REWARD_RISK_PASS",), Decimal(3))))
    assert M.ratio_resolved_without_value(item(Result(False), False, ("STRUCTURAL_INVALIDATION_NO_CANDIDATE",)))
    assert not M.ratio_resolved_without_value(item(Result(False), False, ("STRUCTURAL_INVALIDATION_INPUT_MISSING",)))


T0 = datetime(2025, 5, 4, 0, 5, tzinfo=UTC)


def _days(**flags):
    return {T0 - int(k[1:]) * DAY: v for k, v in flags.items()}


def test_the_capitulation_episode_covers_fifteen_cutoffs_and_walks_its_run() -> None:
    known = {T0 - k * DAY: False for k in range(1, 30)}
    assert M.capitulation_episode(known, T0, False, lag_days=14) == (False, None)
    only = {**known, T0 - 14 * DAY: True}
    assert M.capitulation_episode(only, T0, False, lag_days=14) == (True, T0 - 14 * DAY)
    stale = {**known, T0 - 15 * DAY: True}
    assert M.capitulation_episode(stale, T0, False, lag_days=14) == (False, None)
    run = {**known, T0 - 15 * DAY: True, T0 - 14 * DAY: True}
    assert M.capitulation_episode(run, T0, False, lag_days=14) == (True, T0 - 15 * DAY)
    unknown_start = {**known, T0 - 13 * DAY: True, T0 - 14 * DAY: None}
    assert M.capitulation_episode(unknown_start, T0, False, lag_days=14) == (True, None)
    gap = {k: v for k, v in known.items() if k != T0 - 3 * DAY}
    assert M.capitulation_episode(gap, T0, False, lag_days=14) == (None, None)
    assert M.capitulation_episode(known, T0, None, lag_days=14) == (None, None)


# --------------------------------------------------------------------------- #
# D. The daily composition on the synthetic market
# --------------------------------------------------------------------------- #


@pytest.fixture(scope="module")
def market() -> F.Market:
    return F.Market(flow_phase=4.0)


def _flat() -> object:
    return start_position_lifecycle(symbol=R.REFERENCE_SYMBOL, config_metadata=F.CONFIG.run_metadata())


def _warm_state(lifecycle=None, **changes) -> M.PreSlotState:
    known = {T0 - k * DAY: False for k in range(1, 20)}
    values = dict(nav=Decimal("1000000"), lifecycle=lifecycle or _flat(), capitulation_flags=known,
                  funding_health={T0 - k * DAY: Decimal(60) for k in range(1, 10)},
                  oi_health={T0 - k * DAY: Decimal(60) for k in range(1, 10)})
    values.update(changes)
    return M.PreSlotState(**values)


@pytest.fixture(scope="module")
def entry_decision(market) -> M.DailyDecision:
    return M.compose_daily_decision(market.track(CONTROL, T0), market.shared(T0), _warm_state(), config=F.CONFIG)


def test_the_composition_produces_every_feature_and_component(market, entry_decision) -> None:
    record = entry_decision.record
    assert set(record["features"]) == set(M.FEATURE_NAMES)
    assert all(record["components"][name] is not None for name in M.COMPONENT_NAMES)
    shared = market.shared(T0)
    cvd = flow_owner.spot_perp_cvd_spread(shared.cvd_observations, as_of=T0)
    assert cvd.complete and record["features"]["CVD_SPREAD"] == M._jsonable(cvd.cvd_spread)
    participation = flow_owner.spot_perp_participation_from_rows(shared.spot_bars, shared.perp_volumes, as_of=T0)
    assert record["features"]["SPOT_DOMINANCE"] == M._jsonable(participation.spot_dominance)
    assert record["owner_results"]["flow_score"]["complete"]
    assert "FLOW_SCORE_P1_INPUT_MISSING" in record["owner_results"]["flow_score"]["reason_codes"]  # Q37: core ETF flow
    assert record["regime"]["model"] == "CORE_REGIME_MODEL" or record["regime"]["model"]
    assert record["price"] == M._jsonable(market.decision_bar(CONTROL, T0).close)
    assert record["track_inputs_sha256"] == market.track(CONTROL, T0).sha256


def test_the_composition_permits_an_entry_at_the_decision_price(entry_decision) -> None:
    record = entry_decision.record
    assert record["selection"]["selected"] == BULL_TREND_CONTINUATION_SETUP
    assert record["permission"]["state"] == M.PERMITTED
    assert all(item["evaluable"] for item in record["setups"].values())
    assert record["envelope"] == {"complete": True, "elements": [{"action": "ENTER", "lifecycle_event": ENTER,
        "owner": "TRADE_ELIGIBILITY_COMPOSITE_OWNER_V1", "reason_codes": [BULL_TREND_CONTINUATION_SETUP], "state": "EMITTED"}],
        "reason_codes": []}
    intent = entry_decision.intent
    assert intent.action == "ARM_ENTRY" and intent.entry_zone_lower == intent.entry_zone_upper == Decimal(record["price"])
    assert intent.initial_stop.stop_price == Decimal(record["geometry"]["per_setup"][BULL_TREND_CONTINUATION_SETUP]["stop"]["stop_price"])
    assert entry_decision.armed.position_size.complete and record["sizing"]["exposure"]["within_maximum"]


def test_reward_tier_three_is_empty_and_tier_two_is_major_swing_highs(entry_decision) -> None:
    reward = entry_decision.record["geometry"]["per_setup"][BULL_TREND_CONTINUATION_SETUP]["reward_risk"]
    types = {item["reference_type"] for item in reward["considered_references"]}
    assert "PRIOR_RANGE_HIGH" not in types and "CONSERVATIVE_MEASURED_MOVE" not in types  # Q21, Q16
    tiers = [item for item in reward["considered_references"] if item["reference_type"] == "PRIOR_LOCAL_SWING_HIGH"]
    assert tiers and {item["timeframe"] for item in tiers} <= {"1w", "1mo"}


def test_the_bearish_setup_is_compared_but_never_selects(entry_decision) -> None:
    item = entry_decision.record["setups"][BEARISH_DISTRIBUTION_SETUP]
    assert item["state"] == M.NOT_DETECTED and item["evaluable"]
    assert {"distribution_flagged", "short_trigger_confirmed"} <= set(item["missing_inputs"])
    assert BEARISH_DISTRIBUTION_SETUP not in entry_decision.record["selection"]["detected"]


def test_an_open_position_is_not_permitted_and_a_closed_one_is_pre_position(market, entry_decision) -> None:
    lifecycle = start_position_lifecycle(symbol=R.REFERENCE_SYMBOL, direction="long", state="PENDING_ENTRY", config_metadata=F.CONFIG.run_metadata())
    source = entry_decision.intent.source_id
    entered = apply_position_event(lifecycle, event=ENTER, event_time=T0 - 3 * DAY, quantity=Decimal("1"), price=Decimal("50000"),
                                   stop_price=Decimal("45000"), reason_codes=("TEST",), source_feature_id="test", source_record_id=source)
    armed = {source: entry_decision.armed}
    held = M.compose_daily_decision(market.track(CONTROL, T0), market.shared(T0), _warm_state(entered, armed=armed), config=F.CONFIG)
    assert held.record["permission"]["state"] == M.NOT_PERMITTED
    assert held.record["permission"]["blocking_owner"] == "lifecycle_state"
    assert held.record["management"] is not None
    assert held.intent is None or held.intent.action != "ARM_ENTRY"
    closed = apply_position_event(entered, event=EXIT, event_time=T0 - 2 * DAY, quantity=Decimal("1"), price=Decimal("51000"),
                                  reason_codes=("TEST",), source_feature_id="test", source_record_id="exit-1")
    assert closed.state == CLOSED
    again = M.compose_daily_decision(market.track(CONTROL, T0), market.shared(T0), _warm_state(closed, armed=armed), config=F.CONFIG)
    assert again.record["permission"]["state"] == M.PERMITTED  # Q39
    assert again.intent.action == "ARM_ENTRY"


def test_an_unavailable_other_reference_leaves_permission_unresolved(market) -> None:
    shared = market.shared(T0, available={CONTROL: True, CANDIDATE: False})
    decision = M.compose_daily_decision(market.track(CONTROL, T0), shared, _warm_state(), config=F.CONFIG)
    assert decision.record["permission"]["state"] == M.NOT_COMPARABLE
    assert "reference_availability" in decision.record["permission"]["unresolved"]
    assert decision.record["envelope"]["complete"] is False and decision.intent is None


def test_a_data_quality_failure_blocks_the_entry(market) -> None:
    track = market.track(CONTROL, T0)
    missing = M.TrackInputs(**{**{f.name: getattr(track, f.name) for f in dataclasses.fields(track)},
                               "quality_hours": track.quality_hours[:10] + track.quality_hours[11:]})
    decision = M.compose_daily_decision(missing, market.shared(T0), _warm_state(), config=F.CONFIG)
    record = decision.record
    assert record["data_quality"]["data_quality_fail"] is True
    assert record["permission"]["state"] == M.NOT_PERMITTED
    assert {"hard_veto", "data_quality"} <= set(record["permission"]["failing"])
    assert record["envelope"]["elements"][0]["action"] == "NO_TRADE" and decision.intent is None


def test_watch_needs_a_ready_setup_in_the_watch_band(market) -> None:
    day = datetime(2025, 5, 4, 0, 5, tzinfo=UTC)
    watch_market = F.Market(flow_phase=0.0)
    decision = M.compose_daily_decision(watch_market.track(CONTROL, day), watch_market.shared(day), _warm_state(), config=F.CONFIG)
    record = decision.record
    assert record["entry_action"]["bucket"] == "WATCH" and record["selection"]["selected"] == BULL_TREND_CONTINUATION_SETUP
    assert record["permission"]["state"] == M.NOT_PERMITTED and record["permission"]["failing"] == ["entry_conviction"]
    assert [item["action"] for item in record["envelope"]["elements"]] == ["WATCH"] and decision.intent is None


def test_no_long_stop_for_a_geometry_cause_is_a_resolved_no_trade(market, monkeypatch) -> None:
    """RBT-004 ruling 4: with no support zone the invalidation owner itself refuses, a geometry cause."""

    real = M.select_structural_invalidation

    def no_zones(clusters, **kwargs):
        if kwargs["setup"] == BEARISH_DISTRIBUTION_SETUP:
            return real(clusters, **kwargs)
        resistance = tuple(cluster for cluster in clusters.clusters if cluster.zone_type != "support")
        assert resistance, "the synthetic market has resistance above the decision price"
        return real(dataclasses.replace(clusters, clusters=resistance), **kwargs)

    monkeypatch.setattr(M, "select_structural_invalidation", no_zones)
    decision = M.compose_daily_decision(market.track(CONTROL, T0), market.shared(T0), _warm_state(), config=F.CONFIG)
    record = decision.record
    assert record["geometry"]["no_stop_cause"] == "GEOMETRY" and record["components"]["structure"] is None
    assert record["permission"]["state"] == M.NOT_COMPARABLE
    assert record["envelope"]["complete"] is True and decision.intent is None
    (element,) = record["envelope"]["elements"]
    assert (element["action"], element["reason_codes"]) == ("NO_TRADE", [M.REASON_NO_VALID_STRUCTURAL_STOP])
    assert all(item["ratio_resolved_without_value"] for item in record["setups"].values())  # Q41: geometry, not data


def test_no_long_stop_for_a_data_cause_stays_unresolved(market, monkeypatch) -> None:
    track = market.track(CONTROL, T0)
    fields = {f.name: getattr(track, f.name) for f in dataclasses.fields(track)}
    monkeypatch.setattr(M, "atr_from_daily_bars", lambda bars, window: None)  # ATR unavailable: a data cause
    decision = M.compose_daily_decision(M.TrackInputs(**fields), market.shared(T0), _warm_state(), config=F.CONFIG)
    record = decision.record
    assert record["geometry"]["no_stop_cause"] == "DATA"
    assert record["envelope"]["complete"] is False and decision.intent is None
    for setup in M.LONG_SETUPS:
        assert not record["setups"][setup]["ratio_resolved_without_value"]  # Q41 never resolves a data cause
        assert not record["setups"][setup]["evaluable"]


def test_the_inputs_are_validated_at_the_boundary(market) -> None:
    track = market.track(CONTROL, T0)
    fields = {f.name: getattr(track, f.name) for f in dataclasses.fields(track)}
    with pytest.raises(M.CompositionRefused, match="daily decision"):
        M.TrackInputs(**{**fields, "decision_time": T0 + HOUR})
    with pytest.raises(M.CompositionRefused, match="close clock"):
        M.TrackInputs(**{**fields, "decision_bar": dataclasses.replace(track.decision_bar, ingested_at=T0)})
    with pytest.raises(M.CompositionRefused, match="not visible"):
        M.TrackInputs(**{**fields, "daily": (*track.daily, dataclasses.replace(track.daily[-1], timestamp=track.daily[-1].timestamp + DAY))})
    with pytest.raises(M.CompositionRefused, match="both roles"):
        market.shared(T0, reference_available=((CONTROL, True),))
    with pytest.raises(M.CompositionRefused, match="names no decision"):
        M.compose_daily_decision(track, market.shared(T0, liquidation_percentile={**market.liquidation(T0), "decision_time": "x"}),
                                 _warm_state(), config=F.CONFIG)
    with pytest.raises(M.CompositionRefused, match="another decision"):
        M.compose_daily_decision(track, market.shared(T0, liquidation_percentile=market.liquidation(T0 - DAY)),
                                 _warm_state(), config=F.CONFIG)


def test_the_composition_is_deterministic(market, entry_decision) -> None:
    again = M.compose_daily_decision(market.track(CONTROL, T0), market.shared(T0), _warm_state(), config=F.CONFIG)
    assert again.record == entry_decision.record
    cached = M.compose_daily_decision(market.track(CONTROL, T0), market.shared(T0), _warm_state(), config=F.CONFIG, rv20_cache={})
    assert cached.record == entry_decision.record


# --------------------------------------------------------------------------- #
# E. The deferred ADD (Q14, R4-3)
# --------------------------------------------------------------------------- #


def _open_lifecycle(entry_time: datetime, stop: str = "45000"):
    lifecycle = start_position_lifecycle(symbol=R.REFERENCE_SYMBOL, direction="long", state="PENDING_ENTRY", config_metadata=F.CONFIG.run_metadata())
    return apply_position_event(lifecycle, event=ENTER, event_time=entry_time, quantity=Decimal("1"), price=Decimal("50000"),
                                stop_price=Decimal(stop), reason_codes=("TEST",), source_feature_id="test", source_record_id="entry-1")


def _pending(entry_decision, lifecycle, decided: datetime, stop: str = "47000") -> M.PendingAdd:
    from btc_predictor.backtest.engine import BacktestIntent

    class Requirements:  # stands in for the BTC-154 result the composition evaluated at t
        def as_record(self) -> dict:
            return {"blocked": False, "feature_id": "ADD_REQUIREMENTS"}

    intent = BacktestIntent(action="ADD", direction="long", requirements=Requirements(), source_id="add-1")
    return M.PendingAdd(decision_time=decided, intent=intent, trail_eligible_bar=decided - DELAY + HOUR, stop_price=Decimal(stop),
                        opened_at=lifecycle.opened_at, quantity=lifecycle.quantity, armed=entry_decision.armed)


def _hour_bar(stamp: datetime, close: str = "52000"):
    from btc_predictor.data.ohlcv import OhlcvBar

    price = Decimal(close)
    return OhlcvBar(timestamp=stamp, exchange=R.REFERENCE_EXCHANGE, symbol=R.REFERENCE_SYMBOL, timeframe="1h", open=price,
                    high=price + 10, low=price - 10, close=price, volume=Decimal(0), provider=CONTROL, ingested_at=stamp + HOUR)


def test_the_deferred_add_waits_for_its_trail_and_drops_with_its_reason(entry_decision) -> None:
    decided = datetime(2025, 5, 5, 0, 5, tzinfo=UTC)
    lifecycle = _open_lifecycle(decided - 2 * DAY)
    pending = _pending(entry_decision, lifecycle, decided)
    waiting = M.resolve_pending_add(pending, bar=_hour_bar(decided - DELAY), as_of=decided + HOUR, lifecycle=lifecycle,
                                    nav=Decimal("1000000"), config=F.CONFIG)
    assert waiting == (None, None, True)
    record, intent, still = M.resolve_pending_add(pending, bar=_hour_bar(decided - DELAY + HOUR), as_of=decided + 2 * HOUR,
                                                  lifecycle=lifecycle, nav=Decimal("1000000"), config=F.CONFIG)
    assert intent is None and not still and record["reasons"] == [M.DROP_TRAIL_NOT_APPLIED]
    record, _, _ = M.resolve_pending_add(pending, bar=_hour_bar(decided - DELAY + HOUR), as_of=decided + DAY, lifecycle=lifecycle,
                                         nav=Decimal("1000000"), config=F.CONFIG)
    assert record["reasons"] == [M.DROP_SUPERSEDED_BY_DECISION]
    moved = apply_position_event(lifecycle, event="STOP_MOVE", event_time=decided + HOUR, stop_price=Decimal("47000"),
                                 reason_codes=("TEST",), source_feature_id="test", source_record_id="trail-1")
    record, intent, _ = M.resolve_pending_add(pending, bar=_hour_bar(decided - DELAY + HOUR), as_of=decided + 2 * HOUR,
                                              lifecycle=moved, nav=Decimal("1000000"), config=F.CONFIG)
    assert intent is None and record["reasons"] == [M.DROP_RISK_EXCEEDED_AT_CALLBACK]  # recomputed at the callback's close
    tight = _pending(entry_decision, lifecycle, decided, stop="50500")
    moved = apply_position_event(lifecycle, event="STOP_MOVE", event_time=decided + HOUR, stop_price=Decimal("50500"),
                                 reason_codes=("TEST",), source_feature_id="test", source_record_id="trail-1")
    record, intent, _ = M.resolve_pending_add(tight, bar=_hour_bar(decided - DELAY + HOUR), as_of=decided + 2 * HOUR,
                                              lifecycle=moved, nav=Decimal("1000000"), config=F.CONFIG)
    assert record["outcome"] == M.FOLLOWUP_ADD_EMITTED and intent is tight.intent
    assert record["recheck"]["stop_price"] == "50500" and record["recheck"]["within_maximum"] is True
    pending = tight
    trimmed = apply_position_event(moved, event="TRIM", event_time=decided + 90 * timedelta(minutes=1), quantity=Decimal("0.5"),
                                   price=Decimal("52000"), reason_codes=("TEST",), source_feature_id="test", source_record_id="trim-1")
    record, intent, _ = M.resolve_pending_add(pending, bar=_hour_bar(decided - DELAY + HOUR), as_of=decided + 2 * HOUR,
                                              lifecycle=trimmed, nav=Decimal("1000000"), config=F.CONFIG)
    assert intent is None and record["reasons"] == [M.DROP_POSITION_CHANGED]


# --------------------------------------------------------------------------- #
# F. The track chronology (R2-4, RR5, R3-3, Q42)
# --------------------------------------------------------------------------- #

GENESIS = datetime(2025, 4, 19, 0, 5, tzinfo=UTC)
LAST = datetime(2025, 5, 20, 0, 5, tzinfo=UTC)


def _engine_bars(market, role, genesis=GENESIS, last=LAST):
    return tuple(b for b in market.engine_bars[role] if genesis - DELAY - HOUR <= b.timestamp <= last - DELAY - HOUR)


def _run(market, role=CONTROL, genesis=GENESIS, last=LAST, source=None):
    return X.run_track_chronology(role=role, engine_bars=_engine_bars(market, role, genesis, last), genesis_cutoff=genesis,
                                  last_decision=last, inputs=source or F.MarketSource(market), config=F.CONFIG)


@pytest.fixture(scope="module")
def chronology(market) -> X.TrackChronology:
    return _run(market)


def _entry(chronology, instant: datetime) -> dict:
    return next(e for e in chronology.entries if e["decision_time"] == M._jsonable(instant))


def test_every_scheduled_slot_has_one_chained_entry(chronology) -> None:
    entries = chronology.entries
    slots = X.slot_census(GENESIS, LAST)
    assert [e["slot_id"] for e in entries] == [s["slot_id"] for s in slots]
    assert entries[0]["previous_entry_sha256"] is None
    for previous, entry in zip(entries, entries[1:]):
        assert entry["previous_entry_sha256"] == previous["record_sha256"]
    assert chronology.head_sha256 == entries[-1]["record_sha256"]
    daily = [e for e in entries if e["daily"] is not None]
    assert len(daily) == (LAST - GENESIS).days + 1 and all(e["decision"] is not None for e in daily)
    with pytest.raises(X.ChronologyRefused, match="only from"):
        X.TrackChronology(chronology.track, chronology.role, GENESIS, LAST, chronology._entries_json)


def test_an_entry_executes_on_the_first_full_bar_after_its_decision(chronology) -> None:
    decided = _entry(chronology, T0)
    assert decided["decided_intent"]["action"] == "ARM_ENTRY" and decided["handoff"] is None
    handed = _entry(chronology, T0 + HOUR)  # the next callback hands it to the engine (Q42)
    assert handed["handoff"]["outcome"] == X.HANDOFF_HANDED and handed["handoff"]["decided_at"] == M._jsonable(T0)
    assert [(e["event_type"], e["status"]) for e in handed["events"]] == [("INTENT", "QUEUED")]
    filled = _entry(chronology, T0 + 2 * HOUR)  # the 01:00 bar, the first full bar after 00:05
    (fill,) = [e for e in filled["events"] if e["event_type"] == "ENTRY_EXECUTION"]
    assert fill["status"] == "EXECUTED" and filled["observation_time"] == M._jsonable(T0 - DELAY + HOUR)
    assert filled["state"]["open_quantity"] != "0"


def test_the_stop_in_force_is_the_state_before_each_bar(chronology) -> None:
    fill_bar = T0 - DELAY + HOUR  # 01:00
    before = X.stop_in_force(chronology, fill_bar)
    assert before["stop_price"] is None and before["installer"] is None
    after = X.stop_in_force(chronology, fill_bar + HOUR)  # effective exactly at the next bar's open
    assert after["stop_price"] is not None and after["installer"]["event"] == ENTER
    assert X.stop_in_force(chronology, GENESIS - DELAY - HOUR)["stop_price"] is None
    exits = [e for e in chronology.entries if any(ev["event_type"] == "STOP_EXECUTION" and ev["status"] == "EXECUTED" for ev in e["events"])]
    assert exits, "the synthetic position is stopped out inside the window"
    exit_bar = datetime.fromisoformat(exits[0]["observation_time"])
    assert X.stop_in_force(chronology, exit_bar)["stop_price"] is not None
    assert X.stop_in_force(chronology, exit_bar + HOUR)["installer"] is None  # after an EXIT there is none
    with pytest.raises(X.ChronologyRefused, match="beyond"):
        X.stop_in_force(chronology, LAST - DELAY + 2 * DAY)


def test_management_runs_one_intent_per_decision_in_lifecycle_order(chronology) -> None:
    managed = [e["decision"] for e in chronology.entries if e["decision"] is not None and e["decision"]["management"] is not None]
    assert managed
    for record in managed:
        assert record["permission"]["state"] == M.NOT_PERMITTED
        actions = [item["action"] for item in record["envelope"]["elements"]]
        emitted = [item for item in record["envelope"]["elements"] if item["state"] == M.ELEMENT_EMITTED]
        assert len(emitted) <= 1
        order = ["EXIT", "TRIM", "STOP_MOVE", "ADD", "HOLD"]
        assert actions == sorted(actions, key=order.index)
    trims = [e for e in chronology.entries if any(ev["event_type"] == "TRIM_EXECUTION" for ev in e["events"])]
    assert trims


def test_replay_recomputes_and_refuses_any_altered_presentation(market) -> None:
    last = T0 + 2 * DAY
    kwargs = dict(role=CONTROL, engine_bars=_engine_bars(market, CONTROL, GENESIS, last), genesis_cutoff=GENESIS, last_decision=last,
                  config=F.CONFIG)
    entries = list(_run(market, last=last).entries)
    assert X.verify_track_chronology(entries, inputs=F.MarketSource(market), **kwargs).entries == tuple(entries)
    index = next(i for i, e in enumerate(entries) if e["decision_time"] == M._jsonable(T0))
    forged = M.sealed({**{k: v for k, v in entries[index].items() if k != "record_sha256"},
                       "decision": {**entries[index]["decision"], "price": "1"}})
    # a consistent, rehashed alternate chain refuses against the recomputation
    altered = entries[:index] + [forged]
    previous = forged["record_sha256"]
    for entry in entries[index + 1:]:
        entry = M.sealed({**{k: v for k, v in entry.items() if k != "record_sha256"}, "previous_entry_sha256": previous})
        previous = entry["record_sha256"]
        altered.append(entry)
    with pytest.raises(X.ChronologyRefused, match=f"slot {index} "):
        X.verify_track_chronology(altered, inputs=F.MarketSource(market), **kwargs)
    with pytest.raises(X.ChronologyRefused, match="every scheduled slot"):
        X.verify_track_chronology(entries[:-1], inputs=F.MarketSource(market), **kwargs)


def test_the_engine_bars_are_the_tracks_on_the_close_clock(market) -> None:
    bars = _engine_bars(market, CONTROL, GENESIS, GENESIS + DAY)
    receipt = tuple(dataclasses.replace(b, ingested_at=b.ingested_at + DELAY) for b in bars)
    with pytest.raises(X.ChronologyRefused, match="close clock"):
        X.run_track_chronology(role=CONTROL, engine_bars=receipt, genesis_cutoff=GENESIS, last_decision=GENESIS + DAY,
                               inputs=F.MarketSource(market), config=F.CONFIG)
    with pytest.raises(X.ChronologyRefused, match="reference's"):
        X.run_track_chronology(role=CANDIDATE, engine_bars=bars, genesis_cutoff=GENESIS, last_decision=GENESIS + DAY,
                               inputs=F.MarketSource(market), config=F.CONFIG)
    with pytest.raises(X.ChronologyRefused, match="scheduled hourly decision"):
        X.slot_census(GENESIS + timedelta(minutes=1), LAST)


def test_a_missing_next_hour_expires_the_intent_and_a_missing_decision_bar_is_recorded() -> None:
    gapped = F.Market(flow_phase=4.0, missing={CONTROL: frozenset({T0 - DELAY, T0 - DELAY + 23 * HOUR})})
    last = T0 + 2 * DAY
    chronology = _run(gapped, genesis=GENESIS, last=last)
    after = next(e for e in chronology.entries if e["handoff"] is not None)
    assert after["handoff"]["outcome"] == X.HANDOFF_EXPIRED and after["handoff"]["reasons"] == [X.HANDOFF_NEXT_HOUR_MISSING]
    assert not any(ev["event_type"] == "ENTRY_EXECUTION" for e in chronology.entries for ev in e["events"])
    absent = _entry(chronology, T0 + DAY)
    assert absent["bar"] == X.SLOT_BAR_ABSENT and absent["daily"]["outcome"] == X.DAILY_REFERENCE_BAR_MISSING
    assert absent["decision"] is None


def test_the_two_tracks_share_exogenous_inputs_and_differ_by_reference(market) -> None:
    source = F.MarketSource(market)
    control_track, control_shared = source.daily_inputs(T0, CONTROL)
    candidate_track, candidate_shared = source.daily_inputs(T0, CANDIDATE)
    assert control_shared is candidate_shared
    assert control_track.sha256 != candidate_track.sha256


# --------------------------------------------------------------------------- #
# G. The chain-bound inputs
# --------------------------------------------------------------------------- #


def test_the_chain_source_binds_each_family_to_the_receipts() -> None:
    genesis = DAY_START + DELAY  # the first hour is the day before's last
    hours = 2 * 24
    records, groups = _capture(DAY_START - HOUR, hours + 1)
    late_hour = DAY_START + 30 * HOUR  # admitted after its own decision, before the next daily cutoff
    for group in list(groups.values()):
        for attempt in list(group):
            native = next(r for r in records if r["record_sha256"] == attempt["native_record_sha256"])
            if native["provider"] == "bitstamp" and native["observation_time"] == late_hour:
                group.remove(attempt)
                groups.setdefault(DAY_START + 47 * HOUR + DELAY, []).append(attempt)
    groups = {k: v for k, v in groups.items() if v}
    head = DAY_START + 2 * DAY + DELAY
    chain = _chain(groups, genesis=genesis, head=head)
    kwargs = dict(plan=PLAN, chain=chain, attempts=_by_sha(groups), resolver=_resolver(records))
    sessions = {}
    for timeframe in ("1d", "1w", "1mo"):
        derivations = []
        start = DAY_START - DAY if timeframe == "1d" else None
        if timeframe == "1d":
            derivations = [R.derive_reference_sessions(IDENTITIES, timeframe="1d", session_start=start + k * DAY, **kwargs) for k in range(3)
                           if B.session_origin("1d", start + k * DAY) <= head]
        sessions[timeframe] = R.fix_reference_sessions(derivations, IDENTITIES, timeframe=timeframe, **kwargs)
    days = [Q.derive_liquidation_day(day=(DAY_START - DAY + k * DAY).date(), **kwargs) for k in range(3)
            if Q.day_origin((DAY_START - DAY + k * DAY).date()) <= head]
    liquidation = Q.fix_liquidation_days(days, **kwargs)
    source = X.ChainInputSource(IDENTITIES, sessions=sessions, liquidation_days=liquidation, stage4=lambda _: {}, **kwargs)
    decision = DAY_START + 2 * DAY + DELAY
    track, shared = source.daily_inputs(decision, CONTROL)
    assert track.decision_bar.timestamp == decision - DELAY - HOUR and track.decision_bar.ingested_at == decision - DELAY
    assert len(track.quality_hours) == 24  # the late hour counts at the daily cutoff (Q13)
    assert [bar.timestamp for bar in track.daily] == [DAY_START, DAY_START + DAY]
    assert dict(shared.reference_available) == {CONTROL: True, CANDIDATE: True}
    volumes = dict(shared.bitstamp_hourly_volume)
    assert late_hour in volumes and all(bar.provider == "bitstamp" for bar in shared.spot_bars)
    assert shared.market_caps == () and shared.cvd_observations == ()
    assert shared.liquidation_percentile["decision_time"] == C._iso(decision)  # stage 2's own record
    _, again = source.daily_inputs(decision, CANDIDATE)
    assert again is shared
    bars = X.chain_engine_bars(IDENTITIES, CONTROL, genesis_cutoff=genesis, last_decision=decision, **kwargs)
    assert late_hour not in {bar.timestamp for bar in bars}  # absent at its own origin
    chronology = X.run_track_chronology(role=CONTROL, engine_bars=bars, genesis_cutoff=genesis, last_decision=decision,
                                        inputs=source, config=F.CONFIG)
    final = chronology.entries[-1]
    assert final["daily"]["outcome"] == X.DAILY_DECIDED
    assert final["decision"]["shared_inputs_sha256"] == shared.sha256
    assert final["decision"]["envelope"]["complete"] is False  # warmup: nothing is invented
    with pytest.raises(X.ChronologyRefused, match="stage 4 supplies no family"):
        X.ChainInputSource(IDENTITIES, sessions=sessions, liquidation_days=liquidation, stage4=lambda _: {"generic": ()}, **kwargs).daily_inputs(decision, CONTROL)


def test_the_contracts_are_sealed() -> None:
    for contract in (M.composition_contract(), X.chronology_contract(), R.reference_contract()):
        body = {k: v for k, v in contract.items() if k != "record_sha256"}
        assert contract["record_sha256"] == C._digest(body) or contract["record_sha256"] == M.digest(body)
    assert M.composition_contract()["action_vocabulary"] == list(v1.TRADE_ACTION_VOCABULARY)
    assert X.chronology_contract()["initial_portfolio_state"] == v1.INITIAL_PORTFOLIO_STATE
