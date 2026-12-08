"""RBT-102: the ``swing_v2.0`` runner, its research ledger (policy V8 §7) and its outputs (V8 §13).

Every test is synthetic: hand-built hourly bars, a throwaway store and a
throwaway public tree. No real-data value is read or computed, no database or
network is touched, and the holdout stays NOT COLLECTED.
"""

from __future__ import annotations

import functools
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from dataclasses import replace
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest

from btc_predictor.research_backtest import dataset_build as build
from btc_predictor.research_backtest import trend_core as tc
from btc_predictor.research_backtest import trend_engine as te
from btc_predictor.research_backtest import trend_metrics as tm
from btc_predictor.research_backtest import trend_publish as tp
from btc_predictor.research_backtest import trend_runner as tr
from btc_predictor.tests.rbt102_trend_fixtures import COINBASE, D, costs_profile, hourly_bar, hourly_series, utc

REPOSITORY = Path(__file__).resolve().parents[2]
SMALL = tc.TrendCoreParameters(ladder=(2, 4), sigma_star=D("0.50"), volatility_window=2)
CODE = "c" * 40


def closes(days):
    return [D(round(100 * (1 + 0.3 * math.sin(index / 9)) + index * 0.2, 2)) for index in range(days)]


def frozen(days=40, extra=()):
    return tr.FrozenVenueBars(
        {"BITSTAMP": tuple(hourly_series(closes(days))) + tuple(extra), "COINBASE": tuple(hourly_series(closes(days), venue=COINBASE))},
        {"BITSTAMP": "a" * 64, "COINBASE": "b" * 64},
        "p" * 40,
        "i" * 64,
    )


SMALL_CORE = tr.Configuration("CORE", tr.CORE_PURPOSE, tc.CORE, SMALL)
SMALL_BENCHMARKS = tuple(tr.Configuration(name, tr.BENCHMARK_PURPOSE, kind, SMALL, compared_to="CORE") for name, kind in (("B1", tc.B1), ("B2", tc.B2), ("B3", tc.B3)))
SMALL_SENSITIVITY = tr.Configuration("SENS_SIGMA_0.40", tr.SENSITIVITY_PURPOSE, tc.CORE, replace(SMALL, sigma_star=D("0.40")), label=tr.SENSITIVITY_LABEL)


def small_plan(venues=("BITSTAMP",), rungs=("base",)):
    runs = []
    for venue in venues:
        for rung in rungs:
            runs.append(tr.PlannedRun(SMALL_CORE, venue, rung))
            runs.extend(tr.PlannedRun(benchmark, venue, rung) for benchmark in SMALL_BENCHMARKS)
        runs.append(tr.PlannedRun(SMALL_SENSITIVITY, venue, "base"))
    return tuple(runs)


def execute(plan=None, data=None, **kwargs):
    return tr.execute_plan(plan or small_plan(), data or frozen(), plan_id="test_plan_v1", ticket="RBT-102", code_commit=CODE, **kwargs)


# --- the V8 section 8 plan -----------------------------------------------------------------------------------


def test_the_development_plan_is_policy_v8_section_8():
    plan = tr.development_plan()
    assert len(plan) == 3 * (3 * 4 + 6) == 54 and len({run.entry_id for run in plan}) == 54
    bitstamp = [run.entry_id for run in plan if run.venue == "BITSTAMP"]
    assert bitstamp[:4] == ["CORE.BITSTAMP.optimistic", "B1.BITSTAMP.optimistic", "B2.BITSTAMP.optimistic", "B3.BITSTAMP.optimistic"]
    sensitivity = [run for run in plan if run.configuration.purpose == tr.SENSITIVITY_PURPOSE]
    assert {run.rung for run in sensitivity} == {"base"} and {run.configuration.label for run in sensitivity} == {tr.SENSITIVITY_LABEL}
    changes = {run.configuration.config_id: run.configuration.parameters for run in sensitivity}
    base = tc.RULEBOOK_PARAMETERS
    assert changes == {
        "SENS_LADDER_X0.5": replace(base, ladder=(10, 20, 40, 80)),
        "SENS_LADDER_X2": replace(base, ladder=(40, 80, 160, 320)),
        "SENS_SIGMA_0.40": replace(base, sigma_star=D("0.40")),
        "SENS_SIGMA_0.60": replace(base, sigma_star=D("0.60")),
        "SENS_WINDOW_30": replace(base, volatility_window=30),
        "SENS_WINDOW_90": replace(base, volatility_window=90),
    }
    assert tr.CORE_CONFIGURATION.parameters == base and all(config.parameters == base for config in tr.BENCHMARK_CONFIGURATIONS)
    specs = {run.configuration.config_id: run.configuration.spec_sha256() for run in plan}
    assert len(set(specs.values())) == 10  # the core, three benchmarks and six variants are distinct configurations
    for venues, rungs in (((), ("base",)), (("KRAKEN",), ("base",)), (("BITSTAMP", "BITSTAMP"), ("base",)), (("BITSTAMP",), ("cheap",))):
        with pytest.raises(tr.TrendRunnerRefused, match="PLAN_REFUSED"):
            tr.development_plan(venues, rungs)


def test_a_configuration_is_a_trial_or_a_benchmark_never_both():
    for bad in (
        dict(config_id="X", purpose=tr.BENCHMARK_PURPOSE, kind=tc.CORE, compared_to="CORE"),
        dict(config_id="X", purpose=tr.CORE_PURPOSE, kind=tc.B1),
        dict(config_id="X", purpose=tr.BENCHMARK_PURPOSE, kind=tc.B1),
        dict(config_id="X", purpose=tr.CORE_PURPOSE, kind=tc.CORE, compared_to="CORE"),
        dict(config_id="a/b", purpose=tr.CORE_PURPOSE, kind=tc.CORE),
        dict(config_id="X", purpose="TUNING", kind=tc.CORE),
    ):
        with pytest.raises(tr.TrendRunnerRefused, match="PLAN_REFUSED"):
            tr.Configuration(**bad)


# --- one plan's runs and outputs --------------------------------------------------------------------------------


def test_every_planned_entry_is_written_before_any_result_and_completed_after():
    planned_bytes, files, completed = execute()
    planned = json.loads(planned_bytes)
    assert planned["written_before_any_result"] is True and planned["ledger_version"] == tr.LEDGER_VERSION
    assert [entry["entry_id"] for entry in planned["entries"]] == [run.entry_id for run in small_plan()]
    assert all(set(entry) == {"entry_id", "config_id", "purpose", "label", "spec", "spec_sha256", "venue", "rung", "result_file"} for entry in planned["entries"])
    assert completed["planned_sha256"] == hashlib.sha256(planned_bytes).hexdigest()
    assert [entry["status"] for entry in completed["entries"]] == [tr.COMPLETED] * 5
    for entry in completed["entries"]:
        assert entry["result_sha256"] == hashlib.sha256(files[f"{entry['entry_id']}.result.json"]).hexdigest()
    assert sorted(files) == sorted(
        [*(f"{run.entry_id}.result.json" for run in small_plan()), *(f"completion_{run.entry_id}.json" for run in small_plan())]
        + [*(f"digest_{run.entry_id}.json" for run in small_plan()), tr.COMPLETED_FILE, tr.MANIFEST_FILE]
    )
    assert json.loads(files[tr.COMPLETED_FILE]) == completed
    # review F1: each run's own completion binds the planned file and agrees with the closing summary
    for entry in completed["entries"]:
        own = json.loads(files[f"completion_{entry['entry_id']}.json"])
        assert own == {"ledger_version": tr.LEDGER_VERSION, "plan_id": "test_plan_v1", "planned_sha256": completed["planned_sha256"], **entry}
        # review V1: so does its digest record, naming the digest its completion names
        assert json.loads(files[f"digest_{entry['entry_id']}.json"]) == {
            "ledger_version": tr.LEDGER_VERSION, "plan_id": "test_plan_v1", "planned_sha256": completed["planned_sha256"],
            "entry_id": entry["entry_id"], "result_sha256": entry["result_sha256"],
        }


def test_each_run_is_completed_durably_when_it_ends_before_the_next_starts():
    """Review F1: ``persist`` receives each run's completion, with its result, as the run ends. Review V1: a run
    with a result first has that result's digest record persisted on its own."""

    persisted: list[list[str]] = []
    started: list[str] = []
    _, files, completed = execute(progress=started.append, persist=lambda written: persisted.append(sorted(written)) or started.append("persisted"))
    plan = small_plan()
    assert persisted == [names for run in plan for names in ([run.digest_file], sorted([run.result_file, run.completion_file]))]
    assert started == [line for run in plan for line in (f"run {run.entry_id}", "persisted", "persisted")]
    assert all(name in files for names in persisted for name in names)


def test_each_result_carries_its_manifests_counts_and_metrics():
    _, files, _ = execute()
    result = json.loads(files["CORE.BITSTAMP.base.result.json"])
    assert result["run_manifest"]["code_commit"] == CODE and result["run_manifest"]["entry_id"] == "CORE.BITSTAMP.base"
    assert result["run_manifest"]["policy"] == "RESEARCH_BACKTEST_POLICY_V8" and result["run_manifest"]["cost_rung"] == "base"
    assert result["run_manifest"]["window"]["end_exclusive"] == "2026-01-01T00:00:00+00:00"
    assert result["dataset_manifest"]["venue_manifest_sha256"] == "a" * 64 and result["dataset_manifest"]["private_dataset_commit"] == "p" * 40
    assert sum(result["decision_counts"].values()) == 2192 and result["decision_counts"]["NO_DECISION_INCOMPLETE_DAY"] == 2192 - 40
    assert result["metrics"]["first_instant"] == result["run"]["trading_start"] and result["metrics"]["last_instant"] == "2026-01-01T00:00:00+00:00"
    sensitivity = json.loads(files["SENS_SIGMA_0.40.BITSTAMP.base.result.json"])
    assert sensitivity["label"] == tr.SENSITIVITY_LABEL and sensitivity["entry"]["purpose"] == tr.SENSITIVITY_PURPOSE


