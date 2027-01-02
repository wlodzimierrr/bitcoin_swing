"""POSTP1-003R3 stage 1a: the carried and re-derived children, the change manifest and the identity rules."""

from __future__ import annotations

import copy
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from btc_predictor.research import prospective_integration_corpus as V
from btc_predictor.research import prospective_integration_evidence_sufficiency_v2 as G
from btc_predictor.research import prospective_r1_acceptance as A
from btc_predictor.research import prospective_r1_reference as R

ROOT = Path(__file__).resolve().parents[2]


def _copy_v1_folder(tmp_path: Path) -> Path:
    shutil.copytree(ROOT / G.V1_GOVERNANCE_NAMESPACE, tmp_path / G.V1_GOVERNANCE_NAMESPACE)
    return tmp_path


# ---------------------------------------------------------------------------
# The carried children
# ---------------------------------------------------------------------------


def test_the_six_carried_children_are_what_the_v1_builders_build() -> None:
    # revision 2: the launched governance never runs these builders; this test does, once
    from btc_predictor.research import prospective_integration_evidence_sufficiency as S

    builders = {
        "common_rate_evidence_strength.json": S.common_rate_evidence_strength,
        "coverage_policy.json": S.coverage_policy,
        "p95_tail_repeatability.json": S.p95_tail_repeatability,
        "statistical_derivations.json": S.statistical_derivations,
        "stopping_rule.json": S.stopping_rule,
        "temporal_policy.json": S.temporal_policy,
    }
    assert set(builders) == set(G.CARRIED_CHILDREN)
    carried = G.carried_children()
    for name, build in builders.items():
        assert carried[name] == build(), name


def test_the_governance_module_loads_no_v1_governance_statistical_or_btc019_module() -> None:
    # run as the launch runs (-I -S -B), the venv's site-packages added as the launcher adds it
    probe = (
        "import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]);"
        "v = sys.implementation.cache_tag.removeprefix('cpython-');"
        "sys.path.append(str(Path(sys.executable).parent.parent / 'lib' / f'python{v[0]}.{v[1:]}' / 'site-packages'));"
        "from btc_predictor.research import prospective_integration_evidence_sufficiency_v2 as G;"
        "assert G.__file__.startswith(sys.argv[1]), G.__file__;"
        "G.stage1_definition();"
        "bad = sorted(m for m in sys.modules if m.endswith('prospective_integration_evidence_sufficiency')"
        " or 'structural_threshold_calibration' in m or 'btc019' in m or 'cross_provider_structure' in m"
        " or 'structural_gate_denominator' in m);"
        "print(bad)"
    )
    result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", probe, str(ROOT)], capture_output=True, text=True, timeout=600)
    assert result.returncode == 0, result.stderr[-2000:]
    assert result.stdout.strip() == "[]"


def test_a_v1_child_is_read_only_as_the_frozen_file(tmp_path: Path) -> None:
    root = _copy_v1_folder(tmp_path)
    path = root / G.V1_GOVERNANCE_NAMESPACE / "coverage_policy.json"
    payload = json.loads(path.read_text())
    # a change with its definition digest recomputed is still not the frozen file
    payload["accounting_requirement"] = {"changed": True}
    body = {k: v for k, v in payload.items() if k != "definition_sha256"}
    payload["definition_sha256"] = G._digest(body)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True))
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="is not the frozen file"):
        G.v1_child("coverage_policy.json", root=root)
    path.unlink()
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="cannot be read"):
        G.v1_child("coverage_policy.json", root=root)
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="not one of the V1 governance's 18 children"):
        G.v1_child("sufficiency_governance_definition.json")


def test_a_v1_child_must_carry_its_own_definition_digest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = _copy_v1_folder(tmp_path)
    path = root / G.V1_GOVERNANCE_NAMESPACE / "stopping_rule.json"
    payload = json.loads(path.read_text())
    payload["outcome_blind"] = not payload["outcome_blind"]
    raw = json.dumps(payload, indent=2, sort_keys=True).encode()
    path.write_bytes(raw)
    monkeypatch.setitem(G.V1_CHILD_FILE_SHA256, "stopping_rule.json", hashlib.sha256(raw).hexdigest())
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="does not carry its own definition digest"):
        G.v1_child("stopping_rule.json", root=root)


# ---------------------------------------------------------------------------
# The re-derived children
# ---------------------------------------------------------------------------


def test_the_rederived_children_keep_every_accepted_rule() -> None:
    units = G.evidence_unit_policy()
    minima = G.metric_sufficiency_minima()
    v1_units = G.v1_child("evidence_unit_policy.json")
    v1_minima = G.v1_child("metric_sufficiency_minima.json")
    assert units["certified_corpus_sha256"] == minima["certified_corpus_sha256"] == G.CERTIFIED_R1_CORPUS_SHA256
    assert units["schema_version"] == G.EVIDENCE_UNIT_POLICY_VERSION
    assert minima["evidence_unit_policy_sha256"] == units["definition_sha256"]
    assert minima["statistical_derivations_sha256"] == G.v1_child("statistical_derivations.json")["definition_sha256"]
    for key in ("decision_universe_sha256", "metric_evidence_contract_sha256"):
        assert units[key] == v1_units[key]
    for metric in V.TARGET_METRICS:
        row, old = minima["metrics"][metric], v1_minima["metrics"][metric]
        assert row["minimum_raw_sufficiency_denominator"] == row["minimum_distinct_dependence_units"] == G.ACCEPTED_MINIMA[metric]
        assert row["authoritative_coverage_floor"] == "0.99"
        assert row["unit_policy"] == units["metrics"][metric]
        # everything but the embedded unit policy is V1's row, unchanged
        assert {k: v for k, v in row.items() if k != "unit_policy"} == {k: v for k, v in old.items() if k != "unit_policy"}
        unit = units["metrics"][metric]
        assert unit["maximum_sufficiency_credit_per_unit"] == 1 and unit["revisions_or_replays_create_new_unit"] is False
        if metric in V.STOP_EVENT_METRICS:
            assert unit["dependence_unit_kind"] == "CONTROL_POSITION_ROOT_LIFECYCLE_EPISODE"
            assert set(unit["identity_fields"]) == {"control_position_opening_enter", "evaluation_epoch_id"}
        elif metric == V.RISK_SIZE_METRIC:
            # S1-5: the design's risk unit, the epoch and the daily slot
            assert unit["dependence_unit_kind"] == v1_units["metrics"][metric]["dependence_unit_kind"]
            assert set(unit["identity_fields"]) == {"evaluation_epoch_id", "slot_id"}
            assert "evaluation epoch id" in unit["dependence_unit_derivation"]
        else:
            assert unit["dependence_unit_kind"] == v1_units["metrics"][metric]["dependence_unit_kind"]
            assert unit["identity_fields"] == v1_units["metrics"][metric]["identity_fields"]
    assert units["stop_move_creates_new_dependence_unit"] is False
    # S1-5: the carried temporal policy's V1 name resolves, explicitly, to the re-derived policy
    temporal = G.v1_child("temporal_policy.json")
    assert G.carried_children()["temporal_policy.json"] == temporal  # still byte-identical
    assert units["carried_temporal_policy"] == {
        "definition_sha256": temporal["definition_sha256"],
        "names_evidence_unit_policy": temporal["evidence_unit_policy"],
        "resolves_to": units["schema_version"],
        "rule": G._TEMPORAL_LINK_RULE,
    }
    assert units["supersedes_policy_version"] == temporal["evidence_unit_policy"] == v1_units["schema_version"]
    assert units["stop_active_identity_part_of_dependence_unit"] is False


