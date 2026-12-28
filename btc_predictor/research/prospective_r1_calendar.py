"""POSTP1-001V2R1 stage 4a: the US publication calendar, from the closure table through the ledger.

Design references: Q2 (the ETF window is anchored to the trading schedule), R3-5 and
Q15 (T2's exact hash for the ETF endpoint, the window walk and the coverage
refusals), R4-4 and Q18 (the successor rule) and RR8 (the coverage check includes
the endpoint search as well as the 5- and 20-session walk).

- **The calendar** holds a ledger it verified itself (stage 1's
  ``verify_ledger``), its epoch and the authenticated row lookup. The genesis
  rows always come from T2's own hash-verifying loader, never from a caller's
  lookup. A calendar is built only by ``closure_calendar``.
- **Each consultation** binds, within the epoch's chain as bound in the
  decision's own receipt, the earliest admissible version whose coverage contains
  every date consulted (``select_version``). Past the last admissible coverage it
  refuses, typed; a date a version does not cover is never implied open.
- **A session** is a weekday that is not an ``ALL_VENUES_CLOSED`` row. A
  ``VENUE_DISAGREEMENT`` row inside a window walk or its endpoint search refuses it,
  as T2's own decision-time lookup does. Earlier in the epoch's history, such a date is
  **unsettled**: neither a session nor a non-session. It is never a publication day
  and a record on it is never judged off its schedule; its own origin walk refused,
  so it holds no windows either way, and the window it no longer reaches is derived
  afresh (S4R2-3).
- **One epoch (Q51).** A capture chain's epoch id is its ledger epoch's id: the
  calendar serves only a chain and a receipt of its own epoch, and only once every
  receipt's ledger opens that epoch, the genesis receipt's included (S4R2-1).
- **The walk.** The endpoint is the most recent session before the decision's
  UTC date. The 5- and 20-session windows walk back from it with the flow owner's
  own ``_trailing_publication_dates``, given the table's closures. The walk also
  lists every session from the epoch's first publication date through the
  endpoint, the history a decision reads (Q49, S4R1-3, S4R1-4). The consulted range
  is exactly the earlier of the 20-session window's first session and the epoch's
  first publication date, through the day before the decision's date, and the walk
  binds the version selected for that range. Its search never reaches before the
  epoch's admissible coverage, so a covered walk never refuses (S4R1-7).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import InitVar, dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any

from btc_predictor.features import flow as _flow
from btc_predictor.research import prospective_r1_capture as C
from btc_predictor.research import prospective_r1_drift as D
from btc_predictor.research import prospective_r1_ledger as L
from btc_predictor.research import us_equity_market_closures_v2 as _t2

CALENDAR_VERSION = "PROSPECTIVE_US_PUBLICATION_CALENDAR_V1"
WALK_VERSION = "PROSPECTIVE_US_PUBLICATION_WALK_V1"

REASON_BEYOND_COVERAGE = "CLOSURE_TABLE_BEYOND_ADMISSIBLE_COVERAGE"
REASON_VENUE_DISAGREEMENT = "CLOSURE_TABLE_VENUE_DISAGREEMENT"
REFUSAL_REASONS = (REASON_BEYOND_COVERAGE, REASON_VENUE_DISAGREEMENT)

WINDOW_SESSIONS = (_flow.FIVE_DAY_ETF_FLOW_WINDOW_DAYS, _flow.TWENTY_DAY_ETF_FLOW_WINDOW_DAYS)
_LONGEST = max(WINDOW_SESSIONS)
_DAY = timedelta(days=1)

RowLookup = Callable[[str, date, date], Sequence[Mapping[str, Any]]]


class CalendarRefused(C.CaptureRefused):
    """A consultation the closure table cannot answer: beyond coverage, or a venue disagreement."""

    @D.pinned
    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(f"{reason}: {detail}")
        self.reason = reason


_MINT = object()  # held by closure_calendar alone


@dataclass(frozen=True)
class ClosureCalendar:
    """A verified closure-table ledger, its epoch and its authenticated rows.

    Built only by ``closure_calendar``: a direct construction, or a copy made by
    ``dataclasses.replace``, lacks its private token and refuses (S2-1).
    """

    epoch: str
    _ledger: L.VerifiedLedger
    _rows: RowLookup
    _mint: InitVar[object] = None

    @D.pinned
    def __post_init__(self, _mint: object) -> None:
        if _mint is not _MINT:
            raise C.CaptureRefused("a closure calendar comes only from closure_calendar")

    @D.pinned
    def check_chain(self, chain: C.VerifiedReceiptChain) -> None:
        """The chain is of this calendar's epoch (Q51), and every receipt's ledger head is a
        prefix of this ledger, never regressing (Q26)."""

        if chain.epoch_id != self.epoch:
            raise C.CaptureRefused(f"the receipt chain's epoch {chain.epoch_id} is not the calendar's {self.epoch} (Q51)")
        try:
            L.verify_receipt_ledger_heads(self._ledger, chain.ledger_heads)
        except L.LedgerRefused as exc:
            raise C.CaptureRefused(f"the receipt chain's ledger heads do not follow the calendar's ledger: {exc}") from exc
        for head in dict.fromkeys(chain.ledger_heads):
            self._coverage_floor(head)  # the epoch is open from the genesis receipt on (S4R2-1)

    def _consult(self, head: str, start: date, end: date) -> tuple[L.Release, dict[date, str]]:
        try:
            release = L.select_version(self._ledger, head=head, epoch=self.epoch, consulted_start=start, consulted_end=end)
        except L.BeyondCoverage as exc:
            raise CalendarRefused(REASON_BEYOND_COVERAGE, str(exc)) from exc
        except L.LedgerRefused as exc:
            raise C.CaptureRefused(f"the decision's ledger head cannot select a closure table: {exc}") from exc
        return release, _row_agreements(self._rows(release.definition_sha256, start, end), start, end)

    @D.pinned
    def settled_sessions(self, head: str, start: date, end: date) -> tuple[L.Release, tuple[date, ...], tuple[date, ...]]:
        """Every session in ``[start, end]`` and every unsettled date, under the version the
        head selects for the range; a disagreement here is unsettled, never refused (S4R2-3)."""

        release, rows = self._consult(head, start, end)
        return (release, *_settle(rows, start, end))

    @D.pinned
    def head_of(self, receipt: Mapping[str, Any]) -> str:
        """A receipt's ledger head, once the receipt is shown to be of this epoch (Q51)."""

        if receipt.get("epoch_id") != self.epoch:
            raise C.CaptureRefused(f"the receipt's epoch {receipt.get('epoch_id')} is not the calendar's {self.epoch} (Q51)")
        return receipt["ledger_head_sha256"]

    def _coverage_floor(self, head: str) -> date:
        try:
            visible = self._ledger.releases[: self._ledger.prefix_length(head)]
        except L.LedgerRefused as exc:
            raise C.CaptureRefused(f"the decision's ledger head cannot select a closure table: {exc}") from exc
        starts = [release.coverage_start for release in visible if release.epoch == self.epoch]
        if not starts:
            raise C.CaptureRefused(f"epoch {self.epoch} is not open in the bound ledger")
        return min(starts)

    @D.pinned
    def walk(self, receipt: Mapping[str, Any], decision_time: datetime) -> dict[str, Any]:
        """The endpoint, the 5- and 20-session windows and the epoch's sessions of one daily
        decision, under the decision's own receipt, sealed."""

        decision = C._require_decision_instant(decision_time)
        if receipt.get("cutoff") != C._iso(decision):
            raise C.CaptureRefused("a walk reads the decision's own receipt")
        head = self.head_of(receipt)
        genesis = decision - receipt["sequence"] * C.RECEIPT_INTERVAL
        first = first_publication_date(genesis)
        last = decision.date() - _DAY  # the endpoint precedes the decision's own date (Q2)
        floor = self._coverage_floor(head)
        if last < floor:  # the endpoint search starts before the coverage (S4R2-4)
            raise CalendarRefused(REASON_BEYOND_COVERAGE, f"{last.isoformat()} precedes the admissible coverage {floor.isoformat()}")
        # the history from the epoch's first date: a weekend before the coverage needs no table and
        # is never a session; an uncovered weekday refuses (S4R2-4)
        uncovered = [first + offset * _DAY for offset in range(max(0, (floor - first).days))]
        if any(day.weekday() < 5 for day in uncovered):
            raise CalendarRefused(REASON_BEYOND_COVERAGE, f"{first.isoformat()} precedes the admissible coverage {floor.isoformat()}")
        consult_from = max(first, floor)
        low = max(floor, min(consult_from, last - _LONGEST * 2 * _DAY))
        while True:
            # walk over a range wide enough to hold the whole 20-session window; a walk
            # reaching below it would read unfetched dates as open, so it widens, but never
            # below the epoch's admissible coverage, so a covered walk never refuses (S4R1-7)
            sessions = _walk_from(self._consult(head, low, last)[1], last)
            if sessions[0] >= low:
                break
            if low <= floor:
                raise CalendarRefused(REASON_BEYOND_COVERAGE, f"the 20-session window before {last.isoformat()} reaches past {floor.isoformat()}")
            low = max(floor, low - (last - low))
        consulted_start = min(sessions[0], consult_from)
        # the exact consulted range binds its own version and must reproduce the walk
        release, rows = self._consult(head, consulted_start, last)
        _refuse_disagreement(rows, sessions[0], last)  # the window walk and the endpoint search only (S4R2-3)
        if _walk_from(rows, last) != sessions:
            raise C.CaptureRefused("the closure table's versions disagree on the consulted range")
        endpoint = sessions[-1]
        history, unsettled = _settle(rows, first, endpoint) if first <= endpoint else ((), ())
        return C._sealed(
            {
                "consulted_end": last.isoformat(),
                "consulted_start": consulted_start.isoformat(),
                "decision_time": C._iso(decision),
                "definition_sha256": release.definition_sha256,
                "endpoint": endpoint.isoformat(),
                "history_from": first.isoformat(),
                "history_sessions": [day.isoformat() for day in history],
                "history_unsettled": [day.isoformat() for day in unsettled],
                "ledger_entry_sha256": release.entry_sha256,
                "ledger_epoch": self.epoch,
                "ledger_head_sha256": head,
                "ledger_version_id": release.version_id,
                "schema_version": WALK_VERSION,
                "sessions": {str(count): [day.isoformat() for day in sessions[-count:]] for count in WINDOW_SESSIONS},
            }
        )


