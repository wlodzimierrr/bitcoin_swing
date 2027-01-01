"""POSTP1-001V2R1 stage 5b: the parent and its children, the semantic diff, the namespace and the freeze."""

from __future__ import annotations

import ast
import copy
import dataclasses
import decimal
import json
import os
import shutil
import subprocess
import sys
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from btc_predictor.backtest.engine import APPLIED
from btc_predictor.portfolio.state_machine import STOP_MOVE, apply_position_event, restore_position_lifecycle
from btc_predictor.research import prospective_integration_corpus as v1
from btc_predictor.research import prospective_integration_corpus_v2 as v2
from btc_predictor.research import prospective_integration_corpus_v2_r1 as P
from btc_predictor.research import prospective_r1_acceptance as A
from btc_predictor.research import prospective_r1_capture as C
from btc_predictor.research import prospective_r1_chronology as X
from btc_predictor.research import prospective_r1_composition as M
from btc_predictor.research import prospective_r1_drift as D
from btc_predictor.research import prospective_r1_ledger as L
from btc_predictor.research import us_equity_market_closures_v2 as t2
from btc_predictor.risk.trailing import TRAILING_STOP_FEATURE_ID

ROOT = D.package_root()
LAUNCHER = ROOT / "btc_predictor/research/prospective_r1_launch.py"
T2_NAMESPACE = "prospective_evidence/us_equity_market_closure_table_v2"
VERIFIED_VALUES = D.verified_values  # the launch's own, before this module's stand-in


@pytest.fixture(scope="module", autouse=True)
def _values_as_a_launch_verifies_them():
    """No launch verifies this process, so in it the frozen digests stand in for the values a verified
    launch states; the launched tests run the real verification, and a test below the refusal (S5B-4)."""

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(D, "verified_values", lambda: dict(D.VALUES_SHA256))
        yield


@pytest.fixture(scope="module")
def built():
    """The graph built and replayed once, and the corpus built from that replay, as ``build_corpus`` does."""

    build = A.build_acceptance()
    replayed = A.replay_acceptance_graph(build.graph, build.histories)
    corpus = P._corpus(replayed)
    children = {name: json.loads(dict(corpus.files)[f"{name}.json"]) for name in P.CHILD_NAMES}
    return replayed, corpus, children


@pytest.fixture(scope="module")
def frozen(built, tmp_path_factory):
    """The corpus written once, through the launched corpus process, and restored by a second one."""

    _, corpus, _ = built
    target = tmp_path_factory.mktemp("freeze") / "namespace"
    code, out = _launch("freeze", str(target), cwd=ROOT)
    assert code == 0, out
    return corpus, target, out


# an ambient context unlike the frozen one in every parameter that could matter (DR8, S5B-8)
AMBIENT = decimal.Context(prec=5, rounding=decimal.ROUND_DOWN, Emin=-99, Emax=99, traps=[])
CONTROL, CANDIDATE = A.CONTROL, A.CANDIDATE


def _tier(tier: str):
    """One tier recomputed under the ambient context, with its source, its record and its witnesses."""

    with decimal.localcontext(AMBIENT):
        source = A._tier_source(tier)
        chronologies, evidence, chain = A._run_tier(tier, source)
        record = A._tier_record(tier, chronologies, evidence, chain)
        witnesses = D.pinned(A._witnesses)(tier, source, chronologies, record)
    entries = {role: chronologies[role].entries for role in (CONTROL, CANDIDATE)}
    return source, chronologies, entries, record, witnesses


@pytest.fixture(scope="module")
def chain_tier():
    return _tier(A.TIER_CHAIN)


@pytest.fixture(scope="module")
def evaluable_tier():
    return _tier(A.TIER_EVALUABLE)


def _launch(*command: str, cwd: Path, launcher: Path = LAUNCHER) -> tuple[int, dict]:
    env = {key: value for key, value in os.environ.items() if not key.startswith(("PYTHON", "COVERAGE"))}
    result = subprocess.run([sys.executable, "-I", "-S", "-B", str(launcher), *command], cwd=cwd, env=env,
                            capture_output=True, text=True, timeout=1500)
    lines = result.stdout.strip().splitlines()
    return result.returncode, json.loads(lines[-1]) if lines else {"stderr": result.stderr[-2000:]}


def _write(corpus: P.Corpus, target: Path) -> Path:
    P.write_corpus(corpus, target)
    return target


def _reseal(payload: dict) -> dict:
    return M.sealed({key: value for key, value in payload.items() if key != P.DIGEST_FIELD})


# --------------------------------------------------------------------------- #
# A. The parent and its children
# --------------------------------------------------------------------------- #


def test_the_parent_binds_every_child_from_one_registry(built) -> None:
    _, corpus, children = built
    protocol = corpus.protocol
    assert sorted(protocol["child_sha256"]) == list(P.CHILD_NAMES) and protocol["material_child_count"] == 23
    for name, payload in children.items():
        assert protocol["child_sha256"][name] == M.digest(payload)
    assert sorted(dict(corpus.files)) == list(P.EXPECTED_FILES)
    assert corpus.corpus_sha256 == protocol[P.DIGEST_FIELD] == M.digest({k: v for k, v in protocol.items() if k != P.DIGEST_FIELD})
    # every public *_contract of every R1 module is a registered child, and nothing else is
    declared = set()
    for module in D.R1_MODULES:
        for node in D._parse(ROOT, module)[1].body:
            if isinstance(node, ast.FunctionDef) and node.name.endswith("_contract") and not node.name.startswith("_"):
                declared.add(f"{module}.{node.name}")
    assert declared == {f"{builder.__module__}.{builder.__name__}" for _, builder in P.CONTRACT_CHILDREN}


def test_every_child_moves_the_parent_and_the_order_does_not(built) -> None:
    _, corpus, children = built
    original = P.protocol_definition(children)[P.DIGEST_FIELD]
    assert original == corpus.corpus_sha256
    assert P.protocol_definition(dict(reversed(list(children.items()))))[P.DIGEST_FIELD] == original
    seen = {original}
    for name in P.CHILD_NAMES:
        mutated = {**children, name: {**children[name], "mutated": True}}
        moved = P.protocol_definition(mutated)[P.DIGEST_FIELD]
        assert moved not in seen, name
        seen.add(moved)
    with pytest.raises(P.CorpusRefused, match="binds exactly the children"):
        P.protocol_definition({name: children[name] for name in P.CHILD_NAMES[1:]})


def test_the_lineage_is_v1s_live_hash_and_the_closure_tables(built, monkeypatch) -> None:
    _, corpus, children = built
    lineage = corpus.protocol["lineage"]
    assert lineage["v1"]["definition_sha256"] == v1.protocol_definition()["definition_sha256"] == P.V1_DEFINITION_SHA256
    assert lineage["v2"]["definition_sha256"] == P.V2_DEFINITION_SHA256
    tables = lineage["closure_tables"]
    assert tables["t2_definition_sha256"] == tables["ledger_genesis_definition_sha256"] == t2.DEFINITION_SHA256 == L.GENESIS_DEFINITION_SHA256
    assert tables["t1_definition_sha256"] == t2.PREDECESSOR_DEFINITION_SHA256
    protocol = corpus.protocol
    assert protocol["collection_authorized"] is False and protocol["certification"]["certified"] is False
    assert protocol["safety"]["synthetic_evidence_only"] is True and protocol["btc019"]["sealed_sample_opened"] is False
    # S5B-3: collection also needs sufficiency governance reissued against this hash, with its own review
    assert protocol["sufficiency_governance"]["issued_here"] is False
    assert "sufficiency governance (POSTP1-003) reissued against this corpus hash" in protocol["collection_entry_requirement"]
    assert "own exact-hash independent xHigh review" in protocol["collection_entry_requirement"]
    monkeypatch.setattr(P, "V1_DEFINITION_SHA256", "0" * 64)
    with pytest.raises(P.CorpusRefused, match="V1's certified parent no longer reproduces its hash"):
        P.protocol_definition(children)
    monkeypatch.undo()
    monkeypatch.setattr(P, "T1_DEFINITION_SHA256", "0" * 64)
    with pytest.raises(P.CorpusRefused, match="T1 -> T2"):
        P.protocol_definition(children)


