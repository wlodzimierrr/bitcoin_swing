"""RBT-007A ``DIAGNOSE_STRUCTURAL_INCOMPLETENESS_V1``: the replay, the traces, the report and the command.

Every test is synthetic: the RBT-004 composer worlds, the RBT-003 dataset tests'
collected store and throwaway directories. No real-data value is read or
computed, and nothing touches the private store, the holdout or BTC-019.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from btc_predictor.research_backtest import diagnosis as dg
from btc_predictor.research_backtest import entry_composer as ec
from btc_predictor.research_backtest import preregistration as prereg
from btc_predictor.research_backtest import runner
from btc_predictor.research_backtest import runner_report as rr
from btc_predictor.research_backtest.replay_inputs import canonical_json_bytes
from btc_predictor.tests import rbt004_composer_fixtures as fx

REPOSITORY = Path(__file__).resolve().parents[2]
VENUE = "BITSTAMP"
GAP_FUND, GAP_DAY = "ARKB", date(2024, 4, 9)
INSTANTS = tuple(fx.utc(2024, 4, 12) + fx.DAY * index for index in range(3))
LIQUIDATION_DAY = date(2024, 4, 11)
MISSING_HOUR = fx.utc(2024, 4, 9, 13)
EVIDENCE = dg.SourceEvidence(
    etf_days={GAP_DAY: {"IBIT": True, "FBTC": True, GAP_FUND: False}},
    liquidation_hours={
        datetime(2024, 4, 11, 5, tzinfo=UTC): "NO_EXECUTION_IN_HOUR",
        datetime(2024, 4, 11, 6, tzinfo=UTC): "WITHHELD_RULING_16",
    },
    liquidation_evidence_days=(date(2021, 6, 1), date(2024, 4, 30)),
    liquidation_history={},
    liquidation_window_days=730,
    liquidation_minimum=30,
    still_missing_hours={VENUE: frozenset({MISSING_HOUR})},
)


def ledger_rows(world, instants):
    composer = ec.EntryComposer(world, strategy_config=fx.CONFIG)
    for instant in instants:
        composer.record(composer.decide(instant))
    return json.loads(composer.ledger_bytes())["rows"]


def diagnose(world, instants=INSTANTS, evidence=EVIDENCE, rows=None):
    rows = ledger_rows(world, instants) if rows is None else rows
    return dg.diagnose_venue(world, rows, instants, evidence, strategy_config=fx.CONFIG)


def without_fund_day(world, fund=GAP_FUND, day=GAP_DAY):
    shared = world.dataset.shared_snapshot
    flows = tuple(flow for flow in shared.etf_flows if (flow.fund, flow.observation_date) != (fund, day))
    return replace(world, dataset=replace(world.dataset, shared_snapshot=replace(shared, etf_flows=flows)))


def roots(decision, component):
    return decision["incomplete"][component]["roots"]


# --- fixtures ----------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def base():
    return fx.Scenario().build()


@pytest.fixture(scope="module")
def flow_world(base):
    return without_fund_day(base)


@pytest.fixture(scope="module")
def flow_rows(flow_world):
    return ledger_rows(flow_world, INSTANTS)


@pytest.fixture(scope="module")
def flow_result(flow_world, flow_rows):
    return diagnose(flow_world, rows=flow_rows)


# --- the replay agrees with the ledger, and the traces ----------------------------------------------


def test_a_missing_fund_day_is_traced_through_the_flow_owners_windows(flow_result):
    assert [decision["outcome"] for decision in flow_result["decisions"]] == [dg.LEDGER_OUTCOME_UNEVALUABLE] * 3
    for decision in flow_result["decisions"]:
        assert decision["disagreements"] == []
        (root,) = roots(decision, "flow")
        assert root["code"] == "ETF_FLOW_INPUT_MISSING" and root["rule"] == "ETF_WINDOW_NEEDS_EVERY_FUND_EVERY_DAY"
        assert {(item["fund"], item["date"]) for item in root["observations"]} == {(GAP_FUND, GAP_DAY.isoformat())}
        assert {item["window"] for item in root["observations"]} == {"5D", "20D"}
        assert {(item["origin"], item["class"]) for item in root["observations"]} == {("FUND_LISTED_WITHOUT_VALUE", dg.SOURCE_ABSENT)}
        flow = decision["incomplete"]["flow"]
        assert flow["untraced"] == [] and "FLOW_Z_ETF_NORM_20D_INPUT_MISSING" in flow["derived"]


def test_a_row_stored_but_not_yet_available_is_a_build_rule(base):
    shared = base.dataset.shared_snapshot
    late = fx.utc(2024, 5, 1)
    flows = tuple(
        replace(flow, available_at=late, ingested_at=late) if (flow.fund, flow.observation_date) == (GAP_FUND, GAP_DAY) else flow
        for flow in shared.etf_flows
    )
    world = replace(base, dataset=replace(base.dataset, shared_snapshot=replace(shared, etf_flows=flows)))
    (decision,) = diagnose(world, INSTANTS[:1])["decisions"]
    assert decision["disagreements"] == []
    observations = roots(decision, "flow")[0]["observations"]
    assert {(item["fund"], item["origin"], item["class"]) for item in observations} == {(GAP_FUND, "ROW_NOT_YET_AVAILABLE", dg.BUILD_RULE)}


def test_the_etf_origin_reads_the_frozen_flow_history():
    evidence = replace(EVIDENCE, etf_days={GAP_DAY: {"IBIT": True, GAP_FUND: False, "FBTC": True}, date(2024, 4, 10): {"IBIT": True}})
    assert evidence.etf_origin(GAP_FUND, GAP_DAY) == "FUND_LISTED_WITHOUT_VALUE"
    assert evidence.etf_origin("IBIT", GAP_DAY) == "LISTED_WITH_VALUE_NOT_IN_DATASET"
    assert evidence.etf_origin(GAP_FUND, date(2024, 4, 10)) == "FUND_NOT_LISTED"
    assert evidence.etf_origin(GAP_FUND, date(2024, 4, 11)) == "FLOW_HISTORY_DAY_ABSENT"
    assert {dg.ORIGIN_CLASS[origin] for origin in ("FUND_LISTED_WITHOUT_VALUE", "FUND_NOT_LISTED", "FLOW_HISTORY_DAY_ABSENT")} == {dg.SOURCE_ABSENT}
    assert dg.ORIGIN_CLASS["LISTED_WITH_VALUE_NOT_IN_DATASET"] == dg.BUILD_RULE


def test_an_unavailable_liquidation_day_is_traced_to_its_hours(base):
    observations = [
        ec.LiquidationPercentileObservation(item.observation_date, None, item.available_at, ("LIQUIDATION_FEED_UNAVAILABLE",))
        if item.observation_date == LIQUIDATION_DAY
        else item
        for item in base.liquidation_percentiles
    ]
    world = replace(base, liquidation_percentiles=tuple(observations))
    decision = diagnose(world, INSTANTS[:1])["decisions"][0]
    assert decision["disagreements"] == []
    (root,) = roots(decision, "volatility")
    assert root["code"] == ec.CAUSE_LIQUIDATION_PERCENTILE_MISSING and root["rule"] == "LIQUIDATION_DAY_NEEDS_24_OBSERVED_HOURS"
    assert [(item["hour"], item["origin"], item["class"]) for item in root["observations"]] == [
        ("2024-04-11T05:00:00+00:00", "NO_EXECUTION_IN_HOUR", dg.SOURCE_ABSENT),
        ("2024-04-11T06:00:00+00:00", "WITHHELD_RULING_16", dg.BUILD_RULE),
    ]
    assert sorted(decision["incomplete"]["volatility"]["derived"]) == ["ORDERLINESS_INPUT_MISSING", "VOLATILITY_SCORE_INPUT_MISSING"]


def test_a_short_liquidation_history_is_warm_up_only_when_the_evidence_cannot_hold_the_minimum(base):
    """Review F6: warm-up only when even a fully complete record before the day falls short of the minimum."""

    observations = [
        ec.LiquidationPercentileObservation(item.observation_date, None, item.available_at, ("LIQUIDATION_PERCENTILE_INSUFFICIENT_HISTORY",))
        if item.observation_date == LIQUIDATION_DAY
        else item
        for item in base.liquidation_percentiles
    ]
    world = replace(base, liquidation_percentiles=tuple(observations))
    run = dg._DiagnosisRun(ec.EntryComposer(world, strategy_config=fx.CONFIG), INSTANTS[0], position_open=False)

    def traced(first_day, minimum=30, complete=12):
        evidence = replace(
            EVIDENCE,
            liquidation_evidence_days=(first_day, date(2024, 4, 30)),
            liquidation_history={LIQUIDATION_DAY: complete},
            liquidation_minimum=minimum,
        )
        (item,) = dg._trace_liquidation(run, evidence)
        return item["origin"], item["class"], item["complete_days"], item["possible_days"], item["incomplete_days"], item["minimum"]

    near = LIQUIDATION_DAY - timedelta(days=22)
    assert traced(near) == ("INSUFFICIENT_COMPLETE_DAYS_WARM_UP", dg.WARM_UP, 12, 22, 10, 30)
    # Codex's case: 680 possible prior days, 12 complete, a minimum of 365: incomplete days, not warm-up
    assert traced(LIQUIDATION_DAY - timedelta(days=680), minimum=365) == ("INSUFFICIENT_COMPLETE_DAYS", dg.OTHER, 12, 680, 668, 365)
    # the boundary: exactly the minimum of possible days is not warm-up, one fewer is
    assert traced(LIQUIDATION_DAY - timedelta(days=30))[:2] == ("INSUFFICIENT_COMPLETE_DAYS", dg.OTHER)
    assert traced(LIQUIDATION_DAY - timedelta(days=29))[:2] == ("INSUFFICIENT_COMPLETE_DAYS_WARM_UP", dg.WARM_UP)
    # the window caps the possible days: a start earlier than the window reaches counts the window only
    assert traced(LIQUIDATION_DAY - timedelta(days=1000))[3:5] == (730, 718)
    (item,) = dg._trace_liquidation(run, replace(EVIDENCE, liquidation_evidence_days=None))
    assert item["origin"] == "DAY_NOT_IN_EVIDENCE"
    # through the whole diagnosis: the ledger agrees, and the root names the minimum-history rule
    for first_day, origin in ((near, "INSUFFICIENT_COMPLETE_DAYS_WARM_UP"), (LIQUIDATION_DAY - timedelta(days=680), "INSUFFICIENT_COMPLETE_DAYS")):
        evidence = replace(EVIDENCE, liquidation_evidence_days=(first_day, date(2024, 4, 30)), liquidation_history={LIQUIDATION_DAY: 12})
        (decision,) = diagnose(world, INSTANTS[:1], evidence)["decisions"]
        assert decision["disagreements"] == []
        (root,) = roots(decision, "volatility")
        assert root["rule"] == "LIQUIDATION_PERCENTILE_NEEDS_MIN_COMPLETE_DAYS" and root["observations"][0]["origin"] == origin


def test_a_missing_price_hour_is_traced_through_its_absent_session():
    world = fx.Scenario(missing_hours=(MISSING_HOUR,)).build()
    instants = tuple(fx.utc(2024, 4, 11) + fx.DAY * index for index in range(2))
    rows = ledger_rows(world, instants)
    cases = (
        (EVIDENCE, "STILL_MISSING_AFTER_REREQUEST", dg.SOURCE_ABSENT),
        # not re-requested does not show the source supplied nothing: a named OTHER (owner choice 2026-11-27)
        (replace(EVIDENCE, still_missing_hours={}), "HOUR_MISSING_NOT_REREQUESTED", dg.OTHER),
    )
    for evidence, origin, kind in cases:
        first, second = diagnose(world, instants, evidence, rows)["decisions"]
        assert first["disagreements"] == second["disagreements"] == []
        hour = [(MISSING_HOUR.isoformat(), origin, kind)]
        (volatility,) = roots(first, "volatility")
        assert volatility["code"] == "RANGE_PERCENTILE_INPUT_MISSING" and volatility["rule"] == "DAILY_SESSION_NEEDS_EVERY_HOUR"
        assert [(item["hour"], item["origin"], item["class"]) for item in volatility["observations"]] == hour
        for decision in (first, second):
            (structure,) = roots(decision, "structure")
            assert structure["code"] == "VOLATILITY_BUFFER_INPUT_MISSING"
            assert [(item["hour"], item["origin"], item["class"]) for item in structure["observations"]] == hour
        assert "volatility" not in second["incomplete"]  # the range percentile needs only the last bar's prior session


def test_a_zero_open_interest_prior_is_traced():
    start = fx.utc(2023, 6, 1)

    def open_interest(index):
        day = start + timedelta(days=index)
        return 0 if fx.utc(2024, 4, 4) <= day <= fx.utc(2024, 4, 5) else 5_000_000_000 + 1_000_000 * ((index % 97) - 48)

    world = fx.Scenario(oi_at=open_interest).build()
    rows = ledger_rows(world, INSTANTS[:1])
    (decision,) = diagnose(world, INSTANTS[:1], rows=rows)["decisions"]
    assert decision["disagreements"] == []
    tampered = json.loads(json.dumps(rows))
    tampered[0]["unevaluable"][0]["causes"] = tampered[0]["unevaluable"][0]["causes"][:1]
    (other,) = diagnose(world, INSTANTS[:1], rows=tampered)["decisions"]
    assert len(other["disagreements"]) == 1 and other["disagreements"][0].startswith("replayed positioning")
    (root,) = roots(decision, "positioning")
    assert root["rule"] == "OI_GROWTH_NEEDS_NONZERO_PRIOR"
    assert root["observations"] == [
        {
            "observation_time": "2024-04-12T00:00:00+00:00",
            "prior_time": "2024-04-05T00:00:00+00:00",
            "rows_at_prior": 1,
            "origin": "SOURCE_ZERO_TOTAL",
            "class": dg.OTHER,
        }
    ]
    assert decision["incomplete"]["positioning"]["derived"] == ["POSITIONING_SCORE_INPUT_MISSING"]


def zero_prior_world():
    start = fx.utc(2023, 6, 1)

    def open_interest(index):
        day = start + timedelta(days=index)
        return 0 if fx.utc(2024, 4, 4) <= day <= fx.utc(2024, 4, 5) else 5_000_000_000 + 1_000_000 * ((index % 97) - 48)

    return fx.Scenario(oi_at=open_interest).build()


def test_a_positioning_gap_the_ledger_omits_disagrees():
    """Review F4: positioning is replayed at every decision, so a ledger silent about a positioning gap disagrees."""

    world = zero_prior_world()
    rows = ledger_rows(world, INSTANTS[:1])
    omitted = json.loads(json.dumps(rows))
    omitted[0]["unevaluable"] = [item for item in omitted[0]["unevaluable"] if item["component"] != "positioning"]
    (decision,) = diagnose(world, INSTANTS[:1], rows=omitted)["decisions"]
    assert len(decision["disagreements"]) == 1 and decision["disagreements"][0].startswith("replayed positioning ('OI_GROWTH_PRIOR_INPUT_MISSING'")
    assert decision["disagreements"][0].endswith("!= ledger None")
    # and the reverse: a positioning gap the replay does not find
    base = fx.Scenario().build()
    rows = ledger_rows(base, INSTANTS[:1])
    added = json.loads(json.dumps(rows))
    added[0]["unevaluable"].append({"component": "positioning", "causes": [{"code": "OI_GROWTH_PRIOR_INPUT_MISSING", "accounted": {}}]})
    (decision,) = diagnose(base, INSTANTS[:1], rows=added)["decisions"]
    assert decision["disagreements"] == ["replayed positioning None != ledger ('OI_GROWTH_PRIOR_INPUT_MISSING',)"]


def test_the_parallel_positioning_replay_equals_the_single_process_one():
    world = zero_prior_world()
    instants = tuple(fx.utc(2024, 4, 9) + fx.DAY * index for index in range(5))
    single = dg.replay_positioning_everywhere(world, instants, EVIDENCE, strategy_config=fx.CONFIG, workers=1)
    parallel = dg.replay_positioning_everywhere(world, instants, EVIDENCE, strategy_config=fx.CONFIG, workers=3)
    assert canonical_json_bytes(parallel) == canonical_json_bytes(single)
    assert sorted(single) == [instant.isoformat() for instant in instants]
    assert any(entry["causes"] for entry in single.values()) and any(entry["causes"] is None for entry in single.values())
    assert dg._POOL == {}
    with pytest.raises(dg.DiagnosisRefused, match="WINDOW_REFUSED"):
        dg.replay_positioning_everywhere(world, (datetime(2026, 1, 1, tzinfo=UTC),), EVIDENCE, strategy_config=fx.CONFIG)
    with pytest.raises(dg.DiagnosisRefused, match="at least one worker"):
        dg.replay_positioning_everywhere(world, instants, EVIDENCE, strategy_config=fx.CONFIG, workers=0)


def test_a_positioning_worker_loading_an_unchecked_module_refuses(monkeypatch):
    real = dg._positioning_at

    def loads_more(instant):
        key, result = real(instant)
        return key, {**result, "modules": [*result["modules"], "btc_predictor.not_checked"]}

    monkeypatch.setattr(dg, "_positioning_at", loads_more)
    with pytest.raises(dg.DiagnosisRefused, match="FROZEN_CODE_REFUSED: a positioning worker loaded unchecked modules"):
        dg.replay_positioning_everywhere(fx.Scenario().build(), INSTANTS[:1], EVIDENCE, strategy_config=fx.CONFIG)
    assert dg._POOL == {}


def test_the_positioning_inputs_must_be_equal_on_every_venue(base):
    assert dg.require_shared_positioning_inputs({"BITSTAMP": base, "COINBASE": base}) is base
    shared = base.dataset.shared_snapshot
    fewer = replace(base, dataset=replace(base.dataset, shared_snapshot=replace(shared, open_interest=shared.open_interest[:-1])))
    with pytest.raises(dg.DiagnosisRefused, match="POSITIONING_REFUSED: COINBASE's positioning inputs differ"):
        dg.require_shared_positioning_inputs({"BITSTAMP": base, "COINBASE": fewer})
    caps = replace(base, market_caps=base.market_caps[:-1])
    with pytest.raises(dg.DiagnosisRefused, match="POSITIONING_REFUSED"):
        dg.require_shared_positioning_inputs({"BITSTAMP": base, "COINBASE": caps})


def test_a_ledger_positioning_gap_without_a_decision_bar_disagrees():
    hour = fx.utc(2024, 4, 11, 23)
    world = fx.Scenario(missing_hours=(hour,)).build()
    rows = ledger_rows(world, INSTANTS[:1])
    tampered = json.loads(json.dumps(rows))
    tampered[0]["unevaluable"].append({"component": "positioning", "causes": [{"code": "OI_GROWTH_PRIOR_INPUT_MISSING", "accounted": {}}]})
    evidence = replace(EVIDENCE, still_missing_hours={VENUE: frozenset({hour})})
    (decision,) = diagnose(world, INSTANTS[:1], evidence, tampered)["decisions"]
    assert decision["disagreements"] == ["the ledger has a positioning gap at an instant without its decision bar"]


def test_a_missing_decision_bar_is_traced_to_its_hour():
    hour = fx.utc(2024, 4, 11, 23)
    world = fx.Scenario(missing_hours=(hour,)).build()
    (decision,) = diagnose(world, INSTANTS[:1], replace(EVIDENCE, still_missing_hours={VENUE: frozenset({hour})}))["decisions"]
    assert decision["disagreements"] == [] and list(decision["incomplete"]) == ["decision_instant"]
    (root,) = roots(decision, "decision_instant")
    assert root["code"] == ec.CAUSE_DECISION_PRICE_BAR_MISSING
    assert [(item["hour"], item["origin"]) for item in root["observations"]] == [(hour.isoformat(), "STILL_MISSING_AFTER_REREQUEST")]


def test_a_stop_refused_by_geometry_is_traced_to_its_rule(base):
    composer = ec.EntryComposer(base, strategy_config=fx.CONFIG)
    run = dg._DiagnosisRun(composer, INSTANTS[0], position_open=False)
    codes = ["STRUCTURAL_INVALIDATION_WRONG_SIDE", "INITIAL_STOP_INVALIDATION_INCOMPLETE", "STRUCTURAL_INVALIDATION_NO_CANDIDATE"]
    traced = dg._trace_component("structure", codes, run, EVIDENCE, 15)
    assert traced["untraced"] == [] and traced["derived"] == ["INITIAL_STOP_INVALIDATION_INCOMPLETE"]
    geometry = ["STRUCTURAL_INVALIDATION_NO_CANDIDATE", "STRUCTURAL_INVALIDATION_WRONG_SIDE"]
    assert traced["roots"] == [
        {
            "code": "STRUCTURAL_INVALIDATION_NO_CANDIDATE+STRUCTURAL_INVALIDATION_WRONG_SIDE",
            "rule": "STRUCTURAL_STOP_GEOMETRY",
            "observations": [{"codes": geometry, "origin": "MARKET_GEOMETRY", "class": dg.OTHER}],
            "provenance": {
                "owner": ["btc_predictor.risk.invalidation.select_structural_invalidation", "btc_predictor.risk.stop.initial_stop_for_setup"],
                "feature": ["STRUCTURAL_INVALIDATION", "INITIAL_STOP"],
                "series": ["ohlcv_1h_bitstamp"],
                "accounting": [ec.accounted_cause(code).as_record() for code in geometry],
            },
        }
    ]


def test_a_complete_decision_is_attributed_per_setup_from_the_ledger(base):
    rows = ledger_rows(base, INSTANTS[:1])
    (decision,) = diagnose(base, INSTANTS[:1], rows=rows)["decisions"]
    assert decision["incomplete"] == {} and decision["disagreements"] == []
    assert decision["reasons"] == [dg.REASON_NO_SETUP]
    expected = {
        label.split(":", 1)[1]: list(result["reason_codes"]) for label, result in rows[0]["owner_reason_codes"].items() if label.startswith("setup:")
    }
    assert {setup: found["codes"] for setup, found in decision["setups"].items()} == expected
    assert all(found["first"] == (found["codes"][0] if found["codes"] else None) for found in decision["setups"].values())


def test_setups_keep_the_owners_code_order_and_flag_an_unmapped_setup():
    row = {
        "decision_at": "2024-04-12T00:00:00+00:00",
        "owner_reason_codes": {"setup:B": {"complete": False, "reason_codes": ["Z_FIRST", "A_SECOND"]}, "setup:A": {"complete": True, "reason_codes": []}, "flow_score": {}},
    }
    found, problems = dg._setups(row, states={}, ledger_start=fx.utc(2024, 4, 12), requirements=fx.CONFIG.setup_requirements)
    assert {setup: (entry["complete"], entry["codes"], entry["first"]) for setup, entry in found.items()} == {
        "A": (True, [], None),
        "B": (False, ["Z_FIRST", "A_SECOND"], "Z_FIRST"),
    }
    assert problems == ["setup A has no input map", "setup B has no input map"]


SETUP_DETECTORS = {
    "detect_bull_trend_continuation": (ec.BULL_TREND_CONTINUATION_SETUP, "_bull_trend_input_values"),
    "detect_bullish_reset": (ec.BULLISH_RESET_SETUP, "_bullish_reset_input_values"),
    "detect_capitulation_reversal": (ec.CAPITULATION_REVERSAL_SETUP, "_capitulation_reversal_input_values"),
    "detect_bearish_distribution": (ec.BEARISH_DISTRIBUTION_SETUP, "_bearish_distribution_input_values"),
}


def composed_with_setup_inputs(world, instants):
    """The ledger rows, and each setup's actually-None inputs as its own owner reads them, captured at each call."""

    from btc_predictor.features import setup as setup_owner

    captured, current = {}, {}
    with pytest.MonkeyPatch.context() as patch:
        for name, (setup, values) in SETUP_DETECTORS.items():
            real, read = getattr(ec, name), getattr(setup_owner, values)

            def wrapper(inputs, *args, _real=real, _read=read, _setup=setup, **kwargs):
                captured[(current["t"], _setup)] = {key for key, value in _read(inputs).items() if value is None}
                return _real(inputs, *args, **kwargs)

            patch.setattr(ec, name, wrapper)
        composer = ec.EntryComposer(world, strategy_config=fx.CONFIG)
        for instant in instants:
            current["t"] = instant.isoformat()
            composer.record(composer.decide(instant))
    return json.loads(composer.ledger_bytes())["rows"], captured


