# EPIC Y V2 — Trend Core Research Backtest (Non-Certifying)

Workstream authority for EPIC Y V2. This document controls the status,
dependencies and acceptance criteria of tickets RBT-101 onward.
- It is **not** Phase-1, EPIC X or BTC-019 authority.
- EPIC Y V1 (RBT-001..RBT-008) stays in
  [`research_backtest_track_v1.md`](research_backtest_track_v1.md) under
  policy V7.

**Governing policy:**
[`RESEARCH_BACKTEST_POLICY_V8`](../policies/research_backtest_policy_v8.md).

**Strategy:** `swing_v2.0`, the trend core, defined by
[Rulebook v2.0](../strategy/bitcoin_swing_predictor_rulebook_v2_0.md).

Every rule in V8 and Rulebook v2.0 binds every ticket below.

## Why this workstream exists

EPIC Y V1 ran the frozen Phase-1 champion `swing_v1.2+completion_v1` on real
data (RBT-007), and RBT-007A diagnosed why so few of its decisions could be
evaluated.

The owner's decisions of 2026-12-01:
- **RBT-008 is not run** for that champion. The 2026-H1 holdout stays NOT
  COLLECTED and is kept for one successor.
- **The strategy is rethought rather than patched:** start simple, and
  expand only when something proves useful.
- **A long-or-cash trend core** reads price only, after seven research
  reports on published evidence.

The design brief and the research reports are working notes outside the
repository. Rulebook v2.0 and policy V8 are the authority.

## Boundaries

- **Nothing outside EPIC Y V2 changes.**
  - EPIC X, BTC-019 and EPIC T are untouched, and the sealed sample stays
    unopened.
  - Nothing before 2020-01-01 is read.
  - EPIC Y V1's records stand as they are.
- **Additive-only (policy V8 §14, from V7 §9).**
  - Code lives in new modules in `btc_predictor/research_backtest/` and new
    `btc_predictor/tests/test_research_backtest_*.py` modules.
  - Frozen EPIC Y V1 modules are reused by import, not edited.
  - A need that can only be met by editing a bound module stops the ticket
    for an owner decision.
- **Validation.** Every implementation ticket's validation includes:
  - its focused suite;
  - the BTC-180..185 and BTC-220..224 regressions;
  - the EPIC Y V1 suites;
  - the V5 recomputation regression (`95e43ee1...775a89` unchanged);
  - the current EPIC X candidate's focused suite, unchanged;
  - `compileall` and `git diff --check`.
- **Reviews.** Every ticket gets an independent xHigh ticket review under
  [`prompts/review_ticket.md`](../../prompts/review_ticket.md).
- **Privacy.** Value-bearing results are private, with value-free public
  indexes only (policy V8 §13).

## Critical path

```text
RBT-101 Rulebook v2.0 + policy V8 + this track
   ▼
RBT-102 implement the core, its replay engine and its runner
   ▼
RBT-103 development backtest of the core (2020-2025)
   ▼  (the core's go only)
RBT-104 add-ons A1..A5, one at a time
   ▼
RBT-105 go/no-go, freeze and preregistration
   ▼  (go only)
RBT-106 the 2026-H1 holdout, once
```

## RBT-101 — `ADOPT_TREND_CORE_RULEBOOK_AND_POLICY_V8`

**Status:** `DONE (2026-12-01) — independent xHigh second re-review PASS (no finding); implementation c41f209; review FAIL 2026-12-01 (one P1, F1; eight P2, F2-F9; two P3, F10-F11); owner rulings; fixes 87d10fc..fd7f775; re-review FAIL 2026-12-01 (three P2, N1-N3; one P3, N4); owner rulings; fixes 043d383..b634e5d`
**Dependencies:** RBT-007A DONE (2026-12-01); the owner's RBT-008 decision
(2026-12-01)
**Implementation effort:** high
**Review:** independent xHigh ticket review (documents)

Write the successor's authority documents from the owner-approved design
brief:
- **Rulebook v2.0** (`swing_v2.0`, the trend core);
- **policy V8**;
- **this track**;
- **pointers** in `AGENTS.md`, `docs/INDEX.md`, `CURRENT_STATE.md` and the V1
  track.

Acceptance criteria:

