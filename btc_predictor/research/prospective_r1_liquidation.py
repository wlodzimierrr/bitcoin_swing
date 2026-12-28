"""POSTP1-001V2R1 stage 2: the liquidation path, in V1's order.

Design references: R8-1 and Q29, R8-2 and Q28, R9-1, R9-2 and R10-1.

1. **Capture.** Each captured revision of one hourly surface is a sealed native
   record, ``PROSPECTIVE_LIQUIDATION_HOUR_REVISION_V1``. It names the revision,
   as V1's capture row does, and binds the hourly surface
   (``VERIFIED_LIQUIDATION_HOUR_V1``) by digest. Attempts are admitted through
   the stage-1 capture contract.
2. **Verification.** Every revision replays through
   ``replay_verified_liquidation_hour``, and its surface must be classified at
   its hourly decision's receipt cutoff (R8-2).
3. **Selection, per interval.** Among the revisions available at the cutoff,
   one revision identity with different content is ``REVISION_CONFLICT``;
   otherwise the latest ``available_at`` wins, and a tie between distinct
   revisions at the winning availability is ``REVISION_TIE`` (Q29). No
   candidate is ``NONE``, as for an hour before the epoch, which is outside
   the scope whenever it is committed (Q32).
4. **The daily-cutoff surface (R9-1).** For each hour of a day consumed by its
   daily decision, the selected revision's completeness evidence is replayed and
   classified at the daily decision's cutoff. A derivation record binds that
   surface to the daily receipt, the source revision and the evidence. R1's
   resolver serves it only by re-deriving it, checks the binding against the
   authorized chain and the day's own selection itself, and never passes a
   stored hourly surface through (S2-2, S2R1-2). It does all of this when it is
   built, and copies in the evidence V1's reducer will replay, so it is a
   closed, verified snapshot (S2R2-2, S2R3-1).
5. **The reducer (R9-2, R10-1)** receives one surface per selected interval,
   every conflicting surface sorted by digest, and nothing for a tie or none.
   A conflict must make the day ``INVALID`` with
   ``DUPLICATE_INTERVAL_IDENTITY``; R1 refuses if the reducer disagrees.
6. **The percentile** follows V1's adapter contract over the day values fixed at
   their own origins (R8-2): a later decision never re-derives them. Their
   store comes only from verification (S2-1), is read only at a decision the
   chain admits (S2-4), and must hold every day since the genesis (Q33).
"""

from __future__ import annotations

import copy
import json
from collections.abc import Callable
from dataclasses import InitVar, dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from typing import Any, Mapping, Sequence

from btc_predictor.features import volatility as _volatility
from btc_predictor.research import prospective_integration_corpus as _v1
from btc_predictor.research import prospective_r1_capture as C
from btc_predictor.research import prospective_r1_drift as D
from btc_predictor.research import prospective_source_integrity as _source_integrity

LIQUIDATION_REVISION_VERSION = C.LIQUIDATION_REVISION_SCHEMA_VERSION  # registered in the capture contract
HOURLY_OUTPUT_VERSION = "PROSPECTIVE_LIQUIDATION_HOURLY_OUTPUT_V1"
DAILY_CUTOFF_DERIVATION_VERSION = "PROSPECTIVE_LIQUIDATION_DAILY_CUTOFF_SURFACE_DERIVATION_V1"
LIQUIDATION_DAY_VERSION = "PROSPECTIVE_LIQUIDATION_DAY_V1"
LIQUIDATION_PERCENTILE_VERSION = "PROSPECTIVE_LIQUIDATION_PERCENTILE_V1"
LIQUIDATION_CONTRACT_VERSION = "PROSPECTIVE_R1_LIQUIDATION_PATH_V1"

SELECTION_SELECTED = "SELECTED"
SELECTION_REVISION_CONFLICT = "REVISION_CONFLICT"
SELECTION_REVISION_TIE = "REVISION_TIE"
SELECTION_NONE = "NONE"
SELECTION_OUTCOMES = (SELECTION_NONE, SELECTION_REVISION_CONFLICT, SELECTION_REVISION_TIE, SELECTION_SELECTED)

CAUSE_REVISION_CONFLICT = "LIQUIDATION_REVISION_CONFLICT"
CAUSE_REVISION_TIE = "LIQUIDATION_REVISION_TIE"

REASON_FEED_UNAVAILABLE = "LIQUIDATION_FEED_UNAVAILABLE"
REASON_INSUFFICIENT_HISTORY = "LIQUIDATION_PERCENTILE_INSUFFICIENT_HISTORY"

DAY_COMPLETE = "COMPLETE"
DAY_INVALID = "INVALID"
_DUPLICATE_REASON = "DUPLICATE_INTERVAL_IDENTITY"
_HOUR = timedelta(hours=1)
_IDENTITY = {
    "instrument": _v1.LIQUIDATION_INSTRUMENT,
    "provider": _v1.LIQUIDATION_PROVIDER_ID,
    "timeframe": _v1.LIQUIDATION_TIMEFRAME,
}