@D.pinned
def first_publication_date(genesis: datetime) -> date:
    """The epoch's first publication date: the first whose origin, the daily decision
    five minutes after it closes, is at or after the genesis (Q32, Q49)."""

    day = C._utc(genesis, "epoch genesis").date() - _DAY
    while not C.publication_date_in_epoch(datetime(day.year, day.month, day.day, tzinfo=timezone.utc), genesis):
        day += _DAY
    return day


def _walk_from(rows: Mapping[date, str], last: date) -> tuple[date, ...]:
    """The 20 sessions ending at the most recent session at or before ``last``, by the
    flow owner's own walk over the table's closures."""

    closed = [day for day, agreement in rows.items() if agreement == _t2.ALL_VENUES_CLOSED]
    endpoint = _flow._trailing_publication_dates(last, window_days=1, market_holidays=closed)[0]
    return _flow._trailing_publication_dates(endpoint, window_days=_LONGEST, market_holidays=closed)


def _settle(rows: Mapping[date, str], start: date, end: date) -> tuple[tuple[date, ...], tuple[date, ...]]:
    """The sessions and the unsettled dates in ``[start, end]``: a weekday is a session
    unless all venues closed, and unsettled where they disagree."""

    days = [start + offset * _DAY for offset in range((end - start).days + 1)]
    unsettled = tuple(day for day in days if rows.get(day) == _t2.VENUE_DISAGREEMENT)
    sessions = tuple(day for day in days if day.weekday() < 5 and day not in rows)
    return sessions, unsettled


