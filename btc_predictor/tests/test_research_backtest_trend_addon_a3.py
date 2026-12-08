"""RBT-104-A3: add-on A3, the ETF-outflow haircut (spec ``A3_ETF_OUTFLOW_HAIRCUT_V1``, policy V8 §9).

Every test is synthetic: hand-built ETF flow rows, fund launches, closures and
hourly bars, a throwaway store and a throwaway public tree. One test also uses the
repository's documented fund launches and closure table. No real-data value is
read or computed, no database or network is touched, and the holdout stays NOT
COLLECTED.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_DOWN, Context, Decimal, localcontext
from pathlib import Path
from types import SimpleNamespace

import pytest

from btc_predictor.backtest.costs import cost_profile
from btc_predictor.data import EtfFlow
from btc_predictor.features import flow as flow_owner
from btc_predictor.research_backtest import dataset_build as build
from btc_predictor.research_backtest import preregistration as prereg
from btc_predictor.research_backtest import trend_core as tc
from btc_predictor.research_backtest import trend_engine as te
from btc_predictor.research_backtest import trend_publish as tp
from btc_predictor.research_backtest import trend_runner as tr
from btc_predictor.research.us_equity_market_closures import COVERAGE_END, COVERAGE_START, load_closures
from btc_predictor.research_backtest.dataset_reader import SERIES_BY_NAME, sorted_records
from btc_predictor.research_backtest.replay_inputs import DATA_WINDOW, _replay_etf_flows
from btc_predictor.tests import test_research_backtest_trend_report as rr
from btc_predictor.tests import test_research_backtest_trend_runner as rt
from btc_predictor.tests.rbt102_trend_fixtures import D, hourly_series, utc

REPOSITORY = Path(__file__).resolve().parents[2]
CODE = "c" * 40
DAY = timedelta(days=1)
NO_CLOSURES: tuple[date, ...] = ()
T_D = date(2023, 6, 14)  # a Wednesday
DECISION = utc(2023, 6, 16)  # Friday 00:00 UTC: Wednesday's flows are the latest due (spec §4)
LAUNCH = {"AAA": date(2022, 1, 3)}


def midnight(day):
    return datetime.combine(day, datetime.min.time(), UTC)


def row(fund, day, flow, aum="1000000", *, available=None, revision="r1"):
    return EtfFlow(
        fund=fund,
        observation_date=day,
        flow_usd=D(flow),
        aum_usd=None if aum is None else D(aum),
        provider="coinglass",
        source="synthetic",
        revision=revision,
        available_at=available or midnight(day + 2 * DAY),
        ingested_at=midnight(date(2026, 1, 1)),
    )


def trading_days(start, end, closures=NO_CLOSURES):
    found, day = [], start
    while day <= end:
        if day.weekday() < 5 and day not in closures:
            found.append(day)
        day += DAY
    return found


def alternating(t_d=T_D, last=None, start=None, values=("3", "1"), fund="AAA", closures=NO_CLOSURES):
    """One fund's flows on every trading day up to ``t_d``, alternating 3 and 1 by default: each 5-day window sums to
    11 or 9 in turn, so with an AUM of 1,000,000 the values alternate 0.000011 and 0.000009 (mean 0.00001, population
    sd 0.000001 over an even count). ``last`` replaces ``t_d``'s flow: the 4 days before it sum to 8."""

    days = trading_days(start or t_d - 200 * DAY, t_d, closures)
    rows = [row(fund, day, values[index % len(values)]) for index, day in enumerate(days)]
    if last is not None:
        rows[-1] = row(fund, t_d, last)
    return rows


def state(rows, instant=DECISION, launches=LAUNCH, closures=NO_CLOSURES):
    return te.a3_state(rows, launches, closures, instant)


# --- A3's owner: the rule (spec §2, §5) ----------------------------------------------------------------------


def test_a3_halves_the_target_at_a_z_score_of_minus_two_and_not_above():
    at_two = state(alternating(last="0"))  # the window sums to 8: z = -2 exactly over 128 alternating values
    assert at_two == te.A3State(D("0.5"), D(-2), T_D, 128, None)
    above = state(alternating(last="0.02"))  # 8.02: z = -1.98
    assert above == te.A3State(D(1), D("-1.98"), T_D, 128, None)
    assert at_two.as_record() == {"multiplier": "0.5", "zscore": "-2", "observation_date": "2023-06-14", "history_count": 128, "reason": None}


def test_a3_acts_on_the_flow_relative_to_its_history_whatever_its_sign_and_never_on_a_high_extreme():
    # spec §1-§2: a flow still a net inflow but two standard deviations below its history halves the target (above:
    # every window sums to at least 8); so does a deeper outflow over an outflow history
    outflows = state(alternating(values=("-1", "-3"), last="-6"))  # history -9 and -11, the window -8 - 6: z = -4
    assert (outflows.multiplier, outflows.zscore) == (D("0.5"), D(-4))
    # a high extreme never cuts, however far above its history it lies
    high = state(alternating(last="100"))
    assert (high.multiplier, high.zscore) == (D(1), D(98))


def test_a3_needs_62_values_of_history():
    days = trading_days(date(2023, 1, 2), T_D)
    for count, expected in ((61, te.A3_INSUFFICIENT_HISTORY), (62, None)):
        start = days[days.index(T_D) - count - 4]  # the first complete window ends 4 trading days after the launch
        found = state(alternating(last="0", start=start), launches={"AAA": start})
        assert (found.history_count, found.reason) == (count, expected)
    short = state(alternating(last="0", start=days[days.index(T_D) - 65]), launches={"AAA": days[days.index(T_D) - 65]})
    assert short == te.A3State(D(1), None, T_D, 61, te.A3_INSUFFICIENT_HISTORY)


# --- A3's owner: the due date, staleness and the current window (spec §4, §6) -----------------------------------


def test_a3_is_fresh_only_at_the_latest_due_trading_day():
    rows = alternating(last="0")
    # T + 2 at 00:00 is at or before D: Wednesday's flows are due at Friday 00:00, a row available exactly then
    assert rows[-1].available_at == DECISION
    assert state(rows) == te.A3State(D("0.5"), D(-2), T_D, 128, None)
    # from Saturday Thursday's flows are due; there is none, so Wednesday's value is stale and keeps t_D, the count
    # and z (spec §6, §9)
    for instant in (DECISION + DAY, DECISION + 3 * DAY):
        stale = state(rows, instant)
        assert stale == te.A3State(D(1), D(-2), T_D, 128, te.A3_INPUT_STALE)
        assert stale.as_record() == {"multiplier": "1", "zscore": "-2", "observation_date": "2023-06-14", "history_count": 128, "reason": te.A3_INPUT_STALE}
    # a closed Thursday is never due: on Saturday the due date steps back to Wednesday, which is fresh
    assert state(rows, DECISION + DAY, closures=(T_D + DAY,)) == te.A3State(D("0.5"), D(-2), T_D, 128, None)
    # a stale value over too short a history records no z
    days = trading_days(date(2023, 1, 2), T_D)
    short = alternating(last="0", start=days[days.index(T_D) - 40])
    assert state(short, DECISION + DAY, launches={"AAA": days[days.index(T_D) - 40]}) == te.A3State(D(1), None, T_D, 36, te.A3_INPUT_STALE)


