# Change log

Changes to the locked plan (`input/ideas/smc-plan.md`) after 27 Nov 2026 are recorded here. A result affected by a change
is labelled exploratory.

- 2026-11-27 · plan · Design and plan written and locked before any data was downloaded.
- 2026-11-27 · data access · **The SEC refuses requests from GitHub's shared servers** (the probe got "Request Rate Threshold
  Exceeded" and "Undeclared Automated Tool" on the first request). The pipeline does not try to get around this. The N-PORT ZIP
  and `company_tickers_exchange.json` are downloaded by hand from sec.gov and attached to a GitHub release (`nport-<quarter>`),
  and the scheduled workflow reads them from there. OpenFIGI and GLEIF answer normally from GitHub Actions.
- 2026-11-27 · implementation, decided before any holdings data was read (no effect on the locked rules):
  - "Equity or debt" means N-PORT asset categories EC (common equity), EP (preferred equity) and DBT (debt).
  - Each fund's portfolio is its latest filing in the quarter: newest report date, then newest filing date, so an amendment
    (NPORT-P/A) replaces the filing it amends.
  - CUSIP placeholders that some funds type in (000000000, 999999999, N/A, NONE) count as "no CUSIP".
  - A CUSIP-only holding joins the ISIN that contains its CUSIP, when that ISIN appears elsewhere in the data.
  - OpenFIGI is asked by ISIN; if it knows nothing about the ISIN and a CUSIP exists, it is asked by CUSIP.
  - If GLEIF maps an ISIN to several LEIs, the reported LEI "agrees" when it is one of them.