def test_a_minimum_other_than_the_accepted_one_refuses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(G.ACCEPTED_MINIMA, V.REGIME_METRIC, 190)
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="is not the accepted 190"):
        G.metric_sufficiency_minima()


def test_the_semantic_diff_is_recomputed_and_shows_no_change() -> None:
    diff = G.semantic_diff_from_stage_b_gates()
    counts = {key: value for key, value in diff.items() if key.endswith("_change_count")}
    assert set(counts) == {
        "cadence_change_count", "decision_universe_change_count", "direction_change_count", "exclusion_change_count",
        "hard_role_change_count", "metric_evidence_contracts_change_count", "metric_intent_change_count",
        "metric_layer_contract_change_count", "numerator_change_count", "other_contract_field_change_count",
        "performance_denominator_change_count", "stage_b_evaluation_contract_change_count", "threshold_change_count",
        "universe_change_count",
    }
    assert all(value == 0 for value in counts.values())
    assert diff["certified_corpus_sha256"] == G.CERTIFIED_R1_CORPUS_SHA256 and diff["metric_count"] == 8
    assert all(diff["whole_contracts_match"].values())
    frozen = G.certified_v1_child("metric_evidence_contracts")
    for metric, row in diff["rows"].items():
        assert all(row["against_gate_authority"].values()) and all(row["against_v1_governance_rows"].values())
        # every field of the certified contract is compared, not the universe's last element only
        assert set(row["against_certified_v1_contract"]) == set(frozen["contracts"][metric])
        assert all(row["against_certified_v1_contract"].values()) and all(row["universe_chain_matches"].values())
        assert row["universe_chain"][-1] == row["universe"] and len(row["universe_chain"]) >= 2


def _v1_resealed(contract: dict) -> dict:
    """A live V1 contract resealed by V1's own canonical digest, so the live digest check passes and the
    comparison itself must find the change (a stale digest refuses earlier: S1-R2-1's tests)."""

    contract = copy.deepcopy(contract)
    contract["definition_sha256"] = G._digest({k: v for k, v in contract.items() if k != "definition_sha256"})
    return contract


def _moved_contracts(monkeypatch: pytest.MonkeyPatch, metric: str, field: str, value) -> None:
    contracts = copy.deepcopy(V.metric_evidence_contracts())
    contracts["contracts"][metric][field] = value
    contracts = _v1_resealed(contracts)
    monkeypatch.setattr(G._v1, "metric_evidence_contracts", lambda: contracts)


def _moved(caught: pytest.ExceptionInfo) -> set[str]:
    text = str(caught.value)
    return {name for name in ("numerator_change_count", "exclusion_change_count", "universe_change_count",
                              "threshold_change_count", "metric_evidence_contracts_change_count",
                              "metric_layer_contract_change_count", "stage_b_evaluation_contract_change_count")
            if name in text}


def test_an_intermediate_universe_change_refuses(monkeypatch: pytest.MonkeyPatch) -> None:
    # S1-3: the chain's last element unchanged, a middle one moved
    layer = copy.deepcopy(G.T.metric_layer_contract())
    chain = layer["universe_chains"][V.SETUP_METRIC]
    assert len(chain) >= 3
    layer["universe_chains"][V.SETUP_METRIC] = [chain[0], "SOME_OTHER_UNIVERSE", *chain[2:]]
    layer = G.M.sealed({k: v for k, v in layer.items() if k != "record_sha256"})  # resealed, as R1 seals
    monkeypatch.setattr(G.T, "metric_layer_contract", lambda: layer)
    with pytest.raises(G.SufficiencyGovernanceV2Refused) as caught:
        G.semantic_diff_from_stage_b_gates()
    assert {"universe_change_count", "metric_layer_contract_change_count"} <= _moved(caught)


def test_a_numerator_change_alone_is_counted_as_one(monkeypatch: pytest.MonkeyPatch) -> None:
    _moved_contracts(monkeypatch, V.REGIME_METRIC, "numerator", "something else")
    with pytest.raises(G.SufficiencyGovernanceV2Refused) as caught:
        G.semantic_diff_from_stage_b_gates()
    moved = _moved(caught)
    # the per-metric categories separate the two fields; the whole contracts (and the Stage-B contract,
    # which embeds them) move with either
    assert "numerator_change_count" in moved and "exclusion_change_count" not in moved
    assert "universe_change_count" not in moved and "threshold_change_count" not in moved
    assert "metric_evidence_contracts_change_count" in moved


def test_an_exclusion_change_alone_is_counted_as_one(monkeypatch: pytest.MonkeyPatch) -> None:
    reasons = list(V.metric_evidence_contracts()["contracts"][V.GAP_THROUGH_METRIC]["not_comparable_reasons"])
    _moved_contracts(monkeypatch, V.GAP_THROUGH_METRIC, "not_comparable_reasons", reasons[:-1])
    with pytest.raises(G.SufficiencyGovernanceV2Refused) as caught:
        G.semantic_diff_from_stage_b_gates()
    moved = _moved(caught)
    assert "exclusion_change_count" in moved and "numerator_change_count" not in moved
    assert "universe_change_count" not in moved and "threshold_change_count" not in moved
    assert "metric_evidence_contracts_change_count" in moved


def test_a_stage_b_contract_change_refuses(monkeypatch: pytest.MonkeyPatch) -> None:
    contract = copy.deepcopy(V.stage_b_evaluation_contract())
    contract["warmup_entry_requirement"] = "elapsed time suffices"
    contract = _v1_resealed(contract)
    monkeypatch.setattr(G._v1, "stage_b_evaluation_contract", lambda: contract)
    with pytest.raises(G.SufficiencyGovernanceV2Refused) as caught:
        G.semantic_diff_from_stage_b_gates()
    assert _moved(caught) == {"stage_b_evaluation_contract_change_count"}


