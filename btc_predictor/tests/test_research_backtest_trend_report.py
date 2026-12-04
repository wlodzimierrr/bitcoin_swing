"""RBT-103: the ``swing_v2.0`` development report (policy V8 §8), its DSR (§7) and the core's go/no-go (§10).

Every test is synthetic: hand-built hourly bars on the three venues, a
throwaway store and a throwaway public tree. No real-data value is read or
computed, no database or network is touched, and the holdout stays NOT
COLLECTED.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest

from btc_predictor.backtest.costs import cost_profile
from btc_predictor.data import BITFINEX_BTC_USD_SYMBOL, BITFINEX_EXCHANGE, BITFINEX_PROVIDER_ID
from btc_predictor.research_backtest import dataset_build as build
from btc_predictor.research_backtest import trend_core as tc
from btc_predictor.research_backtest import trend_engine as te
from btc_predictor.research_backtest import trend_metrics as tm
from btc_predictor.research_backtest import trend_publish as tp
from btc_predictor.research_backtest import trend_runner as tr
from btc_predictor.research_backtest.replay_inputs import DATA_WINDOW
from btc_predictor.tests import test_research_backtest_trend_runner as rt
from btc_predictor.tests.rbt102_trend_fixtures import BITSTAMP, COINBASE, D, hourly_bar, hourly_series, utc

REPOSITORY = Path(__file__).resolve().parents[2]
CODE = "c" * 40
BITFINEX = (BITFINEX_EXCHANGE, BITFINEX_BTC_USD_SYMBOL, BITFINEX_PROVIDER_ID)
VENUE_FIXTURES = {"BITSTAMP": BITSTAMP, "COINBASE": COINBASE, "BITFINEX": BITFINEX}
SHAPES = {"BITSTAMP": (0, 0.2), "COINBASE": (3, 0.25), "BITFINEX": (7, 0.15)}  # each venue priced differently
GAP_DAY = 50  # BITFINEX misses this day's every hour: an incomplete day
PLAN = rt.small_plan(tr.VENUE_IDS, ("base", "stress"))
PLAN_ID = "plan_v1"


def prices(days, phase, drift):
    return [D(round(100 * (1 + 0.3 * math.sin((index + phase) / 9)) + index * drift, 2)) for index in range(days)]


def three_venues(days=120, extra=()):
    bars = {}
    for venue in tr.VENUE_IDS:
        series = hourly_series(prices(days, *SHAPES[venue]), venue=VENUE_FIXTURES[venue])
        if venue == "BITFINEX":
            gap = utc(2020, 1, 1) + tc.DAY * GAP_DAY
            series = [bar for bar in series if not gap <= bar.timestamp < gap + tc.DAY]
        bars[venue] = tuple(series) + tuple(bar for bar in extra if bar.exchange == VENUE_FIXTURES[venue][0])
    return tr.FrozenVenueBars(bars, {venue: str(index) * 64 for index, venue in enumerate(tr.VENUE_IDS)}, "p" * 40, "i" * 64)


DATA = three_venues()


def write_plan(store, plan_id, plan, data, *, finished=True):
    planned_bytes, files, _ = tr.execute_plan(plan, data, plan_id=plan_id, ticket="RBT-103", code_commit=CODE)
    directory = tr.plan_directory(store, plan_id)
    directory.mkdir(parents=True)
    (directory / tr.PLANNED_FILE).write_bytes(planned_bytes)
    for name, data_ in files.items():
        if finished or name != tr.COMPLETED_FILE:
            (directory / name).write_bytes(data_)
    return directory


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    store = tmp_path_factory.mktemp("built") / "store"
    write_plan(store, PLAN_ID, PLAN, DATA)
    return store


@pytest.fixture
def store(built, tmp_path, monkeypatch):
    copy = tmp_path / "store"
    shutil.copytree(built, copy)
    monkeypatch.setattr(tr, "development_plan", lambda: PLAN)
    return copy


def report(store, plan_id=PLAN_ID):
    report_bytes, index_bytes = tr.development_report(store, plan_id, ticket="RBT-103", code_commit=CODE)
    return json.loads(report_bytes), json.loads(index_bytes)


_FRESH: dict = {}


def fresh_run(configuration, venue, rung="base", data=DATA, kind=None):
    """The configuration's run computed afresh by the engine, never read back from a result (computed once)."""

    key = (configuration.spec_sha256(), kind, venue, rung, id(data))
    if key not in _FRESH:
        _FRESH[key] = te.run_trend_backtest(
            data.bars[venue], strategy=tc.Strategy(kind or configuration.kind), cost_profile=cost_profile(rung), parameters=configuration.parameters, window=DATA_WINDOW
        )
    return _FRESH[key]


def span_returns(run):
    return tm.daily_returns(tm.span_points(run, run.trading_start, run.last_instant))


# --- the half-years and the period records ---------------------------------------------------------------------


def test_half_years_cut_the_span_as_the_calendar_years_are_cut():
    spans = tm._half_year_spans(utc(2020, 6, 10), utc(2022, 1, 1))
    assert spans == [
        ("2020-H1", utc(2020, 6, 10), utc(2020, 7, 1)),
        ("2020-H2", utc(2020, 7, 1), utc(2021, 1, 1)),
        ("2021-H1", utc(2021, 1, 1), utc(2021, 7, 1)),
        ("2021-H2", utc(2021, 7, 1), utc(2022, 1, 1)),
    ]
    assert tm._half_year_spans(utc(2020, 7, 1), utc(2020, 9, 2)) == [("2020-H2", utc(2020, 7, 1), utc(2020, 9, 2))]
    assert tm._half_year_spans(utc(2020, 3, 1), utc(2020, 7, 1)) == [("2020-H1", utc(2020, 3, 1), utc(2020, 7, 1))]
    assert tm._half_year_spans(utc(2020, 3, 1), utc(2020, 3, 1)) == []
    # every day of a span lies in exactly one half-year, and each calendar year is exactly its two halves
    first, last = utc(2020, 2, 3), utc(2026, 1, 1)
    halves = tm._half_year_spans(first, last)
    assert [start for _, start, _ in halves][1:] == [end for _, _, end in halves][:-1]
    assert (halves[0][1], halves[-1][2]) == (first, last)
    years = {year: (start, end) for year, start, end in tm._year_spans(first, last)}
    for year, (start, end) in years.items():
        own = [(s, e) for label, s, e in halves if label.startswith(f"{year}-")]
        assert (own[0][0], own[-1][1]) == (start, end)


