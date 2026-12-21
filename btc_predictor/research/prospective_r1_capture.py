"""POSTP1-001V2R1 stage 1: the capture contract.

`PROSPECTIVE_CAPTURE_CONTRACT_V1` implements owner rulings Q6, Q9 and Q31 and the
design's R3-1, R4-1, R5-1, R6-1 and R7-2 corrections:

- **The capture plan** (Q6, Q31). R1 freezes the plan's schema, its validation
  and the facts V1 states: the OHLCV providers and their hourly grid, CVD's
  fixed spot and perp identities, market cap's daily CoinGecko series and
  Kraken's ``PI_XBTUSD`` liquidation census. The full plan instance, naming the
  providers no Phase-1 owner chooses today, is a separately reviewed version
  bound at use: each epoch's genesis receipt binds its digest.
- **Attempt records** are immutable. Each carries its ``attempt_id``, the plan
  keys it covers and its kind: ``OBSERVATION``, ``ADVERSE`` or ``FAILURE``.
- **The receipt chain.** One receipt per scheduled decision instant binds the
  epoch, the plan digest, its sequence, its scheduled cutoff, the previous
  receipt's digest, the sorted digests of the attempts committed since, and the
  closure-table ledger head. Replay verifies the chain against an authorized
  head supplied out of band, so a consistent but substituted prefix refuses.
  The trust property, that a receipt existed at its cutoff, is POSTP1-004's
  obligation; R1 states it and does not claim it.
- **The census, in order (R7-2).** Admission by the receipt chain; then each
  family's certified selector over its full scope on every admitted
  observation in native form, its own replay, point-in-time, duplicate and
  integrity checks running as certified; then, for evidence only, each key's
  capture outcome and scope role. Labels never filter the selector's inputs.

Stage 1 wires V1's certified CVD and market-cap selectors. The other families'
selectors arrive in their stages.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any

from btc_predictor.research import prospective_integration_corpus as _v1
from btc_predictor.research import prospective_source_integrity as _source_integrity
from btc_predictor.research import reference_composite as _rc

CAPTURE_CONTRACT_VERSION = "PROSPECTIVE_CAPTURE_CONTRACT_V1"
CAPTURE_PLAN_VERSION = "PROSPECTIVE_CAPTURE_PLAN_V1"
ATTEMPT_VERSION = "PROSPECTIVE_CAPTURE_ATTEMPT_V1"
RECEIPT_VERSION = "PROSPECTIVE_SNAPSHOT_RECEIPT_V1"
CENSUS_VERSION = "PROSPECTIVE_CAPTURE_CENSUS_V1"

DIGEST_FIELD = "record_sha256"

# The ten V1 source families (V1's PRICE_INPUT_SOURCES and NON_PRICE_INPUT_SOURCES).
FAMILY_OHLCV = "raw_provider_ohlcv"
FAMILY_FUNDING = "derivatives_funding"
FAMILY_BASIS = "derivatives_futures_basis"
FAMILY_OPEN_INTEREST = "derivatives_open_interest"
FAMILY_LIQUIDATIONS = "liquidations"
FAMILY_MARKET_CAP = "btc_market_cap"
FAMILY_ETF = "etf_flows"
FAMILY_GENERIC = "generic_series"
FAMILY_CVD = "spot_perp_cvd"
FAMILY_PERP_VOLUME = "spot_perp_volume_participation"
FAMILIES = tuple(sorted({*_v1.PRICE_INPUT_SOURCES, *_v1.NON_PRICE_INPUT_SOURCES}))

# Native identity fields per family: V1's own identity fields where V1 states
# them; for OHLCV, V1's provenance identity (provider and timeframe).
IDENTITY_FIELDS: dict[str, tuple[str, ...]] = {
    FAMILY_OHLCV: ("provider", "timeframe"),
    **{
        name: tuple(source["identity_fields"])
        for name, source in _v1.NON_PRICE_INPUT_SOURCES.items()
    },
}

CADENCE_HOURLY = "PT1H"
CADENCE_DAILY = "P1D"
CADENCE_PUBLICATION_DAY = "US_EQUITY_PUBLICATION_DAY"
CADENCES = (CADENCE_DAILY, CADENCE_HOURLY, CADENCE_PUBLICATION_DAY)

ATTEMPT_OBSERVATION = "OBSERVATION"
ATTEMPT_ADVERSE = "ADVERSE"
ATTEMPT_FAILURE = "FAILURE"
ATTEMPT_KINDS = (ATTEMPT_ADVERSE, ATTEMPT_FAILURE, ATTEMPT_OBSERVATION)

# Each key's capture outcome, by the first matching rule (R6-1).
OUTCOME_ELIGIBLE_USABLE = "ELIGIBLE_USABLE"
OUTCOME_ELIGIBLE_UNUSABLE = "ELIGIBLE_UNUSABLE"
OUTCOME_NOT_YET_AVAILABLE = "NOT_YET_AVAILABLE"
OUTCOME_CONTRADICTORY = "CONTRADICTORY"
OUTCOME_ADVERSE = "ADVERSE"
OUTCOME_FAILED = "FAILED"
OUTCOME_UNATTEMPTED = "UNATTEMPTED"
CAPTURE_OUTCOMES = (
    OUTCOME_ELIGIBLE_USABLE,
    OUTCOME_ELIGIBLE_UNUSABLE,
    OUTCOME_NOT_YET_AVAILABLE,
    OUTCOME_CONTRADICTORY,
    OUTCOME_ADVERSE,
    OUTCOME_FAILED,
    OUTCOME_UNATTEMPTED,
)

# Each key's role in its scope's certified result.
ROLE_SELECTED = "SELECTED"
ROLE_ELIGIBLE_NOT_SELECTED = "ELIGIBLE_NOT_SELECTED"
ROLE_SCOPE_REFUSED = "SCOPE_REFUSED"
ROLE_NOT_ELIGIBLE = "NOT_ELIGIBLE"
SCOPE_ROLES = (ROLE_ELIGIBLE_NOT_SELECTED, ROLE_NOT_ELIGIBLE, ROLE_SCOPE_REFUSED, ROLE_SELECTED)

DECISION_DELAY = _v1.DECISION_DELAY
RECEIPT_INTERVAL = timedelta(hours=1)  # one receipt per scheduled hourly decision instant

TRUST_OBLIGATION = (
    "That a receipt existed at its cutoff and was not made later is an obligation of "
    "POSTP1-004's reviewed implementation. R1 verifies the chain, admission and absence "
    "deterministically against an authorized head supplied out of band; it does not claim "
    "the trust property."
)


class CaptureRefused(ValueError):
    """The capture plan, an attempt, the receipt chain or a census refuses."""


def _digest(payload: Mapping[str, Any]) -> str:
    return _source_integrity.digest(payload)


def _sealed(payload: Mapping[str, Any]) -> dict[str, Any]:
    body = {key: value for key, value in payload.items() if key != DIGEST_FIELD}
    return {**body, DIGEST_FIELD: _digest(body)}


def _check_sealed(record: Any, version: str, what: str) -> dict[str, Any]:
    if not isinstance(record, Mapping):
        raise CaptureRefused(f"{what} is not a record")
    body = {key: value for key, value in record.items() if key != DIGEST_FIELD}
    if record.get(DIGEST_FIELD) != _digest(body):
        raise CaptureRefused(f"{what} does not reproduce its digest")
    if body.get("schema_version") != version:
        raise CaptureRefused(f"{what} has the wrong schema version")
    return dict(record)


def _utc(value: Any, what: str) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() != timedelta(0):
        raise CaptureRefused(f"{what} must be a UTC datetime")
    return value.astimezone(UTC)


def _iso(value: datetime) -> str:
    return _utc(value, "timestamp").isoformat().replace("+00:00", "Z")


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)


# ---------------------------------------------------------------------------
# The capture plan (Q6, Q31)
# ---------------------------------------------------------------------------


def _plan_entry(family: str, identity: Mapping[str, str], cadence: str) -> dict[str, Any]:
    return {"cadence": cadence, "family": family, "identity": dict(sorted(identity.items()))}


def frozen_plan_facts() -> tuple[dict[str, Any], ...]:
    """The capture facts V1 itself states, which every plan instance must carry."""

    facts = [
        _plan_entry(FAMILY_OHLCV, {"provider": provider, "timeframe": "1h"}, CADENCE_HOURLY)
        for provider in _rc.REQUIRED_COMPOSITE_PROVIDER_IDS
    ]
    for market_type in ("perp", "spot"):
        facts.append(
            _plan_entry(
                FAMILY_CVD,
                {
                    "instrument": _v1.CVD_INSTRUMENT_BY_MARKET_TYPE[market_type],
                    "market_type": market_type,
                    "provider": _v1.CVD_PROVIDER_BY_MARKET_TYPE[market_type],
                },
                CADENCE_HOURLY,
            )
        )
    facts.append(
        _plan_entry(
            FAMILY_MARKET_CAP,
            {
                "provider": _v1.MARKET_CAP_PROVIDER_ID,
                "series_id": _v1.MARKET_CAP_SERIES_ID,
                "series_type": _v1.MARKET_CAP_SERIES_TYPE,
            },
            CADENCE_DAILY,
        )
    )
    facts.append(
        _plan_entry(
            FAMILY_LIQUIDATIONS,
            {
                "instrument": _v1.LIQUIDATION_INSTRUMENT,
                "provider": _v1.LIQUIDATION_PROVIDER_ID,
                "timeframe": "1h",
            },
            CADENCE_HOURLY,
        )
    )
    return tuple(sorted(facts, key=_digest))


def build_capture_plan(plan_id: str, entries: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """A sealed plan instance; validated before it is returned."""

    plan = _sealed(
        {
            "entries": sorted((dict(entry) for entry in entries), key=_digest),
            "plan_id": plan_id,
            "schema_version": CAPTURE_PLAN_VERSION,
        }
    )
    return validate_capture_plan(plan)


def validate_capture_plan(plan: Mapping[str, Any]) -> dict[str, Any]:
    """Schema, identity fields, cadences, uniqueness, and every V1-stated fact."""

    sealed = _check_sealed(plan, CAPTURE_PLAN_VERSION, "capture plan")
    entries = sealed.get("entries")
    if not isinstance(entries, list) or not entries:
        raise CaptureRefused("the capture plan has no entries")
    seen: set[str] = set()
    for entry in entries:
        if set(entry) != {"cadence", "family", "identity"}:
            raise CaptureRefused(f"capture plan entry has the wrong fields: {sorted(entry)}")
        family = entry["family"]
        if family not in FAMILIES:
            raise CaptureRefused(f"unknown source family {family!r}")
        if entry["cadence"] not in CADENCES:
            raise CaptureRefused(f"unknown cadence {entry['cadence']!r}")
        identity = entry["identity"]
        if tuple(sorted(identity)) != tuple(sorted(IDENTITY_FIELDS[family])):
            raise CaptureRefused(
                f"{family} identity must carry exactly {sorted(IDENTITY_FIELDS[family])}"
            )
        if not all(isinstance(value, str) and value for value in identity.values()):
            raise CaptureRefused(f"{family} identity values must be non-empty strings")
        key = _digest(entry)
        if key in seen:
            raise CaptureRefused(f"duplicate capture plan entry for {family}")
        seen.add(key)
    missing = [fact for fact in frozen_plan_facts() if _digest(fact) not in seen]
    if missing:
        raise CaptureRefused(
            "the capture plan omits facts V1 states: "
            + ", ".join(f"{fact['family']}:{sorted(fact['identity'].items())}" for fact in missing)
        )
    return sealed


def identity_sha256(family: str, identity: Mapping[str, Any]) -> str:
    return _digest({"family": family, "identity": dict(identity)})


def key_id(family: str, identity: Mapping[str, Any], observation_time: datetime) -> str:
    """The identity of one expected observation: family, native identity, time."""

    return _digest(
        {
            "family": family,
            "identity_sha256": identity_sha256(family, identity),
            "observation_time": _iso(observation_time),
        }
    )


def plan_identities(plan: Mapping[str, Any], family: str) -> tuple[dict[str, str], ...]:
    return tuple(
        dict(entry["identity"]) for entry in plan["entries"] if entry["family"] == family
    )


def expected_keys(
    plan: Mapping[str, Any], family: str, observation_times: Sequence[datetime]
) -> dict[str, tuple[dict[str, str], datetime]]:
    """{key_id: (identity, observation_time)} for every plan entry of the family."""

    keys: dict[str, tuple[dict[str, str], datetime]] = {}
    for identity in plan_identities(plan, family):
        for observation_time in observation_times:
            keys[key_id(family, identity, observation_time)] = (identity, observation_time)
    if not keys:
        raise CaptureRefused(f"the capture plan has no {family} entry for this scope")
    return keys


# ---------------------------------------------------------------------------
# Attempt records
# ---------------------------------------------------------------------------


def build_attempt(
    *,
    attempt_id: str,
    family: str,
    kind: str,
    covered_key_ids: Sequence[str],
    native_record_sha256: str | None = None,
    stage: str | None = None,
    reason: str | None = None,
) -> dict[str, Any]:
    """An immutable attempt record. Its kind is the collector's claim; replay judges it."""

    if family not in FAMILIES:
        raise CaptureRefused(f"unknown source family {family!r}")
    if kind not in ATTEMPT_KINDS:
        raise CaptureRefused(f"unknown attempt kind {kind!r}")
    if not covered_key_ids:
        raise CaptureRefused("an attempt must cover at least one plan key")
    if kind == ATTEMPT_OBSERVATION and native_record_sha256 is None:
        raise CaptureRefused("an observation attempt names its native record")
    if kind == ATTEMPT_FAILURE and (stage is None or native_record_sha256 is not None):
        raise CaptureRefused("a failure attempt names its stage and no native record")
    if kind != ATTEMPT_OBSERVATION and not reason:
        raise CaptureRefused("an adverse or failure attempt states its reason")
    return _sealed(
        {
            "attempt_id": attempt_id,
            "covered_key_ids": sorted(set(covered_key_ids)),
            "family": family,
            "kind": kind,
            "native_record_sha256": native_record_sha256,
            "reason": reason,
            "schema_version": ATTEMPT_VERSION,
            "stage": stage,
        }
    )


