"""RBT-104-A5: add-on A5, adding to winners in place of volatility sizing (spec ``A5_PYRAMID_SIZING_V1``, policy V8 §9).

Every test is synthetic: hand-built hourly bars and decision records, a throwaway
store and a throwaway public tree. No real-data value is read or computed, no
database or network is touched, and the holdout stays NOT COLLECTED.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import replace
from datetime import date, datetime, timedelta
from decimal import ROUND_DOWN, Context, Decimal, localcontext
from pathlib import Path
from types import SimpleNamespace

import pytest

from btc_predictor.backtest.costs import cost_profile
from btc_predictor.research_backtest import dataset_build as build
from btc_predictor.research_backtest import trend_core as tc
from btc_predictor.research_backtest import trend_engine as te
from btc_predictor.research_backtest import trend_publish as tp
from btc_predictor.research_backtest import trend_runner as tr
from btc_predictor.research_backtest.replay_inputs import DATA_WINDOW
from btc_predictor.tests import test_research_backtest_trend_report as rr
from btc_predictor.tests import test_research_backtest_trend_runner as rt
from btc_predictor.tests.rbt102_trend_fixtures import COINBASE, START, D, daily_bar, hourly_series, midnight, utc

REPOSITORY = Path(__file__).resolve().parents[2]
CODE = "c" * 40
DAY = timedelta(days=1)
LONG = tc.TrendCoreParameters(ladder=(20, 40), sigma_star=D("0.50"), volatility_window=2)
# 50 days that wobble by 1, so the volatility is defined and positive; a breakout to 104.04 (day 50) and a climb of
# 2% a day; a crash to 80 (day 79) that turns the signal off; a wobble; a second breakout and climb
CLIMB = [round(102 * 1.02**step, 2) for step in range(1, 30)]
PATH = [100 + index % 2 for index in range(50)] + CLIMB + [80] * 5 + [80 + index % 2 for index in range(20)] + [90 * D("1.03") ** step for step in range(1, 15)]
MISSING = (midnight(START + 60 * DAY) + timedelta(hours=23),)  # day 60, within the first climb, has no decision
A5_STRATEGY = tc.Strategy(tc.CORE, addons=(tc.A5,))
ROOT = Decimal(365).sqrt(tc.NUMERIC_CONTEXT)


def at(index):
    """The decision instant of the day ``index`` of the series: 00:00 UTC on the next day."""

    return midnight(START + (index + 1) * DAY)


def day(index):
    return START + index * DAY


def core_run(path=PATH, *, rung="base", parameters=LONG, missing=MISSING, venue=None):
    bars = hourly_series(path, missing_hours=missing, **({"venue": venue} if venue else {}))
    return te.run_trend_backtest(bars, strategy=tc.CORE_STRATEGY, cost_profile=cost_profile(rung), parameters=parameters, window=DATA_WINDOW)


def record_at(run, instant):
    return run.records[(instant - run.first_instant) // DAY]


@pytest.fixture(scope="module")
def run():
    return core_run()


def step_of(volatility):
    with localcontext(tc.NUMERIC_CONTEXT):
        return D(2) * D(volatility) / ROOT


# --- A5's owner on a real run of the core (spec §3, §4) ---------------------------------------------------------


def test_a5_earns_a_tranche_at_each_rise_of_two_daily_volatilities_up_to_four(run):
    states = te.a5_states(run)
    start = record_at(run, at(50))
    assert start["share"] == "1" and start["close"] == "104.04"  # both sub-rules break out: the episode begins
    step = step_of(start["volatility"])
    first = te.A5State(te.A5_ACTIVE, D("0.25"), 1, day(50), D("104.04"), step, False)
    assert states[at(50)] == first
    with localcontext(tc.NUMERIC_CONTEXT):
        levels = [D("104.04") * (1 + j * step) for j in (1, 2, 3)]
    expected = {51: 1, 52: 2, 53: 3, 54: 3, 55: 4, 70: 4}  # each tranche at the first close at or above its level
    for index, tranches in expected.items():
        found = states[at(index)]
        assert (found.tranches, found.fraction, found.step, found.start_close) == (tranches, D(tranches) / 4, step, D("104.04")), index
        assert found.rose == (tranches > expected.get(index - 1, tranches)), index
    assert D(record_at(run, at(51))["close"]) < levels[0] <= D(record_at(run, at(52))["close"])
    assert D(record_at(run, at(54))["close"]) < levels[2] <= D(record_at(run, at(55))["close"])
    assert states[at(79)] == te.A5_OFF  # the crash turns the signal off: the episode ends
    assert states[at(55)].as_record() == {
        "state": "ACTIVE", "fraction": "1", "tranches": 4, "episode_start": "2020-02-20", "start_close": "104.04", "step": str(step), "rose": True
    }
    assert te.A5_OFF.as_record() == dict.fromkeys(te.A5_STATE_FIELDS) | {"state": "NO_SIGNAL"}


def test_a5_is_evaluated_at_the_cores_decisions_from_its_trading_start_only(run):
    states = te.a5_states(run)
    decided = {datetime.fromisoformat(record["instant"]) for record in run.records if record["outcome"] not in (tc.WARM_UP, tc.NO_DECISION_INCOMPLETE_DAY)}
    assert set(states) == decided and min(states) == run.trading_start
    assert at(60) not in states  # an incomplete day keeps the state: the episode runs on past it
    assert states[at(61)].episode_start == day(50) and states[at(61)].tranches == 4
    assert te.a5_state(run, at(55)).tranches == 4
    with pytest.raises(te.TrendEngineRefused, match="A5 is not evaluated at 2020-03-02"):
        te.a5_state(run, at(60))


def test_a5s_state_is_a_function_of_the_venues_closes_alone(run):
    expected = te.a5_states(run)
    for rung in ("optimistic", "stress"):
        assert te.a5_states(core_run(rung=rung)) == expected
    assert te.a5_states(core_run(venue=COINBASE)) == expected


def test_a5_reads_only_a_run_of_the_core_alone(run):
    bars = hourly_series(PATH, missing_hours=MISSING)
    other = te.run_trend_backtest(bars, strategy=tc.Strategy(tc.B2), cost_profile=cost_profile("base"), parameters=LONG, window=DATA_WINDOW)
    with pytest.raises(te.TrendEngineRefused, match="ADDON_REFUSED: A5 reads the decisions of a run of the core alone"):
        te.a5_states(other)
    with pytest.raises(te.TrendEngineRefused, match="ADDON_REFUSED"):
        te.a5_states(replace(run, strategy=A5_STRATEGY))
    with pytest.raises(te.TrendEngineRefused, match="ADDON_REFUSED"):
        te.a5_states(run.as_record())
    assert te.a5_states(core_run([100] * 30, missing=())) == {}  # no trading start: never evaluated


def test_a_positive_step_too_small_to_move_the_start_close_still_starts_at_one_tranche():
    # review F1 (owner ruling 2026-12-09): 160 equal closes, then one a hair higher, at the trading start; σ̂ is so
    # small that 1 + δ rounds to 1 in the core's context, yet the rise above c_0 is exactly 0 there, so n = 1
    path = [D(1000000000)] * 160 + [D("1000000000.000000000000000001")]  # the bump is the 161st bar
    tiny = core_run(path, parameters=tc.RULEBOOK_PARAMETERS, missing=())
    states = te.a5_states(tiny)
    start = tiny.trading_start
    record = record_at(tiny, start)
    assert record["share"] == "1" and D(record["volatility"]) > 0
    step = step_of(record["volatility"])
    with localcontext(tc.NUMERIC_CONTEXT):
        assert step > 0 and 1 + step == 1  # the old form's first level would be c_0 itself
    assert states[start] == te.A5State(te.A5_ACTIVE, D("0.25"), 1, start.date() - DAY, D(record["close"]), step, False)


# --- A5's owner: the steps on decision records (spec §4) --------------------------------------------------------


def records_run(run, steps):
    """``run`` with its decisions from the trading start replaced by ``steps``: (close, share, volatility) per day;
    ``None`` for a day without a decision."""

    first = (run.trading_start - run.first_instant) // DAY
    records = list(run.records[:first])
    for offset, step in enumerate(steps):
        instant = run.trading_start + offset * DAY
        record = dict.fromkeys(te.RECORD_FIELDS)
        record.update(instant=instant.isoformat(), day=(instant - DAY).date().isoformat())
        if step is None:
            record["outcome"] = tc.NO_DECISION_INCOMPLETE_DAY
        else:
            close, share, volatility = step
            record.update(outcome=tc.HOLD_WITHIN_BAND, latest_bar_date=(instant - DAY).date().isoformat(), close=str(close), share=str(share), volatility=str(volatility))
        records.append(record)
    return replace(run, records=tuple(records))


def stepped(run, steps):
    found = te.a5_states(records_run(run, steps))
    return [found.get(run.trading_start + offset * DAY) for offset in range(len(steps))]


# σ̂ = √365 × 0.05 gives δ = 0.1 exactly, to the context's precision: levels at 110, 120 and 130 from c_0 = 100
TENTH = str(Decimal("0.05") * ROOT)


def test_the_levels_include_their_boundary_and_several_can_be_reached_at_once(run):
    with localcontext(tc.NUMERIC_CONTEXT):
        assert step_of(TENTH) == D("0.1")
    found = stepped(run, [(100, "0.5", TENTH), ("109.99", "0.5", 1), (110, "0.5", 1), (131, "0.75", 1), (90, "0.25", 1)])
    assert [state.tranches for state in found] == [1, 1, 2, 4, 4]  # 110 reaches its level; 131 reaches two at once
    assert [state.rose for state in found] == [False, False, True, True, False]
    assert {state.step for state in found} == {D("0.1")} and {state.start_close for state in found} == {D(100)}  # fixed at the start


def test_tranches_never_fall_within_an_episode_and_reset_when_the_signal_turns_off(run):
    start = run.trading_start.date() - DAY
    found = stepped(run, [(100, "1", TENTH), (121, "1", 1), (95, "0.5", 1), None, (99, "0.25", 1), (90, "0", 1), (200, "0.25", TENTH), (205, "0.25", 1)])
    assert [None if state is None else state.tranches for state in found] == [3 - 2, 3, 3, None, 3, None, 1, 1]
    assert found[2].rose is False and found[4].episode_start == start  # the close and s fell back; n stays
    assert found[5] == te.A5_OFF
    assert found[6] == te.A5State(te.A5_ACTIVE, D("0.25"), 1, start + 6 * DAY, D(200), D("0.1"), False)  # a new episode
    assert found[7].tranches == 1  # 205 is below 200 × 1.1: the new episode's own levels


def test_a_zero_step_earns_all_four_tranches_at_once(run):
    # spec §4: σ̂ = 0 at the episode's start makes δ = 0, so every level is reached at once, 0 ≥ 0
    found = stepped(run, [(100, "0.5", 0), (100, "0.5", 5)])
    assert found[0] == te.A5State(te.A5_ACTIVE, D(1), 4, run.trading_start.date() - DAY, D(100), D(0), True)
    assert found[1].rose is False and found[1].step == 0  # the step stays as fixed at the start


def test_a5_is_exact_in_the_cores_context_whatever_the_callers(run):
    steps = [("123456.789123456789", "1", "0.4"), ("125000", "1", 1), ("140000", "1", 1)]
    expected = stepped(run, steps)
    with localcontext(Context(prec=5, rounding=ROUND_DOWN)):
        again = stepped(run, steps)
    assert again == expected and [state.as_record() for state in again] == [state.as_record() for state in expected]


def test_a5s_parameters_are_its_specs_and_its_spec_file_is_the_approved_one():
    assert te.a5_parameters() == {
        "spec_version": "A5_PYRAMID_SIZING_V1",
        "sizing": "S_TIMES_TRANCHES_OVER_4_IN_PLACE_OF_V",
        "tranches": 4,
        "step_daily_volatilities": "2",
        "step_fixed": "AT_EPISODE_START",
        "levels": "RISE_ABOVE_START_CLOSE_AT_LEAST_J_STEPS",
        "boundary": "INCLUSIVE",
        "tranches_kept": "UNTIL_SIGNAL_OFF",
        "staleness": "NONE",
        "rebalance_trigger": True,
    }
    data = (REPOSITORY / tr.A5_SPEC_PATH).read_bytes()
    assert hashlib.sha256(data).hexdigest() == tr.A5_SPEC_SHA256 == "8cd23b53c0447993222e7fc26508ff8d754a50feed7b7f202e83b1dd6705d7a1"
    assert te.A5_STATES == ("NO_SIGNAL", "ACTIVE")
    assert te.A5_STATE_FIELDS == ("state", "fraction", "tranches", "episode_start", "start_close", "step", "rose")


# --- the core's order rule: A5's size and its own trigger (spec §2, §7; Rulebook v2.0 §9, §14) ------------------


def made(share="0.5", scale="0.6", close="100", changed=False):
    sub_rules = (tc.SubRule(2, True, tc.IN, None, None, changed), tc.SubRule(4, True, tc.OUT, None, None, False))
    return tc.Signal(midnight(START) + DAY, START, D(close), sub_rules, D(share), 2, D("0.8"), D(scale))


def decide(strategy=A5_STRATEGY, sig=None, *, quantity="0", cash="100000", nav_stop=False, **kwargs):
    return tc.order_decision(strategy, sig or made(), quantity=D(quantity), cash=D(cash), nav_stop=nav_stop, filled=False, **kwargs)


def test_a5s_size_replaces_v_and_a_tranche_earned_is_trigger_one():
    held = decide(quantity="250", cash="75000", size=D("0.75"))  # w = 0.25; w* = 0.5 × 0.75, not 0.5 × 0.6
    assert (held.target, held.multiplier, held.triggers) == (D("0.375"), D(1), (tc.BAND_TRIGGER,))
    small = decide(sig=made(share="0.25"), quantity="125", cash="87500", size=D("0.75"), addon_changed=True)
    assert (small.target, small.triggers, small.delta) == (D("0.1875"), (tc.STATE_CHANGE,), D("62.5"))  # under the band
    held_still = decide(sig=made(share="0.25"), quantity="125", cash="87500", size=D("0.75"))
    assert (held_still.triggers, held_still.outcome) == ((), tc.HOLD_WITHIN_BAND)  # without the rise, the band holds it
    same = decide(quantity="375", cash="62500", size=D("0.75"), addon_changed=True)  # already at the target
    assert (same.triggers, same.delta, same.outcome) == ((tc.STATE_CHANGE,), D(0), tc.NO_ORDER_ZERO_QUANTITY)
    above = decide(sig=made(share="1", scale="0.4"), size=D(1))  # A5 can hold more than the core's s × v
    assert above.target == D(1) > D("0.4")


def test_under_the_nav_stop_a_tranche_earned_sells_what_is_held_and_buys_nothing():
    held = decide(quantity="2", cash="-50", nav_stop=True, size=D(1), addon_changed=True)
    assert (held.nav_stop, held.target, held.outcome, held.delta) == (True, D(0), tc.ORDER, D(-2))
    assert tc.STATE_CHANGE in held.triggers and tc.ZERO_TARGET in held.triggers
    empty = decide(quantity="0", cash="100", nav_stop=True, size=D(1), addon_changed=True)
    assert (empty.target, empty.delta, empty.outcome) == (D(0), D(0), tc.NO_ORDER_ZERO_QUANTITY)


def test_the_order_rule_without_a5_is_exactly_as_before():
    core = tc.CORE_STRATEGY
    for sig in (made(), made(share="1", scale="1", changed=True), made(share="0")):
        before = tc.order_decision(core, sig, quantity=D(100), cash=D(90000), nav_stop=False, filled=True)
        assert tc.order_decision(core, sig, quantity=D(100), cash=D(90000), nav_stop=False, filled=True, size=None, addon_changed=False) == before
    for strategy, kwargs in (
        (core, {"size": D(1)}),
        (core, {"addon_changed": True}),
        (tc.Strategy(tc.CORE, addons=(tc.A4,)), {"size": D(1)}),
        (tc.Strategy(tc.CORE, addons=(tc.A4,)), {"addon_changed": True}),
        (A5_STRATEGY, {}),
        (A5_STRATEGY, {"size": D("1.1")}),
        (A5_STRATEGY, {"size": D(-1)}),
        (A5_STRATEGY, {"size": 1}),
        (A5_STRATEGY, {"size": D(1), "addon_changed": 1}),
    ):
        with pytest.raises(tc.TrendCoreRefused, match="STATE_REFUSED"):
            decide(strategy, **kwargs)


# --- the engine: a run of a core carrying A5 (spec §2, §7, §8) --------------------------------------------------


def a5_run(states, path=PATH, rung="base"):
    bars = hourly_series(path, missing_hours=MISSING)
    return te.run_trend_backtest(bars, strategy=A5_STRATEGY, cost_profile=cost_profile(rung), parameters=LONG, window=DATA_WINDOW, addon_states=states)


def test_a_run_carrying_a5_sizes_by_its_tranches_and_buys_each_one(run):
    states = te.a5_states(run)
    carried = a5_run(states)
    assert carried.strategy.as_record() == {"kind": tc.CORE, "constant_target": None, "addons": ["A5"]}
    core = {datetime.fromisoformat(record["instant"]): record for record in run.records}
    for record in carried.records:
        instant = datetime.fromisoformat(record["instant"])
        assert (record[te.A5_RECORD_FIELD] is None) == (instant not in states)
        if instant not in states:
            continue
        state = states[instant]
        assert record[te.A5_RECORD_FIELD] == state.as_record() and record["multiplier"] == "1"
        assert record["scale"] == core[instant]["scale"] and record["share"] == core[instant]["share"]  # v recorded as before
        expected = D(0) if state.fraction is None else D(record["share"]) * state.fraction
        assert D(record["target"]) == expected  # s × n / 4, in place of s × v
        assert (tc.STATE_CHANGE in record["triggers"]) == (bool(state.rose) or any(rule["changed"] for rule in record["sub_rules"]))
    buys = [fill for fill in carried.fills if fill.side == "buy"]
    assert [fill.decision_instant for fill in buys][:4] == [at(50), at(52), at(53), at(55)]  # each tranche bought at once
    assert records_target(carried, at(50)) == D("0.25") < D(core[at(50)]["target"]) == D(1)  # A5 starts at a quarter


def records_target(run, instant):
    return D(record_at(run, instant)["target"])


def test_a5s_states_go_to_a_core_carrying_a5_and_agree_with_its_signal(run):
    states = te.a5_states(run)
    with pytest.raises(te.TrendEngineRefused, match="RUN_REFUSED"):
        a5_run(None)
    gappy = dict(states)
    del gappy[at(52)]
    with pytest.raises(te.TrendEngineRefused, match="A5 has no state at the decision instant 2020-02-23"):
        a5_run(gappy)
    wrong = dict(states)
    wrong[at(49)] = te.A5State(te.A5_ACTIVE, D(1), 4, day(49), D(100), D("0.1"), True)  # an episode where s = 0
    with pytest.raises(te.TrendEngineRefused, match="A5's state disagrees with the signal at 2020-02-20"):
        a5_run(wrong)
    a4_states = {instant: te.A4State(D(1), te.A4_NO_SIGNAL, None, None, None) for instant in states}
    with pytest.raises(te.TrendEngineRefused, match="A5 has no state at the decision instant"):
        a5_run(a4_states)  # A4's states are not A5's


def reentry_replay(quantity):
    """A core carrying A5, replayed to the day before a tranche is earned, then the NAV stop put in force with
    ``quantity`` still held (a sale that lapsed), and the tranche's decision made (spec §7)."""

    closes = [100 + index % 2 for index in range(50)] + [104, 108]
    states = {at(index): te.A5_OFF for index in range(40, 50)}
    states[at(50)] = te.A5State(te.A5_ACTIVE, D("0.25"), 1, day(50), D(104), D("0.03"), False)
    states[at(51)] = te.A5State(te.A5_ACTIVE, D("0.5"), 2, day(50), D(104), D("0.03"), True)
    replay = te._Replay(A5_STRATEGY, LONG, cost_profile("base"), DATA_WINDOW, utc(2026, 1, 1), states)
    for index, close in enumerate(closes[:-1]):
        replay.decide(at(index), daily_bar(day(index), D(close)))
    replay.pending = None  # the first tranche's order lapsed
    replay.nav_stop, replay.quantity, replay.cash = True, D(quantity), D(-50)
    replay.decide(at(51), daily_bar(day(51), D(108)))
    return replay.records[-1]


