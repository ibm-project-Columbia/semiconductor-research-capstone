# Semiconductor Data Feasibility Audit

As of 2026-10-05. Actual API downloads; preliminary coverage audit, not a completed EDA.

Downloaded 27 companies, 692 annual/quarterly filing metadata records, and 9581 raw USD financial fact records selected for periods ending since 2020. Records contain repeated disclosures and are not independent observations.

## Scope and findings

US-listed candidate universe with memory emphasis. Classifications are provisional; business lines require review against filings. GFS is excluded from the US-GAAP MVP pending separate accounting-standard mapping. SNDK is a short-history case, not a continuous 2020-present security. Current-company selection is unsuitable for claims about an unbiased historical whole-industry strategy.

## Field availability

| Metric | Companies with at least one matching record |

|---|---|

|revenue|26/27|

|inventory|26/27|

|operating_income|25/27|

|gross_profit|24/27|

|operating_cash_flow|26/27|

|capex|24/27|

## Company coverage

Counts below are distinct reported period-end dates across matching tags, not verified complete standalone quarters. Comparative disclosures can precede listing dates.

|Ticker|SEC name|Provisional group|Filings since 2020|Revenue ends|Inventory ends|OCF ends|Capex ends|Latest annual/quarterly filing|

|---|---|---|---|---|---|---|---|---|

|MU|MICRON TECHNOLOGY INC|Memory|26|26|26|26|26|2026-06-25|

|SNDK|Sandisk Corp|Memory-short-history|8|12|8|12|12|2026-08-17|

|NVDA|NVIDIA CORP|Fabless|27|27|27|27|2|2026-08-26|

|AMD|ADVANCED MICRO DEVICES INC|Fabless|28|26|26|26|26|2026-08-05|

|AVGO|Broadcom Inc.|Diversified|27|27|27|27|27|2026-09-10|

|QCOM|QUALCOMM INC/DE|Fabless|27|26|26|26|0|2026-07-29|

|MRVL|Marvell Technology, Inc.|Fabless|22|27|23|27|27|2026-08-28|

|MPWR|MONOLITHIC POWER SYSTEMS, INC.|Analog|27|26|26|26|26|2026-08-05|

|SWKS|SKYWORKS SOLUTIONS, INC.|RF|34|26|26|26|26|2026-07-28|

|QRVO|Qorvo, Inc.|RF|27|25|25|25|25|2026-07-28|

|SLAB|SILICON LABORATORIES INC.|Analog|27|26|26|19|26|2026-08-11|

|SYNA|SYNAPTICS Inc|Fabless|28|29|28|29|29|2026-08-10|

|CRUS|CIRRUS LOGIC, INC.|Fabless|27|26|26|26|26|2026-08-05|

|TXN|TEXAS INSTRUMENTS INC|Analog|27|26|26|26|26|2026-07-24|

|ADI|ANALOG DEVICES INC|Analog|27|27|27|27|27|2026-08-19|

|MCHP|MICROCHIP TECHNOLOGY INC|MCU|27|26|26|26|26|2026-08-06|

|ON|ON SEMICONDUCTOR CORP|Integrated|27|26|26|26|26|2026-08-03|

|INTC|INTEL CORP|Integrated|27|26|26|26|26|2026-07-24|

|GFS|GLOBALFOUNDRIES Inc.|Foundry-review|5|0|0|0|0|2026-02-27|

|AMAT|APPLIED MATERIALS INC /DE|Equipment|27|27|27|27|27|2026-08-20|

|LRCX|LAM RESEARCH CORP|Equipment|27|26|26|26|0|2026-08-07|

|KLAC|KLA CORP|Equipment|27|26|26|26|26|2026-08-06|

|TER|TERADYNE, INC|Test-equipment|27|27|26|26|26|2026-07-31|

|ONTO|ONTO INNOVATION INC.|Equipment|27|26|27|26|26|2026-08-06|

|ACLS|AXCELIS TECHNOLOGIES INC|Equipment|28|26|26|26|26|2026-08-06|

|COHU|COHU INC|Test-equipment|27|26|26|26|26|2026-07-31|

|AMKR|AMKOR TECHNOLOGY, INC.|Packaging|27|25|25|25|25|2026-07-28|

## Remaining gaps

1. Deduplicate by accession, tag, duration and unit; map alias changes; compute standalone quarters from cumulative cash flow with fiscal calendars.

2. Preserve historical availability via filing acceptance timestamps; revisions cannot overwrite originally observable values in backtests.

3. Filing document URLs are in filing_index.csv. Raw narrative bodies are not collected: direct MU 10-K download returned HTTP 403. No claim of completed citation retrieval. Issuer investor-relations sites are a fallback to test.

4. Stooq price probe returned HTML rather than CSV. Market price, dividend, split and delisting data remain uncollected and unvalidated.

5. Alpaca official docs describe a free Basic tier and history since 2016, but require key/secret authentication. Feed entitlements, corporate-action handling and commercial reuse must be tested before selection. Alpha Vantage daily adjusted endpoint is marked premium.

6. Filings are not necessarily the earliest earnings announcements: a market reaction study needs earnings-release 8-K/exhibit timestamps separately.

## Recommended next step

Use the 25 non-GFS, non-SNDK candidates as a provisional core. Keep SNDK as a memory-focused recent-history case. Validate a small set of fiscal quarters against original documents before building an event panel. Financial-data EDA can proceed; return backtesting must wait for validated prices.

## Sources

- SEC API: https://www.sec.gov/search-filings/edgar-application-programming-interfaces

- Alpaca data and authentication: https://docs.alpaca.markets/us/docs/about-market-data-api

- Alpha Vantage: https://www.alphavantage.co/documentation/

## Files

company_coverage.csv: company and field audit. financial_facts_raw.csv: selected raw financial facts. filing_index.csv: filing IDs, dates, acceptance timestamps and document URLs. raw/: downloaded JSON. collect.py: resumable collection script; cached files are reused, so delete stale cache files deliberately before refreshing.