# ---------------------------------------------------------------------------
# The receipt chain (R3-1, Q22)
# ---------------------------------------------------------------------------


def scheduled_cutoff(genesis_cutoff: datetime, sequence: int) -> datetime:
    return _utc(genesis_cutoff, "genesis cutoff") + sequence * RECEIPT_INTERVAL


def _require_decision_instant(value: datetime) -> datetime:
    instant = _utc(value, "cutoff")
    if (instant.minute, instant.second, instant.microsecond) != (5, 0, 0):
        raise CaptureRefused("a receipt cutoff must be a scheduled decision instant (HH:05:00 UTC)")
    return instant


def build_receipt(
    *,
    epoch_id: str,
    capture_plan_sha256: str,
    sequence: int,
    cutoff: datetime,
    previous_receipt_sha256: str | None,
    attempt_sha256s: Sequence[str],
    ledger_head_sha256: str,
) -> dict[str, Any]:
    if (sequence == 0) != (previous_receipt_sha256 is None):
        raise CaptureRefused("only the genesis receipt has no predecessor")
    return _sealed(
        {
            "attempt_sha256s": sorted(set(attempt_sha256s)),
            "capture_plan_sha256": capture_plan_sha256,
            "cutoff": _iso(_require_decision_instant(cutoff)),
            "epoch_id": epoch_id,
            "ledger_head_sha256": ledger_head_sha256,
            "previous_receipt_sha256": previous_receipt_sha256,
            "schema_version": RECEIPT_VERSION,
            "sequence": sequence,
        }
    )


