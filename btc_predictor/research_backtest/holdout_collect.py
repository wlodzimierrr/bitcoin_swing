"""RBT-106: the 2026-H1 holdout's ``1h`` bars, collected through the RBT-003 path extended to the holdout window.

The owner's rulings on RBT-106 (2026-12-12), under policy V8 section 12 and RBT-105's freeze ``rbt105_freeze_v1``:

- **The collection takes the route the development bars took.** BTC-020's unchanged venue providers for Bitstamp,
  Coinbase and Bitfinex read every page through RBT-003's logged backfill fetcher (each request's URL, instant,
  status, size and SHA-256 kept as evidence, never a value). A requester bounded to the holdout window refuses any
  candle outside ``2026-01-01 00:00`` .. ``2026-06-30 23:00``: an exposure, refused and never filtered, as RBT-003
  refused one outside the data window. The rows go into ``raw.btc_ohlcv`` through BTC-020's insert-only
  ``collect_btc_ohlcv``, as RBT-003's re-request persisted them, and are read back, bounded to the holdout window,
  into the three holdout input files in the frozen dataset's encoding that the freeze names
  (``research_backtest_v2/holdout_inputs/<series>.json.gz``).
- **Every hour missing from a venue's first collection is requested once more** (as RBT-003's ruling 15); an hour
  still missing stays a preserved gap, and the completeness ruling of RBT-105's review 1 applies: both ends present,
  no 24-hour hole, which the holdout run's own loader checks again.

The freeze binds every ``btc_predictor`` module the holdout run loads, so the RBT-003 modules it loads, each bound to
the data window, may not change. This module is new and the holdout run never imports it. It reuses those modules by
import, unchanged: RBT-003's run machinery (its unit markers, resume, retrieval log and persistence transaction)
takes this module's two sources for the length of a collection process only (:func:`registered_sources`); its
evidence lies in the store under ``research_backtest_v2/holdout_collection``. The adapters' refusals keep RBT-003's
closed reason codes, whose messages name the holdout window.

The commands, each refused while the RBT-001 guard is shut, which RBT-106 lifts in its own reviewed commit:

- ``collect``: the first collection of each venue, then the re-request of its missing hours, persisted;
- ``build``: the read-back, read-only, into the three holdout input files and a value-free collection record,
  written once, then checked by the holdout run's own loader;
- ``verify``: the read-back again, compared byte for byte with what ``build`` wrote.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import io
import json
import os
import re
import stat
import sys
import tempfile
from collections import Counter
from dataclasses import replace
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Context, Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
from pathlib import Path
from typing import Any

from sqlalchemy import and_, func, select

from btc_predictor.data import OhlcvBar
from btc_predictor.data.bitfinex import BitfinexOhlcvProvider
from btc_predictor.data.bitstamp import BitstampOhlcvProvider
from btc_predictor.data.coinbase import CoinbaseOhlcvProvider
from btc_predictor.data.ohlcv import OhlcvProvider, collect_btc_ohlcv
from btc_predictor.db import raw
from btc_predictor.research_backtest import backfill_run as run
from btc_predictor.research_backtest import dataset_build as build
from btc_predictor.research_backtest import dataset_reader as reader
from btc_predictor.research_backtest import replay_inputs as v1
from btc_predictor.research_backtest import trend_publish as publication
from btc_predictor.research_backtest import trend_runner as tr
from btc_predictor.research_backtest.backfill_kraken import RAW_NUMERIC_LIMIT, RAW_NUMERIC_PLACES
from btc_predictor.research_backtest.backfill_ohlcv import (
    _DECODING_CONTEXT,
    TIMEFRAME,
    VALUE_FIELDS,
    _epoch_milliseconds,
    _epoch_seconds,
    _no_constant,
    hours_between,
)
from btc_predictor.research_backtest.backfill_persistence import RecordedOhlcvProvider
from btc_predictor.research_backtest.backfill_sources import BackfillRefused, Fetcher, iso, require_utc, sha256_hex

COLLECTION_VERSION = "RBT106_HOLDOUT_COLLECTION_V1"
STORE_LAYOUT = Path("research_backtest_v2") / "holdout_collection"
COLLECTION_FILE = "COLLECTION.json"
ATTEMPTS = "attempts"  # review C4: each attempt's value-free journal of its responses, written as they arrive
INTENTS = "persisting"  # re-review 2: a unit's durable intent, written before its first insert
LOCK_FILE = "holdout.lock"  # re-review 7 (I2): one holdout command at a time on the store
RECORD_VERSION = "RBT106_HOLDOUT_RECORD_V1"
RECORD_LAYOUT = Path("research_backtest_v2") / "holdout_record"
RECORD_FILE = "RECORD.json"
# policy V8 section 15's named limitations, which stand beside the holdout result (owner ruling 2026-12-13)
LIMITATIONS = (
    "The holdout lies in the past. The owner and the implementers may know the market's broad path in 2026-H1. What "
    "limits the risk: the core's values were fixed from published research and a stated risk preference, before any "
    "2026 observation was collected, and each add-on's form is fixed before its development test. It is not removed. "
    "It is reported beside the holdout result.",
    "Six months is little evidence. A Sharpe ratio of 1 over six months gives t \u2248 0.7, so inconclusive is a likely "
    "and honest outcome.",
    "The development window was seen before. V7's evaluation window lies inside it and was examined for the V1 champion "
    "(RBT-007, RBT-007A). That diagnosis informed the decision to rethink the strategy, not the core's values.",
    "Modelling simplifications. Single-venue fills at the next hourly open. A provisional cost ladder (BTC-181 "
    "PROVISIONAL_RESEARCH_CALIBRATABLE). Perpetual-style carry under stress applied to a spot holding. No market impact "
    "beyond the ladder's slippage.",
)
_SHA256 = re.compile(r"[0-9a-f]{64}")
SOURCE = "ohlcv-holdout"
MISSING_SOURCE = "ohlcv-holdout-missing-hours"
TABLE = "btc_ohlcv"
FIRST_HOUR = v1.HOLDOUT_WINDOW.start  # 2026-01-01 00:00
END = v1.HOLDOUT_WINDOW.end  # 2026-07-01 00:00, exclusive
LAST_HOUR = END - timedelta(hours=1)  # 2026-06-30 23:00
_HOUR = timedelta(hours=1)

JsonRequester = Callable[[str], Any]


def require_holdout_observation(instant: datetime, what: str) -> datetime:
    """A returned candle outside the holdout window is an exposure, refused and never filtered (RBT-003's rule,
    moved to the holdout window; its closed reason code is RBT-003's)."""

    instant = require_utc(instant, what)
    if not FIRST_HOUR <= instant <= LAST_HOUR:
        raise BackfillRefused(
            "OBSERVATION_OUTSIDE_DATA_WINDOW", f"{what} {iso(instant)} lies outside the holdout window; the response is refused, not filtered"
        )
    return instant


def require_holdout_request(first: datetime, last: datetime, what: str) -> None:
    """A request for the hours ``first`` .. ``last``, both inclusive, must lie inside the holdout window."""

    first, last = require_utc(first, f"{what} first hour"), require_utc(last, f"{what} last hour")
    if not FIRST_HOUR <= first <= last <= LAST_HOUR:
        raise BackfillRefused("REQUEST_OUTSIDE_DATA_WINDOW", f"{what}: {iso(first)} .. {iso(last)} is not inside the holdout window")


def _list_candles(instant: Callable[[Any, str], datetime]) -> Callable[[Any, str], list[datetime]]:
    """Coinbase's and Bitfinex's shape: a JSON list of candle rows, each a non-empty list starting with its epoch."""

    def candles(payload: Any, what: str) -> list[datetime]:
        if not isinstance(payload, list):
            raise BackfillRefused("RESPONSE_SHAPE_REFUSED", f"{what}: a response is not a list of candles")
        found = []
        for index, row in enumerate(payload):
            if not isinstance(row, list) or not row:
                raise BackfillRefused("RESPONSE_SHAPE_REFUSED", f"{what}: candle {index} is not a list")
            found.append(instant(row[0], f"{what}: candle {index}'s time"))
        return found

    return candles


def _bitstamp_candles(payload: Any, what: str) -> list[datetime]:
    """Bitstamp's shape: an object whose ``data.ohlc`` is a list of candle objects, each with its ``timestamp`` the
    decimal digits of an epoch in seconds."""

    rows = payload.get("data", {}).get("ohlc") if isinstance(payload, dict) and isinstance(payload.get("data"), dict) else None
    if not isinstance(rows, list):
        raise BackfillRefused("RESPONSE_SHAPE_REFUSED", f"{what}: a response is not an object holding data.ohlc as a list")
    found = []
    for index, row in enumerate(rows):
        stamp = row.get("timestamp") if isinstance(row, dict) else None
        if not isinstance(stamp, str) or not stamp.isascii() or not stamp.isdigit() or len(stamp) != 10:
            raise BackfillRefused("RESPONSE_SHAPE_REFUSED", f"{what}: candle {index} has no timestamp of epoch seconds")
        found.append(_epoch_seconds(int(stamp), f"{what}: candle {index}'s time"))
    return found


@dataclass(frozen=True)
class HoldoutVenue:
    """One venue: its replay identity, the BTC-020 adapter that reads it, and its response shape."""

    venue: v1.ReplayVenue
    adapter: Callable[[JsonRequester], OhlcvProvider]
    candles: Callable[[Any, str], list[datetime]]

    @property
    def series(self) -> reader.DatasetSeries:
        return reader.SERIES_BY_NAME[build.venue_series_name(self.venue)]


VENUES: dict[str, HoldoutVenue] = {
    "bitfinex": HoldoutVenue(v1.BITFINEX_REPLAY_VENUE, lambda requester: BitfinexOhlcvProvider(request_json=requester), _list_candles(_epoch_milliseconds)),
    "bitstamp": HoldoutVenue(v1.BITSTAMP_REPLAY_VENUE, lambda requester: BitstampOhlcvProvider(request_json=requester), _bitstamp_candles),
    "coinbase": HoldoutVenue(v1.COINBASE_REPLAY_VENUE, lambda requester: CoinbaseOhlcvProvider(request_json=requester), _list_candles(_epoch_seconds)),
}


class _RepeatedMember(Exception):
    """A JSON object repeating a member, which the decoder would otherwise resolve to its last (review C5)."""


def _unique_members(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    names = [name for name, _ in pairs]
    if len(set(names)) != len(names):
        raise _RepeatedMember
    return dict(pairs)


def holdout_requester(fetcher: Fetcher, spec: HoldoutVenue, what: str) -> JsonRequester:
    """The adapter's JSON requester, read through ``fetcher`` and bounded to the holdout window.

    As RBT-003's requester: every JSON fraction is decoded as the exact decimal it spells; the response must have its
    venue's shape, each candle with the epoch the venue documents; and every candle must lie in the holdout window,
    or the response is refused. An object repeating a member is refused, so no candle hides in a member the decoder
    would drop (review C5). The rest of each row is the adapter's to check.
    """

    def request_json(url: str) -> Any:
        page = fetcher.fetch(url)
        try:
            with localcontext(_DECODING_CONTEXT):
                payload = json.loads(page.body, parse_float=Decimal, parse_constant=_no_constant, object_pairs_hook=_unique_members)
        except _RepeatedMember:
            raise BackfillRefused("RESPONSE_SHAPE_REFUSED", f"{what}: a response repeats an object member") from None
        except (UnicodeDecodeError, ValueError, RecursionError):
            raise BackfillRefused("RESPONSE_SHAPE_REFUSED", f"{what}: a response is not JSON") from None
        except InvalidOperation:
            raise BackfillRefused("RESPONSE_SHAPE_REFUSED", f"{what}: a response holds a number no decimal can hold") from None
        for index, instant in enumerate(spec.candles(payload, what)):
            require_holdout_observation(instant, f"{what}: a returned candle ({index})")
        return payload

    return request_json


def runs_of(hours: Sequence[datetime]) -> tuple[tuple[datetime, datetime], ...]:
    """Sorted distinct hours as runs of consecutive hours, (first, last), both inclusive."""

    runs: list[list[datetime]] = []
    for hour in hours:
        if runs and runs[-1][1] + _HOUR == hour:
            runs[-1][1] = hour
        else:
            runs.append([hour, hour])
    return tuple((first, last) for first, last in runs)


_COLUMN_STEP = Decimal(1).scaleb(-RAW_NUMERIC_PLACES)  # 1E-18, the column's last place
PRICE_FIELDS = ("open", "high", "low", "close")  # raw.btc_ohlcv checks each above zero, and volume at or above
_COLUMN_CONTEXT = Context(prec=80, rounding=ROUND_HALF_UP)  # half away from zero, as NUMERIC rounds on insert


def column_value(value: Any) -> Decimal | None:
    """Owner ruling 2026-12-16: the value ``raw.btc_ohlcv``'s ``NUMERIC(38,18)`` stores for ``value``. A value finer
    than 18 decimal places is rounded to 18, half away from zero, as the column rounds it on insert, as the
    development bars were stored. ``None`` for a value the column holds no rounding of: no finite decimal, or of
    magnitude ``10^20`` or more once rounded."""

    if not isinstance(value, Decimal) or not value.is_finite() or value.copy_abs() >= RAW_NUMERIC_LIMIT:  # exact, never abs()'s context
        return None
    if value.is_zero():  # review M1: zero with a bounded scale, whatever exponent it was spelled with
        return Decimal(0)
    exponent = value.as_tuple().exponent
    rounded = value.quantize(_COLUMN_STEP, context=_COLUMN_CONTEXT) if isinstance(exponent, int) and exponent < -RAW_NUMERIC_PLACES else value
    return rounded if rounded.copy_abs() < RAW_NUMERIC_LIMIT else None


def read_hours(
    fetcher: Fetcher, unit: str, runs: Sequence[tuple[datetime, datetime]], what: str
) -> tuple[HoldoutVenue, tuple[Mapping[str, Any], ...], int]:
    """One venue's candles for the given runs of hours, one adapter call per run, every value the one ``raw.btc_ohlcv``
    stores (owner ruling 2026-12-16: one finer than 18 places rounded as the column rounds it, and counted); an
    adapter's own refusal by its type only, never its text. Returns the venue, its rows and how many values were
    rounded."""

    spec = VENUES.get(unit) if isinstance(unit, str) else None
    if spec is None:
        raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", f"no holdout collection is scheduled for {unit!r}")
    provider = spec.adapter(holdout_requester(fetcher, spec, f"{spec.venue.venue_id} {what}"))
    rows: list[Mapping[str, Any]] = []
    rounded = 0
    for first, last in runs:
        require_holdout_request(first, last, f"{spec.venue.venue_id} {what}")
        try:
            got = tuple(provider.fetch_ohlcv(exchange=spec.venue.exchange, symbol=spec.venue.symbol, timeframe=TIMEFRAME, start=first, end=last))
        except BackfillRefused:
            raise
        except (ValueError, RuntimeError, ArithmeticError) as error:
            raise BackfillRefused(
                "RESPONSE_SHAPE_REFUSED", f"{spec.venue.venue_id} {iso(first)}: the adapter refused the response ({type(error).__name__})"
            ) from None
        wanted = set(hours_between(first, last))
        for row in got:
            if row.get("timestamp") not in wanted:  # unreachable: the adapter keeps the requested hours only
                raise BackfillRefused("RESPONSE_SHAPE_REFUSED", f"{spec.venue.venue_id} {iso(first)}: a candle outside the requested hours")
            stored = {}
            for name in VALUE_FIELDS:
                value = column_value(row[name])
                if value is None:
                    raise BackfillRefused(
                        "RESPONSE_SHAPE_REFUSED", f"{spec.venue.venue_id} {iso(row['timestamp'])}: its {name} is not a value raw.btc_ohlcv holds"
                    )
                if value != row[name]:  # owner ruling 2026-12-16: rounded as the column rounds it
                    rounded += 1
                stored[name] = value  # re-review 12 (L2): the column's bounded spelling, even of an equal value
            # re-review 12 (L1): the rounded row meets the table's own checks, before anything is prepared
            if any(stored[name] <= 0 for name in PRICE_FIELDS) or stored["volume"] < 0:
                raise BackfillRefused(
                    "RESPONSE_SHAPE_REFUSED", f"{spec.venue.venue_id} {iso(row['timestamp'])}: once rounded, it breaks raw.btc_ohlcv's own checks"
                )
            rows.append({**row, **stored})
    returned = [row["timestamp"] for row in rows]
    if len(set(returned)) != len(returned):  # unreachable: the runs are disjoint and the adapter keys rows by hour
        raise BackfillRefused("DUPLICATE_PROVIDER_RECORD", f"{spec.venue.venue_id}: an hour was returned twice")
    return spec, tuple(sorted(rows, key=lambda row: row["timestamp"])), rounded


# --- persistence ----------------------------------------------------------------------------------------------------


def holdout_bounds(series: reader.DatasetSeries) -> list[Any]:
    """A venue's series in the holdout window: its identity and each bar's hour inside the window."""

    instant = series.instant_column
    return [*(series.table.c[column] == value for column, value in series.identity), instant >= FIRST_HOUR, instant <= LAST_HOUR]


def holdout_count_statement(series: reader.DatasetSeries) -> Any:
    """The venue's rows in the holdout window, counted: no value is read."""

    return select(func.count()).select_from(series.table).where(and_(*holdout_bounds(series)))


def holdout_statement(series: reader.DatasetSeries) -> Any:
    """The one query that reads a venue's holdout bars: its identity and the holdout window, every column."""

    return select(*series.table.c).where(and_(*holdout_bounds(series)))


def window_count_statement() -> Any:
    """Every ``raw.btc_ohlcv`` row in the holdout window, of any series, counted: no value is read."""

    instant = raw.btc_ohlcv.c.timestamp
    return select(func.count()).select_from(raw.btc_ohlcv).where(and_(instant >= FIRST_HOUR, instant < END))


def _value(row: Any, name: str) -> Any:
    return row[name] if isinstance(row, Mapping) else getattr(row, name)


def rows_digest(rows: Sequence[Any]) -> str:
    """The SHA-256 of rows' hours and values, each value by its canonical decimal, never by its scale: the venue's
    exact spelling and a ``NUMERIC(38,18)`` read-back give the same digest (review C1). It names no value."""

    lines = sorted([iso(_value(row, "timestamp")), *(v1.canonical_decimal(Decimal(_value(row, name))) for name in VALUE_FIELDS)] for row in rows)
    return sha256_hex(tr.canonical_json_bytes(lines))


Part = tuple[frozenset[datetime], str, "datetime | None"]  # hours, the digest of their rows, their ingestion instant


def held_state(rows: Sequence[Any], parts: Sequence[Part]) -> bool:
    """Whether rows are exactly the parts: their hours exactly the parts' hours, each part's rows its digest, and,
    where a part names its ingestion instant, every one of its rows stamped with it (re-review 5, H1)."""

    hours = [_value(row, "timestamp") for row in rows]
    wanted = frozenset().union(*(part[0] for part in parts)) if parts else frozenset()
    if len(set(hours)) != len(hours) or set(hours) != wanted:
        return False
    for part_hours, digest, instant in parts:
        mine = [row for row in rows if _value(row, "timestamp") in part_hours]
        if rows_digest(mine) != digest or (instant is not None and any(_value(row, "ingested_at") != instant for row in mine)):
            return False
    return True


class Intent:
    """Re-reviews 2 and 3 (C1): a unit's durable, value-free intent to insert its prepared read's rows at one
    ingestion instant, written and fsynced once the window is found holding exactly the earlier units' rows, before
    the first insert. Only a unit whose intent names these rows may complete on rows already held, and only when every
    one of them carries the intent's ingestion instant, which BTC-020's insert stamps on each row: rows another writer
    inserted, before or after the intent, are never adopted."""

    def __init__(self, store: run.EvidenceStore, source: str, unit: str) -> None:
        self.store, self.source, self.unit = store, source, unit
        self.path = store.base / INTENTS / f"{source}.{unit}.json"

    def _record(self, rows_sha256: str, ingested_at: datetime) -> bytes:
        return tr.canonical_json_bytes(
            {"collection_version": COLLECTION_VERSION, "source": self.source, "unit": self.unit, "rows_sha256": rows_sha256, "ingested_at": iso(ingested_at)}
        )

    def ingested_at(self, rows_sha256: str) -> datetime | None:
        """The ingestion instant this unit's intent names for these rows, or ``None``."""

        if self.path.is_symlink() or not self.path.is_file():
            return None
        try:
            held = json.loads(self.path.read_bytes())
            instant = datetime.fromisoformat(held["ingested_at"])
        except (ValueError, TypeError, KeyError):
            return None
        return instant if self.path.read_bytes() == self._record(rows_sha256, instant) else None

    def write(self, rows_sha256: str, ingested_at: datetime) -> None:
        self.store._real_directory(self.path.parent, create=True)
        partial = self.path.with_name(self.path.name + ".partial")
        if partial.is_symlink() or partial.exists():
            partial.unlink()
        descriptor = os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
        try:
            _write_all(descriptor, self._record(rows_sha256, ingested_at))
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        os.replace(partial, self.path)
        _fsync_directory(self.path.parent)


def _write_all(descriptor: int, data: bytes) -> None:
    """Every byte of ``data``, or an ``OSError`` (re-review 2, E1): a short write is continued, never ignored."""

    view = memoryview(data)
    while view:
        written = os.write(descriptor, view)
        if written <= 0:
            raise OSError("a write made no progress")
        view = view[written:]


def _read_back(descriptor: int) -> bytes:
    """Every byte a file holds, read through its descriptor."""

    size, chunks, offset = os.fstat(descriptor).st_size, [], 0
    while offset < size:
        chunk = os.pread(descriptor, size - offset, offset)
        if not chunk:
            raise OSError("a read made no progress")
        chunks.append(chunk)
        offset += len(chunk)
    return b"".join(chunks)


def _fsync_directory(path: Path) -> None:
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def persist_holdout_rows(
    connection: Any,
    ingested_at: datetime,
    spec: HoldoutVenue,
    rows: Sequence[Mapping[str, Any]],
    runs: Sequence[tuple[datetime, datetime]],
    *,
    before: Sequence[Part],
    intent: Intent,
) -> dict[str, int]:
    """Persist one venue's rows through BTC-020's insert-only collector, one call per run, as RBT-003's re-request
    did, checking the rows the venue's holdout window actually holds, by their hours and values.

    The window must hold exactly ``before`` first: nothing before the first collection, the first collection's rows
    before the re-request. After the inserts it must hold exactly ``before`` and these rows, or the transaction is
    refused and rolled back: an insert-or-ignore that kept another candle under the same hour, or a row changed
    since, never passes (review C1). A replayed prepared read whose rows a stopped run already committed finds the
    window holding exactly that, and completes without inserting (review C2). Only a unit whose ``intent`` names
    these rows may, and only when every one of its rows held carries the intent's ingestion instant: the intent is
    written before the first insert, and the insert stamps that instant, so rows held otherwise were never inserted
    by this unit, and are refused (re-reviews 1 to 3)."""

    digest, hours = rows_digest(rows), frozenset(row["timestamp"] for row in rows)
    held = connection.execute(holdout_statement(spec.series)).mappings().all()
    intended = intent.ingested_at(digest)
    if intended is not None and held_state(held, [*before, (hours, digest, intended)]):
        return {TABLE: len(rows)}  # review C2: committed by a run stopped before its DONE.json
    if not held_state(held, before):
        raise BackfillRefused(
            "PROVIDER_REQUEST_MISMATCH", f"{spec.venue.venue_id}: raw.btc_ohlcv's holdout rows are not the ones this collection expects before it persists"
        )
    intent.write(digest, ingested_at)  # before the first insert, with the instant the insert stamps
    recorded = RecordedOhlcvProvider(spec.venue.exchange, spec.venue.symbol, spec.venue.provider, rows=tuple(rows))
    persisted = 0
    for first, last in runs:
        result = collect_btc_ohlcv(recorded, connection, recorded.collection_request(first, last), ingested_at=ingested_at)
        if result.derived_bars:  # unreachable: the request asks for none
            raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", "the collection persisted a derived bar")
        persisted += len(result.raw_bars)
    if persisted != len(rows):
        raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", f"persisted {persisted} bars, not every row ({len(rows)})")
    held = connection.execute(holdout_statement(spec.series)).mappings().all()
    if not held_state(held, [*before, (hours, digest, ingested_at)]):  # re-review 4 (C1): the values, and this insert's instant
        raise BackfillRefused(
            "PROVIDER_REQUEST_MISMATCH", f"{spec.venue.venue_id}: raw.btc_ohlcv's holdout rows after persisting are not the rows collected"
        )
    return {TABLE: persisted}


# --- the two sources -----------------------------------------------------------------------------------------------


def _hours_spelled(hours: Sequence[datetime]) -> list[str]:
    return [iso(hour) for hour in hours]


def first_collection_unit(ctx: run.RunContext, unit: str) -> run.UnitOutput:
    """A venue's first collection: every hour of the holdout window, in one adapter call. Its summary binds the
    digest of its rows' values (review C1)."""

    intent = Intent(ctx.store, SOURCE, unit)
    spec, rows, rounded = read_hours(ctx.fetcher(), unit, ((FIRST_HOUR, LAST_HOUR),), "holdout")
    returned = {row["timestamp"] for row in rows}
    missing = [hour for hour in hours_between(FIRST_HOUR, LAST_HOUR) if hour not in returned]
    summary = {
        "venue": spec.venue.venue_id,
        "series": spec.series.name,
        "rows": len(rows),
        "rows_sha256": rows_digest(rows),
        "rounded_values": rounded,  # owner ruling 2026-12-16: a count, no value
        "first_hour": iso(FIRST_HOUR),
        "last_hour": iso(LAST_HOUR),
        "missing_hours": _hours_spelled(missing),
    }
    return run.UnitOutput({}, summary, lambda c, at: persist_holdout_rows(c, at, spec, rows, ((FIRST_HOUR, LAST_HOUR),), before=(), intent=intent))


def _first_collection(store: run.EvidenceStore, unit: str, *, persisted: bool) -> tuple[dict[str, Any], dict[str, Any]]:
    """A venue's completed first collection, persisted when ``persisted``: its DONE record and its summary, its
    missing hours canonical hours in order inside the window, covering the window with its rows."""

    found = store.completed(SOURCE, unit)
    if found is None:
        raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", f"{unit}: its first holdout collection is not complete")
    record, files = found
    try:
        summary = json.loads(files["summary.json"])
        rows, missing = summary["rows"], [datetime.fromisoformat(text) for text in summary["missing_hours"]]
    except (KeyError, TypeError, ValueError):
        raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", f"{unit}: its first collection's summary is not one") from None
    if type(rows) is not int or (persisted and record["persisted"] != {TABLE: rows}):
        raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", f"{unit}: its first collection is not persisted")
    spec = VENUES[unit]
    if (
        (summary.get("venue"), summary.get("series")) != (spec.venue.venue_id, spec.series.name)
        or not _sha256(summary.get("rows_sha256"))
        or not _count(summary.get("rounded_values"), len(VALUE_FIELDS) * rows)  # re-review 12 (L3)
    ):
        raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", f"{unit}: its first collection's summary is not this venue's, or binds no rows")
    if _hours_spelled(missing) != summary["missing_hours"] or missing != sorted(set(missing)):
        raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", f"{unit}: its first collection's missing hours are not canonical hours in order")
    if missing:
        require_holdout_request(missing[0], missing[-1], f"{unit} missing hours")
    if rows + len(missing) != len(hours_between(FIRST_HOUR, LAST_HOUR)):
        raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", f"{unit}: its first collection's rows and missing hours do not cover the window")
    summary["missing"] = missing
    instant = None
    if record["persisted"] != run.NOT_PERSISTED:  # re-review 5 (H1): the rows' instant, as the unit's intent names it
        instant = Intent(store, SOURCE, unit).ingested_at(summary["rows_sha256"])
        if instant is None:
            raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", f"{unit}: its first collection's intent is missing, or names other rows")
    summary["part"] = (frozenset(set(hours_between(FIRST_HOUR, LAST_HOUR)) - set(missing)), summary["rows_sha256"], instant)
    return record, summary


def _count(value: Any, most: int) -> bool:
    return type(value) is int and 0 <= value <= most


def _sha256(value: Any) -> bool:
    return isinstance(value, str) and _SHA256.fullmatch(value) is not None


def missing_hours_unit(ctx: run.RunContext, unit: str) -> run.UnitOutput:
    """A venue's missing hours requested once more (owner ruling 2026-12-12), one adapter call per run of them."""

    # re-review 6 (H1): a persisting re-request needs its first collection persisted, with its intent's instant
    _, first = _first_collection(ctx.store, unit, persisted=ctx.connect is not None)
    runs = runs_of(first["missing"])
    intent = Intent(ctx.store, MISSING_SOURCE, unit)
    spec, rows, rounded = read_hours(ctx.fetcher(), unit, runs, "holdout missing hours")
    returned = [row["timestamp"] for row in rows]
    summary = {
        "venue": spec.venue.venue_id,
        "series": spec.series.name,
        "rows": len(rows),
        "rows_sha256": rows_digest(rows),
        "rounded_values": rounded,  # owner ruling 2026-12-16: a count, no value
        "requested_hours": _hours_spelled(first["missing"]),
        "returned_hours": _hours_spelled(returned),
        "still_missing_hours": _hours_spelled([hour for hour in first["missing"] if hour not in set(returned)]),
    }
    return run.UnitOutput({}, summary, lambda c, at: persist_holdout_rows(c, at, spec, rows, runs, before=(first["part"],), intent=intent))


HOLDOUT_SOURCES: dict[str, run.Source] = {
    SOURCE: run.Source(lambda: tuple(sorted(VENUES)), first_collection_unit, TABLE),
    MISSING_SOURCE: run.Source(lambda: tuple(sorted(VENUES)), missing_hours_unit, TABLE),
}


@contextmanager
def registered_sources() -> Iterator[None]:
    """RBT-003's run machinery takes its sources from ``backfill_run.SOURCES``; this collection's two are added for the
    length of the collection only, never in the holdout run's process, and the file stays unchanged."""

    if set(HOLDOUT_SOURCES) & set(run.SOURCES):
        raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", "the holdout sources are already registered")
    run.SOURCES.update(HOLDOUT_SOURCES)
    try:
        yield
    finally:
        for name in HOLDOUT_SOURCES:
            run.SOURCES.pop(name, None)


class HoldoutEvidenceStore(run.EvidenceStore):
    """RBT-003's evidence store, its units under ``research_backtest_v2/holdout_collection``."""

    def __init__(self, root: Path, *, public_repository: Path) -> None:
        super().__init__(root, public_repository=public_repository)
        self.base = self.root / STORE_LAYOUT


class AttemptJournal:
    """One attempt's value-free journal (review C4, re-review 1): a line per response, written and flushed to disk as
    the response arrives, before anything reads it (its URL, receipt instant, status, size and SHA-256, or the type of
    the failure that left no response), then the attempt's outcome (the report's status, a refusal's code, or an
    exception's type, digits masked). It lies in the holdout store's ``attempts``, numbered and never overwritten,
    and is never a marker of the unit. A process killed after a response leaves the lines written before."""

    def __init__(self, ctx: run.RunContext, source: str, unit: str) -> None:
        self.ctx, self.source, self.unit = ctx, source, unit
        self.descriptor: int | None = None
        self.path: Path | None = None
        self.torn = False  # re-review 7 (I1): a line written only in part
        self.lost = False  # re-review 10 (K1): a failure line never appended
        self.appended: Any = None  # the last line appended whole

    def _open(self) -> int:
        if self.descriptor is None:
            directory = self.ctx.store.base / ATTEMPTS
            self.ctx.store._real_directory(directory, create=True)
            number = 0
            while True:
                path = directory / f"{self.source}.{self.unit}.{number:04d}.jsonl"
                if not (path.exists() or path.is_symlink()):
                    try:  # re-review 5 (E1): written as a partial journal, renamed only once whole and synced
                        self.descriptor = os.open(Path(f"{path}.partial"), os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_APPEND, 0o644)
                        self.path = path
                        break
                    except FileExistsError:
                        pass
                number += 1
            self._line({"collection_version": COLLECTION_VERSION, "source": self.source, "unit": self.unit, "started_at": iso(self.ctx.clock())})
        return self.descriptor

    def _line(self, record: Mapping[str, Any]) -> None:
        if self.torn:  # re-review 9 (I1): a torn journal takes no further line, so it stays torn
            raise BackfillRefused("PROVIDER_RESPONSE_REFUSED", f"{self.source} {self.unit}: the attempt's journal is torn")
        try:
            descriptor = self._open()
            data = tr.canonical_json_bytes(record) + b"\n"
            self.torn = True  # re-reviews 7 to 9 (I1): torn until the whole line is written, whatever stops it
            _write_all(descriptor, data)  # re-review 2 (E1): the whole line
            self.torn = False
            self.appended = record
            os.fsync(descriptor)
        except OSError:
            raise BackfillRefused("PROVIDER_RESPONSE_REFUSED", f"{self.source} {self.unit}: the attempt's journal could not be written") from None

    def _failure_line(self, record: dict[str, Any]) -> None:
        """A failure's line, best-effort, so the failure itself goes on unchanged (re-review 9). A line never appended
        whole leaves the journal lost, so it is never finished (re-review 10, K1); one appended but unsynced is
        covered by a later sync, and by the footer's digest."""

        self.appended = None
        try:
            self._line(record)
        except BackfillRefused:
            if self.appended is not record:
                self.lost = True

    def _answer(self, kind: str, url: str, status: Any, body: Any) -> None:
        self._line(
            {
                "kind": kind,
                "url": url,
                "received_at": iso(self.ctx.clock()),
                "status": status,
                "size": len(body) if isinstance(body, bytes) else None,
                "sha256": sha256_hex(body) if isinstance(body, bytes) else None,
            }
        )

    def opener(self, open_: Callable[..., Any]) -> Callable[..., Any]:
        """RBT-003's transport's ``opener``, with every HTTP exchange journaled as it ends, each retried one included
        (re-review 2, C4): its status, size and SHA-256, or the type of the failure that left no answer. The answer
        is passed on unchanged: the same status, URL and body, and an error with its own headers and body. An answer
        from another URL is journaled and passed on unread, for the transport to refuse as it does (re-review 3); an
        error from another URL, which the transport would read, is journaled and refused unread (re-review 4)."""

        import urllib.error

        from btc_predictor.research_backtest.backfill_transport import _read_error_body

        def journaled(request: Any, timeout: float) -> Any:
            url = request.full_url
            try:
                with open_(request, timeout=timeout) as response:
                    status, answered = response.status, getattr(response, "url", None)
                    if answered is not None and answered != url:  # re-review 3 (F1): refused by the transport, unread
                        self._line({"kind": "exchange", "url": url, "received_at": iso(self.ctx.clock()), "status": status, "answered_by_another_url": True})
                        return _Answered(status, answered, b"")
                    body = response.read()
            except urllib.error.HTTPError as error:
                if getattr(error, "filename", url) != url:  # re-review 4 (F1): another URL's error, refused unread
                    self._line({"kind": "exchange", "url": url, "received_at": iso(self.ctx.clock()), "status": error.code, "answered_by_another_url": True})
                    raise BackfillRefused(
                        "PROVIDER_RESPONSE_REFUSED", "the response is not the requested URL's (a redirect is never followed)"
                    ) from None
                body = _read_error_body(error)
                self._answer("exchange", url, error.code, body)
                raise urllib.error.HTTPError(error.url, error.code, error.msg, error.hdrs, io.BytesIO(body)) from None
            except BaseException as failure:
                self._failure_line({"kind": "exchange", "url": url, "received_at": iso(self.ctx.clock()), "no_response": type(failure).__name__})
                raise
            self._answer("exchange", url, status, body)
            return _Answered(status, answered, body)

        return journaled

    def transport(self, send: Any) -> Any:
        """``send``, with every response journaled as it arrives."""

        def journaled(url: str, headers: Any) -> Any:
            try:
                response = send(url, headers)
            except BaseException as failure:
                self._failure_line({"kind": "received", "url": url, "received_at": iso(self.ctx.clock()), "no_response": type(failure).__name__})
                raise
            self._answer("received", url, getattr(response, "status", None), getattr(response, "body", None))
            return response

        return journaled

    def close(self, outcome: str, detail: str = "") -> None:
        if self.descriptor is None and outcome == "SKIPPED":
            return  # a skipped unit sends nothing
        if self.torn or self.lost:  # re-reviews 7 and 10 (I1, K1): kept under its partial name, never finished
            if self.descriptor is not None:
                os.close(self.descriptor)
                self.descriptor = None
            return
        descriptor = self._open()
        try:  # re-review 6 (E1): the digest of every byte the journal holds, read back through its descriptor
            held = _read_back(descriptor)
        except OSError:
            raise BackfillRefused("PROVIDER_RESPONSE_REFUSED", f"{self.source} {self.unit}: the attempt's journal could not be written") from None
        line: dict[str, Any] = {"outcome": outcome, "detail": run.masked(detail), "journal_sha256": sha256_hex(held)}
        if outcome == "DONE":  # re-review 4 (E1): the completion this attempt wrote, by its digest
            line["done_sha256"] = _done_digest(self.ctx.store, self.source, self.unit)
        self._line(line)  # re-review 5 (E1): naming the digest of every line before it
        self.descriptor = None
        os.close(descriptor)
        assert self.path is not None
        partial = Path(f"{self.path}.partial")
        try:  # re-review 5 (E1): only a whole, synced journal is finished; re-review 7 (I2): by a link, never over a file
            os.link(partial, self.path, follow_symlinks=False)
        except OSError:
            raise BackfillRefused("PROVIDER_RESPONSE_REFUSED", f"{self.source} {self.unit}: the attempt's journal could not be finished") from None
        try:
            _fsync_directory(self.path.parent)
        except OSError:  # re-review 6 (E1): never finished unless durably so; the link is undone
            with contextlib.suppress(OSError):
                os.unlink(self.path)
            raise BackfillRefused("PROVIDER_RESPONSE_REFUSED", f"{self.source} {self.unit}: the attempt's journal could not be finished") from None
        with contextlib.suppress(OSError):  # the finished name holds it; the partial name goes
            os.unlink(partial)
            _fsync_directory(self.path.parent)


class _Answered:
    """An HTTP answer read once, passed on to RBT-003's transport as the opener's own would be."""

    def __init__(self, status: Any, url: Any, body: bytes) -> None:
        self.status, self.body = status, body
        if url is not None:
            self.url = url

    def read(self) -> bytes:
        return self.body

    def __enter__(self) -> _Answered:
        return self

    def __exit__(self, *exception: Any) -> bool:
        return False


def _done_digest(store: run.EvidenceStore, source: str, unit: str) -> str | None:
    path = store.unit_dir(source, unit) / run.DONE_FILE
    return sha256_hex(path.read_bytes()) if not path.is_symlink() and path.is_file() else None


def completing_journal(store: run.EvidenceStore, source: str, unit: str) -> Path | None:
    """Re-reviews 3 to 5 (E1): the whole journal of a completed unit's completing attempt, or ``None``. It is a
    finished journal, renamed from its partial name once its last line was synced, whose last line is the ``DONE``
    outcome naming the digest of every line before it and of the unit's ``DONE.json`` as it stands, and whose
    received responses are the unit's own retrievals, digest for digest. An earlier attempt's journal, a dry run's
    included, names another completion; a journal with a line removed, another digest."""

    found = store.completed(source, unit)
    done = _done_digest(store, source, unit)
    if found is None or done is None:
        return None
    try:
        digests = [item["sha256"] for item in json.loads(found[1]["retrievals.json"])]
    except (KeyError, TypeError, ValueError):
        return None
    directory = store.base / ATTEMPTS
    if directory.is_symlink() or not directory.is_dir():
        return None
    try:  # re-review 6 (E1): a finished journal counts once its name is durable
        _fsync_directory(directory)
    except OSError:
        return None
    for path in sorted(directory.glob(f"{source}.{unit}.*.jsonl")):
        if path.is_symlink() or not path.is_file():
            continue
        data = path.read_bytes()
        body, _, footer = data.rstrip(b"\n").rpartition(b"\n")
        try:
            lines = [json.loads(line) for line in data.splitlines()]
            last = json.loads(footer)
        except ValueError:
            continue
        whole = last.get("journal_sha256") == sha256_hex(body + b"\n" if body else b"") and data.endswith(b"\n")
        if whole and last.get("outcome") == "DONE" and last.get("done_sha256") == done and [line.get("sha256") for line in lines if line.get("kind") == "received"] == digests:
            return path
    return None


def attempt(ctx: run.RunContext, source: str, unit: str) -> run.UnitReport:
    """RBT-003's ``run_unit`` on one unit, its every response journaled as it arrives (review C4, re-reviews 1 and 2):
    each HTTP exchange, where the transport has an ``opener``, and each response the fetcher receives."""

    journal, send = AttemptJournal(ctx, source, unit), ctx.transport
    opener = getattr(send, "opener", None)
    if opener is not None:
        send.opener = journal.opener(opener)
    ctx.transport = journal.transport(send)
    try:
        report = run.run_unit(ctx, source, unit)
    except BaseException as stopped:
        journal.close(type(stopped).__name__, str(stopped))
        raise
    finally:
        ctx.transport = send
        if opener is not None:
            send.opener = opener
    journal.close(report.status, report.detail)
    if journal.lost and report.status != "REFUSED":  # re-review 10 (K1): seen now, not only at the retry and the build
        return run.UnitReport(source, unit, "REFUSED", "PROVIDER_RESPONSE_REFUSED: the attempt's journal lost a failure's line; reconcile it by hand")
    if report.status == "SKIPPED" and completing_journal(ctx.store, source, unit) is None:  # re-review 3 (E1)
        return run.UnitReport(source, unit, "REFUSED", "PROVIDER_REQUEST_MISMATCH: the unit is complete, but its completing attempt has no whole journal; reconcile it by hand")
    return report


@contextlib.contextmanager
def exclusive(store: run.EvidenceStore) -> Any:
    """Re-review 7 (I2): the store held by one holdout command at a time, through an exclusive lock on a file of the
    holdout store, released when the command ends or its process does. A second command refuses."""

    store._real_directory(store.base, create=True)
    descriptor = os.open(store.base / LOCK_FILE, os.O_RDONLY | os.O_CREAT | os.O_NOFOLLOW, 0o644)  # re-review 8 (J2): a lock needs no write
    try:
        os.fchmod(descriptor, 0o644)  # re-review 8 (J2): reopenable, whatever the umask made it
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", "another holdout command holds the store; one runs at a time") from None
        yield
    finally:
        os.close(descriptor)


def collect(ctx: run.RunContext, *, stop_on_refusal: bool = True) -> list[run.UnitReport]:
    """Every venue's first collection, then every venue's re-request, as RBT-003's ``run`` takes its units, each
    attempt journaled; refused while the guard is shut."""

    tr.require_holdout_open()
    if not isinstance(ctx.store, HoldoutEvidenceStore):
        raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", "the holdout collection writes its evidence to the holdout evidence store")
    reports: list[run.UnitReport] = []
    with exclusive(ctx.store), registered_sources():  # re-review 7 (I2): one collection at a time
        for source in (SOURCE, MISSING_SOURCE):
            for unit in HOLDOUT_SOURCES[source].units():
                report = attempt(ctx, source, unit)
                reports.append(report)
                if report.status != "SKIPPED":
                    ctx.out(f"{report.status:8} {source} {unit} {report.detail}")
                if report.status == "REFUSED" and stop_on_refusal:
                    return reports
    return reports


# --- the read-back and the holdout input files ---------------------------------------------------------------------


def read_holdout_rows(connection: Any) -> dict[str, tuple[OhlcvBar, ...]]:
    """Every venue's holdout bars from one read-only transaction, the owners' records, in key order. Every row of
    ``raw.btc_ohlcv`` in the holdout window must be one of the three series', or the read refuses."""

    if connection.execute(reader.READ_ONLY_STATEMENT).scalar_one() != "on":
        raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", "the holdout's read-back reads only through a read-only transaction")
    rows = {}
    for unit, spec in sorted(VENUES.items()):
        result = connection.execute(holdout_statement(spec.series)).mappings().all()
        rows[unit] = reader.sorted_records(spec.series, (reader.owner_record(spec.series, row) for row in result))
    held = connection.execute(window_count_statement()).scalar_one()
    if held != sum(len(bars) for bars in rows.values()):
        raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", "raw.btc_ohlcv holds holdout-window rows of another series than the three venues'")
    return rows


def _completed_units(store: run.EvidenceStore) -> dict[str, dict[str, Any]]:
    """Each venue's completed first collection and re-request, with what their summaries and DONE records say."""

    units = {}
    for unit in sorted(VENUES):
        journals = {}
        for source in (SOURCE, MISSING_SOURCE):
            journal = completing_journal(store, source, unit)  # re-review 3 (E1)
            if journal is None:
                raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"{source} {unit}: its completing attempt has no whole journal")
            journals[source] = sha256_hex(journal.read_bytes())
        record, first = _first_collection(store, unit, persisted=True)
        found = store.completed(MISSING_SOURCE, unit)
        if found is None:
            raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"{unit}: its re-request of missing hours is not complete")
        again_record, files = found
        again = _re_request_summary(store, unit, files, first)
        if again_record["persisted"] != {TABLE: again["rows"]}:
            raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"{unit}: its re-request is not persisted")
        units[unit] = {
            "first": first,
            "again": again,
            "first_done_sha256": sha256_hex(store.unit_dir(SOURCE, unit).joinpath(run.DONE_FILE).read_bytes()),
            "again_done_sha256": sha256_hex(store.unit_dir(MISSING_SOURCE, unit).joinpath(run.DONE_FILE).read_bytes()),
            "first_journal_sha256": journals[SOURCE],  # re-review 5 (E1): verify sees any later change
            "again_journal_sha256": journals[MISSING_SOURCE],
        }
    return units