def test_a_period_record_is_the_per_year_record_and_a_half_year_is_computed_by_hand():
    run = fresh_run(rt.SMALL_CORE, "BITSTAMP")
    measured = tm.span_metrics(run, run.trading_start, run.last_instant)
    assert measured["per_year"] == [
        {"year": year, **tm.period_record(run, start, end)} for year, start, end in tm._year_spans(run.trading_start, run.last_instant)
    ]
    halves = tm.half_year_records(run, run.trading_start, run.last_instant)  # every run ends at the window's end
    assert [half["half_year"] for half in halves] == [f"{year}-H{half}" for year in range(2020, 2026) for half in (1, 2)]
    assert (halves[0]["first_instant"], halves[0]["last_instant"]) == (run.trading_start.isoformat(), "2020-07-01T00:00:00+00:00")
    assert halves[-1]["last_instant"] == "2026-01-01T00:00:00+00:00"
    points = [point for point in run.day_ends if run.trading_start <= point.instant <= utc(2020, 7, 1)]
    navs = [point.nav for point in points]
    peak, drawdown = navs[0], D(0)
    for nav in navs:
        peak = max(peak, nav)
        drawdown = max(drawdown, 1 - nav / peak)
    exposures = [point.exposure for point in points[1:]]
    assert halves[0]["return"] == {"value": tm._number(navs[-1] / navs[0] - 1), "reason": None, "count": len(points) - 1}
    assert halves[0]["maximum_drawdown"]["value"] == tm._number(drawdown)
    assert halves[0]["mean_exposure"] == {"value": tm._number(sum(exposures, D(0)) / len(exposures)), "reason": None, "count": len(exposures)}
    counts = [half["return"]["count"] for half in halves]
    assert sum(counts) == (run.last_instant - run.trading_start) // tc.DAY  # every day of the span in exactly one half


# --- the stored day ends ---------------------------------------------------------------------------------------


def test_a_results_day_ends_are_rebuilt_exactly_and_give_the_engines_span_results(store):
    directory = tr.plan_directory(store, PLAN_ID)
    result = json.loads((directory / "CORE.BITFINEX.base.result.json").read_bytes())
    run = fresh_run(rt.SMALL_CORE, "BITFINEX")
    stored = tr.stored_day_ends(result)
    assert stored.day_ends == run.day_ends and stored.first_instant == run.first_instant
    first, last = run.trading_start, run.last_instant
    assert tm.daily_returns(tm.span_points(stored, first, last)) == span_returns(run)
    assert tm.mean_exposure(stored, first, last) == tm.mean_exposure(run, first, last)
    assert tm.half_year_records(stored, first, last) == tm.half_year_records(run, first, last)
    with pytest.raises(te.TrendEngineRefused, match="is not a decision instant of this run"):
        tm.span_points(stored, first + tc.DAY / 2, last)
    for field, text in (("nav", "1000.0"), ("cash", "+5"), ("exposure", "0.50"), ("day", "2020-1-02")):
        changed = json.loads(json.dumps(result))
        changed["run"]["day_ends"][3][field] = text
        with pytest.raises((tr.TrendRunnerRefused, ValueError)):
            tr.stored_day_ends(changed)
    changed = json.loads(json.dumps(result))
    changed["run"]["day_ends"][3]["nav"] = str(D(changed["run"]["day_ends"][3]["nav"]) + 1)  # canonical, but another day end
    assert tr.stored_day_ends(changed).day_ends != run.day_ends


# --- the cross-venue dispersion ----------------------------------------------------------------------------------


def test_the_cross_venue_range_needs_every_venues_value():
    def record(value):
        return {"value": value, "reason": None, "count": 3}

    assert tm.cross_venue_range([record("1.5"), record("-2"), record("3")]) == {"minimum": "-2", "maximum": "3", "range": "5", "venues": 3, "reason": None}
    assert tm.cross_venue_range([record("0.1"), record("0.1"), record("0.1")])["range"] == "0"
    undefined = {"minimum": None, "maximum": None, "range": None, "reason": tm.NOT_DEFINED_ON_EVERY_VENUE}
    assert tm.cross_venue_range([record("1"), None, record("2")]) == {**undefined, "venues": 2}
    assert tm.cross_venue_range([record("1"), {"value": None, "reason": "ZERO", "count": 0}, record("2")]) == {**undefined, "venues": 2}
    assert tm.cross_venue_range([None, None, None]) == {**undefined, "venues": 0}
    assert tm.cross_venue_range([]) == {**undefined, "venues": 0}


def test_holding_time_is_summarised_by_its_shortest_median_mean_and_longest_duration():
    # review F2: a distribution enters the dispersion through these four, each beside the count of closed episodes
    def summary(minimum, median, mean, maximum, count):
        return {name: {"value": value, "reason": None, "count": count} for name, value in zip(tm.HOLDING_TIME_STATISTICS, (minimum, median, mean, maximum))}

    assert tm.HOLDING_TIME_STATISTICS == ("minimum", "median", "mean", "maximum")
    assert tm.holding_time_summary([120, 24, 72]) == summary("24", "72", "72", "120", 3)
    assert tm.holding_time_summary([96, 24, 48, 72]) == summary("24", "60", "60", "96", 4)  # even: the mean of the two middle
    thirds = tm.holding_time_summary([24, 24, 49])  # a mean that does not terminate
    assert {**thirds, "mean": None} == {**summary("24", "24", None, "49", 3), "mean": None}
    assert thirds["mean"]["count"] == 3 and abs(Fraction(thirds["mean"]["value"]) - Fraction(97, 3)) < Fraction(1, 10**20)
    assert tm.holding_time_summary([5]) == summary("5", "5", "5", "5", 1)
    none = {"value": None, "reason": tm.NO_CLOSED_EPISODES, "count": 0}
    assert tm.holding_time_summary([]) == dict.fromkeys(tm.HOLDING_TIME_STATISTICS, none)
    for wrong in ([24, 1.5], [24, True], [24, "48"]):
        with pytest.raises(te.TrendEngineRefused, match="whole number of hours"):
            tm.holding_time_summary(wrong)


RULEBOOK_18_METRICS = {  # Rulebook v2.0 §18's table, written out here rather than taken from the code (review F2)
    "cagr", "sharpe", "sortino", "maximum_drawdown", "calmar", "longest_drawdown_days", "expected_shortfall_5",
    "time_in_market", "turnover", "number_of_trades", "expectancy", "return_per_trade", "win_rate", "profit_factor",
    "average_winner", "average_loser", "longest_losing_streak", "average_r", "holding_time", "concentration", "per_year",
}  # fmt: skip


def hand_holding_summary(hours):
    """Each venue's holding-time summary computed by hand: min, median, mean and max of the durations (review F2)."""

    if not hours:
        return None
    ordered, count = sorted(hours), len(hours)
    middle = count // 2
    median = Fraction(ordered[middle]) if count % 2 else Fraction(ordered[middle - 1] + ordered[middle], 2)
    return {"minimum": Fraction(ordered[0]), "median": median, "mean": Fraction(sum(ordered), count), "maximum": Fraction(ordered[-1]), "count": count}


