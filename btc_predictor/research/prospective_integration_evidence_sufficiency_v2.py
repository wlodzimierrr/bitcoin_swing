"""POSTP1-003R3 (reissued): ``PROSPECTIVE_INTEGRATION_EVIDENCE_SUFFICIENCY_GOVERNANCE_V2``, stage 1.

The sufficiency governance reissued against the certified R1 corpus
``6ca0c63c...be249fc`` (POSTP1-001V2R1 DONE, POSTP1-002V2R1 PASS). It freezes, before
collection, the evidence-quantity rules and the blind stopping point for the eight Stage-B
metrics. The design is final (2027-01-02): the brief, its revisions 1-3 and the owner rulings
G1-G8, in the EPIC X track's POSTP1-003R3 block.

Stage 1 holds:

- **The six carried children, as bound data** (revision 2, GD-R1-1). They bind no parent, and
  are read from the immutable V1 governance folder and bound by their file and definition
  digests. This module never imports the V1 governance module, its Wilson owner or any BTC-019
  module; a test rebuilds the six with the V1 builders and checks they are unchanged.
- **The three re-derived children** (GD-8, GD-R2-5). The evidence-unit policy and the minima are
  the frozen V1 children with field edits: the parent binding, the consequential digests and the
  owner descriptions, now R1's. The semantic diff is recomputed: R1's bound metric contracts
  against the inherited gate authority and against the V1 governance's frozen rows, with every
  count derived from those comparisons.
- **The change manifest** (GD-8): each of the 18 V1 children carried, re-derived or replaced,
  and every changed field of a re-derived child with its kind, checked mechanically against the
  children themselves.
- **The identity rules** (GD-3): a reference's construction identity is its ``ReferenceIdentity``
  record without its role; candidate and control must differ in it, and each identity is
  reconstructed exactly, in its role, and resolved through the builder registry against the plan.

Stages 2 and 3 add the sealed replay, the projection, coverage, the epoch, the cutoff and the
terminal result. Nothing here collects, evaluates or authorizes anything: collection stays NOT
AUTHORIZED, no real Stage-B numerator is read, and BTC-019 and Epic T are untouched.
"""

from __future__ import annotations

import copy
import hashlib
import json
from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from btc_predictor.research import prospective_integration_corpus as _v1
from btc_predictor.research import prospective_r1_capture as C
from btc_predictor.research import prospective_r1_chronology as X
from btc_predictor.research import prospective_r1_composition as M
from btc_predictor.research import prospective_r1_drift as D
from btc_predictor.research import prospective_r1_metrics as T
from btc_predictor.research import prospective_r1_reference as R

GOVERNANCE_VERSION = "PROSPECTIVE_INTEGRATION_EVIDENCE_SUFFICIENCY_GOVERNANCE_V2"
PROGRAM_TICKET = "POSTP1-003R3"
WORKSTREAM = "EPIC X"
STAGE = 1
GOVERNANCE_STATUS = "STAGE_1_NOT_FROZEN"
COLLECTION_AUTHORIZED = False
DEFINITION_FIELD = "definition_sha256"

# The certified parent (G2): anchored here, independently of anything the parent's files say;
# stage 1b's launch checks it against a separately launched R1 restore of the committed namespace.
CERTIFIED_R1_CORPUS_SHA256 = "6ca0c63cf96edceca2a1e4f530e8bc43b6cecaa6bf33c22a97434f2b6be249fc"
CERTIFIED_R1_NAMESPACE = "prospective_evidence/prospective_integration_corpus_v2_r1"
CERTIFIED_R1_REVIEW = "POSTP1-002V2R1"

# The V1 governance (G2): immutable, non-authoritative lineage. Its folder holds the failed
# R2 hash's children; three of them are read here as data, never executed.
V1_GOVERNANCE_NAMESPACE = "prospective_evidence/prospective_integration_evidence_sufficiency_governance_v1"
V1_CERTIFIED_CORPUS_SHA256 = "8915d991fde536450a959a350f1a619544289ea0b9544f308b184cf7fbfac7d7"
FAILED_GOVERNANCE_HASHES = (
    "3f51c4d9d8f14689b3f6c863e1731a6ef170b9764162b79bd56cc369af4ae2c7",
    "0ca7a2a8487e9c54b1b0f5ad07201ec39dfd20b328b5e09cb3b51b0de86c8242",
    "0c0c0f96bc68afee0cbecc285546e0721e6fc621b09354af079adffd5863c64e",
)
OUTPUT_NAMESPACE = "prospective_evidence/prospective_integration_evidence_sufficiency_governance_v2"

# Each V1 child by its file's SHA-256, read once from the frozen folder on 2027-01-02.
V1_CHILD_FILE_SHA256 = {
    "blind_category_mapping.json": "8396a886bbadf5e8bdb19ccd0bea03bf4587f53417a7f2b97d8e1fa87f97db9b",
    "blind_monitor_contract.json": "95210f7347f973d4a90f90a246f507437e168ac2f18e20ea29346e96ccef9648",
    "blind_replay_derivation_contract.json": "2eb8b969111be71023b4896abf75cf7f1b38fb154c037bc339df03e65ff3a83c",
    "certified_blind_parent_evidence_manifest.json": "5c3c437196f6280fe8dbd7b7f1a95e194e3148ebefe0485faa6a596a6380f6b5",
    "common_rate_evidence_strength.json": "4092f30f66876d24cc87c466e54bc71ecdf616de5f99fd09439f07201ac6eabd",
    "coverage_policy.json": "c650ca53a045a061c5a6d959a6fc09a4ed2c7e3c87ad692a0923fda3d6eb70bb",
    "cutoff_replay_validation_contract.json": "b65a68cded13051f76e762d96c936f4593d2359cafda72ce6362c5cdc877cca4",
    "evaluation_contract_schema.json": "ec613ad3077411088fda4f4fdc19c3c238ec048e253fe319b0f639ec84504c34",
    "evaluation_cutoff_contract.json": "89fced0810a363573f3d76f249fe96d07536433be6ec520285ca14f431a1887f",
    "evaluation_epoch_contract.json": "c435b90664efe7bb10ffb8342f05049662412698de5e115aae5fb6b9c644466c",
    "evaluation_result_identity.json": "ab9cf09f72fa7e624dfcfad8aa9796b1591af7f06987a4871c6348805cc7d487",
    "evidence_unit_policy.json": "72269b605b240cf1c988354740523ad5c203e5ce5709ca3394f4881b6539fca4",
    "metric_sufficiency_minima.json": "d5cbba723b3e826eb4f0cb03ecdffb72f2ba80cdabd457e7ee77e3e0274859fe",
    "p95_tail_repeatability.json": "98e05a7d005b1735c5806115cf8070ca2d1a4fbc73e04947807f67a092f1c40e",
    "semantic_diff_from_stage_b_gates.json": "da8d2724c77265e7d7bacd145fa040d17b80fe8d7f62ea913577aab9d2b86bb3",
    "statistical_derivations.json": "c4c4230149e0466975db20c0ff3dbf76d4d02e877e6f46d63977352b39844dc3",
    "stopping_rule.json": "8abb5506e785fe0bab5984d68ceaed8bde491caac7a3b39cf8cd27dc0f84ec59",
    "temporal_policy.json": "495121542115473cd0f266aad00e2a368867f909357e43ec07f1d18b2e106d76",
}

CLASS_CARRIED = "CARRIED_BYTE_IDENTICAL"
CLASS_REDERIVED = "REDERIVED"
CLASS_REPLACED = "REPLACED"

# GD-8, revision 2: six bind no parent and are carried byte-identical as data
CARRIED_CHILDREN = (
    "common_rate_evidence_strength.json",
    "coverage_policy.json",
    "p95_tail_repeatability.json",
    "statistical_derivations.json",
    "stopping_rule.json",
    "temporal_policy.json",
)
# three bind the V1 parent and are re-derived against R1
REDERIVED_CHILDREN = (
    "evidence_unit_policy.json",
    "metric_sufficiency_minima.json",
    "semantic_diff_from_stage_b_gates.json",
)
# nine bind V1-era replay schemas; each is replaced by a V2 child in the stage named
REPLACED_CHILDREN = {
    "blind_category_mapping.json": 2,
    "blind_monitor_contract.json": 2,
    "blind_replay_derivation_contract.json": 2,
    "certified_blind_parent_evidence_manifest.json": 2,
    "cutoff_replay_validation_contract.json": 3,
    "evaluation_contract_schema.json": 3,
    "evaluation_cutoff_contract.json": 3,
    "evaluation_epoch_contract.json": 3,
    "evaluation_result_identity.json": 3,
}

EVIDENCE_UNIT_POLICY_VERSION = "PROSPECTIVE_STAGE_B_EVIDENCE_UNIT_POLICY_V2"
SEMANTIC_DIFF_VERSION = "STAGE_B_GATE_SEMANTIC_DIFF_V2"
CHANGE_MANIFEST_VERSION = "PROSPECTIVE_SUFFICIENCY_V1_TO_V2_CHANGE_MANIFEST_V1"
CONSTRUCTION_IDENTITY_VERSION = "PROSPECTIVE_REFERENCE_CONSTRUCTION_IDENTITY_V1"
DEFINITION_VERSION = "PROSPECTIVE_INTEGRATION_EVIDENCE_SUFFICIENCY_GOVERNANCE_V2_DEFINITION_V1"

# the kinds of field change the manifest may record for a re-derived child
CHANGE_PARENT_BINDING = "PARENT_BINDING"
CHANGE_CONSEQUENTIAL_DIGEST = "CONSEQUENTIAL_DIGEST"
CHANGE_OWNER_DESCRIPTION = "OWNER_DESCRIPTION"
CHANGE_UNIT_POLICY_COPY = "UNIT_POLICY_COPY"
CHANGE_SCHEMA_VERSION = "SCHEMA_VERSION"
CHANGE_RECOMPUTED_COMPARISON = "RECOMPUTED_COMPARISON"
CHANGE_UNIT_IDENTITY = "UNIT_IDENTITY"
CHANGE_KINDS = (
    CHANGE_CONSEQUENTIAL_DIGEST,
    CHANGE_OWNER_DESCRIPTION,
    CHANGE_PARENT_BINDING,
    "POLICY_LINK",
    CHANGE_RECOMPUTED_COMPARISON,
    CHANGE_SCHEMA_VERSION,
    CHANGE_UNIT_IDENTITY,
    CHANGE_UNIT_POLICY_COPY,
)

# the accepted rules (the frozen dependency order): checked, never chosen, here
ACCEPTED_MINIMA = {
    _v1.CROSS_MARKET_METRIC: 381,
    _v1.GAP_THROUGH_METRIC: 381,
    _v1.ISOLATED_VENUE_METRIC: 73,
    _v1.REGIME_METRIC: 189,
    _v1.RISK_SIZE_METRIC: 93,
    _v1.SETUP_METRIC: 381,
    _v1.TRADE_ACTION_METRIC: 381,
    _v1.TRADE_ELIGIBILITY_METRIC: 381,
}
ACCEPTED_COVERAGE_FLOOR = "0.99"


class SufficiencyGovernanceV2Refused(ValueError):
    """The V2 governance refused its inputs or one of its own records."""


@D.pinned
def repository_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _digest(payload: Any) -> str:
    """V1's canonical digest (S1-R1-1): the JSON as it is, sorted, compact, ASCII, no NaN. Unlike R1's
    composition serializer it never turns a number into text, so a number and its text differ."""

    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")
    ).hexdigest()


def _with_definition_hash(payload: Mapping[str, Any]) -> dict[str, Any]:
    body = json.loads(M.canonical_json(dict(payload)))
    if DEFINITION_FIELD in body:
        raise SufficiencyGovernanceV2Refused("a payload cannot carry its own definition digest")
    return {**body, DEFINITION_FIELD: _digest(body)}


def _verified_definition(payload: Any, name: str) -> dict[str, Any]:
    if type(payload) is not dict:
        raise SufficiencyGovernanceV2Refused(f"{name} is not a JSON object")
    _exact_json(payload, name)  # S1-R1-1: exact JSON types, hashed as they are
    body = dict(payload)
    declared = body.pop(DEFINITION_FIELD, None)
    if not isinstance(declared, str) or _digest(body) != declared:
        raise SufficiencyGovernanceV2Refused(f"{name} does not carry its own definition digest")
    return dict(payload)


# ---------------------------------------------------------------------------
# The V1 children, read as data
# ---------------------------------------------------------------------------