def _refuse_disagreement(rows: Mapping[date, str], start: date, end: date) -> None:
    blocking = sorted(day for day, agreement in rows.items() if agreement == _t2.VENUE_DISAGREEMENT and start <= day <= end)
    if blocking:
        raise CalendarRefused(
            REASON_VENUE_DISAGREEMENT,
            f"{start.isoformat()}..{end.isoformat()} contains {', '.join(day.isoformat() for day in blocking)}",
        )


def _row_agreements(rows: Any, start: date, end: date) -> dict[date, str]:
    """{date: agreement} of a lookup's rows, each a weekday inside the range, once."""

    agreements: dict[date, str] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            raise C.CaptureRefused("a closure-table row is not a record")
        try:
            day = date.fromisoformat(row["date"])
        except (KeyError, TypeError, ValueError) as exc:
            raise C.CaptureRefused("a closure-table row does not name its date") from exc
        if not start <= day <= end or day.weekday() >= 5 or day in agreements:
            raise C.CaptureRefused(f"the closure-table row {day.isoformat()} is outside the lookup, a weekend or repeated")
        if row.get("agreement") not in _t2.AGREEMENTS:
            raise C.CaptureRefused(f"the closure-table row {day.isoformat()} has no known agreement")
        agreements[day] = row["agreement"]
    return agreements


