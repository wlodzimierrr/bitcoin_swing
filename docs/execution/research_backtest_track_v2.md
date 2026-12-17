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

**Status:** `DONE (2026-12-03) — independent xHigh sixth re-review PASS (no finding); implemented 2026-12-02 (implementation 4f8e3ae; owner rulings 2026-12-02 on RBT-007's frozen-code guard, 7979e47, and on RBT-007A's loaded-owner check, f3764ea); independent xHigh review FAIL 2026-12-02 (four P2, F1-F4; one P3, F5); owner rulings 2026-12-02; fixes 8bc6f91, 47bd3a6, 0dce411, 6e7909a, 1db7f53, validated; re-review FAIL 2026-12-02 (three P2, N1-N3; one P3, N4); owner rulings 2026-12-02; fixes 1d4026d, 655e804, 1cd64c3, 0d78c99, validated; second re-review FAIL 2026-12-02 (two P2, R1-R2); owner rulings 2026-12-02; fixes 54b1f34, e82b040, validated; third re-review FAIL 2026-12-03 (one P2, T1); owner ruling 2026-12-03; fix ff5d59a, validated; fourth re-review FAIL 2026-12-03 (one P2, U1); owner ruling 2026-12-03; fix 586788f, validated; fifth re-review FAIL 2026-12-03 (one P2, V1); owner ruling 2026-12-03; fix d365ff8, validated`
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

### RBT-102 Implementation Notes

**What was built.** Five new modules in `btc_predictor/research_backtest/`
and five new test modules, all additive. No owner, frozen EPIC Y V1 module,
configuration, `data/` or `research_artifacts/` file changed;
`diagnosis.py` is untouched.

| Module | Owns |
| --- | --- |
| `trend_core.py` | the decision owner: sub-rules, signal, volatility, target, NAV stop, triggers, `Δ`, the benchmarks' order rules |
| `trend_engine.py` | the target-exposure replay engine: the clock, fills, costs, carry, accounting, day-end NAV, the decision record |
| `trend_metrics.py` | episodes, every §18 metric with its counts and undefined reasons, and V8 §7's DSR |
| `trend_publish.py` | the parameterized EPIC Y V2 publisher (owner ruling F3) |
| `trend_runner.py` | the runner: the frozen dataset, V8 §8's plan, the ledger, the manifests, the public index and the command line |

**Reuse.**
- **Daily bars.** At each decision instant, day `D`'s hours go through
  RBT-001's `replay_market_bars_at`: BTC-040's `build_canonical_market_bars`
  with that instant as the cutoff, behind the RBT-001 window guard. A test
  shows that the daily series every decision reads equals what BTC-040
  derives from the whole series at that instant.
- **Costs.** The rung is a resolved BTC-181 `CostProfile`. Fill price, fee
  and carry are `ExecutionCosts.fill_price`, `.fee` and `.funding` (carry:
  `funding(q × open, days = 1/24)` per hourly bar). No cost formula is
  written in the engine, which a test checks.
- **The dataset** is read as RBT-007 read it: `dataset_build.load_dataset`,
  the private commit, the public index byte for byte, and the frozen inputs
  rebuilding the stored manifests.

**The numeric context (criterion "Numbers").** 28 significant digits,
`ROUND_HALF_EVEN`, exponent bounds ±999,999, and the traps
`InvalidOperation`, `DivisionByZero` and `Overflow`. This is Python's
default arithmetic, which every reused owner has been tested under. It is
fixed, so a caller's context changes no result. Every public function of the
three computing modules applies it, and so does every public record and
property that does arithmetic or renders a number (review F3). Tests run
them under other contexts.
`ln`, `exp` and `sqrt` are the `decimal` module's correctly rounded
functions. No float enters, and nothing missing becomes a zero.

**Readings the Rulebook leaves to the implementation.** None changes a
decision, an order, a fill or the accounting. They fix how a few reported
quantities are counted.

1. **The first decision instant** is `2020-01-02 00:00`, which decides the
   data window's first day. `2020-01-01 00:00` would decide a day of the
   prohibited window, so it has no record.
2. **A span's days.** A span's NAV series runs from the day-end NAV at its
   first instant to the one at its last (§18). The day-end NAV at instant
   `t` closes day `t − 1`, so the span's days are those that end at the
   instants after the first. The first instant's NAV is the starting mark.
   Per-day quantities are taken over those days:
   - daily returns;
   - time in market;
   - mean day-end exposure, which is B3's `ē` (§19);
   - mean day-end NAV, for turnover;
   - per-year mean exposure.
3. **An undefined daily return.** A return-based metric (Sharpe, Sortino,
   expected shortfall, the DSR's `SR`) is undefined, with its reason, when
   any daily return in its span is undefined. It is never computed over the
   defined returns alone.
4. **Benchmark first orders.** §19's order at the trading start's decision
   and each later one until a fill is recorded with the trigger
   `BENCHMARK_FIRST_ORDER`. A fill is `FILLED` or `BUY_REDUCED_BY_CASH`.
5. **A reduced buy** takes the largest quantity found from the owners' price
   and fee. The estimate is cash divided by the price plus its fee. It is
   then stepped down one unit in the last place until the quantity's
   notional plus its fee fits within cash.
6. **Carry in the record.**
   - A fill carries its bar's own carry (`carry_since_record`). That is the
     carry from its decision to the fill, since an order fills on the first
     bar from its instant.
   - Each day-end point carries the day's carry.
7. **Episode statistics.**
   - A winner returns above 0 and a loser below 0.
   - The losing streak runs in episode order.
   - Concentration is the five largest P&Ls over the total closed P&L. It is
     undefined when that total is 0.
   - Profit factor is undefined without a losing episode.
   - Holding time is the sorted list of closed-episode durations in hours.
8. **Turnover** is traded fill notional in `[first, last)`, divided by the
   mean day-end NAV over the span's days, times `365 / days`.
9. **Longest drawdown** counts days whose NAV is strictly below the peak
   before them, the first instant's NAV included.
10. **Episode membership.** An episode belongs to a span when its opening
    fill's bar starts in `[first, last)`. A fill on the bar at a span's last
    instant belongs to the next span; none exists at the window's end.
11. **The DSR's normal functions** are computed in `Decimal`: `Φ` by its
    everywhere-convergent series, to an absolute accuracy of about 1e-27,
    and `Φ⁻¹` by bisection on `Φ`. `Φ⁻¹` is defined only for `p` in
    `[1e-15, 1 − 1e-15]`, where its error stays below 1e-12, and refuses
    outside it, since in the far tail `Φ`'s rounding moves it by up to about
    1 (owner ruling on the re-review, N4). The DSR only asks for `p ≥ 1/2`.
    Both agree with the standard library's to better than 1e-10 at the
    tested points. `Φ` is clamped into `[0, 1]`, which rounding in the far
    tail could otherwise leave by about 1e-27 (owner ruling on the review,
    F5).
12. **An incomplete day's record** carries the state of the last evaluated
    decision (owner ruling on the review, F4). Its sub-rules' `changed` flags
    are false, since no state changes at that instant.

**The ledger (V8 §7).** Each plan is a new private directory,
`research_backtest_v2/plans/<plan id>/`, whose files are never rewritten.
1. `ledger_planned.json` holds every entry:
   - id, purpose and label;
   - spec and spec hash;
   - venue and rung;
   - the plan's code commit and dataset identity.

   The publisher writes it before the first run.
2. As each run ends, its own `completion_<entry id>.json` completes its
   entry, before the next run starts (owner ruling on the review, F1). A
   run that produced a result first publishes, on its own,
   `digest_<entry id>.json`: that result's digest, bound to the planned
   file and the entry (owner ruling on the fifth re-review, V1). The
   publisher then writes the completion together with the run's result
   file, all or nothing. The completion carries:
   - the entry's status: `COMPLETED`, `FAILED` with the refusal code, or
     `NOT_RUN_UNDEFINED_MEAN_EXPOSURE` with its reason;
   - its result digest;
   - the planned file's digest, which it binds.
3. After the last run, `ledger_completed.json` summarizes every completion.

The publisher links a run's result before its completion, and a plan
refuses unless every run's file names sort that way. An abrupt exit between
the two links leaves the result alone. The run ended and produced it, so
the reader completes that entry as `COMPLETED` from the result, marked
recovered (owner ruling on the re-review, N1). The result must hold exactly
the bytes its digest record names, as a completion's result must hold the
bytes its completion names, so any changed byte refuses (owner ruling on
the fifth re-review, V1). Its structure is also checked, as a sanity layer
since V1 that is no longer claimed complete. The result must have exactly
a result's fields. Its run and dataset manifests must be the planned ones
for that entry: the plan's run identity and dataset, and the entry's id,
venue, rung, window and strategy kind (owner ruling on the second
re-review, R1). Its engine record must name everything the plan fixes
before the run: the planned engine and decision-owner versions, the venue,
strategy, parameters, cost profile, window and starting NAV. Its strategy
record must be one the decision owner writes: exactly a kind and a target,
a target only for B3, and B3's a canonical decimal in `[0, 1]` (owner
ruling on the third re-review, T1). Every other field the plan or the
window fixes must be the planned one: the engine record's first and last
instants, one record and one day end at each decision instant with the day
it closes, the metrics record's version and last instant, and B3's
`compared_to`. Every fixed-shape record inside must have exactly its field
names (owner ruling on the fourth re-review, U1). Each record's sub-rules
must be one per planned ladder rung, in ladder order, each with that
rung's lookback, and each nested fill must name its record's decision
instant (V1). Its values, the run's outputs, are not checked by the
structure, nor whether they agree with each other, B3's target among
them, since that comes from its core's run; only `verify` can do that. An
entry whose run never ended, or ended after its digest record but before
its result, stays `INCOMPLETE`, so an interrupted plan keeps every
finished run.

The ledger reader refuses:
- a completion that does not bind its planned file;
- a completion whose status, digest, reason and result disagree (owner
  ruling on the re-review, N2). `COMPLETED` needs a digest, no reason and
  a result file with exactly that digest. `FAILED` and
  `NOT_RUN_UNDEFINED_MEAN_EXPOSURE` need a reason, no digest and no result
  file;
- a digest record that is not exactly the bytes the runner writes for its
  plan and entry; a completed entry whose digest record is missing or
  names another digest; a digest record for an entry without a result
  (V1);
- a result left without its completion that has no digest record, or other
  bytes than it names (V1), or that is not this plan's result of that
  entry by its structure: an emptied or partial file, a header-only file,
  or another plan's, code commit's or dataset's result;
- a summary that disagrees with the completions. A recovered entry has
  none, so a summary never agrees with one;
- a completion, a digest record or a result naming no planned entry.

`trial_count` gives `N`. It counts distinct spec hashes with a produced
result, leaving out benchmarks, and counts one configuration across venues
and rungs once.

**The runner.**
- **The plan** is V8 §8's:
  - the core and B1-B3 on every venue under every rung;
  - the six sensitivity variants (`SENSITIVITY_ONLY_NOT_SELECTION`) at
    `base` on every venue.

  That is 54 entries, each venue's core before its benchmarks.
- **Spans.** Each run is measured from its own trading start to the
  window's end instant, with per-year spans.
- **B3** takes `min(ē, 1)` from the core's run on the same venue and rung,
  and reports its own realized mean exposure beside it. After a refused core,
  B3 is `NOT_RUN_UNDEFINED_MEAN_EXPOSURE` with the reason `CORE_RUN_FAILED`,
  and the plan continues (owner ruling on the review, F2).
- **Commands.** `run` refuses an existing plan. `verify` recomputes in a
  fresh process and compares every stored file byte for byte, refusing any
  extra file. It first reads the plan's ledger. A plan the reader refuses,
  or one without its closing summary, refuses before the dataset is loaded
  or anything runs (owner ruling on the re-review, N3). The stored entries
  must equal the current plan's before the dataset is loaded. The planned
  file `verify` would write, with its code commit, dataset identity and
  ticket, must equal the stored one byte for byte before anything runs
  (owner ruling on the second re-review, R2).
- **No launcher.** There is no frozen-code launcher like RBT-007's, since no
  preregistration exists before RBT-105. The run records its code commit and
  refuses uncommitted tracked changes (`dataset_build.code_commit`).
- **The public directory** `backtest_evidence/research_backtest_v2/` is
  created with a value-free README, since the publisher never creates a
  public directory.

**Owner ruling on the V1 frozen-code guard (2026-12-02).** RBT-007's test
`test_the_loaded_repository_code_is_the_frozen_commit` checks that every
repository module loaded in a test process is byte-identical to RBT-007's
frozen commit `2be45add`. The five new modules did not exist then, so a
full-suite run fails it, as RBT-007A's `diagnosis.py` did. The V2 boundary
sends an edit of a V1 file to the owner. The owner chose to extend the
guard's exemption, `_POST_FREEZE_MODULES`, to exactly the five new modules,
as was done for `diagnosis.py`. The guard still checks that each is absent
from the frozen commit, and still checks every other loaded module byte for
byte. It is a tests-only edit in its own commit; no frozen module changes.

**Owner ruling on RBT-007A's loaded-owner check (2026-12-02).** The full
suite then failed one more V1 guard. RBT-007A's test
`test_the_loaded_owners_are_the_frozen_commits` calls the frozen
`diagnosis.require_code`, which requires every repository module loaded in
the process to match `2be45add`. Pytest loads the five new modules when it
collects their tests, but the diagnosis's launched process never imports
them. The test passed alone and failed once any trend test module was
collected. The owner chose to hide exactly the five modules for that check
only:
- the test loads them first, whatever the test order;
- it checks that each is absent from the frozen commit;
- it removes them from `sys.modules` with `monkeypatch`, which restores
  them after the test.

Every other loaded module is checked as before. It is a tests-only edit in
its own commit (`f3764ea`); `diagnosis.py` and `runner.py` are unchanged.

**Tests.** 162 new tests in five modules (142; six from the review fixes,
six from the re-review fixes, two from the second re-review fixes, one
from the third re-review fix, two from the fourth and three from the
fifth), on
synthetic fixtures only (`rbt102_trend_fixtures.py`: hand-built
hourly bars of one venue, each day flat at its close after a first hour that
opens at its own open).

| Module | Tests | Covers |
| --- | --- | --- |
| `test_research_backtest_trend_core.py` | 46 | §5-§9, §11, §19 by hand; the input surface; the numeric context |
| `test_research_backtest_trend_engine.py` | 36 | the clock, fills, costs, carry, lapses, cash limits, the NAV stop, the window end, day-end NAV, the point-in-time property, determinism, reuse |
| `test_research_backtest_trend_metrics.py` | 23 | every §18 metric and its undefined cases, episodes and spans, the DSR and `Φ⁻¹`'s domain |
| `test_research_backtest_trend_publish.py` | 21 | RR1, RR3 and CR1-CR7 ported from RBT-007A's tests, and the parameterized destination |
| `test_research_backtest_trend_runner.py` | 36 | V8 §8's plan, the ledger, its per-run completions and digest records and the reader's checks, recovery after an abrupt exit, its digest and its structure, B3's match, cap and refused core, the value-free index, the command line, `verify`'s refusals and plan checks, determinism |

The criteria's checks:
- **Point in time:**
  - every decision's daily series equals BTC-040's derivation at its
    instant;
  - removing every bar at or after any instant changes no earlier record
    and no earlier day-end;
  - every fill lies on a bar in `[decision, next decision)`.
- **Declared input surface:**
  - the owner refuses anything but one venue's daily `OhlcvBar` records,
    closed and available by the instant;
  - a recording test shows it reads only identity, `timestamp`,
    `ingested_at` and `close`;
  - its imports are exactly the standard library and
    `btc_predictor.data.ohlcv`.
- **Determinism:** the plan's outputs are byte-identical in fresh processes
  under `PYTHONHASHSEED` 0, 1 and 8675309, from three working directories,
  and the engine's under shuffled input.
- **Window guard:**
  - a bar at `2026-01-01 00:00` or before 2020 refuses;
  - the order at `2026-01-01 00:00` is `NOT_FILLED_WINDOW_END`, with its
    day-end NAV marked on 2025 bars;
  - the holdout, prohibited and reserve windows refuse;
  - `HOLDOUT_OPENING_AUTHORIZED` stays `False`.
- **Safe outputs:**
  - `diagnosis.py`, `runner.py` and `preregistration.py` are pinned to
    their digests;
  - no V2 module imports the runner or the diagnosis, or uses
    `_write_fresh`.

**Mutation testing.** No mutation tool is installed, so a scratch AST
mutator (not committed) made one change per mutant. The changes were:
- every comparison's boundary or sense;
- every arithmetic and augmented-assignment operator;
- every `and`/`or`;
- every `not` and unary minus;
- every boolean, integer and numeral-string constant;
- the negation of every `if`, conditional expression and `while`.

Annotations, docstrings and refusal messages were not mutated. Each mutant
ran the decision owner's and the engine's tests after a passing control.

| Round | `trend_core.py` killed | `trend_engine.py` killed |
| --- | --- | --- |
| 1, the first tests | 232 of 267 | 147 of 185 |
| 2, kill tests added | 263 of 267 | 172 of 184 |
| 3, before the review | 265 of 267 | 167 of 175 |
| 4, after the review fixes | 265 of 267 | 173 of 181 |

Neither re-review's fixes change either module, so round 4 stands.

The tests added between rounds cover edges the hand fixtures had not
reached:
- immutable records;
- record encodings;
- non-UTC instants;
- zero, fractional and sub-unit closes, holdings, cash and NAV;
- a repeated day inside the channels and beyond them;
- a sample deviation over three returns;
- a buy estimate that must step down;
- exact day-end bounds;
- unknown venues;
- a one-bar series.

Engine round 2 also found redundant conditions in the day-end marking. They
were simplified without any change in behaviour.

**The ten survivors of rounds 3 and 4 are equivalent**, each argued below.
The review judged them equivalent. Round 4's six new engine mutants, in the
review fixes' code, were all killed.

| Module and site | Mutant | Why it is equivalent |
| --- | --- | --- |
| `trend_core.py`, the volatility scale | `σ̂ ≤ σ*` becomes `σ̂ < σ*` | At `σ̂ = σ*`, `σ* / σ̂` is exactly 1, the value `v = 1` gives. |
| `trend_core.py`, the core's target | `s × v × Q` becomes `s × v / Q` | `Q` is 1 for the core alone (§8), and no add-on exists before RBT-104. RBT-104's tests must kill it. |
| `trend_engine.py`, `AFFORDABLE_STEPS` | 64 becomes 65 | A bound on the step-down loop. The estimate fits within a step or two. |
| `trend_engine.py`, two window assertions | `and` becomes `or` | The guard admits only the data and holdout windows, both bounded, so both operands are always true. |
| `trend_engine.py`, the fill window | `< decision + 1 day` becomes `≤` | An order still pending at the next instant lapses before any bar starting then is replayed. |
| `trend_engine.py`, the order's side | `Δ > 0` becomes `Δ ≥ 0` | `Δ = 0` never becomes an order (`NO_ORDER_ZERO_QUANTITY`). |
| `trend_engine.py`, three unreachable guards | the holding-without-a-price guard, and the one-daily-bar-per-day guard (two mutants) | Each guards a state the code cannot produce. A held quantity was bought on a bar whose close is then known, and one day's hours derive at most that day's bar. |

**Validation (2026-12-02).**
- **The full suite** at `7979e47`: 9,385 passed, 3 skipped, 1 xfailed and
  1 failed in 6,424.69s. That is the 9,244 baseline plus the 142 new tests.
  The one failure was RBT-007A's loaded-owner check, fixed in `f3764ea`
  under the second ruling above.
- **After the fix,** RBT-007A's diagnosis tests, RBT-007's runner tests and
  the five trend test modules together: 296 passed, 0 failed, in 1,495.07s.
  The fixed test also passes alone and after the five trend modules, and
  tests run after it still find them loaded.
- **The full suite was not rerun** after the fix, which edits one test; the
  suite's 9,385 other tests passed before it.
- **The V5 recomputation regression:** `95e43ee1...775a89` unchanged.
- `compileall` and `git diff --check` pass.
- **Nothing ran on real data.** No database was connected, and the holdout
  stays NOT COLLECTED.

### RBT-102 review outcome (2026-12-02)

**Result: FAIL.** Codex CLI (`gpt-6.1-sol`, reasoning xhigh) reviewed
`1e855c2..be91dd6` independently. It found four P2 findings (F1-F4) and one
P3 (F5), each reproduced by a synthetic probe.

**What passed:**
- exactly the 16 scoped files changed: no frozen V1 module, shared owner,
  configuration, `data/`, `research_artifacts/` or EPIC X-bound file;
- both guard commits apply their rulings exactly. Only the five named
  modules are hidden from RBT-007A's check, and the same module objects
  are restored after it;
- the criteria on point in time, reuse, the declared input surface,
  determinism (seeds, working directories, input order), safe outputs
  (RR1, RR3, CR1-CR7) and the window guard;
- Rulebook v2.0 §3-§13, §18 and §19 on inspection, apart from the findings;
- V8 §8's 54-entry plan;
- all eleven readings in the Implementation Notes. None needs an owner
  ruling;
- the ten mutants argued equivalent;
- no holdout or prohibited-window exposure in the development path.

**Findings:**
- **F1 (P2): completed runs are lost from the ledger on an interruption.**
  Completions are kept in memory and written only when the whole plan
  ends. V8 §7 completes each entry's status and digest when its run ends.
  A plan interrupted after its first run leaves that run `INCOMPLETE`, and
  the trial count leaves it out.
- **F2 (P2): a refused core aborts the plan at its B3.** A failed core is
  not kept, so B3 on the same venue and rung refuses the plan as
  misordered. No later venue runs, and the failures are not published.
- **F3 (P2): serialization escapes the fixed numeric context.**
  `EngineRun.as_record()` calls the BTC-181 profile's `as_record()`, which
  computes the round-trip cost fraction, under the caller's context.
  `Fill`'s NAV properties use it too. Under a narrow context the same run
  serializes to different bytes.
- **F4 (P2): an incomplete-day record drops the persisting state.** §12
  keeps the sub-rule states and `σ̂`, and §17 has every record carry the
  channels, states, `s`, `σ̂` and `v`. The `NO_DECISION_INCOMPLETE_DAY`
  record leaves them null.
- **F5 (P3): the DSR can leave `[0, 1]`.** Rounding in the `Φ` series can
  give a value above 1 in the far tail, and the reflection a value below 0.
  The error is about 1e-27, and the DSR is never a gate.

Two blank lines at the end of two new test files are whitespace only.

**Next:** the owner's rulings, the fixes as distinct commits, and an
independent re-review. RBT-102 stays IN_PROGRESS, and RBT-103 stays blocked.

### RBT-102 owner rulings on the review findings (2026-12-02)

The owner chose the recommended option on each question:
- **F1, per-run completions and a final summary.** As each run ends, the V2
  publisher writes its result file and a `completion_<entry id>.json`
  together, all or nothing. Each completion binds the planned file's
  digest, and none is ever rewritten. `ledger_completed.json` is still
  written at the plan's end and must agree with them. The ledger reader and
  the trial count read the per-run completions, so an interrupted plan
  keeps every finished run. A regression interrupts a plan between runs.
- **F2, B3 after a refused core.** B3 is `NOT_RUN_UNDEFINED_MEAN_EXPOSURE`
  with the reason `CORE_RUN_FAILED`. This is §19's status for an undefined
  `ē`, as when the core never reaches its trading start. The plan
  continues. A misordered plan still refuses. A regression refuses one
  venue's core in the full plan.
- **F3, the fixed context.** Every public record and property of the trend
  modules that does arithmetic applies the fixed numeric context. A
  regression serializes one run under `Context(prec=1)`.
- **F4, the incomplete-day record.** It carries the state of the last
  evaluated decision, the one `latest_bar_date` names: each sub-rule's
  channels and state, `s`, the returns count, `σ̂`, `v` and that bar's close.
  NAV, `w`, `Q`, `w*`, the triggers and `Δ` stay null, since no decision is
  made. Before any evaluation, all of them stay null. A persistence
  regression replaces the old expectation.
- **F5, `Φ` clamped.** `Φ` and its reflection are clamped into `[0, 1]`,
  with tail regressions at `±11`.

The two stray blank lines are removed in the commits that touch those
files.

### RBT-102 review fixes (2026-12-02)

Each finding is fixed in its own commit, as the owner ruled. Only the four
computing modules and their four test modules changed. No owner, frozen
V1 module, configuration, `data/`, `research_artifacts/` or EPIC X-bound
file changed, and the publisher is unedited.

| Finding | Commit | Fix |
| --- | --- | --- |
| F3 | `8bc6f91` | The parameter, sub-rule and strategy records, `Fill`'s NAV properties, `EngineRun.as_record()` and the span's P&L and return apply the fixed numeric context. Regressions serialize runs and records under `Context(prec=1)` and other narrow contexts. The stray blank line at the end of the core's and the metrics' test modules is removed. |
| F5 | `47bd3a6` | `Φ` is clamped into `[0, 1]`, and its reflection with it. Regressions: `Φ(11) = 1`, `Φ(−11) = 0`, and the review's tail returns give a DSR of 1 and, negated, 0. |
| F4 | `0dce411` | An incomplete day's record carries the last evaluated decision's channels, states, `s`, returns count, `σ̂`, `v` and close, with each sub-rule's `changed` false. The decision fields stay null. Before any evaluation, all thirteen fields stay null. |
| F2 | `6e7909a` | After a refused core, its B3 is `NOT_RUN_UNDEFINED_MEAN_EXPOSURE` with the reason `CORE_RUN_FAILED`, and the plan continues. A B3 before its core still refuses the plan as misordered. |
| F1 | `1db7f53` | As each run ends, the publisher writes its result file and its `completion_<entry id>.json` together, before the next run starts. `ledger_completed.json` summarizes them at the plan's end. The reader completes entries from the per-run files and refuses a completion or a summary that does not bind its planned file, an unknown status, a summary with other entries or other values, and a stray completion. Regressions interrupt a plan between runs and check each completion is written before the next run. |

Each new regression was run against its module with the fix reverted, and
failed. With the fix, it passes.

**Validation (2026-12-02).**
- **The full suite** at `1db7f53`: 9,392 passed, 3 skipped, 1 xfailed and
  0 failed in 6,421.53s. That is the 9,244 baseline plus the 148 new tests.
- **Mutation round 4,** after the fixes: core 265 of 267 killed, engine 173
  of 181. The survivors are the same ten argued equivalent above, and the
  six new engine mutants in the fixes' code were all killed.
- **The V5 recomputation regression:** `95e43ee1...775a89` unchanged.
- `compileall` and `git diff --check` pass.
- **Nothing ran on real data.** No database was connected, and the holdout
  stays NOT COLLECTED.

**Next:** an independent re-review of the fixes. RBT-102 stays IN_PROGRESS,
and RBT-103 stays blocked.

### RBT-102 re-review outcome (2026-12-02)

**Result: FAIL.** Codex CLI (`gpt-6.1-sol`, reasoning xhigh) re-reviewed
`be91dd6..6dad5ed` independently. F2-F5 are fixed as ruled. F1 is fixed for
an interruption between runs, but not inside a publication. The re-review
found three P2 findings (N1-N3) and one P3 (N4), each reproduced by a
synthetic probe.

**What passed:**
- exactly the ten expected files changed: the four computing modules, their
  four test modules and the two state documents. No owner, frozen V1
  module, configuration, `data/`, `research_artifacts/`, publisher or
  EPIC X-bound file changed;
- each fix's regressions fail with the fix reverted;
- F2 on the literal 54-entry plan with one venue refused. A B3 before its
  core still refuses;
- F3 under precision 1, other rounding and capitals, narrow exponents and
  traps;
- F4 before any evaluation, in warm-up, after the trading start, across
  consecutive gaps and at the window's end;
- F5 at `±11` and on the first review's DSR fixture;
- the publisher's 21 regressions, its append-only refusals and the public
  index;
- the six new engine mutants are killed. The ten mutants argued equivalent
  each pass all 82 core and engine tests;
- no holdout or prohibited-window exposure. The RBT-001 guard stays shut.

**Findings:**
- **N1 (P2): an interruption inside a publication leaves a result
  uncounted.** The publisher links the result file, then the completion.
  An abrupt exit between the two links skips the rollback, and the reader
  takes the missing completion to mean the run never ended. The result
  stays on disk, the entry `INCOMPLETE` and the trial count without it.
- **N2 (P2): the reader accepts `COMPLETED` without a result.** It checks
  the status but not its digest or result file. A completion saying
  `COMPLETED` with a null digest, for a run that never executed, is
  counted as a trial.
- **N3 (P2): `verify` runs unfinished configurations.** It recomputes the
  whole plan before checking that the plan was completed. On an
  interrupted plan it produces results for entries that never ran, which
  no ledger records. This was already so at `be91dd6`.
- **N4 (P3): `Φ⁻¹` is inaccurate in the far tail.** Near 0 or 1,
  bisection on the rounded `Φ` loses accuracy: `Φ⁻¹(1e-28)` is off by about
  1.05. The notes' accuracy claim is too broad. The DSR only asks for
  `p ≥ 1/2`, where the error is far below 1e-12, so no DSR value changes.
  The clamp did not cause it.

**Next:** the owner's rulings, the fixes as distinct commits, and an
independent re-review. RBT-102 stays IN_PROGRESS, and RBT-103 stays blocked.

### RBT-102 owner rulings on the re-review findings (2026-12-02)

The owner chose the recommended option on each question:
- **N1, a result without its completion is counted from the result.** The
  reader completes such an entry as `COMPLETED`, marked recovered, from the
  result file itself. The result must name its plan and its planned entry,
  and its digest becomes the entry's. The trial count never misses a
  produced result. A malformed or emptied leftover refuses the ledger.
  Regressions end a subprocess abruptly after the result's link and after
  both links.
- **N2, the reader checks the status, the digest and the result.**
  `COMPLETED` needs a digest and a result file with exactly that digest.
  `FAILED` and `NOT_RUN_UNDEFINED_MEAN_EXPOSURE` need a reason, a null
  digest and no result file. Anything else refuses the ledger. Regressions
  cover a null digest, a missing result and a mismatched one.
- **N3, `verify` refuses an unfinished plan.** Before loading the dataset or
  running anything, it refuses a plan without its closing summary, or one
  whose ledger the reader refuses. An interrupted plan's finished runs stay
  counted, but cannot be verified. A regression shows the refusal runs
  nothing.
- **N4, `Φ⁻¹`'s domain is restricted.** It refuses `p` outside
  `[1e-15, 1 − 1e-15]`, where its error stays below 1e-12. The notes state
  each function's accuracy, and regressions cover the bounds. The DSR never
  reaches them.

### RBT-102 re-review fixes (2026-12-02)

Each finding is fixed in its own commit, as the owner ruled. Only
`trend_metrics.py`, `trend_runner.py` and their two test modules changed.
The decision owner, the engine, the publisher, every owner and frozen V1
module, configuration, `data/`, `research_artifacts/` and every EPIC
X-bound file are unchanged.

| Finding | Commit | Fix |
| --- | --- | --- |
| N4 | `1d4026d` | `Φ⁻¹` refuses `p` outside `[1e-15, 1 − 1e-15]`. A regression checks the bounds, the accuracy inside them (below 1e-12) and the refusals outside. |
| N2 | `655e804` | The reader checks each completion's status, digest, reason and result file, and refuses any disagreement. The regression forges the review's case, a `COMPLETED` with no digest for a run that never executed, and every other mismatch. The closing-summary test now forges a `FAILED` completion that is valid on its own, so it still reaches the summary's check. |
| N1 | `1cd64c3` | The reader completes a result left without its completion as `COMPLETED`, marked recovered, from the result. It refuses a leftover that is not its entry's result, and a result of no planned entry. A plan refuses unless each run's result sorts before its completion. Regressions run the plan in a subprocess through the real publisher, ended by `os._exit` after the result's link, after both links and after the last trial's result. |
| N3 | `0d78c99` | The reader's per-plan body is its own function. `verify` reads the plan's ledger through it first and refuses an unfinished or refused plan before loading or running anything. The byte-for-byte test now expects a tampered result to refuse at the ledger, and a tampered manifest still shows "NOT reproduced". |

Each new regression was run against its module with the fix reverted, and
failed. With the fix, it passes.

**Validation (2026-12-02).**
- **The full suite** at `0d78c99`: 9,398 passed, 3 skipped, 1 xfailed and
  0 failed in 6,459.25s. That is the 9,244 baseline plus the 154 new tests.
- **The five trend test modules** hold 154 tests: core 46, engine 36,
  metrics 23, publish 21 and runner 28.
- **Mutation testing:** the re-review fixes change neither the decision
  owner nor the engine, so round 4 stands.
- **The V5 recomputation regression:** `95e43ee1...775a89` unchanged.
- `compileall` and `git diff --check` pass.
- **Nothing ran on real data.** No database was connected, and the holdout
  stays NOT COLLECTED.

**Next:** another independent re-review of the fixes. RBT-102 stays
IN_PROGRESS, and RBT-103 stays blocked.

### RBT-102 second re-review outcome (2026-12-02)

**Result: FAIL.** Codex CLI (`gpt-6.1-sol`, reasoning xhigh) re-reviewed
`6dad5ed..7ac2162` independently. N2 and N4 are fixed as ruled. N1 and N3
are fixed for their original cases, but each leaves a gap: two P2 findings,
R1 and R2, each reproduced by a synthetic probe.

**What passed:**
- exactly the six expected files changed: the runner, the metrics, their
  two test modules and the two state documents. The decision owner, the
  engine, the publisher, every owner and frozen V1 module, configuration,
  `data/`, `research_artifacts/` and every EPIC X-bound file are unchanged;
- each fix's regressions fail with the fix reverted;
- N1 at fifteen more exit and rollback points of a publication: each
  leaves the second trial `INCOMPLETE`, recovered, `COMPLETED` or the
  ledger refused, as ruled, and the trial count is right in each;
- N2 over 160 combinations of status, digest, reason and result, and
  symbolic links;
- N3 on unfinished and refused plans, and a finished plan still verifies
  byte for byte;
- N4 over 168 quantiles in both tails, with a maximum error of about
  2.05e-13. The DSR would need about 3.68e14 defined trials to reach the
  bound;
- F1-F5 still hold, apart from R1;
- the publisher's 21 regressions, and no holdout or prohibited-window
  exposure. The RBT-001 guard stays shut.

**Findings:**
- **R1 (P2): recovery accepts a fabricated or foreign result.**
  `_recovered` checks only the result's version, plan id and entry. A file
  holding just those three fields is recovered as `COMPLETED` and counted.
  So is another plan's complete result with only its top-level plan id
  changed, although its run and dataset manifests name another plan, code
  commit and dataset.
- **R2 (P2): `verify` runs a plan before checking it is the stored one.**
  A finished, reader-accepted ledger is verified by running the current
  development plan, and the two are compared only afterwards. A stored
  51-entry plan without the sensitivity variant made `verify` run that
  variant on three venues outside the ledger, then report "NOT
  reproduced".

**Next:** the owner's rulings, the fixes as distinct commits, and an
independent re-review. RBT-102 stays IN_PROGRESS, and RBT-103 stays blocked.

### RBT-102 owner rulings on the second re-review findings (2026-12-02)

The owner chose the recommended option on each question:
- **R1, recovery is bound to the plan.** A recovered result must have
  exactly a result's fields. Its run manifest must match the planned file's
  run identity (code commit, versions, ticket and plan) and this entry's
  id, venue, rung and strategy kind. Its dataset manifest must match the
  planned dataset identity. A header-only or foreign result refuses the
  ledger. The check is of structure and provenance, not of values.
  Regressions cover a header-only result and a foreign one.
- **R2, `verify` checks the plan before running it.** Before loading the
  dataset, it refuses unless the stored entries equal the current plan's:
  ids, specifications, spec hashes, venues and rungs. After loading, and
  before running anything, it refuses unless the planned file it would
  write (code commit, dataset identity and ticket) equals the stored one
  byte for byte. A regression with a finished but different plan shows
  nothing runs.

### RBT-102 second re-review fixes (2026-12-02)

Each finding is fixed in its own commit, as the owner ruled. Only
`trend_runner.py` and its test module changed.

| Finding | Commit | Fix |
| --- | --- | --- |
| R1 | `54b1f34` | A recovered result must have exactly a result's fields. Its run manifest must be the planned run identity with the entry's id, venue, rung, window and strategy kind. Its dataset manifest must be the planned dataset identity on that venue, and its engine record that run's. Its label, matched exposure, counts and metrics must be well formed. The regression covers the review's header-only result, another plan's, another code commit's and another dataset's, and a change to each bound field. Every kind recovers from its own genuine result. |
| R2 | `e82b040` | Before loading the dataset, `verify` refuses unless the stored entries equal the current plan's. After loading, and before running anything, it refuses unless the planned file it would write equals the stored one byte for byte. The regression finishes a plan without its sensitivity variant and verifies it against the full plan, then verifies under another code commit and another dataset. Nothing runs, and the matching plan still verifies. |

Each new regression was run against its module with the fix reverted, and
failed. With the fix, it passes. The pre-fix reader also recovered the
review's header-only result as `COMPLETED`.

**Validation (2026-12-02 to 2026-12-03).**
- **The full suite** at `e82b040`: 9,400 passed, 3 skipped, 1 xfailed and
  0 failed in 6,429.51s. That is the 9,244 baseline plus the 156 new tests.
- **The five trend test modules** hold 156 tests: core 46, engine 36,
  metrics 23, publish 21 and runner 30.
- **Mutation testing:** neither the decision owner nor the engine changed,
  so round 4 stands.
- **The V5 recomputation regression:** `95e43ee1...775a89` unchanged.
- `compileall` and `git diff --check` pass.
- **Nothing ran on real data.** No database was connected, and the holdout
  stays NOT COLLECTED.

**Next:** another independent re-review of the fixes. RBT-102 stays
IN_PROGRESS, and RBT-103 stays blocked.

### RBT-102 third re-review outcome (2026-12-03)

**Result: FAIL.** Codex CLI (`gpt-6.1-sol`, reasoning xhigh) re-reviewed
`7ac2162..3ebfd2c` independently. R2 is fixed as ruled. R1 is fixed for
the reported cases, but one P2 gap remains, T1, reproduced by a synthetic
probe.

**What passed:**
- exactly the four expected files changed: the runner, its test module and
  the two state documents. The decision owner, the engine, the metrics, the
  publisher, every owner and frozen V1 module, configuration, `data/`,
  `research_artifacts/` and every EPIC X-bound file are unchanged;
- each fix's regressions fail with the fix reverted;
- R1: header-only results and results of another plan, code commit or
  dataset refuse, and so does a change to each run and dataset manifest
  identity field. Every genuine result recovers: the core and B1-B3 on
  every rung, and the six sensitivity variants, with and without a trading
  start;
- R2: a stored plan that differs from the current one by a missing, extra
  or reordered entry, or by any entry's id, purpose, label, specification,
  comparison, strategy kind, venue or rung, refuses before the dataset is
  loaded. A different code commit, dataset, version, ticket or planned-file
  formatting refuses before anything runs. A matching finished plan
  verifies byte for byte in a fresh process;
- N1 at the original exit points and fifteen publication and rollback
  points; N2 over 160 combinations and symbolic links; N3 with R2's
  extension; N4 over 168 quantiles;
- F1-F5 still hold, apart from T1;
- the publisher's 21 regressions, and no holdout or prohibited-window
  exposure. The RBT-001 guard stays shut.

**Finding:**
- **T1 (P2): recovery accepts contradictory implementation versions.**
  The recovery check binds the engine record's venue, strategy,
  parameters, cost profile and window, but not its `engine_version` or
  `decision_owner_version`. A result left without its completion, whose
  manifests name the planned versions but whose engine record names
  another engine or decision owner, is recovered as `COMPLETED` and
  counted. The Implementation Notes overstate that the engine record is
  bound to the planned run.

**Next:** the owner's ruling, the fix as a distinct commit, and an
independent re-review. RBT-102 stays IN_PROGRESS, and RBT-103 stays blocked.

### RBT-102 owner ruling on the third re-review finding (2026-12-03)

The owner chose the recommended option:
- **T1, recovery binds every field fixed before the run.** A recovered
  result's engine record must name the planned engine and decision-owner
  versions. So must the other engine-record fields the plan fixes before
  any run: the starting NAV, and a strategy record with exactly a kind and
  a target, where only B3 has a target. Its outputs stay unchecked, as
  ruled for R1: the check is of structure and provenance, not of values.
  Regressions cover each of these fields.

### RBT-102 third re-review fix (2026-12-03)

The finding is fixed in its own commit, as the owner ruled. Only
`trend_runner.py` and its test module changed.

| Finding | Commit | Fix |
| --- | --- | --- |
| T1 | `ff5d59a` | A recovered result's engine record must name the planned engine and decision-owner versions and the starting NAV, beside the venue, strategy, parameters, cost profile and window R1 bound. Its strategy record must be exactly a kind and a target, a target only for B3, and B3's a canonical decimal in `[0, 1]`, as the decision owner writes it. The regression tampers with a core result and a B3 result: a foreign engine or decision-owner version, another starting NAV or its number form, a target on the core, and a missing, non-string, negative, above-one, non-finite or malformed B3 target, an extra strategy field and a missing one. Another B3 target in `[0, 1]` is a value, so it still recovers, and every genuine result recovers. |

The new regression was run against its module with the fix reverted, and
failed. Without the fix, all 24 of its tampered records were recovered as
`COMPLETED`; with it, all 24 refuse.

**Validation (2026-12-03).**
- **The full suite** at `ff5d59a`: 9,401 passed, 3 skipped, 1 xfailed and
  0 failed in 6,387.16s. That is the 9,244 baseline plus the 157 new tests.
- **The five trend test modules** hold 157 tests: core 46, engine 36,
  metrics 23, publish 21 and runner 31. All pass.
- **RBT-007's frozen-code guard and RBT-007A's loaded-owner check:** 12
  passed.
- **Mutation testing:** neither the decision owner nor the engine changed,
  so round 4 stands.
- **The V5 recomputation regression:** `95e43ee1...775a89` unchanged.
- `compileall` and `git diff --check` pass.
- **Nothing ran on real data.** No database was connected, and the holdout
  stays NOT COLLECTED.

**Next:** another independent re-review of the fix. RBT-102 stays
IN_PROGRESS, and RBT-103 stays blocked.

### RBT-102 fourth re-review outcome (2026-12-03)

**Result: FAIL.** Codex CLI (`gpt-6.1-sol`, reasoning xhigh) re-reviewed
`3ebfd2c..3108336` independently. T1's listed fields are bound as ruled,
but the ruling's wider requirement, every field fixed before the run, is
not yet met: one P2 finding, U1, reproduced by a synthetic probe.

**What passed:**
- exactly the four expected files changed: the runner, its test module and
  the two state documents. No owner, frozen V1 module, configuration,
  `data/`, `research_artifacts/`, EPIC X-bound file or other trend module
  changed;
- T1's regression fails with the fix reverted, and an independent probe's
  24 tampered records are all recovered without the fix and all refuse
  with it; ten more malformed B3 targets refuse;
- every genuine result still recovers: the core and B1-B3 on every rung,
  the six sensitivity variants, with and without a trading start, and 84
  more B3 cases over 14 target forms;
- R1-R2, N1-N4 and F1-F5 still hold, apart from U1;
- the publisher's 21 regressions, and no holdout or prohibited-window
  exposure. The RBT-001 guard stays shut.

**Finding:**
- **U1 (P2): recovery leaves fields fixed before the run unbound.** The
  engine record's first and last instants, which the window fixes; the
  metrics record's version and last instant, which the plan and window
  fix; and B3's matched-exposure `compared_to`, which its entry fixes. A
  result left without its completion with any of these changed, its
  manifests intact, is recovered as `COMPLETED`, and a core result is
  counted as a trial.

**Next:** the owner's ruling, the fix as a distinct commit, and an
independent re-review. RBT-102 stays IN_PROGRESS, and RBT-103 stays blocked.

### RBT-102 owner ruling on the fourth re-review finding (2026-12-03)

The owner chose the recommended option:
- **U1, a full audit binds every field fixed before the run.** Every such
  field is found mechanically: genuine results are built from differently
  priced synthetic data, and a field the prices cannot change is one the
  plan or the window fixes. The fix binds them all at once: U1's five
  fields, each daily record's and day end's instant and date, and the
  exact field names of every fixed-shape record. Outputs stay unchecked,
  as ruled for R1: the check is of structure and provenance, not of
  values. The change is to the runner only.

### RBT-102 fourth re-review fix (2026-12-03)

The finding is fixed in its own commit, `586788f`, as the owner ruled.
Only `trend_runner.py` and its test module changed.

**The audit.** Genuine results of the small plan were built from eight
synthetic datasets: rising, falling and flat prices, missing hours, data
starting in mid-2021, data crossing a year, data ending at the window's
end, and data too short to start trading. Every leaf of every result was
compared across them, entry by entry, and every record's field names were
collected. Each field the prices never changed was then read in the code:
- **Fixed by the plan or the window, by construction, so now bound:** the
  manifests, the entry, the label, the engine record's versions, venue,
  strategy, parameters, cost profile, window and starting NAV (bound
  before); the engine record's first and last instants; the number of
  records and day ends, and each one's instant and day; the metrics
  record's version and last instant; and B3's `compared_to`.
- **Unchanged only in these datasets, so outputs and not bound:** the day
  ends' carry (zero at the `base` rung), the records' and final state's
  NAV-stop flags (no stop was reached), and B3's `cap_applied` and its
  mean exposures' reasons.
- **Fixed-shape records, whose field names are now bound:** the decision
  records, their sub-rules and fills (a fill, or the window end's unfilled
  order), the fills, the day ends, the final state, the metrics record,
  its metric records, trades, episodes and years, and B3's match. The
  decision and fill counts are keyed by outcome, so their shape is an
  output.

**Deliberately not checked**, as ruled for R1: every value that depends
on prices, the trading start among them, and whether outputs agree with
each other (for example the metrics record's first instant and the
trading start, or the counts and the records). Only a rerun can check
those (`verify`).

| Finding | Commit | Fix |
| --- | --- | --- |
| U1 | `586788f` | Recovery binds the fields above: the engine record's first and last instants, one record and one day end per decision instant with its day, the metrics version and last instant, B3's `compared_to`, and the field names of every fixed-shape record. The runner names those field names as constants, and a test checks them against the records the owners write over the eight datasets, where every genuine result also recovers. The regression tampers with 50 bound fields and shapes of a core and a B3 result, and changes six outputs, which still recover. |

The new regression was run against the checks before the fix, and
failed. Before the fix, all 50 tampered results were recovered as
`COMPLETED`; with it, all 50 refuse.

**Validation (2026-12-03).**
- **The full suite** at `586788f`: 9,403 passed, 3 skipped, 1 xfailed and
  0 failed in 6,395.11s. That is the 9,244 baseline plus the 159 new tests.
- **The five trend test modules** hold 159 tests: core 46, engine 36,
  metrics 23, publish 21 and runner 33. All pass.
- **RBT-007's frozen-code guard and RBT-007A's loaded-owner check:** 12
  passed.
- **Mutation testing:** neither the decision owner nor the engine changed,
  so round 4 stands.
- **The V5 recomputation regression:** `95e43ee1...775a89` unchanged.
- `compileall` and `git diff --check` pass.
- **Nothing ran on real data.** No database was connected, and the holdout
  stays NOT COLLECTED.

**Next:** another independent re-review of the fix. RBT-102 stays
IN_PROGRESS, and RBT-103 stays blocked.

### RBT-102 fifth re-review outcome (2026-12-03)

**Result: FAIL.** Codex CLI (`gpt-6.1-sol`, reasoning xhigh) re-reviewed
`3108336..f9db1b0` independently. U1's listed fields are bound as ruled,
but the full audit missed two nested fields the plan or window fixes: one
P2 finding, V1, reproduced by a synthetic probe.

**What passed:**
- exactly the four expected files changed: the runner, its test module and
  the two state documents. No owner, frozen V1 module, configuration,
  `data/`, `research_artifacts/`, EPIC X-bound file or other trend module
  changed;
- U1's regression fails against the checks before the fix, and each of its
  50 tampered results is recovered before the fix and refuses with it;
- every genuine result still recovers: the core and B1-B3 on every rung,
  the six sensitivity variants, with and without a trading start, and 84
  more B3 cases over 14 target forms;
- T1, R1-R2, N1-N4 and F1-F5 still hold, apart from V1;
- the publisher's 21 regressions, and no holdout or prohibited-window
  exposure. The RBT-001 guard stays shut.

**Finding:**
- **V1 (P2): recovery leaves two nested fields the plan or window fixes
  unbound.** A record's sub-rules are one per planned ladder rung, in
  ladder order, each with that rung's lookback (`trend_core.py`); a
  record's fill names that record's decision instant (`trend_engine.py`).
  The checks bind only their field names. A result left without its
  completion, with a sub-rule list whose lookbacks differ from the ladder
  or which is emptied, truncated, duplicated or reversed, or with a fill
  naming another instant, its manifests intact, is recovered as
  `COMPLETED` and counted as a trial. Over the eight synthetic datasets,
  all 70,438 sub-rule lists match the ladder and all 109 nested fills name
  their record's instant.

**Next:** the owner's ruling, the fix as a distinct commit, and an
independent re-review. RBT-102 stays IN_PROGRESS, and RBT-103 stays blocked.

### RBT-102 owner ruling on the fifth re-review finding (2026-12-03)

The owner chose the recommended option:
- **V1, a recovered result is bound by its digest.** Five rounds in a row
  each found one more field the hand-written list missed, while a normal
  completion has always been trusted on its digest alone. So, before a
  run's result is published, the runner first publishes a small record
  of that result's digest, bound to the plan's planned file and the
  entry. A result left without its completion is recovered only if its
  bytes match that digest, so any changed byte refuses. Recovery is then
  as strong as a normal completion, and the field list is no longer the
  proof. V1's two checks are added anyway: each record's sub-rule
  lookbacks are the planned ladder, in order, and each nested fill names
  its record's decision instant. The existing field checks stay as a
  sanity layer and are no longer claimed complete. Outputs stay
  unchecked. The change is to the runner only.

### RBT-102 fifth re-review fix (2026-12-03)

The fix is one commit, as ruled. It changes the runner and its tests only.

**What changed in the runner:**
- **The digest record.** A run that produced a result first publishes
  `digest_<entry id>.json` on its own: the result's digest, bound to the
  plan's planned file and the entry. Only then are the result and its
  completion published, as before. A run without a result publishes no
  digest record.
- **Recovery.** A result left without its completion recovers only if it
  holds exactly the bytes its digest record names. Without a digest
  record, it refuses. The structure checks follow, as a sanity layer.
- **The reader's checks.** A digest record must be exactly the bytes the
  runner writes for its plan and entry. A completed entry's must name its
  completion's digest. An entry without a result has none. A record naming
  no planned entry refuses. A record without its result, from a run
  stopped between the two publications, leaves the entry `INCOMPLETE`.
- **V1's two structure checks.** Each record's sub-rules are one per
  planned ladder rung, in ladder order, each with that rung's lookback.
  Each nested fill, filled, lapsed or left at the window's end, names its
  record's decision instant.

**What changed in the tests:**
- **The new protocol.** The tests of the publication order, the files a
  plan writes, `verify`'s file count (13 to 18) and the abrupt exits name
  the digest records. A new abrupt exit, right after the digest record,
  leaves every entry `INCOMPLETE` and `N = 0`. Two tests forging a
  consistent `FAILED` entry now also remove its digest record, which such
  an entry never has, and one now checks that a `FAILED` entry with a
  digest record refuses.
- **The structure regressions** of N1, R1, T1 and U1 now leave each
  tampered result with a digest record naming it. The structure checks,
  not the digest, must refuse it: a stronger adversary than before, and
  the outputs those tests change still recover.
- **The value-free index check** now blanks the index's SHA-256 digests
  before searching it for private values. A digest record's digest
  happened to contain a four-digit metric value as a substring; a digest
  is value-free, and the check stays strict everywhere else.

| Finding | Commit | Fix |
| --- | --- | --- |
| V1 | `d365ff8` | A digest record of each result is published before it; a recovered result must hold exactly those bytes; the reader checks every digest record; each record's sub-rules are the planned ladder's, in order, and each nested fill names its record's instant. Three regressions: any other bytes refuse, even bytes the structure checks accept (an output, another B3 target, the same JSON reformatted), and a result without its digest record refuses; a digest record must bind its plan, entry and completion; and, with a matching digest record, 24 sub-rule and fill changes over a filled, a lapsed and a window-end order refuse. |

The new regressions were run with each layer removed from the fixed
runner, and failed. With V1's structure checks reverted to the old ones,
all 24 of their cases recover; with the fix, all 24 refuse. With the
digest check bypassed, seven cases recover: five byte changes the
structure checks accept, a trailing space, and a result without its
digest record. With the fix, all refuse.

**Validation (2026-12-03).**
- **The full suite** at `d365ff8`: 9,406 passed, 3 skipped, 1 xfailed and
  0 failed in 6,396.75s. That is the 9,244 baseline plus the 162 new tests.
- **The five trend test modules** hold 162 tests: core 46, engine 36,
  metrics 23, publish 21 and runner 36. All pass.
- **RBT-007's frozen-code guard and RBT-007A's loaded-owner check:** 12
  passed.
- **Mutation testing:** neither the decision owner nor the engine changed,
  so round 4 stands.
- **The V5 recomputation regression:** `95e43ee1...775a89` unchanged.
- `compileall` and `git diff --check` pass.
- **Nothing ran on real data.** No database was connected, and the holdout
  stays NOT COLLECTED.

**Next:** another independent re-review of the fix. RBT-102 stays
IN_PROGRESS, and RBT-103 stays blocked.

### RBT-102 sixth re-review outcome (2026-12-03); RBT-102 DONE

**Result: PASS, with no finding.** Codex CLI (`gpt-6.1-sol`, reasoning
xhigh) re-reviewed `f9db1b0..cd4a423` independently.

**Scope:** exactly the four expected files changed: the runner, its test
module and the two state documents. No owner, frozen V1 module,
configuration, `data/`, `research_artifacts/`, EPIC X-bound file or other
trend module changed.

**V1 is fixed as ruled.**
- The digest record is published on its own before the result and the
  completion. A result left without its completion must hold exactly the
  bytes its digest record names before it is parsed. The digest record
  must hold exactly its canonical bytes, binding the plan, its planned
  file and the entry.
- The sub-rule lookbacks are bound to the planned ladder, in order, and
  each fill names its record's decision instant.
- The three new regressions fail against the reader before the fix. Its
  24 structure changes, each with a matching digest record, are all
  recovered before the fix and all refused with it. With only the digest
  check removed, seven cases recover; with it, none.

**The digest protocol.** Every point where a run can stop was probed: the
digest record's opening, writing, linking, checks, closing and rollback,
and the fifteen earlier result and completion checkpoints.
- Before the digest record is published, or with a digest record and no
  result, the entry is `INCOMPLETE`, with no new trial.
- With the digest record and the result but no completion, the entry is
  recovered as `COMPLETED`.
- A publication left emptied refuses the ledger.
- No accepted state counts an entry without its published result, or
  leaves a surviving genuine result uncounted.

**The reader's checks:**
- malformed, truncated, foreign, extra-field, duplicate-key, reformatted
  and invalid digest records refuse, as do directories and symbolic links;
- a completion must agree with its digest record;
- `FAILED` and `NOT_RUN_UNDEFINED_MEAN_EXPOSURE` entries need neither a
  result nor a digest record;
- stray records refuse before any entry is counted.

A forged result together with a forged digest record passes the reader,
as a forged result with a forged completion does; `verify` reports it as
not reproduced. Recovery is no weaker than a completion.

**`verify`, the public index and the publisher.** `verify` keeps its
checks before loading and before running, and compares the digest records
byte for byte. The public index stays value-free: a digest record's size
depends on public identifiers only. The publisher's 21 regressions pass.

**No test was weakened.** The structure regressions still reach the
structure checks through their matching digest records. The two `FAILED`
tests keep their later checks, and a separate assertion refuses a
`FAILED` entry with a digest record. The value-free check blanks only
64-hex digests.

**What else passed:**
- U1, T1, R1-R2, N1-N4 and F1-F5 still hold;
- every genuine result still recovers: the core and B1-B3 on every rung,
  the six sensitivity variants, with and without a trading start, and 84
  more B3 cases over 14 target forms;
- a synthetic plan of all 54 entries recovers every result after its
  completion is removed, and refuses any result whose bytes changed;
- the acceptance criteria are still met, and the Implementation Notes are
  current;
- there is no look-ahead and no holdout or prohibited-window exposure. The
  RBT-001 guard stays shut.

**There are no owner questions for RBT-102.** The holdout classification
and the freeze writer's CR1 property stay with RBT-105.

**RBT-102 is DONE.** RBT-103 is READY.

## RBT-103 — `DEVELOPMENT_BACKTEST_TREND_CORE_V1`

**Status:** `DONE — 2026-12-04: the check of the run PASSED (no finding); code dd9627d; code review FAILED (F1-F2 P2), fixed (e3f5ebe, 75f5bf3, bdebd1a); re-review FAILED (N1 P2, N2 P3), fixed (58ce0cc, c563e8e, 7066cb5); second re-review PASSED (no finding); run at 479d317 (plan rbt103_dev_v1, private b61ac36), reproduced byte for byte; the core's go/no-go: GO`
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

### RBT-103 Implementation Notes

**What was built (the code, before the run).** RBT-103's report is added to
two EPIC Y V2 modules, as additive functions. No new module was made, so
RBT-007's frozen-code guard and RBT-007A's loaded-owner check, which exempt
exactly RBT-102's five modules, are unchanged. No owner, frozen EPIC Y V1
module, configuration, `data/` or `research_artifacts/` file changed.

| Module | Adds |
| --- | --- |
| `trend_metrics.py` | `period_record`, the per-year record for any period of a span, which the per-year results now use; `half_year_records`; `cross_venue_range`; `holding_time_summary` (review F2) |
| `trend_runner.py` | the development report (`development_report`), the go/no-go (`go_no_go`), a stored result's day ends rebuilt exactly (`stored_day_ends`), the report's ledger snapshot (`ledger_snapshot`, review F1), the report's directory and index names, and the commands `report` and `verify-report` |

**No result changes.** Moving the per-year record into `period_record`
changes no byte of any result. 136 genuine synthetic results, over the
eight audit datasets and the default one, hash identically before and after.

**The report** is built from a finished plan's stored results alone. It
reads no dataset and runs nothing.
- **What it needs.** The plan's ledger, accepted by the reader, with its
  closing summary. The plan must be V8 §8's development plan. Each result
  must hold exactly the bytes its ledger names. Otherwise it refuses.
- **What it carries.** For every run:
  - its entry, status, reason and result digest;
  - its trading start (a sensitivity variant's own, as V8 §8 asks);
  - its decision-record count, its decision-outcome and fill-outcome
    counts (Rulebook v2.0 §17), and its incomplete-day and lapsed-order
    counts;
  - B3's match;
  - every §18 metric with its count, its episodes and its per-year results,
    as the run stored them;
  - its half-year results.

  Then the DSR, the cross-venue dispersion and the core's go/no-go, each
  as below. It also states the evidence class, the holdout (NOT COLLECTED),
  the prohibited uses and that no value is selected from the sensitivity
  runs.
- **The ledger it read** (review F1). The report carries each ledger entry
  it read: its plan, entry, configuration, purpose, spec hash, venue,
  rung, status and result digest, in the ledger's order. Its trial count
  and DSRs come from those entries alone. Every plan in the ledger must be
  finished (review N1), so every entry it reads has ended.

**Readings the policy leaves to the implementation.** None changes a run.
1. **Half-years.** `YYYY-H1` runs from 1 January and `YYYY-H2` from
   1 July. Each is cut to the run's span, as the calendar years are. A
   half-year's record holds the per-year metrics (return, maximum drawdown,
   mean exposure), with their counts.
2. **Day ends from a stored result.** Each is rebuilt from its record and
   must render back to it exactly. `trend_metrics`' span functions then
   read them through the engine's own `day_end_at`, so no formula is
   copied.
3. **The DSR** (V8 §7) is given for every trial at `base` on each venue:
   the core and the six sensitivity variants.
   - **Its trials** are every distinct trial configuration with a produced
     result in the ledger as the report read it, in spec-hash order. So a
     later plan's trials enter a later report, by design, and never change
     an earlier one (review F1). No report is made while any plan in the
     ledger is unfinished (review N1).
   - **Each trial's daily Sharpe ratio** on that venue at `base` comes from
     its stored result. A trial with none there is left out and counted. A
     benchmark's result is never read as a trial's.
   - **One configuration has one result per venue at `base`.** Two that
     disagree refuse.
   - **The trial's own daily returns** are recomputed from its day ends,
     and must give its stored daily Sharpe ratio.
4. **Cross-venue dispersion** is computed for each configuration and rung
   planned on every venue. For each §18 metric, the number of trades and
   each per-year metric, it gives the minimum, maximum and range across the
   three venues, each venue over its own span. It is undefined, with its
   reason and the number of venues it is defined on, unless every venue's
   value is defined.
   - **Holding time** (owner ruling on review F2) is a distribution, so it
     is summarised first. For each venue: the shortest, median, mean and
     longest closed-episode duration, in hours, beside the count of closed
     episodes. The median of an even count is the mean of the two middle
     values. Each of the four has its range across the venues. With no
     closed episode on a venue, that venue's four are undefined
     (`NO_CLOSED_EPISODE`), and so are their ranges.
   - The test checks the dispersion against Rulebook v2.0 §18's table,
     written out in the test, not the code's own list of metrics.
5. **The go/no-go** (V8 §10) is a `GO` only if, on each venue at `base`,
   both Calmars are defined and the core's is strictly higher than B2's.
   - A tie, an undefined Calmar or a missing result is not higher, so it is
     a `NO_GO`, with each venue's reason.
   - B2 must be measured over the core's span, or the report refuses.
   - The verdict is in the private report only. The public index carries
     no verdict.

**Where it goes (V8 §13).**
- **The private report** is `research_backtest_v2/reports/<plan id>/
  development_report.json`. It sits beside the plans, never in one, since
  `verify` refuses any file in a plan it did not write.
- **The public index** is `<plan id>_report_index.json` under
  `backtest_evidence/research_backtest_v2/`. It holds identifiers,
  versions, the code commit, the planned file's and the report's digests,
  the report's size and counts only.
- **Both are written by the V2 publisher,** all or nothing.

**The commands.**
- `report` writes the report once. It refuses an existing one, and it
  refuses while any plan in the ledger is unfinished (review N1).
- `verify-report` recomputes the report in a fresh process and compares
  the report and its public index byte for byte. The report directory must
  hold the report alone, and the code commit must be the report's.
  - It rebuilds the report from the ledger entries the stored report names
    (review F1), never from plans added later.
  - Each named plan is read again and must be finished. Its entries must
    be exactly those named, in order.
  - Each entry must match the ledger exactly: its identity, its status and
    its result digest, and its result its bytes (review N1). A plan id
    that is not a plain name refuses, and so does a stored ticket that is
    not text (review N2).
  - Otherwise it refuses.
  - **A named limitation:** a plan missing from the snapshot is taken as
    added after the report. Only the public repository's commit order
    shows it, since each plan's public index and each report's index are
    committed there.

**How the run goes (after the code review).** It runs on the owner's PC, at
the reviewed commit, with no uncommitted tracked change:
1. `run` writes the plan's ledger before any result, then the 54 runs, the
   closing summary and the plan's public index;
2. `verify` reproduces every run in a fresh process;
3. `report` writes the report and its public index;
4. `verify-report` reproduces the report in a fresh process.

A full-window synthetic run takes about 2.5 seconds, so the plan's 54 runs
take a few minutes.

The store is a checkout of the private repository at the commit the public
dataset index names (owner ruling on the run). The dataset loader takes the
private repository's current commit as the dataset's commit.

**Tests.** 20 new tests in `test_research_backtest_trend_report.py` (28
after the review fixes), on
synthetic data on the three venues (one with a missing day). They cover:
- the half-years, by hand, and that they cut the span exactly;
- the per-year record as a period record;
- the exact rebuild of stored day ends;
- the cross-venue range and the report's dispersion, recomputed;
- the go/no-go, by hand and against the engine's own Calmars;
- the DSR, against fresh engine runs, with a later plan's trial, a
  disagreeing result, and benchmarks never read as trials;
- a failed core;
- the report's runs and counts;
- its refusals;
- the value-free index;
- the commands;
- determinism under three hash seeds and working directories.

**Mutation testing of the new logic.** Twenty mutants were run. Two
survived the first tests: benchmark results read as trial Sharpe ratios,
and the per-year dispersion not matching years. A test was added for each,
and all twenty are now killed.

**Validation (2026-12-04).**
- **The six trend test modules** hold 182 tests: core 46, engine 36,
  metrics 23, publish 21, runner 36 and report 20. All pass.
- **RBT-007's frozen-code guard and RBT-007A's loaded-owner check:** 12
  passed.
- **The V5 recomputation regression:** `95e43ee1...775a89` unchanged.
- **The full suite** at `dd9627d`: 9,426 passed, 3 skipped, 1 xfailed and
  0 failed in 6,467.74s. That is the 9,244 baseline plus the 182 new tests.
- `compileall` and `git diff --check` pass.
- **Nothing ran on real data.** No database was connected, and the holdout
  stays NOT COLLECTED.

**Next:** an independent xHigh code review. The run follows it, on the
owner's PC, then a check of the run. (Its outcome, the owner's rulings and
the fixes follow.)

### RBT-103 code review outcome (2026-12-04)

**Result: FAIL.** Codex CLI (`gpt-6.1-sol`, reasoning xhigh) reviewed
`8500c02..9ca4d82` independently, before the run. It found two P2
findings, each reproduced by a synthetic probe.

**What passed:**
- exactly the five expected files changed: `trend_metrics.py`,
  `trend_runner.py`, the new report test module and the two state
  documents. No owner, frozen V1 module, configuration, `data/`,
  `research_artifacts/`, EPIC X-bound file or other trend module changed;
- the six trend test modules (182 passed) and RBT-007's and RBT-007A's
  frozen-code checks; the 20 report tests fail against the code before
  RBT-103;
- no result changes: 140 genuine synthetic results over eight datasets,
  with all 440 of their files, are byte-identical before and after;
- on the unmodified 54-entry development plan over synthetic data, every
  day-end rebuild matches a fresh engine run, and the report's bytes are
  the same in fresh processes under three hash seeds;
- the go/no-go is V8 §10's: a GO only on a strictly higher Calmar than B2
  on every venue at `base`, over equal spans. Ties, undefined Calmars and
  missing results give `NO_GO`;
- the DSR's trials, the half-years, the rebuilt day ends, the dispersion
  of the covered metrics and the private verdict are acceptable readings;
- the public index is value-free; the report reads no dataset and runs
  nothing; no holdout or prohibited-window exposure. The RBT-001 guard
  stays shut.

**Findings:**
- **F1 (P2): a report's reproduction depends on the ledger as it grows.**
  `development_report` reads every plan in the ledger, and `verify-report`
  rereads the current ledger. After a later plan adds a valid trial, an
  unchanged report changes its trial population, DSRs and ledger counts,
  and `verify-report` says `NOT reproduced`. The report cannot be
  rewritten, so it can never be reproduced again.
- **F2 (P2): the cross-venue dispersion leaves out holding time.** Rulebook
  v2.0 §18's holding time is a distribution, stored apart from the scalar
  metrics, and the dispersion has no entry for it. The test derives the
  expected metrics from the code's own list, so it cannot catch this. The
  authorities do not say how a distribution's range across venues is
  expressed: an owner question.

**Next:** the owner's rulings, the fixes as distinct commits, and an
independent re-review. Nothing has run on real data, and RBT-103 stays
IN_PROGRESS.

### RBT-103 owner rulings on the code review findings (2026-12-04)

The owner chose the recommended option for each finding:
- **F1, a report is bound to the ledger entries it read.** The report
  records each ledger entry it read: its plan, entry, purpose, spec hash,
  venue, rung, status and result digest. `verify-report` rebuilds the
  report from exactly those entries. It checks that each is still in the
  ledger with the same status and result bytes, and it ignores any plan
  added later. A later report reads the ledger as it then is. A plan that
  is unfinished when the report is made is recorded as it then stands.
- **F2, holding time in the dispersion.** For each venue: the shortest,
  median, mean and longest closed-episode duration, beside the count of
  closed episodes. Each of the four has its range across the three
  venues, and is undefined, with its reason, when any venue has no closed
  episode. The median of an even count is the mean of the two middle
  values.

### RBT-103 code review fixes (2026-12-04)

One commit per finding, each with a regression that fails without it:

| Finding | Commit | Fix |
| --- | --- | --- |
| F2 | `e3f5ebe`, `bdebd1a` | `holding_time_summary` gives a venue's shortest, median, mean and longest closed-episode duration, each with its count, or `NO_CLOSED_EPISODE`. It refuses a duration that is not a whole number of hours. The dispersion carries each venue's summary and each statistic's range. `bdebd1a` adds a check from the mutation round below. |
| F1 | `75f5bf3` | The report carries the ledger entries it read (`ledger_snapshot`), and `verify-report` rebuilds it from them (`_held_snapshot`), refusing a snapshot the ledger no longer holds. A stored report that is not a report refuses. |

**Regressions.**
- **F2:** holding-time summaries by hand (odd, even, a non-terminating
  mean, none, wrong types); the dispersion against §18's table written out
  in the test, with each venue's summary and each range recomputed by
  hand. Before the fix, both fail.
- **F1:**
  - Codex's lifecycle: publish a report, add a valid later trial, and
    `verify-report` still reproduces it. Before the fix it said
    `NOT reproduced`.
  - The report's snapshot is the ledger it read, and remakes the report.
  - An entry read as `INCOMPLETE` stays so after its plan ends.
  - Fifteen changed snapshots refuse: a status, a digest or an identity
    changed; an entry dropped or reordered; plans out of order; extra or
    missing fields; not a list; a plan that is not a plain name; a plan
    not in the ledger.
  - A stored report that is not a report refuses.

  Before the fix, seven tests fail: the four new ones, and three earlier
  tests extended here. Two of those now check the whole snapshot, not
  only its length; one adds the stored report that is not a report.

**Mutation testing of the fixes.** 18 mutants of the two fixes were run.
One survived: holding-time ranges taken only over the venues with a
result, which gave a range of two venues where one has none. The
failed-core test now checks each holding-time range is undefined there
(`bdebd1a`), and all 18 are killed.

**Validation (2026-12-04).**
- **The six trend test modules** hold 187 tests: the report module has 25.
  All pass.
- **The V5 recomputation regression:** `95e43ee1...775a89` unchanged.
- **The full suite** at `bdebd1a`: 9,431 passed, 3 skipped, 1 xfailed and
  0 failed in 6,485.58s. That is the 9,244 baseline plus the 187 new tests.
  RBT-007's frozen-code guard and RBT-007A's loaded-owner check pass in
  it.
- `compileall` and `git diff --check` pass.
- **Nothing ran on real data.** No database was connected, and the holdout
  stays NOT COLLECTED.

**Next:** an independent xHigh re-review. The run follows it, on the
owner's PC, then a check of the run.

### RBT-103 re-review outcome (2026-12-04)

**Result: FAIL.** Codex CLI (`gpt-6.1-sol`, reasoning xhigh) re-reviewed
`9ca4d82..398ef27` independently. F2 is fixed, and F1's lifecycle failure
is gone, but the F1 fix lets `verify-report` accept a snapshot that could
not have been read: one P2 finding, N1, and one P3 finding, N2, each
reproduced by a synthetic probe.

**What passed:**
- exactly the five expected files changed. No owner, frozen V1 module,
  configuration, `data/`, `research_artifacts/`, EPIC X-bound file,
  `trend_core.py`, `trend_engine.py` or `trend_publish.py` changed;
- F1's lifecycle probe: after a later trial, `verify-report` still
  reproduces the report. Changed identities, ended statuses and result
  digests refuse, and an entry read as `INCOMPLETE` stays so;
- F2 as ruled, checked against rational arithmetic on 500 distributions
  and under other decimal precisions and rounding; every §18 metric has
  its dispersion;
- the seven F1 and two F2 regressions fail without the fixes; 18 mutants
  rebuilt by the reviewer are all killed;
- no result changes: 140 synthetic results and their 440 files are
  byte-identical to RBT-102's reviewed code; the 54-entry synthetic plan
  and fresh-process determinism pass;
- no holdout or prohibited-window exposure. The RBT-001 guard stays shut.

**Findings:**
- **N1 (P2): verification accepts a snapshot of the report's own finished
  plan that could never have been read.** `_held_snapshot` accepts any
  entry recorded as `INCOMPLETE` with no digest, and the report only
  checks that its plan is in the snapshot. A report whose snapshot marks
  its own plan's trials `INCOMPLETE` reports a trial count of 0 and no
  DSR, and `verify-report` reproduces it, though a report is made only of
  a finished plan.
- **N2 (P3): a snapshot plan id that is not a string escapes the
  refusals.** Plan ids are collected before their type is checked, so a
  list or a mapping raises `TypeError` instead of a refusal. It never
  accepts anything.

**Owner question.** For a snapshot that holds another unfinished plan,
nothing durable shows which plans existed when the report was made, or
that a completed entry was then incomplete.

**Next:** the owner's ruling, the fixes as distinct commits, and an
independent re-review. Nothing has run on real data, and RBT-103 stays
IN_PROGRESS.

### RBT-103 owner ruling on the re-review findings (2026-12-04)

The owner chose the recommended option:
- **N1, a report reads finished plans only.** `report` refuses while any
  plan in the ledger is unfinished. Every entry a report reads has then
  ended, and `verify-report` requires each entry of its snapshot to match
  the ledger exactly: identity, status and result digest. A snapshot can
  no longer mark any entry `INCOMPLETE`, for the report's own plan or any
  other. This replaces the F1 ruling's "a plan that is unfinished when the
  report is made is recorded as it then stands". Plans run one at a time,
  so it costs nothing in practice.
- **One limitation remains, named:** a plan missing from a snapshot is
  taken as added after the report. Only the public repository's commit
  order shows it, since each plan's public index and each report's index
  are committed there.
- **N2** is fixed as found: a snapshot's plan ids are checked before they
  are used, so a malformed one refuses.

### RBT-103 re-review fixes (2026-12-04)

One commit per finding, each with a regression that fails without it:

| Finding | Commit | Fix |
| --- | --- | --- |
| N2 | `58ce0cc`, `7066cb5` | A snapshot's plan ids are checked before they are collected, so a malformed one refuses. `7066cb5`, found while fixing N2 and in the same class: a stored report whose ticket is not text refuses. A `NaN` ticket reached the report's JSON writer and raised `ValueError`. |
| N1 | `c563e8e` | `report` refuses while any plan in the ledger is unfinished (`_finished_ledger`). `verify-report` requires each snapshot plan to be finished and each entry to match the ledger exactly, status and result digest included. |

**Regressions.**
- **N2:** eight malformed plan ids in a stored report (a list, a mapping,
  a number, none, a path, an empty name and others) each refuse through
  `verify-report`. Before the fix, the list raised `TypeError`. Six
  tickets that are not text (`NaN`, infinity, a number, none, a list, a
  mapping) each refuse; before `7066cb5`, `NaN` raised `ValueError`.
- **N1:**
  - the review's case: every trial of the report's own plan marked
    `INCOMPLETE` refuses; so do one trial, and another plan's entry;
  - no report is made while another plan has no closing summary, or has
    an entry not yet ended; once the plan ends, the report reads it;
  - `report` on the command line refuses and writes nothing while another
    plan is unfinished;
  - a snapshot plan whose closing summary is gone refuses;
  - a report still reproduces after a later plan is added, while that
    plan runs and after it ends.

  The earlier test of an entry read as `INCOMPLETE` that ends later is
  replaced, since the ruling removes that case. Before the N1 fix, four
  tests fail.

**Mutation testing of the fixes.** Nine mutants of the fixes, all
killed.

**Validation (2026-12-04).**
- **The six trend test modules** hold 190 tests: the report module has 28.
  All pass.
- **The full suite** at `7066cb5`: 9,434 passed, 3 skipped, 1 xfailed and
  0 failed in 6,475.59s. That is the 9,244 baseline plus the 190 new
  tests. RBT-007's frozen-code guard and RBT-007A's
  loaded-owner check pass in it.
- `compileall` and `git diff --check` pass.
- **Nothing ran on real data.** No database was connected, and the holdout
  stays NOT COLLECTED.

**Next:** a second independent xHigh re-review. The run follows it, on the
owner's PC, then a check of the run.

### RBT-103 second re-review outcome (2026-12-04)

The second independent xHigh re-review (Codex, `gpt-6.1-sol` at xHigh,
session `01a242a4-7404-7662-83c8-21e9de062f75`) covered `398ef27..479d317`.
It **PASSED with no finding**.
- **N1 and N2 are fixed as the owner ruled.** `report` refuses while any
  plan is unfinished, including one whose entries have all ended but which
  has no closing summary. Each of these refuses:
  - a snapshot that marks the report's own trials `INCOMPLETE`;
  - one that marks a single trial, or another plan's entry, `INCOMPLETE`;
  - a snapshot plan whose closing summary is gone.

  Against the code before N1, five cases change from accepted to refused.
  These cases each refuse, with no exception raised:
  - 180 malformed values across all ten snapshot fields;
  - nine snapshot shapes;
  - ten missing fields;
  - seven tickets that are not text.
- **F1 and F2 still hold.** The lifecycle probe passes. The holding-time
  summaries pass a check in exact rational arithmetic over 500
  distributions.
- **No result changes.** 140 synthetic results and their 440 files are
  byte-identical to RBT-102's reviewed code (`8500c02`).
- **The code-stage criteria pass.** A native 54-entry synthetic plan runs
  and reproduces byte for byte under three hash seeds. The reviewer's own
  nine mutants are all killed.
- **No holdout or prohibited-window exposure,** and no owner question. The
  only limitation left is the one the owner approved: a plan missing from
  a snapshot is taken as added later.

RBT-103's code review is closed.

### RBT-103 owner rulings on the run (2026-12-04)

**The first attempt refused at its first check,** before it wrote anything
or ran any backtest: `DATASET_REFUSED`, "the public index is not the stored
dataset's index".
- **The cause.** The dataset loader applies RBT-007's checks unchanged. It
  takes the private repository's current commit as the dataset's commit
  (`dataset_build.private_commit`). The public dataset index names
  `f36ad14`.
- **What changed since.** The private repository had gained four commits
  of RBT-007 and RBT-007A outputs. The dataset's files are unchanged since
  `f36ad14`.

The owner chose the recommended option on three questions:
1. **The run store.** The run uses a separate checkout of the private
   repository: a git worktree fixed at `f36ad14`, the commit the public
   dataset index names, as RBT-007's reproduction did.
   - No code changes.
   - The run's plan and report are then copied to the private
     repository's main branch and committed there.
   - Later V2 runs and reproductions use that checkout too.
2. **The go/no-go in public.** The public record states GO or NO-GO and the
   criterion. It gives no metric value.
3. **The check of the run.** Codex checks a value-free record, staged
   read-only outside the private repository. The record holds:
   - the run log, which names entry ids only;
   - the commits;
   - each file's name, sha256 and size;
   - both public indexes;
   - the outcomes of `verify` and `verify-report`.

   Codex checks them against the reviewed code and the public indexes, as
   in RBT-007's reproduction check.

### RBT-103 the run (2026-12-04)

- **Where.** On the owner's PC, with plan id `rbt103_dev_v1`:
  - at the reviewed public commit `479d317`, with no uncommitted tracked
    change;
  - from a store that is a git worktree of the private repository at
    `f36ad14`.

  No database was connected, and no network was used.
- **The four steps** each ran in a fresh process, and each exited 0:

  | Step | Start (UTC) | End (UTC) | Outcome |
  | --- | --- | --- | --- |
  | `run` | 20:42:28 | 20:45:57 | 54 entries written to the ledger before any run; 54 runs, all `COMPLETED`; 164 private files and the plan's public index |
  | `verify` | 20:45:57 | 20:49:25 | reproduced byte for byte (165 files) |
  | `report` | 20:49:25 | 20:49:30 | the private report and its public index |
  | `verify-report` | 20:49:30 | 20:49:34 | reproduced byte for byte |

- **The private files.** The plan's 165 files and the report are committed
  to the private repository's main branch as `b61ac36`. All 166 were
  copied there unchanged, which their sha256 digests confirm.
- **The public indexes,** under `backtest_evidence/research_backtest_v2/`:

  | File | sha256 | Bytes |
  | --- | --- | --- |
  | `rbt103_dev_v1_index.json` | `8bfcbe878bd187e61374bcca6ce85d6796f700fe0e05e022a57948065aeda6df` | 37,198 |
  | `rbt103_dev_v1_report_index.json` | `10ddbecf3668052924804747f567970a6dc7076168726cf7ea309021a8b2f9bc` | 996 |

  Both are value-free: digests, sizes, counts and identities. The report
  index binds:
  - the report's sha256
    `ab785dab4c58b2365da02d1a280222eb4794ec5e3fa63651162aec924014af49`;
  - the planned ledger's sha256
    `d79fa43d7bd6c4aca8d1e7bbe2a9ca8e4296d4d00e726566dbfaf28a17052c6a`;
  - its counts: 54 completed runs, one ledger plan and seven trials.
- **The core's go/no-go (V8 §10): GO.** The core's Calmar is higher than
  B2's on all three venues at `base`, each over the core's span. This is a
  development gate. It is not evidence that the strategy works.
- **Development evidence only.** No value is selected from the sensitivity
  runs.
- **The holdout** stays NOT COLLECTED. BTC-019 is untouched.

### RBT-103 check of the run (2026-12-04)

The independent xHigh check of the run (Codex, `gpt-6.1-sol` at xHigh,
session `01a242d5-3391-78c3-b1b6-2a4eab2d3f27`) covered `479d317..9a44bbf`
and the value-free record, as the owner ruled. It read neither the private
repository nor the run store. It **PASSED with no finding**:
1. **The code that ran** is the reviewed `479d317`, with no uncommitted
   tracked change. The scope changes only the two indexes, the track and
   `CURRENT_STATE.md`.
2. **The plan.** The reviewer recomputed `development_plan()` and every
   spec hash without data. The plan index matches all 54 entries in order,
   and every entry is `COMPLETED`. The log runs each entry once, in the
   ledger's order, after the ledger was written.
3. **The files.** Names, sha256 digests and sizes agree across the plan
   index, the private listing and the private commit's tree:
   - 166 regular files: 165 plan files and the report;
   - nothing else.

   The reviewer rebuilt 111 of the plan files without private results,
   matching digest, size and git blob id.
4. **The report index** was recomputed byte for byte (996 bytes). Its
   counts follow from the plan: 54 runs, one ledger plan, seven trials.
5. **The dataset identity** is RBT-003's freeze: the private commit
   `f36ad14`, the public dataset index's digest and all three venue
   manifest digests. The whole planned ledger (33,802 bytes) was rebuilt
   from public evidence and matches its digest.
6. **Reproduction.** Each step runs in its own process and exits 0. A
   synthetic probe reproduces the first attempt's refusal, exit 2, with no
   file written. That refusal comes after the stored files are loaded and
   checked, and before any backtest runs.
7. **The owner's rulings** are recorded as given, and the run follows
   them. `dataset_build.private_commit` returns the private repository's
   current commit even when the dataset's bytes are unchanged. So the
   separate checkout resolves the mismatch without a code change.
8. **Value-free.** Both indexes rebuild byte for byte from the reviewed
   writers. No metric value enters the scope. GO is public with its
   criterion only.
9. **Point in time.** The guard stays shut, and the window excludes any
   bar at or after `2026-01-01 00:00`. 69 focused synthetic tests pass:
   the runner and report modules, plus five engine boundary tests. The
   holdout stays NOT COLLECTED.

**What it cannot establish,** as the owner's ruling accepts:
- the private Calmar comparisons behind GO;
- the private metric values;
- independently, the authenticity of the logs and the private repository
  state the record states.

The fresh-process reproductions support the private files.

**RBT-103 is DONE.** The core's go/no-go is GO, so RBT-104 is READY.

## RBT-104 — `TEST_TREND_CORE_ADDONS_V1`

**Status:** `DONE — 2026-12-09: the add-ons A1-A5 tested one at a time under policy V8 §9, none kept; A1 run rbt104_a1_v1 at 65055f6, NOT_KEPT (closed 2026-12-05); A2 run rbt104_a2_v1 at 5a9e8c9, NOT_KEPT (closed 2026-12-07); A3 run rbt104_a3_v1 at f2e70f3, NOT_KEPT (closed 2026-12-08); A4 run rbt104_a4_v1 at 612e3cc, NOT_KEPT (closed 2026-12-09); A5 run rbt104_a5_v1 at 2796d25, NOT_KEPT (closed 2026-12-09); each spec owner-approved and reviewed before its code; each code, run and run check independently reviewed, with every finding ruled on and fixed; the candidate is the frozen core alone`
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

### RBT-104-A1 spec (2026-12-04)

A1's spec is
[`swing_v2_0_addon_a1_futures_basis_haircut_v1.md`](../strategy/swing_v2_0_addon_a1_futures_basis_haircut_v1.md),
spec version `A1_FUTURES_BASIS_HAIRCUT_V1`. As committed, its sha256 is
`6e0cdabd1d3acae20cfffb3249d9d0d426db7827ebbf566ec2fd0b6081118fba`
(7,246 bytes). No result of A1 exists.

**The owner's rulings (2026-12-04).** The owner chose the recommended
option on each of three questions. All values were chosen without looking
at the basis series.
1. **The form, as drafted:**
   - the hourly average of the frozen dataset's annualized basis, under
     `FUTURES_BASIS_CONTRACT_V1`;
   - its z-score against the 180 days before it, computed by the Phase-1
     owner `futures_basis_health` unchanged;
   - `q_A1 = 0.5` when `z ≥ 2`, and 1 otherwise;
   - a staleness bound of 24 hours.

   A1 drops out to `q_A1 = 1` when its input is missing, stale or
   undefined.
2. **The minimum history:** 2,160 hourly averages, half of the 180-day
   window. The alternative was the owner's minimum of 30.
3. **No rebalance trigger of its own.** A change of `q_A1` trades only
   under Rulebook v2.0 §9's existing triggers.

**Readings the spec makes,** all within Rulebook v2.0 §14 and policy V8 §9:
- the baseline is the frozen core alone, since no add-on has been kept;
- the comparison span starts per venue, at the later of:
  - the first decision at which A1 is defined and fresh;
  - the baseline's trading start.

**Next:**
1. an independent xHigh review of the spec;
2. A1's code and its review;
3. the run on the owner's PC;
4. a check of the run;
5. the keep decision.

The spec's sha256 enters the ledger with A1's configuration before A1's
first run.

### RBT-104-A1 spec review outcome (2026-12-04)

**Result: FAIL.** The independent xHigh review (Codex, `gpt-6.1-sol` at
xHigh, session `01a2431f-6521-7d91-a4aa-a0e80612621a`) covered
`611eb6a..6555a90`. It found one P2 and one P3 finding:
- **F1 (P2): the stated purpose contradicts the approved formula.** Spec §1
  says A1 "never acts on a low or negative basis". The rule of §2 and §5
  tests only the z-score. So a basis that is still negative but at least
  two standard deviations above its own history halves the target.
  - The reviewer showed this with synthetic rows that the unchanged
    contract builder admits. The unchanged `futures_basis_health` then
    returns a z-score above 2.
  - The fix is either to correct the sentence to match the formula, or,
    with an owner ruling, to add a sign condition.
- **F2 (P3): the handoff misstates the staleness bound.**
  `CURRENT_STATE.md` says a value may be "24 hours old at most". Spec §4
  is strict: `D − 24 hours < t_D ≤ D`, so a value exactly 24 hours old is
  stale. The 2023 gap meets that edge, since its last observation is
  exactly 24 hours before the next decision.

**What passed:**
- **Completeness** against V8 §9 and Rulebook v2.0 §14.
- **Exactness against `futures_basis_health`.** The reviewer checked:
  - the rows it reads and the observation time it picks;
  - its averaging, history bounds and population divisor;
  - its minimum: 2,160 averages pass, 2,159 do not.

  The owner can be called unchanged in the core's numeric context. A1 must
  implement the staleness bound itself and map the owner's reason codes.
- **Determinacy.** These are all fixed:
  - `z = 2` cuts exposure;
  - an age of exactly 24 hours is stale;
  - the comparison span starts per venue, with no choice left;
  - Calmar over the span follows RBT-103's conventions;
  - the baseline is nine core runs.
- **Point in time.** Admission to `[2020-01-01, 2026-01-01)` and
  availability at the observation instant are enforced in code.
- **No tuning.** No A1 code, result, ledger entry or index exists.
- **The data facts,** checked against the public dataset index.
- **Implementability.** A1 fits in the existing V2 modules, with the
  frozen owners imported unchanged.
  - A new production module would need an owner-approved extension of
    RBT-007's frozen-code guard and RBT-007A's loaded-owner check.
  - The existing modules need none.
  - The spec's file hash must be bound into A1's configuration identity.
- **The record** is value-free.

**Next:** the owner's ruling on F1, the fixes as distinct commits, the
spec's new hash, and a re-review of the spec.

### RBT-104-A1 owner ruling on the spec review findings (2026-12-04)

- **F1:** the owner chose the recommended option, to fix the wording. The
  approved rule stays exactly as it is: `z ≥ 2` halves the target,
  whatever the sign of the basis. The purpose sentence is corrected: A1
  acts on the basis relative to its own history, so a negative basis that
  rises at least two standard deviations above that history also triggers
  it. No condition or parameter is added.
- **F2** needs no strategy ruling. The spec already states the strict
  bound, so the handoff's wording is fixed as found.

### RBT-104-A1 spec review fixes (2026-12-05)

One commit per finding:

| Finding | Commit | Fix |
| --- | --- | --- |
| F1 | `c3c0e0d` | Spec §1 now says A1 acts on the basis relative to its own history, never on its level or sign. A basis that is still negative, but at least two standard deviations above its history, also halves the target. The rule of §2 and §5 is unchanged. |
| F2 | `faf612c` | `CURRENT_STATE.md` now states the strict bound: a value must be strictly less than 24 hours old, so one exactly 24 hours old is stale. |

**The spec's new hash.** As fixed, the spec's sha256 is
`d3e85840866ad66d246e0add0ac405e4a6049ab3727e21c184463a64406aadb6`
(7,490 bytes). It replaces the hash recorded above,
`6e0cdabd1d3acae20cfffb3249d9d0d426db7827ebbf566ec2fd0b6081118fba`. No
A1 result exists, and spec §2-§11 are unchanged.

**Regressions.** Both findings are wording, and no A1 code exists yet. The
regressions the review asks for go into A1's code tests:
- a negative annualized basis with `z > 2` gives `q_A1 = 0.5`, beside
  cases with a negative `z`;
- values just under 24 hours old, exactly 24 hours old and just over it:
  fresh, stale and stale.

**Next:** an independent xHigh re-review of the spec, then A1's code.

### RBT-104-A1 spec re-review outcome (2026-12-05)

The independent xHigh re-review (Codex, `gpt-6.1-sol` at xHigh, session
`01a244fc-5564-7d30-ab98-38a0fb6d9764`) covered `6555a90..75af0e2`. It
**PASSED with no finding**:
- **F1 is fixed as the owner ruled.** `z ≥ 2` halves the target whatever
  the basis's sign, and no condition was added. The spec, the track,
  `CURRENT_STATE.md` and `INDEX.md` agree. The first review's probe now
  gives the rule's multiplier, 0.5.
- **F2 is fixed.** Synthetic ages just under, exactly at and just over
  24 hours are fresh, stale and stale.
- **The new hash** matches the committed spec: sha256
  `d3e85840866ad66d246e0add0ac405e4a6049ab3727e21c184463a64406aadb6`,
  7,490 bytes. Spec §2-§11 are byte-unchanged, and the diff touches only
  §1.
- **The first review's other conclusions still hold.** No A1 code,
  result, ledger entry or index exists.

A1's spec is final. **Next:** A1's code and its independent review, then
the run on the owner's PC, a check of the run and the keep decision.

### RBT-104-A1 Implementation Notes (the code, before the run)

**What was built (2026-12-05).** A1 is added to EPIC Y V2's existing
modules, as additive code. No new production module was made, so two
checks stay unchanged: RBT-007's frozen-code guard and RBT-007A's
loaded-owner check. The spec review found that a new module would need an
owner ruling. No owner, frozen EPIC Y V1 module, configuration, `data/` or
`research_artifacts/` file changed.

| Module | Adds |
| --- | --- |
| `trend_core.py` | `A1` and `ADDONS`; `Strategy.addons`, for the core only and recorded only when present; `order_decision`'s `multiplier`, `Q` in `[0, 1]`, which must be 1 for a strategy without an add-on. The module still reads only the venue's bars. |
| `trend_engine.py` | A1's owner: `a1_parameters`, `A1State`, `a1_states` and `a1_state`. `run_trend_backtest` takes A1's states for a core carrying A1, and only for one; its records carry A1's state. |
| `trend_metrics.py` | `span_calmar`, Calmar with its CAGR and maximum drawdown over any span, from day ends alone. It shares one computation, `_calmar_parts`, with `span_metrics`. |
| `trend_runner.py` | `A1_CONFIGURATION` (`CORE_A1`, purpose `ADDON_A1`), whose spec binds the spec file's sha256 and A1's parameters; `a1_plan`; plan kinds; `check_addon_specs`; the frozen dataset's basis rows and its extended snapshot's manifest; the add-on report `a1_report` and the keep decision; `run --plan-kind A1`. `verify`, `report` and `verify-report` take each plan's kind from its planned ledger. |

**No result changes.**
- **The development plan on synthetic data.** It ran on the eight
  synthetic datasets of RBT-103's parity check, under RBT-103's reviewed
  code and under this code. All 440 files are byte-identical, the planned
  ledgers included.
- **The spec hashes.** Every RBT-103 configuration's spec hash still
  equals the one in the committed public index `rbt103_dev_v1_index.json`.
  A test checks this.

**A1's owner (spec §3-§6).**
1. **What it reads.** Only `FuturesBasis` rows; it refuses anything else.
2. **Ordering.** The rows are sorted by observation time once.
3. **The value at decision `D`.** (Updated by the code review's F2 fix.)
   - `t_D` is the latest observation at or before `D` among the rows
     available at `D`.
   - With no row available at `D` at all, A1 is `A1_INPUT_MISSING`.
   - The value is fresh only when `D − 24 hours < t_D`. Otherwise A1 is
     `A1_INPUT_STALE`, and its record keeps `t_D`, the history's count
     and z when spec §5 defines it.
4. **The z-score.** `futures_basis_health` is called unchanged on the rows
   from `t_D − 180 days` to `D`, with `as_of = D`, a window of 180 days and
   a minimum of 2,160. Those are exactly the rows the owner reads from the
   whole series; a test compares the two.
5. **The rule.** (Updated by the code review's F1 fix.)
   - The owner's reason codes become `A1_INSUFFICIENT_HISTORY` and
     `A1_ZERO_VARIANCE`.
   - When the owner gives a z, A1 also checks exactly, in rationals,
     whether every hourly average in `H` is equal. If they all are,
     `sd(H) = 0`, and A1 is `A1_ZERO_VARIANCE`.
   - Otherwise `z ≥ 2`, compared as a Decimal, gives `q = 0.5`.
6. **Context and reuse.**
   - Everything runs in the core's numeric context.
   - One evaluation per plan serves every venue and rung, since the
     basis is shared.
   - Within it, the owner's outcome for a `t_D` row is computed once.
     Later decisions with the same `t_D` reuse it only when every row up
     to `t_D` is available at them, since the owner then reads the same
     rows.

**The plan (`run --plan-kind A1`).**
- **Its runs.** 18 runs: on each venue and rung, the baseline `CORE`,
  then `CORE_A1`. Both run over the whole data window.
- **Its planned ledger** binds the extended snapshot's manifest digest.
- **The spec check.** `run` and `verify` refuse unless the spec file in
  the public repository is the approved bytes.

**The report** is `a1_report.json`, private, with
`<plan id>_report_index.json`, public and value-free. It carries:
- every run's §18 metrics, with per-year and half-year results, in
  RBT-103's form;
- A1's states over each run carrying it: the decisions that evaluated
  it, its multipliers and its drop-out reasons;
- the DSR of `CORE` and `CORE_A1` on each venue at `base`, deflated by
  every trial in the ledger;
- the comparison on every venue and rung:
  - the span starts at the first decision with A1 defined and fresh,
    never before the trading start;
  - Calmar, with its CAGR and maximum drawdown, of the baseline and of
    the baseline plus A1 over that span;
- **the keep decision.** `KEPT` only if the baseline plus A1 is higher on
  all three venues at `base`. A tie, an undefined Calmar or a missing
  result is `NOT_KEPT`.

Its ledger snapshot follows RBT-103's rules: it reads finished plans only,
and `verify-report` remakes it from the snapshot it holds.

**Readings the spec leaves to the implementation.** None changes a result
of the core.
1. **The baseline is rerun in A1's plan.** Its 9 `CORE` runs have the core's
   spec hash, so they add no trial. The report's DSR refuses two results of
   one configuration on a venue at `base` that disagree, so the report also
   checks that the rerun core matches RBT-103's.
2. **Calmar over the comparison span** uses each run's own day-end NAV from
   the span's first decision. Neither portfolio restarts, as the spec review
   read it.
3. **The keep decision's word in public** is the owner's call when it is
   recorded, as it was for the go/no-go.

**Tests.** 26 new tests in `test_research_backtest_trend_addon_a1.py`, all
synthetic. They cover:
- the rule at exactly `z = 2` and just below;
- a negative basis with `z > 2` (review F1);
- the minimum history;
- the strict staleness bound (review F2);
- drop-out;
- availability and later rows;
- parity with the owner over the whole series, past 180 days;
- the input surface, the numeric context, and the parameters and spec
  file;
- the strategy record and `Q`;
- the engine's use of A1's states;
- the unchanged spec hashes;
- the plan and the spec check;
- an A1 plan run on synthetic data, and the ledger's structural checks on
  A1's results;
- the comparison span, `span_calmar`'s parity with `span_metrics`, and the
  keep decision's cases;
- the report and its value-free index;
- each report taking only its own kind of plan;
- the command line: `run`, `verify`, `report` and `verify-report`,
  including a run refused without the approved spec.

One existing test's fake dataset gained the extended snapshot that the
real loader always has. Its assertions are kept, and two are added.

**Mutation testing.** 26 mutants of A1's code across the four modules.
They cover the threshold, the haircut, the staleness and window bounds,
the minimum, availability, the multiplier's use, the record, the numeric
context, `Q`'s checks, the spec binding and its check, the keep
comparison, the span's start, the ledger's structural checks, the plan
kinds, `span_calmar` and `verify`'s spec check. The A1 tests kill every
one, and the unmutated control passes. The code review's fixes add
5 tests (31 in all) and a second round of 16 mutants, all killed; see
"RBT-104-A1 code review fixes".

**The owner's rounding and a constant history (code review F1).** The
suite's one xfail is a known P2 defect of the frozen Phase-1 owner
`futures_basis_health`. Its arithmetic, in the core's 28-digit context,
can leave an exactly constant history a tiny spread, so it gives a z
where `sd(H) = 0`.
- **The first version of these notes** argued that the frozen dataset
  cannot reach this. The code review showed the argument unsound: the
  dataset contract admits values with more digits than the context
  holds, and a basis that moves in step with the time to expiry.
- **The fix, by the owner's ruling.** A1 now checks exactly whether
  every hourly average in `H` is equal, and drops out as the spec says.
  The owner and the spec are unchanged.
- **One residual case stays with the owner.** A history whose hourly
  averages differ only past the context's 28 digits can round to a
  constant one. The owner then finds no spread and gives no z, so A1
  drops out as `A1_ZERO_VARIANCE`. Spec §5 has z computed by the owner,
  unchanged, in the core's context. So no z exists there for A1 to use.
  Reaching this needs averages with more than 28 significant digits.
  At the stored 18 decimal places, with one or two contracts an hour,
  that needs an annualized basis of at least 10^9.

**Validation (2026-12-05).**
- **The trend test modules** hold 216 tests, 26 of them A1's. All pass.
- **The full suite** at `1750ccd`: 9,460 passed, 3 skipped, 1 xfailed and
  0 failed in 6,605.26s. That is RBT-103's 9,434 plus the 26 new tests.
  RBT-007's frozen-code guard and RBT-007A's loaded-owner check pass in
  it.
- `compileall` and `git diff --check` pass.
- **Nothing ran on real data.** No database was connected, no real basis
  value was read, and the holdout stays NOT COLLECTED.

**How the run goes (after the code review).**
- **Where.** On the owner's PC, at the reviewed commit, with no
  uncommitted tracked change.
- **The store.** The V2 run store `~/backtest_evidence_v2_runs`, at
  `f36ad14`. It holds RBT-103's plan, so the ledger's trials are RBT-103's
  seven and `CORE_A1`.
- **The steps:**
  1. `run --plan-kind A1 --ticket RBT-104 --plan-id rbt104_a1_v1`;
  2. `verify`;
  3. `report`;
  4. `verify-report`.

  Then the plan and report are copied to the private repository's main
  branch.
- **Time.** A1's states call the owner once per fresh decision, about
  2,000 times over up to 8,640 rows, so they take minutes.

### RBT-104-A1 code review outcome (2026-12-05)

Codex (`gpt-6.1-sol`, xHigh), the independent review of A1's code over
`76933b2..5a10044`: **FAIL**, with two P2 findings. Nothing ran on real
data. No real basis value, private store or sealed sample was read.

- **F1 (P2, confirmed): the dataset contract does not exclude the
  inherited zero-variance defect.** The notes' argument that the frozen
  dataset cannot reach it is unsound:
  - the stored numbers allow more significant digits than the core's
    28-digit context, so even a terminating constant history can round
    in the owner's mean;
  - a raw basis can move exactly in step with the time to expiry.

  A synthetic history the contract admits shows both cases:
  - an exactly constant history and a higher latest value: the owner
    gives a huge z, so A1 halves the target (`q = 0.5`) where spec §5-§6
    gives `A1_ZERO_VARIANCE` and `q = 1`;
  - an equal latest value: `z = −1`, `q = 1`, with no reason. The
    comparison span then treats a decision as defined that the spec
    does not.

  Owner question: which treatment applies when the unchanged owner
  reports a defined z-score for an exactly constant history?
- **F2 (P2, confirmed): a stale decision drops `t_D` and the history's
  count.** Spec §4 defines `t_D` as the latest available observation,
  fresh or not. Spec §9 has every decision record carry `t_D` and the
  number of hourly averages in `H`. A1 records both as empty when the
  value is stale. The existing staleness test asserts the empty time.

**What passed.**
- **The core's results are unchanged.** Against `479d317`, eight
  synthetic shapes gave 140 results and 440 files byte-identical, and a
  54-entry development plan gave all 165 files identical, its report
  included. The baseline reruns are unchanged, and the spec hashes match
  the committed index.
- **Point in time and the holdout.** The frozen reader and builder
  exclude rows outside the window. The owner filters both times. The
  last decision reads no 2026 observation.
- **The plan, the ledger and recovery.** The spec file's digest and the
  extended manifest are bound. `run` and `verify` check the spec. Kinds
  come from the planned ledger. `CORE_A1` adds exactly one trial.
  Recovery is no weaker.
- **The report and the keep criterion** follow V8 §9. Reports reproduce
  after a later trial. The public index is value-free.
- **Robustness and the tests.** On a synthetic 48,000-hour series,
  2,000 states take about 89 seconds. An independent mutation round
  killed 26 of 26 mutants.

The report is kept at `/tmp/codex-rbt104/code_review1_report.md`.

### RBT-104-A1 owner ruling on the code review findings (2026-12-05)

- **F1: an exact check in A1.** When the owner gives a defined z, A1
  checks exactly, with no rounding, whether every hourly average in `H`
  is equal. If they all are, `sd(H) = 0`, so A1 records
  `A1_ZERO_VARIANCE` with `q = 1`, as spec §5-§6 say. The owner and the
  spec stay unchanged. Every other z still comes from the owner. The
  check stops as soon as two hours differ.
- **F2: a stale record carries `t_D`, the history's count and z when it
  is defined.** This is the literal reading of spec §4, §5 and §9: §5
  defines z by the history's size and spread only, and §10 treats
  "defined" and "fresh" as separate conditions. The reason stays
  `A1_INPUT_STALE`, and `q` stays 1.

### RBT-104-A1 code review fixes (2026-12-05)

The fixes follow the owner's ruling, one commit each. Only A1's state
code and its tests change. No owner, spec, frozen module, configuration,
`data/` or `research_artifacts/` file changed. No core or development run
calls the changed code.

- **F2 (`89b71fb`, `616421a`): a stale record keeps `t_D`, the history
  and z.**
  - `t_D` is now the latest observation at or before `D` among the rows
    available at `D`, fresh or not.
  - A stale decision still drops out with `q = 1` and
    `A1_INPUT_STALE`. Its record now carries `t_D`, the history's count
    and z when spec §5 defines it.
  - **Speed.** Stale decisions now call the owner. In a plan's synthetic
    tests, most calendar decisions fall after the basis ends, so the A1
    module took about 6 minutes instead of 30 seconds. So the owner's
    outcome for a `t_D` row is now computed once. A later decision with
    the same `t_D` reuses it only when every row up to `t_D` is
    available at it, since the owner then reads exactly the same rows.
    A test checks that a history row published late is read from its
    availability on, with the decisions in either order.
  - **Tests.** The staleness test asserted the empty `t_D`, which was the
    defect. It now asserts the spec's fields, including a stale `z = 2`
    with `q = 1`. The owner parity test now covers stale decisions. A new
    test covers the 2023 gap's shape.
- **F1 (`e32bc94`): an exact check for a constant history.**
  - When the owner gives a z, A1 checks exactly, in rationals, whether
    every hourly average in the owner's `H` is equal. If they all are,
    A1 drops out as `A1_ZERO_VARIANCE` with `q = 1`.
  - The check reads the rows available at `D` observed in
    `[t_D − 180 days, t_D)`, and stops at the first hour that differs.
  - **Tests** cover:
    - constant histories the owner rounds: a large terminating value, a
      non-terminating one, two contracts averaging the value, and two
      contracts at `t_D`;
    - one hour `1e-18` apart, which keeps the owner's z;
    - `H`'s bounds and availability;
    - a stale value over a constant history;
    - a constant history that the basis contract and the frozen builder
      admit.

  Each new test asserts that the owner gives a z there, so the check
  decides. The notes' unsound argument is replaced by an account of the
  fix and of the one residual case, which stays with the owner.

**Mutation testing of the fixes.** 16 mutants of the changed code:
- the stale record's three fields;
- the strict bound;
- the availability scan;
- the reuse's condition, its store and its availability measure;
- the check being off;
- the check's reading of `t_D`, availability and both bounds;
- hourly averages read as rows;
- a rounded mean;
- a check of the first two hours only.

Two survived the first round:
- reusing an outcome without its condition, which a test in time order
  alone cannot see;
- reading `t_D`'s other contracts as history, which no test with two
  contracts at `t_D` exposed.

The tests were strengthened, and the final round kills all 16. The
unmutated control passes.

**Validation of the fixes (2026-12-05).** The full suite at `c8f45fb`:
9,465 passed, 3 skipped, 1 xfailed and 0 failed in 6,496.97s. That is
the earlier 9,460 plus the 5 new tests. The xfail is the frozen owner's
known P2 defect, as before.

### RBT-104-A1 code re-review outcome (2026-12-05)

The independent xHigh re-review of A1's code (Codex, `gpt-6.1-sol` at
xHigh, session `01a24626-06bd-7c43-bc25-1854a7aef2d9`) covered
`5a10044..65055f6`. It **PASSED with no finding**.
- **F1 is fixed as the owner ruled.** The check compares the exact
  rational hourly averages, with no rounding or tolerance. It reads the
  rows available at `D` in `[t_D − 180 days, t_D)`, including the lower
  bound, and excludes every contract at `t_D`. Every other z is the
  owner's, unchanged. The review's earlier regression and counterexample
  pass. Independent probes covered:
  - contracts that differ but average equally within an hour;
  - an exact non-terminating average;
  - availability and both bounds;
  - a stale value over a constant history;
  - a spread of `1e-18` at five positions in the history, which keeps the
    owner's z.

  The residual case reproduced as the notes describe it. The notes'
  account is accurate and value-free.
- **F2 is fixed as the owner ruled.** `t_D` is the latest available
  observation at or before `D`, fresh or not. A stale record keeps `t_D`,
  the history's count and z when it is defined, with `q = 1` and
  `A1_INPUT_STALE`. Ages one microsecond below, at and above 24 hours
  confirm the strict bound.
- **The outcome reuse is exact.** Reuse needs every row up to `t_D` to be
  available, both when an outcome is stored and when it is read. The
  reviewer compared A1's states with the owner's over late rows, several
  contracts per hour, shuffled rows, and forward, reverse and random
  decision orders. The batch and single states agree.
- **No other change in behavior.**
  - All 1,996 fresh states over a 48,000-hour synthetic series match
    `5a10044`.
  - 140 results, 440 files and eight planned ledgers over eight synthetic
    shapes match RBT-103's reviewed code (`479d317`).
  - A 54-entry synthetic development plan matches across 165 files, its
    report and its public index.
  - Every configuration's spec hash is unchanged.
  - The trial count, the digest protocol, recovery, report reproduction
    and the keep criterion hold.

  Only `trend_engine.py`, A1's tests and the records changed.
- **Point in time.** A1 reads only rows available at the decision, and the
  unchanged reader and builder refuse synthetic rows before 2020 or in the
  holdout. A1's own state code assumes rows the builder admitted.
- **Performance.** On 48,000 synthetic hours with one or two contracts
  each, a 96-hour gap and 2,000 decisions, the fixed code took 85 seconds,
  against 83 seconds before the fixes.
- **The tests.** All eight new and changed tests fail against `5a10044`.
  The reviewer's own reconstruction of the 16 fix mutants killed all 16.
  The staleness test's change corrects the defect and is not a weakening.
- **No holdout or prohibited-window exposure,** and no owner question.

A1's code review is closed.

### RBT-104-A1 owner ruling on the run (2026-12-05)

The run follows the owner's rulings for RBT-103's run (2026-12-04): the
run store is the private repository's worktree at `f36ad14`, and the check
of the run reads a value-free record staged outside the private
repository.

The owner chose the recommended option on one new question: **the keep
decision in public.** The public record states `KEPT` or `NOT_KEPT` and
the criterion, as for RBT-103's GO. It gives no metric value. The values
stay in the private report.

### RBT-104-A1 the run (2026-12-05)

- **Where.** On the owner's PC, with plan id `rbt104_a1_v1`:
  - at the reviewed public commit `65055f6`, with no uncommitted tracked
    change;
  - from the V2 run store, a git worktree of the private repository at
    `f36ad14`.

  No database was connected, and no network was used.
- **The plan:** 18 entries, the core and the core with A1 on three venues
  × three rungs. All 18 were written to the ledger before any run.
- **The four steps** each ran in a fresh process, and each exited 0:

  | Step | Start (UTC) | End (UTC) | Outcome |
  | --- | --- | --- | --- |
  | `run` | 12:35:54 | 12:39:36 | 18 runs, all `COMPLETED`; 56 private files and the plan's public index |
  | `verify` | 12:39:36 | 12:43:20 | reproduced byte for byte (57 files) |
  | `report` | 12:43:20 | 12:43:23 | the private report and its public index |
  | `verify-report` | 12:43:23 | 12:43:26 | reproduced byte for byte |

- **The private files.** The plan's 57 files and the report are committed
  to the private repository's main branch as `3a17a58`. All 58 were
  copied there unchanged, which their sha256 digests confirm.
- **The public indexes,** under `backtest_evidence/research_backtest_v2/`:

  | File | sha256 | Bytes |
  | --- | --- | --- |
  | `rbt104_a1_v1_index.json` | `82f47e29b5ba2e9b3aa5948461a62728763236bcd32e22480e21961b30c98102` | 13,498 |
  | `rbt104_a1_v1_report_index.json` | `ce27a08c3500b5f91f44a41b89db6f99d8d7ae66f2e26abbeefaf3a37e60bc95` | 1,091 |

  Both are value-free: digests, sizes, counts and identities. The report
  index binds:
  - the report's sha256
    `550df8d9687944f14a24256e2658db3eee5cf5f6dac62d622419d54fd6372ab4`;
  - the planned ledger's sha256
    `6f953710ebdf02b2ea1053b1e6e24d0fe1c4f7093bee9576a8a76ccdb5f17372`;
  - A1's spec sha256 `d3e85840…aadb6`;
  - its counts: 18 completed runs, two ledger plans and eight trials.
    `CORE_A1` is the one new trial.
- **A1's keep decision (V8 §9): NOT_KEPT.** The criterion: A1 is kept
  only when, with A1, the Calmar is strictly higher than the baseline's
  on all three venues at `base`, each over A1's comparison span. A tie is
  not kept. The baseline is the frozen core alone. The decision is
  mechanical, from the private report. It is development evidence only.
- **The next add-on's baseline** stays the frozen core alone, since no
  add-on has been kept.
- **The holdout** stays NOT COLLECTED. BTC-019 is untouched.

**Next:** the independent xHigh check of the run, on a value-free record.
Then A2's spec, which the owner approves before A2's first run.

### RBT-104-A1 check of the run outcome (2026-12-05)

**Result: FAIL.** The independent xHigh check of the run (Codex,
`gpt-6.1-sol` at xHigh, session `01a24711-2f24-77f0-b36a-739f1e5ff6fc`)
covered `65055f6..b96e544` and the value-free record, as the owner ruled.
It read neither the private repository nor the run store. It found one P2
finding:
- **F1 (P2): the public record says more than the keep word and the
  criterion.** The run's record in this track and in `CURRENT_STATE.md`
  states the comparison's outcome on each venue. The owner's ruling makes
  public only `NOT_KEPT` and the criterion. Seven of the eight patterns of
  the three venues' outcomes give `NOT_KEPT`, so the sentence tells which
  pattern occurred, which the value-free indexes do not show. The
  reviewer's correction: keep `NOT_KEPT`, state the criterion, and remove
  the statement about each venue from both files.

**Everything else passed:**
1. **The code that ran** is the reviewed `65055f6`, with no uncommitted
   tracked change. The scope changes only the two indexes, the track and
   `CURRENT_STATE.md`.
2. **The plan.** The reviewer rebuilt A1's 18 entries without data. Their
   ids, purposes, venues, rungs, order and spec hashes match the index.
   `CORE_A1` binds A1's approved spec sha256, and each `CORE` spec hash
   equals RBT-103's for the same venue and rung. The log runs each entry
   once, in the ledger's order, after the ledger was written.
3. **The files.** The 57 plan files and the report agree in name, digest
   and size across the index, the private listing and the private
   commit's tree. The commit only adds them. The reviewer rebuilt 39 of
   the 57 plan files without private results.
4. **The report index** was recomputed byte for byte (1,091 bytes). Its
   counts follow from the plans: 18 runs, two ledger plans and eight
   trials, `CORE_A1` being the one new trial.
5. **The dataset identity** is RBT-003's freeze, with the extended
   manifest that binds the basis rows. The whole planned ledger (14,922
   bytes) was rebuilt from public evidence and matches its digest.
6. **Reproduction.** Each step runs in its own process and exits 0.
7. **Point in time.** The basis builder admits rows only inside the data
   window, and A1 filters by observation and availability. Synthetic
   checks confirm both bounds. The RBT-001 guard is unchanged, and the
   holdout stays NOT COLLECTED.

The keep word itself cannot be checked without the private report.

### RBT-104-A1 owner ruling on the check of the run (2026-12-05)

The owner chose the recommended option on F1: **remove the sentence.**
- The run's record in this track and in `CURRENT_STATE.md` states only
  `NOT_KEPT` and the criterion, as the reviewer suggested.
- `b96e544` stays in the branch's history as it is. There is no history
  rewrite.
- A re-check of the run follows the fix.

### RBT-104-A1 fix of the check's finding (2026-12-05)

- **F1 (`785722c`).** The run's record in this track and in
  `CURRENT_STATE.md` now states `NOT_KEPT` and the criterion only. The
  statement about each venue is removed. The fix changes only those two
  passages.
- **Validation.** No test reads either file, and no code, index or
  private file changed, so no test was rerun.

### RBT-104-A1 re-check of the run outcome (2026-12-05)

The independent xHigh re-check (Codex, `gpt-6.1-sol` at xHigh, session
`01a247d6-0485-7af1-b680-13c0a21cc5e0`) covered `b96e544..c607fef`. It
**PASSED WITH NON-BLOCKING FINDINGS**:
- **F1 is fixed as the owner ruled.** Both passages state `NOT_KEPT`
  without any observed venue comparison. No other text in either file
  tells anything about A1's results beyond the keep word and the
  criterion. The FAIL record does not repeat the removed sentence.
- **The records are accurate.** The FAIL record matches the check's
  report, and the ruling is recorded as given.
- **The rest of the check holds.** Each commit in the range changes only
  the track and `CURRENT_STATE.md`. Both public indexes are byte-identical
  to `b96e544`.
- **One P3 finding:** the handoff's criterion left out "each over A1's
  comparison span", which this track states. It affects neither the run
  nor the disclosure. It is fixed in `49209ae`, which adds those words.
- **No holdout or prohibited-window exposure,** and no owner question.

**A1's sub-step is closed.** A1 is `NOT_KEPT`, so the baseline for the
next add-on stays the frozen core alone.

**Next:** A2's spec, the funding-extreme haircut (Rulebook v2.0 §14). It
is written, hashed and approved by the owner before A2's first run.

### RBT-104-A2 spec (2026-12-07)

A2's spec is
[`swing_v2_0_addon_a2_funding_extreme_haircut_v1.md`](../strategy/swing_v2_0_addon_a2_funding_extreme_haircut_v1.md),
spec version `A2_FUNDING_EXTREME_HAIRCUT_V1`. As committed, its sha256 is
`4dd7329a2d398af455467bfec16fc41fe2346ea5c8785f17b2c6ccbf3b91cb74`
(9,650 bytes). No result of A2 exists.

**The owner's rulings (2026-12-05).** The owner chose the recommended
option on each of four questions. All values were chosen without looking
at the funding series.
1. **The form: A1's form, on the upper side:**
   - the 7-day average of the frozen dataset's funding rate;
   - its z-score against the 180 days before it;
   - both computed by the Phase-1 owner `funding_health` unchanged;
   - `q_A2 = 0.5` when `z ≥ 2`, and 1 otherwise, whatever funding's
     sign. A low extreme never cuts.

   A1's form includes the two rules from A1's code review. Zero spread is
   judged exactly. A stale record keeps `t_D`, the history's count, and z
   when it is defined.
2. **The minimum history:** 270 averages. That is half of the about 540
   in the 180-day window, at three settlements a day.
3. **The staleness bound:** a value must be strictly less than 24 hours
   old, as for A1.
4. **No rebalance trigger of its own.** A change of `q_A2` trades only
   under Rulebook v2.0 §9's existing triggers.

**Readings the spec makes,** all within Rulebook v2.0 §14 and policy V8 §9:
- the baseline is the frozen core alone, since A1 was not kept;
- the comparison span starts per venue, as for A1, at the later of:
  - the first decision at which A2 is defined and fresh;
  - the baseline's trading start;
- when several drop-out reasons apply, the record states the first in the
  spec's table, as A1's code does;
- the named limitations rest on the frozen dataset's public coverage
  record. No funding value was read. That record gives:
  - the first settlement, `2020-01-01 08:00`;
  - no gap;
  - the last stamp, `2025-12-31 16:00:00.001`, milliseconds after its
    hour.

**Next:**
1. an independent xHigh review of the spec;
2. A2's code and its review;
3. the run on the owner's PC;
4. a check of the run;
5. the keep decision.

The spec's sha256 enters the ledger with A2's configuration before A2's
first run.

### RBT-104-A2 spec review outcome (2026-12-07)

**Result: PASS WITH NON-BLOCKING FINDINGS.** The independent xHigh review
(Codex, `gpt-6.1-sol` at xHigh, session
`01a250c6-9adc-7421-9d09-d410f0e07d90`) covered `edd7fe9..860f020`. It
found one P3 finding:
- **F1 (P3): the millisecond limitation miscounts.** Spec §12 says that
  where the stamps 7 days apart differ in their offset, a 7-day window
  can hold 20 or 22 settlements instead of 21. The owner ends each window
  at a settlement `t`, over `(t − 7 days, t]`. On an eight-hour schedule,
  small offsets give 21 or 22 settlements, never 20. The finding affects
  the explanation only, not the calculation.

**What passed:**
- **Completeness.** The spec states everything V8 §9 and Rulebook v2.0
  §14 ask for. It also states the record's fields, the order of the
  drop-out reasons and what a stale record carries.
- **Exactness.** Every statement about `funding_health` is true of the
  code. A2 can call it unchanged, with a minimum of 270.
  - A slice of the rows available at `D` with
    `t_D − 187 days < observation_time ≤ t_D` gives the owner the same
    latest average, history count, z and reasons as the whole series.
  - A 180-day slice, as A1 uses, would change z.
- **Determinacy.**
  - `z = 2` cuts, and a value exactly 24 hours old is stale.
  - The exact zero-spread check must use the exact means of the admitted
    rates over each window, not the owner's rounded averages.
  - The reasons apply in the table's order.
  - The Calmar over the span comes from each run's continuous NAV, as
    for RBT-103 and A1.
  - The baseline's spec hashes stay RBT-103's, and A2 adds one trial.
- **Point in time.** The parser, the reader and the builder exclude any
  settlement whose period begins before 2020, and any at or after
  `2026-01-01 00:00`. A rate is available at its settlement.
- **No tuning.** No A2 result, index or ledger entry exists.
- **Implementability.** A2 fits the existing V2 modules:
  - the runner must be extended to carry the shared snapshot's funding
    rows;
  - the run's identity should bind a checked manifest that binds them.
- **The record.** The rulings are recorded consistently, and the record
  is value-free.
- **No holdout or prohibited-window exposure.**

**An owner question.** The public record does not establish an
eight-hour cadence throughout. Its coverage method finds no
discontinuity, which does not prove a complete grid. So the spec's counts
and dates that rest on that cadence are estimates:
- three settlements a day, 21 in a window and about 540 in the history;
- about 90 days, and early July 2020;
- a value 8 hours old.

The reviewer asks either for the authority for the cadence, or for those
statements to be qualified as conditional on it.

Any change to the spec needs the owner's approval before A2's first run
(the spec's header). **Next:** the owner's ruling.

### RBT-104-A2 owner ruling on the spec review (2026-12-07)

The owner chose the recommended option: **fix both, then a re-review.**
- **F1:** the count becomes 21 or 22 settlements.
- **The cadence:** one sentence states that the spec's counts and dates
  assume an eight-hour cadence, which the public record does not prove.

The rule and its values are unchanged. Each fix is its own commit. The
spec's new sha256 is recorded, and an independent xHigh re-review of the
spec follows before A2's code starts.

### RBT-104-A2 spec review fixes (2026-12-07)

The fixes follow the owner's ruling. Each is its own commit, and each
changes only spec §12's wording:
- **F1** (`369f5a9`): a 7-day window ends at a settlement `t` and covers
  `(t − 7 days, t]`. When the settlement 7 days before `t` is stamped
  further after its hour than `t` is, it falls inside the window, which
  then holds 22 settlements instead of 21.
- **The cadence** (`066dba0`): a new named limitation says the spec's
  counts and dates assume a settlement every 8 hours, which the public
  record does not prove. It lists them.

No rule, value, input, drop-out or comparison changed, and no funding
value was read. The spec's sha256 is now
`38b08ee4757f349b36b82984d79c81475cf3450ae9b77954fcf94b27edd944e5`
(10,046 bytes). That version enters the ledger with A2's configuration,
unless the re-review leads to another fix.

**Next:** the independent xHigh re-review of the spec.

### RBT-104-A2 spec re-review outcome (2026-12-07)

**Result: PASS WITH NON-BLOCKING FINDINGS.** The independent xHigh
re-review (Codex, `gpt-6.1-sol` at xHigh, session
`01a250ea-b992-7071-b028-4d38d73075e3`) covered `860f020..2fa7697`. It
found two P3 findings, both in spec §12's explanations:
- **R1 (P3): the cadence limitation's list is incomplete.** Two more
  statements rest on the assumed cadence: the cutoff `2020-01-08 00:00`
  for the partial averages, and the count of 22 settlements. On a
  synthetic four-hour series, which the parser accepts and the coverage
  record would show without a discontinuity, a window first holds 21
  settlements on 2020-01-04.
- **R2 (P3): the overlapping averages are described without their
  exceptions.** "Each 7-day average holds 21 settlements, and the next
  one drops one and adds one" is not true where the stamps differ by
  milliseconds, as the bullet below it now says, nor for the partial
  first averages. With two settlements stamped late, three windows in a
  row hold 21, 22 and 21. The conclusion, that the averages overlap
  heavily, holds.

**What passed:**
- **F1** is fixed as the owner ruled. The reviewer reran the first
  review's probe and 100 more combinations of offsets: a window holds 21
  or 22 settlements, never 20.
- **The cadence sentence** states the assumption as ruled, and every
  item it lists belongs there.
- **The hash.** The recorded sha256 and size are the spec's at
  `2fa7697`. Every byte before §12 is unchanged since `860f020`.
- **Nothing else changed:** no rule, input or comparison, and no owner,
  code, test or index. The first review's other conclusions still hold.
- **The record** is accurate and value-free.
- **No holdout or prohibited-window exposure,** and no owner question.

Any change to the spec needs the owner's approval before A2's first run
(the spec's header). **Next:** the owner's ruling.

### RBT-104-A2 owner ruling on the spec re-review (2026-12-07)

The owner chose the recommended option: **fix both, and A2's code review
checks the fixes.**
- **R1:** the cadence limitation's list adds the cutoff
  `2020-01-08 00:00` and the count of 22 settlements.
- **R2:** the overlapping averages are described as nominal, with the
  partial first averages and the millisecond stamps as the exceptions.

The rule and its values are unchanged. Each fix is its own commit, and
the spec's new sha256 is recorded. There is no third spec review: A2's
code review re-reads the spec, checks these two fixes, and checks that
the code binds the spec's sha256.

### RBT-104-A2 spec re-review fixes (2026-12-07)

The fixes follow the owner's ruling. Each is its own commit, and each
changes only spec §12's wording:
- **R1** (`4d00ca5`): the cadence limitation's list now also names 21
  or 22 settlements in a 7-day window and the cutoff `2020-01-08 00:00`.
- **R2** (`3266977`): the overlapping averages hold 21 settlements, and
  the next drops one and adds one, nominally. The partial first averages
  and the millisecond stamps are named as the exceptions.

No rule, value, input, drop-out or comparison changed, and no funding
value was read. The spec's sha256 is now
`4e820d7962ec1832c2397076405b022685149efadfdfa1282fdccb40a5384fd5`
(10,180 bytes). That version enters the ledger with A2's configuration,
unless A2's code review leads to another fix.

**Next:** A2's code, then its independent xHigh review, which also checks
these two fixes.

### RBT-104-A2 Implementation Notes (the code, before the run)

**What was built (2026-12-07, `2be8ed8`).** A2 is added to EPIC Y V2's existing
modules, as additive code, as A1 was. No new production module was made,
so RBT-007's frozen-code guard and RBT-007A's loaded-owner check stay
unchanged. No owner, frozen EPIC Y V1 module, configuration, `data/` or
`research_artifacts/` file changed.

| Module | Adds |
| --- | --- |
| `trend_core.py` | `A2`, in `ADDONS` after `A1`. The module still reads only the venue's bars. |
| `trend_engine.py` | A2's owner: `a2_parameters`, `A2State`, `a2_states` and `a2_state`. `ADDON_STATES` names each add-on's state type and record field. `run_trend_backtest` takes the states of the one add-on a core carries; a core carrying two refuses. |
| `trend_runner.py` | `AddOn` and `ADDON_SPECS`: each add-on's purpose, spec file and sha256, parameters and record field. `A2_CONFIGURATION` (`CORE_A2`, purpose `ADDON_A2`), whose spec binds the spec file's sha256 `4e820d79…84fd5` and A2's parameters; `addon_plan` and `a2_plan`; the plan kind `A2`; `uses_funding` and `plan_identity`; the shared snapshot's funding rows and manifest digest; `check_addon_specs` for each add-on a plan carries; the add-on report as `addon_report`, `addon_comparison` and `addon_keep`, with A1's functions kept as wrappers; `a2_report`; `run --plan-kind A2`. |

**No result changes.**
- **Parity.** Under `be4094f`, the code before A2, and under this code,
  these are byte-identical, 480 files in all:
  - the development plan on the eight synthetic datasets of RBT-103's
    parity check;
  - A1's synthetic plan from A1's tests, and its report and report index;
  - the planned ledgers of the real development and A1 plans.
- **The spec hashes.** Every RBT-103 configuration's spec hash still
  equals `rbt103_dev_v1_index.json`'s, and every A1 plan entry's spec
  hash equals `rbt104_a1_v1_index.json`'s. Tests check both.

**A2's owner (spec §3-§6).**
1. **What it reads.** Only `FundingRate` rows; it refuses anything else.
2. **Ordering.** The rows are sorted by observation time once.
3. **The value at decision `D`.**
   - `t_D` is the latest settlement at or before `D` among the rows
     available at `D`.
   - With no row available at `D` at all, A2 is `A2_INPUT_MISSING`.
   - The value is fresh only when `D − 24 hours < t_D`. Otherwise A2 is
     `A2_INPUT_STALE`, and its record keeps `t_D`, the history's count
     and z when spec §5 defines it.
4. **The z-score.** `funding_health` is called unchanged on the rows
   observed after `t_D − 187 days` up to `D`, with `as_of = D`, windows of
   7 and 180 days and a minimum of 270.
   - Those rows give the owner exactly what the whole series gives: the
     history's earliest average, at `t_D − 180 days`, is the mean of the
     7 days before it. The spec review found this slice; a 180-day slice,
     as A1 uses, would change z.
   - A test compares A2 with the owner over the whole series.
5. **The rule.**
   - The owner's reason codes become `A2_INSUFFICIENT_HISTORY` and
     `A2_ZERO_VARIANCE`.
   - When the owner gives a z, A2 checks exactly whether every 7-day
     average in `H` is equal. Each average is taken as the exact rational
     mean of the admitted rates over its window, not from the owner's
     rounded averages, as the spec review asked. If they are all equal,
     `sd(H) = 0`, and A2 is `A2_ZERO_VARIANCE`.
   - Otherwise `z ≥ 2`, compared as a Decimal, gives `q = 0.5`.
6. **Context and reuse.**
   - Everything runs in the core's numeric context.
   - One evaluation per plan serves every venue and rung, since the
     funding rows are shared.
   - The owner's outcome is reused across decisions sharing `t_D` only
     when every row up to `t_D` is available at the decision.

**The plan (`run --plan-kind A2`).**
- **Its runs.** 18 runs: on each venue and rung, the baseline `CORE`,
  then `CORE_A2`. Both run over the whole data window.
- **Its planned ledger** binds the shared snapshot's manifest digest,
  which binds the funding rows. It does not bind the extended snapshot,
  which A2 does not read.
- **The spec check.** `run` and `verify` refuse unless the spec file in
  the public repository is the approved bytes.

**The report** is `a2_report.json`, private, with
`<plan id>_report_index.json`, public and value-free. It has A1's report's
form: every run's §18 metrics, A2's states over each run carrying it, the
DSR of `CORE` and `CORE_A2` on each venue at `base`, the comparison over
A2's span on every venue and rung, and the keep decision. Its baseline
text records that A1 was not kept.

**Readings the spec leaves to the implementation.** None changes a result
of the core or of A1.
1. **The baseline is rerun in A2's plan.** Its 9 `CORE` runs have the
   core's spec hash, so they add no trial. `CORE_A2` is one new trial:
   the ledger then holds RBT-103's seven, `CORE_A1` and `CORE_A2`, nine
   in all.
2. **Calmar over the comparison span** uses each run's own day-end NAV, as
   for A1.
3. **One add-on per core.** None has been kept, so the engine refuses a
   core carrying two add-ons. Combining kept add-ons is for when one is
   kept.
4. **The record field** is `a2`, beside the core's fields, as A1's is
   `a1`.

**Tests.** 31 new tests in `test_research_backtest_trend_addon_a2.py`, all
synthetic. They cover:
- the rule at exactly `z = 2` and just below;
- an average still negative with `z = 2`, and a low extreme that never
  cuts;
- the minimum history;
- the strict staleness bound, and the stale record's contents;
- a settlement stamped a millisecond after the decision, and a window of
  21 or 22 settlements by the stamps (spec review F1);
- a stale record through a gap, later rows and late publication;
- the owner's outcome reused only where every row up to `t_D` is read;
- drop-out for a missing input and for a constant history, the owner's
  and the exact check's, including H's bounds;
- parity with the owner over a whole irregular series;
- the input surface, the numeric context, and the parameters and spec
  file;
- the engine's use of A2's states, and its refusals;
- A1's plan and spec hashes unchanged;
- A2's plan, the spec check and the dataset identity;
- an A2 plan run on synthetic data, and the ledger's structural checks;
- the comparison span and the keep decision's cases;
- the report and its value-free index;
- each report taking only its own kind of plan;
- the command line: `run`, `verify`, `report` and `verify-report`,
  including a run refused without the approved spec.

One existing test's fake dataset gained the shared snapshot that the real
loader always has. Its assertions are kept, and two are added.

**Mutation testing.** 42 mutants of A2's code and of the add-on code it
shares with A1, across the three modules. They cover:
- the threshold, the haircut, the minimum and the staleness bound;
- the 187-day slice, the exact check and its bounds;
- availability, the owner's reasons, the stale record, reuse, the numeric
  context and the input surface;
- the multiplier's use, the record, the state's type and the one-add-on
  rule;
- the add-on list, the spec binding and its check, the dataset identity
  and the plan's states;
- the ledger's structural checks and the configuration check;
- the report's fields, baseline and reason, the plan kind, the loader and
  the keep comparison.

A2's and A1's tests and the runner's loader test kill all 42, and the
unmutated control passes. Three survived the first round, all in the
exact check: its availability filter, its upper bound, and the stale
record's z. One test was extended to kill them, as A1's tests do for A1.

**Validation (2026-12-07).**
- **The trend test modules** hold 252 tests, 31 of them A2's. All pass.
- **RBT-007's frozen-code guard and RBT-007A's loaded-owner check** pass.
- **The full suite** at `c870627`, the commit of these notes: 9,496
  passed, 3 skipped, 1 xfailed and 0 failed in 6,580.26s. That is the
  9,465 of A1's last suite plus the 31 new tests. RBT-007's frozen-code
  guard and RBT-007A's loaded-owner check pass in it.
- `compileall` and `git diff --check` pass.
- **Nothing ran on real data.** No database was connected, no real
  funding value was read, and the holdout stays NOT COLLECTED.

**How the run goes (after the code review).**
- **Where.** On the owner's PC, at the reviewed commit, with no
  uncommitted tracked change.
- **The store.** The V2 run store `~/backtest_evidence_v2_runs`, at
  `f36ad14`. It holds RBT-103's and A1's plans.
- **The steps:**
  1. `run --plan-kind A2 --ticket RBT-104 --plan-id rbt104_a2_v1`;
  2. `verify`;
  3. `report`;
  4. `verify-report`.

  Then the plan and report are copied to the private repository's main
  branch.
- **Time.** On a synthetic series of six years of settlements, A2's
  states take about 2.5 minutes. `run` and `verify` each compute them
  once.

### RBT-104-A2 code review outcome (2026-12-07)

The independent xHigh review of A2's code (Codex, `gpt-6.1-sol` at xHigh,
session `01a251b8-3083-7da2-9f0d-1a7ad0d41238`) covered `be4094f..5a9e8c9`
and, as the owner ruled, the spec's last fixes in `2fa7697..be4094f`. It
**PASSED with no finding**.
- **The spec, exactly.**
  - A2 reads only the funding rows observed and available at the
    decision instant, and takes the latest visible settlement as `t_D`.
  - It calls the owner `funding_health`, unchanged, in the core's numeric
    context, with windows of 7 and 180 days and a minimum of 270.
  - The 187-day slice keeps every average the owner uses. The reviewer
    compared A2 with the owner over whole series with:
    - gaps, late publication, several rows at one settlement and
      millisecond stamps;
    - rows in shuffled order;
    - decisions in forward, reverse and random order.
  - `z = 2` exactly halves the target, negative funding can trigger it,
    and a low extreme never does.
  - The zero-spread check uses the exact rational means of the rates. The
    owner's own zero variance also drops A2 out.
  - The reasons' order and the stale record's contents are the spec's.
  - A2 is applied and recorded only at complete core decisions from the
    trading start. A probe confirmed it has no rebalance trigger of its
    own.
- **No result changes for the core or A1.**
  - 674 files are byte-identical under `be4094f` and this code:
    - eight synthetic development shapes;
    - a full 54-entry development plan;
    - an 18-entry synthetic A1 plan;
    - their reports and indexes.
  - All 72 public plan entries' spec hashes are unchanged.
  - The planned ledgers of `rbt103_dev_v1` and `rbt104_a1_v1` rebuild
    exactly, with their recorded digests.
  - A run without an add-on records exactly as before.
- **Point in time.**
  - The parser excludes funding periods that begin before 2020.
  - The reader and the replay builder enforce the development window, and
    A2 respects availability at each decision.
  - The last decision is `2026-01-01 00:00 UTC`. Its synthetic probe used
    only 2025 settlements, and a settlement at that boundary is refused
    upstream.
  - The RBT-001 guard is unchanged.
  - As with A1, A2's own state code assumes rows the builder admitted.
- **The plan and the ledger.**
  - A2's plan binds the spec's sha256 and the shared snapshot's manifest,
    which binds the funding rows' content. The loader checks the stored
    bytes, the public dataset index and the rebuilt manifests.
  - `run` and `verify` check the approved spec first.
  - A stored plan's kind comes only from its planned entries, and a
    report of the wrong kind refuses.
  - Synthetic lifecycle checks confirmed:
    - the digest is recorded before the result is published;
    - recovery of orphans;
    - refusal of altered result bytes or a missing digest record.
  - A2's results get the same structural checks as A1's.
  - The trial count is nine: RBT-103's seven, `CORE_A1` and `CORE_A2`.
    The baseline reruns add none.
- **The report and the keep decision.**
  - Each venue's comparison starts at its first defined, fresh A2
    decision, no earlier than the baseline's trading start.
  - Calmar uses each run's own day-end NAV.
  - A2 is kept only with a strictly higher Calmar on all three venues at
    `base`. A tie, an undefined value or a missing result is not kept.
  - The report and its public index reproduced byte for byte in three
    fresh processes, under three hash seeds. The index is value-free.
- **Robustness.**
  - The reviewer checked:
    - duplicate admission and several rows per settlement;
    - ordering, gaps and late availability;
    - other intervals and timestamp boundaries;
    - extreme stored numbers.
  - No overflow occurs within the stored numeric bounds.
  - A2's states over 6,575 synthetic settlements and 2,192 decisions took
    147.6 seconds.
- **The tests and the notes.**
  - 327 focused tests passed.
  - The changed loader test keeps its assertions.
  - The reviewer's own mutation round killed all 29 behavior-changing
    mutants. One equivalent mutant survived: admitting the row exactly 187
    days before `t_D` cannot change an average the owner uses.
  - The notes are accurate and value-free.
- **The spec's last fixes.**
  - R1's list now names the 22 settlements and the cutoff
    `2020-01-08 00:00`.
  - R2 calls the overlap nominal, and names the partial first averages
    and the millisecond stamps as its exceptions.
  - All 8,183 bytes before §12 are unchanged since `2fa7697`, and the
    spec is unchanged after `be4094f`.
  - The recorded and bound identity is the spec's: sha256 `4e820d79…84fd5`,
    10,180 bytes.
  - The fixes introduce no new inaccuracy.
- **No holdout or prohibited-window exposure,** and no owner question.

A2's code review is closed.

### RBT-104-A2 the run (2026-12-07)

The run follows the owner's earlier rulings:
- for RBT-103's run (2026-12-04): the run store is the private repository's
  worktree at `f36ad14`, and the check of the run reads a value-free
  record staged outside the private repository;
- for A1's run (2026-12-05): the public record of the keep decision
  states `KEPT` or `NOT_KEPT` and the criterion, with no metric value and
  no outcome per venue. The values stay in the private report.

- **Where.** On the owner's PC, with plan id `rbt104_a2_v1`:
  - at the reviewed public commit `5a9e8c9`, with no uncommitted tracked
    change;
  - from the V2 run store, a git worktree of the private repository at
    `f36ad14`.

  No database was connected, and no network was used.
- **The plan:** 18 entries, the core and the core with A2 on three venues
  × three rungs. All 18 were written to the ledger before any run.
- **The four steps** each ran in a fresh process, and each exited 0:

  | Step | Start (UTC) | End (UTC) | Outcome |
  | --- | --- | --- | --- |
  | `run` | 18:31:12 | 18:35:17 | 18 runs, all `COMPLETED`; 56 private files and the plan's public index |
  | `verify` | 18:35:17 | 18:39:21 | reproduced byte for byte (57 files) |
  | `report` | 18:39:21 | 18:39:24 | the private report and its public index |
  | `verify-report` | 18:39:24 | 18:39:26 | reproduced byte for byte |

- **The private files.** The plan's 57 files and the report are committed
  to the private repository's main branch as `7428d25`. All 58 were
  copied there unchanged, which their sha256 digests confirm.
- **The public indexes,** under `backtest_evidence/research_backtest_v2/`:

  | File | sha256 | Bytes |
  | --- | --- | --- |
  | `rbt104_a2_v1_index.json` | `35dcc5396c870495399f3d3618b4e1b7c94e0753279f6ba826dc703c6790d7ab` | 13,496 |
  | `rbt104_a2_v1_report_index.json` | `f241e99371539b042f8ac2baa313cba11015ae336e22b377fea61b0587f27f7f` | 1,091 |

  Both are value-free: digests, sizes, counts and identities. The plan's
  index binds the shared snapshot's manifest, which binds the funding
  rows. The report index binds:
  - the report's sha256
    `0cd4f54422198b6de198b2f7dd57ac699ff3c3b6d880e348136bbdf6cf9451b5`;
  - the planned ledger's sha256
    `ca0753be483a3060c9bf332b636622a1320f6270cb58139c9fee40e52ef98bc7`;
  - A2's spec sha256 `4e820d79…84fd5`;
  - its counts: 18 completed runs, three ledger plans and nine trials.
    `CORE_A2` is the one new trial.
- **A2's keep decision (V8 §9): NOT_KEPT.** The criterion: A2 is kept
  only when, with A2, the Calmar is strictly higher than the baseline's
  on all three venues at `base`, each over A2's comparison span. A tie is
  not kept. The baseline is the frozen core alone. The decision is
  mechanical, from the private report. It is development evidence only.
- **The next add-on's baseline** stays the frozen core alone, since no
  add-on has been kept.
- **The holdout** stays NOT COLLECTED. BTC-019 is untouched.

**Next:** the independent xHigh check of the run, on a value-free record.
Then A3's spec, the ETF-flow haircut (Rulebook v2.0 §14), which the owner
approves before A3's first run.

### RBT-104-A2 check of the run outcome (2026-12-07)

The independent xHigh check of the run (Codex, `gpt-6.1-sol` at xHigh,
session `01a251d0-4a09-7e12-be7d-472a4f0e5cb2`) covered `5a9e8c9..ee535be`
and the value-free record staged outside the private repository. It
**PASSED with no finding**.
- **The code that ran** is the reviewed commit `5a9e8c9`, with no
  uncommitted tracked change, and both indexes name it. The range changes
  only the two indexes, the track and `CURRENT_STATE.md`.
- **The plan.** The reviewer rebuilt A2's plan from the code without data.
  All 18 entries match: ids, purposes, configurations, order and spec
  hashes.
  - `CORE_A2` binds A2's approved spec sha256 and its parameters.
  - Every `CORE` entry's spec hash equals RBT-103's and A1's for the same
    venue and rung.
  - Every entry is `COMPLETED`. The log runs them in the plan's order,
    after the planned ledger was published.
- **The files.** The indexes, the digest listings and the private tree
  agree on the 57 plan files and the report: names, sha256 digests and
  sizes. The private copy equals what the run wrote. The private commit
  adds only those 58 files, and RBT-103's and A1's files keep their
  indexed sizes.
- **The indexes** were rebuilt byte for byte from the code and public
  metadata. The counts follow from the plans: 18 completed runs, three
  ledger plans and nine trials, of which `CORE_A2` is the one new trial.
- **The dataset.** The identity names RBT-003's frozen commit and public
  dataset index. The three venue manifests and the shared manifest, which
  binds the funding rows, match the public index. The reviewer rebuilt the
  whole planned ledger with its recorded digest.
- **Reproduction.** Each step ran in its own process and exited 0;
  `verify` and `verify-report` reproduced byte for byte.
- **The owner's rulings** are recorded as given, and the run follows them.
  The reviewer found no authority gap in applying A1's ruling on the
  public keep word to A2.
- **Value-free.** No metric value and no outcome per venue is public.
  Only `NOT_KEPT` and the criterion are.
- **Point in time.** Synthetic probes confirmed the funding rows' refusal
  before 2020 and at `2026-01-01 00:00`. The last decision uses only 2025
  observations. The RBT-001 guard is unchanged.
- **What the record cannot establish:** the keep word itself, the private
  comparisons and metrics, and the authenticity of the staged statements,
  without the private report.
- **No holdout or prohibited-window exposure,** and no owner question.

**A2's sub-step is closed.** A2 is `NOT_KEPT`, so the baseline for the
next add-on stays the frozen core alone.

**Next:** A3's spec, the ETF-flow haircut (Rulebook v2.0 §14). It is
written, hashed and approved by the owner before A3's first run.

### RBT-104-A3 spec (2026-12-08)

A3's spec is
[`swing_v2_0_addon_a3_etf_outflow_haircut_v1.md`](../strategy/swing_v2_0_addon_a3_etf_outflow_haircut_v1.md),
spec version `A3_ETF_OUTFLOW_HAIRCUT_V1`. As committed, its sha256 is
`194eb1dfeeeb3c83512163b32fc7d176c1e8121ee429c59c3d6492a65f25fe29`
(13,626 bytes). No result of A3 exists.

**The owner's rulings (2026-12-07).** The owner chose the recommended
option on each of four questions. All values were chosen without looking
at the ETF flow values; only the public coverage dates were read.
1. **The form: A1's and A2's form, on the outflow side:**
   - the normalized 5-day ETF flow `ETF_NORM_5D` of the Phase-1 owner
     `five_day_etf_flow`, unchanged: the net flow over 5 US trading days
     divided by the funds' total AUM;
   - its z-score against its own history;
   - `q_A3 = 0.5` when `z ≤ −2`, and 1 otherwise, whatever the flow's
     sign. A high extreme never cuts;
   - no rebalance trigger of its own.

   As for A2, zero spread is judged exactly, and a stale record keeps
   `t_D`, the history's count, and z when it is defined.
2. **The funds:** every fund, with the owner's window unchanged. A window
   missing any fund's row on any day is not defined, and A3 then drops
   out. Rows are never filled.
3. **The history:** the 5-day flows of the 180 days before, with at least
   62 of them, about half of a full window's US trading days.
4. **The staleness bound:** the value is fresh only when its window ends
   on the latest US trading day whose flows are due by the decision, at
   `T + 2 00:00` UTC.

**Readings the spec makes,** all within Rulebook v2.0 §14 and policies V8
§4 and §9:
- **The fund universe** is policy V7 §5's rule for EPIC Y V1. V8 does not
  carry it, so A3 adopts it as its own (owner ruling, 2026-12-08, on the
  spec review's F1). Each window passes the funds launched on or before
  its first day. The
  launch dates are those EPIC Y V1's preregistration documents with their
  sources, checked against each fund's first row. A window before every
  launch has no fund, so it is not defined. The owner is not called with
  an empty fund list, which it would read as every fund.
- **No owner computes a z-score of `ETF_NORM_5D`,** so A3 computes it with
  the population standard deviation, as the Phase-1 owners' z-scores do.
- **The history counts days, not values per day.** It holds one value per
  US trading day in the 180 days before `t_D`, from the defined windows
  only.
- **The drop-out reasons** are A2's, with one more,
  `A3_WINDOW_INCOMPLETE`, for a current window the owner reports
  incomplete. When several apply, the record states the first in the
  spec's table.
- **A row dated on a day that is not a US trading day** is never in a
  window, and never sets the latest date.
- **The baseline** is the frozen core alone, since A1 and A2 were not
  kept.
- **The comparison span** starts per venue, as for A1 and A2, at the
  later of:
  - the first decision at which A3 is defined and fresh;
  - the baseline's trading start.

  The 62 US trading days from 2024-01-18 to 2024-04-16 come first, so the
  span starts on 2024-04-19 at the earliest.
- **The named limitations** rest on the frozen dataset's public coverage
  record, the closure table and RBT-002's source record. No ETF flow value
  was read. That record gives:
  - eleven funds, ten from 2024-01-11 and `BTC` from 2024-07-31;
  - 23 missing fund-days, in 20 gaps;
  - CoinGlass's lack of publication times and revision history.

  From those dates alone, about one decision in five finds the current
  window incomplete.

**Next:**
1. an independent xHigh review of the spec;
2. A3's code and its review;
3. the run on the owner's PC;
4. a check of the run;
5. the keep decision.

The spec's sha256 enters the ledger with A3's configuration before A3's
first run.

### RBT-104-A3 spec review outcome (2026-12-08)

**Result: PASS WITH NON-BLOCKING FINDINGS.** The independent xHigh review
(Codex, `gpt-6.1-sol` at xHigh, session
`01a2548d-f2fe-7272-972f-163362ed4b1c`) covered `de69b24..83aee29`. It
found one P3 finding:
- **F1 (P3): the fund universe's authority is miscited.** The spec, this
  track and `CURRENT_STATE.md` attribute the launch-based fund universe to
  policy V7 §4A, carried by V8 §4. The rule is in V7 §5, which V8 does
  not carry: V8 §4 carries only V7 §4 and §4A. The spec states the rule
  precisely, so the finding affects its authority and its parameter's
  status, not the calculation.

**What passed:**
- **Completeness.** The spec states everything V8 §9 and Rulebook v2.0
  §14 ask for, with the record's fields, the reasons' order and the stale
  record.
- **Exactness.** Every statement about `five_day_etf_flow` is true of the
  code. A3 can call it unchanged for each day of the history and for the
  current value, with `as_of = D`, explicit funds and the closures.
  - An empty fund list means every fund to the owner, so a window before
    every launch must bypass the call, as the spec says.
  - The owner takes each fund's latest non-null AUM at or before the
    window's end. It can come from a row before the window, or from a row
    dated on a closed day.
  - No Phase-1 owner computes a z-score of `ETF_NORM_5D`.
- **Determinacy.**
  - `z = −2` cuts. A row due exactly at the decision counts.
  - The exact zero-spread check must compare the exact ratios of the raw
    flow sums to the raw AUM sums, not the owner's rounded values.
  - The reasons apply in the table's order.
  - The Calmar over the span comes from each run's continuous NAV, as
    for RBT-103, A1 and A2.
  - The baseline's spec hashes stay RBT-103's, and A3 adds one trial,
    the tenth.
- **Point in time.** The reader and the builder bound the ETF rows to the
  development window, and a row is available at `T + 2 00:00` or the
  source's later time. The last decision's latest due date is 2025-12-30,
  so the closure table's 2026 dates cannot matter.
- **No tuning.** No A3 code, test, result, index or ledger entry exists.
- **Facts.** The spec's counts and dates hold against the public index and
  the closure table. Gaps affect about 20% of the decisions from the first
  window on. The public record cannot establish AUM completeness, the
  first actual z, actual publication times, or the absence of rows on
  closed days.
- **Implementability.** A3 fits the existing V2 modules. The runner must
  carry the shared snapshot's ETF rows and closures, and the run's
  identity binds the shared manifest, which binds both. Both code guards
  pass. A timing probe made 500 owner calls in 3.4 seconds, so the
  history's calls are feasible.
- **The record.** The rulings are recorded consistently, and the record
  is value-free.
- **No holdout or prohibited-window exposure.**

**Owner questions.**
- **The fund universe.** Since V8 does not carry V7 §5, the launch-based
  universe is A3's own choice, not an inherited rule. The owner's
  default, with no fund list, counts every fund with a row dated on or
  before the window's end.
- **Closed-day rows' AUM.** If the spec meant to keep a row dated on a
  closed day from supplying a fund's AUM, that would differ from the
  unchanged owner and need a ruling.

Any change to the spec needs the owner's approval before A3's first run
(the spec's header). **Next:** the owner's ruling.

### RBT-104-A3 owner ruling on the spec review (2026-12-08)

The owner chose the recommended option on each of three questions:
1. **The fund universe: keep the launch rule.** Each window counts the
   funds launched on or before its first day. It is policy V7 §5's rule
   for EPIC Y V1, which V8 does not carry, so A3 adopts it as its own,
   owner-fixed. The fix corrects the citations in the spec, this track
   and `CURRENT_STATE.md`. Results are as the spec defines them.
2. **A closed-day row's AUM: the owner's choice, stated.** The owner stays
   unchanged. One sentence is added: a row dated on a closed day can
   still supply its fund's latest AUM, as the owner selects it.
3. **Fix, then re-review.** A Codex re-review checks the fixed spec before
   any A3 code, as after A2's first spec review.

### RBT-104-A3 spec review fixes (2026-12-08)

The fixes follow the owner's ruling. Each is its own commit:
- **F1** (`c8631bd`): the launch-based fund universe is cited as policy
  V7 §5's rule for EPIC Y V1, which V8 does not carry and A3 adopts as
  its own.
  - In the spec: the authority list, §3, and the parameter, now
    `OWNER_FIXED` (2026-12-08) instead of `INHERITED`.
  - In this track's "RBT-104-A3 spec" and in `CURRENT_STATE.md`: the
    citation.
- **A closed-day row's AUM** (`caf89b7`): spec §4 says that such a row,
  though never in a window, can still supply its fund's AUM. It states
  how the owner picks that AUM: the latest revision available at `D` for
  each fund and date, then the latest date at or before the window's end
  that gives one.

No rule, value, input, drop-out or comparison changed, and no ETF flow
value was read. The spec's sha256 is now
`8c101f242801ee5ae86a0311a3134cd81aca144d0a6a0591e3b62fd5b36f5fda`
(14,111 bytes). That version enters the ledger with A3's configuration,
unless the re-review leads to another fix.

**Next:** the independent xHigh re-review of the spec.

### RBT-104-A3 spec re-review outcome (2026-12-08)

The independent xHigh re-review (Codex, `gpt-6.1-sol` at xHigh, session
`01a25507-2651-73f3-93d7-d74b1d7f34ed`) covered `83aee29..17f93b6`. It
**PASSED with no finding**:
- **F1 is fixed as the owner ruled.** The spec, this track's reading and
  `CURRENT_STATE.md` cite the launch-based universe as policy V7 §5's
  rule for EPIC Y V1, which V8 does not carry and A3 adopts as its own.
  The parameter is `OWNER_FIXED` (2026-12-08). No active passage still
  presents the universe as inherited.
- **The closed-day AUM sentence is true of the unchanged owner.** Twelve
  groups of synthetic probes confirmed it:
  - the owner keeps, per fund and date, the revision with the greatest
    availability, then revision and provider;
  - it takes each fund's AUM from the latest date at or before the
    window's end whose kept revision gives one, a closed day or a day
    before the window included;
  - it never takes an AUM from a discarded revision.

  The sentence states the owner's behaviour and changes no rule.
- **The new hash.** The spec at `17f93b6` has the recorded sha256 and
  size. Every byte outside the four permitted places is unchanged since
  `83aee29`: the authority list, §3's universe item, §4's new sentence
  and §11's universe row.
- **No contradiction,** and the first review's other conclusions hold.
- **The record** is accurate and value-free. No A3 code, test, result,
  ledger entry or index exists.
- **No holdout or prohibited-window exposure,** and no owner question.

**The spec is final:** sha256
`8c101f242801ee5ae86a0311a3134cd81aca144d0a6a0591e3b62fd5b36f5fda`
(14,111 bytes). **Next:** A3's code and its independent review.

### RBT-104-A3 Implementation Notes (the code, before the run)

**What was built (2026-12-08, `7d2e02b`).** A3 is added to EPIC Y V2's
existing modules, as additive code, as A1 and A2 were. No new production
module was made, so RBT-007's frozen-code guard and RBT-007A's
loaded-owner check stay unchanged. No owner, frozen EPIC Y V1 module,
configuration, `data/` or `research_artifacts/` file changed.

| Module | Adds |
| --- | --- |
| `trend_core.py` | `A3`, in `ADDONS` after `A2`. The module still reads only the venue's bars. |
| `trend_engine.py` | A3's owner: `a3_parameters`, `A3State`, `a3_states` and `a3_state`, and A3 in `ADDON_STATES`. It imports, unchanged, the flow owner's `five_day_etf_flow` and four of its helpers: its row selection, its AUM selection, its window calendar and its z-score. |
| `trend_runner.py` | `A3_CONFIGURATION` (`CORE_A3`, purpose `ADDON_A3`), whose spec binds the spec file's sha256 `8c101f24…5fda` and A3's parameters; `a3_plan`; the plan kind `A3`; `uses_etf_flows`; the shared snapshot's ETF rows and the closures its manifest records, and the ETF input's digest, in `FrozenVenueBars`; `etf_fund_launches` and `etf_market_holidays`; `a3_report`; `run --plan-kind A3`. |

**No result changes.**
- **Parity.** Under `d1288b7`, the code before A3, and under this code,
  these are byte-identical, 536 digests in all:
  - the development plan on the eight synthetic datasets of RBT-103's
    parity check;
  - A1's and A2's synthetic plans from their tests, with their reports and
    report indexes;
  - the planned ledgers of the real development, A1 and A2 plans.
- **The spec hashes.** Every A1 and A2 plan entry's spec hash equals its
  committed public index's. A test checks both, beside A1's and A2's own.
- **A2's identity.** A plan reading the funding binds the shared
  snapshot's manifest exactly as before, and its refusal without one is
  unchanged.

**A3's owner (spec §3-§6).**
1. **What it reads.** Only `EtfFlow` rows, a map from each fund to its
   first US trading date, and the closures as dates. It refuses anything
   else, and any row of a fund without a launch date.
2. **Ordering.** (Updated by the code review's F1 fix.) The owner is
   given the rows in the order A3 was given them. It sums the funds'
   AUMs in the order it first meets them, and in the core's context that
   order can change the sum's last digit, so only the given order yields
   the owner's own value over the series. A copy sorted by observation
   date serves only to find `t_D` and each day's availability.
3. **The due date and `t_D`.**
   - `T*_D` is the latest US trading day on or before `D`'s date less two
     days: `00:00` UTC on `T + 2` is then at or before `D`. A US trading
     day is a weekday not in the closures, as the owner counts them.
   - `t_D` is the latest US trading day on or before `T*_D` with a row
     available at `D`. A row dated on a closed day never sets it.
   - With no such row, A3 is `A3_INPUT_MISSING`.
   - The value is fresh only when `t_D = T*_D`. Otherwise A3 is
     `A3_INPUT_STALE`, and its record keeps `t_D`, the history's count
     and z when spec §5 defines it.
4. **A day's value.** For a US trading day `T`, the window is the owner's
   own calendar of the 5 trading days ending at `T`.
   - The funds are those launched on or before the window's first day.
     With none, the value is undefined and the owner is not called: it
     would read an empty list as every fund.
   - Otherwise `five_day_etf_flow` is called unchanged with `as_of = D`,
     `end_date = T`, those funds and the closures, on the rows dated up to
     `T`, in the order given. The owner skips every later row itself, so
     the call is exactly one on the whole series.
   - The value is the owner's `normalized_flow` when it reports the window
     complete, and undefined otherwise.
5. **The history and z.**
   - `H` holds the defined values of the US trading days `T` with
     `t_D − 180 days ≤ T < t_D`, in date order.
   - With the current value undefined, A3 is `A3_WINDOW_INCOMPLETE`; with
     fewer than 62 values, `A3_INSUFFICIENT_HISTORY`.
   - **The exact check.** Each value in `H` also carries its exact
     rational ratio: the window's flow sum over its AUM sum, from the rows
     the owner itself keeps, through its own row and AUM selection, so
     nothing rounds. If every ratio is equal, `sd(H) = 0`, and A3 is
     `A3_ZERO_VARIANCE`.
   - **z** is the flow owner's own population z-score, `_latest_zscore`,
     over `H` in date order and the current value. When its computed
     spread is zero, it gives none, and A3 is `A3_ZERO_VARIANCE` too.
   - Otherwise `z ≤ −2`, compared as a Decimal, gives `q = 0.5`.
   - The reasons apply in the spec's order.
6. **Context and reuse.**
   - Everything runs in the core's numeric context.
   - One evaluation per plan serves every venue and rung, since the ETF
     rows are shared.
   - A day's value and ratio are reused across decisions only when every
     row dated up to that day is available at the decision.

**The plan (`run --plan-kind A3`).**
- **Its runs.** 18 runs: on each venue and rung, the baseline `CORE`,
  then `CORE_A3`. Both run over the whole data window.
- **Its inputs.**
  - The shared snapshot's ETF rows.
  - The closures the snapshot's manifest records.
  - Each fund's launch date, from `preregistration.etf_fund_launches`,
    unchanged. It checks each documented first trading date against the
    fund's first row, with the frozen ETF input's digest as its evidence.
- **Its planned ledger** binds the shared snapshot's manifest digest, which
  binds the ETF rows and the closures. The launch dates are code, bound by
  the code commit.
- **The spec check.** `run` and `verify` refuse unless the spec file in
  the public repository is the approved bytes.

**The report** is `a3_report.json`, private, with
`<plan id>_report_index.json`, public and value-free, in A1's and A2's
form. Its baseline text records that A1 and A2 were not kept.

**Readings the spec leaves to the implementation.** None changes a result
of the core, A1 or A2.
1. **The baseline is rerun in A3's plan.** Its 9 `CORE` runs have the
   core's spec hash, so they add no trial. `CORE_A3` is one new trial: the
   ledger then holds RBT-103's seven, `CORE_A1`, `CORE_A2` and `CORE_A3`,
   ten in all.
2. **The order of H.** z's last digits depend on the order of its sums, so
   `H` is summed in date order, oldest first, as the flow owner's z-score
   takes a series.
3. **The record field** is `a3`. Its `t_D` is `observation_date`, a date.
4. **The z-score helper and the row and AUM selection** are the flow
   owner's private helpers, imported unchanged, as `replay_inputs.py`
   already imports its row selection.

**Tests.** 34 new tests in `test_research_backtest_trend_addon_a3.py`: 33
with the code and one with the code review's F1 fix. All are synthetic;
the F1 test also uses the documented fund launches and the closure table.
They cover:
- the rule at exactly `z = −2` and just above, a net inflow halved, and a
  high extreme that never cuts;
- the minimum history at 61 and 62 values;
- the due date: a row due exactly at the decision, the next day's due
  date, a closed day, a source time after `T + 2`, and the stale record;
- a window incomplete for a missing fund-day, a missing `t_D` row of one
  fund or a missing AUM, and an earlier AUM the owner takes;
- a closed-day row, on a weekend or a closed weekday: never `t_D`, no flow
  in a window, its AUM taken;
- the launch-based fund universe, the owner's default universe for
  contrast, and no owner call for a window before every launch;
- the history's gaps and its bound at `t_D − 180 days`;
- drop-out for an exactly constant history the owner's formula gives a z,
  and for a computed spread of zero where the exact ratios differ;
- the exact check's ratios: values equal as Decimals but not exactly, a
  revision published after `D`, and each window's AUM at its end;
- point in time: later rows and a later revision;
- reuse only where every row up to a day is read, in any order;
- parity with a hand-built reading through the owner over a whole
  irregular series, with every reason but zero variance;
- the owner's AUM sum over the rows in their given order: the eleven
  documented funds through the frozen codec and replay, with a fund
  launched later and unequal AUMs, each value, z and the multiplier
  against the owner over the whole series, and the same rows reversed
  (review F1);
- the input surface, the numeric context, and the parameters and spec
  file;
- the engine's use of A3's states, and its refusals;
- A1's and A2's plans and spec hashes unchanged;
- A3's plan, the spec check, the dataset identity, the launches through
  the preregistration and the closures;
- an A3 plan run on synthetic data, and the ledger's structural checks;
- the comparison span and the keep decision's cases;
- the report and its value-free index;
- each report taking only its own kind of plan;
- the command line: `run`, `verify`, `report` and `verify-report`,
  including a run refused without the approved spec.

The plan-level tests use synthetic funds with synthetic launch dates in
2020, where the synthetic bars are, so they replace `etf_fund_launches`.
One test checks it against the documented dates.

One existing test's fake dataset gained the shared snapshot's ETF rows and
manifest, and the stored ETF input's digest, which the real loader always
has. Its assertions are kept, and three are added.

**Mutation testing.** 41 mutants of A3's code across the three modules.
They cover:
- the threshold, the haircut, the minimum and the due days;
- the due date's calendar, the staleness test, `t_D`'s availability and
  trading-day checks;
- the history's bounds, the exact check, the z-score's window, the zero
  spread, the stale record and the reasons' order;
- reuse, the fund universe, the empty universe, and the exact check's
  revisions, AUM and window;
- the trading-day calendar, the numeric context, the input surface, the
  launch check and the state's type;
- the add-on list, the spec binding, `uses_etf_flows`, the dataset
  identity, the plan's closures, the loader's three new fields, the
  launch dates, the baseline text, the plan kind and the report.

A3's tests, A2's snapshot-binding test and the runner's loader test kill
all 41, and the unmutated control passes. Four survived the first round:
`t_D`'s trading-day check, and three in the exact check, its use of the
exact ratios, its revisions and its AUM. One test was extended and one
added to kill them.

**Validation (2026-12-08).**
- **The trend test modules** hold 285 tests, 33 of them A3's. All pass.
- **RBT-007's frozen-code guard and RBT-007A's loaded-owner check** pass.
- **The full suite** at `487aa9e`, the commit of these notes: 9,529
  passed, 3 skipped, 1 xfailed and 0 failed in 6,617.45s. That is the
  9,496 of A2's suite plus the 33 new tests. RBT-007's frozen-code guard
  and RBT-007A's loaded-owner check pass in it.
- **Time.** On synthetic data of the real shape, 11 funds over 2024 and
  2025, A3's states at all 2,192 decision instants take about 3 seconds.
- `compileall` and `git diff --check` pass.
- **Nothing ran on real data.** No database was connected, no real ETF
  flow value was read, and the holdout stays NOT COLLECTED.

**How the run goes (after the code review).**
- **Where.** On the owner's PC, at the reviewed commit, with no
  uncommitted tracked change.
- **The store.** The V2 run store `~/backtest_evidence_v2_runs`, at
  `f36ad14`. It holds RBT-103's, A1's and A2's plans.
- **The steps:**
  1. `run --plan-kind A3 --ticket RBT-104 --plan-id rbt104_a3_v1`;
  2. `verify`;
  3. `report`;
  4. `verify-report`.

  Then the plan and report are copied to the private repository's main
  branch.

### RBT-104-A3 code review outcome (2026-12-08)

The independent xHigh review of A3's code (Codex, `gpt-6.1-sol` at xHigh,
session `01a25591-962b-7470-a14d-9f4f63e7051c`) covered `d1288b7..889cc71`:
**FAIL**, with one P2 finding. Nothing ran on real data. No real ETF flow
value, private store or sealed sample was read.

- **F1 (P2, confirmed): sorting the rows by date changes the owner's AUM
  sum.**
  - A3 sorts the rows it is given by observation date and calls the
    owner on that sorted sequence.
  - The owner keeps the latest revision of each fund and date in a map
    whose order is the order in which it first meets each fund and date.
    Its AUM map keeps that order, and the window's total AUM is summed in
    it.
  - Decimal addition in the core's 28-digit context is not associative,
    so a different order can change the total's last digit. The frozen
    dataset gives the rows in fund and date order. Sorting them by date
    moves a fund launched later to the end of the sum.
  - **The failure.** A synthetic series the frozen dataset's codec,
    replay and launch check accept: the eleven funds with their
    documented launches, the frozen closures, and AUMs and flows within
    the stored numbers' limits. At one decision the owner, called on the
    rows as given, gives a z just above −2, so `q = 1`. A3 gives a z
    just below −2, so `q = 0.5`. Spec §4 and §5 define the value as the
    unchanged owner's.
  - **The correction the reviewer asks for.** Call the owner on the rows
    in the order they are given, keeping any sorted structure for
    searching only. Add a regression with at least three funds, a later
    launch and unequal AUMs, checking the values, z and the multiplier
    against the owner called on the whole series. Correct the
    Implementation Notes' account of parity.
  - The existing parity test has two funds and ordinary AUMs, so it does
    not expose the summation order.

**What passed.**
- **The rest of the spec.** These match:
  - availability and the latest visible revision;
  - the calendar;
  - the launch-based funds, with no owner call before any launch;
  - `T*_D`, `t_D` and freshness, through weekends, closures, late source
    times and closed-day rows;
  - completeness and the owner's AUM selection;
  - the history's bounds and order;
  - the minimum, the exact and computed zero spread;
  - the reasons' order, the stale record, and the haircut on the low
    tail only;
  - no rebalance trigger, and `t_D` as a date.

  Whole-series comparisons at 55 instants, in forward, reverse and
  shuffled order, agreed, with late rows, revisions, ties, null AUM
  revisions and duplicates. The reuse of a day's value is sound for the
  sequence A3 gives the owner.
- **The core, A1 and A2 are unchanged.**
  - 733 synthetic output files are byte-identical under `d1288b7` and
    `889cc71`: eight development shapes, a 54-entry development plan, and
    A1's and A2's 18-entry plans, with their reports and indexes.
  - All 90 committed plan-entry spec hashes match.
  - The three stored plans' planned ledgers rebuild to their indexed
    digests and sizes.
  - A2's dataset identity is unchanged.
- **Point in time and the holdout.**
  - ETF observations before 2020 or from `2026-01-01` are refused
    upstream.
  - Availability is the `T + 2` floor or a later source time, and a
    revision stays hidden until it is available.
  - The last decision's latest due date is 2025-12-30.
  - The closures' 2026 dates change none of the 2,192 synthetic states.
  - The RBT-001 guard is unchanged.
- **The plan, the ledger and recovery.**
  - The plan binds the spec's digest and the checked manifest, which
    binds the ETF rows and the closures. The launch dates are bound by
    the code commit.
  - `run` and `verify` check the spec.
  - Kinds come from the planned ledger.
  - Recovery and the structural checks are no weaker.
  - The trial count is ten.
- **The report and the keep criterion** follow V8 §9. The report
  reproduced in three fresh processes, and the index is value-free.
- **Robustness and the tests.**
  - On 5,285 synthetic rows of eleven funds, the 2,192 states take
    3.43 seconds.
  - 485 focused tests passed.
  - An independent mutation round killed 24 of 24 mutants.
  - The changed loader test is extended, not weakened.

The report is kept at `/tmp/codex-rbt104/a3_code_review1_report.md`.

### RBT-104-A3 owner ruling on the code review (2026-12-08)

- **F1: the owner is given the rows in their supplied order.** For each
  day `T`, A3 calls the unchanged owner on the rows dated up to `T`, in
  the order A3 was given them. The owner itself skips every later row,
  so its maps, and its AUM sum, are exactly those of a call on the whole
  series. A date-sorted copy is kept only to find those rows and their
  availability.
- **A regression** with the eleven documented funds, a fund launched
  later and unequal AUMs checks the values, z and the multiplier against
  the owner called on the whole series.
- The Implementation Notes' account of parity is corrected. The full
  suite runs, then the independent re-review.

### RBT-104-A3 code review fixes (2026-12-08)

The fix follows the owner's ruling, in one commit. Only A3's state code
and its tests change. No owner, spec, frozen module, configuration,
`data/` or `research_artifacts/` file changed. No core, A1 or A2 run
calls the changed code.

- **F1 (`3a394b5`): the owner is given the rows in their supplied
  order.**
  - For each day `T`, A3 calls the owner on the rows dated up to `T`, in
    the order A3 was given them. The owner skips every later row before
    it keeps any, so its maps, and the order of its AUM sum, are exactly
    those of a call on the whole series.
  - The date-sorted copy remains for searching only: `t_D`, and whether
    every row up to a day is available, for the reuse of its value.
  - **The regression.** A new test builds the eleven documented funds,
    each from its documented launch, on every US trading day of the
    closure table to 2024-10-30, and reads them back through the frozen
    dataset's codec and replay, which give them in fund and date order.
    The preregistration's launch check accepts them. One fund holds
    nearly all the AUM and two a sliver below the context's last digit,
    so the AUM sum rounds in its last digit by an amount that depends on
    where `BTC`, launched last, enters it. The test checks:
    - that the order matters: some day's value differs over the rows
      sorted by date;
    - each value in `H` and at `t_D` against the owner over the whole
      series as given;
    - z and the multiplier: over the rows as given, z is just above −2,
      so `q = 1`; over the same rows sorted by date or reversed, z is at
      or below −2;
    - that A3 given the rows reversed is the owner over that order, with
      `q = 0.5`.

    Run against the reviewed code, `889cc71`, the test fails at
    2024-08-06, the first window with `BTC`.
  - The existing whole-series parity test has two funds: a sum of two
    AUMs rounds once, the same in either order, so it could not see F1.
    It is unchanged and passes.
  - The Implementation Notes' ordering item, the owner call's item and
    the test account are corrected above.

**Mutation testing of the fix.** The 41 earlier mutants apply unchanged,
and 5 cover the fix:
- the owner given the date-sorted rows, as before the fix;
- the given order replaced by date order, or reversed;
- the window's last day left out;
- the owner given every row.

The unmutated control passes, and all 45 behavior-changing mutants are
killed. The last mutant survives, as expected: the owner skips the later
rows itself, so giving it every row is equivalent. In the first attempt the harness's copy
lacked the closure table, so the control failed; that attempt is
discarded.

**Validation of the fix (2026-12-08).**
- **The trend test modules** hold 286 tests, 34 of them A3's. All pass.
- **RBT-007's frozen-code guard and RBT-007A's loaded-owner check** pass.
- **Parity.** The 536 digests of the core's, A1's and A2's synthetic
  plans, reports and indexes are byte-identical to those under
  `d1288b7`.
- **Time.** On synthetic data of the real shape, A3's states at all
  2,192 decision instants take about 3 seconds, as before.
- `compileall` and `git diff --check` pass.
- **The full suite** at `b217039`, the commit of this record: 9,530
  passed, 3 skipped, 1 xfailed and 0 failed in 6,577.98s. That is the
  9,529 of the first suite plus the new test. The xfail is the frozen
  owner's known P2 defect, as before.
- **Nothing ran on real data.** No database was connected, no real ETF
  flow value was read, and the holdout stays NOT COLLECTED.

### RBT-104-A3 code re-review outcome (2026-12-08)

The independent xHigh re-review of A3's code (Codex, `gpt-6.1-sol` at
xHigh, session `01a25699-d6aa-7343-8b9c-439ccf7bddfb`) covered
`889cc71..f2e70f3`: **PASSED WITH NON-BLOCKING FINDINGS**. F1 is fixed as
the owner ruled, and no code defect was found. Nothing ran on real data.

- **One P3 (confirmed): a stale handoff sentence.** `CURRENT_STATE.md`'s
  entry for the code review still said the owner's ruling was next,
  though the ruling and the fix were recorded. Fixed in `3ab1734`. It
  needs no test.

**What passed.**
- **F1.** Each owner call gets exactly the rows dated up to its day, in
  the order given. 3,864 owner calls matched the owner on the whole
  series. The calls covered shuffled rows, several revisions, provider
  ties, exact conflicting ties, null AUM revisions, closed-day AUM and
  late publication. The date-sorted copy serves only searching. The
  first review's regression and the new test pass, and the new test
  fails at `889cc71` at 2024-08-06, as recorded.
- **The reuse** of a day's value is exact in any order of rows or
  decisions. Batch and single states agree.
- **No other change.**
  - 8,768 synthetic A3 states over four row orders match `889cc71`.
  - Against `d1288b7`, 733 synthetic output files match byte for byte.
  - All 90 committed plan-entry spec hashes match.
  - The three stored plans' planned ledgers rebuild to their indexed
    digests.
  - The plan, the ledger, recovery, the report and the keep criterion
    hold.
- **Point in time.** The last decision's latest due ETF date stays
  2025-12-30. The 2026 closures change no state.
- **Speed.** On 5,285 synthetic rows of the real shape, the 2,192 states
  take 3.2 to 3.7 seconds, whatever the rows' order.
- **The mutation round.** An independent round killed all 28
  behavior-changing mutants. The one survivor, the owner given every
  row, is equivalent: the owner drops later rows before it keeps any.
- **The notes** are accurate and value-free.

The report is kept at `/tmp/codex-rbt104/a3_code_rereview1_report.md`.
A3's code review is closed.

### RBT-104-A3 the run (2026-12-08)

The run follows the owner's earlier rulings:
- for RBT-103's run (2026-12-04): the run store is the private repository's
  worktree at `f36ad14`, and the check of the run reads a value-free
  record staged outside the private repository;
- for A1's run (2026-12-05): the public record of the keep decision
  states `KEPT` or `NOT_KEPT` and the criterion, with no metric value and
  no outcome per venue. The values stay in the private report.

- **Where.** On the owner's PC, with plan id `rbt104_a3_v1`:
  - at the reviewed public commit `f2e70f3`, with no uncommitted tracked
    change;
  - from the V2 run store, a git worktree of the private repository at
    `f36ad14`.

  No database was connected, and no network was used.
- **The plan:** 18 entries, the core and the core with A3 on three venues
  × three rungs. All 18 were written to the ledger before any run.
- **The four steps** each ran in a fresh process, and each exited 0:

  | Step | Start (UTC) | End (UTC) | Outcome |
  | --- | --- | --- | --- |
  | `run` | 17:12:44 | 17:14:25 | 18 runs, all `COMPLETED`; 56 private files and the plan's public index |
  | `verify` | 17:14:25 | 17:16:04 | reproduced byte for byte (57 files) |
  | `report` | 17:16:04 | 17:16:08 | the private report and its public index |
  | `verify-report` | 17:16:08 | 17:16:11 | reproduced byte for byte |

- **The private files.** The plan's 57 files and the report are committed
  to the private repository's main branch as `4b62b09`. All 58 were
  copied there unchanged, which their sha256 digests confirm.
- **The public indexes,** under `backtest_evidence/research_backtest_v2/`:

  | File | sha256 | Bytes |
  | --- | --- | --- |
  | `rbt104_a3_v1_index.json` | `ac7e84cf40242e6a21c97a8d7bfb3ebe400e99bee0d874a34e922434fde8b42b` | 13,496 |
  | `rbt104_a3_v1_report_index.json` | `07b8366489967b041c3d779aef1e37c85132189a9859bc9128dbea8e95ecea31` | 1,092 |

  Both are value-free: digests, sizes, counts and identities. The plan's
  index binds the shared snapshot's manifest, which binds the ETF rows
  and the closures. The report index binds:
  - the report's sha256
    `11eb1aef247e983d96fef95426fb5a898b84c09469988f8d4429b3e7f676ca6d`;
  - the planned ledger's sha256
    `c1c95057caf21e4c9e3a904510fee99a9433e6c2b54bef27b2d01c7d4071a417`;
  - A3's spec sha256 `8c101f24…5fda`;
  - its counts: 18 completed runs, four ledger plans and ten trials.
    `CORE_A3` is the one new trial.
- **A3's keep decision (V8 §9): NOT_KEPT.** The criterion: A3 is kept
  only when, with A3, the Calmar is strictly higher than the baseline's
  on all three venues at `base`, each over A3's comparison span. A tie is
  not kept. The baseline is the frozen core alone. The decision is
  mechanical, from the private report. It is development evidence only.
- **The next add-on's baseline** stays the frozen core alone, since no
  add-on has been kept.
- **The holdout** stays NOT COLLECTED. BTC-019 is untouched.

**Next:** the independent xHigh check of the run, on a value-free record.
Then A4's spec, the distant emergency stop with its re-entry rule
(Rulebook v2.0 §14), which the owner approves before A4's first run.

### RBT-104-A3 check of the run outcome (2026-12-08)

The independent xHigh check of the run (Codex, `gpt-6.1-sol` at xHigh,
session `01a256aa-7430-7b91-bbac-6a4cbd28f0f6`) covered `f2e70f3..6b67f28`
and the value-free record staged outside the private repository. It
**PASSED with no finding**.
- **The code that ran** is the reviewed commit `f2e70f3`, with no
  uncommitted tracked change, and both indexes name it. The range changes
  only the two indexes, the track and `CURRENT_STATE.md`. The P3 fix,
  `3ab1734`, changes no executable behavior.
- **The plan.** The reviewer rebuilt A3's plan from the code without data.
  All 18 entries match: ids, purposes, configurations, order and spec
  hashes.
  - `CORE_A3` binds A3's approved spec sha256 and its parameters.
  - Every `CORE` entry's spec hash equals RBT-103's, A1's and A2's for
    the same venue and rung.
  - Every entry is `COMPLETED`. The log runs them in the plan's order,
    after the planned ledger was published.
- **The files.** The indexes, the digest listings and the private tree
  agree on the 57 plan files and the report: names, sha256 digests and
  sizes. The private copy equals what the run wrote. The private commit
  adds only those 58 files, and the 282 earlier files keep their blobs
  and sizes.
- **The indexes** were rebuilt byte for byte from the code and public
  metadata. The counts follow from the plans: 18 completed runs, four
  ledger plans and ten trials, of which `CORE_A3` is the one new trial.
- **The dataset.** The identity names RBT-003's frozen commit and public
  dataset index. The three venue manifests and the shared manifest, which
  binds the ETF rows and the closures, match the public index. The
  launches come from the unchanged preregistration code. The reviewer
  rebuilt the whole planned ledger with its recorded digest.
- **Reproduction.** Each step ran in its own process and exited 0;
  `verify` and `verify-report` reproduced byte for byte.
- **The owner's rulings** are recorded as given, and the run follows them.
  The reviewer found no authority gap in applying A1's ruling on the
  public keep word to A3.
- **Value-free.** No metric value and no outcome per venue is public.
  Only `NOT_KEPT` and the criterion are.
- **Point in time.** Synthetic probes confirmed the refusal of
  observations before 2020 and from `2026-01-01 00:00`, the `T + 2`
  floor and late revisions. The last decision's latest due ETF date is
  2025-12-30, and the 2026 closures change no state. The RBT-001 guard is
  unchanged.
- **What the record cannot establish:** the keep word itself, the private
  comparisons and metrics, and the authenticity of the staged statements,
  without the private report.
- **No holdout or prohibited-window exposure,** and no owner question.

The report is kept at `/tmp/codex-rbt104/a3_runcheck1_report.md`.

**A3's sub-step is closed.** A3 is `NOT_KEPT`, so the baseline for the
next add-on stays the frozen core alone.

**Next:** A4's spec, the distant emergency stop with its re-entry rule
(Rulebook v2.0 §14). Its form and values are approved by the owner, and
it is written and hashed, before A4's first run.

### RBT-104-A4 spec (2026-12-08)

A4's spec is
[`swing_v2_0_addon_a4_distant_emergency_stop_v1.md`](../strategy/swing_v2_0_addon_a4_distant_emergency_stop_v1.md),
spec version `A4_DISTANT_EMERGENCY_STOP_V1`. As committed, its sha256 is
`70369a130928bb50adf3efb5b884d7a876f9cf90d4231cf73839d3ca81cb5a03`
(10,895 bytes). No result of A4 exists.

**The owner's rulings (2026-12-08).** The owner chose the recommended
option on each of four questions. The values were chosen without looking
at the price series' falls or at any result; one generic question on how
distant stops are usually set was put to an outside research tool, with
no project value in it.
1. **The distance:** the stop fires when the close is 25% or more below
   the peak, the highest daily close since the trend signal last turned
   on. It depends on price alone, so it is the same whatever the fills or
   costs.
2. **The check:** on the daily close at the core's decisions only, as
   everything in the core and its NAV stop; never within a day.
3. **The re-entry:** at the next decision at which any sub-rule changes
   from `OUT` to `IN`, a fresh breakout. The peak restarts from that
   close.
4. **No rebalance trigger of its own.** The core's trigger 3 sells the
   whole holding at a stop, and a re-entry is trigger 1 already.

**Readings the spec makes,** all within Rulebook v2.0 §14 and policy V8
§9:
- **The form.** While stopped, `q_A4 = 0`, so the target is 0; otherwise
  `q_A4 = 1`. A4 can only lower the target.
- **The input** is the core's own at the decision, on the run's venue: the
  latest complete daily close, the sub-rules' states and changes, and the
  signal. A4 reads no fill, holding, cost or NAV, so its state is a
  function of the venue's daily closes alone, the same on every rung.
- **The states** are `NO_SIGNAL`, `ACTIVE` and `STOPPED`. An episode, and
  its peak, begins where the signal turns on, at the trading start when
  the signal is already on there, and at a re-entry. The peak includes
  the episode's first close and the current one.
- **The boundary.** A close at exactly 75% of the peak stops, as A1 to
  A3's thresholds include their boundary.
- **The order of the steps** at a decision: a stopped A4 lifts only on a
  breakout; otherwise a zero signal is `NO_SIGNAL`; otherwise the peak
  updates and the stop is checked. A new episode cannot stop at its first
  decision.
- **No drop-out and no staleness bound.** A decision exists only with a
  complete daily bar, so A4's input is never missing or stale. Its record
  carries no drop-out reason.
- **The evaluation** starts at the core's trading start, as A1 to A3's
  does, and is skipped with the core's decision on an incomplete day,
  keeping A4's state.
- **The baseline** is the frozen core alone, since A1 to A3 were not
  kept.
- **The comparison span** starts at the baseline's trading start on each
  venue, since the venue's closes, A4's input, exist from the data
  window's start. It covers the baseline's whole trading span.

**Next:**
1. an independent xHigh review of the spec;
2. A4's code and its review;
3. the run on the owner's PC;
4. a check of the run;
5. the keep decision.

The spec's sha256 enters the ledger with A4's configuration before A4's
first run. `CORE_A4` would be the eleventh trial.

### RBT-104-A4 spec review outcome (2026-12-08)

**Result: PASS WITH NON-BLOCKING FINDINGS.** The independent xHigh review
(Codex, `gpt-6.1-sol` at xHigh, session
`01a256d7-921d-7453-a9b4-d757f991f8cf`) covered `7440a18..3a6bd1c`. It
found one P3 finding:
- **F1 (P3): the peak while stopped is not fixed.** The peak's definition
  takes the highest close up to the current decision, but the order of
  the steps updates `P` only while A4 is not stopped. One implementer
  could freeze `P` at the stop and another keep raising it. When A4 stops
  and the close then passes the old peak while every sub-rule stays `IN`,
  the two readings give different `STOPPED` records. The multipliers, the
  orders and the Calmar are the same either way: A4 stays stopped, and a
  re-entry restarts the peak.

**Two wordings the report reads precisely,** not as findings:
- **The sale's fill.** A sale fills at the open of the first hourly bar
  that starts at or after the decision instant, normally the bar starting
  at it (Rulebook v2.0 §10). The spec's "the next hourly open after the
  decision" means that bar, with no extra hour.
- **The re-entry's order.** A re-entry is always trigger 1, so no own
  trigger is needed. The order is still subject to the inherited rules:
  `Δ = 0` gives no order, the NAV stop keeps the target at 0, and an
  order can lapse or a buy be skipped.

**What passed:**
- **Completeness.** The spec states everything V8 §9 and Rulebook v2.0
  §14 ask for. "Never drops out" holds: a missing price suppresses the
  whole decision, and A4 keeps its state.
- **The Rulebook.** `q_A4 ∈ {0, 1}` only reduces the target. §15 describes
  the core, and §14 plans A4. The NAV stop and the bounds are unchanged.
  Trigger 3 sells at a stop, and a re-entry is trigger 1.
- **Determinacy.** Apart from F1, the spec fixes the start, the episodes,
  the inclusive boundary, the arithmetic, the re-entry and the steps'
  order. A4 has no account input, so its state is the same on every rung.
  Calmar follows the continuous-NAV convention. The 108 public plan
  entries keep their hashes, and `CORE_A4` would be the eleventh trial.
- **Point in time.** The core reads only complete, available daily bars,
  its channels exclude the current close, and the replay admits nothing
  before 2020 or from 2026.
- **No tuning.** No A4 code, test, result, ledger entry or index exists.
- **Facts.** They hold: the 80-bar exit channel, the trading start after
  the 161st complete bar, and about 9.6 and 4.8 daily standard deviations.
- **Implementability.** A4 can be computed per venue from the core's
  decision records or its unchanged signal owner, then reach the engine
  as a multiplier per decision, in the existing V2 modules. The venue
  manifests already bind its input. The report's comparison-start and
  count helpers must handle a state without a drop-out reason. A synthetic
  pass of the signal owner over 2,192 decisions took 1.4 seconds. Both
  code guards pass.
- **The record** is consistent and value-free.
- **No holdout or prohibited-window exposure.**

The report is kept at `/tmp/codex-rbt104/a4_spec_review1_report.md`.

Any change to the spec needs the owner's approval before A4's first run
(the spec's header). **Next:** the owner's ruling.

### RBT-104-A4 owner ruling on the spec review (2026-12-08)

The owner chose the recommended option on each of three questions:
- **F1: the peak is frozen at the stop.** The episode ends at the stop.
  While A4 is stopped, its record keeps that episode's start, its peak at
  the stop and the stop's date, so it always shows why A4 stopped. Nothing
  updates until a re-entry, which begins a new episode.
- **The two wordings are tightened** in the same fix, changing no rule:
  - a sale fills at the open of the first hourly bar that starts at or
    after the decision instant (Rulebook v2.0 §10);
  - a re-entry's order follows §9 and §10, with their exceptions.
- **The fix is made as its own commit,** its new sha256 is recorded, and
  Codex re-reviews the spec before any A4 code.

### RBT-104-A4 spec review fixes (2026-12-08)

The fixes follow the owner's ruling, one commit each. Only the spec
changes. No rule of A4 changes but the record's peak while stopped.
- **F1 (`5bfabd0`): the peak is frozen at the stop.**
  - §4: while an episode runs, `P` is the highest close from its first
    decision to the current one. The episode ends at a stop, `P` is then
    frozen, and nothing updates until a re-entry begins a new episode.
  - §4's step 1: a stopped A4 that does not re-enter keeps the stopped
    episode's start, `P` and stop date.
  - §8: an `ACTIVE` record carries the episode's start and its peak so
    far; a `STOPPED` record carries the stopped episode's start, its peak
    at the stop and the stop's date, unchanged until a re-entry.
  - Two over-long lines left by the spec's writing, in the peak's
    definition and §4's step 3, are reflowed; step 3's words are
    unchanged.
- **The wordings (`40a8162`).**
  - §7: a re-entry is trigger 1, and its order follows §9 and §10 as any
    order does. (Corrected for the re-review's N1, below: the wording
    first said there was no order while the NAV stop is in force. Under
    the NAV stop the target stays 0 and nothing is bought, but a
    remaining holding is still sold; `b80bfc7` states this.)
  - §11: a sale fills at the open of the first hourly bar that starts at
    or after the decision instant, normally the bar starting at it. The
    loss at the sale can exceed 25%, since the close can already be well
    below 75% of the peak.

The spec's sha256 is now
`11aca4bc13f2cc29eae8f9108930bb7702d35033ac6c976d46725d9c99789c21`
(11,567 bytes). **Next:** the independent re-review of the spec.

### RBT-104-A4 spec re-review outcome (2026-12-08)

**Result: FAIL.** The independent xHigh re-review (Codex, `gpt-6.1-sol` at
xHigh, session `01a25716-dde8-7c22-9a1d-c6154e2b36b0`) covered
`3a6bd1c..2eebeb4`. F1 is fixed, but the fixed §7 adds one P2 finding:
- **N1 (P2, confirmed): §7 says the NAV stop prevents every order.** The
  new wording says there is no order "while the NAV stop is in force".
  The NAV stop keeps the target at 0 and prevents buys, but a remaining
  holding is still sold: trigger 3 gives `Δ = −q` (Rulebook v2.0 §8-§11,
  `trend_core.py`, `trend_engine.py`). If a sale lapses and a breakout
  then re-enters A4 while the NAV stop is in force, the rules require
  another sale; §7 read literally would suppress it. The fix record
  above repeats the statement. Synthetic probes confirmed the sale, with
  the NAV stop newly in force and already in force.
  - **The correction asked:** state that the NAV stop keeps the target at
    0 and prevents buys, while any remaining holding is sold under the
    inherited rules; correct the fix record; update the spec's hash.
  - **For the code:** a regression with a re-entry, the NAV stop in force
    and a remaining holding, which must sell, and the case with no
    holding.

**What passed.**
- **F1.** §4's definition, its steps and §8 agree in every state: the
  peak rises through the stop's decision, then the episode's start, peak
  and stop date freeze; a close above the old peak with every sub-rule
  `IN`, or a zero signal, changes none of them; only a breakout begins a
  new episode.
- **§11's wording** is right: the first hourly bar starting at or after
  the decision instant, with no extra hour, and the loss beyond 25%.
- **The hash and the scope.** The recorded sha256 and size are the
  spec's. Only §4, §7, §8 and §11 changed, within the fixed passages; the
  reflowed step 3 keeps its words.
- **Everything else** from the first review still holds. The 108 public
  plan entries are unchanged, and no A4 code, result or index exists.
- **No holdout or prohibited-window exposure.**

The report is kept at `/tmp/codex-rbt104/a4_spec_rereview1_report.md`.
Any change to the spec needs the owner's approval. **Next:** the owner's
ruling.

### RBT-104-A4 owner ruling on the spec re-review (2026-12-08)

The owner chose the recommended option: **correct §7, then re-review.**
- §7 states that the NAV stop keeps the target at 0 and prevents buys,
  while any remaining holding is still sold under the inherited rules.
- The fix record above is corrected, and the spec's new sha256 recorded.
- Codex re-reviews the spec once more before any A4 code. A4's code
  tests cover a re-entry with the NAV stop in force, with and without a
  remaining holding.

### RBT-104-A4 spec re-review fix (2026-12-08)

- **N1 (`b80bfc7`): under the NAV stop a remaining holding is still
  sold.** §7 now says a re-entry's move follows Rulebook v2.0 §8 to §11
  as any order does: no order when `Δ = 0`; while the NAV stop is in
  force, the target stays 0 and nothing is bought, but any remaining
  holding is still sold; a fill can lapse, and a buy can be reduced or
  skipped for cash. No rule changes. Only §7's re-entry item changed.
- **The fix record** above is corrected where it repeated the wording.

The spec's sha256 is now
`13d7e30523f752dfa77ce8d6164c9b5e6d544a82009a330587e593d20da08b75`
(11,672 bytes). **Next:** the independent re-review of the spec.

### RBT-104-A4 spec second re-review outcome (2026-12-08)

**Result: PASS, with no finding.** The independent xHigh re-review
(Codex, `gpt-6.1-sol` at xHigh, session
`01a2573d-e3fe-7043-97f9-c04ef907e874`) covered `2eebeb4..6fcf380`.
- **N1 is fixed** as the owner ruled. §7 states the inherited rules for a
  re-entry's move in every case: `Δ = 0`; the NAV stop newly or already
  in force, with and without a remaining holding, including after a
  lapsed sale; and a buy reduced or skipped for cash. The reviewer
  checked them in 24 synthetic order cases and five engine decisions,
  with the owners unchanged.
- **The records.** The corrected fix record keeps its history. The
  re-review's outcome and the owner's ruling are recorded as given.
- **The hash and the scope.** The recorded sha256 and size are the
  spec's. Every byte outside §7's re-entry item is unchanged since
  `2eebeb4`.
- **Everything else** from the earlier reviews still holds. The 108
  public plan entries are unchanged, and no A4 code, result or index
  exists.
- **No holdout or prohibited-window exposure,** and no owner question.

The report is kept at `/tmp/codex-rbt104/a4_spec_rereview2_report.md`.
**The spec is final:** `A4_DISTANT_EMERGENCY_STOP_V1`, sha256
`13d7e30523f752dfa77ce8d6164c9b5e6d544a82009a330587e593d20da08b75`
(11,672 bytes).

**Next:** A4's code, with the regressions the re-review asked for: a
re-entry with the NAV stop in force and a remaining holding, which must
sell, and with no holding. Then its independent review, the run, and the
check of the run.

### RBT-104-A4 Implementation Notes (the code, before the run)

**What was built (2026-12-08, `886b64d`).** A4 is added to EPIC Y V2's
existing modules, as additive code, as A1 to A3 were. No new production
module was made, so RBT-007's frozen-code guard and RBT-007A's
loaded-owner check stay unchanged. No owner, frozen EPIC Y V1 module,
configuration, `data/` or `research_artifacts/` file changed, and the
engine's decision loop is unchanged.

| Module | Adds |
| --- | --- |
| `trend_core.py` | `A4`, in `ADDONS` after `A3`. The module still reads only the venue's bars. |
| `trend_engine.py` | A4's owner: `a4_parameters`, `A4State`, `a4_states` and `a4_state`, and A4 in `ADDON_STATES`. |
| `trend_runner.py` | `A4_CONFIGURATION` (`CORE_A4`, purpose `ADDON_A4`), whose spec binds the spec file's sha256 `13d7e305…8b75` and A4's parameters; `a4_plan`; the plan kind `A4`; A4's states per entry in `execute_plan`; A4's branches in the comparison start and the counts; `a4_report`; `run --plan-kind A4`. |

**No result changes.**
- **Parity.** Under `2e660f1`, the code before A4, and under this code,
  these are byte-identical, 579 digests in all:
  - the development plan on the eight synthetic datasets of RBT-103's
    parity check;
  - A1's, A2's and A3's synthetic plans from their tests, with their
    reports and report indexes;
  - the planned ledgers of the real development, A1, A2 and A3 plans.
- **The spec hashes.** Every A1, A2 and A3 plan entry's spec hash equals
  its committed public index's. A test checks the three.

**A4's owner (spec §3, §4, §8).**
1. **What it reads.** `a4_states` takes a run of the core alone, an
   `EngineRun` whose strategy is the plain core, and refuses anything
   else. It reads, from each of that run's decision records, as the
   decision owner wrote them: the close, its date, the signal `s`, and
   each sub-rule's state and whether it changed. It reads no fill,
   holding, cost or NAV. The decimals are the owner's exact values.
2. **Which decisions.** Every record at or after the run's trading start
   whose outcome is a decision; a day without a decision is skipped and
   keeps the state. Before its first evaluation A4 counts as
   `NO_SIGNAL`.
3. **The steps,** as spec §4 orders them:
   1. a stopped A4 lifts only where a sub-rule changes from `OUT` to
      `IN`, beginning a new episode with `P = c_k`; otherwise the
      stopped episode's start, `P` and stop date stay;
   2. otherwise `s = 0` gives `NO_SIGNAL` and forgets the episode;
   3. otherwise a new episode begins where A4 was `NO_SIGNAL`, else `P`
      rises to the close; then `c_k ≤ 0.75 × P` stops it, the boundary
      included.
4. **The record** is `a4`: `multiplier`, `state`, `episode_start` and
   `stopped_on` (the closes' dates), and `peak`. `q_A4` is 0 while
   stopped and 1 otherwise.
5. **Context.** Everything runs in the core's numeric context.

**Its states per entry.** A1 to A3 read rows every venue shares, so
their states are evaluated once per plan. A4's depend on the venue's own
closes. So, for each `CORE_A4` entry, the runner first replays the core
alone on the same venue and rung, with the same parameters and window,
and passes that run to `a4_states`. The core's signal does not depend on
the rung, so the states are the same on each rung; computing them per
entry relies on nothing but the spec. The engine then applies them as
for A1 to A3: `Q = q_A4` at each decision from the trading start.
- A stop sets `w* = 0`, and trigger 3 sells the whole holding.
- A re-entry is a sub-rule's change, trigger 1.
- No trigger of A4's own is added, and the NAV stop is unchanged: under
  it, a re-entry still sells any remaining holding and buys nothing.

**The plan (`run --plan-kind A4`).**
- **Its runs.** 18 runs: on each venue and rung, the baseline `CORE`,
  then `CORE_A4`. Both run over the whole data window.
- **Its inputs.** The venues' bars alone. The plan's dataset identity is
  the development plan's: the three venue manifests, which bind the bars.
- **The spec check.** `run` and `verify` refuse unless the spec file in
  the public repository is the approved bytes.

**The report** is `a4_report.json`, private, with
`<plan id>_report_index.json`, public and value-free, in A1 to A3's form.
- **The comparison start.** A4 never drops out (spec §5), so its
  comparison span starts at its first evaluated decision, the trading
  start (§9).
- **The counts.** A4's run counts give the evaluated decisions, the
  multipliers and the states, in place of the drop-out reasons A1 to A3
  give.
- **The baseline text** records that A1, A2 and A3 were not kept.
- A run with no evaluated decision takes `A4_NEVER_EVALUATED`.

**Readings the spec leaves to the implementation.** None changes a result
of the core, A1, A2 or A3.
1. **The baseline is rerun in A4's plan.** Its 9 `CORE` runs have the
   core's spec hash, so they add no trial. `CORE_A4` is one new trial:
   the ledger then holds RBT-103's seven and `CORE_A1` to `CORE_A4`,
   eleven in all.
2. **A4's states come from a run of the core alone,** per entry, as
   above: the core's own decisions, read from its records, with no
   formula duplicated and the engine's loop untouched.
3. **The record field** is `a4`. Its dates are the closes' dates, day `D`
   of the decision at `D + 1`.

**Tests.** 24 new tests in `test_research_backtest_trend_addon_a4.py`, all
synthetic. A ladder of 20 and 40 bars, whose exits are slow, lets a 25%
fall come while the sub-rules are still `IN`. They cover:
- on a real run of the core: a stop at exactly 75% of the peak, the peak
  frozen while a close passes it with no breakout, a stopped A4 through a
  zero signal and a day without a decision, a re-entry with a new peak,
  and a second stop at the boundary and not just above it;
- the decisions evaluated, from the trading start only;
- the state the same on every rung and on another venue with the same
  closes, and a different path where the close stays above 75%;
- the input surface: a run of the core alone only;
- on decision records: an episode at the trading start, a zero signal
  forgetting the episode, a new episode unable to stop at once, a stop
  later in it; only an `OUT` to `IN` change lifting the stop, not an exit,
  a recovery or a zero signal; a breakout while active keeping the
  episode; the boundary exact with many digits, in any caller's context;
- the parameters and the spec file;
- a run carrying A4: its records, the core's run until the stop, the
  stop selling everything, nothing held while stopped, the breakout
  buying again; and its refusals;
- a re-entry under the NAV stop, which sells the holding left by a
  lapsed sale and buys nothing, and orders nothing with no holding (the
  spec re-review's request);
- A1's, A2's and A3's plans and spec hashes unchanged;
- A4's plan, the spec check, the dataset identity, the plan kind;
- an A4 plan run on synthetic data: each `CORE_A4` entry on the states
  of the core on its venue and rung, equal on both rungs; the states
  computed per entry and nothing else read; the ledger's structural
  checks;
- the comparison span and the keep decision's cases;
- the report and its value-free index;
- each report taking only its own kind of plan;
- the command line: `run`, `verify`, `report` and `verify-report`,
  including a run refused without the approved spec.

**Mutation testing.** 31 mutants of A4's code across the three modules.
They cover:
- the stop's fraction, its boundary and the stopped multiplier;
- the peak's rise, the re-entry's condition and its new peak, a zero
  signal while stopped and while active, and a new episode's peak;
- the decisions evaluated, the input surface, the numeric context, the
  stop's date, the record's peak, the state's type and `a4_state`'s
  refusal;
- the add-on list, the spec binding, the states per entry (from a run of
  the core, with its parameters, on its venue), the comparison start, the
  counts, the plan's reasons and baseline text, the plan kind, the report
  and the configuration's label.

A4's tests kill all 31, and the unmutated control passes. One survived
the first round: the configuration given a label. The plan test now
checks the label. The last mutant, the core replayed on another rung,
changes no state, since A4's state is the same on every rung; it is
killed only by the test that checks which rung each entry's core run
uses.

**Validation (2026-12-08).**
- **The trend test modules** hold 310 tests, 24 of them A4's. All pass.
- **RBT-007's frozen-code guard and RBT-007A's loaded-owner check** pass.
- **The full suite** at `e90ea4f`, the commit of these notes: 9,554
  passed, 3 skipped, 1 xfailed and 0 failed in 6,563.18s. That is the
  9,530 of A3's last suite plus the 24 new tests. A first attempt was
  cut off when the machine restarted, and was rerun in full; the rerun
  was paused once by the machine's sleep. The xfail is the frozen owner's
  known P2 defect, as before.
- **Time.** On a synthetic series of the real shape, 2,192 days, a
  run of the core takes about 3 seconds, A4's states under a hundredth of
  a second, and the run carrying A4 about 3 seconds. Each `CORE_A4` entry
  replays the core twice, so the plan's `run` and `verify` take about half
  as long again as A3's.
- `compileall` and `git diff --check` pass.
- **Nothing ran on real data.** No database was connected, no real price
  was read, and the holdout stays NOT COLLECTED.

**How the run goes (after the code review).**
- **Where.** On the owner's PC, at the reviewed commit, with no
  uncommitted tracked change.
- **The store.** The V2 run store `~/backtest_evidence_v2_runs`, at
  `f36ad14`. It holds RBT-103's and A1 to A3's plans.
- **The steps:**
  1. `run --plan-kind A4 --ticket RBT-104 --plan-id rbt104_a4_v1`;
  2. `verify`;
  3. `report`;
  4. `verify-report`.

  Then the plan and report are copied to the private repository's main
  branch.

### RBT-104-A4 code review outcome (2026-12-09)

The independent xHigh review of A4's code (Codex, `gpt-6.1-sol` at xHigh,
session `01a259fd-ead2-79e1-9d04-8fd727d3c438`) covered `2e660f1..612e3cc`.
It **PASSED with no finding**. Nothing ran on real data.
- **The spec, exactly.** The evaluation from the trading start, the
  states and the steps' order are the spec's: episodes at the signal's
  turning on, at the trading start and at a re-entry; the peak including
  the current close; `c_k ≤ 0.75 × P`, equality included, in the core's
  context; the stopped episode frozen; only an `OUT` to `IN` change lifting
  the stop; `q_A4` 0 or 1. Reading the records' canonical decimals is
  exact.
- **How A4's states are produced.** The decision owner and the engine's
  decision loop are unchanged, by inspection and by comparing their
  syntax trees. The signal is evaluated before any portfolio decision and
  after a NAV stop, so the plain core's replay gives the same signal
  records as the run carrying A4, even when their NAV stops differ, and
  the same states on every rung. A refused replay makes the `CORE_A4`
  entry `FAILED` with its code, and the plan continues. A1's to A3's
  states are evaluated once per plan, as before.
- **The core, A1, A2 and A3 are unchanged.** 746 synthetic output digests
  match `2e660f1`: eight development shapes, a 54-entry development plan,
  A1's to A3's synthetic plans, reports, indexes and planned ledgers. The
  108 committed spec hashes match, and the four stored planned ledgers
  rebuild to their indexed digests.
- **Point in time.** A4 reads only decisions made from available complete
  daily bars, and no later record changes an earlier state. A stop at the
  last decision records the close of 2025-12-31, and its sale is never
  filled. The RBT-001 guard is unchanged.
- **The plan, the ledger and recovery.** The configuration binds the
  spec's digest. The venue manifests bind A4's input, so the identity is
  sufficient. The structural checks and recovery are no weaker.
  `CORE_A4` is the eleventh trial.
- **The report and the keep criterion** follow V8 §9. The report and its
  index were identical under three hash seeds, and the index is
  value-free.
- **Robustness and the tests.** 1,812 A4 evaluations over twelve
  generated paths matched an oracle built on the owner's `Signal`
  objects. Engine probes with real lapsed sales confirmed both re-entry
  cases under the NAV stop. On 2,192 days, A4's states take about 0.003
  seconds beside a core replay of about 2.5. The 310 trend tests pass, and
  an independent mutation round killed 31 of 31.
- **No holdout or prohibited-window exposure,** and no owner question.

The report is kept at `/tmp/codex-rbt104/a4_code_review1_report.md`.
A4's code review is closed.

### RBT-104-A4 the run (2026-12-09)

The run follows the owner's earlier rulings:
- for RBT-103's run (2026-12-04): the run store is the private repository's
  worktree at `f36ad14`, and the check of the run reads a value-free
  record staged outside the private repository;
- for A1's run (2026-12-05): the public record of the keep decision
  states `KEPT` or `NOT_KEPT` and the criterion, with no metric value and
  no outcome per venue. The values stay in the private report.

- **Where.** On the owner's PC, with plan id `rbt104_a4_v1`:
  - at the reviewed public commit `612e3cc`, with no uncommitted tracked
    change;
  - from the V2 run store, a git worktree of the private repository at
    `f36ad14`.

  No database was connected, and no network was used.
- **The plan:** 18 entries, the core and the core with A4 on three venues
  × three rungs. All 18 were written to the ledger before any run.
- **The four steps** each ran in a fresh process, and each exited 0:

  | Step | Start (UTC) | End (UTC) | Outcome |
  | --- | --- | --- | --- |
  | `run` | 09:00:56 | 09:03:01 | 18 runs, all `COMPLETED`; 56 private files and the plan's public index |
  | `verify` | 09:03:01 | 09:05:04 | reproduced byte for byte (57 files) |
  | `report` | 09:05:04 | 09:05:07 | the private report and its public index |
  | `verify-report` | 09:05:07 | 09:05:10 | reproduced byte for byte |

- **The private files.** The plan's 57 files and the report are committed
  to the private repository's main branch as `0823656`. All 58 were
  copied there unchanged, which their sha256 digests confirm.
- **The public indexes,** under `backtest_evidence/research_backtest_v2/`:

  | File | sha256 | Bytes |
  | --- | --- | --- |
  | `rbt104_a4_v1_index.json` | `bac4033bc63b70d5199d07abf436c0000078471b96d7180c30cabe09c9b6f02c` | 13,403 |
  | `rbt104_a4_v1_report_index.json` | `f2f67a455eeebb74ed0480c96364174488b53d66511fd4e0009f21c7521e9343` | 1,092 |

  Both are value-free: digests, sizes, counts and identities. The plan's
  index binds the three venue manifests, which bind the bars A4 reads;
  it binds no shared snapshot, since A4 reads none. The report index
  binds:
  - the report's sha256
    `cc832a5f1c2e737611f22da1fb3d936fd58fc76f0acba9bb668d6254ec2cf391`;
  - the planned ledger's sha256
    `3bd59d7d2a35718ebb93da756430b6747785d1651f6f11866f1889a5ea7abf2e`;
  - A4's spec sha256 `13d7e305…8b75`;
  - its counts: 18 completed runs, five ledger plans and eleven trials.
    `CORE_A4` is the one new trial.
- **A4's keep decision (V8 §9): NOT_KEPT.** The criterion: A4 is kept
  only when, with A4, the Calmar is strictly higher than the baseline's
  on all three venues at `base`, each over A4's comparison span. A tie is
  not kept. The baseline is the frozen core alone. The decision is
  mechanical, from the private report. It is development evidence only.
- **The next add-on's baseline** stays the frozen core alone, since no
  add-on has been kept.
- **The holdout** stays NOT COLLECTED. BTC-019 is untouched.

**Next:** the independent xHigh check of the run, on a value-free record.
Then A5's spec, adding to winners compared with volatility sizing
(Rulebook v2.0 §14), which the owner approves before A5's first run.

### RBT-104-A4 check of the run outcome (2026-12-09)

The independent xHigh check of the run (Codex, `gpt-6.1-sol` at xHigh,
session `01a25a0e-73a4-7812-b2a7-0111cd7e1974`) covered `612e3cc..f790c2a`
and the value-free record staged outside the private repository. It
**PASSED with no finding**.
- **The code that ran** is the reviewed commit `612e3cc`, with no
  uncommitted tracked change, and both indexes name it. The range changes
  only the two indexes, the track and `CURRENT_STATE.md`.
- **The plan.** The reviewer rebuilt A4's plan from the code without data.
  All 18 entries match: ids, purposes, labels, configurations, order and
  spec hashes.
  - `CORE_A4` binds A4's approved spec sha256 and its parameters.
  - Every `CORE` entry's spec hash equals RBT-103's and A1's to A3's for
    the same venue and rung.
  - Every entry is `COMPLETED`. The log runs them in the plan's order,
    after the planned ledger was published.
- **The files.** The indexes, the digest listings and the private tree
  agree on the 57 plan files and the report: names, sha256 digests and
  sizes. The private copy equals what the run wrote. The private commit
  adds only those 58 files, and the 340 earlier files keep their indexed
  sizes. The reviewer also rebuilt 267 metadata files across the five
  plans, with their digests, sizes and blob ids.
- **The indexes** were rebuilt byte for byte from the code and public
  metadata. The counts follow from the plans: 18 completed runs, five
  ledger plans and eleven trials, of which `CORE_A4` is the one new trial.
- **The dataset.** The identity names RBT-003's frozen commit and public
  dataset index and the three venue manifests. It rightly names no shared
  or extended snapshot, since A4 reads none. The reviewer rebuilt the
  whole planned ledger with its recorded digest.
- **Reproduction.** Each step ran in its own process and exited 0;
  `verify` and `verify-report` reproduced byte for byte.
- **The owner's rulings** are recorded as given, and the run follows them.
  The reviewer found no authority gap in applying A1's ruling on the
  public keep word to A4.
- **Value-free.** No metric value, outcome per venue, price, peak, stop
  date or count of stops is public. Only `NOT_KEPT` and the criterion are.
- **Point in time.** Bars before 2020 or from `2026-01-01 00:00` are
  refused, the last decision uses 2025 bars only, and its order is never
  filled. The RBT-001 guard is unchanged.
- **What the record cannot establish:** the keep word itself, the private
  comparisons and stop records, and the authenticity of the staged
  statements, without the private report.
- **No holdout or prohibited-window exposure,** and no owner question.

The report is kept at `/tmp/codex-rbt104/a4_runcheck1_report.md`.

**A4's sub-step is closed.** A4 is `NOT_KEPT`, so the baseline for the
next add-on stays the frozen core alone.

**Next:** A5's spec, adding to winners compared with volatility sizing
(Rulebook v2.0 §14). Its form and values are approved by the owner, and
it is written and hashed, before A5's first run.

### RBT-104-A5 spec (2026-12-09)

A5's spec is
[`swing_v2_0_addon_a5_pyramid_sizing_v1.md`](../strategy/swing_v2_0_addon_a5_pyramid_sizing_v1.md),
spec version `A5_PYRAMID_SIZING_V1`. As committed, its sha256 is
`3e18aee455aaa61b151b3b63a70cf131b29ebd33d2fc312c5d5032f45c91390c`
(12,210 bytes). No result of A5 exists.

**The owner's rulings (2026-12-09).** The owner chose the recommended
option on each of four questions. The values were chosen without looking
at the price series or at any result; one generic question on how adding
to winners is usually set and how it compares with volatility sizing was
put to an outside research tool, with no project value in it.
1. **The sizing: adding to winners in place of `v`.** While A5 is
   carried, the target is `s × n / 4`, where `n` is the number of
   tranches earned; the volatility scale `v` is not used. This is the
   literal comparison of the two sizings, and it can hold more than the
   core where `v` is below `n / 4`.
2. **The step:** a tranche is added at each rise of 2 daily volatilities,
   `2 × σ̂ / √365`, fixed when the trend began, measured from the close at
   which the signal turned on. The tranches reset when the signal turns
   off.
3. **The tranches:** 4 equal tranches, one at the start.
4. **A tranche earned is a rebalance trigger** of its own, Rulebook v2.0
   §9 trigger 1, so each add is bought at its decision rather than wait
   for the 0.10 band.

**Readings the spec makes,** all within Rulebook v2.0 §14 and policy V8
§9:
- **The form.** A5 is the sizing alternative §14 provides for: it
  replaces `v`, within `w* ≤ 1`, rather than giving a multiplier `Q`.
- **The input** is the core's own at the decision, on the run's venue: the
  latest complete daily close, the signal and `σ̂`. A5 reads no fill,
  holding, cost or NAV, so its state is a function of the venue's daily
  closes alone, the same on every rung.
- **Episodes** begin where the signal turns on, or at the trading start
  when it is already on, and end where `s = 0`, as A4's do.
- **The levels** are `c_0 × (1 + j × δ)`, for `j = 1` to 3, measured from
  the episode's start close; a close at exactly a level reaches it, as
  A1 to A4's thresholds include their boundary. Several levels can be
  reached at once. With `σ̂ = 0` at the start, all four tranches are
  earned at once.
- **Tranches are never removed within an episode,** as in the classic
  rule, even when the close falls back or `s` falls without reaching 0.
- **The rise** that triggers a rebalance is `n` growing within an
  episode, and at an episode's first decision, more than one tranche
  earned there. At the trading start the first tranche is traded under
  §9's triggers, as the core's position is there.
- **No drop-out and no staleness bound,** as for A4: a decision exists
  only with a complete daily bar, and `s` and `σ̂` are defined from the
  trading start.
- **The record** carries the state, and for an active episode `f`, `n`,
  the start date, `c_0`, `δ` and whether `n` rose. The target recorded is
  A5's, `s × f`, with the core's `v` recorded as before.
- **The baseline** is the frozen core alone, with its volatility sizing,
  since A1 to A4 were not kept.
- **The comparison span** starts at the baseline's trading start on each
  venue, as for A4.
- **Implementation.** Unlike A1 to A4, A5 is not a multiplier, so its code
  needs an additive option in the core's order rule: a size fraction in
  place of `v`, and an add-on's own state change as trigger 1, as §9
  allows. A run without A5 must record exactly as before.

**Next:**
1. an independent xHigh review of the spec;
2. A5's code and its review;
3. the run on the owner's PC;
4. a check of the run;
5. the keep decision.

The spec's sha256 enters the ledger with A5's configuration before A5's
first run. `CORE_A5` would be the twelfth trial.

### RBT-104-A5 spec review outcome (2026-12-09)

**Result: FAIL.** The independent xHigh review (Codex, `gpt-6.1-sol` at
xHigh, session `01a25a24-8959-7e62-8570-990531e9fcf2`) covered
`c8e4603..deae5d2`. It found one P2 finding:
- **F1 (P2, confirmed): a positive step can earn a second tranche at the
  episode's first decision.** §4 says `n = 1` at an episode's first
  decision unless `δ = 0`. But a level computed as `c_0 × (1 + j × δ)` in
  the core's 28-digit context rounds to `c_0` when `δ` is small enough:
  on a synthetic history of 160 equal closes and then one a hair higher,
  which the frozen dataset's codec admits, `δ` is about `2.6E-28`,
  `1 + δ` rounds to 1, and the inclusive test gives `n = 2` at once, a
  target of 0.5 instead of 0.25. The spec must say which rule controls,
  with a regression beside the `δ = 0` case.

**What passed.**
- **Completeness.** The spec states everything V8 §9 and Rulebook v2.0
  §14 ask of A5. "Never drops out" holds.
- **The Rulebook.** Replacing `v` with `n / 4` fits §14's exception for
  A5, which may hold more than the core; §2 and §15 describe the core.
  The NAV stop keeps priority, and no leverage or short is possible.
  A tranche earned is trigger 1, and the inherited exceptions apply. At
  the trading start, the first tranche follows the core's triggers, so a
  first target under the 0.10 band is not traded there, as the spec says.
- **Determinacy,** apart from F1: the episodes, `c_0` and `δ` from the
  owner's own `σ̂`, the linear levels, simultaneous crossings, `n` never
  falling, the rise flag and the record. The state is independent of
  fills, costs, lapses and the NAV stop. 126 public plan-entry hashes
  match, and `CORE_A5` would be the twelfth trial.
- **Point in time,** through the guarded replay, as for A4.
- **No tuning.** No A5 code, result, ledger entry or index exists.
- **Facts,** apart from F1's consequence: about 6.28% per step at 60% a
  year; the trading start; the fill at the first hourly bar at or after
  the decision.
- **Implementability.** A5 needs an additive input to the core's order
  rule for the size fraction and another for its own trigger, with the
  NAV stop keeping priority; the default path and every existing record
  shape and hash can stay unchanged, to be shown by parity. Its states
  can come from a run of the core alone, as A4's do. Both code guards
  pass, and no new module is needed.
- **The record** is consistent and value-free.
- **No holdout or prohibited-window exposure.**

The report is kept at `/tmp/codex-rbt104/a5_spec_review1_report.md`.
Any change to the spec needs the owner's approval before A5's first run.
**Next:** the owner's ruling.

### RBT-104-A5 owner ruling on the spec review (2026-12-09)

The owner chose the recommended option: **one tranche at every start.**
- A positive step always begins an episode with exactly one tranche.
- The spec states the level test as the close's rise above the start
  close, `c_k − c_0 ≥ j × δ × c_0`, the boundary included. That is the
  same rule as `c_k ≥ c_0 × (1 + j × δ)`, written so that rounding cannot
  reach a level at the episode's first decision, where `c_k − c_0 = 0`.
- A zero step still earns all four tranches at once.
- A5's code tests a positive step too small to change `c_0` beside the
  zero step. The spec's new sha256 is recorded, and Codex re-reviews it
  before any A5 code.

### RBT-104-A5 spec review fix (2026-12-09)

- **F1 (`78e0c7f`): one tranche at every start with a positive step.**
  Only the spec changes, in §4 and §10:
  - §4 states the level test as `c_k − c_0 ≥ j × δ × c_0`, the boundary
    included, the same rule as `c_k ≥ c_0 × (1 + j × δ)` written so that
    rounding cannot reach a level at an episode's first decision, where
    `c_k − c_0 = 0`. So `n = 1` there whenever `δ > 0`, however small.
  - A zero step still reaches every level at once, `0 ≥ 0`, and earns
    four tranches.
  - §4's arithmetic names the rise and the products; §10's levels row
    states the test, its form owner-fixed by this ruling.

  No other rule changes. The spec record above keeps the levels as first
  written.

The spec's sha256 is now
`8cd23b53c0447993222e7fc26508ff8d754a50feed7b7f202e83b1dd6705d7a1`
(12,670 bytes). **Next:** the independent re-review of the spec.

### RBT-104-A5 spec re-review outcome (2026-12-09)

**Result: PASS, with no finding.** The independent xHigh re-review
(Codex, `gpt-6.1-sol` at xHigh, session
`01a25a3e-d4ee-7193-b125-89105cd2da0b`) covered `deae5d2..606d937`.
- **F1 is fixed** as the owner ruled. At an episode's first decision the
  rise `c_k − c_0` is exactly 0, even for closes of all 38 stored digits,
  and for every positive step the core can give on the frozen dataset's
  closes the threshold `j × δ × c_0` stays positive: the reviewer bounded
  it above `1E-105`, far from the context's limits. The first review's
  counterexample now gives `n = 1`, `f = 0.25` and no rise; a zero step
  gives `n = 4`. 15,000 exact cases agreed with a rational oracle of the
  old form, and 161 first-decision cases passed across scales.
- **The records** are as given, and the spec's first record is kept
  verbatim.
- **The hash and the scope.** The recorded sha256 and size are the
  spec's. Only §4 and §10 changed, within the fixed passages.
- **Everything else** from the first review still holds. No A5 code,
  result, ledger entry or index exists.
- **No holdout or prohibited-window exposure,** and no owner question.

The report is kept at `/tmp/codex-rbt104/a5_spec_rereview1_report.md`.
**The spec is final:** `A5_PYRAMID_SIZING_V1`, sha256
`8cd23b53c0447993222e7fc26508ff8d754a50feed7b7f202e83b1dd6705d7a1`
(12,670 bytes).

**Next:** A5's code, with the regressions the reviews asked for: a
positive step too small to change `c_0` beside the zero step. Then its
independent review, the run, and the check of the run.

### RBT-104-A5 Implementation Notes (the code, before the run)

**What was built (2026-12-09, `682f3c7`).** A5 is added to EPIC Y V2's
existing modules, as additive code, as A1 to A4 were. No new production
module was made, so RBT-007's frozen-code guard and RBT-007A's
loaded-owner check stay unchanged. No owner, frozen EPIC Y V1 module,
configuration, `data/` or `research_artifacts/` file changed.

| Module | Adds |
| --- | --- |
| `trend_core.py` | `A5`, in `ADDONS` after `A4`. `order_decision` gains two arguments for a core carrying A5, and only for one: `size`, A5's size fraction, which replaces `v` in the target, and `addon_changed`, A5's own state change, added to trigger 1. Without them the rule is exactly as before. |
| `trend_engine.py` | A5's owner: `a5_parameters`, `A5State`, `a5_states` and `a5_state`, and A5 in `ADDON_STATES`. The decision step passes A5's size and rise to `order_decision`, and refuses a state that disagrees with the signal. |
| `trend_runner.py` | `A5_CONFIGURATION` (`CORE_A5`, purpose `ADDON_A5`), whose spec binds the spec file's sha256 `8cd23b53…d7a1` and A5's parameters; `a5_plan`; the plan kind `A5`; A5's states per entry, as A4's; A5's branches in the comparison start and the counts; `a5_report`; `run --plan-kind A5`. |

**No result changes.**
- **Parity.** Under `2874aa6`, the code before A5, and under this code,
  these are byte-identical, 622 digests in all:
  - the development plan on the eight synthetic datasets of RBT-103's
    parity check;
  - A1's to A4's synthetic plans from their tests, with their reports and
    report indexes;
  - the planned ledgers of the real development and A1 to A4 plans.
- **The order rule.** A test checks that `order_decision` without A5's
  arguments, or with them at their defaults, decides exactly as before,
  and that only a core carrying A5 takes them, and always does.
- **The spec hashes.** Every A1 to A4 plan entry's spec hash equals its
  committed public index's. A test checks the four.

**A5's owner (spec §3, §4, §8).**
1. **What it reads.** `a5_states` takes a run of the core alone, as
   `a4_states` does, and refuses anything else. It reads, from each of
   that run's decision records, as the decision owner wrote them: the
   close, its date, the signal `s` and the volatility estimate `σ̂`. It
   reads no fill, holding, cost or NAV.
2. **Which decisions.** Every record at or after the run's trading start
   whose outcome is a decision; a day without a decision is skipped and
   keeps the state.
3. **The steps.** `s = 0` gives `NO_SIGNAL` and ends any episode.
   Otherwise a new episode, where A5 was `NO_SIGNAL`, fixes `c_0` and
   `δ = 2 × σ̂ / √365`, with `√365` computed as the decision owner computes
   it; then a level `j` is reached when `c_k − c_0 ≥ j × δ × c_0`, the
   boundary included (the spec review's F1). `n` is 1 plus the levels
   reached in the episode so far, never falling, at most 4; it *rises*
   when it grows, and at an episode's first decision when more than one
   tranche is earned there.
4. **The record** is `a5`: `state`, and for an active episode
   `fraction` (`n / 4`), `tranches`, `episode_start` (the close's date),
   `start_close`, `step` and `rose`. A `NO_SIGNAL` record carries only its
   state.
5. **Context.** Everything runs in the core's numeric context.

**The engine and the order rule.** At each decision from the trading
start, a core carrying A5 passes A5's size, `n / 4`, or 0 where A5 is
`NO_SIGNAL` and `s = 0`, and A5's rise, to `order_decision`. The target
is then `s × n / 4`; the NAV stop keeps priority, so under it the target
stays 0 and any remaining holding is sold. A rise adds trigger 1, so each
tranche is ordered at its decision, subject to §9 and §10's exceptions.
The record's `multiplier` is 1, its `scale` is the core's `v`, recorded
as before, and its `target` is A5's.

**Its states per entry,** as A4's: for each `CORE_A5` entry, the runner
replays the core alone on the same venue and rung, with the same
parameters and window, and passes that run to `a5_states`.

**The plan (`run --plan-kind A5`).** 18 runs: on each venue and rung, the
baseline `CORE`, then `CORE_A5`. Its inputs are the venues' bars alone,
so its dataset identity is the development plan's: the three venue
manifests. `run` and `verify` refuse unless the spec file in the public
repository is the approved bytes.

**The report** is `a5_report.json`, private, with
`<plan id>_report_index.json`, public and value-free, in A1 to A4's form.
- **The comparison start.** A5 never drops out (spec §5), so its span
  starts at its first evaluated decision, the trading start (§9).
- **The counts.** A5's run counts give the evaluated decisions, the
  states and the tranches.
- **The baseline text** records that A1 to A4 were not kept and that the
  baseline keeps its volatility sizing.
- A run with no evaluated decision takes `A5_NEVER_EVALUATED`.

**Readings the spec leaves to the implementation.** None changes a result
of the core or A1 to A4.
1. **The baseline is rerun in A5's plan.** Its 9 `CORE` runs have the
   core's spec hash, so they add no trial. `CORE_A5` is one new trial,
   the twelfth.
2. **A5's states come from a run of the core alone,** per entry, as A4's.
3. **The size passed where A5 is `NO_SIGNAL`** is 0; `s = 0` there, so
   any size gives the target 0.
4. **The record field** is `a5`. Its dates are the closes' dates.

**Tests.** 28 new tests in `test_research_backtest_trend_addon_a5.py`, all
synthetic. A ladder of 20 and 40 bars and a volatility window of 2 make
the steps' arithmetic visible. They cover:
- on a real run of the core: a tranche at each rise of 2 daily
  volatilities up to four, each at the first close at or above its
  level, the step and start close fixed, the rise flag, and the episode
  ending when the signal turns off;
- the decisions evaluated, from the trading start only, through a day
  without a decision;
- the state the same on every rung and on another venue with the same
  closes;
- the input surface: a run of the core alone only;
- a positive step too small to change `c_0` in the context, from a real
  run of 160 equal closes and one a hair higher: one tranche at the start,
  where the old form of the test gives two (the spec review's F1);
- on decision records: the boundary, several levels at once, tranches
  never falling when the close or `s` falls, a reset and a new episode
  with its own levels, a zero step earning all four, and exactness in any
  caller's context;
- the parameters and the spec file;
- the order rule: A5's size in place of `v`, a rise as trigger 1 under the
  band, a rise with nothing to move, a target above the core's `s × v`,
  the NAV stop's priority, the rule unchanged without A5, and its
  refusals;
- a run carrying A5: the records, the target `s × n / 4`, `v` recorded as
  before, each tranche bought at its decision; its refusals, including a
  state disagreeing with the signal;
- a tranche earned under the NAV stop, which sells the holding left by a
  lapsed sale and buys nothing, and orders nothing with no holding;
- A1's to A4's plans and spec hashes unchanged;
- A5's plan, the spec check, the dataset identity, the plan kind;
- an A5 plan run on synthetic data: each `CORE_A5` entry on the states of
  the core on its venue and rung, equal on both rungs; the states computed
  per entry and nothing else read; the ledger's structural checks;
- the comparison span and the keep decision's cases;
- the report and its value-free index;
- each report taking only its own kind of plan;
- the command line: `run`, `verify`, `report` and `verify-report`,
  including a run refused without the approved spec.

**Mutation testing.** 33 mutants of A5's code across the three modules.
They cover:
- the order rule's size, its trigger, its four refusals and the add-on
  list;
- the tranche count and the step, the inclusive level, the old form of
  the level test, `n` never falling, the rise at an episode's start, the
  step fixed at the start, the signal's end, the decisions evaluated, the
  input surface, the annualization, the record and the state's type;
- the engine's rise and its agreement check, and `a5_state`'s refusal;
- the spec binding, the states per entry, the comparison start, the
  counts, the plan's reasons and baseline text, the plan kind and the
  report.

A5's tests kill all 32 behavior-changing mutants, and the unmutated
control passes. The last mutant, a size of 1 where A5 is `NO_SIGNAL`,
survives as expected: `s = 0` there, so it changes no target.

**Validation (2026-12-09).**
- **The trend test modules** hold 338 tests, 28 of them A5's. All pass.
- **RBT-007's frozen-code guard and RBT-007A's loaded-owner check** pass.
- **The full suite** at `6d10485`, the commit of these notes: 9,582
  passed, 3 skipped, 1 xfailed and 0 failed in 6,521.56s. That is the
  9,554 of A4's suite plus the 28 new tests. The xfail is the frozen
  owner's known P2 defect, as before.
- **Time.** On a synthetic series of the real shape, 2,192 days, a run of
  the core takes about 3 seconds, A5's states about 0.003 seconds, and
  the run carrying A5 about 3 seconds, as for A4.
- `compileall` and `git diff --check` pass.
- **Nothing ran on real data.** No database was connected, no real price
  was read, and the holdout stays NOT COLLECTED.

**How the run goes (after the code review).**
- **Where.** On the owner's PC, at the reviewed commit, with no
  uncommitted tracked change.
- **The store.** The V2 run store `~/backtest_evidence_v2_runs`, at
  `f36ad14`. It holds RBT-103's and A1 to A4's plans.
- **The steps:**
  1. `run --plan-kind A5 --ticket RBT-104 --plan-id rbt104_a5_v1`;
  2. `verify`;
  3. `report`;
  4. `verify-report`.

  Then the plan and report are copied to the private repository's main
  branch.

### RBT-104-A5 code review outcome (2026-12-09)

The independent xHigh review of A5's code (Codex, `gpt-6.1-sol` at xHigh,
session `01a25abb-650e-7b41-a62e-fc8b8a9d7123`) covered `2874aa6..2796d25`.
It **PASSED with no finding**. Nothing ran on real data.
- **The spec, exactly.** The input surface, the evaluation clock, the
  episodes, `c_0` and the step fixed at the start, the inclusive rise
  test, the cumulative tranches, the rise flag, the sizing and the records
  are the spec's. A positive step starts with one tranche, and a zero step
  earns four.
- **The order rule.** Without A5, the target keeps its operands and their
  order: 6,000 cases matched the order rule before A5, over the core, A1
  to A4 and the benchmarks. Only A5's branch of the engine passes the new
  arguments, and always both. A rise adds trigger 1 and no other trigger
  changes. The NAV stop overrides A5's size; a full replay confirmed that
  a rise after a lapsed sale sells what is held and buys nothing.
- **How A5's states are produced.** The signal, `σ̂` and the trading start
  depend on prices alone, so the core's replay and the run carrying A5
  record the same ones, and the states agree across rungs. A refused venue
  fails its entries while the plan continues. The agreement check cannot
  fire on correctly derived states.
- **The core and A1 to A4 are unchanged.** 484 synthetic output digests
  match `2874aa6`, the 126 committed spec hashes match, and the five
  stored planned ledgers rebuild to their public digests.
- **Point in time.** Later bars cannot change earlier states. A rise at the
  last decision uses the close of 2025-12-31 and is never filled. The
  RBT-001 guard is unchanged.
- **The plan, the ledger, recovery and the report.** The configuration
  binds the spec's digest, and the venue manifests bind A5's input. A full
  synthetic plan recovered all 18 results without their completions, and
  altered bytes, missing digests and wrong state shapes are refused.
  `CORE_A5` is the twelfth trial. The report and index were identical
  across three hash seeds, and the index is value-free.
- **Robustness and the tests.** 2,364 state evaluations, 7,083 boundary
  cases of the stored shape and 38 first-decision scales passed. A full
  synthetic plan of 18 runs took 79 seconds. The 338 trend tests pass,
  the tiny-step regression detects the rejected form, and an independent
  mutation round killed all 32 behavior-changing mutants.
- **No holdout or prohibited-window exposure,** and no owner question.

The report is kept at `/tmp/codex-rbt104/a5_code_review1_report.md`.
A5's code review is closed.

### RBT-104-A5 the run (2026-12-09)

The run follows the owner's earlier rulings:
- for RBT-103's run (2026-12-04): the run store is the private repository's
  worktree at `f36ad14`, and the check of the run reads a value-free
  record staged outside the private repository;
- for A1's run (2026-12-05): the public record of the keep decision
  states `KEPT` or `NOT_KEPT` and the criterion, with no metric value and
  no outcome per venue. The values stay in the private report.

- **Where.** On the owner's PC, with plan id `rbt104_a5_v1`:
  - at the reviewed public commit `2796d25`, with no uncommitted tracked
    change;
  - from the V2 run store, a git worktree of the private repository at
    `f36ad14`.

  No database was connected, and no network was used.
- **The plan:** 18 entries, the core and the core with A5 on three venues
  × three rungs. All 18 were written to the ledger before any run.
- **The four steps** each ran in a fresh process, and each exited 0:

  | Step | Start (UTC) | End (UTC) | Outcome |
  | --- | --- | --- | --- |
  | `run` | 12:29:55 | 12:32:00 | 18 runs, all `COMPLETED`; 56 private files and the plan's public index |
  | `verify` | 12:32:00 | 12:34:04 | reproduced byte for byte (57 files) |
  | `report` | 12:34:04 | 12:34:07 | the private report and its public index |
  | `verify-report` | 12:34:07 | 12:34:10 | reproduced byte for byte |

- **The private files.** The plan's 57 files and the report are committed
  to the private repository's main branch as `2f603af`. All 58 were
  copied there unchanged, which their sha256 digests confirm.
- **The public indexes,** under `backtest_evidence/research_backtest_v2/`:

  | File | sha256 | Bytes |
  | --- | --- | --- |
  | `rbt104_a5_v1_index.json` | `2af909edfd25fc14598092cd15d4cc3b7f97ec6d219166d58b1ea7a520272b0f` | 13,403 |
  | `rbt104_a5_v1_report_index.json` | `ba8c8721f820d8dbc4195df16eab6aad4528f2b9e4bc2e53611843276ecac72a` | 1,092 |

  Both are value-free: digests, sizes, counts and identities. The plan's
  index binds the three venue manifests, which bind the bars A5 reads.
  The report index binds:
  - the report's sha256
    `c44be1380a1c304908cd71168d2951c39f2e6be13da97f1f6e7f6f84814a3468`;
  - the planned ledger's sha256
    `cbc75e714bc06190d48d979d14870959402978cb748157c11b7aed173bd28631`;
  - A5's spec sha256 `8cd23b53…d7a1`;
  - its counts: 18 completed runs, six ledger plans and twelve trials.
    `CORE_A5` is the one new trial.
- **A5's keep decision (V8 §9): NOT_KEPT.** The criterion: A5 is kept
  only when, with A5, the Calmar is strictly higher than the baseline's
  on all three venues at `base`, each over A5's comparison span. A tie is
  not kept. The baseline is the frozen core alone, with its volatility
  sizing. The decision is mechanical, from the private report. It is
  development evidence only.
- **The candidate** is therefore the frozen core alone: no add-on of A1
  to A5 was kept.
- **The holdout** stays NOT COLLECTED. BTC-019 is untouched.

**Next:** the independent xHigh check of the run, on a value-free record.
Then RBT-104's close: every add-on A1 to A5 tested, none kept.

### RBT-104-A5 check of the run outcome (2026-12-09)

The independent xHigh check of the run (Codex, `gpt-6.1-sol` at xHigh,
session `01a25acd-b3a8-77c3-b54a-2da744baa4c6`) covered `2796d25..fbd508f`
and the value-free record staged outside the private repository. It
**PASSED with no finding**.
- **The code that ran** is the reviewed commit `2796d25`, with no
  uncommitted tracked change, and both indexes name it. The range changes
  only the two indexes, the track and `CURRENT_STATE.md`.
- **The plan.** The reviewer rebuilt A5's plan from the code without data.
  All 18 entries match, and `CORE_A5` binds A5's approved spec sha256 and
  its parameters. Every `CORE` entry's spec hash equals RBT-103's and A1's
  to A4's. Every entry is `COMPLETED`, run in the ledger's order after the
  planned ledger was published.
- **The files.** The indexes, the digest listings and the private tree
  agree on the 57 plan files and the report. The private copy equals what
  the run wrote; the private commit adds only those 58 files, and the 398
  earlier files keep their indexed sizes. The reviewer rebuilt 306
  metadata files across the six plans.
- **The indexes** were rebuilt byte for byte. The counts follow from the
  plans: 18 completed runs, six ledger plans and twelve trials, of which
  `CORE_A5` is the one new trial.
- **The dataset.** The identity names RBT-003's frozen commit, its public
  dataset index and the three venue manifests, and rightly no shared
  snapshot. The whole planned ledger rebuilt with its recorded digest.
- **Reproduction.** Each step ran in its own process and exited 0;
  `verify` and `verify-report` reproduced byte for byte.
- **The owner's rulings** are recorded as given, and the run follows them,
  with no authority gap in applying A1's ruling on the keep word to A5.
- **Value-free.** No metric value, outcome per venue, price, tranche
  count, step or tranche date is public. The statement that no add-on was
  kept follows from the five public keep words.
- **Point in time.** The last decision uses the close of 2025-12-31, and
  its order is never filled. The RBT-001 guard is unchanged.
- **What the record cannot establish:** the keep word itself, the private
  comparisons and tranche histories, and the authenticity of the staged
  statements, without the private report.
- **No holdout or prohibited-window exposure,** and no owner question.

The report is kept at `/tmp/codex-rbt104/a5_runcheck1_report.md`.

**A5's sub-step is closed.** A5 is `NOT_KEPT`.

### RBT-104 close (2026-12-09)

All five add-ons, A1 to A5, were tested one at a time under policy V8 §9,
and none was kept:

| Add-on | Spec | Run | Keep decision | Closed |
| --- | --- | --- | --- | --- |
| A1, the futures-basis haircut | `A1_FUTURES_BASIS_HAIRCUT_V1` | `rbt104_a1_v1` at `65055f6` (private `3a17a58`) | `NOT_KEPT` | 2026-12-05 |
| A2, the funding-extreme haircut | `A2_FUNDING_EXTREME_HAIRCUT_V1` | `rbt104_a2_v1` at `5a9e8c9` (private `7428d25`) | `NOT_KEPT` | 2026-12-07 |
| A3, the ETF-outflow haircut | `A3_ETF_OUTFLOW_HAIRCUT_V1` | `rbt104_a3_v1` at `f2e70f3` (private `4b62b09`) | `NOT_KEPT` | 2026-12-08 |
| A4, the distant emergency stop | `A4_DISTANT_EMERGENCY_STOP_V1` | `rbt104_a4_v1` at `612e3cc` (private `0823656`) | `NOT_KEPT` | 2026-12-09 |
| A5, adding to winners in place of volatility sizing | `A5_PYRAMID_SIZING_V1` | `rbt104_a5_v1` at `2796d25` (private `2f603af`) | `NOT_KEPT` | 2026-12-09 |

**The acceptance criteria:**
- **Spec first.** Each add-on's form and values were approved by the
  owner before any of its results existed. Each spec was written, hashed
  and independently reviewed before its code, and its sha256 entered the
  ledger with its configuration before its first run.
- **Drop-out on missing input.** A1 to A3 give `q = 1` when their input is
  missing, stale or undefined, and never block a decision; their tests
  show it. A4 and A5 read only the core's own inputs, which exist at every
  decision, so they never drop out (their specs' §5, reviewed).
- **The comparison.** Each add-on was compared with the current baseline,
  the frozen core alone, since none was kept, on three venues × three
  rungs over its comparison span.
- **The keep decision** applied V8 §9 mechanically, and each was recorded,
  and its run independently checked, before the next add-on's spec.
- **Privacy.** Each plan has a private report and a value-free public
  index, both reproduced byte for byte; only each keep word and the
  criterion are public.

**The ledger** holds twelve trials: RBT-103's seven and `CORE_A1` to
`CORE_A5`. Every add-on's code and run were independently reviewed, and
its Implementation Notes are current.

**The candidate** that RBT-105 evaluates and freezes is therefore the
frozen core alone: `swing_v2.0` at Rulebook v2.0's values, with no add-on
identifier appended (Rulebook v2.0 §14).

**RBT-104 is DONE.** RBT-105 is READY. Before its freeze it needs the
owner's rulings on the holdout classification rule and on the CR1
property of RBT-006's freeze writer, and its go/no-go is evaluated on the
candidate (V8 §10).

## RBT-105 — `FREEZE_TREND_CORE_AND_PREREGISTER_V1`

**Status:** `DONE (2026-12-11) — the freeze rbt105_freeze_v1 made before any 2026 observation, at code 0351834 by trend_launch.sh, public record sha256 300bdbda…d61a, private 891227a, reproduced by verify-freeze; its independent check PASS WITH NON-BLOCKING FINDINGS (one P3, clarified in the docs); code review: review 1 and re-reviews 1-5 with their fixes, the focused check PASS; owner rulings on the classification, CR1, the gate, the holdout code, the binding and the inputs' completeness; last full suite 9,627 passed, 0 failed (4f7319c)`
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

### RBT-105 owner rulings (2026-12-09)

Before any RBT-105 code, the owner chose the recommended option on each of
three questions:
1. **The holdout classification rule (V8 §11)** is the go/no-go's test on
   the holdout. Over the holdout, `2026-01-01 00:00` to the holdout run's
   end, at the `base` rung, the frozen candidate's Calmar (Rulebook v2.0
   §18) is compared with B2's, volatility-scaled buy-and-hold, on each
   venue:
   - **supportive** when the candidate's Calmar is higher than B2's on
     all three venues;
   - **contradictory** when it is lower on all three;
   - **inconclusive** otherwise: the venues split, a tie, or a Calmar
     undefined on any venue, for example when the candidate holds no
     position and so has no drawdown.
2. **CR1: fixed by the V2 publisher.** The freeze is written through EPIC Y
   V2's publisher, `trend_publish`, which carries the reviewed CR1 to CR7
   fixes: both directories are checked again before the first write and at
   the end. RBT-006's freeze writer, a frozen V1 module, is not used or
   changed. This departs from V8 §11's wording that the freeze uses
   RBT-006's writer, by this ruling, which §11 allows ("accept that
   property or fix it, by an owner ruling").
3. **The candidate's go/no-go (V8 §10, the second application)** is
   RBT-103's GO, recorded for the identical candidate: no add-on was kept,
   so the candidate is RBT-103's core, with the same code path, parameters,
   data and window. RBT-105 records that GO, citing the stored plan
   `rbt103_dev_v1` and its report, and checks the identity (the spec
   hashes, the dataset and the decision path's code) rather than rerunning
   the plan.

**A fourth ruling (2026-12-09): RBT-105 writes and freezes the holdout
run's code.** The owner chose the recommended option. RBT-105 implements
the whole holdout run (the replay continuing the development window
through `2026-06-30 23:00`, the metrics from `2026-01-01 00:00`, and the
classification by the rule above), tests it on synthetic data with the
RBT-001 guard still shut, and has it independently reviewed. The freeze
binds that commit, so everything that will compute and classify the
holdout result is fixed before any 2026 observation exists. RBT-106 then
only lifts the guard in its own reviewed commit, collects the data, runs
once and records.

### RBT-105 Implementation Notes (the code, before the freeze)

*These notes record the first implementation, `e3944a2`. Code review 1
found defects. "RBT-105 review 1 fixes", below, records the code as it now
stands and supersedes these notes where they differ: the loader, the
guard's reach, the holdout metrics, the freeze's checks and its binding,
and the mutation account.*

**What was built (2026-12-09, `e3944a2`).** As the owner ruled, RBT-105
writes the holdout run's code and the freeze, so everything that will
compute and classify the holdout result is fixed before any 2026
observation exists. All of it is in `trend_runner.py`, as additive code;
no new production module was made, so RBT-007's frozen-code guard and
RBT-007A's loaded-owner check stay unchanged. No owner, frozen EPIC Y V1
module, configuration, `data/` or `research_artifacts/` file changed, and
the decision owner and the engine are untouched.

**The window (V8 §12).** Every run replays from the data window's start.
A run on the holdout window, `HOLDOUT_WINDOW` (`2026-01-01 00:00` to
`2026-07-01 00:00`), therefore continues the development window's days
through the holdout's: its warm-up is the development window, and its
sub-rule states and holding carry in. `run_days` gives a run's decision
days, 2,373 on the holdout window. The planned ledger names a holdout
plan's window; a plan on the data window names none, so its bytes and its
structural checks are exactly as before (`manifest_window`).

**The holdout plan (`run --plan-kind HOLDOUT`).**
- **Its runs.** 18: on each venue and rung, the frozen candidate, `CORE`,
  the core alone since no add-on was kept, then `B2`, the classification's
  comparison. Both have the frozen specs, so the holdout adds no trial.
- **Its inputs.** The frozen development bars, continued on each venue by
  its holdout input file in the store,
  `research_backtest_v2/holdout_inputs/<series>.json.gz`: the venue's `1h`
  series in the frozen dataset's own encoding (`input_file_bytes`,
  deterministic gzip), which RBT-106 writes through the RBT-003 path. The
  loader refuses a missing or non-gzip file, any non-canonical bytes (the
  codec's own check), a bar outside the holdout window, and a bar of
  another series than the venue's, by the series' identity fields, which
  the codec does not check. Each file's sha256 joins the plan's dataset
  identity.
- **The guard.** `run` and `verify` of the holdout plan refuse before
  anything is read or written while `HOLDOUT_OPENING_AUTHORIZED` is false,
  and the engine's replay refuses the holdout window again. RBT-106 lifts
  the guard in its own reviewed commit.
- **Its public index** names the holdout as spent.

**The holdout report (`report` of the holdout plan).** From the stored
results alone, like every report:
- each run's counts and metrics over its whole replay;
- the candidate and B2 compared on every venue and rung over the holdout:
  each run's Calmar from `2026-01-01 00:00`, its day-end NAV marked there,
  to the run's end, and whether the candidate's is higher, lower, tied,
  undefined or missing;
- **the classification**, by the owner's rule: `SUPPORTIVE` when higher on
  all three venues at `base`, `CONTRADICTORY` when lower on all three,
  `INCONCLUSIVE` otherwise;
- its public index is value-free and names no label, as the add-ons'
  indexes name no keep word.

**The freeze (`freeze`, `verify-freeze`; V8 §11).** A value-free record,
written through the V2 publisher as the owner ruled for CR1: privately in
the store, `research_backtest_v2/freezes/<id>/freeze.json`, and publicly as
`<id>.json` with `<id>.sha256`. It refuses:
- once the guard is lifted or any holdout input is in the store: it comes
  before any 2026 observation;
- unless the store holds exactly one finished development plan and one
  finished plan of each add-on, and no holdout plan;
- unless each plan's report is the one its public report index names;
- unless the development report's go/no-go is `GO`, the gate recorded for
  the identical candidate (owner ruling);
- if any add-on was kept: this freeze binds the core alone;
- unless every plan read the frozen dataset and every core entry has the
  frozen core's spec hash;
- **unless every completed core run's engine record is the same in every
  plan** on its venue and rung: the identity check the owner's ruling asks
  for, which shows the code each plan ran gave the identical core.

It binds the code commit, the Rulebook v2.0 and policy V8 digests, the
candidate and its spec hash, the gate and the identity check's digests,
each add-on's spec and keep word, the dataset identity, each plan's
planned, completed, index and report digests with the trial count, the
holdout window, plan, inputs and steps, the classification rule, and the
publisher ruling. `verify-freeze` recomputes it in a fresh process and
compares it, privately and publicly, byte for byte.

**Readings the rulings leave to the implementation.**
1. **B2 runs in the holdout plan** on every rung, though only `base`
   classifies: the plan is the development plan's pairing, on three venues
   and three rungs as V8 §12 asks.
2. **The holdout's evidence status** is its own: the preregistered single
   evaluation, non-certifying, after which the holdout is spent.
3. **The label stays private** in the report, with only the rule public in
   the freeze, as each keep word was; whether to publish it is for RBT-106.
4. **The existing reports already guard the identity:** a ledger whose
   core results disagree between plans is refused by every report, so a
   differing core cannot even be reported. The freeze checks the engine
   records themselves all the same.

**Tests.** 20 new tests in `test_research_backtest_trend_freeze.py`, all
synthetic. The guard is lifted only inside a test, by monkeypatch, for
bars dated in 2026 made up for it; the repository's guard stays shut. They
cover:
- the holdout plan, its window, its days, and the frozen specs;
- the planned ledger naming only the holdout plan's window, and its
  refusals;
- the identity joined by the holdout inputs only when read;
- the guard refusing the plan, the loader and the engine;
- the loader's continuation and its refusals, each;
- a holdout plan run on synthetic bars through 2026-06-30, its structural
  checks and its public index;
- the classification's three labels, with a tie, a split, an undefined
  Calmar and a missing result;
- `run`, `verify`, `report` and `verify-report` of a holdout plan, refused
  with the guard shut and reproduced with it lifted, with a value-free
  index;
- the freeze's record, each refusal, and `freeze` and `verify-freeze`
  through the command line, written once and reproduced.

**Mutation testing.** 34 mutants: the window's days, the ledger's window,
`manifest_window`, the run's window, the checks' days, the plan kind's
window and the identity; the plan's order and B2; the guard; the loader's
window, identity, digest and continuation; the classification's start,
tie and labels; the report's plan check and the index's holdout status;
the freeze's guard and input checks, gate, keep word, identity check,
dataset, core spec, report digest, finished plans and plan kinds, the
command line's refusal to rewrite, `verify-freeze`'s digest file and the
record. The tests kill all 33 behavior-changing mutants, and the control
passes. The last, `run`'s own early guard check, survives as expected: the
loader checks the guard again before reading anything.

**No result changes.** Under `5ef0241`, the code before RBT-105, and under
this code, 665 digests are byte-identical: the development plan on the
eight synthetic datasets, A1's to A5's synthetic plans with their reports
and indexes, and the planned ledgers of the real development and A1 to A5
plans.

**Validation (2026-12-09).**
- **The trend test modules** hold 358 tests, 20 of them RBT-105's. All
  pass.
- **RBT-007's frozen-code guard and RBT-007A's loaded-owner check** pass.
- **The full suite** at `5a29df9`, the commit of these notes: 9,602
  passed, 3 skipped, 1 xfailed and 0 failed in 6,642.46s. That is the
  9,582 of A5's suite plus the 20 new tests. The xfail is the frozen
  owner's known P2 defect, as before.
- `compileall` and `git diff --check` pass.
- **Nothing ran on real data,** and no 2026 observation exists: the
  holdout stays NOT COLLECTED.

**How the freeze goes (after the code review).** On the owner's PC, at the
reviewed commit, with no uncommitted tracked change, launched by
`btc_predictor/research_backtest/trend_launch.sh`, so that no code from
elsewhere can run and every module runs from its source (re-reviews N1, S1,
S2 and T1, review 5): `btc_predictor/research_backtest/trend_launch.sh
freeze --store ~/backtest_evidence_v2_runs --plan-id rbt105_freeze_v1
--ticket RBT-105`, then `verify-freeze` the same way. The store is given
as an absolute path. The public record and its digest
are then committed, and the private copy goes to the private repository's
main branch.

### RBT-105 code review 1 (2026-12-09): FAIL

An independent Codex xHigh review of `5ef0241..30ac145` (the code
`e3944a2`, the notes `5a29df9`, the suite record `30ac145`). It ran
report-only, with synthetic data and no real-data exposure. It confirmed
the classification, the continuous replay, the value-free indexes, the
freeze's V8 §11 fields, and that the existing plans' bytes and checks are
unchanged. It ran a full-size synthetic holdout plan (18 runs × 2,373
decision days) in 55 s. Its findings, all CONFIRMED:

| Id | Severity | Finding |
| --- | --- | --- |
| F1 | P1 | The holdout loader passes the input rows to the engine as stored. The development bars are the replay copies that `replay_inputs` makes, with `ingested_at` set to the bar's close boundary. Rows written through the RBT-003 path keep their bulk ingestion time, so the engine would refuse every holdout run. |
| F2 | P1 | The freeze trusts each report's GO or keep word once the report matches its public index. It does not check that the report still describes the stored ledger, nor the plan files against their public index. A changed private result, with its private digest chain updated, would still be frozen as GO. |
| F3 | P1 | The holdout run does not read the freeze. It accepts any code commit and any warm-up dataset, and a second holdout plan under another id. Nothing binds the run to the frozen code while RBT-106's own commit lifts the guard. |
| F4 | P1 | With the guard shut, `verify` reads holdout results before refusing, and `report` and `verify-report` of a holdout plan read and classify them. |
| F5 | P2 | Only the comparison's Calmar spans the holdout. Each run's metrics in the holdout report still start at its trading start, so the other §18 metrics do not cover the holdout span that V8 §12 sets. |
| F6 | P3 | The loader checks the canonical JSON but not the deterministic gzip, so a file compressed another way is accepted. |
| F7 | P3 | The mutant recorded as equivalent, `run`'s early guard check, is not equivalent: without it the frozen dataset is read before the refusal. |
| F8 | P3 | The holdout plan's public index keeps the development evidence wording. |

Owner questions it raised:
1. How should the holdout inputs show they are complete, with real gaps
   kept as Rulebook v2.0 §12 keeps them, as against an incomplete export?
2. What mechanism binds the frozen computation's commit to RBT-106's own
   commit, which lifts the guard?

**Disposition.** F1, F2 and F4-F8 are fixed within the existing authority
as distinct commits. F3's binding and question 1 go to the owner. RBT-105
stays IN_PROGRESS, and the freeze waits for the fixes and a re-review.

### RBT-105 owner rulings on code review 1 (2026-12-09)

1. **The holdout run's binding to the frozen code (F3): frozen sources,
   guard aside.**
   - The freeze records the sha256 of every btc_predictor source file.
   - The holdout run, its `verify` and its `report` refuse unless every
     btc_predictor module the process loads matches its frozen digest,
     and no module outside the record is loaded.
   - `replay_inputs.py` may differ only in the guard line,
     `HOLDOUT_OPENING_AUTHORIZED`.
   - RBT-106's collection code must therefore not be loaded by the run:
     it goes in new modules, or it is reverted before the run.
   - In addition, the run reads the freeze. It checks the freeze's dataset
     identity, holdout plan and classification rule. It runs only under
     the one holdout plan id the freeze names, and it refuses a second
     holdout plan.
2. **The holdout inputs' completeness: ends present, no 24-hour hole.**
   - Each venue's file must hold `2026-01-01 00:00` and
     `2026-06-30 23:00`, with no run of 24 or more missing hours.
   - Shorter gaps are kept, as Rulebook v2.0 §12 keeps them.
   - Each venue's gap spans go into the plan's identity and the report,
     as the dataset index records the development window's gaps.
   - A day-long hole blocks the holdout until the owner rules.

### RBT-105 review 1 fixes (2026-12-09)

*Re-review 1 found the binding and the guard's reach still incomplete.
"RBT-105 re-review 1 fixes", below, supersedes this section on the binding's
scope (the tests included), on execution from source, and on how a holdout
plan is known.*

Each fix is its own commit, after the owner's rulings (`01a7bc2`):

| Finding | Commits | Fix |
| --- | --- | --- |
| F1, F6 and the completeness ruling | `3a560b3` | The holdout rows become replay bars through `replay_inputs`' own conversion. Each input must be exactly its deterministic gzip. Each venue holds both ends and no 24-hour hole, and each input's coverage joins the identity. |
| F2 | `ea64ac5` | Before the freeze reads any report's word, it checks each plan's files against the plan's public index and makes the report again from the stored ledger. |
| F4 | `29bef04`, `408abb3` | No holdout result or report is read while the guard is shut. |
| F3 | `700738e`, `d5e7c0f` | The holdout run is bound to the freeze and its frozen sources, the guard line aside, and runs once under the plan id the freeze names. |
| F5 | `d0b3fea` | A holdout run's §18 metrics span the holdout. |
| F7, F8 | `79b43b9` | A dataset-read trap tests `run`'s own guard check. The holdout plan's index names the holdout's evidence status. |

**The code as it now stands.** It supersedes the first notes where they
differ.
- **The holdout inputs.**
  - **The bytes.** Each venue's file must be exactly the deterministic gzip
    (`backfill_run.deterministic_gzip`) of the canonical bytes
    `parse_input_file` accepts.
  - **The rows.** They must be the venue's series and lie in the holdout
    window.
  - **The conversion.** The rows become replay bars through
    `replay_inputs._replay_bar_series`, exactly as the development bars
    were made. Each bar is available at its close boundary, with that
    owner's checks (admitted window, owner record, decimals, venue, no
    duplicate, the BTC-180 bar contract). The stored ingestion time stays
    only in the file the digest binds. Rows stored with a bulk ingestion
    time, as the RBT-003 path stores them, therefore run, and the tests'
    rows carry one.
  - **Completeness (owner ruling).** Each venue must hold `2026-01-01 00:00`
    and `2026-06-30 23:00`, with no run of 24 or more missing hours.
    Shorter gaps are kept.
  - **The identity.** Each input's file, sha256 and coverage join the
    plan's identity as `holdout_inputs`. The coverage is
    `replay_inputs._bar_series_summary`, with its gap spans: the summary the
    dataset index records for the development window. It is value-free:
    the series identity, a count, the first and last hour, and the missing
    hours.
- **The guard's reach (F4).** The ledger reader, which every reader of a
  plan's entries or results comes through, refuses a holdout plan while
  the guard is shut, having read only its planned file. The holdout report
  refuses before reading anything. `report` and `verify-report` refuse a
  holdout plan before its stored report is read. The freeze names a
  holdout plan in the store from its planned file alone and refuses it.
- **The holdout metrics (F5).** A holdout run's result measures every §18
  metric over the holdout. The span runs from `2026-01-01 00:00`, its
  day-end NAV marked there, to the run's end, with its carried-in episodes,
  as Rulebook v2.0 §18 defines a span's (`trend_metrics.span_metrics`). The
  structural check requires that span. The holdout report's per-run
  metrics and half-year results are therefore the holdout's. Its counts
  (decisions, fills, incomplete days, lapsed orders) stay over the whole
  replay. Data-window runs are measured from their trading start, as
  before.
- **The freeze's checks (F2).** Before it reads a report's GO or keep word,
  the freeze checks two things for each plan:
  - its stored files are exactly the files its public index names, byte
    for byte;
  - its report is made again, byte for byte, from the stored ledger, with
    the ticket, code commit and ledger snapshot the report names.

  A result changed since its plan was published is not frozen, even with
  its private digest chain made to agree. Nor is a report its ledger no
  longer gives.
- **The binding to the frozen code (F3, owner ruling).**
  - **What the freeze records.** The sha256 of every file of the
    `btc_predictor` package but the tests', 229 files, with the guard line
    as shut. It also records the guard's file and line and the one holdout
    plan id, `rbt106_holdout_v1`. The freeze itself is the one freeze,
    `rbt105_freeze_v1`: `freeze` refuses another id.
  - **What `run`, `verify` and `report` check.** Before anything else is
    read:
    - the freeze's public record, its digest file and its private copy
      agree byte for byte;
    - it freezes this candidate, holdout plan, plan id, window and
      classification rule;
    - the warm-up dataset is the one it binds;
    - every loaded `btc_predictor` module, the tests' aside, is its frozen
      source, byte for byte, with only `replay_inputs.py`'s line
      `HOLDOUT_OPENING_AUTHORIZED = False` lifted to `True`;
    - no module outside the freeze is loaded;
    - every other file it names is its frozen file.

    `run` and `verify` check the sources again after the runs, before the
    plan is closed or its index published.
  - **The plan's identity** carries the freeze's id and digest. `report`
    refuses a plan bound to another freeze.
  - **One evaluation.** The holdout runs only under the plan id the freeze
    names. A published holdout plan index refuses any rerun, with or
    without the plan's store copy, and an existing plan directory refuses
    one too.
- **The indexes (F8).** A holdout plan's public index names
  `HOLDOUT_EVIDENCE`. Data-window plans' indexes are exactly as before.

**Readings the rulings leave to the implementation.**
1. **The source record covers every file under `btc_predictor/` but the
   tests'**, including the strategy configuration,
   `config/strategy/default.toml`, which a run reads. Non-Python files are
   checked whole, since reading them cannot be traced as loading a module
   can. RBT-106 may therefore change no module the run loads and no
   non-Python file under `btc_predictor/`, the guard line aside. The
   RBT-003 path's window bounds are module constants in
   `backfill_sources.py`, which the runner loads. So RBT-106's collection
   code goes in new modules the run never loads, or is reverted before the
   run, as the ruling says.
2. **The ids are fixed in the code:** the freeze `rbt105_freeze_v1` and the
   holdout plan `rbt106_holdout_v1`. The run reads the one, and the freeze
   names the other.
3. **A run stopped before its index is published** leaves its plan
   directory, which refuses a rerun, as for any plan. A full-size
   synthetic holdout plan runs in about a minute. If it ever stopped, the
   holdout would need an owner ruling.
4. **Two private `replay_inputs` functions** are called, never changed:
   `_replay_bar_series` and `_bar_series_summary`. They are the owner of
   the development bars' conversion and of the dataset index's coverage.
   The module is frozen V1 code.
5. **The gap spans are public,** in the holdout plan's public index, as the
   dataset index publishes the development window's: missing hours, never
   a price.

**Tests.** 32 in `test_research_backtest_trend_freeze.py`, 12 added by the
fixes. They cover:
- bulk-ingested inputs through loading, running, verifying and reporting;
- the deterministic gzip;
- both ends, the 24-hour hole, and a kept 23-hour gap with its recorded
  spans;
- a result changed with its private chain made to agree, a stray file, and
  a report its ledger no longer gives;
- read traps showing no holdout result or report is read while the guard
  is shut, by the ledger reader, the report, the freeze and the command
  line;
- no freeze, another plan id, disagreeing freeze copies, a freeze of
  another candidate, plan, window, rule or warm-up, a changed or missing
  module, a changed non-Python file, and modules loaded from elsewhere;
- the guard-line normalization;
- a module loaded mid-run, for `run` and `verify`;
- the second evaluation, and a report bound to another freeze;
- the holdout-span metrics and half-years;
- the index wording;
- a dataset-read trap for `run`'s guard check.

**Mutation testing, round 2.** 69 mutants across all of RBT-105's code,
including every fix:
- the loader's conversion, gzip, ends, gap bound (22 and 24), coverage
  and digest;
- the guard at each reader;
- the freeze's plan-file and report checks;
- the binding: the freeze copies, record, sources, modules, non-Python
  files, guard-line normalization, warm-up, plan id, spent check, end
  checks, freeze id and report binding;
- the holdout-span metrics and their check;
- the evidence wording;
- `run`'s early guard check.

The tests kill all 69, and the control passes. The first round's claimed
equivalent, `run`'s early guard check, is now killed (F7). One mutant
first survived: removing the holdout report's own guard check, since the
ledger reader refused after the planned file anyway. The test now holds
the report to reading nothing at all, and that mutant is killed.

**No result changes.** Under `5ef0241` and under these fixes, the same 665
digests are byte-identical: the development plan on the eight synthetic
datasets, A1's to A5's synthetic plans with their reports and indexes,
and the planned ledgers of the real development and A1 to A5 plans.

**Validation (2026-12-09).**
- **The twelve trend test modules:** 370 tests, all pass.
- **RBT-007's frozen-code guard and RBT-007A's loaded-owner check** pass.
- `compileall` and `git diff --check` pass.
- **The full suite** at `464760b`, the commit of these notes: 9,614
  passed, 3 skipped, 1 xfailed and 0 failed in 6,636.03s. That is the
  first suite's 9,602 plus the 12 new tests, with the known xfail.
- **Nothing ran on real data,** and no 2026 observation exists: the
  holdout stays NOT COLLECTED.

### RBT-105 code re-review 1 (2026-12-09): FAIL

The Codex xHigh re-review of `30ac145..57b248f`, report-only, with
synthetic data and no real-data exposure.

**Closed:** F1, F2 and F5-F8. Each fix closes its finding, and its
regression test fails without it. The re-review also found:
- the data-window plans' bytes and checks unchanged;
- the six synthetic reports reproduced through the freeze's new re-making;
- the completeness ruling implemented exactly;
- the guard-line normalization exact;
- RBT-106's collection path workable.

**Still partly open:** F3 and F4, by these findings, all CONFIRMED:

| Id | Severity | Finding |
| --- | --- | --- |
| N1 | P1 | The source check hashes each module's file, but a module can run from cached bytecode instead. A valid `__pycache__` file with different code, beside an unchanged source, passes both checks and runs. |
| N2 | P1 | `verify` reads a holdout plan's results before it checks the freeze and the loaded sources. |
| N3 | P1 | The ledger reader knows a holdout plan only by the window its manifest names. A holdout ledger whose window was removed, with its private digest chain made to agree, is read while the guard is shut. |
| N4 | P2 | `verify-report` lacks the source check after re-making the report, which `report` has. |
| N5 | P2 | The record and the check leave out the tests, so a module named under `btc_predictor.tests` and loaded from elsewhere passes. The owner's ruling names no such exception. |

**Disposition.** These are fixed within the rulings as they stand, as
distinct commits. N5 is fixed by the ruling's own scope: the record and
the check cover every `btc_predictor` file and module, the tests
included. RBT-105 stays IN_PROGRESS, and the freeze waits for the fixes
and a second re-review.

### RBT-105 re-review 1 fixes (2026-12-09)

Within the owner's rulings as they stand, each its own commit:

| Finding | Commits | Fix |
| --- | --- | --- |
| N2, N3 | `865402a` | A holdout plan is known from its planned file alone, by any of three marks, and checked before any result is read. |
| N4, N5 | `870d108`, `c30ac39` | `verify-report` checks the sources after re-making the report. The binding covers the whole package, the tests included, with no exception by name. |
| N1 | `5092489` | The binding requires every module to have run from its source, never from cached bytecode. |

**The code as it now stands.** It supersedes the earlier notes where they
differ.
- **How a holdout plan is known (N3).** A planned ledger bears three marks
  of the holdout plan: its manifest names a window, which a data-window plan
  never does; its entries are the holdout plan's; its id is
  `rbt106_holdout_v1`.
  - Any mark refuses the ledger while the guard is shut, before anything
    but its planned file is read.
  - With the guard lifted, a ledger bearing some marks but not all, or a
    window other than the holdout's, is refused.
  - The ledger reader, `verify`, `report`, `verify-report` and the freeze
    all decide by these marks. A holdout ledger whose window was removed,
    with its private bindings made to agree, is therefore refused.
- **The order of the checks (N2, N4).** `verify`, `report` and
  `verify-report` know a holdout plan from its planned file alone. They
  check the guard, then the freeze and the loaded sources, before anything
  else of the plan is read. `run`, `verify`, `report` and `verify-report`
  each check the sources again after their work, before publishing or
  answering.
- **The binding's scope (N5).** The owner's ruling names no exception.
  - **The record:** every file of the `btc_predictor` package, the tests
    included: 451 files.
  - **The check:** it exempts no module by its name. A module under the
    tests' name loaded from outside the package is refused. A module loaded
    from the package's directory under another name is checked as its file.
  - **In a real holdout run** no test module is loaded. The test modules a
    pytest process loads must match the record like any other.
- **Execution from source (N1).** Hashing a module's file does not show
  that the module ran it: a valid cached bytecode file with other code
  beside an unchanged source runs in its place. The binding therefore
  first requires:
  - the process writes no bytecode (`-B`);
  - its bytecode cache is a prefix directory that holds nothing
    (`-X pycache_prefix`).

  The interpreter then reads cached bytecode only from that directory,
  never from the `__pycache__` directories, and since nothing is written
  there, nothing was read. So every module ran from the source the check
  hashes. The freeze, `verify-freeze` and the holdout commands are
  launched as `python -B -X pycache_prefix=<a new, empty directory> -m
  btc_predictor.research_backtest.trend_runner`. A plain process is
  refused.

**Readings.**
1. **The source launch stops only the source loader's caches.** The claim
   first written here, that it covers every module, the standard library
   and the installed packages included, was false: other loaders can still
   run bytecode. Re-review 2's R1 found it, and "RBT-105 re-review 2 fix",
   below, corrects it. A process launched so imports the runner in about
   two seconds.
2. **The in-process tests lift the source-launch check,** since pytest runs
   rewritten and cached bytecode. Its own tests use the real check: under
   patched interpreter flags, and in real child processes with a forged
   cache. A forged cache runs in a plain process, which the binding
   refuses. Under the required launch the source runs, and the prefix stays
   empty.
3. **A checker run from forged bytecode** could defeat any check made
   within its own process. The launch itself and the loader check below are
   the defense: under them, no module, the checker included, can come from
   bytecode alone.

**Tests.** 38 in `test_research_backtest_trend_freeze.py`, 6 added by these
fixes. They cover:
- a holdout ledger with its window removed, its bindings made to agree;
- the marks themselves;
- verify and report with a stray module already loaded, behind read traps;
- `report` and `verify-report` with a module loaded while the report is
  made;
- a module under the tests' name from outside, and a module renamed from
  inside the package;
- the source-launch check under patched flags and in real processes with a
  forged cache.

**Mutation testing, round 3.** 86 mutants: round 2's 69, their patterns
updated where the fixes changed the code, and 17 new ones. The new ones
cover:
- each mark;
- the marks' guard and their all-marks rule;
- the freeze's marks check;
- `verify`'s early freeze check;
- the final source checks of `report` and `verify-report`;
- the tests left out of the record or exempted by name;
- modules by location;
- the source-launch check and each of its conditions.

The tests kill all 86, and the control passes.

**No result changes.** Under `5ef0241` and under these fixes, the same 665
digests are byte-identical.

**Validation (2026-12-10).**
- **The twelve trend test modules:** 376 tests, all pass.
- **RBT-007's frozen-code guard and RBT-007A's loaded-owner check** pass.
- `compileall` and `git diff --check` pass.
- **The full suite** at `0b9dc93`, the commit of these notes: 9,620
  passed, 3 skipped, 1 xfailed and 0 failed in 6,682.12s. That is suite
  2's 9,614 plus the 6 new tests, with the known xfail.
- **Nothing ran on real data,** and no 2026 observation exists: the
  holdout stays NOT COLLECTED.

### RBT-105 code re-review 2 (2026-12-10): FAIL

The Codex xHigh second re-review of `57b248f..a20a8f4`, report-only, with
synthetic data and no real-data exposure.

**Closed:** N2-N5. Each fix closes its finding, and its regression test
fails without it. F1, F2 and F4-F8 stay closed, the completeness ruling is
exact, the data-window plans' bytes and checks are unchanged, and RBT-106's
collection path stays workable. No owner question.

**Still open:** N1, as R1, CONFIRMED:

| Id | Severity | Finding |
| --- | --- | --- |
| R1 | P1 | The source launch redirects only the source loader's caches. It does not stop other loaders from running bytecode: a sourceless `.pyc`, or a module from a zip on the import path. The binding checks only the package's modules, so a dependency loaded that way passes. A synthetic zip supplying `decimal` with another rounding mode changed all 18 synthetic holdout results, under the same freeze and planned ledger, with exit 0. The notes' claim that the launch covers the standard library and the installed packages is false. |

The re-review also noted that the check sees the process's state, not its
history. Flags changed and restored at run time, by code already in the
process, cannot be detected afterwards. The zip case does not depend on
that.

**Disposition.** Fixed within the binding as ruled, as a distinct commit.
RBT-105 stays IN_PROGRESS, and the freeze waits for the fix and a third
re-review.

### RBT-105 re-review 2 fix (2026-12-10)

Within the binding as ruled, its own commits: `d9aeafa`, the fix, and
`35aa3f2`, its test.

**R1: every module from its source, an extension or the interpreter.** The
source launch stops only the source loader's caches. Bytecode alone (a
sourceless `.pyc`), or a module in a zip on the import path, could still run
other code for any module, a dependency such as `decimal` among them, which
the package's own check never sees.

The binding therefore now also requires, of every module the process holds,
one of these (`require_source_loaders`):
- **Loaded from a file:** by exactly the source loader or the extension
  loader, with the module's file under one of these roots:
  - the interpreter's standard library and its extensions;
  - the environment's installed packages (`sysconfig`'s stdlib,
    platstdlib, purelib and platlib);
  - the package.

  The module's `__file__` must be that file.
- **Built in:** builtin or frozen into the interpreter.
- **A namespace package** lying under those roots: it runs nothing.
- **Made at run time** with neither a spec nor a file, as Cython,
  `pyexpat` and `typing` make some.

`__main__` must be this runner, launched by `-m`.

**When it is checked.** The freeze, `verify-freeze` and the holdout run
check it first, before anything is read. The binding checks it again
wherever it checks the sources. In this environment a source launch holds
only those loaders and roots: a probe found 663 standard and installed
modules from source, 39 extensions, 61 builtin, 19 frozen, 2 namespace
packages and the package's own 139 modules.

*Re-review 3 found these checks defeatable by code already running in the
process. "RBT-105 re-review 3 fix", below, contains the launch so that none
can be imported, and supersedes the roots taken from `sysconfig`.*

**Readings.**
1. **What the binding trusts:** the interpreter, and its standard library's
   and the environment's own files, as found at the check. They are not
   recorded or pinned by version. It refuses any module loaded from
   anywhere else, or from bytecode alone. Pinning the interpreter's and the
   installed packages' versions would need its own ruling, and none asks
   for it.
2. **The check sees the process's state, not its history.** A flag changed
   and restored at run time could only be changed by code in the process,
   and every module in the process is checked as above.

**Tests.** 41 in `test_research_backtest_trend_freeze.py`, 3 added or
reworked. They cover:
- each loader and place, with modules made from a zip, a sourceless file,
  a file outside, a file without a spec, a namespace package outside, a
  foreign `__main__` and a moved `__file__`;
- real `-m` launches with `decimal` shadowed by bytecode alone or by a zip,
  each refused before anything is read;
- a plain launch, refused;
- the required launch, passing.

A read trap shows that the holdout run, the freeze and `verify-freeze`
check before any read.

**Mutation testing, round 4.** 97 mutants: round 3's 86 and 11 new ones.
The new ones cover:
- each half of the combined check;
- the early checks of the freeze and the holdout run;
- the `__main__` rule;
- spec-less modules with a file;
- builtin and frozen;
- namespace packages;
- the loader types;
- the roots;
- the `__file__` match.

The tests kill all 97, and the control passes.

**No result changes.** Under `5ef0241` and under this fix, the same 665
digests are byte-identical.

**Validation (2026-12-10).**
- **The twelve trend test modules:** 379 tests, all pass.
- **RBT-007's frozen-code guard and RBT-007A's loaded-owner check** pass.
- `compileall` and `git diff --check` pass.
- **The full suite** at `c830c12`, the commit of these notes: 9,623
  passed, 3 skipped, 1 xfailed and 0 failed in 6,680.83s. That is suite
  3's 9,620 plus the 3 new tests, with the known xfail.
- **Nothing ran on real data,** and no 2026 observation exists: the
  holdout stays NOT COLLECTED.

### RBT-105 code re-review 3 (2026-12-10): FAIL

The Codex xHigh third re-review of `a20a8f4..289a769`, report-only, with
synthetic data and no real-data exposure.

**Closed:** R1's direct cases: a sourceless `.pyc`, a zip, an outside file,
a `.pth`-added directory and an extension copied elsewhere are each
refused. F1, F2, F4-F8 and N2-N5 stay closed. The data-window plans' bytes
and checks are unchanged, the completeness ruling is exact, RBT-106's
collection path stays workable, and no strategy, metric or
classification code remains for RBT-106. No owner question.

**Still open:** the executed-source binding (F3 and N1), by two findings,
both CONFIRMED:

| Id | Severity | Finding |
| --- | --- | --- |
| S1 | P1 | The check takes its trusted roots from `sysconfig`, which it imports from the import path before knowing it is the interpreter's. A shadowing `sysconfig` that names its own directory trusted, with a `decimal` beside it changing the rounding, passed. A synthetic holdout plan then published 18 changed results under the same freeze and planned ledger. |
| S2 | P1 | Several things in the process were trusted although code in the process could change them: a module's `__spec__` and `__file__`, its loader's type, and `sys.modules`. Each counterexample passed: a zip module given stdlib metadata; an invented module claiming to be builtin; a finder handing out an exact source loader whose instance runs other code for `trend_core`; and a foreign `decimal` removed from `sys.modules` after the core had used it. |

**Disposition.** Fixed within the binding as ruled, as distinct commits.
RBT-105 stays IN_PROGRESS, and the freeze waits for the fix and a fourth
re-review.

### RBT-105 re-review 3 fix (2026-12-10)

Within the binding as ruled, its own commits: `b68968c`, the fix, and
`d51ac68` and `1ced42e`, tests.

**S1 and S2: a contained launch.** A check made in a process can be
defeated by code already running in it: a shadowed `sysconfig` naming its
own directory trusted (S1), or altered module metadata, a false builtin
claim, a finder's altered loader, or a module removed after use (S2). The
defense is that no such code can be imported at all.

**The launch.** The freeze, `verify-freeze` and the holdout commands are
launched as `python -I -B -X pycache_prefix=<a new, empty directory> -m
btc_predictor.research_backtest.trend_runner`. Isolated mode (`-I`)
ignores every `PYTHON*` environment variable and the user site, and puts
neither the working directory nor a script's directory on the import path.
The package is imported through the environment's editable install, whose
finder maps only `btc_predictor` to the repository.

**The containment check, before the others (`require_contained_launch`).**
It requires:
- the isolation flags (isolated, ignore environment, no user site, safe
  path);
- an import path holding only the interpreter's standard library and
  extensions and the environment's installed packages, plus the editable
  install's hook entry. These come from the interpreter's own prefixes and
  version (`interpreter_roots`), never from `sysconfig` or any other module
  on the import path.
- finders, path hooks and cached finders that are the interpreter's,
  frozen or builtin, or the environment's, by the module defining each.

**The module check (R1), tightened (S2).** A module claiming to be builtin
or frozen must be. A source or extension loader must be unaltered: its
instance holds only its name and path, and the path is the module's file.
Its roots are `interpreter_roots` and the package.

**Readings.**
1. **What the binding establishes:** under the contained launch, no code
   but the interpreter's, its standard library's, the environment's
   installed packages' (with what their `.pth` files and the editable
   finder install) and the package's can be imported into the process. Each
   module is checked as R1 asks, and the package's files byte for byte.
2. **What it trusts:** the interpreter and those files of the standard
   library and the environment, as found, unpinned. Code there could defeat
   any check made in the process. Pinning them would need its own ruling;
   none asks for it.
3. **The checks read the process's own state** (flags, import path,
   modules and their metadata). Under the contained launch only trusted
   code could have changed it.
4. **In a real launch the editable finder imports the repository's
   package.** So the mutation harness's copies are exercised by the
   in-process tests, not by the real launches. The in-process tests cover
   each check, and each of the three parts of the combined check.

**Tests.** 43 in `test_research_backtest_trend_freeze.py`, 2 new and 2
reworked. They cover:
- real launches: a plain one, one without `-I` with a zip on
  `PYTHONPATH`, and one without the bytecode flags, each refused;
- contained launches with a forged `decimal` by zip or bytecode alone on
  `PYTHONPATH`, and a shadowing `sysconfig` and `decimal` in the working
  directory, none of which reaches the process, which passes;
- the containment check under each missing flag, an extra import path
  entry (a directory, the working directory, the repository), a foreign
  finder, hook or cached finder, and a finder from a module falsely
  claiming to be builtin or frozen;
- false builtin and frozen claims, and an altered loader instance;
- the combined check making each of its three checks.

**Mutation testing, round 5.** 112 mutants: round 4's 97, the builtin and
frozen mutant split into its two claims, and 15 new ones. The new ones
cover:
- the combined check's containment part;
- the flags;
- the editable entry;
- the import path;
- finders, hooks and cached finders;
- `_defined_in`'s frozen, builtin and file branches;
- the roots;
- the loader-instance check.

Two first survived: the combined check without its launch part, and
without its loader part. The real launches now import the repository's
package, not the harness's copy, so a composition test was added, and
both are killed. The tests kill all 112, and the control passes.

**No result changes.** Under `5ef0241` and under this fix, the same 665
digests are byte-identical.

**Validation (2026-12-10).**
- **The twelve trend test modules:** 380 tests pass in the chain, and the
  composition test passes; 381 in all.
- **RBT-007's frozen-code guard and RBT-007A's loaded-owner check** pass.
- `compileall` and `git diff --check` pass.
- **The full suite** at `e66245c`, the commit of these notes: 9,625
  passed, 3 skipped, 1 xfailed and 0 failed in 6,687.01s. That is suite
  4's 9,623 plus the 2 new tests, with the known xfail.
- **Nothing ran on real data,** and no 2026 observation exists: the
  holdout stays NOT COLLECTED.

### RBT-105 code re-review 4 (2026-12-10): INCOMPLETE, one finding

The Codex xHigh fourth re-review of `289a769..064b872` ran report-only, with
synthetic data and no real-data exposure. The reviewing service stopped the
session near its end with a content flag, so it wrote no report. Its log
records what it had established. This record takes the results from that
log, and the one finding was reproduced independently.

**Established before it stopped:**
- **S1 and S2, under the contained launch.** Each was excluded or refused:
  - a `decimal` and a `sysconfig` from the working directory, a zip or
    bytecode alone, none of which reached the process;
  - an invented builtin, an altered source loader, a foreign finder, a
    `.pth`-added path and its module, a forced shadowed `sysconfig`, and an
    extension from elsewhere, each refused.
- **Its two history cases** passed only because its own probe admitted
  foreign code into the process after startup. That is code in the
  process, which the notes state the checks cannot see.
- **Data-window parity:** 297 synthetic files and their structural
  decisions were identical across the six plans, and an old report was made
  again.
- **The regression tests:** each of the fourteen checks of the fix
  (composition, flags, path, finders, hooks, cached finders, claims, loader
  instance, roots) failed its regression when removed.

**Finding T1 (P1), CONFIRMED.** The editable install's hook entry on the
import path, `__editable__.<project>.finder.__path_hook__`, is a relative
name. If a directory of that name is in the working directory, the
standard directory finder takes the entry, and code there can be imported
into a contained launch. The containment check passes, because the entry
matches the hook's pattern and the cached finder is the interpreter's.

**Disposition.** Fixed within the binding as ruled, as a distinct commit.
The next review starts a new session. RBT-105 stays IN_PROGRESS, and the
freeze waits for the fix and that review.

### RBT-105 re-review 4 fix (2026-12-10)

Within the binding as ruled, its own commit: `774241c`.

**T1: the editable hook's relative entry.** The editable install's hook
entry on the import path, `__editable__.<project>.finder.__path_hook__`,
is a relative name. If a directory of that name is in the working
directory, the standard directory finder reads that directory, and code
from it can be imported into a contained launch. The containment check now
refuses:
- anything of that name, a directory, a file or a link, in the working
  directory;
- a directory or zip finder cached for the entry, in place of the
  environment's editable finder.

Both are checked wherever the containment is, before anything is read and
again after the runs. A real contained launch from a working directory
holding such a directory is refused before anything is read.

**Tests.** 43 in `test_research_backtest_trend_freeze.py`, 2 extended. The
containment test covers a directory and a file of that name, and a
directory finder cached for the entry. The real-launch test covers a
contained launch from a working directory holding such a directory.

**Mutation testing, round 6.** 115 mutants: round 5's 112, the hook
entry's mutant re-anchored, and 3 new ones. The new ones cover the
name's presence, presence narrowed to a directory, and the cached
finder's type. The tests kill all 115, and the control passes.

**No result changes.** Under `5ef0241` and under this fix, the same 665
digests are byte-identical.

**Validation (2026-12-10).**
- **The twelve trend test modules:** 381 tests, all pass.
- **RBT-007's frozen-code guard and RBT-007A's loaded-owner check** pass.
- `compileall` and `git diff --check` pass.
- **The full suite** at `67dfee7`, the commit of these notes: 9,625
  passed, 3 skipped, 1 xfailed and 0 failed in 6,641.33s (2026-12-11, rerun
  after a restart stopped the first run). The fix extended existing tests,
  so the count is suite 5's.
- **Nothing ran on real data,** and no 2026 observation exists: the
  holdout stays NOT COLLECTED.

### RBT-105 code review 5 (2026-12-11): FAIL, one finding

A new Codex xHigh review session reviewed RBT-105 as a whole, at
`06111e5`, over `5ef0241..06111e5`. It ran report-only, with synthetic data
and no real-data exposure.

**What it found sound:**
- **The holdout computation and classification.** A full-size synthetic
  plan ran 18 runs over 2,373 decision days. Every development NAV prefix
  matched a development-only replay, and the holdout metrics and Calmars
  matched independent recomputation.
- **The freeze record**, with its public-index and ledger checks before any
  word is read.
- **The guard and its three marks.**
- **The binding's parts each,** with every earlier finding closed: F1, F2,
  F4-F8, N1-N5, R1, and the post-import checks of S1, S2 and T1.
- **Twenty-two targeted mutations** each failed a real regression
  assertion.
- **Data-window parity:** 751 byte-identical artifacts and 1,115 identical
  structural decisions against `5ef0241`, with byte-identical report
  re-making for all six plan kinds.
- **The scope:** exactly the four allowed files changed.
- **RBT-106's computation** is fixed, and its collection path is workable.

**The trust it judged acceptable.** It judged trusting the interpreter and
the files of its standard library and of the environment, as found and
unpinned, acceptable under the owner's ruling. Pinning the environment is
an optional owner decision, not a defect.

**Finding (P1), CONFIRMED.** The T1 check runs only after Python has chosen
and imported `btc_predictor`. A directory named like the editable hook's
entry, in the working directory, holding a `btc_predictor` package, is read
by the standard path finder before the editable finder. Its initializer
runs before the runner or any check exists. A harmless marker showed the
initializer ran under the contained launch. The launch alone therefore
does not establish that the checking code is the reviewed package's. The
safe starting conditions must hold before `btc_predictor` is imported:
for example, a trusted launch step that starts Python in a new, empty
working directory. The notes overstated the containment.

**Disposition.** Fixed within the binding as ruled, as a distinct commit,
by a launcher following RBT-007's reviewed `runner_launch.sh`. The next
review resumes this session. RBT-105 stays IN_PROGRESS, and the freeze
waits for the fix and that review.

### RBT-105 review 5 fix (2026-12-11)

Within the binding as ruled, its own commit: `d02bec2`.

**The package read before the check.** A directory named like the editable
hook's relative entry, in the working directory, can supply `btc_predictor`
itself before any of the runner's checks exists. No check made in the
process can prevent that. So the safe starting conditions are set before
Python starts.

**`btc_predictor/research_backtest/trend_launch.sh`** is now the only
supported launch of the freeze, `verify-freeze` and the holdout commands.
It follows RBT-007's reviewed `runner_launch.sh`:
- bash runs privileged from its first line (`-p`): no `BASH_ENV` or `ENV`
  file, no function from the environment, and `SHELLOPTS`, `BASHOPTS`,
  `CDPATH` and `GLOBIGNORE` ignored. Its helpers come from bash's fixed
  standard path. An unprivileged start refuses.
- The environment is cleared to the fixed path, two git variables leaving
  git only the repository's own configuration, and `LANG`, `LC_ALL` and
  `TMPDIR`.
- Python starts isolated (`-I`), writing no bytecode (`-B`), with a new,
  empty private bytecode cache (`-X pycache_prefix`), in a new, empty
  working directory made for the launch. Both directories are removed
  when it ends, whenever the file system allows their removal.
- `TREND_PYTHON` names the interpreter; the default is the repository's
  `.venv312`. The store is given as an absolute path.

**The runner's containment check** now also requires its working directory
to be empty. It replaces the narrower check of the hook entry's name. It
still refuses a directory or zip finder cached for the entry.

**Readings.**
1. **The launch is the defense against what runs before the runner,** as
   with RBT-007's launcher. The runner's own checks catch a launch made
   another way; code that ran before them could defeat them.
2. **Dynamic-loader variables such as `LD_PRELOAD`** act on any program
   before its first line; no launcher can control them. RBT-007's launcher
   states the same.
3. **The trust stays as review 5 judged it acceptable:** the interpreter
   and the files of its standard library and of the environment, as found
   and unpinned, and now the launcher, whose file the freeze records.

**Tests.** 44 in `test_research_backtest_trend_freeze.py`.
- **New:** real launches. A planted package runs when Python starts in its
  directory, and never runs when `trend_launch.sh` starts from that
  directory. The launcher's run passes the source checks and leaves no
  directory behind. An unprivileged start refuses.
- **Reworked:**
  - contained launches pass only from an empty working directory, and a
    working directory holding anything is refused;
  - the containment check refuses a working directory holding the hook's
    name, holding a file, or gone.

**Mutation testing, round 7.** The restart of 2026-12-11 removed the
earlier rounds' harness, so this round was rebuilt and targets the code the
fix and the last three fixes touched. 28 mutants cover:
- the containment check: each part, the empty working directory and its
  unreadable case, the editable entry, the path, finders, hooks and cached
  finders, the editable entry's cached finder, `_defined_in`'s branches and
  the roots;
- the combined check's three parts;
- the source launch;
- the loader checks: `__main__`, the loader type, the loader instance, and
  the builtin and frozen claims;
- `trend_launch.sh` itself: its change of directory, `-I`, `-B`, the
  privileged start and the removal of its directories.

The tests kill all 28, and the control passes. The earlier rounds' mutants
target code this fix did not change, and the tests that killed them are
unchanged or extended.

**No result changes.** Under `5ef0241` and under this fix, 303 digests are
byte-identical, by a parity probe rebuilt after the restart:
- the development plan and A1's to A5's small synthetic plans, with every
  file each writes, its public index, its report and its report index;
- the planned ledgers of the real development and A1 to A5 plans.

**Validation (2026-12-11).**
- **The twelve trend test modules:** 382 tests, all pass.
- **RBT-007's frozen-code guard and RBT-007A's loaded-owner check** pass.
- `compileall`, `bash -n` of the launcher and `git diff --check` pass.
- **The full suite** at `48cd616`, the commit of these notes: 9,626
  passed, 3 skipped, 1 xfailed and 0 failed in 6,898.49s. That is suite
  6's 9,625 plus the new launcher test, with the known xfail.
- **Nothing ran on real data,** and no 2026 observation exists: the
  holdout stays NOT COLLECTED.

### RBT-105 code re-review 5 (2026-12-11): PASS WITH NON-BLOCKING FINDINGS

The Codex xHigh re-review of `06111e5..6402133`, in review 5's session,
report-only, with synthetic data and no real-data exposure.

**Review 5's P1 is closed.** A conflicting package in the working
directory ran when Python started there, and stayed unrun when
`trend_launch.sh` started from the same directory. The runner then passed
its source checks. The regression fails without the launcher's change of
directory.

**Also found sound:**
- **The launcher, against RBT-007's.** Each difference is sound:
  - it keeps `site` for the editable install, under the stated trust;
  - it makes a separate working directory;
  - it launches by `-m`;
  - it takes the interpreter from `TREND_PYTHON`;
  - the store must be given as an absolute path.

  An environment probe showed that a startup file named by `BASH_ENV` or
  `ENV` stays unrun and the child gets exactly the documented environment.
- **Unchanged since review 5:** everything else. Only
  `require_contained_launch` changed.
- **Tests:** all 382 trend tests pass.
- **Earlier findings:** F1-F8, N1-N5, R1, S1, S2 and T1 are closed under
  the supported launch and the stated trust.
- **Parity:** 303 byte-identical artifacts and 435 identical structural
  decisions against `5ef0241`.
- **The record:** it holds 452 files, the launcher's among them, and a
  changed launcher is refused.
- **Scope:** exactly the five allowed files changed.

**Trust and authority.** Pinning the environment stays an optional owner
decision. No owner question.

**Findings, all P3, CONFIRMED:**

| Id | Finding |
| --- | --- |
| L1 | A relative `TMPDIR` gives relative directories, which break the cache prefix and the cleanup once the launcher changes directory. |
| L2 | The cleanup is registered after both directories are made, so if the second fails the first is left behind. |
| L3 | The launcher test infers that the runner was reached from the absence of source refusals. A shell refusal also passes it, so a mutant dropping the privileged start survived. |

**Disposition.** The launcher is in the frozen record, so L1-L3 are fixed
before the freeze, as distinct commits, and checked by the same session.

### RBT-105 re-review 5 fixes (2026-12-11)

Its own commit: `4f7319c`.

- **L1:** `trend_launch.sh` refuses a relative `TMPDIR` before making
  anything, since its directories must stay valid after it changes
  directory.
- **L2:** its cleanup is registered before either directory is made, and
  removes whichever exists. If the second cannot be made, the first is
  removed.
- **L3:** the launcher test requires the runner's own refusal of the empty
  store or the working tree, in the runner's form (`refused: <CODE>:
  ...`), with exit status 2. A launch the shell refuses no longer passes
  it.

With L2, the directories made are removed when the launch ends, however
it ends, whenever the file system allows their removal. If the removal
itself is refused, for example by a read-only parent, they remain, and the
launcher exits 1 (the focused check of L1-L3).

**Tests.** 45 in `test_research_backtest_trend_freeze.py`, one new: a
relative `TMPDIR` is refused with nothing made, and a second directory
that cannot be made leaves the first removed.

**Mutation testing, round 8.** 8 mutants of `trend_launch.sh`:
- its change of directory, `-I`, `-B` and the privileged start;
- its shebang without `-p`, re-review 5's survivor;
- the `TMPDIR` check;
- the cleanup removed;
- the cleanup registered after the directories are made.

The tests kill all 8, and the control passes.

**Validation (2026-12-11).**
- **The full suite** at `4f7319c`: 9,627 passed, 3 skipped, 1 xfailed and
  0 failed in 6,634.22s. That is suite 7's 9,626 plus the new test, with
  the known xfail.
- `bash -n` of the launcher and `git diff --check` pass.
- **No result change:** the runner's code is unchanged by these fixes.
- **Nothing ran on real data,** and no 2026 observation exists: the
  holdout stays NOT COLLECTED.

### RBT-105 focused check of L1-L3 (2026-12-11): PASS WITH NON-BLOCKING FINDINGS

The Codex xHigh check of `6402133..9d2048e`, in review 5's session,
report-only, with synthetic data and no real-data exposure.

**L1, L2 and L3 are closed.**
- **L1:** a relative `TMPDIR` is refused, with nothing made.
- **L2:** a failing second allocation keeps its exit status, and the
  first directory is removed.
- **L3:** the strengthened test fails for a launcher without `-p`.

Each regression fails without its fix. Under `set -u` the cleanup omits
unset directories and keeps paths with spaces and brackets intact, and
exit statuses 0, 2 and an injected 37 are kept.

**The scope:** the diff touches only the launcher, the freeze tests, the
track and `CURRENT_STATE.md`. The earlier conclusions stand, and the freeze
instructions are correct and value-free.

**Finding (P3), CONFIRMED.** The notes said the directories are removed
"in every case". When the file system refuses their removal (a read-only
parent), they remain and the launcher exits 1. This predates L2. The notes
are corrected; the launcher is unchanged.

**No owner question.** The code review of RBT-105 is complete. The freeze
comes next.

### RBT-105 freeze (2026-12-11)

**The freeze is made.**
- **Freeze:** `rbt105_freeze_v1`.
- **Code:** written at public code commit `0351834`, the commit that
  completed the code review.
- **Launch:** `btc_predictor/research_backtest/trend_launch.sh freeze
  --store /home/wlodzimierrr/backtest_evidence_v2_runs --plan-id
  rbt105_freeze_v1 --ticket RBT-105`, on the owner's PC, with no
  uncommitted tracked change.
- **Before any 2026 observation:** the RBT-001 guard is shut and there is
  no holdout input in the store.

**What it checked before writing:**
- the six stored plans (`rbt103_dev_v1`, `rbt104_a1_v1` to `rbt104_a5_v1`),
  each finished, with its files exactly the ones its public index names;
- each plan's report, made again byte for byte from its stored ledger;
- the development report's `GO`, and every add-on `NOT_KEPT`;
- every core run's engine record, identical across the six plans;
- the frozen dataset and the core's spec hash.

**Its record:**
- **The public record:** `backtest_evidence/research_backtest_v2/rbt105_freeze_v1.json`,
  sha256 `300bdbdada90d899cc3c8a6abdedca545f4005797e9ef7c7d024a3a27b85d61a`,
  named by `rbt105_freeze_v1.sha256`.
- **The private copy:** byte-identical, in the run store and in the
  private repository at `891227a`
  (`research_backtest_v2/freezes/rbt105_freeze_v1/freeze.json`).
- **It binds:**
  - the code commit, and the sha256 of the package's 452 files, the
    launcher's among them;
  - the guard line;
  - the Rulebook v2.0 and policy V8 digests;
  - the candidate, the core alone, with its spec hash;
  - the gate (`GO`, with the identity check over the six plans);
  - each add-on's spec and `NOT_KEPT`;
  - the dataset identity;
  - the six plans' digests and the trial count, 12;
  - the holdout window, plan, plan id (`rbt106_holdout_v1`), inputs and
    steps;
  - the classification rule;
  - the publisher ruling.
- **Value-free:** it holds no metric or result. Its only decimal numbers
  are the core's public Rulebook parameters, the band 0.10 and `σ*` 0.50.

**Its verification.** `verify-freeze`, launched the same way at the same
commit, reproduced it byte for byte, privately and publicly. The freeze
took about one minute.

The holdout stays NOT COLLECTED, and BTC-019 and its sealed sample are
untouched. RBT-106 runs this record's holdout plan once, after lifting the
guard in its own reviewed commit and collecting the 2026 inputs in modules
the run never loads, all launched by `trend_launch.sh`.

### RBT-105 freeze check (2026-12-11): PASS WITH NON-BLOCKING FINDINGS

The Codex xHigh check of the freeze, in review 5's session, from the
public repository only, with no private read and no runner command. It
found that the public record matches the reviewed code at `0351834` and
the committed public evidence:
- **The digest file** names the record's sha256 in the runner's form.
- **The code:** all 452 package paths and their digests match the tree at
  `0351834`, the tests and the executable launcher included. The guard is
  shut, and its record and the source rule match the code.
- **The other bindings:** the Rulebook, the policy, the core's spec and
  hash, the five final `NOT_KEPT` specs, and the dataset identity match
  their sources. The six plans' index and report-index digests match the
  committed indexes, and the planned and completed ledgers rebuild.
- **The public indexes** account for 144 completed entries, 9 core
  identities across the six plans, and 12 trials.
- **The gate** agrees with RBT-103's recorded GO.
- **The holdout:** the 18 holdout entries, the window, plan id, inputs,
  `metrics_from`, steps, classification rule and publisher ruling match
  the code.
- **Value-free:** every field is public metadata, a code constant or a
  digest.
- **The holdout** stays NOT COLLECTED, and no holdout index exists.

What the check cannot reproduce from public files: the owner's
verification of the private copy, and the nine engine-record digests
underneath.

**Finding (P3), CONFIRMED: the frozen holdout step omits the launcher.**
The record's third holdout step, from `HOLDOUT_STEPS`, names Python's
isolation and cache flags but not `trend_launch.sh` and the new, empty
working directory it starts in. Followed literally from the repository
directory, the run would be refused by the runner's working-directory
check. A freeze is never rewritten, and changing `HOLDOUT_STEPS` now would
itself break the binding. So the clarification is recorded here and in
RBT-106 instead. The record binds `trend_launch.sh` byte for byte, and
the launcher governs every launch of the holdout commands. The step's
interpreter flags are what the launcher passes.

### RBT-105 close (2026-12-11)

**RBT-105 is DONE.** Its acceptance criteria are met:
- **The go/no-go (V8 §10):** recorded for the candidate, the core alone,
  as RBT-103's GO for the identical core, after the identity check across
  the six plans (owner ruling).
- **The classification rule:** an owner ruling recorded before the freeze,
  Calmar against B2 on all three venues at `base`.
- **CR1:** fixed by an owner ruling, by freezing through the V2 publisher.
- **The freeze:** made before any 2026 observation. It binds the code
  commit, the Rulebook v2.0 digest, the add-on specs (none kept), the
  dataset identity, the holdout procedure with its frozen code and
  launcher, the classification rule, and the ledger's state with its 12
  trials.

**Reviews.** The code review's findings were fixed through re-reviews 1 to
5 and a focused check, each fix its own commit and each validated by the
full suite. The independent check of the freeze passed. The last full
suite, at `4f7319c` and unchanged in code since, passed 9,627 with 0
failed.

**A constraint until RBT-106 runs.** By the owner's binding ruling, the
holdout run refuses any loaded `btc_predictor` module that is not its
frozen source, and any `btc_predictor` file other than a Python module
that differs from its frozen bytes. The only exception is the guard line
of `replay_inputs.py`. Until RBT-106's run, therefore:
- no module the run loads may change;
- no non-Python file under `btc_predictor/` may change, the tests'
  fixtures and the configuration included.

New files the run never loads may be added.

## RBT-106 — `EVALUATE_TREND_CORE_HOLDOUT_ONCE_V1`

**Status:** `IN_PROGRESS — RBT-105 DONE with a go (2026-12-11); the freeze rbt105_freeze_v1 binds its run; owner rulings on the collection, the public word and missing hours recorded 2026-12-12; the code implemented 2026-12-12 (43b068b, the guard lifted); owner ruling on the V1 frozen-code checks (re-shut at close); full suite 2 PASS (9,654 passed, 0 failed); code review 1 FAIL C1-C7 2026-12-13; owner ruled: the word and limitations in the track record plus a private record; fixes `5b1c0a0`..`762c16a`, full suite 3 PASS (9,676 passed, 0 failed); re-review 1 FAIL (C1, C4, C6, C7 partly; D1-D3) 2026-12-13; owner: a check-plan mismatch voids the run; fixes `4978a2c`..`bf28941`, full suite 4 PASS (9,686 passed, 0 failed); re-review 2 FAIL (C1, C4, D2, D3 partly; E1) 2026-12-13; fixes `fe74570`..`5a78f39`, full suite 5 PASS (9,696 passed, 0 failed); re-review 3 FAIL (C1, C4, D2, E1 partly; F1-F2) 2026-12-13; fixes `3f90e99`..`8baaedf`, full suite 6 PASS (9,702 passed, 0 failed); re-review 4 FAIL (C1, C4/F1, D2, E1 partly; G1) 2026-12-13; owner: same-account races are a named residual; fixes `18d8b65`..`51a8172`, full suite 7 PASS (9,705 passed, 0 failed); re-review 5 FAIL (E1, D2 partly; H1-H2) 2026-12-14; fixes `0eb1828`..`f73d5dc`, full suite 8 PASS (9,711 passed, 0 failed); re-review 6 FAIL (E1, F2, H1 partly) 2026-12-14; fixes `6206336`..`d3bbb6c`, full suite 9 PASS (9,716 passed, 0 failed); re-review 7 FAIL (E1 partly: I1-I2) 2026-12-14; fixes `5449f55`..`d9d908a`, full suite 10 PASS (9,719 passed, 0 failed); re-review 8 FAIL (I1; J1-J2) 2026-12-14; fixes `d5b0bc0`..`95d290a`, full suite 11 PASS (9,722 passed, 0 failed); re-review 9 FAIL (I1, J1) 2026-12-14; fixes `48cc985`..`16747ee`, full suite 12 PASS (9,726 passed, 0 failed); re-review 10 FAIL (K1) 2026-12-14; fix `fd5f911`..`9190e1a`, full suite 13 PASS (9,728 passed, 0 failed); re-review 11 PASS 2026-12-15, code review closed; collection's first start refused (a Bitfinex volume finer than the column) 2026-12-16, nothing persisted; owner: round as the column does; change `98e8a3a`..`746e53f`, full suite 14 PASS (9,744 passed, 0 failed); re-review 12 FAIL (L1-L3) 2026-12-17; fixes `55622a9`..`a51a037`, full suite 15 PASS (9,748 passed, 0 failed); re-review 13 PASS WITH NON-BLOCKING FINDINGS (M1 P3) 2026-12-17; owner: fix M1, fixed `79f59f5`, full suite 16 PASS (9,752 passed, 0 failed); focused check PASS 2026-12-17; collected and run once 2026-12-17 at `968d653`: word SUPPORTIVE (private `19509ac`); run check PASS WITH NON-BLOCKING FINDINGS (R1 P3, fixed) 2026-12-17; next the guard re-shut and the close`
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

**Bound by the freeze (RBT-105, `rbt105_freeze_v1`).**
- **The run:** the freeze's holdout plan, under plan id
  `rbt106_holdout_v1`, once, with the inputs in the store as the record
  names them.
- **The launch:** every holdout command (`run --plan-kind HOLDOUT`,
  `verify`, `report`, `verify-report`) is launched by
  `btc_predictor/research_backtest/trend_launch.sh`, which the freeze binds
  byte for byte. The launcher starts Python in a new, empty working
  directory, with the flags the record's third step names (the freeze
  check's P3). The store is given as an absolute path.
- **The sources:** every `btc_predictor` module the run loads must be its
  frozen source, and every other `btc_predictor` file its frozen file. The
  only exception is the guard line, which this ticket lifts in its own
  reviewed commit (V8 §12).
- **The collection:** the RBT-003 path's window bounds are constants in
  modules the run loads. So the collection code goes in new modules the
  run never loads, or is reverted before the run, as the owner's ruling
  on RBT-105's code review 1 says. How to collect, and the collection's
  own evidence, are this ticket's first design decisions.

### RBT-106 owner rulings (2026-12-12)

Before any RBT-106 code, the owner chose the recommended option on each of
three questions.

**Collection: the RBT-003 path, extended to the holdout window.** The
research database held no 2026 bar at RBT-002's census, and every
collection module the frozen holdout run loads is bound to the data window
and may not change. So the collection goes in a new module the run never
loads, through the route the development bars took:
- **Fetching:** BTC-020's unchanged venue providers for Bitstamp, Coinbase
  and Bitfinex, read through RBT-003's logged backfill fetcher. Every
  response is kept as evidence in the store, and a requester bounded to
  the holdout window, `2026-01-01 00:00` .. `2026-06-30 23:00`, refuses
  any candle outside it.
- **Persisting:** into `raw.btc_ohlcv`, through BTC-020's insert-only
  `collect_btc_ohlcv`.
- **Reading back:** bounded to the holdout window, written as the three
  holdout input files in the frozen encoding the freeze names
  (`research_backtest_v2/holdout_inputs/<series>.json.gz`).
- **Bitstamp's host:** `www.bitstamp.net` is added to RBT-003's transport
  allowlist, `backfill_transport.ALLOWED_HOSTS`. That is a one-line edit to
  a frozen EPIC Y V1 module the holdout run never loads, by this ruling
  under V8 §14.

**The classification word is published, with the rule only.** As with the
GO and each add-on's keep word, the public record states only the word
(`SUPPORTIVE`, `CONTRADICTORY` or `INCONCLUSIVE`) and the preregistered
rule. It never states a per-venue outcome or any value. Values stay
private and are told to the owner in chat.

**Missing hours are re-requested once,** as RBT-003's ruling 15 did for
the development bars. Every hour missing from a venue's first collection is
requested once more from its venue. An hour still missing stays a
preserved gap, and the completeness ruling then applies: both ends present,
no 24-hour hole.

The guard is lifted in RBT-106's own reviewed commit, before the collection
runs (V8 §12). Everything is launched as RBT-105's freeze binds.

### RBT-106 owner ruling on the V1 frozen-code checks (2026-12-12)

**The consequence.** Lifting the guard changes `replay_inputs.py`. RBT-007's
V1 runner and RBT-007A's diagnosis check at run time that every V1 module
they load is byte-identical to RBT-006's preregistered commit `2be45ad`.
So while the guard is lifted, both V1 commands refuse to run
(`FROZEN_CODE_REFUSED`), and their two frozen-code tests failed. V1's
committed evidence is untouched.

**The ruling: re-shut the guard at RBT-106's close.**
- **While the holdout is open:** the two V1 tests expect exactly this
  state. The only frozen file that differs is `replay_inputs.py`, by its
  guard line alone, and the V1 checks refuse on exactly that file.
- **At RBT-106's close:** once the holdout run, its report and its record
  are made and verified, a final commit sets the guard back to `False`.
  That restores `replay_inputs.py` to its frozen bytes, and the two V1
  tests to their exact form.
- **The effect:** the V1 commands work again, and the spent holdout is
  shut to every other version.
- **Afterwards:** re-running the holdout plan's `verify` or `report` would
  need the guard lifted again, by a ruling.

### RBT-106 Implementation Notes (the code, before the collection)

**The code (2026-12-12).**
- **The main commit, `43b068b`:**
  - the guard lift;
  - the allowlist entry;
  - the new module `btc_predictor/research_backtest/holdout_collect.py`;
  - the guard-dependent tests.
- **Further tests:** `7243145` and `7c30844`.
- **The V1 tests under the ruling above:** `3c1d834`.
- **Review 1's fixes (2026-12-13):** `5b1c0a0`, `b043f90`, `dcf8c91`,
  `f07f989` and `c6471f7`, with the closure record's command.
- **Re-review 1's fixes (2026-12-13):** `4978a2c`, `d47bd85` and
  `7317000`.
- **Re-review 2's fixes (2026-12-13):** `fe74570`, `aaefb1d` and
  `cb50882`.
- **Re-review 3's fixes (2026-12-13):** `3f90e99` and `4632c8c`.
- **Re-review 4's fixes (2026-12-13 and 14):** `18d8b65` and `d0c3ec3`.
- **Re-review 5's fixes (2026-12-14):** `0eb1828`, `d3c4253` and `04da41e`.
- **Re-review 6's fixes (2026-12-14):** `6206336`.
- **Re-review 7's fixes (2026-12-14):** `5449f55`.
- **Re-review 13's fix (2026-12-17):** `79f59f5`.
- **Re-review 12's fixes (2026-12-17):** `55622a9`.
- **The rounding, by the owner's ruling of 2026-12-16:** `98e8a3a` and `18d0813`.
- **Re-review 10's fix (2026-12-14):** `fd5f911`.
- **Re-review 9's fixes (2026-12-14):** `48cc985` and `4622d22`.
- **Re-review 8's fixes (2026-12-14):** `d5b0bc0` and `e8c18fb`.

**The guard (V8 §12).** `replay_inputs.HOLDOUT_OPENING_AUTHORIZED` is
lifted in `43b068b`. That is the one line RBT-105's freeze lets differ from
its sources. Checked against the freeze record itself:
- every `btc_predictor` module the holdout run loads, and every
  non-Python file, still matches it, the guard line normalized;
- the only other files differing are `backfill_transport.py` and the new
  module, and the run loads neither.

**The allowlist (owner ruling).** `www.bitstamp.net` is added to
`backfill_transport.ALLOWED_HOSTS`, in a frozen V1 module the holdout run
never loads. Its test now pins nine hosts, with Bitstamp's other spellings
still refused.

**The collection (`holdout_collect`; owner rulings).**
- **Who loads it.** The holdout run never imports it; a subprocess test
  confirms the run's process loads neither it nor the transport. It reuses
  RBT-003's and BTC-020's modules by import, unchanged.
- **The run machinery.** RBT-003's machinery, with its unit markers,
  resume, retrieval log and persistence transaction, takes this module's
  two sources (`ohlcv-holdout`, `ohlcv-holdout-missing-hours`). It takes
  them from `backfill_run.SOURCES`, for the length of a collection only.
  The evidence lies in the store under
  `research_backtest_v2/holdout_collection`, never in RBT-003's own
  layout.
- **Fetching.** BTC-020's providers for Bitstamp, Coinbase and Bitfinex
  read every page through RBT-003's logged fetcher. A requester bounded to
  `2026-01-01 00:00` .. `2026-06-30 23:00` checks each venue's shape:
  - Bitstamp's object, `data.ohlc` with ten-digit second epochs as text;
  - Coinbase's and Bitfinex's lists, with their epochs.

  It refuses, never filters, any candle outside the window. Every value
  is the one `raw.btc_ohlcv` stores: a value finer than its 18 decimal
  places is rounded to 18, half away from zero, as the column rounds it
  on insert and as the development bars were stored. Each unit's summary,
  and the collection record, count the values rounded, a count and no
  value. A value of `10^20` or more once rounded refuses (owner ruling
  2026-12-16). The column's bounded spelling of every value is carried
  forward, even of a value equal to its spelling, and only numeric
  changes are counted. Once rounded, a row must meet the table's own
  checks, each price above zero and the volume at or above it, before
  anything is prepared. A unit's count may not exceed its rows times its
  five values (re-review 12). A zero is given a bounded scale, whatever
  exponent it was spelled with (review M1). A request outside the window
  is refused before it is made. A response repeating a JSON object member
  is refused, so no candle hides in a member the decoder would drop
  (review C5).
- **Persisting.** Into `raw.btc_ohlcv` through BTC-020's insert-only
  `collect_btc_ohlcv`, with one bulk ingestion time. Each unit's summary
  binds `rows_sha256`, the digest of its rows' hours and values. Each value
  is taken by its canonical decimal, so the venue's spelling and a
  `NUMERIC(38,18)` read-back give the same digest; the digest names no
  value. A venue's holdout window is checked, by its rows' hours and
  values:
  - **before the inserts:** it holds exactly the earlier units' rows —
    nothing before the first collection, the first collection's rows
    before the re-request;
  - **after the inserts:** it holds exactly those rows and this unit's.
    Otherwise the transaction is refused and rolled back. So an
    insert-or-ignore that kept another candle under a collected hour, or a
    row changed between the passes, never passes (review C1).

  A prepared read replayed after a stop between its commit and its
  `DONE.json` finds the window already holding exactly its rows. It then
  completes without inserting (review C2). Only a unit whose durable
  intent names these rows may do so, and only when every one of its rows
  held carries the intent's ingestion instant (re-reviews 1 to 3).
  - The intent is value-free: the rows' digest and the ingestion instant
    the unit's insert stamps on every row.
  - It is written and fsynced once the window is found holding exactly
    the earlier units' rows, before the first insert.

  So an attempt refused before inserting leaves no intent. Rows another
  writer inserted, before or after an intent, carry another instant. No
  retry adopts rows that this unit did not insert. After a fresh insert
  too, every row of the unit must carry this insert's own instant. So a
  same bar another writer inserted at its own instant, which the
  insert-or-ignore keeps, refuses (re-review 4). Each part of a venue's
  rows carries the instant its unit's intent names, and every check of
  the rows held requires it: before persisting, at recovery, after
  inserting and at the read-back (re-review 5).
- **The re-request (owner ruling).** Each venue's missing hours, from its
  first collection's summary, are requested once, one adapter call per run
  of hours. A still-missing hour stays a preserved gap.
- **Each attempt's journal (review C4, re-review 1).** Every attempt at a
  unit, skips aside, has its own value-free journal in the holdout
  store's `attempts`, numbered and never overwritten.
  - A line per response is written and fsynced as it arrives, before
    anything reads it: its URL, receipt instant, status, size and
    SHA-256, or the type of a failure that left no response.
  - Where the transport has an `opener`, as RBT-003's does, each HTTP
    exchange gets its own line too, each retried one included. The
    journal wraps the opener for the attempt and passes every answer on
    unchanged (re-review 2). An answer from another URL is journaled
    without its body and passed on unread, so the transport refuses it
    exactly as before (re-review 3). An HTTP error answered from another
    URL is journaled and refused before its body is read (re-review 4).
  - Every line is written whole; a short write is continued. A journal
    that cannot be written refuses the attempt (re-review 2).
  - A journal is written under a partial name. Its last line names the
    digest of every byte before it, read back through the journal's
    descriptor, so a line whose sync failed is covered too (re-review 6).
    Only once that line is synced is the journal given its finished
    name (re-review 5), by a hard link, which never replaces an existing
    file; its partial name then goes (re-review 7). A failed sync of the
    directory after the link undoes it, and a completing journal counts
    only once its directory syncs (re-review 6). A journal is torn from
    before each line's write until the whole line is written, so an
    error or an interruption between its writes leaves it under its
    partial name, never finished (re-reviews 7 and 8). A torn journal
    takes no further line, so it stays torn for the rest of its attempt,
    on the opener's path as on the fetcher's. The wrappers' failure lines
    are best-effort, and the failure itself goes on unchanged
    (re-review 9). A failure line never appended whole, its journal's
    making or its header's sync having failed, leaves the journal lost:
    it stays under its partial name, never finished, and the attempt's
    report becomes REFUSED. A failure line appended but unsynced stays
    covered by a later sync and the footer's digest (re-review 10).
  - A completed unit needs the whole journal of its completing attempt:
    a finished journal, its last line the `DONE` outcome naming the
    digest of every line before it and of the unit's `DONE.json` as it
    stands, with the unit's own response digests. So an earlier
    attempt's journal never counts, a dry run's included (re-review 4).
    Nor does one whose last sync failed, or one with a line removed
    (re-review 5).
    `collect` refuses a skipped unit without one, and `build` and
    `verify` refuse too (re-review 3).
  - Last, the attempt's outcome: the report's status, a refusal's code,
    or an exception's type, with digits masked.

  So every response is recorded, whether the attempt completes, is
  refused, even by RBT-003 after a resumed read returns, or is stopped by
  an exception or an interruption. A process killed after a response
  leaves the lines written before it. A journal is never a marker of the
  unit, and a unit refused at persisting keeps its prepared read, as in
  RBT-003.
- **The read-back (`build`).** One read-only, repeatable-read transaction
  (`dataset_build.read_only_connection`). It requires:
  - each venue's bars read back are exactly the hours and values its two
    units' summaries bind by their digests (review C1), each part's rows
    stamped with the instant its unit's intent names (re-review 5);
  - each re-request summary is an exact partition of its first
    collection's missing hours into the hours returned and those still
    missing, with its venue, series, rows and digest (review C7);
  - no other series has a row in the holdout window.

  The three holdout input files are written in the frozen encoding
  (`input_file_bytes`, deterministic gzip), as the freeze names them.
  Before anything is written, the holdout run's own loader reads them
  with the frozen development bars, in a throwaway copy: its encoding,
  venue, window and completeness checks, and its coverage. The copy lies
  inside the private store, never in the system's temporary directory
  (review C3).
- **The record.** A value-free collection record, `COLLECTION.json`,
  written once with the files by `build`'s confined writer. It holds the
  window, each venue's file, digest, size and rows, its coverage with its
  gap spans, and its two units' counts, still-missing hours, DONE digests
  and completing journals' digests (re-review 5). `build` writes the files and the record once, through
  directory descriptors opened from the store's root down without
  following a link (re-review 2):
  - they go into a fresh partial directory, each file synced;
  - the files and the directory are made read-only, each mode set on its
    descriptor, whatever the umask (re-review 3); each directory the
    writer makes has its mode set before it is opened, and a partial one
    that cannot be opened is removed (re-review 6);
  - the directory is renamed into place.

  Once the files are renamed into place, the writer walks from the
  store's root again, without following a link, down to the new
  directory itself, which must be the very directory it wrote into
  (re-reviews 3 and 4). Otherwise the files it wrote are removed through
  the descriptor that wrote them: every entry that is one of them, by its
  device and inode, under whatever name it now has, and never another
  file. The directory stays where it was moved, and the write refuses
  (re-review 4). The rename itself, and any failure or interruption
  after it, a failed reopen of the store's root included, go through the
  same rollback (re-reviews 5 and 8). The emptied directory is then
  removed from its name while that name holds the very directory, so a
  retry is not refused (re-review 8), on the walk's not-in-place branch
  too, a failed reopen of the root included (re-review 9).
- **`verify`.** It reads back again and makes the files and the record
  again, comparing byte for byte. The ticket comes from its command and
  the build commit from the checkout, exactly, never from the record
  under test (review C7, re-review 1). So `build`, `verify`, the run, its
  report and the closure record all run at one commit. It also requires
  the inputs to be read-only, as `build` left them.
- **The run's inputs (`check-plan`, review C6, re-review 1).** The frozen
  runner binds each holdout input's digest into the plan's identity when
  it reads it, and cannot change. `check-plan` first runs `verify`'s
  whole reproduction, from the database and the evidence. It then makes
  the planned ledger again, byte for byte, as the frozen runner writes it
  from the verified bars (re-review 2), from:
  - the freeze's exact binding, taken as the runner takes it: its public
    record, digest file and private copy agreeing;
  - the holdout plan and its id;
  - the ticket and this code commit;
  - the holdout window.

  It opens no file the ledger names. A mismatch follows the owner's
  ruling below.
- **The closure record (`record`, owner ruling 2026-12-13).** Written once
  and privately, to `research_backtest_v2/holdout_record/<plan id>/`
  beside the plans and the reports, never in the report's own directory.
  It holds:
  - the classification word and the preregistered rule;
  - the report's per-venue comparisons;
  - V8 §15's named limitations, quoted exactly (a test ties them to the
    policy);
  - the evidence status;
  - the digests of the report, its public index, the planned ledger and
    the verified collection record.

  It refuses unless `check-plan` holds. The report is made again from the
  plan's stored results by the frozen report function, at this code
  commit. The stored report and its public index must match it byte for
  byte, with nothing beside the report, as `verify-report` requires. The
  word is taken from the bytes made again (re-review 1). The record is
  written as `build` writes its files, through directory descriptors,
  read-only (re-review 2).
- **The frozen development bars** load through RBT-003's own evidence
  store, whose `base` holds the dataset's build evidence.
- **One command at a time (re-review 7).** Each command holds the store
  through an exclusive lock on a file of the holdout store, released when
  it ends or its process does. A second command refuses, so no two
  collections interleave a unit's attempts. The lock file is opened
  read-only, as a lock needs, with its mode set to `0644`, whatever the
  umask (re-review 8).
- **The guard.** Every command refuses while the guard is shut.

**Readings.**
1. **The refusal codes.** The adapters' refusals keep RBT-003's closed
   reason codes (`OBSERVATION_OUTSIDE_DATA_WINDOW`,
   `REQUEST_OUTSIDE_DATA_WINDOW`), whose messages name the holdout window.
   Adding codes would change `backfill_sources`, which the run loads.
2. **Private functions reused.** A few private functions of the frozen
   `backfill_ohlcv` (its epoch parsers and decoding context) are reused,
   never changed.
3. **The re-request's input.** It reads the missing hours from the first
   collection's DONE-bound summary. It needs that unit complete. A
   persisting re-request needs it persisted, with its intent's instant,
   and then checks the rows held (re-review 6).
4. **A recovered unit's count.** A unit whose rows a stopped run committed
   records them as persisted, though this attempt inserted none: they are
   the rows of its own prepared read.
5. **Where `check-plan` falls.** After the run, since the frozen runner
   writes the plan as it runs. `verify` runs just before the launch, and
   the inputs stay read-only, so they are checked on both sides of the
   run.
6. **The equivalence left out.** Taking the word from the stored report,
   after the byte-for-byte check, is equivalent to taking it from the
   remade report. The mutants leave it out.
7. **What the confinement leaves (owner ruling 2026-12-13).** Processes of
   the owner's own account that move the store's directories during the
   collection are outside the threat model, a named residual. Such a
   process could see the written bytes until the writer's walk after the
   rename finds the move; the writer then removes them and refuses. A
   move after that walk is not detected. No file system lets a process
   stop another of the same account from moving its directories.

**The tests.**
- **`test_research_backtest_holdout_collect.py`, 121 tests** (23 before
  review 1, 45 before re-review 1, 55 before re-review 2, 65 before
  re-review 3, 71 before re-review 4, 74 before re-review 5, 80 before
  re-review 6, 85 before re-review 7, 88 before re-review 8, 91 before
  re-review 9, 95 before re-review 10, 97 before the rounding, 113 before
  re-review 12, 117 before re-review 13). They use a
  canned venue API answering BTC-020's own adapters' URLs, and a fake
  `raw.btc_ohlcv` that takes BTC-020's own insert statements. They cover:
  - the whole route, with a Coinbase gap re-requested and still missing;
  - the evidence and its layout;
  - skipping and the sources' registration;
  - the guard;
  - the store;
  - candles outside the window, on each venue;
  - Bitstamp's shapes;
  - a window already holding rows;
  - the re-request's order;
  - a collection without persistence;
  - the frozen encoding and the loader's acceptance with gaps;
  - the read-back's refusals;
  - `build`, `verify` and their refusals;
  - the binding;
  - **review 1's fixes:** a competing candle under a collected hour, a
    value changed between the passes or after them, and a summary binding
    no digest; recovery after a stop between the commit and `DONE.json`;
    staging inside the store; refused, failed and interrupted attempts'
    records; repeated JSON members; re-request summaries that are no
    partition, or of other hours; a build commit off the checkout's
    history or with other code; `verify` with forged provenance;
    `check-plan` with a replaced file or a plan bound to other inputs; and
    `record`, with its limitations tied to V8 §15;
  - **re-review 1's fixes:** a fresh store never adopting rows already
    held, and a stopped re-request recovered; each attempt's journal,
    for a refusal, a refusal before any request, a resumed read refused
    for changed responses, a transport failure, an interruption, and a
    process killed by a signal; `verify` at another commit or ticket, and
    with writable inputs; `check-plan` with a record rewritten to match a
    replaced file, and with malformed ledgers; and `record` on the frozen
    runner's own synthetic holdout run and report, refusing a replaced
    report or index, a file beside the report, another ticket and a
    linked directory;
  - **re-review 2's fixes:**
    - a retry after a refusal before persisting, refused again;
    - a retried `503` journaled through RBT-003's own transport;
    - short and failed journal writes;
    - a directory swapped for a link after it is opened;
    - the freeze's three files disagreeing or missing;
    - ledgers with another freeze digest, no entries, no window or
      another ticket, the last a whole ledger;
  - **re-review 3's fixes:**
    - another writer's matching rows after an intent, refused;
    - an answer from another URL, refused unread;
    - a build under umask `077` that verifies;
    - a failed last journal line, refused at the retry and the build, and
      a `DONE` journal of other responses;
    - an intent naming other rows;
    - a directory moved within or out of the store during the record's
      write, with nothing kept;
  - **re-review 4's fixes:**
    - another writer's same bar at its own instant, refused after a
      fresh insert;
    - an error answered from another URL, refused unread;
    - a dry run's journal not completing a persisted unit;
    - the new directory moved out just after the rename, with a
      replacement at its name left untouched;
  - **re-review 5's fixes:**
    - a row's ingestion instant changed after the collection, refused
      at the read-back;
    - a journal whose last sync failed, left partial and refused;
    - a journal with a retried `503` removed, refused;
    - the collection record binding each completing journal;
    - a failed walk, or any failure, after the rename, with nothing
      kept;
  - **re-review 6's fixes:**
    - the directory's sync failing after a journal's rename, undone;
    - a response line's sync failing, covered by the footer;
    - a completing journal whose directory cannot sync;
    - a persisting re-request after a dry first pass whose replay
      refused;
    - the writer's directories made under a mode removing the owner's
      read;
  - **re-review 7's fixes:**
    - a torn journal line, kept partial and never finished;
    - every command refused while another holds the store;
    - a finished journal never replacing another;
  - **re-review 8's fixes:**
    - an interruption between a line's writes, the journal left torn;
    - an interruption just after the writer's rename, with nothing kept
      and a retry succeeding;
    - a lock made under a umask removing the owner's write, and a
      read-only lock file, each reopened;
  - **re-review 9's fixes:**
    - a torn exchange line, by an error or an interruption, staying torn
      through both wrappers;
    - a failed reopen after the rename, then a retry going through;
  - **re-review 10's fix:** a failure line lost to the journal's making,
    or to its header's sync, keeping the journal unfinished and the unit
    refused, now and at the retry;
  - **the rounding (owner ruling 2026-12-16):** Bitfinex volumes finer
    than the column, rounded as it rounds them and counted, the
    read-back matching; a value of `10^20` or more once rounded refused;
    a summary without its count refused; direct tests of what the column
    stores, at its edges; a price rounding to zero, refused before
    anything is prepared; a long spelling of an exact value, stored as
    the column spells it; a count above the unit's values, refused; a
    zero spelled with a huge exponent, given a bounded scale. The
    fake database rounds half
    away from zero, as PostgreSQL's `NUMERIC` does.

  Its fake database reads values back at scale 18, as `NUMERIC(38,18)`
  does.
- **The guard-dependent tests** of RBT-001, the engine, the dataset build
  and RBT-105 set the shut guard themselves, or pin the lifted one. The
  freeze tests start shut. The V1 frozen-code tests follow the ruling.

**Mutation testing.** 25 mutants of `holdout_collect.py` cover:
- the window bounds and the request bound;
- Bitstamp's shape checks;
- the requester's candle check;
- the rows held before persisting, at both units;
- the missing hours and the persisted check;
- the sources' registration and removal;
- the store's layout and the store check;
- the guard;
- the read-only and other-series checks;
- the hours read back and the encoding;
- `build`'s refusal to rewrite and `verify`'s comparison;
- the command line's guard;
- the loader's coverage;
- the frozen bars' store.

The tests kill all 25, and the control passes. One first survived, the
request bound, until a direct test was added.

**Review 1's fixes: 29 further mutants.** They cover:
- the value checks before and after persisting, the digest's values and
  its canonical decimals, and the read-back's values;
- the first collection's summary check and the re-request's earlier rows;
- the recovery;
- the staging;
- the refusal records, their numbering, masking and contents, and the
  catch of any exception;
- the repeated-member check;
- `check-plan`'s two comparisons;
- the partition checks and `verify`'s provenance, ancestry and code
  checks;
- `record`'s binding check, limitations and refusal to rewrite.

The tests kill all 29, and the control passes. Six first survived, until
tests were added: the command line's staging, the refusal records'
numbering and masking, `check-plan`'s ledger comparison, the re-request's
requested hours, and `verify`'s provenance. A test of git ancestry is left
out of the mutants' copies, which hold no repository; it runs in the
suite.

**Re-review 1's fixes: 40 mutants.** 14 of round 1's still apply, and 26
are new. They cover:
- the recovery's condition at both units;
- the journal's lines, outcome, masking, numbering, transport wrapping
  and catch;
- `verify`'s read-only and reproduction checks, and its commit and
  ticket;
- `check-plan`'s fall-back, plan id, commit, freeze and file name;
- `record`'s report, index, ticket and directory checks, and its real
  directories.

The tests kill all 40, and the control passes. One first survived, the
journal's masking of an exception's text, until a test gave it digits.

**Re-review 2's fixes: 43 mutants.** 27 of round 2's still apply, and 16
are new. They cover:
- the intent: its check, its writing and its match;
- the journal's opener: wrapping it, restoring it, and its exchange lines;
- whole writes and the journal's refusal;
- the descriptor-confined writer: links, writes by descriptor, and the
  read-only directory;
- `check-plan`'s exact comparison: the freeze's agreement and binding,
  and the ticket.

The tests kill all 43, and the control passes. One first survived,
taking the ticket from the stored ledger, until the test's case became a
whole ledger of another ticket.

**Re-review 3's fixes: 54 mutants.** 40 of round 3's still apply, and 14
are new. They cover:
- the intent's ingestion instant, its record match and its writing;
- the opener's other-URL check, unread;
- the writer's second walk, its inode comparison, its non-creating walk,
  and the removal of what was written;
- the journal check at the retry and at the build, and its outcome and
  digests;
- the descriptor's mode, whatever the umask.

The tests kill all 54, and the control passes. Six first survived until
tests reached each check. One of them, the writer's first walk, was
redundant with its second and was removed.

**Re-review 4's fixes: 8 mutants of the new code.** Round 4's other 47
were killed at `4632c8c`, and the tests that killed them stand
unchanged, but for the record test's moved-directory cases. The 8 cover:
- the instant checked after a fresh insert;
- the error from another URL;
- the `DONE` line's digest, written and checked;
- the walk down to the new directory;
- the rollback's identity, both ways.

The tests kill all 8, and the control passes. One first survived: the
rollback removing a file regardless of its identity. The test then
renamed this write's file inside the moved directory, and the rollback
came to scan the directory for its files' inodes under any name.

**Re-review 5's fixes: 10 mutants of the new code.** Earlier rounds'
mutants were killed by tests that stand unchanged. The 10 cover:
- each part's instant, at both units, and the intents' presence;
- the journal's whole digest, its partial name and its rename, and the
  record's journal digests;
- the walk's failure and the rollback after any failure.

The tests kill all 10, and the control passes. Two first survived, the
re-request part's instant and the first intent's presence. A test then
re-requested rows that came back and removed each intent in turn.

**Re-review 6's fixes: 6 mutants of the new code.** Earlier rounds'
mutants were killed by tests that stand unchanged. The 6 cover:
- the footer's read-back digest;
- undoing the rename, and the completing journal's directory sync;
- the persisting re-request's need of a persisted first collection;
- the mode set on each directory the writer makes.

The tests kill all 6 at their first run, and the control passes.

**Re-review 7's fixes: 6 mutants of the new code.** Earlier rounds'
mutants were killed by tests that stand unchanged. The 6 cover:
- the torn flag and its keeping the journal partial;
- the finishing link, never a replacing rename;
- the lock, and its holding at `collect` and at every other command.

The tests kill all 6 at their first run, and the control passes.

**Re-review 8's fixes: 6 mutants of the new code.** Earlier rounds'
mutants were killed by tests that stand unchanged. The 6 cover:
- the torn flag, set before each line's write and cleared after it;
- the emptied directory's removal, and its identity check;
- the lock's read-only opening and its mode.

The tests kill all 6, and the control passes. One first survived, the
identity check, until a test put an empty replacement directory at the
written name.

**Re-review 9's fixes: 4 mutants of the new code.** Earlier rounds'
mutants were killed by tests that stand unchanged. The 4 cover:
- the torn journal's refusal of any further line;
- the two wrappers' best-effort failure lines;
- the not-in-place branch's removal of the emptied directory.

The tests kill all 4, and the control passes. One first survived: the
opener's best-effort failure line. A test then failed that line's sync
during a network failure the transport retries. Its first run missed
the case: the line was the journal's first, so the header written
before it reset the test's hook.

**Re-review 10's fix: 5 mutants of the new code.** Earlier rounds'
mutants were killed by tests that stand unchanged, but for the two
best-effort mutants of round 10, whose code moved into the failure line.
The 5 cover:
- marking the journal lost, and the check that the line was appended;
- keeping a lost journal unfinished, and refusing its attempt;
- the failure line's best effort.

The tests kill all 5 at their first run, and the control passes.

**The rounding: 8 mutants.** Earlier rounds' mutants were killed by tests
that stand unchanged. The 8 cover:
- the rounding mode and the limit before and after rounding;
- counting a value only when it changes, and the count's three uses;
- the count's check.

The tests kill all 8, and the control passes. One first survived, the
limit after rounding. A direct test then showed that `abs()` rounded to
the default context and refused the column's own largest value. The
limits are now compared exactly.

**Re-review 12's fixes: 4 mutants.** Earlier rounds' mutants were killed
by tests that stand unchanged. The 4 cover:
- the price check after rounding;
- carrying the column's spelling of an equal value;
- the count's upper bound;
- counting only numeric changes.

The tests kill all 4 at their first run, and the control passes.

**Validation (2026-12-12).**
- **The regressions** pass: the trend modules, the collection, RBT-003's
  backfill and dataset build, and RBT-001's replay inputs.
- **RBT-007's and RBT-007A's frozen-code checks** pass, in their
  open-period form.
- `compileall` and `git diff --check` pass.
- **Full suite 1, at `69315d6`, FAILED.** 9,650 passed and 2 failed: the
  two V1 frozen-code tests. In a full test process, other tests load
  `holdout_collect.py` and `backfill_transport.py`, and those tests
  compare every loaded module.
  - Neither file is loaded by the V1 runner or the diagnosis themselves.
    A new test shows it, so neither meets the V1 commands' own check.
  - **The fix (`0d518e1`):** `holdout_collect.py` joins the post-freeze
    modules, absent from the frozen commit, like the trend modules.
    `backfill_transport.py` is set aside as a frozen V1 file changed by
    the owner's ruling, once the test asserts its only difference is the
    one added host line.
- **Full suite 2, at `0d518e1`:** 9,654 passed, 3 skipped, 1 xfailed and 0
  failed in 6,715.42s, with the known xfail.
- **Nothing was fetched or read:** no 2026 observation exists yet.

**Validation of review 1's fixes (2026-12-13).**
- **The collection module:** 45 passed. Its 29 mutants are all killed.
- **Full suite 3, at `762c16a`:** 9,676 passed, 3 skipped, 1 xfailed and 0
  failed in 6,704.34s, with the known xfail.
- **Nothing was fetched or read.**

**Validation of re-review 1's fixes (2026-12-13).**
- **The collection module:** 55 passed. Its 40 mutants are all killed.
- **Full suite 4, at `bf28941`:** 9,686 passed, 3 skipped, 1 xfailed and 0
  failed in 6,739.13s, with the known xfail.
- **Nothing was fetched or read.**

**Validation of re-review 13's fix (2026-12-17).**
- **The collection module:** 121 passed. The fix's mutant, removing the
  zero's bounded scale, is killed.
- **Full suite 16, at `8da3d14`:** 9,752 passed, 3 skipped, 1 xfailed and
  0 failed in 6,873.95s, with the known xfail.
- **Nothing was fetched or read** beyond the first start's one refused
  response.

**Validation of re-review 12's fixes (2026-12-17).**
- **The collection module:** 117 passed. Its 4 new mutants are all killed.
- **Full suite 15, at `a51a037`:** 9,748 passed, 3 skipped, 1 xfailed and
  0 failed in 6,851.06s, with the known xfail.
- **Nothing was fetched or read** beyond the first start's one refused
  response.

**Validation of the rounding (2026-12-16).**
- **The collection module:** 113 passed. Its 8 rounding mutants are all
  killed.
- **Full suite 14, at `746e53f`:** 9,744 passed, 3 skipped, 1 xfailed and
  0 failed in 6,899.61s, with the known xfail.
- **Nothing was fetched or read** beyond the first start's one refused
  response.

**Validation of re-review 10's fix (2026-12-14 and 15).**
- **The collection module:** 97 passed. Its 5 new mutants are all killed.
- **Full suite 13, at `9190e1a`:** 9,728 passed, 3 skipped, 1 xfailed and
  0 failed in 6,859.18s, with the known xfail.
- **Nothing was fetched or read.**

**Validation of re-review 9's fixes (2026-12-14).**
- **The collection module:** 95 passed. Its 4 new mutants are all killed.
- **Full suite 12, at `16747ee`:** 9,726 passed, 3 skipped, 1 xfailed and
  0 failed in 6,877.44s, with the known xfail.
- **Nothing was fetched or read.**

**Validation of re-review 8's fixes (2026-12-14).**
- **The collection module:** 91 passed. Its 6 new mutants are all killed.
- **Full suite 11, at `95d290a`:** 9,722 passed, 3 skipped, 1 xfailed and
  0 failed in 6,844.31s, with the known xfail.
- **Nothing was fetched or read.**

**Validation of re-review 7's fixes (2026-12-14).**
- **The collection module:** 88 passed. Its 6 new mutants are all killed.
- **Full suite 10, at `d9d908a`:** 9,719 passed, 3 skipped, 1 xfailed and
  0 failed in 6,838.18s, with the known xfail.
- **Nothing was fetched or read.**

**Validation of re-review 6's fixes (2026-12-14).**
- **The collection module:** 85 passed. Its 6 new mutants are all killed.
- **Full suite 9, at `d3bbb6c`:** 9,716 passed, 3 skipped, 1 xfailed and 0
  failed in 6,839.19s, with the known xfail.
- **Nothing was fetched or read.**

**Validation of re-review 5's fixes (2026-12-14).**
- **The collection module:** 80 passed. Its 10 new mutants are all
  killed.
- **Full suite 8, at `f73d5dc`:** 9,711 passed, 3 skipped, 1 xfailed and 0
  failed in 6,833.32s, with the known xfail.
- **Nothing was fetched or read.**

**Validation of re-review 4's fixes (2026-12-14).**
- **The collection module:** 74 passed. Its 8 new mutants are all killed.
- **Full suite 7, at `51a8172`:** 9,705 passed, 3 skipped, 1 xfailed and 0
  failed in 6,762.99s, with the known xfail.
- **Nothing was fetched or read.**

**Validation of re-review 3's fixes (2026-12-13).**
- **The collection module:** 71 passed. Its 54 mutants are all killed.
- **Full suite 6, at `8baaedf`:** 9,702 passed, 3 skipped, 1 xfailed and 0
  failed in 6,824.07s, with the known xfail.
- **Nothing was fetched or read.**

**Validation of re-review 2's fixes (2026-12-13).**
- **The collection module:** 65 passed.
- **Full suite 5, at `5a78f39`:** 9,696 passed, 3 skipped, 1 xfailed and 0
  failed in 6,810.30s, with the known xfail.
- **Nothing was fetched or read.**

**What follows the review, on the owner's PC.**
- **The store** is the run store, the private repository's worktree fixed
  at `f36ad14` (RBT-103's ruling).
- **One commit.** Every step from `build` to `record` runs at one
  reviewed public commit, with no uncommitted tracked change. Nothing is
  committed publicly between them.

1. `python -m btc_predictor.research_backtest.holdout_collect collect
   --store /home/wlodzimierrr/backtest_evidence_v2_runs`, with the
   research database's write credentials in the environment.
2. `build`, then `verify`, with the research database's read
   credentials.
3. `verify` again, then `btc_predictor/research_backtest/trend_launch.sh
   run --plan-kind HOLDOUT --store
   /home/wlodzimierrr/backtest_evidence_v2_runs --plan-id
   rbt106_holdout_v1 --ticket RBT-106`.
4. `holdout_collect check-plan`: the plan binds the verified inputs. On a
   mismatch, the owner's ruling below applies, and nothing further runs.
5. `verify`, `report` and `verify-report`, launched the same way.
6. `holdout_collect record`: the private closure record. It names the
   word.
7. The word, the rule and V8 §15's limitations in this track's RBT-106
   record and `CURRENT_STATE.md`, never a per-venue value. The private
   repository's copy committed.
8. The run's independent check.
9. The guard re-shut, and RBT-106 closed.

### RBT-106 code review 1 (2026-12-13): FAIL

A new Codex xHigh session reviewed `459343c` against the freeze commit
`0351834`. It ran report-only, with synthetic venue and database fakes, and
accessed no real observation.

**What holds:**
- **The binding.** All 452 source digests match the freeze. So do the 16
  non-Python files and the 139 modules the holdout run loads, the guard
  line normalized, and no path from the holdout commands reaches the
  collection or the transport.
- **The rulings' route:** the providers, the logged fetcher, the
  insert-only persistence, the one allowlist host, and the V1 tests'
  open-period form.
- **The guard** refuses every command before any data source opens.
- **Existing behavior.**
- **The synthetic path to the one run.**

**Findings, all CONFIRMED:**

| Id | Severity | Finding |
| --- | --- | --- |
| C1 | P1 | The empty-window count and the hours compared at the read-back do not establish the values. BTC-020 inserts with `ON CONFLICT DO NOTHING` and returns the bars it attempted, so a competing insert after the count could hold a different candle under the same key. All units would complete, and `build` and `verify` would pass. |
| C2 | P2 | A stop after a unit's database commit and before its `DONE.json` strands it. RBT-003 replays the prepared read, but the persistence then finds the rows already held and refuses. |
| C3 | P2 | `build` and `verify` stage the three value-bearing files for the loader's check in the system's temporary directory, outside the private evidence repository. |
| C4 | P2 | A refused attempt, for example a page with a candle outside the window, leaves no durable record of its requests: the log stays in memory and no unit directory is written. |
| C5 | P2 | A Bitstamp object repeating `data` or `ohlc` keeps only its last member, so a candle outside the window in an earlier member passes the boundary check. |
| C6 | P2 | Nothing ties the one run to the files that passed `verify`. A valid replacement file would be accepted by the frozen loader and bound by the plan. |
| C7 | P3 | The build accepts a re-request summary whose returned and still-missing hours do not partition the requested ones, and `verify` takes the record's ticket and code commit from the record under test. |

The notes overstate what the count and `verify` prove, and
`CURRENT_STATE.md` keeps a stale sentence.

**Owner question.** The frozen report index omits the classification word,
and the frozen private report omits V8 §15's named limitations. Where are
the word with its rule published, and where do the limitations go beside
the result?

**Disposition.** C1-C7 are fixed within the rulings, as distinct commits,
after the owner's answer, then re-reviewed. Nothing is collected before.

### RBT-106 owner ruling on the word's and the limitations' place (2026-12-13)

On code review 1's owner question, the owner chose the recommended option:
**the track record plus a private record.** The frozen holdout report's
public index carries no word, and the frozen private report carries no
limitations; neither can change after the freeze. So:
- **Publicly:** as each add-on's keep word was published, the
  classification word and the preregistered rule go in the track's RBT-106
  record and in `CURRENT_STATE.md`, with V8 §15's named limitations quoted
  beside them.
- **Privately:** a closure record next to the plan and report in the
  private repository holds the per-venue values, the word, the rule and
  the limitations. It lies outside the report's own directory, which
  `verify-report` requires to hold the report alone.

### RBT-106 code re-review 1 (2026-12-13): FAIL

In the same Codex session, at `f63812a`. The binding still holds: all 452
digests, the 16 non-Python files and the 139 modules the holdout run
loads, the guard line normalized. Nothing real was accessed.

**The findings of review 1:**

| Id | Status | What remains |
| --- | --- | --- |
| C1 | PARTLY FIXED | The recovery also runs for a unit read afresh. A fresh store would adopt matching rows already held, as if this unit had persisted them. |
| C2 | FIXED | |
| C3 | FIXED | |
| C4 | PARTLY FIXED | 1. A refusal RBT-003 raises after the unit's read returns, at a resumed read, leaves no record. 2. A refusal before any request takes the previous unit's log. 3. A process killed by a signal after a page leaves none. Each attempt needs its own log, written as responses arrive. |
| C5 | FIXED | |
| C6 | PARTLY FIXED | A replaced file with a `COLLECTION.json` rewritten to match, and a plan made from it, passes `check-plan` though `verify` refuses. The handoff must rest on the record that passed verification. |
| C7 | PARTLY FIXED | `verify` accepts any ancestor holding the same collection code as the build commit. The exact commit needs an independent anchor. |

**New findings, all CONFIRMED:**

| Id | Severity | Finding |
| --- | --- | --- |
| D1 | P1 | `record` takes the classification from whatever report it reads. A report replaced after `verify-report` would be recorded with its word. |
| D2 | P2 | `record` follows a linked directory under the store, so the value-bearing closure record could be written outside the private repository. |
| D3 | P2 | `check-plan` accepts another plan id and empty or partial venue maps, and reads files named by the ledger's own metadata, an absolute path included. |

The notes overstate the attempts' records, what `check-plan` proves and
where the closure record is confined.

**Owner question.** If `check-plan` finds a mismatch after the frozen
runner has begun, which the runner never lets run twice, what record is
published?

**Disposition.** Fixed as distinct commits, then re-reviewed. Nothing is
collected before.

### RBT-106 owner ruling on a mismatch found by `check-plan` (2026-12-13)

On re-review 1's owner question, the owner chose the recommended option.
If `check-plan` finds, after the one run has begun, that the plan does not
bind the verified inputs:
- **The run does not count,** and no classification word is published.
- **A value-free incident record** goes in this track and
  `CURRENT_STATE.md`. It names the inputs that differ, by digest only.
- **RBT-106 becomes BLOCKED** until the owner rules what follows. Under V8
  §16, the holdout is treated as spent.

### RBT-106 code re-review 2 (2026-12-13): FAIL

In the same Codex session, at `d0094bc`. The binding still holds, and
nothing real was accessed.

**Status of each finding:**

| Id | Status | What remains |
| --- | --- | --- |
| C1 | PARTLY FIXED | An attempt read afresh and refused at the check before persisting still leaves its `PREPARED.json`. A retry resumes it and adopts rows no attempt inserted. Recovery needs evidence that an attempt began inserting this read's rows. |
| C2, C3, C5, C6, C7, D1 | FIXED | |
| C4 | PARTLY FIXED | RBT-003's transport retries inside one call, so a `503` answered before a `200` never reaches the journal. |
| D2 | PARTLY FIXED | A directory swapped for a link between its check and the publisher's write would take the closure record outside the store. |
| D3 | PARTLY FIXED | `check-plan` compares the freeze's id, not its digest, and not the plan's entries and window. |

**New finding:**

| Id | Severity | Finding |
| --- | --- | --- |
| E1 | P2, CONFIRMED | A journal line is written with one `os.write`, whose count is ignored, so a short write would leave a truncated journal under a completed attempt. |

The notes overstate the recovery's evidence, the journal's coverage, the
freeze check and the record's confinement. No owner question.

**Disposition.** Fixed as distinct commits, then re-reviewed. Nothing is
collected before.

### RBT-106 code re-review 3 (2026-12-13): FAIL

In the same Codex session, at `e864aaa`. The binding still holds, and
nothing real was accessed.

**Status of each finding:**

| Id | Status | What remains |
| --- | --- | --- |
| C1 | PARTLY FIXED | The intent shows an insert was planned, not that it happened. An attempt stopped after its intent and before its first insert, followed by another writer inserting matching bars, lets the retry adopt them. |
| C2, C3, C5, C6, C7, D1, D3 | FIXED | |
| C4 | PARTLY FIXED | The retried exchanges are kept; the opener's wrapper brings the new finding F1. |
| D2 | PARTLY FIXED | A directory moved outside the store after it is opened still takes the writes made through its descriptor. |
| E1 | PARTLY FIXED | A journal whose last line fails after `DONE.json` leaves a unit that the retry skips and the build accepts, with no outcome journaled. |

**New findings, both CONFIRMED:**

| Id | Severity | Finding |
| --- | --- | --- |
| F1 | P2 | The journal's opener reads a response's body before RBT-003's transport refuses a response from another URL. A failure on that read becomes a retry, where the transport would have refused. |
| F2 | P2 | `build` creates its files under the process's umask. Under umask `077` they are `0400`, which `verify` refuses as not the read-only `0444`. |

The notes overstate what the intent proves, the opener's transparency and
the moved directory's confinement, and still name the V2 publisher for
`build`. No owner question.

**Disposition.** Fixed as distinct commits, then re-reviewed. Nothing is
collected before.

### RBT-106 code re-review 4 (2026-12-13): FAIL

In the same Codex session, at `df430b8`. The binding still holds, and
nothing real was accessed.

**Status of each finding:**

| Id | Status | What remains |
| --- | --- | --- |
| C1 | PARTLY FIXED | The ingestion instant is checked at recovery, not after a fresh insert. A same-key row with the same values but another writer's instant, inserted between the check before persisting and the insert, passes. |
| C2, C3, C5, C6, C7, D1, D3, F2 | FIXED | |
| C4 and F1 | PARTLY FIXED | An `HTTPError` answered from another URL still has its body read, and is journaled under the requested URL. |
| D2 | PARTLY FIXED | The walk after the rename compares the parent only. The new directory itself, moved out of the store just after the rename, keeps the record there. |
| E1 | PARTLY FIXED | Any earlier `DONE` journal with the same responses counts, even a `--no-persist` attempt's. A persisting attempt whose last line failed passes on that dry run's journal. |

**New finding:**

| Id | Severity | Finding |
| --- | --- | --- |
| G1 | P2, CONFIRMED | The writer's rollback reopens its directory by name and removes the file names it expects. With its output moved and a replacement put at its name, it removes the replacement and leaves its own output. |

The notes overstate the persisted completion's binding, the wrong-origin
guarantee for errors and reading 7's confinement. No owner question.

### RBT-106 owner ruling on same-account file-system races (2026-12-13)

After re-review 4, the owner chose the recommended option. Processes of
the owner's own account that move the store's directories during the
collection are outside RBT-106's threat model. Any such process can move
any file at any time, even after a write has finished, so no writer can
guarantee where its files stay.

**A named residual.** Each write goes through directory descriptors from
the store's root. Right after its rename, it walks from the root again to
the very directory it wrote into, and removes its own files, by their
identity, if they moved. A move after that check is the residual. Real
defects still block: wrong rows, lost evidence, or a wrong word.

### RBT-106 code re-review 5 (2026-12-14): FAIL

In the same Codex session, at `2bc1370`, under the owner's ruling on
same-account races. The binding still holds, and nothing real was
accessed.

**Status of each finding:**

| Id | Status | What remains |
| --- | --- | --- |
| C1-C7, D1, D3, F1, F2, G1 | FIXED | |
| D2 | PARTLY FIXED | See H2. |
| E1 | PARTLY FIXED | A journal whose final fsync failed after its last line was written still completes its unit at the retry and the build. So does a journal with a line removed, such as a retried `503`. The check binds the last line and the received digests, not a whole, durably finished journal. |

**New findings, both CONFIRMED:**

| Id | Severity | Finding |
| --- | --- | --- |
| H1 | P2 | The read-back does not bind the rows' ingestion instants. A row whose `ingested_at` changed after the collection passes, and the input files differ. |
| H2 | P3 | A failure reopening the store's root during the walk after the rename skips the rollback, and leaves the written directory at its name. |

No owner question.

### RBT-106 code re-review 6 (2026-12-14): FAIL

In the same Codex session, at `4a55f1b`, under the owner's ruling on
same-account races. The binding still holds, and nothing real was
accessed.

**Status of each finding:**

| Id | Status | What remains |
| --- | --- | --- |
| C1-C7, D1-D3, F1, G1, H2 | FIXED | |
| E1 | PARTLY FIXED | 1. A failed directory sync after the journal's rename leaves a finished journal, which the retry skips to and the build accepts. 2. A failed sync of a response line leaves the footer's digest short of a line written. |
| F2 | PARTLY FIXED | A umask removing the owner's read keeps the writer from opening its own partial directory, which then strands it. |
| H1 | PARTLY FIXED | A persisting re-request can run against a dry run's first pass, which names no instant. With `--keep-going`, after the persisting first pass refused, it would insert its rows. The build refuses later, but the rows are written. |

No owner question.

### RBT-106 code re-review 7 (2026-12-14): FAIL

In the same Codex session, at `cbe81d4`, under the owner's ruling on
same-account races. The binding still holds, and nothing real was
accessed.

**Status of each finding:** C1-C7, D1-D3, F1, F2, G1, H1 and H2 FIXED. E1
is PARTLY FIXED, with the two findings below.

**New findings, both CONFIRMED:**

| Id | Severity | Finding |
| --- | --- | --- |
| I1 | P2 | A line write that fails partway leaves a torn line. The journal's close then appends its footer to it and finishes the journal, which can no longer be read. |
| I2 | P2 | Two collections overlapping on one unit can replace each other's finished journal under the same number. RBT-003's prepare can also displace a `DONE.json` written meanwhile. |

No owner question.

### RBT-106 code re-review 8 (2026-12-14): FAIL

In the same Codex session, at `7a0058e`, under the owner's ruling on
same-account races. The binding still holds, the I2 overlap fix works,
and nothing real was accessed.

**Status of each finding:** all but E1 (through I1) and H2 FIXED.

**Findings:**

| Id | Severity | Finding |
| --- | --- | --- |
| I1 | P2, CONFIRMED | Still open. An interruption between the parts of a line write is no `OSError`, so the journal is not marked torn. The interruption's own outcome line is then appended to the torn line and the journal finished. |
| J1 | P3, CONFIRMED | An interruption just after the writer's rename takes effect, and before its rollback is active, leaves the written directory at its name. A retry then refuses as the name exists. |
| J2 | P3, CONFIRMED | A lock file made under a umask removing the owner's write is read-only, so the next command cannot reopen it for writing. |

The notes still call a journal's finishing a rename in places, and
overstate the torn-journal and after-rename guarantees. No owner
question.

### RBT-106 code re-review 9 (2026-12-14): FAIL

In the same Codex session, at `1338450`, under the owner's ruling on
same-account races. The binding still holds. The complete 18-entry plan
passed a synthetic handoff through `record`. Nothing real was accessed.

**Status of each finding:** all but I1 and J1 FIXED, J2 included.

| Id | Severity | Status |
| --- | --- | --- |
| I1 | P2, CONFIRMED | Still open on the opener's path. After a torn exchange line, the wrapper's own failure line is written whole, which clears the torn mark, and the journal is finished malformed. |
| J1 | P3, CONFIRMED | Partly open. A failed reopen of the root takes the walk's not-in-place branch, which removes the files but not the emptied directory. A retry then refuses as the name exists. |

The notes overstate both. No owner question.

### RBT-106 code re-review 10 (2026-12-14): FAIL

In the same Codex session, at `f9e8a43`, under the owner's ruling on
same-account races. I1 and J1 are fixed, and every finding but C4 and E1
is fixed. The binding still holds, and the full 18-entry synthetic
handoff passed. Nothing real was accessed.

**New finding:**

| Id | Severity | Finding |
| --- | --- | --- |
| K1 | P2, CONFIRMED | A failed exchange's line can be lost while the journal stays acceptable. Creating the journal, or syncing its header, can fail just as the first exchange fails. The best-effort failure line is then never written. The transport retries successfully, and `collect`, `build` and `verify` accept a journal missing the retried exchange. |

No owner question.

### RBT-106 code re-review 11 (2026-12-15): PASS

In the same Codex session, at `bee4d8f`, under the owner's ruling on
same-account races. Every finding, C1-C7, D1-D3, E1, F1, F2, G1, H1, H2,
I1, I2, J1, J2 and K1, is FIXED. There is no new finding and no owner
question.
- **The binding holds:** all 452 freeze digests, the 16 non-Python files,
  the 139 modules the holdout run loads, the guard line normalized, and
  the 18 frozen plan entries.
- **The handoff passed:** all 18 entries, at one commit, with synthetic
  inputs, through `build`, `verify`, the runner, `check-plan`, report
  verification and the write-once private `record`.
- **Nothing real was accessed.**

**RBT-106's code review is closed.** Next comes the collection, on the
owner's PC, by the notes' "What follows the review".

### RBT-106 the collection's first start, and the owner's ruling on values finer than the column (2026-12-16)

**The first start.** The owner started the collection and run sequence at
`b816b2e`, with the research database's variables in its environment. A
step script ran the reviewed steps in order, stopping at the first
failure.
- **Its checks passed:** the five variables present, the checkout a clean
  `b816b2e`, the run store at `f36ad14`.
- **The collection's first unit, Bitfinex's first collection, refused**
  at its read: `RESPONSE_SHAPE_REFUSED`, a volume "not a value
  raw.btc_ohlcv holds exactly". Bitfinex's JSON numbers can carry float
  residue finer than the `NUMERIC(38,18)` column's 18 decimal places.
- **What it left:** one value-free journal of that attempt, one exchange
  and one received response, then its REFUSED outcome. No unit was
  prepared, nothing reached the database, and nothing else ran.

The check had never met live data. RBT-003's re-request found every hour
still missing. The development window's bars went into `raw.btc_ohlcv`
through BTC-020's insert, where the column itself rounds a value finer
than 18 places.

**The ruling.** The owner chose the recommended option: round as the
column does.
- A value finer than 18 decimal places is rounded to 18, half away from
  zero, before it is digested and persisted. That is the value
  `raw.btc_ohlcv` would store, as the development bars were stored.
- Each unit's summary records how many values were rounded, a count, no
  value.
- A value of `10^20` or more, after rounding, still refuses.

The change is made, tested, and re-reviewed before the collection starts
again.

### RBT-106 code re-review 12 (2026-12-17): FAIL

In the same Codex session, at `7a46927`. `column_value` matched an
independent model of `NUMERIC(38,18)` in all 3,027 cases: ties on both
sides of zero, negative zero, exponent spellings, the largest value, the
carry into `10^20`, and up to 16,000 fractional digits. Every earlier
finding is still fixed. The binding holds. The 18-entry synthetic handoff
passed with rounded inputs. Nothing real was accessed.

**New findings, all CONFIRMED:**

| Id | Severity | Finding |
| --- | --- | --- |
| L1 | P2 | A positive price can round to zero, such as `4e-19`. The unit is prepared, and the table's positive-price check then rejects the insert outside the refusal path. |
| L2 | P2 | A long spelling of an exact value, such as `1.` and 4,400 zeros, compares equal to its column value, so it is kept as spelled. Digesting it then exceeds Python's integer-conversion limit. |
| L3 | P3 | The read-back accepts a rounded count above the unit's values. |

No owner question.

### RBT-106 code re-review 13 (2026-12-17): PASS WITH NON-BLOCKING FINDINGS

In the same Codex session, at `579e483`. L1 and L3 are FIXED. L2 is fixed
but for one edge, M1 below. Every earlier finding is still fixed.
- **The rounding:** `column_value` matched an independent model in 3,030
  cases.
- **The binding holds,** and the 18-entry synthetic handoff passed.
- **Nothing real was accessed.**

| Id | Severity | Finding |
| --- | --- | --- |
| M1 | P3, PLAUSIBLE | A zero spelled with a huge exponent, such as `-0E+1000000000000`, keeps that exponent into the database bind. PostgreSQL may reject an exponent outside its numeric input range after the unit is prepared. Giving zero a bounded scale keeps its value and the count. |

No owner question from the review.

### RBT-106 focused check of the M1 fix (2026-12-17): PASS

In the same Codex session, at `b2fdca4`. M1 is FIXED. Independent
probes passed 102 zero spellings through all three venues to the digest
and the bind as a plain `0`, and six nonzero controls still counted their
rounding. The diff since re-review 13 holds only the fix, its tests and
the docs. There is no new finding, and nothing real was accessed.

**The code review of the rounding is closed.** The collection starts
again from this record's commit, on the owner's PC. Nothing is committed
publicly between `build` and `record`.

### RBT-106 the collection and the one holdout run (2026-12-17)

**Where.** On the owner's PC, at the public commit `968d653`, with no
uncommitted tracked change. The run store was the private repository's
worktree at `f36ad14`. The owner started the step script with the
research database's variables in its environment. Its checks passed, and
every step ran in order, each only after the one before had succeeded.

**The steps:**
1. **`collect`:** all six units DONE. Each venue's first collection, then
   its re-request.
   - Bitstamp and Coinbase returned every hour.
   - Bitfinex's first collection missed six hours. Its re-request returned
     none of them, so they stay preserved gaps.

   The first start's refused attempt journal stays beside the new ones.
2. **`build`:** the three input files and `COLLECTION.json`, written
   read-only.
3. **`verify`, twice,** the second just before the launch: the inputs
   reproduced byte for byte.
4. **The one run,** under `trend_launch.sh`: plan `rbt106_holdout_v1`, its
   18 entries written to the ledger before any run, all 18 COMPLETED.
5. **`check-plan`:** the plan binds the verified holdout inputs, so the
   run counts.
6. **`verify`:** the run reproduced byte for byte, 57 files.
7. **`report` and `verify-report`:** the report reproduced byte for byte.
8. **`record`:** the private closure record.

**The classification word: SUPPORTIVE.** By the preregistered rule,
quoted from the record:

> over the holdout, from 2026-01-01 00:00 to the run's end, at base, the frozen candidate's Calmar compared with B2's on each venue: supportive when higher on all three venues, contradictory when lower on all three, inconclusive otherwise, including a tie, a split or an undefined Calmar (owner ruling on RBT-105, 2026-12-09)

The per-venue comparisons stay private, in the closure record.

**V8 §15's named limitations, beside the result:**
- The holdout lies in the past. The owner and the implementers may know the market's broad path in 2026-H1. What limits the risk: the core's values were fixed from published research and a stated risk preference, before any 2026 observation was collected, and each add-on's form is fixed before its development test. It is not removed. It is reported beside the holdout result.
- Six months is little evidence. A Sharpe ratio of 1 over six months gives t ≈ 0.7, so inconclusive is a likely and honest outcome.
- The development window was seen before. V7's evaluation window lies inside it and was examined for the V1 champion (RBT-007, RBT-007A). That diagnosis informed the decision to rethink the strategy, not the core's values.
- Modelling simplifications. Single-venue fills at the next hourly open. A provisional cost ladder (BTC-181 PROVISIONAL_RESEARCH_CALIBRATABLE). Perpetual-style carry under stress applied to a spot holding. No market impact beyond the ladder's slippage.

**Evidence status.** Non-certifying research evidence only: the result
is not Phase-1, EPIC X or BTC-019 authority. By V8 §12, the holdout is
spent.

**Where the evidence lies.**
- **Private:** the plan, the report, the closure record, the holdout
  inputs and the collection's evidence, committed in the private
  repository as `19509ac`.
- **Public:** the plan's and the report's value-free indexes,
  `rbt106_holdout_v1_index.json` and
  `rbt106_holdout_v1_report_index.json`, committed with this record.

**Next:** the run's independent check, then the guard re-shut and
RBT-106 closed.

### RBT-106 the run's independent check (2026-12-17): PASS WITH NON-BLOCKING FINDINGS

In the same Codex session, at `dbc6488`, on a value-free record staged
read-only outside the private repository. The record held:
- the step logs;
- `COLLECTION.json`;
- every attempt journal;
- the private commit's file manifest;
- the commits.

The check opened no private result.

**What was confirmed:**
- **The code:** only docs changed between the focused check and the run
  commit `968d653`. The freeze binding holds.
- **The sequence:** the documented order, every step passing. The first
  start refused before anything was prepared.
- **The evidence:** the 94 private files match their manifest, and the plan
  and report digests agree across the manifest and the public indexes.
  - The planned ledger, rebuilt from the public freeze and the collection
    record, matches by digest.
  - The 18 result digests agree across the records.
- **The journals:** all seven have valid footers, and the six completing
  ones tie to their `DONE.json` and the collection record.
- **The publication:** the word, the rule and the limitations, with no
  per-venue value. The holdout is spent.

**Finding:**

| Id | Severity | Finding |
| --- | --- | --- |
| R1 | P3, CONFIRMED | `CURRENT_STATE.md` gave the rule and V8 §15's limitations in brief, not in full. Fixed in this record's commit, with both copied from the closure record. |

No owner question. Next: re-shut the guard, restore the two V1 frozen-code
tests, and close RBT-106.

## Next EPIC Y V2 tasks

| ticket | task | status |
| --- | --- | --- |
| RBT-101 | `ADOPT_TREND_CORE_RULEBOOK_AND_POLICY_V8` | DONE (2026-12-01) — independent xHigh second re-review PASS (no finding); implementation `c41f209`; review FAIL (F1 P1, F2-F9 P2, F10-F11 P3), fixes `87d10fc`..`fd7f775`; re-review FAIL (N1-N3 P2, N4 P3), fixes `043d383`..`b634e5d`; owner rulings on both |
| RBT-102 | `IMPLEMENT_TREND_CORE_V1` | DONE (2026-12-03) — independent xHigh sixth re-review PASS (no finding); implemented 2026-12-02 (`4f8e3ae`; guard rulings `7979e47`, `f3764ea`); review FAIL 2026-12-02 (F1-F4 P2, F5 P3); fixes `8bc6f91`..`1db7f53` validated; re-review FAIL 2026-12-02 (N1-N3 P2, N4 P3); fixes `1d4026d`..`0d78c99` validated; second re-review FAIL 2026-12-02 (R1-R2 P2); fixes `54b1f34`, `e82b040` validated; third re-review FAIL 2026-12-03 (T1 P2); fix `ff5d59a` validated; fourth re-review FAIL 2026-12-03 (U1 P2); fix `586788f` validated; fifth re-review FAIL 2026-12-03 (V1 P2); fix `d365ff8` validated; owner rulings on each |
| RBT-103 | `DEVELOPMENT_BACKTEST_TREND_CORE_V1` | DONE (2026-12-04) — the independent xHigh check of the run PASS (no finding); code `dd9627d`; code review FAIL (F1-F2 P2), re-review FAIL (N1 P2, N2 P3), second re-review PASS (no finding); owner rulings on each; run `rbt103_dev_v1` at `479d317` (private `b61ac36`) reproduced byte for byte; the core's go/no-go: GO |
| RBT-104 | `TEST_TREND_CORE_ADDONS_V1` | DONE (2026-12-09) — A1-A5 tested one at a time under V8 §9, all `NOT_KEPT`: A1 `rbt104_a1_v1` at `65055f6`, A2 `rbt104_a2_v1` at `5a9e8c9`, A3 `rbt104_a3_v1` at `f2e70f3`, A4 `rbt104_a4_v1` at `612e3cc`, A5 `rbt104_a5_v1` at `2796d25`; each spec, code, run and run check independently reviewed; twelve trials in the ledger; the candidate is the frozen core alone |
| RBT-105 | `FREEZE_TREND_CORE_AND_PREREGISTER_V1` | DONE (2026-12-11) — freeze `rbt105_freeze_v1` made before any 2026 observation, at code `0351834` by `trend_launch.sh` (public record sha256 `300bdbda…d61a`, private `891227a`), reproduced by `verify-freeze`; its independent check PASS WITH NON-BLOCKING FINDINGS (P3 clarified); owner rulings 2026-12-09 on the classification (Calmar against B2 on all three venues at `base`), CR1 (the V2 publisher), the gate (RBT-103's GO for the identical core), the holdout code (written and frozen here), the binding (frozen sources, guard aside) and the inputs' completeness; code review 1 FAIL, re-reviews 1-4 FAIL, review 5 FAIL, re-review 5 PASS with P3s, each fixed as its own commit; last full suite 9,627 passed, 0 failed |
| RBT-106 | `EVALUATE_TREND_CORE_HOLDOUT_ONCE_V1` | IN_PROGRESS — RBT-105 DONE with a go (2026-12-11); bound by the freeze `rbt105_freeze_v1`; owner rulings 2026-12-12: the collection through the RBT-003 path extended to the holdout (Bitstamp's host allowed), the classification word published with the rule only, missing hours re-requested once; the code implemented (`43b068b`, the guard lifted); owner ruling: the guard re-shut at RBT-106's close; full suite PASS (9,654 passed, 0 failed, `0d518e1`); code review 1 FAIL C1-C7 (2026-12-13); fixed, full suite 3 PASS (9,676 passed, 0 failed, `762c16a`); re-review 1 FAIL (C1, C4, C6, C7 partly; D1-D3; 2026-12-13); fixed, full suite 4 PASS (9,686 passed, 0 failed, `bf28941`); re-review 2 FAIL (C1, C4, D2, D3 partly; E1; 2026-12-13); fixed, full suite 5 PASS (9,696 passed, 0 failed, `5a78f39`); re-review 3 FAIL (C1, C4, D2, E1 partly; F1-F2; 2026-12-13); fixed, full suite 6 PASS (9,702 passed, 0 failed, `8baaedf`); re-review 4 FAIL (C1, C4/F1, D2, E1 partly; G1; 2026-12-13); fixed, full suite 7 PASS (9,705 passed, 0 failed, `51a8172`); re-review 5 FAIL (E1, D2 partly; H1-H2; 2026-12-14); fixed, full suite 8 PASS (9,711 passed, 0 failed, `f73d5dc`); re-review 6 FAIL (E1, F2, H1 partly; 2026-12-14); fixed, full suite 9 PASS (9,716 passed, 0 failed, `d3bbb6c`); re-review 7 FAIL (E1 partly: I1-I2; 2026-12-14); fixed, full suite 10 PASS (9,719 passed, 0 failed, `d9d908a`); re-review 8 FAIL (I1; J1-J2; 2026-12-14); fixed, full suite 11 PASS (9,722 passed, 0 failed, `95d290a`); re-review 9 FAIL (I1, J1; 2026-12-14); fixed, full suite 12 PASS (9,726 passed, 0 failed, `16747ee`); re-review 10 FAIL (K1; 2026-12-14); fixed, full suite 13 PASS (9,728 passed, 0 failed, `9190e1a`); re-review 11 PASS (2026-12-15), code review closed; collection's first start refused at a Bitfinex volume finer than the column (2026-12-16, nothing persisted); owner: round as the column does; change made, full suite 14 PASS (9,744 passed, 0 failed, `746e53f`); re-review 12 FAIL (L1-L3; 2026-12-17); fixed, full suite 15 PASS (9,748 passed, 0 failed, `a51a037`); re-review 13 PASS WITH NON-BLOCKING FINDINGS (M1 P3; 2026-12-17); M1 fixed (owner), full suite 16 PASS (9,752 passed, 0 failed, `8da3d14`); focused check PASS (2026-12-17); collected and run once (2026-12-17, `968d653`): word SUPPORTIVE, private `19509ac`; run check PASS WITH NON-BLOCKING FINDINGS (R1 P3, fixed; 2026-12-17); next the guard re-shut and the close |