@D.pinned
def v1_child(name: str, *, root: Path | None = None) -> dict[str, Any]:
    """A V1 governance child, read from the immutable folder and checked by both its digests."""

    if name not in V1_CHILD_FILE_SHA256:
        raise SufficiencyGovernanceV2Refused(f"{name} is not one of the V1 governance's 18 children")
    path = (root or repository_root()) / V1_GOVERNANCE_NAMESPACE / name
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise SufficiencyGovernanceV2Refused(f"the V1 child {name} cannot be read: {type(exc).__name__}") from exc
    if hashlib.sha256(raw).hexdigest() != V1_CHILD_FILE_SHA256[name]:
        raise SufficiencyGovernanceV2Refused(f"the V1 child {name} is not the frozen file")
    try:
        payload = json.loads(raw, object_pairs_hook=_unique_members)
    except ValueError as exc:
        raise SufficiencyGovernanceV2Refused(f"the V1 child {name} is not JSON: {exc}") from exc
    return _verified_definition(payload, f"the V1 child {name}")


@D.pinned
def carried_children(*, root: Path | None = None) -> dict[str, dict[str, Any]]:
    """The six carried children, exactly as frozen (revision 2, GD-R1-1)."""

    return {name: v1_child(name, root=root) for name in CARRIED_CHILDREN}


# ---------------------------------------------------------------------------
# The three re-derived children
# ---------------------------------------------------------------------------

_STOP_UNIT_OWNER = (
    "R1's control track chronology (prospective_r1_chronology), recomputed from genesis by the sealed replay: the "
    "accepted opening ENTER of the control position's current lifecycle episode, found by traversing every root "
    "episode of the recomputed hourly entries (GD-9)"
)
_STOP_UNIT_DERIVATION = (
    "sha256(policy version, metric name, certified R1 corpus hash, evaluation epoch id, the control position's "
    "opening ENTER: its event time and source record)"
)
_STOP_UNIT_FIELDS = {
    "control_position_opening_enter": (
        "the accepted ENTER that opened the control position's current episode, by its event time and source "
        "record, read from the recomputed control chronology's lifecycle record by the rule R1's stop installer "
        "uses; control behaviour, never a comparison (GD-R1-5)"
    ),
    "evaluation_epoch_id": "the authorized evaluation epoch the chronology belongs to",
}
_RISK_UNIT_DERIVATION = (
    "sha256(policy version, metric name, certified R1 corpus hash, evaluation epoch id, the canonical STRATEGY_DAILY "
    "slot id of the paired sizing opportunity)"
)
_RISK_UNIT_FIELDS = {
    "evaluation_epoch_id": "the authorized evaluation epoch the chronology belongs to",
    "slot_id": "certified UTC strategy decision identity of the paired sizing opportunity",
}
V1_EVIDENCE_UNIT_POLICY_VERSION = "PROSPECTIVE_STAGE_B_EVIDENCE_UNIT_POLICY_V1"
CHANGE_POLICY_LINK = "POLICY_LINK"
_TEMPORAL_LINK_RULE = (
    "the carried temporal policy names its natural-unit rule by the V1 evidence-unit policy's identity; under "
    "governance V2 that identity resolves to this re-derived policy, which keeps V1's units (the canonical daily "
    "slot, the paired sizing opportunity, the root control-position episode) and changes only their parent "
    "binding, owners and identity fields"
)
_RISK_UNIT_OWNER = (
    "PROSPECTIVE_INTEGRATION_DECISION_UNIVERSE_V1 canonical daily slot, with R1's paired sizing derivation "
    "(prospective_r1_metrics, the risk-size comparison over both recomputed tracks)"
)


@D.pinned
def evidence_unit_policy(*, root: Path | None = None) -> dict[str, Any]:
    """V1's evidence-unit policy against R1: the parent binding and the owners are R1's; the units
    themselves are unchanged (R2's root episode, the canonical daily slot)."""

    payload = copy.deepcopy(v1_child("evidence_unit_policy.json", root=root))
    payload.pop(DEFINITION_FIELD)
    layer = T.metric_layer_contract()
    # R1 delegates to V1's own universe and metric contracts, so those bindings do not move
    if payload["decision_universe_sha256"] != layer["v1_decision_universe_sha256"]:
        raise SufficiencyGovernanceV2Refused("R1 no longer delegates to the V1 decision universe the policy binds")
    if payload["metric_evidence_contract_sha256"] != layer["v1_metric_contracts_sha256"]:
        raise SufficiencyGovernanceV2Refused("R1 no longer delegates to the V1 metric contracts the policy binds")
    if payload["certified_corpus_sha256"] != V1_CERTIFIED_CORPUS_SHA256:
        raise SufficiencyGovernanceV2Refused("the V1 policy does not bind the certified V1 corpus")
    payload["certified_corpus_sha256"] = CERTIFIED_R1_CORPUS_SHA256
    payload["schema_version"] = EVIDENCE_UNIT_POLICY_VERSION
    for metric, row in payload["metrics"].items():
        if metric in _v1.STOP_EVENT_METRICS:
            row["dependence_unit_owner"] = _STOP_UNIT_OWNER
            row["dependence_unit_derivation"] = _STOP_UNIT_DERIVATION
            row["identity_fields"] = dict(_STOP_UNIT_FIELDS)
        elif metric == _v1.RISK_SIZE_METRIC:
            # the design (GD-R1-5): the risk unit is the epoch and the daily slot
            row["dependence_unit_owner"] = _RISK_UNIT_OWNER
            row["dependence_unit_derivation"] = _RISK_UNIT_DERIVATION
            row["identity_fields"] = dict(_RISK_UNIT_FIELDS)
    # S1-5: the carried temporal policy names the V1 policy; this is the explicit link to V2
    temporal = v1_child("temporal_policy.json", root=root)
    if temporal["evidence_unit_policy"] != V1_EVIDENCE_UNIT_POLICY_VERSION:
        raise SufficiencyGovernanceV2Refused("the carried temporal policy names another evidence-unit policy")
    payload["carried_temporal_policy"] = {
        "definition_sha256": temporal[DEFINITION_FIELD],
        "names_evidence_unit_policy": temporal["evidence_unit_policy"],
        "resolves_to": EVIDENCE_UNIT_POLICY_VERSION,
        "rule": _TEMPORAL_LINK_RULE,
    }
    payload["supersedes_policy_version"] = V1_EVIDENCE_UNIT_POLICY_VERSION
    return _with_definition_hash(payload)


@D.pinned
def metric_sufficiency_minima(*, root: Path | None = None) -> dict[str, Any]:
    """V1's minima against R1: the parent binding, the unit policy's digest and its embedded rows
    change; every minimum, floor and gate stays, and no Wilson arithmetic is re-run."""

    payload = copy.deepcopy(v1_child("metric_sufficiency_minima.json", root=root))
    payload.pop(DEFINITION_FIELD)
    units = evidence_unit_policy(root=root)
    derivations = v1_child("statistical_derivations.json", root=root)
    if payload["statistical_derivations_sha256"] != derivations[DEFINITION_FIELD]:
        raise SufficiencyGovernanceV2Refused("the minima bind other statistical derivations than the carried ones")
    if payload["certified_corpus_sha256"] != V1_CERTIFIED_CORPUS_SHA256:
        raise SufficiencyGovernanceV2Refused("the V1 minima do not bind the certified V1 corpus")
    payload["certified_corpus_sha256"] = CERTIFIED_R1_CORPUS_SHA256
    payload["evidence_unit_policy_sha256"] = units[DEFINITION_FIELD]
    for metric, row in payload["metrics"].items():
        if row["minimum_raw_sufficiency_denominator"] != ACCEPTED_MINIMA[metric] or (
            row["minimum_distinct_dependence_units"] != ACCEPTED_MINIMA[metric]
        ):
            raise SufficiencyGovernanceV2Refused(f"{metric}'s minimum is not the accepted {ACCEPTED_MINIMA[metric]}")
        if row["authoritative_coverage_floor"] != ACCEPTED_COVERAGE_FLOOR:
            raise SufficiencyGovernanceV2Refused(f"{metric}'s coverage floor is not the accepted {ACCEPTED_COVERAGE_FLOOR}")
        row["unit_policy"] = copy.deepcopy(units["metrics"][metric])
    return _with_definition_hash(payload)


V1_CORPUS_NAMESPACE = "prospective_evidence/prospective_integration_corpus_v1"


def _unique_members(pairs: list) -> dict:
    """A JSON object with each member name once; a repeated name refuses rather than collapsing (S1-R2-3)."""

    names = [name for name, _ in pairs]
    if len(set(names)) != len(names):
        raise ValueError(f"a JSON object repeats a member name: {sorted({n for n in names if names.count(n) > 1})}")
    return dict(pairs)


def _read_json(path: Path, what: str) -> Any:
    try:
        return json.loads(path.read_bytes(), object_pairs_hook=_unique_members)
    except (OSError, ValueError) as exc:
        raise SufficiencyGovernanceV2Refused(f"{what} cannot be read as JSON: {type(exc).__name__}: {exc}") from exc


def _verified_record(payload: Any, name: str) -> dict[str, Any]:
    if type(payload) is not dict:
        raise SufficiencyGovernanceV2Refused(f"{name} is not a JSON object")
    try:
        # S1-R1-1: R1's strict canonical record, before hashing: no float, no other stand-in type
        X.strict_json(payload, name)
    except X.ChronologyRefused as exc:
        raise SufficiencyGovernanceV2Refused(f"{name} is not a canonical R1 record: {exc}") from exc
    body = {key: value for key, value in payload.items() if key != M.DIGEST_FIELD}
    if payload.get(M.DIGEST_FIELD) != M.digest(body):
        raise SufficiencyGovernanceV2Refused(f"{name} does not carry its own record digest")
    return payload


@D.pinned
def certified_v1_child(name: str, *, root: Path | None = None) -> dict[str, Any]:
    """A child of the certified V1 corpus, bound through V1's protocol to its certified hash (S1-3)."""

    base = (root or repository_root()) / V1_CORPUS_NAMESPACE
    protocol = _verified_definition(_read_json(base / "protocol_definition.json", "the V1 protocol"), "the V1 protocol")
    if protocol[DEFINITION_FIELD] != V1_CERTIFIED_CORPUS_SHA256:
        raise SufficiencyGovernanceV2Refused("the V1 protocol is not the certified V1 corpus")
    child = _verified_definition(_read_json(base / f"{name}.json", f"the V1 child {name}"), f"the V1 child {name}")
    if child[DEFINITION_FIELD] != protocol["child_definition_sha256"].get(name):
        raise SufficiencyGovernanceV2Refused(f"the V1 child {name} is not the one the certified protocol binds")
    return child


@D.pinned
def certified_r1_child(name: str, *, root: Path | None = None) -> dict[str, Any]:
    """A child of the certified R1 corpus, bound through R1's protocol to the anchored hash (S1-3)."""

    base = (root or repository_root()) / CERTIFIED_R1_NAMESPACE
    protocol = _verified_record(_read_json(base / "protocol_definition.json", "the R1 protocol"), "the R1 protocol")
    if protocol[M.DIGEST_FIELD] != CERTIFIED_R1_CORPUS_SHA256:
        raise SufficiencyGovernanceV2Refused("the R1 protocol is not the certified R1 corpus")
    child = _verified_record(_read_json(base / f"{name}.json", f"the R1 child {name}"), f"the R1 child {name}")
    # R1's protocol binds each child by the digest of the whole record, its own digest included
    if M.digest(child) != protocol["child_sha256"].get(name):
        raise SufficiencyGovernanceV2Refused(f"the R1 child {name} is not the one the certified protocol binds")
    return child


def _json_form(value: Any) -> Any:
    """An authority's Python value (a gate's) in its JSON form; never applied to a live record."""

    return json.loads(M.canonical_json(value))


def _live_v1(contract: Any, name: str) -> dict[str, Any]:
    """A live V1 contract as it is (S1-R2-1): exact JSON types, its own V1 definition digest verified,
    so a number standing for its text, or a stale digest, is never normalized away."""

    return _verified_definition(copy.deepcopy(contract), f"the live V1 {name}")


def _live_r1(record: Any, name: str) -> dict[str, Any]:
    """A live R1 record as it is (S1-R2-1): R1's strict canonical form, its own record digest verified."""

    return _verified_record(copy.deepcopy(record), f"the live R1 {name}")


def _chain_from(universes: Mapping[str, Any], universe: str) -> list[str]:
    """A metric's universe chain, read from a decision-universe contract's parent links."""

    chain, seen = [universe], {universe}
    while universes[chain[-1]]["parent_universe"] is not None:
        parent = universes[chain[-1]]["parent_universe"]
        if parent in seen:
            raise SufficiencyGovernanceV2Refused("a decision-universe contract's parent links cycle")
        chain.append(parent)
        seen.add(parent)
    return list(reversed(chain))


