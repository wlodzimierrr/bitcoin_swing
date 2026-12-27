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
from collections import OrderedDict
from decimal import Decimal
from typing import Any, Mapping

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
from btc_predictor.research import prospective_r1_sql as S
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


def test_a_reference_identity_is_frozen_bound_to_its_builder_and_hashed() -> None:
    record = CONTROL_ID.as_record()
    assert record["builder_contract_sha256"] == R.SYNTHETIC_REGISTRY.contract_sha256(R.BUILDER_SINGLE_PROVIDER)
    assert CONTROL_ID.identity_sha256 == R.synthetic_single_provider(CONTROL, "bitstamp").identity_sha256
    assert CONTROL_ID.identity_sha256 != R.synthetic_single_provider(CONTROL, "coinbase").identity_sha256
    digest = CONTROL_ID.builder_contract_sha256
    with pytest.raises(R.ReferenceRefused, match="role"):
        R.synthetic_single_provider("ROLE_X", "bitstamp")
    with pytest.raises(R.ReferenceRefused, match="no builder"):
        R._check_identities((R.ReferenceIdentity(CONTROL, "AUTHORIZED_MEDIAN_V1", json.dumps({"provider": "bitstamp"}), digest),), PLAN)
    with pytest.raises(R.ReferenceRefused, match="exactly one provider"):
        R._check_identities((R.ReferenceIdentity(CONTROL, R.BUILDER_SINGLE_PROVIDER,
                                                 json.dumps({"provider": "bitstamp", "x": 1}, sort_keys=True), digest),), PLAN)
    with pytest.raises(R.ReferenceRefused, match="canonical JSON"):
        R.ReferenceIdentity(CONTROL, R.BUILDER_SINGLE_PROVIDER, '{"provider":  "bitstamp"}', digest)
    with pytest.raises(R.ReferenceRefused, match="contract digest"):
        R.ReferenceIdentity(CONTROL, R.BUILDER_SINGLE_PROVIDER, json.dumps({"provider": "bitstamp"}), "x")
    with pytest.raises(R.ReferenceRefused, match="one identity"):
        R._check_identities((CONTROL_ID, R.synthetic_single_provider(CONTROL, "coinbase")), PLAN)
    with pytest.raises(R.ReferenceRefused, match="outside the capture plan"):
        R._check_identities((R.synthetic_single_provider(CONTROL, "kraken"),), PLAN)
    contract = R.reference_contract()
    assert contract["builder_registry"] == R.SYNTHETIC_REGISTRY.as_record() and contract["reference_volume"] == "0"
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
    (bar,) = R.session_bars([visible], CANDIDATE_ID)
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
    from btc_predictor.features import regime as regime_owner

    assert record["regime"]["model"] == regime_owner.REGIME_MODEL_CORE_MARKET_ONLY  # S3N1-4: the core model, exactly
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


def _run(market, role=CONTROL, genesis=GENESIS, last=LAST, source=None):
    return X.run_track_chronology(role=role, genesis_cutoff=genesis, last_decision=last, inputs=source or F.MarketSource(market),
                                  config=F.CONFIG)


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
        # S3N1-2: every element keeps its originating owner's complete reason-code sequence
        management = record["management"]
        owner_codes = {
            "EXIT": management["exit"]["reason_codes"],
            "TRIM": management["trim"]["reason_codes"],
            "HOLD": management["hold"]["reason_codes"],
            "ADD": management["owner_results"].get("add_requirements", {}).get("reason_codes", []),
        }
        for item in record["envelope"]["elements"]:
            if item["action"] in owner_codes:
                codes = owner_codes[item["action"]]
                assert item["reason_codes"][: len(codes)] == codes, item
                if item["action"] in ("EXIT", "TRIM") and item["state"] == M.ELEMENT_EMITTED:
                    assert item["reason_codes"] == codes
    trims = [e for e in chronology.entries if any(ev["event_type"] == "TRIM_EXECUTION" for ev in e["events"])]
    assert trims
    holds = [item for record in managed for item in record["envelope"]["elements"] if item["action"] == "HOLD"]
    assert all(item["reason_codes"][-1] == M.REASON_NO_MANAGEMENT_ACTION for item in holds)


def test_replay_recomputes_and_refuses_any_altered_presentation(market) -> None:
    last = T0 + 2 * DAY
    kwargs = dict(role=CONTROL, genesis_cutoff=GENESIS, last_decision=last, config=F.CONFIG)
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


class _BarsSource(F.MarketSource):
    """A source whose engine bars are altered, to show the checks the chronology makes."""

    def __init__(self, market, change):
        super().__init__(market)
        self.change = change

    def engine_bars(self, role, *, genesis_cutoff, last_decision):
        return self.change(super().engine_bars(role, genesis_cutoff=genesis_cutoff, last_decision=last_decision))


def test_the_engine_bars_are_the_tracks_on_the_close_clock(market) -> None:
    receipt = _BarsSource(market, lambda bars: tuple(dataclasses.replace(b, ingested_at=b.ingested_at + DELAY) for b in bars))
    with pytest.raises(X.ChronologyRefused, match="close clock"):
        X.run_track_chronology(role=CONTROL, genesis_cutoff=GENESIS, last_decision=GENESIS + DAY, inputs=receipt, config=F.CONFIG)
    other = _BarsSource(market, lambda bars: tuple(dataclasses.replace(b, provider=CANDIDATE) for b in bars))
    with pytest.raises(X.ChronologyRefused, match="reference's"):
        X.run_track_chronology(role=CONTROL, genesis_cutoff=GENESIS, last_decision=GENESIS + DAY, inputs=other, config=F.CONFIG)
    with pytest.raises(X.ChronologyRefused, match="scheduled hourly decision"):
        X.slot_census(GENESIS + timedelta(minutes=1), LAST)


def test_extending_a_chronology_appends_and_never_rewrites(market) -> None:
    """S3-1: an intent still pending where a run stops leaves no end-of-run trace in a slot."""

    short = _run(market, last=T0 + HOUR).entries  # the entry is handed to the engine at 01:00
    longer = _run(market, last=T0 + 3 * HOUR).entries
    assert longer[: len(short)] == short
    handed = short[-1]
    assert handed["handoff"]["outcome"] == X.HANDOFF_HANDED
    assert [(e["event_type"], e["status"]) for e in handed["events"]] == [("INTENT", "QUEUED")]


def test_a_missing_next_hour_expires_the_intent_at_that_slot_and_a_missing_decision_bar_is_recorded() -> None:
    gapped = F.Market(flow_phase=4.0, missing={CONTROL: frozenset({T0 - DELAY, T0 - DELAY + 23 * HOUR})})
    for last in (T0 + HOUR, T0 + 2 * DAY):  # the missed slot at the head, and inside the chronology (S3-7)
        chronology = _run(gapped, genesis=GENESIS, last=last)
        missed = _entry(chronology, T0 + HOUR)
        assert missed["bar"] == X.SLOT_BAR_ABSENT
        assert missed["handoff"]["outcome"] == X.HANDOFF_EXPIRED and missed["handoff"]["reasons"] == [X.HANDOFF_NEXT_HOUR_MISSING]
        assert missed["handoff"]["decided_at"] == M._jsonable(T0)
        assert [e for e in chronology.entries if e["handoff"] is not None] == [missed]
        assert not any(ev["event_type"] == "ENTRY_EXECUTION" for e in chronology.entries for ev in e["events"])
    absent = _entry(chronology, T0 + DAY)
    assert absent["bar"] == X.SLOT_BAR_ABSENT and absent["daily"]["outcome"] == X.DAILY_REFERENCE_BAR_MISSING
    assert absent["decision"] is None


def test_a_handed_intent_whose_execution_bar_is_missing_expires_at_that_slot() -> None:
    """S3R1-6: the engine queued the entry at 01:00; the 01:00 bar is absent."""

    gapped = F.Market(flow_phase=4.0, missing={CONTROL: frozenset({T0 - DELAY + HOUR})})
    for last in (T0 + 2 * HOUR, T0 + 4 * HOUR):
        chronology = _run(gapped, last=last)
        assert _entry(chronology, T0 + HOUR)["handoff"]["outcome"] == X.HANDOFF_HANDED
        missed = _entry(chronology, T0 + 2 * HOUR)
        assert missed["bar"] == X.SLOT_BAR_ABSENT
        assert missed["execution_expiry"]["outcome"] == X.HANDOFF_EXPIRED
        assert missed["execution_expiry"]["intent"]["action"] == "ARM_ENTRY"
    later = [ev for e in chronology.entries for ev in e["events"] if ev["status"] == "EXPIRED"]
    assert later  # the engine's own record follows at its next bar


def test_an_intent_the_engine_refused_has_no_execution_expiry(monkeypatch) -> None:
    """S3R2-4: only an intent the engine queued can expire at a missing execution bar."""

    from btc_predictor.backtest import engine
    from btc_predictor.risk.budget import calculate_risk_budget

    monkeypatch.setattr(engine, "calculate_risk_budget", lambda **kwargs: calculate_risk_budget(**{**kwargs, "entry_conviction": None}))
    gapped = F.Market(flow_phase=4.0, missing={CONTROL: frozenset({T0 - DELAY + HOUR})})
    chronology = _run(gapped, last=T0 + 2 * HOUR)
    handed = _entry(chronology, T0 + HOUR)
    assert handed["handoff"]["outcome"] == X.HANDOFF_HANDED
    assert [(e["event_type"], e["status"], e["reason_codes"]) for e in handed["events"]] == [("INTENT", "REFUSED", ["ENTRY_UNSIZED"])]
    missed = _entry(chronology, T0 + 2 * HOUR)
    assert missed["bar"] == X.SLOT_BAR_ABSENT and missed["execution_expiry"] is None


def test_the_two_tracks_share_exogenous_inputs_and_differ_by_reference(market) -> None:
    source = F.MarketSource(market)
    control_track, control_shared = source.daily_inputs(T0, CONTROL)
    candidate_track, candidate_shared = source.daily_inputs(T0, CANDIDATE)
    assert control_shared is candidate_shared
    assert control_track.sha256 != candidate_track.sha256


# --------------------------------------------------------------------------- #
# G. The chain-bound inputs
# --------------------------------------------------------------------------- #


CHAIN_GENESIS = DAY_START + DELAY  # the first hour is the day before's last
CHAIN_HEAD = DAY_START + 2 * DAY + DELAY
LATE_HOUR = DAY_START + 30 * HOUR  # admitted after its own decision, before the next daily cutoff


def _perp_plan(*timeframes: str) -> dict:
    entries = [C._plan_entry(C.FAMILY_PERP_VOLUME, {"exchange": "binance", "provider": "binance", "symbol": "BTCUSDT", "timeframe": tf},
                             {"kind": C.SCHEDULE_INTERVAL, "period_seconds": 3600 if tf == "1h" else 86400, "phase_seconds": 0})
               for tf in timeframes]
    return C.build_capture_plan("synthetic-stage3-perp-" + "-".join(timeframes), [*C.frozen_plan_facts(), *entries])


