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
    "sha256(policy version, metric name, certified R1 corpus hash, evaluation epoch id, the slot id of the control "
    "position's opening ENTER)"
)
_STOP_UNIT_FIELDS = {
    "control_position_opening_slot_id": (
        "the slot of the accepted ENTER that opened the control position's current episode, derived only from the "
        "recomputed control chronology; control behaviour, never a comparison (GD-R1-5)"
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


_STOP_IDENTITY_FIELDS = ("control_position_opening_slot_id", "control_position_root_opening_transition_sha256", "evaluation_epoch_id")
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
