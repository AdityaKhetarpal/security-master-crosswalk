---
title: "Security Master Crosswalk: research plan"
type: plan
created: 2026-11-27
updated: 2026-11-27
status: pre-registered
author: mixed
design: "[[smc-design]]"
---

# Security Master Crosswalk: research plan

**Locked on 27 November 2026, before any holdings or identifier data was downloaded.** A probe may read file headers and a
few sample rows to confirm field names; it does not look at results. Any later change goes in `knowledge/_meta/log.md`,
and the affected result is labelled exploratory.

## Definitions (fixed now)
- **Quarter:** the most recent quarterly N-PORT data set the SEC has published on the run date.
- **Holding in scope:** a reported holding with a 9-character CUSIP or a 12-character ISIN, asset category equity or debt,
  and a positive value in US dollars.
- **Security:** one ISIN, or one CUSIP when no ISIN is reported (CUSIP is the 9 characters inside a US ISIN).
- **Universe:** the **5,000 securities with the largest total value** across all funds, plus a **random 1,000 from the rest**
  (seed 42). Every result is reported for the two groups separately and together.
- **Resolved automatically:** all of these hold:
  1. OpenFIGI returns results, and they belong to exactly **one share-class FIGI** (for securities without share classes,
     such as most bonds, exactly one FIGI-level security).
  2. ISIN and CUSIP check digits are valid.
  3. If N-PORT reports an issuer LEI, it has a valid checksum and exists in GLEIF with status ISSUED or LAPSED.
  4. If both N-PORT and the GLEIF ISIN-to-LEI file give an LEI, they are the same LEI.
  5. The issuer name in N-PORT and the security name from OpenFIGI agree: Jaro-Winkler similarity of the cleaned names
     at least **0.80**, or one cleaned name contains the other.
  Anything else goes to the **review queue**, with the first rule it failed as the reason.
- **Correct:** a resolved record is correct if the FIGI names the same security the fund reported (same issuer and,
  for debt, the same issue), judged by reading the N-PORT issuer and title against the OpenFIGI name and description.
- **Range:** 90% Wilson interval for proportions.

## Questions and how each is decided
- **Q1, automation:** at least **85%** of the universe by count resolves automatically.
  *Met* if the 90% range is entirely at or above 85%; *not met* if entirely below; otherwise inconclusive.
- **Q2, precision:** in a random sample of **200** automatically resolved records (seed 42), at least **98%** are correct.
  *Met* if the lower end of the 90% range is at least 95% and the point estimate is at least 98%; *not met* otherwise.
- **Q3, source agreement:** when N-PORT and the GLEIF ISIN-to-LEI file both give an issuer LEI, they agree at least
  **95%** of the time. Decided by the point estimate and its 90% range, as Q1.

**Reported but not deciding anything:** the business metrics (review queue per 1,000 securities, conflicts found by
type, share of universe value resolved, run time and API calls per run); results for the top 5,000 and the random 1,000
separately; and the breakdown of review reasons.

## Tasks
1. Probe: confirm N-PORT file and field names, OpenFIGI, GLEIF and EDGAR responses (GitHub Actions).
2. Extract the universe from N-PORT → `data/raw/universe.parquet`.
3. Enrich: OpenFIGI → `data/raw/openfigi.parquet`; GLEIF → `data/raw/gleif_lei.parquet`, `data/raw/gleif_isin_lei.parquet`;
   EDGAR → `data/raw/edgar_tickers.parquet`.
4. dbt build on DuckDB: staging, intermediate candidates, marts (`security_master`, `review_queue`, `conflicts`) with tests.
5. Airflow 3 DAG that runs 2–4; the same steps run in GitHub Actions on a schedule.
6. Hand check: `data/review/hand_check.csv`, 200 rows, published with every label.
7. Notebook `03_results`: Q1–Q3 exactly as defined → `data/results.json`.
8. Website, README, CV bullets.

## Done when
- Q1–Q3 each have a verdict with numbers.
- The DAG parses and runs end to end; dbt tests pass; the scheduled workflow has a successful run.
- The site is live, works on a phone in light and dark mode, and axe reports no violations.
- Every commit is in Aditya's name only.
