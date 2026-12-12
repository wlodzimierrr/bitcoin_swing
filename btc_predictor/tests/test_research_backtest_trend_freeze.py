"""RBT-105: the freeze, the preregistration and the frozen holdout run (policy V8 sections 10-12; owner rulings
2026-12-09).

Every test is synthetic: hand-built hourly bars, including bars dated in 2026 made up for the tests, a throwaway
store and a throwaway public tree. The RBT-001 guard is lifted only inside a test, by monkeypatch, for synthetic bars;
the repository's guard stays shut. No real-data value is read or computed, no database or network is touched, and
the holdout stays NOT COLLECTED.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import types
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from btc_predictor.research_backtest import backfill_run as backfill
from btc_predictor.research_backtest import dataset_build as build
from btc_predictor.research_backtest import replay_inputs
from btc_predictor.research_backtest import trend_core as tc
from btc_predictor.research_backtest import trend_publish as tp
from btc_predictor.research_backtest import trend_runner as tr
from btc_predictor.research_backtest.dataset_reader import SERIES_BY_NAME, DatasetBuildRefused, sorted_records
from btc_predictor.tests import test_research_backtest_trend_report as rr
from btc_predictor.tests import test_research_backtest_trend_runner as rt
from btc_predictor.tests.rbt102_trend_fixtures import D, hourly_series

REPOSITORY = Path(__file__).resolve().parents[2]
CODE = "c" * 40
DAY = timedelta(days=1)
VENUES = {venue.venue_id: venue for venue in tr.REPLAY_VENUES}
SMALL_B2 = next(configuration for configuration in rt.SMALL_BENCHMARKS if configuration.kind == tc.B2)


REAL_SOURCE_EXECUTION = tr.require_source_execution


@pytest.fixture(autouse=True)
def from_sources(monkeypatch):
    """Pytest runs modules from rewritten and cached bytecode, so the check that a process ran every module from its
    source (re-review N1) is lifted for these in-process tests; its own tests below use the real one."""

    monkeypatch.setattr(tr, "require_source_execution", lambda refusal: None)


@pytest.fixture(autouse=True)
def shut_by_default(monkeypatch):
    """RBT-106 lifted the repository's guard; these tests of RBT-105's code start with it shut, as RBT-105 wrote and
    froze it, and lift it themselves where they test the lifted guard."""

    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", False)


@pytest.fixture
def opened(monkeypatch):
    """The RBT-001 guard lifted for this test only, for synthetic 2026 bars."""

    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", True)


# --- the holdout plan and its window (V8 §12, owner rulings 2026-12-09) ------------------------------------------


def test_the_holdout_plan_is_the_frozen_core_then_b2_on_every_venue_and_rung():
    plan = tr.holdout_plan()
    assert len(plan) == 18 and [planned.entry_id for planned in plan[:2]] == ["CORE.BITSTAMP.optimistic", "B2.BITSTAMP.optimistic"]
    assert {planned.configuration for planned in plan} == {tr.CORE_CONFIGURATION, tr.B2_CONFIGURATION}
    development = {planned.entry_id: planned.configuration.spec_sha256() for planned in tr.development_plan()}
    assert all(development[planned.entry_id] == planned.configuration.spec_sha256() for planned in plan)  # the frozen specs
    assert tr.window_of_kind(tr.HOLDOUT_PLAN) == replay_inputs.HOLDOUT_WINDOW
    assert all(tr.window_of_kind(kind) == replay_inputs.DATA_WINDOW for kind in tr.PLAN_KINDS if kind != tr.HOLDOUT_PLAN)
    assert tr.stored_plan_kind(tr._as_json([planned.as_record() for planned in plan]), "h") == tr.HOLDOUT_PLAN
    with pytest.raises(tr.TrendRunnerRefused, match="nor A5's plan, nor the holdout plan"):
        tr.stored_plan_kind(tr._as_json([planned.as_record() for planned in plan[:-1]]), "h")


def test_a_holdout_run_continues_the_development_days_through_the_holdout():
    days = tr.run_days(replay_inputs.HOLDOUT_WINDOW)
    assert days[: len(tr.DECISION_DAYS)] == tr.DECISION_DAYS and tr.run_days() == tr.DECISION_DAYS
    assert len(days) == len(tr.DECISION_DAYS) + 181 and days[-1] == ("2026-07-01T00:00:00+00:00", "2026-06-30")
    for window in (replay_inputs.RESERVE_WINDOW, replay_inputs.PROHIBITED_WINDOW):
        with pytest.raises(tr.TrendRunnerRefused, match="PLAN_REFUSED"):
            tr.run_days(window)


def test_only_the_holdout_plans_ledger_names_its_window():
    identity = rr.DATA.identity()
    _, plain = tr.planned_ledger(tr.development_plan(), identity, plan_id="p", ticket="RBT-105", code_commit=CODE)
    _, default = tr.planned_ledger(tr.development_plan(), identity, plan_id="p", ticket="RBT-105", code_commit=CODE, window=replay_inputs.DATA_WINDOW)
    assert plain == default and "window" not in json.loads(plain)["manifest"]["run"]
    manifest, holdout = tr.planned_ledger(tr.holdout_plan(), identity, plan_id="h", ticket="RBT-106", code_commit=CODE, window=replay_inputs.HOLDOUT_WINDOW)
    assert manifest["run"]["window"] == replay_inputs.HOLDOUT_WINDOW.as_record()
    assert tr.manifest_window(json.loads(holdout)["manifest"]) == replay_inputs.HOLDOUT_WINDOW
    assert tr.manifest_window(json.loads(plain)["manifest"]) == replay_inputs.DATA_WINDOW
    with pytest.raises(tr.TrendRunnerRefused, match="PLAN_REFUSED"):
        tr.planned_ledger(tr.holdout_plan(), identity, plan_id="h", ticket="RBT-106", code_commit=CODE, window=replay_inputs.RESERVE_WINDOW)
    with pytest.raises(tr.TrendRunnerRefused, match="the data window or the holdout window"):
        tr.manifest_window({"run": {"window": replay_inputs.RESERVE_WINDOW.as_record()}})


def test_the_holdout_inputs_join_the_identity_only_when_read():
    assert "holdout_inputs" not in rr.DATA.identity()
    joined = replace(rr.DATA, holdout_inputs={"COINBASE": {"sha256": "b" * 64}, "BITSTAMP": {"sha256": "a" * 64}})
    assert joined.identity() == {**rr.DATA.identity(), "holdout_inputs": {"BITSTAMP": {"sha256": "a" * 64}, "COINBASE": {"sha256": "b" * 64}}}


# --- the guard and the holdout inputs ----------------------------------------------------------------------------


def dev_bars(venue_id, days=60):
    phase, drift = rr.SHAPES[venue_id]
    return tuple(hourly_series(rr.prices(days, phase, drift), venue=rr.VENUE_FIXTURES[venue_id]))


INGESTED = datetime(2026, 7, 5, tzinfo=UTC)  # a bulk ingestion time, as the RBT-003 path stores each row's (review F1)


def holdout_rows(venue_id, days=181, start=date(2026, 1, 1), level=150, missing=()):
    phase, drift = rr.SHAPES[venue_id]
    closes = [D(level) + price / 4 for price in rr.prices(days, phase, drift)]
    bars = hourly_series(closes, start=start, venue=rr.VENUE_FIXTURES[venue_id], missing_hours=missing)
    return tuple(replace(bar, ingested_at=INGESTED) for bar in bars)


def hours(first, count):
    return [first + timedelta(hours=index) for index in range(count)]


def holdout_bytes(venue_id, rows):
    series = SERIES_BY_NAME[build.venue_series_name(VENUES[venue_id])]
    return backfill.deterministic_gzip(build.input_file_bytes(series, sorted_records(series, rows)))


def write_holdout_inputs(store_root, rows_by_venue=None):
    directory = store_root / tr.HOLDOUT_INPUTS
    directory.mkdir(parents=True, exist_ok=True)
    for venue_id in tr.VENUE_IDS:
        rows = (rows_by_venue or {}).get(venue_id) or holdout_rows(venue_id)
        (directory / tr.holdout_input_file(venue_id)).write_bytes(holdout_bytes(venue_id, rows))
    return directory


DEV = tr.FrozenVenueBars({venue: dev_bars(venue) for venue in tr.VENUE_IDS}, {venue: str(index) * 64 for index, venue in enumerate(tr.VENUE_IDS)}, "p" * 40, "i" * 64)


def test_the_holdout_stays_shut_until_the_guard_is_lifted(tmp_path):
    assert replay_inputs.HOLDOUT_OPENING_AUTHORIZED is False  # the repository's guard
    write_holdout_inputs(tmp_path)
    with pytest.raises(tr.TrendRunnerRefused, match="HOLDOUT_REFUSED: the holdout is shut"):
        tr.require_holdout_open()
    with pytest.raises(tr.TrendRunnerRefused, match="HOLDOUT_REFUSED: the holdout is shut"):
        tr.load_holdout_bars(tmp_path, DEV)


def test_the_holdout_inputs_continue_each_venues_development_bars_as_replay_bars(tmp_path, opened):
    write_holdout_inputs(tmp_path)
    joined = tr.load_holdout_bars(tmp_path, DEV)
    for venue_id in tr.VENUE_IDS:
        data = (tmp_path / tr.HOLDOUT_INPUTS / tr.holdout_input_file(venue_id)).read_bytes()
        rows = holdout_rows(venue_id)
        assert {row.ingested_at for row in rows} == {INGESTED}  # as stored
        # review F1: each bar available at its close boundary, as the replay inputs make the development bars
        assert joined.bars[venue_id] == DEV.bars[venue_id] + tuple(replace(row, ingested_at=row.timestamp + timedelta(hours=1)) for row in rows)
        named = joined.holdout_inputs[venue_id]
        assert (named["file"], named["sha256"]) == (tr.holdout_input_file(venue_id), hashlib.sha256(data).hexdigest())
        assert named["coverage"] == {
            "identity": dict(zip(("exchange", "symbol", "provider"), rr.VENUE_FIXTURES[venue_id], strict=True)) | {"timeframe": "1h"},
            "record_count": 4344,
            "first_observation": "2026-01-01T00:00:00+00:00",
            "last_observation": "2026-06-30T23:00:00+00:00",
            "gaps": {"method": "OWNER_BAR_GRID", "gap_count": 0, "missing_slot_count": 0, "off_grid_observation_count": 0, "not_evaluated_reason": None, "spans": []},
        }
    assert tr.holdout_input_file("BITSTAMP") == "ohlcv_1h_bitstamp.json.gz"
    assert (joined.private_commit, joined.index_sha256, joined.venue_manifest_sha256) == (DEV.private_commit, DEV.index_sha256, DEV.venue_manifest_sha256)


def test_the_holdout_inputs_are_refused_unless_each_is_its_venues_holdout_series(tmp_path, opened):
    directory = write_holdout_inputs(tmp_path)
    name = tr.holdout_input_file("COINBASE")
    good = (directory / name).read_bytes()
    first, last = datetime(2026, 1, 1, tzinfo=UTC), datetime(2026, 6, 30, 23, tzinfo=UTC)
    cases = {
        "not in the store": None,
        "is not gzip": gzip.decompress(good),
        "is not the deterministic gzip of its bytes": gzip.compress(gzip.decompress(good), compresslevel=1, mtime=0),  # review F6
        "holds a bar outside the holdout window": holdout_bytes("COINBASE", holdout_rows("COINBASE", days=3, start=date(2025, 12, 30))),
        "empty": holdout_bytes("COINBASE", ()),
        # the owner's ruling on completeness (review 1): both ends present, and no run of 24 or more missing hours
        "does not hold the holdout's first and last hour": holdout_bytes("COINBASE", holdout_rows("COINBASE", missing=[first])),
        "does not hold the holdout's first and last hour ": holdout_bytes("COINBASE", holdout_rows("COINBASE", missing=[last])),
        "misses 24 or more hours in a row": holdout_bytes("COINBASE", holdout_rows("COINBASE", missing=hours(datetime(2026, 3, 9, 7, tzinfo=UTC), 24))),
    }
    for message, data in cases.items():
        (directory / name).unlink(missing_ok=True)
        if data is not None:
            (directory / name).write_bytes(data)
        with pytest.raises(tr.TrendRunnerRefused, match=message.strip()):
            tr.load_holdout_bars(tmp_path, DEV)
    (directory / name).write_bytes(backfill.deterministic_gzip(gzip.decompress(good) + b" "))  # not the canonical encoding
    with pytest.raises(DatasetBuildRefused):
        tr.load_holdout_bars(tmp_path, DEV)
    (directory / name).write_bytes(holdout_bytes("COINBASE", holdout_rows("BITSTAMP")))  # another venue's bars, which the codec reads
    with pytest.raises(tr.TrendRunnerRefused, match="holds a bar of another series than its venue's"):
        tr.load_holdout_bars(tmp_path, DEV)


def test_the_holdout_inputs_keep_gaps_shorter_than_a_day_and_record_them(tmp_path, opened):
    """The owner's ruling on completeness (review 1): a gap of up to 23 hours is kept, as Rulebook v2.0 section 12
    keeps gaps, and recorded in the identity as the dataset index records the development window's."""

    hole = hours(datetime(2026, 3, 9, 7, tzinfo=UTC), 23)
    write_holdout_inputs(tmp_path, {"COINBASE": holdout_rows("COINBASE", missing=[*hole, datetime(2026, 5, 2, 4, tzinfo=UTC)])})
    joined = tr.load_holdout_bars(tmp_path, DEV)
    gaps = joined.holdout_inputs["COINBASE"]["coverage"]["gaps"]
    assert (gaps["gap_count"], gaps["missing_slot_count"]) == (2, 24) and joined.holdout_inputs["COINBASE"]["coverage"]["record_count"] == 4320
    assert gaps["spans"] == [
        {"first_missing": "2026-03-09T07:00:00+00:00", "last_missing": "2026-03-10T05:00:00+00:00", "missing_slots": 23},
        {"first_missing": "2026-05-02T04:00:00+00:00", "last_missing": "2026-05-02T04:00:00+00:00", "missing_slots": 1},
    ]
    assert len(joined.bars["COINBASE"]) == len(DEV.bars["COINBASE"]) + 4320
    assert joined.identity()["holdout_inputs"]["COINBASE"]["coverage"]["gaps"] == gaps