def test_a_certified_child_other_than_the_bound_one_refuses(tmp_path: Path) -> None:
    for namespace in (G.V1_CORPUS_NAMESPACE, G.CERTIFIED_R1_NAMESPACE):
        target = tmp_path / namespace
        target.mkdir(parents=True)
        for name in ("protocol_definition.json", "metric_evidence_contracts.json", "metric_layer_contract.json"):
            if (ROOT / namespace / name).exists():
                shutil.copy(ROOT / namespace / name, target / name)
    assert G.certified_v1_child("metric_evidence_contracts", root=tmp_path)
    assert G.certified_r1_child("metric_layer_contract", root=tmp_path)
    layer = json.loads((tmp_path / G.CERTIFIED_R1_NAMESPACE / "metric_layer_contract.json").read_text())
    layer["census"] = "changed"
    body = {k: v for k, v in layer.items() if k != "record_sha256"}
    layer["record_sha256"] = G.M.digest(body)  # resealed: its own digest reproduces, the protocol's binding does not
    (tmp_path / G.CERTIFIED_R1_NAMESPACE / "metric_layer_contract.json").write_text(json.dumps(layer))
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="not the one the certified protocol binds"):
        G.certified_r1_child("metric_layer_contract", root=tmp_path)
    contracts = json.loads((tmp_path / G.V1_CORPUS_NAMESPACE / "metric_evidence_contracts.json").read_text())
    contracts["schema_version"] = "changed"
    body = {k: v for k, v in contracts.items() if k != "definition_sha256"}
    contracts["definition_sha256"] = G._digest(body)
    (tmp_path / G.V1_CORPUS_NAMESPACE / "metric_evidence_contracts.json").write_text(json.dumps(contracts))
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="not the one the certified protocol binds"):
        G.certified_v1_child("metric_evidence_contracts", root=tmp_path)


def test_a_moved_gate_refuses_the_semantic_diff(monkeypatch: pytest.MonkeyPatch) -> None:
    gates = copy.deepcopy(V.historical_gate_authority())
    gates[V.SETUP_METRIC]["direction"] = "higher_is_better"
    monkeypatch.setattr(G._v1, "historical_gate_authority", lambda: gates)
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="direction_change_count"):
        G.semantic_diff_from_stage_b_gates()


def test_a_moved_v1_row_refuses_the_semantic_diff(monkeypatch: pytest.MonkeyPatch) -> None:
    real = G.v1_child

    def moved(name: str, *, root: Path | None = None) -> dict:
        child = real(name, root=root)
        if name == "semantic_diff_from_stage_b_gates.json":
            child = copy.deepcopy(child)
            child["rows"][V.GAP_THROUGH_METRIC]["universe"] = "SOMEWHERE_ELSE"
        return child

    monkeypatch.setattr(G, "v1_child", moved)
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="universe_change_count"):
        G.semantic_diff_from_stage_b_gates()


# ---------------------------------------------------------------------------
# The change manifest
# ---------------------------------------------------------------------------


def test_the_change_manifest_classifies_all_18_and_is_checked() -> None:
    manifest = G.change_manifest()
    assert manifest["counts"] == {G.CLASS_CARRIED: 6, G.CLASS_REDERIVED: 3, G.CLASS_REPLACED: 9}
    assert set(manifest["children"]) == set(G.V1_CHILD_FILE_SHA256)
    for name, entry in manifest["children"].items():
        if entry["class"] == G.CLASS_REDERIVED:
            assert entry["changes"] and set(entry["changes"].values()) <= set(G.CHANGE_KINDS)
            assert entry["changes"]["/certified_corpus_sha256"] == G.CHANGE_PARENT_BINDING
        elif entry["class"] == G.CLASS_CARRIED:
            assert entry["v2_definition_sha256"] == entry["v1_definition_sha256"]
        else:
            assert entry["replaced_in_stage"] in (2, 3)
    assert G.verify_change_manifest(manifest) == manifest
    units = manifest["children"]["evidence_unit_policy.json"]["changes"]
    assert units["/schema_version"] == G.CHANGE_SCHEMA_VERSION
    assert units[f"/metrics/{V.RISK_SIZE_METRIC}/dependence_unit_owner"] == G.CHANGE_OWNER_DESCRIPTION
    minima = manifest["children"]["metric_sufficiency_minima.json"]["changes"]
    assert minima["/evidence_unit_policy_sha256"] == G.CHANGE_CONSEQUENTIAL_DIGEST
    # the minima change nowhere but their parent, the policy digest and the embedded policy rows
    assert all(kind in (G.CHANGE_PARENT_BINDING, G.CHANGE_CONSEQUENTIAL_DIGEST, G.CHANGE_UNIT_POLICY_COPY) for kind in minima.values())


@pytest.mark.parametrize("edit", ["class", "drop_change", "kind", "resealed_class"])
def test_a_presented_manifest_other_than_its_derivation_refuses(edit: str) -> None:
    manifest = copy.deepcopy(G.change_manifest())
    entry = manifest["children"]["stopping_rule.json"]
    if edit == "class":
        entry["class"] = G.CLASS_REPLACED
    elif edit == "drop_change":
        changes = manifest["children"]["metric_sufficiency_minima.json"]["changes"]
        changes.pop(sorted(changes)[0])
    elif edit == "kind":
        manifest["children"]["evidence_unit_policy.json"]["changes"]["/schema_version"] = G.CHANGE_OWNER_DESCRIPTION
    if edit == "resealed_class":
        entry["class"] = G.CLASS_REPLACED
        body = {k: v for k, v in manifest.items() if k != "definition_sha256"}
        manifest["definition_sha256"] = G._digest(body)
        match = "differs from its derivation"
    else:
        match = "does not carry its own definition digest"
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match=match):
        G.verify_change_manifest(manifest)


def test_a_change_no_kind_covers_refuses(monkeypatch: pytest.MonkeyPatch) -> None:
    real = G.evidence_unit_policy

    def widened(*, root: Path | None = None) -> dict:
        policy = real(root=root)
        policy.pop("definition_sha256")
        policy["raw_observations_are_independent_by_default"] = True
        return G._with_definition_hash(policy)

    monkeypatch.setattr(G, "evidence_unit_policy", widened)
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="which no change kind covers"):
        G.change_manifest()


# ---------------------------------------------------------------------------
# The identity rules
# ---------------------------------------------------------------------------


def _pair(control_provider: str = A.CONTROL_PROVIDER, candidate_provider: str = A.CANDIDATE_PROVIDER) -> tuple[dict, dict]:
    control = R.synthetic_single_provider(V.CONTROL_REFERENCE_ROLE, control_provider).as_record()
    candidate = R.synthetic_single_provider(V.CANDIDATE_REFERENCE_ROLE, candidate_provider).as_record()
    return control, candidate


def test_distinct_constructions_in_their_roles_are_admitted() -> None:
    control, candidate = _pair()
    bound = G.check_candidate_control(control, candidate, plan=A._chain_plan(), registry=R.SYNTHETIC_REGISTRY)
    assert bound["control"]["identity"] == control and bound["candidate"]["identity"] == candidate
    assert bound["control"]["construction"]["record_sha256"] != bound["candidate"]["construction"]["record_sha256"]
    assert "role" not in bound["control"]["construction"]
    assert bound["builder_registry_sha256"] == R.SYNTHETIC_REGISTRY.as_record()["record_sha256"]
    # S1-4: the plan by its own R1 digest, and the identity records kept exactly
    assert bound["plan_sha256"] == A._chain_plan()["record_sha256"]
    assert G._same_json(bound["candidate"]["identity"], candidate)