def _re_request_summary(store: run.EvidenceStore, unit: str, files: Mapping[str, bytes], first: Mapping[str, Any]) -> dict[str, Any]:
    """Review C7: a venue's re-request summary, exactly a partition of its first collection's missing hours into the
    hours returned and the hours still missing, in order, with its rows, its rows' digest and its venue and series."""

    spec = VENUES[unit]
    try:
        again = json.loads(files["summary.json"])
        requested = [datetime.fromisoformat(text) for text in again["requested_hours"]]
        returned = [datetime.fromisoformat(text) for text in again["returned_hours"]]
        still = [datetime.fromisoformat(text) for text in again["still_missing_hours"]]
    except (KeyError, TypeError, ValueError):
        raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"{unit}: its re-request's summary is not one") from None
    spelled = all(_hours_spelled(hours) == again[name] for hours, name in ((requested, "requested_hours"), (returned, "returned_hours"), (still, "still_missing_hours")))
    partition = (
        requested == first["missing"]
        and returned == sorted(set(returned))
        and set(returned) <= set(requested)
        and still == [hour for hour in requested if hour not in set(returned)]
    )
    identity = (again.get("venue"), again.get("series")) == (spec.venue.venue_id, spec.series.name)
    if not (spelled and partition and identity and type(again.get("rows")) is int and again["rows"] == len(returned) and _sha256(again.get("rows_sha256")) and _count(again.get("rounded_values"), len(VALUE_FIELDS) * len(returned))):
        raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"{unit}: its re-request's summary is not a partition of its first collection's missing hours")
    instant = Intent(store, MISSING_SOURCE, unit).ingested_at(again["rows_sha256"])  # re-review 5 (H1)
    if instant is None:
        raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"{unit}: its re-request's intent is missing, or names other rows")
    again["part"] = (frozenset(returned), again["rows_sha256"], instant)
    return again


