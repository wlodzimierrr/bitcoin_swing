"""RBT-102: the ``swing_v2.0`` decision owner (Rulebook v2.0 §5-§9, §11, §19), on hand-computed fixtures.

Every test is synthetic. No real-data value is read or computed.
"""

from __future__ import annotations

import ast
from dataclasses import replace
from decimal import ROUND_UP, Context, Decimal, localcontext
from pathlib import Path

import pytest

from btc_predictor.data.ohlcv import OhlcvBar
from btc_predictor.research_backtest import trend_core as tc
from btc_predictor.tests.rbt102_trend_fixtures import COINBASE, DAY, D, START, daily_bar, daily_series, hourly_bar, midnight

SMALL = tc.TrendCoreParameters(ladder=(2, 4), sigma_star=D("0.50"), volatility_window=2)


def instant_after(bars):
    return bars[-1].timestamp + DAY


def signal(closes, *, previous=None, parameters=SMALL, missing=()):
    bars = daily_series(closes, missing=missing)
    return tc.evaluate_signal(bars, instant=instant_after(bars), previous=previous, parameters=parameters)


def rules(*states):
    return tuple(tc.SubRule(lookback, True, state, None, None, False) for lookback, state in zip(SMALL.ladder, states))


# --- §5 sub-rules -----------------------------------------------------------------------------------------------


def test_a_sub_rule_is_out_and_undefined_until_l_bars_precede_the_latest():
    result = signal([10, 11])  # one bar precedes the latest: L = 2 is not yet defined
    assert [(rule.defined, rule.state, rule.entry_channel) for rule in result.sub_rules] == [(False, tc.OUT, None), (False, tc.OUT, None)]
    assert result.share is None and not result.defined


def test_the_first_evaluation_can_enter_and_counts_as_a_state_change():
    result = signal([10, 11, 12])  # k = 2: L = 2 defined, H = max(10, 11) = 11 < 12
    first = result.sub_rules[0]
    assert (first.defined, first.state, first.entry_channel, first.exit_channel, first.changed) == (True, tc.IN, D(11), D(11), True)
    assert result.sub_rules[1].defined is False and result.changed


def test_entry_is_strict_a_close_equal_to_the_entry_channel_changes_nothing():
    assert signal([10, 12, 12]).sub_rules[0].state == tc.OUT  # H = 12 = c_k
    assert signal([10, 12, D("12.01")]).sub_rules[0].state == tc.IN


def test_exit_is_strict_a_close_equal_to_the_exit_channel_changes_nothing():
    previous = rules(tc.IN, tc.OUT)
    held = signal([10, 12, 12], previous=previous)  # X_2 = min(c_{k-1}) = 12 = c_k
    assert (held.sub_rules[0].state, held.sub_rules[0].changed) == (tc.IN, False)
    left = signal([10, 12, D("11.99")], previous=previous)
    assert (left.sub_rules[0].state, left.sub_rules[0].changed) == (tc.OUT, True)


def test_the_latest_bar_is_never_part_of_its_own_channel():
    result = signal([10, 11, 20, 30, 5])  # k = 4: H_4 = max(10, 11, 20, 30), X_4 = min(20, 30); c_k = 5 is in neither
    assert (result.sub_rules[1].entry_channel, result.sub_rules[1].exit_channel) == (D(30), D(20))
    assert (result.sub_rules[0].entry_channel, result.sub_rules[0].exit_channel) == (D(30), D(30))


def test_a_state_persists_between_its_entry_and_its_exit():
    previous = rules(tc.IN, tc.IN)
    result = signal([10, 20, 15, 16, 17], previous=previous)  # c_k = 17: X_2 = 16, X_4 = min(15, 16) = 15
    assert [(rule.state, rule.changed) for rule in result.sub_rules] == [(tc.IN, False), (tc.IN, False)]
    assert result.share == 1 and not result.changed