def test_b3_matches_the_cores_mean_exposure_and_reports_its_own():
    _, files, _ = execute()
    core = json.loads(files["CORE.BITSTAMP.base.result.json"])
    b3 = json.loads(files["B3.BITSTAMP.base.result.json"])
    ebar = core["metrics"]["metrics"]["mean_exposure"]
    assert b3["matched_exposure"]["mean_exposure"] == ebar and b3["matched_exposure"]["target"] == ebar["value"]
    assert b3["matched_exposure"]["cap_applied"] is False and b3["run"]["strategy"] == {"kind": tc.B3, "constant_target": ebar["value"]}
    assert b3["matched_exposure"]["realized_mean_exposure"] == b3["metrics"]["metrics"]["mean_exposure"]
    assert b3["run"]["trading_start"] == core["run"]["trading_start"]


def test_b3_is_capped_at_one_and_not_run_when_the_mean_exposure_is_undefined(monkeypatch):
    real = tm.mean_exposure

    def above_one(run, first, last):
        found = real(run, first, last)
        return tm.Metric(D("1.25"), count=found.count) if run.strategy.kind == tc.CORE else found

    monkeypatch.setattr(tm, "mean_exposure", above_one)
    _, files, _ = execute()
    matched = json.loads(files["B3.BITSTAMP.base.result.json"])["matched_exposure"]
    assert (matched["target"], matched["cap_applied"]) == ("1", True)
    monkeypatch.setattr(tm, "mean_exposure", lambda run, first, last: tm._undefined(tm.UNDEFINED_EXPOSURE, 3) if run.strategy.kind == tc.CORE else real(run, first, last))
    _, files, completed = execute()
    b3 = next(entry for entry in completed["entries"] if entry["entry_id"] == "B3.BITSTAMP.base")
    assert b3 == {"entry_id": "B3.BITSTAMP.base", "status": tr.NOT_RUN_UNDEFINED_MEAN_EXPOSURE, "result_sha256": None, "reason": tm.UNDEFINED_EXPOSURE}
    assert "B3.BITSTAMP.base.result.json" not in files


def test_a_refused_run_is_recorded_failed_and_never_reads_a_2026_bar():
    data = frozen(extra=[hourly_bar(utc(2026, 1, 1), D(100), D(100))])
    _, files, completed = execute(tr.development_plan(("BITSTAMP", "COINBASE"), ("base",))[:1] + small_plan(("COINBASE",)), data)
    statuses = {entry["entry_id"]: (entry["status"], entry["reason"]) for entry in completed["entries"]}
    assert statuses["CORE.BITSTAMP.base"] == (tr.FAILED, "WINDOW_REFUSED") and "CORE.BITSTAMP.base.result.json" not in files
    assert statuses["CORE.COINBASE.base"] == (tr.COMPLETED, None)


def test_a_refused_core_leaves_its_b3_not_run_and_the_plan_continues():
    """Review F2: one venue's refused core, in the whole ordered plan, is not a misordered plan."""

    data = frozen(extra=[hourly_bar(utc(2026, 1, 1), D(100), D(100))])  # Bitstamp's runs refuse; Coinbase's do not
    plan = small_plan(("BITSTAMP", "COINBASE"))
    _, files, completed = execute(plan, data)
    statuses = {entry["entry_id"]: (entry["status"], entry["reason"]) for entry in completed["entries"]}
    assert list(statuses) == [run.entry_id for run in plan]
    assert statuses["CORE.BITSTAMP.base"] == statuses["B1.BITSTAMP.base"] == statuses["B2.BITSTAMP.base"] == (tr.FAILED, "WINDOW_REFUSED")
    assert statuses["B3.BITSTAMP.base"] == (tr.NOT_RUN_UNDEFINED_MEAN_EXPOSURE, tr.CORE_RUN_FAILED)
    assert statuses["SENS_SIGMA_0.40.BITSTAMP.base"] == (tr.FAILED, "WINDOW_REFUSED")
    assert all(statuses[run.entry_id] == (tr.COMPLETED, None) for run in plan if run.venue == "COINBASE")
    assert not any(name.startswith(("CORE.BITSTAMP", "B3.BITSTAMP")) for name in files)


def test_a_benchmark_must_follow_the_run_it_is_compared_with():
    with pytest.raises(tr.TrendRunnerRefused, match="comes after the run it is compared with"):
        execute(small_plan()[3:4])
    with pytest.raises(tr.TrendRunnerRefused, match="distinct entries"):
        execute(small_plan()[:1] * 2)


def test_the_development_plan_runs_end_to_end_on_a_long_synthetic_series():
    data = tr.FrozenVenueBars({"BITSTAMP": tuple(hourly_series(closes(400)))}, {"BITSTAMP": "a" * 64}, "p" * 40, "i" * 64)
    plan = tr.development_plan(("BITSTAMP",), ("base",))
    _, files, completed = tr.execute_plan(plan, data, plan_id="full_v1", ticket="RBT-102", code_commit=CODE)
    assert [entry["status"] for entry in completed["entries"]] == [tr.COMPLETED] * 10
    starts = {name: json.loads(data_)["run"]["trading_start"] for name, data_ in files.items() if name.endswith(".result.json")}
    assert starts["CORE.BITSTAMP.base.result.json"] == "2020-06-10T00:00:00+00:00"  # the decision after the 161st bar
    assert starts["SENS_LADDER_X2.BITSTAMP.base.result.json"] == "2020-11-17T00:00:00+00:00"  # its own, later start
    assert starts["SENS_LADDER_X0.5.BITSTAMP.base.result.json"] == "2020-03-22T00:00:00+00:00"  # the decision after the 81st bar
    assert {starts[f"{name}.BITSTAMP.base.result.json"] for name in ("B1", "B2", "B3")} == {starts["CORE.BITSTAMP.base.result.json"]}


# --- the value-free public index ---------------------------------------------------------------------------------


INDEX_KEYS = {
    "index_version", "ticket", "plan_id", "evidence_class", "canonical_reference", "policy", "strategy_version", "evidence_status",
    "prohibited_uses", "holdout", "identity", "entries", "counts", "files", "private_repository_commit",
}
IDENTITY_KEYS = {
    "runner_version", "engine_version", "decision_owner_version", "metrics_version", "code_commit", "strategy_version", "rulebook",
    "policy", "ticket", "plan_id", "private_dataset_commit", "dataset_index_sha256", "venue_manifest_sha256",
}


def without_digests(node):
    """The index with its SHA-256 digests blanked: a digest is value-free, but its hex may hold any short number."""

    if isinstance(node, dict):
        return {key: without_digests(value) for key, value in node.items()}
    if isinstance(node, list):
        return [without_digests(value) for value in node]
    return "" if isinstance(node, str) and re.fullmatch(r"[0-9a-f]{64}", node) else node


def test_the_public_index_is_value_free():
    planned_bytes, files, completed = execute()
    index = json.loads(tr.public_index("test_plan_v1", "RBT-102", planned_bytes, files, completed, json.loads(files[tr.MANIFEST_FILE])))
    assert set(index) == INDEX_KEYS and set(index["identity"]) == IDENTITY_KEYS
    assert index["holdout"] == "NOT COLLECTED" and index["evidence_class"] == "RESEARCH_BACKTEST_NON_CERTIFYING"
    assert all(set(entry) == {"entry_id", "purpose", "label", "spec_sha256", "status", "result_sha256"} for entry in index["entries"])
    assert all(set(entry) == {"sha256", "size"} for entry in index["files"].values())
    assert set(index["files"]) == {tr.PLANNED_FILE, *files}
    assert index["counts"] == {"entries": 5, tr.COMPLETED: 5}
    text = json.dumps(without_digests(index))
    core = json.loads(files["CORE.BITSTAMP.base.result.json"])
    for entry in core["metrics"]["metrics"].values():
        if entry["value"] not in (None, "0", "1") and len(entry["value"]) > 3:
            assert entry["value"] not in text
    assert core["metrics"]["end_nav"] not in text and "trading_start" not in text


# --- the ledger ---------------------------------------------------------------------------------------------------


def write_plan(store, plan_id, plan, *, complete=True, data=None, code=CODE):
    planned_bytes, files, completed = tr.execute_plan(plan, data or frozen(), plan_id=plan_id, ticket="RBT-102", code_commit=code)
    directory = tr.plan_directory(store, plan_id)
    directory.mkdir(parents=True)
    (directory / tr.PLANNED_FILE).write_bytes(planned_bytes)
    if complete:
        for name, data_ in files.items():
            (directory / name).write_bytes(data_)
    return directory


def test_the_ledger_reads_every_plans_entries_with_their_statuses(tmp_path):
    write_plan(tmp_path, "plan_a", small_plan(("BITSTAMP", "COINBASE")))
    write_plan(tmp_path, "plan_b", small_plan()[:1], complete=False)
    entries = tr.read_ledger(tmp_path)
    assert [entry["ledger_id"] for entry in entries][:2] == ["plan_a/CORE.BITSTAMP.base", "plan_a/B1.BITSTAMP.base"]
    assert {entry["status"] for entry in entries if entry["plan_id"] == "plan_a"} == {tr.COMPLETED}
    assert [entry["status"] for entry in entries if entry["plan_id"] == "plan_b"] == [tr.INCOMPLETE]
    # N: the core and the sensitivity variant, once each across venues; benchmarks are not trials
    assert tr.trial_count(entries) == 2
    assert tr.trial_count([entry for entry in entries if entry["purpose"] == tr.BENCHMARK_PURPOSE]) == 0
    assert tr.read_ledger(tmp_path / "nowhere") == []