def holdout_files(store: run.EvidenceStore, connection: Any) -> tuple[dict[str, bytes], dict[str, Any]]:
    """The three holdout input files, read back, and the collection's facts, checked against the collection.

    Each venue's bars read back must be exactly the hours its first collection returned and its re-request returned,
    no other, with exactly the values each unit's summary binds by its digest (review C1). Each file is the venue's
    series in the frozen dataset's encoding: ``input_file_bytes``, deterministically gzipped, as the freeze names it.
    """

    units = _completed_units(store)
    rows = read_holdout_rows(connection)
    files, venues = {}, {}
    for unit, spec in sorted(VENUES.items()):
        done, bars = units[unit], rows[unit]
        if not held_state(bars, (done["first"]["part"], done["again"]["part"])) or len(bars) != done["first"]["rows"] + done["again"]["rows"]:
            raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"{unit}: the bars read back are not the hours, values and instants its collection wrote")
        name = tr.holdout_input_file(spec.venue.venue_id)
        files[name] = run.deterministic_gzip(build.input_file_bytes(spec.series, bars))
        venues[spec.venue.venue_id] = {
            "unit": unit,
            "file": name,
            "sha256": sha256_hex(files[name]),
            "size": len(files[name]),
            "rows": len(bars),
            "first_collection": {
                "rows": done["first"]["rows"],
                "missing_hours": done["first"]["missing_hours"],
                "rounded_values": done["first"]["rounded_values"],
                "done_sha256": done["first_done_sha256"],
                "journal_sha256": done["first_journal_sha256"],
            },
            "re_request": {
                "rows": done["again"]["rows"],
                "still_missing_hours": done["again"]["still_missing_hours"],
                "rounded_values": done["again"]["rounded_values"],
                "done_sha256": done["again_done_sha256"],
                "journal_sha256": done["again_journal_sha256"],
            },
        }
    return files, venues