def test_the_reports_dispersion_is_each_metrics_range_over_the_three_venues(store):
    found, _ = report(store)
    assert [(item["config_id"], item["rung"]) for item in found["dispersion"]] == [
        *((name, rung) for rung in ("base", "stress") for name in ("CORE", "B1", "B2", "B3")), ("SENS_SIGMA_0.40", "base")
    ]  # in the plan's order
    runs = {run["entry_id"]: run for run in found["runs"]}
    for item in found["dispersion"]:
        measured = [runs[f"{item['config_id']}.{venue}.{item['rung']}"]["metrics"] for venue in tr.VENUE_IDS]
        assert item["venues"] == list(tr.VENUE_IDS)
        assert set(item["metrics"]) == tr.METRIC_NAMES | {tr.TRADES_METRIC}
        for name in tr.METRIC_NAMES:
            values = [m["metrics"][name]["value"] for m in measured]
            if None in values:
                assert item["metrics"][name]["reason"] == tm.NOT_DEFINED_ON_EVERY_VENUE
            else:
                low, high = min(map(D, values)), max(map(D, values))
                assert item["metrics"][name]["range"] == tm._number(high - low)
        assert item["metrics"][tr.TRADES_METRIC]["maximum"] == str(max(m["trades"]["closed"] for m in measured))
        assert [year["year"] for year in item["per_year"]] == list(range(2020, 2026))
        for year in item["per_year"]:
            own = [next(y for y in m["per_year"] if y["year"] == year["year"]) for m in measured]
            for name in tr.YEAR_METRICS:
                values = [D(y[name]["value"]) for y in own]
                assert year[name] == {"minimum": tm._number(min(values)), "maximum": tm._number(max(values)), "range": tm._number(max(values) - min(values)), "venues": 3, "reason": None}
        covered = set(item["metrics"]) | {key for key in ("holding_time", "per_year") if key in item}
        assert RULEBOOK_18_METRICS <= covered  # every §18 metric has its dispersion
        # holding time (review F2): each venue's summary beside its count, and each statistic's range across venues
        hand = [hand_holding_summary(m["holding_hours"]) for m in measured]
        assert [entry["venue"] for entry in item["holding_time"]["per_venue"]] == list(tr.VENUE_IDS)
        assert set(item["holding_time"]["ranges"]) == {"minimum", "median", "mean", "maximum"}
        for entry, own, m in zip(item["holding_time"]["per_venue"], hand, measured, strict=True):
            assert len(m["holding_hours"]) == m["trades"]["closed"]
            for name in ("minimum", "median", "mean", "maximum"):
                record = entry["summary"][name]
                if own is None:
                    assert record == {"value": None, "reason": tm.NO_CLOSED_EPISODES, "count": 0}
                else:
                    assert record["count"] == own["count"] and record["reason"] is None
                    assert abs(Fraction(record["value"]) - own[name]) < Fraction(1, 10**20)
        for name in ("minimum", "median", "mean", "maximum"):
            span = item["holding_time"]["ranges"][name]
            if None in hand:
                assert span == {"minimum": None, "maximum": None, "range": None, "venues": 3 - hand.count(None), "reason": tm.NOT_DEFINED_ON_EVERY_VENUE}
            else:
                low, high = min(own[name] for own in hand), max(own[name] for own in hand)
                assert span["venues"] == 3 and span["reason"] is None
                assert abs(Fraction(span["range"]) - (high - low)) < Fraction(1, 10**20)
                assert abs(Fraction(span["minimum"]) - low) < Fraction(1, 10**20)
    core = next(item for item in found["dispersion"] if (item["config_id"], item["rung"]) == ("CORE", "base"))
    assert D(core["metrics"]["cagr"]["range"]) > 0  # the venues are priced differently
    assert D(core["holding_time"]["ranges"]["mean"]["range"]) > 0  # and hold their episodes for different times
    b1 = next(item for item in found["dispersion"] if (item["config_id"], item["rung"]) == ("B1", "base"))
    assert b1["holding_time"]["ranges"]["median"]["reason"] == tm.NOT_DEFINED_ON_EVERY_VENUE  # B1 never closes


# --- the go/no-go (V8 §10) --------------------------------------------------------------------------------------


def calmar_result(value, first="2020-02-01T00:00:00+00:00", last="2026-01-01T00:00:00+00:00", reason=None):
    return {"metrics": {"first_instant": first, "last_instant": last, "metrics": {"calmar": {"value": value, "reason": reason, "count": 9}}}}


def go_world(core_values, b2_values):
    results = {}
    for venue, ours, theirs in zip(tr.VENUE_IDS, core_values, b2_values):
        results[f"CORE.{venue}.base"] = ours if isinstance(ours, dict | type(None)) else calmar_result(ours)
        results[f"B2.{venue}.base"] = theirs if isinstance(theirs, dict | type(None)) else calmar_result(theirs)
    return results


def test_the_core_is_a_go_only_with_a_higher_calmar_than_b2_on_all_three_venues():
    verdict = tr.go_no_go(go_world(("0.9", "0.5", "2"), ("0.8", "0.49", "-1")))
    assert verdict["verdict"] == tr.GO and verdict["rung"] == "base"
    assert [(venue["venue"], venue["higher"], venue["reason"]) for venue in verdict["venues"]] == [(venue, True, None) for venue in tr.VENUE_IDS]
    assert verdict["venues"][0]["core_calmar"] == {"value": "0.9", "reason": None, "count": 9}
    assert verdict["gate"] == tr.GATE_NOT_VALIDATION and "section 10" in verdict["criterion"]
    tie = tr.go_no_go(go_world(("0.9", "0.5", "2"), ("0.8", "0.5", "-1")))
    assert tie["verdict"] == tr.NO_GO and tie["venues"][1]["reason"] == tr.NOT_HIGHER and not tie["venues"][1]["higher"]
    lower = tr.go_no_go(go_world(("0.9", "0.5", "-2"), ("0.8", "0.4", "-1")))
    assert lower["verdict"] == tr.NO_GO and [venue["higher"] for venue in lower["venues"]] == [True, True, False]
    undefined = calmar_result(None, reason=tm.ZERO_DRAWDOWN)
    for core_values, b2_values in (((undefined, "1", "1"), ("0", "0", "0")), (("1", "1", "1"), ("0", undefined, "0"))):
        found = tr.go_no_go(go_world(core_values, b2_values))
        assert found["verdict"] == tr.NO_GO and tr.CALMAR_UNDEFINED in [venue["reason"] for venue in found["venues"]]
    for core_values, b2_values in (((None, "1", "1"), ("0", "0", "0")), (("1", "1", "1"), ("0", "0", None)), (({"metrics": None}, "1", "1"), ("0", "0", "0"))):
        found = tr.go_no_go(go_world(core_values, b2_values))
        assert found["verdict"] == tr.NO_GO and tr.NO_RESULT in [venue["reason"] for venue in found["venues"]]
    assert tr.go_no_go({})["verdict"] == tr.NO_GO
    other_span = calmar_result("0.1", first="2020-03-01T00:00:00+00:00")
    with pytest.raises(tr.TrendRunnerRefused, match="B2 on COINBASE at base is not measured over the core's span"):
        tr.go_no_go(go_world(("0.9", "0.5", "2"), ("0.8", other_span, "-1")))