def test_a_construction_keeps_each_setting_s_exact_type() -> None:
    # S1-4: a number and its text are two constructions, as they are two R1 identities
    role = V.CANDIDATE_REFERENCE_ROLE
    number = R.ReferenceIdentity(role, "B", json.dumps({"weight": 0.5}, sort_keys=True), "a" * 64)
    text = R.ReferenceIdentity(role, "B", json.dumps({"weight": "0.5"}, sort_keys=True), "a" * 64)
    flag = R.ReferenceIdentity(role, "B", json.dumps({"weight": True}, sort_keys=True), "a" * 64)
    one = R.ReferenceIdentity(role, "B", json.dumps({"weight": 1}, sort_keys=True), "a" * 64)
    digests = [G.construction_identity(item)["record_sha256"] for item in (number, text, flag, one)]
    assert len(set(digests)) == 4
    assert number.identity_sha256 != text.identity_sha256
    # each rebuilds from its own record, its float kept a float
    assert G.reconstruct_identity(number.as_record(), role=role).as_record()["settings"]["weight"] == 0.5
    assert type(G.construction_identity(number)["settings"]["weight"]) is float


@pytest.mark.parametrize(
    ("change", "match"),
    [
        (lambda r: {**r, "settings": {"providers": ("coinbase",)}}, "holds a tuple"),
        (lambda r: {**r, "settings": {"w": float("nan")}}, "non-finite"),
        (lambda r: {**r, "settings": {1: "x"}}, "key that is not text"),
    ],
)
def test_a_non_canonical_identity_value_refuses(change, match: str) -> None:
    record = R.synthetic_single_provider(V.CANDIDATE_REFERENCE_ROLE, A.CANDIDATE_PROVIDER).as_record()
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match=match):
        G.reconstruct_identity(change(record), role=V.CANDIDATE_REFERENCE_ROLE)


def test_a_tuple_standing_for_a_list_refuses_though_its_digest_reproduces() -> None:
    role = V.CANDIDATE_REFERENCE_ROLE
    identity = R.ReferenceIdentity(role, "B", json.dumps({"providers": ["coinbase"]}, sort_keys=True), "a" * 64)
    record = identity.as_record()
    swapped = {**record, "settings": {"providers": ("coinbase",)}}
    assert G.C._digest({k: v for k, v in swapped.items() if k != "record_sha256"}) == record["record_sha256"]
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="holds a tuple"):
        G.reconstruct_identity(swapped, role=role)


def test_one_construction_under_both_roles_refuses() -> None:
    # R1's identity digest includes the role, so the two identity digests differ; the constructions do not
    control, candidate = _pair(A.CONTROL_PROVIDER, A.CONTROL_PROVIDER)
    assert control["record_sha256"] != candidate["record_sha256"]
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="same construction under two roles"):
        G.check_candidate_control(control, candidate, plan=A._chain_plan(), registry=R.SYNTHETIC_REGISTRY)


def _resealed(record: dict, **changes) -> dict:
    identity = R.ReferenceIdentity(
        changes.get("role", record["role"]),
        changes.get("builder", record["builder"]),
        json.dumps(changes.get("settings", record["settings"]), sort_keys=True),
        changes.get("builder_contract_sha256", record["builder_contract_sha256"]),
    )
    return identity.as_record()


@pytest.mark.parametrize(
    ("change", "match"),
    [
        ({"builder": "UNREGISTERED_BUILDER_V1"}, "no builder UNREGISTERED_BUILDER_V1 is registered"),
        ({"builder_contract_sha256": "0" * 64}, "binds another contract"),
        ({"settings": {"provider": "kraken"}}, "do not resolve"),
        ({"settings": {"provider": A.CANDIDATE_PROVIDER, "extra": 1}}, "do not resolve"),
    ],
)
def test_an_unresolvable_candidate_refuses(change: dict, match: str) -> None:
    control, candidate = _pair()
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match=match):
        G.check_candidate_control(control, _resealed(candidate, **change), plan=A._chain_plan(), registry=R.SYNTHETIC_REGISTRY)


def test_an_identity_in_the_wrong_role_or_not_canonical_refuses() -> None:
    control, candidate = _pair()
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="holds the role"):
        G.check_candidate_control(candidate, control, plan=A._chain_plan(), registry=R.SYNTHETIC_REGISTRY)
    extra = {**candidate, "note": "x"}
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="exactly its canonical fields"):
        G.check_candidate_control(control, extra, plan=A._chain_plan(), registry=R.SYNTHETIC_REGISTRY)
    wrong = {**candidate, "record_sha256": "f" * 64}
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="not its own canonical record"):
        G.check_candidate_control(control, wrong, plan=A._chain_plan(), registry=R.SYNTHETIC_REGISTRY)


# ---------------------------------------------------------------------------
# The stage-1 definition
# ---------------------------------------------------------------------------


def test_the_stage1_definition_binds_its_children_and_authorizes_nothing() -> None:
    definition = G.stage1_definition()
    children = G.stage1_children()
    assert definition["child_definition_sha256"] == {name: child["definition_sha256"] for name, child in children.items()}
    assert set(children) == set(G.CARRIED_CHILDREN) | set(G.REDERIVED_CHILDREN) | {"change_manifest.json"}
    assert definition["certified_parent"]["corpus_sha256"] == G.CERTIFIED_R1_CORPUS_SHA256
    assert definition["collection_authorized"] is False and definition["status"] == G.GOVERNANCE_STATUS
    assert definition["failed_governance_lineage"]["hashes"] == list(G.FAILED_GOVERNANCE_HASHES)
    assert definition["failed_governance_lineage"]["authoritative"] is False
    assert G.stage1_definition() == definition  # deterministic


# ---------------------------------------------------------------------------
# Stage 1b: the governance's own verified launch
# ---------------------------------------------------------------------------

import os  # noqa: E402

from btc_predictor.research import prospective_r1_drift as D  # noqa: E402
from btc_predictor.research import prospective_sufficiency_v2_verify as VF  # noqa: E402

LAUNCHER = ROOT / "btc_predictor" / "research" / "prospective_sufficiency_v2_launch.py"


def _launch(*arguments: str, flags: tuple[str, ...] = ("-I", "-S", "-B"), cwd: Path, env: dict | None = None) -> tuple[int, dict]:
    environment = {key: value for key, value in os.environ.items() if not key.startswith(("PYTHON", "COVERAGE"))}
    if env:
        environment.update(env)
    result = subprocess.run([sys.executable, *flags, str(LAUNCHER), *arguments], cwd=cwd, env=environment,
                            capture_output=True, text=True, timeout=3000)
    lines = [line for line in result.stdout.splitlines() if line.strip()]
    assert lines, result.stderr[-2000:]
    return result.returncode, json.loads(lines[-1])