def test_each_setups_missing_inputs_are_the_ones_its_owner_reads_as_none(base):
    """Review F5: the inputs named missing are exactly the composer's None inputs, captured at the owners' calls."""

    instants = tuple(fx.utc(2024, 3, 27) + fx.DAY * index for index in range(17))
    rows, captured = composed_with_setup_inputs(base, instants)
    result = diagnose(base, instants, rows=rows)
    determined = 0
    for decision in result["decisions"]:
        assert decision["disagreements"] == []
        for setup, found in decision.get("setups", {}).items():
            actual = captured[(decision["decision_at"], setup)]
            missing = {item["input"] for item in found["missing_inputs"]}
            undetermined = {item["input"] for item in found["undetermined_inputs"]}
            assert missing <= actual and actual - missing <= undetermined, (decision["decision_at"], setup, actual, missing, undetermined)
            if not undetermined:
                assert missing == actual
                determined += 1
    no_setup = [decision for decision in result["decisions"] if "setups" in decision]
    assert len(no_setup) >= 10 and determined >= 3 * len(no_setup)  # most setups fully named, every setup checked
    first, last = no_setup[0]["setups"][ec.CAPITULATION_REVERSAL_SETUP], no_setup[-1]["setups"][ec.CAPITULATION_REVERSAL_SETUP]
    assert {item["input"] for item in first["undetermined_inputs"]} == {"capitulation_flagged", "capitulation_detected_at"}
    assert last["undetermined_inputs"] == []  # the whole confirmation lag lies inside the ledger
    bearish = no_setup[-1]["setups"][ec.BEARISH_DISTRIBUTION_SETUP]["missing_inputs"]
    assert {item["input"] for item in bearish} >= {"risk_reward", "distribution_flagged", "short_trigger_confirmed"}


