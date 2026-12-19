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
| Definition (canonical JSON digest) | `c73b40bf3bcced85a906379b7657ab83c6781f966bfc1d81af46fbb17cc1983e` |
| `us_equity_market_closure_table_v2_definition.json` (file bytes) | `dcd865d51bca6dbca31c25e0ff135030eb34ab41cd26607e20cb4eadeb701e15` |
| `closure_table.json` (file bytes) | `6b547e2951537211d78f335de2b56962f117311ea48c411d53d2cba166376277` |
| `source_index.json` (file bytes) | `eea11568a207ccf7ee164529cc9e5cf6739339ec5c051c68a8a91160f1c68543` |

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
- **Nasdaq:** every Equity Trader Alert from ETA2026-54 through ETA2026-80.
  The only closure notices are the Thanksgiving and Christmas/New Year
  reminders. ETA2026-55, a gap before the window, and ETA2026-80, the end of
  the sequence, return Nasdaq Trader's not-found page.
- **Cboe:** its holiday CSV lists unscheduled closures too (its 2025 edition
  lists 2025-01-09); the December 2026 edition lists only the ten scheduled
  2026 closures.

No unscheduled closure is known at freeze time.

## Successors

This version is the genesis entry of `CLOSURE_TABLE_RELEASE_LEDGER_V1`
(`POSTP1-001V2R1` rulings Q18, Q22, Q26). A later extension reproduces the
rows of its epoch's baseline and of the earlier extensions in that epoch, and
passes its own exact-hash review. An in-coverage correction is an amendment
with its own ticket and a new epoch.
