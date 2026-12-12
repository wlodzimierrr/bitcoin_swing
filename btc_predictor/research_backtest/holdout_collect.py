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
import json
import sys
from collections import Counter
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation, localcontext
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
from btc_predictor.research_backtest.backfill_kraken import fits_raw_numeric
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


def holdout_requester(fetcher: Fetcher, spec: HoldoutVenue, what: str) -> JsonRequester:
    """The adapter's JSON requester, read through ``fetcher`` and bounded to the holdout window.

    As RBT-003's requester: every JSON fraction is decoded as the exact decimal it spells; the response must have its
    venue's shape, each candle with the epoch the venue documents; and every candle must lie in the holdout window,
    or the response is refused. The rest of each row is the adapter's to check.
    """

    def request_json(url: str) -> Any:
        page = fetcher.fetch(url)
        try:
            with localcontext(_DECODING_CONTEXT):
                payload = json.loads(page.body, parse_float=Decimal, parse_constant=_no_constant)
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


def read_hours(fetcher: Fetcher, unit: str, runs: Sequence[tuple[datetime, datetime]], what: str) -> tuple[HoldoutVenue, tuple[Mapping[str, Any], ...]]:
    """One venue's candles for the given runs of hours, one adapter call per run, every value one ``raw.btc_ohlcv``
    holds exactly; an adapter's own refusal by its type only, never its text."""

    spec = VENUES.get(unit) if isinstance(unit, str) else None
    if spec is None:
        raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", f"no holdout collection is scheduled for {unit!r}")
    provider = spec.adapter(holdout_requester(fetcher, spec, f"{spec.venue.venue_id} {what}"))
    rows: list[Mapping[str, Any]] = []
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
            for name in VALUE_FIELDS:
                if not fits_raw_numeric(row[name]):
                    raise BackfillRefused(
                        "RESPONSE_SHAPE_REFUSED", f"{spec.venue.venue_id} {iso(row['timestamp'])}: its {name} is not a value raw.btc_ohlcv holds exactly"
                    )
        rows.extend(got)
    returned = [row["timestamp"] for row in rows]
    if len(set(returned)) != len(returned):  # unreachable: the runs are disjoint and the adapter keys rows by hour
        raise BackfillRefused("DUPLICATE_PROVIDER_RECORD", f"{spec.venue.venue_id}: an hour was returned twice")
    return spec, tuple(sorted(rows, key=lambda row: row["timestamp"]))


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


def persist_holdout_rows(
    connection: Any,
    ingested_at: datetime,
    spec: HoldoutVenue,
    rows: Sequence[Mapping[str, Any]],
    runs: Sequence[tuple[datetime, datetime]],
    *,
    held_before: int,
) -> dict[str, int]:
    """Persist one venue's rows through BTC-020's insert-only collector, one call per run, as RBT-003's re-request
    did. The venue's holdout window must hold exactly ``held_before`` rows first: none before the first collection,
    the first collection's rows before the re-request. So every row in it was collected here, and the rows read back
    are the rows collected."""

    held = connection.execute(holdout_count_statement(spec.series)).scalar_one()
    if held != held_before:
        raise BackfillRefused(
            "PROVIDER_REQUEST_MISMATCH", f"{spec.venue.venue_id}: raw.btc_ohlcv holds {held} holdout rows, not the {held_before} this collection expects"
        )
    recorded = RecordedOhlcvProvider(spec.venue.exchange, spec.venue.symbol, spec.venue.provider, rows=tuple(rows))
    persisted = 0
    for first, last in runs:
        result = collect_btc_ohlcv(recorded, connection, recorded.collection_request(first, last), ingested_at=ingested_at)
        if result.derived_bars:  # unreachable: the request asks for none
            raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", "the collection persisted a derived bar")
        persisted += len(result.raw_bars)
    if persisted != len(rows):
        raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", f"persisted {persisted} bars, not every row ({len(rows)})")
    return {TABLE: persisted}


# --- the two sources -----------------------------------------------------------------------------------------------


def _hours_spelled(hours: Sequence[datetime]) -> list[str]:
    return [iso(hour) for hour in hours]