def test_a3_reads_a_row_due_at_the_decision_only_once_its_source_time_has_passed():
    rows = alternating(last="0")
    late = [*rows[:-1], row("AAA", T_D, "0", available=DECISION + timedelta(hours=1))]  # the source's own later time
    found = state(late)
    # t_D is the trading day before the due date: the value is stale, and its z is that of its own window
    assert (found.observation_date, found.reason, found.multiplier) == (T_D - DAY, te.A3_INPUT_STALE, D(1))
    assert found.zscore is not None and found.history_count == 128
    # a day later, with Thursday closed, Wednesday is still the due date and its row is read
    assert state(late, DECISION + DAY, closures=(T_D + DAY,)) == te.A3State(D("0.5"), D(-2), T_D, 128, None)


def test_a3_drops_out_when_the_current_window_is_incomplete():
    rows = [*alternating(last="0"), *alternating(fund="BBB")]
    launches = {"AAA": date(2022, 1, 3), "BBB": date(2022, 1, 3)}
    assert state(rows, launches=launches).reason is None
    # one fund lacks a day of the window: fresh, since another fund has t_D's row, but the window is incomplete
    gap = [item for item in rows if not (item.fund == "BBB" and item.observation_date == T_D - 2 * DAY)]
    found = state(gap, launches=launches)
    assert (found.multiplier, found.zscore, found.observation_date, found.reason) == (D(1), None, T_D, te.A3_WINDOW_INCOMPLETE)
    assert found.history_count == 126  # the windows ending on the gap's day and the next one hold it too
    # one fund without t_D's row: still fresh (spec §4), incomplete
    partial = [item for item in rows if not (item.fund == "BBB" and item.observation_date == T_D)]
    assert state(partial, launches=launches).reason == te.A3_WINDOW_INCOMPLETE
    # a fund with no AUM at all is incomplete; an AUM from an earlier day, or from a closed day, is the owner's
    no_aum = [replace(item, aum_usd=None) if item.fund == "BBB" else item for item in rows]
    assert state(no_aum, launches=launches).reason == te.A3_WINDOW_INCOMPLETE
    earlier = [replace(item, aum_usd=None) if item.fund == "BBB" and item.observation_date > T_D - 20 * DAY else item for item in rows]
    assert state(earlier, launches=launches).reason is None


def test_a_row_on_a_closed_day_never_sets_t_d_nor_enters_a_window_but_can_supply_its_funds_aum():
    thursday, friday, saturday, monday = T_D + DAY, T_D + 2 * DAY, T_D + 3 * DAY, T_D + 5 * DAY
    rows = [
        *alternating(),
        row("AAA", thursday, "1"),
        row("AAA", friday, "3"),
        row("AAA", saturday, "-1000000", aum="2000000"),
        row("AAA", monday, "1", aum=None),
    ]
    # on Monday the due date is Friday: Saturday's row, available then, is never t_D
    at_monday = state(rows, midnight(monday))
    assert at_monday.observation_date == friday and at_monday.reason not in (te.A3_INPUT_STALE, te.A3_INPUT_MISSING)
    # on Wednesday Monday is due; its window is 5 trading days with no flow from Saturday, and its AUM is Saturday's,
    # the latest at or before Monday that gives one, as the owner selects it (owner ruling, 2026-12-08)
    wednesday = midnight(monday + 2 * DAY)
    with localcontext(tc.NUMERIC_CONTEXT):
        owner = flow_owner.five_day_etf_flow(rows, as_of=wednesday, funds=("AAA",), market_holidays=(), end_date=monday)
    assert owner.complete and owner.total_aum_usd == D(2000000) and saturday not in owner.included_observation_dates
    assert owner.flow_sum_usd == sum((item.flow_usd for item in rows if item.observation_date in owner.included_observation_dates), D(0))
    found = state(rows, wednesday)
    assert found.observation_date == monday and found.zscore is not None
    assert found == oracle(rows, LAUNCH, NO_CLOSURES, wednesday)
    # a row on a closed weekday before the due date never sets t_D either: with Thursday closed and no Friday row,
    # Monday's value is Wednesday's, stale
    closed = [*alternating(), row("AAA", thursday, "1")]
    found = state(closed, midnight(monday), closures=(thursday,))
    assert (found.observation_date, found.reason) == (T_D, te.A3_INPUT_STALE)


def test_the_fund_universe_is_the_funds_launched_by_the_windows_first_day():
    # spec §3 (V7 section 5's rule, A3's own): BBB, launched in the middle of some windows, is not in them; its
    # windows count once the window starts on or after its launch, and none is incomplete for want of its earlier days
    launch = T_D - 30 * DAY  # a Monday
    rows = [*alternating(last="0"), *[item for item in alternating(fund="BBB") if item.observation_date >= launch]]
    launches = {"AAA": date(2022, 1, 3), "BBB": launch}
    found = state(rows, launches=launches)
    assert found.reason is None and found.history_count == 128
    # the owner's default universe, any fund with a row, would leave those windows incomplete
    straddling = launch + 2 * DAY
    with localcontext(tc.NUMERIC_CONTEXT):
        assert not flow_owner.five_day_etf_flow(rows, as_of=DECISION, market_holidays=(), end_date=straddling).complete
        assert flow_owner.five_day_etf_flow(rows, as_of=DECISION, funds=("AAA",), market_holidays=(), end_date=straddling).complete
    # a window before every launch has no fund; the owner, which would read no funds as every fund, is not called
    calls = []
    real = te.five_day_etf_flow

    def watched(*args, **kwargs):
        calls.append(kwargs["funds"])
        return real(*args, **kwargs)

    early = alternating(last="0", start=date(2023, 1, 2))
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(te, "five_day_etf_flow", watched)
        found = state(early, launches={"AAA": date(2023, 3, 1)})
    assert calls and all(funds == ("AAA",) for funds in calls)
    # the first window with AAA starts on its launch, 2023-03-01, and ends on 2023-03-07
    assert found.history_count == len(trading_days(date(2023, 3, 7), T_D - DAY))


def test_a3_history_leaves_out_incomplete_days_and_starts_at_t_d_minus_180_days():
    rows = alternating(last="0")
    gap_day = T_D - 50 * DAY  # a Tuesday
    found = state([item for item in rows if item.observation_date != gap_day])
    assert found.history_count == 128 - 5 and found.reason is None  # the 5 windows holding the gap are left out
    # H's earliest day is t_D - 180 days, a Friday, included: its window reaches back to the Monday before, and a
    # flow one trading day earlier is in no window of H
    edge = T_D - 180 * DAY
    assert edge.weekday() == 4
    base = state(rows)

    def changed(day):
        return state([row("AAA", day, "1000") if item.observation_date == day else item for item in rows])

    assert changed(edge - 4 * DAY).zscore != base.zscore and changed(edge - 4 * DAY).history_count == 128
    assert changed(edge - 7 * DAY) == base


# --- A3's owner: exactness, reuse and point in time (spec §3-§5) ------------------------------------------------

