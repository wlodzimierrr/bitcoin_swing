"""RBT-102 ``IMPLEMENT_TREND_CORE_V1``: the target-exposure replay engine of ``swing_v2.0`` (Rulebook v2.0).

The BTC-180 engine sizes an entry only from a structural stop and a risk
budget, so a target-exposure strategy cannot use it (RBT-101 Implementation
Notes). This engine owns the replay clock, fills, costs, carry and accounting
of Rulebook v2.0 §3-§13 and §17; the decisions are the decision owner's
(:mod:`trend_core`). It reuses, never copies:

- daily bars from the BTC-040 owner ``build_canonical_market_bars``, through
  RBT-001's ``replay_market_bars_at`` with the decision instant as the
  point-in-time cutoff and the RBT-001 window guard (the holdout stays shut);
- the BTC-181 cost ladder ``REALISTIC_COST_MODEL_V1`` (a resolved
  :class:`CostProfile`);
- ``ExecutionCosts``' fill price, fee and carry arithmetic.

**The clock (§4, §10, §11).** Hourly bars are replayed in time order. Each
calendar-day instant ``D+1 00:00`` from the data window's first day to the
window's end instant is a decision instant. At it, in this order:

1. every bar that closes by the instant has been replayed: on each, the carry
   on the quantity held entering it, then a pending order's fill at its open;
2. an order still pending lapses (``LAPSED_NO_BAR``);
3. day ``D``'s day-end NAV is marked at the last hourly close;
4. day ``D``'s daily bar is derived; without one there is no decision;
5. otherwise the decision owner decides; an order fills at the open of the
   first bar that starts at or after the instant and before the next one,
   except at the window's end instant (``NOT_FILLED_WINDOW_END``).

No bar that starts at or after the window's end instant is accepted, so a
development run reads nothing from 2026.

**RBT-104: add-on A1** (spec ``A1_FUTURES_BASIS_HAIRCUT_V1``,
``docs/strategy/swing_v2_0_addon_a1_futures_basis_haircut_v1.md``). Its owner,
:func:`a1_state`, reads only futures-basis rows. It computes the basis z-score
through the Phase-1 owner ``futures_basis_health``, unchanged. Where that
owner's rounded arithmetic gives a z for an exactly constant history, an exact
check drops A1 out for zero variance (owner ruling on code review F1). A run of
a core carrying A1 takes A1's state at each decision instant and applies its
multiplier as ``Q`` at each decision from the trading start; its records carry
that state. A run without an add-on records exactly as before.

**RBT-104: add-on A2** (spec ``A2_FUNDING_EXTREME_HAIRCUT_V1``,
``docs/strategy/swing_v2_0_addon_a2_funding_extreme_haircut_v1.md``). Its owner,
:func:`a2_state`, reads only funding rows. It computes the z-score of the
7-day average funding rate through the Phase-1 owner ``funding_health``,
unchanged, and checks a constant history exactly, as A1 does. A core carries at
most one add-on here: none has been kept, so each is tested alone.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import accumulate, groupby
from typing import Any

from btc_predictor.backtest.costs import COST_PROFILES, CostProfile
from btc_predictor.backtest.engine import validate_backtest_bars
from btc_predictor.data import OhlcvBar
from btc_predictor.data.derivatives import FundingRate, FuturesBasis
from btc_predictor.features.positioning import funding_health, futures_basis_health
from btc_predictor.portfolio.account import BUY_SIDE, SELL_SIDE
from btc_predictor.research_backtest import trend_core as core
from btc_predictor.research_backtest.replay_inputs import (
    DATA_WINDOW,
    REPLAY_SOURCE_TIMEFRAME,
    REPLAY_VENUES,
    ReplayInputRefused,
    ReplayWindow,
    canonical_decimal,
    modelled_bar_available_at,
    replay_market_bars_at,
    require_replay_window,
)

ENGINE_VERSION = "SWING_V2_0_TARGET_EXPOSURE_ENGINE_V1"
STARTING_NAV = Decimal("100000")  # §11: a convention; results do not depend on it
DAY = core.DAY
with localcontext(core.NUMERIC_CONTEXT):
    HOUR_DAYS = Decimal(1) / Decimal(24)  # §10: an hourly bar's share of a day's carry
AFFORDABLE_STEPS = 64  # a bound on the ulp steps that bring a reduced buy within cash; never reached in practice

# §17 fill outcomes
FILLED = "FILLED"
BUY_REDUCED_BY_CASH = "BUY_REDUCED_BY_CASH"
BUY_SKIPPED_NO_CASH = "BUY_SKIPPED_NO_CASH"
LAPSED_NO_BAR = "LAPSED_NO_BAR"
NOT_FILLED_WINDOW_END = "NOT_FILLED_WINDOW_END"
FILL_OUTCOMES = (FILLED, BUY_REDUCED_BY_CASH, BUY_SKIPPED_NO_CASH, LAPSED_NO_BAR, NOT_FILLED_WINDOW_END)
TRADED = (FILLED, BUY_REDUCED_BY_CASH)

# §17: every decision record carries these fields; one not computed at that instant is null, never a zero
RECORD_FIELDS = (
    "instant",
    "day",
    "outcome",
    "latest_bar_date",
    "close",
    "sub_rules",
    "share",
    "returns_formed",
    "volatility",
    "scale",
    "nav",
    "nav_stop",
    "exposure",
    "multiplier",
    "target",
    "triggers",
    "delta",
    "fill",
)


# --- RBT-104: add-on A1, the futures-basis haircut (spec A1_FUTURES_BASIS_HAIRCUT_V1) ------------------------------

A1_SPEC_VERSION = "A1_FUTURES_BASIS_HAIRCUT_V1"
A1_HISTORY_DAYS = 180  # spec §5, §11: INHERITED, futures_basis_health's window
A1_MINIMUM_HISTORY = 2160  # spec §5, §11: OWNER_FIXED 2026-12-04, half the window's 4,320 hours
A1_THRESHOLD = Decimal(2)  # spec §2: q = 0.5 when z >= 2, whatever the basis's sign (owner ruling on review F1)
A1_HAIRCUT = Decimal("0.5")
A1_NO_HAIRCUT = Decimal(1)
A1_STALENESS = timedelta(hours=24)  # spec §4: fresh only when D - 24 hours < t_D <= D
A1_INPUT_MISSING = "A1_INPUT_MISSING"
A1_INPUT_STALE = "A1_INPUT_STALE"
A1_INSUFFICIENT_HISTORY = "A1_INSUFFICIENT_HISTORY"
A1_ZERO_VARIANCE = "A1_ZERO_VARIANCE"
A1_REASONS = (A1_INPUT_MISSING, A1_INPUT_STALE, A1_INSUFFICIENT_HISTORY, A1_ZERO_VARIANCE)
A1_RECORD_FIELD = "a1"  # a record of a run carrying A1 holds its state (spec §9); null where A1 is not evaluated
A1_STATE_FIELDS = ("multiplier", "zscore", "observation_time", "history_count", "reason")
_OWNER_REASONS = {  # the owner's reason codes, as spec §6 names them
    "FUTURES_BASIS_INSUFFICIENT_HISTORY": A1_INSUFFICIENT_HISTORY,
    "FUTURES_BASIS_ZERO_VARIANCE": A1_ZERO_VARIANCE,
}


def a1_parameters() -> dict[str, Any]:
    """A1's parameters (spec §11), as its configuration binds them."""

    with localcontext(core.NUMERIC_CONTEXT):
        return {
            "spec_version": A1_SPEC_VERSION,
            "history_days": A1_HISTORY_DAYS,
            "minimum_history": A1_MINIMUM_HISTORY,
            "threshold": str(A1_THRESHOLD),
            "haircut": str(A1_HAIRCUT),
            "staleness_hours": A1_STALENESS // timedelta(hours=1),
            "rebalance_trigger": False,
        }


