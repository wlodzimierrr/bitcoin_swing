"""RBT-102: the ``swing_v2.0`` target-exposure replay engine (Rulebook v2.0 §3-§13, §17, §19), by hand.

Every test is synthetic: hand-built hourly bars of one venue. No real-data value
is read or computed, and the holdout guard stays shut.
"""

from __future__ import annotations

import ast
import random
from dataclasses import replace
from datetime import date
from decimal import Decimal, localcontext
from pathlib import Path

import pytest

from btc_predictor.portfolio.account import ExecutionCosts
from btc_predictor.research_backtest import replay_inputs
from btc_predictor.research_backtest import trend_core as tc
from btc_predictor.research_backtest import trend_engine as te
from btc_predictor.research_backtest.replay_inputs import DATA_WINDOW, HOLDOUT_WINDOW, PROHIBITED_WINDOW, RESERVE_WINDOW, ReplayInputRefused
from btc_predictor.tests.rbt102_trend_fixtures import COINBASE, DAY, HOUR, D, costs_profile, hourly_bar, hourly_series, midnight, utc

SMALL = tc.TrendCoreParameters(ladder=(2, 4), sigma_star=D("0.50"), volatility_window=2)
FREE = costs_profile()
TRADING_START = utc(2020, 1, 6)  # SMALL: four bars precede day 4's, and days 2-4 form two returns
B1, B2 = tc.Strategy(tc.B1), tc.Strategy(tc.B2)


def run(bars, strategy=tc.CORE_STRATEGY, profile=FREE, parameters=SMALL, window=DATA_WINDOW):
    return te.run_trend_backtest(bars, strategy=strategy, cost_profile=profile, parameters=parameters, window=window)