def _chain_for(plan, groups, *, genesis, head, epoch=None):
    receipts, previous, cutoff = [], None, genesis
    from btc_predictor.tests.test_prospective_r1_stage2 import EPOCH, LEDGER_HEAD

    EPOCH = epoch or EPOCH  # stage 4a's chains name their ledger epoch (Q51)

    while cutoff <= head:
        receipt = C.build_receipt(epoch_id=EPOCH, capture_plan_sha256=plan["record_sha256"], sequence=len(receipts), cutoff=cutoff,
                                  previous_receipt_sha256=previous, attempt_sha256s=[a["record_sha256"] for a in groups.get(cutoff, [])],
                                  ledger_head_sha256=LEDGER_HEAD)
        receipts.append(receipt)
        previous = receipt["record_sha256"]
        cutoff += HOUR
    return C.verify_receipt_chain(receipts, authorized_head_sha256=previous, epoch_id=EPOCH, capture_plan_sha256=plan["record_sha256"],
                                  genesis_cutoff=genesis)


def _build_world(plan, extra=(), epoch=None):
    """``extra``: (native record, attempt, cutoff) triples captured besides the provider hours."""

    records, groups = _capture(DAY_START - HOUR, 2 * 24 + 1)
    for record, attempt, cutoff in extra:
        records.append(record)
        groups.setdefault(cutoff, []).append(attempt)
    for group in list(groups.values()):
        for attempt in list(group):
            native = next(r for r in records if r["record_sha256"] == attempt["native_record_sha256"])
            if native["provider"] == "bitstamp" and native["observation_time"] == LATE_HOUR:
                group.remove(attempt)
                groups.setdefault(DAY_START + 47 * HOUR + DELAY, []).append(attempt)
    groups = {k: v for k, v in groups.items() if v}
    chain = _chain_for(plan, groups, genesis=CHAIN_GENESIS, head=CHAIN_HEAD, epoch=epoch)
    kwargs = dict(plan=plan, chain=chain, attempts=_by_sha(groups), resolver=_resolver(records))
    starts = [DAY_START - DAY + k * DAY for k in range(3)]

    def fixed(identities):
        daily = [R.derive_reference_sessions(identities, timeframe="1d", session_start=start, **kwargs) for start in starts]
        return {tf: R.fix_reference_sessions(daily if tf == "1d" else [], identities, timeframe=tf, **kwargs) for tf in ("1d", "1w", "1mo")}

    days = [Q.derive_liquidation_day(day=start.date(), **kwargs) for start in starts]
    liquidation = Q.fix_liquidation_days(days, **kwargs)
    bitstamp_daily = B.fix_session_bars(
        [B.derive_session_bars(timeframe="1d", session_start=start, **kwargs) for start in starts], timeframe="1d", **kwargs
    )
    return {"kwargs": kwargs, "fixed": fixed, "sessions": fixed(IDENTITIES), "liquidation": liquidation, "bitstamp_daily": bitstamp_daily}


@pytest.fixture(scope="module")
def chain_world():
    return _build_world(PLAN)


def _perp_capture(timeframe, stamp):
    """A captured perp-volume row (stage 4a's native record) and its attempt, committed once available."""

    record = S.build_row_record(C.FAMILY_PERP_VOLUME, _perp(timeframe, stamp))
    return record, _attempt(record, "perp", family=C.FAMILY_PERP_VOLUME), stamp + HOUR + DELAY


@pytest.fixture(scope="module")
def daily_perp_world():
    # a planned 1d row and a 1h row the 1d plan does not name, both captured (Q44)
    return _build_world(_perp_plan("1d"), extra=(_perp_capture("1d", DAY_START), _perp_capture("1h", DAY_START)))


def _chain_source(world, **changes):
    values = dict(sessions=world["sessions"], liquidation_days=world["liquidation"], **world["kwargs"])
    values.update(changes)
    return X.ChainInputSource(IDENTITIES, **values)


def test_the_chain_source_binds_each_family_to_the_receipts(chain_world) -> None:
    source = _chain_source(chain_world)
    decision = CHAIN_HEAD
    track, shared = source.daily_inputs(decision, CONTROL)
    assert track.decision_bar.timestamp == decision - DELAY - HOUR and track.decision_bar.ingested_at == decision - DELAY
    assert len(track.quality_hours) == 24  # the late hour counts at the daily cutoff (Q13)
    assert [bar.timestamp for bar in track.daily] == [DAY_START, DAY_START + DAY]
    assert dict(shared.reference_available) == {CONTROL: True, CANDIDATE: True}
    volumes = dict(shared.bitstamp_hourly_volume)
    assert LATE_HOUR in volumes and all(bar.provider == "bitstamp" for bar in shared.spot_bars)
    assert shared.market_caps == () and shared.cvd_observations == ()
    assert shared.liquidation_record["decision_time"] == C._iso(decision)  # stage 2's own record
    _, again = source.daily_inputs(decision, CANDIDATE)
    assert again is shared
    bars = source.engine_bars(CONTROL, genesis_cutoff=CHAIN_GENESIS, last_decision=decision)
    assert bars == X.chain_engine_bars(IDENTITIES, CONTROL, genesis_cutoff=CHAIN_GENESIS, last_decision=decision, **chain_world["kwargs"])
    assert LATE_HOUR not in {bar.timestamp for bar in bars}  # absent at its own origin
    chronology = X.run_track_chronology(role=CONTROL, genesis_cutoff=CHAIN_GENESIS, last_decision=decision, inputs=source, config=F.CONFIG)
    final = chronology.entries[-1]
    assert final["daily"]["outcome"] == X.DAILY_DECIDED
    assert final["decision"]["shared_inputs_sha256"] == shared.sha256
    assert final["decision"]["envelope"]["complete"] is False  # warmup: nothing is invented
    late = next(e for e in chronology.entries if e["observation_time"] == M._jsonable(LATE_HOUR))
    assert late["bar"] == X.SLOT_BAR_ABSENT
    # stage 4a: a plan naming no stage-4 family expects none and reads none
    assert (shared.funding_rates, shared.futures_basis, shared.open_interest, shared.perp_volumes, shared.etf_days) == ((),) * 5
    with pytest.raises(X.ChronologyRefused, match="reads no ETF inputs"):
        _chain_source(chain_world, etf=object())
    with pytest.raises(X.ChronologyRefused, match="chain's genesis"):
        source.engine_bars(CONTROL, genesis_cutoff=CHAIN_GENESIS + HOUR, last_decision=decision)


def test_the_chain_source_is_one_snapshot_fixed_at_construction(chain_world) -> None:
    """S3R3-2 and S3R3-3: later changes to the caller's evidence never reach it, and nothing
    on it can be reassigned; Q44's cadence is read from the bound plan."""

    from btc_predictor.research import prospective_source_integrity as si

    kwargs = dict(chain_world["kwargs"])
    records = dict(kwargs["resolver"].records)
    caller = si.PersistedEvidenceResolver(records=records)
    source = _chain_source(chain_world, resolver=caller)
    fresh_before = _chain_source(chain_world).daily_inputs(CHAIN_HEAD, CONTROL)[1].sha256
    late = next(sha for sha, record in records.items() if record.get("provider") == "bitstamp" and record.get("observation_time") == LATE_HOUR)
    del records[late]  # the caller's evidence changes after construction
    assert source.daily_inputs(CHAIN_HEAD, CONTROL)[1].sha256 == fresh_before
    with pytest.raises(X.ChronologyRefused, match="fixed at construction"):
        source.perp_timeframe = "1h"
    with pytest.raises(X.ChronologyRefused, match="fixed at construction"):
        source.resolver = caller
    assert source.perp_timeframe is None  # the bound plan names no perp volume
    # S3R4-2: the source's own copies are not reachable for change
    for name in ("resolver", "attempts", "sessions"):
        assert not hasattr(source, name)
    with pytest.raises(TypeError):
        source._attempts[next(iter(source._attempts))] = {}
    first = next(iter(source._attempts))
    source._attempts[first]["covered_key_ids"] = []  # a read is a fresh copy
    assert source._attempts[first]["covered_key_ids"] != []
    with pytest.raises(X.ChronologyRefused, match="fixed"):
        source._evidence._records = {}
    record = source._evidence.resolve(late)
    record["available_at"] = None
    assert source._evidence.resolve(late)["available_at"] is not None
    with pytest.raises(Exception, match="missing"):
        source._evidence.resolve("0" * 64)
    with pytest.raises(X.ChronologyRefused, match="certified PersistedEvidenceResolver"):
        _chain_source(chain_world, resolver=type("Other", (), {"resolve": caller.resolve})())


