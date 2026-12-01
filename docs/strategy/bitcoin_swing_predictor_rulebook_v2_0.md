# Bitcoin Swing Predictor — Rulebook v2.0: Trend Core

Rulebook identifier: `RULEBOOK_V2_0_TREND_CORE`

Strategy version: `swing_v2.0` ("trend core")

**Status:** ADOPTED 2026-12-01. This is an owner decision, recorded by
RBT-101 before any implementation or run of this strategy exists. It is a
research strategy for EPIC Y V2, governed by
[`RESEARCH_BACKTEST_POLICY_V8`](../policies/research_backtest_policy_v8.md).
Its values come from published research and the owner's risk preference.
None of them was chosen from a backtest of this strategy.

**Scope.** This Rulebook defines `swing_v2.0` and nothing else.
- [Rulebook v1.2](bitcoin_swing_predictor_rulebook_v1_2.md) stays the
  authority for `swing_v1.2`: Phase 1, advisory and paper use, EPIC X,
  BTC-019, and the EPIC Y V1 champion `swing_v1.2+completion_v1`.
- Nothing here modifies v1.2.
- Nothing in v1.2 applies to `swing_v2.0` unless a section below cites it.
- `swing_v2.0` is not a production, advisory or paper strategy. Adopting it
  in any other workstream needs that workstream's own decision.

**Why a new strategy.** RBT-007 and RBT-007A showed three structural
problems with the frozen V1 champion:
- it fails closed on any one of about 26 inputs;
- its key input, ETF flows, exists only from 2024;
- its stacked gates almost never let it trade.

Published research favours price trend following at this horizon, and finds
no established 1-6 week edge in the other input families. This Rulebook
therefore starts from the simplest well-supported design. It adds anything
else only through the add-on protocol of §14.

---

## 1. Objective

Long-or-cash bitcoin trend following on daily data. The aims are to:

- take part in major uptrends;
- sit out prolonged declines;
- keep drawdowns controlled.

Since 2022, trend rules on bitcoin have mostly reduced drawdowns rather than
beaten holding bitcoin every year. Success is therefore judged against
risk-matched benchmarks (§19), not against raw buy-and-hold return.

Expected behaviour: exposure changes in steps, holdings last weeks to
months, and no rule tries to predict a top or a bottom.

## 2. Principles

1. **Price is the only essential input.**
2. **Few free choices,** all fixed before any test (§16).
3. **Diversify across trend horizons** instead of picking one.
4. **Size by volatility. Never use leverage, never go short.**
5. **Exit by the trend rule itself.** No profit targets, no tight stops.
6. **Missing data never becomes a guess.**
   - A missing essential input holds the position (§12).
   - A missing optional input drops its add-on out (§14).
7. **Add complexity only when it proves useful,** under the rule policy V8
   sets in advance.

## 3. Instrument and price data

- **One reference venue per run** (policy V8 §2): Bitstamp `BTC/USD`,
  Coinbase `BTC-USD` or Bitfinex `tBTCUSD`. The holding is priced and filled
  on the same venue's series. This is a modelling convention, not a choice of
  execution venue.
- **The input** is the venue's persisted `1h` series. Each hourly bar becomes
  available at its close boundary (policy V7 §4, kept by V8).