# --- the holdout run on synthetic bars ---------------------------------------------------------------------------

SMALL_HOLDOUT = tuple(tr.PlannedRun(configuration, venue, rung) for venue in tr.VENUE_IDS for rung in ("base",) for configuration in (rt.SMALL_CORE, SMALL_B2))


@pytest.fixture(scope="module")
def holdout_store(tmp_path_factory):
    root = tmp_path_factory.mktemp("holdout") / "store"
    write_holdout_inputs(root)
    return root


@pytest.fixture(scope="module")
def executed(holdout_store):
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", True)
        joined = tr.load_holdout_bars(holdout_store, DEV)
        return joined, tr.execute_plan(SMALL_HOLDOUT, joined, plan_id="holdout_v1", ticket="RBT-106", code_commit=CODE, window=replay_inputs.HOLDOUT_WINDOW)


def test_the_holdout_plan_replays_each_run_from_the_data_window_through_the_holdout(executed):
    joined, (planned_bytes, files, completed) = executed
    planned = json.loads(planned_bytes)
    assert planned["manifest"]["run"]["window"] == replay_inputs.HOLDOUT_WINDOW.as_record()
    assert planned["manifest"]["dataset"] == joined.identity() and "holdout_inputs" in planned["manifest"]["dataset"]
    assert [entry["status"] for entry in completed["entries"]] == [tr.COMPLETED] * len(SMALL_HOLDOUT)
    entries = {entry["entry_id"]: entry for entry in planned["entries"]}
    for planned_run in SMALL_HOLDOUT:
        result = json.loads(files[planned_run.result_file])
        run = result["run"]
        assert (run["first_instant"], run["last_instant"]) == (tr.run_days(replay_inputs.HOLDOUT_WINDOW)[0][0], "2026-07-01T00:00:00+00:00")
        assert run["window"] == replay_inputs.HOLDOUT_WINDOW.as_record() == result["run_manifest"]["window"]
        assert tr._is_planned_result(result, entries[planned_run.entry_id], planned["manifest"], "holdout_v1")
        holdout_days = [record for record in run["records"] if record["instant"] > "2026-01-01" and record["outcome"] != tc.NO_DECISION_INCOMPLETE_DAY]
        assert holdout_days  # the frozen core decides through the holdout, its state carried in
        # review F5: every §18 metric spans the holdout, from its first instant, its NAV marked there (V8 §12)
        measured = result["metrics"]
        assert (measured["first_instant"], measured["last_instant"], measured["days"]) == ("2026-01-01T00:00:00+00:00", "2026-07-01T00:00:00+00:00", 181)
        start = next(point for point in run["day_ends"] if point["instant"] == "2026-01-01T00:00:00+00:00")
        assert measured["start_nav"] == start["nav"] and measured["end_nav"] == run["day_ends"][-1]["nav"]
        assert [year["year"] for year in measured["per_year"]] == [2026]
        calmar = tr.metrics.span_calmar(tr.stored_day_ends(result), tr.HOLDOUT_START, replay_inputs.HOLDOUT_WINDOW.end)
        assert measured["metrics"]["calmar"] == calmar["calmar"] and measured["metrics"]["maximum_drawdown"] == calmar["maximum_drawdown"]
        assert not tr._is_planned_result({**result, "metrics": {**measured, "first_instant": run["first_instant"]}}, entries[planned_run.entry_id], planned["manifest"], "holdout_v1")
    index = json.loads(tr.public_index("holdout_v1", "RBT-106", planned_bytes, files, completed, json.loads(files[tr.MANIFEST_FILE])))
    assert (index["holdout"], index["evidence_status"]) == (tr.HOLDOUT_SPENT, tr.HOLDOUT_EVIDENCE)  # review F8
    a_result = json.loads(files[SMALL_HOLDOUT[0].result_file])
    assert not tr._is_planned_result(a_result, entries[SMALL_HOLDOUT[0].entry_id], {**planned["manifest"], "run": {k: v for k, v in planned["manifest"]["run"].items() if k != "window"}}, "holdout_v1")


@pytest.fixture
def read_trap(monkeypatch):
    """Every file read through ``Path.read_bytes``, the runner's only reader, so a test can show what was read."""

    read: list[Path] = []
    real = Path.read_bytes

    def trapped(self):
        read.append(Path(self))
        return real(self)

    monkeypatch.setattr(Path, "read_bytes", trapped)
    return read


def stored_holdout_plan(store_root, executed, plan_id="holdout_v1"):
    _, (planned_bytes, files, _) = executed
    directory = tr.plan_directory(store_root, plan_id)
    directory.mkdir(parents=True)
    (directory / tr.PLANNED_FILE).write_bytes(planned_bytes)
    for name, content in files.items():
        (directory / name).write_bytes(content)
    return directory


def test_no_holdout_result_is_read_while_the_guard_is_shut(tmp_path, executed, read_trap):
    """Review F4: a stored holdout plan's ledger, results and report are refused before anything but its planned file
    is read, by every reader, while the guard is shut."""

    directory = stored_holdout_plan(tmp_path, executed)
    for read in (lambda: tr._plan_entries(directory), lambda: tr._finished_ledger(tmp_path)):
        read_trap.clear()
        with pytest.raises(tr.TrendRunnerRefused, match="HOLDOUT_REFUSED: the holdout is shut"):
            read()
        assert [path for path in read_trap if directory in path.parents] == [directory / tr.PLANNED_FILE]
    read_trap.clear()
    with pytest.raises(tr.TrendRunnerRefused, match="HOLDOUT_REFUSED: the holdout is shut"):
        tr.holdout_report(tmp_path, "holdout_v1", ticket="RBT-106", code_commit=CODE)
    assert read_trap == []  # the holdout report reads nothing at all while the guard is shut


def rebind_planned(directory, change):
    """A planned file changed with its private bindings made to agree (re-review N3): every completion, digest record
    and the closing summary name its new digest, so the private ledger alone would accept it."""

    planned = json.loads((directory / tr.PLANNED_FILE).read_bytes())
    change(planned)
    data = tr.canonical_json_bytes(planned)
    digest = hashlib.sha256(data).hexdigest()
    (directory / tr.PLANNED_FILE).write_bytes(data)
    for entry in planned["entries"]:
        identifier = entry["entry_id"]
        completion = directory / tr.completion_file(identifier)
        if completion.exists():
            record = json.loads(completion.read_bytes())
            record["planned_sha256"] = digest
            completion.write_bytes(tr.canonical_json_bytes(record))
            if record["status"] == tr.COMPLETED:
                (directory / tr.digest_file(identifier)).write_bytes(tr.digest_record(directory.name, digest, identifier, record["result_sha256"]))
    completed = json.loads((directory / tr.COMPLETED_FILE).read_bytes())
    completed["planned_sha256"] = digest
    (directory / tr.COMPLETED_FILE).write_bytes(tr.canonical_json_bytes(completed))


def test_a_holdout_ledger_is_known_by_any_of_its_marks_before_anything_else_is_read(tmp_path, executed, read_trap, monkeypatch):
    """Re-review N3: a holdout ledger whose window was removed, its private bindings made to agree, is still known as
    the holdout's, by its entries or its id, and refused while the guard is shut, its planned file alone read; with
    the guard lifted, a ledger bearing some marks of the holdout plan but not all is refused."""

    monkeypatch.setattr(tr, "holdout_plan", lambda: SMALL_HOLDOUT)
    directory = stored_holdout_plan(tmp_path, executed)
    rebind_planned(directory, lambda planned: planned["manifest"]["run"].pop("window"))
    assert tr.holdout_marks("holdout_v1", json.loads((directory / tr.PLANNED_FILE).read_bytes())) == (False, True, False)
    read_trap.clear()
    with pytest.raises(tr.TrendRunnerRefused, match="HOLDOUT_REFUSED: the holdout is shut"):
        tr._plan_entries(directory)
    assert [path for path in read_trap if directory in path.parents] == [directory / tr.PLANNED_FILE]
    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", True)
    with pytest.raises(tr.TrendRunnerRefused, match="LEDGER_REFUSED: plan holdout_v1 bears some marks of the holdout plan but not all"):
        tr._plan_entries(directory)
    for plan_id, marks in (("holdout_v1", (True, True, False)), (tr.HOLDOUT_PLAN_ID, (True, True, True))):
        planned = json.loads(tr.canonical_json_bytes({"manifest": {"run": {"window": replay_inputs.HOLDOUT_WINDOW.as_record()}}, "entries": [run.as_record() for run in SMALL_HOLDOUT]}))
        assert tr.holdout_marks(plan_id, planned) == marks
    assert tr.holdout_marks("dev_v1", {"manifest": {"run": {}}, "entries": []}) == (False, False, False)
    assert tr.holdout_ledger("dev_v1", {"manifest": {"run": {}}, "entries": []}) is False
    with pytest.raises(tr.TrendRunnerRefused, match="bears some marks of the holdout plan but not all"):
        tr.holdout_ledger("dev_v1", {"manifest": {"run": {"window": replay_inputs.RESERVE_WINDOW.as_record()}}, "entries": []})


