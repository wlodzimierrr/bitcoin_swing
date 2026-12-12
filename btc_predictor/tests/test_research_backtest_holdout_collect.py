"""RBT-106: the holdout's collection through the RBT-003 path extended to the holdout window (owner rulings
2026-12-12).

Every test is synthetic: a canned venue API answering BTC-020's own adapters' URLs, a fake ``raw.btc_ohlcv`` that takes
BTC-020's own insert statements and answers this module's own queries, and a throwaway evidence store. No network, no
database and no real 2026 observation is touched.
"""

from __future__ import annotations

import contextlib
import gzip
import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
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

    def __init__(self, missing: dict[str, set[datetime]] | None = None, *, extra: dict[str, list[Any]] | None = None, body: dict[str, bytes] | None = None):
        self.missing = {unit: set(hours) for unit, hours in (missing or {}).items()}
        self.extra, self.body = extra or {}, body or {}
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
            rows = [[int(at.timestamp()) * 1000, str(price(at)), str(price(at)), str(price(at) + 1), str(price(at) - 1), "1.5"] for at in hours]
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
    assert refused.unit == "bitfinex" and "holds # holdout rows, not the # this collection expects" in refused.detail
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
    coverage = hc.check_with_loader(files, ft.DEV)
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
    with pytest.raises(tr.TrendRunnerRefused, match="bitstamp: the bars read back are not the hours its collection returned"):
        hc.holdout_files(collected.store, fewer)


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
    return SimpleNamespace(root=root, database=database, stores=stores)


def command(world, *args):
    lines: list[str] = []
    status = hc.main([*args, "--store", str(world.root)], out=lines.append)
    return status, lines


def test_build_writes_the_inputs_once_and_verify_reproduces_them(world):
    status, lines = command(world, "build")
    assert status == 0, lines
    staged = world.root / tr.HOLDOUT_INPUTS
    assert sorted(path.name for path in staged.iterdir()) == sorted([*(tr.holdout_input_file(v) for v in tr.VENUE_IDS), hc.COLLECTION_FILE])
    assert lines[-1].startswith("holdout inputs: 3 files and COLLECTION.json written, collection record sha256 ")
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
    (staged / name).write_bytes((staged / name).read_bytes() + b"x")
    assert command(world, "verify") == (1, ["holdout inputs: NOT reproduced"])


def test_the_command_line_refuses_while_the_guard_is_shut(world, monkeypatch):
    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", False)
    for name in ("collect", "build", "verify"):
        status, lines = command(world, name)
        assert status == 2 and "HOLDOUT_REFUSED: the holdout is shut" in lines[-1]
    assert not (world.root / tr.HOLDOUT_INPUTS).exists()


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
