"""RBT-102 ``IMPLEMENT_TREND_CORE_V1``: the ``swing_v2.0`` runner, its research ledger and its outputs.

It replays the core and the §19 benchmarks (Rulebook v2.0) on RBT-003's frozen
replay dataset, under ``RESEARCH_BACKTEST_POLICY_V8``. Its output is
``RESEARCH_BACKTEST_NON_CERTIFYING`` development evidence only (V8 §6): it never
validates the strategy. Nothing here touches the holdout (NOT COLLECTED) or
BTC-019. RBT-102 runs nothing on real data; RBT-103 runs this.

**The dataset** is read through the existing reader with RBT-007's checks: the
private commit holds the dataset exactly as stored, its index equals the public
index byte for byte, and its frozen inputs rebuild the stored manifests. The
core reads only each venue's ``1h`` series (V8 §5).

**The plan** is policy V8 §8's development plan: the core and B1-B3 on each
venue under each BTC-181 rung, and the six sensitivity variants
(``SENSITIVITY_ONLY_NOT_SELECTION``) at ``base`` on each venue. Each run is
measured from its venue's trading start to the window's end instant.

**The research ledger (V8 §7)** is append-only: each plan is a new private
directory whose files are never rewritten.

1. ``ledger_planned.json`` holds every entry, written and published before any
   run starts, so before any result exists;
2. after the runs, ``ledger_completed.json`` completes each entry with its
   status and result digest, bound to the planned file's digest; a run that
   fails is recorded ``FAILED``. A plan stopped before step 2 leaves its
   entries planned and uncompleted, which the ledger reads as ``INCOMPLETE``.

**Outputs (V8 §13).** Every value-bearing file (results, ledger, manifests) is
private; the public repository gets one value-free index under
``backtest_evidence/research_backtest_v2/``. Both are written by the V2
publisher (:mod:`trend_publish`), all or nothing.

**The development report (RBT-103, V8 §8 and §10)** is built from a finished
plan's stored results alone: it reads no dataset and runs nothing. It carries
every run's §18 metrics and counts, its per-year and half-year results, the DSR
of each trial deflated by every trial of the ledger, the cross-venue dispersion
and the core's go/no-go. It is private, in its own directory beside the plans,
with a value-free public index; ``verify-report`` recomputes it in a fresh
process and compares both byte for byte.

**The add-on plans (RBT-104, V8 §9)** each compare the frozen core with the core
plus one add-on on every venue and rung: A1, the futures-basis haircut, A2,
the funding-extreme haircut, A3, the ETF-outflow haircut, A4, the distant
emergency stop, or A5, adding to winners in place of volatility sizing. A
configuration carrying an add-on binds its
approved spec file by sha256, and the plan's dataset identity binds the snapshot
its add-on reads. A4 and A5 read only the venue's own bars, through a run of the
core alone on the same venue and rung, so their plans bind the venue manifests
alone.
Each plan gets an add-on report with its keep decision.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import date, datetime
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Any, NoReturn

from btc_predictor.backtest.costs import BASE_PROFILE, COST_PROFILES, cost_profile
from btc_predictor.data import EtfFlow, OhlcvBar
from btc_predictor.data.derivatives import FundingRate, FuturesBasis
from btc_predictor.research_backtest import trend_core as core
from btc_predictor.research_backtest import trend_engine as engine
from btc_predictor.research_backtest import trend_metrics as metrics
from btc_predictor.research_backtest import trend_publish as publication
from btc_predictor.research_backtest.replay_inputs import DATA_WINDOW, REPLAY_VENUES, canonical_decimal, canonical_json_bytes

RUNNER_VERSION = "SWING_V2_0_RUNNER_V1"
LEDGER_VERSION = "SWING_V2_RESEARCH_LEDGER_V1"
RESULT_VERSION = "SWING_V2_0_RUN_RESULT_V1"
INDEX_VERSION = "SWING_V2_0_PLAN_INDEX_V1"
EVIDENCE_CLASS = "RESEARCH_BACKTEST_NON_CERTIFYING"
CANONICAL_REFERENCE = "UNRESOLVED"
HOLDOUT_STATUS = "NOT COLLECTED"
SENSITIVITY_LABEL = "SENSITIVITY_ONLY_NOT_SELECTION"
PROHIBITED_USES = (  # policy V8 §1, V7 §1's prohibited uses unchanged
    "certify anything",
    "rank or promote a price reference",
    "calibrate a production parameter",
    "serve as BTC-019 or EPIC X evidence",
    "authorize live shadow or capital deployment",
)
DEVELOPMENT_EVIDENCE = "development evidence only (policy V8 section 6): never validation, never out-of-sample evidence"
PRIVATE_LAYOUT = Path("research_backtest_v2") / "plans"
PLANNED_FILE = "ledger_planned.json"
COMPLETED_FILE = "ledger_completed.json"  # the plan's closing summary, agreeing with every per-run completion
COMPLETION_PREFIX = "completion_"  # review F1: one per run, written when its run ends
DIGEST_PREFIX = "digest_"  # review V1: one per result, naming its digest, published before it
MANIFEST_FILE = "plan_manifest.json"

CORE_PURPOSE = "CORE"
SENSITIVITY_PURPOSE = "SENSITIVITY"
BENCHMARK_PURPOSE = "BENCHMARK"
PURPOSES = (CORE_PURPOSE, SENSITIVITY_PURPOSE, BENCHMARK_PURPOSE, *(f"ADDON_A{n}" for n in range(1, 6)), "REVISED_CORE")
ADDON_A1_PURPOSE = "ADDON_A1"
# RBT-104: A1's spec, approved by the owner and reviewed before A1's first run; its configuration binds this digest
A1_SPEC_PATH = Path("docs") / "strategy" / "swing_v2_0_addon_a1_futures_basis_haircut_v1.md"
A1_SPEC_SHA256 = "d3e85840866ad66d246e0add0ac405e4a6049ab3727e21c184463a64406aadb6"
ADDON_A2_PURPOSE = "ADDON_A2"
# RBT-104: A2's spec, approved by the owner and reviewed before A2's first run; its configuration binds this digest
A2_SPEC_PATH = Path("docs") / "strategy" / "swing_v2_0_addon_a2_funding_extreme_haircut_v1.md"
A2_SPEC_SHA256 = "4e820d7962ec1832c2397076405b022685149efadfdfa1282fdccb40a5384fd5"
ADDON_A3_PURPOSE = "ADDON_A3"
# RBT-104: A3's spec, approved by the owner and reviewed before A3's first run; its configuration binds this digest
A3_SPEC_PATH = Path("docs") / "strategy" / "swing_v2_0_addon_a3_etf_outflow_haircut_v1.md"
A3_SPEC_SHA256 = "8c101f242801ee5ae86a0311a3134cd81aca144d0a6a0591e3b62fd5b36f5fda"
ADDON_A4_PURPOSE = "ADDON_A4"
# RBT-104: A4's spec, approved by the owner and reviewed before A4's first run; its configuration binds this digest
A4_SPEC_PATH = Path("docs") / "strategy" / "swing_v2_0_addon_a4_distant_emergency_stop_v1.md"
A4_SPEC_SHA256 = "13d7e30523f752dfa77ce8d6164c9b5e6d544a82009a330587e593d20da08b75"
ADDON_A5_PURPOSE = "ADDON_A5"
# RBT-104: A5's spec, approved by the owner and reviewed before A5's first run; its configuration binds this digest
A5_SPEC_PATH = Path("docs") / "strategy" / "swing_v2_0_addon_a5_pyramid_sizing_v1.md"
A5_SPEC_SHA256 = "8cd23b53c0447993222e7fc26508ff8d754a50feed7b7f202e83b1dd6705d7a1"

COMPLETED = "COMPLETED"
FAILED = "FAILED"
NOT_RUN_UNDEFINED_MEAN_EXPOSURE = "NOT_RUN_UNDEFINED_MEAN_EXPOSURE"  # Rulebook v2.0 §19
INCOMPLETE = "INCOMPLETE"  # planned, never completed: the plan stopped
STATUSES = (COMPLETED, FAILED, NOT_RUN_UNDEFINED_MEAN_EXPOSURE)
NO_TRADING_START = "NO_TRADING_START"
CORE_RUN_FAILED = "CORE_RUN_FAILED"  # review F2: B3's ē is undefined when the core it is compared with was refused

_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")
_SHA256 = re.compile(r"[0-9a-f]{64}")

# what a run's result holds (run_result), and its engine record (EngineRun.as_record): a recovered result has exactly
# these fields (review R1)
RESULT_FIELDS = frozenset(
    ("result_version", "plan_id", "entry", "run_manifest", "dataset_manifest", "label", "matched_exposure")
    + ("decision_counts", "fill_counts", "metrics", "metrics_reason", "run")
)
RUN_RECORD_FIELDS = frozenset(
    ("engine_version", "decision_owner_version", "venue", "strategy", "parameters", "cost_profile", "window")
    + ("first_instant", "last_instant", "trading_start", "starting_nav", "records", "fills", "day_ends", "final")
)
VENUE_IDS = tuple(venue.venue_id for venue in REPLAY_VENUES)

# review U1 (owner ruling 2026-12-03): the field names of every fixed-shape record inside a result, as the owners
# write them (trend_engine's records, day ends and fills; trend_core's sub-rules; trend_metrics' metrics, metric
# records, trades, episodes and years; the runner's B3 match). The runner's tests check each against genuine results.
METRIC_FIELDS = frozenset(("value", "reason", "count"))
DECISION_RECORD_FIELDS = frozenset(engine.RECORD_FIELDS)
A1_STATE_FIELDS = frozenset(engine.A1_STATE_FIELDS)
A2_STATE_FIELDS = frozenset(engine.A2_STATE_FIELDS)
A3_STATE_FIELDS = frozenset(engine.A3_STATE_FIELDS)
A4_STATE_FIELDS = frozenset(engine.A4_STATE_FIELDS)
A5_STATE_FIELDS = frozenset(engine.A5_STATE_FIELDS)


@dataclass(frozen=True)
class AddOn:
    """RBT-104: what the runner needs of one add-on: the purpose of its configuration, its approved spec file and
    digest, its parameters and the field its state takes in a run's records (policy V8 section 9)."""

    addon: str
    purpose: str
    spec_path: Path
    spec_sha256: str
    parameters: Callable[[], dict[str, Any]]
    record_field: str
    state_fields: frozenset[str]

    @property
    def addons(self) -> tuple[str, ...]:
        """The add-ons its configuration carries: itself alone."""

        return (self.addon,)

    def spec_record(self) -> dict[str, Any]:
        """What its configuration's spec binds of it: its spec file, by digest, and its parameters."""

        return {"addon": self.addon, "spec_file": self.spec_path.as_posix(), "spec_sha256": self.spec_sha256, "parameters": self.parameters()}


ADDON_SPECS = {
    core.A1: AddOn(core.A1, ADDON_A1_PURPOSE, A1_SPEC_PATH, A1_SPEC_SHA256, engine.a1_parameters, engine.A1_RECORD_FIELD, A1_STATE_FIELDS),
    core.A2: AddOn(core.A2, ADDON_A2_PURPOSE, A2_SPEC_PATH, A2_SPEC_SHA256, engine.a2_parameters, engine.A2_RECORD_FIELD, A2_STATE_FIELDS),
    core.A3: AddOn(core.A3, ADDON_A3_PURPOSE, A3_SPEC_PATH, A3_SPEC_SHA256, engine.a3_parameters, engine.A3_RECORD_FIELD, A3_STATE_FIELDS),
    core.A4: AddOn(core.A4, ADDON_A4_PURPOSE, A4_SPEC_PATH, A4_SPEC_SHA256, engine.a4_parameters, engine.A4_RECORD_FIELD, A4_STATE_FIELDS),
    core.A5: AddOn(core.A5, ADDON_A5_PURPOSE, A5_SPEC_PATH, A5_SPEC_SHA256, engine.a5_parameters, engine.A5_RECORD_FIELD, A5_STATE_FIELDS),
}
SUB_RULE_FIELDS = frozenset(("lookback", "defined", "state", "entry_channel", "exit_channel", "changed"))
FILL_FIELDS = frozenset(
    ("decision_instant", "bar_start", "side", "requested", "quantity", "reference_price", "price", "notional", "fee")
    + ("outcome", "cash_before", "cash_after", "quantity_before", "quantity_after", "nav_before", "nav_after")
    + ("carry_since_record",)
)
WINDOW_END_FILL_FIELDS = frozenset(("outcome", "decision_instant"))
DAY_END_FIELDS = frozenset(("instant", "day", "complete", "cash", "quantity", "close", "nav", "exposure", "carry"))
FINAL_FIELDS = frozenset(("cash", "quantity", "nav_stop"))
METRICS_FIELDS = frozenset(
    ("metrics_version", "first_instant", "last_instant", "days", "start_nav", "end_nav", "metrics", "trades")
    + ("holding_hours", "episodes", "per_year")
)
METRIC_NAMES = frozenset(
    ("cagr", "sharpe", "daily_sharpe", "sortino", "maximum_drawdown", "calmar", "longest_drawdown_days")
    + ("expected_shortfall_5", "time_in_market", "turnover", "mean_exposure", "win_rate", "average_winner")
    + ("average_loser", "average_r", "expectancy", "profit_factor", "return_per_trade", "longest_losing_streak")
    + ("concentration",)
)
TRADES_FIELDS = frozenset(("closed", "open_at_end", "carried_in"))
EPISODE_FIELDS = frozenset(("kind", "opened_at", "closed_at", "hours", "start_nav", "end_nav", "pnl", "return"))
YEAR_FIELDS = frozenset(("year", "first_instant", "last_instant", "return", "maximum_drawdown", "mean_exposure"))
YEAR_METRICS = ("return", "maximum_drawdown", "mean_exposure")
MATCHED_FIELDS = frozenset(("compared_to", "mean_exposure", "target", "cap_applied", "realized_mean_exposure"))


