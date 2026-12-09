# `swing_v2.0` add-on A5 — adding to winners in place of volatility sizing

**Spec version:** `A5_PYRAMID_SIZING_V1`

**Status:** approved by the owner on 2026-12-09, before any result of A5
existed (RBT-104). The owner chose its form and values that day. This
file, written the same day, records them.

**Authority:**
- Rulebook v2.0 §14, the add-on framework, which names A5 its one planned
  exception: a sizing alternative whose spec states how it replaces or
  changes `v`, still within `w* ≤ 1`;
- Rulebook v2.0 §5-§9, the sub-rules, the volatility estimate, the target
  and rebalancing it acts through;
- policy V8 §9, the add-on protocol.

This file is the spec that policy V8 §9 asks for. Its sha256 is entered in
the research ledger, with A5's configuration, before A5's first run.
- **Before that run,** only a review fix may change it, with the owner's
  approval. The ledger holds only the version that runs.
- **From that run on,** it is never edited. A revision is a new spec with a
  new id, which counts as a trial and needs the owner's decision (V8 §9).

## 1. Purpose

The core sizes every position by volatility: its target is `s × v`, where
`v = min(1, σ* / σ̂)` (Rulebook v2.0 §8). A5 tests the classic alternative
from trend following: adding to winners. A trend starts small, and the
position is added to only as the trend proves itself by rising. A5 tests
that sizing in place of volatility sizing, against the core with
volatility sizing.

Within the core's limits, no leverage and an exposure of at most 1, adding
to winners is a staged build-up to a full position: one quarter when the
trend begins, and a quarter more at each step up, to full size.

## 2. Form

- **A sizing alternative, not a multiplier.** While A5 is carried, it
  replaces the volatility scale `v` (Rulebook v2.0 §8, §14). The target
  becomes

  `w* = s × f`, with `f = n / 4`,

  where `n ∈ {1, 2, 3, 4}` is the number of tranches the current episode
  has earned (§4). `v` is not used. A1 to A4 were not kept, so no `Q`
  applies.
- **Within the bounds.** `0 ≤ s ≤ 1` and `f ≤ 1`, so `w* ≤ 1` always.
  Rulebook v2.0's NAV stop, no leverage and no short are unchanged.
- **Not only a reduction.** Unlike A1 to A4, A5 can hold more than the
  core: where the core's `v` is below `f`, A5's target is the larger. This
  is the exception §14 provides for A5.

## 3. Inputs (the declared input surface)

- **What A5 reads.** Only what the core itself reads at the decision, on
  the run's own venue:
  - the latest complete daily close `c_k` (Rulebook v2.0 §3);
  - the trend signal `s`, the share of sub-rules `IN` (§6), as the core's
    decision owner computes it, unchanged;
  - the volatility estimate `σ̂` (§7), as the decision owner computes it,
    unchanged.

  A5 reads nothing else: no other venue, no hourly bar, no funding, basis
  or ETF flow, and no fill, holding, cost or NAV. So A5's state is a
  function of the venue's daily closes alone. It is the same on every
  rung.
- **Availability.** These are the core's own values at the decision. They
  read only bars closed by the decision instant (Rulebook v2.0 §4).
- **Staleness bound: none.** A decision exists only with a complete daily
  bar for its day (Rulebook v2.0 §4, §12), and `s` and `σ̂` are defined at
  every decision from the trading start (§13). So A5's input is never
  missing or stale at a decision.

## 4. The state at a decision

- **Decisions.** A5 is evaluated at every decision of the core at or after
  its trading start (Rulebook v2.0 §4, §13), as A1 to A4 are. Where the
  core makes no decision, as on an incomplete day (§12), A5 is not
  evaluated, and its state stays as it was.
- **States.** At each evaluated decision, A5 is `NO_SIGNAL` when `s = 0`,
  and `ACTIVE` when `s > 0`, within an episode.
- **Episodes.** An *episode* begins at a decision where `s > 0` and A5 was
  `NO_SIGNAL` at the previous evaluated decision, that is, where the trend
  signal turns on. Before its first evaluation, at the trading start, A5
  counts as `NO_SIGNAL`, so an episode begins there if `s > 0`. The
  episode ends at the first decision where `s = 0`; everything it held is
  then forgotten.
