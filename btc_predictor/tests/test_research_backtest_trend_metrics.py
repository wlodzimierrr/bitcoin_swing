"""RBT-102: the episodes and metrics of Rulebook v2.0 §18 and policy V8 §7's DSR, on hand-computed fixtures.

Every test is synthetic: hand-made day-end series and fills. No real-data value is read or computed.
"""

from __future__ import annotations

import math
import statistics
from datetime import date
from decimal import Decimal, localcontext
from statistics import NormalDist

import pytest

from btc_predictor.research_backtest import trend_core as tc
from btc_predictor.research_backtest import trend_engine as te
from btc_predictor.research_backtest import trend_metrics as tm
from btc_predictor.research_backtest.replay_inputs import DATA_WINDOW
from btc_predictor.tests.rbt102_trend_fixtures import DAY, D, costs_profile, utc

FIRST = utc(2020, 1, 2)


def synthetic_run(navs, *, quantities=None, exposures=None, fills=(), first=FIRST):
    points = []
    for index, nav in enumerate(navs):
        quantity = D((quantities or [0] * len(navs))[index])
        exposure = (exposures or [D(0)] * len(navs))[index]
        instant = first + DAY * index
        points.append(te.DayEnd(instant, (instant - DAY).date(), True, D(nav), quantity, D(100), D(nav), exposure, D(0)))
    return te.EngineRun(
        venue="BITSTAMP",
        strategy=tc.CORE_STRATEGY,
        parameters=tc.RULEBOOK_PARAMETERS,
        cost_profile=costs_profile(),
        window=DATA_WINDOW,
        first_instant=first,
        last_instant=first + DAY * (len(navs) - 1),
        trading_start=first,
        records=(),
        fills=tuple(fills),
        day_ends=tuple(points),
        final_cash=D(navs[-1]),
        final_quantity=D(0),
        nav_stop=False,
    )


def fill(at, side, quantity, price, q_before, q_after, cash_before, cash_after, outcome=te.FILLED):
    q = D(quantity)
    return te.Fill(at, at, side, q, q, D(price), D(price), q * D(price), D(0), D(0), outcome, D(q_before), D(q_after), D(cash_before), D(cash_after))


def close(a, b):
    return abs(float(a) - float(b)) < 1e-12


# --- the return metrics -----------------------------------------------------------------------------------------


def test_daily_returns_are_simple_nav_returns_undefined_after_a_non_positive_nav():
    run = synthetic_run([100, 110, 0, 50, -5, 10])
    assert tm.daily_returns(tm.span_points(run, run.first_instant, run.last_instant)) == [D("0.1"), D(-1), None, D("-1.1"), None]


def test_cagr_compounds_over_365_day_years_with_its_undefined_cases():
    assert abs(tm.cagr(D(100), D(121), 730).value - D("0.1")) < D("1e-26")
    assert tm.cagr(D(100), D(0), 365).value == -1
    assert tm.cagr(D(100), D(-1), 365).reason == tm.NEGATIVE_NAV_RATIO
    assert tm.cagr(D(0), D(100), 365).reason == tm.NON_POSITIVE_START
    assert tm.cagr(D(100), D(100), 0).reason == tm.NO_DAYS


def test_sharpe_and_sortino_on_a_hand_series():
    returns = [D("0.1"), D("-0.1"), D("0.2")]
    floats = [0.1, -0.1, 0.2]
    expected = statistics.mean(floats) / statistics.stdev(floats) * math.sqrt(365)
    assert close(tm.sharpe(returns).value, expected) and tm.sharpe(returns).count == 3
    assert close(tm.sharpe(returns, annualized=False).value, statistics.mean(floats) / statistics.stdev(floats))
    downside = math.sqrt(statistics.mean([min(value, 0) ** 2 for value in floats]))
    assert close(tm.sortino(returns).value, statistics.mean(floats) / downside * math.sqrt(365))


def test_return_metrics_carry_their_reasons_never_a_zero():
    assert tm.sharpe([D("0.1"), None]).reason == tm.UNDEFINED_DAILY_RETURN
    assert tm.sharpe([D("0.1")]).reason == tm.TOO_FEW_RETURNS
    assert tm.sharpe([D("0.1"), D("0.1")]).reason == tm.ZERO_VARIANCE
    assert tm.sharpe([]).reason == tm.NO_DAYS
    assert tm.sortino([D("0.1"), D("0.2")]).reason == tm.NO_NEGATIVE_RETURNS
    assert tm.expected_shortfall([None]).reason == tm.UNDEFINED_DAILY_RETURN


