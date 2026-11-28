"""Step 4: SEC CIK numbers for listed tickers, from the SEC's company_tickers_exchange.json.

The CIK is the SEC's number for a company that files with it. The file is read from the cache when present (in CI it
comes from this repo's release, because the SEC refuses requests from shared cloud servers).
"""
import json

import pandas as pd
import requests

from . import config


def run() -> dict:
    path = config.CACHE / "company_tickers_exchange.json"
    saved = config.RAW / "sec_company_tickers.csv"      # a copy saved from a browser on sec.gov (see README)
    if not path.exists() and saved.exists():
        data = pd.read_csv(saved, dtype=str)
        data["ticker"] = data["ticker"].str.upper()
        data["cik"] = data["cik"].astype(int).map(lambda c: f"{c:010d}")
        if "name" not in data:
            data["name"] = None
        data[["cik", "name", "ticker", "exchange"]].to_parquet(config.RAW / "edgar_tickers.parquet", index=False)
        return {"tickers": len(data), "source": "saved copy"}
    if path.exists():
        raw = json.loads(path.read_text())
    else:
        r = requests.get(config.EDGAR_TICKERS, headers=config.SEC_HEADERS, timeout=60)
        r.raise_for_status()
        raw = r.json()
    data = pd.DataFrame(raw["data"], columns=raw["fields"])
    data["ticker"] = data["ticker"].str.upper()
    data["cik"] = data["cik"].astype(int).map(lambda c: f"{c:010d}")      # the SEC writes CIKs as 10 digits
    data = data[["cik", "name", "ticker", "exchange"]]
    data.to_parquet(config.RAW / "edgar_tickers.parquet", index=False)
    return {"tickers": len(data)}