# each counted category and the fields of V1's metric contract it covers (S1-3)
_CONTRACT_CATEGORIES = {
    "threshold": ("threshold",),
    "direction": ("direction",),
    "hard_role": ("hard",),
    "metric_intent": ("historical_definition",),
    "universe": ("universe",),
    "performance_denominator": ("denominator",),
    "cadence": ("cadence",),
    "numerator": ("numerator",),
    "exclusion": ("insufficient_rule", "not_comparable_reasons", "reason_vocabulary", "zero_denominator"),
}
_GATE_CATEGORIES = {"threshold": "threshold", "direction": "direction", "hard_role": "hard", "metric_intent": "definition"}
_V1_ROW_CATEGORIES = {
    "threshold": "threshold", "direction": "direction", "hard_role": "hard", "metric_intent": "metric_intent",
    "universe": "universe", "performance_denominator": "performance_denominator", "cadence": "cadence",
}


@D.pinned
def semantic_diff_from_stage_b_gates(*, root: Path | None = None) -> dict[str, Any]:
    """GD-R2-5, S1-3: recomputed, never copied. What R1 runs (V1's live metric contracts, decision
    universe and Stage-B contract, and R1's metric layer) is compared field by field with the frozen
    certified contracts, the inherited gate authority and the V1 governance's frozen rows; each
    reported count is the number of metrics a real comparison in its category finds changed."""

    gates = _v1.historical_gate_authority()
    v1_rows = v1_child("semantic_diff_from_stage_b_gates.json", root=root)
    if v1_rows["certified_corpus_sha256"] != V1_CERTIFIED_CORPUS_SHA256:
        raise SufficiencyGovernanceV2Refused("the V1 semantic diff does not bind the certified V1 corpus")
    frozen_contracts = certified_v1_child("metric_evidence_contracts", root=root)
    frozen_universe = certified_v1_child("decision_universe", root=root)
    frozen_stage_b = certified_v1_child("stage_b_evaluation_contract", root=root)
    certified_layer = certified_r1_child("metric_layer_contract", root=root)
    live_contracts = _live_v1(_v1.metric_evidence_contracts(), "metric evidence contracts")
    live_universe = _live_v1(_v1.decision_universe_contract(), "decision universe")
    live_stage_b = _live_v1(_v1.stage_b_evaluation_contract(), "Stage-B evaluation contract")
    live_layer = _live_r1(T.metric_layer_contract(), "metric layer contract")
    metrics = list(_v1.TARGET_METRICS)
    if set(gates) != set(metrics) or set(v1_rows["rows"]) != set(metrics) or set(frozen_contracts["contracts"]) != set(metrics):
        raise SufficiencyGovernanceV2Refused("each authority covers exactly the eight metrics")
    rows: dict[str, Any] = {}
    changed: dict[str, list[str]] = {name: [] for name in [*_CONTRACT_CATEGORIES, "other_contract_field"]}
    for metric in metrics:
        live, frozen = live_contracts["contracts"][metric], frozen_contracts["contracts"][metric]
        gate, old = gates[metric], v1_rows["rows"][metric]
        against_contract = {field: _same_json(live.get(field), frozen.get(field)) for field in sorted(set(live) | set(frozen))}
        # the live value as it is, against the gate's Python value in its JSON form (S1-R2-1)
        against_gates = {name: _same_json(live.get(_CONTRACT_CATEGORIES[name][0]), _json_form(gate[field]))
                         for name, field in _GATE_CATEGORIES.items()}
        against_v1_rows = {name: _same_json(live.get(_CONTRACT_CATEGORIES[name][0]), old.get(field))
                           for name, field in _V1_ROW_CATEGORIES.items()}
        v1_chain = _chain_from(frozen_universe["universes"], frozen["universe"])
        chains = {
            "certified_r1_layer": _same_json(live_layer["universe_chains"][metric], certified_layer["universe_chains"][metric]),
            "certified_v1_decision_universe": _same_json(live_layer["universe_chains"][metric], v1_chain),
            "live_v1_decision_universe": _same_json(_chain_from(live_universe["universes"], live["universe"]), v1_chain),
        }
        covered = {field for fields in _CONTRACT_CATEGORIES.values() for field in fields}
        for name, fields in _CONTRACT_CATEGORIES.items():
            moved = not all(against_contract.get(field, False) for field in fields)
            moved = moved or (name in against_gates and not against_gates[name]) or (name in against_v1_rows and not against_v1_rows[name])
            moved = moved or (name == "universe" and not all(chains.values()))
            if moved:
                changed[name].append(metric)
        if not all(value for field, value in against_contract.items() if field not in covered):
            changed["other_contract_field"].append(metric)
        rows[metric] = {
            "against_certified_v1_contract": against_contract,
            "against_gate_authority": against_gates,
            "against_v1_governance_rows": against_v1_rows,
            "cadence": live["cadence"],
            "direction": gate["direction"],
            "hard": gate["hard"],
            "metric": metric,
            "metric_intent": gate["definition"],
            "metric_intent_source": gate["source_of_rationale"],
            "not_comparable_reasons": live["not_comparable_reasons"],
            "numerator": live["numerator"],
            "performance_denominator": live["denominator"],
            "source_authority": gate["source_authority"],
            "threshold": gate["threshold"],
            "universe": live["universe"],
            "universe_chain": live_layer["universe_chains"][metric],
            "universe_chain_matches": chains,
        }
    whole = {
        "decision_universe": _same_json(live_universe, frozen_universe),
        "metric_evidence_contracts": _same_json(live_contracts, frozen_contracts),
        "metric_layer_contract": _same_json(live_layer, certified_layer),
        "stage_b_evaluation_contract": _same_json(live_stage_b, frozen_stage_b),
    }
    payload = {
        "authorities": {
            "certified_r1_metric_layer_contract_sha256": certified_layer[M.DIGEST_FIELD],
            "certified_v1_decision_universe_sha256": frozen_universe[DEFINITION_FIELD],
            "certified_v1_metric_evidence_contracts_sha256": frozen_contracts[DEFINITION_FIELD],
            "certified_v1_stage_b_evaluation_contract_sha256": frozen_stage_b[DEFINITION_FIELD],
            "gate_authority": "reference_composite_v2.V2_APPROVAL_GATES through prospective_integration_corpus.historical_gate_authority",
            "v1_governance_semantic_diff_sha256": v1_rows[DEFINITION_FIELD],
        },
        "certified_corpus_sha256": CERTIFIED_R1_CORPUS_SHA256,
        "metric_count": len(rows),
        "rows": rows,
        "schema_version": SEMANTIC_DIFF_VERSION,
        "whole_contracts_match": whole,
        **{f"{name}_change_count": len(found) for name, found in changed.items()},
        **{f"{name}_change_count": 0 if same else 1 for name, same in whole.items()},
    }
    moved = sorted(key for key, value in payload.items() if key.endswith("_change_count") and value)
    if moved:
        raise SufficiencyGovernanceV2Refused(f"the inherited Stage-B semantics moved: {moved}")
    return _with_definition_hash(payload)


@D.pinned
def rederived_children(*, root: Path | None = None) -> dict[str, dict[str, Any]]:
    return {
        "evidence_unit_policy.json": evidence_unit_policy(root=root),
        "metric_sufficiency_minima.json": metric_sufficiency_minima(root=root),
        "semantic_diff_from_stage_b_gates.json": semantic_diff_from_stage_b_gates(root=root),
    }


# ---------------------------------------------------------------------------
# The change manifest (GD-8)
# ---------------------------------------------------------------------------


def _leaf_differences(old: Any, new: Any, path: str = "") -> list[str]:
    """Every path at which two JSON values differ: a changed leaf, a key present on one side only,
    or a list of another length; the definition digest itself is excluded."""

    if isinstance(old, Mapping) and isinstance(new, Mapping):
        out = []
        for key in sorted(set(old) | set(new)):
            if not path and key == DEFINITION_FIELD:
                continue
            sub = f"{path}/{key}"
            if key not in old or key not in new:
                out.append(sub)
            else:
                out.extend(_leaf_differences(old[key], new[key], sub))
        return out
    if isinstance(old, list) and isinstance(new, list) and len(old) == len(new):
        out = []
        for index, (a, b) in enumerate(zip(old, new)):
            out.extend(_leaf_differences(a, b, f"{path}[{index}]"))
        return out
    if type(old) is not type(new) or old != new:
        return [path]
    return []


_STOP_IDENTITY_FIELDS = ("control_position_opening_enter", "control_position_root_opening_transition_sha256", "evaluation_epoch_id")
_RISK_IDENTITY_FIELDS = ("evaluation_epoch_id", "slot_id")
# the semantic diff's recomputed fields: added by the comparison, or (parity) superseded by it
_SEMANTIC_ROW_FIELDS = (
    "against_certified_v1_contract",
    "against_gate_authority",
    "against_v1_governance_rows",
    "not_comparable_reasons",
    "numerator",
    "parity",
    "universe_chain",
    "universe_chain_matches",
)
_SEMANTIC_TOP_FIELDS = ("authorities", "whole_contracts_match")
# the counts the recomputation adds; V1's four (threshold, direction, hard role, intent) must not change
_SEMANTIC_NEW_COUNTS = (
    "cadence", "decision_universe", "exclusion", "metric_evidence_contracts", "metric_layer_contract", "numerator",
    "other_contract_field", "performance_denominator", "stage_b_evaluation_contract", "universe",
)


def _closed_paths(child: str) -> dict[str, str]:
    """S1-6: every path a re-derived child may change, each with its one kind; nothing else may move."""

    paths = {"/certified_corpus_sha256": CHANGE_PARENT_BINDING}
    if child == "evidence_unit_policy.json":
        paths.update({"/schema_version": CHANGE_SCHEMA_VERSION, "/carried_temporal_policy": CHANGE_POLICY_LINK,
                      "/supersedes_policy_version": CHANGE_POLICY_LINK})
        for metric in (*_v1.STOP_EVENT_METRICS, _v1.RISK_SIZE_METRIC):
            fields = _STOP_IDENTITY_FIELDS if metric in _v1.STOP_EVENT_METRICS else _RISK_IDENTITY_FIELDS
            paths[f"/metrics/{metric}/dependence_unit_owner"] = CHANGE_OWNER_DESCRIPTION
            paths[f"/metrics/{metric}/dependence_unit_derivation"] = CHANGE_UNIT_IDENTITY
            paths.update({f"/metrics/{metric}/identity_fields/{field}": CHANGE_UNIT_IDENTITY for field in fields})
    elif child == "metric_sufficiency_minima.json":
        paths["/evidence_unit_policy_sha256"] = CHANGE_CONSEQUENTIAL_DIGEST
        # each embedded unit-policy path the unit policy itself changes, for the same metric
        for path, kind in _closed_paths("evidence_unit_policy.json").items():
            if path.startswith("/metrics/"):
                _, _, metric, rest = path.split("/", 3)
                paths[f"/metrics/{metric}/unit_policy/{rest}"] = CHANGE_UNIT_POLICY_COPY
    elif child == "semantic_diff_from_stage_b_gates.json":
        paths["/schema_version"] = CHANGE_SCHEMA_VERSION
        paths.update({f"/{field}": CHANGE_RECOMPUTED_COMPARISON for field in _SEMANTIC_TOP_FIELDS})
        paths.update({f"/{name}_change_count": CHANGE_RECOMPUTED_COMPARISON for name in _SEMANTIC_NEW_COUNTS})
        for metric in _v1.TARGET_METRICS:
            paths.update({f"/rows/{metric}/{field}": CHANGE_RECOMPUTED_COMPARISON for field in _SEMANTIC_ROW_FIELDS})
    else:
        raise SufficiencyGovernanceV2Refused(f"{child} is not a re-derived child")
    return paths


def _classified_changes(child: str, old: Mapping[str, Any], new: Mapping[str, Any]) -> dict[str, str]:
    allowed = _closed_paths(child)
    changes = {}
    for path in _leaf_differences(old, new):
        if path not in allowed:
            raise SufficiencyGovernanceV2Refused(f"{child} changed at {path}, which no change kind covers")
        changes[path] = allowed[path]
    return dict(sorted(changes.items()))


