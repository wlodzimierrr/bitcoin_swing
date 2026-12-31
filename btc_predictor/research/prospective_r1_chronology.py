"""POSTP1-001V2R1 stage 3: each track's recomputed chronology and its stop in force.

Design references: RR5, R2-4, R3-3 with Q14, R4-3, RR3, and V1's two-track rules
(``INITIAL_PORTFOLIO_STATE``, ``ALLOW_NATURAL_STATE_DIVERGENCE``).

- **The execution owner** is the Phase-1 engine, ``run_backtest``, over the
  track's engine bars from the epoch's genesis, with R1's daily composition as
  its strategy (R3-3). Per bar it charges funding, resolves the resting stop,
  then the pending intent, marks NAV at the close, and calls the strategy at the
  bar's decision instant on the receipt clock (R4-3).
- **The callback.** At a daily decision instant the composition decides on the
  track's inputs and the pre-slot state the engine exposes (NAV marked at the
  decision bar, the lifecycle). At every callback a deferred ``ADD`` is resolved
  first (R4-3). A decision and its later execution are separate records (RR3).
- **The chronology is recomputed, never presented (R2-4).** Every scheduled
  hourly slot of the frozen schedule has one entry, a slot without a bar or a
  transition included. Each entry binds its predecessor's digest, the slot, the
  engine events resolved at the slot's instant in the engine's own order (a
  resting stop before a pending execution before the strategy's new intent), the
  daily decision or its absence, the follow-up, and the state after the bar.
  Replay recomputes the whole track from genesis and compares every entry; a
  presented chronology is never trusted, so an alternate, consistently rehashed
  presentation refuses.
- **The stop in force** at an hourly bar's open is the recomputed state after
  every execution resolved before that bar: the entry of the hour before. Its
  installer is the latest accepted ``ENTER`` or ``STOP_MOVE`` of the open
  episode; after an ``EXIT`` there is none (RR5).
"""

from __future__ import annotations

import copy
import gc
import json
from collections import ChainMap, Counter, UserDict, UserList, defaultdict
from types import MappingProxyType
from dataclasses import InitVar, dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Callable, Mapping, Protocol, Sequence

from btc_predictor.backtest.engine import UNEXECUTED, BacktestContext, BacktestIntent, run_backtest
from btc_predictor.config.strategy import StrategyConfig
from btc_predictor.data.ohlcv import OhlcvBar
from btc_predictor.portfolio.state_machine import ENTER, EXIT, STOP_MOVE
from btc_predictor.research import prospective_integration_corpus as _v1
from btc_predictor.research import prospective_r1_bars as B
from btc_predictor.research import prospective_r1_calendar as K
from btc_predictor.research import prospective_r1_capture as C
from btc_predictor.research import prospective_r1_composition as M
from btc_predictor.research import prospective_r1_drift as D
from btc_predictor.research import prospective_r1_etf as E
from btc_predictor.research import prospective_r1_liquidation as Q
from btc_predictor.research import prospective_r1_reference as R
from btc_predictor.research import prospective_r1_sql as S
from btc_predictor.research import prospective_source_integrity as _source_integrity

CHRONOLOGY_VERSION = "PROSPECTIVE_TRACK_CHRONOLOGY_V1"
SLOT_ENTRY_VERSION = "PROSPECTIVE_TRACK_SLOT_V1"
STATE_VERSION = "PROSPECTIVE_TRACK_STATE_V1"

TRACK_BY_ROLE = {
    _v1.CONTROL_REFERENCE_ROLE: _v1.CONTROL_TRACK,
    _v1.CANDIDATE_REFERENCE_ROLE: _v1.CANDIDATE_TRACK,
}
STARTING_NAV = Decimal(_v1.INITIAL_PORTFOLIO_STATE["nav"])

SLOT_BAR_PRESENT = "BAR_PRESENT"
SLOT_BAR_ABSENT = "BAR_ABSENT_AT_ORIGIN"
DAILY_DECIDED = "DECIDED"
HANDOFF_VERSION = "PROSPECTIVE_INTENT_HANDOFF_V1"
HANDOFF_HANDED = "HANDED"
HANDOFF_EXPIRED = "EXPIRED"
HANDOFF_STALE = "STALE"
HANDOFF_NEXT_HOUR_MISSING = "FIRST_ELIGIBLE_BAR_MISSING"
HANDOFF_STATE_CHANGED = "POSITION_STATE_CHANGED_BEFORE_EXECUTION"
HANDOFF_TRAIL_CHANGED = "TRAIL_CHANGED_AT_HANDOFF"
DAILY_REFERENCE_BAR_MISSING = "DECISION_REFERENCE_BAR_MISSING"

_HOUR = timedelta(hours=1)


class ChronologyRefused(ValueError):
    """A chronology R1 refuses to run, present or read."""


class DailyInputSource(Protocol):
    """Supplies one track's engine bars and its inputs at each daily decision instant.

    The engine bars come from the same source as the inputs, never from the
    caller, so a chronology is a function of what the source admits (S3-2).
    """

    @D.pinned
    def engine_bars(self, role: str, *, genesis_cutoff: datetime, last_decision: datetime) -> tuple[OhlcvBar, ...]: ...

    @D.pinned
    def daily_inputs(self, decision_time: datetime, role: str) -> tuple[M.TrackInputs, M.SharedInputs]: ...


# ---------------------------------------------------------------------------
# The slot census
# ---------------------------------------------------------------------------


@D.pinned
def first_slot_hour(genesis_cutoff: datetime) -> datetime:
    """The first hour whose own hourly decision is at or after the genesis (Q32)."""

    genesis = M._utc(genesis_cutoff, "genesis cutoff")
    hour = genesis - _v1.DECISION_DELAY - _HOUR
    if hour != hour.replace(minute=0, second=0, microsecond=0) or _v1.decision_time_for(hour, _v1.STOP_HOURLY_CADENCE) != genesis:
        raise ChronologyRefused("a genesis is a scheduled hourly decision instant")
    return hour


@D.pinned
def slot_census(genesis_cutoff: datetime, last_decision: datetime) -> tuple[dict[str, str], ...]:
    """Every scheduled hourly slot from the genesis through ``last_decision``, from the
    epoch bounds and the cadence alone (V1's ``scheduled_decision_slots``)."""

    first = first_slot_hour(genesis_cutoff)
    last = M._utc(last_decision, "last decision") - _v1.DECISION_DELAY - _HOUR
    if last < first:
        raise ChronologyRefused("a chronology covers at least the genesis slot")
    return _v1.scheduled_decision_slots(first, last, cadence=_v1.STOP_HOURLY_CADENCE)


def _check_engine_bars(bars: Sequence[OhlcvBar], role: str, first: datetime, last: datetime) -> tuple[OhlcvBar, ...]:
    ordered = tuple(bars)
    stamps = [bar.timestamp for bar in ordered]
    if stamps != sorted(set(stamps)):
        raise ChronologyRefused("engine bars run oldest first, one per hour")
    for bar in ordered:
        if (bar.exchange, bar.provider, bar.symbol, bar.timeframe) != (R.REFERENCE_EXCHANGE, role, R.REFERENCE_SYMBOL, "1h"):
            raise ChronologyRefused(f"an engine bar is not the {role} reference's")
        if bar.ingested_at != bar.timestamp + _HOUR:
            raise ChronologyRefused("an engine bar is presented on the close clock (Q42)")
        if not first <= bar.timestamp <= last:
            raise ChronologyRefused("an engine bar lies outside the chronology's slots")
    return ordered


# ---------------------------------------------------------------------------
# The track memory: earlier decisions' fixed outputs (RR6)
# ---------------------------------------------------------------------------


class _Memory:
    @D.pinned
    def __init__(self) -> None:
        self.decisions: dict[datetime, M.DailyDecision] = {}
        self.armed: dict[str, M.ArmedEntry] = {}
        self.pending: M.PendingAdd | None = None

    @D.pinned
    def pre_slot_state(self, decision_time: datetime, context: BacktestContext) -> M.PreSlotState:
        previous = self.decisions.get(decision_time - timedelta(days=1))
        return M.PreSlotState(
            nav=context.nav,
            lifecycle=context.lifecycle,
            previous_smoothed_regime=previous.smoothed_regime if previous is not None else None,
            capitulation_flags={instant: item.capitulation_flag for instant, item in self.decisions.items()},
            funding_health={instant: item.funding_health for instant, item in self.decisions.items()},
            oi_health={instant: item.oi_health for instant, item in self.decisions.items()},
            prior_flow=previous.flow if previous is not None else None,
            armed=dict(self.armed),
        )


def _lifecycle_key(lifecycle: Any) -> tuple[Any, ...]:
    """The engine's own staleness key: state, last event time and quantity."""

    return (lifecycle.state, lifecycle.last_event_at, lifecycle.quantity)