def test_verify_reads_no_holdout_result_before_its_freeze_and_sources_are_checked(holdout_world, monkeypatch, read_trap, tmp_path):
    """Re-review N2: with a module from outside the freeze already loaded, verify refuses having read the holdout
    plan's planned file and nothing else of it."""

    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", True)
    write_freeze(holdout_world)
    plan_id = tr.HOLDOUT_PLAN_ID
    assert command(holdout_world, "run", "--plan-kind", "HOLDOUT", plan_id=plan_id)[0] == 0
    stray = tmp_path / "stray.py"
    stray.write_text("")
    module = types.ModuleType("btc_predictor.stray")
    module.__file__ = str(stray)
    monkeypatch.setitem(sys.modules, "btc_predictor.stray", module)
    directory = tr.plan_directory(holdout_world.store, plan_id)
    for command_name in ("verify", "report"):
        read_trap.clear()
        status, lines = command(holdout_world, command_name, plan_id=plan_id)
        assert status == 2 and "module btc_predictor.stray is loaded from outside the frozen sources" in lines[-1], (command_name, lines)
        assert {path for path in read_trap if directory in path.parents} == {directory / tr.PLANNED_FILE}, command_name


def test_a_holdout_run_is_refused_while_the_guard_is_shut(executed):
    joined, _ = executed
    with pytest.raises(replay_inputs.ReplayInputRefused, match="HOLDOUT_WINDOW_NOT_AUTHORIZED"):
        tr.execute_plan(SMALL_HOLDOUT[:1], joined, plan_id="holdout_v1", ticket="RBT-106", code_commit=CODE, window=replay_inputs.HOLDOUT_WINDOW)


# --- the classification (owner ruling 2026-12-09) ----------------------------------------------------------------


def test_the_classification_is_supportive_contradictory_or_inconclusive(executed, monkeypatch):
    _, (_, files, _) = executed
    results = {planned.entry_id: json.loads(files[planned.result_file]) for planned in SMALL_HOLDOUT}
    navs = {identifier: tr.stored_day_ends(result).day_ends[-1].nav for identifier, result in results.items()}
    assert len(set(navs.values())) == len(navs)
    values: dict = {}

    def fake(stored, first, last):
        assert first == tr.HOLDOUT_START and last == replay_inputs.HOLDOUT_WINDOW.end
        return {"first_instant": first.isoformat(), "last_instant": last.isoformat(), "cagr": None, "maximum_drawdown": None, "calmar": values[stored.day_ends[-1].nav]}

    monkeypatch.setattr(tr.metrics, "span_calmar", fake)

    def classify(candidate, b2):
        values.clear()
        for venue in tr.VENUE_IDS:
            values[navs[f"CORE.{venue}.base"]] = {"value": candidate[venue], "reason": None if candidate[venue] else "X", "count": 1}
            values[navs[f"B2.{venue}.base"]] = {"value": b2[venue], "reason": None if b2[venue] else "X", "count": 1}
        return tr.holdout_classification(results)

    ones = dict.fromkeys(tr.VENUE_IDS, "1")
    supportive = classify(dict.fromkeys(tr.VENUE_IDS, "2"), ones)
    assert supportive["label"] == tr.SUPPORTIVE and supportive["rule"] == tr.HOLDOUT_RULE and supportive["rung"] == "base"
    assert [record["relation"] for record in supportive["venues"]] == [tr.HIGHER] * 3
    assert supportive["venues"][0]["first_instant"] == "2026-01-01T00:00:00+00:00"
    assert classify(dict.fromkeys(tr.VENUE_IDS, "0.5"), ones)["label"] == tr.CONTRADICTORY
    split = classify({"BITSTAMP": "2", "COINBASE": "0.5", "BITFINEX": "2"}, ones)
    assert split["label"] == tr.INCONCLUSIVE and [record["relation"] for record in split["venues"]] == [tr.HIGHER, tr.LOWER, tr.HIGHER]
    tie = classify({"BITSTAMP": "2", "COINBASE": "1", "BITFINEX": "2"}, ones)
    assert tie["label"] == tr.INCONCLUSIVE and tie["venues"][1]["relation"] == tr.TIED
    undefined = classify({"BITSTAMP": "0.5", "COINBASE": None, "BITFINEX": "0.5"}, ones)  # e.g. no drawdown in cash
    assert undefined["label"] == tr.INCONCLUSIVE and undefined["venues"][1]["relation"] == tr.CALMAR_UNDEFINED
    classify(dict.fromkeys(tr.VENUE_IDS, "2"), ones)
    assert tr.holdout_classification({**results, "B2.BITFINEX.base": None})["venues"][2]["relation"] == tr.NO_RESULT


# --- the holdout report and the command line ---------------------------------------------------------------------


@pytest.fixture
def holdout_world(tmp_path, monkeypatch):
    public, store = tmp_path / "public", tmp_path / "store"
    (public / tp.PUBLIC_DIRECTORY).mkdir(parents=True)
    (store / ".git").mkdir(parents=True)
    write_holdout_inputs(store)
    monkeypatch.setattr(build, "PUBLIC_REPOSITORY", public)
    monkeypatch.setattr(build, "code_commit", lambda repository: CODE)
    monkeypatch.setattr(tr, "load_frozen_venue_bars", lambda store_: DEV)
    monkeypatch.setattr(tr, "holdout_plan", lambda: SMALL_HOLDOUT)
    return SimpleNamespace(public=public, store=store)


def write_freeze(world, change=None, frozen=DEV):
    """A freeze of the holdout run as this code would bind it (review F3), its public record, digest file and private
    copy; ``change`` alters the record before it is written."""

    record = {
        "freeze_version": tr.FREEZE_VERSION,
        "freeze_id": tr.FREEZE_ID,
        "candidate": {"spec_sha256": tr.CORE_CONFIGURATION.spec_sha256(), "kept_addons": []},
        "holdout": {"plan_id": tr.HOLDOUT_PLAN_ID, "window": replay_inputs.HOLDOUT_WINDOW.as_record(), "entries": [planned.as_record() for planned in tr.holdout_plan()]},
        "classification": {"rule": tr.HOLDOUT_RULE},
        "dataset": frozen.identity(),
        "code": {"sources": tr.frozen_sources()},
    }
    if change is not None:
        change(record)
    artifact = tr.canonical_json_bytes(record)
    public = world.public / tp.PUBLIC_DIRECTORY
    (public / tr.freeze_file(tr.FREEZE_ID)).write_bytes(artifact)
    (public / tr.freeze_digest_file(tr.FREEZE_ID)).write_bytes(f"{hashlib.sha256(artifact).hexdigest()}  {tr.freeze_file(tr.FREEZE_ID)}\n".encode())
    private = tr.freeze_directory(world.store, tr.FREEZE_ID)
    private.mkdir(parents=True, exist_ok=True)
    (private / tr.FREEZE_FILE).write_bytes(artifact)
    return {"freeze_id": tr.FREEZE_ID, "sha256": hashlib.sha256(artifact).hexdigest()}


def command(world, *args, plan_id="holdout_v1"):
    lines: list[str] = []
    status = tr.main([*args, "--store", str(world.store), "--plan-id", plan_id, "--ticket", "RBT-106"], out=lines.append)
    return status, lines


def test_the_command_line_reads_no_holdout_result_or_report_while_the_guard_is_shut(holdout_world, executed, read_trap):
    """Review F4: ``verify``, ``report`` and ``verify-report`` of a stored holdout plan refuse while the guard is shut,
    having read its planned file and nothing else of it, nor its stored report."""

    directory = stored_holdout_plan(holdout_world.store, executed)
    reports = tr.report_directory(holdout_world.store, "holdout_v1")
    for command_name in ("verify", "report", "verify-report"):
        if command_name == "verify-report":
            reports.mkdir(parents=True)
            (reports / tr.HOLDOUT_REPORT_FILE).write_bytes(b'{"ticket": "RBT-106", "ledger": {"entries": []}}')
        read_trap.clear()
        status, lines = command(holdout_world, command_name)
        assert status == 2 and "HOLDOUT_REFUSED: the holdout is shut" in lines[-1], (command_name, lines)
        held = [path for path in read_trap if directory in path.parents or reports in path.parents]
        assert held in ([], [directory / tr.PLANNED_FILE]), (command_name, held)


def test_the_holdout_plan_refuses_to_run_while_the_guard_is_shut_and_writes_nothing(holdout_world, monkeypatch):
    loaded: list = []
    monkeypatch.setattr(tr, "load_frozen_venue_bars", lambda store: loaded.append(store))  # review F7: a dataset-read trap
    status, lines = command(holdout_world, "run", "--plan-kind", "HOLDOUT")
    assert loaded == []  # refused before the frozen dataset is read
    assert status == 2 and "HOLDOUT_REFUSED: the holdout is shut" in lines[-1]
    assert not (holdout_world.store / tr.PRIVATE_LAYOUT).exists() and list((holdout_world.public / tp.PUBLIC_DIRECTORY).iterdir()) == []