@D.pinned
def change_manifest(*, root: Path | None = None) -> dict[str, Any]:
    """Each of the 18 V1 children's class, and every changed path of each re-derived child with its
    kind, derived from the children themselves."""

    if set(CARRIED_CHILDREN) | set(REDERIVED_CHILDREN) | set(REPLACED_CHILDREN) != set(V1_CHILD_FILE_SHA256) or (
        len(CARRIED_CHILDREN) + len(REDERIVED_CHILDREN) + len(REPLACED_CHILDREN) != len(V1_CHILD_FILE_SHA256)
    ):
        raise SufficiencyGovernanceV2Refused("each of the 18 V1 children has exactly one class")
    carried = carried_children(root=root)
    derived = rederived_children(root=root)
    units, minima = derived["evidence_unit_policy.json"], derived["metric_sufficiency_minima.json"]
    if minima["evidence_unit_policy_sha256"] != units[DEFINITION_FIELD]:
        raise SufficiencyGovernanceV2Refused("the minima bind another evidence-unit policy than the re-derived one")
    for metric in _v1.TARGET_METRICS:
        # S1-6: each embedded copy is its policy row, exactly, never merely a classified change
        if not _same_json(minima["metrics"][metric]["unit_policy"], units["metrics"][metric]):
            raise SufficiencyGovernanceV2Refused(f"the minima's embedded unit policy for {metric} is not the policy's row")
    entries: dict[str, Any] = {}
    for name in sorted(V1_CHILD_FILE_SHA256):
        old = v1_child(name, root=root)
        entry: dict[str, Any] = {
            "v1_definition_sha256": old[DEFINITION_FIELD],
            "v1_file_sha256": V1_CHILD_FILE_SHA256[name],
        }
        if name in CARRIED_CHILDREN:
            if carried[name] != old:
                raise SufficiencyGovernanceV2Refused(f"the carried child {name} is not the frozen one")
            entry.update({"class": CLASS_CARRIED, "v2_definition_sha256": old[DEFINITION_FIELD]})
        elif name in REDERIVED_CHILDREN:
            new = derived[name]
            changes = _classified_changes(name, old, new)
            entry.update(
                {
                    "changes": changes,
                    "class": CLASS_REDERIVED,
                    "v2_definition_sha256": new[DEFINITION_FIELD],
                }
            )
        else:
            entry.update({"class": CLASS_REPLACED, "replaced_in_stage": REPLACED_CHILDREN[name]})
        entries[name] = entry
    return _with_definition_hash(
        {
            "certified_r1_corpus_sha256": CERTIFIED_R1_CORPUS_SHA256,
            "change_kinds": list(CHANGE_KINDS),
            "children": entries,
            "counts": {
                CLASS_CARRIED: len(CARRIED_CHILDREN),
                CLASS_REDERIVED: len(REDERIVED_CHILDREN),
                CLASS_REPLACED: len(REPLACED_CHILDREN),
            },
            "schema_version": CHANGE_MANIFEST_VERSION,
            "v1_certified_corpus_sha256": V1_CERTIFIED_CORPUS_SHA256,
            "v1_governance_namespace": V1_GOVERNANCE_NAMESPACE,
        }
    )


@D.pinned
def verify_change_manifest(manifest: Mapping[str, Any], *, root: Path | None = None) -> dict[str, Any]:
    """The mechanical check: a presented manifest must equal the one derived from the children."""

    offered = _verified_definition(manifest, "the change manifest")
    derived = change_manifest(root=root)
    found = _leaf_differences(derived, offered)
    if found or offered[DEFINITION_FIELD] != derived[DEFINITION_FIELD]:
        raise SufficiencyGovernanceV2Refused(f"the change manifest differs from its derivation at {found[:3]}")
    return derived


# ---------------------------------------------------------------------------
# The identity rules (GD-3)
# ---------------------------------------------------------------------------

_IDENTITY_FIELDS = frozenset({"builder", "builder_contract_sha256", "role", "schema_version", "settings", C.DIGEST_FIELD})


def _exact_json(value: Any, what: str, depth: int = 0) -> None:
    """A presented value holds JSON values of their exact types only (S1-4): objects with text keys,
    arrays, text, integers, finite floats, booleans and null. A tuple, a Decimal or any other value
    standing in for one refuses, so no value reaches a digest under another type."""

    if depth > 64:
        raise SufficiencyGovernanceV2Refused(f"the presented {what} nests too deeply")
    kind = type(value)
    if kind is dict:
        if any(type(key) is not str for key in value):
            raise SufficiencyGovernanceV2Refused(f"the presented {what} holds a key that is not text")
        for item in value.values():
            _exact_json(item, what, depth + 1)
    elif kind is list:
        for item in value:
            _exact_json(item, what, depth + 1)
    elif kind is float:
        if value != value or value in (float("inf"), float("-inf")):
            raise SufficiencyGovernanceV2Refused(f"the presented {what} holds a non-finite number")
    elif not (value is None or kind is str or kind is int or kind is bool):
        raise SufficiencyGovernanceV2Refused(f"the presented {what} holds a {kind.__name__}, which no canonical record holds")


def _same_json(a: Any, b: Any) -> bool:
    """Two JSON values equal in value and in every type, at every depth."""

    if type(a) is not type(b):
        return False
    if type(a) is dict:
        return a.keys() == b.keys() and all(_same_json(a[key], b[key]) for key in a)
    if type(a) is list:
        return len(a) == len(b) and all(_same_json(x, y) for x, y in zip(a, b))
    return a == b


@D.pinned
def reconstruct_identity(record: Any, *, role: str) -> R.ReferenceIdentity:
    """A reference identity rebuilt exactly from its canonical record, in the role it must hold."""

    if type(record) is not dict or set(record) != _IDENTITY_FIELDS:
        raise SufficiencyGovernanceV2Refused("a reference identity record has exactly its canonical fields")
    _exact_json(record, "reference identity")
    if record["role"] != role:
        raise SufficiencyGovernanceV2Refused(f"the reference identity holds the role {record['role']!r}, not {role!r}")
    if type(record["settings"]) is not dict:
        raise SufficiencyGovernanceV2Refused("a reference identity's settings are a JSON object")
    try:
        identity = R.ReferenceIdentity(
            role, record["builder"], json.dumps(record["settings"], sort_keys=True), record["builder_contract_sha256"]
        )
    except R.ReferenceRefused as exc:
        raise SufficiencyGovernanceV2Refused(f"the reference identity does not rebuild: {exc}") from exc
    if not _same_json(identity.as_record(), record):
        raise SufficiencyGovernanceV2Refused("the reference identity record is not its own canonical record")
    return identity


@D.pinned
def construction_identity(identity: R.ReferenceIdentity) -> dict[str, Any]:
    """A reference's construction, without its role: builder, contract digest and settings, sealed by
    the identity's own serializer, so each setting keeps its exact type (S1-4)."""

    record = identity.as_record()
    return C._sealed(
        {
            "builder": record["builder"],
            "builder_contract_sha256": record["builder_contract_sha256"],
            "schema_version": CONSTRUCTION_IDENTITY_VERSION,
            "settings": record["settings"],
        }
    )


@D.pinned
def check_candidate_control(
    control_record: Any,
    candidate_record: Any,
    *,
    plan: Mapping[str, Any],
    registry: R.BuilderRegistry,
) -> dict[str, Any]:
    """Both identities rebuilt in their roles, resolved through the registry against the plan, and
    different in their role-independent construction."""

    control = reconstruct_identity(control_record, role=_v1.CONTROL_REFERENCE_ROLE)
    candidate = reconstruct_identity(candidate_record, role=_v1.CANDIDATE_REFERENCE_ROLE)
    built = {item.role: construction_identity(item) for item in (control, candidate)}
    if built[control.role][C.DIGEST_FIELD] == built[candidate.role][C.DIGEST_FIELD]:
        raise SufficiencyGovernanceV2Refused("candidate and control are the same construction under two roles")
    try:
        validated = C.validate_capture_plan(copy.deepcopy(dict(plan)))
        # R1's certified identity check: each builder resolved by name and contract, its settings
        # validated against the plan's OHLCV providers
        R._check_identities((control, candidate), validated, registry)
    except (R.ReferenceRefused, C.CaptureRefused) as exc:
        raise SufficiencyGovernanceV2Refused(f"the reference identities do not resolve: {exc}") from exc
    # sealed by the identity's own serializer, the identity records kept exactly as rebuilt
    return C._sealed(
        {
            "builder_registry_sha256": registry.as_record()[C.DIGEST_FIELD],
            "candidate": {"construction": built[candidate.role], "identity": candidate.as_record()},
            "control": {"construction": built[control.role], "identity": control.as_record()},
            "plan_sha256": validated[C.DIGEST_FIELD],  # the plan's own R1 digest (S1-4)
            "schema_version": "PROSPECTIVE_SUFFICIENCY_CANDIDATE_CONTROL_IDENTITY_V1",
        }
    )


# ---------------------------------------------------------------------------
# The stage-1 definition
# ---------------------------------------------------------------------------


@D.pinned
def stage1_children(*, root: Path | None = None) -> dict[str, dict[str, Any]]:
    children = {**carried_children(root=root), **rederived_children(root=root)}
    children["change_manifest.json"] = change_manifest(root=root)
    return dict(sorted(children.items()))


@D.pinned
def stage1_definition(*, root: Path | None = None) -> dict[str, Any]:
    """The definition as it stands after stage 1: not frozen, binding the children built so far."""

    children = stage1_children(root=root)
    return _with_definition_hash(
        {
            "certified_parent": {
                "corpus_sha256": CERTIFIED_R1_CORPUS_SHA256,
                "namespace": CERTIFIED_R1_NAMESPACE,
                "review": CERTIFIED_R1_REVIEW,
            },
            "child_definition_sha256": {name: child[DEFINITION_FIELD] for name, child in children.items()},
            "collection_authorized": COLLECTION_AUTHORIZED,
            "failed_governance_lineage": {
                "authoritative": False,
                "hashes": list(FAILED_GOVERNANCE_HASHES),
                "namespace": V1_GOVERNANCE_NAMESPACE,
                "superseded_before_collection": True,
            },
            "governance_version": GOVERNANCE_VERSION,
            "program_ticket": PROGRAM_TICKET,
            "schema_version": DEFINITION_VERSION,
            "stage": STAGE,
            "status": GOVERNANCE_STATUS,
            "workstream": WORKSTREAM,
        }
    )


def _check_closed(names: Sequence[str]) -> None:
    if len(set(names)) != len(names):
        raise SufficiencyGovernanceV2Refused("a child appears twice")


_check_closed(tuple(CARRIED_CHILDREN) + tuple(REDERIVED_CHILDREN) + tuple(REPLACED_CHILDREN))


# ===========================================================================
# Stage 2a (G10): the sealed replay's derivations, over R1's certified owners
# ===========================================================================
#
# Nothing below reads a numerator, an aggregate or an outcome into what it returns: the per-slot
# records R1's owners compute (numerator hits among them) stay inside the sealed process, and only
# the closed projection leaves it (G3, G7).

from btc_predictor.config import load_strategy_config  # noqa: E402
from btc_predictor.research import prospective_r1_acceptance as A  # noqa: E402

SYNTHETIC_ACCEPTANCE_REPLAY = "SYNTHETIC_ACCEPTANCE_REPLAY"
PRODUCTION_CAPTURE_REPLAY = "PRODUCTION_CAPTURE_REPLAY"  # stage 2b
REPLAY_PATHS = (PRODUCTION_CAPTURE_REPLAY, SYNTHETIC_ACCEPTANCE_REPLAY)
PROJECTION_VERSION = "PROSPECTIVE_SUFFICIENCY_V2_BLIND_PROJECTION_V1"
COVERAGE_MAPPING_VERSION = "PROSPECTIVE_SUFFICIENCY_V2_COVERAGE_MAPPING_V1"
WARMUP_MAPPING_VERSION = "PROSPECTIVE_SUFFICIENCY_V2_WARMUP_MAPPING_V1"
DISCLOSURE_TABLE_VERSION = "PROSPECTIVE_SUFFICIENCY_V2_DISCLOSURE_TABLE_V1"
CADENCE_DAILY = "DAILY_DECISION"
CADENCE_HOURLY = "HOURLY_STOP_SLOT"
STANDING_WARMUP = "WARMUP"
STANDING_EVALUATION = "EVALUATION"

# the public, coarse categories (GD-4, G7): the coverage arithmetic, and nothing of a comparison
PUBLIC_COUNTED = "COUNTED"
PUBLIC_COVERED = "COVERED_NOT_COUNTED"
PUBLIC_NOT_COVERED = "NOT_COVERED"
PUBLIC_WARMUP = "WARMUP"
PUBLIC_CATEGORIES = (PUBLIC_COUNTED, PUBLIC_COVERED, PUBLIC_NOT_COVERED, PUBLIC_WARMUP)