def test_drawdowns():
    assert tm.maximum_drawdown([D(100), D(120), D(90), D(130), D(65)]).value == D("0.5")
    assert tm.maximum_drawdown([D(100), D(100)]).value == 0
    assert tm.maximum_drawdown([D(0), D(1)]).reason == tm.NON_POSITIVE_PEAK
    assert tm.maximum_drawdown([D(100), D(-50)]).value == D("1.5")
    assert tm.longest_drawdown([D(100), D(90), D(95), D(99), D(101), D(100)]).value == 3
    assert tm.longest_drawdown([D(100), D(100), D(100)]).value == 0  # equal to the peak is not below it


def test_expected_shortfall_averages_the_worst_ceiling_five_percent():
    twenty = [D(index) / 100 for index in range(20)]
    assert tm.expected_shortfall(twenty).value == D(0) and tm.expected_shortfall(twenty).count == 1
    twenty_one = [D(index) / 100 for index in range(21)]
    assert tm.expected_shortfall(twenty_one).value == D("0.005") and tm.expected_shortfall(twenty_one).count == 2


def test_calmar_is_cagr_over_maximum_drawdown_and_undefined_at_zero_drawdown():
    rising = synthetic_run([100 + index for index in range(366)])
    result = tm.span_metrics(rising, rising.first_instant, rising.last_instant)
    assert result["metrics"]["calmar"]["reason"] == tm.ZERO_DRAWDOWN and result["metrics"]["calmar"]["value"] is None
    run = synthetic_run([100, 80, 121])
    result = tm.span_metrics(run, run.first_instant, run.last_instant)
    with localcontext(tc.NUMERIC_CONTEXT):
        cagr = (D("1.21").ln() * 365 / 2).exp() - 1
    assert D(result["metrics"]["cagr"]["value"]) == cagr and result["metrics"]["maximum_drawdown"]["value"] == "0.2"
    assert D(result["metrics"]["calmar"]["value"]) == cagr / D("0.2")


# --- the span's days -----------------------------------------------------------------------------------------


def test_per_day_metrics_use_the_days_after_the_first_instant():
    run = synthetic_run([100, 100, 200, 100], quantities=[5, 0, 1, 1], exposures=[D(1), D(0), D("0.5"), D("0.25")])
    run = te.EngineRun(**{**run.__dict__, "fills": (fill(FIRST + DAY, "buy", 2, 100, 0, 2, 100, -100), fill(FIRST + DAY * 3, "sell", 1, 50, 2, 1, 0, 50))})
    result = tm.span_metrics(run, run.first_instant, run.last_instant)["metrics"]
    assert (result["time_in_market"]["value"], result["time_in_market"]["count"]) == (tm._number(D(2) / D(3)), 3)
    assert result["mean_exposure"]["value"] == "0.25" and result["mean_exposure"]["count"] == 3
    # fill notional 200 (the fill at the last instant belongs to the next span) over mean NAV 400/3, per 365/3 days
    with localcontext(tc.NUMERIC_CONTEXT):
        expected = D(200) / (D(400) / D(3)) * D(365) / D(3)
    assert D(result["turnover"]["value"]) == expected


def test_mean_exposure_is_undefined_when_any_day_end_exposure_is():
    run = synthetic_run([100, -1, 100], exposures=[D(0), None, D(0)])
    assert tm.mean_exposure(run, run.first_instant, run.last_instant).reason == tm.UNDEFINED_EXPOSURE
    assert tm.mean_exposure(run, run.first_instant + DAY, run.last_instant).value == 0  # the first instant is the starting mark
    assert tm.mean_exposure(run, run.first_instant, run.first_instant).reason == tm.NO_DAYS


def test_a_span_is_bounded_by_two_decision_instants_of_the_run():
    run = synthetic_run([100, 100, 100])
    with pytest.raises(te.TrendEngineRefused, match="SPAN_REFUSED"):
        tm.span_points(run, run.first_instant, run.last_instant + DAY)
    with pytest.raises(te.TrendEngineRefused, match="SPAN_REFUSED"):
        tm.span_points(run, run.last_instant, run.first_instant)


# --- episodes (§18, F6) ---------------------------------------------------------------------------------------