- **Daily bars** are UTC days, built from that series by the BTC-040 owner
  `build_canonical_market_bars`, with the decision instant as its
  point-in-time cutoff.
  - A daily bar exists only when all 24 hours of its day are present (the
    owner's complete-bucket rule).
  - A day with any missing hour has **no daily bar**. It is an *incomplete
    day*.
- **Only closes enter the signal.** A daily close is the close of the day's
  last hour.

**Notation.** At a decision instant, the *daily series* is the time-ordered
sequence of complete daily bars available at that instant, with closes
`c_1, ..., c_k`. `c_k` is the latest. Incomplete days are absent from the
series, and nothing is put in their place.

## 4. Decision clock

- There is one decision instant per calendar day: `D+1 00:00` UTC, after UTC
  day `D` ends.
- At that instant:
  - if day `D` has a complete daily bar, a decision is made, and `c_k` is
    day `D`'s close;
  - otherwise no decision is made (§12).
- A decision sees only inputs available at its instant (§3), never anything
  later.
- **A run's last decision instant is its window's end instant.** For the
  development window that is `2026-01-01 00:00`, which decides day
  2025-12-31 from 2025 bars only. For the holdout run it is
  `2026-07-01 00:00`.

## 5. Breakout sub-rules

There are four sub-rules, one for each lookback
`L ∈ {20, 40, 80, 160}` complete daily bars. Each sub-rule is either `IN` or
`OUT`.

At a decision whose latest bar is `c_k`, sub-rule `L` reads two channels:

- **entry channel** `H_L = max(c_{k-L}, ..., c_{k-1})`, the highest close of
  the previous `L` complete daily bars;
- **exit channel** `X_L = min(c_{k-L/2}, ..., c_{k-1})`, the lowest close of
  the previous `L/2` complete daily bars.

Transitions:

| State | Changes when | New state |
| --- | --- | --- |
| `OUT` | `c_k > H_L` | `IN` |
| `IN` | `c_k < X_L` | `OUT` |

Otherwise the state is unchanged.

- **Comparisons are strict.** A close equal to a channel changes nothing.
- **The latest bar is never part of its own channel.**
- **Channels count complete bars, not calendar days.** A channel that spans
  an incomplete day therefore reaches one calendar day further back.
- **Start.** A sub-rule is *defined* from the first decision at which at
  least `L` complete daily bars precede `c_k`. It is `OUT` before that
  decision, and that decision is its first evaluation.
- **Updates.** From then on it updates at every decision. With no decision
  (§12), its state stays as it was.

## 6. Trend signal

`s` is the share of sub-rules that are `IN`: 0, 0.25, 0.5, 0.75 or 1. It is
defined once all four sub-rules are defined.

## 7. Volatility estimate

- **One-day log return:** `r_j = ln(c_j / c_{j-1})`. A return is formed only
  when bars `j-1` and `j` are consecutive calendar days. No return spans an
  incomplete day, so this owner never reads a gapped series as contiguous,
  unlike v1.2's realized-volatility owner (policy V7 §7).
- **Estimate:** `σ̂ = √365 × sd(r)`, where `sd` is the sample standard
  deviation (divisor `n − 1`) of the latest `N_σ = 60` formed returns, up to
  and including the latest bar's return. Bitcoin trades every day, so the
  annualization uses 365 days.
- **Defined** once at least 60 returns have been formed.

## 8. Target exposure

*Exposure* is the value of the bitcoin holding divided by NAV, both at the
same price.

- **Volatility scale:** `v = 1` when `σ̂ ≤ σ*`, otherwise `v = σ* / σ̂`. The
  risk budget is `σ* = 0.50`.
- **Target:** `w* = s × v × Q`. `Q` is the product of the kept add-ons'
  multipliers (§14). For the core alone, `Q = 1`.
- **NAV stop:** while the NAV stop of §11 is in force, `w* = 0`.
- **Bounds:** `0 ≤ w* ≤ 1` always. There is no leverage and no short.

## 9. Rebalancing (turnover control)

At each decision from the trading start (§13), current exposure is
`w = q × c_k / (cash + q × c_k)`, where `q` is the bitcoin quantity held.
- When carry has taken cash below zero, `w` can exceed 1. The target never
  does, so trigger 2 sells down once `w − w*` reaches 0.10. A smaller
  excess stays until another trigger holds.
- When NAV is zero or below, `w` is not computed, and §11's NAV stop
  applies.

An order to move to `w*` is issued when any of these holds:

1. at least one sub-rule changed state at this decision;
2. `|w* − w| ≥ 0.10`;
3. `w* = 0` and `q > 0`, so a zero target always sells the whole holding.
   This trigger is an addition to the brief's two, approved by the owner on
   RBT-101's review (2026-12-01). It matters when a small holding remains
   after a lapsed or reduced sell, or when an add-on alone sets the target
   to zero.

Otherwise no order is issued (`HOLD_WITHIN_BAND`, §17). An add-on's spec may
add its own state change to trigger 1 (§14).

## 10. Orders, fills and costs

- **Order size.** At the decision, `NAV = cash + q × c_k`. The target
  quantity is `q* = w* × NAV / c_k`, and the order is `Δ = q* − q`. When
  `w* = 0`, `Δ = −q`. When `Δ = 0`, no order is issued.
- **Fill bar.** The order fills at the open of the first hourly bar of the
  same venue that starts at or after the decision instant and before the
  next decision instant.
  - Normally this is the bar that starts at the decision instant itself.
    The decision reads only bars closed by that instant, and the fill
    happens on a later bar's open, which is the backtester's own next-bar
    convention.
  - If no such bar exists, the order lapses (`LAPSED_NO_BAR`, §17). The next
    decision decides afresh.
- **At most one order is pending.** An order fills or lapses before the next
  decision instant, so a decision never meets an unfilled order.
- **Window end** (owner ruling on RBT-101's review, F9). An order issued at
  a run's last decision instant is never filled (`NOT_FILLED_WINDOW_END`,
  §17). No bar that starts at or after the window's end instant is read,
  so a development run reads nothing from 2026.
- **Costs.** Costs follow the BTC-181 ladder `REALISTIC_COST_MODEL_V1`
  unchanged, with rungs `optimistic`, `base` and `stress`. `base` is the
  headline. For each fill:
  - the fill price is the bar's open moved against the order by the rung's
    slippage (`ExecutionCosts.fill_price`);
  - the fee is the rung's fee rate times the fill notional (fill quantity
    times fill price);
  - slippage is charged once, through the price.