def test_a_completion_must_bind_its_plans_planned_file(tmp_path):
    directory = write_plan(tmp_path, "plan_a", small_plan())
    planned = json.loads((directory / tr.PLANNED_FILE).read_bytes())
    planned["entries"] = planned["entries"][:1]
    (directory / tr.PLANNED_FILE).write_bytes(tr.canonical_json_bytes(planned))
    with pytest.raises(tr.TrendRunnerRefused, match="does not bind its planned file"):
        tr.read_ledger(tmp_path)


def test_a_plan_interrupted_between_runs_keeps_its_finished_runs_in_the_ledger(command_world, monkeypatch):
    """Review F1: the first run's completion is durable before the second starts; an interruption leaves the rest
    INCOMPLETE, and the finished run counts as a trial."""

    real, calls = te.run_trend_backtest, []

    def interrupted(*args, **kwargs):
        calls.append(kwargs["strategy"].kind)
        if len(calls) == 2:
            raise RuntimeError("interrupted between runs")
        return real(*args, **kwargs)

    monkeypatch.setattr(te, "run_trend_backtest", interrupted)
    with pytest.raises(RuntimeError, match="interrupted between runs"):
        command(command_world, "run")
    directory = tr.plan_directory(command_world.store, "plan_v1")
    first = small_plan()[0]
    assert {path.name for path in directory.iterdir()} == {tr.PLANNED_FILE, first.digest_file, first.result_file, first.completion_file}
    entries = tr.read_ledger(command_world.store)
    assert [entry["status"] for entry in entries] == [tr.COMPLETED] + [tr.INCOMPLETE] * 4
    assert entries[0]["result_sha256"] == hashlib.sha256((directory / first.result_file).read_bytes()).hexdigest()
    assert tr.trial_count(entries) == 1
    assert not any((command_world.public / tp.PUBLIC_DIRECTORY).glob("*_index.json"))


# A subprocess running the plan through the real publisher, ended abruptly (no rollback, no cleanup) right after one
# named file is linked: what a killed process or a power cut leaves behind (review N1).
ABRUPT_RUN = """
import os, sys
from pathlib import Path
from btc_predictor.research_backtest import dataset_build as build, preregistration as prereg, trend_runner as tr
from btc_predictor.tests import test_research_backtest_trend_runner as t
public, store, target = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
build.PUBLIC_REPOSITORY = public
build.code_commit = lambda repository: t.CODE
tr.load_frozen_venue_bars = lambda store_: t.frozen()
tr.development_plan = lambda: t.small_plan()
link = prereg._link
def linked_then_killed(where, descriptor, name):
    link(where, descriptor, name)
    if name == target:
        os._exit(9)
prereg._link = linked_then_killed
sys.exit(tr.main(["run", "--store", str(store), "--plan-id", "plan_v1", "--ticket", "RBT-102"], out=lambda line: None))
"""


def run_killed_after(world, target):
    finished = subprocess.run(
        [sys.executable, "-c", ABRUPT_RUN, str(world.public), str(world.store), target],
        cwd=REPOSITORY, capture_output=True, text=True, timeout=600, check=False,
    )
    assert finished.returncode == 9, finished.stderr
    directory = tr.plan_directory(world.store, "plan_v1")
    return directory, {path.name for path in directory.iterdir()}, tr.read_ledger(world.store)


def test_a_result_published_without_its_completion_is_counted_from_the_result(command_world):
    """Review N1: a process ended abruptly between a run's result link and its completion link leaves the result
    alone; the run ended and produced it, so its entry is COMPLETED from the result, marked recovered, and counted."""

    plan = small_plan()
    core_run, sensitivity = plan[0], plan[-1]
    directory, names, entries = run_killed_after(command_world, core_run.digest_file)  # review V1: before the result
    assert names == {tr.PLANNED_FILE, core_run.digest_file}
    assert [(entry["status"], entry["recovered"]) for entry in entries] == [(tr.INCOMPLETE, False)] * 5
    assert tr.trial_count(entries) == 0
    shutil.rmtree(directory)
    directory, names, entries = run_killed_after(command_world, core_run.result_file)
    assert names == {tr.PLANNED_FILE, core_run.digest_file, core_run.result_file}
    assert [(entry["status"], entry["recovered"]) for entry in entries] == [(tr.COMPLETED, True)] + [(tr.INCOMPLETE, False)] * 4
    assert entries[0]["result_sha256"] == hashlib.sha256((directory / core_run.result_file).read_bytes()).hexdigest()
    assert tr.trial_count(entries) == 1
    shutil.rmtree(directory)
    directory, names, entries = run_killed_after(command_world, core_run.completion_file)  # after both links
    assert names == {tr.PLANNED_FILE, core_run.digest_file, core_run.result_file, core_run.completion_file}
    assert [(entry["status"], entry["recovered"]) for entry in entries] == [(tr.COMPLETED, False)] + [(tr.INCOMPLETE, False)] * 4
    assert tr.trial_count(entries) == 1
    shutil.rmtree(directory)
    directory, names, entries = run_killed_after(command_world, sensitivity.result_file)  # a second trial, the last run
    assert tr.COMPLETED_FILE not in names and sensitivity.completion_file not in names
    assert [entry["recovered"] for entry in entries] == [False] * 4 + [True]
    assert {entry["status"] for entry in entries} == {tr.COMPLETED} and tr.trial_count(entries) == 2
    assert not any((command_world.public / tp.PUBLIC_DIRECTORY).glob("*_index.json"))