def _state_record(context: BacktestContext) -> dict[str, Any]:
    lifecycle = context.lifecycle
    installer = None
    if lifecycle.quantity > 0:
        episode = []
        for transition in lifecycle.transitions:
            if not transition.accepted:
                continue
            if transition.event == ENTER:
                episode = [transition]
            elif episode:
                episode.append(transition)
        changes = [item for item in episode if item.event in (ENTER, STOP_MOVE)]
        if changes:
            latest = changes[-1]
            installer = {
                "event": latest.event,
                "event_time": latest.event_time,
                "source_record_id": latest.source_record_id,
                "stop_price": latest.stop_price,
            }
    return M.sealed(
        {
            "average_entry_price": context.average_entry_price,
            "cash": context.account.cash,
            "lifecycle": lifecycle.as_record(),
            "nav": context.nav,
            "open_quantity": context.open_quantity,
            "schema_version": STATE_VERSION,
            "stop_installer": installer,
            "stop_price": context.standing_stop if context.open_quantity > 0 else None,
        }
    )


_FLAT_STATE = M.sealed(
    {
        "average_entry_price": None,
        "cash": STARTING_NAV,
        "lifecycle": None,
        "nav": STARTING_NAV,
        "open_quantity": Decimal("0"),
        "schema_version": STATE_VERSION,
        "stop_installer": None,
        "stop_price": None,
    }
)


# ---------------------------------------------------------------------------
# The run
# ---------------------------------------------------------------------------

_MINT = object()  # held by run_track_chronology alone


@dataclass(frozen=True)
class TrackChronology:
    """One track's recomputed chronology. Built only by ``run_track_chronology``."""

    track: str
    role: str
    genesis_cutoff: datetime
    last_decision: datetime
    _entries_json: tuple[str, ...]
    # the resolved strategy configuration's digest, a shared exogenous input (S5A-R1-2)
    strategy_config_sha256: str = ""
    # stage 5b (S5B-R1-4): each daily decision's pre-slot state record, as the composition read it;
    # held beside the entries for the replay's witnesses, never part of the chronology's record
    _pre_slot_json: tuple[tuple[str, str], ...] = ()
    _mint: InitVar[object] = None

    @D.pinned
    def __post_init__(self, _mint: object) -> None:
        if _mint is not _MINT:
            raise ChronologyRefused("a track chronology comes only from run_track_chronology")

    @property
    def entries(self) -> tuple[dict[str, Any], ...]:
        return tuple(json.loads(text) for text in self._entries_json)

    @property
    def head_sha256(self) -> str:
        return json.loads(self._entries_json[-1])[M.DIGEST_FIELD]

    @property
    def pre_slot_states(self) -> dict[str, dict[str, Any]]:
        """Each daily decision's pre-slot state record, by its decision time."""

        return {decision: json.loads(text) for decision, text in self._pre_slot_json}

    @D.pinned
    def as_record(self) -> dict[str, Any]:
        return M.sealed(
            {
                "entry_count": len(self._entries_json),
                "genesis_cutoff": self.genesis_cutoff,
                "head_sha256": self.head_sha256,
                "last_decision": self.last_decision,
                "role": self.role,
                "schema_version": CHRONOLOGY_VERSION,
                "strategy_config_sha256": self.strategy_config_sha256,
                "track": self.track,
            }
        )


@D.pinned
def run_track_chronology(
    *,
    role: str,
    genesis_cutoff: datetime,
    last_decision: datetime,
    inputs: DailyInputSource,
    config: StrategyConfig,
) -> TrackChronology:
    """Recompute one track from the frozen flat genesis (R2-4)."""

    if role not in TRACK_BY_ROLE:
        raise ChronologyRefused(f"a track's role is one of {tuple(TRACK_BY_ROLE)}")
    slots = slot_census(genesis_cutoff, last_decision)
    first = _parse(slots[0]["observation_time"])
    last = _parse(slots[-1]["observation_time"])
    bars = _check_engine_bars(inputs.engine_bars(role, genesis_cutoff=genesis_cutoff, last_decision=last_decision), role, first, last)
    memory = _Memory()
    rv20_cache: dict[tuple[Any, ...], Any] = {}  # this track's own memo; never changes a result
    callbacks: dict[datetime, dict[str, Any]] = {}

    held: dict[str, Any] = {}
    expiries: dict[datetime, dict[str, Any]] = {}  # a missed hand-off, recorded at the slot it missed (S3-7)
    pre_slots: dict[datetime, str] = {}

    def _handoff(item: Mapping[str, Any], outcome: str, reasons: Sequence[str]) -> dict[str, Any]:
        return M.sealed(
            {
                "decided_at": item["decided_at"],
                "intent": item["intent"].as_record(),
                "outcome": outcome,
                "reasons": list(reasons),
                "schema_version": HANDOFF_VERSION,
            }
        )

    def strategy(context: BacktestContext) -> BacktestIntent | None:
        # the engine calls at the bar's close; the slot decides at its receipt instant (Q42)
        bar = context.bar
        receipt = _v1.decision_time_for(bar.timestamp, _v1.STOP_HOURLY_CADENCE)
        handed: BacktestIntent | None = None
        handoff = None
        if held:
            # an intent decided at the previous slot's receipt instant goes to the engine
            # now, so it executes on the first full bar after its decision
            item = dict(held)
            held.clear()
            if bar.timestamp != item["bar"] + _HOUR:
                # its slot had no bar: it expires there, whatever comes later (Q42)
                expiries[item["decided_at"] + _HOUR] = _handoff(item, HANDOFF_EXPIRED, (HANDOFF_NEXT_HOUR_MISSING,))
            elif _lifecycle_key(context.lifecycle) != item["lifecycle"]:
                handoff = _handoff(item, HANDOFF_STALE, (HANDOFF_STATE_CHANGED,))
            else:
                handed = item["intent"]
                if handed.action == "TRAIL":
                    # the engine applies a trail evaluated at its queue time: this hand-off
                    handed = M.retime_trail(handed, item["trail_inputs"], context.lifecycle, as_of=context.as_of)
                if handed is None:
                    handoff = _handoff(item, HANDOFF_STALE, (HANDOFF_TRAIL_CHANGED,))
                else:
                    handoff = _handoff({**item, "intent": handed}, HANDOFF_HANDED, ())
        intent: BacktestIntent | None = None
        followup = None
        if memory.pending is not None:
            followup, add_intent, still = M.resolve_pending_add(
                memory.pending, bar=bar, as_of=receipt, lifecycle=context.lifecycle, nav=context.nav, config=config
            )
            if not still:
                memory.pending = None
            intent = add_intent
        decision_record = None
        if M.is_daily_decision_instant(receipt):
            if intent is not None:
                raise ChronologyRefused("a deferred ADD cannot meet a daily decision")  # pragma: no cover - dropped above
            track_inputs, shared = inputs.daily_inputs(receipt, role)
            if track_inputs.role != role or track_inputs.decision_time != receipt:
                raise ChronologyRefused("the input source answered for another track or instant")
            if track_inputs.decision_bar != bar:
                raise ChronologyRefused("the decision bar is not the engine's bar at the decision")
            state = memory.pre_slot_state(receipt, context)
            pre_slots[receipt] = M.canonical_json(state.as_record())
            decision = M.compose_daily_decision(track_inputs, shared, state, config=config, rv20_cache=rv20_cache)
            memory.decisions[receipt] = decision
            if decision.armed is not None:
                memory.armed[decision.armed.source_id] = decision.armed
            if decision.pending_add is not None:
                memory.pending = decision.pending_add
            intent = decision.intent
            decision_record = decision.record
        if intent is not None:
            held.update(
                bar=bar.timestamp,
                decided_at=receipt,
                intent=intent,
                lifecycle=_lifecycle_key(context.lifecycle),
                trail_inputs=decision.trail_inputs if decision_record is not None else None,
            )
        callbacks[receipt] = {
            "decided_intent": intent.as_record() if intent is not None else None,
            "decision": decision_record,
            "followup": followup,
            "handoff": handoff,
            "state": _state_record(context),
        }
        return handed

    result = run_backtest(
        bars,
        strategy=strategy,
        symbol=R.REFERENCE_SYMBOL,
        starting_nav=STARTING_NAV,
        strategy_config=config,
        strategy_id=f"{M.COMPOSITION_VERSION}:{role}",
    ) if bars else None
    census_instants = {_parse(slot["decision_time"]) for slot in slots}
    if held and held["decided_at"] + _HOUR in census_instants:
        # the next slot is in the chronology and had no bar, so no callback recorded it
        expiries[held["decided_at"] + _HOUR] = _handoff(held, HANDOFF_EXPIRED, (HANDOFF_NEXT_HOUR_MISSING,))
    # on the close clock a bar's executions and the strategy's hand-off occur at its close
    events_by_instant: dict[datetime, list[dict[str, Any]]] = {}
    if result is not None:
        for event in result.events:
            if event.status == UNEXECUTED and event.event_type == "INTENT":
                # the engine's end-of-run note: an artifact of where this run stops, never a
                # slot's observation, so a longer run appends and never rewrites (S3-1)
                continue
            events_by_instant.setdefault(event.occurred_at + _v1.DECISION_DELAY, []).append(
                json.loads(M.canonical_json(event.as_record()))
            )
    entries: list[str] = []
    previous_sha = None
    state = _FLAT_STATE
    known = set()
    for slot in slots:
        hour = _parse(slot["observation_time"])
        instant = _parse(slot["decision_time"])
        known.add(instant)
        callback = callbacks.get(instant)
        if callback is not None:
            state = callback["state"]
        # an intent handed to the engine at the previous slot whose first eligible bar is
        # this absent one expires here, as the engine will record at its next bar (S3R1-6)
        execution_expiry = None
        previous = callbacks.get(instant - _HOUR)
        queued = [
            event
            for event in events_by_instant.get(instant - _HOUR, [])
            if event["event_type"] == "INTENT"
            and event["status"] == "QUEUED"
            and event["evidence"].get("eligible_bar_at") == hour.isoformat()
        ]
        # only an intent the engine actually queued for this bar can expire here (S3R2-4)
        if callback is None and previous is not None and (previous["handoff"] or {}).get("outcome") == HANDOFF_HANDED and queued:
            if [event["source_id"] for event in queued] != [previous["handoff"]["intent"]["source_id"]]:
                raise ChronologyRefused("the engine queued another intent than the one handed to it")  # pragma: no cover
            execution_expiry = M.sealed(
                {
                    "handed_at": instant - _HOUR,
                    "intent": previous["handoff"]["intent"],
                    "outcome": HANDOFF_EXPIRED,
                    "reasons": [HANDOFF_NEXT_HOUR_MISSING],
                    "schema_version": HANDOFF_VERSION,
                }
            )
        daily = None
        if M.is_daily_decision_instant(instant):
            daily = {
                "daily_slot_id": _daily_slot_id(instant),
                "outcome": DAILY_DECIDED if callback is not None else DAILY_REFERENCE_BAR_MISSING,
            }
        entry = M.sealed(
            {
                "bar": SLOT_BAR_PRESENT if callback is not None else SLOT_BAR_ABSENT,
                "daily": daily,
                "decision": callback["decision"] if callback is not None else None,
                "decision_time": instant,
                "events": events_by_instant.get(instant, []),
                "execution_expiry": execution_expiry,
                "decided_intent": callback["decided_intent"] if callback is not None else None,
                "followup": callback["followup"] if callback is not None else None,
                "handoff": callback["handoff"] if callback is not None else expiries.get(instant),
                "observation_time": hour,
                "previous_entry_sha256": previous_sha,
                "role": role,
                "schema_version": SLOT_ENTRY_VERSION,
                "slot_id": slot["slot_id"],
                "state": state,
                "track": TRACK_BY_ROLE[role],
            }
        )
        previous_sha = entry[M.DIGEST_FIELD]
        entries.append(json.dumps(entry, sort_keys=True))
    stray = sorted(set(events_by_instant) - known)
    if stray:
        raise ChronologyRefused("an engine event fell outside every scheduled slot")  # pragma: no cover - by construction
    return TrackChronology(
        TRACK_BY_ROLE[role], role, M._utc(genesis_cutoff, "genesis"), M._utc(last_decision, "last decision"), tuple(entries),
        M.digest(config), tuple((instant.isoformat(), text) for instant, text in sorted(pre_slots.items())), _mint=_MINT,
    )


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _daily_slot_id(decision_time: datetime) -> str:
    day_start = decision_time - _v1.DECISION_DELAY - timedelta(days=1)
    (slot,) = _v1.scheduled_decision_slots(day_start, day_start, cadence=_v1.STRATEGY_DAILY_CADENCE)
    return slot["slot_id"]


