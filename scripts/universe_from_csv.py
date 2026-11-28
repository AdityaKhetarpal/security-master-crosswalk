"""Turn the universe CSV made by scripts/nport_browser.js into data/raw/universe.parquet, adding the check-digit flags
with crosswalk/checks.py, exactly as crosswalk/nport.py would. Also writes data/raw/nport_meta.json.

    python scripts/universe_from_csv.py data/raw/universe_2026q3.csv data/raw/nport_meta_2026q3.json
"""
import json
import shutil
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from crosswalk import checks, config  # noqa: E402

csv_path, meta_path = Path(sys.argv[1]), Path(sys.argv[2])
data = pd.read_csv(csv_path, dtype=str, keep_default_na=False)          # every column as text first
data = data.replace({"": None})
for c in ("n_reported_leis", "n_holdings", "n_funds", "value_rank"):
    data[c] = data[c].astype(int)
data["value_usd"] = data["value_usd"].astype(float)
data["isin_check_ok"] = data["isin"].map(lambda x: checks.isin_valid(x) if isinstance(x, str) else None)
data["cusip_check_ok"] = data["cusip"].map(lambda x: checks.cusip_valid(x) if isinstance(x, str) else None)
data["reported_lei_check_ok"] = data["reported_lei"].map(lambda x: checks.lei_valid(x) if isinstance(x, str) else None)
assert len(data) == config.TOP_N + config.TAIL_N and data["security_id"].is_unique
config.RAW.mkdir(parents=True, exist_ok=True)
data.to_parquet(config.RAW / "universe.parquet", index=False)
shutil.copyfile(meta_path, config.RAW / "nport_meta.json")
print(len(data), "securities;", json.loads(meta_path.read_text())["quarter"])