@dataclass(frozen=True)
class A1State:
    """A1 at one decision instant (spec §4-§6, §9): its multiplier, and why it dropped out when it did."""

    multiplier: Decimal
    zscore: Decimal | None
    observation_time: datetime | None
    history_count: int | None
    reason: str | None

    def as_record(self) -> dict[str, Any]:
        with localcontext(core.NUMERIC_CONTEXT):
            return {
                "multiplier": _number(self.multiplier),
                "zscore": _number(self.zscore),
                "observation_time": _iso(self.observation_time),
                "history_count": self.history_count,
                "reason": self.reason,
            }


class _BasisRows:
    """The basis rows in observation-time order, so each decision reads only the rows its z-score can reach."""

    def __init__(self, rows: Sequence[FuturesBasis]) -> None:
        if not isinstance(rows, Sequence) or any(type(row) is not FuturesBasis for row in rows):
            raise TrendEngineRefused("ADDON_REFUSED", "A1 reads futures-basis rows only (spec §3)")
        self.rows = tuple(sorted(rows, key=lambda row: row.as_record()["observation_time"]))
        self.times = [row.as_record()["observation_time"] for row in self.rows]
        self.visible_from = min((max(row.observation_time, row.available_at) for row in self.rows), default=None)
        # the latest availability among each row and every earlier one: when it is at or before D, D reads every
        # row up to t_D, so the owner's outcome depends on t_D's row alone and is computed once for it
        self.available_through = list(accumulate((row.available_at for row in self.rows), max))
        self.outcomes: dict[int, tuple[Decimal | None, str | None, int]] = {}

    def state(self, instant: datetime) -> A1State:
        missing = A1State(A1_NO_HAIRCUT, None, None, None, A1_INPUT_MISSING)
        if self.visible_from is None or instant < self.visible_from:
            return missing  # spec §6: no basis row is available at or before D
        # spec §4: t_D is the latest observation at or before D among the rows available at D, fresh or not (owner
        # ruling on code review F2: a stale record still carries t_D, the history's count and z when it is defined)
        high = bisect_right(self.times, instant)
        index = high - 1
        while index >= 0 and self.rows[index].available_at > instant:
            index -= 1
        if index < 0:  # unreachable: visible_from says a row is available at D
            return missing
        latest = self.rows[index].observation_time
        whole = self.available_through[index] <= instant
        outcome = self.outcomes.get(index) if whole else None
        if outcome is None:
            outcome = self._outcome(index, high, instant)
            if whole:
                self.outcomes[index] = outcome
        zscore, reason, count = outcome
        if not instant - A1_STALENESS < latest:  # spec §4: fresh only when D - 24 hours < t_D <= D
            # spec §6: A1 drops out; the record keeps t_D, the history's count and z when §5 defines it (§9)
            return A1State(A1_NO_HAIRCUT, zscore, latest, count, A1_INPUT_STALE)
        if reason is not None:
            return A1State(A1_NO_HAIRCUT, None, latest, count, reason)
        multiplier = A1_HAIRCUT if zscore >= A1_THRESHOLD else A1_NO_HAIRCUT  # spec §2: the Decimal, as computed
        return A1State(multiplier, zscore, latest, count, None)

    def _outcome(self, index: int, high: int, instant: datetime) -> tuple[Decimal | None, str | None, int]:
        """The owner's z-score at ``t_D``, its history's count and why it is undefined, if it is (spec §5-§6)."""

        latest = self.rows[index].observation_time
        # the owner reads the history [t_D - 180 days, t_D) and the average at t_D; no later row is available at D
        start = bisect_left(self.times, latest - timedelta(days=A1_HISTORY_DAYS))
        found = futures_basis_health(
            self.rows[start:high], as_of=instant, zscore_window_days=A1_HISTORY_DAYS, min_zscore_observations=A1_MINIMUM_HISTORY
        )
        if found.observation_time != latest:  # unreachable: the owner picks the latest observation available at D
            raise TrendEngineRefused("ADDON_REFUSED", "the basis owner read another observation than A1's latest")
        reasons = [_OWNER_REASONS[code] for code in found.reason_codes if code in _OWNER_REASONS]
        if len(reasons) != len(found.reason_codes) or len(reasons) > 1:  # unreachable: the current average exists
            raise TrendEngineRefused("ADDON_REFUSED", f"the basis owner gave reasons A1 does not name: {list(found.reason_codes)}")
        zscore = found.annualized_basis_zscore
        if reasons or zscore is None:
            return None, reasons[0] if reasons else A1_ZERO_VARIANCE, found.history_observation_count
        if self._constant_history(start, index, instant):
            # owner ruling on code review F1: every hourly average in H is exactly equal, so sd(H) = 0 and A1 drops
            # out (spec §5-§6), though the owner's rounded arithmetic left the history a spread and gave a z
            return None, A1_ZERO_VARIANCE, found.history_observation_count
        return zscore, None, found.history_observation_count

    def _constant_history(self, start: int, index: int, instant: datetime) -> bool:
        """Whether every hourly average in ``H`` is exactly equal (owner ruling on code review F1).

        ``H`` is the owner's: the rows available at ``D`` observed in ``[t_D - 180 days, t_D)``, averaged per
        observation time. Each average is an exact rational, so nothing rounds, and the check stops at the first
        hour whose average differs from the first hour's.
        """

        latest = self.times[index]
        records = (self.rows[position].as_record() for position in range(start, index))
        history = (
            record for record in records if record["observation_time"] < latest and record["available_at"] <= instant
        )
        averages = (
            _exact_mean([record["annualized_basis_rate"] for record in hour])
            for _, hour in groupby(history, key=lambda record: record["observation_time"])
        )
        first = next(averages, None)
        return all(average == first for average in averages)


