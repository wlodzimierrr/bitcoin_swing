"""RBT-102 ``IMPLEMENT_TREND_CORE_V1``: the decision owner of ``swing_v2.0`` (Rulebook v2.0).

This module owns the strategy's decision rules and nothing else:

- the four breakout sub-rules and their channels (§5);
- the trend signal ``s`` (§6);
- the volatility estimate ``σ̂`` and its scale ``v`` (§7, §8);
- the target exposure ``w*`` and the NAV stop's zero target (§8, §11);
- the rebalancing triggers and the order ``Δ`` (§9, §10);
- the benchmarks' order rules (§19).

**Declared input surface (policy V8 §5).** The only market input it accepts is
the venue's daily series: complete ``1d`` :class:`OhlcvBar` records of one
venue, each derived by the BTC-040 owner and available by the decision instant.
It reads only their identity, ``timestamp``, ``ingested_at`` and ``close``. The
rest of a decision is the run's own account state (the quantity held, cash,
whether the NAV stop is in force), which the replay engine owns. It imports no
data source, feature owner, database or file access.

**Numbers.** Every computation runs under :data:`NUMERIC_CONTEXT`, whatever
the caller's context, and nothing missing becomes a zero: a quantity that is
not yet defined is ``None``.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_EVEN, Context, Decimal, DivisionByZero, InvalidOperation, Overflow, localcontext
from typing import Any

from btc_predictor.data.ohlcv import OhlcvBar

RULEBOOK_ID = "RULEBOOK_V2_0_TREND_CORE"
STRATEGY_VERSION = "swing_v2.0"
POLICY_ID = "RESEARCH_BACKTEST_POLICY_V8"
DECISION_OWNER_VERSION = "SWING_V2_0_TREND_CORE_DECISION_V1"

# RBT-102's one fixed numeric context (Rulebook v2.0 §11): 28 significant digits, round half even, and the
# default traps. It is Python's default arithmetic, which every reused owner (BTC-040, BTC-181, ExecutionCosts)
# has been tested under, fixed here so that no caller's context can change a result.
NUMERIC_CONTEXT = Context(
    prec=28,
    rounding=ROUND_HALF_EVEN,
    Emin=-999999,
    Emax=999999,
    capitals=1,
    clamp=0,
    flags=[],
    traps=[InvalidOperation, DivisionByZero, Overflow],
)

DAILY_TIMEFRAME = "1d"
DAY = timedelta(days=1)

# Rulebook v2.0 §16: the three OWNER_FIXED values, and the conventions
LADDER = (20, 40, 80, 160)
SIGMA_STAR = Decimal("0.50")
VOLATILITY_WINDOW = 60
ANNUALIZATION_DAYS = 365
BAND = Decimal("0.10")
MAXIMUM_EXPOSURE = Decimal("1")
CORE_MULTIPLIER = Decimal("1")  # Q for the core alone (§8): no add-on is kept

IN = "IN"
OUT = "OUT"

# §17 decision outcomes, in the order they are checked
NO_DECISION_INCOMPLETE_DAY = "NO_DECISION_INCOMPLETE_DAY"
WARM_UP = "WARM_UP"
ORDER = "ORDER"
NO_ORDER_ZERO_QUANTITY = "NO_ORDER_ZERO_QUANTITY"
HOLD_WITHIN_BAND = "HOLD_WITHIN_BAND"
DECISION_OUTCOMES = (NO_DECISION_INCOMPLETE_DAY, WARM_UP, ORDER, NO_ORDER_ZERO_QUANTITY, HOLD_WITHIN_BAND)

# §9 triggers, and §19's benchmark order at the trading start's decision and each later one until a fill
STATE_CHANGE = "STATE_CHANGE"
BAND_TRIGGER = "BAND"
ZERO_TARGET = "ZERO_TARGET"
FIRST_ORDER = "BENCHMARK_FIRST_ORDER"
TRIGGERS = (STATE_CHANGE, BAND_TRIGGER, ZERO_TARGET, FIRST_ORDER)

# the strategy and the §19 benchmarks
CORE = "CORE"
B1 = "B1_BUY_AND_HOLD"
B2 = "B2_VOLATILITY_SCALED_BUY_AND_HOLD"
B3 = "B3_CONSTANT_EXPOSURE"
STRATEGY_KINDS = (CORE, B1, B2, B3)
BENCHMARK_KINDS = (B1, B2, B3)

# RBT-104: the add-ons a core may carry (Rulebook v2.0 §14), each a multiplier ``q_i ∈ [0, 1]`` whose owner lies
# outside this module, which still reads only the venue's bars. The order is Rulebook v2.0 §14's.
A1 = "A1"
A2 = "A2"
A3 = "A3"
A4 = "A4"
A5 = "A5"  # the one sizing alternative (§14): its size replaces v rather than multiplying the target
ADDONS = (A1, A2, A3, A4, A5)


class TrendCoreRefused(ValueError):
    """The decision owner refuses an input outside its declared surface, or an impossible state."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code