@dataclass(frozen=True)
class VerifiedReceiptChain:
    epoch_id: str
    capture_plan_sha256: str
    genesis_cutoff: datetime
    receipts: tuple[dict[str, Any], ...]

    def receipt_at(self, cutoff: datetime) -> dict[str, Any]:
        wanted = _iso(cutoff)
        for receipt in self.receipts:
            if receipt["cutoff"] == wanted:
                return receipt
        raise CaptureRefused(f"no receipt in the chain for the cutoff {wanted}")

    def admitted_attempts(self, cutoff: datetime) -> tuple[str, ...]:
        """Every attempt committed in the chain up to and including this cutoff's receipt."""

        receipt = self.receipt_at(cutoff)
        admitted: list[str] = []
        for candidate in self.receipts[: receipt["sequence"] + 1]:
            admitted.extend(candidate["attempt_sha256s"])
        if len(admitted) != len(set(admitted)):
            raise CaptureRefused("an attempt is committed in more than one receipt")
        return tuple(admitted)

    @property
    def ledger_heads(self) -> tuple[str, ...]:
        return tuple(receipt["ledger_head_sha256"] for receipt in self.receipts)


def verify_receipt_chain(
    receipts: Sequence[Mapping[str, Any]],
    *,
    authorized_head_sha256: str,
    epoch_id: str,
    capture_plan_sha256: str,
    genesis_cutoff: datetime,
) -> VerifiedReceiptChain:
    """Verify the whole chain from genesis to the authorized head.

    One receipt per scheduled cutoff with no gap; each binds its predecessor; the
    genesis binds the epoch and the plan; the recomputed head equals the head
    supplied out of band. A consistent, rehashed substitute prefix therefore
    refuses at the head comparison.
    """

    if not receipts:
        raise CaptureRefused("the receipt chain is empty")
    genesis = _require_decision_instant(genesis_cutoff)
    verified: list[dict[str, Any]] = []
    previous: str | None = None
    for index, raw in enumerate(receipts):
        receipt = _check_sealed(raw, RECEIPT_VERSION, f"receipt {index}")
        if receipt["sequence"] != index:
            raise CaptureRefused(f"receipt {index} carries sequence {receipt['sequence']}")
        if receipt["epoch_id"] != epoch_id:
            raise CaptureRefused(f"receipt {index} belongs to another epoch")
        if receipt["capture_plan_sha256"] != capture_plan_sha256:
            raise CaptureRefused(f"receipt {index} binds another capture plan")
        if receipt["cutoff"] != _iso(scheduled_cutoff(genesis, index)):
            raise CaptureRefused(f"receipt {index} is not at its scheduled cutoff")
        if receipt["previous_receipt_sha256"] != previous:
            raise CaptureRefused(f"receipt {index} does not bind its predecessor")
        if receipt["attempt_sha256s"] != sorted(set(receipt["attempt_sha256s"])):
            raise CaptureRefused(f"receipt {index}'s attempts are not sorted and unique")
        verified.append(receipt)
        previous = receipt[DIGEST_FIELD]
    if previous != authorized_head_sha256:
        raise CaptureRefused("the receipt chain does not end at the authorized head")
    chain = VerifiedReceiptChain(
        epoch_id=epoch_id,
        capture_plan_sha256=capture_plan_sha256,
        genesis_cutoff=genesis,
        receipts=tuple(verified),
    )
    chain.admitted_attempts(_parse(verified[-1]["cutoff"]))  # no attempt committed twice
    return chain


