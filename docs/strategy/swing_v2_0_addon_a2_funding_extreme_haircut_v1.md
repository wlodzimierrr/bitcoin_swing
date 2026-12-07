# `swing_v2.0` add-on A2 — funding-extreme haircut

**Spec version:** `A2_FUNDING_EXTREME_HAIRCUT_V1`

**Status:** approved by the owner on 2026-12-05, before any result of A2
existed (RBT-104). The owner chose its form and values that day. This
file, written on 2026-12-07, records them.

**Authority:**
- Rulebook v2.0 §14, the add-on framework;
- policy V8 §9, the add-on protocol, and §5, optional inputs.

This file is the spec that policy V8 §9 asks for. Its sha256 is entered in
the research ledger, with A2's configuration, before A2's first run.
- **Before that run,** only a review fix may change it, with the owner's
  approval. The ledger holds only the version that runs.
- **From that run on,** it is never edited. A revision is a new spec with a
  new id, which counts as a trial and needs the owner's decision (V8 §9).

## 1. Purpose

High funding means traders pay heavily to hold leveraged long positions:
a sign of crowded long demand. Rulebook v2.0 records that the published
research finds no established 1-6 week edge outside price trends, so A2
is tested as a risk cut, not as a timing signal. A2 cuts the core's
exposure moderately while the 7-day average funding rate is unusually
high against its own recent history. It never adds exposure.

A2 acts only on the upper side, and on the average relative to its
history, never on its level or sign:
- an average at least two standard deviations above its history halves
  the target, even when that average is still negative;
- an average at or below its usual level never does. Nor does a low
  extreme, however far below its history it lies.

## 2. Form

- **Multiplier.** A2 gives `q_A2 ∈ {0.5, 1}` at each decision. The target
  becomes `w* = s × v × Q`, with `Q = q_A2` while A2 is the only add-on
  tested (Rulebook v2.0 §8). A1 was not kept, so it is not part of `Q`.
- **Only a reduction.** `q_A2 ≤ 1`, so A2 can only lower the target.
  Rulebook v2.0's NAV stop and the bounds `0 ≤ w* ≤ 1` are unchanged.
- **Rule.** `q_A2 = 0.5` when `z ≥ 2`, and `q_A2 = 1` otherwise, including
  every negative `z` (§5).

## 3. Inputs (the declared input surface)

- **What A2 reads.** The funding rows of the RBT-003 frozen dataset:
  - Binance USDⓈ-M `BTCUSDT` perpetual, provider `binance_public_data`;
  - one row per settlement: its funding rate, its settlement time `S` as
    its observation time, and its availability time;
  - a settlement whose funding period begins before 2020 is already
    excluded by the dataset (policy V8 §3).

  A2 reads nothing else: no price, no basis, no other source. The same
  rows serve all three venues. A2 does not use a row's
  `funding_interval_hours` (§12).
- **Availability.** A funding rate is a `SETTLEMENT` value, available at
  its settlement `S` (V7 §4, kept by V8 §4). At decision instant `D`, A2
  reads only rows whose observation time and availability time are both
  at or before `D`.
- **The 7-day average.** For each settlement time `t`, `f_t` is the
  arithmetic mean of the funding rate over every row available at `D` with
  observation time in `(t − 7 days, t]`. This is the averaging of the
  Phase-1 owner `funding_health`
  (`btc_predictor/features/positioning.py`), reused unchanged with its
  default window of 7 days.

## 4. The value at a decision, and its staleness bound

- **Decisions.** A2 is evaluated at every decision of the core at or after
  its trading start (Rulebook v2.0 §4, §13). Where the core makes no
  decision, as on an incomplete day (§12), A2 is not evaluated.
- **The latest value.** `t_D` is the latest settlement time at or before
  `D` among the rows available at `D`. The value used is `f_{t_D}`.
- **Staleness bound: 24 hours.** The value is fresh only when
  `D − 24 hours < t_D ≤ D`. A settlement exactly 24 hours old is stale.
  A stale value makes A2 drop out (§6).

## 5. The z-score

- **History.** `H` holds the 7-day averages `f_t`, one per settlement time
  `t` with `t_D − 180 days ≤ t < t_D`.
- **z.** `z = (f_{t_D} − mean(H)) / sd(H)`, where `sd` is the population
  standard deviation (divisor `n`).
- **Owner.** This is the z-score of `funding_health`, with its windows of
  7 and 180 days, computed by that owner unchanged, in the trend core's
  fixed numeric context.
- **Defined** only when:
  - `H` holds at least **270** averages: half of the about 540 in a full
    180-day window, at three settlements a day (owner ruling, 2026-12-05);
  - `sd(H) > 0`.
- **Zero spread is judged exactly.** When every average in `H` is exactly
  equal, as rational numbers, `sd(H) = 0`, even if rounding gives the
  owner a non-zero spread. A2 then drops out. A2 also drops out when the
  owner itself reports zero variance. This is A1's form after A1's code
  review (owner ruling, 2026-12-05), which the owner chose for A2.

## 6. Drop-out

When A2 cannot be evaluated, `q_A2 = 1`, and the decision record states
why. A2 never blocks a decision.