def test_the_governance_launch_verifies_its_whole_environment(tmp_path: Path) -> None:
    code, manifest = _launch("verify", cwd=tmp_path)
    assert code == 0, manifest
    assert manifest["schema_version"] == VF.MANIFEST_VERSION
    assert manifest["governance_imports"] == list(VF.GOVERNANCE_IMPORTS)
    assert manifest["governance_files"] == {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in VF.GOVERNANCE_FILES}
    assert len(manifest["drift"]["bound_files"]) == 117 and len(manifest["drift"]["r1_files"]) == 15
    assert manifest["values"] == D.VALUES_SHA256
    # S1-1, S1-2: the certified binding, the data and the governance's own values are in the manifest
    assert manifest["certified_binding_sha256"] == VF._sha256(VF.certified_binding(ROOT))
    assert manifest["data_files"] == VF.data_files(ROOT, dict(G.V1_CHILD_FILE_SHA256))
    assert set(manifest["governance_values"]) == set(VF.GOVERNANCE_MODULES)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("flags", "arguments", "reason"),
    [
        (("-I", "-B"), ("verify",), D.LAUNCH_REQUIRED),  # site would have run first
        (("-I", "-S", "-B"), ("build",), D.LAUNCH_REQUIRED),  # not a governance command
        (("-I", "-S", "-B"), ("verify", "extra"), D.LAUNCH_REQUIRED),
        (("-I", "-S", "-B"), (), D.LAUNCH_REQUIRED),
    ],
)
def test_a_launch_other_than_the_governance_launch_refuses(tmp_path: Path, flags: tuple, arguments: tuple, reason: str) -> None:
    code, out = _launch(*arguments, flags=flags, cwd=tmp_path)
    assert code == 2 and out["refused"] == reason, out


def test_a_startup_hook_variable_refuses_the_launch(tmp_path: Path) -> None:
    code, out = _launch("verify", cwd=tmp_path, env={"COVERAGE_PROCESS_START": "x"})
    assert code == 2 and out["refused"] == D.LAUNCH_REQUIRED and "COVERAGE_PROCESS_START" in out["detail"]


def test_the_parent_command_reproduces_the_anchored_r1_corpus(tmp_path: Path) -> None:
    code, out = _launch("parent", cwd=tmp_path)
    assert code == 0, out
    assert out["corpus_sha256"] == G.CERTIFIED_R1_CORPUS_SHA256
    assert list(tmp_path.iterdir()) == []


def test_an_unreproduced_parent_refuses() -> None:
    anchor = G.CERTIFIED_R1_CORPUS_SHA256
    record = {"command": "restore", "corpus_sha256": anchor, "manifest_sha256": "e" * 64}
    good = json.dumps(record)
    assert VF.parent_result(0, good + "\n", anchor) == record
    for code, stdout, match in [
        (2, good, "exited 2"),
        (0, json.dumps({"refused": "CORPUS_REFUSED", "detail": "x"}), "another record than its restore result"),
        (0, "not json", "printed no JSON record"),
        (0, "", "exactly one record"),
        (0, good + "\n" + good, "exactly one record"),
        (0, "noise\n" + good, "exactly one record"),
        (0, json.dumps({**record, "extra": 1}), "another record than its restore result"),
        (0, json.dumps({**record, "command": "build"}), "another record than its restore result"),
        (0, json.dumps({**record, "manifest_sha256": "m"}), "not a SHA-256"),
        (0, json.dumps([record]), "another record than its restore result"),
        (0, json.dumps({**record, "corpus_sha256": "0" * 64}), "not the anchored"),
    ]:
        with pytest.raises(VF.ParentRefused, match=match):
            VF.parent_result(code, stdout, anchor)


def _stub_tree(tmp_path: Path, extra_import: str | None = None, verifier_import: str | None = None) -> Path:
    """A tree holding the two governance modules (optionally widened) and empty stand-ins for what they import."""

    research = tmp_path / "btc_predictor" / "research"
    research.mkdir(parents=True)
    (tmp_path / "btc_predictor" / "__init__.py").write_text("")
    (research / "__init__.py").write_text("")
    for name in VF.GOVERNANCE_IMPORTS:
        if name.count(".") == 2:
            (research / f"{name.rsplit('.', 1)[-1]}.py").write_text("")
        elif name.count(".") == 1 and name != "btc_predictor.research":
            package = tmp_path / "btc_predictor" / name.rsplit(".", 1)[-1]
            package.mkdir(exist_ok=True)
            (package / "__init__.py").write_text("")
    (research / "structural_threshold_calibration.py").write_text("")
    source = (ROOT / "btc_predictor/research/prospective_integration_evidence_sufficiency_v2.py").read_text()
    if extra_import:
        source = source.replace("from btc_predictor.research import prospective_r1_reference as R\n",
                                f"from btc_predictor.research import prospective_r1_reference as R\n{extra_import}\n")
    (research / "prospective_integration_evidence_sufficiency_v2.py").write_text(source)
    verifier = (ROOT / "btc_predictor/research/prospective_sufficiency_v2_verify.py").read_text()
    if verifier_import:
        verifier = verifier.replace("import ast\n", f"import ast\n{verifier_import}\n", 1)
    (research / "prospective_sufficiency_v2_verify.py").write_text(verifier)
    return tmp_path


def test_the_governance_imports_are_enumerated_mechanically(tmp_path: Path) -> None:
    assert VF.check_governance_imports(ROOT) == VF.GOVERNANCE_IMPORTS
    widened = _stub_tree(tmp_path / "a", extra_import="from btc_predictor.research import structural_threshold_calibration")
    with pytest.raises(D.DriftRefused) as caught:
        VF.check_governance_imports(widened)
    assert caught.value.reason == D.CLOSURE_CHANGED and "structural_threshold_calibration" in caught.value.detail
    dynamic = _stub_tree(tmp_path / "b", extra_import="import importlib")
    with pytest.raises(D.DriftRefused) as caught:
        VF.check_governance_imports(dynamic)
    assert caught.value.reason == D.CLOSURE_CHANGED
    verifier = _stub_tree(tmp_path / "c", verifier_import="import btc_predictor")
    with pytest.raises(D.DriftRefused) as caught:
        VF.check_governance_imports(verifier)
    assert caught.value.reason == D.UNBOUND_MODULE and "verifier imports a first-party module" in caught.value.detail


