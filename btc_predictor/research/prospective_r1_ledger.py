"""POSTP1-001V2R1 stage 1: the closure-table release ledger.

`CLOSURE_TABLE_RELEASE_LEDGER_V1` and `CLOSURE_TABLE_SUCCESSOR_RULE_V1` implement
owner rulings Q18, Q22 and Q26 and the design's R4-4, R5-4, R6-4, R6-5 and R7-1
corrections:

- The ledger is append-only. Its genesis entry is `US_EQUITY_MARKET_CLOSURE_TABLE_V2`
  (POSTP1-001V2A-T2), whose exact-hash review passed on 2026-12-19.
- A release is admissible only with a review record of its own EPIC X ticket,
  verdict PASS, bound to that exact table and release payload, and supplied
  through the authorized record set.
- Digests are made in dependency order (R7-1): the release payload is hashed
  first, the review record binds the payload digest and the table digest, and
  the ledger entry binds the payload and the review record's digest.
- An EXTENSION reproduces the rows of its epoch's baseline and of the earlier
  extensions in that epoch. An AMENDMENT names the version it supersedes and
  opens a new epoch, whose baseline it becomes (Q26).
- Each capture receipt binds the ledger head current at its cutoff. A later
  receipt's head must extend the earlier one's entry list as a prefix, so a
  later release never changes an earlier choice or refusal.
- A decision takes, within its epoch's chain as bound in its receipt, the
  earliest admissible version whose coverage contains every date it consults.
  Otherwise it refuses beyond coverage and never infers an open day.

Ledger admission compares **frozen rows**, never closure dates alone (S1-5):
an extension must reproduce every earlier row exactly, venue-disagreement rows
and closure types included. Rows reach it through an authenticated
``rows(definition_sha256, start, end)`` lookup; for the genesis that is the
closure table V2's own hash-verifying loader. Decision-time closure lookup,
which refuses a range containing a disagreement, is a separate interface.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any

from btc_predictor.research import prospective_source_integrity as _source_integrity
from btc_predictor.research import us_equity_market_closures_v2 as _t2
from btc_predictor.research import prospective_r1_drift as D

LEDGER_VERSION = "CLOSURE_TABLE_RELEASE_LEDGER_V1"
SUCCESSOR_RULE_VERSION = "CLOSURE_TABLE_SUCCESSOR_RULE_V1"
RELEASE_PAYLOAD_VERSION = "CLOSURE_TABLE_RELEASE_PAYLOAD_V1"
REVIEW_RECORD_VERSION = "CLOSURE_TABLE_RELEASE_REVIEW_RECORD_V1"
LEDGER_ENTRY_VERSION = "CLOSURE_TABLE_RELEASE_LEDGER_ENTRY_V1"
LEDGER_HEAD_VERSION = "CLOSURE_TABLE_RELEASE_LEDGER_HEAD_V1"

KIND_GENESIS = "GENESIS"
KIND_EXTENSION = "EXTENSION"
KIND_AMENDMENT = "AMENDMENT"
RELEASE_KINDS = (KIND_AMENDMENT, KIND_EXTENSION, KIND_GENESIS)

VERDICT_PASS = "PASS"
VERDICT_FAIL = "FAIL"
REVIEW_VERDICTS = (VERDICT_FAIL, VERDICT_PASS)

GENESIS_EPOCH = "EPOCH_0"

# The genesis release: the closure table V2, frozen by POSTP1-001V2A-T2 and
# reviewed by POSTP1-002V2A-T2 (re-review 2 PASS WITH NON-BLOCKING FINDINGS at
# this definition, its test-only findings fixed and a focused check PASS).
GENESIS_VERSION_ID = _t2.TABLE_VERSION
GENESIS_DEFINITION_SHA256 = (
    "070ad1d89e392e9cb0f19fcd5b27b37ca1d4f52c55f4a73d85e26f54848b5e5a"
)
GENESIS_COVERAGE_START = date(2023, 1, 1)
GENESIS_COVERAGE_END = date(2027, 12, 31)
GENESIS_REVIEW_TICKET = "POSTP1-002V2A-T2"
GENESIS_REVIEW_DATE = "2026-12-19"
GENESIS_REVIEW_SESSION = "01a28e54-b13d-7d53-ba08-96fb4e8badaa"

DIGEST_FIELD = "record_sha256"


class LedgerRefused(ValueError):
    """The ledger, a release, or a receipt's ledger head cannot be admitted."""


class BeyondCoverage(LedgerRefused):
    """No admissible version in the decision's epoch covers the consulted dates."""


def _digest(payload: Mapping[str, Any]) -> str:
    return _source_integrity.digest(payload)