def test_a_tranche_earned_under_the_nav_stop_sells_what_is_held_and_buys_nothing():
    held = reentry_replay("2")
    assert held[te.A5_RECORD_FIELD]["rose"] is True and held["share"] == "1"
    assert (held["nav_stop"], held["target"], held["outcome"], held["delta"]) == (True, "0", tc.ORDER, "-2")
    assert tc.STATE_CHANGE in held["triggers"] and tc.ZERO_TARGET in held["triggers"]
    empty = reentry_replay("0")
    assert (empty["nav_stop"], empty["target"], empty["outcome"], empty["delta"]) == (True, "0", tc.NO_ORDER_ZERO_QUANTITY, "0")


# --- the runner: A5's configuration, plan and inputs (spec §3, §9, policy V8 §9) --------------------------------


def test_a1s_to_a4s_plans_and_their_spec_hashes_are_unchanged():
    plans = (("rbt104_a1_v1", tr.a1_plan()), ("rbt104_a2_v1", tr.a2_plan()), ("rbt104_a3_v1", tr.a3_plan()), ("rbt104_a4_v1", tr.a4_plan()))
    for name, plan in plans:
        index = json.loads((REPOSITORY / "backtest_evidence" / "research_backtest_v2" / f"{name}_index.json").read_bytes())
        committed = [(entry["entry_id"], entry["purpose"], entry["spec_sha256"]) for entry in index["entries"]]
        assert committed == [(planned.entry_id, planned.configuration.purpose, planned.configuration.spec_sha256()) for planned in plan]