def _authenticated(rows: RowLookup | None) -> RowLookup:
    def lookup(definition_sha256: str, start: date, end: date) -> tuple[dict[str, Any], ...]:
        if definition_sha256 == L.GENESIS_DEFINITION_SHA256:
            return L.genesis_rows(definition_sha256, start, end)  # T2's own hash-verifying loader, always
        if rows is None:
            raise C.CaptureRefused(f"no authenticated rows for the closure table {definition_sha256}")
        return tuple(dict(row) for row in rows(definition_sha256, start, end))

    return lookup


@D.pinned
def closure_calendar(
    entries: Sequence[Mapping[str, Any]],
    *,
    review_records: Mapping[str, Mapping[str, Any]],
    authorized_review_sha256s: frozenset[str],
    rows: RowLookup | None = None,
    epoch: str = L.GENESIS_EPOCH,
) -> ClosureCalendar:
    """Verify the ledger, then hold it with its epoch and its authenticated rows."""

    lookup = _authenticated(rows)
    try:
        ledger = L.verify_ledger(
            entries, review_records=review_records, authorized_review_sha256s=authorized_review_sha256s, rows=lookup
        )
    except L.LedgerRefused as exc:
        raise C.CaptureRefused(f"the closure-table ledger does not verify: {exc}") from exc
    if epoch not in {release.epoch for release in ledger.releases}:
        raise C.CaptureRefused(f"the closure-table ledger opens no epoch {epoch}")
    return ClosureCalendar(epoch, ledger, lookup, _mint=_MINT)


@D.pinned
def genesis_calendar() -> ClosureCalendar:
    """The calendar of the genesis ledger alone: T2, reviewed 2026-12-19."""

    _, review, entry = L.genesis_release()
    return closure_calendar(
        [entry],
        review_records={review[L.DIGEST_FIELD]: review},
        authorized_review_sha256s=frozenset({review[L.DIGEST_FIELD]}),
    )