def test_the_reports_go_no_go_compares_the_engines_own_calmars(store):
    found, _ = report(store)
    expected = []
    for venue in tr.VENUE_IDS:
        core_run = fresh_run(rt.SMALL_CORE, venue)
        b2_run = fresh_run(rt.SMALL_CORE, venue, kind=tc.B2)
        ours = tm.span_metrics(core_run, core_run.trading_start, core_run.last_instant)["metrics"]["calmar"]
        theirs = tm.span_metrics(b2_run, core_run.trading_start, core_run.last_instant)["metrics"]["calmar"]
        assert b2_run.trading_start == core_run.trading_start
        expected.append((ours, theirs, D(ours["value"]) > D(theirs["value"])))
    assert [(venue["core_calmar"], venue["b2_calmar"], venue["higher"]) for venue in found["go_no_go"]["venues"]] == expected
    assert found["go_no_go"]["verdict"] == (tr.GO if all(higher for _, _, higher in expected) else tr.NO_GO)


# --- the DSR (V8 §7) -----------------------------------------------------------------------------------------------


def trial_sharpe(configuration, venue, data=DATA):
    return tm.sharpe(span_returns(fresh_run(configuration, venue, data=data)), annualized=False).value


def test_each_trials_dsr_is_deflated_by_every_trial_of_the_ledger_on_its_venue(store):
    found, _ = report(store)
    trials = sorted((rt.SMALL_CORE, rt.SMALL_SENSITIVITY), key=lambda configuration: configuration.spec_sha256())
    assert found["ledger"] == {"plans": [PLAN_ID], "entries": tr.ledger_snapshot(tr.read_ledger(store)), "trial_count": 2}
    assert len(found["ledger"]["entries"]) == len(PLAN)
    assert [(record["config_id"], record["venue"]) for record in found["deflated_sharpe_ratio"]] == [
        (name, venue) for venue in tr.VENUE_IDS for name in ("CORE", "SENS_SIGMA_0.40")
    ]
    for record in found["deflated_sharpe_ratio"]:
        configuration = rt.SMALL_CORE if record["config_id"] == "CORE" else rt.SMALL_SENSITIVITY
        expected = tm.deflated_sharpe_ratio(
            span_returns(fresh_run(configuration, record["venue"])), [trial_sharpe(trial, record["venue"]) for trial in trials]
        )
        assert record["dsr"] == expected and record["reason"] is None and record["status"] == tr.COMPLETED
        assert expected["trials"] == 2 and expected["value"] is not None


def test_a_later_plans_trials_count_and_a_trial_has_one_result_per_venue(store):
    added = tr.Configuration("SENS_SIGMA_0.60", tr.SENSITIVITY_PURPOSE, tc.CORE, tc.TrendCoreParameters(ladder=(2, 4), sigma_star=D("0.60"), volatility_window=2), label=tr.SENSITIVITY_LABEL)
    write_plan(store, "plan_v2", (tr.PlannedRun(added, "BITSTAMP", "base"),), DATA)
    found, index = report(store)
    assert found["ledger"] == {"plans": [PLAN_ID, "plan_v2"], "entries": tr.ledger_snapshot(tr.read_ledger(store)), "trial_count": 3}
    assert len(found["ledger"]["entries"]) == len(PLAN) + 1
    assert index["counts"]["trial_count"] == 3 and index["counts"]["ledger_plans"] == 2
    for record in found["deflated_sharpe_ratio"]:
        assert (record["dsr"]["trials"], record["dsr"]["trials_excluded"]) == ((3, 0) if record["venue"] == "BITSTAMP" else (2, 1))
    trials = sorted((rt.SMALL_CORE, rt.SMALL_SENSITIVITY, added), key=lambda configuration: configuration.spec_sha256())
    core = next(record for record in found["deflated_sharpe_ratio"] if (record["config_id"], record["venue"]) == ("CORE", "BITSTAMP"))
    assert core["dsr"] == tm.deflated_sharpe_ratio(span_returns(fresh_run(rt.SMALL_CORE, "BITSTAMP")), [trial_sharpe(t, "BITSTAMP") for t in trials])
    write_plan(store, "plan_v3", (tr.PlannedRun(rt.SMALL_SENSITIVITY, "BITSTAMP", "base"),), DATA)  # the same result again
    assert report(store)[0]["ledger"]["trial_count"] == 3
    write_plan(store, "plan_v4", (tr.PlannedRun(rt.SMALL_SENSITIVITY, "BITSTAMP", "base"),), three_venues(days=130))
    with pytest.raises(tr.TrendRunnerRefused, match="two results of SENS_SIGMA_0.40 on BITSTAMP at base that disagree"):
        report(store)


def test_benchmarks_are_not_trials_and_their_results_are_never_read_as_trial_sharpes(store):
    write_plan(store, "plan_v4", PLAN[:2], three_venues(days=130))  # its core and B1 differ from plan_v1's
    ledger = tr.read_ledger(store)
    benchmarks = [entry for entry in ledger if entry["purpose"] == tr.BENCHMARK_PURPOSE]
    trials = [entry for entry in ledger if entry["plan_id"] == PLAN_ID and entry["purpose"] != tr.BENCHMARK_PURPOSE]
    found, sharpes = tr._trial_sharpes(store, trials + benchmarks)  # two disagreeing B1 results on BITSTAMP at base
    assert found == sorted({entry["spec_sha256"] for entry in trials})
    assert set(sharpes) == {(entry["spec_sha256"], entry["venue"]) for entry in trials if entry["rung"] == "base"}
    with pytest.raises(tr.TrendRunnerRefused, match="two results of CORE on BITSTAMP at base that disagree"):
        tr._trial_sharpes(store, ledger)


SIGMA_060 = tr.Configuration(
    "SENS_SIGMA_0.60", tr.SENSITIVITY_PURPOSE, tc.CORE, tc.TrendCoreParameters(ladder=(2, 4), sigma_star=D("0.60"), volatility_window=2), label=tr.SENSITIVITY_LABEL
)


def report_with(store, snapshot, plan_id=PLAN_ID):
    return tr.development_report(store, plan_id, ticket="RBT-103", code_commit=CODE, snapshot=snapshot)


