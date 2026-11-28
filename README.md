# Security Master Crosswalk

**Can the securities US funds hold be matched to one global identifier and one legal entity automatically, and which
need a person?**

Live site: **[security-master-crosswalk.vercel.app](https://security-master-crosswalk.vercel.app)**

A security master is the reference table every investment system relies on: one row per security, with its identifiers
(ISIN, CUSIP, ticker, FIGI) and the legal entity that issued it. This project builds one from public data for the
6,000 securities US mutual funds and ETFs reported holding in SEC Form N-PORT (filed July–September 2026), using five
matching rules fixed **before** any data was downloaded:
[design](input/ideas/smc-design.md) · [locked plan](input/ideas/smc-plan.md) · [change log](knowledge/_meta/log.md).

## Results

| | |
|---|---|
| Universe | 6,000 securities: the 5,000 largest by value plus a random 1,000 of the other 223,427, from 13,937 funds' latest N-PORT portfolios |
| Q1: at least 85% resolve with no person involved | **Not met.** 4,689 of 6,000 resolved automatically: **78.2%** (90% range 77.3%–79.0%). Top 5,000: 81.7%; random 1,000: 60.5% |
| Q2: at least 98% of automatic matches are right | **Met.** **200 of 200** correct when checked by hand (90% range 98.7%–100%). Every label is in [`data/review/hand_check.csv`](data/review/hand_check.csv) |
| Q3: N-PORT and GLEIF agree on the issuer at least 95% of the time | **Met.** **98.0%** of 3,210 securities where both name an issuer LEI (90% range 97.5%–98.3%) |
| Review queue | 1,311 securities, 219 per 1,000. The resolved 78% hold 88% of the universe's value |
| Conflicts caught | 305 securities whose funds report different issuer LEIs, 65 where N-PORT and GLEIF disagree, 20 reported LEIs that are retired or merged, 5 that GLEIF doesn't know, 2 failed check digits |

**Found after the test (exploratory, not part of the locked questions):** 1,087 of the 1,311 in review failed only the
name rule, mostly Treasuries, municipal bonds and fund share classes, because OpenFIGI abbreviates issuer names
("US TREASURY N/B"). Of 50 checked by hand ([`data/review/name_mismatch_check.csv`](data/review/name_mismatch_check.csv)), 46 were the right
security anyway, 2 were genuinely wrong and 2 unclear. If a confirmed issuer LEI could stand in for the name, 86.1% would
resolve. The locked rule is unchanged; that is the change to test next quarter.

## How it works

```
SEC N-PORT ─► extract ─┬─► openfigi (FIGI per security) ──┐
 (quarterly)  universe ├─► gleif (LEIs, ISIN-to-LEI file) ├─► dbt build on DuckDB ─► publish ─► notebooks ─► website
                       └─► edgar (ticker to CIK) ─────────┘   (5 rules, 13 tests)     (CSV, Parquet, JSON)
```

| Part | What it does |
|---|---|
| [`dags/security_master_crosswalk.py`](dags/security_master_crosswalk.py) | Airflow 3.4 DAG: the three enrichment tasks run in parallel, a failed dbt test stops the run, each output is an Airflow Asset |
| [`crosswalk/`](crosswalk) | The task code: N-PORT extract, OpenFIGI (paced by its rate-limit headers, every answer cached), GLEIF, EDGAR, dbt runner, publish |
| [`dbt/models/`](dbt/models) | Staging, candidate and rule models in SQL, then `crosswalk`, `security_master`, `review_queue`, `conflicts`, `run_metrics` |
| [`notebooks/`](notebooks) | 01 the universe, 02 the hand-check sample, 03 the locked questions with Wilson intervals |
| [`tests/`](tests) | Check-digit tests, the N-PORT step on synthetic tables, and the full dbt build on a fixture with one security per rule |
| [`.github/workflows/`](.github/workflows) | CI runs the tests and the whole DAG once on Airflow 3.4 on every push; the pipeline workflow reruns everything monthly |

The five rules, checked in order (a security leaves at the first one it fails):
1. OpenFIGI returns exactly one share-class FIGI (for a bond, one FIGI).
2. The ISIN and CUSIP check digits are valid.
3. The issuer LEI the funds reported exists in GLEIF and is ISSUED or LAPSED.
4. N-PORT and GLEIF's ISIN-to-LEI file name the same issuer.
5. The fund's issuer name and OpenFIGI's name match after cleaning (Jaro-Winkler at least 0.80, or one contains the other).

## Getting the SEC data

The SEC refuses requests from shared cloud servers such as GitHub Actions. So the quarterly N-PORT ZIP was downloaded in
a normal browser on sec.gov and processed there by [`scripts/nport_browser.js`](scripts/nport_browser.js), a port of
`crosswalk/nport.py` that is tested against the same synthetic tables. Only the finished universe
([`data/raw/universe_2026q3.csv`](data/raw/universe_2026q3.csv)) was saved. From a personal connection,
`python -m crosswalk.pipeline all` downloads from the SEC directly.

## Run it

```bash
pip install -r requirements.txt
python -m pytest                                   # tests, including a dbt build on synthetic data
python -m crosswalk.pipeline all                   # from a connection the SEC accepts
python scripts/run_notebooks.py 01 02 03
cd web && npm install && npm run dev
```

With Airflow: install `apache-airflow==3.4.0` with its published constraints, point `AIRFLOW__CORE__DAGS_FOLDER` at `dags/`,
then `airflow dags test security_master_crosswalk`.

## Limits

- Rules, not a learned model: easy to audit, but strict. The name rule sends many correct matches to review.
- One reviewer checked the samples by hand. Every label is published.
- One quarter. Identifier changes over time and corporate actions are not followed. Some funds' latest filing in the
  quarter reports an older period.
- Values are as funds reported them; 2 values typed in the wrong units were rebuilt from the fund's own percentages.
- Reference-data research on public data. Not investment advice. Not affiliated with the SEC, Bloomberg or GLEIF.

## Data and terms

SEC Form N-PORT data sets and company tickers (US government works) · OpenFIGI API v3 (FIGIs are public domain) ·
GLEIF API and ISIN-to-LEI relationship file (GLEIF open data).

## CV bullets

- Built a security master for 6,000 securities held by 13,937 US funds (SEC N-PORT), matching each to an OpenFIGI identifier and a GLEIF legal entity with five pre-registered rules in dbt on DuckDB, orchestrated by an Airflow 3.4 DAG and rerun monthly in GitHub Actions.
- Resolved 78.2% of securities (88% of their value) with no manual review at 100% precision on a 200-record hand check, and routed the other 1,311 to a review queue with reasons, catching 305 securities whose funds reported conflicting issuer LEIs.
- Shipped CI that runs unit tests, 13 dbt data tests and the full DAG on every push, and a public lookup and review-queue site in Next.js on Vercel.
