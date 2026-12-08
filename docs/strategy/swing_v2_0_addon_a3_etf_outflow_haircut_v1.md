# `swing_v2.0` add-on A3 — ETF-outflow haircut

**Spec version:** `A3_ETF_OUTFLOW_HAIRCUT_V1`

**Status:** approved by the owner on 2026-12-07, before any result of A3
existed (RBT-104). The owner chose its form and values that day. This
file, written on 2026-12-08, records them.

**Authority:**
- Rulebook v2.0 §14, the add-on framework;
- policy V8 §9, the add-on protocol, §4, availability, and §5, optional
  inputs;
- policy V7 §4, ETF flows' availability, which V8 §4 applies unchanged;
- policy V7 §5's fund universe for ETF windows, which V8 does not carry
  and A3 adopts as its own (owner ruling, 2026-12-08).

This file is the spec that policy V8 §9 asks for. Its sha256 is entered in
the research ledger, with A3's configuration, before A3's first run.
- **Before that run,** only a review fix may change it, with the owner's
  approval. The ledger holds only the version that runs.
- **From that run on,** it is never edited. A revision is a new spec with a
  new id, which counts as a trial and needs the owner's decision (V8 §9).

## 1. Purpose

Each US trading day, a US spot bitcoin ETF reports a net flow: the dollars
of shares created less the dollars of shares redeemed. Large net outflows
mean the ETFs' holders are selling. Rulebook v2.0 records that the
published research finds no established 1-6 week edge outside price
trends, so A3 is tested as a risk cut, not as a timing signal. A3 cuts the
core's exposure moderately while the ETFs' 5-day net flow, relative to
their assets, is unusually low against its own recent history. It never
adds exposure.

A3 acts only on the lower side, and on the flow relative to its history,
never on its level or sign:
- a flow at least two standard deviations below its history halves the
  target, even when that flow is still a net inflow;
- a flow at or above its usual level never does. Nor does a high extreme,
  however far above its history it lies.

## 2. Form

- **Multiplier.** A3 gives `q_A3 ∈ {0.5, 1}` at each decision. The target
  becomes `w* = s × v × Q`, with `Q = q_A3` while A3 is the only add-on
  tested (Rulebook v2.0 §8). A1 and A2 were not kept, so neither is part
  of `Q`.
- **Only a reduction.** `q_A3 ≤ 1`, so A3 can only lower the target.
  Rulebook v2.0's NAV stop and the bounds `0 ≤ w* ≤ 1` are unchanged.
- **Rule.** `q_A3 = 0.5` when `z ≤ −2`, and `q_A3 = 1` otherwise,
  including every positive `z` (§5).

## 3. Inputs (the declared input surface)

- **What A3 reads.**
  - The ETF flow rows of the RBT-003 frozen dataset, provider `coinglass`:
    one row per fund and US trading date `T`, with the fund's net flow in
    US dollars, its net assets (AUM) that day, and its availability time.
    The dataset holds eleven US spot bitcoin ETFs. Its first rows are dated
    2024-01-11.
  - Each fund's first US trading date, with its source evidence, as EPIC Y
    V1's preregistration (RBT-006) documents it. Each is checked against
    the fund's first row.
  - The US equity market closures, `US_EQUITY_MARKET_CLOSURE_TABLE_V1`, as
    the frozen dataset's shared snapshot records them. A US trading day is
    a weekday the table does not mark closed.

  A3 reads nothing else: no price, no funding, no basis, no other source.
  The same rows serve all three venues.
- **Availability.** A day's flow and AUM are a `DAILY_PUBLISHED` value.
  The value for US trading date `T` is available at `00:00` UTC on
  calendar day `T + 2`, or at the source's own later time if it supplies
  one (V7 §4, kept by V8 §4). At decision instant `D`, A3 reads only rows
  available at or before `D`. Where a fund and date have several
  revisions, the flow owner takes the latest one available at `D`.
- **The fund universe.** Each window passes the funds whose first US
  trading date is on or before the window's first day. No row before a
  fund's launch is ever invented.
  - This is policy V7 §5's rule for EPIC Y V1. V8 does not carry it, so A3
    adopts it as its own (owner ruling, 2026-12-08).
  - Every such fund counts; none is excluded (owner ruling, 2026-12-07).
- **The 5-day flow.** For a US trading day `T`, `x_T` is the normalized
  5-day flow `ETF_NORM_5D` of the Phase-1 owner `five_day_etf_flow`
  (`btc_predictor/features/flow.py`), reused unchanged. It is called with
  `as_of = D`, `end_date = T`, the universe above and the closure table:
  - the window is the 5 US trading days ending at `T`;
  - `x_T` is the window's net flow, summed over its funds and days,
    divided by the funds' total AUM, each fund's latest at or before `T`;
  - `x_T` is defined only when the owner reports the window complete: each
    fund has a row on each day of the window, and an AUM. A missing row is
    never filled.
  - A window whose first day precedes every fund's launch has no fund.
    `x_T` is then not defined, and the owner is not called, since it reads
    an empty fund list as every fund.

