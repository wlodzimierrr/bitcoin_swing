# EPIC X — Prospective Integration Evidence

Workstream authority for the post-Phase-1 prospective evidence program. This
document controls EPIC X ticket status, dependencies and acceptance criteria.
It is **not** Phase-1 execution authority: [Structured Tickets
v2.6](bitcoin_swing_predictor_structured_tickets_v2_6.md) keeps that role and is
not modified by this workstream.

## Why this workstream exists

BTC-019 is historically terminal at
`BTC019_TERMINALLY_BLOCKED_BY_MISSING_INTEGRATION_EVIDENCE`. Its V5 assessment
(`95e43ee1...775a89`) found eight inherited hard gates that name a rate, a
threshold, a direction and an intent but no decision universe, no complete
point-in-time input corpus, no comparison reference and no denominator. The
evidence that would answer them never existed, and manufacturing it backwards —
after the thresholds were already known — is exactly what the V5 finding
refuses.

EPIC X does the only remaining honest thing: it creates that evidence
**prospectively**, under rules frozen before a single qualifying observation is
accumulated.

EPIC X is not `BTC_REFERENCE_COMPOSITE_V6`. It reopens nothing, moves no frozen
byte of V3, V4, V5 or certified V1, and changes no threshold, direction or hard
role. BTC-019 remains terminal and the sealed 2015-2019 sample remains **NOT
COLLECTED, NOT OPENED and NOT EVALUATED**. A future reference candidate may
consume this corpus only under a separately governed promotion protocol.

## Boundaries

- EPIC T is `CLOSED / PASS WITH NON-BLOCKING FINDINGS` and is not reopened or
  modified by this workstream.
- No EPIC X work authorizes opening the BTC-019 sealed sample, and a Stage-B
  PASS here creates no automatic dependency that would.
- Phase-1 deterministic implementation is `COMPLETE`; the production canonical
  reference remains `UNRESOLVED`. Neither statement is changed by this program.

## POSTP1-001 — `DESIGN_AND_FREEZE_PROSPECTIVE_INTEGRATION_CORPUS_V1`

**Status:** `FAILED INDEPENDENT xHIGH REVIEW / SUPERSEDED PRE-DATA BY POSTP1-001R`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Review model:** independent xHigh review of the exact protocol hash
**Owner module:** `btc_predictor/research/prospective_integration_corpus.py`
**Artifacts:** `prospective_evidence/prospective_integration_corpus_v1/`

The first attempted `PROSPECTIVE_INTEGRATION_CORPUS_V1` freeze used protocol
hash:

```text
aaa05c7288971ecb60e331c750fa728db13a3f2046cd597ffe4957a2f3d37326
```

Independent review returned `FAIL — PROSPECTIVE PROTOCOL INVALID` /
`PROSPECTIVE_PROTOCOL_REQUIRES_FIX`. No collection began and no qualifying
observation exists. The hash and its children below remain failed lineage; they
are not valid collection authority and are not overwritten by the correction.

Bound child contracts:

| contract | hash |
| --- | --- |
| `data_schema_contract` | `4664d1d59bf48f4f6409200f72b2b7ee8c33141518974efe8badb9f9d0209315` |
| `decision_universe` | `1205ec050c2bd46aeb882752e1834cc94984d5ac6caae911d3e312faab348ec9` |
| `evidence_sufficiency` | `923eb68e3138edf00bc3feec31838dc29d8e5924a5c6b377897f021fee5423d3` |
| `input_snapshot_schema` | `37e58f99df18522c444625e6919308bedfe47d4e7e8970c565281e8381ff7be7` |
| `metric_evidence_contracts` | `a5d6ee1097772a322855ba919beae30ff5acbd8784a7a43bfe99538d7707b295` |
| `portfolio_track_contract` | `6b69af9ae9e9bb9c3b24cd622d0aa4f432207a032b4bcd94e1cdf25db21e3a2c` |
| `semantic_diff_from_v5_blockers` | `3b6f2576a9e930b40443dc615b080bda016084caed1aa6edba0e3902cd50d47e` |
| `stage_b_evaluation_contract` | `66b1b7d62900af235fc33b3f7e4dfbb529d23c67451bc66e3ef511359fbc2e5b` |
| `stop_event_taxonomy` | `a239328b56a9312844e20319b6e88f4c4faecfc1c295519bf53b4f05b924ab72` |

### The eight measurements

Threshold, direction, hard role and stated intent are imported verbatim from
`btc_predictor.research.reference_composite_v2.V2_APPROVAL_GATES` and
re-verified on every build. The protocol supplies only what the historical
record lacked.

| metric | universe | statistic | threshold | direction |
| --- | --- | --- | --- | --- |
| `cross_market_confirmed_stop_preservation_rate` | `CROSS_MARKET_CONFIRMED_STOP_EVENTS` | rate | `1.0` | minimum |
| `gap_through_stop_consensus_agreement_rate` | `GAP_THROUGH_STOP_EVENTS` | rate | `0.99` | minimum |
| `isolated_venue_stop_suppression_rate` | `ISOLATED_VENUE_STOP_EVENTS` | rate | `0.95` | minimum |
| `regime_classification_disagreement_rate` | `REGIME_EVALUABLE_DECISION_TIMES` | rate | `0.02` | maximum |
| `risk_size_p95_relative_difference` | `SIZING_EVALUABLE_DECISION_TIMES` | nearest-rank p95 | `0.10` | maximum |
| `setup_classification_disagreement_rate` | `SETUP_EVALUABLE_DECISION_TIMES` | rate | `0.01` | maximum |
| `trade_action_disagreement_rate` | `ACTION_EVALUABLE_DECISION_TIMES` | rate | `0.01` | maximum |
| `trade_eligibility_disagreement_rate` | `ELIGIBILITY_EVALUABLE_DECISION_TIMES` | rate | `0.01` | maximum |

### What the protocol freezes

- **Observation unit** `decision_time`, in UTC, at two cadences on the existing
  canonical sessions: `STOP_HOURLY` and `STRATEGY_DAILY`. Both decision instants
  are `bar close + 5 minutes`, the reference-composite owner's own
  `DEFAULT_DECISION_DELAY`, which the frozen V2 `point_in_time` block states for
  an hourly bar as `observation_time + 1 hour + 5 minutes`. Availability is the
  frozen Phase-1 rule `AVAILABLE_AT_LTE_DECISION_TIME_V1`.
- **Decision universes** as pure predicates over inputs and per-track state. No
  universe reads a comparison outcome, so a timestamp can never enter or leave a
  denominator because the two tracks happened to agree.
- **Input snapshot** binding the frozen BTC-048 feature contract's own price and
  non-price families to their existing PIT raw tables, each with source
  identity, raw field, `observation_time`, `available_at`, `ingested_at`,
  revision policy, units, normalization owner and PIT rule.
- **Two deterministic portfolio tracks** from one frozen flat initial state,
  sharing every exogenous input except the reference under test, diverging
  naturally and never resynchronized.
- **A mechanical stop-event taxonomy** replacing
  `reference_composite_empirical.KNOWN_DEVELOPMENT_EVENTS`. No timestamp is
  hand-selected.
- **Evidence sufficiency** split into a frozen evaluability minimum and a
  deliberately deferred certification minimum (see below).
- **Post-hoc contamination prohibitions**, with any semantic change requiring
  `PROSPECTIVE_INTEGRATION_CORPUS_V2` and a new collection epoch.

### Recorded findings

1. **Certification sufficiency is deferred, not chosen.** Selecting a rate
   gate's minimum denominator is its own pre-data governance task in this
   repository — that is what
   `BTC_REFERENCE_COMPOSITE_V3_STRUCTURAL_THRESHOLD_CALIBRATION_V1` and the
   convergence review that followed it established. `PER_PAIR_WILSON_UPPER_BOUND_V1`
   is frozen for the V3 structural gate family and controls only that scope.
   All eight metrics are therefore marked
   `REPORTABLE_BUT_NOT_CERTIFIABLE_WITHOUT_SEPARATE_PRE_DATA_GOVERNANCE` and
   deferred to `PROSPECTIVE_INTEGRATION_EVIDENCE_SUFFICIENCY_GOVERNANCE_V1`. No
   Stage-B certification is reachable from this protocol alone.
2. **`CVD_SPREAD` has no persisted PIT source.**
   `btc_predictor.features.flow.CvdObservation` is a feature-layer boundary with
   no raw table and no collector, so one of the 33 frozen features cannot be
   reproduced from anything the repository persists today. The corpus declares
   the capture contract and marks it
   `REQUIRES_NEW_COLLECTOR_IN_FIRST_COLLECTION_TICKET`; it neither fabricates
   the series nor drops the feature from the champion.
3. **The reference identities are not named here.** No production candidate
   legitimately exists, so the corpus stays candidate-neutral and the
   `CONTROL_REFERENCE` / `CANDIDATE_REFERENCE` identities are supplied later by a
   separately frozen `PROSPECTIVE_INTEGRATION_EVALUATION_CONTRACT_V1`.
4. **The schema is a contract, not a migration.** Implementing the migration now
   would make a collection target exist before the freeze has been reviewed, so
   it belongs to the first collection ticket.
5. **The artifacts cannot live under `research_artifacts/`.** The frozen V5
   terminal assessment hashes an inventory of every JSON file under `data/` and
   `research_artifacts/`, so persisting a single new JSON artifact in either
   tree moves the V5 protocol hash away from `95e43ee1...775a89`. Measured
   directly: writing these ten artifacts under `research_artifacts/` recomputed
   V5 to `c67fd3a4...456c9d`. V5 is immutable authority and BTC-019 is terminal,
   so this program persists its own evidence under `prospective_evidence/`,
   outside that historical census, and a regression pins V5's recomputation to
   its frozen value. The V5 terminal classification and its
   `reproducible_integration_corpus_exists = false` finding are unaffected
   either way: none of these artifacts contains a mapping carrying all fourteen
   required corpus fields.

## POSTP1-001R — `CORRECT_AND_REFREEZE_PROSPECTIVE_INTEGRATION_CORPUS_V1`

**Status:** `FAILED REPEAT INDEPENDENT xHIGH REVIEW / SUPERSEDED PRE-DATA BY POSTP1-001R2`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Review model:** repeat independent xHigh review of the exact corrected hash
**Owner module:** `btc_predictor/research/prospective_integration_corpus.py`
**Artifacts:** `prospective_evidence/prospective_integration_corpus_v1/`

Because no collection began and the failed hash never passed certification,
the corrected protocol remains `PROSPECTIVE_INTEGRATION_CORPUS_V1`. It is
refrozen at status `CORRECTED_PRE_DATA_PROTOCOL_AWAITING_REPEAT_XHIGH_REVIEW`
with definition hash:

```text
0d4f14370c2d17359fa3e5d36ce545f00e00da1a360a66ad3151a37d0cf45a9e
```

Corrected bound child contracts:

| contract | hash |
| --- | --- |
| `data_schema_contract` | `ada2223829adbe804e27e437f04fc46472587c02f2833126b7c558ae57246dd2` |
| `decision_universe` | `b8673d9a170585c62b8e3feec1d126c75c8aa9352238f260f235066649c16b39` |
| `evidence_sufficiency` | `af424423723f377d22fdddd01e396de9a2323db0c9aa59defd57b78076cc5df9` |
| `feature_input_coverage` | `7b049c0e49739d6e20370e2472c46134889d811f8f9b7a5b770cbc6f95c8ec31` |
| `input_snapshot_schema` | `35c55f616e6ed567400d597a2c747dbb67335514417a07496288d0bf1f303116` |
| `metric_evidence_contracts` | `98746db2d5d8d9a7d2d5846a83333ff356c6747f39949c2c0bdae38f799e3c98` |
| `portfolio_track_contract` | `1560eee774049e7eb72180ccfc18477e919eaf127646e03e1405cdf161318623` |
| `semantic_diff_from_v5_blockers` | `49b129afd07a08ddfbe6b4195e648b7ab28f712a3d2747739ec139ef7965673d` |
| `stage_b_evaluation_contract` | `8be898a9f858a6d60fbd44bbce6effc4c4d2051f87aea39952805be5798240e2` |
| `stop_event_taxonomy` | `ebd2d322db1994332844a6a597fcad7673b61632fb34f1361e758546af6e971e` |
| `warmup_history` | `0f718a197d19ccebe9068a51f11b3dd12c4d874e3c97de129172ab7ff3068055` |

The correction is bounded to the POSTP1-002 blocking findings. It adds
`raw.liquidations`; mechanically closes every `INITIAL_FEATURE_NAMES` input;
freezes CVD to the existing exact-hour cadence; binds action and eligibility to
decision-producing composites; makes isolated-venue evidence fully observable;
freezes gap-through to the immediately preceding contiguous hourly raw-provider
consensus close with a one-hour maximum gap; anchors all stop-event universes to
the control track's active stop; and binds every feature's owner-derived warmup.
It also requires the separately reviewed POSTP1-003 sufficiency governance hash
and the reviewed POSTP1-004 implementation before collection. POSTP1-001R
selects no sufficiency minimum.

### POSTP1-001R implementation notes

- The failed definition hash `aaa05c72...d37326`, its implementation commit,
  and its failed review classification remain inside the corrected definition's
  lineage. No failed artifact is presented as certified authority.
- The corrected input-coverage artifact proves all 33 frozen features close
  mechanically over nine required raw/PIT families. Missing data is never
  zero-filled, defaulted, or reconstructed from future information.
- The action contract compares the ordered decision/lifecycle/execution action
  envelope and retains source event identity. The eligibility contract composes
  setup, conviction, regime/context, R/R, hard-veto, data-quality, no-chase,
  lifecycle, risk-capacity, and reference-availability outputs into new-entry
  permission; neither reporting presentation nor a conviction bucket owns the
  scientific comparison.
- Focused correction validation is 104 tests. Two relevant regression passes
  cover 2,699 price/PIT/feature-lineage tests and 1,713 decision/risk/lifecycle/
  paper/backtest/reporting tests; overlaps are intentional. The complete suite
  passes 4,544 tests with Python 3.12.14 and `RuntimeWarning` as an error.
- No qualifying observation was collected, no real Stage-B aggregate was
  evaluated, and no BTC-019 sealed path was accessed. Collection remains
  unauthorized under this corrected implementation.

### Frozen future workflow

```text
POSTP1-001R CORRECTED PROTOCOL
  -> REPEAT INDEPENDENT XHIGH REVIEW OF THE EXACT CORRECTED HASH
  -> POSTP1-003 SUFFICIENCY GOVERNANCE
  -> INDEPENDENT XHIGH REVIEW OF THE EXACT SUFFICIENCY HASH
  -> POSTP1-004 SCHEMA + COLLECTORS + DECISION SNAPSHOT IMPLEMENTATION
  -> INDEPENDENT IMPLEMENTATION REVIEW
  -> COLLECTION AUTHORIZATION
  -> PROSPECTIVE COLLECTION AND WARMUP CAPTURE
  -> EVIDENCE-SUFFICIENCY CHECK
  -> STAGE-B EVALUATION
  -> IF PASS: candidate/reference research may proceed under a separately
     authorized protocol
  -> formal post-certification live-shadow gate when applicable
```

Collection requires all three reviews above. It is **not** authorized by
POSTP1-001R, and warmup capture is not an exception.

### POSTP1-002R outcome

The repeat independent xHigh review of `0d4f1437...f45a9e` returned
`FAIL — AMBIGUOUS FROZEN INPUT` /
`PROSPECTIVE_PROTOCOL_BLOCKED_BY_AMBIGUOUS_FROZEN_INPUT` on four findings:

- **P1-A** the CVD acquisition cadence was falsely claimed to be inherited from,
  and uniquely implied by, the Phase-1 feature owner;
- **P1-B** `OI_INTENSITY`'s `market_cap_usd` had no real prospective source
  contract, only the unqualified `raw.generic_series` family;
- **P1-C** liquidation missing-versus-empty semantics were unsupported by the
  named aggregate owner; and
- **P2** the 750-day warmup was not the exact owner-derived minimum.

No collection began under `0d4f1437...f45a9e` and no qualifying observation
exists. It is retained as failed lineage alongside `aaa05c72...d37326`.

## POSTP1-001R2 — `FREEZE_MISSING_PROSPECTIVE_INPUT_SEMANTICS_AND_REFREEZE_CORPUS_V1`

**Status:** `FAILED THIRD INDEPENDENT xHIGH REVIEW / REQUIRES PRE-DATA CORRECTION`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Review model:** third independent xHigh review of the exact corrected hash
**Owner module:** `btc_predictor/research/prospective_integration_corpus.py`
**Artifacts:** `prospective_evidence/prospective_integration_corpus_v1/`

The protocol remains `PROSPECTIVE_INTEGRATION_CORPUS_V1`: neither failed hash
was certified, no collection epoch opened and no persisted observation carries
the superseded semantics, and this document's own change procedure binds
`PROSPECTIVE_INTEGRATION_CORPUS_V2` to a semantic change *after* collection
starts. The immutable implementation artifact retains its pre-review status
`CORRECTED_PRE_DATA_PROTOCOL_AWAITING_THIRD_XHIGH_REVIEW` and definition hash;
the failed review record in this ticket does not rewrite either:

```text
40e37067fdddee467ea6c8f0094a2498573e3ff379d35f0fdd5586af423c9862
```

Corrected bound child contracts:

| contract | hash |
| --- | --- |
| `data_schema_contract` | `90dea1ba5336f0fc5b74d83ccef88dc22d69f29e874e442ae0a151a7c092ee25` |
| `decision_universe` | `b78abe4e34dfdcd097523dc80548bc452c4a5eb787fda4ea82ba47784a36c3ce` |
| `evidence_sufficiency` | `af424423723f377d22fdddd01e396de9a2323db0c9aa59defd57b78076cc5df9` |
| `feature_input_coverage` | `7fca47cbc1872d8e17801b37b704b09284597dbc875f14b5f7e6571a2f65f517` |
| `input_snapshot_schema` | `4ac2a60b2909228ac4a818aea98700caf2ca2b6488c6605f74a5ebd808f65534` |
| `metric_evidence_contracts` | `98746db2d5d8d9a7d2d5846a83333ff356c6747f39949c2c0bdae38f799e3c98` |
| `portfolio_track_contract` | `92887cc240c77ebcea24eb5e9b521fda84f036f33e1d033eea663587cd5360f4` |
| `prospective_btc_market_cap_acquisition` | `fe0fe85532233e767a33ff1a4649cd72a5049746559d0be799aca3d88d50e817` |
| `prospective_cvd_acquisition` | `c485a4c36e2d4ddaf443955760ad9073e7b9e640a5307367399e5af25ffa8b76` |
| `prospective_liquidation_capture` | `23212f669cb0f7308a19df2498781f0747a43974f8bbdac39a9ceb23943f16c8` |
| `prospective_liquidation_percentile_adapter` | `849f7843066930418822dfc0f15e238897d65bc148a9882548b9decce8e75d79` |
| `semantic_diff_from_v5_blockers` | `49b129afd07a08ddfbe6b4195e648b7ab28f712a3d2747739ec139ef7965673d` |
| `stage_b_evaluation_contract` | `3df077ec947c7350393aaa1e7ff73dbabcf7e8829b0b56adfbcc207c12edf98c` |
| `stop_event_taxonomy` | `ebd2d322db1994332844a6a597fcad7673b61632fb34f1361e758546af6e971e` |
| `warmup_history` | `71af8a1a0fe31e60d0be3bd37292a73f174b8112b731eb619d41ad26d1de50ac` |

### The governance distinction this correction rests on

Phase-1 owns **feature semantics** — `spot_perp_cvd_spread`,
`open_interest_intensity` and `calculate_orderliness_score` keep their formulas,
windows and reason codes untouched. For three of their raw inputs Phase-1 never
owned **acquisition semantics**: which source produces a raw observation, on
what cadence, with what timestamp, availability and revision meaning. Because
this corpus has not begun collection, POSTP1-001R2 freezes those missing
acquisition semantics now. Every new rule is declared explicitly as
`NEW_PROSPECTIVE_PRE_DATA_ACQUISITION_GOVERNANCE`, carries
`historically_inherited = false`, is hash-bound by the parent protocol, and was
selected without inspecting any Stage-B outcome. Nothing newly authored is
presented as historically implicit.

### P1-A — CVD acquisition

`PROSPECTIVE_CVD_ACQUISITION_V1` (`c485a4c3...f8b76`). The previous claim that an
exact UTC hourly cadence was uniquely implied by `spot_perp_cvd_spread` was
false: the owner intersects the available spot and perp `observation_time` sets,
applies no grid, spacing or interval test, and is observation-count based. The
corpus now persists `historical_feature_owner_specifies_cadence = false` and
`historical_feature_owner_specifies_window = 20 prior common observations`, and
records that unit tests exercising hourly fixtures are not cadence authority.

`1h` is selected **prospectively** against eight predeclared criteria, with `4h`
and `1d` assessed and rejected on record. It is the finest interval that closes
natively in the sources the repository already integrates, it coincides with the
`STOP_HOURLY` decision grid and with every `STRATEGY_DAILY` session opening, it
needs no aggregation and therefore admits no partial-bucket lookahead, it needs
no arbitrary phase origin to replay, and it keeps the frozen
20-prior-observation window from becoming the corpus's binding warmup. The
contract freezes the spot and perpetual market universes, provider identity,
cadence, timestamp alignment, calculation interval, aggregation method, the
`cvd_usd` interval-delta definition, the buy/sell classification owner,
`observation_time` / `available_at` / `ingested_at`, revision, missing-interval
and duplicate semantics, units and the PIT rule. `CVD_SPREAD` initialization is
20 prior aligned hourly common observations plus 1 current. Any change to
cadence, provider, market universe, classification or aggregation requires
`PROSPECTIVE_CVD_ACQUISITION_V2` and a new epoch; no observation is resampled.

### P1-B — BTC market cap

`PROSPECTIVE_BTC_MARKET_CAP_ACQUISITION_V1` (`fe0fe855...50e817`).
`existing_market_cap_producer = NONE`: `MarketCapObservation` is constructed only
inside a feature test, and `raw.generic_series` declares no market-cap series in
either its supported series types or its series definitions. The unqualified
generic-series family is not a source contract and is no longer accepted as one.

One exact identity is frozen on the repository's own point-in-time scalar-series
table: `series_id = BTC_MARKET_CAP_USD`, `series_type = market_cap`,
`unit = usd`, provider `coingecko`, daily observations on the exact UTC day start,
with the existing `NEW_REVISION_ROW_PER_RESTATEMENT` convention. `market_cap =
price x circulating supply` is considered and rejected: it is owned by no
repository authority, it needs a second supply contract, and it would make an
exogenous feature input depend on the reference identity under test, which
`SHARED_EXOGENOUS_INPUT_RULE` forbids. The contract also records the owner's own
exact-`observation_time` intersection rule, so the prospective open-interest
capture consumed by `OI_INTENSITY` must present its aggregate on the same daily
grid. POSTP1-004 must verify the named provider against the frozen semantics
before collection and fail closed — reissuing as
`PROSPECTIVE_BTC_MARKET_CAP_ACQUISITION_V2` — rather than adapting the contract
to whatever the provider publishes.

### P1-C — liquidation feed state and normalization

`PROSPECTIVE_LIQUIDATION_CAPTURE_V1` (`23212f66...3f16c8`) and
`PROSPECTIVE_LIQUIDATION_PERCENTILE_ADAPTER_V1` (`849f7843...e75d79`).
`aggregate_btc_derivatives_available_at` initialises both liquidation notionals
to `Decimal("0")` and exposes no feed-state field, so a missing feed and an
observed feed with zero events are byte-identical zeros;
`existing_aggregate_distinguishes_missing_from_empty = false` is persisted and
the existing owner is not modified. The prospective capture layer persists
`feed_status`, `event_count` and the notional pair independently, in the new
append-only `research.prospective_liquidation_feed_state` table, over the
vocabulary `OBSERVED_WITH_EVENTS`, `OBSERVED_ZERO_EVENTS`, `SOURCE_UNAVAILABLE`,
`LATE`, `INVALID`. The first two are observations — `OBSERVED_ZERO_EVENTS`
legitimately carries 0 USD before normalization — and the last three make the
required input missing and the decision not evaluable. A replay reproduces the
distinction from storage and may never re-derive `feed_status` from a zero value.

No executable owner produces `liquidation_percentile`, so one is frozen before
data. It sums both observed sides, runs on one observation per fully observed
canonical UTC day, and inherits the repository's single existing percentile
convention — the midrank of a prior-only half-open window, implemented
identically in the volatility and positioning owners — with the 730-day window
and 365 minimum prior observations of `volatility_percentile`, the only
percentile already co-consumed by `calculate_orderliness_score`. The adapter
adds no new binding warmup and `calculate_orderliness_score` is unchanged.

### P2 — warmup

`750 calendar days` is withdrawn as the exact owner-derived warmup. It added a
730-day *eligible trailing window* to a 20-day upstream window as if both were
required populated histories, then used the sum as an elapsed-time evaluability
test. Three quantities are now frozen separately for all 33 features:

| quantity | meaning |
| --- | --- |
| `rolling_window_span` | the eligible trailing window an owner searches |
| `minimum_observation_count` | qualifying observations required inside it |
| `minimum_contiguous_history_to_first_evaluable` | a `PLANNING_ESTIMATE_NOT_EVALUABILITY_AUTHORITY` value only |

For `VOL_PERCENTILE_2Y` the owner-derived values are a 730-day half-open
`[t - 730d, t)` window, 365 prior `RV_20` observations inside it, and an upstream
requirement of 21 contiguous daily closes per `RV_20`. With contiguous daily
observations it therefore first defines at **386 contiguous daily sessions**
(385 elapsed calendar days), pinned by a synthetic fixture against the
production owner. Evaluability is the owner's rule — enough qualifying
observations inside the applicable trailing window and every upstream
initialization satisfied — never `elapsed_days >= a hardcoded longest warmup`.
Composites inherit their components' predicates and invent no window.

### POSTP1-001R2 implementation notes

- Both failed definition hashes, their implementation commits and their failed
  review classifications remain inside the corrected definition's lineage as
  explicitly non-authoritative pre-data history. Neither opened a collection
  epoch.
- The corrected input-coverage artifact proves all 33 frozen features close
  mechanically, `OI_INTENSITY` and `OI_INTENSITY_PERCENTILE_180D` now naming the
  frozen market-cap source contract rather than a generic family.
- Everything the repeat review passed is preserved unchanged: the stop-event
  taxonomy and its `NOT_CLASSIFIABLE` / gap-through / one-hour-contiguity rules,
  the control-reference stop anchor, `TRADE_ACTION_COMPARISON_OWNER_V1`,
  `TRADE_ELIGIBILITY_COMPOSITE_OWNER_V1`, and the risk-size definition
  (`position_notional`, `abs(candidate - control) / control`, nearest-rank p95).
- The accepted consequence of a divergence-preserving design is that after
  portfolio divergence, action and eligibility disagreement may persist across
  many subsequent slots. That is expected sensitivity evidence and is never a
  reason to outcome-filter a denominator; no universe predicate reads a
  comparison outcome.
- POSTP1-001R2 selects no sufficiency minimum and authorizes no collection.

### POSTP1-002R2 outcome

The third independent xHigh review of `40e37067...c9862` returned
`FAIL — MARKET CAP SOURCE CONTRACT INVALID` /
`PROSPECTIVE_PROTOCOL_REQUIRES_FIX`. The hash and all fifteen child hashes
recompute exactly, both predecessor hashes remain explicit non-authoritative
pre-data lineage, and direct comparison with `V2_APPROVAL_GATES` finds zero
threshold, direction, hard-role or metric-intent changes. The stop, action,
eligibility, risk-size, warmup and sufficiency-sequencing contracts also retain
their reviewed behavior. Three acquisition blockers nevertheless prevent
certification:

- **P1-A — the frozen CoinGecko daily market-cap observation is unavailable at
  the decision that requires it.** The corpus schedules a daily decision at bar
  close plus five minutes and forbids OI-intensity from using an earlier
  market-cap day. CoinGecko documents its 00:00 UTC daily point as available at
  00:35 on the following UTC day, thirty minutes after that decision. See the
  official [`/coins/{id}/market_chart/range` documentation](https://docs.coingecko.com/reference/coins-id-market-chart-range)
  and [`/coins/{id}/history` documentation](https://docs.coingecko.com/reference/coins-id-history).
  CoinGecko also documents same-day and next-day historical market caps as
  provisional, with scheduled restatements through day + 2 and no API finality
  field; see its [historical-market-cap revision policy](https://support.coingecko.com/hc/en-us/articles/61976309053337-Why-do-historical-market-cap-values-change-shortly-after-a-date-then-settle).
  The frozen rule that `available_at` is the instant the provider first
  published the point is not obtainable from the payload, and the protocol
  freezes no polling/retrieval schedule capable of producing a deterministic
  substitute. Satisfying the source would require a new observation/decision,
  staleness or acquisition rule, not a uniquely mechanical review fix.
- **P1-B — the CVD source and gap contract is not complete.** The spot venue
  list is concrete, but the perpetual venue/instrument universe and the actual
  spot/perpetual provider identities are deferred to a future collection epoch,
  so changing them cannot move this protocol hash. More importantly, the
  contract says a missing common timestamp contributes no observation to the
  count-based window. The production owner has no grid or spacing check, and a
  synthetic 22-hour sequence with the interior 20:00 spot observation missing
  still produces a complete feature at 21:00 from 21 non-contiguous common
  observations. The prospective grid therefore is not enforced before the
  historical owner as this freeze requires.
- **P1-C — liquidation coverage cannot distinguish a complete expected feed
  from partial provider/instrument coverage.** The new status vocabulary
  correctly keeps `OBSERVED_ZERO_EVENTS` separate from unavailable, late and
  invalid states, but the capture contract freezes neither an actual provider
  nor an expected instrument universe. Persisting a provider, instrument,
  `event_count` and source-record digest on an observed row cannot prove that
  every expected feed was present for the interval. A partial feed can
  therefore be labelled affirmatively observed and converted to numeric
  notional without a hash-bound coverage census.

No review fix was made because each blocker requires a new, explicit pre-data
acquisition decision and a newly frozen hash. POSTP1-003 may not begin. No
qualifying observation was collected, no real Stage-B aggregate was evaluated,
no BTC-019 sealed path was accessed, and collection remains unauthorized.

## POSTP1-001R3 — `CORRECT_SOURCE_COVERAGE_AND_REFREEZE_CORPUS_V1`

**Status:** `COMPLETE / FAILED FOURTH INDEPENDENT xHIGH REVIEW / SUPERSEDED PRE-DATA BY POSTP1-001R4`
**Dependencies:** POSTP1-001R2 implementation and POSTP1-002R2 failed review
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Review model:** fourth independent xHigh review of the exact corrected hash
**Owner module:** `btc_predictor/research/prospective_integration_corpus.py`
**Artifacts:** `prospective_evidence/prospective_integration_corpus_v1/`

### Scope

Correct only the three POSTP1-002R2 acquisition blockers before any collection:

1. freeze a CoinGecko polling, availability, revision-selection and decision-
   binding rule that consumes only a named observation known to have been
   retrieved before the decision, without treating provider publication time as
   observable and without falling back beyond the exact expected source date;
2. freeze concrete spot/perpetual CVD providers and instruments and enforce the
   exact contiguous 21-hour prospective grid before the historical observation-
   count feature owner; and
3. freeze one complete liquidation provider/instrument census whose affirmative
   coverage predicate separates an observed zero-event interval from a partial
   or absent feed.

The correction may add deterministic reference selectors/classifiers needed to
make these contracts executable, but it must not implement the POSTP1-004
network collectors, migrations or decision-snapshot pipeline. It may not alter
Phase-1 feature formulas, V2 Stage-B gates, stop/action/eligibility/risk
semantics, sufficiency minima, BTC-019, V3, certified V1, V4, V5 or EPIC T.

### Acceptance criteria

- CoinGecko's official 00:35 UTC daily availability and documented day + 2
  restatements are represented honestly. Collection uses a fixed post-cache
  polling schedule; `available_at` is the locally observable successful-response
  completion instant, never an inferred provider publication instant.
- A deterministic decision rule names exactly one required market-cap
  observation date. It is the newest date from the latest completed scheduled
  poll cycle, and absence of that exact date is not replaced by an older value.
- An executable PIT selector passes at most one latest-available market-cap
  revision per observation time to `open_interest_intensity`; historical
  revisions are never averaged together.
- CVD uses exact, hash-bound exchange-native public sources, spot instrument and
  perpetual instrument. Units, source identifiers, event timestamps, taker-side
  meaning, event inclusion and interval completion evidence are explicit.
- The CVD adapter accepts exactly the current hour and its 20 immediately prior
  UTC hours for both market types. An interior gap remains non-evaluable until
  it has aged out of that contiguous window; later observations cannot compress
  it away.
- Liquidation capture binds one expected provider/instrument universe and a
  complete-interval predicate. Disconnects, sequence gaps, heartbeat gaps,
  invalid events, late finalization and unexpected source identities cannot be
  labelled `OBSERVED_ZERO_EVENTS`.
- Synthetic tests pin market-cap decision boundaries and revision selection,
  CVD provider/grid behavior, complete/partial/zero liquidation states, child-
  and top-level hash movement, gate parity and historical authority immutability.
- The third failed hash remains explicit non-authoritative lineage. No
  qualifying observation is collected, no real Stage-B aggregate is evaluated,
  and collection remains unauthorized pending the fourth review, POSTP1-003 and
  POSTP1-004 reviews.

### POSTP1-001R3 implementation notes

Implementation commit `f54025690975047c9c859567303088a5059f342e`
refreezes `PROSPECTIVE_INTEGRATION_CORPUS_V1` at:

```text
e60a951476afb41437347220e7ab043ed6261cc03489da379adfca915c9a7dca
```

- Market cap is the exact CoinGecko `/coins/bitcoin/history` response field
  `market_data.market_cap.usd`. A UTC cycle polls at 00:45, 00:50 and 00:55,
  ends at 00:56, and requeries poll-day minus 1, 2 and 3. `available_at` is the
  locally observed successful-response completion instant. Before 00:56 a
  decision uses the prior cycle; afterwards it uses the current cycle. The
  required observation is exactly poll-day minus 1, with no older fallback.
  `ProspectiveMarketCapObservation` retains the exact series, provider, source,
  revision and response digest; the PIT selector emits only the latest
  available revision per timestamp to the historical owner, preventing its
  duplicate-timestamp average from blending revisions.
- CVD is frozen to Kraken spot WebSocket v2 `BTC/USD` and Kraken Futures
  WebSocket v1 `PI_XBTUSD`, a verified tradeable 1 USD inverse perpetual.
  Provider taker side owns the sign; event timestamps, included futures trade
  types, exact-hour bucketing, source IDs and completion evidence are explicit.
  `ProspectiveCvdAggregateObservation` retains provider, instrument, revision
  and a completion-evidence digest. Its selector passes exactly one latest
  revision for both markets over the current hour plus the 20 immediately prior
  hours; an incomplete or missing interior hour remains missing.
- Liquidation capture uses only liquidation-typed events from the same Kraken
  Futures `PI_XBTUSD` feed. Sell maps to long liquidation, buy to short, and
  notional is quantity times the 1 USD contract size. The executable interval
  classifier requires pre-start acknowledgement, continuous WebSocket and
  heartbeat coverage through close, no sequence gap or invalid/conflicting
  event, a consistent unique-UID census and timely local finalization.
  `OBSERVED_ZERO_EVENTS` is therefore possible only for a complete empty
  census; partial, late and invalid evidence carries null notionals.
- All three failed hashes remain non-authoritative, pre-data lineage. Phase-1
  feature formulas, all 39 V2 gates, stop/action/eligibility/risk contracts,
  sufficiency sequencing, V3, certified V1, V4, V5 and EPIC T are unchanged.
  Collection remains unauthorized and no qualifying observation or real
  Stage-B outcome was produced.
- Validation: 160 focused tests, 1,283 selected source/feature/authority
  regressions and the complete 4,600-test Python 3.12.14 suite pass with
  `RuntimeWarning` promoted to an error. `compileall`, scoped diff checks,
  artifact restore/reproduction, 15-child binding, V2 gate parity and direct
  immutable V3/certified-V1/V4/V5 recomputation all pass.

### POSTP1-002R3 review outcome

**Status:** `COMPLETE / FAIL`
**Result:** `FAIL — CORRECTED PROSPECTIVE PROTOCOL INVALID`
**Classification:** `PROSPECTIVE_PROTOCOL_REQUIRES_FIX`

The fourth independent xHigh review rejected exact hash
`e60a951476afb41437347220e7ab043ed6261cc03489da379adfca915c9a7dca`
on four P1 acquisition-integrity findings:

1. CoinGecko request/response observation identity was not reproducibly bound;
2. Kraken spot/perpetual CVD stream completeness was not mechanically
   reproducible;
3. Kraken liquidation zero/completeness and the daily 24-hour census were not
   mechanically reproducible; and
4. scientifically material locally observed timestamps lacked governed local-
   clock integrity.

The review passed the existing source/instrument/event semantics, liquidation
direction and notional, contiguous CVD selector, percentile adapter, 33-feature
coverage, Stage-B parity and previously frozen stop/action/eligibility/risk/
warmup semantics. No observation was collected under the failed hash.

## POSTP1-001R4 — `HARDEN_PROSPECTIVE_SOURCE_COMPLETENESS_AND_REFREEZE_CORPUS_V1`

**Status:** `COMPLETE / FAILED FIFTH INDEPENDENT xHIGH REVIEW / SUPERSEDED PRE-DATA BY POSTP1-001R5`
**Dependencies:** POSTP1-001R3 implementation and POSTP1-002R3 failed review
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Review model:** fifth independent xHigh review of the exact corrected hash
**Owner modules:** `btc_predictor/research/prospective_integration_corpus.py`,
`btc_predictor/research/prospective_source_integrity.py`
**Artifacts:** `prospective_evidence/prospective_integration_corpus_v1/`

### Scope and acceptance criteria

Correct only the four POSTP1-002R3 findings before collection:

- bind every CoinGecko observation to one immutable `YYYY-MM-DD` request,
  exact response bytes, exact case-sensitive `bitcoin`/`btc` identity, positive
  finite USD payload, acquisition hash and usable request/response clock
  evidence; derive `observation_time` solely from that requested date;
- derive Kraken hourly completeness from one uninterrupted, pre-start
  acknowledged `SOURCE_STREAM_EPOCH_V1`, collector-owned monotonic ping/pong
  liveness, collector-health counters, clock integrity and an exact event
  census; never stitch epochs or assume undocumented cross-reconnect sequence
  continuity;
- derive liquidation zero/positive states from that same Futures evidence and
  admit a daily value only from the exact 24 expected UTC hourly identities,
  with every hour complete and no duplicate identity; and
- bind scientific local timestamps to `PROSPECTIVE_CLOCK_INTEGRITY_V1`, with
  synchronized UTC offset and uncertainty each at most one second and a
  monotonic/wall cross-check for material clock steps.

The correction must preserve all passed R3 protocol areas, all eight Stage-B
gate values and intent, Phase-1 formulas, BTC-019 terminality and immutable V3,
certified V1, V4 and V5 hashes. It must implement neither persistent collection
nor sufficiency governance and must authorize no collection.

### POSTP1-001R4 implementation notes

Implementation commit `b813365c39d0423babe17caeabf85e7b7473de09`
refreezes `PROSPECTIVE_INTEGRATION_CORPUS_V1` at:

```text
fd946a091d9e1944163a78d331c31c518de2f21a35707a32141443d05f9bedff
```

- Four failed hashes are retained with `authoritative = false`,
  `qualifying_observations_collected = false` and
  `superseded_before_collection = true`, including R3 hash
  `e60a9514...a7dca` and implementation `f5402569...f342e`.
- `CoinGeckoMarketCapRequest` persists the exact serialized query, scheduled and
  actual timing, HTTP status, request/response digests, collector/acquisition
  identity and clock bindings. `COINGECKO_MARKET_CAP_RESPONSE_VALIDATION_V1`
  rejects wrong or duplicate identity/schema fields and nonpositive/nonfinite
  USD values. `ProspectiveMarketCapObservation` independently revalidates the
  bound response and exposes no caller-supplied observation-time/value/provider
  constructor path.
- `SOURCE_STREAM_EPOCH_V1` defines exact start/end rules and reconnect as a new
  epoch. `STREAM_LIVENESS_POLICY_V1` freezes 30-second collector pings, a
  10-second pong timeout and 40-second maximum liveness gap on monotonic time.
  Kraken spot `trade_id` remains an event identity, while Futures `seq` is
  scoped to one subscription epoch with no undocumented cross-reconnect rule.
- `CVD_INTERVAL_COMPLETENESS_V1` reconstructs both legs from their epoch,
  liveness, health, clock and sorted/deduplicated event objects. The 21-hour
  selector admits only exact complete common hours and cannot substitute an
  older hour or a second epoch.
- `LIQUIDATION_INTERVAL_COMPLETENESS_V1` reuses the Futures completeness owner.
  Only a complete empty census produces `OBSERVED_ZERO_EVENTS`; partial,
  late or invalid evidence produces no numeric value.
  `LIQUIDATION_UTC_DAY_CENSUS_V1` requires exactly 24 ordinary UTC hours,
  rejects duplicates and deterministically sums complete hours in a fixed
  Decimal context. The accepted percentile adapter is unchanged.
- Seven new hash-bound child artifacts cover clock integrity, stream epoch,
  stream liveness, CoinGecko response validation, CVD completeness,
  liquidation interval completeness and liquidation daily census. The parent
  now binds 22 child definitions, and the schema exposes the underlying
  request, response, clock, epoch, liveness, health, event and census records.
- Validation: 196 focused tests, 1,838 selected source/feature/PIT/lifecycle/
  backtest/authority regressions, and the complete 4,636-test Python 3.12.14
  suite pass with `RuntimeWarning` promoted to an error. Artifact restoration,
  `compileall`, scoped `git diff --check`, all eight gate-parity checks and
  immutable V3/certified-V1/V4/V5 recomputation pass.
- No persistent collector, migration, qualifying observation, real Stage-B
  aggregate or sufficiency minimum was created. BTC-019 and its sealed sample
  remain untouched. Classification is
  `PROSPECTIVE_INTEGRATION_CORPUS_READY_FOR_FIFTH_XHIGH_REVIEW`.

### POSTP1-002R4 review outcome

**Status:** `COMPLETE / FAIL`
**Result:** `FAIL — CORRECTED PROSPECTIVE PROTOCOL INVALID`
**Classification:** `PROSPECTIVE_PROTOCOL_REQUIRES_FIX`

The fifth independent xHigh review rejected exact hash
`fd946a091d9e1944163a78d331c31c518de2f21a35707a32141443d05f9bedff`
on four P1 pre-data source-integrity findings:

1. CoinGecko validation hashes exact response bytes in memory but the frozen
   schema persists neither those bytes nor the clock-interval record needed to
   replay validation. The executable validator also admits a response taking
   longer than the frozen 45-second timeout, and the schema has no unambiguous
   representation for the required timeout-attempt audit rows.
2. Clock intervals do not require the same collector host and process at both
   ends, and the frozen protocol specifies no health-renewal cadence or maximum
   clock-record age. The persistence contract retains only hashes for material
   interval evidence and cannot independently reconstruct the cross-check.
3. Stream liveness does not cross-check the wall interval duration against its
   monotonic interval. Source events are not required to have arrived by
   finalization or decision time, and the schema does not persist enough of the
   epoch, interval, health and clock evidence to reproduce completeness. Frozen
   Kraken metadata also has no runtime revalidation/fail-closed rule.
4. The liquidation daily reducer validates only each hourly record's surface
   fields and self-digest; it does not resolve and revalidate the cited
   completeness evidence. An incomplete hour can therefore be relabelled as
   `OBSERVED_ZERO_EVENTS`, rehashed and admitted to a `COMPLETE` daily zero.

Independent adversarial probes demonstrated materially different conforming
collector outcomes and a missing-evidence-to-favourable-evidence path. The
review nevertheless reproduced the parent hash and all 22 child hashes,
confirmed all 22 parent bindings and four failed predecessor lineage rows,
verified zero changes to the eight Stage-B gates, and passed the previously
accepted warmup, stop/action/eligibility/risk, 33-feature coverage, decimal,
ordering and hash determinism areas. Validation passed 196 focused tests,
3,346 selected source/feature/PIT/lifecycle/backtest/authority regressions and
the complete 4,636-test Python 3.12.14 suite with `RuntimeWarning` promoted to
an error. No qualifying observation was collected, no persistent collection
started, no real Stage-B aggregate was evaluated, and BTC-019 and its sealed
sample remained untouched. POSTP1-003, POSTP1-004 and collection remain
unauthorized pending a corrected successor protocol and its independent review.

## POSTP1-001R5 — `MAKE_PROSPECTIVE_SOURCE_EVIDENCE_REPLAYABLE_AND_REFREEZE_CORPUS_V1`

**Status:** `COMPLETE / PASSED SIXTH INDEPENDENT xHIGH REVIEW`
**Dependencies:** POSTP1-001R4 implementation and POSTP1-002R4 failed review
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Review model:** sixth independent xHigh review of the exact corrected hash
**Owner modules:** `btc_predictor/research/prospective_integration_corpus.py`,
`btc_predictor/research/prospective_source_integrity.py`
**Artifacts:** `prospective_evidence/prospective_integration_corpus_v1/`

### Scope and acceptance criteria

Correct only the four POSTP1-002R4 P1 findings before collection, under one new
governing principle: **scientific surface records are not authorities**. Every
derived or surface row must resolve its complete immutable evidence graph —
resolve the referenced evidence, recompute its digest, validate its full
semantics, verify cross-record identity, and only then derive the scientific
value or status. A `record_sha256`, `completion_evidence_sha256`,
`request_sha256` or `response_sha256` is an identity and integrity check and
never a replacement for the referenced evidence.

- P1-A: make CoinGecko provenance replayable. Every scheduled attempt is a
  first-class persistable record regardless of outcome; the 45-second HTTP
  timeout is enforced mechanically from monotonic elapsed time; timeout and
  other non-success attempts are representable without fabricated response
  fields; exact raw response bytes are persisted and reverified on replay.
- P1-B: bind clock evidence to one explicit monotonic domain, freeze a clock
  health renewal and freshness contract pre-data, and persist every material
  clock record rather than only its hash.
- P1-C: cross-bind wall and monotonic interval coverage, bound source-event
  `received_at` by interval finalization and decision time, persist the full
  epoch, liveness, collector-health, event and metadata evidence graph, and
  fail closed on PI_XBTUSD runtime metadata drift.
- P1-D: resolve and independently revalidate the cited hourly completeness
  evidence in the liquidation daily reducer instead of trusting a
  caller-rehashable hourly surface row.

The correction must preserve all passed R4 protocol areas, all eight Stage-B
gate values and intent, the 33-feature inventory, warmup/evaluability, the stop
and action/eligibility/risk owners, Phase-1 formulas, BTC-019 terminality and
the immutable V3, certified V1, V4 and V5 hashes. It must implement neither
persistent collection nor sufficiency governance and must authorize no
collection.

### POSTP1-001R5 implementation notes

Implementation commit `428356665dff0985cf8b1c379f6f18bf6cc5bac1`
refreezes `PROSPECTIVE_INTEGRATION_CORPUS_V1` at:

```text
8915d991fde536450a959a350f1a619544289ea0b9544f308b184cf7fbfac7d7
```

- Five failed hashes are retained with `authoritative = false`,
  `qualifying_observations_collected = false` and
  `superseded_before_collection = true`, including R4 hash `fd946a09...bedff`,
  implementation `b813365c...b7473de09` and review `c61b16cb...39f2ef5f1`.
- `COINGECKO_MARKET_CAP_REQUEST_ATTEMPT_V1` makes every scheduled attempt
  persistable over the outcome vocabulary `SUCCESS`, `TIMEOUT`, `HTTP_ERROR`,
  `TRANSPORT_ERROR`, `INVALID_RESPONSE`, `CLOCK_INVALID` and `CYCLE_CUTOFF`.
  `http_status`, `raw_response_bytes`, `response_sha256` and the market-cap
  value are nullable or absent per outcome, so a timeout row needs no
  fabricated status, empty body or zero value. Scientific success requires a
  mechanically derived `monotonic_elapsed_seconds <= 45`: 45.000 is admitted
  and 45.001 is not, and the 00:56 cycle cutoff remains a separate independent
  bound. Exact response bytes are persisted as `BYTEA`, and replay reverifies
  `sha256(raw_response_bytes) == response_sha256`, reparses the bytes,
  rechecks `id == bitcoin` and `symbol == btc`, requires a finite positive
  USD value, and derives `observation_time` from the persisted validated
  requested date, so a response reattached to `D+1` is refused.
- `PROSPECTIVE_CLOCK_INTEGRITY_V1` now carries a monotonic domain identity of
  `collector_host_id`, `collector_process_id`, `process_start_identity` and
  `boot_id`. Two anchors used for one duration must share that identity, so
  cross-host or cross-process subtraction refuses. Elapsed time is recomputed
  from the anchors rather than trusted from a caller field. Wall and monotonic
  elapsed must agree within one second, so a 3600-second wall hour backed by 20
  monotonic seconds refuses. Health polling is frozen at 30 seconds with a
  maximum record age of 40 seconds and a maximum renewal gap of 40 seconds,
  aligned with the existing 30-second stream-liveness cadence; a one-hour
  interval needs valid same-domain observations covering the whole interval and
  its finalization path.
- `KRAKEN_FUTURES_INSTRUMENT_METADATA_VALIDATION_V1` freezes `symbol`
  `PI_XBTUSD`, `type` `futures_inverse`, `underlying` `rr_xbtusd`,
  `contractSize` 1 USD and `tradeable` true, validated no more than five
  minutes before each exact UTC hour and revalidated at or after interval close
  but no later than, and no more than five minutes before, finalization. Any
  material drift makes the hour
  `INVALID / REQUIRED_INPUT_MISSING`, with no silent contract-size recompute
  and no instrument substitution.
- Source events persist both provider `event_time` and clock-validated local
  `received_at`. An interval finalized at `F` admits only `received_at <= F`,
  and decision-time use additionally requires the aggregate `available_at <= D`.
  Revisions are append-only: a late event produces a new revision with a later
  `available_at` and can never rewrite a closed one, so replay of an earlier
  decision keeps using the earlier revision.
- `SCIENTIFIC_EVIDENCE_RESOLVER_V1` freezes the transitive replay order — load
  the exact persisted record, recompute the digest, validate schema and
  version, resolve every material reference, re-run the owner predicate, verify
  cross-record interval, provider, instrument, epoch and clock identity, and
  compare every surface field with the replay-derived field. Missing,
  substituted or digest-only evidence refuses. The liquidation hourly row
  therefore derives `feed_status`, `event_count` and notionals from evidence, so
  a correctly rehashed `OBSERVED_ZERO_EVENTS` surface row over an incomplete
  hour cannot enter a daily zero, and `LIQUIDATION_UTC_DAY_CENSUS_V1` repeats
  the same transitive replay for all 24 exact expected UTC hours.
- The schema now freezes
  `research.prospective_scientific_evidence_record` as the exact
  content-addressed authority for every material normalized evidence object.
  It persists canonical payload bytes, record kind and schema version; the
  typed evidence tables are query/index projections only. Surface CVD and
  market-cap observations carry explicit schema versions and are reconstructed
  in full during replay, so a correctly rehashed row with an invalid revision
  or ingestion timestamp is refused.
- Three new hash-bound child artifacts cover the CoinGecko request attempt,
  the Kraken Futures runtime metadata validation and the scientific evidence
  resolver. The parent mechanically enumerates and binds 25 child definitions;
  the count is derived rather than asserted, and no R4 child-count prose
  survives.
- The accepted percentile adapter is unchanged: a 730-day prior eligible
  window, at least 365 prior valid complete daily observations and midrank,
  with an incomplete day treated as missing and never as zero. The 21-hour CVD
  contiguity rule is unchanged and every hour is now independently replayable.
- Validation passed 220 focused tests, 3,800 selected source/feature/PIT/
  lifecycle/backtest/authority regressions and the complete 4,660-test Python
  3.12.14 suite with `RuntimeWarning` promoted to an error. Artifact
  regeneration, all 25 parent bindings, `compileall` and scoped
  `git diff --check` also pass.
- No persistent collector, migration, qualifying observation, real Stage-B
  aggregate or sufficiency minimum was created. BTC-019 and its sealed sample
  remain untouched. Classification is
  `PROSPECTIVE_INTEGRATION_CORPUS_READY_FOR_SIXTH_XHIGH_REVIEW`.

### POSTP1-001R5 frozen dependency order

```text
POSTP1-001R5 CORRECTED PROTOCOL 8915d991...fbfac7d7
  -> SIXTH INDEPENDENT EXACT-HASH XHIGH REVIEW (POSTP1-002R5)
  -> POSTP1-003 SUFFICIENCY GOVERNANCE
  -> INDEPENDENT XHIGH REVIEW OF THE EXACT SUFFICIENCY HASH
  -> POSTP1-004 COLLECTOR/SCHEMA IMPLEMENTATION
  -> INDEPENDENT POSTP1-004 IMPLEMENTATION REVIEW
  -> PROSPECTIVE COLLECTION
```

The sixth independent review passed on this exact hash and made POSTP1-003
dependency-satisfied. POSTP1-003's later exact-hash review failed, so POSTP1-004
and collection remain blocked pending corrected sufficiency governance and its
review, followed by the POSTP1-004 implementation review. BTC-019 does not
reopen and Epic T remains closed.

### POSTP1-002R5 — sixth independent exact-hash xHigh review

**Status:** `COMPLETE / PASS`
**Dependency:** POSTP1-001R5 implementation commit
`428356665dff0985cf8b1c379f6f18bf6cc5bac1`
**Review target:** exact protocol hash
`8915d991fde536450a959a350f1a619544289ea0b9544f308b184cf7fbfac7d7`
**Review model:** independent GPT-5.6 Sol — Extra High (xHigh)

The review independently reproduced the parent and all 25 mechanically
enumerated child hashes, verified all 25 parent bindings, replayed the complete
CoinGecko, clock, stream/CVD, runtime-metadata and liquidation evidence graphs,
and reran the P1-A through P1-D adversarial boundaries. It also verified zero
Stage-B threshold/direction/hard-role/intent changes, retained failed lineage,
no sufficiency-minimum selection, no collection, and no BTC-019 sealed access.
PASS makes POSTP1-003 dependency-satisfied; POSTP1-004 and collection remain
blocked by their later required reviews.

### POSTP1-002R5 review result

The sixth independent GPT-5.6 Sol xHigh review returned `PASS` /
`PROSPECTIVE_PROTOCOL_CERTIFIED_FOR_SUFFICIENCY_GOVERNANCE` for implementation
`428356665dff0985cf8b1c379f6f18bf6cc5bac1`, documentation handoff
`933f0bce363779d8b68a75895d157290e821240d`, and exact protocol hash
`8915d991fde536450a959a350f1a619544289ea0b9544f308b184cf7fbfac7d7`.

Review fix `ab3b353e344465966da321af02b08f6fe28213f5` closed two uniquely
mechanical enforcement gaps without changing any frozen protocol semantics or
artifact hash:

- stream collector-health and epoch-establishment health must be PIT-valid,
  share the epoch's explicit monotonic domain and resolve inside the interval's
  clock evidence; clock/metadata Boolean schema fields now reject truthy
  non-Booleans;
- the CVD 21-hour and CoinGecko revision selectors must replay their persisted
  surface and complete transitive evidence graph through
  `SCIENTIFIC_EVIDENCE_RESOLVER_V1` before producing historical-owner inputs.

After the fix, deletion of any tested clock, epoch, liveness,
collector-health, metadata, completeness or source-event record refuses, as do
wrong-hour/provider/instrument/epoch/domain substitutions and rehashed
scientific surfaces. Exact CoinGecko bytes, request/date identity, the inclusive
45.000-second boundary, the 45.001-second refusal, append-only PIT revisions,
future-received event exclusion, the 24-hour liquidation census and the
incomplete-hour rehash attack all replay fail closed. Arbitrary non-UTF-8 bytes
round-trip through the tagged canonical content representation without
confusing the provider-byte digest with the canonical-record digest.

The review independently recomputed V3 `4232e886...bf71a`, certified V1
`8e6254e0...c7ffe7`, V4 `670ff12d...3f501`, V5 `95e43ee1...775a89`, the
prospective parent and all 25 children. All 25 children remain parent-bound and
all 25 semantic mutation probes moved both child and parent hashes. The five
failed predecessors remain explicitly non-authoritative and pre-data. Direct
comparison with `reference_composite_v2.V2_APPROVAL_GATES` found zero threshold,
direction, hard-role or metric-intent changes.

Validation passed 230 focused replayability tests, 2,352 selected
source/feature/PIT/lifecycle/paper/backtest/price-lineage/authority regressions,
and the complete 4,670-test Python 3.12.14 suite with `RuntimeWarning` promoted
to an error. Clean-directory artifact regeneration, hash-seed/CWD/fresh-process
reproduction and `compileall` pass. Scoped `git diff --check` passes; the
repository-wide command reports only the unrelated pre-existing trailing blank
line in `prompts/review_epic.md`, which this review did not modify.

No qualifying observation was collected, no persistent collection began, no
real Stage-B aggregate was evaluated, no sufficiency minimum was selected, and
the BTC-019 sealed sample was neither collected nor opened. PASS authorizes
only POSTP1-003 sufficiency governance; it does not authorize POSTP1-004 or
prospective collection.

## POSTP1-003 — `PROSPECTIVE_INTEGRATION_EVIDENCE_SUFFICIENCY_GOVERNANCE_V1`

**Status:** `COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH REVIEW / REQUIRES PRE-DATA CORRECTION`
**Dependency:** POSTP1-002R5 PASS on certified corpus hash
`8915d991fde536450a959a350f1a619544289ea0b9544f308b184cf7fbfac7d7`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Review model:** independent xHigh review of the exact sufficiency-governance
hash
**Owner module:**
`btc_predictor/research/prospective_integration_evidence_sufficiency.py`
**Artifacts:**
`prospective_evidence/prospective_integration_evidence_sufficiency_governance_v1/`

### Scope and acceptance criteria

Freeze, before collection, the evidence-quantity rules and blind stopping point
for exactly the eight prospective Stage-B metrics. Threshold, direction, hard
role, intent, universe, numerator, denominator and exclusion semantics remain
owned by the certified corpus and immutable historical gates. A successful
implementation must bind the certified corpus hash, recover zero semantic gate
changes, select every minimum without observed outcomes, require complete slot
accounting, define one outcome-blind earliest cutoff and freeze the evaluation
corpus there. POSTP1-004, collection and BTC-019 remain unauthorized.

### POSTP1-003 implementation notes

Implementation commit `90a0252744f333e2168ad3904efbc1ec14c5693e` freezes
`PROSPECTIVE_INTEGRATION_EVIDENCE_SUFFICIENCY_GOVERNANCE_V1` at:

```text
3f51c4d9d8f14689b3f6c863e1731a6ef170b9764162b79bd56cc369af4ae2c7
```

- Eight mechanically enumerated semantic children are bound by the parent.
  Direct import from `reference_composite_v2.V2_APPROVAL_GATES` and the
  certified corpus produces zero threshold, direction, hard-role or
  metric-intent changes.
- The common finite-rate rule is the uncorrected two-sided 95% Wilson
  capability floor at `z = 1.959963984540054235631`. It derives minima of 381
  for `gap_through_stop_consensus_agreement_rate`, 73 for
  `isolated_venue_stop_suppression_rate`, 189 for
  `regime_classification_disagreement_rate`, and 381 for each of setup, action
  and eligibility disagreement. Every finite boundary is pinned at `n-1` and
  `n` through the repository Wilson owner.
- The inherited exact
  `cross_market_confirmed_stop_preservation_rate >= 1.0` boundary has no finite
  Wilson capability denominator: for every finite positive `n`,
  `WilsonLower(n,n) = n/(n+z^2) < 1`. The governance records that theorem
  instead of rounding it away and freezes the smallest positive denominator,
  1, under
  `EXACT_POINT_RATE_BOUNDARY_IDENTIFIABILITY_EXCEPTION_V1`. This is explicitly
  an estimator-definedness exception, not a confidence claim, and the inherited
  point-rate performance gate remains exactly `>= 1.0`.
- The non-binomial risk-size minimum is 20, the first sample size for which
  nearest-rank p95 selects rank 19 rather than the sample maximum and leaves one
  observed tail value above the selected order statistic. No distribution,
  interpolation or bootstrap rule is introduced.
- Coverage freezes 100% scheduled post-warmup slot accounting and zero
  unaccounted slots. There is no separate numerical evaluability/comparability
  floor: no frozen percentage applies to these universes, their exclusions are
  candidate-neutral, and each metric must independently reach its own minimum.
  The V3 structural-pair 0.50 floor stays scoped out. Calendar duration,
  distinct-day and distinct-week minima are `NONE`; Stage-C's 90-day live
  shadow is not imported. Day/week concentration remains a persisted
  diagnostic.
- `PROSPECTIVE_STAGE_B_SUFFICIENCY_MONITOR_V1` accepts only scheduler identity,
  time, certified universe membership and disposition fields. It has no target
  numerator, agreement bit, relative-difference value, aggregate or PASS/FAIL
  input. All eight metrics plus global accounting are required, the cutoff is
  the earliest qualifying `decision_time`, later evidence cannot move the
  frozen evaluation corpus, and an evaluated epoch cannot be extended after a
  FAIL to chase a PASS.
- Validation passed 39 focused synthetic tests, 997 prospective-corpus and
  reference-lineage tests, 831 selected feature/PIT/risk/stop/portfolio
  regressions, and the complete 4,709-test Python 3.12.14 suite with
  `RuntimeWarning` promoted to an error. Clean artifact regeneration,
  Decimal/hash-seed/CWD/fresh-process reproduction, all eight child mutation
  probes, `compileall` and scoped `git diff --check` pass.
- No prospective observation was collected, no persistent collector or schema
  was started, no real numerator or Stage-B result was inspected, and no
  BTC-019 sealed path was accessed. The classification is
  `PROSPECTIVE_INTEGRATION_EVIDENCE_SUFFICIENCY_GOVERNANCE_V1_READY_FOR_XHIGH_REVIEW`.
  POSTP1-004 and collection remain blocked pending independent review of this
  exact hash; BTC-019 remains terminal and Epic T remains closed.

### POSTP1-003 independent exact-hash review outcome

**Status:** `COMPLETE / FAIL`
**Result:** `FAIL — SUFFICIENCY GOVERNANCE INVALID`
**Classification:** `SUFFICIENCY_GOVERNANCE_REQUIRES_FIX`

The independent GPT-5.6 Sol xHigh review rejected exact hash
`3f51c4d9d8f14689b3f6c863e1731a6ef170b9764162b79bd56cc369af4ae2c7`.
The hash and arithmetic reproduce: all eight mechanically enumerated children
are parent-bound; certified corpus `8915d991...fbfac7d7` and all 25 of its
children reproduce; historical threshold, direction, hard-role and intent
changes are zero; the six finite Wilson boundaries are exactly
381/73/189/381/381/381; and nearest-rank p95 first becomes non-maximum at 20.
Those facts establish mathematical definedness, not scientific sufficiency.

The review found six release-blocking pre-data defects:

1. The exact-1.0 exception permits hard certification after one successful
   cross-market event. Its Wilson lower bound is only
   `0.2065493143772373879497053966633758`; estimator definedness does not support
   the inherited claim that a robust estimator preserves genuine shared tail
   moves. No finite Wilson solution at exactly 1.0 rules out that criterion; it
   does not logically select `n=1`. A separate outcome-independent
   evidence-strength rule must be governed without changing the 1.0 performance
   threshold.
2. The risk p95 rule at `n=20` proves only that rank 19 is not the sample
   maximum and leaves one observation above it. It freezes no precision,
   repeatability or distribution-free tail-evidence claim sufficient for the
   hard Stage-B certification statement. A stricter number cannot be invented
   in review; a corrected governance must predeclare the scientific criterion.
3. Complete accounting is not usable-coverage sufficiency. A synthetic prefix
   with 7,220 of 7,601 daily opportunities not evaluable (about 95% missing)
   still reached every minimum and certified. Candidate-neutral exclusions
   prevent outcome-selected labels but do not prevent source-health or regime
   selection bias. The corrected governance must freeze a defensible coverage
   claim or explicitly narrow what certification means.
4. Count-only stop-event evidence can be concentrated in one episode: a
   conforming synthetic corpus certified with the 381 gap events in 16 UTC days,
   73 isolated events in four days and the exact-boundary event in one day.
   Persisted concentration diagnostics do not make clustered observations
   independent Wilson evidence. A corrected rule must govern the evidence unit,
   dependence/episode handling or defensible spreading criterion without
   importing an arbitrary calendar duration.
5. The executable blind monitor trusts caller-supplied `universe_member` and
   `metric_disposition` surfaces. It accepts no authoritative evidence record,
   availability time or warmup proof from which to replay those fields, so a
   hostile projection can admit an ineligible observation, relabel an exclusion
   as evaluated, admit warmup evidence or backfill a post-cutoff revision. This
   contradicts the child contract's own replay requirement and the certified
   parent's append-only PIT boundary.
6. Cutoff immutability and same-epoch failure are not statefully enforceable.
   Re-running the function with a revised pre-cutoff disposition moved the
   accepted cutoff for the same epoch; the extension helper binds only two
   timestamps and a PASS/FAIL string, while arbitrary non-empty epoch IDs and
   arbitrary syntactically valid evaluation hashes are accepted. A failed epoch
   can therefore be presented as a new epoch without the required pre-outcome
   successor governance.

The result schema also needs to bind the certified corpus and temporal-policy
identity explicitly and the blind surface must not expose cross-track
disagreement through unrestricted reason codes. These are non-blocking beside
the six P1 findings but must be closed in the correction.

Validation passed 39 focused tests, 1,136 prospective-corpus/reference-lineage/
Wilson/authority tests, 869 selected feature/PIT/risk/stop/portfolio tests and
the complete 4,709-test Python 3.12.14 suite with `RuntimeWarning` promoted to
an error. Independent exact-rational boundary calculations, 8/8 and 25/25
artifact reproduction, low-coverage/concentration/authority/revision probes,
`compileall` and scoped `git diff --check` also pass. No prospective observation
was collected, no real Stage-B outcome was inspected, and BTC-019 and its sealed
sample remain untouched. These are semantic governance defects, not mechanical
review fixes, so the failed V1 hash is preserved and a corrected pre-data
governance definition with a new hash and independent review is required before
POSTP1-004.

## POSTP1-003R1 — `CORRECT_AND_REFREEZE_PROSPECTIVE_INTEGRATION_EVIDENCE_SUFFICIENCY_GOVERNANCE_V1`

**Status:** `COMPLETE / FAILED REPEAT INDEPENDENT EXACT-HASH xHIGH REVIEW / REQUIRES PRE-DATA CORRECTION`
**Dependency:** POSTP1-003 failed review on non-authoritative hash
`3f51c4d9d8f14689b3f6c863e1731a6ef170b9764162b79bd56cc369af4ae2c7`,
with certified parent corpus
`8915d991fde536450a959a350f1a619544289ea0b9544f308b184cf7fbfac7d7`
remaining immutable
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Review model:** independent xHigh review of the exact corrected governance hash
**Owner module:**
`btc_predictor/research/prospective_integration_evidence_sufficiency.py`
**Artifacts:**
`prospective_evidence/prospective_integration_evidence_sufficiency_governance_v1/`

### Scope and acceptance criteria

Correct only POSTP1-003 review findings P1-01 through P1-06 and the associated
identity/reason-code P2 findings before collection. Preserve all eight
historical performance gates and every certified parent semantic. Separate the
historical performance denominator, raw sufficiency denominator and effective
dependence-unit count; impose outcome-independent common-rate, p95-tail,
coverage and natural evidence-unit requirements; make the blind monitor replay
content-addressed evidence rather than trust caller labels; and make the unique
initial epoch, first cutoff, frozen evidence manifest and terminal result
statefully enforceable. Retain the failed hash as non-authoritative pre-data
lineage. POSTP1-004 and collection require this exact corrected hash to pass
independent xHigh review first.

### POSTP1-003R1 implementation notes

Implementation commit `8540e80e58511818eaa2ce4d976470a405234a53` corrects and
refreezes `PROSPECTIVE_INTEGRATION_EVIDENCE_SUFFICIENCY_GOVERNANCE_V1` at:

```text
0ca7a2a8487e9c54b1b0f5ad07201ec39dfd20b328b5e09cb3b51b0de86c8242
```

- Failed predecessor `3f51c4d9...f4ae2c7` remains explicit with
  `authoritative = false`, failed review result, zero collected observations and
  `superseded_before_collection = true`. V1 is retained because that definition
  was never certified and no collection began.
- All eight gates are mechanically re-imported with zero threshold, direction,
  hard-role or metric-intent changes. The cross-market performance gate remains
  exactly `>= 1.0`; its separate common 95% / 1%-error evidence reference
  derives `n=381`, with 380 failing and 381 passing. The other six finite Wilson
  minima remain 381/73/189/381/381/381.
- Nearest-rank p95 remains unchanged. Exact rational binomial arithmetic derives
  93 as the first sample size with at least 95% probability of at least two
  population-tail hits: `n=92` gives
  `0.94786359706832297071275334555109578761521757634568497087748121876263472445581796`
  and `n=93` gives
  `0.95002420475738346021474735105078010632665901011874667478706307816526427641530659`.
- Each metric requires authoritative replay coverage `>= 0.99` by exact integer
  comparison, 100% scheduled-slot accounting and zero unaccounted slots.
  Legitimately replayed `NOT_IN_UNIVERSE` and `NOT_COMPARABLE` count as coverage;
  unavailable, invalid, late, unreplayable, reference-unavailable and warmup-
  incomplete evidence does not.
- Stop metrics count one unit per replayed control-position/active-stop lifecycle
  episode using the parent lifecycle hash chain and `active_stop_identity`.
  Daily decision metrics and risk sizing use the certified canonical UTC slot.
  Repeated rows do not inflate unit counts. There is no separate arbitrary
  calendar minimum and Stage-C's 90 days are not imported.
- The scientific API accepts only slot, content SHA and persisted epoch-
  authorization identity. It replays warmup, PIT, universe, disposition and
  dependence identity, exposes only coarse outcome-blind categories and refuses
  projection mismatches or outcome-sensitive categories.
- A real recomputing evaluation-contract SHA is required before the first
  qualifying observation. The stateful reference registry permits one
  `INITIAL_STAGE_B_EVALUATION_EPOCH`, persists the first cutoff and exact
  content-addressed evidence manifest, returns that immutable cutoff after later
  revisions, and makes PASS or FAIL terminal. Random epoch IDs and automatic
  successors are refused. POSTP1-004 must enforce this transactionally and
  persistently.
- Thirteen material children are mechanically enumerated and parent-bound.
  Required 381/93/0.99/dependence/blind-authority/epoch/cutoff mutation probes
  move their child and the top-level hash. The certified parent remains exactly
  `8915d991...fbfac7d7` with all 25 children unchanged.
- Validation passed 65 focused corrected-governance tests, 1,167 selected
  corpus/Wilson/PIT/warmup/reference/risk/stop/lifecycle regressions, and the
  complete 4,735-test Python 3.12.14 suite with `RuntimeWarning` promoted to an
  error. Artifact regeneration, hash-seed/CWD/fresh-process reproduction,
  `compileall` and scoped diff checks pass.
- No prospective observation was collected, no real Stage-B evaluation or
  numerator was inspected, BTC-019 stayed terminal and its sealed sample stayed
  untouched, and Epic T was not modified. Final classification is
  `PROSPECTIVE_INTEGRATION_EVIDENCE_SUFFICIENCY_GOVERNANCE_V1_READY_FOR_REPEAT_XHIGH_REVIEW`.
  POSTP1-004 and collection remain unauthorized pending independent review of
  this exact corrected hash.

### POSTP1-003R1 repeat independent exact-hash review outcome

**Status:** `COMPLETE / FAIL`
**Result:** `FAIL — CORRECTED SUFFICIENCY GOVERNANCE INVALID`
**Classification:** `SUFFICIENCY_GOVERNANCE_REQUIRES_FIX`

The independent GPT-5.6 Sol xHigh repeat review rejected corrected exact hash
`0ca7a2a8487e9c54b1b0f5ad07201ec39dfd20b328b5e09cb3b51b0de86c8242`.
The hash, all 13 mechanically enumerated child hashes and all parent bindings
reproduce. Certified corpus `8915d991...fbfac7d7` and all 25 children are
unchanged, the failed predecessor remains explicit non-authoritative pre-data
lineage, and direct comparison with `reference_composite_v2.V2_APPROVAL_GATES`
finds zero threshold, direction, hard-role or metric-intent changes.

The common-rate epsilon is mechanically and scientifically defensible at
`0.01`; the exact-1.0 gate remains a performance threshold of exactly `1.0`,
while 380 all-success units fail and 381 pass its separate common 95% Wilson
evidence-strength reference of `0.99`. The six finite Wilson minima remain
381/73/189/381/381/381. Exact rational p95-tail arithmetic gives
`P(n=92)=0.94786359706832297071275334555109578761521757634568497087748121876263472445581796`
and
`P(n=93)=0.95002420475738346021474735105078010632665901011874667478706307816526427641530659`;
93 distinct natural sizing opportunities is a defensible limited repeated-tail
exposure rule, not a population p95 confidence interval. Exact per-metric 0.99
coverage and complete prefix accounting also reject the synthetic 5%-coverage
case. These policies do not prove missing-at-random sampling or temporal
stationarity, but those limitations are accurately outside their narrow claims.

The review found three release-blocking defects and one associated P2 identity
defect:

1. **P1 — dependence-unit governance invalid.** The stop-unit hash includes
   both the root control-position episode and `active_stop_identity`, while the
   certified parent defines that stop identity as the active stop plus its
   transition/source identity. Three ordinary trailing-stop transitions in one
   still-open position therefore produce three distinct sufficiency units. The
   existing test explicitly expects this inflation. Hash distinctness does not
   make stop updates inside one economic position independent; 381 updates can
   satisfy a 381-unit rule without 381 independent position/risk episodes.
2. **P1 — blind evidence authority invalid.** `BlindEvidenceResolver` resolves
   a blind envelope and a newly authored
   `PROSPECTIVE_STAGE_B_BLIND_SOURCE_EVIDENCE_V1` summary, but that summary
   carries caller-populated warmup, PIT, universe, comparability and dependence
   facts and no transitive references to the certified decision, source,
   portfolio, stop or risk evidence that owns them. Changing a summary's
   `universe_member`, recomputing both content hashes and matching the declared
   projection is accepted. This violates the certified parent's rule that
   scientific surface records are not authorities.
3. **P1 — evaluation-cutoff governance invalid.** The public registry
   `freeze_cutoff` path verifies only the manifest-list digest. It does not
   verify the cutoff record hash, schema, required policy/epoch bindings,
   recomputed earliest counts or the cited evidence records. A two-field fake
   cutoff carrying an arbitrary `record_sha256` was accepted and a terminal
   PASS was then bound to that fake hash. Persisting a result also does not
   replay the frozen manifest, so later integrity invalidation of cited evidence
   is neither detected nor failed closed.
4. **P2 — evaluation-contract identity under-specified.** Epoch authorization
   verifies only that a supplied mapping's digest reproduces. An empty mapping
   plus its correct digest is accepted as an evaluation contract, leaving no
   candidate/control identity or required evaluation-contract schema behind the
   hash that the cutoff and terminal result bind.

These are scientific authority and state-contract defects, not uniquely
mechanical review fixes. Correcting the stop dependence unit or authoritative
blind graph changes hash-bound semantics, while correcting cutoff and
evaluation-contract validation must move their bound children. The failed R1
hash is therefore retained unchanged and non-authoritative. A bounded pre-data
successor governance correction with a new exact hash and another independent
review is required; no certified-parent semantic change has yet been shown
necessary.

Validation passed 65 focused R1 tests, 1,922 independently selected prospective-
corpus/Wilson/PIT/warmup/reference/risk/stop/lifecycle/portfolio regressions and
the complete 4,735-test Python 3.12.14 suite with `RuntimeWarning` promoted to an
error. Independent hash reconstruction reproduced 13/13 governance and 25/25
parent children; exact-rational arithmetic, clean-directory regeneration,
Decimal/hash-seed/CWD/fresh-process determinism, `compileall` and scoped diff
checks pass. Repository-wide `git diff --check` reports only the unrelated
pre-existing trailing blank line in `prompts/review_epic.md`, which this review
did not modify.

No prospective observation was collected, no persistent collection began, no
real Stage-B numerator or result was inspected, and BTC-019, its sealed sample
and Epic T remain untouched. POSTP1-004 and collection remain blocked.

## POSTP1-003R2 — `CLOSE_SUFFICIENCY_EVIDENCE_AUTHORITY_AND_EPOCH_ENFORCEMENT_V1`

**Status:** `COMPLETE / FAILED FINAL INDEPENDENT EXACT-HASH xHIGH REVIEW / NON-AUTHORITATIVE`
**Dependency:** POSTP1-003R1 failed repeat review on non-authoritative hash
`0ca7a2a8487e9c54b1b0f5ad07201ec39dfd20b328b5e09cb3b51b0de86c8242`,
with failed implementation `8540e80e58511818eaa2ce4d976470a405234a53` and
review documentation `1342ff9eca04d254bf17566dcc80b5796310af92`; certified parent corpus
`8915d991fde536450a959a350f1a619544289ea0b9544f308b184cf7fbfac7d7`
remains immutable
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Review model:** independent xHigh review of the exact corrected governance hash
**Owner module:**
`btc_predictor/research/prospective_integration_evidence_sufficiency.py`
**Artifacts:**
`prospective_evidence/prospective_integration_evidence_sufficiency_governance_v1/`

### Scope and acceptance criteria

Apply only the bounded pre-data corrections required by POSTP1-003R1 findings:
count every stop metric at the root control-position lifecycle episode rather
than by active-stop revision; replace caller-authored blind conclusions with a
full transitive replay of certified-parent evidence; require a strict,
scientifically identified Stage-B evaluation contract before the initial epoch;
and derive, validate, freeze and terminally revalidate the earliest cutoff and
its exact evidence manifest. Hash-bind the blind source/replay schemas,
evaluation-contract schema and cutoff replay-validation semantics. Preserve the
certified parent, all historical performance gates, the already-defended
statistical minima and exact 0.99 coverage rule. Retain both failed predecessor
hashes as non-authoritative pre-data lineage. Do not collect observations,
authorize POSTP1-004, inspect a real Stage-B numerator, reopen BTC-019 or touch
Epic T.

Acceptance requires deterministic hostile tests proving that ordinary stop
moves cannot manufacture independent units; self-rehashed blind summaries and
cross-identity substitutions cannot override certified-parent replay; empty,
under-schema or mismatched evaluation contracts cannot authorize an epoch;
caller-supplied, fabricated, early or late cutoffs cannot be frozen; frozen
evidence deletion or substitution prevents a terminal result; PASS and FAIL are
both terminal; and later evidence cannot move the first valid cutoff. The
corrected exact hash must pass a final independent xHigh review before this
ticket is DONE or POSTP1-004 becomes dependency-satisfied.

### POSTP1-003R2 implementation notes

Implementation commit `d476a16e4d87656bac39b1a925004901a19b9374`
closes the bounded findings and refreezes
`PROSPECTIVE_INTEGRATION_EVIDENCE_SUFFICIENCY_GOVERNANCE_V1` at:

```text
0c0c0f96bc68afee0cbecc285546e0721e6fc621b09354af079adffd5863c64e
```

- Failed hashes `3f51c4d9...f4ae2c7` and `0ca7a2a8...e86c8242` remain
  explicit with `authoritative = false`, zero collected observations and
  `superseded_before_collection = true`. No failed definition was rewritten.
- Stop sufficiency identity is now one content-addressed root control-position
  lifecycle episode. The complete certified control state/action chain and
  current active-stop membership are replayed, but `active_stop_identity` is
  excluded from the dependence-unit hash. Stop revisions in one open position
  remain one unit; exit/re-entry creates a new root episode.
- The monitor accepts only slot, certified-parent manifest hash and persisted
  epoch-authorization hash. Strict content-addressed manifests transitively
  resolve warmup, PIT/source/quality, decision universe, comparability, paired
  risk outputs and complete stop lifecycle/classifier inputs. Coarse blind
  categories and dependence units are freshly derived; blind projections and
  scientific surface records are never authorities.
- The evaluation contract has an exact hash-bound schema containing candidate
  and control reference identities, certified corpus, sufficiency governance,
  parent Stage-B contract, creation time and its own hash. Empty, unknown-field,
  same-identity, cross-corpus, cross-governance and late contracts are refused.
- Cutoff derivation is a pure replay over identity-only manifest rows. The
  registry rejects caller-supplied cutoff/progress/manifest data, freezes only
  a fully recomputed earliest qualifying prefix, and revalidates the strict
  cutoff, manifest, evidence graph, epoch and evaluation contract before either
  terminal PASS or terminal FAIL. Deletion, substitution, fabricated records,
  early/late cutoffs, second results and epoch retries fail closed; later
  evidence cannot move the frozen cutoff.
- Eighteen material children are mechanically enumerated. New hash-bound
  children define blind-category mapping, the certified blind-parent manifest,
  blind replay derivation, evaluation-contract schema and cutoff replay
  validation. Every material child is top-bound; the certified parent remains
  exactly `8915d991...fbfac7d7` with all 25 children unchanged.
- Historical gate parity remains zero for threshold, direction, hard role and
  metric intent. The exact common-rate science remains epsilon `0.01`, evidence
  reference `0.99`, confidence `0.95`; raw/distinct minima remain
  `381/381/73/189/93/381/381/381`; and exact authoritative replay coverage
  remains `0.99`. The common-rate, p95-tail, coverage and statistical-derivation
  child bytes are unchanged from R1.
- Validation passed 95 focused corrected-governance tests, 1,661 selected
  corpus/Wilson/PIT/warmup/reference/risk/stop/lifecycle regressions, and the
  complete 4,765-test Python 3.12.14 suite with `RuntimeWarning` promoted to an
  error. Artifact restoration exactly reproduces 18/18 child bindings and the
  top hash; `compileall` and scoped diff checks pass.
- No prospective observation was collected, no real Stage-B evaluation or
  numerator was inspected, BTC-019 stayed terminal and sealed, Epic T was not
  modified, and POSTP1-004 remains unauthorized. The implementation
  classification is
  `PROSPECTIVE_INTEGRATION_EVIDENCE_SUFFICIENCY_GOVERNANCE_V1_READY_FOR_FINAL_XHIGH_REVIEW`.

### POSTP1-003R2 final independent exact-hash review outcome

**Status:** `COMPLETE / FAIL`
**Result:** `FAIL — BLIND PARENT REPLAY INVALID`
**Classification:** `SUFFICIENCY_GOVERNANCE_REQUIRES_FIX`

The final review found that governance-authored parent-input, warmup and metric
records still supplied scientific conclusions instead of replaying the actual
certified-parent graph. It also found that materially scientific executable
replay and cutoff-validation behavior was not bound into the governance hash,
and that candidate/control string identities were not canonically enforced.
Hash `0c0c0f96bc68afee0cbecc285546e0721e6fc621b09354af079adffd5863c64e`
is therefore retained as failed, non-authoritative pre-data lineage with no
prospective observations collected and `superseded_before_collection = true`.
POSTP1-004 and collection remain unauthorized.

## POSTP1-003R3 — `CLOSE_CERTIFIED_PARENT_REPLAY_AND_EXECUTABLE_SEMANTIC_BINDING_V1`

**Status:** `IN_PROGRESS — reissued 2027-01-02 against the certified R1 corpus
6ca0c63c...be249fc (POSTP1-001V2R1 DONE, POSTP1-002V2R1 PASS 2027-01-01); owner rulings
G1-G5 2027-01-02 (each the recommended option); design brief proposed 2027-01-02; design
review next. The first issue, against V1, stopped under its hard stopping rule: BLOCKED /
CERTIFIED PARENT CHANGE REQUIRED`
**Dependency:** POSTP1-001V2R1 DONE, its corpus certified by POSTP1-002V2R1 at
`6ca0c63cf96edceca2a1e4f530e8bc43b6cecaa6bf33c22a97434f2b6be249fc` (satisfied
2027-01-01). The first issue depended on POSTP1-003R2's failed final review of
non-authoritative hash
`0c0c0f96bc68afee0cbecc285546e0721e6fc621b09354af079adffd5863c64e`, with the certified
V1 parent corpus `8915d991fde536450a959a350f1a619544289ea0b9544f308b184cf7fbfac7d7`
audited unchanged.
**Implementation effort:** high (owner ruling G1). The first issue named GPT-5.6 Sol —
Extra High (xHigh) as its implementation model.
**Required review:** a Codex xHigh review of the design brief; a focused review of each of
the three stages (G4); an independent exact-hash xHigh review of the frozen governance hash.
**Owner module:** a new
`btc_predictor/research/prospective_integration_evidence_sufficiency_v2.py` (G2). The V1
module stays unchanged.
**Artifacts:** a new
`prospective_evidence/prospective_integration_evidence_sufficiency_governance_v2/` (G2).
**Required classification (first issue):** `SUFFICIENCY_GOVERNANCE_REQUIRES_CERTIFIED_CORPUS_CHANGE`

### The reissue against R1: design brief (2027-01-02)

`PROSPECTIVE_INTEGRATION_EVIDENCE_SUFFICIENCY_GOVERNANCE_V2` freezes, before collection, the
evidence-quantity rules and the blind stopping point for the eight Stage-B metrics, against the
certified R1 corpus. The frozen dependency order (POSTP1-001V2) sets its requirements: it binds the
R1 parent, replays at owner level, binds its executable semantics and enforces canonical
candidate/control identity, with the accepted 381 / 93 / 0.99 rules unchanged.

**Owner rulings G1-G5 (2027-01-02),** each the recommended option:

| Ruling | Question | Decision |
| --- | --- | --- |
| G1 | who implements | Claude implements; Codex xHigh reviews, report-only. The block's model field becomes its implementation effort. |
| G2 | naming | `PROSPECTIVE_INTEGRATION_EVIDENCE_SUFFICIENCY_GOVERNANCE_V2`, with a new module and folder. The ticket stays POSTP1-003R3, as the frozen dependency order names it. |
| G3 | blindness | The monitor runs R1's certified replay in an isolated launched process that returns only a hash-bound blind projection. Numerators and disagreement-revealing reasons never leave that process, and nothing outcome-bearing persists before the cutoff. |
| G4 | staging | This brief and its design review; then three stages, each with a focused review; then the freeze and the exact-hash review. |
| G5 | the replay path | R1's public `build_metric_evidence` refuses real data until V1's lifecycle state is `SUFFICIENT_FOR_EVALUATION`, a constant of the certified V1 module. So the sealed process calls R1's certified per-slot owners directly and computes no aggregate. The governance holds only the slot loop, and a witness proves its per-slot records byte-equal to `build_metric_evidence(synthetic=True)` on the synthetic chronologies. R1 is not reopened. |

**Carried over unchanged:**
- **Six V1 children, byte-identical.** They bind no parent:
  - the common-rate evidence strength: epsilon 0.01, reference 0.99, confidence 0.95, so 381
    all-success units for the exact-1.0 gate;
  - the p95 tail repeatability: 93;
  - the statistical derivations: the Wilson minima 381/73/189/381/381/381;
  - the coverage policy: exact 0.99 authoritative replay coverage, every scheduled slot
    accounted for, none unaccounted;
  - the temporal policy: no calendar minimum;
  - the stopping rule.

  V2 builds each with the V1 module's own builder, and refuses unless its bytes equal the frozen
  V1 child's.
- **Three V1 children, re-derived against R1:** the evidence-unit policy, the metric minima and the
  semantic diff from the Stage-B gates. Each binds the V1 parent. V2's differ from V1's only in
  that binding, and a child states it field by field. R1's metric layer reads V1's own metric
  evidence and universe contracts, so those bindings do not move.
- **The evidence unit stays R2's.** The daily metrics count the canonical UTC slot, and the risk
  metric the paired sizing opportunity. The three stop metrics count the root control-position
  lifecycle episode: stop revisions inside one open position are one unit, and an exit and
  re-entry open a new one.

**New, against R1:**
1. **Blind replay by R1's certified owners** (R2's first finding; the first issue's audit).
   - The sealed process takes a persisted R1 evidence graph, in the shape of R1's tier-2
     records: each track's chronology, entries, pre-slot states and sizing inputs. It verifies
     R1's corpus hash and replays each slot through R1's per-slot owners (G5).
   - For each slot and metric it derives the state, the universe path, a coarse reason
     category, the coverage class and the evidence unit. The unit is the daily slot, the sizing
     opportunity, or the root episode found by R1's chronology traversal.
   - It returns only the blind projection, a closed hash-bound schema. `numerator_hit`, the
     evidence beside and any reason that reveals cross-track disagreement never cross the
     boundary.
   - The projection is a derivation, never an authority: the cutoff and the terminal result
     replay again before binding it.
   - R1 closes the first issue's audit gaps. Each slot's manifest is content-addressed with its
     owners' histories, so warmup comes from the replay. Each chronology entry binds its
     predecessor, transition and state, so root openings and active-stop membership come by
     traversal (V2_4). Quality is derived, never asserted (F3).
2. **Executable semantics bound** (R2's second finding). The definition binds, by file hash, its
   own module, the V1 module whose builders it reuses, its launcher and the R1 corpus hash, which
   binds R1's code and its 117 owner files. The replay and the cutoff validation run only in a
   launched `python -I -S -B` process whose loaded modules are checked against those hashes, as
   R1's launcher does (Q55, Q56).
3. **Canonical candidate/control identity** (R2's third finding). The evaluation contract names
   each role by R1's canonical `ReferenceIdentity` record and its digest; an identity is never
   compared as text. Empty, unknown-field, same-identity, cross-corpus and cross-governance
   contracts refuse, as R2's did.
4. **Epoch, cutoff and terminal result:** R2's state machine, against R1.
   - One initial epoch, authorized before its first qualifying observation.
   - The earliest cutoff, recomputed from the blind projection and frozen with its
     content-addressed manifest.
   - PASS and FAIL are terminal, and each replays the frozen manifest first.
   - Later evidence never moves the cutoff.

**The three stages (G4):**
- **Stage 1:** the carried-over and re-derived children, the semantic diff, the definition's
  skeleton and the executable binding.
- **Stage 2:** the sealed replay process, the projection schema, the category mapping, the
  evidence units, coverage and accounting over a persisted R1 graph, and G5's witness.
- **Stage 3:** the evaluation contract, the epoch, the cutoff, the terminal result and their
  validation; the acceptance demonstration; the freeze.

**Open points for the design review:**
- **The demonstration's scale.** R1's frozen tier-2 graph spans 62 days (1,465 hourly slots per
  track) and reaches no minimum; replaying it shows the monitor counting and refusing to freeze
  early. Showing a cutoff reached needs at least 381 evaluable daily slots and 381 stop root
  episodes. Proposed: a larger synthetic chronology, built once by R1's certified builders and
  persisted in the governance folder as R1's histories are. Its build time is measured in stage
  2 before its size is fixed.
- **The terminal evaluation.** A real Stage-B aggregate needs V1's lifecycle state advanced, which
  V1 reserves for a later reviewed revision. This governance defines the terminal result's
  identity and its state machine. The revision that advances the lifecycle, and the evaluation it
  runs, are outside this ticket.
- **The seal.** The sealed process runs R1's owners, which compute numerators; G3 keeps them
  inside. The projection's closed schema, and a test that no outcome field or disagreement reason
  crosses the boundary, make that checkable.

**Unchanged boundaries:**
- The certified R1 corpus and its namespace are not edited.
- The V1 governance module and folder, and the three failed hashes (`3f51c4d9...f4ae2c7`,
  `0ca7a2a8...e86c8242`, `0c0c0f96...5863c64e`), stay immutable, non-authoritative lineage.
- No observation is collected, and POSTP1-004 and collection stay NOT AUTHORIZED.
- No real Stage-B numerator is inspected.
- BTC-019 stays terminal with its sealed sample unopened, and Epic T is unchanged.

### The first issue (against V1): parent-completeness audit and stopping-rule result

The mandatory pre-adapter audit established that genuine transitive replay
cannot be implemented from the immutable certified parent without inventing a
new governance authority:

- `prospective_decision_observation` persists
  `warmup_history_complete` as a Boolean, while no frozen content-addressed
  slot input-manifest schema enumerates the complete owner-specific history and
  transitive raw-record references from which every warmup predicate can be
  rerun. The generic `prospective_source_input_snapshot.payload` row and a
  derived record's singular `input_snapshot_sha256` do not define that closure
  or make omitted qualifying/adverse history detectable.
- `prospective_portfolio_state` binds only `prior_state_sha256`; it does not
  bind the content-addressed predecessor record or the transition/action record
  that produced the resulting state. `prospective_trade_action` binds its prior
  state but not the resulting state. Consequently the exact root opening
  transition and complete active-stop lifecycle membership cannot be uniquely
  traversed and validated from parent-bound references alone.
- The R2-only `CERTIFIED_PARENT_INPUT_EVIDENCE_V1` and related warmup/metric
  records fill these gaps with asserted `quality_state`, initialization and
  other conclusions. Rehashing or replacing those governance records is not a
  replay of certified evidence and cannot repair the missing parent closure.

The ticket's hard stopping rule therefore applies. No R3 governance artifact,
executable-semantic manifest or new governance hash was issued. The accepted
381/381/73/189/93/381/381/381 minima, exact 0.99 coverage rule, Wilson inputs,
stop dependence-unit policy and historical Stage-B gates remain unchanged.
All three failed governance hashes remain non-authoritative, superseded before
collection and associated with zero collected prospective observations. No
real Stage-B numerator or result was inspected, BTC-019 and its sealed sample
were untouched, Epic T was not modified, and POSTP1-004 and collection remain
unauthorized. A new certified-corpus authority decision is required; this
ticket does not propose POSTP1-003R4.

## POSTP1-001V2 — `DEFINE_AND_FREEZE_PROSPECTIVE_INTEGRATION_CORPUS_V2_REPLAY_CLOSURE`

**Status:** `IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH REVIEW`
**Dependencies:** POSTP1-002R5 PASS on certified corpus hash
`8915d991fde536450a959a350f1a619544289ea0b9544f308b184cf7fbfac7d7`, and the
POSTP1-003R3 parent-completeness audit result
`SUFFICIENCY_GOVERNANCE_REQUIRES_CERTIFIED_CORPUS_CHANGE`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Review model:** independent xHigh review of the exact successor corpus hash
**Owner modules:** `btc_predictor/research/prospective_integration_corpus_v2.py`,
reusing `btc_predictor/research/prospective_integration_corpus.py` and
`btc_predictor/research/prospective_source_integrity.py` unchanged
**Artifacts:** `prospective_evidence/prospective_integration_corpus_v2/`

### Authority decision

`PROSPECTIVE_INTEGRATION_CORPUS_V1` remains immutable historical **certified**
lineage. It is not modified in place, its hash does not move, its 25 child
hashes do not move, and it is not called invalid for anything its six reviews
accepted. It is a new category — certified, authoritative when frozen, and
superseded before collection — not a failed predecessor, and the five genuinely
failed pre-data hashes above keep their own separate lineage.

V1's single limitation is narrow and named:

```text
REPLAY PROVENANCE INCOMPLETE FOR THE NEW SUFFICIENCY-AUTHORITY REQUIREMENT
```

`PROSPECTIVE_INTEGRATION_CORPUS_V2` is the pre-data successor intended to become
collection authority **after** independent certification. Until that review
passes, V1 is not marked a replaced collection authority; after it passes,
documentation may classify V1 as
`SUPERSEDED_PRE_COLLECTION_BY_REPLAY_COMPLETE_V2` while retaining every
historical certification fact.

The version increments despite the frozen `CHANGE_PROCEDURE` binding a successor
to a post-collection semantic change, because POSTP1-003R3 established that
genuine transitive replay needs a new certified-parent **authority**, not a
pre-data correction of the same one. Zero qualifying prospective observations
exist under V1, so no collection epoch is disturbed and no observation is
migrated or fabricated.

### Scope and acceptance criteria

V2 changes only the certified-parent evidence and provenance architecture
required for deterministic transitive replay. The following are unchanged and
re-verified against their own owners on every build: provider and source
identities, CoinGecko and Kraken acquisition semantics, clock integrity, stream
completeness, the CVD and liquidation definitions, the 33 `INITIAL_FEATURE_NAMES`
scientific definitions, decision cadences, the PIT rule, warmup scientific
predicates, regime/setup definitions, the stop-event taxonomy, portfolio
economic semantics, trade-action, trade-eligibility and risk-sizing semantics,
and every Stage-B metric definition, threshold, direction, hard role and intent.
`semantic_diff_v1_to_v2` recomputes all nine change families from the certified
parent's own gate authority, metric contracts, warmup rows and feature coverage
and refuses the build on any non-zero count. BTC-019 stays terminal, its sealed
sample stays uncollected and unopened, Epic T is not modified, and the frozen
V3, certified V1 validator, V4 and V5 hashes are bound and unchanged.

The acceptance criteria are replay closure, not description:

1. every owner-specific warmup result is regenerated from exact persisted
   history rather than a Boolean;
2. an omitted qualifying or adverse observation cannot hide inside a
   self-hashed manifest;
3. every resulting portfolio state proves its exact predecessor record and the
   transition that produced it;
4. the root opening transition and active-stop membership are traversal
   results, not governance surrogates;
5. all eight Stage-B universe, comparability and denominator facts are
   replayable from V2 parent evidence; and
6. no trading, source, metric, threshold, risk or stop-event science moves.

### POSTP1-001V2 implementation notes

Implementation commit `40993038ac81cca9f2a4c2f03b971b3bc99f82c3` freezes
`PROSPECTIVE_INTEGRATION_CORPUS_V2` at:

```text
488251df7bc1b49f801caa0dc28eb5224836574b154db9e4a70d4be670ec0b6d
```

- **21 material children**, mechanically enumerated from one artifact/builder
  registry. `inherited_v1_child_bindings` binds all 25 certified V1 children by
  hash: 14 reused unchanged, 9 extended by a new V2 child, 2 superseded for
  replay closure with V1 retained immutable.
- **`PROSPECTIVE_OWNER_HISTORY_MANIFEST_V2`** persists, per owner per slot, the
  owner identity and contract hash, the slot and decision time, the series
  identity and required cadence, the window semantics, the exact ordered
  qualifying *and adverse* observation record SHAs, the PIT selection semantics,
  and its own digest. A generic `input_snapshot_sha256` never established that
  closure, which is the audit's first finding.
- **Completeness is a second, independent derivation.** `expected_owner_evidence`
  recomputes the expected reference set from the evidence store alone and never
  reads the manifest it is checking, so an omitted qualifying observation, an
  omitted adverse one, a substituted record, a wrong date, cadence or source, or
  a future-available revision all fail the comparison and refuse.
- **The owner census is heterogeneous by construction.** All 33 frozen features
  land in exactly one of twelve owner classes, each class carrying its own
  frozen predicate shape and each row carrying its own owner-derived parameters,
  read from the owner modules on every build. No generic count rule replaces a
  scientific predicate.
- **Warmup is demoted.** `warmup_history_complete` leaves the V2 decision record
  entirely and survives only as `cached_projections.warmup_history_state`, a
  non-authoritative cache. Authoritative warmup is obtained by resolving each
  owner's history manifest, resolving every referenced record, running that
  owner's own evaluability predicate and combining them under the frozen
  decision-evaluability contract. A cached value that disagrees refuses in
  either direction.
- **`PROSPECTIVE_SLOT_EVIDENCE_MANIFEST_V2`** binds one immutable
  content-addressed commitment per scientific decision slot and carries
  references only; seven conclusion field names are refused by schema. The
  manifest is explicitly not sufficient authority: replay independently verifies
  existence, validation, identity, cadence, window, completeness, substitution
  and PIT before anything rests on it.
- **The portfolio graph is content-addressed and acyclic.** A transition binds
  its exact prior state record and its exact decision/action evidence and never
  names its result; a resulting state binds both its `prior_state_record_sha256`
  and its `producing_transition_record_sha256`. Identity therefore flows strictly
  backwards to one explicit `GENESIS` per track whose predecessor and producing
  transition are both null, and no later state may use a null for either.
- **The replay owner re-runs the existing semantics.** `replay_portfolio_state`
  restores the prior lifecycle through the authoritative public
  `restore_position_lifecycle`, applies each bound event through
  `apply_position_event`, applies each bound account operation through the
  `PaperAccount` owner's own methods, recomputes NAV by invoking
  `PaperAccount.nav`, and requires exact equality with the persisted state. No
  economic meaning is authored and no private helper is called.
- **Root lifecycle and active-stop membership are traversals.**
  `derive_root_opening_transition` walks the verified chain back to the `ENTER`
  that opened the current position; `derive_active_stop` returns the active stop,
  its installing transition and the advance count; and the active-stop identity
  is derived from the graph, so an asserted `active_stop_identity` establishes
  nothing. A stop-event record whose control state was stamped after the observed
  bar formed is refused.
- **The paired sizing opportunity is proved, not asserted.** A V2 risk record
  carries every input `INITIAL_POSITION_SIZE_V1` consumes — NAV and the risk
  fraction included, which the certified parent's typed projection omitted — so
  the owner is re-run rather than read back, and `trade_permitted` is a strict
  Boolean. `prove_paired_sizing_opportunity` requires exactly one record per
  reference role at one slot, distinct identities, distinct tracks, both
  permitted, both complete and both notionals strictly positive.
- **Closure is mechanical.** The metric matrix reports **8/8** Stage-B metrics
  replayable with their universe, comparability and denominator predicates; the
  feature matrix reports **33/33**. Both refuse the build below full coverage.
- **The replay architecture is itself hash-bound.** Eleven executable replay
  owners are frozen with their identity, contract hash, selection semantics,
  required evidence schemas and `REFUSE` failure semantics, so a scientifically
  material selection rule does not live only in code. A later
  executable-semantic manifest may additionally bind concrete runtime code.
- **Three boundaries are declared rather than hidden**: the ETF publication
  calendar's unowned `market_holidays` default, the canonical-bar derivation
  cutoff that makes a daily or weekly bar's very existence PIT evidence, and
  same-timestamp revision resolution, which only the ETF owner performs today.
- **Four certified-parent feature-owner labels do not resolve to a real symbol.**
  V2 records both the parent's label and the resolving symbol — which is the
  parent's own evaluability owner in every case, so the predicate measured does
  not move — and verifies the latter imports. The correction lives in a new V2
  child; the certified V1 child is untouched.
- **Numerical context is pinned.** None of the owners V2 invokes pins a Decimal
  context, so a persisted tranche quantity, average entry, available cash or
  position notional follows `getcontext().prec`. V2 runs every owner invocation
  inside the interpreter default those owners already run under, which moves no
  byte any existing caller produces and makes persisted V2 evidence invariant to
  the ambient context.
- **The acceptance demonstration is a construction.** A synthetic graph of 767
  records and 33 owner-history manifests derives every required blind fact from
  parent evidence alone, inventing no `quality_state`, warmup, universe or
  comparability Boolean, no control root SHA, no active-stop membership and no
  sizing-opportunity Boolean.

### POSTP1-001V2 frozen dependency order

```text
PROSPECTIVE_INTEGRATION_CORPUS_V2 frozen
  -> INDEPENDENT EXACT-HASH xHIGH REVIEW OF THE V2 HASH
  -> SUFFICIENCY GOVERNANCE REISSUED AGAINST THE V2 PARENT (POSTP1-003R3)
  -> INDEPENDENT EXACT-HASH REVIEW OF THAT GOVERNANCE
  -> POSTP1-004 IMPLEMENTATION
  -> INDEPENDENT REVIEW OF POSTP1-004
  -> PROSPECTIVE COLLECTION AUTHORIZED
```

No sufficiency-governance hash is issued by this ticket and all three failed
governance hashes remain non-authoritative. POSTP1-003R3 stays blocked until the
V2 review passes and must then bind the V2 parent, perform true owner-level
replay, bind executable semantics and enforce canonical candidate/control
identity, using the accepted 381 / 93 / 0.99 rules unchanged. POSTP1-004 and
collection remain unauthorized, BTC-019 does not reopen and Epic T remains
closed.

## POSTP1-002V2 — `INDEPENDENT_XHIGH_REVIEW_PROSPECTIVE_INTEGRATION_CORPUS_V2_REPLAY_CLOSURE`

**Status:** `COMPLETE / FAIL`
**Reviewed implementation:** `40993038ac81cca9f2a4c2f03b971b3bc99f82c3`
**Reviewed candidate:** `488251df7bc1b49f801caa0dc28eb5224836574b154db9e4a70d4be670ec0b6d`
**Review model:** GPT-5.6 Sol — Extra High (xHigh)
**Review result:** `FAIL — PROSPECTIVE INTEGRATION CORPUS V2 INVALID`
**Execution classification:** `PROSPECTIVE_CORPUS_V2_BLOCKED_BY_MISSING_EXISTING_OWNER_AUTHORITY`

### Exact-hash and lineage result

Independent regeneration reproduced the V2 hash above, all 21 mechanically
enumerated child definitions and their parent bindings. Mutating each child
moved both its child hash and the V2 top hash in 21/21 cases. Certified V1
reproduced unchanged at
`8915d991fde536450a959a350f1a619544289ea0b9544f308b184cf7fbfac7d7`
with all 25 children and artifact restoration unchanged. V3, the certified V1
validator, V4 and V5 also retain their frozen hashes. No prospective evidence
was collected, no real Stage-B evaluation ran, BTC-019 sealed data was not
opened and Epic T was not modified.

### Blocking findings

1. `market_holidays` has no existing certified owner even though it changes the
   ETF publication window, expected observations, missingness and feature
   values. Persisting the rows selected under the empty-set default does not
   make that new scientific calendar choice inherited authority. The required
   fail-closed classification is therefore
   `PROSPECTIVE_CORPUS_V2_BLOCKED_BY_MISSING_EXISTING_OWNER_AUTHORITY`.
2. The owner-history selector does not inherit V1's latest-available revision
   rule. It selects the greatest integer revision, so two PIT-valid revisions
   whose revision-number and `available_at` order differ select a different
   record from the certified source owners.
3. Source quality is not transitively replayed. An asserted qualifying status
   with no underlying V1 acquisition/completeness evidence is accepted as
   evaluable; source-acquisition references in a slot are only resolved for
   existence.
4. The advertised 8/8 metric closure is declarative. No executable metric
   replay owner derives universe, comparability and denominator membership.
   Arbitrary regime/setup/action/eligibility outputs pass slot replay, stop
   classification is caller supplied rather than rerun, and a paired sizing
   opportunity can pass with no bound reference, portfolio or scientific input
   records.
5. The semantic-diff validator does not fail on all material owner drift. A
   synthetic mutation of the authoritative ETF five-day lookback to six is
   accepted while `feature_formula_changes` remains zero.

These are scientific-authority and replay-architecture defects, not uniquely
mechanical review fixes. The review therefore made no implementation change and
created no review-fix commit. V2 is not certified, V1 remains the immutable
certified pre-collection authority, POSTP1-003R3 remains blocked, and
POSTP1-004 and collection remain unauthorized.

## POSTP1-001V2A — `DEFINE_AND_FREEZE_ETF_PUBLICATION_CALENDAR_AUTHORITY_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH REVIEW`
**Dependency:** POSTP1-002V2 finding 1,
`PROSPECTIVE_CORPUS_V2_BLOCKED_BY_MISSING_EXISTING_OWNER_AUTHORITY`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Review model:** independent xHigh review of the exact calendar-authority hash
**Owner module:** `btc_predictor/research/etf_publication_calendar.py`
**Artifacts:** `prospective_evidence/etf_publication_calendar_authority_v1/`

### Authority decision

`ETF_PUBLICATION_CALENDAR_AUTHORITY_V1` freezes exactly one previously unowned
scientific input: whether a U.S. equity trade date is an expected spot-Bitcoin-
ETF publication date. The canonical common-session venue set is the immutable
intersection of `NYSE_ARCA`, `NASDAQ` and `CBOE_BZX`; regular and early-close
sessions count as open, a full closure at any venue makes an otherwise resolved
date not expected, weekends are independently closed, and missing or unresolved
conflicting official evidence fails closed.

Only exact persisted snapshots from the frozen NYSE/NYSE Arca, Nasdaq Trader and
Cboe U.S. equities official source classes may support calendar rows. Every
snapshot binds its exact bytes and digest; the deterministic normalized schedule
binds both the raw-source and normalized-content digests; each venue/date row
replays from that schedule. Calendar revisions are append-only and selected at
decision time by latest PIT-valid `available_at`; same-time incompatible latest
states are unresolved and future notices do not leak backward.

The scientific adapter derives the existing `market_holidays` input as resolved
weekday common-session closures, then invokes the unchanged 5-day or 20-day ETF
flow owner. An expected date with a missing fund row remains
`ETF_FLOW_INPUT_MISSING`; a closed date is not expected; an unresolved date
makes the feature not evaluable and the low-level owner is not invoked. The
low-level compatibility argument remains unchanged. No flow formula, lookback,
normalization, fund-completeness, AUM, revision-ordering or source-quality
semantics are changed by this ticket.

### POSTP1-001V2A implementation notes

Implementation commit `596b407bd50d7754c4fcaf7b1681858582a02913` freezes
the authority below. (The abbreviated commit printed by Git is `596b407`.)

The frozen authority definition hash is:

```text
a1ceb66bc0f6b90066d3da123447ae6e7dd983047adf363790336bfb557db0b9
```

It binds **8 material children**, mechanically enumerated from the single
artifact/builder registry: the venue authority registry, venue-session record
schema, common-session rule, PIT/revision rule, official-source snapshot
contract, calendar extraction contract, ETF feature adapter contract and the
authority-completion semantic diff. Every child mutation moves the parent hash.

Non-persistent source verification on 2026-09-13 confirmed that the official
NYSE page covers NYSE Arca regular hours, full closures and scheduled early
closes; Nasdaq Trader's official U.S. equities calendar distinguishes closed
days from 1:00 p.m. early closes; and Cboe's official U.S. equities page covers
BZX regular hours, closures and early closes while its official update notices
support extraordinary revisions. No mutable web page or hard-coded 2026 sanity
date was made scientific authority.

The authority is frozen pre-data but is not certified. It produced no
prospective observation, did not change or rehash the failed V2 candidate
`488251df...0ec0b6d`, and did not resume POSTP1-003R3, authorize POSTP1-004 or
collection, reopen BTC-019, access its sealed data or modify Epic T. Only an
independent exact-hash xHigh PASS may authorize `POSTP1-001V2R1`; V2R1 itself
must then address all seven bounded POSTP1-002V2 findings together.

## POSTP1-002V2A — `INDEPENDENT_XHIGH_REVIEW_ETF_PUBLICATION_CALENDAR_AUTHORITY_V1`

**Status:** `COMPLETE / FAIL`
**Reviewed implementation:** `596b407bd50d7754c4fcaf7b1681858582a02913`
**Reviewed authority:** `a1ceb66bc0f6b90066d3da123447ae6e7dd983047adf363790336bfb557db0b9`
**Review model:** GPT-5.6 Sol — Extra High (xHigh)
**Review result:** `FAIL — ETF CALENDAR SOURCE DERIVATION INVALID`
**Execution classification:** `ETF_PUBLICATION_CALENDAR_AUTHORITY_REQUIRES_FIX`

### Exact-hash and source-scope result

Independent canonical-JSON regeneration reproduced the authority hash above.
The artifact directory contains exactly eight material JSON children; all 8/8
child hashes reproduce, all 8/8 equal the parent bindings, and mutating one
material field in each child moves both that child and the parent hash. The
frozen venue set is exactly `NYSE_ARCA`, `NASDAQ`, `CBOE_BZX`. Current official
NYSE, Nasdaq Trader and Cboe pages independently confirm that the named source
classes apply to NYSE Arca Equities, U.S. equities and Cboe BZX U.S. Equities,
respectively, and distinguish full closures from scheduled early closes.

The existing common-session, weekend, early-close, adapter and latest-valid-
`available_at` behavior passes its focused synthetic tests. The 5-day and
20-day lookbacks, ETF normalization, AUM, fund completeness, FlowAccel and ETF
flow revision semantics remain unchanged. The exact-byte source digest and
content-addressed record linkage also recompute. Those properties do not close
the source-derivation boundary below.

### Blocking findings

1. `normalized_schedule_record` accepts caller-authored `coverage_start`,
   `coverage_end`, `default_weekday_status` and `exceptions`. Neither it nor
   `_verify_schedule` parses the exact persisted official bytes or independently
   validates the normalized rows against them. With one unchanged source
   snapshot, hostile review successfully inserted a false closure and a false
   early close, omitted a source-stated holiday and early close so both became
   `OPEN_REGULAR`, submitted an empty exception map, and extended source-claimed
   2026 coverage through 2028. Every forged schedule and venue row rehashed and
   replayed successfully. The extraction child binds only raw and normalized
   digests; it freezes no supported source format/version, deterministic parser,
   coverage derivation or source-to-row validator. Provenance and self-hashing
   therefore substitute for extraction, and material source-derived semantics
   are absent from the authority hash tree.
2. Source/venue identity is caller-relabelable. The snapshot constructor accepts
   arbitrary nonempty bytes and document identity, then assigns the selected
   venue's registry identity solely from caller-supplied `venue_id`.
   `_verify_source_snapshot` recomputes bytes and checks that assigned registry
   string, but proves neither document origin nor product scope. Exact bytes
   labelled as an NYSE Arca document were accepted as a Nasdaq snapshot.
3. PIT availability is not scientifically established. Any caller-chosen
   `available_at <= acquired_at` is accepted without immutable evidence for an
   earlier availability instant, so a snapshot acquired in 2026 was accepted
   with `available_at` in 2020. `published_at` is persisted but has no frozen
   validation or ordering relationship and cannot repair that backdating.
4. Invalid future evidence leaks backward. `venue_session_status` marks any
   matching schema-invalid row as unresolved before applying its
   `available_at <= decision_time` eligibility test. Adding a content-addressed
   malformed row available after the decision changed an otherwise resolved
   earlier state to `UNRESOLVED`, contradicting the frozen no-future-leak rule.

These are scientific-authority decisions, not uniquely determined mechanical
review fixes. The review changed no implementation or authority artifact and
created no review-fix commit. The authority remains non-certified; the failed
V2 hash is unchanged; POSTP1-001V2R1, POSTP1-003R3, POSTP1-004 and prospective
collection remain blocked; BTC-019 and Epic T remain untouched.

## POSTP1-001V2A-R1 — `CORRECT_AND_REFREEZE_ETF_PUBLICATION_CALENDAR_SOURCE_DERIVATION_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED REPEAT INDEPENDENT EXACT-HASH xHIGH REVIEW`
**Dependency:** POSTP1-002V2A review failure and its four bounded P1 findings
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Review model:** independent xHigh review of the exact corrected calendar-authority hash
**Owner modules:** `btc_predictor/research/etf_publication_calendar.py`,
`btc_predictor/research/etf_calendar_semantics.py`
**Artifacts:** `prospective_evidence/etf_publication_calendar_authority_v1_r1/`
**Implementation commit:** `ab2bce5241e7372de3bbb70c938d08357054b615`

### Corrected authority decision

The failed authority `a1ceb66bc0f6b90066d3da123447ae6e7dd983047adf363790336bfb557db0b9`
remains preserved in its original directory as non-authoritative, non-certified,
unused pre-data lineage. The corrected authority remains versioned
`ETF_PUBLICATION_CALENDAR_AUTHORITY_V1` and is refrozen at:

```text
b81c1702c65e1e042b7a2f948216305618fd21fabe2e629edc46376882b357af
```

It binds **10 material children**, mechanically enumerated from one registry:
the official source-profile registry, HTTP acquisition schema, source-parser
registry, source-derived normalized-schedule contract, venue-session row
contract, PIT/revision contract, common-session contract, ETF adapter contract,
authority-completion semantic diff and executable-semantic manifest.

Scientific evidence now begins with a validated HTTPS GET acquisition envelope.
The request/final URL resolves exactly one frozen NYSE Arca, Nasdaq or Cboe BZX
profile, and venue/source authority derive from that resolution rather than a
caller field. The envelope binds exact response bytes and SHA-256, HTTP identity,
response receipt/acquisition time and parser/executable identity. Source-specific
parsers validate product scope and supported official format, then derive exact
annual coverage, closures, early closes and the source-supported regular-weekday
default. Caller-authored coverage and exception maps cannot enter the scientific
path. Schedule and venue-row validators rerun the acquisition/profile/parser
chain and require exact equality, so omissions, inventions, relabels and coverage
extensions refuse even after downstream rehashing.

Scientific `available_at` is structurally fixed to
`response_received_at == acquired_at`; `published_at` is optional informational
provenance and cannot own PIT eligibility. Strict append-only store admission
rejects unknown kinds, schema/digest/timestamp defects and invalid parent links.
Queries select exact venue/date evidence, filter `available_at <= decision_time`,
then resolve/replay the latest eligible evidence; a malformed or conflicting
future row therefore cannot affect an earlier result. Same-time incompatible
eligible schedules remain unresolved.

Exact compressed official response fixtures and acquisition provenance for all
three source formats are retained under
`btc_predictor/tests/fixtures/etf_calendar/`. Parser tests cover normal weekdays,
full closures, early closes, annual coverage, product scope, cross-venue relabels,
truncation, malformed dates and unknown labels. The executable semantic manifest
binds normalized AST identity for profile/acquisition handling, all three parsers,
normalization and venue replay, PIT selection, common reduction and the ETF
adapter. Runtime identity mismatch refuses scientific replay; isolated extractor,
early-close and PIT mutations move the executable child and corrected top hash.

The accepted venue set, intersection/weekend/full-closure/early-close/unresolved
rules and all ETF flow formula, 5/20-day lookback, normalization, AUM,
fund-completeness, FlowAccel and flow-revision semantics are unchanged. The
failed V2 remains exactly `488251df7bc1b49f801caa0dc28eb5224836574b154db9e4a70d4be670ec0b6d`.
No prospective observation was collected, no real Stage-B evaluation ran,
BTC-019 sealed data was untouched, and Epic T was unchanged.

### Authorization boundary at implementation

The implementation classification is
`ETF_PUBLICATION_CALENDAR_AUTHORITY_V1_READY_FOR_REPEAT_XHIGH_REVIEW`. It
authorizes only repeat independent exact-hash xHigh review. POSTP1-001V2R1,
POSTP1-003R3, POSTP1-004 and prospective collection remain blocked. Only a PASS
on the corrected exact hash may unlock POSTP1-001V2R1.

Validation used Python 3.12.14. The corrected exact-source/hostile suite passed
62 tests; the focused ETF/calendar/V1/V2 regression set passed 488 tests with 2
skips; and the full suite passed 4,973 tests with 2 skips under
`-W error::RuntimeWarning`. `python -m compileall btc_predictor` and scoped
`git diff --check` passed. The repository-wide diff check reports only the
pre-existing unrelated trailing blank line in `prompts/review_epic.md`, which
this ticket did not modify.

## POSTP1-002V2A-R1 — `REPEAT_INDEPENDENT_XHIGH_REVIEW_ETF_PUBLICATION_CALENDAR_AUTHORITY_V1`

**Status:** `COMPLETE / FAIL`
**Reviewed implementation:** `ab2bce5241e7372de3bbb70c938d08357054b615`
**Reviewed authority:** `b81c1702c65e1e042b7a2f948216305618fd21fabe2e629edc46376882b357af`
**Review result:** `FAIL — ETF CALENDAR SOURCE ORIGIN AUTHORITY INVALID`
**Execution classification:** `ETF_PUBLICATION_CALENDAR_AUTHORITY_REQUIRES_FIX`

### Bounded blocking findings

The corrected parser-derived schedule, PIT ordering, common-session rule and ETF
adapter passed review. Three source-authority defects remained. First, the
scientific acquisition constructor still accepted caller-supplied bytes, HTTP
status, final URL, redirect chain, headers and timestamps, so an approved URL
could label arbitrary look-alike bytes as official evidence. Second, the annual
parsers flattened page-wide cells and accepted plausible prefixes or generic
minimum row counts rather than proving complete traversal of one supported
calendar table and every early-close statement. Third, host/path/query matching
normalized non-canonical aliases, permitted explicit ports and did not validate
every redirect transition exactly. The authority remained non-certified and
unused; no downstream work or collection was authorized.

## POSTP1-001V2A-R2 — `CLOSE_ETF_CALENDAR_TRUSTED_ORIGIN_AND_PARSER_COMPLETENESS_V1`

**Status:** `IMPLEMENTATION COMPLETE / AWAITING FINAL INDEPENDENT EXACT-HASH xHIGH REVIEW`
**Dependency:** POSTP1-002V2A-R1 failure and its three bounded P1 findings
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Review model:** final independent xHigh review of the exact corrected calendar-authority hash
**Owner modules:** `btc_predictor/research/etf_publication_calendar.py`,
`btc_predictor/research/etf_calendar_semantics.py`
**Artifacts:** `prospective_evidence/etf_publication_calendar_authority_v1_r2/`
**Implementation commits:** `fcfeb937c0990bc87559d580c38061848fe6c579`
(trusted collector, parsers, tests and refreeze),
`02528bd6dc6c7512d8b114751d4b9032e7396f92` (compressed-fixture provenance completion)
and `7668d9a93ea841ad7fd33679eb46358b74549731` (authority binding of exact
format-reference fixture provenance), plus
`38ee8e14e786d74c5894a51699cf13f39c2e178d` (named material-rule hash-movement tests)

### Final corrected authority decision

Both failed authorities remain byte-preserved, non-authoritative, non-certified,
unused pre-data lineage: `a1ceb66b...7db0b9` and `b81c1702...b357af`. The final
corrected authority remains `ETF_PUBLICATION_CALENDAR_AUTHORITY_V1` and is
refrozen at:

```text
0524334396e529afbd057db25721b92c3074dd10205dd08be0946e512f99c855
```

It binds **12 material children** from one mechanical registry. The trusted
collector now selects an exact canonical profile URL, creates a standard
certificate- and hostname-verifying SSL context, performs and reads the HTTPS
GET itself, validates each observed redirect against an exact transition
registry, samples receipt time after reading the response, and directly creates
the acquisition record. Its production API accepts only a source-profile ID and
trusted receipt clock; no caller bytes, HTTP metadata, transport, session or
response object enter that API. Trusted acquisitions carry
`TRUSTED_HTTPS_COLLECTOR_V1`; parser fixtures carry
`TEST_FIXTURE_NON_AUTHORITATIVE` and fail scientific-store admission. This is a
trusted-process HTTPS boundary, not an offline cryptographic proof for detached
bytes.

Source identity uses exact raw canonical URL equality. Explicit ports,
credentials, fragments, path aliases, query aliases and any non-frozen redirect
hop refuse. The three source parsers capture table, section, row and cell
boundaries; select exactly one supported annual calendar table; traverse every
body row; enforce exact headers and the complete ordered semantic row census of
the retained source format; reject duplicate, missing, malformed or unknown
rows; and bind coverage only to the demonstrated years. NYSE additionally
requires every frozen early-close statement class and completely parses its
source-stated dates. A new year or changed census is unsupported until a
prospectively reviewed parser/source-format version is added.

The normalized-AST identity binds request construction, TLS transport,
redirects, response reading, receipt timing, acquisition construction and every
parser-completeness owner. Store admission replays trusted provenance, exact
profile identity, record digest, receipt timestamps, source parser and product
scope. The accepted PIT equality and future filtering, same-time conflict rule,
venue set, weekend/early-close/common-session rules and all ETF formula,
lookback, normalization, AUM, fund-completeness and revision semantics remain
unchanged.

### Authorization boundary

Classification is
`ETF_PUBLICATION_CALENDAR_AUTHORITY_V1_READY_FOR_FINAL_XHIGH_REVIEW`. This is the
final planned calendar-authority correction and authorizes only final independent
exact-hash xHigh review. It does not authorize POSTP1-001V2R1,
POSTP1-003R3, POSTP1-004 or collection. No prospective observation was
collected, no real Stage-B evaluation ran, BTC-019 sealed data was untouched and
Epic T was unchanged.

Validation used Python 3.12.14. The final trusted-origin/parser-completeness
suite passed 112 tests. The focused ETF/PIT/V1/V2 regression set passed 463
tests with 2 skips. The full suite passed 5,022 tests with 2 skips under
`-W error::RuntimeWarning`. Artifact restore/regeneration and
`python -m compileall btc_predictor` passed. Repository-wide
`git diff --check` continues to report only the pre-existing unrelated trailing
blank line in `prompts/review_epic.md`, which this ticket did not modify.

## POSTP1-002V2A-R2 — `FINAL_XHIGH_REVIEW_ETF_PUBLICATION_CALENDAR_AUTHORITY_V1`

**Status:** `COMPLETE / FAIL`
**Reviewed implementation:** `fcfeb937c0990bc87559d580c38061848fe6c579`,
`02528bd6dc6c7512d8b114751d4b9032e7396f92`,
`7668d9a93ea841ad7fd33679eb46358b74549731`, and
`38ee8e14e786d74c5894a51699cf13f39c2e178d`
**Review HEAD:** `8bebcc7c3349e22859c43743b6182a5659724dbd`
**Reviewed authority:** `0524334396e529afbd057db25721b92c3074dd10205dd08be0946e512f99c855`
**Review model:** GPT-5.6 Sol — Extra High (xHigh)
**Review result:** `FAIL — ETF CALENDAR TRUSTED ORIGIN BOUNDARY INVALID`
**Execution classification:** `ETF_PUBLICATION_CALENDAR_AUTHORITY_BLOCKED_BY_TRUSTED_ACQUISITION_BOUNDARY`

### Exact-hash and preserved-science result

Independent canonical-JSON regeneration reproduced the authority hash above.
All 12/12 material child hashes reproduce and equal their parent bindings. The
failed `a1ceb66b...7db0b9` and `b81c1702...b357af` directories remain unchanged,
non-authoritative, non-certified and unused with zero observations. Certified V1
`8915d991...fbfac7d7` and its 25 children and failed V2
`488251df...0ec0b6d` and its 21 children also reproduce unchanged.

The collector itself constructs its exact request, owns a certificate- and
hostname-verifying HTTPS context, forbids HTTP downgrade and caller transport
parameters, observes every exact redirect transition, reads the response and
then timestamps receipt. Exact raw URL matching, complete structured parser
traversal, fixture bindings, source-derived schedule replay, PIT filtering,
same-time conflict handling, the common-session reducer and the ETF adapter
passed review. The venue set, weekend/early-close rules and all ETF, Stage-B,
risk, stop and threshold science are unchanged.

### Blocking finding

One P1 trusted-origin defect remains. `CalendarEvidenceStore.put` publicly
admits any self-hashed acquisition mapping for which `_verify_source_snapshot`
can recompute fields and parser output. A hostile review constructed a complete
Nasdaq acquisition mapping from parser-valid official-looking fixture bytes,
the exact canonical URL, all required trusted collector/TLS/executable identity
fields and equal valid timestamps, computed its record SHA independently, and
successfully inserted it without executing the network collector. Rewriting a
fixture into that shape succeeds for the same reason. The store constructor also
rehydrates records through this identical route, so no immutable evidence
distinguishes trusted creation from caller-authored replay input. There is no
collector-only durable append path, non-forgeable persistence envelope or
separately frozen ingestion boundary inaccessible to scientific callers.

The required correction is an explicit architecture/authority decision that
creates an enforceable trusted persistence boundary and separately defines
rehydration evidence. Adding or checking another caller-computable JSON field or
self-hash is insufficient. This is not a uniquely mechanical review fix, so the
review changed no implementation or frozen artifact and created no review-fix
commit. The authority is not certified; POSTP1-001V2R1, POSTP1-003R3,
POSTP1-004 and collection remain blocked; BTC-019 and Epic T remain untouched.

Validation used Python 3.12.14. The focused calendar suite passed 112 tests; an
expanded ETF/PIT/V1/V2 relevant set passed 575 tests with 2 skips; and the full
suite passed 5,023 tests with 2 skips under `-W error::RuntimeWarning`. The two
skips are V2 composite owner-class cases that inherit component missing-history
behavior and do not cover this calendar authority. Artifact restoration,
independent fixture/census, URL/redirect, 64-state common-reducer and seven named
hash-movement probes, and `python -m compileall btc_predictor` passed.
Repository-wide `git diff --check` reports only the pre-existing user-owned
trailing blank line in `prompts/review_epic.md`, which this review left untouched.

## POSTP1-001V2B — `DEFINE_AND_FREEZE_TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH REVIEW`
**Dependency:** POSTP1-002V2A-R2 failure,
`ETF_PUBLICATION_CALENDAR_AUTHORITY_BLOCKED_BY_TRUSTED_ACQUISITION_BOUNDARY`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Review model:** independent xHigh review of the exact trusted-acquisition authority hash
**Owner modules:** `btc_predictor/research/trusted_acquisition.py`,
`btc_predictor/research/trusted_acquisition_persistence.py`, and the bounded
integration points in `btc_predictor/research/etf_publication_calendar.py`
**Artifacts:** `prospective_evidence/trusted_acquisition_persistence_authority_v1/`
**Implementation commit:** `201769231c32faa03f3f3e49c328d022047a1be3`

### Authority decision

`TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_V1` freezes exactly one architecture
decision: scientific acquisition creation is verified collector execution plus
possession of the collector-only Ed25519 private key plus collector-only durable
PostgreSQL append; rehydration is authoritative-table read plus offline envelope
verification against the frozen public key. A self-hash, provenance string,
copied executable identity, official-looking response, or in-memory insertion
cannot prove creation origin.

The collector completes exact source-profile selection, verified HTTPS,
endpoint/redirect/HTTP validation, receipt timestamping and complete parser/
product-scope validation before building and signing the canonical acquisition
payload. The domain-separated canonical signed message binds the payload digest,
envelope schema, trusted-acquisition authority and signing-key ID. The immutable
envelope binds the signed payload, payload digest, key ID, Ed25519 signature and
outer content hash. Strict schema, digest, authority, algorithm, key-registry and
signature failure all refuse.

V1 freezes one active production verification key and its SHA-256 fingerprint.
Its matching private key is not in the repository or artifacts, has no default
or fallback, is loaded only by the collector from an explicitly configured
owner-protected external secret file, and must match the frozen public registry.
Tests use a distinct injected test-only key and registry; test signatures fail
production verification.

The production origin store is
`research.etf_calendar_trusted_acquisitions`. Migration 0025 revokes public
table privileges, gives `btc_calendar_collector_writer` only SELECT/INSERT and
gives `btc_predictor_scientific_reader` only SELECT; UPDATE/DELETE are explicitly
revoked. The writer API verifies a complete envelope then executes one
idempotent PostgreSQL INSERT in the caller transaction. Corrections are new
signed rows. `CalendarEvidenceStore` remains only a replay/test cache and admits
source acquisitions solely by verified signed envelope.

### Implementation notes and verification boundary

The frozen authority definition hash is:

```text
c3619b7a72d2ee04247139f47130b995e8ef00514c6e2a736435ba4f2a223554
```

It binds **8 material children** from one mechanical registry: the production
public-key registry, canonical signed-message contract, payload/envelope schema,
collector creation and secret-provisioning contract, PostgreSQL persistence and
privilege contract, creation/rehydration/failure contract, threat/security
boundary and normalized-AST executable-semantic manifest. The manifest binds
the message/digest/signature owners, collector signing and creation, replay-store
admission, PostgreSQL append and database rehydration. `cryptography==50.0.1`
is pinned and a deterministic test-only compatibility vector is frozen.

Hostile tests construct parser-valid official-looking source mappings with all
trusted strings, the current semantic identity and recomputed content hashes;
unsigned admission refuses. Random and test-key production signatures refuse.
Changing response bytes/digest, URL, redirects, venue/profile, `available_at`,
collector semantic identity or parser identity while recomputing all ordinary
hashes refuses. Signature and key substitutions refuse. A legitimate signed
envelope reloads in a fresh process, reproduces payload identity and supports
calendar source replay.

Ed25519 proves possession of the trusted collector key for the exact payload.
Together with the frozen verified-HTTPS collector and exclusive key/persistence
privileges this establishes the project's origin boundary; it does not claim an
independent third-party cryptographic TLS transcript. Collector-host or private-
key compromise remains outside this boundary and requires collection stop plus
a new reviewed authority/key-registry version.

Classification is
`TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_V1_READY_FOR_XHIGH_REVIEW`.
This certifies nothing by itself. The required order remains: independent review
of this exact hash; only after PASS, one bounded calendar integration/refreeze;
then independent calendar closure review; then POSTP1-001V2R1. No observations
were collected and no Stage-B evaluation ran. Calendar certification, V2R1,
POSTP1-003R3, POSTP1-004 and collection remain blocked; BTC-019 and Epic T are
unchanged.

Validation used Python 3.12.14. The hostile cryptographic/persistence suite
passed 23 tests; the focused calendar/cryptography/migration suite passed 159;
the expanded calendar, PIT, artifact, V1 and failed-V2 regression set passed
640 tests with 2 inherited composite skips; and the full suite passed 5,046
tests with those same 2 skips under `-W error::RuntimeWarning`. Artifact
regeneration/restoration, the production-public-key match check,
`python -m compileall btc_predictor`, and scoped diff checking passed. The
repository-wide diff check continues to report only the pre-existing unrelated
trailing blank line in `prompts/review_epic.md`, which this ticket did not
modify.

## POSTP1-002V2B — `INDEPENDENT_XHIGH_REVIEW_TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_V1`

**Status:** `COMPLETE / FAIL`
**Reviewed implementation:** `201769231c32faa03f3f3e49c328d022047a1be3`
**Documentation handoff:** `128119d2501144c5b49663f4cceddd008a7d7529`
**Reviewed authority:** `c3619b7a72d2ee04247139f47130b995e8ef00514c6e2a736435ba4f2a223554`
**Review model:** GPT-5.6 Sol — Extra High (xHigh)
**Review result:** `FAIL — TRUST REGISTRY INJECTION INVALID`
**Execution classification:** `TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_REQUIRES_FIX`

### Exact-hash, key and preserved-science result

Independent canonical-JSON regeneration reproduced the authority hash. All
8/8 material child hashes reproduce and equal the bindings in the parent. The
single active Ed25519 production public key decodes to 32 bytes and its frozen
fingerprint reproduces. A scan of tracked and untracked non-ignored project
files plus marker searches across Git history found no recognizable production
private-key material. The production private key was not available to the
reviewer, so possession and deployment matching were not independently
demonstrated.

The domain-separated message and payload digest bind the intended public
identities, public-key-only and random-signature forgery refuse under an
unmodified production registry, and payload tampering cannot be rescued by
ordinary hash recomputation. The failed calendar authority, certified V1 and
failed V2 hashes reproduce unchanged. No calendar, parser, PIT,
common-session, ETF, Stage-B, risk, stop or threshold science changed. No
observation was collected and no real Stage-B evaluation ran.

### Blocking findings

Four independent P1 boundaries fail.

1. Production trust roots are caller-replaceable. `verify_envelope`,
   `CalendarEvidenceStore`, `PostgresTrustedAcquisitionAppender` and
   `rehydrate_verified_envelopes` all accept arbitrary registries. A test key
   plus injected registry successfully produced normalized scientific calendar
   evidence, rehydrated an unmarked envelope and reached a PostgreSQL INSERT.
   More strongly, `PRODUCTION_KEY_REGISTRY` is a mutable dictionary captured by
   the default arguments; replacing it in place makes the default production
   verifier and store accept the test key. The production path therefore does
   not have a fixed frozen trust root.
2. The production creation/durability result is capability-injectable and can
   precede commit. `collect_official_calendar` accepts any signer and appender;
   a test signer plus fake appender returning the expected hash reports success
   without persistence. The PostgreSQL appender executes inside a caller-owned
   transaction and returns the envelope hash without commit or durable
   confirmation. A real PostgreSQL transaction contained the returned row and
   then rolled back to zero durable rows after reported success.
3. Executable binding is incomplete and is not enforced by production paths.
   Canonical serialization, public-key decoding and external private-key
   loading are not direct owners in the frozen executable manifest. Mutating
   public-key decoding or external key loading does not move the top authority
   on regeneration; a semantics-preserving source mutation of canonical
   serialization also does not move it. Although a verifier-body mutation moves
   the regenerated hash, production verification never compares runtime
   identity with the frozen artifact: a hostile permissive verifier admitted an
   invalid signature under the old artifact.
4. Fresh PostgreSQL deployment is not closed. Migration 0025 hard-codes two
   roles but neither repository migrations nor deployment documentation
   provision them. A disposable PostgreSQL 17.9 database failed migration at
   the GRANT because the roles did not exist. When the reviewer manually
   created isolated no-login roles, actual ACL probes did enforce collector
   SELECT/INSERT-only, reader SELECT-only, no role memberships, no schema
   CREATE and no PUBLIC table privileges. The table owner was the
   infrastructure superuser; the required non-owner/non-superuser application
   credential assumption is not documented.

Two additional P2 contract defects were reproduced. Strict Base64 verification
accepts an alternate non-canonical pad-bit encoding of the same 64-byte
signature, and Boolean `true` is accepted as envelope `schema_version = 1`.
The external-key loader refuses missing paths, directories, permissive modes,
RSA keys and wrong/test Ed25519 keys, but checks mode bits without checking
`st_uid` and no deployment authority documents the effective-UID assumption.

These are authority and deployment decisions, not uniquely mechanical review
fixes. The review therefore changed no implementation or frozen artifact and
created no review-fix commit. The trusted-persistence authority is not
certified; calendar integration/refreeze, V2R1, POSTP1-003R3, POSTP1-004 and
collection remain blocked. BTC-019 and Epic T remain untouched.

Validation used Python 3.12.14 with `cryptography 50.0.1`. The focused existing
suite passed 159 tests and the full suite passed 5,046 tests with 2 inherited
composite skips under `-W error::RuntimeWarning`. Independent hostile probes
covered registry substitution, fake capability injection, rollback durability,
fresh migration and actual role ACLs, strict encodings, owner checks, artifact
regeneration, child mutation and runtime semantic mutation. `python -m
compileall btc_predictor` passed. Repository-wide `git diff --check` reports
only the pre-existing user-owned trailing blank line in
`prompts/review_epic.md`, which this review left untouched.

## POSTP1-001V2B-R1 — `CLOSE_TRUSTED_ACQUISITION_PRODUCTION_BOUNDARIES_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED REPEAT INDEPENDENT EXACT-HASH xHIGH REVIEW`
**Dependency:** POSTP1-002V2B failure,
`TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_REQUIRES_FIX`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Review model:** repeat independent xHigh review of the exact corrected authority hash
**Artifacts:** `prospective_evidence/trusted_acquisition_persistence_authority_v1_r1/`
**Implementation commits:** `97927f2702aa524f1551b6f1b0c8f76d61efad12`,
final key-loader/refreeze hardening `f6240a3d2044311e4124fdad06ffcacafdb47eba`

### Bounded correction and frozen result

The failed `c3619b7a...223554` directory remains immutable, non-authoritative,
uncertified, unused, and superseded before any observation. R1 preserves the
Ed25519 algorithm, production key ID, public-key fingerprint and domain
separator, and refreezes `TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_V1` at:

```text
240985bf042bc6b9910e39f6c5e170dc22a0385d93ef2f17fecc21c0adee7bd0
```

Nine mechanically enumerated material children bind the immutable production
key authority; canonical signed-envelope encoding; production signing and
POSIX single-descriptor private-key loading; fixed-key verification and
rehydration; internally owned production collection; commit-confirmed
PostgreSQL persistence; deterministic role/bootstrap privileges; creation
versus replay; the threat boundary; and the normalized-AST runtime semantic
closure.

Production verification, `CalendarEvidenceStore`, persistence, rehydration and
collection accept no caller registry, alternate key, signer, appender or
connection. Test keys are confined to explicitly non-authoritative helpers and
fail every production admission path. The public registry is an immutable
mapping proxy over an unexposed frozen key. Authoritative persistence verifies
the production signature, owns INSERT and COMMIT, opens a distinct connection,
reconstructs and verifies the exact envelope, cross-checks denormalized
projections and returns only after equality. Commit or confirmation ambiguity
fails as `TRUSTED_ACQUISITION_COMMIT_UNCONFIRMED`; conflicts succeed only when
the already-persisted envelope is identical.

Every production boundary attests material runtime identity against the
persisted executable manifest, its parent binding and the frozen top identity.
Schema version is exact integer `1`; signature and public-key Base64 strictly
decode and canonically re-encode. The key loader requires POSIX, opens once with
required `O_NOFOLLOW`, validates a regular owner-only file owned by
`geteuid()`, and derives the frozen public key. Migration 0025 provisions
idempotent NOLOGIN, non-privileged group roles before GRANT, refuses unsafe
existing roles, revokes schema CREATE, and documents infrastructure ownership.

No calendar source/parser, PIT, common-session, ETF, Stage-B, risk, stop or
threshold science changed. No observation was collected and no Stage-B
evaluation ran. The failed calendar authority and failed V2 remain unchanged.
Calendar integration/refreeze, V2R1, POSTP1-003R3, POSTP1-004 and collection
remain blocked. Classification is
`TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_V1_READY_FOR_REPEAT_XHIGH_REVIEW`.

Focused correction validation passed 35 tests. The combined migration,
calendar, V1/V2 integrity, governance and trust regression set passed 412 tests
with 2 inherited composite skips using Python 3.12.14 and
`cryptography==50.0.1`. Artifact regeneration/restoration and runtime
attestation passed. Local PostgreSQL was not running and no database URL was
configured, so actual fresh-cluster ACL and committed-row visibility evidence
is deferred to repeat review; deterministic SQL and transaction fixtures pass.
Full-suite validation, compileall and diff checks are recorded in the final
implementation handoff: 5,058 tests passed with 2 inherited composite skips
under `-W error::RuntimeWarning`; compileall, artifact restoration, preserved-
hash checks and the scoped diff check passed. The repository-wide diff check
reports only the pre-existing user-owned trailing blank line in
`prompts/review_epic.md`, which this ticket left untouched.

## POSTP1-002V2B-R1 — `REPEAT_XHIGH_REVIEW_CORRECTED_TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_V1`

**Status:** `COMPLETE / FAIL`
**Reviewed implementation:** `97927f2702aa524f1551b6f1b0c8f76d61efad12`,
`f6240a3d2044311e4124fdad06ffcacafdb47eba`
**Reviewed HEAD:** `ed96eee973b1185f5fc9c50f47264575e9aa150d`
**Reviewed authority:** `240985bf042bc6b9910e39f6c5e170dc22a0385d93ef2f17fecc21c0adee7bd0`
**Review model:** GPT-5.6 Sol — Extra High (xHigh)
**Review result:** `FAIL — PRODUCTION VERIFICATION AUTHORITY INVALID`
**Execution classification:** `TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_REQUIRES_FIX`

Independent canonical-JSON regeneration reproduced the corrected parent and all
9/9 material child hashes; every child equals its parent binding. The Ed25519
production public-key fingerprint reproduced as
`8540303bf79b540bac83ef4dbf7315007c8ab7840fe017ee0b748177063443b9`.
The immutable supported registry API, fixed production signatures, strict schema
and Base64, single-descriptor POSIX key loading, sealed store, owned commit,
independent exact-envelope readback, projection checks, deterministic role SQL,
and preserved scientific lineage passed their focused checks.

Two P1 boundaries remain open. First, runtime attestation compares normalized
function ASTs with the persisted executable manifest but never compares the
effective `_PRODUCTION_VERIFICATION_KEY` or the other production-critical
runtime values with the parent-bound signing-key and signed-message contracts.
An isolated replacement of that effective key leaves attestation passing and
makes `verify_production_envelope` accept an envelope from the replacement key.
Second, production persistence opens `BTC_PREDICTOR_DATABASE_URL` and begins the
write without validating the connected identity's collector-writer membership,
non-owner status, or non-superuser status. It can therefore claim the frozen ACL
boundary while operating through an infrastructure-authority credential.

No PostgreSQL URL was configured and the local server did not respond, so fresh
migration, live role/ACL, and durable-visibility validation were not run:
`POSTGRES_RUNTIME_VALIDATION_ENVIRONMENT_UNAVAILABLE`. This absence does not
prevent the present fail verdict because both blocking defects reproduce from
the production code, but live PostgreSQL validation remains required after
correction before certification. The focused calendar/migration/trust suite
passed 171 tests. The full suite passed 5,058 tests with two inherited V2
composite-owner skips under `-W error::RuntimeWarning` using Python 3.12.14 and
`cryptography 50.0.1`; those skips do not exercise this authority. Compileall
passed. Repository-wide `git diff --check` reports only the pre-existing
user-owned trailing blank line in `prompts/review_epic.md`, which remained
untouched. No authority artifacts or implementation were changed and there is
no review-fix commit. Calendar integration/refreeze, V2R1, POSTP1-003R3,
POSTP1-004 and prospective collection remain blocked; BTC-019 and Epic T remain
untouched.

## POSTP1-001V2B-R2 — `CLOSE_TRUSTED_ACQUISITION_RUNTIME_MATERIAL_AND_DATABASE_IDENTITY_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED FINAL INDEPENDENT EXACT-HASH xHIGH REVIEW`
**Dependency:** POSTP1-002V2B-R1 failure,
`TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_REQUIRES_FIX`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Review model:** final independent xHigh review of the exact corrected authority hash
**Artifacts:** `prospective_evidence/trusted_acquisition_persistence_authority_v1_r2/`
**Implementation commit:** `c1edd5686516bae0634a561bd69c251359c36d98`
**Determinism regression commit:** `180ad8c1f14b165eedae60c32bf3270066ac8930`

### Final bounded correction and frozen result

The failed `240985bf...e7bd0` R1 directory remains immutable,
non-authoritative, uncertified, unused, and superseded before any observation.
R2 preserves Ed25519, key ID
`BTC_ETF_CALENDAR_COLLECTOR_ED25519_V1`, public-key fingerprint
`8540303b...3443b9`, and domain separator
`BTC_PREDICTOR_TRUSTED_ACQUISITION_ENVELOPE_V1` exactly. It refreezes the final
pre-data candidate at:

```text
bd55a3c0043c636f9e60db54e8f0d9fc72effd4e795b4518cad518608702c4fc
```

The nine-child mechanical census now binds two final corrections. First, every
production boundary uses one composed assertion requiring both the normalized-
AST executable identity and exact effective material values. Expected values
are read only from persisted signing-key and signed-message children after
their child digests, parent digest, child bindings, and exact frozen parent hash
verify. The live constants, effective `_PRODUCTION_VERIFICATION_KEY`, registry
keys/values and count must equal those artifacts exactly. Replacement of the
effective key with another valid Ed25519 key, registry replacement, or drift in
authority, envelope, domain, algorithm, key ID, key bytes, fingerprint,
authority version or status refuses before production evidence can verify.
Artifact resolution is package/repository-relative and independent of cwd.

Second, authoritative INSERT and independent confirmation each query their
actual PostgreSQL connection. The fixed NOLOGIN collector group must retain all
six non-privileged role attributes and no parent-role membership. `session_user`
or `current_user` must be its member; both must be non-superusers and non-owners
of the connected database, `research` schema and trusted table. Effective
`current_user` must have table SELECT/INSERT and schema USAGE, and must not have
UPDATE, DELETE or schema CREATE. Failure is distinct as
`TRUSTED_ACQUISITION_DATABASE_IDENTITY_INVALID` and occurs before INSERT. The
same configured collector login is intentionally used for confirmation, whose
independent connection is revalidated before SELECT.

### Verification evidence and safety

The hostile cryptographic/persistence suite passes 73 tests. A disposable
PostgreSQL 17 server passed a fresh complete migration chain through 0025 with
no role pre-creation, a safe-role idempotence migration, both group roles across
LOGIN/SUPERUSER/CREATEDB/CREATEROLE/REPLICATION/BYPASSRLS/foreign-membership
refusals, exact collector/reader/PUBLIC ACL checks, and real connected-identity
checks for normal collector, reader, unrelated, database owner, table owner,
schema owner, superuser, extra UPDATE, extra DELETE and schema CREATE logins.
Real commit plus independent readback, exact retry idempotence, conflicting
uniqueness, constraint failure and post-commit confirmation failure also pass
through the deterministic non-production signing boundary. Disposable
databases and roles were removed after validation.

The focused calendar/migration/trust regression set passes 209 tests with the
opt-in live test skipped. The final-tree full Python 3.12 suite passes 5,096
tests with three skips under `-W error::RuntimeWarning`; the additional third
skip is that same opt-in PostgreSQL test already exercised separately above.

The artifact regenerates byte-identically across input ordering, two
`PYTHONHASHSEED` values, alternate cwd, fresh processes and fresh artifact
directories. V1 `8915d991...fbfac7d7`, failed V2
`488251df...0ec0b6d`, failed calendar `05243343...f99c855`, and both failed
trusted-persistence directories remain unchanged. No calendar/parser/PIT,
common-session, ETF, Stage-B, risk, stop or threshold semantics changed. No
observation was collected and no Stage-B evaluation ran. The authority is not
certified; calendar integration/refreeze, V2R1, POSTP1-003R3, POSTP1-004 and
collection remain blocked. Classification is
`TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_V1_READY_FOR_FINAL_XHIGH_REVIEW`.

## POSTP1-002V2B-R2 — `FINAL_XHIGH_REVIEW_TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_V1`

**Status:** `COMPLETE / FAIL`
**Reviewed implementation:** `c1edd5686516bae0634a561bd69c251359c36d98`
**Determinism regression:** `180ad8c1f14b165eedae60c32bf3270066ac8930`
**Reviewed HEAD:** `8827aea0e3a1255c8a4ee9090392cb3848dfdde7`
**Documentation handoff:** `7be253e1e62353e085c80e38b889ba1e98e1ce13`
**Reviewed authority:** `bd55a3c0043c636f9e60db54e8f0d9fc72effd4e795b4518cad518608702c4fc`
**Review model:** GPT-5.6 Sol — Extra High (xHigh)
**Review result:** `FAIL — DATABASE IDENTITY AUTHORITY INVALID`
**Execution classification:** `TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_REQUIRES_FIX`

Independent canonical-JSON regeneration reproduced the R2 parent and all 9/9
material child hashes; all 9/9 children equal their parent bindings. The
production signing key and protocol values are loaded from independently
persisted, digest-verified, exact-parent-bound children, and replacement key,
registry and protocol values refuse. The real disposable PostgreSQL 17 test
passed independently, including fresh and safe-role migrations, all 14 unsafe
role cases, ACL and connected-identity matrices, commit/readback, transaction
and confirmation failures, idempotence, conflicts and cleanup.

One P1 boundary remains open. The executable manifest hashes the AST of the
database identity functions, but it does not bind the effective module-level
`COLLECTOR_ROLE` value (or the associated effective database authority
identifiers) as frozen runtime material. The material-value assertion covers
only signing-key and signed-message values. In an isolated regression,
replacing `COLLECTOR_ROLE` with `attacker_controlled_safe_group` left
`assert_frozen_production_authority()` passing, and the actual identity snapshot
then queried membership in that replacement role. A connection authorized by
an alternate safe group can therefore satisfy the production identity check
without authorization through the frozen `btc_calendar_collector_writer`
group. The correction must parent-bind the effective database authority values
and refuse such replacement before identity validation or INSERT. No automatic
R3 is created by this review.

The stale nonexistent implementation and determinism SHAs in the R2 handoff
were mechanically corrected to the actual commits above. This documentation-
only provenance repair did not move the scientific authority hash. The hostile
persistence/cryptographic suite passed 73 tests; the focused calendar,
migration and trust set passed 209 tests with the explicitly opt-in PostgreSQL
test skipped; that test separately passed against PostgreSQL 17; and the full
suite passed 5,096 tests with three explained skips under Python 3.12.14,
`cryptography 50.0.1` and `-W error::RuntimeWarning`. Compileall passed. The
authority remains uncertified; calendar integration/refreeze, V2R1,
POSTP1-003R3, POSTP1-004 and prospective collection remain blocked. BTC-019 and
Epic T remain untouched.

## POSTP1-001V2B-R3 — `BIND_TRUSTED_ACQUISITION_DATABASE_AUTHORITY_RUNTIME_IDENTIFIERS_V1`

**Status:** `DONE / PASSED FINAL INDEPENDENT EXACT-HASH xHIGH CLOSURE REVIEW`
**Dependency:** POSTP1-002V2B-R2 failure,
`TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_REQUIRES_FIX`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Review model:** final independent xHigh closure review of the exact corrected authority hash
**Artifacts:** `prospective_evidence/trusted_acquisition_persistence_authority_v1_r3/`
**Implementation commit:** `c9c7771be532e5efbec1b79c776807d6ae3d0fa9`

### Final micro-correction and frozen result

The failed R2 authority `bd55a3c0...02c4fc` remains immutable,
non-authoritative, uncertified, unused, and superseded before any observation.
R3 preserves all accepted cryptographic, PostgreSQL identity, ACL, transaction,
commit/readback, projection and production-isolation behavior and refreezes the
nine-child authority at:

```text
02f96203bf4ff21a5603161c54db2e5325f81deacfb0af5caa1478c2f1a12772
```

The existing parent-bound PostgreSQL persistence child now freezes the exact
runtime collector role, authoritative schema, qualified table, SQLAlchemy table
schema/name/fullname, and deployment database-URL environment-key name. The URL
secret/value remains external and is not bound. The live material snapshot
compares these identifiers together with the accepted cryptographic/protocol
material after exact parent, child digest and parent-binding verification. The
identity query's short table name derives from the attested SQLAlchemy table
object instead of an independent literal. Runtime replacement of the role,
schema, qualified table, table object, or environment-key name refuses before
database use; write and independent confirmation recheck frozen material.

Deterministic regressions cover each database contract field, runtime scalar
and table-object replacement, child/top-hash movement, non-execution of the
identity query on central-attestation failure, and regeneration across child
ordering, hash seeds, cwd, processes and output directories. Disposable
PostgreSQL validation includes an independently safe alternate NOLOGIN group
and a login authorized only through it; replacing the runtime collector role
refuses on frozen material before opening a connection. The complete accepted
R2 migration, unsafe-role, ACL, identity, durability, failure, idempotence,
conflict and cleanup matrix remains covered.

Validation used Python 3.12.14 and `cryptography==50.0.1`. The focused hostile
cryptographic/persistence suite passed 91 tests; the broader calendar,
migration, trusted-persistence and V1/V2 integrity set passed 603 tests with
three explained skips; the opt-in disposable PostgreSQL 17 test separately
passed; and the full suite passed 5,114 tests with those same three skips under
`-W error::RuntimeWarning`. Artifact restoration, multi-process/hash-seed/cwd/
fresh-directory determinism, preserved-lineage checks, compileall and scoped
diff checking passed.

No calendar source/parser/PIT, common-session, ETF, Stage-B, risk, stop or
threshold semantics changed. No observation was collected and no real Stage-B
evaluation ran. The authority is not certified; calendar integration/refreeze,
V2R1, POSTP1-003R3, POSTP1-004 and collection remain blocked. Classification is
`TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_V1_READY_FOR_FINAL_CLOSURE_XHIGH_REVIEW`.
No POSTP1-001V2B-R4 may be created.

## POSTP1-002V2B-R3 — `FINAL_CLOSURE_XHIGH_REVIEW_TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_V1`

**Status:** `COMPLETE / PASS`
**Reviewed implementation:** `c9c7771be532e5efbec1b79c776807d6ae3d0fa9`
**Documentation handoff reviewed:** `2a1761408812daffabb73cc19ab093ab3589350f`
**Review closure commit:** `3522c89ad0807be942198b82e5d71248042e221a`
**Reviewed authority:** `02f96203bf4ff21a5603161c54db2e5325f81deacfb0af5caa1478c2f1a12772`
**Review model:** GPT-5.6 Sol — Extra High (xHigh)
**Review result:** `PASS`
**Execution classification:** `TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_CERTIFIED_FOR_CALENDAR_INTEGRATION`

Independent canonical-JSON regeneration reproduced the exact R3 parent and all
9/9 mechanically enumerated material children; all 9/9 child digests reproduce
and equal their parent bindings. The persisted R3 parent independently retains
the exact three failed predecessors `c3619b7a...223554`,
`240985bf...e7bd0`, and `bd55a3c0...02c4fc` as non-authoritative,
non-certified, zero-observation candidates superseded before use. Those
directories, the failed ETF calendar authority `05243343...f99c855`, certified
V1 `8915d991...fbfac7d7`, and failed V2 `488251df...0ec0b6d` are unchanged.

The parent-bound PostgreSQL child freezes the effective collector role, schema,
qualified table, SQLAlchemy table schema/name/fullname, and database-URL
environment-key name. Expected values come only through persisted exact-parent,
child-digest and parent-child-binding verification. Independent runtime
substitution of each scalar or table-object identity refuses at the composed
executable/material authority assertion before database identity evaluation or
connection use. Both write and independent confirmation recheck frozen material;
the actual identity query derives its short name from the attested table object.
Representative role, schema, table, table-object, membership, ownership,
required/forbidden privilege and configuration-key mutations move both the
owning child hash and top authority hash.

The preserved key/protocol, production-API isolation, strict encoding,
private-key file, durability, ACL, projection and executable-semantic boundaries
all pass. Disposable PostgreSQL 17.9 independently passed the alternate-safe-
group exact-authority refusal, fresh/idempotent migrations, unsafe-role, ACL,
connected-identity, commit/readback, transaction and confirmation failure,
idempotence, conflict and cleanup cases; cleanup probes found no leftover test
databases or roles.

The focused persistence suite passed 91 tests. The broader calendar, migration,
trusted-persistence and V1/V2 set passed 603 tests with three explained skips:
two composite cases inherit component behavior and the PostgreSQL case is
explicitly opt-in and was run separately. The full Python 3.12.14 suite passed
5,114 tests with the same three skips under `-W error::RuntimeWarning` using
`cryptography==50.0.1`; compileall and the reviewed-range diff check passed. The
repository-wide diff check reports only the pre-existing user-owned trailing
blank line in `prompts/review_epic.md`, which this review left untouched.

No finding exists and no review-fix commit was created. No calendar, PIT,
common-session, ETF, Stage-B, risk, stop or threshold science changed; no
prospective observation was collected and no real Stage-B evaluation ran.
`TRUSTED_ACQUISITION_PERSISTENCE_AUTHORITY_V1` is closed absent a concrete later
integration defect. This PASS authorizes only bounded ETF-calendar
integration/refreeze against the exact certified hash. V2R1, POSTP1-003R3,
POSTP1-004 and prospective collection remain blocked; BTC-019 and Epic T remain
untouched.

## POSTP1-001V2A-I1 — `INTEGRATE_CERTIFIED_TRUSTED_PERSISTENCE_INTO_ETF_CALENDAR_AUTHORITY_V1`

**Status:** `IMPLEMENTATION COMPLETE / AWAITING INDEPENDENT EXACT-HASH xHIGH INTEGRATION CLOSURE REVIEW`
**Dependency:** POSTP1-002V2B-R3 PASS at certified trusted-persistence authority
`02f96203bf4ff21a5603161c54db2e5325f81deacfb0af5caa1478c2f1a12772`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Required review:** POSTP1-002V2A-I1, independent exact-hash xHigh integration closure review
**Artifacts:** `prospective_evidence/etf_publication_calendar_authority_v1_i1/`
**Implementation commit:** `c040d2027abe8a7adb64be64a6450b6434bc6543`

### Integrated frozen result

The three failed calendar candidates `a1ceb66b...7db0b9`,
`b81c1702...b357af`, and `05243343...f99c855` remain immutable,
non-authoritative, non-certified, zero-observation candidates superseded before
use. The integrated successor preserves all accepted source profiles, exact
URLs, TLS and redirect policy, parser format censuses, annual coverage,
early-close, PIT, common-session and ETF feature semantics and refreezes the
13-child authority at:

```text
b499c6a4d1a8a6c25c6b108279831f26508742de97bdbcd57c7bee58e584e076
```

The new material `trusted_acquisition_persistence_dependency` child binds the
exact certified scientific dependency hash, required certification status,
production signed-envelope admission, rehydration/replay handoff and refusal
semantics. It explicitly makes unsigned/self-hashed snapshots, provenance
strings and non-production envelopes non-authoritative. Ed25519 keys,
PostgreSQL identities and privileges, private-key loading and transaction
durability remain delegated to the certified trusted-persistence authority and
are not duplicated by the calendar.

The existing production admission chain remains
`CalendarEvidenceStore.put -> verify_production_envelope ->
assert_frozen_production_authority`; the calendar dependency assertion also
verifies the persisted calendar parent/child binding and exact certified
runtime owner identity. Dependency mutation moves both the owning child and
top hash. Runtime trusted-authority replacement refuses before a signed
acquisition can become calendar evidence. Test-only envelopes remain usable
only through the explicitly non-authoritative replay boundary; fresh-process
replay requires no signing private key.

Focused calendar and trusted-persistence integration tests pass (209 tests).
The broader calendar, migration, trusted-persistence, ETF and V1/V2 integrity
set passes 625 tests with three explained skips. Deterministic
regressions cover child-order changes, multiple hash seeds, alternate cwd,
fresh processes and output directories, exact dependency mutation, calendar
and runtime dependency mismatch, direct unsigned/self-hashed refusal,
non-production-envelope refusal, and source-to-schedule-to-venue replay. The
full suite passes 5,120 tests with the same three skips; compileall and scoped
diff checks pass under Python 3.12.14. The
repository-wide diff check continues to report only the pre-existing
user-owned trailing blank line in `prompts/review_epic.md`, which this ticket
left untouched.

No prospective observation was collected and no real Stage-B evaluation ran.
This implementation does not certify the calendar authority and authorizes
only POSTP1-002V2A-I1. POSTP1-001V2R1, POSTP1-003R3, POSTP1-004, collection,
BTC-019 and Epic T remain blocked or untouched as applicable. Classification
is `ETF_PUBLICATION_CALENDAR_AUTHORITY_V1_READY_FOR_FINAL_INTEGRATION_XHIGH_REVIEW`.

## POSTP1-002V2A-I1 — `FINAL_INTEGRATION_XHIGH_REVIEW_ETF_PUBLICATION_CALENDAR_AUTHORITY_V1`

**Status:** `COMPLETE / FAIL`
**Reviewed implementation:** `c040d2027abe8a7adb64be64a6450b6434bc6543`
**Documentation handoff reviewed:** `bd103553a891db70eb648372e556bc21338bd3b4`
**Reviewed authority:** `b499c6a4d1a8a6c25c6b108279831f26508742de97bdbcd57c7bee58e584e076`
**Review model:** GPT-5.6 Sol — Extra High (xHigh)
**Review result:** `FAIL — CALENDAR DEPENDENCY CALL-SITE CLOSURE INVALID`
**Execution classification:** `ETF_PUBLICATION_CALENDAR_AUTHORITY_REQUIRES_FIX`

Independent canonical-JSON regeneration reproduced the exact parent and all
13/13 mechanically enumerated material children; every child digest reproduces
and equals its parent binding. The certified trusted-persistence authority
`02f96203...1a12772` independently reproduces with all 9/9 children and remains
closed and unchanged. The calendar dependency child contains the required exact
authority identity, certification status, signed-envelope requirement, replay
handoff and failure semantics. Each requested dependency-field mutation moves
both the child and parent hashes. Eleven of the twelve shared R2 children are
identical; only the integration-aware executable manifest moved, and the new
dependency child was added. Failed calendar lineage, certified V1 and failed V2
reproduce unchanged.

One P1 integration defect blocks certification. The standalone
`assert_trusted_persistence_dependency()` correctly rejects calendar parent,
dependency child, expected dependency version/hash, live dependency identity
and central frozen-authority mismatches, but no authoritative admission path
calls it. `CalendarEvidenceStore.put()` calls only
`verify_production_envelope()`. Consequently, when that verifier successfully
validates evidence under the installed persistence authority, calendar runtime
expected-hash/version replacement, persisted calendar-parent replacement, or
persisted dependency-child replacement is not inspected and the evidence is
admitted. A hypothetical later otherwise-valid persistence authority would be
accepted without first detecting that it differs from the exact dependency
frozen by this calendar. The executable manifest hashes both functions but does
not make the missing call edge true. The required correction is mechanical:
every authoritative calendar acquisition/replay admission must execute the
exact calendar dependency assertion before source evidence becomes scientific
calendar evidence, with regressions for every mismatch class. Any correction
changes the integration executable manifest and parent hash and therefore needs
a new independent exact-hash review; this review did not alter or refreeze the
candidate.

All preserved source-profile, parser/census, PIT, common-session and ETF-science
children are hash-identical to R2, and their regressions pass. Unsigned,
self-hashed and non-production evidence remains refused; test-only replay stays
explicitly non-authoritative. The focused calendar/trusted-persistence suite
passed 209 tests. The independently reconstructed broader calendar, migration,
trusted-persistence, ETF and V1/V2 set passed 619 tests with three explained
skips: two V2 composites inherit component behavior and the disposable
PostgreSQL test is explicitly opt-in. The full suite passed 5,120 tests with
the same three skips under Python 3.12.14 and `-W error::RuntimeWarning`;
compileall passed. Repository-wide `git diff --check` reports only the
pre-existing user-owned trailing blank line in `prompts/review_epic.md`, which
this review left untouched.

No prospective observation was collected and no real Stage-B evaluation ran.
The calendar remains uncertified. POSTP1-001V2R1, POSTP1-003R3, POSTP1-004 and
collection remain blocked; BTC-019 and Epic T remain untouched. The certified
trusted-persistence authority is not reopened because the defect is solely in
the calendar's admission call-site composition.

## POSTP1-001V2A-I1-R1 — `CLOSE_ETF_CALENDAR_EXACT_DEPENDENCY_CALL_SITE_V1`

**Status:** `IMPLEMENTATION COMPLETE / AWAITING INDEPENDENT EXACT-HASH xHIGH CALL-SITE CLOSURE REVIEW`
**Dependency:** POSTP1-002V2A-I1 failure,
`ETF_PUBLICATION_CALENDAR_AUTHORITY_REQUIRES_FIX`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Required review:** independent exact-hash xHigh call-site closure review
**Artifacts:** `prospective_evidence/etf_publication_calendar_authority_v1_i1_r1/`
**Implementation commit:** `8a2b41480eebd7aff31a2f087d8bf5a41360c3bc`

### Bounded correction and frozen result

The failed I1 authority `b499c6a4...e584e076` remains immutable,
non-authoritative, non-certified, unused, and superseded before any prospective
observation. The corrected successor preserves the exact certified
trusted-persistence dependency `02f96203...1a12772` and refreezes the 13-child
calendar authority at:

```text
901f572e03781030906cd6fe72a73ec5804f9ffbdefe6a8a944c067f7fd9853f
```

An explicit dependency-guard composition layer now executes
`assert_trusted_persistence_dependency()` before effective entry to
`CalendarEvidenceStore.put`, `get`, `records`, `envelopes`, and
`collect_official_calendar`. Admission therefore checks the exact calendar
parent, dependency child and binding, expected dependency version/hash,
effective dependency identity and certified central production authority
before envelope verification or any store mutation. Existing admitted records
cannot be returned or scientifically replayed after a dependency mismatch, and
production collection refuses before HTTPS, private-key loading, signing or
persistence. The explicitly non-authoritative test-only collector remains
outside this production guard.

The composition layer preserves the already-certified trusted-persistence
runtime identity: its artifacts and implementation are unchanged, and its
central frozen production assertion still reproduces exactly. The calendar's
integration-aware executable manifest binds the assertion, guard, all five
guard installations, authoritative boundary owners and envelope/source
handoff. Removing any one installation in isolation moves both the executable
manifest and calendar parent.

All twelve shared scientific children are byte-identical to failed I1,
including source profiles, HTTPS/TLS/redirect contract, acquisition schema,
parser registry and census, normalized schedule, venue session, PIT,
common-session, ETF adapter, semantic diff, and the exact trusted-persistence
dependency. Only the executable integration manifest and parent moved. Failed
calendar lineage, certified V1 and failed V2 reproduce unchanged.

Deterministic hostile regressions cover expected dependency hash/version,
calendar parent, rehashed persisted dependency-child and effective persistence
identity mismatches; every admission refuses with zero mutation. A populated
store refuses `get`, `records`, venue status, calendar-window and scientific ETF
replay after mismatch. Production collection proves HTTPS, signer and appender
are not invoked. Unsigned, self-hashed/provenance-only and non-production
evidence remains refused, while the exact production envelope is admissible
only when the calendar dependency passes. Child-order reversal, multiple hash
seeds, alternate cwd, fresh process and fresh output directory reproduce the
exact parent and artifacts.

Validation used Python 3.12.14 and `cryptography==50.0.1`. The focused
calendar/trusted-persistence suite passed 222 tests. The broader calendar,
migration, trusted-persistence, ETF and V1/V2 integrity set passed 632 tests
with three explained skips: two V2 composites inherit component behavior and
the disposable PostgreSQL test is explicitly opt-in. The full suite passed
5,133 tests with the same three skips under `-W error::RuntimeWarning`;
compileall, artifact restoration, central trusted-persistence reproduction and
scoped diff checking passed. Repository-wide `git diff --check` reports only
the pre-existing user-owned trailing blank line in `prompts/review_epic.md`,
which this ticket left untouched. PostgreSQL certification was not rerun because
the certified implementation and boundary are unchanged.

No prospective observation was collected and no real Stage-B evaluation ran.
The calendar remains uncertified pending review. POSTP1-001V2R1,
POSTP1-003R3, POSTP1-004 and collection remain blocked; BTC-019 and Epic T
remain untouched. Classification is
`ETF_PUBLICATION_CALENDAR_AUTHORITY_V1_READY_FOR_FINAL_CALL_SITE_CLOSURE_XHIGH_REVIEW`.

## POSTP1-002V2A-I1-R1 — `FINAL_CALL_SITE_CLOSURE_XHIGH_REVIEW_ETF_PUBLICATION_CALENDAR_AUTHORITY_V1`

**Status:** `COMPLETE / FAIL`
**Reviewed implementation:** `8a2b41480eebd7aff31a2f087d8bf5a41360c3bc`
**Documentation handoff reviewed:** `e7e3fad131a25569f0fabe7bda10dd28ac551c91`
**Reviewed authority:** `901f572e03781030906cd6fe72a73ec5804f9ffbdefe6a8a944c067f7fd9853f`
**Review model:** GPT-5.6 Sol — Extra High (xHigh)
**Review result:** `FAIL — CALL-SITE GUARD BYPASS INVALID`
**Execution classification:** `ETF_PUBLICATION_CALENDAR_AUTHORITY_REQUIRES_ARCHITECTURE_DECISION`

Independent canonical-JSON regeneration reproduced the exact parent and all
13/13 mechanically enumerated material children; every child digest reproduces
and equals its parent binding. The certified trusted-persistence authority
`02f96203...1a12772` independently reproduces and remains closed and unchanged.
All twelve scientific children shared with failed I1 are byte-identical; only
the executable integration manifest and calendar parent moved. Failed calendar
lineage, certified V1 and failed V2 reproduce unchanged. Normal guarded store
admission/read/replay and production collection refuse every tested exact-
dependency mismatch before mutation, return or external side effects.

One P1 composition defect blocks certification. `_exact_dependency_guard()`
uses `functools.wraps`, which exposes each unguarded owner through `__wrapped__`.
With the calendar dependency deliberately mismatched, direct original `get`,
`records`, and `envelopes` return an already-populated scientific store; direct
original `put` admits an otherwise verified envelope; and direct original
collection proceeds to production private-key loading. Rebinding any one of the
five effective boundaries to its exposed original leaves both the trusted-
persistence executable hash and calendar parent hash unchanged. Frozen runtime
attestation therefore passes while original read boundaries remain usable.
Removing one installation at runtime has the same undetected behavior. Calling
the installer again only nests another wrapper and increases exposed-wrapper
depth; it does not close the original path.

The source manifest binds the guard and installation source text but does not
attest effective callable identity or the material assertion-to-owner call edge.
Consequently, the normal call sites are closed but authoritative behavior
remains reachable without `assert_trusted_persistence_dependency()`. This is
the review's requested hard-failure condition. No implementation, frozen
artifact, trusted-persistence code or scientific semantics were changed, and no
review-fix commit was created. A further correction requires an explicit
architecture decision; this review does not automatically create another
calendar ticket.

The focused suite passed 222 tests with the opt-in disposable PostgreSQL test
skipped. The broader calendar, migration, trusted-persistence, ETF and V1/V2
set passed 632 tests with three explained skips. The full Python 3.12.14 suite
passed 5,133 tests with the same three skips under
`-W error::RuntimeWarning`; the 13 post-commit authority cases passed,
compileall and reviewed-range diff checks passed. Repository-wide
`git diff --check` continues to report only the pre-existing user-owned trailing
blank line in `prompts/review_epic.md`, which this review left untouched.

No prospective observation was collected and no real Stage-B evaluation ran.
The calendar remains uncertified. POSTP1-001V2R1, POSTP1-003R3, POSTP1-004 and
collection remain blocked; BTC-019 and Epic T remain untouched. The certified
trusted-persistence authority is not reopened.

## POSTP1-001V2A-AD1 — `DEFINE_ETF_CALENDAR_IN_PROCESS_AUTHORITY_BOUNDARY_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED INDEPENDENT xHIGH ARCHITECTURE REVIEW`
**Dependency:** POSTP1-002V2A-I1-R1 failure,
`ETF_CALENDAR_AUTHORITY_REQUIRES_ARCHITECTURE_DECISION`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Required review:** one independent exact-hash xHigh architecture review
**Artifacts:** `prospective_evidence/etf_calendar_in_process_authority_boundary_v1/`
**Decision commit:** `28c9d985ffd08a8f65089b6648bb7e8b03fcf5fc`
**Decision hash:** `0c237c1b217b1fd406ec3967309774293c01d3e27574b9f4a7d1b9a0e887b55d`

### Decision objective and authority

This architecture-only ticket resolves the failed call-site review's threat-
boundary ambiguity without implementing another calendar correction. The
production Python interpreter and process are part of the trusted computing
boundary. The calendar authority is a scientific-correctness authority, not a
hostile-interpreter isolation mechanism. It must defend against project-owned
supported bypasses, configuration and implementation error, persisted-artifact
drift, dependency drift, and accidental acceptance of unsupported public or
test APIs. It does not claim resistance to arbitrary code execution,
monkeypatching, module-global or class-dictionary reassignment, private-state
manipulation, debugger modification, or replacement of the assertion inside
the already-trusted process.

Only documented production entrypoints are authoritative callable surfaces.
For the ETF calendar they include `CalendarEvidenceStore.put`, `get`,
`records`, `envelopes`, `collect_official_calendar`, and scientific calendar or
replay owners consuming `CalendarEvidenceStore`. Explicit private and test-only
helpers are non-authoritative and must be unmistakably classified, rejected by
production persistence/store boundaries, and never exposed as production
aliases.

### Required future enforcement architecture

Every authoritative production entrypoint body must directly execute
`assert_trusted_persistence_dependency()`. Runtime decorator installation,
`functools.wraps` authority guards, exposed `__wrapped__` originals, raw or
original owner attributes, unguarded production cores, alternate aliases or
constructors, production-accepted test helpers, and caller-selected verification
or persistence capabilities are forbidden. Factored helpers may not establish
or return authoritative scientific behavior independently of an already-proven
authority context. Small duplicated boundary assertions are preferred over an
unguarded DRY core.

Read boundaries must assert at replay time: admission-time verification alone
does not make existing evidence scientifically usable after dependency drift.
The production collector body must assert before HTTPS, private-key loading,
signing, or persistence. A controlled startup self-check must validate the
calendar parent, dependency child, exact certified dependency, and executable
manifest, but does not replace any direct entrypoint check.

A mechanical AST production-surface audit must prove that no wrapper/decorator
guard, `__wrapped__` bypass, unguarded production alias/core, or missing direct
entrypoint assertion exists. Direct-call regressions must cover all five named
entrypoints and scientific replay owners. Controlled-startup repository/runtime
identity detects ordinary reviewed code drift; it does not claim hostile
post-load mutation resistance.

If any higher authority later requires arbitrary same-process mutation
resistance, work must stop with
`ETF_CALENDAR_AUTHORITY_REQUIRES_PROCESS_ISOLATION_ARCHITECTURE`. A separate
trusted process or service with narrow IPC and independently controlled state is
then required; no decorator, metaclass, source-hash, or other wrapper-level
workaround is acceptable.

### Drift, science, lineage, and safety

Calendar-parent, dependency-child, expected dependency hash/version, certified
trusted-persistence authority, and supported-production-API bypass mismatches
remain hard refusals. The certified dependency remains closed and unchanged at
`02f96203bf4ff21a5603161c54db2e5325f81deacfb0af5caa1478c2f1a12772`.
Source profiles, URLs, TLS, redirects, parsers, coverage, early closes, PIT,
common-session semantics, ETF formulas/revisions, Stage-B metrics, risk, stops,
and thresholds are unchanged.

Failed calendar hashes `a1ceb66b...7db0b9`, `b81c1702...b357af`,
`05243343...f99c855`, `b499c6a4...e584e076`, and `901f572e...fd9853f`
remain non-authoritative, non-certified, unused, zero-observation, and
superseded before use. The seven material child decisions and parent reproduce
deterministically from one registry; focused integrity and tamper tests pass
7/7. The combined architecture-decision and unchanged ETF calendar regression
suite passes 138/138; compileall and exact persisted-artifact restoration pass.

No observation was collected and no real Stage-B evaluation ran. The calendar
is not certified. POSTP1-001V2R1, POSTP1-003R3, POSTP1-004, and collection stay
blocked; BTC-019 is untouched and Epic T is unchanged. This ticket authorizes
only independent xHigh architecture review. Another calendar implementation is
forbidden until that review passes. Final classification is
`ETF_CALENDAR_IN_PROCESS_AUTHORITY_BOUNDARY_V1_READY_FOR_XHIGH_REVIEW`.

### Independent architecture review result

POSTP1-002V2A-AD1 failed this exact candidate with
`PROJECT-OWNED BYPASS MODEL INCOMPLETE`. Caller-driven arbitrary private-state
manipulation was correctly outside scope, but repository-owned production and
scientific code was not explicitly forbidden from directly accessing
`CalendarEvidenceStore` authoritative internals. The scientific replay-owner
surface was also a category placeholder rather than a closed, mechanically
reconciled census. The namespace and hash above remain immutable,
non-certified, unused, and at zero observations.

## POSTP1-001V2A-AD1-R1 — `COMPLETE_ETF_CALENDAR_PROJECT_OWNED_BYPASS_MODEL_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH ARCHITECTURE RE-REVIEW`
**Dependency:** POSTP1-002V2A-AD1 failure,
`ETF_CALENDAR_IN_PROCESS_AUTHORITY_BOUNDARY_V1_REQUIRES_FIX`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Required review:** one independent exact-hash xHigh architecture re-review
**Artifacts:** `prospective_evidence/etf_calendar_in_process_authority_boundary_v1_r1/`
**Decision commit:** `e09534f611dc5043fbc8099c80106adba899a42c`
**Decision hash:** `a7d2b08741080494cc4ca0269bf21e28e631c7f2e70887bcb0e1beb302534dd0`

### Corrected decision objective and authority

This architecture-only correction preserves the trusted-process boundary and
distinguishes arbitrary caller manipulation from repository-owned bypasses.
External code with arbitrary Python execution that mutates private fields,
class dictionaries, module globals, or debugger state remains outside the
scientific-authority threat model. Repository-owned production/scientific code
that reads or writes authoritative store internals outside the implementation
of `CalendarEvidenceStore` is in scope and forbidden.

The parent binds `_records` and `_envelopes` as the complete current registry of
implementation-private authoritative state. Store methods may access their own
state; code outside that boundary must use `put`, `get`, `records`, or
`envelopes`. Adding authoritative internal storage requires registry review and
must move both the owning child and parent hashes.

### Exact replay-owner closure and static audit

The placeholder owner category is removed. The frozen eleven-owner registry is
`derive_normalized_schedule_from_official_source`,
`venue_session_calendar_record`, `_verify_schedule`,
`_verify_schedule_record`, `validate_normalized_schedule_against_source`,
`_verify_venue_row`, `venue_session_status`, `common_etf_session_status`,
`expected_etf_publication_dates`, `derive_etf_window_calendar`, and
`scientific_etf_flow_window`. Python AST discovery mechanically reconciles the
registry against annotated store parameters, documented store calls, reserved
internal-state access, and transitive owner calls forwarding a store argument.
Missing and stale owners refuse.

The entire production calendar module, excluding only the implementation
bodies of `CalendarEvidenceStore`, is structurally audited for dotted private
access, literal `getattr`/`setattr`, and literal `__dict__`/`vars` forms. Every
enumerated owner must terminate in a documented store API directly or through
another compliant enumerated owner. The corrected static-audit contract also
retains the direct executable AST-call requirement for the five authoritative
boundary bodies and prohibits runtime wrappers, `functools.wraps`,
`__wrapped__`, and unguarded production aliases/cores. Higher-level owners need
not duplicate a dependency assertion when every evidence route terminates in a
directly asserting store read surface.

The nine material children and parent reproduce under child-order variation,
three `PYTHONHASHSEED` values, alternate working directory, fresh process, and
fresh output directories. Regressions refuse `_records`, `_envelopes`, literal
dynamic private access, unenumerated owners, and stale registry entries while a
compliant enumerated store-API consumer passes.

No production calendar implementation changed. The failed architecture remains
immutable and non-certified. The certified trusted-persistence dependency is
closed and unchanged. Source/parser, PIT/common-session, ETF, Stage-B, risk,
stop, and threshold semantics are unchanged. No observation was collected and
no real Stage-B evaluation ran. Calendar implementation, POSTP1-001V2R1,
POSTP1-003R3, POSTP1-004, and collection remain blocked; BTC-019 and Epic T are
untouched. Final classification is
`ETF_CALENDAR_IN_PROCESS_AUTHORITY_BOUNDARY_V1_READY_FOR_REPEAT_XHIGH_REVIEW`.

### Independent architecture re-review result

POSTP1-002V2A-AD1-R1 independently reproduced the exact parent
`a7d2b087...534dd0`, all nine material children and the current 11/11 replay-
owner census, but failed the candidate with
`TRANSITIVE REPLAY CLOSURE INVALID`. The fixed-point route audit proves only
that an owner has at least one documented-store path. It accepts a mixed owner
cycle when one member also has a documented exit, and it accepts an owner that
has both a documented call and an alternate undocumented store-method route.
Therefore it does not prove the frozen universal invariant that every evidence
route terminates at `put`, `get`, `records`, or `envelopes` and that no owner
cycle can evade such termination.

The re-review also found that annotated variadic parameters are omitted from
the mechanical owner-discovery parameter census. A new top-level
`*stores: CalendarEvidenceStore` consumer using `stores[0].records()` leaves
the discovered and frozen sets unchanged and passes the complete static audit,
contrary to the frozen annotation-discovery rule and new-consumer drift
requirement. The exact candidate remains immutable, non-certified, unused and
at zero observations. No review fix or production change was made. A bounded
architecture correction is required before any calendar implementation; V2R1,
POSTP1-003R3, POSTP1-004 and collection remain blocked. The focused corrected-
architecture suite passed 22 tests; the full Python 3.12.14 suite passed 5,162
tests with three explained skips under `-W error::RuntimeWarning`. Compileall
and the reviewed documentation diff check also passed.

## POSTP1-001V2A-AD1-R2 — `ENFORCE_ETF_CALENDAR_UNIVERSAL_REPLAY_ROUTE_CLOSURE_V1`

**Status:** `IMPLEMENTATION COMPLETE / AWAITING INDEPENDENT EXACT-HASH FINAL xHIGH ARCHITECTURE REVIEW`
**Dependency:** POSTP1-002V2A-AD1-R1 failure,
`ETF_CALENDAR_IN_PROCESS_AUTHORITY_BOUNDARY_V1_REQUIRES_FIX`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Required review:** one independent exact-hash final xHigh architecture review
**Artifacts:** `prospective_evidence/etf_calendar_in_process_authority_boundary_v1_r2/`
**Decision commit:** `5d9bf9de9f90c48650a6d087df85cc1ac2349a75`
**Decision hash:** `dc36ffe228b7a3bc6d9145042b4e301c8624c99a79d71a88b46fc268f1372c3e`

### Bounded corrected decision objective and authority

This architecture-only correction fixes the two POSTP1-002V2A-AD1-R1 review
defects without changing the accepted trusted-process or private-state model.
The failed R1 boundary at `a7d2b087...534dd0` remains immutable,
non-certified, unused, and at zero observations. The certified trusted-
persistence authority remains closed and unchanged at
`02f96203...1a12772`. No production calendar implementation or scientific
semantics changed.

The corrected proof uses one `StoreBearingExpressions` model for owner
discovery, route extraction, forwarding detection, and undocumented-method
detection. It includes ordinary parameters and aliases; annotated `*args`
elements and `**kwargs` values; indexed variadic references; loop variables;
and mechanically resolvable starred forwarding. The unchanged production
source still reconciles exactly to the frozen eleven-owner registry.

### Universal route graph and closure

Every mechanically known store-dependent edge is emitted with stable owner,
line, column, kind, and target identity and is classified as exactly one of
`DOCUMENTED_STORE_API_TERMINAL`, `ENUMERATED_REPLAY_OWNER_EDGE`,
`FORBIDDEN_UNDOCUMENTED_STORE_METHOD`,
`FORBIDDEN_UNENUMERATED_STORE_FORWARD`, or
`FORBIDDEN_PRIVATE_STATE_ROUTE`. Only `put`, `get`, `records`, and `envelopes`
are documented store terminals. Any forbidden edge refuses the audit.

The owner-only graph must be acyclic; self-loops and all multi-owner cycles
refuse even when a cycle member also has a documented exit. After cycle
rejection, every owner must have a store-dependent edge and every owner-edge
path must recursively terminate at a documented store API. This is universal
closure: one valid route cannot excuse an undocumented method, unknown
forward, private-state route, or cyclic route.

The ten material children include a new replay-route-model contract plus
corrected owner-registry, transitive-rule, static-audit, and safety contracts.
Independent mutations of the universal quantifier, cycle rule, undocumented-
method rule, variadic-parameter rule, indexed-reference rule, and terminal-
path rule move the owning child and parent hashes. The parent and all children
reproduce under child-order reversal, three `PYTHONHASHSEED` values, alternate
working directory, fresh process, and fresh output directory.

The focused R2 suite passes 40/40. The combined R1/R2 architecture, original
boundary, and unchanged calendar regression suite passes 200/200. The full
Python 3.12.14 suite passes 5,202 tests with three explained skips under
`-W error::RuntimeWarning`; compileall, exact persisted-artifact restoration,
and the scoped implementation/documentation diff check pass. The repository-
wide diff check reports only the pre-existing user-owned trailing blank line in
`prompts/review_epic.md`, which this ticket leaves untouched as required. No
observation was collected and no Stage-B evaluation ran. Calendar
implementation, POSTP1-001V2R1, POSTP1-003R3, POSTP1-004, and collection stay
blocked; BTC-019 is untouched and Epic T is unchanged. Final classification is
`ETF_CALENDAR_IN_PROCESS_AUTHORITY_BOUNDARY_V1_READY_FOR_FINAL_XHIGH_ARCHITECTURE_REVIEW`.

Successful implementation authorizes only POSTP1-002V2A-AD1-R2 independent
exact-hash final xHigh architecture review. Only that review passing may
authorize one final ETF calendar implementation/refreeze.

### Independent final architecture review result

POSTP1-002V2A-AD1-R2 independently reproduced exact parent
`dc36ffe2...f1372c3e`, all ten material children and their parent bindings, the
11/11 production replay-owner census, the acyclic actual owner graph, both
failed architecture lineages and certified trusted-persistence dependency.
The direct undocumented-method, branch-conservative, unknown-forward, cycle,
variadic, private-state, direct-body, material-mutation and determinism probes
passed.

The candidate nevertheless failed with
`FAIL — UNIVERSAL EDGE CLASSIFICATION INCOMPLETE`. An ordinary bound-method
extraction such as `bad_fn = store.some_undocumented_method` emits no edge and
does not preserve a store-method capability. Therefore an owner that also calls
`store.records()` passes because only the good terminal is visible. A
documented bound-method alias is likewise silently omitted when another direct
terminal exists. This is ordinary repository-owned behavior, not hostile
obfuscation, and falsifies the frozen claim that every mechanically known
store-dependent edge is classified.

The exact candidate remains immutable, non-certified, unused and at zero
observations. No review fix or production change was made. Per the final-review
hard stopping rule, do not create POSTP1-001V2A-AD1-R3; an explicit proof-
architecture decision is required. Calendar implementation/refreeze,
POSTP1-001V2R1, POSTP1-003R3, POSTP1-004 and collection remain blocked; BTC-019
and Epic T remain untouched. The focused R2 suite passed 40 tests, the combined
architecture/calendar regression passed 200 tests, and the full Python 3.12.14
suite passed 5,202 tests with three explained skips under
`-W error::RuntimeWarning`. Compileall and diff checks passed.

## POSTP1-001V2A-PAD1 — `DEFINE_ETF_CALENDAR_STORE_CAPABILITY_NORMAL_FORM_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH PROOF-ARCHITECTURE REVIEW`
**Dependency:** POSTP1-002V2A-AD1-R2 failure,
`ETF_CALENDAR_IN_PROCESS_AUTHORITY_BOUNDARY_V1_REQUIRES_PROOF_ARCHITECTURE_DECISION`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Required review:** POSTP1-002V2A-PAD1, one independent exact-hash xHigh
proof-architecture review
**Artifacts:** `prospective_evidence/etf_calendar_store_capability_normal_form_v1/`
**Decision commit:** `2cc1ce600355483d5f7567e5294d59fcb934e999`
**Decision hash:** `9f6af1794e8b49dce38288b9f1b9710bffd04ba70303b5c380e8fb447ac86295`

### Decision objective and closed proof strategy

This proof-architecture decision supersedes the failed open-ended route-model
strategy without modifying any failed artifact or production calendar code.
Scientific authority is proven by restricting repository-owned scientific code
to a closed mechanically auditable store-capability grammar. The proof models
every certified allowed store use and refuses every recognized use outside the
grammar; it does not claim to understand every valid Python program and has no
obligation to learn a future syntax automatically.

Store-bearing roots and derivations are limited to directly annotated
`CalendarEvidenceStore` parameters, simple local-name aliases, annotated
`*args` elements, annotated `**kwargs` values, direct indexed extraction,
direct variadic iteration targets, and simple aliases of those derived values.
The only permitted uses are direct calls to `put`, `get`, `records`, or
`envelopes`; direct forwarding to the exact frozen owner registry; transparent
local aliases; and the frozen variadic derivations. Every use receives exactly
one stable permitted or forbidden classification.

Bare extraction of a documented or undocumented bound method is forbidden,
including when another valid terminal exists. Return/yield of a store,
arbitrary list/tuple/dict/set packing, object/subscript storage, unknown
forwarding, nested function/lambda/generator capture, dynamic attribute access,
and all other unsupported uses are refused. The proof does not propagate bound-
method capabilities because extraction itself is outside the certified coding
surface.

### Preserved graph, boundary and implementation separation

Only after the normal-form audit passes may proof reconcile the eleven frozen
replay owners, extract direct documented terminal and enumerated-owner edges,
reject cycles, and prove every owner path terminates at a documented store API.
The trusted production-process boundary, project-owned bypass prohibition,
private `_records`/`_envelopes` boundary, five direct-body dependency
requirements and controlled startup self-check remain unchanged. If hostile
same-process resistance later enters scope, process isolation remains required.

This decision does not certify current production conformance. The current
`common_etf_session_status` generator expression captures `evidence_store`, a
syntax deliberately forbidden by the new grammar; a later implementation may
rewrite it only after proof-architecture review PASS and must preserve its
science and behavior. That later ticket must also implement the certified
normal-form audit, remove wrapper-installed guards, insert direct assertions in
the five required production bodies, perform controlled startup verification,
and refreeze the calendar authority. This ticket performs none of those steps.

### Evidence, safety and authorization

The nine material children bind the trusted-process reference, store-bearing
grammar, permitted and forbidden uses, replay graph, variadics, direct-body
dependency rule, proof order/completeness, and science/lineage/safety. The
focused decision suite passed 56 tests. The combined PAD1, original/R1/R2
architecture and unchanged calendar regression set passed 256 tests. Exact
artifact restoration, material mutation sensitivity, child-order reversal,
three `PYTHONHASHSEED` values, alternate cwd, fresh process/output, compileall
and diff checks passed under Python 3.12.14.

All three failed architecture hashes and all five failed calendar hashes remain
immutable, failed, non-certified, unused and at zero observations. Certified
trusted persistence `02f96203...1a12772`, certified prospective V1
`8915d991...fbfac7d7`, failed V2 `488251df...0ec0b6d`, and all calendar science
remain unchanged. No observation was collected and no Stage-B evaluation ran.
Calendar implementation/refreeze, POSTP1-001V2R1, POSTP1-003R3, POSTP1-004 and
collection remain blocked; BTC-019 is untouched and Epic T is unchanged.

Final classification is
`ETF_CALENDAR_STORE_CAPABILITY_NORMAL_FORM_V1_READY_FOR_XHIGH_REVIEW`.
Successful implementation authorizes only POSTP1-002V2A-PAD1 independent
exact-hash xHigh proof-architecture review. Review PASS would authorize defining
one calendar implementation/refreeze ticket, not implementation, V2R1 or
collection directly.

### Independent proof-architecture review result

POSTP1-002V2A-PAD1 independently reproduced exact parent
`9f6af179...7ac86295`, all nine material children and their parent bindings,
the exact eleven-owner production census, all failed lineages, and certified
trusted-persistence dependency `02f96203...1a12772`. The candidate correctly
defines a finite grammar rather than claiming arbitrary Python analysis,
refuses bare bound-method extraction and the current
`common_etf_session_status` generator capture, and freezes that production
delta without claiming current conformance. The explicitly listed return,
yield, container, storage, nested-capture, dynamic-access and unknown-forward
refusals, plus direct APIs, bounded variadics, cycles, material mutation
sensitivity and determinism, otherwise behaved as specified.

The candidate nevertheless failed with
`FAIL — CLOSED GRAMMAR COMPLETENESS INVALID`. Three ordinary syntactic classes
violate the frozen fail-closed boundary. First, a directly annotated ordinary
store parameter is accepted in `enumerated_owner(*store)` and
`enumerated_owner(**store)`, although starred forwarding is frozen only for the
annotated variadic containers. Second, a nested function with an annotated
`CalendarEvidenceStore` parameter is completely invisible when its top-level
outer function has no store-bearing root. Third, roots and aliases are derived
flow-insensitively and binding contexts are not audited: an annotated root or
transparent alias can be rebound before a documented call, and an alias can be
used before its later assignment, while the call is still classified as a
permitted store terminal. The replay graph can therefore prove a terminal that
does not consume the passed evidence capability.

These are closed-grammar completeness defects, not requests to understand
arbitrary Python dataflow. The exact candidate remains immutable,
non-certified, unused and at zero observations. No review fix, artifact change
or production change was made because the review may not expand the analyzer
or rewrite the calendar implementation. A bounded corrected proof architecture
and its own independent review are required before calendar implementation/
refreeze. POSTP1-001V2R1, POSTP1-003R3, POSTP1-004 and collection remain
blocked; BTC-019 and Epic T remain untouched. The focused PAD1 suite passed 56
tests, the combined architecture/calendar regression passed 256 tests, and the
prior full-suite baseline remains 5,202 passed with three explained skips.
Nine representative material mutations, fresh-process/hash-seed, alternate-
cwd/output, child-order, compileall and diff checks passed.

## POSTP1-001V2A-PAD1-R1 — `NARROW_ETF_CALENDAR_STORE_CAPABILITY_NORMAL_FORM_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH FINAL xHIGH REVIEW`
**Dependency:** POSTP1-002V2A-PAD1 failure,
`ETF_CALENDAR_STORE_CAPABILITY_NORMAL_FORM_V1_REQUIRES_FIX`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Required review:** POSTP1-002V2A-PAD1-R1, one independent exact-hash final
xHigh proof-architecture review
**Artifacts:** `prospective_evidence/etf_calendar_store_capability_normal_form_v1_r1/`
**Decision commit:** `22ba8194e591a5f76091abd3f7ceb8508abc7a19`
**Decision hash:** `7ef114fede9efebe594f0ecf119d097a1161119f448737d0df10afdf9468d17b`

### Narrow corrected architecture

The corrected candidate retains decision version
`ETF_CALENDAR_STORE_CAPABILITY_NORMAL_FORM_V1` in a new immutable R1 namespace
and leaves failed parent `9f6af179...7ac86295` unchanged, non-certified, unused
and at zero observations. It resolves exactly the three P1 review findings by
narrowing the grammar to `DIRECT_IMMUTABLE_STORE_PARAMETER_NORMAL_FORM`.

The only supported store-bearing root is a positional-only, ordinary
positional/keyword or keyword-only function parameter explicitly annotated
`CalendarEvidenceStore`. Names do not confer authority. Aliases, annotated
store `*args`/`**kwargs`, local store construction, container derivation,
nested annotated owners and starred store forwarding are forbidden. A root may
only be the receiver of a direct `put`, `get`, `records` or `envelopes` call,
or an ordinary positional/named keyword argument to an exact frozen replay
owner.

Each root has only its parameter binding. Before use or graph analysis, the
executable audit refuses same-scope `Assign`, `AnnAssign`, `AugAssign`,
`NamedExpr`, `For`, `AsyncFor`, `With`, `AsyncWith`, `ExceptHandler`, match
capture, `Import`, `ImportFrom`, `FunctionDef`, `AsyncFunctionDef`, `ClassDef`
and `Del` binding/unbinding events. A module-wide pass independently refuses
all nested annotated owners, including under rootless outer functions. This
closed syntax requires no alias propagation, reaching-definition analysis,
SSA construction or arbitrary control-flow proof.

Only after structural, binding and use audits pass does the analyzer reconcile
the exact eleven ordinary annotated production owners, extract direct terminal
and enumerated-owner edges, reject cycles and prove terminal paths. Current
production is deliberately refused at the known
`common_etf_session_status` generator-expression capture; no production or
scientific code changed.

### Evidence and authorization

Ten mechanically enumerated material children bind the trusted-process
boundary, root grammar, binding discipline, permitted uses, forbidden escapes,
nested-owner prohibition, replay graph, direct-body dependency rule, proof
order/completeness and science/lineage/safety. The focused R1 suite passed 81
tests. The combined R1/PAD1/original-R1-R2 architecture and unchanged calendar
regression set passed 337 tests. Three `PYTHONHASHSEED` values, alternate cwd,
fresh output, reversed child order, artifact restoration and representative
material mutations passed. Python 3.12 compileall and diff checks passed.

Trusted persistence `02f96203...1a12772`, the trusted-process boundary, five
direct dependency-body requirements, startup identity checks, calendar science
and all prior lineages remain unchanged. No observations were collected and no
real Stage-B evaluation ran. Calendar implementation/refreeze,
POSTP1-001V2R1, POSTP1-003R3, POSTP1-004 and collection remain blocked;
BTC-019 is untouched and Epic T is unchanged.

Final classification is
`ETF_CALENDAR_STORE_CAPABILITY_NORMAL_FORM_V1_READY_FOR_FINAL_XHIGH_REVIEW`.
Successful implementation authorizes only POSTP1-002V2A-PAD1-R1 independent
exact-hash final xHigh review. Only review PASS may authorize one final ETF
calendar implementation/refreeze ticket.

### Independent final proof-architecture review result

POSTP1-002V2A-PAD1-R1 independently reproduced exact parent
`7ef114fe...8d17b`, all ten material children and their parent bindings, the
exact eleven-owner production census, all preserved failed lineages and
certified trusted-persistence dependency `02f96203...1a12772`. All ten requested
material mutations moved both the owning child and parent hashes. Fresh-process
hash-seed, alternate-cwd/output, child-order, artifact-restoration, compileall
and diff checks passed. Direct immutable roots, alias/variadic/starred-forward
refusals, nested annotated-owner discovery, closed direct uses, graph cycles and
termination otherwise behaved as specified. Current production remains refused
only at the known `common_etf_session_status` generator capture and continues to
need no alias, variadic or rebinding support.

The candidate nevertheless failed with
`FAIL — PYTHON 3.12 BINDING CENSUS INCOMPLETE`. The executable binding visitor
does not handle `ast.TypeAlias`, so `type store = int` can replace an annotated
root and a later `store.records()` is accepted as a documented terminal. The
visitor also suppresses nested function and lambda bodies without separately
visiting their enclosing-scope defaults and decorators, and records a nested
class name without visiting its bases, keywords or decorators. Consequently,
assignment expressions in each of those definition-time contexts can rebind
the owner root while the later false terminal is accepted. These are direct
Python 3.12 binding contexts inside the frozen immutable-root claim, not a
request for reaching-definition, SSA or general control-flow analysis.

The exact candidate remains immutable, non-certified, unused and at zero
observations. No review fix, proof artifact change or production change was
made. Do not automatically create POSTP1-001V2A-PAD1-R2; the missing binder and
enclosing-scope contexts require an explicit proof-architecture decision.
Calendar implementation/refreeze, POSTP1-001V2R1, POSTP1-003R3, POSTP1-004 and
collection remain blocked; BTC-019 and Epic T remain untouched. The focused R1
suite passed 81 tests and the combined architecture/calendar regression passed
337 tests. The prior full-suite baseline remains 5,202 passed with three
explained skips because no production behavior changed.

## POSTP1-001V2A-PAD2 — `DEFINE_ETF_CALENDAR_COMPILED_BINDING_WITNESS_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH PROOF-ARCHITECTURE REVIEW`
**Dependency:** POSTP1-002V2A-PAD1-R1 failure,
`ETF_CALENDAR_PROOF_ARCHITECTURE_REQUIRES_NEW_DECISION`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Required review:** POSTP1-002V2A-PAD2, one independent exact-hash xHigh
proof-architecture review
**Artifacts:** `prospective_evidence/etf_calendar_compiled_binding_witness_v1/`
**Decision commit:** `a83dcf4c5b4a5a34c251434e1488ec2b1d0cb072`
**Decision hash:** `b5ca36bfa9b96970b667cc44b10c5c5da7eb5ce7c57e5739601640d9b2a8abe9`

### New proof architecture

This is an explicit new proof-architecture decision, not a PAD1 revision. The
failed `ETF_CALENDAR_STORE_CAPABILITY_NORMAL_FORM_V1` candidates
`9f6af179...7ac86295` and `7ef114fe...8d17b` are untouched, non-certified,
unused and at zero observations, and no PAD1-R2 was created.

The narrow PAD1-R1 coding grammar is retained in full: the only scientific root
is an ordinary positional-only, positional-or-keyword or keyword-only parameter
explicitly annotated `CalendarEvidenceStore`; aliases, annotated store
variadics, starred forwarding, local construction, container derivation and
nested annotated owners stay forbidden; a root may only receive a direct `put`,
`get`, `records` or `envelopes` call or be a non-starred argument to an exact
frozen replay owner. What is removed is the failed claim that a hand-maintained
census of `ast` binding nodes is the proof of root immutability. The source
binding visitor is demoted to diagnostics, early failure, reason codes and
regression localization, and the frozen material states explicitly that a
missing AST diagnostic can never make an actual compiled root write acceptable.

Root immutability is now proven as `CLOSED_AST_USE_GRAMMAR_PLUS_FROZEN_CPYTHON_BINDING_WITNESS`
against the exact compiled code object of each replay owner under frozen CPython
`3.12.14` (`magic cb0d0d0a`, `cache_tag cpython-312`, `hexversion 0x030C0EF0`).
Any runtime or compiler identity mismatch refuses scientific authority. The
reviewed source is compiled with `dont_inherit=True, optimize=0` and never
imported or executed; cached bytecode is never trusted. The frozen 29-name
root-binding opcode policy is checked mechanically against the interpreter's own
`haslocal | hasfree | hasname` tables, their opcode numbers, the single reserved
unnamed slot `148`, and the 64-entry specialization table; anything unexpected
requires a new proof architecture rather than a guess. Instructions are read
deoptimized, so quickening cannot hide a root write.

Each owner is identified by exactly one code object with `co_qualname` equal to
the top-level name, `co_firstlineno` equal to the compiler's definition line
(the first decorator line when decorated) and the root in its declared-parameter
slice, so a same-named nested function can never be substituted. The module-level
owner name must still denote that definition: owners may not be decorated, each
owner name is bound exactly once in the module code object, and, anywhere in the
module's whole code-object tree, a later rebinding or deletion of an owner name,
a write to a live function object's `__code__`/`__defaults__`/`__closure__`/
`__globals__`/`__dict__`, and any reach into the module namespace through
`globals`, `vars`, `locals`, `setattr`, `delattr`, `exec`, `eval`, `compile` or
`__import__` all refuse. Those checks descend into nested code objects, so a
substitution hidden one call frame deep is refused too.

The primary binding rule is structural: a conforming root may never be a cell
variable of its owner. A cell is a first-class object that any capturing
function exposes through `__closure__`, so writing `cell_contents` would rebind
the root without emitting a single root-binding instruction; forbidding the cell
removes that entire escape class by construction instead of by enumerating
escape attributes. The rule is at least as strict as the source grammar's
unconditional nested-capture prohibition and, in three known families — a bare
`nonlocal` declaration naming the root, a PEP 695 lazy type-alias or
type-parameter scope reading the root, and a statically dead nested scope that
still cells the root — strictly stricter; that over-refusal is deliberate and
fail closed, and the decision does not claim the two layers accept the same
sources. On top of
it, no instruction in the owner's own code object may write, clear or delete the
root after frame-entry parameter establishment, and, as defence in depth, no
nested code object holding the root as a free variable of the owner's cell may
`STORE_DEREF` or `DELETE_DEREF` it; a class body's same-named `STORE_NAME` is a
different namespace and is never an owner-root write, and a nested function
body's own local assignment is not an outer-root write. `exec`, `eval`,
`compile`, `__import__`, `getattr`/`setattr`/`delattr`, `globals`/`locals`/`vars`,
`ctypes`, `gc`, `inspect`, `sys` and the frame/cell reflection attribute surface
are forbidden inside replay owners as a conservative production rule, explicitly
not as a completeness claim; frame-local mutation, debugger mutation and
arbitrary reflective namespace manipulation remain outside the trusted-process
threat model.

The frozen proof order verifies compiler identity, compiles without executing,
identifies the exact owner code objects, discovers annotated roots, runs the
binding witness, rejects any root write, and only then runs the closed AST use
grammar, the eleven-owner census, edge extraction, cycle rejection, termination
and the direct-body/startup contracts. There is no graph authority before the
binding witness, and a disagreement between the AST and compiled layers always
fails closed. The architecture claims exactly three separate guarantees — the
compiled witness proves the root is not rebound or deleted, the AST normal form
proves permitted uses, the graph proves replay-route closure — and never that
bytecode proves arbitrary program semantics. The witness carries the reviewed
source hash, so a witness generated from other source cannot certify the module.

### Evidence and authorization

Eleven mechanically enumerated material children bind the trusted-process
boundary, proof-interpreter identity, root/direct-use grammar, compiled binding
witness, owner code-object identity, dynamic-execution prohibition, nested-owner
and capability-escape rules, replay graph, direct-body dependency rule, proof
order/completeness and science/lineage/safety. Two adversarial probing rounds
against the frozen interpreter found and closed seven real defects: the
`__closure__`/`cell_contents` cell escape, `ctypes`/`settrace` frame write-back,
module-level owner-name substitution by decorator or `globals()`, the same
substitution hidden one call frame deep, module-level `exec`, a live
`owner.__code__` swap, and class-body `STORE_NAME` misread as an owner-cell
write; the false "localsplus name tuples are disjoint" premise was corrected as
well. The second round independently reconfirmed the opcode-table integrity and
that a deoptimized scan is stable under quickening.

Current production is binding-proof compatible: none of the eleven owners
contains a root write, clear or delete, and none reaches a dynamic or reflective
authority escape. The single compiled-layer finding is the known
`common_etf_session_status` generator-expression capture of `evidence_store`,
which exposes that root as a closure cell; the closed AST grammar refuses the
same construct, so both layers refuse one and the same known use and the
calendar implementation stays blocked on the rewrite that was already required.
Production additionally reaches its own module namespace through `globals()` in
five scopes: `_install_exact_dependency_guards`, which installs the wrapper
guard the frozen direct-body dependency rule already forbids, and
`_semantic_ast_sha256`, `_children`, `write_artifacts` and `restore_artifacts`,
which dispatch artifact builders by name and must become an explicit registry.
The exact five are frozen in the decision and verified mechanically. Both the
cell-capture refusal and the module-namespace findings are deliberate, reported
strengthenings of the expected result, which anticipated the compiled layer
passing current production silently.

Trusted persistence `02f96203...1a12772`, the trusted-process boundary, the five
direct dependency-body requirements, startup identity checks, calendar science
and all prior lineages are unchanged. No observation was collected and no real
Stage-B evaluation ran.

Final classification is
`ETF_CALENDAR_COMPILED_BINDING_WITNESS_V1_READY_FOR_XHIGH_REVIEW`. Successful
implementation authorizes only POSTP1-002V2A-PAD2 independent exact-hash xHigh
proof-architecture review. Only that review PASS may authorize the final ETF
calendar implementation/refreeze ticket.

### Independent proof-architecture review result

POSTP1-002V2A-PAD2 independently reproduced exact parent
`b5ca36bf...b2a8abe9`, all eleven material children and their parent bindings,
the certified trusted-persistence dependency `02f96203...1a12772`, the exact
CPython 3.12.14 identity, all 29 named name-referencing opcodes, reserved slot
148 and the 64-entry specialization table. Deoptimized inspection exposed a
quickened root mutation as base `STORE_FAST`. `TypeAlias`, all reviewed
definition-time assignment expressions, ordinary binders, detached witnesses,
owner-code collisions, root cells, dynamic execution, cycles and non-terminating
graph routes refused as required. The exact eleven-owner production census has
zero root write/clear/delete findings, the one expected
`common_etf_session_status` cell capture and exactly five `globals()` namespace
findings. All twelve requested material mutations moved both the owning child
and parent hashes; artifact reproduction, child-order, three hash seeds,
alternate cwd and fresh output also passed.

The candidate nevertheless failed with
`FAIL — MODULE OWNER IDENTITY MODEL INCOMPLETE`. The whole-module identity scan
at `owner_name_identity_findings` recognizes direct owner-name stores/deletes,
direct `STORE_ATTR`/`DELETE_ATTR` writes and a finite list of namespace-reach
names. Ordinary project-owned source using either
`sys.modules[__name__].__dict__["owner"] = replacement` or
`owner.__setattr__("__code__", replacement.__code__)` produces none of those
recognized forms. Both sources pass the complete PAD2 compiled, dynamic, AST,
census and graph pipeline, while isolated execution confirms that each replaces
what the reviewed owner executes. `object.__setattr__` and
`type(owner).__setattr__` equivalents evade it too. Thus the module-owner
guarantee depends on an incomplete, open-ended enumeration of Python namespace
and function-mutation syntax even though the compiled root-binding witness
itself is coherent and bounded.

The exact candidate remains immutable, non-certified, unused and at zero
observations. No review fix, proof artifact change or production change was
made; adding more reflection names would not close the architectural defect.
Do not automatically create POSTP1-001V2A-PAD2-R1 or start I2. An explicit
bounded proof-architecture decision is required. Calendar
implementation/refreeze, POSTP1-001V2R1, POSTP1-003R3, POSTP1-004 and collection
remain blocked; trusted persistence, BTC-019 and Epic T remain unchanged. The
focused PAD2 suite passed 155 tests and the combined architecture/calendar/
trusted-persistence regression passed 583 tests. The prior full-suite baseline
remains 5,202 passed with three explained skips because production behavior did
not change.

## POSTP1-001V2A-PAD3 — `DEFINE_ETF_CALENDAR_RUNTIME_OWNER_ATTESTATION_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH PROOF-ARCHITECTURE REVIEW`
**Dependency:** POSTP1-002V2A-PAD2 failure,
`ETF_CALENDAR_PROOF_ARCHITECTURE_REQUIRES_NEW_DECISION`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Required review:** POSTP1-002V2A-PAD3, one independent exact-hash xHigh
proof-architecture review
**Artifacts:** `prospective_evidence/etf_calendar_runtime_owner_attestation_v1/`
**Decision commit:** `385dd8ed32b0537ac3c97fe7c35d3e3e49c49ca9`
**Decision hash:** `b8f8b92d4e3c1c80c4226f7101e71f95d125bd48afbfcde72e489408f6b5b996`

### New proof architecture

This is an explicit new proof-architecture decision, not a PAD2 revision. No
`POSTP1-001V2A-PAD2-R1` was created, the failed
`ETF_CALENDAR_COMPILED_BINDING_WITNESS_V1` parent `b5ca36bf...b2a8abe9` is
untouched and is never certified here, and the whole failed lineage
`0c237c1b...887b55d`, `a7d2b087...534dd0`, `dc36ffe2...f1372c3e`,
`9f6af179...7ac86295`, `7ef114fe...8d17b` and `b5ca36bf...b2a8abe9` remains
immutable, non-certified, unused and at zero observations.

Exactly one failed component is replaced.
`STATIC_COMPLETE_MODULE_OWNER_IDENTITY_PROOF` becomes
`CONTROLLED_RUNTIME_OWNER_ATTESTATION`, and the decision freezes
`STATIC_REFLECTION_BLACKLIST_IS_NOT_OWNER_IDENTITY_PROOF` with
`reflection_blacklist_complete = false`. A list such as `globals`, `locals`,
`vars`, `setattr`, `delattr`, `sys.modules`, `object.__setattr__` and
`type.__setattr__` is no longer claimed to enumerate every way Python can
replace a module binding or change what a function executes. Those source
checks survive only as diagnostics, defence in depth and coding-policy
enforcement, never as scientific completeness authority.

Everything that independently survived PAD2 review is preserved and freshly
parent-bound: the frozen CPython 3.12.14 identity and exact opcode policy
checked against the interpreter's own tables, the deoptimized instruction scan,
`TypeAlias` and definition-time mutation detection, exact owner code-object
identification, nested-body scoping correctness, the structural rule that a
conforming root may never be a cell variable, the closed AST store-use grammar,
the exact eleven-owner census and graph, the direct dependency-body requirement
and the trusted-process boundary.

### Measured runtime identity

Effective scientific owner identity is measured, not enumerated. Immediately
before and immediately after every authoritative calendar or replay
computation, each frozen owner is read out of the loaded calendar module's own
`__dict__` and checked against material derived by independently compiling the
certified reviewed source under the frozen interpreter: the binding's presence,
its exact `types.FunctionType` type, its `__name__`, `__qualname__` and
`__module__`, a deterministic recursive execution fingerprint of its `__code__`,
the identity of its `__globals__` and of its bound builtins namespace, its
closure contract, its `__defaults__` and `__kwdefaults__` fingerprints and its
wrapper state. Code identity is a fingerprint rather than an object comparison,
because independently compiled equivalent code objects are not the same object;
the fingerprint covers argument layout, flags, stack, name and variable tuples,
the exception and line tables, the raw bytecode and a type-tagged canonical
encoding of the constant pool, recursing into nested code objects, and excludes
only `co_filename`, whose reviewed-source identity is attested separately and
exactly. `__globals__` identity is required for its own reason: a
`types.FunctionType(expected_code, foreign_globals)` reconstruction matches the
code bytes exactly and would otherwise pass.

Adversarial regression proves that module-dictionary replacement,
`owner.__setattr__("__code__", ...)`, `object.__setattr__`,
`type(owner).__setattr__`, same-code foreign globals, `__defaults__` and
`__kwdefaults__` mutation, and partial, wrapper, callable-object and
bound-method substitution are all refused without any of those syntactic forms
appearing in a blacklist.

### Transitive execution closure

Independent adversarial probing of the owner-only design found, and reproduced
against the implementation, that attesting only the eleven entry bindings
measures who is called and not what executes: substituting a private helper such
as `_parse_date`, a frozen constant such as `CANONICAL_VENUES`, a result
dataclass, the error type or a dependency-module function changes the scientific
answer while all eleven owner fingerprints still match byte for byte. An
executed end-to-end demonstration turned an honest `2025-01-04/CLOSED`
resolution into `2025-01-05/CLOSED` with a conforming owner attestation.

The attested surface is therefore the transitive execution closure, derived as a
mechanical fixpoint over the module-level names the certified owner code objects
can actually load, seeded by the eleven owners and by the declared
`CalendarEvidenceStore` root type, recursing into nested code objects and reading
instructions deoptimized. It is a derivation, not a hand-maintained list, and a
closure member missing from the frozen expectation refuses. For current
production it is 25 functions, 7 classes, 15 values and 14 imported bindings.
Reachable functions carry the full identity contract; reachable classes are
attested by exact metaclass, qualname, module, certified method code
fingerprints with their descriptor kinds, method wrapper state and an
uncertified-attribute census; reachable values by a deterministic deep typed
fingerprint against the literal the reviewed source declares, with a
non-literal value refusing; project-owned imports by `sys.modules` identity,
origin-attribute identity, their own certified source digest and the full
identity contract over every top-level function of the defining module, with
re-export chains followed. Interpreter-provided modules are attested by binding
identity only, because the frozen proof interpreter identity is already an
explicit axiom of this architecture and is not re-proved function by function.

The module itself must also be the one callers reach: exactly a
`types.ModuleType`, the live `sys.modules` entry, the package attribute of the
same name, the only loaded instance of the certified source, and holding the real
builtins namespace; a loaded consumer holding its own divergent binding for a
frozen owner name refuses too.

### Scientific execution epoch

`CALENDAR_SCIENTIFIC_EXECUTION_EPOCH` encloses every authoritative computation:
pre-execution attestation, then the synchronous computation in the very module
whose bindings were attested, then post-execution attestation, and only then
admission or persistence. A pre-attestation mismatch is
`SCIENTIFIC_EXECUTION_NOT_AUTHORIZED` with no owner call, no partial result, no
persistence and no Stage-B evidence; a post-attestation that does not reproduce
the pre-attestation digest is `RESULT_REJECTED` / `DATA_QUALITY_FAIL`. The
ordering is proven structurally over the architecture's own source rather than
asserted. The operation is frozen as pure with respect to durable state so that
all persistence happens in the admission call after post-attestation; a lazy or
deferred result is refused because its body would run after the measured window
closed; and every exit path, including an exception raised by the operation,
sweeps for persistent drift. Startup attestation additionally refuses a process
that is already wrong, records the baseline the first pre-attestation must
reproduce, and never replaces per-epoch attestation. Epochs are serialised one
at a time per process and a nested or reentrant epoch refuses; the lock is for
deterministic execution and configuration integrity, not hostile same-process
security.

### Bounded guarantee and explicit limit

Any substitution or mutation anywhere in the attested closure that is still in
effect at either attestation point refuses before any result is admitted. Any
mutation fully reverted between the two attestation instants is explicitly not
detected, whatever its cause, including benign concurrent patch-and-restore by
project-owned code in a non-epoch thread. That case is classified as arbitrary
adversarial same-process mutation, outside the accepted trust model, which is
unchanged: the production Python process is trusted, project-owned scientific
drift and misconfiguration are in scope, and arbitrary debugger, memory and
interpreter mutation is out of scope. If resistance to the transient case ever
becomes required the escalation is process isolation, never more Python
reflection filters. The threat model is not silently strengthened.

### Evidence and authorization

Sixteen mechanically enumerated material children, built from one explicit
registry of builder callables rather than by module-namespace dispatch, bind the
trusted-process boundary, proof-interpreter identity, compiled root-binding
witness, store root and direct-use grammar, runtime owner identity contract,
transitive execution closure rule, owner code fingerprint definition, scientific
execution epoch rule, pre/post attestation rule, attestation evidence schema,
replay owner graph rule, direct-body dependency rule, static reflection policy
demotion, module-namespace reach classification, proof order/completeness and
science/lineage/safety.

Current production is unchanged and no ETF calendar production code was
modified. It reports zero compiled root writes, clears or deletes; the single
root-cell finding remains `common_etf_session_status:evidence_store`; the closed
AST grammar refuses at the same generator capture; and all eleven effective
runtime owner bindings attest cleanly. The transitive closure does not: the
`CalendarEvidenceStore` admission and read methods are `functools.wraps` guards
installed at import, so runtime measurement independently rediscovers the
wrapper-installer blocker that the certified direct-body architecture already
forbids. Of the five module-namespace reaches, exactly one —
`_install_exact_dependency_guards` — writes, and the key it writes is not a
replay owner; the other four are read-only artifact-builder dispatch lookups
that cannot change any effective owner binding, established both by mechanical
AST classification and by measuring the owner attestation digest across artifact
generation, so this decision does not require them to be rewritten for owner
identity. Full calendar conformance is `NO` and the implementation stays
blocked.

Trusted persistence `02f96203...1a12772` is closed, certified, unchanged and not
re-reviewed. Calendar science, failed calendar lineage, BTC-019 and Epic T are
unchanged. No observation was collected and no real Stage-B evaluation ran.

Final classification is
`ETF_CALENDAR_RUNTIME_OWNER_ATTESTATION_V1_READY_FOR_XHIGH_REVIEW`. Successful
implementation authorizes only POSTP1-002V2A-PAD3 independent exact-hash xHigh
proof-architecture review. Only that review PASS may authorize the final ETF
calendar implementation/refreeze ticket, which must then rewrite the
`common_etf_session_status` generator capture, remove the wrapper-installed
guards, insert the five direct dependency assertions, implement startup and
per-epoch pre/post attestation, persist execution attestation evidence and
preserve the exact eleven-owner graph and the calendar science before an
independent exact-hash calendar closure review.

### Scope note

The transitive execution closure is broader than the literal PAD3 owner-set
wording, which specifies exactly eleven attested owners. That census is
preserved exactly — eleven frozen, eleven source-discovered, eleven
runtime-attested — and the closure is an additional mechanically derived tier.
It was added because independent adversarial verification reproduced, against
the implementation, that the eleven-owner surface alone admits a wrong
scientific result under ordinary project-owned drift, which is the same class of
defect that failed PAD2. Reviewers should treat the closure tier as the material
scope extension of this decision.

### Independent proof-architecture review result

POSTP1-002V2A-PAD3 independently reproduced exact parent
`b8f8b92d...f6b5b996`, all sixteen material children and their parent bindings,
failed PAD2 parent `b5ca36bf...b2a8abe9`, certified trusted-persistence dependency
`02f96203...1a12772`, the exact CPython 3.12.14 identity, and closure expectation
digest `d41b47db...e7b7`. The current mechanically derived calendar-module closure
is exactly 25 functions, 7 classes, 15 values and 14 imports; its intra-module
fixpoint, nested-code scan, code/value fingerprints, eleven-owner identity
contract, route checks, epoch sequencing, lazy-result refusal, current-production
blockers, material binding and determinism otherwise reproduced. The focused
suite passed 148 tests, the combined PAD3/PAD2/PAD1-R1/PAD1 suite passed 440, and
the calendar/ETF/trusted-persistence regression passed 741 with the one explained
PostgreSQL opt-in skip.

The candidate nevertheless failed with
`FAIL — PROJECT IMPORT EXECUTION CLOSURE INCOMPLETE`. A project-owned import is
attested by module route/source identity and by the runtime identity of its
top-level functions, but the derivation does not recurse through the globals
those functions and the calendar owner read. After a clean conforming
attestation, changing only `_flow.FIVE_DAY_ETF_FLOW_WINDOW_DAYS` or
`_flow.FIVE_DAY_ETF_FLOW_FEATURE_ID` leaves the complete attestation digest
unchanged. The feature-ID mutation changes the end-to-end scientific result from
`ETF_FLOW_5D` to `WRONG`, and the epoch admits it with equal pre/post digests.
Mutating a `_flow` constant during the operation is likewise admitted; the same
persistent mutation on an exception path escapes the drift sweep. Replacing
`_flow.EtfFlowFeatureResult` and substituting both the package re-export and
calendar binding of `require_utc_datetime` also pass unchanged while effective
runtime behavior changes.

A separate blocking class-closure defect was reproduced. The class attestor
records names and wrapper states for dataclass-generated functions but does not
fingerprint or reject them. Replacing `ScientificEtfFlowResult.__init__` leaves
the full attestation digest unchanged, changes an end-to-end result from
`NOT_EVALUABLE` to `WRONG`, and is admitted by the epoch. Adding an uncertified
method also leaves the class conforming despite the frozen refusal code.

The exact PAD3 candidate remains immutable, non-certified, unused and at zero
observations. No review fix, proof artifact change or production change was
made. Do not automatically create POSTP1-001V2A-PAD3-R1 and do not start I2;
the incomplete cross-module/class closure requires an explicit new bounded
proof-architecture decision. Calendar implementation/refreeze,
POSTP1-001V2R1, POSTP1-003R3, POSTP1-004 and collection remain blocked;
trusted persistence, failed PAD2 lineage, BTC-019 and Epic T remain unchanged.

## POSTP1-001V2A-PAD4 — `DEFINE_ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH PROOF-ARCHITECTURE REVIEW`
**Dependency:** POSTP1-002V2A-PAD3 failure,
`ETF_CALENDAR_PROOF_ARCHITECTURE_REQUIRES_NEW_DECISION`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Required review:** POSTP1-002V2A-PAD4, one independent exact-hash xHigh
proof-architecture review
**Artifacts:** `prospective_evidence/etf_calendar_isolated_scientific_worker_v1/`
**Decision commit:** `02df82c2516ebcc50a592e5466fd15a61dcee481`
**Decision hash:** `cc1b325a656f5b0be046d46700a4fcb9ad7ad94bf9b3440acac164677b809e78`

### New proof architecture

This is an explicit new proof-architecture decision, not a PAD3 revision. No
`POSTP1-001V2A-PAD3-R1` was created, the failed
`ETF_CALENDAR_RUNTIME_OWNER_ATTESTATION_V1` parent `b8f8b92d...f6b5b996` is
untouched and is never certified here, and the whole failed lineage
`0c237c1b...887b55d`, `a7d2b087...534dd0`, `dc36ffe2...f1372c3e`,
`9f6af179...7ac86295`, `7ef114fe...8d17b`, `b5ca36bf...b2a8abe9` and
`b8f8b92d...f6b5b996` remains immutable, non-certified, unused and at zero
observations.

PAD3 proved that a clean attestation of the eleven owners plus the calendar
module's own functions, classes, values and imports is insufficient: persistent
mutation of `_flow.FIVE_DAY_ETF_FLOW_WINDOW_DAYS`,
`_flow.FIVE_DAY_ETF_FLOW_FEATURE_ID`, `_flow.EtfFlowFeatureResult`, the
`require_utc_datetime` re-export origin or the dataclass-generated
`ScientificEtfFlowResult.__init__` changes the science while the attested
surface is unchanged. Every earlier decision answered a defect by enlarging the
enumerated surface, and the mutable execution surface expands transitively, so
the enumeration can always be one object short.

PAD4 therefore changes the boundary rather than the list: **do not share mutable
Python scientific execution state with the application process**, rather than
attempt to enumerate every mutable object capable of affecting execution.
Recursive same-process runtime object attestation, transitive mutable-object
closure across the repository, reflection blacklist completeness and
generated-runtime-method enumeration are explicitly abandoned as completeness
proofs. PAD3's measured 25-function, 7-class, 15-value, 14-import runtime
closure is demoted to archived diagnostic evidence explaining why PAD3 failed.

### The isolated scientific worker

`ETF_CALENDAR_SCIENTIFIC_WORKER` is a fresh operating-system process created by
an exec-style launch of the exact frozen CPython 3.12.14 interpreter under
`-I -S -B`: fresh interpreter, fresh `sys.modules`, fresh project imports, no
inherited Python module object, environment-variable Python configuration
ignored, user site disabled, `sitecustomize`/`usercustomize` not executed,
uncontrolled current-directory import precedence disabled and `sys.path`
explicitly parent-controlled with no dependency on ambient `PYTHONPATH`. The
child receives a frozen minimal environment, so parent environment drift after
controller startup cannot reach it. A fork-only inherited interpreter is
`NOT_AN_AUTHORIZED_SCIENTIFIC_WORKER`. One canonical request enters on stdin,
exactly one fully materialized canonical response leaves on stdout, and the
process exits; there is no worker pool, no reuse, no background thread, no async
continuation and no lazy result. A wrong interpreter refuses with
`REFUSE_SCIENTIFIC_AUTHORITY` before any project import runs.

### Certified source universe, not object closure

`ETF_CALENDAR_WORKER_PROJECT_SOURCE_MANIFEST_V1` is the recursive project import
closure of the worker entrypoint, derived mechanically from static import
declarations — nested function-level declarations included — plus every ancestor
package, binding each module's canonical name, canonical source path and
SHA-256. For current production it is exactly 116 modules at manifest digest
`674b006a...3aadbb8`. No project-owned module outside the manifest may execute
in the worker. The proof boundary is certified source modules, not every runtime
object reachable after import, because under a fresh one-shot process every
project-owned runtime object — including a dataclass-generated `__init__` — is
freshly constructed from certified source under the frozen interpreter. A source
change that alters a generated class changes the manifest and requires refreeze.

Every non-stdlib dependency is explicitly frozen. The artifact freezes the rule
and the mechanically derived distribution roots (`alembic`, `cryptography`,
`numpy`, `scipy`, `sqlalchemy`); each launch binds the exact distribution,
version, install location and installed `RECORD` hash-manifest digest into the
request and the response, and the worker verifies them without `importlib`.
Install locations and wheel digests are deliberately launch-bound rather than
artifact-bound, because binding machine-specific environment material into the
decision would make the frozen decision hash unreproducible for an independent
reviewer.

The closed worker-coding rule is scoped to the two repository-owned
authoritative worker modules, `etf_calendar_scientific_worker_entry.py` and
`etf_calendar_worker_protocol.py`. They may not use `exec`, `eval`, `compile`,
`__import__`, `importlib`, `runpy`, `marshal`, `pickle`, `cloudpickle`, `dill`,
`ctypes`, `subprocess`, `multiprocessing`, network or database client modules,
or process-spawning `os` capabilities. Production calendar source remains
governed by the compiled root witness and the closed AST store grammar, not by
this rule, and this rule makes no claim to enumerate hostile Python techniques.

### Protocol and admission

`ETF_CALENDAR_SCIENTIFIC_WORKER_REQUEST_V1` is canonical JSON: schema-validated,
unknown fields refused, NaN/Infinity refused, timestamps canonical UTC with a
round-trip check, decimals canonical strings, and the received bytes must
re-serialize to themselves, which is the enforceable form of the no-pickle rule.
No function, class, module object, live `CalendarEvidenceStore`, pickled object
or callable crosses the boundary; the worker reconstructs a read-only evidence
view from canonical validated data. `ETF_CALENDAR_SCIENTIFIC_WORKER_RESPONSE_V1`
carries the worker, calendar, trusted-persistence, interpreter, entrypoint,
protocol, source-manifest and dependency-manifest identities, the request digest
echo, the operation, the fully materialized result and its digest, the
post-execution verification verdict and the one-request-one-process flag, with
no memory addresses. The controller admits a result only after every binding
reproduces and the process terminated cleanly; timeout, crash, protocol error,
extra stdout or any mismatch is `RESULT_NOT_ADMITTED` / `DATA_QUALITY_FAIL` with
no silent retry on a different authority path. The decision hash itself is
controller-bound by echo comparison, because the decision artifact is
deliberately outside the worker's certified source universe.

### Preserved authority and current production

The compiled root-binding witness, the root-cell prohibition, the closed AST
store-use grammar, the exact eleven-owner census and graph, the documented
`put`/`get`/`records`/`envelopes` terminals and the direct dependency-body
requirement are preserved and freshly parent-bound. Process isolation does not
redefine the owner graph and does not legalize wrappers. No ETF calendar
production code was modified: current production still reports zero compiled
root writes, clears or deletes, the single `common_etf_session_status`
generator capture, the same closed-grammar refusal, the five wrapper-installed
dependency guards and no isolated worker, so full conformance is `NO` and the
implementation stays blocked.

### Executed adversarial evidence

Sixteen adversarial regressions execute real worker processes. Parent-process
mutation of the `_flow` window constant, the `_flow` feature ID, the imported
`EtfFlowFeatureResult` class, the dataclass-generated
`ScientificEtfFlowResult.__init__`, the `require_utc_datetime` package
re-export, `sys.modules` and `builtins.sum` each demonstrably corrupts the
parent's own evaluation — the principal regression turns an honest
`ETF_FLOW_5D` into `WRONG`, and the generated-method regression turns
`EVALUABLE` into `WRONG` — while the isolated worker returns the certified
result unchanged, with no generated-method fingerprinting anywhere. A real
`os.fork()` child is shown to inherit the parent mutation that exec does not.
On-disk certified source mutation, a shadowing wrong project origin, an
unexpected project module, a tampered dependency `RECORD`, a leaked `PYTHON*`
environment, a signing-key environment variable, a drifted declared `sys.path`,
a second request in one process, a worker scientific exception, a real timeout
and extra stdout all fail closed.

### Recorded limits

The trusted process model is explicit: the worker is trusted once its certified
source and environment admission passes, and hostile debugger attachment,
operating-system memory injection, kernel compromise and a modification
perfectly racing file verification are out of scope. No operating-system-level
network sandbox is claimed; the no-network, no-signing-key and no-database
guarantees rest on the frozen read-only operation registry, the frozen minimal
child environment and the static closed worker-source prohibition. The current
package re-export graph makes the certified universe 116 modules wide and
includes `btc_predictor.db` and HTTPS-capable calendar collection modules even
though no frozen operation reaches them; the direct-import reduction that
narrows this is explicitly deferred to the final calendar implementation ticket.
The prototype non-authoritative evidence admission mode installs an
already-verified acquisition snapshot directly, because the authoritative
production-signed envelope replay path needs a production signing capability the
worker must never hold; the authoritative mode uses only documented store APIs.

Trusted persistence `02f96203...1a12772` is closed, certified, unchanged and not
re-reviewed. Calendar science, failed calendar lineage, BTC-019 and Epic T are
unchanged. No observation was collected and no real Stage-B evaluation ran.

Final classification is
`ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1_READY_FOR_XHIGH_REVIEW`. Successful
implementation authorizes only POSTP1-002V2A-PAD4 independent exact-hash xHigh
proof-architecture review. Only that review PASS may authorize POSTP1-001V2A-I2,
the final ETF calendar implementation/refreeze, which must then rewrite the
`common_etf_session_status` generator capture, remove the wrapper-installed
guards, insert the five direct dependency assertions, implement the one-shot
isolated scientific worker with its canonical request/response protocol and
controller result admission, preserve the exact eleven-owner graph and the
calendar science, and refreeze `ETF_PUBLICATION_CALENDAR_AUTHORITY_V1` before an
independent exact-hash calendar closure review. Only that closure PASS may
unblock POSTP1-001V2R1.

### Independent proof-architecture review result

POSTP1-002V2A-PAD4 independently reproduced exact parent
`cc1b325a...7b809e78`, all 17 material children mechanically enumerated from the
single builder registry, 17/17 child reproduction and 17/17 parent binding, the
frozen CPython 3.12.14 identity (`hexversion` 51121904, `cache_tag`
`cpython-312`, magic `cb0d0d0a`), the failed PAD3 parent `b8f8b92d...f6b5b996`,
the whole failed proof and calendar lineage, certified trusted-persistence
dependency `02f96203...1a12772`, the recursive 116-module project import closure
at digest `674b006a...3aadbb8` re-derived from an independent implementation,
the five non-stdlib distribution roots, the preserved compiled root-binding
witness, root-cell prohibition, closed AST store grammar, exact 11/11 owner
census and graph, the direct dependency-body rule and every unchanged
current-production blocker. All fifteen requested material mutations moved both
the owning child hash and the parent hash, and the parent reproduced under three
`PYTHONHASHSEED` values, reversed child order, an alternate working directory
and a fresh output directory that is byte-identical to the persisted namespace.
The focused PAD4 suite passed 77, the combined PAD4/PAD3/PAD2/PAD1-R1/PAD1 suite
passed 517, and the wider calendar, ETF, trusted-persistence and V1/V2 corpus
regression passed 1,279 with the three explained skips. `compileall` and
`git diff --check` are clean.

**The isolation boundary itself is sound and is not the defect.** Real
exec-launched worker processes were driven for every isolation probe. Parent
mutation of `_flow.FIVE_DAY_ETF_FLOW_FEATURE_ID`,
`_flow.FIVE_DAY_ETF_FLOW_WINDOW_DAYS`, the generated
`ScientificEtfFlowResult.__init__`, the `require_utc_datetime` re-export,
`sys.modules` and `builtins.sorted` each demonstrably corrupted the parent's own
evaluation while the worker returned the certified result unchanged; the
principal feature-ID probe reproduced parent `WRONG` against worker
`ETF_FLOW_5D`. A real `os.fork()` child inherited the mutation that exec does
not. `-I -S -B`, the frozen `LC_ALL`/`LANG`/`TZ` child environment, disabled user
site, unexecuted `sitecustomize`/`usercustomize`, ignored ambient `PYTHONPATH`,
parent-bound `sys.path`, the frozen three-operation registry, canonical
non-executable IPC, lazy-result refusal, one-request-one-process, result-digest
binding, timeout, crash, signal, extra-stdout and typed-exception handling, the
signing-key and `PYTHON*` environment refusals and the wrong-dependency-origin
refusal all failed closed.

The candidate nevertheless failed with
`FAIL — EXECUTED BYTECODE NOT BOUND TO CERTIFIED SOURCE`, plus three further
independent release-critical authority-anchoring defects.

1. **Executed bytecode is not bound to the certified `.py` source.** `-B` only
   suppresses bytecode *writes*; nothing suppresses or validates cached
   bytecode *reads*. A `__pycache__/flow.cpython-312.pyc` was forged under the
   frozen interpreter carrying different executable code while its timestamp
   invalidation header still matched the certified source. With the certified
   `btc_predictor/features/flow.py` bytes unchanged, its origin path unchanged
   and the request manifest digest exactly `674b006a...3aadbb8`, the real worker
   executed the forged bytecode and the controller admitted
   `feature_id: FORGED_BYTECODE_ID`. No `sys.pycache_prefix` isolation,
   hash-based invalidation requirement, `__cached__` check or `__pycache__`
   absence check exists anywhere in the architecture.
2. **`FAIL — CERTIFIED SOURCE AUTHORITY NOT FROZEN.`** `build_scientific_request`
   re-derives the manifest from live disk and
   `verify_project_source_manifest` only compares disk against that
   caller-supplied manifest. Mutating a certified project source file *before*
   request construction produced a new self-consistent digest
   (`36ccbc82...`, and `37b7ffa2...` for the semantic variant) that was
   admitted; the semantic variant admitted a drifted
   `feature_id: WRONG_DRIFTED_ID` in place of `ETF_FLOW_5D`. Post-request drift
   is correctly refused, so the frozen authority binds nothing before request
   time.
3. **`FAIL — CONTROLLER AUTHORITY BINDING INVALID.`** The worker echoes
   `payload["worker_authority_sha256"]` and `admit_worker_result` compares that
   echo with the same request value. `cc1b325a...7b809e78` appears in no
   executable file in the repository. Requests declaring
   `0000...0000` and `deadbeef...deadbeef` were both admitted with a real
   scientific result. `controller_result_admission_rule.json` materially claims
   `worker_authority_hash_is_controller_bound` and lists
   `worker_authority_identity` and `worker_source_manifest_identity` under
   `validated_before_admission`; echo comparison establishes neither.
4. **`FAIL — THIRD-PARTY INSTALLED CONTENT NOT ATTESTED` and
   `FAIL — THIRD-PARTY DEPENDENCY AUTHORITY NOT FROZEN.`**
   `verify_third_party_manifest` hashes only the `RECORD` file and never checks
   any installed file against the per-file hashes `RECORD` declares. With
   `RECORD` bytes unchanged and one executable installed dependency file
   modified, the tampered dependency code executed inside the worker and the
   result was admitted. Separately, the declared `version` is never compared to
   anything: a manifest declaring `99.99.99-FORGED` for all five distributions
   was admitted, so no reviewed semantic dependency authority exists.

The exact PAD4 candidate remains immutable, non-certified, unused and at zero
observations. No review fix, proof-artifact change or production change was
made, because authority anchoring itself is incomplete and section 65 forbids
patching it inside review. The fresh-exec process-isolation concept is **not**
rejected and same-process runtime-object attestation must **not** be reopened: a
`POSTP1-001V2A-PAD4-R1` that preserves this isolation boundary and repairs
executed-code binding, frozen source anchoring, controller authority anchoring
and third-party content attestation is the indicated path. A successor must also
resolve explicitly whether the exact 116-module manifest child is scientific
authority, because it is embedded in the parent hash and the I2-mandated
`common_etf_session_status` rewrite will necessarily move it. Calendar
implementation/refreeze, POSTP1-001V2R1, POSTP1-003R3, POSTP1-004 and collection
remain blocked; trusted persistence, calendar science, failed proof and calendar
lineage, BTC-019 and Epic T remain unchanged.

## POSTP1-001V2A-PAD4-R1 — `REPAIR_ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_AUTHORITY_ANCHORS_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH FINAL
xHIGH PROOF-ARCHITECTURE REVIEW`
**Dependency:** POSTP1-002V2A-PAD4 failure,
`ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1_REQUIRES_FIX`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Required review:** POSTP1-002V2A-PAD4-R1, one independent exact-hash final
xHigh proof-architecture review
**Artifacts:** `prospective_evidence/etf_calendar_isolated_scientific_worker_v1_r1/`
**Decision commit:** `37f0db2b12c86b5809d213ae3bdda77a46cc82c2`
**Decision hash:** `3415765f63a902e415e039ea71892087274541c1e8976a46d41c8f4afde37ebc`

### A bounded correction, not a new architecture family

This is a correction of PAD4. No `POSTP1-001V2A-PAD5` was created, the failed
PAD4 parent `cc1b325a...7b809e78` keeps its own untouched namespace and remains
failed, non-certified, unused, immutable, superseded before use and at zero
observations, and the whole failed lineage `0c237c1b...887b55d`,
`a7d2b087...534dd0`, `dc36ffe2...f1372c3e`, `9f6af179...7ac86295`,
`7ef114fe...8d17b`, `b5ca36bf...b2a8abe9`, `b8f8b92d...f6b5b996` and
`cc1b325a...7b809e78` is preserved unchanged. Same-process runtime-owner
attestation, transitive mutable-object closure, reflection-blacklist
completeness and generated-method enumeration are explicitly **not** reopened.

POSTP1-002V2A-PAD4 found the fresh-exec process-isolation boundary **sound**,
so the proven closed input boundary is preserved verbatim: a fresh exec'd
CPython 3.12.14 worker under `-I -S -B`, one request per process, no parent
Python object sharing, canonical JSON IPC, no pickle/cloudpickle/dill/marshal
IPC, lazy-result refusal, controller result admission, fork-only refusal and
parent monkeypatch isolation. The corrected proof strategy is
`CERTIFIED_SOURCE_AUTHORITY + FROZEN_THIRD_PARTY_ARTIFACT_AUTHORITY +
FROZEN_CPYTHON + FRESH_EMPTY_BYTECODE_CACHE_NAMESPACE + CLOSED_STORE_GRAMMAR +
COMPILED_ROOT_WITNESS + ONE_SHOT_EXEC_ISOLATED_SCIENTIFIC_WORKER +
TRUSTED_CONTROLLER_AUTHORITY_CONTEXT`, frozen across 20 mechanically enumerated
parent-bound children.

### Repair A — executed bytecode is bound to certified source

`-B` suppresses bytecode *writes* only; nothing suppressed or validated
bytecode *reads*, so a forged timestamp-valid
`__pycache__/flow.cpython-312.pyc` executed while the certified `.py` bytes,
origin and manifest digest were all unchanged. Every worker now additionally
runs under `-X pycache_prefix=<fresh empty per-worker directory>`. The
namespace is controller-created, proven empty before launch, never shared with
any repository or `site-packages` `__pycache__`, never reused between workers,
never selected from the scientific request and removed after the worker exits.
Before it imports even the certified protocol module the entrypoint refuses
unless `sys.pycache_prefix` is exactly the declared namespace,
`sys.dont_write_bytecode` is `True` and the namespace is empty; the protocol
module re-verifies the same property as the owning authority, and every loaded
certified and reviewed-dependency module's `__cached__` must lie inside the
namespace. The exact `__file__`/`__spec__.origin` source-path checks are
preserved, because a *sourceless* `flow/__init__.pyc` package shadow is not
covered by a cache namespace at all. The cache path is operational launch
material and is deliberately not scientific identity evidence.

### Repair B — frozen certified source authority

Authority construction and runtime are now two distinct operations. Mechanical
derivation — the reviewed recursive static import closure, nested declarations
followed, ancestor packages included — is used only for authority construction,
refreeze, review and consistency checking. Runtime consumes an already-frozen
expected manifest and compares module, relative path, SHA-256 and manifest
digest exactly; unknown, missing, additional or altered entries refuse. The
request builder has no manifest parameter, so source drift that exists before
request construction leaves the request bound to the frozen expected values and
the worker refuses the drifted disk instead of self-certifying.

The exact 116-module universe at `674b006a...3aadbb8` is frozen as
`ETF_CALENDAR_WORKER_PRE_I2_SOURCE_MANIFEST_FIXTURE_V1` with role
`PRE_I2_CONFORMANCE_FIXTURE_AND_PROVENANCE`: an architecture conformance test
vector, provenance and a pre-I2 source-drift regression anchor. It is
explicitly **not** the future production scientific source authority, and it is
embedded as literal material so it stays immutable when I2 changes source. The
candidate worker universe is 119 modules at `c6a71401...7aa89332`, adding the
three corrected worker-owned modules. POSTP1-001V2A-I2 **must** derive the
exact final worker project-source manifest after all its source changes are
complete and parent-bind that exact manifest to
`ETF_PUBLICATION_CALENDAR_AUTHORITY_V1`. I2 may perform the anticipated
direct-import reduction provided the calendar science, the outputs and the
replay-owner graph are unchanged and the manifest is mechanically re-derived;
the proof-architecture hash does not change merely because the production
manifest narrows.

### Repair C — the trusted controller authority context

PAD4 admitted a result when the worker echoed `worker_authority_sha256` back to
the request. `ScientificWorkerAuthorityContext` now holds the trusted expected
proof-architecture identity, source manifest and digest, third-party
semantic/artifact authority, frozen interpreter identity, calendar authority
identity and trusted-persistence identity. A request cannot construct it, a
response cannot construct it, live disk cannot silently replace it and the
installed environment cannot silently replace it. `build_scientific_request`
takes the context and copies the authority fields from it; there is no raw
`decision_sha256` parameter. Admission requires request equals context **and**
response equals context **and** response cross-binds to the request: caller,
request and worker agreeing with each other is necessary but never sufficient.

The candidate parent hash cannot be materially embedded inside itself and no
cryptographic self-hash fixed point is attempted. The architecture uses a
two-stage boundary: the reviewer or harness instantiates the context with the
recomputed parent hash, which comes from the trusted review context and never
from the scientific request. `production_authority_context_from_calendar_authority`
refuses today with `PRODUCTION_AUTHORITY_CONTEXT_NOT_YET_BOUND_BY_POSTP1_001V2A_I2`,
because the production context must be derived from the final calendar
authority, never from the request, the current filesystem, the ambient
environment or a caller-selected SHA.

### Repair D — third-party semantic and installed-content authority

The exact reviewed registry is frozen: `alembic` 1.19.1, `cryptography` 50.0.1,
`numpy` 2.5.2, `scipy` 1.18.1 and `SQLAlchemy` 2.0.52, each with its canonical
distribution name, expected root module, reviewed `RECORD` SHA-256, normalized
`RECORD` content-manifest digest and row counts. Distribution, version,
reviewed artifact identity and root-module mapping are parent-bound; absolute
install location and `RECORD` path stay launch-bound, so semantic authority is
portable while installation material is not. An observed version that differs
from the reviewed version refuses, and a same-version but different unreviewed
artifact refuses because the reviewed `RECORD` identity is parent-bound.

Before any scientific project import, the worker parses each reviewed `RECORD`
with bounded deterministic CSV parsing, refuses an unreviewed hash algorithm
rather than skipping it, resolves each row safely — absolute paths, Windows
separators, `.` segments and interior traversal refuse, leading parent segments
are permitted only for console-script rows that stay inside the installation
environment — and verifies every declared file's bytes and size, including
compiled extension and shared-library rows. The only reviewed unhashed-row
exceptions are the distribution's own `RECORD`, whose exact bytes are
parent-bound, and install-generated `__pycache__` bytecode, which is
structurally unreachable under the enforced fresh cache namespace; any other
unhashed installed file refuses. This ordering is why the corrected protocol
lives in `etf_calendar_worker` rather than under `btc_predictor`: importing
`btc_predictor` executes `numpy`, `scipy`, `sqlalchemy` and `alembic` through
its re-export graph, so a protocol module inside the application package could
only attest dependencies after they had already run.

### Executed adversarial evidence

The focused suite passed 100 tests driving real exec'd worker processes, the
combined PAD4-R1/PAD4/PAD3/PAD2/PAD1-R1/PAD1 proof-architecture suite passed
617, and the wider calendar, ETF, trusted-persistence and V1/V2 corpus
regression passed 1,453 with the three explained skips. A
side-by-side probe reproduced the PAD4 defect exactly — `-I -S -B` alone
executes a forged `.pyc` as `FORGED_BYTECODE_ID` — and the same tree returned
`CERTIFIED` under a fresh cache namespace. A real worker over a forged
repository `__pycache__/flow.cpython-312.pyc`, with `flow.py` byte-identical to
the certified source, returned `ETF_FLOW_5D`. A forged
`alembic/__pycache__/__init__.cpython-312.pyc` never executed its marker. A
pre-populated namespace refused before the certified protocol module was
imported, a sourceless `flow/__init__.pyc` shadow refused on the origin check,
and a `.pyc`-only project module could not satisfy the frozen manifest.
Pre-request drift of `flow.py`, of both corrected worker modules and of both
reviewed PAD4 worker modules all refused while the request stayed bound to the
frozen digest. `0000...0000` and `deadbeef...deadbeef` were refused with the
worker echoing them consistently, and a context expecting a different hash
refused an otherwise correct request. A `99.99.99-FORGED` version, a
same-version different-artifact `RECORD` and a tampered installed
`alembic/__init__.py` with unchanged `RECORD` all refused before the altered
code executed, proven by an absent execution marker. Parent mutation of
`_flow.FIVE_DAY_ETF_FLOW_FEATURE_ID`, of the generated
`ScientificEtfFlowResult.__init__` and of `sys.modules` each left the worker
result certified, and a real `os.fork()` child still inherits what exec does
not.

### Recorded limits

Hostile filesystem race resistance is explicitly **not** claimed: a malicious
modification perfectly racing verification or use is outside the accepted
trusted-operating-system boundary, and the requirement is deterministic project
and deployment integrity, not hostile kernel defence. No operating-system-level
network sandbox is claimed and none was added; the no-network, no-signing-key
and no-database guarantees still rest on the frozen read-only operation
registry, the frozen minimal child environment and the static closed
worker-source prohibition. The dynamic-import claim is scoped precisely:
authoritative worker entry/protocol dynamic project execution is forbidden and
statically audited, the certified universe is mechanically derived from static
import declarations, an unexpected loaded project module refuses, and the
per-module dynamic-construct scan of the current certified universe is recorded
as a verified current-source fact rather than an eternal universal claim.

### Preserved authority and current production

The compiled root-binding witness, the root-cell prohibition, the closed AST
store-use grammar, the exact eleven-owner census and graph, the documented
`put`/`get`/`records`/`envelopes` terminals and the direct dependency-body
requirement are preserved and freshly parent-bound. No ETF calendar production
code was modified: current production still reports zero compiled root writes,
clears or deletes, the single `common_etf_session_status` generator capture, the
same closed-grammar refusal, the five wrapper-installed dependency guards and no
isolated worker, so full conformance is `NO` and the implementation stays
blocked. Trusted persistence `02f96203...1a12772` is closed, certified,
unchanged and not re-reviewed. Calendar science, failed calendar lineage,
BTC-019 and Epic T are unchanged. No observation was collected and no real
Stage-B evaluation ran.

Final classification is
`ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1_R1_READY_FOR_FINAL_XHIGH_REVIEW`.
Successful implementation authorizes only POSTP1-002V2A-PAD4-R1. Only that
review PASS may authorize POSTP1-001V2A-I2, which must then bind the exact
certified PAD4-R1 hash into the final calendar authority, rewrite the
`common_etf_session_status` generator capture, remove the wrapper-installed
guards, insert the five direct dependency assertions, derive and
calendar-parent-bind the final post-I2 project source manifest, instantiate the
production controller authority context from those certified values, integrate
the one-shot worker, preserve the exact eleven-owner graph and the calendar
science, and refreeze `ETF_PUBLICATION_CALENDAR_AUTHORITY_V1` before an
independent exact-hash calendar closure review. Only that closure PASS may
unblock POSTP1-001V2R1.

## POSTP1-002V2A-PAD4-R1 — `FINAL_XHIGH_PROOF_ARCHITECTURE_REVIEW_ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1_R1`

**Status:** `COMPLETE / FAIL`
**Reviewed ticket:** POSTP1-001V2A-PAD4-R1
**Reviewed decision commit:** `37f0db2b12c86b5809d213ae3bdda77a46cc82c2`
**Reviewed authority:** `3415765f63a902e415e039ea71892087274541c1e8976a46d41c8f4afde37ebc`
**Review model:** independent exact-hash final xHigh proof-architecture review
of the exact corrected worker hash
**Review result:** `FAIL — WORKER BOOTSTRAP SOURCE NOT BOUND BEFORE EXECUTION`
**Execution classification:** `ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1_R1_REQUIRES_FIX`

Independent canonical-JSON regeneration reproduced the exact candidate parent
`3415765f63a902e415e039ea71892087274541c1e8976a46d41c8f4afde37ebc`. All 20
material children mechanically enumerated from the single builder registry
reproduce: 20/20 child reproduction and 20/20 parent binding.

### Independently reproduced valid portions

These portions were independently reproduced and are preserved. A successor
must not reopen, rebuild or renegotiate them.

- **Fresh-exec isolation — VALID.** The one-shot exec'd worker boundary that
  POSTP1-002V2A-PAD4 already found sound reproduces again and remains the
  proven closed input boundary.
- **Repair A — bytecode binding — VALID.** The fresh, controller-created,
  empty per-worker `-X pycache_prefix` namespace closes the PAD4 forged-`.pyc`
  defect.
- **Repair C — trusted controller authority — VALID FOR ITS STATED SCOPE**,
  but unable to close bootstrap ordering because worker-visible authority
  fields are derivable from the supplied request. Within its stated scope
  `ScientificWorkerAuthorityContext` is genuine trusted material that a
  request, a response, live disk and the installed environment cannot
  construct or silently replace, and admission does require request equals
  context and response equals context and response cross-binds to request.
  What it does not do is hand already-executing bootstrap code an authority
  that code could not have reconstructed from its own input.
- **Repair D — third-party semantic/content authority — VALID.** The exact
  reviewed five-distribution semantic registry and the per-file
  installed-content verification against the parent-bound `RECORD` identity
  hold.
- **Repair B — frozen source authority — VALID FOR ORDINARY CERTIFIED SOURCE,
  INCOMPLETE FOR THE PRE-TRUST BOOTSTRAP SOURCES.** Runtime consumption of an
  already-frozen expected manifest, with no request manifest parameter and no
  runtime re-derivation, is correct for every certified project module the
  verifier is in a position to check. It does not reach the modules that must
  already have run in order for that verifier to exist.

### Blocking invariant

Already-trusted code does not establish the certified identity of the worker
bootstrap source before that source executes.

The controller allocates the fresh cache namespace, builds the parent-bound
launch material and execs the entrypoint path directly. The frozen expected
manifest is compared against disk inside the worker, by the worker's own
protocol module. Every module that must execute to reach that comparison is
therefore outside it: the manifest check is the first thing the bootstrap
does, not the last thing the controller does. The already-trusted side of the
boundary never hashes the bootstrap files it is about to run.

### Bootstrap package surface

- `etf_calendar_worker/entry_r1.py`
- `etf_calendar_worker/__init__.py`
- `etf_calendar_worker/protocol_r1.py`

This set executes before the normal scientific verifier is trustworthy. The
package `__init__.py` is on the surface because importing the protocol module
executes it first; it is not covered by the `worker_entrypoint_sha256` and
`worker_protocol_sha256` fields, and those two fields are in any case verified
by code that has already run.

### Stable pre-launch bootstrap drift

Two stable pre-launch drift probes were executed against the exact frozen
candidate. In each case the drift was introduced before launch and left in
place across the whole request.

- **Entrypoint drift:** marker **PRESENT**, fabricated scientific result
  **ADMITTED**.
- **Protocol drift:** marker **PRESENT**, fabricated scientific result
  **ADMITTED**.

The execution marker proves the drifted bootstrap module really ran, and the
controller then admitted a fabricated scientific result. Pre-launch bootstrap
drift is therefore not merely undetected; it is authoritative. This is the
precise ordering complement of the POSTP1-002V2A-PAD4 pre-request source-drift
finding that Repair B otherwise closes: Repair B moved the certified-source
authority ahead of request construction, but the bootstrap source is ahead of
Repair B.

### Consequences

The exact PAD4-R1 candidate remains immutable, non-certified, unused and at
zero observations. No review fix, proof-artifact change, production change,
calendar-science change or candidate-authority change was made, because
authority ordering itself is incomplete and a review may not patch the
authority it is reviewing. The isolated-worker proof-architecture family is
**not** rejected, same-process runtime-object attestation must **not** be
reopened, and the validated isolation, bytecode and third-party repairs must
be carried forward intact.

Calendar implementation/refreeze (POSTP1-001V2A-I2), POSTP1-001V2R1,
POSTP1-003R3 and POSTP1-004 remain **BLOCKED**. Collection is **NOT
AUTHORIZED** and observations remain **0**. No prospective observation was
collected and no real Stage-B evaluation ran. Certified trusted persistence
`02f96203bf4ff21a5603161c54db2e5325f81deacfb0af5caa1478c2f1a12772` is
**CLOSED / CERTIFIED / UNCHANGED** and was not reopened. Calendar science, the
failed proof and calendar lineage, the untouched failed PAD4 namespace at
`cc1b325a...7b809e78`, BTC-019 (**UNTOUCHED**, sealed sample unopened) and
Epic T (**UNCHANGED**) are all unaffected.

### Indicated successor

`POSTP1-001V2A-PAD4-R2` — a bounded correction that pre-verifies the complete
worker bootstrap source set in already-trusted controller code before
subprocess execution, while preserving the validated PAD4-R1 isolation,
bytecode and third-party repairs.

This is a bounded correction of PAD4-R1 and is deliberately **not** a PAD5: no
new proof-architecture family is authorized and the R1 namespace stays
immutable and preserved alongside the failed PAD4 namespace. Successful
POSTP1-001V2A-PAD4-R2 implementation authorizes only its own independent
exact-hash review; only that review's PASS may authorize POSTP1-001V2A-I2.

### Documentation-only correction made by this review

This review also independently identified one documentation-only defect:
`CURRENT_STATE.md` recorded the combined
PAD4-R1/PAD4/PAD3/PAD2/PAD1-R1/PAD1 proof-architecture suite as **615** where
the measured count is **617**, which this record corrects. No unrelated
historical test count was altered, and no wider or full test rerun was
required for this documentation-only review record.

## POSTP1-001V2A-PAD4-R2 — `BIND_ETF_CALENDAR_WORKER_BOOTSTRAP_SOURCE_BEFORE_EXECUTION_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH FINAL
xHIGH PROOF-ARCHITECTURE REVIEW`
**Dependency:** POSTP1-002V2A-PAD4-R1 failure,
`ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1_R1_REQUIRES_FIX`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Required review:** POSTP1-002V2A-PAD4-R2, one independent exact-hash final
xHigh proof-architecture review
**Artifacts:** `prospective_evidence/etf_calendar_isolated_scientific_worker_v1_r2/`
**Decision commit:** `d6b5565a7006eec323e990d906e3a1240a2ee807`
**Decision hash:** `68e6bd074a027900b2f3dde3da0a31b6d1cb2f1b9fc6c563e9b45bdc70e52561`

### A bounded ordering correction, not a new architecture family

No `POSTP1-001V2A-PAD5` was created. The failed `PAD4` parent
`cc1b325a...7b809e78` and the failed `PAD4-R1` parent `3415765f...fde37ebc`
both keep their own untouched namespaces and both remain failed, non-certified,
unused, immutable, superseded before use and at zero observations; the whole
failed lineage `0c237c1b...887b55d`, `a7d2b087...534dd0`,
`dc36ffe2...f1372c3e`, `9f6af179...7ac86295`, `7ef114fe...8d17b`,
`b5ca36bf...b2a8abe9`, `b8f8b92d...f6b5b996`, `cc1b325a...7b809e78` and
`3415765f...fde37ebc` is preserved unchanged. Same-process runtime-owner
attestation is explicitly **not** reopened, and the `-X pycache_prefix` launch
design is explicitly **not** redesigned.

The five portions `POSTP1-002V2A-PAD4-R1` independently reproduced as valid are
carried forward intact rather than rebuilt: fresh-exec isolation, the Repair A
fresh empty per-worker bytecode-cache namespace, the Repair C trusted
controller authority context within its stated scope, the Repair D third-party
semantic and installed-content authority, and the Repair B frozen source
authority for ordinary certified source. The corrected proof strategy is
`BOOTSTRAP_PRE_EXECUTION_SOURCE_BINDING + CERTIFIED_SOURCE_AUTHORITY +
FROZEN_THIRD_PARTY_ARTIFACT_AUTHORITY + FROZEN_CPYTHON +
FRESH_EMPTY_BYTECODE_CACHE_NAMESPACE + CLOSED_STORE_GRAMMAR +
COMPILED_ROOT_WITNESS + ONE_SHOT_EXEC_ISOLATED_SCIENTIFIC_WORKER +
TRUSTED_CONTROLLER_AUTHORITY_CONTEXT`, frozen across 22 mechanically enumerated
parent-bound children.

### The exact failed invariant

```text
NO PROJECT-OWNED WORKER BOOTSTRAP SOURCE MAY EXECUTE UNTIL ALREADY-TRUSTED
CONTROLLER CODE HAS ESTABLISHED ITS EXPECTED PATH AND SOURCE SHA AGAINST THE
TRUSTED ScientificWorkerAuthorityContext.
```

`PAD4-R1` compared the frozen expected manifest against disk *inside the
worker, by the worker's own protocol module*, so every module that had to
execute to reach that comparison was outside it. This is an authority-ordering
defect; fresh-process isolation itself remains valid.

### The complete pre-trust bootstrap source set

The set is derived mechanically — the transitive static project-import closure
of the exec'd entrypoint restricted to the authoritative worker package, plus
every ancestor package — and it is deliberately wider than the two filenames
the review named. In execution order it is
`etf_calendar_worker/__init__.py`, `etf_calendar_worker/protocol_r1.py`,
`etf_calendar_worker/protocol_r2.py` and `etf_calendar_worker/entry_r2.py`,
four files at `1811e04d...ead411`. The package initializer is a member because
importing the protocol executes it first and neither `worker_entrypoint_sha256`
nor `worker_protocol_sha256` covered it. The reviewed `PAD4-R1` protocol
implementation is reused rather than forked, so `protocol_r1.py` executes
during bootstrap and is pre-verified with the rest of the set; every reviewed
verification routine is therefore inherited unchanged instead of restated.
Every member is also an ordinary member of the certified 120-module source
manifest with the identical path and SHA-256, so the bootstrap manifest is not
a second, weaker source of truth.

Completeness is proven rather than asserted, by four mechanical properties: no
bootstrap module declares a module-level project import outside the set; no
bootstrap module declares a module-level import outside the standard library,
so no third-party code can run before the reviewed installed-content
attestation; every deferred, function-scoped certified import declared by a
bootstrap module is an ordinary certified manifest member that Repair B covers;
and every deferred loader in the entrypoint is called strictly after the
bootstrap, certified-source and third-party verifiers, enforced by AST
statement order rather than by comment. Moving `_load_calendar` above
`verify_project_source_manifest` refuses. The closed worker-coding rule is now
scoped to the whole bootstrap set instead of two filenames.

### Trusted controller pre-execution binding

`run_scientific_worker(authority_context, request, launch)` is the only
supported scientific launch path and the trusted context is a required
positional argument, so pre-verification is unavoidable. Before any process
exists the controller receives the trusted context, takes the expected
bootstrap manifest from it, resolves each source beneath the certified project
root, reads the exact bytes, computes SHA-256, compares path and SHA, and
raises `BootstrapSourcePreVerificationError` on any mismatch — before the fresh
cache namespace is allocated and before `subprocess.run` is reached. Per source
it checks the expected relative path, the resolved expected project root, the
absence of any alternate source candidate, the absence of a sourceless bytecode
replacement, regular certified-source file semantics, the absence of an earlier
`sys.path` entry that would shadow the worker package, and the exact SHA-256.
Module name alone is never identity. `_spawn_unverified_worker_process` remains
as a private, non-authoritative raw helper that scientific admission never
uses.

The request and response schemas move to `..._V1_R2`: the two ad-hoc
`worker_entrypoint_sha256` and `worker_protocol_sha256` fields are replaced by
the complete `worker_bootstrap_manifest` and its digest, which is
authority-bound on both the request and the response. In-worker bootstrap
checks remain as declared defence in depth:
`bootstrap_self_verification_is_authority`,
`entrypoint_self_verification_is_authority`,
`protocol_self_verification_is_authority` and
`package_initializer_self_verification_is_authority` are all `false`, and no
worker-visible shared secret was invented as a substitute for correct pre-exec
ordering.

### Executed adversarial evidence

The focused suite passed 89 tests driving real exec'd worker processes. Stable
pre-launch drift of each of the four bootstrap sources, introduced before
launch and left in place across the whole request, was driven through the
ordinary authoritative controller path: in every case the subprocess was
**never spawned**, the execution marker was **ABSENT**, no response was emitted
and nothing was admitted, and no cache namespace was even allocated. The
reproduction control proves the drift is real and that self-verification cannot
be authority: through the private non-authoritative helper the same trees
execute their markers, and the drifted entrypoint, `protocol_r1.py` and
`protocol_r2.py` each have a fabricated scientific result **ADMITTED**, because
a drifted protocol module owns the worker's own `file_sha256` and canonical
serializer and makes the in-worker restatement report itself certified. The
clean positive control pre-verifies, launches and admits the honest result.

A missing bootstrap source, a sourceless `protocol_r2.pyc` replacement, a
competing `etf_calendar_worker.py` module shadow, an alternate worker package
earlier on `sys.path`, a wrong entrypoint path and a symlinked bootstrap source
all refuse before launch. The preserved regressions still hold: a forged
repository `__pycache__/flow.cpython-312.pyc` is not executed, a forged
`etf_calendar_worker/__pycache__/protocol_r2.cpython-312.pyc` marker stays
absent, a pre-populated cache namespace refuses, a sourceless `flow/__init__.pyc`
shadow refuses on the origin check, ordinary pre-request certified-source drift
refuses, `0000...0000` and `deadbeef...deadbeef` are refused with the worker
echoing them consistently, a `99.99.99-FORGED` version refuses, a tampered
installed `alembic/__init__.py` with unchanged `RECORD` refuses with its marker
absent, and parent mutation of `_flow.FIVE_DAY_ETF_FLOW_FEATURE_ID` and of
`sys.modules` leave the worker result unaffected. The shared `.venv312`
mutation regression is serialized and restores under `finally`.

### Secondary review findings, reproduced and reclassified

Neither secondary candidate was accepted uninspected. That
`candidate_review_authority_context` accepts any well-formed SHA was
independently reproduced and **reclassified as not a defect**: constraining the
constructor to one literal value is exactly the self-hash fixed point this
architecture refuses, the hash's trust comes from the caller being the trusted
review or controller context, and the production context is derived from the
final calendar authority instead. The reason is frozen in
`controller_authority_context_rule` and behaviour is unchanged. The
`worker_protocol_placement_reason` wording was reproduced mechanically —
importing the top-level `btc_predictor` namespace alone executes none of the
four reviewed distributions, while importing `btc_predictor.research`, which
every frozen operation requires, executes all four — and corrected as a
documentation wording change that alters no proof architecture.

### Preserved authority and current production

The 116-module manifest keeps its
`PRE_I2_CONFORMANCE_FIXTURE_AND_PROVENANCE` role at `674b006a...3aadbb8` and is
still not production authority; the candidate worker universe is 120 modules.
The compiled root-binding witness, the root-cell prohibition, the closed AST
store-use grammar, the exact eleven-owner census and graph, the documented
`put`/`get`/`records`/`envelopes` terminals and the direct dependency-body
requirement are preserved and freshly parent-bound. No ETF calendar production
code was modified: `etf_publication_calendar.py`, the calendar science, the
`CalendarEvidenceStore` production implementation, the
`common_etf_session_status` generator capture, the wrapper guards and the five
direct dependency bodies are unchanged and remain I2 work, so full conformance
is `NO` and the implementation stays blocked. Trusted persistence
`02f96203...1a12772` is closed, certified, unchanged and not re-reviewed.
Calendar science, the failed lineage, BTC-019 and Epic T are unchanged. No
observation was collected and no real Stage-B evaluation ran.

Final classification is
`ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1_R2_REQUIRES_FIX`.

### POSTP1-002V2A-PAD4-R2 review outcome

The review is **COMPLETE / FAIL — AUTHORITATIVE LAUNCH / ADMISSION BYPASS**.

The candidate parent `68e6bd07...e52561` reproduced exactly, 22/22 material
children reproduce and are parent-bound, and `restore_artifacts` reproduces the
namespace byte-exact. The PAD4-R1 authority-ordering defect **is** closed on the
authoritative path: all four bootstrap members, drifted plain and drifted
fabricating, refuse before spawn with **0** subprocesses, **0** pycache
allocations, markers **ABSENT** and nothing admitted. The four-file bootstrap
set is mechanically derived and matches `1811e04d...ead411`; all eighteen
module-time executable constructs are covered while uncalled function bodies are
correctly ignored; `sys.path` shadow, symlink, alternate root, alternate
entrypoint, sourceless and module/package collision all refuse before spawn.
Fresh-exec isolation and Repairs A, B, C and D all independently reproduce as
**VALID**, the compiled root witness, closed store grammar and exact
eleven-owner graph are preserved, and the `candidate_review_authority_context`
secondary candidate is **CONFIRMED NOT A DEFECT** because the controller modules
read no environment variable and no request, worker or environment can select
the bound hash.

The blocking invariant is that **scientific admission does not require, and
cannot authenticate, the controller bootstrap pre-verification it attests to**.
`admit_worker_result` reads only `exit_status`, `request_digest`, `stdout` and
`timed_out`, never `outcome.bootstrap_pre_verification`, and no mechanically
closed call graph or interface boundary prevents a project-owned caller from
combining `_spawn_unverified_worker_process` with `admit_worker_result`; the
only boundary is a leading underscore, a docstring and a test asserting both.
Three independent reproducers each obtain an admitted fabricated scientific
result: through the private raw helper on a drifted bootstrap tree; through a
caller-fabricated PASS `bootstrap_pre_verification` mapping, after which
`scientific_response_evidence` falsely attests `verified_by
ALREADY_TRUSTED_CONTROLLER_CODE`, `verified_before_subprocess_creation true` and
the exact trusted digest `1811e04d...ead411`; and through a hand-built
`WorkerProcessOutcome` with **no subprocess ever created**, which uses only
public names and no private helper, since `WorkerProcessOutcome` and
`AdmissionOutcome` are public frozen dataclasses with no construction guard and
`admit_worker_result` performs no `isinstance` check. This contradicts the
frozen claims `scientific_admission_may_use_the_private_helper = false` and
`controller_result_admission_rule.validated_before_admission` listing
`bootstrap_pre_execution_source_binding`.

The failure is an **API/ADMISSION BYPASS**, local to one module's admission
surface. It is not a bootstrap-completeness defect and not a deeper
proof-boundary defect, fresh-process isolation remains sound, and same-process
runtime-object attestation is **not** reopened. No review fix, proof-artifact
change, production change or candidate-authority change was made; the
`68e6bd07...e52561` namespace is immutable, non-certified, unused and at zero
observations.

The required successor is **POSTP1-001V2A-PAD4-R3**, a bounded admission-binding
correction that must make successful controller bootstrap pre-verification a
necessary and unforgeable precondition of scientific admission, close the
outcome/admission construction surface, and preserve every portion this review
reproduced as valid. Do **not** implement it automatically. Only a passing
independent exact-hash final xHigh review of that successor may authorize
POSTP1-001V2A-I2, which must then bind that certified successor's exact hash
into the final calendar authority — never the failed `PAD4-R2` hash
`68e6bd07...e52561` — rewrite the
`common_etf_session_status` generator capture, remove the wrapper-installed
guards, insert the five direct dependency assertions, derive and
calendar-parent-bind both the final post-I2 project source manifest **and** the
final post-I2 bootstrap source set, instantiate the production controller
authority context from those certified values, integrate the one-shot worker,
preserve the exact eleven-owner graph and the calendar science, and refreeze
`ETF_PUBLICATION_CALENDAR_AUTHORITY_V1` before an independent exact-hash
calendar closure review. Only that closure PASS may unblock POSTP1-001V2R1.

## POSTP1-001V2A-PAD4-R3 — `CLOSE_ETF_CALENDAR_AUTHORITATIVE_LAUNCH_ADMISSION_BYPASS_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH FINAL
xHIGH PROOF-ARCHITECTURE REVIEW`
**Dependency:** POSTP1-002V2A-PAD4-R2 failure,
`ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1_R2_REQUIRES_FIX`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Required review:** POSTP1-002V2A-PAD4-R3, one independent exact-hash final
xHigh proof-architecture review
**Artifacts:** `prospective_evidence/etf_calendar_isolated_scientific_worker_v1_r3/`
**Decision commit:** `02c48103df8f435f29cf073074f2c75259ff18f3`
**Decision hash:** `1fd9a2f9d5e5318505a6c48241f243b358261c100f67c4bc5b2c43ac9bd8bad0`

### A bounded admission correction, not a new architecture family

No `POSTP1-001V2A-PAD5` was created. The failed `PAD4` parent
`cc1b325a...7b809e78`, the failed `PAD4-R1` parent `3415765f...fde37ebc` and the
failed `PAD4-R2` parent `68e6bd07...e52561` all keep their own untouched
namespaces and all remain failed, non-certified, unused, immutable, superseded
before use and at zero observations. The whole failed lineage is preserved
unchanged. Same-process runtime-object attestation, transitive mutable-object
closure, reflection-blacklist completeness, generated-method enumeration, the
process-isolation architecture, the bootstrap-source derivation, the
fresh-pycache architecture and third-party RECORD/content authority are all
explicitly **not** reopened.

The worker package is reused byte-identically: the four-member bootstrap source
set and its digest `1811e04d...ead411` are unchanged, because the reviewed
failure is local to the controller admission surface. Sixteen of the
twenty-five material children are **byte-identical** to the reviewed `PAD4-R2`
children, which the implementation asserts mechanically against the persisted
`PAD4-R2` namespace rather than claiming in prose.

### The exact failed invariant

```text
Scientific admission neither requires nor authenticates the trusted-controller
bootstrap pre-verification that its evidence claims occurred.
```

`PAD4-R2` exposed `WorkerProcessOutcome` and `AdmissionOutcome` as public frozen
dataclasses with no construction guard, and `admit_worker_result` and
`scientific_response_evidence` as separately callable authority-escalation
operations. The only boundary was a leading underscore, a docstring and a test.

### The correction — a closed authoritative execution

The frozen rule is:

```text
NO OUTCOME CREATED WITHOUT SUCCESSFUL TRUSTED-CONTROLLER BOOTSTRAP
PREVERIFICATION MAY ENTER SCIENTIFIC ADMISSION OR PRODUCE AFFIRMATIVE
SCIENTIFIC AUTHORITY EVIDENCE.
```

The correction is structural rather than another value-level echo check. The
generic composition is **removed** from the production scientific API:
`admit_worker_result`, `scientific_response_evidence`, `run_scientific_worker`,
`WorkerProcessOutcome`, `AdmissionOutcome` and `_spawn_unverified_worker_process`
do not exist in `etf_calendar_isolated_scientific_worker_r3.py`. Their logic is
folded inside one closed operation,
`run_isolated_scientific_request(trusted_authority_context, scientific_request,
launch_material)`, which owns the whole frozen order: receive the trusted
context, validate the request, pre-verify the complete bootstrap source set,
allocate the fresh empty bytecode-cache namespace, spawn the exact worker,
obtain the exact result, validate the response, admit, construct affirmative
evidence and return.

Authority comes from **capability ownership and closed control flow**, not from
naming, a field value, a dataclass identity, a secret or a signature. The
capability object, the spawn step, the admission step and the affirmative
evidence constructor are all closure-local; `AuthoritativeScientificExecution`
material lives in a closure-private `WeakKeyDictionary`, so direct
construction, `__new__` bypass and subclassing all yield an object whose every
accessor refuses. The factory that owns the capability is deleted from the
module namespace after one use, because leaving it callable would let a caller
mint a second authority-bearing operation with its own class. No cryptography,
no shared secret and no worker-computable MAC key was introduced: the
controller-side condition is not data the worker could compute, copy or
observe, so the worker cannot mint it.

### Executed adversarial evidence

The focused suite passes 103 tests driving real exec'd worker processes. Each
of the four reviewed `PAD4-R2` bypasses is reproduced first as a **control**
proving the old bypass genuinely worked, and then refused:

- a raw unverified spawn on a drifted bootstrap tree really executes its marker
  and really has a fabricated result **ADMITTED** by the preserved `PAD4-R2`
  surface; offered to R3 the subprocess is **never spawned**, the marker is
  **ABSENT** and there is no admission API to hand the outcome to;
- a caller-fabricated PASS `bootstrap_pre_verification` mapping produces exactly
  the same refusal as `None`, and the string
  `ALREADY_TRUSTED_CONTROLLER_CODE` never appears in a raw diagnostic;
- a hand-built outcome whose every field is genuinely correct — exit 0, correct
  request digest, valid canonical success response, all request-visible
  authority fields correct, correct result digest — is **ADMITTED** by the
  preserved `PAD4-R2` surface and has no route into R3;
- caller-built admission state cannot reach any evidence constructor, because
  no module-accessible evidence constructor exists.

Laundering the R3 hash through the failed `PAD4-R2` evidence builder is also
refused: what it produces cannot carry the affirmative R3 authority marker,
which a mechanical audit proves is constructed at exactly one site.

The preserved regressions still hold through the R3 flow: stable pre-launch
drift of each of the four bootstrap sources never spawns the worker and leaves
its marker absent; a forged repository `.pyc` is not executed; a forged worker
`.pyc` marker stays absent; a pre-populated cache namespace refuses; a
sourceless module origin refuses; ordinary pre-request certified-source drift
refuses; `0000...0000` and `deadbeef...deadbeef` are refused by the trusted
context; a tampered installed `alembic/__init__.py` with unchanged `RECORD`
refuses with its marker absent, serialized and restored under `finally`; and
parent mutation of `_flow` constants, `sys.modules` and `builtins` leaves the
worker result unaffected.

### Mechanical API closure

Two deterministic audits are frozen as evidence. `audit_scientific_api_closure`
proves over the module's own AST that the single process-creation primitive,
the single `AuthoritativeScientificExecution` construction site and the single
affirmative-marker construction site all sit inside the closed operation, that
no reviewed authority-escalation name is defined, re-exported or bound to a
lineage object, that the capability-owning factory is not module-accessible,
and that neither the failed-lineage controllers nor the raw harness can emit
the affirmative marker. `audit_direct_worker_launch_census` surveys 125 paths —
the 120-module certified universe, the controller, the harness and the three
superseded controllers — for every `subprocess`, `os.exec*`, `os.spawn*`,
`posix_spawn` and `multiprocessing` primitive. It reports exactly **one**
production scientific-authority launch site, closure-owned, and **zero** in the
certified worker source universe. It also names, rather than hides, the one
inherited helper R3 re-exports that creates a process at all — the reviewed
`interpreter_base_sys_path`, which runs the frozen interpreter with a fixed
`-c` program to read its own base `sys.path`, passes no scientific request and
cannot emit a scientific response.

### Preserved authority and current production

The 116-module manifest keeps its
`PRE_I2_CONFORMANCE_FIXTURE_AND_PROVENANCE` role at `674b006a...3aadbb8` and is
still not production authority; the candidate worker universe is mechanically
re-derived and is 120 modules at `7ffbf157...a44e8e`, unchanged because the R3
controller is parent-side and outside the worker-visible universe. The reviewed
third-party registry is unchanged at `23e4f1d8...6298a6`. The compiled
root-binding witness, the root-cell prohibition, the closed AST store-use
grammar, the exact eleven-owner census and graph and the direct dependency-body
requirement are preserved and freshly parent-bound. No ETF calendar production
code was modified: `etf_publication_calendar.py`, the calendar science, the
`CalendarEvidenceStore` production implementation, the
`common_etf_session_status` generator capture, the wrapper guards and the five
direct dependency bodies are unchanged and remain I2 work, so full conformance
is `NO` and the implementation stays blocked. Trusted persistence
`02f96203...1a12772` is closed, certified, unchanged and not re-reviewed.
Calendar science, the failed lineage, BTC-019 and Epic T are unchanged. No
observation was collected and no real Stage-B evaluation ran.

Final classification is
`ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1_R3_REQUIRES_FIX`.

### POSTP1-002V2A-PAD4-R3 review outcome

The independent exact-hash final xHigh proof-architecture review is
**COMPLETE / FAIL — CALLER-CREATED STATE CAN BECOME SCIENTIFIC AUTHORITY**.
The failed invariant is:

```text
A caller-created post-admission result can remain inside an admitted,
affirmatively authoritative R3 execution without matching the bound result
digest.
```

Admission itself succeeds correctly, but the returned authoritative execution
exposes result/response mappings whose post-admission contents can be changed by
caller mutation. The live returned authoritative state can therefore diverge
from the exact result digest that was admitted. This is a **BOUNDED RETURN-STATE
/ AUTHORITY-CONTAINER DEFECT**. It is not a bootstrap-source completeness
failure, bootstrap pre-execution binding failure, process-isolation failure,
bytecode-binding failure, source-authority failure, third-party
installed-content failure, worker-protocol redesign requirement or same-process
runtime-object attestation failure. The correction remains bounded to
post-admission authoritative return-state immutability and material-child
consistency for that authority rule; no broader architecture redesign is
currently indicated.

The independently validated R3 properties are:

| Property | Review result |
| --- | --- |
| Supported current API has exactly one authority-bearing scientific flow | YES |
| Failed PAD4-R2 evidence can become R3 authority | NO |
| Stable bootstrap-source drift executes before refusal | NO |
| Bootstrap pre-execution binding remains valid | YES |
| Repair A remains valid | YES |
| Repair B remains valid | YES |
| Repair C remains valid through admission | YES |
| Repair D remains valid | YES |

Repair C's trusted controller/context binding remains valid **through
admission**, but the returned post-admission result is not sufficiently
immutable. The failure does not invalidate Repair C more broadly. The compiled
root witness, closed store grammar, exact eleven-owner graph and direct
dependency-body rule also remain valid.

The candidate at
`1fd9a2f9d5e5318505a6c48241f243b358261c100f67c4bc5b2c43ac9bd8bad0`
is frozen, failed, non-certified, unused, immutable and at zero observations.
The complete failed lineage remains unchanged:

```text
PAD4     cc1b325a656f5b0be046d46700a4fcb9ad7ad94bf9b3440acac164677b809e78
PAD4-R1  3415765f63a902e415e039ea71892087274541c1e8976a46d41c8f4afde37ebc
PAD4-R2  68e6bd074a027900b2f3dde3da0a31b6d1cb2f1b9fc6c563e9b45bdc70e52561
PAD4-R3  1fd9a2f9d5e5318505a6c48241f243b358261c100f67c4bc5b2c43ac9bd8bad0
```

Every failed candidate remains non-certified, unused, immutable and at zero
observations. Trusted persistence
`02f96203bf4ff21a5603161c54db2e5325f81deacfb0af5caa1478c2f1a12772`
remains **CLOSED / CERTIFIED / UNCHANGED**.

The completed review used CPython 3.12.14 and `cryptography 50.0.1`;
`python -m compileall btc_predictor etf_calendar_worker` and
`git diff --check` passed. The full suite was **NOT RUN**, and the completed
review report supplied no exact focused, combined or wider counts. The
historical 5,202-passed / 3-skipped baseline is not a result of this review.
The review itself made no repository changes. Pre-existing uncommitted
documentation changes to `docs/CURRENT_STATE.md`, `docs/INDEX.md` and this
roadmap were present at review startup and were not review mutations.

Observations remain zero and no real Stage-B evaluation ran. Calendar authority
is not certified. `POSTP1-001V2A-I2`, `POSTP1-001V2R1`, `POSTP1-003R3` and
`POSTP1-004` remain blocked; prospective collection is not authorized; BTC-019
is untouched; and Epic T is unchanged. No review fix, implementation,
production-code change or proof-namespace change was made.

## POSTP1-001V2A-PAD4-R4 — `FREEZE_ADMITTED_SCIENTIFIC_RETURN_STATE_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH FINAL xHIGH PROOF-ARCHITECTURE REVIEW`
**Dependency:** POSTP1-002V2A-PAD4-R3,
`COMPLETE / FAIL — CALLER-CREATED STATE CAN BECOME SCIENTIFIC AUTHORITY`
**Bounded defect scope:** post-admission authoritative return-state immutability
and material-child consistency for that authority rule
**Frozen candidate:** `ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1` at
`ae25c2468972725a0ebd2f7742a532f3ec616c2e2cc8e94d93b3de46f86e65bc`
**Required review:** `POSTP1-002V2A-PAD4-R4`, independent exact-hash final xHigh
proof-architecture review
**Implementation commit:** `90fcf88a7be65bd43cefeb0eb766cccde766d6ae`
**Decision-record commit:** `1d6cfdb16361c9c25eadccf4977fd39cf335eaa0`

The bounded invariant is:

```text
ONCE SCIENTIFIC ADMISSION SUCCEEDS, NO CALLER MUTATION MAY CHANGE THE
AUTHORITATIVE RESPONSE, RESULT OR AFFIRMATIVE EVIDENCE REPRESENTED BY THAT
ADMITTED EXECUTION.
```

Equivalently: what was admitted is what the authority permanently represents,
for the whole lifetime of the admitted execution.

### The reviewed defect, reproduced as a control

`POSTP1-002V2A-PAD4-R3` established that admission itself was correct and the
failure happened afterwards. `PAD4-R3` stored its authority as `dict(material)`
— a shallow copy whose `response` value was the live protocol-parser mapping and
whose `result` value was that mapping's own nested `result` object — and handed
both straight back from `execution.result` and `execution.response`. The focused
R4 suite drives the **preserved, untouched** `PAD4-R3` controller and reproduces
exactly that: an honest admitted execution whose returned result mapping is
mutated comes to represent caller-created state, `execution.response["result"]`
and `execution.result` are the same nested object, and the bound `result_digest`
keeps describing what was actually admitted. The same semantic mutation against
R4 changes nothing at all.

### The correction

The correction is structural, not a defensive copy bolted onto an accessor: the
authority-bearing storage stops being a mutable Python container. Successful
admission canonicalises the exact validated response with the already reviewed
worker protocol serialisation, takes the admitted result snapshot out of **that
frozen response snapshot** rather than out of the live parser object, binds the
exact result digest to those canonical bytes, and returns only immutable values.
Affirmative evidence is then constructed *from* the frozen snapshot,
canonicalised into bytes of its own, and only then does the admitted execution
become caller-visible. The nine authority-bearing fields are

```text
admitted                       bool
affirmative_evidence_bytes     bytes
affirmative_evidence_digest    str
failure_reason                 str | None
request_digest                 str
response_bytes                 bytes
response_digest                str
result_bytes                   bytes
result_digest                  str | None
```

and nothing else. They are held in a `FrozenAuthoritySnapshot`, a `tuple`
subclass, because freezing only the *members* of a `dict` is not sufficient: the
container itself would still have `__setitem__`, `update`, `setdefault` and
`pop`, so anything holding the mapping could rewrite a field, promote a refusal
to an admitted execution, or make the affirmative evidence describe something
that was never admitted. A `tuple` subclass has no mutating API at all, in pure
Python or through `object.__setattr__`. There is therefore no nested mutable
descendant to reach and no mutable container to rewrite, and no read-only wrapper
is used: an outer `MappingProxyType` over a mutable graph would leave every
nested container writable and is explicitly **not** the mechanism and explicitly
not sufficient.

`verify_frozen_authority_snapshot` is the single write path into the
closure-private storage and admits only `bool`, `bytes`, `int`, `str` and `None`.
It is deliberately **module-level and inert**: a gate hidden inside the closure
could have its whole body deleted without any mechanical audit noticing, which
would leave the correction resting on an unverified claim, so the gate is placed
where the audit and the suite can actually exercise its refusals. Being callable
grants nothing — it validates a mapping and returns an inert immutable tuple, and
an `AuthoritativeScientificExecution` is still obtainable only from
`run_isolated_scientific_request`.

No member of the returned class hands the snapshot to a caller. The single read
of the storage is a **closure-local function**, not a method, because a method on
the returned object is a caller-visible surface however it is spelled — a leading
underscore is explicitly not the boundary in this architecture. The live class
exposes exactly its seven declared caller-facing members, and the audit verifies
that enumeration against the type rather than against a declared allow-list.

`execution.result`, `execution.response` and `execution.scientific_evidence` are
fresh deterministic decodes of those frozen bytes on every call, so a caller
always receives a new, wholly detached object graph.
`execution.authoritative_snapshot_proof()` reproduces the bound result, response
and affirmative-evidence digests by hashing the frozen bytes alone, never a
caller-visible object, which is how the exact-hash reviewer can establish that
what is represented now is what was admitted then. There is no repair on read:
post-admission mutation moves no digest in either direction. The accessor gives
one uniform verdict on every path: a refusal binds no result digest, so an
unbound digest is reported as unbound (`result_digest_is_bound`,
`unbound_digest_names`) rather than compared against the digest of the canonical
"no result" snapshot, which would read as a spurious mismatch on every refusal.

Two distinct objects are named separately throughout, because conflating them is
how a reviewer could be misled. The **snapshot** is the immutable tuple that
carries the authority content. The **binding container** is the closure-private
`WeakKeyDictionary` that binds an execution to its snapshot: it is an ordinary
mutable mapping, it carries no authority content of its own, and every child that
denies a mutating API says `authority_snapshot_*`, never `authority_storage_*`.

Reflective recovery of the binding container — through the class's closure cells,
the instance's weak-reference callback or a debugger — is deliberately **not**
claimed to be impossible; arbitrary reflective namespace manipulation is outside
the trusted-process threat model this architecture states, and `PAD4-R3` had
identical exposure. The frozen children say so in as many words
(`reflective_recovery_of_the_storage_is_claimed_impossible: false`,
`authority_storage_reachable_through_closure_cells: true`,
`reflectively_recovered_binding_container_is_mutable: true`). What the correction
guarantees instead is that every *value* such a route recovers is an immutable
snapshot, so no route reaches a mutable object carrying authority content — and
the mandatory regressions drive exactly that route to prove it, rather than
re-asserting the claim against itself.

The container resolves a key by `__hash__`/`__eq__` rather than by identity, so a
subclass that spoofed both would resolve to *another* execution's admitted
snapshot and report its authority while carrying none of its own. Subclassing the
authoritative execution is therefore **refused outright**, at class-creation
time. The implementation rationale assumed only a subclass could expose the
snapshot because only a subclass inherited the accessors. The completed review
below invalidated that assumption: an unrelated class can reuse the public
descriptors directly. Refusing subclasses is a strict strengthening relative to
the reviewed `PAD4-R3` controller, whose subclass refused only at accessor use,
but it is not sufficient construction/receiver-identity closure. A control
regression still drives the subclass attack against the preserved `PAD4-R3`
controller.

The intended `PAD4-R3` construction shape is otherwise untouched. An
`AuthoritativeScientificExecution` is still obtainable only as the return value
of `run_isolated_scientific_request`; direct construction, `__new__` bypass and
subclassing still yield an object whose every accessor refuses; the
capability-owning factory is still deleted from the module namespace after one
use; and no separately composable admission, snapshot-store or
affirmative-evidence surface exists. R4 changes post-admission *representation*
immutability and intended to preserve the already-reviewed construction
authority, but the completed review found the bounded unrelated-descriptor
receiver-identity gap described below. No cryptography, shared secret or
worker-computable MAC key was introduced, and the worker package is reused
byte-identically.

### Mechanical audits

Three deterministic audits are frozen as evidence. `audit_scientific_api_closure`
and `audit_direct_worker_launch_census` are carried forward from `PAD4-R3` with
the now-superseded `PAD4-R3` controller added to the surveyed failed lineage: the
census surveys **126** paths and reports exactly **one** production
scientific-authority launch site, closure-owned, and **zero** in the 120-module
certified worker source universe. The new
`audit_authoritative_return_state` is the R4 correction's own audit and is
embedded in the `caller_visible_copy_isolation_rule` child, so the parent hash
depends on it. It is deliberately **behavioural as well as structural**, because
a purely name-shaped audit can be satisfied by an implementation that leaks, and
**surface-complete**, because an audit that inspects a declared allow-list cannot
see an undeclared member. It proves over the module's own AST and the live types
that the closure-private storage is referenced at exactly the three declared
places — its declaration, the one write in `__init__` and the one closure-local
read — so no second read, no mutating method call, no alias and no augmented
assignment exists; that the value written at that one site is the gate's return
value; that exercising the gate with a mutable mapping, a mutable sequence, a
`set`, a `bytearray`, a short field set, an extra field and a non-mapping refuses
every one of them while a complete immutable snapshot is accepted; that the
stored snapshot type is a `tuple` subclass carrying exactly the frozen authority
fields, with no mutating member and no instance dictionary; that the live class
exposes exactly the declared caller-facing material and nothing else; that every
mapping-like accessor returns a fresh canonical decode and each accessor reads
the frozen field it is declared to read; that no refused copy or wrapper
mechanism — `copy.copy`, `copy.deepcopy`, `copy.replace`, `MappingProxyType` or a
second `json` encoding — appears anywhere inside the authority-owning closure;
and that the container exposes no material setter, no material deleter and no
instance dictionary.

It probes **construction** authority behaviourally too, not only the gate, which
is the gap a purely gate-focused probe set leaves open: subclassing, direct
construction, a forged capability and three accessor reads on a `__new__` bypass
must each refuse, and any `ACCEPTED` is a finding. The two construction calls the
audit makes in order to prove they refuse are *declared* as refusal-probe scopes
rather than hidden behind indirection the AST census could not see, and the
closure audit reports the one authority-bearing construction site, the declared
probe sites and any undeclared site separately.

The two carried-forward audits are strengthened in two bounded ways. The
closure audit now also scans aliasing imports, and it records explicitly which
`(lineage module, forbidden name)` pairs actually exist, so an empty result is
distinguishable from an inapplicable check — after `PAD4-R3` removed all six
names, its column is legitimately empty because there is nothing there to alias.
The census now keys each inherited-launch row on the resolved callable and its
qualified name rather than on the module attribute pointing at it, so a second
re-export or a diagnostic alias of an already declared non-worker helper cannot
move this candidate's parent hash for a non-material reason.

### Pre-freeze adversarial hardening

An independent adversarial audit was run against this candidate *before* it was
frozen, and it found a blocking defect of exactly the reviewed class, which was
corrected before the namespace was written. The first draft exposed a `_owned()`
method that returned the live authority-storage `dict`: a caller could rewrite a
frozen field through it, and — because freezing only the *members* of a mapping
leaves the mapping itself writable — could copy an admitted snapshot over a
refusal's and obtain a fully self-consistent affirmatively-admitted execution
whose `authoritative_snapshot_proof()` reported every digest as matching. Four
further gaps were found and closed in the same pass: the return-state audit
inspected a declared accessor allow-list rather than the class's own members, so
it was structurally incapable of seeing that method; the immutability gate was
closure-local and therefore its refusals could not be exercised at all; eight of
nine `preserved_canonical_rejections` named labels the reused protocol does not
raise; and the launch census keyed its inherited-helper rows on the module
attribute name, so a diagnostic re-export moved the parent hash for a
non-material reason.

Recording this is not incidental. The corrected design is what it is *because* of
those findings: the snapshot is a `tuple` subclass rather than a mapping of frozen
values, the single storage read is a closure-local function rather than a method,
the gate is module-level so it can be exercised, and the audit is behavioural and
surface-complete rather than name-shaped.

A second adversarial audit was then run against the corrected candidate. It found
no residual route to change what an admitted execution represents, and surfaced
three further items, all closed before this freeze. The equality-keyed binding
container admitted a subclass that spoofed `__eq__` and `__hash__` — reproduced
against both R4 and the preserved `PAD4-R3` controller, and closed by refusing
subclassing outright. The term "authority storage" denoted both the immutable
snapshot and its mutable binding container across different children, which is now
split into `authority_snapshot_*` and `authority_binding_container_*` with the
container's mutability disclosed rather than implied away. And
`authoritative_snapshot_proof()` compared an unbound refusal digest against the
digest of the canonical "no result" snapshot, which now reports as unbound. Two
further second-round findings were refuted on examination, and one was an artefact
of the candidate being regenerated while the audit was reading it.

### Material authority

The candidate binds **30** mechanically enumerated material children from one
builder registry. **20** are carried forward **byte-identically** from the
reviewed `PAD4-R3` namespace, asserted mechanically against the persisted
`PAD4-R3` JSON rather than claimed — including the sixteen that already reached
`PAD4-R3` byte-identically from `PAD4-R2`, and including
`admission_provenance_rule`, `controller_result_admission_rule`,
`trusted_process_and_isolation_boundary` and `worker_launch_contract`, whose
semantics this correction does not touch because the reviewed defect was
entirely after a successful admission. **Five** reviewed children are re-frozen
under this parent: `authoritative_scientific_execution_boundary`,
`scientific_evidence_authority_rule`, `controller_authority_context_rule`,
`proof_order_and_completeness_definition` and `science_lineage_and_safety`. The
re-frozen boundary child carries every key the reviewed `PAD4-R3` child carried,
so a reviewer can diff it key by key. **Five** children are new and own the
correction:

```text
authoritative_return_state_rule
canonical_admitted_snapshot_rule
caller_visible_copy_isolation_rule
result_digest_lifetime_binding_rule
affirmative_evidence_snapshot_rule
```

The frozen proof order is thirteen steps, and the implementation performs them in
that order:

```text
 1 receive the trusted controller authority context
 2 validate the request against the trusted authority
 3 preverify the complete bootstrap source set
 4 allocate the fresh empty bytecode-cache namespace
 5 spawn the exact worker and obtain the exact execution result
 6 validate the response protocol inside the same closed flow
 7 canonicalize the exact validated response and result
 8 verify and bind the exact result digest to those canonical bytes
 9 perform successful scientific admission inside that flow
10 store the immutable canonical admitted snapshot as authoritative truth
11 construct affirmative evidence from that immutable authoritative truth
12 return the authoritative execution
13 serve caller-facing access without exposing authority by mutable reference
```

### Executed adversarial evidence

The focused suite passes 181 tests driving real exec'd worker processes.
The mandatory return-state regressions are all present and all isolated: the
`PAD4-R3` defect reproduces as a control against the frozen `PAD4-R3` controller;
top-level result mutation, nested mapping mutation, nested sequence mutation
(`append`, `extend`, item replacement, `clear`, and leaf mutation of a nested
list-of-lists), response mutation and affirmative-evidence mutation each affect
only the caller's copy; two reads of the same accessor are equal, are not the
same object and share **no** mutable descendant; `execution.response["result"]`
and `execution.result` share no mutable descendant, which is precisely what the
reviewed defect made one object; the temporary protocol-parser mapping the closed
flow actually worked with — captured at the protocol boundary — can be mutated
and then discarded entirely with no effect; a caller's request object can be
mutated and cleared with no effect; the bound result, response and
affirmative-evidence digests reproduce from the frozen bytes; repeated reads
after repeated mutation always return the original admitted state; authority is
stable across garbage collection and across unrelated later requests; and two
sequential legitimate requests have fully independent return state in both
directions, with a third request afterwards rewriting neither. A refusal is
frozen the same way, so the freeze is not limited to the admitted branch.

Four further regressions cover the escalation classes a mutable container would
have allowed. No class member hands out the authority storage: the live class's
non-dunder members are enumerated and equal exactly the seven declared
caller-facing names. The frozen snapshot type has no mutating API: every member
of a declared mutating-member set is absent, `__setitem__` raises, and
`object.__setattr__` raises. The immutability gate refuses a mutable mapping, a
mutable sequence, a `bytearray`, a `set`, an extra field, a short field set, a
non-mapping and `None`, and a snapshot it produces still cannot construct an
authoritative execution. And a real refusal cannot be promoted to an admitted
execution: the regression reflectively recovers the closure-private store from
the returned object itself — the strongest available route, and one outside the
stated threat model — and shows that copying an admitted snapshot over the
refusal's, assigning into it and `object.__setattr__` all refuse, after which the
refusal still reports `admitted is False`, `WORKER_TIMEOUT` and no bound result
digest.

Every preserved regression still holds through the R4 flow. The four reviewed
`PAD4-R2` bypasses are each reproduced first as a **control** proving the old
bypass genuinely worked and then refused; stable pre-launch drift of each of the
four bootstrap sources never spawns the worker and leaves its marker absent; a
forged repository `.pyc` is not executed; a forged worker `.pyc` marker stays
absent; a pre-populated cache namespace refuses; a sourceless module origin
refuses; ordinary pre-request certified-source drift refuses; `0000...0000` and
`deadbeef...deadbeef` are refused by the trusted context; a tampered installed
`alembic/__init__.py` with unchanged `RECORD` refuses with its marker absent,
serialized and restored under `finally`; and parent mutation of `_flow`
constants, `sys.modules`, `builtins`, a parent class body and a package
re-export all leave the worker result unaffected.

### Preserved authority and current production

The worker package is unchanged: the four-file bootstrap source set is still
`1811e04d...ead411`, recomputed file by file against the repository tree, and the
frozen worker protocol authority ticket is still `POSTP1-001V2A-PAD4-R2`. The
116-module manifest keeps its `PRE_I2_CONFORMANCE_FIXTURE_AND_PROVENANCE` role at
`674b006a...3aadbb8` and is still not production authority; the candidate worker
universe is 120 modules at `7ffbf157...a44e8e`, unchanged because the R4
controller is parent-side and outside the worker-visible universe. The reviewed
third-party registry is unchanged at `23e4f1d8...6298a6`, and the canonical
rejections the reused protocol keeps enforcing are named by the exact reason
identifiers `protocol_r1` and `protocol_r2` raise, with the one
request-transport-only entry scope-qualified rather than implying a response-side
rejection that does not exist. Repair A's `-I -S -B -X
pycache_prefix=<fresh empty unique namespace>` launch, Repair B's frozen source
authority, Repair C's trusted controller authority context and three-way
agreement — now guaranteed through the lifetime of the returned authority, not
only through admission — and Repair D's third-party semantic and
installed-content authority are all preserved. The compiled root-binding witness,
the root-cell prohibition, the closed AST store-use grammar, the exact
eleven-owner census and graph and the direct dependency-body requirement are
preserved and freshly parent-bound. No ETF calendar production code was
modified: `etf_publication_calendar.py`, the calendar science, the
`CalendarEvidenceStore` production implementation, the `common_etf_session_status`
generator capture, the wrapper guards and the five direct dependency bodies are
unchanged and remain I2 work, so full conformance is `NO` and the implementation
stays blocked. Trusted persistence `02f96203...1a12772` is closed, certified,
unchanged and not re-reviewed. Calendar science, PIT semantics, flow formulas,
early-close rules, revision semantics, Stage-B metrics, strategy thresholds, risk
logic, stop logic, the failed lineage, BTC-019 and Epic T are unchanged. No
observation was collected and no real Stage-B evaluation ran.

### Failed lineage

`PAD4-R3` remains **FAILED / NON-CERTIFIED / UNUSED / IMMUTABLE / ZERO
OBSERVATIONS**. Its namespace was not overwritten and not mutated: the focused R4
suite restores the persisted `PAD4-R3` namespace and asserts it still reproduces
`1fd9a2f9...d8bad0` with its 25 material children. The complete failed lineage is
unchanged:

```text
PAD4     cc1b325a656f5b0be046d46700a4fcb9ad7ad94bf9b3440acac164677b809e78
PAD4-R1  3415765f63a902e415e039ea71892087274541c1e8976a46d41c8f4afde37ebc
PAD4-R2  68e6bd074a027900b2f3dde3da0a31b6d1cb2f1b9fc6c563e9b45bdc70e52561
PAD4-R3  1fd9a2f9d5e5318505a6c48241f243b358261c100f67c4bc5b2c43ac9bd8bad0
```

### Determinism and validation

The R4 parent reproduces byte-identically under a fresh process, a reversed child
registry order, `PYTHONHASHSEED` `0`, `1` and `8675309`, an alternate working
directory and a fresh output directory, and every file written to that fresh
directory is byte-identical to the frozen namespace. No canonical byte depends on
object identity, a memory address, dict insertion accident, a temporary
filesystem path, the process identifier or `WeakKeyDictionary` identity. The
return-state audit records only names, scopes, types, counts and fixed probe
outcomes; it records the *names* of every returning class member but the return
mechanism of only the declared caller-facing material, so editing a diagnostic
cannot move a child hash while adding an undeclared member still does. The launch
census keys each inherited-helper row on the resolved callable and its qualified
name rather than on the module attribute pointing at it, so a diagnostic
re-export cannot move the parent hash either, which a regression asserts
directly.

Validation used CPython 3.12.14 and `cryptography 50.0.1` under `.venv312`, the
only 3.12.14 environment carrying the five exact reviewed distributions. The
focused `POSTP1-001V2A-PAD4-R4` suite is **181 passed**. The combined
PAD4-R4/PAD4-R3/PAD4-R2/PAD4-R1/PAD4/PAD3/PAD2/PAD1-R1/PAD1 proof-architecture
suite is **1009 passed**. The wider calendar, ETF, flow,
trusted-persistence, corpus and prospective regression over all 20
`etf`/`calendar`/`flow`/`trusted`/`corpus`/`prospective` test modules is
**1821 passed** with 3 explained skips against
1824 collected. The full repository suite was **NOT RUN**: no
production behaviour outside the new pre-data controller changed, no wider
regression failed, and no concrete review risk justified it, so the historical
5,202-passed / 3-skipped baseline remains current. `python -m compileall
btc_predictor etf_calendar_worker` and `git diff --check` both passed.

The implementation-time classification was
`ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1_R4_READY_FOR_FINAL_XHIGH_REVIEW`;
the completed review outcome below supersedes it.

R4 is **NOT certified**. It is a frozen pre-data candidate that failed its own
independent exact-hash final xHigh proof-architecture review,
`POSTP1-002V2A-PAD4-R4`. `POSTP1-001V2A-I2`, `POSTP1-001V2R1`, `POSTP1-003R3`
and `POSTP1-004` remain **BLOCKED**, prospective collection remains **NOT
AUTHORIZED**, observations remain **0**, calendar certification remains **NO**,
BTC-019 remains untouched with its sealed sample unopened, and Epic T is
unchanged.

### POSTP1-002V2A-PAD4-R4 review outcome

The independent exact-hash final xHigh proof-architecture review is
**COMPLETE / FAIL — AUTHORITATIVE EXECUTION CONSTRUCTION BOUNDARY INVALID**.
Execution classification is
`ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1_R4_REQUIRES_FIX`.

The exact P0 invariant is:

```text
A DISTINCT CALLER-CREATED OBJECT CAN RESOLVE AND PRESENT ANOTHER EXECUTION'S
ADMITTED AUTHORITY.
```

The closure-private authority binding uses an equality-keyed
`WeakKeyDictionary`. A distinct caller-defined object can reuse the public
property and method descriptors from `AuthoritativeScientificExecution` while
supplying equality and hash behaviour matching a legitimate admitted
execution. The equality-keyed lookup then resolves that forged receiver to the
legitimate execution's `FrozenAuthoritySnapshot`, allowing the distinct object
to present `admitted = true`, the legitimate result, affirmative scientific
evidence and the legitimate authoritative snapshot proof. The reproduced
object is **not** an `AuthoritativeScientificExecution` instance and is **not**
a subclass. The review used no closure-cell recovery, weakref callback access,
module mutation or private API. This is a normal construction/receiver-identity
boundary failure, not an exotic same-process hostile-runtime finding.

The root cause is that `WeakKeyDictionary` key resolution uses object equality
and hash semantics instead of requiring the exact controller-owned execution
identity, while the authority-bearing property and method descriptors do not
independently verify that their receiver is the exact canonical execution
object owning the snapshot. Regression coverage incorrectly assumed that
refusing subclasses was sufficient; an unrelated caller-defined class can
reuse the descriptors directly.

This is a **BOUNDED R4 CONSTRUCTION / AUTHORITY-BINDING DEFECT**. The review
does not presently indicate a new proof-architecture decision, and it does not
presently evidence failure in the immutable canonical snapshot representation,
caller-visible return-state isolation, result-digest lifetime binding,
affirmative-evidence snapshot binding, bootstrap pre-execution binding,
fresh-exec process isolation, Repairs A, B, C through the canonical
returned-authority lifetime, or D, the worker protocol, worker source authority,
third-party installed-content authority, compiled root witness, closed store
grammar, eleven-owner graph or direct dependency-body rule. The immutable
canonical snapshot mechanism itself did **not** fail.

The independently reviewed return-state results are:

| Property | Review result |
| --- | --- |
| Authority storage is a `FrozenAuthoritySnapshot` tuple-like immutable representation | YES |
| Authority-bearing mutable containers exist inside the snapshot | NO |
| Canonical response bytes | PASS |
| Canonical result bytes | PASS |
| Canonical affirmative-evidence bytes | PASS |
| Result, response and evidence digests reproduce their frozen bytes | YES |
| Top-level result mutation | ISOLATED |
| Nested mapping mutation | ISOLATED |
| Nested sequence mutation | ISOLATED |
| Response mutation | ISOLATED |
| Evidence mutation | ISOLATED |
| Cross-accessor aliasing | ABSENT |
| Temporary parser-state alias | ABSENT |
| Subsequent reads after mutation | ORIGINAL ADMITTED STATE |

The preserved PAD4-R3 mutable-return-state defect was independently reproduced
as the control. Construction results are deliberately distinguished:

| Construction / exposure probe | Review result |
| --- | --- |
| Direct construction | REFUSED |
| `__new__` construction | REFUSED |
| Unsupported subclass | REFUSED |
| Distinct equal-looking unrelated caller object | INCORRECTLY ACCEPTED / P0 |
| Live mutable snapshot exposed by a supported accessor | NO |

The exact gap is that receiver identity is not enforced for unrelated
descriptor reuse combined with equality-keyed authority lookup; the
construction boundary is not otherwise summarized as wholly invalid. The
review also reproduced one supported authority-bearing flow, no separately
reintroduced admission surface, no separately reintroduced evidence-escalation
surface, and no route by which failed PAD4-R2/R3 evidence becomes R4 authority.
The failure does not reopen the old R2 generic-admission architecture.

Bootstrap authority remains 4/4 members at
`1811e04dac7a033de2c8e6620bf7d5aa227b94eebdf419657ecccf4d3fead411`;
stable bootstrap-drift regressions pass and the worker package is unchanged.
Source authority remains the 116-module PRE-I2 fixture at
`674b006ae66b8aace3458cb870f898ecad33e1f23833436954d36749b3aadbb8`
and the 120-module worker candidate at
`7ffbf15792d33e0cd387eb995d8d733c1fa1b98b2859153957c670f796a44e8e`;
there is no runtime live-authority derivation. Repairs A, B, C through the
canonical returned-authority lifetime, and D pass. The third-party registry
remains `23e4f1d89a503b43fc39ee0ae3516b742f6db72028224d78a9181be6726298a6`
with 5/5 reviewed distributions and 2,858 installed-content hashed rows. The
compiled root witness, root-cell prohibition, closed grammar, 11/11 owner
census, owner graph and direct-body rule all pass or remain preserved. No I2
production work is authorized.

The expected and independently recomputed R4 parent are both
`ae25c2468972725a0ebd2f7742a532f3ec616c2e2cc8e94d93b3de46f86e65bc`.
All 30/30 material children reproduce and are parent-bound, 20/30 are the
claimed byte-identical R3 children, and a fresh rebuilt namespace is 32/32 files
byte-identical. Parent determinism passes under `PYTHONHASHSEED` 0, 1 and
8675309, reversed child order, alternate working directory and fresh
process/output. All eleven representative material mutations moved both their
owning child and the parent hashes.

Independent validation used CPython 3.12.14 and `cryptography 50.0.1`. The
focused PAD4-R4 suite passed **181 tests in 388.31s**; the combined PAD1 through
PAD4-R4 proof-architecture suite passed **1,009 tests in 1,272.38s**; and the
wider 20-module regression passed **1,821 tests with 3 explained skips in
1,730.30s**. The full repository suite was **NOT RUN**. `python -m compileall
btc_predictor etf_calendar_worker` and `git diff --check` passed, and the
worktree after review was clean. The historical full-suite result is not
extrapolated into this review.

The R4 candidate at `ae25c246...6e65bc` is now **FAILED / NON-CERTIFIED /
UNUSED / IMMUTABLE / ZERO OBSERVATIONS**. Its frozen namespace is unchanged.
The complete failed lineage remains:

```text
PAD4     cc1b325a656f5b0be046d46700a4fcb9ad7ad94bf9b3440acac164677b809e78
PAD4-R1  3415765f63a902e415e039ea71892087274541c1e8976a46d41c8f4afde37ebc
PAD4-R2  68e6bd074a027900b2f3dde3da0a31b6d1cb2f1b9fc6c563e9b45bdc70e52561
PAD4-R3  1fd9a2f9d5e5318505a6c48241f243b358261c100f67c4bc5b2c43ac9bd8bad0
PAD4-R4  ae25c2468972725a0ebd2f7742a532f3ec616c2e2cc8e94d93b3de46f86e65bc
```

All five failed candidates remain non-certified, unused, immutable and at zero
observations. Trusted persistence
`02f96203bf4ff21a5603161c54db2e5325f81deacfb0af5caa1478c2f1a12772`
remains **CLOSED / CERTIFIED / UNCHANGED**.

No `POSTP1-001V2A-PAD4-R5` or replacement implementation ticket is created by
this review record. **No implementation ticket is dependency-satisfied by this
failure.** The next required action is a governance / architecture decision on
the bounded R4 construction-identity defect before any successor implementation
ticket is authorized; repository authority assigns no identifier to that
decision. At governance level, a future correction must make authority lookup
identity-safe or require every authority-bearing descriptor/accessor to verify
the exact canonical controller-owned execution identity before resolving
authoritative state. Future regression coverage must include non-subclass
descriptor reuse by an unrelated caller-defined class combined with equal/hash-
equivalent receiver behaviour. No implementation detail beyond those semantic
requirements is prescribed here.

Unless a new concrete defect is found, that future decision must preserve the
immutable canonical snapshots, caller-visible copy isolation, result/response/
evidence digest binding, one supported authority-bearing flow, bootstrap
pre-execution binding, fresh-exec isolation, Repairs A/B/C/D, worker protocol,
compiled root witness, closed store grammar, eleven-owner graph and direct-body
rule. It must not reopen same-process runtime-object attestation, bootstrap or
bytecode architecture, third-party authority architecture or calendar science.

Observations remain **0** and no real Stage-B evaluation ran. Calendar
certification remains **NO**. `POSTP1-001V2A-I2`, `POSTP1-001V2R1`,
`POSTP1-003R3` and `POSTP1-004` remain **BLOCKED**; prospective collection is
**NOT AUTHORIZED**; BTC-019 is untouched with its sealed sample unopened; and
Epic T is unchanged. This review record is documentation-only: it makes no
review fix, production-code change or frozen proof-namespace change.

## PAD4-R4 construction-identity governance decision — `DECIDE_ETF_CALENDAR_AUTHORITATIVE_EXECUTION_IDENTITY_BINDING_CORRECTION_V1`

**Type:** governance / architecture decision only. It freezes no proof
namespace, changes no production code and carries no repository ticket
identifier of its own: `POSTP1-002V2A-PAD4-R4` assigns none, and this record
does not invent one.
**Decision model:** GPT-5.6 Sol — Extra High (xHigh)
**Input:** `POSTP1-002V2A-PAD4-R4`,
`COMPLETE / FAIL — AUTHORITATIVE EXECUTION CONSTRUCTION BOUNDARY INVALID`
**Reviewed failed candidate:** `ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1` at
`ae25c2468972725a0ebd2f7742a532f3ec616c2e2cc8e94d93b3de46f86e65bc`, 30 material
children, **FAILED / NON-CERTIFIED / UNUSED / IMMUTABLE / ZERO OBSERVATIONS**
**Decision:** **BOUNDED PAD4 SUCCESSOR IS JUSTIFIED**
**Authorized successor:** `POSTP1-001V2A-PAD4-R5` — and nothing else

### The governance question

Can the existing PAD4 architecture be closed by making authoritative execution
binding exact-identity-safe, without reopening any previously closed boundary?

The answer is **yes**, and the reasons are structural rather than optimistic.

### Architecture assessment

| Question | Answer |
| --- | --- |
| Immutable canonical snapshot mechanism remains valid | YES |
| Caller-visible copy isolation remains valid | YES |
| One closed authority-bearing flow remains valid | YES |
| Bootstrap / Repair A / B / C / D remain valid | YES |
| Defect is exact-identity-local | YES |
| Identity-safe binding closes it without architecture redesign | YES |

The defect is confined by five structural facts, each checked against the
module rather than assumed. All eight authority-bearing reads funnel through
one closure-local function, `_frozen`. The binding container has exactly one
subscript read and exactly one capability-gated write, and
`DECLARED_AUTHORITY_STORAGE_REFERENCES` is enforced by exact list equality, so
no undeclared fourth reference can exist silently. `_frozen(execution: Any)`
performs no `isinstance`, no exact-type comparison and no identity comparison
before `_material[execution]`: the defect is a **missing predicate**, not a
broken mechanism. The class defines neither `__eq__` nor `__hash__`, so genuine
instances already carry `object`'s identity semantics, and the snapshot type,
the immutability gate and the capability-gated write are all sound. Finally,
the premise that sank the candidate — the `__init_subclass__` docstring claim
that "an unrelated class can spoof equality just as easily but has no accessor
to expose the snapshot through" — is load-bearing nowhere else: no contract,
audit, digest or child artifact derives from it.

A cross-boundary sweep over all sixteen preserved inputs found **zero**
concrete contradictions, and over the nine must-not-reopen failure families
found **zero** reopened. The two highest-risk inputs resolve on verified
mechanism rather than assurance. Caller-visible copy isolation survives because
freshness is enforced syntactically, from each accessor's own `ast.Return` at
scope depth three, while an identity gate sits one level up inside `_frozen`,
leaving every accessor return expression unchanged. The closed store grammar,
compiled root witness, eleven-owner graph and direct dependency-body rule
cannot be violated at all, because they audit a different module:
`CALENDAR_SOURCE` resolves to `etf_publication_calendar.py`, and the single
grammar call this lineage makes is fed that calendar source, not the
controller's own.

### Correction class A — exact receiver validation: SUPPORTING DEFENCE

Requiring every authority-bearing descriptor to prove its receiver is of the
exact canonical execution class **blocks the reproduced route**, and it removes
the falsified premise's load. It is **not sufficient as the boundary**, for
three reasons.

It is a type assertion, not an authority assertion: it narrows *who may ask*
the store and leaves *how the store decides* equality-keyed, satisfying neither
disjunct of the mandated direction. Exact class is strictly weaker than exact
instance — `__new__` bypass, `object.__new__`, `copy.copy` and `copy.deepcopy`
all yield objects for which the class predicate is true, after which refusal
rests **solely** on `object.__eq__` identity semantics that the class never
asserts and no audit enforces. That residual is invisible to the existing
audits: the live-surface enumeration filters every dunder, and the incidental
AST check that would catch a `def __eq__` is silenced by one line in
`DECLARED_NON_MATERIAL_MEMBERS` — a hatch with an existing precedent — while
the assignment form `__eq__ = _fn` is invisible to both. An ordinary
value-semantics refactor, the most natural thing a maintainer adds to a
result-like object, would therefore silently reopen the full P0 with no hostile
code at all, from inside the *ordinary project-owned caller code* tier.

Spelling is load-bearing and the obvious spelling is exploitable.
`isinstance(receiver, Cls)` does **not** block the reproduced route: CPython
falls back to reading `receiver.__class__`, so an ordinary caller class with a
`__class__` property returning the canonical class, plus spoofed `__eq__` and
`__hash__`, passes it and reproduces the P0 verbatim. `receiver.__class__ is
Cls` fails the same way. Only `type(receiver) is <the canonical class>`, a
type-slot pointer read, resists.

### Correction class B — identity-safe authority registry: REQUIRED

A weak reference is **not** identity-keyed, and this is the decisive finding.
`WeakKeyDictionary.__getitem__` is literally `return self.data[ref(key)]`;
`weakref.ref` hashes by referent and compares by **referent equality** while
both referents are alive. A hand-rolled `weakref.ref`-keyed dict is therefore a
**null correction** — it reproduces the identical defect. Two further CPython
semantics constrain the design: a ref's hash is memoised at first use and
raises `TypeError` if first taken after the referent dies, and refs are
interned without a callback but not with one, so ref-object identity is not a
stable primitive either.

Identity is available only through the `is` comparison and `id()`, neither of
which has an overridable protocol. No mapping keyed on the receiver can supply
identity semantics, because `dict.__getitem__` unconditionally dispatches to
the key type's `__hash__` and `__eq__`, both attacker-owned for a foreign
receiver. **The identity gate therefore cannot live in the container; it must
be an explicit `is` comparison performed after retrieval.** This yields a
sharper requirement than "use identity": no receiver-controlled code may
execute anywhere in the authority path.

Bare `id()` keying is strictly worse than the reviewed defect. After a dead
execution is collected its address can be reused by an unrelated object, which
would then resolve the dead execution's authority — needing no equality spoof,
no descriptor reuse and no knowledge of the canonical class, only allocation
pressure a caller can grind deterministically. What closes it is a stored live
witness dereferenced and compared with `is`, which demotes `id()` from a key to
a non-authoritative bucket index.

An identity-safe registry is therefore **REQUIRED**. The only alternatives are
per-accessor receiver validation, which needs the identical machinery
replicated at eight sites instead of one and strictly enlarges the proof
surface, or a redesign of the public class surface, which is out of bounds.

### Selected semantic boundary

Identity-safe snapshot lookup is the **single load-bearing boundary**. Exact
canonical receiver-type validation is **also required**, but is declared
**non-load-bearing defence in depth** with its spelling pinned — it secures no
invariant on its own. This is the honest answer to the dual-protection
question: both are mandated, only one is the boundary, and the proof surface
stays simple because both live at the one chokepoint.

Frozen at governance level:

```text
FOR ORDINARY PROJECT-OWNED CALLER CODE AND CALLER-DEFINED ORDINARY PYTHON
OBJECTS — NO CLOSURE-CELL RECOVERY, NO PRIVATE-NAME REFLECTION, NO MODULE
MUTATION — ONLY THE EXACT CONTROLLER-OWNED AUTHORITATIVE EXECUTION IDENTITY MAY
RESOLVE THE FROZEN ADMITTED AUTHORITY BOUND TO THAT EXECUTION.
```

Equivalently, within that domain:

```text
equality is never authority
hash equivalence is never authority
descriptor reuse is never authority
subclassing is never authority
caller construction is never authority

exact controller-owned object identity is required
```

The domain clause is deliberate and is part of the frozen text, not an attached
note. An unqualified universal would be **false** and would be exactly the
silent threat-model expansion this architecture forbids: the module publishes
`AUTHORITY_STORAGE_NAME = "_material"` with no `__all__`, and the existing test
suite already walks `execution.__init__.__func__.__closure__` to recover the
binding container and asserts that it is mutable. That same traversal reaches
any successor registry, and the same cells still yield the construction
capability. R4 failed because a stated-but-false premise sat in the record
while the audit passed anyway; an unqualified successor invariant would repeat
that failure one level up, in the governance record itself.

Because the mechanically decidable predicate is narrower than the phrase
"controller-owned" suggests, the operative form the implementation must satisfy
is: *the frozen admitted authority resolves only for a receiver that IS, by
Python `is`, the exact object passed to the single capability-gated bind, and
only while that object is alive.*

### What this decision does not claim

The reviewed P0 has two halves, and this decision closes one of them.

- **P0-a, unearned resolution** — a caller-created object that does **not** hold
  a legitimate execution resolves that execution's authority. **R5 closes this.**
  It is the reproduced defect.
- **P0-b, relay** — a caller-created object that **does** hold a legitimate
  execution re-presents that execution's authority by delegating to it. **No
  identity gate can close this**, because resolution happens through the genuine
  receiver. It is recorded here as a **named, explicitly open residual**, not as
  closed and not as a non-defect. Deciding what it would take to close it means
  stating what authority is and who verifies it, which is an architecture
  decision this task is forbidden to invent.

Also explicitly **unchanged and not addressed**, so nothing is silently
inherited as fixed: reflective recovery of the binding registry and of the
construction capability through `__init__.__closure__`, both already declared
in the R4 children and both outside the stated threat model; the shape-not-
provenance limit of the immutability gate together with the publicly
constructible snapshot type; concurrency, which is neither supported nor tested
— there is no threading, asyncio or lock anywhere in the controller and the
worker launch is a blocking `subprocess.run`; and pickle safety, which is an
incidental artifact of a deleted factory name rather than a designed defence.

### Why a bounded successor rather than a new proof architecture

The strongest argument for a new architecture is that R2, R3 and R4 are one
family — a caller-created object acquiring or carrying authority, at fabricate,
then mutate, then impersonate, each found with ordinary public-name Python and
each classified bounded. That pattern is real and is recorded here as a
governance fact rather than dismissed.

It does not carry the decision. Each correction closed its predecessor's defect
and was independently reproduced as having done so: R3 closed R2's admission
bypass, and R4's immutable canonical snapshot and caller-visible copy isolation
both **passed** independent review. The sequence converges rather than
diverges. No preserved input breaks, no closed family reopens, the proof
reproduction apparatus is untouched, and the correction requires no change to
any declared member list, storage-reference declaration or accessor return
expression. Repository authority itself already reached this classification:
the completed review records a **BOUNDED R4 CONSTRUCTION / AUTHORITY-BINDING
DEFECT** and states that a new proof-architecture decision is not presently
indicated. Nothing uncovered here contradicts that record.

**Pre-committed escalation rule.** If `POSTP1-002V2A-PAD4-R5` fails anywhere in
this same family — a caller-created object acquiring or carrying scientific
authority — escalation to a new proof-architecture decision is **automatic, not
discretionary**. This rule is frozen now, before the successor is attempted, so
that the judgement cannot be made after the fact.

## POSTP1-001V2A-PAD4-R5 — `BIND_AUTHORITATIVE_EXECUTION_TO_EXACT_IDENTITY_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH FINAL xHIGH PROOF-ARCHITECTURE REVIEW`
**Authorized by:** the PAD4-R4 construction-identity governance decision above
**Dependency:** `POSTP1-002V2A-PAD4-R4`,
`COMPLETE / FAIL — AUTHORITATIVE EXECUTION CONSTRUCTION BOUNDARY INVALID`
**Implementation model:** GPT-5.6 Sol — Extra High (xHigh)
**Bounded defect scope:** exact execution identity binding, authority registry
semantics, receiver validation, construction-boundary audit completeness,
missing regression coverage, and material-child consistency for those rules
**Required review:** `POSTP1-002V2A-PAD4-R5`, independent exact-hash final xHigh
proof-architecture review
**Implementation commit:** `2d41fb13a411cd8a2a40efe2339b921116201d01`
**Frozen candidate:** `ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1` at
`b4168dc9c757f3cdbdeed48e9a91cc35eb921728adb5d38d0d5b76fd2ef861c7`, with
34 mechanically enumerated parent-bound material children, 22 byte-identical
to reviewed PAD4-R4 children

The bounded invariant is the domain-scoped one frozen in the governance
decision above. Its mechanically decidable operative form is:

```text
THE FROZEN ADMITTED AUTHORITY RESOLVES ONLY FOR A RECEIVER THAT IS, BY PYTHON
`is`, THE EXACT OBJECT PASSED TO THE SINGLE CAPABILITY-GATED BIND, AND ONLY
WHILE THAT OBJECT IS ALIVE.
```

### Scope

R5 is limited to exact execution identity binding, authority registry
semantics, receiver validation, construction-boundary audit completeness, the
missing regression coverage and material-child consistency for those rules. It
must not carry unrelated cleanup or refactoring.

**Cost is not three edits.** `PAD4-R4` is immutable, and this lineage freezes
generationally: R5 is a **new controller module** that re-authors the authority
boundary, records the failed R4 digest, extends the failed-architecture and
failed-lineage-controller tuples with R4's digest and relative path, and
re-runs the child-artifact and parent-determinism proof apparatus into a **new
frozen namespace**. The R4 namespace is not overwritten and not mutated.

### Required semantic properties

The governance decision specifies semantics, not code. A candidate must satisfy
all of the following.

1. **Identity, not equality.** Lookup succeeds if and only if the receiver *is*
   the exact object bound at the single capability-gated write. `x ==
   canonical` must be irrelevant; only `x is canonical` may satisfy the binding.
2. **No receiver-controlled code in the authority path.** Nothing the receiver's
   type controls — `__hash__`, `__eq__`, `__class__`, `getattr`, `bool`, `repr`
   — may execute anywhere in the lookup. The permitted primitives are `id()`,
   `is`, and a type-slot read.
3. **The container is never keyed on the receiver.** Any receiver-keyed mapping
   reintroduces the defect by construction.
4. **One fetch, then identity.** Exactly one fetch into a local, then the `is`
   comparison against the live witness. No second index between the liveness
   check and the identity check.
5. **`receiver is None` is rejected explicitly**, so a dead witness's `None` can
   never match.
6. **Liveness without retention.** The registry must not keep executions alive,
   and must not lose a binding while its execution is alive.
7. **Identifier reuse cannot rebind old authority.** If an identifier is used as
   a bucket index it is non-authoritative; a live witness compared with `is`
   must be what decides.
8. **Cleanup is conditional and cannot lose live authority.** A cleanup path
   must delete only the entry it was created for, so that ordering can never
   remove a newer live execution's entry. Correctness must not depend on
   deallocation ordering.
9. **Sequential requests are independent**, in both directions, with a third
   request afterwards rewriting neither.
10. **Uniform refusal.** Every refusal mode raises the one construction error,
    so refusal is not an occupancy oracle.
11. **Receiver-type validation is required, pinned and declared.** The spelling
    must be `type(receiver) is <the canonical class>`. `isinstance(receiver,
    ...)` and `receiver.__class__ is ...` are **forbidden**: an ordinary caller
    class defeats both with a `__class__` property. The ticket must record that
    this gate is non-load-bearing defence in depth.
12. **One chokepoint.** The gate belongs inside the single closure-local reader
    that all authority reads already funnel through — as a **guard, not a
    cache**; a memoised lookup would break caller-visible copy isolation, which
    is the only route by which this correction could contradict a preserved
    input. Per-accessor placement is refused: it inherits hand-maintained-list
    fragility and would omit `__repr__`, which reads the snapshot while being
    declared non-material.

### Reject-on-sight designs

Named so a candidate cannot be certified on a null correction:

- a hand-rolled `weakref.ref`-keyed dict — `weakref.ref` hashes by referent and
  compares by referent equality, so this is the same defect;
- bare `id()` keying with no live-witness identity check — strictly worse than
  the reviewed defect, because address reuse after collection resolves a dead
  execution's authority with no spoofing at all;
- keeping the equality-keyed container with a post-hoc `is` check — a
  transitional shim only, never the final design, because receiver-controlled
  `__hash__`/`__eq__` still run in the authority path and can raise, re-enter or
  stall;
- storing the snapshot in a `__slots__` entry — it creates a directly readable
  and writable authority surface and trips the live-member audit.

### Proof obligations

| Case | Required outcome |
| --- | --- |
| Real controller-owned execution | AUTHORITY AVAILABLE |
| Distinct equal/hash-equivalent unrelated object | REFUSED |
| Descriptor reuse on an unrelated class | REFUSED |
| Unbound property `fget` reuse | REFUSED |
| Unbound snapshot-proof method reuse | REFUSED |
| Foreign receiver with a spoofed `__class__` property | REFUSED |
| `__repr__` on a foreign receiver | REFUSED |
| Direct construction | REFUSED |
| `__new__` construction | REFUSED |
| Unsupported subclass | REFUSED |
| Distinct exact-class non-owned object | REFUSED |
| Object-identifier reuse after collection | CANNOT REBIND OLD AUTHORITY |
| Sequential legitimate requests | INDEPENDENT |
| Concurrent requests, if supported | INDEPENDENT |
| Dead execution cleanup | SAFE |

The exact-owner positive control must continue to work normally: `admitted`,
`result`, `response`, `scientific_evidence` and `authoritative_snapshot_proof()`
must all keep representing the admitted immutable snapshot. **The fix must not
disable legitimate authority access.**

### Mandatory evidence-apparatus repairs

These are release-critical because the R4 apparatus is currently blind to this
entire defect class.

- The audit emits `authority_storage_binding_is_resolved_by_equality_not
  identity` as a **hardcoded literal**, two lines below a probe-derived sibling:
  the audit states the defect as a fact and passes anyway. R5 must invert it
  into a **behaviourally computed** claim.
- No receiver-identity or descriptor-reuse probe exists anywhere. The
  construction probes hold only subclass, direct construction, forged capability
  and three `__new__` bypass entries. Each row of the proof-obligation table
  above must become a named probe.
- The existing unrelated-spoof regression asserts only `not hasattr(spoof,
  name)` against a spoof that **never reuses a descriptor**, and its comment
  restates the falsified premise. It passes today, passes after the correction,
  and passes in the presence of the P0. It must be replaced, not extended.
- There is **no checked-in reproducer**: the unbound-descriptor call form
  appears zero times in both the controller and its suite. R5 must land a
  regression that **fails against the preserved R4 controller and passes against
  R5**, driven as a control exactly as R4 drove the R3 defect.
- The falsified `__init_subclass__` docstring premise must be **rewritten**, and
  its replacement must assert only what a probe computes. Subclass refusal is
  retained as defence in depth.
- Audit completeness must be established against the **actual live
  authority-bearing surface** — all authority-bearing properties and methods,
  all internal snapshot lookup sites, all execution construction sites and all
  receiver validation gates — and must not be inferred from a hand-maintained
  allow-list. The current live-surface enumeration filters every dunder, so
  `__eq__`/`__hash__` introduced by **assignment** are invisible to it; R5 must
  close that blindness and assert that both remain `object`'s.

### Entry obligation

Every dynamic claim underpinning this decision — weak-reference equality and
hash-after-death behaviour, reference interning, resolution of a spoofed
receiver, identifier reuse after collection, cleanup ordering, and whether the
proposed gate spelling is defeated by a `__class__`-property receiver — was
established by static CPython reasoning and by stdlib probes taken **off the
frozen proof interpreter**. R5 must **re-confirm them under an exclusive
`.venv312` CPython 3.12.14 run** before relying on them. Concurrent use of that
environment is known to produce spurious proof-architecture failures.

### Material contracts

Contracts materially equivalent to the following, all parent-bound. Exact
decomposition may differ.

```text
authoritative_execution_identity_rule
identity_safe_snapshot_binding_rule
authority_receiver_validation_rule
construction_identity_audit_rule
```

### Preservation

Byte-identical carry-forward wherever semantics did not change. At minimum the
reviewed R4 semantics for the immutable snapshot, caller-visible copy
isolation, digest lifetime binding, bootstrap authority, source authority,
third-party authority, process isolation, the worker protocol and static
calendar authority are preserved. R5 must not replace or weaken the frozen
snapshot type, the canonical response, result and evidence bytes, the fresh
detached decoded accessors or digest reproduction from frozen bytes: that
correction **passed** independent review.

R5 must not reopen the R2 generic outcome-to-admission composition, the R3
caller-mutable returned authority, same-process runtime-object closure
attestation, the worker bootstrap architecture, the fresh pycache architecture,
the bytecode/source binding architecture, third-party RECORD/content authority,
the worker protocol or calendar science. The receiver gate must be a
type/identity **comparison** and must not drift into inspecting closure
contents at read time.

### Implementation notes

R5 is generational: the new controller is
`btc_predictor/research/etf_calendar_isolated_scientific_worker_r5.py`, its
focused suite is
`btc_predictor/tests/test_etf_calendar_isolated_scientific_worker_r5.py`, and
its separate frozen namespace is
`prospective_evidence/etf_calendar_isolated_scientific_worker_v1_r5/`. The R4
controller and namespace remain untouched and reproduce at
`ae25c246...6e65bc`.

The closure-owned authority registry is a `dict[int, entry]`. The integer is
only `id(receiver)` used as a non-authoritative bucket; each entry contains a
weak execution witness and the reviewed immutable `FrozenAuthoritySnapshot`.
The one reader explicitly rejects `None`, requires
`type(receiver) is AuthoritativeScientificExecution`, performs exactly one
registry fetch, resolves the weak witness, and returns the snapshot only when
`live_witness is receiver`. The receiver is not a mapping key, a weak reference
is not a mapping key, equality and hash equivalence are irrelevant, and no
receiver-controlled `__hash__`, `__eq__`, `__class__`, `__getattr__`, `__bool__`
or `__repr__` executes. The exact-type guard is defence in depth; the live
identity comparison is the load-bearing predicate. There is no lookup cache.

The one capability-gated bind validates the immutable snapshot before inserting
one entry. The execution witness remains weak. Its callback deletes the bucket
only when the current value `is` the exact entry for which that callback was
created, so stale cleanup cannot remove a newer entry. Deterministic collision,
dead-witness and identifier-reuse probes establish that the bucket identifier
never becomes authority and that other live executions retain their bindings.
Concurrency remains `NOT SUPPORTED / OUTSIDE CURRENT CONTRACT`.

The live-surface audit mechanically discovers eight authority-bearing members:
`__repr__`, the six properties `admitted`, `failure_reason`, `request_digest`,
`response`, `result`, `scientific_evidence`, and
`authoritative_snapshot_proof`. Every one reaches the sole reader; the audit
finds one reader, one registry fetch, one capability-gated bind and one registry
insertion. It also verifies that `__eq__` and `__hash__` remain `object`'s,
computes identity safety behaviourally, and refuses descriptor reuse, a spoofed
`__class__`, explosive receiver hooks, an exact-class unowned object, dead and
different witnesses, direct construction, `__new__` construction and
subclassing. The formerly hardcoded R4 equality-binding claim is now derived
from that audit. The direct worker-launch census surveys 127 paths and retains
exactly one closure-owned production scientific-authority launch site and zero
inside the 120-module certified worker universe.

The release-critical checked-in control drives the preserved R4 controller with
an unrelated, non-subclass receiver that reuses the real authority-bearing
descriptors and is equal/hash-equivalent to a legitimate execution: R4
incorrectly resolves the legitimate snapshot, while the same receiver is
uniformly refused by R5 without invoking its equality or hash methods. Unbound
property getters, the unbound snapshot-proof method and foreign `__repr__` are
also refused; the exact controller-owned execution continues to resolve all of
its own authority.

The frozen parent is `b4168dc9...61c7`. All 34/34 children reproduce and are
parent-bound; 22 children are byte-identical to R4. A fresh namespace is 36/36
files byte-identical. Parent determinism passes under `PYTHONHASHSEED` 0, 1 and
8675309, reversed child order, alternate cwd and fresh process/output. The
required identity-rule mutations move their owning child and the parent. The
exclusive `.venv312` CPython 3.12.14 entry probes reconfirm
`WeakKeyDictionary` and `weakref.ref` equality semantics, weak-witness liveness
and cleanup, built-in `type()` behavior for a spoofed `__class__`, and the R4
descriptor-reuse P0.

Validation is **201 passed** focused, **1,210 passed** combined through all ten
PAD generations, and **2,022 passed with 3 explained skips** across the wider
21-module calendar/ETF/flow/trusted/corpus/prospective regression. `python -m
compileall btc_predictor etf_calendar_worker` and `git diff --check` pass. The
full repository suite was not run because no production code changed, the wider
regression passed and no new cross-boundary defect appeared.

Bootstrap authority remains 4 files at `1811e04d...ead411`; the worker package
is unchanged. PRE-I2 remains 116 modules at `674b006a...3aadbb8`; the candidate
worker universe remains 120 modules at `7ffbf157...a44e8e`; the third-party
registry remains `23e4f1d8...6298a6` with 2,858 installed-content rows. Repairs
A/B/C/D, the compiled root witness, root-cell prohibition, closed grammar,
11/11 owner census, owner graph and direct-body rule pass or are preserved.
Relay remains **OPEN / NOT CLAIMED CLOSED**, and the domain explicitly excludes
closure-cell recovery, private-name reflection, module mutation and arbitrary
hostile control of the trusted controller process.

This candidate is frozen pre-data, non-certified and at zero observations. No
real Stage-B evaluation ran, the calendar is not certified, prospective
collection is not authorized, BTC-019 and Epic T are unchanged, and
`POSTP1-001V2A-I2`, `POSTP1-001V2R1`, `POSTP1-003R3` and `POSTP1-004` remain
blocked. Successful implementation authorizes only
`POSTP1-002V2A-PAD4-R5`.

### Stopping rule

A successful R5 implementation authorizes **only** its independent exact-hash
final xHigh proof-architecture review, `POSTP1-002V2A-PAD4-R5`. R5
implementation may **not** authorize `POSTP1-001V2A-I2`. Only an R5 review
**PASS** may make I2 dependency-satisfied.

### POSTP1-002V2A-PAD4-R5 review outcome

**Status:** `COMPLETE / FAIL — CLOSURE-OWNED REGISTRY OBJECT-GRAPH BOUNDARY INVALID`
**Review model:** GPT-5 — Extra High (xHigh)
**Reviewed implementation commit:**
`2d41fb13a411cd8a2a40efe2339b921116201d01`
**Reviewed candidate:** `ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1` at
`b4168dc9c757f3cdbdeed48e9a91cc35eb921728adb5d38d0d5b76fd2ef861c7`
**Execution classification:**
`ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1_R5_REQUIRES_NEW_PROOF_ARCHITECTURE_DECISION`
**Review-fix commit:** none. The candidate is exact-hash frozen and the review
changed documentation only.

#### Result and findings

The candidate **FAILS** its independent final proof-architecture review. The
exact-type gate, one-fetch weak-witness identity comparison and conditional
cleanup correctly close the R4 descriptor-reuse defect, but the closure-owned
registry remains an ordinary GC-tracked Python object. Ordinary caller code can
recover that dict by public `gc.get_objects()` / `gc.get_referents()` graph
traversal, insert an entry for a caller-created exact-class object, and make all
eight authority-bearing members resolve a real frozen snapshot. This uses no
closure-cell recovery, private-name reflection or module mutation. It is the
pre-committed same family — a caller-created object acquiring scientific
authority — so **NO PAD4-R6 is authorized or created**. Escalation to a new
proof-architecture decision is automatic.

- **P0 — closure-owned registry is recoverable and writable through the public
  object graph.** Location:
  `btc_predictor/research/etf_calendar_isolated_scientific_worker_r5.py:840`
  and `:868`, consumed at `:884-888`. Current behaviour: after one legitimate
  execution is bound, a scratch probe enumerates GC-tracked objects, identifies
  the unique `dict[int, tuple]` whose tuple contains a weak witness and
  `FrozenAuthoritySnapshot`, constructs `forged = object.__new__(Canonical)`,
  and inserts `registry[id(forged)] = Entry(ref(forged), existing.snapshot)`.
  `forged is not legitimate`, but `admitted`, `failure_reason`,
  `request_digest`, `response`, `result`, `scientific_evidence`,
  `authoritative_snapshot_proof()` and `__repr__` then all resolve authority.
  Expected behaviour: within the frozen ordinary-project-caller domain, no
  caller-created object may acquire or carry scientific authority, and only an
  object passed through the controller's capability-gated bind may resolve a
  snapshot. Why it matters: this falsifies P0-a and the load-bearing operative
  identity claim without using any named excluded route. Reproducer: the
  independent scratch probe recovered exactly one registry by shape and
  demonstrated full forged authority on the required CPython 3.12.14
  interpreter. Missing regression: a public GC object-graph registry
  recovery/insertion probe that asserts a caller-created exact-class object
  cannot acquire authority.
- **P1 — the treatment of mutation of the canonical class object is materially
  ambiguous.** Location:
  `docs/execution/post_phase1_prospective_integration_evidence_v1.md:5668-5673`
  and
  `btc_predictor/research/etf_calendar_isolated_scientific_worker_r5.py:890-958`.
  Current behaviour: assigning replacement authority-bearing descriptors on
  the canonical class makes an `object.__new__(Canonical)` object present
  fabricated authority, without rebinding the module name. Expected behaviour:
  the frozen domain must decide explicitly whether modifying attributes of a
  module-owned class is excluded "module mutation". Why it matters: if it is
  not excluded, P0-a also fails through this route; if it is excluded, the
  exclusion must be stated rather than inferred. Reproducer: an independent
  scratch probe replaced canonical-class properties/methods, constructed an
  exact-class object with `object.__new__`, and read fabricated authority.
  Missing regression/governance input: an explicit domain decision and a probe
  matching that decision. The ambiguity is blocking independently of the P0.
- **NOT_A_DEFECT — subclass-class-creation text differs from lookup refusal.**
  The 72 construction and authority-lookup refusal cases use the same
  `AuthoritativeExecutionConstructionError` and the exact same non-occupancy-
  revealing message. Unsupported subclass creation uses the same exception
  type but a defence-in-depth diagnostic. It occurs before any registry lookup,
  cannot reveal occupancy and does not violate the uniform lookup-refusal
  invariant.

The required governance input is a **new proof-architecture decision**. It must
either freeze a domain that explicitly excludes all relevant public object-
graph recovery/mutation routes, with a defensible authority model, or select an
architecture that remains sound when ordinary caller code can enumerate and
mutate reachable Python objects. This review creates no successor
implementation ticket.

#### Part A — exact hash, scope and preservation

The review independently reproduced the frozen parent
`b4168dc9...61c7` through the controller's restore/verify path and by a separate
canonical-JSON/hash implementation that did not call the controller hashing
helpers. All 34/34 material children are parent-bound. The governance-base to
implementation diff contains only the new R5 controller, focused suite and R5
namespace; the implementation-to-decision-record diff is documentation only.
The R4 controller and namespace, every earlier PAD namespace,
`etf_calendar_worker/` and `etf_publication_calendar.py` are byte-unchanged.

The 22 byte-identical R4 children are:
`admission_provenance_rule`, `authoritative_return_state_rule`,
`bootstrap_pre_execution_source_binding_rule`, `bootstrap_source_set`,
`bytecode_execution_binding_rule`, `compiled_root_binding_witness_rule`,
`controller_result_admission_rule`, `direct_body_dependency_rule`,
`dynamic_import_and_execution_prohibition`,
`pre_i2_project_source_manifest_fixture`,
`project_source_manifest_binding_rule`, `proof_interpreter_identity`,
`replay_owner_graph_rule`, `result_digest_lifetime_binding_rule`,
`scientific_request_protocol`, `scientific_response_protocol`,
`store_root_and_direct_use_grammar`,
`third_party_installed_content_attestation_rule`,
`third_party_semantic_authority`, `trusted_process_and_isolation_boundary`,
`worker_io_and_capability_boundary`, and `worker_launch_contract`.

The 12 changed or new children are:
`affirmative_evidence_snapshot_rule`,
`authoritative_execution_identity_rule`,
`authoritative_scientific_execution_boundary`,
`authority_receiver_validation_rule`, `caller_visible_copy_isolation_rule`,
`canonical_admitted_snapshot_rule`, `construction_identity_audit_rule`,
`controller_authority_context_rule`, `identity_safe_snapshot_binding_rule`,
`proof_order_and_completeness_definition`, `science_lineage_and_safety`, and
`scientific_evidence_authority_rule`. Their independent structural diffs remain
within identity binding, registry semantics, receiver validation, construction
audit, regressions, lineage tuples and material-child consistency.

A fresh namespace is 36/36 files byte-identical under `PYTHONHASHSEED` 0, 1 and
8675309, reversed child order, an alternate cwd and a fresh process/output
directory. Preserved authority reproduces exactly: bootstrap 4 files at
`1811e04d...ead411`; worker universe 120 modules at `7ffbf157...a44e8e`;
PRE-I2 fixture 116 modules at `674b006a...3aadbb8`; third-party installed
content `23e4f1d8...6298a6` with 2,858 rows; and preserved R4 at
`ae25c246...6e65bc`.

#### Part B — independent identity-boundary probes

Fresh uncommitted probes instrumented receiver `__eq__`, `__hash__`,
`__class__`, `__getattr__`, `__getattribute__`, `__bool__` and `__repr__` hooks;
none ran on an R5 authority path. A real execution resolved all eight members,
returned fresh detached decodes and reproduced every bound digest. The exact R4
descriptor-reuse exploit still resolves while R5 uniformly refuses it. Unbound
property getters, unbound proof/repr methods, spoofed `__class__`, direct and
forged construction, `Canonical(None, material)`, `object.__new__`, subclassing,
compatible-layout `__class__` reassignment, copy, deepcopy and weak proxy all
failed to acquire authority; pickle did not round-trip. Reassigning a legitimate
execution's class away and back restored only that same execution's existing
binding.

An organic exact-class address reuse occurred after 50 allocations and did not
recover dead authority. Stale cleanup could not remove a newer entry, a live
execution retained authority, and the registry retained no execution strongly.
Three sequential executions A, B and C remained mutually independent. Forged
re-invocation of `__init__` left an existing binding unchanged. Static reading
confirmed no receiver-keyed or weakref-keyed mapping, no bare-id authority, no
equality-keyed post-hoc identity design, no instance-held snapshot, one fetch
before identity, no cache, one reader, one bind and one insertion. These local
properties pass; the P0 is recovery and mutation of the registry itself.

#### Part C — domain classification

The frozen text is for "ORDINARY PROJECT-OWNED CALLER CODE AND CALLER-DEFINED
ORDINARY PYTHON OBJECTS" and expressly says "NO CLOSURE-CELL RECOVERY, NO
PRIVATE-NAME REFLECTION, NO MODULE MUTATION"; arbitrary hostile control of the
trusted process is likewise outside the declared boundary.

| route | can caller obtain or present authority? | classification | reason |
| --- | --- | --- | --- |
| C1 canonical-class attribute mutation | YES | **AMBIGUOUS / BLOCKING** | It changes a module-owned class but not the module binding; the frozen phrase "module mutation" does not define whether this route is excluded. |
| C2 `gc.get_objects` / referent/referrer recovery and registry insertion | YES | **IN-DOMAIN / P0** | It uses public object enumeration and ordinary dict mutation, not closure-cell recovery, private-name reflection or module mutation. Treating it as "equivalent" to closure-cell recovery would silently broaden the exclusion. |
| C3 relay through a held legitimate execution | YES | **IN-DOMAIN / OPEN RESIDUAL** | P0-b is expressly `OPEN / NOT CLAIMED CLOSED`; it is neither certified closed nor reclassified as a non-defect. |
| C4 frames, tracing and `ctypes` | potentially | **OUT-OF-DOMAIN** | These require arbitrary hostile control of the trusted process. They remain residuals, not findings. |

#### Part D — audit-apparatus repair

The R4 hardcoded literal at the preserved R4 controller's line 2233 is gone.
R5 lines 2774-2776 compute the claim by negating the live construction audit's
`authority_lookup_uses_exact_identity` result. The review applied each required
mutation separately to a scratch controller; all were detected:

| mutation | detecting claim/test |
| --- | --- |
| receiver-keyed `WeakKeyDictionary` | identity/construction audit refuses the changed storage form |
| weakref.ref-keyed dict | identity/construction audit refuses the changed storage form |
| drop `live is execution` | receiver-gate drift and identifier-bucket-authority claims fail |
| `isinstance` or `receiver.__class__ is` | forbidden receiver operation/gate drift; explosive `__class__` hook runs |
| memoising lookup cache | receiver-gate drift and identifier-becomes-authority claim fail |
| post-class `__eq__` / `__hash__` assignment | object-identity ownership claim fails |
| second reader or second insertion | reader/bind/storage-reference and write-count claims fail |
| unconditional cleanup delete | cleanup predicate and stale-callback probes fail |
| authority property bypassing `_frozen` | derived live-surface/member/return audit fails |
| snapshot stored on the instance | live-surface/slot-state audit fails |

The checked-in control genuinely resolves authority under preserved R4 and
refuses it under R5; it is not skipped, xfailed or vacuous. The old
`not hasattr(spoof, name)` regression is absent from R5 and replaced rather than
extended. The `__init_subclass__` docstring claims only probe-derived defence in
depth. The live class drives the surface audit, dunders included, and reports
eight members, one reader, one fetch, one bind and one insertion.

#### Part E — preserved mechanisms

Independent reproduction, byte comparison and regression tests preserve R4's
`FrozenAuthoritySnapshot`, canonical response/result/evidence bytes, fresh
detached decode and top-level/nested mapping/nested sequence/response/evidence/
cross-accessor isolation, digest lifetime binding, sole authority-bearing flow,
bootstrap pre-execution binding, fresh-exec isolation, Repairs A/B/C/D, worker
protocol, source and third-party authority, compiled root witness, root-cell
prohibition, closed store grammar, 11/11 owner census and graph, and direct-body
rule. `_frozen` uses only the exact-type and live-witness identity gates at read
time and does not inspect closure contents. Certified trusted persistence at
`02f96203...1a12772` remains closed and was not reopened.

#### Part F — validation

All proof evidence used only the exclusive `.venv312` CPython 3.12.14
interpreter and its exact installed-content registry
`23e4f1d8...6298a6` (2,858 rows), with suites run sequentially. Entry probes
reconfirmed `WeakKeyDictionary` and `weakref.ref` referent equality/hash
semantics including death, weak-witness liveness and synchronous callback
timing, unspoofable built-in `type()`, and the exact R4 descriptor-reuse P0.

- focused R5 suite: **201 passed** in 491.73s;
- combined R5/R4/R3/R2/R1/PAD4/PAD3/PAD2/PAD1-R1/PAD1 suite:
  **1,210 passed** in 1,776.30s;
- wider 21-module calendar/ETF/flow/trusted/corpus/prospective regression:
  **2,022 passed, 3 skipped** in 2,215.86s;
- `python -m compileall btc_predictor etf_calendar_worker`: PASS;
- `git diff --check`: PASS.

The three skips are two deliberate composite-inherits-component-behaviour skips
in `test_prospective_integration_corpus_v2.py` and one disposable-PostgreSQL
opt-in skip in `test_trusted_acquisition_postgresql_runtime.py`. The first two
attempts used invalid temp placement: `/tmp` caused 20 expected cross-device
hardlink failures after 181 passes, and an in-repository base temp polluted the
certified project namespace and caused 30 collection errors after 171 passes;
neither is proof evidence. Re-running in a clean same-filesystem sibling temp
directory produced the valid counts above. A first combined run with its temp
inside the repository produced 1,209 passes and the single expected namespace-
closure failure; the clean sibling rerun produced the valid 1,210. The full
repository suite was not run; no production code changed, and the wider
regression is the ticket-required validation set.

#### Safety and authorization result

The candidate remains frozen, failed, non-certified, unused and at **zero
observations**. Real Stage-B = **NO**; calendar certified = **NO**; prospective
collection = **NOT AUTHORIZED**. `POSTP1-001V2A-I2`, `POSTP1-001V2R1`,
`POSTP1-003R3` and `POSTP1-004` remain **BLOCKED**. BTC-019 is **UNTOUCHED** and
its sealed sample remains unopened; Epic T is **UNCHANGED**. I2 may not begin.
The next dependency-satisfied action is the mandatory new proof-architecture
decision; no successor ticket exists until that decision is recorded.

### PAD4-R5 same-family escalation — proof-architecture decision

**Decision:** `DECIDE_ETF_CALENDAR_PROOF_ARCHITECTURE_AFTER_PAD4_R5_V1`
**Type:** documentation-only governance / architecture decision. No proof
namespace is frozen, no production code changes, and no repository identifier
is assigned to the decision itself.
**Input:** `POSTP1-002V2A-PAD4-R5`,
`COMPLETE / FAIL — CLOSURE-OWNED REGISTRY OBJECT-GRAPH BOUNDARY INVALID`, and
the pre-committed rule that a same-family failure escalates automatically to a
new proof-architecture decision rather than a PAD4-R6.
**Result:** `NEW ARCHITECTURE FAMILY SELECTED — ETF_CALENDAR_REPLAY_VERIFIED_EVIDENCE_V1`.
It authorizes `POSTP1-001V2A-PAD5` and nothing else.

#### Diagnosis

The PAD4 lineage failed three times in one family: R2 fabricate, R3 mutate, R4
impersonate. R5 closed impersonation, yet a caller-created object acquired
authority again, this time by recovering the closure-owned registry through
public `gc` traversal. Its P0 inserted a **genuine** `FrozenAuthoritySnapshot`.
The unresolved P1 shows that replacing descriptors on the canonical class
presents **fabricated** authority.

Both routes share one root cause. **Any object reachable in a CPython process
can be enumerated and mutated by other code in the same process.** Closures,
classes, registries, capabilities and weak references differ only in how many
steps that takes. No arrangement of in-process Python state can make "only the
exact controller-owned object resolves authority" true while uncertified caller
code shares the interpreter.

The repository has already recorded this conclusion twice.
`trusted_process_and_isolation_boundary` lists
`REFLECTION_BLACKLIST_COMPLETENESS` and
`SAME_PROCESS_RUNTIME_OWNER_ATTESTATION` among its abandoned completeness
models, and PAD4 moved scientific *execution* out of process for exactly this
reason. Only scientific *authority* stayed behind, as a live object in the
caller's process. That object is the defect.

#### Options considered

| option | decision | reason |
| --- | --- | --- |
| Widen the R5 domain to exclude `gc`, class mutation and further introspection | **REJECTED** | This revives the abandoned `REFLECTION_BLACKLIST_COMPLETENESS` model. CPython exposes an open-ended set of routes (`gc`, class and type attribute assignment, `__subclasses__`, `sys.modules`, frames, finalizers, import hooks), so completeness can never be demonstrated. Widening a domain after it failed review would also launder the failure. |
| Classify canonical-class mutation as excluded "module mutation" and correct only the P0 | **REJECTED** | Same model. It closes one route and leaves the family open. |
| A privilege-separated signing service holding a key the caller process cannot read | **DEFERRED** | It would work, but it needs new operating-system and key infrastructure that the next option does not. |
| **Authority by independent byte-identical re-derivation in a process that runs only certified code** | **SELECTED** | It reuses only components that already passed review: canonical request/response bytes, fresh-exec isolation, bootstrap pre-execution binding, bytecode/source binding, third-party authority, the frozen interpreter identity and the certified trusted persistence. It makes object identity irrelevant instead of defending it. |

#### Selected architecture — `ETF_CALENDAR_REPLAY_VERIFIED_EVIDENCE_V1`

The invariant is:

```text
NO IN-PROCESS OBJECT CARRIES SCIENTIFIC AUTHORITY. CALENDAR EVIDENCE IS
ADMISSIBLE IF AND ONLY IF A STANDALONE VERIFIER PROCESS, EXECUTING ONLY
CERTIFIED SOURCE AT AN EXACT REVIEWED COMMIT, (1) VERIFIES THE RECORDED REQUEST
AGAINST THE FROZEN TRUSTED AUTHORITY CONTEXT, (2) VERIFIES EVERY INPUT EVIDENCE
RECORD UNDER THE CERTIFIED TRUSTED-PERSISTENCE AUTHORITY, (3) RE-EXECUTES THE
CERTIFIED FRESH-EXEC WORKER ON THE EXACT RECORDED REQUEST BYTES, AND (4) FINDS
THE FROZEN DETERMINISTIC PROJECTION OF THE RESPONSE BYTE-IDENTICAL TO THE
RECORDED ONE.
```

- **Producer.** The in-process controller becomes a non-authoritative producer
  of candidate evidence: canonical request bytes plus canonical response bytes.
  The process that runs it is **fully untrusted at the Python level**. `gc`,
  class and module mutation, closure recovery, private reflection, frames and
  `ctypes` are all permitted there. None of them can matter, because nothing
  the producer returns is authority.
- **Verifier.** The verifier is a top-level program started as its own isolated
  interpreter process. Its complete static import closure must be certified
  manifest members, derived mechanically in the same way as the bootstrap set.
  No uncertified project code, caller callback or caller-supplied object ever
  executes in it. Its authority is anchored in the exact reviewed commit it
  runs from; self-verification is not authority. It writes a canonical,
  digest-bound verification record for each accepted or rejected item of
  evidence.
- **Consumers.** No downstream owner (I2, V2R1, sufficiency governance,
  collection, Stage-B) may treat calendar evidence as scientific unless a
  verifier record accepts it. Stage-B must run the verifier over every
  observation before evaluating.

What this decides about the R5 findings:

| R5 finding / route | Under the selected architecture |
| --- | --- |
| P0 — `gc` registry recovery and insertion | **NOT APPLICABLE BY CONSTRUCTION.** No registry or in-process object is authority; a forged object presents nothing the verifier accepts. |
| P1 — canonical-class mutation | **NOT APPLICABLE BY CONSTRUCTION.** Fabricated content fails byte-identical re-derivation. The ambiguous "module mutation" phrase is not adopted, redefined or relied on. |
| P0-b — relay | **DISSOLVED, NOT RECLASSIFIED.** Re-presenting genuine evidence bytes presents the same verified evidence; duplication is not a scientific defect. |
| Frames, tracing, `ctypes` in the producer | **IN-DOMAIN AND HARMLESS.** Same reason. |
| Hostile kernel, debugger, OS memory injection, perfectly racing file modification | **OUT OF SCOPE**, unchanged from `trusted_process_and_isolation_boundary`. |

Accepted costs:

- Verification re-executes the worker once per evidence item. Calendar
  operations are small and verification is batch work, so this is accepted.
- Integrity is guaranteed but availability is not. A hostile producer can make
  evidence be **rejected**; it cannot make evidence be **accepted**. Rejections
  are counted and reported, never silently dropped.

#### Preserved and retired

Preserved byte-identically wherever the semantics did not move: the four-file
bootstrap binding and digest, fresh-exec isolation, Repairs A/B/C/D, the worker
protocol and canonical request/response bytes, the `FrozenAuthoritySnapshot`
canonical encodings and digest reproduction, worker source authority, the
120-module universe and 116-module PRE-I2 fixture, third-party installed-content
authority, the compiled root witness, the closed store grammar, the 11-owner
graph, the direct-body rule, the frozen interpreter identity, and the certified
trusted persistence `02f96203...1a12772` (not reopened).

Retired as authority mechanisms, kept only as producer conveniences where
useful:

- `AuthoritativeScientificExecution` as an authority carrier;
- the capability-gated bind;
- the closure-owned identity registry;
- the exact-type receiver gate;
- the R5 domain-scoped exclusion text.

The identity children of the failed R5 namespace stay immutable as failed
lineage.

#### Pre-committed escalation for PAD5

- `POSTP1-002V2A-PAD5` may find a **bounded** defect local to the verifier:
  - uncertified code reachable in the verifier process;
  - a non-deterministic field inside the comparison projection;
  - an incomplete input-record verification;
  - a consumer path that bypasses the verifier record.

  Any of these authorizes exactly one bounded correction, `POSTP1-001V2A-PAD5-R1`.
- A PAD5 or PAD5-R1 failure in the family **"bytes not re-derived from
  authenticated inputs by certified code are accepted as evidence"**, or a
  second failure of any kind, creates **no further candidate**. It escalates to
  an **owner scoping decision** on whether EPIC X needs proof-grade ETF calendar
  authority at all. That decision includes the alternative of a conservative
  fixed publication-lag rule under a new corpus version.

This bound is deliberate. The ETF calendar sub-lineage has produced 18 frozen
candidates, and its cost now exceeds any plausible scientific value of one
input to one corpus.

## POSTP1-001V2A-PAD5 — `DEFINE_AND_FREEZE_ETF_CALENDAR_REPLAY_VERIFIED_EVIDENCE_V1`

**Status:** `IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH PROOF-ARCHITECTURE REVIEW`
**Authorized by:** the PAD4-R5 same-family escalation decision above
**Dependency:** `POSTP1-002V2A-PAD4-R5`,
`COMPLETE / FAIL — CLOSURE-OWNED REGISTRY OBJECT-GRAPH BOUNDARY INVALID`
**Implementation effort:** Extra High (xHigh)
**Required review:** `POSTP1-002V2A-PAD5`, independent exact-hash xHigh
proof-architecture review
**Namespace:** `prospective_evidence/etf_calendar_replay_verified_evidence_v1/` (new)

Scope: the standalone verifier, the verification-record contract, the
deterministic comparison projection, the non-authoritative producer
re-labelling, the consumer admission rule, and material-child consistency for
those rules. It must not change the worker package, the bootstrap set, calendar
science, the trusted persistence or any preserved child listed above.

### Required properties

1. **No in-process authority.** Nothing the producer process returns is, or is
   named as, scientific authority. The frozen definition states this and the
   audit computes it: no authority marker survives on any producer-side type.
2. **Verifier closure.** The verifier's static import closure is derived
   mechanically. Every member is a certified manifest member, the verifier
   starts in isolated mode with no site and no bytecode writes, and no import
   outside the closure is reachable. The derivation is a probe, not a list.
3. **No caller execution in the verifier.** The verifier accepts only file
   paths to canonical bytes. No callback, plugin, pickle, class, module or
   caller object crosses into it.
4. **Input authenticity.** Every evidence record named by a request is verified
   under the certified trusted-persistence authority before re-execution.
   Unsigned, re-signed or altered records are rejected.
5. **Request authority.** Every authority-bound request field is compared with
   the frozen trusted context. The verifier never adopts a value from the
   request itself.
6. **Byte-identical re-derivation.** The certified fresh-exec worker is
   re-executed on the exact recorded request bytes, using the preserved launch
   and bootstrap binding. The frozen **deterministic comparison projection** of
   its response must equal the recorded one byte-for-byte.
   - The projection is a closed, frozen field list. It includes the full result
     bytes, the result digest and every authority-bound field.
   - Each excluded run-specific field is named and justified.
   - A mutation probe proves that altering any in-projection field is
     rejected.
   - Some request fields are environment-local, such as `project_root` and
     `sys_path`. For those, PAD5 must either freeze a canonical relocation
     rule as part of the projection definition, or require verification in
     the recorded environment. It may never silently rewrite request bytes.
7. **Verification record.** One canonical, digest-bound record per evidence
   item, carrying:
   - the verdict and reason;
   - the request, response and projection digests;
   - the verifier's own source-manifest digest and commit;
   - the interpreter identity.

   Rejections are recorded, never dropped.
8. **Consumer rule.** A frozen child states that I2, V2R1, sufficiency
   governance, collection and Stage-B admit calendar evidence only through an
   accepting verifier record. PAD5 freezes the rule; wiring the consumers
   belongs to their own tickets.
9. **Determinism.** Verification records and the namespace reproduce under
   `PYTHONHASHSEED` 0/1/8675309, reversed order, an alternate cwd and a fresh
   process.

### Reject-on-sight designs

- any in-process object, registry, capability, closure or type gate presented
  as authority;
- the verifier running inside the producer's process, or importing a module
  outside the certified closure;
- accepting evidence by digest comparison alone, without re-execution;
- the producer or worker attesting its own authority (self-verification);
- a comparison projection defined by exclusion ("everything except ...")
  rather than by a closed inclusion list;
- any domain text that excludes introspection routes in order to make a claim
  true.

### Proof obligations

| case | required outcome |
| --- | --- |
| genuine producer output | ACCEPTED |
| genuine bytes re-presented by any other object or process (relay) | ACCEPTED as the same evidence |
| result fabricated in the producer (hostile `gc`, class mutation, closure recovery, `ctypes`) | REJECTED |
| any in-projection response byte altered | REJECTED |
| authority-bound request field altered | REJECTED |
| evidence record unsigned, altered or re-signed | REJECTED |
| worker bootstrap or source drift | REJECTED before execution (preserved binding) |
| interpreter identity mismatch | REJECTED |
| third-party installed-content drift | REJECTED (preserved Repair D) |
| verifier closure contains an uncertified module (mutation probe) | audit FAILS |
| caller object or callback offered to the verifier | impossible by interface; audit FAILS if added |
| repeated verification of the same evidence | identical record bytes |

The checked-in controls must reproduce all three R5 routes in-process against
the producer and then show what the verifier does with each:

- **`gc` registry insertion with a genuine snapshot** (the exact R5 P0). The
  bytes the forged object presents are the genuine evidence, so the verifier
  **accepts** them as that same evidence and nothing new is admitted.
- **`gc` registry insertion with a fabricated `FrozenAuthoritySnapshot`.** The
  verifier **rejects** it.
- **Canonical-class mutation presenting fabricated content** (the R5 P1). The
  verifier **rejects** it.

### Entry obligation

The exclusive `.venv312` CPython 3.12.14 environment is required, as before, and
the suites run sequentially. Temporary directories must share the repository
filesystem but sit outside the repository tree; the R5 review recorded EXDEV and
namespace contamination from other placements.

### Stopping rule

A successful PAD5 implementation authorizes **only** `POSTP1-002V2A-PAD5`.
Only a PAD5 review **PASS** may make `POSTP1-001V2A-I2` dependency-satisfied,
and I2 must then bind calendar authority to accepting verifier records. The
pre-committed escalation above applies.

### POSTP1-001V2A-PAD5 implementation notes

**Status:** `IMPLEMENTATION COMPLETE / AWAITING INDEPENDENT EXACT-HASH xHIGH PROOF-ARCHITECTURE REVIEW`
**Implementation commit:** `37a595e`
**Frozen parent:** `ETF_CALENDAR_REPLAY_VERIFIED_EVIDENCE_V1` at
`546759848b27fc09af7701b6b40712838c5fc9eb1d8500df62a3e2e02df3f483`
**Namespace:** `prospective_evidence/etf_calendar_replay_verified_evidence_v1/`
**Material children:** 31
**Execution classification:**
`ETF_CALENDAR_REPLAY_VERIFIED_EVIDENCE_V1_READY_FOR_XHIGH_REVIEW`

#### What was implemented

Three new modules, none of which edits anything frozen:

- `btc_predictor/research/etf_calendar_replay_verified_evidence_contract.py` —
  the frozen material both sides share: the twelve-field frozen trusted
  authority context, the deterministic comparison projection, the evidence-item
  layout, the verification-record contract and reason codes, the consumer
  admission predicate, the mechanical closure derivation, and the **single**
  process-creation site in the whole PAD5 surface.
- `btc_predictor/research/etf_calendar_evidence_verifier.py` — the standalone
  verifier. It runs as its own top-level `python -I -S -B` process with a fresh
  `-X pycache_prefix` namespace and takes five command-line strings.
- `btc_predictor/research/etf_calendar_replay_verified_evidence.py` — the
  non-authoritative producer, five mechanical audits and the namespace.

The producer reuses the preserved `PAD4-R5` launch path
(`run_isolated_scientific_request`) unchanged, so the four-file bootstrap
pre-execution binding, fresh-exec isolation, the fresh empty bytecode namespace
and Repairs A/B/C/D still hold for the execution that produces candidate bytes.
It writes only the canonical request bytes, the canonical response bytes, the
signed input envelopes and a `NON_AUTHORITATIVE_CANDIDATE_EVIDENCE` manifest. It
never writes the `R5` affirmative evidence, because that carries a retired
authority marker.

#### Verifier closure

Derived mechanically from the verifier entry module by the same rule that
produced the bootstrap set and the 120-module worker universe: **119
modules**, every one hash-bound — 117 by the frozen certified worker source
manifest `7ffbf157...a44e8e` and 2 by the PAD5 verifier source manifest child.
Zero uncertified members, zero failed-lineage controllers, and the producer is
outside it. The derivation is a probe, not a list, and the suite asserts it
agrees exactly with the reviewed derivation on the same seeds.

An earlier draft of that audit silently skipped a declared certified-root import
whose module was absent from the tree under audit. The mutation probe caught it;
the derivation now reports such imports and the audit fails on them.

#### Deterministic comparison projection

A **closed inclusion list** of all 32 response fields, never "everything
except". `RUN_LOCAL` is empty, measured rather than assumed: re-executing the
same recorded request in separate processes with different bytecode-cache
namespaces, different working directories and different `PYTHONHASHSEED` values
produced byte-identical responses on every field. Each field carries a written
justification. A missing projected field refuses rather than being dropped.

#### Environment-local request fields

`project_root`, `sys_path` and `third_party_environment`. Of the two options the
ticket permits, the frozen choice is **verification in the recorded
environment**; no relocation rule is frozen and request bytes are never
rewritten. A relocation rule would be a second canonicalisation of
authority-bearing bytes and is one edit from rewriting them; the recorded
environment is already pinned by the frozen interpreter identity, the certified
source manifest and the third-party installed-content authority, all three of
which are inside the projection. The cost is availability, not integrity.

#### Launch census

PAD5-owned source holds exactly **one** process-creation site,
`spawn_isolated_process` in the shared contract, used by the verifier to
re-execute the worker and by a harness to start a verifier. The 120-module
certified worker source universe holds **zero**. The producer additionally
reaches the preserved certified `R5` launch, which is declared and justified
rather than hidden.

#### Namespace

31 mechanically enumerated parent-bound children: 15 carried forward
byte-identically from the reviewed `PAD4-R5` builders, 5 re-issued under new
contract versions because the reviewed payload asserted in-process authority
closure this architecture no longer claims, and 11 new. The 11 `R5` identity
children are retired as failed lineage and are **not** copied here as authority;
the `R5` namespace is untouched and still reproduces at `b4168dc9...61c7`. The
failed-architecture lineage is extended to 13 entries with `b4168dc9...61c7`,
and the failed-lineage controller tuple with
`btc_predictor/research/etf_calendar_isolated_scientific_worker_r5.py`.

A reviewer diffing by *filename* will see a different 5 and 11 from the
semantic classification above, and both are correct. By filename: 15 files are
byte-identical to their `PAD4-R5` namesake; 5 keep a `PAD4-R5` filename with
changed bytes (`bootstrap_pre_execution_source_binding_rule`,
`proof_order_and_completeness_definition`, `science_lineage_and_safety`,
`trusted_process_and_isolation_boundary`, `worker_launch_contract`); and 11
filenames are new. Semantically, 2 of the re-issued children were also
*renamed* — `controller_result_admission_rule` became
`replay_verified_admission_rule` and `controller_authority_context_rule` became
`trusted_authority_context_rule` — while `proof_order_and_completeness_definition`
and `science_lineage_and_safety` are built fresh rather than re-issued and keep
their names because their subject is unchanged.

Byte-identical carry was applied only where the reviewed payload asserts nothing
this architecture contradicts. `trusted_process_and_isolation_boundary`,
`worker_launch_contract`, `bootstrap_pre_execution_source_binding_rule`, the
authority-context rule and the admission rule each contained clauses that
re-assert one closed in-process authority-bearing operation; carrying those
unchanged would have published a false statement, so each names its corrected
clauses and its reviewed predecessor digest.

#### Validation

- focused PAD5 suite: **117 passed in 442.51s**;
- combined PAD5 / R5 / R4 / R3 / R2 / R1 / PAD4 / PAD3 / PAD2 / PAD1-R1 / PAD1
  suite: **1,327 passed in 2,320.70s**;
- wider 21-module calendar / ETF / flow / trusted / corpus / prospective
  regression: **2,139 passed, 3 skipped in 2,647.83s** (the three skips are the two deliberate composite-inherits-component-behaviour skips in `test_prospective_integration_corpus_v2.py` and the one disposable-PostgreSQL opt-in skip in `test_trusted_acquisition_postgresql_runtime.py`; the run is the reference 21 modules plus PAD5, and the difference from the 2,022-passed reference is exactly PAD5's 117);
- `python -m compileall btc_predictor etf_calendar_worker`: PASS;
- `git diff --check`: PASS;
- namespace determinism under `PYTHONHASHSEED` 0/1/8675309, reversed child
  order, an alternate cwd and a fresh process and output directory: reproduces;
- preserved values reproduce exactly: bootstrap 4 files at
  `1811e04d...ead411`; worker universe 120 modules at `7ffbf157...a44e8e`;
  PRE-I2 fixture 116 modules at `674b006a...3aadbb8`; third-party registry
  `23e4f1d8...6298a6`; and the failed `R5` parent `b4168dc9...61c7` still
  reproduces unchanged.

All proof evidence used only the exclusive `.venv312` CPython 3.12.14
interpreter, with suites run sequentially and temporary directories in a sibling
of the repository root — on the repository filesystem, outside the repository
tree — as the `PAD4-R5` review's EXDEV and namespace-contamination findings
require.

#### Safety and authorization result

The candidate is frozen, pre-data, non-certified, unused and at **zero
observations**. Real Stage-B = **NO**; calendar certified = **NO**; prospective
collection = **NOT AUTHORIZED**. `POSTP1-001V2A-I2`, `POSTP1-001V2R1`,
`POSTP1-003R3` and `POSTP1-004` remain **BLOCKED**. `BTC-019` is **UNTOUCHED**
and its sealed sample remains unopened; Epic T and EPIC Y are **UNCHANGED**. A
successful implementation authorizes only `POSTP1-002V2A-PAD5`.

### POSTP1-002V2A-PAD5 review outcome

**Status:** `COMPLETE / FAIL — CERTIFIED-ONLY RE-DERIVATION AND CONSUMER AUTHORITY INVALID`
**Review model:** GPT-5 — Extra High (xHigh)
**Reviewed implementation commit:**
`37a595efe0dece17ec9147dfc8fd1d0aa2353716`
**Reviewed decision-record commit:**
`9827bf61dd9c1e94cfcdd68bbefbfb09d22a66b3`
**Reviewed candidate:** `ETF_CALENDAR_REPLAY_VERIFIED_EVIDENCE_V1` at
`546759848b27fc09af7701b6b40712838c5fc9eb1d8500df62a3e2e02df3f483`
**Execution classification:**
`ETF_CALENDAR_REPLAY_VERIFIED_EVIDENCE_V1_REQUIRES_OWNER_SCOPING_DECISION`
**Review-fix commit:** none. The candidate is exact-hash frozen; this review
changed documentation only.

#### Result and findings

The candidate **FAILS** its independent proof-architecture review. Four
independent routes satisfy the pre-committed family-failure predicate: bytes
not re-derived from a complete point-in-time authenticated input set by
certified code can be accepted as calendar evidence, and a stored record can
confer acceptance in an uncertified consumer process. Therefore the bounded
verifier findings do **not** authorize `PAD5-R1`; **NO PAD5-R1 and NO PAD6 are
authorized**. An owner scoping decision is mandatory.

- **P0 / FAMILY — request-controlled worker `sys_path` admits fabricated
  science re-derived by uncertified shadow standard-library code.** Location:
  `etf_calendar_worker/entry_r2.py:439`,
  `btc_predictor/research/etf_calendar_evidence_verifier.py:450-464`, and
  `btc_predictor/research/etf_calendar_replay_verified_evidence_contract.py:1039-1057`.
  Current behaviour: the verifier copies `request["sys_path"]` into the
  re-execution argv. A scratch `ssl.py`, placed first, executed after that path
  installation and replaced `common_etf_session_status`; the real worker
  recorded `CLOSED / FABRICATED_BY_SHADOW_SSL`, and the verifier returned
  `ACCEPTED / ACCEPTED_BYTE_IDENTICAL_REDERIVATION`. Project-source checks and
  installed third-party checks still passed; there is no loaded-standard-library
  origin check. Expected behaviour: every byte used for accepted re-derivation
  must be produced only by certified code and frozen interpreter content. Why
  it matters: byte identity merely repeated the attacker's fabricated
  computation. Reproducer: request digest `db031311...6a593`, fabricated
  response digest `112dc772...10190`, accepted in a fresh sibling scratch
  workspace. Missing regression: prepend a shadow of a post-installation
  stdlib import to recorded `sys_path` and require refusal. This is exactly the
  decision rule's B2 **FAMILY FAILURE** example.
- **P0 / FAMILY — selective disclosure of genuine signed records is accepted.**
  Location: `btc_predictor/research/etf_calendar_evidence_verifier.py:290-378`.
  Current behaviour: the verifier proves only that the request's record set
  equals the supplied envelope-payload set. Omitting the genuine CBOE BZX
  annual calendar from the nine genuine correctly test-signed session records
  produced `UNRESOLVED / VENUE_CALENDAR_EVIDENCE_MISSING`; re-execution was
  byte-identical and the verifier accepted all eight remaining envelopes.
  Nothing queries trusted persistence or binds the supplied set to the complete
  authoritative set. Expected behaviour: omission, substitution, stale-record
  selection and addition must be refused unless the exact complete applicable
  authoritative set is proved. Why it matters: the producer chooses which
  authenticated facts the verifier is allowed to see. Reproducer: the
  eight-of-nine genuine-envelope scratch item and its accepting verification
  record. Missing regression: omit each required annual/venue record and
  require refusal before science. This is the pre-committed C2 **FAMILY
  FAILURE**.
- **P0 / FAMILY — post-decision evidence envelopes are accepted.** Location:
  `btc_predictor/research/etf_calendar_evidence_verifier.py:290-378`. Current
  behaviour: nine genuine correctly test-signed envelopes acquired/available
  at `2026-09-13T08:54:45Z` were accepted for request `decision_time`
  `2026-09-12T00:00:00Z`. The worker's scientific filter returned an unresolved
  result, but neither verifier nor admission rule refused future input.
  Expected behaviour: every supplied acquisition/availability time must be at
  or before the decision time. Why it matters: acceptance is not point in time,
  even when downstream science happens to ignore the future record. Reproducer:
  the full nine-envelope future-input scratch item and accepting record. Missing
  regression: correctly signed future envelopes must be rejected. Production
  and test modes differ only in signature-key verification before this shared
  missing check. This is the pre-committed C3 **FAMILY FAILURE**.
- **P0 / FAMILY — any ordinary process can forge a record that `admits()`
  accepts.** Location:
  `btc_predictor/research/etf_calendar_replay_verified_evidence_contract.py:685-740`.
  Current behaviour: `verify_record_digest()` only recomputes an unkeyed digest
  over caller-supplied JSON, and `admits()` then checks four string values. An
  ordinary process wrote a minimal `PRODUCTION / ACCEPTED /
  ACCEPTED_BYTE_IDENTICAL_REDERIVATION` record for fabricated request and
  response digests, recomputed `record_sha256`, and `admits()` returned `True`.
  It did not require the exact field set, authenticate verifier identity, or
  cross-bind request, response and projection digests. Expected behaviour: a
  process other than the certified verifier must not be able to mint admission
  authority. Why it matters: the record itself becomes a forgeable bearer
  credential. Reproducer: independently canonicalised forged record digest
  `8d766764...370c`. Missing regression: construct and self-digest an accepting
  record outside the verifier and require `admits()` to refuse. This is D1's
  pre-committed **FAMILY FAILURE**.
- **P0 / FAMILY — the frozen consumer rule lets four non-Stage-B consumers rely
  on that stored record in uncertified/shared processes.** Location:
  `btc_predictor/research/etf_calendar_replay_verified_evidence_contract.py:702-740`
  and `btc_predictor/research/etf_calendar_replay_verified_evidence.py:1449-1475`.
  Current behaviour: I2, V2R1, sufficiency governance and collection need only
  an `admits()`-accepted stored record; only Stage-B is expressly required to
  verify every observation. Expected behaviour: scientific acceptance must be
  inseparable from certified-only re-derivation or from an independently
  authenticated verifier attestation that an uncertified process cannot forge.
  Why it matters: the rule contradicts the selected architecture's operative
  invariant. Reproducer: the D1 record satisfies the sole frozen predicate in
  an ordinary process. Missing regression: every bound consumer must reject a
  locally minted record and demonstrate its trusted verifier boundary. This is
  D2's pre-committed **FAMILY FAILURE**.
- **P1 / BOUNDED — the verifier imports attacker-selected code while claiming
  the checkout's certified manifest.** Location:
  `btc_predictor/research/etf_calendar_evidence_verifier.py:74-83`, `:99-125`
  and `:575-595`, plus
  `btc_predictor/research/etf_calendar_replay_verified_evidence.py:369-403`.
  Current behaviour: `main()` installs caller-supplied `SYS_PATH_JSON` before
  project import. A shadow contract whose projection was the constant bytes
  `ATTACKER_CONTROLLED_PROJECTION` was imported and accepted fabricated
  evidence while the record reported the trusted checkout's 119-module
  manifest `37f69095...cf140`. No check authenticates the source actually
  imported. Expected behaviour: an already-trusted launcher must derive the
  verifier path from the exact reviewed checkout/environment; the producer must
  not supply it. Why it matters: verifier verdict logic is attacker-replaceable.
  Reproducer: prepend a shadow `btc_predictor.research` package and observe
  `ACCEPTED`, projection digest `c731797d...b366`. Missing regression: a shadow
  verifier/contract path must refuse before import. Per the pre-commit this is
  a verifier-local **BOUNDED** defect, but family failures independently bar
  `PAD5-R1`.
- **P2 / BOUNDED — nested unresolvable imports can still be silently omitted by
  the closure audit.** Location:
  `btc_predictor/research/etf_calendar_replay_verified_evidence_contract.py:866-941`,
  especially `:931-935`. Current behaviour: adding
  `import btc_predictor.missing_parent.missing_child` to a full certified
  scratch tree leaves the derived closure at 119 members with an empty
  unresolved report because the immediate parent is itself unresolved. The
  actual candidate closure nevertheless independently re-derived as exactly
  119 current modules: 117 worker-manifest plus two PAD5, zero uncertified and
  zero failed-lineage members, with no dynamic loader. Expected behaviour: all
  certified-root declared imports that cannot resolve must be reported. Why it
  matters: the apparatus claim that the prior silent-skip hole is closed is too
  broad, though the current exact closure contains no such import. Reproducer:
  the nested-missing-import scratch tree. Missing regression: an unresolved
  nested import whose parent package is also absent. This is verifier-local and
  **BOUNDED**, severity P2 because it exposes no current acceptance route.

There is no blocking classification ambiguity: B2, C2, C3, D1 and D2 match the
pre-committed family examples literally; B1 and the closure-audit defect are
local to the verifier/apparatus. The family findings control the escalation.

#### Part A — exact hash, scope and preservation

The review independently reproduced parent `54675984...f483` through the
candidate restore/verify path and through separate ASCII canonical-JSON SHA-256
code that called no candidate hash helper. All 31/31 children are parent-bound.
The `a317d65..37a595e` diff contains only the three PAD5 modules, focused suite
and 33-file namespace; `37a595e..9827bf6` is documentation only. No frozen
predecessor namespace, `etf_calendar_worker/`, 120-module universe member,
`trusted_acquisition*.py`, `data/` or `research_artifacts/` file changed.

Filename comparison with PAD4-R5 gives 15 byte-identical names, five changed
names (`bootstrap_pre_execution_source_binding_rule`,
`proof_order_and_completeness_definition`, `science_lineage_and_safety`,
`trusted_process_and_isolation_boundary`, `worker_launch_contract`) and eleven
new names. This reconciles with the semantic 15 carried / 5 re-issued / 11 new
report: two re-issued subjects were renamed, while proof-order and science
lineage were freshly built under existing names. Every changed/re-issued diff
stays within PAD5 verifier/replay authority scope.

The exact 15 filename-level carries are `bootstrap_source_set`,
`bytecode_execution_binding_rule`, `compiled_root_binding_witness_rule`,
`direct_body_dependency_rule`, `dynamic_import_and_execution_prohibition`,
`pre_i2_project_source_manifest_fixture`,
`project_source_manifest_binding_rule`, `proof_interpreter_identity`,
`replay_owner_graph_rule`, `scientific_request_protocol`,
`scientific_response_protocol`, `store_root_and_direct_use_grammar`,
`third_party_installed_content_attestation_rule`,
`third_party_semantic_authority` and `worker_io_and_capability_boundary`.
The eleven new filenames are `canonical_encoding_rule`,
`comparison_projection_definition`, `consumer_admission_rule`,
`evidence_item_layout_rule`, `non_authoritative_producer_rule`,
`replay_verified_admission_rule`, `replay_verified_evidence_boundary`,
`trusted_authority_context_rule`, `verification_record_contract`,
`verifier_interface_boundary` and `verifier_source_manifest`.

Fresh namespaces were byte-identical under `PYTHONHASHSEED` 0, 1 and 8675309,
reversed child order, alternate cwd, fresh process and fresh sibling output.
Preserved values reproduce exactly: bootstrap four files at
`1811e04dac7a033de2c8e6620bf7d5aa227b94eebdf419657ecccf4d3fead411`;
120-module worker universe at
`7ffbf15792d33e0cd387eb995d8d733c1fa1b98b2859153957c670f796a44e8e`;
116-module PRE-I2 fixture at
`674b006ae66b8aace3458cb870f898ecad33e1f23833436954d36749b3aadbb8`;
2,858-row installed-content registry at
`23e4f1d89a503b43fc39ee0ae3516b742f6db72028224d78a9181be6726298a6`;
and failed R5 parent
`b4168dc9c757f3cdbdeed48e9a91cc35eb921728adb5d38d0d5b76fd2ef861c7`.

#### Part B — verifier-process boundary

B1 and B2 produce the blocking results recorded above. A traced successful
worker showed that post-`sys.path` imports include the shadowable stdlib roots
`calendar`, `fractions`, `ssl`, `statistics` and `zoneinfo`, and the reviewed
third-party roots `alembic`, `cryptography`, `numpy`, `scipy` and `sqlalchemy`
(plus their dependencies). Reviewed third-party origins and installed content
are checked, so a simple reviewed-third-party shadow refuses; stdlib source
origins are not attested, and the `ssl` shadow was accepted. `project_root`
must resolve to this checkout and appear in the request path; RECORD files must
exist and the reviewed third-party content is checked. Those constraints do not
close the arbitrary earlier stdlib path entry.

Independent AST closure derivation included function/class imports and found
the exact current 119 modules and no conditional/dynamic import mechanism.
The nested-unresolvable audit defect is separately recorded above. The verifier
argv is syntactically five strings plus the canonical files they name; no
callback or pickle crosses it, and production mode refuses test-key envelopes
and file-supplied trust roots. Semantically, however, the `SYS_PATH_JSON`
string names executable content, so the interface cannot support its stronger
"nothing executable crosses" claim until launch trust is fixed.

#### Part C — authenticity, completeness and point in time

Unsigned, altered, differently re-signed and test-key production envelopes are
rejected, as are file-supplied production trust roots. Completeness and
point-in-time binding fail through C2 and C3 above. Changing only
`calendar_authority_version` while preserving request schema is rejected at
the frozen-context comparison (`etf_calendar_evidence_verifier.py:238-246`);
removing that comparison makes the focused load-bearing regression fail. The
field is therefore genuinely load-bearing, not decorative.

#### Part D — record and consumer authority

D1 and D2 fail as recorded above. For an honestly produced record, refusal
handling is otherwise correct: both recorded and re-derived status must be
`SUCCESS`; nonzero worker exit refuses; recorded response `request_digest` must
equal the exact request-byte digest; and `result_digest` must describe the
recorded result (`etf_calendar_evidence_verifier.py:417-487`). Those checks do
not rescue a consumer predicate that accepts a wholly forged record.

#### Part E — proof obligations and controls

Every PAD5 proof-obligation row was re-run. The three R5 routes are non-vacuous:
the checked-in control first recovers and exploits the R5 registry in process;
inserting a genuine snapshot then yields the same response/projection digests
and the verifier accepts no new evidence; inserting a fabricated snapshot
produces `FABRICATED_BOOTSTRAP_STATE` and is rejected for non-identical
projection; canonical-class mutation likewise presents the fabricated state
to the producer and the verifier rejects it. The new B1/B2/C2/C3/D1 probes show
that these valid controls do not cover launch-code trust, authoritative-set
completeness, point in time or record provenance.

#### Part F — apparatus and mutation sensitivity

Each required mutation was applied separately in sibling scratch material.
Digest-only acceptance, adding/removing a projection field, defining projection
by exclusion, producer-process admission and producer self-attestation each
move the bound child and parent and are caught by the corresponding focused
mutation regression. An uncertified closure member and a callback/pickle
interface each make their audit fail. Separate source copies that skipped
envelope verification, skipped request-authority comparison or accepted a
recorded refusal changed the frozen verifier source SHA from
`bda78990...2692a` respectively to `5ad3ec99...4d5`,
`d2682219...07d7` and `99885793...bcfe`; the manifest catches all three before
execution. If re-frozen, the unsigned-envelope, load-bearing-authority and
refusal regressions respectively fail. The nested unresolvable mutation is the
one apparatus sensitivity gap and is the P2 finding above.

Independent worker runs in three fresh controller processes, with separate
working directories and bytecode-cache namespaces under outer
`PYTHONHASHSEED` 0, 1 and 8675309, emitted byte-identical 2,487-byte responses
at digest `28c5fb0c8c4a03fe21f9487945a31bff459d2d6c83fc64c50a6a7725a851dfda`.
All 32 response fields are `IN_PROJECTION`; `RUN_LOCAL` is empty. The worker's
frozen isolated launch itself intentionally ignores Python environment
variables; varying the controller seed still exercises construction order
before canonical launch.

#### Part G — preservation

Bootstrap binding, fresh-exec isolation, Repairs A/B/C/D, worker protocol and
canonical bytes, project-source and third-party authority, compiled-root
witness, closed grammar, exact 11-owner graph and direct-body rule all reproduce
unchanged. A copied-venv probe modified copied NumPy only; the R5 path refused
with `admitted=False / WORKER_EXIT_STATUS_6`. The shared `.venv312` was never
mutated. Certified trusted persistence at
`02f96203bf4ff21a5603161c54db2e5325f81deacfb0af5caa1478c2f1a12772`
was used and not modified or reopened.

#### Part H — validation

All suites used the exclusive `.venv312` CPython 3.12.14 interpreter and exact
2,858-row installed-content registry `23e4f1d8...6298a6`, ran sequentially, and
used sibling same-filesystem temporary roots outside the repository.

- focused PAD5 suite: **117 passed** in 442.59s;
- combined 11-generation suite: **1,327 passed** in 2,178.89s;
- wider 22-module regression: **2,139 passed, 3 skipped** in 2,660.31s;
- `python -m compileall -q btc_predictor etf_calendar_worker`: PASS;
- `git diff --check`: PASS.

The three skips are exactly two deliberate
composite-inherits-component-behaviour cases in
`test_prospective_integration_corpus_v2.py` and the disposable-PostgreSQL
opt-in in `test_trusted_acquisition_postgresql_runtime.py`. There is no count
difference from the implementation claims and no unexplained skip. The green
candidate-owned suites do not contain the family-failure regressions above.

#### Safety, authorization and next action

The candidate remains exact-hash frozen, failed, non-certified, unused and at
**zero observations**. Real Stage-B = **NO**; calendar certified = **NO**;
collection = **NOT AUTHORIZED**. `POSTP1-001V2A-I2`, `POSTP1-001V2R1`,
`POSTP1-003R3` and `POSTP1-004` remain **BLOCKED**. BTC-019 is **UNTOUCHED**
and its sealed sample remains unopened; Epic T and EPIC Y are **UNCHANGED**.
I2 may not begin. PAD5-R1 may not begin. The next dependency-satisfied EPIC X
action is the mandatory owner scoping decision on whether proof-grade ETF
calendar authority is required at all, including the pre-committed conservative
fixed-lag alternative under a new corpus version.

### PAD5 owner scoping decision

**Decision:** `DECIDE_ETF_CALENDAR_SCOPE_AFTER_PAD5_V1`
**Decided by:** the repository owner, 2026-09-29, as required by the
pre-committed PAD5 escalation rule
**Type:** documentation-only. No namespace is frozen and no code changes.
**Input:** `POSTP1-002V2A-PAD5`,
`COMPLETE / FAIL — CERTIFIED-ONLY RE-DERIVATION AND CONSUMER AUTHORITY INVALID`
**Result:** `PROOF-GRADE RUNTIME CALENDAR AUTHORITY IS NOT REQUIRED. REPLACED BY
A FROZEN, REVIEWED US EQUITY MARKET CLOSURE TABLE.`

#### What the calendar was for

Every ETF-calendar ticket traces back to one POSTP1-002V2 blocking finding:
`market_holidays` had no certified owner. The Phase-1 ETF flow owner
(`btc_predictor.features.flow`, `_trailing_publication_dates`) counts back
over weekdays that are not in the supplied `market_holidays` set, and the set
defaults to empty. So a 5- or 20-publication-day window that spans a US market
holiday expects flow records for that holiday. None exist, and the owner
correctly returns `ETF_FLOW_INPUT_MISSING`. A closure set therefore changes
publication windows, expected observations, missingness and feature values,
and it needs an owner.

That set is **a small list of dates**. The exchanges publish it years in
advance, and it changes only when an unscheduled closure is declared.
Deriving it at runtime from acquired web documents, then defending that
derivation against hostile same-process code, is what produced 19 frozen
candidates. The lookback lengths, weights and thresholds are just as material,
and every one of them is a frozen constant, protected by hash binding and
review. The closure set is the same kind of object and gets the same treatment.

#### Decision

1. **Scope.** EPIC X does not require proof-grade runtime ETF calendar
   authority. The ETF calendar proof-architecture program is **CLOSED**, and
   no PAD5-R1, PAD6 or further calendar-authority candidate is authorized.
   Every calendar-authority, in-process-boundary, normal-form, witness,
   attestation, isolated-worker and replay-verified namespace remains
   immutable failed lineage.
2. **Replacement.** A new owner, `US_EQUITY_MARKET_CLOSURE_TABLE_V1`, is frozen
   by `POSTP1-001V2A-T1`. It is a static, hash-bound table of every full-day
   closure of the US equity venues that list the spot bitcoin ETF universe.
   - It contains scheduled holidays and unscheduled closures.
   - Each row cites an official exchange publication.
   - Its authority is **exact-hash review of the table**, like any frozen
     constant. There is no runtime acquisition, worker, verifier or origin
     authority. Citations are audit aids, not an authority mechanism.
3. **Fixed publication lag: not adopted for EPIC X.** Prospective collection
   records each flow's true `available_at` at ingestion, so point-in-time
   availability is observed, not modelled. The closure set was the only
   missing authority. (EPIC Y, which replays history, keeps its own modelled
   `T+2 00:00` rule.)
4. **Corpus version.** `POSTP1-001V2R1` is re-scoped to correct every
   POSTP1-002V2 finding with the closure table as the `market_holidays` owner.
   It freezes a **new corpus hash**, which is the new corpus version the
   pre-commit requires. It is now blocked only on `POSTP1-002V2A-T1`.
5. **Retired tickets.** `POSTP1-001V2A-I2` (bind the calendar to a certified
   worker) is `SUPERSEDED — NOT REQUIRED`. The certified trusted persistence
   `02f96203...1a12772` is unaffected; POSTP1-004 collection still uses it.
6. **Shared artifact.** EPIC Y consumes the same table through
   `RESEARCH_BACKTEST_POLICY_V2` (carried into V3). That is EPIC Y's only dependency on EPIC X
   output.

#### Why this is sound, not a relaxation

- Every PAD5 family finding concerned proving that runtime-derived bytes came
  from certified code and a complete point-in-time input set. A reviewed
  constant has no runtime derivation to prove.
- The failure mode of an **unscheduled future closure** that is missing from
  the table is safe. The flow owner expects a record for that date, finds
  none and fails closed with `ETF_FLOW_INPUT_MISSING`. That is never a zero
  and never fabricated. The correction is a new table version, frozen and
  reviewed before any consumer relies on the amended date. Evidence produced
  under V1 keeps V1's semantics.

## POSTP1-001V2A-T1 — `FREEZE_US_EQUITY_MARKET_CLOSURE_TABLE_V1`

**Status:** `COMPLETE / PASS — POSTP1-002V2A-T1 INDEPENDENT EXACT-HASH xHIGH
TICKET REVIEW (2026-09-30)`
**Authorized by:** the PAD5 owner scoping decision above
**Implementation effort:** high
**Required review:** `POSTP1-002V2A-T1`, an independent exact-hash xHigh
**ticket** review. This is not a proof-architecture review.
**Namespace:** `prospective_evidence/us_equity_market_closure_table_v1/` (new)
**Owner module:** `btc_predictor/research/us_equity_market_closures.py` (new)

### Scope

Freeze the closure table and a loader. Nothing else. No change to
`btc_predictor.features.flow`, to any module in the 120-module worker
universe, to any frozen namespace, or to anything under `data/` or
`research_artifacts/`. Consumers pass the loaded set to the existing
`market_holidays` parameter; wiring any consumer belongs to that consumer's
ticket.

### Acceptance criteria

- **Coverage.** Every full-day closure from at least `2023-01-01` through the
  last year for which all listing venues have officially published a holiday
  schedule at freeze time. The target is through 2028.
  - The start is a full year before the first US spot bitcoin ETF flows on
    2024-01-11, so every flow window that can hold a flow record is covered.
  - Earlier years may be included only where all three venues are sourced.
  - The loader API takes an explicit date range, for example
    `load_closures(start, end) -> frozenset[date]`, and refuses any range not
    wholly inside coverage. It never implies "open" for an uncovered date.
- **Venues.** NYSE Arca, Nasdaq and Cboe BZX, the listing venues of the US spot
  bitcoin ETF universe. Per-venue rows are recorded. A date is a closure only
  when every listing venue is closed. If the venues ever disagree on a date,
  the loader refuses that date (fail closed) until an amended version defines
  the rule.
- **Content.** Every scheduled holiday, including Good Friday and Juneteenth
  from 2022. Every unscheduled closure in coverage, for example the 2025-01-09
  National Day of Mourning. Every row is a weekday. Early closes are **out of
  scope** because trading occurs and flows exist; the rationale is recorded.
- **Provenance.** Each row carries its official source: publisher, document
  title, URL, retrieval date and the SHA-256 of the retrieved copy. The frozen
  definition states that citations are audit aids and that authority is the
  exact-hash review of the table.
- **Freezing.**
  - The definition and table are canonical JSON with a mechanically computed
    `definition_sha256`.
  - The loader verifies the table bytes against the frozen hash before
    returning a `frozenset[date]`.
  - The namespace reproduces byte-for-byte under `PYTHONHASHSEED` 0/1/8675309,
    an alternate cwd and a fresh process.
- **Amendment rule (frozen text).** An unlisted closure fails closed through
  the flow owner. Amendments are new versions, frozen and reviewed before use.
  No in-place edits.
- **Owner-effect demonstration** (tests):
  - on a fixture spanning a listed holiday, `etf_flow_window` with the empty
    default reports `ETF_FLOW_INPUT_MISSING`, while the same call given the
    loaded set is complete;
  - an unlisted closure fails closed;
  - the loader refuses an out-of-coverage date.
- **Isolation regressions.**
  - V5 recomputes to `95e43ee1...775a89`;
  - the PAD5 and PAD4-R5 namespaces reproduce unchanged;
  - `compileall` and `git diff --check` pass.

### Stopping rule

A successful implementation authorizes only `POSTP1-002V2A-T1`. A T1 review
PASS makes `POSTP1-001V2R1` dependency-satisfied, and satisfies the table
dependency in EPIC Y's RBT-006.

### Implementation Notes

**Implementation commit:** `52bbe12`
**Definition hash:** `2292388e4a91c1617275ac20ed9d6b45e4b9678525c020e1ccc6fc36a01d1710`
**Namespace:** `prospective_evidence/us_equity_market_closure_table_v1/`
**Independent review:** `POSTP1-002V2A-T1 COMPLETE / PASS`, 2026-09-30;
no review-fix commit. See the review outcome below for independently retrieved
sources, limitations and acceptance-criteria verification.
**Execution classification at implementation freeze:**
`US_EQUITY_MARKET_CLOSURE_TABLE_V1_READY_FOR_XHIGH_TICKET_REVIEW`

#### What was frozen

Three hash-bound files plus the twelve retrieved official source documents.

| File | SHA-256 over the file bytes |
| --- | --- |
| `us_equity_market_closure_table_v1_definition.json` | `0692e778...4456fe` |
| `closure_table.json` | `4a7a5a25...ee241d` |
| `source_index.json` | `f939b1d7...38ebd3` |

`definition_sha256` is the canonical-JSON digest of the definition with the
field excluded, computed mechanically by the same rule the rest of this
workstream uses. The definition binds the other two files by their byte hashes.

Nothing acquires anything at runtime. There is no worker, verifier, capability
object or origin authority, and the loader imports nothing from the closed
calendar proof-architecture lineage.

#### Coverage

`2023-01-01` through `2026-12-31`, all three venues sourced for every year.

**The 2028 target was not reachable.** The acceptance criterion is coverage
"through the last year for which all listing venues have officially published a
holiday schedule at freeze time". At freeze time (2026-09-29) only NYSE had
published beyond 2026:

- NYSE publishes 2026, 2027 and 2028 on its live hours-and-calendars page.
- Nasdaq publishes 2026. Its trading-calendar page links per-year calendars for
  2021-2026 only, and the `nasdaqtrader.com` per-year calendar URL returns no
  2027 document.
- Cboe publishes 2026. Its US equities holiday CSV serves the current year only
  and ignores a `year` query parameter; its live page shows a 2026 schedule
  only.

2027 and 2028 are therefore outside coverage, and the loader refuses any range
touching them rather than implying that a date in them was open. This is not a
retrieval gap inside coverage; it is the coverage rule applied to what the
venues have published. Extending coverage is a new frozen version once Nasdaq
and Cboe publish 2027.

#### Rows

41 rows, every one a Monday-to-Friday date.

| Year | Total | Scheduled holiday | Unscheduled closure |
| --- | --- | --- | --- |
| 2023 | 10 | 10 | 0 |
| 2024 | 10 | 10 | 0 |
| 2025 | 11 | 10 | 1 |
| 2026 | 10 | 10 | 0 |

Good Friday and Juneteenth are present in every covered year. The single
unscheduled closure is `2025-01-09`, the National Day of Mourning for former
President Jimmy Carter, confirmed independently from each venue's own
publication: Cboe carries it on its 2025 equities holiday schedule, Nasdaq
published Equity Trader Alert #2024-86, and the NYSE closure notice names NYSE
Arca Equities explicitly.

**Venue disagreements: none.** All three venues agree on all 41 dates, so no row
is `VENUE_DISAGREEMENT` and the loader refuses no in-coverage range on that
ground. An independent rule-based holiday computation reproduces all 40
scheduled holidays as a cross-check; it never replaces the sources.

Early closes are excluded and the rationale is frozen in the definition:
trading occurs on those days, the venues publish them separately from full-day
closures, and flow records exist for them.

#### Provenance

Each row carries, per venue, the publisher, document title, request URL, final
URL, the original publisher URL, the retrieval timestamp and the SHA-256 of the
retrieved bytes. The twelve retrieved documents are stored gzip+base64 under
`sources/`, so a reviewer re-hashes and re-parses them offline.

Live at freeze time: the NYSE hours-and-calendars page (2026), the Nasdaq
trading calendar (2026), the Cboe equities holiday CSV (2026), and the Nasdaq
Equity Trader Alert for the 2025 closure. Archived copies of the publishers'
own pages, each marked with its capture timestamp: NYSE 2023-2025, Nasdaq 2023,
2024 and 2025, Cboe 2023, 2024 and 2025, and the NYSE 2025 closure notice. No
third-party aggregator is cited.

The definition states that citations are audit aids and that the authority of
this table is the exact-hash review of the table itself.

#### Loader

`btc_predictor/research/us_equity_market_closures.py` exposes
`load_closures(start, end) -> frozenset[date]`. Every call re-reads and
re-verifies the definition, table and source index against their frozen hashes,
checks that the definition still binds the other two, validates every row, then
returns the closures inside the range. It refuses an out-of-coverage range, a
range containing a `VENUE_DISAGREEMENT` date, a disagreement summary that does
not match its rows, an inverted range, a `start`/`end` that is not exactly a
`datetime.date`, and any byte-level change to the namespace.

#### Validation

`btc_predictor/tests/test_us_equity_market_closures.py`, 145 deterministic
offline tests, all passing:

- every row is a covered weekday with all three venue statuses and complete
  per-venue citations that agree with the source index;
- every stored source file re-hashes to its recorded SHA-256 and decompresses
  to exactly the recorded byte count;
- every covered venue-year is cross-checked by re-parsing the stored official
  documents, plus the independent rule-based computation, plus a check that no
  early close leaked into the table;
- loader: exact set in coverage, refusal out of coverage, refusal on a
  synthetic `VENUE_DISAGREEMENT` date, refusal on a one-byte change to each of
  the three frozen files;
- owner-effect demonstration with `flow.py` unchanged: 5-day and 20-day windows
  spanning a listed holiday report `ETF_FLOW_INPUT_MISSING` with the empty
  default and are complete when given `load_closures(...)`; the 20-day window
  is shown to span two listed closures; an unlisted closure still fails closed
  with `flow_sum_usd` `None`, never zero.

Isolation regressions, all passing: `git status` shows only new files and
`git diff --stat` is empty, so no tracked file changed — no change to
`btc_predictor/features/flow.py`, to the 120-module worker universe, to any
frozen namespace, or to anything under `data/` or `research_artifacts/`. V5
recomputes to `95e43ee1...775a89` (376 passed, 2 pre-existing skips). The PAD5
namespace reproduces at `54675984...f483` (117 passed) and PAD4-R5 at
`b4168dc9...61c7` (201 passed), run in an exclusive `.venv312` CPython 3.12.14.
The flow regressions pass (99 passed). `compileall` and `git diff --check`
pass. The namespace fingerprint is byte-identical under `PYTHONHASHSEED`
0/1/8675309, from an alternate cwd, in fresh processes.

#### Safety and authorization result

Pre-data, zero observations. A successful implementation authorizes only
`POSTP1-002V2A-T1`. Collection remains **NOT AUTHORIZED**. `POSTP1-001V2R1`,
`POSTP1-003R3` and `POSTP1-004` remain **BLOCKED**; `POSTP1-001V2A-I2` remains
**SUPERSEDED**. BTC-019 is **UNTOUCHED** and its sealed sample unopened; Epic T
and EPIC Y are **UNCHANGED**. EPIC Y consumes this table only after the T1
review passes.

## POSTP1-002V2A-T1 review outcome

**Review date:** 2026-09-30
**Result:** `COMPLETE / PASS`
**Reviewed implementation:** `52bbe12`; documentation `34e7fcb`; base `d7d5a89`
**Reviewed definition:** `2292388e4a91c1617275ac20ed9d6b45e4b9678525c020e1ccc6fc36a01d1710`
**Review procedure:** `prompts/review_ticket.md`, independent exact-hash xHigh
**ticket** review, not a proof-architecture review. The implementation report,
stored-source cross-checks and existing tests were not treated as authorities.
The reviewer independently retrieved official publications, derived their date
sets, re-hashed the stored copies, and exercised the loader and unchanged flow
owner with separately constructed probes.
**Findings:** no P0–P3 defect. No review-fix commit was needed or created.
This documentation-only review-record commit changes no implementation,
test, frozen artifact, loader constant, worker module or scientific data.

### Official-source verification: all 41 rows, all three venues

Every scheduled date was checked against the complete published annual set,
not merely against another implementation-generated list. The three sets agree:
10 dates in 2023, 10 in 2024, 11 in 2025 including January 9, and 10 in 2026.
All 123 date/venue entries and their source-index citations were checked. All
12 stored gzip/base64 documents reproduce both their stored-file hashes and
their decompressed retrieved-byte hashes and lengths.

Sources below were retrieved independently during this review. Archive dates
are actual publisher-page capture times (UTC), not the review retrieval date.
Live sources were retrieved 2026-09-30.

| year / verified closures per venue | NYSE Arca | Nasdaq | Cboe BZX |
| --- | --- | --- | --- |
| 2023 / 10 | [NYSE Hours & Calendars](https://web.archive.org/web/20230225065047id_/https://www.nyse.com/markets/hours-calendars), **archived 2023-02-25 06:50:47**; all NYSE markets, including Arca Equities | [Nasdaq Trader Trading Calendar](https://web.archive.org/web/20230701184604id_/https://www.nasdaqtrader.com/Trader.aspx?id=calendar), **archived 2023-07-01 18:46:04** | [Cboe US Equities Holiday CSV](https://web.archive.org/web/20230330003200id_/https://www.cboe.com/us/equities/holidays/csv/), **archived 2023-03-30 00:32:00** |
| 2024 / 10 | [NYSE Hours & Calendars](https://web.archive.org/web/20230225065047id_/https://www.nyse.com/markets/hours-calendars), **archived 2023-02-25 06:50:47** | [Nasdaq Trader Trading Calendar](https://web.archive.org/web/20240515134932id_/https://www.nasdaqtrader.com/Trader.aspx?id=Calendar), **archived 2024-05-15 13:49:32** | [Cboe US Equities Holiday CSV](https://web.archive.org/web/20240119140539id_/https://www.cboe.com/us/equities/holidays/csv/), **archived 2024-01-19 14:05:39** |
| 2025 / 11 | [NYSE Hours & Calendars](https://web.archive.org/web/20230225065047id_/https://www.nyse.com/markets/hours-calendars), **archived 2023-02-25 06:50:47**, plus the NYSE January 9 announcement below | [Nasdaq Trader Trading Calendar](https://web.archive.org/web/20250915131421id_/https://www.nasdaqtrader.com/Trader.aspx?id=Calendar), **archived 2025-09-15 13:14:21**, plus the Nasdaq January 9 alert below | [Cboe US Equities Holiday CSV](https://web.archive.org/web/20250213212108id_/https://www.cboe.com/us/equities/holidays/csv/), **archived 2025-02-13 21:21:08**, already includes January 9; corroborating closure notice below |
| 2026 / 10 | [NYSE Holidays & Trading Hours](https://www.nyse.com/trade/hours-calendars), **live 2026-09-30** | [Nasdaq Trader Trading Calendar](https://www.nasdaqtrader.com/Trader.aspx?id=Calendar), **live 2026-09-30** | [Cboe US Equities Holiday CSV](https://www.cboe.com/us/equities/holidays/csv/), **live 2026-09-30** |

The independently verified full-day sets (month-day within each year) are:

- 2023: `01-02, 01-16, 02-20, 04-07, 05-29, 06-19, 07-04, 09-04, 11-23, 12-25`.
- 2024: `01-01, 01-15, 02-19, 03-29, 05-27, 06-19, 07-04, 09-02, 11-28, 12-25`.
- 2025: `01-01, 01-09, 01-20, 02-17, 04-18, 05-26, 06-19, 07-04, 09-01, 11-27, 12-25`.
- 2026: `01-01, 01-19, 02-16, 04-03, 05-25, 06-19, 07-03, 09-07, 11-26, 12-25`.

January 9, 2025 was independently verified for each venue:

- NYSE: [NYSE's December 30 announcement on its parent's investor-relations
  site](https://web.archive.org/web/20241230201900id_/https://ir.theice.com/press/news-details/2024/The-New-York-Stock-Exchange-Will-Close-Markets-on-January-9-to-Honor-the-Passing-of-Former-President-Jimmy-Carter-on-National-Day-of-Mourning/),
  **archived 2024-12-30 20:19:00**, explicitly includes NYSE Arca Equities
  among all NYSE Group equity/options markets closing January 9. This is the
  exchange's own announcement published by its parent ICE, **an official
  publication, not an aggregator** (`NOT_A_DEFECT`). A nyse.com-hosted notice
  also exists: [NYSE Regulation January 2, 2025 memo, RM-25-01](https://www.nyse.com/publicdocs/nyse/markets/american-options/rule-interpretations/2025/National_Day_of_Mourning_20250102.pdf),
  **live**, confirms the same closure in its options-specific guidance; it
  supplements, rather than replaces, the explicit equity-market announcement.
- Nasdaq: [December 30, 2024 National Day of Mourning alert](https://www.nasdaqtrader.com/TraderNews.aspx?id=ETA2024-87),
  **live**, confirms its US equities/options markets closed January 9.
  The publisher itself displays alert `#2024-86` at the `ETA2024-87` URL;
  the title/URL difference is not a mis-citation (`NOT_A_DEFECT`).
- Cboe: [C2024123101 National Day of Mourning notice](https://cdn.cboe.com/resources/schedule_update/2025/Cboe-to-Observe-National-Day-of-Mourning-on-Thursday-January-9-2025.pdf),
  **live**, explicitly closes BZX and the other Cboe US equities exchanges
  for every trading session January 9; the 2025 CSV independently agrees.

Nine of the 12 independently retrieved sources are byte-identical to their
stored decompressed copies. Three live responses differ only in non-calendar
content: Cboe's CSV generation timestamp, and Nasdaq's Incapsula nonce / hidden
ASP.NET markup. The published dates, labels and closure announcement are
unchanged; the frozen stored hashes still all match (`NOT_A_DEFECT`).

### Completeness and schedule-revision searches

For each of 2023, 2024, 2025 and 2026, the reviewer searched publisher-scoped
NYSE/ICE, Nasdaq Trader and Cboe notices using the year and combinations of
`full-day closure`, `unscheduled closure`, `emergency closure`, `market-wide`,
`markets will be closed` and `National Day of Mourning`. NYSE's
[market-status history](https://www.nyse.com/market-status/history) and
[trader-update history](https://www.nyse.com/trader-update/history), and
[Nasdaq's Trader Alert archive](https://www.nasdaqtrader.com/Trader.aspx?id=archiveheadlines&cat_id=2)
were also inspected. These history pages use dynamic listings; the reviewer
does **not** claim an exhaustive downloaded NYSE/Nasdaq notice census.

Cboe's own public yearly notice listings were inspected directly, including
titles and incident descriptions: [schedule updates](https://www.cboe.com/us/equities/notices/data/schedule_update/2023/)
contain 27/26/26/12 notices for 2023/2024/2025/2026 respectively (**91**);
[system notices](https://www.cboe.com/us/equities/notices/data/system/2023/)
contain 29/40/26/14 respectively (**109**). The corresponding `/2024/`,
`/2025/` and `/2026/` listings were all retrieved. No additional full-day
closure was found. Certification-environment outages, weekend circuit-breaker
tests, moments of silence, routing self-help and intraday/single-symbol
incidents were checked and do not imply an all-venues full-day closure.
The sole additional day is January 9, 2025. The Cboe August 14, 2024
[Labor Day correction](https://cdn.cboe.com/resources/schedule_update/2024/Correction-Cboe-Holiday-Reminder-Modified-Trading-Hours-on-Monday-September-2-2024.pdf)
changes options-session details, not the September 2 BZX full-day closure.

Later independently retrieved annual captures reproduce the same full-day
date sets; NYSE/Nasdaq annual schedules intentionally need the separate
January 9 announcement in 2025:

| venue | year checked | later official-page capture (UTC) | result |
| --- | --- | --- | --- |
| NYSE Arca | 2023 | [2023-09-03 11:54:22](https://web.archive.org/web/20230903115422id_/https://www.nyse.com/markets/hours-calendars) | 10/10 scheduled dates unchanged |
| NYSE Arca | 2024 | [2024-12-01 17:14:42](https://web.archive.org/web/20241201171442id_/https://www.nyse.com/markets/hours-calendars) | 10/10 scheduled dates unchanged |
| NYSE Arca | 2025 | [2025-12-08 03:46:50](https://web.archive.org/web/20251208034650id_/https://www.nyse.com/markets/hours-calendars) | 10/10 scheduled dates unchanged; January 9 separately verified |
| Nasdaq | 2023 | [2023-11-06 00:31:40](https://web.archive.org/web/20231106003140id_/http://www.nasdaqtrader.com/trader.aspx?id=calendar) | 10/10 unchanged |
| Nasdaq | 2024 | [2024-11-08 17:11:06](https://web.archive.org/web/20241108171106id_/https://nasdaqtrader.com/trader.aspx?id=Calendar) | 10/10 unchanged |
| Cboe BZX | 2024 | [2024-10-09 00:04:13](https://web.archive.org/web/20241009000413id_/https://www.cboe.com/us/equities/holidays/csv/) | 10/10 unchanged |
| Cboe BZX | 2025 | [2025-12-22 11:34:51](https://web.archive.org/web/20251222113451id_/https://www.cboe.com/us/equities/holidays/csv/) | 11/11 unchanged, including January 9 |
| Cboe BZX | 2026 | [2026-03-10 21:09:11](https://web.archive.org/web/20260310210911id_/https://www.cboe.com/us/equities/holidays/csv/) versus live September 30 | 10/10 unchanged |

Archive limitation: CDX exposed **no later 2023 Cboe equities CSV capture**.
October 2 and December 2 Hours & Holidays captures were retrieved, but their
client-rendered holiday data were not captured; they are not asserted to be
later complete annual schedules. Instead, later publisher notices were read:
[May 29](https://cdn.cboe.com/resources/schedule_update/2023/Cboe-Holiday-Reminder-Modified-Trading-Hours-on-Monday-May-29-2023.pdf)
(C2023050800), [June 19](https://cdn.cboe.com/resources/schedule_update/2023/Cboe-Holiday-Reminder-Modified-Trading-Hours-on-Monday-June-19-2023.pdf)
(C2023053002), [July 4](https://cdn.cboe.com/resources/schedule_update/2023/Cboe-Holiday-Reminder-Modified-Trading-Hours-on-Monday-July-3-and-Tuesday-July-4-2023.pdf)
(C2023061301, also independently retrieved as an
[archived 2023-06-21 04:24:02 capture](https://web.archive.org/web/20230621042402id_/https://cdn.cboe.com/resources/schedule_update/2023/Cboe-Holiday-Reminder-Modified-Trading-Hours-on-Monday-July-3-and-Tuesday-July-4-2023.pdf)),
[September 4](https://cdn.cboe.com/resources/schedule_update/2023/Cboe-Holiday-Reminder-Closed-on-Monday-September-4-2023.pdf)
(C2023081401), [November 23](https://cdn.cboe.com/resources/schedule_update/2023/Cboe-Holiday-Reminder-Modified-Trading-Hours-on-Thursday-November-23-and-Friday-November-24.pdf)
(C2023110201) and [December 25](https://cdn.cboe.com/resources/schedule_update/2023/Cboe-Holiday-Reminder-Modified-Trading-Hours-on-Christmas-and-New-Year-s-Day.pdf)
(C2023120401). These confirm every closure after Good Friday in the March
CSV; the April 7 reminder was also checked in the official notice index.
The complete 2023 annual set is independently verified from the March CSV;
no date mismatch or subsequent revision was found.

### Coverage-end verdict

**2026-12-31 is correct for this freeze.** This conclusion uses publications
offered **before** September 29/30, not only today's pages:

- [Nasdaq Trader, archived 2026-09-24 12:14:27](https://web.archive.org/web/20260924121427id_/https://www.nasdaqtrader.com/Trader.aspx?id=Calendar):
  2026 US equities/options schedule, year-calendar links 2021–2026, no 2027
  US calendar offered. The archive index for the official 2027 annual-PDF URL
  also has no capture through September 30.
- [Cboe Hours & Holidays, archived 2026-09-01 05:02:53](https://web.archive.org/web/20260901050253id_/https://www.cboe.com/about/hours):
  US equities page offers only its 2026 equities holiday schedule and CSV.
  A navigation link to the 2027 Risk Management Conference is not a calendar.
- NYSE already offered 2027 in its December 2025 capture and 2026–2028 on its
  live page. Nasdaq/Cboe publisher-scoped searches found no other published
  2027 US equities schedule at freeze time.

The absence of a jointly published 2027 schedule is an inference from the
archived publisher offerings and notice searches, not a claim that archive
absence alone proves nonexistence. The all-three-venues coverage criterion
therefore stops at 2026. **2027 flow windows need a new frozen, reviewed V2
table before use.** A subsequently announced 2026 emergency closure likewise
requires an amendment; the owner must fail closed, never zero-fill it.

### Exact hashes, scope and determinism

Own canonical-JSON/SHA-256 code, without loader helpers, reproduced the
definition hash above and all three file-byte anchors:

| frozen file | independently recomputed SHA-256 |
| --- | --- |
| `us_equity_market_closure_table_v1_definition.json` | `0692e778a8a20e87cfa9b7c40b0d1af37b201e870d448d683ee467b7124456fe` |
| `closure_table.json` | `4a7a5a25d19ead02619e83af6dd99574372450a08d1daac17973947911ee241d` |
| `source_index.json` | `f939b1d70da2f0543e19c73dcba96471c39735a369c159d4ead1041d7b38ebd3` |

For each JSON, remove only `definition_sha256`, serialize with sorted keys,
ASCII, no NaN, compact `(',', ':')` separators, and hash; the checked-in file
also reproduces sorted indent-2 ASCII plus one trailing newline. Table and
source-index canonical digests respectively reproduce
`76eb9dee41328194249af81a14295c68f5cb965b5c733de2e0d1c377b346727b` and
`bd044ce76176a7960a63c10a3fa974e2a0bc2ff3dcb6babf348babedce6fc8a7`.
The sorted `(relative_path, SHA256(file_bytes))` namespace fingerprint is
`604ac4e03eff1632c5bb351d0b871007bfb58ccfc45681991ea44a882da6d129`
in fresh processes at `PYTHONHASHSEED=0/1/8675309` and from `/tmp`.

`git diff --name-status --diff-filter=MDRT d7d5a89 52bbe12` is empty;
the implementation adds exactly 18 files. `git diff --name-status 52bbe12
34e7fcb` lists only the three documentation files. Existing `flow.py`, the
120-module worker universe, every pre-existing frozen namespace, `data/` and
`research_artifacts/` are untouched. Independent V5/PAD5/PAD4-R5 recomputation
and namespace reproduction preserve respectively `95e43ee1...775a89`,
`54675984...f483` and `b4168dc9...61c7`.

### Independent loader, flow-owner and frozen-text probes

| probe | observed result |
| --- | --- |
| Full in-coverage load | exact 41-element immutable `frozenset[date]` |
| Inclusive `2023-01-01` and `2026-12-31` singleton ranges | accepted; empty because neither is a listed closure |
| Inclusive listed-date endpoints, `2024-01-01..2024-01-15` | both closures included |
| Range crossing either coverage boundary | `ClosureTableError` |
| `start > end` | `ClosureTableError` |
| String / `None` inputs | `ClosureTableError` |
| Naive start `datetime` / UTC-aware end `datetime` | `ClosureTableError`; exact `date` type is required despite subclassing |
| Synthetic July 4 venue disagreement inside / outside range | range containing it refuses; range excluding it succeeds |
| One changed byte in each of definition / table / source index | each separately refuses the file-byte hash, using scratch copies only |

AST/source inspection confirms standard-library-only imports, no failed
calendar/PAD imports, no network client or network access. A separate fixture
with constant USD 17 flows per publication day, ending January 14, 2025 and
spanning the Carter closure, gives:

- Empty default: both 5-day and 20-day windows are incomplete with
  `ETF_FLOW_INPUT_MISSING`, `flow_sum_usd=None`.
- `load_closures(...)`: both complete, sums USD 85 and USD 340 respectively.
- Remove an unlisted January 13 observation: both still fail closed with
  `ETF_FLOW_INPUT_MISSING` and `None`, never zero.

Every 5-/20-day trailing flow window evaluated on dates from 2024-01-11
through the 2026-H1 holdout end 2026-06-30 was checked against coverage.
The earliest 20-day lookback reaches **2023-12-13**, safely inside V1.
This satisfies RBT-006's table-coverage prerequisite, not its remaining
RBT-003/RBT-005 dependencies or any backtest-result gate.

Early-close exclusion is correct: official venue schedules separately show
trading on these days, and the review inspected [Farside Investors' own
Bitcoin ETF flow table](https://farside.co.uk/bitcoin-etf-flow-all-data/),
**live**, for actual records on 2024-07-03 (USD -20.5m aggregate), 2024-11-29
(USD +320.0m) and 2024-12-24 (USD -338.4m). This corroborates flow existence
only; it is not exchange-closure authority and no scientific dataset was
ingested. Omitting those real publication days would alter the flow owner.

The frozen definition explicitly contains: citations as audit aids with
exact-hash review as authority; the amendment/no-in-place-edit rule and
unlisted-closure fail-closed behavior; the early-close rationale; and the
all-venues-closed / `VENUE_DISAGREEMENT` refusal rule. All are consistent with
the owner scoping decision and research policy V2 section 5.

### Validation and disposition

All tests used `.venv312` **CPython 3.12.14**, exclusively and sequentially.
Temporary roots were created with `mktemp -d` under `/tmp`, outside the repo
tree and on the same filesystem (device 2096). Review commands:

```text
.venv312/bin/python -m pytest -q btc_predictor/tests/test_us_equity_market_closures.py btc_predictor/tests/test_flow_features.py --basetemp=/tmp/postp1-t1-review-Tmas2u/pytest-flow
185 passed (145 focused T1 + 40 flow-owner regressions)
.venv312/bin/python -m pytest -q btc_predictor/tests/test_etf_calendar_replay_verified_evidence.py -k 'persisted_namespace_reproduces_exactly or failed_r5_namespace_still_reproduces_unchanged' --basetemp=/tmp/postp1-t1-review-Tmas2u/pytest-pad5
2 passed, 115 deselected
.venv312/bin/python -m pytest -q btc_predictor/tests/test_etf_calendar_isolated_scientific_worker_r5.py -k 'persisted_namespace_reproduces_exactly or the_failed_r4_namespace_still_reproduces_untouched' --basetemp=/tmp/postp1-t1-review-Tmas2u/pytest-pad4-r5
2 passed, 199 deselected
.venv312/bin/python -m pytest -q btc_predictor/tests/test_reference_composite_v5.py btc_predictor/tests/test_etf_flows.py --basetemp=/tmp/postp1-t1-review-Tmas2u/pytest-v5
31 passed
.venv312/bin/python -m compileall -q btc_predictor etf_calendar_worker
git diff --check
```

**220 tests passed**, zero executed-test skips; compileall and diff checks
pass. Independent scratch `hashes`, `fingerprint`, `revisions` and `probes`
programs also pass. The full suite was **NOT RUN**; this review changes only
documentation, and the focused/relevant regression and required exact
namespace reproductions passed. No tests were added, weakened or changed.

All T1 acceptance criteria are satisfied. `POSTP1-001V2A-T1` is
**COMPLETE / PASS**; `POSTP1-002V2A-T1` is **COMPLETE / PASS**.
`POSTP1-001V2R1` is **NOT STARTED / DEPENDENCY-SATISFIED**.
EPIC Y RBT-006's table dependency is satisfied, but RBT-006 remains
**BLOCKED** on RBT-003 and RBT-005. Recommended next dependency-satisfied
tickets: **POSTP1-001V2R1**, plus **RBT-001 / RBT-004** in EPIC Y.

Safety invariants are unchanged: **observations = 0; real Stage-B = NO;
collection = NOT AUTHORIZED; POSTP1-003R3 and POSTP1-004 = BLOCKED;
POSTP1-001V2A-I2 = SUPERSEDED; BTC-019 = UNTOUCHED, sealed sample unopened;
Epic T = UNCHANGED.** The PASS certifies only this exact closure-table
constant and satisfies the stated dependencies; it certifies no retired
calendar architecture, corpus successor, collector or strategy outcome.

## POSTP1-001V2A-T2 — `FREEZE_US_EQUITY_MARKET_CLOSURE_TABLE_V2`

**Status:** `COMPLETE / PASS — POSTP1-002V2A-T2 INDEPENDENT EXACT-HASH xHIGH
TICKET REVIEW (2026-12-19): re-review 2 PASS WITH NON-BLOCKING FINDINGS at
definition 070ad1d8...48b5e5a; N1-N3 fixed in tests (90b6002), focused check
PASS`
**Authorized by:** owner ruling Q15: extend the closure table now, so that
R1 binds the successor directly and the corpus is frozen once
**Implementation effort:** high
**Required review:** `POSTP1-002V2A-T2`, an independent exact-hash xHigh
ticket review
**Namespace:** `prospective_evidence/us_equity_market_closure_table_v2/`
(new)
**Owner module:** `btc_predictor/research/us_equity_market_closures_v2.py`
(new)

### Scope

A new version of the closure table, never an edit of T1:
- **T1 stays as it is.** T1's module and namespace are unchanged. EPIC Y,
  including RBT-006's frozen code, keeps consuming T1.
- **The same contract as T1.** T2 follows T1's acceptance criteria for
  venues, content, provenance, freezing, the amendment rule and the
  owner-effect demonstration. Only coverage differs.

### Acceptance criteria

- **Coverage.**
  - **The span:** from `2023-01-01` through the last year for which NYSE
    Arca, Nasdaq and Cboe BZX have all officially published a holiday
    schedule at freeze time. It must reach at least 2027.
  - **If a venue has not published:** when any venue has not published 2027
    at implementation time, the ticket is BLOCKED until it does. Dates are
    never inferred from another venue, an aggregator or a rule.
- **Continuity with T1.** The 2023-2026 rows equal T1's rows, which a test
  checks. Any unscheduled closure since T1's freeze on 2026-09-29 is checked
  against each venue's own publications. If a check establishes a
  difference in the overlap, T2 stops and the owner rules before it
  freezes (R1 fifth revision, R4-5).
- **Successors.** R1 uses T2 and any later version under
  `CLOSURE_TABLE_SUCCESSOR_RULE_V1` (R1 ruling Q18) and
  `CLOSURE_TABLE_RELEASE_LEDGER_V1` (R1 ruling Q22). T2 is the ledger's
  genesis entry. A later extension must reproduce the rows of its epoch's
  baseline and of the earlier extensions in that epoch, and pass its own
  exact-hash review. An in-coverage correction is an amendment with its own
  ticket and a new epoch, whose baseline it becomes (R1 ruling Q26).
- **Everything else as T1:**
  - one row per venue;
  - a disagreement refuses;
  - citations, with retrieved copies hashed and stored;
  - canonical JSON, a mechanically computed `definition_sha256`, and a
    loader that verifies the bytes;
  - reproduction under three hash seeds, another working directory and a
    fresh process;
  - the owner-effect tests.
- **Isolation.**
  - T1's namespace and module are byte-identical.
  - V5, PAD5 and PAD4-R5 reproduce.
  - No file under `data/` or `research_artifacts/` changes, and no frozen
    EPIC Y file changes.

### Stopping rule

A successful implementation authorizes only `POSTP1-002V2A-T2`. A T2 review
PASS satisfies R1's table dependency. R1 binds T2's exact hash.

### Implementation Notes

**Implementation commit:** `050d75f`, with the guard update `8b2a048`
**Definition hash:** `e3bb136ced1b10f92401bc44751d7dee1ab8b9169ece78878fe78c9325dbf057`
**Namespace:** `prospective_evidence/us_equity_market_closure_table_v2/`
**Owner module:** `btc_predictor/research/us_equity_market_closures_v2.py`
**Execution classification at implementation freeze:**
`US_EQUITY_MARKET_CLOSURE_TABLE_V2_READY_FOR_XHIGH_TICKET_REVIEW`

#### What was frozen

Three hash-bound files, plus fifteen stored official source documents: V1's
twelve, copied byte-for-byte, and three new ones for 2027.

| File | SHA-256 over the file bytes |
| --- | --- |
| `us_equity_market_closure_table_v2_definition.json` | `eda96d46...65a5da` |
| `closure_table.json` | `69d551e8...ed01cd8` |
| `source_index.json` | `adb2d6ad...235019` |

`definition_sha256` is the canonical-JSON digest of the definition with the
field excluded, by V1's rule. The definition binds the other two files by their
byte hashes, and binds V1 as its predecessor: V1's definition hash and all three
V1 file hashes.

#### Coverage

`2023-01-01` through `2027-12-31`, with all three venues sourced for every
year. The sources for 2027 were retrieved on 2026-12-18:

| Venue | Source | Years it lists |
| --- | --- | --- |
| NYSE Arca | NYSE "Holidays & Trading Hours", live | 2026, 2027, 2028 |
| Nasdaq | Nasdaq's own holiday-schedule page, through the Internet Archive's 2026-12-14 capture | 2026, 2027 |
| Cboe BZX | Cboe US equities holiday CSV, live | 2026, 2027 |

2028 is published by NYSE alone, so it stays outside coverage and the loader
refuses it.

**Why Nasdaq is an archived copy.** Nasdaq's live page serves its table only to
an interactive browser and refused every automated client tried: `curl` and the
fetch tool. The `nasdaqtrader.com` calendar URL that V1 cited now redirects
there. Its last archived captures, of 2026-11-01 to 11-03, still showed 2026
only. The 2026-12-14 capture is of Nasdaq's own page, which V1's archived-source
rule permits, and the definition states the reason.

#### Rows

There are 51 rows:
- **V1's 41**, 2023-2026, carried unchanged as exact JSON objects, citations
  included;
- **ten for 2027**, all `SCHEDULED_HOLIDAY` and `ALL_VENUES_CLOSED`.

| Date | Weekday | NYSE | Nasdaq | Cboe |
| --- | --- | --- | --- | --- |
| 2027-01-01 | Friday | New Year's Day | New Year's Day | New Year's Day |
| 2027-01-18 | Monday | Martin Luther King, Jr. Day | MLK, Jr. Day | Martin Luther King Jr. Day |
| 2027-02-15 | Monday | Washington's Birthday | Presidents Day | Presidents' Day |
| 2027-03-26 | Friday | Good Friday | Good Friday | Good Friday |
| 2027-05-31 | Monday | Memorial Day | Memorial Day | Memorial Day |
| 2027-06-18 | Friday | Juneteenth National Independence Day | Juneteenth | Juneteenth Observed |
| 2027-07-05 | Monday | Independence Day | Independence Day (Observed) | Independence Day Observed |
| 2027-09-06 | Monday | Labor Day | Labor Day | Labor Day |
| 2027-11-25 | Thursday | Thanksgiving Day | Thanksgiving Day | Thanksgiving Day |
| 2027-12-24 | Friday | Christmas Day | Christmas Eve | Christmas Day Observed |

Each venue's wording is kept verbatim in `source_name_in_document`. For
2027-12-24 Nasdaq writes "Christmas Eve" with status Closed; NYSE and Cboe
write the observed Christmas Day.

**No venue disagreements:**
- **2027:** the three venues agree on all ten dates, and the independent
  rule-based computation reproduces them.
- **2026 continuity:** each 2027 document also lists exactly V1's ten 2026
  closures, so no unscheduled 2026 closure is known at freeze time.

**Out of scope:**
- **Early closes and extended sessions,** as in V1. This covers NYSE Arca's
  overnight session and Nasdaq's Global Trading Session.
- **The NYSE 2027 table's footnotes,** which say when NYSE Arca's overnight
  session resumes around a holiday. They change no full-day closure.

#### Parsers

The tests re-parse every stored document. Two of the three 2027 documents
changed format since V1, so they have new parser versions in the test module.
V1's parsers are unchanged.

| Format | Source | Change |
| --- | --- | --- |
| `NYSE_HOURS_CALENDAR_HTML_V2` | NYSE | Footnote markers are now `<sup>` digits glued to the dates, as in "Friday, March 26<sup>3</sup>". V2 strips them, then applies V1's parser. A test shows V1's parser refuses the new page. |
| `NASDAQ_COM_HOLIDAY_SCHEDULE_HTML_V1` | Nasdaq | One (holiday, date, status) table per year. |
| `CBOE_EQUITIES_HOLIDAY_CSV_V1` | Cboe | V1's parser, unchanged. |

#### Loader

`btc_predictor/research/us_equity_market_closures_v2.py` exposes
`load_closures(start, end) -> frozenset[date]`. It mirrors V1's loader line for
line, with V2's anchors and coverage. It is self-contained and reads nothing
from V1. It also exposes V1's version and definition hash as
`PREDECESSOR_TABLE_VERSION` and `PREDECESSOR_DEFINITION_SHA256`, for
information only.

#### Validation

`btc_predictor/tests/test_us_equity_market_closures_v2.py` has 199
deterministic offline tests, all passing. It carries every V1 test adapted to
V2, plus:
- **V1 untouched:** V1's own frozen anchors still verify.
- **The predecessor binding:** the definition binds V1 exactly.
- **Carried unchanged:** every V1 row is carried by exact JSON equality, and
  every V1 source by equal index entry and equal stored bytes.
- **The new sources:** only the three 2027 sources are new, one per venue.
- **The loaders agree** over V1's whole coverage.
- **2026 continuity:** each 2027 document lists exactly V1's 2026 closures.
- **2028** is NYSE's alone and refuses.
- **The 2027 rows** are the ten agreed closures.
- **The parsers:** the NYSE page needs the V2 parser.
- **Nasdaq's archived copy:** the source is a capture of Nasdaq's own page.
- **The definition** records the scope, the consumers and the successor
  rule.
- **The owner effect:** a 2027 flow window over Good Friday fails closed
  with the empty default, completes with V2, and V1 refuses its coverage.

**Isolation regressions,** all passing:
- **The diff:** `git status` shows only new files, so V1's namespace and
  module are byte-identical, and nothing under `data/`, `research_artifacts/`
  or a frozen EPIC Y path changed.
- **V5, the corpus and ETF flows:** 407 passed with 2 known skips, and V5
  recomputes to `95e43ee1...775a89`.
- **PAD5 subset:** 5 passed. **PAD4-R5:** 2 passed.
- **Checks:** `compileall` and `git diff --check` pass.

**Determinism:**
- **The build:** the namespace was rebuilt from scratch in three separate
  roots under `PYTHONHASHSEED` 0, 1 and 8675309, from another working
  directory, and its fingerprint `931a81ad...9f67993f` matched each time.
- **The loader** returns identical output in fresh processes run from
  `/tmp`.
- **The builder:** `~/rbt105_scratch/postp1/t2/build_t2.py` is a scratch
  aid, not committed, as with V1.

**The full suite:** full suite 18 at `050d75f` gave 9,948 passed and 2 failed. Both failures
were EPIC Y V1 frozen-code guards (`test_research_backtest_runner`,
`test_research_backtest_diagnosis`), which compare every loaded
`btc_predictor` module with the frozen commit `2be45ad`. The new loader
postdates that commit. The owner ruled on 2026-12-19 to add each EPIC X
module to both guards' post-freeze lists, as `holdout_collect` was, rather
than generalize the guards. Each guard still asserts that a listed module
is absent from the frozen commit. Commit `8b2a048` makes that change; the
T2 module and both complete guard modules then gave 355 passed. **Full
suite 19 at `8b2a048`: 9,950 passed, 3 skipped, 1 xfailed, 0 failed**.

#### Review-fix 1 (2026-12-19), after POSTP1-002V2A-T2 review 1

These fixes supersede the hashes above. The current frozen anchors are:

| Item | SHA-256 |
| --- | --- |
| Definition (canonical JSON digest) | `c73b40bf3bcced85a906379b7657ab83c6781f966bfc1d81af46fbb17cc1983e` |
| `us_equity_market_closure_table_v2_definition.json` | `dcd865d5...b701e15` |
| `closure_table.json` | `6b547e29...6376277` |
| `source_index.json` | `eea11568...c68543` |

**Commits:**
- `1ea934d`: T2-1 to T2-3, in the namespace, the loader's anchors and the
  tests;
- `4376812`: T2-4, in the documents.

**T2-1, the post-V1 notice check.** An exchange can announce a closure
separately and leave its annual schedule unchanged, as NYSE and Nasdaq did for
2025-01-09. So each venue's official notice channel was checked from V1's
freeze (2026-09-29) through this freeze (2026-12-19). The evidence is stored in
the namespace as 28 `CONTINUITY_NOTICE_CHECK` sources, recorded in the
definition's `continuity_notice_check`:

| Venue | Channel and evidence | Closures announced |
| --- | --- | --- |
| NYSE | All 218 Trader Updates published in the window, in one response from the API behind NYSE's notices page. The "trading to be suspended" notices concern individual bonds. | Thanksgiving: 2026-11-26. Christmas and New Year: 2026-12-25 and 2027-01-01. |
| Nasdaq | Every Equity Trader Alert from ETA2026-54 (2026-09-26) through ETA2026-80. ETA2026-55, a gap before the window with no archived copy, and ETA2026-80, the end of the sequence, return Nasdaq Trader's not-found page. | ETA2026-69, Thanksgiving: 2026-11-26. ETA2026-79, Christmas and New Year: 2026-12-25 and 2027-01-01. |
| Cboe | Its holiday CSV, which lists unscheduled closures as well: the 2025 edition stored for V1 lists 2025-01-09. The 2026-12-18 edition lists exactly V1's ten 2026 closures. | None beyond the scheduled ones |

ETA2026-79 misprints the New Year closure as "Friday, January 1, 2026". Friday
1 January falls in 2027, the closure the table lists; the definition records
this. No unscheduled closure is known at freeze time, so no owner ruling was
needed.

**The tests** re-derive this from the stored bytes:
- **NYSE:** the complete response, every notice inside the window, exactly the
  two holiday closure notices, and the dates their bodies announce.
- **Nasdaq:** every alert is the alert it claims to be, and the two not-found
  pages are the not-found page.
- **Closure dates:** only the two reminders announce closures, and their
  dates resolve the misprint explicitly.
- **Cboe:** its CSV carries unscheduled closures.
- **A control:** the same detectors flag V1's stored 2025-01-09 notices.

**T2-2, the Nasdaq tests:**
- **The parser** is scoped to the "U.S. Stock Market Holiday Schedules" heading
  and to each `<h2>` year heading, and it asserts each row's year, as V1's
  Nasdaq parser does. A relabelled heading, or a missing U.S. heading, refuses.
- **The identity test** checks the stored page's canonical link, its `og:url`
  and `og:title`, and its footer credit "Nasdaq, Inc."

**T2-3, the publisher:** the 2027 Nasdaq page's publisher is `Nasdaq, Inc.
(Nasdaq.com)`, as its footer credits.

**T2-4, the handoff summaries:** the "Next EPIC X tasks" row and CURRENT_STATE's
next-ticket field now name the closure table V2 as R1's `market_holidays`
owner. The PAD5 decision entry naming V1 is historical and stays as written.

**Validation:**
- **Tests:** the 233 V2 tests and V1's 145 pass.
- **Determinism:** the rebuilt namespace reproduces byte for byte under
  `PYTHONHASHSEED` 0, 1 and 8675309, from another working directory, with
  fingerprint `2f1b2486...087223ef`.
- **Isolation:** V1, `data/` and `research_artifacts/` are untouched. V5, the
  corpus and ETF flows give 407 passed with 2 skips, PAD5 5 passed and PAD4-R5
  2 passed, and V5 is `95e43ee1...775a89`.
- **Full suite 20 at `4376812`:** 9,984 passed, 3 skipped, 1 xfailed, 0 failed.

#### POSTP1-002V2A-T2 re-review 1 (2026-12-19): FAIL, and review-fix 2

**The re-review.** It ran in the same Codex session, at `93e34f6`.
- **What reproduced:** the four hashes and all 43 sources. The rows' only
  change was the 2027 Nasdaq publisher.
- **FIXED:** T2-2, T2-3 and T2-4.
- **PARTLY FIXED:** T2-1. NYSE's notice evidence was accepted as sound.

The re-review's findings:

| Id | Severity | Finding |
| --- | --- | --- |
| R1-1 | P2, blocking | Cboe was still checked only through its annual CSV. Its separate notice listings, the schedule updates and system notices V1's review inspected, were not stored. |
| R1-2 | P2, blocking | A not-found ETA2026-80 does not establish the end of Nasdaq's sequence, since ETA2026-55 returns the same page in mid-sequence. An official alert index is needed. |
| R1-3 | P3 | The notice tests selected bodies by headline, so a closure written into an ordinary notice would escape. The NYSE extractor missed "will close" wording, the union in the Carter control hid that, and Nasdaq dates were read from headlines. |
| R1-4 | P3 | The Nasdaq schedule parser could drop a dated row with a missing status. |
| R1-5 | P3 | These notes mistyped the source-index hash suffix. The suffix is `c68543`, now corrected above. |

No owner questions.

**Review-fix 2,** commit `8b99c4b`:

| Item | SHA-256 |
| --- | --- |
| Definition (canonical JSON digest) | `070ad1d89e392e9cb0f19fcd5b27b37ca1d4f52c55f4a73d85e26f54848b5e5a` |
| `us_equity_market_closure_table_v2_definition.json` | `c6a4b268...21ae7fd` |
| `closure_table.json` | `6b547e29...6376277` (unchanged) |
| `source_index.json` | `250bbf9e...1f9372` |

- **R1-1, Cboe:**
  - **What is stored:** Cboe's 2026 U.S. Equities schedule-update and
    system-notice listings, as `cboe_schedule_updates_2026` and
    `cboe_system_notices_2026`, retrieved 2026-12-19.
  - **What they name in the window:** the scheduled holidays only. Those are
    the 2026-11-10 Thanksgiving reminder, for 2026-11-26 closed and
    2026-11-27 early close, and the 2026-12-04 Christmas and New Year
    reminder, for 2026-12-25 and 2027-01-01. The system notices concern
    email, a Reg SHO message dissemination issue, a planned disaster-recovery
    failover and the 23x5 launch.
- **R1-2, Nasdaq:**
  - **What is stored:** Nasdaq Trader's 2026 Equity Trader Alert Index, as
    `nasdaq_eta_index_2026`. It is the archive page's own JSON-RPC call,
    `BL_NewsListing.GetArchiveHeadlinesPageData`, a POST whose body and
    referer are recorded.
  - **The endpoint:** its newest alert is ETA2026-79, of 2026-12-15, so
    ETA2026-80 was not yet published.
  - **The gap:** it lists ETA2026-55 as published 2026-09-24, a TRF software
    notice before the window; only its page is withdrawn.
  - **The pages:** each alert page's publication header agrees with the
    index. ETA2026-54 was published 2026-09-22; its headline's
    2026-09-26 is a testing date.
- **R1-3, the notice tests:**
  - **Scope:** every notice body in the window is now scanned for full-day
    closure clauses: the NYSE parents and their nested updates, every Nasdaq
    alert page, and every Cboe subject and message.
  - **Wording:** "be closed on", "close markets on" and "remain closed on".
  - **Year-less dates** are resolved from the notice's own publication date.
  - **Results:** the announced dates must be exactly 2026-11-26, 2026-12-25
    and 2027-01-01. Nasdaq dates come from the publication header and must
    agree with the index.
  - **Controls:** the Carter control asserts each venue's detector on its
    own, NYSE's "January 9" included. A synthetic body-only closure is
    caught.
- **R1-4, the parser:** a dated row in the Nasdaq.com parser must have the
  (holiday, date, status) shape.

**Validation:**
- **Tests:** the 238 V2 tests and V1's 145 pass.
- **Mutation probes:** each is caught: a closure inserted into an ordinary
  NYSE body, into a Nasdaq alert page, and into a Cboe system notice; a moved
  Nasdaq publication header; a changed index endpoint; and a schedule row
  missing its status.
- **Determinism:** the rebuilt namespace reproduces under the three seeds,
  with fingerprint `413d0a6c...63beaad5`.
- **Isolation:** unchanged. 407 passed with 2 skips, PAD5 5 passed, PAD4-R5
  2 passed, V5 `95e43ee1...775a89`.
- **Full suite 21 at `8b99c4b`:** 9,989 passed, 3 skipped, 1 xfailed, 0
  failed.

#### POSTP1-002V2A-T2 re-review 2 (2026-12-19): PASS WITH NON-BLOCKING FINDINGS

In the same Codex session, at `7e9e9b7`. **Every T2 acceptance criterion is
MET for this exact hash:**
- **The definition:** `070ad1d89e392e9cb0f19fcd5b27b37ca1d4f52c55f4a73d85e26f54848b5e5a`.
- **The files:** `c6a4b268...21ae7fd`, `6b547e29...6376277` and
  `250bbf9e...1f9372`.

The other results:
- **The prior findings:** R1-1, R1-2, R1-3 and R1-5 are FIXED. R1-4 is
  PARTLY FIXED; see N3 below. T2-1 to T2-4 are fixed overall.
- **The notice census:** NYSE's 218 notices with 4 nested updates;
  Nasdaq's index of 79 entries, ending at ETA2026-79; and Cboe's 19 schedule
  updates and 24 system notices. Across them, the only full-day closures
  announced in the window are 2026-11-26, 2026-12-25 and 2027-01-01, all
  listed.
- **Reproduction:** all 46 sources verify, and all 50 namespace files
  reproduce under the three seeds.

The non-blocking findings, all P3 and CONFIRMED:

| Id | Finding |
| --- | --- |
| N1 | The notice-clause pattern misses some explicit wording, such as "will close all equity markets on". No closure is missed in the frozen notices. |
| N2 | The Cboe test does not reconcile each listing with its stated `alerts_count`, so a truncated listing would pass. The stored responses reconcile. |
| N3 | The Nasdaq.com parser skips a dated row with a blank or unrecognized status, as it does an early close. The stored capture's statuses are all recognized. |

All three concern what the tests would catch in a future replacement
capture. None touches the frozen namespace or the loader.

#### POSTP1-002V2A-T2 focused check (2026-12-19): PASS — T2 DONE

The owner chose to fix N1-N3 before closing. Commit `90b6002` changes only the
test module:
- **N1:** the closure wording now also covers "close ... markets on", "will
  close on", "remain closed on" and "closed for trading on".
- **N2:** each Cboe listing must match its `alerts_count`, and the Nasdaq
  index must list every 2026 alert.
- **N3:** a dated Nasdaq row's status must be Closed or an early-close time.

There are 246 V2 tests. The same Codex session checked the fixes at
`90b6002`:
- **Verdict:** **PASS**. N1, N2 and N3 are FIXED, with no new findings.
- **No false matches:** the broader wording finds no new match across all
  stored notices.
- **The frozen artifact is unchanged:** the namespace and loader are
  byte-identical. The definition is still
  `070ad1d89e392e9cb0f19fcd5b27b37ca1d4f52c55f4a73d85e26f54848b5e5a`, and all
  46 sources and 50 namespace files reproduce.

**T2 is DONE.** `POSTP1-002V2A-T2` has PASSED, so `POSTP1-001V2R1`'s table
dependency is satisfied. R1 binds this exact definition hash as the genesis of
its release ledger. Collection remains NOT AUTHORIZED.

#### Safety and authorization result

- **Data:** pre-data, with zero observations.
- **What it authorizes:** a successful implementation authorizes only
  `POSTP1-002V2A-T2`. Its PASS satisfies `POSTP1-001V2R1`'s table dependency.
- **Collection** remains NOT AUTHORIZED.
- **BTC-019** is UNTOUCHED and its sealed sample unopened.
- **Unchanged:** Epic T, EPIC Y and V1.

### POSTP1-002V2A-T2 review 1 (2026-12-19): FAIL

A fresh Codex session reviewed the exact checkout `c8d6f24`.
- **What reproduced:** the four frozen hashes, all fifteen stored sources,
  the ten 2027 dates with all 30 venue labels, the build under three seeds,
  isolation, the owner effect and the successor rules.
- **The criteria:** every T2 acceptance criterion is MET except continuity
  with T1.

| Id | Severity | Finding |
| --- | --- | --- |
| T2-1 | P2, blocking | **Continuity checked annual schedules only.** T1's own Carter control shows that NYSE and Nasdaq announced the 2025-01-09 closure separately, leaving their annual schedules unchanged. T2 records no dated check of each venue's official notices from T1's freeze through T2's. Closure needs that evidence, and an owner ruling if it shows a difference. |
| T2-2 | P3 | **The Nasdaq tests check too little.** The archive-identity test passes with the publisher replaced, and the new parser ignores the year heading. V1's parser scopes to the U.S. heading and asserts each row's year. |
| T2-3 | P3 | **The Nasdaq publisher attribution:** the stored page establishes Nasdaq.com and credits "Nasdaq, Inc."; it does not establish the LLC as publisher. |
| T2-4 | P3 | **Two handoff summaries still name V1** as R1's table: the "Next EPIC X tasks" text and CURRENT_STATE's next-ticket field. |

No owner questions. **Disposition:** each finding is fixed as a distinct
commit, then re-reviewed. The notices were checked on 2026-12-19 and show no
unscheduled closure (Implementation Notes, review-fix 1).

## POSTP1-001V2R1 — `CORRECT_AND_REFREEZE_PROSPECTIVE_INTEGRATION_CORPUS_V2_R1`

**Status:** `DONE 2027-01-01 — CERTIFIED AT 6ca0c63c...be249fc BY POSTP1-002V2R1 (COMPLETE /
PASS: re-review 2 PASS WITH NON-BLOCKING FINDINGS; XR1-R2-1 P3 accepted at this hash as a named
residual). History: design brief proposed 2026-12-17; owner rulings
D1-D4 2026-12-17 (each the recommended option); design review FAIL
2026-12-17 (DR1-DR6 P1, DR7-DR8 P2); owner rulings Q1-Q4 2026-12-17 (each the
recommended option); revised design written 2026-12-17 with one new
owner question, Q5; owner ruling Q5 2026-12-17 (new R1 wiring); design
re-review 1 FAIL 2026-12-17 (RR1-RR8 P1, RR9 P2; three owner questions);
owner rulings Q6-Q8 2026-12-17 (each the recommended option); second
revision written 2026-12-17; design re-review 2 FAIL 2026-12-17 (R2-1..R2-6
P1, R2-7 P2; four owner questions); owner rulings Q9-Q12 2026-12-17 (each
the recommended option); third revision written 2026-12-17; design
re-review 3 FAIL 2026-12-17 (R3-1..R3-6 P1, R3-7 P2; three owner questions);
owner rulings Q13-Q15 2026-12-17 (each the recommended option; Q15 adds
POSTP1-001V2A-T2 as a dependency of the implementation); fourth revision
written 2026-12-17; design re-review 4 FAIL 2026-12-18 (R4-1..R4-4 P1, R4-5..R4-6
P2; owner questions); owner rulings Q16-Q19 2026-12-18 (each the recommended
option); fifth revision written 2026-12-18; design re-review 5 FAIL
2026-12-18 (R5-1..R5-4 P1, R5-5 P2; three owner questions); owner rulings
Q20-Q22 2026-12-18 (each the recommended option); sixth revision written
2026-12-18; design re-review 6 FAIL 2026-12-18 (R6-1..R6-5 P1; owner
questions); owner rulings Q23-Q26 2026-12-18 (each the recommended option);
seventh revision written 2026-12-18; design re-review 7 FAIL 2026-12-18
(R7-1..R7-3 P1, R7-4 P2; one owner question); owner ruling Q27 2026-12-18
(the recommended option); eighth revision written 2026-12-18; design
re-review 8 FAIL 2026-12-18 (R8-1..R8-3 P1; two owner questions); owner
rulings Q28-Q29 2026-12-18 (each the recommended option); ninth revision
written 2026-12-18; design re-review 9 FAIL 2026-12-18 (R9-1..R9-2 P1; no
owner questions); tenth revision written 2026-12-18; design re-review 10
PASS WITH NON-BLOCKING FINDINGS 2026-12-18 (R10-1 P2, resolved in the design
text): DESIGN FINAL; POSTP1-002V2A-T2 PASS 2026-12-19; implementation started
2026-12-21 in five stages, each with a focused review (owner ruling Q30); stage
1 implemented 2026-12-21 (682eed7); stage 1 review FAIL, fixed through seven re-reviews;
re-review 7 PASS WITH NON-BLOCKING FINDINGS (S1R7-1 P3 fixed): STAGE 1 CLOSED;
stage 2 implemented 2026-12-21 (72fea6c); stage 2 review FAIL (S2-1..S2-3 P1,
S2-4..S2-6 P2; two owner questions); owner rulings Q32-Q33; fixed 2026-12-22
(40c5953); stage 2 re-review 1 FAIL (S2R1-1..S2R1-2 P1, S2R1-3..S2R1-4 P2,
S2R1-5 P3; no owner questions); fixed (fbabd3a); stage 2 re-review 2 FAIL
(S2R2-1..S2R2-2 P1, S2R2-3 P2; no owner questions); fixed (f28e8eb); stage 2
re-review 3 FAIL (S2R3-1 P2, S2R3-2 P3; no owner questions); fixed (31057dd); stage 2
re-review 4 PASS 2026-12-22: STAGE 2 CLOSED; owner rulings Q34-Q36 for stage 3;
owner rulings Q37-Q42 2026-12-25; stage 3 implemented 2026-12-25 (10461c9); stage 3
review FAIL (S3-1..S3-6 P1, S3-7..S3-10 P2; two owner questions); owner rulings
Q43-Q44; fixed (44438a1); stage 3 re-review 1 FAIL (S3R1-1..S3R1-4 P1,
S3R1-5..S3R1-8 P2, S3R1-9 P3; no owner questions); fixed (20293be); stage 3 re-review 2 FAIL
(S3R2-1..S3R2-3 P1, S3R2-4..S3R2-5 P2; no owner questions); fixed (185a810); stage 3
re-review 3 FAIL (S3R3-1..S3R3-3 P1, S3R3-4 P2; no owner questions); fixed (28f650d); stage 3
re-review 4 FAIL (S3R4-1..S3R4-2 P1, S3R4-3 P2; no owner questions); fixed 2026-12-26 (fc7409b);
stage 3 re-review 5 FAIL (S3R5-1..S3R5-2 P2; no owner questions); fixed (8d26cd3); stage 3
re-review 6 FAIL (S3R6-1..S3R6-3 P2; no owner questions); fixed (9f0618a); stage 3
re-review 7 FAIL (S3R7-1 P1, S3R7-2 P2; no owner questions); fixed (8612744); stage 3
re-review 8 FAIL (S3R8-1 P2; no owner questions); fixed (5f3db13); stage 3 re-review 9
FAIL (S3R9-1 P1; one owner question); owner ruling Q45 (refuse when first read); fixed (e698f6c); stage 3 re-review 10 FAIL (S3R10-1 P1; no owner questions); fixed (31c1d67); stage 3
re-review 11 FAIL (S3R11-1..S3R11-2 P1; no owner questions); fixed (1769049); stage 3
re-review 12 FAIL (S3R12-1 P1, S3R12-2 P2; no owner questions); fixed (fbfcbe1);
stage 3 re-review 13 FAIL (S3R13-1..S3R13-3 P1; no owner questions); fixed (3edcc9f);
stage 3 re-review 14 FAIL (S3R14-1..S3R14-2 P1, S3R14-3 P2; no owner questions);
fixed (2103d38); stage 3 re-review 15 FAIL (S3R15-1 P1; no owner questions); owner ruling Q46 (review
scope bound to the isolation invariant); fixed (7de3e09); stage 3 re-review 16 stopped by a content flag, its log
showing S3R16-1..S3R16-2 (P1); fixed (7a93060); new-session independent review FAIL
(S3N1-1 P1, S3N1-2..3 P2, S3N1-4 P3; Q46 invariant PASS; no owner questions); fixed
(3eea944); focused re-review PASS: stage 3 CLOSED 2026-12-26; full suite 24 1 failed (EPIC Y guard),
ruling Q50, fixed (0556f28); rulings Q47-Q49 (synthetic roster; stage 4 split 4a/4b; ETF windows
fixed at origin); full suite 25 PASS (6eba853); stage 4a implemented (cbb5237); focused review FAIL (S4R1-1..S4R1-5 P1, S4R1-6..S4R1-9 P2); owner rulings Q51-Q52 (one shared epoch id; unplanned records audited); fixed (6c464a7); re-review 1 FAIL (S4R2-1..S4R2-3 P1, S4R2-4..S4R2-6 P2; no owner questions); fixed (bf72b8e); re-review 2 FAIL (S4R3-1..S4R3-3 P1, S4R3-4..S4R3-5 P2); owner ruling Q53 (an unsettled date's record is audited and supplies no values); fixed (c5522c4); re-review 3 FAIL (S4R4-1..S4R4-2 P1, S4R4-3 P2, S4R4-4 P3; no owner questions); fixed (945a18c); re-review 4 FAIL (S4R5-1 P2; no owner questions); fixed (19545a2); re-review 5 FAIL (S4R6-1 P2; no owner questions); fixed (453d2e7); re-review 6 FAIL (S4R7-1 P2; no owner questions); fixed (45894ce); re-review 7 PASS: stage 4a CLOSED 2026-12-28; full suite 26 PASS (be08f56); stage 4b implemented (94ec7eb); focused review FAIL (S4B-1..S4B-4 P1, S4B-5..S4B-6 P2; no owner questions); fixed (a6ebcb7); re-review 1 FAIL (S4B-R1-1..S4B-R1-3 P1; no owner questions); fixed (afeba6e); re-review 2 FAIL (S4B-R2-1..S4B-R2-3 P1, S4B-R2-4 P3; no owner questions); fixed (7384453); re-review 3 stopped (usage limit, then a content flag; its log showed S4B-R3-1..S4B-R3-2); fixed (3e0660e); new-session review FAIL (N1-N2 P1, N3-N7 P2, N8 P3); owner ruling Q54 (constants and defaults bound by value); fixed (adfdb97); re-review 1 FAIL (NR1-1 P1, NR1-2..NR1-3 P2, NR1-4..NR1-5 P3; no owner questions); fixed (5d941b1); re-review 2 FAIL (NR2-1..NR2-2 P1, NR2-3 P2, NR2-4 P3); owner ruling Q55 (a named trusted bootstrap); fixed (3413e62); re-review 3 FAIL (NR3-1..NR3-2 P1, NR3-3 P3; no owner questions); fixed (ea5f9ec); re-review 4 FAIL (NR4-1 P1, NR4-2..NR4-3 P2, NR4-4 P3; no owner questions); fixed (8fb0ca7); re-review 5 FAIL (NR5-1..NR5-2 P1; no owner questions); fixed (11ce842); re-review 6 FAIL (NR6-1..NR6-2 P1, NR6-3 P3; no owner questions); fixed (56f7cde); re-review 7 stopped by a service flag, its log found NR7-1 (P1); fixed (a57424c); fresh-session re-review 8 FAIL (NS2-1..NS2-2 P1, NS2-3 P2, NS2-4..NS2-5 P3; no owner questions); fixed (87e5086); re-review 9 FAIL (NS2R1-1..NS2R1-3 P1, NS2R1-4 P2; no owner questions); fixed (580a9f2); re-review 10 FAIL (NS2R1R2-1..NS2R1R2-2 P1, NS2R1R2-3 P2, NS2R1R2-4 P3); owner ruling Q56 (Q54's boundary: what can vary); fixed (09fbf58); re-review 11 FAIL (NS2R1R3-1 P2, NS2R1R3-2 P3; no launch variation found; no owner questions); fixed (4798f01); re-review 12 FAIL (NS2R1R4-1 P1, NS2R1R4-2 P2, NS2R1R4-3 P3; no owner questions); fixed (c0d8908); re-review 13 FAIL (NS2R1R5-1 P2, NS2R1R5-2 P3; no owner questions); fixed (fd86671); re-review 14 FAIL (NS2R1R6-1 P2, NS2R1R6-2 P3; no owner questions); fixed (bd267c5); re-review 15 FAIL (NS2R1R7-1 P2; no owner questions); fixed (8725e65); re-review 16 FAIL (NS2R1R8-1 P2; no owner questions); fixed (51c0898); re-review 17 PASS: stage 4b CLOSED 2026-12-30; full suite 27 PASS (0936a3f); owner rulings Q57-Q58 (a two-tier acceptance graph; stage 5 split into 5a and 5b); stage 5a implemented (a6241bd); focused review FAIL (S5A-1..S5A-4 P1, S5A-5..S5A-9 P2); owner ruling Q59 (an unclassifiable stop slot with the quorum met is NOT_EVALUABLE, REQUIRED_INPUT_MISSING); fixed (1e5c053); re-review 1 FAIL (S5A-R1-1..S5A-R1-2 P1, S5A-R1-3..S5A-R1-4 P2; no owner questions); fixed (0ffda5a); re-review 2 FAIL (S5A-R2-1 P1, S5A-R2-2..S5A-R2-3 P2, S5A-R2-4 P3; no owner questions); fixed (6157f6a); re-review 3 FAIL (S5A-R3-1 P2; no owner questions); fixed (95c1667); re-review 4 PASS WITH NON-BLOCKING FINDINGS (S5A-R4-1 P3; no owner questions); fixed (37247f5); full suite 28 PASS (24447dd); STAGE 5a CLOSED 2026-12-30; stage 5b plan and owner ruling Q60 (acceptance graph persisted whole, compact); stage 5b implemented (42f841b); focused review 1 FAIL (S5B-1..8); owner rulings Q61-Q63; fixes d1a328a..9efcd54; re-review 1 FAIL (S5B-R1-1..8); owner ruling Q64 (fix, then bound the witnesses); fixed (537c17b..5932c1c); re-review 2 FAIL (S5B-R2-1..4); fixed (fe9c0ea); re-review 3 PASS: stage 5b review complete; FROZEN at `2b2d0a22...0650c7b9` (4d27ee5); full suite 29 PASS (4004271); exact-hash review 1 (POSTP1-002V2R1) FAIL (XR1-1..XR1-3, XR1-4 found while verifying); owner rulings Q65-Q66 (both tiers' records persisted; tier 2's sizing inputs only); fixed (b4fad54..493accf); REFROZEN at `1d96c72b...915ecc19` (c930cfb); full suite 30 PASS (568f24a); re-review 1 FAIL (XR1-R1-1 P1, XR1-R1-2 P2, XR1-R1-3 P3; no owner questions); fixed (060f5c7..a610256); REFROZEN at `6ca0c63c...be249fc` (31b2956); full suite 31 PASS (d82126b); re-review 2 PASS WITH NON-BLOCKING FINDINGS (XR1-R2-1 P3); owner decision: XR1-R2-1 accepted at this hash; DONE 2027-01-01`
**Dependencies:** POSTP1-002V2A-T1 PASS (`US_EQUITY_MARKET_CLOSURE_TABLE_V1`
at `2292388e...1d1710`), satisfied for the design. Under owner ruling Q15,
`POSTP1-002V2A-T2` PASS is also required before R1's implementation
freezes, since R1 binds the T2 table: satisfied 2026-12-19, at definition
`070ad1d89e392e9cb0f19fcd5b27b37ca1d4f52c55f4a73d85e26f54848b5e5a`.
**Implementation effort:** high
**Required review:** an independent exact-hash xHigh review of the new corpus
hash.
**Owner modules:** a new
`btc_predictor/research/prospective_integration_corpus_v2_r1.py`. It reuses
`prospective_integration_corpus.py`, `prospective_source_integrity.py`,
`us_equity_market_closures.py` and the correct parts of
`prospective_integration_corpus_v2.py` unchanged.
**Artifacts:** a new `prospective_evidence/prospective_integration_corpus_v2_r1/`

The failed V2 candidate `488251df...0ec0b6d` and the certified V1
`8915d991...fbfac7d7` stay immutable lineage. Neither is edited or rehashed.

### The findings this corrects

POSTP1-002V2 numbered five findings. The record that unblocked this ticket
counts seven, because finding 4 bundles separate defects. This brief treats
them as eight items, so none is lost:

| Item | POSTP1-002V2 finding | Defect in V2 |
| --- | --- | --- |
| F1 | 1 | `market_holidays` has no owner; V2 kept the empty default |
| F2 | 2 | `_resolve_point_in_time` picks the greatest `revision` integer, not V1's latest-available revision |
| F3 | 3 | an observation's quality status is asserted; its source evidence is checked only for existence |
| F4a | 4 | the 8/8 metric matrix is declared (`"replayable": "YES"`), never executed |
| F4b | 4 | regime, setup, action and eligibility outputs are caller-authored and pass slot replay unchecked |
| F4c | 4 | stop classification is caller-supplied, not rerun |
| F4d | 4 | a paired sizing opportunity can pass with no bound reference, portfolio or scientific input record |
| F5 | 5 | the semantic diff compares owner labels only, so an ETF five-day lookback moved to six passes |

### The corrections proposed

- **F1 — the closure table owns `market_holidays`.** A new child binds
  `US_EQUITY_MARKET_CLOSURE_TABLE_V1` by its hash.
  - The ETF owner's evaluability, expected evidence and replay pass
    `load_closures(window)` as `market_holidays`.
  - A window outside the table's coverage, 2027 onward, refuses. A closure
    missing from the table fails closed through the flow owner, as the
    table's frozen amendment rule says.
  - The "unowned `market_holidays` default" boundary is retired.
- **F2 — V1's revision rule, for every series.** Among the revisions with
  `available_at` at or before the decision, select the one with the latest
  `available_at`, as V1's CVD selector does. Two distinct records sharing
  that `available_at` refuse, and so do two distinct records under one
  revision identity. The revision integer is identity only, never order.
  - The "same-timestamp revision resolution" boundary becomes a refusal.
- **F3 — quality is derived, never asserted.** Every source observation binds
  the V1 acquisition and completeness records its source family requires.
  - Replay resolves them, runs V1's own source-integrity verifiers on them,
    and derives the observation's status.
  - A qualifying status without its evidence refuses, and so does a status
    differing from the derived one. Adverse statuses are derived the same
    way.
- **F4 — an executable metric replay, per metric family.**
  - **The five daily metrics:** replay reruns each track's authoritative
    owner on the slot's resolved, replayed inputs. Those owners are regime,
    the four setup detectors, `TRADE_ACTION_COMPARISON_OWNER_V1`,
    `TRADE_ELIGIBILITY_COMPOSITE_OWNER_V1` and `INITIAL_POSITION_SIZE`.
    - A persisted output must equal the rerun output. An output is never
      taken as asserted (F4b).
    - Universe, comparability and denominator membership are computed by
      applying V1's own metric contracts to the rerun outputs and the
      evaluability replay.
  - **The three stop metrics:** V1's `classify_stop_event` is rerun on the
    bound raw-provider and reference evidence. A supplied classification
    must equal it (F4c).
  - **Risk size:** a paired sizing opportunity binds both reference
    evaluations, both portfolio states and every scientific input, and the
    sizing owner is rerun (F4d).
  - **The closure matrix is a result** (F4a): each metric's replay is run on
    the acceptance graph. Mutation tests show each replay refuses tampered
    evidence. A metric counts as replayable only when its replay ran and
    agreed.
- **F5 — drift is measured on the owners themselves.** The semantic diff
  binds two things for every scientific owner the corpus invokes:
  - each owner module's source digest at the certified V1 commit;
  - a mechanically extracted table of its material constants: lookbacks,
    windows, thresholds and versions.

  Any difference refuses the build. The ETF lookback moved from five to six
  must refuse, as a named test.

### Decisions for the owner

1. **D1 — the drift baseline for F5.** Recommended: both the owner source
   digests at the certified V1 commit and the material-constant table. Any
   change to a scientific owner's source is then drift, even one the table
   does not name.
2. **D2 — rerun, not read back, for F4.** Recommended: every metric's
   universe, comparability and denominator rest on owners rerun in replay,
   never on recorded outputs.
3. **D3 — a design review before code.** Recommended: an independent xHigh
   review of this design before implementation, as EPIC X's architecture
   decisions had.
4. **D4 — the count.** Confirm the reading of "all seven findings" as the
   eight items above.

### Unchanged by this ticket

Every certified science stays as V1 froze it. That covers providers and
sources, acquisition semantics, the 33 features, cadences, the PIT rule,
warmup predicates, regime and setup definitions, the stop taxonomy,
portfolio, action, eligibility and sizing semantics, and every Stage-B
metric, threshold, direction and role. Observations stay 0, and
collection stays NOT AUTHORIZED. POSTP1-003R3 and POSTP1-004 stay blocked
until this corpus is certified. BTC-019 stays terminal and its sealed
sample unopened. Epic T is unchanged.


### POSTP1-001V2R1 owner rulings on the design (2026-12-17)

The owner chose the recommended option on each decision:
1. **D1 — the drift baseline:** each scientific owner module's source digest
   at the certified V1 commit, and the mechanically extracted material
   constants. Any change refuses.
2. **D2 — replay reruns the owners.** Each metric's universe,
   comparability and denominator rest on owners rerun in replay, never on
   recorded outputs.
3. **D3 — a design review before code:** an independent xHigh review of
   this brief comes before any implementation.
4. **D4 — the count:** "all seven findings" are read as the eight items F1,
   F2, F3, F4a-F4d and F5.

Next: the design's independent review.

### POSTP1-001V2R1 design review (2026-12-17): FAIL

An independent Codex xHigh review, report-only, in a new session, at
`11ea2b7`. The design accounts for all five POSTP1-002V2 findings, and the
closure table supplies the missing `market_holidays` authority. D1-D4 are
coherent in intent. The design is blocked before code by these findings, all
CONFIRMED with synthetic probes:

| Id | Severity | Finding |
| --- | --- | --- |
| DR1 | P1 | **F3:** V1 supplies persisted acquisition and completeness verifiers only for CoinGecko attempts, CVD and Kraken liquidations. Raw OHLCV, funding, basis, open interest, ETF flow and AUM, generic series and perp volume have schemas and timing rules but no equivalent. Each family needs an admission and completeness contract, binding the value, identity and effective availability to the replayed source result. |
| DR2 | P1 | **F4:** the daily owners cannot be rerun from V2's records. They need inputs V2 does not persist: prior smoothed state, reset histories, trigger and confirmation timestamps, track geometry and risk/reward. The action and eligibility owners name V1 contract dictionaries, not callable compositions. Sizing's arguments need provenance, and the reference identities need a replay interface. |
| DR3 | P1 | **The stop metrics:** V2 does not establish the control state in force at the bar. A refused `STOP_MOVE` counts as an installer. A correct classifier rerun can still use the wrong stop. |
| DR4 | P1 | **F2:** V1 has no universal revision rule. CVD and market cap pick the latest `available_at` and refuse a winning tie. ETF flow orders by `(available_at, revision, provider)`. Generic series break ties by revision. OHLCV is immutable, and the derivatives selector returns every PIT-eligible row. A cross-family tie refusal would narrow certified inputs. |
| DR5 | P1 | **Canonical bars:** the derivation cutoff, which makes a daily or weekly bar exist or not, is declared but never replayed. A late final hour can leave a bar complete. |
| DR6 | P1 | **D1:** "the certified V1 commit" needs a fixed tree, the post-review `946e393`. Direct owner digests and constants miss delegated semantics, such as sizing's tolerance from `quant.arrays`. The effective first-party scientific dependency set, configuration, and numeric runtime need binding. |
| DR7 | P2 | **F1:** the flow owner defaults its endpoint to the latest available flow date, so an omitted newest row yields a complete earlier window. The endpoint, the full lookback walk and the fund universe need a frozen rule. |
| DR8 | P2 | **Numeric context:** each invoked owner's Decimal context and the numerical environment need pinning. Acceptance tests should assert exact refusal reasons. |

**Owner questions from the review:**
1. Per-family source admission and revision rules, and the capture census.
2. The ETF window's endpoint and fund universe, and coverage across 2027.
3. The daily composition paths, and the reference-evaluation interface.
4. The drift scope: confirming `946e393`, the effective dependency boundary,
   configuration, and numeric runtime.

**Disposition:** the brief is revised after the owner's answers, then
re-reviewed. No code is written.

### POSTP1-001V2R1 owner rulings on the design review's questions (2026-12-17)

The owner chose the recommended option on each question:
1. **Q1 — source admission and revisions: each family keeps its own rule.**
   - R1 freezes, per family, the selection its certified owner already
     implements: native keys, candidate admission, winning ties,
     duplicates, and how adverse revisions stay visible. No new
     cross-family refusal is made.
   - For a family without a V1 completeness verifier, the expected set
     comes from the family's frozen cadence schedule, as a capture census.
     An absent expected observation is missing and fails closed. That is
     recorded as completing a missing contract, not as a science change.
2. **Q2 — the ETF window is anchored to the trading schedule.**
   - The endpoint is the most recent completed US trading session before
     the decision date, from the closure table, never the surviving rows.
     If that session's flow is not available by the decision time, the
     window is missing and fails closed.
   - The fund universe is the flow owner's frozen fund list.
   - A window reaching past the table's coverage refuses until a new table
     version is frozen and reviewed.
3. **Q3 — the daily composition is frozen from the owners.**
   - The wiring of `TRADE_ACTION_COMPARISON_OWNER_V1` and
     `TRADE_ELIGIBILITY_COMPOSITE_OWNER_V1` comes from V1's contract text
     and the Phase-1 owners' public functions.
   - Every input the owners need is persisted: prior state, reset
     histories, timestamps, geometry.
   - A choice the contracts genuinely leave open is listed in the revised
     brief for the owner's ruling, never invented.
   - References replay through an interface bound to the separately frozen
     reference contract's hash: synthetic identities in acceptance,
     authorized identities only later.
4. **Q4 — the drift check binds `946e393` and the scientific closure.**
   - `946e393`, the post-review certified V1 tree, is the baseline.
   - The check binds the static first-party import closure of every invoked
     scientific owner in `btc_predictor`, excluding I/O, command-line and
     the corpus modules themselves, and the configuration and data files
     they read.
   - It also binds a pinned numeric runtime, `.venv312`'s Python and NumPy,
     and a pinned Decimal context.
   - T1 and the new R1 adapters are bound by their own hashes.

Next: the revised brief, addressing DR1-DR8 under these rulings, then its
re-review.

### POSTP1-001V2R1 revised design (2026-12-17, after review 1)

This revises the brief under the owner's rulings D1-D4 and Q1-Q4. It
addresses each design-review finding. Where it differs, it replaces the
original proposals for F2-F5.

**DR4 and Q1 — each family keeps its certified selection.** R1 freezes one
selection row per source family, taken from its certified owner, and applies
it unchanged:

| Family | Native key | Certified selection, applied as is |
| --- | --- | --- |
| `spot_perp_cvd` | market side, UTC hour | complete revisions only; the latest `available_at`; a tie at the winning instant refuses (V1 CVD selector) |
| `btc_market_cap` | scheduled date | the latest `available_at` on the scheduled required date; a winning tie refuses (V1 market-cap selector) |
| `etf_flows` | fund, observation date | the greatest `(available_at, revision, provider)` at or before the decision (`flow._flow_revision_sort_key`) |
| generic macro and on-chain series | series, observation time, provider | ranked by `available_at`, then `revision`, both descending (`latest_generic_series_available_at`) |
| `derivatives_*`, `spot_perp_volume_participation` | the raw table's primary key | every row with `available_at` and observation time at or before the decision, aggregated by the derivatives owner; rows are immutable under their key |
| `raw_provider_ohlcv` | the raw table's primary key | immutable; canonical bars are derived as DR5 specifies |
| `liquidations` | UTC day | V1's 24-hour Kraken completeness census |

- **Adverse records stay visible:** an adverse revision or status is never
  displaced before its family's admission rule has applied.
- **No cross-family rule:** R1 adds no tie or duplicate rule of its own.

**DR1 and Q1 — admission and completeness per family.**
- **Families with a V1 verifier:** CoinGecko attempts, CVD and Kraken
  liquidations are replayed through V1's own `prospective_source_integrity`
  verifiers.
- **Every other family:** a capture census defines the expected set from
  the family's frozen cadence schedule. Each expected observation is either
  present and admitted, or missing, which fails closed. An admitted
  observation's value, identity and effective `available_at` are bound to
  the replayed source result, never to a free scalar. This completes a
  missing contract, as ruled; no science moves.

**DR7 and Q2 — the ETF window.**
- **The endpoint** is the most recent completed US trading session before
  the decision date, from the closure table. It never comes from the
  surviving rows.
- **The window:** the full 5- and 20-publication-day walk back from that
  endpoint uses the table, lower boundary included. A missing session's
  flow fails closed.
- **The funds:** the fund universe and the AUM evidence are the flow
  owner's frozen fund list and its AUM rule.
- **Coverage:** a window reaching past the table's coverage refuses.

**DR2, DR3 and Q3 — the daily composition and the stop metrics.**
- **Persisted owner inputs.** Every input a daily owner consumes is a
  persisted, replayed record: prior smoothed state or its legitimate
  initialization, reset histories, trigger and confirmation timestamps,
  track geometry and risk/reward, the pending order, the next eligible
  execution bar, and the lifecycle state before the slot.
- **Sizing provenance.** Sizing's NAV, risk fraction, entry price, stop
  distance and cap are reconstructed from the track's state, configuration
  and rerun outputs. Permission comes from the rerun eligibility owners.
- **References** replay through an interface bound to V1's
  reference-evaluation contract hash. Synthetic identities are used in
  acceptance; authorized identities come only later.
- **The stop in force (DR3)** is the control track's latest verified state
  at or before the bar's start, chosen from the slot chronology, with the
  event's and the state's tracks equal. The installer is the latest
  accepted lifecycle event that actually changed the stop. A refused
  `STOP_MOVE` installs nothing and advances nothing.
- **The classifier** is rerun on the current and exact prior hourly
  provider OHLC, the lifecycle direction, and the track and divergence
  context. The three stop metrics' membership uses the control anchor and
  keeps gap overlap.
- **The membership predicates.** Executable universe, comparability and
  denominator predicates, one per metric, run over a complete scheduled
  slot census. A comparison's outcome never controls membership. The
  acceptance graph shows inclusion and exclusion for each metric.
- **The composition owner is an open choice, for the owner.** The
  action-chain owners are composed callably today only by EPIC Y's entry
  and management composers (RBT-004 and RBT-005, reviewed, frozen by
  RBT-006's preregistration). See question Q5 below.

**DR5 — canonical bars are rederived.** Every daily or weekly bar a decision
uses, current or historical, is rederived. `build_canonical_market_bars`
runs over its resolved 24 or 168 constituent hours, with the derivation
cutoff bound to the consuming decision or historical derivation. The
emitted bar, or its absence, must match. The tests cover the exact cutoff, a
just-late hour, a missing hour, mixed providers, and a later decision that
cannot fill a closed slot.

**DR6 and Q4 — the drift boundary.**
- **The baseline:** `946e393`.
- **What is bound:**
  - the static first-party import closure of every invoked scientific
    owner, excluding I/O, command-line and corpus modules, each by file
    digest;
  - the configuration and data files they read;
  - the material constants, extracted mechanically, with runtime values
    where relevant;
  - the pinned runtime: `.venv312`'s Python and NumPy.
- **Separately anchored:** T1 and the new R1 adapters and predicates, by
  their own hashes, all material to the new corpus hash.
- **Named tests:** the ETF lookback moved from five to six, and a change
  to a transitive dependency's tolerance, each refusing.

**DR8 — numeric determinism.**
- **One frozen Decimal context** for every owner invocation, construction
  and replay alike, separate from the corpus statistics' own context.
- **Reproduction:** fresh processes, three hash seeds, another working
  directory, permuted input order and altered ambient contexts.
- **Refusal reasons:** each refusal test asserts the exact reason, and no
  test can pass by raising its own expected exception.

**V2's six acceptance obligations** carry forward alongside these items. The
acceptance fixture's identity is independent of the final parent digest, so
no hash cycle forms.

**Open question for the owner:**
5. **Q5 — the composition owner.** Bind EPIC Y's reviewed entry and
   management composers, frozen at RBT-006's preregistered commit `2be45ad`,
   as the action and eligibility composition? Or write R1's own wiring from
   V1's contract text?
   - **Binding them:** this reuses reviewed code, but makes an EPIC Y
     artifact part of EPIC X's authority.
   - **New wiring:** this keeps EPIC X self-contained, but writes and
     reviews a second composition.

### POSTP1-001V2R1 owner ruling on Q5 (2026-12-17)

**Q5 — the composition owner: new R1 wiring.** The owner chose the
recommended option. R1 writes its own action and eligibility composition from
V1's frozen contract text and the Phase-1 owners' public functions. EPIC X
stays self-contained, as AGENTS.md separates EPIC Y from EPIC X authority.
EPIC Y's composers may serve as a reference, never as authority.

Next: the revised design's re-review.

### POSTP1-001V2R1 design re-review 1 (2026-12-17): FAIL

In the same Codex session, at `fc7ef94`. The revision fixes the design's
direction. DR1-DR8 are each PARTLY ADDRESSED. The findings, all CONFIRMED
with synthetic probes:

| Id | Severity | Finding |
| --- | --- | --- |
| RR1 | P1 | **The capture census** has neither a complete key schedule nor a capture boundary. V1 does not enumerate live providers, funding schedules, instruments or futures expiries. A row's `available_at` alone can back-fill an old slot. Each consumer's own missingness rule must then apply; a blanket refusal would change certified behavior, such as the stop quorum and sparse windows. |
| RR2 | P1 | **The per-family table** gives only the winning order. Each certified selector's full contract is needed: CVD's 21-hour grid and shared completeness; market cap's history through the required date; ETF's single admitted raw record before ranking; the PIT filters; routing derivatives to positioning and flow; OHLCV and liquidation details. |
| RR3 | P1 | **The daily wiring** is still open. It needs a per-owner input map, a rule for simultaneous setups, and NAV from the verified pre-slot account and mark. The dependency order from inputs through proposal, sizing, exposure, permission and execution must be frozen, with a later fill or miss kept from changing an earlier decision. |
| RR4 | P1 | **The reference binding** conflates a contract R1 can freeze with the evaluation instance that comes later. R1 freezes the interface and synthetic references; the authorized instance binds at use, passing observed availability through. |
| RR5 | P1 | **The stop in force:** "the latest verified state" is not unique. Two valid branches with one predecessor and one `as_of` held different stops. One authoritative chronology per track is needed, with same-timestamp ordering and the installer scoped to its episode. |
| RR6 | P1 | **Canonical bars** permit two cutoffs. Each downstream edge needs a rule: freshly derived as of the current decision, or a historical output fixed at its own decision. |
| RR7 | P1 | **The drift boundary** excludes executable science: corpus-resident selectors and entry points, and native keys in mixed modules. It also omits SciPy, which the flow owner reaches through `quant.transforms`. |
| RR8 | P1 | **The ETF fund list** in Q2 does not exist: the flow owner infers funds from observations, so a fund that vanishes entirely goes unnoticed. The coverage check also needs the endpoint search. |
| RR9 | P2 | **Decimal:** an owner-local context, such as source integrity's `Context(prec=60)`, inherits pre-import defaults. The pinning must cover owner-local contexts set at import. |

**Owner questions:** the capture plan and boundary (RR1); the ETF roster and
membership over a window (RR8); the rule for simultaneous setups (RR3).

**Disposition:** the design is revised again after the owner's answers, then
re-reviewed. No code is written.

### POSTP1-001V2R1 owner rulings on re-review 1's questions (2026-12-17)

The owner chose the recommended option on each:
6. **Q6 — the capture plan and boundary.**
   - **The plan:** R1 freezes a versioned capture plan as one of its own
     children, reviewed with R1's exact-hash review. Per family it lists the
     expected providers, instruments, expiries and schedules: from V1's
     source inventory where V1 has them, stated explicitly where V1 is
     silent.
   - **The boundary:** an observation is captured by a decision only when
     it has a record in EPIC X's certified trusted acquisition persistence
     whose ingestion commit precedes the decision.
   - **Outcomes:** adverse and absent outcomes are capture records too, and
     each consumer applies its own missingness rule.
7. **Q7 — the ETF fund universe: a frozen, dated roster.**
   - **Content:** a hash-bound roster of the US spot bitcoin ETFs in V1's
     universe, each with its first trading session and any end session,
     cited to issuer or exchange publications. It is frozen and reviewed
     like the closure table.
   - **Membership:** a fund is required in a window for every session from
     its first through its end session. A missing required session fails
     closed.
   - **Changes:** a launch or a closure needs a new roster version before
     use.
8. **Q8 — simultaneous setups: a fixed order, a conflict trades nothing.**
   This is EPIC X's own ruling, applied identically in both tracks.
   - **The order:** bull-trend continuation, bullish reset, capitulation
     reversal.
   - **Shared geometry:** the first two share geometry, so the first
     detected governs.
   - **Conflict:** capitulation reversal together with either other is a
     geometry conflict, and no trade results.

   It matches the owner's EPIC Y ruling, adopted for EPIC X, not borrowed
   from it.

Next: the second revision, addressing RR1-RR9 under these rulings, then its
re-review.

### POSTP1-001V2R1 second revision (2026-12-17, after re-review 1)

This addresses RR1-RR9 under rulings Q1-Q8. Where it differs, it replaces
the first revision.

**RR2 — each family's certified selector is run, not described.** Replay
invokes the certified selection code itself on the admitted capture records,
so its full contract applies as is:

| Family | What replay runs |
| --- | --- |
| `spot_perp_cvd` | V1's `replay_prospective_cvd_aggregate_observation` and `select_contiguous_cvd_window`: the 21-hour grid on both sides, the fixed provider and instrument, completeness, inclusive PIT, duplicate-identity refusal, one shared completeness record |
| `btc_market_cap` | V1's `replay_prospective_market_cap_observation` and `select_market_cap_revisions_for_decision`, over every date through `required_market_cap_observation_time`, with its poll-cycle, duplicate and winning-tie rules |
| `etf_flows` | the flow owner's public window function, given the roster's funds (Q7) and the schedule endpoint (Q2) explicitly, over records capture admitted as one per raw key, so the helper's first-on-tie order never matters |
| generic series | the certified query `latest_generic_series_available_at` itself, executed on an in-memory database built from the admitted records, with both PIT filters and the full raw identity |
| `derivatives_*`, perp volume | the certified query `latest_derivatives_available_at`, executed the same way; rows routed to their feature owners: funding, basis and OI to positioning, and perp volume to the flow owner's participation adapter |
| `raw_provider_ohlcv` | hourly consumers apply bar-close and ingestion eligibility; canonical bars as RR6 specifies |
| `liquidations` | V1's census and `prospective_source_integrity` reducer, with interval identities, duplicate and unusable-hour outcomes, and daily availability from the latest admitted hour |

**RR1 and Q6 — the capture plan and the capture boundary.**
- **The capture plan:** a new R1 child, versioned and hash-bound. Per
  family, it lists the expected providers, instruments, futures expiries,
  funding schedules and observation schedules. They come from V1's source
  inventory where V1 has them, and are stated explicitly, with their
  source, where V1 is silent.
- **The capture boundary:** an observation counts for a decision only when
  its trusted acquisition persistence record's ingestion commit precedes
  the decision. `available_at` alone never admits a record.
- **Outcomes:** capture records adverse and absent outcomes too. Each
  consuming owner applies its own missingness rule, so the stop quorum and
  the sparse-window contracts stay as certified.

**RR8 and Q7 — the ETF roster.**
- **The roster:** a new R1 child, frozen with citations. Each fund in V1's
  universe has its first trading session and any end session.
- **The window:** a fund is required for every session of the window
  inside its life. The AUM rule is reused as written, including AUM
  evidence that precedes the window.
- **Coverage:** the closure table's coverage check includes the endpoint
  search as well as the 5- and 20-session walk.

**RR3 and Q8 — the daily composition contract.** A new R1 child freezes:
- **The order:**
  1. source inputs;
  2. features;
  3. regime and the four setup detectors, with Q8's selection;
  4. entry conviction;
  5. stop and reward geometry;
  6. sizing;
  7. exposure;
  8. no-chase;
  9. the hard veto;
  10. data quality;
  11. permission;
  12. the ordered action envelope;
  13. the lifecycle owner.
- **Each owner's inputs:** a field-level producer for every input.
- **NAV:** from the verified pre-slot account, marked at the mark source
  the Phase-1 paper and backtest path uses at the decision, replayed from
  admitted bars.
- **Decision and execution are separate records.** A later fill or
  `MISSED` binds its decision and never changes it.

**RR4 — the reference interface.**
- **In R1:** the interface and synthetic reference implementations are
  frozen. Each role resolves to a deterministic builder with its settings
  and PIT provider evidence, passing observed availability through rather
  than the wrapper's bar-close default.
- **Later:** the authorized evaluation instance binds at use, under the
  reissued governance. Nothing later enters R1's parent, so no hash cycle
  forms.

**RR5 — one chronology per track.**
- **The chain:** each track's decisions, transitions and states form one
  append-only chain per epoch. Each entry binds its predecessor's digest,
  and each slot's evidence manifest commits the track's head, so no fork
  can be presented.
- **The stop in force** at a bar is the state reached by replaying the
  chain through its last entry effective at or before the bar's start.
  Same-timestamp entries follow V1's frozen precedence: a resting-stop
  execution precedes a same-slot strategy decision.
- **The installer** is scoped to the open episode, from its `ENTER`.
  After an `EXIT` there is none. Resting-stop membership stays distinct
  from the same-entry-bar bracket mechanics.

**RR6 — the canonical-bar edge rule.**
- **The decision's own bars,** those ending at the decision, are derived
  fresh with the decision's cutoff.
- **Historical bars** feeding lookbacks, and prior smoothed states, are
  the outputs fixed at their own decisions. Each is bound by its derivation
  record's identity and cutoff and by the consuming decision's admission,
  and is never rederived with a later cutoff.
- **The test:** a later legal derivation is distinguished from a
  retroactive insertion into a closed decision.

**RR7 and Q4 — the drift boundary, completed.**
- **The entry points:** the scientific entry points actually invoked are
  enumerated by a trace of the acceptance demonstration. That includes
  corpus-resident V1 selectors, replay functions and the classifier, and
  mixed modules taken whole.
- **What is bound for each:** its first-party transitive closure, by file
  digest, with its effective defaults and the configuration bytes it
  consumes.
- **The runtime:** Python, NumPy and SciPy versions.
- **Mutation controls:** changing a V1 selector, a transitive dependency's
  tolerance, and the ETF lookback must each refuse.

**RR9 — owner-local Decimal contexts.**
- **What is verified:** each owner-local context's full parameters, such
  as source integrity's `Context(prec=60)`, against frozen values. That
  covers precision, rounding, exponent limits, clamping, capitals, traps
  and flags.
- **When:** at construction and at replay.
- **How:** the corpus process sets `decimal.DefaultContext` to the frozen
  default before any owner is imported.
- **Tests:** a pre-import default change and a post-import ambient change.

**Acceptance.**
- **Census and chains:** the graph has an independent expected-key census
  and a committed chronology per track.
- **Each metric:** all eight metrics show meaningful inclusion and
  exclusion.
- **Refusals:** a rehashed omission, a substitution, a fork, and a later
  execution altering an earlier decision each refuse.
- **Kept in:** an eligible quorum and a sparse history still enter their
  universes.
- **Shared inputs:** the frozen rule that both tracks share byte-identical
  exogenous inputs, apart from the reference construction, is kept.

### POSTP1-001V2R1 design re-review 2 (2026-12-17): FAIL

In the same Codex session, at `5d22a44`. RR4 (the reference interface) and
RR9 (owner-local Decimal contexts) are ADDRESSED. RR1-RR3 and RR5-RR8 are
PARTLY ADDRESSED. The findings, CONFIRMED with synthetic probes:

| Id | Severity | Finding |
| --- | --- | --- |
| R2-1 | P1 | **The capture boundary:** the certified trusted acquisition persistence authority (`02f96203...1a12772`) covers the ETF-calendar HTTPS envelope only. It persists no commit time: `created_at` is set before the write transaction opens and is not verified on rehydration. It also cannot represent stream observations, clock or transport failures, or scheduled absences, and an absence at the decision cannot be recorded before it. A typed capture contract with a trusted cutoff or snapshot receipt is needed, with absence derived from the closed expected-key census. |
| R2-2 | P1 | **The ETF roster** cannot pass through the flow owner's fixed fund list: a fund launching mid-window makes the window refuse, and leaving it out drops qualifying flow. A reviewed session-by-fund adapter is needed, with an explicit AUM cohort when a fund ends inside a window. |
| R2-3 | P1 | **The daily order:** three detectors consume `entry_conviction_score` and all four consume `risk_reward`, so setup selection cannot precede conviction and geometry. The hard veto consumes `data_quality_fail`. Management processing must be mapped into the envelope, and the bearish-distribution setup's execution role is unstated. |
| R2-4 | P1 | **Track chronology:** a slot manifest can commit either of two valid heads. An independent epoch commitment, or a deterministic replay selecting the sole successor, is needed, covering slots without a transition and the order of same-time accepted events. |
| R2-5 | P1 | **Bars to slots:** bars close at `00:00` and decisions run at `00:05`; the daily and last hourly decisions coincide, and V1 has no weekly cadence. Each daily and weekly session needs a frozen originating derivation and cutoff, and history before the epoch an origin. T1 ends in 2026. |
| R2-6 | P1 | **The in-memory SQL replay** is lossy: SQLAlchemy's SQLite binding turned two `Numeric(38,18)` values differing in the 18th place into the same `1.0`. The query may select record identities only, with values taken from the admitted evidence. |
| R2-7 | P2 | **The drift inventory:** an acceptance trace shows coverage but is not a complete inventory. An independently enumerated entry-point list is needed, verified by the trace, with a reviewed rule for mixed modules and a bound numerical build or demonstrated equivalence. |

**Owner questions:** the capture contract; the ETF AUM cohort when a fund
ends inside a window; the bearish-distribution setup's execution role; and
whether warmup is prospective only.

**Disposition:** the design is revised a third time after the owner's
answers, then re-reviewed. No code is written.

### POSTP1-001V2R1 owner rulings on re-review 2's questions (2026-12-17)

The owner chose the recommended option on each:
9. **Q9 — R1 freezes a typed capture-and-cutoff contract.**
   - **Records:** per family, the contract defines positive, adverse and
     failure records.
   - **The receipt:** a trusted snapshot receipt seals what was committed
     at each decision's cutoff.
   - **Absence** is derived from the closed expected-key census at that
     snapshot, never recorded in advance.
   - **Implementation:** POSTP1-004 implements the contract under its own
     review. The certified persistence authority is precedent only.
10. **Q10 — the ETF window uses a per-window cohort.**
    - **The cohort:** each window, 5 and 20 sessions separately, takes every
      roster fund active in at least one of its sessions.
    - **The sum:** each cohort fund's flows on its active sessions.
    - **The denominator:** each cohort fund's latest non-null AUM at or
      before the earlier of the endpoint and its end session.
    - **Consistency:** the same funds are on top and bottom, as the flow
      owner does today for a fixed list.
11. **Q11 — the bearish-distribution setup is compared, never executed.**
    It is detected and compared in V1's four-detector setup metric. It
    never opens a trade, as the frozen configuration forbids shorts
    (`allow_short_trades = false`). It neither selects nor vetoes a long.
    Q8 governs the three long setups alone.
12. **Q12 — warmup is prospective only, as V1 freezes it.**
    - **The rule:** history is built only by prospective capture after the
      reviews. Slots stay `WARMUP_HISTORY_INCOMPLETE` until each feature's
      own window fills.
    - **The closure table:** a T1 successor covering the collection years is
      a prerequisite of collection, outside R1. R1 refuses beyond T1's
      coverage.

### POSTP1-001V2R1 third revision (2026-12-17, after re-review 2)

This addresses R2-1..R2-7 under rulings Q1-Q12. Where it differs, it
replaces the second revision. RR4 and RR9 stand as accepted.

**R2-1 and Q9 — the capture contract.** A new R1 child,
`PROSPECTIVE_CAPTURE_CONTRACT_V1`.
- **Capture records:** each family's records are typed and are one of
  three kinds:
  - `OBSERVATION`: the family's native key and its typed payload;
  - `ADVERSE`: a provider answer that the family's own verifier refuses,
    with its reason;
  - `FAILURE`: a transport, clock or collector failure, with its stage.

  Every record carries its capture plan entry and its digest.
- **The snapshot receipt.** One receipt is made per decision instant, at
  its cutoff. It binds:
  - the cutoff;
  - the previous receipt's digest;
  - the sorted digests of every record committed since that receipt.

  A record is admitted for a decision only when its digest lies in that
  decision's receipt chain. The hourly and daily decisions at one instant
  share one receipt.
- **Absence:** at each receipt, the capture plan's expected keys for that
  decision, less the admitted keys, are absent. Absence is never recorded
  in advance. Each consuming owner then applies its own missingness rule.
- **What R1 proves and what it does not.** R1 verifies the chain, admission
  and absence, all deterministically. The trust property, that a receipt
  existed at its cutoff and was not made later, is an explicit obligation
  of POSTP1-004's reviewed implementation. R1 states that obligation and
  does not claim it.

**R2-2 and Q10 — the ETF window adapter.** It is a reviewed R1 adapter over
the flow owner's own helpers:
- **Record choice:** `_latest_available_flows_by_fund_date`, given records
  capture admitted as one per raw key.
- **Sessions:** the closure-table walk from the scheduled endpoint.
- **AUM:** `_latest_aum_by_fund`, each fund at the earlier of the endpoint
  and its end session.
- **Arithmetic:** the owner's summation, zero-AUM and reason-code rules,
  unchanged.
- **Parity:** when every cohort fund is active through the whole window,
  the adapter's result equals `etf_flow_window` with `funds` set to the
  cohort, field for field.
- **Tests:** a launch inside the window, an exit inside the window, a
  missing active session that refuses, and a 5-session cohort that differs
  from its 20-session cohort.

**R2-3, Q8 and Q11 — the daily composition order**, frozen in
`PROSPECTIVE_DAILY_COMPOSITION_V1`:
1. **Inputs:** the admitted source inputs, then the 33 features.
2. **Regime:** the regime score and the stress and crowding flags.
3. **Entry conviction:** `calculate_entry_conviction`, which does not
   depend on the setup.
4. **Per-setup geometry:** for each of the four setups, its own
   invalidation, buffer, stop, reward reference and `risk_reward`. These
   come from `reward_risk_for_stop` with that setup named.
5. **Detectors:** all four detectors, each on its own geometry and the
   shared scores. The full vector enters V1's setup metric.
6. **Selection:** Q8 over the three long setups. Bearish distribution is
   compared only (Q11).
7. **Sizing and exposure** for the selected setup. NAV comes from the
   replayed pre-slot account, marked at the admitted bar.
8. **The data-quality evaluation,** which produces `data_quality_fail`.
9. **Then the remaining gates:**
   1. no-chase;
   2. the hard veto, on the selected setup;
   3. the data-quality gate;
   4. eligibility permission.
10. **An open position** follows V1's precedence:
    1. a resting-stop execution comes first;
    2. an authoritative `EXIT` stands alone in the envelope;
    3. otherwise `TRIM`, `STOP_MOVE` and `ADD`, in that order. This is the
       order V1 lists them in, and the order their dependencies need: an
       `ADD` consumes the moved stop's risk improvement and the projected
       risk at that stop.
11. **The ordered envelope,** then the lifecycle owner, which accepts or
    refuses each element.

Each owner input has a named producer in the child, field by field. The
decision is one record. Any later fill, or a `MISSED`, is a separate
execution record that binds it and never alters it.

**R2-4 — the chronology is recomputed, never presented.**
- **The rule:** each track's state at every scheduled slot, those without a
  transition included, is a pure function of:
  - the frozen flat genesis;
  - the slot census from the frozen schedule;
  - the receipt-admitted inputs;
  - the frozen composition and execution owners.
- **Replay** recomputes the whole track from genesis. A presented state or
  manifest is only compared with the recomputation, never trusted, so a
  complete, rehashed alternate presentation is refused. Each step has
  exactly one successor.
- **Same-time events** follow the order in R2-3 item 10.
- **The stop in force** at a bar is the recomputed state's stop after the
  last slot effective at or before the bar's start.

**R2-5 and Q12 — sessions to slots.** Decisions run five minutes after the
bar closes, judged by `AVAILABLE_AT_LTE_DECISION_TIME_V1`.
- **An hourly bar** originates at its hourly decision.
- **A daily session** originates at the daily decision five minutes after
  it closes. The last hourly decision of the day shares that instant and
  that receipt.
- **A weekly session** originates at the daily decision that follows its
  Monday `00:00` close. That is the daily slot consuming the just-closed
  week, so no weekly cadence is added.
- **The derivation:** each origin runs `build_canonical_market_bars` on the
  receipt-admitted constituent hours, with `data_available_at` equal to
  that decision's time.
- **Later decisions** read the fixed output, bound by the derivation's
  identity and cutoff. They never rederive it. A bar absent at its origin
  stays absent.
- **No history before the epoch:** warmup is prospective only (Q12), so
  every bar has an origin inside the capture epoch.

**R2-6 — the SQL path selects identities only.**
- **Running the query:** the certified generic-series and derivatives
  queries run on in-memory SQLite over identity columns only:
  - each raw key;
  - `available_at` and `observation_time`, as fixed-width UTC text whose
    order is chronological;
  - `revision`, as the provider's text.
- **Values:** each selected identity's Decimal and UTC values are taken from
  the admitted capture record, never from SQLite.
- **Parity:** tests compare it with a direct reference at the cutoff, a
  revision tie, and values differing in the 18th place.

**R2-7 — the drift inventory is enumerated, then checked.**
- **The inventory:** a frozen list of every owner entry point R1 calls. A
  static scan of R1's own modules must find exactly that set of
  first-party call targets, and the acceptance trace must stay inside it.
- **The modules:** every module in the entry points' first-party import
  closure is compared with `946e393`. Each one that differs is listed in a
  reviewed table, part of R1's hash, as either not material, with its
  reason, or material, with the ticket that authorized it. An unlisted
  difference refuses.
- **The numerical build:** Python, NumPy and SciPy are bound by version and
  by the digest of each installed distribution's `RECORD` file.
- **The mutation controls:** a V1 selector, a transitive tolerance, the ETF
  lookback, and one branch outside the main synthetic success path, such as
  the trim owner.

**Acceptance additions.** The highest-value controls each refuse or include
as frozen:
- a commit outside the decision's receipt;
- a fund launching, and a fund exiting, inside an ETF window;
- a complete, rehashed alternate track presentation;
- a weekly session with a late final hour;
- a slot with several detected setups;
- the existing quorum and sparse-history controls, kept.

### POSTP1-001V2R1 design re-review 3 (2026-12-17): FAIL

In the same Codex session, at `124b35d`. R2-2 (the ETF cohort) is ADDRESSED.
So are RR4, RR8 and RR9, and DR7 and DR8, at design level. The rest are
PARTLY ADDRESSED. The findings, CONFIRMED with offline probes:

| Id | Severity | Finding |
| --- | --- | --- |
| R3-1 | P1 | **The receipt chain** validates an internally consistent prefix, but not that it is the authorized one. Replay needs a trusted-receipt input bound to the run, the capture plan and the scheduled cutoff, with continuity through empty cutoffs. Adverse and failure records need key-level correlation. A rehashed substitute prefix must be tested against an independently fixed synthetic receipt. |
| R3-2 | P1 | **Geometry producers:** `reward_risk_for_stop` consumes a constructed stop and supplied reward candidates; naming the setup only picks the minimum R/R. The producer edges must be named: `select_structural_invalidation`, the volatility buffer, `calculate_initial_stop`, and the reward candidates. |
| R3-3 | P1 | **Management timing:** the envelope order does not say which state an `ADD` gate uses when a `TRIM` is pending or a `STOP_MOVE` is refused. The trim owner resolves its quantity at a later eligible bar. The decision-time proposal, the projected state, the effective state at execution, and revalidation must be distinguished. |
| R3-4 | P1 | **Late raw inputs:** "absent at origin stays absent" changes the certified stop classifier. V1 checks the prior hour against the current decision. A prior hour admitted after its own decision but before the current one gives `GAP_THROUGH_STOP_EVENT` under V1, and `GAP_THROUGH_NOT_EVALUABLE` under the permanent-absence reading. |
| R3-5 | P1 | **A T1 successor** cannot release collection against an R1 bound to T1's exact hash. A corpus or binding refreeze, with its reviews, must be named. |
| R3-6 | P1 | **The unchanged SQL** selects whole rows (`value`, `funding_rate`, `series_type`), so it cannot run on identity-only relations. A reviewed key-projection adapter is needed, preserving partitions, filters and ordering, with a frozen revision-text comparison. |
| R3-7 | P2 | **The runtime binding:** a `RECORD` digest binds the manifest, not the installed files or the interpreter. Verify the files against the manifest entries, bind the interpreter, and add SQLite and SQLAlchemy while they remain in replay. |

**Owner questions:** late raw inputs (R3-4); management timing (R3-3); and
which ticket rebinds the corpus to a T1 successor (R3-5).

**Disposition:** the design is revised a fourth time after the owner's
answers, then re-reviewed. No code is written.

### POSTP1-001V2R1 owner rulings on re-review 3's questions (2026-12-17)

The owner chose the recommended option on each:
13. **Q13 — late raw inputs: keep V1's rule.** Only an earlier decision's own
    derived output is fixed. A later consumer reads raw evidence admitted by
    its own receipt, as V1 does. A daily or weekly bar fixed at its origin is
    never rederived. The stop classifier's prior hour, and other raw reads,
    follow the later decision's cutoff.
14. **Q14 — management timing: the owner's EPIC Y rule, adopted as EPIC X's
    own.** It matches RBT-005's ruling and is not borrowed from it.
    - **One intent per decision:** `EXIT` > `TRIM` > `TRAIL`/`ADD`.
    - **The add is evaluated** on the accepted state, before this decision's
      stop move.
    - **The add is emitted** only after the raised stop is installed. Its
      projected risk is recomputed then, and it is dropped if the position
      changed.
    - **Suppressed outputs** stay in the comparison envelope, marked
      suppressed.
15. **Q15 — extend the closure table now.**
    - **The new ticket:** `POSTP1-001V2A-T2` freezes a successor table
      before R1, as a new version. It is reviewed by `POSTP1-002V2A-T2`.
    - **The binding:** R1 binds T2 directly, so the corpus is frozen once.
    - **Later:** a later extension needs its own rebinding ticket.

### POSTP1-001V2R1 fourth revision (2026-12-17, after re-review 3)

This addresses R3-1..R3-7 under rulings Q1-Q15. Where it differs, it
replaces the third revision. R2-2, RR4, RR8 and RR9 stand as accepted.

**R3-1 — the authorized receipt chain.**
- **The replay input:** the replay entry point takes an authorized receipt
  chain as an explicit input, separate from the records. It also takes the
  chain's authorized head digest, supplied out of band:
  - in production, from POSTP1-004's attested store;
  - in acceptance, from a synthetic chain whose head digest is a frozen
    constant of the acceptance fixture.
- **What each receipt binds:**
  - the epoch identity;
  - the capture plan's digest;
  - its sequence number;
  - its scheduled cutoff, which must equal the frozen decision schedule's
    instant at that sequence;
  - the previous receipt's digest;
  - the sorted digests of the records committed since that receipt.

  There is exactly one receipt per scheduled cutoff, with no gap. A
  receipt with no records is explicit.
- **What replay checks:** the recomputed head equals the authorized head,
  and the genesis receipt binds the epoch and the plan. A consistent,
  rehashed substitute prefix therefore refuses.
- **Key-level correlation.** Each record carries its `attempt_id` and the
  capture plan keys it covers. At each receipt, an expected key has exactly
  one outcome:

  | Outcome | When |
  | --- | --- |
  | `OBSERVED` | an observation record covers the key, and its family's verifier admits its payload type, native key and effective `available_at`, at or before the cutoff |
  | `ADVERSE` | an adverse record covers the key |
  | `FAILED` | a failure record's attempt covers the key |
  | `UNATTEMPTED` | no record covers the key |

  The last three are missing to the consuming owner, which applies its own
  rule. The outcome itself is kept in the census evidence. When an
  observation and an adverse record both cover one key, the family's own
  certified rule decides between them.
- **The test:** a whole substitute prefix, consistently rehashed, refuses
  against the fixed synthetic head.

**R3-2 — the geometry producers, by name.** For each setup, at the decision:
1. **Levels:** the point-in-time level clusters, swing highs and range highs
   from `btc_predictor.levels`, all available at the decision.
2. **Invalidation:** `select_structural_invalidation(clusters, setup=...,
   entry_price, as_of, atr)`. The entry price is the decision bar's close,
   and ATR comes from `atr_from_daily_bars`.
3. **Buffer:** `volatility_buffer_for_invalidation`.
4. **Stop:** `initial_stop_for_setup(invalidation, buffer)`.
5. **Reward reference:** `select_reward_reference`, given the setup's
   measured move.
6. **Reward/risk:** `reward_risk_for_stop(..., setup=...)`, which yields
   that setup's `risk_reward`.

Then:
- **Shared geometry:** bull-trend continuation and bullish reset share one
  geometry, as Q8 rules.
- **Bearish distribution** is computed for the detector alone (Q11).
- **Permission** also takes the selected proposal's
  `classify_entry_action` bucket.

**R3-3 and Q14 — the management timing.** It follows the Phase-1 engine's
semantics:
- **One pending intent** executes at its next eligible bar.
- **On each bar,** funding is charged first, then the resting stop
  resolves, then the pending intent.
- **Revalidation:** an intent whose expected lifecycle state changed is
  `STALE`, and one whose first eligible bar is missing is `EXPIRED`.

Within that:
- **The decision** emits one intent, by `EXIT` > `TRIM` > `TRAIL`/`ADD`.
- **An `ADD`:**
  - it is evaluated on the accepted, effective state before this
    decision's stop move;
  - it is held until its `TRAIL` executes and the raised stop is installed;
  - at the first bar after that, its projected risk is recomputed at that
    bar's close, with the installed stop and the NAV;
  - it is dropped, with its reason, if the trail was not applied, the
    position changed, the ceiling is crossed, an input is incomplete, or
    that bar is itself a daily decision instant.
- **A `TRIM`'s quantity** resolves at its execution bar, under the trim
  owner.
- **The effective chronology:** the stop in force at a bar's open is the
  state after every execution resolved before that bar.
- **The tests:**
  - a pending and a missed `TRIM`;
  - a refused `STOP_MOVE`;
  - a resting stop firing before a pending execution;
  - an `ADD` dropped after its trail was refused.

**R3-4 and Q13 — late raw inputs.**
- **What is fixed:** an earlier decision's derived output only, that is,
  its canonical bars, feature values and smoothed states.
- **Raw reads:** a later consumer reads raw constituents under its own
  receipt, as V1 does.
- **The tests:**
  - the stop classifier with a prior hour admitted after its own decision
    but before the current one gives `GAP_THROUGH_STOP_EVENT`;
  - a daily bar fixed at its origin is not rederived when its late hour
    arrives.

**R3-5 and Q15 — the closure-table binding.** R1 binds T2's exact hash
wherever the design named T1: the ETF endpoint, the window walk and the
coverage refusals. R1's implementation cannot freeze before
`POSTP1-002V2A-T2` passes. Once collection passes T2's coverage end, a
rebinding ticket must refreeze the corpus binding to a successor table,
with its exact-hash and governance reviews, before any later date can be
used.

**R3-6 — the SQL key projection.**
- **The tables:** the certified generic-series and derivatives `Select`
  builders run unchanged, on in-memory SQLite. Its tables are created from
  the certified `Table` objects and filled with the admitted rows.
- **Reading results:** only the primary-key columns of each result are read.
  Values are taken from the admitted originals by key, never from SQLite.
- **Why selection stays lossless:**
  - selection reads only the partition, filter and ordering columns: the
    series and provider identities, `series_type`, the UTC times, and
    `revision`;
  - SQLAlchemy stores the UTC times as fixed-width microsecond text, whose
    order is chronological;
  - no numeric column takes part in selection.
- **Revision order:** for a winning-time tie it is frozen as Unicode
  code-point order, SQLite's `BINARY` collation, PostgreSQL's `C`. This
  states, as a scoped R1 clarification, an order the certified query left
  to the database's collation.
- **The parity tests:**
  - a type filter;
  - a native-key collision;
  - the cutoff boundary to the microsecond;
  - revision texts whose code-point and locale orders differ;
  - values differing in the 18th place.

**R3-7 — the runtime binding.**
- **The interpreter:** the realpath and SHA-256 of the running Python
  binary, `sys.version`, and the `decimal` implementation in use.
- **NumPy, SciPy and SQLAlchemy:** each one's version and the digest of its
  `RECORD` file. Every installed file `RECORD` lists with a hash is
  verified against that hash.
- **SQLite:** the library version (`sqlite3.sqlite_version`).
- **Refusal:** any mismatch refuses.

### POSTP1-001V2R1 design re-review 4 (2026-12-18): FAIL

In the same Codex session, at `49c9b78`. The first attempt on 2026-12-17
stopped at the reviewer's usage limit before any report; the review ran on
2026-12-18.
- **ADDRESSED:** R3-4 (late raw inputs), R3-5 (the closure-table binding)
  and R3-7 (the runtime binding).
- **PARTLY ADDRESSED:** R3-1, R3-2, R3-3 and R3-6.

The findings, CONFIRMED with offline probes:

| Id | Severity | Finding |
| --- | --- | --- |
| R4-1 | P1 | **Capture outcomes** are neither exclusive nor exhaustive. A failed attempt followed by a successful retry is both `FAILED` and `OBSERVED`. A committed observation effective after the cutoff is none of the four. Attempt outcomes must be separated from each key's outcome at a cutoff, with the certified selector run on the eligible candidates. |
| R4-2 | P1 | **An unowned reward input:** `btc_predictor.levels` is a package, not a producer map. The setup's measured move has no producer, and supplying one turned a failing R/R into a pass. |
| R4-3 | P1 | **The deferred `ADD` clock:** the cited rule uses the first engine callback after installation, which is the same bar's callback. The fourth revision waited a bar longer, `04:00` against `03:00`. Whether a difference confined to suppressed outputs counts in the action metric is open. |
| R4-4 | P1 | **T2's horizon:** a table ending 2027 can pass T2, but 386 contiguous daily sessions of prospective warmup put the first fully warmed daily slot in 2028. A T2 artifact is enough for R1's pre-data freeze, but not for collection readiness. |
| R4-5 | P2 | **T2's overlap rule** requires equality with T1 and also full official coverage. A verified new closure or disagreement in 2023-2026 needs a disposition. |
| R4-6 | P2 | **SQLite returns naive timestamps,** even for `DateTime(timezone=True)` keys. The returned key must be rebuilt as UTC before lookup, with one schema mapping for the DDL and the queries. |

**Owner questions:** the measured move (R4-2); suppressed-only action
differences (R4-3); and T2's horizon (R4-4).

**Disposition:** the design is revised a fifth time after the owner's
answers, then re-reviewed. No code is written.

### POSTP1-001V2R1 owner rulings on re-review 4's questions (2026-12-18)

The owner chose the recommended option on each:
16. **Q16 — the measured move is omitted.** R1 passes no measured move,
    which is the owner's default, so reward tiers 1-3 evaluate unchanged:
    resistance clusters, swing highs and range highs. This matches the
    owner's EPIC Y completion-spec ruling, adopted for EPIC X.
17. **Q17 — a suppressed-only difference counts.** If both tracks emit the
    same intent and only one records a suppressed output, that slot is an
    action disagreement. V1 compares ordered envelopes in action,
    acceptance and lifecycle-event identity, and forbids folding away
    co-occurring distinct events. A suppressed element is an envelope
    element with its own acceptance state.
18. **Q18 — successor closure tables bind at use.**
    - **What R1 freezes:** T2 by exact hash, plus a successor rule.
    - **When a later version may be used:** for dates past T2's coverage,
      only after its own exact-hash review, and only if it reproduces every
      earlier row.
    - **The binding:** each decision binds the table version it used.
    - **No corpus refreeze** is needed per extension, as with the reference
      interface. This revises Q15's "own rebinding ticket".
19. **Q19 — the level families: swings and breakouts.**
    - **The families:** monthly and weekly swing levels, plus
      breakout/reclaim levels, from the Phase-1 producers with the frozen
      configuration, clustered by `cluster_price_levels`. This is the
      owner's EPIC Y set, adopted for EPIC X.
    - **Omitted:** volume profile and anchored VWAPs, which carry no swing
      member.
    - **Monthly sessions** get an origin rule, like weekly sessions.

### POSTP1-001V2R1 fifth revision (2026-12-18, after re-review 4)

This addresses R4-1..R4-6 under rulings Q1-Q19. Where it differs, it
replaces the fourth revision. R3-4, R3-5 and R3-7 stand as accepted.

**The binding authority for the closure table.** Throughout this section,
the closure table R1 binds is T2, under the successor rule (Q18). This
includes the original brief's F1 text. T1's PASS satisfies the design
dependency only.

**R4-1 — attempts are separate from each key's outcome.**
- **Attempt records** are immutable and all are kept. Each carries its
  `attempt_id`, the capture-plan keys it covers, and its kind:
  `OBSERVATION`, `ADVERSE` or `FAILURE`.
- **Each expected key's outcome at a cutoff** is computed by the first
  matching rule below, so it is exclusive and exhaustive by construction:
  1. **The family's certified selector runs** on every attempt that covers
     the key, lies in the receipt chain, and has an effective
     `available_at` at or before the cutoff. Both observation and adverse
     attempts go in, as that family's contract defines.
  2. **The outcome**, by the first rule that applies:

     | Outcome | When |
     | --- | --- |
     | `OBSERVED` | the selector selects a record, which is bound to the outcome |
     | `SELECTOR_REFUSED` | the selector refuses, for example on a winning tie or a duplicate identity, with its reason |
     | `NOT_YET_AVAILABLE` | an observation covers the key but is effective only after the cutoff |
     | `ADVERSE` | an adverse attempt covers the key |
     | `FAILED` | a failure attempt covers the key |
     | `UNATTEMPTED` | nothing covers the key |
- **The tests:**
  - a failure, then a successful retry: `OBSERVED`, with the failure kept;
  - an adverse attempt, then a success: the family's selector decides;
  - an observation effective only after the cutoff: `NOT_YET_AVAILABLE`;
  - a winning tie: `SELECTOR_REFUSED`.

**R4-2, Q16 and Q19 — the geometry inputs, every producer named.** The
configuration values all come from the frozen Phase-1 configuration:
- **Weekly swings:** `detect_weekly_swing_levels`, on the weekly sessions,
  with left and right bars from `price_levels.swing_window_weeks`.
- **Monthly swings:** `detect_monthly_swing_levels`, on the monthly
  sessions, with `price_levels.swing_window_months`.
- **Breakouts and reclaims:** `detect_breakout_reclaim_levels`, on the
  weekly and monthly levels and the daily bars. It uses the
  `breakout_close_buffer_fraction` and `reclaim_close_buffer_fraction`
  settings.
- **Clusters:** `cluster_price_levels`, on all three level sets. The
  reference price is the decision bar's close, with the configured
  `cluster_distance_fraction` and `minimum_level_strength`.
- **ATR:** `atr_from_daily_bars`, with window `stop_buffers.atr_period`.
- **Reward candidates:**
  - the clusters;
  - the weekly and monthly swing highs, filtered by the reward owner's own
    `MAJOR_REWARD_TIMEFRAMES`, which are `1w` and `1mo`;
  - the breakout/reclaim levels as range highs;
  - `measured_move=None` (Q16).
- **Every producer** receives the decision time as `as_of`.
- **Shared inputs:** all four setups use the same admitted levels, clusters,
  ATR and entry price. Each owner's own setup-specific rules then produce
  that setup's geometry.
- **Monthly sessions** originate at the first daily decision after the
  month closes. They are derived like weekly sessions, from the
  receipt-admitted constituent hours.

**R4-3, Q14 and Q17 — the deferred `ADD` clock, by the Phase-1 engine's
order.** The engine processes a bar, then calls the strategy on that same
bar, so:
1. A `TRAIL` decided at `t` executes at its next eligible bar `b`.
2. The first callback after installation is the callback on `b`, at `b`'s
   decision instant on the receipt clock. There, the `ADD`'s projected risk
   is recomputed, at `b`'s close, with the installed stop and the NAV.
3. The `ADD` is queued for `b`'s next eligible bar, unless:
   - `b`'s instant is itself a daily decision instant, in which case it is
     dropped as `ADD_SUPERSEDED_BY_DECISION`;
   - or one of the other drop conditions holds.
- **The tests:** the same-bar callback, giving the `03:00` and not the
  `04:00` example, and a stop effective exactly at the next bar's open.
- **The metric (Q17):** the comparison projection includes suppressed
  elements with their acceptance state. A suppressed `ADD` on one track
  only is a disagreement, even when both emit the same `TRIM`.

**R4-4 and Q18 — the closure-table successor rule,
`CLOSURE_TABLE_SUCCESSOR_RULE_V1`, frozen in R1.**
- **When a successor version is admissible:** it passed its own exact-hash
  EPIC X review, whose record digest is bound. Its rows over every earlier
  version's coverage also equal that version's rows.
- **The binding:** each decision binds the earliest admissible version
  whose coverage contains every date the decision consults.
- **Replay** verifies the bound version against the admissible lineage
  supplied at use, with the review records.
- **Past the last admissible coverage,** an ETF-dependent slot refuses. It
  never infers.
- **What T2 serves:** T2, at no less than 2027, serves R1's pre-data freeze.
  Collection readiness requires admissible coverage of the dates the run
  will consult.

**R4-5 — T2's overlap.** T2's 2023-2026 rows must equal T1's. If T2's checks
establish a difference, such as a new closure or a venue disagreement in
the overlap, T2 stops and the owner rules before it freezes. T1's bytes are
never touched. (This is added to the T2 ticket block.)

**R4-6 — SQLite keys rebuilt as UTC.**
- **The schema:** the certified `raw` schema is attached in SQLite as an
  in-memory database named `raw`, so the DDL and the unchanged queries use
  the same qualified names.
- **The keys:** each returned key's datetime fields come back naive. They
  are rebuilt as UTC-aware under the frozen UTC rule before lookup. This
  covers `observation_time`, `available_at`, and futures `expiry` where it
  is part of a key.
- **The tests** check that the retrieved key equals the admitted original,
  besides the winning-row order and value precision.

### POSTP1-001V2R1 design re-review 5 (2026-12-18): FAIL

In the same Codex session, at `22e08a0`.
- **ADDRESSED:** R4-3 (the `ADD` clock and suppressed elements), R4-5 (T2's
  overlap) and R4-6 (SQLite keys).
- **PARTLY ADDRESSED:** R4-1, R4-2 and R4-4.

The findings, CONFIRMED with offline probes:

| Id | Severity | Finding |
| --- | --- | --- |
| R5-1 | P1 | **The selector scope:** a certified selector cannot run per key. CVD needs 21 exact hours on both sides, market cap needs history through the required date, and liquidations need the 24-hour reducer. A selector's missing-input refusal also pre-empts the capture outcome. The order must be: trusted admission, family verification, then the selector or reducer over its full scope, with its result mapped back to per-key evidence. |
| R5-2 | P1 | **The bearish detector:** `distribution_flagged` and `short_trigger_confirmed` have no Phase-1 producer, so the detector is always incomplete. V1's setup universe requires all four detectors' complete inputs, so it is always empty, and so are the eligibility, trade-eligible and sizing universes built on it. The shared conviction score also tops out at 52.8125 under the bearish gates, against the detector's 85. |
| R5-3 | P1 | **Range highs:** the breakout producer emits support roles, including `reclaimed_support` from a swing low. Wired as range highs, a reclaimed low at 130 became a `PRIOR_RANGE_HIGH` for a long at 100 with a stop at 90, turning a failing R/R into a 3.0 pass. |
| R5-4 | P1 | **The successor rule** cannot prove which version was admissible at a cutoff. With the lineage supplied at use, omitting one version changes the earliest admissible choice, and a later review can change an earlier coverage refusal. An independently authorized, cutoff-bound release order is needed. |
| R5-5 | P2 | **In-coverage corrections:** a verified new closure inside frozen coverage has no route, since Q18 admits only overlap-preserving extensions. |

The review also notes that `atr_from_daily_bars` takes bars and a window, so
the point-in-time cutoff must be enforced when the admitted daily input
sequence is prepared.

**Owner questions:** the bearish detector's inputs (R5-2); what counts as a
prior range high (R5-3); and the successor admission authority and
in-coverage corrections (R5-4, R5-5).

**Disposition:** the design is revised a sixth time after the owner's
answers, then re-reviewed. No code is written.

### POSTP1-001V2R1 owner rulings on re-review 5's questions (2026-12-18)

The owner chose the recommended option on each:
20. **Q20 — the bearish detector's two flags are inert, by a scoped change.**
    - **The flags:** `distribution_flagged` and `short_trigger_confirmed`
      are `None` in both tracks, as in EPIC Y, since shorts are forbidden
      (Q11).
    - **The change:** a scoped R1 change to V1's setup universe requires
      every detector input except these two ownerless flags.
    - **The setup vector** still compares all four detectors' owner
      outputs. The bearish detector's output is identical in both tracks.
    - **The conviction threshold:** the 85 short threshold is moot while
      the detector is inert.
21. **Q21 — reward tier 3 stays empty.** R1 passes no range highs. Rewards
    use tier 1, the major weekly and monthly resistance clusters, which
    already include the breakout/reclaim levels, and tier 2, the prior swing
    highs.
22. **Q22 — a closure-table release ledger, committed in the receipts.**
    - **The ledger:** R1 freezes an append-only closure-table release
      ledger. Each entry holds the version, its predecessor, the table hash
      and the review-record digest.
    - **Activation:** the ledger's head is committed into the capture
      receipt chain when a release activates. Each decision therefore binds
      the ledger as it stood at its cutoff, and replay re-derives the
      original choice or refusal.
    - **Corrections:** a correction inside frozen coverage needs its own
      reviewed amendment ticket and a new affected epoch, under V1's change
      procedure. Earlier labels stand.

### POSTP1-001V2R1 sixth revision (2026-12-18, after re-review 5)

This addresses R5-1..R5-5 under rulings Q1-Q22. Where it differs, it
replaces the fifth revision. R4-3, R4-5 and R4-6 stand as accepted.

**R5-1 — the capture census and the selector's full scope, in order.**
1. **Trusted admission.** The attempts admitted are those in the authorized
   receipt chain, up to the decision's receipt.
2. **Each key's capture outcome**, from the attempts alone, by the first
   matching rule. It is exclusive and exhaustive:

   | Outcome | When |
   | --- | --- |
   | `ELIGIBLE` | an observation covers the key, the family verifier admits its native identity, payload type and effective availability, and it is effective at or before the cutoff |
   | `NOT_YET_AVAILABLE` | an observation covers the key but is effective only after the cutoff |
   | `ADVERSE` | an adverse attempt covers the key |
   | `FAILED` | a failure attempt covers the key |
   | `UNATTEMPTED` | nothing covers the key |
3. **The family's certified selector or reducer** runs once per consuming
   scope, over its full certified input scope. It takes the admitted,
   verified attempts its contract consumes:
   - **CVD:** the 21-hour grid on both sides, with the shared completeness
     records;
   - **market cap:** every date through the required date;
   - **liquidations:** the 24-hour day reducer;
   - **ETF:** the window adapter;
   - **generic series and derivatives:** the certified queries;
   - **OHLCV:** per consumer.
4. **The scope's result** is recorded at the scope's level: a selection, a
   missing-input result, or an integrity refusal, with its reason.
5. **Mapping back to keys:** each key in the scope keeps its capture outcome
   and gains a scope role:
   - `SELECTED`;
   - `ELIGIBLE_NOT_SELECTED`, with the selector's reason;
   - `NOT_ELIGIBLE`, where the capture outcome says why.

   A selector's missing-input result never replaces a key's capture
   outcome; both are kept.
- **The tests:**
  - a full CVD grid with one late key: that key is `NOT_YET_AVAILABLE`, and
    the window's missing-input result is recorded at scope level;
  - market cap with a late-only required observation;
  - an incomplete liquidation day;
  - a winning-tie refusal.

**R5-2 and Q20 — the inert bearish flags, a scoped change to V1's setup
universe.**
- **The universe:** `SETUP_EVALUABLE` becomes "data-valid daily slots where
  both tracks hold the complete input set of all four setup detectors,
  except the bearish-distribution detector's two ownerless short-only
  flags." Those flags are `None` in both tracks.
- **The bearish component:** in the four-detector vector it is the owner's
  output under the inert flags, `NOT_DETECTED`, identical in both tracks.
- **The dependent universes:** eligibility, trade eligibility and sizing
  inherit the change unchanged.
- **The record:** the change is listed in R1's semantic diff from V1, as a
  scoped change with its ruling.
- **Tests:** the setup universe is populated when every other input is
  complete, and it is still refused when a long detector's input is
  missing.

**R5-3 and Q21 — reward tier 3 empty.** `range_highs=()`. The
breakout/reclaim levels still enter the clusters, tier 1. The tier-2 swing
highs are the weekly and monthly swing highs, filtered by
`MAJOR_REWARD_TIMEFRAMES`. A test checks that a reclaimed swing low above
entry never becomes a reward reference by itself.

**R5-4, R5-5 and Q22 — `CLOSURE_TABLE_RELEASE_LEDGER_V1`.**
- **Entries:** each entry is append-only and holds:
  - its sequence number;
  - the version identity and its predecessor;
  - the table's `definition_sha256`;
  - its coverage;
  - its kind, `EXTENSION` or `AMENDMENT`;
  - its review-record digest.

  The genesis entry is T2.
- **When an entry is admissible:**
  - **an `EXTENSION`** must reproduce every earlier row;
  - **an `AMENDMENT`** applies only from the new epoch that its own
    amendment ticket opens, under V1's change procedure.
- **The receipts:** each capture receipt binds the ledger head current at
  its cutoff. That field is added to R3-1's receipt fields. A release
  activates at the first receipt binding a head that contains it.
- **What a decision uses:** the ledger as bound in its receipt. It takes the
  earliest admissible version there whose coverage contains every date it
  consults. Otherwise it refuses beyond coverage.
- **Replay** re-derives that choice, or that refusal, from the
  receipt-bound ledger. An earlier receipt binds an earlier head, so a
  later release never changes an earlier refusal. A supplied lineage that
  omits or reorders a version changes the head and refuses.
- **The acceptance cases** use a synthetic ledger:
  - T2 through 2027;
  - T3 and T4 covering 2028, with T3 omitted;
  - a later release after an earlier coverage refusal;
  - an amendment opening a new epoch.

**The ATR input.** `atr_from_daily_bars` receives the fixed-origin daily
bars whose origin is at or before the decision, in order. This enforces the
point-in-time cutoff when the sequence is prepared.

### POSTP1-001V2R1 design re-review 6 (2026-12-18): FAIL

In the same Codex session, at `c476473`.
- **ADDRESSED:** R5-3 (reward tier 3).
- **PARTLY ADDRESSED:** R5-1, R5-2, R5-4 and R5-5.

The findings, CONFIRMED with offline probes:

| Id | Severity | Finding |
| --- | --- | --- |
| R6-1 | P1 | **Two observation cases have no outcome.** An observation that fails verification, with no separate adverse or failure attempt, matches no row. A verified, timely but unusable observation, such as a CVD hour with a reconnect (`interval_complete=False`), would be `ELIGIBLE` although the selector discards it. Keys in a refused scope need a per-key reason. |
| R6-2 | P1 | **Q20's exception reaches only the universe.** V1 states completeness separately in the setup metric's denominator and in the eligibility composition's detector-vector input. One Q20-aware completeness rule must cover all three, keeping the full owner result for replay and comparing its categorical state. |
| R6-3 | P1 | **Two long-side inputs have no EPIC X producer:** Bullish Reset's `correction_from_local_high_fraction`, and `severe_crowding_flagged`, shared by Bull Trend Continuation and the hard veto. Their EPIC Y definitions are references only, under Q5. Left missing, either empties the setup universe. |
| R6-4 | P1 | **An amendment can be admitted and then ignored.** In its new epoch, the earliest-admissible rule still picks T2, and a later extension cannot reproduce both T2's and the amendment's rows. An epoch-specific binding and baseline are needed. |
| R6-5 | P1 | **Release admission is unspecified.** The design does not say what authorized record admits a ledger entry, how its PASS is matched to the exact table, or that each receipt's ledger head must extend the previous one. |

The review also notes that the capitulation detector reports incomplete on
an ordinary day without a capitulation event, since its two event times are
absent. Under V1's rule that excludes such a day from the setup universe.

**Owner questions:** the correction and crowding definitions (R6-3); release
admission and the amendment baseline (R6-4, R6-5). Raised from the review's
notes: the capitulation event-absence rule.

**Disposition:** the design is revised a seventh time after the owner's
answers, then re-reviewed. No code is written.

### POSTP1-001V2R1 owner rulings on re-review 6's questions (2026-12-18)

The owner chose the recommended option on each:
23. **Q23 — the local high: the owner's EPIC Y rule, adopted as EPIC X's
    own.**
    - **The value:** the distance below the trailing 52-week high, from the
      Phase-1 52-week-high-distance owner with its sign flipped.
    - **When:** at the last completed weekly close visible at the decision.
    - **The band:** the configuration's [0.08, 0.25] applies unchanged.
24. **Q24 — severe crowding is the `CROWDING` flag.** This is the owner's
    EPIC Y rule, adopted as EPIC X's own.
    - **The value:** `calculate_crowding_flag`'s result with the frozen
      thresholds, or `None` when that result is incomplete.
    - **Where it goes:** identically to the hard veto and to Bull Trend
      Continuation.
25. **Q25 — capitulation event absence is evaluable, by a scoped change.**
    - **The scope:** like Q20, and applied through the same single
      completeness rule.
    - **The rule:** a detector whose only missing inputs are event times,
      made inapplicable by a resolved `False` flag, counts as evaluable,
      with state `NOT_DETECTED`. That is the case of no capitulation, or of
      no confirmation.
    - **Still excluded:** a genuinely unknown flag still excludes the day.
26. **Q26 — release admission is a review PASS, and an amendment sets a
    baseline.**
    - **Admission:** a release is admissible only with a frozen review
      record of its own EPIC X ticket, with verdict PASS, bound to that
      exact table hash and ledger entry.
    - **Continuity:** each receipt's ledger head must extend the previous
      receipt's head.
    - **An amendment** becomes the baseline of its new epoch, superseding
      the version it names. Later extensions in that epoch must reproduce
      the amended rows. The old epoch keeps its original binding.
    - **Testing:** R1 tests all of this with synthetic records.

### POSTP1-001V2R1 seventh revision (2026-12-18, after re-review 6)

This addresses R6-1..R6-5 under rulings Q1-Q26. Where it differs, it
replaces the sixth revision. R5-3 stands as accepted.

**R6-1 — the complete capture outcome.**
- **Each key's capture outcome**, by the first matching rule. All attempts
  are kept whatever the outcome:

  | Outcome | When |
  | --- | --- |
  | `ELIGIBLE_USABLE` | a verified observation, effective at or before the cutoff, that the family's native usability predicate accepts |
  | `ELIGIBLE_UNUSABLE` | a verified, timely observation that the family's own usability predicate rejects, with its native reason. For CVD, the predicate is `interval_complete`, so an hour with a reconnect lands here |
  | `NOT_YET_AVAILABLE` | an observation covers the key but is effective only after the cutoff |
  | `CONTRADICTORY` | an observation attempt whose replay fails family verification of its identity or payload. This is an integrity record: missing to the owner, never treated as adverse, and flagged in the census evidence wherever it appears |
  | `ADVERSE` | an adverse attempt covers the key |
  | `FAILED` | a failure attempt covers the key |
  | `UNATTEMPTED` | nothing covers the key |
- **Usability predicates:** each family's predicate is named in the capture
  plan from its certified pre-selection filter.
- **Scope roles:** each key also gets one of:
  - `SELECTED`;
  - `ELIGIBLE_NOT_SELECTED`, with the selector's reason;
  - `SCOPE_REFUSED`, where every eligible key in a refused scope carries
    the scope's refusal reason;
  - `NOT_ELIGIBLE`, where the capture outcome says why.
- **The tests:** a contradictory observation, a reconnect hour, and a
  refused scope.

**R6-2, Q20 and Q25 — one completeness rule,
`SETUP_DETECTOR_EVALUABLE_V1`.**
- **The rule:** a detector is evaluable on a track when its owner result is
  complete. It is also evaluable when its only missing inputs are:
  - the bearish detector's two inert flags (Q20);
  - `capitulation_detected_at`, when `capitulation_flagged` is resolved
    `False` (Q25);
  - `confirmation_at`, when `confirmation_triggered` is resolved `False`
    (Q25).
- **Where it applies, alike:**
  - the `SETUP_EVALUABLE` universe;
  - the setup metric's denominator;
  - the detector-vector input of R1's eligibility composition.
- **What is compared:** each detector's categorical state, `DETECTED` or
  `NOT_DETECTED`. The full owner result is kept for replay verification.
- **The record:** the rule is listed in R1's semantic diff from V1, with
  both rulings.
- **The tests:**
  - an ordinary day with no capitulation enters the setup universe;
  - the exception reaches a resolved eligibility result and a sizing
    opportunity;
  - an unknown flag, or a long detector's missing input, still excludes.

**R6-3, Q23 and Q24 — the two long-side producers.**
- **`correction_from_local_high_fraction`** is the negation of the last
  value of `fifty_two_week_high_distance_from_weekly_bars`. That owner runs
  over the fixed-origin canonical weekly bars visible at the decision. The
  value equals `(H_52W - P) / H_52W`, with `P` the last completed weekly
  close. The detector applies its band unchanged.
  - **Warmup:** the owner's own 52-week history requirement enters the
    warmup table by V1's rule. It does not delay evaluability, which
    `VOL_PERCENTILE_2Y`'s 386 sessions already exceed.
- **`severe_crowding_flagged`** is `calculate_crowding_flag(...)`:
  - **its inputs:** the funding z-score, the basis z-score and the
    open-interest intensity percentile, from the positioning owners'
    outputs as the composition already produces them at the decision;
  - **its thresholds:** `positioning_flags.crowding`;
  - **its value:** `.flagged` when the result is complete, otherwise
    `None`;
  - **where it goes:** identically to the hard veto and to Bull Trend
    Continuation, with its reason codes as source evidence.

**R6-4, R6-5 and Q26 — release admission and epochs.**
- **The review record:** `CLOSURE_TABLE_RELEASE_REVIEW_RECORD_V1` is frozen
  in R1. It holds:
  - the ticket identity;
  - the reviewed table's `definition_sha256`;
  - the ledger entry's digest;
  - the verdict;
  - the review date and session.

  An entry is admissible only with a record whose verdict is PASS and whose
  two digests match it exactly.
- **Continuity:** each receipt's ledger head must equal the previous
  receipt's head, or extend it by appending admissible entries. The earlier
  entry list must be a prefix. A regressed or forked ledger refuses.
- **Epochs:** each epoch has a baseline. The genesis epoch's baseline is
  T2.
  - **An amendment** names the version it supersedes, and its own amendment
    ticket opens a new epoch under V1's change procedure. In that epoch the
    amendment is the baseline. The superseded version and its predecessors
    are not admissible there.
  - **Within an epoch,** a decision takes the earliest admissible version
    in the epoch's chain, the baseline and then its extensions, whose
    coverage contains every date it consults.
  - **An extension** must reproduce every row of its epoch's baseline and
    of the earlier extensions in that epoch.
  - **The old epoch** keeps its original binding. Its selections are
    re-derived from its receipt-bound ledger and its epoch identity.
- **The tests:**
  - a review record for a different table hash, and a FAIL record, each
    refuse;
  - a regressed, and a forked, ledger in a later receipt each refuse;
  - in an amendment epoch, the amended closure is returned, and the old
    epoch returns the original;
  - an extension after an amendment reproduces the amended rows.

### POSTP1-001V2R1 design re-review 7 (2026-12-18): FAIL

In the same Codex session, at `69dd46b`.
- **ADDRESSED:** R6-2 (one completeness rule), R6-3 (the two long-side
  producers) and R6-4 (the amendment baseline).
- **PARTLY ADDRESSED:** R6-1 and R6-5.

The findings, CONFIRMED with offline probes:

| Id | Severity | Finding |
| --- | --- | --- |
| R7-1 | P1 | **A hash cycle:** the ledger entry holds the review record's digest, and the review record holds the entry's digest, so neither can be finalized. A canonical release payload, hashed before review, must break it. |
| R7-2 | P1 | **Capture labels must not filter the selector's inputs.** A contradictory revision made V1's CVD selector refuse a complete grid, while treating it as missing let the grid select. A verified reconnect record made the liquidation reducer return `INVALID` (`DUPLICATE_INTERVAL_IDENTITY`), while dropping it gave `COMPLETE`. Native integrity and duplicate checks must run on the scope's native inputs. |
| R7-3 | P1 | **The capitulation inputs** still have no replay rule: which flag sequence defines the episode, which instant is `capitulation_detected_at`, and which confirmation, reclaim or higher low, supplies `confirmation_at`. A 12-day lag detected, and a 15-day lag did not. |
| R7-4 | P2 | **T2's successor text** still requires equality with every earlier version. It must match Q26's per-epoch rule. |

**Owner question:** the capitulation episode and confirmation rule (R7-3).

**Disposition:** the design is revised an eighth time after the owner's
answer, then re-reviewed. No code is written.

### POSTP1-001V2R1 owner ruling on re-review 7's question (2026-12-18)

27. **Q27 — the capitulation episode and confirmation: the owner's EPIC Y
    rule, adopted as EPIC X's own.** The owner chose the recommended
    option.
    - **The episode:** a `CAPITULATION` flag at any daily decision within
      the configured maximum confirmation lag. It starts at the first day
      of the consecutive flagged run that ends at the latest flag.
    - **Unknowns:**
      - with no flag, an unknown day in the window makes the result
        unknown;
      - a run preceded by an unknown day has an unknown start, and fails
        closed.
    - **The confirmation:** the Phase-1 higher-low trigger, on the latest
      weekly swing low. It counts only when it fires at the decision.

### POSTP1-001V2R1 eighth revision (2026-12-18, after re-review 7)

This addresses R7-1..R7-4 under rulings Q1-Q27. Where it differs, it
replaces the seventh revision. R6-2, R6-3 and R6-4 stand as accepted.

**R7-1 — the release digests, in dependency order.**
1. **The release payload** is canonical JSON hashed before review. It holds
   the version identity, the predecessor, the table's `definition_sha256`,
   the coverage, the kind (`EXTENSION` or `AMENDMENT`), the superseded
   version for an amendment, and the epoch. Its digest is the
   `release_payload_sha256`.
2. **The review record** (`CLOSURE_TABLE_RELEASE_REVIEW_RECORD_V1`) binds the
   `release_payload_sha256`, the table's `definition_sha256`, the verdict,
   the ticket identity, and the review date and session. It does not hold
   the entry's digest.
3. **The ledger entry** binds the sequence number, the payload and the
   review record's digest. The entry digest is computed last.

There is no cycle. The PASS itself is established by the release ticket's
review record, committed under EPIC X (Q26). Matching digests establish
only content identity. The acceptance fixture builds the genesis entry for
T2 and one later release in this order.

**R7-2 — capture labels describe; they never filter.**
1. **Admission:** the attempts admitted are those in the receipt chain up
   to the decision's receipt.
2. **The native inputs:** each family's certified selector or reducer
   receives every admitted attempt of its scope in its native form. That
   includes contradictory, unusable, duplicate and late records. Its own
   replay, verification, point-in-time filter, duplicate and integrity
   checks run exactly as certified. R1 removes nothing.
   - In the CVD case, the native replay of an unresolvable revision
     refuses the window.
   - In the liquidation case, a reconnect record beside its retry gives
     `INVALID` with `DUPLICATE_INTERVAL_IDENTITY`, as certified.
3. **The scope's result is authoritative:** a selection, a missing input or
   a refusal.
4. **Labels come afterwards.** The capture labels and scope roles are then
   derived from the attempts and the native verification results, for
   evidence only.
   - **Effective time** is the one the family's verification derives,
     before any label of late or eligible.
   - **A refused scope** gives each of its keys `SCOPE_REFUSED`, with the
     native reason.
- **The tests:**
  - the CVD contradictory-revision refusal;
  - the liquidation reconnect `INVALID`;
  - a late-only key;
  - in each, the scope result equals the certified function's result on
    the same inputs.

**R7-3 and Q27 — the capitulation inputs, by named owners.** The history is
the fixed-origin daily decisions' own `calculate_capitulation_flag` results
in the track's recomputed chronology. A day with no daily decision, or with
an incomplete flag, is unknown.
- **`capitulation_flagged` and `capitulation_detected_at`** apply over the
  window of the last `max_confirmation_lag_days` daily decisions,
  inclusive, with the frozen value of 14:
  - **a flag in the window:** `capitulation_flagged = True`, and
    `capitulation_detected_at` is the first day of the consecutive flagged
    run ending at the latest flag. If that run is preceded by an unknown
    day, `capitulation_detected_at` is `None`.
  - **no flag:** `capitulation_flagged = False` when every day in the
    window is known, otherwise `None`.
- **`confirmation_triggered` and `confirmation_at`** come from
  `evaluate_higher_low_trigger`. It runs on the latest weekly swing low
  visible at the decision, from the Q19 weekly levels, with the
  `entry_triggers.higher_low` configuration and the fixed-origin daily bars:
  - **no visible swing low:** `False` and `None`;
  - **a missing source bar:** `None` and `None`;
  - **otherwise:** `True` and its `detected_at` only when it triggers at the
    decision, else `False` and `None`.
- **Under Q25,** a resolved `False` makes its timestamp inapplicable.
- **The tests:**
  - a 12-day lag detects and a 15-day lag does not;
  - a run preceded by an unknown day fails closed;
  - a resolved negative over a fully known window is evaluable.

**R7-4 — T2's successor wording.** It now follows Q26: an extension
reproduces the rows of its epoch's baseline and of the earlier extensions
in that epoch. Updated in the T2 ticket block.

### POSTP1-001V2R1 design re-review 8 (2026-12-18): FAIL

In the same Codex session, at `89c4af9`.
- **ADDRESSED:** R7-1 (the release digests) and R7-4 (T2's successor
  wording).
- **PARTLY ADDRESSED:** R7-2 and R7-3.

The findings, CONFIRMED with offline probes:

| Id | Severity | Finding |
| --- | --- | --- |
| R8-1 | P1 | **Liquidation revisions:** V1 requires the adapter to select the latest available revision per interval before aggregation, and the daily reducer has no revision selector. Passing an original hour and its legitimate restatement gave `INVALID` (`DUPLICATE_INTERVAL_IDENTITY`); the selected restatement alone gave `COMPLETE`. All attempts must be kept for audit, verified, selected per interval as certified, and only then reduced. |
| R8-2 | P1 | **The liquidation cutoff:** `replay_verified_liquidation_hour` reclassifies with the surface's stored `decision_time`, and the reducer takes no consuming cutoff. The same evidence replays as `LATE` at the hourly cutoff and `OBSERVED_WITH_EVENTS` at a later stored cutoff, which changes the day from `INCOMPLETE` to `COMPLETE`. The classification cutoff must be bound to an authorized receipt and the consuming point-in-time boundary enforced. |
| R8-3 | P1 | **The capitulation window** from `t-14d` through `t` inclusive is 15 scheduled cutoffs, not "the last 14 daily decisions". The run-start walk must continue before the boundary while days stay flagged. |

**Owner questions:** the cutoff that classifies a late hour for the daily
consumer (R8-2); and the tie rule for distinct liquidation revisions with the
same latest verified availability (R8-1).

**Disposition:** the design is revised a ninth time after the owner's
answers, then re-reviewed. No code is written.

### POSTP1-001V2R1 owner rulings on re-review 8's questions (2026-12-18)

The owner chose the recommended option on each:
28. **Q28 — a late hour is classified at the daily decision's cutoff.** This
    follows Q13. The hourly decision's own output stays fixed. The daily
    consumer reads raw evidence under its own receipt, so an hour counts for
    the daily total if it arrived before the daily cutoff. Historical daily
    totals in the percentile history stay fixed at their own origins.
29. **Q29 — a liquidation tie refuses the hour.** When two distinct, valid
    revisions of one hour share the latest verified `available_at`, the
    hour refuses, as V1's CVD and market-cap selectors do. That hour is
    unusable, so its day is `INCOMPLETE`. This fails closed.

### POSTP1-001V2R1 ninth revision (2026-12-18, after re-review 8)

This addresses R8-1..R8-3 under rulings Q1-Q29. Where it differs, it
replaces the eighth revision. R7-1 and R7-4 stand as accepted.

**R8-1 and Q29 — the liquidation path, in V1's order.** "R1 removes nothing"
from the eighth revision now means that nothing is dropped from the
evidence. Each family's certified pre-selection stages still run, in their
certified order. For liquidations:
1. **All attempts are kept** for audit.
2. **Each hourly attempt is verified** by `replay_verified_liquidation_hour`
   under the cutoff rule below. A conflicting duplicate of one revision,
   that is one revision identity with different content, is `INVALID` as
   V1 freezes.
3. **Per interval,** the latest available verified revision is selected,
   as V1's adapter contract requires.
   - **A tie** between distinct valid revisions at the winning
     availability refuses that hour (Q29). It is recorded as unusable, with
     the reason `LIQUIDATION_REVISION_TIE`.
4. **The daily reducer** receives exactly one selected hourly surface per
   interval, or none.

The tests cover:
- a legitimate restatement, giving `COMPLETE`;
- a conflicting duplicate, giving `INVALID`;
- a winning tie, giving `INCOMPLETE`.

They run along the full path from the receipt to the percentile, not on the
reducer alone.

**R8-2 and Q28 — the liquidation cutoff.**
- **The hourly decision's own output:** each hourly surface is classified
  with `decision_time` equal to that hourly decision's receipt cutoff.
- **The daily total originating at a daily decision:** it is built from
  surfaces re-verified with `decision_time` equal to that daily decision's
  receipt cutoff. An hour that arrived after its hourly cutoff but before
  the daily cutoff therefore counts.
- **Verification:** R1 checks that the stored `decision_time` equals the
  bound receipt's cutoff, and refuses otherwise.
- **The point-in-time boundary:** R1 enforces `available_at <=
  decision_time` on the daily value. The reducer reports the daily value's
  `available_at` as the maximum hourly `available_at`.
- **The percentile history** uses each earlier day's daily value as fixed at
  its own origin, with that origin's cutoff verified. A later decision
  never re-verifies it.

**R8-3 and Q27 — the capitulation window's endpoints.**
- **The window:** the scheduled daily cutoffs from `t - 14 days` through
  `t`, inclusive, which is 15 cutoffs. Q27's "within the configured maximum
  confirmation lag" means a flag no older than 14 days.
- **The latest flag** must lie inside the window. The run-start walk then
  continues before `t - 14 days` for as long as the days stay flagged.
- **The start:** the run starts at its first flagged day. If the day just
  before it is unknown, `capitulation_detected_at` is `None`.
- **The tests:**
  - the only flag at `t - 14 days` with a fresh confirmation at `t`
    detects;
  - a run from `t - 15 days` through `t - 14 days` starts at `t - 15 days`
    and is too stale;
  - an unknown day just before a run gives `None`;
  - each case runs through to the setup comparison and the eligibility
    composition under Q25.

### POSTP1-001V2R1 design re-review 9 (2026-12-18): FAIL

In the same Codex session, at `abbf364`.
- **ADDRESSED:** R8-3 (the capitulation window).
- **PARTLY ADDRESSED:** R8-1 and R8-2.

No owner questions. The findings, CONFIRMED with offline probes:

| Id | Severity | Finding |
| --- | --- | --- |
| R9-1 | P1 | **The daily-cutoff surface has no derivation.** `replay_verified_liquidation_hour` reads `decision_time` from the persisted surface and must reproduce it, so on the hourly surface it keeps `LATE`. Classifying the same raw completeness evidence at the daily cutoff gives a different surface digest, which the reducer can resolve only if it is a resolvable record. That derivation and its binding must be frozen. |
| R9-2 | P1 | **The one-or-none handoff** turns a conflicting duplicate into `INCOMPLETE` (`EXACT_24_HOUR_CENSUS_MISMATCH`) instead of `INVALID`. The reducer never sees the revision identity. The conflict must determine `INVALID` before aggregation can collapse it into missingness. |

### POSTP1-001V2R1 tenth revision (2026-12-18, after re-review 9)

This addresses R9-1 and R9-2 under rulings Q1-Q29. Where it differs, it
replaces the ninth revision. R8-3 stands as accepted.

**R9-1 — the daily-cutoff liquidation surface, derived and resolved.**
1. **The source:** for each hour of a day consumed by the daily decision at
   cutoff `d`, the source is the selected hourly revision's committed raw
   completeness evidence.
2. **The derivation:** R1 calls `replay_stream_interval_completeness` on
   that evidence's digest, then `classify_liquidation_interval(completeness,
   decision_time=d)`. The result is a *daily-cutoff surface*. It has its own
   record digest, with the same raw evidence and the same effective
   availability.
3. **The binding:** each daily-cutoff surface is bound, in a derivation
   record, to:
   - the daily receipt, by its sequence, cutoff and digest;
   - the source revision's record digest;
   - the completeness evidence digest.
4. **The resolver:** R1's resolver serves daily-cutoff surfaces as derived
   records, under `VERIFIED_LIQUIDATION_HOUR_VERSION`. On every replay, R1
   re-derives each one from its source evidence and its bound receipt's
   cutoff, and compares digests. A prebuilt surface is never accepted.
5. **The original hourly surface** keeps its hourly cutoff and its
   classification, for example `LATE`, for the hourly decision's own use.

The tests cover:
- one piece of raw evidence, giving two surfaces with two digests: `LATE`
  at the hourly cutoff, and usable at the daily cutoff;
- a daily-cutoff surface claiming a cutoff other than its bound receipt's,
  which refuses;
- a prebuilt surface that cannot be re-derived from its source evidence,
  which refuses;
- a restatement arriving after a historical day's origin, which leaves that
  day's fixed contribution to the percentile history unchanged.

**R9-2 — selection outcomes carried into the day's status.** Selection
yields one of four outcomes for each interval:

| Outcome | What the reducer receives |
| --- | --- |
| `SELECTED` | the selected revision's daily-cutoff surface |
| `REVISION_CONFLICT` | both conflicting surfaces, so that its certified duplicate check returns `INVALID` with `DUPLICATE_INTERVAL_IDENTITY` |
| `REVISION_TIE` | nothing for that interval, so it returns `INCOMPLETE` with `EXACT_24_HOUR_CENSUS_MISMATCH` |
| `NONE` | nothing for that interval |

- **A `REVISION_CONFLICT`** is one revision identity with different
  content. It makes the day `INVALID` at the selection stage, with cause
  `LIQUIDATION_REVISION_CONFLICT`. R1 refuses if the reducer's status
  disagrees.
- **A `REVISION_TIE`** carries `LIQUIDATION_REVISION_TIE` in the selection
  evidence (Q29).

The full-path tests check each day's status and its causes. A tied day and
a conflicted day are both checked, and neither enters the percentile
history.

### POSTP1-001V2R1 design re-review 10 (2026-12-18): PASS WITH NON-BLOCKING FINDINGS — design final

In the same Codex session, at `b184878`. R9-1 and R9-2 are ADDRESSED, and
no design blocker remains in the earlier findings. There are no owner
questions. "The design is ready to implement."

| Id | Severity | Finding | Disposition |
| --- | --- | --- | --- |
| R10-1 | P2 | The tenth revision does not order the two conflicting surfaces it hands the reducer. The reducer keeps the first one per interval, so reversing them changes the invalid day's retained digests and record digest. The day is `INVALID` either way and enters no percentile. | **Resolved in the design text**, as an implementation detail under the existing determinism rule. See below. |

**The R10-1 resolution.**
- **The order:** for a `REVISION_CONFLICT`, the reducer receives the
  conflicting surfaces sorted by their record digest, ascending.
- **The evidence:** every conflicting surface is kept in the selection
  evidence, in the same order.
- **The test:** the permuted-input check runs on this refusal path, and
  both input orders give byte-identical day records.

**What the design PASS means:**
- **Unlocked:** R1's implementation may begin.
- **Not yet allowed:** R1's freeze waits for `POSTP1-002V2A-T2` PASS (Q15),
  since R1 binds T2's exact hash.
- **Required:** the exact-hash review of the implementation.

The implementation follows the design as amended through the tenth
revision, with rulings D1-D4 and Q1-Q29.

### POSTP1-001V2R1 implementation plan and owner ruling Q30 (2026-12-21)

**The implementation follows the final design** as amended through the tenth
revision, with rulings D1-D4 and Q1-Q29. It binds T2's definition
`070ad1d89e392e9cb0f19fcd5b27b37ca1d4f52c55f4a73d85e26f54848b5e5a` as the
genesis of the closure-table release ledger.

**Q30 — review each stage.** The owner chose the recommended option. Each
stage is committed with its tests and has a focused independent Codex review.
Its findings are fixed before the next stage starts. The required exact-hash
xHigh review of the frozen whole follows stage 5.

| Stage | Scope (design references) |
| --- | --- |
| 1 | The capture contract (Q6, Q9, R3-1, R4-1, R5-1, R6-1, R7-2), meaning attempt records, the receipt chain against an authorized head, key capture outcomes and scope roles. The closure-table release ledger (Q18, Q22, Q26, R7-1). Per-family selection by V1's certified CVD and market-cap selectors. |
| 2 | Canonical-bar origins and the fresh/fixed edge rule (R2-5, R3-4, Q13, Q19's monthly sessions); the liquidation path (Q28, Q29, R8-1, R8-2, R9-1, R9-2, R10-1) |
| 3 | The daily composition (Q8, Q11, Q14, Q16, Q19-Q27, R2-3, R3-2, R3-3, R4-2, R4-3); the recomputed track chronology and the stop in force (R2-4, R3-3) |
| 4 | The ETF adapter on T2 through the ledger (Q2, Q7, Q10); the SQL key projection (R2-6, R3-6, R4-6); the drift inventory and runtime binding (Q4, R2-7, R3-7); owner-local Decimal pinning (RR9) |
| 5 | The eight-metric acceptance graph with real owner-derived inclusion and exclusion; the parent and its children; the semantic diff; the namespace and the freeze |

**Q31 — the capture plan instance binds at use (2026-12-21).** The owner chose
the recommended option. It revises Q6 for the families V1 leaves silent.
- **What R1 freezes:**
  - the capture plan's schema and its validation;
  - the facts V1 states: the OHLCV providers and their hourly grid, CVD's fixed
    provider and instrument, market cap's poll schedule, and Kraken's
    `PI_XBTUSD` liquidation census.
- **What POSTP1-004 supplies:** the full plan instance, a separately reviewed
  version, before collection. It names the providers, instruments, expiries
  and schedules for derivatives, ETF flows, perp volume and the macro and
  on-chain series, which no Phase-1 owner chooses today.
- **The binding:** each epoch's genesis receipt binds the plan instance's
  digest, as the receipt contract already requires. This parallels the
  reference instance (RR4) and later closure tables (Q18).
- **Acceptance:** R1's acceptance uses a synthetic plan instance.

**The modules.** The parent and entry point is
`btc_predictor/research/prospective_integration_corpus_v2_r1.py`, as the brief
names it. The stages' machinery sits in companion modules beside it, named for
their stage, so that no single module grows past review. Each new module is
added to the two EPIC Y post-freeze guard lists (owner ruling 2026-12-19). The
V1, V2, source-integrity and closure-table modules are reused unchanged.

### POSTP1-001V2R1 stage 1 review (2026-12-21): FAIL

The review resumed the design reviewer's Codex session, at `682eed7`. All 42
stage-1 tests passed. The findings, CONFIRMED with offline probes:

| Id | Severity | Finding |
| --- | --- | --- |
| S1-1 | P1 | **Verified evidence stays mutable.** The receipt chain kept the caller's nested lists, and `receipt_at` exposed internal records, so an attempt appended after verification was admitted at an earlier cutoff. The census checked only the plan's declared digest, so an edited plan carrying the old digest was used. |
| S1-2 | P1 | **The committed keys are checked only for labels.** A valid observation bound to the wrong hour was selected. A caller-supplied `scope_times` could also differ from the selector's scope. The census and the selector need one derived scope, and a key mismatch must reach the scope's integrity result. |
| S1-3 | P1 | **Preprocessing hides native refusals.** Skipping attempts not labelled `OBSERVATION` that carry a native record, and collapsing duplicates by native digest, turned V1's duplicate-revision and winning-tie refusals into selections. |
| S1-4 | P1 | **Q31 validation.** It treated V1's facts as a subset, so it accepted an extra CVD identity and a second cadence. Its schedule kinds cannot express an eight-hour funding schedule or market cap's 00:45 UTC poll, its retries and its hard cutoff. |
| S1-5 | P1 | **Ledger continuity** compared closure dates, not frozen rows. A changed `closure_type` was admitted, and identical venue-disagreement rows could not be compared. |
| S1-6 | P1 | **The census record** omitted the receipt and plan digests, the attempts by key, the selected records and the outputs. Missing input and an integrity refusal shared one flag. |
| S1-7 | P2 | **A malformed sealed native record** escaped as an untyped `KeyError`. |

No owner questions. **Disposition:** each finding is fixed, as a distinct
commit, before stage 2.

### POSTP1-001V2R1 stage 1 re-reviews (2026-12-21): PASS WITH NON-BLOCKING FINDINGS — stage 1 closed

The stage-1 review's findings, S1-1 to S1-7, took seven re-reviews in the same
Codex session. Each round's findings were fixed as a distinct commit:

| Round | Commit | Findings fixed |
| --- | --- | --- |
| Review | `e69d564` | S1-1 to S1-7 |
| Re-review 1 | `18d4967` | S1R1-1 to S1R1-5 |
| Re-review 2 | `f4a6f41` | S1R2-1 to S1R2-4 |
| Re-review 3 | `5643e92` | S1R3-1 to S1R3-4 |
| Re-review 4 | `3a5d5a5` | S1R4-1 to S1R4-4 |
| Re-review 5 | `66d8fff` | S1R5-1 to S1R5-3 |
| Re-review 6 | `9d4444c` | S1R6-1 and S1R6-2 |

The rules the fixes settled on:
- **Verified evidence is held immutable.** The plan is validated again at use.
- **Each family's selector receives its certified scope:**
  - CVD receives its 21-hour grid.
  - Market cap receives every date through the required date. Its keys span
    that scope, so every date it can select has a key.
- **Scope membership follows what an attempt declares,** never verification
  success and never its family label. An attempt is a member when:
  - it claims one of the scope's keys, whose digest names the family; or
  - its native record declares one of the family's plan identities at an
    observation time that, floored to the family's grid, lies in the scope.
- **Only an attempt of the scope can refuse it.** Problem attempts elsewhere
  are recorded in the census's lists. An attempt declaring the family's
  identity stays in the audit wherever it falls.
- **Every native-bearing attempt reaches V1 as is,** whatever its label and
  however many attempts name the record, so V1's duplicate, tie and integrity
  rules decide.
- **Attempt envelopes** are validated by one shared rule set, in the builder
  and in replay alike.
- **The census record binds** the decision's own receipt, the plan, the scope
  keys, the attempts by key, the selected native records, the outputs, a typed
  scope outcome and the native unusability reasons.
- **The ledger** compares frozen rows, never closure dates.

**Re-review 7, at `9d4444c`:** PASS WITH NON-BLOCKING FINDINGS. Every
stage-1 finding is FIXED, and 93 tests pass. The one P3, S1R7-1, is that the
builder rejected valid `Sequence[str]` inputs other than lists and tuples. It
was fixed in the next commit, and the stage-2 review is asked to confirm it.

**Stage 1 is closed.** Stage 2 starts: canonical-bar origins and the liquidation
path.


### POSTP1-001V2R1 stage 2 implementation (2026-12-21)

Stage 2 is commit `72fea6c`, with 41 tests in
`btc_predictor/tests/test_prospective_r1_stage2.py`. Both new modules are on the
two EPIC Y guard lists.

**Canonical-bar origins and the edge rule** (`prospective_r1_bars.py`; RR6, R2-5
and Q12, R3-4 and Q13, Q19):
- **Hourly bars** are captured as `PROSPECTIVE_OHLCV_HOUR_V1` native records: the
  owner's `OhlcvBar` with its `observation_time`. Their `available_at` is the
  later of the bar's close and its ingestion, which restates V1's
  `raw_provider_ohlcv` rule exactly.
- **The OHLCV selector** runs the owner's own point-in-time predicate, then its
  one-series and one-bar-per-hour checks, among the eligible bars of each
  provider.
- **Origins:** a session is derived at the decision five minutes after it
  closes. For a day that is V1's `STRATEGY_DAILY` decision, which the day's last
  hourly decision shares. A week's is Monday `00:05`, and a month's is the first
  daily decision of the next month.
- **The derivation** runs `build_canonical_market_bars` once, at the origin, on
  the constituent hours that origin's receipt admits, with `data_available_at`
  equal to its cutoff. Its sealed record binds the origin receipt, the census and
  each provider's bar, or its explicit absence.
- **Later decisions** read `FixedSessionBars`, built only by verifying each
  derivation once at its own origin. A session whose origin follows the decision
  is invisible to it. A rederived record refuses, so a bar absent at its origin
  stays absent. Every session the chain can derive, from the first whose origin
  is at or after the genesis through the decision, must be present: an omitted
  session refuses and never shortens a lookback.
- **Raw hourly reads,** such as the stop classifier's current and prior hours,
  are one OHLCV census under the consuming decision's own receipt (Q13).
- **The edge rules** are frozen in the stage's contract. Each edge is either
  fresh at the consuming decision or fixed at its origin.

**The liquidation path** (`prospective_r1_liquidation.py`; R8-1 and Q29, R8-2
and Q28, R9-1, R9-2 and R10-1):
- **Capture:** each captured revision is a
  `PROSPECTIVE_LIQUIDATION_HOUR_REVISION_V1` native record. It names the revision,
  as V1's capture row does, and binds the hourly surface by digest. That surface
  must be classified at its hourly decision's receipt cutoff.
- **Selection, per interval,** among the revisions available at the cutoff:
  - one revision identity with different content is `REVISION_CONFLICT`;
  - otherwise the latest `available_at` wins;
  - distinct revisions tied at the winning availability are `REVISION_TIE`;
  - no candidate is `NONE`.
- **The daily-cutoff surface:** the selected revision's completeness evidence is
  classified at the daily decision's cutoff. A derivation record binds the
  result to the daily receipt, the source revision and the evidence. R1's
  resolver serves it only by re-deriving it.
- **The reducer** receives:
  - one surface per selected interval;
  - every conflicting surface, sorted by digest;
  - nothing for a tie or none.

  A conflict must yield `INVALID` with `DUPLICATE_INTERVAL_IDENTITY`. R1 refuses
  if the reducer disagrees, and checks the daily value's `available_at` against
  the origin.
- **The percentile** follows V1's adapter contract. It reads
  `FixedLiquidationDays`, built only by verifying each day once at its own
  origin. It uses:
  - the half-open 730-day window and the 365-observation minimum;
  - complete days only;
  - the volatility owner's midrank `_percentile_rank`.

  Every day of the window that the chain can derive must be present, so an
  omitted day refuses and never moves the percentile. Days originating before
  the genesis are not derivable, so the history starts with the epoch.

  A current day that is not complete yields no value, with
  `LIQUIDATION_FEED_UNAVAILABLE`.

**Changes to stage 1's capture module:**
- `run_census` accepts a companion module's adapter for a family it does not wire.
  It cannot replace a wired one.
- The plan's usability predicates add OHLCV and liquidations.
- `receipt_at` reads the one receipt at its scheduled position.

**Clarifications made in implementing it.** The stage-2 review is asked to judge
each:
1. The two native-record schemas.
2. The OHLCV selector calls the owner's private point-in-time and validation
   helpers.
3. One record named twice counts as one liquidation revision.
4. The hourly surface's cutoff is the hour's `STOP_HOURLY` decision instant.
5. The usability labels.
6. `LIQUIDATION_FEED_UNAVAILABLE` covers any current day that is not complete.
7. The stores are built only by verification.
8. A store that omits a derivable session or day refuses.

**Validation.**
- Full suite 22, at stage 1's close (`a2ff1bb`): 10,091 passed, 3 skipped,
  1 xfailed, 0 failed.
- At `72fea6c`: the stage-2 module, 41 passed; the stage-1 and stage-2 modules
  together, 133 passed, before the two store-omission tests were added; the two
  EPIC Y guard modules, 156 passed.

### POSTP1-001V2R1 stage 2 review (2026-12-21): FAIL

The focused review ran in the same Codex session, at `c5bc3f3`. All 137 tests it
was allowed to run passed. It confirmed S1R7-1's fix. Its findings are all
CONFIRMED:

| ID | Severity | Finding |
| --- | --- | --- |
| S2-1 | P1 | **The stores are publicly constructible.** A directly built `FixedSessionBars` or `FixedLiquidationDays` bypasses origin verification, and the readers accept records their factories refuse. |
| S2-2 | P1 | **The daily-cutoff resolver does not enforce R9-1's binding by itself.** It served a surface whose cutoff differs from its cited receipt's, served a surface under another digest, and passed a prebuilt surface through from its base. |
| S2-3 | P1 | **Pre-epoch hours can enter the first scopes.** The OHLCV and liquidation scopes ignore the epoch genesis, so hours whose own origins precede it, committed in the first receipt, gave a complete bar and a complete day. R2-5 and Q12 put every origin inside the epoch. |
| S2-4 | P2 | **Fixed bars are readable past the chain head.** The reader checks each record's origin receipt, never the consuming decision's. |
| S2-5 | P2 | **`bars_contract()` shares mutable state** with its edge rules, so changing a returned contract changes later digests. |
| S2-6 | P2 | **The restatement test stops at the day.** R8-1 asks for restatement, conflict and tie along the full path to the percentile. |

Two non-blocking notes:
- **Decimal precision:** ambient Decimal precision still changes owner output.
  Q30 places Decimal pinning in stage 4.
- **Completeness horizons:** the two stores' completeness rules use different
  horizons, the whole epoch for sessions and the 730-day window for days.

**Owner questions:**
1. When a session or day straddles the epoch's genesis, should pre-epoch hours
   leave a fixed absent or incomplete result, or should their presence refuse
   the derivation?
2. Should the liquidation store's completeness cover every derivable day since
   genesis, or the current day and the 730-day window?

**Owner rulings Q32-Q33 (2026-12-22):**
- **Q32: pre-epoch inputs are outside every scope, in all four families.** An
  input whose own origin precedes the epoch's genesis is outside every census
  scope. That covers:
  - an OHLCV, liquidation or CVD hour whose hourly decision precedes the
    genesis;
  - a market-cap date before the epoch's first required date.

  Such an input is recorded in the census's audit lists and never selected. A
  session, day or window straddling the genesis is therefore absent or
  incomplete, as warmup. This changes stage 1's CVD and market-cap scopes:
  market cap's keys now start at the epoch's first required date, never at an
  earlier admitted date.
- **Q33: the liquidation store is complete from genesis.** When the percentile
  reads the store, every day the chain can derive must be present, from the
  first whose origin is at or after the genesis through the decision. The
  session store follows the same rule.

### POSTP1-001V2R1 stage 2 review fixes (2026-12-22)

The fixes are one commit, `40c5953`, under owner rulings Q32 and Q33:

| ID | Fix |
| --- | --- |
| S2-1 | `FixedSessionBars`, `FixedLiquidationDays` and stage 1's `VerifiedReceiptChain` carry a private construction token that only their verifying factories hold. A direct construction, or a copy made by `dataclasses.replace`, refuses. |
| S2-2 | The daily-cutoff re-derivation checks its binding against the authorized chain: the cited receipt, the day's origin, the hour's own hourly receipt inside the epoch, and the revision's availability at the cutoff. The resolver takes the chain, serves a surface only under its own digest, and never passes a stored hourly surface through from its base. |
| S2-3 and Q32 | An hour whose hourly decision precedes the genesis is outside the OHLCV, liquidation and CVD scopes, whenever it is committed. Market cap's keys start at the epoch's first required date. A straddling session therefore has no bar, a straddling day is `INCOMPLETE`, and a straddling CVD grid is missing, as warmup. |
| S2-4 | Both store reads require the consuming decision's own receipt. |
| S2-5 | `bars_contract()` deep-copies its edge rules. |
| S2-6 | A restatement test now runs from receipts through the fixed day into the percentile history. |
| Q33 | The liquidation store must hold every derivable day since the genesis. |

**Stage-1 tests under Q32:** the CVD and market-cap fixtures now start their
epochs early enough to keep their inputs inside the epoch. Two market-cap tests
about an older in-scope date get an epoch reaching that date. New tests show:
- a CVD grid straddling the genesis is missing, though every hour is committed;
- a market-cap date before the epoch is outside the scope, even when V1 would
  refuse it.

**Tests:** 96 stage-1 and 50 stage-2 tests pass.

### POSTP1-001V2R1 stage 2 re-review 1 (2026-12-22): FAIL

Re-review 1 ran at `50228e9`, in the same session. All 148 tests it was allowed
to run passed. S2-1, S2-4, S2-5, S2-6 and Q33 are FIXED. S2-2, S2-3 and Q32 are
PARTIALLY FIXED. There are no owner questions. The new findings are all
CONFIRMED:

| ID | Severity | Finding |
| --- | --- | --- |
| S2R1-1 | P1 | **A current key claim overrides pre-epoch exclusion.** A pre-epoch native record claiming an in-epoch key enters the scope by its claim and refuses it through the key mismatch. This happens in all four families. Under Q32 it should stay outside the scope. |
| S2R1-2 | P1 | **The daily resolver never establishes admission.** It served a revision first committed after the day's origin, which the day's own selection gives as `NONE`. R9-1 requires a committed, selected source. |
| S2R1-3 | P2 | **Excluded pre-epoch attempts disappear from the census audit.** Q32 requires the census to record them. |
| S2R1-4 | P2 | **An entirely pre-epoch request fails before any census.** Its empty key set raised "the capture plan has no ... entry". |
| S2R1-5 | P3 | **The earlier-hour CVD test now conflates the grid and the epoch boundaries.** Its old contradictory hour is also before the epoch. |

### POSTP1-001V2R1 stage 2 re-review 1 fixes (2026-12-22)

The fixes are one commit, `fbabd3a`:

| ID | Fix |
| --- | --- |
| S2R1-1 | Each family adapter states which grid slots belong to the epoch: `hour_in_epoch` for OHLCV, liquidations and CVD, and `market_cap_date_in_epoch` for market cap. An attempt whose native record declares one of the family's identities at a slot before the epoch is never a scope member, whatever key it claims. Only scope members stand for the scope's keys, so a false claim from outside never shapes a key's outcome or role. |
| S2R1-2 | The daily-cutoff resolver takes the plan and the attempts, and runs the day's own selection at each daily cutoff, once. It serves a derivation only when that selection hands its source revision to the reducer, so the revision was committed by the cutoff and selected. The standalone re-derivation applies the same check. |
| S2R1-3 | The census lists its `pre_epoch_attempts` and its `out_of_scope_attempts`. |
| S2R1-4 | A request wholly before the epoch is an empty scope rather than an error. For liquidations its hours are `NONE`. |
| S2R1-5 | The earlier-hour CVD test's epoch starts at that hour's own origin, so it tests the grid boundary alone. |

**Tests:** 98 stage-1 and 52 stage-2 tests pass.

### POSTP1-001V2R1 stage 2 re-review 2 (2026-12-22): FAIL

Re-review 2 ran at `b23a1ed`, in the same session. All 152 tests it was allowed
to run passed. S2R1-3, S2R1-4 and S2R1-5 are FIXED. S2R1-1, S2R1-2, S2-2, S2-3
and Q32 are PARTIALLY FIXED. There are no owner questions. The new findings are
all CONFIRMED:

| ID | Severity | Finding |
| --- | --- | --- |
| S2R2-1 | P1 | **Pre-epoch exclusion fails across families.** It reads only the consuming family's identity, so a pre-epoch OHLCV record claiming the required market-cap key refused the market-cap scope. Q32 applies to the input's own origin in every scope. |
| S2R2-2 | P1 | **The daily resolver mixes a cached selection with live evidence.** It kept the caller's mappings and cached the selection lazily. A warm resolver served what a cold one refused once the attempts, the plan or the evidence changed, so acceptance depended on read order. |
| S2R2-3 | P2 | **An extreme timestamp aborts the census.** An unrelated record at the last representable hour raised a raw `OverflowError` in the epoch check. |

### POSTP1-001V2R1 stage 2 re-review 2 fixes (2026-12-22)

The fixes are one commit, `f28e8eb`:

| ID | Fix |
| --- | --- |
| S2R2-1 | The capture module registers the native schemas R1 captures, by family, and each family's own grid and epoch rule. Every census reads a native record's own family from its schema, checks its identity against that family's plan entries, and places it on that family's grid. A record whose own slot precedes the epoch is never a member of any scope, whichever family's key it claims. An attempt claiming one of the scope's keys joins the census audit even when it is excluded. Families whose native schemas R1 does not yet capture are judged by their claims, as before Q32; ETF's schema arrives in stage 4. |
| S2R2-2 | The daily-cutoff resolver comes only from its factory. The factory re-derives every surface at construction, under the chain binding and the day's own selection, and the resolver holds copies under the re-derived digests. It computes nothing lazily, so read order and later changes to the caller's mappings move nothing. A resolver built from changed inputs refuses at construction. |
| S2R2-3 | The epoch check never adds to an hour at or after the genesis, and an overflow joins the census's typed native failures. |

**Tests:** 99 stage-1 and 54 stage-2 tests pass.

### POSTP1-001V2R1 stage 2 re-review 3 (2026-12-22): FAIL

Re-review 3 ran at `8afbca5`, in the same session. All 155 tests it was allowed
to run passed. S2R2-1, S2R2-3, S2-3 and Q32 are FIXED; the false-key probes
covered all 16 pairings of the four native families and four consuming scopes.
S2R2-2 and S2-2 are PARTIALLY FIXED. There are no owner questions. The new
findings are CONFIRMED:

| ID | Severity | Finding |
| --- | --- | --- |
| S2R3-1 | P2 | **The resolver snapshot still exposes live completeness evidence.** It passed completeness records through from its base, which copies only their outer mapping. Changing a returned record, or removing one from the caller's store, changed V1's reducer result. |
| S2R3-2 | P3 | **CVD can emit off-grid expected keys.** The epoch check's fast path skipped V1's exact-hour validation, so an off-grid request's handling depended on the genesis. |

### POSTP1-001V2R1 stage 2 re-review 3 fixes (2026-12-22)

The fixes are one commit, `31057dd`:

| ID | Fix |
| --- | --- |
| S2R3-1 | After re-deriving every surface, the resolver's factory replays each one as V1's reducer will, and copies in every record that replay reads. The resolver then holds only those copies and the surfaces, with no store behind it. It returns a fresh copy each time and refuses any record outside the snapshot. |
| S2R3-2 | An off-grid CVD current hour, and an off-grid hour given to the epoch check, refuse at scope construction wherever the genesis falls. |

**Tests:** 101 stage-1 and 55 stage-2 tests pass.

### POSTP1-001V2R1 stage 2 re-review 4 (2026-12-22): PASS — stage 2 closed

Re-review 4 ran at `2048de0`, in the same session. All 158 tests it was allowed
to run passed. S2R3-1, S2R3-2 and S2-2 are FIXED. There are no new findings and
no owner questions. It confirmed again that the reviewed paths follow Q31 to
Q33. That includes all 16 pairings of a pre-epoch false claim across the four
native families and four scopes.

| Round | Commit reviewed | Verdict | Findings | Fix commit |
| --- | --- | --- | --- | --- |
| Review | `72fea6c` | FAIL | S2-1 to S2-6, two owner questions (Q32, Q33) | `40c5953` |
| Re-review 1 | `40c5953` | FAIL | S2R1-1 to S2R1-5 | `fbabd3a` |
| Re-review 2 | `fbabd3a` | FAIL | S2R2-1 to S2R2-3 | `f28e8eb` |
| Re-review 3 | `f28e8eb` | FAIL | S2R3-1 and S2R3-2 | `31057dd` |
| Re-review 4 | `31057dd` | PASS | none | none |

The rules stage 2 settled on, beyond the design:
- **Verified objects come only from their factories.** The fixed stores, the
  receipt chain and the daily-cutoff resolver each hold a private token.
- **The stores are read only at a decision the chain admits.** They must hold
  every session or day the chain can derive, from the genesis.
- **The daily-cutoff resolver is a closed, verified snapshot.** Its factory
  re-derives every surface under the chain binding and the day's own selection,
  replays it as V1's reducer will, and copies in what that replay reads.
- **Each native record is judged by its own origin (Q32).** Its own schema and
  family decide this, whichever family's key it claims. A record whose own slot
  precedes the epoch is outside every scope and is recorded in the census's
  audit lists. A request wholly before the epoch is an empty scope.
- **Only scope members stand for a scope's keys.**

**Stage 2 is closed,** with 101 stage-1 and 55 stage-2 tests. Stage 3 starts:
daily composition and the stop in force.

### POSTP1-001V2R1 stage 3 owner rulings (2026-12-22)

**Full suite 23,** at stage 2's close (`03d114f`): 10,153 passed, 3 skipped,
1 xfailed, 0 failed.

Before stage 3's code, the owner ruled on three questions, choosing the
recommended option each time:
- **Q34: stage 3 stays one stage.** It is implemented whole and given one
  focused review, as Q30 planned, rather than split into an entry half and a
  management half.
- **Q35: EPIC Y's composition rules are adopted as EPIC X's own where EPIC X
  is silent.** V1's contracts fix the owner chain and the precedence, but not
  the producers of several owner inputs. Without those producers Trend, Flow,
  Volatility and Structure are never complete. Q3 forbids inventing them. The
  adopted rules are:
  - the remaining entries of the Champion Completion Spec V1, with its uniform
    z-score and percentile rules;
  - its three zero-variance guards;
  - its level-volume rule;
  - the other RBT-004 and RBT-005 composition rulings.

  This follows Q23, Q24 and Q27. EPIC X's own rulings win wherever they
  differ: Q14, Q16, Q19, Q20, Q21, Q23, Q24, Q25 and Q27. Stage 3's record
  lists every adopted rule one by one, for the focused review.
- **Q36: level volume is Bitstamp's, for both tracks.** The level-volume
  percentile uses Bitstamp's receipt-admitted hourly provider volume, as EPIC Y
  used one Bitstamp series for every venue. The control and candidate tracks
  therefore share it, and it never differs between them because of the
  reference.

### POSTP1-001V2R1 stage 3 owner rulings Q37-Q42 (2026-12-25)

While wiring the daily composition, six choices were found open: V1's
contracts, EPIC X's rulings and the adopted EPIC Y rules left them unsettled.
The owner chose the recommended option on each:
- **Q37: core ETF flow.** The Rulebook's full flow needs z(CVDSpread) and
  z(SpotDominance), and no owner or adopted rule defines those two z windows:
  the completion spec's uniform z rule names only the four trend and three ETF
  inputs. The flow owner therefore selects `ETF_CORE`, as in EPIC Y.
  `CVD_SPREAD` and `SPOT_DOMINANCE` are still computed and recorded as
  features.
- **Q38: SPOT_DOMINANCE's spot side is Bitstamp's.** Its spot volume comes from
  Bitstamp's receipt-admitted bars at the perp-volume rows' timeframe, as Q36
  rules for level volume. Both tracks share it.
- **Q39: a flat track is pre-position.** A track that has never traded, has
  closed, or had a fill missed evaluates its next entry from a fresh `WATCH`
  lifecycle, as the Phase-1 engine does. V1's `NOT_PERMITTED` for "an open,
  closed or missed track" applies only while a position is open. Read
  literally, each track could trade once per epoch.
- **Q40: WATCH is a ready setup in the WATCH band.** A long setup is selected,
  and every permission condition holds except the entry bucket, which
  `classify_entry_action` rates `WATCH` (70-79). Otherwise the slot is
  `NO_TRADE`. Risk capacity is not a WATCH condition: the risk-budget owner
  gives no budget below its lowest band, by design.
- **Q41: a missing ratio is resolved when geometry causes it.** A detector whose
  only extra missing input is `risk_reward` counts as evaluable, with state
  `NOT_DETECTED`, in two cases: that setup's reward owner is complete with no
  ratio (no reward reference, or an invalid risk), or its stop is missing for a
  geometry cause. A data-caused missing stop (RBT-004 ruling 4's data causes)
  still excludes the slot. This is applied through the same single rule,
  `SETUP_DETECTOR_EVALUABLE_V1`, as Q20 and Q25.
  - **How it was found:** in the synthetic market near new highs, the inert
    short setup has no stop (no resistance above), and a long setup's reward
    owner finds no reward reference. Permission was `NOT_COMPARABLE`, and no
    long could enter even when Bull Trend Continuation was detected with R/R
    3.3.
- **Q42: the engine runs on the close clock, with intents handed over one bar
  later.** This revises R4-3's `ingested_at = decision instant`.
  - **The problem:** with receipt-clock ingestion, the frozen Phase-1 engine
    failed at the first entry. The fill's `ENTER` is recorded at close + 5 min,
    so its resting stop becomes eligible only two bars later, and
    `stop_execution_for_position` refuses the next bar ("execution_bar must not
    precede the stop's first eligible bar").
  - **The rule:** engine bars are ingested at their close, and the engine is
    unmodified, so a stop rests from the next bar. R1 still decides at the
    receipt instant (close + 5 min), on the state after the bar. It hands each
    intent to the engine at the next callback, so the intent executes on the
    first full bar after its decision: the same bar as on the receipt clock.
  - **When that next hour is missing:** the intent expires (fail closed), and R1
    records it.

### POSTP1-001V2R1 stage 3 implementation (2026-12-25)

Stage 3 is commit `10461c9`. It implements the daily composition and the recomputed track
chronology. It also implements the reference interface (RR4), which they need.
It is written under rulings D1-D4 and Q1-Q42. It adds three modules, a fixture
module and their tests. No frozen file changed.

| Module | What it implements |
| --- | --- |
| `btc_predictor/research/prospective_r1_reference.py` | RR4's reference interface: frozen synthetic identities (`SYNTHETIC_SINGLE_PROVIDER_PASS_THROUGH_V1`), a reference hour built from one census at one cutoff with observed availability passed through, engine bars fixed at their hour's origin (Q42 close clock), and reference sessions derived once at their origin from the hours that origin's receipt admits (R2-5, RR6, Q13). The fixed store is minted, complete from the genesis, and read only at admitted decisions. |
| `btc_predictor/research/prospective_r1_composition.py` | `PROSPECTIVE_DAILY_COMPOSITION_V1` (R2-3): the 33 features, regime, flags, conviction, per-setup geometry for all four setups, the four detectors with `SETUP_DETECTOR_EVALUABLE_V1`, Q8's selection, sizing and exposure as the engine sizes, data quality, no-chase, the hard veto, the data-quality gate, `TRADE_ELIGIBILITY_COMPOSITE_OWNER_V1` and the ordered envelope in V1's vocabulary; the open-position path `EXIT` > `TRIM` > `TRAIL`/`ADD` with suppressed elements kept (Q14, Q17) and the deferred `ADD` (R4-3). |
| `btc_predictor/research/prospective_r1_chronology.py` | R2-4's recomputed chronology: the Phase-1 `run_backtest` from the flat genesis with the composition as strategy; one hash-chained entry per scheduled hourly slot, slots without a bar included; Q42's deferred hand-off; replay that recomputes and compares; the stop in force (RR5); and `ChainInputSource`, which binds every family with an R1 selector to the receipt chain. |

**The adopted rules, one by one (Q35).** The EPIC X rule wins wherever EPIC X has
one. Each rule is listed with how R1 applies it.

| # | Adopted rule (source) | How R1 applies it |
| --- | --- | --- |
| 1 | `UNIFORM_ZSCORE_V1` (completion spec section 2) | The last 20 defined prior native observations, minimum 20, population SD; a constant history refused before any float conversion. Used for `TREND_Z_M4/M12/20W/52H` and `FLOW_Z_ETF_NORM_5D/20D/FLOW_ACCEL`. |
| 2 | `UNIFORM_PERCENTILE_V1` (section 2) | History selected by time in `[D - 730 days, D)`, at least 365 values, the owner's midrank helper. Used for `RANGE_PERCENTILE` and `LEVEL_VOLUME_PERCENTILE`. |
| 3 | Trend z inputs (spec entries) | The momentum, MA-distance and 52-week-high owners over the fixed daily and weekly sessions; the trend owner is called only when all four z values and the weekly structure exist. |
| 4 | ETF z inputs (spec entries) | Per US publication day, newest first, from the window adapter's results (stage 4 supplies them). Flow acceleration comes from the flow owner, and the z history is the prior publication days. |
| 5 | `RANGE_PERCENTILE` | `TR(d) / close(d - 1 day)` over the fixed daily sessions. |
| 6 | `DOWNSIDE_RETURN` / `UPSIDE_RETURN` | One signed `R_7` from `price_momentum_from_daily_bars(lookback_periods=7)`, used by orderliness, STRESS, CAPITULATION and EUPHORIA. |
| 7 | `LEVEL_REACTION_MAGNITUDE` | The minimum net reaction over the support cluster's swing members, to the close of each member's last confirming bar. |
| 8 | `LEVEL_VOLUME_PERCENTILE` (section 4, Q36) | Bitstamp's hourly volume as the decision's receipt admits it, summed over each member's pivot span and compared with the same span at each prior UTC day; the minimum over members. |
| 9 | The three zero-variance guards (section 5) | The funding, basis and OI-growth guards on each owner's own history; a refusal withholds the z-score and health, with its guard id recorded. |
| 10 | `SEVERE_CROWDING_STATE` (Q24, adopted earlier) | `CROWDING.flagged` if complete, else `None`; to the hard veto and Bull Trend Continuation. |
| 11 | `CORRECTION_FROM_LOCAL_HIGH` (Q23) | `-HIGH_DISTANCE_52W` at the last completed weekly close. |
| 12 | `MOMENTUM_PERSISTENCE_SCORE` / `ADD_MOMENTUM_SCORE` | `100 * Phi(TREND_Z_M12)` and `100 * Phi(TREND_Z_M4)`. |
| 13 | `NEW_STRUCTURE_SCORE` | The structure owner at `P_t` under the raised trailing stop. |
| 14 | `NEW_STRUCTURAL_CONFIRMATION` | The trailing owner advanced on a higher low formed after the last accepted `ENTER` or `ADD`. |
| 15 | `REGIME_SUPPORTIVE` / `FLOW_SUPPORTIVE` / `REGIME_INVALIDATION` / `DATA_RISK_EXIT` | `BULL`/`STRONG_BULL`; flow score at least 60; a bear band now but not at entry; `False`. |
| 16 | The entry zone (RBT-004 ruling 1) | `[P_t, P_t]`. `P_t` is the close of the day's last hour, fixed at its own decision. The first full bar after `00:05` fills it only if it trades through. |
| 17 | Data quality on the last completed UTC day (ruling 3, adapted to R2-5) | Reference hours `[D-1 00:00, D-1 23:00]` as the daily receipt admits them; funding, OI and perp-volume rows observed in `(D-1 00:00, D 00:00]`, available at the decision. |
| 18 | The no-stop cause (ruling 4) | When no long setup has a stop, a data cause leaves the decision unresolved and a geometry cause gives `NO_TRADE` / `NO_VALID_STRUCTURAL_STOP`. Per setup, Q41 uses the same split. |
| 19 | Fresh triggers (ruling 6) | The reclaim trigger and the higher-low confirmation count only when they fire at the decision. |
| 20 | Native-cadence reset histories (ruling 7) | Funding and OI health at the prior daily decisions, as fixed at those decisions (RR6); flow acceleration at the prior publication days. |
| 21 | The no-chase zone (ruling 8) | The invalidation-selected support cluster. |
| 22 | The V4 STRESS and CAPITULATION mappings (rulings 2 and 8) | Flagged when only the discretionary systemic input is missing. EUPHORIA is read the same way for NO ADDING. |
| 23 | Management (RBT-005 rulings, Q14) | One intent per decision, `EXIT` > `TRIM` > `TRAIL`/`ADD`; the add is evaluated before this decision's stop move and held for its trail; risk is rechecked at the hand-off callback; `ADD_SUPERSEDED_BY_DECISION`. |
| 24 | Rulebook 24 NO ADDING (RBT-005 design) | STRESS mapped, CROWDING severe, EUPHORIA mapped; an active or unknown flag blocks the add. |
| 25 | The trail buffer (RBT-005 design) | The ATR-only buffer of a point structure. |
| 26 | Sizing as the engine sizes (RBT-005 design) | `calculate_risk_budget` on the pre-slot NAV marked at the decision bar, then `initial_position_size_for_trade`, tranche 1 at `P_t`, and `calculate_risk_at_stop` for exposure. |
| 27 | The OI unit (inventory pin) | `USD`. |

**EPIC X rules applied over the EPIC Y ones:**
- decisions at `00:05` (R2-5);
- monthly and weekly swings plus breakouts as the level families (Q19);
- weekly and monthly swing highs, filtered by `MAJOR_REWARD_TIMEFRAMES`, as
  tier 2 (R4-2);
- `range_highs=()` (Q21) and `measured_move=None` (Q16);
- all four setups have their own geometry (R2-3, R3-2). The bearish setup gets
  the same admitted levels and is compared only (Q11);
- the bearish setup's two flags are inert (Q20);
- the capitulation episode is taken over the 15 cutoffs from `t - 14 days`
  through `t`, with the run walked back past the window (Q27, R7-3, R8-3);
- `SETUP_DETECTOR_EVALUABLE_V1` (Q20, Q25, Q41) applies alike to the detector
  vector, the setup universe and permission;
- Q8's selection;
- core flow (Q37);
- Bitstamp's volume for level volume and SPOT_DOMINANCE (Q36, Q38);
- a flat track is pre-position (Q39);
- `WATCH` follows Q40;
- the engine clock follows Q42.

**Derived from V1, with nothing chosen:**
- **The regime model.** No Phase-1 owner produces the macro, on-chain or
  liquidity score, so the regime owner selects its core model. The
  `generic_series` family has no consumer in the owner chain.
- **Reference availability.** Permission's input names "both authorized
  reference roles", so each track's permission reads both roles' decision bars.
- **The data-quality failure.** It blocks through the hard veto and through the
  data-quality gate alike.

**Design decisions, for the review:**
- A reference has no volume, so its bars carry `0`, the owner's non-negative
  placeholder. Nothing reads it: the engine reads no volume, and level volume
  and SPOT_DOMINANCE take Bitstamp's.
- **Stage 4's families.** The derivatives, perp-volume and ETF families reach
  the composition as typed owner records, through `stage4`, one mapping per
  decision. Stage 3's tests synthesize them, and the chain source refuses any
  family stage 4 does not own.
- **RV_20 history.** RV_20 at each earlier session is computed from the fixed
  sessions up to that session. That prefix is complete, because a later session
  is not visible at that session's origin. A per-track memo may share these
  values between decisions and never changes a result.
- **Hand-off staleness.** An intent whose lifecycle changed between decision and
  hand-off is recorded `STALE` by R1, with the engine's own key: state, last
  event time and quantity.
- **Records.** The decision record binds the digests of the track inputs, the
  shared inputs and the pre-slot state, every owner result's completion and
  reason codes, and the full records of the setups, geometry, sizing, gates and
  management signals.

**What the synthetic run shows (control track, 2025-04-19 to 2025-05-20):**
- the warmup is unresolved for 15 days, until the capitulation window is known;
- after that, resolved `NO_TRADE`, then a `WATCH`, then a permitted
  Bull-Trend-Continuation entry, decided at `00:05`, handed over at `01:00` and
  filled on the `01:00` bar;
- daily `TRIM`s and `HOLD`s, with resting stops every hour;
- a structural stop-out.

**Tests.** `btc_predictor/tests/test_prospective_r1_stage3.py` has 35 tests, and
`btc_predictor/tests/r1_stage3_fixtures.py` builds the closed-form market. The
tests cover:
- reference identities, pass-through hours, engine bars absent at their origin,
  and session derivation, verification, store and reads;
- the adopted constants, compared with EPIC Y's spec values, and the uniform
  rules;
- the evaluability rule, including Q41, and the 15-cutoff episode;
- the full composition against the owners: CVD_SPREAD, SPOT_DOMINANCE, core
  flow, the permitted entry, an empty tier 3, the inert bearish setup, an open
  position, a closed one (Q39), an unavailable reference, a data-quality
  failure, WATCH (Q40), ruling 4's geometry `NO_TRADE` against a data cause
  that stays unresolved, boundary refusals and determinism;
- the deferred `ADD`: waiting, trail not applied, superseded, the ceiling at
  the callback, emitted, position changed;
- the chronology: chained entries for every slot, the execution bar, the stop
  in force with its installer before, during and after the position, management
  order, replay against a rehashed alternate chain and a truncated one, the
  close-clock and role checks, an expired hand-off and a missing decision bar,
  and the shared inputs;
- the chain-bound source over a two-day epoch: a late hour counted at the daily
  cutoff but absent from the engine bars, sessions, Bitstamp volume, selectors
  that report missing, stage 2's percentile, and a full chronology on it.

Both EPIC Y guard lists name the three new modules.

**Commands run.**
- The stage-1, stage-2 and stage-3 modules with both EPIC Y guard modules: 345
  passed.
- After the ruling-4 fix: the stage-3 module and the two guard tests, 37
  passed.

**Next:** the focused Codex review of stage 3.


### POSTP1-001V2R1 stage 3 review (2026-12-25): FAIL

In the same Codex session, at `da7d289` (stage 3's code is `10461c9`).
- **What passed:** all 35 stage-3 tests, eight focused Phase-1 engine and V1
  contract tests, every adopted Q35 rule, and the nine implementation
  clarifications.
- **What it confirmed with probes:** defects in the chronology, the reference
  binding, shared-input integrity, intent expiry and detector evaluability.

| Id | Severity | Finding |
| --- | --- | --- |
| S3-1 | P1 | **Extending a chronology rewrites a committed slot.** The engine's end-of-run `UNEXECUTED` event lands in the last slot. Ending one hour later removes it and changes that entry's digest, against RR5's append-only chain. |
| S3-2 | P1 | **Verification trusts the presented engine bars.** Bars passing the identity and timestamp checks are not derived from the receipt chain. With one admitted bar removed, the same receipt-bound source verified two different heads. |
| S3-3 | P1 | **The fixed reference stores are not bound to the source's identities.** A valid store minted with the roles' providers swapped was accepted, so a track's decision bar and its daily history came from different references. |
| S3-4 | P1 | **Shared inputs are mutable under a cached digest.** Changing the returned liquidation mapping after the control track's digest changed the candidate's inputs, while the digest stayed the same. |
| S3-5 | P1 | **Q41 admits a detector with missing history.** The missing-input list sees only `None` fields. A Bullish Reset with a short funding-health history and no ratio counted as evaluable. |
| S3-6 | P1 | **RR4 has no binding point for a later authorized builder.** Only the synthetic pass-through builder can exist; adding another changes R1's code. |
| S3-7 | P2 | **A missed hand-off at the chronology's head is never recorded.** Expiry is noted only at a later engine callback, so a missing last hour leaves the intent's disposition open. |
| S3-8 | P2 | **Q38 is wired for hourly perp volume only,** a cadence restriction Q38 does not make. |
| S3-9 | P2 | **The composition contract lacks R2-3's producer table and full order.** The executed order (geometry before structure and conviction) also differs from R2-3's listed order. |
| S3-10 | P2 | **Missing full-path cases.** R8-3's capitulation cases must run through the setup comparison and eligibility. The deferred `ADD` must be shown through the engine: `TRAIL`, the recheck, then the hand-off and the `ADD`. |

**Owner questions:**
- the frozen composition order (S3-9);
- perp volume with several timeframes in one plan, and which cadence then
  governs SPOT_DOMINANCE (S3-8).

**Disposition:** after the owner's answers, fixed as distinct commits, then
re-reviewed.

### POSTP1-001V2R1 owner rulings on the stage-3 review's questions (2026-12-25)

The owner chose the recommended option on each:
- **Q43: geometry before conviction.** The frozen contract states the executed
  order:
  1. features;
  2. regime and flags;
  3. per-setup geometry;
  4. structure, at the first complete long stop;
  5. conviction;
  6. the four detectors;
  7. then Q8's selection and the gates.

  This is recorded as a clarification of R2-3, forced by the owners' own
  inputs: conviction needs the structure score, and the structure owner needs a
  stop.
- **Q44: one perp-volume timeframe per plan.** Q38 is wired for both its
  cadences:
  - `1h`: Bitstamp's hourly bars, as the decision's receipt admits them;
  - `1d`: Bitstamp's fixed daily sessions.

  A decision whose perp rows mix timeframes refuses, so the plan instance must
  name exactly one.

### POSTP1-001V2R1 stage 3 review fixes (2026-12-25)

Each finding is fixed under rulings Q1-Q44, in commit `44438a1`.

| Id | Fix |
| --- | --- |
| S3-1 | **A longer run now only appends.** The engine's end-of-run `UNEXECUTED` note records where a run stops, not an observation, so no slot entry records it. A test extends a run past a queued entry and finds the shorter run's entries unchanged. |
| S3-2 | **The engine bars come from the input source.** `DailyInputSource` now supplies them, and `run_track_chronology` and `verify_track_chronology` take no bars from the caller. The chain source builds them from the receipts and refuses any genesis but the chain's. A chronology built from a source that drops one admitted bar refuses against the genuine source. |
| S3-3 | **Stores are bound to the source's identities.** `ChainInputSource` refuses fixed reference stores whose identity digests are not exactly its own. `session_bars` reads for one `ReferenceIdentity` and refuses a record derived for another. A store minted with the roles' providers swapped refuses. |
| S3-4 | **Shared inputs cannot change under their digest.** Every family is coerced to a tuple of frozen owner records of the exact type, so a foreign object refuses. Stage 2's percentile record is held as canonical JSON text; `liquidation_record` returns a fresh copy. The track inputs are coerced the same way. |
| S3-5 | **Q41 admits only a missing ratio.** A detector counts as evaluable only when its one incompleteness marker is its own `_INPUT_MISSING`, and its missing inputs are among the admitted ones. Any `_HISTORY_INSUFFICIENT` excludes it: a Bullish Reset with a short funding history and no ratio is not evaluable. |
| S3-6 | **RR4's builder interface.** See below. |
| S3-7 | **A missed hand-off expires at the slot it missed.** This also covers the chronology's head. The missed slot records `EXPIRED` / `FIRST_ELIGIBLE_BAR_MISSING`, both when the run ends there and when it continues. |
| S3-8 | **Q38/Q44.** Hourly perp rows take Bitstamp's hourly bars as the decision's receipt admits them. Daily rows take Bitstamp's stage-2 fixed daily sessions, which the chain source requires. Mixed timeframes refuse, in the chain source and in `SharedInputs`. |
| S3-9 | **The contract states Q43's order and every producer.** `composition_contract()` now freezes `COMPOSITION_ORDER` (Q43) and `PRODUCERS`, a field-level table of 128 owner inputs and their producers. A test checks that every field of the nineteen owner input dataclasses has a producer. |
| S3-10 | **Full-path tests.** R8-3's four capitulation cases now run through the detector vector and permission. A TRAIL and its ADD now run through the real engine: decided at `00:05`, handed over at `01:00`, applied on the `01:00` bar, rechecked at that bar's callback, handed over at `03:00`, and filled on the `03:00` bar. |

**S3-6, the builder interface, in detail.**
- **The interface:** R1 now freezes a `ReferenceBuilder` interface (`validate_settings`, `build`, `contract`) and a minted `BuilderRegistry`.
- **The identity:** each `ReferenceIdentity` binds its builder by name and by the digest of the builder's contract.
- **What R1 ships:** `SYNTHETIC_REGISTRY` holds the pass-through builder. An authorized registry is supplied at use.
- **What R1 checks** in each builder output:
  - the sources it cites are selected records of the hour;
  - its prices form a valid bar;
  - its observed availability is the latest cited source's, passed through.
- **The test:** a registered test builder binds at use. A forged source, a builder missing from the registry, and a changed contract each refuse.

**Found by the new full-path test: a TRAIL must be stamped at the engine's queue time.**
- **The problem:** the frozen engine applies a trailing result only if its `evaluated_at` equals the moment it queues the intent. Under Q42 that moment is the hand-off, so the engine refused the TRAIL R1 had decided.
- **The fix:** at hand-off, `retime_trail` runs the trailing owner again, on the decision's own structure, buffer and price and the unchanged lifecycle, stamped at the hand-off.
- **The check:** the result must match the decided one in every field but its evaluation time; otherwise the TRAIL is recorded `STALE` (`TRAIL_CHANGED_AT_HANDOFF`). The stop price never changes.
- **No other intent needs this:** the entry, add, trim and exit execution owners accept a queue time later than the decision.

**Tests.** The stage-3 module now has 48 tests.

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 360 passed.

**Next:** stage 3 re-review 1.

### POSTP1-001V2R1 stage 3 re-review 1 (2026-12-25): FAIL

In the same Codex session, at `88663e9` (the fixes are `44438a1`).
- **What passed:** all 48 stage-3 tests and eight focused owner tests.
- **Fixed:** S3-1, S3-2, S3-3, S3-5 and S3-7.
- **Partly fixed:** S3-4, S3-6, S3-8, S3-9 and S3-10.
- **Q42's re-stamped TRAIL:** faithful in the successful engine path, but its
  equality check is incomplete (S3R1-5).

The new findings, CONFIRMED with probes:

| Id | Severity | Finding |
| --- | --- | --- |
| S3R1-1 | P1 | **A registered builder can change after registration.** Resolution compares the identity's digest with the one saved at registration and never recomputes the builder's own. A mutated builder changed an accepted close under an unchanged identity. |
| S3R1-2 | P1 | **A builder can alter the evidence it is checked against.** It receives the selected provider records themselves, and the lookup for the check is built after it returns. A builder that rewrote a record's availability in place was accepted. A malformed source list also escaped as an untyped error. |
| S3R1-3 | P1 | **ETF owner results can change under the shared digest.** An exact-type ETF window constructed with a list can be mutated after the digest, which changed the acceleration owner's result. |
| S3R1-4 | P1 | **Q44 is enforced per decision, not per plan.** A plan with both 1h and 1d perp-volume identities was accepted, changing SPOT_DOMINANCE's cadence from one decision to the next. |
| S3R1-5 | P2 | **The re-stamped TRAIL is compared on seven fields only.** A different price or structure detection time passed. |
| S3R1-6 | P2 | **A queued intent whose execution bar is missing stays open at the head.** The engine records its expiry only at a later bar. |
| S3R1-7 | P2 | **The contract does not match the code.** The data-quality gate is evaluated before no-chase and the veto, unlike the stated order. Permission's reference availability has no producer, and some management calls are summarized rather than listed input by input. |
| S3R1-8 | P2 | **Decisive cases are still missing.** No test detects a capitulation at the 14-day boundary with a fresh confirmation, and the TRAIL/ADD test injects its intents rather than composing them. |
| S3R1-9 | P3 | **`prospective_r1_reference.py` holds two identical copies** of seventeen top-level definitions; the later ones shadow the earlier. |

**Owner questions:** none. Q43 and Q44 suffice.

**Disposition:** fixed as distinct commits, then re-reviewed.

### POSTP1-001V2R1 stage 3 re-review 1 fixes (2026-12-25)

Each finding is fixed under rulings Q1-Q44, in commit `20293be`.

| Id | Fix |
| --- | --- |
| S3R1-1 | **A builder is checked again at every use.** It must be a frozen dataclass. Its registered digest covers its contract, its class and every field value, and it is recomputed at each resolution and after each build. A builder whose list field was mutated after registration refuses. |
| S3R1-2 | **The builder never touches the evidence it is checked against.** It receives deep copies of the selected provider records; the checks use the census's own records. A builder that rewrote availability in place leaves the census record's availability as the observed one. A malformed source list refuses with a typed refusal. |
| S3R1-3 | **Every field of every shared and track input is immutable.** Each field is a scalar or a tuple of scalars; a caller's lists are rebuilt as tuples, and anything else refuses. An exact-type ETF window built with a list can no longer change under the digest. |
| S3R1-4 | **Q44 is enforced per plan.** The chain source reads the plan's perp-volume identities at construction and refuses a plan with more than one timeframe; a daily plan needs Bitstamp's daily sessions. That timeframe sets SPOT_DOMINANCE's spot side at every decision, with or without rows, and a row at another timeframe refuses. |
| S3R1-5 | **A retimed TRAIL must match the decided one completely.** Every field of the trailing result's record except `evaluated_at` must be equal, and the hand-off cannot precede the decision. Another structure, or another price, gives no TRAIL. |
| S3R1-6 | **The expiry is recorded at the missing execution bar.** When an intent handed to the engine meets an absent first eligible bar, that slot records `execution_expiry` (`EXPIRED`, `FIRST_ELIGIBLE_BAR_MISSING`), at the head too. The engine's own `EXPIRED` follows at its next bar. |
| S3R1-7 | **The code follows the contract.** The gates run in the stated order: no-chase, the hard veto, then the data-quality gate. `PRODUCERS` now names a producer for every parameter of the 25 owner calls and every input of V1's eligibility composite, 290 entries. Tests check each owner call's signature and V1's input list against it. |
| S3R1-8 | **The decisive cases run through the real composition.** See below. |
| S3R1-9 | **One copy of each definition.** The duplicated copy, made by an edit script, is removed. An AST check finds no duplicate top-level definition in any R1 module. |

**S3R1-8, the decisive cases, in detail.**
- **The capitulation boundary.** The only flag at `t - 14 days`, with a fresh confirmation at `t`, is detected (lag 14). It then conflicts with the detected Bull Trend Continuation under Q8, giving `NO_TRADE` / `SETUP_GEOMETRY_CONFLICT`. A run from `t - 15` through `t - 14` is too stale, and the bull-trend entry is permitted.
- **The TRAIL/ADD path.** The real management composition emits `STOP_MOVE` with its `ADD` pending. The engine applies the trail and fills the add on Q42's clock.
- **The stubs:** each test wraps the real upstream owner and sets only the field that reaches the branch: the trigger state, a capitulation-only R/R, the trim signal, and the add score's inputs. Everything else, including the add requirements and the engine, is real.

**Tests.** The stage-3 module now has 54 tests.

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 366 passed.

**Next:** stage 3 re-review 2.

### POSTP1-001V2R1 stage 3 re-review 2 (2026-12-25): FAIL

In the same Codex session, at `2581ab9` (the fixes are `20293be`).
- **What passed:** all 54 stage-3 tests and eight focused owner tests.
- **Fixed:** S3R1-2, S3R1-5, S3R1-8, S3R1-9 and S3-10.
- **Partly fixed:** S3R1-1, S3R1-3, S3R1-4, S3R1-6 and S3R1-7.
- **The two new full-path tests** are meaningful branch-integration tests.

The new findings, CONFIRMED with probes:

| Id | Severity | Finding |
| --- | --- | --- |
| S3R2-1 | P1 | **The builder digest loses type information.** Its canonical JSON serializes `Decimal("1")` and `"1"` alike. A builder whose setting changed type changed its output under an unchanged digest. |
| S3R2-2 | P1 | **A timestamp's mutable `tzinfo` can change the shared inputs.** Changing the offset of a retained timezone object after the digest made the level-volume lookup miss, while the cached digest stayed the same. |
| S3R2-3 | P1 | **Q44's cadence is cached before the plan's chain binding is established.** A source built with an hourly plan over a chain bound to a daily plan kept the hourly cadence. |
| S3R2-4 | P2 | **An execution expiry can contradict the engine.** An entry the engine refused (`ENTRY_UNSIZED`) was still recorded as expiring at the next, absent slot. |
| S3R2-5 | P2 | **The producer table omits executed owner inputs.** Examples are the flag thresholds, the regime and flow weights, and the quality validators' windows. The test checks a selected list, not the calls the code actually makes. |

**Owner questions:** none.

**Disposition:** fixed as a distinct commit, then re-reviewed.

### POSTP1-001V2R1 stage 3 re-review 2 fixes (2026-12-25)

Each finding is fixed under rulings Q1-Q44, in commit `185a810`.

| Id | Fix |
| --- | --- |
| S3R2-1 | **The builder digest keeps each value's type.** It is computed over a typed canonical form, in which every value carries its type, so `Decimal("1")`, `"1"`, `1`, `1.0` and `True` never share a digest. A builder whose setting changed from `Decimal("1")` to `"1"` after registration refuses. A value with no canonical form refuses. |
| S3R2-2 | **Every timestamp is held in immutable UTC.** Each timestamp in the shared and track inputs is rebuilt on the immutable UTC singleton at construction, and a naive one refuses. These cover the decision times, the Bitstamp hours and every owner record's datetime fields. A caller's timezone object, mutated after the digest, no longer moves anything. |
| S3R2-3 | **The source's plan is the chain's.** `ChainInputSource` validates the plan, refuses it unless its digest is the chain's, and keeps its own copy (`plan` returns a fresh one). It reads Q44's cadence from that copy. A source built with an hourly plan over a daily chain refuses. |
| S3R2-4 | **An execution expiry needs the engine's own queue event.** It is recorded only when the engine itself queued the handed intent for the absent bar (`INTENT` / `QUEUED` with that `eligible_bar_at`). An entry the engine refused (`ENTRY_UNSIZED`) has none. |
| S3R2-5 | **The producer inventory is the code's own calls.** The 208 parameters of the owner calls not yet covered are added, each as the argument expression the code passes, with configuration paths named. `PRODUCERS` now has 498 entries. The test reads the composition module's own source with Python's `ast` module, so a call added later without producers fails it. |

**Tests.** The stage-3 module now has 57 tests.

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 369 passed.

**Next:** stage 3 re-review 3.

### POSTP1-001V2R1 stage 3 re-review 3 (2026-12-25): FAIL

In the same Codex session, at `98920c1` (the fixes are `185a810`).
- **What passed:** all 57 stage-3 tests and eight focused owner tests. Each
  of the five re-review 2 regressions fails against the previous code.
- **Fixed:** S3R2-2, S3R2-4, S3R1-3, S3R1-6 and S3-4.
- **Partly fixed:** S3R2-1, S3R2-3 and S3R2-5.

The new findings, CONFIRMED with probes:

| Id | Severity | Finding |
| --- | --- | --- |
| S3R3-1 | P1 | **The builder digest still loses information the builder reads.** It sorts dictionary entries and normalizes datetimes to UTC. Reordering a priority dictionary, or switching a configured local timestamp to its UTC equivalent, changed a close under an unchanged digest. |
| S3R3-2 | P1 | **A replay depends on what the source has cached.** `ChainInputSource` keeps cached hours and shared inputs, but reads other evidence from the caller's mutable resolver. After a record was removed, a source used before and a fresh source gave different chronology heads. |
| S3R3-3 | P1 | **Q44's cadence is a writable attribute.** Assigning `perp_timeframe = "1h"` on a source bound to a daily plan admitted hourly rows. |
| S3R3-4 | P2 | **Four producer entries are wrong.** `BacktestIntent.exit_reason`, `.requirements`, `.trailing_stop` and `.trim_signal` are listed as owner defaults, although `_intent()` supplies each. |

**Owner questions:** none.

**Disposition:** fixed as a distinct commit, then re-reviewed.

### POSTP1-001V2R1 stage 3 re-review 3 fixes (2026-12-25)

Each finding is fixed under rulings Q1-Q44, in commit `28f650d`.

| Id | Fix |
| --- | --- |
| S3R3-1 | **The builder digest records what a builder can read.** A mapping keeps its insertion order, and a timestamp must already be on the UTC singleton; any other zone refuses instead of being normalized. Two configurations a builder can tell apart therefore never share a digest. |
| S3R3-2 | **The chain source is one evidence snapshot.** At construction `ChainInputSource` takes deep copies of the attempts and of the certified resolver's records, and refuses any other resolver. A record the caller removes later changes nothing the source supplies, so a replay never depends on what the source has done before. |
| S3R3-3 | **Q44's cadence comes from the plan, and the source cannot be changed.** The cadence is read from the chain-bound plan at every use. The source refuses any attribute assignment after construction, so `perp_timeframe = "1h"` refuses. |
| S3R3-4 | **The producer entries now match the calls.** The four `BacktestIntent` entries name their real producers, and `_intent` and the structure call pass every argument explicitly. The test now refuses any owner call that forwards `**` arguments. It also checks every entry against the calls: an argument some call passes is never listed as the owner's default alone, and one no call passes is said to be left at the default. |

**Tests.** The stage-3 module now has 58 tests.

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 370 passed.

**Next:** stage 3 re-review 4.

### POSTP1-001V2R1 stage 3 re-review 4 (2026-12-25): FAIL

In the same Codex session, at `6145462` (the fixes are `28f650d`).
- **What passed:** 222 tests: the 58 stage-3 tests, the 156 stage-1 and
  stage-2 tests, and eight focused owner tests.
- **Fixed:** S3R3-3, S3R3-4, S3R2-3, S3R1-4 and S3-8.
- **Partly fixed:** S3R3-1, S3R3-2, S3R2-1, S3R2-5, S3R1-1, S3R1-7, S3-6 and
  S3-9.

The new findings, CONFIRMED with probes:

| Id | Severity | Finding |
| --- | --- | --- |
| S3R4-1 | P1 | **Two scalar representations still collide in the builder digest.** A UTC datetime's `fold`, and a NaN's sign, are lost. Each changed a close under an unchanged digest. |
| S3R4-2 | P1 | **The source's own evidence copies are mutable.** They are reachable through `source.resolver.records`, `source.attempts` and `source.sessions`, so a mutation in place changed a replay according to what the source had cached. |
| S3R4-3 | P2 | **A structure producer entry is incomplete.** It names neither each complete long setup's own stop nor the `None` passed by the support-selection probe. The producer test also cannot detect a wrong description. |

**Owner questions:** none.

**Disposition:** fixed as a distinct commit, then re-reviewed.

### POSTP1-001V2R1 stage 3 re-review 4 fixes (2026-12-26)

Each finding is fixed under rulings Q1-Q44, in commit `fc7409b`.

| Id | Fix |
| --- | --- |
| S3R4-1 | **The digest keeps every bit of a float and a datetime's `fold`.** A float is recorded by its exact IEEE-754 bits, so a NaN's sign and payload count. A UTC datetime is recorded with its `fold`. Decimal, int, bool, str and date keep their exact text, and every other type refuses. |
| S3R4-2 | **The source's own evidence cannot change.** Each attempt and each evidence record is held as immutable bytes behind a read-only mapping, and every read returns a fresh copy. Evidence reads still pass through the certified resolver's digest and schema checks. The source no longer exposes `resolver`, `attempts` or `sessions`, and its own evidence object refuses assignment. |
| S3R4-3 | **The producers name every call, and a test checks the exact arguments.** The structure owner's `stop_price` names each complete long setup's own stop as well as the probe's, the hold's and the add's. Its `level_strength_result` names the probe's `None`. `CALL_ARGUMENTS`, a new 495-entry part of the contract, records the exact argument expression at every call site of each owner and of the two R1 helpers that forward to owners (`_intent`, `_structure_score`); `<default>` marks one a call leaves out. The test re-derives `CALL_ARGUMENTS` from the module's source and requires equality, so a changed argument without a changed contract fails. |

**Tests.** The stage-3 module still has 58 tests; three were extended.

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 370 passed.

**Next:** stage 3 re-review 5.

### POSTP1-001V2R1 stage 3 re-review 5 (2026-12-26): FAIL

In the same Codex session, at `750d6a8` (the fixes are `fc7409b`).
- **What passed:** all 66 focused tests.
- **Fixed:** S3R4-1, S3R3-1, S3R3-2, S3R2-1, S3R2-5, S3R1-1, S3R1-7, S3-6 and
  S3-9.
- **Partly fixed:** S3R4-2 and S3R4-3. Every other finding from the earlier
  rounds is now fixed.
- **No P1 finding remains.**

The new findings, CONFIRMED with probes:

| Id | Severity | Finding |
| --- | --- | --- |
| S3R5-1 | P2 | **The evidence snapshot rejects valid records.** It pickles mapping objects with their incidental state, so a valid attempt held in a `defaultdict` with a local factory made construction fail. The certified census accepted the same attempt, and an unreferenced record of that kind also aborted construction. |
| S3R5-2 | P2 | **`CALL_ARGUMENTS` merges call sites.** It collects each parameter's arguments into one set. Dropping `strength` from the hold's structure call passed the test, because another site still passes it, yet the hold score became incomplete. |

**Owner questions:** none.

**Disposition:** fixed as a distinct commit, then re-reviewed.

### POSTP1-001V2R1 stage 3 re-review 5 fixes (2026-12-26)

Each finding is fixed under rulings Q1-Q44, in commit `8d26cd3`.

| Id | Fix |
| --- | --- |
| S3R5-1 | **The snapshot holds plain data, whatever the mapping class.** Every mapping becomes a plain `dict`, while lists, tuples and scalars keep their type, before the bytes are taken. An attempt held in a `defaultdict` with a local factory is therefore accepted, and the source's inputs equal the plain source's. A record that still cannot be held never stops construction: it is unresolvable, and an attempt reads as absent, only if a census reads it, as the certified census treats missing evidence. |
| S3R5-2 | **The argument record is kept call site by call site.** `CALL_SITES` replaces `CALL_ARGUMENTS`. It lists the 118 call sites, in source order, of each owner and of the two forwarding helpers, each with its complete argument binding. The test re-derives the list from the module's source and requires equality, so a change at any one site, such as dropping the hold's level strength, fails it. |

**Tests.** The stage-3 module now has 59 tests.

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 371 passed.

**Next:** stage 3 re-review 6.

### POSTP1-001V2R1 stage 3 re-review 6 (2026-12-26): FAIL

In the same Codex session, at `d3a4305` (the fixes are `8d26cd3`).
- **What passed:** all 67 focused tests. The earlier counterexamples are
  resolved in their original form.
- **No P1 finding.**
- **Partly fixed:** S3R5-1, S3R5-2, S3R4-2 and S3R4-3.

The new findings, all P2, CONFIRMED with probes:

| Id | Severity | Finding |
| --- | --- | --- |
| S3R6-1 | P2 | **Plain-data normalization still loses valid values.** A list subclass in an attempt, and a `StrEnum` provider in a record, kept their class state. The attempt was then treated as missing, and a hash-valid pre-epoch record became unresolvable, refusing a current scope. |
| S3R6-2 | P2 | **Some unholdable records still abort construction.** A closed `BytesIO` raised an error the snapshot does not catch. |
| S3R6-3 | P2 | **`CALL_SITES` misses a forwarding helper.** `_risk_at_stop` has three call sites. Removing the projected tranche at one of them passed the test, yet changed the projected risk. |

**Owner questions:** none.

**Disposition:** fixed as a distinct commit, then re-reviewed.

### POSTP1-001V2R1 stage 3 re-review 6 fixes (2026-12-26)

Each finding is fixed under rulings Q1-Q44, in commit `9f0618a`.

| Id | Fix |
| --- | --- |
| S3R6-1 | **The snapshot rebuilds each value as the exact built-in type the certified digest reads it as.** The types are bytes, Decimal, datetime (on UTC), date, mapping, list, tuple, str, int, float, bool and `None`. A subclass, an enum member included, becomes its base value, so equality and the record's digest do not change. An attempt with a list-subclass key list, and a record whose provider is a `StrEnum`, give the plain source's inputs. |
| S3R6-2 | **No failure of any kind while a value is held reaches construction.** A value that cannot be held makes its record unresolvable, and its attempt absent, only when a census reads it. A closed `BytesIO` in an unread attempt or record leaves the inputs unchanged. |
| S3R6-3 | **`CALL_SITES` covers every function and method the module defines,** as well as every owner it imports, so no forwarding helper can be left out. That is now 362 call sites, `_risk_at_stop`'s three included, each with its complete binding. The test's derivation is a shared function, and the test asserts that the projected tranche is bound at the projected-risk site. |

**Tests.** The stage-3 module still has 59 tests; two were extended.

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 371 passed.

**Next:** stage 3 re-review 7.

### POSTP1-001V2R1 stage 3 re-review 7 (2026-12-26): FAIL

In the same Codex session, at `6048974` (the fixes are `9f0618a`).
- **What passed:** all 67 focused tests. The three earlier counterexamples are
  resolved in their original form.
- **Fixed:** S3R6-2, S3R5-1, S3R5-2 and S3R4-2.
- **Partly fixed:** S3R6-1, S3R6-3 and S3R4-3.

The new findings, CONFIRMED with probes:

| Id | Severity | Finding |
| --- | --- | --- |
| S3R7-1 | P1 | **The snapshot admitted evidence the certified resolver refuses.** Rebuilding values moved an aware datetime to UTC. A record whose `available_at` was the same instant at a +01:00 offset, under its own digest, was refused by the certified resolver and census but accepted by the source. |
| S3R7-2 | P2 | **`CALL_SITES` missed the constructors.** It did not include `_DailyRun(...)` or `_ManagementRun(...)`. Halving `state.nav` in the `_DailyRun` call halved the notional, yet the test passed and the contract did not change. |

**Owner questions:** none.

**Disposition:** fixed as a distinct commit, then re-reviewed.

### POSTP1-001V2R1 stage 3 re-review 7 fixes (2026-12-26)

Each finding is fixed under rulings Q1-Q44, in commit `8612744`.

| Id | Fix |
| --- | --- |
| S3R7-1 | **The snapshot holds an exact private deep copy, not rebuilt values.** The copy is made the way the certified census copies an attempt, so every value keeps its type, class, offset and fold. What the certified resolver and census accept or refuse is therefore unchanged; the +01:00 record is refused with "must be UTC". Every read is a fresh deep copy, through the certified resolver for evidence, and a value that cannot be copied stays unresolvable only when it is read. The boundary is the source's public interface and the objects it hands a census, since Python cannot stop code that reaches into private attributes. |
| S3R7-2 | **`CALL_SITES` holds every call expression in the module: 832 sites.** Where the callee resolves (an owner, a function or class the module defines, constructors included, or one of its methods), each parameter is named with the exact expression passed, or `<default>`. Every other call is named by its callee expression, with its arguments by position, keyword, `*` or `**`. The test requires one site per call expression in the source, and checks that the `_DailyRun` constructor's complete binding is present. A statement that is not a call is outside `CALL_SITES`; the stage-5 freeze binds the exact module bytes. |

**Tests.** The stage-3 module still has 59 tests; two were extended.

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 371 passed.

**Next:** stage 3 re-review 8.

### POSTP1-001V2R1 stage 3 re-review 8 (2026-12-26): FAIL

In the same Codex session, at `857e577` (the fixes are `8612744`).
- **What passed:** all 67 focused tests. The shifted-offset record is now
  refused, and the 832 call sites match an independent count.
- **Fixed:** S3R7-2, S3R6-2, S3R6-3 and S3R4-3.
- **Partly fixed:** S3R7-1 and S3R6-1.
- **No P1 finding.**

The new finding, CONFIRMED with probes:

| Id | Severity | Finding |
| --- | --- | --- |
| S3R8-1 | P2 | **The deep copy refuses read-only mappings.** A selected record wrapped in a `MappingProxyType` cannot be deep-copied, although the certified resolver accepts it. The snapshot census then refused the scope, and a Q32 pre-epoch record so wrapped again refused a current scope. |

**Owner questions:** none.

**Disposition:** fixed as a distinct commit, then re-reviewed.

### POSTP1-001V2R1 stage 3 re-review 8 fix (2026-12-26)

The finding is fixed under rulings Q1-Q44, in commit `5f3db13`.

| Id | Fix |
| --- | --- |
| S3R8-1 | **The source treats every value exactly as the certified reader treats the original.** The exact copy takes a read-only mapping proxy, outer or nested, as a read-only proxy of a copy, and every other value as the standard deep copy does. A value that no copy can take is held as the caller's own object and handed over as given, so the certified resolver and census accept, refuse or fail on it exactly as they would directly. Evidence and attempts are content-addressed and every read re-checks the digest, so a later change to such an object is refused, never silently read. |

**Tests.** The stage-3 module still has 59 tests; one was extended. The extension adds proxy-wrapped records, outer and nested, which give the certified resolver's result and the plain source's inputs. A record no copy can take fails as it does directly.

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 371 passed.

**Next:** stage 3 re-review 9.

### POSTP1-001V2R1 stage 3 re-review 9 (2026-12-26): FAIL

In the same Codex session, at `d7fd9ad` (the fix is `5f3db13`).
- **What passed:** all 67 focused tests. The read-only mapping and Q32 proxy
  counterexamples are resolved.
- **Fixed:** S3R7-1, S3R6-1, S3R6-2 and S3R6-3.
- **Partly fixed:** S3R8-1.
- **Reopened:** S3R3-2 and S3R4-2, but only for records that need the new
  fallback.

The new finding, CONFIRMED with probes:

| Id | Severity | Finding |
| --- | --- | --- |
| S3R9-1 | P1 | **Holding an uncopyable record as the caller's own object defeats the snapshot.** A record no copy can take (a `ChainMap` over a read-only proxy) was held live, and the problem shows three ways. (A) After a change to the caller's object, a source with a warm cache and a fresh one gave different chronology heads. (B) Replacing a `Decimal` with its own text keeps the certified digest, yet the owner then refuses the value. (C) A change made through a returned record reached the caller's object. |

**Owner question (raised by the review).** For a record or attempt that the
source cannot hold as an isolated exact copy, should R1 require an approved
isolated form, or refuse it with a typed refusal when it is first needed?

**Disposition:** the owner's ruling, then the fix as a distinct commit, then a
re-review.

### POSTP1-001V2R1 owner ruling on the stage-3 re-review 9 question (2026-12-26)

The owner chose the recommended option:
- **Q45: refuse when first read.** The chain source keeps only its own isolated
  exact copies. It never reads a caller's object after construction, so replay
  cannot depend on cache history or on later changes the caller makes.
  - **A record or attempt the source cannot hold as an isolated exact copy** is
    decided at construction to be unholdable.
  - **The decision that first reads it gets a typed refusal,** and that data
    counts as unavailable.
  - **Read-only mapping proxies and other standard library mappings are made
    copyable** (such as `ChainMap`, `UserDict`, and those inside them), so that
    this case stays rare. Records loaded from the store are plain data and
    always copy.

### POSTP1-001V2R1 stage 3 re-review 9 fix (2026-12-26)

The finding is fixed under rulings Q1-Q45, in commit `e698f6c`.

| Id | Fix |
| --- | --- |
| S3R9-1 | **The source keeps only isolated exact copies and never reads a caller's object after construction (Q45).** The live fallback is removed. The exact copy now reaches read-only proxies wherever they sit: in a mapping, a sequence, or an object's own attributes (a `ChainMap`'s maps, a `UserDict`'s data). A `ChainMap` over a read-only proxy is therefore an isolated copy. A record or attempt no copy can take is marked unholdable once, at construction, and is refused when first read: evidence with the certified resolver's own error type, an attempt with the census's refusal. A later change by the caller, a change through a returned record, and cache history can none of them change what a read returns. |

**Tests.** The stage-3 module still has 59 tests; one was extended.
- A `ChainMap` record is changed after construction, keeping its digest (a
  `Decimal` as its own text). Warm and fresh sources then give the same inputs
  as the plain source, and the record is one the compared decision reads.
- A change made through a returned record reaches nothing.
- A valid record that cannot be copied, which the certified resolver accepts,
  is refused with the typed Q45 refusal.
- Unholdable strays are refused, typed, when read.

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 371 passed.

**Next:** stage 3 re-review 10.

### POSTP1-001V2R1 stage 3 re-review 10 (2026-12-26): FAIL

In the same Codex session, at `f2f7e5c` (the fix is `e698f6c`), judged against Q45.
- **What passed:** all 67 focused tests. The `ChainMap`, `UserDict` and proxy
  counterexamples are resolved, and the Q45 refusals are correct.
- **Fixed:** S3R8-1, S3R7-1, S3R6-1, S3R6-2 and S3R6-3.
- **Partly fixed:** S3R9-1, S3R3-2 and S3R4-2, but only for weak-reference
  mappings.

The new finding, CONFIRMED with probes:

| Id | Severity | Finding |
| --- | --- | --- |
| S3R10-1 | P1 | **A successful deep copy does not prove isolation.** A `WeakValueDictionary` keeps the caller's values when it is copied. Three probes showed the effect. A market-cap request whose parameters were in such a mapping was selected until the caller dropped its references, then refused. A `ChainMap` over one gave warm and fresh sources different chronology heads. A change through a returned record reached the caller's value. |

**Owner questions:** none. Q45 covers a value whose independence a copy does
not establish.

**Disposition:** fixed as a distinct commit, then re-reviewed.

### POSTP1-001V2R1 stage 3 re-review 10 fix (2026-12-26)

The finding is fixed under rulings Q1-Q45, in commit `31c1d67`.

| Id | Fix |
| --- | --- |
| S3R10-1 | **A copy is kept only when its independence is established by type, not assumed because the copy succeeded (Q45).** A record or attempt is taken by its items, as the certified resolver and census take it. Its copy must then hold only three kinds of value. (1) Exact immutable leaves: `None`, bool, int, float, str, bytes, Decimal, date, timedelta, and datetime with no zone, a fixed offset or a named zone. (2) An enum's own member with a leaf value, or a scalar subclass with no state of its own. (3) Fresh standard containers holding only such values: dict, list, tuple, `OrderedDict`, `Counter`, `ChainMap`, `UserDict`, `UserList`, read-only proxies, and `defaultdict` when its factory is a built-in type. The copy shares no mutable container with the caller. Every class involved must have only standard-library behaviour: no method, property or attribute of its own beyond an enum's members and machinery. Anything else, such as a weak mapping, a mapping class of the caller's own, a factory or method of the caller's code, or a value that cannot be copied, is unholdable from construction and refused when first read. |

**Tests.** The stage-3 module still has 59 tests; one was extended.
- **A record over a weak-value mapping** is taken by its items, so the
  caller dropping every reference leaves warm and fresh sources equal to the
  plain one.
- **These are refused, typed, when read:**
  - a weak mapping inside a record;
  - a nested opaque mapping (an opaque outer mapping is held);
  - a string subclass with a method of its own.
- **A nested `defaultdict`:** with a built-in factory it is kept, and with a
  factory of the caller's code it is refused.

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 371 passed.

**Next:** stage 3 re-review 11.

### POSTP1-001V2R1 stage 3 re-review 11 (2026-12-26): FAIL

In the same Codex session, at `4a467a6` (the fix is `31c1d67`), judged against Q45.
- **What passed:** all 67 focused tests. The weak-mapping counterexamples are
  resolved.
- **No store record refused:** none of the plain records the owners produce is
  refused (2,986 CVD, 18 market-cap and 3,212 liquidation records checked).
- **Fixed:** S3R8-1, S3R6-1, S3R6-2 and S3R6-3.
- **Partly fixed:** S3R10-1, S3R9-1, S3R7-1, S3R3-2 and S3R4-2.

The new findings, CONFIRMED with probes:

| Id | Severity | Finding |
| --- | --- | --- |
| S3R11-1 | P1 | **The class check admitted a method bound to the caller's object.** A `Decimal` subclass with `is_finite = backing.copy` passed it. Clearing `backing` changed the held value's behaviour, while its digest stayed the same, and warm and fresh sources gave different chronology heads. A `str` subclass's bound `strip` did the same through the market-cap owner. |
| S3R11-2 | P1 | **A copy hook ran before the check.** A datetime subclass's `__deepcopy__` turned a non-UTC instant into a UTC datetime. The record was then accepted, although the certified resolver refuses it. |

**Owner questions:** none. Q45 covers both.

**Disposition:** fixed as a distinct commit, then re-reviewed.

### POSTP1-001V2R1 stage 3 re-review 11 fixes (2026-12-26)

The findings are fixed under rulings Q1-Q45, in commit `1769049`.

The source builds its own copy, and the copy holds only objects of exact
standard-library types, which no caller can change. No hook or method of the
caller's code runs.

| Id | Fix |
| --- | --- |
| S3R11-1 | **A value of the caller's own class is converted to its standard base only when it behaves exactly as the base.** Each class before the base in its MRO may define only three things: construction names, an enum's own members, and attributes that are the very objects the base has under those names. A bound method, or a method of the caller's code, is none of these. The value must also carry no state of its own. It is then converted by the base's own operation. A list subclass that adds nothing becomes a list. An enum member is refused, because its `repr` is the enum's, not `str`'s, and its class is the caller's. |
| S3R11-2 | **The copy is built by the standard types' own operations; the original's copy hooks and methods never run.** Exact immutable leaves are kept as they are, so an offset and a fold are untouched. Standard containers are rebuilt fresh as their standard type, and a read-only proxy is rebuilt from the mapping it wraps. A `defaultdict` must have a built-in factory. A datetime subclass, or any other value outside this set, is unholdable from construction and refused when first read (Q45). |

**Tests.** The stage-3 module still has 59 tests; one was extended.
- **A list-subclass attempt** gives the plain source's inputs.
- **These are refused, typed, when first read:**
  - a `StrEnum` provider;
  - the bound `is_finite` price;
  - the repairing datetime subclass. Its copy hook never runs, and the
    certified resolver itself refuses this record.

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 371 passed.

**Next:** stage 3 re-review 12.

### POSTP1-001V2R1 stage 3 re-review 12 (2026-12-26): FAIL

In the same Codex session, at `2d5ffe7` (the fixes are `1769049`), judged against Q45.
- **What passed:** all 67 focused tests. The bound-method and copy-hook
  counterexamples are resolved.
- **No store record refused:** none of the plain records the owners produce is
  refused (CVD, market-cap and liquidation fixtures).
- **Fixed:** S3R10-1, S3R9-1, S3R3-2, S3R6-1, S3R6-2 and S3R6-3.
- **Partly fixed:** S3R11-1, S3R11-2, S3R7-1 and S3R4-2.

The new findings, CONFIRMED with probes:

| Id | Severity | Finding |
| --- | --- | --- |
| S3R12-1 | P1 | **A `__dict__` property of the caller's class ran during the copy.** The class check exempted the name `__dict__` and then read it. A `dict` subclass's `__dict__` property restored a value, so a record that does not reproduce was accepted and its scope selected. The certified census refuses that scope. |
| S3R12-2 | P2 | **The factory check trusted a module label.** A class of the caller's own, labelled `"builtins"`, was kept as a `defaultdict` factory. A change to that class then changed a missing-key result. |

**Owner questions:** none. Q45 covers both.

**Disposition:** fixed as a distinct commit, then re-reviewed.

### POSTP1-001V2R1 stage 3 re-review 12 fixes (2026-12-26)

The findings are fixed under rulings Q1-Q45, in commit `fbfcbe1`.

**The source holds only objects of exact standard-library types, recognized by
type identity alone.** Any class of the caller's own is refused when first read
(Q45), a subclass of a standard type and an enum's member included. So no
attribute, descriptor, hook or method of the caller's code is ever looked up or
run.

| Id | Fix |
| --- | --- |
| S3R12-1 | **There is no class check left to fool; a value's exact type decides.** Three kinds of value are held: (1) exact leaves (`None`, bool, int, float, str, bytes, Decimal, date, timedelta, and datetime on no zone, an exact `timezone` or an exact `ZoneInfo`); (2) exact standard containers, read and rebuilt by their exact type's own operations; (3) a read-only proxy rebuilt from the mapping it wraps. An exact `OrderedDict`, `Counter`, `ChainMap`, `UserDict` or `UserList` must carry exactly its own instance state, since another attribute could shadow a method. An evidence record is taken by its items, as the certified resolver takes it. An attempt must itself be of an exact standard type, because the census copies it whole. The one exception is an outer `defaultdict`, whose factory the census never calls, so it is taken by its items. |
| S3R12-2 | **A `defaultdict` factory must be one of the built-in types themselves, by identity.** These are int, float, str, bytes, bool, Decimal, list, dict and tuple. |

**Tests.** The stage-3 module still has 59 tests; one was extended.
- **These are refused, typed, when first read:**
  - the `__dict__`-property `dict` subclass, which is never looked up;
  - the `"builtins"`-labelled factory;
  - an `OrderedDict` whose instance attribute shadows `items`;
  - a list-subclass attempt;
  - a weak-value record whose values are a `str` subclass. It is refused the
    same way, warm or fresh, before and after the caller drops its references.
- **An outer mapping over exact values** is held, and gives the plain
  source's inputs.

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 371 passed.

**Next:** stage 3 re-review 13.

### POSTP1-001V2R1 stage 3 re-review 13 (2026-12-26): FAIL

In the same Codex session, at `ec89983` (the fixes are `fbfcbe1`), judged against Q45.
- **What passed:** all 67 focused tests. Both re-review 12 counterexamples are
  resolved.
- **Plain records:** these keep exact parity with the certified owners, including
  CVD, market cap, liquidation, OHLCV and the Q32 proxy.
- **Fixed:** S3R12-2, S3R6-2 and S3R6-3. S3R6-1 is fixed under Q45.
- **Partly fixed:** S3R12-1, S3R11-1, S3R11-2, S3R7-1, S3R4-2 and S3R3-2.

The new findings, CONFIRMED with probes:

| Id | Severity | Finding |
| --- | --- | --- |
| S3R13-1 | P1 | **Type membership used hashing and equality.** A caller's metaclass that hashes and compares equal to `Decimal` made its `Decimal` subclass, with a bound `is_finite`, count as a leaf. Clearing the bound list after construction gave warm and fresh sources different chronology heads. |
| S3R13-2 | P1 | **A container's instance state could be the caller's mapping.** An exact `UserDict` whose `__dict__` was a `dict` subclass ran that subclass's `__getitem__` on `data`. This repaired an invalid market-cap request, so the snapshot selected the scope while the certified census refused it. |
| S3R13-3 | P1 | **The index kept the caller's digest keys.** A `str`-subclass key whose equality depends on its own attribute changed evidence and attempt lookups after construction. |

**Owner questions:** none. Q45 covers all three.

**Disposition:** fixed as a distinct commit, then re-reviewed.

### POSTP1-001V2R1 stage 3 re-review 13 fixes (2026-12-26)

The findings are fixed under rulings Q1-Q45, in commit `3edcc9f`.

| Id | Fix |
| --- | --- |
| S3R13-1 | **Every type check is by identity (`is`) and never uses hashing or equality.** This covers the leaf types, the zone types, the container types and the `defaultdict` factories. A metaclass cannot change identity, so a class it answers for is refused. |
| S3R13-2 | **A container's instance state is read only through `dict`'s own operations.** It is read with `object.__getattribute__`, and must be an exact `dict` whose keys are exact strings, exactly the container's own (`maps`, `data`, or none). Its values are read with `dict.__getitem__`, so a state mapping of the caller's class is refused before any lookup runs. A mapping's keys are converted, so a key of the caller's class is refused before it is ever hashed. |
| S3R13-3 | **The evidence and attempt indexes hold the source's own exact-string digest keys.** Each is rebuilt with `str.__str__`, which runs none of the caller's code. A key of the caller's string class makes its entry unholdable, and that refusal wins over any exact key it collides with. A key that is no string at all cannot be reached by any digest lookup, so it is left out. |

**The source no longer runs the caller's code while holding a record.** This
follows from the same rule.
- **Records and attempts must be of an exact standard type.** Before, a record
  was taken with `dict(record)`; now an opaque outer mapping is refused when
  first read (Q45). An outer `defaultdict` attempt is the one exception, taken
  by its items, because the census never calls its factory.
- **The index is read the way the certified readers read it.** A plain `dict`,
  or a read-only proxy over one, is read with `dict`'s own operations. Any
  other mapping is read once, at construction, each value with `[]`, as the
  certified resolver and census read it.

**Tests.** The stage-3 module still has 59 tests; one was extended. These cases are refused, typed, when read, the same way warm or fresh:
- **Metaclass-masked `Decimal`:** it is refused, and clearing its bound list after construction leaves the result unchanged.
- **`UserDict` whose state is the caller's mapping:** it is refused, and the lookup never runs.
- **A `str`-subclass digest key:** the index keys are exact strings, and that entry is refused, for evidence and for an attempt.
- **An opaque outer record:** it is now refused (Q45).

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 371 passed.

**Next:** stage 3 re-review 14.

### POSTP1-001V2R1 stage 3 re-review 14 (2026-12-26): FAIL

In the same Codex session, at `29a8756` (the fixes are `3edcc9f`), judged against Q45.
- **What passed:** all 67 focused tests. The three re-review 13 counterexamples
  are resolved.
- **Plain records:** these keep certified-owner parity: CVD, market cap,
  liquidation and OHLCV, plus the Q32 proxy across six index forms.
- **Fixed:** S3R13-1, S3R13-2, S3R13-3, S3R11-1, S3R4-2, S3R3-2 and S3R6-3.
  S3R6-1 is fixed under Q45.
- **Partly fixed:** S3R12-1, S3R11-2, S3R7-1 and S3R6-2.

The new findings, CONFIRMED with probes:

| Id | Severity | Finding |
| --- | --- | --- |
| S3R14-1 | P1 | **Holding still ran the caller's code, which could repair another record.** An error message read a refused class's `__name__`, which a metaclass can intercept. Iterating an `OrderedDict` hashed a key of the caller's class. Either hook, in an unrelated stray record, repaired an invalid market-cap request: the snapshot selected it, and the certified census refuses it. |
| S3R14-2 | P1 | **The attempt index was read with `[]`, while the census reads it with `.get`.** An index whose `.get` withheld a committed attempt let the snapshot select a scope that the certified census refuses. |
| S3R14-3 | P2 | **An index lookup failure aborted construction.** An unreferenced entry whose lookup raises, or a `ChainMap` over a `defaultdict` with a failing factory, stopped the source from being built. |

**Owner questions:** none. Q45 and the certified readers' semantics cover all
three.

**Disposition:** fixed as a distinct commit, then re-reviewed.

### POSTP1-001V2R1 stage 3 re-review 14 fixes (2026-12-26)

The findings are fixed under rulings Q1-Q45, in commit `2103d38`.

| Id | Fix |
| --- | --- |
| S3R14-1 | **Holding runs none of the caller's code.** Refusal messages are fixed text and read no attribute of a refused class. Every key of a dict-family container is converted from the dict's own storage (`dict.__iter__`) before anything hashes it, and refused unless it is of an exact type. Only then is an `OrderedDict` read in its own order. A stray's metaclass hook or key hash never runs, so it cannot repair another record. |
| S3R14-2 | **An index is read from its own storage, by `dict`'s own operations.** It must be an exact `dict`, `OrderedDict` or `UserDict` (with exactly its own instance state), or a read-only proxy over one. On these types `[]` and `.get` give exactly what the storage holds. Every key must be an exact string, because any other key could answer a digest lookup through its own equality. Any other index makes the whole index unholdable, and every read of it is refused, typed (Q45). The source now takes the certified resolver itself, not a subclass, and reads its `records` without running any of the caller's code. |
| S3R14-3 | **Nothing an index does reaches construction.** An index that cannot be held is decided once and refused at each read. |

**Tests.** The stage-3 module still has 59 tests; one was extended.
- **No caller code runs.** A stray's intercepting metaclass and a hashing key never run, and the decision's inputs are unchanged.
- **Unholdable indexes are refused, typed, on every read.** These are a withholding `.get` attempt index, a failing `[]` evidence index, and a `str`-subclass key, which now refuses its whole index.
- **Standard indexes still work.** An `OrderedDict`, `UserDict` or read-only-proxy index gives the plain inputs.
- **The resolver must be certified.** A resolver subclass is refused.

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 371 passed.

**Next:** stage 3 re-review 15.

### POSTP1-001V2R1 stage 3 re-review 15 (2026-12-26): FAIL

In the same Codex session, at `6ab2c96` (the fixes are `2103d38`), judged against Q45.
- **What passed:** all 67 focused tests.
- **Fixed:** S3R14-1, S3R14-2, S3R14-3, S3R12-1, S3R11-2, S3R7-1, S3R6-2 and
  S3R6-3. S3R6-1 is fixed under Q45.
- **Plain records:** these keep certified-owner parity, and the Q32 proxy passed
  across six index forms.

The new finding, CONFIRMED with probes:

| Id | Severity | Finding |
| --- | --- | --- |
| S3R15-1 | P1 | **An exact `timezone` can hold the caller's `timedelta` subclass.** The offset's `__ne__`, which the certified UTC check runs, was switched by the caller after construction. A source with a warm cache and a fresh one then gave different chronology heads. An exact `timezone`'s name, or an exact `ZoneInfo`'s key, can likewise be the caller's `str` subclass. This reopens S3R3-2 and S3R4-2. |

**Owner questions:** none. Q45 covers it.

**Disposition:** fixed as a distinct commit, then re-reviewed.

### POSTP1-001V2R1 owner ruling on the stage-3 review scope (2026-12-26)

After re-review 15, the owner chose the recommended option:
- **Q46: fix S3R15-1, then bound the review's scope to a stated invariant.**
  The chain source's isolation boundary is this invariant:
  1. a held copy contains only fresh standard-library containers and exact
     immutable values, and references nothing the caller owns;
  2. no code of the caller's runs while the source holds its inputs;
  3. a value it cannot hold so is refused, typed, when first read (Q45).

  Codex keeps reviewing all of stage 3. A finding built on a hostile in-memory
  object counts only if it breaks this invariant. Changing the standard library's
  or R1's own classes or modules in-process (monkeypatching) is out of scope,
  because no copy made in Python can defend against it.

### POSTP1-001V2R1 stage 3 re-review 15 fix (2026-12-26)

The finding is fixed under rulings Q1-Q46, in commit `7de3e09`.

| Id | Fix |
| --- | --- |
| S3R15-1 | **A datetime's zone must be an exact `timezone` whose own offset is an exact `timedelta` and whose own name is an exact string.** Each is read by `timezone`'s own operations. Any other zone is refused when first read (Q45). That covers a `timezone` holding the caller's `timedelta` or `str` subclass, and also a `ZoneInfo`, whose key the caller can supply. With this, every held object is a fresh standard container or an exact immutable value that references nothing the caller owns, which is the Q46 invariant. |

**Tests.** The stage-3 module still has 59 tests; one was extended. These zones are refused from the start, the same way warm or fresh, before and after the caller switches the offset's comparison:
- an offset subclass whose comparison the caller can switch;
- a name subclass;
- a `ZoneInfo`.

UTC and an exact named zone are still held.

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 371 passed.

**Next:** stage 3 re-review 16.

### POSTP1-001V2R1 stage 3 re-review 16 (2026-12-26): stopped, two findings from its log

In the same Codex session, at `f93dc80` (the fix is `7de3e09`), under Q45 and Q46.
The run was **stopped by the service's content flag** before writing its report,
as RBT-105 re-review 4 once was. Its log shows two things.
- **S3R15-1 is fixed.** The `timedelta`-subclass offset, the `str`-subclass
  name and the `ZoneInfo` key are each refused, typed, and no hook runs. Exact
  zones keep their fold.
- **Plain-record parity:** CVD (2,986 records, 42 outputs), market cap (18, 3)
  and liquidation (3,212, a complete day) all reproduce.

It also found two breaks of the Q46 invariant, taken from the log and
reproduced here:

| Id | Severity | Finding |
| --- | --- | --- |
| S3R16-1 | P1 | **An `OrderedDict` with inconsistent storage still ran caller code.** After `dict.__delitem__`, a key leaves the `OrderedDict`'s dict storage but stays in its own order. The key check read the storage and missed that key, and `OrderedDict.items` then hashed it. The value was refused, but the caller's `__hash__` ran. |
| S3R16-2 | P1 | **The resolver's state could carry a key of the caller's class.** With its instance `__dict__` given a `str`-subclass `'records'` key, reading `records` through `object.__getattribute__` compared that key and ran its `__eq__`. |

**Owner questions:** none. Q45 and Q46 cover both.

**Disposition:** fixed as a distinct commit, then re-reviewed.

### POSTP1-001V2R1 stage 3 re-review 16 fixes (2026-12-26)

The findings are fixed under rulings Q1-Q46, in commit `7a93060`.

| Id | Fix |
| --- | --- |
| S3R16-1 | **An `OrderedDict` is no longer held, as an index or as a value.** Its own order can name a key that its storage no longer has, and reading that order hashes the key. So it cannot be read without running the caller's code, and it is refused when first read (Q45). Store data never uses it. Every other dict-family container is read from its own storage, and each key is converted before it is hashed. |
| S3R16-2 | **The certified resolver's `records` is read through its exact instance state.** That state must be an exact `dict` whose one key is the exact string `records`, read with `dict`'s own operations. A state key of the caller's string class is therefore never compared. Such a resolver's whole evidence index is unholdable, and every read of it is refused, typed. |

**Tests.** The stage-3 module still has 59 tests; one was extended.
- **These are refused, typed, and no caller hook runs:**
  - the removed-key `OrderedDict`;
  - an `OrderedDict` index;
  - a resolver whose state key is the caller's string subclass.
- **Still read as given:** a `UserDict` index and a read-only-proxy index.

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 371 passed.

**Next:** stage 3 re-review 17.

### POSTP1-001V2R1 stage 3 independent review, new session (2026-12-26): FAIL

A **new Codex session** (`01a2b2ec`), at `e504b22`, under Q45 and Q46. The old
session could no longer be resumed: its history carries the content-flagged
turn, so every resume was flagged at once.
- **What passed:** all 215 permitted tests (stages 1-3).
- **The Q46 isolation invariant: PASS,** by code reading and minimal probes. No
  earlier isolation defect has regressed.
- **Plain records:** exact parity for CVD, market cap, liquidation and OHLCV.
- **Faithfulness:** Q43's order, the geometry, Q8/Q11, R6-2, the capitulation
  episode, permission (Q39/Q40), management (Q14/Q17/Q42), Q44 and the contract
  (`COMPOSITION_ORDER`, `PRODUCERS`, `CALL_SITES`) were all confirmed.

The findings, all CONFIRMED:

| Id | Severity | Finding |
| --- | --- | --- |
| S3N1-1 | P1 | **A fixed reference-session store was not bound to the source's own evidence.** The source checked each store's identities and receipt bindings, but never that its derivations reproduce against its own snapshot. A store fixed against a resolver missing one committed Bitstamp record verified and gave a different chronology head, with one daily bar fewer, over identical admitted evidence. Bitstamp's daily sessions and the liquidation days needed the same binding. |
| S3N1-2 | P2 | **Envelope elements dropped some owner reason codes.** V1's reason semantics keep each element's originating owner's complete reason-code sequence. The EXIT element took `exit_reasons`, a subset of the owner's `reason_codes`, so an `EXIT_INPUT_MISSING` was dropped. The pending and suppressed ADD elements left out `ADD_REQUIREMENTS_SATISFIED`. |
| S3N1-3 | P2 | **A source with one reference role was accepted.** Its shared inputs then raised `KeyError('CANDIDATE_REFERENCE')`. |
| S3N1-4 | P3 | **A test accepted any non-empty regime model.** The assertion `== "CORE_REGIME_MODEL" or model` passes for any label, where the owner's constant is `CORE_MARKET_ONLY`. |

**Owner questions:** none.

**Disposition:** fixed as a distinct commit, then a focused re-review in the
new session.

### POSTP1-001V2R1 stage 3 new-session review fixes (2026-12-26)

The findings are fixed under rulings Q1-Q46, in commit `3eea944`.

| Id | Fix |
| --- | --- |
| S3N1-1 | **A fixed derivation is read only once it re-derives, at its own origin, from the source's own evidence snapshot.** This covers a reference session, a Bitstamp daily session and a liquidation day. It uses the owners' own replay verifiers (`verify_reference_session_derivation`, `verify_session_derivation`, `verify_liquidation_day`), with the source's held attempts and evidence. Each derivation re-derives once, and the result depends on the snapshot alone. The derivations checked are exactly those a decision reads: the visible reference and Bitstamp sessions, and every liquidation day whose origin is at or before the decision. A store fixed against other evidence refuses with `ChronologyRefused`. The source also now type-checks its liquidation store. |
| S3N1-2 | **Every management element keeps its originating owner's complete reason-code sequence, then R1's own code.** EXIT takes the exit owner's `reason_codes`. Each ADD element, suppressed or pending, takes the add-requirements owner's codes. HOLD takes the hold owner's. TRIM and STOP_MOVE already did. `CALL_SITES` is regenerated from the source: 833 sites. |
| S3N1-3 | **A chain source binds exactly the two reference roles,** each once, and refuses anything else at construction, typed. |
| S3N1-4 | **The regime assertion now requires the owner's `REGIME_MODEL_CORE_MARKET_ONLY` exactly.** |

**Tests.** The stage-3 module now has 60 tests: one is new and two were extended.
- **The new test** checks that a reference store fixed against evidence missing one Bitstamp record refuses, both at a decision and through the whole chronology. Bitstamp's daily store refuses the same way. Liquidation binding is checked through stage 2's own verifier: every visible day is re-derived once from the source's own evidence, and a day that does not reproduce refuses, since this world holds no liquidation evidence. A one-role source is refused.
- **The management test** checks each element's owner codes, and the TRAIL-ADD test checks the pending ADD's codes.

**Commands run.** The stage-1, stage-2 and stage-3 modules with both EPIC Y guard
modules: 372 passed.

**Next:** the focused re-review in the new session.

### POSTP1-001V2R1 stage 3 focused re-review (2026-12-26): PASS — stage 3 closed

The focused re-review ran at `11ae917`, in the new Codex session. All 60 stage-3
tests passed. S3N1-1 to S3N1-4 are FIXED. There are no new findings, no blocking
defect and no owner questions. It also found:
- **Test sensitivity:** three of the four new or extended tests fail on the
  previous code. The fourth corrects an assertion that could never fail, and the
  corrected one rejects a wrong model label.
- **Liquidation binding:** an independent probe ran it on a complete
  liquidation fixture. The genuine day reproduced and an alternate day refused.

| Round | Commit reviewed | Verdict | Findings | Fix commit |
| --- | --- | --- | --- | --- |
| Review | `da7d289` | FAIL | S3-1 to S3-10, two owner questions (Q43, Q44) | `44438a1` |
| Re-review 1 | `88663e9` | FAIL | S3R1-1 to S3R1-9 | `20293be` |
| Re-review 2 | `2581ab9` | FAIL | S3R2-1 to S3R2-5 | `185a810` |
| Re-review 3 | `98920c1` | FAIL | S3R3-1 to S3R3-4 | `28f650d` |
| Re-review 4 | `6145462` | FAIL | S3R4-1 to S3R4-3 | `fc7409b` |
| Re-review 5 | `750d6a8` | FAIL | S3R5-1, S3R5-2 | `8d26cd3` |
| Re-review 6 | `d3a4305` | FAIL | S3R6-1 to S3R6-3 | `9f0618a` |
| Re-review 7 | `6048974` | FAIL | S3R7-1, S3R7-2 | `8612744` |
| Re-review 8 | `857e577` | FAIL | S3R8-1 | `5f3db13` |
| Re-review 9 | `d7fd9ad` | FAIL | S3R9-1, owner question (Q45) | `e698f6c` |
| Re-review 10 | `f2f7e5c` | FAIL | S3R10-1 | `31c1d67` |
| Re-review 11 | `4a467a6` | FAIL | S3R11-1, S3R11-2 | `1769049` |
| Re-review 12 | `2d5ffe7` | FAIL | S3R12-1, S3R12-2 | `fbfcbe1` |
| Re-review 13 | `ec89983` | FAIL | S3R13-1 to S3R13-3 | `3edcc9f` |
| Re-review 14 | `29a8756` | FAIL | S3R14-1 to S3R14-3 | `2103d38` |
| Re-review 15 | `6ab2c96` | FAIL | S3R15-1, then owner ruling Q46 | `7de3e09` |
| Re-review 16 | `f93dc80` | stopped (content flag) | S3R16-1, S3R16-2, from its log | `7a93060` |
| New-session review | `e504b22` | FAIL (Q46 invariant PASS) | S3N1-1 to S3N1-4 | `3eea944` |
| Focused re-review | `11ae917` | PASS | none | none |

The rules stage 3 settled on, beyond the design:
- **The composition contract is mechanically checked.** `COMPOSITION_ORDER`
  (Q43), `PRODUCERS` and `CALL_SITES` are each re-derived from the source by the
  tests. `CALL_SITES` records every call expression, with its complete argument
  binding.
- **The chain source holds only isolated copies (Q45, Q46).** Each copy is made
  of fresh standard containers and exact immutable values, recognised by type
  identity, and runs none of the caller's code. A value it cannot hold so,
  including a class of the caller's own, an `OrderedDict` or a zone other than
  an exact `timezone`, is refused, typed, when first read. Records from the store
  are plain data and are never refused.
- **A fixed store is read only once its derivations re-derive from the source's
  own evidence.** This covers reference sessions, Bitstamp daily sessions and
  liquidation days, each re-derived at its own origin and once.
- **Every envelope element keeps its owner's complete reason codes,** followed
  by R1's own.
- **A chain source binds exactly the two reference roles,** and takes the
  certified resolver itself, not a subclass.

**Residual risks, named:**
- Chain-bound replay is O(n²) in the slot count, because stage 1's census
  verifies every family attempt each time.
- Under Q46, in-process changes to the standard library's or R1's own classes or
  modules are outside the isolation boundary.
- Stage 3's own world holds no liquidation evidence, so its test watches stage
  2's verifier. The reviewer's probe exercised a complete liquidation fixture.

**Stage 3 is closed,** with 60 stage-3 tests; stages 1-3 with both EPIC Y guard
modules give 372. Stage 4 follows Q30's plan, split by Q48 below:
- the ETF adapter on T2 through the ledger;
- the SQL key projection, which includes the derivatives and perp-volume
  families stage 3 takes through `stage4`;
- the drift inventory and runtime binding;
- Decimal pinning.

### POSTP1-001V2R1 stage 4 owner rulings Q47-Q49 (2026-12-26)

**Full suite 24,** at stage 3's close (`750cfd0`): 10,212 passed, 3 skipped,
1 xfailed, **1 failed.**
- **What failed:** EPIC Y's guard
  `test_no_production_code_produces_the_owner_less_entry_inputs`. It allowed only
  the RBT-004 entry composer to construct the owner-less entry inputs:
  `TrendScoreInput(`, `FlowScoreInput(`, `OrderlinessScoreInput(` and
  `reaction_magnitude_fraction=`. R1's composition constructs all four, because
  Q35 adopts the same completion rules.
- **Why it went unseen:** stage 3's regressions did not include that module, and
  suite 23 ran before stage 3's code existed.
- **Q50 (owner, 2026-12-26): name R1 in the guard.** The test now names exactly
  two authorized implementations, the RBT-004 composer and R1's composition. It
  still refuses every other production module, and asserts that both implement
  each pattern.
- **Fix:** `0556f28`; the coverage module gives 66 passed.
- **Full suite 25,** at the recorded fix (`6eba853`): 10,213 passed, 3 skipped,
  1 xfailed, 0 failed.

Before stage 4's code, the owner also ruled on three questions, choosing the
recommended option each time:
- **Q47: the ETF roster is synthetic now and real later.** Stage 4 builds Q7's
  roster in full: its schema, validation and hash binding, and the window
  adapter. All of it is tested on a synthetic roster, as Q31 does for the
  capture plan. The real roster, each fund's first and any end session cited
  to issuer or exchange publications, is a separately reviewed child supplied
  before collection.
- **Q48: stage 4 is split into 4a and 4b, each with its own focused review.**
  - **4a, the families:**
    - Q7's roster and the ETF window adapter (Q2, Q10) on T2 through the
      ledger (R3-5, R4-4);
    - the SQL key projection (R2-6, R3-6, R4-6) for derivatives, perp volume
      and the generic series;
    - the chain source's stage-4 inputs, in place of stage 3's `stage4`
      callable.
  - **4b:** the drift inventory (Q4, R2-7), the runtime binding (R3-7) and
    owner-local Decimal pinning (RR9).
- **Q49: an ETF publication day's windows are fixed at their origin.** A
  day's 5- and 20-session windows are derived once, at the first decision
  whose endpoint is that session, under that decision's receipt. They are
  held in a minted store that is complete from the genesis and re-derived
  from the source's own evidence, as liquidation days are. Later decisions
  read them unchanged, so a later restatement never rewrites the z history.
  Only the current window is fresh at each decision. This applies Q13: an
  earlier decision's own derived output is fixed.

**The derivatives need no ruling.** RR1 and Q6 settle them: a missing
expected observation is recorded and never imputed, and each consuming owner
applies its own certified sparse-window rule.

### POSTP1-001V2R1 stage 4a implemented (2026-12-26)

Stage 4a implements Q48's families under rulings Q47 and Q49, at `cbb5237`.
Stage 4b (the drift inventory, the runtime binding and Decimal pinning) follows
4a's focused review.

**The modules:**
- `prospective_r1_calendar.py`: **the US publication calendar** (Q2, R3-5, Q15,
  R4-4, Q18, RR8).
  - It holds a ledger it verified itself.
  - Each consultation binds the version that the decision's own receipt head
    selects for exactly the dates consulted.
  - Past the admissible coverage, or across a venue disagreement inside the
    consulted range, it refuses typed.
  - The genesis rows always come from T2's own hash-verifying loader.
  - The walk takes the endpoint, the most recent session before the decision's
    UTC date, then the 5- and 20-session windows from it, using the flow owner's
    own `_trailing_publication_dates` on the table's closures.
- `prospective_r1_sql.py`: **the SQL key projection** (R2-6, R3-6, R4-6) for
  funding, open interest, futures basis, perp volume and the generic series.
  - The certified `Select` builders run unchanged on in-memory SQLite, with the
    `raw` schema attached.
  - Each table is created from its certified `Table` and filled with every
    admitted row.
  - Only primary-key columns are read. Naive datetimes are rebuilt as UTC.
  - Values come from the admitted originals.
- `prospective_r1_etf.py`: **the ETF path.**
  - Q7's roster: schema, validation and hash binding, tested on a synthetic roster
    (Q47).
  - The native `etf_flows` row.
  - R2-2's window adapter over the owner's helpers, with Q10's per-window cohort.
  - The census adapter.
  - Each daily decision's windows, fixed at that decision (Q49).
- `prospective_r1_capture.py`: three opt-in census extensions and the six
  families' registry entries.
- `prospective_r1_chronology.py`: **the chain source** reads every stage-4 family
  from its own evidence snapshot.
  - Stage 3's `stage4` callable is gone.
  - Each fixed ETF record re-derives once from the snapshot before it is read
    (as S3N1-1 requires for every fixed store).
  - `stage4_record` holds each family's census and selection, the generic
    series' included, and the ETF records.

**Design decisions, for the review.** Each is a scoped R1 clarification that
applies a ruling or a certified owner rule. None moves science.
1. **Per-identity scopes (census extension).**
   - Before: a family's expected keys were every plan identity crossed with one
     list of times.
   - A stage-4 adapter instead returns each identity's own times, read from the
     census's own validated, chain-bound plan. A supplied plan argument refuses.
   - Needed because an ETF fund is expected only between its first and end
     sessions (Q7), and generic series carry different schedules.
   - A record of a planned identity belongs to the scope up to that identity's
     last expected time. That makes the selector see what a raw read would,
     including AUM evidence that precedes the window (RR8).
   - Stage 1-3 families are unchanged.
2. **Exact selection binding (census extension).** A selector may name the exact
   record behind each selected output.
   - Two generic or ETF revisions can share an identity, time and availability.
   - The census still checks each named record against its eligibility rule.
3. **A record's declared identity follows its own schema (census fix).**
   - Funding and open interest name one venue's instrument with the same fields.
     A perp venue can share an OHLCV provider's name and timeframe.
   - The census read a declared identity from the fields alone. So the stage-4
     integration test found funding and open-interest rows refusing each other's
     scopes as malformed. With real data, a perp venue named like an OHLCV
     provider would have refused the OHLCV scope the same way.
   - Now a record of another family's registered schema declares nothing for this
     family. A record of no registered schema is still read by its fields.
4. **A native row is the row the certified table holds, exactly.** A string fits
   its length, a Decimal fits its `numeric(p, s)` without rounding, and every
   datetime is UTC. As in RBT-106, rounding is the collector's job, done as the
   column does it. The table's own CHECK constraints apply in SQLite, so a
   violation refuses the scope.
5. **Epoch membership (Q32 applied).**
   - An instant observation belongs to the epoch when its first scheduled cutoff,
     the first decision whose `observation_time <= decision` filter admits it,
     is at or after the genesis.
   - A publication date belongs when its origin does. Its origin is the daily
     decision five minutes after it closes, the first whose endpoint it can be.
6. **Schedules.**
   - A publication day is expected at its session's UTC midnight.
   - Derivatives and perp volume observe on an INTERVAL, and perp volume at its
     own timeframe at phase 0.
   - A futures expiry, part of the basis identity, is UTC text, and the contract
     is expected through its expiry.
   - A generic series takes an INTERVAL or US publication days.
7. **Refusals.**
   - A record of a planned identity off its schedule refuses the scope.
   - Two records under one raw primary key refuse it, as the raw table would.
     Derivatives rows are immutable under their key.
   - An ETF flow before its fund's first session refuses: a launch needs a new
     roster version (Q7).
8. **Row order.** The certified queries leave rows unordered. R1 freezes ascending
   primary key in the raw table's own key order, since an owner's Decimal sum
   can round differently by order only past the context precision.
9. **The ETF windows.**
   - The cohort is per window.
   - Each fund's AUM is taken at the earlier of the endpoint and its end session.
   - The AUM is summed in the owner's own first-encounter order, so every window
     whose cohort is active throughout equals `etf_flow_window` field for field.
10. **Fixed at origin (Q49).**
    - Every daily decision's windows are derived once under its own receipt.
    - The store must hold every daily decision since the genesis (as Q33 requires
      for liquidation days), each verified by re-derivation.
    - At a decision the current windows are fresh, and each earlier publication
      day reads the record of its origin.
    - Sessions are linked back through the walks the records themselves made, so
      the history needs no further consultation.
    - A day whose origin walk refused contributes no windows. A gap that no walk
      spans, a refusal longer than the 20-session window, ends the history.
11. **What reads what.**
    - A plan without ETF entries reads no ETF inputs.
    - A family the plan does not name expects nothing.
    - The generic series has no consumer, so its selection is evidence only.

**Tests:** `test_prospective_r1_stage4.py`, 41 tests.
- **The census extensions,** and the schema-aware declaration.
- **The raw-row rules,** including numeric fit at the 18th and 19th places.
- **R3-6's parity list:**
  - a type filter;
  - a native-key collision;
  - the cutoff to the microsecond;
  - code-point against locale revision order;
  - values differing in the 18th place;
  - keys equal to the originals, the basis expiry included.
- **Off-schedule records and the epoch boundary;** a missing key recorded and
  never imputed.
- **The calendar:**
  - parity with the owner's walk on T2;
  - beyond coverage, and a reviewed successor;
  - a venue disagreement;
  - the ledger heads.
- **The roster's validation.**
- **R2-2's list:**
  - parity with `etf_flow_window`;
  - a launch and an exit inside the window;
  - a missing active session;
  - 5- and 20-session cohorts that differ.
- **Q49:** a restatement after a day's origin leaves the day unchanged while the
  current window is fresh; completeness; a refused origin.
- **The chain source's wiring,** re-derivation and refusals.

Stage 3's tests now take the families from captured evidence. Where they handed
perp rows to the callable, they now capture them, and a row at a timeframe the
plan does not name is shown never to reach the inputs. The source's defensive
Q44 refusal is still tested. The two EPIC Y guard lists name the three new
modules.

**Regressions:** stages 1-4, the runner and diagnosis guards and the coverage module
(`test_research_backtest_coverage.py`) give 479 passed before the commit; stages 1, 2 and
4 alone give 196 passed after the declaration fix.

**Residual risks:**
- Each decision's derivative and ETF census runs over the epoch's whole history,
  O(n²) over a run, as the chain replay is.
- A flow dated after its fund's end session is outside every later scope and
  invisible, not refused.
- The real roster and the plan instance are separately reviewed children (Q47,
  Q31).

**Next:** the focused stage-4a review (session `01a2b2ec`), then stage 4b.

### POSTP1-001V2R1 stage 4a focused review (2026-12-26): FAIL

In the Codex session `01a2b2ec`, at `2656221` (implementation `cbb5237`). Codex's 257
stage 1-4 tests and the three guard tests passed. Its probes CONFIRMED nine findings:

| Id | Severity | Finding |
| --- | --- | --- |
| S4R1-1 | P1 | **The calendar's ledger epoch is not bound to the capture epoch.** Two calendars over one verified ledger, one per epoch, both pass `check_chain` and give different ETF endpoints for one receipt chain, against R6-4 and Q26's rule that an old epoch keeps its binding. |
| S4R1-2 | P1 | **The census extensions admit inconsistent scope and winner evidence.** A walk resealed with another decision's time is accepted, because `check_walk` checks seal and shape, not derivation. A supplied companion adapter can name a different tied revision than the one its output came from. |
| S4R1-3 | P1 | **An off-session ETF record before the window can supply AUM.** The schedule check covers the 20-session window only, so a Sunday record before it completed a window that was otherwise missing its AUM. |
| S4R1-4 | P1 | **A long calendar refusal discards valid fixed ETF history.** The history follows walk links, so a refusal longer than the window ends it. Q35's z-score then loses defined observations that Q49 had fixed. |
| S4R1-5 | P1 | **Per-identity scope ends at an identity's last expected key.** An off-schedule record after it, still observable at the decision, escapes refusal. So do an unplanned generic type sharing a planned record's raw key, and a flow after its fund's end session. |
| S4R1-6 | P2 | **An attempt of a family the plan does not name can leave every audit.** A perp record labelled funding, under a plan naming neither family, reached no census. |
| S4R1-7 | P2 | **The calendar's initial 84-day range refuses falsely near coverage start.** Example: 2023-02-15, whose exact window T2 covers. |
| S4R1-8 | P2 | **Malformed schema metadata raises an untyped `TypeError`.** The new schema lookup sits outside `_declared`'s protected read. |
| S4R1-9 | P2 | **A row the raw table's CHECK constraint refuses is labelled `ELIGIBLE_USABLE`.** Its scope refuses, but its key outcome does not show the failed verification. |

**Owner questions raised:**
1. How is the capture epoch bound to a unique ledger epoch?
2. How are out-of-plan records of a family's own schema disposed of?

**Disposition:** the owner rules on the two questions; the fixes follow as distinct commits;
then a focused re-review.

### POSTP1-001V2R1 stage 4a owner rulings Q51-Q52 (2026-12-27)

The owner chose the recommended option on both of the review's questions:
- **Q51: one shared epoch id (S4R1-1).**
  - A capture chain's `epoch_id` is its closure-table ledger epoch's id.
  - The first collection epoch is named `EPOCH_0`, T2's genesis epoch. An
    amendment's new ledger epoch is a new capture epoch.
  - The calendar refuses a chain or receipt whose epoch it does not name, so a
    chain has exactly one ledger epoch and nothing is chosen at use.
- **Q52: unplanned records are audited, as in stages 1-3 (S4R1-5).**
  - A record of a stage-4 family's own kind whose identity the plan or the ETF
    roster does not name is audited out of scope and never reaches the owners.
  - A newly launched fund is unused until a new roster version lists it (Q7).
  - A planned record wins a raw-key clash with an unplanned one.
  - Only planned identities refuse: for a record off their schedule, or a flow
    outside their fund's life. A planned identity is examined for every record
    observable at the decision, not only up to its last expected key.

The other seven findings are fixed under the existing rulings.

### POSTP1-001V2R1 stage 4a review fixes (2026-12-27)

The fixes are `6c464a7`, under rulings Q51 and Q52:

| Finding | Fix |
| --- | --- |
| S4R1-1 | **One epoch (Q51).** The calendar refuses a chain or a receipt whose epoch it does not name, in `check_chain` and in every walk. The stage-4 test chains are `EPOCH_0`. |
| S4R1-2 | **No caller supplies a walk or a selector.** The census hands every per-identity adapter its own plan and the decision's own receipt, and refuses either as an argument. An argument a scope does not take refuses, typed. The ETF adapter derives its walk itself, from the calendar and that receipt. Each companion module registers its family's one adapter (stage 2's OHLCV and liquidation adapters included), and the census takes no other. An SQL output must be the named record's own row. |
| S4R1-3 | **The ETF walk lists every session from the epoch's first publication date through the endpoint.** Every record of a planned fund dated through the day before the decision is checked against it, the AUM evidence before the window included. |
| S4R1-4 | **A decision's history is its own walk's session list.** Each earlier day reads its origin record, so a refusal of any length leaves the days before it in the history; a refused origin contributes no windows. The walk-link chaining is gone. |
| S4R1-5 | **Planned identities are examined at every observable record.** A per-identity scope is an `IdentityScope`: the expected times, and an examination bound. For the derivatives and the generic series the bound is the decision; for the ETF it is the day before the decision's date. Every record of a planned identity up to the bound is in scope. An off-schedule record therefore refuses wherever it falls, including a basis observation after its expiry, and so does a flow after its fund's end session. Unplanned identities are audited out of scope, as Q52 rules. |
| S4R1-6 | **A family's census runs even when the plan names none of it,** so every attempt labelled with it is audited. A plan without ETF entries gets an audit-only ETF census, in `stage4_record`. |
| S4R1-7 | **The walk's search never reaches below the epoch's admissible coverage.** A covered walk, such as 2023-02-15's, no longer refuses. |
| S4R1-8 | **The schema lookup reads only a string schema.** A malformed one declares by its fields, typed. |
| S4R1-9 | **The raw tables' CHECK constraints are restated by name and text.** A test holds them equal to the tables' own. They apply when a row is built, so a violating row is refused at capture. A record sealed around the builder fails verification and is `CONTRADICTORY`. |

**Tests:** 49 stage-4 tests, eight of them new. Each new test reproduces one of Codex's
probes: the amendment epoch, the tied-revision substitution, a Sunday AUM record, a
refusal longer than 20 sessions, a trailing off-schedule record, a post-expiry basis, a
post-end flow, an unplanned type and an unlisted fund under Q52, an unplanned family's
audit, the 2023 walk, and a malformed schema.

**Regressions:** stages 1-4, the runner and diagnosis guards and the coverage module give
487 passed.

**Next:** the focused re-review in session `01a2b2ec`.

### POSTP1-001V2R1 stage 4a focused re-review 1 (2026-12-27): FAIL

In the session `01a2b2ec`, at `6d0d7e8` (fixes `6c464a7`). Codex's 265 stage 1-4 tests and
the three guard tests passed. The eight new regression tests and the strengthened CHECK test
all failed on the previous code, for the expected reasons.

| Earlier finding | Status |
| --- | --- |
| S4R1-3, S4R1-5, S4R1-8, S4R1-9 | fixed |
| S4R1-4, S4R1-6, S4R1-7 | original cases fixed; see S4R2-3..S4R2-5 |
| S4R1-1, S4R1-2 | partly fixed; see S4R2-1, S4R2-2 |

The new findings, each CONFIRMED with a synthetic probe:

| Id | Severity | Finding |
| --- | --- | --- |
| S4R2-1 | P1 | **A capture epoch can begin before its ledger epoch opens.** An `EPOCH_1` chain whose genesis receipt bound T2 alone passed `check_chain`. |
| S4R2-2 | P1 | **The companion registry trusts its first writer.** A caller's adapter registered before the companion module's import was accepted. A `binds_output` check is skipped when nothing is selected. |
| S4R2-3 | P1 | **A historical venue disagreement refuses every later ETF window.** The history consultation applies the window's disagreement refusal to the whole epoch. |
| S4R2-4 | P2 | **A decision before the coverage floor raises an untyped refusal** (an inverted range), not `CalendarRefused`, so no refused record can be fixed. |
| S4R2-5 | P2 | **A calendar refusal skips the Q52 audit.** Unplanned ETF and publication-day generic attempts get no census. |
| S4R2-6 | P2 | **The public history reader accepts a current record whose walk was shortened and resealed.** |

There were no owner questions. The fixes follow under the existing rulings.

### POSTP1-001V2R1 stage 4a re-review 1 fixes (2026-12-27)

The fixes are `bf72b8e`, under the existing rulings:

| Finding | Fix |
| --- | --- |
| S4R2-1 | **The capture epoch must be open from the genesis receipt on (Q51).** `check_chain` requires every receipt's ledger to open the chain's epoch. The ETF derivation and every publication-day selection check the chain first. |
| S4R2-2 | **No registration.** The census looks up each family's adapter by a fixed module path, as the companion module itself names it in `COMPANION_ADAPTERS`, so neither registration order nor a caller's adapter decides. For a selector bound to its outputs, the named records and the one-output-per-record count are checked before any record, so an empty selection with an output refuses. |
| S4R2-3 | **A venue disagreement refuses only inside a window walk or its endpoint search.** Earlier in the epoch's history the date is **unsettled**: never a publication day, and a record on it is never judged off its schedule. Its origin walk refused, so it holds no windows either way, and the window that no longer reaches it is derived afresh. Publication-day generic series read the same settled sessions. |
| S4R2-4 | **A decision whose endpoint search or history starts before the admissible coverage refuses typed,** `CLOSURE_TABLE_BEYOND_ADMISSIBLE_COVERAGE`, and is fixed as a refused record. |
| S4R2-5 | **A calendar refusal still audits.** The refused ETF record, and a refused publication-day selection, carry an audit census whose scope is `MISSING_INPUT` with the calendar's reason. It expects and examines nothing, so every attempt, unplanned ones included, is audited out of scope (Q52). Only the calendar's own refusal reasons are accepted. |
| S4R2-6 | **The history reader derives the decision's own windows.** `read_publication_days` takes the evidence, not a current record, and the chain source uses it. |

**Tests:** 55 stage-4 tests, six of them new, each reproducing one of Codex's probes:
- an `EPOCH_1` chain that begins before its amendment;
- a caller's adapter, and an empty selection with an output;
- a historical disagreement under a later complete window, equal to `etf_flow_window`;
- the 2023-01-01 decision;
- the audits of an unlisted fund and an unplanned series under a refusal;
- the reader's interface.

**Regressions:** stages 1-4, the runner and diagnosis guards and the coverage module give
493 passed.

**Next:** focused re-review 2 in session `01a2b2ec`.

### POSTP1-001V2R1 stage 4a focused re-review 2 (2026-12-27): FAIL

In the session `01a2b2ec`, at `1d6ffb7` (fixes `bf72b8e`). Codex's 271 stage 1-4 tests and the
three guard tests passed. All six new regression tests failed on the previous code, as
expected.

| Earlier finding | Status |
| --- | --- |
| S4R2-2, S4R2-4 | fixed |
| S4R2-1, S4R2-3, S4R2-5, S4R2-6 | original cases fixed; see below |
| S4R1-3..S4R1-9 | still fixed |

The findings:

| Id | Severity | Finding |
| --- | --- | --- |
| S4R3-1 | P1 | **Direct census execution bypasses the epoch-open check** (CONFIRMED). `select_family` and the ETF derivation check the genesis activation, but `run_census` with the genuine adapter does not. |
| S4R3-2 | P1 | **A caller can manufacture a calendar refusal** (CONFIRMED). The audit path accepts a `refusal` argument with a recognised reason, even for an interval family that consults no calendar, and suppresses a valid selection as `MISSING_INPUT`. |
| S4R3-3 | P1 | **An unsettled date can supply the AUM that completes a later ETF window** (PLAUSIBLE; behavior CONFIRMED). The rulings settle the date's window membership and its exemption from the schedule refusal, not whether its values may be used. **Owner question.** |
| S4R3-4 | P2 | **A publication-day generic series selects observations on unsettled dates** (CONFIRMED). Their keys are not expected, yet their rows are selected. |
| S4R3-5 | P2 | **The public ETF reader can combine incompatible evidence snapshots** (CONFIRMED). It does not check the fixed records against the evidence it derives the current record from. The chain source's binding protects its own path. |

### POSTP1-001V2R1 stage 4a owner ruling Q53 (2026-12-27)

The owner chose the recommended option on re-review 2's question (S4R3-3):
- **Q53: a record on an unsettled date is audited and supplies no values.**
  - Unsettled dates are dates outside the current window where the closure table
    records a venue disagreement.
  - A record on such a date is outside the scope. It is audited, it is never
    refused as off its schedule, and it is never a source of flow or AUM.
  - A window missing AUM elsewhere stays missing.
  - The same holds for a publication-day generic series (S4R3-4).

The other four findings are fixed under the existing rulings.

### POSTP1-001V2R1 stage 4a re-review 2 fixes (2026-12-27)

The fixes are `c5522c4`, under ruling Q53 and the existing rulings:

| Finding | Fix |
| --- | --- |
| S4R3-1 | **The census itself enforces the epoch's opening.** It hands every per-identity adapter the verified chain, beside its own plan and receipt, and refuses any of the three as an argument. An adapter that consults the closure calendar checks the chain first, its epoch open from the genesis receipt: the ETF adapter, and a publication-day generic series. A direct `run_census` cannot skip it. |
| S4R3-2 | **No caller can declare a calendar refusal.** The `refusal` argument is gone, and an argument a scope does not take refuses, typed. A refusal arises only from the adapter's own consultation. It then expects and examines nothing, so every attempt is audited, and the scope is `MISSING_INPUT` with the calendar's reason. `select_family` and the ETF derivation read the refusal from that census. |
| S4R3-3 | **Q53: a record on an unsettled date supplies no values.** An `IdentityScope` names the unsettled slots, and a record on one is outside the scope. It is audited out of scope, never judged, never selected and never a source of flow or AUM, so a window missing AUM elsewhere stays missing. |
| S4R3-4 | **A publication-day generic series' unsettled dates are outside its scope the same way.** Its expected keys and its selection both follow one settled consultation. |
| S4R3-5 | **The public reader re-derives every fixed record it reads from the evidence it is given.** `read_publication_days` refuses a store fixed against other evidence. The chain source keeps its own one-time binding (S3N1-1) and reads the history against its own fresh windows. |

**Tests:** 60 stage-4 tests, five of them new, each reproducing one of Codex's probes:
- a direct census over a late-opening epoch, for the generic series and the ETF;
- a caller's refusal;
- Q53's AUM case;
- the unsettled generic row;
- the mixed-evidence reader.

**Regressions:** stages 1-4, the runner and diagnosis guards and the coverage module give
498 passed.

**Next:** focused re-review 3 in session `01a2b2ec`.

### POSTP1-001V2R1 stage 4a focused re-review 3 (2026-12-27): FAIL

In the session `01a2b2ec`, at `c3a59c1` (fixes `c5522c4`). Codex's 276 stage 1-4 tests and the
three guard tests passed. All five new regression tests failed on the previous code, as
expected.
- **S4R3-1, S4R3-2 and S4R3-5 are fixed.** The original cases of S4R3-3 and S4R3-4 are fixed too.
- **The remaining findings** concern how completely Q53's exclusion applies. Each is CONFIRMED:

| Id | Severity | Finding |
| --- | --- | --- |
| S4R4-1 | P1 | **A claimed settled key brings an unsettled ETF record back into scope.** The exclusion follows the record's declared slot, but a claimed key overrides it, and the resulting key mismatch refuses an otherwise complete window. |
| S4R4-2 | P1 | **The unsettled slots are family-wide.** In a generic plan mixing a publication-day series with an interval series, a valid interval observation at midnight refuses the scope evidence, and an off-schedule interval record is audited instead of refusing. |
| S4R4-3 | P2 | **The exclusion matches exact midnights.** A publication-day observation at 01:00 on an unsettled date still refuses as off schedule, though Q53 covers every record on the date. |
| S4R4-4 | P3 | **`read_publication_days` with an invalid store raises `AttributeError`** before its typed store check. |

There were no owner questions; Q51-Q53 cover the fixes.

### POSTP1-001V2R1 stage 4a re-review 3 fixes (2026-12-27)

The fixes are `945a18c`, under Q53:

| Finding | Fix |
| --- | --- |
| S4R4-1 | **A record of a planned identity on one of its unsettled dates is outside the scope, whatever key it claims.** The census's membership test excludes it before any claim is read. It stays audited: out of scope, and among the key-mismatch attempts when its claim disagrees. It never refuses a window. |
| S4R4-2 | **Unsettled dates are per identity.** `IdentityScope.unsettled` maps each planned identity to its own dates. A publication-day generic series and every ETF fund take the calendar's unsettled dates; an interval identity takes none and keeps its own schedule. A valid interval midnight is selected, and an off-schedule one refuses. |
| S4R4-3 | **The exclusion is by UTC date, not exact midnight,** so every record on the date is outside, at any hour. On a settled date an off-hour publication-day record still refuses. |
| S4R4-4 | **`read_publication_days` checks the store's type first,** and refuses typed. |

**Tests:** 64 stage-4 tests, four of them new, each reproducing one of Codex's probes:
- a settled key claimed by an unsettled-date record;
- the mixed publication-day and interval plan, with its off-schedule case;
- a 01:00 record on the unsettled date, beside an off-hour settled one;
- the unminted store.

**Regressions:** stages 1-4, the runner and diagnosis guards and the coverage module give
502 passed.

**Next:** focused re-review 4 in session `01a2b2ec`.

### POSTP1-001V2R1 stage 4a focused re-review 4 (2026-12-27): FAIL

In the session `01a2b2ec`, at `2c106a0` (fixes `945a18c`). Codex's 280 stage 1-4 tests and the
three guard tests passed. All four new regression tests failed on the previous code, as
expected.
- **S4R4-1, S4R4-2 and S4R4-4 are fixed.** S4R4-3 is fixed for every consulted date.
- **One finding remains,** CONFIRMED:

| Id | Severity | Finding |
| --- | --- | --- |
| S4R5-1 | P2 | **An unsettled date is missed when the epoch begins partway through it.** The publication-day consultation starts the day after the epoch's lower bound. With a genesis at 08:05 on an unsettled date, a VIX record at 08:00 that day is in the epoch but not in the consulted range. It refuses the scope as off schedule instead of being audited out of it. |

There were no owner questions; Q52 and Q53 cover the fix.

### POSTP1-001V2R1 stage 4a re-review 4 fix (2026-12-27)

The fix is `19545a2`, under Q53. **S4R5-1:** a publication-day series' consultation now starts
on the date that holds the epoch's lower bound, so every date an in-epoch record can bear is
consulted. That date's midnight still falls before the epoch by the instant rule, so the expected
keys are unchanged. A record later that day is in the epoch: on an unsettled date it is audited
out of scope, and on a settled date off midnight it refuses as off schedule.

**Tests:** 65 stage-4 tests. The one new test reproduces Codex's probe (genesis at 08:05 on the
unsettled date) and fails on the previous code.

**Regressions:** stages 1-4, the runner and diagnosis guards and the coverage module give
503 passed.

**Next:** focused re-review 5 in session `01a2b2ec`.

### POSTP1-001V2R1 stage 4a focused re-review 5 (2026-12-27): FAIL

In the session `01a2b2ec`, at `4378bb5` (fix `19545a2`). Codex's 281 stage 1-4 tests and the
three guard tests passed. The new regression test failed on the previous code, as expected.
**S4R5-1 is fixed.** The fix introduced one regression, CONFIRMED:

| Id | Severity | Finding |
| --- | --- | --- |
| S4R6-1 | P2 | **An empty partial first date outside coverage refuses an otherwise covered scope.** The consultation always reaches the date holding the epoch's lower bound. With a genesis at 2023-01-01 00:05 that date is 2022-12-31, before T2's coverage, so a VIX scope whose expected dates and record T2 fully covers became `MISSING_INPUT`. An actual record on the uncovered partial date must still refuse typed, with its audit. |

There were no owner questions.

### POSTP1-001V2R1 stage 4a re-review 5 fix (2026-12-28)

The fix is `453d2e7`. **S4R6-1:** a publication-day consultation reaches the date holding the
epoch's lower bound only when a publication-day record of the epoch is declared on it. The census
hands every per-identity scope each planned identity's declared slots for this. An empty partial
date adds no dependence on coverage. A record on an uncovered partial date still refuses, typed,
with its audit.

The census also hands the selector the scope its adapter made: its own consultation, sessions,
unsettled dates or the calendar's refusal. So the expected keys and the selection read one
consultation, and the selector never consults again. The census refuses the declared slots or a
scope as caller arguments.

**Tests:** 66 stage-4 tests. The new one reproduces Codex's probe (the 2023-01-01 genesis) and its
companion case, and fails on the previous code.

**Regressions:** stages 1-4, the runner and diagnosis guards and the coverage module give
504 passed.

**Next:** focused re-review 6 in session `01a2b2ec`.

### POSTP1-001V2R1 stage 4a focused re-review 6 (2026-12-28): FAIL

In the session `01a2b2ec`, at `8148a17` (fix `453d2e7`). Codex's 282 stage 1-4 tests and the
three guard tests passed. The new regression test failed on the previous code, as expected.

**S4R6-1 is fixed.** The SQL census makes one calendar consultation. One finding remains,
CONFIRMED:

| Id | Severity | Finding |
| --- | --- | --- |
| S4R7-1 | P2 | **A future declared slot widens the current decision's consultation.** The partial-date rule checks a declared slot's identity, date and epoch, not that it lies at or before the decision. A VIX record dated 09:00 and committed at an 08:05 decision drew in the uncovered 2022-12-31 and suppressed a valid SOPR selection. |

There were no owner questions; Q52's examination bound resolves it.

### POSTP1-001V2R1 stage 4a re-review 6 fix (2026-12-28)

The fix is `45894ce`.
- **S4R7-1:** the partial-date rule now counts only a declared slot at or before the decision, the
  scope's own examination bound (Q52). A future record on the partial date is audited out of scope
  and never widens the consultation.
- **The same boundary, applied to the ETF history.** Found while fixing S4R7-1:
  - An epoch starting at the coverage start, with a genesis at 2023-01-01 00:05, has its first
    publication date on 2022-12-31. That is a Saturday before T2. A weekend needs no table and is
    never a session.
  - So the walk now consults from the coverage start, and every later walk T2 covers succeeds.
  - An uncovered weekday in the history still refuses, typed.

**Tests:** 68 stage-4 tests, two of them new. One reproduces Codex's probe and fails on the
previous code. The other covers the epoch starting at the coverage start.

**Regressions:** stages 1-4, the runner and diagnosis guards and the coverage module give
506 passed.

**Next:** focused re-review 7 in session `01a2b2ec`.

### POSTP1-001V2R1 stage 4a focused re-review 7 (2026-12-28): PASS — stage 4a closed

In the session `01a2b2ec`, at `00a49cc` (fix `45894ce`). Codex's 284 stage 1-4 tests and the
three guard tests passed. Both new regression tests failed on the previous code, as
expected. No P0-P3 finding remains.

Codex's own probes agreed with the certified owners:
- the generic-series query, to the microsecond at the decision bound;
- T2's walk and `etf_flow_window` from T2's coverage start. The 20-session window equalled
  `etf_flow_window` field for field, and the reader kept all 30 covered sessions, 19 of them
  refused origins carrying no windows.

**Stage 4a is CLOSED (2026-12-28).** Its review history:

| Round | At | Verdict | Findings | Fix |
| --- | --- | --- | --- | --- |
| Focused review | `2656221` | FAIL | S4R1-1..S4R1-5 P1, S4R1-6..S4R1-9 P2; rulings Q51-Q52 | `6c464a7` |
| Re-review 1 | `6d0d7e8` | FAIL | S4R2-1..S4R2-3 P1, S4R2-4..S4R2-6 P2 | `bf72b8e` |
| Re-review 2 | `1d6ffb7` | FAIL | S4R3-1..S4R3-3 P1, S4R3-4..S4R3-5 P2; ruling Q53 | `c5522c4` |
| Re-review 3 | `c3a59c1` | FAIL | S4R4-1..S4R4-2 P1, S4R4-3 P2, S4R4-4 P3 | `945a18c` |
| Re-review 4 | `2c106a0` | FAIL | S4R5-1 P2 | `19545a2` |
| Re-review 5 | `4378bb5` | FAIL | S4R6-1 P2 | `453d2e7` |
| Re-review 6 | `8148a17` | FAIL | S4R7-1 P2 | `45894ce` |
| Re-review 7 | `00a49cc` | **PASS** | none | — |

**The rules 4a adds, for the exact-hash review:**
- **The certified queries,** run unchanged on in-memory SQLite. Primary keys only are read;
  UTC is rebuilt; values come from the admitted originals.
- **Q7's roster and R2-2's window adapter,** with Q10's per-window cohort.
- **Each daily decision's ETF windows fixed under its own receipt (Q49).** The history reads
  each day's origin record across any refusal.
- **The closure calendar through the ledger,** in the chain's own epoch, open from its genesis
  (Q51).
- **Census authority:**
  - the census's own plan, chain, receipt and scope;
  - each companion module's own adapter by a fixed path;
  - exact output binding.
- **Q52:** planned identities are examined at every observable record, and unplanned ones are
  audited.
- **Q53:** an unsettled date's record is audited, per identity and by date, and supplies no
  values.

**Residual risks:**
- **O(n^2) censuses.** Each decision's derivative and ETF census runs over the epoch's
  history, as the chain replay does. The calendar checks the chain at each consultation.
- **Calendar authenticity.** Genesis rows are T2's own. A successor's rows rest on stage 1's
  authenticated-lookup contract.
- **Children reviewed separately.** The real roster and the plan instance (Q47, Q31).
- **Unsettled dates are inert.** A date the table cannot settle, outside the current window,
  contributes nothing. T2 has none.

**Full suite 26,** at the closure record (`be08f56`): 10,281 passed, 3 skipped, 1 xfailed,
0 failed.

**Next:** stage 4b, the drift inventory (Q4, R2-7), the runtime binding (R3-7) and Decimal
pinning (RR9), each with its focused review; then stage 5.

### POSTP1-001V2R1 stage 4b implemented (2026-12-28)

Stage 4b implements Q48's second half at `94ec7eb`: the drift inventory (Q4, DR6, RR7,
R2-7), the runtime binding (R3-7) and Decimal pinning (DR8, RR9). Stage 5 calls its
verification at construction and at replay and binds the manifest into the corpus hash.

**The module:** `prospective_r1_drift.py`, standard library only at import.
- **The reference inventory (R2-7).** A frozen list of the 238 first-party names, in 49
  owner modules, that R1's modules reference outside R1. Each is a `from <owner> import
  name`, or an attribute of an owner module imported under an alias. A static scan of R1's
  own modules must find exactly that set.
  - The scan refuses a form it cannot enumerate:
    - a plain or relative import of a first-party module, or a star import;
    - an owner module used other than by attribute, or an owner attribute written;
    - an owner module reached through another R1 module;
    - dynamic code, or a module looked up by name.
  - The one dynamic import is the census's companion lookup. It is frozen by its site and
    may load only R1 modules.
  - At replay, every name must resolve to an object defined in the closure.
- **The closure (Q4, RR7).** The static first-party import closure of R1's modules: 113
  modules, each package whose `__init__` the import runs included. Imports anywhere in a
  file count, so an import inside a function counts too. The closure is frozen and equals,
  exactly, what a fresh process loads when it imports R1.
  - The scan is complete because no closure module imports by name. One that calls
    `__import__`, `eval` or `exec`, or imports `importlib`, `pkgutil`, `runpy` or
    `zipimport`, refuses. None does.
  - R1's own 11 modules are left out: stage 5 anchors them by their own hashes, and the
    manifest records each one's digest.
- **The drift table (R2-7).** Every closure file, and every bound data file, is compared
  with its bytes at `946e393`. Six files differ, and each is a reviewed entry with its
  current digest:

  | File | Change | Classification | Ticket |
  | --- | --- | --- | --- |
  | `db/__init__.py` | modified: re-exports the research schema's trusted-acquisition table | not material | POSTP1-001V2B |
  | `db/research.py` | added: that table in its own `research` MetaData | not material | POSTP1-001V2B |
  | `research/us_equity_market_closures_v2.py` | added: T2 | material | POSTP1-001V2A-T2 |
  | T2's definition, closure rows and source index | added | material | POSTP1-001V2A-T2 |

  - Why not material: R1 reads only raw tables. Each raw table is created alone, from the
    raw MetaData.
  - The scientific packages are unchanged since the baseline: features, data, quant,
    signals, risk, portfolio, backtest, levels and config.
  - An unlisted difference refuses, and so does a listed file whose digest moved.
- **The bound data files.** These are the files the closure reads, found by an audit hook
  over stages 1-4:
  - the strategy configuration `default.toml`, unchanged since the baseline;
  - T2's three tables.
- **The loaded tree.** Each loaded closure and R1 module must come from its bound source
  file, through the standard source loader.
- **The runtime (R3-7):**
  - the interpreter: its SHA-256, `sys.version`, its implementation, and its standard
    library's tree digest; its real path is recorded in each manifest;
  - the C `decimal` with its libmpdec version;
  - SQLite's library version.

  Every distribution that a module loaded by the R1 import comes from is bound:
  - NumPy, SciPy and SQLAlchemy;
  - alembic, which the closure imports;
  - Mako, MarkupSafe, Pygments, greenlet and typing_extensions, which load in turn.

  For each one:
  - its version and the digest of its `RECORD` are bound;
  - every file `RECORD` lists with a hash is verified, about 3,200 files;
  - each loaded module under its top-level names, submodules included, must be one of its
    own verified files.

  The site-packages startup hooks are bound too: each `.pth` file and the modules its
  import lines load. Any mismatch refuses.
- **Decimal (DR8, RR9).** The frozen context is the interpreter default's own parameters.
  - `decimal.DefaultContext` must hold it, because an owner's call-time `Context(prec=N)`
    takes its other parameters from it.
  - The two owner-local contexts built at import are verified against their frozen full
    parameters: the V1 corpus's `_CONTEXT` and source integrity's `DECIMAL_CONTEXT`, each
    `Context(prec=60)`. The parameters are precision, rounding, exponent limits, clamping,
    capitals, traps and flags.
  - No other context may exist at module level in the loaded tree.
  - R1's construction and replay entry points refuse a changed default or owner-local
    context, at entry and at exit, and run inside the frozen context. So an ambient change
    cannot reach an owner invocation. There are 26:
    - the public compose, derive, fix, read, re-derive, resolve, re-time, run, select and
      verify functions of the family modules, the composition and the chronology;
    - the chain bars and the chain source's methods.
  - `pin_decimal_default()` is the corpus process's pin. It must run before any owner
    holding a context is imported, and refuses after.
- **The trace (R2-7).** `trace_owner_calls` records every call from an R1 frame into
  first-party code outside R1 and the tests. `check_trace` holds each one inside the
  inventory:
  - a function by its inventory name, as written or as defined;
  - a method of an inventory class, or of a class an inventory module defines;
  - a dataclass-generated method in an inventory module.

  An inventory function's or class's defining module counts as an inventory module.
- **`verify_environment()`:**
  - imports R1;
  - checks the inventory, the closure, the drift table, the loaded tree, Decimal and the
    runtime;
  - returns a sealed-digest manifest.

  `drift_contract()` seals every frozen table and rule.

**Design decisions, for the review:**
1. **The closure is taken whole, I/O modules included.** Q4 excluded I/O, command-line
   and corpus modules. R2-7 compares every module in the entry points' closure, and RR7
   takes mixed modules whole.
   - Each I/O module in the closure is imported by a package an entry point's import
     runs, so it executes in R1's process. Examples are the database modules and the
     exchange clients `btc_predictor.data` imports.
   - No command-line module is in the closure. The V1 corpus is bound whole, with its
     selectors.
2. **The runtime binds more than R3-7 names:**
   - every distribution the import loads, not only NumPy, SciPy and SQLAlchemy;
   - the standard library's tree;
   - the startup hooks.

   Each executes in R1's process. The interpreter's real path is recorded per manifest,
   not frozen in public code.
3. **A re-exported name resolves to its defining module (found by the trace).** R1
   imports `EtfFlow` through `btc_predictor.data`, but its methods run in
   `btc_predictor.data.etf_flows`. The inventory records the import site, and the trace
   check resolves each function and class to its definition.
4. **The pinned entry points are a rule a test holds the code to.** A decorator is not a
   call, so the composition's frozen call-site table is unchanged. Smaller public helpers
   run inside their caller's pin.
5. **The verifier is exempt from the dynamic-code rules.** It reads modules by name to
   inspect them and invokes no owner. The import rules still apply to it.
6. **Verification runs per construction or replay, not per call.** It takes about two
   seconds, most of it the `RECORD` hashes. The Decimal check runs on every pinned call.

**Tests:** `test_prospective_r1_stage4b.py`, 36 tests, 63 with parameters.
- **The inventory:**
  - the scan reproduces it;
  - ten unenumerable reference forms each refuse;
  - an added reference and a dropped one each refuse;
  - the companion lookup may load only R1.
- **The closure:**
  - it equals a fresh process's loaded set;
  - an import added inside a function changes it;
  - each of five ways of importing by name refuses;
  - a missing module refuses;
  - every third-party module the closure or R1 imports is a bound distribution's.
- **The baseline and the drift table:**
  - each baseline digest equals `git show 946e393:<path>`;
  - every difference is listed, kind and digest exact, and only the differences.
- **The mutation controls (RR7, R2-7).** Each refuses, naming its file:
  - a V1 selector (the CVD window's exact-hour check);
  - a transitive tolerance (`quant.arrays`, which sizing reaches through
    `quant.comparisons`);
  - the ETF lookback, 5 to 6;
  - the trim owner's crowding branch, outside the synthetic success path;
  - a configuration byte;
  - a reviewed not-material file;
  - T2's rows.

  The lookback mutation also refuses the whole binding in a fresh process importing a
  mutated copy of the package, and the unmutated copy binds.
- **The loaded tree:** a module from elsewhere, or by a sourceless loader, refuses; so does
  an entry point replaced, swapped or deleted.
- **The trace:**
  - the stage-3 market chronology, the stage-4 world's construction and its chain
    chronology stay inside the inventory, across nine named owner modules;
  - a call to an owner function outside the inventory refuses.
- **Decimal:**
  - the frozen context is a fresh interpreter's default;
  - the module-level contexts are exactly the AST scan's.
  - **Pre-import changes, in fresh processes:**
    - pinned before import, a changed default leaves the loaded tree's whole import-time
      Decimal state pristine;
    - unpinned, it refuses;
    - restored after import, the owner contexts refuse;
    - a pin after import refuses.
  - **A post-import ambient change:** the pinned chronology reproduces exactly, and every
    owner invocation sees the frozen context. Without its pin, the same chronology
    differs.
  - **A changed default refuses every entry point:** its precision, rounding, exponent
    limit, a trap or a flag.
  - **An owner-local context changed refuses:** its precision, a flag, replacing it, or
    an extra context.
- **The runtime:**
  - the frozen runtime is the running one;
  - each field changed refuses;
  - a `RECORD` file that differs or is missing refuses (on a synthetic distribution);
  - an impostor module refuses, a submodule from elsewhere and a module file `RECORD`
    lists without a hash among them;
  - every file the R1 import loads is a bound distribution's or the tree's own.
- **The manifest** reproduces, and the contract is sealed.

The two EPIC Y guard lists name the module. Stages 1-4a's tests are unchanged.

**R1 regression:** 569 passed across stages 1-4b, the two EPIC Y guards and the
coverage module, with stages 1-4a's tests under the new pins.

**Residual risks:**
- **Same-account filesystem trust.** A file changed after import, or a bytecode cache
  crafted to match its source's timestamp, is not detected. Stage 5's launch can run with
  `-B` and an empty bytecode prefix, as RBT-105 did.
- **In-process mutation.** Owner state changed by code other than R1 is not detected. The
  scan shows R1 writes no owner attribute, and the corpus process runs only R1.
- **Libraries outside the interpreter's tree are not bound,** the system math library
  among them. The owners R1 invokes use no BLAS routine.
- **Machine-specific values.** The frozen runtime is the owner's `.venv312`. A reinstall,
  or a moved checkout, refuses until a reviewed update.

### POSTP1-001V2R1 stage 4b focused review (2026-12-28): FAIL

In the same Codex session, at `1e1677f`, recording the implementation `94ec7eb`. The 347 tests
of stages 1-4b and the three EPIC Y guards passed. Of the reviewed points, these passed:
- the drift table, with its baseline digests, its six classifications and the four bound data
  files;
- the mutation controls;
- the closure's inclusion of I/O modules, as consistent with R2-7 and RR7;
- stage 1-4a behaviour under the pins.

Six findings, all CONFIRMED, no owner questions:

| ID | Severity | Finding |
| --- | --- | --- |
| S4B-1 | P1 | **Module origin in the runtime.** The standard library is bound by its tree, but not that the process loaded its modules from it. A `decimal.py` supplied through `PYTHONPATH`, keeping the C implementation but changing `localcontext`, changed an ETF result under an identical manifest. A substituted startup finder did the same. |
| S4B-2 | P1 | **Unenumerated dynamic imports.** `from importlib import import_module as x` escaped both the reference scan and the closure, loading a first-party module outside the bound set under a valid manifest. `from <R1 module> import _v1` escaped the rule against reaching an owner through another R1 module. The verifier's exemption admitted a dynamic import and an owner call inside `verify_environment`. |
| S4B-3 | P1 | **The trace's immediate-caller rule.** An owner called from R1 through an intervening Python frame, such as a `functools.singledispatch` wrapper, was not recorded. |
| S4B-4 | P1 | **The public census is unpinned.** `run_census` under an ambient precision of 6 gave another ETF window and census digest, with every owner call unpinned. |
| S4B-5 | P2 | **The RECORD digest hashes normalised text** (`read_text`), not the file's bytes. |
| S4B-6 | P2 | **The pin's ordering** is enforced only against the two owners holding a context. An owner imported first, with the default changed, still pinned. |

**The fixes, as distinct commits:**
- **A launch for the corpus process (S4B-1, S4B-6).** A standard-library-only launcher pins
  the Decimal default before any first-party import. `verify_environment` then requires that
  process, and holds every loaded module to a bound file:
  - the closure and R1;
  - the standard library's own tree;
  - a bound distribution's verified files;
  - the bound startup hooks.

  The `decimal` module's names must be the C implementation's own, and the interpreter flags
  that change semantics are bound.
- **Scan rules without an exemption (S4B-2):**
  - no aliased or from-imported dynamic-import machinery;
  - each dynamic site frozen by its exact call;
  - an R1 module may not re-export an owner module.
- **The trace attributes a call to the nearest first-party frame (S4B-3).**
- **Every public R1 callable is pinned (S4B-4),** the verifier and the launcher aside, with a
  fast path inside an enclosing pin.
- **RECORD digests over the file's bytes (S4B-5).**

### POSTP1-001V2R1 stage 4b review fixes (2026-12-28)

The fixes are at `a6ebcb7`, one commit for the six findings. They replace these parts of
the implementation record:
- the verifier's exemption from the dynamic-code rules;
- the prefix rule for pinned entry points;
- `pin_decimal_default`.

| ID | Fix |
| --- | --- |
| S4B-1 | **The corpus process is launched, and every module it loads is held to a bound file.** `verify_environment` runs only in the process `prospective_r1_launch.py` starts. It takes a census of every loaded module (`check_process`). Each must be one of: <ul><li>a closure or R1 module;</li><li>a standard-library name, loaded only from the interpreter's own tree;</li><li>another file of that tree;</li><li>one of a bound distribution's verified files;</li><li>a bound startup hook.</li></ul> A file-less entry must be built in, frozen, a namespace package, a standard-library alias that is no module, or a bound Cython extension's runtime module. Every name of the `decimal` module must be the C implementation's own. The interpreter's `optimize` and `int_max_str_digits` flags are bound. A shadowed `decimal.py`, a substituted startup finder and `-O` each refuse. |
| S4B-2 | **The import machinery is used only at frozen sites, expression for expression, in every R1 module, the verifier and the launcher included.** <ul><li>The table is `DYNAMIC_SITES`: each use of `importlib`, `vars` and the like, and of every `sys` attribute outside a short plain allowlist (`sys.modules`, `sys.path` and `sys._getframe` among them), by module and function.</li><li>These refuse: an aliased or from-imported machinery module, a machinery module the sites never name, `__builtins__`, and a machinery or R1 module used other than by attribute.</li><li>Re-exporting an owner or R1 module from another R1 module refuses.</li><li>A closure module importing by name refuses in any form: `builtins`, `imp`, `importlib`, `pkgutil`, `runpy` or `zipimport`, or calling `__import__`, `compile`, `eval` or `exec`.</li><li>The process census refuses any first-party module outside the closure and R1.</li></ul> |
| S4B-3 | **A call is R1's when the nearest first-party frame above it is R1's,** whatever standard-library or third-party frames lie between. An owner reached through `functools.singledispatch` is recorded, and refused when outside the inventory. |
| S4B-4 | **Every public R1 callable is pinned: 192 of them.** The rule covers each module-level function and each class method that does not start with an underscore, with `__init__`, `__post_init__` and `__call__`. Properties are left out, and so are the verifier and the launcher. <ul><li>`verify_environment` checks every one (`check_pins`).</li><li>A nested pinned call runs straight on its enclosing scope's context, which must still hold the frozen settings when the scope exits.</li><li>A generator cannot be pinned.</li><li>`DriftRefused` derives from `BaseException`, so no owner's or adapter's `except Exception` can turn it into a typed result.</li><li>The direct census under an ambient precision of 6 reproduces exactly, every owner call pinned.</li></ul> |
| S4B-5 | **Each RECORD digest is over its file's bytes.** The frozen digests are re-taken. A synthetic RECORD with CRLF line endings changes the digest though its text reads the same. |
| S4B-6 | **The launcher pins before any first-party import, and records it.** It imports only the standard library until it has pinned. It refuses when any first-party module is already loaded, an owner holding no context included. `verify_environment` requires its record and its frozen parameters, which a test holds equal to the verifier's. |

**A consequence of S4B-4:** R1 calls some of its public functions at import, such as the
reference module's synthetic registry, so those calls are pinned too. An unlaunched process
whose default changed therefore cannot import R1:
- the import refuses, `DECIMAL_DEFAULT_CONTEXT_CHANGED`;
- if the default was restored after the context-holding owners were imported, it refuses
  `DECIMAL_OWNER_CONTEXT_CHANGED`.

**Tests:** `test_prospective_r1_stage4b.py`, now 89 with parameters, up from 63. Each finding
has its probe:
- S4B-1: the shadowed `decimal.py` (identical in every name), the substituted finder, `-O`,
  a patched `decimal` name, and the census on synthetic modules;
- S4B-2: the aliased forms, a frame or namespace read through `sys`, the re-export, an
  extra use inside a frozen site, and the closure forms;
- S4B-3: `singledispatch`;
- S4B-4: the direct census, an unpinned callable, a generator, a refusal through
  `except Exception`, an in-scope change, and the nested path;
- S4B-5: the bytes digests and CRLF;
- S4B-6: a late pin, the standard library before the pin, and verification outside the
  launch.

The two EPIC Y guard lists name the launcher.

**R1 regression:** 595 passed across stages 1-4b, the two EPIC Y guards and the
coverage module.

**Residual risks, added:**
- **Code run before the launcher.** A wrapper that runs code before handing the process to
  the launcher is still a launch, provided it imports nothing first-party. Only standard-library
  state can precede the pin. The tests use this to perturb the default first.
- **The fast path trusts an enclosing scope's own context object.** A change to it inside the
  scope is refused when that scope exits, not when the change happens.

### POSTP1-001V2R1 stage 4b re-review 1 (2026-12-28): FAIL

In the same session, at `0a1be3d`, recording the fixes `a6ebcb7`. The 376 tests of stages
1-4b and the guards passed. Five of the new controls failed against the implementation before
the fixes, each for its intended reason. These findings are fixed:
- **S4B-3,** the trace;
- **S4B-5,** the RECORD bytes;
- **S4B-6,** the pin's ordering.

S4B-1, S4B-2 and S4B-4 are partly fixed. Three findings, all CONFIRMED, no owner questions:

| ID | Severity | Finding |
| --- | --- | --- |
| S4B-R1-1 | P1 | **A replaced context survives the scope's exit check.** The exit check reads the settings of the context object it entered, not whether that object is still current. An input source calling `decimal.setcontext` inside the chronology changed a flow component, with five owner calls unpinned and no refusal. The nested fast path compares six fields but not the traps. |
| S4B-R1-2 | P1 | **The Cython-runtime exception trusts a name.** A scratch module named `_cython_1_2_3`, with its `__file__` cleared but its spec's origin still its source, was admitted under an identical manifest. A wrapper had imported it before handing the process to the launcher. |
| S4B-R1-3 | P1 | **Reference forms the scans still admit.** `__import__` taken as a value and called through an alias passed both scans, in an R1 module and in a closure module. An owner reached through an R1 function's `__globals__` passed too. |

### POSTP1-001V2R1 stage 4b re-review 1 fixes (2026-12-28)

The fixes are at `afeba6e`, one commit for the three findings.

| ID | Fix |
| --- | --- |
| S4B-R1-1 | **The pin holds its own context object, and nothing in R1 or the closure writes one.** <ul><li>A pin's exit requires the current context to be the very context it entered, with every frozen setting and trap.</li><li>A nested pinned call requires the same, or refuses, rather than running on whatever context it finds.</li><li>Statically, every Decimal context write in R1 is a frozen site: `setcontext`, `localcontext`, a field written, a trap or flag written, or the flags or traps cleared. Only the launcher's pin and the verifier's scope hold such sites.</li><li>A closure module calling `setcontext`, writing a context's field or traps, or clearing them refuses.</li><li>An input source replacing the context inside the chronology now refuses, and so does a nested call under a changed trap.</li></ul> |
| S4B-R1-2 | **A module is judged by where it came from, not by its name, and a launch is the launcher itself.** <ul><li>The census reads a module's `__file__` and its spec's origin, which must agree; a module whose file is cleared is judged by its origin.</li><li>A file-less entry is admitted only when it is: a built-in with the built-in loader; a frozen module with the frozen loader; a namespace package inside the interpreter's tree or a bound distribution's; a standard-library alias that is no module; or one of the bound build's exact Cython runtime modules, `cython_runtime` and `_cython_3_2_9`, without a spec, loader or file.</li><li>`check_launch` requires `sys.orig_argv` to run the launcher file itself as the script, with `verify`. A `-c`, `-m` or `-i` command, or a wrapper handing the process to the launcher, is refused, so no unbound code runs before the pin.</li></ul> |
| S4B-R1-3 | **Every dynamic resolution in R1 is a frozen site, and no dynamic builtin may be taken as a value.** <ul><li>These become sites: each call of `__import__`, `eval`, `exec`, `compile`, `globals`, `locals` or `vars`; each `getattr`, `hasattr`, `setattr` or `delattr` with a computed or reflective name; each `attrgetter` or `methodcaller`; and each reflective attribute (`__globals__`, `__dict__`, `__code__`, `__wrapped__`, frames, and the like).</li><li>Taking such a builtin as a value refuses, and so does from-importing a context writer or an attribute getter.</li><li>Outside the verifier and the launcher, R1's sites are its attribute reads by field name on its own records, and the chronology's isolated read of an object's own state (Q45).</li><li>Each R1 module's imports from outside the package are frozen (`R1_IMPORTS`), so a new standard-library or third-party import refuses. The reflective modules (`gc`, `inspect`, `types`, `pickle`, `marshal`, `ctypes`, and the import machinery) are machinery: an import beyond those frozen, a from-import beyond a short plain allowlist, or a use beyond it is refused or a frozen site. The chronology's two `gc.get_referents` reads (Q45) are sites.</li><li>A closure module reaching `__import__`, `eval`, `exec` or `compile` in any form, an alias included, refuses.</li></ul> |

**Tests:** `test_prospective_r1_stage4b.py`, now 111 with parameters, up from 89:
- the replaced and changed contexts;
- the census cases (a cleared file, an unknown or spec-holding Cython name, a Python-made
  built-in name, a disagreeing origin);
- a wrapper and a disguised module refused as launches, and the accepted interpreter
  options;
- the alias, globals, computed-getattr, wrapped-function and context-write forms, in R1 and
  in the closure;
- a new import, a reflective module, a function made from code, and a new use of a
  reflective module already imported.

**R1 regression:** 617 passed across stages 1-4b, the two EPIC Y guards and the
coverage module.

**The boundary, for the review.** R1's own code is anchored by its hash at the freeze and
reviewed exactly. The scans enumerate every form by which it can reach code or state
dynamically, each frozen by site. What a frozen site resolves at run time is the trace's to
verify:
- a computed attribute name on R1's own records;
- the verifier's inspection of what is loaded.

The process census holds every loaded module to a bound file.

**Residual risks, added:**
- **A transient context change restored before control returns to R1.** A caller-supplied
  input source could do this between two pins. No bound module writes a context, so in the
  launched corpus process only bound code runs, and none does.
- **Modules loaded after `verify_environment`.** Stage 5 runs the census again after
  construction and after replay.

### POSTP1-001V2R1 stage 4b re-review 2 (2026-12-28): FAIL

In the same session, at `21fc883`, recording the fixes `afeba6e`. Every re-review 1 probe now
refuses:
- the replaced context and the nested trap;
- the source-backed Cython module;
- the `__import__` aliases;
- the `__globals__` route.

The 398 tests of stages 1-4b and the guards passed together. Four findings, all CONFIRMED, no
owner questions:

| ID | Severity | Finding |
| --- | --- | --- |
| S4B-R2-1 | P1 | **Unbound startup code can run under an accepted manifest.** A `-W` option naming a scratch warning category, and a startup finder shadowed through `PYTHONPATH`, each ran a scratch module that then failed to import. Python's cleanup removed it from `sys.modules`, so the census never saw it, and verification passed with an identical manifest. |
| S4B-R2-2 | P1 | **Import machinery reached through attributes.** An R1 module reached `importlib` through another R1 module (`D.importlib.import_module`), and a closure module through `sys.modules["importlib"]`. Neither scan recorded either. |
| S4B-R2-3 | P1 | **Context writes by setter.** `setattr(getcontext(), "prec", 6)`, in R1 and in a closure module, and an aliased `setcontext` from-import in a closure module, passed the scans. |
| S4B-R2-4 | P3 | **A test depends on an earlier fixture.** Run alone, the replaced-context test built the market's bars under the replaced context and failed on `InvalidOperation` before reaching the intended refusal. |

### POSTP1-001V2R1 stage 4b re-review 2 fixes (2026-12-28)

The fixes are at `7384453`, one commit for the four findings. They add a dynamic control,
the import guard, so that the import class no longer rests on the static scans alone.

| ID | Fix |
| --- | --- |
| S4B-R2-1 | **The launch is exactly `python -I [-B] <launcher> verify`.** `check_launch` requires that command line (`sys.orig_argv`) and isolated mode (`sys.flags.isolated`). Isolated mode ignores every `PYTHON*` variable and the script's own directory, so neither `PYTHONPATH` nor `PYTHONWARNINGS` can bring code in. Every other option is refused, `-W` and `-X` among them, since either can import a module before the launcher runs. Before the launcher, only the interpreter's tree and the bound startup hooks can run, and the runtime manifest now binds that no `sitecustomize` or `usercustomize` file exists. The shadowed `decimal.py` and the shadowed finder never run in the isolated launch, and a non-isolated launch refuses. |
| S4B-R2-2 | **An import guard admits each import from a bound file before it runs.** Right after its pin, and once it has imported the verifier, the launcher puts `BoundImportGuard` first on `sys.meta_path`. Every later import passes through it: a statement, `importlib`, `__import__`, a pickle's class lookup, a failed import. It finds the module's spec with the finders behind it and admits it only from a bound file: <ul><li>a closure or R1 module from its own source;</li><li>a standard-library name from the interpreter's tree;</li><li>a bound distribution's verified file or a bound startup hook;</li><li>a built-in, frozen or bound namespace module.</li></ul> Anything else refuses before its code is executed. `verify_environment` requires the guard to be first. Before the guard, only the package roots' own imports have run, and they are the static closure. The scans are tightened too: <ul><li>an R1 module may not reach, through another R1 module, any module that module imports;</li><li>an attribute named for a machinery module refuses;</li><li>a closure module may not import `sys`, nor reach `modules`, `meta_path`, `importlib`, `import_module`, `sys` or `builtins` as an attribute or by a constant name.</li></ul> |
| S4B-R2-3 | **Setters are writes.** In R1, every `setattr` or `delattr`, every `__setattr__` or `__delattr__`, and every `__init__` called on an existing object, `super()` aside, is a frozen site. R1's sites are its frozen records setting their own fields. In the closure: <ul><li>a setter naming a context field refuses;</li><li>so does a `setcontext` import under any name.</li></ul> |
| S4B-R2-4 | **The replaced-context test builds its bars first,** then replaces the context, so it reaches the intended refusal when run alone. |

**Tests:** `test_prospective_r1_stage4b.py`, now 122 with parameters, up from 111:
- the isolated launch with the shadowed `decimal.py` and finder, neither ever running, and
  the same shadows refused without isolation;
- `-O` and `-W` refused as launches, and the accepted command lines;
- the guard's admissions and refusals: a closure module, a first-party module outside it, a
  test module, an unbound distribution, a shadowed standard-library name, a scratch module;
- the machinery reached through another R1 module, the module another R1 module imports,
  `setattr`, `object.__setattr__` and re-initialisation, in R1;
- `os.sys.modules`, `import sys`, a constant `import_module`, `setattr` of a context field
  and an aliased `setcontext`, in the closure;
- the replaced-context test, alone.

**R1 regression:** across stages 1-4b, the two EPIC Y guards and the coverage module, 627
passed and 1 failed.
- **The failure was in the test,** not in production code. The new guard test wrote a probe
  file into a directory the path finder had already listed in the same second, so the finder
  could not see it.
- **The fix:** both probe files are written before the first lookup.
- **Re-run:** the stage-4b module, 122 passed, and the guard and scan tests three times more.
- **Still due:** a full suite at the closure.

**The boundary, restated for the review.** Four layers carry the guarantees:
1. **Every bound file is bound by its digest.** A changed owner refuses as drift before any
   scan matters. R1's own code is anchored by its hash at the freeze and reviewed exactly.
2. **Dynamic enforcement in the launched process:**
   - the isolated launch;
   - the pin;
   - the import guard, which admits provenance before execution;
   - the census of every loaded module;
   - the pin checks at every pinned call and exit;
   - the trace, which holds the acceptance demonstration's owner calls to the inventory.
3. **The static scans.** They enumerate the bound tree completely: the inventory, the
   closure, R1's frozen imports, and R1's 34 frozen sites. They refuse the forms listed
   above, as rules for any change to R1 or an owner.
4. **What no static scan can decide:** what a computed attribute name resolves to at run
   time. In R1 each such use is a frozen site, its runtime resolution left to the trace. In
   the certified owners such uses are part of the certified tree, held by its digests.

The import guard makes the closure's completeness a dynamic fact: after the pin, no
first-party module outside the closure can load by any route.

**Residual risks, added:**
- **The window before the guard.** It holds only the package roots' imports, which are the
  static closure and are verified by the census.
- **Code inside the interpreter's tree or a bound distribution** is bound by digest, not
  scanned.
- **The guard fails closed.** A bound library's optional import of a package that is
  installed but unbound, such as `pytest` or `coverage`, refuses the run rather than raising
  `ImportError`. Binding that package is a reviewed update of the frozen runtime.

### POSTP1-001V2R1 stage 4b re-review 3 (2026-12-28): stopped, then fixes

**The run.** Re-review 3 started in the same session at `e8f58a9`, recording the fixes
`7384453`. Its first attempt stopped at once on the reviewer's usage limit. The retry ran for
about ten minutes, then the service stopped it with a content flag, before any report. Its log
shows two probes it had reached; neither was yet a verdict, and both are fixed here:
- **S4B-R3-1, the guard's method replaced.** In a scratch copy, an R1 module assigning
  `D._GUARD.find_spec` was accepted by the scan. The guard would then stay first on the meta
  path while admitting nothing.
- **S4B-R3-2, the startup hooks' environment.** The bound coverage startup hook reads
  `COVERAGE_PROCESS_START` and `COVERAGE_PROCESS_CONFIG` through `os.getenv`, which isolated
  mode does not hide. Either variable starts the unbound `coverage` package before the
  launcher.

**The fixes, at `3e0660e`:**
- **S4B-R3-1, writes into another module's state.** An R1 module writing an attribute or an
  item reached through another module refuses, at any depth: an owner, R1, standard-library or
  third-party module. Only the machinery modules' own writes are allowed, as frozen sites. The
  guard is now a frozen, slotted dataclass, so its method and its bound set cannot change on
  the instance. `check_guard` requires all of the following, at the launch and again at the
  end of `verify_environment`:
  - the verifier's own guard first on the meta path;
  - its exact class;
  - the method the verifier defined;
  - the bound set just verified.
- **S4B-R3-2, the hooks' environment.** The launch refuses when any variable a bound startup
  hook reads is set (`STARTUP_HOOK_ENVIRONMENT`), even an empty one. The census would also
  refuse `coverage` once it is loaded.

**Tests:** `test_prospective_r1_stage4b.py`, now 129 with parameters, up from 122:
- the five forms of writing into another module's state;
- the frozen guard, and `check_guard` against a replaced class method and another bound set;
- each hook variable refused as a launch.

**R1 regression:** 635 passed across stages 1-4b, the two EPIC Y guards and the
coverage module.

**The review continues in a new session,** since a flagged session is flagged on every resume.
It gets a self-contained prompt.

### POSTP1-001V2R1 stage 4b new-session review (2026-12-28): FAIL

This was a new Codex session (`01a2bc7e`), with a self-contained prompt, at `8eab992`. It
reproduced the verifier's inventory exactly:
- 238 owner references in 49 modules;
- 113 closure modules;
- 117 bound files;
- the six drift entries;
- 36 frozen sites.

The isolated launch reproduced byte-identical manifests from two working directories. All 413
stage tests and the three guards passed. Each mutation control refused, naming its file. Eight
findings, all CONFIRMED, and one owner question:

| ID | Severity | Finding |
| --- | --- | --- |
| N1 | P1 | **Pin checks skipped on some paths.** A scope's exit checks are skipped when its body raises. A nested pinned call checks neither the default nor the owner-local contexts, and does no exit check. A nested call returned with precision 9, and another ran under a default of precision 9. |
| N2 | P1 | **Admission precedes the frozen comparison.** The guard is built from the runtime as found, and only later compared with the frozen runtime, after R1's imports have run. `check_launch` checks the guard without its bound set or root. The coverage startup hook can start `coverage` before the launcher's refusal of its environment. |
| N3 | P2 | **`drift_contract` calls an owner unpinned.** It reaches source integrity's `digest` without a pin; traced under precision 6, the call was unpinned. |
| N4 | P2 | **Material constants and effective defaults are not extracted.** DR6 asks for the material constants, extracted mechanically with runtime values, and RR7 for effective defaults. Only file digests bind them. The contract also omits `R1_IMPORTS` and the hook-environment table. |
| N5 | P2 | **The static Decimal-write rule leaves out writes to `flags`,** in the closure. The pin rule misses asynchronous class methods. |
| N6 | P2 | **A genuine namespace package is refused.** At discovery its spec's loader is `None`, and the guard expects a `NamespaceLoader`. |
| N7 | P2 | **An early refusal escapes the launcher's handler.** `install_import_guard` runs outside the `try` block, so a runtime refusal there gives no JSON line and no exit code 2. |
| N8 | P3 | **Some tests do not isolate their defect.** These are: <ul><li>the R1 Decimal-write probes, which a changed import set refuses first;</li><li>the disguised Cython case, under an unknown name;</li><li>the version case, which changes only the RECORD digest;</li><li>the guard, which is tested only directly, never through an import in a launched process.</li></ul> |

**Owner question (N4):** does R2-7's source-digest inventory supersede DR6's and RR7's
extracted constants and effective defaults, or are they still required?

### POSTP1-001V2R1 stage 4b owner ruling Q54 (2026-12-28)

**Q54 — the material constants and effective defaults are bound by value as well as by
digest.** The owner chose the recommended option, for N4. R2-7's file digests do not retire
DR6's and RR7's extracted table. R1 mechanically extracts, for each closure module, its
module-level values and its functions' effective defaults, taken as the runtime values after
import. It freezes a digest per module and verifies it in the launched corpus process, so a
value changed in memory, and not on disk, refuses.

### POSTP1-001V2R1 stage 4b new-session review fixes (2026-12-28)

The fixes are at `adfdb97`, one commit for N1-N8, under ruling Q54.

| ID | Fix |
| --- | --- |
| N1 | **Every pin boundary is checked.** A scope's exit checks run in its `finally`, so they hold when the body raises, and a drift refusal supersedes the exception. A nested pinned call checks, at entry and at every exit, its enclosing scope's own context, frozen with its traps, and the default and owner-local contexts. |
| N2 | **The launch runs no startup code, and admission follows the frozen comparison.** <ul><li>The launch is `python -I -S [-B] <launcher> verify`: `-S` runs no site module, so no `.pth` hook, coverage's included, and no customizer runs before the launcher. The launcher adds the venv's site-packages itself, after its pin, and the venv is found from the interpreter's own path.</li><li>`install_import_guard` first requires the launch command, then compares the runtime with the frozen one, then installs. So admission rests on the frozen runtime, and the guard can only be installed in the launched process.</li><li>`check_guard` also checks the guard's tree root.</li></ul> |
| N3 | **The verifier's contract runs pinned.** It is the verifier's one owner invocation, `_sealed` through source integrity's `digest`. Traced under an ambient precision of 6, every owner call is pinned and the contract is unchanged. |
| N4 | **Q54: values are bound by value.** <ul><li>For each of the 113 closure modules, R1 extracts in a typed canonical form every module-level name the module defines, other than modules, as its runtime value after import. It adds every function's effective defaults, and its classes' method defaults and dataclass field defaults.</li><li>The canonical form is exact for numbers, text, dates, `Decimal`, enums, containers, dataclass instances, arrays and patterns. A path is taken relative to the tree, and anything else by its type.</li><li>A digest per module is frozen (`VALUES_SHA256`) and verified in the launched process, after the file digests and before any owner runs. It is identical across hash seeds and from another copy of the tree.</li><li>The contract now also seals `VALUES_SHA256`, `R1_IMPORTS`, the hook environment and the Cython runtime names.</li></ul> |
| N5 | **The closure's Decimal-write rule includes `flags`,** and the pin rule refuses an asynchronous method in an R1 class. |
| N6 | **A namespace spec at discovery,** with no loader yet, is judged by its locations. |
| N7 | **The guard's installation is inside the launcher's refusal handler,** so a runtime refusal there is a JSON refusal with exit code 2. |
| N8 | **Each test isolates its defect.** <ul><li>The R1 context-write probes go into the verifier, which already imports `decimal`.</li><li>The disguised Cython module uses a known name.</li><li>The version, RECORD and file-count cases are separate.</li><li>A launched copy whose R1 module imports a first-party module outside the closure is refused by the installed guard before that module runs.</li></ul> |

**Tests:** `test_prospective_r1_stage4b.py`, now 143 with parameters, up from 129:
- the exceptional exit and the nested entry and exit;
- the contract traced;
- the `-I -S` launch, whose coverage hook never runs (with site, the control shows it does);
- the guard refused at installation outside the launch, its root, and a namespace at
  discovery;
- the installation refusal as JSON;
- the installed guard refusing an import in a launched copy;
- the values: bound in the launch, a changed in-memory constant and a changed effective
  default refused, and the canonical form;
- the contract's tables;
- the context writes in the verifier;
- an asynchronous method;
- the separate runtime cases.

**R1 regression:** 649 passed across stages 1-4b, the two EPIC Y guards and the
coverage module.

### POSTP1-001V2R1 stage 4b new-session re-review 1 (2026-12-28): FAIL, then fixes

In the same session (`01a2bc7e`), at `f2fad26`, recording the fixes `adfdb97`.
- **Reproduced:** the 113 value digests, across trees and hash states. The `-I -S` launch
  passed, with no site module and no hook.
- **Passed:** 165 focused tests and the three guards, with each mutation control refusing at
  the file digests.
- **Fixed:** N1, N3, N5, N6 and N7. N2 and N4 are partly fixed.
- **Five findings,** all CONFIRMED, no owner questions:

| ID | Severity | Finding |
| --- | --- | --- |
| NR1-1 | P1 | **SQLAlchemy tables are bound by type alone.** A funding column's scale changed in memory from 18 to 6 changed admission, with the value digests unchanged. |
| NR1-2 | P2 | **The Decimal form follows the ambient context.** `str` of a Decimal depends on `capitals`, so 15 unchanged digests differed under another `capitals`. A bytes and a text pattern can collide, and a deep value collapses into one marker. |
| NR1-3 | P2 | **Values are checked after an owner runs.** R1's import builds the reference registry, which reaches source integrity's `digest` before the values are checked. The package roots load NumPy, SciPy, SQLAlchemy and alembic before the frozen comparison. |
| NR1-4 | P3 | **The pin census omits the verifier's pinned contract.** |
| NR1-5 | P3 | **Two tests do not isolate their timing.** The nested-exit test leaves the change for the outer exit to find. The installation test refuses on the launch first. |

**The fixes, at `5d941b1`:**

| ID | Fix |
| --- | --- |
| NR1-1 | **Material objects get material forms.** <ul><li>A SQLAlchemy table is bound by its name and schema, its comment, and each column's name, type with precision, scale, length and time zone, nullability, key, defaults and foreign keys. Its constraints, with their SQL text, and its indexes are bound too.</li><li>Metadata is bound by its schema, naming convention and tables, and columns and types by their definitions.</li><li>A subclass of `str`, `int`, `float` or `bytes`, such as SQLAlchemy's `quoted_name`, is bound by its type and its plain value.</li><li>So are Decimal contexts, dtypes, references to functions and classes, typing constructs, and first-party objects by their state.</li><li>A column's scale changed in memory now refuses, naming `btc_predictor.db.raw`.</li></ul> |
| NR1-2 | **The form is independent of the context and exact by kind.** A Decimal is bound by its tuple of sign, digits and exponent. A pattern by its kind, text or bytes. A value nested beyond the limit refuses rather than collapsing. |
| NR1-3 | **Bound files are verified before they run, and the values before R1 does.** <ul><li>The launcher loads the verifier, which imports only the standard library, by its own file and under its own name. It then installs the guard, after the launch and frozen-runtime checks, before any package root or third-party module is imported.</li><li>`verify_environment` checks the inventory, the closure and every bound file's digest first, before any of that code runs. Then it imports the closure, checks its values, and only then imports R1, whose import-time calls invoke owners.</li><li>The launch path puts the interpreter's entries first, so a file in the tree cannot stand for a standard-library module.</li></ul> |
| NR1-4 | **The pin census names the verifier's contract.** |
| NR1-5 | **The tests isolate their timing.** <ul><li>The nested-exit test restores the context in the outer body, so only the inner exit check can refuse.</li><li>A launched copy with a mismatched runtime refuses before the package's root runs; a marker shows it.</li><li>A launched copy with a changed frozen value refuses before any R1 module is imported.</li><li>A third-party name at the tree's root is refused by the installed guard before it runs.</li></ul> |

**Found while fixing: bytecode caches.** Python accepts a cached `.pyc` when the time and size
recorded in it match the source, and `-B` stops writing caches but not reading them. A table
rewritten within the same second, at the same size, loaded its old compiled form. Now:
- the launcher points `sys.pycache_prefix` at a directory that cannot exist, before it loads
  the verifier, so every module imported after it compiles from its bound source;
- `check_launch` requires this;
- in the test, a stale cache whose time and size match its source is loaded by an ordinary
  import, and the launch, compiling from the source, binds.

**Tests:** `test_prospective_r1_stage4b.py`, now 146 with parameters, up from 143.

**R1 regression:** 652 passed across stages 1-4b, the two EPIC Y guards and the
coverage module.

**Residual risks, revised:**
- **Before the launcher's first line,** only the interpreter's own modules run: no site
  module and no hook. They may read the interpreter's own bytecode caches, which the
  standard-library tree digest leaves out.

### POSTP1-001V2R1 stage 4b new-session re-review 2 (2026-12-28): FAIL

In the same session, at `7fd9aac`, recording the fixes `5d941b1`. The verdicts on the earlier
findings:
- **Fixed:** NR1-2..NR1-5; NR1-1 partly fixed.
- **Holding:** the launch order. The verifier loads without the package roots, the frozen
  runtime is compared before the guard, the closure's digests come before its import, and the
  values before R1's. The registry's owner call follows the values check and is pinned.
- **Reproduced:** the 113 value digests, across trees and hash states, with byte-identical
  manifests.
- **Passed:** 168 focused tests and the guards.

Four findings, all CONFIRMED, and one boundary question:

| ID | Severity | Finding |
| --- | --- | --- |
| NR2-1 | P1 | **A table's name is incompletely bound.** The form records `fullname`, which SQLAlchemy keeps when `name` changes in memory. R1's admission uses the current name, so a renamed table changed an admission under identical digests. |
| NR2-2 | P1 | **Module-level callables are bound by type alone.** `quant.arrays` holds `math.fsum`; another built-in in its place changed a result from 5.0 to 6.0 under identical digests. |
| NR2-3 | P2 | **The bootstrap runs before it is verified.** The verifier runs before its file's digest is taken, and standard-library modules run before the tree digest is compared. The launcher imports four standard-library modules before it turns off bytecode caches, reading 28 existing cache files. |
| NR2-4 | P3 | **The pattern test does not isolate the collision.** Its text and bytes patterns carry different flags, which the earlier form already distinguished. |

**Boundary question (NR2-3):** are the verifier's initialisation and the runtime measurement
trusted bootstrap code, or must the pre-execution digest requirement extend to them?

### POSTP1-001V2R1 stage 4b owner ruling Q55 (2026-12-28)

**Q55 — the trusted bootstrap is named.** The owner chose the recommended option, for NR2-3.
The bootstrap is everything that must run before the verifier can check it:
- the interpreter, and the standard-library modules it loads at startup;
- the standard-library modules the launcher and the verifier import before the runtime
  comparison;
- the launcher;
- the verifier.

Each is bound: the interpreter and its standard library by the runtime manifest, the launcher
and the verifier by R1's hash at the freeze. Each is checked after it runs and before any
evidence exists, and a mismatch refuses the run. The record names exactly this set as the
bootstrap boundary. The launcher turns off bytecode caches as its very first statement, so only
the interpreter's own startup can read a cache.

### POSTP1-001V2R1 stage 4b new-session re-review 2 fixes (2026-12-28)

The fixes are at `3413e62`, one commit for NR2-1..NR2-4, under ruling Q55.

| ID | Fix |
| --- | --- |
| NR2-1 | **A table is bound by its current name, schema and key as well as its fullname,** and each column by its key as well as its name. A table renamed in memory, its fullname kept, now refuses, naming `btc_predictor.db.raw`. |
| NR2-2 | **Every reference is bound by identity.** There are about 775 imported functions and 756 imported classes, plus built-ins, ufuncs, array-function dispatchers and bound methods. Each is bound: <ul><li>a Python function by its qualified name, its first line and its compiled code's digest;</li><li>a class by its name;</li><li>any other callable by its qualified name.</li></ul> A function defined in the module keeps its effective defaults and adds its identity. SQLAlchemy objects are matched by their exact class, since some answer any attribute. Replacing `quant.arrays`'s `fsum` with `math.prod` refuses, and so does an imported function replaced by another of the same name. |
| NR2-3 | **The bootstrap is named (Q55).** `BOOTSTRAP_RULE`, sealed in the contract, names exactly what must run before the verifier can check it: <ul><li>the interpreter and its startup standard library;</li><li>the standard-library modules the launcher and the verifier import before the runtime comparison;</li><li>the launcher;</li><li>the verifier.</li></ul> Each is bound, and checked before any evidence exists. The launcher turns off bytecode caches as its first statement, before its other imports, so only the interpreter's own startup can read a cache. |
| NR2-4 | **The pattern test isolates the collision:** its text and bytes patterns carry equal flags, so only their kind tells them apart. |

**Tests:** `test_prospective_r1_stage4b.py`, now 148 with parameters, up from 146:
- the renamed table;
- the replaced built-in and the replaced function;
- the launcher's first statements;
- the bootstrap rule in the contract;
- equal-flag patterns.

**Found by the regression: the launcher's first statement leaked.** The EPIC Y guards import
every module on their post-freeze list, the launcher among them. Importing it ran its
no-bytecode statement and set the pytest process's bytecode prefix, so the runner's
stale-bytecode test, run later, could not compile. Two fixes:
- **The launcher:** its no-bytecode statement now runs only when it is the main script, the one
  case it exists for. Imported elsewhere, it changes nothing, and a test holds that.
- **The stage-4b test:** it reads the launcher's constants from its source.

**R1 regression,** after both fixes: 654 passed across stages 1-4b, the two EPIC Y
guards and the coverage module.

**Residual risk, restated:**
- **The trusted bootstrap (Q55)** runs before it is verified. That covers the interpreter's
  startup, which may read the interpreter's own bytecode caches, the launcher, the verifier
  and their early standard-library imports. Each is verified before any evidence exists.

### POSTP1-001V2R1 stage 4b new-session re-review 3 (2026-12-28): FAIL

In the same session, at `b7316d1`, recording the fixes `3413e62`.
- **Fixed:** NR2-1, NR2-3 (under Q55) and NR2-4; NR2-2 partly fixed.
- **The bootstrap passes Q55.** Before the guard there were only standard-library modules and
  the verifier; the cache audit found every read under the disabled prefix; the launch order
  holds.
- **Passed:** 170 focused tests and the four EPIC Y checks, the runner's stale-bytecode test
  after its guard included.
- **Three findings,** all CONFIRMED, no owner questions:

| ID | Severity | Finding |
| --- | --- | --- |
| NR3-1 | P1 | **The code digest omits the code's constants.** It hashes `co_code`, and Python keeps literals in `co_consts`. A changed comparison constant in `decision_greater_equal` turned an equality from accepted to refused under identical digests. |
| NR3-2 | P1 | **Material references are still opaque.** NumPy ufuncs (`ndtr`, `expit`) have no `__qualname__`, and SQLAlchemy's `func` generator is matched by no form, so both are bound by type alone. Replacing `ndtr` with `expit` changed a normal-CDF score, and a changed `func` changed a generic-series query, each under identical digests. |
| NR3-3 | P3 | **The reference test changes the first line,** so it never isolates the code digest. |

### POSTP1-001V2R1 stage 4b new-session re-review 3 fixes (2026-12-28)

The fixes are at `ea5f9ec`, one commit for NR3-1..NR3-3. The value binding now fails
closed: no value is bound by its type alone.

| ID | Fix |
| --- | --- |
| NR3-1 | **A Python function is bound by its whole code.** That covers: <ul><li>its bytecode, its constants, recursing into nested code, its names, variables, free and cell variables;</li><li>its argument counts, flags, qualified name and first line;</li><li>its defaults and its closure's cells.</li></ul> This holds for every function and method the closure defines or imports. A reference met again on its own path is bound as a cycle by its name. A changed constant, with the same name, first line and bytecode, now refuses. |
| NR3-2 | **Every material reference has a form, and nothing is bound by type.** <ul><li>A ufunc by its name, arity and loop signatures. A wrapper, an array-function dispatcher among them, by what it wraps. A `partial` by its function and arguments. A bound method by its object.</li><li>SQLAlchemy's function generator by its state.</li><li>The `__future__` features and dataclass sentinels by their text or type, since neither carries state.</li><li>A value with no canonical form refuses, as does any SQLAlchemy object without a form. No value of the current closure refuses.</li></ul> Replacing `ndtr` with `expit`, or `func` with another generator, now refuses. |
| NR3-3 | **The code-constant test isolates the defect:** same name, first line and bytecode, only a constant changed. |

The value digests are identical across processes and from another copy of the tree, and take
0.15 s to compute.

**Tests:** `test_prospective_r1_stage4b.py`, now 150 with parameters, up from 148:
- the changed code constant;
- the replaced ufunc;
- the replaced function generator;
- a value with no canonical form.

**R1 regression:** 656 passed across stages 1-4b, the two EPIC Y guards and the
coverage module.

### POSTP1-001V2R1 stage 4b new-session re-review 4 (2026-12-28): FAIL

In the same session, at `0367078`, recording the fixes `ea5f9ec`.
- **Fixed:** NR3-3; NR3-1 and NR3-2 partly fixed, their original probes now refusing.
- **Holding:** the bootstrap, whose cache audit found no existing cache read. The 113 value
  digests reproduce, with byte-identical manifests.
- **Passed:** 172 focused tests and the four EPIC Y checks.
- **Four findings,** all CONFIRMED, no owner questions:

| ID | Severity | Finding |
| --- | --- | --- |
| NR4-1 | P1 | **Property getters escape the values.** The class census covers functions only. Replacing `PositionLifecycle.is_terminal` in memory turned an accepted lifecycle observation into a refusal under identical digests. |
| NR4-2 | P2 | **The code form omits the exception table** (`co_exceptiontable`). A changed table changed `as_float64_array`'s refusal from `NumericInputError` to `ValueError` under identical digests. |
| NR4-3 | P2 | **The bound-method and partial forms are incomplete.** A Python bound method has `__code__`, so its receiver was never bound: two lifecycles' `as_record` methods shared a form. A `functools.partial` was never routed to its form, so a valid one refused. |
| NR4-4 | P3 | **The sentinel exception is too wide.** Any object of the `dataclasses` module was bound by type, a stateful `Field` among them. |

### POSTP1-001V2R1 stage 4b new-session re-review 4 fixes (2026-12-28)

The fixes are at `8fb0ca7`, one commit for NR4-1..NR4-4.

| ID | Fix |
| --- | --- |
| NR4-1 | **A class is bound by every member of its namespace.** That covers its methods, static and class methods, properties (getter, setter and deleter), cached properties, slots and tuple getters. It also covers nested classes, in full, and class constants and enum members, through the fail-closed value form. Bases, metaclass and dataclass fields are bound too, each field with its default, its factory and its flags. Only the interpreter's own bookkeeping attributes are left out, each named (`_CLASS_BOOKKEEPING`). A declarative registry is bound by its metadata and the classes it maps. A replaced `PositionLifecycle.is_terminal`, or a class constant added in memory, now refuses. |
| NR4-2 | **The code form binds the exception table** (`co_exceptiontable`). Only the line table, which locates tracebacks, is left out. |
| NR4-3 | **A bound method is bound by its function and its receiver,** before the function branch, so two lifecycles' bound methods differ. A `functools.partial` is routed to its form, by its function and arguments, and no longer refuses. |
| NR4-4 | **Only the stateless dataclass singletons are sentinels:** the default-factory marker, `MISSING` and `KW_ONLY`, besides plain `object()`. A stateful `Field` refuses. |

No value of the current closure refuses. The digests are identical across processes and from
another copy of the tree, and take 0.16 s to compute.

**Tests:** `test_prospective_r1_stage4b.py`, now 152 with parameters, up from 150:
- the replaced property, and the class constant added in memory;
- the changed exception table;
- bound methods with different receivers;
- a partial;
- the sentinel and `Field` cases.

**R1 regression:** 658 passed across stages 1-4b, the two EPIC Y guards and the
coverage module.

### POSTP1-001V2R1 stage 4b new-session re-review 5 (2026-12-28): FAIL

In the same session, at `e6dd5a4`, recording the fixes `8fb0ca7`.
- **Fixed:** NR4-1..NR4-4, their probes refusing as they should.
- **Covered:** all 381 closure classes, every non-excluded member bound.
- **Holding:** the bootstrap, determinism and the mutation controls.
- **Passed:** 174 focused tests and the four EPIC Y checks.
- **Two findings,** both CONFIRMED, no owner questions:

| ID | Severity | Finding |
| --- | --- | --- |
| NR5-1 | P1 | **Excluded dataclass bookkeeping is material.** `__dataclass_fields__` was left out, and the field census keeps the fields but not the mapping's keys, which R1's ETF replay reads. A changed key under identical digests made a valid replay refuse. |
| NR5-2 | P1 | **An imported class is bound by name alone.** A distinct class with the same module and qualified name, put in place of the cost owner's imported `StrategyConfig`, left every digest unchanged, and a valid configuration was then refused as the wrong type. |

### POSTP1-001V2R1 stage 4b new-session re-review 5 fixes (2026-12-28)

The fixes are at `11ce842`, one commit for NR5-1..NR5-2.

| ID | Fix |
| --- | --- |
| NR5-1 | **Almost nothing in a class's namespace is left out.** <ul><li>Only the ABC machinery's caches are left out, since isinstance checks fill them as they run. The ABC registry of explicitly registered subclasses is bound instead.</li><li>The dataclass field mapping is bound with its keys. Each `Field` is bound by every slot, and the dataclass parameters by theirs.</li><li>The annotations, slots, match arguments, protocol members, original bases and type parameters are bound too.</li></ul> A renamed key in `EtfFlow.__dataclass_fields__` now refuses, and so does a subclass registered with an owner's ABC. |
| NR5-2 | **Every reference must be the very object its name names.** Each class and function reference carries its identity, one of three: <ul><li>`named`: the object its module and qualified name resolve to;</li><li>`local`: made inside a function, and a first-party one is then bound in full;</li><li>`unnamed`.</li></ul> All 3,992 references of the current closure are `named`. A substitute class under the cost owner's imported `StrategyConfig`, with the same module and qualified name, is `unnamed` and refuses. |

No value of the current closure refuses. The digests are identical across processes and from
another copy of the tree, and take 0.26 s to compute.

**Tests:** `test_prospective_r1_stage4b.py`, now 154 with parameters, up from 152:
- the renamed field key;
- the substitute class;
- a registered ABC subclass, in a fresh process;
- `Field` bound by its state;
- `InitVar` refused.

**R1 regression:** 660 passed across stages 1-4b, the two EPIC Y guards and the
coverage module.

### POSTP1-001V2R1 stage 4b new-session re-review 6 (2026-12-28): FAIL

In the same session, at `a3882d5`, recording the fixes `11ce842`.
- **Fixed:** NR5-1 and NR5-2.
- **Sound for the current closure:** the ABC-cache exclusion. Six non-runtime-checkable
  protocols are affected, their registries empty.
- **Passed:** 442 distinct regression cases, the full stages 1-4 and 4b modules among them.
- **Holding:** the bootstrap, the guard, the pins and the mutation controls.
- **Three findings,** all CONFIRMED, no owner questions:

| ID | Severity | Finding |
| --- | --- | --- |
| NR6-1 | P1 | **A function's global namespace escapes the binding.** The flow owner's interpretation function was replaced by one with the same code, name and defaults whose globals held another comparison function. It stayed `named`, the digests matched, and the flow interpretation changed from `MIXED_FLOW` to `STRONG_INFLOW`. |
| NR6-2 | P1 | **A dataclass instance carries no class identity.** `decision_compare`'s tolerance default was replaced by an instance of a distinct class with the same qualified name and fields. Its form, and every digest, were unchanged, and the comparison then raised `NumericInputError`. |
| NR6-3 | P3 | **The identity census in the record is inaccurate.** The serialized forms hold 7,986 `named`, 350 `local` and 213 `unnamed` markers, not 3,992 `named`. A property getter such as `PositionLifecycle.is_open` resolves as `unnamed`, since resolution stops at its property. The ufunc, wrapper, base and registry forms carry no identity marker. |

### POSTP1-001V2R1 stage 4b new-session re-review 6 fixes (2026-12-28)

The fixes are at `56f7cde`, one commit for NR6-1..NR6-3.

| ID | Fix |
| --- | --- |
| NR6-1 | **A function's globals are bound.** Each function reference carries a second marker: `home` when its globals are its own module's namespace, which that module's own digest binds, and `foreign` otherwise. A `foreign` function is bound by the value of every global its code, nested code included, reads. The reviewer's substitute, with the flow owner's interpretation code, name and defaults over another namespace, is `foreign` and refuses, and changing one global in a foreign namespace changes the form. |
| NR6-2 | **Every form that names a class carries that class's identity.** That covers dataclass instances, enum members, subclassed primitives, other first-party objects, class bases and registered ABC subclasses. A tolerance default of a distinct class under `DecisionTolerance`'s qualified name, with the same fields, is `unnamed` and refuses. |
| NR6-3 | **Resolution looks through class-member descriptors,** that is a property's getter, setter and deleter, a static or class method's function, and a cached property's function. A property getter such as `PositionLifecycle.is_open` is now `named`. The census below replaces the inaccurate one. |

**The identity census of the current closure, counted by form in the serialized values:**
- **Function references, by identity and globals:**
  - **5,058 `named`, `home`.**
  - **350 `named`, `foreign`:** dataclass `__repr__` wrappers. The `dataclasses` module makes
    them, with each class's names and its own globals.
  - **2 `named`, `foreign`:** SQLAlchemy's decorated `create_engine`.
  - **350 `local`, `home`:** the `__repr__` each of those wraps, generated inside a function.
  - **2 `local`, `home`:** the inner function of SQLAlchemy's deprecation decorator.
  - **3 `unnamed`, `home`:** numpy's `sliding_window_view` implementation, and SQLAlchemy's
    original `create_engine` (twice). Each is reached through its wrapper, and its name
    resolves to the wrapper itself.
  - Every `foreign` function is bound by the globals it reads.
- **References without code:**
  - 2,777 class references, all `named`;
  - 17 other references, all `named`;
  - 1 wrapper, `named`.
- **Instances:** 190 dataclass instances and 69 subclassed primitives, all of `named` classes.
- **No marker:** a ufunc carries no module or qualified name to resolve. It is bound by its name,
  arity and loop signatures.

No value of the current closure refuses. The digests are identical across processes and from
another copy of the tree, and take 0.27 s to compute.

**Tests:** `test_prospective_r1_stage4b.py`, now 156 with parameters, up from 154:
- the flow function over a foreign namespace, refused, and a changed foreign global changing the
  form;
- the substitute tolerance class, refused;
- resolution through a property getter, a generated method, a local function and a stray class
  under a borrowed name.

**R1 regression:** 662 passed across stages 1-4b, the two EPIC Y guards and the
coverage module.

### POSTP1-001V2R1 stage 4b new-session re-review 7 (2026-12-29): stopped, then fixes

The review ran in the same session, at `535d3fe`, recording the fixes `56f7cde`. The service
stopped it with a content flag before its report, and the session can no longer be resumed.

Its log shows what it had checked:
- **NR6-1 and NR6-2: fixed.** The flow function over another namespace refused, naming the flow
  owner. The tolerance default of another class refused too.
- **The census is accurate.** The forms held exactly the counts the record gives.
- **Holding:** two launches produced byte-identical manifests.

The log also shows one confirmed finding:

| ID | Severity | Finding |
| --- | --- | --- |
| NR7-1 | P1 | **A column type was bound by its repr.** The `funding_rates.funding_rate` column's type was replaced by an instance of another `TypeEngine` class under the same module and name, with the same precision, scale and repr. Every digest stayed unchanged, and R1's capture then refused the column as "an unknown type". |

### POSTP1-001V2R1 stage 4b new-session re-review 7 fixes (2026-12-29)

The fixes are at `a57424c`. **NR7-1** is fixed, together with the general form behind it:
any value whose form was chosen by its class's name, or by an `isinstance` test, without
binding the class itself.

| Area | Fix |
| --- | --- |
| **The exact class** | Every such form now carries its object's exact class, by qualified name and identity. The class is marked by how it resolves: <ul><li>`named`: it resolves by its name;</li><li>`interpreter`: one of the interpreter's own types, named in a frozen list;</li><li>`derived`: the type of an object a module holds, numpy's dtype metaclass and array-function dispatcher.</li></ul> This covers SQLAlchemy objects, datetimes, paths, patterns, numpy arrays, dtypes and scalars, dataclass internals, sentinels and `__future__` features. It also covers every reference: functions, classes by their metaclass, wrappers, bound builtins and ufuncs. |
| **Functions and members** | <ul><li>The function form is taken by a function's exact type only, so another object carrying a function's code does not match it.</li><li>Property, static and class method and cached-property members carry their exact class.</li><li>A slot descriptor must belong to its own class.</li><li>A metaclass is marked by its identity.</li></ul> |
| **SQLAlchemy** | <ul><li>A table is bound by its full definition. That covers every column, every constraint with its foreign-key options, every index with its expressions, its `implicit_returning`, its prefixes and its event listeners.</li><li>A column is bound by its type, every one of its defaults, `computed` and `identity`, its index, unique, doc, system and literal flags, and its listeners.</li><li>**A column type is bound by its exact class and every attribute it holds, never by its repr.**</li><li>A metadata object is bound by every table in full.</li><li>Any other SQLAlchemy object, default or dispatcher class refuses.</li></ul> |
| **Typing** | <ul><li>A typing construct is bound by its origin and its arguments, never by its repr.</li><li>A type alias is bound by its value and its type parameters, and marked by whether its module holds it.</li><li>A special form is marked by whether `typing` holds it.</li><li>A type variable is bound by its bound, constraints and variance.</li></ul> |
| **Containers** | Bound by their exact type only. A subclass refuses, a first-party one included. |
| **Modules** | An imported module is bound as the very module loaded under its name. A package's record of a loaded submodule is the import system's, whose presence follows import order, and is left out. Any other object under that name is bound. |
| **Ufuncs** | A ufunc is bound by the module that holds it under its name: numpy, or `scipy.special` for `expit` and `ndtr`. |

**Census of the current closure:**
- **Markers:** 16,376 exact-class markers `named`, 1,308 `interpreter` and 127 `derived`; none
  `unnamed` or `local`.
- **Modules:** all 555 module markers are the loaded modules.
- **The rest:** every slot descriptor belongs to its own class, every type alias and special
  form is held, and both ufuncs are held by `scipy.special`.
- **SQLAlchemy listeners:** 8 dispatchers carry one listener each, SQLAlchemy's own
  `after_parent_attach` hook.

No value refuses. The digests are identical across processes and from another copy of the
tree, and take 0.33 s to compute.

**Tests:** `test_prospective_r1_stage4b.py`, now 161 with parameters, up from 156:
- the column type of another class under the same name and repr, refused, and a changed type
  attribute;
- an event listener added to a table, refused, with the digests restored once it is removed;
- the exact class: an object carrying a function's code, a property subclass, container
  subclasses, a module stand-in, a union with a class borrowing a name, and a type alias's
  value;
- an imported module and a package's submodule record replaced, refused;
- no unresolved exact-class marker in the closure's values.

Three earlier assertions are updated, because they read the previous form layout:
- the table test now finds the changed scale in the column type's attributes, not in its repr;
- the path and sentinel forms now include their class marker.

**R1 regression:** 665 passed and 2 failed across stages 1-4b, the two EPIC Y guards and the
coverage module. The 2 were the layout assertions above. With the third updated too, the whole
stage-4b module then passed, 161 of 161, on the same code. That makes 667 passing.

### POSTP1-001V2R1 stage 4b fresh-session re-review 8 (2026-12-29): FAIL

The review ran in a new Codex session, at `31bc068`.

**What holds:**
- **The earlier findings:** their controls pass, S4B-1 to NR7-1.
- **The values:** all 113 digests reproduce. The class, slot, type-alias, special-form, ufunc,
  dispatcher and ABC census reproduces.
- **The bootstrap (Q55):** its order holds, and two launches give byte-identical manifests.
- **The static census:** 238 references, 49 modules, 113 closure modules, 117 bound files and 56
  site groups.
- **Decimal:** 193 pins.
- **The regression:** 449 of 449 passed.

**Five findings,** no owner questions:

| ID | Severity | Finding |
| --- | --- | --- |
| NS2-1 | P1 | **An absolute path inside the tree and a relative path with the same components share a form.** `DEFAULT_STRATEGY_CONFIG_PATH` made relative left every digest unchanged, and the owner's default configuration loader then raised `FileNotFoundError`. CONFIRMED. |
| NS2-2 | P1 | **A constraint's conditional DDL state is not bound.** Changing the condition that governs `funding_rates`' CHECK constraint left every digest unchanged, and the constraint then disappeared from the SQLite DDL that the stage-4a projection emits. A `quoted_name`'s quoting setting is not bound either. CONFIRMED. |
| NS2-3 | P2 | **The static write rule is narrower than recorded.** S4B-R3-1 records that writes into another module's state refuse at any depth. The rule checks an assignment's root only against the module aliases, so a write into an owner object imported by name is not covered. None exists in R1 today. CONFIRMED by inspection. |
| NS2-4 | P3 | **The NR7 census is inaccurate.** It records 1,308 `interpreter` markers and 555 loaded modules. The final code has 1,195 and 442: the 113 package submodule records were left out after the count. The census test does not assert the totals. CONFIRMED. |
| NS2-5 | P3 | **Some static-scan cases do not isolate their defect.** These are the attribute getter, the dynamic import, and the frame and namespace inspection cases. Each adds a new import as well as the use, so the frozen-import comparison can refuse first, with the same reason. CONFIRMED by inspection. |

### POSTP1-001V2R1 stage 4b fresh-session re-review 8 fixes (2026-12-29)

The fixes are at `87e5086`, one commit for NS2-1..NS2-5.

| ID | Fix |
| --- | --- |
| NS2-1 | **A path's form says where it is.** A path inside the tree is `in tree`, with its relative text. Any other path is `absolute` or `relative`, with its text. So an absolute path inside the tree and a relative path with the same components never share a form, and the default configuration path made relative refuses. |
| NS2-2 | **A schema object is bound by every attribute it holds.** This covers tables, columns, constraints, indexes and foreign keys, so an attribute no form names cannot escape. The rule for each attribute is stated in `_schema_attribute`: <ul><li>contained objects in full;</li><li>back-references by a pointer, after checking each is attached to its owner;</li><li>the column type by its exact class and every attribute;</li><li>defaults, identity and computed columns by their definitions;</li><li>the conditional DDL rules `_create_rule` and `_ddl_if`;</li><li>dialect options by their non-default values;</li><li>SQL text by its text, its bound parameters, its options and what it was cloned from;</li><li>event listeners by their forms;</li><li>any other attribute by the fail-closed value form.</li></ul> Metadata is bound by every attribute too, each table in full. **What is left out, by rule:** <ul><li>SQLAlchemy's process-wide creation counter, the constraint order it gives being bound instead;</li><li>the caches SQLAlchemy fills from bound state as an object is used, which are instance attributes shadowing its memoizing descriptors, and their record `_memoized_keys`;</li><li>an empty `info`, empty dialect options, and an event dispatcher with no listener, each SQLAlchemy's lazily made default.</li></ul> **Every derived view must agree with its source, or the check refuses:** <ul><li>a table's `c` and a constraint's `columns` must view their own columns;</li><li>the primary key must be among the constraints;</li><li>the table's foreign keys must be its columns';</li><li>a column's proxies must be only itself;</li><li>a resolved foreign key must point at the column its spec names, and its tokens must be the ones its spec gives.</li></ul> **A `quoted_name` is bound by its quoting,** since a primitive subclass is bound by its attributes and set slots. Only SQLAlchemy's memo slots are left out. |
| NS2-3 | **The static write rule covers every name an import binds.** It refuses any assignment, augmented assignment or deletion rooted at a module or at an object imported by name, from an owner or from the standard library, at any depth of attribute and subscript. A machinery module's own writes stay frozen sites. Its boundary, stated in the code: a write through a local alias, or by a mutating method call, is outside this static rule. For those, the controls are the values binding at launch and R1's code, bound by digest and reviewed. No such write exists in R1. |
| NS2-4 | **The census is frozen in a test.** `test_the_closure_values_census_is_exactly_the_recorded_one` counts the serialized forms of every closure module and asserts the totals below exactly, so the record and the code cannot diverge. |
| NS2-5 | **Each static-scan case asserts its own rule's refusal message.** A case that needs a new import admits it to the module's frozen imports, so only the rule it names can refuse. The attribute getter, the dynamic import, the frame read, the namespace of `sys` and the module looked up by name now refuse as frozen sites. Only the case for a new standard-library import keeps the frozen imports, which it targets. |

**The census of the current closure**, as the test asserts it:
- **Exact-class markers:** 21,286 `named`, 1,195 `interpreter` and 127 `derived`.
- **Functions:**
  - 5,947 `named`, `home`;
  - 352 `named`, `foreign`;
  - 352 `local`, `home`;
  - 3 `unnamed`, `home`.
- **Modules:** 442, all loaded.
- **Class members:** 736 slot descriptors, all of their own class; 137 type aliases and 66
  special forms, all held.
- **Ufuncs:** 2, both held by `scipy.special`.
- **Dispatchers:** 793 with listeners. They carry SQLAlchemy's naming-convention hook on every
  constraint and index, the primary key's column hook, and two columns' `_set_table`.
- **Schema forms:**
  - 104 tables and 1,472 columns;
  - 430 CHECK, 104 primary-key, 30 unique and 85 foreign-key constraints;
  - 170 foreign keys and 136 indexes.

Tables appear in more than one module's values.

**Stability:** no value refuses. The digests are identical across processes and from another
copy of the tree, and take 0.6 s to compute. They are also identical before and after every
closure table is used: DDL, index, select and insert statements compiled for SQLite and
PostgreSQL.

**Tests:** `test_prospective_r1_stage4b.py`, now 167 with parameters, up from 161:
- the path forms, and the default configuration path made relative;
- a schema object's every attribute: the CHECK constraint's `_create_rule` and `deferrable`, a
  quoted name's quoting, and a cache that disagrees with its source;
- the tables used, with the values unchanged;
- the census;
- the two new write-rule cases: an owner's object, and a standard-library class imported by
  name.

The 45 static-scan cases each assert their own message. Three assertions read the previous
layouts and are updated: the table form, the path form and a sentinel.

**R1 regression:** 673 passed across stages 1-4b, the two EPIC Y guards and the
coverage module.

### POSTP1-001V2R1 stage 4b fresh-session re-review 9 (2026-12-29): FAIL

In the second fresh session, at `22411c6`, recording the fixes `87e5086`.
- **Fixed:** NS2-1..NS2-5, in their own reproductions. The census test, the isolating scan cases
  and the wider write rule hold.
- **Holding:** the creation-counter rationale, the empty-`info` and empty-dispatcher rules, and
  most agreement checks.
- **Passed:** 455 tests, among them all 167 of stage 4b. The bootstrap launches are
  byte-identical.
- **Four findings,** all CONFIRMED, no owner questions:

| ID | Severity | Finding |
| --- | --- | --- |
| NS2R1-1 | P1 | **A cache left out can hold material state.** An inconsistent comparator cached on `funding_rates.available_at` left every digest unchanged. The certified `latest_derivatives_available_at` query then lost its `available_at` predicate. It was compiled offline. |
| NS2R1-2 | P1 | **The column-collection agreement is incomplete.** With the table's `c` still viewing `_columns`, an inconsistent keyed lookup returned another column. The digests were unchanged, and the certified derivative-selection SQL changed. |
| NS2R1-3 | P1 | **Effective dialect defaults are not bound.** Only the explicitly set dialect arguments were bound. A changed effective default on the `funding_rate` column added an `ON CONFLICT FAIL` clause to the SQLite DDL under identical digests. |
| NS2R1-4 | P2 | **Primary-key membership is not primary-key identity.** An existing CHECK constraint could take the table's primary-key reference under identical digests. |

### POSTP1-001V2R1 stage 4b fresh-session re-review 9 fixes (2026-12-29)

The fixes are at `580a9f2`, one commit for NS2R1-1..NS2R1-4.

| ID | Fix |
| --- | --- |
| NS2R1-1 | **A cache SQLAlchemy fills as an object is used is bound by its presence, not left out.** This covers labels, comparators, `_from_objects`, descriptions, a type's affinity and the like: any instance attribute that shadows one of SQLAlchemy's memoizing descriptors and has no rule of its own. The launched process binds its values after the closure's import and before anything uses a table. At that point no such cache exists: the frozen state has none, and the census counts none. So a cache filled before the check refuses, whether used or replaced in memory. The caches SQLAlchemy fills while the tables are built keep their rules and must agree with their sources. These are a column's type and proxies, a foreign key's resolved column and tokens, a table's `c`, foreign keys and primary key, and the dialect options. This replaces the rule of re-review 8 fixes, under which used caches were left out. |
| NS2R1-2 | **A column collection's structures must agree with one another, or the check refuses.** <ul><li>The keyed lookup `_index`, by position and by key, must give exactly each entry's key and column.</li><li>The column set must be exactly the entries' columns.</li><li>Every entry of the proxy index must be an entry's column with that entry's own metrics.</li></ul> The proxy index is filled as the collection is searched. This applies to every table, constraint and index collection. A read-only view, the table's `c` or a constraint's `columns`, must view its own collection and share every one of its structures. |
| NS2R1-3 | **Dialect options are bound in full,** by dialect: its set values and its effective defaults, each through SQLAlchemy's exact classes. With no dialect read yet they are the lazy default, and are left out. A changed effective default refuses. |
| NS2R1-4 | **The primary-key reference must be the table's one primary-key constraint,** the only `PrimaryKeyConstraint` among its constraints. Membership no longer suffices. |

**Census:** unchanged, with no cache marker and no dialect-option form in the frozen state. The
census test now runs in a fresh process, as the launched process binds its values.

**Stability:** no value refuses. The digests are identical across processes and from another
copy of the tree, and take 0.6 s to compute.

**Tests:** `test_prospective_r1_stage4b.py`, now 170 with parameters, up from 167.
- **Replaced:** the test that values are unchanged after use. Under NS2R1-1, a fresh process
  holds the frozen digests, and a table used before the check changes them.
- **Added:**
  - an inconsistent keyed lookup, refused;
  - a changed effective dialect default, refused;
  - another constraint in the primary-key reference, refused.

**R1 regression:** 676 passed across stages 1-4b, the two EPIC Y guards and the
coverage module.

### POSTP1-001V2R1 stage 4b fresh-session re-review 10 (2026-12-29): FAIL

In the second fresh session, at `40227e3`, recording the fixes `580a9f2`. The review was paused
once at a service usage limit, and resumed.
- **Fixed:** NS2R1-1..NS2R1-4.
- **Sound at the verification point:** binding used caches by presence.
- **Holding:** the primary-key identity, the populated dialect defaults, the empty `info` and the
  creation-counter rules.
- **Passed:** 458 tests. The launches are byte-identical.
- **Four findings,** all CONFIRMED, no owner questions:

| ID | Severity | Finding |
| --- | --- | --- |
| NS2R1R2-1 | P1 | **The collection agreement omits two invariants.** An entry's key need not match its column's own key: a consistent but wrong key left every digest unchanged, and the certified derivative selector then raised `AttributeError`. A partly filled proxy index was accepted too, and SQLAlchemy's corresponding-column lookup then returned `None`. |
| NS2R1R2-2 | P1 | **Empty dialect options can hold a changed factory.** The empty `PopulateDict` is left out, but it holds the factory that makes a dialect's effective defaults on first read. A changed factory left every digest unchanged, and the SQLite DDL then gained `ON CONFLICT FAIL`. |
| NS2R1R2-3 | P2 | **A resolved foreign key's target need not belong to the certified metadata.** The check compares names and the target's own table. A separately built table, with matching names but another SQL column name, was accepted as the target of `signals.recommendation_reason_codes`' foreign key, and the DDL then referred to the other column. |
| NS2R1R2-4 | P3 | **The cache test does not isolate the comparator.** Compiling a SELECT fills several caches, so the digest still changes without the comparator. A separate comparator-only check confirmed that the fix refuses. |

### POSTP1-001V2R1 stage 4b owner ruling Q56 (2026-12-29)

**Q56. How far does Q54 reach into third-party objects' private state?** The owner chose **"Bound by
what can vary" (Recommended)**.

**Why it came up.** The four findings of re-reviews 9 and 10 that remained all sit inside
SQLAlchemy's private object state:
- cached comparators;
- a column collection's internal indexes;
- a dialect-options factory;
- a foreign key's resolved target.

Each was shown by altering those structures directly in memory in a probe process. No closure, R1
or bootstrap code writes them, and none can differ between two launches with the same bound files
and runtime. Each round found a deeper structure.

**The boundary.** Q54's values binding covers:
- **What can vary between launches:** every value that can differ between two launches with
  identical bound files and runtime. That is whatever import-time code takes from outside the bound
  set: the environment, the working directory, files, the clock, randomness and import order.
- **Definitional state:** that of every closure value, third-party objects included, every
  attribute by its exact class, as stage 4b binds it now.

An alteration of a third-party object's private internal state that no bound code performs is
outside Q54, as Q55 trusts the bootstrap. Reviews judge findings against this boundary.

The fixes already made for such findings stay. The verifier's sealed `VALUES_RULE` states the
boundary.

### POSTP1-001V2R1 stage 4b fresh-session re-review 10 fixes (2026-12-29)

The fixes are at `09fbf58`, one commit for NS2R1R2-1..NS2R1R2-4. They were made before Q56 and stay
under it.

| ID | Fix |
| --- | --- |
| NS2R1R2-1 | **Each collection entry must sit under its column's own key,** and the proxy index must be empty or complete: every entry's column, by its own metrics only. |
| NS2R1R2-2 | **The dialect options' factory must be the owner class's own** (`_kw_reg_for_dialect_cls`), its only attribute, checked whether the options are empty or not. |
| NS2R1R2-3 | **A resolved foreign key's table must be the very one that the foreign key's own metadata holds under that name,** besides matching its spec's names. |
| NS2R1R2-4 | **A comparator-only test.** In a fresh process, a comparator read fills just the comparator and `_memoized_keys`. With `_memoized_keys` restored, the comparator alone still changes the digest, and removing it restores the frozen digests. |

**The values rule.** The verifier's sealed `VALUES_RULE` now states Q56's boundary, and is
rewritten to match the code. Its old text still said typing constructs are bound "by their text"
and paths "relative to the tree".

The frozen digests are unchanged: the fixes add checks, not forms.

**Tests:** `test_prospective_r1_stage4b.py`, now 174 with parameters, up from 170:
- the comparator alone;
- an entry under another key, and a partial proxy index;
- another factory;
- a foreign key resolved to a lookalike outside its metadata.

**R1 regression:** 680 passed on the fixes, across stages 1-4b, the two EPIC Y guards and the
coverage module. The rule text was then rewritten, and the whole stage-4b module passed again, 174
of 174.

### POSTP1-001V2R1 stage 4b fresh-session re-review 11 (2026-12-29): FAIL

In the second fresh session, at `72a99e6`, the first re-review under Q56.
- **Fixed:** NS2R1R2-1..NS2R1R2-4.
- **Launch-to-launch variation, under Q56's first limb: none reproduced.** Two launches with a
  different working directory, time zone, locale, OpenMP setting and hash state gave
  byte-identical manifests. A reversed closure import order reproduced every frozen value. The
  dictionary orders reproduced. Eight frozenset orders differ, but their consumers only test
  membership or take sorted differences. The import-time source audit found no material
  dependency on the environment, the clock, randomness or an unbound file.
- **Passed:** 462 tests.
- **Two findings,** both CONFIRMED, no owner questions:

| ID | Severity | Finding |
| --- | --- | --- |
| NS2R1R3-1 | P2 | **A numpy dtype's metadata is not bound.** The dtype form is its exact class and its text. A float64 dtype made with public metadata had the same form. Put in place of `btc_predictor.quant.arrays.FLOAT_DTYPE`, and of its re-export, it left every digest unchanged. This is definitional state under Q56. No changed R1 result was shown. |
| NS2R1R3-2 | P3 | **`VALUES_RULE` overstates the module-level coverage.** It says every module-level name is bound, but every double-underscore name is left out, among them 43 `__all__` lists and 12 module annotation mappings. A changed `btc_predictor.quant.__all__` left every digest unchanged. |

### POSTP1-001V2R1 stage 4b fresh-session re-review 11 fixes (2026-12-29)

The fixes are at `4798f01`, one commit for NS2R1R3-1..NS2R1R3-2.

| ID | Fix |
| --- | --- |
| NS2R1R3-1 | **A dtype is bound in full:** its exact class, text, full description (`descr`), metadata, alignment, byte order and flags. An array is bound by its full dtype form, its shape and its bytes, and a numpy scalar by its full dtype form and its value. A float64 dtype with metadata, put in place of `FLOAT_DTYPE` and its re-export, refuses. |
| NS2R1R3-2 | **A module's double-underscore names are bound,** `__all__`, `__annotations__`, `__doc__`, `__name__` and `__package__` among them, and any other one there may be. <ul><li>**Left out:** the import system's records, which follow where the tree is: `__file__`, `__spec__`, `__loader__`, `__cached__`, `__path__` and `__builtins__`. `check_loaded_tree` binds each closure module's file, spec origin and loader type, and `check_process` binds every other loaded module's.</li><li>**Two of those records are checked here,** since no other check binds them: the builtins must be the interpreter's, and the loader must be the spec's own.</li></ul> `VALUES_RULE` states this coverage, and now matches the code. |

**Census:** unchanged, counted in a fresh process.

**Stability:** no value refuses. The digests are identical across processes and from another
copy of the tree, double-underscore names included.

**Tests:** `test_prospective_r1_stage4b.py`, now 176 with parameters, up from 174:
- **the dtype:** metadata changing a dtype's form and an array's, and the replaced
  `FLOAT_DTYPE`, refused;
- **the double-underscore names:**
  - a changed `__all__`, refused;
  - a module's annotations, refused;
  - replaced builtins and a replaced loader, refused.

**R1 regression:** 682 passed across stages 1-4b, the two EPIC Y guards and the
coverage module.

### POSTP1-001V2R1 stage 4b fresh-session re-review 12 (2026-12-29): FAIL

In the second fresh session, at `b76fcd9`, recording the fixes `4798f01`.
- **Fixed:** NS2R1R3-1..NS2R1R3-2.
- **Launch-to-launch variation: none reproduced.** The varied launches gave byte-identical
  manifests. The reversed import order reproduced every value. Seven frozenset orders differ,
  but their consumers only test membership or take sorted differences.
- **Passed:** 464 tests.
- **Three findings,** no owner questions:

| ID | Severity | Finding |
| --- | --- | --- |
| NS2R1R4-1 | P1 | **A class's simple name is not bound.** The class form binds its qualified name and its members, but not `__name__`. Renaming `FundingRate`'s simple name left every digest unchanged, and R1's `sql_projection_contract()` then recorded `ReviewFundingRate`, changing its sealed digest. CONFIRMED. |
| NS2R1R4-2 | P2 | **A function's annotations are not bound.** A changed return annotation on `as_float64_array` changed its public signature under identical digests. CONFIRMED. |
| NS2R1R4-3 | P3 | **`VALUES_RULE` overstates the import-record checks.** The loaded-tree and process checks bind a module's file, spec origin and loader, but do not compare `__cached__` or a package's `__path__`. CONFIRMED by inspection. |

### POSTP1-001V2R1 stage 4b fresh-session re-review 12 fixes (2026-12-29)

The fixes are at `c0d8908`, one commit for NS2R1R4-1..NS2R1R4-3. Beyond the two named
attributes, they bind **every public attribute** of a function, a class and a class member, so
none is left for a later round.

| ID | Fix |
| --- | --- |
| NS2R1R4-1 | **A class is bound by its simple name and type parameters too,** and by its method resolution order, each class in it marked by identity. Its flags are left out, since the type cache sets one of them as the process runs. Its layout attributes are fixed when it is created and follow from its bases and slots, both bound. A renamed `FundingRate.__name__` refuses. |
| NS2R1R4-2 | **A function is bound by every public attribute:** <ul><li>its simple name;</li><li>its docstring;</li><li>its annotations;</li><li>its type parameters;</li><li>its attribute dict, which includes a wrapper's `__wrapped__`.</li></ul> Its code, defaults, closure cells and globals were already bound. Its builtins must be the interpreter's. **Code** is bound by its name, stack size and local count too. **Class members:** a static or class method by its attribute dict too, a property by its docstring, and a cached property by the attribute it caches under and its docstring. |
| NS2R1R4-3 | **`VALUES_RULE` states the import records' coverage exactly:** <ul><li>`__file__` and `__spec__` are bound by the loaded-tree check;</li><li>`__builtins__` is checked as the interpreter's, and `__loader__` as the spec's;</li><li>a package's `__path__` is now checked as its own directory, the one its file is in;</li><li>`__cached__`, which no load reads since the launch reads no bytecode, is left out.</li></ul> |

**Census.** Counted in a fresh process, it changes in three places:
- **`named` class markers:** 22,136, up from 21,286, from each class's method resolution order.
- **`local` functions:** 702, up from 352. The 350 generated dataclass `__repr__` functions now
  also appear through their wrapper's `__wrapped__` attribute.
- **`unnamed` functions:** 5, up from 3. SQLAlchemy's original `create_engine` likewise appears
  twice more, through its decorator's `__wrapped__`.

The test asserts the new totals.

**Stability:** no value refuses. The digests are identical across processes and from another
copy of the tree, and take 0.7 s to compute.

**Tests:** `test_prospective_r1_stage4b.py`, now 178 with parameters, up from 176:
- **the class:** the renamed class, refused;
- **the function:** its changed annotations, docstring, simple name and an added attribute,
  each refused;
- **the members:** cached properties under different attribute names, and properties with
  different docstrings, with different forms;
- **the package:** a package path with another directory, refused.

**R1 regression:** 684 passed across stages 1-4b, the two EPIC Y guards and the
coverage module.

### POSTP1-001V2R1 stage 4b fresh-session re-review 13 (2026-12-29): FAIL

In the second fresh session, at `c7d1a83`, recording the fixes `c0d8908`.
- **Fixed:** NS2R1R4-1..NS2R1R4-3, in their original cases.
- **Launch-to-launch variation: none reproduced.** The varied launches gave byte-identical
  manifests, and the reversed import order reproduced all 113 digests.
- **Passed:** 466 tests, and the census.
- **Two findings,** both CONFIRMED, no owner questions:

| ID | Severity | Finding |
| --- | --- | --- |
| NS2R1R5-1 | P2 | **A function's metadata loses its exact class.** The function form copies its annotations and keyword defaults into plain dictionaries before reading them. A dictionary subclass in `as_float64_array.__annotations__`, or in `rolling_zscore.__kwdefaults__`, left every digest unchanged, though the value form refuses such a subclass. |
| NS2R1R5-2 | P3 | **The package-path check ignores each entry's class.** A `PosixPath` entry in `btc_predictor.quant.__path__` passed, and the standard finder then could not find `quant.arrays` through it. |

### POSTP1-001V2R1 stage 4b fresh-session re-review 13 fixes (2026-12-29)

The fixes are at `fd86671`, one commit for NS2R1R5-1..NS2R1R5-2.

| ID | Fix |
| --- | --- |
| NS2R1R5-1 | **Every first-party public attribute is read as it is, never copied into a plain container first.** A container of another class then refuses, as the value form refuses any container subclass. The attributes are: <ul><li>a function's defaults, keyword defaults, annotations, type parameters and attribute dict;</li><li>a partial's keywords;</li><li>the attribute dicts of static and class methods and of cached properties;</li><li>a class's type parameters;</li><li>a type variable's constraints.</li></ul> A function with no defaults is now bound by its `None`, not by an empty tuple. SQLAlchemy's own private containers are still read through a plain copy, outside Q56's boundary: the function generator's state, the dialect arguments, a SQL text's propagated attributes and a listener's arguments. |
| NS2R1R5-2 | **A package's `__path__` must be a list of text entries,** and exactly its own directory. A path-object entry refuses. |

**Census:** unchanged.

**Stability:** no value refuses. The digests are identical across processes and from another
copy of the tree.

**Tests:** `test_prospective_r1_stage4b.py`, now 179 with parameters, up from 178:
- dictionary subclasses in `as_float64_array.__annotations__` and in
  `rolling_zscore.__kwdefaults__`, each refused;
- the package-path test now also refuses a path-object entry.

**R1 regression:** 685 passed across stages 1-4b, the two EPIC Y guards and the
coverage module.

### POSTP1-001V2R1 stage 4b fresh-session re-review 14 (2026-12-29): FAIL

In the second fresh session, at `7110319`, recording the fixes `fd86671`.
- **Fixed:** NS2R1R5-1..NS2R1R5-2.
- **Launch-to-launch variation: none reproduced.** Three launches gave byte-identical manifests:
  one from another directory, one under another time zone, locale and thread setting, and one
  from another copy of the tree. The reversed import order reproduced all 113 digests.
- **Passed:** 467 tests, and the census.
- **Two findings,** both CONFIRMED, no owner questions:

| ID | Severity | Finding |
| --- | --- | --- |
| NS2R1R6-1 | P2 | **Public names lose their exact class.** A function's and a class's names are written into the forms as plain or formatted text. A string subclass with the same text in `FundingRate.__name__`, `as_float64_array.__name__` or `as_float64_array.__qualname__` left every digest unchanged. |
| NS2R1R6-2 | P3 | **An absent package path is not checked.** The check runs only on attributes present, so removing `btc_predictor.quant.__path__`, while its spec still names search locations, left every digest unchanged. |

### POSTP1-001V2R1 stage 4b fresh-session re-review 14 fixes (2026-12-29)

The fixes are at `bd267c5`, one commit for NS2R1R6-1..NS2R1R6-2.

| ID | Fix |
| --- | --- |
| NS2R1R6-1 | **Every name written into a form as text must be text of the exact class,** or the check refuses. These are: <ul><li>a module's, class's and function's `__module__`, `__qualname__` and `__name__`, for every reference, every class form and every exact-class marker;</li><li>every class-member name and every dataclass field name;</li><li>every module attribute name;</li><li>every name in a code object: its name, qualified name, names, variables, and free and cell variables.</li></ul> So a name of a string subclass refuses, and is never written down as the same text. |
| NS2R1R6-2 | **A module must hold a package path exactly when its spec makes it a package.** That path must be a list of text entries, its own directory, and the spec's own search locations. A package whose `__path__` is removed refuses, and so does a module given one. |

These are checks only: the frozen digests and the census are unchanged.

**Tests:** `test_prospective_r1_stage4b.py`, now 181 with parameters, up from 179:
- **names:** a string-subclass name on `FundingRate`, on `as_float64_array`'s name and on its
  qualified name, and a module attribute name, each refused;
- **package paths:** a package's path removed, and a module given a path, each refused.

**R1 regression:** 687 passed across stages 1-4b, the two EPIC Y guards and the
coverage module.

### POSTP1-001V2R1 stage 4b fresh-session re-review 15 (2026-12-29): FAIL

In the second fresh session, at `3180fe6`, recording the fixes `bd267c5`.
- **Fixed:** NS2R1R6-1..NS2R1R6-2.
- **Launch-to-launch variation: none reproduced.** Three launches gave byte-identical manifests,
  across working directories, time zones, locales, thread settings and another copy of the
  tree. The values and runtime sections match the previous review's.
- **Passed:** 469 tests, and the census.
- **One finding,** CONFIRMED, no owner questions:

| ID | Severity | Finding |
| --- | --- | --- |
| NS2R1R7-1 | P2 | **An imported module's name escapes the exact-text check.** `_module_form` accepts a module's name by `isinstance(name, str)` and writes it directly. A string subclass with the same text in the `__name__` of numpy, which `btc_predictor.quant.arrays` holds as `np`, left every digest unchanged. |

### POSTP1-001V2R1 stage 4b fresh-session re-review 15 fixes (2026-12-29)

The fix is at `8725e65`, for NS2R1R7-1, together with every other place a form writes a name
from an attribute without the exact-text check.

| ID | Fix |
| --- | --- |
| NS2R1R7-1 | **An imported module's names must be exact text,** as a closure module's are, so a string subclass in numpy's `__name__` refuses. **The same check now applies to every other name a form writes as text:** an enum member's name, a dataclass field kind's name, a type alias's and a type variable's names, a special form's name, a slot descriptor's name and a pattern's text. A function's, class's and code object's names were already checked (NS2R1R6-1). `VALUES_RULE` lists them all. |

These are checks only: the frozen digests and the census are unchanged.

**Tests:** `test_prospective_r1_stage4b.py`, still 181 with parameters. The name test now also
refuses:
- a string-subclass name on an imported module;
- an enum member's name;
- a pattern compiled from a string subclass.

**R1 regression:** 687 passed across stages 1-4b, the two EPIC Y guards and the
coverage module.

### POSTP1-001V2R1 stage 4b fresh-session re-review 16 (2026-12-29): FAIL

In the second fresh session, at `3904e09`, recording the fix `8725e65`.
- **Fixed:** NS2R1R7-1, with each added name check refusing as recorded.
- **Launch-to-launch variation: none reproduced.** Three launches gave byte-identical manifests.
  The values and runtime sections match the previous review's.
- **Passed:** 469 tests, and the census.
- **One finding,** CONFIRMED, no owner questions:

| ID | Severity | Finding |
| --- | --- | --- |
| NS2R1R8-1 | P2 | **The names of a class's bases and method resolution order escape the exact-text check.** `_class_form` checks the class's own names but formats those of the classes it lists directly. A string subclass in the `__qualname__` of `sqlalchemy.inspection.Inspectable` or of `typing.Generic`, both in `btc_predictor.db.base.Base.__mro__`, left every digest unchanged. |

### POSTP1-001V2R1 stage 4b fresh-session re-review 16 fixes (2026-12-29)

The fix is at `51c0898`, for NS2R1R8-1.

| ID | Fix |
| --- | --- |
| NS2R1R8-1 | **Every class's qualified name written into a form is now built in one place, `_qualified`, which checks the class's names as exact text first.** It covers: <ul><li>a class's bases and method resolution order;</li><li>the ABC registry and a declarative registry's mapped classes;</li><li>every exact-class marker;</li><li>the enum, primitive-subclass, dataclass-instance and object forms;</li><li>a SQLAlchemy dispatcher's class.</li></ul> A function or class reference's own name was already checked before it was written. No form now formats a qualified name any other way. Only refusal messages still do, and they are written into no form. |

These are checks only: the frozen digests and the census are unchanged.

**Tests:** `test_prospective_r1_stage4b.py`, still 181 with parameters. The name test now also
refuses a string-subclass qualified name on `sqlalchemy.inspection.Inspectable`, a class in
`btc_predictor.db.base.Base.__mro__`.

**R1 regression:** 687 passed across stages 1-4b, the two EPIC Y guards and the
coverage module.

### POSTP1-001V2R1 stage 4b fresh-session re-review 17 (2026-12-30): PASS

In the second fresh session, at `6033928`, recording the fix `51c0898`. **PASS, with no findings
at any severity and no owner questions.** Stage 4b's focused code review is complete.

- **NS2R1R8-1: fixed.** A string-subclass qualified name on `DeclarativeBase`, `Inspectable` or
  `typing.Generic`, each in `Base.__mro__`, refuses, and restoring it reproduces all 113 frozen
  digests.
- **The audit of qualified names passed.** Every class name a form writes goes through
  `_qualified`, and every function or class reference's name is checked first. A dataclass field
  name of another text class refuses too.
- **The values binding under Q56: PASS.**
  - No launch-to-launch variation was found: three launches gave byte-identical manifests,
    across working directories, time zones, locales, thread settings and another copy of the
    tree.
  - The reversed import order reproduced every value.
  - The container orders that differ have consumers that only test membership or sort.
  - No definitional state was found unbound, and `VALUES_RULE` matches the code.
- **Regressions:** 469 passed, with no failures. They cover stages 1-4a, the bootstrap, Decimal,
  the earlier stage-4b controls, the four mutation controls and the EPIC Y guards.

### POSTP1-001V2R1 stage 4b closure record (2026-12-30)

**Stage 4b is CLOSED (2026-12-30).** Its code is `51c0898`. Its review ran in three Codex
sessions; the first two were each ended by a service content flag. The review history:

| Round | At | Verdict | Findings | Fix |
| --- | --- | --- | --- | --- |
| Focused review | `1e1677f` | FAIL | S4B-1..S4B-4 P1, S4B-5..S4B-6 P2 | `a6ebcb7` |
| Re-review 1 | `0a1be3d` | FAIL | S4B-R1-1..S4B-R1-3 P1 | `afeba6e` |
| Re-review 2 | `21fc883` | FAIL | S4B-R2-1..S4B-R2-3 P1, S4B-R2-4 P3 | `7384453` |
| Re-review 3 | `e8f58a9` | stopped (flag) | S4B-R3-1..S4B-R3-2, from its log | `3e0660e` |
| New-session review | `8eab992` | FAIL | N1-N2 P1, N3-N7 P2, N8 P3; ruling Q54 | `adfdb97` |
| Re-review 1 | `f2fad26` | FAIL | NR1-1 P1, NR1-2..NR1-3 P2, NR1-4..NR1-5 P3 | `5d941b1` |
| Re-review 2 | `7fd9aac` | FAIL | NR2-1..NR2-2 P1, NR2-3 P2, NR2-4 P3; ruling Q55 | `3413e62` |
| Re-review 3 | `b7316d1` | FAIL | NR3-1..NR3-2 P1, NR3-3 P3 | `ea5f9ec` |
| Re-review 4 | `0367078` | FAIL | NR4-1 P1, NR4-2..NR4-3 P2, NR4-4 P3 | `8fb0ca7` |
| Re-review 5 | `e6dd5a4` | FAIL | NR5-1..NR5-2 P1 | `11ce842` |
| Re-review 6 | `a3882d5` | FAIL | NR6-1..NR6-2 P1, NR6-3 P3 | `56f7cde` |
| Re-review 7 | `535d3fe` | stopped (flag) | NR7-1 P1, from its log | `a57424c` |
| Fresh-session re-review 8 | `31bc068` | FAIL | NS2-1..NS2-2 P1, NS2-3 P2, NS2-4..NS2-5 P3 | `87e5086` |
| Re-review 9 | `22411c6` | FAIL | NS2R1-1..NS2R1-3 P1, NS2R1-4 P2 | `580a9f2` |
| Re-review 10 | `40227e3` | FAIL | NS2R1R2-1..NS2R1R2-2 P1, NS2R1R2-3 P2, NS2R1R2-4 P3; ruling Q56 | `09fbf58` |
| Re-review 11 | `72a99e6` | FAIL | NS2R1R3-1 P2, NS2R1R3-2 P3 | `4798f01` |
| Re-review 12 | `b76fcd9` | FAIL | NS2R1R4-1 P1, NS2R1R4-2 P2, NS2R1R4-3 P3 | `c0d8908` |
| Re-review 13 | `c7d1a83` | FAIL | NS2R1R5-1 P2, NS2R1R5-2 P3 | `fd86671` |
| Re-review 14 | `7110319` | FAIL | NS2R1R6-1 P2, NS2R1R6-2 P3 | `bd267c5` |
| Re-review 15 | `3180fe6` | FAIL | NS2R1R7-1 P2 | `8725e65` |
| Re-review 16 | `3904e09` | FAIL | NS2R1R8-1 P2 | `51c0898` |
| Re-review 17 | `6033928` | **PASS** | none | — |

**The owner's rulings in stage 4b:**
- **Q54:** the material constants and effective defaults are bound by value as well as by
  digest, and verified in the launched corpus process.
- **Q55:** the trusted bootstrap is named. It is the interpreter and its startup standard
  library, the launcher's and verifier's early standard-library imports, the launcher and the
  verifier. Each is bound and checked before any evidence exists.
- **Q56:** Q54 reaches every value that can vary between launches with identical bound files
  and runtime, and every closure value's definitional state. A third-party object's private
  internal state, altered by no bound code, is outside it.

**The rules 4b adds, for the exact-hash review:**
- **The reference inventory (R2-7).**
  - The 238 first-party names, in 49 owner modules, that R1 references. A static scan of R1
    must find exactly that set, and refuses any form it cannot enumerate.
  - Dynamic resolution happens only at the 64 frozen sites (`DYNAMIC_SITES`).
  - R1's imports from outside the package are frozen (`R1_IMPORTS`).
  - The static write rule refuses a write rooted at any name an import binds.
- **The closure (Q4, RR7).**
  - 113 modules, equal to what a fresh process loads when it imports R1.
  - Every file is compared with `946e393`, under the six-entry reviewed drift table.
  - The four bound data files are checked by digest.
- **The values (Q54, Q56).** Each closure module has one digest over its module-level values
  and its functions' effective defaults. Each value is in an exact-class form, and the census is
  frozen. `VALUES_RULE` states the boundary.
- **The runtime (R3-7).**
  - The interpreter and its standard-library tree.
  - The C `decimal` with its libmpdec version, and SQLite.
  - The nine loaded distributions, each by its `RECORD` and every hashed file.
  - The site-packages startup hooks.
- **Decimal (DR8, RR9).**
  - The frozen default context and the two owner-local contexts.
  - Every public R1 callable runs inside the frozen context and checks it at entry and at
    every exit (`PINNING_RULE`).
- **The launch (Q55).**
  - A `python -I -S -B` launcher, with bytecode caches turned off as its first statement.
  - An import guard that admits only bound files, before they run.
  - A census of every loaded module.
  - The fixed `verify_environment` order:
    1. the launch;
    2. the drift manifest;
    3. the closure's import;
    4. the values;
    5. R1's import;
    6. Decimal and the pins;
    7. the runtime;
    8. the loaded tree;
    9. the process;
    10. the guard.

**Residual risks:**
- **The trusted bootstrap (Q55)** runs before it is verified. That covers the interpreter's
  startup, which may read the interpreter's own bytecode caches, the launcher, the verifier and
  their early standard-library imports. Each is verified before any evidence exists.
- **Same-account filesystem trust.** A file changed after its import is not detected. The
  launch reads no bytecode.
- **Q56's boundary.** A third-party object's private internal state, altered in memory by code
  outside the bound set, is not bound. Only bound code runs in the corpus process, and none
  writes such state.
- **Writes the static rule cannot see.** A write through a local alias, or by a mutating method
  call, is left to the values binding at launch and to R1's reviewed code. R1 has none.
- **Libraries outside the interpreter's tree are not bound,** the system math library among
  them. The owners R1 invokes use no BLAS routine.
- **Machine-specific values.** The frozen runtime is the owner's `.venv312`. A reinstall, a
  moved checkout or a new installed package that a bound library imports refuses until a
  reviewed update.
- **Modules loaded after `verify_environment`.** Stage 5 runs the census again after
  construction and after replay.

**Full suite 27,** at the re-review 17 PASS record (`0936a3f`): 10,462 passed, 3 skipped,
1 xfailed, 0 failed (8,511.69s). That is suite 26's 10,281 plus the 181 stage-4b tests.

**Next:** stage 5 (Q30), with its focused review:
- the eight-metric acceptance graph, with real owner-derived inclusion and exclusion;
- the parent and its children;
- the semantic diff;
- the namespace and the freeze.

Then the exact-hash xHigh review of the frozen whole.

### POSTP1-001V2R1 stage 5 owner rulings Q57-Q58 (2026-12-30)

**Why Q57 came up.** Stage 5's acceptance graph must show each of the eight metrics with real
included and excluded slots, from owners rerun. Two facts measured before stage 5's code
constrain how:
- **Warmup is prospective only (Q12).** On R1's chain path, no daily decision is evaluable
  until at least 386 daily sessions after the genesis. Every metric needs evaluable daily
  decisions, and the three stop metrics also need an open control position.
- **The chain path grows quadratically.** Each census re-checks every admitted attempt and
  lists the out-of-scope ones. A 4-day epoch with OHLCV alone took 7.4 s through the
  chronology, about 3.5 times more per doubling. A 13-month epoch with every family would take
  days.

**Q57 — the acceptance graph has two tiers.** The owner chose the recommended option.
- **Tier 1, the chain path.** A short epoch through the full chain, every family through the
  receipts. It shows the chain-bound path and real exclusions: warmup, missing inputs and
  refused scopes.
- **Tier 2, the evaluable run.** A longer run, of about two to four months of decisions. It
  feeds the same composition, chronology, stop classifier and metric predicates from a
  fixture source that has history before its start, as stage 3's tests do. It shows each
  metric's real inclusions and exclusions.
- **Both tiers** are replayed and mutation-tested.
- **The residual risk,** recorded: inclusion is never shown on the chain path itself.

**Q58 — stage 5 is split, as stage 4 was (Q48).** The owner chose the recommended option.
- **5a:**
  - the metric layer: V1's stop classifier on the control track's stop in force, the eight
    universe, comparability and denominator predicates, and the aggregation;
  - the acceptance graph;
  - the closure matrix.
- **5b:**
  - the parent and its children;
  - the semantic diff;
  - the namespace and the freeze.

Each sub-stage has its own focused review. The exact-hash xHigh review of the frozen whole
follows 5b.

### POSTP1-001V2R1 stage 5a implemented (2026-12-30)

Stage 5a is commit `a6241bd`. It implements, under rulings Q57 and Q58:
- the metric layer: V1's eight Stage-B metrics on the two recomputed tracks;
- the two-tier acceptance graph;
- the closure matrix, computed as a result (F4a).

It adds two modules and their tests, and extends the chronology with the stop slot's reads. No
frozen file changed.

**The modules:**

| Module | What it implements |
| --- | --- |
| `prospective_r1_metrics.py` | `PROSPECTIVE_METRIC_LAYER_V1`: each metric's universe, comparability and denominator predicate over every scheduled slot; V1's stop classifier on the control track's stop in force; V1's aggregation; the replay |
| `prospective_r1_acceptance.py` | The two tiers (Q57), the graph, its replay and the closure matrix |
| `prospective_r1_chronology.py` (extended) | `StopInputs` and `build_stop_inputs`; `ChainInputSource.stop_inputs`; `states_at_slot_opens`, by `stop_in_force`'s own rule in one pass |

**The metric layer.**
- **The inputs:**
  - the two tracks' recomputed chronologies, over one epoch;
  - a stop source giving each hourly slot's reads.

  Every decision record comes from the chronology's own recomputation (D2).
- **The census:**
  - every scheduled daily decision, for the five decision metrics;
  - every scheduled hourly slot, for the three stop metrics.
- **Each slot, per metric, has exactly one disposition:**
  - `IN_DENOMINATOR`: V1's `EVALUATED`, with its numerator outcome;
  - `EXCLUDED`: in the universe, but not comparable, with V1's state and reasons;
  - `NOT_IN_UNIVERSE`: left out by the universe's own predicate, which is named.
- **Membership** reads each track's own evaluability only. The numerator compares the two
  tracks only after membership (DR2), and a test changes compared outcomes without moving
  membership.
- **The decision metrics:**
  - **A track whose decision bar was absent** is `REFERENCE_UNAVAILABLE` for all five, with its
    side named.
  - **Regime:** a complete classification on each track; the labels are compared.
  - **Setup:** all four detectors evaluable under `SETUP_DETECTOR_EVALUABLE_V1`; the ordered
    state vectors are compared.
  - **Trade action:** a complete envelope on each track. The elements are compared by action,
    acceptance state and lifecycle event, suppressed elements included (Q17).
  - **Trade eligibility:** setup-evaluable, with each track's permission resolved. An unresolved
    reference is `REFERENCE_UNAVAILABLE`, never "not permitted".
  - **Risk size:** both tracks permitted, each with a complete positive notional. These are
    `EXCLUDED`, `NOT_COMPARABLE`:
    - one track permitted while the other holds a position
      (`ONE_TRACK_POSITION_ACTIVE_ONE_TRACK_FLAT`);
    - one permitted while the other's risk capacity gave no positive size
      (`ONE_TRACK_PRODUCED_NO_POSITIVE_RISK_SIZE`).

    Any other slot is outside the universe.
- **The stop metrics (DR3):**
  - **The anchor** is the control track's stop in force at the bar's open.
    - No open position or no stop: `CONTROL_TRACK_HAS_NO_ACTIVE_STOP`, and nothing is read.
    - No installer: `CONTROL_STOP_IDENTITY_UNAVAILABLE`.
  - **The classifier** is V1's own `classify_stop_event`. It runs on the slot's provider rows and
    the exact hour before, both read under the slot's own hourly decision's receipt (Q13, R3-4).
  - **A `NOT_CLASSIFIABLE` slot** is `NOT_COMPARABLE`, with the classifier's own reasons.
  - **An event without both reference hours** is `REFERENCE_UNAVAILABLE`.
  - **The candidate reference hour,** as fixed at its own decision (R2-5, RR4), is compared:
    - **cross-market:** its stop-relevant extreme reaches the stop;
    - **isolated venue:** it does not reach the stop;
    - **gap-through:** its open reaches the stop.
  - **`first_divergence_decision_time`** is evidence only.
- **Aggregation** is V1's `aggregate_stage_b_metric` and `risk_size_p95`. A real aggregate
  refuses before V1's lifecycle permits one.
- **Replay** recomputes the evidence and names the first field that differs.

**The acceptance graph (Q57).** The graph is synthetic acceptance evidence only: closed-form
records under synthetic identities, never admitted under an authorized production head.
- **Tier 1, the chain path.** A two-day epoch from 2026-04-07 00:05 through the full chain,
  every family's attempts committed in hourly receipts:
  - OHLCV, the derivatives, perp volume, the generic series and ETF flows as observations;
  - CVD and the liquidation census as transport failures, and market cap as adverse answers.

  It shows the following exclusions:
  - warmup: no history before the epoch (Q12), so every decision is unresolved on both tracks;
  - missing inputs;
  - a late hour, absent at its origin;
  - a refused funding scope, one instant captured twice under one raw key;
  - `CONTROL_TRACK_HAS_NO_ACTIVE_STOP` at every hour.
- **Tier 2, the evaluable run.**
  - **The period:** daily decisions from 2025-04-19 through 2025-05-25, with closed-form history
    from 2023-01-02, through the same composition, chronology, classifier and metric layer.
  - **The venues:** Bitstamp, Coinbase and Bitfinex. The synthetic references pass Bitstamp's
    and Coinbase's hours through. Each hour is fixed at its own decision and each session at its
    origin (R2-5, RR6).
  - **The planted hours:**
    - a single-venue wick through the control stop (2025-05-08 12:00);
    - two venues arriving after their hour's decision (2025-05-09 08:00);
    - a gap through the stop on every venue (2025-05-12 10:00), which stops both tracks out;
    - the candidate reference's decision hour arriving after its decision (2025-05-20 23:00).

**What the graph shows.** Slot counts, included / excluded:

| Metric | Tier 1 | Tier 2 |
| --- | --- | --- |
| Cross-market | 0 / 49 | 1 / 665 |
| Isolated venue | 0 / 49 | 1 / 665 |
| Gap-through | 0 / 49 | 1 / 666 |
| Regime | 0 / 3 | 35 / 2 |
| Setup | 0 / 3 | 18 / 19 |
| Trade action | 0 / 3 | 18 / 19 |
| Trade eligibility | 0 / 3 | 18 / 19 |
| Risk size | 0 / 3 | 1 / 19 |

- **Tier 2's exclusions:**
  - the first 14 days, before Q27's capitulation window is known;
  - `CANDIDATE_REFERENCE_UNAVAILABLE` on 2025-05-21;
  - `CONTROL_TRACK_HAS_NO_ACTIVE_STOP` while flat;
  - `PROVIDER_QUORUM_ABSENT` at 08:00 on 2025-05-09, with no prior consensus the hour after.
- **The closure matrix is a result.** Both tiers replayed and agreed, and every metric has
  included and excluded slots: **8/8 replayable**. It refuses below 8/8, or when a tier's
  replay did not agree.

**The stage-4b tables, regenerated:**
- the R1 modules, 14;
- R1's frozen imports;
- the reference inventory, now 278 names in 50 owner modules (from 238 in 49).

The closure (113 modules), the dynamic sites (64) and the values are unchanged. Both EPIC Y guard
lists name the two new modules.

**Design decisions, for the review:**
- **The three dispositions,** and V1's states for an exclusion. The stop anchor's "no active
  stop" is `NOT_COMPARABLE`, as V1's post-divergence rule says.
- **The stop reads come only for slots with an active control stop.** Tier 1's control track
  never opens, so the chain source's `stop_inputs` is covered by its own tests: the late hour,
  the receipt and the census binding.
- **Tier 1's CVD, market cap and liquidations** are captured as failure and adverse attempts.
  Their selection paths are stages 1 and 2's tests.
- **The fixtures are production code,** because stage 5b's freeze rebuilds the graph. They are
  labelled synthetic, and bound by the acceptance contract.

**Residual risks:**
- **Inclusion is never shown on the chain path (Q57).** Tier 2's source is a fixture, not
  chain-bound.
- **The numerators are thin:**
  - most compared outcomes agree;
  - each stop metric has one event;
  - risk size has one paired opportunity.
- **No hard data-quality failure** is exercised as an exclusion. Under V1 it is a resolved
  owner output, never an exclusion.

**Tests.** `btc_predictor/tests/test_prospective_r1_stage5a.py` has 25 tests:
- the graph, its replay and the 8/8 matrix;
- each tier's exclusions, and every family through tier 1's receipts;
- each stop class at its planted hour;
- each metric's replay refusing its own tampered slot, in eight cases;
- tampered aggregates and stop reads, swapped roles, and a refused real aggregate;
- membership invariant to compared outcomes, and each exclusion's state and reason;
- the stop metrics' anchor and comparisons;
- the stop reads' validation, and the one-pass states against `stop_in_force`;
- the contracts.

The stage-4b loaded-tree test now imports every R1 module first, as `verify_environment` does.

**Commands run:**
- the stage-5a module: 25 passed (270 s);
- the stage-4b module: 181 passed, the launched verification included (326 s);
- regression: stages 1-4, the runner, the diagnosis and the coverage modules, 506 passed (44 min).

**Next:** the focused Codex review of stage 5a.

### POSTP1-001V2R1 stage 5a focused review (2026-12-30): FAIL

A new Codex session (`01a2c672`), at `1f1bbbb`, recording the implementation `a6241bd`.

**What holds:**
- The compared fields are V1's: regime labels, ordered setup states, Q17's envelope projection,
  permission states and `position_notional`.
- The per-track predicates use the rerun owners' results, the scoped detector rule included.
- The stop anchor, the exact prior-hour read, V1's classifier, gap overlap and the three
  numerators are correct.
- Aggregation is V1's own, and the real-aggregate refusal holds.
- The stage-4b integration was confirmed: 14 R1 modules, 278 references, 113 closure modules,
  64 sites. The launched verification passed.
- All 25 tests passed, and the tier-2 counts reproduced exactly.

**The findings,** all CONFIRMED:

| Id | Severity | Finding |
| --- | --- | --- |
| S5A-1 | P1 | **The closure matrix trusts presented replay results.** It takes the graph and a replay record as mappings and trusts their agreement flags and counts. It also pools both tiers' exclusions, so tier 1 can stand in for tier 2's, which Q57 requires of tier 2 itself. |
| S5A-2 | P1 | **The graph's replay leaves presented fields unchecked:** each tier's `genesis_cutoff` and `last_decision`, and unexpected fields of the graph and its tiers. |
| S5A-3 | P1 | **The metric replay accepts a field of another type.** Python's equality makes `True == 1`. A presented `synthetic` of `1` replayed. |
| S5A-4 | P1 | **The pair does not enforce V1's shared-input rule.** Both decision records carry `shared_inputs_sha256`, which the layer never compares. V1's `SHARED_EXOGENOUS_INPUT_RULE` makes such a slot `NOT_COMPARABLE` with `EXOGENOUS_INPUT_DIVERGED`. |
| S5A-5 | P2 | **The active-stop identity moves under one stop.** It hashes the control state's digest, which changes with marked NAV. The 02:00 and 03:00 slots of 2025-05-04 share an installer and a stop price but have different identities. |
| S5A-6 | P2 | **Stop exclusions use reasons outside V1's metric vocabulary.** The classifier's own codes, such as `REQUIRED_PROVIDER_MISSING`, are copied into the metric record. |
| S5A-7 | P2 | **Universe membership and the observation state are conflated.** An incomplete regime and an hour with no active stop are treated as in the universe, although V1's universes require those conditions. A slot outside the universe has no observation state, though V1 gives every scheduled slot one. |
| S5A-8 | P2 | **The generic-series selection is outside the graph's replay.** It runs only in `stage4_record`, which neither the graph nor its replay calls. |
| S5A-9 | P2 | **Tier 2's sessions are not derived at their origins.** The owner runs with a far cutoff, then sessions with planted late hours are dropped. This is correct only while every late arrival is a planted one. |

**Other observations:**
- **Q17:** a stronger test keeps the same emitted element on both tracks and adds one suppressed
  element to a single track.
- **Tier 2's length:** it holds 37 daily decisions, against Q57's "about two to four months".

**One owner question,** for S5A-6: which V1 state and reason applies when the quorum is met but a
missing venue blocks the class.

### POSTP1-001V2R1 stage 5a owner ruling Q59 (2026-12-30)

**Q59. An unclassifiable stop slot with the quorum met is `NOT_EVALUABLE`, with
`REQUIRED_INPUT_MISSING`.** The owner chose the recommended option.
- **The rule:** the missing venue is a required provider, and its hour a required input. Both the
  state and the reason are V1's own.
- **What stays as evidence:** the classifier's own codes, in the slot's classification record.
- **Below the quorum,** the slot stays `NOT_COMPARABLE` with `PROVIDER_QUORUM_ABSENT`.
- **No vocabulary change.**

### POSTP1-001V2R1 stage 5a review fixes (2026-12-30)

The fixes are commit `1e5c053`, under ruling Q59. Each one:

| Id | Fix |
| --- | --- |
| S5A-1 | **The closure matrix reads only a replayed graph.** `replay_acceptance_graph` returns an `AcceptanceReplay`, built by it alone, holding the verified graph and the replay's record. `metric_replay_closure_matrix` takes only that object. Each tier has its own requirement (Q57): tier 1 at least one excluded slot per metric, and tier 2 at least one included and one excluded slot. Pooling across tiers no longer counts. |
| S5A-2 | **The graph's replay compares every field.** It rebuilds each tier's record (bounds, chronologies, metric evidence, chain evidence), compares it with the presented one, and then the whole rebuilt graph with the presented graph. Both comparisons are by canonical text, naming the first path that differs. The graph's top-level keys are checked first. |
| S5A-3 | **Every replay compares by canonical text,** so a field of another type differs (`True` is not `1`). This covers the metric evidence, the graph, and stage 3's `verify_track_chronology`, which had the same dictionary equality. `first_difference` compares types as well as values. |
| S5A-4 | **The shared-input rule.** A daily slot whose two decision records bind different `shared_inputs_sha256` is `NOT_COMPARABLE` with V1's `EXOGENOUS_INPUT_DIVERGED`, outside `DATA_VALID_DECISION_TIMES`, for every decision metric (`SHARED_EXOGENOUS_INPUT_RULE`). |
| S5A-5 | **One stop, one identity.** `active_stop_identity` binds the installer, the stop price, the direction and the track. The control state's digest stays beside it as evidence, outside the identity. |
| S5A-6 | **Reasons come from V1's vocabulary only,** with V1's own shared-input reason. Each reason has V1's state, and `_outcome` refuses any other. Under Q59, an unclassifiable stop slot is: <ul><li>below the quorum: `NOT_COMPARABLE`, `PROVIDER_QUORUM_ABSENT`;</li><li>with the quorum met but a venue missing: `NOT_EVALUABLE`, `REQUIRED_INPUT_MISSING`.</li></ul> A gap-through without its prior consensus takes V1's two gap-through reasons. The classifier's own codes stay in its record. |
| S5A-7 | **Every slot carries one V1 state and its path through V1's universe chain.** <ul><li>The chain is read from `decision_universe_contract`: from `ALL_SCHEDULED_DECISION_TIMES` to the metric's universe, stopping at the first universe the slot fails.</li><li>A slot is `EVALUATED` exactly when no reason applies, and in the denominator exactly when it is in the universe and `EVALUATED`.</li><li>An incomplete regime, unevaluable detectors or no active stop now fail their universe.</li><li>A slot fully evaluated but left out by a universe's own predicate is `EVALUATED`, outside the universe: an hour of another event class, or a sizing slot where both tracks do not permit.</li><li>An event without both reference hours is in its universe, `REFERENCE_UNAVAILABLE`.</li></ul> |
| S5A-8 | **Tier 1's chain evidence is in the graph:** each daily decision's `stage4_record`, the generic series' selection included, recomputed by the replay. |
| S5A-9 | **Tier 2's sessions are derived at their origins.** Each session is built once by `build_canonical_market_bars`, on its constituent hours with their observed availability, at `data_available_at` equal to its origin. A session one of whose hours arrived later is absent, and stays absent. |

**The observations, addressed:**
- **Q17's test** now keeps the same emitted element on both tracks and adds one suppressed element
  to one of them.
- **Tier 2 runs about two months,** as Q57 says: 62 daily decisions, through 2025-06-19.
- **A planted late hour,** one Bitfinex hour on 2025-05-07 15:00, exercises Q59's
  `REQUIRED_INPUT_MISSING`.

**The graph now** (included / excluded slots; "outside" counts the evaluated slots outside the universe):

| Metric | Tier 1 | Tier 2 |
| --- | --- | --- |
| Cross-market | 0 / 49 | 1 / 1,266 (198 outside) |
| Isolated venue | 0 / 49 | 1 / 1,266 (198 outside) |
| Gap-through | 0 / 49 | 1 / 1,267 (197 outside) |
| Regime | 0 / 3 | 60 / 2 |
| Setup | 0 / 3 | 27 / 35 |
| Trade action | 0 / 3 | 27 / 35 |
| Trade eligibility | 0 / 3 | 27 / 35 |
| Risk size | 0 / 3 | 1 / 35 (26 outside) |

The closure matrix is 8/8.

**The stage-4b tables, regenerated:** R1's frozen imports, and the reference inventory, now 291 names
in 50 owner modules. The closure, the sites and the values are unchanged.

**Tests.** The stage-5a module has 30 tests. New ones cover:
- the tier requirements and the minted replay;
- whole-graph and tier-field tampering, types included;
- type-strict chronology verification;
- the shared-input rule and the stable stop identity;
- every record's state, reasons and universe path;
- Q59's two cases, and sessions at their origins.

**Commands run:**
- the stage-5a module: 30 passed (495 s);
- the stage-4b module: 181 passed, the launched verification included (327 s);
- regression: stages 1-4, the runner, the diagnosis and the coverage modules, 506 passed (44 min).

**Next:** the focused re-review of stage 5a.

### POSTP1-001V2R1 stage 5a re-review 1 (2026-12-30): FAIL

In the same session, at `fb223f6`, recording the fixes `1e5c053`.

**What holds:**
- **Fixed:**
  - S5A-1: the minted replay and each tier's own requirement;
  - S5A-2: the whole-graph comparison;
  - S5A-5: the stop identity;
  - S5A-6: Q59's two cases;
  - S5A-8: the chain evidence;
  - S5A-9, in its implementation.
- **Partly fixed:** S5A-3, S5A-4 and S5A-7.
- **Passed:**
  - the 30 stage-5a tests;
  - 14 targeted regression tests;
  - the isolated launched verification.

  The tier-2 counts reproduced exactly.

**The findings,** all CONFIRMED, no owner questions:

| Id | Severity | Finding |
| --- | --- | --- |
| S5A-R1-1 | P1 | **Replay still loses a field's type.** The canonicalizer turns a float into its text, so a JSON number presented in place of a decimal text replays. Stage 3's chronology check accepted `0.0001` for `"0.0001"`, and the metric replay `51873.64` for `"51873.64"`. The graph replay shares the canonicalizer. |
| S5A-R1-2 | P1 | **The shared-input check omits the strategy configuration.** `shared_inputs_sha256` does not bind the configuration given to `run_track_chronology`, which V1 lists among the shared exogenous inputs. Two chronologies run under different configurations were compared, and a regime disagreement was counted. |
| S5A-R1-3 | P2 | **`DATA_VALID_DECISION_TIMES` is asserted too broadly.** Once both decision bars are present and the shared inputs agree, every slot is marked data-valid. V1 requires every required input of the consuming owner. At tier 1's genesis, with all five component scores missing, the regime metric recorded the slot as data-valid. |
| S5A-R1-4 | P2 | **The origin-derivation test cannot tell the original shortcut apart.** It checks only planted late hours and origin timestamps, which the original method also produced. |

### POSTP1-001V2R1 stage 5a re-review 1 fixes (2026-12-30)

The fixes are commit `0ffda5a`. Each one:

| Id | Fix |
| --- | --- |
| S5A-R1-1 | **A presented record keeps its JSON types to the comparison.** `strict_json` (in the chronology module) accepts only objects with text keys, arrays, text, integers, booleans and null. A float, a Decimal, a tuple or any other value refuses before comparing, since no canonical record holds one. The comparison is `first_difference` over the presented values, types included: `True` is not `1`, nor `"0.0001"` `0.0001`. Stage 3's `verify_track_chronology`, the metric replay and the graph's replay all use it. |
| S5A-R1-2 | **The strategy configuration is a shared input.** <ul><li>Each decision record binds `strategy_config_sha256`, the resolved configuration's digest. So does each chronology record, from `run_track_chronology`.</li><li>A daily slot whose records bind different shared inputs or configurations is `NOT_COMPARABLE` with `EXOGENOUS_INPUT_DIVERGED`.</li><li>Every hourly slot of two tracks under different configurations is too, with nothing read.</li><li>A decision record must bind its chronology's configuration.</li></ul> |
| S5A-R1-3 | **Data validity applies to each metric's consuming owner.** A track whose owner result is incomplete (a regime, the detectors, an envelope, a permission) lacks a required input. The slot then fails `DATA_VALID_DECISION_TIMES`, naming that track not evaluable. The hard data-quality state must be resolved, or the layer refuses. |
| S5A-R1-4 | **The origin test uses an unplanted hour.** A day of real constituents gives one session at its origin. The same day, with its last hour arriving one second after the origin, gives none. Arriving exactly at the origin gives the session again. |

**Also changed:** the composition's frozen `CALL_SITES`, regenerated from its source for the new
digest call. 832 of its 833 entries are unchanged.

**Tests:** the stage-5a module has 33 tests. They add:
- the float and Decimal refusals in each replay;
- a pair run under two configurations, every slot `EXOGENOUS_INPUT_DIVERGED`;
- tier 1's genesis failing `DATA_VALID_DECISION_TIMES`;
- the one-second-late session.

**Commands run:**
- the stage-5a module: 33 passed (499 s);
- the stage-4b module: 181 passed (326 s);
- the regression: 505 passed and 1 failed, stage 3's call-site contract, which the new digest call
  changed. After `CALL_SITES` was regenerated, the stage-3 module gave 60 passed.

**Next:** stage 5a re-review 2.

### POSTP1-001V2R1 stage 5a re-review 2 (2026-12-30): FAIL

In the same session, at `07d9feb`, recording the fixes `0ffda5a`.

**What holds:**
- **Fixed:**
  - S5A-R1-1: the type-strict replays, all three of them;
  - S5A-R1-3: data validity per consuming owner;
  - S5A-R1-4: the session test.
- **Partly fixed:** S5A-R1-2.
- **Still holding:** S5A-1 to S5A-9, except where these findings reopen S5A-4 and S5A-7.
- **Confirmed:** the regenerated `CALL_SITES`, with 832 entries unchanged.
- **Passed:**
  - the 33 stage-5a tests;
  - 18 targeted regression tests;
  - the isolated launched verification.

**The findings,** all CONFIRMED, no owner questions:

| Id | Severity | Finding |
| --- | --- | --- |
| S5A-R2-1 | P1 | **Shared-input divergence escapes the coincident hourly slot.** The hourly layer sees only the configurations. Two chronologies with one configuration but different liquidation inputs at 2025-05-05 00:05 gave a `NOT_COMPARABLE` daily slot and an `EVALUATED` stop slot at that same decision, with the control position open. |
| S5A-R2-2 | P2 | **A missing daily reference hides a known configuration divergence.** The missing-decision-bar branch returns before the configurations are compared, though both chronology records carry them. |
| S5A-R2-3 | P2 | **Configuration divergence takes an active stop out of its universe.** The branch returns before the stop in force is read, so an open control position with an installed stop is recorded outside `STOP_ACTIVE_EVALUATION_SLOTS`. |
| S5A-R2-4 | P3 | **A graph root that is not an object escapes the typed refusal.** `[]`, `1` or `null` raise `AttributeError` instead of `AcceptanceRefused`. |

### POSTP1-001V2R1 stage 5a re-review 2 fixes (2026-12-30)

The fixes are commit `6157f6a`. Each one:

| Id | Fix |
| --- | --- |
| S5A-R2-1 | **Divergence at a daily decision reaches the hourly slot decided at that same instant.** The daily slots whose shared inputs or configurations diverged are collected first. The hourly slot whose decision time is one of them is `NOT_COMPARABLE` with `EXOGENOUS_INPUT_DIVERGED`, and nothing is read for it. |
| S5A-R2-2 | **A missing decision bar keeps a known configuration divergence.** The daily slot takes the two chronologies' configurations. When one decision bar is absent and the configurations differ, `EXOGENOUS_INPUT_DIVERGED` is recorded beside the missing reference. |
| S5A-R2-3 | **Divergence follows the stop in force.** A diverged hourly slot is first placed by the control track's own stop: <ul><li>with no open stop, it fails `STOP_ACTIVE_EVALUATION_SLOTS`, with `CONTROL_TRACK_HAS_NO_ACTIVE_STOP` beside the divergence;</li><li>with one, it is in that universe, with its identity, and fails the event universe, with nothing read.</li></ul> |
| S5A-R2-4 | **Roots of another kind refuse, typed.** The graph's replay refuses a root that is not a JSON object. Stage 3's verification refuses a presented chronology that is not a sequence. A metric replay's root of another kind differs at `/`. |

**Tests:** the stage-5a module has 34 tests. They add:
- the pair diverged at one tier-1 decision, its coincident hourly slot excluded and the others not;
- the diverged pair at an open control stop, kept in `STOP_ACTIVE_EVALUATION_SLOTS` with nothing read;
- the missing reference beside a configuration divergence;
- the root refusals.

**Commands run:**
- the stage-5a module: 34 passed (504 s);
- the stage-4b module: 181 passed (324 s);
- regression: stages 1-4, the runner, the diagnosis and the coverage modules, 506 passed (44 min).

**Next:** stage 5a re-review 3.

### POSTP1-001V2R1 stage 5a re-review 3 (2026-12-30): FAIL

In the same session, at `9ed30bc`, recording the fixes `6157f6a`.

**What holds:**
- **Fixed:** S5A-R2-1, S5A-R2-2 and S5A-R2-4.
- **Partly fixed:** S5A-R2-3.
- **Still holding:** every earlier finding, except as S5A-R3-1 reopens S5A-7.
- **Passed:**
  - the 34 stage-5a tests;
  - 15 targeted regression tests;
  - the isolated launched verification.

**The finding,** CONFIRMED, no owner questions:

| Id | Severity | Finding |
| --- | --- | --- |
| S5A-R3-1 | P2 | **A diverged stop slot still needs the candidate's lifecycle.** A recomputed candidate can stay at its frozen flat genesis, with no lifecycle. With the control position open, building the evidence refused (`an open control slot's two tracks carry their lifecycles`), so the scheduled slots were not all accounted for. V1's stop membership follows the control track; the candidate's state matters only when the classifier runs. |


### POSTP1-001V2R1 stage 5a re-review 3 fix (2026-12-30)

The fix is commit `95c1667`.

| Id | Fix |
| --- | --- |
| S5A-R3-1 | **The control stop alone places a stop slot.** Only the control track's lifecycle is required, for its direction and its open state. A diverged slot reads no candidate state. When the classifier runs, the candidate's position state is evidence only, as V1's post-divergence semantics say: <ul><li>a candidate with a lifecycle gives its state;</li><li>a candidate still at the frozen flat genesis, with no lifecycle and no quantity, is in the lifecycle owner's own starting state, `WATCH`, which `start_position_lifecycle` opens every track in;</li><li>anything else refuses.</li></ul> The anchor records the candidate state. |

**Tests:** the stage-5a module has 34 tests. The stop-metric test now also covers a candidate at its
flat genesis:
- diverged: kept in `STOP_ACTIVE_EVALUATION_SLOTS`, with nothing read;
- not diverged: classified, the candidate state `WATCH`.

**The stage-4b inventory,** regenerated: 292 names (`WATCH`).

**Commands run:**
- the stage-5a module: 34 passed (506 s);
- the stage-4b module: 181 passed (324 s);
- regression: stages 1-4, the runner, the diagnosis and the coverage modules, 506 passed (45 min).

**Next:** stage 5a re-review 4.

### POSTP1-001V2R1 stage 5a re-review 4 (2026-12-30): PASS WITH NON-BLOCKING FINDINGS

In the same session, at `a082982`, recording the fix `95c1667`.

**What holds:**
- **Fixed:** S5A-R3-1, for recomputed chronologies. The control lifecycle alone places a stop
  slot. A candidate at its frozen flat genesis gives complete evidence, diverged or not, and
  `WATCH` is the lifecycle owner's own starting state, used as evidence only.
- **Still holding:** S5A-1 to S5A-9, S5A-R1-1 to S5A-R1-4 and S5A-R2-1 to S5A-R2-4. No earlier
  replay, comparability, universe-accounting or aggregation defect reopened.
- **Passed:**
  - the 34 stage-5a tests;
  - 15 targeted regression tests, over stages 1-4b and the three EPIC Y guards;
  - the isolated launched verification;
  - the static drift-inventory check.

**The finding,** CONFIRMED, non-blocking, no owner questions:

| Id | Severity | Finding |
| --- | --- | --- |
| S5A-R4-1 | P3 | **The malformed-candidate refusal is narrower than the record says.** The genesis exception checks only for a missing lifecycle and zero quantity, not that the whole state is the frozen flat genesis. Direct calls of the private slot helper accepted a lifecycle-less state with altered cash and NAV, or with a stop price, as `WATCH`, and an incomplete lifecycle mapping holding a valid state. The supported entry point consumes recomputed snapshots only, so no invalid measurement or replay was shown through it. |

**Disposition:** as with stage 1's P3 (S1R7-1), S5A-R4-1 is fixed in the next commit, and the
stage-5b focused review is asked to confirm it. Stage 5a closes after full suite 28.

### POSTP1-001V2R1 stage 5a re-review 4 fix (2026-12-30)

The fix is commit `37247f5`.

| Id | Fix |
| --- | --- |
| S5A-R4-1 | **Each track's state is checked whole, on both tracks.** A stop slot reads each track's position state through one check: <ul><li>the state is the sealed position-state record `states_at_slot_opens` presents, its digest its own;</li><li>a state without a lifecycle is exactly the frozen flat genesis, now exposed as `flat_genesis_state()`, and so in `WATCH`;</li><li>any lifecycle is the lifecycle owner's complete record, its fields those of the owner's own `as_record`, with the owner's state and direction;</li><li>the control stop is read from its own state.</li></ul> Anything else refuses. A diverged slot still reads no candidate state. The metric contract names the rule (`stop_position_state_record`). |

**Tests:** the stage-5a module has 34 tests. The stop-metric test now also refuses:
- on the candidate: an extra field, a stale digest, a lifecycle-less state with a quantity,
  with altered cash and NAV, or with a stop price, a lifecycle that is not a record, an
  incomplete lifecycle, and a lifecycle with an unknown state or direction;
- on the control: an incomplete lifecycle, a stale digest, and a stop read from another state.

Each malformed candidate on a diverged slot still reads nothing.

**The stage-4b inventory,** regenerated: 295 names in 50 owner modules (`POSITION_STATES`,
`start_position_lifecycle`, `INVALIDATION_DIRECTIONS`).

**Commands run:**
- the stage-5a module: 34 passed (544 s);
- the stage-4b module: 181 passed (325 s);
- regression: stages 1-4, the runner, the diagnosis and the coverage modules, 506 passed (45 min).

**Next:** full suite 28; then the stage 5a closure record and stage 5b. The stage-5b focused
review is asked to confirm this fix.

### POSTP1-001V2R1 stage 5a closure record (2026-12-30)

**Stage 5a is CLOSED (2026-12-30).** Its code is `37247f5`. Its review ran in one Codex session
(`01a2c672`). The review history:

| Round | At | Verdict | Findings | Fix |
| --- | --- | --- | --- | --- |
| Focused review | `1f1bbbb` | FAIL | S5A-1..S5A-4 P1, S5A-5..S5A-9 P2; ruling Q59 | `1e5c053` |
| Re-review 1 | `fb223f6` | FAIL | S5A-R1-1..S5A-R1-2 P1, S5A-R1-3..S5A-R1-4 P2 | `0ffda5a` |
| Re-review 2 | `07d9feb` | FAIL | S5A-R2-1 P1, S5A-R2-2..S5A-R2-3 P2, S5A-R2-4 P3 | `6157f6a` |
| Re-review 3 | `9ed30bc` | FAIL | S5A-R3-1 P2 | `95c1667` |
| Re-review 4 | `a082982` | **PASS WITH NON-BLOCKING FINDINGS** | S5A-R4-1 P3 | `37247f5` |

As with stage 1's S1R7-1, the stage-5b focused review is asked to confirm S5A-R4-1's fix.

**The owner's rulings in stage 5a:**
- **Q57:** the acceptance graph has two tiers. Tier 1 is a short epoch through the full chain;
  tier 2 is an evaluable run of about two months from a fixture source. Both are replayed and
  mutation-tested.
- **Q58:** stage 5 is split into 5a and 5b, each with its own focused review.
- **Q59:** an unclassifiable stop slot with the provider quorum met is `NOT_EVALUABLE`,
  `REQUIRED_INPUT_MISSING`. Below the quorum it stays `NOT_COMPARABLE`,
  `PROVIDER_QUORUM_ABSENT`. The classifier's own codes stay as evidence.

**The rules 5a adds, for the exact-hash review:**
- **Each slot, per metric,** carries one V1 observation state, V1's reason codes, the universe
  chain from V1's `decision_universe_contract` up to its first failing universe, its universe
  and denominator membership, its numerator outcome and its evidence. It is `EVALUATED` only
  with no reasons.
- **Data validity** is per consuming owner. A track lacking an owner's inputs fails it.
- **Shared inputs.** A daily slot is `EXOGENOUS_INPUT_DIVERGED` when the two tracks' shared
  inputs or strategy configurations differ. So is the hourly slot decided at that instant, and
  every hourly slot when the configurations differ. The control stop in force still places a
  diverged stop slot, and nothing is read for it.
- **The stop metrics** anchor to the control track's stop in force at the bar's open, under a
  stable identity, and run V1's own classifier. Each track's state there is checked whole: the
  sealed record, exactly the flat genesis (`WATCH`) or with the lifecycle owner's complete
  record. The candidate's position state is evidence only.
- **Replay** is type-strict. Presented records are kept to their exact JSON types, and the
  first differing field is named, in the chronology, metric and acceptance replays.
- **The closure matrix** reads only a minted, replayed graph. It applies each tier's
  requirement: tier 1 shows exclusions, tier 2 inclusions and exclusions. It refuses below 8/8.
- **The stage-4b tables,** regenerated: 14 R1 modules, R1's imports, and the reference
  inventory of 295 names in 50 owner modules. The closure (113 modules), the dynamic sites (64)
  and the values are unchanged.

**What the graph shows,** at `37247f5`. Slot counts, included / excluded:

| Metric | Tier 1 | Tier 2 |
| --- | --- | --- |
| Cross-market | 0 / 49 | 1 / 1266 |
| Isolated venue | 0 / 49 | 1 / 1266 |
| Gap-through | 0 / 49 | 1 / 1267 |
| Regime | 0 / 3 | 60 / 2 |
| Setup | 0 / 3 | 27 / 35 |
| Trade action | 0 / 3 | 27 / 35 |
| Trade eligibility | 0 / 3 | 27 / 35 |
| Risk size | 0 / 3 | 1 / 35 |

Tier 2 runs 62 daily decisions, through 2025-06-19.

**Residual risks:**
- **Inclusion is never shown on the chain path (Q57).** Tier 2's source is a fixture, not
  chain-bound.
- **The numerators are thin.** Each stop metric has one event, and risk size one paired
  opportunity.
- **No hard data-quality failure** is exercised as an exclusion. Under V1 it is a resolved
  owner output, never an exclusion.
- **The private slot helpers** are checked defensively. The supported entry points take only
  recomputed chronologies.
- **The census after construction and after replay** (stage 4b's residual) is stage 5b's.

**Full suite 28,** at the re-review 4 record (`24447dd`): 10,496 passed, 3 skipped, 1 xfailed, 0 failed (9,002.78s). That is suite 27's 10,462
plus the 34 stage-5a tests.

**Next:** stage 5b (Q58), with its focused review:
- the parent `prospective_integration_corpus_v2_r1.py` and its children;
- the semantic diff from V1;
- the namespace `prospective_evidence/prospective_integration_corpus_v2_r1/` and the freeze.

Then the exact-hash xHigh review of the frozen whole.

### POSTP1-001V2R1 stage 5b plan and owner ruling Q60 (2026-12-30)

**The plan.** Stage 5b adds the parent and entry point,
`btc_predictor/research/prospective_integration_corpus_v2_r1.py`, after V2's pattern. No owner
changes.
- **The children** come from one registry. Each is sealed and bound by its digest:
  - the thirteen R1 contracts, one per module;
  - the scientific-closure binding:
    - the drift manifest: each bound file's digest against `946e393` under the reviewed drift
      table, and each R1 module's own digest, the parent's included;
    - the values manifest;
    - the runtime manifest;
  - the acceptance graph (Q57), and the closure matrix computed from its replay;
  - the semantic diff from V1;
  - the acceptance obligations: V2's six and the eight items F1-F5, each with the bound
    evidence that shows it.
- **The semantic diff from V1:**
  - V1's metric definitions, directions, thresholds and hard roles, recomputed from V1's own
    contracts. R1 authors none.
  - The owners' drift, from the drift manifest (D1, F5).
  - Each ruling that completes or scopes V1's semantics, with its kind and the bound R1
    contract key that carries it. An absent key refuses the build. Q20 and Q25 are the two
    scoped changes.
- **The parent** states:
  - the lineage: V1 certified, V2 failed, T1, and T2 through the ledger's genesis;
  - status and certification as V2 states them;
  - collection NOT AUTHORIZED, BTC-019 untouched and Epic T unchanged;
  - the frozen Decimal context.
- **The writer** refuses an existing directory.
- **The restore check** requires exactly the expected files, each reproducing, and replays the
  persisted acceptance graph itself.
- **The launch:** new launcher commands `build`, `freeze` and `restore`. Each runs
  `verify_environment` first, then the loaded-module census again after construction and after
  replay.
- **Timing:** the freeze writes `prospective_evidence/prospective_integration_corpus_v2_r1/` only
  after 5b's focused review passes, as RBT-105 froze after its code review. The exact-hash
  xHigh review follows.

**Q60 — the acceptance graph is persisted whole, as canonical compact JSON.** The owner chose the
recommended option.
- **Why it came up:** the graph is 3.2 MB as compact JSON, or 6.1 MB indented. The whole
  `prospective_evidence/` tree is 4.6 MB, and V2's namespace was 260 KB.
- **The form:** the exact canonical form its digest is computed over.
- **The restore check** replays the persisted graph itself, so no child is trusted by its digest
  alone.
- **The other children** stay indented, as V1's and V2's are.

### POSTP1-001V2R1 stage 5b implemented (2026-12-30)

Stage 5b is commit `42f841b`. It implements, under rulings Q58 and Q60:
- the parent and its children;
- the semantic diff from V1;
- the writer and the restore check for the namespace;
- the freeze's launched commands.

The namespace itself is not written yet. The freeze follows 5b's focused review.

**The modules:**

| Module | What it implements |
| --- | --- |
| `prospective_integration_corpus_v2_r1.py` (new) | The parent and entry point: the child registry, the scientific-closure binding, the semantic diff, the obligations, the parent, the report, the writer and the restore check |
| `prospective_r1_drift.py` (extended) | The parent as the fifteenth R1 module; the launch grammar's four commands; `recheck_environment` |
| `prospective_r1_launch.py` (extended) | The commands `build`, `freeze <dir>` and `restore <dir>` |

**The children** come from one registry. The parent binds each by the digest of its exact
canonical payload:
- **The thirteen R1 contracts,** one per module. A test derives the set from the modules' own
  public `*_contract` functions.
- **The scientific-closure binding:**
  - every bound file against `946e393` under the reviewed drift table, as verified now;
  - each R1 module's own file, the parent's included;
  - the runtime's frozen fields, as verified now, and no machine path;
  - the closure's values digests, as the launch verifies them.
- **The acceptance graph,** persisted whole as canonical compact JSON (Q60).
- **Its replay record,** and the closure matrix computed from that replay.
- **The semantic diff from V1.**
- **The acceptance obligations.**

**The semantic diff:**
- **V1's Stage-B gates** are compared with a frozen commitment transcribed into the parent,
  never with a second reading of V1. A test checks the commitment against V1's live authority and
  against V2's own transcription.
- **R1's metric layer** binds V1's live metric, universe and stop-taxonomy contracts and V1's
  classifier.
- **The owners' drift:** every bound file is its baseline or a reviewed drift-table entry. Only
  T2's four files are material, as F1's correction (Q15), so no scientific owner changed.
- **Every ruling Q1-Q60** is accounted for exactly once:
  - 52 that complete, scope, restate or bind, each naming the bound place that carries it, a
    child's key or an R1 module;
  - 8 that govern the work.

  The build also refuses a ruling that a bound child cites and the diff does not account for.
- **The scoped changes** are Q20, Q25 and Q41. The plan named the first two. Q41 applies through
  the same rule, `SETUP_DETECTOR_EVALUABLE_V1`, and the composition contract cites all three.
- **Any other change refuses the build.** The nine change families, as V2 counts them, are all
  zero.

**The obligations** are V2's six and the eight items F1-F5. Each names the bound children showing
it and a fact computed from them. The build refuses when any is unmet.

**The parent states:**
- the lineage:
  - V1's certified hash, recomputed live from V1's own module;
  - V2's failed hash, as lineage;
  - T1 to T2 to the ledger's genesis;
- status and certification as V2 states them;
- collection NOT AUTHORIZED, with what it needs;
- BTC-019 untouched and Epic T unchanged;
- the frozen Decimal context.

**The writer and the restore check:**
- **The writer** refuses any path that exists.
- **The restore check,** in order:
  1. exactly the expected 21 files, each a regular file;
  2. the parent reproduces its own digest;
  3. each persisted child is the one it binds;
  4. the report reproduces;
  5. the persisted acceptance graph is replayed itself;
  6. every file is regenerated from that replay and compared byte for byte.

**The launch:**
- `python -I -S -B <launcher> build`, `freeze <dir>` or `restore <dir>`. Each verifies the
  environment first, then runs `recheck_environment` after construction and after replay.
- **The re-check** covers the launch and guard, every bound file, the Decimal default, the
  owner-local contexts and every pin, the runtime, the loaded tree and every loaded module's file.
- **`freeze`** refuses an existing target before building.

**Results:**
- The in-process build takes 280 s and the restore 141 s.
- A launched `freeze` from the tree took 429 s. A launched `restore` from another working
  directory took 150 s.
- All three processes gave the same corpus hash, and the files were byte-identical.
- The hash moves with every bound file, so the frozen hash is recorded at the freeze.

**The stage-4b tables, regenerated:**
- the R1 modules, 15;
- R1's frozen imports;
- the reference inventory, now 304 names in 50 owner modules;
- the dynamic sites, 64, the launcher's updated.

The closure (113 modules) and the values are unchanged. Both EPIC Y guard lists name the parent.

**Design decisions, for the review:**
- **Values are verified at launch, not after construction.** Running the owners lets SQLAlchemy
  memoize its own private state on the bound tables, for example each `Table`'s `_cloned_set`.
  That changes four closure modules' values form within a launch, identically in every launch. The
  re-check after construction therefore leaves values out, and the closure binding records the
  digests the launch verifies.
- **The parent's name** is the brief's, outside the companions' `prospective_r1_` prefix.
  `check_r1_modules` adds it by name.
- **The launch grammar:** the interpreter's options, the launcher, one command and exactly its
  arguments. The launcher restates the command table, and `check_launch` refuses unless the two
  are equal. Every 4b refusal case still refuses.
- **Children are bound by the digest of their whole canonical payload.** The capture and ledger
  contracts carry no self-digest, and a child that carries one must also reproduce it.
- **Four rulings name an R1 module** rather than a contract key, since no contract states them:
  Q32, Q33, Q45 and Q53.
- **V2's hash is a literal.** R1 does not import V2, so V2 stays outside the closure. V1's hash is
  recomputed live.
- **The cheap checks run before the replay,** so a tampered child or parent refuses without one.

**Residual risks:**
- **The ruling statements are text.** Each is tied to its bound place by existence, and the set
  by citation coverage. Neither checks the meaning.
- **The obligation facts** are counts and equalities over bound children. Their strength rests on
  the replayed graph and the drift binding.
- **The corpus hash binds this machine's runtime,** through its frozen fields.
- **The residuals of stages 4b and 5a stand.**

**Tests.** `btc_predictor/tests/test_prospective_r1_stage5b.py` has 20 tests:
- the registry, the binding, and every child moving the parent, in any order;
- the lineage, the closure binding with no machine path, Q60's form, and the ambient Decimal
  context;
- the semantic diff:
  - its accounting of Q1-Q60;
  - a moved gate, a dropped ruling, an absent place, an unaccounted citation and an unlisted
    drift, each refused;
- the obligations, and an unmet one refused;
- the writer's refusals, and the restore's refusals for:
  - the file set;
  - a tampered child, parent or report, each before any replay;
  - a re-sealed graph, at its replay;
  - an indented graph, at the byte comparison;
- the launched freeze, a fresh process restoring it elsewhere, and the launched refusals;
- the launch grammar;
- D1's named test: the ETF lookback moved from five to six refuses the launched build;
- no namespace before the review.

**Commands run:**
- the stage-5b module: 20 passed (1,155 s);
- the stage-5a module: 34 passed (520 s);
- regression: stages 1-4, the runner, the diagnosis and the coverage modules, 506 passed (45 min);
- the stage-4b module: first 1 failed, 180 passed (328 s). The failure was an edit anchor, not
  behavior: the import-machinery test injects a use into `verify_environment` after its line
  `check_launch(root)`, and `recheck_environment` had the same line, so the anchor was no longer
  unique. That call now carries a comment, the test is unchanged, and the rerun gave 181 passed (329 s).
  The other runs came before that comment-only change.
- the stage-4b static checks (R1 modules, inventory, closure, pins): all OK.

**Next:** the focused Codex review of stage 5b, which also confirms S5A-R4-1's fix.

### POSTP1-001V2R1 stage 5b focused review (2026-12-30): FAIL

A new Codex session (`01a2c920`), at `32b1ba8`, recording the implementation `42f841b`.

**What holds:**
- **The parent:** nineteen children from one registry, each bound by its canonical payload's
  digest, and 21 namespace files.
  - V1's hash is recomputed live. V2's and T2's lineage hashes agree with their persisted
    definitions.
  - Collection is disabled. BTC-019 and Epic T are untouched.
- **The scientific closure:** all 112 baseline entries matched `946e393` independently. The
  verifier accepted 117 bound files, 15 R1 files and 113 values digests. Verifying the values at
  launch was judged defensible.
- **The semantic diff:** the gate commitment is independent, owner drift outside the reviewed
  table refuses, and all 60 rulings are enumerated.
- **The namespace (Q60):**
  - an existing target refuses, and so does a missing, extra or non-regular file;
  - the persisted graph itself is replayed;
  - a re-sealed payload cannot survive regeneration and the byte comparison.
- **The launch grammar** keeps stage 4b's interpreter-option rules. Valid commands verify before
  construction and recheck where the plan says.
- **Two fresh verifications** from different working directories gave identical manifests.

**The findings,** all CONFIRMED:

| Id | Severity | Finding |
| --- | --- | --- |
| S5B-1 | P1 | **The acceptance obligations can be met without their evidence.** Several facts are counts or names, not the relationship their obligation states. V2_1 lacks owner-specific warmup results tied to their histories. V2_2 lacks the completeness of qualifying and adverse observations. V2_3 lacks predecessor and transition relationships, and V2_4 a traversal of the root opening and active-stop membership. F2 lacks each family's revision selection, F3 quality derived from the evidence, F4c executed classifications, and F4d the references, states and inputs bound to each opportunity. With controlled records, the helper accepted all fourteen. |
| S5B-2 | P2 | **Q39 is understated.** V1's eligibility universe says an open, closed or missed track is deterministically `NOT_PERMITTED` for a new entry. Q39 lets a flat track that closed or missed a fill evaluate another entry. The diff calls it a completion, not a scoped change. |
| S5B-3 | P2 | **The collection requirement omits sufficiency governance.** V1, V2 and POSTP1-004's dependency all require governance reissued against the new corpus hash, with its own exact-hash review. |
| S5B-4 | P2 | **A direct build claims launch-verified values without a launch.** `_closure_binding` writes `D.VALUES_SHA256` under `values_sha256_verified_at_launch`. Outside a launch, `check_launch` refuses, yet the binding succeeds. |
| S5B-5 | P2 | **A malformed command fails untyped.** `freeze` with no directory exits 1 with a traceback, not exit 2 with the JSON refusal. The grammar test calls `_launched_directly` only. Filesystem errors while restoring are not converted to `CorpusRefused`. |
| S5B-6 | P2 | **The ruling places are incomplete in some cases.** Examples: Q26's amendment baseline is carried by the ledger's `epoch_rule`, which the diff does not name. Q8's geometry rule and Q47's later reviewed roster reach beyond the field named. The citation scan also skips mapping keys. |
| S5B-7 | P3 | **S5A-R4-1 is fixed only in part.** A lifecycle with every field present but `transitions` null passes on both tracks, although the owner's `restore_position_lifecycle` refuses it. `_stop_slot` checks the control state only after its early returns. The stop price and installer are used without a field-equality check against the state. |
| S5B-8 | P3 | **Some tests are narrower than their names.** The Decimal test reuses the computed replay, and the order test reverses only the parent's child mapping. No test re-seals an ordinary child or the parent independently, and the obligation test covers only V2_5. The pre-freeze test's change at the freeze needs recording. |

**Two owner questions:**
1. Is Q39 a scoped change, or should an authoritative interpretation show why it completes V1?
2. For V2_1, are the bound fixture definition and the regenerated histories enough evidence of
   exact persisted history under Q57? If so, the obligation must state and verify that tie.

### POSTP1-001V2R1 stage 5b owner rulings Q61-Q63 (2026-12-31)

The owner chose the recommended option on each:
- **Q61. Q39 is a scoped change to V1.**
  - **V1's literal rule:** an open, closed or missed track is deterministically `NOT_PERMITTED`
    for a new entry.
  - **Q39's scope:** a track that is flat after a close or a missed fill evaluates its next entry.
    The scope reaches the eligibility, action and sizing comparisons.
  - **The diff's scoped changes are now Q20, Q25, Q39 and Q41.** No code behavior changes.
- **Q62. The obligations are shown by witnesses computed at replay.**
  - The replay checks each obligation's relationship on the recomputed tracks and sources, and
    refuses when one fails.
  - The replay record holds the result. The restore check regenerates it and compares bytes.
  - The graph's persisted form stays Q60's.
- **Q63. Tier 1's chain-served records are V2_1's exact persisted history.** The obligation
  states and verifies that tie for each tier-1 daily decision and owner:
  - each warmup result is a typed owner result, not a Boolean;
  - it was computed from inputs bound to that decision's stage-4 record, whose selection digests
    come from the persisted chain.

### POSTP1-001V2R1 stage 5b review fixes (2026-12-31)

Each finding of the stage-5b focused review is fixed in its own commit, under owner rulings Q61-Q63:

| Id | Fix | What changed |
| --- | --- | --- |
| S5B-1 | `9efcd54` | **The obligations are shown by witnesses checked at replay (Q62, Q63).** The replay checks each relationship on the recomputed tracks and sources, refuses when it fails, and records the result in the replay record. Each obligation's check also ties the witness to what the persisted graph shows. |
| S5B-2 | `5da0269` | **Q39 is a scoped change (Q61).** Each scoped change (Q20, Q25, Q39, Q41) states V1's own rule and the comparisons it reaches. |
| S5B-3 | `fa5605c` | **Collection also needs sufficiency governance** reissued against this corpus hash, with its own exact-hash review. The parent states that none is issued here. |
| S5B-4 | `ecded4c` | **The values are stated only as a verified launch verified them.** `verify_environment` records them once every check passed, and `D.verified_values` refuses outside that launch. |
| S5B-5 | `d1a328a` | **A malformed command refuses typed:** exit 2 with the JSON refusal. A filesystem error while restoring is a `CorpusRefused`. |
| S5B-6 | `5da0269` | **Every place citing a ruling is one it names.** The citation scan reads keys as well as values. The places were audited, and Q26, Q8, Q47 and others were completed. |
| S5B-7 | `59fecce` | **Each stop slot's states are checked whole.** Every lifecycle goes through the owner's `restore_position_lifecycle`. The control state and its stop record are checked before any early return, and the stop must be the state's own, field for field. |
| S5B-8 | `9efcd54` | **The tests reach what their names say.** Each tier is constructed under another ambient Decimal context, and the chain inputs in reverse order. Re-sealed ordinary children and parents are tested, and so is every obligation and witness. |

**The witnesses (S5B-1),** per tier, in `prospective_r1_acceptance.py`:
- **V2_3, each chain.** Each entry reproduces its digest and names its predecessor's.
  - A state without a lifecycle is the frozen flat genesis, and a lifecycle never disappears.
  - Each lifecycle is the owner's own replay of its transitions. They extend the predecessor's, or
    begin afresh after a terminal state (Q39).
  - Each new transition is resolved at its slot by an engine event at its time, and each execution
    changing the lifecycle appends one. The open quantity is the lifecycle's.
- **V2_4, the stops.** Each slot's `STOP_ACTIVE_EVALUATION_SLOTS` membership is found by traversal:
  the control state in force an hour before holds a position, its stop and its installer. Each
  track's root opening is its first position's one accepted ENTER from a pre-position state.
- **F4c.** Every classified slot is classified again by V1's `classify_stop_event`, on the stop
  source's own reads, with both tracks' position states in force.
- **F4d.** Each paired sizing opportunity binds:
  - both entries at its decision;
  - each track's own reference bar and pre-slot state;
  - every input the source serves each track;
  - one shared input set and one configuration;
  - the notionals compared.
- **On tier 1, V2_1 (Q63).** At each daily decision:
  - every owner result is a typed result, never a Boolean;
  - each track's inputs are exactly those the chain source serves;
  - the shared rows are the stage-4 selections', whose censuses bind the decision's own receipt and
    plan, as the persisted stage-4 record names them;
  - the ETF days are the stage-4 record's.
- **On tier 1, V2_2, F2 and F3,** for every family at every daily decision:
  - **V2_2:** every scheduled key has one outcome, and every attempt the receipts admit is
    accounted for;
  - **F2:** the family's certified selector decided under the frozen Decimal context, as the
    census's own trace shows (`D.trace_owner_calls`). The liquidation census uses R1's own rule.
  - **F3:** each eligible key's outcome is derived again from its records' own verification.

**What they show:**

| Tier | Witness | Result |
| --- | --- | --- |
| Tier 1 | Chains | 49 links per track, no transitions (warmup) |
| Tier 1 | History | 288 owner results typed, all incomplete |
| Tier 1 | Censuses | 30 censuses, 493 of 493 attempts accounted for; usable, adverse, failed and unattempted outcomes all present |
| Tier 1 | Selectors | Each family's certified selector decided; the planted duplicate funding row refuses its scope |
| Tier 2 | Chains | 1,465 links per track; ENTER, four TRIMs and EXIT, each its engine event's |
| Tier 2 | Stops | 201 of 1,465 slots active by traversal |
| Tier 2 | Classifier | 201 reruns agreed |
| Tier 2 | Sizing | One sizing opportunity bound |

The witnesses add about 17 s to each replay.

**Rulings now accounted:** Q1-Q63. Q61 is a process ruling. Q62 and Q63 are completions, bound
by the acceptance contract's `witness_rule`, `witness_schema_version`, `certified_selectors` and
`persisted_history_rule`.

**The stage-4b tables,** regenerated: 311 names (S5B-7 and S5B-1's owner names). The 64 dynamic
sites and the closure are unchanged.

**The pre-freeze test.** `test_the_freeze_has_not_happened_before_its_review` is replaced at the
freeze by a test restoring the persisted namespace (S5B-8).

**Commands run:**
- **The stage-5b module: 24 passed.**
  - The first full run stopped on a test-scope issue. The semantic-diff test handed the diff its
    own product, whose citations the new place rule read. The diff now excludes its products.
  - The second run gave 23 of 24 (1,485 s). The diff checked the scoped-change table before the
    ruling accounting, so the dropped-ruling case refused with the other message. The accounting
    now comes first.
  - The three diff tests then passed (308 s).
- the stage-5a module: 34 passed (737 s);
- the stage-4b module: 181 passed (334 s);
- regression: stages 1-4, the runner, the diagnosis and the coverage modules, 506 passed (45 min);
- the stage-4b static checks (R1 modules, inventory, closure, pins): all OK.

**Next:** stage 5b re-review 1.

### POSTP1-001V2R1 stage 5b re-review 1 (2026-12-31): FAIL

In the same session, at `617f33d`, recording the fixes `d1a328a`..`9efcd54`.

**What holds:**
- Q61's scoped changes (Q20, Q25, Q39, Q41) and their scopes.
- The collection requirement (S5B-3).
- The launch-verified values (S5B-4).
- The malformed-command and restore-read refusals.
- The replay integration of the witnesses.
- The registry, lineage, canonical graph and byte reproduction.
- Both tiers recomputed and reproduced their recorded witnesses, and the isolated verifier passed.

**The findings,** all CONFIRMED:

| Id | Severity | Finding |
| --- | --- | --- |
| S5B-R1-1 | P1 | **V2_1's owner census is incomplete.** With one owner result removed from a decision, the witness still passed. The selection is checked by its census digest alone. The ETF days are compared by date, not by their windows. Shared inputs beyond the four derivative families rest on the shared digest. |
| S5B-R1-2 | P1 | **The census witness re-derives only eligible keys.** An `ELIGIBLE_USABLE` outcome changed to `ADVERSE` passed. The scope's completeness is the census's own. F2 shows the certified selector was called, but not that its result is the selection. The liquidation family's Q29 rule is not checked. |
| S5B-R1-3 | P1 | **V2_3 matches transitions to events by time only.** An entry event with another type, action and source still passed. A final state with cash and NAV of `"1"` passed. |
| S5B-R1-4 | P1 | **F4d accepts an unbound pre-slot state and another reference bar.** A pre-slot digest of zeros and a changed decision-bar close passed. |
| S5B-R1-5 | P2 | **The stop anchor is not checked against the traversed state.** The classifier rerun takes its stop, direction and identity from the anchor. |
| S5B-R1-6 | P2 | **The freeze's preflight is untyped.** A destination under an inaccessible directory exits 1 with `PermissionError`. The writer has the same issue in its first check. |
| S5B-R1-7 | P3 | **The outer position fields can contradict a valid lifecycle.** A `WATCH` lifecycle in a state declaring a quantity and a stop was accepted. |
| S5B-R1-8 | P3 | **The accounting guards have gaps.** A child citing process ruling Q60 in an unnamed place passed, and so did an empty scope entry for Q39. |

**Owner questions:** none.

### POSTP1-001V2R1 stage 5b owner ruling Q64 (2026-12-31)

**Q64. Fix, then bound the witnesses' depth,** as Q46 did for stage 3. The owner chose the
recommended option.
- **The fixes:** all eight findings.
- **The invariant:** each witness ties every field its obligation names, by exact identity, to the
  recomputed or re-read source record or to an owner's own rerun.
- **What it does not re-implement:**
  - an owner's internal logic;
  - R1's reviewed census and selection code from stages 1-4a: each family's scope derivation, a
    selector's ordering, R1's Q29 liquidation rule.

  The drift binding (F5) and those stages' reviews cover them.
- **The re-review** judges the witnesses against this invariant. Anything deeper is recorded as a
  residual.

### POSTP1-001V2R1 stage 5b re-review 1 fixes (2026-12-31)

Each finding is fixed under Q64's invariant. Each witness ties every field its obligation names, by
exact identity, to the recomputed or re-read source record or to an owner's own rerun.

| Id | Fix | What changed |
| --- | --- | --- |
| S5B-R1-1 | `5932c1c` | **V2_1's history is tied whole.** At each tier-1 daily decision and for each track, the composition's owner census is checked. The 48 core owners must be present, and each conditional group (trend, structure, the higher-low trigger, sizing) present whole or absent, its absence explained by the decision's own causes or by no selected setup. Each selection is compared with its persisted stage-4 record, every field. So are the current and fixed ETF records, and the ETF days' windows from the persisted records. Every shared input is tied to its re-read origin: the derivative rows, market caps, CVD, liquidation percentile, Bitstamp volume, spot bars and reference availability. |
| S5B-R1-2 | `5932c1c` | **Every key's outcome is derived again,** whatever the outcome, from its own attempts. Those attempts are the in-scope ones the receipts admit claiming the key, judged by the family's own verification of each record. Each selected record is a usable record of the scope. Whether the certified selector's result is the selection rests on R1's reviewed selection code (Q64). |
| S5B-R1-3 | `5932c1c` | **Each new transition is one engine event's own,** by type, time and source, and for a fill by price and quantity. Each event changing the lifecycle appends one. A slot without its bar carries its predecessor's state whole. Elsewhere the NAV is the cash plus the position marked at the bar's close by the owner's own `unrealized_pnl`. The cash is the predecessor's after the slot's own events, from each event's recorded economics: a fill's fee, a trim's realized P&L, an exit's gross, funding's cost. Every slot of both tiers reconciles exactly. |
| S5B-R1-4 | `5932c1c` | **Each sizing opportunity binds the reference bar the source serves,** compared whole. It also binds the pre-slot state record the composition read: the chronology holds each decision's record beside its entries, outside its hashed record. Its digest is the decision's, and its NAV and lifecycle are the track's own state there. |
| S5B-R1-5 | `5932c1c` | **Each active slot's anchor is the traversed state's own:** its stop, direction, installer, track, digest and recomputed identity. The classifier rerun takes them from the traversal, never from the anchor. |
| S5B-R1-6 | `537c17b` | **The freeze's preflight and the writer's first check refuse typed** when the destination cannot be examined. |
| S5B-R1-7 | `b8f6b25` | **A state's position fields are its lifecycle's own:** the quantity, the stop while open, the average entry price and the installer (`X.position_fields_match`). All 3,028 recomputed states with a lifecycle satisfy it. |
| S5B-R1-8 | `3a8859b` | **No bound child cites a process ruling,** and each scoped-change entry is exactly a non-empty V1 rule and scope. |

**Rulings accounted:** Q1-Q64. Q64 is a process ruling.

**The witnesses now show:**

| Tier | Witness | Result |
| --- | --- | --- |
| Tier 1 | Keys | 527 keys derived again; 336 selections identified as usable records of their scope |
| Tier 1 | Shared inputs | 42 ties |
| Tier 1 | Owner censuses | 6 |
| Tier 1 | Cash and NAV | Every slot reconciled; the late control hour's state carried |
| Tier 2 | Cash and NAV | All 1,465 slots per track reconciled; 6 transitions per track identified with their events |
| Tier 2 | Anchors | 201 verified |
| Tier 2 | Sizing | One opportunity bound, with its pre-slot state and bar |

The witnesses take about 9 s on tier 1 and 13 s on tier 2.

**The stage-4b tables,** regenerated: 313 names in 51 owner modules (the owner's `unrealized_pnl`
and the lifecycle events). The 64 dynamic sites and the closure are unchanged.

**The residuals Q64 names:**
- each family's expected scope is the census's own, from R1's reviewed scope derivation;
- that each certified selector's result becomes the selection rests on R1's reviewed selection
  code;
- the liquidation selection is R1's reviewed Q29 rule;
- the engine's internal accounting is the owner's own. The witnesses reconcile every recorded
  cash and NAV value with the events' own economics and the owner's mark.

**Commands run:**
- **The stage-5b module: 25 passed (1,530 s).**
  - The first full run gave 24 of 25 (1,538 s). The uncounted-ruling cases still named Q64,
    which is now a counted process ruling, so the diff refused them as a process citation.
    They now name the first ruling past the count, and a key citing Q64 refuses as a process
    citation. That test then passed alone (315 s).
- the stage-5a module: 34 passed (737 s);
- the stage-4b module: 181 passed (336 s);
- regression: stages 1-4, the runner, the diagnosis and the coverage modules, 506 passed (45 min);
- the stage-4b static checks (R1 modules, inventory, closure, pins): all OK;
- the witness probes on both tiers: every obligation met, at the counts above.

**Next:** stage 5b re-review 2.

### POSTP1-001V2R1 stage 5b re-review 2 (2026-12-31): FAIL

In the same session, at `f521ac5`, recording the fixes `537c17b`..`5932c1c`. It judged the
witnesses against Q64's invariant.

**What holds:**
- S5B-R1-4 (the sizing bar and the pre-slot state), S5B-R1-5's anchor, and S5B-R1-6..8.
- Every key's outcome derived again; the owner census, the full selection records, the ETF windows
  and the shared inputs' origins.
- The pre-slot records beside the chronology's entries, bound by the decision's digest.
- Q60's persisted graph form, and Q1-Q64 accounted.
- Both tiers recomputed and reproduced their recorded witnesses, and the isolated verifier passed.

**The findings,** all CONFIRMED:

| Id | Severity | Finding |
| --- | --- | --- |
| S5B-R2-1 | P1 | **A selection is identified by its key, not its record.** A key found usable adds every record its attempts claim to the usable set. A record available only after the decision, substituted for the selected one, passed. |
| S5B-R2-2 | P2 | **The persisted ETF publication days are no longer compared.** A stage-4 record resealed with an empty day list passed. |
| S5B-R2-3 | P2 | **Transition identity is not exact as a class.** A trailing stop's transition names the selected structure, which the engine's event carries in its evidence, not in its source id: a correct `STOP_MOVE` refuses. An entry event carrying the action `TRIM` passed, and so did a slot marked absent whose bar the source serves. |
| S5B-R2-4 | P2 | **The classifier's inputs are not all tied.** The rerun takes the first divergence time from the presented classification, and the input evidence's digest is not recomputed from its payload. |

**Owner questions:** none. Q64 governs the fixes.

**The residuals Q64 names** are retained: expected-scope derivation, selector ordering and Q29, the
owners' internal logic, and Q57's limit on tier 1.

### POSTP1-001V2R1 stage 5b re-review 2 fixes (2026-12-31)

Each finding is fixed under Q64's invariant, in `fe9c0ea`.

| Id | What changed |
| --- | --- |
| S5B-R2-1 | **A selection is identified record by record.** Deriving a key's outcome again also gives its usable records: each native record that the family's own verification finds is the key's, available by the decision and usable. Each selected record must be one of those. A key's other records no longer stand in for it. |
| S5B-R2-2 | **The persisted stage-4 record is its origin's, every field.** Its publication days are the days of the decision's re-derived windows. Its ETF audit is the audit's own (none when the plan has ETF entries). Its fields, schema and digest are exact, and the records are exactly one per daily decision. |
| S5B-R2-3 | **Each transition is its event's own, by the kind's own identity.** Every kind carries the engine's own action for its type. A fill names its execution: the transition's source is the event's source, the execution id and the execution's feature. A trailing stop names the structure its result selected, as the trailing-stop owner records it: the evidence's `structure_id`, at the result's stop, the result having advanced, with the owner's feature id. A slot is marked absent exactly when the source serves no bar for its hour. |
| S5B-R2-4 | **The classifier's inputs are all tied.** The first divergence is derived from the traversed states, by the metric layer's own rule, never read from the classification. The recorded reads are compared whole with the source's own, not by their digest alone. |

**The tests** add the review's cases, each refusing:
- a usable key's other record, available only after the decision, named as the selection (its own usable record passes);
- a resealed stage-4 record with empty publication days, another audit, or an extra field, and a decision without its record;
- an entry event carrying another action or another execution;
- an absent slot whose bar the source serves, and a present one whose bar it does not;
- a trailing-stop event naming another structure or stop, or not advanced, or with another action. The correct relationship, built by the lifecycle owner, passes;
- a recorded first divergence the traversal does not give, and recorded reads changed with their digest kept.

Each fix was undone in turn in a scratch worktree, and the witness test then failed at that fix's own case. R2-1, R2-2, R2-3's absent bar and both R2-4 cases no longer refused. R2-3's action case was refused only at the next slot's link, not as its own event. The correct trailing stop was refused.

**The witnesses** reproduce their counts on both tiers. Tier 1: 527 keys derived again, 336
selections identified, 42 shared ties, 6 owner censuses. Tier 2: 6 transitions per track
identified, 201 anchors and classifier reruns, one sizing opportunity bound.

**The stage-4b tables,** regenerated: 314 names in 51 owner modules (the trailing-stop owner's
feature id). The 64 dynamic sites, the R1 imports and the closure are unchanged.

**Commands run:**
- the witness-mutation test alone: 1 passed (190 s); then each fix undone in turn in a scratch
  worktree: 7 runs, each 1 failed at its own case (about 3 min each);
- the stage-5b module: 25 passed (1,547 s);
- the stage-5a module: 34 passed (736 s);
- the stage-4b module: 181 passed (332 s);
- regression: stages 1-4, the runner, the diagnosis and the coverage modules, 506 passed (44 min);
- the stage-4b static checks (R1 modules, inventory, closure, pins): all OK;
- the witness probes on both tiers: every obligation met, at the counts above.

**Next:** stage 5b re-review 3.

### POSTP1-001V2R1 stage 5b re-review 3 (2026-12-31): PASS

In the same session, at `2dced10`, recording the fix `fe9c0ea`. It judged the witnesses against
Q64's invariant.

**Findings:** none, P0-P3.

**What holds:**
- S5B-R2-1: each selected record is verified on its own as its key's, available by the decision
  and usable. The late-record substitution refuses.
- S5B-R2-2: the stage-4 record's selections, ETF identities, publication days, audit, schema and
  digest, and one record per daily decision.
- S5B-R2-3: each event's type, action, time and execution; a trailing stop's structure and stop;
  the bar marking against the re-read source.
- S5B-R2-4: the first divergence from the traversed states; the recorded reads compared whole.
- The earlier witness fixes, the parent's obligations, the replay and Q60's persisted form, the
  chronology and the metric layer, and stages 1-4b on the checked paths.
- The new tests exercise their refusal predicates, and the positive controls the valid
  relationships.

**Checks it ran:** the isolated verifier (117 bound files, 15 R1 files, 113 values digests); the
witness-mutation test, 1 passed (192 s); seven focused stage-2, 4b and 5b tests, 7 passed (28 s);
its own late-record, transition, bar-marking and classifier-input checks; the semantic diff (Q1-Q64,
the four scoped changes, every unapproved count zero); the registry (19 children, 21 files); and
V1's certified hash, reproduced.

**The residuals Q64 names,** none blocking:
- expected-scope derivation, selector ordering and Q29 rest on their reviewed code;
- the owners' scientific and accounting logic rests on the drift and runtime bindings;
- the tier-1 fixture holds liquidation capture failures but no selected liquidation revisions.
  A fixture exercising an unusable governing revision under Q29 would need its selection identity
  told apart from its usability;
- Q57's limit: metric inclusion is shown on the evaluable tier.

**Owner questions:** none.

**Stage 5b's focused review is complete.** Next: the freeze writes
`prospective_evidence/prospective_integration_corpus_v2_r1/`; a test restoring the persisted
namespace replaces the pre-freeze test; the corpus hash is recorded; then the exact-hash xHigh
review of the frozen whole. Collection remains NOT AUTHORIZED.

### POSTP1-001V2R1 stage 5b freeze (2026-12-31)

After stage 5b's focused review passed, the launched freeze wrote the namespace at `6fb4ba5`:
`python -I -S -B btc_predictor/research/prospective_r1_launch.py freeze
prospective_evidence/prospective_integration_corpus_v2_r1`. The namespace is committed in
`4d27ee5`.

**The corpus hash** (the protocol's `record_sha256`):
`2b2d0a222f67977057f5eb5c94ceebb77e11730c87297bc37ef1d1110650c7b9`.
The environment manifest is `484f87289f5e823ba46be0e128a401765e40831b84bdf673d6dee885d087bbf0`.

**The namespace** holds 21 files, 3.6 MB:
- the 19 children, the acceptance graph as canonical compact JSON (Q60) and the others indented;
- the protocol definition;
- the report.

It holds no machine path. Its status is `FROZEN_PRE_DATA_CORRECTED_PARENT_V2_R1_AWAITING_EXACT_HASH_XHIGH_REVIEW`,
`NOT_CERTIFIED_PENDING_INDEPENDENT_EXACT_HASH_XHIGH_REVIEW`, and collection is NOT AUTHORIZED.

**Checks:**
- the freeze built the corpus, wrote it, restored it from the namespace and printed the hash
  (491 s);
- a fresh launched process in another working directory restored the same hash and manifest
  (177 s);
- the pre-freeze test is replaced by `test_the_persisted_namespace_restores_to_the_frozen_corpus`.
  A launched process restores the committed namespace, replaying its persisted acceptance graph. It
  must hold exactly the expected files, at the frozen hash, the corpus the module builds: 1 passed
  (489 s).

**Full suite 29,** at the freeze record (`4004271`): 10,521 passed, 3 skipped, 1 xfailed, 0 failed
(10,991.99s). That is suite 28's 10,496 plus the 25 stage-5b tests. It is the first full run with the
frozen namespace in the evidence tree.

**Next:** the exact-hash xHigh review of the frozen whole (POSTP1-002V2R1), in a fresh Codex
session at this record.

### POSTP1-002V2R1 exact-hash review 1 (2026-12-31): FAIL

A fresh Codex session (xHigh), at `086aab5`, the suite-29 record, judged the frozen whole.

**What holds:**
- **The exact hash.** Recomputed from the committed bytes it is
  `2b2d0a222f67977057f5eb5c94ceebb77e11730c87297bc37ef1d1110650c7b9`, the frozen hash, and the
  environment manifest is `484f8728...6dee885d087bbf0`.
  - Each of the 19 children moves the parent.
  - The 117 bound files and the 15 R1 module digests verify.
  - A changed R1 module byte moves the parent.
  - The seven drift mutation controls refuse.
- **Reproduction.** Each of these gave the frozen hash and manifest:
  - a launched freeze in scratch (538 s);
  - a fresh launched restore of the committed namespace from another directory (198 s);
  - a launched build (359 s).

  All 21 files are byte-identical, and the altered ambient Decimal context test passed.
- **Isolation.**
  - The V1, V2, T1, T2 and R1 namespaces are byte-identical to their frozen commits.
  - The six differences from `946e393` are the reviewed drift table's.
  - Nothing under `data/`, `research_artifacts/`, BTC-019 or a frozen EPIC Y path changed.
  - R1 imports no EPIC Y module.
- **The statements:** status, certification, lineage, collection NOT AUTHORIZED, BTC-019 and
  Epic T.
- **The residuals** Q46, Q55-Q57 and Q64 are correctly bounded, and none blocks.
- **The semantic diff** accounts for each of the 64 rulings once, and the nine unapproved change
  counts are zero.
- **The acceptance criteria:** 8/8 metrics reproduced; V2_4, V2_6, F1, F2 and F5 pass.
- **Tests:** 22 focused tests passed, the witness-mutation test among them.

**The findings,** all CONFIRMED:

| Id | Severity | Finding |
| --- | --- | --- |
| XR1-1 | P1 | **Q63's persisted history is not in the namespace.** The graph holds the stage-4 summaries, the chronology heads and counts, the metric projections and the witness summaries. It does not hold the receipts, attempts, native records, censuses, daily decision records or chronology entries. The restore regenerates them from the fixture code, and the witnesses run on the regenerated source. The reviewer reads Q63 as requiring those records persisted. The predecessor, selection and sizing digests do not resolve inside the namespace. |
| XR1-2 | P1 | **The acceptance receipt chain supplies its own authorized head.** `_chain_receipts` passes the chain's computed head as `authorized_head_sha256`. R3-1's design makes the acceptance head a frozen constant of the fixture, so a consistently rehashed substitute prefix refuses. The verifier enforces a supplied head, as stage 1's test shows, but the frozen path never exercises it. |
| XR1-3 | P2 | **The regime evidence omits the raw and smoothed scores.** V1's regime contract persists them beside the categorical comparison. R1's projection keeps only the classification and its completeness. |

**One more, found while verifying XR1-3:**

| Id | Severity | Finding |
| --- | --- | --- |
| XR1-4 | P2 | **The trade-action evidence omits V1's reproduction evidence.** V1's trade-action contract lists its `reproduction_evidence`: the lifecycle state before, the lifecycle event, the state after, the tranches, the active stop and the NAV. R1's projection keeps the envelope only. The reviewer did not report it. It is XR1-3's class. |

**XR1-1 and the rulings.**
- **Q63 answered the stage-5b question:** "are the bound fixture definition and the regenerated
  histories enough evidence of exact persisted history?"
- **Q62 kept Q60's persisted form** for the graph.
- **The reviewer's reading reverses that,** so XR1-1 is put to the owner (Q65). XR1-2..4 follow the
  final design and V1's contracts, and need no ruling.

**What persisting would cost,** measured at this record:

| Records | Size |
| --- | --- |
| Tier 1's chain history, about 0.6 MB in all | the plan 4 KB, the native records 106 KB, the attempts 139 KB, the receipts 45 KB, the stage-4 records 7 KB, and each track's 49 chronology entries 137 KB |
| Tier 2's chronology entries | about 21 MB, of which the 62 daily decision records per track are 7 MB |

Every fix changes the corpus, so R1 is refrozen and its new hash is reviewed again. Collection
remains NOT AUTHORIZED.

### POSTP1-002V2R1 owner rulings Q65-Q66 (2027-01-01)

The owner chose the recommended option on each.

- **Q65. Both tiers' records are persisted in the namespace (XR1-1).** This reverses Q63's
  reading, that the regenerated chain-served records are the persisted history. It also reverses
  Q62's "the graph's persisted form stays Q60's" for these records.
  - **Tier 1 persists its chain history:** the capture plan, the receipts, the attempts and the
    native records. Beside them it persists what they give: the censuses, the ETF decision records,
    each decision's inputs, and both chronologies' entries and pre-slot states.
  - **The restore builds tier 1's source from that persisted history.** It verifies the receipts
    against the frozen authorized head (XR1-2) and replays. The recomputed records must equal the
    persisted ones, byte for byte.
  - **Tier 2 persists both chronologies' entries and pre-slot states.** Its replay must reproduce
    them, byte for byte.
  - The graph keeps Q60's form: canonical compact JSON. The persisted records are new children in
    the same form.
- **Q66. Tier 2 also persists the input records its paired sizing opportunities bind (F4d),**
  not all its inputs.
  - **Why it came up:** the measurements behind Q65's option covered tier 2's entries (about 21
    MB), not its input records.
  - **Tier 2's input records** total about 600 MB, because each decision's shared record carries
    2.5 years of hourly rows. Deduplicating leaves 11.6 MB of unique rows, with 6.2 million
    references.
  - **Its one sizing opportunity binds** two track-input records (0.28 MB each) and one shared
    record (8.9 MB).
  - **The residual:** tier 2's other input digests resolve only by rerunning its closed-form
    market (Q57).

**Rulings now accounted:** Q1-Q66. Q65 and Q66 are completions, bound by the acceptance
contract's persisted-history rule.

### POSTP1-002V2R1 review 1 fixes (2027-01-01)

Each finding is fixed in its own commit, under owner rulings Q65-Q66:

| Id | Fix | What changed |
| --- | --- | --- |
| XR1-2 | `b4fad54` | **Tier 1's receipt chain verifies against a frozen authorized head (R3-1).** The head is the constant `CHAIN_AUTHORIZED_HEAD_SHA256`, `1cf3aba7...28c3bdd5`, and the acceptance contract binds it. A substitute prefix with one attempt dropped and every receipt rebuilt consistently refuses against it. |
| XR1-3 | `75a5255` | **The regime evidence holds the raw and smoothed scores,** exactly each decision record's. They sit beside the compared label and are never compared; the metric layer contract states it. |
| XR1-4 | `610c1d3`, `643b90a` | **Each daily slot carries V1's trade-action reproduction evidence,** per track, beside the compared envelope: the decision's own state, the envelope's lifecycle events, and the state once every intent the decision issued has ended. Each state has its tranches, active stop and NAV. Under Q42 a decided intent executes after its decision, so "after" is the later entry recording its end: a stale or expired hand-off, an execution expiry, a dropped ADD's follow-up, or the engine's ending event, matched by the intent's source id. Q42 names the rule's place. |
| XR1-1 | `493accf` | **Both tiers' records are persisted, and tier 1 replays from its persisted history (Q65, Q66).** |

**XR1-1, the persisted records.** Four new children, in the graph's canonical compact form:

| Child | Holds | Size |
| --- | --- | --- |
| `acceptance_history_chain_path` | Tier 1's captured history: the plan, 49 receipts, 318 attempts and 219 native records. What it gives at the three daily decisions: 30 censuses, 3 ETF decision records, 6 track and 3 shared input records. Both chronologies whole: 49 entries each and their pre-slot states. | 1.1 MB |
| `acceptance_history_evaluable_control` | Tier 2's control chronology whole: 1,465 entries and 62 pre-slot states | 11.2 MB |
| `acceptance_history_evaluable_candidate` | Tier 2's candidate chronology whole: 1,465 entries and 61 pre-slot states | 10.8 MB |
| `acceptance_history_evaluable_sizing_inputs` | The input records of tier 2's one paired sizing opportunity | 9.5 MB |

- **A native record persists losslessly:** each field in its record's order, as `[name, type,
  canonical text]`. V1's record digest does not tell a Decimal from its text, so each record must
  also be its family owner's own record, field for field and type for type.
- **The captured form is canonical:** the attempts and the native records each in digest order.
- **The replay builds tier 1's source from the persisted history alone:**
  - the receipts verify against the frozen authorized head;
  - the attempts are exactly the ones the receipts admit;
  - the native records are exactly the ones the attempts name.

  Every record the replay recomputes must equal its persisted one. A test removes the fixture's
  captures and tier 1 still replays.
- **Every digest a tier names resolves inside its persisted records:** tier 1's 493, tier 2's
  3,443. The exception is tier 2's 242 input digests outside the sizing opportunity, which
  resolve only by rerunning its closed-form market (Q66).
- **The obligations tie the persisted records:** V2_1 (tier 1 ran on its persisted history under
  the frozen head, with every decision's inputs), V2_2 (the persisted attempts and censuses),
  V2_3 (the persisted entries of both tiers) and F4d (the sizing inputs persisted).
- **The semantic diff** accounts for Q1-Q66. Q65 and Q66 are completions, bound by the acceptance
  contract's `persisted_history_rule`, `persisted_children` and `history_schema_version`.
- **The parent** binds 23 children. The graph and the four persisted records are canonical
  compact JSON; the others stay indented.
- **The stage-4b tables,** regenerated: 318 names in 51 modules (XR1-4 reads four engine statuses).

**Tests:** at `493accf`, stage 5a 42 (988 s): the 34 before, plus the frozen chain head, the
regime scores, the trade-action evidence and five persisted-record tests. Stage 4b 181 and the
regression set 506 (stages 1-4 and the V1 runner, diagnosis and coverage modules). At the refreeze
`c930cfb`, the full stage-5b module: 25 (1,906 s).

**Next:** the refreeze below, then full suite 30 and re-review 1.

### POSTP1-002V2R1 refreeze (2027-01-01)

After the review-1 fixes, the launched freeze wrote the namespace at `493accf`:
`python -I -S -B btc_predictor/research/prospective_r1_launch.py freeze
prospective_evidence/prospective_integration_corpus_v2_r1`. The old namespace was moved aside
first, since the writer refuses an existing directory. The new namespace is committed in
`c930cfb`.

**The corpus hash** (the protocol's `record_sha256`):
`1d96c72b075e3dd2d5a202a4c4c10cf42131c73c10043cab00e9971a915ecc19`.
The environment manifest is `b2bbabbf65246a62dfc61c8a99b6fba9f553743ad038d5fcf975a16e2f5721bd`.
The reviewed hash `2b2d0a22...0650c7b9` is superseded.

**The namespace** holds 25 files, 36.3 MB:
- the 23 children: the acceptance graph and the four persisted records as canonical compact
  JSON (Q60, Q65), the others indented;
- the protocol definition;
- the report.

It holds no machine path. Its status is unchanged:
`FROZEN_PRE_DATA_CORRECTED_PARENT_V2_R1_AWAITING_EXACT_HASH_XHIGH_REVIEW`,
`NOT_CERTIFIED_PENDING_INDEPENDENT_EXACT_HASH_XHIGH_REVIEW`, and collection is NOT AUTHORIZED.

**Checks:**
- the freeze built the corpus, wrote it, restored it from the namespace and printed the hash
  (542 s);
- a fresh launched process in another working directory restored the same hash and manifest
  (200 s);
- `test_the_persisted_namespace_restores_to_the_frozen_corpus` pins the new hash. The full stage-5b
  module: 25 passed (1,906 s).

**Full suite 30,** at the refreeze record (`568f24a`): 10,529 passed, 3 skipped, 1 xfailed, 0
failed (11,393.00s). That is suite 29's 10,521 plus the eight new stage-5a tests.

**Next:** re-review 1 of POSTP1-002V2R1 in the same Codex session, at this record. Collection
remains NOT AUTHORIZED.

### POSTP1-002V2R1 exact-hash re-review 1 (2027-01-01): FAIL

The same Codex session (xHigh), at `9e11320`, judged the refrozen whole.

**What holds:**
- **The exact hash.** Recomputed from the committed bytes it is
  `1d96c72b075e3dd2d5a202a4c4c10cf42131c73c10043cab00e9971a915ecc19`, with the manifest
  `b2bbabbf...5f2721bd`.
  - All 23 child digests reproduce, and a change to each, the four new children included, moves
    the parent.
  - A launched freeze (584 s), a fresh launched restore from another directory (221 s) and a
    launched build (383 s) each gave the hash and manifest, and all 25 files are byte-identical.
  - The altered ambient Decimal replay gave an identical graph, histories and witnesses.
- **XR1-2 is fixed.** All 49 receipts were recomputed; the head is the frozen constant and the
  contract's, and the rehashed substitute history refuses.
- **XR1-3 is fixed.** All 120 included regime comparisons hold their decisions' raw and smoothed
  scores and classifications.
- **Isolation, the statements and the residuals** are unchanged from review 1. All 66 rulings are
  accounted for, and Q66's 242 rerun input digests are correctly bounded.
- **Tests:** 26 focused tests passed, the eight new stage-5a tests among them.

**The findings,** all CONFIRMED:

| Id | Severity | Finding |
| --- | --- | --- |
| XR1-R1-1 | P1 | **XR1-1 remains incomplete: five record digests the persisted records name do not resolve inside them.** Tier 1's three liquidation-day records (`liquidation_percentile.current_day_sha256` of its shared inputs), its synthetic ETF roster (`roster_sha256` of its ETF decisions, still built from the fixture's funds inside the source), and the flat genesis state (`control_state_sha256` of each tier's first stop slot). The resolution witness checks chosen relationships, not every reference. |
| XR1-R1-2 | P2 | **XR1-4: the reproduction evidence misstates when an intent resolves.** `resolved_at` is the resolving bar's start. Under Q42 the engine records an execution at the bar's close, so all ten resolved intents are an hour early; the test pins the bar start. |
| XR1-R1-3 | P3 | **A malformed native type tag escapes the typed refusal.** A JSON array or object as the tag raises a `TypeError`, so a launched restore exits 1 with a traceback, not the typed exit 2. The record is still refused. |

**Owner questions:** none. Q42, Q65 and Q66 cover the corrections. Every fix changes the corpus,
so R1 is refrozen and re-reviewed. Collection remains NOT AUTHORIZED.

### POSTP1-002V2R1 re-review 1 fixes (2027-01-01)

Each finding is fixed in its own commit, under Q42, Q65 and Q66:

| Id | Fix | What changed |
| --- | --- | --- |
| XR1-R1-3 | `060f5c7` | **A malformed persisted history is a typed refusal.** A native field's type tag must be a string before it is looked up. As a class, the chain history's checks sit behind one boundary, where any structural error becomes a typed refusal, so a launched restore exits with the typed corpus refusal. |
| XR1-R1-2 | `a7eb2b9` | **An intent resolves at the time its owner records (Q42).** The engine's event at its own `occurred_at`, a bar's close; a dropped ADD's follow-up at its own `resolved_at`; a hand-off or an execution expiry at the slot's decision time. The metric layer contract states it. The test ties every engine-ended intent to its event's time. |
| XR1-R1-1 | `a610256` | **Every digest a tier names resolves inside its persisted records.** |

**XR1-R1-1, the records now persisted:**
- **Tier 1's synthetic ETF roster,** in the captured history. The source reads its funds from the
  persisted roster, which must be exactly its owner's own record.
- **Tier 1's three fixed liquidation days,** beside the other derived records, with each day's
  own census of its 24 hours at its origin. Each census is rerun by its owner and tied to the
  digest its day names.
- **The frozen flat state before the genesis,** beside each chronology of both tiers. Each
  tier's first stop slot names it.

**XR1-R1-1, as a class: the reference census.** The resolution witness walks every digest held as
a value in every field of the tier's graph record and persisted records, at any depth. A
digest-shaped mapping key is not classified itself (XR1-R2-1, accepted at this hash; see the
owner decision below). A closed table classifies
each field:

| Class | Must |
| --- | --- |
| a record | be held inside the tier's persisted records or its graph record |
| a child | be the digest of a child the parent binds (the acceptance and metric layer contracts) |
| a bound value | be its owner's: the strategy configuration, V1's metric contracts, the calendar ledger's genesis entry, head and definition, the reference identities, and the roster citation's retrieved document |
| an identifier | nothing: it names no record (slot, event, scope-key and stop identities) |

On tier 2, the two input fields outside the sizing opportunity count as resolved by Q66's rerun. A
field holding a digest the table does not classify refuses. The census runs after the named
relationships.

| Tier | Records | Bound | Child | Identifiers | Rerun (Q66) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tier 1 | 1,974 | 74 | 1 | 1,098 | 0 |
| Tier 2 | 8,160 | 531 | 1 | 5,787 | 242 |

The parent's V2_1 ties the liquidation days and no tier-1 rerun. V2_3 ties the census, with tier
2's reruns exactly Q66's input digests.

**Each fix undone fails its own case,** in a scratch worktree:
- without the liquidation days, the witness refuses `current_day_sha256` `521d16de...`, the
  review's example;
- without the genesis state, the first stop slot's `control_state_sha256`;
- without the census, a history missing its liquidation days passes the witness;
- with the source ignoring the persisted roster, the roster test fails;
- with the event's bar start in place of its `occurred_at`, the trade-action test fails;
- without the tag check, or without the boundary, the untyped `TypeError` escapes.

**Tests:** at `a610256`, stage 5a 43 (1,007 s): the 42 before, plus the malformed-history test; the new persisted-record, census, roster and timing cases sit in the existing tests. Stage 4b 181 (340 s) and the regression set 506 (2,675 s; stages 1-4 and the V1 runner, diagnosis and coverage modules). At the refreeze `31b2956`, the full stage-5b module: 25 (1,902 s).

**Next:** the refreeze below, then full suite 31 and re-review 2.

### POSTP1-002V2R1 refreeze 2 (2027-01-01)

After the re-review-1 fixes, the launched freeze wrote the namespace again at `a610256`:
`python -I -S -B btc_predictor/research/prospective_r1_launch.py freeze
prospective_evidence/prospective_integration_corpus_v2_r1`. The old namespace was moved aside
first, since the writer refuses an existing directory. The new namespace is committed in
`31b2956`.

**The corpus hash** (the protocol's `record_sha256`):
`6ca0c63cf96edceca2a1e4f530e8bc43b6cecaa6bf33c22a97434f2b6be249fc`.
The environment manifest is `ece983914b4cb75cdb341ab0d28f3a552da75ab44bd03f4c93b5208a8452e85f`.
The hash `1d96c72b...915ecc19` of the first refreeze is superseded.

**The namespace** holds 25 files, 36.3 MB:
- the 23 children: the acceptance graph and the four persisted records as canonical compact
  JSON (Q60, Q65), the others indented. The tier-1 chain history now carries the synthetic ETF
  roster, the liquidation days, their censuses and the genesis state; each tier-2 chronology
  carries the genesis state;
- the protocol definition;
- the report.

It holds no machine path. Its status is unchanged:
`FROZEN_PRE_DATA_CORRECTED_PARENT_V2_R1_AWAITING_EXACT_HASH_XHIGH_REVIEW`,
`NOT_CERTIFIED_PENDING_INDEPENDENT_EXACT_HASH_XHIGH_REVIEW`, and collection is NOT AUTHORIZED.

**Checks:**
- the freeze built the corpus, wrote it, restored it from the namespace and printed the hash
  (539 s);
- a fresh launched process in another working directory restored the same hash and manifest
  (199 s);
- `test_the_persisted_namespace_restores_to_the_frozen_corpus` pins the new hash. The full stage-5b
  module: 25 (1,902 s).

**Full suite 31,** at the refreeze-2 record (`d82126b`): 10,530 passed, 3 skipped, 1 xfailed, 0
failed (11,477.24s). That is suite 30's 10,529 plus the new stage-5a test.

**Next:** re-review 2 of POSTP1-002V2R1 in the same Codex session, at this record. Collection
remains NOT AUTHORIZED.

### POSTP1-002V2R1 exact-hash re-review 2 (2027-01-01): PASS WITH NON-BLOCKING FINDINGS

The same Codex session (xHigh), at `3084a3a`, judged the corpus refrozen in `31b2956`.

**What holds:**
- **The exact hash.** Recomputed from the committed bytes it is
  `6ca0c63cf96edceca2a1e4f530e8bc43b6cecaa6bf33c22a97434f2b6be249fc`, with the manifest
  `ece98391...8452e85f`.
  - All 23 child bindings reproduce, and a change to each child moves the parent. Through the
    scientific closure binding, so does a change to each of the 117 bound files and 15 R1 files.
  - A launched freeze (581 s), a fresh launched restore from another directory (215 s) and a
    launched build (358 s) each gave the hash and manifest, and all 25 files are byte-identical.
  - The altered ambient Decimal replay gave an identical graph, histories and replay record.
- **XR1-R1-1 is fixed.** All five digests resolve to persisted records. The restore checks the
  roster against its owner's construction and builds the source from it. The reference census
  reproduced: tier 1 1,974 records, 74 bound, 1 child, 1,098 identifiers, 0 reruns; tier 2 8,160,
  531, 1, 5,787 and 242, the reruns bounded to Q66's inputs.
- **XR1-R1-2 is fixed.** All ten resolved intents agree with their engine events' times. Under the
  preceding code all ten differed.
- **XR1-R1-3 is fixed.** Both malformed tag types refuse, and a launched restore of a resealed
  malformed history exits 2 with `CORPUS_REFUSED`.
- **The eight points of review 1** pass: the hash, the reproduction, the acceptance criteria, the
  whole against the final design, isolation, the statements, the residuals and the tests.
  - The only substantive graph-value changes since `c930cfb` are the ten corrected `resolved_at`
    times.
  - All 66 rulings are accounted for.
- **Tests:** 10 focused stage-5a tests and 17 focused stage-2, stage-3, stage-4b and EPIC Y guard
  tests passed. Each new case fails on its defect.

**The finding,** CONFIRMED and non-blocking:

| Id | Severity | Finding |
| --- | --- | --- |
| XR1-R2-1 | P3 | **The reference census skips digest-shaped mapping keys.** It walks mapping values: a digest-shaped key names the enclosing field, but is never classified itself. In an in-memory copy of the chain history, an unclassified field holding one digest-shaped key passed the witness; the same digest as a value refused. The independent test walk shares the omission. At this hash the reviewer inspected all 1,728 digest-shaped key occurrences: they sit only in `attempts_by_key`, `key_outcomes` and `key_roles`, each its census's declared scope-key identifier, and the replay compares the whole recomputed records with the persisted ones first. No unresolved record digest is shown. |

**Owner questions:** none from the reviewer. The acceptance module is bound by its hash in the
corpus (`r1_files`), so any fix to XR1-R2-1 moves the corpus hash and needs a refreeze and its
own exact-hash review. That choice is put to the owner. Collection remains NOT AUTHORIZED.

### POSTP1-002V2R1 owner decision on XR1-R2-1, and closure (2027-01-01)

**The owner's decision:** XR1-R2-1 is accepted at this hash as a named residual. It is not a
numbered ruling: the corpus accounts for every ruling Q1-Q66 exactly once, so a Q67 would change
the corpus and its hash.

**The residual, bounded:**
- The reference census classifies every digest a tier's records hold as a value. A digest-shaped
  mapping key is not classified itself; it only names the field of the values beneath it.
- At `6ca0c63c...be249fc` the reviewer inspected all 1,728 digest-shaped keys in the frozen
  histories. They sit only in `attempts_by_key`, `key_outcomes` and `key_roles`, and each is its
  census's declared scope-key identifier.
- A restore compares the whole recomputed records with the persisted ones before the census
  runs, so a changed key refuses there.
- The first later change to R1's code fixes the census first: a closed table classifies each
  digest-shaped key by its field, and an unclassified key refuses. The stage-5a test's
  independent walk changes the same way.

**The record corrected:** the re-review 1 fix record said the census walks every digest of every
field. That holds for digests held as values, and the record now says so.

**The closure:**
- **POSTP1-002V2R1 is COMPLETE / PASS.** Re-review 2 passed with non-blocking findings at the
  corpus hash `6ca0c63cf96edceca2a1e4f530e8bc43b6cecaa6bf33c22a97434f2b6be249fc`: the namespace
  committed in `31b2956`, reviewed at `3084a3a`. Its one P3 is the accepted residual above.
- **POSTP1-001V2R1 is DONE.** The R1 corpus is certified at that hash.
  - The frozen namespace is immutable. Its protocol still states the status it was frozen with,
    awaiting this review; this record is the review's outcome.
  - The failed V2 candidate `488251df...0ec0b6d`, the superseded R1 hashes
    `2b2d0a22...0650c7b9` and `1d96c72b...915ecc19`, and the certified V1
    `8915d991...fbfac7d7` stay immutable lineage.
- **What the PASS authorizes:** only that POSTP1-003R3's and POSTP1-004's dependency on a
  certified corpus is met. Reissuing the sufficiency governance (POSTP1-003R3) against this
  parent is the owner's call. POSTP1-004 and collection remain NOT AUTHORIZED, and observations
  remain 0. BTC-019 remains terminal with its sealed sample unopened, and Epic T is unchanged.
- **Tests at the close:** full suite 31 at `d82126b`: 10,530 passed, 3 skipped, 1 xfailed, 0
  failed.

## Next EPIC X tasks

| ticket | task | status |
| --- | --- | --- |
| POSTP1-002 | `FORMAL_XHIGH_REVIEW_PROSPECTIVE_INTEGRATION_CORPUS_V1` | COMPLETE / FAIL |
| POSTP1-001R | `CORRECT_AND_REFREEZE_PROSPECTIVE_INTEGRATION_CORPUS_V1` | COMPLETE / FAILED REPEAT REVIEW |
| POSTP1-002R | repeat independent xHigh review of `0d4f1437...f45a9e` | COMPLETE / FAIL |
| POSTP1-001R2 | `FREEZE_MISSING_PROSPECTIVE_INPUT_SEMANTICS_AND_REFREEZE_CORPUS_V1` | COMPLETE / FAILED THIRD REVIEW |
| POSTP1-002R2 | third independent xHigh review of `40e37067...c9862` | COMPLETE / FAIL |
| POSTP1-001R3 | `CORRECT_SOURCE_COVERAGE_AND_REFREEZE_CORPUS_V1` | COMPLETE / FAILED FOURTH REVIEW |
| POSTP1-002R3 | fourth independent xHigh review of `e60a9514...a7dca` | COMPLETE / FAIL |
| POSTP1-001R4 | `HARDEN_PROSPECTIVE_SOURCE_COMPLETENESS_AND_REFREEZE_CORPUS_V1` | COMPLETE / FAILED FIFTH REVIEW |
| POSTP1-002R4 | fifth independent xHigh review of `fd946a09...bedff` | COMPLETE / FAIL |
| POSTP1-001R5 | `MAKE_PROSPECTIVE_SOURCE_EVIDENCE_REPLAYABLE_AND_REFREEZE_CORPUS_V1` | COMPLETE / PASSED SIXTH REVIEW |
| POSTP1-002R5 | sixth independent xHigh review of `8915d991...fbfac7d7` | COMPLETE / PASS |
| POSTP1-003 | `PROSPECTIVE_INTEGRATION_EVIDENCE_SUFFICIENCY_GOVERNANCE_V1` | COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH REVIEW |
| POSTP1-003R1 | corrected/refrozen sufficiency governance `0ca7a2a8...e86c8242` | COMPLETE / FAILED REPEAT INDEPENDENT EXACT-HASH xHIGH REVIEW |
| POSTP1-003R2 | bounded authority/epoch correction `0c0c0f96...5863c64e` | COMPLETE / FAILED FINAL INDEPENDENT EXACT-HASH xHIGH REVIEW |
| POSTP1-003R3 | certified-parent replay and executable-semantic binding audit | IN_PROGRESS — reissued 2027-01-02 against the certified R1 corpus `6ca0c63c...be249fc` as `PROSPECTIVE_INTEGRATION_EVIDENCE_SUFFICIENCY_GOVERNANCE_V2`; owner rulings G1-G5; design brief proposed; design review next |
| POSTP1-001V2 | `DEFINE_AND_FREEZE_PROSPECTIVE_INTEGRATION_CORPUS_V2_REPLAY_CLOSURE` | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH REVIEW |
| POSTP1-002V2 | independent exact-hash xHigh review of `488251df...0ec0b6d` | COMPLETE / FAIL — V2 INVALID / MISSING EXISTING OWNER AUTHORITY |
| POSTP1-001V2A | `DEFINE_AND_FREEZE_ETF_PUBLICATION_CALENDAR_AUTHORITY_V1` | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH REVIEW |
| POSTP1-002V2A | independent exact-hash xHigh review of `a1ceb66b...7db0b9` | COMPLETE / FAIL — ETF CALENDAR SOURCE DERIVATION INVALID |
| POSTP1-001V2A-R1 | source-derived correction/refreeze of `ETF_PUBLICATION_CALENDAR_AUTHORITY_V1` at `b81c1702...b357af` | IMPLEMENTATION COMPLETE / FAILED REPEAT INDEPENDENT EXACT-HASH xHIGH REVIEW |
| POSTP1-002V2A-R1 | repeat independent exact-hash review of `b81c1702...b357af` | COMPLETE / FAIL — ETF CALENDAR SOURCE ORIGIN AUTHORITY INVALID |
| POSTP1-001V2A-R2 | final trusted-origin/parser-completeness correction at `05243343...f99c855` | IMPLEMENTATION COMPLETE / FAILED FINAL INDEPENDENT EXACT-HASH xHIGH REVIEW |
| POSTP1-002V2A-R2 | final independent exact-hash review of `05243343...f99c855` | COMPLETE / FAIL — TRUSTED ORIGIN BOUNDARY INVALID; EXPLICIT ARCHITECTURE/AUTHORITY DECISION REQUIRED |
| POSTP1-001V2B | freeze Ed25519 signed-envelope and collector-only PostgreSQL persistence authority at `c3619b7a...223554` | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH REVIEW |
| POSTP1-002V2B | independent exact-hash xHigh review of `c3619b7a...223554` | COMPLETE / FAIL — TRUST REGISTRY INJECTION INVALID; DURABILITY, EXECUTABLE-BINDING AND ROLE-PROVISIONING BOUNDARIES ALSO INVALID |
| POSTP1-001V2B-R1 | bounded correction/refreeze at `240985bf...e7bd0` | IMPLEMENTATION COMPLETE / FAILED REPEAT INDEPENDENT EXACT-HASH xHIGH REVIEW |
| POSTP1-002V2B-R1 | repeat independent exact-hash xHigh review of `240985bf...e7bd0` | COMPLETE / FAIL — PRODUCTION VERIFICATION AUTHORITY INVALID; DATABASE IDENTITY BOUNDARY ALSO INVALID |
| POSTP1-001V2B-R2 | final bounded runtime-material/database-identity correction at `bd55a3c0...02c4fc` | IMPLEMENTATION COMPLETE / FAILED FINAL INDEPENDENT EXACT-HASH xHIGH REVIEW |
| POSTP1-002V2B-R2 | final independent exact-hash xHigh review of `bd55a3c0...02c4fc` | COMPLETE / FAIL — DATABASE IDENTITY AUTHORITY INVALID |
| POSTP1-001V2B-R3 | final database-authority runtime-identifier binding at `02f96203...1a12772` | DONE / PASSED FINAL INDEPENDENT EXACT-HASH xHIGH CLOSURE REVIEW |
| POSTP1-002V2B-R3 | final independent exact-hash xHigh closure review of `02f96203...1a12772` | COMPLETE / PASS |
| POSTP1-001V2A-I1 | bind the calendar authority to certified trusted-persistence hash `02f96203...1a12772` and refreeze at `b499c6a4...e584e076` | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH INTEGRATION CLOSURE REVIEW |
| POSTP1-002V2A-I1 | independent exact-hash xHigh integration closure review of `b499c6a4...e584e076` | COMPLETE / FAIL — CALENDAR DEPENDENCY CALL-SITE CLOSURE INVALID |
| POSTP1-001V2A-I1-R1 | close every authoritative calendar exact-dependency call site and refreeze at `901f572e...fd9853f` | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH CALL-SITE CLOSURE REVIEW |
| POSTP1-002V2A-I1-R1 | independent exact-hash xHigh call-site closure review of `901f572e...fd9853f` | COMPLETE / FAIL — CALL-SITE GUARD BYPASS INVALID; EXPLICIT ARCHITECTURE DECISION REQUIRED |
| POSTP1-001V2A-AD1 | define and freeze the trusted-process scientific authority boundary at `0c237c1b...887b55d` | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT xHIGH ARCHITECTURE REVIEW |
| POSTP1-002V2A-AD1 | independent exact-hash xHigh architecture review of `0c237c1b...887b55d` | COMPLETE / FAIL — PROJECT-OWNED BYPASS MODEL INCOMPLETE |
| POSTP1-001V2A-AD1-R1 | complete the project-owned private-state bypass model and exact replay-owner census at `a7d2b087...534dd0` | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH ARCHITECTURE RE-REVIEW |
| POSTP1-002V2A-AD1-R1 | independent exact-hash xHigh architecture re-review of `a7d2b087...534dd0` | COMPLETE / FAIL — TRANSITIVE REPLAY CLOSURE INVALID; BOUNDED ARCHITECTURE CORRECTION REQUIRED |
| POSTP1-001V2A-AD1-R2 | enforce universal replay-route closure and variadic owner discovery at `dc36ffe2...f1372c3e` | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH FINAL xHIGH ARCHITECTURE REVIEW |
| POSTP1-002V2A-AD1-R2 | independent exact-hash final xHigh architecture review of `dc36ffe2...f1372c3e` | COMPLETE / FAIL — UNIVERSAL EDGE CLASSIFICATION INCOMPLETE; EXPLICIT PROOF-ARCHITECTURE DECISION REQUIRED |
| POSTP1-001V2A-PAD1 | define and freeze the closed `ETF_CALENDAR_STORE_CAPABILITY_NORMAL_FORM_V1` proof architecture at `9f6af179...7ac86295` | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH PROOF-ARCHITECTURE REVIEW |
| POSTP1-002V2A-PAD1 | independent exact-hash xHigh proof-architecture review of `9f6af179...7ac86295` | COMPLETE / FAIL — CLOSED GRAMMAR COMPLETENESS INVALID; CORRECTED PROOF ARCHITECTURE REQUIRED |
| POSTP1-001V2A-PAD1-R1 | narrow the corrected direct immutable-parameter proof architecture at `7ef114fe...8d17b` | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH FINAL xHIGH REVIEW |
| POSTP1-002V2A-PAD1-R1 | independent exact-hash final xHigh proof-architecture review of `7ef114fe...8d17b` | COMPLETE / FAIL — PYTHON 3.12 BINDING CENSUS INCOMPLETE; EXPLICIT PROOF-ARCHITECTURE DECISION REQUIRED |
| POSTP1-001V2A-PAD2 | define and freeze the new `ETF_CALENDAR_COMPILED_BINDING_WITNESS_V1` proof architecture at `b5ca36bf...b2a8abe9` | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH PROOF-ARCHITECTURE REVIEW |
| POSTP1-002V2A-PAD2 | independent exact-hash xHigh proof-architecture review of `b5ca36bf...b2a8abe9` | COMPLETE / FAIL — MODULE OWNER IDENTITY MODEL INCOMPLETE; EXPLICIT BOUNDED PROOF-ARCHITECTURE DECISION REQUIRED |
| POSTP1-001V2A-PAD3 | define and freeze the new `ETF_CALENDAR_RUNTIME_OWNER_ATTESTATION_V1` proof architecture at `b8f8b92d...f6b5b996` | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH PROOF-ARCHITECTURE REVIEW |
| POSTP1-002V2A-PAD3 | independent exact-hash xHigh proof-architecture review of `b8f8b92d...f6b5b996` | COMPLETE / FAIL — PROJECT IMPORT EXECUTION CLOSURE INCOMPLETE; EXPLICIT PROOF-ARCHITECTURE DECISION REQUIRED |
| POSTP1-001V2A-PAD4 | define and freeze the new `ETF_CALENDAR_ISOLATED_SCIENTIFIC_WORKER_V1` proof architecture at `cc1b325a...7b809e78` | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH PROOF-ARCHITECTURE REVIEW |
| POSTP1-002V2A-PAD4 | independent exact-hash xHigh proof-architecture review of `cc1b325a...7b809e78` | COMPLETE / FAIL — EXECUTED BYTECODE NOT BOUND TO CERTIFIED SOURCE; SOURCE, CONTROLLER-AUTHORITY AND THIRD-PARTY ANCHORING ALSO INVALID; ISOLATION BOUNDARY SOUND |
| POSTP1-001V2A-PAD4-R1 | bounded correction of the four POSTP1-002V2A-PAD4 authority-anchoring findings, refrozen at `3415765f...fde37ebc` | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH FINAL xHIGH PROOF-ARCHITECTURE REVIEW |
| POSTP1-002V2A-PAD4-R1 | independent exact-hash final xHigh proof-architecture review of `3415765f...fde37ebc` | COMPLETE / FAIL — WORKER BOOTSTRAP SOURCE NOT BOUND BEFORE EXECUTION; FRESH-EXEC ISOLATION, BYTECODE BINDING AND THIRD-PARTY AUTHORITY VALID |
| POSTP1-001V2A-PAD4-R2 | bounded correction that pre-verifies the complete four-file worker bootstrap source set in already-trusted controller code before subprocess execution, refrozen at `68e6bd07...e52561` | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH FINAL xHIGH PROOF-ARCHITECTURE REVIEW |
| POSTP1-002V2A-PAD4-R2 | independent exact-hash final xHigh proof-architecture review of `68e6bd07...e52561` | COMPLETE / FAIL — AUTHORITATIVE LAUNCH / ADMISSION BYPASS; PRE-EXECUTION BOOTSTRAP BINDING, FRESH-EXEC ISOLATION AND REPAIRS A/B/C/D VALID |
| POSTP1-001V2A-PAD4-R3 | bounded admission-binding correction that removes the generic outcome/admission/evidence composition from the production scientific API and folds preverification, launch, validation, admission and affirmative-evidence construction into one closed `run_isolated_scientific_request` operation, frozen at `1fd9a2f9...d8bad0` | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH FINAL xHIGH PROOF-ARCHITECTURE REVIEW |
| POSTP1-002V2A-PAD4-R3 | independent exact-hash final xHigh proof-architecture review of `1fd9a2f9...d8bad0` | COMPLETE / FAIL — CALLER-CREATED STATE CAN BECOME SCIENTIFIC AUTHORITY |
| POSTP1-001V2A-PAD4-R4 | `FREEZE_ADMITTED_SCIENTIFIC_RETURN_STATE_V1`: bounded post-admission correction that stores the admitted response, result and affirmative evidence as one immutable `FrozenAuthoritySnapshot` tuple of canonical bytes per admitted execution, binds the exact result digest to those bytes and serves every caller-facing mapping as a fresh detached decode, frozen at `ae25c246...6e65bc`; its immutable snapshot and copy-isolation correction passed review, but unrelated descriptor reuse plus equality-keyed lookup invalidates receiver-identity binding | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH FINAL xHIGH PROOF-ARCHITECTURE REVIEW |
| POSTP1-002V2A-PAD4-R4 | independent exact-hash final xHigh proof-architecture review of `ae25c246...6e65bc` | COMPLETE / FAIL — AUTHORITATIVE EXECUTION CONSTRUCTION BOUNDARY INVALID; BOUNDED R4 CONSTRUCTION-IDENTITY GOVERNANCE / ARCHITECTURE DECISION REQUIRED BEFORE ANY SUCCESSOR TICKET |
| PAD4-R4 construction-identity governance decision | `DECIDE_ETF_CALENDAR_AUTHORITATIVE_EXECUTION_IDENTITY_BINDING_CORRECTION_V1`: governance/architecture decision on the bounded R4 construction-identity defect; no repository identifier is assigned to the decision itself | COMPLETE / BOUNDED PAD4 SUCCESSOR IS JUSTIFIED — authorizes `POSTP1-001V2A-PAD4-R5` and nothing else |
| POSTP1-001V2A-PAD4-R5 | `BIND_AUTHORITATIVE_EXECUTION_TO_EXACT_IDENTITY_V1`: bounded correction replacing equality-keyed authority resolution with an identity-safe execution-to-snapshot binding, adding pinned exact-type receiver validation as declared non-load-bearing defence in depth, and landing the missing non-subclass descriptor-reuse regression; frozen at `b4168dc9...61c7` with 34 parent-bound children, 22 byte-identical to R4 | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH FINAL xHIGH PROOF-ARCHITECTURE REVIEW |
| POSTP1-002V2A-PAD4-R5 | independent exact-hash final xHigh proof-architecture review of `b4168dc9...61c7` | COMPLETE / FAIL — CLOSURE-OWNED REGISTRY OBJECT-GRAPH BOUNDARY INVALID; SAME-FAMILY ESCALATION AUTOMATIC |
| PAD4-R5 same-family escalation decision | `DECIDE_ETF_CALENDAR_PROOF_ARCHITECTURE_AFTER_PAD4_R5_V1`: retires in-process authority objects and selects authority by byte-identical re-derivation in a certified-only verifier process; no repository identifier is assigned to the decision itself | COMPLETE / NEW ARCHITECTURE FAMILY SELECTED — authorizes `POSTP1-001V2A-PAD5` and nothing else |
| POSTP1-001V2A-PAD5 | `DEFINE_AND_FREEZE_ETF_CALENDAR_REPLAY_VERIFIED_EVIDENCE_V1`: standalone certified-only verifier, closed deterministic comparison projection, verification records and consumer admission rule; frozen at `54675984...f483` with 31 parent-bound children, 15 byte-identical to PAD4-R5 | IMPLEMENTATION COMPLETE / FAILED INDEPENDENT EXACT-HASH xHIGH PROOF-ARCHITECTURE REVIEW |
| POSTP1-002V2A-PAD5 | independent exact-hash xHigh proof-architecture review of `54675984...f483` | COMPLETE / FAIL — CERTIFIED-ONLY RE-DERIVATION AND CONSUMER AUTHORITY INVALID; FAMILY FAILURE REQUIRES OWNER SCOPING DECISION; NO PAD5-R1 / NO PAD6 |
| PAD5 owner scoping decision | `DECIDE_ETF_CALENDAR_SCOPE_AFTER_PAD5_V1`: owner decision; proof-grade runtime ETF calendar authority is not required and the calendar proof-architecture program is closed | COMPLETE / FROZEN US EQUITY MARKET CLOSURE TABLE SELECTED; I2 SUPERSEDED; NO PAD5-R1 / NO PAD6 |
| POSTP1-001V2A-T1 | `FREEZE_US_EQUITY_MARKET_CLOSURE_TABLE_V1`: static, reviewed, hash-bound full-day closure table and loader for the `market_holidays` owner parameter; frozen at `2292388e...1d1710`, 41 rows over 2023-01-01..2026-12-31, no venue disagreement | COMPLETE / PASS — independent exact-hash xHigh ticket review 2026-09-30 |
| POSTP1-002V2A-T1 | independent exact-hash xHigh ticket review of the closure table `2292388e...1d1710` | COMPLETE / PASS |
| POSTP1-001V2A-T2 | `FREEZE_US_EQUITY_MARKET_CLOSURE_TABLE_V2`: the closure table extended through the last year all three listing venues have published (at least 2027), as a new version; T1 unchanged for EPIC Y | IMPLEMENTED 2026-12-19 — 51 rows over 2023-01-01..2027-12-31, no venue disagreement (`050d75f`, guard update `8b2a048`); review 1 FAIL, review-fix 1 (`1ea934d`, `4376812`); re-review 1 FAIL, review-fix 2 (`8b99c4b`); frozen at definition `070ad1d8...48b5e5a`; COMPLETE / PASS 2026-12-19 |
| POSTP1-002V2A-T2 | independent exact-hash xHigh ticket review of the T2 table | COMPLETE / PASS — re-review 2 PASS WITH NON-BLOCKING FINDINGS 2026-12-19; N1-N3 fixed in tests (`90b6002`), focused check PASS |
| POSTP1-001V2A-I2 | bind the calendar to a certified worker | SUPERSEDED — NOT REQUIRED (PAD5 owner scoping decision) |
| POSTP1-001V2R1 | bounded correction of all seven POSTP1-002V2 findings, with the closure table as the `market_holidays` owner: under owner ruling Q15, `US_EQUITY_MARKET_CLOSURE_TABLE_V2` (POSTP1-001V2A-T2), the genesis of its release ledger; freezes the new corpus hash | DONE 2027-01-01 / CERTIFIED AT `6ca0c63c...be249fc` (POSTP1-002V2R1 PASS) — design brief proposed 2026-12-17; owner rulings D1-D4; design review FAIL 2026-12-17 (DR1-DR6 P1, DR7-DR8 P2); owner rulings Q1-Q4; revised design written; owner ruling Q5; design re-review 1 FAIL (RR1-RR9); owner rulings Q6-Q8; second revision written; design re-review 2 FAIL (R2-1..R2-7); owner rulings Q9-Q12; third revision written; design re-review 3 FAIL (R3-1..R3-7); owner rulings Q13-Q15; fourth revision written; design re-review 4 FAIL 2026-12-18 (R4-1..R4-6); owner rulings Q16-Q19; fifth revision written; design re-review 5 FAIL (R5-1..R5-5); owner rulings Q20-Q22; sixth revision written; design re-review 6 FAIL (R6-1..R6-5); owner rulings Q23-Q26; seventh revision written; design re-review 7 FAIL (R7-1..R7-4); owner ruling Q27; eighth revision written; design re-review 8 FAIL (R8-1..R8-3); owner rulings Q28-Q29; ninth revision written; design re-review 9 FAIL (R9-1..R9-2, no owner questions); tenth revision written; design re-review 10 PASS WITH NON-BLOCKING (R10-1 resolved): DESIGN FINAL; implementation IN_PROGRESS since 2026-12-21, five stages with a focused review each (Q30); stage 1 CLOSED 2026-12-21; stage 2 implemented (72fea6c), review FAIL (S2-1..S2-6), owner rulings Q32-Q33, fixed (40c5953), re-review 1 FAIL (S2R1-1..S2R1-5), fixed (fbabd3a), re-review 2 FAIL (S2R2-1..S2R2-3), fixed (f28e8eb), re-review 3 FAIL (S2R3-1..S2R3-2), fixed (31057dd), re-review 4 PASS: stage 2 CLOSED 2026-12-22; owner rulings Q34-Q36; owner rulings Q37-Q42 2026-12-25; stage 3 implemented 2026-12-25 (10461c9), review FAIL (S3-1..S3-10), owner rulings Q43-Q44, fixed (44438a1), re-review 1 FAIL (S3R1-1..S3R1-9), fixed (20293be), re-review 2 FAIL (S3R2-1..S3R2-5), fixed (185a810), re-review 3 FAIL (S3R3-1..S3R3-4), fixed (28f650d), re-review 4 FAIL (S3R4-1..S3R4-3), fixed (fc7409b), re-review 5 FAIL (S3R5-1..S3R5-2 P2), fixed (8d26cd3), re-review 6 FAIL (S3R6-1..S3R6-3 P2), fixed (9f0618a), re-review 7 FAIL (S3R7-1 P1, S3R7-2 P2), fixed (8612744), re-review 8 FAIL (S3R8-1 P2), fixed (5f3db13), re-review 9 FAIL (S3R9-1 P1), ruling Q45, fixed (e698f6c), re-review 10 FAIL (S3R10-1 P1), fixed (31c1d67), re-review 11 FAIL (S3R11-1..S3R11-2 P1), fixed (1769049), re-review 12 FAIL (S3R12-1 P1, S3R12-2 P2), fixed (fbfcbe1), re-review 13 FAIL (S3R13-1..S3R13-3 P1), fixed (3edcc9f), re-review 14 FAIL (S3R14-1..S3R14-3), fixed (2103d38), re-review 15 FAIL (S3R15-1 P1), ruling Q46, fixed (7de3e09), re-review 16 stopped (S3R16-1..S3R16-2 P1 from its log), fixed (7a93060), new-session review FAIL (S3N1-1..S3N1-4; Q46 invariant PASS), fixed (3eea944), focused re-review PASS: stage 3 CLOSED 2026-12-26; full suite 24 1 failed (EPIC Y guard), ruling Q50, fixed (0556f28); rulings Q47-Q49; full suite 25 PASS (6eba853); stage 4a implemented (cbb5237), focused review FAIL (S4R1-1..S4R1-9), owner rulings Q51-Q52, fixed (6c464a7), re-review 1 FAIL (S4R2-1..S4R2-6), fixed (bf72b8e), re-review 2 FAIL (S4R3-1..S4R3-5), owner ruling Q53, fixed (c5522c4), re-review 3 FAIL (S4R4-1..S4R4-4), fixed (945a18c), re-review 4 FAIL (S4R5-1), fixed (19545a2), re-review 5 FAIL (S4R6-1), fixed (453d2e7), re-review 6 FAIL (S4R7-1), fixed (45894ce), re-review 7 PASS: stage 4a CLOSED 2026-12-28; full suite 26 PASS (be08f56); stage 4b implemented (94ec7eb), focused review FAIL (S4B-1..S4B-6), fixed (a6ebcb7), re-review 1 FAIL (S4B-R1-1..S4B-R1-3), fixed (afeba6e), re-review 2 FAIL (S4B-R2-1..S4B-R2-4), fixed (7384453), re-review 3 stopped (S4B-R3-1..S4B-R3-2 from its log), fixed (3e0660e), new-session review FAIL (N1-N8), owner ruling Q54, fixed (adfdb97), re-review 1 FAIL (NR1-1..NR1-5), fixed (5d941b1), re-review 2 FAIL (NR2-1..NR2-4), owner ruling Q55, fixed (3413e62), re-review 3 FAIL (NR3-1..NR3-3), fixed (ea5f9ec), re-review 4 FAIL (NR4-1..NR4-4), fixed (8fb0ca7), re-review 5 FAIL (NR5-1..NR5-2), fixed (11ce842), re-review 6 FAIL (NR6-1..NR6-3), fixed (56f7cde), re-review 7 stopped (NR7-1 from its log), fixed (a57424c), fresh-session re-review 8 FAIL (NS2-1..NS2-5), fixed (87e5086), re-review 9 FAIL (NS2R1-1..NS2R1-4), fixed (580a9f2), re-review 10 FAIL (NS2R1R2-1..NS2R1R2-4), Q56, fixed (09fbf58), re-review 11 FAIL (NS2R1R3-1..NS2R1R3-2), fixed (4798f01), re-review 12 FAIL (NS2R1R4-1..NS2R1R4-3), fixed (c0d8908), re-review 13 FAIL (NS2R1R5-1..NS2R1R5-2), fixed (fd86671), re-review 14 FAIL (NS2R1R6-1..NS2R1R6-2), fixed (bd267c5), re-review 15 FAIL (NS2R1R7-1), fixed (8725e65), re-review 16 FAIL (NS2R1R8-1), fixed (51c0898), re-review 17 PASS: stage 4b CLOSED 2026-12-30; full suite 27 PASS (0936a3f); rulings Q57-Q58; stage 5a implemented (a6241bd), focused review FAIL (S5A-1..S5A-9), owner ruling Q59, fixed (1e5c053), re-review 1 FAIL (S5A-R1-1..S5A-R1-4), fixed (0ffda5a), re-review 2 FAIL (S5A-R2-1..S5A-R2-4), fixed (6157f6a), re-review 3 FAIL (S5A-R3-1), fixed (95c1667), re-review 4 PASS WITH NON-BLOCKING FINDINGS (S5A-R4-1 P3), fixed (37247f5), full suite 28 PASS, stage 5a CLOSED 2026-12-30, stage 5b plan and Q60, implemented (42f841b), focused review 1 FAIL S5B-1..8, Q61-Q63, fixed (d1a328a..9efcd54), re-review 1 FAIL S5B-R1-1..8, Q64, fixed (537c17b..5932c1c), re-review 2 FAIL S5B-R2-1..4, fixed (fe9c0ea), re-review 3 PASS: stage 5b review complete; FROZEN at `2b2d0a22...0650c7b9` (4d27ee5); full suite 29 PASS (4004271); exact-hash review 1 (POSTP1-002V2R1) FAIL (XR1-1..XR1-4), owner rulings Q65-Q66; fixed (b4fad54..493accf); REFROZEN at `1d96c72b...915ecc19` (c930cfb); full suite 30 PASS (568f24a); re-review 1 FAIL (XR1-R1-1..3); fixed (060f5c7..a610256); REFROZEN at `6ca0c63c...be249fc` (31b2956); full suite 31 PASS (d82126b); re-review 2 PASS WITH NON-BLOCKING FINDINGS (XR1-R2-1 P3); owner decision: XR1-R2-1 accepted at this hash as a named residual; DONE 2027-01-01 (dependencies POSTP1-002V2A-T1 PASS and POSTP1-002V2A-T2 PASS, both satisfied) |
| POSTP1-002V2R1 | independent exact-hash xHigh review of the frozen R1 corpus, refrozen at `6ca0c63c...be249fc` (reviewed at `2b2d0a22...0650c7b9`, then `1d96c72b...915ecc19`) | COMPLETE / PASS — full suite 29 PASS (4004271); review 1 FAIL 2026-12-31 at `086aab5` (XR1-1..XR1-2 P1, XR1-3 P2; XR1-4 P2 found while verifying); hash reproduced; owner rulings Q65-Q66; fixed (b4fad54..493accf); refrozen at `1d96c72b...915ecc19` (c930cfb); full suite 30 PASS (568f24a); re-review 1 FAIL 2027-01-01 at `9e11320` (XR1-R1-1 P1, XR1-R1-2 P2, XR1-R1-3 P3; hash reproduced; XR1-2, XR1-3 fixed); fixed (060f5c7..a610256); refrozen at `6ca0c63c...be249fc` (31b2956); full suite 31 PASS (d82126b); re-review 2 PASS WITH NON-BLOCKING FINDINGS 2027-01-01 at `3084a3a` (XR1-R2-1 P3; hash reproduced; XR1-R1-1..3 fixed); owner decision: XR1-R2-1 accepted at this hash as a named residual; COMPLETE / PASS 2027-01-01 |
| POSTP1-004 | schema, collectors, CVD/market-cap/liquidation capture and decision snapshot implementation | BLOCKED pending reissued sufficiency governance against the certified R1 parent `6ca0c63c...be249fc` and its own review (the R1 exact-hash review PASSED 2027-01-01) |