BIG = D("123456789012.123456789012345678")  # 30 significant digits: the core's 28-digit context rounds their sums
with localcontext(Context(prec=80)):
    PERIOD = (BIG, BIG + D("1e-18"), BIG * 3, -BIG, D("98765432109.987654321098765432"))


def test_a3_drops_out_for_an_exactly_constant_history_whatever_the_rounding():
    # every 5-day window holds the same five flows, so every value in H is exactly the same ratio; the owner formula's
    # 28-digit mean of those equal values rounds, leaves H a spread and gives a huge z, so the exact check decides
    days = trading_days(T_D - 200 * DAY, T_D)
    rows = [row("AAA", day, PERIOD[index % 5]) for index, day in enumerate(days)]
    rows[-1] = row("AAA", T_D, PERIOD[(len(days) - 1) % 5] + 1000)
    with localcontext(tc.NUMERIC_CONTEXT):
        values = [flow_owner.five_day_etf_flow(rows, as_of=midnight(T_D + 2 * DAY), funds=("AAA",), market_holidays=(), end_date=day).normalized_flow for day in days[-129:]]
        assert len(set(values[:-1])) == 1 and flow_owner._latest_zscore(values, window=128, min_periods=62) is not None
    assert state(rows) == te.A3State(D(1), None, T_D, 128, te.A3_ZERO_VARIANCE)
    # constant flows: the owner formula itself finds no spread
    flat = [row("AAA", day, "5") for day in days[:-1]] + [row("AAA", T_D, "0")]
    assert state(flat) == te.A3State(D(1), None, T_D, 128, te.A3_ZERO_VARIANCE)


def test_a3_drops_out_when_its_computed_spread_is_zero_though_the_exact_ratios_differ():
    days = trading_days(T_D - 200 * DAY, T_D)
    rows = [row("AAA", day, "1000000000000", aum="1000000000000000") for day in days]
    rows[60] = row("AAA", days[60], "1000000000000.000000000000000001", aum="1000000000000000")
    rows[-1] = row("AAA", T_D, "900000000000", aum="1000000000000000")
    with localcontext(tc.NUMERIC_CONTEXT):
        exact = {te._exact_ratio(rows, DECISION, ("AAA",), day, tuple(days[days.index(day) - 4 : days.index(day) + 1])) for day in days[-129:-1]}
    assert len(exact) == 2  # the windows holding that day differ, beyond 28 digits
    assert state(rows) == te.A3State(D(1), None, T_D, 128, te.A3_ZERO_VARIANCE)
    # a spread the 28-digit context keeps gives the owner formula's z
    rows[60] = row("AAA", days[60], "1000100000000", aum="1000000000000000")
    assert state(rows).zscore is not None


def test_the_exact_check_takes_each_ratio_from_the_rows_the_owner_keeps_at_d():
    days = trading_days(T_D - 200 * DAY, T_D)
    # values equal as 28-digit Decimals, whose exact ratios differ beyond them: H is not constant, and the owner
    # formula's z, from its rounded mean, is A3's (spec §5)
    rows = [row("AAA", day, "1000000000000", aum="3000000000000000") for day in days]
    rows[60] = row("AAA", days[60], "1000000000000.000000000000000001", aum="3000000000000000")
    rows[-1] = row("AAA", T_D, "900000000000", aum="3000000000000000")
    with localcontext(tc.NUMERIC_CONTEXT):
        values = [flow_owner.five_day_etf_flow(rows, as_of=DECISION, funds=("AAA",), market_holidays=(), end_date=day).normalized_flow for day in days[-129:]]
        expected = flow_owner._latest_zscore(values, window=128, min_periods=62)
    assert len(set(values[:-1])) == 1 and expected is not None
    assert state(rows) == te.A3State(D("0.5") if expected <= -2 else D(1), expected, T_D, 128, None)
    # a revision published after D is not in the exact check at D: H is still exactly constant then
    period = [row("AAA", day, PERIOD[index % 5]) for index, day in enumerate(days)]
    period[-1] = row("AAA", T_D, PERIOD[(len(days) - 1) % 5] + 1000)
    revision = row("AAA", days[80], PERIOD[80 % 5] + 7, available=DECISION + DAY, revision="r2")
    assert state([*period, revision]) == te.A3State(D(1), None, T_D, 128, te.A3_ZERO_VARIANCE)
    later = state([*period, revision], DECISION + DAY)  # read a day later: no longer constant; the stale record's z
    assert later.reason == te.A3_INPUT_STALE and later.zscore is not None
    # each ratio's AUM is the latest at or before its window's end: a larger AUM on the last day of H gives a spread
    flat = [row("AAA", day, "5") for day in days[:-1]] + [row("AAA", T_D, "0")]
    flat[-2] = row("AAA", days[-2], "5", aum="2000000")
    found = state(flat)
    assert found.reason is None and found.zscore is not None and found == oracle(flat, LAUNCH, NO_CLOSURES, DECISION)


def test_a3_reads_only_rows_available_at_the_decision_and_nothing_later():
    rows = alternating(last="0")
    expected = state(rows)
    later = [row("AAA", T_D + DAY * index, "-9999") for index in range(1, 20)]
    revision = row("AAA", T_D - 10 * DAY if (T_D - 10 * DAY).weekday() < 5 else T_D - 9 * DAY, "-500", available=DECISION + DAY, revision="r2")
    assert state([*rows, *later, revision]) == expected
    # the later revision, once available, is the owner's for its day
    assert state([*rows, revision], DECISION + DAY).zscore != expected.zscore


def test_a3_reuses_a_days_value_only_where_every_row_up_to_it_is_read():
    rows = alternating(last="0")
    late_day = T_D - 20 * DAY if (T_D - 20 * DAY).weekday() < 5 else T_D - 19 * DAY
    late = [row("AAA", item.observation_date, "40", available=DECISION + 3 * DAY) if item.observation_date == late_day else item for item in rows]
    instants = [DECISION + DAY * days for days in range(0, 6)]
    found = te.a3_states(late, LAUNCH, NO_CLOSURES, instants)
    assert te.a3_states(late, LAUNCH, NO_CLOSURES, instants[::-1]) == found
    for instant in instants:
        assert found[instant] == te.a3_state(late, LAUNCH, NO_CLOSURES, instant)
    before, after = found[instants[0]], found[instants[-1]]
    assert before.history_count == 123 and after.history_count == 128 and before.zscore != after.zscore


def irregular_rows():
    """Some 300 days of two funds' flows from 2023-01-02, with closures, gaps, a fund launched in March, a row
    published days late, a closed-day row, and stretches of outflows."""

    closures = (date(2023, 1, 16), date(2023, 2, 20), date(2023, 4, 7), date(2023, 5, 29), date(2023, 6, 19), date(2023, 7, 4), date(2023, 9, 4))
    launches = {"AAA": date(2023, 1, 2), "BBB": date(2023, 3, 6)}
    rows = []
    for index, day in enumerate(trading_days(date(2023, 1, 2), date(2023, 10, 31), closures)):
        for fund, launch in launches.items():
            if day < launch or (fund == "BBB" and index in (90, 150)):
                continue
            flow = D((index * 37 + (fund == "BBB") * 11) % 23 - 10) * D(1000) - (D(90000) if index % 61 in (40, 41) else 0)
            available = midnight(day + 5 * DAY) if (fund, index) == ("AAA", 120) else None
            rows.append(row(fund, day, flow, aum=str(10**6 + index * 1000), available=available))
    rows.append(row("AAA", date(2023, 7, 8), "77", aum="999"))  # a Saturday
    return rows, launches, closures