FILLS = (
    fill(utc(2020, 1, 3), "buy", 10, 100, 0, 10, 1000, 0),  # opens at NAV 1,000
    fill(utc(2020, 1, 5), "sell", 10, 120, 10, 0, 0, 1200),  # closes at 1,200: +20%, +200, 48 hours
    fill(utc(2020, 1, 7), "buy", 6, 200, 0, 6, 1200, 0),
    fill(utc(2020, 1, 8), "sell", 6, 150, 6, 0, 0, 900),  # -25%, -300, 24 hours
    fill(utc(2020, 1, 9), "buy", 0, 100, 0, 0, -1, -1, te.BUY_SKIPPED_NO_CASH),  # no episode
    fill(utc(2020, 1, 10), "buy", 9, 100, 0, 9, 900, 0),  # still open at the end
)
NAVS = [1000, 1000, 1100, 1150, 1200, 1200, 1200, 1100, 900, 900, 950]


def test_episodes_run_from_zero_to_zero():
    found = tm.episodes(FILLS)
    assert [(episode.opened_at, episode.closed_at) for episode in found] == [
        (utc(2020, 1, 3), utc(2020, 1, 5)),
        (utc(2020, 1, 7), utc(2020, 1, 8)),
        (utc(2020, 1, 10), None),
    ]


def test_the_episode_metrics_of_a_span():
    run = synthetic_run(NAVS, fills=FILLS)
    result = tm.span_metrics(run, run.first_instant, run.last_instant)
    assert result["trades"] == {"closed": 2, "open_at_end": 1, "carried_in": 0} and result["holding_hours"] == [24, 48]
    metric = {name: (entry["value"], entry["count"]) for name, entry in result["metrics"].items()}
    assert metric["win_rate"] == ("0.5", 2) and metric["expectancy"] == ("-50", 2) and metric["return_per_trade"] == ("-0.025", 2)
    assert metric["profit_factor"] == (tm._number(D(200) / D(300)), 2)
    assert metric["average_winner"] == ("0.2", 1) and metric["average_loser"] == ("-0.25", 1)
    assert metric["longest_losing_streak"] == ("1", 2) and metric["concentration"] == ("1", 2)
    assert result["metrics"]["average_r"] == {"value": None, "reason": tm.NO_INITIAL_STOP, "count": 2}
    open_episode = result["episodes"][-1]
    assert (open_episode["kind"], open_episode["start_nav"], open_episode["end_nav"]) == (tm.OPEN_AT_END, "900", "950")


def test_an_episode_belongs_to_the_span_it_opens_in_and_is_carried_into_the_next():
    run = synthetic_run(NAVS, fills=FILLS)
    later = tm.span_metrics(run, utc(2020, 1, 4), run.last_instant)  # the first episode opened on 01-03
    carried = [entry for entry in later["episodes"] if entry["kind"] == tm.CARRIED_IN]
    assert later["trades"] == {"closed": 1, "open_at_end": 1, "carried_in": 1}
    assert (carried[0]["start_nav"], carried[0]["end_nav"], carried[0]["return"]) == ("1100", "1200", tm._number(D(1200) / D(1100) - 1))
    earlier = tm.span_metrics(run, run.first_instant, utc(2020, 1, 4))  # it is still open at this span's end
    assert earlier["trades"] == {"closed": 0, "open_at_end": 1, "carried_in": 0}
    assert earlier["episodes"][0]["end_nav"] == "1100"  # marked at the span's end, the day-end NAV at 01-04


def test_episode_metrics_without_closed_episodes_or_losers_carry_their_reasons():
    run = synthetic_run(NAVS, fills=FILLS[:2])
    metric = tm.span_metrics(run, run.first_instant, run.last_instant)["metrics"]
    assert metric["profit_factor"]["reason"] == tm.NO_LOSING_EPISODES and metric["average_loser"]["reason"] == tm.NO_LOSING_EPISODES
    empty = tm.span_metrics(synthetic_run(NAVS), FIRST, FIRST + DAY * 10)["metrics"]
    for name in ("expectancy", "return_per_trade", "win_rate", "profit_factor", "longest_losing_streak", "concentration"):
        assert empty[name] == {"value": None, "reason": tm.NO_CLOSED_EPISODES, "count": 0}, name