def test_a_report_carries_the_ledger_entries_it_read_and_is_made_again_from_them(store):
    # review F1: the report is bound to the ledger entries it read, never to the ledger as it later grows
    snapshot = tr.ledger_snapshot(tr.read_ledger(store))
    assert [set(record) for record in snapshot] == [set(tr.SNAPSHOT_FIELDS)] * len(PLAN)
    assert [record["ledger_id"] for record in snapshot] == [f"{PLAN_ID}/{run.entry_id}" for run in PLAN]
    assert all(record["status"] == tr.COMPLETED and re.fullmatch(r"[0-9a-f]{64}", record["result_sha256"]) for record in snapshot)
    made = tr.development_report(store, PLAN_ID, ticket="RBT-103", code_commit=CODE)
    assert json.loads(made[0])["ledger"]["entries"] == snapshot
    assert report_with(store, json.loads(made[0])["ledger"]["entries"]) == made
    write_plan(store, "plan_v2", (tr.PlannedRun(SIGMA_060, "BITSTAMP", "base"),), DATA)  # a later trial
    assert report_with(store, snapshot) == made  # the later plan is ignored
    later = json.loads(tr.development_report(store, PLAN_ID, ticket="RBT-103", code_commit=CODE)[0])
    assert later["ledger"]["trial_count"] == 3 and later["ledger"]["plans"] == [PLAN_ID, "plan_v2"]  # a later report reads it
    with pytest.raises(tr.TrendRunnerRefused, match=f"does not hold plan {PLAN_ID}"):
        report_with(store, tr.ledger_snapshot(tr.read_ledger(store))[len(PLAN) :])


def test_no_report_is_made_while_any_plan_in_the_ledger_is_unfinished(store):
    # review N1 (owner ruling): a report reads finished plans only, so every entry it reads has ended
    later = (tr.PlannedRun(SIGMA_060, "BITSTAMP", "base"), tr.PlannedRun(SIGMA_060, "COINBASE", "base"))
    directory = write_plan(store, "plan_v2", later, DATA, finished=False)  # every run ended; no closing summary yet
    with pytest.raises(tr.TrendRunnerRefused, match="plan plan_v2 in the ledger is unfinished, so no report is made until it ends"):
        tr.development_report(store, PLAN_ID, ticket="RBT-103", code_commit=CODE)
    entry = later[1].entry_id
    held = {name: (directory / name).read_bytes() for name in (tr.completion_file(entry), tr.result_file(entry), tr.digest_file(entry))}
    for name in held:
        (directory / name).unlink()  # the plan is still running: its COINBASE entry has not ended
    assert tr.read_ledger(store)[-1]["status"] == tr.INCOMPLETE
    with pytest.raises(tr.TrendRunnerRefused, match="plan plan_v2 in the ledger is unfinished"):
        tr.development_report(store, PLAN_ID, ticket="RBT-103", code_commit=CODE)
    for name, data_ in held.items():
        (directory / name).write_bytes(data_)
    closing = tr.execute_plan(later, DATA, plan_id="plan_v2", ticket="RBT-103", code_commit=CODE)[1][tr.COMPLETED_FILE]
    (directory / tr.COMPLETED_FILE).write_bytes(closing)  # the plan ends
    made = json.loads(tr.development_report(store, PLAN_ID, ticket="RBT-103", code_commit=CODE)[0])
    assert made["ledger"]["trial_count"] == 3 and {record["status"] for record in made["ledger"]["entries"]} == {tr.COMPLETED}


def test_a_snapshot_marking_a_finished_plans_entries_incomplete_refuses(store):
    # review N1: a snapshot can mark no entry INCOMPLETE, of the report's own plan or another (here, every trial of
    # the report's own plan, which once gave a trial count of 0 and no DSR, and was reproduced)
    made = tr.development_report(store, PLAN_ID, ticket="RBT-103", code_commit=CODE)
    snapshot = json.loads(made[0])["ledger"]["entries"]
    every = [
        {**record, "status": tr.INCOMPLETE, "result_sha256": None} if record["purpose"] != tr.BENCHMARK_PURPOSE else record for record in snapshot
    ]
    with pytest.raises(tr.TrendRunnerRefused, match=re.escape("read plan_v1/CORE.BITSTAMP.base as INCOMPLETE, and the ledger holds it otherwise")):
        report_with(store, every)
    one = [dict(record) for record in snapshot]
    one[-1].update(status=tr.INCOMPLETE, result_sha256=None)  # one trial only
    with pytest.raises(tr.TrendRunnerRefused, match="as INCOMPLETE, and the ledger holds it otherwise"):
        report_with(store, one)
    write_plan(store, "plan_v2", (tr.PlannedRun(SIGMA_060, "BITSTAMP", "base"),), DATA)
    other = tr.ledger_snapshot(tr.read_ledger(store))
    other[-1].update(status=tr.INCOMPLETE, result_sha256=None)  # another plan's entry
    with pytest.raises(tr.TrendRunnerRefused, match=re.escape("read plan_v2/SENS_SIGMA_0.60.BITSTAMP.base as INCOMPLETE")):
        report_with(store, other)
    assert report_with(store, snapshot) == made  # the genuine snapshot still remakes the report


