"""RBT-104-A2: add-on A2, the funding-extreme haircut (spec ``A2_FUNDING_EXTREME_HAIRCUT_V1``, policy V8 §9).

Every test is synthetic: hand-built funding rows and hourly bars, a throwaway
store and a throwaway public tree. No real-data value is read or computed, no
database or network is touched, and the holdout stays NOT COLLECTED.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import replace
from datetime import datetime, timedelta
from decimal import ROUND_DOWN, Context, Decimal, localcontext
from pathlib import Path
from types import SimpleNamespace

import pytest

from btc_predictor.backtest.costs import cost_profile
from btc_predictor.data.derivatives import FundingRate
from btc_predictor.features.positioning import funding_health
from btc_predictor.research_backtest import dataset_build as build
from btc_predictor.research_backtest import trend_core as tc
from btc_predictor.research_backtest import trend_engine as te
from btc_predictor.research_backtest import trend_publish as tp
from btc_predictor.research_backtest import trend_runner as tr
from btc_predictor.research_backtest.replay_inputs import DATA_WINDOW
from btc_predictor.tests import test_research_backtest_trend_report as rr
from btc_predictor.tests import test_research_backtest_trend_runner as rt
from btc_predictor.tests.rbt102_trend_fixtures import D, hourly_series, utc

REPOSITORY = Path(__file__).resolve().parents[2]
EIGHT = timedelta(hours=8)
MS = timedelta(milliseconds=1)
ZERO = timedelta(0)
DECISION = utc(2020, 9, 1)  # a decision instant, 00:00 UTC
CODE = "c" * 40
FULL = 561  # 187 days of settlements before t_D: every average in H is over a whole 7-day window
# alternating rates: each whole window holds 11 of one and 10 of the other, so the 7-day averages alternate
# 0.000043 and 0.000041 (mean 0.000042, population sd 0.000001), and the 20 settlements before t_D sum to 0.00084
A, B = "0.000063", "0.000021"


def row(t, rate, *, available=None):
    return FundingRate(
        observation_time=t,
        exchange="binance",
        symbol="BTCUSDT",
        instrument="BTCUSDT",
        funding_rate=D(rate),
        funding_interval_hours=D(8),
        provider="binance_public_data",
        source="synthetic",
        available_at=available or t,
        ingested_at=available or t,
    )


def settlements(end, count, rates=(A, B)):
    """``count`` settlements 8 hours apart, the last 8 hours before ``end``, cycling through ``rates``."""

    return [row(end - EIGHT * (count - index), rates[index % len(rates)]) for index in range(count)]


def state(rows, instant=DECISION):
    return te.a2_state(rows, instant)


def owner(rows, instant=DECISION):
    """The Phase-1 owner over the whole series, as spec §5 names it."""

    with localcontext(tc.NUMERIC_CONTEXT):
        return funding_health(rows, as_of=instant, average_window_days=7, zscore_window_days=180, min_zscore_observations=270)


# --- A2's owner: the rule (spec §2, §5) ----------------------------------------------------------------------


def test_a2_halves_the_target_at_a_z_score_of_two_and_not_below():
    history = settlements(DECISION, FULL)
    at_two = state([*history, row(DECISION, "0.000084")])  # its 7-day average is 0.000044: z = 2 exactly
    assert at_two == te.A2State(D("0.5"), D(2), DECISION, 540, None)
    below = state([*history, row(DECISION, "0.00008379")])  # 0.00004399: z = 1.99
    assert below == te.A2State(D(1), D("1.99"), DECISION, 540, None)


def test_a2_acts_on_the_average_relative_to_its_history_whatever_its_sign_and_never_on_a_low_extreme():
    # spec §1-§2: an average still negative but two standard deviations above its history halves the target
    negative = settlements(DECISION, FULL, ("-0.000021", "-0.000063"))  # averages -0.000041 and -0.000043
    high = state([*negative, row(DECISION, "0")])  # its average is -0.00004
    assert (high.multiplier, high.zscore) == (D("0.5"), D(2))
    # a low extreme never cuts, however far below its history it lies
    low = state([*settlements(DECISION, FULL), row(DECISION, "-0.000126")])  # 0.000034: z = -8
    assert (low.multiplier, low.zscore) == (D(1), D(-8))


def test_a2_needs_270_averages_of_history():
    short = state([*settlements(DECISION, 269), row(DECISION, "0.001")])
    assert short == te.A2State(D(1), None, DECISION, 269, te.A2_INSUFFICIENT_HISTORY)
    enough = state([*settlements(DECISION, 270), row(DECISION, "0.001")])
    assert (enough.multiplier, enough.history_count, enough.reason) == (D("0.5"), 270, None)


def test_a2_staleness_bound_is_strict():
    # spec §4: D - 24 hours < t_D <= D; a value exactly 24 hours old is stale
    def at_age(age):
        latest = DECISION - age
        return state([*settlements(latest, FULL), row(latest, "0.000084")])

    microsecond = timedelta(microseconds=1)
    assert at_age(timedelta(hours=24) - microsecond) == te.A2State(D("0.5"), D(2), DECISION - timedelta(hours=24) + microsecond, 540, None)
    for age in (timedelta(hours=24), timedelta(hours=24) + microsecond, timedelta(hours=40)):
        # spec §6, §9: a stale record keeps t_D, the history's count and the z that §5 defines; q stays 1
        stale = at_age(age)
        assert stale == te.A2State(D(1), D(2), DECISION - age, 540, te.A2_INPUT_STALE)
        assert stale.as_record() == {
            "multiplier": "1",
            "zscore": "2",
            "observation_time": (DECISION - age).isoformat(),
            "history_count": 540,
            "reason": te.A2_INPUT_STALE,
        }
    assert at_age(ZERO).multiplier == D("0.5")


def test_a2_reads_a_settlement_stamped_after_the_decision_only_from_its_stamp():
    # spec §12: a settlement stamped a millisecond after 00:00 is not available at the 00:00 decision, so the
    # latest value is the settlement 8 hours before
    history = settlements(DECISION, FULL)
    late = row(DECISION + MS, "0.000084")
    before = state([*history, late])
    assert (before.observation_time, before.history_count, before.reason) == (DECISION - EIGHT, 540, None)
    assert before.zscore in (D(1), D(-1)) and before.multiplier == 1
    # at the next decision it is t_D, still fresh; its history [t_D - 180 days, t_D) then starts a millisecond after
    # a settlement, which it leaves out
    after = state([*history, late], DECISION + te.DAY)
    found = owner([*history, late], DECISION + te.DAY)
    assert (after.observation_time, after.history_count, after.reason) == (DECISION + MS, 539, None)
    assert after.zscore == found.funding_zscore is not None


def test_a_seven_day_window_holds_21_or_22_settlements_by_their_stamps():
    # spec §12 (spec review F1): the window (t - 7 days, t] keeps its 21 settlements; the one 7 days before t
    # enters only when it is stamped further after its hour than t is
    def count(oldest, latest):
        rows = [row(DECISION - EIGHT * k + (oldest if k == 21 else ZERO), "0.0001") for k in range(1, 22)]
        rows.append(row(DECISION + latest, "0.0001"))
        return owner(rows, DECISION + timedelta(hours=1)).average_window_record_count

    assert {(oldest, latest): count(oldest, latest) for oldest in (ZERO, MS) for latest in (ZERO, MS)} == {
        (ZERO, ZERO): 21,
        (ZERO, MS): 21,
        (MS, ZERO): 22,
        (MS, MS): 21,
    }


def test_a2_stale_record_keeps_t_d_and_the_history_through_a_gap():
    latest = utc(2023, 8, 28)
    rows = [*settlements(latest, FULL), row(latest, "0.000084")]
    for days in (1, 2, 3, 4):
        assert state(rows, latest + te.DAY * days) == te.A2State(D(1), D(2), latest, 540, te.A2_INPUT_STALE)
    short = [*settlements(latest, 269), row(latest, "0.000084")]
    assert state(short, latest + te.DAY) == te.A2State(D(1), None, latest, 269, te.A2_INPUT_STALE)
    constant = [*settlements(latest, FULL, ("0.0001",)), row(latest, "0.0002")]
    assert state(constant, latest + te.DAY) == te.A2State(D(1), None, latest, 540, te.A2_INPUT_STALE)
    # a later row not yet available at D is not t_D: the latest available one is
    late = row(latest + EIGHT, "9", available=latest + te.DAY * 3)
    assert state([*rows, late], latest + te.DAY * 2).observation_time == latest
    assert state([*rows, late], latest + te.DAY * 3).observation_time == latest + EIGHT


def test_a2_reuses_the_owners_outcome_only_where_every_row_up_to_t_d_is_read():
    # one evaluation over many decisions, as a plan makes: a history row published four days late is read only
    # from then on, so the decisions sharing t_D before and after it differ, each as the owner gives it
    latest = utc(2023, 8, 28)
    late_time = latest - EIGHT * 3
    late = row(late_time, "0.004", available=latest + te.DAY * 4)
    rows = [*[item for item in settlements(latest, FULL) if item.observation_time != late_time], late, row(latest, "0.000084")]
    instants = [latest + te.DAY * days for days in range(1, 8)]
    found = te.a2_states(rows, instants)
    # in any order: an outcome kept from a later decision is never reused at an earlier one that reads less
    assert te.a2_states(rows, instants[::-1]) == found
    for instant in instants:
        expected = owner(rows, instant)
        assert (found[instant].zscore, found[instant].observation_time, found[instant].history_count) == (
            expected.funding_zscore, expected.observation_time, expected.history_observation_count
        )
        assert found[instant] == te.a2_state(rows, instant) and found[instant].reason == te.A2_INPUT_STALE
    before, after = found[instants[0]], found[instants[-1]]
    assert (before.history_count, after.history_count) == (539, 540) and before.zscore != after.zscore


def test_a2_drops_out_when_its_input_is_missing_or_its_history_constant():
    rows = [*settlements(DECISION, FULL), row(DECISION, "0.000084")]
    assert state(rows, DECISION - te.DAY * 200) == te.A2State(D(1), None, None, None, te.A2_INPUT_MISSING)
    assert state([], DECISION) == te.A2State(D(1), None, None, None, te.A2_INPUT_MISSING)
    # the owner itself finds no spread
    constant = [*settlements(DECISION, FULL, ("0.0001",)), row(DECISION, "0.0003")]
    assert owner(constant).funding_zscore is None
    assert state(constant) == te.A2State(D(1), None, DECISION, 540, te.A2_ZERO_VARIANCE)


BIG = D("123456789012.123456789012345678")  # 30 significant digits: the core's 28-digit context rounds their sums
with localcontext(Context(prec=80)):  # exact, unlike the default 28-digit context
    BIG_HIGH, BIG_OFF, BIG_UP = BIG + 1, BIG + D("1e-18"), BIG + D("2.19")


def test_a2_drops_out_for_an_exactly_constant_history_whatever_the_owners_rounding():
    # spec §5 (A1's form after A1's code review): the owner's 28-digit arithmetic gives these constant histories a
    # spread, as averages over windows of different lengths round differently, and gives a z; A2 checks each 7-day
    # average exactly, from the rates themselves, so sd(H) = 0 and it drops out with q = 1
    for history, count in ((BIG, 300), (D(1) / D(3), 300), (BIG, FULL)):
        rows = [*settlements(DECISION, count, (history,)), row(DECISION, BIG_UP)]
        expected = te.A2State(D(1), None, DECISION, min(count, 540), te.A2_ZERO_VARIANCE)
        assert state(rows) == expected
    partial = [*settlements(DECISION, 300, (BIG,)), row(DECISION, BIG_UP)]
    assert owner(partial).funding_zscore is not None  # so the exact check, not the owner, decides this case
    # one rate 1e-18 apart is a spread: z stays the owner's
    off = settlements(DECISION, 300, (BIG,))
    off[150] = row(off[150].observation_time, BIG_OFF)
    rows = [*off, row(DECISION, BIG_UP)]
    found, expected = state(rows), owner(rows)
    assert expected.funding_zscore is not None
    assert found == te.A2State(D("0.5") if expected.funding_zscore >= 2 else D(1), expected.funding_zscore, DECISION, 300, None)


def test_a2s_constant_history_check_reads_exactly_the_owners_history():
    # spec §5: H's earliest average, at t_D - 180 days, is the mean of the rates of (t_D - 187 days, t_D - 180 days];
    # a rate inside that window is in H, one at its open lower bound is not. The owner's rounding gives each of these
    # histories a z, so the exact check decides every case
    rows, latest = settlements(DECISION, FULL, (BIG,)), row(DECISION, BIG_UP)
    assert rows[0].observation_time == DECISION - te.DAY * 187

    def changed(when, rate=BIG_HIGH, shift=ZERO):
        return [row(item.observation_time + shift, rate) if item.observation_time == when else item for item in rows] + [latest]

    assert owner([*rows, latest]).funding_zscore is not None
    assert state([*rows, latest]) == te.A2State(D(1), None, DECISION, 540, te.A2_ZERO_VARIANCE)
    inside = changed(DECISION - te.DAY * 187 + EIGHT)
    assert state(inside) == te.A2State(D("0.5"), owner(inside).funding_zscore, DECISION, 540, None)
    outside = changed(DECISION - te.DAY * 187)
    assert owner(outside).funding_zscore is not None
    assert state(outside) == te.A2State(D(1), None, DECISION, 540, te.A2_ZERO_VARIANCE)
    # a settlement stamped a millisecond late makes one window 22 settlements long; its exact mean is the same
    longer = changed(DECISION - te.DAY * 100, BIG, MS)
    assert owner(longer).funding_zscore is not None
    assert state(longer) == te.A2State(D(1), None, DECISION, 540, te.A2_ZERO_VARIANCE)
    # H stops before t_D: two rows at t_D are its value, not its history
    two = [*rows, latest, row(DECISION, BIG_HIGH)]
    assert owner(two).funding_zscore is not None
    assert state(two) == te.A2State(D(1), None, DECISION, 540, te.A2_ZERO_VARIANCE)
    # a different rate in H published after D is not read at D; it is once published, a day later, when the value
    # at t_D is stale and its record keeps the owner's z (spec §6, §9)
    when = DECISION - te.DAY * 50
    late = [row(item.observation_time, BIG_HIGH, available=DECISION + te.DAY) if item.observation_time == when else item for item in rows]
    late.append(latest)
    assert owner(late).funding_zscore is not None  # at D the owner reads 539 averages of BIG and rounds
    assert state(late) == te.A2State(D(1), None, DECISION, 539, te.A2_ZERO_VARIANCE)
    later = DECISION + te.DAY
    assert owner(late, later).funding_zscore is not None
    assert state(late, later) == te.A2State(D(1), owner(late, later).funding_zscore, DECISION, 540, te.A2_INPUT_STALE)
    # a stale value over a constant history records no z, though the owner's rounding gives one
    assert owner([*rows, latest], later).funding_zscore is not None
    assert state([*rows, latest], later) == te.A2State(D(1), None, DECISION, 540, te.A2_INPUT_STALE)


# --- A2's owner: point in time and the owner it reuses (spec §3-§5) --------------------------------------------


def test_a2_reads_only_rows_available_at_the_decision_and_nothing_later():
    history = settlements(DECISION - EIGHT, FULL)
    expected = state([*history, row(DECISION - EIGHT, "0.000084")])
    late = row(DECISION, "9", available=DECISION + timedelta(hours=1))  # settled at D, published after it
    future = [row(DECISION + EIGHT * index, "-9") for index in range(1, 30)]
    assert state([*history, row(DECISION - EIGHT, "0.000084"), late, *future]) == expected
    assert expected.observation_time == DECISION - EIGHT and expected.multiplier == D("0.5")


def irregular_rows():
    """Some 260 days of settlements from 2020-01-01 08:00: varying rates, a missing settlement, stamps a millisecond
    late, and one rate published two days late."""

    rows = []
    start = utc(2020, 1, 1, 8)
    for index in range(780):
        t = start + EIGHT * index
        if index == 400:
            continue
        if index % 7 == 3:
            t += MS
        rate = D(index % 13 - 4) / D(100000) + (D("0.0009") if index % 97 in (5, 6, 7) else 0)
        available = t + te.DAY * 2 if index == 500 else None
        rows.append(row(t, rate, available=available))
    return rows


def test_a2_is_the_funding_owners_z_score_over_the_whole_series():
    rows = irregular_rows()
    start = utc(2020, 1, 1)
    checked = stale = halved = 0
    for day in (*range(88, 101, 3), *range(160, 172), *range(197, 203), *range(229, 236), *range(255, 263)):  # it ends on day 260
        instant = start + te.DAY * day
        found, expected = state(rows, instant), owner(rows, instant)
        # fresh or stale, the record carries the owner's t_D, history count and z
        assert (found.zscore, found.observation_time, found.history_count) == (
            expected.funding_zscore, expected.observation_time, expected.history_observation_count
        )
        if found.reason == te.A2_INPUT_STALE:
            assert instant - expected.observation_time >= te.A2_STALENESS and found.multiplier == 1
            stale += 1
            continue
        if expected.funding_zscore is None:
            assert found.reason == te.A2_INSUFFICIENT_HISTORY and expected.history_observation_count < 270
            continue
        assert found.multiplier == (D("0.5") if expected.funding_zscore >= 2 else D(1))
        halved += found.multiplier == D("0.5")
        checked += 1
    assert checked > 15 and stale >= 1 and halved >= 1


def test_a2_reads_funding_rows_only():
    with pytest.raises(te.TrendEngineRefused, match="ADDON_REFUSED"):
        state([*hourly_series([100, 101])])
    with pytest.raises(te.TrendEngineRefused, match="ADDON_REFUSED"):
        state("rows")


def test_a2_runs_under_the_cores_numeric_context_whatever_the_callers():
    rows = [*settlements(DECISION, FULL, ("0.0000631234567", B)), row(DECISION, "0.0000911")]
    expected = state(rows)
    with localcontext(Context(prec=5, rounding=ROUND_DOWN)):
        again = state(rows)
    assert again == expected and expected.as_record() == again.as_record()


def test_a2s_parameters_are_its_specs_and_its_spec_file_is_the_approved_one():
    assert te.a2_parameters() == {
        "spec_version": "A2_FUNDING_EXTREME_HAIRCUT_V1",
        "average_days": 7,
        "history_days": 180,
        "minimum_history": 270,
        "threshold": "2",
        "haircut": "0.5",
        "staleness_hours": 24,
        "rebalance_trigger": False,
    }
    data = (REPOSITORY / tr.A2_SPEC_PATH).read_bytes()
    assert hashlib.sha256(data).hexdigest() == tr.A2_SPEC_SHA256 == "4e820d7962ec1832c2397076405b022685149efadfdfa1282fdccb40a5384fd5"


# --- the engine: a run of a core carrying A2 (spec §4, §8, §9) -------------------------------------------------

A2_STRATEGY = tc.Strategy(tc.CORE, addons=(tc.A2,))


def states_all(multiplier, reason=None):
    found = te.A2State(D(multiplier), None if reason else D(3), None if reason else DECISION, None if reason else 540, reason)
    return {instant: found for instant in tr.DECISION_INSTANTS}


def engine_run(strategy, states=None, days=60):
    return te.run_trend_backtest(
        rt.hourly_series(rt.closes(days)), strategy=strategy, cost_profile=cost_profile("base"), parameters=rt.SMALL, window=DATA_WINDOW, addon_states=states
    )


def test_a_run_carrying_a2_applies_its_multiplier_from_the_trading_start_and_records_its_state():
    assert A2_STRATEGY.as_record() == {"kind": tc.CORE, "constant_target": None, "addons": ["A2"]}
    core = engine_run(tc.CORE_STRATEGY)
    unhalved = engine_run(A2_STRATEGY, states_all(1, te.A2_INPUT_MISSING))
    # with q = 1 throughout, A2 changes nothing but its own record (spec §6: it drops out)
    assert unhalved.fills == core.fills and unhalved.day_ends == core.day_ends
    stripped = [{key: value for key, value in record.items() if key != te.A2_RECORD_FIELD} for record in unhalved.records]
    assert stripped == list(core.records)
    for record in unhalved.records:
        evaluated = record["outcome"] not in (tc.WARM_UP, tc.NO_DECISION_INCOMPLETE_DAY)
        assert (record[te.A2_RECORD_FIELD] is not None) == evaluated and te.A1_RECORD_FIELD not in record
        if evaluated:
            assert record[te.A2_RECORD_FIELD] == {"multiplier": "1", "zscore": None, "observation_time": None, "history_count": None, "reason": te.A2_INPUT_MISSING}
    halved = engine_run(A2_STRATEGY, states_all("0.5"))
    first = next(index for index, record in enumerate(core.records) if record["outcome"] == tc.ORDER)
    assert halved.records[first]["multiplier"] == "0.5"
    assert D(halved.records[first]["target"]) == D(core.records[first]["target"]) * D("0.5")
    assert halved.as_record()["strategy"] == {"kind": tc.CORE, "constant_target": None, "addons": ["A2"]}


def test_a2s_states_go_to_a_core_carrying_a2_and_cover_its_decisions():
    with pytest.raises(te.TrendEngineRefused, match="RUN_REFUSED"):
        engine_run(tc.CORE_STRATEGY, states_all(1, te.A2_INPUT_MISSING))
    with pytest.raises(te.TrendEngineRefused, match="RUN_REFUSED"):
        engine_run(A2_STRATEGY, None)
    # none has been kept, so a core carries one add-on at a time
    with pytest.raises(te.TrendEngineRefused, match="RUN_REFUSED: a core carries at most one add-on"):
        engine_run(tc.Strategy(tc.CORE, addons=(tc.A1, tc.A2)), states_all(1, te.A2_INPUT_MISSING))
    gappy = states_all(1, te.A2_INPUT_MISSING)
    del gappy[utc(2020, 1, 20)]
    with pytest.raises(te.TrendEngineRefused, match="A2 has no state at the decision instant 2020-01-20"):
        engine_run(A2_STRATEGY, gappy)
    a1_states = {instant: te.A1State(D(1), None, None, None, te.A1_INPUT_MISSING) for instant in tr.DECISION_INSTANTS}
    with pytest.raises(te.TrendEngineRefused, match="A2 has no state at the decision instant"):
        engine_run(A2_STRATEGY, a1_states)  # A1's states are not A2's


# --- the runner: A2's configuration and plan (spec §10, policy V8 §9) ------------------------------------------


def test_a1s_plan_and_its_spec_hashes_are_unchanged():
    # the committed RBT-104-A1 public index names every entry's spec hash, made by A1's reviewed code
    index = json.loads((REPOSITORY / "backtest_evidence" / "research_backtest_v2" / "rbt104_a1_v1_index.json").read_bytes())
    committed = [(entry["entry_id"], entry["purpose"], entry["spec_sha256"]) for entry in index["entries"]]
    assert committed == [(run.entry_id, run.configuration.purpose, run.configuration.spec_sha256()) for run in tr.a1_plan()]


def test_a2s_plan_is_the_baseline_and_the_baseline_plus_a2_on_every_venue_and_rung():
    plan = tr.a2_plan()
    assert len(plan) == 18 and [run.entry_id for run in plan[:4]] == ["CORE.BITSTAMP.optimistic", "CORE_A2.BITSTAMP.optimistic", "CORE.BITSTAMP.base", "CORE_A2.BITSTAMP.base"]
    assert {run.configuration for run in plan} == {tr.CORE_CONFIGURATION, tr.A2_CONFIGURATION}
    a2 = tr.A2_CONFIGURATION
    assert (a2.purpose, a2.kind, a2.parameters, a2.addons) == (tr.ADDON_A2_PURPOSE, tc.CORE, tc.RULEBOOK_PARAMETERS, (tc.A2,))
    spec = a2.spec()
    assert {key: value for key, value in spec.items() if key != "addons"} == tr.CORE_CONFIGURATION.spec()
    assert spec["addons"] == [{"addon": "A2", "spec_file": "docs/strategy/swing_v2_0_addon_a2_funding_extreme_haircut_v1.md", "spec_sha256": tr.A2_SPEC_SHA256, "parameters": te.a2_parameters()}]
    assert len({a2.spec_sha256(), tr.CORE_CONFIGURATION.spec_sha256(), tr.A1_CONFIGURATION.spec_sha256()}) == 3
    assert tr.uses_funding(plan) and not tr.uses_basis(plan)
    assert not tr.uses_funding(tr.a1_plan()) and not tr.uses_funding(tr.development_plan())
    assert tr.stored_plan_kind(tr._as_json([run.as_record() for run in plan]), "p") == tr.A2_PLAN
    assert tr.stored_plan_kind(tr._as_json([run.as_record() for run in tr.a1_plan()]), "p") == tr.A1_PLAN
    with pytest.raises(tr.TrendRunnerRefused, match="nor A2's plan"):
        tr.stored_plan_kind(tr._as_json([run.as_record() for run in plan[:-1]]), "p")
    for bad in (
        dict(purpose=tr.CORE_PURPOSE, addons=(tc.A2,)),
        dict(purpose=tr.ADDON_A2_PURPOSE, addons=()),
        dict(purpose=tr.ADDON_A2_PURPOSE, addons=(tc.A1,)),
        dict(purpose=tr.ADDON_A2_PURPOSE, addons=(tc.A1, tc.A2)),
        dict(purpose=tr.ADDON_A1_PURPOSE, addons=(tc.A2,)),
    ):
        with pytest.raises(tr.TrendRunnerRefused, match="PLAN_REFUSED"):
            tr.Configuration("X", kind=tc.CORE, **bad)


def test_a_plan_binding_a2s_spec_runs_only_with_the_approved_file(tmp_path):
    tr.check_addon_specs(tr.development_plan(), tmp_path)  # no add-on, no spec to check
    with pytest.raises(tr.TrendRunnerRefused, match="SPEC_REFUSED: docs/strategy/swing_v2_0_addon_a2"):
        tr.check_addon_specs(tr.a2_plan(), tmp_path)
    copy = tmp_path / tr.A2_SPEC_PATH
    copy.parent.mkdir(parents=True)
    copy.write_bytes((REPOSITORY / tr.A2_SPEC_PATH).read_bytes() + b"\n")
    with pytest.raises(tr.TrendRunnerRefused, match="SPEC_REFUSED"):
        tr.check_addon_specs(tr.a2_plan(), tmp_path)
    copy.write_bytes((REPOSITORY / tr.A2_SPEC_PATH).read_bytes())
    tr.check_addon_specs(tr.a2_plan(), tmp_path)
    with pytest.raises(tr.TrendRunnerRefused, match="SPEC_REFUSED: docs/strategy/swing_v2_0_addon_a1"):
        tr.check_addon_specs(tr.a1_plan(), tmp_path)  # A2's file is not A1's
    copy.unlink()
    copy.symlink_to(REPOSITORY / tr.A2_SPEC_PATH)
    with pytest.raises(tr.TrendRunnerRefused, match="SPEC_REFUSED"):
        tr.check_addon_specs(tr.a2_plan(), tmp_path)


def test_a_plan_binds_the_snapshot_its_add_on_reads_and_no_other():
    data = replace(rr.DATA, extended_manifest_sha256="e" * 64, shared_manifest_sha256="f" * 64)
    plain = rr.DATA.identity()
    assert tr.plan_identity(data, tr.development_plan()) == plain
    assert tr.plan_identity(data, tr.a1_plan()) == {**plain, "extended_manifest_sha256": "e" * 64}
    assert tr.plan_identity(data, tr.a2_plan()) == {**plain, "shared_manifest_sha256": "f" * 64}
    with pytest.raises(tr.TrendRunnerRefused, match="DATASET_REFUSED: the dataset has no shared snapshot"):
        tr.plan_identity(rr.DATA, tr.a2_plan())


# --- the runner: an A2 plan on synthetic data -------------------------------------------------------------------

SMALL_A2 = tr.Configuration("CORE_A2", tr.ADDON_A2_PURPOSE, tc.CORE, rt.SMALL, addons=(tc.A2,))
FUNDING_START = utc(2020, 1, 1, 8)


def funding_rows(days=125):
    """Settlements every 8 hours from 2020-01-01 08:00, alternating A and B, with every 30th day's raised."""

    found = []
    for index in range(days * 3):
        spike = (index // 3) % 30 == 29
        found.append(row(FUNDING_START + EIGHT * index, "0.0009" if spike else (A if index % 2 == 0 else B)))
    return tuple(found)


FUNDING = funding_rows()


def small_a2_plan(venues=tr.VENUE_IDS, rungs=("base", "stress")):
    return tuple(tr.PlannedRun(configuration, venue, rung) for venue in venues for rung in rungs for configuration in (rt.SMALL_CORE, SMALL_A2))


A2_DATA = replace(rr.three_venues(125), funding_rates=FUNDING, shared_manifest_sha256="f" * 64)
A2_PLAN = small_a2_plan()


@pytest.fixture(scope="module")
def states():
    return te.a2_states(FUNDING, tr.DECISION_INSTANTS)


@pytest.fixture(scope="module")
def executed():
    return tr.execute_plan(A2_PLAN, A2_DATA, plan_id="a2_v1", ticket="RBT-104", code_commit=CODE)


def test_an_a2_plan_binds_the_funding_and_runs_each_core_carrying_a2_on_its_states(executed, states):
    planned_bytes, files, completed = executed
    planned = json.loads(planned_bytes)
    assert planned["manifest"]["dataset"]["shared_manifest_sha256"] == "f" * 64
    assert "extended_manifest_sha256" not in planned["manifest"]["dataset"]
    assert [entry["status"] for entry in completed["entries"]] == [tr.COMPLETED] * len(A2_PLAN)
    multipliers = set()
    for planned_run in A2_PLAN:
        result = json.loads(files[planned_run.result_file])
        records = result["run"]["records"]
        if planned_run.configuration is SMALL_A2:
            assert result["run"]["strategy"]["addons"] == ["A2"]
            for record in records:
                assert te.A1_RECORD_FIELD not in record
                if record[te.A2_RECORD_FIELD] is not None:
                    expected = states[datetime.fromisoformat(record["instant"])]
                    assert record[te.A2_RECORD_FIELD] == expected.as_record() and record["multiplier"] == expected.as_record()["multiplier"]
                    multipliers.add(record["multiplier"])
        else:
            assert all(te.A2_RECORD_FIELD not in record for record in records) and "addons" not in result["run"]["strategy"]
    assert multipliers == {"1", "0.5"}  # A2 both cut and left the target over the synthetic span


def test_a2s_states_are_evaluated_once_per_plan_and_never_for_a_plan_without_a2(monkeypatch):
    calls = []
    real = te.a2_states
    monkeypatch.setattr(te, "a2_states", lambda rows, instants: calls.append(len(rows)) or real(rows, instants))
    monkeypatch.setattr(te, "a1_states", lambda rows, instants: pytest.fail("an A2 plan reads no basis"))
    tr.execute_plan(small_a2_plan(("BITSTAMP",), ("base",)), A2_DATA, plan_id="a2_v1", ticket="RBT-104", code_commit=CODE)
    assert calls == [len(FUNDING)]
    tr.execute_plan(rt.small_plan(), A2_DATA, plan_id="dev_v1", ticket="RBT-104", code_commit=CODE)
    assert calls == [len(FUNDING)]


def test_an_a2_result_passes_the_ledgers_structural_checks_and_a_tampered_one_does_not(executed):
    planned_bytes, files, _ = executed
    planned = json.loads(planned_bytes)
    entries = {entry["entry_id"]: entry for entry in planned["entries"]}
    for identifier in ("CORE_A2.BITSTAMP.base", "CORE.BITSTAMP.base"):
        result = json.loads(files[tr.result_file(identifier)])
        assert tr._is_planned_result(result, entries[identifier], planned["manifest"], "a2_v1")
    a2 = json.loads(files[tr.result_file("CORE_A2.BITSTAMP.base")])
    entry = entries["CORE_A2.BITSTAMP.base"]
    no_addon = json.loads(json.dumps(a2))
    for place in (no_addon["run_manifest"]["strategy"], no_addon["run"]["strategy"]):
        del place["addons"]
    renamed = json.loads(json.dumps(a2))
    evaluated = next(record for record in renamed["run"]["records"] if record[te.A2_RECORD_FIELD] is not None)
    evaluated[te.A2_RECORD_FIELD]["z"] = evaluated[te.A2_RECORD_FIELD].pop("zscore")
    dropped = json.loads(json.dumps(a2))
    del dropped["run"]["records"][0][te.A2_RECORD_FIELD]
    as_a1 = json.loads(json.dumps(a2))  # A2's state under A1's field
    for record in as_a1["run"]["records"]:
        record[te.A1_RECORD_FIELD] = record.pop(te.A2_RECORD_FIELD)
    other = json.loads(json.dumps(a2))
    for place in (other["run_manifest"]["strategy"], other["run"]["strategy"]):
        place["addons"] = ["A1"]
    both = json.loads(json.dumps(a2))
    for place in (both["run_manifest"]["strategy"], both["run"]["strategy"]):
        place["addons"] = ["A1", "A2"]
    for tampered in (no_addon, renamed, dropped, as_a1, other, both):
        assert not tr._is_planned_result(tampered, entry, planned["manifest"], "a2_v1")


# --- the add-on report and the keep decision (policy V8 §9, spec §10) ------------------------------------------


@pytest.fixture(scope="module")
def a2_built(tmp_path_factory, executed):
    store = tmp_path_factory.mktemp("a2_built") / "store"
    planned_bytes, files, _ = executed
    directory = tr.plan_directory(store, "a2_v1")
    directory.mkdir(parents=True)
    (directory / tr.PLANNED_FILE).write_bytes(planned_bytes)
    for name, data in files.items():
        (directory / name).write_bytes(data)
    return store


@pytest.fixture
def a2_store(a2_built, tmp_path, monkeypatch):
    copy = tmp_path / "store"
    shutil.copytree(a2_built, copy)
    monkeypatch.setattr(tr, "a2_plan", lambda: A2_PLAN)
    return copy


def a2_report(store, **kwargs):
    report_bytes, index_bytes = tr.a2_report(store, "a2_v1", ticket="RBT-104", code_commit=CODE, **kwargs)
    return json.loads(report_bytes), json.loads(index_bytes), report_bytes


def test_the_comparison_span_starts_at_the_first_decision_with_a2_defined_and_fresh(executed, states):
    _, files, _ = executed
    result = json.loads(files[tr.result_file("CORE_A2.COINBASE.base")])
    start = tr.addon_comparison_start(result, tc.A2)
    # 270 averages before t_D from 2020-01-01 08:00 first exist for the settlement at 2020-04-01 00:00
    assert start == utc(2020, 4, 1)
    assert states[utc(2020, 3, 31)].reason == te.A2_INSUFFICIENT_HISTORY and states[start].reason is None
    assert (states[utc(2020, 3, 31)].history_count, states[start].history_count) == (269, 272)
    assert start >= datetime.fromisoformat(result["run"]["trading_start"])


def test_a2_is_kept_only_when_its_calmar_is_higher_on_all_three_venues_at_base(executed, monkeypatch):
    _, files, _ = executed
    results = {run.entry_id: json.loads(files[run.result_file]) for run in A2_PLAN}
    values: dict = {}

    def fake(stored, first, last):
        key = stored.day_ends[-1].nav  # each run's own day ends: which run it is
        return {"first_instant": first.isoformat(), "last_instant": last.isoformat(), "cagr": None, "maximum_drawdown": None, "calmar": values[key]}

    navs = {identifier: tr.stored_day_ends(result).day_ends[-1].nav for identifier, result in results.items()}
    assert len(set(navs.values())) == len(navs)  # every run's final NAV differs on this synthetic data
    monkeypatch.setattr(tr.metrics, "span_calmar", fake)

    def keep(a2_values, core_values):
        values.clear()
        for venue in tr.VENUE_IDS:
            for rung in ("base", "stress"):
                values[navs[f"CORE.{venue}.{rung}"]] = {"value": core_values[venue], "reason": None, "count": 1}
                values[navs[f"CORE_A2.{venue}.{rung}"]] = {"value": a2_values[venue], "reason": None if a2_values[venue] else "X", "count": 1}
        return tr.addon_keep(results, tc.A2)

    higher = keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": "2"}, {"BITSTAMP": "1", "COINBASE": "1", "BITFINEX": "1"})
    assert higher["decision"] == tr.KEPT and all(record["higher"] for record in higher["venues"])
    assert [record["first_instant"] for record in higher["venues"]] == ["2020-04-01T00:00:00+00:00"] * 3
    assert higher["addon"] == "A2" and higher["baseline"] == tr.A2_BASELINE and "with_a2" in higher["venues"][0]
    tie = keep({"BITSTAMP": "2", "COINBASE": "1", "BITFINEX": "2"}, {"BITSTAMP": "1", "COINBASE": "1", "BITFINEX": "1"})
    assert tie["decision"] == tr.NOT_KEPT and [record["reason"] for record in tie["venues"]] == [None, tr.NOT_HIGHER, None]
    lower = keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": "0.5"}, {"BITSTAMP": "1", "COINBASE": "1", "BITFINEX": "1"})
    assert lower["decision"] == tr.NOT_KEPT and lower["venues"][2]["reason"] == tr.NOT_HIGHER
    undefined = keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": None}, {"BITSTAMP": "1", "COINBASE": "1", "BITFINEX": "1"})
    assert undefined["decision"] == tr.NOT_KEPT and undefined["venues"][2]["reason"] == tr.CALMAR_UNDEFINED
    keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": "2"}, {"BITSTAMP": "1", "COINBASE": "1", "BITFINEX": "1"})
    missing = tr.addon_keep({**results, "CORE_A2.BITFINEX.base": None}, tc.A2)
    assert missing["decision"] == tr.NOT_KEPT and missing["venues"][2]["reason"] == tr.NO_RESULT
    never = json.loads(json.dumps(results["CORE_A2.BITSTAMP.base"]))
    for record in never["run"]["records"]:
        if record[te.A2_RECORD_FIELD] is not None:
            record[te.A2_RECORD_FIELD]["reason"] = te.A2_INPUT_STALE
    assert tr.addon_keep({**results, "CORE_A2.BITSTAMP.base": never}, tc.A2)["venues"][0]["reason"] == tr.A2_NOT_DEFINED


def test_the_a2_report_carries_the_comparison_the_keep_decision_and_a_value_free_index(a2_store):
    report, index, report_bytes = a2_report(a2_store)
    assert report["report_version"] == tr.ADDON_REPORT_VERSION and report["addon"]["spec_sha256"] == tr.A2_SPEC_SHA256
    assert report["addon"] == tr.A2_CONFIGURATION.spec()["addons"][0]
    assert report["identity"]["dataset"]["shared_manifest_sha256"] == "f" * 64
    assert report["counts"] == {"runs": len(A2_PLAN), tr.COMPLETED: len(A2_PLAN)}
    assert report["ledger"]["trial_count"] == 2  # the core and the core plus A2
    assert [(record["config_id"], record["venue"]) for record in report["deflated_sharpe_ratio"]] == [
        (config, venue) for venue in tr.VENUE_IDS for config in ("CORE", "CORE_A2")
    ]
    assert len(report["comparisons"]) == 3 * len(tr.COST_PROFILES) and report["keep"]["decision"] in (tr.KEPT, tr.NOT_KEPT)
    assert report["keep"]["venues"] == [record for record in report["comparisons"] if record["rung"] == "base"]
    assert report["keep"]["baseline"] == tr.A2_BASELINE
    a2_runs = [run for run in report["runs"] if run["config_id"] == "CORE_A2"]
    assert all(run["a2"]["evaluated"] > 0 and set(run["a2"]["multipliers"]) == {"0.5", "1"} for run in a2_runs)
    assert all("a2" not in run and "a1" not in run for run in report["runs"] if run["config_id"] == "CORE")
    assert set(index) == {
        "index_version", "ticket", "plan_id", "code_commit", "plan_index", "planned_sha256", "addon", "addon_spec_sha256", "evidence_class",
        "canonical_reference", "policy", "strategy_version", "evidence_status", "prohibited_uses", "holdout", "counts", "files", "private_repository_commit",
    }
    assert (index["addon"], index["addon_spec_sha256"]) == ("A2", tr.A2_SPEC_SHA256)
    assert index["files"] == {tr.A2_REPORT_FILE: {"sha256": hashlib.sha256(report_bytes).hexdigest(), "size": len(report_bytes)}}
    assert "calmar" not in json.dumps(index) and "KEPT" not in json.dumps(index)
    again, _, again_bytes = a2_report(a2_store, snapshot=report["ledger"]["entries"])
    assert again_bytes == report_bytes


def test_each_add_on_report_takes_only_its_own_kind_of_plan(a2_store, monkeypatch):
    monkeypatch.setattr(tr, "a1_plan", lambda: tuple(tr.PlannedRun(run.configuration if run.configuration is rt.SMALL_CORE else replace(SMALL_A2, config_id="CORE_A1", purpose=tr.ADDON_A1_PURPOSE, addons=(tc.A1,)), run.venue, run.rung) for run in A2_PLAN))
    with pytest.raises(tr.TrendRunnerRefused, match="is not A1's plan"):
        tr.a1_report(a2_store, "a2_v1", ticket="RBT-104", code_commit=CODE)
    rr.write_plan(a2_store, "dev_v1", rt.small_plan(), A2_DATA)
    with pytest.raises(tr.TrendRunnerRefused, match="is not A2's plan"):
        tr.a2_report(a2_store, "dev_v1", ticket="RBT-104", code_commit=CODE)
    assert tr.plan_kind_at(tr.plan_directory(a2_store, "a2_v1"), "a2_v1") == tr.A2_PLAN
    assert tr.report_file_of_kind(tr.A2_PLAN) == "a2_report.json" and tr.report_of_kind(tr.A2_PLAN) is tr.a2_report


# --- the command line: run, verify, report and verify-report of an A2 plan -------------------------------------


@pytest.fixture
def a2_world(tmp_path, monkeypatch):
    public, store = tmp_path / "public", tmp_path / "store"
    (public / tp.PUBLIC_DIRECTORY).mkdir(parents=True)
    (store / ".git").mkdir(parents=True)
    monkeypatch.setattr(build, "PUBLIC_REPOSITORY", public)
    monkeypatch.setattr(build, "code_commit", lambda repository: CODE)
    monkeypatch.setattr(tr, "load_frozen_venue_bars", lambda store_: A2_DATA)
    monkeypatch.setattr(tr, "a2_plan", lambda: A2_PLAN)
    monkeypatch.setattr(tr, "development_plan", lambda: rt.small_plan())
    return SimpleNamespace(public=public, store=store)


def a2_command(world, *args):
    lines: list[str] = []
    status = tr.main([*args, "--store", str(world.store), "--plan-id", "a2_v1", "--ticket", "RBT-104"], out=lines.append)
    return status, lines


def test_an_a2_plan_refuses_to_run_without_its_approved_spec_and_writes_nothing(a2_world):
    status, lines = a2_command(a2_world, "run", "--plan-kind", "A2")
    assert status == 2 and "SPEC_REFUSED" in lines[-1]
    assert not (a2_world.store / tr.PRIVATE_LAYOUT).exists() and list((a2_world.public / tp.PUBLIC_DIRECTORY).iterdir()) == []


def test_an_a2_plan_runs_verifies_and_reports_from_the_command_line(a2_world):
    spec = a2_world.public / tr.A2_SPEC_PATH
    spec.parent.mkdir(parents=True)
    spec.write_bytes((REPOSITORY / tr.A2_SPEC_PATH).read_bytes())
    status, lines = a2_command(a2_world, "run", "--plan-kind", "A2")
    assert status == 0, lines
    assert lines[0] == f"plan a2_v1: {len(A2_PLAN)} entries written to the ledger before any run"
    status, lines = a2_command(a2_world, "verify")
    assert (status, lines[-1]) == (0, f"plan a2_v1: reproduced byte for byte ({3 * len(A2_PLAN) + 3} files)")
    status, lines = a2_command(a2_world, "report")
    assert (status, lines[-1]) == (0, "plan a2_v1: a2_report.json (private) and a2_v1_report_index.json (public) written")
    reports = tr.report_directory(a2_world.store, "a2_v1")
    assert sorted(path.name for path in reports.iterdir()) == [tr.A2_REPORT_FILE]
    status, lines = a2_command(a2_world, "verify-report")
    assert (status, lines[-1]) == (0, "plan a2_v1: report reproduced byte for byte")
    spec.write_bytes(spec.read_bytes() + b"\n")  # verify reruns only under the approved spec
    status, lines = a2_command(a2_world, "verify")
    assert status == 2 and "SPEC_REFUSED" in lines[-1]
