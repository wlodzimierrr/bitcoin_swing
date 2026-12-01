# Research Backtest Policy V8

Policy identifier: `RESEARCH_BACKTEST_POLICY_V8`

Status: **ADOPTED 2026-12-01 — documentation-only owner decision, recorded by
RBT-101 before any affected run (policy V7 §11).**

**Scope.** V8 governs EPIC Y V2, from RBT-101 onward. Its research strategy
is `swing_v2.0`, defined by
[Rulebook v2.0](../strategy/bitcoin_swing_predictor_rulebook_v2_0.md).
- V8 supersedes [`RESEARCH_BACKTEST_POLICY_V7`](research_backtest_policy_v7.md)
  for that work.
- V7 stays the policy of record for RBT-001..RBT-008 and their records, and
  for the V1 champion `swing_v1.2+completion_v1`. It is not edited.

## Changes from V7

These are the owner's decisions of 2026-12-01:

1. **The holdout is reassigned.** RBT-008 is not run for the frozen V1
   champion. The 2026-H1 holdout, still NOT COLLECTED, now belongs to one
   `swing_v2.0` candidate, which RBT-106 evaluates once (§3, §12). This
   changes V7 §3, which named RBT-008. It relaxes nothing: the holdout stays
   single-use and untouched until that one evaluation.
2. **A new research strategy.** The strategy is rethought rather than
   patched. `swing_v2.0` is a long-or-cash bitcoin trend core that reads
   price only (Rulebook v2.0). Add-ons are tested one at a time, and each
   may only reduce exposure.
3. **A development protocol for the 2020-2025 data** (§6-§10):
   - development-evidence status;
   - a research ledger;
   - non-selecting sensitivity checks and benchmarks;
   - the add-on keep criterion;
   - a go/no-go for the core, and again for the candidate before the
     freeze.
4. **The design brief's five open questions.** Four are answered by the
   brief's own proposals ("go with the proposals as written"):
   - risk budget `σ* = 0.50`;
   - lookback ladder `{20, 40, 80, 160}`;
   - breakout sub-rules, not moving-average sub-rules;
   - the name `swing_v2.0`.

   The brief left the fifth question to V8: the add-on keep criterion and
   the go/no-go. The owner ruled on it after RBT-101's review (2026-12-01).
   - Both are Calmar comparisons on all three venues at the `base` rung.
   - The keep criterion compares with the current baseline (§9).
   - The go/no-go applies to the core, then to the candidate (§10).

**What V7 carries over, and what no longer applies.**

| V7 section | Under V8 |
| --- | --- |
| §1 evidence class and prohibited uses | kept; the labels change (§1) |
| §2 one venue per run | kept (§2) |
| §4 availability, §4A adopted data rules | kept unchanged for every input `swing_v2.0` or an add-on reads (§4) |
| §5 champion input families; §5A census and runtime completeness guard | do not apply; replaced by §5 |
| §6 champion identity; §6A completion spec | do not apply; replaced by §6 |
| §7 champion limitations | do not apply; replaced by §15 |
| §8 champion report contents | do not apply; replaced by §8 and §13 |
| §9 integrity, isolation and review standard | kept unchanged (§14) |
| §10 artifact location | kept, with a new namespace (§13) |

## 1. Evidence class and prohibited uses

Every EPIC Y V2 artifact carries:

```text
evidence_class       = RESEARCH_BACKTEST_NON_CERTIFYING
canonical_reference  = UNRESOLVED
policy               = RESEARCH_BACKTEST_POLICY_V8
strategy_version     = swing_v2.0            (plus kept add-on ids, Rulebook v2.0 §14)
```

The prohibited uses of V7 §1 apply unchanged. EPIC Y V2 output may never:
- certify anything;
- rank or promote a price reference;
- calibrate a production parameter;
- serve as BTC-019 or EPIC X evidence;
- authorize live shadow or capital deployment.

Keeping or dropping an add-on under §9 is a development choice inside this
research strategy. It is never calibration of a production parameter.

## 2. Reference series

V7 §2 applies unchanged:
- one required venue per run (Bitstamp, Coinbase, Bitfinex), never combined;
- no composite, splicing or fallback;
- the venue's persisted `1h` series, with daily bars from the BTC-040
  owner;
- execution modelled on the same venue under the BTC-181 ladder.

The core reads only the venue's `1h` price series. Any add-on input is one
shared snapshot across the three venue runs, as V7 §2 requires of shared
inputs.

## 3. Windows

