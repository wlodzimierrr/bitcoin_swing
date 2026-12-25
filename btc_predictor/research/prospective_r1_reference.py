"""POSTP1-001V2R1 stage 3: the reference interface and each track's price series.

Design references: RR4, R2-5 and Q12, RR6, R3-4 and Q13, R4-3 and Q19, with
V1's ``REFERENCE_IDENTITY_REQUIREMENTS``.

- **The interface (RR4).** A reference role resolves to a frozen identity: the
  role, a registered deterministic builder and its settings. R1 freezes the
  interface and synthetic builders only. An authorized evaluation instance binds
  later, at use, under the reissued governance, and nothing later enters R1.
- **A reference hour** is the builder's function of the provider hours one OHLCV
  census selects at one cutoff, a deterministic function of the persisted raw
  provider observations available then (V1). It passes the providers' observed
  availability through and binds the provider records it used.
- **The engine bar** of an hour is its reference hour built at that hour's own
  hourly decision, its origin (R2-5). It is presented to the Phase-1 engine on
  the close clock (Q42, revising R4-3): ``ingested_at`` is the bar's close, as the
  engine's stop owner requires for a fill's resting stop to cover the next bar.
  The decision itself stays on the receipt clock, five minutes later, and the
  chronology hands each intent to the engine one callback later, so nothing acts
  before its decision. The observed availability stays on the record as
  evidence. A reference hour absent at its origin has no engine bar, ever (RR6).
- **Reference sessions** (``1d``, ``1w``, ``1mo``) originate at the same decisions
  as stage 2's provider sessions. Each is derived once, at its origin, by
  ``build_canonical_market_bars`` over the reference hours built from the hours
  the origin's receipt admits (Q13: raw evidence follows the consuming cutoff),
  with ``data_available_at`` equal to the origin. A later decision reads the
  fixed derivation and never rederives it (RR6, R3-4).
- **No volume.** A reference has no volume of its own: the reference composite
  defines none. Its bars carry ``0``, the owner's non-negative placeholder, and
  no consumer reads it: the Phase-1 engine reads no volume, the level volume is
  Bitstamp's (Q36), and so is SPOT_DOMINANCE's spot side (Q38).
"""

from __future__ import annotations

import copy
import json
from dataclasses import InitVar, dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Mapping, Protocol, Sequence

from btc_predictor.data import ohlcv as _ohlcv
from btc_predictor.data.ohlcv import OhlcvBar
from btc_predictor.research import prospective_integration_corpus as _v1
from btc_predictor.research import prospective_r1_bars as B
from btc_predictor.research import prospective_r1_capture as C

REFERENCE_INTERFACE_VERSION = "PROSPECTIVE_R1_REFERENCE_INTERFACE_V1"
REFERENCE_IDENTITY_VERSION = "PROSPECTIVE_REFERENCE_IDENTITY_V1"
REFERENCE_HOUR_VERSION = "PROSPECTIVE_REFERENCE_HOUR_V1"
REFERENCE_SESSION_DERIVATION_VERSION = "PROSPECTIVE_REFERENCE_SESSION_DERIVATION_V1"
BUILDER_REGISTRY_VERSION = "PROSPECTIVE_REFERENCE_BUILDER_REGISTRY_V1"
BUILDER_CONTRACT_VERSION = "PROSPECTIVE_REFERENCE_BUILDER_CONTRACT_V1"

BUILDER_SINGLE_PROVIDER = "SYNTHETIC_SINGLE_PROVIDER_PASS_THROUGH_V1"

REFERENCE_EXCHANGE = "prospective_reference"
REFERENCE_SYMBOL = "BTC-USD"
REFERENCE_VOLUME = Decimal("0")  # the reference defines no volume; nothing reads it
SOURCE_TIMEFRAME = B.SOURCE_TIMEFRAME
_HOUR = timedelta(hours=1)


class ReferenceRefused(C.CaptureRefused):
    """A reference input or derivation that R1 refuses."""


# ---------------------------------------------------------------------------
# The builder interface and the frozen identity (RR4)
# ---------------------------------------------------------------------------