def _exact_mean(values: Sequence[Decimal]) -> Fraction:
    """The arithmetic mean of Decimals as an exact rational, with no rounding."""

    return sum((Fraction(value) for value in values), Fraction(0)) / len(values)


def a1_states(rows: Sequence[FuturesBasis], instants: Sequence[datetime]) -> dict[datetime, A1State]:
    """A1's state at each decision instant (spec §3-§6), computed under the core's fixed numeric context.

    The rows are the frozen dataset's futures-basis rows under ``FUTURES_BASIS_CONTRACT_V1``, shared by every venue,
    so one evaluation serves every run of a plan. Each state reads only rows available at its instant.
    """

    with localcontext(core.NUMERIC_CONTEXT):
        basis = _BasisRows(rows)
        return {instant: basis.state(core.decision_instant(instant)) for instant in instants}


def a1_state(rows: Sequence[FuturesBasis], instant: datetime) -> A1State:
    """A1's state at one decision instant (spec §3-§6)."""

    return a1_states(rows, (instant,))[instant]


# --- RBT-104: add-on A2, the funding-extreme haircut (spec A2_FUNDING_EXTREME_HAIRCUT_V1) ---------------------------

A2_SPEC_VERSION = "A2_FUNDING_EXTREME_HAIRCUT_V1"
A2_AVERAGE_DAYS = 7  # spec §3, §11: INHERITED, funding_health's average window (t - 7 days, t]
A2_HISTORY_DAYS = 180  # spec §5, §11: INHERITED, funding_health's history window [t_D - 180 days, t_D)
A2_MINIMUM_HISTORY = 270  # spec §5, §11: OWNER_FIXED 2026-12-05, half the about 540 averages of the window
A2_THRESHOLD = Decimal(2)  # spec §2: q = 0.5 when z >= 2, whatever funding's sign; a low extreme never cuts
A2_HAIRCUT = Decimal("0.5")
A2_NO_HAIRCUT = Decimal(1)
A2_STALENESS = timedelta(hours=24)  # spec §4: fresh only when D - 24 hours < t_D <= D
A2_INPUT_MISSING = "A2_INPUT_MISSING"
A2_INPUT_STALE = "A2_INPUT_STALE"
A2_INSUFFICIENT_HISTORY = "A2_INSUFFICIENT_HISTORY"
A2_ZERO_VARIANCE = "A2_ZERO_VARIANCE"
A2_REASONS = (A2_INPUT_MISSING, A2_INPUT_STALE, A2_INSUFFICIENT_HISTORY, A2_ZERO_VARIANCE)  # spec §6's order
A2_RECORD_FIELD = "a2"  # a record of a run carrying A2 holds its state (spec §9); null where A2 is not evaluated
A2_STATE_FIELDS = A1_STATE_FIELDS  # spec §9 asks of A2 what A1's spec asks of A1
_FUNDING_OWNER_REASONS = {  # the owner's reason codes, as spec §6 names them
    "FUNDING_HEALTH_INSUFFICIENT_HISTORY": A2_INSUFFICIENT_HISTORY,
    "FUNDING_HEALTH_ZERO_VARIANCE": A2_ZERO_VARIANCE,
}
# the rows one owner call needs: those observed after t_D - 187 days. The history's earliest average, at
# t_D - 180 days, is the mean of the rows of the 7 days before it (the review of A2's spec, 2026-12-07)
A2_ROWS_DAYS = A2_HISTORY_DAYS + A2_AVERAGE_DAYS


