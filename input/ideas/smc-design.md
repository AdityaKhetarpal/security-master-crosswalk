---
title: "Can the securities US funds hold be matched to one global identifier and one legal entity automatically, and which need a person?"
type: design
created: 2026-11-27
updated: 2026-11-27
tags: [reference-data, security-master, entity-resolution, data-engineering, airflow, dbt]
status: approved
author: mixed
---

# Security Master Crosswalk

Approved by Aditya on 27 Nov 2026 ("start the security master crosswalk and push the project directly in one shot").
He asked for one-shot delivery, so the section-by-section sign-off was replaced by that approval.

## Research question
For the securities that US mutual funds and ETFs report holding, how many can be matched **automatically** to one
OpenFIGI identifier and one legal entity (LEI), how often do the public sources disagree, and how big is the queue
that a person would have to review?

## Why it matters (short)
- A security master is the table every investment system leans on: one row per security with its identifiers
  (CUSIP, ISIN, ticker, FIGI) and its issuer. When two systems name the same bond differently, positions, risk and
  client reports break.
- BlackRock's Aladdin Data postings (Gurgaon, Nov 2026) put reference-data integrity, data-quality frameworks and
  "DAG-based workflow orchestration" at the centre of the work. This project does that job on public data.

## Method
1. **Universe:** one quarter of SEC Form N-PORT holdings (the monthly portfolio reports US funds file). Keep holdings that
   carry a CUSIP or ISIN, group them into unique securities and rank by total reported value.
2. **Enrich:** OpenFIGI (identifier mapping), GLEIF (legal entities and the ISIN-to-LEI file) and SEC EDGAR (ticker to CIK).
3. **Resolve in SQL (dbt on DuckDB):** deterministic rules first: exactly one FIGI share class, valid check digits,
   issuer LEI valid in GLEIF, names that agree. Anything that fails a rule goes to a **review queue** with a reason.
4. **Orchestrate:** one Airflow 3 DAG (extract → enrich → dbt build with tests → publish). The same task code runs on a
   schedule in GitHub Actions, so the run history is public.
5. **Check by hand:** a random sample of automatically resolved records is checked by reading both sides, and the
   precision is published with a range.
6. **Website:** Next.js on Vercel (GSAP, Vanta, Lenis): the answer, a lookup for any security, the review queue and the method.

Rejected alternatives: a learned match model first (rules are explainable and auditable; a model is the next step once
labelled pairs exist); paid vendor data (not public); issuer holdings files such as iShares CSVs (their terms forbid republishing).

## Data
- **SEC Form N-PORT data sets** (quarterly ZIPs, public domain). Field names are confirmed from the data set's own files
  by a probe run before the full download.
- **OpenFIGI API v3** (mapping; keyless limit 25 requests a minute, 10 identifiers per request).
- **GLEIF API** (LEI records) and **GLEIF ISIN-to-LEI mapping file** (daily).
- **SEC EDGAR** `company_tickers.json` (ticker to CIK).

## Output
☑ GitHub repo + live website · ☑ README with measured numbers and CV bullets

## Risks
- **Rate limits:** OpenFIGI keyless limits cap the universe size; the pipeline paces itself and caches every response.
- **Licences:** N-PORT and EDGAR are US government works. OpenFIGI and GLEIF terms are checked before their fields are
  republished; if unclear, the site shows derived results only.
- **Bias toward big names:** the top securities by value are the easy ones, so a random sample from the rest is added.
- **Hand check by one reviewer:** stated plainly; the sample and every label are published so anyone can re-check.

## Not investigated
Prices, corporate actions, history of identifier changes, derivatives and private assets, and anything outside N-PORT.