def _decision_days(window: Any = DATA_WINDOW) -> tuple[tuple[str, str], ...]:
    """Each decision instant of a run on the window, with the day it closes, as the engine writes them in its records
    and day ends: one a day, from the window's start plus a day to its end instant (§10)."""

    days, instant = [], window.start + engine.DAY
    while instant <= window.end:
        days.append((instant.isoformat(), (instant - engine.DAY).date().isoformat()))
        instant += engine.DAY
    return tuple(days)


DECISION_DAYS = _decision_days()
DECISION_INSTANTS = tuple(datetime.fromisoformat(instant) for instant, _ in DECISION_DAYS)


class TrendRunnerRefused(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --- configurations and the V8 section 8 plan ---------------------------------------------------------------


@dataclass(frozen=True)
class Configuration:
    """A strategy configuration: a trial unless it is a benchmark (V8 §7)."""

    config_id: str
    purpose: str
    kind: str
    parameters: core.TrendCoreParameters = core.RULEBOOK_PARAMETERS
    compared_to: str | None = None
    label: str | None = None
    addons: tuple[str, ...] = ()  # RBT-104: the add-ons the core carries; none for every RBT-103 configuration

    def __post_init__(self) -> None:
        if not _ID.fullmatch(self.config_id) or self.purpose not in PURPOSES or self.kind not in core.STRATEGY_KINDS:
            raise TrendRunnerRefused("PLAN_REFUSED", f"configuration {self.config_id!r} is malformed")
        if (self.purpose == BENCHMARK_PURPOSE) != (self.kind in core.BENCHMARK_KINDS):
            raise TrendRunnerRefused("PLAN_REFUSED", "exactly the benchmarks are B1-B3")
        if (self.compared_to is None) == (self.purpose == BENCHMARK_PURPOSE):
            raise TrendRunnerRefused("PLAN_REFUSED", "a benchmark, and only a benchmark, names the strategy it is compared with")
        carried = next((addon.addons for addon in ADDON_SPECS.values() if addon.purpose == self.purpose), ())
        if type(self.addons) is not tuple or self.addons != carried:
            raise TrendRunnerRefused("PLAN_REFUSED", "exactly an add-on's configuration carries that add-on, and nothing else carries one")
        if self.addons and self.kind != core.CORE:
            raise TrendRunnerRefused("PLAN_REFUSED", "only the core carries an add-on")

    def strategy(self) -> core.Strategy:
        """The configuration's strategy, for every kind but B3, whose target comes from its core's run."""

        return core.Strategy(self.kind, addons=self.addons)

    def spec(self) -> dict[str, Any]:
        """The configuration's specification: what its spec hash binds. An add-on's spec file is bound by its
        sha256, with its parameters (RBT-104, policy V8 section 9); a configuration without one is specified exactly
        as before, so the core's spec hash does not change."""

        spec = {
            "strategy_version": core.STRATEGY_VERSION,
            "rulebook": core.RULEBOOK_ID,
            "policy": core.POLICY_ID,
            "kind": self.kind,
            "parameters": self.parameters.as_record(),
            "compared_to": self.compared_to,
        }
        if self.addons:
            spec["addons"] = [ADDON_SPECS[addon].spec_record() for addon in self.addons]
        return spec

    def spec_sha256(self) -> str:
        return sha256_hex(canonical_json_bytes(self.spec()))


CORE_CONFIGURATION = Configuration("CORE", CORE_PURPOSE, core.CORE)
BENCHMARK_CONFIGURATIONS = tuple(
    Configuration(name, BENCHMARK_PURPOSE, kind, compared_to=CORE_CONFIGURATION.config_id)
    for name, kind in (("B1", core.B1), ("B2", core.B2), ("B3", core.B3))
)
_SENSITIVITY_CHANGES = (  # policy V8 §8: one free choice at a time
    ("SENS_LADDER_X0.5", {"ladder": (10, 20, 40, 80)}),
    ("SENS_LADDER_X2", {"ladder": (40, 80, 160, 320)}),
    ("SENS_SIGMA_0.40", {"sigma_star": Decimal("0.40")}),
    ("SENS_SIGMA_0.60", {"sigma_star": Decimal("0.60")}),
    ("SENS_WINDOW_30", {"volatility_window": 30}),
    ("SENS_WINDOW_90", {"volatility_window": 90}),
)
SENSITIVITY_CONFIGURATIONS = tuple(
    Configuration(name, SENSITIVITY_PURPOSE, core.CORE, replace(core.RULEBOOK_PARAMETERS, **change), label=SENSITIVITY_LABEL)
    for name, change in _SENSITIVITY_CHANGES
)
# RBT-104: the frozen core plus A1, compared with the frozen core alone, its baseline (policy V8 section 9)
A1_CONFIGURATION = Configuration("CORE_A1", ADDON_A1_PURPOSE, core.CORE, addons=(core.A1,))
# RBT-104: the frozen core plus A2, compared with the frozen core alone: A1 was not kept (spec A2 section 10)
A2_CONFIGURATION = Configuration("CORE_A2", ADDON_A2_PURPOSE, core.CORE, addons=(core.A2,))
# RBT-104: the frozen core plus A3, compared with the frozen core alone: A1 and A2 were not kept (spec A3 section 10)
A3_CONFIGURATION = Configuration("CORE_A3", ADDON_A3_PURPOSE, core.CORE, addons=(core.A3,))
# RBT-104: the frozen core plus A4, compared with the frozen core alone: A1 to A3 were not kept (spec A4 section 9)
A4_CONFIGURATION = Configuration("CORE_A4", ADDON_A4_PURPOSE, core.CORE, addons=(core.A4,))
# RBT-104: the frozen core with A5's sizing in place of v, compared with the frozen core alone: A1 to A4 were not kept
# (spec A5 section 9)
A5_CONFIGURATION = Configuration("CORE_A5", ADDON_A5_PURPOSE, core.CORE, addons=(core.A5,))


@dataclass(frozen=True)
class PlannedRun:
    configuration: Configuration
    venue: str
    rung: str

    @property
    def entry_id(self) -> str:
        return f"{self.configuration.config_id}.{self.venue}.{self.rung}"

    @property
    def result_file(self) -> str:
        return result_file(self.entry_id)

    @property
    def completion_file(self) -> str:
        return completion_file(self.entry_id)

    @property
    def digest_file(self) -> str:
        return digest_file(self.entry_id)

    def as_record(self) -> dict[str, Any]:
        configuration = self.configuration
        return {
            "entry_id": self.entry_id,
            "config_id": configuration.config_id,
            "purpose": configuration.purpose,
            "label": configuration.label,
            "spec": configuration.spec(),
            "spec_sha256": configuration.spec_sha256(),
            "venue": self.venue,
            "rung": self.rung,
            "result_file": self.result_file,
        }


def result_file(entry_id: str) -> str:
    """One run's private result file."""

    return f"{entry_id}.result.json"


def completion_file(entry_id: str) -> str:
    """The file completing one ledger entry when its run ends (V8 §7, review F1)."""

    return f"{COMPLETION_PREFIX}{entry_id}.json"


def digest_file(entry_id: str) -> str:
    """The record of one run's result digest, published before that result (review V1, owner ruling 2026-12-03)."""

    return f"{DIGEST_PREFIX}{entry_id}.json"


def digest_record(plan_id: str, planned_sha256: str, entry_id: str, result_sha256: str) -> bytes:
    """A digest record's exact bytes: the result's digest, bound to its plan's planned file and its entry."""

    return canonical_json_bytes(
        {"ledger_version": LEDGER_VERSION, "plan_id": plan_id, "planned_sha256": planned_sha256, "entry_id": entry_id, "result_sha256": result_sha256}
    )


def _check_venues_and_rungs(venues: Sequence[str], rungs: Sequence[str]) -> None:
    if not venues or any(venue not in VENUE_IDS for venue in venues) or len(set(venues)) != len(venues):
        raise TrendRunnerRefused("PLAN_REFUSED", "the plan's venues are distinct PRICE_SOURCE_POLICY_V1 venues")
    if not rungs or any(rung not in COST_PROFILES for rung in rungs) or len(set(rungs)) != len(rungs):
        raise TrendRunnerRefused("PLAN_REFUSED", "the plan's rungs are distinct BTC-181 rungs")


def development_plan(venues: Sequence[str] = VENUE_IDS, rungs: Sequence[str] = COST_PROFILES) -> tuple[PlannedRun, ...]:
    """Policy V8 §8's runs, each venue's core before its benchmarks (B3 needs the core's ``ē``)."""

    _check_venues_and_rungs(venues, rungs)
    runs = []
    for venue in venues:
        for rung in rungs:
            runs.append(PlannedRun(CORE_CONFIGURATION, venue, rung))
            runs.extend(PlannedRun(benchmark, venue, rung) for benchmark in BENCHMARK_CONFIGURATIONS)
        if BASE_PROFILE in rungs:
            runs.extend(PlannedRun(variant, venue, BASE_PROFILE) for variant in SENSITIVITY_CONFIGURATIONS)
    return tuple(runs)


def addon_plan(configuration: Configuration, venues: Sequence[str] = VENUE_IDS, rungs: Sequence[str] = COST_PROFILES) -> tuple[PlannedRun, ...]:
    """RBT-104's runs of one add-on (its spec's section 10, policy V8 section 9): on each venue and rung, the
    baseline, the frozen core alone, then the core plus the add-on. Both run over the whole data window; the keep
    decision compares them over the add-on's comparison span."""

    _check_venues_and_rungs(venues, rungs)
    return tuple(PlannedRun(planned, venue, rung) for venue in venues for rung in rungs for planned in (CORE_CONFIGURATION, configuration))


def a1_plan(venues: Sequence[str] = VENUE_IDS, rungs: Sequence[str] = COST_PROFILES) -> tuple[PlannedRun, ...]:
    """RBT-104-A1's runs: the baseline and the core plus A1 on each venue and rung (:func:`addon_plan`)."""

    return addon_plan(A1_CONFIGURATION, venues, rungs)


def a2_plan(venues: Sequence[str] = VENUE_IDS, rungs: Sequence[str] = COST_PROFILES) -> tuple[PlannedRun, ...]:
    """RBT-104-A2's runs: the baseline and the core plus A2 on each venue and rung (:func:`addon_plan`)."""

    return addon_plan(A2_CONFIGURATION, venues, rungs)


def a3_plan(venues: Sequence[str] = VENUE_IDS, rungs: Sequence[str] = COST_PROFILES) -> tuple[PlannedRun, ...]:
    """RBT-104-A3's runs: the baseline and the core plus A3 on each venue and rung (:func:`addon_plan`)."""

    return addon_plan(A3_CONFIGURATION, venues, rungs)


def a4_plan(venues: Sequence[str] = VENUE_IDS, rungs: Sequence[str] = COST_PROFILES) -> tuple[PlannedRun, ...]:
    """RBT-104-A4's runs: the baseline and the core plus A4 on each venue and rung (:func:`addon_plan`)."""

    return addon_plan(A4_CONFIGURATION, venues, rungs)


def a5_plan(venues: Sequence[str] = VENUE_IDS, rungs: Sequence[str] = COST_PROFILES) -> tuple[PlannedRun, ...]:
    """RBT-104-A5's runs: the baseline and the core with A5 on each venue and rung (:func:`addon_plan`)."""

    return addon_plan(A5_CONFIGURATION, venues, rungs)


DEVELOPMENT_PLAN = "development"
A1_PLAN = "A1"
A2_PLAN = "A2"
A3_PLAN = "A3"
A4_PLAN = "A4"
A5_PLAN = "A5"
PLAN_KINDS = (DEVELOPMENT_PLAN, A1_PLAN, A2_PLAN, A3_PLAN, A4_PLAN, A5_PLAN)


def plan_of_kind(kind: str) -> tuple[PlannedRun, ...]:
    """The plan of a kind: V8 section 8's development plan (RBT-103), or one add-on's, A1's to A5's (RBT-104)."""

    if kind == DEVELOPMENT_PLAN:
        return development_plan()
    if kind == A1_PLAN:
        return a1_plan()
    if kind == A2_PLAN:
        return a2_plan()
    if kind == A3_PLAN:
        return a3_plan()
    if kind == A4_PLAN:
        return a4_plan()
    if kind == A5_PLAN:
        return a5_plan()
    raise TrendRunnerRefused("PLAN_REFUSED", f"unknown plan kind {kind!r}")


def stored_plan_kind(stored_entries: Any, plan_id: str) -> str:
    """The kind of plan a stored planned ledger holds: the one whose entries it holds exactly, or it refuses."""

    for kind in PLAN_KINDS:
        if stored_entries == _as_json([planned.as_record() for planned in plan_of_kind(kind)]):
            return kind
    raise TrendRunnerRefused(
        "PLAN_REFUSED", f"plan {plan_id} is not the current development plan or A1's plan, nor A2's plan, nor A3's plan, nor A4's plan, nor A5's plan, so nothing is verified, run or reported"
    )


def uses_basis(plan: Sequence[PlannedRun]) -> bool:
    """Whether a plan reads the futures basis: a plan holding a configuration that carries A1."""

    return any(core.A1 in planned.configuration.addons for planned in plan)


def uses_funding(plan: Sequence[PlannedRun]) -> bool:
    """Whether a plan reads the funding rates: a plan holding a configuration that carries A2."""

    return any(core.A2 in planned.configuration.addons for planned in plan)


def uses_etf_flows(plan: Sequence[PlannedRun]) -> bool:
    """Whether a plan reads the ETF flows: a plan holding a configuration that carries A3."""

    return any(core.A3 in planned.configuration.addons for planned in plan)


def plan_identity(frozen: FrozenVenueBars, plan: Sequence[PlannedRun]) -> dict[str, Any]:
    """The dataset identity a plan binds: what its add-ons read, and nothing more (:meth:`FrozenVenueBars.identity`)."""

    return frozen.identity(basis=uses_basis(plan), funding=uses_funding(plan), etf=uses_etf_flows(plan))


def check_addon_specs(plan: Sequence[PlannedRun], repository: Path) -> None:
    """Every add-on spec a plan's configurations bind is the committed file, byte for byte (policy V8 section 9)."""

    for name in core.ADDONS:
        if not any(name in planned.configuration.addons for planned in plan):
            continue
        addon = ADDON_SPECS[name]
        path = Path(repository) / addon.spec_path
        if path.is_symlink() or not path.is_file() or sha256_hex(path.read_bytes()) != addon.spec_sha256:
            raise TrendRunnerRefused("SPEC_REFUSED", f"{addon.spec_path.as_posix()} is not {name}'s approved spec, sha256 {addon.spec_sha256}")


# --- the frozen dataset ----------------------------------------------------------------------------------------


@dataclass(frozen=True)
class FrozenVenueBars:
    """Each venue's ``1h`` replay series from RBT-003's frozen dataset, with the dataset's identity."""

    bars: Mapping[str, tuple[OhlcvBar, ...]]
    venue_manifest_sha256: Mapping[str, str]
    private_commit: str
    index_sha256: str
    # RBT-104: the extended snapshot's futures-basis rows under FUTURES_BASIS_CONTRACT_V1, shared by every venue, and
    # that snapshot's manifest digest, which a plan reading them binds
    futures_basis: tuple[FuturesBasis, ...] = ()
    extended_manifest_sha256: str | None = None
    # RBT-104: the shared snapshot's funding rows, shared by every venue, and that snapshot's manifest digest, which
    # a plan reading them binds (the review of A2's spec)
    funding_rates: tuple[FundingRate, ...] = ()
    shared_manifest_sha256: str | None = None
    # RBT-104: the shared snapshot's ETF flow rows and the US market closures its manifest records, which its digest
    # binds, and the digest of the frozen ETF input, which names each fund's launch evidence (spec A3 section 3)
    etf_flows: tuple[EtfFlow, ...] = ()
    etf_market_holidays: tuple[date, ...] | None = None
    etf_input_sha256: str | None = None

    def identity(self, *, basis: bool = False, funding: bool = False, etf: bool = False) -> dict[str, Any]:
        """The dataset a plan reads. A plan reading the basis also binds the extended snapshot's manifest, and one
        reading the funding rates or the ETF flows the shared snapshot's; any other plan's identity is exactly as
        before."""

        identity = {
            "private_dataset_commit": self.private_commit,
            "dataset_index_sha256": self.index_sha256,
            "venue_manifest_sha256": dict(sorted(self.venue_manifest_sha256.items())),
        }
        if basis:
            if self.extended_manifest_sha256 is None:
                raise TrendRunnerRefused("DATASET_REFUSED", "the dataset has no extended snapshot, so A1 has no basis rows")
            identity["extended_manifest_sha256"] = self.extended_manifest_sha256
        if funding or etf:
            if self.shared_manifest_sha256 is None:
                reader = "A2 has no funding rows" if funding else "A3 has no ETF flow rows"
                raise TrendRunnerRefused("DATASET_REFUSED", f"the dataset has no shared snapshot, so {reader}")
            identity["shared_manifest_sha256"] = self.shared_manifest_sha256
        return identity


def etf_fund_launches(frozen: FrozenVenueBars) -> dict[str, date]:
    """Spec A3 section 3: each fund's first US trading date, as EPIC Y V1's preregistration documents it with its
    source, checked against the fund's first row (``preregistration.etf_fund_launches``, unchanged)."""

    from btc_predictor.research_backtest import preregistration as prereg

    if frozen.etf_input_sha256 is None:
        raise TrendRunnerRefused("DATASET_REFUSED", "the dataset names no ETF input, so A3 has no fund launches")
    launches = prereg.etf_fund_launches(frozen.etf_flows, evidence_sha256=frozen.etf_input_sha256)
    return {launch.fund: launch.first_trading_date for launch in launches}


def etf_market_holidays(frozen: FrozenVenueBars) -> tuple[date, ...]:
    """Spec A3 section 3: the US market closures the frozen shared snapshot records."""

    if frozen.etf_market_holidays is None:
        raise TrendRunnerRefused("DATASET_REFUSED", "the shared snapshot records no US market closures, so A3 has no calendar")
    return frozen.etf_market_holidays


def load_frozen_venue_bars(store: Any) -> FrozenVenueBars:
    """RBT-003's frozen dataset through the existing reader, under RBT-007's checks (``runner.load_frozen_inputs``)."""

    from btc_predictor.research_backtest import dataset_build as build

    stored = build.load_dataset(store)
    private = build.private_commit(store, stored)
    index_bytes = (build.PUBLIC_REPOSITORY / build.INDEX_PATH).read_bytes()
    if index_bytes != build.dataset_index_bytes(stored, private_commit=private):
        raise TrendRunnerRefused("DATASET_REFUSED", "the public index is not the stored dataset's index")
    datasets = build.build_replay_datasets(build.frozen_rows(stored), build.load_build_evidence(store))
    if datasets.manifests() != stored.manifests:
        raise TrendRunnerRefused("DATASET_REFUSED", "the frozen inputs do not rebuild the stored manifests")
    holidays = datasets.shared.manifest["etf_market_holidays"]
    return FrozenVenueBars(
        {dataset.venue.venue_id: dataset.price_bars for dataset in datasets.venues},
        {dataset.venue.venue_id: dataset.manifest_sha256 for dataset in datasets.venues},
        private,
        sha256_hex(index_bytes),
        datasets.extended.futures_basis,
        datasets.extended.manifest_sha256,
        datasets.shared.funding_rates,
        datasets.shared.manifest_sha256,
        datasets.shared.etf_flows,
        None if holidays is None else tuple(date.fromisoformat(day) for day in holidays),
        stored.record["inputs"]["etf_flows"]["sha256"],
    )


# --- one run, and the plan -----------------------------------------------------------------------------------


def _counts(values: Sequence[str | None]) -> dict[str, int]:
    return dict(sorted(Counter(value for value in values if value is not None).items()))


def run_result(
    planned: PlannedRun,
    run: engine.EngineRun,
    *,
    plan_id: str,
    manifest: Mapping[str, Any],
    matched: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """One run's private result: its manifests, the engine's records, its counts and its §18 metrics."""

    fills = [record["fill"]["outcome"] if record["fill"] else None for record in run.records]
    return {
        "result_version": RESULT_VERSION,
        "plan_id": plan_id,
        "entry": planned.as_record(),
        "run_manifest": {
            **dict(manifest["run"]),
            "entry_id": planned.entry_id,
            "strategy": run.strategy.as_record(),
            "venue": planned.venue,
            "cost_rung": planned.rung,
            "window": run.window.as_record(),
        },
        "dataset_manifest": {
            **dict(manifest["dataset"]),
            "venue": planned.venue,
            "venue_manifest_sha256": manifest["dataset"]["venue_manifest_sha256"][planned.venue],
        },
        "label": planned.configuration.label,
        "matched_exposure": None if matched is None else dict(matched),
        "decision_counts": _counts([record["outcome"] for record in run.records]),
        "fill_counts": _counts(fills),
        "metrics": None if run.trading_start is None else metrics.span_metrics(run, run.trading_start, run.last_instant),
        "metrics_reason": NO_TRADING_START if run.trading_start is None else None,
        "run": run.as_record(),
    }


def planned_ledger(
    plan: Sequence[PlannedRun], identity: Mapping[str, Any], *, plan_id: str, ticket: str, code_commit: str
) -> tuple[dict[str, Any], bytes]:
    """The plan's manifest and its planned ledger file, written before any run (V8 §7)."""

    if not _ID.fullmatch(plan_id) or not _ID.fullmatch(ticket):
        raise TrendRunnerRefused("PLAN_REFUSED", "the plan id and ticket are plain names")
    entries = [planned.entry_id for planned in plan]
    if not plan or len(set(entries)) != len(entries):
        raise TrendRunnerRefused("PLAN_REFUSED", "a plan has distinct entries")
    if any(planned.completion_file < planned.result_file for planned in plan):
        # the publisher links a publication's names in sorted order: a run's result before its completion (review N1)
        raise TrendRunnerRefused("PLAN_REFUSED", "every run's result file is linked before its completion")
    manifest = {
        "run": {
            "runner_version": RUNNER_VERSION,
            "engine_version": engine.ENGINE_VERSION,
            "decision_owner_version": core.DECISION_OWNER_VERSION,
            "metrics_version": metrics.METRICS_VERSION,
            "code_commit": code_commit,
            "strategy_version": core.STRATEGY_VERSION,
            "rulebook": core.RULEBOOK_ID,
            "policy": core.POLICY_ID,
            "ticket": ticket,
            "plan_id": plan_id,
        },
        "dataset": dict(identity),
    }
    planned_bytes = canonical_json_bytes(
        {
            "ledger_version": LEDGER_VERSION,
            "plan_id": plan_id,
            "ticket": ticket,
            "evidence_class": EVIDENCE_CLASS,
            "written_before_any_result": True,
            "manifest": manifest,
            "entries": [planned.as_record() for planned in plan],
        }
    )
    return manifest, planned_bytes


def execute_plan(
    plan: Sequence[PlannedRun],
    frozen: FrozenVenueBars,
    *,
    plan_id: str,
    ticket: str,
    code_commit: str,
    progress: Callable[[str], None] = lambda line: None,
    persist: Callable[[Mapping[str, bytes]], None] = lambda written: None,
) -> tuple[bytes, dict[str, bytes], dict[str, Any]]:
    """Every planned run, in order: the planned ledger's bytes, the private files and the completions.

    When each run ends, ``persist`` receives its completion file, with its result file when it produced one, before
    the next run starts: V8 §7 completes an entry when its run ends, so an interrupted plan keeps every finished
    run (review F1, owner ruling 2026-12-02). A run that produced a result first has that result's digest record
    persisted on its own, so a result later left without its completion is recovered only if it holds exactly those
    bytes (review V1, owner ruling 2026-12-03). The closing summary, ``ledger_completed.json``, comes after the last.

    B3 takes ``min(ē, 1)``, ``ē`` the mean day-end exposure of the core's run on the same venue and rung over the
    core's span (§19), and is not run when ``ē`` is undefined, as when that core was refused (review F2).
    """

    manifest, planned_bytes = planned_ledger(plan, plan_identity(frozen, plan), plan_id=plan_id, ticket=ticket, code_commit=code_commit)
    planned_sha256 = sha256_hex(planned_bytes)
    files: dict[str, bytes] = {}
    completions: list[dict[str, Any]] = []
    # RBT-104: each add-on's state at every decision instant, from the rows every venue shares, evaluated once: A1's
    # from the basis, A2's from the funding rates, A3's from the ETF flows
    addon_states = {
        core.A1: engine.a1_states(frozen.futures_basis, DECISION_INSTANTS) if uses_basis(plan) else None,
        core.A2: engine.a2_states(frozen.funding_rates, DECISION_INSTANTS) if uses_funding(plan) else None,
        core.A3: (
            engine.a3_states(frozen.etf_flows, etf_fund_launches(frozen), etf_market_holidays(frozen), DECISION_INSTANTS)
            if uses_etf_flows(plan)
            else None
        ),
    }

    def states_of(planned: PlannedRun) -> Mapping[datetime, Any] | None:
        """The states of the add-on a configuration carries. A4's and A5's come from a run of the core alone on the
        same venue and rung, with the same parameters: the core's own decisions there (spec A4 and A5 section 3)."""

        configuration = planned.configuration
        if not configuration.addons:
            return None
        (addon,) = configuration.addons
        if addon not in (core.A4, core.A5):
            return addon_states[addon]
        baseline = engine.run_trend_backtest(
            frozen.bars[planned.venue],
            strategy=core.CORE_STRATEGY,
            cost_profile=cost_profile(planned.rung),
            parameters=configuration.parameters,
            window=DATA_WINDOW,
        )
        return engine.a4_states(baseline) if addon == core.A4 else engine.a5_states(baseline)

    def complete(planned: PlannedRun, status: str, reason: str | None, result: bytes | None = None) -> None:
        digest = None if result is None else sha256_hex(result)
        entry = {"entry_id": planned.entry_id, "status": status, "result_sha256": digest, "reason": reason}
        if digest is not None:  # review V1: the result's digest is published before the result
            committed = {planned.digest_file: digest_record(plan_id, planned_sha256, planned.entry_id, digest)}
            persist(committed)
            files.update(committed)
        written = {} if result is None else {planned.result_file: result}
        written[planned.completion_file] = canonical_json_bytes(
            {"ledger_version": LEDGER_VERSION, "plan_id": plan_id, "planned_sha256": planned_sha256, **entry}
        )
        persist(written)
        files.update(written)
        completions.append(entry)

    core_runs: dict[tuple[str, str, str], engine.EngineRun | None] = {}  # None: that core was refused
    for planned in plan:
        configuration = planned.configuration
        progress(f"run {planned.entry_id}")
        matched = None
        if configuration.kind != core.B3:
            strategy = configuration.strategy()
        else:
            key = (configuration.compared_to or "", planned.venue, planned.rung)
            if key not in core_runs:
                raise TrendRunnerRefused("PLAN_REFUSED", f"{planned.entry_id} comes after the run it is compared with")
            compared = core_runs[key]
            if compared is None:
                ebar = metrics._undefined(CORE_RUN_FAILED)
            elif compared.trading_start is None:
                ebar = metrics._undefined(NO_TRADING_START)
            else:
                ebar = metrics.mean_exposure(compared, compared.trading_start, compared.last_instant)
            if ebar.value is None:
                complete(planned, NOT_RUN_UNDEFINED_MEAN_EXPOSURE, ebar.reason)
                continue
            with localcontext(core.NUMERIC_CONTEXT):
                target = min(ebar.value, core.MAXIMUM_EXPOSURE)
            matched = {
                "compared_to": configuration.compared_to,
                "mean_exposure": ebar.as_record(),
                "target": canonical_decimal(target),
                "cap_applied": ebar.value > core.MAXIMUM_EXPOSURE,
            }
            strategy = core.Strategy(core.B3, target)
        if planned.venue not in frozen.bars:
            raise TrendRunnerRefused("DATASET_REFUSED", f"the dataset has no {planned.venue} series")
        try:
            run = engine.run_trend_backtest(
                frozen.bars[planned.venue],
                strategy=strategy,
                cost_profile=cost_profile(planned.rung),
                parameters=configuration.parameters,
                window=DATA_WINDOW,
                addon_states=states_of(planned),
            )
        except (engine.TrendEngineRefused, core.TrendCoreRefused) as error:
            complete(planned, FAILED, error.code)
            if configuration.kind == core.CORE:
                core_runs[(configuration.config_id, planned.venue, planned.rung)] = None
            continue
        if configuration.kind == core.CORE:
            core_runs[(configuration.config_id, planned.venue, planned.rung)] = run
        result = run_result(planned, run, plan_id=plan_id, manifest=manifest, matched=matched)
        if matched is not None:
            result["matched_exposure"]["realized_mean_exposure"] = (
                metrics.mean_exposure(run, run.trading_start, run.last_instant).as_record() if run.trading_start else None
            )
        complete(planned, COMPLETED, None, canonical_json_bytes(result))
    completed = {
        "ledger_version": LEDGER_VERSION,
        "plan_id": plan_id,
        "planned_sha256": planned_sha256,
        "entries": completions,
    }
    files[COMPLETED_FILE] = canonical_json_bytes(completed)
    files[MANIFEST_FILE] = canonical_json_bytes({"plan_id": plan_id, **manifest, "planned_sha256": planned_sha256})
    return planned_bytes, files, completed


def public_index(plan_id: str, ticket: str, planned_bytes: bytes, files: Mapping[str, bytes], completed: Mapping[str, Any], manifest: Mapping[str, Any]) -> bytes:
    """The value-free public index (V8 §7, §13): ids, purposes, statuses, digests, sizes and counts only."""

    planned = json.loads(planned_bytes)
    statuses = {entry["entry_id"]: entry for entry in completed["entries"]}
    entries = []
    for entry in planned["entries"]:
        done = statuses.get(entry["entry_id"])
        entries.append(
            {
                "entry_id": entry["entry_id"],
                "purpose": entry["purpose"],
                "label": entry["label"],
                "spec_sha256": entry["spec_sha256"],
                "status": INCOMPLETE if done is None else done["status"],
                "result_sha256": None if done is None else done["result_sha256"],
            }
        )
    every = {PLANNED_FILE: planned_bytes, **files}
    return canonical_json_bytes(
        {
            "index_version": INDEX_VERSION,
            "ticket": ticket,
            "plan_id": plan_id,
            "evidence_class": EVIDENCE_CLASS,
            "canonical_reference": CANONICAL_REFERENCE,
            "policy": core.POLICY_ID,
            "strategy_version": core.STRATEGY_VERSION,
            "evidence_status": DEVELOPMENT_EVIDENCE,
            "prohibited_uses": list(PROHIBITED_USES),
            "holdout": HOLDOUT_STATUS,
            "identity": {**dict(manifest["run"]), **dict(manifest["dataset"])},
            "entries": entries,
            "counts": {"entries": len(entries), **_counts([entry["status"] for entry in entries])},
            "files": {name: {"sha256": sha256_hex(data), "size": len(data)} for name, data in sorted(every.items())},
            "private_repository_commit": None,
        }
    )


def index_file(plan_id: str) -> str:
    return f"{plan_id}_index.json"


def plan_directory(store_root: Path, plan_id: str) -> Path:
    if not _ID.fullmatch(plan_id):
        raise TrendRunnerRefused("PLAN_REFUSED", "the plan id is a plain name")
    return Path(store_root) / PRIVATE_LAYOUT / plan_id


# --- the ledger -------------------------------------------------------------------------------------------------


def _file_bytes(path: Path, plan_id: str, what: str) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise TrendRunnerRefused("LEDGER_REFUSED", f"{plan_id}'s {what} is not a real file")
    return path.read_bytes()


def _ledger_file(path: Path, plan_id: str, what: str) -> dict[str, Any]:
    return json.loads(_file_bytes(path, plan_id, what))


def _check_completion(directory: Path, identifier: str, record: Mapping[str, Any]) -> None:
    """A completion's status, digest, reason and result agree (review N2, owner ruling 2026-12-02).

    ``COMPLETED`` names its result's digest and no reason, and that result file holds exactly those bytes;
    ``FAILED`` and ``NOT_RUN_UNDEFINED_MEAN_EXPOSURE`` give a reason, no digest and leave no result file.
    """

    status, digest, reason = record.get("status"), record.get("result_sha256"), record.get("reason")
    result = directory / result_file(identifier)
    present = result.exists() or result.is_symlink()
    if status == COMPLETED:
        if not (isinstance(digest, str) and _SHA256.fullmatch(digest)) or reason is not None:
            raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name}'s completion of {identifier} does not agree with its status {status}")
        if not present:
            raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name}'s completion of {identifier} names a result that does not exist")
        if sha256_hex(_file_bytes(result, directory.name, f"result of {identifier}")) != digest:
            raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name}'s result of {identifier} is not the one its completion names")
        return
    if digest is not None or not (isinstance(reason, str) and reason):
        raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name}'s completion of {identifier} does not agree with its status {status}")
    if present:
        raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name}'s {status} entry {identifier} has a result file")