def collection_record(venues: Mapping[str, Any], coverage: Mapping[str, Any], *, ticket: str, code_commit: str) -> bytes:
    """The value-free collection record: the window, each venue's file, digest, size, rows, coverage (the holdout run
    loader's own summary, gap spans included), and its two units' counts, still-missing hours and DONE digests."""

    return tr.canonical_json_bytes(
        {
            "collection_version": COLLECTION_VERSION,
            "ticket": ticket,
            "code_commit": code_commit,
            "freeze_id": tr.FREEZE_ID,
            "window": v1.HOLDOUT_WINDOW.as_record(),
            "first_hour": iso(FIRST_HOUR),
            "last_hour": iso(LAST_HOUR),
            "route": "BTC-020 venue providers through RBT-003's logged fetcher, bounded to the holdout window; persisted by "
            "collect_btc_ohlcv into raw.btc_ohlcv; read back read-only (owner ruling on RBT-106, 2026-12-12)",
            "venues": {venue: {**record, "coverage": coverage[venue]["coverage"]} for venue, record in sorted(venues.items())},
        }
    )


def check_with_loader(files: Mapping[str, bytes], frozen: tr.FrozenVenueBars, *, staging: Path) -> dict[str, Any]:
    """The holdout inputs' coverage, as the holdout run's own loader finds it (``loaded_with_loader``)."""

    return dict(loaded_with_loader(files, frozen, staging=staging).holdout_inputs)