def test_the_stress_and_crowding_inputs_are_the_composers_mapped_values(base):
    """The setups receive the composer's mapped stress flag and severe-crowding state, which the ledger records as such."""

    source = Path(ec.__file__).read_text()
    for wiring in (
        '"stress": {"flagged": stress.flagged, "mapped": stress_flagged,',
        "self.stress_flagged = stress_flagged",
        "stress_flagged=self.stress_flagged,",
        '"crowding": {"flagged": crowding.flagged, "severe_crowding_state": severe_crowding,',
        "self.severe_crowding = severe_crowding",
        "severe_crowding_flagged=self.severe_crowding,",
    ):
        assert wiring in source, wiring
    row = json.loads(json.dumps(ledger_rows(base, INSTANTS[:1])[0]))
    assert row["flags"]["stress"]["flagged"] is not None and row["flags"]["crowding"]["flagged"] is not None
    row["flags"]["stress"]["mapped"] = None  # a non-discretionary stress input missing: the raw flag stays, the mapped is None
    row["flags"]["crowding"]["severe_crowding_state"] = None
    found, problems = dg._setups(row, states={INSTANTS[0]: row["capitulation_flag_state"]}, ledger_start=INSTANTS[0], requirements=fx.CONFIG.setup_requirements)
    assert {"stress_flagged", "severe_crowding_flagged"} <= {item["input"] for item in found[ec.BULL_TREND_CONTINUATION_SETUP]["missing_inputs"]}
    assert "stress_flagged" in {item["input"] for item in found[ec.BEARISH_DISTRIBUTION_SETUP]["missing_inputs"]}


def test_the_capitulation_episode_replay_matches_the_composers_own():
    """Whenever the ledger determines the episode, the replay is the composer's own result, whatever came before it."""

    import random
    from collections import Counter
    from types import SimpleNamespace

    rng = random.Random(20261129)
    lag = int(fx.CONFIG.setup_requirements.capitulation_reversal["max_confirmation_lag_days"])
    t = fx.utc(2024, 4, 30)
    outcomes = Counter()
    for _ in range(3000):
        weights = rng.choice(((0, 8, 1, 1), (1, 16, 0, 0), (4, 4, 1, 1), (8, 2, 1, 0)))  # from never flagged to mostly flagged
        history = {t - fx.DAY * back: rng.choices((True, False, None, "absent"), weights=weights)[0] for back in range(1, 3 * lag)}
        now = rng.choice((True, False, None))
        ledger_start = t - fx.DAY * rng.randrange(0, 3 * lag)
        rows = [SimpleNamespace(decision_at=instant, capitulation_flag_state=state) for instant, state in sorted(history.items()) if state != "absent"]
        composer_run = SimpleNamespace(c=SimpleNamespace(_ledger=rows), t=t, capitulation_now=now, config=fx.CONFIG)
        expected = ec._DecisionRun._capitulation_episode(composer_run)
        states = {row.decision_at: row.capitulation_flag_state for row in rows if row.decision_at >= ledger_start}
        states[t] = now
        context = dg._SetupContext({"decision_at": t.isoformat()}, (), states, ledger_start, lag, True, True)
        try:
            found = dg._episode(context)
        except dg._Undetermined:
            outcomes["undetermined"] += 1
            continue
        assert found == expected, (ledger_start, now, expected, found)
        partial = ledger_start > t - fx.DAY * lag
        outcomes[(expected[0], expected[1] is not None, partial)] += 1
    # every branch is exercised: undetermined, not flagged, unknown, an episode with and without a start, and an
    # episode determined although the window reaches before the ledger
    assert outcomes["undetermined"] > 0 and outcomes[(False, False, False)] > 0 and outcomes[(None, False, False)] > 0
    assert outcomes[(True, True, False)] > 0 and outcomes[(True, False, False)] > 0
    assert sum(count for key, count in outcomes.items() if key != "undetermined" and key[2]) > 0


def test_a_setup_disagreeing_with_its_owners_code_refuses_publication(base):
    rows = ledger_rows(base, INSTANTS[:1])
    tampered = json.loads(json.dumps(rows))
    setup = tampered[0]["owner_reason_codes"][f"setup:{ec.BEARISH_DISTRIBUTION_SETUP}"]
    setup["reason_codes"] = [code for code in setup["reason_codes"] if code != "BEARISH_DISTRIBUTION_INPUT_MISSING"]
    (decision,) = diagnose(base, INSTANTS[:1], rows=tampered)["decisions"]
    assert decision["disagreements"] and "read as missing, but its owner reports none" in decision["disagreements"][0]
    # here Bull Trend's only missing input is its reward-risk; recorded as valued, its owner's code no longer agrees
    tampered = json.loads(json.dumps(rows))
    assert "BULL_TREND_CONTINUATION_INPUT_MISSING" in tampered[0]["owner_reason_codes"][f"setup:{ec.BULL_TREND_CONTINUATION_SETUP}"]["reason_codes"]
    tampered[0]["owner_reason_codes"][f"reward_risk:{ec.BULL_TREND_CONTINUATION_SETUP}"]["reason_codes"] = ["REWARD_RISK_PASS"]
    (decision,) = diagnose(base, INSTANTS[:1], rows=tampered)["decisions"]
    assert decision["disagreements"] == [f"setup {ec.BULL_TREND_CONTINUATION_SETUP}: its owner reports a missing input, but every input reads as present"]


def test_each_root_names_its_owner_feature_and_series(base, flow_result):
    """Review F5: every root kind has its provenance; owners resolve to frozen functions; features and series exist."""

    import importlib

    from btc_predictor.research_backtest.dataset_reader import SERIES_BY_NAME

    root_keys = set(dg.ROOT_RULE) | {("structure", dg.GEOMETRY_ROOT)}
    assert set(dg.PROVENANCE) == root_keys
    for key, entry in dg.PROVENANCE.items():
        for owner in entry["owner"]:
            parts = owner.split(".")
            for split in range(len(parts) - 1, 0, -1):
                try:
                    target = importlib.import_module(".".join(parts[:split]))
                except ModuleNotFoundError:
                    continue
                for attribute in parts[split:]:
                    target = getattr(target, attribute)
                assert callable(target), owner
                break
            else:
                raise AssertionError(f"{owner} does not resolve")
        for series in entry["series"]:
            assert series in SERIES_BY_NAME or series in (dg.VENUE_SERIES, "kraken-liquidations hour evidence"), (key, series)
    # the features the owners themselves report, in a composed ledger row
    reported = {result["feature_id"] for result in ledger_rows(base, INSTANTS[:1])[0]["owner_reason_codes"].values() if result.get("feature_id")}
    for key in (("flow", "ETF_FLOW_INPUT_MISSING"), ("structure", "VOLATILITY_BUFFER_INPUT_MISSING"), ("positioning", "OI_GROWTH_PRIOR_INPUT_MISSING"), ("structure", dg.GEOMETRY_ROOT)):
        assert set(dg.PROVENANCE[key]["feature"]) <= reported, key
    for decision in flow_result["decisions"]:
        (root,) = roots(decision, "flow")
        assert root["provenance"]["series"] == ["etf_flows"] and root["provenance"]["feature"] == ["ETF_FLOW_5D", "ETF_FLOW_20D"]
        assert root["provenance"]["accounting"] == [ec.accounted_cause("ETF_FLOW_INPUT_MISSING").as_record()]
        assert root["provenance"]["accounting"][0]["reference"].startswith("btc_predictor.features.flow.five_day_etf_flow")


# --- disagreements, untraced causes and refusals -------------------------------------------------------


def test_a_decision_that_disagrees_with_its_ledger_row_refuses_publication(flow_world, flow_rows):
    tampered = json.loads(json.dumps(flow_rows))
    tampered[1]["unevaluable"][0]["causes"] = tampered[1]["unevaluable"][0]["causes"][1:]
    result = diagnose(flow_world, rows=tampered)
    assert [bool(decision["disagreements"]) for decision in result["decisions"]] == [False, True, False]
    report = dg.build_report({}, {VENUE: result})
    assert dg.publication_refusals(report) == [f"{VENUE}: 1 decision(s) disagree with the ledger"]
    assert result["summary"]["disagreements"][0]["decision_at"] == INSTANTS[1].isoformat()


def test_a_no_valid_stop_row_must_be_a_geometry_only_gap_in_the_replay(flow_world, flow_rows):
    tampered = json.loads(json.dumps(flow_rows))
    tampered[0].update(outcome=ec.OUTCOME_NO_TRADE, reasons=[dg.REASON_NO_STOP], unevaluable=[])
    decision = diagnose(flow_world, rows=tampered)["decisions"][0]
    assert decision["disagreements"] == ["the ledger's no-valid-stop NO_TRADE is not a geometry-only structure gap in the replay"]


def test_unknown_and_rootless_causes_are_listed_untraced(base):
    composer = ec.EntryComposer(base, strategy_config=fx.CONFIG)
    run = dg._DiagnosisRun(composer, INSTANTS[0], position_open=False)
    run.replay()
    unknown = dg._trace_component("flow", ["SOME_NEW_CAUSE"], run, EVIDENCE, 15)
    assert unknown["untraced"] == [{"code": "SOME_NEW_CAUSE", "reason": "no tracer for this cause"}] and unknown["roots"] == []
    derived = dg._trace_component("volatility", ["ORDERLINESS_INPUT_MISSING"], run, EVIDENCE, 15)
    assert derived["untraced"] == [{"code": None, "reason": "only derived causes, no root"}]
    empty = dg._trace_component("flow", ["ETF_FLOW_INPUT_MISSING"], run, EVIDENCE, 15)  # the windows are complete here
    assert empty["untraced"] == [{"code": "ETF_FLOW_INPUT_MISSING", "reason": "its root trace found no missing or unusable observation"}]


def test_the_ledger_must_be_exactly_the_window_inside_the_data_window(base, flow_rows):
    with pytest.raises(dg.DiagnosisRefused, match="LEDGER_REFUSED"):
        dg.diagnose_venue(base, flow_rows[:2], INSTANTS, EVIDENCE, strategy_config=fx.CONFIG)
    with pytest.raises(dg.DiagnosisRefused, match="LEDGER_REFUSED"):
        dg.diagnose_venue(base, [*flow_rows, flow_rows[0]], INSTANTS, EVIDENCE, strategy_config=fx.CONFIG)
    for outside in (datetime(2026, 1, 1, tzinfo=UTC), datetime(2019, 12, 31, tzinfo=UTC)):
        with pytest.raises(dg.DiagnosisRefused, match="WINDOW_REFUSED"):
            dg.diagnose_venue(base, flow_rows, (*INSTANTS, outside), EVIDENCE, strategy_config=fx.CONFIG)


def test_unobserved_kraken_hours_are_classified_from_their_records():
    records = [
        {"hour_start": "2021-06-03T00:00:00+00:00", "feed_status": "OBSERVED_ZERO_EVENTS", "incident": False, "execution_count": 4},
        {"hour_start": "2021-06-03T01:00:00+00:00", "feed_status": "SOURCE_UNAVAILABLE", "incident": True, "execution_count": 9},
        {"hour_start": "2021-06-03T02:00:00+00:00", "feed_status": "SOURCE_UNAVAILABLE", "incident": False, "execution_count": 0},
    ]
    assert dg.unobserved_hour_origins(records) == {
        datetime(2021, 6, 3, 1, tzinfo=UTC): "KRAKEN_REPORTED_INCIDENT",
        datetime(2021, 6, 3, 2, tzinfo=UTC): "NO_EXECUTION_IN_HOUR",
    }
    with pytest.raises(dg.DiagnosisRefused, match="EVIDENCE_REFUSED"):
        dg.unobserved_hour_origins([{**records[2], "execution_count": 3}])


# --- the summary, the report and the public index -----------------------------------------------------