def _as_json(value: Any) -> Any:
    return json.loads(canonical_json_bytes(value))


def _is_strategy_record(record: Mapping[str, Any]) -> bool:
    """Whether a strategy record is one the decision owner writes (review T1): exactly a kind and a target, a target
    only for B3, and B3's a canonical decimal in ``[0, 1]``. B3's target is computed from its core's run, so only its
    form is checked here."""

    if "addons" in record:  # RBT-104: a core carrying one add-on, named as the decision owner names it
        return set(record) == {"kind", "constant_target", "addons"} and any(
            record == _as_json(core.Strategy(core.CORE, addons=(addon,)).as_record()) for addon in core.ADDONS
        )
    if set(record) != {"kind", "constant_target"}:
        return False
    target = record["constant_target"]
    if record["kind"] != core.B3:
        return target is None
    if not isinstance(target, str):
        return False
    try:
        with localcontext(core.NUMERIC_CONTEXT):
            return _as_json(core.Strategy(core.B3, Decimal(target)).as_record()) == record
    except (ArithmeticError, ValueError, core.TrendCoreRefused):
        return False


def _is_planned_result(result: Any, entry: Mapping[str, Any], manifest: Mapping[str, Any], plan_id: str) -> bool:
    """Whether a result is this plan's result of this entry, by its structure and provenance (review R1, owner
    ruling 2026-12-02): exactly a result's fields; its run manifest the planned run identity with this entry's id,
    venue, rung, window and strategy kind; its dataset manifest the planned dataset identity on this venue; and its
    engine record that run's, in every field the plan fixes before the run: the engine and decision-owner versions,
    venue, strategy, parameters, cost profile, window and starting NAV (review T1, owner ruling 2026-12-03), and
    every other field the plan or the window fixes, with the field names of every fixed-shape record it holds
    (review U1, owner ruling 2026-12-03), with each record's sub-rules the planned ladder's and each nested fill its
    record's (review V1). Its values, the run's outputs, are not checked, nor whether they agree with each other:
    only a rerun can do that (``verify``).

    Since review V1 (owner ruling 2026-12-03), a recovered result's proof is its digest, published before it (see
    :func:`_recovered`); these checks remain as a sanity layer and are not claimed complete."""

    if not isinstance(result, dict) or set(result) != RESULT_FIELDS:
        return False
    if result["result_version"] != RESULT_VERSION or result["plan_id"] != plan_id or result["entry"] != entry:
        return False
    venue, rung, spec = entry["venue"], entry["rung"], entry["spec"]
    window = _as_json(DATA_WINDOW.as_record())
    expected = {**manifest["run"], "entry_id": entry["entry_id"], "venue": venue, "cost_rung": rung, "window": window}
    run_manifest = result["run_manifest"]
    if not isinstance(run_manifest, dict) or set(run_manifest) != {*expected, "strategy"}:
        return False
    strategy = run_manifest["strategy"]
    if any(run_manifest[key] != value for key, value in expected.items()) or not isinstance(strategy, dict) or strategy.get("kind") != spec["kind"]:
        return False
    addons = [addon["addon"] for addon in spec.get("addons", [])]  # RBT-104: the add-ons the entry's spec binds
    if strategy.get("addons", []) != addons:
        return False
    dataset = manifest["dataset"]
    if result["dataset_manifest"] != {**dataset, "venue": venue, "venue_manifest_sha256": dataset["venue_manifest_sha256"].get(venue)}:
        return False
    with localcontext(core.NUMERIC_CONTEXT):
        costs = _as_json(cost_profile(rung).as_record())
        starting_nav = canonical_decimal(engine.STARTING_NAV)
    if not _is_strategy_record(strategy):
        return False
    run, versions = result["run"], manifest["run"]
    if (
        not isinstance(run, dict)
        or set(run) != RUN_RECORD_FIELDS
        # every field the plan fixes before the run (review T1, owner ruling 2026-12-03); the rest are its outputs
        or (run["engine_version"], run["decision_owner_version"], run["starting_nav"])
        != (versions["engine_version"], versions["decision_owner_version"], starting_nav)
        or (run["venue"], run["strategy"], run["parameters"], run["cost_profile"], run["window"]) != (venue, strategy, spec["parameters"], costs, window)
        or not _is_engine_record(run, spec["parameters"]["ladder"], addons)
    ):
        return False
    matched, metrics_record, reason = result["matched_exposure"], result["metrics"], result["metrics_reason"]
    return (
        result["label"] == entry["label"]
        and (_is_matched_record(matched, spec["compared_to"]) if spec["kind"] == core.B3 else matched is None)
        and isinstance(result["decision_counts"], dict)
        and isinstance(result["fill_counts"], dict)
        and (
            (_is_metrics_record(metrics_record, versions["metrics_version"]) and reason is None)
            or (metrics_record is None and reason == NO_TRADING_START)
        )
    )


