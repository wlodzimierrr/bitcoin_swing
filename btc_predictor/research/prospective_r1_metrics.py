"""POSTP1-001V2R1 stage 5a: the metric layer, V1's eight Stage-B metrics on the recomputed tracks.

Design references: F4 (an executable metric replay, per metric family), D2 (owners rerun, never
read back), Q3 and DR2 (executable universe, comparability and denominator predicates, one per
metric, over a complete scheduled slot census; a comparison's outcome never controls
membership), DR3 (the stop metrics: the control track's stop in force, V1's classifier rerun on
the current and exact prior provider hours, the control anchor), Q17 (suppressed envelope
elements count), Q20, Q25 and Q41 (``SETUP_DETECTOR_EVALUABLE_V1``), Q57 and Q58.

- **The inputs.** The two tracks' recomputed chronologies (stage 3), over one epoch, and a stop
  source giving each hourly slot's reads: V1's provider rows of the slot's hour and of the
  exact hour before, and each role's reference hour (``StopInputs``). Every decision record
  comes from the chronology's own recomputation; nothing is read back from a presented record.
- **The census.** Every scheduled daily decision for the five decision metrics, and every
  scheduled hourly slot for the three stop metrics, from the chronologies' own slot census.
- **Each slot, per metric,** has exactly one disposition:
  - ``IN_DENOMINATOR``: V1's state ``EVALUATED``, with its numerator outcome;
  - ``EXCLUDED``: a slot the metric's universe holds but whose evidence is not comparable,
    with V1's observation state and its reason codes;
  - ``NOT_IN_UNIVERSE``: a slot the universe's own predicate leaves out (an hour with no event
    of the metric's class; a sizing slot where the two tracks do not both permit an entry).
- **Membership** reads each track's own evaluability only, never whether the two tracks agree.
- **Aggregation** is V1's own: ``aggregate_stage_b_metric`` for the seven rates and
  ``risk_size_p95`` for risk size. A real aggregate refuses before V1's lifecycle permits one.
- **Replay** recomputes the evidence from the chronologies and the stop source and compares
  the presented evidence field for field.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Mapping, Protocol, Sequence

from btc_predictor.research import prospective_integration_corpus as _v1
from btc_predictor.research import prospective_r1_chronology as X
from btc_predictor.research import prospective_r1_composition as M
from btc_predictor.research import prospective_r1_drift as D

METRIC_LAYER_VERSION = "PROSPECTIVE_METRIC_LAYER_V1"
EVIDENCE_VERSION = "PROSPECTIVE_METRIC_EVIDENCE_V1"
DIGEST_FIELD = M.DIGEST_FIELD
_HOUR = timedelta(hours=1)

IN_DENOMINATOR = "IN_DENOMINATOR"
EXCLUDED = "EXCLUDED"
NOT_IN_UNIVERSE = "NOT_IN_UNIVERSE"
DISPOSITIONS = (EXCLUDED, IN_DENOMINATOR, NOT_IN_UNIVERSE)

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

# the universe's own predicates, by which a NOT_IN_UNIVERSE slot is left out
OUTSIDE_NO_EVENT = "NO_EVENT_OF_THE_METRICS_CLASS"
OUTSIDE_NOT_GAP_THROUGH = "NOT_A_GAP_THROUGH"
OUTSIDE_NEITHER_PERMITS = "NEITHER_TRACK_PERMITS_A_NEW_ENTRY"
OUTSIDE_ONE_NOT_PERMITTED = "ONE_TRACK_DOES_NOT_PERMIT_A_NEW_ENTRY"


class MetricRefused(ValueError):
    """The metric layer refused its inputs or a presented record."""


def _reference_unavailable(role: str) -> str:
    return f"{_SIDE[role]}_REFERENCE_UNAVAILABLE"


def _track_not_evaluable(role: str) -> str:
    return f"{_SIDE[role]}_TRACK_NOT_EVALUABLE"


def _check_vocabulary() -> None:
    """Every name this layer uses is V1's, fixed at import."""

    if set(METRICS) != set(_v1.TARGET_METRICS) or len(METRICS) != len(_v1.TARGET_METRICS):
        raise MetricRefused("the metric layer covers exactly V1's eight target metrics")
    if set(SETUP_ORDER) != set(M.SETUPS) or len(SETUP_ORDER) != len(M.SETUPS):
        raise MetricRefused("the composition's setups are V1's four detectors")
    for role in ROLES:
        if _reference_unavailable(role) not in _v1.REFERENCE_UNAVAILABLE_REASONS:
            raise MetricRefused(f"{_reference_unavailable(role)} is not V1's vocabulary")
        if _track_not_evaluable(role) not in _v1.NOT_COMPARABLE_REASONS:
            raise MetricRefused(f"{_track_not_evaluable(role)} is not V1's vocabulary")
    if X.TRACK_BY_ROLE[CONTROL] != _v1.CONTROL_TRACK:
        raise MetricRefused("the control role's track is V1's control track")


