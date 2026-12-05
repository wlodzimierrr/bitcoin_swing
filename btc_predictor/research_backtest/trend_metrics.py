"""RBT-102 ``IMPLEMENT_TREND_CORE_V1``: the episodes and metrics of Rulebook v2.0 §18, and policy V8 §7's DSR.

Everything is computed from one :class:`~trend_engine.EngineRun` over one
span, under :data:`trend_core.NUMERIC_CONTEXT`. A metric that cannot be
computed carries its reason, never a zero (§18), and every rate carries the
count it is computed over.

**A span** runs from a first to a last decision instant. Its NAV series is the
day-end NAV at each instant from the first to the last, both included; its
``days`` are the calendar days between them. A day-end NAV at instant ``t``
closes day ``t - 1 day``, so the span's days are the days that end at the
instants after its first, up to and including its last: the first instant's
day-end NAV is the span's starting mark, not one of its days. The per-day
quantities (daily returns, time in market, mean day-end exposure, mean NAV)
are taken over those days (RBT-102 Implementation Notes).

RBT-103 adds what its report needs: the per-year record as a period record of
any span (:func:`period_record`), used for the calendar years and for V8 §8's
half-years, and the cross-venue range of a metric (:func:`cross_venue_range`).
Holding time, a distribution, enters that range through its shortest, median,
mean and longest duration (:func:`holding_time_summary`; owner ruling on
RBT-103's review, F2).
"""

from __future__ import annotations

import functools
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal, localcontext
from typing import Any, TypeVar

from btc_predictor.research_backtest import trend_core as core
from btc_predictor.research_backtest.replay_inputs import canonical_decimal
from btc_predictor.research_backtest.trend_engine import TRADED, DayEnd, EngineRun, Fill, TrendEngineRefused

METRICS_VERSION = "SWING_V2_0_METRICS_V1"
HOUR = timedelta(hours=1)
DAY = core.DAY
CONCENTRATION_EPISODES = 5
SHORTFALL_PERCENT = 5

# the reasons a metric is undefined
NO_DAYS = "NO_DAYS_IN_SPAN"
UNDEFINED_DAILY_RETURN = "UNDEFINED_DAILY_RETURN"  # a previous day-end NAV at or below zero (§18)
TOO_FEW_RETURNS = "FEWER_THAN_TWO_DAILY_RETURNS"
ZERO_VARIANCE = "ZERO_VARIANCE_OF_DAILY_RETURNS"
NO_NEGATIVE_RETURNS = "NO_NEGATIVE_DAILY_RETURN"
NON_POSITIVE_START = "NON_POSITIVE_STARTING_NAV"
NEGATIVE_NAV_RATIO = "NEGATIVE_ENDING_TO_STARTING_NAV"
NON_POSITIVE_PEAK = "NON_POSITIVE_NAV_PEAK"
ZERO_DRAWDOWN = "ZERO_MAXIMUM_DRAWDOWN"
UNDEFINED_INPUT = "AN_INPUT_METRIC_IS_UNDEFINED"
UNDEFINED_EXPOSURE = "UNDEFINED_DAY_END_EXPOSURE"  # a day-end NAV at or below zero (§19)
NON_POSITIVE_MEAN_NAV = "NON_POSITIVE_MEAN_DAY_END_NAV"
NO_CLOSED_EPISODES = "NO_CLOSED_EPISODE"
NO_WINNING_EPISODES = "NO_WINNING_EPISODE"
NO_LOSING_EPISODES = "NO_LOSING_EPISODE"
ZERO_TOTAL_PNL = "ZERO_TOTAL_CLOSED_EPISODE_PNL"
NO_INITIAL_STOP = "NOT_APPLICABLE_NO_INITIAL_STOP_DEFINES_R"


_F = TypeVar("_F", bound=Callable[..., Any])


