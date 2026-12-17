"""RBT-106: the holdout's collection through the RBT-003 path extended to the holdout window (owner rulings
2026-12-12).

Every test is synthetic: a canned venue API answering BTC-020's own adapters' URLs, a fake ``raw.btc_ohlcv`` that takes
BTC-020's own insert statements and answers this module's own queries, and a throwaway evidence store. No network, no
database and no real 2026 observation is touched.
"""

from __future__ import annotations

import contextlib
import gzip
import hashlib
import io
import json
import os
import signal
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from dataclasses import replace
from types import SimpleNamespace
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest
from sqlalchemy.dialects import postgresql

from btc_predictor.db import raw as raw_tables
from btc_predictor.research_backtest import backfill_run as run
from btc_predictor.research_backtest import backfill_transport
from btc_predictor.research_backtest import dataset_build as build
from btc_predictor.research_backtest import dataset_reader as reader
from btc_predictor.research_backtest import holdout_collect as hc
from btc_predictor.research_backtest import replay_inputs
from btc_predictor.research_backtest import trend_publish as tp
from btc_predictor.research_backtest import trend_runner as tr
from btc_predictor.research_backtest.backfill_sources import TransportResponse
from btc_predictor.tests import test_research_backtest_trend_freeze as ft

REPOSITORY = Path(__file__).resolve().parents[2]
CODE = "c" * 40
AT = datetime(2026, 12, 12, 9, tzinfo=UTC)
HOUR = timedelta(hours=1)
ALL_HOURS = hc.hours_between(hc.FIRST_HOUR, hc.LAST_HOUR)


@pytest.fixture(autouse=True)
def lifted(monkeypatch):
    """The guard as RBT-106 lifted it; the tests of the shut guard shut it themselves."""

    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", True)


def price(at: datetime) -> Decimal:
    return Decimal(50000) + Decimal((at - hc.FIRST_HOUR) // HOUR) / Decimal(4)


class VenueApi:
    """Answers BTC-020's three adapters' own URLs with the candles held for the requested span, or a set body."""

    def __init__(
        self,
        missing: dict[str, set[datetime]] | None = None,
        *,
        extra: dict[str, list[Any]] | None = None,
        body: dict[str, bytes] | None = None,
        volume: dict[datetime, str] | None = None,
        prices: dict[datetime, str] | None = None,
    ):
        self.missing = {unit: set(hours) for unit, hours in (missing or {}).items()}
        self.extra, self.body = extra or {}, body or {}
        self.volume = volume or {}  # Bitfinex's volume at an hour, as the JSON number it spells
        self.prices = prices or {}  # Bitfinex's four prices at an hour, as the JSON number they spell
        self.urls: list[str] = []

    def unit(self, url: str) -> str:
        host = urlsplit(url).hostname
        return {"www.bitstamp.net": "bitstamp", "api.exchange.coinbase.com": "coinbase", "api-pub.bitfinex.com": "bitfinex"}[host]

    def span(self, unit: str, url: str) -> tuple[datetime, datetime]:
        query = {key: values[0] for key, values in parse_qs(urlsplit(url).query).items()}
        if unit == "coinbase":
            return tuple(datetime.fromisoformat(query[key].replace("Z", "+00:00")) for key in ("start", "end"))  # type: ignore[return-value]
        if unit == "bitfinex":
            return tuple(datetime.fromtimestamp(int(query[key]) / 1000, tz=UTC) for key in ("start", "end"))  # type: ignore[return-value]
        return tuple(datetime.fromtimestamp(int(query[key]), tz=UTC) for key in ("start", "end"))  # type: ignore[return-value]

    def __call__(self, url: str, headers: Any) -> TransportResponse:
        self.urls.append(url)
        unit = self.unit(url)
        if unit in self.body:
            return TransportResponse(200, self.body[unit])
        start, end = self.span(unit, url)
        hours = [at for at in ALL_HOURS if start <= at <= end and at not in self.missing.get(unit, set())]
        if unit == "bitstamp":
            rows = [
                {"timestamp": str(int(at.timestamp())), "open": str(price(at)), "high": str(price(at) + 1), "low": str(price(at) - 1), "close": str(price(at)), "volume": "1.5"}
                for at in hours
            ] + self.extra.get(unit, [])
            return TransportResponse(200, json.dumps({"data": {"pair": "BTC/USD", "ohlc": rows}}).encode())
        if unit == "coinbase":  # [time, low, high, open, close, volume]
            rows = [[int(at.timestamp()), str(price(at) - 1), str(price(at) + 1), str(price(at)), str(price(at)), "1.5"] for at in hours]
        else:  # [mts, open, close, high, low, volume]
            rows = [
                [int(at.timestamp()) * 1000, *([self.prices[at]] * 4 if at in self.prices else [str(price(at)), str(price(at)), str(price(at) + 1), str(price(at) - 1)]), self.volume.get(at, "1.5")]
                for at in hours
            ]
        body = "[" + ",".join("[" + ",".join(str(value) for value in row) + "]" for row in rows + self.extra.get(unit, [])) + "]"
        return TransportResponse(200, body.encode())


def sql(statement: Any) -> str:
    return " ".join(str(statement.compile(dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True})).split())


class Result:
    def __init__(self, *, scalar: Any = None, rows: list[dict[str, Any]] | None = None) -> None:
        self.scalar, self.rows = scalar, rows

    def scalar_one(self) -> Any:
        return self.scalar

    def mappings(self) -> Result:
        return self

    def all(self) -> list[dict[str, Any]]:
        return list(self.rows or [])


class HoldoutDatabase:
    """A ``raw.btc_ohlcv`` in memory: BTC-020's own insert statements, insert-or-ignore by primary key, and this
    module's own queries; any other statement fails the test."""

    COLUMNS = [column.name for column in raw_tables.btc_ohlcv.c]
    KEY = [column.name for column in raw_tables.btc_ohlcv.primary_key.columns]

    def __init__(self, *, read_only: str = "on") -> None:
        self.rows: dict[tuple[Any, ...], dict[str, Any]] = {}
        self.read_only = read_only
        self.connections = 0

    def insert(self, row: dict[str, Any]) -> None:
        # as raw.btc_ohlcv's NUMERIC(38,18) columns read back: every value at scale 18
        row = {name: Decimal(value).quantize(Decimal(10) ** -18, rounding=ROUND_HALF_UP) if name in hc.VALUE_FIELDS else value for name, value in row.items()}
        self.rows.setdefault(tuple(row[name] for name in self.KEY), row)

    def held(self, spec: hc.HoldoutVenue) -> list[dict[str, Any]]:
        identity = dict(spec.series.identity)
        found = [row for row in self.rows.values() if all(row[k] == v for k, v in identity.items()) and hc.FIRST_HOUR <= row["timestamp"] <= hc.LAST_HOUR]
        return sorted(found, key=lambda row: row["timestamp"])

    def execute(self, statement: Any) -> Any:
        compiled = statement.compile(dialect=postgresql.dialect())
        if str(compiled).startswith("INSERT INTO raw.btc_ohlcv "):
            params, index = compiled.params, 0
            if f"{self.COLUMNS[0]}_m0" not in params:
                self.insert({name: params[name] for name in self.COLUMNS})
            while f"{self.COLUMNS[0]}_m{index}" in params:
                self.insert({name: params[f"{name}_m{index}"] for name in self.COLUMNS})
                index += 1
            return None
        text = sql(statement)
        if text == sql(reader.READ_ONLY_STATEMENT):
            return Result(scalar=self.read_only)
        if text == sql(hc.window_count_statement()):
            return Result(scalar=sum(1 for row in self.rows.values() if hc.FIRST_HOUR <= row["timestamp"] < hc.END))
        for spec in hc.VENUES.values():
            if text == sql(hc.holdout_count_statement(spec.series)):
                return Result(scalar=len(self.held(spec)))
            if text == sql(hc.holdout_statement(spec.series)):
                return Result(rows=self.held(spec))
        raise AssertionError(f"unexpected statement {text[:120]}")

    @contextlib.contextmanager
    def connect(self) -> Any:
        self.connections += 1
        yield self


def evidence_store(tmp_path: Path) -> hc.HoldoutEvidenceStore:
    root = tmp_path / "store"
    (root / ".git").mkdir(parents=True)
    return hc.HoldoutEvidenceStore(root, public_repository=REPOSITORY)


def context(api: Any, store: run.EvidenceStore, database: HoldoutDatabase | None) -> run.RunContext:
    return run.RunContext(transport=api, store=store, clock=lambda: AT, connect=None if database is None else database.connect, out=lambda line: None)


COINBASE_GAP = {datetime(2026, 3, 9, 7, tzinfo=UTC), datetime(2026, 3, 9, 8, tzinfo=UTC), datetime(2026, 5, 2, 4, tzinfo=UTC)}


@pytest.fixture(scope="module")
def collected(tmp_path_factory):
    """A full synthetic collection: Coinbase's first collection misses three hours, its re-request returns two."""

    root = tmp_path_factory.mktemp("collected")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", True)
        store, database = evidence_store(root), HoldoutDatabase()
        first = VenueApi({"coinbase": COINBASE_GAP})
        reports = hc.collect(context(first, store, database))
        assert [(r.source, r.unit, r.status) for r in reports][:3] == [(hc.SOURCE, unit, "DONE") for unit in sorted(hc.VENUES)]
    return SimpleNamespace(store=store, database=database, reports=reports, api=first)


# --- the route ------------------------------------------------------------------------------------------------------


def test_the_collection_persists_every_venues_holdout_hours_through_btc020_and_re_requests_the_missing_once(collected):
    statuses = {(report.source, report.unit): report.status for report in collected.reports}
    assert statuses == {(source, unit): "DONE" for source in (hc.SOURCE, hc.MISSING_SOURCE) for unit in sorted(hc.VENUES)}
    first = json.loads((collected.store.unit_dir(hc.SOURCE, "coinbase") / "summary.json").read_bytes())
    assert first["rows"] == len(ALL_HOURS) - 3 and first["missing_hours"] == [hour.isoformat() for hour in sorted(COINBASE_GAP)]
    again = json.loads((collected.store.unit_dir(hc.MISSING_SOURCE, "coinbase") / "summary.json").read_bytes())
    # the canned API still lacks all three on the re-request: they stay preserved gaps
    assert (again["requested_hours"], again["returned_hours"], again["still_missing_hours"]) == (first["missing_hours"], [], first["missing_hours"])
    for unit in ("bitstamp", "bitfinex"):
        summary = json.loads((collected.store.unit_dir(hc.MISSING_SOURCE, unit) / "summary.json").read_bytes())
        assert summary["rows"] == 0 and summary["requested_hours"] == [] and json.loads((collected.store.unit_dir(hc.MISSING_SOURCE, unit) / "retrievals.json").read_bytes()) == []
    for unit, spec in hc.VENUES.items():
        held = collected.database.held(spec)
        assert len(held) == len(ALL_HOURS) - (3 if unit == "coinbase" else 0)
        assert {(row["exchange"], row["symbol"], row["timeframe"], row["provider"]) for row in held} == {tuple(dict(spec.series.identity)[k] for k in ("exchange", "symbol", "timeframe", "provider"))}
        assert {row["ingested_at"] for row in held} == {AT}  # one bulk ingestion time, as the RBT-003 path stores it
    hosts = {urlsplit(url).hostname for url in collected.api.urls}
    assert hosts == {"www.bitstamp.net", "api.exchange.coinbase.com", "api-pub.bitfinex.com"} <= backfill_transport.ALLOWED_HOSTS


def test_the_evidence_lies_in_the_holdout_store_and_records_each_request_but_no_value(collected):
    assert collected.store.base == collected.store.root / "research_backtest_v2" / "holdout_collection"
    retrievals = json.loads((collected.store.unit_dir(hc.SOURCE, "bitstamp") / "retrievals.json").read_bytes())
    assert len(retrievals) == 5 and all(set(item) >= {"url", "status", "sha256"} for item in retrievals)  # 4344 hours, 1000 a page
    text = (collected.store.unit_dir(hc.SOURCE, "bitstamp") / "summary.json").read_text()
    assert "50000" not in text and "open" not in text
    assert not (collected.store.root / "research_backtest_v1").exists()  # never RBT-003's own layout
    journal = [json.loads(line) for line in (collected.store.base / hc.ATTEMPTS / f"{hc.SOURCE}.bitstamp.0000.jsonl").read_text().splitlines()]
    assert journal[0]["unit"] == "bitstamp" and [line["sha256"] for line in journal[1:-1]] == [item["sha256"] for item in retrievals]
    assert journal[-1]["outcome"] == "DONE" and "50000" not in json.dumps(journal)


def test_a_completed_collection_is_skipped_and_the_sources_are_registered_only_while_it_runs(collected):
    assert hc.SOURCE not in run.SOURCES and hc.MISSING_SOURCE not in run.SOURCES
    again = hc.collect(context(VenueApi(), collected.store, collected.database))
    assert {report.status for report in again} == {"SKIPPED"}
    run.SOURCES[hc.SOURCE] = run.SOURCES["kraken-incidents"]
    try:
        with pytest.raises(hc.BackfillRefused, match="already registered"):
            with hc.registered_sources():
                pass
    finally:
        run.SOURCES.pop(hc.SOURCE)


# --- the refusals ---------------------------------------------------------------------------------------------------