- **Rulebook v2.0 defines the core completely**, so RBT-102 can implement it
  without inventing semantics. It covers:
  - data and the decision clock;
  - the sub-rules, the signal and volatility;
  - target exposure and rebalancing;
  - orders, fills, costs and carry;
  - accounting and missing data;
  - warm-up and the decision record;
  - episodes, metrics and benchmarks.
- **Its free choices** are exactly the three `OWNER_FIXED` values, and every
  other value is labelled.
- **Policy V8 is recorded before any affected run.** It states:
  - the holdout's reassignment, relaxing nothing;
  - the development window's status;
  - the ledger and the deflated Sharpe ratio;
  - sensitivity, benchmarks and the report;
  - the add-on keep criterion and the go/no-go;
  - the freeze, the holdout run, privacy, isolation and limitations.
- **Owner rulings are recorded** for the five open questions. Four are
  answered by the brief's proposals. The fifth, the keep criterion and the
  go/no-go, which the brief left to V8, is answered by the owner's ruling
  on the review.
- **Nothing else changes.**
  - Rulebook v1.2, policy V7 and the V1 track's ticket records are not
    edited, apart from one pointer paragraph in the V1 track.
  - No code, configuration or data changes.
- **Value-free.** No evaluation-window result appears in any document.

### RBT-101 owner rulings (2026-12-01)

These rulings came after seven research reports and the owner's agreement
to the decision package.
- **The decision package:**
  - a long-or-cash trend ensemble core on daily prices only;
  - add-ons one at a time, basis first;
  - a ledger, stability through time and benchmarks;
  - freeze, then the holdout once, then shadow trading;
  - a new Rulebook version and policy V8.
- **The design brief:** approved with "go with the proposals as written".
  That answers its five open questions:
  1. `σ* = 0.50`;
  2. the ladder `{20, 40, 80, 160}`;
  3. breakout sub-rules, not moving-average sub-rules;
  4. the keep criterion and the go/no-go: the brief left them to V8, and
     the owner ruled on them after the review (below; V8 §9, §10);
  5. the name `swing_v2.0`.

### RBT-101 Implementation Notes

Implementing the brief needed these readings, all recorded in the
documents:

- **A new replay engine, not BTC-180's.**
  - The BTC-180 engine (`run_backtest`) sizes an entry only from a
    structural stop and a risk budget (`ARM_ENTRY` needs an
    `InitialStopResult` and an entry conviction).
  - Its ADD and TRIM need BTC-154 and BTC-157 results.
  - A target-exposure strategy cannot use it without fabricating those
    inputs.
  - RBT-102 therefore adds a small target-exposure replay engine. It reuses
    the BTC-040 bar owner, the BTC-181 ladder and `ExecutionCosts`' fill and
    fee arithmetic.
- **Costs are the BTC-181 ladder unchanged,** carry included. The `stress`
  rung's perpetual-style carry applies to the held notional (Rulebook v2.0
  §10), and V8 §15 names this as a limitation.
- **"Drawdown-adjusted return" is Calmar.** Calmar is a Rulebook v1.2 §28
  primary metric, defined in Rulebook v2.0 §18.
- **The add-on keep criterion and the go/no-go's subject** were first read
  from the brief here. The review found that the brief does not contain
  them (F1), and the owner ruled on them (below; V8 §9, §10).
- **"The core at matched average exposure" is benchmark B3,** a constant
  target equal to the compared strategy's mean exposure, rebalanced with
  the 0.10 band, with its own realized mean reported beside the target
  (Rulebook v2.0 §19). The owner ruled on this after the review (F8).
- **A "trade" is an exposure episode,** from zero to zero (Rulebook v2.0
  §18). Average R per trade is `NOT_APPLICABLE`, since no initial stop
  defines R.
- **Returns across an incomplete day are not formed** (Rulebook v2.0 §7), so
  v1.2's gapped-series limitation does not recur.
- **The zero-target trigger** (Rulebook v2.0 §9, trigger 3) adds to the
  brief's two triggers. The owner approved it on the review (F2).
- **A new publisher.** RBT-007A's `diagnosis.publish` has a fixed V1
  destination, so RBT-102 adds a parameterized V2 publisher that carries
  over its reviewed safety rules. The owner chose this on the review (F3).