def _fixed(function: _F) -> _F:
    """Run ``function`` under the one fixed numeric context, whatever the caller's (RBT-102 criterion)."""

    @functools.wraps(function)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        with localcontext(core.NUMERIC_CONTEXT):
            return function(*args, **kwargs)

    return wrapper  # type: ignore[return-value]


def _number(value: Decimal | None) -> str | None:
    return None if value is None else canonical_decimal(value)


@dataclass(frozen=True)
class Metric:
    """A metric's value, or the reason it is undefined, with the count it is computed over."""

    value: Decimal | None
    reason: str | None = None
    count: int | None = None

    def as_record(self) -> dict[str, Any]:
        return {"value": _number(self.value), "reason": self.reason, "count": self.count}


def _undefined(reason: str, count: int | None = None) -> Metric:
    return Metric(None, reason, count)


@dataclass(frozen=True)
class Episode:
    """One exposure episode (§18): from the fill that takes the holding from zero, to the fill that returns it to zero."""

    opening: Fill
    closing: Fill | None

    @property
    def opened_at(self) -> datetime:
        return self.opening.bar_start

    @property
    def closed_at(self) -> datetime | None:
        return None if self.closing is None else self.closing.bar_start


def episodes(fills: Sequence[Fill]) -> tuple[Episode, ...]:
    """Every episode of a run, in time order; the last may be open."""

    found: list[Episode] = []
    opening: Fill | None = None
    for fill in fills:
        if fill.outcome not in TRADED or fill.quantity == 0:
            continue
        if fill.quantity_before == 0 and fill.quantity_after > 0:
            if opening is not None:  # unreachable: an episode opens only from a zero holding
                raise TrendEngineRefused("EPISODE_REFUSED", "an episode opens while another is open")
            opening = fill
        elif fill.quantity_before > 0 and fill.quantity_after == 0:
            if opening is None:  # unreachable: a holding was opened by a fill
                raise TrendEngineRefused("EPISODE_REFUSED", "an episode closes that never opened")
            found.append(Episode(opening, fill))
            opening = None
    if opening is not None:
        found.append(Episode(opening, None))
    return tuple(found)