def test_a5s_plan_is_the_baseline_and_the_baseline_with_a5_on_every_venue_and_rung():
    plan = tr.a5_plan()
    assert len(plan) == 18 and [planned.entry_id for planned in plan[:2]] == ["CORE.BITSTAMP.optimistic", "CORE_A5.BITSTAMP.optimistic"]
    assert {planned.configuration for planned in plan} == {tr.CORE_CONFIGURATION, tr.A5_CONFIGURATION}
    a5 = tr.A5_CONFIGURATION
    assert (a5.purpose, a5.kind, a5.parameters, a5.addons, a5.label, a5.compared_to) == (tr.ADDON_A5_PURPOSE, tc.CORE, tc.RULEBOOK_PARAMETERS, (tc.A5,), None, None)
    spec = a5.spec()
    assert {key: value for key, value in spec.items() if key != "addons"} == tr.CORE_CONFIGURATION.spec()
    assert spec["addons"] == [{"addon": "A5", "spec_file": "docs/strategy/swing_v2_0_addon_a5_pyramid_sizing_v1.md", "spec_sha256": tr.A5_SPEC_SHA256, "parameters": te.a5_parameters()}]
    others = (tr.CORE_CONFIGURATION, tr.A1_CONFIGURATION, tr.A2_CONFIGURATION, tr.A3_CONFIGURATION, tr.A4_CONFIGURATION)
    assert len({a5.spec_sha256(), *(other.spec_sha256() for other in others)}) == 6
    assert not (tr.uses_basis(plan) or tr.uses_funding(plan) or tr.uses_etf_flows(plan))
    assert tr.plan_identity(rr.DATA, plan) == rr.DATA.identity() == tr.plan_identity(rr.DATA, tr.a4_plan())
    assert tr.stored_plan_kind(tr._as_json([planned.as_record() for planned in plan]), "p") == tr.A5_PLAN
    with pytest.raises(tr.TrendRunnerRefused, match="nor A4's plan, nor A5's plan"):
        tr.stored_plan_kind(tr._as_json([planned.as_record() for planned in plan[:-1]]), "p")
    for bad in (dict(purpose=tr.CORE_PURPOSE, addons=(tc.A5,)), dict(purpose=tr.ADDON_A5_PURPOSE, addons=()), dict(purpose=tr.ADDON_A5_PURPOSE, addons=(tc.A4,))):
        with pytest.raises(tr.TrendRunnerRefused, match="PLAN_REFUSED"):
            tr.Configuration("X", kind=tc.CORE, **bad)