def a2_parameters() -> dict[str, Any]:
    """A2's parameters (spec §11), as its configuration binds them."""

    with localcontext(core.NUMERIC_CONTEXT):
        return {
            "spec_version": A2_SPEC_VERSION,
            "average_days": A2_AVERAGE_DAYS,
            "history_days": A2_HISTORY_DAYS,
            "minimum_history": A2_MINIMUM_HISTORY,
            "threshold": str(A2_THRESHOLD),
            "haircut": str(A2_HAIRCUT),
            "staleness_hours": A2_STALENESS // timedelta(hours=1),
            "rebalance_trigger": False,
        }


@dataclass(frozen=True)
class A2State:
    """A2 at one decision instant (spec §4-§6, §9): its multiplier, and why it dropped out when it did."""

    multiplier: Decimal
    zscore: Decimal | None
    observation_time: datetime | None
    history_count: int | None
    reason: str | None

    def as_record(self) -> dict[str, Any]:
        with localcontext(core.NUMERIC_CONTEXT):
            return {
                "multiplier": _number(self.multiplier),
                "zscore": _number(self.zscore),
                "observation_time": _iso(self.observation_time),
                "history_count": self.history_count,
                "reason": self.reason,
            }


class _FundingRows:
    """The funding rows in observation-time order, so each decision reads only the rows its z-score can reach."""

    def __init__(self, rows: Sequence[FundingRate]) -> None:
        if not isinstance(rows, Sequence) or any(type(row) is not FundingRate for row in rows):
            raise TrendEngineRefused("ADDON_REFUSED", "A2 reads funding rows only (spec §3)")
        self.rows = tuple(sorted(rows, key=lambda row: row.as_record()["observation_time"]))
        self.times = [row.as_record()["observation_time"] for row in self.rows]
        self.visible_from = min((max(row.observation_time, row.available_at) for row in self.rows), default=None)
        # the latest availability among each row and every earlier one: when it is at or before D, D reads every
        # row up to t_D, so the owner's outcome depends on t_D's row alone and is computed once for it
        self.available_through = list(accumulate((row.available_at for row in self.rows), max))
        self.outcomes: dict[int, tuple[Decimal | None, str | None, int]] = {}

    def state(self, instant: datetime) -> A2State:
        missing = A2State(A2_NO_HAIRCUT, None, None, None, A2_INPUT_MISSING)
        if self.visible_from is None or instant < self.visible_from:
            return missing  # spec §6: no funding row is available at or before D
        # spec §4: t_D is the latest settlement at or before D among the rows available at D, fresh or not; a stale
        # record still carries t_D, the history's count and z when §5 defines it (spec §6, §9)
        high = bisect_right(self.times, instant)
        index = high - 1
        while index >= 0 and self.rows[index].available_at > instant:
            index -= 1
        if index < 0:  # unreachable: visible_from says a row is available at D
            return missing
        latest = self.rows[index].observation_time
        whole = self.available_through[index] <= instant
        outcome = self.outcomes.get(index) if whole else None
        if outcome is None:
            outcome = self._outcome(index, high, instant)
            if whole:
                self.outcomes[index] = outcome
        zscore, reason, count = outcome
        if not instant - A2_STALENESS < latest:  # spec §4: fresh only when D - 24 hours < t_D <= D
            # spec §6: A2 drops out; the record keeps t_D, the history's count and z when §5 defines it (§9)
            return A2State(A2_NO_HAIRCUT, zscore, latest, count, A2_INPUT_STALE)
        if reason is not None:
            return A2State(A2_NO_HAIRCUT, None, latest, count, reason)
        multiplier = A2_HAIRCUT if zscore >= A2_THRESHOLD else A2_NO_HAIRCUT  # spec §2: the Decimal, as computed
        return A2State(multiplier, zscore, latest, count, None)

    def _outcome(self, index: int, high: int, instant: datetime) -> tuple[Decimal | None, str | None, int]:
        """The owner's z-score at ``t_D``, its history's count and why it is undefined, if it is (spec §5-§6)."""

        latest = self.rows[index].observation_time
        # the owner averages each settlement's 7 days before it and reads the averages of [t_D - 180 days, t_D)
        # and at t_D, so it needs the rows observed after t_D - 187 days; no later row is available at D
        start = bisect_right(self.times, latest - timedelta(days=A2_ROWS_DAYS))
        found = funding_health(
            self.rows[start:high],
            as_of=instant,
            average_window_days=A2_AVERAGE_DAYS,
            zscore_window_days=A2_HISTORY_DAYS,
            min_zscore_observations=A2_MINIMUM_HISTORY,
        )
        if found.observation_time != latest:  # unreachable: the owner picks the latest observation available at D
            raise TrendEngineRefused("ADDON_REFUSED", "the funding owner read another observation than A2's latest")
        reasons = [_FUNDING_OWNER_REASONS[code] for code in found.reason_codes if code in _FUNDING_OWNER_REASONS]
        if len(reasons) != len(found.reason_codes) or len(reasons) > 1:  # unreachable: the current average exists
            raise TrendEngineRefused("ADDON_REFUSED", f"the funding owner gave reasons A2 does not name: {list(found.reason_codes)}")
        zscore = found.funding_zscore
        if reasons or zscore is None:
            return None, reasons[0] if reasons else A2_ZERO_VARIANCE, found.history_observation_count
        if self._constant_history(start, index, instant):
            # spec §5: every 7-day average in H is exactly equal, so sd(H) = 0 and A2 drops out, though the owner's
            # rounded arithmetic left the history a spread and gave a z (A1's form, chosen for A2 by the owner)
            return None, A2_ZERO_VARIANCE, found.history_observation_count
        return zscore, None, found.history_observation_count

    def _constant_history(self, start: int, index: int, instant: datetime) -> bool:
        """Whether every 7-day average in ``H`` is exactly equal (spec §5).

        ``H`` is the owner's: one average per settlement time ``t`` in ``[t_D - 180 days, t_D)`` among the rows
        available at ``D``, each the mean of the rates of those rows observed in ``(t - 7 days, t]``. Each mean is
        taken here as an exact rational from the rates themselves, not from the owner's rounded averages (the review
        of A2's spec), and the check stops at the first average that differs from the first one.
        """

        latest = self.times[index]
        records = (self.rows[position].as_record() for position in range(start, index))
        rows = [
            (record["observation_time"], Fraction(record["funding_rate"]))
            for record in records
            if record["observation_time"] < latest and record["available_at"] <= instant
        ]
        times = [observed for observed, _ in rows]
        sums = list(accumulate((rate for _, rate in rows), initial=Fraction(0)))
        window = timedelta(days=A2_AVERAGE_DAYS)
        low = latest - timedelta(days=A2_HISTORY_DAYS)
        first: Fraction | None = None
        for observed, _ in groupby(time for time in times if time >= low):
            lower, upper = bisect_right(times, observed - window), bisect_right(times, observed)
            mean = (sums[upper] - sums[lower]) / (upper - lower)
            if first is None:
                first = mean
            elif mean != first:
                return False
        return True