def test_a_snapshot_the_ledger_no_longer_holds_refuses(store):
    write_plan(store, "plan_v2", (tr.PlannedRun(SIGMA_060, "BITSTAMP", "base"),), DATA)
    snapshot = tr.ledger_snapshot(tr.read_ledger(store))
    assert tr._held_snapshot(store, snapshot) == snapshot

    def changed(index, **fields):
        copy = [dict(record) for record in snapshot]
        copy[index].update(fields)
        return copy

    refusals = [
        (changed(0, status=tr.FAILED), "read plan_v1/CORE.BITSTAMP.base as FAILED, and the ledger holds it otherwise"),
        (changed(1, result_sha256="0" * 64), "read plan_v1/B1.BITSTAMP.base as COMPLETED, and the ledger holds it otherwise"),
        (changed(2, status=tr.INCOMPLETE), "read plan_v1/B2.BITSTAMP.base as INCOMPLETE, and the ledger holds it otherwise"),
        (changed(2, status=tr.INCOMPLETE, result_sha256=None), "read plan_v1/B2.BITSTAMP.base as INCOMPLETE"),
        (changed(-1, result_sha256=None), "read plan_v2/SENS_SIGMA_0.60.BITSTAMP.base as COMPLETED, and the ledger holds it otherwise"),
        (changed(3, spec_sha256="0" * 64), "names plan_v1/B3.BITSTAMP.base differently from the ledger"),
        (changed(0, venue="COINBASE"), "differently from the ledger"),
        (changed(-1, purpose=tr.BENCHMARK_PURPOSE), "names plan_v2/SENS_SIGMA_0.60.BITSTAMP.base differently"),
        (snapshot[1:], "is not the entries of its plans, in the ledger's order"),
        (snapshot[:-1] + snapshot[-1:] + snapshot[:1], "is not the entries of its plans"),
        ([snapshot[1], snapshot[0], *snapshot[2:]], "is not the entries of its plans"),
        (snapshot[-1:] + snapshot[:-1], "is not the entries of its plans"),  # plans out of the ledger's order
        ([{**snapshot[0], "recovered": False}, *snapshot[1:]], "is not a list of ledger entries"),
        ([{k: v for k, v in snapshot[0].items() if k != "rung"}, *snapshot[1:]], "is not a list of ledger entries"),
        ({"entries": snapshot}, "is not a list of ledger entries"),
        ([*snapshot, "plan_v1/B1.BITSTAMP.base"], "is not a list of ledger entries"),
        (changed(0, plan_id="../plan_v1"), "names a plan that is not a plain name"),
    ]
    for wrong, reason in refusals:
        with pytest.raises(tr.TrendRunnerRefused, match=re.escape(reason)):
            tr._held_snapshot(store, wrong)
    with pytest.raises(tr.TrendRunnerRefused, match="plan_x is not a real plan directory"):
        tr._held_snapshot(store, changed(0, plan_id="plan_x"))
    (tr.plan_directory(store, "plan_v2") / tr.COMPLETED_FILE).unlink()  # review N1: a snapshot plan must be finished
    with pytest.raises(tr.TrendRunnerRefused, match="holds plan plan_v2, which is unfinished"):
        tr._held_snapshot(store, snapshot)


def test_a_failed_core_is_reported_with_its_reason_and_is_no_go(tmp_path, monkeypatch):
    monkeypatch.setattr(tr, "development_plan", lambda: PLAN)
    data = three_venues(extra=[hourly_bar(utc(2026, 1, 1), D(100), D(100), COINBASE)])  # a 2026 bar: COINBASE refuses
    write_plan(tmp_path, PLAN_ID, PLAN, data)
    found, index = report(tmp_path)
    runs = {run["entry_id"]: run for run in found["runs"]}
    failed = runs["CORE.COINBASE.base"]
    assert failed["status"] == tr.FAILED and failed["reason"] and failed["metrics"] is None and failed["half_years"] is None
    assert runs["B3.COINBASE.base"]["status"] == tr.NOT_RUN_UNDEFINED_MEAN_EXPOSURE and runs["B3.COINBASE.base"]["reason"] == tr.CORE_RUN_FAILED
    venues = {venue["venue"]: venue for venue in found["go_no_go"]["venues"]}
    assert venues["COINBASE"]["reason"] == tr.NO_RESULT and found["go_no_go"]["verdict"] == tr.NO_GO
    dsr = next(record for record in found["deflated_sharpe_ratio"] if record["entry_id"] == "CORE.COINBASE.base")
    assert (dsr["dsr"], dsr["reason"], dsr["status"]) == (None, tr.NO_RESULT, tr.FAILED)
    core = next(item for item in found["dispersion"] if (item["config_id"], item["rung"]) == ("CORE", "base"))
    assert core["metrics"]["calmar"] == {"minimum": None, "maximum": None, "range": None, "venues": 2, "reason": tm.NOT_DEFINED_ON_EVERY_VENUE}
    # holding time too (review F2): a venue without a result leaves every range undefined, never a range of two venues
    assert [entry["summary"] is None for entry in core["holding_time"]["per_venue"]] == [venue == "COINBASE" for venue in tr.VENUE_IDS]
    assert all(entry["summary"]["mean"]["count"] > 0 for entry in core["holding_time"]["per_venue"] if entry["summary"] is not None)
    for name in tm.HOLDING_TIME_STATISTICS:
        assert core["holding_time"]["ranges"][name] == {"minimum": None, "maximum": None, "range": None, "venues": 2, "reason": tm.NOT_DEFINED_ON_EVERY_VENUE}
    assert found["counts"][tr.FAILED] == index["counts"][tr.FAILED] > 0


# --- the report's runs ---------------------------------------------------------------------------------------------


def test_the_report_carries_every_runs_metrics_counts_and_half_years(store):
    found, _ = report(store)
    directory = tr.plan_directory(store, PLAN_ID)
    assert [run["entry_id"] for run in found["runs"]] == [planned.entry_id for planned in PLAN]
    assert found["counts"] == {"runs": len(PLAN), tr.COMPLETED: len(PLAN)}
    assert found["holdout"] == "NOT COLLECTED" and found["evidence_class"] == "RESEARCH_BACKTEST_NON_CERTIFYING"
    assert found["selection"] == tr.SELECTION and "no value is selected" in found["selection"]
    assert found["planned_sha256"] == hashlib.sha256((directory / tr.PLANNED_FILE).read_bytes()).hexdigest()
    assert found["identity"] == json.loads((directory / tr.PLANNED_FILE).read_bytes())["manifest"]
    for run in found["runs"]:
        result = json.loads((directory / f"{run['entry_id']}.result.json").read_bytes())
        assert run["metrics"] == result["metrics"] and run["matched_exposure"] == result["matched_exposure"]
        assert run["decision_counts"] == result["decision_counts"] and run["fill_counts"] == result["fill_counts"]
        assert run["decision_records"] == len(result["run"]["records"]) == sum(result["decision_counts"].values())
        assert run["trading_start"] == result["run"]["trading_start"] and run["recovered"] is False
        assert run["incomplete_days"] == result["decision_counts"].get(tc.NO_DECISION_INCOMPLETE_DAY, 0)
        assert run["lapsed_orders"] == result["fill_counts"].get(te.LAPSED_NO_BAR, 0)
        assert run["incomplete_days"] > 0  # the data stop on day 120, and the window runs on to 2026
        assert run["label"] == (tr.SENSITIVITY_LABEL if run["purpose"] == tr.SENSITIVITY_PURPOSE else None)
        stored = tr.stored_day_ends(result)
        first, last = datetime.fromisoformat(result["metrics"]["first_instant"]), datetime.fromisoformat(result["metrics"]["last_instant"])
        assert run["half_years"] == tm.half_year_records(stored, first, last) and run["half_years"]
    incomplete = {run["venue"]: run["incomplete_days"] for run in found["runs"] if run["config_id"] == "CORE" and run["rung"] == "base"}
    assert incomplete["BITFINEX"] == incomplete["BITSTAMP"] + 1 == incomplete["COINBASE"] + 1  # BITFINEX's gap day
    sensitivity = next(run for run in found["runs"] if run["config_id"] == "SENS_SIGMA_0.40")
    assert sensitivity["metrics"]["first_instant"] == sensitivity["trading_start"]  # its own trading start, stated