def test_a_plan_binding_a5s_spec_runs_only_with_the_approved_file(tmp_path):
    with pytest.raises(tr.TrendRunnerRefused, match="SPEC_REFUSED: docs/strategy/swing_v2_0_addon_a5"):
        tr.check_addon_specs(tr.a5_plan(), tmp_path)
    copy = tmp_path / tr.A5_SPEC_PATH
    copy.parent.mkdir(parents=True)
    copy.write_bytes((REPOSITORY / tr.A5_SPEC_PATH).read_bytes() + b"\n")
    with pytest.raises(tr.TrendRunnerRefused, match="SPEC_REFUSED"):
        tr.check_addon_specs(tr.a5_plan(), tmp_path)
    copy.write_bytes((REPOSITORY / tr.A5_SPEC_PATH).read_bytes())
    tr.check_addon_specs(tr.a5_plan(), tmp_path)
    with pytest.raises(tr.TrendRunnerRefused, match="SPEC_REFUSED: docs/strategy/swing_v2_0_addon_a4"):
        tr.check_addon_specs(tr.a4_plan(), tmp_path)  # A5's file is not A4's


# --- the runner: an A5 plan on synthetic data -------------------------------------------------------------------

LONG_CORE = tr.Configuration("CORE", tr.CORE_PURPOSE, tc.CORE, LONG)
LONG_A5 = tr.Configuration("CORE_A5", tr.ADDON_A5_PURPOSE, tc.CORE, LONG, addons=(tc.A5,))
SCALES = {"BITSTAMP": D(1), "COINBASE": D("1.01"), "BITFINEX": D("0.99")}  # each venue priced a little apart
TAILS = {"BITSTAMP": D("1.01"), "COINBASE": D("1.02"), "BITFINEX": D("1.03")}  # and climbing apart at the end