def test_the_closure_binding_is_the_verified_tree_and_no_machine_path(built) -> None:
    _, corpus, children = built
    binding = children["scientific_closure_binding"]
    manifest = D.drift_manifest()
    assert binding["bound_files"] == manifest["bound_files"] and binding["r1_files"] == manifest["r1_files"]
    assert "btc_predictor/research/prospective_integration_corpus_v2_r1.py" in binding["r1_files"]  # the parent binds its own code
    assert binding["runtime"] == {field: D.FROZEN_RUNTIME[field] for field in sorted(D.FROZEN_RUNTIME)}
    assert binding["values_sha256_verified_at_launch"] == dict(sorted(D.VALUES_SHA256.items()))
    for filename, text in corpus.files:
        assert str(Path.home()) not in text and "/home/" not in text and text.isascii(), filename


def test_the_values_are_stated_only_as_a_verified_launch_verified_them(monkeypatch) -> None:
    """S5B-4: outside the launched corpus process, or before its verification passed, the binding refuses."""

    monkeypatch.setattr(D, "verified_values", VERIFIED_VALUES)
    with pytest.raises(D.DriftRefused) as info:
        P._closure_binding()
    assert info.value.reason == D.LAUNCH_REQUIRED
    # past the launch checks, only a passed verify_environment's own values are stated
    monkeypatch.setattr(D, "check_launch", lambda root=None: None)
    monkeypatch.setattr(D, "check_guard", lambda verified=None: None)
    monkeypatch.setattr(D, "_VERIFIED_VALUES", None)
    with pytest.raises(D.DriftRefused, match="not verified in this process") as info:
        D.verified_values()
    assert info.value.reason == D.LAUNCH_REQUIRED
    changed = dict(D.VALUES_SHA256)
    changed[sorted(changed)[0]] = "0" * 64
    monkeypatch.setattr(D, "_VERIFIED_VALUES", tuple(sorted(changed.items())))
    with pytest.raises(D.DriftRefused) as info:
        D.verified_values()
    assert info.value.reason == D.VALUES_CHANGED
    monkeypatch.setattr(D, "_VERIFIED_VALUES", tuple(sorted(D.VALUES_SHA256.items())))
    assert P._closure_binding()["values_sha256_verified_at_launch"] == dict(sorted(D.VALUES_SHA256.items()))


def test_the_graph_and_the_persisted_records_are_whole_in_their_canonical_compact_form(built) -> None:
    replayed, corpus, children = built
    files = dict(corpus.files)
    canonical = {"acceptance_graph": replayed.graph_json, **dict(replayed.histories_json)}
    assert P.CANONICAL_CHILDREN == ("acceptance_graph", *A.HISTORY_CHILDREN)
    for name in P.CANONICAL_CHILDREN:  # Q60, Q65
        text = files[f"{name}.json"]
        assert text == canonical[name] == M.canonical_json(children[name]), name
        assert "\n" not in text and corpus.protocol["child_sha256"][name] == M.digest(json.loads(text)), name
    for filename, other in corpus.files:
        if filename.endswith(".json") and filename[: -len(".json")] not in P.CANONICAL_CHILDREN:
            assert other.endswith("\n") and other == json.dumps(json.loads(other), indent=2, sort_keys=True) + "\n"


def test_the_build_is_invariant_to_the_ambient_decimal_context(built, chain_tier, evaluable_tier) -> None:
    """DR8 (S5B-8): each tier constructed and its witnesses checked under another ambient context give
    the graph's own tier and the replay's own witnesses; the parent and children likewise."""

    replayed, corpus, children = built
    record = children["acceptance_replay_record"]
    for tier, (_, _, _, tier_record, witnesses) in ((A.TIER_CHAIN, chain_tier), (A.TIER_EVALUABLE, evaluable_tier)):
        assert X.first_difference(json.loads(M.canonical_json(tier_record)), children["acceptance_graph"]["tiers"][tier]) is None, tier
        assert json.loads(M.canonical_json(witnesses)) == record["tiers"][tier]["obligation_witnesses"], tier
    with decimal.localcontext(AMBIENT):
        again = P._corpus(replayed)
    assert again == corpus


def test_the_build_is_invariant_to_the_order_of_the_chain_inputs(chain_tier, monkeypatch) -> None:
    """S5B-8: the chain path's captured records and attempt groups captured in reverse order persist as
    the same canonical history (Q65); and a source holding them in reverse order constructs the same
    tier and the same witnesses."""

    _, _, _, tier_record, witnesses = chain_tier
    captured = A.chain_captured()
    captures = A._chain_captures

    def reversed_captures(plan):
        records, groups = captures(plan)
        return dict(reversed(list(records.items()))), dict(reversed(list(groups.items())))

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(A, "_chain_captures", reversed_captures)
        assert A.chain_captured() == captured
    plan = A._chain_plan()
    chain = A._verified_chain(plan, captured["receipts"])
    attempts = {item[P.DIGEST_FIELD]: item for item in reversed(captured["attempts"])}
    records = {record["record_sha256"]: record for record in reversed([A.native_from_persisted(f) for f in captured["native_records"]])}
    source = A._chain_source(plan, chain, attempts, records, captured["roster"])
    monkeypatch.setattr(A, "_tier_source", lambda tier: source)
    _, _, _, again, witnessed = _tier(A.TIER_CHAIN)
    assert X.first_difference(json.loads(M.canonical_json(again)), json.loads(M.canonical_json(tier_record))) is None
    assert json.loads(M.canonical_json(witnessed)) == json.loads(M.canonical_json(witnesses))


# --------------------------------------------------------------------------- #
# B. The semantic diff and the obligations
# --------------------------------------------------------------------------- #


