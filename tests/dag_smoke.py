"""Run the real Airflow DAG once with dag.test(). The four download steps are replaced by the synthetic fixture,
so the run needs no network; dbt_build and publish run for real. Usage (in an Airflow environment):
    AIRFLOW_HOME=/tmp/af SMC_RAW_DIR=/tmp/smc/raw SMC_WAREHOUSE=/tmp/smc/w.duckdb SMC_WEB_DIR=/tmp/smc/web \
    SMC_OUT_DIR=/tmp/smc/out python tests/dag_smoke.py   (after `airflow db migrate` and `airflow dags reserialize`)
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from crosswalk import config, edgar, gleif, nport, openfigi  # noqa: E402
from tests import fixtures  # noqa: E402

fixtures.write(config.RAW)
nport.run = lambda quarter=None: {"fixture": True}
openfigi.run = gleif.run = edgar.run = lambda: {"fixture": True}

import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("smc_dag", ROOT / "dags" / "security_master_crosswalk.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)                     # an import error here is a broken DAG file
dag = module.dag_object
for t in dag.tasks:
    t.retries = 0                                   # fail fast in the smoke test
print("tasks:", sorted(t.task_id for t in dag.tasks))
run = dag.test()
states = {ti.task_id: ti.state for ti in run.get_task_instances()}
print("states:", states)
assert all(s == "success" for s in states.values()), states
print("DAG run succeeded")