def _has_fields(record: Any, fields: frozenset[str]) -> bool:
    return isinstance(record, dict) and set(record) == fields


def _all_have_fields(records: Any, fields: frozenset[str]) -> bool:
    return isinstance(records, list) and all(_has_fields(record, fields) for record in records)


def _is_engine_record(run: Mapping[str, Any], ladder: Sequence[int], addons: Sequence[str] = ()) -> bool:
    """Review U1 (owner ruling 2026-12-03): the engine record's fields the window fixes, its first and last decision
    instants and one record and one day end at each decision instant with the day it closes, and the field names of
    its records, sub-rules, fills, day ends and final state. Review V1: a record's sub-rules are one per planned
    ladder rung, in ladder order, each naming that rung's lookback, and its fill names its own decision instant.
    RBT-104: a run of a core carrying an add-on has that add-on's field in every record, null or with its state's
    field names. Their values are its outputs, not checked here."""

    records, day_ends = run["records"], run["day_ends"]
    if (run["first_instant"], run["last_instant"]) != (DECISION_DAYS[0][0], DECISION_DAYS[-1][0]):
        return False
    carried = [ADDON_SPECS[addon] for addon in addons]
    fields = DECISION_RECORD_FIELDS | {addon.record_field for addon in carried}
    if not _all_have_fields(records, fields) or not _all_have_fields(day_ends, DAY_END_FIELDS):
        return False
    for addon in carried:
        if not all(record[addon.record_field] is None or _has_fields(record[addon.record_field], addon.state_fields) for record in records):
            return False
    if [(record["instant"], record["day"]) for record in records] != list(DECISION_DAYS):
        return False
    if [(point["instant"], point["day"]) for point in day_ends] != list(DECISION_DAYS):
        return False
    for record in records:
        rules, fill = record["sub_rules"], record["fill"]
        if not (rules is None or _is_sub_rule_list(rules, ladder)):
            return False
        if not (fill is None or _is_record_fill(fill, record["instant"])):
            return False
    return _all_have_fields(run["fills"], FILL_FIELDS) and _has_fields(run["final"], FINAL_FIELDS)


def _is_sub_rule_list(rules: Any, ladder: Sequence[int]) -> bool:
    """Review V1: one sub-rule per planned ladder rung, in ladder order, each naming that rung's lookback, as the
    decision owner builds them."""

    if not _all_have_fields(rules, SUB_RULE_FIELDS):
        return False
    lookbacks = [rule["lookback"] for rule in rules]
    return all(type(lookback) is int for lookback in lookbacks) and lookbacks == list(ladder)