def test_the_summary_counts_each_distinct_gap_and_the_decisions_it_leaves_incomplete(flow_result):
    summary = flow_result["summary"]
    assert summary["decisions"] == 3 and summary["outcomes"] == {dg.LEDGER_OUTCOME_UNEVALUABLE: 3}
    assert summary["etf"]["missing_fund_days"] == 1
    assert summary["etf"]["most_decisions"] == [{"fund": GAP_FUND, "date": GAP_DAY.isoformat(), "origin": "FUND_LISTED_WITHOUT_VALUE", "decisions": 3}]
    assert summary["decisions_by_class"] == {dg.SOURCE_ABSENT: 3}
    assert summary["decisions_by_rule"] == {"ETF_WINDOW_NEEDS_EVERY_FUND_EVERY_DAY": 3}
    assert summary["untraced"] == [] and summary["disagreements"] == []


def report_digest() -> str:
    """The flow world's report files' digest, built from scratch (run in a fresh process by the test below)."""

    world = without_fund_day(fx.Scenario().build())
    report = dg.build_report({"code_commit": "0" * 40}, {VENUE: diagnose(world)})
    files = dg.report_files(report)
    index = canonical_json_bytes(dg.public_index(report, files))
    return hashlib.sha256(b"".join(files[name] for name in sorted(files)) + index).hexdigest()


def test_the_report_reproduces_byte_for_byte_in_a_fresh_process(flow_result):
    report = dg.build_report({"code_commit": "0" * 40}, {VENUE: flow_result})
    files = dg.report_files(report)
    mine = hashlib.sha256(b"".join(files[name] for name in sorted(files)) + canonical_json_bytes(dg.public_index(report, files))).hexdigest()
    environment = {**os.environ, "PYTHONHASHSEED": "8675309"}
    command = [sys.executable, "-c", "from btc_predictor.tests.test_research_backtest_diagnosis import report_digest; print(report_digest())"]
    fresh = subprocess.run(command, cwd=REPOSITORY, env=environment, capture_output=True, text=True, check=True)
    assert fresh.stdout.strip() == mine


def test_the_public_index_is_value_free(flow_result):
    report = dg.build_report({"code_commit": "0" * 40, "private_dataset_commit": "f" * 40}, {VENUE: flow_result})
    files = dg.report_files(report)
    index = dg.public_index(report, files)
    assert set(index) == {"index_version", "ticket", "evidence_class", "prohibited_uses", "holdout", "identity", "files", "venues", "private_repository_commit"}
    assert index["venues"] == {VENUE: {"decisions_examined": 3, "untraced": 0, "ledger_disagreements": 0}}
    assert index["files"] == {name: {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data)} for name, data in files.items()}
    assert index["holdout"] == "NOT COLLECTED" and index["private_repository_commit"] is None
    text = canonical_json_bytes(index).decode()
    assert GAP_FUND not in text and not re.search(r"20\d\d-\d\d-\d\d", text)  # no fund and no date reaches it


def test_the_outputs_are_v3_files_beside_the_untouched_v1_and_v2_history():
    """Owner choices 2026-11-27 and 2026-11-30: each rerun writes new files; V1's and V2's committed indexes stay as history."""

    assert dg.DIAGNOSIS_VERSION.endswith("_V3") and dg.INDEX_VERSION.endswith("_V3")
    assert {dg.REPORT_FILE, dg.REPORT_MARKDOWN_FILE, dg.INDEX_FILE} == {"rbt007a_diagnosis_v3.json", "rbt007a_diagnosis_v3.md", "rbt007a_diagnosis_index_v3.json"}
    assert dg.SUPERSEDED_INDEX_FILES == ("rbt007a_diagnosis_index_v1.json", "rbt007a_diagnosis_index_v2.json")
    for superseded in dg.SUPERSEDED_INDEX_FILES:
        assert (REPOSITORY / prereg.ARTIFACT_DIRECTORY / superseded).is_file()
        assert superseded not in {dg.REPORT_FILE, dg.REPORT_MARKDOWN_FILE, dg.INDEX_FILE}
    v2 = (REPOSITORY / prereg.ARTIFACT_DIRECTORY / "rbt007a_diagnosis_index_v2.json").read_bytes()
    assert hashlib.sha256(v2).hexdigest() == "e11d72fd9c9bcc84cdd88b5595c6ae2ac87cb709e85778f3229b492bf66e6db5"  # as the V2 run wrote it


def test_the_markdown_states_the_evidence_class_and_every_venue(flow_result):
    report = dg.build_report({}, {VENUE: flow_result})
    text = dg.report_markdown(report)
    assert text.startswith(f"# RBT-007A diagnosis ({dg.DIAGNOSIS_VERSION})")
    assert f"**Evidence class:** {dg.EVIDENCE_CLASS}. **Holdout:** NOT COLLECTED." in text
    assert all(use in text for use in dg.PROHIBITED_USES) and f"## {VENUE}" in text


# --- RBT-007's ledgers, the code check and the command ------------------------------------------------


def write_ledger_and_index(tmp_path, data, bound=None):
    store, repository = tmp_path / "store", tmp_path / "public"
    (store / prereg.ARTIFACT_DIRECTORY.name).mkdir(parents=True)
    (repository / prereg.ARTIFACT_DIRECTORY).mkdir(parents=True)
    name = rr.ledger_file(VENUE)
    (store / prereg.ARTIFACT_DIRECTORY.name / name).write_bytes(data)
    bound = data if bound is None else bound
    index = {"files": {name: {"sha256": hashlib.sha256(bound).hexdigest(), "size": len(bound)}}, "identity": {"run_code_commit": "a" * 40}}
    (repository / prereg.ARTIFACT_DIRECTORY / rr.INDEX_FILE).write_bytes(canonical_json_bytes(index))
    return store, repository


def test_rbt007s_ledgers_must_be_the_files_its_public_index_binds(tmp_path):
    data = canonical_json_bytes({"venue": VENUE, "entry_rows": [{"decision_at": "x"}]})
    store, repository = write_ledger_and_index(tmp_path / "good", data)
    ledgers, bound = dg.rbt007_ledgers(store, repository, [VENUE])
    assert ledgers == {VENUE: [{"decision_at": "x"}]} and bound["identity"] == {"run_code_commit": "a" * 40}
    store, repository = write_ledger_and_index(tmp_path / "changed", data, bound=data + b" ")
    with pytest.raises(dg.DiagnosisRefused, match="LEDGER_REFUSED"):
        dg.rbt007_ledgers(store, repository, [VENUE])
    other = canonical_json_bytes({"venue": "COINBASE", "entry_rows": []})
    store, repository = write_ledger_and_index(tmp_path / "venue", other)
    with pytest.raises(dg.DiagnosisRefused, match="is not BITSTAMP's ledger"):
        dg.rbt007_ledgers(store, repository, [VENUE])
    store, repository = write_ledger_and_index(tmp_path / "missing", data)
    (store / prereg.ARTIFACT_DIRECTORY.name / rr.ledger_file(VENUE)).unlink()
    with pytest.raises(dg.DiagnosisRefused, match="LEDGER_REFUSED"):
        dg.rbt007_ledgers(store, repository, [VENUE])


def test_the_code_check_exempts_only_the_diagnosis_and_binds_the_runner_to_rbt007s_run(monkeypatch):
    calls, prefixes = [], []
    mine = "btc_predictor/research_backtest/diagnosis.py"
    monkeypatch.setattr(runner, "frozen_code_paths", lambda repository, modules, pycache_prefix=None: prefixes.append(pycache_prefix) or [mine, "btc_predictor/features/flow.py"])
    monkeypatch.setattr(runner, "frozen_code_mismatches", lambda repository, commit, paths: calls.append((commit, list(paths))) or [])
    assert dg.require_code(REPOSITORY, "f" * 40, "r" * 40, pycache_prefix="/cache") == {"frozen_code_files_checked": 1, "runner_files_checked": 4}
    assert prefixes == ["/cache"]  # review F3: every module compiled into the launcher's fresh cache
    assert calls == [
        ("f" * 40, ["btc_predictor/features/flow.py"]),
        ("r" * 40, [f"btc_predictor/research_backtest/{name}" for name in runner.RUNNER_MODULES]),
    ]
    monkeypatch.setattr(runner, "frozen_code_mismatches", lambda repository, commit, paths: ["btc_predictor/features/flow.py"] if commit == "f" * 40 else [])
    with pytest.raises(dg.DiagnosisRefused, match="FROZEN_CODE_REFUSED"):
        dg.require_code(REPOSITORY, "f" * 40, "r" * 40)
    monkeypatch.setattr(runner, "frozen_code_mismatches", lambda repository, commit, paths: list(paths) if commit == "r" * 40 else [])
    with pytest.raises(dg.DiagnosisRefused, match="RBT-007's run commit"):
        dg.require_code(REPOSITORY, "f" * 40, "r" * 40)


DIAGNOSIS_LAUNCHER = REPOSITORY / dg.LAUNCHER


def _launched(args, tmp_path, shell=()):
    """The committed diagnosis launcher, started as the owner starts it (by its first line), with this interpreter."""

    temporary = tmp_path / "launcher-tmp"
    temporary.mkdir(exist_ok=True)
    variables = {"PATH": os.environ["PATH"], "HOME": os.environ["HOME"], "TMPDIR": str(temporary), "RBT007_PYTHON": sys.executable}
    return subprocess.run([*shell, str(DIAGNOSIS_LAUNCHER), *args], env=variables, capture_output=True, text=True, check=False)


def test_the_launcher_is_the_runners_reviewed_launcher_with_its_entry_changed():
    """Review F3: everything but the header comment and the entry's last two lines is runner_launch.sh's."""

    mine, runners = DIAGNOSIS_LAUNCHER.read_text(), (REPOSITORY / runner.LAUNCHER).read_text()
    assert os.access(DIAGNOSIS_LAUNCHER, os.X_OK) and mine.splitlines()[0] == "#!/bin/bash -p"
    body, runner_body = mine[mine.index("case $- in") :], runners[runners.index("case $- in") :]
    assert mine[: mine.index("case $- in")].splitlines()[1:] == [line for line in mine[: mine.index("case $- in")].splitlines()[1:] if line.startswith("#")]
    swapped = runner_body.replace(
        "from btc_predictor.research_backtest import runner\nraise SystemExit(runner.main(sys.argv[1:]))\n",
        "from btc_predictor.research_backtest import diagnosis\nraise SystemExit(diagnosis.main(sys.argv[1:]))\n",
    )
    assert swapped != runner_body and body == swapped


def test_the_diagnosis_runs_only_in_the_launchers_fresh_process(tmp_path):
    """Review F3: started by the launcher it passes the runner's process checks; any other start refuses."""

    lines = []
    assert dg.main(["--store", str(tmp_path / "store"), "--out", str(tmp_path / "out")], out=lines.append) == 2
    assert lines == [f"refused: FROZEN_CODE_REFUSED: start the diagnosis with {dg.LAUNCHER}, which starts Python isolated, without site and with an empty bytecode cache"]
    assert not (tmp_path / "out").exists()
    shown = _launched(["--help"], tmp_path)
    assert shown.returncode == 0 and shown.stdout.startswith("usage: diagnosis"), shown.stdout + shown.stderr
    # launched, the process checks pass and it refuses only later, at the missing store (or an uncommitted change)
    refused = _launched(["--store", str(tmp_path / "store"), "--out", str(tmp_path / "out")], tmp_path)
    assert refused.returncode == 2 and refused.stdout.startswith("refused: ") and "start the diagnosis with" not in refused.stdout, refused.stdout + refused.stderr
    assert "fresh-bytecode" not in refused.stdout and "environment is not the launcher's" not in refused.stdout
    assert not (tmp_path / "out").exists() and not any((tmp_path / "launcher-tmp").iterdir())
    # without -I or -S, the launcher's entry is not the diagnosis's process
    entry = DIAGNOSIS_LAUNCHER.read_text().split("entry='", 1)[1].split("'\n", 1)[0]
    prefix = tmp_path / "fresh"
    prefix.mkdir()
    environment = {"PATH": os.confstr("CS_PATH"), **runner.LAUNCH_GIT_ENVIRONMENT, runner.FRESH_BYTECODE_ENV: str(prefix)}
    for flag in ("-I", "-S"):
        command = [part for part in (sys.executable, "-I", "-S", "-B", "-X", f"pycache_prefix={prefix}", "-c", entry, str(REPOSITORY), "--help") if part != flag]
        other = subprocess.run(command, cwd=REPOSITORY, env=environment, capture_output=True, text=True, check=False)
        assert other.returncode == 2 and f"start the diagnosis with {dg.LAUNCHER}" in other.stdout, flag
    # started unprivileged, the shell refuses before anything runs
    plain = _launched(["--help"], tmp_path, shell=("bash",))
    assert plain.returncode == 2 and "so bash runs privileged" in plain.stderr


