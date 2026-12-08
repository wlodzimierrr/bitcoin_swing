# `swing_v2.0` add-on A4 — distant emergency stop

**Spec version:** `A4_DISTANT_EMERGENCY_STOP_V1`

**Status:** approved by the owner on 2026-12-08, before any result of A4
existed (RBT-104). The owner chose its form and values that day. This
file, written the same day, records them.

**Authority:**
- Rulebook v2.0 §14, the add-on framework, and §5, §8 and §9, the
  sub-rules, the target and rebalancing it acts through;
- policy V8 §9, the add-on protocol.

This file is the spec that policy V8 §9 asks for. Its sha256 is entered in
the research ledger, with A4's configuration, before A4's first run.
- **Before that run,** only a review fix may change it, with the owner's
  approval. The ledger holds only the version that runs.
- **From that run on,** it is never edited. A revision is a new spec with a
  new id, which counts as a trial and needs the owner's decision (V8 §9).

## 1. Purpose

The core exits a trend only by its sub-rules' exit channels (Rulebook v2.0
§5). The longest sub-rule exits on the lowest close of the previous 80
complete daily bars, so a deep fall can be held for weeks while the long
sub-rules stay `IN`. A4 is a distant emergency stop. It takes the whole
target to zero once the close has fallen 25% from the highest close since
the trend signal turned on, and keeps it there until a fresh breakout.

The stop is distant on purpose: Rulebook v2.0 §2 rules out tight stops,
and §15's "no stops other than the trend exits" describes the core alone.
A4 is meant to fire rarely, on falls the slow exits would still be
holding through. It never adds exposure.

## 2. Form

- **Multiplier.** A4 gives `q_A4 ∈ {0, 1}` at each decision. The target
  becomes `w* = s × v × Q`, with `Q = q_A4` while A4 is the only add-on
  tested (Rulebook v2.0 §8). A1, A2 and A3 were not kept, so none is part
  of `Q`.
- **Only a reduction.** `q_A4 ≤ 1`, so A4 can only lower the target.
  Rulebook v2.0's NAV stop and the bounds `0 ≤ w* ≤ 1` are unchanged.
- **Rule.** `q_A4 = 0` while A4 is stopped (§4), and `q_A4 = 1` otherwise.

## 3. Inputs (the declared input surface)

- **What A4 reads.** Only what the core itself reads at the decision, on
  the run's own venue:
  - the latest complete daily close `c_k` (Rulebook v2.0 §3);
  - the four sub-rules' states and whether each changed at the decision,
    as the core's decision owner computes them (§5), unchanged;
  - the trend signal `s`, the share of sub-rules `IN` (§6).

  A4 reads nothing else: no other venue, no hourly bar, no funding, basis
  or ETF flow, and no fill, holding, cost or NAV. So A4's state is a
  function of the venue's daily closes alone. It is the same on every
  rung.
- **Availability.** These are the core's own values at the decision. They
  read only bars closed by the decision instant (Rulebook v2.0 §4).
- **Staleness bound: none.** A decision exists only with a complete daily
  bar for its day (Rulebook v2.0 §4, §12), so A4's input is never missing
  or stale at a decision. Its value is the decision's own close.

## 4. The state at a decision

- **Decisions.** A4 is evaluated at every decision of the core at or after
  its trading start (Rulebook v2.0 §4, §13), as A1 to A3 are. Where the
  core makes no decision, as on an incomplete day (§12), A4 is not
  evaluated, and its state stays as it was.
- **States.** At each evaluated decision, A4 is in one of three states:

  | State | Meaning | `q_A4` |
  | --- | --- | --- |
  | `NO_SIGNAL` | not stopped, and `s = 0` | 1 |
  | `ACTIVE` | not stopped, and `s > 0`: an episode is running | 1 |
  | `STOPPED` | stopped (below) | 0 |