def test_the_holdout_plan_runs_verifies_and_reports_once_the_guard_is_lifted(holdout_world, monkeypatch):
    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", True)
    binding = write_freeze(holdout_world)
    plan_id = tr.HOLDOUT_PLAN_ID
    status, lines = command(holdout_world, "run", "--plan-kind", "HOLDOUT", plan_id=plan_id)
    assert status == 0, lines
    assert lines[0] == f"plan {plan_id}: {len(SMALL_HOLDOUT)} entries written to the ledger before any run"
    planned = json.loads((tr.plan_directory(holdout_world.store, plan_id) / tr.PLANNED_FILE).read_bytes())
    assert planned["manifest"]["dataset"]["freeze"] == binding  # review F3: the plan is bound to the freeze
    status, lines = command(holdout_world, "verify", plan_id=plan_id)
    assert (status, lines[-1]) == (0, f"plan {plan_id}: reproduced byte for byte ({3 * len(SMALL_HOLDOUT) + 3} files)")
    status, lines = command(holdout_world, "report", plan_id=plan_id)
    assert (status, lines[-1]) == (0, f"plan {plan_id}: holdout_report.json (private) and {plan_id}_report_index.json (public) written")
    status, lines = command(holdout_world, "verify-report", plan_id=plan_id)
    assert (status, lines[-1]) == (0, f"plan {plan_id}: report reproduced byte for byte")
    report = json.loads((tr.report_directory(holdout_world.store, plan_id) / tr.HOLDOUT_REPORT_FILE).read_bytes())
    assert report["report_version"] == tr.HOLDOUT_REPORT_VERSION and report["holdout"] == tr.HOLDOUT_SPENT
    assert report["classification"]["label"] in (tr.SUPPORTIVE, tr.CONTRADICTORY, tr.INCONCLUSIVE)
    assert report["candidate"] == {"configuration": "CORE", "spec_sha256": tr.CORE_CONFIGURATION.spec_sha256(), "addons": []}
    assert len(report["comparisons"]) == 3 * len(tr.COST_PROFILES) and report["ledger"]["trial_count"] == 1
    for run in report["runs"]:  # review F5: each run's §18 metrics and half-years over the holdout
        assert run["metrics"]["first_instant"] == "2026-01-01T00:00:00+00:00" and [half["half_year"] for half in run["half_years"]] == ["2026-H1"]
    index = json.loads((holdout_world.public / tp.PUBLIC_DIRECTORY / f"{plan_id}_report_index.json").read_bytes())
    text = json.dumps(index)
    assert all(word not in text for word in (tr.SUPPORTIVE, tr.CONTRADICTORY, tr.INCONCLUSIVE, "calmar"))
    assert index["files"][tr.HOLDOUT_REPORT_FILE]["sha256"] == hashlib.sha256((tr.report_directory(holdout_world.store, plan_id) / tr.HOLDOUT_REPORT_FILE).read_bytes()).hexdigest()
    rr.write_plan(holdout_world.store, "dev_v1", rt.small_plan(), DEV)
    with pytest.raises(tr.TrendRunnerRefused, match="is not the holdout plan"):
        tr.holdout_report(holdout_world.store, "dev_v1", ticket="RBT-106", code_commit=CODE)
    status, lines = command(holdout_world, "run", "--plan-kind", "HOLDOUT", plan_id=plan_id)  # the holdout runs once
    assert status == 2 and "the holdout is spent: its plan's public index exists" in lines[-1]
    held = tr.plan_directory(holdout_world.store, plan_id)
    shutil.move(held, holdout_world.store / "set_aside")
    status, lines = command(holdout_world, "run", "--plan-kind", "HOLDOUT", plan_id=plan_id)  # even without its store copy
    assert status == 2 and "the holdout is spent: its plan's public index exists" in lines[-1]
    shutil.move(holdout_world.store / "set_aside", held)
    index = holdout_world.public / tp.PUBLIC_DIRECTORY / tr.index_file(plan_id)
    published = index.read_bytes()
    index.unlink()  # as if the run had stopped before its index was published
    status, lines = command(holdout_world, "run", "--plan-kind", "HOLDOUT", plan_id=plan_id)
    assert status == 2 and f"plan {plan_id} exists; a plan is never rerun or rewritten" in lines[-1]
    index.write_bytes(published)
    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", False)
    status, lines = command(holdout_world, "verify", plan_id=plan_id)
    assert status == 2 and "HOLDOUT_REFUSED" in lines[-1]


def test_the_holdout_runs_only_under_its_freeze_as_the_one_plan_it_names(holdout_world, monkeypatch):
    """Review F3: no freeze, or the run under another plan id, and the holdout plan does not run; nothing is written."""

    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", True)
    status, lines = command(holdout_world, "run", "--plan-kind", "HOLDOUT", plan_id=tr.HOLDOUT_PLAN_ID)
    assert status == 2 and f"there is no freeze {tr.FREEZE_ID}, so the holdout does not run" in lines[-1]
    write_freeze(holdout_world)
    status, lines = command(holdout_world, "run", "--plan-kind", "HOLDOUT", plan_id="holdout_v2")
    assert status == 2 and f"the holdout plan is {tr.HOLDOUT_PLAN_ID}, as freeze {tr.FREEZE_ID} names it" in lines[-1]
    assert not (holdout_world.store / tr.PRIVATE_LAYOUT).exists()


def test_the_holdout_refuses_a_freeze_that_does_not_freeze_this_run(holdout_world, monkeypatch):
    """Review F3: the freeze's copies must agree, and it must freeze this candidate, plan, window, rule and warm-up."""

    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", True)
    public = holdout_world.public / tp.PUBLIC_DIRECTORY
    cases = [
        (lambda: (public / tr.freeze_digest_file(tr.FREEZE_ID)).write_bytes(b"0" * 64 + b"  x\n"), "do not agree"),
        (lambda: (tr.freeze_directory(holdout_world.store, tr.FREEZE_ID) / tr.FREEZE_FILE).write_bytes(b"{}"), "do not agree"),
        (lambda: None, None),
    ]
    for spoil, message in cases[:2]:
        write_freeze(holdout_world)
        spoil()
        status, lines = command(holdout_world, "run", "--plan-kind", "HOLDOUT", plan_id=tr.HOLDOUT_PLAN_ID)
        assert status == 2 and message in lines[-1], lines
    changes = {
        "its candidate, plan, window or rule differs": [
            lambda record: record["candidate"].update(spec_sha256="0" * 64),
            lambda record: record["candidate"].update(kept_addons=["A4"]),
            lambda record: record["holdout"].update(plan_id="holdout_v2"),
            lambda record: record["holdout"]["entries"].pop(),
            lambda record: record["classification"].update(rule="another rule"),
            lambda record: record.update(freeze_version="another"),
        ],
        "is not a freeze record": [lambda record: record.pop("code")],
        "the warm-up dataset is not the one freeze": [lambda record: record["dataset"].update(dataset_index_sha256="9" * 64)],
    }
    for message, spoilers in changes.items():
        for spoil in spoilers:
            write_freeze(holdout_world, spoil)
            status, lines = command(holdout_world, "run", "--plan-kind", "HOLDOUT", plan_id=tr.HOLDOUT_PLAN_ID)
            assert status == 2 and message in lines[-1], (message, lines)
    assert not (holdout_world.store / tr.PRIVATE_LAYOUT).exists()


def test_the_holdout_runs_only_the_frozen_sources_the_guard_line_aside(holdout_world, monkeypatch):
    """The owner's ruling on review 1 (F3): every loaded btc_predictor module is its frozen source, none outside the
    freeze is loaded, every other file it names is its frozen file, and only the guard line may differ."""

    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", True)
    cases = {
        "btc_predictor/research_backtest/trend_core.py is not its frozen source": lambda record: record["code"]["sources"].update({"btc_predictor/research_backtest/trend_core.py": "0" * 64}),
        "btc_predictor/research_backtest/trend_engine.py is not its frozen source": lambda record: record["code"]["sources"].pop("btc_predictor/research_backtest/trend_engine.py"),
        "btc_predictor/config/strategy/default.toml is not its frozen file": lambda record: record["code"]["sources"].update({"btc_predictor/config/strategy/default.toml": "0" * 64}),
        "btc_predictor/nowhere.toml is not its frozen file": lambda record: record["code"]["sources"].update({"btc_predictor/nowhere.toml": "0" * 64}),
    }
    for message, spoil in cases.items():
        write_freeze(holdout_world, spoil)
        status, lines = command(holdout_world, "run", "--plan-kind", "HOLDOUT", plan_id=tr.HOLDOUT_PLAN_ID)
        assert status == 2 and message in lines[-1], (message, lines)
    assert not (holdout_world.store / tr.PRIVATE_LAYOUT).exists()
    modules = {path: digest for path, digest in tr.frozen_sources(REPOSITORY).items() if path.endswith(".py")}
    tr.check_frozen_sources(modules, "HOLDOUT_REFUSED")
    monkeypatch.setattr(tr, "code_root", lambda: holdout_world.public)  # the modules loaded from elsewhere than its root
    with pytest.raises(tr.TrendRunnerRefused, match="module btc_predictor is loaded from outside the frozen sources"):
        tr.check_frozen_sources(modules, "HOLDOUT_REFUSED")


def test_a_module_loaded_during_the_holdout_run_outside_the_freeze_refuses_before_the_plan_closes(holdout_world, monkeypatch, tmp_path):
    """Review F3: the sources are checked again after the runs, so a module loaded meanwhile from outside the freeze
    stops the plan before its closing summary or its public index is written; so does verify."""

    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", True)
    write_freeze(holdout_world)
    real = tr.execute_plan
    stray = tmp_path / "stray.py"
    stray.write_text("")

    def loading(*args, **kwargs):
        done = real(*args, **kwargs)
        module = types.ModuleType("btc_predictor.stray")
        module.__file__ = str(stray)
        monkeypatch.setitem(sys.modules, "btc_predictor.stray", module)
        return done

    monkeypatch.setattr(tr, "execute_plan", loading)
    plan_id = tr.HOLDOUT_PLAN_ID
    status, lines = command(holdout_world, "run", "--plan-kind", "HOLDOUT", plan_id=plan_id)
    assert status == 2 and "module btc_predictor.stray is loaded from outside the frozen sources" in lines[-1]
    assert not (tr.plan_directory(holdout_world.store, plan_id) / tr.COMPLETED_FILE).exists()
    assert not (holdout_world.public / tp.PUBLIC_DIRECTORY / tr.index_file(plan_id)).exists()
    monkeypatch.delitem(sys.modules, "btc_predictor.stray")
    monkeypatch.setattr(tr, "execute_plan", real)
    shutil.rmtree(tr.plan_directory(holdout_world.store, plan_id))
    assert command(holdout_world, "run", "--plan-kind", "HOLDOUT", plan_id=plan_id)[0] == 0
    monkeypatch.setattr(tr, "execute_plan", loading)
    status, lines = command(holdout_world, "verify", plan_id=plan_id)
    assert status == 2 and "module btc_predictor.stray is loaded from outside the frozen sources" in lines[-1]


def test_no_module_escapes_the_source_check_by_its_name(monkeypatch, tmp_path):
    """Re-review N5: a module under the tests' name loaded from outside the package is refused, and a module loaded
    from the package's directory under another name is checked as its file."""

    sources = tr.frozen_sources()
    tr.check_frozen_sources(sources, "HOLDOUT_REFUSED")
    outside = tmp_path / "unrecorded_helper.py"
    outside.write_text("")
    module = types.ModuleType("btc_predictor.tests.unrecorded_helper")
    module.__file__ = str(outside)
    monkeypatch.setitem(sys.modules, "btc_predictor.tests.unrecorded_helper", module)
    with pytest.raises(tr.TrendRunnerRefused, match="module btc_predictor.tests.unrecorded_helper is loaded from outside the frozen sources"):
        tr.check_frozen_sources(sources, "HOLDOUT_REFUSED")
    monkeypatch.delitem(sys.modules, "btc_predictor.tests.unrecorded_helper")
    relative = "btc_predictor/db/migrations/versions/0001_bootstrap_migration_framework.py"  # a module never loaded here
    assert not any(getattr(module, "__file__", None) == str(tr.code_root() / relative) for module in list(sys.modules.values()))
    tr.check_frozen_sources({**sources, relative: "0" * 64}, "HOLDOUT_REFUSED")  # not loaded, so not checked
    alias = types.ModuleType("renamed_module")  # loaded from the package's directory under another name
    alias.__file__ = str(tr.code_root() / relative)
    monkeypatch.setitem(sys.modules, "renamed_module", alias)
    tr.check_frozen_sources(sources, "HOLDOUT_REFUSED")  # its frozen source
    with pytest.raises(tr.TrendRunnerRefused, match=f"{relative} is not its frozen source"):
        tr.check_frozen_sources({**sources, relative: "0" * 64}, "HOLDOUT_REFUSED")