# Owner ruling 2026-12-02 (RBT-102): EPIC Y V2's five modules postdate the frozen commit. The diagnosis's
# launched process never imports them, but the suite's collection loads them into this process.
_POST_FREEZE_V2_MODULES = (
    "btc_predictor/research_backtest/trend_core.py",
    "btc_predictor/research_backtest/trend_engine.py",
    "btc_predictor/research_backtest/trend_metrics.py",
    "btc_predictor/research_backtest/trend_publish.py",
    "btc_predictor/research_backtest/trend_runner.py",
    "btc_predictor/research_backtest/holdout_collect.py",  # RBT-106's collection
    # EPIC X POSTP1-001V2A-T2's closure table V2 loader (owner ruling 2026-12-19: list each EPIC X module)
    "btc_predictor/research/us_equity_market_closures_v2.py",
    # EPIC X POSTP1-001V2R1 stage 1 (the same ruling)
    "btc_predictor/research/prospective_r1_capture.py",
    "btc_predictor/research/prospective_r1_ledger.py",
    # EPIC X POSTP1-001V2R1 stage 2 (the same ruling)
    "btc_predictor/research/prospective_r1_bars.py",
    "btc_predictor/research/prospective_r1_liquidation.py",
    # EPIC X POSTP1-001V2R1 stage 3 (the same ruling)
    "btc_predictor/research/prospective_r1_reference.py",
    "btc_predictor/research/prospective_r1_composition.py",
    "btc_predictor/research/prospective_r1_chronology.py",
    # EPIC X POSTP1-001V2R1 stage 4a (the same ruling)
    "btc_predictor/research/prospective_r1_calendar.py",
    "btc_predictor/research/prospective_r1_etf.py",
    "btc_predictor/research/prospective_r1_sql.py",
    # EPIC X POSTP1-001V2R1 stage 4b (the same ruling)
    "btc_predictor/research/prospective_r1_drift.py",
    "btc_predictor/research/prospective_r1_launch.py",
    # EPIC X POSTP1-001V2R1 stage 5a (the same ruling)
    "btc_predictor/research/prospective_r1_metrics.py",
    "btc_predictor/research/prospective_r1_acceptance.py",
    # EPIC X POSTP1-001V2R1 stage 5b (the same ruling)
    "btc_predictor/research/prospective_integration_corpus_v2_r1.py",
)


def test_the_loaded_owners_are_the_frozen_commits(monkeypatch):
    import importlib

    record = runner.read_preregistration(REPOSITORY)
    index = json.loads((REPOSITORY / prereg.ARTIFACT_DIRECTORY / rr.INDEX_FILE).read_bytes())
    names = [path.removesuffix(".py").replace("/", ".") for path in _POST_FREEZE_V2_MODULES]
    for path, name in zip(_POST_FREEZE_V2_MODULES, names, strict=True):
        # absent from the frozen commit, never a frozen module set aside
        assert subprocess.run(["git", "cat-file", "-e", f"{record['code_commit']}:{path}"], cwd=REPOSITORY, capture_output=True).returncode != 0, path
        importlib.import_module(name)  # as in a full run, whatever the test order
    for name in names:  # all loaded first, so hiding one never reloads another; restored after the check
        monkeypatch.delitem(sys.modules, name)
    # a frozen V1 file changed by the owner's ruling on RBT-106 (Bitstamp's host), which the diagnosis never loads
    # (test_research_backtest_runner); other tests may have loaded it in this process
    from btc_predictor.tests.test_research_backtest_runner import ruled_change_only

    assert ruled_change_only(record["code_commit"], "btc_predictor/research_backtest/backfill_transport.py")
    monkeypatch.delitem(sys.modules, "btc_predictor.research_backtest.backfill_transport", raising=False)
    checked = dg.require_code(REPOSITORY, record["code_commit"], index["identity"]["run_code_commit"])
    assert checked["frozen_code_files_checked"] > 100 and checked["runner_files_checked"] == 4


def launched(monkeypatch):
    """``main`` in this process as if the launcher had started it (its process checks are tested below, launched)."""

    monkeypatch.setattr(runner, "fresh_bytecode_process", lambda: True)
    monkeypatch.setattr(runner, "require_fresh_bytecode", lambda: "/launcher-cache")


def test_main_publishes_nothing_on_a_refusal(tmp_path, monkeypatch):
    from btc_predictor.research_backtest import dataset_build as build

    public = tmp_path / "public"
    (public / prereg.ARTIFACT_DIRECTORY).mkdir(parents=True)
    for path in (runner.PREREGISTRATION_PATH, runner.PREREGISTRATION_DIGEST_PATH):
        shutil.copyfile(REPOSITORY / path, public / path)
    before = {path: path.read_bytes() for path in public.rglob("*") if path.is_file()}
    launched(monkeypatch)
    monkeypatch.setattr(build, "PUBLIC_REPOSITORY", public)
    monkeypatch.setattr(build, "code_commit", lambda repository=None: "0" * 40)
    empty = tmp_path / "store"
    (empty / ".git").mkdir(parents=True)
    lines = []
    status = dg.main(["--store", str(empty), "--out", str(tmp_path / "out")], out=lines.append)
    assert status == 2 and len(lines) == 1 and lines[0].startswith("refused: ")
    assert not (tmp_path / "out").exists()
    assert {path: path.read_bytes() for path in public.rglob("*") if path.is_file()} == before


def stub_pipeline(monkeypatch, tmp_path, result, *, dataset_commit="d" * 40):
    """``main`` with its expensive stages stubbed: the frozen inputs, the ledgers, the evidence, the code check and the replay."""

    from types import SimpleNamespace

    from btc_predictor.research_backtest import dataset_build as build

    public = tmp_path / "public"
    (public / prereg.ARTIFACT_DIRECTORY).mkdir(parents=True, exist_ok=True)
    for path in (runner.PREREGISTRATION_PATH, runner.PREREGISTRATION_DIGEST_PATH):
        shutil.copyfile(REPOSITORY / path, public / path)
    launched(monkeypatch)
    monkeypatch.setattr(build, "PUBLIC_REPOSITORY", public)
    monkeypatch.setattr(build, "code_commit", lambda repository=None: "0" * 40)
    frozen = SimpleNamespace(inputs={VENUE: object()}, private_commit=dataset_commit, index_sha256="e" * 64)
    identity = {"private_dataset_commit": "d" * 40, "dataset_index_sha256": "e" * 64, "run_code_commit": "a" * 40}
    monkeypatch.setattr(runner, "load_frozen_inputs", lambda store: frozen)
    monkeypatch.setattr(runner, "verify_preregistration", lambda *args, **kwargs: None)
    monkeypatch.setattr(dg, "rbt007_ledgers", lambda root, repository, venues: ({VENUE: []}, {"index_sha256": "1" * 64, "identity": identity}))
    def evidence_of(store, venues, *, frozen):
        assert frozen is frozen_inputs  # re-review RR2: bound to the dataset the runner loaded
        return EVIDENCE

    frozen_inputs = frozen
    monkeypatch.setattr(dg, "load_source_evidence", evidence_of)
    monkeypatch.setattr(dg, "require_code", lambda repository, frozen_commit, run_commit, pycache_prefix=None: {"frozen_code_files_checked": 1, "runner_files_checked": 4})
    monkeypatch.setattr(dg, "require_shared_positioning_inputs", lambda inputs_by_venue: next(iter(inputs_by_venue.values())))
    monkeypatch.setattr(dg, "replay_positioning_everywhere", lambda inputs, instants, evidence, **kwargs: {})
    monkeypatch.setattr(dg, "diagnose_venue", lambda inputs, rows, instants, evidence, **kwargs: result)
    store = tmp_path / "store"
    (store / ".git").mkdir(parents=True, exist_ok=True)
    return public, store


def run_main(store, out):
    lines = []
    return dg.main(["--store", str(store), "--out", str(out)], out=lines.append), lines


def test_main_publishes_the_private_files_and_the_index_once(flow_result, tmp_path, monkeypatch):
    public, store = stub_pipeline(monkeypatch, tmp_path, flow_result)
    status, lines = run_main(store, tmp_path / "out")
    assert status == 0, lines
    written = {path.name: path.read_bytes() for path in (tmp_path / "out").iterdir()}
    assert sorted(written) == [dg.REPORT_FILE, dg.REPORT_MARKDOWN_FILE]
    index = json.loads((public / prereg.ARTIFACT_DIRECTORY / dg.INDEX_FILE).read_bytes())
    assert index["files"] == {name: {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data)} for name, data in written.items()}
    report = json.loads(written[dg.REPORT_FILE])
    assert report["identity"]["rbt007_run_code_commit"] == "a" * 40 and report["identity"]["private_dataset_commit"] == "d" * 40
    status, lines = run_main(store, tmp_path / "out")  # a diagnosis is published once
    assert status == 2 and "OUTPUT_REFUSED" in lines[-1]
    assert {path.name: path.read_bytes() for path in (tmp_path / "out").iterdir()} == written


def test_main_checks_the_frozen_code_with_the_launchers_cache_before_and_after_computing(flow_result, tmp_path, monkeypatch):
    """Reviews F3 and F4: once before the replay, once after every module ran, each with the launcher's cache."""

    public, store = stub_pipeline(monkeypatch, tmp_path, flow_result)
    order = []
    monkeypatch.setattr(dg, "require_code", lambda repository, frozen_commit, run_commit, pycache_prefix=None: order.append(("code", pycache_prefix)) or {"frozen_code_files_checked": 1, "runner_files_checked": 4})
    monkeypatch.setattr(dg, "replay_positioning_everywhere", lambda inputs, instants, evidence, **kwargs: order.append(("positioning", kwargs["workers"])) or {})
    monkeypatch.setattr(dg, "diagnose_venue", lambda inputs, rows, instants, evidence, **kwargs: order.append(("venue", None)) or flow_result)
    lines = []
    assert dg.main(["--store", str(store), "--out", str(tmp_path / "out"), "--workers", "3"], out=lines.append) == 0, lines
    assert order == [("code", "/launcher-cache"), ("positioning", 3), ("venue", None), ("code", "/launcher-cache")]


def test_main_refuses_when_the_launchers_process_checks_fail(tmp_path, monkeypatch):
    launched(monkeypatch)

    def refused():
        raise runner.RunnerRefused("FROZEN_CODE_REFUSED", "the fresh bytecode cache is not an empty directory")

    monkeypatch.setattr(runner, "require_fresh_bytecode", refused)
    lines = []
    assert dg.main(["--store", str(tmp_path / "store"), "--out", str(tmp_path / "out")], out=lines.append) == 2
    assert lines == ["refused: FROZEN_CODE_REFUSED: the fresh bytecode cache is not an empty directory"] and not (tmp_path / "out").exists()


def test_an_existing_public_index_refuses_before_any_private_file_is_written(flow_result, tmp_path, monkeypatch):
    """Review F7: a fresh private directory with the public index already present publishes nothing."""

    public, store = stub_pipeline(monkeypatch, tmp_path, flow_result)
    index = public / prereg.ARTIFACT_DIRECTORY / dg.INDEX_FILE
    index.write_bytes(b"an earlier index\n")
    status, lines = run_main(store, tmp_path / "fresh")
    assert status == 2 and "OUTPUT_REFUSED" in lines[-1]
    assert not (tmp_path / "fresh").exists() and index.read_bytes() == b"an earlier index\n"
    index.unlink()
    index.symlink_to(tmp_path / "nowhere")  # a dangling link is an existing destination too
    status, lines = run_main(store, tmp_path / "fresh")
    assert status == 2 and "OUTPUT_REFUSED" in lines[-1] and not (tmp_path / "fresh").exists()


def test_the_private_output_must_lie_outside_the_public_repository(flow_result, tmp_path, monkeypatch):
    """Review F2: the value-bearing reports never land in a public path, however ``--out`` names it."""

    public, store = stub_pipeline(monkeypatch, tmp_path / "work", flow_result)
    (public / "data").mkdir()
    link = tmp_path / "link"
    link.symlink_to(public / "data", target_is_directory=True)
    for out in (public / "data" / "private", public, public / prereg.ARTIFACT_DIRECTORY, tmp_path / "work", tmp_path, link / "x"):
        status, lines = run_main(store, out)
        assert status == 2 and "OUTPUT_REFUSED" in lines[-1], out
    assert not [path for path in tmp_path.rglob("*") if path.name.startswith("rbt007a_diagnosis")]
    outside = tmp_path / "elsewhere"
    assert dg.private_output_directory(outside, public) == outside.resolve()
    status, lines = run_main(store, outside)
    assert status == 0, lines
    assert sorted(path.name for path in outside.iterdir()) == [dg.REPORT_FILE, dg.REPORT_MARKDOWN_FILE]


def publication_world(tmp_path):
    """A synthetic public repository with its artifact directory and a public ``data/``, and what would be published."""

    repository = tmp_path / "public"
    (repository / prereg.ARTIFACT_DIRECTORY).mkdir(parents=True)
    (repository / "data").mkdir()
    files = {dg.REPORT_FILE: b'{"private": 1}\n', dg.REPORT_MARKDOWN_FILE: b"# private\n"}
    return repository, files, b'{"index": 1}\n'


