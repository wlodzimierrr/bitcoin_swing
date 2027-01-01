"""POSTP1-001V2R1 stage 5a: the metric layer, V1's eight Stage-B metrics on the recomputed tracks.

Design references: F4 (an executable metric replay, per metric family), D2 (owners rerun, never
read back), Q3 and DR2 (executable universe, comparability and denominator predicates, one per
metric, over a complete scheduled slot census; a comparison's outcome never controls
membership), DR3 (the stop metrics: the control track's stop in force, V1's classifier rerun on
the current and exact prior provider hours, the control anchor), Q17 (suppressed envelope
elements count), Q20, Q25 and Q41 (``SETUP_DETECTOR_EVALUABLE_V1``), Q57, Q58 and Q59.

- **The inputs.** The two tracks' recomputed chronologies (stage 3), over one epoch, and a stop
  source giving each hourly slot's reads: V1's provider rows of the slot's hour and of the
  exact hour before, and each role's reference hour (``StopInputs``). Every decision record
  comes from the chronology's own recomputation; nothing is read back from a presented record.
- **The census.** Every scheduled daily decision for the five decision metrics, and every
  scheduled hourly slot for the three stop metrics, from the chronologies' own slot census.
- **Each slot, per metric,** carries (S5A-7):
  - exactly one of V1's observation states, with reasons from V1's vocabulary only (S5A-6): a
    state other than ``EVALUATED`` names what made the slot not evaluable or not comparable;
  - its path through V1's own universe chain, from ``ALL_SCHEDULED_DECISION_TIMES`` to the
    metric's universe, stopping at the first universe whose predicate it fails;
  - whether it is in the denominator: in the metric's universe and ``EVALUATED``.

  A slot fully evaluated but left out by a universe's own predicate (an hour with no event of
  the metric's class; a sizing slot where the tracks do not both permit an entry) is
  ``EVALUATED`` and outside the universe.
- **The pair.** A daily slot whose two decision records do not bind one shared-input digest and
  one strategy configuration is ``NOT_COMPARABLE`` with V1's ``EXOGENOUS_INPUT_DIVERGED``
  (``SHARED_EXOGENOUS_INPUT_RULE``, S5A-4, S5A-R1-2); so is the hourly slot decided at that same
  instant, and every hourly slot of two tracks run under different configurations, each still
  placed by the control track's own stop in force (S5A-R2-1, S5A-R2-3). A missing decision bar
  records a known configuration divergence beside it (S5A-R2-2).
- **Data validity** applies V1's definition to each metric's consuming owner: its required
  inputs present on both tracks. An incomplete owner result fails ``DATA_VALID_DECISION_TIMES``
  (S5A-R1-3).
- **Membership** reads each track's own evaluability only, never whether the two tracks agree.
- **Aggregation** is V1's own: ``aggregate_stage_b_metric`` for the seven rates and
  ``risk_size_p95`` for risk size. A real aggregate refuses before V1's lifecycle permits one.
- **Replay** recomputes the evidence from the chronologies and the stop source and compares
  the presented evidence as presented: it must hold JSON values of their exact types only, and
  a field of another type differs (S5A-3, S5A-R1-1).
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Mapping, Protocol, Sequence

from btc_predictor.backtest.engine import APPLIED, EXECUTED, EXPIRED, MISSED, REFUSED, STALE
from btc_predictor.portfolio.state_machine import POSITION_STATES, WATCH, restore_position_lifecycle, start_position_lifecycle
from btc_predictor.research import prospective_integration_corpus as _v1
from btc_predictor.research import prospective_r1_chronology as X
from btc_predictor.research import prospective_r1_composition as M
from btc_predictor.research import prospective_r1_drift as D
from btc_predictor.risk.invalidation import INVALIDATION_DIRECTIONS

METRIC_LAYER_VERSION = "PROSPECTIVE_METRIC_LAYER_V1"
EVIDENCE_VERSION = "PROSPECTIVE_METRIC_EVIDENCE_V1"
DIGEST_FIELD = M.DIGEST_FIELD
_HOUR = timedelta(hours=1)

CONTROL = _v1.CONTROL_REFERENCE_ROLE
CANDIDATE = _v1.CANDIDATE_REFERENCE_ROLE
ROLES = (CONTROL, CANDIDATE)
_SIDE = {CONTROL: "CONTROL", CANDIDATE: "CANDIDATE"}

DAILY_METRICS = (
    _v1.REGIME_METRIC,
    _v1.SETUP_METRIC,
    _v1.TRADE_ACTION_METRIC,
    _v1.TRADE_ELIGIBILITY_METRIC,
    _v1.RISK_SIZE_METRIC,
)
STOP_METRICS = (_v1.CROSS_MARKET_METRIC, _v1.ISOLATED_VENUE_METRIC, _v1.GAP_THROUGH_METRIC)
METRICS = tuple(sorted(DAILY_METRICS + STOP_METRICS))

# the composition's setup keys, in V1's detector order (V1's names carry a SETUP_ prefix)
SETUP_ORDER = tuple(name.removeprefix("SETUP_") for name in _v1._SETUP_DETECTORS)

# V1's observation reasons, with the shared-input rule's own reason (SHARED_EXOGENOUS_INPUT_RULE)
REASON_VOCABULARY = tuple(sorted({*_v1.OBSERVATION_REASON_VOCABULARY, _v1.EXOGENOUS_DIVERGENCE_REASON}))
# the state each reason takes (V1's grouping); EXOGENOUS_INPUT_DIVERGED is NOT_COMPARABLE by V1's rule
_REASON_STATE = {
    **{reason: _v1.STATE_NOT_EVALUABLE for reason in _v1.NOT_EVALUABLE_REASONS},
    **{reason: _v1.STATE_NOT_COMPARABLE for reason in _v1.NOT_COMPARABLE_REASONS},
    **{reason: _v1.STATE_DATA_QUALITY_FAIL for reason in _v1.DATA_QUALITY_FAIL_REASONS},
    **{reason: _v1.STATE_REFERENCE_UNAVAILABLE for reason in _v1.REFERENCE_UNAVAILABLE_REASONS},
    _v1.EXOGENOUS_DIVERGENCE_REASON: _v1.STATE_NOT_COMPARABLE,
}

ALL_SCHEDULED = _v1.UNIVERSE_ALL_SCHEDULED
DATA_VALID = _v1.UNIVERSE_DATA_VALID
SETUP_EVALUABLE = _v1.UNIVERSE_SETUP_EVALUABLE
ELIGIBILITY_EVALUABLE = _v1.UNIVERSE_ELIGIBILITY_EVALUABLE
TRADE_ELIGIBLE = _v1.UNIVERSE_TRADE_ELIGIBLE
STOP_ACTIVE = _v1.UNIVERSE_STOP_ACTIVE_SLOTS


class MetricRefused(ValueError):
    """The metric layer refused its inputs or a presented record."""


def _reference_unavailable(role: str) -> str:
    return f"{_SIDE[role]}_REFERENCE_UNAVAILABLE"


def _track_not_evaluable(role: str) -> str:
    return f"{_SIDE[role]}_TRACK_NOT_EVALUABLE"


def _chains() -> dict[str, tuple[str, ...]]:
    """V1's own chain of universes for each metric, from ALL_SCHEDULED to the metric's universe."""

    contracts = _v1.metric_evidence_contracts()["contracts"]
    definitions = _v1.decision_universe_contract()["universes"]
    out = {}
    for metric in _v1.TARGET_METRICS:
        chain = [contracts[metric]["universe"]]
        while definitions[chain[-1]]["parent_universe"] is not None:
            chain.append(definitions[chain[-1]]["parent_universe"])
        out[metric] = tuple(reversed(chain))
    return out


_UNIVERSE_CHAINS = _chains()


def _metric_universe(metric: str) -> str:
    return _UNIVERSE_CHAINS[metric][-1]


@D.pinned
def universe_chain(metric: str) -> tuple[str, ...]:
    """V1's own chain of universes for a metric, read once from V1's contracts at import."""

    return _UNIVERSE_CHAINS[metric]


def _check_vocabulary() -> None:
    """Every name this layer uses is V1's, fixed at import."""

    if set(METRICS) != set(_v1.TARGET_METRICS) or len(METRICS) != len(_v1.TARGET_METRICS):
        raise MetricRefused("the metric layer covers exactly V1's eight target metrics")
    if set(SETUP_ORDER) != set(M.SETUPS) or len(SETUP_ORDER) != len(M.SETUPS):
        raise MetricRefused("the composition's setups are V1's four detectors")
    if sorted(_REASON_STATE) != list(REASON_VOCABULARY):
        raise MetricRefused("every reason has exactly one V1 state")
    for role in ROLES:
        if _reference_unavailable(role) not in REASON_VOCABULARY or _track_not_evaluable(role) not in REASON_VOCABULARY:
            raise MetricRefused(f"the {role} reasons are V1's vocabulary")
    if X.TRACK_BY_ROLE[CONTROL] != _v1.CONTROL_TRACK:
        raise MetricRefused("the control role's track is V1's control track")
    for metric in METRICS:
        chain = universe_chain(metric)
        if chain[0] != ALL_SCHEDULED or (metric in STOP_METRICS) != (STOP_ACTIVE in chain):
            raise MetricRefused(f"{metric}'s universe chain is not V1's")