def test_the_semantic_diff_accounts_for_every_ruling_and_moves_no_science(built) -> None:
    _, _, children = built
    diff = children["semantic_diff_v1_to_r1"]
    assert not any(diff["changes"].values()) and diff["owner_source_changes"] == 0
    assert diff["scoped_changes"] == ["Q20", "Q25", "Q39", "Q41"]  # Q61: Q39 is a scoped change
    listed = [item["ruling"] for item in diff["rulings"]] + [item["ruling"] for item in diff["process_rulings"]]
    assert sorted(listed, key=lambda name: int(name[1:])) == [f"Q{number}" for number in range(1, P.RULING_COUNT + 1)]
    for item in diff["rulings"]:
        for place in item["carried_by"]:
            assert (place[2] in children[place[1]]) if place[0] == "child" else (place[1] in D.R1_MODULES), item
        if item["kind"] == P.SCOPED_CHANGE:  # each scoped change states V1's own rule and its scope
            assert item["v1_rule"].startswith("UNIVERSE_") and item["scope"], item
    q39 = next(item for item in diff["rulings"] if item["ruling"] == "Q39")
    assert "NOT_PERMITTED" in q39["v1_rule"] and "a close or a missed fill" in q39["scope"]
    # S5B-6: every place a bound child cites a ruling in, key or value, is among that ruling's places
    named = {item["ruling"]: {tuple(place[1:]) for place in item["carried_by"] if place[0] == "child"} for item in diff["rulings"]}
    for ruling, places in P._citations({name: children[name] for name in children if name not in P._DIFF_PRODUCTS}).items():
        assert ruling in named and places <= named[ruling], (ruling, places)
    assert ("ledger_contract", "epoch_rule") in named["Q26"] and ("composition_contract", "order") in named["Q8"]
    assert ("acceptance_contract", "evidence_class") in named["Q47"]
    assert {item["path"] for item in diff["owner_drift"]} == set(D.DRIFT_TABLE)
    # the frozen commitment is V1's live authority, and the same as V2's own transcription
    authority, contracts = v1.historical_gate_authority(), v1.metric_evidence_contracts()["contracts"]
    for metric, gate in P._FROZEN_STAGE_B_GATES.items():
        assert {field: authority[metric][field] for field in ("direction", "hard", "threshold")} == {
            field: gate[field] for field in ("direction", "hard", "threshold")}
        assert {field: contracts[metric][field] for field in ("cadence", "evidence_owner", "statistic", "universe")} == {
            field: gate[field] for field in ("cadence", "evidence_owner", "statistic", "universe")}
        assert {field: v2._FROZEN_STAGE_B_GATES[metric][field] for field in gate} == gate


def test_the_semantic_diff_refuses_a_moved_gate_and_an_unaccounted_ruling(built, monkeypatch) -> None:
    _, _, children = built
    moved = copy.deepcopy(P._FROZEN_STAGE_B_GATES)
    moved["trade_action_disagreement_rate"]["threshold"] = "0.02"
    monkeypatch.setattr(P, "_FROZEN_STAGE_B_GATES", moved)
    with pytest.raises(P.CorpusRefused, match=r"moves no trading.*stage_b_threshold_changes"):
        P._semantic_diff(children)
    monkeypatch.undo()
    monkeypatch.setattr(P, "RULINGS", tuple(item for item in P.RULINGS if item[0] != "Q20"))
    with pytest.raises(P.CorpusRefused, match=rf"Q1-Q{P.RULING_COUNT} is accounted for exactly once"):
        P._semantic_diff(children)
    monkeypatch.undo()
    # Q61: a scoped change without V1's rule and its scope refuses
    for scopes in ({k: v for k, v in P.SCOPED_CHANGE_SCOPES.items() if k != "Q39"},
                   {**P.SCOPED_CHANGE_SCOPES, "Q39": {}},  # S5B-R1-8: an empty entry refuses too
                   {**P.SCOPED_CHANGE_SCOPES, "Q39": {"scope": " ", "v1_rule": "x"}}):
        monkeypatch.setattr(P, "SCOPED_CHANGE_SCOPES", scopes)
        with pytest.raises(P.CorpusRefused, match="each scoped change states V1's own rule"):
            P._semantic_diff(children)
        monkeypatch.undo()
    # S5B-R1-8: a bound child citing a process ruling refuses, whatever the place
    governed = {**children, "bars_contract": {**children["bars_contract"], "note": "persisted whole (Q60)"}}
    with pytest.raises(P.CorpusRefused, match=r"cites the process rulings \['Q60'\]"):
        P._semantic_diff(governed)
    # S5B-6: a place citing a ruling that the ruling does not name refuses, and so does a citation in a key
    named = {**children, "ledger_contract": {**children["ledger_contract"], "note": "an amendment opens an epoch (Q26)"}}
    with pytest.raises(P.CorpusRefused, match=r"Q26 is cited by \[\['ledger_contract', 'note'\]\]"):
        P._semantic_diff(named)
    uncounted = f"Q{P.RULING_COUNT + 1}"  # the first ruling outside Q1..RULING_COUNT
    keyed = {**children, "bars_contract": {**children["bars_contract"], "rules": {f"{uncounted} rule": "x"}}}
    with pytest.raises(P.CorpusRefused, match=rf"does not account for: \['{uncounted}'\]"):
        P._semantic_diff(keyed)
    keyed = {**children, "bars_contract": {**children["bars_contract"], "rules": {"Q64 rule": "x"}}}
    with pytest.raises(P.CorpusRefused, match=r"cites the process rulings \['Q64'\]"):
        P._semantic_diff(keyed)
    absent = tuple((name, kind, text, (("child", "composition_contract", "no_such_key"),)) if name == "Q20" else (name, kind, text, places)
                   for name, kind, text, places in P.RULINGS)
    monkeypatch.setattr(P, "RULINGS", absent)
    with pytest.raises(P.CorpusRefused, match="Q20 names no bound place"):
        P._semantic_diff(children)
    monkeypatch.undo()
    cited = {**children, "bars_contract": {**children["bars_contract"], "note": f"a rule from {uncounted}"}}
    with pytest.raises(P.CorpusRefused, match=rf"does not account for: \['{uncounted}'\]"):
        P._semantic_diff(cited)


def test_an_owner_drift_outside_the_reviewed_table_refuses_the_diff(built) -> None:
    _, _, children = built
    binding = copy.deepcopy(children["scientific_closure_binding"])
    path = "btc_predictor/features/flow.py"
    binding["bound_files"][path] = "0" * 64
    with pytest.raises(P.CorpusRefused, match="flow.py differs from 946e393 outside the reviewed drift table"):
        P._semantic_diff({**children, "scientific_closure_binding": binding})


