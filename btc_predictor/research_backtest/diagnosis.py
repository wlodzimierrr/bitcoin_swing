"""RBT-007A ``DIAGNOSE_STRUCTURAL_INCOMPLETENESS_V1``: why RBT-007's decisions were unevaluable or found no setup.

The owner's choice of 2026-11-26 (EPIC Y): a read-only diagnosis before the
holdout decision. It reads the frozen RBT-003 dataset (private commit
``f36ad14``), RBT-007's private decision ledgers and the frozen code. It
changes no owner, composer, configuration, completion spec or preregistration;
it runs no strategy, sweep or counterfactual with filled-in data; and it reads
no database or network. Its findings are evidence for a later versioned policy
only: under policy V7 section 6 a successor version never claims evidence from
the evaluation window.

For every RBT-007 evaluation-window decision on every venue it:

1. **Replays the frozen composer's own steps** at the decision instant, as
   RBT-006's completeness pass does: the trend, flow, volatility, geometry and
   structure steps, and the positioning step at every instant, once for all
   venues, in worker processes (it costs almost all of an instant; review F4).
   The composer's own cause attribution (``_component_causes``) of the
   replayed components must equal the ledger's, decision by decision;
   otherwise nothing is published.
2. **Traces each incomplete component's causes** to the upstream observations
   the owners lacked, read from the owners' own results and the frozen
   evidence:
   - flow: the (fund, publication day) rows missing from the flow owner's own
     5- and 20-day windows, each classified from CoinGlass's frozen flow
     history (the day absent, the fund not listed, or listed without a value)
     or as a row not yet available;
   - the liquidation percentile: the previous UTC day's census, its
     unobserved Kraken hours (withheld by ruling 16, a reported incident, or no
     execution) or its too-short history;
   - the volatility buffer and the range percentile: the daily sessions absent
     from the canonical series the owner reads, and their missing hours (left
     missing by ruling 15's re-request);
   - the open-interest growth prior: the prior observation the owner reads, and
     why it is unusable;
   - the structural stop: the market geometry the stop rules refuse.
3. **Attributes each evaluable decision without a setup**, per setup, to the
   setup owner's reason codes, its first code first, from the ledger, and
   names the setup's missing inputs from the ledger fields that record the
   composer's values for them; an input that needs decisions before the
   ledger's first is listed as undetermined. Where the inputs determine it,
   the owner's own missing-input code must agree, or nothing is published
   (review F5).

Each traced observation carries its origin and class: ``SOURCE_ABSENT`` (the
source supplied nothing), ``BUILD_RULE`` (collected, but left out by a build
rule or a recorded ruling), ``WARM_UP``, or ``OTHER`` (named). Each root cause
also names the definition that turns the missing observation into an
incomplete component (``DEFINITION``), and its owner, feature and input
series, with the composer's own accounting of its code (review F5).
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from btc_predictor.features import positioning as positioning_owner
from btc_predictor.research_backtest import entry_composer as ec
from btc_predictor.research_backtest import preregistration as prereg
from btc_predictor.research_backtest.replay_inputs import canonical_json_bytes

# V2 after the review's fixes (owner choice 2026-11-27), V3 after the re-review's (owner choice 2026-11-30): new
# files each time, so the earlier files stay untouched as history
DIAGNOSIS_VERSION = "RBT007A_DIAGNOSIS_V3"
TICKET = "RBT-007A"
REPORT_FILE = "rbt007a_diagnosis_v3.json"
REPORT_MARKDOWN_FILE = "rbt007a_diagnosis_v3.md"
INDEX_FILE = "rbt007a_diagnosis_index_v3.json"
INDEX_VERSION = "RBT007A_DIAGNOSIS_INDEX_V3"
SUPERSEDED_INDEX_FILES = ("rbt007a_diagnosis_index_v1.json", "rbt007a_diagnosis_index_v2.json")  # V1's and V2's public indexes, kept as history
EVIDENCE_CLASS = "RESEARCH_BACKTEST_NON_CERTIFYING"
PROHIBITED_USES = (
    "certify Phase 1.5 or any champion",
    "select, tune or recommend a parameter, threshold, weight or rule for this strategy version",
    "claim evidence from the evaluation window for any successor version (policy V7 section 6)",
    "serve as BTC-019, V3/V4/V5 or EPIC X evidence of any kind",
    "authorize collection of the holdout, prospective collection, live shadow or capital deployment",
)
HOLDOUT_STATUS = "NOT COLLECTED"
DATA_WINDOW_FIRST = datetime(2020, 1, 1, tzinfo=UTC)
HOLDOUT_FIRST = datetime(2026, 1, 1, tzinfo=UTC)
# review F3: the only supported launch, a copy of RBT-007's reviewed launcher with its entry changed
LAUNCHER = Path("btc_predictor") / "research_backtest" / "diagnosis_launch.sh"

# --- the classes and origins of a traced observation ----------------------------------------------

SOURCE_ABSENT = "SOURCE_ABSENT"
BUILD_RULE = "BUILD_RULE"
DEFINITION = "DEFINITION"
WARM_UP = "WARM_UP"
OTHER = "OTHER"
CLASSES = (SOURCE_ABSENT, BUILD_RULE, DEFINITION, WARM_UP, OTHER)

ORIGIN_CLASS = {
    # ETF flows: CoinGlass's frozen flow history (RBT-003, owner Part B ruling 10's projection)
    "FLOW_HISTORY_DAY_ABSENT": SOURCE_ABSENT,
    "FUND_NOT_LISTED": SOURCE_ABSENT,
    "FUND_LISTED_WITHOUT_VALUE": SOURCE_ABSENT,
    "LISTED_WITH_VALUE_NOT_IN_DATASET": BUILD_RULE,
    "ROW_NOT_YET_AVAILABLE": BUILD_RULE,
    # Kraken liquidation hours (HISTORICAL_LIQUIDATION_HOUR_COMPLETENESS_V1)
    "WITHHELD_RULING_16": BUILD_RULE,
    "KRAKEN_REPORTED_INCIDENT": SOURCE_ABSENT,
    "NO_EXECUTION_IN_HOUR": SOURCE_ABSENT,
    "HOUR_NOT_IN_EVIDENCE": SOURCE_ABSENT,
    "DAY_NOT_IN_EVIDENCE": SOURCE_ABSENT,
    "INSUFFICIENT_COMPLETE_DAYS_WARM_UP": WARM_UP,
    "INSUFFICIENT_COMPLETE_DAYS": OTHER,
    # venue price hours (owner Part B ruling 15)
    "STILL_MISSING_AFTER_REREQUEST": SOURCE_ABSENT,
    # not re-requested does not show the source supplied nothing (owner choice 2026-11-27, after review)
    "HOUR_MISSING_NOT_REREQUESTED": OTHER,
    "SESSION_ABSENT_NO_MISSING_HOUR": OTHER,
    # open interest
    "SOURCE_ZERO_TOTAL": OTHER,
    "NO_PRIOR_OBSERVATION": WARM_UP,
    # the structural stop
    "MARKET_GEOMETRY": OTHER,
}

# The definitions that turn a missing observation into an incomplete component.
RULES = {
    "ETF_WINDOW_NEEDS_EVERY_FUND_EVERY_DAY": (
        "flow owner etf_flow_window: a 5- or 20-publication-day window is complete only with every launched fund's row "
        "on every day in it; a missing row is never filled, so one missing fund-day leaves every window holding it incomplete"
    ),
    "LIQUIDATION_DAY_NEEDS_24_OBSERVED_HOURS": (
        "HISTORICAL_LIQUIDATION_HOUR_COMPLETENESS_V1: a UTC day's census is complete only when all 24 hours are observed; "
        "the composer reads the previous day's percentile and never substitutes an older day"
    ),
    "LIQUIDATION_PERCENTILE_NEEDS_MIN_COMPLETE_DAYS": (
        "PROSPECTIVE_LIQUIDATION_PERCENTILE_ADAPTER_V1: a complete day needs the minimum number of complete days in its "
        "trailing window"
    ),
    "DAILY_SESSION_NEEDS_EVERY_HOUR": (
        "BTC-040 canonical bars: a daily bar exists only when every hour of it is available; a true range needs the "
        "preceding session, so an absent session leaves the ATR (and the stop's volatility buffer) undefined for the "
        "ATR window after it, and the range percentile undefined on the session after it"
    ),
    "OI_GROWTH_NEEDS_NONZERO_PRIOR": (
        "positioning owner open_interest_growth_health: growth needs a nonzero aggregate open interest at the latest "
        "observation at least the growth window before"
    ),
    "STRUCTURAL_STOP_GEOMETRY": (
        "BTC-140/141/142 stop owners: no structural invalidation candidate within the rules (side, confluence, maximum "
        "distance), so no archetype has a stop; market geometry, not missing data"
    ),
}

# Root cause codes, by component: each is traced to upstream observations or a named rule.
ROOT_RULE = {
    ("flow", "ETF_FLOW_INPUT_MISSING"): "ETF_WINDOW_NEEDS_EVERY_FUND_EVERY_DAY",
    ("volatility", ec.CAUSE_LIQUIDATION_PERCENTILE_MISSING): "LIQUIDATION_DAY_NEEDS_24_OBSERVED_HOURS",
    ("volatility", "RANGE_PERCENTILE_INPUT_MISSING"): "DAILY_SESSION_NEEDS_EVERY_HOUR",
    ("structure", "VOLATILITY_BUFFER_INPUT_MISSING"): "DAILY_SESSION_NEEDS_EVERY_HOUR",
    ("positioning", "OI_GROWTH_PRIOR_INPUT_MISSING"): "OI_GROWTH_NEEDS_NONZERO_PRIOR",
    ("decision_instant", ec.CAUSE_DECISION_PRICE_BAR_MISSING): "DAILY_SESSION_NEEDS_EVERY_HOUR",
}
# A complete previous day refused for its too-short history names the minimum-history rule, not the 24-hour one.
LIQUIDATION_HISTORY_ORIGINS = frozenset({"INSUFFICIENT_COMPLETE_DAYS", "INSUFFICIENT_COMPLETE_DAYS_WARM_UP"})
GEOMETRY_CODES = frozenset(
    {
        "STRUCTURAL_INVALIDATION_NO_CANDIDATE",
        "STRUCTURAL_INVALIDATION_BEYOND_MAX_DISTANCE",
        "STRUCTURAL_INVALIDATION_BELOW_MIN_CONFLUENCE",
        "STRUCTURAL_INVALIDATION_WRONG_SIDE",
    }
)
# Codes an owner derives from a root in the same component (each explained by that root's trace).
DERIVED = {
    "flow": {
        "ETF_FLOW_ACCEL_INPUT_MISSING": "the acceleration needs both current windows",
        "FLOW_Z_ETF_NORM_5D_INPUT_MISSING": "the current 5-day value is missing",
        "FLOW_Z_ETF_NORM_20D_INPUT_MISSING": "the current 20-day value is missing",
        "FLOW_Z_FLOW_ACCEL_INPUT_MISSING": "the current acceleration is missing",
        "FLOW_SCORE_CORE_INPUT_MISSING": "a core flow z-score is missing",
        "FLOW_SCORE_P1_INPUT_MISSING": (
            "CVD and spot dominance are never sourced (policy V7 section 5, the ETF_CORE fallback); listed beside a core "
            "gap, never a cause on its own"
        ),
    },
    "volatility": {
        "ORDERLINESS_INPUT_MISSING": "an orderliness input is missing",
        "VOLATILITY_SCORE_INPUT_MISSING": "the orderliness score is missing",
    },
    "structure": {
        "VOLATILITY_BUFFER_INVALIDATION_INCOMPLETE": "the buffer has no invalidation",
        "INITIAL_STOP_INVALIDATION_INCOMPLETE": "the stop has no invalidation",
        "INITIAL_STOP_BUFFER_INCOMPLETE": "the stop has no buffer",
        "INITIAL_STOP_INPUT_MISSING": "the stop's buffer input is missing",
    },
    "positioning": {
        "POSITIONING_SCORE_INPUT_MISSING": "a positioning owner result is missing",
    },
}

# Review F5: each root's owner functions, the feature it leaves incomplete and the dataset input series it reads
# ("{venue}" is the decision's venue series, ohlcv_1h_<venue>). Each root also carries the composer's own
# CAUSE_ACCOUNTING record for its code, so the frozen inventory binds the owner.
GEOMETRY_ROOT = "STRUCTURAL_STOP_GEOMETRY"
VENUE_SERIES = "{venue}"
PROVENANCE = {
    ("flow", "ETF_FLOW_INPUT_MISSING"): {
        "owner": ["btc_predictor.features.flow.five_day_etf_flow", "btc_predictor.features.flow.twenty_day_etf_flow"],
        "feature": ["ETF_FLOW_5D", "ETF_FLOW_20D"],
        "series": ["etf_flows"],
    },
    ("volatility", ec.CAUSE_LIQUIDATION_PERCENTILE_MISSING): {
        "owner": [
            "btc_predictor.research_backtest.replay_inputs_v2._liquidation_percentiles",
            "btc_predictor.features.volatility.calculate_orderliness_score",
        ],
        "feature": ["LIQUIDATION_PERCENTILE", "ORDERLINESS_SCORE"],
        "series": ["liquidations", "kraken-liquidations hour evidence"],
    },
    ("volatility", "RANGE_PERCENTILE_INPUT_MISSING"): {
        "owner": ["btc_predictor.research_backtest.entry_composer._DecisionRun._range_percentile"],
        "feature": ["RANGE_PERCENTILE"],
        "series": [VENUE_SERIES],
    },
    ("structure", "VOLATILITY_BUFFER_INPUT_MISSING"): {
        "owner": ["btc_predictor.risk.buffer.volatility_buffer_for_invalidation"],
        "feature": ["VOLATILITY_BUFFER"],
        "series": [VENUE_SERIES],
    },
    ("positioning", "OI_GROWTH_PRIOR_INPUT_MISSING"): {
        "owner": ["btc_predictor.features.positioning.open_interest_growth_health"],
        "feature": ["OI_GROWTH_HEALTH"],
        "series": ["open_interest"],
    },
    ("decision_instant", ec.CAUSE_DECISION_PRICE_BAR_MISSING): {
        "owner": ["btc_predictor.research_backtest.entry_composer._DecisionRun.run"],
        "feature": ["the decision instant's hourly bar"],
        "series": [VENUE_SERIES],
    },
    ("structure", GEOMETRY_ROOT): {
        "owner": ["btc_predictor.risk.invalidation.select_structural_invalidation", "btc_predictor.risk.stop.initial_stop_for_setup"],
        "feature": ["STRUCTURAL_INVALIDATION", "INITIAL_STOP"],
        "series": [VENUE_SERIES],
    },
}


def _provenance(component: str, key: str, codes: Sequence[str], venue: str) -> dict[str, Any]:
    entry = PROVENANCE[(component, key)]
    accounting = []
    for code in codes:
        accounted = ec.accounted_cause(code)
        accounting.append(accounted.as_record() if accounted is not None else {"cause": code, "reference": None})
    return {
        "owner": list(entry["owner"]),
        "feature": list(entry["feature"]),
        "series": [f"ohlcv_1h_{venue.lower()}" if name == VENUE_SERIES else name for name in entry["series"]],
        "accounting": accounting,
    }


LEDGER_OUTCOME_UNEVALUABLE = ec.OUTCOME_STRUCTURALLY_UNEVALUABLE
REASON_NO_STOP = ec.REASON_NO_VALID_STRUCTURAL_STOP
REASON_NO_SETUP = "NO_SETUP_DETECTED"
REPLAYED_COMPONENTS = ("trend", "flow", "volatility", "structure")


class DiagnosisRefused(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code


# --- the frozen evidence the traces read ------------------------------------------------------------


@dataclass(frozen=True)
class SourceEvidence:
    """What the source supplied, read from RBT-003's frozen evidence.

    - ``etf_days``: each day of CoinGlass's frozen flow history, mapping each
      listed fund to whether it carries a value;
    - ``liquidation_hours``: the origin of every unobserved Kraken hour the
      evidence records (observed hours are absent);
    - ``liquidation_evidence_days``: the first and last day of the hour
      evidence, and ``liquidation_history`` each day's count of complete days
      in its trailing window (``None`` for an incomplete day);
    - ``still_missing_hours``: per venue, the hours ruling 15's re-request left
      missing.
    """

    etf_days: Mapping[date, Mapping[str, bool]]
    liquidation_hours: Mapping[datetime, str]
    liquidation_evidence_days: tuple[date, date] | None
    liquidation_history: Mapping[date, int | None]
    liquidation_window_days: int
    liquidation_minimum: int
    still_missing_hours: Mapping[str, frozenset[datetime]] = field(default_factory=dict)

    def etf_origin(self, fund: str, day: date) -> str:
        listed = self.etf_days.get(day)
        if listed is None:
            return "FLOW_HISTORY_DAY_ABSENT"
        if fund not in listed:
            return "FUND_NOT_LISTED"
        return "LISTED_WITH_VALUE_NOT_IN_DATASET" if listed[fund] else "FUND_LISTED_WITHOUT_VALUE"


def _observation(origin: str, **fields: Any) -> dict[str, Any]:
    return {**fields, "origin": origin, "class": ORIGIN_CLASS[origin]}


# --- the replay ------------------------------------------------------------------------------------


class _DiagnosisRun(ec._DecisionRun):
    """The RBT-004 decision run's component steps, as RBT-006's completeness pass runs them, without positioning."""

    def replay(self) -> tuple[dict[str, tuple[str, ...]], dict[str, Any] | None]:
        hourly = self.c._visible_hourly(self.t)
        if not hourly or hourly[-1].ingested_at != self.t:
            return {"decision_instant": (ec.CAUSE_DECISION_PRICE_BAR_MISSING,)}, None
        self.price = hourly[-1].close
        canonical = ec.replay_market_bars_at(hourly, decision_at=self.t, window=self.c._window)
        self.daily = tuple(bar for bar in canonical if bar.timeframe == "1d")
        self.weekly = tuple(bar for bar in canonical if bar.timeframe == "1w")
        self.monthly = tuple(bar for bar in canonical if bar.timeframe == "1mo")
        self.hourly = hourly
        trend = self._trend()
        flow = self._flow()
        volatility = self._volatility()
        geometry = self._geometry()
        structure = self._structure(geometry)
        components = dict(zip(REPLAYED_COMPONENTS, (trend, flow, volatility, structure)))
        return {item.component: tuple(item.causes) for item in self._component_causes(components)}, geometry

    def replay_positioning(self) -> tuple[str, ...] | None:
        positioning = self._positioning()
        found = {item.component: tuple(item.causes) for item in self._component_causes({"positioning": positioning})}
        return found.get("positioning")


# --- the traces ------------------------------------------------------------------------------------


def _trace_flow(run: _DiagnosisRun, evidence: SourceEvidence) -> list[dict[str, Any]]:
    """The rows missing from the flow owner's own current windows, each with its origin."""

    shared = run.c._inputs.dataset.shared_snapshot
    visible = {(flow.fund, flow.observation_date) for flow in shared.etf_flows if flow.available_at <= run.t}
    stored = {(flow.fund, flow.observation_date) for flow in shared.etf_flows}
    observations = []
    for label, window in (("etf_flow_5d", "5D"), ("etf_flow_20d", "20D")):
        result = run.results.get(label)
        if result is None or result.complete:
            continue
        for fund in result.funds:
            for day in result.included_observation_dates:
                if (fund, day) in visible:
                    continue
                origin = "ROW_NOT_YET_AVAILABLE" if (fund, day) in stored else evidence.etf_origin(fund, day)
                observations.append(_observation(origin, window=window, fund=fund, date=day.isoformat()))
    return observations