def a2_states(rows: Sequence[FundingRate], instants: Sequence[datetime]) -> dict[datetime, A2State]:
    """A2's state at each decision instant (spec §3-§6), computed under the core's fixed numeric context.

    The rows are the frozen dataset's funding rows, shared by every venue, so one evaluation serves every run of a
    plan. Each state reads only rows available at its instant.
    """

    with localcontext(core.NUMERIC_CONTEXT):
        funding = _FundingRows(rows)
        return {instant: funding.state(core.decision_instant(instant)) for instant in instants}


def a2_state(rows: Sequence[FundingRate], instant: datetime) -> A2State:
    """A2's state at one decision instant (spec §3-§6)."""

    return a2_states(rows, (instant,))[instant]


# each add-on's state type and the record field that carries it (spec A1 §9, spec A2 §9)
ADDON_STATES: dict[str, tuple[type, str]] = {core.A1: (A1State, A1_RECORD_FIELD), core.A2: (A2State, A2_RECORD_FIELD)}


class TrendEngineRefused(ValueError):
    """The engine refuses its inputs: a bar outside the window or its contract, or a cost profile it cannot use."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code


def _number(value: Decimal | None) -> str | None:
    return None if value is None else canonical_decimal(value)


def _iso(value: datetime | None) -> str | None:
    return None if value is None else value.isoformat()


@dataclass(frozen=True)
class Fill:
    """One order's outcome at its fill bar (§10, §17). A skipped buy has a bar and no quantity."""

    decision_instant: datetime
    bar_start: datetime
    side: str
    requested: Decimal
    quantity: Decimal
    reference_price: Decimal
    price: Decimal
    notional: Decimal
    fee: Decimal
    carry_since_record: Decimal
    outcome: str
    quantity_before: Decimal
    quantity_after: Decimal
    cash_before: Decimal
    cash_after: Decimal

    @property
    def nav_before(self) -> Decimal:
        """NAV just before the fill, marked at the fill price (§18)."""

        with localcontext(core.NUMERIC_CONTEXT):  # review F3: never the caller's context
            return self.cash_before + self.quantity_before * self.price

    @property
    def nav_after(self) -> Decimal:
        """NAV just after the fill, marked at the fill price (§18)."""

        with localcontext(core.NUMERIC_CONTEXT):  # review F3
            return self.cash_after + self.quantity_after * self.price

    def as_record(self) -> dict[str, Any]:
        with localcontext(core.NUMERIC_CONTEXT):
            return {
                "decision_instant": _iso(self.decision_instant),
                "bar_start": _iso(self.bar_start),
                "side": self.side,
                "requested": _number(self.requested),
                "quantity": _number(self.quantity),
                "reference_price": _number(self.reference_price),
                "price": _number(self.price),
                "notional": _number(self.notional),
                "fee": _number(self.fee),
                "carry_since_record": _number(self.carry_since_record),
                "outcome": self.outcome,
                "quantity_before": _number(self.quantity_before),
                "quantity_after": _number(self.quantity_after),
                "cash_before": _number(self.cash_before),
                "cash_after": _number(self.cash_after),
                "nav_before": _number(self.nav_before),
                "nav_after": _number(self.nav_after),
            }


@dataclass(frozen=True)
class DayEnd:
    """Day ``D``'s day-end state, marked at ``D+1 00:00`` (§11). Exposure is undefined when NAV is not positive."""

    instant: datetime
    day: date
    complete: bool
    cash: Decimal
    quantity: Decimal
    close: Decimal | None
    nav: Decimal
    exposure: Decimal | None
    carry: Decimal

    def as_record(self) -> dict[str, Any]:
        return {
            "instant": _iso(self.instant),
            "day": self.day.isoformat(),
            "complete": self.complete,
            "cash": _number(self.cash),
            "quantity": _number(self.quantity),
            "close": _number(self.close),
            "nav": _number(self.nav),
            "exposure": _number(self.exposure),
            "carry": _number(self.carry),
        }