# ---------------------------------------------------------------------------
# Family adapters: verification and the certified selector over a full scope
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class VerifiedObservation:
    native: dict[str, Any]
    identity: dict[str, str]
    observation_time: datetime
    available_at: datetime
    usable: bool
    unusable_reason: str | None


class _NativeRecord:
    """A resolved native record, offered to a V1 selector as its own object."""

    __slots__ = ("_record",)

    def __init__(self, record: Mapping[str, Any]) -> None:
        self._record = dict(record)

    def as_record(self) -> dict[str, Any]:
        return dict(self._record)


@dataclass(frozen=True)
class ScopeResult:
    refused: bool
    reason: str | None
    selected: tuple[tuple[str, datetime, datetime], ...]  # (identity sha, observation time, available_at)
    outputs: tuple[Any, ...]


@dataclass(frozen=True)
class FamilyAdapter:
    family: str
    verify: Callable[[str, _source_integrity.PersistedEvidenceResolver], VerifiedObservation]
    run_scope: Callable[..., ScopeResult]


def _verify_cvd(native_sha256: str, resolver: Any) -> VerifiedObservation:
    record = _v1.replay_prospective_cvd_aggregate_observation(native_sha256, resolver)
    identity = {
        "instrument": record["instrument"],
        "market_type": record["market_type"],
        "provider": record["provider"],
    }
    usable = bool(record["interval_complete"])
    return VerifiedObservation(
        native=record,
        identity=identity,
        observation_time=record["observation_time"],
        available_at=record["available_at"],
        usable=usable,
        unusable_reason=None if usable else "CVD_INTERVAL_INCOMPLETE",
    )