def test_report_and_verify_report_check_the_sources_after_making_the_report(holdout_world, monkeypatch, tmp_path):
    """Re-review N4: a module loaded from outside the freeze while the report is made stops report before anything
    is published, and stops verify-report."""

    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", True)
    write_freeze(holdout_world)
    plan_id = tr.HOLDOUT_PLAN_ID
    assert command(holdout_world, "run", "--plan-kind", "HOLDOUT", plan_id=plan_id)[0] == 0
    real = tr.holdout_report
    stray = tmp_path / "stray.py"
    stray.write_text("")

    def loading(*args, **kwargs):
        made = real(*args, **kwargs)
        module = types.ModuleType("btc_predictor.stray")
        module.__file__ = str(stray)
        monkeypatch.setitem(sys.modules, "btc_predictor.stray", module)
        return made

    monkeypatch.setattr(tr, "holdout_report", loading)
    status, lines = command(holdout_world, "report", plan_id=plan_id)
    assert status == 2 and "module btc_predictor.stray is loaded from outside the frozen sources" in lines[-1]
    assert not tr.report_directory(holdout_world.store, plan_id).exists()  # nothing published
    monkeypatch.delitem(sys.modules, "btc_predictor.stray")
    monkeypatch.setattr(tr, "holdout_report", real)
    assert command(holdout_world, "report", plan_id=plan_id)[0] == 0
    monkeypatch.setattr(tr, "holdout_report", loading)
    status, lines = command(holdout_world, "verify-report", plan_id=plan_id)
    assert status == 2 and "module btc_predictor.stray is loaded from outside the frozen sources" in lines[-1]


def test_the_process_must_run_every_module_from_its_source(monkeypatch, tmp_path):
    """Re-review N1: no bytecode written, and an empty bytecode cache prefix, or the binding refuses."""

    empty = tmp_path / "prefix"
    empty.mkdir()
    real_flags = sys.flags
    monkeypatch.setattr(sys, "flags", types.SimpleNamespace(dont_write_bytecode=True))
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    monkeypatch.setattr(sys, "pycache_prefix", str(empty))
    tr.require_source_launch("HOLDOUT_REFUSED")
    held = tmp_path / "held"
    held.mkdir()
    (held / "stale.pyc").write_bytes(b"")
    (tmp_path / "link").symlink_to(empty)
    cases = [
        ("flags", types.SimpleNamespace(dont_write_bytecode=False), "may run cached bytecode"),
        ("dont_write_bytecode", False, "may run cached bytecode"),
        ("pycache_prefix", None, "may run cached bytecode"),
        ("pycache_prefix", str(tmp_path / "missing"), "is not an empty directory"),
        ("pycache_prefix", str(held), "is not an empty directory"),
        ("pycache_prefix", str(tmp_path / "link"), "is not an empty directory"),
    ]
    for name, value, message in cases:
        with monkeypatch.context() as patch:
            patch.setattr(sys, name, value)
            with pytest.raises(tr.TrendRunnerRefused, match=f"HOLDOUT_REFUSED: .*{message}"):
                tr.require_source_launch("HOLDOUT_REFUSED")
    monkeypatch.setattr(tr, "require_source_execution", REAL_SOURCE_EXECUTION)
    monkeypatch.setattr(sys, "flags", real_flags)  # this pytest process is not isolated
    with pytest.raises(tr.TrendRunnerRefused, match="HOLDOUT_REFUSED: the process is not isolated"):  # the binding checks it first
        tr.check_frozen_sources(tr.frozen_sources(), "HOLDOUT_REFUSED")


def test_a_forged_bytecode_cache_cannot_run_under_the_source_launch(tmp_path):
    """Re-review N1, in real processes: a valid cached bytecode file with other code, beside an unchanged source,
    runs in a plain process; launched as the binding requires, the source runs, and the cache prefix stays empty."""

    import py_compile

    package = tmp_path / "forged" / "forged_pkg"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("")
    source = package / "mod.py"
    source.write_text("X = 2\n")
    cached = Path(py_compile.compile(str(source), cfile=str(package / "__pycache__" / f"mod.{sys.implementation.cache_tag}.pyc")))
    source.write_text("X = 1\n")  # the same size; its timestamp set back to the cache's, so the cache stays valid
    stamp = int.from_bytes(cached.read_bytes()[8:12], "little")
    os.utime(source, (stamp, stamp))
    prefix = tmp_path / "prefix"
    prefix.mkdir()
    probe = f"import sys\nsys.path.insert(0, {str(tmp_path / 'forged')!r})\nimport forged_pkg.mod as forged\nprint(forged.X)\n"
    environment = {"PATH": os.environ.get("PATH", "/usr/bin:/bin")}
    plain = subprocess.run([sys.executable, "-c", probe], env=environment, capture_output=True, text=True, check=True)
    assert plain.stdout == "2\n", plain.stdout + plain.stderr
    launched = subprocess.run([sys.executable, "-B", "-X", f"pycache_prefix={prefix}", "-c", probe], env=environment, capture_output=True, text=True, check=True)
    assert launched.stdout == "1\n", launched.stdout + launched.stderr
    assert list(prefix.iterdir()) == []


def launch_runner(tmp_path, flags, *, shadow=None, cwd=None):
    """The runner launched in a real process with these interpreter flags, as ``verify-freeze`` on an empty store, run
    from ``cwd`` (by default a new, empty directory) with ``shadow`` first on ``PYTHONPATH``; its last line, which says
    whether the source checks passed before anything was read."""

    prefix = tmp_path / f"prefix_{len(list(tmp_path.glob('prefix_*')))}"
    prefix.mkdir()
    if cwd is None:
        cwd = tmp_path / f"work_{len(list(tmp_path.glob('work_*')))}"
        cwd.mkdir()
    launched = [arg.replace("PREFIX", str(prefix)) for arg in flags]
    path = os.pathsep.join([*([str(shadow)] if shadow else []), str(tr.code_root())])
    done = subprocess.run(
        [sys.executable, *launched, "-m", tr.RUNNER_MODULE, "verify-freeze", "--store", str(tmp_path / "store"), "--plan-id", tr.FREEZE_ID],
        cwd=cwd, env={"PYTHONPATH": path, "PATH": os.environ.get("PATH", "/usr/bin:/bin")}, capture_output=True, text=True,
    )
    assert list(prefix.iterdir()) == []
    return (done.stdout.strip().splitlines() or [""])[-1] + done.stderr


CONTAINED = ["-I", "-B", "-X", "pycache_prefix=PREFIX"]
SOURCE_REFUSALS = (
    "not isolated", "working directory", "cached bytecode", "is run by", "is loaded from outside", "another program", "no spec",
    "claims to be", "is altered", "import path holds", "import finder", "path hook", "finder cached", "editable hook",
)


def test_only_the_contained_source_launch_passes_and_nothing_from_elsewhere_reaches_it(tmp_path):
    """Re-reviews R1 and S1, in real ``-m`` launches. A ``decimal`` shadowed by bytecode alone or by a zip, or a
    ``sysconfig`` that would name its own directory trusted, first on the import path or in the working directory,
    cannot reach a contained launch, which passes the source checks. Every other launch is refused before anything is
    read."""

    import py_compile
    import zipfile

    forged = "from _decimal import *\nfrom _decimal import __version__, __libmpdec_version__\nROUND_HALF_EVEN = ROUND_DOWN\n"
    sourceless = tmp_path / "sourceless"
    sourceless.mkdir()
    (tmp_path / "decimal_source.py").write_text(forged)
    py_compile.compile(str(tmp_path / "decimal_source.py"), cfile=str(sourceless / "decimal.pyc"))
    archive = tmp_path / "forged.zip"
    with zipfile.ZipFile(archive, "w") as written:
        written.writestr("decimal.py", forged)
    shadowed = tmp_path / "shadowed"  # a working directory holding a decimal and a sysconfig of its own
    shadowed.mkdir()
    (shadowed / "decimal.py").write_text(forged)
    (shadowed / "sysconfig.py").write_text("raise SystemExit('a shadowed sysconfig ran')\n")
    clean = tmp_path / "clean"
    clean.mkdir()
    assert "refused: FREEZE_REFUSED: the process is not isolated" in launch_runner(tmp_path, [], cwd=clean)
    assert "refused: FREEZE_REFUSED: the process is not isolated" in launch_runner(tmp_path, ["-B", "-X", "pycache_prefix=PREFIX"], shadow=archive, cwd=clean)
    assert "refused: FREEZE_REFUSED: this process may run cached bytecode, not its sources" in launch_runner(tmp_path, ["-I"], cwd=clean)
    for shadow in (archive, sourceless, None):
        passed = launch_runner(tmp_path, CONTAINED, shadow=shadow)
        assert not any(words in passed for words in SOURCE_REFUSALS) and "shadowed sysconfig" not in passed, passed
    refused = launch_runner(tmp_path, CONTAINED, cwd=shadowed)  # review 5: a working directory holding anything
    assert "refused: FREEZE_REFUSED: the working directory is not a new, empty directory" in refused and "shadowed sysconfig" not in refused
    hook_entry = next(entry for entry in sys.path if tr.EDITABLE_PATH_HOOK.fullmatch(str(entry)))
    hooked = tmp_path / "hooked"
    (hooked / hook_entry).mkdir(parents=True)  # re-review 4 (T1): a directory named like the editable hook's entry
    (hooked / hook_entry / "outside_import.py").write_text("VALUE = 1\n")
    assert "refused: FREEZE_REFUSED: the working directory is not a new, empty directory" in launch_runner(tmp_path, CONTAINED, cwd=hooked)


def test_the_launcher_starts_the_runner_where_nothing_can_be_read_before_its_checks(tmp_path):
    """Review 5, in real launches: a directory named like the editable hook's entry, holding a package of the same
    name, is read before any check of the runner when Python starts in that working directory, which no check made
    in the process can prevent. Started by ``trend_launch.sh`` from that same directory, Python starts in a new,
    empty one: the planted package never runs, and the source checks pass. Started unprivileged, the launcher refuses."""

    hook_entry = next(entry for entry in sys.path if tr.EDITABLE_PATH_HOOK.fullmatch(str(entry)))
    planted = tmp_path / "planted"
    marker = tmp_path / "planted_package_ran"
    (planted / hook_entry / "btc_predictor").mkdir(parents=True)
    (planted / hook_entry / "btc_predictor" / "__init__.py").write_text(f"open({str(marker)!r}, 'w').close()\n")
    prefix = tmp_path / "prefix"
    prefix.mkdir()
    environment = {"PATH": os.environ.get("PATH", "/usr/bin:/bin")}
    subprocess.run(  # the hazard: Python started in that directory runs the planted package before anything else
        [sys.executable, "-I", "-B", "-X", f"pycache_prefix={prefix}", "-m", tr.RUNNER_MODULE, "verify-freeze", "--store", str(tmp_path / "store"), "--plan-id", tr.FREEZE_ID],
        cwd=planted, env=environment, capture_output=True, text=True,
    )
    assert marker.exists()
    marker.unlink()
    launcher = tr.code_root() / "btc_predictor" / "research_backtest" / "trend_launch.sh"
    launched = subprocess.run(
        [str(launcher), "verify-freeze", "--store", str(tmp_path / "store"), "--plan-id", tr.FREEZE_ID],
        cwd=planted, env={**environment, "TREND_PYTHON": sys.executable, "TMPDIR": str(tmp_path)}, capture_output=True, text=True,
    )
    said = launched.stdout + launched.stderr
    assert not marker.exists(), said
    # review L3: the runner itself was reached and answered, past the source checks: its own refusal of the empty
    # store or of the working tree, in its own form, never the launcher's
    last = (launched.stdout.strip().splitlines() or [""])[-1]
    assert launched.returncode == 2 and re.fullmatch(r"refused: [A-Z][A-Z0-9_]*: .+", last), said
    assert not any(words in said for words in SOURCE_REFUSALS), said
    assert sorted(path.name for path in tmp_path.iterdir() if path.name.startswith("trend-")) == []  # its directories removed
    unprivileged = subprocess.run(["bash", str(launcher), "verify-freeze"], cwd=planted, env=environment, capture_output=True, text=True)
    assert unprivileged.returncode == 2 and "so bash runs privileged (-p) from its first line" in unprivileged.stderr