def test_concentration_takes_the_five_largest_episode_pnls():
    fills, cash = [], D(1000)
    for index, gain in enumerate((50, 40, 30, 20, 10, -5)):
        at = utc(2020, 1, 3) + DAY * 2 * index
        fills += [fill(at, "buy", 1, cash, 0, 1, cash, 0), fill(at + DAY, "sell", 1, cash + gain, 1, 0, 0, cash + gain)]
        cash += gain
    run = synthetic_run([1000] * 16, fills=fills)
    metric = tm.span_metrics(run, run.first_instant, run.last_instant)["metrics"]["concentration"]
    assert (metric["value"], metric["count"]) == (tm._number(D(150) / D(145)), 5)


def test_per_year_spans_split_at_the_calendar_boundary():
    run = synthetic_run([100, 110, 99, 120, 120], first=utc(2020, 12, 30), exposures=[D(0), D("0.5"), D(1), D("0.5"), D(0)])
    years = tm.span_metrics(run, run.first_instant, run.last_instant)["per_year"]
    assert [(year["year"], year["first_instant"][:10], year["last_instant"][:10]) for year in years] == [
        (2020, "2020-12-30", "2021-01-01"),
        (2021, "2021-01-01", "2021-01-03"),
    ]
    assert years[0]["return"]["value"] == "-0.01" and years[1]["return"]["value"] == tm._number(D(120) / D(99) - 1)
    assert years[0]["mean_exposure"]["value"] == "0.75" and years[1]["mean_exposure"]["value"] == "0.25"
    assert years[0]["maximum_drawdown"]["value"] == "0.1" and years[1]["maximum_drawdown"]["value"] == "0"


# --- policy V8 §7: the deflated Sharpe ratio ----------------------------------------------------------------------


def test_the_normal_functions_agree_with_the_standard_library():
    for x in ("-6", "-1.5", "0", "0.3", "1.959963984540054", "4"):
        assert abs(float(tm.normal_cdf(D(x))) - NormalDist().cdf(float(x))) < 1e-12, x
    for p in ("0.001", "0.25", "0.5", "0.975", "0.999"):
        assert abs(float(tm.normal_quantile(D(p))) - NormalDist().inv_cdf(float(p))) < 1e-10, p
    assert tm.normal_cdf(D(50)) == 1 and tm.normal_cdf(D(0)) == D("0.5")
    for p in (D(0), D(1)):
        with pytest.raises(te.TrendEngineRefused, match="DSR_REFUSED"):
            tm.normal_quantile(p)


def test_the_normal_quantile_refuses_outside_the_domain_where_it_is_accurate():
    """Review N4: Φ⁻¹ is accurate to 1e-12 within [1e-15, 1 - 1e-15] and refuses outside it."""

    bound = NormalDist().inv_cdf(1e-15)  # about -7.9413453261710
    assert abs(float(tm.normal_quantile(D("1e-15"))) - bound) < 1e-12
    assert abs(float(tm.normal_quantile(1 - D("1e-15"))) + bound) < 1e-12
    for p in ("1e-14", "1e-12", "1e-9"):
        assert abs(float(tm.normal_quantile(D(p))) - NormalDist().inv_cdf(float(p))) < 1e-12, p
        assert abs(tm.normal_quantile(1 - D(p)) + tm.normal_quantile(D(p))) < D("1e-12"), p
    for p in (D("9.99e-16"), D("1e-20"), D("1e-28"), 1 - D("9.99e-16"), 1 - D("1e-28"), D(-1), D(2)):
        with pytest.raises(te.TrendEngineRefused, match="DSR_REFUSED"):
            tm.normal_quantile(p)
    for trials in (2, 54, 10**9):  # the DSR's quantiles stay far inside
        for p in (1 - D(1) / trials, 1 - D(1) / (trials * D(1).exp())):
            assert D("0.5") <= p <= 1 - tm.QUANTILE_DOMAIN


RETURNS = [D(value) for value in ("0.01", "-0.02", "0.015", "0.005", "-0.01", "0.03", "0.0", "0.012", "-0.004", "0.02")]


def float_dsr(returns, trials):
    values = [float(value) for value in returns]
    count = len(values)
    mean = statistics.mean(values)
    m2 = sum((value - mean) ** 2 for value in values) / count
    g3 = sum((value - mean) ** 3 for value in values) / count / m2**1.5
    g4 = sum((value - mean) ** 4 for value in values) / count / m2**2
    sr = mean / statistics.stdev(values)
    if len(trials) == 1:
        sr0 = 0.0
    else:
        gamma = 0.5772156649015329
        n = len(trials)
        sr0 = math.sqrt(statistics.variance(trials)) * (
            (1 - gamma) * NormalDist().inv_cdf(1 - 1 / n) + gamma * NormalDist().inv_cdf(1 - 1 / (n * math.e))
        )
    return NormalDist().cdf((sr - sr0) * math.sqrt(count - 1) / math.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr**2)), sr0


