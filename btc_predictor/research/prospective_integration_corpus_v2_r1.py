"""POSTP1-001V2R1 stage 5b: the parent and entry point of ``PROSPECTIVE_INTEGRATION_CORPUS_V2_R1``.

Design references: the brief's F1-F5 and D1-D4, V2's six acceptance obligations, Q57, Q58, Q60 and,
after the stage-5b review, Q61-Q63.

The parent binds every child by the digest of its exact canonical payload, from one registry:

- the thirteen R1 contracts, one per module;
- the scientific-closure binding: the drift manifest (each bound file against ``946e393`` under the
  reviewed drift table, and each R1 module's own file, this one's included), the closure's values
  and the runtime, each as verified;
- the acceptance graph (Q57), persisted whole as canonical compact JSON (Q60), its replay record and
  the closure matrix computed from that replay;
- the semantic diff from V1;
- the acceptance obligations: V2's six and the eight items F1-F5, each shown by the witnesses the
  replay checked on the recomputed tracks and sources (Q62, Q63), tied to the graph itself.

Every file is produced as its exact text. The restore check replays the persisted acceptance graph
itself, regenerates every file from that replay and compares each persisted file byte for byte,
in a directory holding exactly the expected files. The build, the freeze and the restore check run
in the launched corpus process (``python -I -S -B prospective_r1_launch.py build``, ``freeze <dir>``
or ``restore <dir>``), after ``verify_environment``, and the loaded-module census runs again after
construction and after replay. The writer refuses a path that exists. Nothing here collects,
connects or reads a database.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping

from btc_predictor.research import prospective_integration_corpus as _v1
from btc_predictor.research import prospective_r1_acceptance as A
from btc_predictor.research import prospective_r1_bars as B
from btc_predictor.research import prospective_r1_calendar as K
from btc_predictor.research import prospective_r1_capture as C
from btc_predictor.research import prospective_r1_chronology as X
from btc_predictor.research import prospective_r1_composition as M
from btc_predictor.research import prospective_r1_drift as D
from btc_predictor.research import prospective_r1_etf as E
from btc_predictor.research import prospective_r1_ledger as L
from btc_predictor.research import prospective_r1_liquidation as Q
from btc_predictor.research import prospective_r1_metrics as T
from btc_predictor.research import prospective_r1_reference as R
from btc_predictor.research import prospective_r1_sql as S
from btc_predictor.research import us_equity_market_closures_v2 as _t2

# ---------------------------------------------------------------------------
# Identity
# ---------------------------------------------------------------------------

PROTOCOL_VERSION = "PROSPECTIVE_INTEGRATION_CORPUS_V2_R1"
PROTOCOL_SCHEMA_VERSION = "PROSPECTIVE_INTEGRATION_CORPUS_V2_R1_PROTOCOL_DEFINITION_V1"
PROTOCOL_STATUS = "FROZEN_PRE_DATA_CORRECTED_PARENT_V2_R1_AWAITING_EXACT_HASH_XHIGH_REVIEW"
FINAL_CLASSIFICATION = "PROSPECTIVE_INTEGRATION_CORPUS_V2_R1_READY_FOR_XHIGH_REVIEW"
CERTIFICATION_STATE = "NOT_CERTIFIED_PENDING_INDEPENDENT_EXACT_HASH_XHIGH_REVIEW"
CERTIFICATION_AUTHORITY = (
    "Only an independent exact-hash xHigh review may certify R1. This module may classify itself no higher than "
    f"{FINAL_CLASSIFICATION}."
)
PROGRAM_TICKET = "POSTP1-001V2R1"
WORKSTREAM = _v1.WORKSTREAM
WORKSTREAM_NAME = _v1.WORKSTREAM_NAME

OUTPUT_NAMESPACE = "prospective_evidence/prospective_integration_corpus_v2_r1"
PROTOCOL_FILENAME = "protocol_definition.json"
REPORT_FILENAME = "PROSPECTIVE_INTEGRATION_CORPUS_V2_R1_REPORT.md"
GRAPH_CHILD = "acceptance_graph"

DIGEST_FIELD = M.DIGEST_FIELD
CLOSURE_BINDING_VERSION = "PROSPECTIVE_R1_SCIENTIFIC_CLOSURE_BINDING_V1"
SEMANTIC_DIFF_VERSION = "PROSPECTIVE_R1_SEMANTIC_DIFF_FROM_V1_V1"
OBLIGATIONS_VERSION = "PROSPECTIVE_R1_ACCEPTANCE_OBLIGATIONS_V1"
OBLIGATIONS_RULE = (
    "each obligation's facts are the witnesses the replay checked on the recomputed tracks and sources (Q62), and its "
    "check ties them to what the persisted graph itself shows; the build refuses when any obligation is not shown"
)

COLLECTION_AUTHORIZED = False
COLLECTION_ENTRY_REQUIREMENT = (
    "Collection stays NOT AUTHORIZED. It needs this corpus certified by its exact-hash xHigh review; sufficiency "
    "governance (POSTP1-003) reissued against this corpus hash and certified by its own exact-hash independent xHigh "
    "review, as V1 and V2 require (S5B-3); the reviewed capture plan instance (Q31), the reviewed ETF roster (Q47), "
    "an authorized reference instance (RR4) and POSTP1-004's reviewed implementation of the capture contract (Q9)."
)
SUFFICIENCY_GOVERNANCE_ISSUED_HERE = False

# ---------------------------------------------------------------------------
# Lineage: V1 certified and V2 failed stay immutable, neither edited nor rehashed
# ---------------------------------------------------------------------------

V1_DEFINITION_SHA256 = "8915d991fde536450a959a350f1a619544289ea0b9544f308b184cf7fbfac7d7"
V1_CERTIFICATION = "POSTP1-002R5 PASS"
V1_CLASSIFICATION_NOW = "IMMUTABLE_CERTIFIED_LINEAGE_COLLECTION_AUTHORITY_UNCHANGED_UNTIL_R1_REVIEW_PASS"
V1_CLASSIFICATION_AFTER_R1_PASS = "SUPERSEDED_PRE_COLLECTION_BY_CORRECTED_V2_R1"
V2_DEFINITION_SHA256 = "488251df7bc1b49f801caa0dc28eb5224836574b154db9e4a70d4be670ec0b6d"
V2_REVIEW = "POSTP1-002V2 FAIL: five findings, read as the eight items F1, F2, F3, F4a-F4d and F5 (D4)"
V2_CLASSIFICATION = "IMMUTABLE_FAILED_PRE_DATA_CANDIDATE"
T1_DEFINITION_SHA256 = "2292388e4a91c1617275ac20ed9d6b45e4b9678525c020e1ccc6fc36a01d1710"
T1_REVIEW = "POSTP1-002V2A-T1 PASS"

# ---------------------------------------------------------------------------
# The semantic diff's frozen commitment: V1's Stage-B gates, transcribed (D1, F5)
# ---------------------------------------------------------------------------

# compared with V1's live gate authority and metric contracts, never with a second reading of them,
# so an upstream change cannot agree with itself
_FROZEN_STAGE_B_GATES: dict[str, dict[str, Any]] = {
    "cross_market_confirmed_stop_preservation_rate": {
        "cadence": "STOP_HOURLY",
        "direction": "minimum",
        "evidence_owner": "btc_predictor.research.prospective_integration_corpus.classify_stop_event",
        "hard": True,
        "statistic": "rate",
        "threshold": "1.0",
        "universe": "CROSS_MARKET_CONFIRMED_STOP_EVENTS",
    },
    "gap_through_stop_consensus_agreement_rate": {
        "cadence": "STOP_HOURLY",
        "direction": "minimum",
        "evidence_owner": "btc_predictor.research.prospective_integration_corpus.classify_stop_event",
        "hard": True,
        "statistic": "rate",
        "threshold": "0.99",
        "universe": "GAP_THROUGH_STOP_EVENTS",
    },
    "isolated_venue_stop_suppression_rate": {
        "cadence": "STOP_HOURLY",
        "direction": "minimum",
        "evidence_owner": "btc_predictor.research.prospective_integration_corpus.classify_stop_event",
        "hard": True,
        "statistic": "rate",
        "threshold": "0.95",
        "universe": "ISOLATED_VENUE_STOP_EVENTS",
    },
    "regime_classification_disagreement_rate": {
        "cadence": "STRATEGY_DAILY",
        "direction": "maximum",
        "evidence_owner": "btc_predictor.features.regime.calculate_regime_classification",
        "hard": True,
        "statistic": "rate",
        "threshold": "0.02",
        "universe": "REGIME_EVALUABLE_DECISION_TIMES",
    },
    "risk_size_p95_relative_difference": {
        "cadence": "STRATEGY_DAILY",
        "direction": "maximum",
        "evidence_owner": "btc_predictor.risk.sizing.calculate_initial_position_size",
        "hard": True,
        "statistic": "nearest_rank_p95_of_the_absolute_relative_differences",
        "threshold": "0.10",
        "universe": "SIZING_EVALUABLE_DECISION_TIMES",
    },
    "setup_classification_disagreement_rate": {
        "cadence": "STRATEGY_DAILY",
        "direction": "maximum",
        "evidence_owner": "btc_predictor.features.setup",
        "hard": True,
        "statistic": "rate",
        "threshold": "0.01",
        "universe": "SETUP_EVALUABLE_DECISION_TIMES",
    },
    "trade_action_disagreement_rate": {
        "cadence": "STRATEGY_DAILY",
        "direction": "maximum",
        "evidence_owner": "btc_predictor.research.prospective_integration_corpus.TRADE_ACTION_COMPARISON_OWNER_V1",
        "hard": True,
        "statistic": "rate",
        "threshold": "0.01",
        "universe": "ACTION_EVALUABLE_DECISION_TIMES",
    },
    "trade_eligibility_disagreement_rate": {
        "cadence": "STRATEGY_DAILY",
        "direction": "maximum",
        "evidence_owner": "btc_predictor.research.prospective_integration_corpus.TRADE_ELIGIBILITY_COMPOSITE_OWNER_V1",
        "hard": True,
        "statistic": "rate",
        "threshold": "0.01",
        "universe": "ELIGIBILITY_EVALUABLE_DECISION_TIMES",
    },
}

# each owner ruling that completes, scopes or restates V1's semantics, with the bound place that
# carries it: ("child", name, key) is a key of a bound child, ("module", name) a bound R1 module
SCOPED_CHANGE = "SCOPED_CHANGE_TO_V1"
COMPLETION = "COMPLETES_A_CONTRACT_V1_LEAVES_OPEN"
RESTATES = "RESTATES_V1"
BINDING = "BINDS_AN_AUTHORITY"
RULING_KINDS = (BINDING, COMPLETION, RESTATES, SCOPED_CHANGE)
_CAPTURE = "btc_predictor.research.prospective_r1_capture"
RULINGS: tuple[tuple[str, str, str, tuple[tuple[str, ...], ...]], ...] = (
    ("Q1", COMPLETION, "each family keeps its certified selection; a family without a V1 completeness verifier takes "
     "its expected set from its frozen cadence schedule, as a capture census",
     (("child", "capture_contract", "census_order"), ("child", "capture_contract", "schedule_kinds"),
      ("child", "sql_projection_contract", "families"))),
    ("Q2", COMPLETION, "the ETF window ends at the most recent completed US trading session before the decision date",
     (("child", "calendar_contract", "endpoint_rule"),)),
    ("Q3", COMPLETION, "the daily composition is wired from V1's contract text and the Phase-1 owners' public functions",
     (("child", "composition_contract", "order"), ("child", "composition_contract", "producers"))),
    ("Q4", BINDING, "the drift check binds 946e393 and the scientific closure",
     (("child", "drift_contract", "baseline_commit"), ("child", "drift_contract", "baseline_sha256"),
      ("child", "drift_contract", "bound_files"), ("child", "drift_contract", "closure_modules"))),
    ("Q5", COMPLETION, "R1's own composition wiring, not EPIC Y's composers",
     (("child", "composition_contract", "order"), ("child", "composition_contract", "producers"))),
    ("Q6", COMPLETION, "a versioned capture plan, and an observation captured only with a trusted persistence record "
     "committed before the decision",
     (("child", "capture_contract", "plan_schema_version"), ("child", "capture_contract", "trust_obligation"),
      ("child", "capture_contract", "attempt_schema_version"))),
    ("Q7", COMPLETION, "a frozen, dated ETF roster: a fund is required for every session of its life, and a launch or a "
     "closure needs a new roster version",
     (("child", "etf_contract", "roster_schema_version"), ("child", "etf_contract", "roster_fund_fields"),
      ("child", "etf_contract", "unplanned_rule"), ("child", "etf_contract", "refusal_causes"))),
    ("Q8", COMPLETION, "simultaneous long setups in a fixed order; a geometry conflict trades nothing",
     (("child", "composition_contract", "long_setup_order"), ("child", "composition_contract", "order"),
      ("child", "composition_contract", "producers"))),
    ("Q9", COMPLETION, "a typed capture-and-cutoff contract: positive, adverse and failure records, and a receipt per cutoff",
     (("child", "capture_contract", "attempt_kinds"), ("child", "capture_contract", "capture_outcomes_in_order"),
      ("child", "capture_contract", "receipt_schema_version"), ("child", "capture_contract", "receipt_interval"))),
    ("Q10", COMPLETION, "each ETF window takes a per-window cohort", (("child", "etf_contract", "cohort_rule"),)),
    ("Q11", RESTATES, "the bearish-distribution setup is compared and never executed",
     (("child", "composition_contract", "order"), ("child", "composition_contract", "setups"))),
    ("Q12", RESTATES, "warmup is prospective only, as V1 freezes it", (("child", "bars_contract", "edge_rules"),)),
    ("Q13", RESTATES, "late raw inputs follow V1's rule: only an earlier decision's derived output is fixed",
     (("child", "bars_contract", "edge_rules"),)),
    ("Q14", COMPLETION, "management timing: one intent per decision, EXIT > TRIM > TRAIL/ADD", (("child", "composition_contract", "order"),)),
    ("Q15", BINDING, "R1 binds the closure table T2", (("child", "drift_contract", "drift_table"), ("child", "ledger_contract", "genesis"))),
    ("Q16", COMPLETION, "no measured move is passed", (("child", "composition_contract", "producers"),)),
    ("Q17", RESTATES, "a suppressed-only difference is an action disagreement",
     (("child", "metric_layer_contract", "daily_metrics"), ("child", "composition_contract", "order"))),
    ("Q18", BINDING, "successor closure tables bind at use", (("child", "ledger_contract", "successor_rule_version"),)),
    ("Q19", COMPLETION, "the level families are swings and breakouts",
     (("child", "composition_contract", "producers"), ("child", "composition_contract", "order"), ("child", "bars_contract", "edge_rules"))),
    ("Q20", SCOPED_CHANGE, "V1's setup universe leaves out the bearish detector's two ownerless short-only flags",
     (("child", "composition_contract", "setup_evaluability_rule"), ("child", "composition_contract", "order"),
      ("child", "composition_contract", "producers"))),
    ("Q21", COMPLETION, "reward tier 3 stays empty", (("child", "composition_contract", "producers"),)),
    ("Q22", BINDING, "an append-only closure-table release ledger, committed in the receipts",
     (("child", "ledger_contract", "selection_rule"), ("child", "ledger_contract", "continuity_rule"),
      ("child", "ledger_contract", "digest_order"))),
    ("Q23", COMPLETION, "the local high is the trailing 52-week high distance, sign flipped", (("child", "composition_contract", "producers"),)),
    ("Q24", COMPLETION, "severe crowding is the CROWDING flag",
     (("child", "composition_contract", "producers"), ("child", "composition_contract", "order"))),
    ("Q25", SCOPED_CHANGE, "a detector missing only event times that a resolved False flag makes inapplicable is evaluable, "
     "NOT_DETECTED", (("child", "composition_contract", "setup_evaluability_rule"), ("child", "composition_contract", "order"))),
    ("Q26", BINDING, "a release is admitted by a review PASS, and an amendment sets its epoch's baseline",
     (("child", "ledger_contract", "admission_rule"), ("child", "ledger_contract", "continuity_rule"),
      ("child", "ledger_contract", "epoch_rule"))),
    ("Q27", COMPLETION, "the capitulation episode and its confirmation", (("child", "composition_contract", "producers"),)),
    ("Q28", RESTATES, "a late hour is classified at the daily decision's cutoff, following Q13", (("child", "bars_contract", "edge_rules"),)),
    ("Q29", COMPLETION, "a liquidation tie refuses the hour, as V1's CVD and market-cap selectors do",
     (("child", "liquidation_contract", "selection_rule"), ("child", "liquidation_contract", "selection_causes"),
      ("child", "liquidation_contract", "selection_outcomes"))),
    ("Q31", COMPLETION, "the capture plan instance binds at use", (("child", "capture_contract", "plan_instance_rule"),)),
    ("Q32", COMPLETION, "pre-epoch inputs are outside every census scope", (("module", _CAPTURE),)),
    ("Q33", COMPLETION, "the liquidation and session stores are complete from the genesis",
     (("module", "btc_predictor.research.prospective_r1_liquidation"), ("module", "btc_predictor.research.prospective_r1_bars"))),
    ("Q35", COMPLETION, "EPIC Y's composition rules adopted as EPIC X's own where EPIC X is silent",
     (("child", "composition_contract", "adopted_constants"),)),
    ("Q36", COMPLETION, "level volume is Bitstamp's, for both tracks",
     (("child", "reference_contract", "reference_volume_rule"), ("child", "composition_contract", "producers"))),
    ("Q37", COMPLETION, "the flow owner selects core ETF flow",
     (("child", "composition_contract", "order"), ("child", "composition_contract", "producers"))),
    ("Q38", COMPLETION, "SPOT_DOMINANCE's spot side is Bitstamp's",
     (("child", "reference_contract", "reference_volume_rule"), ("child", "composition_contract", "call_sites"))),
    ("Q39", SCOPED_CHANGE, "a flat track is pre-position: V1's NOT_PERMITTED for an open, closed or missed track applies "
     "only while a position is open, so a track flat after a close or a missed fill evaluates its next entry from a fresh "
     "WATCH lifecycle (Q61)",
     (("child", "composition_contract", "order"), ("child", "composition_contract", "producers"),
      ("child", "composition_contract", "eligibility_owner"))),
    ("Q40", COMPLETION, "WATCH is a ready setup in the WATCH band",
     (("child", "composition_contract", "order"), ("child", "composition_contract", "watch_bucket"))),
    ("Q41", SCOPED_CHANGE, "a detector whose only extra missing input is a geometry-caused reward/risk ratio is evaluable, "
     "NOT_DETECTED", (("child", "composition_contract", "setup_evaluability_rule"), ("child", "composition_contract", "order"))),
    ("Q42", COMPLETION, "the engine runs on the close clock, with intents handed over one bar later",
     (("child", "reference_contract", "engine_bar_rule"), ("child", "composition_contract", "order"),
      ("child", "composition_contract", "producers"), ("child", "metric_layer_contract", "evidence_beside"))),
    ("Q43", COMPLETION, "geometry before conviction, in the frozen executed order", (("child", "composition_contract", "order"),)),
    ("Q44", COMPLETION, "one perp-volume timeframe per plan", (("child", "composition_contract", "call_sites"),)),
    ("Q45", COMPLETION, "the chain source refuses a record it cannot hold as an isolated exact copy when first read",
     (("module", "btc_predictor.research.prospective_r1_chronology"),)),
    ("Q47", COMPLETION, "the ETF roster is synthetic now and a reviewed child later: the acceptance graph's roster is "
     "synthetic, and collection needs the reviewed roster",
     (("child", "etf_contract", "roster_schema_version"), ("child", "etf_contract", "roster_fund_fields"),
      ("child", "acceptance_contract", "evidence_class"), ("module", "btc_predictor.research.prospective_r1_etf"))),
    ("Q49", RESTATES, "an ETF publication day's windows are fixed at their origin, applying Q13",
     (("child", "etf_contract", "fixed_rule"), ("child", "calendar_contract", "history_rule"))),
    ("Q51", COMPLETION, "one shared epoch id", (("child", "calendar_contract", "epoch_rule"),)),
    ("Q52", COMPLETION, "unplanned records are audited out of scope",
     (("child", "etf_contract", "unplanned_rule"), ("child", "sql_projection_contract", "unplanned_rule"))),
    ("Q53", COMPLETION, "a record on an unsettled date is audited and supplies no values",
     (("module", "btc_predictor.research.prospective_r1_etf"), ("child", "calendar_contract", "session_rule"))),
    ("Q54", BINDING, "the material constants and effective defaults are bound by value",
     (("child", "drift_contract", "values_rule"), ("child", "drift_contract", "values_sha256"))),
    ("Q55", BINDING, "the trusted bootstrap is named",
     (("child", "drift_contract", "bootstrap_rule"), ("child", "drift_contract", "values_rule"))),
    ("Q56", BINDING, "Q54 reaches every value that can vary between launches", (("child", "drift_contract", "values_rule"),)),
    ("Q59", COMPLETION, "an unclassifiable stop slot with the quorum met is NOT_EVALUABLE, REQUIRED_INPUT_MISSING",
     (("child", "metric_layer_contract", "unclassifiable_rule"),)),
    ("Q62", COMPLETION, "the obligations are shown by witnesses checked at replay on the recomputed tracks and sources",
     (("child", "acceptance_contract", "witness_rule"), ("child", "acceptance_contract", "witness_schema_version"),
      ("child", "acceptance_contract", "certified_selectors"))),
    ("Q63", COMPLETION, "tier 1's chain-served records are V2_1's exact persisted history, tied per decision and owner",
     (("child", "acceptance_contract", "persisted_history_rule"),)),
    ("Q65", COMPLETION, "both tiers' records are persisted in the namespace, and tier 1 replays from its persisted history",
     (("child", "acceptance_contract", "persisted_history_rule"), ("child", "acceptance_contract", "persisted_children"),
      ("child", "acceptance_contract", "history_schema_version"))),
    ("Q66", COMPLETION, "tier 2 persists the input records its paired sizing opportunities bind, not all its inputs",
     (("child", "acceptance_contract", "persisted_history_rule"), ("child", "acceptance_contract", "persisted_children"))),
)
# Q61: each change to V1's semantics, with V1's own rule and the comparisons it reaches
SCOPED_CHANGE_SCOPES: dict[str, dict[str, str]] = {
    "Q20": {"v1_rule": "UNIVERSE_SETUP_EVALUABLE: both tracks hold the complete input set of all four setup detectors",
            "scope": "the setup universe and every comparison downstream of setup evaluability: setup, action, "
            "eligibility and sizing"},
    "Q25": {"v1_rule": "UNIVERSE_SETUP_EVALUABLE: both tracks hold the complete input set of all four setup detectors",
            "scope": "the setup universe and every comparison downstream of setup evaluability: setup, action, "
            "eligibility and sizing"},
    "Q39": {"v1_rule": "UNIVERSE_ELIGIBILITY_EVALUABLE: an open, closed or missed track is deterministically NOT_PERMITTED "
            "for a new entry",
            "scope": "the eligibility, action and sizing comparisons of a track flat after a close or a missed fill"},
    "Q41": {"v1_rule": "UNIVERSE_SETUP_EVALUABLE: both tracks hold the complete input set of all four setup detectors",
            "scope": "the setup universe and every comparison downstream of setup evaluability: setup, action, "
            "eligibility and sizing"},
}
# the rulings that govern the work, not its semantics
PROCESS_RULINGS: tuple[tuple[str, str], ...] = (
    ("Q30", "each stage is reviewed"),
    ("Q34", "stage 3 stays one stage"),
    ("Q46", "stage 3's review scope is bounded to a stated invariant"),
    ("Q48", "stage 4 is split into 4a and 4b"),
    ("Q50", "the EPIC Y guard names R1"),
    ("Q57", "the acceptance graph has two tiers"),
    ("Q58", "stage 5 is split into 5a and 5b"),
    ("Q60", "the acceptance graph is persisted whole, as canonical compact JSON"),
    ("Q61", "Q39 is recorded as a scoped change to V1, with V1's own rule and the comparisons it reaches"),
    ("Q64", "the witnesses' depth is bounded: exact identity with re-read sources and owner reruns, never a "
     "re-implementation of an owner's internals or of R1's reviewed census and selection code"),
)
RULING_COUNT = 66
_RULING_REFERENCE = re.compile(r"\bQ(\d+)\b")

# V2's six acceptance obligations (POSTP1-001V2), carried forward, and the eight items R1 corrects
V2_OBLIGATIONS: tuple[tuple[str, str], ...] = (
    ("V2_1", "every owner-specific warmup result is regenerated from exact persisted history rather than a Boolean"),
    ("V2_2", "an omitted qualifying or adverse observation cannot hide inside a self-hashed manifest"),
    ("V2_3", "every resulting portfolio state proves its exact predecessor record and the transition that produced it"),
    ("V2_4", "the root opening transition and active-stop membership are traversal results, not governance surrogates"),
    ("V2_5", "all eight Stage-B universe, comparability and denominator facts are replayable from the parent evidence"),
    ("V2_6", "no trading, source, metric, threshold, risk or stop-event science moves"),
)
R1_ITEMS: tuple[tuple[str, str], ...] = (
    ("F1", "the closure table owns market_holidays"),
    ("F2", "each family keeps its certified revision and selection rule"),
    ("F3", "quality is derived from the family's own evidence, never asserted"),
    ("F4a", "the closure matrix is a result of executed replays"),
    ("F4b", "the daily owners' outputs are rerun, never taken as asserted"),
    ("F4c", "the stop classification is rerun with V1's classifier"),
    ("F4d", "a paired sizing opportunity binds both references, both states and every scientific input"),
    ("F5", "drift is measured on the owners themselves"),
)

# ---------------------------------------------------------------------------
# The children
# ---------------------------------------------------------------------------

CONTRACT_CHILDREN: tuple[tuple[str, Callable[[], dict[str, Any]]], ...] = (
    ("acceptance_contract", A.acceptance_contract),
    ("bars_contract", B.bars_contract),
    ("calendar_contract", K.calendar_contract),
    ("capture_contract", C.capture_contract),
    ("chronology_contract", X.chronology_contract),
    ("composition_contract", M.composition_contract),
    ("drift_contract", D.drift_contract),
    ("etf_contract", E.etf_contract),
    ("ledger_contract", L.ledger_contract),
    ("liquidation_contract", Q.liquidation_contract),
    ("metric_layer_contract", T.metric_layer_contract),
    ("reference_contract", R.reference_contract),
    ("sql_projection_contract", S.sql_projection_contract),
)
DERIVED_CHILDREN: tuple[str, ...] = tuple(sorted((
    "acceptance_graph",
    "acceptance_obligations",
    "acceptance_replay_record",
    "metric_replay_closure_matrix",
    "scientific_closure_binding",
    "semantic_diff_v1_to_r1",
    # Q65, Q66: the persisted records, in the graph's canonical compact form (Q60)
    *A.HISTORY_CHILDREN,
)))
CANONICAL_CHILDREN: tuple[str, ...] = (GRAPH_CHILD, *A.HISTORY_CHILDREN)
CHILD_NAMES: tuple[str, ...] = tuple(sorted([name for name, _ in CONTRACT_CHILDREN] + list(DERIVED_CHILDREN)))
EXPECTED_FILES: tuple[str, ...] = tuple(sorted([f"{name}.json" for name in CHILD_NAMES] + [PROTOCOL_FILENAME, REPORT_FILENAME]))


class CorpusRefused(ValueError):
    """The parent cannot be built, written or restored as frozen."""


@dataclass(frozen=True)
class Corpus:
    """The parent and its children, each as the exact text persisted under its file name."""

    corpus_sha256: str
    files: tuple[tuple[str, str], ...]

    @property
    def protocol(self) -> dict[str, Any]:
        return json.loads(dict(self.files)[PROTOCOL_FILENAME])


def _json_child(name: str, payload: Mapping[str, Any]) -> dict[str, Any]:
    """A child as its JSON values, of exact types, copied."""

    try:
        return X.strict_json(json.loads(M.canonical_json(payload)), name)
    except (X.ChronologyRefused, M.CompositionRefused) as exc:
        raise CorpusRefused(f"the child {name} is not a canonical JSON record: {exc}") from exc


def _indented(payload: Mapping[str, Any]) -> str:
    return json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True, allow_nan=False) + "\n"


def _closure_binding() -> dict[str, Any]:
    """The scientific closure: every bound file against the baseline under the reviewed drift table and
    each R1 module's own file, as verified now; the runtime's frozen fields, as verified now; and the
    closure's values digests as this process's launch verified them, before any owner ran (Q54, Q56).
    They are not recomputed here: running the owners memoizes SQLAlchemy's own private state on the
    bound tables (``recheck_environment``). Outside a verified launch the binding refuses, with the
    drift refusal itself, which nothing converts (S5B-4)."""

    values = D.verified_values()
    drift = D.drift_manifest()
    runtime = D.verify_runtime()
    return M.sealed(
        {
            "baseline_commit": drift["baseline_commit"],
            "bound_files": dict(sorted(drift["bound_files"].items())),
            "drift_table_sha256": drift["drift_table_sha256"],
            "r1_files": dict(sorted(drift["r1_files"].items())),
            # the runtime's machine-independent fields only: those the frozen runtime defines
            "runtime": {field: runtime[field] for field in sorted(D.FROZEN_RUNTIME)},
            "schema_version": CLOSURE_BINDING_VERSION,
            "values_sha256_verified_at_launch": dict(sorted(values.items())),
        }
    )


def _key_exists(children: Mapping[str, Mapping[str, Any]], place: tuple[str, ...]) -> bool:
    if place[0] == "child":
        return len(place) == 3 and place[1] in children and place[2] in children[place[1]]
    return place[0] == "module" and len(place) == 2 and place[1] in D.R1_MODULES


_DIFF_PRODUCTS = ("acceptance_obligations", "semantic_diff_v1_to_r1")


def _citations(children: Mapping[str, Mapping[str, Any]]) -> dict[str, set[tuple[str, str]]]:
    """Each ruling a bound child cites, in any key or string value at any depth, and the child's
    top-level places citing it (S5B-6)."""

    found: dict[str, set[tuple[str, str]]] = {}

    def cite(text: str, place: tuple[str, str]) -> None:
        for number in _RULING_REFERENCE.findall(text):
            found.setdefault(f"Q{number}", set()).add(place)

    def walk(value: Any, place: tuple[str, str]) -> None:
        if isinstance(value, dict):
            for key, item in value.items():
                cite(key, place)
                walk(item, place)
        elif isinstance(value, list):
            for item in value:
                walk(item, place)
        elif isinstance(value, str):
            cite(value, place)

    for name, payload in children.items():
        for key, value in payload.items():
            cite(key, (name, key))
            walk(value, (name, key))
    return found


def _gate_rows(matrix: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, int]]:
    authority = _v1.historical_gate_authority()
    contracts = _v1.metric_evidence_contracts()["contracts"]
    if sorted(_FROZEN_STAGE_B_GATES) != sorted(_v1.TARGET_METRICS):
        raise CorpusRefused("the frozen Stage-B commitment does not cover V1's metric set exactly")
    changes = {"direction_changes": 0, "hard_role_changes": 0, "metric_intent_changes": 0, "threshold_changes": 0}
    rows = {}
    for metric in _v1.TARGET_METRICS:
        frozen = _FROZEN_STAGE_B_GATES[metric]
        gate, contract, row = authority[metric], contracts[metric], matrix["rows"][metric]
        changes["threshold_changes"] += int(gate["threshold"] != frozen["threshold"])
        changes["direction_changes"] += int(gate["direction"] != frozen["direction"])
        changes["hard_role_changes"] += int(gate["hard"] is not frozen["hard"])
        changes["metric_intent_changes"] += int(
            any(contract[field] != frozen[field] for field in ("cadence", "evidence_owner", "statistic", "universe"))
            or row["universe"] != frozen["universe"]
            or row["cadence"] != frozen["cadence"]
        )
        rows[metric] = dict(frozen)
    return rows, changes


def _semantic_diff(children: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """What R1 changes from V1, recomputed: V1's gates against the frozen commitment, R1's metric layer
    against V1's live contracts, the owners' drift, and every ruling against the bound place carrying it.
    Any change outside a scoped ruling refuses the build."""

    gates, changes = _gate_rows(children["metric_replay_closure_matrix"])
    layer = children["metric_layer_contract"]
    stop_event_changes = int(
        layer["v1_metric_contracts_sha256"] != _v1.metric_evidence_contracts()["definition_sha256"]
        or layer["v1_decision_universe_sha256"] != _v1.decision_universe_contract()["definition_sha256"]
        or layer["v1_stop_event_taxonomy_sha256"] != _v1.stop_event_taxonomy()["definition_sha256"]
        or layer["stop_classifier"] != _v1.STOP_EVENT_CLASSIFIER_OWNER
    )
    binding = children["scientific_closure_binding"]
    owner_drift = []
    for path in sorted(binding["bound_files"]):
        entry = D.DRIFT_TABLE.get(path)
        if entry is None:
            if binding["bound_files"][path] != D.BASELINE_SHA256.get(path):
                raise CorpusRefused(f"{path} differs from {D.BASELINE_COMMIT[:7]} outside the reviewed drift table")
            continue
        owner_drift.append({"change": entry["change"], "classification": entry["classification"], "path": path,
                            "reason": entry["reason"], "ticket": entry["ticket"]})
    # a material drift entry outside the closure table's own frozen files would move science
    owner_source_changes = sum(1 for item in owner_drift if item["classification"] == D.MATERIAL
                               and item["ticket"] != "POSTP1-001V2A-T2")
    # the children the diff is over: never its own product, nor the obligations derived from it
    citations = _citations({name: payload for name, payload in children.items() if name not in _DIFF_PRODUCTS})
    rulings, kinds, seen = [], {kind: [] for kind in RULING_KINDS}, set()
    for ruling, kind, statement, places in RULINGS:
        if kind not in RULING_KINDS or ruling in seen:
            raise CorpusRefused(f"the ruling {ruling} is listed twice or under an unknown kind")
        missing = [list(place) for place in places if not _key_exists(children, place)]
        if not places or missing:
            raise CorpusRefused(f"the ruling {ruling} names no bound place carrying it: {missing}")
        # S5B-6: every bound place citing the ruling is one of the places it names
        unnamed = sorted(citations.get(ruling, set()) - {(place[1], place[2]) for place in places if place[0] == "child"})
        if unnamed:
            raise CorpusRefused(f"the ruling {ruling} is cited by {[list(place) for place in unnamed]}, places it does not name")
        seen.add(ruling)
        kinds[kind].append(ruling)
        item = {"carried_by": [list(place) for place in places], "kind": kind, "ruling": ruling, "statement": statement}
        if kind == SCOPED_CHANGE:
            item.update(SCOPED_CHANGE_SCOPES.get(ruling, {}))
        rulings.append(item)
    process = [ruling for ruling, _ in PROCESS_RULINGS]
    accounted = seen | set(process)
    if len(accounted) != len(seen) + len(process) or accounted != {f"Q{number}" for number in range(1, RULING_COUNT + 1)}:
        raise CorpusRefused(f"every owner ruling Q1-Q{RULING_COUNT} is accounted for exactly once")
    if sorted(SCOPED_CHANGE_SCOPES) != sorted(kinds[SCOPED_CHANGE]) or any(
            sorted(entry) != ["scope", "v1_rule"] or not all(isinstance(text, str) and text.strip() for text in entry.values())
            for entry in SCOPED_CHANGE_SCOPES.values()):
        raise CorpusRefused("each scoped change states V1's own rule and the comparisons it reaches (Q61)")
    # S5B-R1-8: a process ruling governs the work and carries no semantics, so no bound child cites it
    cited_process = sorted(set(citations) & set(process), key=lambda name: int(name[1:]))
    if cited_process:
        raise CorpusRefused(f"a bound child cites the process rulings {cited_process}, which carry no semantics")
    uncounted = sorted(set(citations) - accounted, key=lambda name: int(name[1:]))
    if uncounted:
        raise CorpusRefused(f"a bound child cites rulings the semantic diff does not account for: {uncounted}")
    families = {
        "acquisition_source_changes": owner_source_changes,
        "decision_rule_changes": owner_source_changes,
        "feature_formula_changes": owner_source_changes,
        "metric_intent_changes": changes["metric_intent_changes"],
        "risk_changes": owner_source_changes,
        "stage_b_direction_changes": changes["direction_changes"],
        "stage_b_hard_role_changes": changes["hard_role_changes"],
        "stage_b_threshold_changes": changes["threshold_changes"],
        "stop_event_definition_changes": stop_event_changes + owner_source_changes,
    }
    moved = sorted(name for name, count in families.items() if count)
    if moved:
        raise CorpusRefused(f"R1 moves no trading, source, metric, threshold, risk or stop-event science, but found {moved}")
    return M.sealed(
        {
            "baseline_commit": D.BASELINE_COMMIT,
            "changes": families,
            "owner_drift": owner_drift,
            "owner_source_changes": owner_source_changes,
            "process_rulings": [{"ruling": ruling, "statement": statement} for ruling, statement in PROCESS_RULINGS],
            "rule": "V1's gates are compared with the frozen commitment, never with a second reading of V1; every bound "
            "file is its baseline or a reviewed drift entry; every ruling names the bound places carrying it, every "
            "place citing it among them, and every ruling a bound child cites, in a key or a value, is accounted for. "
            "Only the scoped changes, each with its ruling, V1's own rule and the comparisons it reaches, change V1's "
            "semantics; any other change refuses",
            "rulings": rulings,
            "rulings_by_kind": kinds,
            "schema_version": SEMANTIC_DIFF_VERSION,
            "scoped_changes": kinds[SCOPED_CHANGE],
            "stage_b_gates": gates,
            "target_metrics": list(_v1.TARGET_METRICS),
        }
    )


def _graph_counts(tier: Mapping[str, Any]) -> dict[str, Any]:
    """What a tier of the persisted graph itself shows, to tie each witness to the graph it was
    computed from."""

    evidence = tier["metric_evidence"]
    stops = evidence["stop_slots"]
    return {
        "classified_stop_slots": sum(1 for slot in stops if slot["anchor"] is not None and slot["anchor"]["classification"] is not None),
        "daily_slots": len(evidence["daily_slots"]),
        "entry_counts": {role: tier["chronologies"][role]["entry_count"] for role in sorted(tier["chronologies"])},
        "heads": {role: tier["chronologies"][role]["head_sha256"] for role in sorted(tier["chronologies"])},
        "sizing_opportunities": sum(1 for slot in evidence["daily_slots"]
                                    if slot["metrics"][_v1.RISK_SIZE_METRIC]["in_denominator"] is True),
        "stop_active_members": sum(1 for slot in stops
                                   if all(record["universe_path"][1] == [T.STOP_ACTIVE, True] for record in slot["metrics"].values())),
        "stop_slots": len(stops),
    }


def _obligations(children: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """Each obligation with the bound children showing it, the facts the replay's witnesses computed
    on the recomputed tracks and sources (Q62, Q63), and its check. Each check also ties the witness
    to what the persisted graph itself shows, so a witness record of another graph refuses."""

    try:
        return _obligation_record(children)
    except (KeyError, TypeError, IndexError) as exc:
        raise CorpusRefused(f"the replay record holds no complete obligation witnesses: {type(exc).__name__}: {exc}") from exc


def _obligation_record(children: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    matrix, record = children["metric_replay_closure_matrix"], children["acceptance_replay_record"]
    graph, diff = children[GRAPH_CHILD], children["semantic_diff_v1_to_r1"]
    contract = children["acceptance_contract"]
    rows = matrix["rows"]
    chain, evaluable = A.TIER_CHAIN, A.TIER_EVALUABLE
    daily = [metric for metric in _v1.TARGET_METRICS if rows[metric]["cadence"] == "STRATEGY_DAILY"]
    agreed = all(record["tiers"][tier]["replayed_and_agreed"] is True for tier in A.TIERS)
    witness = {tier: record["tiers"][tier]["obligation_witnesses"] for tier in A.TIERS}
    persisted = {tier: record["tiers"][tier]["persisted_history"] for tier in A.TIERS}  # Q65, Q66
    shown = {tier: _graph_counts(graph["tiers"][tier]) for tier in A.TIERS}
    if record["graph_sha256"] != graph[DIGEST_FIELD] or any(witness[tier]["schema_version"] != A.WITNESS_VERSION for tier in A.TIERS):
        raise CorpusRefused("the obligation witnesses are not this graph's replay's")
    history, census = witness[chain]["history"], witness[chain]["census"]
    stage4 = graph["tiers"][chain]["chain_evidence"]["stage4_records"]
    outcomes = census["key_outcomes"]
    ledger, calendar = children["ledger_contract"], children["calendar_contract"]
    genesis = ledger["genesis"]["entry"]["payload"]["definition_sha256"]
    facts = {
        "V2_1": {"persisted_history": history, "persisted_records": persisted[chain], "tier_1_daily_decisions": shown[chain]["daily_slots"],
                 "tier_1_daily_slots_excluded": {metric: rows[metric]["tiers"][chain]["excluded_slots"] for metric in daily},
                 "tier_1_stage4_records": len(stage4)},
        "V2_2": {"census": {key: census[key] for key in ("accounted_attempts", "admitted_attempts", "censuses", "key_outcomes",
                                                         "scope_keys")},
                 "families": sorted(census["families"]),
                 "persisted": {key: persisted[chain][key] for key in ("attempts", "censuses", "native_records", "receipts")}},
        "V2_3": {"chains": {tier: witness[tier]["chains"] for tier in A.TIERS}, "graph_heads": {tier: shown[tier]["heads"] for tier in A.TIERS},
                 "persisted": {tier: {key: persisted[tier][key] for key in ("digests_resolved", "entries", "pre_slot_states", "references")}
                               for tier in A.TIERS}},
        "V2_4": {"stops": {tier: {key: witness[tier]["stops"][key] for key in ("anchors_verified", "openings", "stop_active_members",
                                                                               "stop_active_non_members", "stop_slots")} for tier in A.TIERS},
                 "graph_stop_active_members": {tier: shown[tier]["stop_active_members"] for tier in A.TIERS}},
        "V2_5": {"replayable_ratio": matrix["replayable_ratio"], "replay_sha256": matrix["replay_sha256"]},
        "V2_6": {"changes": diff["changes"], "scoped_changes": diff["scoped_changes"]},
        "F1": {"calendar_genesis_sha256": calendar["genesis_definition_sha256"], "ledger_genesis_sha256": genesis,
               "t2_definition_sha256": _t2.DEFINITION_SHA256},
        "F2": {"families": {family: {key: item[key] for key in ("certified_selectors", "decisions", "selector_decided", "scope_outcomes")}
                            for family, item in sorted(census["families"].items())}},
        "F3": {"eligible_keys": outcomes.get(C.OUTCOME_ELIGIBLE_USABLE, 0) + outcomes.get(C.OUTCOME_ELIGIBLE_UNUSABLE, 0),
               "keys_rederived": census["keys_rederived"], "scope_keys": census["scope_keys"],
               "selections_identified": census["selections_identified"]},
        "F4a": {"graph_sha256": matrix["graph_sha256"], "replayable_count": matrix["replayable_count"]},
        "F4b": {"tier_2_daily_slots_included": {metric: rows[metric]["tiers"][evaluable]["included_slots"] for metric in daily}},
        "F4c": {"classifier": witness[evaluable]["stops"]["classifier"],
                "reruns_agreed": {tier: witness[tier]["stops"]["classifier_reruns_agreed"] for tier in A.TIERS},
                "reruns_by_class": {tier: witness[tier]["stops"]["classifier_reruns_by_class"] for tier in A.TIERS}},
        "F4d": {"opportunities_bound": {tier: witness[tier]["sizing"]["opportunities_bound"] for tier in A.TIERS},
                "binding": witness[evaluable]["sizing"]["binding"],
                "persisted_sizing_inputs": persisted[evaluable]["sizing_opportunities"],
                "input_digests_resolved_by_rerun": persisted[evaluable]["input_digests_resolved_by_rerun"]},
        "F5": {"baseline_commit": diff["baseline_commit"], "owner_source_changes": diff["owner_source_changes"]},
    }
    decisions = shown[chain]["daily_slots"]
    met = {
        "V2_1": agreed and decisions > 0 and history["decisions"] == len(stage4) == decisions
        and history["input_ties"] == 2 * decisions and history["family_ties"] == 4 * history["input_ties"]
        and history["owner_censuses"] == history["input_ties"] and history["shared_ties"] == 7 * history["input_ties"]
        and history["owner_results_typed"] > 0 and history["owner_results_incomplete"] > 0
        and all(count > 0 for count in facts["V2_1"]["tier_1_daily_slots_excluded"].values())
        # Q65: tier 1 ran on its persisted history, under the frozen head, with every decision's inputs persisted
        and persisted[chain]["source"] == A.PERSISTED_CHAIN_SOURCE
        and persisted[chain]["authorized_head_sha256"] == contract["tiers"][chain]["authorized_head_sha256"] == A.CHAIN_AUTHORIZED_HEAD_SHA256
        and persisted[chain]["track_inputs"] == history["input_ties"] and persisted[chain]["shared_inputs"] == decisions
        and persisted[chain]["native_records"] > 0 and persisted[chain]["receipts"] > 0
        # XR1-R1-1: the fixed liquidation days its inputs read are persisted, and tier 1 reruns nothing
        and persisted[chain]["liquidation_days"] > 0 and persisted[chain]["references"][A.REFERENCE_RERUN] == 0,
        "V2_2": agreed and sorted(census["families"]) == list(C.FAMILIES) and census["censuses"] == len(C.FAMILIES) * decisions
        and census["admitted_attempts"] == census["accounted_attempts"] > 0 and sum(outcomes.values()) == census["scope_keys"]
        == census["keys_rederived"]
        and all(outcomes.get(name, 0) > 0 for name in (C.OUTCOME_ELIGIBLE_USABLE, C.OUTCOME_ADVERSE, C.OUTCOME_FAILED, C.OUTCOME_UNATTEMPTED))
        and persisted[chain]["censuses"] == census["censuses"] and persisted[chain]["attempts"] > 0,
        "V2_3": agreed and all(
            witness[tier]["chains"][role]["entries"] == witness[tier]["chains"][role]["links_verified"] == shown[tier]["entry_counts"][role]
            and witness[tier]["chains"][role]["head_sha256"] == shown[tier]["heads"][role] == record["tiers"][tier]["chronology_heads"][role]
            and witness[tier]["chains"][role]["transitions_identified"] == witness[tier]["chains"][role]["transitions_appended"]
            and witness[tier]["chains"][role]["cash_reconciled"] == shown[tier]["entry_counts"][role]
            == witness[tier]["chains"][role]["navs_marked"] + witness[tier]["chains"][role]["absent_bars_carried"]
            for tier in A.TIERS for role in shown[tier]["heads"])
        and all(witness[evaluable]["chains"][role]["transitions_appended"] > 0 for role in shown[evaluable]["heads"])
        and all(persisted[tier]["entries"][role] == shown[tier]["entry_counts"][role] for tier in A.TIERS for role in shown[tier]["heads"])
        and all(persisted[tier]["digests_resolved"] > 0 for tier in A.TIERS)
        # XR1-R1-1: every digest classified and resolved, tier 2's reruns exactly Q66's input digests
        and all(persisted[tier]["references"][A.REFERENCE_RECORD] > 0 for tier in A.TIERS)
        and persisted[evaluable]["references"][A.REFERENCE_RERUN] == persisted[evaluable]["input_digests_resolved_by_rerun"],
        "V2_4": agreed and all(
            witness[tier]["stops"]["stop_slots"] == shown[tier]["stop_slots"] == shown[tier]["entry_counts"][A.CONTROL]
            and witness[tier]["stops"]["stop_active_members"] == shown[tier]["stop_active_members"]
            == witness[tier]["stops"]["anchors_verified"] for tier in A.TIERS)
        and witness[evaluable]["stops"]["stop_active_members"] > 0 and witness[evaluable]["stops"]["stop_active_non_members"] > 0
        and all(opening is not None for opening in witness[evaluable]["stops"]["openings"].values()),
        "V2_5": matrix["replayable_count"] == len(_v1.TARGET_METRICS),
        "V2_6": not any(diff["changes"].values()),
        "F1": genesis == calendar["genesis_definition_sha256"] == _t2.DEFINITION_SHA256,
        "F2": agreed and contract["certified_selectors"] == {family: item["certified_selectors"] for family, item in census["families"].items()}
        and all(item["selector_decided"] > 0 for item in census["families"].values()),
        "F3": agreed and facts["F3"]["keys_rederived"] == facts["F3"]["scope_keys"] > 0 and facts["F3"]["eligible_keys"] > 0
        and facts["F3"]["selections_identified"] > 0,
        "F4a": matrix["graph_sha256"] == graph[DIGEST_FIELD] and matrix["replay_sha256"] == record[DIGEST_FIELD],
        "F4b": all(count > 0 for count in facts["F4b"]["tier_2_daily_slots_included"].values()),
        "F4c": agreed and facts["F4c"]["classifier"] == _v1.STOP_EVENT_CLASSIFIER_OWNER == children["metric_layer_contract"]["stop_classifier"]
        and all(facts["F4c"]["reruns_agreed"][tier] == shown[tier]["classified_stop_slots"] for tier in A.TIERS)
        and facts["F4c"]["reruns_agreed"][evaluable] > 0,
        "F4d": agreed and all(facts["F4d"]["opportunities_bound"][tier] == shown[tier]["sizing_opportunities"] for tier in A.TIERS)
        and facts["F4d"]["opportunities_bound"][evaluable] > 0
        and facts["F4d"]["persisted_sizing_inputs"] == facts["F4d"]["opportunities_bound"][evaluable],
        "F5": diff["owner_source_changes"] == 0,
    }
    shown_by = {
        "V2_1": ["acceptance_replay_record", GRAPH_CHILD, A.CHAIN_HISTORY, "acceptance_contract", "metric_replay_closure_matrix"],
        "V2_2": ["acceptance_replay_record", A.CHAIN_HISTORY, "capture_contract", "acceptance_contract"],
        "V2_3": ["acceptance_replay_record", GRAPH_CHILD, A.CHAIN_HISTORY, A.EVALUABLE_HISTORIES[A.CONTROL],
                 A.EVALUABLE_HISTORIES[A.CANDIDATE], "chronology_contract"],
        "V2_4": ["acceptance_replay_record", GRAPH_CHILD, "chronology_contract", "metric_layer_contract"],
        "V2_5": ["acceptance_replay_record", "metric_replay_closure_matrix"],
        "V2_6": ["scientific_closure_binding", "semantic_diff_v1_to_r1"],
        "F1": ["calendar_contract", "ledger_contract", "etf_contract"],
        "F2": ["acceptance_replay_record", "acceptance_contract", "capture_contract", "sql_projection_contract"],
        "F3": ["acceptance_replay_record", "capture_contract"],
        "F4a": ["acceptance_replay_record", "metric_replay_closure_matrix"],
        "F4b": ["composition_contract", "metric_layer_contract", "metric_replay_closure_matrix"],
        "F4c": ["acceptance_replay_record", GRAPH_CHILD, "metric_layer_contract"],
        "F4d": ["acceptance_replay_record", GRAPH_CHILD, A.SIZING_INPUTS, "metric_layer_contract"],
        "F5": ["drift_contract", "scientific_closure_binding", "semantic_diff_v1_to_r1"],
    }
    unmet = sorted(name for name, holds in met.items() if not holds)
    if unmet:
        raise CorpusRefused(f"the acceptance obligations {unmet} are not shown")
    items = [{"fact": facts[name], "obligation": name, "shown_by": shown_by[name], "statement": statement}
             for name, statement in V2_OBLIGATIONS + R1_ITEMS]
    return M.sealed({"obligations": items, "rule": OBLIGATIONS_RULE, "schema_version": OBLIGATIONS_VERSION})


def _children(replayed: A.AcceptanceReplay) -> dict[str, dict[str, Any]]:
    children: dict[str, dict[str, Any]] = {name: _json_child(name, builder()) for name, builder in CONTRACT_CHILDREN}
    children[GRAPH_CHILD] = _json_child(GRAPH_CHILD, replayed.graph)
    for name, record in replayed.histories.items():
        children[name] = _json_child(name, record)
    children["acceptance_replay_record"] = _json_child("acceptance_replay_record", replayed.record)
    children["metric_replay_closure_matrix"] = _json_child("metric_replay_closure_matrix", A.metric_replay_closure_matrix(replayed))
    children["scientific_closure_binding"] = _json_child("scientific_closure_binding", _closure_binding())
    children["semantic_diff_v1_to_r1"] = _json_child("semantic_diff_v1_to_r1", _semantic_diff(children))
    children["acceptance_obligations"] = _json_child("acceptance_obligations", _obligations(children))
    if tuple(sorted(children)) != CHILD_NAMES:
        raise CorpusRefused("the children are exactly the registry's")
    for name, payload in children.items():
        if DIGEST_FIELD in payload:
            body = {key: value for key, value in payload.items() if key != DIGEST_FIELD}
            if payload[DIGEST_FIELD] != M.digest(body):
                raise CorpusRefused(f"the child {name} does not reproduce its own digest")
    return children


@D.pinned
def protocol_definition(children: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """The parent, binding each child by the digest of its exact canonical payload."""

    if tuple(sorted(children)) != CHILD_NAMES:
        raise CorpusRefused(f"the parent binds exactly the children {list(CHILD_NAMES)}")
    v1 = _v1.protocol_definition()
    if v1["definition_sha256"] != V1_DEFINITION_SHA256:
        raise CorpusRefused("V1's certified parent no longer reproduces its hash")
    if _t2.PREDECESSOR_DEFINITION_SHA256 != T1_DEFINITION_SHA256 or L.GENESIS_DEFINITION_SHA256 != _t2.DEFINITION_SHA256:
        raise CorpusRefused("the closure-table lineage T1 -> T2 -> the ledger's genesis does not hold")
    return M.sealed(
        {
            "btc019": {
                "reopened": False,
                "sealed_data_accessed": False,
                "sealed_sample_collected": False,
                "sealed_sample_opened": False,
                "terminal_classification": _v1.BTC019_TERMINAL_CLASSIFICATION,
            },
            "certification": {
                "certification_authority": CERTIFICATION_AUTHORITY,
                "certification_state": CERTIFICATION_STATE,
                "certified": False,
                "final_classification": FINAL_CLASSIFICATION,
            },
            "child_sha256": {name: M.digest(children[name]) for name in CHILD_NAMES},
            "child_enumeration": "the single registry: the thirteen R1 contracts and the ten derived children, four of "
            "them the persisted records",
            "collection_authorized": COLLECTION_AUTHORIZED,
            "collection_entry_requirement": COLLECTION_ENTRY_REQUIREMENT,
            "epic_t": {"modified": False, "re_review_required": False},
            "lineage": {
                "closure_tables": {
                    "ledger_genesis_definition_sha256": L.GENESIS_DEFINITION_SHA256,
                    "t1_definition_sha256": T1_DEFINITION_SHA256,
                    "t1_review": T1_REVIEW,
                    "t2_definition_sha256": _t2.DEFINITION_SHA256,
                    "t2_review": L.GENESIS_REVIEW_TICKET + " PASS",
                },
                "v1": {
                    "artifact_directory": _v1.OUTPUT_NAMESPACE,
                    "certification": V1_CERTIFICATION,
                    "classification_after_r1_review_pass": V1_CLASSIFICATION_AFTER_R1_PASS,
                    "classification_now": V1_CLASSIFICATION_NOW,
                    "definition_sha256": V1_DEFINITION_SHA256,
                    "mutated_by_r1": False,
                    "version": _v1.PROTOCOL_VERSION,
                },
                "v2": {
                    "artifact_directory": "prospective_evidence/prospective_integration_corpus_v2",
                    "classification": V2_CLASSIFICATION,
                    "definition_sha256": V2_DEFINITION_SHA256,
                    "mutated_by_r1": False,
                    "review": V2_REVIEW,
                },
            },
            "material_child_count": len(CHILD_NAMES),
            "no_threshold_authored": True,
            "numerical_standards": {
                "frozen_decimal_context": children["drift_contract"]["frozen_decimal_context"],
                "invariant_to": ["ambient Decimal context", "PYTHONHASHSEED", "the working directory", "process restart",
                                 "input ordering permutations"],
                "pinning_rule": children["drift_contract"]["pinning_rule"],
            },
            "program_ticket": PROGRAM_TICKET,
            "protocol_version": PROTOCOL_VERSION,
            "safety": {
                "btc019_sealed_data_accessed": False,
                "new_market_evidence_collected": False,
                "persistent_live_collection_started": False,
                "qualifying_observations_collected": False,
                "real_stage_b_evaluated": False,
                "synthetic_evidence_only": True,
            },
            "schema_version": PROTOCOL_SCHEMA_VERSION,
            "status": PROTOCOL_STATUS,
            # S5B-3: no governance is issued here; collection needs it reissued against this hash
            "sufficiency_governance": {
                "issued_here": SUFFICIENCY_GOVERNANCE_ISSUED_HERE,
                "required_before_collection": "POSTP1-003 governance reissued against this corpus hash, certified by "
                "its own exact-hash independent xHigh review",
            },
            "target_metrics": list(_v1.TARGET_METRICS),
            "workstream": {"epic": WORKSTREAM, "name": WORKSTREAM_NAME},
        }
    )


def _report(protocol: Mapping[str, Any], children: Mapping[str, Mapping[str, Any]]) -> str:
    diff, obligations = children["semantic_diff_v1_to_r1"], children["acceptance_obligations"]
    lines = [
        f"# {PROTOCOL_VERSION}",
        "",
        f"- Corpus hash: `{protocol[DIGEST_FIELD]}`",
        f"- Status: `{PROTOCOL_STATUS}`",
        f"- Certification: `{CERTIFICATION_STATE}`",
        f"- Collection authorized: {'yes' if COLLECTION_AUTHORIZED else 'no'}",
        f"- Ticket: {PROGRAM_TICKET}",
        "",
        "## Lineage",
        "",
        f"- V1, certified ({V1_CERTIFICATION}): `{V1_DEFINITION_SHA256}`",
        f"- V2, failed ({V2_CLASSIFICATION}): `{V2_DEFINITION_SHA256}`",
        f"- T1: `{T1_DEFINITION_SHA256}`; T2, the ledger's genesis: `{_t2.DEFINITION_SHA256}`",
        "",
        "## Children",
        "",
        "| Child | SHA-256 |",
        "| --- | --- |",
    ]
    lines += [f"| `{name}` | `{digest}` |" for name, digest in protocol["child_sha256"].items()]
    lines += [
        "",
        "## Semantic diff from V1",
        "",
        f"- Baseline: `{diff['baseline_commit']}`; owner source changes: {diff['owner_source_changes']}",
        f"- Scoped changes, each with its ruling: {', '.join(diff['scoped_changes'])}",
        "- Change families: " + ", ".join(f"{name} {count}" for name, count in sorted(diff["changes"].items())),
        "",
        "## Acceptance obligations",
        "",
    ]
    lines += ["Each is shown by the witnesses the replay checked on the recomputed tracks and sources, tied to the graph itself.", ""]
    lines += [f"- {item['obligation']}: {item['statement']}" for item in obligations["obligations"]]
    lines += [
        "",
        "## Safety",
        "",
        "- Synthetic acceptance evidence only; no market evidence is collected and no real Stage-B evaluation runs.",
        "- BTC-019 stays terminal and its sealed sample unopened. Epic T is unchanged.",
        "",
    ]
    text = "\n".join(lines)
    if not text.isascii():
        raise CorpusRefused("the report is ASCII")
    return text


def _corpus(replayed: A.AcceptanceReplay) -> Corpus:
    children = _children(replayed)
    protocol = _json_child("protocol_definition", protocol_definition(children))
    files = {f"{name}.json": _indented(payload) for name, payload in children.items() if name not in CANONICAL_CHILDREN}
    # Q60, Q65: the graph and the persisted records in the exact canonical form their digests are computed over
    canonical = {GRAPH_CHILD: replayed.graph_json, **dict(replayed.histories_json)}
    for name in CANONICAL_CHILDREN:
        files[f"{name}.json"] = canonical[name]
        if M.digest(json.loads(canonical[name])) != protocol["child_sha256"][name]:
            raise CorpusRefused(f"the persisted {name} is not the bound one")
    files[PROTOCOL_FILENAME] = _indented(protocol)
    files[REPORT_FILENAME] = _report(protocol, children)
    if tuple(sorted(files)) != EXPECTED_FILES:
        raise CorpusRefused("the namespace holds exactly the expected files")
    return Corpus(corpus_sha256=protocol[DIGEST_FIELD], files=tuple(sorted(files.items())))


@D.pinned
def build_corpus() -> Corpus:
    """Build the acceptance graph, replay it, and build every child and the parent from that replay."""

    try:
        built = A.build_acceptance()
        return _corpus(A.replay_acceptance_graph(built.graph, built.histories))
    except CorpusRefused:
        raise
    except ValueError as exc:  # every R1 refusal is one; a drift refusal is not, and stops the process
        raise CorpusRefused(f"the corpus cannot be built: {type(exc).__name__}: {exc}") from exc


@D.pinned
def write_corpus(corpus: Corpus, output_dir: Path) -> str:
    """Write the namespace into a new directory; refuses a path that exists."""

    if type(corpus) is not Corpus:
        raise CorpusRefused("only a built corpus is written")
    target = Path(output_dir)
    try:  # S5B-R1-6: the existence check's own filesystem error is typed too
        present = target.exists() or target.is_symlink()
    except OSError as exc:
        raise CorpusRefused(f"the namespace {target} cannot be examined: {type(exc).__name__}: {exc}") from exc
    if present:
        raise CorpusRefused(f"the namespace {target} exists already; a frozen namespace is never overwritten")
    try:
        target.mkdir()
        for filename, text in corpus.files:
            (target / filename).write_bytes(text.encode("ascii"))
    except OSError as exc:
        raise CorpusRefused(f"the namespace {target} cannot be written: {exc}") from exc
    return corpus.corpus_sha256


def _check_persisted(persisted: Mapping[str, bytes]) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Before any replay: the parent reproduces its own digest, each persisted child is the one it
    binds, and the report is the one they give. Returns the persisted acceptance graph and the persisted
    records (Q65)."""

    try:
        protocol = X.strict_json(json.loads(persisted[PROTOCOL_FILENAME].decode("ascii")), "parent")
        children = {name: X.strict_json(json.loads(persisted[f"{name}.json"].decode("ascii")), name) for name in CHILD_NAMES}
    except (ValueError, X.ChronologyRefused) as exc:
        raise CorpusRefused(f"the persisted namespace is not canonical JSON: {type(exc).__name__}: {exc}") from exc
    if type(protocol) is not dict or protocol.get(DIGEST_FIELD) != M.digest({k: v for k, v in protocol.items() if k != DIGEST_FIELD}):
        raise CorpusRefused("the persisted parent does not reproduce its digest")
    bound = protocol.get("child_sha256")
    if type(bound) is not dict or sorted(bound) != list(CHILD_NAMES):
        raise CorpusRefused(f"the persisted parent binds exactly the children {list(CHILD_NAMES)}")
    for name in CHILD_NAMES:
        if M.digest(children[name]) != bound[name]:
            raise CorpusRefused(f"the persisted {name}.json is not the child the parent binds")
    try:
        report = _report(protocol, children)
    except (KeyError, TypeError, AttributeError) as exc:
        raise CorpusRefused(f"the persisted namespace gives no report: {type(exc).__name__}: {exc}") from exc
    if persisted[REPORT_FILENAME] != report.encode("ascii"):
        raise CorpusRefused(f"the persisted {REPORT_FILENAME} does not reproduce")
    return children[GRAPH_CHILD], {name: children[name] for name in A.HISTORY_CHILDREN}