def first_collection_unit(ctx: run.RunContext, unit: str) -> run.UnitOutput:
    """A venue's first collection: every hour of the holdout window, in one adapter call."""

    spec, rows = read_hours(ctx.fetcher(), unit, ((FIRST_HOUR, LAST_HOUR),), "holdout")
    returned = {row["timestamp"] for row in rows}
    missing = [hour for hour in hours_between(FIRST_HOUR, LAST_HOUR) if hour not in returned]
    summary = {
        "venue": spec.venue.venue_id,
        "series": spec.series.name,
        "rows": len(rows),
        "first_hour": iso(FIRST_HOUR),
        "last_hour": iso(LAST_HOUR),
        "missing_hours": _hours_spelled(missing),
    }
    return run.UnitOutput({}, summary, lambda c, at: persist_holdout_rows(c, at, spec, rows, ((FIRST_HOUR, LAST_HOUR),), held_before=0))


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
    if _hours_spelled(missing) != summary["missing_hours"] or missing != sorted(set(missing)):
        raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", f"{unit}: its first collection's missing hours are not canonical hours in order")
    if missing:
        require_holdout_request(missing[0], missing[-1], f"{unit} missing hours")
    if rows + len(missing) != len(hours_between(FIRST_HOUR, LAST_HOUR)):
        raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", f"{unit}: its first collection's rows and missing hours do not cover the window")
    summary["missing"] = missing
    return record, summary


def missing_hours_unit(ctx: run.RunContext, unit: str) -> run.UnitOutput:
    """A venue's missing hours requested once more (owner ruling 2026-12-12), one adapter call per run of them."""

    _, first = _first_collection(ctx.store, unit, persisted=False)  # a persisting re-request checks the rows held
    runs = runs_of(first["missing"])
    spec, rows = read_hours(ctx.fetcher(), unit, runs, "holdout missing hours")
    returned = [row["timestamp"] for row in rows]
    summary = {
        "venue": spec.venue.venue_id,
        "series": spec.series.name,
        "rows": len(rows),
        "requested_hours": _hours_spelled(first["missing"]),
        "returned_hours": _hours_spelled(returned),
        "still_missing_hours": _hours_spelled([hour for hour in first["missing"] if hour not in set(returned)]),
    }
    return run.UnitOutput({}, summary, lambda c, at: persist_holdout_rows(c, at, spec, rows, runs, held_before=first["rows"]))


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


def collect(ctx: run.RunContext, *, stop_on_refusal: bool = True) -> list[run.UnitReport]:
    """Every venue's first collection, then every venue's re-request; refused while the guard is shut."""

    tr.require_holdout_open()
    if not isinstance(ctx.store, HoldoutEvidenceStore):
        raise BackfillRefused("PROVIDER_REQUEST_MISMATCH", "the holdout collection writes its evidence to the holdout evidence store")
    with registered_sources():
        return run.run(ctx, [SOURCE, MISSING_SOURCE], stop_on_refusal=stop_on_refusal)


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
        record, first = _first_collection(store, unit, persisted=True)
        found = store.completed(MISSING_SOURCE, unit)
        if found is None:
            raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"{unit}: its re-request of missing hours is not complete")
        again_record, files = found
        again = json.loads(files["summary.json"])
        if again_record["persisted"] != {TABLE: again["rows"]} or again["requested_hours"] != _hours_spelled(first["missing"]):
            raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"{unit}: its re-request is not of its first collection's missing hours, or not persisted")
        units[unit] = {
            "first": first,
            "again": again,
            "first_done_sha256": sha256_hex(store.unit_dir(SOURCE, unit).joinpath(run.DONE_FILE).read_bytes()),
            "again_done_sha256": sha256_hex(store.unit_dir(MISSING_SOURCE, unit).joinpath(run.DONE_FILE).read_bytes()),
        }
    return units