def test_the_guard_admits_only_the_governance_bound_first_party_set() -> None:
    allowed = VF.first_party_modules()
    assert G.__name__ in allowed and VF.VERIFIER_MODULE in allowed
    assert D.LAUNCHER_MODULE not in allowed and VF.LAUNCHER_MODULE not in allowed
    assert "btc_predictor.research.structural_threshold_calibration" not in allowed
    assert "btc_predictor.research.prospective_integration_evidence_sufficiency" not in allowed
    assert allowed == (set(D.CLOSURE_MODULES) | set(D.R1_MODULES) | set(VF.GOVERNANCE_MODULES)) - {D.LAUNCHER_MODULE}

    class Spec:
        has_location = True

        def __init__(self, origin: str) -> None:
            self.origin = origin

    unbound = "btc_predictor.research.structural_threshold_calibration"
    with pytest.raises(D.DriftRefused) as caught:
        VF._admit(unbound, Spec(str(ROOT / "btc_predictor/research/structural_threshold_calibration.py")), root=ROOT, verified=frozenset())
    assert caught.value.reason == D.UNBOUND_MODULE
    # a bound name from another file refuses too
    with pytest.raises(D.DriftRefused):
        VF._admit(G.__name__, Spec(str(ROOT / "btc_predictor/research/prospective_r1_metrics.py")), root=ROOT, verified=frozenset())
    VF._admit(G.__name__, Spec(str(ROOT / "btc_predictor/research/prospective_integration_evidence_sufficiency_v2.py")), root=ROOT, verified=frozenset())


# ---------------------------------------------------------------------------
# S1-6: the closed classification
# ---------------------------------------------------------------------------


def _resealed_child(payload: dict) -> dict:
    body = {k: v for k, v in payload.items() if k != "definition_sha256"}
    return G._with_definition_hash(body)


@pytest.mark.parametrize("path", ["maximum_sufficiency_credit_per_unit", "dependence_unit_owner"])
def test_an_embedded_unit_policy_other_than_its_row_refuses(monkeypatch: pytest.MonkeyPatch, path: str) -> None:
    real = G.metric_sufficiency_minima

    def inconsistent(*, root: Path | None = None) -> dict:
        minima = copy.deepcopy(real(root=root))
        row = minima["metrics"][V.GAP_THROUGH_METRIC]["unit_policy"]
        row[path] = 2 if path == "maximum_sufficiency_credit_per_unit" else "another owner"
        return _resealed_child(minima)

    monkeypatch.setattr(G, "metric_sufficiency_minima", inconsistent)
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="embedded unit policy for gap_through"):
        G.change_manifest()


@pytest.mark.parametrize(
    ("edit", "where"),
    [
        (lambda d: d["rows"][V.SETUP_METRIC].__setitem__("threshold", "0.5"), f"/rows/{V.SETUP_METRIC}/threshold"),
        (lambda d: d.__setitem__("note", "unexpected"), "/note"),
        (lambda d: d["rows"][V.SETUP_METRIC].__setitem__("extra_comparison", True), f"/rows/{V.SETUP_METRIC}/extra_comparison"),
    ],
)
def test_an_unexpected_semantic_diff_field_refuses(monkeypatch: pytest.MonkeyPatch, edit, where: str) -> None:
    real = G.semantic_diff_from_stage_b_gates

    def widened(*, root: Path | None = None) -> dict:
        diff = copy.deepcopy(real(root=root))
        edit(diff)
        return _resealed_child(diff)

    monkeypatch.setattr(G, "semantic_diff_from_stage_b_gates", widened)
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match=f"changed at {where}, which no change kind covers"):
        G.change_manifest()


def test_a_daily_metric_unit_change_refuses(monkeypatch: pytest.MonkeyPatch) -> None:
    real = G.evidence_unit_policy

    def moved(*, root: Path | None = None) -> dict:
        policy = copy.deepcopy(real(root=root))
        policy["metrics"][V.SETUP_METRIC]["dependence_unit_owner"] = "another owner"
        return _resealed_child(policy)

    monkeypatch.setattr(G, "evidence_unit_policy", moved)
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match=f"/metrics/{V.SETUP_METRIC}/dependence_unit_owner, which no change kind covers"):
        G.change_manifest()


def test_every_changed_path_is_in_its_child_s_closed_table() -> None:
    manifest = G.change_manifest()
    for name in G.REDERIVED_CHILDREN:
        allowed = G._closed_paths(name)
        for path, kind in manifest["children"][name]["changes"].items():
            assert allowed[path] == kind
    # the minima's embedded copies change exactly where the policy changes
    units = manifest["children"]["evidence_unit_policy.json"]["changes"]
    minima = manifest["children"]["metric_sufficiency_minima.json"]["changes"]
    copies = {path.replace("/unit_policy/", "/", 1) for path, kind in minima.items() if kind == G.CHANGE_UNIT_POLICY_COPY}
    assert copies == {path for path in units if path.startswith("/metrics/")}


# ---------------------------------------------------------------------------
# S1-1 and S1-2: the certified binding, the data, the values, pins and the launch snapshot
# ---------------------------------------------------------------------------


def _r1_namespace_copy(tmp_path: Path) -> Path:
    target = tmp_path / G.CERTIFIED_R1_NAMESPACE
    target.mkdir(parents=True)
    for name in ("protocol_definition.json", "scientific_closure_binding.json"):
        shutil.copy(ROOT / G.CERTIFIED_R1_NAMESPACE / name, target / name)
    return tmp_path


def test_r1_s_files_are_checked_against_its_certified_binding(tmp_path: Path) -> None:
    binding = VF.certified_binding(ROOT)
    drift = D.drift_manifest(ROOT)
    VF.check_r1_binding(drift, binding)
    assert len(binding["r1_files"]) == 15 and len(binding["bound_files"]) == 117
    # one R1 file's digest moved: refused, though R1's own drift check computes it without comparing
    moved = copy.deepcopy(drift)
    path = sorted(moved["r1_files"])[0]
    moved["r1_files"][path] = "0" * 64
    with pytest.raises(VF.MaterialRefused, match="r1_files differs from its certified binding"):
        VF.check_r1_binding(moved, binding)
    # a binding the certified protocol does not bind refuses, resealed or not
    root = _r1_namespace_copy(tmp_path)
    path = root / G.CERTIFIED_R1_NAMESPACE / "scientific_closure_binding.json"
    changed = json.loads(path.read_text())
    changed["r1_files"][sorted(changed["r1_files"])[0]] = "0" * 64
    body = {k: v for k, v in changed.items() if k != "record_sha256"}
    changed["record_sha256"] = VF._sha256(body)
    path.write_text(json.dumps(changed))
    with pytest.raises(VF.MaterialRefused, match="not the child the certified protocol binds"):
        VF.certified_binding(root)
    protocol = root / G.CERTIFIED_R1_NAMESPACE / "protocol_definition.json"
    record = json.loads(protocol.read_text())
    record["status"] = "changed"
    record["record_sha256"] = VF._sha256({k: v for k, v in record.items() if k != "record_sha256"})
    protocol.write_text(json.dumps(record))
    with pytest.raises(VF.MaterialRefused, match="not the anchored corpus"):
        VF.certified_binding(root)