- **No borrowing.**
  - A buy is reduced so that its cost plus fee does not exceed cash
    (`BUY_REDUCED_BY_CASH`).
  - With no positive cash, it is skipped (`BUY_SKIPPED_NO_CASH`).
  - A sell never exceeds `q`.
- **Carry.** Carry accrues at the rung's `funding_cost_bps_per_day`, applied
  as that ladder defines it:
  - at each hourly bar present in the venue's series, the cost is the
    quantity held entering the bar, times the bar's open, times the rate,
    times 1/24 (a missing hour accrues none);
  - it is deducted from cash;
  - it is zero on `optimistic` and `base`, and on `stress` it prices
    perpetual-style carry.
- **Order within an hour.** On an hourly bar that also carries a fill, the
  bar's carry is deducted first and the fill is made after it. This is the
  BTC-180 engine's order, funding before pending orders, and the owner
  adopted it on RBT-101's review (F4). A buy's cash limit therefore uses
  cash after that bar's carry.

  Carry may take cash below zero. That is an accrued cost, not borrowing,
  and no buy is made while cash is not positive.

## 11. Accounting

- **Starting state:** NAV of 100,000 USD in cash and no bitcoin, at the start
  of the data window. Results do not depend on this number. It is a
  convention.
- **NAV stop** (owner ruling on RBT-101's review, F5). If NAV at a
  decision (`cash + q × c_k`) is zero or below, the NAV stop comes into
  force and stays in force for the rest of the run:
  - the target is 0 from that decision on (§8);
  - the whole holding is sold (trigger 3 of §9);
  - nothing is ever bought again.

  The stop is checked at decisions only (owner ruling on RBT-101's
  re-review, N3). An incomplete day has no decision, so the check waits
  for the next decision. A day-end NAV at or below zero on a day without a
  decision does not by itself bring the stop into force.
- **Day-end NAV** for calendar day `D` is cash plus `q` times the close of the
  venue's last hourly bar that closes at or before `D+1 00:00`. Every metric
  (§18) is computed from it.
- **Arithmetic** is deterministic and reproducible byte for byte. RBT-102
  fixes the numeric context.

## 12. Missing data

- **Incomplete day `D`.**
  - No decision is made at `D+1 00:00` (`NO_DECISION_INCOMPLETE_DAY`, §17).
  - Sub-rule states, `σ̂` and the holding stay as they are, and no order is
    issued.
  - The next decision uses the daily series without day `D`.
- **Missing hourly bar at a fill:** §10's fill-bar rule applies.
- **Day-end NAV** uses the last available hourly close (§11).
- **No price is ever interpolated,** carried into a missing bar or taken from
  another venue.
- **Optional inputs:** §14.

## 13. Warm-up and trading start

- **Data** start at `2020-01-01 00:00` UTC. Nothing earlier is collected,
  read or used (policy V8 §3).
- **Trading start** is the first decision at which all four sub-rules (§5)
  and `σ̂` (§7) are defined.
  - It is computed mechanically on each venue, never chosen.
  - With no missing days, it is the decision after the 161st complete
    daily bar, set by the longest lookback, 160. Missing days can delay it
    further: `σ̂` needs 60 formed returns, and no return spans an
    incomplete day (§7).
- **Before the trading start**, no order is issued (`WARM_UP`, §17).
  Shorter sub-rules evolve from their own first evaluation, so at the
  trading start their states reflect real history.
- **The holdout run** (policy V8 §12) replays continuously from the data
  window. It has no separate warm-up.

## 14. Add-on framework

- **Form.** Add-on `i` contributes a multiplier `q_i ∈ [0, 1]`. `Q` is the
  product of the kept add-ons' multipliers, so an add-on can only reduce
  exposure.
  - The one planned exception is A5. It is a sizing alternative, and its
    spec states how it replaces or changes `v`, still within `w* ≤ 1`.
- **Missing input.** When an add-on's input is missing, older than its
  declared staleness bound, or not yet defined, `q_i = 1`. The add-on drops
  out. It never blocks a decision.
- **Spec before test.** Each add-on's spec is fixed and hashed before its
  first test, under policy V8 §9. The spec covers:
  - its form, inputs and parameters;
  - its staleness bound and warm-up;
  - whether its state change triggers a rebalance.
- **Planned order:**

  | Order | Add-on | Input |
  | --- | --- | --- |
  | A1 | futures-basis haircut | the frozen dataset's futures basis |
  | A2 | funding-extreme haircut | the frozen dataset's funding |
  | A3 | ETF-flow haircut | ETF flows, 2024 onward |
  | A4 | distant emergency stop, with its re-entry rule | price |
  | A5 | adding to winners, compared with volatility sizing | price |
  | later | on-chain, macro | only with point-in-time vintages |

- **Kept add-ons** become part of the candidate that RBT-105 freezes. Each
  kept add-on's identifier is appended to the research identifier, as in
  `swing_v2.0+<add-on ids>`.
- **Not carried over:** v1.2's setups (Bullish Reset, Capitulation
  Reversal). They may be tested later as add-ons under the same rule.

