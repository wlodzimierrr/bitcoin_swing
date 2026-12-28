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

import copy
import dataclasses
import importlib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import InitVar, dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any

from btc_predictor.research import prospective_integration_corpus as _v1
from btc_predictor.research import prospective_source_integrity as _source_integrity
from btc_predictor.research import reference_composite as _rc
from btc_predictor.research import prospective_r1_drift as D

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

# Schedules (S1-4). An INTERVAL schedule observes every ``period_seconds`` at
# ``phase_seconds`` past the Unix epoch's grid; a DAILY_POLL schedule is V1's
# market-cap poll clock; a US equity publication day follows the closure table.
SCHEDULE_INTERVAL = "INTERVAL"
SCHEDULE_DAILY_POLL = "DAILY_POLL"
SCHEDULE_PUBLICATION_DAY = "US_EQUITY_PUBLICATION_DAY"
SCHEDULE_KINDS = (SCHEDULE_DAILY_POLL, SCHEDULE_INTERVAL, SCHEDULE_PUBLICATION_DAY)


@D.pinned
def hourly_schedule() -> dict[str, Any]:
    """A fresh copy of the hourly INTERVAL schedule."""

    return {"kind": SCHEDULE_INTERVAL, "period_seconds": 3600, "phase_seconds": 0}


@D.pinned
def market_cap_poll_schedule() -> dict[str, Any]:
    """A fresh copy of V1's market-cap poll clock, built from V1's own constants.

    The authority is V1's constants; every caller receives its own copy, so
    changing a returned record never changes what validation accepts (S1R1-4).
    """

    return {
        "attempt_offsets_minutes": list(_v1.MARKET_CAP_POLL_ATTEMPT_OFFSETS_MINUTES),
        "hard_cutoff_minute": _v1.MARKET_CAP_POLL_HARD_CUTOFF_MINUTE,
        "kind": SCHEDULE_DAILY_POLL,
        "poll_hour": _v1.MARKET_CAP_POLL_HOUR,
        "poll_minute": _v1.MARKET_CAP_POLL_MINUTE,
        "response_timeout_seconds": _v1.MARKET_CAP_POLL_RESPONSE_TIMEOUT_SECONDS,
    }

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


def _plan_entry(family: str, identity: Mapping[str, str], schedule: Mapping[str, Any]) -> dict[str, Any]:
    return copy.deepcopy(
        {"family": family, "identity": dict(sorted(identity.items())), "schedule": dict(schedule)}
    )


def _validate_schedule(schedule: Any, family: str) -> None:
    if not isinstance(schedule, Mapping) or schedule.get("kind") not in SCHEDULE_KINDS:
        raise CaptureRefused(f"{family} has no valid schedule kind")
    kind = schedule["kind"]
    if kind == SCHEDULE_INTERVAL:
        if set(schedule) != {"kind", "period_seconds", "phase_seconds"}:
            raise CaptureRefused(f"{family} INTERVAL schedule has the wrong fields")
        period, phase = schedule["period_seconds"], schedule["phase_seconds"]
        if type(period) is not int or type(phase) is not int or period <= 0 or not 0 <= phase < period:
            raise CaptureRefused(f"{family} INTERVAL schedule needs 0 <= phase < period")
    elif kind == SCHEDULE_DAILY_POLL:
        if _digest(schedule) != _digest(market_cap_poll_schedule()):
            raise CaptureRefused(f"{family} DAILY_POLL schedule must be V1's market-cap poll clock")
    elif set(schedule) != {"kind"}:
        raise CaptureRefused(f"{family} {kind} schedule takes no parameters")


@D.pinned
def frozen_plan_facts() -> tuple[dict[str, Any], ...]:
    """The capture facts V1 itself states, which every plan instance must carry."""

    facts = [
        _plan_entry(FAMILY_OHLCV, {"provider": provider, "timeframe": "1h"}, hourly_schedule())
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
                hourly_schedule(),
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
            market_cap_poll_schedule(),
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
            hourly_schedule(),
        )
    )
    return tuple(sorted(facts, key=_digest))


# Each wired family's usability predicate, from its certified pre-selection
# filter (R6-1). A plan instance names them, and they must equal these.
USABILITY_PREDICATES: dict[str, str] = {
    FAMILY_CVD: "V1_SELECT_CONTIGUOUS_CVD_WINDOW_REQUIRES_INTERVAL_COMPLETE",
    FAMILY_LIQUIDATIONS: "V1_LIQUIDATION_FEED_STATUS_OBSERVED_AT_THE_REVISIONS_OWN_AVAILABILITY",
    FAMILY_MARKET_CAP: "V1_VALIDATED_MARKET_CAP_RESPONSE_IS_USABLE",
    FAMILY_OHLCV: "V1_IMMUTABLE_PROVIDER_OHLCV_BAR_IS_USABLE",
    # stage 4: V1's raw point-in-time tables carry no usability flag, so every row the
    # certified table admits is usable and its certified query or window decides
    **{
        family: "V1_RAW_PIT_TABLE_ROW_IS_USABLE"
        for family in (FAMILY_BASIS, FAMILY_ETF, FAMILY_FUNDING, FAMILY_GENERIC, FAMILY_OPEN_INTEREST, FAMILY_PERP_VOLUME)
    },
}

# The families whose capture V1 itself fixes: a plan instance carries exactly
# V1's entries for them, never an extra identity or a second schedule (Q31).
FROZEN_FAMILIES = (FAMILY_CVD, FAMILY_LIQUIDATIONS, FAMILY_MARKET_CAP, FAMILY_OHLCV)