def test_channels_count_complete_bars_not_calendar_days():
    # days 0, 1, 3, 4 (day 2 incomplete): L = 2 reads the two previous complete bars, days 3 and 1
    result = signal([10, 11, 99, 9, 13], missing=[2])
    assert result.sub_rules[0].entry_channel == D(11) and result.sub_rules[0].exit_channel == D(9)
    assert result.sub_rules[0].state == tc.IN


def test_a_sub_rule_that_is_not_defined_cannot_have_been_in():
    with pytest.raises(tc.TrendCoreRefused, match="STATE_REFUSED: a sub-rule is OUT until it is defined"):
        signal([10, 11], previous=rules(tc.IN, tc.OUT))
    with pytest.raises(tc.TrendCoreRefused, match="STATE_REFUSED: the previous sub-rules are not this ladder's"):
        signal([10, 11, 12], previous=(tc.SubRule(20, True, tc.IN, None, None, False),))


# --- §6, §7 the signal and the volatility estimate ---------------------------------------------------------


def test_the_signal_is_the_share_of_sub_rules_in():
    result = signal([10, 11, 12, 13, 9], previous=rules(tc.IN, tc.IN))  # L=2 exits (9 < 13); L=4 X = min(12, 13) = 12 > 9 exits
    assert result.share == 0 and [rule.state for rule in result.sub_rules] == [tc.OUT, tc.OUT]
    result = signal([10, 11, 12, 13, 14], previous=rules(tc.IN, tc.OUT))  # L=4 enters: 14 > 13
    assert result.share == 1
    result = signal([10, 11, 12, 13, D("12.5")], previous=rules(tc.OUT, tc.IN))  # L=4 stays IN (12.5 > 12), L=2 stays OUT
    assert result.share == D("0.5")


def test_the_volatility_estimate_is_root_365_times_the_sample_sd_of_the_latest_returns():
    result = signal([100, 110, 99])  # r = ln(1.1), ln(0.9); sample sd of two values = |a - b| / √2
    with localcontext(tc.NUMERIC_CONTEXT):
        a, b = D("1.1").ln(), D("0.9").ln()
        expected = D(365).sqrt() * (a - b).copy_abs() / D(2).sqrt()
    assert result.returns_formed == 2
    assert abs(result.volatility - expected) < D("1e-25")
    assert result.scale == D("0.50") / result.volatility  # σ̂ ≈ 3.03 > σ* = 0.50


def test_the_scale_is_one_at_or_below_the_risk_budget():
    flat = signal([100, 100, 100])  # two zero returns: σ̂ = 0
    assert flat.volatility == 0 and flat.scale == 1
    budget = replace(SMALL, sigma_star=D(10))
    assert signal([100, 110, 99], parameters=budget).scale == 1


def test_no_return_spans_an_incomplete_day():
    # days 0, 1, 3, 4: the returns formed are day 4 over day 3, and day 1 over day 0; day 3 over day 1 is not
    result = signal([100, 110, 0, 99, 120], missing=[2])
    with localcontext(tc.NUMERIC_CONTEXT):
        a, b = (D(120) / D(99)).ln(), D("1.1").ln()
        expected = D(365).sqrt() * (a - b).copy_abs() / D(2).sqrt()
    assert result.returns_formed == 2 and abs(result.volatility - expected) < D("1e-25")
    wider = signal([100, 110, 0, 99, 120], missing=[2], parameters=replace(SMALL, volatility_window=3))
    assert wider.returns_formed == 2 and wider.volatility is None and wider.scale is None and not wider.defined


def test_the_signal_is_defined_once_every_sub_rule_and_the_volatility_are():
    assert not signal([10, 11, 12, 13]).defined  # k = 3 < 4
    assert signal([10, 11, 12, 13, 14]).defined


# --- §8-§11 the order rule ----------------------------------------------------------------------------------


def made(share="0.5", scale="1", close="100", changed=False):
    sub_rules = (tc.SubRule(2, True, tc.IN, None, None, changed), tc.SubRule(4, True, tc.OUT, None, None, False))
    return tc.Signal(midnight(START) + DAY, START, D(close), sub_rules, D(share), 2, D("0.3"), D(scale))