@D.pinned
def strict_json(value: Any, what: str) -> Any:
    """A presented record as JSON values of their exact types, copied: objects with text keys,
    arrays, text, integers, booleans and null. A float, a Decimal, a tuple or any other value
    refuses, since no canonical record holds one, so a value standing in for another type never
    reaches a comparison (S5A-3, S5A-R1-1)."""

    def walk(item: Any, depth: int) -> Any:
        if depth > 256:
            raise ChronologyRefused(f"the presented {what} nests too deeply")
        kind = type(item)
        if kind is dict:
            if any(type(key) is not str for key in item):
                raise ChronologyRefused(f"the presented {what} holds a key that is not text")
            return {key: walk(value, depth + 1) for key, value in item.items()}
        if kind is list:
            return [walk(value, depth + 1) for value in item]
        if item is None or kind is str or kind is int or kind is bool:
            return item
        raise ChronologyRefused(f"the presented {what} holds a {kind.__name__}, which no canonical record holds")

    return walk(value, 0)


@D.pinned
def first_difference(mine: Any, theirs: Any, path: str = "") -> str | None:
    """The first path at which two JSON values differ, their types included (``True`` is not ``1``,
    nor ``"0.1"`` ``0.1``), or ``None``."""

    if type(mine) is not type(theirs):
        return path or "/"
    if type(mine) is dict:
        for key in sorted(set(mine) | set(theirs)):
            if key not in mine or key not in theirs:
                return f"{path}/{key}"
            found = first_difference(mine[key], theirs[key], f"{path}/{key}")
            if found is not None:
                return found
        return None
    if type(mine) is list:
        if len(mine) != len(theirs):
            return f"{path}[len]"
        for index, (a, b) in enumerate(zip(mine, theirs)):
            found = first_difference(a, b, f"{path}[{index}]")
            if found is not None:
                return found
        return None
    return None if mine == theirs else (path or "/")


@D.pinned
def verify_track_chronology(
    presented: Sequence[Mapping[str, Any]],
    *,
    role: str,
    genesis_cutoff: datetime,
    last_decision: datetime,
    inputs: DailyInputSource,
    config: StrategyConfig,
) -> TrackChronology:
    """Replay: recompute from genesis and compare every presented entry (R2-4)."""

    if type(presented) not in (list, tuple):
        raise ChronologyRefused("a presented chronology is a sequence of entries")
    if len(presented) != len(slot_census(genesis_cutoff, last_decision)):
        raise ChronologyRefused("the presented chronology does not cover every scheduled slot")
    recomputed = run_track_chronology(
        role=role,
        genesis_cutoff=genesis_cutoff,
        last_decision=last_decision,
        inputs=inputs,
        config=config,
    )
    entries = recomputed.entries
    offered = [strict_json(item, "chronology entry") for item in presented]
    if len(offered) != len(entries):
        raise ChronologyRefused("the presented chronology does not cover every scheduled slot")
    for index, (mine, theirs) in enumerate(zip(entries, offered)):
        # as presented, types included: True is not 1, nor "0.0001" 0.0001 (S5A-3, S5A-R1-1)
        if first_difference(mine, theirs) is not None:
            raise ChronologyRefused(f"the presented chronology differs from the recomputation at slot {index} ({mine['decision_time']})")
    return recomputed


# ---------------------------------------------------------------------------
# The stop in force (R2-4, R3-3, RR5)
# ---------------------------------------------------------------------------


@D.pinned
def stop_in_force(chronology: TrackChronology, bar_start: datetime) -> dict[str, Any]:
    """The recomputed state's stop at an hourly bar's open: the state after every
    execution resolved before that bar, which is the entry of the hour before."""

    if not isinstance(chronology, TrackChronology):
        raise ChronologyRefused("a stop in force is read from a recomputed track chronology")
    start = M._utc(bar_start, "bar start")
    if start != start.replace(minute=0, second=0, microsecond=0):
        raise ChronologyRefused("a bar starts on an exact UTC hour")
    previous_hour = start - _HOUR
    state = None
    for entry in chronology.entries:
        if _parse(entry["observation_time"]) == previous_hour:
            state = entry["state"]
            break
    if state is None:
        first = _parse(chronology.entries[0]["observation_time"])
        if previous_hour < first:
            state = _FLAT_STATE  # before the genesis the track is the frozen flat state
        else:
            raise ChronologyRefused("the bar lies beyond the recomputed chronology")
    return _stop_record(state, start, chronology.track)


