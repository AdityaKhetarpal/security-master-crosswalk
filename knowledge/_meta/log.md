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
- 2026-11-28 · data access · The N-PORT 2026 Q3 ZIP (462 MB) was downloaded in Aditya's own browser on sec.gov and processed
  there by `scripts/nport_browser.js`, a line-for-line port of `crosswalk/nport.py` (checked against the same synthetic test
  tables). Only the finished universe (`data/raw/universe_2026q3.csv`) and its summary were saved to the repo. The random
  1,000 is drawn with mulberry32(42) and a Fisher-Yates shuffle over the remaining securities sorted by id, instead of
  pandas' `sample(random_state=42)`: still a fixed-seed random draw, as the plan requires, but a different set of ids.
- 2026-11-28 · data cleaning, decided while reading the data (it changes which securities rank in the top 5,000, not the
  rules): N-PORT's `CURRENCY_VALUE` is the holding's value **in US dollars**; `EXCHANGE_RATE` is only the rate the fund
  used. The first version divided foreign holdings by that rate, which was wrong, and a few filers had also typed values in
  the wrong units (the first run put Samsung at $33 trillion). The value is now taken as reported, except that when it
  contradicts the holding's own share of the fund's net assets (`PERCENTAGE` × `NET_ASSETS`) by more than ten times, it is
  rebuilt from that share. In 2026 Q3 this rebuilt 2 values. Both `nport.py` and the browser script apply the same rule.
- 2026-11-28 · note · Some funds' latest filing in the 2026 Q3 data set reports an older period (report dates run from
  30 Apr 2024 to 31 Jul 2026). The plan says "each fund's latest filing in the quarter", so these are kept as they are.