def span_points(run: EngineRun, first: datetime, last: datetime) -> tuple[DayEnd, ...]:
    """The span's day-end series: every decision instant from ``first`` to ``last``, both included."""

    if last < first:
        raise TrendEngineRefused("SPAN_REFUSED", "a span's last instant is not before its first")
    run.day_end_at(first), run.day_end_at(last)  # both decision instants of this run
    index = (first - run.first_instant) // DAY
    return run.day_ends[index : index + (last - first) // DAY + 1]


@_fixed
def daily_returns(points: Sequence[DayEnd]) -> list[Decimal | None]:
    """Simple day-end NAV returns of consecutive days, undefined when the previous NAV is not positive (§18, F7)."""

    return [None if before.nav <= 0 else after.nav / before.nav - 1 for before, after in zip(points, points[1:])]


def _mean(values: Sequence[Decimal]) -> Decimal:
    return sum(values, Decimal(0)) / Decimal(len(values))


def _sample_sd(values: Sequence[Decimal]) -> Decimal:
    mean = _mean(values)
    return (sum(((value - mean) ** 2 for value in values), Decimal(0)) / Decimal(len(values) - 1)).sqrt()


def _returns_or_reason(returns: Sequence[Decimal | None]) -> tuple[list[Decimal], str | None]:
    if not returns:
        return [], NO_DAYS
    if any(value is None for value in returns):
        return [], UNDEFINED_DAILY_RETURN
    return [value for value in returns if value is not None], None


@_fixed
def cagr(start: Decimal, end: Decimal, days: int) -> Metric:
    """``(NAV_end / NAV_start)^(365 / days) - 1``."""

    if days <= 0:
        return _undefined(NO_DAYS, days)
    if start <= 0:
        return _undefined(NON_POSITIVE_START, days)
    ratio = end / start
    if ratio < 0:
        return _undefined(NEGATIVE_NAV_RATIO, days)
    if ratio == 0:
        return Metric(Decimal(-1), count=days)
    return Metric((ratio.ln() * Decimal(core.ANNUALIZATION_DAYS) / Decimal(days)).exp() - 1, count=days)


@_fixed
def sharpe(returns: Sequence[Decimal | None], *, annualized: bool = True) -> Metric:
    """Mean daily return over its sample standard deviation, times ``√365`` when annualized; zero risk-free rate.

    Not annualized, it is policy V8 §7's daily Sharpe ratio ``SR``.
    """

    values, reason = _returns_or_reason(returns)
    if reason is not None:
        return _undefined(reason, len(returns))
    if len(values) < 2:
        return _undefined(TOO_FEW_RETURNS, len(values))
    deviation = _sample_sd(values)
    if deviation == 0:
        return _undefined(ZERO_VARIANCE, len(values))
    ratio = _mean(values) / deviation
    return Metric(ratio * Decimal(core.ANNUALIZATION_DAYS).sqrt() if annualized else ratio, count=len(values))


@_fixed
def sortino(returns: Sequence[Decimal | None]) -> Metric:
    """Mean daily return over ``√(mean(min(r, 0)²))``, times ``√365``."""

    values, reason = _returns_or_reason(returns)
    if reason is not None:
        return _undefined(reason, len(returns))
    downside = _mean([min(value, Decimal(0)) ** 2 for value in values]).sqrt()
    if downside == 0:
        return _undefined(NO_NEGATIVE_RETURNS, len(values))
    return Metric(_mean(values) / downside * Decimal(core.ANNUALIZATION_DAYS).sqrt(), count=len(values))


@_fixed
def maximum_drawdown(navs: Sequence[Decimal]) -> Metric:
    """The largest ``1 - NAV_t / max_{u ≤ t} NAV_u`` over the span's series."""

    peak: Decimal | None = None
    worst = Decimal(0)
    for nav in navs:
        peak = nav if peak is None or nav > peak else peak
        if peak <= 0:
            return _undefined(NON_POSITIVE_PEAK, len(navs))
        worst = max(worst, 1 - nav / peak)
    return Metric(worst, count=len(navs))


@_fixed
def longest_drawdown(navs: Sequence[Decimal]) -> Metric:
    """The longest run of days with NAV below its earlier peak, in days."""

    if len(navs) < 2:
        return _undefined(NO_DAYS, 0)
    peak, run, longest = navs[0], 0, 0
    for nav in navs[1:]:
        run = run + 1 if nav < peak else 0
        longest = max(longest, run)
        peak = max(peak, nav)
    return Metric(Decimal(longest), count=len(navs) - 1)


@_fixed
def expected_shortfall(returns: Sequence[Decimal | None]) -> Metric:
    """The mean of the worst ``⌈0.05 n⌉`` daily returns."""

    values, reason = _returns_or_reason(returns)
    if reason is not None:
        return _undefined(reason, len(returns))
    worst = -(-SHORTFALL_PERCENT * len(values) // 100)
    return Metric(_mean(sorted(values)[:worst]), count=worst)


@dataclass(frozen=True)
class SpanEpisode:
    """An episode as one span sees it: closed within it, still open at its end, or carried in at its start."""

    kind: str
    episode: Episode
    start_nav: Decimal
    end_nav: Decimal
    hours: int | None

    @property
    @_fixed  # review F3
    def pnl(self) -> Decimal:
        return self.end_nav - self.start_nav

    @property
    @_fixed
    def return_(self) -> Decimal | None:
        return None if self.start_nav <= 0 else self.end_nav / self.start_nav - 1

    @_fixed
    def as_record(self) -> dict[str, Any]:
        closing = self.episode.closing
        return {
            "kind": self.kind,
            "opened_at": self.episode.opened_at.isoformat(),
            "closed_at": None if closing is None else closing.bar_start.isoformat(),
            "start_nav": _number(self.start_nav),
            "end_nav": _number(self.end_nav),
            "pnl": _number(self.pnl),
            "return": _number(self.return_),
            "hours": self.hours,
        }


CLOSED = "CLOSED"
OPEN_AT_END = "OPEN_AT_SPAN_END"
CARRIED_IN = "CARRIED_IN"


@_fixed
def span_episodes(run: EngineRun, first: datetime, last: datetime) -> tuple[SpanEpisode, ...]:
    """Each episode by the span its opening fill lies in (§18, F6), and those carried into this span."""

    start_nav, end_nav = run.day_end_at(first).nav, run.day_end_at(last).nav
    found: list[SpanEpisode] = []
    for episode in episodes(run.fills):
        closing = episode.closing
        closes_inside = closing is not None and closing.bar_start < last
        if first <= episode.opened_at < last:
            if closes_inside:
                assert closing is not None
                hours = (closing.bar_start - episode.opened_at) // HOUR
                found.append(SpanEpisode(CLOSED, episode, episode.opening.nav_before, closing.nav_after, hours))
            else:
                found.append(SpanEpisode(OPEN_AT_END, episode, episode.opening.nav_before, end_nav, None))
        elif episode.opened_at < first and (closing is None or closing.bar_start >= first):
            end = closing.nav_after if closes_inside and closing is not None else end_nav
            found.append(SpanEpisode(CARRIED_IN, episode, start_nav, end, None))
    return tuple(found)


def _days(points: Sequence[DayEnd]) -> Sequence[DayEnd]:
    """The span's days: the day-ends after its first instant (see the module docstring)."""

    return points[1:]


@_fixed
def mean_exposure(run: EngineRun, first: datetime, last: datetime) -> Metric:
    """The mean day-end exposure over the span's days (§19's ``ē``); undefined when any is undefined."""

    with localcontext(core.NUMERIC_CONTEXT):
        days = _days(span_points(run, first, last))
        if not days:
            return _undefined(NO_DAYS, 0)
        if any(point.exposure is None for point in days):
            return _undefined(UNDEFINED_EXPOSURE, len(days))
        return Metric(_mean([point.exposure for point in days if point.exposure is not None]), count=len(days))


def _episode_metrics(closed: Sequence[SpanEpisode]) -> dict[str, Any]:
    count = len(closed)
    returns = [episode.return_ for episode in closed]
    if any(value is None for value in returns):  # unreachable: an episode opens from positive cash and no holding
        raise TrendEngineRefused("EPISODE_REFUSED", "a closed episode opened at a NAV that is not positive")
    values = [value for value in returns if value is not None]
    pnls = [episode.pnl for episode in closed]
    winners = [value for value in values if value > 0]
    losers = [value for value in values if value < 0]
    gains = sum((pnl for pnl in pnls if pnl > 0), Decimal(0))
    losses = sum((pnl for pnl in pnls if pnl < 0), Decimal(0))
    total = sum(pnls, Decimal(0))
    streak = longest = 0
    for value in values:
        streak = streak + 1 if value < 0 else 0
        longest = max(longest, streak)
    none = _undefined(NO_CLOSED_EPISODES, 0)
    top = sorted(pnls, reverse=True)[:CONCENTRATION_EPISODES]
    return {
        "expectancy": Metric(_mean(pnls), count=count) if count else none,
        "return_per_trade": Metric(_mean(values), count=count) if count else none,
        "win_rate": Metric(Decimal(len(winners)) / Decimal(count), count=count) if count else none,
        "profit_factor": (
            none if not count else _undefined(NO_LOSING_EPISODES, count) if losses == 0 else Metric(gains / -losses, count=count)
        ),
        "average_winner": Metric(_mean(winners), count=len(winners)) if winners else _undefined(NO_WINNING_EPISODES, 0),
        "average_loser": Metric(_mean(losers), count=len(losers)) if losers else _undefined(NO_LOSING_EPISODES, 0),
        "longest_losing_streak": Metric(Decimal(longest), count=count) if count else none,
        "average_r": _undefined(NO_INITIAL_STOP, count),
        "concentration": (
            none if not count else _undefined(ZERO_TOTAL_PNL, count) if total == 0 else Metric(sum(top, Decimal(0)) / total, count=len(top))
        ),
    }


def _year_spans(first: datetime, last: datetime) -> list[tuple[int, datetime, datetime]]:
    spans = []
    for year in range(first.year, last.year + 1):
        start = max(first, datetime(year, 1, 1, tzinfo=UTC))
        end = min(last, datetime(year + 1, 1, 1, tzinfo=UTC))
        if start < end:
            spans.append((year, start, end))
    return spans


def _half_year_spans(first: datetime, last: datetime) -> list[tuple[str, datetime, datetime]]:
    """The span's non-overlapping half-years (V8 §8): ``YYYY-H1`` from 1 January and ``YYYY-H2`` from 1 July, each
    cut to the span, as :func:`_year_spans` cuts the calendar years."""

    spans = []
    for year in range(first.year, last.year + 1):
        bounds = (datetime(year, 1, 1, tzinfo=UTC), datetime(year, 7, 1, tzinfo=UTC), datetime(year + 1, 1, 1, tzinfo=UTC))
        for half, (opening, closing) in enumerate(zip(bounds, bounds[1:]), start=1):
            start, end = max(first, opening), min(last, closing)
            if start < end:
                spans.append((f"{year}-H{half}", start, end))
    return spans


@_fixed
def period_record(run: EngineRun, first: datetime, last: datetime) -> dict[str, Any]:
    """One period of a span: §18's per-year metrics (return, maximum drawdown, mean exposure), for a calendar year
    or, in RBT-103's report, a half-year (V8 §8's stability through time)."""

    with localcontext(core.NUMERIC_CONTEXT):
        points = span_points(run, first, last)
        start_nav, end_nav = points[0].nav, points[-1].nav
        return {
            "first_instant": first.isoformat(),
            "last_instant": last.isoformat(),
            "return": (
                _undefined(NON_POSITIVE_START, len(points) - 1) if start_nav <= 0 else Metric(end_nav / start_nav - 1, count=len(points) - 1)
            ).as_record(),
            "maximum_drawdown": maximum_drawdown([point.nav for point in points]).as_record(),
            "mean_exposure": mean_exposure(run, first, last).as_record(),
        }


@_fixed
def half_year_records(run: EngineRun, first: datetime, last: datetime) -> list[dict[str, Any]]:
    """V8 §8's results per non-overlapping half-year of a span, each a :func:`period_record`."""

    return [{"half_year": label, **period_record(run, start, end)} for label, start, end in _half_year_spans(first, last)]


NOT_DEFINED_ON_EVERY_VENUE = "NOT_DEFINED_ON_EVERY_VENUE"


@_fixed
def cross_venue_range(records: Sequence[Mapping[str, Any] | None]) -> dict[str, Any]:
    """V8 §8's cross-venue dispersion of one metric: the range of its values across the venues, from each venue's
    metric record (``None`` where that venue has none), with the number of venues it is defined on. Undefined, with
    its reason, unless every venue's value is defined."""

    with localcontext(core.NUMERIC_CONTEXT):
        values = [Decimal(record["value"]) for record in records if record is not None and record["value"] is not None]
        if not values or len(values) != len(records):
            return {"minimum": None, "maximum": None, "range": None, "venues": len(values), "reason": NOT_DEFINED_ON_EVERY_VENUE}
        low, high = min(values), max(values)
        return {"minimum": _number(low), "maximum": _number(high), "range": _number(high - low), "venues": len(values), "reason": None}


HOLDING_TIME_STATISTICS = ("minimum", "median", "mean", "maximum")


@_fixed
def holding_time_summary(hours: Sequence[int]) -> dict[str, dict[str, Any]]:
    """§18's holding time, the distribution of closed-episode durations in hours, summarised for V8 §8's cross-venue
    dispersion (owner ruling on RBT-103's review, F2): its shortest, median, mean and longest duration, each with the
    number of closed episodes. Each is undefined, with its reason, when no episode closed. The median of an even count
    is the mean of the two middle values."""

    with localcontext(core.NUMERIC_CONTEXT):
        if any(type(value) is not int for value in hours):
            raise TrendEngineRefused("EPISODE_REFUSED", "a holding time is a whole number of hours")
        ordered = sorted(Decimal(value) for value in hours)
        count = len(ordered)
        if not count:
            return {name: _undefined(NO_CLOSED_EPISODES, 0).as_record() for name in HOLDING_TIME_STATISTICS}
        middle = count // 2
        median = ordered[middle] if count % 2 else (ordered[middle - 1] + ordered[middle]) / 2
        found = {"minimum": ordered[0], "median": median, "mean": _mean(ordered), "maximum": ordered[-1]}
        return {name: Metric(found[name], count=count).as_record() for name in HOLDING_TIME_STATISTICS}


@_fixed
def _calmar_parts(navs: Sequence[Decimal], span_days: int) -> tuple[Metric, Metric, Metric]:
    """§18's CAGR, maximum drawdown and Calmar of one span's day-end NAVs: the one computation of each, which
    :func:`span_metrics` and :func:`span_calmar` share."""

    growth = cagr(navs[0], navs[-1], span_days)
    drawdown = maximum_drawdown(navs)
    if growth.value is None or drawdown.value is None:
        calmar = _undefined(UNDEFINED_INPUT, span_days)
    elif drawdown.value == 0:
        calmar = _undefined(ZERO_DRAWDOWN, span_days)
    else:
        calmar = Metric(growth.value / drawdown.value, count=span_days)
    return growth, drawdown, calmar


@_fixed
def span_calmar(run: EngineRun, first: datetime, last: datetime) -> dict[str, Any]:
    """RBT-104: §18's Calmar of one run over one span, with the CAGR and maximum drawdown it is made of, exactly as
    :func:`span_metrics` computes them. It reads only the run's day ends, so a stored result's rebuilt day ends serve
    (policy V8 section 9: an add-on's comparison span)."""

    with localcontext(core.NUMERIC_CONTEXT):
        navs = [point.nav for point in span_points(run, first, last)]
        growth, drawdown, calmar = _calmar_parts(navs, (last - first) // DAY)
        return {
            "first_instant": first.isoformat(),
            "last_instant": last.isoformat(),
            "cagr": growth.as_record(),
            "maximum_drawdown": drawdown.as_record(),
            "calmar": calmar.as_record(),
        }


def span_metrics(run: EngineRun, first: datetime, last: datetime) -> dict[str, Any]:
    """Every §18 metric of one run over one span, with its counts and the span's episodes."""

    with localcontext(core.NUMERIC_CONTEXT):
        points = span_points(run, first, last)
        days = _days(points)
        navs = [point.nav for point in points]
        returns = daily_returns(points)
        span_days = (last - first) // DAY
        growth, drawdown, calmar = _calmar_parts(navs, span_days)
        held = sum(1 for point in days if point.quantity > 0)
        notional = sum((fill.notional for fill in run.fills if fill.outcome in TRADED and first <= fill.bar_start < last), Decimal(0))
        if not days:
            in_market = turnover = _undefined(NO_DAYS, 0)
        else:
            in_market = Metric(Decimal(held) / Decimal(len(days)), count=len(days))
            mean_nav = _mean([point.nav for point in days])
            turnover = (
                _undefined(NON_POSITIVE_MEAN_NAV, len(days))
                if mean_nav <= 0
                else Metric(notional / mean_nav * Decimal(core.ANNUALIZATION_DAYS) / Decimal(span_days), count=len(days))
            )
        found = span_episodes(run, first, last)
        closed = [episode for episode in found if episode.kind == CLOSED]
        per_year = [{"year": year, **period_record(run, start, end)} for year, start, end in _year_spans(first, last)]
        metrics = {
            "cagr": growth,
            "sharpe": sharpe(returns),
            "daily_sharpe": sharpe(returns, annualized=False),
            "sortino": sortino(returns),
            "maximum_drawdown": drawdown,
            "calmar": calmar,
            "longest_drawdown_days": longest_drawdown(navs),
            "expected_shortfall_5": expected_shortfall(returns),
            "time_in_market": in_market,
            "turnover": turnover,
            "mean_exposure": mean_exposure(run, first, last),
            **_episode_metrics(closed),
        }
        return {
            "metrics_version": METRICS_VERSION,
            "first_instant": first.isoformat(),
            "last_instant": last.isoformat(),
            "days": span_days,
            "start_nav": _number(navs[0]),
            "end_nav": _number(navs[-1]),
            "metrics": {name: metric.as_record() for name, metric in sorted(metrics.items())},
            "trades": {
                "closed": len(closed),
                "open_at_end": sum(1 for episode in found if episode.kind == OPEN_AT_END),
                "carried_in": sum(1 for episode in found if episode.kind == CARRIED_IN),
            },
            "holding_hours": sorted(episode.hours for episode in closed if episode.hours is not None),
            "episodes": [episode.as_record() for episode in found],
            "per_year": per_year,
        }


# --- policy V8 §7: the deflated Sharpe ratio ------------------------------------------------------------------

PI = Decimal("3.141592653589793238462643383279502884197")
EULER_GAMMA = Decimal("0.5772156649015328606065120900824024310422")
CDF_BOUND = Decimal(40)  # Φ(40) is 1 to far beyond 28 digits
QUANTILE_TOLERANCE = Decimal("1e-26")
QUANTILE_DOMAIN = Decimal("1e-15")  # Φ⁻¹ is computed for p in [1e-15, 1 - 1e-15] only (review N4)

DSR_NO_TRIALS = "NO_DEFINED_TRIAL"
DSR_UNDEFINED_SHARPE = "THE_CONFIGURATIONS_SHARPE_IS_UNDEFINED"
DSR_NOT_POSITIVE = "THE_EXPRESSION_UNDER_THE_SQUARE_ROOT_IS_NOT_POSITIVE"


@_fixed
def normal_cdf(x: Decimal) -> Decimal:
    """Φ, the standard normal distribution function: ``1/2 + φ(x) Σ x^(2n+1) / (2n+1)!!``, every term positive for
    ``x > 0`` and ``Φ(x) = 1 - Φ(-x)`` below zero; absolute accuracy about 1e-27.

    The series' rounding can pass 1 in the far tail, so its value is clamped to 1, and the reflection then stays
    at 0 or above: a probability never leaves ``[0, 1]`` (review F5, owner ruling 2026-12-02).
    """

    with localcontext(core.NUMERIC_CONTEXT):
        if x < 0:
            return 1 - normal_cdf(-x)
        if x > CDF_BOUND:
            return Decimal(1)
        density = (-(x * x) / 2).exp() / (2 * PI).sqrt()
        square, term, total, n = x * x, x, x, 0
        while term > total * Decimal("1e-32"):
            n += 1
            term = term * square / (2 * n + 1)
            total += term
        return min(Decimal(1), Decimal("0.5") + density * total)


@_fixed
def normal_quantile(p: Decimal) -> Decimal:
    """Φ⁻¹, by bisection on :func:`normal_cdf` over ``[-40, 40]``, for ``p`` in ``[1e-15, 1 - 1e-15]`` only.

    Φ's absolute error, about 1e-27, moves the quantile by about 1e-27 / φ(x): below 1e-12 within that domain
    (about 2e-13 at its bounds), but about 1 at ``p = 1e-28``. Outside it the quantile refuses (review N4, owner
    ruling 2026-12-02). The DSR asks only for ``p = 1 - 1/N`` and ``1 - 1/(N e)``, at least 1/2.
    """

    with localcontext(core.NUMERIC_CONTEXT):
        if not QUANTILE_DOMAIN <= p <= 1 - QUANTILE_DOMAIN:
            raise TrendEngineRefused("DSR_REFUSED", "a normal quantile needs 1e-15 <= p <= 1 - 1e-15")
        low, high = -CDF_BOUND, CDF_BOUND
        while high - low > QUANTILE_TOLERANCE:
            middle = (low + high) / 2
            if normal_cdf(middle) < p:
                low = middle
            else:
                high = middle
        return (low + high) / 2


def _dsr_variance_factor(ratio: Decimal, skewness: Decimal, kurtosis: Decimal) -> Decimal:
    """``1 - γ3 SR + (γ4 - 1) / 4 SR²``, the expression under the DSR's square root (V8 §7)."""

    return 1 - skewness * ratio + (kurtosis - 1) / 4 * ratio**2


@_fixed
def deflated_sharpe_ratio(returns: Sequence[Decimal | None], trial_sharpes: Sequence[Decimal | None]) -> dict[str, Any]:
    """Policy V8 §7's DSR of one configuration on one venue at ``base``, reported and never a gate.

    ``returns`` are the configuration's simple daily NAV returns over its span; ``trial_sharpes`` the daily Sharpe
    ratios of every trial in the ledger on that venue at ``base``, the configuration's own included, ``None`` where
    undefined. Undefined trials are left out of ``N`` and ``V`` and counted.
    """

    with localcontext(core.NUMERIC_CONTEXT):
        defined = [value for value in trial_sharpes if value is not None]
        excluded = len(trial_sharpes) - len(defined)
        record: dict[str, Any] = {"trials": len(defined), "trials_excluded": excluded, "observations": len(returns)}
        own = sharpe(returns, annualized=False)
        record.update(sharpe=own.as_record(), sr0=None, skewness=None, kurtosis=None, value=None, reason=None)
        if not defined:
            record["reason"] = DSR_NO_TRIALS
            return record
        if own.value is None:
            record["reason"] = DSR_UNDEFINED_SHARPE
            return record
        values = [value for value in returns if value is not None]
        count = Decimal(len(values))
        mean = _mean(values)
        moments = [sum(((value - mean) ** power for value in values), Decimal(0)) / count for power in (2, 3, 4)]
        skewness = moments[1] / (moments[0] * moments[0].sqrt())
        kurtosis = moments[2] / moments[0] ** 2
        trials = len(defined)
        if trials == 1:
            sr0 = Decimal(0)
        else:
            variance = sum(((value - _mean(defined)) ** 2 for value in defined), Decimal(0)) / Decimal(trials - 1)
            expected_max = (1 - EULER_GAMMA) * normal_quantile(1 - Decimal(1) / Decimal(trials)) + EULER_GAMMA * normal_quantile(
                1 - Decimal(1) / (Decimal(trials) * Decimal(1).exp())
            )
            sr0 = variance.sqrt() * expected_max
        ratio = own.value
        under_root = _dsr_variance_factor(ratio, skewness, kurtosis)
        record.update(sr0=_number(sr0), skewness=_number(skewness), kurtosis=_number(kurtosis))
        if under_root <= 0:
            record["reason"] = DSR_NOT_POSITIVE
            return record
        z = (ratio - sr0) * (Decimal(len(values)) - 1).sqrt() / under_root.sqrt()
        record["value"] = _number(normal_cdf(z))
        return record