| Window | Bounds (UTC) | Rule |
| --- | --- | --- |
| Prohibited | everything before `2020-01-01 00:00` | Unchanged. It contains the sealed BTC-019 sample. Nothing before 2020 may be collected, read or used, warm-up included. |
| Development window | `2020-01-01 00:00` .. `2025-12-31 23:00` | Holds all warm-up and every development run. Its results are development evidence only (§6). It includes V7's evaluation window. Under V7 §6, nothing from that window is ever claimed as evidence for `swing_v2.0`. |
| Holdout | `2026-01-01 00:00` .. `2026-06-30 23:00` | **NOT COLLECTED.** It belongs to the one EPIC Y V2 candidate that RBT-105 freezes: `swing_v2.0`, or a revised version under §6. RBT-106 collects and evaluates it exactly once. No other ticket or version may collect, read or use it. If no candidate is ever frozen, it stays NOT COLLECTED for a later owner decision. |
| Reserve | `2026-07-01 00:00` onward | Not used by EPIC Y V2. It stays untouched for later versions. |

Nothing from 2026 is collected, read or used before RBT-106.

## 4. Availability

V7 §4 (`HISTORICAL_REPLAY_AVAILABILITY_V2`) and V7 §4A (the adopted data
rules) apply unchanged to every input that `swing_v2.0` or an add-on reads.
For the core:
- a `1h` bar is available at its close boundary;
- a derived daily bar is available at the close boundary of its last hour.

Add-on inputs keep their V7 shapes: futures basis under
`FUTURES_BASIS_CONTRACT_V1`, funding at settlement, ETF flows at `T+2 00:00`
UTC.

## 5. Inputs: essential and optional

- **Essential: the venue's `1h` price series only.** When price is missing,
  Rulebook v2.0 §12 applies: no decision, and the position is held. A price
  is never zero-filled, interpolated or taken from another venue.
- **Optional: an add-on's inputs.** When one is missing, older than its
  declared staleness bound, or not yet defined, the add-on's multiplier is 1
  and the add-on drops out. An optional input never blocks a decision.
- **Declared input surface.** Each owner declares what it reads, backed by
  tests.
  - The core's decision owner accepts only the venue's bars.
  - A test fails if it reads anything else.
  - Each add-on declares its inputs in its spec (§9).

  V7 §5A's census and runtime completeness guard do not apply. They served a
  champion with about 26 inputs and no fallbacks.
- **Data.** Development runs read the RBT-003 frozen dataset through the
  existing reader. That dataset has public index
  `backtest_evidence/research_backtest_v1/rbt003_replay_dataset_index_v1.json`
  and private commit `f36ad14`. A source missing from it needs its own
  ticket and owner decision before any collection.

## 6. Strategy identity, development evidence and no-tuning

- **Identity.** The strategy is `swing_v2.0` as Rulebook v2.0 defines it. Its
  three free choices were fixed by the owner on 2026-12-01, before any run:
  the lookback ladder, `σ*` and the volatility window.
- **Development evidence.** Any result on the development window is
  development evidence only. It may decide two things and nothing else:
  - an add-on's keep (§9);
  - the go/no-go (§10).

  It never validates the strategy, and it is never reported as
  out-of-sample evidence.
- **No tuning.** No Rulebook v2.0 value changes after any development result
  exists. A revised core is a new strategy version (`swing_v2.1` and so on).
  It needs:
  - the owner's decision;
  - a ledger entry (§7);
  - its own sensitivity checks and benchmarks.

  Every version run on the development window counts toward the trial count.
- **One holdout evaluation in total.** Only the one candidate frozen by
  RBT-105 is evaluated on the holdout, whatever its version. The holdout
  result never changes that candidate. A later change is a new version that
  claims no evidence from the holdout and needs new data.

## 7. Research ledger and the deflated Sharpe ratio

- **What is recorded.** Every configuration run on development-window data
  is recorded in an append-only ledger. Failed and aborted runs are recorded
  too. Each entry carries:
  - an entry id;
  - its purpose: `CORE`, `SENSITIVITY`, `BENCHMARK`, `ADDON_A<n>` or
    `REVISED_CORE`;
  - the spec hash, code commit and dataset identity;
  - the venue and cost rung;
  - its status;
  - the result digest.
- **When.** An entry is written before its result is inspected. Its status
  and digest are completed when the run ends.
- **Privacy.** The ledger's values are private (§13). Its public index is
  value-free: entry ids, purposes, statuses, digests and counts.
- **Trial count `N`.** `N` is the number of distinct strategy configurations
  in the ledger with a produced result.
  - Benchmarks are not trials.
  - Sensitivity variants and add-on variants are trials.
  - One configuration run on three venues and three rungs counts once.
