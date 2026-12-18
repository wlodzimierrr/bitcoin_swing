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
| Definition (canonical JSON digest) | `e3bb136ced1b10f92401bc44751d7dee1ab8b9169ece78878fe78c9325dbf057` |
| `us_equity_market_closure_table_v2_definition.json` (file bytes) | `eda96d462d8c14ad1af6ccc37df3378d5844bca9c30064aaa255c245d565a5da` |
| `closure_table.json` (file bytes) | `69d551e8107234b39965308464fd38f66551ea0cc1fcc476be17bbbc5ed01cd8` |
| `source_index.json` (file bytes) | `adb2d6adb92e23c0b29471f73100e87be22bfd7ef249f46043b45fe435235019` |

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

## Successors

This version is the genesis entry of `CLOSURE_TABLE_RELEASE_LEDGER_V1`
(`POSTP1-001V2R1` rulings Q18, Q22, Q26). A later extension reproduces the
rows of its epoch's baseline and of the earlier extensions in that epoch, and
passes its own exact-hash review. An in-coverage correction is an amendment
with its own ticket and a new epoch.