def _run_cvd_scope(
    natives: Sequence[Mapping[str, Any]],
    *,
    decision_time: datetime,
    resolver: Any,
    current_observation_time: datetime,
) -> ScopeResult:
    try:
        outputs = _v1.select_contiguous_cvd_window(
            [_NativeRecord(native) for native in natives],
            current_observation_time=current_observation_time,
            decision_time=decision_time,
            resolver=resolver,
        )
    except (_v1.ProspectiveCorpusError, _source_integrity.ProspectiveSourceIntegrityError) as exc:
        return ScopeResult(refused=True, reason=str(exc), selected=(), outputs=())
    selected = []
    for output in outputs:
        identity = {
            "instrument": _v1.CVD_INSTRUMENT_BY_MARKET_TYPE[output.market_type],
            "market_type": output.market_type,
            "provider": _v1.CVD_PROVIDER_BY_MARKET_TYPE[output.market_type],
        }
        selected.append(
            (identity_sha256(FAMILY_CVD, identity), output.observation_time, output.available_at)
        )
    return ScopeResult(refused=False, reason=None, selected=tuple(selected), outputs=tuple(outputs))


def _verify_market_cap(native_sha256: str, resolver: Any) -> VerifiedObservation:
    record = _v1.replay_prospective_market_cap_observation(native_sha256, resolver)
    identity = {
        "provider": record["provider"],
        "series_id": record["series_id"],
        "series_type": record["series_type"],
    }
    return VerifiedObservation(
        native=record,
        identity=identity,
        observation_time=record["observation_time"],
        available_at=record["available_at"],
        usable=True,
        unusable_reason=None,
    )