- **Deflated Sharpe ratio**, per venue at the `base` rung, on daily returns
  (Bailey and López de Prado):

  ```text
  DSR = Φ( (SR − SR0) × √(T − 1) / √(1 − γ3 × SR + (γ4 − 1) / 4 × SR²) )
  SR0 = √V × ( (1 − γ) × Φ⁻¹(1 − 1/N) + γ × Φ⁻¹(1 − 1/(N × e)) )
  ```

  - `SR` is the configuration's daily (non-annualized) Sharpe ratio: the
    mean of its simple daily NAV returns (Rulebook v2.0 §18) divided by
    their sample standard deviation (divisor `T − 1`).
  - `T` is the number of daily returns.
  - `γ3` and `γ4` are the skewness and (non-excess) kurtosis of those
    returns, as moment ratios: `γ3 = m3 / m2^(3/2)` and `γ4 = m4 / m2²`,
    where `m_k` is the `k`-th central moment with divisor `T`.
  - `V` is the sample variance (divisor `N − 1`) of the daily Sharpe ratios
    of the `N` trials on that venue at `base`.
  - `γ` is the Euler-Mascheroni constant.
  - **Undefined trials.** A trial whose daily Sharpe ratio is undefined on
    that venue at `base` is left out of `N` and `V` for that venue. The
    number left out is reported.
  - When `N = 1`, `SR0 = 0` (the probabilistic Sharpe ratio).
  - The DSR is undefined, with its reason, when:
    - `N = 0`;
    - the configuration's own `SR` is undefined;
    - the expression under the square root is not positive.
  - The DSR is reported, never used as a gate.
  - These estimator conventions are the owner's ruling on RBT-101's review
    (F11).

## 8. Development runs, sensitivity and report (RBT-103)

- **Runs.** The core and benchmarks B1-B3 (Rulebook v2.0 §19), on each venue
  and each cost rung, over the development window. Each is measured from its
  venue's trading start to `2026-01-01 00:00`.
- **Sensitivity.** Each check is labelled `SENSITIVITY_ONLY_NOT_SELECTION` and
  run at the `base` rung on every venue. Each varies one free choice at a
  time:
  - ladder ×0.5 `{10, 20, 40, 80}` and ×2 `{40, 80, 160, 320}`;
  - `σ*` 0.40 and 0.60;
  - volatility window 30 and 90 returns.

  A variant whose warm-up is longer reports from its own trading start, and
  the report states that start. A neighbourhood of similar results supports
  the core; one sharp optimum is a warning. No variant ever replaces the
  core.
- **Stability through time.** Nothing is fitted, so walk-forward reduces to
  stability through time:
  - per-calendar-year results;
  - results per non-overlapping half-year.
- **The report** covers each venue and cost rung, with counts beside every
  rate:
  - every Rulebook v2.0 §18 metric for the core and for B1-B3;
  - the deflated Sharpe ratio (§7);
  - the decision-record outcome counts (Rulebook v2.0 §17);
  - incomplete-day and lapsed-order counts;
  - cross-venue dispersion: the range of each metric across the three
    venues;
  - the core's go/no-go (§10).

## 9. Add-on protocol (RBT-104)

- **Start.** Add-ons are tested only after the core's go (§10).
- **Order and baseline.** Add-ons are tested one at a time, in the order
  A1-A5 (Rulebook v2.0 §14). Each is compared with the current baseline:
  the frozen core plus the add-ons already kept. The baseline is never
  retuned.
- **Spec first.** Before an add-on's first run, its spec is written, hashed,
  entered in the ledger and approved by the owner. At that point no result
  of that add-on exists. The spec states:
  - the add-on's form, inputs and parameters;
  - its staleness bound and warm-up;
  - whether its state change triggers a rebalance;
  - its comparison span.
- **No retries.** A failed add-on is not re-specified and retested under the
  same id. A revision is a new ledger entry with a new id. It counts as a
  trial and needs the owner's decision.