def written(root):
    return sorted(path.relative_to(root).as_posix() for path in root.rglob("*") if path.name.startswith("rbt007a_diagnosis"))


def test_a_left_partial_file_or_link_refuses_publication(tmp_path):
    """Re-review RR1: a partial name left at any destination, a link into the public tree included, is never written."""

    repository, files, index = publication_world(tmp_path)
    leaked = repository / "data" / "leaked.json"
    for name in (*sorted(files), dg.INDEX_FILE):
        for kind in ("link", "dangling", "file"):
            private = tmp_path / f"private-{kind}-{name}"
            private.mkdir()
            partial = (repository / prereg.ARTIFACT_DIRECTORY if name == dg.INDEX_FILE else private) / f"{name}.partial"
            if kind == "file":
                partial.write_bytes(b"left by an earlier write\n")
            else:
                partial.symlink_to(leaked if kind == "link" else tmp_path / "nowhere" / "x")
            with pytest.raises(dg.DiagnosisRefused, match=f"OUTPUT_REFUSED: nothing published: {re.escape(name)}.partial already exists"):
                dg.publish(files, index, private=private, repository=repository)
            assert not leaked.exists() and not leaked.is_symlink()
            assert written(tmp_path) == [partial.relative_to(tmp_path).as_posix()], (name, kind)
            partial.unlink()
    assert sorted((repository / "data").iterdir()) == []


def test_publication_never_writes_through_a_link_placed_after_the_check(tmp_path, monkeypatch):
    """Re-review RR1: a link appearing at a destination once the check passed is refused at the link, never followed."""

    repository, files, index = publication_world(tmp_path)
    leaked = repository / "data" / "leaked.json"
    private = tmp_path / "private"
    real_open = dg._open_unnamed

    def link_appears(directory):
        if not (private / dg.REPORT_FILE).is_symlink():
            (private / dg.REPORT_FILE).symlink_to(leaked)
        return real_open(directory)

    monkeypatch.setattr(dg, "_open_unnamed", link_appears)
    with pytest.raises(dg.DiagnosisRefused, match=f"OUTPUT_REFUSED: nothing published: .*{re.escape(dg.REPORT_FILE)} is a symbolic link"):
        dg.publish(files, index, private=private, repository=repository)
    assert not leaked.exists() and sorted((repository / "data").iterdir()) == []
    assert not (repository / prereg.ARTIFACT_DIRECTORY / dg.INDEX_FILE).exists()


def test_a_refusal_after_the_check_leaves_nothing_published(tmp_path, monkeypatch):
    """Re-review RR3: a destination taken by another writer once the check passed rolls back every file placed."""

    repository, files, index = publication_world(tmp_path)
    public_index = repository / prereg.ARTIFACT_DIRECTORY / dg.INDEX_FILE
    private = tmp_path / "private"
    real_link = prereg._link

    def index_taken_first(directory, descriptor, name):
        if name == dg.INDEX_FILE:  # both private reports are linked by now
            assert sorted(path.name for path in private.iterdir()) == sorted(files)
            public_index.write_bytes(b"another writer's index\n")
        return real_link(directory, descriptor, name)

    monkeypatch.setattr(prereg, "_link", index_taken_first)
    with pytest.raises(dg.DiagnosisRefused, match=f"OUTPUT_REFUSED: nothing published: .*{re.escape(dg.INDEX_FILE)} exists"):
        dg.publish(files, index, private=private, repository=repository)
    assert list(private.iterdir()) == [] and public_index.read_bytes() == b"another writer's index\n"


def test_a_file_changed_during_publication_is_kept_and_every_own_file_removed(tmp_path, monkeypatch):
    """Re-review RR3: only files still this publication's own are removed; another writer's file is never touched."""

    repository, files, index = publication_world(tmp_path)
    public_index = repository / prereg.ARTIFACT_DIRECTORY / dg.INDEX_FILE
    private = tmp_path / "private"
    real_link = prereg._link

    def report_replaced(directory, descriptor, name):
        result = real_link(directory, descriptor, name)
        if name == dg.INDEX_FILE:  # another writer replaced the first report once it was linked
            (private / dg.REPORT_FILE).unlink()
            (private / dg.REPORT_FILE).write_bytes(b"another writer's report\n")
        return result

    monkeypatch.setattr(prereg, "_link", report_replaced)
    with pytest.raises(dg.DiagnosisRefused, match=f"OUTPUT_REFUSED: nothing published: {re.escape(dg.REPORT_FILE)} changed during the publication"):
        dg.publish(files, index, private=private, repository=repository)
    assert sorted(path.name for path in private.iterdir()) == [dg.REPORT_FILE] and not public_index.exists()
    assert (private / dg.REPORT_FILE).read_bytes() == b"another writer's report\n"


def test_an_error_during_publication_removes_every_file_placed(tmp_path, monkeypatch):
    """Re-review RR3: a fault, not only a refusal, leaves no private report and no index behind."""

    repository, files, index = publication_world(tmp_path)
    private = tmp_path / "private"
    real_write = dg._write_all

    def full_disk_at_the_index(descriptor, data):
        if data == index:
            raise OSError(28, "No space left on device")
        return real_write(descriptor, data)

    monkeypatch.setattr(dg, "_write_all", full_disk_at_the_index)
    with pytest.raises(OSError, match="No space left"):
        dg.publish(files, index, private=private, repository=repository)
    assert list(private.iterdir()) == [] and not (repository / prereg.ARTIFACT_DIRECTORY / dg.INDEX_FILE).exists()
    monkeypatch.setattr(dg, "_write_all", real_write)
    real_link = prereg._link

    def interrupted_once_linked(directory, descriptor, name):
        real_link(directory, descriptor, name)
        if name == dg.INDEX_FILE:  # the index is named, then the run is interrupted
            raise KeyboardInterrupt

    monkeypatch.setattr(prereg, "_link", interrupted_once_linked)
    with pytest.raises(KeyboardInterrupt):
        dg.publish(files, index, private=private, repository=repository)
    assert list(private.iterdir()) == [] and not (repository / prereg.ARTIFACT_DIRECTORY / dg.INDEX_FILE).exists()
    monkeypatch.setattr(prereg, "_link", real_link)
    dg.publish(files, index, private=private, repository=repository)  # nothing was left to refuse a later publication
    assert {path.name: path.read_bytes() for path in private.iterdir()} == files
    assert (repository / prereg.ARTIFACT_DIRECTORY / dg.INDEX_FILE).read_bytes() == index


def test_publish_checks_the_private_directory_it_opened(tmp_path, monkeypatch):
    """Re-review RR1: called directly, publish keeps the reports out of the public repository, by the directory opened."""

    repository, files, index = publication_world(tmp_path)
    link = tmp_path / "link"
    link.symlink_to(repository / "data", target_is_directory=True)
    for private in (repository / "data" / "private", link, link / "x", repository, repository / prereg.ARTIFACT_DIRECTORY):
        with pytest.raises(dg.DiagnosisRefused, match="OUTPUT_REFUSED: the private output directory must lie outside"):
            dg.publish(files, index, private=private, repository=repository)
    assert written(tmp_path) == [] and sorted((repository / "data").iterdir()) == []
    # a path swapped once its own check passed: the directory opened is checked again, as the kernel names it
    (tmp_path / "mid").mkdir()
    (repository / "data" / "out").mkdir()
    real_check, checked = dg.private_output_directory, []

    def swapped_after_its_check(out, public):
        checked.append(Path(out))
        result = real_check(out, public)
        if len(checked) == 1:
            (tmp_path / "mid").rmdir()
            (tmp_path / "mid").symlink_to(repository / "data", target_is_directory=True)
        return result

    monkeypatch.setattr(dg, "private_output_directory", swapped_after_its_check)
    with pytest.raises(dg.DiagnosisRefused, match="OUTPUT_REFUSED: the private output directory must lie outside"):
        dg.publish(files, index, private=tmp_path / "mid" / "out", repository=repository)
    assert checked == [tmp_path / "mid" / "out", (repository / "data" / "out").resolve()]
    assert written(tmp_path) == [] and not (repository / prereg.ARTIFACT_DIRECTORY / dg.INDEX_FILE).exists()


def test_a_directory_moved_once_opened_leaves_nothing_published(tmp_path, monkeypatch):
    """Code re-review CR1: a directory renamed after it was opened, its requested path made again or not, takes no
    file anywhere: refused before the first write, or at the end with every file placed removed where it went."""

    def private_into_the_public_tree(root, repository, private):
        private.rename(repository / "data" / "moved")
        private.mkdir()

    def private_elsewhere(root, repository, private):
        private.rename(root / "elsewhere")
        private.mkdir()

    def private_for_a_link_to_where_it_went(root, repository, private):
        private.rename(root / "elsewhere")
        private.symlink_to(root / "elsewhere", target_is_directory=True)

    def private_parent_for_a_link_into_the_public_tree(root, repository, private):
        (root / "mid").rename(repository / "data" / "mid")
        (root / "mid").symlink_to(repository / "data" / "mid", target_is_directory=True)

    def artifact_directory_elsewhere(root, repository, private):
        (repository / prereg.ARTIFACT_DIRECTORY).rename(root / "moved-artifacts")
        (repository / prereg.ARTIFACT_DIRECTORY).mkdir()

    moved_private = "OUTPUT_REFUSED: nothing published: the private output directory moved during the publication"
    outside = "OUTPUT_REFUSED: the private output directory must lie outside the public repository"
    moved_public = "OUTPUT_REFUSED: nothing published: the public artifact directory moved during the publication"
    cases = [
        (private_into_the_public_tree, "opened", moved_private),
        (private_into_the_public_tree, "first link", moved_private),
        (private_into_the_public_tree, "last link", moved_private),
        (private_elsewhere, "last link", moved_private),
        (private_for_a_link_to_where_it_went, "last link", moved_private),
        (private_parent_for_a_link_into_the_public_tree, "opened", outside),
        (private_parent_for_a_link_into_the_public_tree, "last link", outside),
        (artifact_directory_elsewhere, "opened", moved_public),
        (artifact_directory_elsewhere, "last link", moved_public),
    ]
    real_require, real_open, real_link = dg._require_fresh, dg._open_unnamed, prereg._link
    for number, (move, when, message) in enumerate(cases):
        root = tmp_path / f"case-{number}"
        repository, files, index = publication_world(root)
        private, writes = root / "mid" / "out", []

        def require(directory, names, move=move, when=when):
            real_require(directory, names)
            if when == "opened" and names != [dg.INDEX_FILE]:  # both directories opened and checked
                move(root, repository, private)

        def opened(directory):  # each file's unnamed file is opened before its first byte is written
            writes.append(directory)
            return real_open(directory)

        def link(directory, descriptor, name, move=move, when=when):
            real_link(directory, descriptor, name)
            if (when, name) in (("first link", sorted(files)[0]), ("last link", dg.INDEX_FILE)):
                move(root, repository, private)

        with monkeypatch.context() as patched:
            patched.setattr(dg, "_require_fresh", require)
            patched.setattr(dg, "_open_unnamed", opened)
            patched.setattr(prereg, "_link", link)
            with pytest.raises(dg.DiagnosisRefused, match=re.escape(message)):
                dg.publish(files, index, private=private, repository=repository)
        assert written(root) == [], (move.__name__, when)
        assert (writes == []) == (when == "opened"), (move.__name__, when)  # refused before the first write


def test_a_failed_close_after_a_complete_publication_is_raised_with_every_file_in_place(tmp_path, monkeypatch):
    """Code re-review CR2, the freeze writer's rule (RBT-006's N7): once every file is published and checked, a
    failed close is raised, every file stays at its requested name with its bytes, and every descriptor is closed."""

    import errno
    import os

    repository, files, index = publication_world(tmp_path)
    private = tmp_path / "private"
    real_write, real_close, failing = dg._write_all, os.close, []

    def write(descriptor, data):
        real_write(descriptor, data)
        if data == index:
            failing.append(descriptor)

    def close(descriptor):
        real_close(descriptor)  # the descriptor is released, then its close reports an error, as Linux does
        if failing and descriptor == failing[0]:
            failing.clear()
            raise OSError(errno.EIO, "Input/output error")

    before = set(os.listdir("/proc/self/fd"))
    monkeypatch.setattr(dg, "_write_all", write)
    monkeypatch.setattr(os, "close", close)
    with pytest.raises(OSError, match="Input/output error") as raised:
        dg.publish(files, index, private=private, repository=repository)
    monkeypatch.undo()
    assert not isinstance(raised.value, dg.DiagnosisRefused) and failing == []
    assert set(os.listdir("/proc/self/fd")) == before
    assert {path.name: path.read_bytes() for path in private.iterdir()} == files
    assert (repository / prereg.ARTIFACT_DIRECTORY / dg.INDEX_FILE).read_bytes() == index