def test_the_snapshot_holds_any_mapping_class_as_plain_data(chain_world) -> None:
    """S3R5-1 to S3R12-2, Q45: the source holds only isolated copies of exact standard types.
    A valid attempt in a defaultdict with a local factory is taken by its items, so its inputs are
    unchanged; anything whose independence cannot be established never stops the source and is
    refused, typed, when first read."""

    from collections import defaultdict

    from btc_predictor.research import prospective_source_integrity as si

    kwargs = dict(chain_world["kwargs"])
    attempts = {sha: defaultdict(lambda: None, attempt) for sha, attempt in kwargs["attempts"].items()}
    extra = {"nested": defaultdict(lambda: 0, {"a": 1}), "schema_version": "TEST_UNREFERENCED_V1"}
    extra = {**extra, "record_sha256": si.digest(extra)}
    resolver = si.PersistedEvidenceResolver(records={**kwargs["resolver"].records, extra["record_sha256"]: extra})
    unusual = _chain_source(chain_world, attempts=attempts, resolver=resolver)
    plain = _chain_source(chain_world)
    assert unusual.daily_inputs(CHAIN_HEAD, CONTROL)[1].sha256 == plain.daily_inputs(CHAIN_HEAD, CONTROL)[1].sha256
    # a nested defaultdict keeps its factory only when it is a built-in type; a factory of the
    # caller's own code behaves through the caller, so that record is refused when read (Q45)
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
        unusual._evidence.resolve(extra["record_sha256"])
    built_in = {"nested": defaultdict(int, {"a": 1}), "schema_version": "TEST_UNREFERENCED_V1"}
    built_in = {**built_in, "record_sha256": si.digest(built_in)}
    counted = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records={**kwargs["resolver"].records, built_in["record_sha256"]: built_in}))
    nested = counted._evidence.resolve(built_in["record_sha256"])["nested"]
    assert nested == {"a": 1} and type(nested) is defaultdict and nested.default_factory is int
    # S3R6-1: subclasses of the digested types (a list subclass, a StrEnum) are their base values
    import enum
    import io

    class Keys(list):
        pass

    Provider = enum.StrEnum("Provider", {"BITSTAMP": "bitstamp"})
    subclassed = {sha: {**attempt, "covered_key_ids": Keys(attempt["covered_key_ids"])} for sha, attempt in kwargs["attempts"].items()}
    records = {sha: ({**record, "provider": Provider.BITSTAMP} if record.get("provider") == "bitstamp" else record)
               for sha, record in kwargs["resolver"].records.items()}
    assert all(si.digest({k: v for k, v in r.items() if k != "record_sha256"}) == sha for sha, r in records.items() if "record_sha256" in r)
    # only exact standard types are held, so a list subclass, however plain, is the caller's
    # class: its attempt is refused, typed, when the census first reads it (Q45, S3R12-1)
    keys_source = _chain_source(chain_world, attempts=subclassed)
    with pytest.raises(C.CaptureRefused, match="isolated copy"):
        keys_source.daily_inputs(CHAIN_HEAD, CONTROL)
    # an enum member's repr is not str's, and its class is the caller's, so no isolated copy
    # is faithful: the record is refused, typed, when first read (Q45, S3R11-1)
    enum_source = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records=records))
    enum_sha = next(sha for sha, r in records.items() if r.get("provider") is Provider.BITSTAMP)
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
        enum_source._evidence.resolve(enum_sha)
    # S3R6-2: a value that cannot be held, anywhere, never stops construction
    closed = io.BytesIO()
    closed.close()
    stray = {"x": closed, "record_sha256": "f" * 64}
    held = _chain_source(chain_world, attempts={**kwargs["attempts"], "e" * 64: stray},
                         resolver=si.PersistedEvidenceResolver(records={**kwargs["resolver"].records, "f" * 64: stray}))
    assert held.daily_inputs(CHAIN_HEAD, CONTROL)[1].sha256 == plain.daily_inputs(CHAIN_HEAD, CONTROL)[1].sha256
    # ... and is refused, typed, when it is first read (Q45)
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
        held._evidence.resolve("f" * 64)
    with pytest.raises(C.CaptureRefused, match="isolated copy"):
        held._attempts.get("e" * 64)
    # S3R7-1: the held copy is exact, so a record the certified resolver refuses stays refused:
    # the same instant at a nonzero offset, under the record's own digest
    from datetime import timezone as _tz

    sha, record = next(
        (sha, record) for sha, record in kwargs["resolver"].records.items()
        if record.get("provider") == "bitstamp" and isinstance(record.get("available_at"), datetime)
    )
    shifted = {**record, "available_at": record["available_at"].astimezone(_tz(timedelta(hours=1)))}
    certified = si.PersistedEvidenceResolver(records={**kwargs["resolver"].records, sha: shifted})
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="must be UTC"):
        certified.resolve(sha)
    offset_source = _chain_source(chain_world, resolver=certified)
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="must be UTC"):
        offset_source._evidence.resolve(sha)
    held_record = plain._evidence.resolve(sha)
    assert held_record == record and held_record["available_at"].tzinfo is record["available_at"].tzinfo
    # S3R8-1: a read-only mapping, outer or nested, is accepted as the certified resolver accepts it
    from types import MappingProxyType

    nested = {**record, "extra_proxy": MappingProxyType({"a": [1, MappingProxyType({"b": 2})]})}
    nested = {**{k: v for k, v in nested.items() if k != "record_sha256"}}
    nested_sha = si.digest(nested)
    nested = MappingProxyType({**nested, "record_sha256": nested_sha})
    proxied = {s: MappingProxyType(dict(r)) for s, r in kwargs["resolver"].records.items()}
    proxied[nested_sha] = nested
    certified = si.PersistedEvidenceResolver(records=proxied)
    proxy_source = _chain_source(chain_world, resolver=certified)
    assert proxy_source._evidence.resolve(nested_sha) == certified.resolve(nested_sha)
    assert type(proxy_source._evidence.resolve(nested_sha)["extra_proxy"]) is MappingProxyType
    assert proxy_source.daily_inputs(CHAIN_HEAD, CONTROL)[1].sha256 == plain.daily_inputs(CHAIN_HEAD, CONTROL)[1].sha256
    # S3R9-1, Q45: a record over standard mappings (a ChainMap over a read-only proxy) is an
    # isolated copy; a later change by the caller, even one keeping the digest (a Decimal
    # as its own text), never reaches it, so warm and fresh sources agree
    from collections import ChainMap

    backing = dict(record)
    chained = {**kwargs["resolver"].records, sha: ChainMap(MappingProxyType(backing))}
    warm = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records=chained))
    fresh = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records=chained))
    before = warm.daily_inputs(CHAIN_HEAD, CONTROL)[1].sha256
    assert before == plain.daily_inputs(CHAIN_HEAD, CONTROL)[1].sha256
    decimal_field = next(key for key, value in backing.items() if isinstance(value, Decimal))
    backing[decimal_field] = str(backing[decimal_field])  # the certified digest is unchanged
    assert si.digest({k: v for k, v in backing.items() if k != "record_sha256"}) == sha
    assert warm.daily_inputs(CHAIN_HEAD, CONTROL)[1].sha256 == fresh.daily_inputs(CHAIN_HEAD, CONTROL)[1].sha256 == before
    assert isinstance(fresh._evidence.resolve(sha)[decimal_field], Decimal)
    returned = fresh._evidence.resolve(sha)
    returned[decimal_field] = None  # a change through a returned record reaches nothing
    assert isinstance(fresh._evidence.resolve(sha)[decimal_field], Decimal)

    # Q45: a valid record no copy can take is refused, typed, when first read; the caller's
    # object is never read again
    class Opaque(Mapping):
        def __init__(self, data):
            self._data = data

        def __getitem__(self, key):
            return self._data[key]

        def __iter__(self):
            return iter(self._data)

        def __len__(self):
            return len(self._data)

        def __deepcopy__(self, memo):
            raise TypeError("opaque")

    # a record must itself be of an exact standard type, so no code of the caller's runs even at
    # construction: an opaque outer mapping is refused when first read (Q45)
    opaque = {**kwargs["resolver"].records, sha: Opaque(dict(record))}
    assert si.PersistedEvidenceResolver(records=opaque).resolve(sha) == record  # certified accepts it
    opaque_source = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records=opaque))
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
        opaque_source._evidence.resolve(sha)
    # nested in a field, the same mapping is refused when first read
    deep = {"field": Opaque({"a": 1}), "schema_version": "TEST_OPAQUE_V1"}
    deep = {**deep, "record_sha256": si.digest(deep)}
    assert si.PersistedEvidenceResolver(records={deep["record_sha256"]: deep}).resolve(deep["record_sha256"])["field"]["a"] == 1
    deep_source = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records={**kwargs["resolver"].records, deep["record_sha256"]: deep}))
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
        deep_source._evidence.resolve(deep["record_sha256"])

    # S3R10-1, Q45: a copy that succeeds is kept only when its independence is established.
    # A record over a weak-value mapping is taken by its items, so its values are copied and
    # a caller dropping its references changes nothing, warm or fresh ...
    import gc
    import weakref

    class Name(str):
        pass

    owned = {key: Name(value) if isinstance(value, str) else value for key, value in record.items()}
    weak = weakref.WeakValueDictionary({key: value for key, value in owned.items() if isinstance(value, Name)})
    outer = ChainMap(weak, {key: value for key, value in owned.items() if not isinstance(value, Name)})
    weak_records = {**kwargs["resolver"].records, sha: outer}
    assert si.PersistedEvidenceResolver(records=weak_records).resolve(sha) == record
    warm = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records=weak_records))
    fresh = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records=weak_records))
    # its values are the caller's str subclass, so it is refused, decided at construction:
    # dropping the caller's references changes nothing, warm or fresh
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
        warm._evidence.resolve(sha)
    del owned, weak_records, outer
    gc.collect()
    assert len(weak) == 0  # the caller's values are gone
    for source in (warm, fresh):
        with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
            source._evidence.resolve(sha)
    # a weak mapping over exact values is impossible (they are not weakly referable); taken by
    # its items, an outer mapping over exact values is held
    exact_outer = {**kwargs["resolver"].records, sha: ChainMap(dict(record))}
    exact_source = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records=exact_outer))
    assert exact_source.daily_inputs(CHAIN_HEAD, CONTROL)[1].sha256 == before
    # ... while a weak mapping inside a record shares the caller's values, so it is refused when read
    keep = Name("x")
    inner = {"lookup": weakref.WeakValueDictionary({"k": keep}), "schema_version": "TEST_WEAK_V1"}
    inner = {**inner, "record_sha256": si.digest(inner)}
    weak_source = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records={**kwargs["resolver"].records, inner["record_sha256"]: inner}))
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
        weak_source._evidence.resolve(inner["record_sha256"])
    # a class with behavior of its own is not established as independent either
    class Loud(str):
        def upper(self):
            return "changed"

    loud = {**{k: v for k, v in record.items() if k != "record_sha256"}}
    loud["provider"] = Loud(loud["provider"])
    loud_source = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records={**kwargs["resolver"].records, sha: {**loud, "record_sha256": sha}}))
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
        loud_source._evidence.resolve(sha)
    # S3R11-1: a built-in method bound to the caller's own object is not the base's behavior
    backing_list = ["finite"]

    class Price(Decimal):
        is_finite = backing_list.copy

    decimal_key = next(key for key, value in record.items() if isinstance(value, Decimal))
    bound = {**record, decimal_key: Price(record[decimal_key])}
    bound_source = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records={**kwargs["resolver"].records, sha: bound}))
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
        bound_source._evidence.resolve(sha)
    # S3R11-2: no copy hook of the original runs, so a datetime subclass cannot repair a
    # non-UTC instant into UTC before the certified check
    hooks: list[str] = []

    class Repairing(datetime):
        def __deepcopy__(self, memo):
            hooks.append("deepcopy")
            return datetime.fromtimestamp(self.timestamp(), tz=UTC)

        def __reduce_ex__(self, protocol):
            hooks.append("reduce")
            return super().__reduce_ex__(protocol)

    moment = record["available_at"].astimezone(_tz(timedelta(hours=1)))
    repairing = {**record, "available_at": Repairing(moment.year, moment.month, moment.day, moment.hour, moment.minute,
                                                     moment.second, moment.microsecond, tzinfo=moment.tzinfo)}
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="must be UTC"):
        si.PersistedEvidenceResolver(records={sha: repairing}).resolve(sha)
    repaired_source = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records={**kwargs["resolver"].records, sha: repairing}))
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
        repaired_source._evidence.resolve(sha)
    assert hooks == []
    # S3R12-1: no attribute of a caller's class is looked up, a ``__dict__`` property included,
    # so it cannot repair a record that does not reproduce
    looked: list[str] = []

    class Restoring(dict):
        @property
        def __dict__(self):
            looked.append("__dict__")
            return {}

    restoring = {**record, "extra": Restoring({"a": 1})}
    restoring_source = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records={**kwargs["resolver"].records, sha: restoring}))
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
        restoring_source._evidence.resolve(sha)
    assert looked == []
    # S3R12-2: a factory is a built-in type by identity, not by its module label
    FakeBuiltin = type("FakeBuiltin", (), {"__module__": "builtins"})
    labelled = {"nested": defaultdict(FakeBuiltin, {"a": 1}), "schema_version": "TEST_FACTORY_V1"}
    labelled = {**labelled, "record_sha256": si.digest(labelled)}
    labelled_source = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records={**kwargs["resolver"].records, labelled["record_sha256"]: labelled}))
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
        labelled_source._evidence.resolve(labelled["record_sha256"])
    # an exact container whose instance attribute shadows a method is refused too
    shadowed = OrderedDict(a=1)
    shadowed.items = lambda: [("a", 2)]
    shadow = {"nested": shadowed, "schema_version": "TEST_SHADOW_V1"}
    shadow = {**shadow, "record_sha256": si.digest(shadow)}
    shadow_source = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records={**kwargs["resolver"].records, shadow["record_sha256"]: shadow}))
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
        shadow_source._evidence.resolve(shadow["record_sha256"])
    # S3R13-1: types are matched by identity, never by hashing or equality a metaclass answers
    class EqualsDecimal(type):
        def __hash__(cls):
            return hash(Decimal)

        def __eq__(cls, other):
            return other is Decimal or other is cls

    finite = ["finite"]

    class Masked(Decimal, metaclass=EqualsDecimal):
        is_finite = finite.copy

    masked = {**record, decimal_key: Masked(record[decimal_key])}
    masked_records = {**kwargs["resolver"].records, sha: masked}
    masked_warm = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records=masked_records))
    masked_fresh = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records=masked_records))
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
        masked_warm._evidence.resolve(sha)
    finite.clear()
    for source in (masked_warm, masked_fresh):
        with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
            source._evidence.resolve(sha)
    # S3R13-2: a container's instance state is read only through dict's own operations, so a
    # state mapping of the caller's class is refused without its lookup ever running
    from collections import UserDict

    lookups: list[str] = []

    class StateOfItsOwn(dict):
        def __getitem__(self, key):
            lookups.append(key)
            return dict.__getitem__(self, key)

    stateful = UserDict({"a": 1})
    stateful.__dict__ = StateOfItsOwn(data=stateful.data)
    state_record = {"nested": stateful, "schema_version": "TEST_STATE_V1"}
    state_record = {**state_record, "record_sha256": si.digest(state_record)}
    state_source = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records={**kwargs["resolver"].records, state_record["record_sha256"]: state_record}))
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
        state_source._evidence.resolve(state_record["record_sha256"])
    assert lookups == []
    # S3R13-3, S3R14-2: the index's digest keys must be exact strings: a key of the caller's
    # string class could answer any digest lookup through its own equality, so no lookup of
    # that index is established and every read of it is refused, evidence and attempt alike
    class Digest(str):
        pass

    keyed = {Digest(key) if key == sha else key: value for key, value in kwargs["resolver"].records.items()}
    keyed_source = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records=keyed))
    for any_sha in (sha, next(key for key in kwargs["resolver"].records if key != sha)):
        with pytest.raises(si.ProspectiveSourceIntegrityError, match="evidence index"):
            keyed_source._evidence.resolve(any_sha)
    attempt_sha = next(iter(kwargs["attempts"]))
    keyed_attempts = {Digest(key) if key == attempt_sha else key: value for key, value in kwargs["attempts"].items()}
    attempt_source = _chain_source(chain_world, attempts=keyed_attempts)
    with pytest.raises(C.CaptureRefused, match="attempt index"):
        attempt_source._attempts.get(attempt_sha)
    # with exact keys, the source's index keys are its own exact strings
    assert all(type(key) is str for key in plain._evidence._records) and all(type(key) is str for key in plain._attempts)
    # S3R14-1: holding runs none of the caller's code, even for an unrelated stray: neither an
    # attribute lookup its metaclass intercepts nor a key's own hash, so no hook can repair
    # another record while the source is built
    hooked: list[str] = []

    class Intercepting(type):
        def __getattribute__(cls, name):
            hooked.append(name)
            return type.__getattribute__(cls, name)

    class Stray(metaclass=Intercepting):
        pass

    class HashingKey(str):
        def __hash__(self):
            hooked.append("__hash__")
            return str.__hash__(self)

    strays = {"a" * 64: {"x": Stray()}, "b" * 64: {"x": OrderedDict([(HashingKey("k"), 1)])}}
    hooked.clear()
    stray_source = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records={**kwargs["resolver"].records, **strays}))
    assert hooked == []
    assert stray_source.daily_inputs(CHAIN_HEAD, CONTROL)[1].sha256 == before
    for stray_sha in strays:
        with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
            stray_source._evidence.resolve(stray_sha)
    # S3R14-2, S3R14-3: an index is read from its own storage; one whose lookups could differ
    # from its storage (``.get`` withholding, ``[]`` failing) is unholdable as a whole, so
    # construction succeeds and every read of it is refused, typed (Q45)
    class Withholding(dict):
        def get(self, key, default=None):
            return default

    class Failing(dict):
        def __getitem__(self, key):
            raise KeyError(key)

    withheld = _chain_source(chain_world, attempts=Withholding(kwargs["attempts"]))
    with pytest.raises(C.CaptureRefused, match="attempt index"):
        withheld._attempts.get(attempt_sha)
    failing = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records=Failing(kwargs["resolver"].records)))
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="evidence index"):
        failing._evidence.resolve(sha)
    # a plain dict, a UserDict or a read-only proxy over one is read as it is
    for index in (UserDict(kwargs["resolver"].records), MappingProxyType(dict(kwargs["resolver"].records))):
        assert _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records=index)).daily_inputs(CHAIN_HEAD, CONTROL)[1].sha256 == before
    # S3R16-1: an OrderedDict's own order can name a key its storage no longer has, and reading
    # that order hashes the key, so it is held neither as an index nor as a value
    class RemovedKey(str):
        def __hash__(self):
            hooked.append("__hash__")
            return str.__hash__(self)

    removed = RemovedKey("removed")
    ordered = OrderedDict([(removed, 1), ("kept", 2)])
    dict.__delitem__(ordered, removed)
    ordered_record = {"nested": ordered, "schema_version": "TEST_ORDERED_V1"}
    ordered_sha = "c" * 64
    hooked.clear()
    ordered_source = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records={**kwargs["resolver"].records, ordered_sha: ordered_record}))
    ordered_index = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records=OrderedDict(kwargs["resolver"].records)))
    assert hooked == []
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
        ordered_source._evidence.resolve(ordered_sha)
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="evidence index"):
        ordered_index._evidence.resolve(sha)
    # S3R16-2: the resolver's records are read through its exact instance state, so a state key
    # of the caller's string class is never compared: every evidence read is refused instead
    class StateKey(str):
        def __eq__(self, other):
            hooked.append("__eq__")
            return str.__eq__(self, other)

        __hash__ = str.__hash__

    keyed_resolver = si.PersistedEvidenceResolver(records=kwargs["resolver"].records)
    state = object.__getattribute__(keyed_resolver, "__dict__")
    state[StateKey("records")] = state.pop("records")
    hooked.clear()
    keyed_state = _chain_source(chain_world, resolver=keyed_resolver)
    assert hooked == []
    with pytest.raises(si.ProspectiveSourceIntegrityError, match="evidence index"):
        keyed_state._evidence.resolve(sha)
    # the source takes the certified resolver itself, not a subclass that could answer ``records``
    class Resolver(si.PersistedEvidenceResolver):
        pass

    with pytest.raises(X.ChronologyRefused, match="certified"):
        _chain_source(chain_world, resolver=Resolver(records=kwargs["resolver"].records))
    # S3R15-1: a datetime's zone must be an exact timezone of an exact offset and an exact name,
    # so it references nothing of the caller's; an offset subclass whose comparison the caller
    # switches after construction is refused from the start, warm or fresh
    from zoneinfo import ZoneInfo

    class Offset(timedelta):
        changed = False

        def __ne__(self, other):
            return type(self).changed or timedelta.__ne__(self, other)

    class Label(str):
        pass

    zones = {
        "offset": _tz(Offset(0), "review"),
        "name": _tz(timedelta(0), Label("review")),
        "zoneinfo": ZoneInfo("UTC"),
    }
    for zone in zones.values():
        zoned = {**record, "available_at": record["available_at"].replace(tzinfo=zone)}
        zoned_records = {**kwargs["resolver"].records, sha: zoned}
        zoned_warm = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records=zoned_records))
        zoned_fresh = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(records=zoned_records))
        with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
            zoned_warm._evidence.resolve(sha)
        Offset.changed = True
        for source in (zoned_warm, zoned_fresh):
            with pytest.raises(si.ProspectiveSourceIntegrityError, match="isolated copy"):
                source._evidence.resolve(sha)
        Offset.changed = False
    # exact zones of exact offsets and names are held as they are
    for zone in (UTC, _tz(timedelta(0), "review")):
        kept = _chain_source(chain_world, resolver=si.PersistedEvidenceResolver(
            records={**kwargs["resolver"].records, sha: {**record, "available_at": record["available_at"].replace(tzinfo=zone)}}))
        assert kept._evidence.resolve(sha)["available_at"].tzinfo is zone