def _run_market_cap_scope(
    natives: Sequence[Mapping[str, Any]], *, decision_time: datetime, resolver: Any
) -> ScopeResult:
    try:
        outputs = _v1.select_market_cap_revisions_for_decision(
            [_NativeRecord(native) for native in natives],
            decision_time=decision_time,
            resolver=resolver,
        )
    except (_v1.ProspectiveCorpusError, _source_integrity.ProspectiveSourceIntegrityError) as exc:
        return ScopeResult(refused=True, reason=str(exc), selected=(), outputs=())
    identity = {
        "provider": _v1.MARKET_CAP_PROVIDER_ID,
        "series_id": _v1.MARKET_CAP_SERIES_ID,
        "series_type": _v1.MARKET_CAP_SERIES_TYPE,
    }
    selected = tuple(
        (identity_sha256(FAMILY_MARKET_CAP, identity), output.observation_time, output.available_at)
        for output in outputs
    )
    return ScopeResult(refused=False, reason=None, selected=selected, outputs=tuple(outputs))


FAMILY_ADAPTERS: dict[str, FamilyAdapter] = {
    FAMILY_CVD: FamilyAdapter(FAMILY_CVD, _verify_cvd, _run_cvd_scope),
    FAMILY_MARKET_CAP: FamilyAdapter(FAMILY_MARKET_CAP, _verify_market_cap, _run_market_cap_scope),
}


def cvd_scope_times(current_observation_time: datetime) -> tuple[datetime, ...]:
    """V1's contiguous CVD grid: the current hour and the 20 before it."""

    current = _utc(current_observation_time, "current observation time")
    return tuple(
        current - timedelta(hours=offset)
        for offset in range(_v1.CVD_REQUIRED_CONTIGUOUS_HOURS - 1, -1, -1)
    )


def market_cap_scope_times(decision_time: datetime, history_days: int) -> tuple[datetime, ...]:
    """The required date and the daily history before it that the consumer reads."""

    required = _v1.required_market_cap_observation_time(_utc(decision_time, "decision time"))
    return tuple(required - timedelta(days=offset) for offset in range(history_days - 1, -1, -1))