@D.pinned
def stop_installer_of(lifecycle: Mapping[str, Any]) -> dict[str, Any] | None:
    """Stage 5b (S5B-R1-7): a lifecycle record's stop installer, by the rule a state record names
    it with: while a position is open, the latest accepted ``ENTER`` or ``STOP_MOVE`` of the open
    episode, which begins at its accepted ``ENTER``; otherwise none."""

    if Decimal(lifecycle["quantity"]) <= 0:
        return None
    episode: list[Mapping[str, Any]] = []
    for transition in lifecycle["transitions"]:
        if transition["accepted"] is not True:
            continue
        if transition["event"] == ENTER:
            episode = [transition]
        elif episode:
            episode.append(transition)
    changes = [item for item in episode if item["event"] in (ENTER, STOP_MOVE)]
    if not changes:
        return None
    latest = changes[-1]
    return {"event": latest["event"], "event_time": latest["event_time"], "source_record_id": latest["source_record_id"],
            "stop_price": latest["stop_price"]}


@D.pinned
def position_fields_match(state: Mapping[str, Any]) -> bool:
    """Stage 5b (S5B-R1-7): a state record's position fields are its lifecycle's own: the open
    quantity, the stop while a position is open, the average entry price and the stop installer."""

    lifecycle = state["lifecycle"]
    if lifecycle is None:
        return False
    quantity = Decimal(lifecycle["quantity"])
    return (Decimal(str(state["open_quantity"])) == quantity
            and state["stop_price"] == (lifecycle["stop_price"] if quantity > 0 else None)
            and state["average_entry_price"] == lifecycle["average_entry_price"]
            and first_difference(stop_installer_of(lifecycle), state["stop_installer"]) is None)


@D.pinned
def flat_genesis_state() -> dict[str, Any]:
    """Stage 5a: a copy of the frozen flat state every track holds before its genesis, in the
    record form ``states_at_slot_opens`` presents (S5A-R4-1)."""

    return json.loads(M.canonical_json(_FLAT_STATE))


def _stop_record(state: Mapping[str, Any], start: datetime, track: str) -> dict[str, Any]:
    return {
        "bar_start": start,
        "installer": state["stop_installer"],
        "open_quantity": state["open_quantity"],
        "state_sha256": state[M.DIGEST_FIELD],
        "stop_price": state["stop_price"],
        "track": track,
    }


@D.pinned
def states_at_slot_opens(chronology: TrackChronology) -> tuple[tuple[datetime, dict[str, Any], dict[str, Any]], ...]:
    """Stage 5a: for each scheduled slot, in order, its hour, the recomputed state at its bar's
    open and that state's stop in force, by ``stop_in_force``'s rule in one pass: the state of
    the slot before, or the frozen flat state before the genesis."""

    if not isinstance(chronology, TrackChronology):
        raise ChronologyRefused("a stop in force is read from a recomputed track chronology")
    out = []
    state: Mapping[str, Any] = _FLAT_STATE
    for entry in chronology.entries:
        start = _parse(entry["observation_time"])
        held = json.loads(M.canonical_json(state))
        out.append((start, held, _stop_record(held, start, chronology.track)))
        state = entry["state"]
    return tuple(out)


# ---------------------------------------------------------------------------
# A stop slot's reads (stage 5a): V1's classifier inputs and each role's reference hour
# ---------------------------------------------------------------------------

STOP_INPUTS_VERSION = "PROSPECTIVE_STOP_SLOT_INPUTS_V1"
# each role's reference hour, as its engine hour holds it (RR4): its prices, its observed
# availability and its identity
STOP_REFERENCE_FIELDS = ("close", "high", "identity_sha256", "low", "observed_available_at", "open", "record_sha256")


@dataclass(frozen=True)
class StopInputs:
    """One hourly stop slot's reads, as its own hourly decision's receipt admits them.

    ``providers`` and ``prior_providers`` are V1's ``ProviderObservation`` rows of the slot's
    hour and of the exact hour before (Q13, R3-4). ``references`` holds each role's reference
    hour fixed at that hour's own decision, or ``None`` (R2-5, RR4). ``evidence`` names the
    reads' own evidence; ``refusal`` is a refused census's reason, which hands the classifier
    nothing. Built only by ``build_stop_inputs``.
    """

    observation_time: datetime
    decision_time: datetime
    providers: tuple[Any, ...]
    prior_providers: tuple[Any, ...]
    references_json: str
    evidence_json: str
    refusal: str | None
    _mint: InitVar[object] = None

    @D.pinned
    def __post_init__(self, _mint: object) -> None:
        if _mint is not _STOP_MINT:
            raise ChronologyRefused("a stop slot's reads come only from build_stop_inputs")

    @property
    def references(self) -> dict[str, dict[str, Any] | None]:
        return json.loads(self.references_json)

    @D.pinned
    def as_record(self) -> dict[str, Any]:
        def rows(observations: Sequence[Any]) -> list[dict[str, Any]]:
            return [
                {
                    "available_at": row.available_at,
                    "close": row.close,
                    "high": row.high,
                    "low": row.low,
                    "observation_time": row.observation_time,
                    "open": row.open,
                    "provider_id": row.provider_id,
                }
                for row in observations
            ]

        return M.sealed(
            {
                "decision_time": self.decision_time,
                "evidence": json.loads(self.evidence_json),
                "observation_time": self.observation_time,
                "prior_providers": rows(self.prior_providers),
                "providers": rows(self.providers),
                "references": self.references,
                "refusal": self.refusal,
                "schema_version": STOP_INPUTS_VERSION,
            }
        )


_STOP_MINT = object()  # held by build_stop_inputs alone


@D.pinned
def build_stop_inputs(
    *,
    observation_time: datetime,
    providers: Sequence[Any],
    prior_providers: Sequence[Any],
    references: Mapping[str, Mapping[str, Any] | None],
    evidence: Mapping[str, Any],
    refusal: str | None,
) -> StopInputs:
    """Validate one stop slot's reads: V1's provider rows of the exact hour and the hour before,
    each role's reference hour of that hour with its prices and availability, or ``None``."""

    hour = M._utc(observation_time, "observation time")
    if hour != hour.replace(minute=0, second=0, microsecond=0):
        raise ChronologyRefused("a stop slot's hour starts on an exact UTC hour")
    decision = _v1.decision_time_for(hour, _v1.STOP_HOURLY_CADENCE)
    for label, rows, at in (("providers", providers, hour), ("prior providers", prior_providers, hour - _HOUR)):
        if not isinstance(rows, (tuple, list)) or any(type(row) is not _v1.ProviderObservation for row in rows):
            raise ChronologyRefused(f"the {label} are V1's ProviderObservation rows")
        if any(row.observation_time != at for row in rows):
            raise ChronologyRefused(f"the {label} observe the exact hour {at.isoformat()}")
        if any(row.available_at > decision for row in rows):
            raise ChronologyRefused(f"the {label} were not all available at the slot's hourly decision")
        if len({row.provider_id for row in rows}) != len(rows):
            raise ChronologyRefused(f"the {label} hold each provider once")
    if sorted(references) != sorted(_v1.REFERENCE_ROLES):
        raise ChronologyRefused(f"a stop slot reads each reference role exactly once: {sorted(_v1.REFERENCE_ROLES)}")
    held: dict[str, dict[str, Any] | None] = {}
    for role in sorted(references):
        record = references[role]
        if record is None:
            held[role] = None
            continue
        if not isinstance(record, Mapping) or sorted(record) != sorted(STOP_REFERENCE_FIELDS):
            raise ChronologyRefused(f"the {role} reference hour carries exactly {list(STOP_REFERENCE_FIELDS)}")
        prices = {name: Decimal(str(record[name])) for name in ("open", "high", "low", "close")}
        if not all(value.is_finite() for value in prices.values()):
            raise ChronologyRefused(f"the {role} reference hour's prices are finite")
        if not prices["low"] <= min(prices["open"], prices["close"]) <= max(prices["open"], prices["close"]) <= prices["high"]:
            raise ChronologyRefused(f"the {role} reference hour's prices do not form a bar")
        if C._parse(record["observed_available_at"]) > decision:
            raise ChronologyRefused(f"the {role} reference hour was not available at the slot's hourly decision")
        held[role] = json.loads(M.canonical_json(dict(record)))
    if refusal is not None and (not isinstance(refusal, str) or not refusal or providers or prior_providers):
        raise ChronologyRefused("a refused census is a reason and hands the classifier nothing")
    return StopInputs(
        observation_time=hour,
        decision_time=decision,
        providers=tuple(providers),
        prior_providers=tuple(prior_providers),
        references_json=M.canonical_json(held),
        evidence_json=M.canonical_json(dict(evidence)),
        refusal=refusal,
        _mint=_STOP_MINT,
    )


# ---------------------------------------------------------------------------
# The chain-bound inputs: every family with an R1 selector, through the receipts
# ---------------------------------------------------------------------------

BITSTAMP_PROVIDER = "bitstamp"  # Q36 level volume and Q38 SPOT_DOMINANCE's spot side