def _is_record_fill(fill: Any, instant: str) -> bool:
    """Review V1: a record's fill, filled, lapsed or left at the window's end, names that record's decision instant,
    where its order was decided."""

    shaped = _has_fields(fill, FILL_FIELDS) or _has_fields(fill, WINDOW_END_FILL_FIELDS)
    return shaped and fill["decision_instant"] == instant


def _is_metrics_record(record: Any, metrics_version: str) -> bool:
    """Review U1: a metrics record's version, which the plan fixes, and its last instant, the window's end instant
    through which every span is measured; and the field names of its metrics, trades, episodes and years."""

    if not _has_fields(record, METRICS_FIELDS):
        return False
    if (record["metrics_version"], record["last_instant"]) != (metrics_version, DECISION_DAYS[-1][0]):
        return False
    named = record["metrics"]
    if not _has_fields(named, METRIC_NAMES) or not all(_has_fields(metric, METRIC_FIELDS) for metric in named.values()):
        return False
    if not _has_fields(record["trades"], TRADES_FIELDS) or not _all_have_fields(record["episodes"], EPISODE_FIELDS):
        return False
    years = record["per_year"]
    return (
        _all_have_fields(years, YEAR_FIELDS)
        and all(_has_fields(year[name], METRIC_FIELDS) for year in years for name in YEAR_METRICS)
        and isinstance(record["holding_hours"], list)
    )


def _is_matched_record(record: Any, compared_to: str | None) -> bool:
    """Review U1: B3's match names the core its entry is compared with, and has a match's field names. Its mean
    exposure and target come from that core's run, so only their form is checked."""

    if not _has_fields(record, MATCHED_FIELDS) or record["compared_to"] != compared_to:
        return False
    realized = record["realized_mean_exposure"]
    return _has_fields(record["mean_exposure"], METRIC_FIELDS) and (realized is None or _has_fields(realized, METRIC_FIELDS))


def _recovered(directory: Path, entry: Mapping[str, Any], manifest: Mapping[str, Any], path: Path, committed: str | None) -> dict[str, Any]:
    """The completion of a run whose result was published but whose completion never was (review N1, owner ruling
    2026-12-02).

    A run's result is linked before its completion, so an abrupt exit between the two links leaves the result
    alone. The run ended and produced it, so the entry is ``COMPLETED`` from that result. The run published the
    result's digest record before the result (review V1, owner ruling 2026-12-03), so the result must hold exactly
    the bytes that record names, as a completion's result must hold the bytes its completion names. It must also be
    this plan's result of this entry by its structure and provenance (review R1), a sanity layer since V1, and its
    digest is the entry's. Anything else left there refuses the ledger.
    """

    identifier = entry["entry_id"]
    data = _file_bytes(path, directory.name, f"result of {identifier}")
    if committed is None:
        raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name}'s result of {identifier}, left without its completion, has no digest record published before it")
    if sha256_hex(data) != committed:
        raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name}'s result of {identifier}, left without its completion, is not the result its digest record names")
    try:
        result = json.loads(data)
    except ValueError:  # an emptied or partial file, or not UTF-8
        result = None
    if not _is_planned_result(result, entry, manifest, directory.name):
        raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name}'s result of {identifier}, left without its completion, is not that entry's result")
    return {"entry_id": identifier, "status": COMPLETED, "result_sha256": sha256_hex(data), "reason": None}


def _committed_digest(directory: Path, identifier: str, planned_sha256: str) -> str | None:
    """The digest a run published before its result (review V1, owner ruling 2026-12-03), or ``None`` when it
    published none. A digest record is exactly the bytes the runner writes, binding its plan's planned file and its
    entry, or it refuses the ledger."""

    path = directory / digest_file(identifier)
    if not (path.exists() or path.is_symlink()):
        return None
    data = _file_bytes(path, directory.name, f"digest record of {identifier}")
    try:
        record = json.loads(data)
    except ValueError:  # an emptied or partial file, or not UTF-8
        record = None
    digest = record.get("result_sha256") if isinstance(record, dict) else None
    if not (isinstance(digest, str) and _SHA256.fullmatch(digest)) or data != digest_record(directory.name, planned_sha256, identifier, digest):
        raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name}'s digest record of {identifier} does not bind its planned file and entry")
    return digest


def _plan_entries(directory: Path) -> tuple[list[dict[str, Any]], bool]:
    """One plan's ledger entries, with their statuses, and whether its closing summary was written.

    An entry is completed by its own completion file, written when its run ended (review F1), which must bind its
    plan's planned file and agree with its result (review N2). An entry whose result was published without its
    completion is completed from that result and marked ``recovered`` (review N1), when it holds exactly the bytes
    its digest record, published before it, names (review V1). Every result has its digest record, naming the digest
    its completion names; an entry without a result has none. A plan's closing summary, when present, must agree with
    the completions and complete every entry. A completion, a digest record or a result naming no planned entry
    refuses.
    """

    entries: list[dict[str, Any]] = []
    if directory.is_symlink() or not directory.is_dir():
        raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name} is not a real plan directory")
    planned_path, completed_path = directory / PLANNED_FILE, directory / COMPLETED_FILE
    if planned_path.is_symlink() or not planned_path.is_file():
        raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name} has no planned ledger file")
    planned_bytes = planned_path.read_bytes()
    planned = json.loads(planned_bytes)
    if planned.get("ledger_version") != LEDGER_VERSION or planned.get("plan_id") != directory.name:
        raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name}'s planned file is not this ledger's")
    planned_sha256 = sha256_hex(planned_bytes)
    identifiers = [entry["entry_id"] for entry in planned["entries"]]
    done: dict[str, dict[str, Any]] = {}
    recovered: dict[str, dict[str, Any]] = {}
    for entry in planned["entries"]:
        identifier = entry["entry_id"]
        path, result = directory / completion_file(identifier), directory / result_file(identifier)
        committed = _committed_digest(directory, identifier, planned_sha256)
        if not (path.exists() or path.is_symlink()):
            if result.exists() or result.is_symlink():
                recovered[identifier] = _recovered(directory, entry, planned["manifest"], result, committed)
            continue  # otherwise not completed: its run never ended, or ended before its result was published
        record = _ledger_file(path, directory.name, f"completion of {identifier}")
        if (
            record.get("ledger_version") != LEDGER_VERSION
            or record.get("plan_id") != directory.name
            or record.get("planned_sha256") != planned_sha256
            or record.get("entry_id") != identifier
        ):
            raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name}'s completion of {identifier} does not bind its planned file")
        if record.get("status") not in STATUSES:
            raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name}'s completion of {identifier} has no ledger status")
        _check_completion(directory, identifier, record)
        if record["status"] == COMPLETED and committed != record["result_sha256"]:  # review V1
            raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name}'s completion of {identifier} does not name the digest its digest record names")
        if record["status"] != COMPLETED and committed is not None:
            raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name}'s {record['status']} entry {identifier} has a digest record")
        done[identifier] = {key: record.get(key) for key in ("entry_id", "status", "result_sha256", "reason")}
    summarized = completed_path.exists() or completed_path.is_symlink()
    if summarized:
        completed = _ledger_file(completed_path, directory.name, "completion")
        if completed.get("planned_sha256") != planned_sha256 or completed.get("plan_id") != directory.name:
            raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name}'s completion does not bind its planned file")
        if [entry.get("entry_id") for entry in completed["entries"]] != identifiers:
            raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name}'s completion does not complete exactly its entries")
        if completed["entries"] != [done.get(identifier) for identifier in identifiers]:
            raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name}'s summary does not agree with its per-run completions")
    expected = {completion_file(identifier) for identifier in identifiers}
    stray = sorted(path.name for path in directory.iterdir() if path.name.startswith(COMPLETION_PREFIX) and path.name not in expected)
    if stray:
        raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name} completes no planned entry with {stray[0]}")
    digests = {digest_file(identifier) for identifier in identifiers}
    stray = sorted(path.name for path in directory.iterdir() if path.name.startswith(DIGEST_PREFIX) and path.name not in digests)
    if stray:
        raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name} holds a digest record of no planned entry, {stray[0]}")
    results = {result_file(identifier) for identifier in identifiers}
    stray = sorted(path.name for path in directory.iterdir() if path.name.endswith(result_file("")) and path.name not in results)
    if stray:
        raise TrendRunnerRefused("LEDGER_REFUSED", f"{directory.name} holds a result of no planned entry, {stray[0]}")
    for entry in planned["entries"]:
        completion = done.get(entry["entry_id"]) or recovered.get(entry["entry_id"])
        entries.append(
            {
                **entry,
                "plan_id": directory.name,
                "ledger_id": f"{directory.name}/{entry['entry_id']}",
                "status": INCOMPLETE if completion is None else completion["status"],
                "result_sha256": None if completion is None else completion["result_sha256"],
                "recovered": entry["entry_id"] in recovered,
            }
        )
    return entries, summarized


def read_ledger(store_root: Path) -> list[dict[str, Any]]:
    """Every ledger entry of every plan, with its status (see :func:`_plan_entries`)."""

    root = Path(store_root) / PRIVATE_LAYOUT
    entries: list[dict[str, Any]] = []
    if not root.exists():
        return entries
    for directory in sorted(path for path in root.iterdir()):
        entries.extend(_plan_entries(directory)[0])
    return entries


def trial_count(entries: Sequence[Mapping[str, Any]]) -> int:
    """V8 §7's ``N``: distinct configurations with a produced result; benchmarks are not trials, and one
    configuration on several venues and rungs counts once."""

    return len({entry["spec_sha256"] for entry in entries if entry["purpose"] != BENCHMARK_PURPOSE and entry["status"] == COMPLETED})


# --- the development report (RBT-103, policy V8 §8 and §10) ----------------------------------------------------

REPORT_VERSION = "SWING_V2_0_DEVELOPMENT_REPORT_V1"
REPORT_INDEX_VERSION = "SWING_V2_0_REPORT_INDEX_V1"
REPORT_LAYOUT = Path("research_backtest_v2") / "reports"
REPORT_FILE = "development_report.json"
GO = "GO"
NO_GO = "NO_GO"
GO_NO_GO_CRITERION = "the core has a higher Calmar than B2 on all three venues at base, each over the core's span (policy V8 section 10)"
GATE_NOT_VALIDATION = "a development gate: passing it is not evidence that the strategy works (policy V8 section 10)"
SELECTION = "SENSITIVITY_ONLY_NOT_SELECTION: no value is selected from the sensitivity runs, and no variant replaces the core (policy V8 section 8)"
NO_RESULT = "NO_RESULT"
CALMAR_UNDEFINED = "CALMAR_UNDEFINED"
NOT_HIGHER = "NOT_HIGHER"
TRADES_METRIC = "number_of_trades"  # §18's number of trades: the closed episodes
SNAPSHOT_FIELDS = ("ledger_id", "plan_id", "entry_id", "config_id", "purpose", "spec_sha256", "venue", "rung", "status", "result_sha256")


@dataclass(frozen=True)
class StoredDayEnds:
    """A run's day-end series, rebuilt from its stored result: what :mod:`trend_metrics`' span functions read of a
    run, its first decision instant and its day ends, located by the engine's own :meth:`EngineRun.day_end_at`."""

    first_instant: datetime
    day_ends: tuple[engine.DayEnd, ...]

    day_end_at = engine.EngineRun.day_end_at


def _decimal(text: str | None) -> Decimal | None:
    return None if text is None else Decimal(text)


def stored_day_ends(result: Mapping[str, Any]) -> StoredDayEnds:
    """The day ends of a stored result, each rebuilt exactly: it must render back to its stored record."""

    run = result["run"]
    points = []
    for record in run["day_ends"]:
        point = engine.DayEnd(
            datetime.fromisoformat(record["instant"]),
            date.fromisoformat(record["day"]),
            record["complete"],
            Decimal(record["cash"]),
            Decimal(record["quantity"]),
            _decimal(record["close"]),
            Decimal(record["nav"]),
            _decimal(record["exposure"]),
            Decimal(record["carry"]),
        )
        if point.as_record() != record:
            raise TrendRunnerRefused("REPORT_REFUSED", f"a day end of {result['entry']['entry_id']} is not rebuilt exactly from its record")
        points.append(point)
    return StoredDayEnds(datetime.fromisoformat(run["first_instant"]), tuple(points))


def report_directory(store_root: Path, plan_id: str) -> Path:
    """A plan's report directory, beside the plans, never inside one: ``verify`` refuses any file it did not write."""

    if not _ID.fullmatch(plan_id):
        raise TrendRunnerRefused("PLAN_REFUSED", "the plan id is a plain name")
    return Path(store_root) / REPORT_LAYOUT / plan_id


def report_index_file(plan_id: str) -> str:
    return f"{plan_id}_report_index.json"


def _stored_result(directory: Path, entry: Mapping[str, Any]) -> dict[str, Any]:
    """A completed entry's result, which must hold exactly the bytes its ledger names."""

    data = _file_bytes(directory / result_file(entry["entry_id"]), directory.name, f"result of {entry['entry_id']}")
    if sha256_hex(data) != entry["result_sha256"]:
        raise TrendRunnerRefused("REPORT_REFUSED", f"{directory.name}'s result of {entry['entry_id']} is not the result its ledger names")
    return json.loads(data)


def _span(result: Mapping[str, Any]) -> tuple[datetime, datetime] | None:
    measured = result["metrics"]
    if measured is None:
        return None
    return datetime.fromisoformat(measured["first_instant"]), datetime.fromisoformat(measured["last_instant"])


def _daily_sharpe(result: Mapping[str, Any]) -> str | None:
    return None if result["metrics"] is None else result["metrics"]["metrics"]["daily_sharpe"]["value"]