- **The episode's step.** At the episode's first decision, A5 fixes:
  - its start close `c_0`, the close `c_k` there;
  - its step `δ = 2 × σ̂ / √365`, twice the core's daily volatility there:
    the sample standard deviation of the latest 60 one-day log returns,
    doubled (Rulebook v2.0 §7). At an annual volatility of 60%, `δ` is
    about 6.3%.

  Neither changes during the episode.
- **The tranches.** The episode has three levels, `j = 1, 2, 3`. A close
  reaches level `j` when its rise above the start close is at least `j`
  steps:

  `c_k − c_0 ≥ j × δ × c_0`,

  the boundary included. This is `c_k ≥ c_0 × (1 + j × δ)`, written so
  that rounding never lets a positive step reach a level at the episode's
  first decision, where `c_k − c_0 = 0` (owner ruling on the spec
  review's F1, 2026-12-09).

  At each decision of the episode, `n` is 1 plus the number of levels the
  close has reached at this or any earlier decision of the episode. So:
  - `n = 1` at the episode's first decision whenever `δ > 0`, however
    small;
  - `n` never falls within the episode, even when the close falls back
    below a level it reached, or when `s` falls without reaching 0;
  - a close that reaches several levels at once earns all of them;
  - `n` is at most 4.

  `n` *rises* at a decision of the episode when it is larger there than
  at the episode's previous evaluated decision. At the episode's first
  decision it rises when more than the first tranche is earned there.

  When `σ̂ = 0` at the episode's start, `δ = 0`: every level is reached
  at once, since `0 ≥ 0`, and all four tranches are earned at the first
  decision.
- **The order of the steps** at each evaluated decision, from A5's state
  at the previous evaluated decision:
  1. When `s = 0`, A5 is `NO_SIGNAL`, and any episode ends.
  2. Otherwise, a new episode begins if A5 was `NO_SIGNAL`, fixing `c_0`
     and `δ`. Then `n` counts the levels reached, as above, and A5 is
     `ACTIVE`.
- **Arithmetic.** `δ`, the rise `c_k − c_0`, the products `j × δ × c_0`
  and the comparisons are computed in the trend core's fixed numeric
  context, on the closes and `σ̂` as the core computes them.

## 5. Drop-out

A5 never drops out: its input is the core's own, and it exists at every
decision from the trading start (§3). Rulebook v2.0 §14's missing-input
rule therefore never applies to A5, and its decision record carries no
drop-out reason. Where A5 is `NO_SIGNAL`, `s = 0`, so the target is 0
whatever `f` would be.

## 6. Warm-up

A5 has no warm-up of its own. It is evaluated from the core's trading
start, which is computed mechanically on each venue (Rulebook v2.0 §13):
the decision after the 161st complete daily bar at the earliest, in 2020.
At the trading start `σ̂` is defined, so `δ` is too. Nothing before 2020 is
collected, read or used (policy V8 §3).

## 7. Rebalancing

A tranche earned is a **rebalance trigger of its own** (owner ruling,
2026-12-09): a decision at which `n` rises is a state change under
Rulebook v2.0 §9 trigger 1, as a sub-rule's change is. The move to the new
target then follows §8 to §11 as any order does:
- no order when `Δ = 0`;
- while the NAV stop is in force, the target stays 0 and nothing is
  bought, but any remaining holding is still sold;
- a fill can lapse, and a buy can be reduced or skipped for cash, as they
  define.

The other changes of A5's state are covered by §9's existing triggers:
- **An episode's start** happens where a sub-rule changes from `OUT` to
  `IN`, which is trigger 1, or at the trading start, where the signal may
  already be on. There the first tranche is traded under §9's triggers,
  as the core's position is there.
- **An episode's end** sets `s = 0`, so `w* = 0`, and trigger 3 sells the
  whole holding.

Between those, a change of `s` without a change of `n` trades as for the
core, under triggers 1 to 3.

## 8. The decision record

Each decision record carries A5's state:
- the state: `NO_SIGNAL` or `ACTIVE`;
- for `ACTIVE`: `f`, the size fraction in place of `v`; the number of
  tranches `n`; the episode's first decision's close date; `c_0`; `δ`;
  and whether `n` rose at this decision.

A `NO_SIGNAL` record carries none of these: `s = 0` there, so the target
is 0.

The core's own fields, `v` included, are recorded as before. The target
recorded is A5's, `s × f`.

## 9. The comparison

- **The baseline** is the frozen core `swing_v2.0` alone, with its
  volatility sizing. A1 to A4 were not kept (RBT-104-A1 to RBT-104-A4),
  and no add-on was kept before them.
- **The runs.** The baseline and the baseline with A5's sizing in place of
  `v`, each on three venues × three rungs.
- **The comparison span** runs per venue to `2026-01-01 00:00` (V8 §9). It
  starts at the later of:
  - the first decision at which A5's input is defined: the venue's daily
    closes exist from the data window's start, and A5 is evaluated at
    every decision from the trading start (§4);
  - the baseline's trading start.

  So it starts at the baseline's trading start on each venue, and covers
  the baseline's whole trading span.
- **The keep criterion** (V8 §9). A5 is kept only if the baseline with A5
  has a **higher Calmar** (Rulebook v2.0 §18) than the baseline:
  - on all three venues;
  - at the `base` rung;
  - over the comparison span.

  A tie is not kept.
- **If kept,** the research identifier becomes `swing_v2.0+A5`
  (Rulebook v2.0 §14), and A5's sizing replaces `v` in the candidate that
  RBT-105 freezes.

## 10. Parameters

| Parameter | Value | Status |
| --- | --- | --- |
| Price series | the run venue's complete daily closes, as the core reads them | `INHERITED` (Rulebook v2.0 §3) |
| Signal and volatility | the core's decision owner, unchanged | `INHERITED` (Rulebook v2.0 §5-§7) |
| Sizing | `w* = s × n / 4`, in place of `v` | `OWNER_FIXED` (2026-12-09) |
| Tranches | 4 equal tranches; one at the episode's start | `OWNER_FIXED` (2026-12-09) |
| Step | 2 daily volatilities, `δ = 2 × σ̂ / √365` | `OWNER_FIXED` (2026-12-09) |
| When the step is fixed | at the episode's first decision | `OWNER_FIXED` (2026-12-09) |
| Episode | from the signal turning on until `s = 0`; tranches reset then | `OWNER_FIXED` (2026-12-09) |
| Levels | reached when `c_k − c_0 ≥ j × δ × c_0`, `j = 1, 2, 3` | `CONVENTION` (steps measured from the start close); the form of the test `OWNER_FIXED` (2026-12-09, F1) |
| Boundary | a close at exactly a level reaches it | `CONVENTION` (A1 to A4's thresholds include their boundary) |
| Tranches kept within an episode | never removed until `s = 0` | `CONVENTION` (the classic rule: units are held until the exit) |
| Own rebalance trigger | a tranche earned is trigger 1 | `OWNER_FIXED` (2026-12-09) |
| Staleness bound | none: the decision's own close and `σ̂` | `INHERITED` (Rulebook v2.0 §4, §12, §13) |

The values were chosen before any result of A5 existed, without looking at
the price series or at any result. They follow the published forms of
adding to winners: four equal units, as in the classic turtle rules, and
adds spaced by a multiple of volatility from the entry. None is tuned.

## 11. Named limitations

- **No volatility scaling while A5 runs.** A5's size does not shrink when
  volatility rises. In a volatile trend that has earned its tranches, A5
  holds up to `s`, where the core would hold `s × v` with `v` below 1.
- **Tranches are never removed within an episode.** A trend that rises,
  earns its tranches and then falls back keeps them until `s` reaches 0.
  The sub-rules' exits lower `s`, but not `n`.
- **The step is fixed at the episode's start.** A move of volatility
  during the episode does not change the levels.
- **Daily closes only.** A level is reached only by a close, and the add
  fills at the open of the first hourly bar that starts at or after the
  decision instant (Rulebook v2.0 §10).
- **Overlap with the ensemble.** The sub-rule ensemble already builds up a
  trend's share in steps, as longer lookbacks break out. A5 adds a second
  staging on top of it.
- **Per venue.** Each venue's closes differ slightly, so its tranches can
  be earned on different days.
- **The evidence.** The published comparisons of adding to winners and
  volatility sizing are practitioners' studies on futures, with no
  rigorous test on bitcoin known. This test is development evidence only
  (V8 §6).