_check_vocabulary()


def _outcome(
    metric: str,
    passed: Sequence[str],
    *,
    reasons: Sequence[str] = (),
    member: bool,
    hit: bool | None = None,
    evidence: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One slot's record for one metric.

    ``passed`` names the universes of the metric's chain the slot belongs to, in order; the
    first one after them, if any, is the universe whose predicate it fails. With no reasons the
    slot is EVALUATED; its reasons otherwise fix its state, V1's grouping, and must agree.
    """

    chain = _UNIVERSE_CHAINS[metric]
    if tuple(passed) != chain[: len(passed)] or not passed:
        raise MetricRefused(f"a slot's universes follow {metric}'s chain from {ALL_SCHEDULED}")
    in_universe = len(passed) == len(chain)
    if member != in_universe:
        raise MetricRefused("membership is the whole chain")
    if any(reason not in REASON_VOCABULARY for reason in reasons):
        raise MetricRefused(f"a metric reason is V1's vocabulary: {sorted(set(reasons) - set(REASON_VOCABULARY))}")
    states = {_REASON_STATE[reason] for reason in reasons}
    if len(states) > 1:
        # a missing reference is the slot's state, with any other reasons beside it
        states = {_v1.STATE_REFERENCE_UNAVAILABLE} if _v1.STATE_REFERENCE_UNAVAILABLE in states else states
    if len(states) > 1:
        raise MetricRefused(f"a slot's reasons name one state: {sorted(states)}")
    state = states.pop() if states else _v1.STATE_EVALUATED
    in_denominator = in_universe and state == _v1.STATE_EVALUATED
    if in_denominator != isinstance(hit, bool):
        raise MetricRefused("exactly a denominator slot has a numerator outcome")
    path = [[name, True] for name in passed]
    if not in_universe:
        path.append([chain[len(passed)], False])
    return {
        "evidence": json.loads(M.canonical_json(dict(evidence or {}))),
        "in_denominator": in_denominator,
        "in_universe": in_universe,
        "numerator_hit": hit,
        "reason_codes": sorted(set(reasons)),
        "state": state,
        "universe_path": path,
    }


# ---------------------------------------------------------------------------
# The five decision metrics, per daily slot
# ---------------------------------------------------------------------------


def _decision(entry: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """A track's daily decision record, or ``None`` when its decision bar was absent at the
    decision, so that track's reference was unavailable."""

    daily = entry["daily"]
    if daily is None:
        raise MetricRefused("a daily slot's entry carries its daily outcome")
    if daily["outcome"] == X.DAILY_DECIDED:
        if not isinstance(entry["decision"], Mapping):
            raise MetricRefused("a decided slot carries its decision record")
        return entry["decision"]
    if daily["outcome"] == X.DAILY_REFERENCE_BAR_MISSING:
        if entry["decision"] is not None:
            raise MetricRefused("a slot without its decision bar carries no decision")
        return None
    raise MetricRefused(f"unknown daily outcome {daily['outcome']!r}")


def _regime(record: Mapping[str, Any]) -> tuple[bool, dict[str, Any]]:
    regime = record["regime"]
    evaluable = regime["complete"] is True and regime["classification"] is not None
    # V1's regime contract (XR1-3): the raw and smoothed scores are persisted beside the compared
    # categorical label, as evidence; they are never the compared field
    return evaluable, {"classification": regime["classification"], "complete": regime["complete"], "score": regime["score"],
                       "smoothed_score": regime["smoothed_score"]}


def _setups(record: Mapping[str, Any]) -> tuple[bool, dict[str, Any]]:
    setups = record["setups"]
    if sorted(setups) != sorted(SETUP_ORDER):
        raise MetricRefused("a decision record holds exactly the four detectors")
    evaluable = all(setups[name]["evaluable"] is True for name in SETUP_ORDER)
    return evaluable, {
        "evaluable": [setups[name]["evaluable"] for name in SETUP_ORDER],
        "vector": [setups[name]["state"] for name in SETUP_ORDER],
    }


def _envelope(record: Mapping[str, Any]) -> tuple[bool, dict[str, Any]]:
    envelope = record["envelope"]
    # Q17: action, acceptance state and lifecycle-event identity, suppressed elements included
    projection = [[item["action"], item["state"], item["lifecycle_event"]] for item in envelope["elements"]]
    return envelope["complete"] is True, {"complete": envelope["complete"], "projection": projection}


def _permission(record: Mapping[str, Any]) -> dict[str, Any]:
    permission = record["permission"]
    state = permission["state"]
    if state not in (M.PERMITTED, M.NOT_PERMITTED, M.NOT_COMPARABLE):
        raise MetricRefused(f"unknown permission state {state!r}")
    references = permission["sources"]["reference_availability"]
    return {
        "blocking_owner": permission["blocking_owner"],
        "failing": list(permission["failing"]),
        "missing_references": sorted(role for role in ROLES if references.get(role) is not True),
        "open_position": "lifecycle_state" in permission["failing"],
        "no_positive_size": permission["reasons"].get("risk_capacity") == M.REASON_NO_POSITIVE_SIZE,
        "state": state,
        "unresolved": list(permission["unresolved"]),
    }


def _notional(record: Mapping[str, Any]) -> Decimal:
    """A permitted track's initial position size, complete and strictly positive (V1's sizing universe)."""

    sizing = record["sizing"]
    size = sizing["size"] if isinstance(sizing, Mapping) else None
    if not isinstance(size, Mapping) or size["complete"] is not True or size["position_notional"] is None:
        raise MetricRefused("a permitted entry carries a complete initial position size")
    notional = Decimal(str(size["position_notional"]))
    if not notional.is_finite() or notional <= 0:
        raise MetricRefused("a permitted entry's position notional is strictly positive")
    return notional


def _daily_slot(
    control_entry: Mapping[str, Any],
    candidate_entry: Mapping[str, Any],
    configurations: Mapping[str, str] | None = None,
) -> dict[str, dict[str, Any]]:
    """The five decision metrics at one scheduled daily decision; membership reads each
    track's own evaluability, the numerator only then compares the two tracks.
    ``configurations`` are the two chronologies' strategy configurations, known whether or not
    each track decided."""

    records = {CONTROL: _decision(control_entry), CANDIDATE: _decision(candidate_entry)}
    unavailable = [_reference_unavailable(role) for role in ROLES if records[role] is None]
    base = [ALL_SCHEDULED]
    if unavailable:
        # DATA_VALID needs each consuming owner's required inputs, the decision bar first; a
        # divergence the chronologies already show is recorded beside it (S5A-R2-2)
        evidence: dict[str, Any] = {"decided": {role: records[role] is not None for role in ROLES}}
        reasons = list(unavailable)
        if configurations is not None and configurations[CONTROL] != configurations[CANDIDATE]:
            reasons.append(_v1.EXOGENOUS_DIVERGENCE_REASON)
            evidence["strategy_config_sha256"] = dict(configurations)
        return {metric: _outcome(metric, base, reasons=reasons, member=False, evidence=evidence) for metric in DAILY_METRICS}
    shared = {
        role: {"shared_inputs_sha256": records[role]["shared_inputs_sha256"],
               "strategy_config_sha256": records[role]["strategy_config_sha256"]}
        for role in ROLES
    }
    if shared[CONTROL] != shared[CANDIDATE]:
        # V1's SHARED_EXOGENOUS_INPUT_RULE, the strategy configuration among them: never
        # compared, recorded NOT_COMPARABLE (S5A-4, S5A-R1-2)
        return {metric: _outcome(metric, base, reasons=[_v1.EXOGENOUS_DIVERGENCE_REASON], member=False, evidence=shared)
                for metric in DAILY_METRICS}
    if any(type(records[role]["data_quality"]["data_quality_fail"]) is not bool for role in ROLES):
        raise MetricRefused("a decision record resolves its hard data-quality state")
    valid = [ALL_SCHEDULED, DATA_VALID]
    out: dict[str, dict[str, Any]] = {}

    def compared(metric: str, view) -> tuple[bool, dict[str, Any]]:
        """DATA_VALID applies V1's definition to the metric's consuming owner (S5A-R1-3): its
        required inputs present on both tracks. A track whose owner result is incomplete
        lacks one, so the slot fails DATA_VALID, naming that track not evaluable."""

        facts = {role: view(records[role]) for role in ROLES}
        evidence = {role: facts[role][1] for role in ROLES}
        failing = [_track_not_evaluable(role) for role in ROLES if not facts[role][0]]
        if failing:
            out[metric] = _outcome(metric, base, reasons=failing, member=False, evidence=evidence)
            return False, evidence
        return True, evidence

    # REGIME_EVALUABLE: both tracks hold a complete regime classification
    ok, evidence = compared(_v1.REGIME_METRIC, _regime)
    if ok:
        hit = evidence[CONTROL]["classification"] != evidence[CANDIDATE]["classification"]
        out[_v1.REGIME_METRIC] = _outcome(_v1.REGIME_METRIC, universe_chain(_v1.REGIME_METRIC), member=True, hit=hit, evidence=evidence)
    # SETUP_EVALUABLE: both tracks hold all four detectors evaluable (SETUP_DETECTOR_EVALUABLE_V1)
    setup_ok, evidence = compared(_v1.SETUP_METRIC, _setups)
    setup_failing = out[_v1.SETUP_METRIC]["reason_codes"] if not setup_ok else []
    if setup_ok:
        hit = evidence[CONTROL]["vector"] != evidence[CANDIDATE]["vector"]
        out[_v1.SETUP_METRIC] = _outcome(_v1.SETUP_METRIC, universe_chain(_v1.SETUP_METRIC), member=True, hit=hit, evidence=evidence)
    # ACTION_EVALUABLE: both tracks produce a complete ordered envelope, flat or in position
    ok, evidence = compared(_v1.TRADE_ACTION_METRIC, _envelope)
    if ok:
        hit = evidence[CONTROL]["projection"] != evidence[CANDIDATE]["projection"]
        out[_v1.TRADE_ACTION_METRIC] = _outcome(_v1.TRADE_ACTION_METRIC, universe_chain(_v1.TRADE_ACTION_METRIC), member=True,
                                                hit=hit, evidence=evidence)
    # ELIGIBILITY_EVALUABLE: setup-evaluable slots where each track's permission is resolved; the
    # sizing chain shares it, through TRADE_ELIGIBLE in both tracks
    permissions = {role: _permission(records[role]) for role in ROLES}
    evidence = {"permission": permissions}
    eligibility_reasons: list[str] = []
    # the eligibility owner's inputs include the four detectors' and its own: one missing fails DATA_VALID
    eligibility_passed = base
    if not setup_ok:
        eligibility_reasons = setup_failing
    else:
        missing = sorted({_reference_unavailable(role) for p in permissions.values()
                          if "reference_availability" in p["unresolved"] for role in p["missing_references"]})
        unresolved = [_track_not_evaluable(role) for role in ROLES if permissions[role]["state"] == M.NOT_COMPARABLE]
        eligibility_reasons = missing + unresolved
    for metric in (_v1.TRADE_ELIGIBILITY_METRIC, _v1.RISK_SIZE_METRIC):
        if eligibility_reasons:
            out[metric] = _outcome(metric, eligibility_passed, reasons=eligibility_reasons, member=False, evidence=evidence)
    if not eligibility_reasons:
        hit = (permissions[CONTROL]["state"] == M.PERMITTED) != (permissions[CANDIDATE]["state"] == M.PERMITTED)
        out[_v1.TRADE_ELIGIBILITY_METRIC] = _outcome(_v1.TRADE_ELIGIBILITY_METRIC, universe_chain(_v1.TRADE_ELIGIBILITY_METRIC),
                                                     member=True, hit=hit, evidence=evidence)
        sizing_passed = [*valid, SETUP_EVALUABLE, ELIGIBILITY_EVALUABLE]
        permitted = {role: permissions[role]["state"] == M.PERMITTED for role in ROLES}
        if all(permitted.values()):
            notionals = {role: _notional(records[role]) for role in ROLES}
            out[_v1.RISK_SIZE_METRIC] = _outcome(
                _v1.RISK_SIZE_METRIC, universe_chain(_v1.RISK_SIZE_METRIC), member=True,
                hit=notionals[CONTROL] != notionals[CANDIDATE],
                evidence={"position_notional": {role: str(notionals[role]) for role in ROLES}},
            )
        else:
            reasons: list[str] = []
            if any(permitted.values()):
                other = next(role for role in ROLES if not permitted[role])
                if permissions[other]["open_position"]:
                    reasons = ["ONE_TRACK_POSITION_ACTIVE_ONE_TRACK_FLAT"]
                elif permissions[other]["no_positive_size"]:
                    reasons = ["ONE_TRACK_PRODUCED_NO_POSITIVE_RISK_SIZE"]
            # otherwise EVALUATED: both permissions resolved, the universe's own predicate fails
            out[_v1.RISK_SIZE_METRIC] = _outcome(_v1.RISK_SIZE_METRIC, sizing_passed, reasons=reasons, member=False, evidence=evidence)
    if sorted(out) != sorted(DAILY_METRICS):
        raise MetricRefused("every decision metric has one record at every daily slot")
    return out


# ---------------------------------------------------------------------------
# V1's trade-action reproduction evidence (XR1-4): beside the compared envelope, never compared
# ---------------------------------------------------------------------------

# an engine event that ends an intent's life: filled, applied, refused, missed, stale or expired
RESOLVING_EVENT_STATUSES = frozenset({APPLIED, EXECUTED, EXPIRED, MISSED, REFUSED, STALE})
RESOLVING_HANDOFFS = frozenset({X.HANDOFF_EXPIRED, X.HANDOFF_STALE})
REPRODUCTION_NO_INTENT = "NO_INTENT_ISSUED"
REPRODUCTION_RESOLVED = "EVERY_INTENT_RESOLVED"
REPRODUCTION_UNRESOLVED = "UNRESOLVED_AT_CHRONOLOGY_END"


def _state_view(state: Mapping[str, Any]) -> dict[str, Any]:
    """V1's portfolio-state evidence of one sealed track state: its lifecycle state, tranches, active
    stop and NAV, with the state's digest. A state without a lifecycle is the frozen flat genesis, in
    the lifecycle owner's starting state."""

    lifecycle = state["lifecycle"]
    return {
        "active_stop": state["stop_price"],
        "lifecycle_state": WATCH if lifecycle is None else lifecycle["state"],
        "nav": state["nav"],
        "state_sha256": state[DIGEST_FIELD],
        "tranches": [] if lifecycle is None else lifecycle["tranches"],
    }


def _resolution(kind: str, source_id: str, decided_at: str, entry: Mapping[str, Any]) -> tuple[str, str] | None:
    """How one later entry of the chronology ends an intent the decision issued, and when, or
    ``None``: its hand-off recorded stale or expired, an execution expiry, a dropped ADD's follow-up,
    or the engine's own event ending it, each as the entry records it. The time is the one its owner
    records, on Q42's clock (XR1-R1-2): the engine's event at its own ``occurred_at``, a bar's close;
    a follow-up at its own ``resolved_at``; a hand-off or an execution expiry at the slot instant
    recording it, the slot's decision time."""

    handoff = entry["handoff"]
    if handoff is not None and handoff["intent"]["source_id"] == source_id and handoff["outcome"] in RESOLVING_HANDOFFS:
        return f"HANDOFF_{handoff['outcome']}", entry["decision_time"]
    expiry = entry["execution_expiry"]
    if expiry is not None and expiry["intent"]["source_id"] == source_id:
        return f"HANDOFF_{expiry['outcome']}", entry["decision_time"]
    followup = entry["followup"]
    if kind == "pending_add" and followup is not None and followup["decision_time"] == decided_at \
            and followup["outcome"] == M.FOLLOWUP_ADD_DROPPED:
        return M.FOLLOWUP_ADD_DROPPED, followup["resolved_at"]
    for event in entry["events"]:
        if event["source_id"] == source_id and event["status"] in RESOLVING_EVENT_STATUSES:
            return event["status"], event["occurred_at"]
    return None


def _reproduction(entries: Sequence[Mapping[str, Any]], index: int) -> dict[str, Any] | None:
    """V1's reproduction evidence for one track's action at one daily decision: the lifecycle state
    before, the envelope's lifecycle events, the lifecycle state after, and each state's tranches,
    active stop and NAV. Under Q42 a decided intent executes after its decision, so the state after is
    the chronology's state once every intent the decision issued has ended, at the later entry that
    records it; a decision issuing none leaves its own state in force. ``None`` when the track had no
    decision there (its decision bar absent)."""

    entry = entries[index]
    decision = entry["decision"]
    if decision is None:
        return None
    before = _state_view(entry["state"])
    issued = [(kind, decision[kind]["source_id"]) for kind in ("intent", "pending_add") if decision[kind] is not None]
    intents, after = [], before if not issued else None
    if issued:
        latest = None
        for kind, source_id in issued:
            found = None
            for later in entries[index + 1:]:
                ended = _resolution(kind, source_id, entry["decision_time"], later)
                if ended is not None:
                    found = (*ended, later)
                    break
            intents.append({"entry_sha256": None if found is None else found[2][DIGEST_FIELD], "kind": kind,
                            "outcome": None if found is None else found[0],
                            "resolved_at": None if found is None else found[1], "source_id": source_id})
            if found is not None and (latest is None or found[2]["observation_time"] > latest["observation_time"]):
                latest = found[2]
        if all(item["outcome"] is not None for item in intents):
            after = _state_view(latest["state"])
    return {
        "after": after,
        "before": before,
        "intents": intents,
        "lifecycle_event": [element["lifecycle_event"] for element in decision["envelope"]["elements"]],
        "lifecycle_state_after": None if after is None else after["lifecycle_state"],
        "lifecycle_state_before": before["lifecycle_state"],
        "pre_slot_state_sha256": decision["pre_slot_state_sha256"],
        "resolution": REPRODUCTION_NO_INTENT if not issued else REPRODUCTION_RESOLVED if after is not None else REPRODUCTION_UNRESOLVED,
    }


# ---------------------------------------------------------------------------
# The three stop metrics, per hourly slot (DR3, RR5, V1's stop-event taxonomy)
# ---------------------------------------------------------------------------


class StopSource(Protocol):
    """Supplies one hourly stop slot's reads, under its own hourly decision's receipt."""

    @D.pinned
    def stop_inputs(self, observation_time: datetime) -> X.StopInputs: ...


def _first_divergences(control_states: Sequence[Any], candidate_states: Sequence[Any]) -> list[datetime | None]:
    """For each slot, the decision time of the first earlier slot after which the two tracks'
    states differ, or ``None``: V1's ``first_divergence_decision_time``, evidence only."""

    out: list[datetime | None] = []
    first: datetime | None = None
    for (hour, control_state, _), (other, candidate_state, _) in zip(control_states, candidate_states, strict=True):
        if hour != other:
            raise MetricRefused("the two tracks share one slot census")
        # the states at this bar's open are the states after the slot before, decided at
        # that slot's own decision, before this slot's
        if first is None and control_state[DIGEST_FIELD] != candidate_state[DIGEST_FIELD]:
            first = _v1.decision_time_for(hour - _HOUR, _v1.STOP_HOURLY_CADENCE)
        out.append(first)
    return out


def _reference_reaches(reference: Mapping[str, Any], field: str, stop: Decimal, direction: str) -> bool:
    return _v1._at_or_beyond_stop(Decimal(str(reference[field])), stop, direction)


@D.pinned
def active_stop_identity(installer: Mapping[str, Any], stop_price: str, direction: str, track: str) -> str:
    """The control lifecycle's active stop with its installing transition: one identity for one
    installed stop, whatever the state's marked NAV (S5A-5)."""

    return M.digest({"direction": direction, "installer": dict(installer), "stop_price": stop_price, "track": track})


def _unclassifiable_reasons(classification: Mapping[str, Any]) -> list[str]:
    """Q59: below the provider quorum, V1's PROVIDER_QUORUM_ABSENT; with the quorum met but a
    missing venue blocking the class, REQUIRED_INPUT_MISSING. The classifier's own codes stay
    in its record."""

    if len(classification["available_provider_ids"]) < _v1.PROVIDER_QUORUM:
        return ["PROVIDER_QUORUM_ABSENT"]
    if classification["missing_provider_ids"]:
        return ["REQUIRED_INPUT_MISSING"]
    # the remaining NOT_CLASSIFIABLE branch: a touch whose observed non-touching quorum is absent
    return ["PROVIDER_QUORUM_ABSENT"]


# a track's lifecycle, in the lifecycle owner's own record form (S5A-R4-1)
_LIFECYCLE_FIELDS = tuple(sorted(start_position_lifecycle(symbol="BTC").as_record()))


def _position_state(state: Any, role: str) -> tuple[str, str | None]:
    """A track's position state at a slot's open, and its direction while one is held: the
    sealed state record ``states_at_slot_opens`` presents. A track without a lifecycle is at
    the frozen flat genesis, exactly, and so in the lifecycle owner's starting state ``WATCH``;
    any other lifecycle is the owner's complete record, which the owner's own
    ``restore_position_lifecycle`` replays from its transitions and reproduces exactly, and the
    outer position fields are that lifecycle's own (S5A-R3-1, S5A-R4-1, S5B-7, S5B-R1-7)."""

    genesis = X.flat_genesis_state()
    if type(state) is not dict or sorted(state) != sorted(genesis):
        raise MetricRefused(f"the {role} track's state is a position-state record")
    if X.first_difference(M.sealed({key: value for key, value in state.items() if key != DIGEST_FIELD}), state) is not None:
        raise MetricRefused(f"the {role} track's state is sealed by its own digest")
    lifecycle = state["lifecycle"]
    if lifecycle is None:
        if X.first_difference(genesis, state) is not None:
            raise MetricRefused(f"a {role} track without a lifecycle is at the frozen flat genesis")
        return WATCH, None
    if type(lifecycle) is not dict or tuple(sorted(lifecycle)) != _LIFECYCLE_FIELDS:
        raise MetricRefused(f"the {role} track's lifecycle is the lifecycle owner's complete record")
    if lifecycle["state"] not in POSITION_STATES or lifecycle["direction"] not in INVALIDATION_DIRECTIONS:
        raise MetricRefused(f"the {role} track's lifecycle holds the owner's state and direction")
    try:
        restored = restore_position_lifecycle(lifecycle)
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise MetricRefused(f"the {role} track's lifecycle is not one the lifecycle owner restores: {exc}") from exc
    if X.first_difference(json.loads(M.canonical_json(restored.as_record())), lifecycle) is not None:
        raise MetricRefused(f"the {role} track's lifecycle is not the record its own transitions replay to")
    if not X.position_fields_match(state):  # S5B-R1-7: the outer fields are the lifecycle's own
        raise MetricRefused(f"the {role} track's position fields are not its lifecycle's")
    return lifecycle["state"], lifecycle["direction"]


def _stop_slot(
    hour: datetime,
    control_state: Mapping[str, Any],
    control_stop: Mapping[str, Any],
    candidate_state: Mapping[str, Any],
    divergence: datetime | None,
    source: StopSource,
    configurations: Mapping[str, str] | None = None,
    shared_diverged: bool = False,
) -> tuple[dict[str, Any] | None, X.StopInputs | None, dict[str, dict[str, Any]]]:
    """The three stop metrics at one hourly slot, anchored to the control track's stop in force.

    V1's SHARED_EXOGENOUS_INPUT_RULE: when the two tracks run under different strategy
    configurations, or their shared inputs diverged at this slot's own decision instant (a daily
    decision's, ``shared_diverged``), the slot is never compared and nothing is read
    (S5A-R1-2, S5A-R2-1). Its membership of STOP_ACTIVE_EVALUATION_SLOTS still follows the
    control track's own stop in force (S5A-R2-3).
    """

    base = [ALL_SCHEDULED]
    # S5B-7: before anything is decided, the control state is checked whole and its stop is that
    # state's own, field for field: its hour, track, quantity, price, installer and digest
    control_position, direction = _position_state(control_state, CONTROL)
    own = X._stop_record(control_state, hour, X.TRACK_BY_ROLE[CONTROL])
    if X.first_difference(json.loads(M.canonical_json(own)), json.loads(M.canonical_json(control_stop))) is not None:
        raise MetricRefused("the control stop is its own state's at the slot's open")
    exogenous: list[str] = []
    state_evidence: dict[str, Any] = {"control_state_sha256": control_stop["state_sha256"]}
    if configurations is not None and configurations[CONTROL] != configurations[CANDIDATE]:
        exogenous = [_v1.EXOGENOUS_DIVERGENCE_REASON]
        state_evidence["strategy_config_sha256"] = dict(configurations)
    if shared_diverged:
        exogenous = [_v1.EXOGENOUS_DIVERGENCE_REASON]
        state_evidence["shared_inputs_diverged_at_this_decision"] = True
    open_quantity = Decimal(str(control_stop["open_quantity"]))
    if open_quantity <= 0 or control_stop["stop_price"] is None:
        return None, None, {metric: _outcome(metric, base, reasons=["CONTROL_TRACK_HAS_NO_ACTIVE_STOP", *exogenous], member=False,
                                             evidence=state_evidence) for metric in STOP_METRICS}
    if control_stop["installer"] is None:
        return None, None, {metric: _outcome(metric, base, reasons=["CONTROL_STOP_IDENTITY_UNAVAILABLE", *exogenous], member=False,
                                             evidence=state_evidence) for metric in STOP_METRICS}
    if direction is None:
        raise MetricRefused("an open control stop is read from its own state, which carries its lifecycle")
    stop = Decimal(str(control_stop["stop_price"]))
    anchor = {
        "active_stop_identity": active_stop_identity(control_stop["installer"], str(stop), direction, control_stop["track"]),
        "control_state_sha256": control_stop["state_sha256"],
        "direction": direction,
        "installer": control_stop["installer"],
        "stop_price": str(stop),
        "track": control_stop["track"],
    }
    if exogenous:
        active = [ALL_SCHEDULED, STOP_ACTIVE]
        return {**anchor, "classification": None}, None, {
            metric: _outcome(metric, active, reasons=exogenous, member=False, evidence={**state_evidence,
                             "active_stop_identity": anchor["active_stop_identity"]}) for metric in STOP_METRICS}
    # the candidate's position state is the classifier's evidence only, never membership (V1's
    # POST_DIVERGENCE_STOP_SEMANTICS). A candidate still at the frozen flat genesis has no
    # lifecycle yet: it is in the lifecycle owner's own starting state, ``WATCH``, the state
    # ``start_position_lifecycle`` opens every track in (S5A-R3-1)
    candidate_position, _ = _position_state(candidate_state, CANDIDATE)
    anchor["candidate_position_state"] = candidate_position
    inputs = source.stop_inputs(hour)
    if type(inputs) is not X.StopInputs or inputs.observation_time != hour:
        raise MetricRefused("a stop source returns the slot's own StopInputs")
    slot = _v1.StopEvaluationSlot(
        observation_time=hour,
        track=_v1.CONTROL_TRACK,
        direction=direction,
        active_stop=stop,
        active_stop_identity=anchor["active_stop_identity"],
        control_position_state=control_position,
        candidate_position_state=candidate_position,
        providers=inputs.providers,
        prior_providers=inputs.prior_providers,
        first_divergence_decision_time=divergence,
    )
    classification = _v1.classify_stop_event(slot)
    references = inputs.references
    unavailable = [_reference_unavailable(role) for role in ROLES if references[role] is None]
    field = _v1.STOP_RELEVANT_FIELD[direction]
    evidence = {"active_stop_identity": anchor["active_stop_identity"], "inputs_sha256": inputs.as_record()[DIGEST_FIELD]}
    active = [ALL_SCHEDULED, STOP_ACTIVE]
    unclassifiable = classification["classification"] == _v1.EVENT_NOT_CLASSIFIABLE

    def event(metric: str, member: bool, compare_field: str, suppressed: bool) -> dict[str, Any]:
        if unclassifiable:
            return _outcome(metric, active, reasons=_unclassifiable_reasons(classification), member=False, evidence=evidence)
        if not member:
            return _outcome(metric, active, member=False, evidence=evidence)  # classified, not this class
        if unavailable:
            return _outcome(metric, universe_chain(metric), reasons=unavailable, member=True, evidence=evidence)
        outcomes = {role: _reference_reaches(references[role], compare_field, stop, direction) for role in ROLES}
        hit = (not outcomes[CANDIDATE]) if suppressed else outcomes[CANDIDATE]
        return _outcome(metric, universe_chain(metric), member=True, hit=hit,
                        evidence={**evidence, "compared_field": compare_field, "reference_reaches_stop": outcomes})

    out = {
        # the candidate reference also reaches the stop-relevant extreme: the shared move is preserved
        _v1.CROSS_MARKET_METRIC: event(_v1.CROSS_MARKET_METRIC, classification["classification"] == _v1.EVENT_CROSS_MARKET,
                                       field, suppressed=False),
        # the candidate reference does not reach it: the single-venue wick is suppressed
        _v1.ISOLATED_VENUE_METRIC: event(_v1.ISOLATED_VENUE_METRIC, classification["classification"] == _v1.EVENT_ISOLATED_VENUE,
                                         field, suppressed=True),
    }
    gap = classification["gap_through_state"]
    if not unclassifiable and gap == _v1.GAP_THROUGH_NOT_EVALUABLE:
        # no prior required-provider consensus close: V1's two gap-through reasons, its classifier's own
        prior = sorted({"NO_PRIOR_OBSERVABLE_REFERENCE_PRICE", "PRIOR_REFERENCE_SESSION_MISSING"} & set(classification["reason_codes"]))
        if len(prior) != 2:
            raise MetricRefused("a gap-through without its prior consensus carries V1's two reasons")
        out[_v1.GAP_THROUGH_METRIC] = _outcome(_v1.GAP_THROUGH_METRIC, active, reasons=prior, member=False, evidence=evidence)
    else:
        # the candidate reference is TRIGGERED at the control stop on the current open
        out[_v1.GAP_THROUGH_METRIC] = event(_v1.GAP_THROUGH_METRIC, gap == _v1.GAP_THROUGH_EVENT, "open", suppressed=False)
    return {**anchor, "classification": classification}, inputs, out


# ---------------------------------------------------------------------------
# The evidence, its aggregation and its replay
# ---------------------------------------------------------------------------


def _check_pair(control: X.TrackChronology, candidate: X.TrackChronology) -> None:
    for chronology, role in ((control, CONTROL), (candidate, CANDIDATE)):
        if type(chronology) is not X.TrackChronology:
            raise MetricRefused("the metric layer reads recomputed track chronologies")
        if chronology.role != role or chronology.track != X.TRACK_BY_ROLE[role]:
            raise MetricRefused(f"the {_SIDE[role].lower()} chronology is the {role} track's")
    if (control.genesis_cutoff, control.last_decision) != (candidate.genesis_cutoff, candidate.last_decision):
        raise MetricRefused("the two tracks cover one epoch")


def _require_synthetic_or_authorized(synthetic: Any) -> None:
    if not isinstance(synthetic, bool):
        raise MetricRefused("synthetic must be an explicit boolean")
    if not synthetic and _v1.CURRENT_LIFECYCLE_STATE not in (_v1.LIFECYCLE_SUFFICIENT, _v1.LIFECYCLE_EVALUATED):
        raise _v1.CollectionNotAuthorizedError(
            f"no real Stage-B aggregate may be produced before the protocol is {_v1.LIFECYCLE_SUFFICIENT}"
        )


def _aggregate(metric: str, slots: Sequence[Mapping[str, Any]], *, synthetic: bool) -> dict[str, Any]:
    outcomes = [slot["metrics"][metric] for slot in slots]
    states = {state: sum(1 for item in outcomes if item["state"] == state) for state in _v1.OBSERVATION_STATES}
    excluded: dict[str, int] = {}
    outside: dict[str, int] = {}
    for item in outcomes:
        if item["state"] != _v1.STATE_EVALUATED:
            for reason in item["reason_codes"]:
                key = f"{item['state']}:{reason}"
                excluded[key] = excluded.get(key, 0) + 1
        elif not item["in_universe"]:
            failed = item["universe_path"][-1][0]
            outside[failed] = outside.get(failed, 0) + 1
    members = [item for item in outcomes if item["in_denominator"]]
    if metric == _v1.RISK_SIZE_METRIC:
        _require_synthetic_or_authorized(synthetic)
        statistic = _v1.risk_size_p95(
            [Decimal(item["evidence"]["position_notional"][CANDIDATE]) for item in members],
            [Decimal(item["evidence"]["position_notional"][CONTROL]) for item in members],
        )
        numerator = None
    else:
        numerator = sum(1 for item in members if item["numerator_hit"])
        statistic = _v1.aggregate_stage_b_metric(metric, numerator=numerator, denominator=len(members), synthetic=synthetic)
    return {
        "denominator": len(members),
        "evaluated_outside_universe_by_universe": dict(sorted(outside.items())),
        "excluded_by_state_and_reason": dict(sorted(excluded.items())),
        "excluded_slots": len(outcomes) - states[_v1.STATE_EVALUATED],
        "in_universe": sum(1 for item in outcomes if item["in_universe"]),
        "included_slots": len(members),
        "numerator": numerator,
        "slot_count": len(outcomes),
        "states": states,
        "statistic": statistic,
        "universe": _metric_universe(metric),
    }


@D.pinned
def build_metric_evidence(
    *,
    control: X.TrackChronology,
    candidate: X.TrackChronology,
    stop_source: StopSource,
    synthetic: bool,
) -> dict[str, Any]:
    """V1's eight metrics over one epoch: every scheduled slot's record and the aggregates."""

    _check_pair(control, candidate)
    _require_synthetic_or_authorized(synthetic)
    control_entries, candidate_entries = control.entries, candidate.entries
    if [e["slot_id"] for e in control_entries] != [e["slot_id"] for e in candidate_entries]:
        raise MetricRefused("the two tracks share one slot census")
    configurations = {CONTROL: control.strategy_config_sha256, CANDIDATE: candidate.strategy_config_sha256}
    daily_slots = []
    for index, (control_entry, candidate_entry) in enumerate(zip(control_entries, candidate_entries, strict=True)):
        if (control_entry["daily"] is None) != (candidate_entry["daily"] is None):
            raise MetricRefused("the two tracks share one daily decision schedule")
        if control_entry["daily"] is None:
            continue
        daily_slots.append(
            {
                "candidate_entry_sha256": candidate_entry[DIGEST_FIELD],
                "control_entry_sha256": control_entry[DIGEST_FIELD],
                "daily_slot_id": control_entry["daily"]["daily_slot_id"],
                "decision_time": control_entry["decision_time"],
                "metrics": _daily_slot(control_entry, candidate_entry, configurations),
                # V1's trade-action reproduction evidence, beside the comparison (XR1-4)
                "trade_action_reproduction": {CONTROL: _reproduction(control_entries, index),
                                              CANDIDATE: _reproduction(candidate_entries, index)},
            }
        )
    # the daily decision instants whose shared inputs diverged: the hourly slot decided at that
    # same instant is not compared either (S5A-R2-1)
    diverged = {
        slot["decision_time"] for slot in daily_slots
        if _v1.EXOGENOUS_DIVERGENCE_REASON in slot["metrics"][_v1.REGIME_METRIC]["reason_codes"]
    }
    for chronology, entries in ((control, control_entries), (candidate, candidate_entries)):
        if any(entry["decision"] is not None and entry["decision"]["strategy_config_sha256"] != chronology.strategy_config_sha256
               for entry in entries):
            raise MetricRefused("a decision record binds its chronology's strategy configuration")
    control_states = X.states_at_slot_opens(control)
    candidate_states = X.states_at_slot_opens(candidate)
    divergences = _first_divergences(control_states, candidate_states)
    stop_slots = []
    for entry, (hour, control_state, control_stop), (_, candidate_state, _), divergence in zip(
        control_entries, control_states, candidate_states, divergences, strict=True
    ):
        anchor, inputs, metrics = _stop_slot(hour, control_state, control_stop, candidate_state, divergence, stop_source,
                                             configurations, entry["decision_time"] in diverged)
        stop_slots.append(
            {
                "anchor": anchor,
                "decision_time": entry["decision_time"],
                "inputs": inputs.as_record() if inputs is not None else None,
                "metrics": metrics,
                "observation_time": entry["observation_time"],
                "slot_id": entry["slot_id"],
            }
        )
    aggregates = {metric: _aggregate(metric, daily_slots, synthetic=synthetic) for metric in DAILY_METRICS}
    aggregates.update({metric: _aggregate(metric, stop_slots, synthetic=synthetic) for metric in STOP_METRICS})
    contracts = _v1.metric_evidence_contracts()
    return M.sealed(
        {
            "aggregates": dict(sorted(aggregates.items())),
            "candidate_chronology": candidate.as_record(),
            "control_chronology": control.as_record(),
            "daily_slots": daily_slots,
            "layer_contract_sha256": metric_layer_contract()[DIGEST_FIELD],
            "schema_version": EVIDENCE_VERSION,
            "stop_slots": stop_slots,
            "synthetic": synthetic,
            "universes": {metric: contracts["contracts"][metric]["universe"] for metric in METRICS},
            "v1_metric_contracts_sha256": contracts["definition_sha256"],
        }
    )


@D.pinned
def replay_metric_evidence(
    presented: Mapping[str, Any],
    *,
    control: X.TrackChronology,
    candidate: X.TrackChronology,
    stop_source: StopSource,
    synthetic: bool,
) -> dict[str, Any]:
    """Replay: recompute the metric evidence and compare every presented field as presented, its JSON
    type included (F4, S5A-3, S5A-R1-1)."""

    recomputed = build_metric_evidence(control=control, candidate=candidate, stop_source=stop_source, synthetic=synthetic)
    try:
        offered = X.strict_json(presented, "metric evidence")
    except X.ChronologyRefused as exc:
        raise MetricRefused(str(exc)) from exc
    found = X.first_difference(recomputed, offered)
    if found is not None:
        raise MetricRefused(f"the presented metric evidence differs from the recomputation at {found}")
    return recomputed


# ---------------------------------------------------------------------------
# The contract
# ---------------------------------------------------------------------------

_DAILY_PREDICATES = {
    _v1.REGIME_METRIC: {
        "universe": "data-valid, and each track's regime complete with a classification; otherwise NOT_COMPARABLE, "
        "naming each track not evaluable",
        "numerator": "the two tracks' categorical regime labels differ",
    },
    _v1.SETUP_METRIC: {
        "universe": "data-valid, and each track holds all four detectors evaluable under SETUP_DETECTOR_EVALUABLE_V1",
        "numerator": "the two tracks' ordered four-detector state vectors differ in any component",
    },
    _v1.TRADE_ACTION_METRIC: {
        "universe": "data-valid, and each track's ordered action envelope is complete, flat or in position",
        "numerator": "the ordered envelopes differ in action, acceptance state or lifecycle event, suppressed elements included (Q17)",
    },
    _v1.TRADE_ELIGIBILITY_METRIC: {
        "universe": "setup-evaluable, and each track's permission resolves to PERMITTED or NOT_PERMITTED; an unavailable "
        "reference is REFERENCE_UNAVAILABLE with its side named, never 'not permitted'",
        "numerator": "the two tracks disagree on whether a new entry is permitted",
    },
    _v1.RISK_SIZE_METRIC: {
        "universe": "eligibility-evaluable, trade-eligible in both tracks, each with a complete strictly positive position "
        "notional; one permitting while the other holds a position is NOT_COMPARABLE "
        "(ONE_TRACK_POSITION_ACTIVE_ONE_TRACK_FLAT), or while the other's risk capacity gave no positive size "
        "(ONE_TRACK_PRODUCED_NO_POSITIVE_RISK_SIZE); otherwise EVALUATED outside the universe",
        "numerator": "not a count: V1's nearest-rank p95 of |candidate - control| / control",
    },
}

_STOP_PREDICATES = {
    _v1.CROSS_MARKET_METRIC: {
        "universe": "stop-active, and the classifier labels the slot CROSS_MARKET_CONFIRMED_STOP_EVENT",
        "numerator": "the candidate reference hour's stop-relevant extreme reaches the control stop",
    },
    _v1.ISOLATED_VENUE_METRIC: {
        "universe": "stop-active, and the classifier labels the slot ISOLATED_VENUE_STOP_EVENT",
        "numerator": "the candidate reference hour's stop-relevant extreme does not reach the control stop",
    },
    _v1.GAP_THROUGH_METRIC: {
        "universe": "stop-active, and the classifier's gap-through state is GAP_THROUGH_STOP_EVENT; with no prior "
        "required-provider consensus close, NOT_COMPARABLE with NO_PRIOR_OBSERVABLE_REFERENCE_PRICE and "
        "PRIOR_REFERENCE_SESSION_MISSING",
        "numerator": "the candidate reference hour's open reaches the control stop (TRIGGERED)",
    },
}


@D.pinned
def metric_layer_contract() -> dict[str, Any]:
    return M.sealed(
        {
            "aggregation": {
                "rates": "btc_predictor.research.prospective_integration_corpus.aggregate_stage_b_metric",
                "risk_size": "btc_predictor.research.prospective_integration_corpus.risk_size_p95",
                "real_aggregate_rule": "refused before V1's lifecycle is SUFFICIENT_FOR_EVALUATION or EVALUATED",
            },
            "census": "every scheduled daily decision for the decision metrics; every scheduled hourly slot for the stop metrics",
            "daily_metrics": {metric: _DAILY_PREDICATES[metric] for metric in DAILY_METRICS},
            "daily_pair_rules": {
                "reference": "a track whose decision bar was absent at the decision is REFERENCE_UNAVAILABLE for every "
                "decision metric, with its side named, outside DATA_VALID_DECISION_TIMES",
                "shared_inputs": "a slot whose two decision records bind different shared-input digests or strategy "
                "configurations is NOT_COMPARABLE with EXOGENOUS_INPUT_DIVERGED, outside DATA_VALID_DECISION_TIMES (V1's "
                "SHARED_EXOGENOUS_INPUT_RULE); the hourly slot decided at that same instant, and every hourly slot of two "
                "tracks under different configurations, likewise, each placed by the control track's own stop in force; a "
                "missing decision bar records a known configuration divergence beside it",
                "data_valid": "V1's definition applied to the metric's consuming owner: its required inputs present on both "
                "tracks; a track whose owner result is incomplete fails DATA_VALID_DECISION_TIMES, named not evaluable",
            },
            "evidence_beside": {
                _v1.REGIME_METRIC: "each track's raw and smoothed regime scores, beside the compared categorical label and "
                "never compared (V1's regime contract)",
                _v1.TRADE_ACTION_METRIC: "V1's reproduction evidence, per track at each daily decision, beside the compared "
                "envelope and never compared: the lifecycle state before (the decision's own state), the envelope's lifecycle "
                "events, the lifecycle state after, and each state's tranches, active stop and NAV. Under Q42 a decided intent "
                "executes after its decision, so the state after is the chronology's state once every intent the decision "
                "issued has ended: its hand-off stale or expired, an execution expiry, a dropped ADD's follow-up, or the "
                "engine's event filling, applying, refusing, missing, staling or expiring it, matched by the intent's source "
                "id. Each intent's end is at the time its owner records: the engine's event at its occurred_at, a bar's "
                "close; a follow-up at its resolved_at; a hand-off or an execution expiry at the slot's decision time. A "
                "decision issuing none leaves its own state in force, and one not ended by the chronology's end is "
                "UNRESOLVED_AT_CHRONOLOGY_END",
            },
            "membership_rule": "each track's own evaluability only; the numerator compares the tracks only after membership",
            "reason_states": dict(sorted(_REASON_STATE.items())),
            "reason_vocabulary": list(REASON_VOCABULARY),
            "record": {
                "state": "exactly one of V1's observation states; EVALUATED exactly when no reason applies",
                "universe_path": "V1's universe chain from ALL_SCHEDULED_DECISION_TIMES, to the metric's universe or "
                "the first universe whose predicate the slot fails",
                "in_denominator": "in the metric's universe and EVALUATED",
            },
            "replay": "recompute from the recomputed chronologies and the stop source, then compare the presented record as "
            "presented, JSON values of their exact types only",
            "schema_version": METRIC_LAYER_VERSION,
            "setup_order": list(SETUP_ORDER),
            "stop_anchor": "the control track's stop in force at the bar's open (stop_in_force), with its installer; no "
            "open position or no stop is NOT_COMPARABLE (CONTROL_TRACK_HAS_NO_ACTIVE_STOP), no installer "
            "CONTROL_STOP_IDENTITY_UNAVAILABLE; the identity binds the installer, the stop price, the direction and the track",
            "stop_candidate_position_state": "the candidate track's lifecycle state at the bar's open, evidence only; a "
            "track still at the frozen flat genesis is in the lifecycle owner's starting state, WATCH; a diverged slot reads "
            "no candidate state",
            "stop_position_state_record": "each track's state at the bar's open is its sealed state record; one without a "
            "lifecycle is exactly the frozen flat genesis, and any lifecycle is the lifecycle owner's complete record with "
            "its own state and direction; anything else refuses",
            "stop_classifier": _v1.STOP_EVENT_CLASSIFIER_OWNER,
            "stop_metrics": {metric: _STOP_PREDICATES[metric] for metric in STOP_METRICS},
            "stop_reads": "V1's provider rows of the slot's hour and of the exact hour before, under the slot's own hourly "
            "decision's receipt, and each role's reference hour fixed at that decision; an event without both reference "
            "hours is REFERENCE_UNAVAILABLE",
            "unclassifiable_rule": "Q59: a NOT_CLASSIFIABLE slot below the provider quorum is NOT_COMPARABLE with "
            "PROVIDER_QUORUM_ABSENT; with the quorum met but a missing venue blocking the class, NOT_EVALUABLE with "
            "REQUIRED_INPUT_MISSING; the classifier's own codes stay in its record",
            "universe_chains": {metric: list(universe_chain(metric)) for metric in METRICS},
            "v1_decision_universe_sha256": _v1.decision_universe_contract()["definition_sha256"],
            "v1_metric_contracts_sha256": _v1.metric_evidence_contracts()["definition_sha256"],
            "v1_stop_event_taxonomy_sha256": _v1.stop_event_taxonomy()["definition_sha256"],
        }
    )