def test_the_collection_writes_only_to_the_holdout_evidence_store(tmp_path):
    root = tmp_path / "plain"
    (root / ".git").mkdir(parents=True)
    api = VenueApi()
    with pytest.raises(hc.BackfillRefused, match="writes its evidence to the holdout evidence store"):
        hc.collect(context(api, run.EvidenceStore(root, public_repository=REPOSITORY), HoldoutDatabase()))
    assert api.urls == [] and not (root / "research_backtest_v1").exists()


def test_nothing_is_collected_or_read_while_the_guard_is_shut(tmp_path, monkeypatch):
    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", False)
    api, database = VenueApi(), HoldoutDatabase()
    with pytest.raises(tr.TrendRunnerRefused, match="HOLDOUT_REFUSED: the holdout is shut"):
        hc.collect(context(api, evidence_store(tmp_path), database))
    assert api.urls == [] and database.connections == 0 and not (tmp_path / "store" / "research_backtest_v2").exists()


@pytest.mark.parametrize(
    ("unit", "extra"),
    [
        ("bitfinex", [[int(datetime(2025, 12, 31, 23, tzinfo=UTC).timestamp()) * 1000, "1", "1", "1", "1", "1"]]),
        ("coinbase", [[int(hc.END.timestamp()), "1", "1", "1", "1", "1"]]),
        ("bitstamp", [{"timestamp": str(int(hc.END.timestamp())), "open": "1", "high": "1", "low": "1", "close": "1", "volume": "1"}]),
    ],
)
def test_a_candle_outside_the_holdout_window_refuses_the_unit_never_filtered(tmp_path, unit, extra):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    reports = hc.collect(context(VenueApi(extra={unit: extra}), store, database))
    refused = next(report for report in reports if report.status == "REFUSED")
    assert (refused.source, refused.unit) == (hc.SOURCE, unit) and "lies outside the holdout window" in refused.detail
    assert database.held(hc.VENUES[unit]) == [] and not store.has_directory(hc.SOURCE, unit)


@pytest.mark.parametrize(
    ("body", "words"),
    [
        (b"[]", "not an object holding data.ohlc"),
        (b'{"data": {"ohlc": {}}}', "not an object holding data.ohlc"),
        (b'{"data": {"ohlc": [{"timestamp": 1767225600}]}}', "no timestamp of epoch seconds"),
        (b'{"data": {"ohlc": [{"timestamp": "17672256000"}]}}', "no timestamp of epoch seconds"),
        (b"not json", "is not JSON"),
    ],
)
def test_a_bitstamp_response_of_another_shape_refuses(tmp_path, body, words):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    reports = hc.collect(context(VenueApi(body={"bitstamp": body}), store, database))
    refused = next(report for report in reports if report.status == "REFUSED")
    assert refused.unit == "bitstamp" and words in refused.detail and database.held(hc.VENUES["bitstamp"]) == []


def test_a_venue_whose_holdout_window_already_holds_rows_is_refused(tmp_path):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    spec = hc.VENUES["bitfinex"]
    identity = dict(spec.series.identity)
    database.insert({**identity, "timestamp": hc.FIRST_HOUR, "open": 1, "high": 1, "low": 1, "close": 1, "volume": 1, "ingested_at": AT})
    reports = hc.collect(context(VenueApi(), store, database))
    refused = next(report for report in reports if report.status == "REFUSED")
    # RBT-003's run masks every digit of a refusal's detail, so no value can reach a report
    assert refused.unit == "bitfinex" and "holdout rows are not the ones this collection expects before it persists" in refused.detail
    assert len(database.held(spec)) == 1  # nothing else persisted


def test_a_request_outside_the_holdout_window_is_refused_before_any_request():
    api = VenueApi()
    fetcher = hc.Fetcher(api, run.RetrievalLog(), lambda: AT)
    for first, last in ((datetime(2025, 12, 31, 23, tzinfo=UTC), hc.FIRST_HOUR), (hc.LAST_HOUR, hc.END), (hc.LAST_HOUR, hc.FIRST_HOUR)):
        with pytest.raises(hc.BackfillRefused, match="REQUEST_OUTSIDE_DATA_WINDOW: coinbase holdout: .* is not inside the holdout window|COINBASE holdout: .* is not inside the holdout window"):
            hc.read_hours(fetcher, "coinbase", ((first, last),), "holdout")
    assert api.urls == []


def test_a_re_request_needs_its_venues_first_collection(tmp_path):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    with hc.registered_sources():
        report = run.run_unit(context(VenueApi(), store, database), hc.MISSING_SOURCE, "coinbase")
    assert report.status == "REFUSED" and "its first holdout collection is not complete" in report.detail


def test_a_collection_without_persistence_is_resumed_and_cannot_be_built(tmp_path):
    store = evidence_store(tmp_path)
    reports = hc.collect(context(VenueApi({"coinbase": COINBASE_GAP}), store, None))
    assert {report.status for report in reports} == {"DONE"}
    with pytest.raises(hc.BackfillRefused, match="its first collection is not persisted"):
        hc.holdout_files(store, HoldoutDatabase())
    database = HoldoutDatabase()
    resumed = hc.collect(context(VenueApi({"coinbase": COINBASE_GAP}), store, database))
    assert [report.status for report in resumed[:3]] == ["DONE"] * 3 and len(database.held(hc.VENUES["bitstamp"])) == len(ALL_HOURS)


# --- the read-back and the files ------------------------------------------------------------------------------------


def test_the_read_back_writes_each_venues_series_in_the_frozen_encoding(collected):
    files, venues = hc.holdout_files(collected.store, collected.database)
    assert sorted(files) == sorted(tr.holdout_input_file(venue) for venue in tr.VENUE_IDS)
    for unit, spec in hc.VENUES.items():
        name = tr.holdout_input_file(spec.venue.venue_id)
        rows = build.parse_input_file(spec.series, gzip.decompress(files[name]))
        assert files[name] == run.deterministic_gzip(build.input_file_bytes(spec.series, rows))
        assert [row.timestamp for row in rows] == [row["timestamp"] for row in collected.database.held(spec)]
        record = venues[spec.venue.venue_id]
        assert (record["rows"], record["unit"], record["file"]) == (len(rows), unit, name)
    assert venues["COINBASE"]["re_request"]["still_missing_hours"] == [hour.isoformat() for hour in sorted(COINBASE_GAP)]


def test_the_holdout_runs_own_loader_accepts_the_files_with_their_gaps(collected):
    files, venues = hc.holdout_files(collected.store, collected.database)
    coverage = hc.check_with_loader(files, ft.DEV, staging=collected.store.root)
    gaps = coverage["COINBASE"]["coverage"]["gaps"]
    assert (gaps["gap_count"], gaps["missing_slot_count"]) == (2, 3) and coverage["BITSTAMP"]["coverage"]["gaps"]["gap_count"] == 0
    record = json.loads(hc.collection_record(venues, coverage, ticket="RBT-106", code_commit=CODE))
    assert record["freeze_id"] == tr.FREEZE_ID and record["window"] == replay_inputs.HOLDOUT_WINDOW.as_record()
    assert record["venues"]["COINBASE"]["coverage"]["gaps"] == gaps and record["venues"]["BITFINEX"]["sha256"] == venues["BITFINEX"]["sha256"]
    assert "50000" not in json.dumps(record)  # value-free


def test_the_read_back_refuses_unless_read_only_and_exactly_the_collected_hours(collected):
    with pytest.raises(tr.TrendRunnerRefused, match="reads only through a read-only transaction"):
        hc.read_holdout_rows(_with(collected.database, read_only="off"))
    other = _with(collected.database)
    other.insert({"exchange": "kraken", "symbol": "BTC/USD", "timeframe": "1h", "provider": "kraken", "timestamp": hc.FIRST_HOUR, "open": 1, "high": 1, "low": 1, "close": 1, "volume": 1, "ingested_at": AT})
    with pytest.raises(tr.TrendRunnerRefused, match="holdout-window rows of another series"):
        hc.read_holdout_rows(other)
    fewer = _with(collected.database)
    fewer.rows.pop(next(key for key, row in fewer.rows.items() if row["provider"] == "bitstamp"))
    with pytest.raises(tr.TrendRunnerRefused, match="bitstamp: the bars read back are not the hours, values and instants its collection wrote"):
        hc.holdout_files(collected.store, fewer)
    changed = _with(collected.database)  # review C1: the same hours, one value changed since the collection
    key = next(key for key, row in changed.rows.items() if row["provider"] == "bitstamp")
    changed.rows[key] = {**changed.rows[key], "volume": changed.rows[key]["volume"] + 1}
    with pytest.raises(tr.TrendRunnerRefused, match="bitstamp: the bars read back are not the hours, values and instants its collection wrote"):
        hc.holdout_files(collected.store, changed)
    restamped = _with(collected.database)  # re-review 5 (H1): the same values, another ingestion instant
    restamped.rows[key] = {**restamped.rows[key], "ingested_at": restamped.rows[key]["ingested_at"] + HOUR}
    with pytest.raises(tr.TrendRunnerRefused, match="bitstamp: the bars read back are not the hours, values and instants its collection wrote"):
        hc.holdout_files(collected.store, restamped)


def _with(database: HoldoutDatabase, **changes: Any) -> HoldoutDatabase:
    copy = HoldoutDatabase(**changes)
    copy.rows = dict(database.rows)
    return copy


# --- the command line -----------------------------------------------------------------------------------------------


@pytest.fixture
def world(collected, tmp_path, monkeypatch):
    import shutil

    root = tmp_path / "store"
    shutil.copytree(collected.store.root, root)
    public = tmp_path / "public"
    (public / tp.PUBLIC_DIRECTORY).mkdir(parents=True)
    database = _with(collected.database)
    monkeypatch.setattr(build, "PUBLIC_REPOSITORY", public)
    monkeypatch.setattr(build, "code_commit", lambda repository: CODE)
    monkeypatch.setattr(build, "read_only_connection", database.connect)
    stores: list[Any] = []
    monkeypatch.setattr(tr, "load_frozen_venue_bars", lambda store: stores.append(store) or ft.DEV)
    ft.write_freeze(SimpleNamespace(public=public, store=root))  # a synthetic freeze, as the freeze tests write it
    return SimpleNamespace(root=root, public=public, database=database, stores=stores)


def rewrite(path: Path, data: bytes) -> None:
    """A test's change to a read-only holdout input, its mode restored."""

    path.chmod(0o644)
    path.write_bytes(data)
    path.chmod(0o444)


def command(world, *args):
    lines: list[str] = []
    status = hc.main([*args, "--store", str(world.root)], out=lines.append)
    return status, lines


def test_build_writes_the_inputs_once_and_verify_reproduces_them(world):
    status, lines = command(world, "build")
    assert status == 0, lines
    staged = world.root / tr.HOLDOUT_INPUTS
    assert sorted(path.name for path in staged.iterdir()) == sorted([*(tr.holdout_input_file(v) for v in tr.VENUE_IDS), hc.COLLECTION_FILE])
    assert lines[-1].startswith("holdout inputs: 3 files and COLLECTION.json written read-only, collection record sha256 ")
    assert (staged.stat().st_mode & 0o777, {(path.stat().st_mode & 0o777) for path in staged.iterdir()}) == (0o555, {0o444})
    record = json.loads((staged / hc.COLLECTION_FILE).read_bytes())
    assert record["code_commit"] == CODE and record["venues"]["COINBASE"]["coverage"]["gaps"]["missing_slot_count"] == 3  # the loader's coverage
    # the frozen development bars are loaded through RBT-003's own store, whose base holds the dataset's evidence
    assert [type(store) for store in world.stores] == [run.EvidenceStore] and world.stores[0].root == world.root
    assert command(world, "verify") == (0, ["holdout inputs: reproduced byte for byte"])
    status, lines = command(world, "build")
    assert status == 2 and "a build is never rewritten" in lines[-1]
    joined = tr.load_holdout_bars(world.root, ft.DEV)  # the holdout run's own loader reads what build wrote
    assert sorted(joined.holdout_inputs) == sorted(tr.VENUE_IDS)
    name = tr.holdout_input_file("BITFINEX")
    data = (staged / name).read_bytes()
    (staged / name).chmod(0o644)  # writable again, the bytes unchanged
    assert command(world, "verify") == (1, ["holdout inputs: NOT reproduced"])
    rewrite(staged / name, data + b"x")
    assert command(world, "verify") == (1, ["holdout inputs: NOT reproduced"])
    rewrite(staged / name, data)
    assert command(world, "verify") == (0, ["holdout inputs: reproduced byte for byte"])


def test_the_command_line_refuses_while_the_guard_is_shut(world, monkeypatch):
    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", False)
    for name in ("collect", "build", "verify", "check-plan", "record"):
        status, lines = command(world, name)
        assert status == 2 and "HOLDOUT_REFUSED: the holdout is shut" in lines[-1]
    assert not (world.root / tr.HOLDOUT_INPUTS).exists()


# --- review 1's fixes -----------------------------------------------------------------------------------------------


class CompetingDatabase(HoldoutDatabase):
    """A database where another writer inserts a different candle under one of the venue's hours just before the
    collection's own inserts, which BTC-020's insert-or-ignore then keeps (review C1)."""

    def __init__(self, unit: str, at: datetime) -> None:
        super().__init__()
        self.unit, self.at, self.raced = unit, at, False

    def execute(self, statement: Any) -> Any:
        if not self.raced and str(statement.compile(dialect=postgresql.dialect())).startswith("INSERT INTO raw.btc_ohlcv "):
            self.raced = True
            identity = dict(hc.VENUES[self.unit].series.identity)
            self.insert({**identity, "timestamp": self.at, "open": Decimal(1), "high": Decimal(2), "low": Decimal(1), "close": Decimal(1), "volume": Decimal(1), "ingested_at": AT})
        return super().execute(statement)