def test_the_obligations_are_the_replays_witnesses_and_refuse_when_unmet(built) -> None:
    """S5B-1 (Q62, Q63): each obligation's facts are the replay's witnesses, tied to the graph itself."""

    _, _, children = built
    record, graph = children["acceptance_replay_record"], children["acceptance_graph"]
    obligations = children["acceptance_obligations"]["obligations"]
    assert [item["obligation"] for item in obligations] == ["V2_1", "V2_2", "V2_3", "V2_4", "V2_5", "V2_6",
                                                            "F1", "F2", "F3", "F4a", "F4b", "F4c", "F4d", "F5"]
    facts = {item["obligation"]: item["fact"] for item in obligations}
    for item in obligations:
        assert set(item["shown_by"]) <= set(P.CHILD_NAMES), item
    chain, evaluable = A.TIER_CHAIN, A.TIER_EVALUABLE
    # V2_1 (Q63): every tier-1 owner result is typed, computed on the history the chain serves
    history = facts["V2_1"]["persisted_history"]
    assert history["decisions"] == facts["V2_1"]["tier_1_stage4_records"] == len(graph["tiers"][chain]["metric_evidence"]["daily_slots"])
    assert history["input_ties"] == 2 * history["decisions"] and history["family_ties"] == 4 * history["input_ties"]
    assert history["owner_results_typed"] == history["owner_results_incomplete"] > 0  # tier 1 is warmup throughout
    # V2_2: every family's census at every decision, every admitted attempt accounted for, every outcome kind shown
    census = facts["V2_2"]["census"]
    assert facts["V2_2"]["families"] == list(C.FAMILIES) and census["censuses"] == len(C.FAMILIES) * history["decisions"]
    assert census["admitted_attempts"] == census["accounted_attempts"] > 0
    assert {"ADVERSE", "ELIGIBLE_USABLE", "FAILED", "UNATTEMPTED"} <= set(census["key_outcomes"])
    # V2_3: each chain's links, its graph head, and tier 2's transitions, each its engine event's
    for tier in A.TIERS:
        for role, chain_witness in facts["V2_3"]["chains"][tier].items():
            assert chain_witness["links_verified"] == graph["tiers"][tier]["chronologies"][role]["entry_count"]
            assert chain_witness["head_sha256"] == graph["tiers"][tier]["chronologies"][role]["head_sha256"]
    assert {role: item["transitions_by_event"] for role, item in facts["V2_3"]["chains"][evaluable].items()} == {
        role: {"ENTER": 1, "EXIT": 1, "TRIM": 4} for role in (CONTROL, CANDIDATE)}
    # V2_4: the root openings and the active-stop membership, by traversal
    stops = facts["V2_4"]["stops"]
    assert all(opening["from_state"] == "PENDING_ENTRY" for opening in stops[evaluable]["openings"].values())
    assert stops[chain]["openings"] == {CONTROL: None, CANDIDATE: None}
    assert stops[evaluable]["stop_active_members"] == facts["V2_4"]["graph_stop_active_members"][evaluable] > 0
    # F2: each family's certified selector decided; the planted duplicate funding row refuses its scope
    families = facts["F2"]["families"]
    assert all(item["selector_decided"] > 0 for item in families.values())
    assert families["derivatives_funding"]["scope_outcomes"] == {"INTEGRITY_REFUSED: RAW_PRIMARY_KEY_COLLISION": 1, "SELECTED": 2}
    assert families["liquidations"]["certified_selectors"] == []  # R1's own rule (Q29), which no owner states
    assert facts["F3"]["keys_rederived"] == facts["F3"]["scope_keys"] > 0 and facts["F3"]["selections_identified"] > 0
    assert facts["F4c"]["reruns_agreed"][evaluable] == sum(facts["F4c"]["reruns_by_class"][evaluable].values()) > 0
    assert facts["F4d"]["opportunities_bound"] == {chain: 0, evaluable: 1}
    assert facts["V2_5"]["replayable_ratio"] == "8/8"

    def tampered(change, child="acceptance_replay_record"):
        payload = copy.deepcopy(children[child])
        change(payload)
        return {**children, child: payload}

    def witnessed(tier):
        return lambda change: lambda payload: change(payload["tiers"][tier]["obligation_witnesses"])

    on_chain, on_evaluable = witnessed(chain), witnessed(evaluable)
    cases = [
        (on_chain(lambda w: w["history"].update(decisions=2)), "V2_1"),
        (on_chain(lambda w: w["census"].update(accounted_attempts=0)), "V2_2"),
        (on_evaluable(lambda w: w["chains"][CONTROL].update(head_sha256="0" * 64)), "V2_3"),
        (on_evaluable(lambda w: w["stops"].update(stop_active_members=0)), "V2_4"),
        (on_chain(lambda w: w["census"]["families"]["derivatives_funding"].update(certified_selectors=[])), "F2"),
        (on_chain(lambda w: w["census"].update(keys_rederived=0)), "F3', 'V2_2"),  # both rest on every key derived again
        (on_chain(lambda w: w["census"].update(selections_identified=0)), "F3"),
        (on_chain(lambda w: w["history"].update(owner_censuses=0)), "V2_1"),
        (on_evaluable(lambda w: w["chains"][CONTROL].update(cash_reconciled=0)), "V2_3"),
        (on_evaluable(lambda w: w["stops"].update(anchors_verified=0)), "V2_4"),
        (on_evaluable(lambda w: w["stops"].update(classifier_reruns_agreed=0)), "F4c"),
        (on_evaluable(lambda w: w["sizing"].update(opportunities_bound=0)), "F4d"),
    ]

    def persisted(tier):
        return lambda change: lambda payload: change(payload["tiers"][tier]["persisted_history"])

    # XR1-R1-1: the persisted liquidation days, tier 1 rerunning nothing, and every digest classified and resolved
    cases += [
        (persisted(chain)(lambda h: h.update(liquidation_days=0)), "V2_1"),
        (persisted(chain)(lambda h: h["references"].update(rerun=1)), "V2_1"),
        (persisted(evaluable)(lambda h: h["references"].update(rerun=0)), "V2_3"),
        (persisted(evaluable)(lambda h: h["references"].update(record=0)), "V2_3"),
    ]
    for change, name in cases:
        with pytest.raises(P.CorpusRefused, match=rf"obligations \['{name}'\] are not shown"):
            P._obligations(tampered(change))
    # each remaining obligation, alone (S5B-R1 test assessment)
    first_daily = next(metric for metric in v1.TARGET_METRICS
                       if children["metric_replay_closure_matrix"]["rows"][metric]["cadence"] == "STRATEGY_DAILY")
    for change, child, name in (
        (lambda m: m.update(replayable_count=7), "metric_replay_closure_matrix", "V2_5"),
        (lambda d: d["changes"].update(risk_changes=1), "semantic_diff_v1_to_r1", "V2_6"),
        (lambda c: c.update(genesis_definition_sha256="0" * 64), "calendar_contract", "F1"),
        (lambda m: m.update(graph_sha256="0" * 64), "metric_replay_closure_matrix", "F4a"),
        (lambda m: m["rows"][first_daily]["tiers"][evaluable].update(included_slots=0), "metric_replay_closure_matrix", "F4b"),
        (lambda d: d.update(owner_source_changes=1), "semantic_diff_v1_to_r1", "F5"),
    ):
        with pytest.raises(P.CorpusRefused, match=rf"obligations \['{name}'\] are not shown"):
            P._obligations(tampered(change, child=child))
    # the review's case: controlled records with no stage-4 evidence, no witnesses, or another graph's
    emptied = tampered(lambda g: g["tiers"][chain]["chain_evidence"].update(stage4_records=[]), child="acceptance_graph")
    with pytest.raises(P.CorpusRefused, match=r"obligations \['V2_1'\] are not shown"):
        P._obligations(emptied)
    with pytest.raises(P.CorpusRefused, match="no complete obligation witnesses: KeyError"):
        P._obligations(tampered(lambda r: r["tiers"][chain].pop("obligation_witnesses")))
    with pytest.raises(P.CorpusRefused, match="not this graph's replay's"):
        P._obligations(tampered(lambda r: r.update(graph_sha256="0" * 64)))


def _bars(source, chronology):
    return {bar.timestamp.isoformat(): bar for bar in source.engine_bars(
        chronology.role, genesis_cutoff=chronology.genesis_cutoff, last_decision=chronology.last_decision)}


def _rebound(entries, index, change):
    """The entries with one entry changed and re-sealed, its state re-sealed first when changed."""

    out = [copy.deepcopy(entry) for entry in entries]
    entry = copy.deepcopy(out[index])
    change(entry)
    entry["state"] = _reseal(entry["state"])
    out[index] = _reseal(entry)
    return out