def _sealed(payload: Mapping[str, Any]) -> dict[str, Any]:
    body = {key: value for key, value in payload.items() if key != DIGEST_FIELD}
    return {**body, DIGEST_FIELD: _digest(body)}


def _check_sealed(record: Mapping[str, Any], version: str, what: str) -> dict[str, Any]:
    if not isinstance(record, Mapping):
        raise LedgerRefused(f"{what} is not a record")
    body = {key: value for key, value in record.items() if key != DIGEST_FIELD}
    if record.get(DIGEST_FIELD) != _digest(body):
        raise LedgerRefused(f"{what} does not reproduce its digest")
    if body.get("schema_version") != version:
        raise LedgerRefused(f"{what} has the wrong schema version")
    return dict(record)


def _iso(value: date) -> str:
    if type(value) is not date:
        raise LedgerRefused("coverage bounds must be datetime.date values")
    return value.isoformat()


# ---------------------------------------------------------------------------
# Construction, in dependency order (R7-1)
# ---------------------------------------------------------------------------


@D.pinned
def release_payload(
    *,
    version_id: str,
    predecessor_version_id: str | None,
    definition_sha256: str,
    coverage_start: date,
    coverage_end: date,
    kind: str,
    epoch: str,
    supersedes_version_id: str | None = None,
) -> dict[str, Any]:
    """The canonical release payload, hashed before any review."""

    if kind not in RELEASE_KINDS:
        raise LedgerRefused(f"unknown release kind {kind!r}")
    if (kind == KIND_AMENDMENT) != (supersedes_version_id is not None):
        raise LedgerRefused("only an AMENDMENT names the version it supersedes")
    if coverage_start > coverage_end:
        raise LedgerRefused("release coverage is inverted")
    return _sealed(
        {
            "coverage_end": _iso(coverage_end),
            "coverage_start": _iso(coverage_start),
            "definition_sha256": definition_sha256,
            "epoch": epoch,
            "kind": kind,
            "predecessor_version_id": predecessor_version_id,
            "schema_version": RELEASE_PAYLOAD_VERSION,
            "supersedes_version_id": supersedes_version_id,
            "version_id": version_id,
        }
    )


@D.pinned
def review_record(
    *,
    payload: Mapping[str, Any],
    verdict: str,
    ticket: str,
    review_date: str,
    review_session: str,
) -> dict[str, Any]:
    """A review record binds the payload digest and the table's definition digest.

    It does not hold the ledger entry's digest, so no hash cycle forms.
    """

    sealed = _check_sealed(payload, RELEASE_PAYLOAD_VERSION, "release payload")
    if verdict not in REVIEW_VERDICTS:
        raise LedgerRefused(f"unknown review verdict {verdict!r}")
    return _sealed(
        {
            "definition_sha256": sealed["definition_sha256"],
            "release_payload_sha256": sealed[DIGEST_FIELD],
            "review_date": review_date,
            "review_session": review_session,
            "schema_version": REVIEW_RECORD_VERSION,
            "ticket": ticket,
            "verdict": verdict,
        }
    )


@D.pinned
def ledger_entry(
    *, sequence: int, payload: Mapping[str, Any], review: Mapping[str, Any]
) -> dict[str, Any]:
    """The ledger entry binds the payload and the review record's digest, last."""

    sealed_payload = _check_sealed(payload, RELEASE_PAYLOAD_VERSION, "release payload")
    sealed_review = _check_sealed(review, REVIEW_RECORD_VERSION, "review record")
    if type(sequence) is not int or sequence < 0:
        raise LedgerRefused("ledger sequence must be a non-negative integer")
    return _sealed(
        {
            "payload": sealed_payload,
            "review_record_sha256": sealed_review[DIGEST_FIELD],
            "schema_version": LEDGER_ENTRY_VERSION,
            "sequence": sequence,
        }
    )


@D.pinned
def ledger_head(entries: Sequence[Mapping[str, Any]]) -> str:
    """The head digest of an ordered entry list (the genesis entry first)."""

    if not entries:
        raise LedgerRefused("a ledger head needs at least the genesis entry")
    return _digest(
        {
            "entry_sha256s": [entry[DIGEST_FIELD] for entry in entries],
            "schema_version": LEDGER_HEAD_VERSION,
        }
    )


@D.pinned
def genesis_release() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """The frozen genesis (payload, review record, entry) for the closure table V2."""

    payload = release_payload(
        version_id=GENESIS_VERSION_ID,
        predecessor_version_id=None,
        definition_sha256=GENESIS_DEFINITION_SHA256,
        coverage_start=GENESIS_COVERAGE_START,
        coverage_end=GENESIS_COVERAGE_END,
        kind=KIND_GENESIS,
        epoch=GENESIS_EPOCH,
    )
    review = review_record(
        payload=payload,
        verdict=VERDICT_PASS,
        ticket=GENESIS_REVIEW_TICKET,
        review_date=GENESIS_REVIEW_DATE,
        review_session=GENESIS_REVIEW_SESSION,
    )
    return payload, review, ledger_entry(sequence=0, payload=payload, review=review)