def test_the_chain_source_reads_only_fixed_stores_its_own_evidence_rederives(chain_world, daily_perp_world, monkeypatch) -> None:
    """S3N1-1: each fixed store (reference sessions, Bitstamp's daily sessions, liquidation
    days) is read only once its derivations re-derive, at their own origins, from the source's
    own evidence; a store fixed against other evidence never reaches a decision. S3N1-3: the
    source binds both reference roles."""

    from btc_predictor.research import prospective_source_integrity as si

    def short_of(world):
        kwargs = dict(world["kwargs"])
        records = dict(kwargs["resolver"].records)
        dropped = next(
            sha for sha, record in records.items()
            if record.get("provider") == "bitstamp" and DAY_START <= record.get("observation_time") < DAY_START + DAY
        )
        del records[dropped]
        return {**kwargs, "resolver": si.PersistedEvidenceResolver(records=records)}

    starts = [DAY_START - DAY + k * DAY for k in range(3)]
    short = short_of(chain_world)
    daily = [R.derive_reference_sessions(IDENTITIES, timeframe="1d", session_start=start, **short) for start in starts]
    other_sessions = {tf: R.fix_reference_sessions(daily if tf == "1d" else [], IDENTITIES, timeframe=tf, **short) for tf in ("1d", "1w", "1mo")}
    genuine = _chain_source(chain_world)
    assert genuine.daily_inputs(CHAIN_HEAD, CONTROL)[0].daily  # the genuine store re-derives
    with pytest.raises(X.ChronologyRefused, match="fixed reference derivation does not re-derive"):
        _chain_source(chain_world, sessions=other_sessions).daily_inputs(CHAIN_HEAD, CONTROL)
    with pytest.raises(X.ChronologyRefused, match="fixed reference derivation does not re-derive"):
        X.run_track_chronology(role=CONTROL, genesis_cutoff=CHAIN_GENESIS, last_decision=CHAIN_HEAD,
                               inputs=_chain_source(chain_world, sessions=other_sessions), config=F.CONFIG)
    short_perp = short_of(daily_perp_world)
    other_bitstamp = B.fix_session_bars(
        [B.derive_session_bars(timeframe="1d", session_start=start, **short_perp) for start in starts], timeframe="1d", **short_perp
    )
    assert _chain_source(daily_perp_world, bitstamp_daily=daily_perp_world["bitstamp_daily"])._bitstamp_daily(CHAIN_HEAD)
    with pytest.raises(X.ChronologyRefused, match="fixed bitstamp derivation does not re-derive"):
        _chain_source(daily_perp_world, bitstamp_daily=other_bitstamp)._bitstamp_daily(CHAIN_HEAD)
    # the liquidation days (this world holds no liquidation evidence, so stage 2's own verifier
    # is observed): every day the percentile reads re-derives from the source's evidence, once
    seen: list[tuple[str, Any]] = []
    real_verify = Q.verify_liquidation_day

    def spy(record, **evidence):
        seen.append((record["date"], evidence["resolver"]))
        return real_verify(record, **evidence)

    monkeypatch.setattr(Q, "verify_liquidation_day", spy)
    bound = _chain_source(chain_world)
    assert bound._liquidation_percentile(CHAIN_HEAD)["decision_time"] == C._iso(CHAIN_HEAD)
    visible = [record["date"] for record in chain_world["liquidation"].records if Q._check_day(record)[2] <= CHAIN_HEAD]
    assert sorted(date for date, _ in seen) == sorted(visible) and all(resolver is bound._evidence for _, resolver in seen)
    bound._liquidation_percentile(CHAIN_HEAD)
    assert len(seen) == len(visible)  # each day re-derives once

    def refuse(record, **evidence):
        raise C.CaptureRefused("a liquidation day does not reproduce at its origin")

    monkeypatch.setattr(Q, "verify_liquidation_day", refuse)
    with pytest.raises(X.ChronologyRefused, match="fixed liquidation derivation does not re-derive"):
        _chain_source(chain_world)._liquidation_percentile(CHAIN_HEAD)
    # S3N1-3: one reference role alone is refused at construction, typed
    control_only = tuple(identity for identity in IDENTITIES if identity.role == CONTROL)
    with pytest.raises(X.ChronologyRefused, match="exactly the reference roles"):
        X.ChainInputSource(control_only, sessions=chain_world["fixed"](control_only), liquidation_days=chain_world["liquidation"],
                           **chain_world["kwargs"])