def _trace_liquidation(run: _DiagnosisRun, evidence: SourceEvidence) -> list[dict[str, Any]]:
    """The previous UTC day's census: its unobserved hours, or its too-short history."""

    day = (run.t - timedelta(days=1)).date()
    item = run.c._liquidations.get(day)
    bounds = evidence.liquidation_evidence_days
    if item is None or bounds is None or not bounds[0] <= day <= bounds[1]:
        return [_observation("DAY_NOT_IN_EVIDENCE", day=day.isoformat())]
    observations = []
    if "LIQUIDATION_FEED_UNAVAILABLE" in item.reason_codes:
        start = datetime(day.year, day.month, day.day, tzinfo=UTC)
        for offset in range(24):
            hour = start + timedelta(hours=offset)
            origin = evidence.liquidation_hours.get(hour)
            if origin is not None:
                observations.append(_observation(origin, day=day.isoformat(), hour=hour.isoformat()))
    elif "LIQUIDATION_PERCENTILE_INSUFFICIENT_HISTORY" in item.reason_codes:
        # Review F6: the builder counts the complete days in the half-open trailing window, from the evidence's first
        # day. Warm-up only when the evidence before the day cannot hold the minimum even were every day complete;
        # otherwise the shortfall is the window's incomplete days.
        possible = min(evidence.liquidation_window_days, (day - bounds[0]).days)
        complete = evidence.liquidation_history.get(day)
        origin = "INSUFFICIENT_COMPLETE_DAYS_WARM_UP" if possible < evidence.liquidation_minimum else "INSUFFICIENT_COMPLETE_DAYS"
        observations.append(
            _observation(
                origin,
                day=day.isoformat(),
                complete_days=complete,
                possible_days=possible,
                incomplete_days=None if complete is None else possible - complete,
                minimum=evidence.liquidation_minimum,
            )
        )
    return observations