def oracle(rows, launches, closures, instant):
    """A3 by hand over the whole series: the owner's value at each trading day, its 180 days, and the z in date order."""

    def trading(day):
        return day.weekday() < 5 and day not in closures

    with localcontext(tc.NUMERIC_CONTEXT):
        due = instant.date() - 2 * DAY
        while not trading(due):
            due -= DAY
        dates = [item.observation_date for item in rows if item.available_at <= instant and trading(item.observation_date) and item.observation_date <= due]
        if not dates:
            return te.A3State(D(1), None, None, None, te.A3_INPUT_MISSING)
        latest = max(dates)

        def value(day):
            window = flow_owner._trailing_publication_dates(day, window_days=5, market_holidays=closures)
            funds = tuple(sorted(fund for fund, launch in launches.items() if launch <= window[0]))
            if not funds:
                return None
            found = flow_owner.five_day_etf_flow(rows, as_of=instant, funds=funds, market_holidays=closures, end_date=day)
            return found.normalized_flow if found.complete else None

        current = value(latest)
        history = [value(latest - DAY * back) for back in range(180, 0, -1) if trading(latest - DAY * back)]
        history = [item for item in history if item is not None]
        zscore, reason = None, None
        if current is None:
            reason = te.A3_WINDOW_INCOMPLETE
        elif len(history) < 62:
            reason = te.A3_INSUFFICIENT_HISTORY
        else:
            mean = sum(history) / len(history)
            zscore = (current - mean) / (sum((item - mean) ** 2 for item in history) / len(history)).sqrt()
        if latest < due:
            return te.A3State(D(1), zscore, latest, len(history), te.A3_INPUT_STALE)
        if reason:
            return te.A3State(D(1), None, latest, len(history), reason)
        return te.A3State(D("0.5") if zscore <= -2 else D(1), zscore, latest, len(history), None)


def test_a3_is_the_owners_flows_and_z_score_over_the_whole_series():
    rows, launches, closures = irregular_rows()
    # the first days, every third day after, and the last days, past the series' end
    instants = [utc(2023, 1, 1) + DAY * day for day in (*range(0, 12), *range(12, 300, 3), *range(300, 310))]
    found = te.a3_states(list(reversed(rows)), launches, closures, instants)
    reasons, halved = set(), 0
    for instant in instants:
        assert found[instant] == oracle(rows, launches, closures, instant), instant
        reasons.add(found[instant].reason)
        halved += found[instant].multiplier == D("0.5")
    assert reasons == {None, te.A3_INPUT_MISSING, te.A3_INPUT_STALE, te.A3_WINDOW_INCOMPLETE, te.A3_INSUFFICIENT_HISTORY}
    assert halved >= 3


FROZEN_T_D = date(2024, 10, 30)  # a Wednesday
FROZEN_DECISION = utc(2024, 11, 1)  # Friday 00:00 UTC: Wednesday's flows are the latest due


def frozen_order_rows():
    """The eleven documented funds, each from its documented launch to 2024-10-30 on every US trading day of the
    closure table, read back through the frozen dataset's codec and replay, which give them in fund and date order.

    IBIT holds nearly all the AUM, ARKB and BTC a sliver below the context's last digit, and the rest none, so a
    window's AUM sum rounds in its last digit, by an amount that depends on where BTC, launched last, enters the sum.
    IBIT's flows alternate around a level, and its last flow puts the owner's z just above -2."""

    closures = load_closures(COVERAGE_START, COVERAGE_END)
    launches = {fund: documented[0] for fund, documented in prereg.DOCUMENTED_FIRST_TRADING_DATES.items()}
    rows = []
    for index, day in enumerate(trading_days(date(2024, 1, 11), FROZEN_T_D, closures)):
        for fund, launch in launches.items():
            if day < launch:
                continue
            aum = "1000000000000" if fund == "IBIT" else "0.0000000000000006" if fund in ("ARKB", "BTC") else "0"
            flow = 10**12 + index % 2 * 10**11 if fund == "IBIT" else 0
            if fund == "IBIT" and day == FROZEN_T_D:
                flow = "950000000000.000000000000006"
            rows.append(row(fund, day, flow, aum=aum))
    series = SERIES_BY_NAME["etf_flows"]
    stored = build.parse_input_file(series, build.input_file_bytes(series, sorted_records(series, rows)))
    replayed, _ = _replay_etf_flows(stored, (), window=DATA_WINDOW)
    return list(replayed), launches, tuple(sorted(closures))


def test_a3_gives_the_owner_the_rows_in_their_order_so_its_aum_sum_rounds_as_over_the_whole_series():
    # review F1: the owner sums the funds' AUMs in the order it first meets them, and in the fixed context that order
    # can change the sum's last digit; A3 must be the owner over the series exactly as given
    rows, launches, closures = frozen_order_rows()
    assert {item.fund: item.first_trading_date for item in prereg.etf_fund_launches(rows, evidence_sha256="a" * 64)} == launches
    by_date = sorted(rows, key=lambda item: item.observation_date)
    # BTC, launched last, joins the windows within H
    assert rows != by_date and max(launches.values()) == launches["BTC"] and FROZEN_T_D - 180 * DAY < launches["BTC"] < FROZEN_T_D
    days = trading_days(FROZEN_T_D - 180 * DAY, FROZEN_T_D, closures)  # H, then t_D

    def owner(series, day):
        window = flow_owner._trailing_publication_dates(day, window_days=5, market_holidays=closures)
        funds = tuple(sorted(fund for fund, launch in launches.items() if launch <= window[0]))
        found = flow_owner.five_day_etf_flow(series, as_of=FROZEN_DECISION, funds=funds, market_holidays=closures, end_date=day)
        assert found.complete
        return found.normalized_flow

    def owner_z(series):
        return flow_owner._latest_zscore([owner(series, day) for day in days], window=len(days) - 1, min_periods=62)

    with localcontext(tc.NUMERIC_CONTEXT):
        flows = te._EtfRows(rows, launches, closures)
        for day in days:  # each day's value is the owner's over the rows as given
            assert flows.value(day, FROZEN_DECISION)[0] == owner(rows, day), day
        assert any(owner(rows, day) != owner(by_date, day) for day in days)  # the order matters here
        expected, sorted_z = owner_z(rows), owner_z(by_date)
        reversed_rows = rows[::-1]
        reversed_z = owner_z(reversed_rows)
    # over the rows as given the owner's z is just above -2, so A3 keeps the target; over the same rows by date, or
    # reversed, it is at or below -2
    assert D(-2) < expected < D("-1.9999999999999999999999999")
    assert sorted_z <= D(-2) and reversed_z <= D(-2)
    assert te.a3_state(rows, launches, closures, FROZEN_DECISION) == te.A3State(D(1), expected, FROZEN_T_D, len(days) - 1, None)
    # whatever the order A3 is given, it is the owner over that order
    found = te.a3_state(reversed_rows, launches, closures, FROZEN_DECISION)
    assert found == te.A3State(D("0.5"), reversed_z, FROZEN_T_D, len(days) - 1, None)