# ---------------------------------------------------------------------------
# The revision record (capture) and its verification (R8-1, R8-2)
# ---------------------------------------------------------------------------


@D.pinned
def hourly_cutoff(observation_time: datetime) -> datetime:
    """The hourly decision's receipt cutoff for one hour: V1's STOP_HOURLY decision."""

    return _v1.decision_time_for(C._utc(observation_time, "observation time"), _v1.STOP_HOURLY_CADENCE)


@D.pinned
def build_liquidation_revision(surface: Mapping[str, Any], *, revision: str) -> dict[str, Any]:
    """One captured revision of one hourly surface, named as V1's capture row names it."""

    if not isinstance(revision, str) or not revision:
        raise C.CaptureRefused("a liquidation revision is named by a non-empty string")
    return C._sealed(
        {
            "available_at": surface["available_at"],
            "decision_time": surface["decision_time"],
            "instrument": surface["instrument"],
            "observation_time": surface["observation_time"],
            "provider": surface["provider"],
            "revision": revision,
            "schema_version": LIQUIDATION_REVISION_VERSION,
            "surface_sha256": surface[C.DIGEST_FIELD],
            "timeframe": surface["timeframe"],
        }
    )


@D.pinned
def replay_liquidation_revision(record_sha256: str, resolver: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    """The revision and its hourly surface, replayed from the cited completeness evidence.

    The surface must be classified at its hourly decision's receipt cutoff (R8-2),
    and the revision must restate exactly that surface.
    """

    persisted = resolver.resolve(record_sha256, schema_version=LIQUIDATION_REVISION_VERSION)
    surface = _source_integrity.replay_verified_liquidation_hour(persisted["surface_sha256"], resolver)
    if surface["decision_time"] != hourly_cutoff(surface["observation_time"]):
        raise C.CaptureRefused(
            "an hourly liquidation surface is classified at a cutoff other than its hourly "
            "decision's receipt"
        )
    derived = build_liquidation_revision(surface, revision=persisted["revision"])
    if derived != persisted:
        raise C.CaptureRefused("a liquidation revision does not restate its hourly surface")
    return derived, surface


# ---------------------------------------------------------------------------
# The liquidation family adapter: per-interval selection (R8-1, R9-2, Q29)
# ---------------------------------------------------------------------------


@D.pinned
def liquidation_scope_times(
    decision_time: datetime,
    *,
    epoch_genesis: datetime,
    declared_times_list: Sequence[datetime],
    first_hour: datetime,
    hour_count: int,
) -> tuple[datetime, ...]:
    """A run of exact hours, less any hour before the epoch (Q32): a day straddling
    the genesis is incomplete, as warmup."""

    return tuple(
        hour
        for hour in _requested_hours(decision_time, first_hour=first_hour, hour_count=hour_count)
        if C.hour_in_epoch(hour, epoch_genesis)
    )


def _requested_hours(decision_time: datetime, *, first_hour: datetime, hour_count: int) -> tuple[datetime, ...]:
    first = C._utc(first_hour, "first hour")
    if first != C._floor_hour(first):
        raise C.CaptureRefused("a liquidation scope starts on an exact UTC hour")
    if not isinstance(hour_count, int) or isinstance(hour_count, bool) or hour_count < 1:
        raise C.CaptureRefused("a liquidation scope covers at least one hour")
    hours = tuple(first + offset * _HOUR for offset in range(hour_count))
    if hourly_cutoff(hours[-1]) > C._utc(decision_time, "decision time"):
        raise C.CaptureRefused("a liquidation scope covers only hours whose decision has passed")
    return hours


def _verify_liquidation(native_sha256: str, resolver: Any) -> C.VerifiedObservation:
    """Usable when the revision's feed state, at its own availability, is observed."""

    revision, surface = replay_liquidation_revision(native_sha256, resolver)
    completeness = _source_integrity.replay_stream_interval_completeness(
        surface["completeness_evidence_sha256"], resolver
    )
    at_availability = _source_integrity.classify_liquidation_interval(
        completeness, decision_time=surface["available_at"]
    )
    usable = at_availability["feed_status"] in _v1.LIQUIDATION_OBSERVED_FEED_STATUSES
    return C.VerifiedObservation(
        native=revision,
        identity={field: revision[field] for field in C.IDENTITY_FIELDS[C.FAMILY_LIQUIDATIONS]},
        observation_time=revision["observation_time"],
        available_at=revision["available_at"],
        usable=usable,
        unusable_reason=None if usable else f"{at_availability['feed_status']}:{at_availability['reason']}",
    )


def _select_interval(candidates: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """One interval's selection outcome over its available, verified revisions."""

    distinct = {record[C.DIGEST_FIELD]: record for record in candidates}  # one record named twice is one revision
    by_revision: dict[str, list[str]] = {}
    for sha, record in distinct.items():
        by_revision.setdefault(record["revision"], []).append(sha)
    conflicting = sorted(sha for shas in by_revision.values() if len(shas) > 1 for sha in shas)
    if conflicting:
        return {"conflicting": conflicting, "outcome": SELECTION_REVISION_CONFLICT, "selected": None, "tied": []}
    if not distinct:
        return {"conflicting": [], "outcome": SELECTION_NONE, "selected": None, "tied": []}
    latest = max(record["available_at"] for record in distinct.values())
    winners = sorted(sha for sha, record in distinct.items() if record["available_at"] == latest)
    if len(winners) > 1:
        return {"conflicting": [], "outcome": SELECTION_REVISION_TIE, "selected": None, "tied": winners}
    return {"conflicting": [], "outcome": SELECTION_SELECTED, "selected": winners[0], "tied": []}


def _run_liquidation_scope(
    natives: Sequence[Mapping[str, Any]],
    *,
    decision_time: datetime,
    resolver: Any,
    first_hour: datetime,
    hour_count: int,
) -> C.ScopeResult:
    # the census passes only the scope's records, so an hour before the epoch has
    # no candidate here and its outcome is NONE
    hours = _requested_hours(decision_time, first_hour=first_hour, hour_count=hour_count)
    by_hour: dict[datetime, list[dict[str, Any]]] = {hour: [] for hour in hours}
    for native in natives:
        revision, _ = replay_liquidation_revision(native[C.DIGEST_FIELD], resolver)
        if revision["observation_time"] not in by_hour:
            raise C.CaptureRefused("a liquidation revision outside the scope reached its selector")
        if revision["available_at"] <= decision_time:  # point in time first, as V1's selectors do
            by_hour[revision["observation_time"]].append(revision)
    identity = C.identity_sha256(C.FAMILY_LIQUIDATIONS, _IDENTITY)
    selected: list[tuple[str, datetime, datetime]] = []
    outputs: list[dict[str, Any]] = []
    for hour in hours:
        choice = _select_interval(by_hour[hour])
        reason = {
            SELECTION_REVISION_CONFLICT: CAUSE_REVISION_CONFLICT,
            SELECTION_REVISION_TIE: CAUSE_REVISION_TIE,
        }.get(choice["outcome"])
        outputs.append(
            {
                "conflicting_revision_sha256s": choice["conflicting"],
                "interval_start": C._iso(hour),
                "outcome": choice["outcome"],
                "reason": reason,
                "selected_revision_sha256": choice["selected"],
                "tied_revision_sha256s": choice["tied"],
            }
        )
        if choice["outcome"] == SELECTION_SELECTED:
            winner = next(record for record in by_hour[hour] if record[C.DIGEST_FIELD] == choice["selected"])
            selected.append((identity, hour, winner["available_at"]))
    return C.ScopeResult(C.SCOPE_SELECTED, None, tuple(selected), tuple(outputs))


def _liquidation_selector_eligible(native: Mapping[str, Any], decision: datetime) -> bool:
    return native.get("available_at") <= decision


LIQUIDATION_ADAPTER = C.FamilyAdapter(
    C.FAMILY_LIQUIDATIONS,
    liquidation_scope_times,
    _verify_liquidation,
    _run_liquidation_scope,
    (),  # a missing hour is an explicit NONE outcome, never a refusal
    _liquidation_selector_eligible,
    C._floor_hour,
)
COMPANION_ADAPTERS = {C.FAMILY_LIQUIDATIONS: LIQUIDATION_ADAPTER}  # the census takes no other (S4R2-2)


@D.pinned
def liquidation_census(
    *,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    cutoff: datetime,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
    first_hour: datetime,
    hour_count: int,
) -> C.CensusResult:
    return C.run_census(
        family=C.FAMILY_LIQUIDATIONS,
        plan=plan,
        chain=chain,
        cutoff=cutoff,
        attempts=attempts,
        resolver=resolver,
        scope_arguments={"first_hour": first_hour, "hour_count": hour_count},
        adapter=LIQUIDATION_ADAPTER,
    )


# ---------------------------------------------------------------------------
# The hourly decision's own output (R8-2)
# ---------------------------------------------------------------------------


@D.pinned
def hourly_liquidation_output(
    *,
    observation_time: datetime,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
) -> dict[str, Any]:
    """The hour's surface as its own hourly decision sees it, fixed at that cutoff."""

    hour = C._utc(observation_time, "observation time")
    cutoff = hourly_cutoff(hour)
    census = liquidation_census(
        plan=plan, chain=chain, cutoff=cutoff, attempts=attempts, resolver=resolver, first_hour=hour, hour_count=1
    )
    receipt = chain.receipt_at(cutoff)
    selection = census.scope.outputs[0] if not census.scope.refused else None
    surface = None
    if selection is not None and selection["outcome"] == SELECTION_SELECTED:
        _, surface = replay_liquidation_revision(selection["selected_revision_sha256"], resolver)
    return C._sealed(
        {
            "census_sha256": census.as_record()[C.DIGEST_FIELD],
            "cutoff": C._iso(cutoff),
            "feed_status": None if surface is None else surface["feed_status"],
            "interval_start": C._iso(hour),
            "receipt_sequence": receipt["sequence"],
            "receipt_sha256": receipt[C.DIGEST_FIELD],
            "schema_version": HOURLY_OUTPUT_VERSION,
            "scope_outcome": census.scope.outcome,
            "scope_reason": census.scope.reason,
            "selection": selection,
            "surface_sha256": None if surface is None else surface[C.DIGEST_FIELD],
        }
    )


# ---------------------------------------------------------------------------
# The daily-cutoff surface and R1's resolver (R9-1)
# ---------------------------------------------------------------------------


def _daily_cutoff_surface(
    revision_sha256: str, resolver: Any, *, cutoff: datetime, receipt: Mapping[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    _, hourly = replay_liquidation_revision(revision_sha256, resolver)
    completeness = _source_integrity.replay_stream_interval_completeness(
        hourly["completeness_evidence_sha256"], resolver
    )
    surface = _source_integrity.classify_liquidation_interval(completeness, decision_time=cutoff)
    derivation = C._sealed(
        {
            "completeness_evidence_sha256": hourly["completeness_evidence_sha256"],
            "daily_cutoff": C._iso(cutoff),
            "receipt_sequence": receipt["sequence"],
            "receipt_sha256": receipt[C.DIGEST_FIELD],
            "schema_version": DAILY_CUTOFF_DERIVATION_VERSION,
            "source_revision_sha256": revision_sha256,
            "surface_sha256": surface[C.DIGEST_FIELD],
        }
    )
    return derivation, surface


def _interval_sources(interval: Mapping[str, Any]) -> list[str]:
    """The revisions one interval's selection hands to the reducer: the selected one,
    or every conflicting one (R9-2), and none for a tie or no candidate."""

    if interval["outcome"] == SELECTION_SELECTED:
        return [interval["selected_revision_sha256"]]
    if interval["outcome"] == SELECTION_REVISION_CONFLICT:
        return list(interval["conflicting_revision_sha256s"])
    return []


def _day_sources(
    cutoff: datetime,
    *,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
) -> dict[str, frozenset[str]]:
    """Per interval, the revisions the day's own selection at its daily cutoff hands to
    the reducer: admitted by the chain through that cutoff, and selected (S2R1-2)."""

    census = liquidation_census(
        plan=plan,
        chain=chain,
        cutoff=cutoff,
        attempts=attempts,
        resolver=resolver,
        first_hour=cutoff - _v1.DECISION_DELAY - timedelta(days=1),
        hour_count=24,
    )
    if census.scope.refused:
        return {}
    return {interval["interval_start"]: frozenset(_interval_sources(interval)) for interval in census.scope.outputs}


def _sources_reader(
    *,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
) -> Callable[[datetime], Mapping[str, frozenset[str]]]:
    """Each daily cutoff's selection, computed once within one verification."""

    held: dict[str, dict[str, frozenset[str]]] = {}

    def read(cutoff: datetime) -> Mapping[str, frozenset[str]]:
        key = C._iso(cutoff)
        if key not in held:
            held[key] = _day_sources(cutoff, plan=plan, chain=chain, attempts=attempts, resolver=resolver)
        return held[key]

    return read


@D.pinned
def rederive_daily_cutoff_surface(
    derivation: Mapping[str, Any],
    resolver: Any,
    *,
    chain: C.VerifiedReceiptChain,
    plan: Mapping[str, Any],
    attempts: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    """A daily-cutoff surface, re-derived from its source evidence at its bound cutoff (R9-1).

    The binding is checked against the authorized chain itself (S2-2):
    - the cutoff is the receipt the derivation cites, as the chain holds it;
    - the cutoff is the origin of the day holding the hour;
    - the hour's own hourly receipt is in the chain, so the hour is in the epoch;
    - the source revision was available at the cutoff;
    - the source revision is one the day's own selection at that cutoff hands to
      the reducer, so it was committed by then and selected (S2R1-2).
    """

    return _rederive(
        derivation,
        resolver,
        chain=chain,
        sources_at=_sources_reader(plan=plan, chain=chain, attempts=attempts, resolver=resolver),
    )


def _rederive(
    derivation: Mapping[str, Any],
    resolver: Any,
    *,
    chain: C.VerifiedReceiptChain,
    sources_at: Callable[[datetime], Mapping[str, frozenset[str]]],
) -> dict[str, Any]:
    sealed = C._check_sealed(copy.deepcopy(derivation), DAILY_CUTOFF_DERIVATION_VERSION, "daily-cutoff derivation")
    try:
        cutoff = C._parse(sealed["daily_cutoff"])
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise C.CaptureRefused("a daily-cutoff derivation does not name its cutoff") from exc
    receipt = chain.receipt_at(cutoff)
    if (sealed.get("receipt_sha256"), sealed.get("receipt_sequence")) != (receipt[C.DIGEST_FIELD], receipt["sequence"]):
        raise C.CaptureRefused("a daily-cutoff surface claims a cutoff other than its bound receipt's")
    revision, hourly = replay_liquidation_revision(sealed["source_revision_sha256"], resolver)
    hour = C._utc(hourly["observation_time"], "observation time")
    if cutoff != day_origin(hour.date()):
        raise C.CaptureRefused("a daily-cutoff surface is classified at a cutoff other than its day's origin")
    if not C.hour_in_epoch(hour, chain.genesis_cutoff):
        raise C.CaptureRefused("a daily-cutoff surface derives from an hour before the epoch")
    chain.receipt_at(hourly_cutoff(hour))  # the hour's own hourly receipt is authorized
    if revision["available_at"] > cutoff:
        raise C.CaptureRefused("a daily-cutoff surface derives from a revision not yet available at its cutoff")
    if sealed["source_revision_sha256"] not in sources_at(cutoff).get(C._iso(hour), frozenset()):
        raise C.CaptureRefused(
            "a daily-cutoff surface derives from a revision its day's selection does not hand to the reducer"
        )
    if hourly["completeness_evidence_sha256"] != sealed["completeness_evidence_sha256"]:
        raise C.CaptureRefused("a daily-cutoff derivation names evidence its source revision does not cite")
    completeness = _source_integrity.replay_stream_interval_completeness(
        sealed["completeness_evidence_sha256"], resolver
    )
    surface = _source_integrity.classify_liquidation_interval(
        completeness, decision_time=cutoff
    )
    if surface[C.DIGEST_FIELD] != sealed["surface_sha256"]:
        raise C.CaptureRefused("a daily-cutoff surface does not re-derive from its source evidence")
    return surface


_HOUR_SURFACE_VERSION = _source_integrity.VERIFIED_LIQUIDATION_HOUR_VERSION


_RESOLVER_MINT = object()  # held by daily_cutoff_resolver alone


def _unserved(record_sha256: str) -> _source_integrity.ProspectiveSourceIntegrityError:
    return _source_integrity.ProspectiveSourceIntegrityError(
        f"the record {record_sha256} is not in the resolver's verified snapshot; an hourly surface "
        "is served only by re-derivation"
    )


@dataclass(frozen=True)
class DailyCutoffResolver:
    """Daily-cutoff surfaces served only by re-derivation (R9-1), with the evidence
    their replay reads, as one closed, verified snapshot.

    Only ``daily_cutoff_resolver`` builds one, and it does all the work then: each
    surface is re-derived against the authorized chain and the day's own
    selection, then replayed as V1's reducer replays it, and every record that
    replay reads is copied in. The resolver holds no live store, so what it serves
    never depends on what was read first, on later changes to the caller's
    mappings or evidence, or on changes to a record it returned (S2R2-2, S2R3-1).
    Every resolution is a fresh copy. A record outside the snapshot, including
    any hourly surface it did not re-derive, is refused.
    """

    _records: tuple[tuple[str, Any], ...]
    _mint: InitVar[object] = None

    @D.pinned
    def __post_init__(self, _mint: object) -> None:
        if _mint is not _RESOLVER_MINT:
            raise C.CaptureRefused("a daily-cutoff resolver comes only from daily_cutoff_resolver")

    @D.pinned
    def resolve(self, record_sha256: str, *, schema_version: str | None = None) -> dict[str, Any]:
        for sha, record in self._records:
            if sha == record_sha256:
                if schema_version is not None and record.get("schema_version") != schema_version:
                    raise _source_integrity.ProspectiveSourceIntegrityError(
                        f"referenced evidence {record_sha256} has wrong schema/version"
                    )
                return copy.deepcopy(record)
        raise _unserved(record_sha256)


class _SnapshotRecorder:
    """Serves the re-derived surfaces and the base's other records during
    construction, copying in each record read."""

    @D.pinned
    def __init__(self, base: Any, surfaces: Mapping[str, Mapping[str, Any]]) -> None:
        self._base = base
        self._surfaces = surfaces
        self.read: dict[str, Any] = {}

    @D.pinned
    def resolve(self, record_sha256: str, *, schema_version: str | None = None) -> dict[str, Any]:
        surface = self._surfaces.get(record_sha256)
        if surface is not None:
            if schema_version is not None and surface.get("schema_version") != schema_version:
                raise _source_integrity.ProspectiveSourceIntegrityError(
                    f"referenced evidence {record_sha256} has wrong schema/version"
                )
            return copy.deepcopy(dict(surface))
        if schema_version == _HOUR_SURFACE_VERSION:
            raise _unserved(record_sha256)
        record = self._base.resolve(record_sha256, schema_version=schema_version)
        if isinstance(record, Mapping) and record.get("schema_version") == _HOUR_SURFACE_VERSION:
            raise _unserved(record_sha256)
        self.read[record_sha256] = copy.deepcopy(record)
        return copy.deepcopy(record)


@D.pinned
def daily_cutoff_resolver(
    base: Any,
    *,
    chain: C.VerifiedReceiptChain,
    plan: Mapping[str, Any],
    attempts: Mapping[str, Mapping[str, Any]],
    derivations: Sequence[Mapping[str, Any]],
) -> DailyCutoffResolver:
    """Re-derive every daily-cutoff surface now, each checked against the authorized
    chain and the day's own selection at its cutoff (R9-1, S2-2, S2R1-2), and
    replay each as V1's reducer will, copying in what that replay reads (S2R3-1).
    Any failure refuses the whole resolver."""

    if isinstance(derivations, Mapping) or not isinstance(derivations, Sequence):
        raise C.CaptureRefused("daily-cutoff derivations are a sequence of derivation records")
    sources_at = _sources_reader(plan=plan, chain=chain, attempts=attempts, resolver=base)
    surfaces: dict[str, dict[str, Any]] = {}
    for derivation in derivations:
        surface = _rederive(derivation, base, chain=chain, sources_at=sources_at)
        surfaces[surface[C.DIGEST_FIELD]] = copy.deepcopy(surface)
    recorder = _SnapshotRecorder(base, surfaces)
    for sha in sorted(surfaces):
        try:
            _source_integrity.replay_verified_liquidation_hour(sha, recorder)
        except C._NATIVE_FAILURES as exc:
            raise C.CaptureRefused(f"a daily-cutoff surface does not replay from its evidence: {exc}") from exc
    records = {**recorder.read, **surfaces}
    return DailyCutoffResolver(tuple(sorted(records.items())), _mint=_RESOLVER_MINT)


# ---------------------------------------------------------------------------
# The day, fixed at its origin (R8-1, R8-2, R9-2, R10-1)
# ---------------------------------------------------------------------------


@D.pinned
def day_origin(day: date) -> datetime:
    """A day's origin: V1's STRATEGY_DAILY decision, five minutes after it closes."""

    if not isinstance(day, date) or isinstance(day, datetime):
        raise C.CaptureRefused("a liquidation day is a calendar date")
    return _v1.decision_time_for(datetime.combine(day, time.min, tzinfo=UTC), _v1.STRATEGY_DAILY_CADENCE)


@D.pinned
def derive_liquidation_day(
    *,
    day: date,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
) -> dict[str, Any]:
    """One UTC day's liquidation value, derived once at its origin and sealed."""

    origin = day_origin(day)
    start = datetime.combine(day, time.min, tzinfo=UTC)
    census = liquidation_census(
        plan=plan, chain=chain, cutoff=origin, attempts=attempts, resolver=resolver, first_hour=start, hour_count=24
    )
    receipt = chain.receipt_at(origin)
    derivations: list[dict[str, Any]] = []
    causes: set[str] = set()
    day_census: dict[str, Any] | None = None
    if not census.scope.refused:
        surfaces: list[dict[str, Any]] = []
        for interval in census.scope.outputs:
            sources = _interval_sources(interval)
            if interval["outcome"] == SELECTION_REVISION_CONFLICT:
                causes.add(CAUSE_REVISION_CONFLICT)
            elif interval["outcome"] == SELECTION_REVISION_TIE:
                causes.add(CAUSE_REVISION_TIE)
            derived = [
                _daily_cutoff_surface(sha, resolver, cutoff=origin, receipt=receipt) for sha in sources
            ]
            derived.sort(key=lambda pair: pair[1][C.DIGEST_FIELD])  # R10-1: conflicting surfaces by digest
            for derivation, surface in derived:
                derivations.append(derivation)
                surfaces.append(surface)
        daily_resolver = daily_cutoff_resolver(
            resolver, chain=chain, plan=plan, attempts=attempts, derivations=derivations
        )
        reduced = _source_integrity.aggregate_liquidation_utc_day(day, surfaces, resolver=daily_resolver)
        if CAUSE_REVISION_CONFLICT in causes and (
            reduced["census_status"] != DAY_INVALID or _DUPLICATE_REASON not in reduced["reason_codes"]
        ):
            raise C.CaptureRefused("the reducer's day status disagrees with a revision conflict")
        if reduced["available_at"] is not None and reduced["available_at"] > origin:
            raise C.CaptureRefused("a daily liquidation value was not available at its origin")
        day_census = C._jsonable_output(reduced)
    return C._sealed(
        {
            "causes": sorted(causes),
            "census_sha256": census.as_record()[C.DIGEST_FIELD],
            "date": day.isoformat(),
            "day_census": day_census,
            "derivations": derivations,
            "origin_cutoff": C._iso(origin),
            "receipt_sequence": receipt["sequence"],
            "receipt_sha256": receipt[C.DIGEST_FIELD],
            "schema_version": LIQUIDATION_DAY_VERSION,
            "scope_outcome": census.scope.outcome,
            "scope_reason": census.scope.reason,
            "selection": [dict(interval) for interval in census.scope.outputs],
        }
    )


def _check_day(record: Any) -> tuple[dict[str, Any], date, datetime]:
    sealed = C._check_sealed(copy.deepcopy(record), LIQUIDATION_DAY_VERSION, "liquidation day")
    try:
        day = date.fromisoformat(sealed["date"])
    except (KeyError, TypeError, ValueError) as exc:
        raise C.CaptureRefused("a liquidation day does not name its date") from exc
    origin = day_origin(day)
    if sealed.get("origin_cutoff") != C._iso(origin):
        raise C.CaptureRefused("a liquidation day was not derived at its origin")
    return sealed, day, origin


def _check_day_receipt(sealed: Mapping[str, Any], origin: datetime, chain: C.VerifiedReceiptChain) -> None:
    receipt = chain.receipt_at(origin)
    if (sealed.get("receipt_sha256"), sealed.get("receipt_sequence")) != (
        receipt[C.DIGEST_FIELD],
        receipt["sequence"],
    ):
        raise C.CaptureRefused("a liquidation day is not bound to the authorized receipt at its origin")


@D.pinned
def verify_liquidation_day(
    record: Mapping[str, Any],
    *,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
) -> dict[str, Any]:
    """Replay at the day's own origin.

    Each daily-cutoff surface must claim exactly its bound receipt's cutoff and
    re-derive from its source evidence; then the whole day must reproduce.
    """

    sealed, day, origin = _check_day(record)
    _check_day_receipt(sealed, origin, chain)
    checked_derivations = []
    for derivation in sealed.get("derivations") or []:
        checked = C._check_sealed(copy.deepcopy(derivation), DAILY_CUTOFF_DERIVATION_VERSION, "daily-cutoff derivation")
        if (checked.get("daily_cutoff"), checked.get("receipt_sha256"), checked.get("receipt_sequence")) != (
            C._iso(origin),
            sealed["receipt_sha256"],
            sealed["receipt_sequence"],
        ):
            raise C.CaptureRefused("a daily-cutoff surface claims a cutoff other than its bound receipt's")
        checked_derivations.append(checked)
    # every derivation re-derives from its source evidence and the day's own selection
    daily_cutoff_resolver(resolver, chain=chain, plan=plan, attempts=attempts, derivations=checked_derivations)
    derived = derive_liquidation_day(day=day, plan=plan, chain=chain, attempts=attempts, resolver=resolver)
    if derived != sealed:
        raise C.CaptureRefused("a liquidation day does not reproduce at its origin")
    return derived


# ---------------------------------------------------------------------------
# The percentile (V1's adapter contract, R8-2)
# ---------------------------------------------------------------------------


def _day_value(sealed: Mapping[str, Any]) -> Decimal | None:
    """A day's observation: its total, only for a COMPLETE census."""

    census = sealed.get("day_census")
    if sealed.get("scope_outcome") != C.SCOPE_SELECTED or not isinstance(census, Mapping):
        return None
    if census.get("census_status") != DAY_COMPLETE:
        return None
    value = Decimal(census["total_liquidation_notional_usd"])
    if not value.is_finite() or value < 0:
        raise C.CaptureRefused("a complete day carries an invalid total")
    return value


_MINT = object()  # held by fix_liquidation_days alone (S2-1)


@dataclass(frozen=True)
class FixedLiquidationDays:
    """Day values, each verified once at its own origin (R8-2).

    Built only by ``fix_liquidation_days``: a direct construction, or a copy made by
    ``dataclasses.replace``, lacks its private token and refuses (S2-1). Held as
    canonical JSON; a later decision reads them and never re-derives them.
    """

    _records_json: tuple[str, ...]
    _mint: InitVar[object] = None

    @D.pinned
    def __post_init__(self, _mint: object) -> None:
        if _mint is not _MINT:
            raise C.CaptureRefused("fixed liquidation days come only from fix_liquidation_days")

    @property
    def records(self) -> tuple[dict[str, Any], ...]:
        return tuple(json.loads(text) for text in self._records_json)


@D.pinned
def fix_liquidation_days(
    records: Sequence[Mapping[str, Any]],
    *,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
) -> FixedLiquidationDays:
    """Verify each day at its own origin, once; one day offered twice refuses."""

    by_day: dict[date, dict[str, Any]] = {}
    for record in records:
        verified = verify_liquidation_day(record, plan=plan, chain=chain, attempts=attempts, resolver=resolver)
        day = date.fromisoformat(verified["date"])
        if day in by_day:
            raise C.CaptureRefused(f"the liquidation day {day.isoformat()} is offered twice")
        by_day[day] = verified
    return FixedLiquidationDays(
        tuple(json.dumps(by_day[day], sort_keys=True) for day in sorted(by_day)), _mint=_MINT
    )


@D.pinned
def liquidation_percentile(
    *,
    decision_time: datetime,
    fixed: FixedLiquidationDays,
    chain: C.VerifiedReceiptChain,
) -> dict[str, Any]:
    """``liquidation_percentile`` at one daily decision, from day values fixed at their origins.

    - The current observation is the day whose origin is this decision.
    - The consuming decision must hold its own receipt in the chain (S2-4).
    - The history is every earlier fixed day in V1's half-open trailing window,
      bound to the receipt the consuming chain holds at its origin.
    - Every day the chain can derive, from the first whose origin is at or after
      the genesis through the decision, must be present (Q33), so an omitted day
      refuses and never moves the percentile.
    - Only complete days enter; a day that is not complete yields no current
      value (``LIQUIDATION_FEED_UNAVAILABLE``), never a zero.
    - V1's midrank convention is the volatility owner's ``_percentile_rank``.
    """

    if not isinstance(fixed, FixedLiquidationDays):
        raise C.CaptureRefused("fixed liquidation days come only from fix_liquidation_days")
    decision = C._require_decision_instant(decision_time)
    current_day = (decision - _v1.DECISION_DELAY - timedelta(days=1)).date()
    if day_origin(current_day) != decision:
        raise C.CaptureRefused("a liquidation percentile is computed at a daily decision")
    chain.receipt_at(decision)  # the consuming decision is admitted by the chain (S2-4)
    window_start = current_day - timedelta(days=_v1.LIQUIDATION_PERCENTILE_WINDOW_DAYS)
    visible: dict[date, dict[str, Any]] = {}
    for record in fixed.records:
        sealed, day, origin = _check_day(record)
        if origin > decision:
            continue  # a later day, never visible to this decision
        _check_day_receipt(sealed, origin, chain)
        visible[day] = sealed
    current = visible.get(current_day)
    if current is None:
        raise C.CaptureRefused("the decision's own liquidation day is missing")
    # every day the chain can derive is present (Q33); a day originating before the
    # genesis is not derivable, so the history starts with the epoch
    day = (chain.genesis_cutoff - _v1.DECISION_DELAY - timedelta(days=1)).date()
    if day_origin(day) < chain.genesis_cutoff:
        day += timedelta(days=1)
    while day < current_day:
        if day not in visible:
            raise C.CaptureRefused(f"the fixed history omits the liquidation day {day.isoformat()}")
        day += timedelta(days=1)
    history: list[tuple[str, Decimal]] = []
    for day in sorted(visible):
        if window_start <= day < current_day:
            value = _day_value(visible[day])
            if value is not None:
                history.append((visible[day][C.DIGEST_FIELD], value))
    value = _day_value(current)
    reasons: list[str] = []
    percentile: Decimal | None = None
    if value is None:
        reasons.append(REASON_FEED_UNAVAILABLE)
    elif len(history) < _v1.LIQUIDATION_PERCENTILE_MIN_OBSERVATIONS:
        reasons.append(REASON_INSUFFICIENT_HISTORY)
    else:
        percentile = _volatility._percentile_rank(value, [entry[1] for entry in history])
    return C._sealed(
        {
            "current_day_sha256": current[C.DIGEST_FIELD],
            "date": current_day.isoformat(),
            "decision_time": C._iso(decision),
            "history_day_sha256s": [entry[0] for entry in history],
            "history_observation_count": len(history),
            "liquidation_percentile": None if percentile is None else str(percentile),
            "min_observations": _v1.LIQUIDATION_PERCENTILE_MIN_OBSERVATIONS,
            "reason_codes": reasons,
            "schema_version": LIQUIDATION_PERCENTILE_VERSION,
            "value": None if value is None else str(value),
            "window_days": _v1.LIQUIDATION_PERCENTILE_WINDOW_DAYS,
        }
    )


@D.pinned
def liquidation_contract() -> dict[str, Any]:
    return C._sealed(
        {
            "daily_cutoff_derivation_schema_version": DAILY_CUTOFF_DERIVATION_VERSION,
            "day_schema_version": LIQUIDATION_DAY_VERSION,
            "hourly_output_schema_version": HOURLY_OUTPUT_VERSION,
            "percentile_adapter_definition_sha256": (
                _v1.prospective_liquidation_percentile_adapter_contract()["definition_sha256"]
            ),
            "percentile_schema_version": LIQUIDATION_PERCENTILE_VERSION,
            "revision_schema_version": LIQUIDATION_REVISION_VERSION,
            "schema_version": LIQUIDATION_CONTRACT_VERSION,
            "selection_causes": {
                SELECTION_REVISION_CONFLICT: CAUSE_REVISION_CONFLICT,
                SELECTION_REVISION_TIE: CAUSE_REVISION_TIE,
            },
            "selection_outcomes": list(SELECTION_OUTCOMES),
            "selection_rule": "per interval, among revisions available at the cutoff: one revision "
            "identity with different content is a conflict; otherwise the latest available_at wins, "
            "and distinct revisions tied at it refuse the hour",
            "day_census_definition_sha256": (
                _source_integrity.liquidation_utc_day_census_contract()["definition_sha256"]
            ),
        }
    )