def test_the_report_needs_a_finished_development_plan_whose_results_its_ledger_names(store, tmp_path, monkeypatch):
    write_plan(store, "plan_v0", PLAN[:2], DATA, finished=False)
    with pytest.raises(tr.TrendRunnerRefused, match="plan plan_v0 is unfinished"):
        report(store, "plan_v0")
    monkeypatch.setattr(tr, "development_plan", lambda: PLAN[:-1])
    with pytest.raises(tr.TrendRunnerRefused, match="plan plan_v1 is not the development plan"):
        report(store)
    monkeypatch.setattr(tr, "development_plan", lambda: PLAN)
    result = tr.plan_directory(store, PLAN_ID) / "B1.BITSTAMP.base.result.json"
    result.write_bytes(result.read_bytes().replace(b'"B1', b'"B8', 1))
    with pytest.raises(tr.TrendRunnerRefused, match="result of B1.BITSTAMP.base is not the one its completion names"):
        report(store)
    entry = {"entry_id": "B1.BITSTAMP.base", "result_sha256": "0" * 64}
    with pytest.raises(tr.TrendRunnerRefused, match="result of B1.BITSTAMP.base is not the result its ledger names"):
        tr._stored_result(tr.plan_directory(store, PLAN_ID), entry)


def test_a_stored_daily_sharpe_must_be_the_one_its_day_ends_give(store):
    directory = tr.plan_directory(store, PLAN_ID)
    result = json.loads((directory / "CORE.BITSTAMP.base.result.json").read_bytes())
    entry = {"entry_id": "CORE.BITSTAMP.base", "config_id": "CORE", "venue": "BITSTAMP", "status": tr.COMPLETED}
    trials, sharpes = tr._trial_sharpes(store, tr.read_ledger(store))
    assert tr._deflated_sharpe(entry, result, trials, sharpes)["dsr"]["value"] is not None
    result["metrics"]["metrics"]["daily_sharpe"]["value"] = "0.5"
    with pytest.raises(tr.TrendRunnerRefused, match="daily returns do not give its stored daily Sharpe ratio"):
        tr._deflated_sharpe(entry, result, trials, sharpes)


# --- the value-free public index ----------------------------------------------------------------------------------


REPORT_INDEX_KEYS = {
    "index_version", "ticket", "plan_id", "code_commit", "plan_index", "planned_sha256", "evidence_class", "canonical_reference",
    "policy", "strategy_version", "evidence_status", "prohibited_uses", "holdout", "counts", "files", "private_repository_commit",
}