- **Keep criterion (owner ruling on RBT-101's review, 2026-12-01).** An
  add-on is kept only if
  the baseline plus the add-on has a **higher Calmar** (Rulebook v2.0 §18)
  than the baseline:
  - on **all three venues**,
  - at the **`base` rung**,
  - over the add-on's comparison span.

  A tie is not kept.
- **Comparison span.** The span runs from the first decision at which the
  add-on's input is defined, or from the baseline's trading start if that is
  later, to `2026-01-01 00:00`. For A3, that start is the first decision with
  defined ETF-flow inputs (2024).
- **Recording.** Each add-on's run, report and keep decision are recorded
  before the next add-on's spec is written. The owner may stop the sequence
  early. Untested add-ons are then recorded as not tested.

## 10. Go/no-go (owner ruling on RBT-101's review, 2026-12-01)

- **The criterion.** A strategy is a **go** only if it has a **higher
  Calmar** than B2, volatility-scaled buy-and-hold:
  - on **all three venues**,
  - at the **`base` rung**,
  - over its span on the development window, from its trading start to
    `2026-01-01 00:00`.
- **It is applied twice:**
  1. **to the core**, in RBT-103. On a no-go, no add-on is tested;
  2. **to the candidate RBT-105 would freeze**, the core plus the kept
     add-ons, before the freeze.
- **On a no-go at either step:**
  - nothing is frozen;
  - the holdout stays NOT COLLECTED;
  - the owner decides the next step.

  A revised core is a new version under §6.
- **A gate, not validation.** The go/no-go is a development gate. Passing it
  is not evidence that the strategy works.

## 11. Freeze and preregistration (RBT-105)

Before any 2026 observation is collected, RBT-105 freezes:

- the code commit, the Rulebook v2.0 digest and the kept add-on specs;
- the dataset identity used for warm-up;
- the holdout run's exact procedure (§12);
- the holdout classification rule, an owner ruling made in RBT-105 before
  the freeze, that labels the result *supportive*, *contradictory* or
  *inconclusive*;
- the ledger's state and trial count.

The freeze uses RBT-006's reviewed freeze writer. RBT-007A's code review
found a property in it: a directory renamed after it was opened takes the
files with it (CR1). RBT-105 must accept that property or fix it, by an owner
ruling, before the freeze.

## 12. The holdout, once (RBT-106)

1. **Lift the guard.** Lift the RBT-001 holdout guard
   (`HOLDOUT_OPENING_AUTHORIZED`) in RBT-106's own reviewed commit.
2. **Collect.** Collect `2026-01-01 00:00` .. `2026-06-30 23:00` through the
   RBT-003 path, and only the inputs the frozen candidate reads: the three
   venues' `1h` series plus any kept add-on's inputs.
3. **Run once.** Run the frozen candidate once, on all three venues and all
   three rungs.
   - The replay is continuous from the development window, so sub-rule
     states and the holding carry in.
   - Holdout metrics measure day-end NAV from `2026-01-01 00:00`, marked at
     that instant.
4. **Record and classify.** Record the result, whatever it is, and classify
   it by the preregistered rule. The holdout is then spent: it can never
   evaluate another version.
5. **Forward shadow trading** comes after, if the owner wants it. It needs
   its own roadmap decision. Nothing in V8 authorizes it.

## 13. Privacy, reporting and artifact location

- **Results are private (owner ruling 1, continued from RBT-007).**
  - Value-bearing files go only to the private evidence repository.
  - The public repository gets value-free indexes under
    `backtest_evidence/research_backtest_v2/`. That location is outside
    `data/` and `research_artifacts/`, as V7 §10 requires.
  - Values may be told to the owner in chat. They are never committed
    publicly.
- **Manifests.** Every run persists a dataset manifest and a run manifest:
  - code commit, strategy identity and policy version;
  - cost rung, venue and window;
  - ledger entry id.
- **Reproducibility.** Every run is reproducible byte for byte from its
  manifests. RBT-103 and RBT-106 each reproduce their runs in a fresh
  process.

## 14. Integrity, isolation and review standard

V7 §9 applies unchanged:
- **Additive-only.** No edit to a file bound by an EPIC X frozen candidate
  or certified authority, or to anything under `data/` or
  `research_artifacts/`.
- **Isolation** from the BTC-019 research modules.
- **Regressions.** The V5 recomputation and the current EPIC X candidate's
  focused suite still pass.
- **The Phase-1 integrity standard** applies in full.
- **Reviews.** Every ticket gets an independent xHigh ticket review.

EPIC Y V2 code lives in new modules in `btc_predictor/research_backtest/` and
in new test modules. Frozen EPIC Y V1 modules are reused by import and are
not edited, unless a ticket's owner ruling says otherwise.

## 15. Named limitations

- **The holdout lies in the past.** The owner and the implementers may know
  the market's broad path in 2026-H1.
  - What limits the risk: the core's values were fixed from published
    research and a stated risk preference, before any 2026 observation was
    collected, and each add-on's form is fixed before its development test.
  - It is not removed. It is reported beside the holdout result.
- **Six months is little evidence.** A Sharpe ratio of 1 over six months
  gives `t ≈ 0.7`, so *inconclusive* is a likely and honest outcome.
- **The development window was seen before.** V7's evaluation window lies
  inside it and was examined for the V1 champion (RBT-007, RBT-007A). That
  diagnosis informed the decision to rethink the strategy, not the core's
  values.
- **Modelling simplifications.**
  - Single-venue fills at the next hourly open.
  - A provisional cost ladder (BTC-181 `PROVISIONAL_RESEARCH_CALIBRATABLE`).
  - Perpetual-style carry under `stress` applied to a spot holding.
  - No market impact beyond the ladder's slippage.

## 16. Change control

- **A new policy version.** Any change to §2-§13 needs
  `RESEARCH_BACKTEST_POLICY_V9`, recorded before the affected run.
- **The holdout rule (§3, §12) cannot be relaxed.** Once RBT-106 has run,
  the holdout is spent.