def test_a_chronology_from_other_engine_bars_refuses_against_the_chain(chain_world) -> None:
    """S3-2: the engine bars come from the receipt-bound source, so an omitted bar is a different chronology."""

    genuine = _chain_source(chain_world)

    class Dropping(X.ChainInputSource):
        def engine_bars(self, role, *, genesis_cutoff, last_decision):
            bars = super().engine_bars(role, genesis_cutoff=genesis_cutoff, last_decision=last_decision)
            return tuple(bar for bar in bars if bar.timestamp != DAY_START + 5 * HOUR)

    dropping = Dropping(IDENTITIES, sessions=chain_world["sessions"], liquidation_days=chain_world["liquidation"],
                        **chain_world["kwargs"])
    last = DAY_START + DAY + DELAY
    alternate = X.run_track_chronology(role=CONTROL, genesis_cutoff=CHAIN_GENESIS, last_decision=last, inputs=dropping, config=F.CONFIG)
    with pytest.raises(X.ChronologyRefused, match="differs from the recomputation"):
        X.verify_track_chronology(alternate.entries, role=CONTROL, genesis_cutoff=CHAIN_GENESIS, last_decision=last, inputs=genuine,
                                  config=F.CONFIG)
    verified = X.verify_track_chronology(
        X.run_track_chronology(role=CONTROL, genesis_cutoff=CHAIN_GENESIS, last_decision=last, inputs=genuine, config=F.CONFIG).entries,
        role=CONTROL, genesis_cutoff=CHAIN_GENESIS, last_decision=last, inputs=genuine, config=F.CONFIG,
    )
    assert verified.head_sha256 != alternate.head_sha256


def test_fixed_reference_stores_must_belong_to_the_sources_identities(chain_world) -> None:
    """S3-3: a store derived with the roles' providers swapped is refused."""

    swapped = (R.synthetic_single_provider(CONTROL, "coinbase"), R.synthetic_single_provider(CANDIDATE, "bitstamp"))
    with pytest.raises(X.ChronologyRefused, match="other reference identities"):
        _chain_source(chain_world, sessions=chain_world["fixed"](swapped))
    record = R.read_fixed_reference_sessions(chain_world["sessions"]["1d"], decision_time=CHAIN_HEAD, chain=chain_world["kwargs"]["chain"])
    with pytest.raises(R.ReferenceRefused, match="another"):
        R.session_bars(record, swapped[0])


def test_a_retained_timezone_cannot_move_a_shared_timestamp(market) -> None:
    """S3R2-2: every timestamp is held on the immutable UTC singleton."""

    import datetime as dt

    class Movable(dt.tzinfo):
        def __init__(self):
            self.offset = dt.timedelta(0)

        def utcoffset(self, when):
            return self.offset

        def dst(self, when):
            return dt.timedelta(0)

    zone = Movable()
    hour = (T0 - DELAY - 3 * HOUR).replace(tzinfo=zone)
    shared = market.shared(T0, bitstamp_hourly_volume=((hour, Decimal("5")),))
    digest = shared.sha256
    zone.offset = dt.timedelta(hours=1)
    ((held, value),) = shared.bitstamp_hourly_volume
    assert held.tzinfo is UTC and held == T0 - DELAY - 3 * HOUR and value == Decimal("5")
    assert shared.as_record()["record_sha256"] == digest


def test_shared_inputs_cannot_change_under_their_digest(market) -> None:
    """S3-4: every family is held immutably, and stage 2's mapping as canonical text."""

    liquidation = dict(market.liquidation(T0))
    shared = market.shared(T0, liquidation_percentile=liquidation, funding_rates=list(market.funding[:3]))
    digest = shared.sha256
    liquidation["liquidation_percentile"] = "99"
    copy_ = shared.liquidation_record
    copy_["liquidation_percentile"] = "1"
    assert shared.liquidation_record == market.liquidation(T0) and isinstance(shared.liquidation_percentile, str)
    assert isinstance(shared.funding_rates, tuple) and shared.as_record()["record_sha256"] == digest
    with pytest.raises(dataclasses.FrozenInstanceError):
        shared.liquidation_percentile = "{}"
    with pytest.raises(M.CompositionRefused, match="FundingRate records only"):
        market.shared(T0, funding_rates=(object(),))
    # S3R1-3: an exact-type owner record built with a list is held with a tuple
    days = market.etf_days(T0)
    codes = list(days[0].five_day.reason_codes)
    listed = dataclasses.replace(days[0], five_day=dataclasses.replace(days[0].five_day, reason_codes=codes))
    held = market.shared(T0, etf_days=(listed, *days[1:]))
    digest = held.sha256
    codes.append("ETF_FLOW_INPUT_MISSING")
    assert isinstance(held.etf_days[0].five_day.reason_codes, tuple) and "ETF_FLOW_INPUT_MISSING" not in held.etf_days[0].five_day.reason_codes
    assert held.as_record()["record_sha256"] == digest
    with pytest.raises(M.CompositionRefused, match="can change under its digest"):
        market.shared(T0, etf_days=(dataclasses.replace(days[0], five_day=dataclasses.replace(days[0].five_day, reason_codes={"x": 1})),))


def _perp(timeframe, stamp):
    from btc_predictor.data import PerpVolume

    return PerpVolume(observation_time=stamp, exchange="binance", symbol="BTCUSDT", timeframe=timeframe, volume=Decimal("10"),
                      volume_unit="BTC", notional_usd=Decimal("650000"), provider="binance", source="fixture",
                      available_at=stamp + HOUR, ingested_at=stamp + HOUR)


def test_q44_the_plan_fixes_one_perp_timeframe_and_daily_takes_bitstamps_daily_sessions(chain_world, daily_perp_world) -> None:
    """S3R1-4: the plan's one perp-volume timeframe fixes SPOT_DOMINANCE's cadence for the evaluation."""

    world = daily_perp_world
    with pytest.raises(X.ChronologyRefused, match="fixed daily sessions"):
        _chain_source(world)  # a daily plan needs Bitstamp's daily sessions at construction
    source = _chain_source(world, bitstamp_daily=world["bitstamp_daily"])
    _, shared = source.daily_inputs(CHAIN_HEAD, CONTROL)
    assert [(bar.timeframe, bar.timestamp, bar.provider) for bar in shared.spot_bars] == [("1d", DAY_START, "bitstamp"), ("1d", DAY_START + DAY, "bitstamp")]
    # stage 4a: the perp rows come from the captured evidence through the census; the 1h row the
    # 1d plan does not name never reaches the inputs, and its census audits it out of scope
    assert shared.perp_volumes == (_perp("1d", DAY_START),)
    census = source._stage4_families(CHAIN_HEAD)["selections"][C.FAMILY_PERP_VOLUME].census
    hourly = _perp_capture("1h", DAY_START)[1]["record_sha256"]
    assert hourly in census.out_of_scope_attempts and hourly not in census.selected_native_sha256s
    uncaptured = _build_world(_perp_plan("1d"))  # no perp row captured at all: still the plan's cadence
    quiet = _chain_source(uncaptured, bitstamp_daily=uncaptured["bitstamp_daily"])
    _, quiet_shared = quiet.daily_inputs(CHAIN_HEAD, CONTROL)
    assert quiet_shared.perp_volumes == () and {bar.timeframe for bar in quiet_shared.spot_bars} == {"1d"}
    # a plan naming no perp entry reads none, whatever is captured (chain_world has no perp row)
    assert _chain_source(chain_world).daily_inputs(CHAIN_HEAD, CONTROL)[1].perp_volumes == ()
    mixed = _perp_plan("1h", "1d")
    with pytest.raises(X.ChronologyRefused, match="several perp-volume timeframes"):
        _chain_source(chain_world, plan=mixed, chain=_chain_for(mixed, {}, genesis=CHAIN_GENESIS, head=CHAIN_HEAD))
    # S3R2-3: the plan must be the chain's, and the source keeps its own copy
    with pytest.raises(X.ChronologyRefused, match="not the plan its receipt chain binds"):
        _chain_source(world, plan=_perp_plan("1h"), bitstamp_daily=world["bitstamp_daily"])
    held = _chain_source(world, bitstamp_daily=world["bitstamp_daily"])
    copy_ = held.plan
    copy_["entries"] = []
    assert held.plan == C.validate_capture_plan(world["kwargs"]["plan"]) and held.perp_timeframe == "1d"
    with pytest.raises(M.CompositionRefused, match="mix timeframes"):
        M.SharedInputs(decision_time=CHAIN_HEAD, perp_volumes=(_perp("1d", DAY_START), _perp("1h", DAY_START)),
                       reference_available=((CONTROL, True), (CANDIDATE, True)))