# ---------------------------------------------------------------------------
# Verification
# ---------------------------------------------------------------------------


RowLookup = Callable[[str, date, date], tuple[Mapping[str, Any], ...]]


@D.pinned
def genesis_rows(definition_sha256: str, start: date, end: date) -> tuple[dict[str, Any], ...]:
    """The closure table V2's frozen rows in [start, end], verified by its own loader."""

    if definition_sha256 != GENESIS_DEFINITION_SHA256:
        raise LedgerRefused(f"no authenticated rows for {definition_sha256}")
    table = _t2._verified_table()  # re-verifies every frozen byte and anchor
    return tuple(
        dict(row) for row in table["rows"] if start <= date.fromisoformat(row["date"]) <= end
    )


def _rows_fingerprint(rows: Sequence[Mapping[str, Any]]) -> str:
    return _source_integrity.digest(sorted((dict(row) for row in rows), key=lambda row: row["date"]))


@dataclass(frozen=True)
class Release:
    sequence: int
    version_id: str
    definition_sha256: str
    coverage_start: date
    coverage_end: date
    kind: str
    epoch: str
    supersedes_version_id: str | None
    entry_sha256: str


@dataclass(frozen=True)
class VerifiedLedger:
    releases: tuple[Release, ...]
    heads: tuple[str, ...]  # heads[n] is the head of entries[0..n]

    @D.pinned
    def prefix_length(self, head: str) -> int:
        try:
            return self.heads.index(head) + 1
        except ValueError as exc:
            raise LedgerRefused(f"ledger head {head} is not a prefix of the ledger") from exc


@D.pinned
def verify_ledger(
    entries: Sequence[Mapping[str, Any]],
    *,
    review_records: Mapping[str, Mapping[str, Any]],
    authorized_review_sha256s: frozenset[str],
    rows: RowLookup,
) -> VerifiedLedger:
    """Verify every entry's admission, epoch and continuity, in sequence order."""

    if not entries:
        raise LedgerRefused("the ledger is empty")
    genesis_entry = genesis_release()[2]
    if dict(entries[0]) != genesis_entry:
        raise LedgerRefused("the ledger's first entry is not the closure table V2 genesis")
    releases: list[Release] = []
    heads: list[str] = []
    epochs_seen: dict[str, list[Release]] = {}
    for index, raw in enumerate(entries):
        entry = _check_sealed(raw, LEDGER_ENTRY_VERSION, f"ledger entry {index}")
        if entry["sequence"] != index:
            raise LedgerRefused(f"ledger entry {index} carries sequence {entry['sequence']}")
        payload = _check_sealed(entry["payload"], RELEASE_PAYLOAD_VERSION, f"payload {index}")
        review_sha = entry["review_record_sha256"]
        if review_sha not in authorized_review_sha256s:
            raise LedgerRefused(f"entry {index}'s review record is not an authorized EPIC X record")
        review = _check_sealed(
            review_records.get(review_sha, {}), REVIEW_RECORD_VERSION, f"review record {index}"
        )
        if review[DIGEST_FIELD] != review_sha:
            raise LedgerRefused(f"entry {index}'s review record does not match its digest")
        if review["verdict"] != VERDICT_PASS:
            raise LedgerRefused(f"entry {index}'s review verdict is {review['verdict']}, not PASS")
        if review["release_payload_sha256"] != payload[DIGEST_FIELD]:
            raise LedgerRefused(f"entry {index}'s review binds a different release payload")
        if review["definition_sha256"] != payload["definition_sha256"]:
            raise LedgerRefused(f"entry {index}'s review binds a different table")
        release = Release(
            sequence=index,
            version_id=payload["version_id"],
            definition_sha256=payload["definition_sha256"],
            coverage_start=date.fromisoformat(payload["coverage_start"]),
            coverage_end=date.fromisoformat(payload["coverage_end"]),
            kind=payload["kind"],
            epoch=payload["epoch"],
            supersedes_version_id=payload["supersedes_version_id"],
            entry_sha256=entry[DIGEST_FIELD],
        )
        if any(prior.version_id == release.version_id for prior in releases):
            raise LedgerRefused(f"version {release.version_id} is released twice")
        if index == 0:
            epochs_seen[GENESIS_EPOCH] = [release]
        elif release.kind == KIND_EXTENSION:
            chain = epochs_seen.get(release.epoch)
            if not chain:
                raise LedgerRefused(f"extension {release.version_id} names an unopened epoch")
            if payload["predecessor_version_id"] != chain[-1].version_id:
                raise LedgerRefused(
                    f"extension {release.version_id} does not follow its epoch's last version"
                )
            for earlier in chain:
                start, end = earlier.coverage_start, earlier.coverage_end
                if not (release.coverage_start <= start and end <= release.coverage_end):
                    raise LedgerRefused(
                        f"extension {release.version_id} does not cover {earlier.version_id}'s coverage"
                    )
                if _rows_fingerprint(rows(release.definition_sha256, start, end)) != _rows_fingerprint(
                    rows(earlier.definition_sha256, start, end)
                ):
                    raise LedgerRefused(
                        f"extension {release.version_id} does not reproduce {earlier.version_id}'s rows"
                    )
            chain.append(release)
        elif release.kind == KIND_AMENDMENT:
            if release.epoch in epochs_seen:
                raise LedgerRefused(f"amendment {release.version_id} reuses epoch {release.epoch}")
            superseded = [r for r in releases if r.version_id == release.supersedes_version_id]
            if not superseded:
                raise LedgerRefused(f"amendment {release.version_id} supersedes an unknown version")
            if payload["predecessor_version_id"] != release.supersedes_version_id:
                raise LedgerRefused(
                    f"amendment {release.version_id}'s predecessor is not the version it supersedes"
                )
            epochs_seen[release.epoch] = [release]
        else:
            raise LedgerRefused(f"entry {index} is a second genesis")
        releases.append(release)
        heads.append(ledger_head(entries[: index + 1]))
    return VerifiedLedger(releases=tuple(releases), heads=tuple(heads))