def test_a3_reads_etf_rows_launches_and_closures_only():
    rows = alternating(last="0")
    for bad in ([*hourly_series([100, 101])], "rows"):
        with pytest.raises(te.TrendEngineRefused, match="ADDON_REFUSED: A3 reads ETF flow rows only"):
            state(bad)
    with pytest.raises(te.TrendEngineRefused, match="ADDON_REFUSED: A3's launches"):
        state(rows, launches={"AAA": "2022-01-03"})
    with pytest.raises(te.TrendEngineRefused, match="ADDON_REFUSED: A3's US market closures"):
        state(rows, closures=["2023-01-02"])
    with pytest.raises(te.TrendEngineRefused, match=r"ETF rows of funds without a documented launch: \['BBB'\]"):
        state([*rows, row("BBB", T_D, "1")])
    assert state([], DECISION) == te.A3State(D(1), None, None, None, te.A3_INPUT_MISSING)
    assert state(rows, DECISION - 300 * DAY) == te.A3State(D(1), None, None, None, te.A3_INPUT_MISSING)


def test_a3_runs_under_the_cores_numeric_context_whatever_the_callers():
    rows = alternating(values=("3.123456789123", "1"), last="0.5")
    expected = state(rows)
    with localcontext(Context(prec=5, rounding=ROUND_DOWN)):
        again = state(rows)
    assert again == expected and expected.as_record() == again.as_record()


def test_a3s_parameters_are_its_specs_and_its_spec_file_is_the_approved_one():
    assert te.a3_parameters() == {
        "spec_version": "A3_ETF_OUTFLOW_HAIRCUT_V1",
        "window_days": 5,
        "history_days": 180,
        "minimum_history": 62,
        "threshold": "-2",
        "haircut": "0.5",
        "due_days": 2,
        "staleness": "LATEST_DUE_DATE",
        "fund_universe": "LAUNCHED_BY_WINDOW_FIRST_DAY",
        "funds_excluded": [],
        "rebalance_trigger": False,
    }
    data = (REPOSITORY / tr.A3_SPEC_PATH).read_bytes()
    assert hashlib.sha256(data).hexdigest() == tr.A3_SPEC_SHA256 == "8c101f242801ee5ae86a0311a3134cd81aca144d0a6a0591e3b62fd5b36f5fda"
    assert te.A3_REASONS == ("A3_INPUT_MISSING", "A3_INPUT_STALE", "A3_WINDOW_INCOMPLETE", "A3_INSUFFICIENT_HISTORY", "A3_ZERO_VARIANCE")


# --- the engine: a run of a core carrying A3 (spec §4, §8, §9) -------------------------------------------------

A3_STRATEGY = tc.Strategy(tc.CORE, addons=(tc.A3,))


def states_all(multiplier, reason=None):
    found = te.A3State(D(multiplier), None if reason else D(-3), None if reason else T_D, None if reason else 128, reason)
    return {instant: found for instant in tr.DECISION_INSTANTS}


def engine_run(strategy, states=None, days=60):
    return te.run_trend_backtest(
        rt.hourly_series(rt.closes(days)), strategy=strategy, cost_profile=cost_profile("base"), parameters=rt.SMALL, window=DATA_WINDOW, addon_states=states
    )


def test_a_run_carrying_a3_applies_its_multiplier_from_the_trading_start_and_records_its_state():
    assert A3_STRATEGY.as_record() == {"kind": tc.CORE, "constant_target": None, "addons": ["A3"]}
    core = engine_run(tc.CORE_STRATEGY)
    unhalved = engine_run(A3_STRATEGY, states_all(1, te.A3_INPUT_MISSING))
    assert unhalved.fills == core.fills and unhalved.day_ends == core.day_ends
    assert [{key: value for key, value in record.items() if key != te.A3_RECORD_FIELD} for record in unhalved.records] == list(core.records)
    for record in unhalved.records:
        evaluated = record["outcome"] not in (tc.WARM_UP, tc.NO_DECISION_INCOMPLETE_DAY)
        assert (record[te.A3_RECORD_FIELD] is not None) == evaluated and te.A2_RECORD_FIELD not in record
        if evaluated:
            assert record[te.A3_RECORD_FIELD] == {"multiplier": "1", "zscore": None, "observation_date": None, "history_count": None, "reason": te.A3_INPUT_MISSING}
    halved = engine_run(A3_STRATEGY, states_all("0.5"))
    first = next(index for index, record in enumerate(core.records) if record["outcome"] == tc.ORDER)
    assert halved.records[first]["multiplier"] == "0.5"
    assert D(halved.records[first]["target"]) == D(core.records[first]["target"]) * D("0.5")
    assert halved.records[first][te.A3_RECORD_FIELD]["observation_date"] == T_D.isoformat()


def test_a3s_states_go_to_a_core_carrying_a3_and_cover_its_decisions():
    with pytest.raises(te.TrendEngineRefused, match="RUN_REFUSED"):
        engine_run(tc.CORE_STRATEGY, states_all(1, te.A3_INPUT_MISSING))
    with pytest.raises(te.TrendEngineRefused, match="RUN_REFUSED"):
        engine_run(A3_STRATEGY, None)
    with pytest.raises(te.TrendEngineRefused, match="RUN_REFUSED: a core carries at most one add-on"):
        engine_run(tc.Strategy(tc.CORE, addons=(tc.A2, tc.A3)), states_all(1, te.A3_INPUT_MISSING))
    gappy = states_all(1, te.A3_INPUT_MISSING)
    del gappy[utc(2020, 1, 20)]
    with pytest.raises(te.TrendEngineRefused, match="A3 has no state at the decision instant 2020-01-20"):
        engine_run(A3_STRATEGY, gappy)
    a2_states = {instant: te.A2State(D(1), None, None, None, te.A2_INPUT_MISSING) for instant in tr.DECISION_INSTANTS}
    with pytest.raises(te.TrendEngineRefused, match="A3 has no state at the decision instant"):
        engine_run(A3_STRATEGY, a2_states)  # A2's states are not A3's


# --- the runner: A3's configuration, plan and inputs (spec §3, §10, policy V8 §9) -------------------------------


def test_a1s_and_a2s_plans_and_their_spec_hashes_are_unchanged():
    for name, plan in (("rbt104_a1_v1", tr.a1_plan()), ("rbt104_a2_v1", tr.a2_plan())):
        index = json.loads((REPOSITORY / "backtest_evidence" / "research_backtest_v2" / f"{name}_index.json").read_bytes())
        committed = [(entry["entry_id"], entry["purpose"], entry["spec_sha256"]) for entry in index["entries"]]
        assert committed == [(run.entry_id, run.configuration.purpose, run.configuration.spec_sha256()) for run in plan]