# the internal classes are the carried V1 coverage policy's own categories (GD-R1-4's equivalence)
V1_EVALUATED = "EVALUATED"
V1_NOT_IN_UNIVERSE = "NOT_IN_UNIVERSE"
V1_NOT_COMPARABLE = "NOT_COMPARABLE"
V1_DATA_QUALITY_FAIL = "DATA_QUALITY_FAIL"
V1_PIT_INVALID = "PIT_INVALID"
V1_REFERENCE_UNAVAILABLE = "REFERENCE_UNAVAILABLE"
V1_SOURCE_UNAVAILABLE = "SOURCE_UNAVAILABLE"
V1_WARMUP_INCOMPLETE = "WARMUP_INCOMPLETE"
V1_REPLAYED = (V1_EVALUATED, V1_NOT_COMPARABLE, V1_NOT_IN_UNIVERSE)
V1_FAILURES = (V1_DATA_QUALITY_FAIL, V1_PIT_INVALID, V1_REFERENCE_UNAVAILABLE, V1_SOURCE_UNAVAILABLE, V1_WARMUP_INCOMPLETE)

# GD-5, GD-R1-4: each of R1's sixteen reasons to exactly one V1 coverage category. A reason is a
# legitimate exclusion only when it is a replayed fact about a track's state with no evidence missing
# (no open control stop; one track in a position or without a positive size while the other permits).
REASON_COVERAGE = {
    "CANDIDATE_REFERENCE_UNAVAILABLE": V1_REFERENCE_UNAVAILABLE,
    "CANDIDATE_TRACK_NOT_EVALUABLE": V1_SOURCE_UNAVAILABLE,
    "CONTROL_REFERENCE_UNAVAILABLE": V1_REFERENCE_UNAVAILABLE,
    "CONTROL_STOP_IDENTITY_UNAVAILABLE": V1_SOURCE_UNAVAILABLE,
    "CONTROL_TRACK_HAS_NO_ACTIVE_STOP": V1_NOT_COMPARABLE,
    "CONTROL_TRACK_NOT_EVALUABLE": V1_SOURCE_UNAVAILABLE,
    "EXOGENOUS_INPUT_DIVERGED": V1_SOURCE_UNAVAILABLE,
    "HARD_DATA_QUALITY_GATE_FAILED": V1_DATA_QUALITY_FAIL,
    "NO_PRIOR_OBSERVABLE_REFERENCE_PRICE": V1_REFERENCE_UNAVAILABLE,
    "ONE_TRACK_POSITION_ACTIVE_ONE_TRACK_FLAT": V1_NOT_COMPARABLE,
    "ONE_TRACK_PRODUCED_NO_POSITIVE_RISK_SIZE": V1_NOT_COMPARABLE,
    "PRIOR_REFERENCE_SESSION_MISSING": V1_REFERENCE_UNAVAILABLE,
    "PROVIDER_QUORUM_ABSENT": V1_SOURCE_UNAVAILABLE,
    "REQUIRED_INPUT_MISSING": V1_SOURCE_UNAVAILABLE,
    "REQUIRED_INPUT_NOT_YET_AVAILABLE_AT_DECISION_TIME": V1_PIT_INVALID,
    "WARMUP_HISTORY_INCOMPLETE": V1_WARMUP_INCOMPLETE,
}
_PUBLIC_OF = {
    V1_EVALUATED: PUBLIC_COUNTED,
    V1_NOT_IN_UNIVERSE: PUBLIC_COVERED,
    V1_NOT_COMPARABLE: PUBLIC_COVERED,
    **{failure: PUBLIC_NOT_COVERED for failure in V1_FAILURES},
}

# S2A-1: each requirement's own components, V1's row predicate resolved to R1's features. A row is met
# when its own value is present and every component's row is met (V1's composite-inheritance rule);
# a row without components is a leaf, met when its value is present. The selected components are the
# ones R1's certified composition passes its owner: the core regime model's four scores, the trend
# score's two momenta and two weekly distances, the volatility score's three inputs.
WARMUP_COMPONENTS = {
    "FLOW_ACCEL": ("ETF_NORM_20D", "ETF_NORM_5D"),
    # V1's full-flow row names CVD and spot dominance beside R1's core ETF model's inputs
    "FLOW_SCORE": ("CVD_SPREAD", "ETF_NORM_20D", "ETF_NORM_5D", "FLOW_ACCEL", "SPOT_DOMINANCE"),
    "FUNDING_HEALTH": ("FUNDING_ZSCORE_180D",),
    "FUTURES_BASIS_HEALTH": ("FUTURES_BASIS_ZSCORE_180D",),
    "OI_GROWTH_HEALTH": ("OI_GROWTH_ZSCORE_180D",),
    "OI_INTENSITY_PERCENTILE_180D": ("OI_INTENSITY",),
    "ORDERLINESS_SCORE": ("VOL_PERCENTILE_2Y",),
    # S2A-R1-1: R1's leverage-health input is the intensity owner's health, derived from its percentile
    "POSITIONING_SCORE": ("FUNDING_HEALTH", "FUTURES_BASIS_HEALTH", "OI_GROWTH_HEALTH", "OI_INTENSITY_PERCENTILE_180D"),
    "REGIME_SCORE": ("FLOW_SCORE", "POSITIONING_SCORE", "TREND_SCORE", "VOLATILITY_SCORE"),
    "REGIME_SMOOTHED_SCORE": ("REGIME_SCORE",),
    "TREND_SCORE": ("HIGH_DISTANCE_52W", "MA_DISTANCE_20W", "MOMENTUM_12W", "MOMENTUM_4W"),
    # G11: the certified owner's RV7 / RV60, not V1's row text (RV_7 and RV_20); RV_20 keeps its own row
    "VOL_COMPRESSION_RATIO": ("RV_60", "RV_7"),
    "VOL_PERCENTILE_2Y": ("RV_20",),
    "VOLATILITY_SCORE": ("ORDERLINESS_SCORE", "VOL_COMPRESSION_RATIO", "VOL_PERCENTILE_2Y"),
}
G11_COMPRESSION_CORRECTION = {
    "bound_predicate": "RV_7 and RV_60 are both complete and RV_60 is non-zero; a record with a zero RV_60 and a "
    "compression value refuses, since the owner withholds its value then",
    "owner": "btc_predictor.features.volatility.volatility_compression_ratio: RV7 / RV60, as R1's composition and "
    "Rulebook v1.2 compute it",
    "ruling": "G11 (2027-01-02)",
    "v1_row_text": "RV_7 and RV_20 are both complete and RV_20 is non-zero",
}
# S2A-R1-1: R1's composition guards that withhold a complete owner's output (the zero-variance guards),
# by the owner each names in the decision's guard_refusals; a withheld requirement is unmet, not a refusal
GUARDED_OWNERS = {
    "FUNDING_HEALTH": "funding_health",
    "FUTURES_BASIS_HEALTH": "futures_basis_health",
    "OI_GROWTH_HEALTH": "open_interest_growth_health",
}
# S2A-1: the owner result whose completeness is exactly one requirement's, by its owner key and the
# feature id it carries. For a multi-output owner, its completeness is its last output's: the positioning
# intensity owner is complete exactly when the percentile is (its current intensity can come earlier),
# the three health owners exactly when the health is.
OWNER_CROSS_CHECK = {
    "CVD_SPREAD": ("cvd_spread", "CVD_SPREAD"),
    "FLOW_ACCEL": ("etf_flow_acceleration", "FLOW_ACCEL"),
    "FLOW_SCORE": ("flow_score", "FLOW_SCORE"),
    "FUNDING_HEALTH": ("funding_health", "FUNDING_HEALTH"),
    "FUTURES_BASIS_HEALTH": ("futures_basis_health", "FUTURES_BASIS_HEALTH"),
    "OI_GROWTH_HEALTH": ("open_interest_growth_health", "OI_GROWTH_HEALTH"),
    "OI_INTENSITY_PERCENTILE_180D": ("open_interest_intensity", "OI_INTENSITY"),
    "ORDERLINESS_SCORE": ("orderliness", "ORDERLINESS_SCORE"),
    "POSITIONING_SCORE": ("positioning_score", "POSITIONING_SCORE"),
    "REGIME_SCORE": ("regime_score", "REGIME_SCORE"),
    "REGIME_SMOOTHED_SCORE": ("regime_smoothing", "REGIME_SMOOTHED_SCORE"),
    "RV_20": ("rv_20", "RV_20"),
    "RV_60": ("rv_60", "RV_60"),
    "RV_7": ("rv_7", "RV_7"),
    "SPOT_DOMINANCE": ("spot_perp_participation", "SPOT_DOMINANCE"),
    "TREND_SCORE": ("trend_score", "TREND_SCORE"),
    "VOL_COMPRESSION_RATIO": ("volatility_compression", "VOL_COMPRESSION_RATIO"),
    "VOL_PERCENTILE_2Y": ("volatility_percentile", "VOL_PERCENTILE_2Y"),
    "VOLATILITY_SCORE": ("volatility_score", "VOLATILITY_SCORE"),
}
WARMUP_MET = "MET"
WARMUP_UNMET = "UNMET"
_WARMUP_PREDICATE = (
    "a requirement is met at a daily decision when the decision record's value of its feature is present and "
    "every one of its components is met: R1's composition sets each feature from its own owner's output, absent "
    "unless the owner's evaluability predicate holds (enough qualifying observations in its trailing window and "
    "every upstream initialization met from PIT inputs, V1's WARMUP_EVALUABILITY_RULE), and a composite is met "
    "only when every component is (V1's composite-inheritance rule). Where an owner result's completeness is "
    "exactly a requirement's, it must agree with the value's presence, and an absent result (the owner never ran) "
    "allows no value, or the record refuses"
)


@D.pinned
def warmup_mapping() -> dict[str, Any]:
    """GD-R1-3, GD-R2-2: exactly V1's 33 feature warmup requirements, each to R1's owner-derived evidence.
    No generic not-applicable standing: conditional owners outside the 33 (setups, sizing, buffers,
    stops, structure per setup) never enter the predicate."""

    # S2A-R1-5: V1's live warmup rows, type for type, are its certified warmup definition's
    contract = _live_v1(_v1.warmup_history_contract(), "warmup history")
    if not _same_json(contract, certified_v1_child("warmup_history")):
        raise SufficiencyGovernanceV2Refused("V1's live warmup rows are not its certified warmup definition")
    rows = contract["rows"]
    composed = certified_r1_child("composition_contract")["feature_names"]
    if set(rows) != set(composed) or len(rows) != 33 or len(composed) != 33:
        raise SufficiencyGovernanceV2Refused("V1's 33 warmup rows are not exactly R1's 33 composed features")
    named = set(WARMUP_COMPONENTS) | {c for cs in WARMUP_COMPONENTS.values() for c in cs} | set(OWNER_CROSS_CHECK)
    if named - set(rows):
        raise SufficiencyGovernanceV2Refused("the warmup mapping names a feature outside the 33")
    _warmup_order()  # the components form no cycle
    return _with_definition_hash(
        {
            "composite_inheritance_rule": contract["composite_inheritance_rule"],
            "conditional_owners_outside_the_inventory": "setups, sizing, risk budget, buffers, invalidation, stops, "
            "reward/risk and structure per setup, entry action and conviction, the flags: none is a warmup requirement",
            "evaluation_start": "the first scheduled daily decision instant at which all 33 requirements are met on both "
            "tracks; its hourly slots begin at the same instant; slots before it are accounted as warmup; after it a "
            "requirement unmet at a later slot is a coverage matter for that slot, never a restart (G6)",
            "not_applicable_rows": [],
            "predicate": _WARMUP_PREDICATE,
            "compression_correction": dict(G11_COMPRESSION_CORRECTION),
            "requirements": {
                name: {
                    "components": list(WARMUP_COMPONENTS.get(name, ())),
                    "owner_completeness": list(OWNER_CROSS_CHECK[name]) if name in OWNER_CROSS_CHECK else None,
                    "r1_field": f"decision.features.{name}",
                    "v1_predicate": rows[name]["evaluability_predicate"],
                    "v1_row_sha256": _digest(_json_form(rows[name])),
                }
                for name in sorted(rows)
            },
            "schema_version": WARMUP_MAPPING_VERSION,
            "certified_r1_composition_contract_sha256": certified_r1_child("composition_contract")[M.DIGEST_FIELD],
            "v1_warmup_history_sha256": contract["definition_sha256"],
            "v1_warmup_rule": _v1.WARMUP_EVALUABILITY_RULE,
        }
    )