@D.pinned
def verify_receipt_ledger_heads(ledger: VerifiedLedger, heads: Sequence[str]) -> tuple[int, ...]:
    """Each receipt's head is a ledger prefix, and no later head regresses or forks."""

    lengths: list[int] = []
    for position, head in enumerate(heads):
        length = ledger.prefix_length(head)
        if lengths and length < lengths[-1]:
            raise LedgerRefused(f"receipt {position}'s ledger head regresses")
        lengths.append(length)
    return tuple(lengths)


@D.pinned
def select_version(
    ledger: VerifiedLedger,
    *,
    head: str,
    epoch: str,
    consulted_start: date,
    consulted_end: date,
) -> Release:
    """The earliest admissible version in the epoch's chain covering the dates.

    Only releases inside the receipt's bound prefix count, so a release
    activated after a decision's cutoff never changes that decision.
    """

    if consulted_start > consulted_end:
        raise LedgerRefused("the consulted range is inverted")
    visible = ledger.releases[: ledger.prefix_length(head)]
    chain = [r for r in visible if r.epoch == epoch]
    if not chain:
        raise LedgerRefused(f"epoch {epoch} is not open in the bound ledger")
    for release in chain:
        if release.coverage_start <= consulted_start and consulted_end <= release.coverage_end:
            return release
    raise BeyondCoverage(
        f"no admissible closure table in {epoch} covers "
        f"{consulted_start.isoformat()}..{consulted_end.isoformat()}; an uncovered date is never implied open"
    )


@D.pinned
def ledger_contract() -> dict[str, Any]:
    """The frozen ledger and successor rules, as a child payload."""

    payload, review, entry = genesis_release()
    return {
        "admission_rule": (
            "A release is admissible only with a review record of its own EPIC X ticket, "
            "verdict PASS, supplied through the authorized record set, whose release_payload_sha256 "
            "and definition_sha256 equal the release's."
        ),
        "continuity_rule": (
            "Each capture receipt binds the ledger head current at its cutoff. A later receipt's "
            "head must be the head of a prefix at least as long as the earlier one's."
        ),
        "digest_order": [RELEASE_PAYLOAD_VERSION, REVIEW_RECORD_VERSION, LEDGER_ENTRY_VERSION],
        "epoch_rule": (
            "An EXTENSION reproduces the rows of its epoch's baseline and of the earlier "
            "extensions in that epoch. An AMENDMENT names the version it supersedes and opens a "
            "new epoch, whose baseline it becomes; the old epoch keeps its binding."
        ),
        "genesis": {"entry": entry, "payload": payload, "review_record": review},
        "schema_version": LEDGER_VERSION,
        "selection_rule": (
            "A decision takes, within its epoch's chain as bound in its receipt, the earliest "
            "admissible version whose coverage contains every date it consults; otherwise it "
            "refuses beyond coverage."
        ),
        "successor_rule_version": SUCCESSOR_RULE_VERSION,
    }