_check_vocabulary()


def _outcome(
    disposition: str,
    *,
    state: str | None = None,
    reasons: Sequence[str] = (),
    hit: bool | None = None,
    outside: str | None = None,
    evidence: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    if disposition == IN_DENOMINATOR:
        if state != _v1.STATE_EVALUATED or reasons or not isinstance(hit, bool) or outside is not None:
            raise MetricRefused("a denominator slot is EVALUATED with a numerator outcome")
    elif disposition == EXCLUDED:
        if state not in _v1.OBSERVATION_STATES or state == _v1.STATE_EVALUATED or not reasons or hit is not None:
            raise MetricRefused("an excluded slot carries V1's state and its reasons")
    elif disposition == NOT_IN_UNIVERSE:
        if state is not None or reasons or hit is not None or not outside:
            raise MetricRefused("a slot outside the universe names the predicate that leaves it out")
    else:
        raise MetricRefused(f"unknown disposition {disposition!r}")
    return {
        "disposition": disposition,
        "evidence": json.loads(M.canonical_json(dict(evidence or {}))),
        "numerator_hit": hit,
        "outside_universe": outside,
        "reason_codes": sorted(set(reasons)),
        "state": state,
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
    return evaluable, {"classification": regime["classification"], "complete": regime["complete"]}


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


def _daily_slot(control_entry: Mapping[str, Any], candidate_entry: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """The five decision metrics at one scheduled daily decision; membership reads each
    track's own evaluability, the numerator only then compares the two tracks."""

    records = {CONTROL: _decision(control_entry), CANDIDATE: _decision(candidate_entry)}
    unavailable = [_reference_unavailable(role) for role in ROLES if records[role] is None]
    if unavailable:
        excluded = _outcome(EXCLUDED, state=_v1.STATE_REFERENCE_UNAVAILABLE, reasons=unavailable,
                            evidence={"decided": {role: records[role] is not None for role in ROLES}})
        return {metric: excluded for metric in DAILY_METRICS}
    out: dict[str, dict[str, Any]] = {}

    def compared(metric: str, view) -> tuple[bool, dict[str, Any]]:
        facts = {role: view(records[role]) for role in ROLES}
        evidence = {role: facts[role][1] for role in ROLES}
        failing = [_track_not_evaluable(role) for role in ROLES if not facts[role][0]]
        if failing:
            out[metric] = _outcome(EXCLUDED, state=_v1.STATE_NOT_COMPARABLE, reasons=failing, evidence=evidence)
            return False, evidence
        return True, evidence

    # REGIME_EVALUABLE: both tracks hold a complete regime classification
    ok, evidence = compared(_v1.REGIME_METRIC, _regime)
    if ok:
        hit = evidence[CONTROL]["classification"] != evidence[CANDIDATE]["classification"]
        out[_v1.REGIME_METRIC] = _outcome(IN_DENOMINATOR, state=_v1.STATE_EVALUATED, hit=hit, evidence=evidence)
    # SETUP_EVALUABLE: both tracks hold all four detectors evaluable (SETUP_DETECTOR_EVALUABLE_V1)
    setup_ok, evidence = compared(_v1.SETUP_METRIC, _setups)
    if setup_ok:
        hit = evidence[CONTROL]["vector"] != evidence[CANDIDATE]["vector"]
        out[_v1.SETUP_METRIC] = _outcome(IN_DENOMINATOR, state=_v1.STATE_EVALUATED, hit=hit, evidence=evidence)
    # ACTION_EVALUABLE: both tracks produce a complete ordered envelope, flat or in position
    ok, evidence = compared(_v1.TRADE_ACTION_METRIC, _envelope)
    if ok:
        hit = evidence[CONTROL]["projection"] != evidence[CANDIDATE]["projection"]
        out[_v1.TRADE_ACTION_METRIC] = _outcome(IN_DENOMINATOR, state=_v1.STATE_EVALUATED, hit=hit, evidence=evidence)
    # ELIGIBILITY_EVALUABLE: setup-evaluable slots where each track's permission is resolved
    permissions = {role: _permission(records[role]) for role in ROLES}
    if not setup_ok:
        setup = out[_v1.SETUP_METRIC]
        eligibility = _outcome(EXCLUDED, state=setup["state"], reasons=setup["reason_codes"], evidence={"permission": permissions})
    else:
        missing = sorted({_reference_unavailable(role) for p in permissions.values()
                          if "reference_availability" in p["unresolved"] for role in p["missing_references"]})
        unresolved = [_track_not_evaluable(role) for role in ROLES if permissions[role]["state"] == M.NOT_COMPARABLE]
        if missing:
            eligibility = _outcome(EXCLUDED, state=_v1.STATE_REFERENCE_UNAVAILABLE, reasons=missing + unresolved,
                                   evidence={"permission": permissions})
        elif unresolved:
            eligibility = _outcome(EXCLUDED, state=_v1.STATE_NOT_COMPARABLE, reasons=unresolved, evidence={"permission": permissions})
        else:
            hit = (permissions[CONTROL]["state"] == M.PERMITTED) != (permissions[CANDIDATE]["state"] == M.PERMITTED)
            eligibility = _outcome(IN_DENOMINATOR, state=_v1.STATE_EVALUATED, hit=hit, evidence={"permission": permissions})
    out[_v1.TRADE_ELIGIBILITY_METRIC] = eligibility
    # SIZING_EVALUABLE: trade-eligible in both tracks, each with a complete positive size
    if eligibility["disposition"] == EXCLUDED:
        out[_v1.RISK_SIZE_METRIC] = eligibility
    else:
        permitted = {role: permissions[role]["state"] == M.PERMITTED for role in ROLES}
        if all(permitted.values()):
            notionals = {role: _notional(records[role]) for role in ROLES}
            out[_v1.RISK_SIZE_METRIC] = _outcome(
                IN_DENOMINATOR, state=_v1.STATE_EVALUATED, hit=notionals[CONTROL] != notionals[CANDIDATE],
                evidence={"position_notional": {role: str(notionals[role]) for role in ROLES}},
            )
        elif any(permitted.values()):
            other = next(role for role in ROLES if not permitted[role])
            evidence = {"permission": permissions}
            if permissions[other]["open_position"]:
                out[_v1.RISK_SIZE_METRIC] = _outcome(EXCLUDED, state=_v1.STATE_NOT_COMPARABLE,
                                                     reasons=["ONE_TRACK_POSITION_ACTIVE_ONE_TRACK_FLAT"], evidence=evidence)
            elif permissions[other]["no_positive_size"]:
                out[_v1.RISK_SIZE_METRIC] = _outcome(EXCLUDED, state=_v1.STATE_NOT_COMPARABLE,
                                                     reasons=["ONE_TRACK_PRODUCED_NO_POSITIVE_RISK_SIZE"], evidence=evidence)
            else:
                out[_v1.RISK_SIZE_METRIC] = _outcome(NOT_IN_UNIVERSE, outside=OUTSIDE_ONE_NOT_PERMITTED, evidence=evidence)
        else:
            out[_v1.RISK_SIZE_METRIC] = _outcome(NOT_IN_UNIVERSE, outside=OUTSIDE_NEITHER_PERMITS,
                                                 evidence={"permission": permissions})
    if sorted(out) != sorted(DAILY_METRICS):
        raise MetricRefused("every decision metric has one disposition at every daily slot")
    return out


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


def _stop_slot(
    hour: datetime,
    control_state: Mapping[str, Any],
    control_stop: Mapping[str, Any],
    candidate_state: Mapping[str, Any],
    divergence: datetime | None,
    source: StopSource,
) -> tuple[dict[str, Any] | None, X.StopInputs | None, dict[str, dict[str, Any]]]:
    """The three stop metrics at one hourly slot, anchored to the control track's stop in force."""

    open_quantity = Decimal(str(control_stop["open_quantity"]))
    if open_quantity <= 0 or control_stop["stop_price"] is None:
        excluded = _outcome(EXCLUDED, state=_v1.STATE_NOT_COMPARABLE, reasons=["CONTROL_TRACK_HAS_NO_ACTIVE_STOP"],
                            evidence={"control_state_sha256": control_stop["state_sha256"]})
        return None, None, {metric: excluded for metric in STOP_METRICS}
    if control_stop["installer"] is None:
        excluded = _outcome(EXCLUDED, state=_v1.STATE_NOT_COMPARABLE, reasons=["CONTROL_STOP_IDENTITY_UNAVAILABLE"],
                            evidence={"control_state_sha256": control_stop["state_sha256"]})
        return None, None, {metric: excluded for metric in STOP_METRICS}
    lifecycle = control_state["lifecycle"]
    other = candidate_state["lifecycle"]
    if not isinstance(lifecycle, Mapping) or not isinstance(other, Mapping):
        raise MetricRefused("an open control slot's two tracks carry their lifecycles")
    direction = lifecycle["direction"]
    stop = Decimal(str(control_stop["stop_price"]))
    anchor = {
        "control_state_sha256": control_stop["state_sha256"],
        "direction": direction,
        "installer": control_stop["installer"],
        "stop_price": str(stop),
        "track": control_stop["track"],
    }
    anchor["active_stop_identity"] = M.digest(anchor)
    inputs = source.stop_inputs(hour)
    if type(inputs) is not X.StopInputs or inputs.observation_time != hour:
        raise MetricRefused("a stop source returns the slot's own StopInputs")
    slot = _v1.StopEvaluationSlot(
        observation_time=hour,
        track=_v1.CONTROL_TRACK,
        direction=direction,
        active_stop=stop,
        active_stop_identity=anchor["active_stop_identity"],
        control_position_state=lifecycle["state"],
        candidate_position_state=other["state"],
        providers=inputs.providers,
        prior_providers=inputs.prior_providers,
        first_divergence_decision_time=divergence,
    )
    classification = _v1.classify_stop_event(slot)
    references = inputs.references
    usable = [role for role in ROLES if references[role] is not None]
    unavailable = [_reference_unavailable(role) for role in ROLES if references[role] is None]
    field = _v1.STOP_RELEVANT_FIELD[direction]
    base = {"active_stop_identity": anchor["active_stop_identity"], "inputs_sha256": inputs.as_record()[DIGEST_FIELD]}

    def event(metric: str, member: bool, outside: str, compare_field: str, suppressed: bool) -> dict[str, Any]:
        if classification["classification"] == _v1.EVENT_NOT_CLASSIFIABLE:
            # the classifier's own reasons: a missing venue could change the event's class
            return _outcome(EXCLUDED, state=_v1.STATE_NOT_COMPARABLE, reasons=classification["reason_codes"], evidence=base)
        if not member:
            return _outcome(NOT_IN_UNIVERSE, outside=outside, evidence=base)
        if unavailable:
            return _outcome(EXCLUDED, state=_v1.STATE_REFERENCE_UNAVAILABLE, reasons=unavailable, evidence=base)
        outcomes = {role: _reference_reaches(references[role], compare_field, stop, direction) for role in usable}
        hit = (not outcomes[CANDIDATE]) if suppressed else outcomes[CANDIDATE]
        return _outcome(IN_DENOMINATOR, state=_v1.STATE_EVALUATED, hit=hit,
                        evidence={**base, "reference_reaches_stop": outcomes, "compared_field": compare_field})

    out = {
        # the candidate reference also reaches the stop-relevant extreme: the shared move is preserved
        _v1.CROSS_MARKET_METRIC: event(_v1.CROSS_MARKET_METRIC, classification["classification"] == _v1.EVENT_CROSS_MARKET,
                                       OUTSIDE_NO_EVENT, field, suppressed=False),
        # the candidate reference does not reach it: the single-venue wick is suppressed
        _v1.ISOLATED_VENUE_METRIC: event(_v1.ISOLATED_VENUE_METRIC, classification["classification"] == _v1.EVENT_ISOLATED_VENUE,
                                         OUTSIDE_NO_EVENT, field, suppressed=True),
    }
    gap = classification["gap_through_state"]
    if gap == _v1.GAP_THROUGH_NOT_EVALUABLE:
        out[_v1.GAP_THROUGH_METRIC] = _outcome(EXCLUDED, state=_v1.STATE_NOT_COMPARABLE,
                                               reasons=classification["reason_codes"], evidence=base)
    elif gap == _v1.GAP_THROUGH_NOT_PRESENT:
        out[_v1.GAP_THROUGH_METRIC] = _outcome(NOT_IN_UNIVERSE, outside=OUTSIDE_NOT_GAP_THROUGH, evidence=base)
    elif unavailable:
        out[_v1.GAP_THROUGH_METRIC] = _outcome(EXCLUDED, state=_v1.STATE_REFERENCE_UNAVAILABLE, reasons=unavailable, evidence=base)
    else:
        # the candidate reference is TRIGGERED at the control stop on the current open
        outcomes = {role: _reference_reaches(references[role], "open", stop, direction) for role in usable}
        out[_v1.GAP_THROUGH_METRIC] = _outcome(IN_DENOMINATOR, state=_v1.STATE_EVALUATED, hit=outcomes[CANDIDATE],
                                               evidence={**base, "reference_reaches_stop": outcomes, "compared_field": "open"})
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
    counts = {name: sum(1 for item in outcomes if item["disposition"] == name) for name in DISPOSITIONS}
    excluded: dict[str, int] = {}
    outside: dict[str, int] = {}
    for item in outcomes:
        if item["disposition"] == EXCLUDED:
            for reason in item["reason_codes"]:
                key = f"{item['state']}:{reason}"
                excluded[key] = excluded.get(key, 0) + 1
        elif item["disposition"] == NOT_IN_UNIVERSE:
            outside[item["outside_universe"]] = outside.get(item["outside_universe"], 0) + 1
    members = [item for item in outcomes if item["disposition"] == IN_DENOMINATOR]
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
        "counts": counts,
        "denominator": len(members),
        "excluded_by_state_and_reason": dict(sorted(excluded.items())),
        "numerator": numerator,
        "outside_universe_by_predicate": dict(sorted(outside.items())),
        "slot_count": len(outcomes),
        "statistic": statistic,
    }


@D.pinned
def build_metric_evidence(
    *,
    control: X.TrackChronology,
    candidate: X.TrackChronology,
    stop_source: StopSource,
    synthetic: bool,
) -> dict[str, Any]:
    """V1's eight metrics over one epoch: every scheduled slot's disposition and the aggregates."""

    _check_pair(control, candidate)
    _require_synthetic_or_authorized(synthetic)
    control_entries, candidate_entries = control.entries, candidate.entries
    if [e["slot_id"] for e in control_entries] != [e["slot_id"] for e in candidate_entries]:
        raise MetricRefused("the two tracks share one slot census")
    daily_slots = []
    for control_entry, candidate_entry in zip(control_entries, candidate_entries, strict=True):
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
                "metrics": _daily_slot(control_entry, candidate_entry),
            }
        )
    control_states = X.states_at_slot_opens(control)
    candidate_states = X.states_at_slot_opens(candidate)
    divergences = _first_divergences(control_states, candidate_states)
    stop_slots = []
    for entry, (hour, control_state, control_stop), (_, candidate_state, _), divergence in zip(
        control_entries, control_states, candidate_states, divergences, strict=True
    ):
        anchor, inputs, metrics = _stop_slot(hour, control_state, control_stop, candidate_state, divergence, stop_source)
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