- **A named limitation:** the holdout lies in the past, so the people
  involved may know its broad path (V8 §15).
- **Data coverage checked, availability facts only.**
  - The RBT-003 frozen dataset has all three venues' `1h` series from
    2020-01-01: Bitstamp with no gap, Coinbase with 5 gaps (11 hours),
    Bitfinex with 7 gaps (16 hours).
  - Funding from 2020-01-01; futures basis from 2020-06-11, with one gap.
  - ETF flows from 2024-01-11.
  - So A1 and A2 need no new collection.

### RBT-101 review outcome (2026-12-01)

**Result: FAIL.** Codex CLI (`gpt-6.1-sol`, reasoning xhigh) reviewed
`1257d13..c41f209` independently. It found one P1 finding (F1), eight P2
(F2-F9) and two P3 (F10-F11).

**What passed:**
- only the seven documents changed;
- Rulebook v1.2 and policy V7 are byte-unchanged;
- the V1 track has exactly one pointer hunk;
- the documents are value-free;
- the coverage facts match the public dataset index;
- the clock and the next-hour fill introduce no look-ahead;
- the holdout, the prohibited window and the reserve are preserved, and
  nothing is relaxed;
- `AGENTS.md` and `docs/INDEX.md` give the new authorities a narrow V2
  scope;
- no test reads a changed document.

The reviewer also judged these readings faithful or sound:
- the new engine;
- the BTC-181 rates, carry included;
- Calmar as "drawdown-adjusted return";
- episodes as trades;
- the DSR's algebra.

**Findings:**
- **F1 (P1): owner rulings recorded that the brief does not contain.**
  - The brief compares each add-on with the same frozen core. V8 §9 uses
    the core plus the add-ons already kept.
  - The brief leaves the keep criterion to V8 without proposing one.
  - The brief's go/no-go example is about the core, while V8 §10 applies it
    to the final candidate.

  These need explicit owner rulings.
- **F2 (P2):** Rulebook v2.0 §9's third trigger, selling the whole holding
  on a zero target, is not in the brief's "trade only" rule. It needs
  owner approval.
- **F3 (P2):** `diagnosis.publish` cannot be reused by import. Its
  directory (`research_backtest_v1`) and its index name are fixed, so the
  RBT-102 criterion cannot be met.
- **F4 (P2):** Carry and a fill on the same hourly bar have no stated
  order, and the two orders give different holdings.
- **F5 (P2):** Negative cash is allowed, but NAV at or below zero has no
  rule. Exposure and order sizing then become undefined.
- **F6 (P2):** It is not said which span an episode belongs to when it
  crosses a span boundary: years, half-years, the holdout.
- **F7 (P2):** Daily NAV returns are not defined as arithmetic or
  logarithmic.
- **F8 (P2):** B3's target is matched, but its band lets realized exposure
  drift. B3 itself also needs a ruling.
- **F9 (P2):** RBT-102's guard refuses "any 2026 instant", yet day
  2025-12-31 is decided and valued at `2026-01-01 00:00`.
- **F10 (P3):** The "161st complete bar" trading-start statement ignores
  the volatility estimate's own requirement when days are missing.
- **F11 (P3):** The DSR's estimator conventions are not fixed: trial-Sharpe
  variance, the skewness and kurtosis estimators, and undefined trials.

**Next:** the owner's rulings, below. RBT-102 stays blocked.

### RBT-101 owner rulings on the review findings (2026-12-01)

The owner chose the recommended option on each question:

- **F1, add-on keep criterion.** An add-on is kept only if the core plus
  the add-ons already kept, plus this add-on, has a higher Calmar than the
  core plus the add-ons already kept, on all three venues at the `base`
  rung. Every combination that ends up in the candidate has therefore been
  tested.
- **F1, the go/no-go's subject: the core first, then the final
  candidate.**
  - The core must pass after RBT-103's development backtest, before any
    add-on is tested. On a no-go, no add-on is tested and the owner
    decides.
  - The candidate (core plus kept add-ons) must pass again before RBT-105's
    freeze.

  This fits "start simple, expand when something proves useful".