def test_a3s_plan_is_the_baseline_and_the_baseline_plus_a3_on_every_venue_and_rung():
    plan = tr.a3_plan()
    assert len(plan) == 18 and [run.entry_id for run in plan[:2]] == ["CORE.BITSTAMP.optimistic", "CORE_A3.BITSTAMP.optimistic"]
    assert {run.configuration for run in plan} == {tr.CORE_CONFIGURATION, tr.A3_CONFIGURATION}
    a3 = tr.A3_CONFIGURATION
    assert (a3.purpose, a3.kind, a3.parameters, a3.addons) == (tr.ADDON_A3_PURPOSE, tc.CORE, tc.RULEBOOK_PARAMETERS, (tc.A3,))
    spec = a3.spec()
    assert {key: value for key, value in spec.items() if key != "addons"} == tr.CORE_CONFIGURATION.spec()
    assert spec["addons"] == [{"addon": "A3", "spec_file": "docs/strategy/swing_v2_0_addon_a3_etf_outflow_haircut_v1.md", "spec_sha256": tr.A3_SPEC_SHA256, "parameters": te.a3_parameters()}]
    assert len({a3.spec_sha256(), tr.CORE_CONFIGURATION.spec_sha256(), tr.A1_CONFIGURATION.spec_sha256(), tr.A2_CONFIGURATION.spec_sha256()}) == 4
    assert tr.uses_etf_flows(plan) and not tr.uses_funding(plan) and not tr.uses_basis(plan)
    assert not any(tr.uses_etf_flows(other) for other in (tr.a1_plan(), tr.a2_plan(), tr.development_plan()))
    assert tr.stored_plan_kind(tr._as_json([run.as_record() for run in plan]), "p") == tr.A3_PLAN
    with pytest.raises(tr.TrendRunnerRefused, match="nor A3's plan"):
        tr.stored_plan_kind(tr._as_json([run.as_record() for run in plan[:-1]]), "p")
    for bad in (dict(purpose=tr.CORE_PURPOSE, addons=(tc.A3,)), dict(purpose=tr.ADDON_A3_PURPOSE, addons=()), dict(purpose=tr.ADDON_A3_PURPOSE, addons=(tc.A2,))):
        with pytest.raises(tr.TrendRunnerRefused, match="PLAN_REFUSED"):
            tr.Configuration("X", kind=tc.CORE, **bad)


def test_a_plan_binding_a3s_spec_runs_only_with_the_approved_file(tmp_path):
    with pytest.raises(tr.TrendRunnerRefused, match="SPEC_REFUSED: docs/strategy/swing_v2_0_addon_a3"):
        tr.check_addon_specs(tr.a3_plan(), tmp_path)
    copy = tmp_path / tr.A3_SPEC_PATH
    copy.parent.mkdir(parents=True)
    copy.write_bytes((REPOSITORY / tr.A3_SPEC_PATH).read_bytes() + b"\n")
    with pytest.raises(tr.TrendRunnerRefused, match="SPEC_REFUSED"):
        tr.check_addon_specs(tr.a3_plan(), tmp_path)
    copy.write_bytes((REPOSITORY / tr.A3_SPEC_PATH).read_bytes())
    tr.check_addon_specs(tr.a3_plan(), tmp_path)
    with pytest.raises(tr.TrendRunnerRefused, match="SPEC_REFUSED: docs/strategy/swing_v2_0_addon_a2"):
        tr.check_addon_specs(tr.a2_plan(), tmp_path)  # A3's file is not A2's


def test_an_a3_plan_binds_the_shared_snapshot_and_reads_its_launches_and_closures():
    data = replace(rr.DATA, extended_manifest_sha256="e" * 64, shared_manifest_sha256="f" * 64)
    plain = rr.DATA.identity()
    assert tr.plan_identity(data, tr.a3_plan()) == {**plain, "shared_manifest_sha256": "f" * 64}
    assert tr.plan_identity(data, tr.a2_plan()) == {**plain, "shared_manifest_sha256": "f" * 64}
    with pytest.raises(tr.TrendRunnerRefused, match="DATASET_REFUSED: the dataset has no shared snapshot, so A3 has no ETF flow rows"):
        tr.plan_identity(rr.DATA, tr.a3_plan())
    with pytest.raises(tr.TrendRunnerRefused, match="DATASET_REFUSED: the dataset has no shared snapshot, so A2 has no funding rows"):
        tr.plan_identity(rr.DATA, tr.a2_plan())
    # the launches: EPIC Y V1's documented first trading dates, checked against each fund's first row
    documented = {fund: day for fund, (day, _) in prereg.DOCUMENTED_FIRST_TRADING_DATES.items()}
    rows = tuple(row(fund, day, "1") for fund, day in documented.items())
    frozen = replace(rr.DATA, etf_flows=rows, etf_input_sha256="e" * 64, etf_market_holidays=(date(2024, 1, 15),))
    assert tr.etf_fund_launches(frozen) == documented and len(documented) == 11
    assert tr.etf_market_holidays(frozen) == (date(2024, 1, 15),)
    late = replace(frozen, etf_flows=tuple(row(item.fund, item.observation_date + DAY if item.fund == "IBIT" else item.observation_date, "1") for item in rows))
    with pytest.raises(prereg.PreregistrationRefused, match="ETF_LAUNCH_MISMATCH"):
        tr.etf_fund_launches(late)
    with pytest.raises(tr.TrendRunnerRefused, match="DATASET_REFUSED: the dataset names no ETF input"):
        tr.etf_fund_launches(replace(frozen, etf_input_sha256=None))
    with pytest.raises(tr.TrendRunnerRefused, match="DATASET_REFUSED: the shared snapshot records no US market closures"):
        tr.etf_market_holidays(replace(frozen, etf_market_holidays=None))


# --- the runner: an A3 plan on synthetic data -------------------------------------------------------------------

SMALL_A3 = tr.Configuration("CORE_A3", tr.ADDON_A3_PURPOSE, tc.CORE, rt.SMALL, addons=(tc.A3,))
CLOSURES = (date(2020, 1, 20), date(2020, 2, 17))
LAUNCHES = {"AAA": date(2020, 1, 2), "BBB": date(2020, 2, 3)}
SPIKES = {date(2020, 4, 14), date(2020, 4, 28)}


def etf_rows(end=date(2020, 5, 8)):
    """Two funds' daily flows from 2020-01-02, BBB launched on 2020-02-03, with two days of heavy outflows."""

    rows = []
    for index, day in enumerate(trading_days(date(2020, 1, 2), end, CLOSURES)):
        for fund, launch in LAUNCHES.items():
            if day >= launch:
                flow = D(-400_000_000) if day in SPIKES else D((index * 37) % 11 - 4) * D(1_000_000)
                rows.append(row(fund, day, flow, aum="1000000000"))
    return tuple(rows)


ETF = etf_rows()


def small_a3_plan(venues=tr.VENUE_IDS, rungs=("base", "stress")):
    return tuple(tr.PlannedRun(configuration, venue, rung) for venue in venues for rung in rungs for configuration in (rt.SMALL_CORE, SMALL_A3))


A3_DATA = replace(rr.three_venues(125), etf_flows=ETF, etf_market_holidays=CLOSURES, etf_input_sha256="e" * 64, shared_manifest_sha256="f" * 64)
A3_PLAN = small_a3_plan()