def _absent_sessions(daily: Sequence[Any], bars: int) -> list[date]:
    """UTC days absent between consecutive bars among the last ``bars`` daily bars the owner reads."""

    tail = list(daily)[-bars:]
    absent = []
    for previous, current in zip(tail, tail[1:]):
        day = previous.timestamp.date() + timedelta(days=1)
        while day < current.timestamp.date():
            absent.append(day)
            day += timedelta(days=1)
    return absent


def _trace_sessions(run: _DiagnosisRun, evidence: SourceEvidence, bars: int) -> list[dict[str, Any]]:
    """The absent daily sessions in the bars the owner reads, and each one's missing hours."""

    venue = run.c.venue
    present = {bar.timestamp for bar in run.c._hourly}
    still_missing = evidence.still_missing_hours.get(venue, frozenset())
    observations = []
    for session in _absent_sessions(run.daily, bars):
        start = datetime(session.year, session.month, session.day, tzinfo=UTC)
        hours = [start + timedelta(hours=offset) for offset in range(24)]
        missing = [hour for hour in hours if hour not in present]
        if not missing:
            observations.append(_observation("SESSION_ABSENT_NO_MISSING_HOUR", session=session.isoformat()))
        for hour in missing:
            origin = "STILL_MISSING_AFTER_REREQUEST" if hour in still_missing else "HOUR_MISSING_NOT_REREQUESTED"
            observations.append(_observation(origin, session=session.isoformat(), hour=hour.isoformat()))
    return observations


def _trace_price_bar(run: _DiagnosisRun, evidence: SourceEvidence) -> list[dict[str, Any]]:
    hour = run.t - timedelta(hours=1)
    still_missing = evidence.still_missing_hours.get(run.c.venue, frozenset())
    origin = "STILL_MISSING_AFTER_REREQUEST" if hour in still_missing else "HOUR_MISSING_NOT_REREQUESTED"
    return [_observation(origin, session=hour.date().isoformat(), hour=hour.isoformat())]


def _trace_open_interest_prior(run: _DiagnosisRun) -> list[dict[str, Any]]:
    """The prior observation the growth owner reads, and why it is unusable."""

    result = run.results.get("open_interest_growth_health")
    if result is None or result.complete or "OI_GROWTH_PRIOR_INPUT_MISSING" not in result.reason_codes:
        return []
    rows = run._owner_visible(run.c._inputs.dataset.shared_snapshot.open_interest, result.open_interest_unit)
    aggregate = positioning_owner._aggregate_open_interest_by_time(rows)
    cutoff = result.observation_time - timedelta(days=result.growth_window_days)
    prior_times = [time for time in aggregate if time <= cutoff]
    if not prior_times:
        return [_observation("NO_PRIOR_OBSERVATION", observation_time=result.observation_time.isoformat())]
    prior = max(prior_times)
    if aggregate[prior] != 0:
        return []
    count = sum(1 for row in rows if row.as_record()["observation_time"] == prior)
    return [
        _observation(
            "SOURCE_ZERO_TOTAL",
            observation_time=result.observation_time.isoformat(),
            prior_time=prior.isoformat(),
            rows_at_prior=count,
        )
    ]


def _trace_root(component: str, code: str, run: _DiagnosisRun, evidence: SourceEvidence, atr_bars: int) -> list[dict[str, Any]]:
    if component == "flow":
        return _trace_flow(run, evidence)
    if component == "volatility" and code == ec.CAUSE_LIQUIDATION_PERCENTILE_MISSING:
        return _trace_liquidation(run, evidence)
    if component == "volatility":
        return _trace_sessions(run, evidence, 2)  # the range percentile: the last bar's true range
    if component == "structure":
        return _trace_sessions(run, evidence, atr_bars)  # the buffer's ATR window
    if component == "positioning":
        return _trace_open_interest_prior(run)
    return _trace_price_bar(run, evidence)


def _trace_component(
    component: str, codes: Sequence[str], run: _DiagnosisRun, evidence: SourceEvidence, atr_bars: int
) -> dict[str, Any]:
    roots, derived, untraced = [], [], []
    geometry = sorted(code for code in codes if component == "structure" and code in GEOMETRY_CODES)
    for code in codes:
        rule = ROOT_RULE.get((component, code))
        if rule is not None:
            observations = _trace_root(component, code, run, evidence, atr_bars)
            if any(item["origin"] in LIQUIDATION_HISTORY_ORIGINS for item in observations):
                rule = "LIQUIDATION_PERCENTILE_NEEDS_MIN_COMPLETE_DAYS"  # a complete day refused for its history (F6)
            if observations:
                provenance = _provenance(component, code, [code], run.c.venue)
                roots.append({"code": code, "rule": rule, "observations": observations, "provenance": provenance})
            else:
                untraced.append({"code": code, "reason": "its root trace found no missing or unusable observation"})
        elif code in geometry:
            continue
        elif code in DERIVED.get(component, {}):
            derived.append(code)
        else:
            untraced.append({"code": code, "reason": "no tracer for this cause"})
    if geometry:
        roots.append(
            {
                "code": "+".join(geometry),
                "rule": GEOMETRY_ROOT,
                "observations": [_observation("MARKET_GEOMETRY", codes=geometry)],
                "provenance": _provenance(component, GEOMETRY_ROOT, geometry, run.c.venue),
            }
        )
    if not roots and not untraced:
        untraced.append({"code": None, "reason": "only derived causes, no root"})
    return {"codes": list(codes), "roots": roots, "derived": sorted(derived), "untraced": untraced}


# --- positioning at every instant (review F4) ---------------------------------------------------------
#
# The positioning step reads only the funding rates, the open interest, the futures basis and the market caps
# (``_DecisionRun._positioning``), the same on every venue, and costs almost all of an instant. It is replayed once
# per instant, after checking that those four inputs are equal on every venue, and its causes are checked against
# every venue's ledger at every decision with a decision bar, so a positioning gap a ledger omits disagrees.

_POOL: dict[str, Any] = {}  # set in the parent before the pool forks; the workers inherit it


def _positioning_inputs(inputs: ec.EntryComposerInputs) -> tuple[tuple[Any, ...], ...]:
    shared = inputs.dataset.shared_snapshot
    return tuple(shared.funding_rates), tuple(shared.open_interest), tuple(inputs.futures_basis), tuple(inputs.market_caps)


def require_shared_positioning_inputs(inputs_by_venue: Mapping[str, ec.EntryComposerInputs]) -> ec.EntryComposerInputs:
    """One venue's inputs, after checking the positioning step's four inputs are equal on every venue."""

    venues = sorted(inputs_by_venue)
    first = _positioning_inputs(inputs_by_venue[venues[0]])
    for venue in venues[1:]:
        if _positioning_inputs(inputs_by_venue[venue]) != first:
            raise DiagnosisRefused("POSITIONING_REFUSED", f"{venue}'s positioning inputs differ from {venues[0]}'s")
    return inputs_by_venue[venues[0]]


def _repository_modules() -> set[str]:
    import sys

    return {name for name in sys.modules if name == "btc_predictor" or name.startswith("btc_predictor.")}


def _positioning_at(instant: datetime) -> tuple[str, dict[str, Any]]:
    """The positioning step's causes at one instant and, when incomplete, their trace (a worker's task)."""

    run = _DiagnosisRun(_POOL["composer"], instant, position_open=False)
    causes = run.replay_positioning()
    traced = None if causes is None else _trace_component("positioning", causes, run, _POOL["evidence"], 0)
    result = {"causes": None if causes is None else list(causes), "traced": traced, "modules": sorted(_repository_modules())}
    return instant.isoformat(), result


def replay_positioning_everywhere(
    inputs: ec.EntryComposerInputs,
    instants: Sequence[datetime],
    evidence: SourceEvidence,
    *,
    strategy_config: Any,
    workers: int = 1,
    progress: Callable[[str], None] | None = None,
) -> dict[str, dict[str, Any]]:
    """Each instant's positioning causes and trace, each replayed once, in ``workers`` forked processes.

    A worker may load no repository module the parent had not loaded before it forked, so the parent's frozen-code
    check covers every module the workers ran.
    """

    import multiprocessing

    if workers < 1:
        raise DiagnosisRefused("POSITIONING_REFUSED", "at least one worker is needed")
    for instant in instants:
        if not DATA_WINDOW_FIRST <= instant < HOLDOUT_FIRST:
            raise DiagnosisRefused("WINDOW_REFUSED", f"{instant.isoformat()} is outside the data window (holdout NOT COLLECTED)")
    ordered = sorted(set(instants), reverse=True)  # the latest instants cost the most: they start first
    _POOL.clear()
    _POOL.update(composer=ec.EntryComposer(inputs, strategy_config=strategy_config), evidence=evidence)
    loaded = _repository_modules()
    results: dict[str, dict[str, Any]] = {}

    def collect(found: Any) -> None:
        for count, (key, result) in enumerate(found, 1):
            extra = sorted(set(result.pop("modules")) - loaded)
            if extra:
                raise DiagnosisRefused("FROZEN_CODE_REFUSED", f"a positioning worker loaded unchecked modules: {extra[:5]}")
            results[key] = result
            if progress is not None and count % 50 == 0:
                progress(f"positioning: {count}/{len(ordered)}")

    try:
        if workers == 1:
            collect(map(_positioning_at, ordered))
        else:
            with multiprocessing.get_context("fork").Pool(workers) as pool:
                collect(pool.imap_unordered(_positioning_at, ordered))
    finally:
        _POOL.clear()
    return {key: results[key] for key in sorted(results)}