def _warmup_order() -> tuple[str, ...]:
    """The 33 requirements, each after all of its components; a cycle refuses."""

    names = sorted(_v1.warmup_history_contract()["rows"])
    order: list[str] = []
    visiting: set[str] = set()

    def visit(name: str) -> None:
        if name in order:
            return
        if name in visiting:
            raise SufficiencyGovernanceV2Refused(f"the warmup components cycle through {name}")
        visiting.add(name)
        for component in WARMUP_COMPONENTS.get(name, ()):
            visit(component)
        visiting.discard(name)
        order.append(name)

    for name in names:
        visit(name)
    return tuple(order)


@D.pinned
def warmup_standing(decision: Mapping[str, Any] | None) -> dict[str, str]:
    """Each of the 33 requirements MET or UNMET at one track's daily decision, by its own owner-derived
    predicate (S2A-1); no decision (its decision bar absent) leaves every requirement unmet."""

    names = sorted(_v1.warmup_history_contract()["rows"])
    if decision is None:
        return {name: WARMUP_UNMET for name in names}
    features, results = decision["features"], decision["owner_results"]
    if set(features) != set(names):
        raise SufficiencyGovernanceV2Refused("a decision record's features are not the 33 requirements")
    guarded = {refusal.get("owner") for refusal in decision.get("guard_refusals") or () if isinstance(refusal, Mapping)}
    for name, (key, feature_id) in OWNER_CROSS_CHECK.items():
        present = features[name] is not None
        result = results.get(key)
        if result is None:
            # the owner did not run at this decision (its inputs never reached it): no value either
            if present:
                raise SufficiencyGovernanceV2Refused(f"{name} has a value but its owner result {key} is absent")
        elif not isinstance(result, Mapping) or result.get("feature_id") != feature_id or type(result.get("complete")) is not bool:
            raise SufficiencyGovernanceV2Refused(f"{name}'s owner result {key} is not the one it is bound to")
        elif present and not result["complete"]:
            raise SufficiencyGovernanceV2Refused(f"{name} has a value but its owner result is incomplete")
        elif result["complete"] and not present and GUARDED_OWNERS.get(name) not in guarded:
            # a complete owner's value is withheld only by a recorded composition guard (S2A-R1-1)
            raise SufficiencyGovernanceV2Refused(f"{name}'s complete owner result has no value and no recorded guard")
    rv60 = features["RV_60"]
    if rv60 is not None and Decimal(str(rv60)) == 0 and features["VOL_COMPRESSION_RATIO"] is not None:
        # G11: the certified owner withholds compression over a zero RV_60
        raise SufficiencyGovernanceV2Refused("VOL_COMPRESSION_RATIO has a value over a zero RV_60")
    standing: dict[str, str] = {}
    for name in _warmup_order():
        met = features[name] is not None and all(standing[component] == WARMUP_MET for component in WARMUP_COMPONENTS.get(name, ()))
        if name == "VOL_COMPRESSION_RATIO" and met:
            met = Decimal(str(features["RV_60"])) != 0  # G11's non-zero RV_60, in the predicate itself
        standing[name] = WARMUP_MET if met else WARMUP_UNMET
    return dict(sorted(standing.items()))


@D.pinned
def evaluation_start(control: X.TrackChronology, candidate: X.TrackChronology) -> str | None:
    """G6: the first daily decision instant at which all 33 requirements are met on both tracks."""

    for control_entry, candidate_entry in zip(control.entries, candidate.entries, strict=True):
        if control_entry["daily"] is None:
            continue
        if control_entry["decision_time"] != candidate_entry["decision_time"]:
            raise SufficiencyGovernanceV2Refused("the two tracks share one daily decision schedule")
        if all(
            value == WARMUP_MET
            for entry in (control_entry, candidate_entry)
            for value in warmup_standing(entry["decision"]).values()
        ):
            return control_entry["decision_time"]
    return None


@D.pinned
def coverage_mapping() -> dict[str, Any]:
    """GD-5, GD-R1-4, GD-R2-4: every R1 result to one V1 coverage category, with the precedence, the
    facts per cadence and the arithmetic, and the equivalence to the public coarse categories."""

    if set(REASON_COVERAGE) != set(T.REASON_VOCABULARY):
        raise SufficiencyGovernanceV2Refused("the coverage mapping does not cover exactly R1's reason vocabulary")
    policy = v1_child("coverage_policy.json")
    if tuple(sorted(policy["blind_categories_counting_as_authoritatively_replayed"])) != tuple(sorted(V1_REPLAYED)) or (
        tuple(sorted(policy["blind_categories_counting_as_coverage_failure"])) != tuple(sorted(V1_FAILURES))
    ):
        raise SufficiencyGovernanceV2Refused("the carried coverage policy names other categories")
    return _with_definition_hash(
        {
            "arithmetic": {
                "coverage_eligibility": "(in_denominator or a legitimate exclusion) and no hard failure",
                "coverage_rule": policy["comparison"],
                "historical_performance_denominator": "R1's in_denominator, its own and untouched",
                "raw_sufficiency_eligibility": "in_denominator and no hard failure",
            },
            "cadence_facts": {
                CADENCE_DAILY: "R1's per-metric record (state, reasons, universe path, in_denominator), both tracks' "
                "daily data_quality_fail, and both tracks' standing of all 33 warmup requirements at that decision, within "
                "the window the evaluation start opens",
                CADENCE_HOURLY: "R1's per-metric stop record (its stop inputs and unclassifiable reasons among its "
                "reasons), the hour's own receipt on the production path, and the warmup standing from the evaluation "
                "start, whose instant also opens the hourly slots",
            },
            "carried_coverage_policy_sha256": policy[DEFINITION_FIELD],
            "precedence": [
                "a daily slot where either track's decision has data_quality_fail is DATA_QUALITY_FAIL for every decision metric",
                "else a daily slot after the evaluation start where any of the 33 warmup requirements is unmet on either track "
                "is WARMUP_INCOMPLETE for every decision metric (V1: until WARMUP_HISTORY_COMPLETE a slot enters no evaluable "
                "metric universe); the start and the coverage denominator stand (G6, S2A-2)",
                "else any reason mapped to a coverage failure gives that failure (the first in the policy's order)",
                "else a reason mapped to NOT_COMPARABLE gives NOT_COMPARABLE, a legitimate exclusion",
                "else EVALUATED inside the metric's universe is EVALUATED, outside it NOT_IN_UNIVERSE",
            ],
            "public_categories": {category: _PUBLIC_OF[category] for category in (*V1_REPLAYED, *V1_FAILURES)},
            "public_warmup": "every slot before the evaluation start is WARMUP: accounted, outside the coverage denominator",
            "reason_coverage": dict(sorted(REASON_COVERAGE.items())),
            "schema_version": COVERAGE_MAPPING_VERSION,
        }
    )


def _coverage_class(record: Mapping[str, Any], *, hard_failure: bool, warmup_incomplete: bool = False) -> str:
    """One slot's one metric, to its V1 coverage category, by the frozen precedence."""

    reasons = record["reason_codes"]
    # S2A-5: the vocabulary is checked first, so no precedence can pass an unmapped reason
    if any(reason not in REASON_COVERAGE for reason in reasons):
        raise SufficiencyGovernanceV2Refused("a slot's reason is outside the coverage mapping")
    if hard_failure:
        return V1_DATA_QUALITY_FAIL
    if warmup_incomplete:
        # S2A-2: a requirement unmet at a later daily decision; the start and the denominator stand
        return V1_WARMUP_INCOMPLETE
    classes = [REASON_COVERAGE[reason] for reason in reasons]
    for failure in V1_FAILURES:
        if failure in classes:
            return failure
    if V1_NOT_COMPARABLE in classes:
        return V1_NOT_COMPARABLE
    if record["state"] != _v1.STATE_EVALUATED or reasons:
        raise SufficiencyGovernanceV2Refused("a slot's state and reasons disagree")
    return V1_EVALUATED if record["in_denominator"] else V1_NOT_IN_UNIVERSE


@D.pinned
def openings_from_states(states: Sequence[Mapping[str, Any]]) -> list[dict[str, str] | None]:
    """For each state record in order, the accepted ENTER that opened the position's current episode (its
    event time and source record), or None while flat, by the rule R1's stop installer uses: while a
    position is open, the episode begins at its latest accepted ENTER; an ADD, a TRIM or a STOP_MOVE keeps
    it; an EXIT closes it, and a later accepted ENTER opens a new one (S2A-6)."""

    out: list[dict[str, str] | None] = []
    for state in states:
        lifecycle = state.get("lifecycle")
        opening = None
        if lifecycle is not None and Decimal(lifecycle["quantity"]) > 0:
            for transition in lifecycle["transitions"]:
                if transition["accepted"] is True and transition["event"] == X.ENTER:
                    opening = {"event_time": transition["event_time"], "source_record_id": transition["source_record_id"]}
            if opening is None:
                raise SufficiencyGovernanceV2Refused("an open control position has no accepted opening ENTER")
        out.append(opening)
    return out


@D.pinned
def control_openings(control: X.TrackChronology) -> list[dict[str, str] | None]:
    """GD-9: at each hourly slot's open, the opening ENTER of the control position's current episode, read
    from the recomputed chronology's state at the slot's open, for every episode, not only the first."""

    return openings_from_states([state for _, state, _ in X.states_at_slot_opens(control)])


@D.pinned
def dependence_unit(metric: str, *, epoch_id: str, slot_id: str | None = None, opening: Mapping[str, str] | None = None) -> str:
    """The unit a counted slot is credited to, by the re-derived evidence-unit policy."""

    if metric in _v1.STOP_EVENT_METRICS:
        if opening is None:
            raise SufficiencyGovernanceV2Refused("a counted stop slot has no control position episode")
        return _digest({
            "certified_corpus_sha256": CERTIFIED_R1_CORPUS_SHA256,
            "control_position_opening_enter": {"event_time": opening["event_time"], "source_record_id": opening["source_record_id"]},
            "evaluation_epoch_id": epoch_id,
            "metric_name": metric,
            "policy_version": EVIDENCE_UNIT_POLICY_VERSION,
        })
    if not isinstance(slot_id, str) or not slot_id:
        raise SufficiencyGovernanceV2Refused("a counted daily slot has no canonical slot identity")
    if metric == _v1.RISK_SIZE_METRIC:
        return _digest({
            "certified_corpus_sha256": CERTIFIED_R1_CORPUS_SHA256,
            "evaluation_epoch_id": epoch_id,
            "metric_name": metric,
            "policy_version": EVIDENCE_UNIT_POLICY_VERSION,
            "slot_id": slot_id,
        })
    return slot_id


@D.pinned
def blind_slot_records(*, control: X.TrackChronology, candidate: X.TrackChronology, stop_source: Any) -> dict[str, Any]:
    """G5: build_metric_evidence's per-slot records, by R1's own per-slot owners, with no aggregate,
    so no real Stage-B aggregate is ever produced; its surrounding checks kept step for step (GD-9):
    the pair, the shared slot census and daily schedule, the configuration binding, the same-instant
    divergence into the hourly slots, the states at slot opens and the first divergences."""

    T._check_pair(control, candidate)
    control_entries, candidate_entries = control.entries, candidate.entries
    if [e["slot_id"] for e in control_entries] != [e["slot_id"] for e in candidate_entries]:
        raise SufficiencyGovernanceV2Refused("the two tracks share one slot census")
    configurations = {T.CONTROL: control.strategy_config_sha256, T.CANDIDATE: candidate.strategy_config_sha256}
    daily_slots = []
    for index, (control_entry, candidate_entry) in enumerate(zip(control_entries, candidate_entries, strict=True)):
        if (control_entry["daily"] is None) != (candidate_entry["daily"] is None):
            raise SufficiencyGovernanceV2Refused("the two tracks share one daily decision schedule")
        if control_entry["daily"] is None:
            continue
        daily_slots.append(
            {
                "candidate_entry_sha256": candidate_entry[M.DIGEST_FIELD],
                "control_entry_sha256": control_entry[M.DIGEST_FIELD],
                "daily_slot_id": control_entry["daily"]["daily_slot_id"],
                "decision_time": control_entry["decision_time"],
                "metrics": T._daily_slot(control_entry, candidate_entry, configurations),
                "trade_action_reproduction": {T.CONTROL: T._reproduction(control_entries, index),
                                              T.CANDIDATE: T._reproduction(candidate_entries, index)},
            }
        )
    diverged = {
        slot["decision_time"] for slot in daily_slots
        if _v1.EXOGENOUS_DIVERGENCE_REASON in slot["metrics"][_v1.REGIME_METRIC]["reason_codes"]
    }
    for chronology, entries in ((control, control_entries), (candidate, candidate_entries)):
        if any(entry["decision"] is not None and entry["decision"]["strategy_config_sha256"] != chronology.strategy_config_sha256
               for entry in entries):
            raise SufficiencyGovernanceV2Refused("a decision record binds its chronology's strategy configuration")
    control_states = X.states_at_slot_opens(control)
    candidate_states = X.states_at_slot_opens(candidate)
    divergences = T._first_divergences(control_states, candidate_states)
    stop_slots = []
    for entry, (hour, control_state, control_stop), (_, candidate_state, _), divergence in zip(
        control_entries, control_states, candidate_states, divergences, strict=True
    ):
        anchor, inputs, metrics = T._stop_slot(hour, control_state, control_stop, candidate_state, divergence, stop_source,
                                               configurations, entry["decision_time"] in diverged)
        stop_slots.append(
            {
                "anchor": anchor,
                "decision_time": entry["decision_time"],
                "inputs": inputs.as_record() if inputs is not None else None,
                "metrics": metrics,
                "observation_time": entry["observation_time"],
                "slot_id": entry["slot_id"],
            }
        )
    return {"daily_slots": daily_slots, "stop_slots": stop_slots}