## 4. The value at a decision, and its staleness bound

- **Decisions.** A3 is evaluated at every decision of the core at or after
  its trading start (Rulebook v2.0 §4, §13). Where the core makes no
  decision, as on an incomplete day (§12), A3 is not evaluated.
- **The due date.** `T*_D` is the latest US trading day `T` whose flows are
  due by `D`: `00:00` UTC on `T + 2` is at or before `D`.
- **The latest date.** `t_D` is the latest US trading day, on or before
  `T*_D`, for which some fund has a row available at `D`. A row dated on a
  day that is not a US trading day is never in a window and never sets
  `t_D`. It can still supply its fund's AUM (owner ruling, 2026-12-08).
  The owner keeps, for each fund and date, the latest revision available
  at `D`. It then takes each fund's AUM from the latest such date at or
  before the window's end whose kept revision gives one. The value used
  is `x_{t_D}`.
- **Staleness bound: the latest due date.** The value is fresh only when
  `t_D = T*_D` (owner ruling, 2026-12-07).
  - When no fund's row for `T*_D` is available at `D`, the value is stale,
    and A3 drops out (§6).
  - When only some funds' rows for `T*_D` are available, the value is
    fresh, but its window is incomplete, and A3 drops out too (§6).

## 5. The z-score

- **History.** `H` holds `x_T` for each US trading day `T` with
  `t_D − 180 days ≤ T < t_D` at which `x_T` is defined (§3). A day whose
  window is incomplete is left out, never filled. Over the comparison
  span (§10), a full 180-day window holds 120 to 126 US trading days.
- **z.** `z = (x_{t_D} − mean(H)) / sd(H)`, where `sd` is the population
  standard deviation (divisor `n`).
- **Who computes it.** No Phase-1 owner computes a z-score of
  `ETF_NORM_5D`: the flow score takes such z-scores as inputs. So A3
  computes `z` itself, in the trend core's fixed numeric context, with the
  formula of the Phase-1 owners' z-scores, such as `funding_health`'s,
  which also divide by `n`.
- **Defined** only when:
  - `x_{t_D}` is defined;
  - `H` holds at least **62** values: about half of the 120 to 126 in a
    full 180-day window (owner ruling, 2026-12-07);
  - `sd(H) > 0`.
- **Zero spread is judged exactly.** Each `x_T` in `H` is taken as the
  exact rational ratio of its window's flow sum to its AUM sum, from the
  rows' values. When every one is equal, `sd(H) = 0`, even if rounding
  gives a non-zero spread, and A3 drops out. A3 also drops out when its
  computed `sd(H)` is zero. This is A1's and A2's form.

## 6. Drop-out

When A3 cannot be evaluated, `q_A3 = 1`, and the decision record states
why. A3 never blocks a decision.

| Reason | When |
| --- | --- |
| `A3_INPUT_MISSING` | no row dated on a US trading day on or before `T*_D` is available at `D` |
| `A3_INPUT_STALE` | the latest value is not fresh: `t_D` is before `T*_D` (§4) |
| `A3_WINDOW_INCOMPLETE` | `x_{t_D}` is not defined: a fund lacks a row on a day of the window, or an AUM (§3) |
| `A3_INSUFFICIENT_HISTORY` | `H` holds fewer than 62 values |
| `A3_ZERO_VARIANCE` | `sd(H) = 0` (§5) |

When more than one reason applies, the record states the first in the
table. A stale decision still records `t_D`, the number of values in `H`,
and `z` when §5 defines it at `t_D`.

## 7. Warm-up

A3 has no warm-up of its own beyond §5's history rule.
- **The first rows.** US spot bitcoin ETFs began trading on 2024-01-11, and
  the dataset's first rows are dated that day. Before the decision of
  2024-01-13, the first at which a row is due, A3 drops out with
  `A3_INPUT_MISSING`.
- **The first window.** The first complete 5-day window ends on
  2024-01-18, since 2024-01-15 was a US market holiday. Earlier windows
  begin before the first launch, so they have no fund (§3).
- **The first z.** `H` can first hold 62 values at `t_D = 2024-04-17`,
  used from the decision of 2024-04-19: the 62 US trading days from
  2024-01-18 to 2024-04-16 precede it. That is the earliest date, reached
  only if every window in that period is complete. A missing fund-day
  there would make it later.

Nothing before 2020 is collected, read or used (policy V8 §3); no ETF row
predates 2024.

## 8. Rebalancing

A change in A3's state is **not** a rebalance trigger of its own (owner
ruling, 2026-12-07). Rulebook v2.0 §9 is unchanged. A change of `q_A3`
changes `w*`, so it trades only under §9's existing triggers. For example,
it trades when `|w* − w| ≥ 0.10`.

## 9. The decision record