def test_a_leftover_result_must_be_its_entrys_result(tmp_path):
    """Review N1: an emptied, partial or foreign result left without its completion refuses the ledger, as does a
    result of no planned entry, and a summary never agrees with a recovered entry."""

    directory = write_plan(tmp_path, "plan_a", small_plan())
    (directory / tr.COMPLETED_FILE).unlink()
    core_run, first_benchmark = small_plan()[0], small_plan()[1]
    (directory / core_run.completion_file).unlink()
    result = directory / core_run.result_file
    saved = result.read_bytes()
    entries = tr.read_ledger(tmp_path)
    assert entries[0]["status"] == tr.COMPLETED and entries[0]["recovered"] and tr.trial_count(entries) == 2
    for leftover in (b"", saved[: len(saved) // 2], b"\xff", b"[]", (directory / first_benchmark.result_file).read_bytes(),
                     saved.replace(b'"plan_a"', b'"plan_b"', 1), saved.replace(b"SWING_V2_0_RUN_RESULT_V1", b"SWING_V2_0_RUN_RESULT_V0", 1)):
        put_result(result, leftover)
        with pytest.raises(tr.TrendRunnerRefused, match="result of CORE.BITSTAMP.base, left without its completion, is not that entry's result"):
            tr.read_ledger(tmp_path)
    put_result(result, saved)
    (directory / "B4.BITSTAMP.base.result.json").write_bytes(saved)
    with pytest.raises(tr.TrendRunnerRefused, match="holds a result of no planned entry, B4.BITSTAMP.base.result.json"):
        tr.read_ledger(tmp_path)
    (directory / "B4.BITSTAMP.base.result.json").unlink()
    summarized = write_plan(tmp_path / "summarized", "plan_a", small_plan())
    (summarized / core_run.completion_file).unlink()  # a summary is written only after every completion
    with pytest.raises(tr.TrendRunnerRefused, match="summary does not agree with its per-run completions"):
        tr.read_ledger(tmp_path / "summarized")


DROPPED = object()


def put_result(path, data):
    """Leave ``data`` as a result without its completion, with a digest record naming it, as if the run had published
    exactly those bytes: the field checks, kept as a sanity layer since review V1, must then refuse it themselves."""

    record = path.parent / tr.digest_file(path.name.removesuffix(".result.json"))
    path.write_bytes(data)
    record.write_bytes(tr.canonical_json_bytes({**json.loads(record.read_bytes()), "result_sha256": hashlib.sha256(data).hexdigest()}))


def test_a_recovered_result_must_be_its_entrys_planned_result(tmp_path):
    """Review R1: a recovered result has exactly a result's fields, and its manifests and engine record are the
    planned ones; a header-only result, or another plan's, code commit's or dataset's, refuses the ledger."""

    plan = small_plan()
    directory = write_plan(tmp_path, "plan_a", plan)
    (directory / tr.COMPLETED_FILE).unlink()
    for planned in plan:  # every kind recovers from its own result, B3 with its matched exposure included
        (directory / planned.completion_file).unlink()
    entries = tr.read_ledger(tmp_path)
    assert all(entry["recovered"] and entry["status"] == tr.COMPLETED for entry in entries) and tr.trial_count(entries) == 2
    core_run = plan[0]
    path = directory / core_run.result_file
    saved = path.read_bytes()
    result = json.loads(saved)
    assert set(result) == tr.RESULT_FIELDS and set(result["run"]) == tr.RUN_RECORD_FIELDS

    def refused(leftover):
        put_result(path, tr.canonical_json_bytes(leftover))
        with pytest.raises(tr.TrendRunnerRefused, match="result of CORE.BITSTAMP.base, left without its completion, is not that entry's result"):
            tr.read_ledger(tmp_path)

    refused({key: result[key] for key in ("result_version", "plan_id", "entry")})  # the review's header-only file
    other = write_plan(tmp_path / "foreign", "plan_b", plan)
    refused({**json.loads((other / core_run.result_file).read_bytes()), "plan_id": "plan_a"})  # another plan's
    other = write_plan(tmp_path / "other_code", "plan_a", plan, code="d" * 40)
    refused(json.loads((other / core_run.result_file).read_bytes()))
    data = frozen()
    other_data = tr.FrozenVenueBars(data.bars, {"BITSTAMP": "c" * 64, "COINBASE": "b" * 64}, "p" * 40, "i" * 64)
    other = write_plan(tmp_path / "other_dataset", "plan_a", plan, data=other_data)
    refused(json.loads((other / core_run.result_file).read_bytes()))

    def changed(keys, value):
        copy = json.loads(saved)
        node = copy
        for key in keys[:-1]:
            node = node[key]
        if value is DROPPED:
            del node[keys[-1]]
        else:
            node[keys[-1]] = value
        return copy

    for keys, value in (
        (("extra",), 1),
        (("metrics",), DROPPED),
        (("label",), "another"),
        (("matched_exposure",), {}),
        (("decision_counts",), []),
        (("fill_counts",), None),
        (("metrics",), None),
        (("metrics_reason",), tr.NO_TRADING_START),
        (("run_manifest", "extra"), 1),
        (("run_manifest", "code_commit"), "d" * 40),
        (("run_manifest", "plan_id"), "plan_b"),
        (("run_manifest", "ticket"), "RBT-103"),
        (("run_manifest", "entry_id"), "B1.BITSTAMP.base"),
        (("run_manifest", "venue"), "COINBASE"),
        (("run_manifest", "cost_rung"), "another"),
        (("run_manifest", "window"), {}),
        (("run_manifest", "strategy"), {"kind": tc.B1, "constant_target": None}),
        (("dataset_manifest", "venue_manifest_sha256"), "b" * 64),
        (("dataset_manifest", "private_dataset_commit"), "q" * 40),
        (("dataset_manifest", "venue"), "COINBASE"),
        (("run",), []),
        (("run", "extra"), 1),
        (("run", "venue"), "COINBASE"),
        (("run", "strategy"), {"kind": tc.B1, "constant_target": None}),
        (("run", "parameters"), {}),
        (("run", "cost_profile"), {}),
        (("run", "window"), {}),
        (("run", "records"), {}),
        (("run", "fills"), DROPPED),
        (("run", "final"), []),
    ):
        refused(changed(keys, value))
    put_result(path, saved)
    assert tr.read_ledger(tmp_path)[0]["recovered"]


def test_a_recovered_result_names_everything_its_plan_fixed_before_the_run(tmp_path):
    """Review T1: a recovered result's engine record names the planned engine and decision-owner versions and the
    starting NAV, and its strategy record is one the decision owner writes: exactly a kind and a target, a target only
    for B3, B3's a canonical decimal in [0, 1]. B3's target value comes from its core's run, so it is not checked."""

    plan = small_plan()
    directory = write_plan(tmp_path, "plan_a", plan)
    (directory / tr.COMPLETED_FILE).unlink()
    for planned in plan:
        (directory / planned.completion_file).unlink()
    assert all(entry["recovered"] for entry in tr.read_ledger(tmp_path))
    b3_runs = [planned for planned in plan if planned.configuration.kind == tc.B3]
    assert len(b3_runs) == 1
    for planned, message in ((plan[0], "CORE.BITSTAMP.base"), (b3_runs[0], b3_runs[0].entry_id)):
        path = directory / planned.result_file
        saved = path.read_bytes()
        result = json.loads(saved)
        strategy = result["run"]["strategy"]
        assert result["run_manifest"]["strategy"] == strategy
        changes = [
            (("engine_version",), "FOREIGN_VERSION"),
            (("decision_owner_version",), "FOREIGN_VERSION"),
            (("starting_nav",), "100001"),
            (("starting_nav",), 100000),
        ]
        if planned.configuration.kind == tc.B3:
            assert isinstance(strategy["constant_target"], str)
            changes += [(("strategy", "constant_target"), target) for target in
                        (None, 0.5, "-0.1", "1.5", "NaN", "Infinity", "", "abc", ["0.5"])]
            changes += [(("strategy", "extra"), 1), (("strategy",), {"kind": tc.B3})]
        else:
            changes += [(("strategy", "constant_target"), target) for target in ("0.5", "0", 0)]
            changes += [(("strategy", "extra"), 1), (("strategy",), {"kind": tc.CORE})]
        for keys, value in changes:
            copy = json.loads(saved)
            node = copy["run"]
            for key in keys[:-1]:
                node = node[key]
            node[keys[-1]] = value
            if keys[0] == "strategy":  # the run manifest names the same strategy, as a genuine result's does
                copy["run_manifest"]["strategy"] = copy["run"]["strategy"]
            put_result(path, tr.canonical_json_bytes(copy))
            with pytest.raises(tr.TrendRunnerRefused, match=f"result of {re.escape(message)}, left without its completion, is not that entry's result"):
                tr.read_ledger(tmp_path)
        if planned.configuration.kind == tc.B3:  # another target in [0, 1] is a value, not provenance: it recovers
            copy = json.loads(saved)
            other = "0.25" if strategy["constant_target"] != "0.25" else "0.75"
            copy["run"]["strategy"] = copy["run_manifest"]["strategy"] = {**strategy, "constant_target": other}
            put_result(path, tr.canonical_json_bytes(copy))
            assert tr.read_ledger(tmp_path)[plan.index(planned)]["recovered"]
        put_result(path, saved)
    assert all(entry["recovered"] for entry in tr.read_ledger(tmp_path))


def orphaned_results(tmp_path, data=None):
    """A plan whose every result is left without its completion and its summary, as an abrupt exit would leave it."""

    plan = small_plan()
    directory = write_plan(tmp_path, "plan_a", plan, **({} if data is None else {"data": data}))
    (directory / tr.COMPLETED_FILE).unlink()
    for planned in plan:
        if (directory / planned.result_file).exists():  # an entry not run has its completion only
            (directory / planned.completion_file).unlink()
    return plan, directory


def wave(days, shape, start=date(2020, 1, 1), missing=()):
    closes_ = [D(str(round(shape(index), 2))) for index in range(days)]
    return tr.FrozenVenueBars(
        {"BITSTAMP": tuple(hourly_series(closes_, start=start, missing_hours=missing)), "COINBASE": tuple(hourly_series(closes_, start=start, venue=COINBASE))},
        {"BITSTAMP": "a" * 64, "COINBASE": "b" * 64},
        "p" * 40,
        "i" * 64,
    )


AUDIT_DATA = {  # review U1: differently priced data, with gaps, a late start, a year's turn, the window's end, no start
    "default": None,
    "rising": wave(120, lambda index: 100 + index * 1.5 + 5 * math.sin(index / 3)),
    "falling": wave(90, lambda index: 300 - index * 3 + 10 * math.cos(index / 4)),
    "late": wave(70, lambda index: 50 + 20 * math.sin(index / 6) + index, start=date(2021, 6, 1)),
    "gaps": wave(80, lambda index: 100 + 30 * math.sin(index / 5), missing=[utc(2020, 1, 10, 5), utc(2020, 1, 11, 0), utc(2020, 2, 1, 23)]),
    "year_turn": wave(200, lambda index: 100 * (1 + 0.5 * math.sin(index / 20)), start=date(2020, 11, 1)),
    "window_end": wave(5, lambda index: 100, start=date(2025, 12, 27)),
    "too_short": wave(3, lambda index: 100 + index),
}


def test_every_genuine_result_recovers_with_the_field_names_its_owners_write(tmp_path):
    """Review U1: over differently priced data, every genuine result left without its completion recovers, and the
    runner's field names for each fixed-shape record are exactly those the owners write."""

    seen = defaultdict(set)
    for name, data in AUDIT_DATA.items():
        plan, directory = orphaned_results(tmp_path / name, data)
        entries = tr.read_ledger(tmp_path / name)
        assert all(entry["recovered"] for entry in entries if entry["status"] == tr.COMPLETED)
        for planned in plan:
            path = directory / planned.result_file
            if not path.exists():  # B3 is not run when its core's mean exposure is undefined
                status = next(entry["status"] for entry in entries if entry["entry_id"] == planned.entry_id)
                assert planned.configuration.kind == tc.B3 and status == tr.NOT_RUN_UNDEFINED_MEAN_EXPOSURE
                continue
            result = json.loads(path.read_bytes())
            run = result["run"]
            assert [(record["instant"], record["day"]) for record in run["records"]] == list(tr.DECISION_DAYS)
            assert (run["first_instant"], run["last_instant"]) == ("2020-01-02T00:00:00+00:00", "2026-01-01T00:00:00+00:00")
            seen["records"].update(frozenset(record) for record in run["records"])
            seen["sub_rules"].update(frozenset(rule) for record in run["records"] for rule in record["sub_rules"] or ())
            seen["record_fills"].update(frozenset(record["fill"]) for record in run["records"] if record["fill"])
            seen["fills"].update(frozenset(fill) for fill in run["fills"])
            seen["day_ends"].update(frozenset(point) for point in run["day_ends"])
            seen["final"].add(frozenset(run["final"]))
            if result["metrics"] is not None:
                found = result["metrics"]
                assert (found["metrics_version"], found["last_instant"]) == (tm.METRICS_VERSION, "2026-01-01T00:00:00+00:00")
                seen["metrics"].add(frozenset(found))
                seen["names"].add(frozenset(found["metrics"]))
                seen["metric"].update(frozenset(metric) for metric in found["metrics"].values())
                seen["trades"].add(frozenset(found["trades"]))
                seen["episodes"].update(frozenset(episode) for episode in found["episodes"])
                seen["years"].update(frozenset(year) for year in found["per_year"])
                seen["metric"].update(frozenset(year[key]) for year in found["per_year"] for key in tr.YEAR_METRICS)
            if result["matched_exposure"] is not None:
                assert result["matched_exposure"]["compared_to"] == "CORE"
                seen["matched"].add(frozenset(result["matched_exposure"]))
                seen["metric"].add(frozenset(result["matched_exposure"]["mean_exposure"]))
    assert seen == {
        "records": {tr.DECISION_RECORD_FIELDS},
        "sub_rules": {tr.SUB_RULE_FIELDS},
        "record_fills": {tr.FILL_FIELDS, tr.WINDOW_END_FILL_FIELDS},  # the window's end leaves an order unfilled
        "fills": {tr.FILL_FIELDS},
        "day_ends": {tr.DAY_END_FIELDS},
        "final": {tr.FINAL_FIELDS},
        "metrics": {tr.METRICS_FIELDS},
        "names": {tr.METRIC_NAMES},
        "metric": {tr.METRIC_FIELDS},
        "trades": {tr.TRADES_FIELDS},
        "episodes": {tr.EPISODE_FIELDS},
        "years": {tr.YEAR_FIELDS},
        "matched": {tr.MATCHED_FIELDS},
    }


def test_a_recovered_result_binds_every_field_its_plan_or_window_fixes(tmp_path):
    """Review U1: a recovered result's engine record has its first and last instants, and one record and one day end
    at each decision instant with the day it closes; its metrics record names the planned metrics version and the
    window's end; B3's match names the core its entry is compared with; and every fixed-shape record inside has
    exactly its field names. Its outputs are not checked: changing one still recovers."""

    plan, directory = orphaned_results(tmp_path)
    b3 = next(planned for planned in plan if planned.configuration.kind == tc.B3)
    core_result = json.loads((directory / plan[0].result_file).read_bytes())
    assert core_result["run"]["fills"] and core_result["metrics"]["episodes"] and core_result["metrics"]["per_year"]
    ordered = next(index for index, record in enumerate(core_result["run"]["records"]) if record["fill"])
    ruled = next(index for index, record in enumerate(core_result["run"]["records"]) if record["sub_rules"])

    def put(*keys, value=DROPPED):
        def change(result):
            node = result
            for key in keys[:-1]:
                node = node[key]
            if value is DROPPED:
                del node[keys[-1]]
            else:
                node[keys[-1]] = value
        return change

    def append(*keys, value):
        return lambda result: functools.reduce(lambda node, key: node[key], keys, result).append(value)

    core_changes = [
        put("run", "first_instant", value="2020-01-03T00:00:00+00:00"),
        put("run", "last_instant", value="2027-01-01T00:00:00+00:00"),
        lambda result: result["run"]["records"].pop(),
        append("run", "records", value=dict(core_result["run"]["records"][-1])),
        lambda result: result["run"]["records"].reverse(),
        put("run", "records", 0, "instant", value="2021-01-02T00:00:00+00:00"),
        put("run", "records", 0, "day", value="2021-01-01"),
        put("run", "records", 5, "extra", value=1),
        put("run", "records", 5, "volatility"),
        put("run", "records", ruled, "sub_rules", 0, "extra", value=1),
        put("run", "records", ruled, "sub_rules", 0, "state"),
        put("run", "records", ordered, "fill", "extra", value=1),
        put("run", "records", ordered, "fill", "price"),
        put("run", "records", ordered, "fill", value={"outcome": te.NOT_FILLED_WINDOW_END}),
        lambda result: result["run"]["day_ends"].pop(0),
        put("run", "day_ends", 0, "instant", value="2021-01-02T00:00:00+00:00"),
        put("run", "day_ends", 0, "day", value="2021-01-01"),
        put("run", "day_ends", 0, "extra", value=1),
        put("run", "day_ends", 0, "carry"),
        put("run", "fills", 0, "extra", value=1),
        put("run", "fills", 0, "fee"),
        append("run", "fills", value={}),
        put("run", "final", "extra", value=1),
        put("run", "final", "nav_stop"),
        put("metrics", "metrics_version", value="FOREIGN_METRICS_VERSION"),
        put("metrics", "last_instant", value="2027-01-01T00:00:00+00:00"),
        put("metrics", "extra", value=1),
        put("metrics", "days"),
        put("metrics", "metrics", "calmar"),
        put("metrics", "metrics", "extra", value={"value": None, "reason": "X", "count": 0}),
        put("metrics", "metrics", "sharpe", "extra", value=1),
        put("metrics", "metrics", "sharpe", "count"),
        put("metrics", "trades", "extra", value=1),
        put("metrics", "trades", "closed"),
        put("metrics", "episodes", 0, "extra", value=1),
        put("metrics", "episodes", 0, "pnl"),
        append("metrics", "episodes", value={"kind": "CLOSED"}),
        put("metrics", "per_year", 0, "extra", value=1),
        put("metrics", "per_year", 0, "year"),
        put("metrics", "per_year", 0, "return", "extra", value=1),
        put("metrics", "per_year", 0, "mean_exposure", "value"),
        put("metrics", "holding_hours", value={}),
    ]
    b3_changes = [
        put("matched_exposure", "compared_to", value="FOREIGN_CORE"),
        put("matched_exposure", "compared_to", value=None),
        put("matched_exposure", "extra", value=1),
        put("matched_exposure", "cap_applied"),
        put("matched_exposure", "mean_exposure", "count"),
        put("matched_exposure", "realized_mean_exposure", "extra", value=1),
        put("run", "last_instant", value="2027-01-01T00:00:00+00:00"),
        put("metrics", "metrics_version", value="FOREIGN_METRICS_VERSION"),
    ]
    outputs = [  # the run's outputs, and whether they agree with each other, are not checked: these still recover
        put("run", "records", ordered, "nav", value="1"),
        put("run", "day_ends", 0, "nav", value="1"),
        put("run", "trading_start", value=None),
        put("metrics", "first_instant", value="2020-01-05T00:00:00+00:00"),
        put("metrics", "metrics", "calmar", "value", value="9"),
        put("decision_counts", "ORDER", value=10**6),
    ]
    for planned, changes in ((plan[0], core_changes), (b3, b3_changes)):
        path = directory / planned.result_file
        saved = path.read_bytes()
        for change in changes:
            copy = json.loads(saved)
            change(copy)
            put_result(path, tr.canonical_json_bytes(copy))
            with pytest.raises(tr.TrendRunnerRefused, match=f"result of {re.escape(planned.entry_id)}, left without its completion, is not that entry's result"):
                tr.read_ledger(tmp_path)
        put_result(path, saved)
    path = directory / plan[0].result_file
    saved = path.read_bytes()
    for change in outputs:
        copy = json.loads(saved)
        change(copy)
        put_result(path, tr.canonical_json_bytes(copy))
        assert tr.read_ledger(tmp_path)[0]["recovered"]
    put_result(path, saved)
    assert all(entry["recovered"] for entry in tr.read_ledger(tmp_path))


def changed_copy(saved, change):
    copy = json.loads(saved)
    change(copy)
    return tr.canonical_json_bytes(copy)


def set_at(*keys, value):
    return lambda result: functools.reduce(lambda node, key: node[key], keys[:-1], result).__setitem__(keys[-1], value)


def at(*keys):
    return lambda result: functools.reduce(lambda node, key: node[key], keys, result)


def test_a_recovered_result_must_hold_exactly_the_bytes_its_digest_record_names(tmp_path):
    """Review V1 (owner ruling 2026-12-03): a run publishes its result's digest record before the result, so a result
    left without its completion recovers only if it holds exactly the bytes that record names, as a completion's
    result must. Any other bytes refuse, even those the field checks accept: an output, another B3 target, the same
    JSON written differently. A result without a digest record refuses."""

    plan, directory = orphaned_results(tmp_path)
    assert all(entry["recovered"] for entry in tr.read_ledger(tmp_path))
    b3 = next(planned for planned in plan if planned.configuration.kind == tc.B3)
    core_path, b3_path = directory / plan[0].result_file, directory / b3.result_file
    core_saved, b3_saved = core_path.read_bytes(), b3_path.read_bytes()
    records = json.loads(core_saved)["run"]["records"]
    ruled = next(index for index, record in enumerate(records) if record["sub_rules"])
    ordered = next(index for index, record in enumerate(records) if record["fill"])
    b3_target = json.loads(b3_saved)["run"]["strategy"]["constant_target"]
    other = "0.25" if b3_target != "0.25" else "0.75"
    accepted = [  # bytes the field checks accept: only the digest refuses them
        (core_path, changed_copy(core_saved, set_at("run", "records", ordered, "nav", value="1"))),
        (core_path, changed_copy(core_saved, set_at("metrics", "metrics", "calmar", "value", value="9"))),
        (core_path, changed_copy(core_saved, set_at("decision_counts", "ORDER", value=10**6))),
        (core_path, json.dumps(json.loads(core_saved), indent=1).encode()),
        (b3_path, changed_copy(b3_saved, lambda result: [result["run"].__setitem__("strategy", {"kind": tc.B3, "constant_target": other}),
                                                          result["run_manifest"].__setitem__("strategy", {"kind": tc.B3, "constant_target": other})])),
    ]
    refused_by_fields = [  # V1's cases, which the field checks refuse too
        (core_path, changed_copy(core_saved, set_at("run", "records", ruled, "sub_rules", 0, "lookback", value=999))),
        (core_path, changed_copy(core_saved, lambda result: at("run", "records", ruled, "sub_rules")(result).reverse())),
        (core_path, changed_copy(core_saved, set_at("run", "records", ordered, "fill", "decision_instant", value="2027-01-01T00:00:00+00:00"))),
        (core_path, core_saved + b" "),
    ]
    for path, data in accepted + refused_by_fields:
        saved = path.read_bytes()
        path.write_bytes(data)
        entry_id = path.name.removesuffix(".result.json")
        with pytest.raises(tr.TrendRunnerRefused, match=f"result of {re.escape(entry_id)}, left without its completion, is not the result its digest record names"):
            tr.read_ledger(tmp_path)
        path.write_bytes(saved)
    for path, data in accepted:  # with a digest record naming them, the field checks accept these bytes
        saved = path.read_bytes()
        put_result(path, data)
        entries = tr.read_ledger(tmp_path)
        assert next(entry for entry in entries if entry["entry_id"] == path.name.removesuffix(".result.json"))["recovered"]
        put_result(path, saved)
    record = directory / plan[0].digest_file
    saved_record = record.read_bytes()
    record.unlink()
    with pytest.raises(tr.TrendRunnerRefused, match="result of CORE.BITSTAMP.base, left without its completion, has no digest record published before it"):
        tr.read_ledger(tmp_path)
    record.write_bytes(saved_record)
    assert all(entry["recovered"] for entry in tr.read_ledger(tmp_path)) and tr.trial_count(tr.read_ledger(tmp_path)) == 2


def test_a_digest_record_binds_its_plan_its_entry_and_the_result_its_completion_names(tmp_path):
    """Review V1: a digest record is exactly the bytes the runner writes, binding its plan's planned file and its
    entry; a completed entry's names the digest its completion names; an entry without a result has none, and a
    record naming no planned entry refuses. A record whose run stopped before publishing its result leaves the entry
    INCOMPLETE."""

    plan = small_plan()
    directory = write_plan(tmp_path, "plan_a", plan)
    record = directory / plan[0].digest_file
    saved = record.read_bytes()
    fields = json.loads(saved)
    other = write_plan(tmp_path / "other", "plan_b", plan)

    def refused(data, match="digest record of CORE.BITSTAMP.base does not bind its planned file and entry"):
        record.write_bytes(data)
        with pytest.raises(tr.TrendRunnerRefused, match=match):
            tr.read_ledger(tmp_path)

    for data in (
        b"", saved[: len(saved) // 2], b"\xff", b"[]", b"{}", json.dumps(fields, indent=1).encode(), saved + b" ",
        (other / plan[0].digest_file).read_bytes(),  # another plan's
        (directory / plan[1].digest_file).read_bytes(),  # another entry's
        tr.canonical_json_bytes({**fields, "plan_id": "plan_b"}),
        tr.canonical_json_bytes({**fields, "planned_sha256": "0" * 64}),
        tr.canonical_json_bytes({**fields, "entry_id": plan[1].entry_id}),
        tr.canonical_json_bytes({**fields, "ledger_version": "ANOTHER_LEDGER"}),
        tr.canonical_json_bytes({**fields, "extra": 1}),
        tr.canonical_json_bytes({key: value for key, value in fields.items() if key != "planned_sha256"}),
        tr.canonical_json_bytes({**fields, "result_sha256": fields["result_sha256"].upper()}),
        tr.canonical_json_bytes({**fields, "result_sha256": fields["result_sha256"][:63]}),
        tr.canonical_json_bytes({**fields, "result_sha256": None}),
    ):
        refused(data)
    record.unlink()
    record.symlink_to(directory / plan[1].digest_file)
    with pytest.raises(tr.TrendRunnerRefused, match="digest record of CORE.BITSTAMP.base is not a real file"):
        tr.read_ledger(tmp_path)
    record.unlink()
    with pytest.raises(tr.TrendRunnerRefused, match="completion of CORE.BITSTAMP.base does not name the digest its digest record names"):
        tr.read_ledger(tmp_path)  # a completed entry without its digest record
    refused(tr.canonical_json_bytes({**fields, "result_sha256": "0" * 64}), "completion of CORE.BITSTAMP.base does not name the digest its digest record names")
    record.write_bytes(saved)
    stray = directory / "digest_B4.BITSTAMP.base.json"
    stray.write_bytes(saved)
    with pytest.raises(tr.TrendRunnerRefused, match="holds a digest record of no planned entry, digest_B4.BITSTAMP.base.json"):
        tr.read_ledger(tmp_path)
    stray.unlink()
    assert [entry["status"] for entry in tr.read_ledger(tmp_path)] == [tr.COMPLETED] * 5
    (directory / tr.COMPLETED_FILE).unlink()  # the run stopped after its digest record, before its result
    (directory / plan[0].completion_file).unlink()
    (directory / plan[0].result_file).unlink()
    entries = tr.read_ledger(tmp_path)
    assert [entry["status"] for entry in entries] == [tr.INCOMPLETE] + [tr.COMPLETED] * 4
    assert not any(entry["recovered"] for entry in entries) and tr.trial_count(entries) == 1


def test_a_recovered_results_sub_rules_are_its_ladders_and_its_fills_name_their_records_instants(tmp_path):
    """Review V1: in the field checks, a record's sub-rules are one per planned ladder rung, in ladder order, each
    naming that rung's lookback, and its fill, filled, lapsed or left at the window's end, names that record's
    decision instant. Each case is left with a digest record naming it, so the field checks refuse it themselves."""

    plan, directory = orphaned_results(tmp_path / "filled")
    first = next(record for record in json.loads((directory / plan[0].result_file).read_bytes())["run"]["records"]
                 if record["fill"] and record["fill"]["outcome"] == te.FILLED)
    gone = [datetime.fromisoformat(first["instant"]) + timedelta(hours=hour) for hour in range(24)]
    lapsing = tr.FrozenVenueBars(
        {"BITSTAMP": tuple(hourly_series(closes(40), missing_hours=gone)), "COINBASE": tuple(hourly_series(closes(40), venue=COINBASE))},
        {"BITSTAMP": "a" * 64, "COINBASE": "b" * 64},
        "p" * 40,
        "i" * 64,
    )
    cases = 0
    for name, data, outcome in (("filled", None, te.FILLED), ("lapsed", lapsing, te.LAPSED_NO_BAR),
                                ("window_end", AUDIT_DATA["window_end"], te.NOT_FILLED_WINDOW_END)):
        plan, directory = orphaned_results(tmp_path / name, data) if name != "filled" else (plan, directory)
        results = {planned.entry_id: (directory / planned.result_file).read_bytes() for planned in plan if (directory / planned.result_file).exists()}
        for found in results.values():  # every genuine result's sub-rules are its ladder's, and its fills name their records
            assert all([rule["lookback"] for rule in record["sub_rules"]] == list(SMALL.ladder)
                       for record in json.loads(found)["run"]["records"] if record["sub_rules"])
            assert all(record["fill"]["decision_instant"] == record["instant"] for record in json.loads(found)["run"]["records"] if record["fill"])
        entry_id, ordered = next((entry_id, index) for entry_id, found in results.items()
                                 for index, record in enumerate(json.loads(found)["run"]["records"]) if record["fill"] and record["fill"]["outcome"] == outcome)
        path, saved = directory / tr.result_file(entry_id), results[entry_id]
        records = json.loads(saved)["run"]["records"]
        changes = [
            set_at("run", "records", ordered, "fill", "decision_instant", value="2027-01-01T00:00:00+00:00"),
            set_at("run", "records", ordered, "fill", "decision_instant", value=records[ordered - 1]["instant"]),
        ]
        ruled = next((index for index, record in enumerate(records) if record["sub_rules"]), None)
        if ruled is not None:
            changes += [
                set_at("run", "records", ruled, "sub_rules", 0, "lookback", value=999),
                set_at("run", "records", ruled, "sub_rules", 0, "lookback", value=str(SMALL.ladder[0])),
                set_at("run", "records", ruled, "sub_rules", value=[]),
                lambda result: at("run", "records", ruled, "sub_rules")(result).pop(),
                lambda result: at("run", "records", ruled, "sub_rules")(result).append(dict(at("run", "records", ruled, "sub_rules", 0)(result))),
                lambda result: at("run", "records", ruled, "sub_rules")(result).reverse(),
            ]
        for change in changes:
            put_result(path, changed_copy(saved, change))
            with pytest.raises(tr.TrendRunnerRefused, match=f"result of {re.escape(entry_id)}, left without its completion, is not that entry's result"):
                tr.read_ledger(tmp_path / name)
            cases += 1
        put_result(path, saved)
        assert all(entry["recovered"] for entry in tr.read_ledger(tmp_path / name) if entry["status"] == tr.COMPLETED)
    assert cases == 24  # three datasets, eight changes each


def test_every_runs_result_is_linked_before_its_completion():
    """Review N1: the publisher links names in sorted order, so a plan whose result file would sort after its
    completion file refuses before anything is written."""

    late = tr.Configuration("zeta", tr.CORE_PURPOSE, tc.CORE, SMALL)
    assert tr.PlannedRun(late, "BITSTAMP", "base").result_file > tr.PlannedRun(late, "BITSTAMP", "base").completion_file
    with pytest.raises(tr.TrendRunnerRefused, match="every run's result file is linked before its completion"):
        execute(plan=(tr.PlannedRun(late, "BITSTAMP", "base"),))
    assert all(planned.result_file < planned.completion_file for planned in tr.development_plan())


def test_the_closing_summary_must_agree_with_every_per_run_completion(tmp_path):
    directory = write_plan(tmp_path, "plan_a", small_plan())
    last = directory / small_plan()[-1].completion_file
    saved = last.read_bytes()
    last.unlink()
    with pytest.raises(tr.TrendRunnerRefused, match="summary does not agree with its per-run completions"):
        tr.read_ledger(tmp_path)
    result, digest = directory / small_plan()[-1].result_file, directory / small_plan()[-1].digest_file
    saved_result, saved_digest = result.read_bytes(), digest.read_bytes()
    result.unlink()  # a consistent FAILED completion, with no result nor digest record, which the summary says COMPLETED
    digest.unlink()
    last.write_bytes(tr.canonical_json_bytes({**json.loads(saved), "status": tr.FAILED, "result_sha256": None, "reason": "ENGINE_REFUSED"}))
    with pytest.raises(tr.TrendRunnerRefused, match="summary does not agree with its per-run completions"):
        tr.read_ledger(tmp_path)
    result.write_bytes(saved_result)
    digest.write_bytes(saved_digest)
    last.write_bytes(saved.replace(b'"COMPLETED"', b'"DONE"'))
    with pytest.raises(tr.TrendRunnerRefused, match="has no ledger status"):
        tr.read_ledger(tmp_path)
    last.write_bytes(saved)
    (directory / "completion_B4.BITSTAMP.base.json").write_bytes(saved)
    with pytest.raises(tr.TrendRunnerRefused, match="completes no planned entry"):
        tr.read_ledger(tmp_path)
    (directory / "completion_B4.BITSTAMP.base.json").unlink()
    assert [entry["status"] for entry in tr.read_ledger(tmp_path)] == [tr.COMPLETED] * 5
    (directory / tr.COMPLETED_FILE).unlink()  # per-run completions alone: the plan stopped before its summary
    assert [entry["status"] for entry in tr.read_ledger(tmp_path)] == [tr.COMPLETED] * 5
    other = write_plan(tmp_path / "other", "plan_a", small_plan()[:1])
    moved = other / small_plan()[0].completion_file
    (directory / small_plan()[0].completion_file).write_bytes(moved.read_bytes())  # another plan's completion
    with pytest.raises(tr.TrendRunnerRefused, match="completion of CORE.BITSTAMP.base does not bind its planned file"):
        tr.read_ledger(tmp_path)


def test_a_completion_must_agree_with_its_status_digest_and_result(tmp_path):
    """Review N2: COMPLETED names its result's digest and that file holds exactly those bytes; FAILED and
    NOT_RUN_UNDEFINED_MEAN_EXPOSURE give a reason, no digest and no result file. A run that never executed is
    never counted as a trial."""

    directory = write_plan(tmp_path, "plan_a", small_plan())
    (directory / tr.COMPLETED_FILE).unlink()  # the plan stopped before its summary
    sensitivity = small_plan()[-1]
    completion, result = directory / sensitivity.completion_file, directory / sensitivity.result_file
    record, saved_result = json.loads(completion.read_bytes()), result.read_bytes()

    def forged(**fields):
        completion.write_bytes(tr.canonical_json_bytes({**record, **fields}))

    def refused(match):
        with pytest.raises(tr.TrendRunnerRefused, match=match):
            tr.read_ledger(tmp_path)

    result.unlink()
    forged(result_sha256=None)  # the review's case: COMPLETED with no digest, for a run that never executed
    refused("completion of SENS_SIGMA_0.40.BITSTAMP.base does not agree with its status COMPLETED")
    for fields in ({"result_sha256": "0" * 63}, {"result_sha256": record["result_sha256"].upper()}, {"reason": "ENGINE_REFUSED"}):
        forged(**fields)
        refused("does not agree with its status COMPLETED")
    forged()  # its own digest, but no result file
    refused("names a result that does not exist")
    result.write_bytes(saved_result.replace(b"SENS", b"SENT", 1))
    refused("result of SENS_SIGMA_0.40.BITSTAMP.base is not the one its completion names")
    result.write_bytes(saved_result)
    for status in (tr.FAILED, tr.NOT_RUN_UNDEFINED_MEAN_EXPOSURE):
        for fields in ({"reason": "ENGINE_REFUSED"}, {"result_sha256": None, "reason": None}, {"result_sha256": None, "reason": ""}):
            forged(status=status, **fields)
            refused(f"does not agree with its status {status}")
        forged(status=status, result_sha256=None, reason="ENGINE_REFUSED")
        refused(f"{status} entry SENS_SIGMA_0.40.BITSTAMP.base has a result file")
    result.unlink()
    forged(status=tr.FAILED, result_sha256=None, reason="ENGINE_REFUSED")
    refused(f"{tr.FAILED} entry SENS_SIGMA_0.40.BITSTAMP.base has a digest record")  # review V1: published only for a result
    digest = directory / sensitivity.digest_file
    saved_digest = digest.read_bytes()
    digest.unlink()
    entries = tr.read_ledger(tmp_path)
    assert entries[-1]["status"] == tr.FAILED and tr.trial_count(entries) == 1
    result.write_bytes(saved_result)
    digest.write_bytes(saved_digest)
    forged()
    entries = tr.read_ledger(tmp_path)
    assert [entry["status"] for entry in entries] == [tr.COMPLETED] * 5 and tr.trial_count(entries) == 2


def test_failed_runs_are_not_trials(tmp_path):
    data = frozen(extra=[hourly_bar(utc(2026, 1, 1), D(100), D(100))])
    write_plan(tmp_path, "plan_a", small_plan()[:1], data=data)
    entries = tr.read_ledger(tmp_path)
    assert [entry["status"] for entry in entries] == [tr.FAILED] and tr.trial_count(entries) == 0


# --- the command line --------------------------------------------------------------------------------------------


@pytest.fixture
def command_world(tmp_path, monkeypatch):
    public, store = tmp_path / "public", tmp_path / "store"
    (public / tp.PUBLIC_DIRECTORY).mkdir(parents=True)
    (store / ".git").mkdir(parents=True)
    monkeypatch.setattr(build, "PUBLIC_REPOSITORY", public)
    monkeypatch.setattr(build, "code_commit", lambda repository: CODE)
    monkeypatch.setattr(tr, "load_frozen_venue_bars", lambda store_: frozen())
    monkeypatch.setattr(tr, "development_plan", lambda: small_plan())
    return SimpleNamespace(public=public, store=store)


def command(world, *args):
    lines: list[str] = []
    status = tr.main([*args, "--store", str(world.store), "--plan-id", "plan_v1", "--ticket", "RBT-102"], out=lines.append)
    return status, lines


def test_run_writes_the_ledger_first_then_the_results_and_the_public_index(command_world, monkeypatch):
    real, seen = tr.execute_plan, []

    def watched(plan, data, **kwargs):
        directory = tr.plan_directory(command_world.store.resolve(), "plan_v1")
        seen.append(sorted(path.name for path in directory.iterdir()))
        return real(plan, data, **kwargs)

    monkeypatch.setattr(tr, "execute_plan", watched)
    status, lines = command(command_world, "run")
    assert status == 0, lines
    assert seen == [[tr.PLANNED_FILE]]  # every entry written, and nothing else, before the runs
    directory = tr.plan_directory(command_world.store, "plan_v1")
    assert {path.name for path in directory.iterdir()} == {
        tr.PLANNED_FILE, tr.COMPLETED_FILE, tr.MANIFEST_FILE, *(run.result_file for run in small_plan()), *(run.completion_file for run in small_plan()),
        *(run.digest_file for run in small_plan()),
    }
    index = json.loads((command_world.public / tp.PUBLIC_DIRECTORY / "plan_v1_index.json").read_bytes())
    assert index["counts"] == {"entries": 5, tr.COMPLETED: 5}
    assert index["files"][tr.PLANNED_FILE]["sha256"] == hashlib.sha256((directory / tr.PLANNED_FILE).read_bytes()).hexdigest()
    assert [path.name for path in (command_world.public / tp.PUBLIC_DIRECTORY).iterdir()] == ["plan_v1_index.json"]


def test_a_plan_is_never_rerun_and_verify_reproduces_it_byte_for_byte(command_world):
    assert command(command_world, "run")[0] == 0
    status, lines = command(command_world, "run")
    assert status == 2 and "PLAN_REFUSED: plan plan_v1 exists" in lines[-1]
    status, lines = command(command_world, "verify")
    assert (status, lines[-1]) == (0, "plan plan_v1: reproduced byte for byte (18 files)")
    stray = tr.plan_directory(command_world.store, "plan_v1") / "stray.json"
    stray.write_bytes(b"{}")
    status, lines = command(command_world, "verify")
    assert status == 1 and "NOT reproduced" in lines[-1]
    stray.unlink()
    result = tr.plan_directory(command_world.store, "plan_v1") / "B2.BITSTAMP.base.result.json"
    saved = result.read_bytes()
    result.write_bytes(saved.replace(b'"B2', b'"B9', 1))  # the ledger reader catches it first (review N3)
    status, lines = command(command_world, "verify")
    assert status == 2 and "result of B2.BITSTAMP.base is not the one its completion names" in lines[-1]
    result.write_bytes(saved)
    manifest = tr.plan_directory(command_world.store, "plan_v1") / tr.MANIFEST_FILE
    manifest.write_bytes(manifest.read_bytes().replace(b'"plan_v1"', b'"plan_v9"', 1))
    status, lines = command(command_world, "verify")
    assert status == 1 and "NOT reproduced" in lines[-1]


def test_verify_refuses_an_unfinished_plan_before_loading_or_running_anything(command_world, monkeypatch):
    """Review N3: verify recomputes only a finished plan whose ledger the reader accepts; an interrupted, tampered
    or missing plan refuses before the dataset is loaded or any configuration runs."""

    real, calls = te.run_trend_backtest, []

    def interrupted(*args, **kwargs):
        calls.append(kwargs["strategy"].kind)
        if len(calls) == 2:
            raise RuntimeError("interrupted between runs")
        return real(*args, **kwargs)

    monkeypatch.setattr(te, "run_trend_backtest", interrupted)
    with pytest.raises(RuntimeError, match="interrupted between runs"):
        command(command_world, "run")
    directory = tr.plan_directory(command_world.store, "plan_v1")
    before = {path.name: path.read_bytes() for path in directory.iterdir()}
    loads, runs = [], []
    monkeypatch.setattr(tr, "load_frozen_venue_bars", lambda store_: loads.append(store_) or frozen())
    monkeypatch.setattr(te, "run_trend_backtest", lambda *args, **kwargs: runs.append(kwargs) or real(*args, **kwargs))
    status, lines = command(command_world, "verify")
    assert status == 2 and "PLAN_REFUSED: plan plan_v1 is unfinished" in lines[-1]
    assert (loads, runs) == ([], [])
    assert {path.name: path.read_bytes() for path in directory.iterdir()} == before
    assert tr.trial_count(tr.read_ledger(command_world.store)) == 1
    shutil.rmtree(directory)
    assert command(command_world, "run")[0] == 0
    loads.clear(), runs.clear()
    completion = directory / small_plan()[1].completion_file
    saved = completion.read_bytes()
    completion.write_bytes(saved.replace(b'"result_sha256":"', b'"result_sha256":"0', 1))
    status, lines = command(command_world, "verify")
    assert status == 2 and "LEDGER_REFUSED" in lines[-1] and (loads, runs) == ([], [])
    completion.write_bytes(saved)
    assert command(command_world, "verify") == (0, ["plan plan_v1: reproduced byte for byte (18 files)"]) and loads and runs
    loads.clear(), runs.clear()
    status, lines = tr.main(["verify", "--store", str(command_world.store), "--plan-id", "plan_v2"], out=(found := []).append), found
    assert status == 2 and "is not a real plan directory" in lines[-1] and (loads, runs) == ([], [])


def test_verify_refuses_a_finished_plan_that_is_not_the_one_it_would_run(command_world, monkeypatch):
    """Review R2: verify compares the stored plan's entries with the current plan's before loading the dataset, and
    the planned file it would write (code commit, dataset identity, ticket) byte for byte before running anything."""

    monkeypatch.setattr(tr, "development_plan", lambda: small_plan()[:4])  # finished without the sensitivity variant
    assert command(command_world, "run")[0] == 0
    monkeypatch.setattr(tr, "development_plan", lambda: small_plan())
    loads, runs = [], []
    real = te.run_trend_backtest
    monkeypatch.setattr(tr, "load_frozen_venue_bars", lambda store_: loads.append(store_) or frozen())
    monkeypatch.setattr(te, "run_trend_backtest", lambda *args, **kwargs: runs.append(kwargs) or real(*args, **kwargs))
    status, lines = command(command_world, "verify")
    assert status == 2 and "PLAN_REFUSED: plan plan_v1 is not the current development plan" in lines[-1]
    assert (loads, runs) == ([], [])  # the review's case ran the omitted variant on every venue
    shutil.rmtree(tr.plan_directory(command_world.store, "plan_v1"))
    (command_world.public / tp.PUBLIC_DIRECTORY / tr.index_file("plan_v1")).unlink()
    assert command(command_world, "run")[0] == 0
    loads.clear(), runs.clear()
    data = frozen()
    for name, value in (
        ("code", lambda repository: "d" * 40),
        ("dataset", lambda store_: loads.append(store_) or tr.FrozenVenueBars(data.bars, {"BITSTAMP": "c" * 64, "COINBASE": "b" * 64}, "p" * 40, "i" * 64)),
    ):
        with monkeypatch.context() as changed:
            if name == "code":
                changed.setattr(build, "code_commit", value)
            else:
                changed.setattr(tr, "load_frozen_venue_bars", value)
            status, lines = command(command_world, "verify")
        assert status == 2 and "was planned under another code commit, dataset or ticket" in lines[-1], name
        assert runs == [], name
    assert command(command_world, "verify") == (0, ["plan plan_v1: reproduced byte for byte (18 files)"]) and runs


def test_the_store_must_lie_outside_the_public_repository(command_world):
    inside = command_world.public / "store"
    (inside / ".git").mkdir(parents=True)
    lines: list[str] = []
    status = tr.main(["run", "--store", str(inside), "--plan-id", "plan_v1"], out=lines.append)
    assert status == 2 and "outside the public repository" in lines[-1]
    assert not (inside / "research_backtest_v2").exists()


def test_a_dirty_public_repository_refuses_before_anything_is_written(command_world, monkeypatch):
    def dirty(repository):
        raise build.DatasetBuildRefused("CODE_COMMIT_REFUSED", "the public repository has uncommitted changes")

    monkeypatch.setattr(build, "code_commit", dirty)
    status, lines = command(command_world, "run")
    assert status == 2 and "CODE_COMMIT_REFUSED" in lines[-1] and not (command_world.store / "research_backtest_v2").exists()


# --- the frozen dataset, through RBT-007's checks -----------------------------------------------------------------


def test_the_frozen_dataset_is_loaded_through_the_existing_reader_under_rbt007s_checks(tmp_path, monkeypatch):
    venues = tuple(SimpleNamespace(venue=SimpleNamespace(venue_id=name), price_bars=(name,), manifest_sha256=name.lower()) for name in tr.VENUE_IDS)
    stored = SimpleNamespace(manifests={"m": b"1"}, record={"inputs": {"etf_flows": {"sha256": "e" * 64}}})  # RBT-104: A3's launch evidence
    index = tmp_path / build.INDEX_PATH
    index.parent.mkdir(parents=True)
    index.write_bytes(b"the index")
    monkeypatch.setattr(build, "PUBLIC_REPOSITORY", tmp_path)
    monkeypatch.setattr(build, "load_dataset", lambda store: stored)
    monkeypatch.setattr(build, "private_commit", lambda store, stored_: "p" * 40)
    monkeypatch.setattr(build, "dataset_index_bytes", lambda stored_, private_commit: b"the index")
    monkeypatch.setattr(build, "frozen_rows", lambda stored_: "rows")
    monkeypatch.setattr(build, "load_build_evidence", lambda store: "evidence")
    extended = SimpleNamespace(futures_basis=("basis rows",), manifest_sha256="extended")  # RBT-104: A1's input
    shared = SimpleNamespace(  # RBT-104: A2's and A3's inputs
        funding_rates=("funding rows",), manifest_sha256="shared", etf_flows=("etf rows",), manifest={"etf_market_holidays": ["2024-01-15"]}
    )
    monkeypatch.setattr(
        build, "build_replay_datasets", lambda rows, evidence: SimpleNamespace(manifests=lambda: {"m": b"1"}, venues=venues, extended=extended, shared=shared)
    )
    loaded = tr.load_frozen_venue_bars("store")
    assert loaded.bars == {"BITSTAMP": ("BITSTAMP",), "COINBASE": ("COINBASE",), "BITFINEX": ("BITFINEX",)}
    assert loaded.identity() == {
        "private_dataset_commit": "p" * 40,
        "dataset_index_sha256": hashlib.sha256(b"the index").hexdigest(),
        "venue_manifest_sha256": {"BITFINEX": "bitfinex", "BITSTAMP": "bitstamp", "COINBASE": "coinbase"},
    }
    # RBT-104: the extended snapshot's basis rows, and a plan reading them binds that snapshot's manifest
    assert loaded.futures_basis == ("basis rows",)
    assert loaded.identity(basis=True) == {**loaded.identity(), "extended_manifest_sha256": "extended"}
    # RBT-104: the shared snapshot's funding rows, and a plan reading them binds that snapshot's manifest
    assert loaded.funding_rates == ("funding rows",)
    assert loaded.identity(funding=True) == {**loaded.identity(), "shared_manifest_sha256": "shared"}
    # RBT-104: the shared snapshot's ETF flow rows and the closures its manifest records, the ETF input's digest, and a
    # plan reading them binds that snapshot's manifest
    assert (loaded.etf_flows, loaded.etf_market_holidays, loaded.etf_input_sha256) == (("etf rows",), (date(2024, 1, 15),), "e" * 64)
    assert loaded.identity(etf=True) == {**loaded.identity(), "shared_manifest_sha256": "shared"}
    monkeypatch.setattr(build, "dataset_index_bytes", lambda stored_, private_commit: b"another index")
    with pytest.raises(tr.TrendRunnerRefused, match="the public index is not the stored dataset's index"):
        tr.load_frozen_venue_bars("store")
    monkeypatch.setattr(build, "dataset_index_bytes", lambda stored_, private_commit: b"the index")
    monkeypatch.setattr(
        build, "build_replay_datasets", lambda rows, evidence: SimpleNamespace(manifests=lambda: {"m": b"2"}, venues=venues, extended=extended, shared=shared)
    )
    with pytest.raises(tr.TrendRunnerRefused, match="do not rebuild the stored manifests"):
        tr.load_frozen_venue_bars("store")


# --- determinism ---------------------------------------------------------------------------------------------------


DETERMINISM_SCRIPT = """
import hashlib
from btc_predictor.tests import test_research_backtest_trend_runner as t
planned, files, _ = t.execute()
digest = hashlib.sha256(planned)
for name in sorted(files):
    digest.update(name.encode() + b"\\0" + files[name])
print(digest.hexdigest())
"""


def test_outputs_are_byte_identical_across_hash_seeds_and_working_directories(tmp_path):
    planned, files, _ = execute()
    digest = hashlib.sha256(planned)
    for name in sorted(files):
        digest.update(name.encode() + b"\0" + files[name])
    found = set()
    for seed, cwd in (("0", REPOSITORY), ("1", tmp_path), ("8675309", Path("/"))):
        environment = {**os.environ, "PYTHONHASHSEED": seed, "PYTHONPATH": str(REPOSITORY)}
        completed = subprocess.run(
            [sys.executable, "-B", "-c", DETERMINISM_SCRIPT], cwd=cwd, env=environment, capture_output=True, text=True, check=True
        )
        found.add(completed.stdout.strip())
    assert found == {digest.hexdigest()}
    assert date(2020, 1, 1) < date(2026, 1, 1) and isinstance(Decimal(0), Decimal)