def a5_data():
    bars, digests = {}, {}
    for index, venue in enumerate(tr.VENUE_IDS):
        path = PATH + [D(140) * TAILS[venue] ** step for step in range(1, 21)]
        closes = [D(close) * SCALES[venue] for close in path]
        bars[venue] = tuple(hourly_series(closes, missing_hours=MISSING, venue=rr.VENUE_FIXTURES[venue]))
        digests[venue] = str(index) * 64
    return tr.FrozenVenueBars(bars, digests, "p" * 40, "i" * 64)


A5_DATA = a5_data()


def small_a5_plan(venues=tr.VENUE_IDS, rungs=("base", "stress")):
    return tuple(tr.PlannedRun(configuration, venue, rung) for venue in venues for rung in rungs for configuration in (LONG_CORE, LONG_A5))


A5_PLAN = small_a5_plan()


@pytest.fixture(scope="module")
def executed():
    return tr.execute_plan(A5_PLAN, A5_DATA, plan_id="a5_v1", ticket="RBT-104", code_commit=CODE)


def test_an_a5_plan_runs_each_core_carrying_a5_on_the_states_of_the_core_on_its_venue_and_rung(executed):
    planned_bytes, files, completed = executed
    planned = json.loads(planned_bytes)
    assert planned["manifest"]["dataset"] == A5_DATA.identity()  # the venue manifests alone
    assert [entry["status"] for entry in completed["entries"]] == [tr.COMPLETED] * len(A5_PLAN)
    states_by_venue = {}
    for planned_run in A5_PLAN:
        result = json.loads(files[planned_run.result_file])
        records = result["run"]["records"]
        if planned_run.configuration is LONG_A5:
            baseline = json.loads(files[tr.result_file(f"CORE.{planned_run.venue}.{planned_run.rung}")])
            core = te.run_trend_backtest(
                A5_DATA.bars[planned_run.venue], strategy=tc.CORE_STRATEGY, cost_profile=cost_profile(planned_run.rung), parameters=LONG, window=DATA_WINDOW
            )
            assert json.loads(tr.canonical_json_bytes(core.as_record()))["records"] == baseline["run"]["records"]
            states = {instant.isoformat(): state.as_record() for instant, state in te.a5_states(core).items()}
            assert result["run"]["strategy"]["addons"] == ["A5"]
            assert {record["instant"]: record[te.A5_RECORD_FIELD] for record in records if record[te.A5_RECORD_FIELD] is not None} == states
            states_by_venue.setdefault(planned_run.venue, []).append(states)
            tranches = {record[te.A5_RECORD_FIELD]["tranches"] for record in records if record[te.A5_RECORD_FIELD] is not None}
            assert tranches == {None, 1, 2, 3, 4}  # A5 both started small and reached full size over the span
        else:
            assert all(te.A5_RECORD_FIELD not in record for record in records) and "addons" not in result["run"]["strategy"]
    assert all(len(found) == 2 and found[0] == found[1] for found in states_by_venue.values())  # the same on each rung