@dataclass(frozen=True)
class EngineRun:
    """One run: one strategy on one venue under one cost rung, over the data window to the window's end."""

    venue: str
    strategy: core.Strategy
    parameters: core.TrendCoreParameters
    cost_profile: CostProfile
    window: ReplayWindow
    first_instant: datetime
    last_instant: datetime
    trading_start: datetime | None
    records: tuple[dict[str, Any], ...]
    fills: tuple[Fill, ...]
    day_ends: tuple[DayEnd, ...]
    final_cash: Decimal
    final_quantity: Decimal
    nav_stop: bool

    def day_end_at(self, instant: datetime) -> DayEnd:
        index = (instant - self.first_instant) // DAY
        if not 0 <= index < len(self.day_ends) or self.day_ends[index].instant != instant:
            raise TrendEngineRefused("SPAN_REFUSED", f"{instant.isoformat()} is not a decision instant of this run")
        return self.day_ends[index]

    def as_record(self) -> dict[str, Any]:
        # review F3: the BTC-181 profile's record computes its round-trip cost, so the whole record is built under
        # the fixed context, never the caller's
        with localcontext(core.NUMERIC_CONTEXT):
            return {
                "engine_version": ENGINE_VERSION,
                "decision_owner_version": core.DECISION_OWNER_VERSION,
                "venue": self.venue,
                "strategy": self.strategy.as_record(),
                "parameters": self.parameters.as_record(),
                "cost_profile": self.cost_profile.as_record(),
                "window": self.window.as_record(),
                "first_instant": _iso(self.first_instant),
                "last_instant": _iso(self.last_instant),
                "trading_start": _iso(self.trading_start),
                "starting_nav": _number(STARTING_NAV),
                "records": list(self.records),
                "fills": [fill.as_record() for fill in self.fills],
                "day_ends": [point.as_record() for point in self.day_ends],
                "final": {"cash": _number(self.final_cash), "quantity": _number(self.final_quantity), "nav_stop": self.nav_stop},
            }


def _venue_of(bars: Sequence[OhlcvBar]) -> str:
    owners = {venue.venue_id for bar in bars for venue in REPLAY_VENUES if venue.owns(bar)}
    if len(owners) != 1 or any(not any(venue.owns(bar) for venue in REPLAY_VENUES) for bar in bars):
        raise TrendEngineRefused("VENUE_REFUSED", "a run replays one PRICE_SOURCE_POLICY_V1 venue's series; no splicing or fallback")
    return owners.pop()


def replay_bars(hourly_bars: Sequence[OhlcvBar], window: ReplayWindow) -> tuple[OhlcvBar, ...]:
    """The venue's ``1h`` replay bars in time order, each held to the window and the bar contract.

    Every bar starts at or after the data window's first instant and ends by the window's end instant, so no bar
    that starts at or after the end is ever read (§10); each carries its modelled availability, its close boundary
    (policy V8 §4); no hour repeats; and the series passes the BTC-180 bar contract.
    """

    first, end = DATA_WINDOW.start, window.end
    assert first is not None and end is not None  # the data and holdout windows are bounded
    bars = tuple(hourly_bars)
    if not bars:
        raise TrendEngineRefused("BAR_REFUSED", "a run needs the venue's hourly series")
    for bar in bars:
        if type(bar) is not OhlcvBar or bar.timeframe != REPLAY_SOURCE_TIMEFRAME:
            raise TrendEngineRefused("BAR_REFUSED", "a run replays the venue's persisted 1h OhlcvBar series")
        try:
            available = modelled_bar_available_at(bar)
        except (ReplayInputRefused, ValueError) as error:
            raise TrendEngineRefused("BAR_REFUSED", f"a bar is not a replay bar: {error}") from None
        if bar.ingested_at != available:
            raise TrendEngineRefused("BAR_REFUSED", "a replay bar is available at its close boundary")
        if bar.timestamp < first or available > end:
            raise TrendEngineRefused(
                "WINDOW_REFUSED", f"the bar at {bar.timestamp.isoformat()} lies outside [{first.isoformat()}, {end.isoformat()})"
            )
    ordered = tuple(sorted(bars, key=lambda bar: bar.timestamp))
    if len({bar.timestamp for bar in ordered}) != len(ordered):
        raise TrendEngineRefused("BAR_REFUSED", "an hour appears twice in the venue's series")
    _venue_of(ordered)
    try:
        validate_backtest_bars(ordered, symbol=ordered[0].symbol)
    except (TypeError, ValueError) as error:
        raise TrendEngineRefused("BAR_REFUSED", f"the series fails the BTC-180 bar contract: {error}") from None
    return ordered


def _signal_fields(signal: core.Signal, *, carried: bool) -> dict[str, Any]:
    """A record's §17 signal fields. Carried into an incomplete day's record, the state is the last evaluation's,
    which §12 keeps, and no sub-rule changed at that instant (review F4, owner ruling 2026-12-02)."""

    rules = tuple(replace(rule, changed=False) for rule in signal.sub_rules) if carried else signal.sub_rules
    return {
        "latest_bar_date": signal.bar_date.isoformat(),
        "close": _number(signal.close),
        "sub_rules": [rule.as_record() for rule in rules],
        "share": _number(signal.share),
        "returns_formed": signal.returns_formed,
        "volatility": _number(signal.volatility),
        "scale": _number(signal.scale),
    }