class ReferenceBuilder(Protocol):
    """A deterministic reference builder: R1 freezes this interface (RR4).

    ``build`` maps the provider hours one census selected at one cutoff to the
    reference hour's ``open``, ``high``, ``low`` and ``close`` (Decimals), the
    ``source_native_sha256s`` it used, and nothing else; or ``None``. R1 checks the
    output: the sources are selected records of that hour, the prices are a valid
    bar, and the observed availability is the latest source's, passed through.
    """

    name: str
    synthetic: bool

    def validate_settings(self, settings: Mapping[str, Any], planned_providers: frozenset[str]) -> None: ...

    def build(self, settings: Mapping[str, Any], hour: datetime, provider_records: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None: ...

    def contract(self) -> dict[str, Any]: ...


@dataclass(frozen=True)
class SingleProviderPassThrough:
    """The synthetic acceptance builder: one planned provider's hour, passed through."""

    name: str = BUILDER_SINGLE_PROVIDER
    synthetic: bool = True

    def validate_settings(self, settings: Mapping[str, Any], planned_providers: frozenset[str]) -> None:
        provider = settings.get("provider")
        if set(settings) != {"provider"} or not isinstance(provider, str) or not provider:
            raise ReferenceRefused("a single-provider reference names exactly one provider")
        if provider not in planned_providers:
            raise ReferenceRefused("a single-provider reference names a provider outside the capture plan")

    def build(self, settings: Mapping[str, Any], hour: datetime, provider_records: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
        matches = [record for record in provider_records if record["provider"] == settings["provider"]]
        if not matches:
            return None
        if len(matches) > 1:
            raise ReferenceRefused("a provider has two selected records for one hour")
        source = matches[0]
        return {
            "close": source["close"],
            "high": source["high"],
            "low": source["low"],
            "open": source["open"],
            "source_native_sha256s": [source[C.DIGEST_FIELD]],
        }

    def contract(self) -> dict[str, Any]:
        return {
            "builder": self.name,
            "rule": "the named planned provider's selected hour, prices passed through; none when it has none",
            "settings": {"provider": "one planned OHLCV provider"},
            "synthetic": self.synthetic,
        }


_REGISTRY_MINT = object()


@dataclass(frozen=True)
class BuilderRegistry:
    """The builders an evaluation may bind, each by its contract's digest (RR4).

    R1 freezes ``SYNTHETIC_REGISTRY``. An authorized registry is supplied at use,
    under the reissued governance; nothing later enters R1. Built only by
    ``builder_registry``.
    """

    _builders: tuple[tuple[str, Any, str], ...]
    _mint: InitVar[object] = None

    def __post_init__(self, _mint: object) -> None:
        if _mint is not _REGISTRY_MINT:
            raise ReferenceRefused("a builder registry comes only from builder_registry")

    def resolve(self, name: str, contract_sha256: str) -> Any:
        for builder_name, builder, digest in self._builders:
            if builder_name == name:
                if digest != contract_sha256:
                    raise ReferenceRefused(f"the identity binds another contract of the builder {name}")
                return builder
        raise ReferenceRefused(f"no builder {name} is registered for this evaluation")

    def contract_sha256(self, name: str) -> str:
        for builder_name, _, digest in self._builders:
            if builder_name == name:
                return digest
        raise ReferenceRefused(f"no builder {name} is registered for this evaluation")

    def as_record(self) -> dict[str, Any]:
        return C._sealed({"builders": {name: digest for name, _, digest in self._builders}, "schema_version": BUILDER_REGISTRY_VERSION})


def builder_registry(builders: Sequence[Any]) -> BuilderRegistry:
    entries = []
    for builder in builders:
        for member in ("validate_settings", "build", "contract"):
            if not callable(getattr(builder, member, None)):
                raise ReferenceRefused("a reference builder implements the frozen interface")
        if not isinstance(builder.name, str) or not builder.name or not isinstance(builder.synthetic, bool):
            raise ReferenceRefused("a reference builder names itself and whether it is synthetic")
        entries.append((builder.name, builder, C._sealed({**builder.contract(), "schema_version": BUILDER_CONTRACT_VERSION})[C.DIGEST_FIELD]))
    names = [entry[0] for entry in entries]
    if not names or len(set(names)) != len(names):
        raise ReferenceRefused("a registry holds each builder once")
    return BuilderRegistry(tuple(sorted(entries, key=lambda entry: entry[0])), _mint=_REGISTRY_MINT)


SYNTHETIC_REGISTRY = builder_registry([SingleProviderPassThrough()])


@dataclass(frozen=True)
class ReferenceIdentity:
    """One role's builder, by name and contract digest, and its settings, frozen and hashed."""

    role: str
    builder: str
    settings_json: str
    builder_contract_sha256: str

    def __post_init__(self) -> None:
        if self.role not in _v1.REFERENCE_ROLES:
            raise ReferenceRefused(f"a reference role is one of {_v1.REFERENCE_ROLES}")
        if not isinstance(self.builder, str) or not self.builder:
            raise ReferenceRefused("a reference identity names its builder")
        digest = self.builder_contract_sha256
        if not isinstance(digest, str) or len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            raise ReferenceRefused("a reference identity binds its builder's contract digest")
        try:
            settings = json.loads(self.settings_json)
        except (TypeError, ValueError) as exc:
            raise ReferenceRefused("reference settings are canonical JSON") from exc
        if not isinstance(settings, dict) or json.dumps(settings, sort_keys=True) != self.settings_json:
            raise ReferenceRefused("reference settings are canonical JSON")

    @property
    def settings(self) -> dict[str, Any]:
        return json.loads(self.settings_json)

    def as_record(self) -> dict[str, Any]:
        return C._sealed(
            {
                "builder": self.builder,
                "builder_contract_sha256": self.builder_contract_sha256,
                "role": self.role,
                "schema_version": REFERENCE_IDENTITY_VERSION,
                "settings": self.settings,
            }
        )

    @property
    def identity_sha256(self) -> str:
        return self.as_record()[C.DIGEST_FIELD]


def synthetic_single_provider(role: str, provider: str) -> ReferenceIdentity:
    """A synthetic reference for acceptance: one planned provider's hour, passed through."""

    return ReferenceIdentity(
        role,
        BUILDER_SINGLE_PROVIDER,
        json.dumps({"provider": provider}, sort_keys=True),
        SYNTHETIC_REGISTRY.contract_sha256(BUILDER_SINGLE_PROVIDER),
    )


@dataclass(frozen=True)
class _Bound:
    identity: ReferenceIdentity
    builder: Any


def _check_identities(
    identities: Sequence[ReferenceIdentity], plan: Mapping[str, Any], registry: BuilderRegistry = None
) -> tuple[_Bound, ...]:
    """Each identity bound to its registered builder, checked against the plan."""

    registry = SYNTHETIC_REGISTRY if registry is None else registry
    if not isinstance(registry, BuilderRegistry):
        raise ReferenceRefused("builders come from a BuilderRegistry")
    identities = tuple(identities)
    if not identities or any(not isinstance(item, ReferenceIdentity) for item in identities):
        raise ReferenceRefused("references are frozen ReferenceIdentity values")
    roles = [item.role for item in identities]
    if len(set(roles)) != len(roles):
        raise ReferenceRefused("each reference role resolves to one identity")
    providers = frozenset(
        item["provider"] for item in C.plan_identities(C.validate_capture_plan(copy.deepcopy(dict(plan))), C.FAMILY_OHLCV)
    )
    bound = []
    for item in identities:
        builder = registry.resolve(item.builder, item.builder_contract_sha256)
        builder.validate_settings(item.settings, providers)
        bound.append(_Bound(item, builder))
    return tuple(sorted(bound, key=lambda entry: entry.identity.role))


# ---------------------------------------------------------------------------
# A reference hour, at one cutoff
# ---------------------------------------------------------------------------


def _price(value: Any, name: str) -> Decimal:
    if not isinstance(value, Decimal) or not value.is_finite() or value <= 0:
        raise ReferenceRefused(f"a reference hour's {name} is a positive finite Decimal")
    return value


def reference_hour_record(
    bound: _Bound, hour: datetime, cutoff: datetime, provider_records: Sequence[Mapping[str, Any]]
) -> dict[str, Any] | None:
    """The sealed reference hour, or ``None`` when the builder has no input.

    R1 checks the builder's output against the interface: its sources are records
    of this hour the census selected, its prices form a valid bar, and its observed
    availability is the latest source's, passed through (RR4).
    """

    built = bound.builder.build(bound.identity.settings, hour, provider_records)
    if built is None:
        return None
    if not isinstance(built, Mapping) or set(built) != {"open", "high", "low", "close", "source_native_sha256s"}:
        raise ReferenceRefused("a reference builder returns exactly its prices and sources")
    by_sha = {record[C.DIGEST_FIELD]: record for record in provider_records}
    sources = built["source_native_sha256s"]
    if not isinstance(sources, list) or not sources or len(set(sources)) != len(sources) or any(sha not in by_sha for sha in sources):
        raise ReferenceRefused("a reference hour cites only selected provider records of its hour")
    prices = {name: _price(built[name], name) for name in ("open", "high", "low", "close")}
    if not prices["low"] <= min(prices["open"], prices["close"]) <= max(prices["open"], prices["close"]) <= prices["high"]:
        raise ReferenceRefused("a reference hour's prices do not form a bar")
    observed = max(by_sha[sha]["available_at"] for sha in sources)
    if observed > cutoff:
        raise ReferenceRefused("a reference hour used a provider hour unavailable at its cutoff")
    return C._sealed(
        {
            **C._jsonable_output({**prices, "observed_available_at": observed}),
            "cutoff": C._iso(cutoff),
            "identity_sha256": bound.identity.identity_sha256,
            "observation_time": C._iso(hour),
            "role": bound.identity.role,
            "schema_version": REFERENCE_HOUR_VERSION,
            "source_native_sha256s": sorted(sources),
        }
    )


@dataclass(frozen=True)
class ReferenceHours:
    """The reference hours of one OHLCV census, per role."""

    census: C.CensusResult
    hours: tuple[datetime, ...]
    by_role: dict[str, dict[datetime, dict[str, Any] | None]]

    @property
    def census_sha256(self) -> str:
        return self.census.as_record()[C.DIGEST_FIELD]


def reference_hours(
    identities: Sequence[ReferenceIdentity],
    *,
    cutoff: datetime,
    first_hour: datetime,
    hour_count: int,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
    registry: BuilderRegistry | None = None,
) -> ReferenceHours:
    """One OHLCV census at ``cutoff``, then each role's builder on every hour.

    A refused census gives every role no hour: nothing is built from a scope the
    certified checks refused.
    """

    bound = _check_identities(identities, plan, registry)
    decision = C._require_decision_instant(cutoff)
    census = B.ohlcv_census(
        plan=plan,
        chain=chain,
        cutoff=decision,
        attempts=attempts,
        resolver=resolver,
        first_hour=first_hour,
        hour_count=hour_count,
    )
    hours = B._requested_hours(decision, first_hour=first_hour, hour_count=hour_count)
    by_hour: dict[datetime, list[dict[str, Any]]] = {}
    if not census.scope.refused:
        for record in census.scope.outputs:
            by_hour.setdefault(record["observation_time"], []).append(record)
    by_role = {
        item.identity.role: {hour: reference_hour_record(item, hour, decision, by_hour.get(hour, [])) for hour in hours}
        for item in bound
    }
    return ReferenceHours(census, hours, by_role)


def _hour_bar(record: Mapping[str, Any], *, ingested_at: datetime) -> OhlcvBar:
    return OhlcvBar(
        timestamp=C._parse(record["observation_time"]),
        exchange=REFERENCE_EXCHANGE,
        symbol=REFERENCE_SYMBOL,
        timeframe=SOURCE_TIMEFRAME,
        open=Decimal(record["open"]),
        high=Decimal(record["high"]),
        low=Decimal(record["low"]),
        close=Decimal(record["close"]),
        volume=REFERENCE_VOLUME,
        provider=record["role"],
        ingested_at=ingested_at,
    )


def reference_source_bar(record: Mapping[str, Any]) -> OhlcvBar:
    """A reference hour as a session constituent, with its observed availability (RR4)."""

    return _hour_bar(record, ingested_at=C._parse(record["observed_available_at"]))


def engine_bar(record: Mapping[str, Any]) -> OhlcvBar:
    """A reference hour fixed at its own hourly decision, presented on the close clock (Q42)."""

    hour = C._parse(record["observation_time"])
    origin = _v1.decision_time_for(hour, _v1.STOP_HOURLY_CADENCE)
    if record["cutoff"] != C._iso(origin):
        raise ReferenceRefused("an engine bar is the reference hour built at its own hourly decision")
    return _hour_bar(record, ingested_at=hour + _HOUR)


# ---------------------------------------------------------------------------
# Engine bars: each hour at its own origin (R2-5), on the close clock (Q42)
# ---------------------------------------------------------------------------


def engine_hour(
    identities: Sequence[ReferenceIdentity],
    *,
    hour: datetime,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
    registry: BuilderRegistry | None = None,
) -> ReferenceHours:
    """The reference hours of one hour, built at that hour's hourly decision."""

    start = C._utc(hour, "hour")
    origin = _v1.decision_time_for(start, _v1.STOP_HOURLY_CADENCE)
    return reference_hours(
        identities,
        cutoff=origin,
        first_hour=start,
        hour_count=1,
        plan=plan,
        chain=chain,
        attempts=attempts,
        resolver=resolver,
        registry=registry,
    )


# ---------------------------------------------------------------------------
# Reference sessions, fixed at their origins (R2-5, RR6, Q19)
# ---------------------------------------------------------------------------


def derive_reference_sessions(
    identities: Sequence[ReferenceIdentity],
    *,
    timeframe: str,
    session_start: datetime,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
    registry: BuilderRegistry | None = None,
) -> dict[str, Any]:
    """One session's reference bars, derived at its origin, sealed.

    The reference hours are built from the census the origin's receipt admits;
    the owner then derives the session per role with ``data_available_at`` equal
    to the origin. A role with any hour missing at the origin has no bar.
    """

    bound = _check_identities(identities, plan, registry)
    hours = B.session_hours(timeframe, session_start)
    origin = B.session_origin(timeframe, session_start)
    built = reference_hours(
        [item.identity for item in bound],
        cutoff=origin,
        first_hour=hours[0],
        hour_count=len(hours),
        plan=plan,
        chain=chain,
        attempts=attempts,
        resolver=resolver,
        registry=registry,
    )
    receipt = chain.receipt_at(origin)
    roles: dict[str, dict[str, Any]] = {}
    for identity in (item.identity for item in bound):
        records = [record for record in built.by_role[identity.role].values() if record is not None]
        derived = _ohlcv.build_canonical_market_bars(
            [reference_source_bar(record) for record in records],
            data_available_at=origin,
            timeframes=(timeframe,),
        )
        bars = [bar for bar in derived if bar.timestamp == hours[0]]
        roles[identity.role] = {
            "bar": C._jsonable_output(bars[0].as_record()) if bars else None,
            "constituent_reference_hour_sha256s": sorted(record[C.DIGEST_FIELD] for record in records),
            "identity_sha256": identity.identity_sha256,
        }
    return C._sealed(
        {
            "census_sha256": built.census_sha256,
            "origin_cutoff": C._iso(origin),
            "receipt_sequence": receipt["sequence"],
            "receipt_sha256": receipt[C.DIGEST_FIELD],
            "roles": dict(sorted(roles.items())),
            "schema_version": REFERENCE_SESSION_DERIVATION_VERSION,
            "scope_outcome": built.census.scope.outcome,
            "scope_reason": built.census.scope.reason,
            "session_definition": _ohlcv.CANONICAL_BTC_MARKET_BAR_SESSION.as_record(),
            "session_start": C._iso(hours[0]),
            "timeframe": timeframe,
        }
    )


def _check_record(record: Any) -> tuple[dict[str, Any], datetime, datetime]:
    sealed = C._check_sealed(copy.deepcopy(record), REFERENCE_SESSION_DERIVATION_VERSION, "reference session derivation")
    try:
        start = C._parse(sealed["session_start"])
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise ReferenceRefused("a reference session derivation does not name its session") from exc
    origin = B.session_origin(sealed.get("timeframe"), start)
    if sealed.get("origin_cutoff") != C._iso(origin):
        raise ReferenceRefused("a reference session derivation was not made at its session's origin")
    return sealed, start, origin


def _check_receipt(sealed: Mapping[str, Any], origin: datetime, chain: C.VerifiedReceiptChain) -> None:
    receipt = chain.receipt_at(origin)
    if (sealed.get("receipt_sha256"), sealed.get("receipt_sequence")) != (receipt[C.DIGEST_FIELD], receipt["sequence"]):
        raise ReferenceRefused("a reference session derivation is not bound to the authorized receipt at its origin")


_MINT = object()


@dataclass(frozen=True)
class BuilderRegistry:
    """The builders an evaluation may bind, each by its contract's digest (RR4).

    R1 freezes ``SYNTHETIC_REGISTRY``. An authorized registry is supplied at use,
    under the reissued governance; nothing later enters R1. Built only by
    ``builder_registry``.
    """

    _builders: tuple[tuple[str, Any, str], ...]
    _mint: InitVar[object] = None

    def __post_init__(self, _mint: object) -> None:
        if _mint is not _REGISTRY_MINT:
            raise ReferenceRefused("a builder registry comes only from builder_registry")

    def resolve(self, name: str, contract_sha256: str) -> Any:
        for builder_name, builder, digest in self._builders:
            if builder_name == name:
                if digest != contract_sha256:
                    raise ReferenceRefused(f"the identity binds another contract of the builder {name}")
                return builder
        raise ReferenceRefused(f"no builder {name} is registered for this evaluation")

    def contract_sha256(self, name: str) -> str:
        for builder_name, _, digest in self._builders:
            if builder_name == name:
                return digest
        raise ReferenceRefused(f"no builder {name} is registered for this evaluation")

    def as_record(self) -> dict[str, Any]:
        return C._sealed({"builders": {name: digest for name, _, digest in self._builders}, "schema_version": BUILDER_REGISTRY_VERSION})


def builder_registry(builders: Sequence[Any]) -> BuilderRegistry:
    entries = []
    for builder in builders:
        for member in ("validate_settings", "build", "contract"):
            if not callable(getattr(builder, member, None)):
                raise ReferenceRefused("a reference builder implements the frozen interface")
        if not isinstance(builder.name, str) or not builder.name or not isinstance(builder.synthetic, bool):
            raise ReferenceRefused("a reference builder names itself and whether it is synthetic")
        entries.append((builder.name, builder, C._sealed({**builder.contract(), "schema_version": BUILDER_CONTRACT_VERSION})[C.DIGEST_FIELD]))
    names = [entry[0] for entry in entries]
    if not names or len(set(names)) != len(names):
        raise ReferenceRefused("a registry holds each builder once")
    return BuilderRegistry(tuple(sorted(entries, key=lambda entry: entry[0])), _mint=_REGISTRY_MINT)


SYNTHETIC_REGISTRY = builder_registry([SingleProviderPassThrough()])


@dataclass(frozen=True)
class ReferenceIdentity:
    """One role's builder, by name and contract digest, and its settings, frozen and hashed."""

    role: str
    builder: str
    settings_json: str
    builder_contract_sha256: str

    def __post_init__(self) -> None:
        if self.role not in _v1.REFERENCE_ROLES:
            raise ReferenceRefused(f"a reference role is one of {_v1.REFERENCE_ROLES}")
        if not isinstance(self.builder, str) or not self.builder:
            raise ReferenceRefused("a reference identity names its builder")
        digest = self.builder_contract_sha256
        if not isinstance(digest, str) or len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            raise ReferenceRefused("a reference identity binds its builder's contract digest")
        try:
            settings = json.loads(self.settings_json)
        except (TypeError, ValueError) as exc:
            raise ReferenceRefused("reference settings are canonical JSON") from exc
        if not isinstance(settings, dict) or json.dumps(settings, sort_keys=True) != self.settings_json:
            raise ReferenceRefused("reference settings are canonical JSON")

    @property
    def settings(self) -> dict[str, Any]:
        return json.loads(self.settings_json)

    def as_record(self) -> dict[str, Any]:
        return C._sealed(
            {
                "builder": self.builder,
                "builder_contract_sha256": self.builder_contract_sha256,
                "role": self.role,
                "schema_version": REFERENCE_IDENTITY_VERSION,
                "settings": self.settings,
            }
        )

    @property
    def identity_sha256(self) -> str:
        return self.as_record()[C.DIGEST_FIELD]


def synthetic_single_provider(role: str, provider: str) -> ReferenceIdentity:
    """A synthetic reference for acceptance: one planned provider's hour, passed through."""

    return ReferenceIdentity(
        role,
        BUILDER_SINGLE_PROVIDER,
        json.dumps({"provider": provider}, sort_keys=True),
        SYNTHETIC_REGISTRY.contract_sha256(BUILDER_SINGLE_PROVIDER),
    )


@dataclass(frozen=True)
class _Bound:
    identity: ReferenceIdentity
    builder: Any


def _check_identities(
    identities: Sequence[ReferenceIdentity], plan: Mapping[str, Any], registry: BuilderRegistry = None
) -> tuple[_Bound, ...]:
    """Each identity bound to its registered builder, checked against the plan."""

    registry = SYNTHETIC_REGISTRY if registry is None else registry
    if not isinstance(registry, BuilderRegistry):
        raise ReferenceRefused("builders come from a BuilderRegistry")
    identities = tuple(identities)
    if not identities or any(not isinstance(item, ReferenceIdentity) for item in identities):
        raise ReferenceRefused("references are frozen ReferenceIdentity values")
    roles = [item.role for item in identities]
    if len(set(roles)) != len(roles):
        raise ReferenceRefused("each reference role resolves to one identity")
    providers = frozenset(
        item["provider"] for item in C.plan_identities(C.validate_capture_plan(copy.deepcopy(dict(plan))), C.FAMILY_OHLCV)
    )
    bound = []
    for item in identities:
        builder = registry.resolve(item.builder, item.builder_contract_sha256)
        builder.validate_settings(item.settings, providers)
        bound.append(_Bound(item, builder))
    return tuple(sorted(bound, key=lambda entry: entry.identity.role))


# ---------------------------------------------------------------------------
# A reference hour, at one cutoff
# ---------------------------------------------------------------------------


def _price(value: Any, name: str) -> Decimal:
    if not isinstance(value, Decimal) or not value.is_finite() or value <= 0:
        raise ReferenceRefused(f"a reference hour's {name} is a positive finite Decimal")
    return value


def reference_hour_record(
    bound: _Bound, hour: datetime, cutoff: datetime, provider_records: Sequence[Mapping[str, Any]]
) -> dict[str, Any] | None:
    """The sealed reference hour, or ``None`` when the builder has no input.

    R1 checks the builder's output against the interface: its sources are records
    of this hour the census selected, its prices form a valid bar, and its observed
    availability is the latest source's, passed through (RR4).
    """

    built = bound.builder.build(bound.identity.settings, hour, provider_records)
    if built is None:
        return None
    if not isinstance(built, Mapping) or set(built) != {"open", "high", "low", "close", "source_native_sha256s"}:
        raise ReferenceRefused("a reference builder returns exactly its prices and sources")
    by_sha = {record[C.DIGEST_FIELD]: record for record in provider_records}
    sources = built["source_native_sha256s"]
    if not isinstance(sources, list) or not sources or len(set(sources)) != len(sources) or any(sha not in by_sha for sha in sources):
        raise ReferenceRefused("a reference hour cites only selected provider records of its hour")
    prices = {name: _price(built[name], name) for name in ("open", "high", "low", "close")}
    if not prices["low"] <= min(prices["open"], prices["close"]) <= max(prices["open"], prices["close"]) <= prices["high"]:
        raise ReferenceRefused("a reference hour's prices do not form a bar")
    observed = max(by_sha[sha]["available_at"] for sha in sources)
    if observed > cutoff:
        raise ReferenceRefused("a reference hour used a provider hour unavailable at its cutoff")
    return C._sealed(
        {
            **C._jsonable_output({**prices, "observed_available_at": observed}),
            "cutoff": C._iso(cutoff),
            "identity_sha256": bound.identity.identity_sha256,
            "observation_time": C._iso(hour),
            "role": bound.identity.role,
            "schema_version": REFERENCE_HOUR_VERSION,
            "source_native_sha256s": sorted(sources),
        }
    )


@dataclass(frozen=True)
class ReferenceHours:
    """The reference hours of one OHLCV census, per role."""

    census: C.CensusResult
    hours: tuple[datetime, ...]
    by_role: dict[str, dict[datetime, dict[str, Any] | None]]

    @property
    def census_sha256(self) -> str:
        return self.census.as_record()[C.DIGEST_FIELD]


def reference_hours(
    identities: Sequence[ReferenceIdentity],
    *,
    cutoff: datetime,
    first_hour: datetime,
    hour_count: int,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
    registry: BuilderRegistry | None = None,
) -> ReferenceHours:
    """One OHLCV census at ``cutoff``, then each role's builder on every hour.

    A refused census gives every role no hour: nothing is built from a scope the
    certified checks refused.
    """

    bound = _check_identities(identities, plan, registry)
    decision = C._require_decision_instant(cutoff)
    census = B.ohlcv_census(
        plan=plan,
        chain=chain,
        cutoff=decision,
        attempts=attempts,
        resolver=resolver,
        first_hour=first_hour,
        hour_count=hour_count,
    )
    hours = B._requested_hours(decision, first_hour=first_hour, hour_count=hour_count)
    by_hour: dict[datetime, list[dict[str, Any]]] = {}
    if not census.scope.refused:
        for record in census.scope.outputs:
            by_hour.setdefault(record["observation_time"], []).append(record)
    by_role = {
        item.identity.role: {hour: reference_hour_record(item, hour, decision, by_hour.get(hour, [])) for hour in hours}
        for item in bound
    }
    return ReferenceHours(census, hours, by_role)


def _hour_bar(record: Mapping[str, Any], *, ingested_at: datetime) -> OhlcvBar:
    return OhlcvBar(
        timestamp=C._parse(record["observation_time"]),
        exchange=REFERENCE_EXCHANGE,
        symbol=REFERENCE_SYMBOL,
        timeframe=SOURCE_TIMEFRAME,
        open=Decimal(record["open"]),
        high=Decimal(record["high"]),
        low=Decimal(record["low"]),
        close=Decimal(record["close"]),
        volume=REFERENCE_VOLUME,
        provider=record["role"],
        ingested_at=ingested_at,
    )


def reference_source_bar(record: Mapping[str, Any]) -> OhlcvBar:
    """A reference hour as a session constituent, with its observed availability (RR4)."""

    return _hour_bar(record, ingested_at=C._parse(record["observed_available_at"]))


def engine_bar(record: Mapping[str, Any]) -> OhlcvBar:
    """A reference hour fixed at its own hourly decision, presented on the close clock (Q42)."""

    hour = C._parse(record["observation_time"])
    origin = _v1.decision_time_for(hour, _v1.STOP_HOURLY_CADENCE)
    if record["cutoff"] != C._iso(origin):
        raise ReferenceRefused("an engine bar is the reference hour built at its own hourly decision")
    return _hour_bar(record, ingested_at=hour + _HOUR)


# ---------------------------------------------------------------------------
# Engine bars: each hour at its own origin (R2-5), on the close clock (Q42)
# ---------------------------------------------------------------------------


def engine_hour(
    identities: Sequence[ReferenceIdentity],
    *,
    hour: datetime,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
    registry: BuilderRegistry | None = None,
) -> ReferenceHours:
    """The reference hours of one hour, built at that hour's hourly decision."""

    start = C._utc(hour, "hour")
    origin = _v1.decision_time_for(start, _v1.STOP_HOURLY_CADENCE)
    return reference_hours(
        identities,
        cutoff=origin,
        first_hour=start,
        hour_count=1,
        plan=plan,
        chain=chain,
        attempts=attempts,
        resolver=resolver,
        registry=registry,
    )


# ---------------------------------------------------------------------------
# Reference sessions, fixed at their origins (R2-5, RR6, Q19)
# ---------------------------------------------------------------------------


def derive_reference_sessions(
    identities: Sequence[ReferenceIdentity],
    *,
    timeframe: str,
    session_start: datetime,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
    registry: BuilderRegistry | None = None,
) -> dict[str, Any]:
    """One session's reference bars, derived at its origin, sealed.

    The reference hours are built from the census the origin's receipt admits;
    the owner then derives the session per role with ``data_available_at`` equal
    to the origin. A role with any hour missing at the origin has no bar.
    """

    bound = _check_identities(identities, plan, registry)
    hours = B.session_hours(timeframe, session_start)
    origin = B.session_origin(timeframe, session_start)
    built = reference_hours(
        [item.identity for item in bound],
        cutoff=origin,
        first_hour=hours[0],
        hour_count=len(hours),
        plan=plan,
        chain=chain,
        attempts=attempts,
        resolver=resolver,
        registry=registry,
    )
    receipt = chain.receipt_at(origin)
    roles: dict[str, dict[str, Any]] = {}
    for identity in (item.identity for item in bound):
        records = [record for record in built.by_role[identity.role].values() if record is not None]
        derived = _ohlcv.build_canonical_market_bars(
            [reference_source_bar(record) for record in records],
            data_available_at=origin,
            timeframes=(timeframe,),
        )
        bars = [bar for bar in derived if bar.timestamp == hours[0]]
        roles[identity.role] = {
            "bar": C._jsonable_output(bars[0].as_record()) if bars else None,
            "constituent_reference_hour_sha256s": sorted(record[C.DIGEST_FIELD] for record in records),
            "identity_sha256": identity.identity_sha256,
        }
    return C._sealed(
        {
            "census_sha256": built.census_sha256,
            "origin_cutoff": C._iso(origin),
            "receipt_sequence": receipt["sequence"],
            "receipt_sha256": receipt[C.DIGEST_FIELD],
            "roles": dict(sorted(roles.items())),
            "schema_version": REFERENCE_SESSION_DERIVATION_VERSION,
            "scope_outcome": built.census.scope.outcome,
            "scope_reason": built.census.scope.reason,
            "session_definition": _ohlcv.CANONICAL_BTC_MARKET_BAR_SESSION.as_record(),
            "session_start": C._iso(hours[0]),
            "timeframe": timeframe,
        }
    )


def _check_record(record: Any) -> tuple[dict[str, Any], datetime, datetime]:
    sealed = C._check_sealed(copy.deepcopy(record), REFERENCE_SESSION_DERIVATION_VERSION, "reference session derivation")
    try:
        start = C._parse(sealed["session_start"])
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise ReferenceRefused("a reference session derivation does not name its session") from exc
    origin = B.session_origin(sealed.get("timeframe"), start)
    if sealed.get("origin_cutoff") != C._iso(origin):
        raise ReferenceRefused("a reference session derivation was not made at its session's origin")
    return sealed, start, origin


def _check_receipt(sealed: Mapping[str, Any], origin: datetime, chain: C.VerifiedReceiptChain) -> None:
    receipt = chain.receipt_at(origin)
    if (sealed.get("receipt_sha256"), sealed.get("receipt_sequence")) != (receipt[C.DIGEST_FIELD], receipt["sequence"]):
        raise ReferenceRefused("a reference session derivation is not bound to the authorized receipt at its origin")


def verify_reference_session_derivation(
    record: Mapping[str, Any],
    identities: Sequence[ReferenceIdentity],
    *,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
    registry: BuilderRegistry | None = None,
) -> dict[str, Any]:
    """Replay: re-derived at its own origin, for exactly these identities."""

    sealed, start, origin = _check_record(record)
    _check_receipt(sealed, origin, chain)
    derived = derive_reference_sessions(
        identities,
        timeframe=sealed["timeframe"],
        session_start=start,
        plan=plan,
        chain=chain,
        attempts=attempts,
        resolver=resolver,
        registry=registry,
    )
    if derived != sealed:
        raise ReferenceRefused("a reference session derivation does not reproduce at its origin")
    return derived


_MINT = object()  # held by fix_reference_sessions alone


@dataclass(frozen=True)
class FixedReferenceSessions:
    """Reference session derivations, each verified once at its own origin (RR6).

    Built only by ``fix_reference_sessions``; a direct construction or a
    ``dataclasses.replace`` copy refuses.
    """

    timeframe: str
    identity_sha256s: tuple[str, ...]
    _records_json: tuple[str, ...]
    _mint: InitVar[object] = None

    def __post_init__(self, _mint: object) -> None:
        if _mint is not _MINT:
            raise ReferenceRefused("fixed reference sessions come only from fix_reference_sessions")

    @property
    def records(self) -> tuple[dict[str, Any], ...]:
        return tuple(json.loads(text) for text in self._records_json)


def fix_reference_sessions(
    derivations: Sequence[Mapping[str, Any]],
    identities: Sequence[ReferenceIdentity],
    *,
    timeframe: str,
    plan: Mapping[str, Any],
    chain: C.VerifiedReceiptChain,
    attempts: Mapping[str, Mapping[str, Any]],
    resolver: Any,
    registry: BuilderRegistry | None = None,
) -> FixedReferenceSessions:
    if timeframe not in B.SESSION_TIMEFRAMES:
        raise ReferenceRefused(f"a canonical session has one of the timeframes {B.SESSION_TIMEFRAMES}")
    checked = [item.identity for item in _check_identities(identities, plan, registry)]
    by_start: dict[datetime, dict[str, Any]] = {}
    for record in derivations:
        verified = verify_reference_session_derivation(
            record, checked, plan=plan, chain=chain, attempts=attempts, resolver=resolver, registry=registry
        )
        if verified["timeframe"] != timeframe:
            raise ReferenceRefused(f"a {verified['timeframe']} derivation was offered as {timeframe}")
        start = C._parse(verified["session_start"])
        if start in by_start:
            raise ReferenceRefused(f"the {timeframe} reference session {C._iso(start)} is derived twice")
        by_start[start] = verified
    return FixedReferenceSessions(
        timeframe,
        tuple(identity.identity_sha256 for identity in checked),
        tuple(json.dumps(by_start[start], sort_keys=True) for start in sorted(by_start)),
        _mint=_MINT,
    )


def read_fixed_reference_sessions(
    fixed: FixedReferenceSessions,
    *,
    decision_time: datetime,
    chain: C.VerifiedReceiptChain,
) -> tuple[dict[str, Any], ...]:
    """The fixed derivations a decision reads, oldest first (RR6, S2-4, Q33's rule).

    The consuming decision must hold its own receipt. A later session is never
    visible. Every session derivable from the genesis through the decision must be
    present, so an omission refuses and never shortens a lookback.
    """

    if not isinstance(fixed, FixedReferenceSessions):
        raise ReferenceRefused("fixed reference sessions come only from fix_reference_sessions")
    decision = C._require_decision_instant(decision_time)
    chain.receipt_at(decision)
    visible: list[dict[str, Any]] = []
    for record in fixed.records:
        sealed, _, origin = _check_record(record)
        if sealed["timeframe"] != fixed.timeframe:
            raise ReferenceRefused(f"a {sealed['timeframe']} derivation is held as {fixed.timeframe}")
        if sorted(item["identity_sha256"] for item in sealed["roles"].values()) != sorted(fixed.identity_sha256s):
            raise ReferenceRefused("a reference session derivation names other identities")
        if origin > decision:
            continue
        _check_receipt(sealed, origin, chain)
        visible.append(sealed)
    present = {sealed["session_start"] for sealed in visible}
    start = _ohlcv._bucket_start(chain.genesis_cutoff - _v1.DECISION_DELAY - _HOUR, fixed.timeframe)
    while B.session_origin(fixed.timeframe, start) <= decision:
        if C._iso(start) not in present:
            raise ReferenceRefused(f"the fixed {fixed.timeframe} reference sessions omit {C._iso(start)}")
        start = _ohlcv.next_bar_timestamp(start, fixed.timeframe)
    return tuple(visible)


def session_bars(records: Sequence[Mapping[str, Any]], identity: ReferenceIdentity) -> tuple[OhlcvBar, ...]:
    """One identity's fixed session bars, oldest first; a session absent at its origin
    stays absent. Each record must have been derived for exactly this identity (S3-3)."""

    if not isinstance(identity, ReferenceIdentity):
        raise ReferenceRefused("session bars are read for a ReferenceIdentity")
    bars = []
    for record in records:
        entry = record["roles"].get(identity.role)
        if entry is None or entry["identity_sha256"] != identity.identity_sha256:
            raise ReferenceRefused(f"a fixed session was derived for another {identity.role} reference")
        bar = entry["bar"]
        if bar is None:
            continue
        bars.append(
            OhlcvBar(
                timestamp=C._parse(bar["timestamp"]),
                exchange=bar["exchange"],
                symbol=bar["symbol"],
                timeframe=bar["timeframe"],
                open=Decimal(bar["open"]),
                high=Decimal(bar["high"]),
                low=Decimal(bar["low"]),
                close=Decimal(bar["close"]),
                volume=Decimal(bar["volume"]),
                provider=bar["provider"],
                ingested_at=C._parse(bar["ingested_at"]),
            )
        )
    return tuple(bars)


def reference_contract() -> dict[str, Any]:
    return C._sealed(
        {
            "builder_interface": "build(settings, hour, provider records) -> open, high, low, close and the "
            "cited selected source records, or none; R1 checks the sources, the bar and the observed availability "
            "(the latest cited source's), passed through",
            "builder_registry": SYNTHETIC_REGISTRY.as_record(),
            "engine_bar_rule": "the reference hour built at the hour's own hourly decision (its origin), "
            "presented to the engine ingested at its close (Q42); absent at its origin, absent forever",
            "reference_exchange": REFERENCE_EXCHANGE,
            "reference_identity_requirements": list(_v1.REFERENCE_IDENTITY_REQUIREMENTS),
            "reference_roles": list(_v1.REFERENCE_ROLES),
            "reference_symbol": REFERENCE_SYMBOL,
            "reference_volume": str(REFERENCE_VOLUME),
            "reference_volume_rule": "the reference defines no volume; no consumer reads it (the engine reads "
            "none, level volume is Bitstamp's under Q36, SPOT_DOMINANCE's spot side is Bitstamp's under Q38)",
            "schema_version": REFERENCE_INTERFACE_VERSION,
            "session_rule": "derived once at the session's origin from the reference hours its receipt "
            "admits, by build_canonical_market_bars with data_available_at equal to the origin; never rederived",
            "authorized_builders": "bind at use through their own registry, under the reissued governance",
        }
    )