def test_each_witness_refuses_the_replay_when_its_relationship_fails(chain_tier, evaluable_tier, monkeypatch) -> None:
    """S5B-1, S5B-R1-1..5 and S5B-R2-1..4 (Q62, Q64): each witness checks its relationship itself, by
    exact identity with the recomputed or re-read source record or an owner's own rerun; each case is
    the review's."""

    source, chronologies, entries, record, _ = chain_tier
    chronology = chronologies[CONTROL]
    bars = _bars(source, chronology)
    chain_witness = D.pinned(A._chain_witness)
    assert chain_witness(CONTROL, chronology, entries[CONTROL], bars)["cash_reconciled"] == len(entries[CONTROL])
    # V2_3: a broken predecessor link; a lifecycle changed without a transition; cash and NAV of "1" (S5B-R1-3)
    broken = _rebound(entries[CONTROL], 5, lambda entry: entry.update(previous_entry_sha256="0" * 64))
    with pytest.raises(A.AcceptanceRefused, match="name its predecessor's"):
        chain_witness(CONTROL, chronology, broken, bars)
    last = len(entries[CONTROL]) - 1
    flipped = _rebound(entries[CONTROL], last, lambda entry: entry["state"].update(
        lifecycle={**entry["state"]["lifecycle"], "direction": "short"}))
    with pytest.raises(A.AcceptanceRefused, match="changed without a transition"):
        chain_witness(CONTROL, chronology, flipped, bars)
    poor = _rebound(entries[CONTROL], last, lambda entry: entry["state"].update(cash="1", nav="1"))
    with pytest.raises(A.AcceptanceRefused, match="cash is not its predecessor's after the slot's own engine events"):
        chain_witness(CONTROL, chronology, poor, bars)
    marked = _rebound(entries[CONTROL], last, lambda entry: entry["state"].update(nav="1"))
    with pytest.raises(A.AcceptanceRefused, match="NAV is not its cash and its position marked"):
        chain_witness(CONTROL, chronology, marked, bars)
    # V2_1 (Q63, S5B-R1-1): an owner result missing; a Boolean one; a selection field, the ETF records and a
    # shared input that are not their persisted origins'
    stage4 = record["chain_evidence"]["stage4_records"]
    history = D.pinned(A._history_witness)
    first = next(index for index, entry in enumerate(entries[CONTROL]) if entry["decision"] is not None)
    owners = entries[CONTROL][first]["decision"]["owner_results"]
    owner = sorted(owners)[0]
    for results, reason in (({k: v for k, v in owners.items() if k != owner}, "does not hold exactly the composition's owners"),
                            ({**owners, owner: False}, f"owner result {owner} .* is not a typed result")):
        changed = [copy.deepcopy(entry) for entry in entries[CONTROL]]
        changed[first]["decision"]["owner_results"] = results
        with pytest.raises(A.AcceptanceRefused, match=reason):
            history(source, {CONTROL: changed, CANDIDATE: entries[CANDIDATE]}, stage4)
    for change, reason in (
        (lambda records: records[0]["selections"]["derivatives_funding"].update(row_count=99), "derivatives_funding selection .* is not its persisted record's"),
        (lambda records: records[0].update(current_etf_sha256="0" * 64), "the ETF records at .* are not the persisted ones"),
    ):
        other = copy.deepcopy(stage4)
        change(other)
        with pytest.raises(A.AcceptanceRefused, match=reason):
            history(source, entries, other)
    census = A._family_census

    def replaced(family, fields):
        def run(chain_source, name, decision):
            result = census(chain_source, name, decision)
            return dataclasses.replace(result, **fields(result)) if name == family else result
        return run

    def fewer_bitstamp(result):
        outputs = list(result.scope.outputs)
        outputs.remove(next(item for item in outputs if item["provider"] == "bitstamp"))
        return {"scope": dataclasses.replace(result.scope, outputs=tuple(outputs))}

    monkeypatch.setattr(A, "_family_census", replaced(C.FAMILY_OHLCV, fewer_bitstamp))
    with pytest.raises(A.AcceptanceRefused, match="the Bitstamp volume served are not their persisted origin's"):
        history(source, entries, stage4)
    monkeypatch.setattr(A, "_family_census", census)
    # S5B-R2-2: a persisted stage-4 record, resealed, whose publication days, audit or fields are not its origin's;
    # and a decision without its record
    assert stage4[-1]["etf_days"]
    for change in (lambda item: item.update(etf_days=[]), lambda item: item.update(etf_audit_census_sha256="0" * 64),
                   lambda item: item.update(note="x")):
        other = copy.deepcopy(stage4)
        change(other[-1])
        other[-1] = _reseal(other[-1])
        with pytest.raises(A.AcceptanceRefused, match="the persisted stage-4 record at .* is not its origin's"):
            history(source, entries, other)
    with pytest.raises(A.AcceptanceRefused, match="not exactly one per daily decision"):
        history(source, entries, stage4[:-1])
    # V2_2, F2 and F3 (S5B-R1-2): an unaccounted attempt; a usable key labelled adverse; a selection that is
    # no usable record; another certified selector
    decisions = [A.CHAIN_GENESIS + k * A._DAY for k in range(3)]

    def adverse(result):
        key = next(key for key, outcome in sorted(result.key_outcomes.items()) if outcome == C.OUTCOME_ELIGIBLE_USABLE)
        return {"key_outcomes": {**result.key_outcomes, key: C.OUTCOME_ADVERSE}}

    for fields, reason in (
        (lambda result: {"attempts_by_key": {}}, "does not account for every attempt"),
        (adverse, "is ADVERSE, but its attempts give ELIGIBLE_USABLE"),
        (lambda result: {"selected_native_sha256s": ("0" * 64,)}, "selected a record that is no usable record of its scope"),
    ):
        monkeypatch.setattr(A, "_family_census", replaced(C.FAMILY_OHLCV, fields))
        with pytest.raises(A.AcceptanceRefused, match=reason):
            D.pinned(A._census_witness)(source, decisions)
    monkeypatch.setattr(A, "_family_census", census)
    # S5B-R2-1: a usable key's other record, itself available only after the decision, named as the selection
    family, last = C.FAMILY_FUNDING, decisions[-1]
    attempts = source._evidence_kwargs()["attempts"]
    natives = next(found for found in (
        sorted({attempts[sha]["native_record_sha256"] for sha in shas if attempts[sha].get("native_record_sha256")})
        for _, shas in sorted(D.pinned(census)(source, family, last).attempts_by_key.items())) if len(found) > 1)
    adapter = A._adapter(family)
    early, late = natives

    def verify(native, resolver):
        result = adapter.verify(native, resolver)
        return dataclasses.replace(result, available_at=last + A._HOUR) if native == late else result

    late_adapter = dataclasses.replace(adapter, verify=verify)
    own_adapter = A._adapter
    monkeypatch.setattr(A, "_adapter", lambda name: late_adapter if name == family else own_adapter(name))

    def selecting(native):
        def run(chain_source, name, decision):
            result = census(chain_source, name, decision)
            return dataclasses.replace(result, selected_native_sha256s=(native,)) if (name, decision) == (family, last) else result
        return run

    monkeypatch.setattr(A, "_family_census", selecting(late))
    with pytest.raises(A.AcceptanceRefused, match="selected a record that is no usable record of its scope"):
        D.pinned(A._census_witness)(source, decisions)
    monkeypatch.setattr(A, "_family_census", selecting(early))
    assert D.pinned(A._census_witness)(source, decisions)["keys_rederived"] > 0  # the key's usable record is its selection
    monkeypatch.undo()
    monkeypatch.setitem(A.CERTIFIED_SELECTORS, C.FAMILY_FUNDING, ("btc_predictor.data.derivatives.a_selector_never_called",))
    with pytest.raises(A.AcceptanceRefused, match="derivatives_funding census .* was not decided by the family's certified selector"):
        D.pinned(A._census_witness)(source, decisions)
    monkeypatch.undo()
    # tier 2. V2_3: an entry's execution of another type, action and source at its own time (S5B-R1-3)
    source, chronologies, entries, record, _ = evaluable_tier
    chronology = chronologies[CONTROL]
    bars = _bars(source, chronology)
    entered = next(index for index, entry in enumerate(entries[CONTROL])
                   if any(event["event_type"] == "ENTRY_EXECUTION" for event in entry["events"]))

    def another_event(entry):
        for event in entry["events"]:
            if event["event_type"] == "ENTRY_EXECUTION":
                event.update(event_type="TRIM_EXECUTION", action="TRIM", source_id="another-source")

    with pytest.raises(A.AcceptanceRefused, match="ENTER transition is not the engine's TRIM_EXECUTION event"):
        chain_witness(CONTROL, chronology, _rebound(entries[CONTROL], entered, another_event), bars)

    # S5B-R2-3: an entry event carrying another action; another execution; a slot marked absent whose bar the
    # source serves, and one marked present whose bar it does not
    def another_action(entry):
        for event in entry["events"]:
            if event["event_type"] == "ENTRY_EXECUTION":
                event["action"] = "TRIM"

    def another_execution(entry):
        for event in entry["events"]:
            if event["event_type"] == "ENTRY_EXECUTION":
                event["evidence"]["feature_id"] = "ANOTHER_EXECUTION"

    for change, reason in ((another_action, "ENTER transition is not the engine's ENTRY_EXECUTION event"),
                           (another_execution, "ENTER transition does not name its execution")):
        with pytest.raises(A.AcceptanceRefused, match=reason):
            chain_witness(CONTROL, chronology, _rebound(entries[CONTROL], entered, change), bars)
    candidate = chronologies[CANDIDATE]
    candidate_bars = _bars(source, candidate)
    absent = next(index for index, entry in enumerate(entries[CANDIDATE]) if entry["bar"] == X.SLOT_BAR_ABSENT)
    before_absent = entries[CANDIDATE][absent - 1]["observation_time"]
    assert chain_witness(CANDIDATE, candidate, entries[CANDIDATE], candidate_bars)["absent_bars_carried"] > 0
    served = {**candidate_bars, entries[CANDIDATE][absent]["observation_time"]: candidate_bars[before_absent]}
    with pytest.raises(A.AcceptanceRefused, match="is marked BAR_ABSENT_AT_ORIGIN where the source serves a bar"):
        chain_witness(CANDIDATE, candidate, entries[CANDIDATE], served)
    unserved = {hour: bar for hour, bar in candidate_bars.items() if hour != before_absent}
    with pytest.raises(A.AcceptanceRefused, match="is marked BAR_PRESENT where the source serves no bar"):
        chain_witness(CANDIDATE, candidate, entries[CANDIDATE], unserved)
    # S5B-R2-3: a trailing stop's transition, by the lifecycle owner, names the structure its result selected,
    # which the engine's event carries in its evidence; its source id is the queued trail intent's
    held = next(entry["state"] for entry in entries[CONTROL] if Decimal(str(entry["state"]["open_quantity"])) > 0)
    lifecycle = restore_position_lifecycle(held["lifecycle"])
    stop = lifecycle.stop_price + (1 if lifecycle.direction == "long" else -1)
    moved = apply_position_event(lifecycle, event=STOP_MOVE, event_time=lifecycle.transitions[-1].event_time + timedelta(hours=1),
                                 stop_price=stop, source_feature_id=TRAILING_STOP_FEATURE_ID, source_record_id="structure-1")
    transition = json.loads(M.canonical_json(moved.as_record()["transitions"][-1]))
    trail = {"action": "TRAIL", "event_type": "TRAILING_STOP", "occurred_at": transition["event_time"], "source_id": "trail-intent-1",
             "status": APPLIED, "evidence": {"advanced": True, "stop_price": str(stop), "structure_id": "structure-1"}}
    A._transition_is_event(transition, trail, "a trailing stop")
    for change, reason in (
        (lambda event: event["evidence"].update(structure_id="trail-intent-1"), "is not its trailing-stop result's structure and stop"),
        (lambda event: event["evidence"].update(stop_price=str(stop + 1)), "is not its trailing-stop result's structure and stop"),
        (lambda event: event["evidence"].update(advanced=False), "is not its trailing-stop result's structure and stop"),
        (lambda event: event.update(action="EXIT"), "STOP_MOVE transition is not the engine's TRAILING_STOP event"),
    ):
        other = copy.deepcopy(trail)
        change(other)
        with pytest.raises(A.AcceptanceRefused, match=reason):
            A._transition_is_event(transition, other, "a trailing stop")
    # V2_4, F4c and S5B-R1-5: a membership, an anchor, a classification and position states the traversal does not give
    evidence = record["metric_evidence"]
    classified = next(index for index, slot in enumerate(evidence["stop_slots"]) if slot["anchor"] is not None)

    def stop_slot(change):
        tampered = copy.deepcopy(evidence)
        change(tampered["stop_slots"][classified])
        return tampered

    def outside(slot):
        for metric in slot["metrics"].values():
            metric["universe_path"][1] = [metric["universe_path"][1][0], False]

    for change, reason in (
        (outside, "is not where the traversal places it"),
        (lambda slot: slot["anchor"].update(stop_price="1"), "anchored to another stop than the traversed state's"),
        (lambda slot: slot["anchor"]["classification"].update(consensus_open="1"), "classifier rerun .* differs"),
        (lambda slot: slot["anchor"].update(candidate_position_state="WATCH"), "other position states"),
        # S5B-R2-4: a first divergence the traversed states do not give; recorded reads other than the source's,
        # their digest kept
        (lambda slot: slot["anchor"]["classification"].update(first_divergence_decision_time=None), "classifier rerun .* differs"),
        (lambda slot: slot["inputs"].update(refusal="another read"), "classified on other reads than its source's"),
    ):
        with pytest.raises(A.AcceptanceRefused, match=reason):
            D.pinned(A._stop_witness)(source, entries, stop_slot(change))
    # F4d (S5B-R1-4): another notional; another entry; an unbound pre-slot state; another reference bar
    sizing = next(index for index, slot in enumerate(evidence["daily_slots"])
                  if slot["metrics"][v1.RISK_SIZE_METRIC]["in_denominator"] is True)
    sizing_witness = D.pinned(A._sizing_witness)
    for change, reason in (
        (lambda slot: slot["metrics"][v1.RISK_SIZE_METRIC]["evidence"]["position_notional"].update({CONTROL: "1"}), "another CONTROL"),
        (lambda slot: slot.update(control_entry_sha256="0" * 64), "does not bind the CONTROL_REFERENCE track's decision"),
    ):
        tampered = copy.deepcopy(evidence)
        change(tampered["daily_slots"][sizing])
        with pytest.raises(A.AcceptanceRefused, match=reason):
            sizing_witness(source, chronologies, entries, tampered)
    decided = next(index for index, entry in enumerate(entries[CONTROL])
                   if entry[P.DIGEST_FIELD] == evidence["daily_slots"][sizing]["control_entry_sha256"])
    for change, reason in (
        (lambda entry: entry["decision"].update(pre_slot_state_sha256="0" * 64), "does not bind the CONTROL_REFERENCE pre-slot state read"),
        (lambda entry: entry["decision"]["decision_bar"].update(close="1"), "does not bind the CONTROL_REFERENCE reference bar served"),
    ):
        changed = _rebound(entries[CONTROL], decided, change)
        tampered = copy.deepcopy(evidence)
        tampered["daily_slots"][sizing]["control_entry_sha256"] = changed[decided][P.DIGEST_FIELD]
        with pytest.raises(A.AcceptanceRefused, match=reason):
            sizing_witness(source, chronologies, {CONTROL: changed, CANDIDATE: entries[CANDIDATE]}, tampered)