# ---------------------------------------------------------------------------
# The census (R5-1, R6-1, R7-2)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CensusResult:
    family: str
    cutoff: datetime
    scope: ScopeResult
    key_outcomes: dict[str, str]
    key_roles: dict[str, str]
    contradictory_attempts: tuple[str, ...]
    attempts_by_key: dict[str, tuple[str, ...]] = field(default_factory=dict)

    def as_record(self) -> dict[str, Any]:
        return {
            "contradictory_attempts": list(self.contradictory_attempts),
            "cutoff": _iso(self.cutoff),
            "family": self.family,
            "key_outcomes": dict(sorted(self.key_outcomes.items())),
            "key_roles": dict(sorted(self.key_roles.items())),
            "schema_version": CENSUS_VERSION,
            "scope_reason": self.scope.reason,
            "scope_refused": self.scope.refused,
        }


def run_census(
    *,
    family: str,
    plan: Mapping[str, Any],
    chain: VerifiedReceiptChain,
    cutoff: datetime,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: _source_integrity.PersistedEvidenceResolver,
    scope_times: Sequence[datetime],
    scope_arguments: Mapping[str, Any] | None = None,
) -> CensusResult:
    """Admission, then the certified selector over its full scope, then evidence labels.

    ``attempts`` maps attempt digests to records; only those admitted by the
    chain at ``cutoff`` count. The selector receives every admitted observation
    of the family in native form, in a canonical order, whatever its label.
    """

    adapter = FAMILY_ADAPTERS.get(family)
    if adapter is None:
        raise CaptureRefused(f"no stage-1 selector is wired for {family}")
    if chain.capture_plan_sha256 != plan[DIGEST_FIELD]:
        raise CaptureRefused("the census plan is not the plan the receipt chain binds")
    decision = _require_decision_instant(cutoff)
    keys = expected_keys(plan, family, scope_times)

    # 1. trusted admission
    admitted: list[dict[str, Any]] = []
    for attempt_sha in chain.admitted_attempts(decision):
        record = _check_sealed(attempts.get(attempt_sha), ATTEMPT_VERSION, "attempt")
        if record[DIGEST_FIELD] != attempt_sha:
            raise CaptureRefused("an admitted attempt does not match its digest")
        if record["family"] == family:
            admitted.append(record)
    admitted.sort(key=lambda record: record[DIGEST_FIELD])

    # 2. family verification of each observation (for the labels), and the
    #    certified selector over the full scope on every admitted observation
    verified: dict[str, VerifiedObservation | None] = {}
    natives_by_sha: dict[str, dict[str, Any]] = {}
    for record in admitted:
        if record["kind"] != ATTEMPT_OBSERVATION:
            continue
        native_sha = record["native_record_sha256"]
        try:
            verified[record[DIGEST_FIELD]] = adapter.verify(native_sha, resolver)
        except (_v1.ProspectiveCorpusError, _source_integrity.ProspectiveSourceIntegrityError):
            verified[record[DIGEST_FIELD]] = None
        try:
            # One native record is one piece of evidence, however many attempts name it.
            natives_by_sha[native_sha] = resolver.resolve(native_sha)
        except _source_integrity.ProspectiveSourceIntegrityError:
            pass  # an unresolvable record cannot be offered; its key reads CONTRADICTORY
    natives = [natives_by_sha[sha] for sha in sorted(natives_by_sha)]
    unresolvable = [
        record[DIGEST_FIELD]
        for record in admitted
        if record["kind"] == ATTEMPT_OBSERVATION
        and not _resolvable(resolver, record["native_record_sha256"])
    ]
    if unresolvable:
        scope = ScopeResult(
            refused=True,
            reason="CAPTURE_OBSERVATION_UNRESOLVABLE: " + ", ".join(unresolvable),
            selected=(),
            outputs=(),
        )
    else:
        scope = adapter.run_scope(
            natives, decision_time=decision, resolver=resolver, **dict(scope_arguments or {})
        )

    # 3. labels, for evidence only
    attempts_by_key: dict[str, list[str]] = {key: [] for key in keys}
    for record in admitted:
        for covered in record["covered_key_ids"]:
            if covered in attempts_by_key:
                attempts_by_key[covered].append(record[DIGEST_FIELD])
    selected = set(scope.selected)
    outcomes: dict[str, str] = {}
    roles: dict[str, str] = {}
    for key, (identity, observation_time) in keys.items():
        records = [r for r in admitted if r[DIGEST_FIELD] in attempts_by_key[key]]
        outcome = _key_outcome(key, records, verified, decision, family, identity, observation_time)
        outcomes[key] = outcome
        if outcome in (OUTCOME_ELIGIBLE_USABLE, OUTCOME_ELIGIBLE_UNUSABLE):
            if scope.refused:
                roles[key] = ROLE_SCOPE_REFUSED
            elif any(
                choice[0] == identity_sha256(family, identity) and choice[1] == observation_time
                for choice in selected
            ):
                roles[key] = ROLE_SELECTED
            else:
                roles[key] = ROLE_ELIGIBLE_NOT_SELECTED
        else:
            roles[key] = ROLE_SCOPE_REFUSED if scope.refused else ROLE_NOT_ELIGIBLE
    contradictory = tuple(sorted(sha for sha, value in verified.items() if value is None))
    return CensusResult(
        family=family,
        cutoff=decision,
        scope=scope,
        key_outcomes=outcomes,
        key_roles=roles,
        contradictory_attempts=contradictory,
        attempts_by_key={key: tuple(sorted(value)) for key, value in attempts_by_key.items()},
    )