def test_a5s_states_come_from_a_run_of_the_core_on_each_entrys_venue_and_rung(monkeypatch):
    calls = []
    real = te.a5_states
    monkeypatch.setattr(te, "a5_states", lambda run: calls.append((run.venue, run.cost_profile.profile, run.strategy)) or real(run))
    for name in ("a1_states", "a2_states", "a3_states", "a4_states"):
        monkeypatch.setattr(te, name, lambda *args: pytest.fail("an A5 plan reads no other add-on's states"))
    tr.execute_plan(small_a5_plan(("BITSTAMP", "COINBASE"), ("base",)), A5_DATA, plan_id="a5_v1", ticket="RBT-104", code_commit=CODE)
    assert calls == [("BITSTAMP", "base", tc.CORE_STRATEGY), ("COINBASE", "base", tc.CORE_STRATEGY)]


def test_an_a5_result_passes_the_ledgers_structural_checks_and_a_tampered_one_does_not(executed):
    planned_bytes, files, _ = executed
    planned = json.loads(planned_bytes)
    entries = {entry["entry_id"]: entry for entry in planned["entries"]}
    for identifier in ("CORE_A5.BITSTAMP.base", "CORE.BITSTAMP.base"):
        assert tr._is_planned_result(json.loads(files[tr.result_file(identifier)]), entries[identifier], planned["manifest"], "a5_v1")
    a5 = json.loads(files[tr.result_file("CORE_A5.BITSTAMP.base")])
    entry = entries["CORE_A5.BITSTAMP.base"]

    def tampered(change):
        copy = json.loads(json.dumps(a5))
        change(copy)
        return copy

    def set_addons(names):
        def change(copy):
            for place in (copy["run_manifest"]["strategy"], copy["run"]["strategy"]):
                place["addons"] = names

        return change

    def rename(copy):
        evaluated = next(record for record in copy["run"]["records"] if record[te.A5_RECORD_FIELD] is not None)
        evaluated[te.A5_RECORD_FIELD]["multiplier"] = evaluated[te.A5_RECORD_FIELD].pop("fraction")

    def as_a4(copy):
        for record in copy["run"]["records"]:
            record[te.A4_RECORD_FIELD] = record.pop(te.A5_RECORD_FIELD)

    for change in (set_addons(["A4"]), set_addons(["A4", "A5"]), rename, as_a4, lambda copy: copy["run"]["records"][0].pop(te.A5_RECORD_FIELD)):
        assert not tr._is_planned_result(tampered(change), entry, planned["manifest"], "a5_v1")