# --------------------------------------------------------------------------- #
# C. The namespace: the writer and the restore check
# --------------------------------------------------------------------------- #


def test_the_writer_refuses_any_existing_path(built, tmp_path: Path) -> None:
    _, corpus, _ = built
    (tmp_path / "directory").mkdir()
    (tmp_path / "file").write_text("x")
    (tmp_path / "link").symlink_to(tmp_path / "missing")
    for name in ("directory", "file", "link"):
        with pytest.raises(P.CorpusRefused, match="exists already"):
            P.write_corpus(corpus, tmp_path / name)
    with pytest.raises(P.CorpusRefused, match="only a built corpus"):
        P.write_corpus(dict(corpus.files), tmp_path / "new")
    # S5B-R1-6: a destination that cannot even be examined refuses typed
    shut = tmp_path / "shut"
    shut.mkdir()
    shut.chmod(0)
    try:
        with pytest.raises(P.CorpusRefused, match="cannot be examined: PermissionError"):
            P.write_corpus(corpus, shut / "inside" / "namespace")
    finally:
        shut.chmod(0o755)


def test_the_restore_refuses_any_file_set_but_the_expected_one(built, tmp_path: Path) -> None:
    _, corpus, _ = built
    target = _write(corpus, tmp_path / "namespace")
    (target / "extra.json").write_text("{}")
    with pytest.raises(P.CorpusRefused, match="exactly the files"):
        P.restore_corpus(target)
    (target / "extra.json").unlink()
    moved = target / "bars_contract.json"
    moved.rename(tmp_path / "aside.json")
    with pytest.raises(P.CorpusRefused, match="exactly the files"):
        P.restore_corpus(target)
    moved.symlink_to(tmp_path / "aside.json")
    with pytest.raises(P.CorpusRefused, match="each a regular file"):
        P.restore_corpus(target)
    with pytest.raises(P.CorpusRefused, match="not a namespace directory"):
        P.restore_corpus(tmp_path / "missing")
    # a file that cannot be read is a typed refusal, never an untyped error (S5B-5)
    moved.unlink()
    (tmp_path / "aside.json").rename(moved)
    moved.chmod(0)
    try:
        with pytest.raises(P.CorpusRefused, match="cannot be read: PermissionError"):
            P.restore_corpus(target)
    finally:
        moved.chmod(0o644)


