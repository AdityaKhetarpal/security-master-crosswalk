"""Airflow 3 DAG: build the security master once a month.

    extract (N-PORT universe)
        ├── openfigi   (FIGI per security)
        ├── gleif      (LEIs and the ISIN-to-LEI file)
        └── edgar      (ticker to CIK)
                └── dbt_build  (models + tests; a failed test stops the run)
                        └── publish  (CSV, Parquet, website JSON)

The three enrichment tasks run in parallel because they only depend on the universe. Every task calls the same
function as `python -m crosswalk.pipeline <step>`, so the GitHub Actions schedule and this DAG cannot drift apart.
Each task writes a file that is declared as an Airflow Asset, so the UI shows what was produced and when.
"""
import sys
from datetime import datetime, timedelta
from pathlib import Path

from airflow.sdk import Asset, Param, dag, task

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))           # so tasks can import the crosswalk package

RAW = PROJECT / "data" / "raw"
UNIVERSE = Asset(f"file://{RAW / 'universe.parquet'}")
FIGI = Asset(f"file://{RAW / 'openfigi.parquet'}")
LEI = Asset(f"file://{RAW / 'gleif_lei.parquet'}")
TICKERS = Asset(f"file://{RAW / 'edgar_tickers.parquet'}")
MASTER = Asset(f"file://{PROJECT / 'data' / 'outputs' / 'security_master.parquet'}")


@dag(
    dag_id="security_master_crosswalk",
    schedule="@monthly",                    # N-PORT data sets are quarterly; a monthly run picks up a new quarter promptly
    start_date=datetime(2026, 11, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5), "retry_exponential_backoff": True},
    params={"quarter": Param(None, type=["null", "string"], description="N-PORT quarter such as 2026q3; empty = newest")},
    tags=["reference-data", "dbt", "duckdb"],
    doc_md=__doc__,
)
def security_master_crosswalk():
    @task(outlets=[UNIVERSE], execution_timeout=timedelta(minutes=45))
    def extract(**context) -> dict:
        from crosswalk import nport
        return nport.run(context["params"].get("quarter"))

    @task(outlets=[FIGI], execution_timeout=timedelta(minutes=90))   # keyless OpenFIGI: 25 requests a minute
    def openfigi(_: dict) -> dict:
        from crosswalk import openfigi as step
        return step.run()

    @task(outlets=[LEI], execution_timeout=timedelta(minutes=45))
    def gleif(_: dict) -> dict:
        from crosswalk import gleif as step
        return step.run()

    @task(outlets=[TICKERS], execution_timeout=timedelta(minutes=10))
    def edgar(_: dict) -> dict:
        from crosswalk import edgar as step
        return step.run()

    @task(execution_timeout=timedelta(minutes=20), retries=0)      # a failing data test should stop the run, not retry
    def dbt_build(*_: dict) -> dict:
        from crosswalk import dbt_run
        return dbt_run.run("build")

    @task(outlets=[MASTER])
    def publish(_: dict) -> dict:
        from crosswalk import publish as step
        return step.run()

    universe = extract()
    built = dbt_build(openfigi(universe), gleif(universe), edgar(universe))
    publish(built)


dag_object = security_master_crosswalk()