def test_a_registered_authorized_builder_binds_at_use_and_its_output_is_checked(chain_world) -> None:
    """S3-6: R1 freezes the interface; another builder binds through its own registry."""

    @dataclasses.dataclass(frozen=True)
    class Midpoint:
        name: str = "TEST_TWO_PROVIDER_MIDPOINT_V1"
        synthetic: bool = False
        forge: bool = False

        def validate_settings(self, settings, planned_providers):
            assert set(settings["providers"]) <= planned_providers

        def build(self, settings, hour, provider_records):
            chosen = sorted((r for r in provider_records if r["provider"] in settings["providers"]), key=lambda r: r["provider"])
            if len(chosen) != 2:
                return None
            mid = {f: (chosen[0][f] + chosen[1][f]) / 2 for f in ("open", "high", "low", "close")}
            sources = [r["record_sha256"] for r in chosen]
            return {**mid, "source_native_sha256s": ["0" * 64] if self.forge else sources}

        def contract(self):
            return {"builder": self.name, "rule": "the mean of two providers' prices", "forge": self.forge}

    registry = R.builder_registry([Midpoint()])
    identity = R.ReferenceIdentity(CONTROL, Midpoint.name, json.dumps({"providers": ["bitstamp", "coinbase"]}, sort_keys=True),
                                   registry.contract_sha256(Midpoint.name))
    kwargs = chain_world["kwargs"]
    built = R.reference_hours((identity,), cutoff=CHAIN_HEAD, first_hour=DAY_START, hour_count=2, registry=registry, **kwargs)
    hour = built.by_role[CONTROL][DAY_START]
    assert hour["identity_sha256"] == identity.identity_sha256 and len(hour["source_native_sha256s"]) == 2
    with pytest.raises(R.ReferenceRefused, match="no builder"):
        R.reference_hours((identity,), cutoff=CHAIN_HEAD, first_hour=DAY_START, hour_count=1, **kwargs)
    forging = R.builder_registry([Midpoint(forge=True)])
    with pytest.raises(R.ReferenceRefused, match="another contract"):
        R.reference_hours((identity,), cutoff=CHAIN_HEAD, first_hour=DAY_START, hour_count=1, registry=forging, **kwargs)
    forged = R.ReferenceIdentity(CONTROL, Midpoint.name, identity.settings_json, forging.contract_sha256(Midpoint.name))
    with pytest.raises(R.ReferenceRefused, match="cites only selected"):
        R.reference_hours((forged,), cutoff=CHAIN_HEAD, first_hour=DAY_START, hour_count=1, registry=forging, **kwargs)
    with pytest.raises(R.ReferenceRefused, match="only from builder_registry"):
        R.BuilderRegistry(())
    with pytest.raises(R.ReferenceRefused, match="frozen dataclass"):
        R.builder_registry([type("Loose", (), {"name": "X", "synthetic": False, "validate_settings": None})()])


def test_the_builder_digest_keeps_each_values_type() -> None:
    """S3R2-1: Decimal("1") and "1" never share a digest."""

    @dataclasses.dataclass(frozen=True)
    class Typed:
        name: str = "TEST_TYPED_V1"
        synthetic: bool = False
        factor: list = dataclasses.field(default_factory=lambda: [Decimal("1")])

        def validate_settings(self, settings, planned_providers):
            return None

        def build(self, settings, hour, provider_records):
            return None

        def contract(self):
            return {"builder": self.name, "factor": list(self.factor)}

    numeric, textual = Typed(), Typed(factor=["1"])
    assert R._builder_digest(numeric) != R._builder_digest(textual)
    registry = R.builder_registry([numeric])
    digest = registry.contract_sha256(Typed.name)
    numeric.factor[0] = "1"
    with pytest.raises(R.ReferenceRefused, match="no longer matches"):
        registry.resolve(Typed.name, digest)
    assert R._typed([1, 1.0, True, None]) == ["list", [["int", 1], ["float", "3ff0000000000000"], ["bool", True], ["None", None]]]
    # S3R4-1: a NaN's sign and a datetime's fold are kept
    assert R._typed(float("nan")) != R._typed(-float("nan"))
    assert R._typed(datetime(2025, 1, 1, tzinfo=UTC)) != R._typed(datetime(2025, 1, 1, tzinfo=UTC, fold=1))
    # S3R3-1: a mapping's order is kept, and a timestamp must already be UTC
    assert R._typed({"bitstamp": 1, "coinbase": 2}) != R._typed({"coinbase": 2, "bitstamp": 1})
    from datetime import timezone as tz

    assert R._typed(datetime(2025, 1, 1, tzinfo=UTC))[0] == "datetime"
    with pytest.raises(R.ReferenceRefused, match="held on UTC"):
        R._typed(datetime(2025, 1, 1, 2, tzinfo=tz(timedelta(hours=2))))


def test_a_builder_cannot_change_after_registration_or_alter_its_evidence(chain_world) -> None:
    """S3R1-1 and S3R1-2."""

    @dataclasses.dataclass(frozen=True)
    class Scaled:
        name: str = "TEST_SCALED_PASS_THROUGH_V1"
        synthetic: bool = False
        factor: list = dataclasses.field(default_factory=lambda: [1])
        rewrite: bool = False
        bad_sources: bool = False

        def validate_settings(self, settings, planned_providers):
            return None

        def build(self, settings, hour, provider_records):
            (record,) = [r for r in provider_records if r["provider"] == "bitstamp"]
            if self.rewrite:
                for item in provider_records:  # tries to move the evidence it is checked against
                    item["available_at"] = item["available_at"] - 10 * timedelta(minutes=1)
            sources = [[record["record_sha256"]]] if self.bad_sources else [record["record_sha256"]]
            return {**{f: record[f] * self.factor[0] for f in ("open", "high", "low", "close")}, "source_native_sha256s": sources}

        def contract(self):
            return {"builder": self.name, "factor": list(self.factor)}

    kwargs = chain_world["kwargs"]
    builder = Scaled()
    registry = R.builder_registry([builder])
    identity = R.ReferenceIdentity(CONTROL, Scaled.name, "{}", registry.contract_sha256(Scaled.name))
    first = R.reference_hours((identity,), cutoff=CHAIN_HEAD, first_hour=DAY_START, hour_count=1, registry=registry, **kwargs)
    assert first.by_role[CONTROL][DAY_START] is not None
    builder.factor[0] = 2  # a frozen dataclass's list mutated in place
    with pytest.raises(R.ReferenceRefused, match="no longer matches its registered contract"):
        R.reference_hours((identity,), cutoff=CHAIN_HEAD, first_hour=DAY_START, hour_count=1, registry=registry, **kwargs)
    rewriting = R.builder_registry([Scaled(rewrite=True)])
    rewritten = R.ReferenceIdentity(CONTROL, Scaled.name, "{}", rewriting.contract_sha256(Scaled.name))
    hour = R.reference_hours((rewritten,), cutoff=CHAIN_HEAD, first_hour=DAY_START, hour_count=1, registry=rewriting, **kwargs)
    record = hour.by_role[CONTROL][DAY_START]
    (source,) = [r for r in hour.census.scope.outputs if r["record_sha256"] == record["source_native_sha256s"][0]]
    assert record["observed_available_at"] == C._iso(source["available_at"])  # the census's own record, untouched
    malformed = R.builder_registry([Scaled(bad_sources=True)])
    bad = R.ReferenceIdentity(CONTROL, Scaled.name, "{}", malformed.contract_sha256(Scaled.name))
    with pytest.raises(R.ReferenceRefused, match="cites only selected"):
        R.reference_hours((bad,), cutoff=CHAIN_HEAD, first_hour=DAY_START, hour_count=1, registry=malformed, **kwargs)


def test_q41_never_admits_a_short_history() -> None:
    """S3-5: the owner's own history insufficiency is not a missing ratio."""

    from btc_predictor.features.setup import BullishResetInput, detect_bullish_reset

    reset = detect_bullish_reset(
        BullishResetInput(regime_score=Decimal(60), trend_score=Decimal(60), correction_from_local_high_fraction=Decimal("0.1"),
                          funding_health_history=(Decimal(50),), oi_health_history=(Decimal(50),) * 6,
                          flow_accel_history=(Decimal("0.01"),) * 6, structure_score=Decimal(70), entry_trigger_confirmed=True,
                          entry_conviction_score=Decimal(85), risk_reward=None),
        requirements=F.CONFIG.setup_requirements.bullish_reset,
    )
    assert "BULLISH_RESET_FUNDING_HEALTH_HISTORY_INSUFFICIENT" in reset.reason_codes
    assert M.detector_missing_inputs(reset) == ("risk_reward",)
    assert not M.detector_evaluable(reset, ratio_resolved=True)


def derive_call_sites(module) -> tuple:
    """Every call expression in the module, in source order (S3R5-2, S3R6-3, S3R7-2),
    with its complete argument binding. Where the callee resolves (an owner the module
    imports from btc_predictor; a function or class the module defines, its constructor
    included; a method called on ``self``, on ``self.run_`` or on a just-constructed
    instance) each parameter is named, with the exact expression passed or
    ``<default>``. Every other call, or one with ``*``/``**`` arguments, is named by its
    callee expression, with its arguments by position (``#0``, ``#1``, ...), by keyword,
    and as ``*``/``**``."""

    import ast
    import inspect

    tree = ast.parse(open(module.__file__).read())
    owners = {
        alias.asname or alias.name
        for node in tree.body
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("btc_predictor")
        for alias in node.names
    }
    functions = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
    classes = {node.name: getattr(module, node.name) for node in tree.body if isinstance(node, ast.ClassDef)}

    def parameters(target):
        if isinstance(target, type) and dataclasses.is_dataclass(target):
            return [f.name for f in dataclasses.fields(target) if f.init]
        try:
            names = list(inspect.signature(target).parameters)
        except (TypeError, ValueError):
            return None
        return names

    def method(cls, name):
        found = inspect.getattr_static(cls, name, None)
        if isinstance(found, (staticmethod, classmethod)):
            return None
        return found if inspect.isfunction(found) else None

    def resolve(func, enclosing):
        if isinstance(func, ast.Name) and func.id in owners:
            target = getattr(module, func.id)
            return (target.__name__ if isinstance(target, type) else func.id), parameters(target)
        if isinstance(func, ast.Name) and func.id in functions:
            return func.id, parameters(getattr(module, func.id))
        if isinstance(func, ast.Name) and func.id in classes:
            return func.id, parameters(classes[func.id])
        if isinstance(func, ast.Attribute):
            owner = None
            if isinstance(func.value, ast.Name) and func.value.id == "self" and enclosing in classes:
                owner = enclosing
            elif (isinstance(func.value, ast.Attribute) and isinstance(func.value.value, ast.Name)
                  and func.value.value.id == "self" and func.value.attr == "run_"):
                owner = "_DailyRun"
            elif isinstance(func.value, ast.Call) and isinstance(func.value.func, ast.Name) and func.value.func.id in classes:
                owner = func.value.func.id
            if owner is not None:
                found = method(classes[owner], func.attr)
                if found is not None:
                    return f"{owner}.{func.attr}", list(inspect.signature(found).parameters)[1:]
        return None

    sites = []

    def visit(node, enclosing):
        for child in ast.iter_child_nodes(node):
            inner = child.name if isinstance(child, ast.ClassDef) else enclosing
            if isinstance(child, ast.Call):
                resolved = resolve(child.func, enclosing)
                unpacked = any(isinstance(a, ast.Starred) for a in child.args) or any(k.arg is None for k in child.keywords)
                if resolved is not None and resolved[1] is not None and not unpacked and len(child.args) <= len(resolved[1]):
                    key, params = resolved
                    given = {params[i]: ast.unparse(a) for i, a in enumerate(child.args)}
                    given.update({k.arg: ast.unparse(k.value) for k in child.keywords})
                    binding = tuple((p, given.get(p, "<default>")) for p in params)
                    binding += tuple((k, v) for k, v in given.items() if k not in params)
                else:
                    key = ast.unparse(child.func)
                    binding = tuple(
                        ("*", ast.unparse(a.value)) if isinstance(a, ast.Starred) else (f"#{i}", ast.unparse(a))
                        for i, a in enumerate(child.args)
                    ) + tuple(("**" if k.arg is None else k.arg, ast.unparse(k.value)) for k in child.keywords)
                sites.append(((child.lineno, child.col_offset), (key, binding)))
            visit(child, inner)

    visit(tree, None)
    return tuple(site for _, site in sorted(sites))