def test_a_file_moved_or_linked_elsewhere_keeps_no_bytes(tmp_path, monkeypatch):
    """Code re-review CR3: a published file another writer renames or links into the public tree before the final
    checks refuses publication; every requested name is removed and the copy elsewhere is left empty."""

    real_link = prereg._link
    names = [dg.REPORT_FILE, dg.REPORT_MARKDOWN_FILE, dg.INDEX_FILE]
    cases = [(name, how, when) for name in names for how in ("renamed", "linked") for when in ("its own link", "the last link")]
    cases.append((dg.REPORT_FILE, "renamed then interrupted", "the last link"))
    for number, (target, how, when) in enumerate(cases):
        root = tmp_path / f"case-{number}"
        repository, files, index = publication_world(root)
        private, elsewhere = root / "private", repository / "data" / target
        requested = (repository / prereg.ARTIFACT_DIRECTORY if target == dg.INDEX_FILE else private) / target

        def link(directory, descriptor, name, target=target, how=how, when=when, requested=requested, elsewhere=elsewhere):
            real_link(directory, descriptor, name)
            if name == (target if when == "its own link" else dg.INDEX_FILE):
                if how == "linked":
                    os.link(requested, elsewhere)
                else:
                    requested.rename(elsewhere)
                    if how == "renamed then interrupted":
                        raise KeyboardInterrupt

        with monkeypatch.context() as patched:
            patched.setattr(prereg, "_link", link)
            expected = {
                "renamed": (dg.DiagnosisRefused, f"OUTPUT_REFUSED: nothing published: {re.escape(target)} changed during the publication"),
                "linked": (dg.DiagnosisRefused, f"OUTPUT_REFUSED: nothing published: {re.escape(target)} was linked elsewhere during the publication"),
                "renamed then interrupted": (KeyboardInterrupt, None),
            }[how]
            with pytest.raises(expected[0], match=expected[1]):
                dg.publish(files, index, private=private, repository=repository)
        assert written(root) == [f"public/data/{target}"], (target, how, when)  # every requested name removed
        assert elsewhere.read_bytes() == b"", (target, how, when)  # the copy elsewhere keeps no bytes


def test_emptying_carries_on_past_an_error(tmp_path, monkeypatch):
    """Code re-review CR3: a file that cannot be emptied does not stop the others being emptied; its error is raised.
    Code re-review CR4: a one-off error is tried again, so that file is emptied too."""

    import errno

    repository, files, index = publication_world(tmp_path)
    private, data = tmp_path / "private", repository / "data"
    real_link, real_truncate, emptied = prereg._link, os.ftruncate, []

    def both_reports_moved(directory, descriptor, name):
        real_link(directory, descriptor, name)
        if name == dg.INDEX_FILE:
            for report in sorted(files):
                (private / report).rename(data / report)

    def truncate(descriptor, length):
        emptied.append(descriptor)
        if len(emptied) == 1:
            raise OSError(errno.EIO, "Input/output error")
        real_truncate(descriptor, length)

    monkeypatch.setattr(prereg, "_link", both_reports_moved)
    monkeypatch.setattr(os, "ftruncate", truncate)
    with pytest.raises(OSError, match="Input/output error"):
        dg.publish(files, index, private=private, repository=repository)
    monkeypatch.undo()
    assert len(emptied) == 4 and emptied[0] == emptied[1] and not (repository / prereg.ARTIFACT_DIRECTORY / dg.INDEX_FILE).exists()
    first, second = sorted(files)
    assert (data / first).read_bytes() == b"" and (data / second).read_bytes() == b""


def test_a_file_the_system_will_not_empty_is_tried_again_then_named(tmp_path, monkeypatch):
    """Code re-review CR4: each emptying is tried up to three times, past an error or an interrupt, and every file
    is tried; a file the operating system refuses to empty on every attempt is named, with its device and inode,
    in the error raised: the residual the owner accepted."""

    import errno

    real_link, real_truncate = prereg._link, os.ftruncate
    cases = ("the first report refuses every attempt", "every file refuses every attempt", "an interrupt at each file's first attempt")
    for number, case in enumerate(cases):
        root = tmp_path / f"case-{number}"
        repository, files, index = publication_world(root)
        private, data = root / "private", repository / "data"
        first, second = sorted(files)
        attempts: dict[int, int] = {}

        def both_reports_moved(directory, descriptor, name, private=private, data=data, files=files):
            real_link(directory, descriptor, name)
            if name == dg.INDEX_FILE:  # another writer moves both reports into the public tree before the final checks
                for report in sorted(files):
                    (private / report).rename(data / report)

        def truncate(descriptor, length, case=case, data=data, first=first, attempts=attempts):
            attempts[descriptor] = attempts.get(descriptor, 0) + 1
            if case == "an interrupt at each file's first attempt":
                if attempts[descriptor] == 1:
                    raise KeyboardInterrupt
            elif case == "every file refuses every attempt" or os.fstat(descriptor).st_ino == os.stat(data / first).st_ino:
                raise OSError(errno.EIO, "Input/output error")
            real_truncate(descriptor, length)

        before = set(os.listdir("/proc/self/fd"))
        with monkeypatch.context() as patched:
            patched.setattr(prereg, "_link", both_reports_moved)
            patched.setattr(os, "ftruncate", truncate)
            expected = (KeyboardInterrupt, None) if case.startswith("an interrupt") else (OSError, "Input/output error")
            with pytest.raises(expected[0], match=expected[1]) as raised:
                dg.publish(files, index, private=private, repository=repository)
        assert set(os.listdir("/proc/self/fd")) == before, case
        assert written(root) == [f"public/data/{first}", f"public/data/{second}"], case  # every requested name removed
        named = [note for note in getattr(raised.value, "__notes__", []) if "still holds its bytes" in note]

        def holding(report, data=data):
            status = os.stat(data / report)
            return f"{report} still holds its bytes: device {status.st_dev}, inode {status.st_ino}"

        if case == "the first report refuses every attempt":
            assert sorted(attempts.values()) == [1, 1, 3], case
            assert named == [holding(first)], case
            assert (data / first).read_bytes() == files[first] and (data / second).read_bytes() == b"", case
        elif case == "every file refuses every attempt":
            assert sorted(attempts.values()) == [3, 3, 3], case
            assert named[:2] == [holding(first), holding(second)] and len(named) == 3, case
            assert named[2].startswith(f"{dg.INDEX_FILE} still holds its bytes: device "), case
            assert (data / first).read_bytes() == files[first] and (data / second).read_bytes() == files[second], case
        else:
            assert sorted(attempts.values()) == [2, 2, 2] and named == [], case
            assert (data / first).read_bytes() == b"" and (data / second).read_bytes() == b"", case


def test_a_file_left_unemptied_is_named_by_the_identity_read_before_its_first_byte(tmp_path, monkeypatch):
    """Code re-review CR6: a file the operating system will not empty is named with its device and inode, read
    when it was opened, even when the descriptor can no longer be read once the cleanup has begun."""

    import errno

    real_link, real_truncate, real_fstat = prereg._link, os.ftruncate, os.fstat
    for number, how_often in enumerate(("once", "every time")):
        root = tmp_path / f"case-{number}"
        repository, files, index = publication_world(root)
        private, data = root / "private", repository / "data"
        first, _ = sorted(files)
        state = {"cleaning": False, "unread": 0}

        def both_reports_moved(directory, descriptor, name, private=private, data=data, files=files):
            real_link(directory, descriptor, name)
            if name == dg.INDEX_FILE:  # another writer moves both reports into the public tree before the final checks
                for report in sorted(files):
                    (private / report).rename(data / report)

        def truncate(descriptor, length, data=data, first=first, state=state):
            state["cleaning"] = True  # the rollback has run; the emptying begins
            if real_fstat(descriptor).st_ino == os.stat(data / first).st_ino:
                raise OSError(errno.EIO, "Input/output error")
            real_truncate(descriptor, length)

        def fstat(descriptor, how_often=how_often, state=state):
            if state["cleaning"] and (how_often == "every time" or state["unread"] == 0):
                state["unread"] += 1
                raise OSError(errno.EIO, "Input/output error")
            return real_fstat(descriptor)

        with monkeypatch.context() as patched:
            patched.setattr(prereg, "_link", both_reports_moved)
            patched.setattr(os, "ftruncate", truncate)
            patched.setattr(os, "fstat", fstat)
            with pytest.raises(OSError, match="Input/output error") as raised:
                dg.publish(files, index, private=private, repository=repository)
        status = os.stat(data / first)
        named = [note for note in raised.value.__notes__ if note.startswith(f"{first} ") and "hold" in note]
        assert len(named) == 1 and named[0].endswith(f"its bytes: device {status.st_dev}, inode {status.st_ino}"), (how_often, named)
        assert (data / first).read_bytes() == files[first], how_often  # the residual the owner accepted, named


def test_only_a_file_not_verified_empty_is_named(tmp_path, monkeypatch):
    """Code re-review CR7: once its attempts have failed, a file is named only if its size shows it is not empty;
    one whose size cannot be read is named as one that may still hold its bytes."""

    import errno

    real_open, real_write, real_link = dg._open_unnamed, dg._write_all, prereg._link
    real_truncate, real_fstat = os.ftruncate, os.fstat
    cases = ("the index's write fails before its first byte", "each emptying done, then interrupted", "a moved report's size unread")
    for number, case in enumerate(cases):
        root = tmp_path / f"case-{number}"
        repository, files, index = publication_world(root)
        private, data = root / "private", repository / "data"
        first, second = sorted(files)
        opened, state = [], {"cleaning": False}

        def track(directory, opened=opened):
            opened.append(real_open(directory))
            return opened[-1]

        def write(descriptor, payload, case=case, index=index):
            if case == "the index's write fails before its first byte" and payload == index:
                raise OSError(errno.ENOSPC, "No space left on device")
            real_write(descriptor, payload)

        def both_reports_moved(directory, descriptor, name, private=private, data=data, files=files):
            real_link(directory, descriptor, name)
            if name == dg.INDEX_FILE:  # another writer moves both reports into the public tree before the final checks
                for report in sorted(files):
                    (private / report).rename(data / report)

        def truncate(descriptor, length, case=case, opened=opened, state=state, data=data, first=first):
            state["cleaning"] = True
            if case == "the index's write fails before its first byte":
                if descriptor == opened[-1]:
                    raise OSError(errno.EIO, "Input/output error")
            elif case == "each emptying done, then interrupted":
                real_truncate(descriptor, length)
                raise KeyboardInterrupt
            elif real_fstat(descriptor).st_ino == os.stat(data / first).st_ino:
                raise OSError(errno.EIO, "Input/output error")
            real_truncate(descriptor, length)

        def fstat(descriptor, case=case, state=state):
            if state["cleaning"] and case == "a moved report's size unread":
                raise OSError(errno.EIO, "Input/output error")
            return real_fstat(descriptor)

        with monkeypatch.context() as patched:
            patched.setattr(dg, "_open_unnamed", track)
            patched.setattr(dg, "_write_all", write)
            if case != "the index's write fails before its first byte":
                patched.setattr(prereg, "_link", both_reports_moved)
            patched.setattr(os, "ftruncate", truncate)
            patched.setattr(os, "fstat", fstat)
            expected = (KeyboardInterrupt, None) if case == "each emptying done, then interrupted" else (OSError, "Input/output error")
            with pytest.raises(expected[0], match=expected[1]) as raised:
                dg.publish(files, index, private=private, repository=repository)
        named = [note for note in getattr(raised.value, "__notes__", []) if "hold" in note]
        if case == "the index's write fails before its first byte":
            assert named == [] and written(root) == [], case  # the empty index is not named
        elif case == "each emptying done, then interrupted":
            assert named == [], case
            assert (data / first).read_bytes() == b"" and (data / second).read_bytes() == b"", case
        else:
            status = os.stat(data / first)
            assert named == [f"{first} may still hold its bytes: device {status.st_dev}, inode {status.st_ino}"], case
            assert (data / second).read_bytes() == b"", case


def test_publication_refuses_before_any_byte_when_a_files_identity_cannot_be_read(tmp_path, monkeypatch):
    """Code re-review CR6: a file whose device and inode cannot be read once it is opened refuses publication
    before its first byte is written; every file placed before it is removed."""

    import errno

    real_open, real_write, real_fstat = dg._open_unnamed, dg._write_all, os.fstat
    for number, target in enumerate((dg.REPORT_FILE, dg.INDEX_FILE)):
        root = tmp_path / f"case-{number}"
        repository, files, index = publication_world(root)
        private, failing, writes = root / "private", [], []
        data = {**files, dg.INDEX_FILE: index}[target]
        order = [*sorted(files), dg.INDEX_FILE]

        def opened(directory, order=order, target=target, failing=failing, writes=writes):
            descriptor = real_open(directory)
            if order[len(writes)] == target:  # the next read of this file's descriptor fails
                failing.append(descriptor)
            return descriptor

        def write(descriptor, payload, writes=writes):
            writes.append(payload)
            real_write(descriptor, payload)

        def fstat(descriptor, failing=failing):
            if failing and descriptor == failing[0]:
                failing.clear()
                raise OSError(errno.EIO, "Input/output error")
            return real_fstat(descriptor)

        before = set(os.listdir("/proc/self/fd"))
        with monkeypatch.context() as patched:
            patched.setattr(dg, "_open_unnamed", opened)
            patched.setattr(dg, "_write_all", write)
            patched.setattr(os, "fstat", fstat)
            message = f"OUTPUT_REFUSED: nothing published: the device and inode of {target} could not be read"
            with pytest.raises(dg.DiagnosisRefused, match=re.escape(message)):
                dg.publish(files, index, private=private, repository=repository)
        assert set(os.listdir("/proc/self/fd")) == before, target
        assert data not in writes and len(writes) == order.index(target), target  # nothing of it written
        assert written(root) == [], target