@D.pinned
def check_walk(walk: Any, decision_time: datetime) -> dict[str, Any]:
    """A sealed walk of this decision: its windows nested as the walk makes them, and its
    epoch's sessions ending at its endpoint."""

    sealed = C._check_sealed(walk, WALK_VERSION, "publication walk")
    if sealed.get("decision_time") != C._iso(decision_time):
        raise C.CaptureRefused("a publication walk belongs to another decision")
    sessions = sealed.get("sessions")
    if not isinstance(sessions, Mapping) or sorted(sessions) != sorted(str(count) for count in WINDOW_SESSIONS):
        raise C.CaptureRefused("a publication walk carries the 5- and 20-session windows")
    longest = [date.fromisoformat(day) for day in sessions[str(_LONGEST)]]
    if len(longest) != _LONGEST or longest != sorted(set(longest)) or longest[-1].isoformat() != sealed["endpoint"]:
        raise C.CaptureRefused("a publication walk's windows do not end at its endpoint")
    for count in WINDOW_SESSIONS:
        if [date.fromisoformat(day) for day in sessions[str(count)]] != longest[-count:]:
            raise C.CaptureRefused("a publication walk's shorter window is not the longer one's end")
    first = date.fromisoformat(sealed["history_from"])
    history = [date.fromisoformat(day) for day in sealed["history_sessions"]]
    unsettled = [date.fromisoformat(day) for day in sealed["history_unsettled"]]
    if history != sorted(set(history)) or any(not first <= day <= longest[-1] for day in history):
        raise C.CaptureRefused("a publication walk's history runs from its epoch's first date to its endpoint")
    if unsettled != sorted(set(unsettled)) or set(unsettled) & set(history) or any(not first <= day < longest[0] for day in unsettled):
        raise C.CaptureRefused("a publication walk's unsettled dates precede its window and are not sessions")
    if [day for day in longest if day >= first] != [day for day in history if day >= longest[0]]:
        raise C.CaptureRefused("a publication walk's history and windows disagree")
    return sealed


@D.pinned
def walk_sessions(walk: Mapping[str, Any], count: int) -> tuple[date, ...]:
    return tuple(date.fromisoformat(day) for day in walk["sessions"][str(count)])


@D.pinned
def history_sessions(walk: Mapping[str, Any]) -> tuple[date, ...]:
    return tuple(date.fromisoformat(day) for day in walk["history_sessions"])


@D.pinned
def history_unsettled(walk: Mapping[str, Any]) -> tuple[date, ...]:
    return tuple(date.fromisoformat(day) for day in walk["history_unsettled"])


@D.pinned
def calendar_contract() -> dict[str, Any]:
    return C._sealed(
        {
            "consultation_rule": "each consultation binds, within the epoch's chain as bound in the decision's "
            "receipt, the earliest admissible version whose coverage contains every date it consults; past the "
            "last admissible coverage it refuses, and an uncovered date is never implied open",
            "endpoint_rule": "the most recent US session before the decision's UTC date (Q2)",
            "epoch_rule": "a capture chain's epoch id is its ledger epoch's id (Q51)",
            "history_rule": "the walk lists every session from the epoch's first publication date through the "
            "endpoint, the history the decision reads (Q49)",
            "genesis_definition_sha256": L.GENESIS_DEFINITION_SHA256,
            "refusal_reasons": [REASON_BEYOND_COVERAGE, REASON_VENUE_DISAGREEMENT],
            "schema_version": CALENDAR_VERSION,
            "session_rule": "a weekday that is not an ALL_VENUES_CLOSED row; a VENUE_DISAGREEMENT row in a window "
            "walk or its endpoint search refuses it, and earlier in the epoch's history it is unsettled: never a "
            "publication day, and a record on it is never judged off its schedule",
            "walk_owner": "btc_predictor.features.flow._trailing_publication_dates",
            "walk_schema_version": WALK_VERSION,
            "window_sessions": list(WINDOW_SESSIONS),
        }
    )
