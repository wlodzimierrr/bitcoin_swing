"""RBT-104-A1: add-on A1, the futures-basis haircut (spec ``A1_FUTURES_BASIS_HAIRCUT_V1``, policy V8 §9).

Every test is synthetic: hand-built basis rows and hourly bars, a throwaway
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
from btc_predictor.data.derivatives import FuturesBasis
from btc_predictor.features.positioning import futures_basis_health
from btc_predictor.research_backtest import dataset_build as build
from btc_predictor.research_backtest import replay_inputs_v2 as v2
from btc_predictor.research_backtest import trend_core as tc
from btc_predictor.research_backtest import trend_engine as te
from btc_predictor.research_backtest import trend_metrics as tm
from btc_predictor.research_backtest import trend_publish as tp
from btc_predictor.research_backtest import trend_runner as tr
from btc_predictor.research_backtest.replay_inputs import DATA_WINDOW
from btc_predictor.tests import test_research_backtest_trend_report as rr
from btc_predictor.tests import test_research_backtest_trend_runner as rt
from btc_predictor.tests.rbt102_trend_fixtures import START, D, daily_series, hourly_series, midnight, utc
from btc_predictor.tests.rbt001a_replay_fixtures import default_listing_evidence

REPOSITORY = Path(__file__).resolve().parents[2]
HOUR = timedelta(hours=1)
DECISION = utc(2020, 6, 1)  # a decision instant, 00:00 UTC
CODE = "c" * 40


def row(t, rate, *, instrument="BTCUSD_210326", available=None):
    return FuturesBasis(
        observation_time=t,
        exchange="binance",
        symbol="BTCUSD",
        instrument=instrument,
        expiry=utc(2021, 3, 26, 8),
        basis_rate=D(rate) / 4,
        annualized_basis_rate=D(rate),
        provider="binance_public_data",
        source="synthetic",
        available_at=available or t,
        ingested_at=available or t,
    )


def alternating(end, count, low, high):
    """``count`` hourly rows ending one hour before ``end``, alternating ``low`` and ``high`` (mean their midpoint)."""

    return [row(end - HOUR * (count - index), low if index % 2 == 0 else high) for index in range(count)]


def state(rows, instant=DECISION):
    return te.a1_state(rows, instant)


# --- A1's owner: the rule (spec §2, §5) ----------------------------------------------------------------------


def test_a1_halves_the_target_at_a_z_score_of_two_and_not_below():
    history = alternating(DECISION, 2160, "0.10", "0.12")  # mean 0.11, population sd 0.01 exactly
    at_two = state([*history, row(DECISION, "0.13")])
    assert (at_two.multiplier, at_two.zscore, at_two.reason) == (D("0.5"), D(2), None)
    assert (at_two.observation_time, at_two.history_count) == (DECISION, 2160)
    below = state([*history, row(DECISION, "0.1299")])
    assert below.multiplier == 1 and below.zscore == D("1.99") and below.reason is None


def test_a1_acts_on_the_basis_relative_to_its_history_whatever_its_sign():
    # review F1 (owner ruling 2026-12-04): a basis still negative but two standard deviations above its history
    # halves the target; a z-score below two never does
    history = alternating(DECISION, 2160, "-0.05", "-0.03")
    negative_high = state([*history, row(DECISION, "-0.01")])
    assert (negative_high.multiplier, negative_high.zscore) == (D("0.5"), D(3))
    negative_low = state([*history, row(DECISION, "-0.06")])
    assert (negative_low.multiplier, negative_low.zscore) == (D(1), D(-2))


def test_a1_needs_2160_hourly_averages_of_history():
    short = state([*alternating(DECISION, 2159, "0.10", "0.12"), row(DECISION, "0.5")])
    assert (short.multiplier, short.zscore, short.history_count, short.reason) == (D(1), None, 2159, te.A1_INSUFFICIENT_HISTORY)
    enough = state([*alternating(DECISION, 2160, "0.10", "0.12"), row(DECISION, "0.5")])
    assert enough.multiplier == D("0.5") and enough.history_count == 2160


def test_a1_staleness_bound_is_strict():
    # review F2: D - 24 hours < t_D <= D; a value exactly 24 hours old is stale
    def at_age(hours):
        latest = DECISION - HOUR * hours
        return state([*alternating(latest, 2160, "0.10", "0.12"), row(latest, "0.13")])

    fresh = at_age(23)
    assert (fresh.multiplier, fresh.reason, fresh.observation_time) == (D("0.5"), None, DECISION - HOUR * 23)
    for hours in (24, 25):
        # code review F2 (owner ruling 2026-12-05): a stale record keeps t_D, the history's count and the z that
        # §5 defines, while A1 drops out: z is 2 here, yet q stays 1
        stale = at_age(hours)
        assert (stale.multiplier, stale.zscore, stale.observation_time, stale.history_count, stale.reason) == (
            D(1), D(2), DECISION - HOUR * hours, 2160, te.A1_INPUT_STALE
        )
        assert stale.as_record() == {
            "multiplier": "1",
            "zscore": "2",
            "observation_time": (DECISION - HOUR * hours).isoformat(),
            "history_count": 2160,
            "reason": te.A1_INPUT_STALE,
        }
    assert at_age(0).multiplier == D("0.5")


def test_a1_stale_record_keeps_t_d_and_the_history_through_a_gap():
    # code review F2: a 96-hour gap, as in the frozen dataset's 2023 basis gap; each stale decision records the
    # latest available observation and its history, and z only when §5 defines it
    latest = utc(2023, 8, 28)
    rows = [*alternating(latest, 2160, "0.10", "0.12"), row(latest, "0.13")]
    for days in (1, 2, 3, 4):
        stale = state(rows, latest + te.DAY * days)
        assert (stale.multiplier, stale.zscore, stale.observation_time, stale.history_count, stale.reason) == (
            D(1), D(2), latest, 2160, te.A1_INPUT_STALE
        )
    short = [*alternating(latest, 2159, "0.10", "0.12"), row(latest, "0.13")]
    assert state(short, latest + te.DAY) == te.A1State(D(1), None, latest, 2159, te.A1_INPUT_STALE)
    constant = [*alternating(latest, 2160, "0.10", "0.10"), row(latest, "0.13")]
    assert state(constant, latest + te.DAY) == te.A1State(D(1), None, latest, 2160, te.A1_INPUT_STALE)
    # a later row not yet available at D is not t_D: the latest available one is
    late = row(latest + te.DAY, "9", available=latest + te.DAY * 3)
    assert state([*rows, late], latest + te.DAY * 2).observation_time == latest
    assert state([*rows, late], latest + te.DAY * 3).observation_time == latest + te.DAY


def test_a1_reuses_the_owners_outcome_only_where_every_row_up_to_t_d_is_read():
    # one evaluation over many decisions, as a plan makes: a history row published four days late is read only
    # from then on, so the decisions sharing t_D before and after it differ, each as the owner gives it
    latest = utc(2023, 8, 28)
    history = alternating(latest, 2160, "0.10", "0.12")
    late = row(latest - HOUR * 5, "0.40", available=latest + te.DAY * 4)
    rows = [*[item for item in history if item.observation_time != late.observation_time], late, row(latest, "0.13")]
    instants = [latest + te.DAY * days for days in range(1, 8)]
    found = te.a1_states(rows, instants)
    # in any order: an outcome kept from a later decision is never reused at an earlier one that reads less
    assert te.a1_states(rows, instants[::-1]) == found
    for instant in instants:
        with localcontext(tc.NUMERIC_CONTEXT):
            owner = futures_basis_health(rows, as_of=instant, zscore_window_days=180, min_zscore_observations=2160)
        assert (found[instant].zscore, found[instant].observation_time, found[instant].history_count) == (
            owner.annualized_basis_zscore, owner.observation_time, owner.history_observation_count
        )
        assert found[instant] == te.a1_state(rows, instant) and found[instant].reason == te.A1_INPUT_STALE
    before, after = found[instants[0]], found[instants[-1]]
    assert (before.history_count, after.history_count) == (2159, 2160) and before.zscore is None and after.zscore is not None


def test_a1_drops_out_when_its_input_is_missing_or_its_history_constant():
    rows = [*alternating(DECISION, 2160, "0.10", "0.12"), row(DECISION, "0.13")]
    assert state(rows, DECISION - te.DAY * 100) == te.A1State(D(1), None, None, None, te.A1_INPUT_MISSING)
    assert state([], DECISION) == te.A1State(D(1), None, None, None, te.A1_INPUT_MISSING)
    constant = state([*alternating(DECISION, 2160, "0.10", "0.10"), row(DECISION, "0.10")])
    assert (constant.multiplier, constant.zscore, constant.history_count, constant.reason) == (D(1), None, 2160, te.A1_ZERO_VARIANCE)


BIG = D("123456789012.123456789012345678")  # 30 significant digits: the core's 28-digit context rounds their sums
with localcontext(Context(prec=80)):  # exact, unlike the default 28-digit context
    BIG_LOW, BIG_HIGH, BIG_OFF, BIG_UP = BIG - 1, BIG + 1, BIG + D("1e-18"), BIG + D("2.19")


def constant(end, count, value):
    """``count`` hourly rows of one value, ending one hour before ``end``."""

    return [row(end - HOUR * (count - index), value) for index in range(count)]


def owners_zscore(rows, instant=DECISION):
    with localcontext(tc.NUMERIC_CONTEXT):
        return futures_basis_health(rows, as_of=instant, zscore_window_days=180, min_zscore_observations=2160).annualized_basis_zscore


def test_a1_drops_out_for_an_exactly_constant_history_whatever_the_owners_rounding():
    # code review F1 (owner ruling 2026-12-05): the owner's 28-digit arithmetic leaves these constant histories a
    # spread and gives a z; A1 checks the hourly averages exactly, so sd(H) = 0 and it drops out with q = 1
    zero = te.A1State(D(1), None, DECISION, 2160, te.A1_ZERO_VARIANCE)
    for history, latest in ((BIG, BIG_UP), (BIG, BIG), (D(1) / D(3), D("0.5"))):
        rows = [*constant(DECISION, 2160, history), row(DECISION, latest)]
        assert owners_zscore(rows) is not None
        assert state(rows) == zero
    # H stops before t_D: two contracts at t_D are its value, not its history
    two = [*constant(DECISION, 2160, BIG), row(DECISION, BIG_UP), row(DECISION, BIG_HIGH, instrument="BTCUSD_210625")]
    assert owners_zscore(two) is not None
    assert state(two) == zero
    # the averages are exact: two contracts averaging the value make an hour of that value
    mixed = []
    for index in range(2160):
        t = DECISION - HOUR * (2160 - index)
        mixed += [row(t, BIG_LOW), row(t, BIG_HIGH, instrument="BTCUSD_210625")] if index % 2 else [row(t, BIG)]
    assert owners_zscore([*mixed, row(DECISION, BIG_UP)]) is not None
    assert state([*mixed, row(DECISION, BIG_UP)]) == zero
    # one hour 1e-18 apart is a spread: z stays the owner's, though its rounding gives the constant history's z
    off = constant(DECISION, 2160, BIG)
    off[700] = row(off[700].observation_time, BIG_OFF)
    rows = [*off, row(DECISION, BIG_UP)]
    found = state(rows)
    assert found == te.A1State(D("0.5"), owners_zscore(rows), DECISION, 2160, None)
    assert found.zscore == owners_zscore([*constant(DECISION, 2160, BIG), row(DECISION, BIG_UP)])


def test_a1s_constant_history_check_reads_exactly_the_owners_history():
    # code review F1: the check reads H as the owner does: [t_D - 180 days, t_D), the rows available at D
    first = DECISION - te.DAY * 180  # H's first hour
    full = constant(DECISION, 4320, BIG)
    assert full[0].observation_time == first
    latest = row(DECISION, BIG_UP)
    assert owners_zscore([*full, latest]) is not None  # the owner's rounding, so the check decides each case
    assert state([*full, latest]) == te.A1State(D(1), None, DECISION, 4320, te.A1_ZERO_VARIANCE)
    # a different hour at H's first bound is in H, so there is a spread and z is the owner's
    inside = [row(first, BIG_HIGH), *full[1:], latest]
    assert state(inside) == te.A1State(D("0.5"), owners_zscore(inside), DECISION, 4320, None)
    # a different hour just before it is not in H
    outside = [row(first - HOUR, BIG_HIGH), *full, latest]
    assert owners_zscore(outside) is not None
    assert state(outside) == te.A1State(D(1), None, DECISION, 4320, te.A1_ZERO_VARIANCE)
    # a different hour in H published after D is not read at D; it is once published, a day later, when the
    # value at t_D is stale and its record keeps the owner's z (review F2)
    hours = constant(DECISION, 2161, BIG)
    hours[-5] = row(hours[-5].observation_time, BIG_HIGH, available=DECISION + te.DAY)
    late = [*hours, latest]
    assert owners_zscore(late) is not None  # at D the owner reads 2,160 hours of BIG and rounds
    assert state(late) == te.A1State(D(1), None, DECISION, 2160, te.A1_ZERO_VARIANCE)
    later = DECISION + te.DAY
    assert owners_zscore(late, later) is not None
    assert state(late, later) == te.A1State(D(1), owners_zscore(late, later), DECISION, 2161, te.A1_INPUT_STALE)
    # a stale value over a constant history records no z
    assert state([*full, latest], later) == te.A1State(D(1), None, DECISION, 4320, te.A1_INPUT_STALE)


def test_a1s_exact_check_covers_a_constant_history_the_basis_contract_admits():
    # code review F1: FUTURES_BASIS_CONTRACT_V1 admits it: rates at 18 places, annualized exactly by the
    # contract's formula, every row kept by the frozen builder; the owner rounds its sums and gives a z
    expiry, at = utc(2024, 6, 28, 8), utc(2024, 4, 1)

    def contract_row(t, annualized):
        with localcontext(Context(prec=80)):
            basis = (annualized * D((expiry - t) // HOUR) / D(365 * 24)).quantize(D("1e-18"))
        return FuturesBasis(
            observation_time=t,
            exchange="binance",
            symbol="BTCUSD",
            instrument="BTCUSD_240628",
            expiry=expiry,
            basis_rate=basis,
            annualized_basis_rate=v2.contract_annualized_basis_rate(basis, t, expiry),
            provider="synthetic",
            source="synthetic",
            available_at=t,
            ingested_at=t,
        )

    value = D("27037036818.037036793703555")
    history = [contract_row(at - HOUR * (2160 - index), value) for index in range(2160)]
    for last in (value, value + D("2.19")):
        kept = v2._replay_futures_basis([*history, contract_row(at, last)], default_listing_evidence(), window=DATA_WINDOW)[0]
        assert len(kept) == 2161 and len({item.annualized_basis_rate for item in kept if item.observation_time < at}) == 1
        assert owners_zscore(kept, at) is not None
        assert state(kept, at) == te.A1State(D(1), None, at, 2160, te.A1_ZERO_VARIANCE)


# --- A1's owner: point in time and the owner it reuses (spec §3-§5) --------------------------------------------


def test_a1_reads_only_rows_available_at_the_decision_and_nothing_later():
    history = alternating(DECISION, 2160, "0.10", "0.12")
    expected = state([*history, row(DECISION - HOUR, "0.13")])
    late = row(DECISION, "9", available=DECISION + HOUR)  # observed at D, published after it
    future = [row(DECISION + HOUR * index, "-9") for index in range(1, 30)]
    assert state([*history, row(DECISION - HOUR, "0.13"), late, *future]) == expected
    only_late = state([*alternating(DECISION - HOUR * 30, 2160, "0.10", "0.12"), late])
    assert only_late.reason == te.A1_INPUT_STALE  # the late row is not read; the rest is 30 hours old
    assert only_late.observation_time == DECISION - HOUR * 31  # t_D is the latest row available at D (review F2)


def test_a1_is_the_basis_owners_z_score_over_the_whole_series():
    # two contracts in some hours, one in others, and a missing day: A1 reads exactly what the owner reads
    rows = []
    start = utc(2020, 1, 1)
    for index in range(4700):  # past 180 days, so the history window's first bound is reached
        t = start + HOUR * index
        if t.date() == utc(2020, 3, 20).date():
            continue
        rows.append(row(t, Decimal(index % 37) / 100 - Decimal("0.1")))
        if index % 3 == 0:
            rows.append(row(t, Decimal(index % 11) / 50, instrument="BTCUSD_210625"))
    checked = stale = 0
    for day in (*range(92, 151, 2), *range(181, 196), 198, 199):  # the series ends on day 195, so 198 and 199 are stale
        instant = start + te.DAY * day
        found = state(rows, instant)
        with localcontext(tc.NUMERIC_CONTEXT):
            owner = futures_basis_health(rows, as_of=instant, zscore_window_days=180, min_zscore_observations=2160)
        # code review F2: fresh or stale, the record carries the owner's t_D, history count and z
        assert (found.zscore, found.observation_time, found.history_count) == (owner.annualized_basis_zscore, owner.observation_time, owner.history_observation_count)
        if found.reason == te.A1_INPUT_STALE:
            assert instant - owner.observation_time >= te.A1_STALENESS and found.multiplier == 1
            stale += 1
            continue
        assert found.multiplier == (D("0.5") if owner.annualized_basis_zscore >= 2 else D(1))
        if day >= 181:  # the window [t_D - 180 days, t_D) is full and starts at a row: 4,320 hours less the missing day
            assert found.history_count == 4320 - 24 and any(item.observation_time == found.observation_time - timedelta(days=180) for item in rows)
        checked += 1
    assert checked > 40 and stale >= 1


def test_a1_reads_futures_basis_rows_only():
    with pytest.raises(te.TrendEngineRefused, match="ADDON_REFUSED"):
        state([*hourly_series([100, 101])])
    with pytest.raises(te.TrendEngineRefused, match="ADDON_REFUSED"):
        state("rows")


def test_a1_runs_under_the_cores_numeric_context_whatever_the_callers():
    rows = [*alternating(DECISION, 2160, "0.10", "0.1234567"), row(DECISION, "0.1311")]
    expected = state(rows)
    with localcontext(Context(prec=5, rounding=ROUND_DOWN)):
        again = state(rows)
    assert again == expected and expected.as_record() == again.as_record()


def test_a1s_parameters_are_its_specs_and_its_spec_file_is_the_approved_one():
    assert te.a1_parameters() == {
        "spec_version": "A1_FUTURES_BASIS_HAIRCUT_V1",
        "history_days": 180,
        "minimum_history": 2160,
        "threshold": "2",
        "haircut": "0.5",
        "staleness_hours": 24,
        "rebalance_trigger": False,
    }
    data = (REPOSITORY / tr.A1_SPEC_PATH).read_bytes()
    assert hashlib.sha256(data).hexdigest() == tr.A1_SPEC_SHA256 == "d3e85840866ad66d246e0add0ac405e4a6049ab3727e21c184463a64406aadb6"


# --- the decision owner: the strategy and Q (Rulebook v2.0 §8, §14) --------------------------------------------


def test_a_strategy_without_an_add_on_records_as_before_and_its_q_is_one():
    assert tc.Strategy(tc.CORE).as_record() == {"kind": tc.CORE, "constant_target": None}
    assert tc.Strategy(tc.CORE, addons=(tc.A1,)).as_record() == {"kind": tc.CORE, "constant_target": None, "addons": ["A1"]}
    for bad in (dict(kind=tc.B2, addons=(tc.A1,)), dict(kind=tc.CORE, addons=("A9",)), dict(kind=tc.CORE, addons=(tc.A1, tc.A1)), dict(kind=tc.CORE, addons=["A1"])):
        with pytest.raises(tc.TrendCoreRefused, match="STRATEGY_REFUSED"):
            tc.Strategy(**bad)
    run = te.run_trend_backtest(rt.hourly_series(rt.closes(12)), strategy=tc.CORE_STRATEGY, cost_profile=cost_profile("base"), parameters=rt.SMALL, window=DATA_WINDOW)
    assert {record["multiplier"] for record in run.records} == {None, "1"} and all(te.A1_RECORD_FIELD not in record for record in run.records)
    closes = [100, 101, 103, 102, 105, 108, 110, 109, 112, 115]
    defined = tc.evaluate_signal(daily_series(closes), instant=midnight(START + te.DAY * len(closes)), previous=None, parameters=rt.SMALL)
    assert defined.defined and defined.share > 0
    plain = tc.order_decision(tc.CORE_STRATEGY, defined, quantity=D(0), cash=D(1000), nav_stop=False, filled=False)
    halved = tc.order_decision(tc.Strategy(tc.CORE, addons=(tc.A1,)), defined, quantity=D(0), cash=D(1000), nav_stop=False, filled=False, multiplier=D("0.5"))
    assert halved.target == plain.target * D("0.5") and halved.multiplier == D("0.5") and plain.multiplier == 1
    for strategy, multiplier in ((tc.CORE_STRATEGY, D("0.5")), (tc.Strategy(tc.CORE, addons=(tc.A1,)), D("1.5")), (tc.Strategy(tc.CORE, addons=(tc.A1,)), D(-1)), (tc.Strategy(tc.CORE, addons=(tc.A1,)), 0.5)):
        with pytest.raises(tc.TrendCoreRefused, match="STATE_REFUSED"):
            tc.order_decision(strategy, defined, quantity=D(0), cash=D(1000), nav_stop=False, filled=False, multiplier=multiplier)



# --- the engine: a run of a core carrying A1 (spec §4, §8, §9) -------------------------------------------------

A1_STRATEGY = tc.Strategy(tc.CORE, addons=(tc.A1,))


def states_all(multiplier, reason=None):
    found = te.A1State(D(multiplier), None if reason else D(3), None if reason else DECISION, None if reason else 2160, reason)
    return {instant: found for instant in tr.DECISION_INSTANTS}


def engine_run(strategy, states=None, days=60):
    return te.run_trend_backtest(
        rt.hourly_series(rt.closes(days)), strategy=strategy, cost_profile=cost_profile("base"), parameters=rt.SMALL, window=DATA_WINDOW, addon_states=states
    )


def test_a_run_carrying_a1_applies_its_multiplier_from_the_trading_start_and_records_its_state():
    core = engine_run(tc.CORE_STRATEGY)
    unhalved = engine_run(A1_STRATEGY, states_all(1, te.A1_INPUT_MISSING))
    # with q = 1 throughout, A1 changes nothing but its own record (spec §6: it drops out)
    assert unhalved.fills == core.fills and unhalved.day_ends == core.day_ends
    stripped = [{key: value for key, value in record.items() if key != te.A1_RECORD_FIELD} for record in unhalved.records]
    assert stripped == list(core.records)
    for record in unhalved.records:
        evaluated = record["outcome"] not in (tc.WARM_UP, tc.NO_DECISION_INCOMPLETE_DAY)
        assert (record[te.A1_RECORD_FIELD] is not None) == evaluated  # spec §4: evaluated at each decision from the start
        if evaluated:
            assert record[te.A1_RECORD_FIELD] == {"multiplier": "1", "zscore": None, "observation_time": None, "history_count": None, "reason": te.A1_INPUT_MISSING}
    halved = engine_run(A1_STRATEGY, states_all("0.5"))
    first = next(index for index, record in enumerate(core.records) if record["outcome"] == tc.ORDER)
    assert halved.records[first]["multiplier"] == "0.5"
    assert D(halved.records[first]["target"]) == D(core.records[first]["target"]) * D("0.5")
    assert halved.as_record()["strategy"] == {"kind": tc.CORE, "constant_target": None, "addons": ["A1"]}


def test_a1s_states_go_to_a_core_carrying_a1_and_cover_its_decisions():
    with pytest.raises(te.TrendEngineRefused, match="RUN_REFUSED"):
        engine_run(tc.CORE_STRATEGY, states_all(1, te.A1_INPUT_MISSING))
    with pytest.raises(te.TrendEngineRefused, match="RUN_REFUSED"):
        engine_run(A1_STRATEGY, None)
    gappy = states_all(1, te.A1_INPUT_MISSING)
    del gappy[utc(2020, 1, 20)]
    with pytest.raises(te.TrendEngineRefused, match="A1 has no state at the decision instant 2020-01-20"):
        engine_run(A1_STRATEGY, gappy)


# --- the runner: A1's configuration and plan (spec §10, policy V8 §9) ------------------------------------------


def test_the_cores_and_rbt103s_specs_are_unchanged():
    # the committed RBT-103 public index names every configuration's spec hash, made by the reviewed code
    index = json.loads((REPOSITORY / "backtest_evidence" / "research_backtest_v2" / "rbt103_dev_v1_index.json").read_bytes())
    committed = {entry["entry_id"]: entry["spec_sha256"] for entry in index["entries"]}
    assert committed == {run.entry_id: run.configuration.spec_sha256() for run in tr.development_plan()}


def test_a1s_plan_is_the_baseline_and_the_baseline_plus_a1_on_every_venue_and_rung():
    plan = tr.a1_plan()
    assert len(plan) == 18 and [run.entry_id for run in plan[:4]] == ["CORE.BITSTAMP.optimistic", "CORE_A1.BITSTAMP.optimistic", "CORE.BITSTAMP.base", "CORE_A1.BITSTAMP.base"]
    assert {run.configuration for run in plan} == {tr.CORE_CONFIGURATION, tr.A1_CONFIGURATION}
    a1 = tr.A1_CONFIGURATION
    assert (a1.purpose, a1.kind, a1.parameters, a1.addons) == (tr.ADDON_A1_PURPOSE, tc.CORE, tc.RULEBOOK_PARAMETERS, (tc.A1,))
    spec = a1.spec()
    assert {key: value for key, value in spec.items() if key != "addons"} == tr.CORE_CONFIGURATION.spec()
    assert spec["addons"] == [{"addon": "A1", "spec_file": "docs/strategy/swing_v2_0_addon_a1_futures_basis_haircut_v1.md", "spec_sha256": tr.A1_SPEC_SHA256, "parameters": te.a1_parameters()}]
    assert a1.spec_sha256() != tr.CORE_CONFIGURATION.spec_sha256()
    assert tr.uses_basis(plan) and not tr.uses_basis(tr.development_plan())
    assert tr.stored_plan_kind(tr._as_json([run.as_record() for run in plan]), "p") == tr.A1_PLAN
    assert tr.stored_plan_kind(tr._as_json([run.as_record() for run in tr.development_plan()]), "p") == tr.DEVELOPMENT_PLAN
    with pytest.raises(tr.TrendRunnerRefused, match="is not the current development plan or A1's plan"):
        tr.stored_plan_kind(tr._as_json([run.as_record() for run in plan[:-1]]), "p")
    for bad in (dict(purpose=tr.CORE_PURPOSE, addons=(tc.A1,)), dict(purpose=tr.ADDON_A1_PURPOSE, addons=()), dict(purpose=tr.ADDON_A1_PURPOSE, addons=("A2",))):
        with pytest.raises(tr.TrendRunnerRefused, match="PLAN_REFUSED"):
            tr.Configuration("X", kind=tc.CORE, **bad)


def test_a_plan_binding_a1s_spec_runs_only_with_the_approved_file(tmp_path):
    tr.check_addon_specs(tr.development_plan(), tmp_path)  # no add-on, no spec to check
    with pytest.raises(tr.TrendRunnerRefused, match="SPEC_REFUSED"):
        tr.check_addon_specs(tr.a1_plan(), tmp_path)
    copy = tmp_path / tr.A1_SPEC_PATH
    copy.parent.mkdir(parents=True)
    copy.write_bytes((REPOSITORY / tr.A1_SPEC_PATH).read_bytes() + b"\n")
    with pytest.raises(tr.TrendRunnerRefused, match="SPEC_REFUSED"):
        tr.check_addon_specs(tr.a1_plan(), tmp_path)
    copy.write_bytes((REPOSITORY / tr.A1_SPEC_PATH).read_bytes())
    tr.check_addon_specs(tr.a1_plan(), tmp_path)
    copy.unlink()
    copy.symlink_to(REPOSITORY / tr.A1_SPEC_PATH)
    with pytest.raises(tr.TrendRunnerRefused, match="SPEC_REFUSED"):
        tr.check_addon_specs(tr.a1_plan(), tmp_path)


# --- the runner: an A1 plan on synthetic data -------------------------------------------------------------------

SMALL_A1 = tr.Configuration("CORE_A1", tr.ADDON_A1_PURPOSE, tc.CORE, rt.SMALL, addons=(tc.A1,))
BASIS_START = utc(2020, 1, 1)


def basis_rows(days=125):
    """Hourly basis from 2020-01-01, alternating 0.10 and 0.12, with every tenth day's hours raised to 0.30."""

    found = []
    for index in range(days * 24):
        spike = (index // 24) % 10 == 9
        found.append(row(BASIS_START + HOUR * index, "0.30" if spike else ("0.10" if index % 2 == 0 else "0.12")))
    return tuple(found)


BASIS = basis_rows()


def small_a1_plan(venues=tr.VENUE_IDS, rungs=("base", "stress")):
    return tuple(tr.PlannedRun(configuration, venue, rung) for venue in venues for rung in rungs for configuration in (rt.SMALL_CORE, SMALL_A1))


def a1_data(days=125):
    return replace(rr.three_venues(days), futures_basis=BASIS, extended_manifest_sha256="e" * 64)


A1_DATA = a1_data()
A1_PLAN = small_a1_plan()


@pytest.fixture(scope="module")
def executed():
    return tr.execute_plan(A1_PLAN, A1_DATA, plan_id="a1_v1", ticket="RBT-104", code_commit=CODE)


def test_an_a1_plan_binds_the_basis_and_runs_each_core_carrying_a1_on_its_states(executed):
    planned_bytes, files, completed = executed
    planned = json.loads(planned_bytes)
    assert planned["manifest"]["dataset"]["extended_manifest_sha256"] == "e" * 64
    assert [entry["status"] for entry in completed["entries"]] == [tr.COMPLETED] * len(A1_PLAN)
    states = te.a1_states(BASIS, tr.DECISION_INSTANTS)
    multipliers = set()
    for planned_run in A1_PLAN:
        result = json.loads(files[planned_run.result_file])
        records = result["run"]["records"]
        if planned_run.configuration is SMALL_A1:
            assert result["run"]["strategy"]["addons"] == ["A1"]
            for record in records:
                if record[te.A1_RECORD_FIELD] is not None:
                    expected = states[datetime.fromisoformat(record["instant"])]
                    assert record[te.A1_RECORD_FIELD] == expected.as_record() and record["multiplier"] == expected.as_record()["multiplier"]
                    multipliers.add(record["multiplier"])
        else:
            assert all(te.A1_RECORD_FIELD not in record for record in records) and "addons" not in result["run"]["strategy"]
    assert multipliers == {"1", "0.5"}  # A1 both cut and left the target over the synthetic span


def test_a1s_states_are_evaluated_once_per_plan_and_never_for_a_plan_without_a1(monkeypatch):
    calls = []
    real = te.a1_states
    monkeypatch.setattr(te, "a1_states", lambda rows, instants: calls.append(len(rows)) or real(rows, instants))
    tr.execute_plan(small_a1_plan(("BITSTAMP",), ("base",)), A1_DATA, plan_id="a1_v1", ticket="RBT-104", code_commit=CODE)
    assert calls == [len(BASIS)]
    tr.execute_plan(rt.small_plan(), A1_DATA, plan_id="dev_v1", ticket="RBT-104", code_commit=CODE)
    assert calls == [len(BASIS)]


def test_an_a1_result_passes_the_ledgers_structural_checks_and_a_tampered_one_does_not(executed):
    planned_bytes, files, _ = executed
    planned = json.loads(planned_bytes)
    entries = {entry["entry_id"]: entry for entry in planned["entries"]}
    for identifier in ("CORE_A1.BITSTAMP.base", "CORE.BITSTAMP.base"):
        result = json.loads(files[tr.result_file(identifier)])
        assert tr._is_planned_result(result, entries[identifier], planned["manifest"], "a1_v1")
    a1 = json.loads(files[tr.result_file("CORE_A1.BITSTAMP.base")])
    entry = entries["CORE_A1.BITSTAMP.base"]
    no_addon = json.loads(json.dumps(a1))
    for place in (no_addon["run_manifest"]["strategy"], no_addon["run"]["strategy"]):
        del place["addons"]
    renamed = json.loads(json.dumps(a1))
    evaluated = next(record for record in renamed["run"]["records"] if record[te.A1_RECORD_FIELD] is not None)
    evaluated[te.A1_RECORD_FIELD]["z"] = evaluated[te.A1_RECORD_FIELD].pop("zscore")
    dropped = json.loads(json.dumps(a1))
    del dropped["run"]["records"][0][te.A1_RECORD_FIELD]
    other = json.loads(json.dumps(a1))
    for place in (other["run_manifest"]["strategy"], other["run"]["strategy"]):
        place["addons"] = ["A2"]
    targeted = json.loads(json.dumps(a1))  # a core carrying A1 never has a constant target
    for place in (targeted["run_manifest"]["strategy"], targeted["run"]["strategy"]):
        place["constant_target"] = "0.5"
    for tampered in (no_addon, renamed, dropped, other, targeted):
        assert not tr._is_planned_result(tampered, entry, planned["manifest"], "a1_v1")
    core_result = json.loads(files[tr.result_file("CORE.BITSTAMP.base")])
    for place in (core_result["run_manifest"]["strategy"], core_result["run"]["strategy"]):
        place["addons"] = ["A1"]
    assert not tr._is_planned_result(core_result, entries["CORE.BITSTAMP.base"], planned["manifest"], "a1_v1")


# --- the add-on report and the keep decision (policy V8 §9, spec §10) ------------------------------------------


@pytest.fixture(scope="module")
def a1_built(tmp_path_factory, executed):
    store = tmp_path_factory.mktemp("a1_built") / "store"
    planned_bytes, files, _ = executed
    directory = tr.plan_directory(store, "a1_v1")
    directory.mkdir(parents=True)
    (directory / tr.PLANNED_FILE).write_bytes(planned_bytes)
    for name, data in files.items():
        (directory / name).write_bytes(data)
    return store


@pytest.fixture
def a1_store(a1_built, tmp_path, monkeypatch):
    copy = tmp_path / "store"
    shutil.copytree(a1_built, copy)
    monkeypatch.setattr(tr, "a1_plan", lambda: A1_PLAN)
    return copy


def a1_report(store, **kwargs):
    report_bytes, index_bytes = tr.a1_report(store, "a1_v1", ticket="RBT-104", code_commit=CODE, **kwargs)
    return json.loads(report_bytes), json.loads(index_bytes), report_bytes


def test_the_comparison_span_starts_at_the_first_decision_with_a1_defined_and_fresh(executed):
    _, files, _ = executed
    result = json.loads(files[tr.result_file("CORE_A1.COINBASE.base")])
    start = tr.a1_comparison_start(result)
    # 2,160 hourly averages from 2020-01-01 00:00 first exist for the observation at 2020-03-31 00:00
    assert start == utc(2020, 3, 31)
    states = te.a1_states(BASIS, tr.DECISION_INSTANTS)
    assert states[utc(2020, 3, 30)].reason == te.A1_INSUFFICIENT_HISTORY and states[start].reason is None
    assert start >= datetime.fromisoformat(result["run"]["trading_start"])


def test_span_calmar_is_span_metrics_calmar_over_the_same_span(executed):
    _, files, _ = executed
    for identifier in ("CORE.BITSTAMP.base", "CORE_A1.BITFINEX.stress"):
        result = json.loads(files[tr.result_file(identifier)])
        stored = tr.stored_day_ends(result)
        first, last = datetime.fromisoformat(result["metrics"]["first_instant"]), datetime.fromisoformat(result["metrics"]["last_instant"])
        found = tm.span_calmar(stored, first, last)
        named = result["metrics"]["metrics"]
        assert (found["cagr"], found["maximum_drawdown"], found["calmar"]) == (named["cagr"], named["maximum_drawdown"], named["calmar"])
        later = first + te.DAY * 30
        run = te.run_trend_backtest(A1_DATA.bars[result["run"]["venue"]], strategy=tc.Strategy(tc.CORE, addons=tuple(result["run"]["strategy"].get("addons", []))), cost_profile=cost_profile(result["run"]["cost_profile"]["profile"]), parameters=rt.SMALL, window=DATA_WINDOW, addon_states=te.a1_states(BASIS, tr.DECISION_INSTANTS) if "addons" in result["run"]["strategy"] else None)
        fresh = tm.span_metrics(run, later, last)["metrics"]
        again = tm.span_calmar(stored, later, last)
        assert (again["cagr"], again["maximum_drawdown"], again["calmar"]) == (fresh["cagr"], fresh["maximum_drawdown"], fresh["calmar"])


def test_a1_is_kept_only_when_its_calmar_is_higher_on_all_three_venues_at_base(executed, monkeypatch):
    _, files, _ = executed
    results = {run.entry_id: json.loads(files[run.result_file]) for run in A1_PLAN}
    values: dict = {}

    def fake(stored, first, last):
        key = stored.day_ends[-1].nav  # each run's own day ends: which run it is
        return {"first_instant": first.isoformat(), "last_instant": last.isoformat(), "cagr": None, "maximum_drawdown": None, "calmar": values[key]}

    navs = {identifier: tr.stored_day_ends(result).day_ends[-1].nav for identifier, result in results.items()}
    assert len(set(navs.values())) == len(navs)  # every run's final NAV differs on this synthetic data
    monkeypatch.setattr(tm, "span_calmar", fake)

    def keep(a1_values, core_values):
        values.clear()
        for venue in tr.VENUE_IDS:
            for rung in ("base", "stress"):
                values[navs[f"CORE.{venue}.{rung}"]] = {"value": core_values[venue], "reason": None, "count": 1}
                values[navs[f"CORE_A1.{venue}.{rung}"]] = {"value": a1_values[venue], "reason": None if a1_values[venue] else "X", "count": 1}
        return tr.a1_keep(results)

    higher = keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": "2"}, {"BITSTAMP": "1", "COINBASE": "1", "BITFINEX": "1"})
    assert higher["decision"] == tr.KEPT and all(record["higher"] for record in higher["venues"])
    assert [record["first_instant"] for record in higher["venues"]] == ["2020-03-31T00:00:00+00:00"] * 3
    tie = keep({"BITSTAMP": "2", "COINBASE": "1", "BITFINEX": "2"}, {"BITSTAMP": "1", "COINBASE": "1", "BITFINEX": "1"})
    assert tie["decision"] == tr.NOT_KEPT and [record["reason"] for record in tie["venues"]] == [None, tr.NOT_HIGHER, None]
    undefined = keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": None}, {"BITSTAMP": "1", "COINBASE": "1", "BITFINEX": "1"})
    assert undefined["decision"] == tr.NOT_KEPT and undefined["venues"][2]["reason"] == tr.CALMAR_UNDEFINED
    keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": "2"}, {"BITSTAMP": "1", "COINBASE": "1", "BITFINEX": "1"})
    missing = tr.a1_keep({**results, "CORE_A1.BITFINEX.base": None})
    assert missing["decision"] == tr.NOT_KEPT and missing["venues"][2]["reason"] == tr.NO_RESULT
    never = json.loads(json.dumps(results["CORE_A1.BITSTAMP.base"]))
    for record in never["run"]["records"]:
        if record[te.A1_RECORD_FIELD] is not None:
            record[te.A1_RECORD_FIELD]["reason"] = te.A1_INPUT_STALE
    assert tr.a1_keep({**results, "CORE_A1.BITSTAMP.base": never})["venues"][0]["reason"] == tr.A1_NOT_DEFINED


def test_the_a1_report_carries_the_comparison_the_keep_decision_and_a_value_free_index(a1_store):
    report, index, report_bytes = a1_report(a1_store)
    assert report["report_version"] == tr.ADDON_REPORT_VERSION and report["addon"]["spec_sha256"] == tr.A1_SPEC_SHA256
    assert report["counts"] == {"runs": len(A1_PLAN), tr.COMPLETED: len(A1_PLAN)}
    assert report["ledger"]["trial_count"] == 2  # the core and the core plus A1
    assert [(record["config_id"], record["venue"]) for record in report["deflated_sharpe_ratio"]] == [
        (config, venue) for venue in tr.VENUE_IDS for config in ("CORE", "CORE_A1")
    ]
    assert len(report["comparisons"]) == 3 * len(tr.COST_PROFILES) and report["keep"]["decision"] in (tr.KEPT, tr.NOT_KEPT)
    assert report["keep"]["venues"] == [record for record in report["comparisons"] if record["rung"] == "base"]
    a1_runs = [run for run in report["runs"] if run["config_id"] == "CORE_A1"]
    assert all(run["a1"]["evaluated"] > 0 and set(run["a1"]["multipliers"]) == {"0.5", "1"} for run in a1_runs)
    assert all("a1" not in run for run in report["runs"] if run["config_id"] == "CORE")
    assert set(index) == {
        "index_version", "ticket", "plan_id", "code_commit", "plan_index", "planned_sha256", "addon", "addon_spec_sha256", "evidence_class",
        "canonical_reference", "policy", "strategy_version", "evidence_status", "prohibited_uses", "holdout", "counts", "files", "private_repository_commit",
    }
    assert index["files"] == {tr.A1_REPORT_FILE: {"sha256": hashlib.sha256(report_bytes).hexdigest(), "size": len(report_bytes)}}
    assert "calmar" not in json.dumps(index) and "KEPT" not in json.dumps(index)
    again, _, again_bytes = a1_report(a1_store, snapshot=report["ledger"]["entries"])
    assert again_bytes == report_bytes


def test_each_report_takes_only_its_own_kind_of_plan(a1_store, monkeypatch):
    monkeypatch.setattr(tr, "development_plan", lambda: rt.small_plan())
    with pytest.raises(tr.TrendRunnerRefused, match="is not the development plan"):
        tr.development_report(a1_store, "a1_v1", ticket="RBT-104", code_commit=CODE)
    development = tr.plan_directory(a1_store, "dev_v1")
    rr.write_plan(a1_store, "dev_v1", rt.small_plan(), A1_DATA)
    with pytest.raises(tr.TrendRunnerRefused, match="is not A1's plan"):
        tr.a1_report(a1_store, "dev_v1", ticket="RBT-104", code_commit=CODE)
    assert tr.plan_kind_at(development, "dev_v1") == tr.DEVELOPMENT_PLAN and tr.plan_kind_at(tr.plan_directory(a1_store, "a1_v1"), "a1_v1") == tr.A1_PLAN


# --- the command line: run, verify, report and verify-report of an A1 plan -------------------------------------


@pytest.fixture
def a1_world(tmp_path, monkeypatch):
    public, store = tmp_path / "public", tmp_path / "store"
    (public / tp.PUBLIC_DIRECTORY).mkdir(parents=True)
    (store / ".git").mkdir(parents=True)
    monkeypatch.setattr(build, "PUBLIC_REPOSITORY", public)
    monkeypatch.setattr(build, "code_commit", lambda repository: CODE)
    monkeypatch.setattr(tr, "load_frozen_venue_bars", lambda store_: A1_DATA)
    monkeypatch.setattr(tr, "a1_plan", lambda: A1_PLAN)
    monkeypatch.setattr(tr, "development_plan", lambda: rt.small_plan())
    return SimpleNamespace(public=public, store=store)


def a1_command(world, *args):
    lines: list[str] = []
    status = tr.main([*args, "--store", str(world.store), "--plan-id", "a1_v1", "--ticket", "RBT-104"], out=lines.append)
    return status, lines


def test_an_a1_plan_refuses_to_run_without_its_approved_spec_and_writes_nothing(a1_world):
    status, lines = a1_command(a1_world, "run", "--plan-kind", "A1")
    assert status == 2 and "SPEC_REFUSED" in lines[-1]
    assert not (a1_world.store / tr.PRIVATE_LAYOUT).exists() and list((a1_world.public / tp.PUBLIC_DIRECTORY).iterdir()) == []


def test_an_a1_plan_runs_verifies_and_reports_from_the_command_line(a1_world):
    spec = a1_world.public / tr.A1_SPEC_PATH
    spec.parent.mkdir(parents=True)
    spec.write_bytes((REPOSITORY / tr.A1_SPEC_PATH).read_bytes())
    status, lines = a1_command(a1_world, "run", "--plan-kind", "A1")
    assert status == 0, lines
    assert lines[0] == f"plan a1_v1: {len(A1_PLAN)} entries written to the ledger before any run"
    status, lines = a1_command(a1_world, "verify")
    assert (status, lines[-1]) == (0, f"plan a1_v1: reproduced byte for byte ({3 * len(A1_PLAN) + 3} files)")
    status, lines = a1_command(a1_world, "report")
    assert (status, lines[-1]) == (0, "plan a1_v1: a1_report.json (private) and a1_v1_report_index.json (public) written")
    reports = tr.report_directory(a1_world.store, "a1_v1")
    assert sorted(path.name for path in reports.iterdir()) == [tr.A1_REPORT_FILE]
    status, lines = a1_command(a1_world, "verify-report")
    assert (status, lines[-1]) == (0, "plan a1_v1: report reproduced byte for byte")
    status, lines = a1_command(a1_world, "report")
    assert status == 2 and "has a report; a report is never rewritten" in lines[-1]
    spec.write_bytes(spec.read_bytes() + b"\n")  # verify reruns only under the approved spec
    status, lines = a1_command(a1_world, "verify")
    assert status == 2 and "SPEC_REFUSED" in lines[-1]
