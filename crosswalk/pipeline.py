"""Run the pipeline steps from the command line. The Airflow DAG calls the same functions.

    python -m crosswalk.pipeline all            # extract, openfigi, gleif, edgar, dbt, publish
    python -m crosswalk.pipeline extract --quarter 2026q3
    python -m crosswalk.pipeline dbt publish

Each run appends its step timings to data/run_log.json, which the website shows as the run history.
"""
import argparse
import json
import time
from datetime import datetime, timezone

from . import config, dbt_run, edgar, gleif, nport, openfigi, publish

STEPS = {
    "extract": lambda a: nport.run(a.quarter),
    "openfigi": lambda a: openfigi.run(),
    "gleif": lambda a: gleif.run(),
    "edgar": lambda a: edgar.run(),
    "dbt": lambda a: dbt_run.run("build"),
    "publish": lambda a: publish.run(),
}


def log_run(record: dict) -> None:
    path = config.DATA / "run_log.json"
    runs = json.loads(path.read_text()) if path.exists() else []
    runs = (runs + [record])[-30:]                 # keep the last 30 runs
    path.write_text(json.dumps(runs, indent=1))
    # The publish step copies the log before this run has finished, so copy it again now that this run is in it.
    if publish.WEB.exists():
        (publish.WEB / "runs.json").write_text(path.read_text())


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("steps", nargs="+", choices=[*STEPS, "all"])
    p.add_argument("--quarter", default=None, help="e.g. 2026q3; default is the newest available")
    p.add_argument("--trigger", default="manual", help="what started this run, for the run log")
    a = p.parse_args()
    steps = list(STEPS) if "all" in a.steps else a.steps
    record = {"started": datetime.now(timezone.utc).isoformat(timespec="seconds"), "trigger": a.trigger, "steps": []}
    ok = True
    try:
        for name in steps:
            t = time.time()
            print(f"== {name}", flush=True)
            out = STEPS[name](a)
            record["steps"].append({"step": name, "seconds": round(time.time() - t, 1), "ok": True, "out": out})
            print(json.dumps(out, default=str), flush=True)
    except Exception as e:                           # record the failure, then fail the job
        ok = False
        record["steps"].append({"step": name, "seconds": round(time.time() - t, 1), "ok": False, "error": str(e)[:500]})
        raise
    finally:
        record["ok"] = ok
        if len(steps) > 1:
            log_run(record)


if __name__ == "__main__":
    main()