Each decision record carries A3's state:
- `q_A3`;
- `z`, when it is defined, a stale decision included (§6);
- `t_D`;
- the number of values in `H`;
- the drop-out reason, when there is one.

## 10. The comparison

- **The baseline** is the frozen core `swing_v2.0` alone. A1 and A2 were
  not kept (RBT-104-A1, RBT-104-A2), and no add-on was kept before them.
- **The runs.** The baseline and the baseline plus A3, each on three
  venues × three rungs.
- **The comparison span** runs per venue to `2026-01-01 00:00` (V8 §9). It
  starts at the later of:
  - the first decision at which A3 is defined (§5) and fresh (§4);
  - the baseline's trading start.

  By §7, it starts on 2024-04-19 at the earliest.
- **The keep criterion** (V8 §9). A3 is kept only if the baseline plus A3
  has a **higher Calmar** (Rulebook v2.0 §18) than the baseline:
  - on all three venues;
  - at the `base` rung;
  - over the comparison span.

  A tie is not kept.
- **If kept,** the research identifier becomes `swing_v2.0+A3`
  (Rulebook v2.0 §14), and A3 joins the baseline for A4.

## 11. Parameters

| Parameter | Value | Status |
| --- | --- | --- |
| ETF flow series | the frozen dataset's CoinGlass rows: each fund's net flow and AUM per US trading date | `INHERITED` (RBT-003's frozen dataset) |
| Availability | `00:00` UTC on `T + 2`, or the source's later time | `INHERITED` (V7 §4, kept by V8 §4) |
| Fund universe | the funds launched on or before the window's first day | `OWNER_FIXED` (2026-12-08): V7 §5's rule for EPIC Y V1 |
| Funds excluded | none | `OWNER_FIXED` (2026-12-07) |
| Market calendar | `US_EQUITY_MARKET_CLOSURE_TABLE_V1` | `INHERITED` (the frozen shared snapshot) |
| Flow window | 5 US trading days | `INHERITED` (`five_day_etf_flow`) |
| Normalization | the window's net flow ÷ the funds' total AUM at `T` | `INHERITED` (`five_day_etf_flow`) |
| History window | 180 days | `OWNER_FIXED` (2026-12-07) |
| Spread | population standard deviation | `CONVENTION` (A1's and A2's form), owner-approved 2026-12-07 |
| Minimum history | 62 values | `OWNER_FIXED` (2026-12-07) |
| Threshold | `z ≤ −2` | `CONVENTION` (two standard deviations), owner-approved 2026-12-07 |
| Haircut | `q_A3 = 0.5` | `CONVENTION` (a moderate cut: half), owner-approved 2026-12-07 |
| Staleness bound | the latest due date, `t_D = T*_D` | `OWNER_FIXED` (2026-12-07) |
| Own rebalance trigger | none | `OWNER_FIXED` (2026-12-07) |

The values were chosen before any result of A3 existed, without looking at
the ETF flow values. Only the public coverage dates were read. None is
tuned. They repeat A1's and A2's form on the lower side. The minimum
history is half of A3's own window, counted in US trading days.

## 12. Named limitations

- **A short span.** ETF flows exist only from 2024-01-11. The comparison
  span starts on 2024-04-19 at the earliest and ends at 2026-01-01: about
  20 months, against more than five years for the core. Few extreme
  outflows can fall in it.
- **Drop-out on any missing fund-day.** The owner's window is complete only
  with every fund's row on every day of it.
  - The public coverage index lists 23 missing fund-days, in 20 gaps,
    across the eleven funds.
  - Each leaves every window that holds it incomplete. A3 then drops out,
    or leaves that value out of `H`.
  - From those dates alone, about one decision in five finds the current
    window incomplete.
- **One source for three venues.** The flows are CoinGlass's, for US-listed
  spot bitcoin ETFs only. They are the same for the three spot venues.
- **Overlapping windows.** Consecutive 5-day windows share four of their
  five days. So the values in `H` are far from independent, and `z ≤ −2`
  does not mark the rarity it would among independent values.
- **AUM moves with price.** The denominator is the funds' AUM at `T`, which
  moves with bitcoin's price. The same dollar outflow weighs more after a
  fall. A fund's launch adds its AUM from the first window that holds it:
  the Grayscale Bitcoin Mini Trust (`BTC`), launched 2024-07-31, from the
  window ending 2024-08-06.
- **No publication times or revision history.** CoinGlass gives neither.
  - So each row is available by the `T + 2` rule, which is deliberately
    conservative and makes no claim about actual publication times
    (V7 §4).
  - Each row holds its value as collected after the fact, labelled
    `REVISION_HISTORY_UNAVAILABLE`. V7 §4 accepts this for non-certifying
    research.
- **The evidence.** Rulebook v2.0 records that the published research
  finds no established 1-6 week edge in input families other than price,
  ETF flows among them. This test is development evidence only (V8 §6).