@D.pinned
def build_capture_plan(plan_id: str, entries: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """A sealed plan instance; validated before it is returned."""

    plan = _sealed(
        {
            "entries": sorted((copy.deepcopy(dict(entry)) for entry in entries), key=_digest),
            "plan_id": plan_id,
            "schema_version": CAPTURE_PLAN_VERSION,
            "usability_predicates": dict(sorted(USABILITY_PREDICATES.items())),
        }
    )
    return validate_capture_plan(plan)


@D.pinned
def validate_capture_plan(plan: Mapping[str, Any]) -> dict[str, Any]:
    """Schema, identity fields, cadences, uniqueness, and every V1-stated fact."""

    sealed = _check_sealed(plan, CAPTURE_PLAN_VERSION, "capture plan")
    if sealed.get("usability_predicates") != dict(sorted(USABILITY_PREDICATES.items())):
        raise CaptureRefused("the capture plan does not name the frozen usability predicates")
    entries = sealed.get("entries")
    if not isinstance(entries, list) or not entries:
        raise CaptureRefused("the capture plan has no entries")
    seen: set[str] = set()
    identities_seen: set[str] = set()
    for entry in entries:
        if set(entry) != {"family", "identity", "schedule"}:
            raise CaptureRefused(f"capture plan entry has the wrong fields: {sorted(entry)}")
        family = entry["family"]
        if family not in FAMILIES:
            raise CaptureRefused(f"unknown source family {family!r}")
        _validate_schedule(entry["schedule"], family)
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
        identity_key = identity_sha256(family, identity)
        if identity_key in identities_seen:
            raise CaptureRefused(f"{family} identity {sorted(identity.items())} has two schedules")
        identities_seen.add(identity_key)
    facts = {_digest(fact) for fact in frozen_plan_facts()}
    missing = facts - seen
    if missing:
        raise CaptureRefused("the capture plan omits facts V1 states")
    extra = [
        entry for entry in entries
        if entry["family"] in FROZEN_FAMILIES and _digest(entry) not in facts
    ]
    if extra:
        raise CaptureRefused(
            "the capture plan changes a family V1 fixes: "
            + ", ".join(f"{entry['family']}:{sorted(entry['identity'].items())}" for entry in extra)
        )
    return sealed


@D.pinned
def identity_sha256(family: str, identity: Mapping[str, Any]) -> str:
    return _digest({"family": family, "identity": dict(identity)})


@D.pinned
def key_id(family: str, identity: Mapping[str, Any], observation_time: datetime) -> str:
    """The identity of one expected observation: family, native identity, time."""

    return _digest(
        {
            "family": family,
            "identity_sha256": identity_sha256(family, identity),
            "observation_time": _iso(observation_time),
        }
    )


@D.pinned
def plan_identities(plan: Mapping[str, Any], family: str) -> tuple[dict[str, str], ...]:
    return tuple(
        dict(entry["identity"]) for entry in plan["entries"] if entry["family"] == family
    )


@D.pinned
def expected_keys(
    plan: Mapping[str, Any], family: str, observation_times: Sequence[datetime]
) -> dict[str, tuple[dict[str, str], datetime]]:
    """{key_id: (identity, observation_time)} for every plan entry of the family."""

    identities = plan_identities(plan, family)
    if not identities:
        raise CaptureRefused(f"the capture plan has no {family} entry")
    keys: dict[str, tuple[dict[str, str], datetime]] = {}
    for identity in identities:
        for observation_time in observation_times:  # empty when the whole request precedes the epoch (S2R1-4)
            keys[key_id(family, identity, observation_time)] = (identity, observation_time)
    return keys


# ---------------------------------------------------------------------------
# Attempt records
# ---------------------------------------------------------------------------


def _valid_key_list(value: Any) -> bool:
    if not isinstance(value, list) or not value:
        return False
    if not all(isinstance(item, str) and len(item) == 64 and all(c in "0123456789abcdef" for c in item)
               for item in value):
        return False
    return value == sorted(set(value))


ATTEMPT_FIELDS = frozenset(
    {"attempt_id", "covered_key_ids", "family", "kind", "native_record_sha256", "reason",
     "record_sha256", "schema_version", "stage"}
)


def _attempt_envelope_problem(record: Mapping[str, Any]) -> str | None:
    """The constructor's invariants, checked again on every admitted attempt (S1R1-3)."""

    if set(record) != ATTEMPT_FIELDS:
        return "the attempt does not carry exactly the attempt fields"
    if record["schema_version"] != ATTEMPT_VERSION:
        return "the attempt carries the wrong schema version"
    native = record["native_record_sha256"]
    if native is not None and not _valid_key_list([native]):
        return "the native record reference is not a digest"
    if record.get("family") not in FAMILIES or record.get("kind") not in ATTEMPT_KINDS:
        return "unknown family or kind"
    if not isinstance(record["attempt_id"], str) or not record["attempt_id"]:
        return "the attempt_id is not a non-empty string"
    for name in ("stage", "reason"):
        if record[name] is not None and (not isinstance(record[name], str) or not record[name]):
            return f"the {name} is neither null nor a non-empty string"
    covered = record.get("covered_key_ids")
    if not _valid_key_list(covered):
        return "covered keys must be a non-empty sorted unique list of digests"
    native, stage, reason = record.get("native_record_sha256"), record.get("stage"), record.get("reason")
    if record["kind"] == ATTEMPT_OBSERVATION and native is None:
        return "an observation attempt names no native record"
    if record["kind"] == ATTEMPT_FAILURE and (stage is None or native is not None):
        return "a failure attempt names no stage, or names a native record"
    if record["kind"] != ATTEMPT_OBSERVATION and not reason:
        return "an adverse or failure attempt states no reason"
    return None


@D.pinned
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
    if (
        not isinstance(covered_key_ids, Sequence)
        or isinstance(covered_key_ids, (str, bytes))
        or not covered_key_ids
        or not all(isinstance(item, str) for item in covered_key_ids)
    ):
        raise CaptureRefused("an attempt must cover at least one plan key, each a digest string")
    if kind == ATTEMPT_OBSERVATION and native_record_sha256 is None:
        raise CaptureRefused("an observation attempt names its native record")
    if kind == ATTEMPT_FAILURE and (stage is None or native_record_sha256 is not None):
        raise CaptureRefused("a failure attempt names its stage and no native record")
    if kind != ATTEMPT_OBSERVATION and not reason:
        raise CaptureRefused("an adverse or failure attempt states its reason")
    record = _sealed(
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
    problem = _attempt_envelope_problem(record)  # the same rules replay applies (S1R5-3)
    if problem is not None:
        raise CaptureRefused(problem)
    return record


# ---------------------------------------------------------------------------
# The receipt chain (R3-1, Q22)
# ---------------------------------------------------------------------------


@D.pinned
def scheduled_cutoff(genesis_cutoff: datetime, sequence: int) -> datetime:
    return _utc(genesis_cutoff, "genesis cutoff") + sequence * RECEIPT_INTERVAL


def _require_decision_instant(value: datetime) -> datetime:
    instant = _utc(value, "cutoff")
    if (instant.minute, instant.second, instant.microsecond) != (5, 0, 0):
        raise CaptureRefused("a receipt cutoff must be a scheduled decision instant (HH:05:00 UTC)")
    return instant


@D.pinned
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


_MINT = object()  # held by verify_receipt_chain alone: a chain is never built directly (S2-1)


@dataclass(frozen=True)
class VerifiedReceiptChain:
    """A verified chain, held as canonical JSON so nothing can change it afterwards (S1-1).

    Only ``verify_receipt_chain`` builds one: a direct construction, or a copy made
    by ``dataclasses.replace``, lacks its private token and refuses (S2-1).
    """

    epoch_id: str
    capture_plan_sha256: str
    genesis_cutoff: datetime
    _receipts_json: tuple[str, ...]
    _mint: InitVar[object] = None

    @D.pinned
    def __post_init__(self, _mint: object) -> None:
        if _mint is not _MINT:
            raise CaptureRefused("a verified receipt chain comes only from verify_receipt_chain")

    @property
    def receipts(self) -> tuple[dict[str, Any], ...]:
        return tuple(json.loads(text) for text in self._receipts_json)

    @property
    def head_sha256(self) -> str:
        return json.loads(self._receipts_json[-1])[DIGEST_FIELD]

    @D.pinned
    def receipt_at(self, cutoff: datetime) -> dict[str, Any]:
        """The receipt at one cutoff, read at its scheduled position: the verified
        chain holds one receipt per hourly cutoff from genesis, with no gap."""

        wanted = _iso(cutoff)
        index, remainder = divmod(_utc(cutoff, "cutoff") - self.genesis_cutoff, RECEIPT_INTERVAL)
        if remainder or not 0 <= index < len(self._receipts_json):
            raise CaptureRefused(f"no receipt in the chain for the cutoff {wanted}")
        receipt = json.loads(self._receipts_json[index])
        if receipt["cutoff"] != wanted:
            raise CaptureRefused(f"no receipt in the chain for the cutoff {wanted}")
        return receipt

    @D.pinned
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


@D.pinned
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
    refuses at the head comparison. The verified receipts are copied deeply and
    kept as canonical JSON, so later changes to the caller's objects change nothing.
    """

    if not receipts:
        raise CaptureRefused("the receipt chain is empty")
    genesis = _require_decision_instant(genesis_cutoff)
    verified: list[str] = []
    previous: str | None = None
    for index, raw in enumerate(copy.deepcopy(list(receipts))):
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
        verified.append(json.dumps(receipt, sort_keys=True))
        previous = receipt[DIGEST_FIELD]
    if previous != authorized_head_sha256:
        raise CaptureRefused("the receipt chain does not end at the authorized head")
    chain = VerifiedReceiptChain(
        epoch_id=epoch_id,
        capture_plan_sha256=capture_plan_sha256,
        genesis_cutoff=genesis,
        _receipts_json=tuple(verified),
        _mint=_MINT,
    )
    chain.admitted_attempts(_parse(json.loads(verified[-1])["cutoff"]))  # no attempt committed twice
    return chain


# ---------------------------------------------------------------------------
# Family adapters: scope, verification and the certified selector
# ---------------------------------------------------------------------------

SCOPE_SELECTED = "SELECTED"
SCOPE_MISSING_INPUT = "MISSING_INPUT"
SCOPE_INTEGRITY_REFUSED = "INTEGRITY_REFUSED"
SCOPE_OUTCOMES = (SCOPE_INTEGRITY_REFUSED, SCOPE_MISSING_INPUT, SCOPE_SELECTED)

# The native exceptions a malformed or contradictory record can raise in replay.
# Each becomes a typed result; none escapes the census (S1-7).
_NATIVE_FAILURES = (
    _v1.ProspectiveCorpusError,
    _source_integrity.ProspectiveSourceIntegrityError,
    KeyError,
    TypeError,
    ValueError,
    AttributeError,
    OverflowError,  # an extreme declared timestamp, never an untyped abort (S2R2-3)
)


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

    @D.pinned
    def __init__(self, record: Mapping[str, Any]) -> None:
        self._record = copy.deepcopy(dict(record))

    @D.pinned
    def as_record(self) -> dict[str, Any]:
        return copy.deepcopy(self._record)


@dataclass(frozen=True)
class ScopeResult:
    outcome: str
    reason: str | None
    selected: tuple[tuple[str, datetime, datetime], ...]  # (identity sha, observation time, available_at)
    outputs: tuple[Any, ...]
    # stage 4: a selector that knows each winner's exact record names it, one digest per
    # selected entry, where two revisions can share an identity, time and availability
    selected_native_sha256s: tuple[str, ...] | None = None

    @property
    def refused(self) -> bool:
        return self.outcome != SCOPE_SELECTED


@dataclass(frozen=True)
class FamilyAdapter:
    family: str
    scope_times: Callable[..., tuple[datetime, ...]]
    verify: Callable[[str, Any], VerifiedObservation]
    run_scope: Callable[..., ScopeResult]
    missing_input_markers: tuple[str, ...]
    selector_eligible: Callable[[Mapping[str, Any], datetime], bool]
    grid_floor: Callable[[datetime], datetime]
    # stage 4: a family whose plan entries carry their own schedules. Its scope is per
    # identity (an IdentityScope), and its scope and selector read the census's own
    # validated, chain-bound plan and the decision's own receipt, never ones a caller supplies.
    per_identity: bool = False
    # stage 4: for a selector whose outputs are its selected records one for one, the
    # rule that an output is the named record's own (S4R1-2)
    binds_output: Callable[[Mapping[str, Any], Any], bool] | None = None


@dataclass(frozen=True)
class IdentityScope:
    """A per-identity scope (stage 4): each planned identity's expected times, and the
    latest declared time at which a planned identity's record is still examined.

    Every record of a planned identity declaring a time at or before ``examined_through``
    belongs to the scope, so its selector sees and judges each one: an off-schedule record
    refuses wherever it falls, never only up to the last expected key (S4R1-5, Q52)."""

    times: Mapping[str, Sequence[datetime]]
    examined_through: datetime
    # each planned identity's UTC dates the closure table cannot settle: a record of that
    # identity on one is outside the scope whatever key it claims, so it is audited, never
    # judged and never a source of values (Q53, S4R3-3, S4R4-1..S4R4-3)
    unsettled: Mapping[str, Sequence[date]] = dataclasses.field(default_factory=dict)
    # the adapter's own consultation, handed back to its selector by the census, so the
    # selector reads exactly what fixed the scope and never consults again (S4R6-1)
    consultation: Any = None


# stage 4: each family a companion module wires, and that module. The census takes only
# the adapter the module itself names in its COMPANION_ADAPTERS, looked up by this fixed
# path at use, so no caller can substitute or pre-register a selector (S4R1-2, S4R2-2).
COMPANION_MODULES: dict[str, str] = {
    FAMILY_OHLCV: "btc_predictor.research.prospective_r1_bars",
    FAMILY_LIQUIDATIONS: "btc_predictor.research.prospective_r1_liquidation",
    FAMILY_ETF: "btc_predictor.research.prospective_r1_etf",
    **{
        family: "btc_predictor.research.prospective_r1_sql"
        for family in (FAMILY_BASIS, FAMILY_FUNDING, FAMILY_GENERIC, FAMILY_OPEN_INTEREST, FAMILY_PERP_VOLUME)
    },
}


@D.pinned
def companion_adapter(family: str) -> FamilyAdapter | None:
    """The adapter the family's companion module names for it, or None."""

    module_name = COMPANION_MODULES.get(family)
    if module_name is None:
        return None
    adapters = getattr(importlib.import_module(module_name), "COMPANION_ADAPTERS", {})
    adapter = adapters.get(family)
    return adapter if isinstance(adapter, FamilyAdapter) and adapter.family == family else None


def _refusal(adapter_markers: tuple[str, ...], reason: str) -> ScopeResult:
    missing = any(reason.startswith(marker) for marker in adapter_markers)
    return ScopeResult(
        outcome=SCOPE_MISSING_INPUT if missing else SCOPE_INTEGRITY_REFUSED,
        reason=reason,
        selected=(),
        outputs=(),
    )


@D.pinned
def hour_in_epoch(hour: datetime, epoch_genesis: datetime) -> bool:
    """An hour belongs to the epoch when its own origin, its hourly decision, is at or
    after the genesis (Q32). An earlier hour is outside every scope, whenever it is
    committed, so no history precedes the epoch (R2-5, Q12)."""

    start = _utc(hour, "hour")
    genesis = _utc(epoch_genesis, "epoch genesis")
    if start != _floor_hour(start):
        raise CaptureRefused(f"an hour of the epoch starts on an exact UTC hour, not {_iso(start)}")
    if start >= genesis:
        return True  # it closes, and is decided, after the genesis; no arithmetic can overflow (S2R2-3)
    return _v1.decision_time_for(start, _v1.STOP_HOURLY_CADENCE) >= genesis


@D.pinned
def cvd_scope_times(
    decision_time: datetime, *, epoch_genesis: datetime, declared_times_list: Sequence[datetime],
    current_observation_time: datetime,
) -> tuple[datetime, ...]:
    """CVD's certified scope is V1's contiguous grid, the current hour and the 20 before
    it, less any hour before the epoch (Q32): a grid straddling the genesis is
    incomplete, as warmup."""

    current = _utc(current_observation_time, "current observation time")
    if current != _floor_hour(current):
        # V1's grid is exact hours; the request refuses whatever the genesis (S2R3-2)
        raise CaptureRefused(f"a CVD scope's current hour is an exact UTC hour, not {_iso(current)}")
    return tuple(
        hour
        for hour in (
            current - timedelta(hours=offset)
            for offset in range(_v1.CVD_REQUIRED_CONTIGUOUS_HOURS - 1, -1, -1)
        )
        if hour_in_epoch(hour, epoch_genesis)
    )


@D.pinned
def market_cap_scope_times(
    decision_time: datetime, *, epoch_genesis: datetime, declared_times_list: Sequence[datetime]
) -> tuple[datetime, ...]:
    """Market cap's certified scope is every date of the epoch through the required date (R5-1).

    The keys run, day by day, from the epoch's first required date through this
    decision's required date. A date before the epoch's first required date is
    outside the scope (Q32): its records never reach V1's selector, so every date
    V1 can select has a key (S1R2-1).
    """

    required = _v1.required_market_cap_observation_time(_utc(decision_time, "decision time"))
    first = _v1.required_market_cap_observation_time(_utc(epoch_genesis, "epoch genesis"))
    days = (required - first).days  # every date from here on satisfies market_cap_date_in_epoch
    return tuple(first + timedelta(days=offset) for offset in range(days + 1))


def _verify_cvd(native_sha256: str, resolver: Any) -> VerifiedObservation:
    record = _v1.replay_prospective_cvd_aggregate_observation(native_sha256, resolver)
    identity = {
        "instrument": record["instrument"],
        "market_type": record["market_type"],
        "provider": record["provider"],
    }
    usable = bool(record["interval_complete"])
    reasons = record["completion_evidence"].get("reason_codes") or []
    return VerifiedObservation(
        native=record,
        identity=identity,
        observation_time=record["observation_time"],
        available_at=record["available_at"],
        usable=usable,
        unusable_reason=None if usable else ",".join(reasons) or "CVD_INTERVAL_INCOMPLETE",
    )


def _run_cvd_scope(
    natives: Sequence[Mapping[str, Any]],
    *,
    decision_time: datetime,
    resolver: Any,
    current_observation_time: datetime,
) -> ScopeResult:
    outputs = _v1.select_contiguous_cvd_window(
        [_NativeRecord(native) for native in natives],
        current_observation_time=current_observation_time,
        decision_time=decision_time,
        resolver=resolver,
    )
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
    return ScopeResult(SCOPE_SELECTED, None, tuple(selected), tuple(outputs))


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
    outputs = _v1.select_market_cap_revisions_for_decision(
        [_NativeRecord(native) for native in natives],
        decision_time=decision_time,
        resolver=resolver,
    )
    identity = {
        "provider": _v1.MARKET_CAP_PROVIDER_ID,
        "series_id": _v1.MARKET_CAP_SERIES_ID,
        "series_type": _v1.MARKET_CAP_SERIES_TYPE,
    }
    selected = tuple(
        (identity_sha256(FAMILY_MARKET_CAP, identity), output.observation_time, output.available_at)
        for output in outputs
    )
    return ScopeResult(SCOPE_SELECTED, None, selected, tuple(outputs))


def _cvd_selector_eligible(native: Mapping[str, Any], decision: datetime) -> bool:
    """V1's CVD candidates: complete intervals available at or before the decision."""

    return bool(native.get("interval_complete")) and native.get("available_at") <= decision


@D.pinned
def market_cap_date_in_epoch(observation_date: datetime, epoch_genesis: datetime) -> bool:
    """A market-cap date belongs to the epoch from the epoch's first required date (Q32)."""

    return _utc(observation_date, "observation date") >= _v1.required_market_cap_observation_time(
        _utc(epoch_genesis, "epoch genesis")
    )


def _market_cap_selector_eligible(native: Mapping[str, Any], decision: datetime) -> bool:
    """V1's market-cap candidates: available at or before the decision."""

    return native.get("available_at") <= decision


def _floor_hour(value: datetime) -> datetime:
    return value.replace(minute=0, second=0, microsecond=0)


def _floor_day(value: datetime) -> datetime:
    return value.replace(hour=0, minute=0, second=0, microsecond=0)


@D.pinned
def instant_in_epoch(observation_time: datetime, epoch_genesis: datetime) -> bool:
    """Stage 4: an observation at an instant belongs to the epoch when its origin, the
    first scheduled cutoff at or after it (the first decision whose point-in-time filter
    ``observation_time <= decision`` admits it), is at or after the genesis (Q32)."""

    return _utc(observation_time, "observation time") > _utc(epoch_genesis, "epoch genesis") - RECEIPT_INTERVAL


@D.pinned
def publication_date_in_epoch(observation_date: datetime, epoch_genesis: datetime) -> bool:
    """Stage 4: a US publication date belongs to the epoch when its origin, the daily
    decision five minutes after the date closes (the first whose endpoint it can be),
    is at or after the genesis (Q32, Q49)."""

    start = _utc(observation_date, "publication date")
    if start != _floor_day(start):
        raise CaptureRefused(f"a publication date is a UTC midnight, not {_iso(start)}")
    return _v1.decision_time_for(start, _v1.STRATEGY_DAILY_CADENCE) >= _utc(epoch_genesis, "epoch genesis")


def _exact(value: datetime) -> datetime:
    return value


# Each family's own grid and epoch rule (Q32), by which a native record's own origin
# is judged in every census, whichever family's scope it claims (S2R2-1). Stage 4's
# families take their slots from each plan entry's own schedule, so their grid is the
# declared time itself and their selector judges an off-schedule record.
EPOCH_GRIDS: dict[str, tuple[Callable[[datetime], datetime], Callable[[datetime, datetime], bool]]] = {
    FAMILY_CVD: (_floor_hour, hour_in_epoch),
    FAMILY_LIQUIDATIONS: (_floor_hour, hour_in_epoch),
    FAMILY_MARKET_CAP: (_floor_day, market_cap_date_in_epoch),
    FAMILY_OHLCV: (_floor_hour, hour_in_epoch),
    FAMILY_BASIS: (_exact, instant_in_epoch),
    FAMILY_ETF: (_floor_day, publication_date_in_epoch),
    FAMILY_FUNDING: (_exact, instant_in_epoch),
    FAMILY_GENERIC: (_exact, instant_in_epoch),
    FAMILY_OPEN_INTEREST: (_exact, instant_in_epoch),
    FAMILY_PERP_VOLUME: (_exact, instant_in_epoch),
}

# The native schemas R1 captures, by family. A later stage adding a family's
# native schema adds it here with the family's epoch grid.
OHLCV_HOUR_SCHEMA_VERSION = "PROSPECTIVE_OHLCV_HOUR_V1"
LIQUIDATION_REVISION_SCHEMA_VERSION = "PROSPECTIVE_LIQUIDATION_HOUR_REVISION_V1"
# stage 4: one raw point-in-time row each, as the certified raw table holds it
FUNDING_RATE_SCHEMA_VERSION = "PROSPECTIVE_FUNDING_RATE_ROW_V1"
OPEN_INTEREST_SCHEMA_VERSION = "PROSPECTIVE_OPEN_INTEREST_ROW_V1"
FUTURES_BASIS_SCHEMA_VERSION = "PROSPECTIVE_FUTURES_BASIS_ROW_V1"
PERP_VOLUME_SCHEMA_VERSION = "PROSPECTIVE_PERP_VOLUME_ROW_V1"
GENERIC_SERIES_SCHEMA_VERSION = "PROSPECTIVE_GENERIC_SERIES_ROW_V1"
ETF_FLOW_SCHEMA_VERSION = "PROSPECTIVE_ETF_FLOW_ROW_V1"
NATIVE_SCHEMA_FAMILIES: dict[str, str] = {
    _v1.PROSPECTIVE_CVD_AGGREGATE_OBSERVATION_VERSION: FAMILY_CVD,
    LIQUIDATION_REVISION_SCHEMA_VERSION: FAMILY_LIQUIDATIONS,
    _v1.PROSPECTIVE_MARKET_CAP_OBSERVATION_VERSION: FAMILY_MARKET_CAP,
    OHLCV_HOUR_SCHEMA_VERSION: FAMILY_OHLCV,
    ETF_FLOW_SCHEMA_VERSION: FAMILY_ETF,
    FUNDING_RATE_SCHEMA_VERSION: FAMILY_FUNDING,
    FUTURES_BASIS_SCHEMA_VERSION: FAMILY_BASIS,
    GENERIC_SERIES_SCHEMA_VERSION: FAMILY_GENERIC,
    OPEN_INTEREST_SCHEMA_VERSION: FAMILY_OPEN_INTEREST,
    PERP_VOLUME_SCHEMA_VERSION: FAMILY_PERP_VOLUME,
}


FAMILY_ADAPTERS: dict[str, FamilyAdapter] = {
    FAMILY_CVD: FamilyAdapter(
        FAMILY_CVD, cvd_scope_times, _verify_cvd, _run_cvd_scope,
        ("CVD_CONTIGUOUS_GRID_INCOMPLETE",), _cvd_selector_eligible, _floor_hour,
    ),
    FAMILY_MARKET_CAP: FamilyAdapter(
        FAMILY_MARKET_CAP, market_cap_scope_times, _verify_market_cap, _run_market_cap_scope,
        ("MARKET_CAP_REQUIRED_OBSERVATION_MISSING",), _market_cap_selector_eligible, _floor_day,
    ),
}


# ---------------------------------------------------------------------------
# The census (R5-1, R6-1, R7-2)
# ---------------------------------------------------------------------------


def _jsonable_output(output: Any) -> Any:
    if dataclasses.is_dataclass(output):
        return json.loads(_source_integrity.canonical_json(dataclasses.asdict(output)))
    return json.loads(_source_integrity.canonical_json(output))


@dataclass(frozen=True)
class CensusResult:
    family: str
    cutoff: datetime
    plan_sha256: str
    receipt_sha256: str
    scope_keys: tuple[str, ...]
    scope: ScopeResult
    selected_native_sha256s: tuple[str, ...]
    key_outcomes: dict[str, str]
    key_roles: dict[str, str]
    attempts_by_key: dict[str, tuple[str, ...]]
    contradictory_attempts: tuple[str, ...]
    key_mismatch_attempts: tuple[str, ...]
    malformed_attempts: tuple[str, ...]
    key_native_reasons: dict[str, tuple[str, ...]]
    unassigned_attempts: tuple[str, ...]
    out_of_scope_attempts: tuple[str, ...]
    pre_epoch_attempts: tuple[str, ...]

    @D.pinned
    def as_record(self) -> dict[str, Any]:
        """The complete census evidence later replay and acceptance verify (S1-6).

        Its identity binds the decision's own receipt, which binds the chain's
        prefix through its predecessors; a later receipt never changes it (S1R1-5).
        """

        return _sealed(
            {
                "attempts_by_key": {key: list(value) for key, value in sorted(self.attempts_by_key.items())},
                "contradictory_attempts": list(self.contradictory_attempts),
                "cutoff": _iso(self.cutoff),
                "family": self.family,
                "key_mismatch_attempts": list(self.key_mismatch_attempts),
                "key_native_reasons": {key: list(value) for key, value in sorted(self.key_native_reasons.items())},
                "key_outcomes": dict(sorted(self.key_outcomes.items())),
                "key_roles": dict(sorted(self.key_roles.items())),
                "malformed_attempts": list(self.malformed_attempts),
                "out_of_scope_attempts": list(self.out_of_scope_attempts),
                "plan_sha256": self.plan_sha256,
                "pre_epoch_attempts": list(self.pre_epoch_attempts),
                "receipt_sha256": self.receipt_sha256,
                "schema_version": CENSUS_VERSION,
                "scope_keys": list(self.scope_keys),
                "scope_outcome": self.scope.outcome,
                "scope_outputs": [_jsonable_output(output) for output in self.scope.outputs],
                "scope_reason": self.scope.reason,
                "selected_native_sha256s": list(self.selected_native_sha256s),
                "unassigned_attempts": list(self.unassigned_attempts),
            }
        )


def _native_key(family: str, result: VerifiedObservation) -> str:
    return key_id(family, result.identity, result.observation_time)


@D.pinned
def run_census(
    *,
    family: str,
    plan: Mapping[str, Any],
    chain: VerifiedReceiptChain,
    cutoff: datetime,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: _source_integrity.PersistedEvidenceResolver,
    scope_arguments: Mapping[str, Any],
    adapter: FamilyAdapter | None = None,
) -> CensusResult:
    """Admission, then the certified selector over one derived scope, then evidence labels.

    - The plan is validated again at use and must be the plan the chain binds (S1-1).
    - The scope is derived once, from the same arguments the selector receives (S1-2).
    - Every admitted attempt that carries a native record of the family, whatever
      its label and however many attempts name the record, reaches the selector
      as is, so V1's own duplicate, tie and integrity checks decide (S1-3).
    - A native record that does not observe a key its attempt covers is an
      integrity refusal of the scope (S1-2).
    - A companion module (stage 2 onward) supplies the adapter of a family this
      module does not wire; it can never replace a wired one.
    - A native record whose own declared slot, by its own schema and family,
      precedes the epoch is outside every scope, whatever key of whichever
      family it claims, and whenever it is committed (Q32, S2R1-1, S2R2-1). The
      census records it among the pre-epoch attempts, and every attempt of the
      family, or claiming one of the scope's keys, outside the scope among the
      out-of-scope attempts (S2R1-3). A request wholly before the epoch has an
      empty scope (S2R1-4).
    """

    if adapter is None:
        adapter = FAMILY_ADAPTERS.get(family)
        if adapter is None:
            raise CaptureRefused(f"no selector is wired for {family}")
    elif not isinstance(adapter, FamilyAdapter) or adapter.family != family or family in FAMILY_ADAPTERS:
        # a companion module's adapter serves only its own family, never one wired here
        raise CaptureRefused(f"the supplied adapter is not a companion adapter for {family}")
    elif companion_adapter(family) is not adapter:
        # only the companion module's own adapter, by its fixed path, never a substitute (S4R2-2)
        raise CaptureRefused(f"the supplied adapter is not {family}'s companion module's own adapter")
    plan = validate_capture_plan(copy.deepcopy(dict(plan)))
    if chain.capture_plan_sha256 != plan[DIGEST_FIELD]:
        raise CaptureRefused("the census plan is not the plan the receipt chain binds")
    decision = _require_decision_instant(cutoff)
    arguments = dict(scope_arguments)
    if adapter.per_identity and {"chain", "declared_slots", "plan", "receipt", "scope"} & set(arguments):
        raise CaptureRefused("a per-identity scope reads the census's own plan, chain and receipt, never supplied ones")
    own = {"plan": plan, "receipt": chain.receipt_at(decision)} if adapter.per_identity else {}

    def own_copy() -> dict[str, Any]:
        # the verified chain is immutable and passed as is, so an adapter that consults the
        # closure calendar checks the chain's epoch from its genesis itself (S4R3-1)
        return {**copy.deepcopy(own), "chain": chain} if adapter.per_identity else {}

    # 1. trusted admission; every admitted attempt is considered, whatever its label
    admitted_all: list[dict[str, Any]] = []
    for attempt_sha in chain.admitted_attempts(decision):
        # admission checks only that the committed record reproduces its digest; its
        # schema and envelope are judged after scope membership (S1R5-1)
        record = copy.deepcopy(attempts.get(attempt_sha))
        if not isinstance(record, Mapping):
            raise CaptureRefused(f"the committed attempt {attempt_sha} is missing from the evidence")
        body = {key: value for key, value in record.items() if key != DIGEST_FIELD}
        if record.get(DIGEST_FIELD) != attempt_sha or _digest(body) != attempt_sha:
            raise CaptureRefused(f"the committed attempt {attempt_sha} does not reproduce its digest")
        admitted_all.append(dict(record))
    admitted_all.sort(key=lambda record: record[DIGEST_FIELD])

    # 2. what each attempt declares, read without replay and without trusting its
    #    label: its native record's declared identity and observation time
    plan_identities_set = [dict(identity) for identity in plan_identities(plan, family)]
    declared: dict[str, tuple[dict[str, Any] | None, datetime | None]] = {
        r[DIGEST_FIELD]: _declared(r, resolver, family) for r in admitted_all
    }

    def declared_slot(sha: str) -> datetime | None:
        identity, time = declared[sha]
        if identity is None or time is None or identity not in plan_identities_set:
            return None
        return adapter.grid_floor(time)  # the family's grid, never an off-grid origin (S1R4-1)

    # 3. the family's certified scope, derived once (S1-2), and the keys it maps to
    declared_times_list = [t for t in (declared_slot(sha) for sha in declared) if t is not None]
    if adapter.per_identity:
        # stage 4: each identity's own expected times, from the census's own plan and receipt
        try:
            # each planned identity's declared slots, so a scope consults only the dates its
            # own records bear (S4R6-1)
            declared_slots = tuple(sorted(
                (identity_sha256(family, declared[sha][0]), slot)
                for sha in declared if (slot := declared_slot(sha)) is not None
            ))
            raw_scope = adapter.scope_times(
                decision, epoch_genesis=chain.genesis_cutoff, declared_times_list=declared_times_list,
                declared_slots=declared_slots, **own_copy(), **arguments,
            )
        except TypeError as exc:
            raise CaptureRefused(f"the scope arguments do not fit the {family} scope: {exc}") from exc
        per_identity, examined_through, unsettled_dates = _per_identity_scope(raw_scope, plan, family, decision)
        keys = {
            key_id(family, identity, time): (identity, time)
            for identity in plan_identities(plan, family)
            for time in per_identity.get(identity_sha256(family, identity), ())
        }
        scope_time_set: set[datetime] = set()
    else:
        scope_times = adapter.scope_times(
            decision,
            epoch_genesis=chain.genesis_cutoff,
            declared_times_list=declared_times_list,
            **arguments,
        )
        keys = expected_keys(plan, family, scope_times)
        scope_time_set = set(scope_times)
        examined_through = None
        unsettled_dates = {}

    def unsettled(sha: str) -> bool:
        """A record of a planned identity declaring one of that identity's unsettled dates (Q53)."""

        identity, time = declared[sha]
        if identity is None or time is None or identity not in plan_identities_set:
            return False
        return time.date() in unsettled_dates.get(identity_sha256(family, identity), frozenset())

    def declares_scope_slot(sha: str) -> bool:
        """A native record declaring one of the scope's slots. Per identity (stage 4),
        every record of a planned identity declaring a time at or before the scope's
        examination bound belongs to it, so its selector sees every record a raw read
        would and judges an off-schedule one itself (S4R1-5, Q52)."""

        slot = declared_slot(sha)  # None unless a planned identity declares it
        if slot is None:
            return False
        if not adapter.per_identity:
            return slot in scope_time_set
        return slot <= examined_through

    # each native record's own origin, by its own schema and family, whichever
    # family's scope it claims (Q32, S2R2-1)
    origins = {r[DIGEST_FIELD]: _native_origin(r, resolver, plan) for r in admitted_all}

    def pre_epoch(sha: str) -> bool:
        """A native record whose own declared slot precedes the epoch is outside every
        scope, whatever it claims (Q32, S2R1-1, S2R2-1)."""

        origin = origins[sha]
        if origin is None:
            return False
        own_family, slot = origin
        return not EPOCH_GRIDS[own_family][1](slot, chain.genesis_cutoff)

    def in_scope(record: Mapping[str, Any]) -> bool:
        """A claimed key of the scope (a key's digest names its family), or a native
        record declaring one of the family's identities at a slot of the scope;
        the attempt's family label decides nothing (S1R4-2). A record declaring a
        slot before the epoch is never a member, so its claim decides nothing (Q32)."""

        if pre_epoch(record[DIGEST_FIELD]) or unsettled(record[DIGEST_FIELD]):
            return False  # Q53: an unsettled date's record is outside, whatever key it claims (S4R4-1)
        covered = record.get("covered_key_ids")
        claimed = isinstance(covered, list) and any(isinstance(k, str) and k in keys for k in covered)
        return claimed or declares_scope_slot(record[DIGEST_FIELD])

    scoped = [r for r in admitted_all if in_scope(r)]
    labelled = [r for r in admitted_all if r.get("family") == family]
    # an attempt claiming one of the scope's keys belongs in its audit even when it is
    # excluded, as a record from before the epoch is (S2R2-1)
    claiming = [
        r for r in admitted_all
        if isinstance(r.get("covered_key_ids"), list)
        and any(isinstance(k, str) and k in keys for k in r["covered_key_ids"])
    ]
    # an attempt whose native record declares one of the family's identities is the
    # family's evidence wherever it falls, so its problems stay in the audit (S1R5-2)
    # audit inclusion needs the declared identity alone, never a usable timestamp (S1R6-1)
    declaring = [r for r in admitted_all if declared[r[DIGEST_FIELD]][0] in plan_identities_set]
    relevant = {r[DIGEST_FIELD]: r for r in [*scoped, *labelled, *declaring, *claiming]}
    admitted = sorted(relevant.values(), key=lambda record: record[DIGEST_FIELD])
    unassigned = [
        r[DIGEST_FIELD] for r in admitted_all
        if r.get("family") not in FAMILIES and r[DIGEST_FIELD] not in relevant
    ]
    # the audit records every attempt of the family outside the scope, and those
    # excluded because they declare a slot before the epoch (Q32, S2R1-3)
    scoped_set = {r[DIGEST_FIELD] for r in scoped}
    out_of_scope = sorted(sha for sha in relevant if sha not in scoped_set)
    before_epoch = sorted(sha for sha in relevant if pre_epoch(sha))

    # 4. envelope checks (an in-scope attempt labelled with another family is
    #    malformed), and family verification of every well-formed native reference
    malformed = {
        r[DIGEST_FIELD] for r in admitted
        if _attempt_envelope_problem(r) is not None or r.get("family") != family
    }
    verified: dict[str, VerifiedObservation | None] = {}
    for record in admitted:
        if record[DIGEST_FIELD] in malformed or record["native_record_sha256"] is None:
            continue
        try:
            verified[record[DIGEST_FIELD]] = adapter.verify(record["native_record_sha256"], resolver)
        except _NATIVE_FAILURES:
            verified[record[DIGEST_FIELD]] = None

    # 5. the selector's inputs: every admitted native record of the scope, whatever
    #    its label and however many attempts name it (S1-3, R7-2). Only an attempt
    #    of the scope can refuse it; others are recorded, never refusing (S1R3-2).
    scoped_shas = {r[DIGEST_FIELD] for r in scoped}
    natives: list[dict[str, Any]] = []
    unresolvable: list[str] = []
    mismatched: list[str] = []
    for record in admitted:
        sha = record[DIGEST_FIELD]
        result = verified.get(sha)
        if result is not None and record["covered_key_ids"] != [_native_key(family, result)]:
            mismatched.append(sha)  # S1-2, S1R1-3
        if sha not in scoped_shas or sha in malformed or record["native_record_sha256"] is None:
            continue
        try:
            natives.append(resolver.resolve(record["native_record_sha256"]))
        except _NATIVE_FAILURES:
            unresolvable.append(sha)
    scope_malformed = sorted(sha for sha in malformed if sha in scoped_shas)
    scope_mismatched = sorted(sha for sha in mismatched if sha in scoped_shas)

    if scope_malformed:
        scope = ScopeResult(
            SCOPE_INTEGRITY_REFUSED, "CAPTURE_ATTEMPT_MALFORMED: " + ", ".join(scope_malformed), (), ()
        )
    elif unresolvable:
        scope = ScopeResult(
            SCOPE_INTEGRITY_REFUSED,
            "CAPTURE_OBSERVATION_UNRESOLVABLE: " + ", ".join(sorted(unresolvable)),
            (),
            (),
        )
    elif scope_mismatched:
        scope = ScopeResult(
            SCOPE_INTEGRITY_REFUSED, "CAPTURE_KEY_MISMATCH: " + ", ".join(scope_mismatched), (), ()
        )
    else:
        natives.sort(key=lambda native: native[DIGEST_FIELD])
        try:
            handed = {"scope": raw_scope} if adapter.per_identity else {}  # the census's own scope (S4R6-1)
            scope = adapter.run_scope(natives, decision_time=decision, resolver=resolver, **own_copy(), **handed, **arguments)
        except _NATIVE_FAILURES as exc:
            owner_error = isinstance(
                exc, (_v1.ProspectiveCorpusError, _source_integrity.ProspectiveSourceIntegrityError)
            )
            scope = _refusal(
                adapter.missing_input_markers, str(exc) if owner_error else f"{type(exc).__name__}: {exc}"
            )

    selected_shas: list[str] = []
    named = scope.selected_native_sha256s
    if named is not None and len(named) != len(scope.selected):
        raise CaptureRefused("a selector names one record per selected output")
    if adapter.binds_output is not None and not scope.refused and (named is None or len(scope.outputs) != len(scope.selected)):
        # a selector whose outputs are its records names each, one output per record (S4R2-2)
        raise CaptureRefused("a selected output is not the named native record's own")
    for position, (identity_sha, observation_time, available_at) in enumerate(scope.selected):
        # bind the winner under the selector's own eligibility rules (S1R1-2)
        candidates = [
            native[DIGEST_FIELD]
            for native in natives
            if native.get("observation_time") == observation_time
            and native.get("available_at") == available_at
            and _native_identity_sha(family, native) == identity_sha
            and adapter.selector_eligible(native, decision)
        ]
        if named is not None:
            # stage 4: the record the selector names must be one of those candidates
            candidates = [sha for sha in candidates if sha == named[position]]
        if len(set(candidates)) != 1:
            raise CaptureRefused("a selected output does not identify exactly one native record")
        if adapter.binds_output is not None:
            # and the output must be that record's own, never a tied revision's (S4R1-2)
            record = next(native for native in natives if native[DIGEST_FIELD] == candidates[0])
            if not adapter.binds_output(record, scope.outputs[position]):
                raise CaptureRefused("a selected output is not the named native record's own")
        selected_shas.append(candidates[0])

    # 3. labels, for evidence only
    # only members of the scope stand for its keys: a record outside it, such as one
    # declaring a slot before the epoch while claiming a current key, is audited in
    # the lists above and never shapes a key's outcome (Q32, S2R1-1)
    attempts_by_key: dict[str, list[str]] = {key: [] for key in keys}
    for record in admitted:
        if record[DIGEST_FIELD] not in scoped_set:
            continue
        covered_list = record.get("covered_key_ids")
        if not isinstance(covered_list, list):
            continue
        for covered in covered_list:
            if isinstance(covered, str) and covered in attempts_by_key:
                attempts_by_key[covered].append(record[DIGEST_FIELD])
    selected = set(scope.selected)
    outcomes: dict[str, str] = {}
    roles: dict[str, str] = {}
    reasons: dict[str, list[str]] = {}
    for key, (identity, observation_time) in keys.items():
        records = [r for r in admitted if r[DIGEST_FIELD] in attempts_by_key[key]]
        outcome = _key_outcome(records, verified, decision, identity, observation_time, malformed)
        if outcome == OUTCOME_ELIGIBLE_UNUSABLE:
            # the reasons of the verified, timely observations of this key that
            # support the classification, never a later one (S1R3-4)
            reasons[key] = sorted(
                {
                    result.unusable_reason
                    for r in records
                    if (result := verified.get(r[DIGEST_FIELD])) is not None
                    and r[DIGEST_FIELD] not in malformed
                    and not result.usable
                    and result.available_at <= decision
                    and result.identity == dict(identity)
                    and result.observation_time == observation_time
                }
            )
        outcomes[key] = outcome
        if scope.refused:
            roles[key] = ROLE_SCOPE_REFUSED
        elif outcome in (OUTCOME_ELIGIBLE_USABLE, OUTCOME_ELIGIBLE_UNUSABLE):
            chosen = any(
                choice[0] == identity_sha256(family, identity) and choice[1] == observation_time
                for choice in selected
            )
            roles[key] = ROLE_SELECTED if chosen else ROLE_ELIGIBLE_NOT_SELECTED
        else:
            roles[key] = ROLE_NOT_ELIGIBLE
    receipt = chain.receipt_at(decision)
    return CensusResult(
        family=family,
        cutoff=decision,
        plan_sha256=plan[DIGEST_FIELD],
        receipt_sha256=receipt[DIGEST_FIELD],
        scope_keys=tuple(sorted(keys)),
        scope=scope,
        selected_native_sha256s=tuple(sorted(selected_shas)),
        key_outcomes=outcomes,
        key_roles=roles,
        attempts_by_key={key: tuple(sorted(value)) for key, value in attempts_by_key.items()},
        contradictory_attempts=tuple(sorted(sha for sha, value in verified.items() if value is None)),
        key_mismatch_attempts=tuple(sorted(mismatched)),
        malformed_attempts=tuple(sorted(malformed)),
        unassigned_attempts=tuple(sorted(unassigned)),
        key_native_reasons={key: tuple(value) for key, value in reasons.items()},
        out_of_scope_attempts=tuple(out_of_scope),
        pre_epoch_attempts=tuple(before_epoch),
    )


def _per_identity_scope(
    raw: Any, plan: Mapping[str, Any], family: str, decision: datetime
) -> tuple[dict[str, tuple[datetime, ...]], datetime, dict[str, frozenset[date]]]:
    """A per-identity scope, checked: each key is one of the family's plan identities,
    each value its expected times, UTC, ascending, unique, examined and settled; the
    examination bound is no later than the decision (stage 4)."""

    if type(raw) is not IdentityScope or not isinstance(raw.times, Mapping):
        raise CaptureRefused(f"a per-identity {family} scope maps identities to their times")
    through = _utc(raw.examined_through, "examination bound")
    if through > decision:
        raise CaptureRefused(f"a per-identity {family} scope examines no record after its decision")
    planned = {identity_sha256(family, identity) for identity in plan_identities(plan, family)}
    if not isinstance(raw.unsettled, Mapping):
        raise CaptureRefused(f"a per-identity {family} scope's unsettled dates are per identity")
    unsettled: dict[str, frozenset[date]] = {}
    for sha, days in raw.unsettled.items():
        if sha not in planned or any(type(day) is not date for day in days):
            raise CaptureRefused(f"a per-identity {family} scope's unsettled dates are dates of planned identities")
        unsettled[sha] = frozenset(days)
    scope: dict[str, tuple[datetime, ...]] = {}
    for sha, times in raw.times.items():
        if sha not in planned:
            raise CaptureRefused(f"a per-identity {family} scope names an identity the plan does not")
        checked = tuple(_utc(time, "scope time") for time in times)
        if list(checked) != sorted(set(checked)) or any(time > through or time.date() in unsettled.get(sha, ()) for time in checked):
            raise CaptureRefused(f"a per-identity {family} scope's times are not ascending, unique, examined and settled")
        scope[sha] = checked
    return scope, through, unsettled


def _declared(
    record: Mapping[str, Any], resolver: Any, family: str
) -> tuple[dict[str, Any] | None, datetime | None]:
    """The identity and observation time a native record declares, read without replay.

    A record that cannot be read declares nothing; reading never raises (S1R4-3).
    """

    native_sha = record.get("native_record_sha256")
    if not isinstance(native_sha, str):
        return None, None
    try:
        native = resolver.resolve(native_sha)
    except _NATIVE_FAILURES:
        return None, None
    if not isinstance(native, Mapping):
        return None, None
    # stage 4: a record of another family's registered schema declares that family's
    # identity, never this one's, though its fields may coincide (funding and open
    # interest name one venue's instrument alike); its family is its own schema's, as
    # its origin's is. A record of no registered schema is read by its fields.
    schema = native.get("schema_version")
    own_family = NATIVE_SCHEMA_FAMILIES.get(schema) if isinstance(schema, str) else None  # S4R1-8: typed
    if own_family is not None and own_family != family:
        return None, None
    identity: dict[str, Any] | None = {field: native.get(field) for field in IDENTITY_FIELDS[family]}
    if not all(isinstance(value, str) for value in identity.values()):
        identity = None
    value = native.get("observation_time")
    time = value.astimezone(UTC) if isinstance(value, datetime) and value.tzinfo is not None else None
    return identity, time


def _native_origin(
    record: Mapping[str, Any], resolver: Any, plan: Mapping[str, Any]
) -> tuple[str, datetime] | None:
    """The family and grid slot a native record declares for itself, read without replay.

    The family comes from the record's own schema, and its identity must be one of
    that family's plan entries; the slot is its observation time on that family's
    grid. A record that cannot be read, or whose schema R1 does not capture,
    declares no origin; reading never raises (S1R4-3).
    """

    native_sha = record.get("native_record_sha256")
    if not isinstance(native_sha, str):
        return None
    try:
        native = resolver.resolve(native_sha)
        if not isinstance(native, Mapping):
            return None
        own_family = NATIVE_SCHEMA_FAMILIES.get(native.get("schema_version"))
        if own_family is None:
            return None
        identity = {field: native.get(field) for field in IDENTITY_FIELDS[own_family]}
        if identity not in [dict(entry) for entry in plan_identities(plan, own_family)]:
            return None
        value = native.get("observation_time")
        if not isinstance(value, datetime) or value.tzinfo is None:
            return None
        return own_family, EPOCH_GRIDS[own_family][0](value.astimezone(UTC))
    except (*_NATIVE_FAILURES, CaptureRefused):
        return None


def _native_identity_sha(family: str, native: Mapping[str, Any]) -> str | None:
    try:
        return identity_sha256(family, {field: native[field] for field in IDENTITY_FIELDS[family]})
    except KeyError:
        return None


def _key_outcome(
    records: Sequence[Mapping[str, Any]],
    verified: Mapping[str, VerifiedObservation | None],
    cutoff: datetime,
    identity: Mapping[str, str],
    observation_time: datetime,
    malformed: set[str],
) -> str:
    """The first matching rule of the R6-1 outcome table, over the key's attempts.

    Every attempt carrying a native record is judged by its replay, whatever the
    collector labelled it; an attempt without one is judged by its kind.
    """

    matching: list[VerifiedObservation] = []
    contradictory = False
    for record in records:
        if record[DIGEST_FIELD] in malformed:
            contradictory = True  # a malformed committed attempt is integrity evidence (S1R2-3)
            continue
        if record.get("native_record_sha256") is None:
            continue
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
    if any(r.get("kind") == ATTEMPT_ADVERSE for r in records):
        return OUTCOME_ADVERSE
    if any(r.get("kind") == ATTEMPT_FAILURE for r in records):
        return OUTCOME_FAILED
    return OUTCOME_UNATTEMPTED


@D.pinned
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
        "frozen_families": list(FROZEN_FAMILIES),
        "receipt_interval": "PT1H",
        "schedule_kinds": list(SCHEDULE_KINDS),
        "scope_outcomes": list(SCOPE_OUTCOMES),
        "receipt_schema_version": RECEIPT_VERSION,
        "schema_version": CAPTURE_CONTRACT_VERSION,
        "scope_roles": list(SCOPE_ROLES),
        "trust_obligation": TRUST_OBLIGATION,
        "usability_predicates": dict(sorted(USABILITY_PREDICATES.items())),
    }
