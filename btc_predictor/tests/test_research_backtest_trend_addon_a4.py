"""RBT-104-A4: add-on A4, the distant emergency stop (spec ``A4_DISTANT_EMERGENCY_STOP_V1``, policy V8 §9).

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
# a ladder with slow exits, so a 25% fall can come while the sub-rules are still IN: the 20-bar sub-rule exits on the
# lowest of the previous 10 closes, the 40-bar one on the lowest of the previous 20
LONG = tc.TrendCoreParameters(ladder=(20, 40), sigma_star=D("0.50"), volatility_window=2)
# 50 flat days, then a rally to 200; a fall to exactly 75% of it; a close above the old peak; a crash that turns the
# signal off; an incomplete day (58); a breakout to 220; a peak of 230; a close just above 75% of it, then at it
PATH = [100] * 50 + [110, 125, 145, 170, 200, 150, 210, 90, 95, 220, 230, "172.51", "172.5"] + [180] * 10
MISSING = (midnight(START + 58 * DAY) + timedelta(hours=23),)
A4_STRATEGY = tc.Strategy(tc.CORE, addons=(tc.A4,))


def at(index):
    """The decision instant of the day ``index`` of the series: 00:00 UTC on the next day."""

    return midnight(START + (index + 1) * DAY)


def day(index):
    return START + index * DAY


def core_run(path=PATH, *, rung="base", parameters=LONG, missing=MISSING, venue=None):
    bars = hourly_series(path, missing_hours=missing, **({"venue": venue} if venue else {}))
    return te.run_trend_backtest(bars, strategy=tc.CORE_STRATEGY, cost_profile=cost_profile(rung), parameters=parameters, window=DATA_WINDOW)


@pytest.fixture(scope="module")
def run():
    return core_run()


def stopped(start, peak, on):
    return te.A4State(D(0), te.A4_STOPPED, day(start), D(peak), day(on))


def active(start, peak):
    return te.A4State(D(1), te.A4_ACTIVE, day(start), D(peak), None)


NO_SIGNAL = te.A4State(D(1), te.A4_NO_SIGNAL, None, None, None)


# --- A4's owner on a real run of the core (spec §3, §4) ---------------------------------------------------------


def test_a4_stops_at_75_percent_of_the_peak_and_lifts_only_at_a_breakout(run):
    states = te.a4_states(run)
    assert run.trading_start == at(40)
    expected = {
        49: NO_SIGNAL,  # the signal is off: both sub-rules OUT
        50: active(50, 110),  # both break out: the episode begins at that close
        54: active(50, 200),
        55: stopped(50, 200, 55),  # 150 = 0.75 × 200, both sub-rules still IN: the boundary stops
        56: stopped(50, 200, 55),  # 210 passes the old peak, but nothing breaks out: P stays frozen (F1)
        57: stopped(50, 200, 55),  # the crash turns the signal off; A4 stays stopped
        59: active(59, 220),  # day 58 had no decision; 220 breaks out: re-entry, the peak restarts there
        60: active(59, 230),
        61: active(59, 230),  # 172.51 is above 0.75 × 230 = 172.5
        62: stopped(59, 230, 62),  # at 172.5 exactly
        70: stopped(59, 230, 62),
    }
    for index, state in expected.items():
        assert states[at(index)] == state, index
    record = run.records[(at(55) - run.first_instant) // DAY]
    assert [rule["state"] for rule in record["sub_rules"]] == [tc.IN, tc.IN] and record["share"] == "1"
    assert states[at(55)].as_record() == {"multiplier": "0", "state": "STOPPED", "episode_start": "2020-02-20", "peak": "200", "stopped_on": "2020-02-25"}
    assert states[at(49)].as_record() == {"multiplier": "1", "state": "NO_SIGNAL", "episode_start": None, "peak": None, "stopped_on": None}


def test_a4_is_evaluated_at_the_cores_decisions_from_its_trading_start_only(run):
    states = te.a4_states(run)
    decided = {datetime.fromisoformat(record["instant"]) for record in run.records if record["outcome"] not in (tc.WARM_UP, tc.NO_DECISION_INCOMPLETE_DAY)}
    assert set(states) == decided and min(states) == run.trading_start
    assert at(58) not in states and at(39) not in states  # an incomplete day, and the warm-up
    assert te.a4_state(run, at(59)) == active(59, 220)
    with pytest.raises(te.TrendEngineRefused, match="A4 is not evaluated at 2020-02-29"):
        te.a4_state(run, at(58))


def test_a4s_state_is_a_function_of_the_venues_closes_alone(run):
    # spec §3: no fill, holding, cost or NAV enters it, so it is the same on every rung
    expected = te.a4_states(run)
    for rung in ("optimistic", "stress"):
        assert te.a4_states(core_run(rung=rung)) == expected
    assert te.a4_states(core_run(venue=COINBASE)) == expected  # the same closes on another venue
    other = te.a4_states(core_run([*PATH[:55], 151, *PATH[56:]]))
    assert other[at(55)] == active(50, 200)  # 151 is above 75% of the peak: no stop, and a different path after


def test_a4_reads_only_a_run_of_the_core_alone(run):
    for strategy in (tc.Strategy(tc.B1), tc.Strategy(tc.B2)):
        bars = hourly_series(PATH, missing_hours=MISSING)
        other = te.run_trend_backtest(bars, strategy=strategy, cost_profile=cost_profile("base"), parameters=LONG, window=DATA_WINDOW)
        with pytest.raises(te.TrendEngineRefused, match="ADDON_REFUSED: A4 reads the decisions of a run of the core alone"):
            te.a4_states(other)
    with pytest.raises(te.TrendEngineRefused, match="ADDON_REFUSED"):
        te.a4_states(replace(run, strategy=A4_STRATEGY))
    with pytest.raises(te.TrendEngineRefused, match="ADDON_REFUSED"):
        te.a4_states(run.as_record())  # a run's record, not the run
    assert te.a4_states(core_run([100] * 30, missing=())) == {}  # no trading start: never evaluated


# --- A4's owner: the steps on decision records (spec §4) --------------------------------------------------------


def records_run(run, steps):
    """``run`` with its decisions from the trading start replaced by ``steps``: (close, share, sub-rules) per day,
    the sub-rules as (state, changed) pairs; ``None`` for a day without a decision."""

    first = (run.trading_start - run.first_instant) // DAY
    records = list(run.records[:first])
    for offset, step in enumerate(steps):
        instant = run.trading_start + offset * DAY
        record = dict.fromkeys(te.RECORD_FIELDS)
        record.update(instant=instant.isoformat(), day=(instant - DAY).date().isoformat())
        if step is None:
            record["outcome"] = tc.NO_DECISION_INCOMPLETE_DAY
        else:
            close, share, rules = step
            record.update(
                outcome=tc.HOLD_WITHIN_BAND,
                latest_bar_date=(instant - DAY).date().isoformat(),
                close=str(close),
                share=str(share),
                sub_rules=[{"state": state, "changed": changed} for state, changed in rules],
            )
        records.append(record)
    return replace(run, records=tuple(records))


IN_IN = ((tc.IN, False), (tc.IN, False))
OUT_OUT = ((tc.OUT, False), (tc.OUT, False))
BREAKOUT = ((tc.IN, True), (tc.OUT, False))
EXIT = ((tc.OUT, True), (tc.IN, False))


def stepped(run, steps):
    found = te.a4_states(records_run(run, steps))
    return [found.get(run.trading_start + offset * DAY) for offset in range(len(steps))]


def test_an_episode_begins_where_the_signal_turns_on_including_at_the_trading_start(run):
    start = run.trading_start.date() - DAY  # the close's date at the trading start
    found = stepped(run, [(100, "0.5", IN_IN), (120, "0.5", IN_IN), (90, "0", OUT_OUT), (95, "0.5", BREAKOUT), (96, "0.5", IN_IN)])
    assert found[0] == te.A4State(D(1), te.A4_ACTIVE, start, D(100), None)  # on at the trading start: an episode
    assert found[1].peak == D(120) and found[2] == NO_SIGNAL  # the signal off forgets the episode
    assert found[3] == te.A4State(D(1), te.A4_ACTIVE, start + 3 * DAY, D(95), None)  # a new episode, a new peak
    assert found[4].peak == D(96)
    # a new episode cannot stop at its first decision; a later close at 75% of its peak does
    found = stepped(run, [(100, "0", OUT_OUT), (10, "0.25", BREAKOUT), (40, "0.25", IN_IN), ("7.5", "0.25", IN_IN)])
    assert [state.state for state in found] == [te.A4_NO_SIGNAL, te.A4_ACTIVE, te.A4_ACTIVE, te.A4_STOPPED]
    assert found[3] == te.A4State(D(0), te.A4_STOPPED, start + DAY, D(40), start + 3 * DAY)


def test_only_an_out_to_in_change_lifts_the_stop_and_the_stopped_record_stays(run):
    start = run.trading_start.date() - DAY
    frozen = te.A4State(D(0), te.A4_STOPPED, start, D(200), start + DAY)
    found = stepped(
        run,
        [
            (200, "1", IN_IN),
            (150, "1", IN_IN),  # stops
            (400, "1", IN_IN),  # far above the old peak, no breakout
            (300, "0.5", EXIT),  # a sub-rule exits: not a re-entry
            None,  # no decision: the state stays
            (200, "0", OUT_OUT),  # the signal off: still stopped
            (210, "0.5", BREAKOUT),  # a breakout lifts it, with a new episode there
        ],
    )
    assert found[1] == found[2] == found[3] == found[5] == frozen and found[4] is None
    assert found[6] == te.A4State(D(1), te.A4_ACTIVE, start + 6 * DAY, D(210), None)


def test_a_breakout_while_active_keeps_the_episode_and_its_peak(run):
    start = run.trading_start.date() - DAY
    found = stepped(run, [(100, "0.25", BREAKOUT), (130, "0.5", BREAKOUT), (120, "0.75", ((tc.IN, False), (tc.IN, True)))])
    assert [state.episode_start for state in found] == [start] * 3 and found[2].peak == D(130)


def test_the_stop_is_exact_in_the_cores_context_whatever_the_callers(run):
    peak = D("123456.789123456789")
    boundary = D("0.75") * peak  # exact: 92592.59184259259175
    steps = [(peak, "1", IN_IN), (boundary + D("1e-14"), "1", IN_IN), (boundary, "1", IN_IN)]
    expected = stepped(run, steps)
    assert [state.state for state in expected] == [te.A4_ACTIVE, te.A4_ACTIVE, te.A4_STOPPED]
    with localcontext(Context(prec=5, rounding=ROUND_DOWN)):
        again = stepped(run, steps)
    assert again == expected and [state.as_record() for state in again] == [state.as_record() for state in expected]


def test_a4s_parameters_are_its_specs_and_its_spec_file_is_the_approved_one():
    assert te.a4_parameters() == {
        "spec_version": "A4_DISTANT_EMERGENCY_STOP_V1",
        "stop_fraction": "0.75",
        "boundary": "INCLUSIVE",
        "peak": "HIGHEST_CLOSE_SINCE_SIGNAL_ON_OR_REENTRY",
        "peak_while_stopped": "FROZEN_AT_STOP",
        "check": "DAILY_CLOSE_AT_DECISIONS",
        "stopped_multiplier": "0",
        "reentry": "SUB_RULE_OUT_TO_IN",
        "staleness": "NONE",
        "rebalance_trigger": False,
    }
    data = (REPOSITORY / tr.A4_SPEC_PATH).read_bytes()
    assert hashlib.sha256(data).hexdigest() == tr.A4_SPEC_SHA256 == "13d7e30523f752dfa77ce8d6164c9b5e6d544a82009a330587e593d20da08b75"
    assert te.A4_STATES == ("NO_SIGNAL", "ACTIVE", "STOPPED") and te.A4_STATE_FIELDS == ("multiplier", "state", "episode_start", "peak", "stopped_on")


# --- the engine: a run of a core carrying A4 (spec §2, §7, §8) --------------------------------------------------


def a4_run(states, path=PATH, rung="base"):
    bars = hourly_series(path, missing_hours=MISSING)
    return te.run_trend_backtest(bars, strategy=A4_STRATEGY, cost_profile=cost_profile(rung), parameters=LONG, window=DATA_WINDOW, addon_states=states)


def test_a_run_carrying_a4_sells_at_the_stop_and_buys_again_at_the_breakout(run):
    states = te.a4_states(run)
    carried = a4_run(states)
    assert carried.strategy.as_record() == {"kind": tc.CORE, "constant_target": None, "addons": ["A4"]}
    records = {datetime.fromisoformat(record["instant"]): record for record in carried.records}
    for instant, record in records.items():
        assert (record[te.A4_RECORD_FIELD] is None) == (instant not in states)
        if instant in states:
            assert record[te.A4_RECORD_FIELD] == states[instant].as_record() and record["multiplier"] == states[instant].as_record()["multiplier"]
    # until the stop, the run is the core's
    core = {datetime.fromisoformat(record["instant"]): record for record in run.records}
    for index in range(41, 55):
        assert {key: value for key, value in records[at(index)].items() if key != te.A4_RECORD_FIELD} == core[at(index)]
    stop = records[at(55)]  # the target is 0, and trigger 3 sells the whole holding; no sub-rule changed there
    assert (stop["target"], stop["outcome"]) == ("0", tc.ORDER) and tc.ZERO_TARGET in stop["triggers"] and tc.STATE_CHANGE not in stop["triggers"]
    assert D(stop["delta"]) < 0
    assert records[at(56)]["target"] == "0" and records[at(56)]["outcome"] == tc.HOLD_WITHIN_BAND  # stopped, nothing held
    back = records[at(59)]  # the breakout is trigger 1, and the move to the target is bought
    assert back["multiplier"] == "1" and tc.STATE_CHANGE in back["triggers"] and back["outcome"] == tc.ORDER and D(back["delta"]) > 0
    fills = {fill.decision_instant: fill for fill in carried.fills}
    assert fills[at(55)].side == "sell" and fills[at(55)].quantity_after == 0 and fills[at(59)].side == "buy"
    assert te.A2_RECORD_FIELD not in stop and te.A3_RECORD_FIELD not in stop


def test_a4s_states_go_to_a_core_carrying_a4_and_cover_its_decisions(run):
    states = te.a4_states(run)
    with pytest.raises(te.TrendEngineRefused, match="RUN_REFUSED"):
        te.run_trend_backtest(hourly_series(PATH, missing_hours=MISSING), strategy=tc.CORE_STRATEGY, cost_profile=cost_profile("base"), parameters=LONG, window=DATA_WINDOW, addon_states=states)
    with pytest.raises(te.TrendEngineRefused, match="RUN_REFUSED"):
        a4_run(None)
    gappy = dict(states)
    del gappy[at(50)]
    with pytest.raises(te.TrendEngineRefused, match="A4 has no state at the decision instant 2020-02-21"):
        a4_run(gappy)
    a3_states = {instant: te.A3State(D(1), None, None, None, te.A3_INPUT_MISSING) for instant in states}
    with pytest.raises(te.TrendEngineRefused, match="A4 has no state at the decision instant"):
        a4_run(a3_states)  # A3's states are not A4's


def reentry_replay(quantity):
    """A core carrying A4, replayed to the day before a breakout with A4 stopped, then the NAV stop put in force with
    ``quantity`` still held (a sale that lapsed), and the breakout decided (spec §7, re-review N1)."""

    closes = [100] * 50 + [110, 125, 90, 95, 130]  # 130 breaks out after the crash: A4 re-enters at day 54
    states = {at(index): stopped(50, 125, 52) for index in range(40, 55)}
    states[at(54)] = active(54, 130)
    replay = te._Replay(A4_STRATEGY, LONG, cost_profile("base"), DATA_WINDOW, utc(2026, 1, 1), states)
    for index, close in enumerate(closes[:-1]):
        replay.decide(at(index), daily_bar(day(index), D(close)))
    replay.nav_stop, replay.quantity, replay.cash = True, D(quantity), D(-50)
    replay.decide(at(54), daily_bar(day(54), D(130)))
    return replay.records[-1]


def test_a_reentry_under_the_nav_stop_sells_what_is_held_and_buys_nothing():
    held = reentry_replay("2")
    assert held[te.A4_RECORD_FIELD] == active(54, 130).as_record() and held["multiplier"] == "1"
    assert any(rule["changed"] and rule["state"] == tc.IN for rule in held["sub_rules"])  # the breakout
    assert (held["nav_stop"], held["target"], held["outcome"], held["delta"]) == (True, "0", tc.ORDER, "-2")
    assert tc.STATE_CHANGE in held["triggers"] and tc.ZERO_TARGET in held["triggers"]  # trigger 1, and trigger 3 sells
    empty = reentry_replay("0")
    assert (empty["nav_stop"], empty["target"], empty["outcome"], empty["delta"]) == (True, "0", tc.NO_ORDER_ZERO_QUANTITY, "0")


# --- the runner: A4's configuration, plan and inputs (spec §3, §9, policy V8 §9) --------------------------------


def test_a1s_a2s_and_a3s_plans_and_their_spec_hashes_are_unchanged():
    for name, plan in (("rbt104_a1_v1", tr.a1_plan()), ("rbt104_a2_v1", tr.a2_plan()), ("rbt104_a3_v1", tr.a3_plan())):
        index = json.loads((REPOSITORY / "backtest_evidence" / "research_backtest_v2" / f"{name}_index.json").read_bytes())
        committed = [(entry["entry_id"], entry["purpose"], entry["spec_sha256"]) for entry in index["entries"]]
        assert committed == [(planned.entry_id, planned.configuration.purpose, planned.configuration.spec_sha256()) for planned in plan]


def test_a4s_plan_is_the_baseline_and_the_baseline_plus_a4_on_every_venue_and_rung():
    plan = tr.a4_plan()
    assert len(plan) == 18 and [planned.entry_id for planned in plan[:2]] == ["CORE.BITSTAMP.optimistic", "CORE_A4.BITSTAMP.optimistic"]
    assert {planned.configuration for planned in plan} == {tr.CORE_CONFIGURATION, tr.A4_CONFIGURATION}
    a4 = tr.A4_CONFIGURATION
    assert (a4.purpose, a4.kind, a4.parameters, a4.addons) == (tr.ADDON_A4_PURPOSE, tc.CORE, tc.RULEBOOK_PARAMETERS, (tc.A4,))
    assert (a4.label, a4.compared_to) == (None, None) and plan[1].as_record()["label"] is None  # a trial, as A1 to A3
    spec = a4.spec()
    assert {key: value for key, value in spec.items() if key != "addons"} == tr.CORE_CONFIGURATION.spec()
    assert spec["addons"] == [{"addon": "A4", "spec_file": "docs/strategy/swing_v2_0_addon_a4_distant_emergency_stop_v1.md", "spec_sha256": tr.A4_SPEC_SHA256, "parameters": te.a4_parameters()}]
    others = (tr.CORE_CONFIGURATION, tr.A1_CONFIGURATION, tr.A2_CONFIGURATION, tr.A3_CONFIGURATION)
    assert len({a4.spec_sha256(), *(other.spec_sha256() for other in others)}) == 5
    # A4 reads only the venues' own bars: its plan binds the venue manifests alone, as the development plan does
    assert not (tr.uses_basis(plan) or tr.uses_funding(plan) or tr.uses_etf_flows(plan))
    assert tr.plan_identity(rr.DATA, plan) == rr.DATA.identity() == tr.plan_identity(rr.DATA, tr.development_plan())
    assert tr.stored_plan_kind(tr._as_json([planned.as_record() for planned in plan]), "p") == tr.A4_PLAN
    with pytest.raises(tr.TrendRunnerRefused, match="nor A3's plan, nor A4's plan"):
        tr.stored_plan_kind(tr._as_json([planned.as_record() for planned in plan[:-1]]), "p")
    for bad in (dict(purpose=tr.CORE_PURPOSE, addons=(tc.A4,)), dict(purpose=tr.ADDON_A4_PURPOSE, addons=()), dict(purpose=tr.ADDON_A4_PURPOSE, addons=(tc.A3,))):
        with pytest.raises(tr.TrendRunnerRefused, match="PLAN_REFUSED"):
            tr.Configuration("X", kind=tc.CORE, **bad)


def test_a_plan_binding_a4s_spec_runs_only_with_the_approved_file(tmp_path):
    with pytest.raises(tr.TrendRunnerRefused, match="SPEC_REFUSED: docs/strategy/swing_v2_0_addon_a4"):
        tr.check_addon_specs(tr.a4_plan(), tmp_path)
    copy = tmp_path / tr.A4_SPEC_PATH
    copy.parent.mkdir(parents=True)
    copy.write_bytes((REPOSITORY / tr.A4_SPEC_PATH).read_bytes() + b"\n")
    with pytest.raises(tr.TrendRunnerRefused, match="SPEC_REFUSED"):
        tr.check_addon_specs(tr.a4_plan(), tmp_path)
    copy.write_bytes((REPOSITORY / tr.A4_SPEC_PATH).read_bytes())
    tr.check_addon_specs(tr.a4_plan(), tmp_path)
    with pytest.raises(tr.TrendRunnerRefused, match="SPEC_REFUSED: docs/strategy/swing_v2_0_addon_a3"):
        tr.check_addon_specs(tr.a3_plan(), tmp_path)  # A4's file is not A3's


# --- the runner: an A4 plan on synthetic data -------------------------------------------------------------------

LONG_CORE = tr.Configuration("CORE", tr.CORE_PURPOSE, tc.CORE, LONG)
LONG_A4 = tr.Configuration("CORE_A4", tr.ADDON_A4_PURPOSE, tc.CORE, LONG, addons=(tc.A4,))
SCALES = {"BITSTAMP": D(1), "COINBASE": D("1.01"), "BITFINEX": D("0.99")}  # each venue priced a little apart
TAILS = {"BITSTAMP": 1, "COINBASE": 2, "BITFINEX": 3}  # and moving apart after the stops, so their results differ


def a4_data():
    bars, digests = {}, {}
    for index, venue in enumerate(tr.VENUE_IDS):
        # after the second stop, a dip and a breakout past 230 bring A4 back in for a tail that differs by venue
        path = PATH + [120, 240] + [240 + step * TAILS[venue] for step in range(38)]
        closes = [D(close) * SCALES[venue] for close in path]
        bars[venue] = tuple(hourly_series(closes, missing_hours=MISSING, venue=rr.VENUE_FIXTURES[venue]))
        digests[venue] = str(index) * 64
    return tr.FrozenVenueBars(bars, digests, "p" * 40, "i" * 64)


A4_DATA = a4_data()


def small_a4_plan(venues=tr.VENUE_IDS, rungs=("base", "stress")):
    return tuple(tr.PlannedRun(configuration, venue, rung) for venue in venues for rung in rungs for configuration in (LONG_CORE, LONG_A4))


A4_PLAN = small_a4_plan()


@pytest.fixture(scope="module")
def executed():
    return tr.execute_plan(A4_PLAN, A4_DATA, plan_id="a4_v1", ticket="RBT-104", code_commit=CODE)


def test_an_a4_plan_runs_each_core_carrying_a4_on_the_states_of_the_core_on_its_venue_and_rung(executed):
    planned_bytes, files, completed = executed
    planned = json.loads(planned_bytes)
    assert planned["manifest"]["dataset"] == A4_DATA.identity()  # the venue manifests alone
    assert [entry["status"] for entry in completed["entries"]] == [tr.COMPLETED] * len(A4_PLAN)
    states_by_venue = {}
    for planned_run in A4_PLAN:
        result = json.loads(files[planned_run.result_file])
        records = result["run"]["records"]
        if planned_run.configuration is LONG_A4:
            baseline = json.loads(files[tr.result_file(f"CORE.{planned_run.venue}.{planned_run.rung}")])
            core = te.run_trend_backtest(
                A4_DATA.bars[planned_run.venue], strategy=tc.CORE_STRATEGY, cost_profile=cost_profile(planned_run.rung), parameters=LONG, window=DATA_WINDOW
            )
            assert json.loads(tr.canonical_json_bytes(core.as_record()))["records"] == baseline["run"]["records"]
            states = {instant.isoformat(): state.as_record() for instant, state in te.a4_states(core).items()}
            assert result["run"]["strategy"]["addons"] == ["A4"]
            assert {record["instant"]: record[te.A4_RECORD_FIELD] for record in records if record[te.A4_RECORD_FIELD] is not None} == states
            states_by_venue.setdefault(planned_run.venue, []).append(states)
            multipliers = {record["multiplier"] for record in records if record[te.A4_RECORD_FIELD] is not None}
            assert multipliers == {"0", "1"}  # A4 both stopped and left the target over the synthetic span
        else:
            assert all(te.A4_RECORD_FIELD not in record for record in records) and "addons" not in result["run"]["strategy"]
    assert all(len(found) == 2 and found[0] == found[1] for found in states_by_venue.values())  # the same on each rung


def test_a4s_states_come_from_a_run_of_the_core_on_each_entrys_venue_and_rung(monkeypatch):
    calls = []
    real = te.a4_states
    monkeypatch.setattr(te, "a4_states", lambda run: calls.append((run.venue, run.cost_profile.profile, run.strategy)) or real(run))
    for name in ("a1_states", "a2_states", "a3_states"):
        monkeypatch.setattr(te, name, lambda *args: pytest.fail("an A4 plan reads no basis, funding or ETF flow"))
    tr.execute_plan(small_a4_plan(("BITSTAMP", "COINBASE"), ("base",)), A4_DATA, plan_id="a4_v1", ticket="RBT-104", code_commit=CODE)
    assert calls == [("BITSTAMP", "base", tc.CORE_STRATEGY), ("COINBASE", "base", tc.CORE_STRATEGY)]
    tr.execute_plan(rt.small_plan(), rr.DATA, plan_id="dev_v1", ticket="RBT-104", code_commit=CODE)
    assert len(calls) == 2


def test_an_a4_result_passes_the_ledgers_structural_checks_and_a_tampered_one_does_not(executed):
    planned_bytes, files, _ = executed
    planned = json.loads(planned_bytes)
    entries = {entry["entry_id"]: entry for entry in planned["entries"]}
    for identifier in ("CORE_A4.BITSTAMP.base", "CORE.BITSTAMP.base"):
        assert tr._is_planned_result(json.loads(files[tr.result_file(identifier)]), entries[identifier], planned["manifest"], "a4_v1")
    a4 = json.loads(files[tr.result_file("CORE_A4.BITSTAMP.base")])
    entry = entries["CORE_A4.BITSTAMP.base"]

    def tampered(change):
        copy = json.loads(json.dumps(a4))
        change(copy)
        return copy

    def set_addons(names):
        def change(copy):
            for place in (copy["run_manifest"]["strategy"], copy["run"]["strategy"]):
                place["addons"] = names

        return change

    def rename(copy):
        evaluated = next(record for record in copy["run"]["records"] if record[te.A4_RECORD_FIELD] is not None)
        evaluated[te.A4_RECORD_FIELD]["reason"] = evaluated[te.A4_RECORD_FIELD].pop("state")

    def as_a3(copy):
        for record in copy["run"]["records"]:
            record[te.A3_RECORD_FIELD] = record.pop(te.A4_RECORD_FIELD)

    for change in (set_addons(["A3"]), set_addons(["A3", "A4"]), rename, as_a3, lambda copy: copy["run"]["records"][0].pop(te.A4_RECORD_FIELD)):
        assert not tr._is_planned_result(tampered(change), entry, planned["manifest"], "a4_v1")


# --- the add-on report and the keep decision (policy V8 §9, spec §9) -------------------------------------------


@pytest.fixture(scope="module")
def a4_built(tmp_path_factory, executed):
    store = tmp_path_factory.mktemp("a4_built") / "store"
    planned_bytes, files, _ = executed
    directory = tr.plan_directory(store, "a4_v1")
    directory.mkdir(parents=True)
    (directory / tr.PLANNED_FILE).write_bytes(planned_bytes)
    for name, data in files.items():
        (directory / name).write_bytes(data)
    return store


@pytest.fixture
def a4_store(a4_built, tmp_path, monkeypatch):
    copy = tmp_path / "store"
    shutil.copytree(a4_built, copy)
    monkeypatch.setattr(tr, "a4_plan", lambda: A4_PLAN)
    return copy


def a4_report(store, **kwargs):
    report_bytes, index_bytes = tr.a4_report(store, "a4_v1", ticket="RBT-104", code_commit=CODE, **kwargs)
    return json.loads(report_bytes), json.loads(index_bytes), report_bytes


def test_the_comparison_span_starts_at_the_trading_start(executed):
    _, files, _ = executed
    for venue in tr.VENUE_IDS:
        result = json.loads(files[tr.result_file(f"CORE_A4.{venue}.base")])
        start = tr.addon_comparison_start(result, tc.A4)
        assert start == datetime.fromisoformat(result["run"]["trading_start"]) == at(40)
    never = json.loads(files[tr.result_file("CORE_A4.BITSTAMP.base")])
    for record in never["run"]["records"]:
        record[te.A4_RECORD_FIELD] = None
    assert tr.addon_comparison_start(never, tc.A4) is None


def test_a4_is_kept_only_when_its_calmar_is_higher_on_all_three_venues_at_base(executed, monkeypatch):
    _, files, _ = executed
    results = {planned.entry_id: json.loads(files[planned.result_file]) for planned in A4_PLAN}
    values: dict = {}

    def fake(stored, first, last):
        return {"first_instant": first.isoformat(), "last_instant": last.isoformat(), "cagr": None, "maximum_drawdown": None, "calmar": values[stored.day_ends[-1].nav]}

    navs = {identifier: tr.stored_day_ends(result).day_ends[-1].nav for identifier, result in results.items()}
    assert len(set(navs.values())) == len(navs)
    monkeypatch.setattr(tr.metrics, "span_calmar", fake)

    def keep(a4_values, core_values):
        values.clear()
        for venue in tr.VENUE_IDS:
            for rung in ("base", "stress"):
                values[navs[f"CORE.{venue}.{rung}"]] = {"value": core_values[venue], "reason": None, "count": 1}
                values[navs[f"CORE_A4.{venue}.{rung}"]] = {"value": a4_values[venue], "reason": None if a4_values[venue] else "X", "count": 1}
        return tr.addon_keep(results, tc.A4)

    ones = {"BITSTAMP": "1", "COINBASE": "1", "BITFINEX": "1"}
    higher = keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": "2"}, ones)
    assert higher["decision"] == tr.KEPT and higher["addon"] == "A4" and higher["baseline"] == tr.A4_BASELINE
    assert [record["first_instant"] for record in higher["venues"]] == [at(40).isoformat()] * 3 and "with_a4" in higher["venues"][0]
    assert keep({"BITSTAMP": "2", "COINBASE": "1", "BITFINEX": "2"}, ones)["decision"] == tr.NOT_KEPT  # a tie
    assert keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": "0.5"}, ones)["venues"][2]["reason"] == tr.NOT_HIGHER
    assert keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": None}, ones)["venues"][2]["reason"] == tr.CALMAR_UNDEFINED
    keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": "2"}, ones)
    assert tr.addon_keep({**results, "CORE_A4.BITFINEX.base": None}, tc.A4)["venues"][2]["reason"] == tr.NO_RESULT
    never = json.loads(json.dumps(results["CORE_A4.BITSTAMP.base"]))
    for record in never["run"]["records"]:
        record[te.A4_RECORD_FIELD] = None
    assert tr.addon_keep({**results, "CORE_A4.BITSTAMP.base": never}, tc.A4)["venues"][0]["reason"] == tr.A4_NOT_DEFINED


def test_the_a4_report_carries_the_comparison_the_keep_decision_and_a_value_free_index(a4_store):
    report, index, report_bytes = a4_report(a4_store)
    assert report["report_version"] == tr.ADDON_REPORT_VERSION and report["addon"] == tr.A4_CONFIGURATION.spec()["addons"][0]
    assert report["identity"]["dataset"] == A4_DATA.identity()
    assert report["counts"] == {"runs": len(A4_PLAN), tr.COMPLETED: len(A4_PLAN)}
    assert report["ledger"]["trial_count"] == 2  # the core and the core plus A4
    assert len(report["comparisons"]) == 3 * len(tr.COST_PROFILES) and report["keep"]["decision"] in (tr.KEPT, tr.NOT_KEPT)
    assert report["keep"]["venues"] == [record for record in report["comparisons"] if record["rung"] == "base"]
    assert report["keep"]["baseline"] == tr.A4_BASELINE
    a4_runs = [entry for entry in report["runs"] if entry["config_id"] == "CORE_A4"]
    for entry in a4_runs:
        assert set(entry["a4"]) == {"evaluated", "multipliers", "states"} and entry["a4"]["evaluated"] > 0
        assert set(entry["a4"]["multipliers"]) == {"0", "1"} and set(entry["a4"]["states"]) == set(te.A4_STATES)
    assert all("a4" not in entry and "a3" not in entry for entry in report["runs"] if entry["config_id"] == "CORE")
    assert (index["addon"], index["addon_spec_sha256"]) == ("A4", tr.A4_SPEC_SHA256)
    assert index["files"] == {tr.A4_REPORT_FILE: {"sha256": hashlib.sha256(report_bytes).hexdigest(), "size": len(report_bytes)}}
    assert "calmar" not in json.dumps(index) and "KEPT" not in json.dumps(index) and "peak" not in json.dumps(index)
    assert a4_report(a4_store, snapshot=report["ledger"]["entries"])[2] == report_bytes


def test_each_add_on_report_takes_only_its_own_kind_of_plan(a4_store):
    rr.write_plan(a4_store, "dev_v1", rt.small_plan(), A4_DATA)
    with pytest.raises(tr.TrendRunnerRefused, match="is not A4's plan"):
        tr.a4_report(a4_store, "dev_v1", ticket="RBT-104", code_commit=CODE)
    with pytest.raises(tr.TrendRunnerRefused, match="is not A3's plan"):
        tr.a3_report(a4_store, "a4_v1", ticket="RBT-104", code_commit=CODE)
    assert tr.plan_kind_at(tr.plan_directory(a4_store, "a4_v1"), "a4_v1") == tr.A4_PLAN
    assert tr.report_file_of_kind(tr.A4_PLAN) == "a4_report.json" and tr.report_of_kind(tr.A4_PLAN) is tr.a4_report


# --- the command line: run, verify, report and verify-report of an A4 plan -------------------------------------


@pytest.fixture
def a4_world(tmp_path, monkeypatch):
    public, store = tmp_path / "public", tmp_path / "store"
    (public / tp.PUBLIC_DIRECTORY).mkdir(parents=True)
    (store / ".git").mkdir(parents=True)
    monkeypatch.setattr(build, "PUBLIC_REPOSITORY", public)
    monkeypatch.setattr(build, "code_commit", lambda repository: CODE)
    monkeypatch.setattr(tr, "load_frozen_venue_bars", lambda store_: A4_DATA)
    monkeypatch.setattr(tr, "a4_plan", lambda: A4_PLAN)
    monkeypatch.setattr(tr, "development_plan", lambda: rt.small_plan())
    return SimpleNamespace(public=public, store=store)


def a4_command(world, *args):
    lines: list[str] = []
    status = tr.main([*args, "--store", str(world.store), "--plan-id", "a4_v1", "--ticket", "RBT-104"], out=lines.append)
    return status, lines


def test_an_a4_plan_refuses_to_run_without_its_approved_spec_and_writes_nothing(a4_world):
    status, lines = a4_command(a4_world, "run", "--plan-kind", "A4")
    assert status == 2 and "SPEC_REFUSED" in lines[-1]
    assert not (a4_world.store / tr.PRIVATE_LAYOUT).exists() and list((a4_world.public / tp.PUBLIC_DIRECTORY).iterdir()) == []


def test_an_a4_plan_runs_verifies_and_reports_from_the_command_line(a4_world):
    spec = a4_world.public / tr.A4_SPEC_PATH
    spec.parent.mkdir(parents=True)
    spec.write_bytes((REPOSITORY / tr.A4_SPEC_PATH).read_bytes())
    status, lines = a4_command(a4_world, "run", "--plan-kind", "A4")
    assert status == 0, lines
    assert lines[0] == f"plan a4_v1: {len(A4_PLAN)} entries written to the ledger before any run"
    status, lines = a4_command(a4_world, "verify")
    assert (status, lines[-1]) == (0, f"plan a4_v1: reproduced byte for byte ({3 * len(A4_PLAN) + 3} files)")
    status, lines = a4_command(a4_world, "report")
    assert (status, lines[-1]) == (0, "plan a4_v1: a4_report.json (private) and a4_v1_report_index.json (public) written")
    status, lines = a4_command(a4_world, "verify-report")
    assert (status, lines[-1]) == (0, "plan a4_v1: report reproduced byte for byte")
    index = json.loads((a4_world.public / tp.PUBLIC_DIRECTORY / "a4_v1_report_index.json").read_bytes())
    assert index["addon"] == "A4" and index["counts"]["trial_count"] == 2
    spec.write_bytes(spec.read_bytes() + b"\n")
    status, lines = a4_command(a4_world, "verify")
    assert status == 2 and "SPEC_REFUSED" in lines[-1]
