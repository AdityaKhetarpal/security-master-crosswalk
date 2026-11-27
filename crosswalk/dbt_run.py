"""Step 5: run the dbt models and tests on DuckDB. A failing dbt test fails the pipeline (and the Airflow task)."""
import os

from dbt.cli.main import dbtRunner

from . import config


def run(*args: str) -> dict:
    os.environ["SMC_RAW_DIR"] = str(config.RAW.resolve())
    os.environ["SMC_WAREHOUSE"] = str(config.WAREHOUSE.resolve())
    config.WAREHOUSE.parent.mkdir(parents=True, exist_ok=True)
    cmd = list(args) or ["build"]
    res = dbtRunner().invoke([*cmd, "--project-dir", str(config.DBT_DIR), "--profiles-dir", str(config.DBT_DIR)])
    if not res.success:
        raise RuntimeError(f"dbt {' '.join(cmd)} failed: {res.exception or 'a model or test failed (see the log above)'}")
    return {"dbt": " ".join(cmd), "ok": True}