def loaded_with_loader(files: Mapping[str, bytes], frozen: tr.FrozenVenueBars, *, staging: Path) -> tr.FrozenVenueBars:
    """The holdout run's own loader on the files, in a throwaway copy of their place, with the frozen development
    bars, as the run will read them: its refusals (encoding, venue, window, completeness), its coverage and the joined
    bars, before anything is written to the store. The copy lies in ``staging``, inside the private store, never in
    the system's temporary directory (review C3)."""

    with tempfile.TemporaryDirectory(dir=staging) as scratch:
        place = Path(scratch) / tr.HOLDOUT_INPUTS
        place.mkdir(parents=True)
        for name, data in files.items():
            (place / name).write_bytes(data)
        joined = tr.load_holdout_bars(Path(scratch), frozen)
    return joined


# --- the command line ----------------------------------------------------------------------------------------------


def _inputs_held(staged: Path, names: Sequence[str]) -> bool:
    """The holdout inputs as ``build`` leaves them (re-review 1): a real, read-only directory holding exactly
    ``names``, each a read-only regular file with one link, so nothing rewrites them through the run's reads."""

    try:
        if staged.is_symlink() or not staged.is_dir() or stat.S_IMODE(staged.stat().st_mode) != 0o555:
            return False
        if sorted(path.name for path in staged.iterdir()) != sorted(names):
            return False
        held = [(staged / name).lstat() for name in names]
    except OSError:
        return False
    return all(stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o444 and info.st_nlink == 1 for info in held)