@D.pinned
def chain_engine_bars(
    identities: Sequence[R.ReferenceIdentity],
    role: str,
    *,
    genesis_cutoff: datetime,
    last_decision: datetime,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
    registry: R.BuilderRegistry | None = None,
) -> tuple[OhlcvBar, ...]:
    """The track's engine bars: each hour's reference hour at its own origin (R2-5),
    on the close clock (Q42); an hour absent at its origin has no bar."""

    bars = []
    for slot in slot_census(genesis_cutoff, last_decision):
        built = R.engine_hour(
            identities, hour=_parse(slot["observation_time"]), plan=plan, chain=chain, attempts=attempts,
            resolver=resolver, registry=registry,
        )
        record = next(iter(built.by_role[role].values()))
        if record is not None:
            bars.append(R.engine_bar(record))
    return tuple(bars)


class _Unholdable(Exception):
    """A value whose independence from the caller the source cannot establish (Q45)."""


# What an isolated copy holds (S3R10-1 to S3R13-3, Q45): only objects of exact
# standard-library types, recognized by type identity (``is``) alone, never by hashing or
# equality, which a caller's metaclass could answer (S3R13-1). No class of the caller's
# own is held, a subclass of a standard type included, so no attribute, descriptor, hook
# or method of the caller's code is ever looked up or run.
_LEAF_TYPES = (type(None), bool, int, float, str, bytes, Decimal, date, datetime, timedelta)
_FACTORIES = (int, float, str, bytes, bool, Decimal, list, dict, tuple)
# the instance state each container has of its own: any other attribute could shadow one
# of its methods
_CONTAINER_STATE: tuple[tuple[type, tuple[str, ...] | None], ...] = (
    (dict, None), (list, None), (tuple, None), (defaultdict, None),
    (Counter, ()), (ChainMap, ("maps",)), (UserDict, ("data",)), (UserList, ("data",)),
)
# An ``OrderedDict`` is not held (S3R16-1): its own order can name a key its dict storage no
# longer has, and reading that order hashes the key, so it cannot be read without running
# the caller's code.


def _check_zone(zone: Any) -> None:
    """A datetime's zone must be an exact ``timezone`` whose own offset is an exact
    ``timedelta`` and whose own name is an exact string, each read by ``timezone``'s own
    operations, so the zone references nothing of the caller's (S3R15-1). Every other
    zone, a ``ZoneInfo`` included, is the caller's to vary (Q45)."""

    if type(zone) is not timezone:
        raise _Unholdable("a datetime on a zone that is not an exact timezone")
    if type(timezone.utcoffset(zone, None)) is not timedelta or type(timezone.tzname(zone, None)) is not str:
        raise _Unholdable("a timezone holding an offset or name of the caller's own")


def _one_of(kind: type, types: Sequence[type]) -> bool:
    return any(kind is candidate for candidate in types)


def _own_state(value: Any, names: tuple[str, ...]) -> dict[str, Any]:
    """An exact container's instance state, read only through ``dict``'s own operations:
    it must be an exact ``dict`` whose keys are exactly ``names``, as exact strings, so no
    lookup runs the caller's code (S3R13-2)."""

    state = object.__getattribute__(value, "__dict__")
    if type(state) is not dict:
        raise _Unholdable("instance state that is not a plain dict")
    keys = list(dict.__iter__(state))
    if any(type(key) is not str for key in keys) or sorted(str.__str__(key) for key in keys) != sorted(names):
        raise _Unholdable("instance state of its own")
    return {name: dict.__getitem__(state, name) for name in names}


def _convert(value: Any, depth: int = 0) -> Any:
    """The isolated copy of a scientific value: exact standard-library types only.

    - Exact immutable leaves are kept as they are: ``None``, bool, int, float, str,
      bytes, Decimal, date, timedelta, and datetime on no zone or on an exact
      ``timezone`` of an exact offset and name, its offset and fold untouched (S3R7-1,
      S3R15-1). Each references nothing of the caller's.
    - An exact standard container (dict, list, tuple, ``Counter``, ``defaultdict`` on a
      built-in factory, ``ChainMap``, ``UserDict``, ``UserList``, a read-only proxy over
      one) with exactly its own instance state is rebuilt fresh,
      from its contents read by its exact type's own operations (S3R8-1, S3R13-2).
    - Anything else raises ``_Unholdable``: a class of the caller's own, a subclass of
      a standard type or an enum's member included (S3R6-1, S3R11-1, S3R12-1, S3R13-1),
      a factory not one of the built-in types themselves (S3R12-2), or a zone of the
      caller's own. Nothing of the original but its exact type is consulted first.
    """

    if depth > 200:
        raise _Unholdable("nested too deeply")
    kind = type(value)
    if _one_of(kind, _LEAF_TYPES):
        if kind is datetime and value.tzinfo is not None:
            _check_zone(value.tzinfo)
        return value
    if kind is MappingProxyType:
        referents = gc.get_referents(value)
        if len(referents) != 1:
            raise _Unholdable("a read-only proxy of no single mapping")
        return MappingProxyType(_convert(referents[0], depth + 1))
    names = next((own for candidate, own in _CONTAINER_STATE if kind is candidate), _MISSING)
    if names is _MISSING:
        raise _Unholdable("not of an exact standard type")
    state = {} if names is None else _own_state(value, names)
    if kind is ChainMap:
        maps = state["maps"]
        if type(maps) is not list or not list.__len__(maps):
            raise _Unholdable("a ChainMap over no list of maps")
        return ChainMap(*(_convert(part, depth + 1) for part in list.__iter__(maps)))
    if kind is UserDict or kind is UserList:
        data = _convert(state["data"], depth + 1)
        if type(data) is not (dict if kind is UserDict else list):
            raise _Unholdable("a user container over no plain dict or list")
        rebuilt = kind()
        rebuilt.data = data
        return rebuilt
    if kind is list or kind is tuple:
        items = [_convert(item, depth + 1) for item in kind.__iter__(value)]
        return items if kind is list else tuple(items)
    return _rebuild_mapping(kind, value, depth)


def _rebuild_mapping(kind: type, value: Any, depth: int) -> Any:
    """An exact dict-family container rebuilt fresh: each key and value converted (so a
    key of the caller's own is refused before it is ever hashed), then set by the exact
    type's own operation."""

    # every key is read from the dict's own storage and converted (refused unless of an
    # exact type) before anything hashes it (S3R14-1)
    pairs = [(_convert(key, depth + 1), _convert(item, depth + 1)) for key, item in dict.items(value)]
    if kind is defaultdict:
        factory = defaultdict.default_factory.__get__(value)
        if factory is not None and not _one_of(factory, _FACTORIES):
            raise _Unholdable("a defaultdict on a factory not a built-in type")
        rebuilt = defaultdict(factory)
    else:
        rebuilt = kind()
    for key, item in pairs:
        dict.__setitem__(rebuilt, key, item)
    return rebuilt


_MISSING = object()
_UNHOLDABLE = object()


def _hold(value: Any, *, attempt: bool = False) -> Any:
    """The source's private isolated copy of a value, or ``_UNHOLDABLE`` (Q45).

    - A record or attempt must itself be of an exact standard type, so no code of the
      caller's runs even here. An outer ``defaultdict`` attempt is the one exception,
      taken by its items, since the census never calls its factory.
    - The copy is built by ``_convert``: exact standard-library types only, so nothing
      in it is shared with, or behaves through, the caller (S3R10-1 to S3R13-2).
    - It is decided here, once, and the caller's object is never read again. No
      failure reaches construction (S3R6-2)."""

    try:
        return _convert(_items_only(value) if attempt and type(value) is defaultdict else value)
    except Exception:  # noqa: BLE001 - a value no isolated copy can take is unholdable (Q45)
        return _UNHOLDABLE


def _items_only(value: defaultdict) -> dict[Any, Any]:
    """An outer ``defaultdict`` attempt by its items alone, each key converted before it
    is hashed."""

    rebuilt: dict[Any, Any] = {}
    for key, item in defaultdict.items(value):
        dict.__setitem__(rebuilt, _convert(key, 1), item)
    return rebuilt


def _index_entries(items: Any, depth: int = 0) -> list[tuple[str, Any]]:
    """An index's entries read from its own storage, running none of the caller's code
    (S3R14-1 to S3R14-3, S3R16-1). The index must be an exact ``dict`` or ``UserDict``
    (with exactly its own instance state), or a read-only proxy over one, on
    which ``[]`` and ``.get`` give exactly what the storage holds. Every key must be an
    exact string: any other key could answer a digest lookup through its own equality,
    so it leaves no lookup established. Anything else raises ``_Unholdable``."""

    if depth > 8:
        raise _Unholdable("an index nested too deeply")
    kind = type(items)
    if kind is MappingProxyType:
        referents = gc.get_referents(items)
        if len(referents) != 1:
            raise _Unholdable("a read-only proxy of no single mapping")
        return _index_entries(referents[0], depth + 1)
    if kind is UserDict:
        return _index_entries(_own_state(items, ("data",))["data"], depth + 1)
    if kind is not dict:
        raise _Unholdable("an index not of an exact standard mapping type")
    entries = list(dict.items(items))
    if any(type(key) is not str for key, _ in entries):
        raise _Unholdable("an index key that is not an exact string")
    return entries