# --- one venue ------------------------------------------------------------------------------------


def _ledger_incomplete(row: Mapping[str, Any]) -> dict[str, tuple[str, ...]]:
    return {item["component"]: tuple(cause["code"] for cause in item["causes"]) for item in row["unevaluable"]}


def _expected_replay(row: Mapping[str, Any]) -> dict[str, tuple[str, ...]] | None:
    """The replayed components' causes the ledger implies, or ``None`` for a no-valid-stop NO_TRADE (checked apart)."""

    if row["outcome"] == LEDGER_OUTCOME_UNEVALUABLE:
        return {name: codes for name, codes in _ledger_incomplete(row).items() if name != "positioning"}
    if list(row["reasons"]) == [REASON_NO_STOP]:
        return None
    return {}


# --- the setups' missing inputs (review F5) ----------------------------------------------------------
#
# Each setup owner reports ``<SETUP>_INPUT_MISSING`` when any of its inputs is None. Each input below is read back
# from the ledger row field that records the composer's value for it (``_DecisionRun._setups``), so the missing
# inputs are named; an input that depends on decisions before the ledger's first is listed as undetermined. Where
# the inputs determine it, the owner's code must agree with them, or the decision disagrees.

REWARD_RISK_VALUE_CODES = frozenset({"REWARD_RISK_PASS", "REWARD_RISK_BELOW_MINIMUM"})  # the owner's one valued path
INERT_SHORT_SIDE = "the composer passes None: the inert short side (spec DISTRIBUTION_STATE / SHORT_TRIGGER)"