def _first_difference(mine: Any, theirs: Any, path: str = "") -> str:
    if type(mine) is not type(theirs):
        return path or "/"
    if isinstance(mine, dict):
        for key in sorted(set(mine) | set(theirs)):
            if key not in mine or key not in theirs:
                return f"{path}/{key}"
            if mine[key] != theirs[key]:
                return _first_difference(mine[key], theirs[key], f"{path}/{key}")
    if isinstance(mine, list):
        if len(mine) != len(theirs):
            return f"{path}[len]"
        for index, (a, b) in enumerate(zip(mine, theirs)):
            if a != b:
                return _first_difference(a, b, f"{path}[{index}]")
    return path or "/"


@D.pinned
def replay_metric_evidence(
    presented: Mapping[str, Any],
    *,
    control: X.TrackChronology,
    candidate: X.TrackChronology,
    stop_source: StopSource,
    synthetic: bool,
) -> dict[str, Any]:
    """Replay: recompute the metric evidence and compare every presented field (F4)."""

    recomputed = build_metric_evidence(control=control, candidate=candidate, stop_source=stop_source, synthetic=synthetic)
    try:
        offered = json.loads(M.canonical_json(dict(presented)))
    except (TypeError, ValueError) as exc:
        raise MetricRefused("the presented metric evidence is not a canonical JSON record") from exc
    if offered != recomputed:
        raise MetricRefused(f"the presented metric evidence differs from the recomputation at {_first_difference(recomputed, offered)}")
    return recomputed