## 15. What the core does not do

The core has:
- no profit targets;
- no stops other than the trend exits;
- no adding beyond what the sub-rule ensemble does;
- no shorts and no leverage;
- no regime filters;
- no discretionary inputs;
- no intraday decisions.

## 16. Parameters

| Parameter | Value | Status |
| --- | --- | --- |
| Lookback ladder `L` | 20, 40, 80, 160 complete daily bars | `OWNER_FIXED` (2026-12-01) |
| Exit channel | `L/2` complete daily bars | `CONVENTION` (the classic opposite channel) |
| Risk budget `σ*` | 0.50, annualized | `OWNER_FIXED` (2026-12-01) |
| Volatility window `N_σ` | 60 one-day returns | `OWNER_FIXED` (2026-12-01) |
| Annualization | `√365` | `CONVENTION` |
| Rebalance band | 0.10 | `CONVENTION` |
| Maximum exposure | 1 | `CONVENTION` (no leverage) |
| Starting NAV | 100,000 USD | `CONVENTION` (scale-free) |
| Cost ladder | BTC-181 `REALISTIC_COST_MODEL_V1`, unchanged | `INHERITED` |

Only the three `OWNER_FIXED` values are free choices. Policy V8 §8 names the
sensitivity checks around them, which are never used for selection.

## 17. Decision record

Every calendar-day decision instant from the start of the data window gets
exactly one outcome, checked in this order:

| Outcome | Meaning |
| --- | --- |
| `NO_DECISION_INCOMPLETE_DAY` | day `D` has no complete daily bar (§12) |
| `WARM_UP` | the instant is before the trading start (§13) |
| `ORDER` | an order was issued; its triggers are recorded: `STATE_CHANGE`, `BAND`, `ZERO_TARGET` |
| `NO_ORDER_ZERO_QUANTITY` | a trigger held but `Δ = 0` |
| `HOLD_WITHIN_BAND` | no trigger held |

Each `ORDER` gets one fill outcome: `FILLED`, `BUY_REDUCED_BY_CASH`,
`BUY_SKIPPED_NO_CASH`, `LAPSED_NO_BAR` or `NOT_FILLED_WINDOW_END`.

Each record carries:
- the instant and the latest bar's date;
- every sub-rule's channels and state;
- `s`, `σ̂`, `v`, `Q`, `w` and `w*`;
- whether the NAV stop (§11) is in force;
- the triggers and the order `Δ`;
- for a fill: the fill bar, fill price, fee and the carry since the last
  record.

## 18. Episodes and metrics

**Episodes.** An *episode* is the "trade" of Rulebook v1.2 §28's metrics. It
runs from the fill that takes the holding from zero to positive, to the fill
that returns it to zero.
- **Return:** NAV just after the closing fill, divided by NAV just before the
  opening fill, minus 1. Both NAVs are marked at the fill prices.
- **P&L:** the difference between those two NAVs, in USD. Cash earns nothing,
  so this is the holding's result net of fees and carry.