@pytest.fixture(scope="module")
def states():
    return te.a3_states(ETF, LAUNCHES, CLOSURES, tr.DECISION_INSTANTS)


@pytest.fixture(scope="module")
def executed():
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(tr, "etf_fund_launches", lambda frozen: LAUNCHES)  # the synthetic funds' launches
        return tr.execute_plan(A3_PLAN, A3_DATA, plan_id="a3_v1", ticket="RBT-104", code_commit=CODE)


def test_an_a3_plan_binds_the_etf_flows_and_runs_each_core_carrying_a3_on_its_states(executed, states):
    planned_bytes, files, completed = executed
    planned = json.loads(planned_bytes)
    assert planned["manifest"]["dataset"]["shared_manifest_sha256"] == "f" * 64
    assert "extended_manifest_sha256" not in planned["manifest"]["dataset"]
    assert [entry["status"] for entry in completed["entries"]] == [tr.COMPLETED] * len(A3_PLAN)
    multipliers = set()
    for planned_run in A3_PLAN:
        result = json.loads(files[planned_run.result_file])
        records = result["run"]["records"]
        if planned_run.configuration is SMALL_A3:
            assert result["run"]["strategy"]["addons"] == ["A3"]
            for record in records:
                assert te.A2_RECORD_FIELD not in record
                if record[te.A3_RECORD_FIELD] is not None:
                    expected = states[datetime.fromisoformat(record["instant"])]
                    assert record[te.A3_RECORD_FIELD] == expected.as_record() and record["multiplier"] == expected.as_record()["multiplier"]
                    multipliers.add(record["multiplier"])
        else:
            assert all(te.A3_RECORD_FIELD not in record for record in records) and "addons" not in result["run"]["strategy"]
    assert multipliers == {"1", "0.5"}  # A3 both cut and left the target over the synthetic span


def test_a3s_states_are_evaluated_once_per_plan_and_never_for_a_plan_without_a3(monkeypatch):
    calls = []
    real = te.a3_states
    monkeypatch.setattr(tr, "etf_fund_launches", lambda frozen: LAUNCHES)
    monkeypatch.setattr(te, "a3_states", lambda rows, launches, closures, instants: calls.append((len(rows), launches, closures)) or real(rows, launches, closures, instants))
    monkeypatch.setattr(te, "a2_states", lambda rows, instants: pytest.fail("an A3 plan reads no funding"))
    tr.execute_plan(small_a3_plan(("BITSTAMP",), ("base",)), A3_DATA, plan_id="a3_v1", ticket="RBT-104", code_commit=CODE)
    assert calls == [(len(ETF), LAUNCHES, CLOSURES)]
    tr.execute_plan(rt.small_plan(), A3_DATA, plan_id="dev_v1", ticket="RBT-104", code_commit=CODE)
    assert len(calls) == 1


def test_an_a3_result_passes_the_ledgers_structural_checks_and_a_tampered_one_does_not(executed):
    planned_bytes, files, _ = executed
    planned = json.loads(planned_bytes)
    entries = {entry["entry_id"]: entry for entry in planned["entries"]}
    for identifier in ("CORE_A3.BITSTAMP.base", "CORE.BITSTAMP.base"):
        assert tr._is_planned_result(json.loads(files[tr.result_file(identifier)]), entries[identifier], planned["manifest"], "a3_v1")
    a3 = json.loads(files[tr.result_file("CORE_A3.BITSTAMP.base")])
    entry = entries["CORE_A3.BITSTAMP.base"]

    def tampered(change):
        copy = json.loads(json.dumps(a3))
        change(copy)
        return copy

    def set_addons(names):
        def change(copy):
            for place in (copy["run_manifest"]["strategy"], copy["run"]["strategy"]):
                place["addons"] = names

        return change

    def rename(copy):
        evaluated = next(record for record in copy["run"]["records"] if record[te.A3_RECORD_FIELD] is not None)
        evaluated[te.A3_RECORD_FIELD]["observation_time"] = evaluated[te.A3_RECORD_FIELD].pop("observation_date")

    def as_a2(copy):
        for record in copy["run"]["records"]:
            record[te.A2_RECORD_FIELD] = record.pop(te.A3_RECORD_FIELD)

    for change in (set_addons(["A2"]), set_addons(["A2", "A3"]), rename, as_a2, lambda copy: copy["run"]["records"][0].pop(te.A3_RECORD_FIELD)):
        assert not tr._is_planned_result(tampered(change), entry, planned["manifest"], "a3_v1")


# --- the add-on report and the keep decision (policy V8 §9, spec §10) ------------------------------------------


@pytest.fixture(scope="module")
def a3_built(tmp_path_factory, executed):
    store = tmp_path_factory.mktemp("a3_built") / "store"
    planned_bytes, files, _ = executed
    directory = tr.plan_directory(store, "a3_v1")
    directory.mkdir(parents=True)
    (directory / tr.PLANNED_FILE).write_bytes(planned_bytes)
    for name, data in files.items():
        (directory / name).write_bytes(data)
    return store


@pytest.fixture
def a3_store(a3_built, tmp_path, monkeypatch):
    copy = tmp_path / "store"
    shutil.copytree(a3_built, copy)
    monkeypatch.setattr(tr, "a3_plan", lambda: A3_PLAN)
    return copy


def a3_report(store, **kwargs):
    report_bytes, index_bytes = tr.a3_report(store, "a3_v1", ticket="RBT-104", code_commit=CODE, **kwargs)
    return json.loads(report_bytes), json.loads(index_bytes), report_bytes


def test_the_comparison_span_starts_at_the_first_decision_with_a3_defined_and_fresh(executed, states):
    _, files, _ = executed
    result = json.loads(files[tr.result_file("CORE_A3.COINBASE.base")])
    start = tr.addon_comparison_start(result, tc.A3)
    assert start == utc(2020, 4, 9)
    assert states[start - DAY].reason == te.A3_INSUFFICIENT_HISTORY and states[start].reason is None
    assert states[start].history_count == 62 and states[start].observation_date == date(2020, 4, 7)
    assert start >= datetime.fromisoformat(result["run"]["trading_start"])