def test_the_contract_states_q43s_order_and_every_owner_inputs_producer() -> None:
    from btc_predictor.features import entry, flow, hold, positioning, regime, setup, trend, volatility
    from btc_predictor.features.add import AddScoreInput
    from btc_predictor.signals.hard_veto import HardVetoInput

    inputs = (trend.TrendScoreInput, flow.FlowScoreInput, positioning.PositioningScoreInput, volatility.OrderlinessScoreInput,
              volatility.VolatilityScoreInput, regime.RegimeScoreInput, regime.RegimeSmoothingInput, volatility.StressFlagInput,
              positioning.CrowdingFlagInput, volatility.CapitulationFlagInput, volatility.EuphoriaFlagInput, entry.EntryConvictionInput,
              setup.BullTrendContinuationInput, setup.BullishResetInput, setup.CapitulationReversalInput, setup.BearishDistributionInput,
              HardVetoInput, hold.HoldScoreInput, AddScoreInput)
    missing = [f"{cls.__name__}.{f.name}" for cls in inputs for f in dataclasses.fields(cls) if f"{cls.__name__}.{f.name}" not in M.PRODUCERS]
    assert missing == []
    import ast
    import inspect

    # S3R2-5: the inventory is the calls the composition actually makes, read from its source
    tree = ast.parse(open(M.__file__).read())
    owners = {
        alias.asname or alias.name
        for node in tree.body
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("btc_predictor")
        for alias in node.names
    }
    called = {node.func.id for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in owners}
    assert {"calculate_stress_flag", "calculate_regime_score", "validate_ohlcv_quality", "exit_rules_for_position"} <= called
    missing = []
    for name in sorted(called):
        owner = getattr(M, name)
        if isinstance(owner, type) and dataclasses.is_dataclass(owner):
            keys = [f"{owner.__name__}.{f.name}" for f in dataclasses.fields(owner)]
        else:
            keys = [f"{name}.{p}" for p in inspect.signature(owner).parameters]
        missing.extend(key for key in keys if key not in M.PRODUCERS)
    assert missing == []
    # S3R3-4: no owner call forwards **fields unseen, and each entry agrees with the calls:
    # an argument some call passes is never described as the owner's default alone, and
    # one no call passes says it is left at the default (or absent, None)
    passed: dict[str, set[str]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in called:
            assert all(keyword.arg is not None for keyword in node.keywords), f"{node.func.id} is called with **"
            owner = getattr(M, node.func.id)
            name = owner.__name__ if isinstance(owner, type) else node.func.id
            params = [f.name for f in dataclasses.fields(owner)] if isinstance(owner, type) else list(inspect.signature(owner).parameters)
            passed.setdefault(name, set()).update(params[: len(node.args)])
            passed[name].update(keyword.arg for keyword in node.keywords)
    # S3R4-3, S3R5-2, S3R6-3: every call site's complete binding is re-derived from the source
    assert M.CALL_SITES == derive_call_sites(M)
    assert M.composition_contract()["call_sites"] == [[callee, [list(pair) for pair in arguments]] for callee, arguments in M.CALL_SITES]
    # dropping the hold's level strength, or the projected tranche, at one site changes the contract
    assert ("_DailyRun._structure_score", (("stop_price", "stop_price"), ("strength", "strength"))) in M.CALL_SITES
    assert any(callee == "_ManagementRun._risk_at_stop" and "projected_add" in arguments[0][1] for callee, arguments in M.CALL_SITES)
    # every call expression is a site: the constructors that bind each run's inputs included (S3R7-2)
    import ast as _ast

    assert len(M.CALL_SITES) == sum(isinstance(node, _ast.Call) for node in _ast.walk(tree))
    assert ("_DailyRun", (("track", "track"), ("shared", "shared"), ("state", "state"), ("config", "config"), ("rv20_cache", "rv20_cache"))) in M.CALL_SITES
    assert any(callee == "_ManagementRun" for callee, _ in M.CALL_SITES)
    wrong = []
    for key, text in M.PRODUCERS.items():
        owner, _, param = key.partition(".")
        if owner not in passed:
            continue
        if param in passed[owner] and text == "the owner's default":
            wrong.append(key)
        if param not in passed[owner] and "default" not in text and not text.startswith("None"):
            wrong.append(key)
    assert wrong == []
    assert all(f"permission.{name}" in M.PRODUCERS for name in M.TRADE_ELIGIBILITY_INPUTS)
    contract = M.composition_contract()
    assert contract["producers"] == dict(sorted(M.PRODUCERS.items()))
    order = contract["order"]
    position = {step.split(":")[0]: index for index, step in enumerate(order)}
    assert position["geometry"] < position["structure"] < position["entry conviction and its bucket"] < position["detectors"]
    assert "no-chase, the hard veto, the data-quality gate" in order[position["gates"]]


@pytest.mark.parametrize("case", ["only_at_t_minus_14", "run_from_t_minus_15", "unknown_before_run", "stale_only"])
def test_the_capitulation_cases_reach_the_setup_comparison_and_eligibility(market, case) -> None:
    """S3-10, R8-3: each episode case through the detector vector and permission."""

    known = {T0 - k * DAY: False for k in range(1, 30)}
    flags, expected = {
        "only_at_t_minus_14": ({**known, T0 - 14 * DAY: True}, (True, T0 - 14 * DAY, True)),
        "run_from_t_minus_15": ({**known, T0 - 15 * DAY: True, T0 - 14 * DAY: True}, (True, T0 - 15 * DAY, True)),
        "unknown_before_run": ({**known, T0 - 13 * DAY: True, T0 - 14 * DAY: None}, (True, None, False)),
        "stale_only": ({**known, T0 - 15 * DAY: True}, (False, None, True)),
    }[case]
    decision = M.compose_daily_decision(market.track(CONTROL, T0), market.shared(T0), _warm_state(capitulation_flags=flags), config=F.CONFIG)
    item = decision.record["setups"][CAPITULATION_REVERSAL_SETUP]
    inputs = item["record"]["inputs"]
    flagged, start, evaluable = expected
    assert inputs["capitulation_flagged"] is flagged
    assert inputs["capitulation_detected_at"] == (start.isoformat() if start is not None else None)
    assert item["evaluable"] is evaluable and item["state"] == M.NOT_DETECTED
    permission = decision.record["permission"]
    if evaluable:
        assert permission["state"] == M.PERMITTED  # the Bull Trend Continuation entry stands
    else:
        assert permission["state"] == M.NOT_COMPARABLE and "setup_eligibility" in permission["unresolved"]


def _fresh_higher_low(monkeypatch, *, price_of, timestamp_of=None):
    """Stub one upstream owner output to reach a branch: the real higher-low trigger runs,
    and only its trigger state, time and point are set (wrapping, never replacing it)."""

    real = M.evaluate_higher_low_trigger

    def fresh(source, bars, *, as_of, **kwargs):
        result = real(source, bars, as_of=as_of, **kwargs)
        point = price_of(as_of)
        if point is None:
            return result
        stamp = timestamp_of(as_of) if timestamp_of else as_of - DELAY - DAY
        return dataclasses.replace(result, triggered=True, complete=True, detected_at=as_of, higher_low_price=point,
                                   higher_low_timestamp=stamp, higher_low_detected_at=as_of,
                                   reason_codes=("HIGHER_LOW_TRIGGERED",))

    monkeypatch.setattr(M, "evaluate_higher_low_trigger", fresh)


@pytest.mark.parametrize("case", ["boundary", "stale_run"])
def test_a_capitulation_detects_at_fourteen_days_and_a_fifteen_day_run_is_stale(market, monkeypatch, case) -> None:
    """S3R1-8, R8-3: the only flag at t - 14 days with a fresh confirmation at t detects,
    and Q8 makes it conflict with the detected Bull Trend Continuation; a run from t - 15
    through t - 14 starts at t - 15, is too stale, and the bull-trend entry stands."""

    _fresh_higher_low(monkeypatch, price_of=lambda as_of: Decimal("50000"))
    real_reward = M.reward_risk_for_stop

    def with_target(stop, **kwargs):
        result = real_reward(stop, **kwargs)
        if kwargs["setup"] == CAPITULATION_REVERSAL_SETUP and result.complete:
            return dataclasses.replace(result, reward_risk=Decimal("3"), passes=True)  # reach the detector's R/R gate
        return result

    monkeypatch.setattr(M, "reward_risk_for_stop", with_target)
    known = {T0 - k * DAY: False for k in range(1, 30)}
    flags = {**known, T0 - 14 * DAY: True} if case == "boundary" else {**known, T0 - 15 * DAY: True, T0 - 14 * DAY: True}
    decision = M.compose_daily_decision(market.track(CONTROL, T0), market.shared(T0), _warm_state(capitulation_flags=flags), config=F.CONFIG)
    record = decision.record
    item = record["setups"][CAPITULATION_REVERSAL_SETUP]
    assert item["record"]["inputs"]["confirmation_triggered"] is True and item["record"]["inputs"]["confirmation_at"] == T0.isoformat()
    assert item["evaluable"] is True and record["setups"][BULL_TREND_CONTINUATION_SETUP]["state"] == M.DETECTED
    if case == "boundary":
        assert item["state"] == M.DETECTED and item["record"]["confirmation_lag_days"] == "14"
        assert record["selection"]["conflict"] is True and record["selection"]["selected"] is None
        assert record["permission"]["state"] == M.NOT_PERMITTED
        assert record["envelope"]["elements"][0]["reason_codes"] == [M.REASON_SETUP_GEOMETRY_CONFLICT] and decision.intent is None
    else:
        assert item["state"] == M.NOT_DETECTED and "CAPITULATION_REVERSAL_CONFIRMATION_TOO_STALE" in item["record"]["reason_codes"]
        assert record["selection"]["selected"] == BULL_TREND_CONTINUATION_SETUP
        assert record["permission"]["state"] == M.PERMITTED and decision.intent.action == "ARM_ENTRY"


def test_the_composed_trail_and_its_add_run_through_the_engine(market, monkeypatch) -> None:
    """S3R1-8: the real management composition emits STOP_MOVE with its ADD pending, and the
    engine applies both on Q42's clock. Stubbed to reach the branch: a fresh higher low between
    the stop and the price, the trim owner's signal cleared, and the add score's inputs raised;
    every other owner, the add requirements and the engine are real."""

    day = T0 + DAY
    real_read = M._DailyRun.latest_higher_low

    def fresh(self):
        result = real_read(self)
        lifecycle = self.state.lifecycle
        if self.t != day or result is None or lifecycle.quantity <= 0:
            return result
        return dataclasses.replace(result, triggered=True, complete=True, detected_at=self.t,
                                   higher_low_price=(lifecycle.stop_price + self.price) / 2,
                                   higher_low_timestamp=day - DELAY - 12 * HOUR, higher_low_detected_at=self.t,
                                   reason_codes=("HIGHER_LOW_TRIGGERED",))

    monkeypatch.setattr(M._DailyRun, "latest_higher_low", fresh)
    real_trim = M.trim_rules_from_results
    monkeypatch.setattr(M, "trim_rules_from_results", lambda **kwargs: dataclasses.replace(real_trim(**kwargs), signal=False))
    real_add = M.calculate_add_score
    high = Decimal("95")
    monkeypatch.setattr(M, "calculate_add_score", lambda inputs, **kwargs: real_add(
        M.AddScoreInput(new_structure_score=high, flow_score=high, positioning_score=high, momentum_score=high,
                        risk_improvement_score=high), **kwargs))
    chronology = _run(market, last=day + 5 * HOUR)
    decided = _entry(chronology, day)
    elements = [(item["action"], item["state"]) for item in decided["decision"]["envelope"]["elements"]]
    assert elements == [("STOP_MOVE", M.ELEMENT_EMITTED), ("ADD", M.ELEMENT_PENDING_TRAIL)]
    # S3N1-2: the pending ADD keeps the add-requirements owner's codes, then R1's own
    add_element = decided["decision"]["envelope"]["elements"][1]
    requirement_codes = decided["decision"]["management"]["owner_results"]["add_requirements"]["reason_codes"]
    assert requirement_codes and add_element["reason_codes"] == [*requirement_codes, M.REASON_ADD_PENDING_TRAIL]
    assert decided["decided_intent"]["action"] == "TRAIL" and decided["decision"]["management"]["add"]["outcome"] == M.ELEMENT_PENDING_TRAIL
    assert _entry(chronology, day + HOUR)["handoff"]["outcome"] == X.HANDOFF_HANDED
    trail_slot = _entry(chronology, day + 2 * HOUR)
    assert any(e["event_type"] == "TRAILING_STOP" and e["status"] == "APPLIED" for e in trail_slot["events"])
    assert trail_slot["followup"]["outcome"] == M.FOLLOWUP_ADD_EMITTED
    (fill,) = [e for e in _entry(chronology, day + 4 * HOUR)["events"] if e["event_type"] == "ADD_EXECUTION"]
    assert fill["status"] == "EXECUTED"


def test_a_trail_then_its_add_run_through_the_engine_on_q42s_clock(market, monkeypatch) -> None:
    """S3-10, R4-3, Q42: TRAIL decided at 00:05, handed at 01:00, executed on the 01:00 bar;
    the ADD's risk rechecked at that bar's callback, handed at 03:00, executed on the 03:00 bar."""

    from btc_predictor.backtest.engine import BacktestIntent
    from btc_predictor.features.add import AddScoreInput, calculate_add_score, risk_improvement_component_score
    from btc_predictor.risk.buffer import volatility_buffer_for_invalidation
    from btc_predictor.risk.exposure import calculate_risk_at_stop
    from btc_predictor.risk.trailing import HIGHER_LOW, ConfirmedTrailingStructure, trail_stop_for_position
    from btc_predictor.risk.tranches import next_tranche_for_position
    from btc_predictor.signals.add_requirements import add_requirements_from_results

    real = M.compose_daily_decision
    day = T0 + DAY
    md = dict(F.CONFIG.run_metadata())

    def with_trail(track, shared, state, **kwargs):
        decision = real(track, shared, state, **kwargs)
        if track.decision_time != day:
            return decision
        lifecycle, price, nav = state.lifecycle, track.decision_bar.close, state.nav
        assert lifecycle.quantity > 0
        armed = next(iter(state.armed.values()))
        structure = ConfirmedTrailingStructure(
            structure_id="test:higher-low", source_feature_id="HIGHER_LOW_TRIGGER", direction="long", structure_type=HIGHER_LOW,
            price=(lifecycle.stop_price + price) / 2, level_timestamp=day - DAY, detected_at=day, config_metadata=md)
        buffer = volatility_buffer_for_invalidation({}, atr=Decimal("1"), atr_multiplier=F.CONFIG.stop_buffers.atr_multiplier,
                                                    atr_window=F.CONFIG.stop_buffers.atr_period, config_metadata=md)
        trail = trail_stop_for_position(lifecycle, structure=structure, buffer=buffer, current_price=price, as_of=day)
        assert trail.advanced

        def risk(tranches, stop):
            return calculate_risk_at_stop(tranches, stop_price=stop, nav=nav, direction="long", config=F.CONFIG, config_metadata=md)

        tranche = next_tranche_for_position(lifecycle, armed.position_size, entry_price=price, config=F.CONFIG, config_metadata=md)
        improvement = risk_improvement_component_score(current_risk=risk(lifecycle.tranches, lifecycle.stop_price).risk_at_stop,
                                                       proposed_risk=risk(lifecycle.tranches, trail.stop_price).risk_at_stop)
        score = calculate_add_score(AddScoreInput(new_structure_score=Decimal(95), flow_score=Decimal(95), positioning_score=Decimal(95),
                                                  momentum_score=Decimal(95), risk_improvement_score=improvement.score), strategy_config=F.CONFIG)
        projected = risk((*lifecycle.tranches, {"tranche_id": "projected_add", "quantity": tranche.allocation.quantity, "entry_price": price}),
                         trail.stop_price)
        requirements = add_requirements_from_results(
            lifecycle=lifecycle, current_price=price, add_score=score, risk_improvement=improvement, projected_risk_at_stop=projected,
            new_structural_confirmation=True, regime_supportive=True, flow_supportive=True, positioning_healthy=True, strategy_config=F.CONFIG)
        assert not requirements.blocked
        add = BacktestIntent(action="ADD", direction="long", requirements=requirements, source_id=f"r1:test:add:{day.isoformat()}")
        pending = M.PendingAdd(decision_time=day, intent=add, trail_eligible_bar=day - DELAY + HOUR, stop_price=trail.stop_price,
                               opened_at=lifecycle.opened_at, quantity=lifecycle.quantity, armed=armed)
        intent = BacktestIntent(action="TRAIL", direction="long", trailing_stop=trail, source_id=f"r1:test:trail:{day.isoformat()}")
        return dataclasses.replace(decision, intent=intent, pending_add=pending, trail_inputs=(structure, buffer, price))

    monkeypatch.setattr(M, "compose_daily_decision", with_trail)
    chronology = _run(market, last=day + 5 * HOUR)
    assert _entry(chronology, day)["decided_intent"]["action"] == "TRAIL"
    handed = _entry(chronology, day + HOUR)  # the 00:00 bar's callback
    assert handed["handoff"]["outcome"] == X.HANDOFF_HANDED and handed["handoff"]["intent"]["action"] == "TRAIL"
    # stamped at the engine's queue time, the bar's close, with the decided stop (Q42)
    restamped = handed["handoff"]["intent"]["trailing_stop"]
    assert restamped["evaluated_at"] == M._jsonable(day - DELAY + HOUR)
    assert restamped["stop_price"] == _entry(chronology, day)["decided_intent"]["trailing_stop"]["stop_price"]
    trail_slot = _entry(chronology, day + 2 * HOUR)  # the 01:00 bar: the trail executes, then the ADD is rechecked
    assert [e["action"] for e in trail_slot["events"] if e["event_type"] != "STOP_EXECUTION"] == ["TRAIL"]
    assert trail_slot["followup"]["outcome"] == M.FOLLOWUP_ADD_EMITTED and trail_slot["followup"]["recheck"]["within_maximum"]
    assert trail_slot["decided_intent"]["action"] == "ADD"
    add_handed = _entry(chronology, day + 3 * HOUR)  # the 02:00 bar's callback hands the ADD
    assert add_handed["handoff"]["outcome"] == X.HANDOFF_HANDED and add_handed["handoff"]["intent"]["action"] == "ADD"
    executed = _entry(chronology, day + 4 * HOUR)  # the 03:00 bar, not the 04:00 one
    assert executed["observation_time"] == M._jsonable(day - DELAY + 3 * HOUR)
    (fill,) = [e for e in executed["events"] if e["event_type"] == "ADD_EXECUTION"]
    assert fill["status"] == "EXECUTED"
    assert X.stop_in_force(chronology, day - DELAY + 2 * HOUR)["installer"]["event"] == "STOP_MOVE"  # effective at the next open


def test_retiming_a_trail_accepts_only_the_decided_result(market, entry_decision) -> None:
    """S3R1-5: at the hand-off only the evaluation time may change."""

    from btc_predictor.backtest.engine import BacktestIntent
    from btc_predictor.risk.buffer import volatility_buffer_for_invalidation
    from btc_predictor.risk.trailing import HIGHER_LOW, ConfirmedTrailingStructure, trail_stop_for_position

    md = dict(F.CONFIG.run_metadata())
    decided_at = datetime(2025, 5, 5, 0, 5, tzinfo=UTC)
    lifecycle = _open_lifecycle(decided_at - 2 * DAY, stop="49000")
    price = Decimal("52000")

    def structure(detected):
        return ConfirmedTrailingStructure(structure_id="test:hl", source_feature_id="HIGHER_LOW_TRIGGER", direction="long",
                                          structure_type=HIGHER_LOW, price=Decimal("50500"), level_timestamp=decided_at - DAY,
                                          detected_at=detected, config_metadata=md)

    buffer = volatility_buffer_for_invalidation({}, atr=Decimal("50"), atr_multiplier=F.CONFIG.stop_buffers.atr_multiplier,
                                                atr_window=F.CONFIG.stop_buffers.atr_period, config_metadata=md)
    trail = trail_stop_for_position(lifecycle, structure=structure(decided_at), buffer=buffer, current_price=price, as_of=decided_at)
    intent = BacktestIntent(action="TRAIL", direction="long", trailing_stop=trail, source_id="trail-x")
    handoff = decided_at - DELAY + HOUR
    retimed = M.retime_trail(intent, (structure(decided_at), buffer, price), lifecycle, as_of=handoff)
    assert retimed.trailing_stop.evaluated_at == handoff and retimed.trailing_stop.stop_price == trail.stop_price
    assert M.retime_trail(intent, (structure(handoff), buffer, price), lifecycle, as_of=handoff) is None  # another structure
    assert M.retime_trail(intent, (structure(decided_at), buffer, price + 1), lifecycle, as_of=handoff) is None  # another price


def test_the_contracts_are_sealed() -> None:
    for contract in (M.composition_contract(), X.chronology_contract(), R.reference_contract()):
        body = {k: v for k, v in contract.items() if k != "record_sha256"}
        assert contract["record_sha256"] == C._digest(body) or contract["record_sha256"] == M.digest(body)
    assert M.composition_contract()["action_vocabulary"] == list(v1.TRADE_ACTION_VOCABULARY)
    assert X.chronology_contract()["initial_portfolio_state"] == v1.INITIAL_PORTFOLIO_STATE