- **Spans** (owner ruling on RBT-101's review, F6). An episode belongs to
  the span in which its opening fill lies.
  - **Closed episodes:** a span's closed-episode statistics use the episodes
    that open and close within it.
  - **Open episodes:** an episode that opens in a span and is still open at
    its end is marked at the span's end and reported as open. It is left out
    of closed-episode statistics.
  - **Carried-in episodes:** an episode already open at a span's first
    instant is *carried in*. It is reported separately. Its return runs from
    the day-end NAV at the span's first instant to NAV just after its
    closing fill, or to the span's end if it is still open. It is left out
    of the span's closed-episode statistics.

**Metrics.** Metrics are computed per venue, cost rung and span.
- A span's NAV series starts with the day-end NAV at its first instant and
  ends with the day-end NAV at its last instant.
- `days` is the number of calendar days between those two instants.
- A daily return is the simple return `NAV_t / NAV_{t-1} − 1` of
  consecutive day-end NAVs (§11), undefined when `NAV_{t-1} ≤ 0`. It is not
  the log price return of §7 (owner ruling on RBT-101's review, F7).

| Metric | Definition |
| --- | --- |
| CAGR | `(NAV_end / NAV_start)^(365 / days) − 1` |
| Sharpe | mean daily return / sample sd of daily returns × `√365`; zero risk-free rate |
| Sortino | mean daily return / `√(mean(min(r, 0)²))` × `√365` |
| Maximum drawdown | the largest `1 − NAV_t / max_{u ≤ t} NAV_u` |
| Calmar | CAGR / maximum drawdown; undefined when the maximum drawdown is 0 |
| Longest drawdown | the longest run of days with NAV below its earlier peak |
| Expected shortfall (5%) | mean of the worst `⌈0.05 n⌉` daily returns |
| Time in market | share of days with `q > 0` at day end |
| Turnover | total fill notional / mean day-end NAV, per year |
| Number of trades | closed episodes, with open and carried-in episodes counted beside them |
| Expectancy | mean closed-episode P&L (USD) |
| Return per trade | mean closed-episode return |
| Win rate | share of closed episodes with a return above 0 |
| Profit factor | sum of positive episode P&L / absolute sum of negative episode P&L |
| Average winner / loser | mean return of winning / losing closed episodes |
| Longest losing streak | most consecutive losing closed episodes |
| Average R per trade | `NOT_APPLICABLE`: no initial stop defines R |
| Holding time | distribution of closed-episode durations |
| Concentration | share of total closed-episode P&L from the five largest-P&L episodes |
| Per year | per calendar year: return, maximum drawdown, mean exposure |

**Reporting rules:**
- Every rate is reported beside the count it is computed over.
- A metric that cannot be computed carries its reason, never a zero.
- The deflated Sharpe ratio follows policy V8 §7.

## 19. Benchmarks

Each benchmark uses the same clock, data, fills, costs and accounting as the
core (§§3-12). It runs on the same venue and rung, over the same span, and
starts trading at the same trading start.

| Benchmark | Rule |
| --- | --- |
| B1 buy-and-hold | `w* = 1`, ordered at the trading start's decision and at each later decision until a fill; then no further orders |
| B2 volatility-scaled buy-and-hold | `w* = v` (§8) at every decision |
| B3 constant exposure | `w* = min(ē, 1)` at every decision |

B2 and B3 issue their first order at the trading start's decision, and at
each later decision until a fill, whatever the band. After that they are
rebalanced by trigger 2 of §9 only.

**The NAV stop (§11) applies to every benchmark and overrides its order
rule** (owner ruling on RBT-101's re-review, N2). Once a benchmark's NAV
stop is in force:
- its target is 0;
- its whole holding is sold;
- it never buys again.

This holds even though B1 otherwise places no further orders, and B2 and
B3 otherwise rebalance by trigger 2 only.

`ē` is the mean day-end exposure of the strategy being compared, over the
same span on the same venue and rung. It is known only after that
strategy's run. B3 is a benchmark, never a strategy.
- **Day-end exposure** is `q` times the day's last hourly close, divided by
  day-end NAV (§11). It is undefined when day-end NAV is zero or below.
- **The cap** (owner ruling on RBT-101's re-review, N1). Carry can push
  exposure above 1, so `ē` can exceed 1. B3's target is then capped at 1,
  and the report says that the cap applied.
- **When `ē` is undefined,** because a day-end exposure in the span is
  undefined, B3 is not run for that venue and rung. It is reported as
  `NOT_RUN_UNDEFINED_MEAN_EXPOSURE`.

**B3's match** (owner ruling on RBT-101's review, F8):
- B3 is matched by its target, which equals `ē`, or 1 when the cap
  applies.
- Its band lets its realized exposure drift from `ē`. B3's own realized
  mean day-end exposure is therefore reported beside `ē`.

## 20. Version control

- **Before any result exists**, a correction to this Rulebook is a recorded
  owner decision. It is reviewed like RBT-101, and the status line names it.
- **After any result of this strategy exists**, any change to §3-§19 creates
  a new strategy version (`swing_v2.1` and so on), recorded under policy V8
  §6.
- **Clarifications** that leave behaviour unchanged are recorded in the
  EPIC Y V2 ticket notes.