# --- the add-on report and the keep decision (policy V8 §9, spec §9) -------------------------------------------


@pytest.fixture(scope="module")
def a5_built(tmp_path_factory, executed):
    store = tmp_path_factory.mktemp("a5_built") / "store"
    planned_bytes, files, _ = executed
    directory = tr.plan_directory(store, "a5_v1")
    directory.mkdir(parents=True)
    (directory / tr.PLANNED_FILE).write_bytes(planned_bytes)
    for name, data in files.items():
        (directory / name).write_bytes(data)
    return store


@pytest.fixture
def a5_store(a5_built, tmp_path, monkeypatch):
    copy = tmp_path / "store"
    shutil.copytree(a5_built, copy)
    monkeypatch.setattr(tr, "a5_plan", lambda: A5_PLAN)
    return copy


def a5_report(store, **kwargs):
    report_bytes, index_bytes = tr.a5_report(store, "a5_v1", ticket="RBT-104", code_commit=CODE, **kwargs)
    return json.loads(report_bytes), json.loads(index_bytes), report_bytes


def test_the_comparison_span_starts_at_the_trading_start(executed):
    _, files, _ = executed
    for venue in tr.VENUE_IDS:
        result = json.loads(files[tr.result_file(f"CORE_A5.{venue}.base")])
        start = tr.addon_comparison_start(result, tc.A5)
        assert start == datetime.fromisoformat(result["run"]["trading_start"]) == at(40)
    never = json.loads(files[tr.result_file("CORE_A5.BITSTAMP.base")])
    for record in never["run"]["records"]:
        record[te.A5_RECORD_FIELD] = None
    assert tr.addon_comparison_start(never, tc.A5) is None


def test_a5_is_kept_only_when_its_calmar_is_higher_on_all_three_venues_at_base(executed, monkeypatch):
    _, files, _ = executed
    results = {planned.entry_id: json.loads(files[planned.result_file]) for planned in A5_PLAN}
    values: dict = {}

    def fake(stored, first, last):
        return {"first_instant": first.isoformat(), "last_instant": last.isoformat(), "cagr": None, "maximum_drawdown": None, "calmar": values[stored.day_ends[-1].nav]}

    navs = {identifier: tr.stored_day_ends(result).day_ends[-1].nav for identifier, result in results.items()}
    assert len(set(navs.values())) == len(navs)
    monkeypatch.setattr(tr.metrics, "span_calmar", fake)

    def keep(a5_values, core_values):
        values.clear()
        for venue in tr.VENUE_IDS:
            for rung in ("base", "stress"):
                values[navs[f"CORE.{venue}.{rung}"]] = {"value": core_values[venue], "reason": None, "count": 1}
                values[navs[f"CORE_A5.{venue}.{rung}"]] = {"value": a5_values[venue], "reason": None if a5_values[venue] else "X", "count": 1}
        return tr.addon_keep(results, tc.A5)

    ones = {"BITSTAMP": "1", "COINBASE": "1", "BITFINEX": "1"}
    higher = keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": "2"}, ones)
    assert higher["decision"] == tr.KEPT and higher["addon"] == "A5" and higher["baseline"] == tr.A5_BASELINE
    assert [record["first_instant"] for record in higher["venues"]] == [at(40).isoformat()] * 3 and "with_a5" in higher["venues"][0]
    assert keep({"BITSTAMP": "2", "COINBASE": "1", "BITFINEX": "2"}, ones)["decision"] == tr.NOT_KEPT  # a tie
    assert keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": "0.5"}, ones)["venues"][2]["reason"] == tr.NOT_HIGHER
    assert keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": None}, ones)["venues"][2]["reason"] == tr.CALMAR_UNDEFINED
    keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": "2"}, ones)
    assert tr.addon_keep({**results, "CORE_A5.BITFINEX.base": None}, tc.A5)["venues"][2]["reason"] == tr.NO_RESULT
    never = json.loads(json.dumps(results["CORE_A5.BITSTAMP.base"]))
    for record in never["run"]["records"]:
        record[te.A5_RECORD_FIELD] = None
    assert tr.addon_keep({**results, "CORE_A5.BITSTAMP.base": never}, tc.A5)["venues"][0]["reason"] == tr.A5_NOT_DEFINED