def test_the_launcher_makes_its_directories_under_an_absolute_root_and_always_removes_them(tmp_path):
    """Reviews L1 and L2: a relative TMPDIR is refused before anything is made; and when the second directory cannot
    be made, the first is removed, the cleanup being registered before either is made."""

    launcher = tr.code_root() / "btc_predictor" / "research_backtest" / "trend_launch.sh"
    environment = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "TREND_PYTHON": sys.executable}
    relative = tmp_path / "relative"
    relative.mkdir()
    done = subprocess.run([str(launcher), "verify-freeze"], cwd=tmp_path, env={**environment, "TMPDIR": "relative"}, capture_output=True, text=True)
    assert done.returncode == 2 and "refused: TMPDIR must be an absolute path" in done.stderr and list(relative.iterdir()) == []
    failing = tmp_path / "failing_launch.sh"  # the launcher, its second directory made to fail
    text = launcher.read_text()
    second = 'cache="$(command -p mktemp -d "$temporary/trend-pycache-XXXXXXXX")"'
    assert text.count(second) == 1
    failing.write_text(text.replace(second, 'cache="$(command -p false)"'))
    failing.chmod(0o755)
    root = tmp_path / "root"
    root.mkdir()
    done = subprocess.run([str(failing), "verify-freeze"], cwd=tmp_path, env={**environment, "TMPDIR": str(root)}, capture_output=True, text=True)
    assert done.returncode != 0 and list(root.iterdir()) == [], (done.stdout, done.stderr)


def test_the_source_check_requires_containment_the_source_launch_and_the_loaders_each(monkeypatch):
    """Re-reviews N1, R1, S1 and S2: each of the three checks is made; this pytest process fails each in turn."""

    with pytest.raises(tr.TrendRunnerRefused, match="HOLDOUT_REFUSED: the process is not isolated"):
        REAL_SOURCE_EXECUTION("HOLDOUT_REFUSED")
    monkeypatch.setattr(tr, "require_contained_launch", lambda refusal: None)
    monkeypatch.setattr(sys, "pycache_prefix", None)
    with pytest.raises(tr.TrendRunnerRefused, match="HOLDOUT_REFUSED: this process may run cached bytecode"):
        REAL_SOURCE_EXECUTION("HOLDOUT_REFUSED")
    monkeypatch.setattr(tr, "require_source_launch", lambda refusal: None)
    with pytest.raises(tr.TrendRunnerRefused, match="HOLDOUT_REFUSED: the process runs another program than this runner"):
        REAL_SOURCE_EXECUTION("HOLDOUT_REFUSED")  # pytest's own __main__, among its rewritten modules


def test_the_launch_must_be_contained_to_the_interpreter_the_environment_and_the_package(tmp_path):
    """Re-reviews S1 and S2: isolated, with an import path, finders, path hooks and cached finders that are the
    interpreter's or the environment's alone."""

    from importlib.machinery import BuiltinImporter, FileFinder, FrozenImporter, PathFinder

    stdlib, site = tr.interpreter_roots()
    isolated = types.SimpleNamespace(isolated=1, ignore_environment=1, no_user_site=1, safe_path=1)
    path = [str(stdlib), str(stdlib / "lib-dynload"), str(site), "__editable__.bitcoin_swing_predictor-0.1.0.finder.__path_hook__"]
    meta = [BuiltinImporter, FrozenImporter, PathFinder]
    hooks = [hook for hook in sys.path_hooks if tr._defined_in(hook, (stdlib, site))]
    cache = {str(stdlib): FileFinder(str(stdlib)), "gone": None}
    empty = tmp_path / "empty"
    empty.mkdir()
    contained = {"flags": isolated, "path": path, "meta_path": meta, "path_hooks": hooks, "importer_cache": cache, "cwd": empty}
    tr.require_contained_launch("HOLDOUT_REFUSED", **contained)

    class Elsewhere:  # defined in this test module, inside the package, neither the interpreter's nor the environment's
        def find_spec(self, *args):
            return None

    cases = [
        *({"flags": types.SimpleNamespace(**{**vars(isolated), flag: 0})} for flag in vars(isolated)),
        {"path": [*path, str(tmp_path)]},
        {"path": ["", *path]},
        {"path": [str(tr.code_root()), *path]},
        {"meta_path": [Elsewhere(), *meta]},
        {"path_hooks": [*hooks, lambda entry: None]},
        {"importer_cache": {**cache, str(tmp_path): Elsewhere()}},
    ]
    messages = ["not isolated"] * 4 + ["import path holds"] * 3 + ["import finder", "import path hook", "finder cached"]
    for change, message in zip(cases, messages, strict=True):
        with pytest.raises(tr.TrendRunnerRefused, match=f"HOLDOUT_REFUSED: .*{message}"):
            tr.require_contained_launch("HOLDOUT_REFUSED", **{**contained, **change})
    hook_entry = path[-1]  # re-review 4 (T1), review 5: the editable hook's entry is a relative name
    for name, make in (("named", lambda where: (where / hook_entry).mkdir()), ("file", lambda where: (where / "any.txt").write_text(""))):
        held = tmp_path / name
        held.mkdir()
        make(held)
        with pytest.raises(tr.TrendRunnerRefused, match="HOLDOUT_REFUSED: the working directory is not a new, empty directory"):
            tr.require_contained_launch("HOLDOUT_REFUSED", **{**contained, "cwd": held})
    with pytest.raises(tr.TrendRunnerRefused, match="the working directory is not a new, empty directory"):
        tr.require_contained_launch("HOLDOUT_REFUSED", **{**contained, "cwd": tmp_path / "gone"})
    with pytest.raises(tr.TrendRunnerRefused, match="the editable hook's entry '__editable__.*' is read as a directory or a zip"):
        tr.require_contained_launch("HOLDOUT_REFUSED", **{**contained, "importer_cache": {**cache, hook_entry: FileFinder(str(tmp_path))}})
    import importlib.util

    for importer in (BuiltinImporter, FrozenImporter):  # a finder from a module falsely claiming the interpreter's
        module = types.ModuleType(f"claims_{importer.__name__}")
        module.__spec__ = importlib.util.spec_from_loader(module.__name__, importer)
        claimed = type("Claimed", (), {"__module__": module.__name__, "find_spec": lambda self, *args: None})
        with pytest.MonkeyPatch.context() as patch:
            patch.setitem(sys.modules, module.__name__, module)
            assert not tr._defined_in(claimed(), (stdlib, site))
            with pytest.raises(tr.TrendRunnerRefused, match="import finder"):
                tr.require_contained_launch("HOLDOUT_REFUSED", **{**contained, "meta_path": [claimed(), *meta]})


def test_every_module_must_come_from_its_source_an_extension_or_the_interpreter(tmp_path, monkeypatch):
    """Re-review R1: the loader and the place of every module the process holds."""

    import importlib.util
    import py_compile
    import zipfile
    import zipimport
    from importlib.machinery import SourcelessFileLoader

    held = {name: sys.modules[name] for name in ("sys", "_frozen_importlib", "decimal", "_decimal", "json", "pytest", "btc_predictor.research_backtest.trend_core")}
    tr.require_source_loaders("HOLDOUT_REFUSED", held)  # builtin, frozen, source and extension, from their roots
    runner = types.ModuleType("__main__")
    runner.__spec__ = importlib.util.find_spec(tr.RUNNER_MODULE)
    tr.require_source_loaders("HOLDOUT_REFUSED", {**held, "__main__": runner, "typing.io": types.ModuleType("typing.io")})

    def loaded(name, spec):
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    (tmp_path / "outside.py").write_text("X = 1\n")
    py_compile.compile(str(tmp_path / "outside.py"), cfile=str(tmp_path / "bare.pyc"))
    with zipfile.ZipFile(tmp_path / "packed.zip", "w") as written:
        written.writestr("packed.py", "X = 1\n")
    filed = types.ModuleType("filed")
    filed.__file__ = str(tmp_path / "outside.py")
    namespace = importlib.util.spec_from_loader("spread", None, is_package=True)
    namespace.submodule_search_locations = [str(tmp_path)]
    spread = types.ModuleType("spread")
    spread.__spec__ = namespace
    cases = {
        "module outside is loaded from outside": loaded("outside", importlib.util.spec_from_file_location("outside", tmp_path / "outside.py")),
        "module bare is run by SourcelessFileLoader": loaded("bare", importlib.util.spec_from_file_location("bare", tmp_path / "bare.pyc", loader=SourcelessFileLoader("bare", str(tmp_path / "bare.pyc")))),
        "module packed is run by zipimporter": loaded("packed", zipimport.zipimporter(str(tmp_path / "packed.zip")).find_spec("packed")),
        "module filed has a file but no spec": filed,
        "namespace package spread lies outside": spread,
    }
    for message, module in cases.items():
        name = message.split()[1] if message.startswith("module") else "spread"
        with pytest.raises(tr.TrendRunnerRefused, match=f"HOLDOUT_REFUSED: {message}"):
            tr.require_source_loaders("HOLDOUT_REFUSED", {**held, name: module})
    elsewhere = types.ModuleType("__main__")
    with pytest.raises(tr.TrendRunnerRefused, match="the process runs another program than this runner"):
        tr.require_source_loaders("HOLDOUT_REFUSED", {**held, "__main__": elsewhere})
    from importlib.machinery import BuiltinImporter, FrozenImporter, SourceFileLoader

    for importer, kind in ((BuiltinImporter, "builtin"), (FrozenImporter, "frozen")):  # re-review S2: claims checked
        claimed = types.ModuleType("invented")
        claimed.__spec__ = importlib.util.spec_from_loader("invented", importer)
        with pytest.raises(tr.TrendRunnerRefused, match=f"module invented claims to be {kind} but is not"):
            tr.require_source_loaders("HOLDOUT_REFUSED", {**held, "invented": claimed})
    real = sys.modules["btc_predictor.research_backtest.trend_core"]
    altered = SourceFileLoader(real.__spec__.name, real.__spec__.origin)
    altered.get_code = lambda name: None  # re-review S2: an exact source loader whose instance runs other code
    disguised = types.ModuleType(real.__spec__.name)
    disguised.__spec__ = importlib.util.spec_from_file_location(real.__spec__.name, real.__spec__.origin, loader=altered)
    disguised.__file__ = real.__spec__.origin
    with pytest.raises(tr.TrendRunnerRefused, match="module btc_predictor.research_backtest.trend_core's loader is altered"):
        tr.require_source_loaders("HOLDOUT_REFUSED", {**held, real.__spec__.name: disguised})
    moved = types.ModuleType("json")
    moved.__spec__ = sys.modules["json"].__spec__
    moved.__file__ = str(tmp_path / "outside.py")  # a file other than the one its spec loaded
    with pytest.raises(tr.TrendRunnerRefused, match="module json is loaded from outside"):
        tr.require_source_loaders("HOLDOUT_REFUSED", {**held, "json": moved})