def _resolvable(resolver: Any, sha: str) -> bool:
    try:
        resolver.resolve(sha)
    except _source_integrity.ProspectiveSourceIntegrityError:
        return False
    return True


def _key_outcome(
    key: str,
    records: Sequence[Mapping[str, Any]],
    verified: Mapping[str, VerifiedObservation | None],
    cutoff: datetime,
    family: str,
    identity: Mapping[str, str],
    observation_time: datetime,
) -> str:
    """The first matching rule of the R6-1 outcome table, over the key's attempts."""

    observations = [r for r in records if r["kind"] == ATTEMPT_OBSERVATION]
    matching: list[VerifiedObservation] = []
    contradictory = False
    for record in observations:
        result = verified.get(record[DIGEST_FIELD])
        if result is None:
            contradictory = True
            continue
        if result.identity != dict(identity) or result.observation_time != observation_time:
            contradictory = True  # the record does not observe the key it claims to cover
            continue
        matching.append(result)
    if any(r.available_at <= cutoff and r.usable for r in matching):
        return OUTCOME_ELIGIBLE_USABLE
    if any(r.available_at <= cutoff and not r.usable for r in matching):
        return OUTCOME_ELIGIBLE_UNUSABLE
    if any(r.available_at > cutoff for r in matching):
        return OUTCOME_NOT_YET_AVAILABLE
    if contradictory:
        return OUTCOME_CONTRADICTORY
    if any(r["kind"] == ATTEMPT_ADVERSE for r in records):
        return OUTCOME_ADVERSE
    if any(r["kind"] == ATTEMPT_FAILURE for r in records):
        return OUTCOME_FAILED
    return OUTCOME_UNATTEMPTED


def capture_contract() -> dict[str, Any]:
    """The frozen capture contract, as a child payload."""

    return {
        "attempt_kinds": list(ATTEMPT_KINDS),
        "attempt_schema_version": ATTEMPT_VERSION,
        "capture_outcomes_in_order": list(CAPTURE_OUTCOMES),
        "census_order": [
            "admission: the attempts in the authorized receipt chain up to the decision's receipt",
            "the family's certified selector or reducer over its full scope, on every admitted "
            "observation in native form; its own replay, point-in-time, duplicate and integrity "
            "checks run as certified, and R1 removes nothing",
            "the scope's result is authoritative: a selection, a missing input or a refusal",
            "labels afterwards, for evidence only: each key's capture outcome and scope role",
        ],
        "frozen_plan_facts": list(frozen_plan_facts()),
        "identity_fields": {family: list(fields) for family, fields in sorted(IDENTITY_FIELDS.items())},
        "plan_instance_rule": (
            "R1 freezes the plan's schema, its validation and the facts V1 states. The full plan "
            "instance is a separately reviewed version POSTP1-004 supplies before collection; each "
            "epoch's genesis receipt binds its digest (owner ruling Q31)."
        ),
        "plan_schema_version": CAPTURE_PLAN_VERSION,
        "receipt_interval": "PT1H",
        "receipt_schema_version": RECEIPT_VERSION,
        "schema_version": CAPTURE_CONTRACT_VERSION,
        "scope_roles": list(SCOPE_ROLES),
        "trust_obligation": TRUST_OBLIGATION,
    }