class _Undetermined(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class _SetupContext:
    row: Mapping[str, Any]
    codes: tuple[str, ...]
    states: Mapping[datetime, Any]
    ledger_start: datetime
    capitulation_lag_days: int
    capitulation_required: bool
    confirmation_required: bool

    @property
    def instant(self) -> datetime:
        return datetime.fromisoformat(self.row["decision_at"])


def _feature(name: str) -> Callable[[_SetupContext], tuple[bool, str]]:
    def read(context: _SetupContext) -> tuple[bool, str]:
        features = context.row.get("features") or {}
        if name not in features:
            raise _Undetermined(f"feature {name} is not in the ledger row")
        return features[name] is None, f"feature {name}"

    return read


def _flag(flag: str, key: str) -> Callable[[_SetupContext], tuple[bool, str]]:
    def read(context: _SetupContext) -> tuple[bool, str]:
        record = (context.row.get("flags") or {}).get(flag)
        if record is None or key not in record:
            raise _Undetermined(f"flag {flag}.{key} is not in the ledger row")
        return record[key] is None, f"flag {flag}.{key}"

    return read


def _conviction(context: _SetupContext) -> tuple[bool, str]:
    if "entry_conviction" not in context.row:
        raise _Undetermined("the entry conviction is not in the ledger row")
    return context.row["entry_conviction"] is None, "the row's entry_conviction (ENTRY_CONVICTION)"


def _reward(setup: str) -> Callable[[_SetupContext], tuple[bool, str]]:
    def read(context: _SetupContext) -> tuple[bool, str]:
        record = context.row["owner_reason_codes"].get(f"reward_risk:{setup}")
        if record is None:
            raise _Undetermined(f"no reward_risk:{setup} result in the ledger row")
        return not set(record.get("reason_codes") or ()) & REWARD_RISK_VALUE_CODES, f"owner result reward_risk:{setup} (REWARD_RISK_FILTER)"

    return read


def _never_none(context: _SetupContext) -> tuple[bool, str]:
    return False, "a history tuple the composer always builds, never None"


def _inert(context: _SetupContext) -> tuple[bool, str]:
    return True, INERT_SHORT_SIDE


def _reclaim(context: _SetupContext) -> tuple[bool, str]:
    record = context.row["owner_reason_codes"].get("reclaim_trigger")
    if record is None:
        return False, "no reclaim level visible: the composer passes False"
    return not record.get("complete"), "owner result reclaim_trigger (ENTRY_TRIGGER_RECLAIM)"


def _confirmation(context: _SetupContext) -> bool | None:
    """Setup C's ``confirmation_triggered`` as ``_DecisionRun._higher_low_trigger`` returns it."""

    record = context.row["owner_reason_codes"].get("higher_low_trigger")
    if record is None:
        return False  # no weekly swing low visible
    if "HIGHER_LOW_SOURCE_BAR_MISSING" in (record.get("reason_codes") or ()):
        return None
    if not context.confirmation_required:
        raise _Undetermined("confirmation is not required, so the setup's codes do not show whether it triggered")
    return "CAPITULATION_REVERSAL_CONFIRMATION_MISSING" not in context.codes


def _confirmation_triggered(context: _SetupContext) -> tuple[bool, str]:
    return _confirmation(context) is None, "owner result higher_low_trigger (ENTRY_TRIGGER_HIGHER_LOW)"


def _confirmation_at(context: _SetupContext) -> tuple[bool, str]:
    return _confirmation(context) is not True, "set only when the higher-low trigger fires at the instant"


def _episode(context: _SetupContext) -> tuple[bool | None, datetime | None]:
    """``_DecisionRun._capitulation_episode`` from the ledger's flag states; undetermined before the ledger's first row."""

    t, states, start_of_ledger = context.instant, context.states, context.ledger_start

    def state(instant: datetime) -> Any:
        if instant < start_of_ledger:
            raise _Undetermined("the capitulation episode reads flag states from before the ledger's first decision")
        return states.get(instant)

    window = [t - days_back * timedelta(days=1) for days_back in range(context.capitulation_lag_days, -1, -1)]
    known = [instant for instant in window if instant >= start_of_ledger and states.get(instant) is True]
    if not known:
        if any(instant < start_of_ledger for instant in window):
            raise _Undetermined("the capitulation episode reads flag states from before the ledger's first decision")
        return (None if any(states.get(instant) is None for instant in window) else False), None
    start = known[-1]
    while state(start - timedelta(days=1)) is True:
        start -= timedelta(days=1)
    if state(start - timedelta(days=1)) is None:
        return True, None
    return True, start


def _capitulation_flagged(context: _SetupContext) -> tuple[bool, str]:
    return _episode(context)[0] is None, "the ledger's capitulation_flag_state over the confirmation lag"


def _capitulation_detected_at(context: _SetupContext) -> tuple[bool, str]:
    return _episode(context)[1] is None, "the first instant of the capitulation episode in the ledger"


SETUP_INPUTS: Mapping[str, Mapping[str, Callable[[_SetupContext], tuple[bool, str]]]] = {
    ec.BULL_TREND_CONTINUATION_SETUP: {
        "regime_score": _feature("REGIME_SMOOTHED_SCORE"),
        "trend_score": _feature("TREND_SCORE"),
        "flow_score": _feature("FLOW_SCORE"),
        "positioning_score": _feature("POSITIONING_SCORE"),
        "structure_score": _feature("STRUCTURE_SCORE"),
        "stress_flagged": _flag("stress", "mapped"),
        "severe_crowding_flagged": _flag("crowding", "severe_crowding_state"),
        "risk_reward": _reward(ec.BULL_TREND_CONTINUATION_SETUP),
    },
    ec.BULLISH_RESET_SETUP: {
        "regime_score": _feature("REGIME_SMOOTHED_SCORE"),
        "trend_score": _feature("TREND_SCORE"),
        "correction_from_local_high_fraction": _feature("HIGH_DISTANCE_52W"),
        "funding_health_history": _never_none,
        "oi_health_history": _never_none,
        "flow_accel_history": _never_none,
        "structure_score": _feature("STRUCTURE_SCORE"),
        "entry_trigger_confirmed": _reclaim,
        "entry_conviction_score": _conviction,
        "risk_reward": _reward(ec.BULLISH_RESET_SETUP),
    },
    ec.CAPITULATION_REVERSAL_SETUP: {
        "capitulation_flagged": _capitulation_flagged,
        "capitulation_detected_at": _capitulation_detected_at,
        "confirmation_triggered": _confirmation_triggered,
        "confirmation_at": _confirmation_at,
        "structure_score": _feature("STRUCTURE_SCORE"),
        "entry_conviction_score": _conviction,
        "risk_reward": _reward(ec.CAPITULATION_REVERSAL_SETUP),
    },
    ec.BEARISH_DISTRIBUTION_SETUP: {
        "regime_score": _feature("REGIME_SMOOTHED_SCORE"),
        "trend_score": _feature("TREND_SCORE"),
        "flow_score": _feature("FLOW_SCORE"),
        "positioning_score": _feature("POSITIONING_SCORE"),
        "structure_score": _feature("STRUCTURE_SCORE"),
        "entry_conviction_score": _conviction,
        "risk_reward": _inert,
        "distribution_flagged": _inert,
        "short_trigger_confirmed": _inert,
        "stress_flagged": _flag("stress", "mapped"),
    },
}


def _setup_inputs(setup: str, context: _SetupContext) -> tuple[list[dict[str, str]], list[dict[str, str]], list[str]]:
    """A setup's missing and undetermined inputs, and any disagreement with the owner's own missing-input code."""

    missing, undetermined = [], []
    for name, read in SETUP_INPUTS.get(setup, {}).items():
        try:
            is_missing, source = read(context)
        except _Undetermined as unknown:
            undetermined.append({"input": name, "reason": unknown.reason})
            continue
        if is_missing:
            missing.append({"input": name, "from": source})
    problems = []
    reported = f"{setup}_INPUT_MISSING" in context.codes
    if setup not in SETUP_INPUTS:
        problems.append(f"setup {setup} has no input map")
    elif missing and not reported:
        problems.append(f"setup {setup}: inputs {[item['input'] for item in missing]} read as missing, but its owner reports none")
    elif reported and not missing and not undetermined:
        problems.append(f"setup {setup}: its owner reports a missing input, but every input reads as present")
    if setup == ec.CAPITULATION_REVERSAL_SETUP and context.capitulation_required:
        try:
            flagged = _episode(context)[0]
        except _Undetermined:
            flagged = None
        else:
            if (flagged is False) != ("CAPITULATION_REVERSAL_CAPITULATION_NOT_ACTIVE" in context.codes):
                problems.append(f"setup {setup}: the ledger's capitulation episode disagrees with the owner's code")
    return missing, undetermined, problems


def _setups(row: Mapping[str, Any], *, states: Mapping[datetime, Any], ledger_start: datetime, requirements: Any) -> tuple[dict[str, Any], list[str]]:
    found, problems = {}, []
    capitulation = requirements.capitulation_reversal
    for label, result in sorted(row["owner_reason_codes"].items()):
        if label.startswith("setup:"):
            setup = label.split(":", 1)[1]
            codes = list(result.get("reason_codes") or [])
            context = _SetupContext(
                row,
                tuple(codes),
                states,
                ledger_start,
                int(capitulation["max_confirmation_lag_days"]),
                bool(capitulation["capitulation_required"]),
                bool(capitulation["confirmation_required"]),
            )
            missing, undetermined, setup_problems = _setup_inputs(setup, context)
            found[setup] = {
                "complete": result.get("complete"),
                "codes": codes,
                "first": codes[0] if codes else None,
                "missing_inputs": missing,
                "undetermined_inputs": undetermined,
            }
            problems += setup_problems
    return found, problems


def diagnose_venue(
    inputs: ec.EntryComposerInputs,
    ledger_rows: Sequence[Mapping[str, Any]],
    instants: Sequence[datetime],
    evidence: SourceEvidence,
    *,
    strategy_config: Any,
    positioning: Mapping[str, Mapping[str, Any]] | None = None,
    progress: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """One venue's diagnosis: each decision replayed, checked against its ledger row and traced.

    ``positioning`` is :func:`replay_positioning_everywhere`'s result for these instants, shared by the venues;
    without it the positioning step is replayed here, in this process.
    """

    for instant in instants:
        if not DATA_WINDOW_FIRST <= instant < HOLDOUT_FIRST:
            raise DiagnosisRefused("WINDOW_REFUSED", f"{instant.isoformat()} is outside the data window (holdout NOT COLLECTED)")
    rows = {row["decision_at"]: row for row in ledger_rows}
    if sorted(rows) != [instant.isoformat() for instant in instants] or len(rows) != len(ledger_rows):
        raise DiagnosisRefused("LEDGER_REFUSED", "the ledger's decisions are not exactly the evaluation window's instants")
    if positioning is None:
        positioning = replay_positioning_everywhere(inputs, instants, evidence, strategy_config=strategy_config)
    composer = ec.EntryComposer(inputs, strategy_config=strategy_config)
    atr_bars = int(strategy_config.stop_buffers.atr_period) + 1
    states = {datetime.fromisoformat(row["decision_at"]): row.get("capitulation_flag_state") for row in ledger_rows}
    ledger_start = min(states) if states else DATA_WINDOW_FIRST
    decisions = []
    for count, instant in enumerate(instants, 1):
        row = rows[instant.isoformat()]
        run = _DiagnosisRun(composer, instant, position_open=False)
        replayed, geometry = run.replay()
        disagreements = []
        expected = _expected_replay(row)
        if expected is None:
            if set(replayed) != {"structure"} or geometry is None or geometry["no_stop_cause"] != "GEOMETRY":
                disagreements.append("the ledger's no-valid-stop NO_TRADE is not a geometry-only structure gap in the replay")
        elif replayed != expected:
            disagreements.append(f"replayed {sorted(replayed.items())} != ledger {sorted(expected.items())}")
        ledger = _ledger_incomplete(row)
        traced = {component: _trace_component(component, codes, run, evidence, atr_bars) for component, codes in sorted(replayed.items())}
        if "decision_instant" in replayed:  # the composer stops before positioning without its decision bar
            if "positioning" in ledger:
                disagreements.append("the ledger has a positioning gap at an instant without its decision bar")
        else:
            shared = positioning.get(instant.isoformat())
            if shared is None:
                raise DiagnosisRefused("POSITIONING_REFUSED", f"no positioning replay for {instant.isoformat()}")
            causes = None if shared["causes"] is None else tuple(shared["causes"])
            if causes != ledger.get("positioning"):
                disagreements.append(f"replayed positioning {causes} != ledger {ledger.get('positioning')}")
            if shared["traced"] is not None:
                traced["positioning"] = shared["traced"]
        traced = dict(sorted(traced.items()))
        setups = None
        if row["outcome"] == ec.OUTCOME_NO_TRADE and list(row["reasons"]) == [REASON_NO_SETUP]:
            setups, problems = _setups(row, states=states, ledger_start=ledger_start, requirements=strategy_config.setup_requirements)
            disagreements += problems
        decision = {
            "decision_at": instant.isoformat(),
            "outcome": row["outcome"],
            "reasons": list(row["reasons"]),
            "incomplete": traced,
            "disagreements": disagreements,
        }
        if setups is not None:
            decision["setups"] = setups
        decisions.append(decision)
        if progress is not None and count % 50 == 0:
            progress(f"{composer.venue}: {count}/{len(instants)}")
    return {"venue": composer.venue, "decisions": decisions, "summary": venue_summary(decisions)}


# --- summaries ------------------------------------------------------------------------------------


def _counter(counter: Counter) -> dict[str, int]:
    return {str(key): count for key, count in sorted(counter.items(), key=lambda item: (-item[1], str(item[0])))}


def venue_summary(decisions: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    unevaluable = [d for d in decisions if d["outcome"] == LEDGER_OUTCOME_UNEVALUABLE]
    classes: Counter = Counter()
    rules: Counter = Counter()
    etf: dict[tuple[str, str], dict[str, Any]] = {}
    liquidation_days: dict[str, dict[str, Any]] = {}
    liquidation_hours: dict[str, str] = {}
    sessions: dict[str, dict[str, Any]] = {}
    open_interest: dict[str, dict[str, Any]] = {}
    for decision in decisions:
        seen_classes, seen_rules, seen_pairs, seen_days, seen_sessions = set(), set(), set(), set(), set()
        for component in decision["incomplete"].values():
            for root in component["roots"]:
                seen_rules.add(root["rule"])
                for item in root["observations"]:
                    seen_classes.add(item["class"])
                    if "fund" in item:
                        key = (item["fund"], item["date"])
                        etf.setdefault(key, {"origin": item["origin"], "decisions": 0})
                        seen_pairs.add(key)
                    elif "session" in item:
                        entry = sessions.setdefault(item["session"], {"hours": {}, "decisions": 0})
                        if "hour" in item:
                            entry["hours"][item["hour"]] = item["origin"]
                        seen_sessions.add(item["session"])
                    elif "day" in item:
                        entry = liquidation_days.setdefault(item["day"], {"origin": item["origin"], "decisions": 0})
                        if "hour" in item:
                            liquidation_hours[item["hour"]] = item["origin"]
                            entry["origin"] = "UNOBSERVED_HOURS"
                        seen_days.add(item["day"])
                    elif "prior_time" in item or item["origin"] == "NO_PRIOR_OBSERVATION":
                        open_interest[decision["decision_at"]] = {k: v for k, v in item.items() if k != "class"}
        classes.update(seen_classes)
        rules.update(seen_rules)
        for key in seen_pairs:
            etf[key]["decisions"] += 1
        for day in seen_days:
            liquidation_days[day]["decisions"] += 1
        for session in seen_sessions:
            sessions[session]["decisions"] += 1
    setups: dict[str, dict[str, Counter]] = {}
    for decision in decisions:
        for setup, found in decision.get("setups", {}).items():
            entry = setups.setdefault(setup, {"first": Counter(), "codes": Counter(), "missing": Counter(), "undetermined": Counter()})
            entry["first"][found["first"]] += 1
            entry["codes"].update(found["codes"])
            entry["missing"].update(item["input"] for item in found["missing_inputs"])
            entry["undetermined"].update(item["input"] for item in found["undetermined_inputs"])
    etf_by_fund: Counter = Counter(fund for fund, _ in etf)
    etf_by_month: Counter = Counter(day[:7] for _, day in etf)
    worst = sorted(etf.items(), key=lambda item: (-item[1]["decisions"], item[0]))[:10]
    return {
        "decisions": len(decisions),
        "outcomes": _counter(Counter(d["outcome"] for d in decisions)),
        "no_trade_reasons": _counter(Counter("+".join(d["reasons"]) for d in decisions if d["outcome"] == ec.OUTCOME_NO_TRADE)),
        "incomplete_components": _counter(Counter(c for d in unevaluable for c in d["incomplete"])),
        "component_combinations": _counter(Counter("+".join(sorted(d["incomplete"])) for d in unevaluable)),
        "decisions_by_class": _counter(classes),
        "decisions_by_rule": _counter(rules),
        "etf": {
            "missing_fund_days": len(etf),
            "missing_fund_days_by_origin": _counter(Counter(entry["origin"] for entry in etf.values())),
            "missing_fund_days_by_fund": _counter(etf_by_fund),
            "missing_fund_days_by_month": dict(sorted(etf_by_month.items())),
            "first_missing_day": min((day for _, day in etf), default=None),
            "last_missing_day": max((day for _, day in etf), default=None),
            "most_decisions": [{"fund": fund, "date": day, **entry} for (fund, day), entry in worst],
        },
        "liquidation": {
            "days": len(liquidation_days),
            "days_by_origin": _counter(Counter(entry["origin"] for entry in liquidation_days.values())),
            "unobserved_hours": len(liquidation_hours),
            "unobserved_hours_by_origin": _counter(Counter(liquidation_hours.values())),
            "day_list": [{"day": day, **entry} for day, entry in sorted(liquidation_days.items())],
        },
        "price_sessions": [
            {"session": session, "decisions": entry["decisions"], "hours": dict(sorted(entry["hours"].items()))}
            for session, entry in sorted(sessions.items())
        ],
        "open_interest_prior": [{"decision_at": key, **value} for key, value in sorted(open_interest.items())],
        "setups": {
            setup: {
                "first_code": _counter(entry["first"]),
                "codes": _counter(entry["codes"]),
                "missing_inputs": _counter(entry["missing"]),
                "undetermined_inputs": _counter(entry["undetermined"]),
            }
            for setup, entry in sorted(setups.items())
        },
        "untraced": [
            {"decision_at": d["decision_at"], "component": name, **item}
            for d in decisions
            for name, component in sorted(d["incomplete"].items())
            for item in component["untraced"]
        ],
        "disagreements": [{"decision_at": d["decision_at"], "disagreements": d["disagreements"]} for d in decisions if d["disagreements"]],
    }


# --- the report, its markdown and the public index ---------------------------------------------------


def build_report(identity: Mapping[str, Any], venues: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    return {
        "diagnosis_version": DIAGNOSIS_VERSION,
        "ticket": TICKET,
        "evidence_class": EVIDENCE_CLASS,
        "prohibited_uses": list(PROHIBITED_USES),
        "holdout": HOLDOUT_STATUS,
        "identity": dict(identity),
        "classes": list(CLASSES),
        "origins": dict(sorted(ORIGIN_CLASS.items())),
        "rules": dict(sorted(RULES.items())),
        "derived": {component: dict(sorted(codes.items())) for component, codes in sorted(DERIVED.items())},
        "positioning_replayed": "at every decision with its decision bar, once per instant for every venue (review F4)",
        "venues": {venue: dict(venues[venue]) for venue in sorted(venues)},
    }


def publication_refusals(report: Mapping[str, Any]) -> list[str]:
    """Every replay must agree with its ledger row; untraced causes are listed, not refused (the ticket)."""

    return [
        f"{venue}: {len(entry['summary']['disagreements'])} decision(s) disagree with the ledger"
        for venue, entry in report["venues"].items()
        if entry["summary"]["disagreements"]
    ]


def _table(header: Sequence[str], rows: Sequence[Sequence[Any]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    lines += ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows]
    return lines


def report_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        f"# RBT-007A diagnosis ({report['diagnosis_version']})",
        "",
        f"**Evidence class:** {report['evidence_class']}. **Holdout:** {report['holdout']}.",
        "",
        "**Prohibited uses:**",
        *[f"- {use}" for use in report["prohibited_uses"]],
        "",
        "Every decision was replayed through the frozen composer and agreed with its RBT-007 ledger row; "
        "positioning was replayed at every decision with its decision bar, once per instant for every venue.",
        "",
        "## Definitions",
        *[f"- **{rule}**: {text}" for rule, text in report["rules"].items()],
    ]
    for venue, entry in report["venues"].items():
        summary = entry["summary"]
        lines += ["", f"## {venue}", "", f"{summary['decisions']} decisions."]
        lines += ["", *_table(("Outcome", "Decisions"), list(summary["outcomes"].items()))]
        lines += ["", *_table(("No-trade reason", "Decisions"), list(summary["no_trade_reasons"].items()))]
        lines += ["", *_table(("Incomplete component", "Unevaluable decisions"), list(summary["incomplete_components"].items()))]
        lines += ["", *_table(("Incomplete components together", "Decisions"), list(summary["component_combinations"].items()))]
        lines += ["", *_table(("Class of a traced observation", "Decisions"), list(summary["decisions_by_class"].items()))]
        lines += ["", *_table(("Definition", "Decisions"), list(summary["decisions_by_rule"].items()))]
        etf = summary["etf"]
        lines += [
            "",
            f"**ETF flows.** {etf['missing_fund_days']} distinct missing fund-days, {etf['first_missing_day']} to "
            f"{etf['last_missing_day']}.",
            "",
            *_table(("Origin", "Fund-days"), list(etf["missing_fund_days_by_origin"].items())),
            "",
            *_table(("Fund", "Fund-days"), list(etf["missing_fund_days_by_fund"].items())),
            "",
            *_table(("Month", "Fund-days"), list(etf["missing_fund_days_by_month"].items())),
            "",
            *_table(("Fund", "Day", "Origin", "Decisions it leaves incomplete"), [
                (item["fund"], item["date"], item["origin"], item["decisions"]) for item in etf["most_decisions"]
            ]),
        ]
        liquidation = summary["liquidation"]
        lines += [
            "",
            f"**Liquidation percentile.** {liquidation['days']} distinct previous days; {liquidation['unobserved_hours']} "
            "unobserved hours.",
            "",
            *_table(("Day origin", "Days"), list(liquidation["days_by_origin"].items())),
            "",
            *_table(("Hour origin", "Hours"), list(liquidation["unobserved_hours_by_origin"].items())),
        ]
        if summary["price_sessions"]:
            lines += ["", "**Absent price sessions.**", "", *_table(("Session", "Missing hours", "Decisions"), [
                (item["session"], len(item["hours"]), item["decisions"]) for item in summary["price_sessions"]
            ])]
        if summary["open_interest_prior"]:
            lines += ["", "**Open-interest prior.**", "", *_table(("Decision", "Prior", "Origin"), [
                (item["decision_at"], item.get("prior_time"), item["origin"]) for item in summary["open_interest_prior"]
            ])]
        for setup, found in summary["setups"].items():
            lines += ["", f"**Setup {setup}** on decisions without a setup (first code).", "",
                      *_table(("First code", "Decisions"), list(found["first_code"].items()))]
            if found["missing_inputs"] or found["undetermined_inputs"]:
                lines += ["", *_table(("Input", "Missing on decisions", "Undetermined on decisions"), [
                    (name, found["missing_inputs"].get(name, 0), found["undetermined_inputs"].get(name, 0))
                    for name in sorted(set(found["missing_inputs"]) | set(found["undetermined_inputs"]))
                ])]
        lines += ["", f"Untraced causes: {len(summary['untraced'])}. Disagreements with the ledger: {len(summary['disagreements'])}."]
    return "\n".join(lines) + "\n"


def public_index(report: Mapping[str, Any], files: Mapping[str, bytes]) -> dict[str, Any]:
    """The value-free index: digests, sizes, process counts, statuses and commits only (ruling 1)."""

    venues = {}
    for venue, entry in report["venues"].items():
        summary = entry["summary"]
        venues[venue] = {
            "decisions_examined": summary["decisions"],
            "untraced": len(summary["untraced"]),
            "ledger_disagreements": len(summary["disagreements"]),
        }
    return {
        "index_version": INDEX_VERSION,
        "ticket": TICKET,
        "evidence_class": EVIDENCE_CLASS,
        "prohibited_uses": list(PROHIBITED_USES),
        "holdout": HOLDOUT_STATUS,
        "identity": dict(report["identity"]),
        "files": {name: {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data)} for name, data in sorted(files.items())},
        "venues": venues,
        "private_repository_commit": None,
    }


def report_files(report: Mapping[str, Any]) -> dict[str, bytes]:
    return {REPORT_FILE: canonical_json_bytes(report), REPORT_MARKDOWN_FILE: report_markdown(report).encode("utf-8")}


# --- loading the frozen evidence and RBT-007's ledgers ---------------------------------------------------


def rbt007_ledgers(store_root: Path, repository: Path, venues: Sequence[str]) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    """RBT-007's private ledgers, each byte-identical to the file its committed public index binds."""

    from btc_predictor.research_backtest import runner_report as rr

    index_bytes = (repository / prereg.ARTIFACT_DIRECTORY / rr.INDEX_FILE).read_bytes()
    index = json.loads(index_bytes)
    ledgers = {}
    for venue in venues:
        name = rr.ledger_file(venue)
        bound = index["files"].get(name)
        path = store_root / prereg.ARTIFACT_DIRECTORY.name / name
        data = path.read_bytes() if path.is_file() and not path.is_symlink() else None
        if bound is None or data is None or hashlib.sha256(data).hexdigest() != bound["sha256"] or len(data) != bound["size"]:
            raise DiagnosisRefused("LEDGER_REFUSED", f"{name} is not the file RBT-007's public index binds")
        record = json.loads(data)
        if record.get("venue") != venue:
            raise DiagnosisRefused("LEDGER_REFUSED", f"{name} is not {venue}'s ledger")
        ledgers[venue] = record["entry_rows"]
    return ledgers, {"index_sha256": hashlib.sha256(index_bytes).hexdigest(), "identity": index["identity"]}


def unobserved_hour_origins(records: Sequence[Mapping[str, Any]]) -> dict[datetime, str]:
    """Each unobserved hour of a verified Kraken hour-evidence file, by why: a reported incident, or no execution.

    ``SOURCE_UNAVAILABLE`` marks an hour overlapping a reported incident or one
    with no execution of any type (``backfill_kraken``); an observed hour is
    left out.
    """

    from btc_predictor.research.prospective_integration_corpus import LIQUIDATION_OBSERVED_FEED_STATUSES

    origins = {}
    for record in records:
        if record["feed_status"] in LIQUIDATION_OBSERVED_FEED_STATUSES:
            continue
        start = datetime.fromisoformat(record["hour_start"])
        if record["incident"]:
            origins[start] = "KRAKEN_REPORTED_INCIDENT"
        elif record["execution_count"] == 0:
            origins[start] = "NO_EXECUTION_IN_HOUR"
        else:
            raise DiagnosisRefused("EVIDENCE_REFUSED", f"hour {record['hour_start']} is unobserved with executions and no incident")
    return origins


def unit_binding(items: Sequence[tuple[str, Mapping[str, Any]]]) -> dict[str, Any]:
    """A source's units bound as the dataset build binds them in its evidence record: each completion marker's digest."""

    markers = [[unit, hashlib.sha256(canonical_json_bytes(marker)).hexdigest()] for unit, marker in items]
    return {
        "unit_count": len(items),
        "first_unit": items[0][0],
        "last_unit": items[-1][0],
        "done_sha256": hashlib.sha256(canonical_json_bytes(markers)).hexdigest(),
    }


def load_source_evidence(store: Any, venues: Sequence[str], *, frozen: Any, units: Callable[[str], Sequence[str]] | None = None) -> SourceEvidence:
    """The frozen evidence the traces classify against, each file proven as the build proves it.

    ``frozen`` is the runner's loaded dataset (``runner.load_frozen_inputs``): the dataset read here must be that
    very one, so the evidence classifies the inputs the replay reads (re-review RR2).
    """

    from btc_predictor.research.prospective_integration_corpus import (
        LIQUIDATION_OBSERVED_FEED_STATUSES,
        LIQUIDATION_PERCENTILE_MIN_OBSERVATIONS,
        LIQUIDATION_PERCENTILE_WINDOW_DAYS,
    )
    from btc_predictor.research_backtest import backfill_coinglass as coinglass
    from btc_predictor.research_backtest import backfill_kraken as kraken
    from btc_predictor.research_backtest import backfill_run as run
    from btc_predictor.research_backtest import dataset_build as build

    # Review F1: the collection evidence must be exactly what the frozen dataset was built from. The private commit
    # binds the dataset directory only, so the build's evidence record (every unit's completion marker) is compared
    # with the one BUILD.json stores, as verify_dataset's evidence_unchanged does.
    evidence = build.load_build_evidence(store, units=units)
    stored = build.load_dataset(store)
    # Re-review RR2: this second read of the dataset must give the public index the runner checked its own read
    # against; that index holds BUILD.json's digest and its evidence record, so both reads are of one build.
    if hashlib.sha256(build.dataset_index_bytes(stored, private_commit=frozen.private_commit)).hexdigest() != frozen.index_sha256:
        raise DiagnosisRefused("EVIDENCE_REFUSED", "the dataset read again is not the frozen dataset the runner loaded")
    frozen_evidence = stored.record["evidence"]
    if canonical_json_bytes(dict(evidence.record)) != canonical_json_bytes(frozen_evidence):
        raise DiagnosisRefused("EVIDENCE_REFUSED", "the collection evidence is not the evidence the frozen dataset was built from")

    found = store.completed("coinglass-etf", "all")
    if found is None:
        raise DiagnosisRefused("EVIDENCE_REFUSED", "the CoinGlass unit does not verify")
    if unit_binding([("all", found[0])]) != frozen_evidence["units"]["coinglass-etf"]:
        raise DiagnosisRefused("EVIDENCE_REFUSED", "the CoinGlass unit read is not the one the frozen dataset was built from")
    flow = run.coinglass_proven(found[1])[0]
    etf_days: dict[date, dict[str, bool]] = {}
    for entry in coinglass._envelope(flow, "the flow history", coinglass.FLOW_DATE_KEYS):
        day = coinglass._trading_day(entry["timestamp"], "a flow day", flow.first_day, flow.last_day)
        etf_days[day] = {item["etf_ticker"]: item.get("flow_usd") is not None for item in entry["etf_flows"]}

    withheld = evidence.withheld_hours
    hours: dict[datetime, str] = {}
    for hour in evidence.liquidation_hours:
        if hour.hour_start in withheld:
            hours[hour.hour_start] = "WITHHELD_RULING_16"
    unavailable_days = sorted(
        {hour.hour_start.date() for hour in evidence.liquidation_hours if hour.feed_status not in LIQUIDATION_OBSERVED_FEED_STATUSES}
    )
    built_hours: dict[date, list[Any]] = {}
    for hour in evidence.liquidation_hours:
        built_hours.setdefault(hour.hour_start.date(), []).append(hour)
    for day in unavailable_days:
        unit = store.completed("kraken-liquidations", day.isoformat())
        if unit is None:
            raise DiagnosisRefused("EVIDENCE_REFUSED", f"kraken-liquidations {day} does not verify")
        files = unit[1]
        summary = build._summary(files, f"kraken-liquidations {day}")
        size = build._declared_size(summary.get("evidence_size"))
        data = None if size is None else build._gunzip(files[build.HOUR_EVIDENCE_FILE], size)
        if data is None:
            raise DiagnosisRefused("EVIDENCE_REFUSED", f"kraken-liquidations {day}: its hour evidence does not verify")
        day_hours = kraken.parse_liquidation_hour_evidence(data, expected_sha256=summary.get("evidence_sha256"))  # proves the bytes
        if day_hours != tuple(built_hours.get(day, ())):
            # Review F1: re-read for its origins, the day must be the one the checked build evidence read; each hour's
            # evidence digest covers its whole record, so the incident and execution count read below are the build's.
            raise DiagnosisRefused("EVIDENCE_REFUSED", f"kraken-liquidations {day}: its hour evidence is not the one the frozen dataset was built from")
        for start, origin in unobserved_hour_origins(json.loads(data)["hours"]).items():
            hours.setdefault(start, origin)  # a withheld hour keeps its ruling
    all_days = sorted({hour.hour_start.date() for hour in evidence.liquidation_hours})
    datasets = build.build_replay_datasets(build.frozen_rows(stored), evidence)
    if datasets.manifests() != stored.manifests:
        raise DiagnosisRefused("EVIDENCE_REFUSED", "the frozen inputs do not rebuild the stored manifests")
    history = {day.observation_date: day.history_observation_count for day in datasets.extended.liquidation_days}
    still_missing = {}
    for venue in venues:
        listed = evidence.record["still_missing_hours"].get(venue.lower()) or []
        still_missing[venue] = frozenset(datetime.fromisoformat(hour.replace("Z", "+00:00")) for hour in listed)
    return SourceEvidence(
        etf_days=etf_days,
        liquidation_hours=hours,
        liquidation_evidence_days=(all_days[0], all_days[-1]) if all_days else None,
        liquidation_history=history,
        liquidation_window_days=int(LIQUIDATION_PERCENTILE_WINDOW_DAYS),
        liquidation_minimum=int(LIQUIDATION_PERCENTILE_MIN_OBSERVATIONS),
        still_missing_hours=still_missing,
    )


# --- the command ---------------------------------------------------------------------------------------


def require_code(repository: Path, frozen_commit: str, run_commit: str, *, pycache_prefix: str | None = None) -> dict[str, Any]:
    """The loaded owners and composers are the frozen commit's, and the runner's helpers RBT-007's run commit's.

    In the launcher's process ``pycache_prefix`` is its empty private cache: every repository module must have been
    compiled from its source into it (review F3).
    """

    import sys

    from btc_predictor.research_backtest import runner

    paths = runner.frozen_code_paths(repository, list(sys.modules.items()), pycache_prefix=pycache_prefix)
    mine = (Path("btc_predictor") / "research_backtest" / "diagnosis.py").as_posix()
    frozen_paths = [path for path in paths if path != mine]
    mismatches = runner.frozen_code_mismatches(repository, frozen_commit, frozen_paths)
    if mismatches:
        raise DiagnosisRefused("FROZEN_CODE_REFUSED", f"{len(mismatches)} file(s) differ from {frozen_commit[:7]}: {mismatches[:5]}")
    runner_paths = [(Path("btc_predictor") / "research_backtest" / name).as_posix() for name in runner.RUNNER_MODULES]
    mismatches = runner.frozen_code_mismatches(repository, run_commit, runner_paths)
    if mismatches:
        raise DiagnosisRefused("FROZEN_CODE_REFUSED", f"the runner differs from RBT-007's run commit {run_commit[:7]}: {mismatches}")
    return {"frozen_code_files_checked": len(frozen_paths), "runner_files_checked": len(runner_paths)}


def private_output_directory(out: Path, repository: Path) -> Path:
    """The private directory for the value-bearing reports, resolved (review F2).

    Never the public repository, a directory inside it or one holding it, so a
    value-bearing report can never land in a public path; a symbolic link is
    followed before the check.
    """

    directory, public = Path(out).expanduser().resolve(), Path(repository).resolve()
    if directory == public or public in directory.parents or directory in public.parents:
        raise DiagnosisRefused("OUTPUT_REFUSED", "the private output directory must lie outside the public repository")
    return directory


def _require_fresh(directory: int, names: Sequence[str]) -> None:
    """Nothing at any destination in the open ``directory``: no file, no link (a dangling one included) and no
    left partial file, each looked at without following it (review F7, re-review RR1)."""

    for name in names:
        for entry in (name, f"{name}.partial"):
            if prereg._status(directory, entry) is not None:
                raise DiagnosisRefused("OUTPUT_REFUSED", f"nothing published: {entry} already exists, as a file or a link")


def _open_private_directory(private: Path, repository: Path) -> int:
    """The private directory, made if absent and opened without following a link at its name (re-review RR1).

    The public repository check (review F2) is made again on the very directory opened, as the kernel names it,
    so the reports are written where that check looked, whatever ``private`` named.
    """

    import os

    private_output_directory(private, repository)
    private.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(private, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError:
        raise DiagnosisRefused("OUTPUT_REFUSED", f"{private} is not a real directory") from None
    try:
        private_output_directory(Path(os.readlink(f"/proc/self/fd/{descriptor}")), repository)
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor


def _require_in_place(public: int, directory: int, *, private: Path, repository: Path) -> None:
    """Both directories held are still where publication was asked to write (code re-review CR1).

    A directory renamed once opened takes every file written through it along. So the public artifact directory,
    opened once more from the root, must be the very directory held; and the private directory held must still
    be the directory at ``private``, looked at without following a link at its name, and still lie outside the
    public repository, as the kernel names it. A rename after the last check is the check-then-act residual.
    """

    import os

    again = prereg._open_artifact_directory(repository)
    try:
        moved = prereg._identity(os.fstat(again)) != prereg._identity(os.fstat(public))
    finally:
        os.close(again)
    if moved:
        raise DiagnosisRefused("OUTPUT_REFUSED", "nothing published: the public artifact directory moved during the publication")
    try:
        requested = prereg._identity(os.stat(private, follow_symlinks=False))
    except OSError:
        requested = None
    if requested != prereg._identity(os.fstat(directory)):
        raise DiagnosisRefused("OUTPUT_REFUSED", "nothing published: the private output directory moved during the publication")
    private_output_directory(Path(os.readlink(f"/proc/self/fd/{directory}")), repository)


def _open_unnamed(directory: int) -> int:
    """A new unnamed file in the open ``directory``, opened as RBT-006's freeze writer opens it, with its refusal.

    Publication registers it before its first byte is written (code re-review CR5); that writer's own helper,
    which writes before returning, closes a file whose write failed without emptying it.
    """

    import errno
    import os

    try:
        return os.open(".", os.O_TMPFILE | os.O_RDWR, 0o644, dir_fd=directory)
    except OSError as error:
        if error.errno in (errno.EOPNOTSUPP, errno.EISDIR):
            raise prereg._refuse("FREEZE_DESTINATION_REFUSED", "the artifact directory's filesystem has no unnamed temporary files") from None
        raise


def _write_all(descriptor: int, data: bytes) -> None:
    """Every byte of ``data`` into the open file, as RBT-006's freeze writer writes it."""

    import os

    view = memoryview(data)
    while view:
        view = view[os.write(descriptor, view) :]


def _identity_before_writing(descriptor: int, name: str) -> tuple[int, int]:
    """The device and inode of a file just opened, read before its first byte is written (code re-review CR6).

    Kept, they name the file if it cannot be emptied, wherever another writer put it; unreadable, publication
    refuses before writing anything.
    """

    import os

    try:
        return prereg._identity(os.fstat(descriptor))
    except OSError as error:
        raise DiagnosisRefused("OUTPUT_REFUSED", f"nothing published: the device and inode of {name} could not be read: {error}") from None


EMPTYING_ATTEMPTS = 3  # code re-review CR4: per file, before it is named as still holding its bytes


def _empty(files: Sequence[tuple[str, int, tuple[int, int]]]) -> None:
    """Empty every file this publication wrote, through the descriptor it holds (code re-review CR3).

    Wherever another writer moved or linked one of them, the file keeps no bytes; an empty file may remain where
    it was put. Each is tried up to ``EMPTYING_ATTEMPTS`` times, carrying on past an error or an interrupt, and
    every file is tried (code re-review CR4); the first error is then raised. A file the operating system refused
    to empty on every attempt, and whose size shows it is not empty, still holds its bytes: the error names each
    such file with its device and inode, read before its first byte was written (code re-review CR6), so it can
    be found and removed, the residual the owner accepted. One whose size cannot be read is named as one that may
    still hold its bytes; one found empty is not named (code re-review CR7).
    """

    import os

    errors: list[BaseException] = []
    kept: list[str] = []
    for name, descriptor, (device, inode) in files:
        for _attempt in range(EMPTYING_ATTEMPTS):
            try:
                os.ftruncate(descriptor, 0)
                break
            except BaseException as error:  # tried again, and the rest still emptied; the error is raised after
                errors.append(error)
        else:  # code re-review CR7: named only if it is not verified empty
            try:
                holding = os.fstat(descriptor).st_size != 0
            except BaseException as error:  # its size unread: named as one that may still hold its bytes
                errors.append(error)
                kept.append(f"{name} may still hold its bytes: device {device}, inode {inode}")
            else:
                if holding:
                    kept.append(f"{name} still holds its bytes: device {device}, inode {inode}")
    if errors:
        for note in kept:
            errors[0].add_note(note)
        for other in errors[1:]:
            errors[0].add_note(f"emptying also failed: {other!r}")
        raise errors[0]


def publish(files: Mapping[str, bytes], index: bytes, *, private: Path, repository: Path) -> None:
    """Write the private files, then the public index into the repository's artifact directory, all or nothing.

    Every destination is checked, through the very directory written into, before anything is written (review
    F7). Each file is then written unnamed and linked to its name, as RBT-006's reviewed freeze writer does: a
    link never replaces or follows anything, and no partial file is ever named (re-review RR1). Each is held, and
    registered for the cleanup below, before its first byte is written (code re-review CR5). Success needs
    every name to be still this publication's file with its bytes, and both directories to be still where they
    were asked for, checked before the first write and after the last file's check (code re-review CR1); on any
    refusal or error until then, every file it placed that is still its own is removed, in both directories
    (re-review RR3). A writer that swaps one of those very names between that check and the removal loses its
    file: the residual the owner accepted for RBT-006. Each file must also have no other link at the end, and
    once that rollback has run, every file this publication wrote is emptied through the descriptor it holds,
    so one moved or linked elsewhere by another writer keeps no bytes (code re-review CR3). Each is tried up to
    three times; a file the operating system refuses to empty on every attempt is named, with its device and
    inode, in the error raised (code re-review CR4), read before its first byte (code re-review CR6), unless its
    size shows it empty (code re-review CR7). A writer reading the bytes while the publication runs,
    changing anything after the last check, or a file the operating system will not empty, is beyond any
    writer's reach.

    Each file is held open until the end, so its identity cannot pass to another file, and every descriptor is
    then closed, past a failed close. A failed close after a complete publication is raised with every file at
    its requested name, the freeze writer's rule (RBT-006's N7, adopted for code re-review CR2).
    """

    import os
    from contextlib import ExitStack

    try:
        with ExitStack() as held:  # every descriptor is closed, after any rollback; a failed close is raised after
            public = prereg._open_artifact_directory(repository)
            held.callback(os.close, public)
            _require_fresh(public, [INDEX_FILE])
            directory = _open_private_directory(private, repository)
            held.callback(os.close, directory)
            _require_fresh(directory, sorted(files))
            placed: list[tuple[int, str, int, tuple[int, int]]] = []
            try:
                _require_in_place(public, directory, private=private, repository=repository)
                for where, name, data in [(directory, name, files[name]) for name in sorted(files)] + [(public, INDEX_FILE, index)]:
                    descriptor = _open_unnamed(where)
                    held.callback(os.close, descriptor)
                    identity = _identity_before_writing(descriptor, name)  # CR6: unreadable, nothing is written
                    placed.append((where, name, descriptor, identity))  # before its first byte (CR5): a fault at any point after is rolled back and emptied
                    _write_all(descriptor, data)
                    prereg._link(where, descriptor, name)
                contents = {**files, INDEX_FILE: index}
                for where, name, descriptor, _ in placed:
                    if not prereg._is_own(where, name, descriptor, contents[name]):
                        raise DiagnosisRefused("OUTPUT_REFUSED", f"nothing published: {name} changed during the publication")
                    if os.fstat(descriptor).st_nlink != 1:
                        raise DiagnosisRefused("OUTPUT_REFUSED", f"nothing published: {name} was linked elsewhere during the publication")
                _require_in_place(public, directory, private=private, repository=repository)
            except BaseException:
                try:
                    try:
                        prereg._roll_back(public, [(name, descriptor) for where, name, descriptor, _ in placed if where == public], {INDEX_FILE: index})
                    finally:  # the private files are removed even past a failed public rollback
                        prereg._roll_back(directory, [(name, descriptor) for where, name, descriptor, _ in placed if where == directory], files)
                finally:  # after the rollback, which tells its own files by their bytes; even past a failed one
                    _empty([(name, descriptor, identity) for _, name, descriptor, identity in placed])
                raise
    except prereg.PreregistrationRefused as refusal:
        raise DiagnosisRefused("OUTPUT_REFUSED", f"nothing published: {refusal}") from None


def _refusals() -> tuple[type[Exception], ...]:
    from btc_predictor.research_backtest.backfill_sources import BackfillRefused
    from btc_predictor.research_backtest.dataset_reader import DatasetBuildRefused
    from btc_predictor.research_backtest.replay_inputs import ReplayInputRefused
    from btc_predictor.research_backtest.runner import RunnerRefused

    return (DiagnosisRefused, RunnerRefused, DatasetBuildRefused, BackfillRefused, ReplayInputRefused, prereg.PreregistrationRefused, ec.EntryComposerError)


def main(argv: Sequence[str] | None = None, *, out: Callable[[str], None] = print) -> int:
    import argparse

    from btc_predictor.research_backtest import runner

    if not runner.fresh_bytecode_process():
        # review F3: as the runner, never from an ordinary process, whose startup has already run
        out(f"refused: FROZEN_CODE_REFUSED: start the diagnosis with {LAUNCHER}, which starts Python isolated, without site and with an empty bytecode cache")
        return 2

    from btc_predictor.config.strategy import load_strategy_config
    from btc_predictor.research_backtest import backfill_run as run
    from btc_predictor.research_backtest import dataset_build as build

    parser = argparse.ArgumentParser(prog="diagnosis", description=__doc__.splitlines()[0])
    parser.add_argument("--store", required=True, help="a clone of the private repository at the dataset's commit, with RBT-007's files")
    parser.add_argument("--out", required=True, help="the private directory the diagnosis's files are written to")
    parser.add_argument("--workers", type=int, default=1, help="processes replaying the positioning step, once per instant for every venue")
    args = parser.parse_args(argv)
    REFUSALS = _refusals()
    try:
        prefix = runner.require_fresh_bytecode()  # review F3: the launcher's cache and environment, before any git runs
        repository = build.PUBLIC_REPOSITORY
        private_out = private_output_directory(Path(args.out), repository)
        code = build.code_commit(repository)  # refuses uncommitted tracked changes
        preregistration = runner.read_preregistration(repository)
        champion = load_strategy_config()
        runner.verify_preregistration(preregistration, champion)
        store = run.EvidenceStore(Path(args.store).expanduser(), public_repository=repository)
        frozen = runner.load_frozen_inputs(store)
        runner.verify_preregistration(preregistration, champion, frozen)
        venues = [venue for venue in ("BITSTAMP", "COINBASE", "BITFINEX") if venue in frozen.inputs]
        ledgers, rbt007 = rbt007_ledgers(store.root, repository, venues)
        bound = rbt007["identity"]
        if bound.get("private_dataset_commit") != frozen.private_commit or bound.get("dataset_index_sha256") != frozen.index_sha256:
            raise DiagnosisRefused("LEDGER_REFUSED", "RBT-007's ledgers were not run on the loaded dataset")
        evidence = load_source_evidence(store, venues, frozen=frozen)
        require_code(repository, preregistration["code_commit"], bound["run_code_commit"], pycache_prefix=prefix)  # every module so far
        windows = runner.evaluation_windows(preregistration)
        schedule = prereg.decision_schedule()
        instants_by_venue = {venue: [instant for instant in schedule if windows[venue][0] <= instant <= windows[venue][1]] for venue in venues}
        shared_inputs = require_shared_positioning_inputs({venue: frozen.inputs[venue] for venue in venues})
        every_instant = sorted({instant for instants in instants_by_venue.values() for instant in instants})
        out(f"positioning: {len(every_instant)} instants, {args.workers} worker(s)")
        positioning = replay_positioning_everywhere(
            shared_inputs, every_instant, evidence, strategy_config=champion, workers=args.workers, progress=out
        )
        results = {}
        for venue in venues:
            instants = instants_by_venue[venue]
            out(f"{venue}: {len(instants)} decisions")
            results[venue] = diagnose_venue(
                frozen.inputs[venue], ledgers[venue], instants, evidence, strategy_config=champion, positioning=positioning, progress=out
            )
        checked = require_code(repository, preregistration["code_commit"], bound["run_code_commit"], pycache_prefix=prefix)  # all of them
        identity = {
            "code_commit": code,
            "frozen_code_commit": preregistration["code_commit"],
            "rbt007_run_code_commit": bound["run_code_commit"],
            "private_dataset_commit": frozen.private_commit,
            "dataset_index_sha256": frozen.index_sha256,
            "rbt007_index_sha256": rbt007["index_sha256"],
            **checked,
        }
        report = build_report(identity, results)
        refusals = publication_refusals(report)
        if refusals:
            raise DiagnosisRefused("PUBLICATION_REFUSED", f"nothing published: {refusals}")
        files = report_files(report)
        publish(files, canonical_json_bytes(public_index(report, files)), private=private_out, repository=repository)
    except REFUSALS as refused:
        out(f"refused: {refused}")
        return 2
    out(f"diagnosis written: {sorted(files)} (private), {INDEX_FILE} (public)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