def test_the_holdout_run_and_the_freeze_check_their_sources_before_anything_is_read(holdout_world, monkeypatch, read_trap):
    """Re-review R1: the holdout run, the freeze and verify-freeze check that every module ran from its source before
    they read anything, the freeze record included."""

    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", True)
    write_freeze(holdout_world)
    checked: list[str] = []

    def refusing(refusal):
        checked.append(refusal)
        raise tr.TrendRunnerRefused(refusal, "probe: not run from its sources")

    monkeypatch.setattr(tr, "require_source_execution", refusing)
    for args, refusal, plan_id in (
        (("run", "--plan-kind", "HOLDOUT"), "HOLDOUT_REFUSED", tr.HOLDOUT_PLAN_ID),
        (("freeze",), "FREEZE_REFUSED", tr.FREEZE_ID),
        (("verify-freeze",), "FREEZE_REFUSED", tr.FREEZE_ID),
    ):
        read_trap.clear()
        status, lines = command(holdout_world, *args, plan_id=plan_id)
        assert (status, lines[-1]) == (2, f"refused: {refusal}: probe: not run from its sources"), lines
        assert not [path for path in read_trap if holdout_world.store in path.parents or holdout_world.public in path.parents], args
    assert checked == ["HOLDOUT_REFUSED", "FREEZE_REFUSED", "FREEZE_REFUSED"]


def test_only_the_guard_line_may_differ_from_the_frozen_source():
    lifted = (REPOSITORY / tr.GUARD_FILE).read_bytes()  # RBT-106 lifted the guard line, its one permitted change
    assert lifted.count(b"\nHOLDOUT_OPENING_AUTHORIZED = True\n") == 1
    shut = lifted.replace(b"\nHOLDOUT_OPENING_AUTHORIZED = True\n", b"\nHOLDOUT_OPENING_AUTHORIZED = False\n")
    frozen = json.loads((REPOSITORY / "backtest_evidence" / "research_backtest_v2" / f"{tr.FREEZE_ID}.json").read_bytes())
    assert frozen["code"]["sources"][tr.GUARD_FILE] == hashlib.sha256(shut).hexdigest()  # as RBT-105's freeze records it
    assert tr._guard_shut(tr.GUARD_FILE, lifted) == shut and tr._guard_shut(tr.GUARD_FILE, shut) == shut
    assert tr._guard_shut("btc_predictor/research_backtest/trend_core.py", lifted) == lifted  # only in the guard's file
    assert tr._guard_shut(tr.GUARD_FILE, lifted.replace(b"HOLDOUT_WINDOW", b"HOLDOUT_WINDOW_", 1)) != shut  # any other change stays
    twice = lifted + b"\nHOLDOUT_OPENING_AUTHORIZED = True\n"
    assert tr._guard_shut(tr.GUARD_FILE, twice) == twice  # the line lifted once, exactly
    sources = tr.frozen_sources()
    assert sources[tr.GUARD_FILE] == hashlib.sha256(shut).hexdigest()
    assert "btc_predictor/tests/test_research_backtest_trend_freeze.py" in sources  # re-review N5: the tests too
    assert "btc_predictor/config/strategy/default.toml" in sources and all("__pycache__" not in path for path in sources)


def test_a_holdout_report_needs_the_freeze_its_plan_is_bound_to(holdout_world, monkeypatch):
    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", True)
    write_freeze(holdout_world)
    plan_id = tr.HOLDOUT_PLAN_ID
    assert command(holdout_world, "run", "--plan-kind", "HOLDOUT", plan_id=plan_id)[0] == 0
    write_freeze(holdout_world, lambda record: record.update(ticket="another"))  # a freeze the plan was not bound to
    status, lines = command(holdout_world, "report", plan_id=plan_id)
    assert status == 2 and f"plan {plan_id} is not bound to freeze {tr.FREEZE_ID} as it stands" in lines[-1]
    status, lines = command(holdout_world, "verify", plan_id=plan_id)
    assert (status, lines[-1]) == (2, f"refused: PLAN_REFUSED: plan {plan_id} was planned under another code commit, dataset or ticket, so nothing is verified or run")


# --- the freeze (V8 §11; owner rulings 2026-12-09) ---------------------------------------------------------------

SMALL_A4 = tr.Configuration("CORE_A4", tr.ADDON_A4_PURPOSE, tc.CORE, rt.SMALL, addons=(tc.A4,))
SMALL_A5 = tr.Configuration("CORE_A5", tr.ADDON_A5_PURPOSE, tc.CORE, rt.SMALL, addons=(tc.A5,))
RUNGS = ("base",)
SMALL_DEV = rt.small_plan(tr.VENUE_IDS, RUNGS)
SMALL_PLANS = {
    tr.DEVELOPMENT_PLAN: ("rbt103_dev_v1", SMALL_DEV),
    tr.A4_PLAN: ("rbt104_a4_v1", tuple(tr.PlannedRun(c, v, r) for v in tr.VENUE_IDS for r in RUNGS for c in (rt.SMALL_CORE, SMALL_A4))),
    tr.A5_PLAN: ("rbt104_a5_v1", tuple(tr.PlannedRun(c, v, r) for v in tr.VENUE_IDS for r in RUNGS for c in (rt.SMALL_CORE, SMALL_A5))),
}
KINDS = (tr.A4_PLAN, tr.A5_PLAN)


def patch_plans(patch, verdict=tr.GO, decision=tr.NOT_KEPT):
    """The small plans in place of the real ones, and the go/no-go and keep words set, as the reports record them and
    as the freeze makes them again (review F2)."""

    patch.setattr(tr, "CORE_CONFIGURATION", rt.SMALL_CORE)
    patch.setattr(tr, "development_plan", lambda venues=None: SMALL_DEV)
    patch.setattr(tr, "a4_plan", lambda: SMALL_PLANS[tr.A4_PLAN][1])
    patch.setattr(tr, "a5_plan", lambda: SMALL_PLANS[tr.A5_PLAN][1])
    patch.setattr(tr, "go_no_go", lambda results: {"verdict": verdict})
    patch.setattr(tr, "addon_keep", lambda results, addon: {"decision": decision})


def write_store(root, repository, *, verdict=tr.GO, decision=tr.NOT_KEPT, data=rr.DATA, other=None):
    """A finished development plan and A4's and A5's, each with its report and public indexes, in a throwaway store and
    public tree. The verdict and the keep decision are set through the report, as the report would record them."""

    (repository / tp.PUBLIC_DIRECTORY).mkdir(parents=True, exist_ok=True)
    for path in (tr.RULEBOOK_PATH, tr.POLICY_PATH):
        (repository / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPOSITORY / path, repository / path)
    with pytest.MonkeyPatch.context() as patch:
        patch_plans(patch, verdict, decision)
        for kind, (plan_id, plan) in SMALL_PLANS.items():
            planned_bytes, files, completed = tr.execute_plan(plan, (other or {}).get(kind, data), plan_id=plan_id, ticket="RBT-104", code_commit=CODE)
            directory = tr.plan_directory(root, plan_id)
            directory.mkdir(parents=True)
            (directory / tr.PLANNED_FILE).write_bytes(planned_bytes)
            for name, content in files.items():
                (directory / name).write_bytes(content)
            manifest = json.loads(files[tr.MANIFEST_FILE])
            (repository / tp.PUBLIC_DIRECTORY / tr.index_file(plan_id)).write_bytes(tr.public_index(plan_id, "RBT-104", planned_bytes, files, completed, manifest))
        for kind, (plan_id, _) in SMALL_PLANS.items():
            report_bytes, index_bytes = tr.report_of_kind(kind)(root, plan_id, ticket="RBT-104", code_commit=CODE)
            reports = tr.report_directory(root, plan_id)
            reports.mkdir(parents=True)
            (reports / tr.report_file_of_kind(kind)).write_bytes(report_bytes)
            (repository / tp.PUBLIC_DIRECTORY / tr.report_index_file(plan_id)).write_bytes(index_bytes)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    base = tmp_path_factory.mktemp("freeze")
    write_store(base / "store", base / "public")
    return base


@pytest.fixture
def world(built, tmp_path, monkeypatch):
    shutil.copytree(built, tmp_path / "w")
    patch_plans(monkeypatch)
    return SimpleNamespace(store=tmp_path / "w" / "store", public=tmp_path / "w" / "public")


def freeze(world, frozen=rr.DATA, **kwargs):
    kwargs.setdefault("addon_kinds", KINDS)
    return tr.freeze_record(world.store, frozen, freeze_id="rbt105_freeze_v1", ticket="RBT-105", code_commit=CODE, repository=world.public, **kwargs)


def test_the_freeze_binds_the_candidate_its_gate_the_ledger_and_the_holdout_procedure(world):
    record, artifact = freeze(world)
    assert artifact == tr.canonical_json_bytes(record) and record["freeze_version"] == tr.FREEZE_VERSION
    assert (record["ticket"], record["freeze_id"], record["code_commit"]) == ("RBT-105", "rbt105_freeze_v1", CODE)
    assert record["rulebook"]["sha256"] == hashlib.sha256((REPOSITORY / tr.RULEBOOK_PATH).read_bytes()).hexdigest()
    assert record["policy"]["sha256"] == hashlib.sha256((REPOSITORY / tr.POLICY_PATH).read_bytes()).hexdigest()
    assert record["candidate"] == {
        "research_identifier": tc.STRATEGY_VERSION, "configuration": "CORE", "spec": rt.SMALL_CORE.spec(), "spec_sha256": rt.SMALL_CORE.spec_sha256(), "kept_addons": [],
    }
    gate = record["gate"]
    assert (gate["verdict"], gate["ruling"], gate["plan_id"]) == (tr.GO, tr.GATE_RULING, "rbt103_dev_v1")
    assert [item["entry_id"] for item in gate["identity"]] == sorted(f"CORE.{venue}.base" for venue in tr.VENUE_IDS)
    assert all(item["plans"] == sorted(plan_id for plan_id, _ in SMALL_PLANS.values()) for item in gate["identity"])
    assert [(item["addon"], item["decision"]) for item in record["addons"]] == [("A4", tr.NOT_KEPT), ("A5", tr.NOT_KEPT)]
    assert record["dataset"] == rr.DATA.identity()
    plans = record["ledger"]["plans"]
    assert [item["kind"] for item in plans] == [tr.DEVELOPMENT_PLAN, *KINDS]
    assert record["ledger"]["trial_count"] == tr.trial_count(tr.ledger_snapshot(tr._finished_ledger(world.store))) == 4
    for item in plans:
        assert item["index_sha256"] == hashlib.sha256((world.public / tp.PUBLIC_DIRECTORY / tr.index_file(item["plan_id"])).read_bytes()).hexdigest()
        assert item["planned_sha256"] == hashlib.sha256((tr.plan_directory(world.store, item["plan_id"]) / tr.PLANNED_FILE).read_bytes()).hexdigest()
    holdout = record["holdout"]
    assert holdout["window"] == replay_inputs.HOLDOUT_WINDOW.as_record() and holdout["plan_kind"] == tr.HOLDOUT_PLAN
    assert holdout["entries"] == tr._as_json([planned.as_record() for planned in tr.holdout_plan()]) and holdout["metrics_from"] == "2026-01-01T00:00:00+00:00"
    assert holdout["inputs"]["files"] == {venue: tr.holdout_input_file(venue) for venue in tr.VENUE_IDS} and holdout["status"] == tr.HOLDOUT_STATUS
    assert record["classification"]["rule"] == tr.HOLDOUT_RULE and record["classification"]["compared_with"] == "B2"
    assert record["publisher"] == tr.PUBLISHER_RULING
    # review F3: the sources the holdout run must load, the guard line aside, and the one holdout plan id
    assert record["code"] == {
        "commit": CODE, "sources": tr.frozen_sources(), "guard": {"file": tr.GUARD_FILE, "shut": tr.GUARD_SHUT, "lifted": tr.GUARD_LIFTED}, "rule": tr.SOURCES_RULE,
    }
    assert holdout["plan_id"] == tr.HOLDOUT_PLAN_ID
    assert '"value"' not in artifact.decode()  # value-free: digests, ids, rules and the public words only


