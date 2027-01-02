"""POSTP1-003R3 stage 2a: the per-slot owner loop and its witness, the evidence units, the coverage and
warmup mappings, the closed projection and its disclosure table, and the sealed replay of R1's tiers."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from btc_predictor.config import load_strategy_config
from btc_predictor.research import prospective_integration_corpus as V
from btc_predictor.research import prospective_integration_evidence_sufficiency_v2 as G
from btc_predictor.research import prospective_r1_acceptance as A
from btc_predictor.research import prospective_r1_chronology as X
from btc_predictor.research import prospective_r1_metrics as T

ROOT = Path(__file__).resolve().parents[2]
LAUNCHER = ROOT / "btc_predictor" / "research" / "prospective_sufficiency_v2_launch.py"
FORBIDDEN_KEYS = {
    "numerator_hit", "numerator", "statistic", "aggregates", "evidence", "reason_codes", "state", "in_denominator",
    "in_universe", "universe_path", "notional", "position_notional", "regime", "envelope", "permission", "anchor",
    "inputs", "trade_action_reproduction", "candidate_entry_sha256", "control_entry_sha256",
}


def _tracks(tier: str, last=None):
    source = A._tier_source(tier)
    genesis, bound = A._TIER_BOUNDS[tier]
    config = load_strategy_config()
    tracks = {
        role: X.run_track_chronology(role=role, genesis_cutoff=genesis, last_decision=last or bound, inputs=source, config=config)
        for role in (T.CONTROL, T.CANDIDATE)
    }
    return SimpleNamespace(source=source, control=tracks[T.CONTROL], candidate=tracks[T.CANDIDATE])


@pytest.fixture(scope="module")
def tier1():
    return _tracks(A.TIER_CHAIN)


@pytest.fixture(scope="module")
def tier2():
    run = _tracks(A.TIER_EVALUABLE)
    run.records = G.blind_slot_records(control=run.control, candidate=run.candidate, stop_source=run.source)
    run.projection = G.project_slots(run.records, control=run.control, candidate=run.candidate, path=G.SYNTHETIC_ACCEPTANCE_REPLAY,
                                     epoch_id="SYNTHETIC_TEST_EPOCH", source_sha256="a" * 64, synthetic=True)
    return run


def _keys(value, found=None):
    found = set() if found is None else found
    if isinstance(value, dict):
        for key, item in value.items():
            found.add(key)
            _keys(item, found)
    elif isinstance(value, list):
        for item in value:
            _keys(item, found)
    return found


# ---------------------------------------------------------------------------
# G5: the loop and its witness
# ---------------------------------------------------------------------------


def test_the_slot_loop_equals_r1_s_public_replay_on_both_tiers(tier1, tier2) -> None:
    for run in (tier1, tier2):
        witness = G.slot_loop_witness(control=run.control, candidate=run.candidate, stop_source=run.source)
        assert witness["held"] is True
        assert witness["stop_slots"] == len(run.control.entries)
        assert witness["daily_slots"] == sum(1 for entry in run.control.entries if entry["daily"] is not None)
        assert set(witness) == {"daily_slots", "held", "stop_slots"}  # no outcome-bearing digest


def test_the_witness_holds_on_a_truncated_prefix() -> None:
    # GD-9: matching chronology horizons, since the reproduction evidence reads later entries
    genesis, _ = A._TIER_BOUNDS[A.TIER_EVALUABLE]
    run = _tracks(A.TIER_EVALUABLE, last=genesis + timedelta(days=9))
    witness = G.slot_loop_witness(control=run.control, candidate=run.candidate, stop_source=run.source)
    assert witness["held"] is True and witness["daily_slots"] == 10


def test_a_loop_other_than_r1_s_refuses_the_witness(tier1, monkeypatch: pytest.MonkeyPatch) -> None:
    real = G.blind_slot_records

    def moved(**kwargs):
        records = copy.deepcopy(real(**kwargs))
        records["stop_slots"][0]["metrics"][V.GAP_THROUGH_METRIC]["universe_path"] = []
        return records

    monkeypatch.setattr(G, "blind_slot_records", moved)
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="stop_slots differ from build_metric_evidence"):
        G.slot_loop_witness(control=tier1.control, candidate=tier1.candidate, stop_source=tier1.source)


def test_the_loop_runs_where_r1_s_public_replay_refuses_real_data(tier1) -> None:
    # G5: R1's public replay refuses real data before sufficiency; the loop computes no aggregate
    with pytest.raises(V.CollectionNotAuthorizedError):
        T.build_metric_evidence(control=tier1.control, candidate=tier1.candidate, stop_source=tier1.source, synthetic=False)
    records = G.blind_slot_records(control=tier1.control, candidate=tier1.candidate, stop_source=tier1.source)
    assert set(records) == {"daily_slots", "stop_slots"}


# ---------------------------------------------------------------------------
# G6: the warmup mapping and the evaluation start
# ---------------------------------------------------------------------------


def test_the_warmup_mapping_covers_exactly_v1_s_33_requirements() -> None:
    mapping = G.warmup_mapping()
    rows = V.warmup_history_contract()["rows"]
    assert set(mapping["requirements"]) == set(rows) and len(rows) == 33
    assert set(mapping["requirements"]) == set(G.certified_r1_child("composition_contract")["feature_names"])
    assert mapping["not_applicable_rows"] == []
    assert mapping["v1_warmup_rule"] == V.WARMUP_EVALUABILITY_RULE
    assert {name for name, row in mapping["requirements"].items() if row["owner_completeness"]} == set(G.OWNER_CROSS_CHECK)
    # S2A-1: each row carries its own components and V1's predicate text; G11's correction is recorded
    assert mapping["requirements"]["REGIME_SCORE"]["components"] == ["FLOW_SCORE", "POSITIONING_SCORE", "TREND_SCORE", "VOLATILITY_SCORE"]
    assert mapping["requirements"]["VOL_COMPRESSION_RATIO"]["components"] == ["RV_60", "RV_7"]
    assert "RV_20" in mapping["requirements"]["VOL_COMPRESSION_RATIO"]["v1_predicate"]
    assert mapping["compression_correction"]["ruling"].startswith("G11")
    assert mapping["requirements"]["OI_INTENSITY_PERCENTILE_180D"]["owner_completeness"] == ["open_interest_intensity", "OI_INTENSITY"]
    assert mapping["requirements"]["OI_INTENSITY"]["owner_completeness"] is None


def _decision(tier2, **features):
    decision = copy.deepcopy(next(entry["decision"] for entry in tier2.control.entries if entry["decision"]))
    assert set(G.warmup_standing(decision).values()) == {G.WARMUP_MET}
    for name, value in features.items():
        decision["features"][name] = value
    return decision


def test_a_partial_positioning_result_is_a_standing_not_a_refusal(tier2) -> None:
    # S2A-1: the current intensity present before its percentile is evaluable; the owner result incomplete
    decision = _decision(tier2, OI_INTENSITY_PERCENTILE_180D=None)
    decision["owner_results"]["open_interest_intensity"]["complete"] = False
    standing = G.warmup_standing(decision)
    assert standing["OI_INTENSITY"] == G.WARMUP_MET and standing["OI_INTENSITY_PERCENTILE_180D"] == G.WARMUP_UNMET
    # S2A-R1-1: R1's leverage-health input comes from the percentile, so positioning follows it
    assert standing["POSITIONING_SCORE"] == standing["REGIME_SCORE"] == G.WARMUP_UNMET


def test_a_guarded_health_is_unmet_not_a_refusal(tier2) -> None:
    # S2A-R1-1: the owner reports complete, R1's zero-variance guard withholds the z-score and the health
    decision = _decision(tier2, FUTURES_BASIS_ZSCORE_180D=None, FUTURES_BASIS_HEALTH=None)
    assert decision["owner_results"]["futures_basis_health"]["complete"] is True
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="no value and no recorded guard"):
        G.warmup_standing(decision)
    decision["guard_refusals"] = [{"guard_id": "FUTURES_BASIS_ZERO_VARIANCE_GUARD_V1", "history_observation_count": 30,
                                   "observation_time": "2025-04-18T00:00:00+00:00", "owner": "futures_basis_health",
                                   "reason_code": "FUTURES_BASIS_ZERO_VARIANCE"}]
    standing = G.warmup_standing(decision)
    assert standing["FUTURES_BASIS_HEALTH"] == standing["FUTURES_BASIS_ZSCORE_180D"] == G.WARMUP_UNMET
    assert standing["POSITIONING_SCORE"] == G.WARMUP_UNMET and standing["FUTURES_BASIS_AVG"] == G.WARMUP_MET


def test_a_value_from_an_incomplete_owner_refuses(tier2) -> None:
    decision = _decision(tier2)
    decision["owner_results"]["rv_20"]["complete"] = False
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="RV_20 has a value but its owner result is incomplete"):
        G.warmup_standing(decision)


def test_g11_s_non_zero_rv60_is_in_the_predicate(tier2) -> None:
    decision = _decision(tier2, RV_60="0")
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="has a value over a zero RV_60"):
        G.warmup_standing(decision)
    decision = _decision(tier2, RV_60="0", VOL_COMPRESSION_RATIO=None)
    decision["owner_results"]["volatility_compression"]["complete"] = False
    standing = G.warmup_standing(decision)
    assert standing["VOL_COMPRESSION_RATIO"] == standing["VOLATILITY_SCORE"] == G.WARMUP_UNMET


def test_a_composite_follows_its_components(tier2) -> None:
    # the core ETF flow score present, V1's full-flow component CVD absent: the flow row, and regime, are unmet
    decision = _decision(tier2, CVD_SPREAD=None)
    decision["owner_results"]["cvd_spread"]["complete"] = False
    standing = G.warmup_standing(decision)
    assert decision["features"]["FLOW_SCORE"] is not None
    assert standing["FLOW_SCORE"] == standing["REGIME_SCORE"] == standing["REGIME_SMOOTHED_SCORE"] == G.WARMUP_UNMET
    assert standing["TREND_SCORE"] == G.WARMUP_MET


def test_compression_follows_the_certified_owner_s_inputs(tier2) -> None:
    # G11: RV_7 and RV_60; RV_20 is required through its own row, and the percentile's
    decision = _decision(tier2, RV_60=None)
    decision["owner_results"]["rv_60"]["complete"] = False
    standing = G.warmup_standing(decision)
    assert standing["VOL_COMPRESSION_RATIO"] == standing["VOLATILITY_SCORE"] == G.WARMUP_UNMET
    decision = _decision(tier2, RV_20=None)
    decision["owner_results"]["rv_20"]["complete"] = False
    standing = G.warmup_standing(decision)
    assert standing["VOL_COMPRESSION_RATIO"] == G.WARMUP_MET
    assert standing["RV_20"] == standing["VOL_PERCENTILE_2Y"] == G.WARMUP_UNMET


def test_the_evaluation_start_is_the_first_jointly_warmed_decision(tier1, tier2) -> None:
    assert G.evaluation_start(tier1.control, tier1.candidate) is None  # three days never warm
    start = G.evaluation_start(tier2.control, tier2.candidate)
    decided = [entry for entry in tier2.control.entries if entry["daily"] is not None]
    assert start == decided[0]["decision_time"]
    for entry in decided:
        if entry["decision_time"] == start:
            assert set(G.warmup_standing(entry["decision"]).values()) == {G.WARMUP_MET}


def _chronology(entries):
    return SimpleNamespace(entries=entries)


def test_an_absent_structure_cannot_advance_the_start(tier2) -> None:
    control = copy.deepcopy(list(tier2.control.entries))
    candidate = copy.deepcopy(list(tier2.candidate.entries))
    decided = [index for index, entry in enumerate(control) if entry["daily"] is not None]
    first = decided[0]
    control[first]["decision"]["features"]["STRUCTURE_SCORE"] = None  # no complete stop geometry
    start = G.evaluation_start(_chronology(control), _chronology(candidate))
    assert start is not None and start > control[first]["decision_time"]
    # an incomplete trend prerequisite likewise
    control = copy.deepcopy(list(tier2.control.entries))
    control[first]["decision"]["features"]["MOMENTUM_12W"] = None
    assert G.evaluation_start(_chronology(control), _chronology(candidate)) > control[first]["decision_time"]


def test_a_decision_whose_value_and_owner_disagree_refuses(tier2) -> None:
    decision = copy.deepcopy(next(entry["decision"] for entry in tier2.control.entries if entry["decision"]))
    assert set(G.warmup_standing(decision).values()) == {G.WARMUP_MET}
    decision["features"]["RV_20"] = None  # its owner says complete
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="RV_20's complete owner result has no value and no recorded guard"):
        G.warmup_standing(decision)
    decision = copy.deepcopy(next(entry["decision"] for entry in tier2.control.entries if entry["decision"]))
    decision["owner_results"].pop("rv_20")
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="has a value but its owner result rv_20 is absent"):
        G.warmup_standing(decision)
    assert set(G.warmup_standing(None).values()) == {G.WARMUP_UNMET}


# ---------------------------------------------------------------------------
# GD-5, GD-R1-4, GD-R2-4: coverage
# ---------------------------------------------------------------------------


def test_the_coverage_mapping_is_exhaustive_and_equivalent_to_the_carried_policy() -> None:
    mapping = G.coverage_mapping()
    assert set(mapping["reason_coverage"]) == set(T.REASON_VOCABULARY) and len(T.REASON_VOCABULARY) == 16
    assert set(mapping["reason_coverage"].values()) <= set(G.V1_REPLAYED) | set(G.V1_FAILURES)
    legitimate = {reason for reason, category in mapping["reason_coverage"].items() if category == G.V1_NOT_COMPARABLE}
    assert legitimate == {"CONTROL_TRACK_HAS_NO_ACTIVE_STOP", "ONE_TRACK_POSITION_ACTIVE_ONE_TRACK_FLAT",
                          "ONE_TRACK_PRODUCED_NO_POSITIVE_RISK_SIZE"}
    assert mapping["carried_coverage_policy_sha256"] == G.v1_child("coverage_policy.json")["definition_sha256"]


def _record(state, reasons=(), in_denominator=False):
    return {"in_denominator": in_denominator, "reason_codes": list(reasons), "state": state}


@pytest.mark.parametrize(
    ("record", "hard", "expected"),
    [
        (_record("EVALUATED", in_denominator=True), False, G.V1_EVALUATED),
        (_record("EVALUATED", in_denominator=True), True, G.V1_DATA_QUALITY_FAIL),  # a hard failure under EVALUATED
        (_record("EVALUATED"), False, G.V1_NOT_IN_UNIVERSE),
        (_record("NOT_COMPARABLE", ["CONTROL_TRACK_HAS_NO_ACTIVE_STOP"]), False, G.V1_NOT_COMPARABLE),
        (_record("NOT_COMPARABLE", ["CONTROL_TRACK_HAS_NO_ACTIVE_STOP", "EXOGENOUS_INPUT_DIVERGED"]), False, G.V1_SOURCE_UNAVAILABLE),
        (_record("NOT_COMPARABLE", ["PROVIDER_QUORUM_ABSENT"]), False, G.V1_SOURCE_UNAVAILABLE),
        (_record("REFERENCE_UNAVAILABLE", ["CONTROL_REFERENCE_UNAVAILABLE", "EXOGENOUS_INPUT_DIVERGED"]), False, G.V1_REFERENCE_UNAVAILABLE),
        (_record("NOT_EVALUABLE", ["REQUIRED_INPUT_NOT_YET_AVAILABLE_AT_DECISION_TIME"]), False, G.V1_PIT_INVALID),
    ],
)
def test_the_coverage_precedence(record, hard: bool, expected: str) -> None:
    assert G._coverage_class(record, hard_failure=hard) == expected


def test_a_state_without_its_reasons_or_an_unknown_reason_refuses() -> None:
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="state and reasons disagree"):
        G._coverage_class(_record("NOT_COMPARABLE"), hard_failure=False)
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="outside the coverage mapping"):
        G._coverage_class(_record("NOT_COMPARABLE", ["A_NEW_REASON"]), hard_failure=False)
    # S2A-5: with a hard failure too, the unmapped reason still refuses
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="outside the coverage mapping"):
        G._coverage_class(_record("EVALUATED", ["A_NEW_REASON"], in_denominator=True), hard_failure=True)


def test_a_daily_hard_quality_failure_is_not_covered(tier2, monkeypatch: pytest.MonkeyPatch) -> None:
    # the openings come from the real recomputed chronology; only the decision records are changed
    openings = G.control_openings(tier2.control)
    monkeypatch.setattr(G, "control_openings", lambda control: openings)
    control = copy.deepcopy(list(tier2.control.entries))
    index = next(i for i, entry in enumerate(control) if entry["daily"] is not None and entry["decision_time"] > tier2.projection["evaluation_start"])
    control[index]["decision"]["data_quality"]["data_quality_fail"] = True
    moved = G.project_slots(tier2.records, control=_chronology(control), candidate=tier2.candidate, path=G.SYNTHETIC_ACCEPTANCE_REPLAY,
                            epoch_id="SYNTHETIC_TEST_EPOCH", source_sha256="a" * 64, synthetic=True)
    slot = next(s for s in moved["slots"] if s["cadence"] == G.CADENCE_DAILY and s["decision_time"] == control[index]["decision_time"])
    assert {item["category"] for item in slot["metrics"].values()} == {G.PUBLIC_NOT_COVERED}


def test_hourly_slots_between_decisions_take_their_own_stop_evidence(tier2) -> None:
    hourly = [slot for slot in tier2.projection["slots"] if slot["cadence"] == G.CADENCE_HOURLY and slot["standing"] == G.STANDING_EVALUATION]
    not_covered = [slot for slot in hourly if slot["metrics"][V.GAP_THROUGH_METRIC]["category"] == G.PUBLIC_NOT_COVERED]
    assert not_covered and len(not_covered) < len(hourly)  # some hours lack their stop evidence, most do not
    missing = {s["slot_id"] for s in not_covered}
    for record in tier2.records["stop_slots"]:
        if record["slot_id"] in missing:
            assert any(G.REASON_COVERAGE[r] in G.V1_FAILURES for r in record["metrics"][V.GAP_THROUGH_METRIC]["reason_codes"])


@pytest.mark.parametrize(("covered", "scheduled", "holds"), [(99, 100, True), (98, 100, False), (381, 7601, False), (0, 0, False), (100, 100, True)])
def test_the_coverage_rule_is_exact_integer_arithmetic(covered: int, scheduled: int, holds: bool) -> None:
    assert G.coverage_holds(covered, scheduled) is holds


# ---------------------------------------------------------------------------
# Units
# ---------------------------------------------------------------------------


def test_the_units_follow_the_re_derived_policy(tier2) -> None:
    opening = {"event_time": "2025-05-04T02:00:00+00:00", "source_record_id": "r1:CONTROL_REFERENCE:entry:x"}
    again = {"event_time": "2025-06-01T02:00:00+00:00", "source_record_id": "r1:CONTROL_REFERENCE:entry:y"}
    stop = V.GAP_THROUGH_METRIC
    assert G.dependence_unit(stop, epoch_id="E", opening=opening) == G.dependence_unit(stop, epoch_id="E", opening=dict(opening))
    assert G.dependence_unit(stop, epoch_id="E", opening=opening) != G.dependence_unit(stop, epoch_id="E", opening=again)  # re-entry
    assert G.dependence_unit(stop, epoch_id="E", opening=opening) != G.dependence_unit(stop, epoch_id="F", opening=opening)
    assert G.dependence_unit(V.SETUP_METRIC, epoch_id="E", slot_id="s") == "s"
    assert G.dependence_unit(V.RISK_SIZE_METRIC, epoch_id="E", slot_id="s") != G.dependence_unit(V.RISK_SIZE_METRIC, epoch_id="F", slot_id="s")
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="no control position episode"):
        G.dependence_unit(stop, epoch_id="E", opening=None)
    # on tier 2, one control episode: every counted stop slot of a metric carries its one unit
    for metric in T.STOP_METRICS:
        units = {s["metrics"][metric]["unit"] for s in tier2.projection["slots"] if s["cadence"] == G.CADENCE_HOURLY
                 and s["metrics"][metric]["category"] == G.PUBLIC_COUNTED}
        assert len(units) == 1


def test_the_control_openings_read_every_episode_s_opening(tier2) -> None:
    openings = G.control_openings(tier2.control)
    assert len(openings) == len(tier2.control.entries)
    distinct = {(o["event_time"], o["source_record_id"]) for o in openings if o is not None}
    assert len(distinct) == 1 and any(o is None for o in openings)


# ---------------------------------------------------------------------------
# G7: the closed projection and the seal
# ---------------------------------------------------------------------------


def test_the_projection_is_closed_at_every_depth(tier2) -> None:
    projection = tier2.projection
    G.check_projection(projection)
    assert not (_keys(projection) & FORBIDDEN_KEYS)
    assert projection["disclosure_table_sha256"] == G.disclosure_table()["definition_sha256"]
    for edit, match in [
        (lambda p: p["slots"][0].__setitem__("note", 1), "closed fields"),
        (lambda p: next(item for slot in p["slots"] for item in slot["metrics"].values()
                        if item["category"] != G.PUBLIC_COUNTED).__setitem__("unit", "x"), "exactly on a COUNTED"),
        (lambda p: next(item for slot in p["slots"] for item in slot["metrics"].values()
                        if item["category"] == G.PUBLIC_COUNTED).__setitem__("unit", None), "exactly on a COUNTED"),
        (lambda p: p["slots"][-1]["metrics"][next(iter(p["slots"][-1]["metrics"]))].__setitem__("category", "EVALUATED"), "public category"),
    ]:
        moved = copy.deepcopy(projection)
        edit(moved)
        moved["record_sha256"] = G.C._digest({k: v for k, v in moved.items() if k != "record_sha256"})
        with pytest.raises(G.SufficiencyGovernanceV2Refused, match=match):
            G.check_projection(moved)


def test_paired_hidden_outcomes_give_byte_identical_projections(tier2) -> None:
    # the same permitted facts, every hidden outcome changed: the projection does not move
    hidden = copy.deepcopy(tier2.records)
    for slot in hidden["daily_slots"] + hidden["stop_slots"]:
        for record in slot["metrics"].values():
            if isinstance(record.get("numerator_hit"), bool):
                record["numerator_hit"] = not record["numerator_hit"]
            record["evidence"] = {"changed": True}
            record["reason_codes"] = [{"ONE_TRACK_POSITION_ACTIVE_ONE_TRACK_FLAT": "ONE_TRACK_PRODUCED_NO_POSITIVE_RISK_SIZE"}.get(r, r)
                                      for r in record["reason_codes"]]
        slot.pop("trade_action_reproduction", None)
    moved = G.project_slots(hidden, control=tier2.control, candidate=tier2.candidate, path=G.SYNTHETIC_ACCEPTANCE_REPLAY,
                            epoch_id="SYNTHETIC_TEST_EPOCH", source_sha256="a" * 64, synthetic=True)
    assert json.dumps(moved, sort_keys=True) == json.dumps(tier2.projection, sort_keys=True)


def test_a_projection_s_path_and_synthetic_standing_must_agree(tier2) -> None:
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="path and its synthetic standing disagree"):
        G.project_slots(tier2.records, control=tier2.control, candidate=tier2.candidate, path=G.SYNTHETIC_ACCEPTANCE_REPLAY,
                        epoch_id="E", source_sha256="a" * 64, synthetic=False)


def test_the_progress_is_derived_from_the_projection_alone(tier2) -> None:
    progress = G.projection_progress(tier2.projection)
    assert set(progress) == set(V.TARGET_METRICS)
    # an independent count from R1's own records and the warmup standings: a decision metric counts
    # where R1 puts it in its denominator, neither track's quality failed, and all 33 are met on both
    entries = {entry["decision_time"]: (entry, other) for entry, other in zip(tier2.control.entries, tier2.candidate.entries)}
    start = tier2.projection["evaluation_start"]
    for metric in T.DAILY_METRICS:
        expected = 0
        for slot in tier2.records["daily_slots"]:
            if slot["decision_time"] < start:
                continue
            pair = entries[slot["decision_time"]]
            warm = all(v == G.WARMUP_MET for e in pair for v in G.warmup_standing(e["decision"]).values())
            quality = not any(e["decision"] is not None and e["decision"]["data_quality"]["data_quality_fail"] for e in pair)
            expected += int(slot["metrics"][metric]["in_denominator"] and warm and quality)
        assert progress[metric]["raw_counted"] == expected, metric
    assert progress[V.REGIME_METRIC]["distinct_units"] == progress[V.REGIME_METRIC]["raw_counted"] > 0
    assert progress[V.SETUP_METRIC]["scheduled"] == 62
    assert not G.coverage_holds(progress[V.SETUP_METRIC]["covered"], progress[V.SETUP_METRIC]["scheduled"])


# ---------------------------------------------------------------------------
# The sealed process
# ---------------------------------------------------------------------------


def _launch(*arguments: str, cwd: Path) -> tuple[int, dict, str]:
    environment = {key: value for key, value in os.environ.items() if not key.startswith(("PYTHON", "COVERAGE"))}
    result = subprocess.run([sys.executable, "-I", "-S", "-B", str(LAUNCHER), *arguments], cwd=cwd, env=environment,
                            capture_output=True, text=True, timeout=3000)
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    assert len(lines) == 1, result.stderr[-2000:]
    return result.returncode, json.loads(lines[0]), result.stderr


def test_the_sealed_acceptance_replay_returns_only_the_closed_projection(tmp_path: Path) -> None:
    code, out, stderr = _launch("acceptance", A.TIER_CHAIN, cwd=tmp_path)
    assert code == 0, out
    assert set(out) == {"command", "manifest_sha256", "progress", "projection", "witness"}
    G.check_sealed_response(out, tier=A.TIER_CHAIN, manifest_sha256=out["manifest_sha256"])  # S2A-3, S2A-R1-3
    assert not (_keys(out["projection"]) & FORBIDDEN_KEYS) and not (_keys(out["progress"]) & FORBIDDEN_KEYS)
    assert out["witness"] == {"daily_slots": 3, "held": True, "stop_slots": 49}
    assert stderr == "" and list(tmp_path.iterdir()) == []
    # the launched process and an in-process replay give one projection
    assert out["projection"] == G.sealed_acceptance_replay(A.TIER_CHAIN)["projection"]


def test_a_sealed_refusal_carries_only_a_fixed_code(tmp_path: Path) -> None:
    code, out, stderr = _launch("acceptance", "NO_SUCH_TIER", cwd=tmp_path)
    assert code == 2 and out == {"detail": "SufficiencyGovernanceV2Refused", "refused": "SEALED_REPLAY_REFUSED"}
    assert stderr == ""


def test_the_sealed_replay_of_tier_2_gives_the_in_process_progress(tmp_path: Path, tier2) -> None:
    code, out, stderr = _launch("acceptance", A.TIER_EVALUABLE, cwd=tmp_path)
    assert code == 0, out
    G.check_projection(out["projection"])
    assert not (_keys(out["projection"]) & FORBIDDEN_KEYS)
    assert out["witness"]["held"] is True and out["witness"]["stop_slots"] == 1465
    # the counts depend on no epoch or source identity, so the in-process projection's progress is the same
    assert out["progress"] == G.projection_progress(tier2.projection)
    assert out["projection"]["epoch_id"] == f"SYNTHETIC_ACCEPTANCE_{A.TIER_EVALUABLE}" and out["projection"]["synthetic"] is True
    assert stderr == "" and list(tmp_path.iterdir()) == []


def test_a_later_unmet_requirement_is_not_covered(tier2) -> None:
    # S2A-2: on 2025-06-05 the candidate's STRUCTURE_SCORE is absent; no decision metric counts there
    moment = "2025-06-05T00:05:00+00:00"
    candidate = next(entry for entry in tier2.candidate.entries if entry["decision_time"] == moment and entry["daily"] is not None)
    assert candidate["decision"]["features"]["STRUCTURE_SCORE"] is None
    slot = next(s for s in tier2.projection["slots"] if s["cadence"] == G.CADENCE_DAILY and s["decision_time"] == moment)
    assert slot["standing"] == G.STANDING_EVALUATION
    assert {item["category"] for item in slot["metrics"].values()} == {G.PUBLIC_NOT_COVERED}
    # R1's own performance record is untouched: its regime comparison there is still in R1's denominator
    record = next(s for s in tier2.records["daily_slots"] if s["decision_time"] == moment)
    assert record["metrics"][V.REGIME_METRIC]["in_denominator"] is True
    # and the start stands: it is not moved by the later unmet requirement
    assert tier2.projection["evaluation_start"] < moment


def test_a_later_unmet_requirement_ranks_after_quality_before_reasons() -> None:
    evaluated = _record("EVALUATED", in_denominator=True)
    assert G._coverage_class(evaluated, hard_failure=False, warmup_incomplete=True) == G.V1_WARMUP_INCOMPLETE
    assert G._coverage_class(evaluated, hard_failure=True, warmup_incomplete=True) == G.V1_DATA_QUALITY_FAIL
    legitimate = _record("NOT_COMPARABLE", ["CONTROL_TRACK_HAS_NO_ACTIVE_STOP"])
    assert G._coverage_class(legitimate, hard_failure=False, warmup_incomplete=True) == G.V1_WARMUP_INCOMPLETE


def _lifecycle_state(base: dict, transitions: list, quantity: str) -> dict:
    state = copy.deepcopy(base)
    state["lifecycle"]["transitions"] = transitions
    state["lifecycle"]["quantity"] = quantity
    return state


def test_the_traversal_reads_every_episode_through_adds_moves_exits_and_re_entries(tier2) -> None:
    # S2A-6: R1's real lifecycle records, their transitions extended through a second episode
    _, base, _ = next(item for item in X.states_at_slot_opens(tier2.control)
                      if item[1].get("lifecycle") and item[1]["lifecycle"]["transitions"])
    enter = base["lifecycle"]["transitions"][0]
    assert enter["event"] == X.ENTER and enter["accepted"] is True

    def step(event: str, time: str, source: str, accepted: bool = True) -> dict:
        return {**copy.deepcopy(enter), "accepted": accepted, "event": event, "event_time": time, "source_record_id": source}

    add = step("ADD", "2025-05-06T02:00:00+00:00", "add-1")
    move = step("STOP_MOVE", "2025-05-07T02:00:00+00:00", "move-1")
    exit_ = step("EXIT", "2025-05-09T02:00:00+00:00", "exit-1")
    refused = step(X.ENTER, "2025-05-10T02:00:00+00:00", "refused-entry", accepted=False)
    second = step(X.ENTER, "2025-05-12T02:00:00+00:00", "entry-2")
    flat = {**copy.deepcopy(base), "lifecycle": None}
    sequence = [
        flat,                                                             # before any position (a warmup slot)
        _lifecycle_state(base, [enter], "1"),                             # the first episode opens
        _lifecycle_state(base, [enter, add], "2"),                        # an ADD keeps it
        _lifecycle_state(base, [enter, add, move], "2"),                  # a STOP_MOVE keeps it
        _lifecycle_state(base, [enter, add, move, exit_], "0"),           # the EXIT closes it
        _lifecycle_state(base, [enter, add, move, exit_, refused], "0"),  # a refused ENTER opens nothing
        _lifecycle_state(base, [enter, add, move, exit_, refused, second], "1"),  # the re-entry opens a new one
    ]
    openings = G.openings_from_states(sequence)
    first = {"event_time": enter["event_time"], "source_record_id": enter["source_record_id"]}
    assert openings == [None, first, first, first, None, None, {"event_time": second["event_time"], "source_record_id": "entry-2"}]
    units = [G.dependence_unit(V.GAP_THROUGH_METRIC, epoch_id="E", opening=o) for o in openings if o is not None]
    assert len(set(units)) == 2  # one unit per episode: moves and adds never make another
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="no accepted opening ENTER"):
        G.openings_from_states([_lifecycle_state(base, [move], "1")])


def test_an_episode_opened_during_warmup_keeps_its_opening_after_the_start(tier2, monkeypatch: pytest.MonkeyPatch) -> None:
    # tier 2's control position opens on 2025-05-04; with the start moved past it, that episode opened
    # during warmup, and its stop slots counted after the start still carry the episode's one unit
    opening = next(o for o in G.control_openings(tier2.control) if o is not None)
    assert opening["event_time"].startswith("2025-05-04")
    counted_times = sorted(slot["decision_time"] for slot in tier2.projection["slots"] if slot["cadence"] == G.CADENCE_HOURLY
                           and slot["metrics"][V.GAP_THROUGH_METRIC]["category"] == G.PUBLIC_COUNTED)
    daily_times = [slot["decision_time"] for slot in tier2.projection["slots"] if slot["cadence"] == G.CADENCE_DAILY]
    # the start: the last daily decision after the opening and no later than the first counted stop slot
    late = max(time for time in daily_times if opening["event_time"] < time <= counted_times[0])
    monkeypatch.setattr(G, "evaluation_start", lambda control, candidate: late)
    moved = G.project_slots(tier2.records, control=tier2.control, candidate=tier2.candidate, path=G.SYNTHETIC_ACCEPTANCE_REPLAY,
                            epoch_id="SYNTHETIC_TEST_EPOCH", source_sha256="a" * 64, synthetic=True)
    assert moved["evaluation_start"] == late
    expected = G.dependence_unit(V.GAP_THROUGH_METRIC, epoch_id="SYNTHETIC_TEST_EPOCH", opening=opening)
    counted = [slot for slot in moved["slots"] if slot["cadence"] == G.CADENCE_HOURLY
               and slot["metrics"][V.GAP_THROUGH_METRIC]["category"] == G.PUBLIC_COUNTED]
    assert counted and all(slot["decision_time"] >= late for slot in counted)
    assert {slot["metrics"][V.GAP_THROUGH_METRIC]["unit"] for slot in counted} == {expected}
    assert all(slot["standing"] == G.STANDING_WARMUP for slot in moved["slots"] if slot["decision_time"] < late)


# ---------------------------------------------------------------------------
# S2A-3: the closed schema at every depth, and the whole response
# ---------------------------------------------------------------------------


def _resealed(projection: dict) -> dict:
    projection["record_sha256"] = G.C._digest({k: v for k, v in projection.items() if k != "record_sha256"})
    return projection


def _first(projection: dict, cadence: str, category: str | None = None) -> tuple[dict, dict]:
    for slot in projection["slots"]:
        if slot["cadence"] != cadence:
            continue
        for item in slot["metrics"].values():
            if category is None or item["category"] == category:
                return slot, item
    raise AssertionError("no such slot")


@pytest.mark.parametrize(
    ("edit", "match"),
    [
        (lambda p: p["slots"][0].__setitem__("manifest_sha256", {"nested": "object"}), "identities are canonical"),
        (lambda p: p["slots"].append(copy.deepcopy(p["slots"][-1])), "unique and in canonical order"),
        (lambda p: p["slots"].reverse(), "unique and in canonical order"),
        (lambda p: p.__setitem__("evaluation_start", p["slots"][3]["decision_time"]), "standing disagrees|one of its daily decisions"),
        (lambda p: p.__setitem__("synthetic", False), "path and its synthetic standing disagree"),
        (lambda p: p.__setitem__("coverage_mapping_sha256", "0" * 64), "coverage_mapping_sha256 is not the governance's"),
        (lambda p: p.__setitem__("epoch_id", ""), "names its epoch"),
        (lambda p: _first(p, G.CADENCE_DAILY, G.PUBLIC_COUNTED)[1].__setitem__("unit", "f" * 64), "not of its metric's form"),
        (lambda p: p["slots"][0].__setitem__("decision_time", "2025-04-19 00:05:00"), "instant and identities are canonical"),
    ],
)
def test_the_projection_check_is_closed_at_every_depth(tier2, edit, match: str) -> None:
    moved = copy.deepcopy(tier2.projection)
    edit(moved)
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match=match):
        G.check_projection(_resealed(moved))


def _response(run) -> dict:
    projection = G.project_slots(run.records, control=run.control, candidate=run.candidate, path=G.SYNTHETIC_ACCEPTANCE_REPLAY,
                                 epoch_id=G.acceptance_epoch(A.TIER_EVALUABLE), source_sha256=G.acceptance_source_sha256(A.TIER_EVALUABLE),
                                 synthetic=True)
    return {"command": "acceptance", "manifest_sha256": "e" * 64, "progress": G.projection_progress(projection),
            "projection": projection,
            "witness": {"daily_slots": sum(1 for s in projection["slots"] if s["cadence"] == G.CADENCE_DAILY), "held": True,
                        "stop_slots": sum(1 for s in projection["slots"] if s["cadence"] == G.CADENCE_HOURLY)}}


@pytest.mark.parametrize(
    ("edit", "match"),
    [
        (lambda r: r.__setitem__("note", 1), "exactly its closed fields"),
        (lambda r: r["witness"].__setitem__("stop_slots", 1), "witness is its held standing"),
        (lambda r: r["witness"].__setitem__("held", 1), "witness is its held standing"),
        (lambda r: r["progress"][V.REGIME_METRIC].__setitem__("raw_counted", 1000), "progress is not the projection's own"),
        (lambda r: r.__setitem__("manifest_sha256", "m"), "environment manifest"),
        (lambda r: r.__setitem__("manifest_sha256", "d" * 64), "verified environment manifest"),  # not the launch's
        # S2A-R1-3: a float standing for an equal integer count
        (lambda r: r["progress"][V.REGIME_METRIC].__setitem__("scheduled", float(r["progress"][V.REGIME_METRIC]["scheduled"])),
         "no canonical record holds"),
    ],
)
def test_the_whole_sealed_response_is_checked(tier2, edit, match: str) -> None:
    response = _response(tier2)
    G.check_sealed_response(response, tier=A.TIER_EVALUABLE, manifest_sha256="e" * 64)
    moved = copy.deepcopy(response)
    edit(moved)
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match=match):
        G.check_sealed_response(moved, tier=A.TIER_EVALUABLE, manifest_sha256="e" * 64)


def test_a_response_is_bound_to_its_requested_tier(tier2) -> None:
    response = _response(tier2)
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="not the requested tier's synthetic replay"):
        G.check_sealed_response(response, tier=A.TIER_CHAIN, manifest_sha256="e" * 64)
    # a projection marked production, resealed: a production projection is never an acceptance response
    moved = copy.deepcopy(response)
    moved["projection"]["path"], moved["projection"]["synthetic"] = G.PRODUCTION_CAPTURE_REPLAY, False
    _resealed(moved["projection"])
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="not the requested tier's synthetic replay"):
        G.check_sealed_response(moved, tier=A.TIER_EVALUABLE, manifest_sha256="e" * 64)


def _moved_slot(projection: dict, cadence: str, index: int = 1) -> dict:
    return [slot for slot in projection["slots"] if slot["cadence"] == cadence][index]


@pytest.mark.parametrize(
    ("edit", "match"),
    [
        # S2A-R1-2: a second identity at an already-accounted daily instant
        (lambda p: _moved_slot(p, G.CADENCE_DAILY).__setitem__("slot_id", "c" * 64), "not V1's canonical slot"),
        (lambda p: p["slots"].remove(_moved_slot(p, G.CADENCE_HOURLY, 5)), "not the complete scheduled census"),
        (lambda p: p["slots"].remove(_moved_slot(p, G.CADENCE_DAILY, 5)), "not exactly the daily decisions"),
        (lambda p: _moved_slot(p, G.CADENCE_HOURLY).__setitem__("manifest_sha256", "b" * 64), "manifest is not its derivation"),
    ],
)
def test_the_projection_s_accounting_is_canonical_and_complete(tier2, edit, match: str) -> None:
    moved = copy.deepcopy(tier2.projection)
    edit(moved)
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match=match):
        G.check_projection(_resealed(moved))


def test_a_risk_unit_is_its_derivation(tier2) -> None:
    moved = copy.deepcopy(tier2.projection)
    items = [slot["metrics"][V.RISK_SIZE_METRIC] for slot in moved["slots"] if slot["cadence"] == G.CADENCE_DAILY
             and slot["metrics"][V.RISK_SIZE_METRIC]["category"] == G.PUBLIC_COUNTED]
    assert items
    items[0]["unit"] = "a" * 64
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="risk unit is not its derivation"):
        G.check_projection(_resealed(moved))


# ---------------------------------------------------------------------------
# S2A-4: the sealed boundary, through the launched process, in a copied tree
# ---------------------------------------------------------------------------

import shutil  # noqa: E402

GOVERNANCE_FILE = Path("btc_predictor/research/prospective_integration_evidence_sufficiency_v2.py")
VERIFIER_FILE = Path("btc_predictor/research/prospective_sufficiency_v2_verify.py")
SECRET = "OUTCOME_BEARING_TEXT"


@pytest.fixture(scope="module")
def tree(tmp_path_factory):
    """A copy of the package and of the certified data the governance reads; its governance files are
    patched per case (stage 2a binds them to no frozen inventory yet; the freeze will)."""

    root = tmp_path_factory.mktemp("sealed_tree")
    shutil.copytree(ROOT / "btc_predictor", root / "btc_predictor", ignore=shutil.ignore_patterns("tests", "__pycache__", "*.pyc"))
    for folder in (G.V1_CORPUS_NAMESPACE, G.V1_GOVERNANCE_NAMESPACE, "prospective_evidence/us_equity_market_closure_table_v2"):
        shutil.copytree(ROOT / folder, root / folder)
    (root / G.CERTIFIED_R1_NAMESPACE).mkdir(parents=True)
    for name in ("protocol_definition.json", "scientific_closure_binding.json", "metric_layer_contract.json", "composition_contract.json"):
        shutil.copy(ROOT / G.CERTIFIED_R1_NAMESPACE / name, root / G.CERTIFIED_R1_NAMESPACE / name)
    return root


def _launch_in(root: Path, cwd: Path, *arguments: str) -> tuple[int, str, str]:
    environment = {key: value for key, value in os.environ.items() if not key.startswith(("PYTHON", "COVERAGE"))}
    result = subprocess.run([sys.executable, "-I", "-S", "-B", str(root / "btc_predictor/research/prospective_sufficiency_v2_launch.py"),
                             *arguments], cwd=cwd, env=environment, capture_output=True, text=True, timeout=3000)
    return result.returncode, result.stdout, result.stderr


def _patched(root: Path, path: Path, old: str, new: str):
    original = (root / path).read_text()
    assert original.count(old) == 1
    (root / path).write_text(original.replace(old, new))
    return original


_AFTER_PROJECTION = '''    return {"progress": projection_progress(projection), "projection": projection,'''


@pytest.mark.parametrize(
    ("path", "old", "new", "detail"),
    [
        (GOVERNANCE_FILE, _AFTER_PROJECTION,
         f"    raise ValueError('{SECRET} ' + json.dumps(records['stop_slots'][0]['metrics']))\n" + _AFTER_PROJECTION, "ValueError"),
        (GOVERNANCE_FILE, _AFTER_PROJECTION,
         f"    raise D.DriftRefused(D.VALUES_CHANGED, '{SECRET}')\n" + _AFTER_PROJECTION, "DRIFT_VALUES_CHANGED"),
        (GOVERNANCE_FILE, _AFTER_PROJECTION,
         f"    1 / 0  # {SECRET}\n" + _AFTER_PROJECTION, "ZeroDivisionError"),
        (VERIFIER_FILE, '''    drift = _drift()
    root = package_root()
    check_launch(root)
    check_guard()
    _snapshot()''', f'''    raise MaterialRefused(MATERIAL_REFUSED, "{SECRET}")'''.replace("\n", "") + "\n" + '''    drift = _drift()
    root = package_root()
    check_launch(root)
    check_guard()
    _snapshot()''', "GOVERNANCE_MATERIAL_CHANGED"),
    ],
)
def test_a_failure_during_or_after_the_replay_discloses_nothing(tree: Path, tmp_path: Path, path: Path, old: str, new: str, detail: str) -> None:
    original = _patched(tree, path, old, new)
    try:
        code, stdout, stderr = _launch_in(tree, tmp_path, "acceptance", A.TIER_CHAIN)
    finally:
        (tree / path).write_text(original)
    assert code == 2 and json.loads(stdout) == {"detail": detail, "refused": "SEALED_REPLAY_REFUSED"}
    assert stdout.count("\n") == 1 and stderr == "" and SECRET not in stdout + stderr
    assert list(tmp_path.iterdir()) == []


def test_the_sealed_process_prints_nothing_of_the_replay_itself(tree: Path, tmp_path: Path) -> None:
    # a print to Python's stdout, and a write straight to the process's stderr below Python's streams
    leak = (f"    print('{SECRET}', json.dumps(records['stop_slots'][0]['metrics']))\n"
            f"    with open('/dev/stderr', 'w') as _err: _err.write('{SECRET}')\n"
            f"    with open('/dev/stdout', 'w') as _out: _out.write('{SECRET}')\n")
    original = _patched(tree, GOVERNANCE_FILE, _AFTER_PROJECTION, leak + _AFTER_PROJECTION)
    try:
        code, stdout, stderr = _launch_in(tree, tmp_path, "acceptance", A.TIER_CHAIN)
    finally:
        (tree / GOVERNANCE_FILE).write_text(original)
    assert SECRET not in stdout + stderr and stderr == "" and stdout.count("\n") == 1, (code, stdout[:300])
    assert code == 0, stdout[:300]
    out = json.loads(stdout)
    G.check_sealed_response(out, tier=A.TIER_CHAIN, manifest_sha256=out["manifest_sha256"])


def test_paired_hidden_outcomes_give_one_launched_projection(tree: Path, tmp_path: Path) -> None:
    # the launched process itself, its replay's hidden outcomes all flipped before the projection
    code, baseline, _ = _launch_in(tree, tmp_path, "acceptance", A.TIER_CHAIN)
    assert code == 0
    flip = ('''    records = blind_slot_records(control=tracks[T.CONTROL], candidate=tracks[T.CANDIDATE], stop_source=source)\n''',
            '''    records = blind_slot_records(control=tracks[T.CONTROL], candidate=tracks[T.CANDIDATE], stop_source=source)\n'''
            '''    for _slot in records["daily_slots"] + records["stop_slots"]:\n'''
            '''        for _record in _slot["metrics"].values():\n'''
            '''            if isinstance(_record.get("numerator_hit"), bool):\n'''
            '''                _record["numerator_hit"] = not _record["numerator_hit"]\n'''
            '''            _record["evidence"] = {"changed": True}\n''')
    original = _patched(tree, GOVERNANCE_FILE, *flip)
    try:
        code, flipped, stderr = _launch_in(tree, tmp_path, "acceptance", A.TIER_CHAIN)
    finally:
        (tree / GOVERNANCE_FILE).write_text(original)
    assert code == 0 and stderr == ""
    assert json.loads(flipped)["projection"] == json.loads(baseline)["projection"]


# ---------------------------------------------------------------------------
# S2A-R1-4 and S2A-R1-5
# ---------------------------------------------------------------------------


_RECHECK = '''    drift = _drift()
    root = package_root()
    check_launch(root)
    check_guard()
    _snapshot()'''


@pytest.mark.parametrize(
    ("path", "old", "new", "detail"),
    [
        # a refusal class with a reason outside the closed vocabulary, raised after the replay
        (VERIFIER_FILE, _RECHECK, "    raise MaterialRefused('A_HARMLESS_UNLISTED_REASON', 'x')\n" + _RECHECK, "UNLISTED_REFUSAL"),
        # an exception class of the governance's own making, named after an outcome
        (GOVERNANCE_FILE, _AFTER_PROJECTION, f"    class {SECRET}(Exception): pass\n    raise {SECRET}()\n" + _AFTER_PROJECTION,
         "UNLISTED_FAILURE"),
    ],
)
def test_refusal_codes_come_from_a_closed_vocabulary(tree: Path, tmp_path: Path, path: Path, old: str, new: str, detail: str) -> None:
    original = _patched(tree, path, old, new)
    try:
        code, stdout, stderr = _launch_in(tree, tmp_path, "acceptance", A.TIER_CHAIN)
    finally:
        (tree / path).write_text(original)
    assert code == 2 and json.loads(stdout) == {"detail": detail, "refused": "SEALED_REPLAY_REFUSED"}, stdout
    assert stderr == "" and SECRET not in stdout


def test_paired_hidden_outcomes_on_counted_slots_give_one_launched_projection(tree: Path, tmp_path: Path, tier2) -> None:
    # S2A-R1-4: tier 2, whose counted slots carry real Boolean outcomes, flipped inside the launched process
    counted = [(slot, record) for slot in tier2.records["daily_slots"] + tier2.records["stop_slots"]
               for record in slot["metrics"].values() if isinstance(record.get("numerator_hit"), bool)]
    assert counted and any(record["numerator_hit"] for _, record in counted) and any(not record["numerator_hit"] for _, record in counted)
    assert any(item["category"] == G.PUBLIC_COUNTED for slot in tier2.projection["slots"] for item in slot["metrics"].values())
    code, baseline, _ = _launch_in(tree, tmp_path, "acceptance", A.TIER_EVALUABLE)
    assert code == 0
    flip = ('''    records = blind_slot_records(control=tracks[T.CONTROL], candidate=tracks[T.CANDIDATE], stop_source=source)\n''',
            '''    records = blind_slot_records(control=tracks[T.CONTROL], candidate=tracks[T.CANDIDATE], stop_source=source)\n'''
            '''    for _slot in records["daily_slots"] + records["stop_slots"]:\n'''
            '''        for _record in _slot["metrics"].values():\n'''
            '''            if isinstance(_record.get("numerator_hit"), bool):\n'''
            '''                _record["numerator_hit"] = not _record["numerator_hit"]\n'''
            '''            _record["evidence"] = {"changed": True}\n''')
    original = _patched(tree, GOVERNANCE_FILE, *flip)
    try:
        code, flipped, stderr = _launch_in(tree, tmp_path, "acceptance", A.TIER_EVALUABLE)
    finally:
        (tree / GOVERNANCE_FILE).write_text(original)
    assert code == 0 and stderr == ""
    assert json.loads(flipped)["projection"] == json.loads(baseline)["projection"]
    assert any(item["category"] == G.PUBLIC_COUNTED for slot in json.loads(baseline)["projection"]["slots"] for item in slot["metrics"].values())


def test_the_warmup_mapping_s_authorities_are_in_the_census_and_bound(monkeypatch: pytest.MonkeyPatch) -> None:
    from btc_predictor.research import prospective_sufficiency_v2_verify as VF

    files = VF.certified_data(G)
    assert f"{G.CERTIFIED_R1_NAMESPACE}/composition_contract.json" in files
    assert f"{G.V1_CORPUS_NAMESPACE}/warmup_history.json" in files
    mapping = G.warmup_mapping()
    assert mapping["certified_r1_composition_contract_sha256"] == G.certified_r1_child("composition_contract")["record_sha256"]
    # V1's live warmup rows moved, resealed by V1's own digest: the certified definition refuses them
    moved = copy.deepcopy(V.warmup_history_contract())
    moved["rows"]["RV_20"]["evaluability_predicate"] = "any close at all"
    moved["definition_sha256"] = G._digest({k: v for k, v in moved.items() if k != "definition_sha256"})
    monkeypatch.setattr(G._v1, "warmup_history_contract", lambda: moved)
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="not its certified warmup definition"):
        G.warmup_mapping()