def _made(store: HoldoutEvidenceStore, repository: Path) -> tuple[dict[str, bytes], dict[str, Any], tr.FrozenVenueBars, str]:
    """The holdout input files, their venues' records and the bars the holdout run's own loader joins from them,
    made from the database's rows and the collection's evidence, at this checkout's code commit."""

    code = build.code_commit(repository)
    frozen = tr.load_frozen_venue_bars(run.EvidenceStore(store.root, public_repository=repository))  # RBT-003's own store
    with build.read_only_connection() as connection:
        files, venues = holdout_files(store, connection)
    store._real_directory(store.base, create=True)
    joined = loaded_with_loader(files, frozen, staging=store.base)  # review C3: inside the private store
    return files, venues, joined, code


def verified_collection(
    store: HoldoutEvidenceStore, repository: Path, *, ticket: str
) -> tuple[bool, bytes | None, str, tr.FrozenVenueBars]:
    """``verify``'s check: the files and the collection record made again, byte for byte, from the database and the
    evidence, with this run's ticket and this checkout's code commit, which must be the build's exactly (re-review 1:
    the commit is anchored by the checkout, never by the record under test), and the inputs still read-only. Returns
    whether they are, the verified record's bytes, the code commit and the joined bars."""

    files, venues, joined, code = _made(store, repository)
    staged = store.root / tr.HOLDOUT_INPUTS
    names = [*files, COLLECTION_FILE]
    expected = collection_record(venues, dict(joined.holdout_inputs), ticket=ticket, code_commit=code)
    same = _inputs_held(staged, names) and all(_stored(staged / name) == data for name, data in [*files.items(), (COLLECTION_FILE, expected)])
    return same, (expected if same else None), code, joined