@D.pinned
def slot_loop_witness(*, control: X.TrackChronology, candidate: X.TrackChronology, stop_source: Any) -> dict[str, Any]:
    """G5's witness, on synthetic chronologies only: the loop's per-slot records equal, field for field
    and type for type, the ones R1's public build_metric_evidence(synthetic=True) produces. It states
    only that it held, and the counts: no outcome-bearing digest leaves it (GD-4)."""

    loop = json.loads(M.canonical_json(blind_slot_records(control=control, candidate=candidate, stop_source=stop_source)))
    full = T.build_metric_evidence(control=control, candidate=candidate, stop_source=stop_source, synthetic=True)
    for key in ("daily_slots", "stop_slots"):
        if X.first_difference(full[key], loop[key]) is not None or not _same_json(full[key], loop[key]):
            raise SufficiencyGovernanceV2Refused(f"the slot loop's {key} differ from build_metric_evidence's")
    return {"daily_slots": len(loop["daily_slots"]), "held": True, "stop_slots": len(loop["stop_slots"])}


# the closed projection: a slot's and a metric's permitted fields, nothing else (GD-4, G7)
PROJECTION_SLOT_FIELDS = ("cadence", "decision_time", "manifest_sha256", "metrics", "slot_id", "standing")
PROJECTION_METRIC_FIELDS = ("category", "unit")
PROJECTION_FIELDS = (
    "certified_corpus_sha256", "coverage_mapping_sha256", "disclosure_table_sha256", "epoch_id",
    "evaluation_start", "evidence_unit_policy_sha256", "path", "schema_version", "slots", "source_sha256",
    "synthetic", "warmup_mapping_sha256", M.DIGEST_FIELD,
)
_EXCLUDED = [
    "numerator hits, aggregates, statistics and results, and risk relative differences",
    "either track's notionals, regime labels and scores, setup vectors, action envelopes and permission states",
    "stop-reaching outcomes, the candidate track's position state, first divergences and reproduction evidence",
    "R1's reason codes, the disagreement-revealing ones (ONE_TRACK_POSITION_ACTIVE_ONE_TRACK_FLAT, "
    "ONE_TRACK_PRODUCED_NO_POSITIVE_RISK_SIZE) and the role-specific ones among them",
    "the digest of any decision, chronology entry, state, sizing or metric record",
]


@D.pinned
def disclosure_table() -> dict[str, Any]:
    """G7: every field the projection may disclose, each with its necessity; all else is excluded."""

    return _with_definition_hash(
        {
            "coarsening": "R1's per-metric result becomes one of four public categories: COUNTED (in the raw "
            "sufficiency denominator, no hard failure), COVERED_NOT_COUNTED (replayed and legitimately outside it: "
            "outside the universe or NOT_COMPARABLE for a legitimate reason, merged so that neither is told from the "
            "other), NOT_COVERED (a coverage failure) and WARMUP (before the evaluation start)",
            "excluded": list(_EXCLUDED),
            "fields": {
                "projection.certified_corpus_sha256": "the parent the replay ran under",
                "projection.coverage_mapping_sha256": "the mapping the categories come from",
                "projection.disclosure_table_sha256": "this table",
                "projection.epoch_id": "the evaluation epoch the chronologies belong to",
                "projection.evaluation_start": "G6's joint start: the coverage window opens there",
                "projection.evidence_unit_policy_sha256": "the policy the units come from",
                "projection.path": "which replay path derived it",
                "projection.source_sha256": "the input-only identity of what was replayed",
                "projection.synthetic": "a synthetic projection is never admitted as real",
                "projection.warmup_mapping_sha256": "the mapping the start comes from",
                "slot.cadence": "which minima and which coverage denominator the slot belongs to",
                "slot.decision_time": "ordering, and the cutoff scan by whole timestamp groups",
                "slot.manifest_sha256": "the slot's input-only evidence manifest, for the frozen prefix",
                "slot.metrics.category": "the coverage arithmetic and the raw sufficiency count",
                "slot.metrics.unit": "distinct-unit counting, on a COUNTED slot only: the canonical daily slot, or a "
                "digest over the epoch and the daily slot (risk) or the control position's opening ENTER (stops), "
                "control behaviour and never a comparison",
                "slot.slot_id": "the scheduled slot's canonical identity, for complete accounting",
                "slot.standing": "WARMUP or EVALUATION, against the start",
                "response.command": "which sealed command ran; an acceptance response is bound to its requested tier, "
                "whose synthetic path, epoch and source its projection must carry",
                "response.manifest_sha256": "the verified launch's environment manifest, equal to the launch's own",
                "response.progress.<metric>.covered": "the coverage numerator, from the projection alone",
                "response.progress.<metric>.distinct_units": "the distinct units counted, from the projection alone",
                "response.progress.<metric>.raw_counted": "the raw sufficiency count, from the projection alone",
                "response.progress.<metric>.scheduled": "the coverage denominator, from the projection alone",
                "response.witness.daily_slots": "the daily slots the loop's witness compared, equal to the projection's",
                "response.witness.held": "that the loop's witness held; never a digest of what it compared",
                "response.witness.stop_slots": "the hourly slots the loop's witness compared, equal to the projection's",
            },
            "refusals": "a refusal in the sealed process carries a fixed code and the failing check's kind, never a "
            "value, a record or an outcome-bearing message",
            "schema_version": DISCLOSURE_TABLE_VERSION,
        }
    )


def _manifest(path: str, source_sha256: str, slot_id: str) -> str:
    """A slot's input-only manifest. On the synthetic path the inputs are the certified source itself,
    so the manifest binds the path, the source's identity and the slot; stage 2b's production manifest
    binds the receipt-prefix head and the admitted capture records instead."""

    return _digest({"path": path, "slot_id": slot_id, "source_sha256": source_sha256})


@D.pinned
def project_slots(
    records: Mapping[str, Any],
    *,
    control: X.TrackChronology,
    candidate: X.TrackChronology,
    path: str,
    epoch_id: str,
    source_sha256: str,
    synthetic: bool,
) -> dict[str, Any]:
    """The closed blind projection of one replay: per slot and metric, only the public category and,
    on a COUNTED slot, its dependence unit. It reads no numerator, evidence or reason into its output."""

    if path not in REPLAY_PATHS or type(synthetic) is not bool or synthetic != (path == SYNTHETIC_ACCEPTANCE_REPLAY):
        raise SufficiencyGovernanceV2Refused("a projection's path and its synthetic standing disagree")
    start = evaluation_start(control, candidate)
    openings = control_openings(control)
    decisions = {entry["decision_time"]: (entry, other) for entry, other in zip(control.entries, candidate.entries, strict=True)}
    if len(openings) != len(records["stop_slots"]):
        raise SufficiencyGovernanceV2Refused("the control openings do not cover every hourly slot")
    slots = []

    def standing(decision_time: str) -> str:
        return STANDING_EVALUATION if start is not None and decision_time >= start else STANDING_WARMUP

    for slot in records["daily_slots"]:
        control_entry, candidate_entry = decisions[slot["decision_time"]]
        hard = any(entry["decision"] is not None and entry["decision"]["data_quality"]["data_quality_fail"] is True
                   for entry in (control_entry, candidate_entry))
        warm = standing(slot["decision_time"])
        # S2A-2: every requirement judged again at each later decision, on both tracks
        unwarmed = warm == STANDING_EVALUATION and any(
            value == WARMUP_UNMET for entry in (control_entry, candidate_entry) for value in warmup_standing(entry["decision"]).values()
        )
        metrics = {}
        for metric in T.DAILY_METRICS:
            public = PUBLIC_WARMUP if warm == STANDING_WARMUP else _PUBLIC_OF[
                _coverage_class(slot["metrics"][metric], hard_failure=hard, warmup_incomplete=unwarmed)]
            unit = dependence_unit(metric, epoch_id=epoch_id, slot_id=slot["daily_slot_id"]) if public == PUBLIC_COUNTED else None
            metrics[metric] = {"category": public, "unit": unit}
        slots.append({"cadence": CADENCE_DAILY, "decision_time": slot["decision_time"],
                      "manifest_sha256": _manifest(path, source_sha256, slot["daily_slot_id"]), "metrics": metrics,
                      "slot_id": slot["daily_slot_id"], "standing": warm})
    for slot, opening in zip(records["stop_slots"], openings, strict=True):
        warm = standing(slot["decision_time"])
        metrics = {}
        for metric in T.STOP_METRICS:
            public = PUBLIC_WARMUP if warm == STANDING_WARMUP else _PUBLIC_OF[_coverage_class(slot["metrics"][metric], hard_failure=False)]
            unit = dependence_unit(metric, epoch_id=epoch_id, opening=opening) if public == PUBLIC_COUNTED else None
            metrics[metric] = {"category": public, "unit": unit}
        slots.append({"cadence": CADENCE_HOURLY, "decision_time": slot["decision_time"],
                      "manifest_sha256": _manifest(path, source_sha256, slot["slot_id"]), "metrics": metrics,
                      "slot_id": slot["slot_id"], "standing": warm})
    slots.sort(key=lambda item: (item["decision_time"], item["cadence"], item["slot_id"]))
    projection = C._sealed(
        {
            "certified_corpus_sha256": CERTIFIED_R1_CORPUS_SHA256,
            "coverage_mapping_sha256": coverage_mapping()[DEFINITION_FIELD],
            "disclosure_table_sha256": disclosure_table()[DEFINITION_FIELD],
            "epoch_id": epoch_id,
            "evaluation_start": start,
            "evidence_unit_policy_sha256": evidence_unit_policy()[DEFINITION_FIELD],
            "path": path,
            "schema_version": PROJECTION_VERSION,
            "slots": slots,
            "source_sha256": source_sha256,
            "synthetic": synthetic,
            "warmup_mapping_sha256": warmup_mapping()[DEFINITION_FIELD],
        }
    )
    check_projection(projection)
    return projection


def _is_hex64(value: Any) -> bool:
    return type(value) is str and len(value) == 64 and all(char in "0123456789abcdef" for char in value)


def _is_utc_instant(value: Any) -> bool:
    """An instant as R1 writes one: ISO-8601, UTC, and its own canonical text."""

    if type(value) is not str:
        return False
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return False
    return parsed.utcoffset() == timedelta(0) and parsed.isoformat() == value


def _canonical_slot(cadence: str, decision_time: str) -> str:
    """S2A-R1-2: a slot's canonical identity, rebuilt from V1's own scheduling owner from its cadence and
    decision instant; an instant that is not that cadence's scheduled decision refuses."""

    decided = datetime.fromisoformat(decision_time)
    if cadence == CADENCE_HOURLY:
        observation = decided - _v1.DECISION_DELAY - timedelta(hours=1)
        slots = _v1.scheduled_decision_slots(observation, observation, cadence=_v1.STOP_HOURLY_CADENCE)
    else:
        observation = decided - _v1.DECISION_DELAY - timedelta(days=1)
        slots = _v1.scheduled_decision_slots(observation, observation, cadence=_v1.STRATEGY_DAILY_CADENCE)
    if len(slots) != 1 or slots[0]["decision_time"] != decision_time:
        raise SufficiencyGovernanceV2Refused("a projected slot's instant is not its cadence's scheduled decision")
    return slots[0]["slot_id"]