| Reason | When |
| --- | --- |
| `A2_INPUT_MISSING` | no funding row is available at or before `D` |
| `A2_INPUT_STALE` | the latest value is not fresh (§4) |
| `A2_INSUFFICIENT_HISTORY` | `H` holds fewer than 270 averages |
| `A2_ZERO_VARIANCE` | `sd(H) = 0` (§5) |

When more than one reason applies, the record states the first in the
table. A stale decision still records `t_D`, the number of averages in
`H`, and `z` when §5 defines it.

## 7. Warm-up

A2 has no warm-up of its own beyond §5's history rule. The funding rows
start at the settlement of `2020-01-01 08:00` UTC in the frozen dataset.
The dataset holds no earlier settlement, since one would price hours of
2019. Nothing before 2020 is collected, read or used (policy V8 §3). A2
is undefined until §5's history rule holds, about 90 days after the first
settlement.

## 8. Rebalancing

A change in A2's state is **not** a rebalance trigger of its own (owner
ruling, 2026-12-05). Rulebook v2.0 §9 is unchanged. A change of `q_A2`
changes `w*`, so it trades only under §9's existing triggers. For example,
it trades when `|w* − w| ≥ 0.10`.

## 9. The decision record

Each decision record carries A2's state:
- `q_A2`;
- `z`, when it is defined, a stale decision included (§6);
- `t_D`;
- the number of averages in `H`;
- the drop-out reason, when there is one.

## 10. The comparison

- **The baseline** is the frozen core `swing_v2.0` alone. A1 was not kept
  (RBT-104-A1), and no add-on was kept before it.
- **The runs.** The baseline and the baseline plus A2, each on three
  venues × three rungs.
- **The comparison span** runs per venue to `2026-01-01 00:00` (V8 §9). It
  starts at the later of:
  - the first decision at which A2 is defined (§5) and fresh (§4);
  - the baseline's trading start.
- **The keep criterion** (V8 §9). A2 is kept only if the baseline plus A2
  has a **higher Calmar** (Rulebook v2.0 §18) than the baseline:
  - on all three venues;
  - at the `base` rung;
  - over the comparison span.

  A tie is not kept.
- **If kept,** the research identifier becomes `swing_v2.0+A2`
  (Rulebook v2.0 §14), and A2 joins the baseline for A3.

## 11. Parameters

| Parameter | Value | Status |
| --- | --- | --- |
| Funding series | the frozen dataset's Binance USDⓈ-M `BTCUSDT` funding, at settlement | `INHERITED` (RBT-003's frozen dataset; V7 §4, kept by V8 §4) |
| Average window | 7 days, `(t − 7 days, t]` | `INHERITED` (`funding_health`'s default) |
| History window | 180 days | `INHERITED` (`funding_health`'s default) |
| Spread | population standard deviation | `INHERITED` (`funding_health`) |
| Minimum history | 270 averages | `OWNER_FIXED` (2026-12-05) |
| Threshold | `z ≥ 2` | `CONVENTION` (two standard deviations), owner-approved 2026-12-05 |
| Haircut | `q_A2 = 0.5` | `CONVENTION` (a moderate cut: half), owner-approved 2026-12-05 |
| Staleness bound | 24 hours | `CONVENTION` (one decision interval), owner-approved 2026-12-05 |
| Own rebalance trigger | none | `OWNER_FIXED` (2026-12-05) |

The values were chosen before any result of A2 existed, without looking at
the funding series. None is tuned. They repeat A1's, except the minimum
history, which is half of A2's own window.

## 12. Named limitations

- **An assumed cadence.** The spec's counts and dates assume a
  settlement every 8 hours, which the public record does not prove: three
  settlements a day, 21 or 22 in a 7-day window, about 540 in the
  history, about 90 days, the cutoff `2020-01-08 00:00`, early July 2020
  and a value 8 hours old.
- **One source for three venues.** The funding is Binance USDⓈ-M
  `BTCUSDT`'s. It is the same for the three spot venues.
- **Overlapping averages.** Nominally, each 7-day average holds 21
  settlements, and the next one drops one and adds one. The partial first
  averages and the millisecond stamps, below, are the exceptions. So the
  averages in `H` are far from independent, and `z ≥ 2` does not mark the
  rarity it would among independent values.
- **Partial first-week averages.** Nothing before 2020 is read. So the
  averages at settlements before `2020-01-08 00:00` UTC hold fewer than 21
  settlements; the first holds one. They are in `H` at decisions until
  180 days later, in early July 2020.
- **Millisecond stamps.** A settlement can be stamped milliseconds after
  its hour; the last one is stamped `2025-12-31 16:00:00.001` UTC.
  - At a decision at `00:00` UTC, that instant's settlement is visible
    only when it is stamped exactly `00:00`. Otherwise the latest value is
    the settlement of `16:00` the day before, 8 hours old.
  - A 7-day window ends at a settlement `t` and covers
    `(t − 7 days, t]`. When the settlement 7 days before `t` is stamped
    further after its hour than `t` is, it falls inside the window. The
    window then holds 22 settlements instead of 21.
- **No interval normalization.** A2 averages the rates as settled, per
  settlement. It does not scale a rate by its `funding_interval_hours`.
- **The evidence.** Rulebook v2.0 records that the published research
  finds no established 1-6 week edge in input families other than price,
  funding among them. This test is development evidence only (V8 §6).
