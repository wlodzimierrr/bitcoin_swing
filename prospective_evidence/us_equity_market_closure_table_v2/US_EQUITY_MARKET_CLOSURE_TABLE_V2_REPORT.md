# US_EQUITY_MARKET_CLOSURE_TABLE_V2

Frozen by `POSTP1-001V2A-T2`, authorized by `POSTP1-001V2R1` owner ruling
Q15 (extend the closure table now, so that R1 binds it directly).

**Status:** `FROZEN_AWAITING_INDEPENDENT_EXACT_HASH_XHIGH_TICKET_REVIEW`
**Required review:** `POSTP1-002V2A-T2`, an independent exact-hash xHigh
**ticket** review.

## What this is

A new version of the US equity market closure table. It carries every
`US_EQUITY_MARKET_CLOSURE_TABLE_V1` row unchanged, with V1's stored source
documents copied byte-for-byte, and adds 2027. V1 itself is untouched, and
EPIC Y keeps consuming it. Its authority, like V1's, is the exact-hash review
of the table itself. The citations and stored source bytes are audit aids.

## Hashes

| Item | SHA-256 |
| --- | --- |
| Definition (canonical JSON digest) | `070ad1d89e392e9cb0f19fcd5b27b37ca1d4f52c55f4a73d85e26f54848b5e5a` |
| `us_equity_market_closure_table_v2_definition.json` (file bytes) | `c6a4b268612e5707ec1f7352766f0f3fe0a3586bba6a86ca45d61922221ae7fd` |
| `closure_table.json` (file bytes) | `6b547e2951537211d78f335de2b56962f117311ea48c411d53d2cba166376277` |
| `source_index.json` (file bytes) | `250bbf9ef8e048ee057b9d6a4eb6a2008a6b56565323ae73fa9315305d1f9372` |

## Coverage

`2023-01-01` through `2027-12-31`, all three venues sourced for every year.

- **NYSE** publishes 2026, 2027 and 2028 on its live hours-and-calendars
  page (retrieved 2026-12-18).
- **Cboe** publishes 2027 and 2026 in its live US equities holiday CSV
  (retrieved 2026-12-18).
- **Nasdaq** publishes 2026 and 2027 on its own holiday-schedule page. That
  page refuses automated clients, so it is cited through the Internet
  Archive's 2026-12-14 capture of Nasdaq's own page.

2028 is published by NYSE alone, so it is outside coverage and the loader
refuses it.

## Rows

51 rows: V1's 41 (2023-2026) unchanged, and ten for 2027. All three venues
agree on every 2027 date, and each venue's document also lists exactly V1's
ten 2026 closures, so no unscheduled 2026 closure is known at freeze time.

| Date | Weekday | Official name (NYSE) |
| --- | --- | --- |
| 2027-01-01 | Friday | New Year's Day |
| 2027-01-18 | Monday | Martin Luther King, Jr. Day |
| 2027-02-15 | Monday | Washington's Birthday |
| 2027-03-26 | Friday | Good Friday |
| 2027-05-31 | Monday | Memorial Day |
| 2027-06-18 | Friday | Juneteenth National Independence Day |
| 2027-07-05 | Monday | Independence Day |
| 2027-09-06 | Monday | Labor Day |
| 2027-11-25 | Thursday | Thanksgiving Day |
| 2027-12-24 | Friday | Christmas Day |

Early closes and the venues' overnight or extended sessions are out of
scope. The NYSE 2027 table's footnotes concern when NYSE Arca's overnight
session resumes around a holiday; they change no full-day closure.

## Continuity check

An exchange can announce a full-day closure separately and leave its annual
schedule unchanged, as NYSE and Nasdaq did for 2025-01-09. Each venue's
official notice channel was therefore checked from V1's freeze (2026-09-29)
through this version's (2026-12-19), and the evidence is stored here:

- **NYSE:** all 218 Trader Updates published in the window. The only
  closure notices are Thanksgiving (2026-11-26) and Christmas and New Year
  (2026-12-25 and 2027-01-01).
- **Nasdaq:** its 2026 Equity Trader Alert Index, whose newest alert is
  ETA2026-79 (2026-12-15), and every alert page from ETA2026-54 through
  ETA2026-80. The only closure notices are the Thanksgiving and Christmas/New
  Year reminders. ETA2026-55 (2026-09-24, before the window) is in the index
  but its page is withdrawn; ETA2026-80 was not yet published.
- **Cboe:** every 2026 schedule update and system notice. In the window the
  only closures named are the scheduled holidays. Its holiday CSV, which also
  lists unscheduled closures (its 2025 edition lists 2025-01-09), lists only
  the ten scheduled 2026 closures.

No unscheduled closure is known at freeze time.

## Successors

This version is the genesis entry of `CLOSURE_TABLE_RELEASE_LEDGER_V1`
(`POSTP1-001V2R1` rulings Q18, Q22, Q26). A later extension reproduces the
rows of its epoch's baseline and of the earlier extensions in that epoch, and
passes its own exact-hash review. An in-coverage correction is an amendment
with its own ticket and a new epoch.