def decide(strategy=tc.CORE_STRATEGY, sig=None, *, quantity, cash, nav_stop=False, filled=False):
    return tc.order_decision(strategy, sig or made(), quantity=D(quantity), cash=D(cash), nav_stop=nav_stop, filled=filled)


def test_a_state_change_alone_orders_the_move_to_the_target():
    result = decide(sig=made(changed=True), quantity=450, cash=55000)  # NAV 100,000; w = 0.45; w* = 0.5
    assert (result.nav, result.exposure, result.target, result.triggers) == (D(100000), D("0.45"), D("0.5"), (tc.STATE_CHANGE,))
    assert (result.delta, result.outcome) == (D(50), tc.ORDER)  # q* = 0.5 × 100,000 / 100 = 500


def test_the_band_holds_at_exactly_ten_points():
    result = decide(quantity=400, cash=60000)  # w = 0.4, w* = 0.5
    assert result.triggers == (tc.BAND_TRIGGER,) and result.delta == D(100)
    inside = decide(quantity="400.0001", cash="59999.99")  # w = 0.400001: |w* - w| < 0.10
    assert (inside.triggers, inside.delta, inside.outcome) == ((), None, tc.HOLD_WITHIN_BAND)


def test_a_zero_target_sells_the_whole_holding_whatever_the_band():
    result = decide(sig=made(share="0"), quantity=50, cash=95000)  # w = 0.05
    assert (result.target, result.triggers, result.delta) == (D(0), (tc.ZERO_TARGET,), D(-50))


def test_a_trigger_with_no_quantity_to_move_issues_no_order():
    result = decide(sig=made(changed=True), quantity=500, cash=50000)  # w = w* = 0.5
    assert (result.triggers, result.delta, result.outcome) == ((tc.STATE_CHANGE,), D(0), tc.NO_ORDER_ZERO_QUANTITY)


def test_the_target_is_share_times_scale_times_q():
    result = decide(sig=made(share="0.75", scale="0.8"), quantity=0, cash=100000)
    assert (result.multiplier, result.target, result.delta) == (D(1), D("0.6"), D(600))


def test_the_nav_stop_comes_into_force_at_a_non_positive_nav_and_sells_everything():
    result = decide(quantity=5, cash=-1000)  # NAV = -500
    assert (result.nav, result.nav_stop, result.exposure, result.target) == (D(-500), True, None, D(0))
    assert (result.triggers, result.delta) == ((tc.ZERO_TARGET,), D(-5))  # the band is not computed
    at_zero = decide(quantity=5, cash=-500)
    assert at_zero.nav == 0 and at_zero.nav_stop and at_zero.delta == D(-5)


def test_the_nav_stop_stays_in_force_and_never_buys_again():
    result = decide(sig=made(share="1", changed=True), quantity=0, cash=100000, nav_stop=True)
    assert (result.nav_stop, result.target, result.delta, result.outcome) == (True, D(0), D(0), tc.NO_ORDER_ZERO_QUANTITY)
    held = decide(sig=made(share="1"), quantity=1, cash=1000, nav_stop=True)
    assert (held.triggers, held.delta) == ((tc.ZERO_TARGET,), D(-1))


def test_account_at_marks_nav_at_the_close_and_latches_the_stop():
    assert tc.account_at(D(100), quantity=D(2), cash=D(800), nav_stop=False) == (D(1000), False, D("0.2"))
    assert tc.account_at(D(100), quantity=D(0), cash=D(0), nav_stop=False) == (D(0), True, None)
    assert tc.account_at(D(100), quantity=D(0), cash=D(5), nav_stop=True) == (D(5), True, D(0))


# --- §19 the benchmarks --------------------------------------------------------------------------------------


def test_b1_orders_full_exposure_until_a_fill_then_never_again():
    b1 = tc.Strategy(tc.B1)
    first = decide(b1, quantity=0, cash=100000)
    assert (first.target, first.triggers, first.delta) == (D(1), (tc.FIRST_ORDER,), D(1000))
    after = decide(b1, sig=made(changed=True), quantity=500, cash=50000, filled=True)  # w = 0.5: no band, no state change
    assert (after.triggers, after.outcome) == ((), tc.HOLD_WITHIN_BAND)


