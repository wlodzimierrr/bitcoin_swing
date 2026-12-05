# `swing_v2.0` add-on A1 — futures-basis haircut

**Spec version:** `A1_FUTURES_BASIS_HAIRCUT_V1`

**Status:** approved by the owner on 2026-12-04, before any result of A1
existed (RBT-104).

**Authority:**
- Rulebook v2.0 §14, the add-on framework;
- policy V8 §9, the add-on protocol, and §5, optional inputs.

This file is the spec that policy V8 §9 asks for. Its sha256 is entered in
the research ledger, with A1's configuration, before A1's first run.
- **Before that run,** only a review fix may change it, with the owner's
  approval. The ledger holds only the version that runs.
- **From that run on,** it is never edited. A revision is a new spec with a
  new id, which counts as a trial and needs the owner's decision (V8 §9).

## 1. Purpose

A high futures basis is a sign of crowded leveraged demand. The research
that RBT-101 summarized supports it as information about crash risk, not
as a timing signal. So A1 cuts the core's exposure moderately while the
basis is unusually high against its own recent history. It never adds
exposure.

A1 acts on the basis relative to that history, never on its level or
sign (owner ruling on the spec review, F1, 2026-12-04). A basis that is
still negative, but at least two standard deviations above its own
history, also halves the target. A basis at or below its usual level
never does.

## 2. Form

- **Multiplier.** A1 gives `q_A1 ∈ {0.5, 1}` at each decision. The target
  becomes `w* = s × v × Q`, with `Q = q_A1` while A1 is the only add-on
  tested (Rulebook v2.0 §8).
- **Only a reduction.** `q_A1 ≤ 1`, so A1 can only lower the target.
  Rulebook v2.0's NAV stop and the bounds `0 ≤ w* ≤ 1` are unchanged.
- **Rule.** `q_A1 = 0.5` when `z ≥ 2`, and `q_A1 = 1` otherwise, including
  every negative `z` (§5).

## 3. Inputs (the declared input surface)

- **What A1 reads.** The futures-basis rows of the RBT-003 frozen dataset,
  kept under `FUTURES_BASIS_CONTRACT_V1` (policy V7 §4A, kept by V8 §4):
  - Binance COIN-M BTCUSD quarterly delivery contracts listed at `t`;
  - each row's annualized basis rate, its observation time and its
    availability time;
  - contracts within 7 days of expiry are already excluded by the
    contract.

  A1 reads nothing else: no price, no funding, no other source. The same
  rows serve all three venues.
- **Availability.** A basis row is a `SNAPSHOT` at its hour close `t`,
  available at `t` (V7 §4, kept by V8 §4). At decision instant `D`, A1
  reads only rows whose observation time and availability time are both at
  or before `D`.
- **The hourly average.** `b_t` is the arithmetic mean of the annualized
  basis rate over every row with observation time `t`. This is the
  averaging of the Phase-1 owner `futures_basis_health`
  (`btc_predictor/features/positioning.py`), reused unchanged.

## 4. The value at a decision, and its staleness bound

- **Decisions.** A1 is evaluated at every decision of the core at or after
  its trading start (Rulebook v2.0 §4, §13). Where the core makes no
  decision, as on an incomplete day (§12), A1 is not evaluated.
- **The latest value.** `t_D` is the latest observation time at or before
  `D` among the rows available at `D`. The value used is `b_{t_D}`.
- **Staleness bound: 24 hours.** The value is fresh only when
  `D − 24 hours < t_D ≤ D`. Otherwise A1 drops out (§6).

## 5. The z-score

- **History.** `H` holds the hourly averages `b_t` with
  `t_D − 180 days ≤ t < t_D`.
- **z.** `z = (b_{t_D} − mean(H)) / sd(H)`, where `sd` is the population
  standard deviation (divisor `n`).
- **Owner.** This is the z-score of `futures_basis_health`, with its window
  of 180 days, computed by that owner unchanged, in the trend core's fixed
  numeric context.