def test_the_a5_report_carries_the_comparison_the_keep_decision_and_a_value_free_index(a5_store):
    report, index, report_bytes = a5_report(a5_store)
    assert report["report_version"] == tr.ADDON_REPORT_VERSION and report["addon"] == tr.A5_CONFIGURATION.spec()["addons"][0]
    assert report["identity"]["dataset"] == A5_DATA.identity()
    assert report["counts"] == {"runs": len(A5_PLAN), tr.COMPLETED: len(A5_PLAN)}
    assert report["ledger"]["trial_count"] == 2  # the core and the core with A5
    assert len(report["comparisons"]) == 3 * len(tr.COST_PROFILES) and report["keep"]["decision"] in (tr.KEPT, tr.NOT_KEPT)
    assert report["keep"]["venues"] == [record for record in report["comparisons"] if record["rung"] == "base"]
    assert report["keep"]["baseline"] == tr.A5_BASELINE
    for entry in (entry for entry in report["runs"] if entry["config_id"] == "CORE_A5"):
        assert set(entry["a5"]) == {"evaluated", "states", "tranches"} and entry["a5"]["evaluated"] > 0
        assert set(entry["a5"]["states"]) == set(te.A5_STATES) and set(entry["a5"]["tranches"]) == {"1", "2", "3", "4"}
    assert all("a5" not in entry and "a4" not in entry for entry in report["runs"] if entry["config_id"] == "CORE")
    assert (index["addon"], index["addon_spec_sha256"]) == ("A5", tr.A5_SPEC_SHA256)
    assert index["files"] == {tr.A5_REPORT_FILE: {"sha256": hashlib.sha256(report_bytes).hexdigest(), "size": len(report_bytes)}}
    assert "calmar" not in json.dumps(index) and "KEPT" not in json.dumps(index) and "tranches" not in json.dumps(index)
    assert a5_report(a5_store, snapshot=report["ledger"]["entries"])[2] == report_bytes


def test_each_add_on_report_takes_only_its_own_kind_of_plan(a5_store):
    rr.write_plan(a5_store, "dev_v1", rt.small_plan(), A5_DATA)
    with pytest.raises(tr.TrendRunnerRefused, match="is not A5's plan"):
        tr.a5_report(a5_store, "dev_v1", ticket="RBT-104", code_commit=CODE)
    with pytest.raises(tr.TrendRunnerRefused, match="is not A4's plan"):
        tr.a4_report(a5_store, "a5_v1", ticket="RBT-104", code_commit=CODE)
    assert tr.plan_kind_at(tr.plan_directory(a5_store, "a5_v1"), "a5_v1") == tr.A5_PLAN
    assert tr.report_file_of_kind(tr.A5_PLAN) == "a5_report.json" and tr.report_of_kind(tr.A5_PLAN) is tr.a5_report


# --- the command line: run, verify, report and verify-report of an A5 plan -------------------------------------


@pytest.fixture
def a5_world(tmp_path, monkeypatch):
    public, store = tmp_path / "public", tmp_path / "store"
    (public / tp.PUBLIC_DIRECTORY).mkdir(parents=True)
    (store / ".git").mkdir(parents=True)
    monkeypatch.setattr(build, "PUBLIC_REPOSITORY", public)
    monkeypatch.setattr(build, "code_commit", lambda repository: CODE)
    monkeypatch.setattr(tr, "load_frozen_venue_bars", lambda store_: A5_DATA)
    monkeypatch.setattr(tr, "a5_plan", lambda: A5_PLAN)
    monkeypatch.setattr(tr, "development_plan", lambda: rt.small_plan())
    return SimpleNamespace(public=public, store=store)


def a5_command(world, *args):
    lines: list[str] = []
    status = tr.main([*args, "--store", str(world.store), "--plan-id", "a5_v1", "--ticket", "RBT-104"], out=lines.append)
    return status, lines


def test_an_a5_plan_refuses_to_run_without_its_approved_spec_and_writes_nothing(a5_world):
    status, lines = a5_command(a5_world, "run", "--plan-kind", "A5")
    assert status == 2 and "SPEC_REFUSED" in lines[-1]
    assert not (a5_world.store / tr.PRIVATE_LAYOUT).exists() and list((a5_world.public / tp.PUBLIC_DIRECTORY).iterdir()) == []


def test_an_a5_plan_runs_verifies_and_reports_from_the_command_line(a5_world):
    spec = a5_world.public / tr.A5_SPEC_PATH
    spec.parent.mkdir(parents=True)
    spec.write_bytes((REPOSITORY / tr.A5_SPEC_PATH).read_bytes())
    status, lines = a5_command(a5_world, "run", "--plan-kind", "A5")
    assert status == 0, lines
    assert lines[0] == f"plan a5_v1: {len(A5_PLAN)} entries written to the ledger before any run"
    status, lines = a5_command(a5_world, "verify")
    assert (status, lines[-1]) == (0, f"plan a5_v1: reproduced byte for byte ({3 * len(A5_PLAN) + 3} files)")
    status, lines = a5_command(a5_world, "report")
    assert (status, lines[-1]) == (0, "plan a5_v1: a5_report.json (private) and a5_v1_report_index.json (public) written")
    status, lines = a5_command(a5_world, "verify-report")
    assert (status, lines[-1]) == (0, "plan a5_v1: report reproduced byte for byte")
    index = json.loads((a5_world.public / tp.PUBLIC_DIRECTORY / "a5_v1_report_index.json").read_bytes())
    assert index["addon"] == "A5" and index["counts"]["trial_count"] == 2
    spec.write_bytes(spec.read_bytes() + b"\n")
    status, lines = a5_command(a5_world, "verify")
    assert status == 2 and "SPEC_REFUSED" in lines[-1]