def freeze_binding(store_root: Path, repository: Path) -> dict[str, str]:
    """The binding the frozen runner gives the holdout plan, taken as it takes it (re-review 2, D3): the freeze's
    public record, its digest file and its private copy must agree byte for byte, and the binding is the record's id
    and digest. The run checks its loaded modules against the record itself; this process is not the run."""

    public_directory = repository / publication.PUBLIC_DIRECTORY
    paths = (
        public_directory / tr.freeze_file(tr.FREEZE_ID),
        public_directory / tr.freeze_digest_file(tr.FREEZE_ID),
        tr.freeze_directory(store_root, tr.FREEZE_ID) / tr.FREEZE_FILE,
    )
    held = [_stored(path) for path in paths]
    if any(data is None for data in held):
        raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"freeze {tr.FREEZE_ID}'s public record, digest file or private copy is not there")
    artifact, digest_line, private = held
    if private != artifact or digest_line != f"{sha256_hex(artifact)}  {tr.freeze_file(tr.FREEZE_ID)}\n".encode():
        raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"freeze {tr.FREEZE_ID}'s public record, its digest and its private copy do not agree")
    return {"freeze_id": tr.FREEZE_ID, "sha256": sha256_hex(artifact)}


def plan_binds_the_collection(store_root: Path, repository: Path, joined: tr.FrozenVenueBars, *, ticket: str, code: str) -> bool:
    """Review C6, re-reviews 1 and 2: the holdout plan's planned ledger is, byte for byte, the one the frozen runner
    writes from the verified inputs: the freeze's holdout plan and plan id, this ticket and code commit, the holdout
    window, and the identity of the verified bars under the freeze's exact binding. No file the ledger names is
    opened."""

    planned_bytes = _stored(tr.plan_directory(store_root, tr.HOLDOUT_PLAN_ID) / tr.PLANNED_FILE)
    if planned_bytes is None:
        raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"plan {tr.HOLDOUT_PLAN_ID}'s planned ledger is not in the store")
    plan = tr.holdout_plan()
    bound = replace(joined, freeze=freeze_binding(store_root, repository))
    _, expected = tr.planned_ledger(plan, tr.plan_identity(bound, plan), plan_id=tr.HOLDOUT_PLAN_ID, ticket=ticket, code_commit=code, window=v1.HOLDOUT_WINDOW)
    return planned_bytes == expected


def _open_store_directory(root: Path, parts: Sequence[str], *, create: bool = True) -> int:
    """A descriptor of ``root / parts``, opened from the store's root down, each directory without following a link,
    the missing ones made when ``create`` (re-review 2, D2)."""

    try:
        descriptor = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError:  # re-review 5 (H2): a root that cannot be opened is refused like any other
        raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", "the evidence store's root is not a real directory") from None
    try:
        for part in parts:
            if create:
                try:
                    os.mkdir(part, 0o755, dir_fd=descriptor)
                    os.chmod(part, 0o755, dir_fd=descriptor)  # re-review 6 (F2): whatever the umask
                except FileExistsError:
                    pass
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
    except OSError:
        os.close(descriptor)
        raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", f"{Path(*parts)} is not a real directory of the evidence store") from None
    return descriptor


def _still_in_store(store: run.EvidenceStore, parts: Sequence[str], descriptor: int) -> bool:
    """Whether the directory ``descriptor`` holds is still the one at ``parts`` from the store's root, walked again
    without following a link (re-review 3, D2): a directory moved, or a link put in its place, is not."""

    try:
        again = _open_store_directory(store.root, parts, create=False)
    except (BackfillRefused, OSError):  # re-review 5 (H2)
        return False
    try:
        held, found = os.fstat(descriptor), os.fstat(again)
        return (held.st_dev, held.st_ino) == (found.st_dev, found.st_ino)
    finally:
        os.close(again)


def _remove_written(directory: int, written: Mapping[str, tuple[int, int]]) -> None:
    """Re-review 4 (G1): the files this write created, removed through the descriptor of the directory it created:
    every entry that is one of them, by its device and inode, under whatever name it now has, and never another file,
    one put at a written name since included. The directory stays wherever it was moved."""

    os.fchmod(directory, 0o755)
    identities = set(written.values())
    for entry in os.scandir(directory):
        found = entry.stat(follow_symlinks=False)
        if (found.st_dev, found.st_ino) in identities:
            os.unlink(entry.name, dir_fd=directory)