# ---------------------------------------------------------------------------
# The contract
# ---------------------------------------------------------------------------

_DAILY_PREDICATES = {
    _v1.REGIME_METRIC: {
        "comparability": "each track's regime is complete with a classification; otherwise NOT_COMPARABLE, naming each track not evaluable",
        "numerator": "the two tracks' categorical regime labels differ",
    },
    _v1.SETUP_METRIC: {
        "comparability": "each track holds all four detectors evaluable under SETUP_DETECTOR_EVALUABLE_V1",
        "numerator": "the two tracks' ordered four-detector state vectors differ in any component",
    },
    _v1.TRADE_ACTION_METRIC: {
        "comparability": "each track's ordered action envelope is complete, flat or in position",
        "numerator": "the ordered envelopes differ in action, acceptance state or lifecycle event, suppressed elements included (Q17)",
    },
    _v1.TRADE_ELIGIBILITY_METRIC: {
        "comparability": "the slot is setup-evaluable and each track's permission resolves to PERMITTED or NOT_PERMITTED; "
        "an unavailable reference is REFERENCE_UNAVAILABLE with its side named, never 'not permitted'",
        "numerator": "the two tracks disagree on whether a new entry is permitted",
    },
    _v1.RISK_SIZE_METRIC: {
        "comparability": "the slot is eligibility-evaluable",
        "universe": "both tracks permit a new entry, each with a complete strictly positive position notional; one "
        "permitting while the other holds a position is NOT_COMPARABLE (ONE_TRACK_POSITION_ACTIVE_ONE_TRACK_FLAT), or "
        "while the other's risk capacity gave no positive size (ONE_TRACK_PRODUCED_NO_POSITIVE_RISK_SIZE); otherwise "
        "outside the universe",
        "numerator": "not a count: V1's nearest-rank p95 of |candidate - control| / control",
    },
}