- **Episodes and the peak.** An *episode* begins at a decision where
  `s > 0` and A4 was in `NO_SIGNAL` at the previous evaluated decision,
  that is, where the trend signal turns on. Before its first evaluation,
  at the trading start, A4 counts as `NO_SIGNAL`, so an episode begins
  there if `s > 0`. An episode also begins at a re-entry (below). While
  the episode runs, its *peak* `P` is the highest complete daily close at
  the decisions from the episode's first decision to the current one,
  both included. The episode ends at a stop: `P` is then frozen at its
  value at the stop, and nothing updates until a re-entry begins a new
  episode (owner ruling, 2026-12-08).
- **The stop.** At a decision where A4 is `ACTIVE` after updating `P`, A4
  stops when

  `c_k ≤ 0.75 × P`,

  that is, when the close has fallen 25% or more below the peak. A4 is
  then `STOPPED` from that decision, with `q_A4 = 0` at it. The stop is
  checked on the daily close at decisions only, never within a day.
- **Re-entry.** While A4 is `STOPPED`, it stays `STOPPED` until a decision
  at which at least one sub-rule changes from `OUT` to `IN` (Rulebook
  v2.0 §5): a fresh breakout. At that decision A4 is `ACTIVE` again, with
  `q_A4 = 1`, and a new episode begins there, with `P = c_k`.
  - A sub-rule that changes from `IN` to `OUT` never lifts the stop. Nor
    does a recovery of the close.
  - While A4 is `STOPPED`, `s` may fall to 0. A4 stays `STOPPED`; it makes
    no difference to the target, which is then 0 anyway.
- **The order of the steps** at each evaluated decision, from A4's state
  at the previous evaluated decision:
  1. If A4 was `STOPPED`: when a sub-rule changes from `OUT` to `IN`, A4
     is `ACTIVE` in a new episode with `P = c_k`; otherwise it stays
     `STOPPED`, and the stopped episode's start, `P` and stop date stay
     as they were.
  2. Otherwise, when `s = 0`, A4 is `NO_SIGNAL`.
  3. Otherwise, a new episode begins with `P = c_k` if A4 was
     `NO_SIGNAL`. Else `P` becomes the larger of `P` and `c_k`. Then A4
     is `STOPPED` if `c_k ≤ 0.75 × P`, and `ACTIVE` otherwise.

  A new episode cannot stop at its first decision, since `c_k = P` there
  and closes are positive.
- **Arithmetic.** `0.75 × P` and the comparison are computed in the trend
  core's fixed numeric context, on the closes as the core reads them.

## 5. Drop-out

A4 never drops out: its input is the core's own, and it exists at every
decision (§3). Rulebook v2.0 §14's missing-input rule therefore never
applies to A4, and its decision record carries no drop-out reason.

## 6. Warm-up

A4 has no warm-up of its own. It is evaluated from the core's trading
start, which is computed mechanically on each venue (Rulebook v2.0 §13):
the decision after the 161st complete daily bar at the earliest, in 2020.
Before the trading start the core issues no order, so A4 has nothing to
act on. Nothing before 2020 is collected, read or used (policy V8 §3).

## 7. Rebalancing

A change in A4's state is **not** a rebalance trigger of its own (owner
ruling, 2026-12-08). Rulebook v2.0 §9 is unchanged, and its existing
triggers cover A4's changes:
- **A stop** sets `w* = 0`. Trigger 3 then sells the whole holding when
  `q > 0`.
- **A re-entry** happens only at a decision where a sub-rule changes
  state, which is trigger 1. The move to the new `w*` then follows §8 to
  §11 as any order does:
  - no order when `Δ = 0`;
  - while the NAV stop is in force, the target stays 0 and nothing is
    bought, but any remaining holding is still sold;
  - a fill can lapse, and a buy can be reduced or skipped for cash, as
    they define.

## 8. The decision record

Each decision record carries A4's state:
- `q_A4`;
- the state: `NO_SIGNAL`, `ACTIVE` or `STOPPED`;
- for `ACTIVE`, the episode's first decision's close date and its peak
  `P` so far;
- for `STOPPED`, the stopped episode's first decision's close date, its
  peak `P` at the stop, and the date of the close at which A4 stopped.
  These stay unchanged until a re-entry.