def test_a_file_linked_elsewhere_while_written_keeps_no_bytes_when_its_write_fails(tmp_path, monkeypatch):
    """Code re-review CR5: each file is held and registered before its first byte is written, so one another writer
    links elsewhere through /proc while it is written is emptied when its write then fails or is interrupted."""

    import errno

    real_write = os.write
    cases = [(name, fault) for name in (dg.REPORT_FILE, dg.REPORT_MARKDOWN_FILE, dg.INDEX_FILE) for fault in ("failed partway", "interrupted once written")]
    for number, (target, fault) in enumerate(cases):
        root = tmp_path / f"case-{number}"
        repository, files, index = publication_world(root)
        private, alias = root / "private", repository / "data" / target
        data = {**files, dg.INDEX_FILE: index}[target]

        def write(descriptor, view, data=data, fault=fault, alias=alias):
            if bytes(view) != data:
                return real_write(descriptor, view)
            real_write(descriptor, view[:4] if fault == "failed partway" else view)
            elsewhere = os.open(alias.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:  # another writer links the unnamed file into the public tree, through /proc
                os.link(f"/proc/self/fd/{descriptor}", alias.name, dst_dir_fd=elsewhere, follow_symlinks=True)
            finally:
                os.close(elsewhere)
            if fault == "failed partway":
                raise OSError(errno.EIO, "Input/output error")
            raise KeyboardInterrupt

        before = set(os.listdir("/proc/self/fd"))
        with monkeypatch.context() as patched:
            patched.setattr(os, "write", write)
            expected = (OSError, "Input/output error") if fault == "failed partway" else (KeyboardInterrupt, None)
            with pytest.raises(expected[0], match=expected[1]):
                dg.publish(files, index, private=private, repository=repository)
        assert set(os.listdir("/proc/self/fd")) == before, (target, fault)
        assert written(root) == [f"public/data/{target}"], (target, fault)  # every requested name removed
        assert alias.read_bytes() == b"", (target, fault)  # the alias keeps no bytes


def test_a_filesystem_without_unnamed_files_refuses_before_any_write(tmp_path, monkeypatch):
    """Code re-review CR5: the unnamed file is opened as RBT-006's freeze writer opens it, with the same refusal."""

    import errno

    repository, files, index = publication_world(tmp_path)
    real_open = os.open

    def no_unnamed_files(path, flags, *args, **kwargs):
        if flags & os.O_TMPFILE == os.O_TMPFILE:
            raise OSError(errno.EOPNOTSUPP, "Operation not supported")
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", no_unnamed_files)
    message = "OUTPUT_REFUSED: nothing published: FREEZE_DESTINATION_REFUSED: the artifact directory's filesystem has no unnamed temporary files"
    with pytest.raises(dg.DiagnosisRefused, match=re.escape(message)):
        dg.publish(files, index, private=tmp_path / "private", repository=repository)
    monkeypatch.undo()
    assert written(tmp_path) == [] and list((tmp_path / "private").iterdir()) == []


def test_main_publishes_nothing_when_a_replay_disagrees_or_the_ledgers_bind_another_dataset(flow_world, flow_rows, tmp_path, monkeypatch):
    tampered = json.loads(json.dumps(flow_rows))
    tampered[0]["unevaluable"] = []
    disagreeing = diagnose(flow_world, rows=tampered)
    for name, result, commit in (("disagrees", disagreeing, "d" * 40), ("other", disagreeing, "9" * 40)):
        public, store = stub_pipeline(monkeypatch, tmp_path / name, result, dataset_commit=commit)
        status, lines = run_main(store, tmp_path / name / "out")
        assert status == 2 and lines[-1].startswith("refused: ")
        assert ("PUBLICATION_REFUSED" if name == "disagrees" else "were not run on the loaded dataset") in lines[-1]
        assert not (tmp_path / name / "out").exists() and not (public / prereg.ARTIFACT_DIRECTORY / dg.INDEX_FILE).exists()


def test_the_module_reads_no_database_or_network_and_writes_only_fresh_files():
    tree = ast.parse(Path(dg.__file__).read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
            imported.update(f"{node.module}.{alias.name}" for alias in node.names)
    forbidden = ("database", "sqlalchemy", "psycopg", "backfill_transport", "requests", "urllib", "socket", "http")
    assert not [name for name in imported if any(part in name.split(".") or name.endswith(part) for part in forbidden)]
    calls = {node.func.attr for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)}
    assert not calls & {"write_bytes", "write_text", "unlink", "rmtree", "replace_whole"}
    assert not [node for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "open"]


# --- the evidence loader, on the RBT-003 dataset tests' synthetic private store ---------------------------

from btc_predictor.tests import test_research_backtest_dataset_build as dt  # noqa: E402

collected = dt.collected
world_store = dt.world  # the dataset tests' private copy of the collected store


def frozen_of(store):
    """The runner's binding of the dataset it loaded: the private commit and the public index's digest."""

    from types import SimpleNamespace

    from btc_predictor.research_backtest import dataset_build as build

    stored = build.load_dataset(store)
    private = build.private_commit(store, stored)
    return SimpleNamespace(private_commit=private, index_sha256=hashlib.sha256(build.dataset_index_bytes(stored, private_commit=private)).hexdigest())


def test_the_evidence_loader_reads_the_stored_collection(world_store):
    dt.built(world_store)
    store = dt.git_store(world_store)
    evidence = dg.load_source_evidence(store, ("BITFINEX", "BITSTAMP", "COINBASE"), frozen=frozen_of(store), units=dt.units_of)
    assert evidence.etf_days == {date(2024, 1, 11): {"IBIT": True, "GBTC": True}, date(2024, 2, 1): {"IBIT": True}}
    assert evidence.etf_origin("GBTC", date(2024, 2, 1)) == "FUND_NOT_LISTED"
    assert evidence.liquidation_hours == {dt.DISAGREEING_HOUR: "WITHHELD_RULING_16"}  # ruling 16; every other hour observed
    assert evidence.liquidation_evidence_days == (dt.LIQUIDATION_DAY, dt.DISAGREEING_DAY)
    assert set(evidence.liquidation_history) >= {dt.LIQUIDATION_DAY, dt.DISAGREEING_DAY}
    assert set(evidence.still_missing_hours) == {"BITFINEX", "BITSTAMP", "COINBASE"} and evidence.still_missing_hours["BITSTAMP"] == frozenset()
    assert evidence.liquidation_window_days > 0 and evidence.liquidation_minimum > 0
    # the CoinGlass binding is computed exactly as the build's evidence record binds the unit
    from btc_predictor.research_backtest import dataset_build as build

    marker = store.completed("coinglass-etf", "all")[0]
    assert dg.unit_binding([("all", marker)]) == build.load_dataset(store).record["evidence"]["units"]["coinglass-etf"]


def test_the_evidence_loader_refuses_evidence_the_frozen_dataset_was_not_built_from(world_store, monkeypatch):
    """Review F1: a replaced collection unit, even an internally valid one, never classifies a cause."""

    from btc_predictor.research_backtest import dataset_build as build

    dt.built(world_store)
    store = dt.git_store(world_store)
    frozen = frozen_of(store)
    venues = ("BITFINEX", "BITSTAMP", "COINBASE")
    real_load = build.load_build_evidence

    def replaced_unit(store, *, units=None):
        evidence = real_load(store, units=units)
        record = json.loads(json.dumps(evidence.record))
        record["units"]["coinglass-etf"]["done_sha256"] = "0" * 64  # another CoinGlass unit's completion marker
        return replace(evidence, record=record)

    with monkeypatch.context() as patch:
        patch.setattr(build, "load_build_evidence", replaced_unit)
        with pytest.raises(dg.DiagnosisRefused, match="EVIDENCE_REFUSED: the collection evidence is not the evidence"):
            dg.load_source_evidence(store, venues, frozen=frozen, units=dt.units_of)
    real_completed = store.completed
    state = {"build_loaded": False}

    def loaded_then_replaced(store, *, units=None):
        evidence = real_load(store, units=units)
        state["build_loaded"] = True
        return evidence

    def other_coinglass(source, unit):  # the unit changes after the build's evidence was read and checked
        found = real_completed(source, unit)
        return ({**found[0], "replaced": True}, found[1]) if source == "coinglass-etf" and state["build_loaded"] else found

    with monkeypatch.context() as patch:
        patch.setattr(build, "load_build_evidence", loaded_then_replaced)
        patch.setattr(store, "completed", other_coinglass)
        with pytest.raises(dg.DiagnosisRefused, match="the CoinGlass unit read is not the one"):
            dg.load_source_evidence(store, venues, frozen=frozen, units=dt.units_of)
        state["build_loaded"] = False
        with pytest.raises(dg.DiagnosisRefused, match="the collection evidence is not the evidence"):
            patch.setattr(build, "load_build_evidence", lambda store, *, units=None: real_load(store, units=units))
            state["build_loaded"] = True  # replaced before the build reads it: the record check refuses first
            dg.load_source_evidence(store, venues, frozen=frozen, units=dt.units_of)


def test_a_kraken_day_re_read_for_its_origins_must_be_the_one_the_build_read(world_store, monkeypatch):
    """Review F1: the hour files re-read for an unobserved hour's origin are bound to the checked build evidence."""

    from btc_predictor.research_backtest import dataset_build as build

    dt.built(world_store)
    store = dt.git_store(world_store)
    frozen = frozen_of(store)
    real_load = build.load_build_evidence
    first = datetime(dt.LIQUIDATION_DAY.year, dt.LIQUIDATION_DAY.month, dt.LIQUIDATION_DAY.day, tzinfo=UTC)

    def build_read_another_day(store, *, units=None):  # the record still matches; the day's hours read differently
        evidence = real_load(store, units=units)
        hours = tuple(
            replace(hour, feed_status="SOURCE_UNAVAILABLE", corroboration="NOT_APPLICABLE") if hour.hour_start == first else hour
            for hour in evidence.liquidation_hours
        )
        assert hours != evidence.liquidation_hours
        return replace(evidence, liquidation_hours=hours)

    monkeypatch.setattr(build, "load_build_evidence", build_read_another_day)
    with pytest.raises(dg.DiagnosisRefused, match=f"EVIDENCE_REFUSED: kraken-liquidations {dt.LIQUIDATION_DAY}: its hour evidence is not the one"):
        dg.load_source_evidence(store, ("BITFINEX", "BITSTAMP", "COINBASE"), frozen=frozen, units=dt.units_of)


def test_the_evidence_loader_reads_only_the_dataset_the_runner_loaded(world_store, monkeypatch):
    """Re-review RR2: the dataset read again for the evidence must be the one the runner bound to the public index."""

    from types import SimpleNamespace

    from btc_predictor.research_backtest import dataset_build as build

    dt.built(world_store)
    store = dt.git_store(world_store)
    frozen = frozen_of(store)
    venues = ("BITFINEX", "BITSTAMP", "COINBASE")
    assert dg.load_source_evidence(store, venues, frozen=frozen, units=dt.units_of).etf_days
    for other in (
        SimpleNamespace(private_commit=frozen.private_commit, index_sha256="0" * 64),  # another dataset's index
        SimpleNamespace(private_commit="0" * 40, index_sha256=frozen.index_sha256),  # another private commit
    ):
        with pytest.raises(dg.DiagnosisRefused, match="EVIDENCE_REFUSED: the dataset read again is not the frozen dataset"):
            dg.load_source_evidence(store, venues, frozen=other, units=dt.units_of)
    real_load = build.load_dataset

    def rebuilt(store):  # BUILD.json replaced after the runner's read: its record is the same, its bytes are not
        stored = real_load(store)
        return replace(stored, record_bytes=stored.record_bytes + b"\n")

    monkeypatch.setattr(build, "load_dataset", rebuilt)
    with pytest.raises(dg.DiagnosisRefused, match="EVIDENCE_REFUSED: the dataset read again is not the frozen dataset"):
        dg.load_source_evidence(store, venues, frozen=frozen, units=dt.units_of)