@D.pinned
def check_projection(projection: Any) -> dict[str, Any]:
    """S2A-3: the projection's closed schema at every depth: exact JSON types, exactly its fields, the
    policy bindings of the children it names, canonical identifiers and instants, one slot per
    cadence and identity in canonical order, standings consistent with the start, a unit exactly on
    a COUNTED slot and of its metric's form, and its own digest."""

    if type(projection) is not dict or set(projection) != set(PROJECTION_FIELDS):
        raise SufficiencyGovernanceV2Refused("a projection has exactly its closed fields")
    try:
        X.strict_json(projection, "projection")  # no float, tuple or other stand-in at any depth
    except X.ChronologyRefused as exc:
        raise SufficiencyGovernanceV2Refused(f"a projection holds a value no canonical record holds: {exc}") from exc
    if projection.get(C.DIGEST_FIELD) != C._digest({k: v for k, v in projection.items() if k != C.DIGEST_FIELD}):
        raise SufficiencyGovernanceV2Refused("a projection does not carry its own digest")
    bound = {
        "certified_corpus_sha256": CERTIFIED_R1_CORPUS_SHA256,
        "coverage_mapping_sha256": coverage_mapping()[DEFINITION_FIELD],
        "disclosure_table_sha256": disclosure_table()[DEFINITION_FIELD],
        "evidence_unit_policy_sha256": evidence_unit_policy()[DEFINITION_FIELD],
        "schema_version": PROJECTION_VERSION,
        "warmup_mapping_sha256": warmup_mapping()[DEFINITION_FIELD],
    }
    for field, value in bound.items():
        if projection[field] != value:
            raise SufficiencyGovernanceV2Refused(f"a projection's {field} is not the governance's")
    if projection["path"] not in REPLAY_PATHS or type(projection["synthetic"]) is not bool or (
        projection["synthetic"] != (projection["path"] == SYNTHETIC_ACCEPTANCE_REPLAY)
    ):
        raise SufficiencyGovernanceV2Refused("a projection's path and its synthetic standing disagree")
    if type(projection["epoch_id"]) is not str or not projection["epoch_id"].strip() or not _is_hex64(projection["source_sha256"]):
        raise SufficiencyGovernanceV2Refused("a projection names its epoch and its source's digest")
    start = projection["evaluation_start"]
    if start is not None and not _is_utc_instant(start):
        raise SufficiencyGovernanceV2Refused("a projection's evaluation start is an instant or none")
    slots = projection["slots"]
    if type(slots) is not list:
        raise SufficiencyGovernanceV2Refused("a projection's slots are a list")
    keys = []
    for slot in slots:
        if type(slot) is not dict or set(slot) != set(PROJECTION_SLOT_FIELDS):
            raise SufficiencyGovernanceV2Refused("a projected slot has exactly its closed fields")
        expected = T.DAILY_METRICS if slot["cadence"] == CADENCE_DAILY else T.STOP_METRICS if slot["cadence"] == CADENCE_HOURLY else None
        if expected is None or type(slot["metrics"]) is not dict or set(slot["metrics"]) != set(expected):
            raise SufficiencyGovernanceV2Refused("a projected slot carries exactly its cadence's metrics")
        if not _is_utc_instant(slot["decision_time"]) or not _is_hex64(slot["slot_id"]) or not _is_hex64(slot["manifest_sha256"]):
            raise SufficiencyGovernanceV2Refused("a projected slot's instant and identities are canonical")
        if slot["slot_id"] != _canonical_slot(slot["cadence"], slot["decision_time"]):
            raise SufficiencyGovernanceV2Refused("a projected slot's identity is not V1's canonical slot for its instant")
        if projection["path"] == SYNTHETIC_ACCEPTANCE_REPLAY and slot["manifest_sha256"] != _manifest(
            projection["path"], projection["source_sha256"], slot["slot_id"]
        ):
            raise SufficiencyGovernanceV2Refused("a synthetic slot's manifest is not its derivation")
        warm = STANDING_EVALUATION if start is not None and slot["decision_time"] >= start else STANDING_WARMUP
        if slot["standing"] != warm:
            raise SufficiencyGovernanceV2Refused("a projected slot's standing disagrees with the evaluation start")
        for metric, item in slot["metrics"].items():
            if type(item) is not dict or set(item) != set(PROJECTION_METRIC_FIELDS) or item["category"] not in PUBLIC_CATEGORIES:
                raise SufficiencyGovernanceV2Refused("a projected metric carries only a public category and a unit")
            if (item["unit"] is not None) != (item["category"] == PUBLIC_COUNTED):
                raise SufficiencyGovernanceV2Refused("a unit is disclosed exactly on a COUNTED slot")
            if (item["category"] == PUBLIC_WARMUP) != (slot["standing"] == STANDING_WARMUP):
                raise SufficiencyGovernanceV2Refused("a slot's standing and its categories disagree")
            if item["unit"] is not None and metric == _v1.RISK_SIZE_METRIC and item["unit"] != dependence_unit(
                metric, epoch_id=projection["epoch_id"], slot_id=slot["slot_id"]
            ):
                raise SufficiencyGovernanceV2Refused("a risk unit is not its derivation")
            if item["unit"] is not None:
                daily_unit = slot["cadence"] == CADENCE_DAILY and metric != _v1.RISK_SIZE_METRIC
                if not _is_hex64(item["unit"]) or (daily_unit and item["unit"] != slot["slot_id"]) or (
                    not daily_unit and item["unit"] == slot["slot_id"]
                ):
                    raise SufficiencyGovernanceV2Refused("a unit is not of its metric's form")
        keys.append((slot["decision_time"], slot["cadence"], slot["slot_id"]))
    if keys != sorted(keys) or len({(cadence, slot_id) for _, cadence, slot_id in keys}) != len(keys) or (
        len({(time, cadence) for time, cadence, _ in keys}) != len(keys)
    ):
        raise SufficiencyGovernanceV2Refused("a projection's slots are unique and in canonical order")
    # S2A-R1-2: complete accounting: every scheduled hourly slot between the first and the last, and
    # exactly the daily decisions among them, each once
    hourly = [datetime.fromisoformat(time) for time, cadence, _ in keys if cadence == CADENCE_HOURLY]
    daily = [time for time, cadence, _ in keys if cadence == CADENCE_DAILY]
    if any(later - earlier != timedelta(hours=1) for earlier, later in zip(hourly, hourly[1:])):
        raise SufficiencyGovernanceV2Refused("a projection's hourly slots are not the complete scheduled census")
    # a daily decision instant is the one whose observation close, the decision delay before it, is 00:00 UTC
    expected_daily = [time.isoformat() for time in hourly
                      if (time - _v1.DECISION_DELAY).time() == datetime.min.time()]
    if daily != expected_daily:
        raise SufficiencyGovernanceV2Refused("a projection's daily slots are not exactly the daily decisions of its census")
    if start is not None and start not in {time for time, cadence, _ in keys if cadence == CADENCE_DAILY}:
        raise SufficiencyGovernanceV2Refused("a projection's evaluation start is one of its daily decisions")
    return projection


@D.pinned
def projection_progress(projection: Mapping[str, Any]) -> dict[str, Any]:
    """What the monitor derives from the projection alone, per metric: the scheduled evaluation slots,
    the covered ones, the raw count and the distinct units. No outcome enters it."""

    check_projection(projection)
    progress = {}
    for metric in _v1.TARGET_METRICS:
        items = [slot["metrics"][metric] for slot in projection["slots"] if metric in slot["metrics"] and slot["standing"] == STANDING_EVALUATION]
        counted = [item for item in items if item["category"] == PUBLIC_COUNTED]
        covered = [item for item in items if item["category"] in (PUBLIC_COUNTED, PUBLIC_COVERED)]
        progress[metric] = {"covered": len(covered), "distinct_units": len({item["unit"] for item in counted}),
                            "raw_counted": len(counted), "scheduled": len(items)}
    return progress


SEALED_RESPONSE_FIELDS = ("command", "manifest_sha256", "progress", "projection", "witness")
WITNESS_FIELDS = ("daily_slots", "held", "stop_slots")
PROGRESS_FIELDS = ("covered", "distinct_units", "raw_counted", "scheduled")


@D.pinned
def acceptance_epoch(tier: str) -> str:
    return f"SYNTHETIC_ACCEPTANCE_{tier}"


@D.pinned
def acceptance_source_sha256(tier: str) -> str:
    """The input-only identity of one of R1's certified tiers on the synthetic acceptance path."""

    return _digest({"certified_corpus_sha256": CERTIFIED_R1_CORPUS_SHA256, "path": SYNTHETIC_ACCEPTANCE_REPLAY, "tier": tier})


@D.pinned
def check_sealed_response(response: Any, *, tier: str, manifest_sha256: str) -> dict[str, Any]:
    """S2A-3, S2A-R1-3: the whole response a sealed replay prints: exact JSON types at every depth, its
    closed fields, its binding to the requested tier (the synthetic path, that tier's epoch and source)
    and to the verified launch's manifest, the closed projection, the witness's standing against the
    projection's slot counts, and the progress derived from the projection alone, type for type."""

    if type(response) is not dict or set(response) != set(SEALED_RESPONSE_FIELDS):
        raise SufficiencyGovernanceV2Refused("a sealed response has exactly its closed fields")
    try:
        X.strict_json(response, "sealed response")
    except X.ChronologyRefused as exc:
        raise SufficiencyGovernanceV2Refused(f"a sealed response holds a value no canonical record holds: {exc}") from exc
    if response["command"] != "acceptance" or not _is_hex64(response["manifest_sha256"]) or response["manifest_sha256"] != manifest_sha256:
        raise SufficiencyGovernanceV2Refused("a sealed response names its command and its verified environment manifest")
    if tier not in A.TIERS:
        raise SufficiencyGovernanceV2Refused("the tier is one of R1's two acceptance tiers")
    projection = check_projection(response["projection"])
    if (projection["path"], projection["synthetic"], projection["epoch_id"], projection["source_sha256"]) != (
        SYNTHETIC_ACCEPTANCE_REPLAY, True, acceptance_epoch(tier), acceptance_source_sha256(tier)
    ):
        raise SufficiencyGovernanceV2Refused("a sealed response's projection is not the requested tier's synthetic replay")
    witness = response["witness"]
    daily = sum(1 for slot in projection["slots"] if slot["cadence"] == CADENCE_DAILY)
    hourly = sum(1 for slot in projection["slots"] if slot["cadence"] == CADENCE_HOURLY)
    if type(witness) is not dict or set(witness) != set(WITNESS_FIELDS) or witness["held"] is not True or (
        type(witness["daily_slots"]) is not int or type(witness["stop_slots"]) is not int
        or (witness["daily_slots"], witness["stop_slots"]) != (daily, hourly)
    ):
        raise SufficiencyGovernanceV2Refused("a sealed response's witness is its held standing and the projection's counts")
    if not _same_json(response["progress"], projection_progress(projection)):
        raise SufficiencyGovernanceV2Refused("a sealed response's progress is not the projection's own")
    return response


@D.pinned
def sealed_acceptance_replay(tier: str) -> dict[str, Any]:
    """The synthetic acceptance path (GD-1) over one of R1's own tiers: both tracks recomputed on the
    tier's certified source, the slot-loop witness, and the closed projection. Inside the sealed
    process only; what it returns is the projection, the witness's standing and the progress."""

    if tier not in A.TIERS:
        raise SufficiencyGovernanceV2Refused("the tier is one of R1's two acceptance tiers")
    source = A._tier_source(tier)
    genesis, last = A._TIER_BOUNDS[tier]
    config = load_strategy_config()
    tracks = {
        role: X.run_track_chronology(role=role, genesis_cutoff=genesis, last_decision=last, inputs=source, config=config)
        for role in (T.CONTROL, T.CANDIDATE)
    }
    witness = slot_loop_witness(control=tracks[T.CONTROL], candidate=tracks[T.CANDIDATE], stop_source=source)
    records = blind_slot_records(control=tracks[T.CONTROL], candidate=tracks[T.CANDIDATE], stop_source=source)
    projection = project_slots(records, control=tracks[T.CONTROL], candidate=tracks[T.CANDIDATE], path=SYNTHETIC_ACCEPTANCE_REPLAY,
                               epoch_id=acceptance_epoch(tier), source_sha256=acceptance_source_sha256(tier), synthetic=True)
    return {"progress": projection_progress(projection), "projection": projection,
            "witness": {"daily_slots": witness["daily_slots"], "held": witness["held"], "stop_slots": witness["stop_slots"]}}


@D.pinned
def coverage_holds(covered: int, scheduled: int) -> bool:
    """The carried coverage rule, by exact integers: covered * 100 >= scheduled * 99, over a non-empty
    window; an empty window never holds."""

    if type(covered) is not int or type(scheduled) is not int or covered < 0 or scheduled < 0 or covered > scheduled:
        raise SufficiencyGovernanceV2Refused("coverage counts are non-negative integers, the covered within the scheduled")
    return scheduled > 0 and covered * 100 >= scheduled * 99