def every_value(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key in ("value", "minimum", "maximum", "range", "sr0", "skewness", "kurtosis", "start_nav", "end_nav"):
                if isinstance(value, str):
                    yield value
            yield from every_value(value)
    elif isinstance(node, list):
        for value in node:
            yield from every_value(value)


def test_the_report_index_is_value_free(store):
    found, index = report(store)
    assert set(index) == REPORT_INDEX_KEYS and index["holdout"] == "NOT COLLECTED"
    assert index["counts"] == {"runs": len(PLAN), tr.COMPLETED: len(PLAN), "ledger_plans": 1, "trial_count": 2}
    assert set(index["files"]) == {tr.REPORT_FILE} and set(index["files"][tr.REPORT_FILE]) == {"sha256", "size"}
    assert index["plan_index"] == tr.index_file(PLAN_ID)
    text = json.dumps(rt.without_digests(index))
    values = {value for value in every_value(found) if len(value) > 3}
    assert values and not [value for value in values if value in text]
    for word in ("verdict", "GO", "calmar", "dsr", "trading_start", "half_year", "range"):
        assert word not in text


# --- the command line --------------------------------------------------------------------------------------------


@pytest.fixture
def world(store, tmp_path, monkeypatch):
    public = tmp_path / "public"
    (public / tp.PUBLIC_DIRECTORY).mkdir(parents=True)
    (store / ".git").mkdir()
    monkeypatch.setattr(build, "PUBLIC_REPOSITORY", public)
    monkeypatch.setattr(build, "code_commit", lambda repository: CODE)
    return SimpleNamespace(public=public, store=store)


def command(world, *args):
    lines: list[str] = []
    status = tr.main([*args, "--store", str(world.store), "--plan-id", PLAN_ID, "--ticket", "RBT-103"], out=lines.append)
    return status, lines


def test_report_reads_no_dataset_runs_nothing_and_writes_once(world, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("the report reads no dataset and runs nothing")

    monkeypatch.setattr(tr, "load_frozen_venue_bars", forbidden)
    monkeypatch.setattr(te, "run_trend_backtest", forbidden)
    status, lines = command(world, "report")
    assert status == 0, lines
    assert lines == [f"plan {PLAN_ID}: {tr.REPORT_FILE} (private) and {PLAN_ID}_report_index.json (public) written"]
    reports = tr.report_directory(world.store, PLAN_ID)
    assert [path.name for path in reports.iterdir()] == [tr.REPORT_FILE]
    assert reports.parent.parent == tr.plan_directory(world.store, PLAN_ID).parent.parent  # beside the plans
    expected_report, expected_index = tr.development_report(world.store, PLAN_ID, ticket="RBT-103", code_commit=CODE)
    assert (reports / tr.REPORT_FILE).read_bytes() == expected_report
    assert (world.public / tp.PUBLIC_DIRECTORY / tr.report_index_file(PLAN_ID)).read_bytes() == expected_index
    status, lines = command(world, "report")
    assert status == 2 and f"REPORT_REFUSED: plan {PLAN_ID} has a report; a report is never rewritten" in lines[-1]
    assert (reports / tr.REPORT_FILE).read_bytes() == expected_report


def test_verify_report_reproduces_it_byte_for_byte_and_catches_any_change(world, monkeypatch):
    assert command(world, "report")[0] == 0
    assert command(world, "verify-report") == (0, [f"plan {PLAN_ID}: report reproduced byte for byte"])
    reports = tr.report_directory(world.store, PLAN_ID)
    stored = reports / tr.REPORT_FILE
    saved = stored.read_bytes()
    stored.write_bytes(saved.replace(b'"NOT COLLECTED"', b'"NOT  COLLECTED"', 1))
    assert command(world, "verify-report") == (1, [f"plan {PLAN_ID}: report NOT reproduced"])
    stored.write_bytes(saved)
    index = world.public / tp.PUBLIC_DIRECTORY / tr.report_index_file(PLAN_ID)
    saved_index = index.read_bytes()
    index.write_bytes(saved_index.replace(b'"RBT-103"', b'"RBT-109"', 1))
    assert command(world, "verify-report")[0] == 1
    index.write_bytes(saved_index)
    (reports / "stray.json").write_bytes(b"{}")
    assert command(world, "verify-report")[0] == 1
    (reports / "stray.json").unlink()
    assert command(world, "verify-report")[0] == 0
    monkeypatch.setattr(build, "code_commit", lambda repository: "d" * 40)  # another code commit: not reproduced
    assert command(world, "verify-report")[0] == 1
    monkeypatch.setattr(build, "code_commit", lambda repository: CODE)
    for broken in (b"not json", b"[]", b'{"ticket": "RBT-103"}', b'{"ticket": "RBT-103", "ledger": []}'):
        stored.write_bytes(broken)
        status, lines = command(world, "verify-report")
        assert status == 2 and f"plan {PLAN_ID}'s stored report is not a report" in lines[-1]
    stored.write_bytes(saved)
    assert command(world, "verify-report")[0] == 0


def test_verify_report_refuses_a_snapshot_plan_id_that_is_not_a_plain_name(world):
    # review N2: a malformed plan id refuses, never escapes as an exception
    assert command(world, "report")[0] == 0
    stored = tr.report_directory(world.store, PLAN_ID) / tr.REPORT_FILE
    saved = json.loads(stored.read_bytes())
    for wrong in ([], {}, ["plan_v1"], {"plan_v1": 1}, 7, None, "../plan_v1", ""):
        changed = json.loads(json.dumps(saved))
        changed["ledger"]["entries"][3]["plan_id"] = wrong
        stored.write_bytes(json.dumps(changed).encode())
        status, lines = command(world, "verify-report")
        assert status == 2 and "names a plan that is not a plain name" in lines[-1], (wrong, lines)


def test_verify_report_refuses_a_stored_ticket_that_is_not_text(world):
    # a malformed stored ticket refuses, never escapes as an exception (NaN once reached the report's JSON writer)
    assert command(world, "report")[0] == 0
    stored = tr.report_directory(world.store, PLAN_ID) / tr.REPORT_FILE
    saved = json.loads(stored.read_bytes())
    for wrong in (float("nan"), float("inf"), 7, None, ["RBT-103"], {"ticket": "RBT-103"}):
        stored.write_bytes(json.dumps({**saved, "ticket": wrong}).encode())
        status, lines = command(world, "verify-report")
        assert status == 2 and f"plan {PLAN_ID}'s stored report is not a report" in lines[-1], (wrong, lines)


def test_verify_report_reproduces_a_report_after_later_plans_are_added(world):
    # review F1: publish a report, add a valid later trial, and the unchanged report is still reproduced
    assert command(world, "report")[0] == 0
    assert command(world, "verify-report") == (0, [f"plan {PLAN_ID}: report reproduced byte for byte"])
    write_plan(world.store, "plan_v2", (tr.PlannedRun(SIGMA_060, "BITSTAMP", "base"),), DATA, finished=False)
    assert command(world, "verify-report") == (0, [f"plan {PLAN_ID}: report reproduced byte for byte"])  # still running
    closing = tr.execute_plan((tr.PlannedRun(SIGMA_060, "BITSTAMP", "base"),), DATA, plan_id="plan_v2", ticket="RBT-103", code_commit=CODE)[1]
    (tr.plan_directory(world.store, "plan_v2") / tr.COMPLETED_FILE).write_bytes(closing[tr.COMPLETED_FILE])
    assert tr.trial_count(tr.read_ledger(world.store)) == 3
    assert command(world, "verify-report") == (0, [f"plan {PLAN_ID}: report reproduced byte for byte"])
    stored = tr.report_directory(world.store, PLAN_ID) / tr.REPORT_FILE
    assert json.loads(stored.read_bytes())["ledger"]["trial_count"] == 2
    (tr.plan_directory(world.store, PLAN_ID) / tr.result_file("B1.BITSTAMP.base")).write_bytes(b"{}")  # a read result changes
    status, lines = command(world, "verify-report")
    assert status == 2 and "REFUSED" in lines[-1]


def test_verify_report_refuses_a_missing_report_and_the_plan_still_verifies(world, monkeypatch):
    status, lines = command(world, "verify-report")
    assert status == 2 and "report is not a real file" in lines[-1]
    assert command(world, "report")[0] == 0
    monkeypatch.setattr(tr, "load_frozen_venue_bars", lambda store_: DATA)
    status, lines = command(world, "verify")  # the report lies beside the plan, never in it
    assert status == 0 and "reproduced byte for byte" in lines[-1]


def test_report_refuses_an_unfinished_plan_and_writes_nothing(world):
    write_plan(world.store, "plan_v2", (tr.PlannedRun(SIGMA_060, "BITSTAMP", "base"),), DATA, finished=False)
    status, lines = command(world, "report")  # review N1: another plan in the ledger is unfinished
    assert status == 2 and "REPORT_REFUSED: plan plan_v2 in the ledger is unfinished" in lines[-1]
    assert not tr.report_directory(world.store, PLAN_ID).exists()
    (tr.plan_directory(world.store, PLAN_ID) / tr.COMPLETED_FILE).unlink()
    status, lines = command(world, "report")
    assert status == 2 and f"REPORT_REFUSED: plan {PLAN_ID} is unfinished" in lines[-1]
    assert not tr.report_directory(world.store, PLAN_ID).exists()
    assert list((world.public / tp.PUBLIC_DIRECTORY).iterdir()) == []


# --- determinism ---------------------------------------------------------------------------------------------------


DETERMINISM_SCRIPT = """
import hashlib, sys
from pathlib import Path
from btc_predictor.tests import test_research_backtest_trend_report as t
from btc_predictor.research_backtest import trend_runner as tr
store = Path(sys.argv[1])
tr.development_plan = lambda: t.PLAN
report, index = tr.development_report(store, t.PLAN_ID, ticket="RBT-103", code_commit=t.CODE)
print(hashlib.sha256(report + b"\\0" + index).hexdigest())
"""


def test_the_report_is_byte_identical_across_hash_seeds_and_working_directories(store, tmp_path):
    report_bytes, index_bytes = tr.development_report(store, PLAN_ID, ticket="RBT-103", code_commit=CODE)
    found = set()
    for seed, cwd in (("0", REPOSITORY), ("1", tmp_path), ("8675309", Path("/"))):
        environment = {**os.environ, "PYTHONHASHSEED": seed, "PYTHONPATH": str(REPOSITORY)}
        completed = subprocess.run(
            [sys.executable, "-B", "-c", DETERMINISM_SCRIPT, str(store)], cwd=cwd, env=environment, capture_output=True, text=True, check=True
        )
        found.add(completed.stdout.strip())
    assert found == {hashlib.sha256(report_bytes + b"\0" + index_bytes).hexdigest()}
    assert re.fullmatch(r"[0-9a-f]{64}", found.pop()) and datetime(2020, 1, 1, tzinfo=UTC) < DATA_WINDOW.end