def _index(items: Any, *, attempt: bool = False) -> Any:
    """The source's own index: each exact-string digest key with its value's isolated copy
    (S3R13-3). An index whose lookups cannot be established without the caller's code is
    ``_UNHOLDABLE`` as a whole, so every read of it is refused (Q45); nothing it does
    reaches construction (S3R14-3)."""

    try:
        entries = _index_entries(items)
    except Exception:  # noqa: BLE001 - an index no isolated copy can take is unholdable (Q45)
        return _UNHOLDABLE
    return MappingProxyType({key: _hold(value, attempt=attempt) for key, value in entries})


def _fresh(held: Any) -> Any:
    """A fresh copy of a held value, so nothing a read returns aliases it (S3R4-2)."""

    return _convert(held)


def _resolver_records(resolver: Any) -> Any:
    """The certified resolver's ``records``, read through its exact instance state, so a
    state key of the caller's string class is refused before any lookup compares it
    (S3R16-2); such a resolver's index is unholdable as a whole (Q45)."""

    try:
        return _own_state(resolver, ("records",))["records"]
    except Exception:  # noqa: BLE001 - a resolver state no isolated read can take (Q45)
        return _UNHOLDABLE


class _FrozenEvidence:
    """The source's own evidence. Each record is its private exact copy behind a
    read-only mapping, read only as a fresh copy through the certified resolver's
    checks (S3R4-2, S3R7-1, S3R8-1). A record that cannot be held as an isolated exact
    copy is refused when it is first read (Q45). Nothing the source exposes, and
    nothing it hands a census, can change what a later read returns; nothing a caller
    does after construction reaches it. (Python cannot stop code that reaches into
    private attributes; ``object.__setattr__`` itself passes any guard.)"""

    __slots__ = ("_records",)

    @D.pinned
    def __init__(self, records: Mapping[str, Mapping[str, Any]]) -> None:
        object.__setattr__(self, "_records", _UNHOLDABLE if records is _UNHOLDABLE else _index(records))

    def __setattr__(self, name: str, value: Any) -> None:
        raise ChronologyRefused("the source's evidence is fixed")

    @D.pinned
    def resolve(self, record_sha256: str, *, schema_version: str | None = None) -> dict[str, Any]:
        if self._records is _UNHOLDABLE:
            raise _source_integrity.ProspectiveSourceIntegrityError("the evidence index cannot be held as an isolated copy (Q45)")
        present = type(record_sha256) is str and record_sha256 in self._records
        if present and self._records[record_sha256] is _UNHOLDABLE:
            raise _source_integrity.ProspectiveSourceIntegrityError(
                f"referenced evidence {record_sha256} cannot be held as an isolated copy (Q45)"
            )
        records = {record_sha256: _fresh(self._records[record_sha256])} if present else {}
        return _source_integrity.PersistedEvidenceResolver(records=records).resolve(record_sha256, schema_version=schema_version)


class _FrozenMapping(Mapping):
    """A read-only mapping of private exact copies, each read a fresh copy (S3R4-2,
    S3R7-1, S3R8-1); an attempt that cannot be held as an isolated exact copy is
    refused when it is first read (Q45)."""

    __slots__ = ("_items",)

    @D.pinned
    def __init__(self, items: Mapping[str, Any]) -> None:
        object.__setattr__(self, "_items", _index(items, attempt=True))

    def __setattr__(self, name: str, value: Any) -> None:
        raise ChronologyRefused("the source's attempts are fixed")

    def __getitem__(self, key: str) -> Any:
        if self._items is _UNHOLDABLE:
            raise C.CaptureRefused("the attempt index cannot be held as an isolated copy (Q45)")
        held = self._items[key]
        if held is _UNHOLDABLE:
            raise C.CaptureRefused(f"the committed attempt {key} cannot be held as an isolated copy (Q45)")
        return _fresh(held)

    def __iter__(self):
        return iter(()) if self._items is _UNHOLDABLE else iter(self._items)

    def __len__(self) -> int:
        return 0 if self._items is _UNHOLDABLE else len(self._items)