def test_b2_targets_the_volatility_scale_and_then_rebalances_by_the_band_only():
    b2 = tc.Strategy(tc.B2)
    first = decide(b2, sig=made(scale="0.8"), quantity=0, cash=100000)
    assert (first.target, first.triggers, first.delta) == (D("0.8"), (tc.FIRST_ORDER,), D(800))
    near = decide(b2, sig=made(scale="0.8", changed=True), quantity=750, cash=25000, filled=True)  # w = 0.75
    assert near.triggers == () and near.outcome == tc.HOLD_WITHIN_BAND
    far = decide(b2, sig=made(scale="0.8"), quantity=700, cash=30000, filled=True)  # w = 0.7
    assert far.triggers == (tc.BAND_TRIGGER,) and far.delta == D(100)


def test_b3_holds_its_constant_target_within_zero_and_one():
    b3 = tc.Strategy(tc.B3, D("0.3"))
    assert decide(b3, quantity=0, cash=100000).delta == D(300)
    assert decide(b3, quantity=300, cash=70000, filled=True).outcome == tc.HOLD_WITHIN_BAND
    for bad in (dict(kind=tc.B3, constant_target=D("1.01")), dict(kind=tc.B3), dict(kind=tc.CORE, constant_target=D("0.3"))):
        with pytest.raises(tc.TrendCoreRefused, match="STRATEGY_REFUSED"):
            tc.Strategy(**bad)


def test_the_nav_stop_overrides_every_benchmarks_order_rule():
    for strategy in (tc.Strategy(tc.B1), tc.Strategy(tc.B2), tc.Strategy(tc.B3, D("0.3"))):
        result = decide(strategy, quantity=5, cash=-1000, filled=True)
        assert (result.nav_stop, result.target, result.triggers, result.delta) == (True, D(0), (tc.ZERO_TARGET,), D(-5))
        unfilled = decide(strategy, quantity=0, cash=-1, filled=False)  # no first order under the stop
        assert (unfilled.triggers, unfilled.outcome) == ((), tc.HOLD_WITHIN_BAND)


def test_orders_need_a_defined_signal():
    with pytest.raises(tc.TrendCoreRefused, match="orders start at the trading start"):
        tc.order_decision(tc.CORE_STRATEGY, signal([10, 11, 12]), quantity=D(0), cash=D(1), nav_stop=False, filled=False)


# --- the declared input surface (policy V8 §5) --------------------------------------------------------------


def test_the_owner_reads_only_the_venues_daily_bars():
    bars = daily_series([10, 11, 12])
    instant = instant_after(bars)
    cases = [
        [*bars[:-1], {"close": D(12)}],  # not a bar
        [*bars[:-1], hourly_bar(bars[-1].timestamp, D(12), D(12))],  # not a daily bar
        [*bars[:-1], daily_bar(bars[-1].timestamp.date(), D(12), COINBASE)],  # another venue's latest bar
        [daily_bar(START, D(10), COINBASE), *bars[1:]],  # another venue's earlier bar
        [bars[1], bars[0], bars[2]],  # out of time order
    ]
    for series in cases:
        with pytest.raises(tc.TrendCoreRefused, match="INPUT_SURFACE_REFUSED"):
            tc.evaluate_signal(series, instant=instant, previous=None, parameters=SMALL)


class _Subclass(OhlcvBar):
    pass


def test_a_subclass_or_a_lookalike_is_not_a_bar():
    bars = daily_series([10, 11, 12])
    fake = _Subclass(*(getattr(bars[-1], name) for name in bars[-1].__dataclass_fields__))
    with pytest.raises(tc.TrendCoreRefused, match="INPUT_SURFACE_REFUSED"):
        tc.evaluate_signal([*bars[:-1], fake], instant=instant_after(bars), previous=None, parameters=SMALL)