def _decimal(value: Any, what: str) -> Decimal:
    if type(value) is not Decimal or not value.is_finite():
        raise TrendCoreRefused("NUMBER_REFUSED", f"{what} must be a finite Decimal")
    return value


def _utc(value: Any, what: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() != timedelta(0):
        raise TrendCoreRefused("INSTANT_REFUSED", f"{what} must be a UTC instant")
    return value.astimezone(UTC)


def decision_instant(value: datetime) -> datetime:
    """A decision instant: a UTC midnight (§4)."""

    instant = _utc(value, "the decision instant")
    if (instant.hour, instant.minute, instant.second, instant.microsecond) != (0, 0, 0, 0):
        raise TrendCoreRefused("INSTANT_REFUSED", "a decision instant is 00:00 UTC")
    return instant


@dataclass(frozen=True)
class TrendCoreParameters:
    """The three free choices of §16. Their Rulebook values are the defaults; policy V8 §8's sensitivity
    variants change one at a time, never for selection."""

    ladder: tuple[int, ...] = LADDER
    sigma_star: Decimal = SIGMA_STAR
    volatility_window: int = VOLATILITY_WINDOW

    def __post_init__(self) -> None:
        ladder = self.ladder
        if (
            type(ladder) is not tuple
            or not ladder
            or any(type(lookback) is not int or lookback < 2 or lookback % 2 for lookback in ladder)
            or list(ladder) != sorted(set(ladder))
        ):
            raise TrendCoreRefused("PARAMETER_REFUSED", "the ladder is distinct, increasing, even lookbacks of at least 2 bars")
        if _decimal(self.sigma_star, "the risk budget") <= 0:
            raise TrendCoreRefused("PARAMETER_REFUSED", "the risk budget is positive")
        if type(self.volatility_window) is not int or self.volatility_window < 2:
            raise TrendCoreRefused("PARAMETER_REFUSED", "the volatility window is at least 2 returns")

    def as_record(self) -> dict[str, Any]:
        with localcontext(NUMERIC_CONTEXT):  # review F3: a record never depends on the caller's context
            return {
                "ladder": list(self.ladder),
                "exit_channels": [lookback // 2 for lookback in self.ladder],
                "sigma_star": str(self.sigma_star),
                "volatility_window": self.volatility_window,
                "annualization_days": ANNUALIZATION_DAYS,
                "band": str(BAND),
                "maximum_exposure": str(MAXIMUM_EXPOSURE),
            }


RULEBOOK_PARAMETERS = TrendCoreParameters()


@dataclass(frozen=True)
class SubRule:
    """One sub-rule after a decision: its lookback, its state and the channels it was evaluated against."""

    lookback: int
    defined: bool
    state: str
    entry_channel: Decimal | None
    exit_channel: Decimal | None
    changed: bool

    def as_record(self) -> dict[str, Any]:
        with localcontext(NUMERIC_CONTEXT):  # review F3
            return {
                "lookback": self.lookback,
                "defined": self.defined,
                "state": self.state,
                "entry_channel": None if self.entry_channel is None else str(self.entry_channel),
                "exit_channel": None if self.exit_channel is None else str(self.exit_channel),
                "changed": self.changed,
            }


@dataclass(frozen=True)
class Signal:
    """What the daily series says at one decision: the sub-rules, ``s``, ``σ̂`` and ``v``."""

    instant: datetime
    bar_date: date
    close: Decimal
    sub_rules: tuple[SubRule, ...]
    share: Decimal | None
    returns_formed: int
    volatility: Decimal | None
    scale: Decimal | None

    @property
    def changed(self) -> bool:
        return any(rule.changed for rule in self.sub_rules)

    @property
    def defined(self) -> bool:
        """Every sub-rule and ``σ̂`` defined: the trading start's condition (§13)."""

        return self.share is not None and self.volatility is not None


def _venue_identity(bar: OhlcvBar) -> tuple[str, str, str]:
    return (bar.exchange, bar.symbol, bar.provider)


def _daily_bar(bar: Any, instant: datetime, identity: tuple[str, str, str] | None) -> OhlcvBar:
    """One bar the owner reads, held to its declared surface: a complete daily bar of the run's venue, closed and
    available by the decision instant."""

    if type(bar) is not OhlcvBar:
        raise TrendCoreRefused("INPUT_SURFACE_REFUSED", "the decision owner reads only the venue's OhlcvBar daily bars")
    if bar.timeframe != DAILY_TIMEFRAME:
        raise TrendCoreRefused("INPUT_SURFACE_REFUSED", f"the decision owner reads daily bars, not {bar.timeframe!r}")
    if identity is not None and _venue_identity(bar) != identity:
        raise TrendCoreRefused("INPUT_SURFACE_REFUSED", "the daily series belongs to one venue; no splicing or fallback")
    start = _utc(bar.timestamp, "a daily bar's start")
    if (start.hour, start.minute, start.second, start.microsecond) != (0, 0, 0, 0):
        raise TrendCoreRefused("INPUT_SURFACE_REFUSED", "a daily bar starts at 00:00 UTC")
    if start + DAY > instant or _utc(bar.ingested_at, "a daily bar's availability") > instant:
        raise TrendCoreRefused("POINT_IN_TIME_REFUSED", f"the daily bar of {start.date()} is not available at {instant.isoformat()}")
    if _decimal(bar.close, "a daily close") <= 0:
        raise TrendCoreRefused("INPUT_SURFACE_REFUSED", "a daily close is positive")
    return bar


def evaluate_signal(
    daily_bars: Sequence[OhlcvBar],
    *,
    instant: datetime,
    previous: Sequence[SubRule] | None,
    parameters: TrendCoreParameters = RULEBOOK_PARAMETERS,
) -> Signal:
    """The signal at a decision whose latest bar is day ``D = instant - 1 day`` (§4-§7).

    ``daily_bars`` is the daily series available at ``instant``, in time order; its last bar must be day ``D``,
    since a decision is made only when day ``D`` has a complete daily bar (§4). ``previous`` is every sub-rule
    after the last decision, or ``None`` before the first; a sub-rule not yet evaluated is ``OUT``.
    """

    with localcontext(NUMERIC_CONTEXT):
        moment = decision_instant(instant)
        if not isinstance(parameters, TrendCoreParameters):
            raise TrendCoreRefused("PARAMETER_REFUSED", "the parameters are TrendCoreParameters")
        series = tuple(daily_bars)
        if not series:
            raise TrendCoreRefused("INPUT_SURFACE_REFUSED", "a decision needs day D's complete daily bar")
        latest = _daily_bar(series[-1], moment, None)
        identity = _venue_identity(latest)
        if latest.timestamp + DAY != moment:
            raise TrendCoreRefused("POINT_IN_TIME_REFUSED", "the latest daily bar is not day D, the day the instant ends")
        if previous is not None and tuple(rule.lookback for rule in previous) != parameters.ladder:
            raise TrendCoreRefused("STATE_REFUSED", "the previous sub-rules are not this ladder's")
        k = len(series) - 1  # the latest bar's index; k bars precede it
        closes: dict[int, Decimal] = {}
        later = latest.timestamp + DAY
        for index in range(k, max(0, k - max(parameters.ladder)) - 1, -1):  # every bar a channel can read
            bar = _daily_bar(series[index], moment, identity)
            if bar.timestamp >= later:
                raise TrendCoreRefused("INPUT_SURFACE_REFUSED", "the daily series is in strictly increasing time order")
            later = bar.timestamp
            closes[index] = bar.close
        c_k = closes[k]
        rules: list[SubRule] = []
        for position, lookback in enumerate(parameters.ladder):
            before = OUT if previous is None else previous[position].state
            if before not in (IN, OUT):
                raise TrendCoreRefused("STATE_REFUSED", "a sub-rule is IN or OUT")
            if k < lookback:  # §5: defined once at least L complete bars precede c_k
                if before != OUT:
                    raise TrendCoreRefused("STATE_REFUSED", "a sub-rule is OUT until it is defined")
                rules.append(SubRule(lookback, False, OUT, None, None, False))
                continue
            entry = max(closes[index] for index in range(k - lookback, k))
            exit_ = min(closes[index] for index in range(k - lookback // 2, k))
            state = before
            if before == OUT and c_k > entry:
                state = IN
            elif before == IN and c_k < exit_:
                state = OUT
            rules.append(SubRule(lookback, True, state, entry, exit_, state != before))
        share = None
        if all(rule.defined for rule in rules):
            share = Decimal(sum(1 for rule in rules if rule.state == IN)) / Decimal(len(rules))
        returns = _latest_returns(series, k, moment, identity, parameters.volatility_window)
        volatility = scale = None
        if len(returns) == parameters.volatility_window:
            volatility = Decimal(ANNUALIZATION_DAYS).sqrt() * _sample_sd(returns)
            scale = Decimal(1) if volatility <= parameters.sigma_star else parameters.sigma_star / volatility
        return Signal(moment, latest.timestamp.date(), c_k, tuple(rules), share, len(returns), volatility, scale)


def _latest_returns(series: Sequence[OhlcvBar], k: int, instant: datetime, identity: tuple[str, str, str], wanted: int) -> list[Decimal]:
    """The latest ``wanted`` formed one-day log returns, newest first (§7): a return needs bars on consecutive
    calendar days, so none spans an incomplete day."""

    returns: list[Decimal] = []
    index = k
    later = _daily_bar(series[k], instant, identity)
    while index > 0 and len(returns) < wanted:
        earlier = _daily_bar(series[index - 1], instant, identity)
        if earlier.timestamp >= later.timestamp:
            raise TrendCoreRefused("INPUT_SURFACE_REFUSED", "the daily series is in strictly increasing time order")
        if later.timestamp - earlier.timestamp == DAY:
            returns.append((later.close / earlier.close).ln())
        later, index = earlier, index - 1
    return returns


def _sample_sd(values: Sequence[Decimal]) -> Decimal:
    """The sample standard deviation, divisor ``n - 1`` (§7)."""

    count = Decimal(len(values))
    mean = sum(values, Decimal(0)) / count
    return (sum(((value - mean) ** 2 for value in values), Decimal(0)) / (count - 1)).sqrt()


@dataclass(frozen=True)
class Strategy:
    """The core, or one §19 benchmark. B3 carries its target, ``min(ē, 1)``, fixed before its run.

    RBT-104: the core may carry add-ons (§14), named in §14's order. A strategy without one records exactly as
    before, so the core's results do not change."""

    kind: str
    constant_target: Decimal | None = None
    addons: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.kind not in STRATEGY_KINDS:
            raise TrendCoreRefused("STRATEGY_REFUSED", f"unknown strategy {self.kind!r}")
        if self.kind == B3:
            target = self.constant_target
            if type(target) is not Decimal or not target.is_finite() or not Decimal(0) <= target <= MAXIMUM_EXPOSURE:
                raise TrendCoreRefused("STRATEGY_REFUSED", "B3's target min(ē, 1) lies in [0, 1]")
        elif self.constant_target is not None:
            raise TrendCoreRefused("STRATEGY_REFUSED", "only B3 has a constant target")
        addons = self.addons
        if type(addons) is not tuple or any(addon not in ADDONS for addon in addons) or list(addons) != sorted(set(addons), key=ADDONS.index):
            raise TrendCoreRefused("STRATEGY_REFUSED", "the add-ons are distinct known add-ons, in Rulebook v2.0 §14's order")
        if addons and self.kind != CORE:
            raise TrendCoreRefused("STRATEGY_REFUSED", "only the core carries add-ons")

    def as_record(self) -> dict[str, Any]:
        with localcontext(NUMERIC_CONTEXT):  # review F3
            record: dict[str, Any] = {"kind": self.kind, "constant_target": None if self.constant_target is None else str(self.constant_target)}
            if self.addons:
                record["addons"] = list(self.addons)
            return record


CORE_STRATEGY = Strategy(CORE)


def account_at(close: Decimal, *, quantity: Decimal, cash: Decimal, nav_stop: bool) -> tuple[Decimal, bool, Decimal | None]:
    """At a decision: NAV marked at ``c_k``, whether the NAV stop is then in force, and the exposure ``w``.

    The stop comes into force when NAV at a decision is zero or below, and stays for the rest of the run (§11).
    ``w`` is not computed when NAV is zero or below (§9).
    """

    with localcontext(NUMERIC_CONTEXT):
        price = _decimal(close, "the close")
        if price <= 0:
            raise TrendCoreRefused("STATE_REFUSED", "a close is positive")
        held = _decimal(quantity, "the quantity held")
        if held < 0:
            raise TrendCoreRefused("STATE_REFUSED", "the quantity held is never negative")
        balance = _decimal(cash, "cash")
        if type(nav_stop) is not bool:
            raise TrendCoreRefused("STATE_REFUSED", "the NAV stop is a boolean")
        nav = balance + held * price
        exposure = held * price / nav if nav > 0 else None
        return nav, nav_stop or nav <= 0, exposure


@dataclass(frozen=True)
class OrderDecision:
    """A decision from the trading start on: the account at ``c_k``, the target, the triggers and ``Δ``."""

    nav: Decimal
    nav_stop: bool
    exposure: Decimal | None
    multiplier: Decimal
    target: Decimal
    triggers: tuple[str, ...]
    delta: Decimal | None
    outcome: str


def order_decision(
    strategy: Strategy,
    signal: Signal,
    *,
    quantity: Decimal,
    cash: Decimal,
    nav_stop: bool,
    filled: bool,
    multiplier: Decimal = CORE_MULTIPLIER,
    size: Decimal | None = None,
    addon_changed: bool = False,
) -> OrderDecision:
    """The order rule at a decision from the trading start (§8-§11, §19).

    ``nav_stop`` is whether the NAV stop was already in force; it comes into force here when NAV at this
    decision is zero or below, and stays (§11). ``filled`` is whether the strategy has had a fill, which ends a
    benchmark's first-order rule (§19). ``multiplier`` is ``Q``, the product of the core's add-on multipliers at
    this decision (§8, §14), each from its own owner: 1 for a strategy without an add-on, and in ``[0, 1]``.

    RBT-104, add-on A5 (spec ``A5_PYRAMID_SIZING_V1`` §2, §7): for a core carrying A5, and only for one, ``size``
    is A5's size fraction, which replaces ``v`` in the target, and ``addon_changed`` is A5's own state change, a
    tranche earned, which §9 lets an add-on's spec add to trigger 1. Without them the rule is exactly as before.
    """

    with localcontext(NUMERIC_CONTEXT):
        if not isinstance(strategy, Strategy) or not isinstance(signal, Signal):
            raise TrendCoreRefused("STATE_REFUSED", "an order decision takes a Strategy and a Signal")
        if not signal.defined:
            raise TrendCoreRefused("STATE_REFUSED", "orders start at the trading start, once the signal is defined")
        if type(filled) is not bool:
            raise TrendCoreRefused("STATE_REFUSED", "the fill flag is a boolean")
        if type(multiplier) is not Decimal or not multiplier.is_finite() or not Decimal(0) <= multiplier <= MAXIMUM_EXPOSURE:
            raise TrendCoreRefused("STATE_REFUSED", "an add-on multiplier Q lies in [0, 1]")
        if not strategy.addons and multiplier != CORE_MULTIPLIER:
            raise TrendCoreRefused("STATE_REFUSED", "a strategy without an add-on has Q = 1")
        if type(addon_changed) is not bool:
            raise TrendCoreRefused("STATE_REFUSED", "an add-on's own state change is a boolean")
        if (A5 in strategy.addons) != (size is not None) or (addon_changed and A5 not in strategy.addons):
            raise TrendCoreRefused("STATE_REFUSED", "a size in place of v, and an add-on's own state change, are A5's alone, and A5 gives both")
        if size is not None and (type(size) is not Decimal or not size.is_finite() or not Decimal(0) <= size <= MAXIMUM_EXPOSURE):
            raise TrendCoreRefused("STATE_REFUSED", "A5's size lies in [0, 1]")
        close = signal.close
        nav, stop, exposure = account_at(close, quantity=quantity, cash=cash, nav_stop=nav_stop)
        held = quantity
        share, scale = signal.share, signal.scale
        if share is None or scale is None:  # unreachable: signal.defined
            raise TrendCoreRefused("STATE_REFUSED", "orders start at the trading start, once the signal is defined")
        if stop:
            target = Decimal(0)
        elif strategy.kind == CORE:
            target = share * (scale if size is None else size) * multiplier  # A5's size replaces v (§14)
        elif strategy.kind == B1:
            target = MAXIMUM_EXPOSURE
        elif strategy.kind == B2:
            target = scale
        else:
            target = _decimal(strategy.constant_target, "B3's target")
        if not Decimal(0) <= target <= MAXIMUM_EXPOSURE:  # unreachable: s, v, Q and B3's target lie in [0, 1]
            raise TrendCoreRefused("STATE_REFUSED", "the target lies in [0, 1]")
        banded = exposure is not None and abs(target - exposure) >= BAND
        triggers: list[str] = []
        if strategy.kind == CORE:
            if signal.changed or addon_changed:  # §9 trigger 1: a sub-rule's change, or A5's own (§14)
                triggers.append(STATE_CHANGE)
            if banded:
                triggers.append(BAND_TRIGGER)
            if target == 0 and held > 0:
                triggers.append(ZERO_TARGET)
        elif stop:  # §19: the NAV stop overrides every benchmark's order rule
            if held > 0:
                triggers.append(ZERO_TARGET)
        elif not filled:
            triggers.append(FIRST_ORDER)
        elif strategy.kind != B1 and banded:
            triggers.append(BAND_TRIGGER)
        if not triggers:
            return OrderDecision(nav, stop, exposure, multiplier, target, (), None, HOLD_WITHIN_BAND)
        delta = -held if target == 0 else target * nav / close - held  # §10: q* = w* NAV / c_k
        outcome = ORDER if delta != 0 else NO_ORDER_ZERO_QUANTITY
        return OrderDecision(nav, stop, exposure, multiplier, target, tuple(triggers), delta, outcome)
