"""Step 6: write the outputs people use: the security master as CSV and Parquet, and small JSON files for the website."""
import json
import os
from pathlib import Path

import duckdb

from . import config

WEB = Path(os.environ.get("SMC_WEB_DIR", config.ROOT / "web" / "public" / "data"))
OUT = Path(os.environ.get("SMC_OUT_DIR", config.DATA / "outputs"))


def run() -> dict:
    con = duckdb.connect(str(config.WAREHOUSE))      # same settings as dbt's connection, which may still be open
    out = OUT
    out.mkdir(parents=True, exist_ok=True)
    for t in ("crosswalk", "security_master", "review_queue", "conflicts"):
        con.execute(f"COPY (SELECT * FROM {t}) TO '{out / (t + '.parquet')}' (FORMAT parquet)")
    con.execute(f"COPY (SELECT * FROM security_master ORDER BY value_rank) TO '{out / 'security_master.csv'}' (HEADER)")

    WEB.mkdir(parents=True, exist_ok=True)
    metrics = con.execute("SELECT * FROM run_metrics").df().to_dict("records")
    reasons = con.execute("""SELECT review_reason, universe_group, count(*) AS n, sum(value_usd) AS value_usd
                             FROM crosswalk WHERE status = 'review' GROUP BY ALL ORDER BY n DESC""").df().to_dict("records")
    conflicts = con.execute("""SELECT conflict, count(DISTINCT security_id) AS n, sum(value_usd) AS value_usd
                               FROM conflicts GROUP BY conflict ORDER BY n DESC""").df().to_dict("records")
    # a compact lookup: one array per security, columns named once, so the file stays small
    cols = ["security_id", "status", "review_reason", "universe_group", "value_rank", "value_usd", "n_funds", "isin", "cusip",
            "figi", "composite_figi", "figi_ticker", "figi_name", "security_type2", "market_sector", "issuer_lei",
            "issuer_legal_name", "reported_lei", "mapped_lei", "cik", "nport_issuer_name", "nport_title", "asset_cat",
            "country", "name_similarity"]
    rows = con.execute(f"SELECT {', '.join(cols)} FROM crosswalk ORDER BY value_rank").fetchall()
    lookup = {"columns": cols, "rows": [[None if v != v else v for v in r] for r in rows]}   # NaN -> null
    meta_path = config.RAW / "nport_meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    (WEB / "overview.json").write_text(json.dumps({"nport": meta, "metrics": metrics, "reasons": reasons,
                                                   "conflicts": conflicts}, default=str, indent=1))
    (WEB / "lookup.json").write_text(json.dumps(lookup, default=str, separators=(",", ":")))
    runs = config.DATA / "run_log.json"
    if runs.exists():
        (WEB / "runs.json").write_text(runs.read_text())
    return {"securities": len(rows), "files": ["overview.json", "lookup.json", "runs.json"]}