- **F8, B3.** B3 holds a constant target equal to the compared strategy's
  mean day-end exposure, rebalanced with the core's 0.10 band. Its own
  realized mean exposure is reported beside that target.
- **The other fixes, approved as proposed:**
  - **F2:** a zero target always sells the whole holding (the third
    trigger stays, now owner-approved).
  - **F3:** a new EPIC Y V2 publisher module, parameterized by destination,
    carries over the safety rules RBT-007A's code review passed, with their
    regression tests. `diagnosis.py` stays untouched.
  - **F4:** within each hour, carry is charged first, then the fill is
    made (BTC-180's order).
  - **F5:** if NAV ever reaches zero or below, the whole holding is sold and
    nothing is ever bought again.
  - **F6:** an episode belongs to the span it opens in. One carried in from
    before a span is reported separately, measured from the span's start.
  - **F7:** daily returns are simple NAV returns.
  - **F9:** 2025-12-31 is decided and valued at `2026-01-01 00:00` from
    2025 bars only. Its order never fills, and no 2026 bar is read.
  - **F10:** the trading-start sentence is corrected.
  - **F11:** the deflated Sharpe uses:
    - the sample variance of the trial Sharpes;
    - the standard moment skewness and kurtosis;
    - undefined trials excluded and counted.

Each fix is a distinct commit, followed by validation and an independent
re-review.

### RBT-101 review fixes (2026-12-01)

Each finding is fixed in its own commit, as the owner ruled:

| Finding | Commit | Fix |
| --- | --- | --- |
| F1 | `87d10fc`, `fd7f775` | V8 §9 and §10 and the track: the keep criterion against the current baseline; the go/no-go for the core in RBT-103, where a no-go means no add-on is tested, and again for the candidate before the freeze; the record no longer attributes either to the brief |
| F2 | `5f842ae` | Rulebook v2.0 §9: the zero-target trigger, recorded as owner-approved |
| F3 | `cad7153` | RBT-102: a new parameterized V2 publisher that carries over the reviewed safety rules (RR1, RR3, CR1-CR7) and their tests; `diagnosis.py` untouched |
| F4 | `2577b96` | Rulebook v2.0 §10: carry before the fill on the same hourly bar |
| F5 | `179ba75` | Rulebook v2.0 §8, §9, §11, §17: the NAV stop |
| F6 | `40ccb56` | Rulebook v2.0 §18: episodes belong to the span they open in; carried-in episodes are reported apart |
| F7 | `75981ae` | Rulebook v2.0 §18: simple daily NAV returns |
| F8 | `6b1597b` | Rulebook v2.0 §19: B3 matched by its target, with its realized mean reported beside it |
| F9 | `8f1f6a7` | Rulebook v2.0 §4, §10, §17 and RBT-102's guard: the window-end decision from 2025 bars only, never filled; no 2026 bar read |
| F10 | `98e8945` | Rulebook v2.0 §13: the trading-start example qualified for missing days |
| F11 | `687f498` | V8 §7: the deflated Sharpe's estimator conventions and undefined cases |

**Validation** (documents only):
- the relative links of every changed document resolve;
- `git diff --check c41f209..fd7f775` is clean;
- only files under `docs/` changed.

**Next:** an independent xHigh re-review of the fixes.

### RBT-101 re-review outcome (2026-12-01)

**Result: FAIL.** Codex CLI (`gpt-6.1-sol`, reasoning xhigh) re-reviewed
`c41f209..474be7e` and the whole ticket range `1257d13..474be7e`
independently.

**What passed:**
- F1-F4 and F6-F11 are fixed as ruled;
- only documents changed in either range;
- Rulebook v1.2 and V7 are byte-identical, and the V1 track holds only its
  one pointer hunk;
- the documents are value-free;
- the window-end rule reads nothing from 2026, and it is compatible with
  the BTC-040 cutoff and the RBT-001 guard;
- there is no look-ahead;
- the holdout, the prohibited window and the reserve are preserved.

**F5 is partly fixed.** The NAV stop works at a core decision, but its
interaction with the benchmarks and its checking frequency remain open
(N2, N3).

**New findings:**
- **N1 (P2):** B3's target `ē` can exceed 1, because carry can push
  exposure above 1, while every target must stay within `[0, 1]`. `ē` is
  also undefined when NAV is not positive.
- **N2 (P2):** The NAV stop's forced sale conflicts with the benchmarks'
  own rules: B1 places no further orders, and B2/B3 rebalance by the band
  only.
- **N3 (P2, plausible):** The owner's wording was "if NAV ever reaches zero
  or below", but the text checks NAV only at decisions. The checking
  frequency needs the owner's ruling.
- **N4 (P3):** The statement that exposure above 1 makes trigger 2 sell
  down holds only when the excess reaches the 0.10 band.

**Next:** the owner's rulings, below. RBT-102 stays blocked.

### RBT-101 owner rulings on the re-review findings (2026-12-01)

The owner chose the recommended option on each question:
- **N1:** B3 targets `min(ē, 1)`, and the report says when the cap
  applied. If `ē` cannot be computed, because a day-end NAV was zero or
  below, B3 is not run for that venue and rung, and that is reported.
- **N2:** the NAV stop applies to every benchmark and overrides its own
  order rule. A benchmark whose NAV stop comes into force sells its whole
  holding and never buys again.
- **N3:** the NAV stop is checked at each decision only. A day with no
  decision waits for the next decision.
- **N4** is a correction of the text to agree with the band rule. It needs
  no ruling.

Each fix is a distinct commit, followed by validation and an independent
re-review.

### RBT-101 re-review fixes (2026-12-01)

Each finding is fixed in its own commit, as the owner ruled:

| Finding | Commit | Fix |
| --- | --- | --- |
| N1 | `043d383` | Rulebook v2.0 §19: day-end exposure defined; B3 targets `min(ē, 1)` and reports the cap; B3 is not run (`NOT_RUN_UNDEFINED_MEAN_EXPOSURE`) when `ē` is undefined |
| N2 | `eb6e260` | Rulebook v2.0 §19: the NAV stop applies to every benchmark and overrides its order rule |
| N3 | `5bdb2c1` | Rulebook v2.0 §11: the NAV stop is checked at decisions only |
| N4 | `b634e5d` | Rulebook v2.0 §9: exposure above 1 is sold down by trigger 2 only once the excess reaches 0.10 |

These fixes also complete F5: the NAV stop's benchmark interaction (N2) and
its checking frequency (N3).

**Validation** (documents only):
- the relative links of every changed document resolve;
- `git diff --check 0ecde1f..b634e5d` is clean;
- only files under `docs/` changed.

**Next:** an independent xHigh re-review of the fixes.

### RBT-101 second re-review outcome (2026-12-01); RBT-101 DONE

**Result: PASS, with no finding.** Codex CLI (`gpt-6.1-sol`, reasoning
xhigh) re-reviewed `474be7e..4f71c9d` and the whole ticket range
`1257d13..4f71c9d` independently. The review ran on 2026-12-02 and is
recorded with the ticket's 2026-12-01 work.

**N1-N4 and F5:**
- N1-N4 are fixed as ruled;
- F5 is completed by N2 and N3;
- F1-F4 and F6-F11 still hold;
- the fixes agree with the owner's rulings and add no further strategy
  choice.

**Every acceptance criterion is met.**
- No remaining case requires RBT-102 to invent strategy semantics.
- The three `OWNER_FIXED` choices are labelled.
- V8 is recorded before any affected run.
- The owner's questions are recorded, with the brief's choices and the
  later rulings kept apart.
- Only the seven documents changed. Rulebook v1.2 and V7 are byte-identical,
  and the V1 track holds one pointer hunk.
- The documents are value-free.

**The window boundaries and the guard.**
- There is no look-ahead.
- The guard stays shut, and the prohibited, holdout and reserve windows
  are refused.
- The window-end rule is compatible with the BTC-040 cutoff and the
  RBT-001 guard, at `2026-01-01 00:00` and at `2026-07-01 00:00`.

**There are no owner questions for RBT-101.** The holdout classification
and the freeze writer's CR1 property stay with RBT-105.

**RBT-101 is DONE.** RBT-102 is READY.

## RBT-102 — `IMPLEMENT_TREND_CORE_V1`

**Status:** `READY — RBT-101 DONE (2026-12-01)`
**Dependencies:** RBT-101 DONE
**Implementation effort:** xHigh
**Review:** independent xHigh ticket review

Implement Rulebook v2.0 §3-§19 as new modules:

- **a decision owner:** sub-rules, signal, volatility, target, rebalance
  triggers, decision record;
- **a target-exposure replay engine:** fills, costs, carry, accounting,
  day-end NAV, episodes;
- **the metrics and benchmarks B1-B3;**
- **a runner** that reads the RBT-003 frozen dataset through the existing
  reader, writes the ledger entry and publishes its outputs.

Acceptance criteria:

- **Point in time.** A decision at `D+1 00:00` reads only bars closed by
  that instant. A property test shows no input is visible before its
  modelled availability.
- **Hand-computed fixtures** cover every Rulebook v2.0 rule:
  - strict channel comparisons;
  - sub-rule start and state persistence;
  - incomplete days, with no decision and no return across the gap;
  - the volatility estimate and scale;
  - all three triggers and `Δ = 0`;
  - fills at the next bar, lapses, cash limits, carry and negative cash;
  - trading start;
  - day-end NAV;
  - episodes and every §18 metric, with its undefined cases;
  - B1-B3.
- **Reuse, not copies.**
  - Daily bars come from `build_canonical_market_bars`.
  - Rung costs come from the BTC-181 owner.
  - Fill price and fee come from `ExecutionCosts`.
  - No formula is duplicated from an owner.
- **Declared input surface (V8 §5).** A test fails if the decision owner
  reads anything but the venue's bars.
- **Numbers.** Arithmetic uses one fixed numeric context, chosen and
  recorded here, with no zero-fill.
- **Determinism.** Outputs are byte-identical under `PYTHONHASHSEED`
  0/1/8675309, input reordering and an alternate cwd.
- **Safe outputs.** Outputs are written only through a new EPIC Y V2
  publisher module (owner ruling on RBT-101's review, F3).
  `diagnosis.publish` cannot be reused as it is, because its directory
  (`research_backtest_v1`) and its index name are fixed.
  - The new module is parameterized by destination: the public index
    directory `backtest_evidence/research_backtest_v2/`, the private
    directory and each output's name.
  - It carries over every publication safety rule that RBT-007A's code
    review passed (RR1, RR3 and CR1-CR7), with their regression tests:
    - all-or-nothing publication with rollback;
    - the destination checks;
    - registration before writing;
    - identity before the first byte;
    - emptying on refusal.
  - `diagnosis.py` is not edited, and nothing goes through
    `runner._write_fresh`.
  - Private outputs can never land in the public repository.
- **Window guard.** The RBT-001 holdout guard stays shut. No observation at
  or after `2026-01-01 00:00` is read: no bar that starts at or after that
  instant, and no fill on one. The decision and day-end NAV at
  `2026-01-01 00:00`, for day 2025-12-31, use 2025 bars only. That
  decision's order is recorded `NOT_FILLED_WINDOW_END` (Rulebook v2.0 §4,
  §10; owner ruling on the review, F9).
- **Mutation testing** of the decision owner and the engine. Every
  surviving mutant is either killed or argued equivalent.
- **No run on real data** in this ticket. RBT-103 runs it.

## RBT-103 — `DEVELOPMENT_BACKTEST_TREND_CORE_V1`

**Status:** `BLOCKED — waits for RBT-102`
**Dependencies:** RBT-102 DONE
**Implementation effort:** high
**Review:** independent xHigh ticket review (code), then a check of the run

Run the development protocol of policy V8 §8 on the RBT-003 frozen dataset,
on the owner's PC.

Acceptance criteria:

- **The run plan is fixed before the run.** The ledger entries for the core,
  B1-B3 and the sensitivity variants are written before any result exists.
- **The runs:** the core and B1-B3 on three venues × three rungs, plus the
  sensitivity variants at `base`.
- **The private report** carries:
  - every Rulebook v2.0 §18 metric, with counts;
  - the DSR with the trial count;
  - stability through time;
  - decision-record counts;
  - cross-venue dispersion;
  - the core's go/no-go (V8 §10).
- **The core's go/no-go** is recorded. On a no-go, RBT-104 does not start,
  and the owner decides the next step.
- **The public index** is value-free.
- **Reproduction:** every output reproduced byte for byte in a fresh process.
- **Development evidence only.** No value is selected from the sensitivity
  runs.

## RBT-104 — `TEST_TREND_CORE_ADDONS_V1`

**Status:** `BLOCKED — waits for RBT-103 (the core's go only)`
**Dependencies:** RBT-103 DONE with the core's go
**Implementation effort:** high, per add-on
**Review:** independent xHigh ticket review for each add-on's spec and code,
then a check of its run

Test the add-ons A1-A5 one at a time, in order, under policy V8 §9. Each
add-on is a sub-step: `RBT-104-A1` through `RBT-104-A5`.

Acceptance criteria, for each add-on:

- **Spec first.** The spec is written, hashed, entered in the ledger and
  approved by the owner before the add-on's first run.
- **Drop-out on missing input.** The implementation shows `q_i = 1` when the
  input is missing, stale or undefined. It never blocks a decision.
- **The comparison** is against the current baseline on three venues ×
  three rungs, over the comparison span.
- **The keep decision** applies the V8 §9 criterion mechanically and is
  recorded before the next add-on's spec.
- **Privacy.** A private report and a value-free public index, reproduced
  byte for byte.

## RBT-105 — `FREEZE_TREND_CORE_AND_PREREGISTER_V1`

**Status:** `BLOCKED — waits for RBT-104`
**Dependencies:** RBT-104 DONE, or stopped early by the owner
**Implementation effort:** high
**Review:** independent xHigh ticket review

Acceptance criteria:

- **The go/no-go (V8 §10)** is evaluated on the candidate (core plus kept
  add-ons) and recorded. On a no-go, the ticket stops and nothing is
  frozen.
- **The holdout classification rule** is an owner ruling, recorded before
  the freeze.
- **The CR1 property** of RBT-006's freeze writer is accepted or fixed, by
  an owner ruling, before the freeze.
- **The freeze** is made before any 2026 observation is collected (V8 §11):
  - code commit;
  - Rulebook v2.0 digest;
  - add-on specs;
  - dataset identity;
  - holdout procedure;
  - classification rule;
  - ledger state.

## RBT-106 — `EVALUATE_TREND_CORE_HOLDOUT_ONCE_V1`

**Status:** `BLOCKED — waits for RBT-105 (go only)`
**Dependencies:** RBT-105 DONE with a go
**Implementation effort:** high
**Review:** independent xHigh ticket review

Acceptance criteria, as in policy V8 §12:

- **The guard** is lifted in this ticket's own reviewed commit.
- **Collection** covers only the inputs the frozen candidate reads, for
  `2026-01-01 00:00` .. `2026-06-30 23:00`, through the RBT-003 path.
- **One run,** continuous from the development window, on three venues ×
  three rungs.
- **The record** holds the result, whatever it is, classified by the
  preregistered rule, with V8 §15's limitations beside it.
- **Privacy.** A private report and a value-free public index, reproduced
  byte for byte.
- **The holdout is then spent.**

## Next EPIC Y V2 tasks

| ticket | task | status |
| --- | --- | --- |
| RBT-101 | `ADOPT_TREND_CORE_RULEBOOK_AND_POLICY_V8` | DONE (2026-12-01) — independent xHigh second re-review PASS (no finding); implementation `c41f209`; review FAIL (F1 P1, F2-F9 P2, F10-F11 P3), fixes `87d10fc`..`fd7f775`; re-review FAIL (N1-N3 P2, N4 P3), fixes `043d383`..`b634e5d`; owner rulings on both |
| RBT-102 | `IMPLEMENT_TREND_CORE_V1` | READY — RBT-101 DONE (2026-12-01) |
| RBT-103 | `DEVELOPMENT_BACKTEST_TREND_CORE_V1` | BLOCKED — waits for RBT-102 |
| RBT-104 | `TEST_TREND_CORE_ADDONS_V1` | BLOCKED — waits for RBT-103 (the core's go only) |
| RBT-105 | `FREEZE_TREND_CORE_AND_PREREGISTER_V1` | BLOCKED — waits for RBT-104 |
| RBT-106 | `EVALUATE_TREND_CORE_HOLDOUT_ONCE_V1` | BLOCKED — waits for RBT-105 (go only) |