def test_a_tampered_child_or_parent_refuses_before_any_replay(built, tmp_path: Path, monkeypatch) -> None:
    _, corpus, _ = built
    monkeypatch.setattr(A, "replay_acceptance_graph", lambda graph, histories: pytest.fail("the replay ran"))
    target = _write(corpus, tmp_path / "child")
    path = target / "capture_contract.json"
    path.write_text(path.read_text().replace("PT1H", "PT2H"))
    with pytest.raises(P.CorpusRefused, match="capture_contract.json is not the child the parent binds"):
        P.restore_corpus(target)
    target = _write(corpus, tmp_path / "parent")
    path = target / P.PROTOCOL_FILENAME
    path.write_text(path.read_text().replace('"collection_authorized": false', '"collection_authorized": true'))
    with pytest.raises(P.CorpusRefused, match="the persisted parent does not reproduce its digest"):
        P.restore_corpus(target)
    target = _write(corpus, tmp_path / "report")
    (target / P.REPORT_FILENAME).write_text("# another report\n")
    with pytest.raises(P.CorpusRefused, match="REPORT.md does not reproduce"):
        P.restore_corpus(target)
    # Q65: a persisted record changed, its parent binding untouched
    target = _write(corpus, tmp_path / "history")
    path = target / f"{A.CHAIN_HISTORY}.json"
    path.write_text(path.read_text().replace('"authorized_head_sha256":"1', '"authorized_head_sha256":"2', 1))
    with pytest.raises(P.CorpusRefused, match=f"{A.CHAIN_HISTORY}.json is not the child the parent binds"):
        P.restore_corpus(target)


def test_a_resealed_graph_or_child_refuses_at_the_replay_or_the_byte_comparison(built, tmp_path: Path) -> None:
    _, corpus, children = built
    # a graph changed and re-sealed, with the parent re-bound to it: the replay itself refuses
    graph = copy.deepcopy(children["acceptance_graph"])
    tier = graph["tiers"][A.TIER_EVALUABLE]
    tier["last_decision"] = tier["last_decision"].replace("2025", "2024")
    graph = _reseal(graph)
    protocol = copy.deepcopy(corpus.protocol)
    protocol["child_sha256"]["acceptance_graph"] = M.digest(graph)
    protocol = _reseal(protocol)
    target = _write(corpus, tmp_path / "graph")
    (target / "acceptance_graph.json").write_text(M.canonical_json(graph))
    (target / P.PROTOCOL_FILENAME).write_text(json.dumps(protocol, indent=2, sort_keys=True) + "\n")
    (target / P.REPORT_FILENAME).write_text(P._report(protocol, {**children, "acceptance_graph": graph}))
    with pytest.raises(P.CorpusRefused, match="the persisted acceptance graph does not replay"):
        P.restore_corpus(target)
    # Q65: a persisted history changed and re-sealed, the parent re-bound: tier 1 is built from it, and refuses,
    # typed even when a native field's type tag is malformed (XR1-R1-3)
    def head(history: dict) -> None:
        history["captured"]["authorized_head_sha256"] = "0" * 64

    def tag(history: dict) -> None:
        history["captured"]["native_records"][0][1][1] = ["decimal"]

    for label, change, match in (("head", head, "a persisted chain history names another authorized head"),
                                 ("tag", tag, "a persisted native field is one named")):
        history = copy.deepcopy(children[A.CHAIN_HISTORY])
        change(history)
        history = _reseal(history)
        protocol = copy.deepcopy(corpus.protocol)
        protocol["child_sha256"][A.CHAIN_HISTORY] = M.digest(history)
        protocol = _reseal(protocol)
        target = _write(corpus, tmp_path / f"history_{label}")
        (target / f"{A.CHAIN_HISTORY}.json").write_text(M.canonical_json(history))
        (target / P.PROTOCOL_FILENAME).write_text(json.dumps(protocol, indent=2, sort_keys=True) + "\n")
        (target / P.REPORT_FILENAME).write_text(P._report(protocol, {**children, A.CHAIN_HISTORY: history}))
        with pytest.raises(P.CorpusRefused, match=f"does not replay: AcceptanceRefused: {match}"):
            P.restore_corpus(target)
    # S5B-8: an ordinary child, or the parent alone, changed and re-sealed, with the parent re-bound and the report
    # regenerated: every check before the replay passes, and the files regenerated from the replay refuse them.
    # The graph is the built one, so its replay is the built replay
    replayed, _, _ = built

    def same_replay(graph, histories):
        assert graph == children["acceptance_graph"]
        assert histories == {name: children[name] for name in A.HISTORY_CHILDREN}
        return replayed

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(A, "replay_acceptance_graph", same_replay)
        bars = _reseal({**children["bars_contract"], "origin_rule": "another origin"})
        rebound = copy.deepcopy(corpus.protocol)
        rebound["child_sha256"]["bars_contract"] = M.digest(bars)
        rebound = _reseal(rebound)
        target = _write(corpus, tmp_path / "child")
        (target / "bars_contract.json").write_text(json.dumps(bars, indent=2, sort_keys=True) + "\n")
        (target / P.PROTOCOL_FILENAME).write_text(json.dumps(rebound, indent=2, sort_keys=True) + "\n")
        (target / P.REPORT_FILENAME).write_text(P._report(rebound, {**children, "bars_contract": bars}))
        with pytest.raises(P.CorpusRefused, match=r"the persisted \S+ does not reproduce"):
            P.restore_corpus(target)
        parent = _reseal({**corpus.protocol, "collection_authorized": True})
        target = _write(corpus, tmp_path / "parent")
        (target / P.PROTOCOL_FILENAME).write_text(json.dumps(parent, indent=2, sort_keys=True) + "\n")
        (target / P.REPORT_FILENAME).write_text(P._report(parent, children))
        with pytest.raises(P.CorpusRefused, match=r"the persisted \S+ does not reproduce"):
            P.restore_corpus(target)
    # the same graph indented: every check but the byte comparison passes (Q60)
    target = _write(corpus, tmp_path / "indented")
    (target / "acceptance_graph.json").write_text(json.dumps(children["acceptance_graph"], indent=2, sort_keys=True) + "\n")
    with pytest.raises(P.CorpusRefused, match="the persisted acceptance_graph.json does not reproduce"):
        P.restore_corpus(target)