_STOP_PREDICATES = {
    _v1.CROSS_MARKET_METRIC: {
        "universe": "the classifier labels the slot CROSS_MARKET_CONFIRMED_STOP_EVENT",
        "numerator": "the candidate reference hour's stop-relevant extreme reaches the control stop",
    },
    _v1.ISOLATED_VENUE_METRIC: {
        "universe": "the classifier labels the slot ISOLATED_VENUE_STOP_EVENT",
        "numerator": "the candidate reference hour's stop-relevant extreme does not reach the control stop",
    },
    _v1.GAP_THROUGH_METRIC: {
        "universe": "the classifier's gap-through state is GAP_THROUGH_STOP_EVENT",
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
            "daily_reference_rule": "a track whose decision bar was absent at the decision is REFERENCE_UNAVAILABLE "
            "for every decision metric, with its side named",
            "dispositions": {
                EXCLUDED: "in the universe the metric's evidence defines, but not comparable: V1's state and reasons",
                IN_DENOMINATOR: "EVALUATED, with the numerator outcome",
                NOT_IN_UNIVERSE: "left out by the universe's own predicate, which is named",
            },
            "membership_rule": "each track's own evaluability only; the numerator compares the tracks only after membership",
            "replay": "recompute from the recomputed chronologies and the stop source, then compare every field",
            "schema_version": METRIC_LAYER_VERSION,
            "setup_order": list(SETUP_ORDER),
            "stop_anchor": "the control track's stop in force at the bar's open (stop_in_force), with its installer; "
            "no open position or no stop is NOT_COMPARABLE (CONTROL_TRACK_HAS_NO_ACTIVE_STOP), no installer "
            "CONTROL_STOP_IDENTITY_UNAVAILABLE",
            "stop_classifier": _v1.STOP_EVENT_CLASSIFIER_OWNER,
            "stop_metrics": {metric: _STOP_PREDICATES[metric] for metric in STOP_METRICS},
            "stop_reads": "V1's provider rows of the slot's hour and of the exact hour before, under the slot's own hourly "
            "decision's receipt, and each role's reference hour fixed at that decision; a NOT_CLASSIFIABLE slot is "
            "NOT_COMPARABLE with the classifier's reasons, and an event without both reference hours REFERENCE_UNAVAILABLE",
            "v1_decision_universe_sha256": _v1.decision_universe_contract()["definition_sha256"],
            "v1_metric_contracts_sha256": _v1.metric_evidence_contracts()["definition_sha256"],
            "v1_stop_event_taxonomy_sha256": _v1.stop_event_taxonomy()["definition_sha256"],
        }
    )