@D.pinned
def restore_corpus(output_dir: Path) -> Corpus:
    """In a directory holding exactly the expected files: check the persisted parent, its children's
    binding and the report; replay the persisted acceptance graph itself, tier 1 from its persisted
    history (Q65); regenerate every file from that replay; and compare each persisted file byte for
    byte."""

    target = Path(output_dir)
    try:  # S5B-5: a filesystem error is a typed refusal too
        if target.is_symlink() or not target.is_dir():
            raise CorpusRefused(f"{target} is not a namespace directory")
        entries = sorted(target.iterdir(), key=lambda entry: entry.name)
        if [entry.name for entry in entries] != list(EXPECTED_FILES) or any(entry.is_symlink() or not entry.is_file() for entry in entries):
            raise CorpusRefused(f"the namespace holds exactly the files {list(EXPECTED_FILES)}, each a regular file")
        persisted = {entry.name: entry.read_bytes() for entry in entries}
    except OSError as exc:
        raise CorpusRefused(f"the namespace {target} cannot be read: {type(exc).__name__}: {exc}") from exc
    graph, histories = _check_persisted(persisted)
    try:
        # Q65: tier 1 replays from the persisted history itself
        replayed = A.replay_acceptance_graph(graph, histories)
    except ValueError as exc:  # a decoding error, malformed JSON or the replay's own refusal
        raise CorpusRefused(f"the persisted acceptance graph does not replay: {type(exc).__name__}: {exc}") from exc
    try:
        corpus = _corpus(replayed)
    except CorpusRefused:
        raise
    except ValueError as exc:
        raise CorpusRefused(f"the corpus cannot be rebuilt from the replay: {type(exc).__name__}: {exc}") from exc
    for filename, text in corpus.files:
        if persisted[filename] != text.encode("ascii"):
            raise CorpusRefused(f"the persisted {filename} does not reproduce")
    return corpus