- **Defined** only when:
  - `H` holds at least **2,160** hourly averages: half of the window's
    4,320 hours (owner ruling, 2026-12-04);
  - `sd(H) > 0`.

## 6. Drop-out

When A1 cannot be evaluated, `q_A1 = 1`, and the decision record states
why. A1 never blocks a decision.

| Reason | When |
| --- | --- |
| `A1_INPUT_MISSING` | no basis row is available at or before `D` |
| `A1_INPUT_STALE` | the latest value is not fresh (§4) |
| `A1_INSUFFICIENT_HISTORY` | `H` holds fewer than 2,160 hourly averages |
| `A1_ZERO_VARIANCE` | `sd(H) = 0` |

## 7. Warm-up

A1 has no warm-up of its own beyond §5's history rule. The basis rows start
at `2020-06-11 03:00` UTC in the frozen dataset. Nothing before 2020 is
collected, read or used (policy V8 §3). A1 is undefined until §5's history
rule holds.

## 8. Rebalancing

A change in A1's state is **not** a rebalance trigger of its own (owner
ruling, 2026-12-04). Rulebook v2.0 §9 is unchanged. A change of `q_A1`
changes `w*`, so it trades only under §9's existing triggers. For example,
it trades when `|w* − w| ≥ 0.10`.

## 9. The decision record

Each decision record carries A1's state:
- `q_A1`;
- `z`, when it is defined;
- `t_D`;
- the number of hourly averages in `H`;
- the drop-out reason, when there is one.

## 10. The comparison

- **The baseline** is the frozen core `swing_v2.0` alone. No add-on has
  been kept before A1.
- **The runs.** The baseline and the baseline plus A1, each on three
  venues × three rungs.
- **The comparison span** runs per venue to `2026-01-01 00:00` (V8 §9). It
  starts at the later of:
  - the first decision at which A1 is defined (§5) and fresh (§4);
  - the baseline's trading start.
- **The keep criterion** (V8 §9). A1 is kept only if the baseline plus A1
  has a **higher Calmar** (Rulebook v2.0 §18) than the baseline:
  - on all three venues;
  - at the `base` rung;
  - over the comparison span.

  A tie is not kept.
- **If kept,** the research identifier becomes `swing_v2.0+A1`
  (Rulebook v2.0 §14), and A1 joins the baseline for A2.

## 11. Parameters

| Parameter | Value | Status |
| --- | --- | --- |
| Basis definition | `FUTURES_BASIS_CONTRACT_V1` | `INHERITED` (policy V7 §4A, kept by V8 §4) |
| Hourly average | mean across the contracts at `t` | `INHERITED` (`futures_basis_health`) |
| History window | 180 days | `INHERITED` (`futures_basis_health`'s default) |
| Spread | population standard deviation | `INHERITED` (`futures_basis_health`) |
| Minimum history | 2,160 hourly averages | `OWNER_FIXED` (2026-12-04) |
| Threshold | `z ≥ 2` | `CONVENTION` (two standard deviations), owner-approved 2026-12-04 |
| Haircut | `q_A1 = 0.5` | `CONVENTION` (a moderate cut: half), owner-approved 2026-12-04 |
| Staleness bound | 24 hours | `CONVENTION` (one decision interval), owner-approved 2026-12-04 |
| Own rebalance trigger | none | `OWNER_FIXED` (2026-12-04) |

The values were chosen before any result of A1 existed, without looking at
the basis series. None is tuned.

## 12. Named limitations

- **One source for three venues.** The basis is Binance COIN-M's. It is the
  same for the three spot venues.
- **A changing tenor mix.** The hourly average mixes the listed quarterly
  contracts. That mix changes at each listing, at each expiry and when the
  7-day exclusion starts.
- **One gap.** The frozen dataset's basis has one gap of 96 hours, from
  `2023-08-28 01:00` to `2023-09-01 00:00`. A1 drops out at the decisions
  whose latest value is then stale.
- **The evidence.** The published evidence (*Crypto Carry*) is about crash
  risk, on a sample ending in early 2022. It does not show that a basis
  haircut improves a trend strategy. This test is development evidence
  only (V8 §6).