# --------------------------------------------------------------------------- #
# D. The launched freeze, restore and refusals
# --------------------------------------------------------------------------- #


def test_the_launched_freeze_writes_exactly_the_built_corpus(frozen) -> None:
    corpus, target, out = frozen
    assert out["command"] == "freeze" and out["corpus_sha256"] == corpus.corpus_sha256
    assert sorted(path.name for path in target.iterdir()) == list(P.EXPECTED_FILES)
    for filename, text in corpus.files:
        assert (target / filename).read_bytes() == text.encode("ascii"), filename


def test_a_fresh_process_elsewhere_restores_the_same_corpus(frozen, tmp_path: Path) -> None:
    corpus, target, _ = frozen
    code, out = _launch("restore", str(target), cwd=tmp_path)  # another working directory, another hash seed
    assert code == 0 and out == {"command": "restore", "corpus_sha256": corpus.corpus_sha256,
                                 "manifest_sha256": out["manifest_sha256"]}


def test_the_launched_commands_refuse_an_existing_target_and_a_tampered_namespace(frozen, tmp_path: Path) -> None:
    _, target, _ = frozen
    code, out = _launch("freeze", str(target), cwd=ROOT)
    assert code == 2 and out["refused"] == "CORPUS_REFUSED" and "exists already" in out["detail"]
    tampered = tmp_path / "namespace"
    shutil.copytree(target, tampered)
    path = tampered / "etf_contract.json"
    path.write_text(path.read_text().replace("PROSPECTIVE_ETF_ROSTER_V1", "PROSPECTIVE_ETF_ROSTER_V0"))
    code, out = _launch("restore", str(tampered), cwd=ROOT)
    assert code == 2 and out["refused"] == "CORPUS_REFUSED" and "etf_contract.json" in out["detail"]


def test_the_launch_grammar_admits_each_command_with_exactly_its_arguments() -> None:
    launcher = LAUNCHER.resolve()
    for command in (["verify"], ["build"], ["freeze", "/x"], ["restore", "/x"]):
        assert D._launched_directly([sys.executable, "-I", "-S", str(launcher), *command], launcher), command
        assert D._launched_directly([sys.executable, "-ISB", str(launcher), *command], launcher), command
    for command in (["freeze"], ["restore"], ["build", "/x"], ["verify", "/x"], ["freeze", "/x", "/y"], ["publish"], ["-B", "verify"], []):
        assert not D._launched_directly([sys.executable, "-I", "-S", str(launcher), *command], launcher), command
    for argv in (("-", str(launcher), "build"), ("-IS", "-c", "x", "build"), ("-I", str(launcher), "build"),
                 ("-IS", "-X", "importtime", str(launcher), "build"), ("-IS", "--", str(launcher), "build")):
        assert not D._launched_directly([sys.executable, *argv], launcher), argv
    # the launcher's own table, read from its source: importing it as a module would put it outside R1's census
    commands = next(node.value for node in ast.parse(LAUNCHER.read_text()).body
                    if isinstance(node, ast.Assign) and [target.id for target in node.targets] == ["COMMANDS"])
    assert ast.literal_eval(commands) == D.LAUNCH_COMMANDS


def test_a_malformed_command_is_a_typed_refusal_of_the_launched_process(tmp_path: Path) -> None:
    """S5B-5: the launched process itself, not only its grammar, refuses with exit 2 and the JSON refusal."""

    for command in (["freeze"], ["restore"], ["verify", str(tmp_path)], ["publish"], []):
        code, out = _launch(*command, cwd=ROOT)
        assert code == 2 and out["refused"] == D.LAUNCH_REQUIRED and "exactly its arguments" in out["detail"], (command, out)
    assert not any(tmp_path.iterdir())


def test_a_freeze_destination_that_cannot_be_examined_refuses_typed(tmp_path: Path) -> None:
    """S5B-R1-6: the launched freeze's preflight converts a filesystem error, before any build."""

    shut = tmp_path / "shut"
    shut.mkdir()
    shut.chmod(0)
    try:
        code, out = _launch("freeze", str(shut / "inside" / "namespace"), cwd=ROOT)
    finally:
        shut.chmod(0o755)
    assert code == 2 and out["refused"] == "CORPUS_REFUSED" and "cannot be examined: PermissionError" in out["detail"], out


def test_the_etf_lookback_moved_refuses_the_launched_build(tmp_path: Path) -> None:
    """D1's named test at the corpus level: a copy of the tree with the lookback moved from five to six."""

    root = tmp_path / "package"
    shutil.copytree(ROOT / "btc_predictor", root / "btc_predictor", ignore=shutil.ignore_patterns("tests", "__pycache__"))
    shutil.copytree(ROOT / T2_NAMESPACE, root / T2_NAMESPACE)
    flow = root / "btc_predictor/features/flow.py"
    text = flow.read_text()
    assert text.count("FIVE_DAY_ETF_FLOW_WINDOW_DAYS = 5\n") == 1
    flow.write_text(text.replace("FIVE_DAY_ETF_FLOW_WINDOW_DAYS = 5\n", "FIVE_DAY_ETF_FLOW_WINDOW_DAYS = 6\n"))
    code, out = _launch("build", cwd=root, launcher=root / "btc_predictor/research/prospective_r1_launch.py")
    assert code == 2 and out["refused"] == D.UNLISTED_DIFFERENCE and "btc_predictor/features/flow.py" in out["detail"]


# the corpus hash the launched freeze recorded at 493accf, on 2027-01-01
FROZEN_CORPUS_SHA256 = "1d96c72b075e3dd2d5a202a4c4c10cf42131c73c10043cab00e9971a915ecc19"


def test_the_persisted_namespace_restores_to_the_frozen_corpus(built, tmp_path: Path) -> None:
    """S5B-8: the namespace the freeze wrote, restored by a fresh launched process that replays its
    persisted acceptance graph, is exactly the corpus the module builds, at the hash the freeze
    recorded; and it holds exactly the expected files."""

    _, corpus, _ = built
    namespace = ROOT / P.OUTPUT_NAMESPACE
    assert sorted(path.name for path in namespace.iterdir()) == sorted(name for name, _ in corpus.files)
    code, out = _launch("restore", str(namespace), cwd=tmp_path)
    assert code == 0 and out == {"command": "restore", "corpus_sha256": FROZEN_CORPUS_SHA256,
                                 "manifest_sha256": out["manifest_sha256"]}
    assert corpus.corpus_sha256 == FROZEN_CORPUS_SHA256