def holdout_files(store: run.EvidenceStore, connection: Any) -> tuple[dict[str, bytes], dict[str, Any]]:
    """The three holdout input files, read back, and the collection's facts, checked against the collection.

    Each venue's bars read back must be exactly the hours its first collection returned and its re-request returned,
    and no other. Each file is the venue's series in the frozen dataset's encoding: ``input_file_bytes``,
    deterministically gzipped, as the freeze names it.
    """

    units = _completed_units(store)
    rows = read_holdout_rows(connection)
    files, venues = {}, {}
    for unit, spec in sorted(VENUES.items()):
        done, bars = units[unit], rows[unit]
        expected = (set(hours_between(FIRST_HOUR, LAST_HOUR)) - set(done["first"]["missing"])) | {
            datetime.fromisoformat(text) for text in done["again"]["returned_hours"]
        }
        if {bar.timestamp for bar in bars} != expected or len(bars) != done["first"]["rows"] + done["again"]["rows"]:
            raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", f"{unit}: the bars read back are not the hours its collection returned")
        name = tr.holdout_input_file(spec.venue.venue_id)
        files[name] = run.deterministic_gzip(build.input_file_bytes(spec.series, bars))
        venues[spec.venue.venue_id] = {
            "unit": unit,
            "file": name,
            "sha256": sha256_hex(files[name]),
            "size": len(files[name]),
            "rows": len(bars),
            "first_collection": {"rows": done["first"]["rows"], "missing_hours": done["first"]["missing_hours"], "done_sha256": done["first_done_sha256"]},
            "re_request": {
                "rows": done["again"]["rows"],
                "still_missing_hours": done["again"]["still_missing_hours"],
                "done_sha256": done["again_done_sha256"],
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


def check_with_loader(files: Mapping[str, bytes], frozen: tr.FrozenVenueBars) -> dict[str, Any]:
    """The holdout run's own loader on the files, in a throwaway copy of their place, with the frozen development
    bars, as the run will read them: its refusals (encoding, venue, window, completeness) and its coverage, before
    anything is written to the store."""

    import tempfile

    with tempfile.TemporaryDirectory() as scratch:
        place = Path(scratch) / tr.HOLDOUT_INPUTS
        place.mkdir(parents=True)
        for name, data in files.items():
            (place / name).write_bytes(data)
        joined = tr.load_holdout_bars(Path(scratch), frozen)
    return dict(joined.holdout_inputs)


# --- the command line ----------------------------------------------------------------------------------------------


def main(argv: Sequence[str] | None = None, *, out: Callable[[str], None] = print) -> int:
    from btc_predictor.research_backtest.backfill_sources import BackfillRefused as Refused
    from btc_predictor.research_backtest.dataset_reader import DatasetBuildRefused
    from btc_predictor.research_backtest.replay_inputs import ReplayInputRefused

    parser = argparse.ArgumentParser(prog="python -m btc_predictor.research_backtest.holdout_collect", description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("collect", "build", "verify"))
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
        code = build.code_commit(repository)
        frozen = tr.load_frozen_venue_bars(run.EvidenceStore(args.store, public_repository=repository))  # RBT-003's own store
        with build.read_only_connection() as connection:
            files, venues = holdout_files(store, connection)
        coverage = check_with_loader(files, frozen)
        record = collection_record(venues, coverage, ticket=args.ticket, code_commit=code)
        staged = store.root / tr.HOLDOUT_INPUTS
        if args.command == "build":
            if staged.exists() or staged.is_symlink():
                raise tr.TrendRunnerRefused("HOLDOUT_REFUSED", "the holdout inputs exist; a build is never rewritten")
            publication.publish({**files, COLLECTION_FILE: record}, {}, private=staged, repository=repository)
            out(f"holdout inputs: {len(files)} files and {COLLECTION_FILE} written, collection record sha256 {sha256_hex(record)}")
            return 0
        stored = {name: _stored(staged / name) for name in [*files, COLLECTION_FILE]}
        held = sorted(path.name for path in staged.iterdir()) if staged.is_dir() and not staged.is_symlink() else None
        try:
            stored_record = json.loads(stored[COLLECTION_FILE]) if stored[COLLECTION_FILE] is not None else None
        except ValueError:
            stored_record = None
        if not isinstance(stored_record, dict):
            stored_record = None
        # the record names the code commit it was built at; verify compares everything else byte for byte
        same = (
            held == sorted([*files, COLLECTION_FILE])
            and all(stored[name] == data for name, data in files.items())
            and stored_record is not None
            and collection_record(venues, coverage, ticket=stored_record.get("ticket"), code_commit=stored_record.get("code_commit")) == stored[COLLECTION_FILE]
        )
        out(f"holdout inputs: {'reproduced byte for byte' if same else 'NOT reproduced'}")
        return 0 if same else 1
    except (tr.TrendRunnerRefused, Refused, DatasetBuildRefused, ReplayInputRefused, publication.PublicationRefused) as error:
        out(f"refused: {error}")
        return 2


def _stored(path: Path) -> bytes | None:
    return path.read_bytes() if path.is_file() and not path.is_symlink() else None


if __name__ == "__main__":
    sys.exit(main())