def ledger_snapshot(entries: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The ledger entries a report reads, as it read them (owner ruling on RBT-103's review, F1)."""

    return [{field: entry[field] for field in SNAPSHOT_FIELDS} for entry in entries]


def _finished_ledger(store_root: Path) -> list[dict[str, Any]]:
    """The ledger a report reads: every plan in it, each finished (owner ruling on RBT-103's re-review, N1). While any
    plan is unfinished, no report is made, so every entry a report reads has ended."""

    entries: list[dict[str, Any]] = []
    for directory in sorted(path for path in (Path(store_root) / PRIVATE_LAYOUT).iterdir()):
        found, summarized = _plan_entries(directory)
        if not summarized:
            raise TrendRunnerRefused("REPORT_REFUSED", f"plan {directory.name} in the ledger is unfinished, so no report is made until it ends")
        entries.extend(found)
    return entries


def _held_snapshot(store_root: Path, snapshot: Any) -> list[dict[str, Any]]:
    """A report's ledger snapshot, still held by the ledger (review F1): ``verify-report`` rebuilds a report from the
    entries it read, never from plans added later. Each snapshot plan is read again and must be finished, and its
    entries must be exactly the snapshot's (a plan's entries are all written before its first run). A report reads
    finished plans only (review N1), so each entry must match the ledger exactly: its identity, its status and its
    result digest. A plan missing from the snapshot is taken as added after the report; only the public repository's
    commit order shows it (a named limitation)."""

    def refuse(reason: str) -> NoReturn:
        raise TrendRunnerRefused("REPORT_REFUSED", f"the report's ledger snapshot {reason}")

    if not isinstance(snapshot, list) or not all(isinstance(record, dict) and set(record) == set(SNAPSHOT_FIELDS) for record in snapshot):
        refuse("is not a list of ledger entries")
    if not all(isinstance(record["plan_id"], str) and _ID.fullmatch(record["plan_id"]) for record in snapshot):  # review N2
        refuse("names a plan that is not a plain name")
    plans = list(dict.fromkeys(record["plan_id"] for record in snapshot))
    current: list[dict[str, Any]] = []
    for plan in plans:
        found, summarized = _plan_entries(plan_directory(store_root, plan))
        if not summarized:  # review N1: a report reads finished plans only
            refuse(f"holds plan {plan}, which is unfinished")
        current.extend(found)
    if plans != sorted(plans) or [record["ledger_id"] for record in snapshot] != [entry["ledger_id"] for entry in current]:
        refuse("is not the entries of its plans, in the ledger's order")
    fixed = tuple(field for field in SNAPSHOT_FIELDS if field not in ("status", "result_sha256"))
    for record, entry in zip(snapshot, current, strict=True):
        if any(record[field] != entry[field] for field in fixed):
            refuse(f"names {record['ledger_id']} differently from the ledger")
        if (record["status"], record["result_sha256"]) != (entry["status"], entry["result_sha256"]):  # review N1
            refuse(f"read {record['ledger_id']} as {record['status']}, and the ledger holds it otherwise")
    return [dict(record) for record in snapshot]


def _trial_sharpes(store_root: Path, ledger: Sequence[Mapping[str, Any]]) -> tuple[list[str], dict[tuple[str, str], str | None]]:
    """The ledger's trials (V8 §7: distinct configurations with a produced result, benchmarks left out) and each
    one's daily Sharpe ratio on each venue at ``base``. One configuration has one result per venue at ``base``; two
    results of it there that disagree refuse."""

    trials = sorted({entry["spec_sha256"] for entry in ledger if entry["purpose"] != BENCHMARK_PURPOSE and entry["status"] == COMPLETED})
    sharpes: dict[tuple[str, str], str | None] = {}
    for entry in ledger:
        if entry["purpose"] == BENCHMARK_PURPOSE or entry["status"] != COMPLETED or entry["rung"] != BASE_PROFILE:
            continue
        value = _daily_sharpe(_stored_result(plan_directory(store_root, entry["plan_id"]), entry))
        key = (entry["spec_sha256"], entry["venue"])
        if key in sharpes and sharpes[key] != value:
            raise TrendRunnerRefused("REPORT_REFUSED", f"the ledger holds two results of {entry['config_id']} on {entry['venue']} at base that disagree")
        sharpes[key] = value
    return trials, sharpes


def _report_run(entry: Mapping[str, Any], reason: str | None, result: Mapping[str, Any] | None) -> dict[str, Any]:
    """One run in the report: its ledger entry and status, and, with a result, its counts, its §18 metrics with
    their per-year results (stored as the run wrote them) and its half-year results (V8 §8)."""

    record: dict[str, Any] = {key: entry[key] for key in ("entry_id", "config_id", "purpose", "label", "venue", "rung", "spec_sha256")}
    record.update(status=entry["status"], reason=reason, recovered=entry["recovered"], result_sha256=entry["result_sha256"])
    if result is None:
        empty = ("trading_start", "decision_records", "decision_counts", "fill_counts", "incomplete_days", "lapsed_orders")
        record.update(dict.fromkeys(empty), matched_exposure=None, metrics=None, metrics_reason=None, half_years=None)
        return record
    span = _span(result)
    record.update(
        trading_start=result["run"]["trading_start"],
        decision_records=len(result["run"]["records"]),
        decision_counts=result["decision_counts"],
        fill_counts=result["fill_counts"],
        incomplete_days=result["decision_counts"].get(core.NO_DECISION_INCOMPLETE_DAY, 0),
        lapsed_orders=result["fill_counts"].get(engine.LAPSED_NO_BAR, 0),
        matched_exposure=result["matched_exposure"],
        metrics=result["metrics"],
        metrics_reason=result["metrics_reason"],
        half_years=None if span is None else metrics.half_year_records(stored_day_ends(result), *span),
    )
    return record


def _deflated_sharpe(entry: Mapping[str, Any], result: Mapping[str, Any] | None, trials: Sequence[str], sharpes: Mapping[tuple[str, str], str | None]) -> dict[str, Any]:
    """V8 §7's DSR of one trial on its venue at ``base``, deflated by every trial of the ledger on that venue."""

    record = {"entry_id": entry["entry_id"], "config_id": entry["config_id"], "venue": entry["venue"], "status": entry["status"]}
    if result is None:
        return {**record, "dsr": None, "reason": NO_RESULT}
    span = _span(result)
    returns = [] if span is None else metrics.daily_returns(metrics.span_points(stored_day_ends(result), *span))
    trial_sharpes = [_decimal(sharpes.get((trial, entry["venue"]))) for trial in trials]
    dsr = metrics.deflated_sharpe_ratio(returns, trial_sharpes)
    if span is not None and dsr["sharpe"] != result["metrics"]["metrics"]["daily_sharpe"]:
        raise TrendRunnerRefused("REPORT_REFUSED", f"{entry['entry_id']}'s daily returns do not give its stored daily Sharpe ratio")
    return {**record, "dsr": dsr, "reason": None}


def _dispersion(plan: Sequence[PlannedRun], results: Mapping[str, Mapping[str, Any] | None]) -> list[dict[str, Any]]:
    """V8 §8's cross-venue dispersion: for each configuration and rung planned on every venue, the range of each
    §18 metric, the number of trades and each per-year result across the venues, each venue over its own span.
    Holding time, a distribution, gives each venue's shortest, median, mean and longest closed-episode duration with
    its count, and the range of each across the venues (owner ruling on RBT-103's review, F2)."""

    found: list[dict[str, Any]] = []
    planned = {(run.configuration.config_id, run.venue, run.rung) for run in plan}
    seen: set[tuple[str, str]] = set()
    for run in plan:
        key = (run.configuration.config_id, run.rung)
        if key in seen or not all((key[0], venue, key[1]) in planned for venue in VENUE_IDS):
            continue
        seen.add(key)
        measured = [
            (results.get(f"{key[0]}.{venue}.{key[1]}") or {}).get("metrics") for venue in VENUE_IDS
        ]
        ranges = {name: metrics.cross_venue_range([None if m is None else m["metrics"][name] for m in measured]) for name in sorted(METRIC_NAMES)}
        ranges[TRADES_METRIC] = metrics.cross_venue_range([None if m is None else {"value": str(m["trades"]["closed"])} for m in measured])
        holding = [None if m is None else metrics.holding_time_summary(m["holding_hours"]) for m in measured]
        holding_time = {
            "per_venue": [{"venue": venue, "summary": summary} for venue, summary in zip(VENUE_IDS, holding, strict=True)],
            "ranges": {
                name: metrics.cross_venue_range([None if summary is None else summary[name] for summary in holding])
                for name in metrics.HOLDING_TIME_STATISTICS
            },
        }
        years = sorted({year["year"] for m in measured if m is not None for year in m["per_year"]})
        per_year = []
        for year in years:
            records = [None if m is None else next((y for y in m["per_year"] if y["year"] == year), None) for m in measured]
            per_year.append(
                {"year": year, **{name: metrics.cross_venue_range([None if y is None else y[name] for y in records]) for name in YEAR_METRICS}}
            )
        found.append(
            {"config_id": key[0], "rung": key[1], "venues": list(VENUE_IDS), "metrics": ranges, "holding_time": holding_time, "per_year": per_year}
        )
    return found


def go_no_go(results: Mapping[str, Mapping[str, Any] | None]) -> dict[str, Any]:
    """Policy V8 §10 applied to the core: a ``GO`` only if its Calmar is higher than B2's on all three venues at
    ``base``, each over the core's span. A tie, an undefined Calmar or a missing result is not higher."""

    venues = []
    with localcontext(core.NUMERIC_CONTEXT):
        for venue in VENUE_IDS:
            core_result = results.get(f"{CORE_CONFIGURATION.config_id}.{venue}.{BASE_PROFILE}")
            b2_result = results.get(f"B2.{venue}.{BASE_PROFILE}")
            record: dict[str, Any] = {"venue": venue, "core_calmar": None, "b2_calmar": None, "higher": False, "reason": None}
            if not core_result or not b2_result or core_result["metrics"] is None or b2_result["metrics"] is None:
                venues.append({**record, "reason": NO_RESULT})
                continue
            if _span(core_result) != _span(b2_result):
                raise TrendRunnerRefused("REPORT_REFUSED", f"B2 on {venue} at base is not measured over the core's span")
            ours, theirs = core_result["metrics"]["metrics"]["calmar"], b2_result["metrics"]["metrics"]["calmar"]
            record.update(core_calmar=ours, b2_calmar=theirs)
            if ours["value"] is None or theirs["value"] is None:
                record["reason"] = CALMAR_UNDEFINED
            elif Decimal(ours["value"]) > Decimal(theirs["value"]):
                record["higher"] = True
            else:
                record["reason"] = NOT_HIGHER
            venues.append(record)
    return {
        "criterion": GO_NO_GO_CRITERION,
        "rung": BASE_PROFILE,
        "venues": venues,
        "verdict": GO if all(record["higher"] for record in venues) else NO_GO,
        "gate": GATE_NOT_VALIDATION,
    }


def development_report(
    store_root: Path, plan_id: str, *, ticket: str, code_commit: str, snapshot: Sequence[Mapping[str, Any]] | None = None
) -> tuple[bytes, bytes]:
    """RBT-103's private development report of one finished plan (V8 §8) and its value-free public index.

    The plan must be V8 §8's development plan and finished: its ledger accepted by the reader, with its closing
    summary. Each result must hold exactly the bytes its ledger names. The report carries every run's §18 metrics
    with their counts and per-year results, its half-year results, its decision-record, incomplete-day and
    lapsed-order counts; the DSR of each trial on each venue at ``base``, deflated by every trial in the ledger
    (V8 §7); the cross-venue dispersion; and the core's go/no-go (V8 §10). It reads no dataset and runs nothing.

    The report carries the ledger entries it read (review F1). Without ``snapshot`` it reads the ledger as it now
    is, and refuses while any plan in it is unfinished (review N1); ``verify-report`` passes the stored report's
    snapshot, so a plan added later never changes a report.
    """

    directory = plan_directory(store_root, plan_id)
    entries, summarized = _plan_entries(directory)
    if not summarized:
        raise TrendRunnerRefused("REPORT_REFUSED", f"plan {plan_id} is unfinished: it has no closing summary, so it is not reported")
    plan = development_plan()
    planned_bytes = (directory / PLANNED_FILE).read_bytes()
    planned = json.loads(planned_bytes)
    if planned["entries"] != _as_json([run.as_record() for run in plan]):
        raise TrendRunnerRefused("REPORT_REFUSED", f"plan {plan_id} is not the development plan, so it is not reported")
    results: dict[str, dict[str, Any] | None] = {}
    runs = []
    for entry in entries:
        identifier = entry["entry_id"]
        result = _stored_result(directory, entry) if entry["status"] == COMPLETED else None
        reason = _ledger_file(directory / completion_file(identifier), plan_id, f"completion of {identifier}")["reason"]
        results[identifier] = result
        runs.append(_report_run(entry, reason, result))
    ledger = ledger_snapshot(_finished_ledger(store_root)) if snapshot is None else _held_snapshot(store_root, snapshot)
    if not any(record["plan_id"] == plan_id for record in ledger):
        raise TrendRunnerRefused("REPORT_REFUSED", f"the report's ledger snapshot does not hold plan {plan_id}")
    trials, sharpes = _trial_sharpes(store_root, ledger)
    deflated = [
        _deflated_sharpe(entry, results[entry["entry_id"]], trials, sharpes)
        for entry in entries
        if entry["purpose"] != BENCHMARK_PURPOSE and entry["rung"] == BASE_PROFILE
    ]
    report = {
        "report_version": REPORT_VERSION,
        "ticket": ticket,
        "plan_id": plan_id,
        "code_commit": code_commit,
        "planned_sha256": sha256_hex(planned_bytes),
        "identity": planned["manifest"],
        "evidence_class": EVIDENCE_CLASS,
        "canonical_reference": CANONICAL_REFERENCE,
        "policy": core.POLICY_ID,
        "strategy_version": core.STRATEGY_VERSION,
        "evidence_status": DEVELOPMENT_EVIDENCE,
        "prohibited_uses": list(PROHIBITED_USES),
        "holdout": HOLDOUT_STATUS,
        "selection": SELECTION,
        "ledger": {"plans": sorted({entry["plan_id"] for entry in ledger}), "entries": ledger, "trial_count": trial_count(ledger)},
        "counts": {"runs": len(runs), **_counts([run["status"] for run in runs])},
        "runs": runs,
        "deflated_sharpe_ratio": deflated,
        "dispersion": _dispersion(plan, results),
        "go_no_go": go_no_go(results),
    }
    report_bytes = canonical_json_bytes(report)
    index = {
        "index_version": REPORT_INDEX_VERSION,
        "ticket": ticket,
        "plan_id": plan_id,
        "code_commit": code_commit,
        "plan_index": index_file(plan_id),
        "planned_sha256": report["planned_sha256"],
        "evidence_class": EVIDENCE_CLASS,
        "canonical_reference": CANONICAL_REFERENCE,
        "policy": core.POLICY_ID,
        "strategy_version": core.STRATEGY_VERSION,
        "evidence_status": DEVELOPMENT_EVIDENCE,
        "prohibited_uses": list(PROHIBITED_USES),
        "holdout": HOLDOUT_STATUS,
        "counts": {**report["counts"], "ledger_plans": len(report["ledger"]["plans"]), "trial_count": report["ledger"]["trial_count"]},
        "files": {REPORT_FILE: {"sha256": sha256_hex(report_bytes), "size": len(report_bytes)}},
        "private_repository_commit": None,
    }
    return report_bytes, canonical_json_bytes(index)


def _stored_report_inputs(stored_report: bytes, plan_id: str) -> tuple[str, Any]:
    """The ticket and the ledger snapshot a stored report was made with, which ``verify-report`` makes it again from."""

    try:
        stored = json.loads(stored_report)
        ticket, snapshot = stored["ticket"], stored["ledger"]["entries"]
    except (ValueError, TypeError, KeyError) as error:
        raise TrendRunnerRefused("REPORT_REFUSED", f"plan {plan_id}'s stored report is not a report") from error
    if not isinstance(ticket, str):  # a ticket the report could not have been made with (a number, NaN, a mapping)
        raise TrendRunnerRefused("REPORT_REFUSED", f"plan {plan_id}'s stored report is not a report")
    return ticket, snapshot


# --- RBT-104: the add-on report and the keep decision (policy V8 section 9, each add-on's spec section 10) ----------

ADDON_REPORT_VERSION = "SWING_V2_0_ADDON_REPORT_V1"
ADDON_REPORT_INDEX_VERSION = "SWING_V2_0_ADDON_REPORT_INDEX_V1"
A1_REPORT_FILE = "a1_report.json"
A2_REPORT_FILE = "a2_report.json"
A3_REPORT_FILE = "a3_report.json"
A4_REPORT_FILE = "a4_report.json"
A5_REPORT_FILE = "a5_report.json"
KEPT = "KEPT"
NOT_KEPT = "NOT_KEPT"
KEEP_CRITERION = (
    "the baseline plus the add-on has a higher Calmar than the baseline on all three venues at base, each over the "
    "add-on's comparison span; a tie is not kept (policy V8 section 9)"
)
A1_NOT_DEFINED = "A1_NEVER_DEFINED_AND_FRESH"  # no decision of the run had A1 defined and fresh: no comparison span
A2_NOT_DEFINED = "A2_NEVER_DEFINED_AND_FRESH"  # no decision of the run had A2 defined and fresh: no comparison span
A3_NOT_DEFINED = "A3_NEVER_DEFINED_AND_FRESH"  # no decision of the run had A3 defined and fresh: no comparison span
A4_NOT_DEFINED = "A4_NEVER_EVALUATED"  # no decision of the run evaluated A4, as without a trading start: no span
A5_NOT_DEFINED = "A5_NEVER_EVALUATED"  # no decision of the run evaluated A5, as without a trading start: no span
BASELINE = "the frozen core alone, swing_v2.0 at Rulebook v2.0's values; no add-on has been kept (spec A1 section 10)"
A2_BASELINE = (
    "the frozen core alone, swing_v2.0 at Rulebook v2.0's values; A1 was not kept, and no add-on has been kept "
    "(spec A2 section 10)"
)
A3_BASELINE = (
    "the frozen core alone, swing_v2.0 at Rulebook v2.0's values; A1 and A2 were not kept, and no add-on has been "
    "kept (spec A3 section 10)"
)
A4_BASELINE = (
    "the frozen core alone, swing_v2.0 at Rulebook v2.0's values; A1, A2 and A3 were not kept, and no add-on has "
    "been kept (spec A4 section 9)"
)
A5_BASELINE = (
    "the frozen core alone, swing_v2.0 at Rulebook v2.0's values, with its volatility sizing; A1, A2, A3 and A4 were "
    "not kept, and no add-on has been kept (spec A5 section 9)"
)


@dataclass(frozen=True)
class AddOnPlan:
    """RBT-104: one add-on's plan and report: its configuration, its report file, the reason a run without a
    comparison span takes, and its baseline as its spec names it. Its plan is :func:`plan_of_kind`'s."""

    addon: str
    configuration: Configuration
    report_file: str
    not_defined: str
    baseline: str


ADDON_PLANS = {
    A1_PLAN: AddOnPlan(core.A1, A1_CONFIGURATION, A1_REPORT_FILE, A1_NOT_DEFINED, BASELINE),
    A2_PLAN: AddOnPlan(core.A2, A2_CONFIGURATION, A2_REPORT_FILE, A2_NOT_DEFINED, A2_BASELINE),
    A3_PLAN: AddOnPlan(core.A3, A3_CONFIGURATION, A3_REPORT_FILE, A3_NOT_DEFINED, A3_BASELINE),
    A4_PLAN: AddOnPlan(core.A4, A4_CONFIGURATION, A4_REPORT_FILE, A4_NOT_DEFINED, A4_BASELINE),
    A5_PLAN: AddOnPlan(core.A5, A5_CONFIGURATION, A5_REPORT_FILE, A5_NOT_DEFINED, A5_BASELINE),
}
_ADDON_PLAN = {plan.addon: plan for plan in ADDON_PLANS.values()}


def report_file_of_kind(kind: str) -> str:
    """The private report's file name for a plan of this kind."""

    return {DEVELOPMENT_PLAN: REPORT_FILE, **{name: plan.report_file for name, plan in ADDON_PLANS.items()}}[kind]


def addon_comparison_start(result: Mapping[str, Any], addon: str) -> datetime | None:
    """Each add-on's spec section 10: the first decision of a run carrying the add-on at which it is defined and
    fresh. An add-on is evaluated only at decisions from the trading start (its spec's section 4), so that decision is
    never before it; ``None`` when there is none. A4 and A5 never drop out (their specs' section 5): each is defined
    at every decision that evaluates it (section 9)."""

    field = ADDON_SPECS[addon].record_field
    for record in result["run"]["records"]:
        state = record[field]
        if state is not None and (addon in (core.A4, core.A5) or state["reason"] is None):
            return datetime.fromisoformat(record["instant"])
    return None


def a1_comparison_start(result: Mapping[str, Any]) -> datetime | None:
    """Spec A1 section 10: the first decision of a run carrying A1 at which A1 is defined and fresh."""

    return addon_comparison_start(result, core.A1)


def addon_counts(result: Mapping[str, Any], addon: str) -> dict[str, Any]:
    """An add-on's states over a run: how many decisions evaluated it, its multiplier at them, and why it dropped
    out. A4 never drops out (spec A4 section 5), so its counts give its states instead (section 4). A5 has no
    multiplier either (spec A5 section 2): its counts give its states and its tranches (section 4)."""

    field = ADDON_SPECS[addon].record_field
    states = [record[field] for record in result["run"]["records"] if record[field] is not None]
    if addon == core.A4:
        return {"evaluated": len(states), "multipliers": _counts([state["multiplier"] for state in states]), "states": _counts([state["state"] for state in states])}
    if addon == core.A5:
        tranches = [None if state["tranches"] is None else str(state["tranches"]) for state in states]
        return {"evaluated": len(states), "states": _counts([state["state"] for state in states]), "tranches": _counts(tranches)}
    return {"evaluated": len(states), "multipliers": _counts([state["multiplier"] for state in states]), "reasons": _counts([state["reason"] for state in states])}


def a1_counts(result: Mapping[str, Any]) -> dict[str, Any]:
    """A1's states over a run (:func:`addon_counts`)."""

    return addon_counts(result, core.A1)


def addon_comparison(results: Mapping[str, Mapping[str, Any] | None], venue: str, rung: str, addon: str) -> dict[str, Any]:
    """The baseline and the baseline plus the add-on on one venue and rung, each run's Calmar over the add-on's
    comparison span: from the later of its first decision with the add-on defined and fresh and the baseline's
    trading start, to the window's end (the add-on's spec section 10). An undefined Calmar or a missing result is not
    higher."""

    plan = _ADDON_PLAN[addon]
    baseline = results.get(f"{CORE_CONFIGURATION.config_id}.{venue}.{rung}")
    added = results.get(f"{plan.configuration.config_id}.{venue}.{rung}")
    carried = f"with_{addon.lower()}"
    record: dict[str, Any] = {
        "venue": venue, "rung": rung, "first_instant": None, "last_instant": None, "baseline": None, carried: None, "higher": False, "reason": None,
    }
    if not baseline or not added or baseline["metrics"] is None or added["metrics"] is None:
        return {**record, "reason": NO_RESULT}
    started = baseline["run"]["trading_start"]
    if added["run"]["trading_start"] != started:  # unreachable: an add-on changes no signal, so not the trading start
        raise TrendRunnerRefused("REPORT_REFUSED", f"the baseline and the baseline plus {addon} on {venue} at {rung} start trading apart")
    first = addon_comparison_start(added, addon)
    if first is None:
        return {**record, "reason": plan.not_defined}
    first = max(first, datetime.fromisoformat(started))
    last = datetime.fromisoformat(added["run"]["last_instant"])
    theirs = metrics.span_calmar(stored_day_ends(baseline), first, last)
    ours = metrics.span_calmar(stored_day_ends(added), first, last)
    record.update({"first_instant": first.isoformat(), "last_instant": last.isoformat(), "baseline": theirs, carried: ours})
    with localcontext(core.NUMERIC_CONTEXT):
        if ours["calmar"]["value"] is None or theirs["calmar"]["value"] is None:
            record["reason"] = CALMAR_UNDEFINED
        elif Decimal(ours["calmar"]["value"]) > Decimal(theirs["calmar"]["value"]):
            record["higher"] = True
        else:
            record["reason"] = NOT_HIGHER
    return record


def a1_comparison(results: Mapping[str, Mapping[str, Any] | None], venue: str, rung: str) -> dict[str, Any]:
    """The baseline and the baseline plus A1 on one venue and rung (:func:`addon_comparison`)."""

    return addon_comparison(results, venue, rung, core.A1)


def addon_keep(results: Mapping[str, Mapping[str, Any] | None], addon: str) -> dict[str, Any]:
    """Policy V8 section 9 applied to an add-on: ``KEPT`` only if the baseline plus the add-on has a higher Calmar than
    the baseline on all three venues at ``base``, over the add-on's comparison span. A tie is not kept."""

    venues = [addon_comparison(results, venue, BASE_PROFILE, addon) for venue in VENUE_IDS]
    return {
        "addon": addon,
        "criterion": KEEP_CRITERION,
        "baseline": _ADDON_PLAN[addon].baseline,
        "rung": BASE_PROFILE,
        "venues": venues,
        "decision": KEPT if all(record["higher"] for record in venues) else NOT_KEPT,
        "evidence": DEVELOPMENT_EVIDENCE,
    }


def a1_keep(results: Mapping[str, Mapping[str, Any] | None]) -> dict[str, Any]:
    """Policy V8 section 9 applied to A1 (:func:`addon_keep`)."""

    return addon_keep(results, core.A1)


def addon_report(
    kind: str, store_root: Path, plan_id: str, *, ticket: str, code_commit: str, snapshot: Sequence[Mapping[str, Any]] | None = None
) -> tuple[bytes, bytes]:
    """RBT-104's private report of one finished add-on plan (policy V8 section 9) and its value-free public index.

    The plan must be the add-on's plan and finished, and each result must hold exactly the bytes its ledger names. The
    report carries every run's §18 metrics with their counts, per-year and half-year results; the add-on's states over
    each run carrying it; the DSR of each trial on each venue at ``base``, deflated by every trial in the ledger (V8
    section 7); the baseline and the baseline plus the add-on compared over its comparison span on every venue and
    rung; and the keep decision. Its ledger snapshot is RBT-103's (reviews F1 and N1): it reads finished plans only,
    and ``verify-report`` remakes it from the snapshot it holds. It reads no dataset and runs nothing.
    """

    plan_of = ADDON_PLANS[kind]
    addon, spec = plan_of.addon, ADDON_SPECS[plan_of.addon]
    directory = plan_directory(store_root, plan_id)
    entries, summarized = _plan_entries(directory)
    if not summarized:
        raise TrendRunnerRefused("REPORT_REFUSED", f"plan {plan_id} is unfinished: it has no closing summary, so it is not reported")
    plan = plan_of_kind(kind)
    planned_bytes = (directory / PLANNED_FILE).read_bytes()
    planned = json.loads(planned_bytes)
    if planned["entries"] != _as_json([run.as_record() for run in plan]):
        raise TrendRunnerRefused("REPORT_REFUSED", f"plan {plan_id} is not {addon}'s plan, so it is not reported as {addon}'s")
    results: dict[str, dict[str, Any] | None] = {}
    runs = []
    for entry in entries:
        identifier = entry["entry_id"]
        result = _stored_result(directory, entry) if entry["status"] == COMPLETED else None
        reason = _ledger_file(directory / completion_file(identifier), plan_id, f"completion of {identifier}")["reason"]
        results[identifier] = result
        run = _report_run(entry, reason, result)
        if entry["config_id"] == plan_of.configuration.config_id:
            run[spec.record_field] = None if result is None else addon_counts(result, addon)
        runs.append(run)
    ledger = ledger_snapshot(_finished_ledger(store_root)) if snapshot is None else _held_snapshot(store_root, snapshot)
    if not any(record["plan_id"] == plan_id for record in ledger):
        raise TrendRunnerRefused("REPORT_REFUSED", f"the report's ledger snapshot does not hold plan {plan_id}")
    trials, sharpes = _trial_sharpes(store_root, ledger)
    deflated = [
        _deflated_sharpe(entry, results[entry["entry_id"]], trials, sharpes)
        for entry in entries
        if entry["purpose"] != BENCHMARK_PURPOSE and entry["rung"] == BASE_PROFILE
    ]
    report = {
        "report_version": ADDON_REPORT_VERSION,
        "ticket": ticket,
        "plan_id": plan_id,
        "code_commit": code_commit,
        "planned_sha256": sha256_hex(planned_bytes),
        "identity": planned["manifest"],
        "addon": spec.spec_record(),
        "evidence_class": EVIDENCE_CLASS,
        "canonical_reference": CANONICAL_REFERENCE,
        "policy": core.POLICY_ID,
        "strategy_version": core.STRATEGY_VERSION,
        "evidence_status": DEVELOPMENT_EVIDENCE,
        "prohibited_uses": list(PROHIBITED_USES),
        "holdout": HOLDOUT_STATUS,
        "ledger": {"plans": sorted({entry["plan_id"] for entry in ledger}), "entries": ledger, "trial_count": trial_count(ledger)},
        "counts": {"runs": len(runs), **_counts([run["status"] for run in runs])},
        "runs": runs,
        "deflated_sharpe_ratio": deflated,
        "comparisons": [addon_comparison(results, venue, rung, addon) for venue in VENUE_IDS for rung in COST_PROFILES],
        "keep": addon_keep(results, addon),
    }
    report_bytes = canonical_json_bytes(report)
    index = {
        "index_version": ADDON_REPORT_INDEX_VERSION,
        "ticket": ticket,
        "plan_id": plan_id,
        "code_commit": code_commit,
        "plan_index": index_file(plan_id),
        "planned_sha256": report["planned_sha256"],
        "addon": addon,
        "addon_spec_sha256": spec.spec_sha256,
        "evidence_class": EVIDENCE_CLASS,
        "canonical_reference": CANONICAL_REFERENCE,
        "policy": core.POLICY_ID,
        "strategy_version": core.STRATEGY_VERSION,
        "evidence_status": DEVELOPMENT_EVIDENCE,
        "prohibited_uses": list(PROHIBITED_USES),
        "holdout": HOLDOUT_STATUS,
        "counts": {**report["counts"], "ledger_plans": len(report["ledger"]["plans"]), "trial_count": report["ledger"]["trial_count"]},
        "files": {plan_of.report_file: {"sha256": sha256_hex(report_bytes), "size": len(report_bytes)}},
        "private_repository_commit": None,
    }
    return report_bytes, canonical_json_bytes(index)


def a1_report(
    store_root: Path, plan_id: str, *, ticket: str, code_commit: str, snapshot: Sequence[Mapping[str, Any]] | None = None
) -> tuple[bytes, bytes]:
    """RBT-104-A1's private report of one finished A1 plan and its value-free public index (:func:`addon_report`)."""

    return addon_report(A1_PLAN, store_root, plan_id, ticket=ticket, code_commit=code_commit, snapshot=snapshot)


def a2_report(
    store_root: Path, plan_id: str, *, ticket: str, code_commit: str, snapshot: Sequence[Mapping[str, Any]] | None = None
) -> tuple[bytes, bytes]:
    """RBT-104-A2's private report of one finished A2 plan and its value-free public index (:func:`addon_report`)."""

    return addon_report(A2_PLAN, store_root, plan_id, ticket=ticket, code_commit=code_commit, snapshot=snapshot)


def a3_report(
    store_root: Path, plan_id: str, *, ticket: str, code_commit: str, snapshot: Sequence[Mapping[str, Any]] | None = None
) -> tuple[bytes, bytes]:
    """RBT-104-A3's private report of one finished A3 plan and its value-free public index (:func:`addon_report`)."""

    return addon_report(A3_PLAN, store_root, plan_id, ticket=ticket, code_commit=code_commit, snapshot=snapshot)


def a4_report(
    store_root: Path, plan_id: str, *, ticket: str, code_commit: str, snapshot: Sequence[Mapping[str, Any]] | None = None
) -> tuple[bytes, bytes]:
    """RBT-104-A4's private report of one finished A4 plan and its value-free public index (:func:`addon_report`)."""

    return addon_report(A4_PLAN, store_root, plan_id, ticket=ticket, code_commit=code_commit, snapshot=snapshot)


def a5_report(
    store_root: Path, plan_id: str, *, ticket: str, code_commit: str, snapshot: Sequence[Mapping[str, Any]] | None = None
) -> tuple[bytes, bytes]:
    """RBT-104-A5's private report of one finished A5 plan and its value-free public index (:func:`addon_report`)."""

    return addon_report(A5_PLAN, store_root, plan_id, ticket=ticket, code_commit=code_commit, snapshot=snapshot)


def report_of_kind(kind: str) -> Callable[..., tuple[bytes, bytes]]:
    """The report a plan of this kind gets: RBT-103's development report, or RBT-104's add-on report."""

    return {DEVELOPMENT_PLAN: development_report, A1_PLAN: a1_report, A2_PLAN: a2_report, A3_PLAN: a3_report, A4_PLAN: a4_report, A5_PLAN: a5_report}[kind]


def plan_kind_at(directory: Path, plan_id: str) -> str:
    """The kind of the plan stored in ``directory``, read from its planned ledger."""

    planned = _ledger_file(directory / PLANNED_FILE, plan_id, "planned ledger")
    return stored_plan_kind(planned.get("entries"), plan_id)


# --- the command line (RBT-103 runs it) ---------------------------------------------------------------------------


def main(argv: Sequence[str] | None = None, *, out: Callable[[str], None] = print) -> int:
    from btc_predictor.research_backtest import dataset_build as build
    from btc_predictor.research_backtest.backfill_run import EvidenceStore
    from btc_predictor.research_backtest.backfill_sources import BackfillRefused
    from btc_predictor.research_backtest.dataset_reader import DatasetBuildRefused
    from btc_predictor.research_backtest.replay_inputs import ReplayInputRefused

    parser = argparse.ArgumentParser(prog="python -m btc_predictor.research_backtest.trend_runner")
    parser.add_argument("command", choices=("run", "verify", "report", "verify-report"))
    parser.add_argument("--store", required=True, type=Path, help="the private evidence repository's root")
    parser.add_argument("--plan-id", required=True)
    parser.add_argument("--ticket", default="RBT-103")
    parser.add_argument("--plan-kind", choices=PLAN_KINDS, default=DEVELOPMENT_PLAN, help="run: the plan to write and run (RBT-104: A1, A2, A3, A4 or A5)")
    args = parser.parse_args(argv)
    repository = build.PUBLIC_REPOSITORY
    try:
        code = build.code_commit(repository)
        store = EvidenceStore(args.store, public_repository=repository)
        directory = plan_directory(store.root, args.plan_id)
        if args.command in ("report", "verify-report"):  # RBT-103: from the stored results; no dataset, no run
            reports = report_directory(store.root, args.plan_id)
            if args.command == "report" and (reports.exists() or reports.is_symlink()):
                raise TrendRunnerRefused("REPORT_REFUSED", f"plan {args.plan_id} has a report; a report is never rewritten")
            if directory.is_symlink() or not directory.is_dir():
                raise TrendRunnerRefused("REPORT_REFUSED", f"plan {args.plan_id} does not exist, so it is not reported")
            kind = plan_kind_at(directory, args.plan_id)  # RBT-104: the development report, or an add-on's
            name, make = report_file_of_kind(kind), report_of_kind(kind)
            if args.command == "report":
                report_bytes, index_bytes = make(store.root, args.plan_id, ticket=args.ticket, code_commit=code)
                publication.publish({name: report_bytes}, {report_index_file(args.plan_id): index_bytes}, private=reports, repository=repository)
                out(f"plan {args.plan_id}: {name} (private) and {report_index_file(args.plan_id)} (public) written")
                return 0
            stored_report = _file_bytes(reports / name, args.plan_id, "report")
            stored_index = _file_bytes(repository / publication.PUBLIC_DIRECTORY / report_index_file(args.plan_id), args.plan_id, "report index")
            ticket, snapshot = _stored_report_inputs(stored_report, args.plan_id)
            report_bytes, index_bytes = make(store.root, args.plan_id, ticket=ticket, code_commit=code, snapshot=snapshot)
            same = (
                report_bytes == stored_report
                and index_bytes == stored_index
                and sorted(path.name for path in reports.iterdir()) == [name]
            )
            out(f"plan {args.plan_id}: report {'reproduced byte for byte' if same else 'NOT reproduced'}")
            return 0 if same else 1
        if args.command == "run":
            plan = plan_of_kind(args.plan_kind)
            if directory.exists() or directory.is_symlink():
                raise TrendRunnerRefused("PLAN_REFUSED", f"plan {args.plan_id} exists; a plan is never rerun or rewritten")
            check_addon_specs(plan, repository)  # RBT-104: the spec the plan binds is the committed, approved file
            frozen = load_frozen_venue_bars(store)
            _, planned_bytes = planned_ledger(plan, plan_identity(frozen, plan), plan_id=args.plan_id, ticket=args.ticket, code_commit=code)
            # V8 §7: every entry is written before any result exists
            publication.publish({PLANNED_FILE: planned_bytes}, {}, private=directory, repository=repository)
            out(f"plan {args.plan_id}: {len(plan)} entries written to the ledger before any run")

            def persist(written: Mapping[str, bytes]) -> None:  # V8 §7: each entry completed when its run ends
                publication.publish(dict(written), {}, private=directory, repository=repository)

            again, files, completed = execute_plan(
                plan, frozen, plan_id=args.plan_id, ticket=args.ticket, code_commit=code, progress=out, persist=persist
            )
            if again != planned_bytes:  # unreachable: the plan, the dataset and the code are those just written
                raise TrendRunnerRefused("PLAN_REFUSED", "the executed plan is not the plan written to the ledger")
            manifest = json.loads(files[MANIFEST_FILE])
            index = public_index(args.plan_id, args.ticket, planned_bytes, files, completed, manifest)
            closing = {name: files[name] for name in (COMPLETED_FILE, MANIFEST_FILE)}
            publication.publish(closing, {index_file(args.plan_id): index}, private=directory, repository=repository)
            out(f"plan {args.plan_id}: {len(files)} private files and {index_file(args.plan_id)} (public) written")
            return 0
        # review N3: only a finished plan, whose ledger the reader accepts, is verified; an unfinished one refuses
        # before the dataset is loaded or anything runs, so no entry runs outside the ledger
        if not _plan_entries(directory)[1]:
            raise TrendRunnerRefused("PLAN_REFUSED", f"plan {args.plan_id} is unfinished: it has no closing summary, so nothing is verified or run")
        planned_bytes = (directory / PLANNED_FILE).read_bytes()
        stored = json.loads(planned_bytes)
        # review R2: the stored plan must be one that would run, before the dataset is loaded (RBT-104: the
        # development plan, A1's, A2's or A3's, whichever it holds exactly) ...
        plan = plan_of_kind(stored_plan_kind(stored["entries"], args.plan_id))
        check_addon_specs(plan, repository)
        frozen = load_frozen_venue_bars(store)
        # ... and its planned file, with its code commit, dataset identity and ticket, byte for byte before any run
        _, expected = planned_ledger(plan, plan_identity(frozen, plan), plan_id=args.plan_id, ticket=stored["ticket"], code_commit=code)
        if expected != planned_bytes:
            raise TrendRunnerRefused(
                "PLAN_REFUSED", f"plan {args.plan_id} was planned under another code commit, dataset or ticket, so nothing is verified or run"
            )
        again, files, _ = execute_plan(plan, frozen, plan_id=args.plan_id, ticket=stored["ticket"], code_commit=code)
        stored = sorted(path.name for path in directory.iterdir())
        same = (
            again == planned_bytes
            and stored == sorted([PLANNED_FILE, *files])
            and all((directory / name).read_bytes() == data for name, data in files.items())
        )
        out(f"plan {args.plan_id}: {'reproduced byte for byte' if same else 'NOT reproduced'} ({len(files) + 1} files)")
        return 0 if same else 1
    except (TrendRunnerRefused, publication.PublicationRefused, DatasetBuildRefused, BackfillRefused, ReplayInputRefused) as error:
        out(f"refused: {error}")
        return 2


if __name__ == "__main__":
    from btc_predictor.research_backtest import trend_runner as _runner

    raise SystemExit(_runner.main())