def test_the_runtime_is_held_to_r1_s_certified_runtime() -> None:
    binding = VF.certified_binding(ROOT)
    runtime = {**binding["runtime"], "interpreter_path": "/any/where"}
    VF.check_runtime_binding(runtime, binding)  # the location alone may differ
    with pytest.raises(VF.MaterialRefused, match="python_version"):
        VF.check_runtime_binding({**runtime, "python_version": "3.12.0"}, binding)


def test_the_governance_data_are_held_to_their_frozen_digests(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    files = VF.data_files(ROOT, dict(G.V1_CHILD_FILE_SHA256))
    assert len(files) == 18 + len(VF.V1_CORPUS_FILES) + len(VF.R1_NAMESPACE_FILES)
    moved = dict(G.V1_CHILD_FILE_SHA256)
    moved["stopping_rule.json"] = "0" * 64
    with pytest.raises(VF.MaterialRefused, match="stopping_rule.json is not the frozen file"):
        VF.data_files(ROOT, moved)


@pytest.mark.parametrize(
    ("attribute", "moved"),
    [
        ("ACCEPTED_MINIMA", lambda value: {**value, V.REGIME_METRIC: 190}),  # a value
        ("CARRIED_CHILDREN", list),  # S1-R1-2: the same items, another container type
        ("_IDENTITY_FIELDS", set),  # a frozenset become a set
        ("M", lambda value: G.T),  # an imported owner rebound
        ("v1_child", lambda value: value.__wrapped__),  # a pin removed
    ],
)
def test_the_governance_values_are_typed_and_bind_owners(monkeypatch: pytest.MonkeyPatch, attribute: str, moved) -> None:
    before = VF.governance_values()
    assert set(before) == set(VF.GOVERNANCE_MODULES)
    monkeypatch.setattr(G, attribute, moved(getattr(G, attribute)))
    assert VF.governance_values()[G.__name__] != before[G.__name__]
    monkeypatch.undo()
    assert VF.governance_values() == before


def test_a_changed_default_moves_the_governance_values(monkeypatch: pytest.MonkeyPatch) -> None:
    before = VF.governance_values()[G.__name__]
    original = G.v1_child.__wrapped__
    monkeypatch.setattr(original, "__kwdefaults__", {"root": ROOT})
    assert VF.governance_values()[G.__name__] != before


def test_a_wrapper_that_is_not_r1_s_pin_of_its_own_function_refuses(monkeypatch: pytest.MonkeyPatch) -> None:
    import types

    # a function running the pin's code, closed over another module's function
    pin = G.v1_child
    forged = types.FunctionType(pin.__code__, pin.__globals__, pin.__name__, pin.__defaults__,
                                (types.CellType(D.drift_manifest),))
    forged.__wrapped__ = D.drift_manifest
    forged.__r1_decimal_pinned__ = True
    monkeypatch.setattr(G, "v1_child", forged)
    with pytest.raises(VF.MaterialRefused, match="is not R1's pin of its own function"):
        VF.governance_values()


def test_the_governance_s_callables_are_pinned_and_hold_no_context(monkeypatch: pytest.MonkeyPatch) -> None:
    import decimal

    VF.check_governance_pins_and_contexts(ROOT)
    monkeypatch.setattr(G, "change_manifest", G.change_manifest.__wrapped__)
    with pytest.raises(D.DriftRefused) as caught:
        VF.check_governance_pins_and_contexts(ROOT)
    assert caught.value.reason == D.DECIMAL_UNPINNED and "change_manifest" in caught.value.detail
    monkeypatch.undo()
    monkeypatch.setattr(G, "LOCAL_CONTEXT", decimal.Context(prec=5), raising=False)
    with pytest.raises(D.DriftRefused, match="holds a Decimal context of its own"):
        VF.check_governance_pins_and_contexts(ROOT)


def test_a_recheck_compares_with_the_launch_snapshot(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(VF, "_VERIFIED", {"governance_files": VF.governance_files(ROOT)})
    VF._same_as_launch("governance_files", VF.governance_files(ROOT))
    moved = {**VF.governance_files(ROOT), VF.GOVERNANCE_FILES[0]: "0" * 64}
    with pytest.raises(VF.MaterialRefused, match="governance_files differ from what the launch verified"):
        VF._same_as_launch("governance_files", moved)
    monkeypatch.setattr(VF, "_VERIFIED", None)
    with pytest.raises(D.DriftRefused, match="not verified in this process"):
        VF._same_as_launch("governance_files", moved)


def test_the_parent_restore_runs_only_the_certified_launcher(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(VF.ParentRefused, match="not the verifier's anchored one"):
        VF.verify_parent("0" * 64, G.CERTIFIED_R1_NAMESPACE, ROOT)
    binding = copy.deepcopy(VF.certified_binding(ROOT))
    binding["r1_files"][VF.R1_LAUNCHER] = "0" * 64
    monkeypatch.setattr(VF, "certified_binding", lambda root=None: binding)
    with pytest.raises(VF.ParentRefused, match="R1's launcher is not the file"):
        VF.verify_parent(G.CERTIFIED_R1_CORPUS_SHA256, G.CERTIFIED_R1_NAMESPACE, ROOT)


def test_the_governance_and_its_verifier_anchor_the_same_parent() -> None:
    assert (G.CERTIFIED_R1_CORPUS_SHA256, G.CERTIFIED_R1_NAMESPACE) == (VF.CERTIFIED_R1_CORPUS_SHA256, VF.CERTIFIED_R1_NAMESPACE)


# ---------------------------------------------------------------------------
# S1-R1-1 and S1-R1-3: exact types in certified records, no repeated members
# ---------------------------------------------------------------------------


def _certified_tree(tmp_path: Path) -> Path:
    for folder, names in (
        (G.V1_GOVERNANCE_NAMESPACE, tuple(G.V1_CHILD_FILE_SHA256)),
        (G.V1_CORPUS_NAMESPACE, VF.V1_CORPUS_FILES),
        (G.CERTIFIED_R1_NAMESPACE, VF.R1_NAMESPACE_FILES),
    ):
        (tmp_path / folder).mkdir(parents=True)
        for name in names:
            shutil.copy(ROOT / folder / name, tmp_path / folder / name)
    return tmp_path


def test_a_number_for_text_with_the_digest_kept_refuses(tmp_path: Path) -> None:
    root = _certified_tree(tmp_path)
    assert VF.certified_data(G, root) == VF.data_files(ROOT, dict(G.V1_CHILD_FILE_SHA256))
    path = root / G.V1_CORPUS_NAMESPACE / "metric_evidence_contracts.json"
    contracts = json.loads(path.read_text())
    threshold = contracts["contracts"][V.CROSS_MARKET_METRIC]["threshold"]
    assert type(threshold) is str  # the certified text
    contracts["contracts"][V.CROSS_MARKET_METRIC]["threshold"] = float(threshold)  # its number, the digest kept
    assert G.M.digest({k: v for k, v in contracts.items() if k != "definition_sha256"}) == contracts["definition_sha256"]
    path.write_text(json.dumps(contracts))
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="does not carry its own definition digest"):
        G.certified_v1_child("metric_evidence_contracts", root=root)
    with pytest.raises(VF.MaterialRefused, match="certified binding does not hold"):
        VF.certified_data(G, root)


def test_a_float_in_a_certified_r1_record_refuses(tmp_path: Path) -> None:
    root = _certified_tree(tmp_path)
    for name, reader in (("metric_layer_contract.json", lambda: G.certified_r1_child("metric_layer_contract", root=root)),
                         ("scientific_closure_binding.json", lambda: VF.certified_binding(root))):
        path = root / G.CERTIFIED_R1_NAMESPACE / name
        original = path.read_text()
        record = json.loads(original)
        record["float_field"] = 1.0
        path.write_text(json.dumps(record))
        with pytest.raises((G.SufficiencyGovernanceV2Refused, VF.MaterialRefused), match="float"):
            reader()
        path.write_text(original)


def test_repeated_json_members_refuse() -> None:
    anchor = G.CERTIFIED_R1_CORPUS_SHA256
    doubled = '{"command": "restore", "corpus_sha256": "%s", "corpus_sha256": "%s", "manifest_sha256": "%s"}' % (
        "0" * 64, anchor, "e" * 64)
    with pytest.raises(VF.ParentRefused, match="repeats a member name"):
        VF.parent_result(0, doubled, anchor)


# ---------------------------------------------------------------------------
# S1-R2-1..S1-R2-3: live records as they are, the pin's namespace, no repeated members
# ---------------------------------------------------------------------------


def _number_for_text(contract: dict, *path: str) -> dict:
    moved = copy.deepcopy(contract)
    target = moved
    for key in path[:-1]:
        target = target[key]
    assert type(target[path[-1]]) is str
    target[path[-1]] = float(target[path[-1]])
    return moved


@pytest.mark.parametrize("resealed", [False, True])
@pytest.mark.parametrize(
    ("attribute", "path"),
    [
        ("stage_b_evaluation_contract", ("metrics", V.CROSS_MARKET_METRIC, "threshold")),
        ("metric_evidence_contracts", ("contracts", V.CROSS_MARKET_METRIC, "threshold")),
    ],
)
def test_a_live_number_for_text_refuses_the_semantic_diff(monkeypatch: pytest.MonkeyPatch, attribute: str, path: tuple, resealed: bool) -> None:
    moved = _number_for_text(getattr(V, attribute)(), *path)
    if resealed:  # its digest recomputed by V1's own canonical rule: the type-exact comparison still finds it
        moved["definition_sha256"] = G._digest({k: v for k, v in moved.items() if k != "definition_sha256"})
    monkeypatch.setattr(G._v1, attribute, lambda: moved)
    match = "moved" if resealed else "does not carry its own definition digest"
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match=match):
        G.semantic_diff_from_stage_b_gates()


def test_a_float_in_the_live_r1_layer_refuses(monkeypatch: pytest.MonkeyPatch) -> None:
    layer = copy.deepcopy(G.T.metric_layer_contract())
    layer["census"] = 1.0
    monkeypatch.setattr(G.T, "metric_layer_contract", lambda: layer)
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="not a canonical R1 record"):
        G.semantic_diff_from_stage_b_gates()