def test_a3_is_kept_only_when_its_calmar_is_higher_on_all_three_venues_at_base(executed, monkeypatch):
    _, files, _ = executed
    results = {run.entry_id: json.loads(files[run.result_file]) for run in A3_PLAN}
    values: dict = {}

    def fake(stored, first, last):
        return {"first_instant": first.isoformat(), "last_instant": last.isoformat(), "cagr": None, "maximum_drawdown": None, "calmar": values[stored.day_ends[-1].nav]}

    navs = {identifier: tr.stored_day_ends(result).day_ends[-1].nav for identifier, result in results.items()}
    assert len(set(navs.values())) == len(navs)
    monkeypatch.setattr(tr.metrics, "span_calmar", fake)

    def keep(a3_values, core_values):
        values.clear()
        for venue in tr.VENUE_IDS:
            for rung in ("base", "stress"):
                values[navs[f"CORE.{venue}.{rung}"]] = {"value": core_values[venue], "reason": None, "count": 1}
                values[navs[f"CORE_A3.{venue}.{rung}"]] = {"value": a3_values[venue], "reason": None if a3_values[venue] else "X", "count": 1}
        return tr.addon_keep(results, tc.A3)

    ones = {"BITSTAMP": "1", "COINBASE": "1", "BITFINEX": "1"}
    higher = keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": "2"}, ones)
    assert higher["decision"] == tr.KEPT and higher["addon"] == "A3" and higher["baseline"] == tr.A3_BASELINE
    assert [record["first_instant"] for record in higher["venues"]] == ["2020-04-09T00:00:00+00:00"] * 3 and "with_a3" in higher["venues"][0]
    assert keep({"BITSTAMP": "2", "COINBASE": "1", "BITFINEX": "2"}, ones)["decision"] == tr.NOT_KEPT  # a tie
    assert keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": "0.5"}, ones)["venues"][2]["reason"] == tr.NOT_HIGHER
    assert keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": None}, ones)["venues"][2]["reason"] == tr.CALMAR_UNDEFINED
    keep({"BITSTAMP": "2", "COINBASE": "2", "BITFINEX": "2"}, ones)
    assert tr.addon_keep({**results, "CORE_A3.BITFINEX.base": None}, tc.A3)["venues"][2]["reason"] == tr.NO_RESULT
    never = json.loads(json.dumps(results["CORE_A3.BITSTAMP.base"]))
    for record in never["run"]["records"]:
        if record[te.A3_RECORD_FIELD] is not None:
            record[te.A3_RECORD_FIELD]["reason"] = te.A3_INPUT_STALE
    assert tr.addon_keep({**results, "CORE_A3.BITSTAMP.base": never}, tc.A3)["venues"][0]["reason"] == tr.A3_NOT_DEFINED


def test_the_a3_report_carries_the_comparison_the_keep_decision_and_a_value_free_index(a3_store):
    report, index, report_bytes = a3_report(a3_store)
    assert report["report_version"] == tr.ADDON_REPORT_VERSION and report["addon"] == tr.A3_CONFIGURATION.spec()["addons"][0]
    assert report["identity"]["dataset"]["shared_manifest_sha256"] == "f" * 64
    assert report["counts"] == {"runs": len(A3_PLAN), tr.COMPLETED: len(A3_PLAN)}
    assert report["ledger"]["trial_count"] == 2  # the core and the core plus A3
    assert len(report["comparisons"]) == 3 * len(tr.COST_PROFILES) and report["keep"]["decision"] in (tr.KEPT, tr.NOT_KEPT)
    assert report["keep"]["venues"] == [record for record in report["comparisons"] if record["rung"] == "base"]
    assert report["keep"]["baseline"] == tr.A3_BASELINE
    a3_runs = [run for run in report["runs"] if run["config_id"] == "CORE_A3"]
    assert all(run["a3"]["evaluated"] > 0 and set(run["a3"]["multipliers"]) == {"0.5", "1"} for run in a3_runs)
    assert all("a3" not in run and "a2" not in run for run in report["runs"] if run["config_id"] == "CORE")
    assert (index["addon"], index["addon_spec_sha256"]) == ("A3", tr.A3_SPEC_SHA256)
    assert index["files"] == {tr.A3_REPORT_FILE: {"sha256": hashlib.sha256(report_bytes).hexdigest(), "size": len(report_bytes)}}
    assert "calmar" not in json.dumps(index) and "KEPT" not in json.dumps(index) and "zscore" not in json.dumps(index)
    assert a3_report(a3_store, snapshot=report["ledger"]["entries"])[2] == report_bytes


def test_each_add_on_report_takes_only_its_own_kind_of_plan(a3_store):
    rr.write_plan(a3_store, "dev_v1", rt.small_plan(), A3_DATA)
    with pytest.raises(tr.TrendRunnerRefused, match="is not A3's plan"):
        tr.a3_report(a3_store, "dev_v1", ticket="RBT-104", code_commit=CODE)
    with pytest.raises(tr.TrendRunnerRefused, match="is not A2's plan"):
        tr.a2_report(a3_store, "a3_v1", ticket="RBT-104", code_commit=CODE)
    assert tr.plan_kind_at(tr.plan_directory(a3_store, "a3_v1"), "a3_v1") == tr.A3_PLAN
    assert tr.report_file_of_kind(tr.A3_PLAN) == "a3_report.json" and tr.report_of_kind(tr.A3_PLAN) is tr.a3_report


# --- the command line: run, verify, report and verify-report of an A3 plan -------------------------------------


@pytest.fixture
def a3_world(tmp_path, monkeypatch):
    public, store = tmp_path / "public", tmp_path / "store"
    (public / tp.PUBLIC_DIRECTORY).mkdir(parents=True)
    (store / ".git").mkdir(parents=True)
    monkeypatch.setattr(build, "PUBLIC_REPOSITORY", public)
    monkeypatch.setattr(build, "code_commit", lambda repository: CODE)
    monkeypatch.setattr(tr, "load_frozen_venue_bars", lambda store_: A3_DATA)
    monkeypatch.setattr(tr, "etf_fund_launches", lambda frozen: LAUNCHES)
    monkeypatch.setattr(tr, "a3_plan", lambda: A3_PLAN)
    monkeypatch.setattr(tr, "development_plan", lambda: rt.small_plan())
    return SimpleNamespace(public=public, store=store)


def a3_command(world, *args):
    lines: list[str] = []
    status = tr.main([*args, "--store", str(world.store), "--plan-id", "a3_v1", "--ticket", "RBT-104"], out=lines.append)
    return status, lines


def test_an_a3_plan_refuses_to_run_without_its_approved_spec_and_writes_nothing(a3_world):
    status, lines = a3_command(a3_world, "run", "--plan-kind", "A3")
    assert status == 2 and "SPEC_REFUSED" in lines[-1]
    assert not (a3_world.store / tr.PRIVATE_LAYOUT).exists() and list((a3_world.public / tp.PUBLIC_DIRECTORY).iterdir()) == []


def test_an_a3_plan_runs_verifies_and_reports_from_the_command_line(a3_world):
    spec = a3_world.public / tr.A3_SPEC_PATH
    spec.parent.mkdir(parents=True)
    spec.write_bytes((REPOSITORY / tr.A3_SPEC_PATH).read_bytes())
    status, lines = a3_command(a3_world, "run", "--plan-kind", "A3")
    assert status == 0, lines
    assert lines[0] == f"plan a3_v1: {len(A3_PLAN)} entries written to the ledger before any run"
    status, lines = a3_command(a3_world, "verify")
    assert (status, lines[-1]) == (0, f"plan a3_v1: reproduced byte for byte ({3 * len(A3_PLAN) + 3} files)")
    status, lines = a3_command(a3_world, "report")
    assert (status, lines[-1]) == (0, "plan a3_v1: a3_report.json (private) and a3_v1_report_index.json (public) written")
    status, lines = a3_command(a3_world, "verify-report")
    assert (status, lines[-1]) == (0, "plan a3_v1: report reproduced byte for byte")
    spec.write_bytes(spec.read_bytes() + b"\n")
    status, lines = a3_command(a3_world, "verify")
    assert status == 2 and "SPEC_REFUSED" in lines[-1]