class _Replay:
    """The engine's mutable state during one run."""

    def __init__(
        self,
        strategy: core.Strategy,
        parameters: core.TrendCoreParameters,
        profile: CostProfile,
        window: ReplayWindow,
        end: datetime,
        addon_states: Mapping[datetime, A1State | A2State] | None = None,
    ) -> None:
        self.strategy = strategy
        self.addon_states = addon_states  # RBT-104: the add-on's state at each decision instant, for a core carrying it
        self.record_fields = RECORD_FIELDS + tuple(ADDON_STATES[addon][1] for addon in strategy.addons)
        self.parameters = parameters
        self.costs = profile.costs
        self.window = window
        self.end = end
        self.cash = STARTING_NAV
        self.quantity = Decimal(0)
        self.nav_stop = False
        self.filled = False
        self.trading_start: datetime | None = None
        self.sub_rules: tuple[core.SubRule, ...] | None = None
        self.signal: core.Signal | None = None  # the last evaluation's: §12 keeps its state over an incomplete day
        self.daily: list[OhlcvBar] = []
        self.pending: dict[str, Any] | None = None
        self.last_close: Decimal | None = None
        self.day_carry = Decimal(0)
        self.records: list[dict[str, Any]] = []
        self.fills: list[Fill] = []
        self.day_ends: list[DayEnd] = []

    # --- one hourly bar: carry first, then a pending order's fill (§10, F4) ---

    def on_bar(self, bar: OhlcvBar) -> None:
        carry = Decimal(0)
        if self.quantity > 0 and self.costs.funding_cost_bps_per_day != 0:
            carry = self.costs.funding(self.quantity * bar.open, days=HOUR_DAYS)
            self.cash -= carry
            self.day_carry += carry
        pending = self.pending
        if pending is not None and pending["instant"] <= bar.timestamp < pending["instant"] + DAY:
            self.fill(pending, bar, carry)
            self.pending = None
        self.last_close = bar.close

    def fill(self, pending: dict[str, Any], bar: OhlcvBar, carry: Decimal) -> None:
        delta: Decimal = pending["delta"]
        side = BUY_SIDE if delta > 0 else SELL_SIDE
        price = self.costs.fill_price(bar.open, side=side)
        quantity_before, cash_before = self.quantity, self.cash
        if side == SELL_SIDE:
            quantity, outcome = -delta, FILLED
            if quantity > self.quantity:  # unreachable: the order is sized from the quantity held, which only a fill changes
                raise TrendEngineRefused("ORDER_REFUSED", "a sell never exceeds the quantity held")
        elif self.cash <= 0:
            quantity, outcome = Decimal(0), BUY_SKIPPED_NO_CASH
        else:
            affordable = self.affordable(price)
            quantity, outcome = (delta, FILLED) if affordable >= delta else (affordable, BUY_REDUCED_BY_CASH)
        notional = quantity * price
        fee = self.costs.fee(notional)
        if side == SELL_SIDE:
            self.cash += notional - fee
            self.quantity -= quantity
        else:
            self.cash -= notional + fee
            self.quantity += quantity
        if outcome in TRADED:
            self.filled = True
        fill = Fill(
            pending["instant"], bar.timestamp, side, delta.copy_abs(), quantity, bar.open, price, notional, fee, carry,
            outcome, quantity_before, self.quantity, cash_before, self.cash,
        )
        self.fills.append(fill)
        self.records[pending["record"]]["fill"] = fill.as_record()

    def affordable(self, price: Decimal) -> Decimal:
        """The largest quantity whose cost plus fee stays within cash (§10, no borrowing), found from the owners'
        price and fee: an estimate at the unit cost, then stepped down one unit in the last place until it fits."""

        quantity = self.cash / (price + self.costs.fee(price))
        for _ in range(AFFORDABLE_STEPS):
            notional = quantity * price
            if notional + self.costs.fee(notional) <= self.cash:
                return quantity
            quantity = quantity.next_minus()
        raise TrendEngineRefused("ORDER_REFUSED", "no affordable quantity was found within the step bound")  # unreachable

    # --- one decision instant ---

    def lapse(self) -> None:
        pending = self.pending
        if pending is not None:  # §10: no bar in [decision, next decision)
            self.records[pending["record"]]["fill"] = {"outcome": LAPSED_NO_BAR, "decision_instant": _iso(pending["instant"])}
            self.pending = None

    def mark_day(self, instant: datetime, complete: bool) -> None:
        if self.quantity > 0 and self.last_close is None:  # unreachable: a holding was bought on a bar, whose close is then known
            raise TrendEngineRefused("ORDER_REFUSED", "a holding without a price")
        held = self.quantity * self.last_close if self.quantity > 0 else Decimal(0)  # §11: at the last hourly close
        nav = self.cash + held
        exposure = held / nav if nav > 0 else None  # §19: undefined when day-end NAV is zero or below
        self.day_ends.append(
            DayEnd(instant, (instant - DAY).date(), complete, self.cash, self.quantity, self.last_close, nav, exposure, self.day_carry)
        )
        self.day_carry = Decimal(0)

    def decide(self, instant: datetime, daily: OhlcvBar | None) -> None:
        day = (instant - DAY).date()
        latest = self.daily[-1].timestamp.date().isoformat() if self.daily else None
        record: dict[str, Any] = dict.fromkeys(self.record_fields)
        record.update(instant=_iso(instant), day=day.isoformat(), latest_bar_date=latest, nav_stop=self.nav_stop, triggers=[])
        if daily is None:  # §12: no decision; states, σ̂ and the holding stay as they are
            record.update(outcome=core.NO_DECISION_INCOMPLETE_DAY)
            if self.signal is not None:  # review F4: the record carries that kept state (§17); no decision is made
                record.update(_signal_fields(self.signal, carried=True))
            self.records.append(record)
            return
        self.daily.append(daily)
        signal = core.evaluate_signal(self.daily, instant=instant, previous=self.sub_rules, parameters=self.parameters)
        self.sub_rules = signal.sub_rules
        self.signal = signal
        if self.trading_start is None and signal.defined:
            self.trading_start = instant
        record.update(_signal_fields(signal, carried=False))
        if self.trading_start is None:  # §13: no order before the trading start; the stop is still checked
            nav, self.nav_stop, exposure = core.account_at(signal.close, quantity=self.quantity, cash=self.cash, nav_stop=self.nav_stop)
            record.update(outcome=core.WARM_UP, nav=_number(nav), nav_stop=self.nav_stop, exposure=_number(exposure))
            self.records.append(record)
            return
        multiplier = core.CORE_MULTIPLIER
        if self.addon_states is not None:  # RBT-104, specs A1 and A2 §4: evaluated at each decision from the start
            (addon,) = self.strategy.addons
            kind, field = ADDON_STATES[addon]
            state = self.addon_states.get(instant)
            if type(state) is not kind:
                raise TrendEngineRefused("ADDON_REFUSED", f"{addon} has no state at the decision instant {instant.isoformat()}")
            multiplier = state.multiplier
            record[field] = state.as_record()
        decision = core.order_decision(
            self.strategy, signal, quantity=self.quantity, cash=self.cash, nav_stop=self.nav_stop, filled=self.filled, multiplier=multiplier
        )
        self.nav_stop = decision.nav_stop
        record.update(
            outcome=decision.outcome,
            nav=_number(decision.nav),
            nav_stop=decision.nav_stop,
            exposure=_number(decision.exposure),
            multiplier=_number(decision.multiplier),
            target=_number(decision.target),
            triggers=list(decision.triggers),
            delta=_number(decision.delta),
        )
        self.records.append(record)
        if decision.outcome == core.ORDER:
            assert decision.delta is not None
            if instant == self.end:  # §10, F9: an order at the run's last decision instant is never filled
                record["fill"] = {"outcome": NOT_FILLED_WINDOW_END, "decision_instant": _iso(instant)}
            else:
                self.pending = {"instant": instant, "delta": decision.delta, "record": len(self.records) - 1}