def test_no_bar_is_read_before_its_availability():
    bars = daily_series([10, 11, 12])
    instant = instant_after(bars)
    late = replace(bars[-1], ingested_at=instant + DAY)  # not yet available at the instant
    with pytest.raises(tc.TrendCoreRefused, match="POINT_IN_TIME_REFUSED"):
        tc.evaluate_signal([*bars[:-1], late], instant=instant, previous=None, parameters=SMALL)
    with pytest.raises(tc.TrendCoreRefused, match="POINT_IN_TIME_REFUSED"):  # day D's bar is not yet closed
        tc.evaluate_signal(bars, instant=instant - DAY, previous=None, parameters=SMALL)
    with pytest.raises(tc.TrendCoreRefused, match="POINT_IN_TIME_REFUSED: the latest daily bar is not day D"):
        tc.evaluate_signal(bars, instant=instant + DAY, previous=None, parameters=SMALL)
    with pytest.raises(tc.TrendCoreRefused, match="INSTANT_REFUSED"):
        tc.evaluate_signal(bars, instant=instant + DAY / 2, previous=None, parameters=SMALL)


def test_the_owner_reads_only_identity_time_availability_and_close(monkeypatch):
    read: set[str] = set()
    original = OhlcvBar.__getattribute__

    def recording(self, name):
        if not name.startswith("__"):
            read.add(name)
        return original(self, name)

    bars = daily_series([10, 11, 12, 13, 14, 15])
    monkeypatch.setattr(OhlcvBar, "__getattribute__", recording)
    tc.evaluate_signal(bars, instant=instant_after(bars), previous=None, parameters=SMALL)
    monkeypatch.undo()
    assert read <= {"timestamp", "ingested_at", "close", "timeframe", "exchange", "symbol", "provider"}
    assert {"open", "high", "low", "volume"}.isdisjoint(read)


