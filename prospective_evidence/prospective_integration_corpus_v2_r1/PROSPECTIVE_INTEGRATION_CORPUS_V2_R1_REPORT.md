# PROSPECTIVE_INTEGRATION_CORPUS_V2_R1

- Corpus hash: `6ca0c63cf96edceca2a1e4f530e8bc43b6cecaa6bf33c22a97434f2b6be249fc`
- Status: `FROZEN_PRE_DATA_CORRECTED_PARENT_V2_R1_AWAITING_EXACT_HASH_XHIGH_REVIEW`
- Certification: `NOT_CERTIFIED_PENDING_INDEPENDENT_EXACT_HASH_XHIGH_REVIEW`
- Collection authorized: no
- Ticket: POSTP1-001V2R1

## Lineage

- V1, certified (POSTP1-002R5 PASS): `8915d991fde536450a959a350f1a619544289ea0b9544f308b184cf7fbfac7d7`
- V2, failed (IMMUTABLE_FAILED_PRE_DATA_CANDIDATE): `488251df7bc1b49f801caa0dc28eb5224836574b154db9e4a70d4be670ec0b6d`
- T1: `2292388e4a91c1617275ac20ed9d6b45e4b9678525c020e1ccc6fc36a01d1710`; T2, the ledger's genesis: `070ad1d89e392e9cb0f19fcd5b27b37ca1d4f52c55f4a73d85e26f54848b5e5a`

## Children

| Child | SHA-256 |
| --- | --- |
| `acceptance_contract` | `e7bf5bbceac180359f826e8c3938829fb39062ebd5f8c1eb578fab95bb031c3f` |
| `acceptance_graph` | `af90a0822994f3e550c8b157f5dea9bf7fbdd68ad029c3636094d6f4bc3aa6c6` |
| `acceptance_history_chain_path` | `8f7503aa4e7118b918db4ee7aa0fd7f6cca70c223be9751a8659df9f2e361b81` |
| `acceptance_history_evaluable_candidate` | `717c5a15276468e0a3cd279992eff46ce2528aa40b136e40c3c21a683696ed7d` |
| `acceptance_history_evaluable_control` | `b8c4262882e7143f162c66716ba44033ae5c87ff922a1b2e45451f069981b5cc` |
| `acceptance_history_evaluable_sizing_inputs` | `23124f50c24ba9ee69e8793955f5395d646d7816a7f72b02adc6a54a04158219` |
| `acceptance_obligations` | `9d7abdd8be6fd389f619b17d3d2ae485a69eb6fc4127bdee07e938546fc3d19b` |
| `acceptance_replay_record` | `73c17422f6934f4d9ce4f5cdeed144a82a60fd33d64856289231bd03a5c54a6c` |
| `bars_contract` | `9063b615916a714881ef75bb9aeafccd6e7a96c0ad399acaa08580e74e221066` |
| `calendar_contract` | `3e34a3531fdbd7fd8a2382b94f33aa9faa26db12fbbb24b44a1771aa84309369` |
| `capture_contract` | `721e9388e47e91a52e12dfc4ec37326718318341553c40afbbe5c8b1fae586c5` |
| `chronology_contract` | `f8c45b1d220c7f665e24f57bc0dd84d6e6e6afcdf43cb16fccece3e4580cdf55` |
| `composition_contract` | `eb93abc5f13301fac23272a983ef2d24ff63c23c3db7c115d5a7522d10e87c63` |
| `drift_contract` | `08429b034752592a4ee409bf94e31fdb6878a62496ad0b8534291529cb8114f6` |
| `etf_contract` | `9b929d7f3db70ab20d4b427776ce8f3e53982f94387d4c8e929a18715dc7b49d` |
| `ledger_contract` | `a04fa0177c68c01a97b194a0b5e2300c855210124b037c5b584ec86acae5bb8e` |
| `liquidation_contract` | `f13fc69a412f5184e51a2ac4f88a7fe96774264a5261f9bbf583406218c1481c` |
| `metric_layer_contract` | `be41800159e70a884cee5ec7a414b61c192172d4e7ee5a16be5cde3d37605082` |
| `metric_replay_closure_matrix` | `ec0abb6fbce6e78b23a7c5f1853fc136126250efcac119d76e3d61b4fc8057a8` |
| `reference_contract` | `d13baf9046d18166b6391463bf8104a6d724f6a8eaf98a50f9e97192ad89089c` |
| `scientific_closure_binding` | `b38338892a825ef3350f1ac55b80132b364af47fa125cf4e996d84b3588fe20e` |
| `semantic_diff_v1_to_r1` | `a0f7443a50d376811b0538e72a6949253e96c94ad33fe8222d8c25b284b593ed` |
| `sql_projection_contract` | `93b7e800cd8d4c2c1e1f3c51ef0dab171a6c2a4a86b23f722eaf854bb7f6ded1` |

## Semantic diff from V1

- Baseline: `946e393b9750aa775054ac49316c4e5465152966`; owner source changes: 0
- Scoped changes, each with its ruling: Q20, Q25, Q39, Q41
- Change families: acquisition_source_changes 0, decision_rule_changes 0, feature_formula_changes 0, metric_intent_changes 0, risk_changes 0, stage_b_direction_changes 0, stage_b_hard_role_changes 0, stage_b_threshold_changes 0, stop_event_definition_changes 0

## Acceptance obligations

Each is shown by the witnesses the replay checked on the recomputed tracks and sources, tied to the graph itself.

- V2_1: every owner-specific warmup result is regenerated from exact persisted history rather than a Boolean
- V2_2: an omitted qualifying or adverse observation cannot hide inside a self-hashed manifest
- V2_3: every resulting portfolio state proves its exact predecessor record and the transition that produced it
- V2_4: the root opening transition and active-stop membership are traversal results, not governance surrogates
- V2_5: all eight Stage-B universe, comparability and denominator facts are replayable from the parent evidence
- V2_6: no trading, source, metric, threshold, risk or stop-event science moves
- F1: the closure table owns market_holidays
- F2: each family keeps its certified revision and selection rule
- F3: quality is derived from the family's own evidence, never asserted
- F4a: the closure matrix is a result of executed replays
- F4b: the daily owners' outputs are rerun, never taken as asserted
- F4c: the stop classification is rerun with V1's classifier
- F4d: a paired sizing opportunity binds both references, both states and every scientific input
- F5: drift is measured on the owners themselves

## Safety

- Synthetic acceptance evidence only; no market evidence is collected and no real Stage-B evaluation runs.
- BTC-019 stays terminal and its sealed sample unopened. Epic T is unchanged.