def run_trend_backtest(
    hourly_bars: Sequence[OhlcvBar],
    *,
    strategy: core.Strategy,
    cost_profile: CostProfile,
    parameters: core.TrendCoreParameters = core.RULEBOOK_PARAMETERS,
    window: ReplayWindow = DATA_WINDOW,
    addon_states: Mapping[datetime, A1State | A2State] | None = None,
) -> EngineRun:
    """Replay one strategy on one venue's hourly series under one cost rung, to the window's end instant.

    RBT-104: a core carrying an add-on takes ``addon_states``, that add-on's state at every decision instant
    (:func:`a1_states`, :func:`a2_states`); any other strategy takes none. A core carries at most one add-on."""

    with localcontext(core.NUMERIC_CONTEXT):
        replay_window = require_replay_window(window)  # the RBT-001 guard: prohibited, reserve and a shut holdout refuse
        if not isinstance(strategy, core.Strategy) or not isinstance(parameters, core.TrendCoreParameters):
            raise TrendEngineRefused("RUN_REFUSED", "a run takes a Strategy and TrendCoreParameters")
        if bool(strategy.addons) != (addon_states is not None) or not (addon_states is None or isinstance(addon_states, Mapping)):
            raise TrendEngineRefused("RUN_REFUSED", "a core carrying an add-on, and only one, takes that add-on's states")
        if len(strategy.addons) > 1:  # none has been kept, so each add-on is tested alone (policy V8 section 9)
            raise TrendEngineRefused("RUN_REFUSED", "a core carries at most one add-on until one is kept")
        if not isinstance(cost_profile, CostProfile) or cost_profile.profile not in COST_PROFILES:
            raise TrendEngineRefused("RUN_REFUSED", "a run takes a resolved BTC-181 cost profile")
        cost_profile.as_record()  # the profile's own evidence checks
        bars = replay_bars(hourly_bars, replay_window)
        venue = _venue_of(bars)
        first = DATA_WINDOW.start
        end = replay_window.end
        assert first is not None and end is not None
        by_day: dict[date, list[OhlcvBar]] = {}
        for bar in bars:
            by_day.setdefault(bar.timestamp.date(), []).append(bar)
        replay = _Replay(strategy, parameters, cost_profile, replay_window, end, addon_states)
        index = 0
        instant = first + DAY
        while instant <= end:
            while index < len(bars) and bars[index].timestamp < instant:
                replay.on_bar(bars[index])
                index += 1
            replay.lapse()
            day = (instant - DAY).date()
            derived = ()
            if day in by_day:
                derived = replay_market_bars_at(by_day[day], decision_at=instant, window=replay_window, timeframes=(core.DAILY_TIMEFRAME,))
            if len(derived) > 1 or (derived and derived[0].timestamp != instant - DAY):  # unreachable: one day's hours
                raise TrendEngineRefused("BAR_REFUSED", "one day's hours derive at most that day's daily bar")
            replay.mark_day(instant, bool(derived))
            replay.decide(instant, derived[0] if derived else None)
            instant += DAY
        if index != len(bars):  # unreachable: replay_bars admits no bar past the end
            raise TrendEngineRefused("WINDOW_REFUSED", "a bar lies past the window's end instant")
        return EngineRun(
            venue=venue,
            strategy=strategy,
            parameters=parameters,
            cost_profile=cost_profile,
            window=replay_window,
            first_instant=first + DAY,
            last_instant=end,
            trading_start=replay.trading_start,
            records=tuple(replay.records),
            fills=tuple(replay.fills),
            day_ends=tuple(replay.day_ends),
            final_cash=replay.cash,
            final_quantity=replay.quantity,
            nav_stop=replay.nav_stop,
        )