def _remove_own_directory(parent: int, names: Sequence[str], directory: int) -> None:
    """Re-review 8 (J1): the emptied directory this write made, removed from ``parent`` under whichever of ``names``
    holds it, only while that name holds the very directory (its device and inode), so a retry is not refused."""

    held = os.fstat(directory)
    for name in names:
        try:
            found = os.stat(name, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            continue
        if (found.st_dev, found.st_ino) == (held.st_dev, held.st_ino):
            with contextlib.suppress(OSError):
                os.rmdir(name, dir_fd=parent)
            return


def write_once(store: run.EvidenceStore, relative: Path, files: Mapping[str, bytes]) -> None:
    """Re-review 2 (D2): ``files`` written once, read-only, into ``relative``, a new directory of the store, through
    directory descriptors opened from the store's root down without following a link, so no path changed after a
    check takes them elsewhere. They go into a fresh partial directory, each file synced, made read-only with it, and
    then renamed into place. A directory or a partial one already there refuses; a partial one is reconciled by
    hand. Re-review 3: the modes are set on the descriptors, whatever the umask (F2). Re-reviews 3 and 4 (D2, G1):
    once the files are renamed into place, the store's root is walked again, without following a link, down to the
    new directory itself, which must be the very directory written into; otherwise the files written are removed by
    their identity through its descriptor, and the write refuses."""

    parent = _open_store_directory(store.root, relative.parent.parts)
    try:
        name, partial = relative.name, relative.name + ".partial"
        for entry in (name, partial):
            try:
                os.stat(entry, dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                continue
            raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"{relative.parent / entry} exists; it is never rewritten")
        os.mkdir(partial, 0o755, dir_fd=parent)
        try:  # re-review 6 (F2): usable whatever the umask, or removed
            os.chmod(partial, 0o755, dir_fd=parent)
            directory = os.open(partial, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
        except OSError:
            os.rmdir(partial, dir_fd=parent)
            raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", f"{relative.parent / partial} could not be opened; nothing is kept") from None
        try:
            written: dict[str, tuple[int, int]] = {}
            for file_name, data in sorted(files.items()):
                descriptor = os.open(file_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o444, dir_fd=directory)
                try:
                    info = os.fstat(descriptor)
                    written[file_name] = (info.st_dev, info.st_ino)
                    _write_all(descriptor, data)
                    os.fchmod(descriptor, 0o444)  # re-review 3 (F2): never the umask's
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
            os.fchmod(directory, 0o555)
            os.fsync(directory)
            try:  # re-reviews 5 and 8 (H2, J1): the rename and anything after it go through the rollback
                os.rename(partial, name, src_dir_fd=parent, dst_dir_fd=parent)
                os.fsync(parent)
                placed = _still_in_store(store, (*relative.parent.parts, name), directory)
            except BaseException:
                _remove_written(directory, written)
                _remove_own_directory(parent, (name, partial), directory)
                raise
            if not placed:
                _remove_written(directory, written)
                _remove_own_directory(parent, (name, partial), directory)  # re-review 9 (J1)
                raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", f"{relative} moved out of the evidence store while it was written; nothing is kept")
        finally:
            os.close(directory)
    finally:
        os.close(parent)


def holdout_record(store_root: Path, repository: Path, collection: bytes, code: str, *, ticket: str) -> tuple[bytes, str]:
    """The private closure record (owner ruling 2026-12-13): the classification word with its preregistered rule, the
    per-venue comparisons it rests on, V8 section 15's named limitations beside them, and the digests of the report,
    its public index, the planned ledger and the verified collection record. It is value-bearing and private.

    Re-review 1: the report is made again from the plan's stored results by the frozen report function, at this code
    commit, and must be the stored report and its public index byte for byte, with nothing else beside it, as
    ``verify-report`` requires; the word is taken from the bytes made again, never from a file read alone. Returns the
    record and the word."""

    tr.require_holdout_open()
    plan_id = tr.HOLDOUT_PLAN_ID
    reports = tr.report_directory(store_root, plan_id)
    stored_report = _stored(reports / tr.HOLDOUT_REPORT_FILE)
    stored_index = _stored(repository / publication.PUBLIC_DIRECTORY / tr.report_index_file(plan_id))
    if stored_report is None or stored_index is None or reports.is_symlink() or sorted(path.name for path in reports.iterdir()) != [tr.HOLDOUT_REPORT_FILE]:
        raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"plan {plan_id}'s report, alone in its directory, or its public index is not there")
    report_ticket, snapshot = tr._stored_report_inputs(stored_report, plan_id)
    remade, index = tr.holdout_report(store_root, plan_id, ticket=report_ticket, code_commit=code, snapshot=snapshot)
    if remade != stored_report or index != stored_index or report_ticket != ticket:
        raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"plan {plan_id}'s stored report or its index is not the one its results make at this code commit")
    report = json.loads(remade)
    classification = report["classification"]
    word = classification["label"]
    if classification["rule"] != tr.HOLDOUT_RULE or word not in (tr.SUPPORTIVE, tr.CONTRADICTORY, tr.INCONCLUSIVE):  # unreachable
        raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"plan {plan_id}'s report names no word under the preregistered rule")
    record = {
        "record_version": RECORD_VERSION,
        "ticket": ticket,
        "code_commit": code,
        "plan_id": plan_id,
        "freeze_id": tr.FREEZE_ID,
        "word": word,
        "rule": tr.HOLDOUT_RULE,
        "classification": classification,
        "limitations": list(LIMITATIONS),
        "evidence_status": tr.HOLDOUT_EVIDENCE,
        "report_sha256": sha256_hex(remade),
        "report_index_sha256": sha256_hex(index),
        "planned_sha256": report["planned_sha256"],
        "collection_sha256": sha256_hex(collection),
    }
    return tr.canonical_json_bytes(record), word


def _store_command(args: argparse.Namespace, store: HoldoutEvidenceStore, repository: Path, out: Callable[[str], None]) -> int:
    """``build``, ``verify``, ``check-plan`` and ``record``, run while the command holds the store."""

    staged = store.root / tr.HOLDOUT_INPUTS
    if args.command == "build":
        files, venues, joined, code = _made(store, repository)
        if staged.exists() or staged.is_symlink():
            raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", "the holdout inputs exist; a build is never rewritten")
        record = collection_record(venues, dict(joined.holdout_inputs), ticket=args.ticket, code_commit=code)
        write_once(store, tr.HOLDOUT_INPUTS, {**files, COLLECTION_FILE: record})  # read-only, confined to the store
        out(f"holdout inputs: {len(files)} files and {COLLECTION_FILE} written read-only, collection record sha256 {sha256_hex(record)}")
        return 0
    same, collection, code, joined = verified_collection(store, repository, ticket=args.ticket)
    if args.command == "verify":
        out(f"holdout inputs: {'reproduced byte for byte' if same else 'NOT reproduced'}")
        return 0 if same else 1
    if collection is None:
        out("holdout inputs: NOT reproduced, so nothing is checked against them")
        return 1
    if args.command == "check-plan":  # review C6
        binds = plan_binds_the_collection(store.root, repository, joined, ticket=args.ticket, code=code)
        out(f"plan {tr.HOLDOUT_PLAN_ID}: {'binds the verified holdout inputs' if binds else 'does NOT bind the verified holdout inputs'}")
        return 0 if binds else 1
    destination = store.root / RECORD_LAYOUT / tr.HOLDOUT_PLAN_ID  # record: owner ruling 2026-12-13
    if destination.exists() or destination.is_symlink():
        raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"the closure record of {tr.HOLDOUT_PLAN_ID} exists; a record is never rewritten")
    if not plan_binds_the_collection(store.root, repository, joined, ticket=args.ticket, code=code):
        raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"plan {tr.HOLDOUT_PLAN_ID} does not bind the verified holdout inputs, so nothing is recorded")
    record, word = holdout_record(store.root, repository, collection, code, ticket=args.ticket)
    write_once(store, RECORD_LAYOUT / tr.HOLDOUT_PLAN_ID, {RECORD_FILE: record})  # re-review 2: confined to the store
    out(f"plan {tr.HOLDOUT_PLAN_ID}: {RECORD_FILE} (private) written; the classification word is {word}")
    return 0


def main(argv: Sequence[str] | None = None, *, out: Callable[[str], None] = print) -> int:
    from btc_predictor.research_backtest.backfill_sources import BackfillRefused as Refused
    from btc_predictor.research_backtest.dataset_reader import DatasetBuildRefused
    from btc_predictor.research_backtest.replay_inputs import ReplayInputRefused

    parser = argparse.ArgumentParser(prog="python -m btc_predictor.research_backtest.holdout_collect", description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("collect", "build", "verify", "check-plan", "record"))
    parser.add_argument("--store", required=True, type=Path, help="the private evidence repository's root (the run store)")
    parser.add_argument("--ticket", default="RBT-106")
    parser.add_argument("--no-persist", action="store_true", help="collect: write evidence only, persist nothing")
    parser.add_argument("--keep-going", action="store_true", help="collect: continue past a refused unit")
    args = parser.parse_args(argv)
    repository = build.PUBLIC_REPOSITORY
    try:
        tr.require_holdout_open()
        store = HoldoutEvidenceStore(args.store, public_repository=repository)
        if args.command == "collect":
            from btc_predictor.research_backtest.backfill_transport import UrllibTransport

            ctx = run.RunContext(transport=UrllibTransport(), store=store, connect=None if args.no_persist else run._write_engine_connect(), out=out)
            reports = collect(ctx, stop_on_refusal=not args.keep_going)
            counts = Counter(report.status for report in reports)
            out(f"units: {dict(counts)}")
            return 1 if counts.get("REFUSED") else 0
        with exclusive(store):  # re-review 7 (I2): one holdout command at a time
            return _store_command(args, store, repository, out)
    except (tr.TrendRunnerRefused, Refused, DatasetBuildRefused, ReplayInputRefused, publication.PublicationRefused) as error:
        out(f"refused: {error}")
        return 2


def _stored(path: Path) -> bytes | None:
    return path.read_bytes() if path.is_file() and not path.is_symlink() else None


if __name__ == "__main__":
    sys.exit(main())