@pytest.mark.parametrize("namespace", ["globals", "builtins"])
def test_a_pin_running_in_another_namespace_refuses(monkeypatch: pytest.MonkeyPatch, namespace: str) -> None:
    import builtins
    import types

    pin = G.v1_child
    if namespace == "globals":
        forged = types.FunctionType(pin.__code__, dict(vars(D)), pin.__name__, None, pin.__closure__)
        assert forged.__globals__ is not vars(D) and forged.__builtins__ is vars(builtins)
    else:
        # S1-R3-1: R1's very globals, only the builtins another dict. A function takes its builtins from
        # its globals' __builtins__ when it is made, so it is made under a swapped entry, then restored.
        held = vars(D)["__builtins__"]
        vars(D)["__builtins__"] = dict(vars(builtins))
        try:
            forged = types.FunctionType(pin.__code__, vars(D), pin.__name__, None, pin.__closure__)
        finally:
            vars(D)["__builtins__"] = held
        assert forged.__globals__ is vars(D) and forged.__builtins__ is not vars(builtins)
    forged.__wrapped__ = pin.__wrapped__
    forged.__r1_decimal_pinned__ = True
    assert forged.__code__ is pin.__code__ and forged.__closure__ == pin.__closure__
    monkeypatch.setattr(G, "v1_child", forged)
    with pytest.raises(VF.MaterialRefused, match="is not R1's pin of its own function"):
        VF.governance_values()
    with pytest.raises(VF.MaterialRefused, match="is not R1's pin of its own function"):
        VF.check_governance_pins_and_contexts(ROOT)


def _doubled(path: Path, member: str) -> None:
    text = path.read_text()
    record = json.loads(text)
    first = json.dumps({member: record[member]})[1:-1]
    # the same member written twice, the later one the real value, so a collapsing decoder sees no change
    path.write_text("{" + first.replace(json.dumps(record[member]), json.dumps("decoy")) + ", " + text.strip()[1:])


def test_repeated_members_refuse_the_certified_readers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = _certified_tree(tmp_path)
    contracts = root / G.V1_CORPUS_NAMESPACE / "metric_evidence_contracts.json"
    _doubled(contracts, "schema_version")
    assert json.loads(contracts.read_text())["schema_version"] != "decoy"  # a collapsing decoder keeps the real one
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="repeats a member name"):
        G.certified_v1_child("metric_evidence_contracts", root=root)
    with pytest.raises(VF.MaterialRefused, match="certified binding does not hold"):
        VF.certified_data(G, root)
    root = _certified_tree(tmp_path / "r1")
    _doubled(root / G.CERTIFIED_R1_NAMESPACE / "metric_layer_contract.json", "schema_version")
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="repeats a member name"):
        G.certified_r1_child("metric_layer_contract", root=root)
    root = _certified_tree(tmp_path / "v1gov")
    path = root / G.V1_GOVERNANCE_NAMESPACE / "stopping_rule.json"
    _doubled(path, "schema_version")
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="is not the frozen file"):
        G.v1_child("stopping_rule.json", root=root)
    # S1-R3-1: the file digest satisfied, the decoder itself refuses the repeated member
    monkeypatch.setitem(G.V1_CHILD_FILE_SHA256, "stopping_rule.json", hashlib.sha256(path.read_bytes()).hexdigest())
    with pytest.raises(G.SufficiencyGovernanceV2Refused, match="repeats a member name"):
        G.v1_child("stopping_rule.json", root=root)