## 9. The comparison

- **The baseline** is the frozen core `swing_v2.0` alone. A1, A2 and A3
  were not kept (RBT-104-A1 to RBT-104-A3), and no add-on was kept before
  them.
- **The runs.** The baseline and the baseline plus A4, each on three
  venues × three rungs.
- **The comparison span** runs per venue to `2026-01-01 00:00` (V8 §9). It
  starts at the later of:
  - the first decision at which A4's input is defined: the venue's daily
    closes exist from the data window's start, and A4 is evaluated at
    every decision from the trading start (§4);
  - the baseline's trading start.

  So it starts at the baseline's trading start on each venue, and covers
  the baseline's whole trading span.
- **The keep criterion** (V8 §9). A4 is kept only if the baseline plus A4
  has a **higher Calmar** (Rulebook v2.0 §18) than the baseline:
  - on all three venues;
  - at the `base` rung;
  - over the comparison span.

  A tie is not kept.
- **If kept,** the research identifier becomes `swing_v2.0+A4`
  (Rulebook v2.0 §14), and A4 joins the baseline for A5.

## 10. Parameters

| Parameter | Value | Status |
| --- | --- | --- |
| Price series | the run venue's complete daily closes, as the core reads them | `INHERITED` (Rulebook v2.0 §3) |
| Sub-rule states and changes | the core's decision owner, unchanged | `INHERITED` (Rulebook v2.0 §5, §6) |
| Peak | the highest close since the trend signal turned on, or since the last re-entry | `OWNER_FIXED` (2026-12-08) |
| Stop distance | 25% below the peak: `c_k ≤ 0.75 × P` | `OWNER_FIXED` (2026-12-08) |
| Boundary | a close at exactly 75% of the peak stops | `CONVENTION` (A1 to A3's thresholds include their boundary) |
| Check | the daily close, at decisions only | `OWNER_FIXED` (2026-12-08) |
| Multiplier while stopped | `q_A4 = 0` | `OWNER_FIXED` (2026-12-08) |
| Re-entry | the next decision at which a sub-rule changes from `OUT` to `IN`; the peak restarts from that close | `OWNER_FIXED` (2026-12-08) |
| Staleness bound | none: the decision's own close | `INHERITED` (Rulebook v2.0 §4, §12) |
| Own rebalance trigger | none | `OWNER_FIXED` (2026-12-08) |

The values were chosen before any result of A4 existed, without looking at
the price series' falls or at any result. The distance is the middle of
the 20% to 30% range commonly suggested for a stop meant to fire rarely,
a practitioners' convention rather than an established standard. None is
tuned. A4 adds one free parameter, the distance.

## 11. Named limitations

- **Daily closes only.** A fall within a day is seen only at its close,
  and the sale fills at the open of the first hourly bar that starts at
  or after the decision instant, normally the bar starting at it
  (Rulebook v2.0 §10). The loss from the peak at the sale can therefore
  exceed 25%: the close can already be well below 75% of the peak, and
  the price can move again before that open.
- **A fixed distance.** The same 25% applies in calm and volatile periods.
  At an annual volatility of 50%, the core's risk budget, 25% is about ten
  daily standard deviations; at 100%, about five.
- **Few events.** A 25% fall within a running trend is rare, so the
  comparison may rest on a handful of stops per venue, or none. A stop
  that never changes a position gives a tie, which is not kept.
- **Overlap with the trend exits.** By the time the close has fallen 25%,
  the shorter sub-rules have usually exited already. A4 then mostly cuts
  the longer sub-rules' share.
- **Re-entry restores the whole target.** At a re-entry the target is
  `s × v` again, so the sub-rules still `IN` from before the stop return
  with the one that broke out.
- **Re-entry needs a new breakout.** A recovery with no sub-rule breaking
  out anew keeps A4 stopped, however far the close rises.
- **Per venue.** Each venue's closes differ slightly, so A4 can stop on
  one venue and not on another, or on different days.
- **The evidence.** This test is development evidence only (V8 §6).