def test_the_owner_imports_no_data_source():
    tree = ast.parse(Path(tc.__file__).read_text())
    imported = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    imported |= {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    assert imported == {"__future__", "collections.abc", "dataclasses", "datetime", "decimal", "typing", "btc_predictor.data.ohlcv"}


# --- numbers ---------------------------------------------------------------------------------------------------


def test_the_numeric_context_is_fixed_whatever_the_callers():
    bars = daily_series([100, 110, 99, 105, 120])
    expected = tc.evaluate_signal(bars, instant=instant_after(bars), previous=None, parameters=SMALL)
    order = tc.order_decision(tc.CORE_STRATEGY, expected, quantity=D(3), cash=D("777.77"), nav_stop=False, filled=False)
    with localcontext(Context(prec=5, rounding=ROUND_UP)):
        again = tc.evaluate_signal(bars, instant=instant_after(bars), previous=None, parameters=SMALL)
        order_again = tc.order_decision(tc.CORE_STRATEGY, again, quantity=D(3), cash=D("777.77"), nav_stop=False, filled=False)
    assert again == expected and order_again == order
    # review F3: the records render the same under any caller context, its exponent letter included
    records = [tc.RULEBOOK_PARAMETERS.as_record(), tc.SubRule(2, True, tc.IN, D("1E-7"), D("1E-8"), False).as_record()]
    target = tc.Strategy(tc.B3, D("1E-7"))
    assert records[1]["entry_channel"] == "1E-7" and target.as_record()["constant_target"] == "1E-7"
    with localcontext(Context(prec=1, rounding=ROUND_UP, capitals=0)):
        assert [tc.RULEBOOK_PARAMETERS.as_record(), tc.SubRule(2, True, tc.IN, D("1E-7"), D("1E-8"), False).as_record()] == records
        assert target.as_record()["constant_target"] == "1E-7"
    from decimal import DivisionByZero, InvalidOperation, Overflow

    context = tc.NUMERIC_CONTEXT  # the context RBT-102 records, pinned field by field
    assert (context.prec, context.rounding, context.Emin, context.Emax, context.capitals, context.clamp) == (28, "ROUND_HALF_EVEN", -999999, 999999, 1, 0)
    assert {signal for signal, on in context.traps.items() if on} == {InvalidOperation, DivisionByZero, Overflow}


def test_non_decimal_or_non_finite_numbers_are_refused():
    for bad in (100.0, 100, D("NaN"), D("Infinity")):
        with pytest.raises(tc.TrendCoreRefused, match="NUMBER_REFUSED"):
            tc.order_decision(tc.CORE_STRATEGY, made(), quantity=bad, cash=D(1), nav_stop=False, filled=False)
    with pytest.raises(tc.TrendCoreRefused, match="STATE_REFUSED"):
        tc.order_decision(tc.CORE_STRATEGY, made(), quantity=D(-1), cash=D(1), nav_stop=False, filled=False)


def test_the_parameters_are_the_rulebooks_and_refuse_impossible_values():
    assert tc.RULEBOOK_PARAMETERS.as_record()["ladder"] == [20, 40, 80, 160]
    assert (tc.RULEBOOK_PARAMETERS.sigma_star, tc.RULEBOOK_PARAMETERS.volatility_window) == (D("0.50"), 60)
    for bad in (dict(ladder=(20, 10)), dict(ladder=(21,)), dict(ladder=()), dict(ladder=[20]), dict(ladder=(20, 20)), dict(sigma_star=D(0)), dict(volatility_window=1)):
        with pytest.raises(tc.TrendCoreRefused, match="PARAMETER_REFUSED"):
            tc.TrendCoreParameters(**bad)


# --- mutation-testing kills (RBT-102 criterion): edges the hand fixtures above did not reach ------------------------


def test_every_owner_record_is_immutable():
    import dataclasses

    sig = made()
    records = [tc.RULEBOOK_PARAMETERS, sig.sub_rules[0], sig, tc.CORE_STRATEGY, decide(quantity=0, cash=100000)]
    for record in records:
        field = dataclasses.fields(record)[0].name
        with pytest.raises(dataclasses.FrozenInstanceError):
            setattr(record, field, getattr(record, field))


def test_a_sub_rules_record_shows_its_channels_or_none():
    defined = signal([10, 11, 12]).sub_rules[0].as_record()
    undefined = signal([10, 11, 12]).sub_rules[1].as_record()
    assert defined == {"lookback": 2, "defined": True, "state": tc.IN, "entry_channel": "11", "exit_channel": "11", "changed": True}
    assert undefined == {"lookback": 4, "defined": False, "state": tc.OUT, "entry_channel": None, "exit_channel": None, "changed": False}


def test_an_instant_must_be_utc():
    from datetime import timezone

    bars = daily_series([10, 11, 12])
    instant = instant_after(bars)
    for bad in (instant.replace(tzinfo=None), instant.astimezone(timezone(DAY / 24))):
        with pytest.raises(tc.TrendCoreRefused, match="INSTANT_REFUSED"):
            tc.evaluate_signal(bars, instant=bad, previous=None, parameters=SMALL)


def test_a_close_must_be_positive_and_any_positive_close_is_read():
    for bad in (D(0), D(-1)):
        with pytest.raises(tc.TrendCoreRefused, match="INPUT_SURFACE_REFUSED: a daily close is positive"):
            signal([10, 11, bad])
        with pytest.raises(tc.TrendCoreRefused, match="STATE_REFUSED: a close is positive"):
            tc.account_at(bad, quantity=D(1), cash=D(1), nav_stop=False)
    assert signal([D("0.5"), D("0.75"), D(1)]).sub_rules[0].state == tc.IN  # closes at or below one are prices too


def test_a_repeated_day_far_back_in_the_series_refuses():
    wide = replace(SMALL, volatility_window=10)  # the return walk reaches past the channels' last five bars
    bars = daily_series(list(range(10, 19)))
    repeated = [bars[0], bars[1], replace(bars[1], close=D(12)), *bars[3:]]
    with pytest.raises(tc.TrendCoreRefused, match="INPUT_SURFACE_REFUSED: the daily series is in strictly increasing time order"):
        tc.evaluate_signal(repeated, instant=instant_after(bars), previous=None, parameters=wide)


def test_an_order_decision_takes_only_a_strategy_and_a_consistent_defined_signal():
    with pytest.raises(tc.TrendCoreRefused, match="an order decision takes a Strategy and a Signal"):
        tc.order_decision("CORE", made(), quantity=D(0), cash=D(1), nav_stop=False, filled=False)
    with pytest.raises(tc.TrendCoreRefused, match="an order decision takes a Strategy and a Signal"):
        tc.order_decision(tc.CORE_STRATEGY, object(), quantity=D(0), cash=D(1), nav_stop=False, filled=False)
    inconsistent = replace(made(), scale=None)  # σ̂ set, its scale missing
    with pytest.raises(tc.TrendCoreRefused, match="STATE_REFUSED: orders start at the trading start"):
        tc.order_decision(tc.CORE_STRATEGY, inconsistent, quantity=D(0), cash=D(1), nav_stop=False, filled=False)


def test_the_parameters_and_strategies_record_themselves_exactly():
    import json

    assert json.dumps(tc.RULEBOOK_PARAMETERS.as_record()["exit_channels"]) == "[10, 20, 40, 80]"  # whole bar counts
    assert tc.RULEBOOK_PARAMETERS.as_record() == {
        "ladder": [20, 40, 80, 160],
        "exit_channels": [10, 20, 40, 80],
        "sigma_star": "0.50",
        "volatility_window": 60,
        "annualization_days": 365,
        "band": "0.10",
        "maximum_exposure": "1",
    }
    assert tc.CORE_STRATEGY.as_record() == {"kind": tc.CORE, "constant_target": None}
    assert tc.Strategy(tc.B3, D("0.3")).as_record() == {"kind": tc.B3, "constant_target": "0.3"}
    assert tc.Strategy(tc.B3, D(0)).constant_target == 0 and tc.Strategy(tc.B3, D(1)).constant_target == 1  # both bounds admitted


def test_the_sample_sd_divides_by_n_minus_one():
    import math
    import statistics

    result = signal([100, 110, 99, 105], parameters=replace(SMALL, volatility_window=3))
    returns = [math.log(110 / 100), math.log(99 / 110), math.log(105 / 99)]
    assert abs(float(result.volatility) - math.sqrt(365) * statistics.stdev(returns)) < 1e-12


def test_a_bar_claiming_availability_before_its_day_closed_is_refused():
    bars = daily_series([10, 11, 12])
    instant = instant_after(bars)
    early = replace(bars[-1], ingested_at=instant - DAY)  # claims availability before its own last hour closed
    with pytest.raises(tc.TrendCoreRefused, match="is not available at"):
        tc.evaluate_signal(bars[:-1] + [early], instant=instant - DAY, previous=None, parameters=SMALL)


def test_a_repeated_day_inside_the_channels_refuses():
    # the channels read the last five bars; the two returns formed (days 5/4 and 4/3) never reach the repeated day 1
    bars = daily_series([10, 11, 12, 13, 14, 15])
    repeated = [bars[0], bars[1], replace(bars[1], close=D(12)), bars[3], bars[4], bars[5]]
    with pytest.raises(tc.TrendCoreRefused, match="strictly increasing time order"):
        tc.evaluate_signal(repeated, instant=instant_after(bars), previous=None, parameters=SMALL)


def test_nav_and_exposure_at_fractional_values():
    assert tc.account_at(D("0.5"), quantity=D(1), cash=D(0), nav_stop=False) == (D("0.5"), False, D(1))  # a close below one
    assert tc.account_at(D(1), quantity=D("0.25"), cash=D("0.25"), nav_stop=False) == (D("0.5"), False, D("0.5"))


def test_a_benchmark_under_the_stop_sells_a_fractional_holding():
    result = decide(tc.Strategy(tc.B1), quantity="0.5", cash=-100, filled=True)  # NAV = -50
    assert (result.triggers, result.delta) == ((tc.ZERO_TARGET,), D("-0.5"))