def test_a_competing_candle_under_a_collected_hour_refuses_and_rolls_back(tmp_path):
    database = CompetingDatabase("bitfinex", hc.FIRST_HOUR + HOUR * 5)
    reports = hc.collect(context(VenueApi(), evidence_store(tmp_path), database))
    refused = next(report for report in reports if report.status == "REFUSED")
    assert (refused.source, refused.unit) == (hc.SOURCE, "bitfinex") and "after persisting are not the rows collected" in refused.detail


def test_a_value_changed_between_the_passes_refuses_the_re_request_and_the_build(tmp_path):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    with hc.registered_sources():
        assert run.run_unit(context(VenueApi({"coinbase": COINBASE_GAP}), store, database), hc.SOURCE, "coinbase").status == "DONE"
        key = next(key for key, row in database.rows.items() if row["provider"] == "coinbase")
        database.rows[key] = {**database.rows[key], "close": database.rows[key]["close"] + 1}
        report = run.run_unit(context(VenueApi(), store, database), hc.MISSING_SOURCE, "coinbase")
    assert report.status == "REFUSED" and "holdout rows are not the ones this collection expects before it persists" in report.detail


def test_a_unit_stopped_after_its_commit_is_recovered_from_its_prepared_read(tmp_path, monkeypatch):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    real = run.EvidenceStore.complete
    calls = {"n": 0}

    def stopping(self, *args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise KeyboardInterrupt  # the run stops after the commit, before DONE.json
        return real(self, *args, **kwargs)

    monkeypatch.setattr(run.EvidenceStore, "complete", stopping)
    with pytest.raises(KeyboardInterrupt):
        hc.collect(context(VenueApi({"coinbase": COINBASE_GAP}), store, database))
    assert store.has_prepared_marker(hc.SOURCE, "bitfinex") and len(database.held(hc.VENUES["bitfinex"])) == len(ALL_HOURS)
    reports = hc.collect(context(VenueApi({"coinbase": COINBASE_GAP}), store, database))
    assert {report.status for report in reports} == {"DONE"} and len(database.held(hc.VENUES["bitfinex"])) == len(ALL_HOURS)
    assert json.loads((store.unit_dir(hc.SOURCE, "bitfinex") / run.DONE_FILE).read_bytes())["persisted"] == {hc.TABLE: len(ALL_HOURS)}


def test_a_unit_read_afresh_never_adopts_rows_already_held(tmp_path):
    database = HoldoutDatabase()
    assert {report.status for report in hc.collect(context(VenueApi(), evidence_store(tmp_path / "one"), database))} == {"DONE"}
    reports = hc.collect(context(VenueApi(), evidence_store(tmp_path / "two"), database))  # a fresh store, the same rows already held
    assert (reports[0].unit, reports[0].status) == ("bitfinex", "REFUSED")
    assert "holdout rows are not the ones this collection expects before it persists" in reports[0].detail


def test_a_re_request_stopped_after_its_commit_is_recovered_from_its_prepared_read(tmp_path, monkeypatch):
    store, database, coinbase = evidence_store(tmp_path), HoldoutDatabase(), hc.VENUES["coinbase"]
    real = run.EvidenceStore.complete

    def stopping(self, source, unit, **kwargs):
        raise KeyboardInterrupt  # after the re-request's commit, before its DONE.json

    with hc.registered_sources():
        assert run.run_unit(context(VenueApi({"coinbase": COINBASE_GAP}), store, database), hc.SOURCE, "coinbase").status == "DONE"
        monkeypatch.setattr(run.EvidenceStore, "complete", stopping)
        with pytest.raises(KeyboardInterrupt):
            run.run_unit(context(VenueApi(), store, database), hc.MISSING_SOURCE, "coinbase")  # the three hours returned
        assert store.has_prepared_marker(hc.MISSING_SOURCE, "coinbase") and len(database.held(coinbase)) == len(ALL_HOURS)
        monkeypatch.setattr(run.EvidenceStore, "complete", real)
        report = run.run_unit(context(VenueApi(), store, database), hc.MISSING_SOURCE, "coinbase")
    assert report.status == "DONE" and len(database.held(coinbase)) == len(ALL_HOURS)
    assert json.loads((store.unit_dir(hc.MISSING_SOURCE, "coinbase") / run.DONE_FILE).read_bytes())["persisted"] == {hc.TABLE: 3}


def test_a_retry_after_a_refusal_before_persisting_never_adopts_rows_no_attempt_inserted(tmp_path):
    database = HoldoutDatabase()
    assert {report.status for report in hc.collect(context(VenueApi(), evidence_store(tmp_path / "one"), database))} == {"DONE"}
    store = evidence_store(tmp_path / "two")  # the same rows already held, by no attempt of this collection
    for _ in range(2):  # the refused attempt leaves its PREPARED.json; the retry resumes it, and is refused again
        reports = hc.collect(context(VenueApi(), store, database))
        assert (reports[0].unit, reports[0].status) == ("bitfinex", "REFUSED")
        assert "holdout rows are not the ones this collection expects before it persists" in reports[0].detail
    assert store.has_prepared_marker(hc.SOURCE, "bitfinex") and not (store.base / hc.INTENTS).exists()


class HttpAnswer:
    def __init__(self, status: int, url: str, body: bytes) -> None:
        self.status, self.url, self.body = status, url, body

    def read(self) -> bytes:
        return self.body

    def __enter__(self) -> HttpAnswer:
        return self

    def __exit__(self, *exception: Any) -> bool:
        return False


def test_every_http_exchange_is_journaled_each_retried_one_included(tmp_path):
    import urllib.error

    api, busy = VenueApi(), {"left": 1}

    def opener(request: Any, timeout: float) -> HttpAnswer:
        url = request.full_url
        if api.unit(url) == "bitstamp" and busy["left"]:
            busy["left"] -= 1
            raise urllib.error.HTTPError(url, 503, "busy", {}, io.BytesIO(b"busy"))  # type: ignore[arg-type]
        answer = api(url, {})
        return HttpAnswer(answer.status, url, answer.body)

    transport = backfill_transport.UrllibTransport(opener=opener, sleep=lambda seconds: None)
    store = evidence_store(tmp_path)
    reports = hc.collect(context(transport, store, HoldoutDatabase()))
    assert {report.status for report in reports} == {"DONE"} and transport.opener is opener and transport.retries == 1
    journal = journal_of(store, hc.SOURCE, "bitstamp", 0)
    kinds = [(line.get("kind"), line.get("status")) for line in journal[1:-1]]
    assert kinds[:3] == [("exchange", 503), ("exchange", 200), ("received", 200)]  # the retried 503 is kept
    assert journal[1]["sha256"] == hashlib.sha256(b"busy").hexdigest() and len(kinds) == 2 * 5 + 1
    retrievals = json.loads((store.unit_dir(hc.SOURCE, "bitstamp") / "retrievals.json").read_bytes())
    assert [line["sha256"] for line in journal[1:-1] if line["kind"] == "received"] == [item["sha256"] for item in retrievals]


def test_a_short_journal_write_is_completed_and_a_failed_one_refuses_the_attempt(tmp_path, monkeypatch):
    real = os.write

    def short(descriptor: int, data: Any) -> int:
        return real(descriptor, bytes(data)[: max(1, len(data) // 2)])  # half a line at a time

    monkeypatch.setattr(hc.os, "write", short)
    store = evidence_store(tmp_path)
    assert {report.status for report in hc.collect(context(VenueApi(), store, HoldoutDatabase()))} == {"DONE"}
    assert journal_of(store, hc.SOURCE, "bitstamp", 0)[-1]["outcome"] == "DONE"  # every line whole
    monkeypatch.setattr(hc.os, "write", lambda descriptor, data: 0)
    store = evidence_store(tmp_path / "failing")
    reports = hc.collect(context(VenueApi(), store, HoldoutDatabase()))
    assert (reports[0].status, "the attempt's journal could not be written" in reports[0].detail) == ("REFUSED", True)
    assert [path.name for path in (store.base / hc.ATTEMPTS).iterdir()] == [f"{hc.SOURCE}.bitfinex.0000.jsonl.partial"]  # never finished


def test_an_intent_naming_other_rows_never_recovers(tmp_path, monkeypatch):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    real = run.EvidenceStore.complete

    def stopping(self, *args, **kwargs):
        raise KeyboardInterrupt  # after the commit, before DONE.json

    monkeypatch.setattr(run.EvidenceStore, "complete", stopping)
    with pytest.raises(KeyboardInterrupt):
        hc.collect(context(VenueApi(), store, database))
    monkeypatch.setattr(run.EvidenceStore, "complete", real)
    path = store.base / hc.INTENTS / f"{hc.SOURCE}.bitfinex.json"
    intent = json.loads(path.read_bytes())
    path.write_bytes(tr.canonical_json_bytes({**intent, "rows_sha256": "0" * 64}))  # the same instant, other rows
    reports = hc.collect(context(VenueApi(), store, database))
    assert (reports[0].unit, reports[0].status) == ("bitfinex", "REFUSED")


def test_rows_another_writer_inserted_after_an_intent_are_never_adopted(tmp_path, monkeypatch):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    real = hc.collect_btc_ohlcv

    def stopping(*args: Any, **kwargs: Any) -> Any:
        raise KeyboardInterrupt  # after the intent is synced, before the first insert

    monkeypatch.setattr(hc, "collect_btc_ohlcv", stopping)
    first = run.RunContext(transport=VenueApi(), store=store, clock=lambda: AT, connect=database.connect, out=lambda line: None)
    with pytest.raises(KeyboardInterrupt):
        hc.collect(first)
    assert (store.base / hc.INTENTS / f"{hc.SOURCE}.bitfinex.json").is_file() and database.held(hc.VENUES["bitfinex"]) == []
    monkeypatch.setattr(hc, "collect_btc_ohlcv", real)
    other = run.RunContext(transport=VenueApi(), store=evidence_store(tmp_path / "other"), clock=lambda: AT + HOUR, connect=database.connect, out=lambda line: None)
    assert hc.collect(other)[0].status == "DONE"  # another writer inserts the same bars, at its own ingestion instant
    retry = run.RunContext(transport=VenueApi(), store=store, clock=lambda: AT + 2 * HOUR, connect=database.connect, out=lambda line: None)
    reports = hc.collect(retry)
    assert (reports[0].unit, reports[0].status) == ("bitfinex", "REFUSED")
    assert "holdout rows are not the ones this collection expects before it persists" in reports[0].detail


def test_an_answer_from_another_url_is_refused_by_the_transport_unread(tmp_path):
    api, read = VenueApi(), []

    class Elsewhere(HttpAnswer):
        def read(self) -> bytes:
            read.append(self.url)
            return super().read()

    def opener(request: Any, timeout: float) -> HttpAnswer:
        answer = api(request.full_url, {})
        if api.unit(request.full_url) == "bitfinex":
            return Elsewhere(answer.status, "https://api-pub.bitfinex.com/elsewhere", answer.body)
        return HttpAnswer(answer.status, request.full_url, answer.body)

    store = evidence_store(tmp_path)
    reports = hc.collect(context(backfill_transport.UrllibTransport(opener=opener, sleep=lambda seconds: None), store, HoldoutDatabase()))
    assert [(report.unit, report.status) for report in reports] == [("bitfinex", "REFUSED")] and "a redirect is never followed" in reports[0].detail
    journal = journal_of(store, hc.SOURCE, "bitfinex", 0)
    assert journal[1]["answered_by_another_url"] is True and "sha256" not in journal[1] and read == []  # never read


def test_a_build_under_a_restrictive_umask_still_verifies(world):
    previous = os.umask(0o077)
    try:
        assert command(world, "build")[0] == 0
    finally:
        os.umask(previous)
    staged = world.root / tr.HOLDOUT_INPUTS
    assert {(path.stat().st_mode & 0o777) for path in staged.iterdir()} == {0o444} and staged.stat().st_mode & 0o777 == 0o555
    assert command(world, "verify") == (0, ["holdout inputs: reproduced byte for byte"])


def test_a_done_journal_of_other_responses_does_not_complete_the_unit(tmp_path):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    assert {report.status for report in hc.collect(context(VenueApi(), store, database))} == {"DONE"}
    path = store.base / hc.ATTEMPTS / f"{hc.SOURCE}.bitstamp.0000.jsonl"
    lines = [json.loads(line) for line in path.read_text().splitlines()]
    received = next(index for index, line in enumerate(lines) if line.get("kind") == "received")
    lines[received] = {**lines[received], "sha256": "0" * 64}
    path.write_text("".join(json.dumps(line) + "\n" for line in lines))
    assert hc.completing_journal(store, hc.SOURCE, "bitstamp") is None and hc.completing_journal(store, hc.SOURCE, "bitfinex") is not None
    with pytest.raises(tr.TrendRunnerRefused, match="ohlcv-holdout bitstamp: its completing attempt has no whole journal"):
        hc.holdout_files(store, database)


def test_a_unit_whose_last_journal_line_failed_stays_visible_to_the_retry_and_the_build(tmp_path, monkeypatch):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    real = hc.AttemptJournal.close

    def failing(self, outcome: str, detail: str = "") -> None:
        if (self.source, self.unit, outcome) == (hc.SOURCE, "bitfinex", "DONE"):
            raise run.BackfillRefused("PROVIDER_RESPONSE_REFUSED", "the attempt's journal could not be written")
        real(self, outcome, detail)

    monkeypatch.setattr(hc.AttemptJournal, "close", failing)
    with pytest.raises(run.BackfillRefused, match="the attempt's journal could not be written"):
        hc.collect(context(VenueApi(), store, database))
    monkeypatch.setattr(hc.AttemptJournal, "close", real)
    assert store.done(hc.SOURCE, "bitfinex") is not None and hc.completing_journal(store, hc.SOURCE, "bitfinex") is None
    reports = hc.collect(context(VenueApi(), store, database))  # the retry skips the done unit, and refuses it
    assert (reports[0].unit, reports[0].status) == ("bitfinex", "REFUSED") and "has no whole journal" in reports[0].detail
    reports = hc.collect(context(VenueApi(), store, database), stop_on_refusal=False)
    assert {(report.source, report.unit): report.status for report in reports}[(hc.SOURCE, "bitstamp")] == "DONE"
    with pytest.raises(tr.TrendRunnerRefused, match="ohlcv-holdout bitfinex: its completing attempt has no whole journal"):
        hc.holdout_files(store, database)


class SameValuesOtherInstantDatabase(HoldoutDatabase):
    """Another writer inserting, just before the collection's first insert, the very same bar under its own
    ingestion instant, which BTC-020's insert-or-ignore then keeps (re-review 4, C1)."""

    raced = False

    def execute(self, statement: Any) -> Any:
        compiled = statement.compile(dialect=postgresql.dialect())
        if not self.raced and str(compiled).startswith("INSERT INTO raw.btc_ohlcv "):
            self.raced = True
            params = compiled.params
            first = {name: params[f"{name}_m0" if f"{self.COLUMNS[0]}_m0" in params else name] for name in self.COLUMNS}
            self.insert({**first, "ingested_at": first["ingested_at"] + HOUR})
        return super().execute(statement)


def test_another_writers_same_bar_at_its_own_instant_refuses_a_fresh_insert(tmp_path):
    reports = hc.collect(context(VenueApi(), evidence_store(tmp_path), SameValuesOtherInstantDatabase()))
    assert (reports[0].unit, reports[0].status) == ("bitfinex", "REFUSED") and "after persisting are not the rows collected" in reports[0].detail


def test_an_error_answered_from_another_url_is_refused_unread(tmp_path):
    import urllib.error

    api, read = VenueApi(), []

    class Body(io.BytesIO):
        def read(self, *args: Any) -> bytes:
            read.append(True)
            return super().read(*args)

    def opener(request: Any, timeout: float) -> HttpAnswer:
        if api.unit(request.full_url) == "bitfinex":
            raise urllib.error.HTTPError("https://api-pub.bitfinex.com/elsewhere", 503, "busy", {}, Body(b"busy"))  # type: ignore[arg-type]
        answer = api(request.full_url, {})
        return HttpAnswer(answer.status, request.full_url, answer.body)

    transport = backfill_transport.UrllibTransport(opener=opener, sleep=lambda seconds: None)
    store = evidence_store(tmp_path)
    reports = hc.collect(context(transport, store, HoldoutDatabase()))
    assert [(report.unit, report.status) for report in reports] == [("bitfinex", "REFUSED")] and "a redirect is never followed" in reports[0].detail
    journal = journal_of(store, hc.SOURCE, "bitfinex", 0)
    assert journal[1]["answered_by_another_url"] is True and journal[1]["status"] == 503 and read == [] and transport.retries == 0


def test_a_dry_runs_journal_never_completes_a_persisted_unit(tmp_path, monkeypatch):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    assert {report.status for report in hc.collect(context(VenueApi(), store, None))} == {"DONE"}  # --no-persist
    assert hc.completing_journal(store, hc.SOURCE, "bitfinex") is not None
    real = hc.AttemptJournal.close

    def failing(self, outcome: str, detail: str = "") -> None:
        if (self.source, self.unit, outcome) == (hc.SOURCE, "bitfinex", "DONE"):
            raise run.BackfillRefused("PROVIDER_RESPONSE_REFUSED", "the attempt's journal could not be written")
        real(self, outcome, detail)

    monkeypatch.setattr(hc.AttemptJournal, "close", failing)
    with pytest.raises(run.BackfillRefused, match="the attempt's journal could not be written"):
        hc.collect(context(VenueApi(), store, database))  # the persisting attempt, replaying the same responses
    monkeypatch.setattr(hc.AttemptJournal, "close", real)
    assert json.loads((store.unit_dir(hc.SOURCE, "bitfinex") / run.DONE_FILE).read_bytes())["persisted"] == {hc.TABLE: len(ALL_HOURS)}
    assert hc.completing_journal(store, hc.SOURCE, "bitfinex") is None  # the dry run's journal names its own completion
    reports = hc.collect(context(VenueApi(), store, database))
    assert (reports[0].unit, reports[0].status) == ("bitfinex", "REFUSED") and "has no whole journal" in reports[0].detail


def test_a_journal_whose_last_sync_failed_stays_partial_and_never_completes_its_unit(tmp_path, monkeypatch):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    real = os.fsync
    state = {"closing": False}
    real_close = hc.AttemptJournal.close

    def closing(self, outcome: str, detail: str = "") -> None:
        state["closing"] = (self.source, self.unit, outcome) == (hc.SOURCE, "bitfinex", "DONE")
        try:
            real_close(self, outcome, detail)
        finally:
            state["closing"] = False

    def failing(descriptor: int) -> None:
        if state["closing"]:
            raise OSError("the disk refused the sync")
        real(descriptor)

    monkeypatch.setattr(hc.AttemptJournal, "close", closing)
    monkeypatch.setattr(hc.os, "fsync", failing)
    with pytest.raises(run.BackfillRefused, match="the attempt's journal could not be written"):
        hc.collect(context(VenueApi(), store, database))
    monkeypatch.setattr(hc.os, "fsync", real)
    monkeypatch.setattr(hc.AttemptJournal, "close", real_close)
    attempts = store.base / hc.ATTEMPTS
    assert [path.name for path in attempts.iterdir()] == [f"{hc.SOURCE}.bitfinex.0000.jsonl.partial"]  # its last line written, unsynced
    assert store.done(hc.SOURCE, "bitfinex") is not None and hc.completing_journal(store, hc.SOURCE, "bitfinex") is None
    reports = hc.collect(context(VenueApi(), store, database))
    assert (reports[0].unit, reports[0].status) == ("bitfinex", "REFUSED") and "has no whole journal" in reports[0].detail


def test_a_journal_with_a_line_removed_never_completes_its_unit(tmp_path):
    import urllib.error

    api, busy = VenueApi(), {"left": 1}

    def opener(request: Any, timeout: float) -> HttpAnswer:
        url = request.full_url
        if api.unit(url) == "bitstamp" and busy["left"]:
            busy["left"] -= 1
            raise urllib.error.HTTPError(url, 503, "busy", {}, io.BytesIO(b"busy"))  # type: ignore[arg-type]
        answer = api(url, {})
        return HttpAnswer(answer.status, url, answer.body)

    store, database = evidence_store(tmp_path), HoldoutDatabase()
    assert {r.status for r in hc.collect(context(backfill_transport.UrllibTransport(opener=opener, sleep=lambda s: None), store, database))} == {"DONE"}
    path = store.base / hc.ATTEMPTS / f"{hc.SOURCE}.bitstamp.0000.jsonl"
    assert hc.completing_journal(store, hc.SOURCE, "bitstamp") == path
    lines = path.read_bytes().splitlines(keepends=True)
    assert json.loads(lines[1])["status"] == 503
    path.write_bytes(b"".join([lines[0], *lines[2:]]))  # the retried 503 removed
    assert hc.completing_journal(store, hc.SOURCE, "bitstamp") is None
    with pytest.raises(tr.TrendRunnerRefused, match="ohlcv-holdout bitstamp: its completing attempt has no whole journal"):
        hc.holdout_files(store, database)


def test_the_collection_record_binds_each_completing_journal(world):
    assert command(world, "build")[0] == 0
    store = hc.HoldoutEvidenceStore(world.root, public_repository=REPOSITORY)
    record = json.loads((world.root / tr.HOLDOUT_INPUTS / hc.COLLECTION_FILE).read_bytes())
    journal = hc.completing_journal(store, hc.SOURCE, "coinbase")
    assert record["venues"]["COINBASE"]["first_collection"]["journal_sha256"] == hashlib.sha256(journal.read_bytes()).hexdigest()
    again = hc.completing_journal(store, hc.MISSING_SOURCE, "coinbase")
    assert record["venues"]["COINBASE"]["re_request"]["journal_sha256"] == hashlib.sha256(again.read_bytes()).hexdigest()


def test_a_failed_walk_after_the_rename_removes_what_was_written(world, monkeypatch):
    real = hc._open_store_directory

    def failing(root: Path, parts: Any, *, create: bool = True) -> int:
        if not create:  # re-review 5 (H2): the walk after the rename cannot reopen the store
            raise PermissionError("the root cannot be reopened")
        return real(root, parts, create=create)

    monkeypatch.setattr(hc, "_open_store_directory", failing)
    status, lines = command(world, "build")
    assert status == 2 and "moved out of the evidence store while it was written; nothing is kept" in lines[-1]
    staged = world.root / tr.HOLDOUT_INPUTS
    assert [item for item in staged.rglob("*") if not item.is_dir()] == []  # the inputs and the record removed


def test_any_failure_after_the_rename_removes_what_was_written(world, monkeypatch):
    def failing(store: Any, parts: Any, descriptor: int) -> bool:
        raise PermissionError("a failure after the rename")  # re-review 5 (H2): the rollback, then the failure

    monkeypatch.setattr(hc, "_still_in_store", failing)
    with pytest.raises(PermissionError, match="a failure after the rename"):
        command(world, "build")
    staged = world.root / tr.HOLDOUT_INPUTS
    assert [item for item in staged.rglob("*") if not item.is_dir()] == []


def test_the_read_back_binds_both_units_instants_through_their_intents(tmp_path):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    with hc.registered_sources():
        for unit in sorted(hc.VENUES):
            api = VenueApi({"coinbase": COINBASE_GAP})
            assert hc.attempt(context(api, store, database), hc.SOURCE, unit).status == "DONE"
            assert hc.attempt(context(VenueApi(), store, database), hc.MISSING_SOURCE, unit).status == "DONE"  # returned now
    hc.holdout_files(store, database)  # every row as its unit's intent names it
    recovered = next(key for key, row in database.rows.items() if row["provider"] == "coinbase" and row["timestamp"] in COINBASE_GAP)
    restamped = _with(database)  # a re-requested row's instant changed after the collection
    restamped.rows[recovered] = {**restamped.rows[recovered], "ingested_at": restamped.rows[recovered]["ingested_at"] + HOUR}
    with pytest.raises(tr.TrendRunnerRefused, match="coinbase: the bars read back are not the hours, values and instants its collection wrote"):
        hc.holdout_files(store, restamped)
    for source, match in ((hc.MISSING_SOURCE, "coinbase: its re-request's intent is missing"), (hc.SOURCE, "coinbase: its first collection's intent is missing")):
        intent = store.base / hc.INTENTS / f"{source}.coinbase.json"
        held = intent.read_bytes()
        intent.unlink()
        with pytest.raises((tr.TrendRunnerRefused, run.BackfillRefused), match=match):
            hc.holdout_files(store, database)
        intent.write_bytes(held)


def test_a_journal_whose_name_could_not_be_synced_is_never_finished(tmp_path, monkeypatch):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    real = hc._fsync_directory
    state = {"failed": False}

    def failing(path: Path) -> None:
        final = store.base / hc.ATTEMPTS / f"{hc.SOURCE}.bitfinex.0000.jsonl"
        if not state["failed"] and path == store.base / hc.ATTEMPTS and final.exists():
            state["failed"] = True
            raise OSError("the directory refused the sync")  # re-review 6 (E1): after the journal's rename
        real(path)

    monkeypatch.setattr(hc, "_fsync_directory", failing)
    with pytest.raises(run.BackfillRefused, match="the attempt's journal could not be finished"):
        hc.collect(context(VenueApi(), store, database))
    assert [path.name for path in (store.base / hc.ATTEMPTS).iterdir()] == [f"{hc.SOURCE}.bitfinex.0000.jsonl.partial"]  # undone
    assert hc.completing_journal(store, hc.SOURCE, "bitfinex") is None
    reports = hc.collect(context(VenueApi(), store, database))
    assert (reports[0].unit, reports[0].status) == ("bitfinex", "REFUSED") and "has no whole journal" in reports[0].detail


def test_a_journal_footer_covers_a_line_whose_sync_failed(tmp_path, monkeypatch):
    store, real_sync, real_line = evidence_store(tmp_path), os.fsync, hc.AttemptJournal._line
    state = {"received": 0, "fail": False}

    def line(self: Any, record: Any) -> None:
        if record.get("kind") == "received" and self.unit == "bitstamp":
            state["received"] += 1
            state["fail"] = state["received"] == 2  # the second response's line: written, its sync failing
        try:
            real_line(self, record)
        finally:
            state["fail"] = False

    def failing(descriptor: int) -> None:
        if state["fail"]:
            raise OSError("the disk refused the sync")
        real_sync(descriptor)

    monkeypatch.setattr(hc.AttemptJournal, "_line", line)
    monkeypatch.setattr(hc.os, "fsync", failing)
    reports = hc.collect(context(VenueApi(), store, HoldoutDatabase()))
    monkeypatch.setattr(hc.os, "fsync", real_sync)
    assert [(report.unit, report.status) for report in reports] == [("bitfinex", "DONE"), ("bitstamp", "REFUSED")]
    data = (store.base / hc.ATTEMPTS / f"{hc.SOURCE}.bitstamp.0000.jsonl").read_bytes()
    body, _, footer = data.rstrip(b"\n").rpartition(b"\n")
    assert sum(1 for item in body.splitlines() if json.loads(item).get("kind") == "received") == 2  # the unsynced line held
    assert json.loads(footer)["journal_sha256"] == hashlib.sha256(body + b"\n").hexdigest()  # every byte before it


def test_a_persisting_re_request_needs_its_first_collection_persisted(tmp_path):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    assert {r.status for r in hc.collect(context(VenueApi({"bitfinex": {hc.FIRST_HOUR + 3 * HOUR}}), store, None))} == {"DONE"}  # a dry run
    changed = VenueApi({"bitfinex": {hc.FIRST_HOUR + 3 * HOUR, hc.FIRST_HOUR + 4 * HOUR}})  # the replay now differs
    reports = hc.collect(context(changed, store, database), stop_on_refusal=False)
    statuses = {(report.source, report.unit): (report.status, report.detail) for report in reports}
    assert statuses[(hc.SOURCE, "bitfinex")][0] == "REFUSED"
    status, detail = statuses[(hc.MISSING_SOURCE, "bitfinex")]
    assert status == "REFUSED" and "its first collection is not persisted" in detail  # re-review 6 (H1)
    assert database.held(hc.VENUES["bitfinex"]) == []


def test_the_writer_opens_its_own_directories_whatever_the_mode_made(world, monkeypatch):
    real = os.mkdir

    def unreadable(path: Any, mode: int = 0o777, *, dir_fd: int | None = None) -> None:
        if dir_fd is None:
            return real(path, mode)
        return real(path, mode & 0o377, dir_fd=dir_fd)  # re-review 6 (F2): as a umask removing the owner's read

    monkeypatch.setattr(hc.os, "mkdir", unreadable)
    assert command(world, "build")[0] == 0
    store = hc.HoldoutEvidenceStore(world.root, public_repository=REPOSITORY)
    hc.write_once(store, Path("research_backtest_v2") / "fresh" / "deeper" / "leaf", {"a.json": b"{}"})  # each made usable
    monkeypatch.setattr(hc.os, "mkdir", real)
    assert (world.root / "research_backtest_v2" / "fresh" / "deeper" / "leaf" / "a.json").read_bytes() == b"{}"
    assert command(world, "verify") == (0, ["holdout inputs: reproduced byte for byte"])


def test_a_completing_journal_counts_only_once_its_directory_syncs(tmp_path, monkeypatch):
    store = evidence_store(tmp_path)
    assert {report.status for report in hc.collect(context(VenueApi(), store, HoldoutDatabase()))} == {"DONE"}
    assert hc.completing_journal(store, hc.SOURCE, "bitfinex") is not None

    def failing(path: Path) -> None:
        raise OSError("the directory refused the sync")

    monkeypatch.setattr(hc, "_fsync_directory", failing)
    assert hc.completing_journal(store, hc.SOURCE, "bitfinex") is None


def test_a_torn_journal_line_is_kept_partial_and_never_finished(tmp_path, monkeypatch):
    store, real_write, real_line = evidence_store(tmp_path), os.write, hc.AttemptJournal._line
    state = {"received": 0, "tear": False, "calls": 0}

    def line(self: Any, record: Any) -> None:
        if record.get("kind") == "received" and self.unit == "bitstamp":
            state["received"] += 1
            state["tear"], state["calls"] = state["received"] == 2, 0
        try:
            real_line(self, record)
        finally:
            state["tear"] = False

    def tearing(descriptor: int, data: Any) -> int:
        if state["tear"]:
            state["calls"] += 1
            if state["calls"] == 1:
                return real_write(descriptor, bytes(data)[: len(data) // 2])  # half the line
            raise OSError(5, "input/output error")  # re-review 7 (I1): then the rest fails
        return real_write(descriptor, data)

    monkeypatch.setattr(hc.AttemptJournal, "_line", line)
    monkeypatch.setattr(hc.os, "write", tearing)
    reports = hc.collect(context(VenueApi(), store, HoldoutDatabase()))
    monkeypatch.setattr(hc.os, "write", real_write)
    assert [(report.unit, report.status) for report in reports] == [("bitfinex", "DONE"), ("bitstamp", "REFUSED")]
    attempts = store.base / hc.ATTEMPTS
    assert not (attempts / f"{hc.SOURCE}.bitstamp.0000.jsonl").exists()
    torn = (attempts / f"{hc.SOURCE}.bitstamp.0000.jsonl.partial").read_bytes()
    assert not torn.endswith(b"\n") and len(torn.splitlines()) == 3  # the header, a whole line, then the torn one, kept


def test_one_holdout_command_holds_the_store_at_a_time(world):
    store = hc.HoldoutEvidenceStore(world.root, public_repository=REPOSITORY)
    with hc.exclusive(store):
        with pytest.raises(run.BackfillRefused, match="another holdout command holds the store; one runs at a time"):
            hc.collect(context(VenueApi(), store, HoldoutDatabase()))
        for name in ("build", "verify", "check-plan", "record"):
            status, lines = command(world, name)
            assert status == 2 and "one runs at a time" in lines[-1], name
    assert command(world, "build")[0] == 0  # released


def test_a_finished_journal_never_replaces_another(tmp_path):
    store = evidence_store(tmp_path)
    journal = hc.AttemptJournal(context(VenueApi(), store, None), hc.SOURCE, "bitfinex")
    journal._open()  # this attempt holds 0000's partial name
    final = store.base / hc.ATTEMPTS / f"{hc.SOURCE}.bitfinex.0000.jsonl"
    final.write_bytes(b"another attempt's finished journal\n")  # re-review 7 (I2): finished meanwhile
    with pytest.raises(run.BackfillRefused, match="the attempt's journal could not be finished"):
        journal.close("REFUSED", "refused")
    assert final.read_bytes() == b"another attempt's finished journal\n" and Path(f"{final}.partial").exists()


def test_an_interruption_between_a_lines_writes_leaves_the_journal_torn(tmp_path, monkeypatch):
    store, real_write, real_line = evidence_store(tmp_path), os.write, hc.AttemptJournal._line
    state = {"received": 0, "tear": False, "calls": 0}

    def line(self: Any, record: Any) -> None:
        if record.get("kind") == "received" and self.unit == "bitstamp":
            state["received"] += 1
            state["tear"], state["calls"] = state["received"] == 2, 0
        try:
            real_line(self, record)
        finally:
            state["tear"] = False

    def interrupted(descriptor: int, data: Any) -> int:
        if state["tear"]:
            state["calls"] += 1
            if state["calls"] == 1:
                return real_write(descriptor, bytes(data)[: len(data) // 2])
            raise KeyboardInterrupt  # re-review 8 (I1): a signal between the line's writes
        return real_write(descriptor, data)

    monkeypatch.setattr(hc.AttemptJournal, "_line", line)
    monkeypatch.setattr(hc.os, "write", interrupted)
    with pytest.raises(KeyboardInterrupt):
        hc.collect(context(VenueApi(), store, HoldoutDatabase()))
    monkeypatch.setattr(hc.os, "write", real_write)
    attempts = store.base / hc.ATTEMPTS
    assert not (attempts / f"{hc.SOURCE}.bitstamp.0000.jsonl").exists()
    torn = (attempts / f"{hc.SOURCE}.bitstamp.0000.jsonl.partial").read_bytes()
    assert not torn.endswith(b"\n") and len(torn.splitlines()) == 3  # the torn line kept, no outcome after it


def test_an_interruption_just_after_the_rename_removes_what_was_written(world, monkeypatch):
    real = os.rename

    def interrupted(source: Any, target: Any, *args: Any, **kwargs: Any) -> None:
        real(source, target, *args, **kwargs)
        if "src_dir_fd" in kwargs:
            raise KeyboardInterrupt  # re-review 8 (J1): the rename took effect; the signal comes before it returns

    monkeypatch.setattr(hc.os, "rename", interrupted)
    with pytest.raises(KeyboardInterrupt):
        command(world, "build")
    monkeypatch.setattr(hc.os, "rename", real)
    staged = world.root / tr.HOLDOUT_INPUTS
    assert not staged.exists() and not Path(f"{staged}.partial").exists()  # files and the emptied directory removed
    away = world.root / "away"

    def interrupted_after_a_swap(source: Any, target: Any, *args: Any, **kwargs: Any) -> None:
        real(source, target, *args, **kwargs)
        if "src_dir_fd" in kwargs:
            staged.chmod(0o755)
            staged.rename(away)  # the written directory moved, an empty one put at its name
            staged.mkdir()
            raise KeyboardInterrupt

    monkeypatch.setattr(hc.os, "rename", interrupted_after_a_swap)
    with pytest.raises(KeyboardInterrupt):
        command(world, "build")
    monkeypatch.setattr(hc.os, "rename", real)
    assert staged.is_dir() and list(staged.iterdir()) == []  # the replacement, not this write's, is left
    assert [item for item in away.rglob("*") if not item.is_dir()] == []  # this write's files removed by identity
    staged.rmdir()
    assert command(world, "build")[0] == 0  # so a retry is not refused


def test_the_lock_is_reopened_whatever_mode_it_was_made_with(tmp_path):
    store = evidence_store(tmp_path)
    store._real_directory(store.base, create=True)  # the store's own directory, made as RBT-003 makes it
    previous = os.umask(0o222)  # re-review 8 (J2): the lock made under a umask removing the owner's write
    try:
        with hc.exclusive(store):
            pass
    finally:
        os.umask(previous)
    lock = store.base / hc.LOCK_FILE
    assert lock.stat().st_mode & 0o777 == 0o644
    lock.chmod(0o444)
    with hc.exclusive(store):  # a read-only lock file still locks
        with pytest.raises(run.BackfillRefused, match="one runs at a time"):
            with hc.exclusive(store):
                pass


@pytest.mark.parametrize("stop", [OSError(5, "input/output error"), KeyboardInterrupt()])
def test_a_torn_exchange_line_stays_torn_through_the_wrappers(tmp_path, monkeypatch, stop):
    api = VenueApi()

    def opener(request: Any, timeout: float) -> HttpAnswer:
        answer = api(request.full_url, {})
        return HttpAnswer(answer.status, request.full_url, answer.body)

    store, real_write, real_line = evidence_store(tmp_path), os.write, hc.AttemptJournal._line
    state = {"exchanges": 0, "tear": False, "calls": 0}

    def line(self: Any, record: Any) -> None:
        if record.get("kind") == "exchange" and self.unit == "bitstamp":
            state["exchanges"] += 1
            state["tear"], state["calls"] = state["exchanges"] == 2, 0
        try:
            real_line(self, record)
        finally:
            state["tear"] = False

    def tearing(descriptor: int, data: Any) -> int:
        if state["tear"]:
            state["calls"] += 1
            if state["calls"] == 1:
                return real_write(descriptor, bytes(data)[: len(data) // 2])
            raise stop  # re-review 9 (I1): then an error, or a signal
        return real_write(descriptor, data)

    monkeypatch.setattr(hc.AttemptJournal, "_line", line)
    monkeypatch.setattr(hc.os, "write", tearing)
    transport = backfill_transport.UrllibTransport(opener=opener, sleep=lambda seconds: None)
    if isinstance(stop, KeyboardInterrupt):
        with pytest.raises(KeyboardInterrupt):
            hc.collect(context(transport, store, HoldoutDatabase()))
    else:
        reports = hc.collect(context(transport, store, HoldoutDatabase()))
        assert [(report.unit, report.status) for report in reports] == [("bitfinex", "DONE"), ("bitstamp", "REFUSED")]
    monkeypatch.setattr(hc.os, "write", real_write)
    attempts = store.base / hc.ATTEMPTS
    assert not (attempts / f"{hc.SOURCE}.bitstamp.0000.jsonl").exists()  # never finished
    torn = (attempts / f"{hc.SOURCE}.bitstamp.0000.jsonl.partial").read_bytes()
    assert not torn.endswith(b"\n")  # the torn line last: the wrappers' failure lines were not written after it


def test_a_failure_lines_unsynced_write_lets_the_transport_retry(tmp_path, monkeypatch):
    import urllib.error

    api, failing = VenueApi(), {"left": 1}

    def opener(request: Any, timeout: float) -> HttpAnswer:
        if api.unit(request.full_url) == "bitstamp" and failing["left"]:
            failing["left"] -= 1
            raise urllib.error.URLError("unreachable")  # a network failure, which the transport retries
        answer = api(request.full_url, {})
        return HttpAnswer(answer.status, request.full_url, answer.body)

    store, real_sync, real_line = evidence_store(tmp_path), os.fsync, hc.AttemptJournal._line
    state = {"fail": False}

    def line(self: Any, record: Any) -> None:
        outer = state["fail"]  # the first line writes the header first, through this same hook
        state["fail"] = "no_response" in record and record.get("kind") == "exchange"
        try:
            real_line(self, record)
        finally:
            state["fail"] = outer

    def syncing(descriptor: int) -> None:
        if state["fail"]:
            raise OSError("the disk refused the sync")  # the failure line written whole, unsynced
        real_sync(descriptor)

    monkeypatch.setattr(hc.AttemptJournal, "_line", line)
    monkeypatch.setattr(hc.os, "fsync", syncing)
    transport = backfill_transport.UrllibTransport(opener=opener, sleep=lambda seconds: None)
    reports = hc.collect(context(transport, store, HoldoutDatabase()))
    assert {report.status for report in reports} == {"DONE"} and transport.retries == 1  # re-review 9 (I1): the failure went on
    journal = journal_of(store, hc.SOURCE, "bitstamp", 0)
    assert journal[1] == {**journal[1], "kind": "exchange", "no_response": "URLError"} and hc.completing_journal(store, hc.SOURCE, "bitstamp") is not None


@pytest.mark.parametrize("setup", ["creation", "header_sync"])
def test_a_failure_line_lost_to_the_journals_setup_keeps_the_journal_unfinished(tmp_path, monkeypatch, setup):
    import urllib.error

    api, failing = VenueApi(), {"left": 1}

    def opener(request: Any, timeout: float) -> HttpAnswer:
        if api.unit(request.full_url) == "bitstamp" and failing["left"]:
            failing["left"] -= 1
            raise urllib.error.URLError("unreachable")  # the first exchange fails; the transport retries
        answer = api(request.full_url, {})
        return HttpAnswer(answer.status, request.full_url, answer.body)

    store, real_open, real_sync, real_line = evidence_store(tmp_path), os.open, os.fsync, hc.AttemptJournal._line
    state = {"armed": True, "header": False}

    def opening(path: Any, flags: int, mode: int = 0o777, *, dir_fd: int | None = None) -> int:
        if setup == "creation" and state["armed"] and str(path).endswith("bitstamp.0000.jsonl.partial"):
            state["armed"] = False
            raise OSError("the journal cannot be made")  # re-review 10 (K1)
        return real_open(path, flags, mode, dir_fd=dir_fd)

    def line(self: Any, record: Any) -> None:
        outer = state["header"]
        state["header"] = self.unit == "bitstamp" and "started_at" in record
        try:
            real_line(self, record)
        finally:
            state["header"] = outer

    def syncing(descriptor: int) -> None:
        if setup == "header_sync" and state["armed"] and state["header"]:
            state["armed"] = False
            raise OSError("the disk refused the sync")  # re-review 10 (K1): the header written, unsynced
        real_sync(descriptor)

    monkeypatch.setattr(hc.os, "open", opening)
    monkeypatch.setattr(hc.os, "fsync", syncing)
    monkeypatch.setattr(hc.AttemptJournal, "_line", line)
    transport = backfill_transport.UrllibTransport(opener=opener, sleep=lambda seconds: None)
    database = HoldoutDatabase()
    reports = hc.collect(context(transport, store, database))
    monkeypatch.setattr(hc.os, "open", real_open)
    monkeypatch.setattr(hc.os, "fsync", real_sync)
    assert transport.retries == 1 and [(report.unit, report.status) for report in reports] == [("bitfinex", "DONE"), ("bitstamp", "REFUSED")]
    assert "lost a failure's line" in reports[1].detail and store.done(hc.SOURCE, "bitstamp") is not None
    assert hc.completing_journal(store, hc.SOURCE, "bitstamp") is None  # never finished
    reports = hc.collect(context(VenueApi(), store, database))
    assert ("bitstamp", "REFUSED") in [(report.unit, report.status) for report in reports]  # and the retry refuses


def test_a_failed_reopen_after_the_rename_lets_a_retry_through(world, monkeypatch):
    real, failed = hc._open_store_directory, {"once": False}

    def failing_once(root: Path, parts: Any, *, create: bool = True) -> int:
        if not create and not failed["once"]:
            failed["once"] = True
            raise PermissionError("the root cannot be reopened")  # re-review 9 (J1)
        return real(root, parts, create=create)

    monkeypatch.setattr(hc, "_open_store_directory", failing_once)
    status, lines = command(world, "build")
    assert status == 2 and "moved out of the evidence store while it was written; nothing is kept" in lines[-1]
    assert not (world.root / tr.HOLDOUT_INPUTS).exists()  # the emptied directory removed from its name
    assert command(world, "build")[0] == 0


FINE = {  # Bitfinex volumes finer than the column's 18 places, as JSON numbers, and what NUMERIC(38,18) stores
    hc.FIRST_HOUR + 2 * HOUR: ("0.1234567890123456789012345", Decimal("0.123456789012345679")),
    hc.FIRST_HOUR + 3 * HOUR: ("2.2737367544323206e-13", Decimal("0.000000000000227374")),
    hc.FIRST_HOUR + 4 * HOUR: ("0.0000000000000000005", Decimal("0.000000000000000001")),  # a half, away from zero
    hc.FIRST_HOUR + 5 * HOUR: ("1.000000000000000000000", Decimal("1")),  # finer in spelling only: not rounded
}


@pytest.mark.parametrize(
    ("value", "stored"),
    [
        ("1.5", "1.5"),
        ("0.1234567890123456789012345", "0.123456789012345679"),
        ("0.0000000000000000005", "0.000000000000000001"),  # a tie, away from zero
        ("0.0000000000000000004999999", "0"),
        ("-0.0000000000000000005", "-0.000000000000000001"),  # away from zero on the negative side too
        ("2.2737367544323206E-13", "0.000000000000227374"),
        ("1.000000000000000000000", "1"),  # finer in spelling only
        ("99999999999999999999.999999999999999999", "99999999999999999999.999999999999999999"),  # the column's largest
        ("99999999999999999999.9999999999999999995", None),  # rounds to 10^20, which the column cannot hold
        ("100000000000000000000", None),
        ("Infinity", None),
        ("NaN", None),
    ],
)
def test_column_value_is_what_numeric_38_18_stores(value, stored):
    result = hc.column_value(Decimal(value))
    assert (result is None) if stored is None else (result == Decimal(stored))


@pytest.mark.parametrize("spelled", ["-0E+1000000000000", "0E+1000000000000", "0E-1000000000000", "-0"])
def test_a_zero_is_given_a_bounded_scale_whatever_its_spelling(tmp_path, spelled):
    stored = hc.column_value(Decimal(spelled))
    assert stored == 0 and stored.as_tuple() == Decimal(0).as_tuple()  # review M1: never a huge exponent into the bind
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    assert {report.status for report in hc.collect(context(VenueApi(volume={hc.FIRST_HOUR: spelled}), store, database))} == {"DONE"}
    assert json.loads((store.unit_dir(hc.SOURCE, "bitfinex") / "summary.json").read_bytes())["rounded_values"] == 0  # not a change
    hc.holdout_files(store, database)


def test_values_finer_than_the_column_are_rounded_as_it_rounds_and_counted(tmp_path):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    api = VenueApi(volume={at: spelled for at, (spelled, _) in FINE.items()})
    assert {report.status for report in hc.collect(context(api, store, database))} == {"DONE"}
    summary = json.loads((store.unit_dir(hc.SOURCE, "bitfinex") / "summary.json").read_bytes())
    assert summary["rounded_values"] == 3  # owner ruling 2026-12-16: a count, no value
    assert json.loads((store.unit_dir(hc.SOURCE, "coinbase") / "summary.json").read_bytes())["rounded_values"] == 0
    held = {row["timestamp"]: row["volume"] for row in database.held(hc.VENUES["bitfinex"])}
    assert all(held[at] == stored for at, (_, stored) in FINE.items())  # the very values the column stores
    files, venues = hc.holdout_files(store, database)  # the read-back matches the digests of the rounded rows
    assert venues["BITFINEX"]["first_collection"]["rounded_values"] == 3 and venues["BITFINEX"]["re_request"]["rounded_values"] == 0


@pytest.mark.parametrize("spelled", ["100000000000000000000", "99999999999999999999.9999999999999999995"])
def test_a_value_the_column_holds_no_rounding_of_still_refuses(tmp_path, spelled):
    store = evidence_store(tmp_path)
    reports = hc.collect(context(VenueApi(volume={hc.FIRST_HOUR: spelled}), store, HoldoutDatabase()))
    assert (reports[0].unit, reports[0].status) == ("bitfinex", "REFUSED")
    assert "its volume is not a value raw.btc_ohlcv holds" in reports[0].detail


def test_a_price_that_rounds_to_zero_refuses_before_anything_is_prepared(tmp_path):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    reports = hc.collect(context(VenueApi(prices={hc.FIRST_HOUR + 7 * HOUR: "4e-19"}), store, database))
    assert (reports[0].unit, reports[0].status) == ("bitfinex", "REFUSED")
    assert "once rounded, it breaks raw.btc_ohlcv's own checks" in reports[0].detail  # re-review 12 (L1)
    assert not store.has_directory(hc.SOURCE, "bitfinex") and database.held(hc.VENUES["bitfinex"]) == []


def test_a_long_spelling_of_an_exact_value_is_stored_as_the_column_spells_it(tmp_path):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    long = "1." + "0" * 4400  # re-review 12 (L2): equal to 1, beyond Python's integer-conversion limit as spelled
    assert {report.status for report in hc.collect(context(VenueApi(volume={hc.FIRST_HOUR: long}), store, database))} == {"DONE"}
    assert json.loads((store.unit_dir(hc.SOURCE, "bitfinex") / "summary.json").read_bytes())["rounded_values"] == 0  # not a change
    hc.holdout_files(store, database)


@pytest.mark.parametrize(("source", "count"), [("first", 5 * len(ALL_HOURS) + 1), ("again", 1)])
def test_a_rounded_count_above_the_units_values_is_refused(collected, monkeypatch, source, count):
    real = collected.store.completed
    target = hc.SOURCE if source == "first" else hc.MISSING_SOURCE

    def forged(src, unit):
        record, files = real(src, unit)
        if (src, unit) == (target, "bitstamp"):  # re-review 12 (L3): its re-request returned no row
            summary = {**json.loads(files["summary.json"]), "rounded_values": count}
            return record, {**files, "summary.json": json.dumps(summary).encode()}
        return record, files

    monkeypatch.setattr(collected.store, "completed", forged)
    with pytest.raises((run.BackfillRefused, tr.TrendRunnerRefused)):
        hc.holdout_files(collected.store, collected.database)


def test_a_summary_without_its_rounded_count_is_refused(collected, monkeypatch):
    real = collected.store.completed

    def forged(source, unit):
        record, files = real(source, unit)
        if unit == "coinbase":
            summary = {key: value for key, value in json.loads(files["summary.json"]).items() if key != "rounded_values"}
            return record, {**files, "summary.json": json.dumps(summary).encode()}
        return record, files

    monkeypatch.setattr(collected.store, "completed", forged)
    with pytest.raises((run.BackfillRefused, tr.TrendRunnerRefused)):
        hc.holdout_files(collected.store, collected.database)


def test_the_loaders_check_stages_inside_the_store_never_the_system_temporary_directory(collected, tmp_path, monkeypatch):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.setattr(hc.tempfile, "tempdir", str(elsewhere))
    staging = tmp_path / "staging"
    staging.mkdir()
    seen: list[Path] = []
    real = tr.load_holdout_bars
    monkeypatch.setattr(tr, "load_holdout_bars", lambda root, frozen: seen.append(Path(root)) or real(root, frozen))
    files, _ = hc.holdout_files(collected.store, collected.database)
    hc.check_with_loader(files, ft.DEV, staging=staging)
    assert seen and staging in seen[0].parents and list(elsewhere.iterdir()) == [] and list(staging.iterdir()) == []


def journal_of(store: hc.HoldoutEvidenceStore, source: str, unit: str, number: int) -> list[dict[str, Any]]:
    return [json.loads(line) for line in (store.base / hc.ATTEMPTS / f"{source}.{unit}.{number:04d}.jsonl").read_text().splitlines()]


def test_a_refused_attempt_leaves_a_value_free_journal_of_its_responses(tmp_path):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    extra = [[int(hc.END.timestamp()) * 1000, "1", "1", "1", "1", "1"]]
    reports = hc.collect(context(VenueApi(extra={"bitfinex": extra}), store, database))
    assert [(report.unit, report.status) for report in reports] == [("bitfinex", "REFUSED")]
    journal = journal_of(store, hc.SOURCE, "bitfinex", 0)
    assert journal[0] == {"collection_version": hc.COLLECTION_VERSION, "source": hc.SOURCE, "unit": "bitfinex", "started_at": AT.isoformat()}
    assert len(journal) == 3 and journal[1]["status"] == 200 and set(journal[1]) == {"kind", "url", "received_at", "status", "size", "sha256"}
    assert journal[2]["outcome"] == "REFUSED" and journal[2]["detail"].startswith("OBSERVATION_OUTSIDE_DATA_WINDOW")
    assert not any(character.isdigit() for character in journal[2]["detail"]) and "50000" not in json.dumps(journal)
    hc.collect(context(VenueApi(extra={"bitfinex": extra}), store, database))  # refused again: a second journal, never over the first
    assert journal_of(store, hc.SOURCE, "bitfinex", 1)[-1]["outcome"] == "REFUSED" and len(journal_of(store, hc.SOURCE, "bitfinex", 0)) == 3
    reports = hc.collect(context(VenueApi(), store, database))  # a later attempt reads afresh; the journals stay
    assert {report.status for report in reports} == {"DONE"} and journal_of(store, hc.SOURCE, "bitfinex", 2)[-1]["outcome"] == "DONE"
    assert not store.has_prepared_marker(hc.SOURCE, "bitfinex")


def test_a_refusal_before_any_request_journals_none_of_another_units_responses(tmp_path, monkeypatch):
    real = hc.read_hours

    def refusing(fetcher, unit, runs, what):
        if unit == "coinbase":
            raise run.BackfillRefused("PROVIDER_REQUEST_MISMATCH", "refused before any request")
        return real(fetcher, unit, runs, what)

    monkeypatch.setattr(hc, "read_hours", refusing)
    store = evidence_store(tmp_path)
    reports = hc.collect(context(VenueApi(), store, HoldoutDatabase()))
    assert [(report.unit, report.status) for report in reports] == [("bitfinex", "DONE"), ("bitstamp", "DONE"), ("coinbase", "REFUSED")]
    journal = journal_of(store, hc.SOURCE, "coinbase", 0)
    assert len(journal) == 2 and journal[0]["unit"] == "coinbase" and journal[1]["outcome"] == "REFUSED"


def test_a_resumed_read_refused_for_changed_responses_journals_them(tmp_path, monkeypatch):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    real = run.EvidenceStore.complete

    def stopping(self, *args, **kwargs):
        raise KeyboardInterrupt  # after the commit, before DONE.json

    monkeypatch.setattr(run.EvidenceStore, "complete", stopping)
    with pytest.raises(KeyboardInterrupt):
        hc.collect(context(VenueApi(), store, database))
    assert journal_of(store, hc.SOURCE, "bitfinex", 0)[-1]["outcome"] == "KeyboardInterrupt"
    monkeypatch.setattr(run.EvidenceStore, "complete", real)
    reports = hc.collect(context(VenueApi({"bitfinex": {hc.FIRST_HOUR + HOUR}}), store, database))  # the venue now answers otherwise
    assert (reports[0].status, "the re-read differs from the saved read" in reports[0].detail) == ("REFUSED", True)
    first, again = journal_of(store, hc.SOURCE, "bitfinex", 0), journal_of(store, hc.SOURCE, "bitfinex", 1)
    assert again[1]["status"] == 200 and again[1]["sha256"] != first[1]["sha256"] and again[-1]["outcome"] == "REFUSED"


def _stopping_after_one_bitstamp_page(api: VenueApi, stop: BaseException) -> Any:
    seen: list[str] = []

    def transport(url: str, headers: Any) -> TransportResponse:
        if api.unit(url) == "bitstamp":
            seen.append(url)
            if len(seen) == 2:
                raise stop
        return api(url, headers)

    return transport


def test_a_transport_failure_after_some_pages_is_journaled(tmp_path):
    from btc_predictor.research_backtest.backfill_transport import TransportFailed

    store = evidence_store(tmp_path)
    reports = hc.collect(context(_stopping_after_one_bitstamp_page(VenueApi(), TransportFailed("no response")), store, HoldoutDatabase()))
    assert [(report.unit, report.status) for report in reports] == [("bitfinex", "DONE"), ("bitstamp", "REFUSED")]
    journal = journal_of(store, hc.SOURCE, "bitstamp", 0)  # RBT-003's adapter call refuses a transport failure, by its type only
    assert [set(line) for line in journal[1:3]] == [{"kind", "url", "received_at", "status", "size", "sha256"}, {"kind", "url", "received_at", "no_response"}]
    assert journal[2]["no_response"] == "TransportFailed" and journal[3]["outcome"] == "REFUSED" and len(journal) == 4
    assert not store.has_directory(hc.SOURCE, "bitstamp")


@pytest.mark.parametrize("stop", [KeyboardInterrupt(), ConnectionResetError("reset at 50000.5")])
def test_an_interrupted_attempt_after_some_pages_is_journaled(tmp_path, stop):
    store = evidence_store(tmp_path)
    with pytest.raises(type(stop)):
        hc.collect(context(_stopping_after_one_bitstamp_page(VenueApi(), stop), store, HoldoutDatabase()))
    journal = journal_of(store, hc.SOURCE, "bitstamp", 0)
    assert [line.get("status") for line in journal[1:2]] == [200] and journal[2]["no_response"] == type(stop).__name__
    assert journal[3]["outcome"] == type(stop).__name__ and len(journal) == 4 and not store.has_directory(hc.SOURCE, "bitstamp")
    assert not any(character.isdigit() for character in journal[3]["detail"])  # an exception's text, its digits masked


def test_a_process_killed_after_a_response_leaves_the_journal_written_so_far(tmp_path):
    script = (
        "import os, signal, sys\n"
        "from pathlib import Path\n"
        "from btc_predictor.research_backtest import replay_inputs\n"
        "replay_inputs.HOLDOUT_OPENING_AUTHORIZED = True\n"
        "from btc_predictor.tests import test_research_backtest_holdout_collect as T\n"
        "from btc_predictor.research_backtest import holdout_collect as hc\n"
        "api, seen = T.VenueApi(), []\n"
        "def transport(url, headers):\n"
        "    if api.unit(url) == 'bitstamp':\n"
        "        seen.append(url)\n"
        "        if len(seen) == 2:\n"
        "            os.kill(os.getpid(), signal.SIGTERM)\n"
        "    return api(url, headers)\n"
        "hc.collect(T.context(transport, T.evidence_store(Path(sys.argv[1])), T.HoldoutDatabase()))\n"
    )
    done = subprocess.run([sys.executable, "-c", script, str(tmp_path)], cwd=REPOSITORY, capture_output=True, text=True)
    assert done.returncode == -signal.SIGTERM, done.stderr[-500:]
    store = hc.HoldoutEvidenceStore(tmp_path / "store", public_repository=REPOSITORY)
    partial = store.base / hc.ATTEMPTS / f"{hc.SOURCE}.bitstamp.0000.jsonl.partial"  # never finished: left partial
    journal = [json.loads(line) for line in partial.read_text().splitlines()]
    assert len(journal) == 2 and journal[0]["unit"] == "bitstamp" and journal[1]["status"] == 200  # no outcome: killed
    assert not (store.base / hc.ATTEMPTS / f"{hc.SOURCE}.bitstamp.0000.jsonl").exists()


@pytest.mark.parametrize(
    "body",
    [
        b'{"data": {"ohlc": [{"timestamp": "1767225600", "open": "1", "high": "1", "low": "1", "close": "1", "volume": "1"}], "ohlc": []}}',
        b'{"data": {"ohlc": []}, "data": {"ohlc": []}}',
    ],
)
def test_a_bitstamp_response_repeating_a_member_refuses(tmp_path, body):
    store, database = evidence_store(tmp_path), HoldoutDatabase()
    reports = hc.collect(context(VenueApi(body={"bitstamp": body}), store, database))
    refused = next(report for report in reports if report.status == "REFUSED")
    assert refused.unit == "bitstamp" and "repeats an object member" in refused.detail


def test_a_re_request_summary_that_is_no_partition_is_refused(collected, monkeypatch):
    real = collected.store.completed

    def forged(source, unit):
        found = real(source, unit)
        if source == hc.MISSING_SOURCE and unit == "coinbase":
            record, files = found
            summary = json.loads(files["summary.json"])
            summary["still_missing_hours"] = []  # claims none still missing, though three are
            return record, {**files, "summary.json": json.dumps(summary).encode()}
        return found

    monkeypatch.setattr(collected.store, "completed", forged)
    with pytest.raises(tr.TrendRunnerRefused, match="coinbase: its re-request's summary is not a partition"):
        hc.holdout_files(collected.store, collected.database)


def test_a_re_request_of_other_hours_than_the_first_collections_missing_is_refused(collected, monkeypatch):
    real = collected.store.completed

    def forged(source, unit):
        record, files = real(source, unit)
        if source == hc.MISSING_SOURCE and unit == "coinbase":
            summary = json.loads(files["summary.json"])
            dropped = summary["still_missing_hours"][0]  # a consistent partition, of fewer hours than were missing
            summary["requested_hours"] = [hour for hour in summary["requested_hours"] if hour != dropped]
            summary["still_missing_hours"] = summary["still_missing_hours"][1:]
            return record, {**files, "summary.json": json.dumps(summary).encode()}
        return record, files

    monkeypatch.setattr(collected.store, "completed", forged)
    with pytest.raises(tr.TrendRunnerRefused, match="coinbase: its re-request's summary is not a partition"):
        hc.holdout_files(collected.store, collected.database)


def test_a_first_collection_summary_binding_no_rows_is_refused(collected, monkeypatch):
    real = collected.store.completed

    def forged(source, unit):
        record, files = real(source, unit)
        if source == hc.SOURCE and unit == "bitfinex":
            summary = {key: value for key, value in json.loads(files["summary.json"]).items() if key != "rows_sha256"}
            return record, {**files, "summary.json": json.dumps(summary).encode()}
        return record, files

    monkeypatch.setattr(collected.store, "completed", forged)
    with pytest.raises(run.BackfillRefused, match="bitfinex: its first collection's summary is not this venue's, or binds no rows"):
        hc.holdout_files(collected.store, collected.database)


def test_verify_takes_the_build_commit_from_the_checkout_never_from_the_record(world, monkeypatch):
    assert command(world, "build")[0] == 0
    monkeypatch.setattr(build, "code_commit", lambda repository: "e" * 40)  # another checkout, even with this same code
    assert command(world, "verify") == (1, ["holdout inputs: NOT reproduced"])


def test_verify_refuses_a_record_whose_provenance_is_its_own_claim(world):
    assert command(world, "build")[0] == 0
    staged = world.root / tr.HOLDOUT_INPUTS
    record = json.loads((staged / hc.COLLECTION_FILE).read_bytes())
    rewrite(staged / hc.COLLECTION_FILE, tr.canonical_json_bytes({**record, "ticket": None, "code_commit": None}))
    assert command(world, "verify") == (1, ["holdout inputs: NOT reproduced"])
    rewrite(staged / hc.COLLECTION_FILE, tr.canonical_json_bytes({**record, "code_commit": "d" * 40}))  # the right ticket, another commit
    assert command(world, "verify") == (1, ["holdout inputs: NOT reproduced"])
    rewrite(staged / hc.COLLECTION_FILE, tr.canonical_json_bytes({**record, "ticket": "RBT-999"}))  # this commit, another ticket
    assert command(world, "verify") == (1, ["holdout inputs: NOT reproduced"])
    rewrite(staged / hc.COLLECTION_FILE, tr.canonical_json_bytes(record))
    assert command(world, "verify") == (0, ["holdout inputs: reproduced byte for byte"])


def test_build_and_verify_stage_the_loaders_check_inside_the_store(world, tmp_path, monkeypatch):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.setattr(hc.tempfile, "tempdir", str(elsewhere))
    seen: list[Path] = []
    real = tr.load_holdout_bars
    monkeypatch.setattr(tr, "load_holdout_bars", lambda root, frozen: seen.append(Path(root)) or real(root, frozen))
    assert command(world, "build")[0] == 0 and command(world, "verify")[0] == 0
    assert len(seen) == 2 and all(world.root in root.parents for root in seen) and list(elsewhere.iterdir()) == []


def holdout_plan_in(world, files_root: Path, ticket: str = "RBT-106") -> None:
    """The holdout plan's planned ledger as the frozen runner writes it, binding the inputs read from ``files_root``."""

    joined = tr.load_holdout_bars(files_root, ft.DEV)
    identity = tr.plan_identity(replace(joined, freeze=hc.freeze_binding(world.root, world.public)), tr.holdout_plan())
    _, planned = tr.planned_ledger(tr.holdout_plan(), identity, plan_id=tr.HOLDOUT_PLAN_ID, ticket=ticket, code_commit=CODE, window=replay_inputs.HOLDOUT_WINDOW)
    directory = tr.plan_directory(world.root, tr.HOLDOUT_PLAN_ID)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / tr.PLANNED_FILE).write_bytes(planned)


def test_check_plan_ties_the_run_to_the_verified_inputs(world):
    assert command(world, "build")[0] == 0
    holdout_plan_in(world, world.root)
    assert command(world, "check-plan") == (0, [f"plan {tr.HOLDOUT_PLAN_ID}: binds the verified holdout inputs"])
    staged = world.root / tr.HOLDOUT_INPUTS
    name = tr.holdout_input_file("BITFINEX")
    spec = hc.VENUES["bitfinex"]
    bars = build.parse_input_file(spec.series, gzip.decompress((staged / name).read_bytes()))
    other = replace(bars[3], close=bars[3].close + 1, high=max(bars[3].high, bars[3].close + 1))
    rewrite(staged / name, run.deterministic_gzip(build.input_file_bytes(spec.series, [*bars[:3], other, *bars[4:]])))  # valid, not the verified file
    unverified = (1, ["holdout inputs: NOT reproduced, so nothing is checked against them"])
    assert command(world, "check-plan") == unverified  # check-plan verifies first
    holdout_plan_in(world, world.root)  # a run on the replaced file binds its digest
    assert command(world, "check-plan") == unverified
    record = json.loads((staged / hc.COLLECTION_FILE).read_bytes())  # re-review 1: the record rewritten to match the file
    record["venues"]["BITFINEX"]["sha256"] = hashlib.sha256((staged / name).read_bytes()).hexdigest()
    rewrite(staged / hc.COLLECTION_FILE, tr.canonical_json_bytes(record))
    assert command(world, "check-plan") == unverified


@pytest.mark.parametrize("which", ["public", "digest", "private"])
def test_check_plan_needs_the_freezes_three_files_agreeing(world, which):
    assert command(world, "build")[0] == 0
    holdout_plan_in(world, world.root)
    public = world.public / tp.PUBLIC_DIRECTORY
    path = {
        "public": public / tr.freeze_file(tr.FREEZE_ID),
        "digest": public / tr.freeze_digest_file(tr.FREEZE_ID),
        "private": tr.freeze_directory(world.root, tr.FREEZE_ID) / tr.FREEZE_FILE,
    }[which]
    held = path.read_bytes()
    path.write_bytes(held + b" ")
    status, lines = command(world, "check-plan")
    assert status == 2 and "its digest and its private copy do not agree" in lines[-1]
    path.unlink()
    status, lines = command(world, "check-plan")
    assert status == 2 and "public record, digest file or private copy is not there" in lines[-1]
    path.write_bytes(held)
    assert command(world, "check-plan") == (0, [f"plan {tr.HOLDOUT_PLAN_ID}: binds the verified holdout inputs"])


@pytest.mark.parametrize("change", ["plan_id", "code_commit", "freeze", "freeze_digest", "no_venues", "one_venue", "absolute_file", "no_entries", "window", "ticket"])
def test_check_plan_refuses_a_malformed_ledger(world, change):
    assert command(world, "build")[0] == 0
    holdout_plan_in(world, world.root)
    path = tr.plan_directory(world.root, tr.HOLDOUT_PLAN_ID) / tr.PLANNED_FILE
    planned = json.loads(path.read_bytes())
    manifest = planned["manifest"]
    inputs = manifest["dataset"]["holdout_inputs"]
    if change == "plan_id":
        manifest["run"]["plan_id"] = "other_v1"
    elif change == "code_commit":
        manifest["run"]["code_commit"] = "e" * 40
    elif change == "freeze":
        manifest["dataset"]["freeze"] = {"freeze_id": "other_freeze", "sha256": "f" * 64}
    elif change == "freeze_digest":  # re-review 2: the freeze's id, with another digest
        manifest["dataset"]["freeze"] = {**manifest["dataset"]["freeze"], "sha256": "f" * 64}
    elif change == "no_entries":
        planned["entries"] = []
    elif change == "window":
        manifest["run"].pop("window", None)
    elif change == "no_venues":
        manifest["dataset"]["holdout_inputs"] = {}
    elif change == "one_venue":
        manifest["dataset"]["holdout_inputs"] = {"BITFINEX": inputs["BITFINEX"]}
    elif change == "absolute_file":
        inputs["BITFINEX"]["file"] = "/etc/hostname"
    if change == "ticket":
        holdout_plan_in(world, world.root, ticket="RBT-999")  # a whole ledger, as the runner writes it, of another ticket
    else:
        path.write_bytes(tr.canonical_json_bytes(planned))
    assert command(world, "check-plan") == (1, [f"plan {tr.HOLDOUT_PLAN_ID}: does NOT bind the verified holdout inputs"])


def test_check_plan_refuses_a_plan_bound_to_other_inputs_while_the_verified_files_stay(world, tmp_path):
    import shutil

    assert command(world, "build")[0] == 0
    other = tmp_path / "other"
    shutil.copytree(world.root / tr.HOLDOUT_INPUTS, other / tr.HOLDOUT_INPUTS, copy_function=shutil.copyfile)
    name, spec = tr.holdout_input_file("BITFINEX"), hc.VENUES["bitfinex"]
    bars = build.parse_input_file(spec.series, gzip.decompress((other / tr.HOLDOUT_INPUTS / name).read_bytes()))
    changed = replace(bars[3], close=bars[3].close + 1, high=max(bars[3].high, bars[3].close + 1))
    (other / tr.HOLDOUT_INPUTS / name).write_bytes(run.deterministic_gzip(build.input_file_bytes(spec.series, [*bars[:3], changed, *bars[4:]])))
    holdout_plan_in(world, other)  # the plan binds the other file; the store's files are untouched
    assert command(world, "check-plan") == (1, [f"plan {tr.HOLDOUT_PLAN_ID}: does NOT bind the verified holdout inputs"])


def run_and_report(world, monkeypatch) -> None:
    """The frozen runner's own holdout run and report on the built inputs, in process, as the freeze tests run them."""

    monkeypatch.setattr(tr, "require_source_execution", lambda refusal: None)  # pytest's bytecode, as in the freeze tests
    monkeypatch.setattr(tr, "holdout_plan", lambda: ft.SMALL_HOLDOUT)
    ft.write_freeze(SimpleNamespace(public=world.public, store=world.root))
    for arguments in (["run", "--plan-kind", "HOLDOUT"], ["report"]):
        lines: list[str] = []
        status = tr.main([*arguments, "--store", str(world.root), "--plan-id", tr.HOLDOUT_PLAN_ID, "--ticket", "RBT-106"], out=lines.append)
        assert status == 0, lines


def test_the_record_takes_the_word_from_the_report_made_again_and_stays_in_the_store(world, monkeypatch, tmp_path):
    assert command(world, "build")[0] == 0
    run_and_report(world, monkeypatch)
    assert command(world, "check-plan") == (0, [f"plan {tr.HOLDOUT_PLAN_ID}: binds the verified holdout inputs"])
    reports = tr.report_directory(world.root, tr.HOLDOUT_PLAN_ID)
    path = reports / tr.HOLDOUT_REPORT_FILE
    genuine = path.read_bytes()
    report = json.loads(genuine)
    word = report["classification"]["label"]
    # re-review 1 (D2): a linked directory under the store never takes the value-bearing record outside it
    outside = tmp_path / "outside"
    outside.mkdir()
    (world.root / hc.RECORD_LAYOUT.parent).mkdir(parents=True, exist_ok=True)
    (world.root / hc.RECORD_LAYOUT).symlink_to(outside, target_is_directory=True)
    status, lines = command(world, "record")
    assert status == 2 and "is not a real directory of the evidence store" in lines[-1] and list(outside.iterdir()) == []
    (world.root / hc.RECORD_LAYOUT).unlink()
    (world.root / hc.RECORD_LAYOUT).mkdir()
    # re-review 1 (D1): a report replaced after verify-report, with another allowed word, is never recorded
    other = next(label for label in (tr.SUPPORTIVE, tr.CONTRADICTORY, tr.INCONCLUSIVE) if label != word)
    path.write_bytes(tr.canonical_json_bytes({**report, "classification": {**report["classification"], "label": other}}))
    status, lines = command(world, "record")
    assert status == 2 and "is not the one its results make at this code commit" in lines[-1]
    path.write_bytes(genuine)
    index = world.public / tp.PUBLIC_DIRECTORY / tr.report_index_file(tr.HOLDOUT_PLAN_ID)
    held_index = index.read_bytes()
    index.write_bytes(held_index.replace(b"RBT-106", b"RBT-107"))  # the public index not the report's
    status, lines = command(world, "record")
    assert status == 2 and "is not the one its results make at this code commit" in lines[-1]
    index.write_bytes(held_index)
    (reports / "notes.txt").write_bytes(b"beside the report")  # verify-report requires the report alone
    status, lines = command(world, "record")
    assert status == 2 and "alone in its directory" in lines[-1]
    (reports / "notes.txt").unlink()
    collection = (world.root / tr.HOLDOUT_INPUTS / hc.COLLECTION_FILE).read_bytes()
    with pytest.raises(tr.TrendRunnerRefused, match="is not the one its results make at this code commit"):
        hc.holdout_record(world.root, world.public, collection, CODE, ticket="RBT-999")  # a report of another ticket
    real = hc._open_store_directory
    destination = world.root / hc.RECORD_LAYOUT

    def moved_once_opened(place: Path, link: bool) -> Any:  # re-reviews 2 and 3 (D2): the parent moves once opened
        calls = {"n": 0}

        def opening(root: Path, parts: Any, *, create: bool = True) -> int:
            descriptor = real(root, parts, create=create)
            calls["n"] += 1
            if calls["n"] == 1:
                destination.rename(place)
                if link == "link":
                    destination.symlink_to(outside, target_is_directory=True)
                elif link == "directory":
                    destination.mkdir()  # another real directory at the same path
            return descriptor

        return opening

    for place, link in ((destination.with_name(destination.name + "_moved"), "link"), (tmp_path / "away", None), (tmp_path / "away2", "directory")):
        monkeypatch.setattr(hc, "_open_store_directory", moved_once_opened(place, link))
        status, lines = command(world, "record")
        monkeypatch.setattr(hc, "_open_store_directory", real)
        assert status == 2 and "moved out of the evidence store while it was written; nothing is kept" in lines[-1]
        assert [item for item in place.rglob("*") if not item.is_dir()] == [] and list(outside.iterdir()) == []  # no file kept
        for left in place.iterdir():  # the empty directory written into stays where it was moved
            left.chmod(0o755)
            left.rmdir()
        if link == "link":
            destination.unlink()
        elif link == "directory":
            assert list(destination.iterdir()) == []
            destination.rmdir()
        else:
            assert not destination.exists()  # the second walk makes nothing
        place.rename(destination)
    # re-review 4 (D2, G1): the new directory itself moved out just after the rename, a replacement put at its name
    real_check = hc._still_in_store
    away, replacement = tmp_path / "published_away", destination / tr.HOLDOUT_PLAN_ID

    def moving_the_new_directory(store: Any, parts: Any, descriptor: int) -> bool:
        replacement.chmod(0o755)  # the same account may, to move it to another parent
        replacement.rename(away)
        replacement.mkdir()
        (replacement / hc.RECORD_FILE).write_bytes(b"a replacement, not this write's")
        (away / hc.RECORD_FILE).rename(away / "renamed.json")  # this write's file under another name
        (away / hc.RECORD_FILE).write_bytes(b"another replacement, in the moved directory")
        return real_check(store, parts, descriptor)

    monkeypatch.setattr(hc, "_still_in_store", moving_the_new_directory)
    status, lines = command(world, "record")
    monkeypatch.setattr(hc, "_still_in_store", real_check)
    assert status == 2 and "moved out of the evidence store while it was written; nothing is kept" in lines[-1]
    assert [item.name for item in away.iterdir()] == [hc.RECORD_FILE]  # this write's record removed by its identity,
    assert (away / hc.RECORD_FILE).read_bytes() == b"another replacement, in the moved directory"  # renamed or not
    (away / hc.RECORD_FILE).unlink()
    assert (replacement / hc.RECORD_FILE).read_bytes() == b"a replacement, not this write's"  # the replacement untouched
    (replacement / hc.RECORD_FILE).unlink()
    replacement.rmdir()
    status, lines = command(world, "record")
    assert (status, lines[-1]) == (0, f"plan {tr.HOLDOUT_PLAN_ID}: RECORD.json (private) written; the classification word is {word}")
    record = json.loads((world.root / hc.RECORD_LAYOUT / tr.HOLDOUT_PLAN_ID / hc.RECORD_FILE).read_bytes())
    assert (record["word"], record["rule"], record["classification"]) == (word, tr.HOLDOUT_RULE, report["classification"])
    assert record["limitations"] == list(hc.LIMITATIONS) and record["report_sha256"] == hashlib.sha256(genuine).hexdigest()
    assert record["planned_sha256"] == report["planned_sha256"] and record["code_commit"] == CODE
    assert sorted(item.name for item in reports.iterdir()) == [tr.HOLDOUT_REPORT_FILE]  # the report's directory holds the report alone
    lines = []
    assert tr.main(["verify-report", "--store", str(world.root), "--plan-id", tr.HOLDOUT_PLAN_ID, "--ticket", "RBT-106"], out=lines.append) == 0
    status, lines = command(world, "record")
    assert status == 2 and "a record is never rewritten" in lines[-1]


def test_the_record_refuses_a_plan_that_does_not_bind_the_verified_inputs(world):
    assert command(world, "build")[0] == 0
    holdout_plan_in(world, world.root)
    path = tr.plan_directory(world.root, tr.HOLDOUT_PLAN_ID) / tr.PLANNED_FILE
    planned = json.loads(path.read_bytes())
    planned["manifest"]["run"]["code_commit"] = "e" * 40
    path.write_bytes(tr.canonical_json_bytes(planned))
    status, lines = command(world, "record")
    assert status == 2 and "does not bind the verified holdout inputs, so nothing is recorded" in lines[-1]
    assert not (world.root / hc.RECORD_LAYOUT).exists()


def test_the_records_limitations_are_policy_v8_section_15s():
    policy = (REPOSITORY / "docs" / "policies" / "research_backtest_policy_v8.md").read_text(encoding="utf-8")
    section = policy.split("## 15. Named limitations\n", 1)[1].split("\n## 16.", 1)[0]
    lines = [line.strip().removeprefix("- ") for line in section.splitlines()]
    text = " ".join(" ".join(lines).replace("**", "").replace("*", "").replace("`", "").split())
    assert " ".join(hc.LIMITATIONS) == text and len(hc.LIMITATIONS) == 4


# --- the binding ----------------------------------------------------------------------------------------------------


def test_the_holdout_run_never_loads_the_collection_module_nor_the_transport():
    """The freeze binds every module the holdout run loads; this module and the edited allowlist are not among them."""

    probe = (
        "import sys\n"
        "import btc_predictor.research_backtest.trend_runner\n"
        "from btc_predictor.research_backtest import dataset_build, backfill_run, backfill_sources, dataset_reader, replay_inputs\n"
        "print(sorted(m for m in ('btc_predictor.research_backtest.holdout_collect', 'btc_predictor.research_backtest.backfill_transport') if m in sys.modules))\n"
    )
    done = subprocess.run([sys.executable, "-B", "-c", probe], cwd=REPOSITORY, capture_output=True, text=True, check=True)
    assert done.stdout.strip() == "[]"
    assert "www.bitstamp.net" in backfill_transport.ALLOWED_HOSTS  # owner ruling on RBT-106 (2026-12-12)