class ChainInputSource:
    """``DailyInputSource`` bound to the authorized receipt chain.

    - The engine bars: each hour's reference hour at its own origin (S3-2).
    - The decision bar and both roles' availability: each role's reference hour
      of the day's last hour at its own origin, this decision (R2-5).
    - The quality hours: the last completed day's reference hours as this
      decision's receipt admits them (Q13).
    - The sessions: the fixed reference derivations visible at the decision, each
      derived for exactly this source's identities (RR6, S3-3).
    - Market caps and CVD: V1's selectors through the capture census at the
      decision; a refused scope hands the owner nothing, so it reports missing.
    - The liquidation percentile: stage 2's, from days fixed at their origins.
    - Bitstamp's hourly volume (Q36): the provider hours the decision's receipt
      admits since the genesis. SPOT_DOMINANCE's spot side (Q38, Q44): those hours
      for hourly perp rows, Bitstamp's fixed daily sessions for daily ones.
    - Funding, open interest, basis and perp volume (stage 4a): the certified
      derivatives query through the capture census and the SQL key projection, on
      this source's own evidence; a refused scope hands the owner nothing.
    - The ETF days (stage 4a, Q49): the decision's own windows, fresh, then each
      earlier publication day's windows as fixed at its origin, every fixed record
      re-derived once from this source's own evidence. A plan without ETF entries
      expects none and reads none.
    - The generic series has no consumer (the regime owner's core model); its
      selection is evidence only, in ``stage4_record``.
    The shared inputs are built once per decision and given to both tracks.
    """

    @D.pinned
    def __init__(
        self,
        identities: Sequence[R.ReferenceIdentity],
        *,
        plan: Mapping[str, Any],
        chain: C.VerifiedReceiptChain,
        attempts: Mapping[str, Mapping[str, Any]],
        resolver: Any,
        sessions: Mapping[str, R.FixedReferenceSessions],
        liquidation_days: Q.FixedLiquidationDays,
        etf: E.EtfInputs | None = None,
        calendar: K.ClosureCalendar | None = None,
        bitstamp_daily: B.FixedSessionBars | None = None,
        registry: R.BuilderRegistry | None = None,
    ) -> None:
        # S3R2-3: the source keeps its own validated copy of the plan the chain binds, and
        # every rule it reads, Q44's cadence included, comes from that copy
        plan = C.validate_capture_plan(copy.deepcopy(dict(plan)))
        if not isinstance(chain, C.VerifiedReceiptChain) or plan[C.DIGEST_FIELD] != chain.capture_plan_sha256:
            raise ChronologyRefused("the source's plan is not the plan its receipt chain binds")
        bound = R._check_identities(identities, plan, registry)
        self._identities = tuple(item.identity for item in bound)
        self._registry = registry
        # S3N1-3: the two tracks need both reference roles, each exactly once
        if sorted(identity.role for identity in self._identities) != sorted(_v1.REFERENCE_ROLES):
            raise ChronologyRefused(f"a chain source binds exactly the reference roles {sorted(_v1.REFERENCE_ROLES)}")
        if sorted(sessions) != sorted(B.SESSION_TIMEFRAMES) or any(
            fixed.timeframe != timeframe for timeframe, fixed in sessions.items()
        ):
            raise ChronologyRefused("the fixed reference sessions cover 1d, 1w and 1mo")
        digests = sorted(identity.identity_sha256 for identity in self._identities)
        for timeframe, fixed in sessions.items():
            if not isinstance(fixed, R.FixedReferenceSessions) or sorted(fixed.identity_sha256s) != digests:
                raise ChronologyRefused(f"the fixed {timeframe} reference sessions belong to other reference identities")
        if not isinstance(liquidation_days, Q.FixedLiquidationDays):
            raise ChronologyRefused("the liquidation days are stage 2's fixed days")
        if bitstamp_daily is not None and (not isinstance(bitstamp_daily, B.FixedSessionBars) or bitstamp_daily.timeframe != "1d"):
            raise ChronologyRefused("Bitstamp's daily spot sessions are stage 2's fixed 1d derivations")
        # Q44: the plan names one perp-volume timeframe, which fixes SPOT_DOMINANCE's
        # cadence for the whole evaluation, whatever any one decision's rows hold (S3R1-4)
        perp = {identity["timeframe"] for identity in C.plan_identities(plan, C.FAMILY_PERP_VOLUME)}
        if len(perp) > 1:
            raise ChronologyRefused("the capture plan names several perp-volume timeframes; Q44 allows one")
        if perp - {"1h", "1d"}:
            raise ChronologyRefused("SPOT_DOMINANCE's Bitstamp side is wired for 1h and 1d perp volume (Q38, Q44)")
        if perp == {"1d"} and bitstamp_daily is None:
            raise ChronologyRefused("daily perp volume needs Bitstamp's fixed daily sessions (Q38, Q44)")
        # stage 4a: each SQL family's plan entries carry a schedule the projection keeps; the
        # ETF windows and any publication-day series walk the closure calendar the chain's
        # ledger heads follow; the ETF inputs are this plan's roster and its fixed decisions
        try:
            S.check_plan(plan)
            if calendar is not None:
                if not isinstance(calendar, K.ClosureCalendar):
                    raise ChronologyRefused("the closure calendar comes from closure_calendar")
                calendar.check_chain(chain)
            if C.plan_identities(plan, C.FAMILY_ETF):
                if not isinstance(etf, E.EtfInputs) or calendar is None:
                    raise ChronologyRefused("a plan with ETF entries needs the ETF inputs and the closure calendar")
                E.check_plan_roster(plan, etf.roster)
            elif etf is not None:
                raise ChronologyRefused("a plan without ETF entries reads no ETF inputs")
            if calendar is None and any(
                entry["family"] == C.FAMILY_GENERIC and entry["schedule"]["kind"] == C.SCHEDULE_PUBLICATION_DAY
                for entry in plan["entries"]
            ):
                raise ChronologyRefused("a publication-day generic series needs the closure calendar")
        except C.CaptureRefused as exc:
            raise ChronologyRefused(f"the stage-4 inputs do not follow the plan: {exc}") from exc
        self._plan_json = json.dumps(plan, sort_keys=True)
        self._chain = chain
        # S3R3-2: one coherent snapshot of the evidence, taken now; nothing the caller
        # changes later reaches a decision, so a replay never depends on this source's history
        if type(resolver) is not _source_integrity.PersistedEvidenceResolver:
            raise ChronologyRefused("the chain source reads the certified PersistedEvidenceResolver")
        self._attempts = _FrozenMapping(attempts)
        self._evidence = _FrozenEvidence(_resolver_records(resolver))
        self._sessions = MappingProxyType(dict(sessions))  # minted, immutable stores
        self._liquidation_days = liquidation_days
        self._etf = etf
        self._calendar = calendar
        self._bitstamp_store = bitstamp_daily
        self._shared: dict[datetime, M.SharedInputs] = {}
        self._stage4: dict[datetime, dict[str, Any]] = {}
        self._decision_hours: dict[datetime, R.ReferenceHours] = {}
        self._bound: set[tuple[str, str]] = set()
        self._frozen = True

    def __setattr__(self, name: str, value: Any) -> None:
        if getattr(self, "_frozen", False):
            raise ChronologyRefused("a chain source is fixed at construction")
        object.__setattr__(self, name, value)

    @property
    def perp_timeframe(self) -> str | None:
        """Q44's one cadence, read from the chain-bound plan itself at every use (S3R3-3)."""

        perp = {identity["timeframe"] for identity in C.plan_identities(self.plan, C.FAMILY_PERP_VOLUME)}
        return next(iter(perp)) if perp else None

    @property
    def plan(self) -> dict[str, Any]:
        """A fresh copy of the chain-bound plan; nothing outside can change the source's own."""

        return json.loads(self._plan_json)

    def _kwargs(self) -> dict[str, Any]:
        return {"plan": self.plan, "chain": self._chain, "attempts": self._attempts, "resolver": self._evidence, "registry": self._registry}

    @D.pinned
    def engine_bars(self, role: str, *, genesis_cutoff: datetime, last_decision: datetime) -> tuple[OhlcvBar, ...]:
        if M._utc(genesis_cutoff, "genesis") != self._chain.genesis_cutoff:
            raise ChronologyRefused("a chain-bound chronology starts at the chain's genesis")
        return chain_engine_bars(self._identities, role, genesis_cutoff=genesis_cutoff, last_decision=last_decision, **self._kwargs())

    def _bind(self, kind: str, record: Mapping[str, Any]) -> Mapping[str, Any]:
        """S3N1-1: a fixed derivation (a reference session, a Bitstamp daily session, a
        liquidation day) is read only once it re-derives, at its own origin, from this
        source's own evidence snapshot. A store verified against other evidence never
        reaches a decision. Each derivation is re-derived once; the result depends on the
        snapshot alone, so it never depends on this source's history."""

        key = (kind, str(record.get(C.DIGEST_FIELD)))
        if key in self._bound:
            return record
        evidence = {"plan": self.plan, "chain": self._chain, "attempts": self._attempts, "resolver": self._evidence}
        try:
            if kind == "reference":
                R.verify_reference_session_derivation(record, self._identities, registry=self._registry, **evidence)
            elif kind == "bitstamp":
                B.verify_session_derivation(record, **evidence)
            elif kind == "etf":
                E.verify_etf_decision(record, roster=self._etf.roster, calendar=self._calendar, **evidence)
            else:
                Q.verify_liquidation_day(record, **evidence)
        except (R.ReferenceRefused, C.CaptureRefused, _source_integrity.ProspectiveSourceIntegrityError) as exc:
            raise ChronologyRefused(f"a fixed {kind} derivation does not re-derive from this source's evidence") from exc
        self._bound.add(key)
        return record

    def _decision_hour(self, decision: datetime) -> R.ReferenceHours:
        if decision not in self._decision_hours:
            self._decision_hours[decision] = R.engine_hour(
                self._identities, hour=decision - _v1.DECISION_DELAY - _HOUR, **self._kwargs()
            )
        return self._decision_hours[decision]

    @D.pinned
    def stop_inputs(self, observation_time: datetime) -> StopInputs:
        """Stage 5a: one hourly stop slot's reads, under its own hourly decision's receipt.

        The classifier's current and exact prior provider hours are stage 2's raw reads
        (Q13, R3-4); each role's reference hour is its engine hour, fixed at that hour's
        own decision (R2-5, RR4). A refused census hands the classifier nothing.
        """

        hour = M._utc(observation_time, "observation time")
        if hour < first_slot_hour(self._chain.genesis_cutoff):
            raise ChronologyRefused("a stop slot's hour lies inside the chain's epoch")
        evidence = {"plan": self.plan, "chain": self._chain, "attempts": self._attempts, "resolver": self._evidence}
        census, reads = B.stop_slot_observations(observation_time=hour, **evidence)
        engine = R.engine_hour(self._identities, hour=hour, registry=self._registry, **evidence)
        references = {}
        for role, hours in sorted(engine.by_role.items()):
            record = hours[hour]
            references[role] = None if record is None else {name: record[name] for name in STOP_REFERENCE_FIELDS}
        providers, prior = reads if reads is not None else ((), ())
        return build_stop_inputs(
            observation_time=hour,
            providers=providers,
            prior_providers=prior,
            references=references,
            evidence={"reference_census_sha256": engine.census_sha256, "stop_census_sha256": census.as_record()[C.DIGEST_FIELD]},
            refusal=None if reads is not None else census.scope.reason or census.scope.outcome,
        )

    @D.pinned
    def daily_inputs(self, decision_time: datetime, role: str) -> tuple[M.TrackInputs, M.SharedInputs]:
        decision = C._require_decision_instant(decision_time)
        if not M.is_daily_decision_instant(decision):
            raise ChronologyRefused("inputs are supplied at daily decision instants")
        identity = next((item for item in self._identities if item.role == role), None)
        if identity is None:
            raise ChronologyRefused(f"the source has no {role} reference")
        day_end = decision - _v1.DECISION_DELAY
        record = next(iter(self._decision_hour(decision).by_role[role].values()))
        if record is None:
            raise ChronologyRefused("the decision's reference hour is absent at its origin")
        quality = R.reference_hours(self._identities, cutoff=decision, first_hour=day_end - timedelta(days=1), hour_count=24, **self._kwargs())
        bars = {
            timeframe: R.session_bars(
                tuple(
                    self._bind("reference", record)
                    for record in R.read_fixed_reference_sessions(self._sessions[timeframe], decision_time=decision, chain=self._chain)
                ),
                identity,
            )
            for timeframe in ("1d", "1w", "1mo")
        }
        track = M.TrackInputs(
            role=role,
            decision_time=decision,
            decision_bar=R.engine_bar(record),
            quality_hours=tuple(R.reference_source_bar(item) for item in quality.by_role[role].values() if item is not None),
            daily=bars["1d"],
            weekly=bars["1w"],
            monthly=bars["1mo"],
        )
        return track, self._shared_inputs(decision)

    def _selected(self, family: str, decision: datetime, arguments: Mapping[str, Any]) -> tuple[Any, ...]:
        census = C.run_census(
            family=family, plan=self.plan, chain=self._chain, cutoff=decision, attempts=self._attempts,
            resolver=self._evidence, scope_arguments=arguments,
        )
        return () if census.scope.refused else tuple(census.scope.outputs)

    def _bitstamp_daily(self, decision: datetime) -> tuple[OhlcvBar, ...]:
        if self._bitstamp_store is None:
            raise ChronologyRefused("daily perp volume needs Bitstamp's fixed daily sessions (Q38, Q44)")
        bars = []
        for record in B.read_fixed_session_bars(self._bitstamp_store, decision_time=decision, chain=self._chain):
            self._bind("bitstamp", record)
            bar = record["providers"].get(BITSTAMP_PROVIDER, {}).get("bar")
            if bar is not None:
                bars.append(B.ohlcv_bar_from_record({**bar, "observation_time": C._parse(bar["timestamp"]),
                                                     "ingested_at": C._parse(bar["ingested_at"]),
                                                     **{f: Decimal(bar[f]) for f in ("open", "high", "low", "close", "volume")}}))
        return tuple(bars)

    def _evidence_kwargs(self) -> dict[str, Any]:
        return {"plan": self.plan, "chain": self._chain, "attempts": self._attempts, "resolver": self._evidence}

    def _select(self, family: str, decision: datetime) -> S.FamilySelection:
        try:
            return S.select_family(family, decision_time=decision, calendar=self._calendar, **self._evidence_kwargs())
        except C.CaptureRefused as exc:
            raise ChronologyRefused(f"the {family} selection refuses: {exc}") from exc

    def _etf_days(self, decision: datetime) -> tuple[dict[str, Any] | None, tuple[M.EtfPublicationDay, ...]]:
        """Q49: the decision's own windows, derived here, then each earlier day's as fixed
        at its origin. Every fixed record before the decision re-derives once from this
        source's evidence first (S3N1-1)."""

        if self._etf is None:
            return None, ()
        fixed = self._etf.fixed
        for record in fixed.records:
            if E.check_decision_record(record)[1] < decision:
                self._bind("etf", record)
        try:
            # each fixed record re-derived from this source's own evidence above, once (S3N1-1),
            # so the history reads them against the decision's own fresh windows
            current = E.derive_etf_decision(
                decision_time=decision, roster=self._etf.roster, calendar=self._calendar, **self._evidence_kwargs()
            )
            days = E._publication_days(decision_time=decision, current=current, fixed=fixed, chain=self._chain)
        except C.CaptureRefused as exc:
            raise ChronologyRefused(f"the ETF windows or their fixed history refuse: {exc}") from exc
        return current, tuple(M.EtfPublicationDay(day, five, twenty) for day, five, twenty in days)

    def _stage4_families(self, decision: datetime) -> dict[str, Any]:
        """Stage 4a's families at one daily decision, each from this source's own evidence."""

        if decision not in self._stage4:
            selections = {family: self._select(family, decision) for family in _STAGE4_SHARED}
            current, days = self._etf_days(decision)
            self._stage4[decision] = {
                "current_etf": current,
                "etf_days": days,
                "selections": selections,
                **{name: selections[family].rows for family, name in _STAGE4_SHARED.items()},
            }
        return self._stage4[decision]

    @D.pinned
    def stage4_record(self, decision_time: datetime) -> dict[str, Any]:
        """Stage 4a's evidence at one daily decision: each family's census and selection,
        the generic series' included, and the ETF windows' records (census step 4)."""

        decision = C._require_decision_instant(decision_time)
        if not M.is_daily_decision_instant(decision):
            raise ChronologyRefused("stage 4a's families are read at daily decision instants")
        families = self._stage4_families(decision)
        generic = self._select(C.FAMILY_GENERIC, decision)
        selections = {**families["selections"], C.FAMILY_GENERIC: generic}
        current = families["current_etf"]
        audit = None
        if self._etf is None:  # S4R1-6: a plan without ETF entries still audits every ETF attempt
            try:
                audit = E.audit_etf(decision_time=decision, **self._evidence_kwargs()).as_record()[C.DIGEST_FIELD]
            except C.CaptureRefused as exc:
                raise ChronologyRefused(f"the ETF audit refuses: {exc}") from exc
        return M.sealed(
            {
                "current_etf_sha256": None if current is None else current[C.DIGEST_FIELD],
                "etf_audit_census_sha256": audit,
                "decision_time": decision,
                "etf_days": [day.observation_date for day in families["etf_days"]],
                "fixed_etf_sha256s": [] if self._etf is None else sorted(
                    record[C.DIGEST_FIELD]
                    for record in self._etf.fixed.records
                    if E.check_decision_record(record)[1] < decision
                ),
                "schema_version": STAGE4_RECORD_VERSION,
                "selections": {family: selection.as_record() for family, selection in sorted(selections.items())},
            }
        )

    def _liquidation_percentile(self, decision: datetime) -> dict[str, Any]:
        # S3N1-1: every fixed day the percentile reads (each whose origin is at or before
        # the decision) re-derives from this source's evidence first
        for record in self._liquidation_days.records:
            if Q._check_day(record)[2] <= decision:
                self._bind("liquidation", record)
        return Q.liquidation_percentile(decision_time=decision, fixed=self._liquidation_days, chain=self._chain)

    def _shared_inputs(self, decision: datetime) -> M.SharedInputs:
        if decision in self._shared:
            return self._shared[decision]
        families = self._stage4_families(decision)
        first_hour = first_slot_hour(self._chain.genesis_cutoff)
        last_hour = decision - _v1.DECISION_DELAY - _HOUR
        census = B.ohlcv_census(
            plan=self.plan, chain=self._chain, cutoff=decision, attempts=self._attempts, resolver=self._evidence,
            first_hour=first_hour, hour_count=int((last_hour - first_hour) / _HOUR) + 1,
        )
        bitstamp = () if census.scope.refused else tuple(
            B.ohlcv_bar_from_record(record) for record in census.scope.outputs if record["provider"] == BITSTAMP_PROVIDER
        )
        perp_timeframes = {row.timeframe for row in families["perp_volumes"]}
        if perp_timeframes - ({self.perp_timeframe} if self.perp_timeframe is not None else set()):
            raise ChronologyRefused("perp-volume rows at a timeframe the plan does not name (Q44)")
        spot = self._bitstamp_daily(decision) if self.perp_timeframe == "1d" else bitstamp
        available = {
            role: next(iter(self._decision_hour(decision).by_role[role].values())) is not None for role in _v1.REFERENCE_ROLES
        }
        shared = M.SharedInputs(
            decision_time=decision,
            funding_rates=families["funding_rates"],
            futures_basis=families["futures_basis"],
            open_interest=families["open_interest"],
            perp_volumes=families["perp_volumes"],
            market_caps=self._selected(C.FAMILY_MARKET_CAP, decision, {}),
            cvd_observations=self._selected(C.FAMILY_CVD, decision, {"current_observation_time": last_hour}),
            etf_days=families["etf_days"],
            liquidation_percentile=self._liquidation_percentile(decision),
            bitstamp_hourly_volume=tuple((bar.timestamp, bar.volume) for bar in bitstamp),
            spot_bars=spot,
            reference_available=tuple(sorted(available.items())),
        )
        self._shared[decision] = shared
        return shared


# stage 4a's shared families, each to its SharedInputs field
_STAGE4_SHARED = {
    C.FAMILY_FUNDING: "funding_rates",
    C.FAMILY_BASIS: "futures_basis",
    C.FAMILY_OPEN_INTEREST: "open_interest",
    C.FAMILY_PERP_VOLUME: "perp_volumes",
}
STAGE4_RECORD_VERSION = "PROSPECTIVE_R1_STAGE4_DECISION_EVIDENCE_V1"


@D.pinned
def chronology_contract() -> dict[str, Any]:
    return M.sealed(
        {
            "execution_owner": "btc_predictor.backtest.engine.run_backtest",
            "initial_portfolio_state": dict(_v1.INITIAL_PORTFOLIO_STATE),
            "same_instant_order": "the engine's per-bar order: funding, the resting stop, the pending "
            "intent; then the strategy's callback, which resolves a deferred ADD before a daily decision",
            "schema_version": CHRONOLOGY_VERSION,
            "slot_entry_schema_version": SLOT_ENTRY_VERSION,
            "stop_in_force_rule": "the recomputed state after every execution resolved before the bar's open",
            "tracks": {role: track for role, track in sorted(TRACK_BY_ROLE.items())},
        }
    )
