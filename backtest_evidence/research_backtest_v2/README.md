# EPIC Y V2 public indexes

This directory holds the value-free public indexes of EPIC Y V2, the
`swing_v2.0` research backtest, under
[`RESEARCH_BACKTEST_POLICY_V8`](../../docs/policies/research_backtest_policy_v8.md)
§13.

- **Evidence class:** `RESEARCH_BACKTEST_NON_CERTIFYING`, development evidence
  only. Nothing here validates the strategy.
- **Values are private.** Results, ledgers and manifests live only in the
  private evidence repository. An index here holds identifiers, purposes,
  statuses, digests, sizes, versions and counts, never a result value.
- **Written only by the V2 publisher**
  (`btc_predictor/research_backtest/trend_publish.py`), all or nothing, and
  never overwritten.
- **The holdout** (2026-H1) is NOT COLLECTED.

RBT-102 created this directory and wrote no index. The
[EPIC Y V2 track](../../docs/execution/research_backtest_track_v2.md)
records each index as it is published.