def record(result, instant):
    return result.records[(instant - result.first_instant) // DAY]


def fills_by_instant(result):
    return {fill.decision_instant: fill for fill in result.fills}


# --- the clock (§4, §12, §13, §17) ---------------------------------------------------------------------------


def test_every_calendar_instant_from_the_window_start_to_its_end_gets_exactly_one_record():
    result = run(hourly_series([100] * 10))
    assert len(result.records) == len(result.day_ends) == 2192
    assert (result.first_instant, result.last_instant) == (utc(2020, 1, 2), utc(2026, 1, 1))
    instants = [entry["instant"] for entry in result.records]
    assert instants == [point.instant.isoformat() for point in result.day_ends]
    assert all(set(entry) == set(te.RECORD_FIELDS) and entry["outcome"] in tc.DECISION_OUTCOMES for entry in result.records)
    outcomes = [entry["outcome"] for entry in result.records]
    assert outcomes[:4] == [tc.WARM_UP] * 4 and outcomes[4:10] == [tc.HOLD_WITHIN_BAND] * 6
    assert set(outcomes[10:]) == {tc.NO_DECISION_INCOMPLETE_DAY}  # no bars after day 9


def test_warm_up_lasts_until_every_sub_rule_and_the_volatility_are_defined():
    assert run(hourly_series([100] * 10)).trading_start == TRADING_START
    # a missing hour on day 2 makes it incomplete: no decision, no return across it, and L = 4 needs one more bar
    gapped = run(hourly_series([100] * 10, missing_hours=[utc(2020, 1, 3, 7)]))
    assert record(gapped, utc(2020, 1, 4))["outcome"] == tc.NO_DECISION_INCOMPLETE_DAY
    assert gapped.trading_start == utc(2020, 1, 7)
    assert record(gapped, utc(2020, 1, 6))["outcome"] == tc.WARM_UP
    assert record(gapped, utc(2020, 1, 6))["returns_formed"] == 2  # days 4/3 and 1/0; not 3/1


def test_an_incomplete_day_keeps_the_states_and_the_holding_and_still_marks_the_day():
    bars = hourly_series([100, 100, 100, 100, 100, 110, 120, 130], missing_hours=[utc(2020, 1, 7, 12)])
    result = run(bars, B1)
    incomplete = record(result, utc(2020, 1, 8))
    assert incomplete["outcome"] == tc.NO_DECISION_INCOMPLETE_DAY
    assert incomplete["latest_bar_date"] == "2020-01-06"
    before, after = record(result, utc(2020, 1, 7)), record(result, utc(2020, 1, 9))
    # review F4: the record carries the state §12 keeps, the last evaluation's, and no sub-rule changes at it
    carried = ("latest_bar_date", "close", "share", "returns_formed", "volatility", "scale")
    assert [incomplete[field] for field in carried] == [before[field] for field in carried]
    assert incomplete["sub_rules"] == [{**rule, "changed": False} for rule in before["sub_rules"]]
    assert all(rule["changed"] for rule in before["sub_rules"])  # both entered at 01-07: not a change at 01-08
    assert incomplete["volatility"] is not None and incomplete["returns_formed"] == 2
    no_decision = ("nav", "exposure", "multiplier", "target", "delta", "fill")
    assert [incomplete[field] for field in no_decision] == [None] * 6 and incomplete["triggers"] == []
    assert [rule["state"] for rule in before["sub_rules"]] == [tc.IN, tc.IN]
    # 01-08 over 01-06 spans the gap: the latest two returns formed are still 01-06/01-05 and 01-05/01-04
    assert after["latest_bar_date"] == "2020-01-08" and after["returns_formed"] == 2 and after["volatility"] == before["volatility"]
    point = result.day_end_at(utc(2020, 1, 8))
    assert (point.complete, point.close, point.quantity) == (False, D(120), D(1000))
    # before any evaluation there is no state to carry: everything stays null
    first = run(hourly_series([100] * 10, missing_hours=[utc(2020, 1, 1, 5)]), B1).records[0]
    assert first["outcome"] == tc.NO_DECISION_INCOMPLETE_DAY
    assert [first[field] for field in (*carried, "sub_rules", *no_decision)] == [None] * 13


# --- §10 fills, costs and carry ---------------------------------------------------------------------------------


def test_a_buy_fills_at_the_next_bars_open_moved_by_slippage_and_reduced_to_the_cash():
    profile = costs_profile(fee_bps="10", slippage_bps="5")
    result = run(hourly_series([100] * 10), B1, profile)
    entry = record(result, TRADING_START)
    assert (entry["outcome"], entry["triggers"], entry["delta"], entry["target"]) == (tc.ORDER, [tc.FIRST_ORDER], "1000", "1")
    fill = result.fills[0]
    assert (fill.bar_start, fill.reference_price, fill.price, fill.side) == (TRADING_START, D(100), D("100.05"), "buy")
    assert fill.outcome == te.BUY_REDUCED_BY_CASH and fill.quantity < fill.requested == D(1000)
    with localcontext(tc.NUMERIC_CONTEXT):
        assert fill.notional == fill.quantity * D("100.05") and fill.fee == fill.notional * D("0.001")
        assert D(0) <= D(100000) - (fill.notional + fill.fee) < D("1e-20")
        assert fill.cash_after == D(100000) - (fill.notional + fill.fee)
    assert entry["fill"] == fill.as_record() and len(result.fills) == 1  # B1: no order after its fill


def test_a_sell_fills_lower_by_slippage_and_pays_its_fee_from_the_proceeds():
    profile = costs_profile(fee_bps="10", slippage_bps="5")
    bars = hourly_series([100, 100, 100, 100, 100, 100, 100, 100], opens={7: 90})
    replay = te._Replay(tc.CORE_STRATEGY, SMALL, profile, DATA_WINDOW, utc(2026, 1, 1))
    replay.quantity, replay.cash = D(10), D(0)
    replay.records = [dict.fromkeys(te.RECORD_FIELDS)]
    replay.pending = {"instant": utc(2020, 1, 8), "delta": D(-4), "record": 0}
    replay.on_bar(bars[7 * 24])
    fill = replay.fills[0]
    assert (fill.side, fill.price, fill.quantity, fill.outcome) == ("sell", D("89.955"), D(4), te.FILLED)
    assert (fill.notional, fill.fee, replay.cash, replay.quantity) == (D("359.820"), D("0.359820"), D("359.460180"), D(6))
    assert (fill.nav_before, fill.nav_after) == (D("899.550"), D("899.190180"))


def test_carry_accrues_hourly_on_the_quantity_held_entering_each_bar_and_before_a_fill():
    # B3 at 0.5 buys 500 at 100 on 01-06 00:00; day 5 then closes at 60; carry 240 bps a day is 10 bps an hour
    profile = costs_profile(funding_bps="240")
    bars = hourly_series([100, 100, 100, 100, 100, 60, 60, 60])
    result = run(bars, tc.Strategy(tc.B3, D("0.5")), profile)
    first, second = result.fills
    assert (first.quantity, first.carry_since_record, first.cash_after) == (D(500), D(0), D(50000))  # no carry before it existed
    day = result.day_end_at(utc(2020, 1, 7))
    assert (day.carry, day.cash, day.nav) == (D(690), D(49310), D(79310))  # 23 hours × 500 × 60 × 0.001
    assert day.exposure == D(30000) / D(79310)
    band = record(result, utc(2020, 1, 7))
    assert band["triggers"] == [tc.BAND_TRIGGER]
    with localcontext(tc.NUMERIC_CONTEXT):
        delta = D("0.5") * D(79310) / D(60) - D(500)
    assert band["delta"] == replay_inputs.canonical_decimal(delta)
    # on the fill bar the carry on the 500 held comes first, so the buy's cash is cash after it
    assert (second.carry_since_record, second.cash_before, second.quantity) == (D(30), D(49280), delta)
    assert second.cash_after == D(49280) - delta * D(60)


def test_carry_is_zero_on_a_rung_without_it():
    result = run(hourly_series([100] * 10), B1, costs_profile(funding_bps="0"))
    assert all(point.carry == 0 for point in result.day_ends)


def test_an_order_with_no_bar_before_the_next_decision_lapses_and_the_next_decision_decides_afresh():
    missing = [utc(2020, 1, 6, hour) for hour in range(24)]
    result = run(hourly_series([100] * 10, missing_hours=missing), B1)
    assert record(result, TRADING_START)["fill"] == {"outcome": te.LAPSED_NO_BAR, "decision_instant": TRADING_START.isoformat()}
    assert record(result, utc(2020, 1, 7))["outcome"] == tc.NO_DECISION_INCOMPLETE_DAY
    again = record(result, utc(2020, 1, 8))
    assert again["triggers"] == [tc.FIRST_ORDER] and again["fill"]["outcome"] == te.FILLED
    assert result.fills[0].bar_start == utc(2020, 1, 8)


def test_an_order_fills_on_the_first_bar_present_after_the_decision():
    missing = [utc(2020, 1, 6, hour) for hour in range(3)]
    result = run(hourly_series([100] * 10, opens={5: 95}, missing_hours=missing), B1)
    assert (result.fills[0].bar_start, result.fills[0].reference_price) == (utc(2020, 1, 6, 3), D(100))


def test_a_buy_without_positive_cash_is_skipped():
    bars = hourly_series([100] * 8)
    replay = te._Replay(tc.CORE_STRATEGY, SMALL, FREE, DATA_WINDOW, utc(2026, 1, 1))
    replay.quantity, replay.cash = D(5), D(0)
    replay.records = [dict.fromkeys(te.RECORD_FIELDS)]
    replay.pending = {"instant": utc(2020, 1, 8), "delta": D(1), "record": 0}
    replay.on_bar(bars[7 * 24])
    fill = replay.fills[0]
    assert (fill.outcome, fill.quantity, fill.notional, fill.fee) == (te.BUY_SKIPPED_NO_CASH, D(0), D(0), D(0))
    assert (replay.quantity, replay.cash, replay.filled) == (D(5), D(0), False)


def test_carry_can_take_cash_negative_and_the_nav_stop_then_sells_everything_for_good():
    # carry of 10% of the holding an hour (2.4 a day): B1's 1,000 at 100 costs 10,000 an hour
    profile = costs_profile(funding_bps="24000")
    result = run(hourly_series([100] * 12), B1, profile)
    day = result.day_end_at(utc(2020, 1, 7))
    assert (day.cash, day.nav, day.exposure) == (D(-230000), D(-130000), None)
    stop = record(result, utc(2020, 1, 7))
    assert (stop["nav_stop"], stop["target"], stop["triggers"], stop["delta"], stop["exposure"]) == (True, "0", [tc.ZERO_TARGET], "-1000", None)
    sold = result.fills[1]
    assert (sold.carry_since_record, sold.quantity_after, sold.cash_after) == (D(10000), D(0), D(-140000))
    later = [entry for entry in result.records if entry["instant"] > utc(2020, 1, 7).isoformat() and entry["outcome"] != tc.NO_DECISION_INCOMPLETE_DAY]
    assert later and all(entry["nav_stop"] and entry["outcome"] == tc.HOLD_WITHIN_BAND for entry in later)
    assert len(result.fills) == 2 and result.nav_stop and result.final_cash == D(-140000)


def test_the_stop_is_checked_at_decisions_only():
    # B1 holds 1,000 at 100 from 01-06 00:00; carry is 0.5% of the holding an hour (1,200 bps a day), 500 an hour.
    # Days 01-06 .. 01-14 each lack their 23:00 hour, so none has a decision; their carry takes NAV below zero. Day
    # 01-15 closes at 200, so NAV is positive again at its decision, and the stop never comes into force.
    profile = costs_profile(funding_bps="1200")
    closes = [100] * 14 + [200, 200]
    bars = hourly_series(closes, missing_hours=[utc(2020, 1, day, 23) for day in range(6, 15)])
    result = run(bars, B1, profile)
    below = [point for point in result.day_ends if point.nav <= 0]
    assert below and all(not point.complete for point in below)
    assert result.day_end_at(utc(2020, 1, 15)).nav == D(-3000)  # 206 hours × 500 = 103,000 of carry
    decided = record(result, utc(2020, 1, 16))
    assert decided["outcome"] == tc.HOLD_WITHIN_BAND and decided["nav"] == "73500" and not decided["nav_stop"]
    assert not any(entry["nav_stop"] for entry in result.records) and len(result.fills) == 1


# --- §4, §10 the window ---------------------------------------------------------------------------------------


def test_an_order_at_the_window_end_is_never_filled_and_reads_no_2026_bar():
    bars = hourly_series([100] * 5, start=date(2025, 12, 27))
    result = run(bars, B1)
    assert result.trading_start == utc(2026, 1, 1)
    last = result.records[-1]
    assert (last["instant"], last["day"], last["outcome"]) == ("2026-01-01T00:00:00+00:00", "2025-12-31", tc.ORDER)
    assert last["fill"] == {"outcome": te.NOT_FILLED_WINDOW_END, "decision_instant": "2026-01-01T00:00:00+00:00"}
    assert result.fills == () and result.day_ends[-1].close == D(100) and result.day_ends[-1].instant == utc(2026, 1, 1)


def test_no_bar_outside_the_data_window_is_accepted():
    bars = hourly_series([100] * 5, start=date(2025, 12, 27))
    for outside in (hourly_bar(utc(2026, 1, 1), D(100), D(100)), hourly_bar(utc(2019, 12, 31, 23), D(100), D(100))):
        with pytest.raises(te.TrendEngineRefused, match="WINDOW_REFUSED"):
            run([*bars, outside], B1)


def test_the_holdout_stays_shut_and_the_prohibited_and_reserve_windows_refuse(monkeypatch):
    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", False)  # the shut guard, as before RBT-106 lifted it
    bars = hourly_series([100] * 5)
    for window, code in ((HOLDOUT_WINDOW, "HOLDOUT_WINDOW_NOT_AUTHORIZED"), (PROHIBITED_WINDOW, "PROHIBITED_WINDOW_REFUSED"), (RESERVE_WINDOW, "RESERVE_WINDOW_REFUSED")):
        with pytest.raises(ReplayInputRefused, match=code):
            run(bars, B1, window=window)


def test_the_series_must_be_one_venues_replay_bars():
    bars = hourly_series([100] * 6)
    cases = [
        [*bars, hourly_bar(utc(2020, 1, 7), D(100), D(100), COINBASE)],
        [*bars, replace(bars[-1])],
        [*bars[:-1], replace(bars[-1], ingested_at=bars[-1].ingested_at + HOUR)],
        [*bars[:-1], replace(bars[-1], timeframe="1d")],
        [*bars[:-1], replace(bars[-1], low=D(200))],
        [],
    ]
    for case in cases:
        with pytest.raises(te.TrendEngineRefused, match="BAR_REFUSED|VENUE_REFUSED"):
            run(case, B1)


# --- §11 day-end NAV ------------------------------------------------------------------------------------------


def test_day_end_nav_uses_the_last_hourly_close_at_or_before_the_instant():
    bars = hourly_series([100] * 7)
    bars = [bar for bar in bars if bar.timestamp != utc(2020, 1, 7, 23)]
    bars.append(hourly_bar(utc(2020, 1, 7, 22), D(100), D(130)))
    bars = [bar for bar in bars if not (bar.timestamp == utc(2020, 1, 7, 22) and bar.close == D(100))]
    result = run(bars, B1)
    point = result.day_end_at(utc(2020, 1, 8))
    assert (point.complete, point.close, point.nav) == (False, D(130), D(0) + D(1000) * D(130))
    assert point.exposure == D(1)


# --- §19 the benchmarks share the clock and the trading start ----------------------------------------------------


def test_every_strategy_starts_trading_at_the_same_mechanical_start():
    bars = hourly_series([100, 100, 100, 100, 100, 110, 120, 90, 95, 100])
    starts = {run(bars, strategy).trading_start for strategy in (tc.CORE_STRATEGY, B1, B2, tc.Strategy(tc.B3, D("0.4")))}
    assert starts == {TRADING_START}


def test_the_core_follows_its_triggers_through_a_trend():
    closes = [100, 100, 100, 100, 100, 110, 121, 121, 80, 80, 80, 80]
    result = run(hourly_series(closes), tc.CORE_STRATEGY)
    enter = record(result, utc(2020, 1, 7))  # day 5 closes 110 > 100: both sub-rules enter
    assert enter["share"] == "1" and set(enter["triggers"]) == {tc.STATE_CHANGE, tc.BAND_TRIGGER}
    with localcontext(tc.NUMERIC_CONTEXT):
        sigma = D(365).sqrt() * D("1.1").ln() / D(2).sqrt()  # returns ln 1.1 and 0
        target = D("0.50") / sigma
    assert enter["volatility"] == replay_inputs.canonical_decimal(sigma) and enter["target"] == replay_inputs.canonical_decimal(target)
    leave = record(result, utc(2020, 1, 10))  # day 8 closes 80 < every exit channel: target 0
    assert leave["share"] == "0" and tc.ZERO_TARGET in leave["triggers"] and leave["fill"]["outcome"] == te.FILLED
    assert result.final_quantity == 0


def test_b2_rebalances_only_when_the_band_is_reached():
    closes = [100, 100, 100, 100, 100, 110, 121, 121, 80, 80, 80, 80]
    result = run(hourly_series(closes), B2)
    triggers = [entry["triggers"] for entry in result.records if entry["outcome"] == tc.ORDER]
    assert triggers[0] == [tc.FIRST_ORDER] and all(found == [tc.BAND_TRIGGER] for found in triggers[1:])
    assert all(tc.STATE_CHANGE not in entry["triggers"] for entry in result.records)


# --- point in time (RBT-102 criterion) -------------------------------------------------------------------------


GAPPED = hourly_series(
    [100, 103, 99, 104, 108, 111, 107, 115, 112, 120, 118, 125, 90, 95, 97],
    missing_hours=[utc(2020, 1, 4, 5), utc(2020, 1, 10, 0), utc(2020, 1, 10, 1), utc(2020, 1, 12, 23)],
)


def test_each_decision_reads_exactly_the_daily_series_btc040_derives_at_its_instant(monkeypatch):
    seen = {}
    original = tc.evaluate_signal

    def spy(daily_bars, *, instant, previous, parameters):
        seen[instant] = tuple(daily_bars)
        return original(daily_bars, instant=instant, previous=previous, parameters=parameters)

    monkeypatch.setattr(tc, "evaluate_signal", spy)
    run(GAPPED, tc.CORE_STRATEGY)
    assert len(seen) == 12
    for instant, series in seen.items():
        expected = replay_inputs.replay_market_bars_at(GAPPED, decision_at=instant, window=DATA_WINDOW, timeframes=("1d",))
        assert series == expected, instant
        assert all(bar.ingested_at <= instant and bar.timestamp + DAY <= instant for bar in series)


def test_no_decision_changes_when_every_later_bar_is_removed():
    full = run(GAPPED, tc.CORE_STRATEGY)
    assert all(fill.decision_instant <= fill.bar_start < fill.decision_instant + DAY for fill in full.fills) and full.fills
    for cut in [utc(2020, 1, 2) + DAY * index for index in range(16)]:
        truncated = run([bar for bar in GAPPED if bar.timestamp < cut], tc.CORE_STRATEGY)
        index = (cut - full.first_instant) // DAY
        assert truncated.records[:index] == full.records[:index], cut
        assert {**truncated.records[index], "fill": None} == {**full.records[index], "fill": None}, cut
        assert truncated.day_ends[: index + 1] == full.day_ends[: index + 1], cut


# --- determinism and reuse --------------------------------------------------------------------------------------


def test_input_order_does_not_change_a_single_byte():
    shuffled = list(GAPPED)
    random.Random(8675309).shuffle(shuffled)
    first = te.run_trend_backtest(GAPPED, strategy=B2, cost_profile=costs_profile(fee_bps="10", slippage_bps="5", funding_bps="15"), parameters=SMALL)
    again = te.run_trend_backtest(shuffled, strategy=B2, cost_profile=costs_profile(fee_bps="10", slippage_bps="5", funding_bps="15"), parameters=SMALL)
    assert replay_inputs.canonical_json_bytes(first.as_record()) == replay_inputs.canonical_json_bytes(again.as_record())


def test_prices_fees_carry_and_daily_bars_come_from_their_owners(monkeypatch):
    calls = {"fill_price": 0, "fee": 0, "funding": 0, "daily": 0, "btc040": 0}

    def counting(name, original):
        def wrapper(*args, **kwargs):
            calls[name] += 1
            return original(*args, **kwargs)

        return wrapper

    for name in ("fill_price", "fee", "funding"):
        monkeypatch.setattr(ExecutionCosts, name, counting(name, getattr(ExecutionCosts, name)))
    monkeypatch.setattr(te, "replay_market_bars_at", counting("daily", te.replay_market_bars_at))
    monkeypatch.setattr(replay_inputs, "build_canonical_market_bars", counting("btc040", replay_inputs.build_canonical_market_bars))
    result = run(hourly_series([100] * 10), B1, costs_profile(fee_bps="10", slippage_bps="5", funding_bps="24"))
    assert calls["fill_price"] == len(result.fills) == 1 and calls["fee"] >= 2
    assert calls["funding"] == 5 * 24 - 1  # every hour held after the fill bar, days 5-9
    assert calls["daily"] == calls["btc040"] == 10  # each day once, with its decision instant as the cutoff


def test_the_engine_duplicates_no_cost_formula():
    source = Path(te.__file__).read_text()
    tree = ast.parse(source)
    names = {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)} | {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    assert {"fee_bps", "slippage_bps", "BASIS_POINT", "build_canonical_market_bars"}.isdisjoint(names)
    assert {"fill_price", "fee", "funding", "replay_market_bars_at"} <= names


def test_the_engine_runs_under_its_fixed_numeric_context_whatever_the_callers():
    from decimal import ROUND_DOWN, Context

    profile = costs_profile(fee_bps="10", slippage_bps="5", funding_bps="15")
    expected = replay_inputs.canonical_json_bytes(run(GAPPED, B2, profile).as_record())
    with localcontext(Context(prec=7, rounding=ROUND_DOWN)):
        again = replay_inputs.canonical_json_bytes(run(GAPPED, B2, profile).as_record())
    assert again == expected
    assert te.HOUR_DAYS == Decimal(1) / Decimal(24) and Decimal("0.04166666666666666666666666667") == te.HOUR_DAYS
    assert midnight(date(2020, 1, 1)) == DATA_WINDOW.start


def test_a_finished_runs_record_and_its_fills_navs_never_use_the_callers_context():
    """Review F3: one run, already computed, serializes to the same bytes under any caller context. The BTC-181
    profile's record computes its round-trip cost, and a fill's NAVs are sums of products."""

    from decimal import ROUND_DOWN, Context

    profile = costs_profile(fee_bps="10", slippage_bps="5", funding_bps="15")
    runs = (run(GAPPED, B2, profile), run(hourly_series([100] * 10), tc.Strategy(tc.B3, D("1E-7")), profile))
    expected = [replay_inputs.canonical_json_bytes(result.as_record()) for result in runs]
    navs = [(fill.nav_before, fill.nav_after) for result in runs for fill in result.fills]
    assert navs and runs[1].as_record()["strategy"]["constant_target"] == "1E-7"
    for narrow in (Context(prec=1, rounding=ROUND_DOWN, capitals=0), Context(prec=3, rounding=ROUND_DOWN)):
        with localcontext(narrow):
            assert [replay_inputs.canonical_json_bytes(result.as_record()) for result in runs] == expected
            assert [(fill.nav_before, fill.nav_after) for result in runs for fill in result.fills] == navs


# --- mutation-testing kills (RBT-102 criterion): edges the hand fixtures above did not reach ------------------------


def replay_at(cash, quantity="0", profile=FREE, last_close=None):
    replay = te._Replay(tc.CORE_STRATEGY, SMALL, profile, DATA_WINDOW, utc(2026, 1, 1))
    replay.cash, replay.quantity, replay.last_close = D(cash), D(quantity), None if last_close is None else D(last_close)
    replay.records = [dict.fromkeys(te.RECORD_FIELDS)]
    return replay


def test_every_engine_record_is_immutable():
    import dataclasses

    result = run(hourly_series([100] * 10), B1)
    for record_ in (result.fills[0], result.day_ends[0], result):
        field = dataclasses.fields(record_)[0].name
        with pytest.raises(dataclasses.FrozenInstanceError):
            setattr(record_, field, getattr(record_, field))


def test_a_day_end_is_found_only_at_a_decision_instant_of_the_run():
    result = run(hourly_series([100] * 3))
    assert result.day_end_at(result.first_instant).instant == utc(2020, 1, 2)
    assert result.day_end_at(result.last_instant).day == date(2025, 12, 31)
    for instant in (result.first_instant - DAY, result.last_instant + DAY, result.first_instant + HOUR):
        with pytest.raises(te.TrendEngineRefused, match="SPAN_REFUSED"):
            result.day_end_at(instant)


def test_a_bar_of_no_policy_venue_and_a_daily_bar_are_refused_by_name():
    bars = hourly_series([100] * 3)
    stranger = replace(bars[-1], timestamp=utc(2020, 1, 4), ingested_at=utc(2020, 1, 4, 1), exchange="kraken", provider="kraken")
    with pytest.raises(te.TrendEngineRefused, match="VENUE_REFUSED"):
        run([*bars, stranger], B1)
    with pytest.raises(te.TrendEngineRefused, match="a run replays the venue's persisted 1h OhlcvBar series"):
        run([*bars[:-1], replace(bars[-1], timeframe="1d")], B1)


def test_a_single_bar_is_a_series_and_its_close_marks_the_day():
    bar = hourly_bar(utc(2020, 1, 1, 5), D(100), D(123))
    result = run([bar], B1)
    assert {entry["outcome"] for entry in result.records} == {tc.NO_DECISION_INCOMPLETE_DAY}
    assert (result.day_ends[0].close, result.day_ends[0].complete, result.day_ends[-1].close) == (D(123), False, D(123))


def test_a_fractional_holding_pays_carry_and_is_marked():
    profile = costs_profile(funding_bps="1")  # 1 bp a day
    result = run(hourly_series([100] * 8), tc.Strategy(tc.B3, D("0.0005")), profile)  # q* = 0.0005 × 100,000 / 100 = 0.5
    assert result.fills[0].quantity == D("0.5")
    point = result.day_end_at(utc(2020, 1, 7))
    with localcontext(tc.NUMERIC_CONTEXT):
        hourly = profile.costs.funding(D("0.5") * D(100), days=te.HOUR_DAYS)
        cash, carried = D(100000) - D(50), D(0)
        for _ in range(23):  # charged hour by hour, as the engine charges it
            cash -= hourly
            carried += hourly
        assert hourly > 0 and (point.carry, point.cash) == (carried, cash)
        assert (point.nav, point.exposure, point.day) == (cash + D(50), D(50) / (cash + D(50)), date(2020, 1, 6))


def test_a_buy_with_cash_below_one_is_reduced_not_skipped():
    replay = replay_at("0.5")
    replay.pending = {"instant": utc(2020, 1, 8), "delta": D(1), "record": 0}
    replay.on_bar(hourly_bar(utc(2020, 1, 8), D(100), D(100)))
    fill = replay.fills[0]
    assert (fill.outcome, fill.quantity) == (te.BUY_REDUCED_BY_CASH, D("0.005"))


def test_a_reduced_buy_steps_its_estimate_down_until_it_fits_within_cash():
    profile = costs_profile(fee_bps="10")
    replay = replay_at("99999.97", profile=profile)
    with localcontext(tc.NUMERIC_CONTEXT):
        estimate = D("99999.97") / (D(13) + profile.costs.fee(D(13)))
        assert estimate * D(13) + profile.costs.fee(estimate * D(13)) > D("99999.97")  # the first estimate does not fit
        replay.pending = {"instant": utc(2020, 1, 8), "delta": D(10**6), "record": 0}
        replay.on_bar(hourly_bar(utc(2020, 1, 8), D(13), D(13)))
        fill = replay.fills[0]
        assert fill.outcome == te.BUY_REDUCED_BY_CASH and fill.quantity < estimate
        assert fill.notional + fill.fee <= D("99999.97") and replay.cash >= 0


def test_day_end_exposure_is_undefined_only_at_a_non_positive_nav():
    for cash, quantity, close, exposure in (("0", "0", None, None), ("0.5", "0", None, D(0)), ("-1", "0.5", "1", None), ("1", "0.5", "1", D("0.5") / D("1.5"))):
        replay = replay_at(cash, quantity, last_close=close)
        replay.mark_day(utc(2020, 1, 8), True)
        point = replay.day_ends[0]
        assert point.exposure == exposure and point.day == date(2020, 1, 7), (cash, quantity)


def test_a_run_takes_only_a_strategy_parameters_and_a_resolved_cost_profile():
    bars = hourly_series([100] * 3)
    for kwargs in (dict(strategy="CORE"), dict(parameters=(2, 4)), dict(cost_profile=None), dict(cost_profile="base")):
        arguments = dict(strategy=B1, cost_profile=FREE, parameters=SMALL, window=DATA_WINDOW) | kwargs
        with pytest.raises(te.TrendEngineRefused, match="RUN_REFUSED"):
            te.run_trend_backtest(bars, **arguments)