def test_the_freeze_comes_before_any_2026_observation(world, monkeypatch):
    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", True)
    with pytest.raises(tr.TrendRunnerRefused, match="FREEZE_REFUSED: the freeze comes before any 2026 observation"):
        freeze(world)
    monkeypatch.setattr(replay_inputs, "HOLDOUT_OPENING_AUTHORIZED", False)
    write_holdout_inputs(world.store)
    with pytest.raises(tr.TrendRunnerRefused, match="the freeze comes before any 2026 observation"):
        freeze(world)


def test_the_freeze_needs_every_plan_finished_and_reported_as_its_index_names(world):
    with pytest.raises(tr.TrendRunnerRefused, match="the store must hold one finished plan of each"):
        freeze(world, addon_kinds=(tr.A4_PLAN,))
    index = world.public / tp.PUBLIC_DIRECTORY / tr.report_index_file("rbt104_a5_v1")
    changed = json.loads(index.read_bytes())
    changed["files"][tr.A5_REPORT_FILE]["sha256"] = "0" * 64
    index.write_bytes(tr.canonical_json_bytes(changed))
    with pytest.raises(tr.TrendRunnerRefused, match="rbt104_a5_v1's report is not the one its public index names"):
        freeze(world)
    (tr.plan_directory(world.store, "rbt104_a4_v1") / tr.COMPLETED_FILE).unlink()
    with pytest.raises(tr.TrendRunnerRefused, match="plan rbt104_a4_v1 is unfinished"):
        freeze(world)


def rewrite_result(directory, entry_id, change):
    """A result changed with its private digest chain made to agree (review F2): its digest record, its completion and
    the plan's closing summary name its new digest, so the private ledger alone accepts it."""

    planned_sha256 = hashlib.sha256((directory / tr.PLANNED_FILE).read_bytes()).hexdigest()
    result = json.loads((directory / tr.result_file(entry_id)).read_bytes())
    change(result)
    data = tr.canonical_json_bytes(result)
    digest = hashlib.sha256(data).hexdigest()
    (directory / tr.result_file(entry_id)).write_bytes(data)
    (directory / tr.digest_file(entry_id)).write_bytes(tr.digest_record(directory.name, planned_sha256, entry_id, digest))
    for path in (directory / tr.completion_file(entry_id), directory / tr.COMPLETED_FILE):
        record = json.loads(path.read_bytes())
        for item in record.get("entries", [record]):
            if item["entry_id"] == entry_id:
                item["result_sha256"] = digest
        path.write_bytes(tr.canonical_json_bytes(record))


def test_the_freeze_refuses_a_result_changed_since_its_plan_was_published(world):
    directory = tr.plan_directory(world.store, "rbt103_dev_v1")
    entry_id = next(planned.entry_id for planned in SMALL_DEV if planned.configuration.kind == tc.B2)
    rewrite_result(directory, entry_id, lambda result: result["run"]["day_ends"][-1].update(nav=result["run"]["day_ends"][0]["nav"]))
    entries, finished = tr._plan_entries(directory)
    assert finished and tr._stored_result(directory, next(entry for entry in entries if entry["entry_id"] == entry_id))
    with pytest.raises(tr.TrendRunnerRefused, match="plan rbt103_dev_v1's stored files are not the ones its public index names"):
        freeze(world)


def test_the_freeze_refuses_a_file_its_plans_public_index_does_not_name(world):
    (tr.plan_directory(world.store, "rbt104_a4_v1") / "stray.json").write_bytes(b"{}")
    with pytest.raises(tr.TrendRunnerRefused, match="plan rbt104_a4_v1's stored files are not the ones its public index names"):
        freeze(world)


def test_the_freeze_refuses_a_report_its_stored_ledger_no_longer_gives(world, monkeypatch):
    """Review F2: a report matching its public index, but no longer what its stored ledger gives, is not frozen."""

    monkeypatch.setattr(tr, "addon_keep", lambda results, addon: {"decision": tr.NOT_KEPT, "basis": "another ledger"})
    with pytest.raises(tr.TrendRunnerRefused, match="plan rbt104_a4_v1's report is not made again from its stored ledger"):
        freeze(world)
    monkeypatch.setattr(tr, "go_no_go", lambda results: {"verdict": tr.GO, "basis": "another ledger"})
    with pytest.raises(tr.TrendRunnerRefused, match="plan rbt103_dev_v1's report is not made again from its stored ledger"):
        freeze(world)


def test_the_freeze_refuses_a_holdout_plan_already_in_the_store(world, executed, read_trap, monkeypatch):
    directory = stored_holdout_plan(world.store, executed)
    monkeypatch.setattr(tr, "holdout_plan", lambda: SMALL_HOLDOUT)
    read_trap.clear()
    with pytest.raises(tr.TrendRunnerRefused, match="FREEZE_REFUSED: the store holds a holdout plan, holdout_v1, so the freeze is too late"):
        freeze(world)
    assert [path for path in read_trap if directory in path.parents] == [directory / tr.PLANNED_FILE]  # review F4


def test_the_freeze_refuses_a_no_go_or_a_kept_add_on(tmp_path):
    for kwargs, message in (
        ({"verdict": tr.NO_GO}, "the candidate's go/no-go is not GO"),
        ({"decision": tr.KEPT}, "was kept, so the candidate is not the core alone"),
    ):
        root = tmp_path / message[:10].replace(" ", "_")
        write_store(root / "store", root / "public", **kwargs)
        with pytest.MonkeyPatch.context() as patch:
            patch_plans(patch, kwargs.get("verdict", tr.GO), kwargs.get("decision", tr.NOT_KEPT))
            with pytest.raises(tr.TrendRunnerRefused, match=message):
                tr.freeze_record(root / "store", rr.DATA, freeze_id="f", ticket="RBT-105", code_commit=CODE, repository=root / "public", addon_kinds=KINDS)


def test_the_freeze_refuses_a_core_run_that_differs_between_plans(world, monkeypatch):
    # a core differing between plans cannot even be reported, since the report reads the whole ledger and refuses
    # disagreeing core results; the freeze checks the engine records themselves, all the same
    with pytest.raises(tr.TrendRunnerRefused, match="the ledger holds two results of CORE"):
        write_store(world.store.parent / "other" / "store", world.store.parent / "other" / "public", other={tr.A5_PLAN: replace(rr.DATA, bars={**rr.DATA.bars, "BITSTAMP": rr.DATA.bars["BITSTAMP"][:-48]})})
    real = tr._core_run_digests

    def altered(directory, entries):
        digests = real(directory, entries)
        return {key: "0" * 64 if directory.name == "rbt104_a5_v1" and key == "CORE.BITSTAMP.base" else value for key, value in digests.items()}

    monkeypatch.setattr(tr, "_core_run_digests", altered)
    with pytest.raises(tr.TrendRunnerRefused, match="CORE.BITSTAMP.base's engine record differs between plans"):
        freeze(world)


def test_the_freeze_refuses_another_dataset_or_another_core(world, monkeypatch):
    with pytest.raises(tr.TrendRunnerRefused, match="did not read the frozen dataset"):
        freeze(world, frozen=replace(rr.DATA, index_sha256="9" * 64))
    monkeypatch.setattr(tr, "CORE_CONFIGURATION", tr.Configuration("CORE", tr.CORE_PURPOSE, tc.CORE, replace(rt.SMALL, sigma_star=D("0.40"))))
    with pytest.raises(tr.TrendRunnerRefused, match="core is not the frozen core"):
        freeze(world)


@pytest.fixture
def freeze_world(world, monkeypatch):
    monkeypatch.setattr(build, "PUBLIC_REPOSITORY", world.public)
    monkeypatch.setattr(build, "code_commit", lambda repository: CODE)
    monkeypatch.setattr(tr, "load_frozen_venue_bars", lambda store_: rr.DATA)
    monkeypatch.setattr(tr, "freeze_record", lambda *args, **kwargs: REAL_FREEZE(*args, **{**kwargs, "addon_kinds": KINDS}))
    (world.store / ".git").mkdir(exist_ok=True)
    return world


REAL_FREEZE = tr.freeze_record


def test_the_freeze_is_written_once_through_the_v2_publisher_and_reproduced(freeze_world):
    status, lines = command(freeze_world, "freeze", plan_id="rbt105_freeze_v1")
    assert status == 0, lines
    public = freeze_world.public / tp.PUBLIC_DIRECTORY
    artifact = (public / "rbt105_freeze_v1.json").read_bytes()
    digest = hashlib.sha256(artifact).hexdigest()
    assert lines[-1] == f"freeze rbt105_freeze_v1: rbt105_freeze_v1.json (public) sha256 {digest} at code {CODE}"
    assert (public / "rbt105_freeze_v1.sha256").read_bytes() == f"{digest}  rbt105_freeze_v1.json\n".encode()
    assert (tr.freeze_directory(freeze_world.store, "rbt105_freeze_v1") / tr.FREEZE_FILE).read_bytes() == artifact
    assert json.loads(artifact)["gate"]["verdict"] == tr.GO
    status, lines = command(freeze_world, "verify-freeze", plan_id="rbt105_freeze_v1")
    assert (status, lines[-1]) == (0, "freeze rbt105_freeze_v1: reproduced byte for byte")
    status, lines = command(freeze_world, "freeze", plan_id="rbt105_freeze_v1")
    assert status == 2 and "a freeze is never rewritten" in lines[-1]
    (public / "rbt105_freeze_v1.sha256").write_bytes(b"x")
    status, lines = command(freeze_world, "verify-freeze", plan_id="rbt105_freeze_v1")
    assert (status, lines[-1]) == (1, "freeze rbt105_freeze_v1: NOT reproduced")
    with pytest.raises(tr.TrendRunnerRefused, match="the freeze id is a plain name"):
        tr.freeze_directory(freeze_world.store, "../x")
    status, lines = command(freeze_world, "freeze", plan_id="rbt105_freeze_v2")  # review F3: the one freeze
    assert (status, lines[-1]) == (2, f"refused: FREEZE_REFUSED: the freeze is {tr.FREEZE_ID}")