def test_the_normal_function_and_the_dsr_stay_within_probability_bounds():
    """Review F5: the series' rounding never takes Φ above 1, nor its reflection below 0."""

    assert tm.normal_cdf(D(11)) == 1 and tm.normal_cdf(D(-11)) == 0  # 1 - 1.9e-28 and 1.9e-28, within 1e-27
    for x in ("8.5", "9.99", "10.5", "11", "12", "20", "39.9"):
        assert 0 <= tm.normal_cdf(-D(x)) <= tm.normal_cdf(D(x)) <= 1, x
    # one trial on two returns whose daily Sharpe ratio is 11: the series rounded to 1 + 1e-27 before the clamp
    returns = [D("0.01455634918610404553681857596"), D("0.01655634918610404553681857596")]
    own = tm.sharpe(returns, annualized=False).value
    assert own == 11
    assert tm.deflated_sharpe_ratio(returns, [own])["value"] == "1"
    assert tm.deflated_sharpe_ratio([-value for value in returns], [-own])["value"] == "0"


def test_the_dsr_with_one_trial_is_the_probabilistic_sharpe_ratio():
    own = tm.sharpe(RETURNS, annualized=False).value
    result = tm.deflated_sharpe_ratio(RETURNS, [own])
    expected, _ = float_dsr(RETURNS, [float(own)])
    assert result["sr0"] == "0" and result["trials"] == 1 and result["reason"] is None
    assert abs(float(result["value"]) - expected) < 1e-12


def test_the_dsr_deflates_by_the_trials_sample_variance_and_excludes_undefined_trials():
    own = tm.sharpe(RETURNS, annualized=False).value
    trials = [own, D("0.05"), D("0.2"), None]
    result = tm.deflated_sharpe_ratio(RETURNS, trials)
    expected, sr0 = float_dsr(RETURNS, [float(own), 0.05, 0.2])
    assert (result["trials"], result["trials_excluded"], result["observations"]) == (3, 1, 10)
    assert abs(float(result["sr0"]) - sr0) < 1e-10 and abs(float(result["value"]) - expected) < 1e-10


def test_the_dsr_is_undefined_with_its_reason(monkeypatch):
    assert tm.deflated_sharpe_ratio(RETURNS, [None, None]) | {} == {
        **tm.deflated_sharpe_ratio(RETURNS, [None, None]),
        "reason": tm.DSR_NO_TRIALS,
        "trials_excluded": 2,
        "value": None,
    }
    assert tm.deflated_sharpe_ratio([D("0.01")] * 5, [D("0.1")])["reason"] == tm.DSR_UNDEFINED_SHARPE
    for factor in (D(0), D(-1)):
        monkeypatch.setattr(tm, "_dsr_variance_factor", lambda *args, factor=factor: factor)
        result = tm.deflated_sharpe_ratio(RETURNS, [D("0.1")])
        assert (result["value"], result["reason"]) == (None, tm.DSR_NOT_POSITIVE)
    assert date(2020, 1, 2) == FIRST.date()


def test_every_metric_runs_under_the_fixed_numeric_context_whatever_the_callers():
    from decimal import ROUND_CEILING, Context

    run = synthetic_run(NAVS, fills=FILLS)
    expected = tm.span_metrics(run, run.first_instant, run.last_instant)
    dsr = tm.deflated_sharpe_ratio(RETURNS, [D("0.05"), D("0.2"), tm.sharpe(RETURNS, annualized=False).value])
    expected_quantile = tm.normal_quantile(D("0.975"))
    spans = tm.span_episodes(run, run.first_instant, run.last_instant)
    properties = [(span.pnl, span.return_) for span in spans]
    with localcontext(Context(prec=6, rounding=ROUND_CEILING)):
        assert tm.span_metrics(run, run.first_instant, run.last_instant) == expected
        assert [(span.pnl, span.return_) for span in spans] == properties  # review F3: the properties too
        assert tm.deflated_sharpe_ratio(RETURNS, [D("0.05"), D("0.2"), tm.sharpe(RETURNS, annualized=False).value]) == dsr
        assert tm.normal_quantile(D("0.975")) == expected_quantile
