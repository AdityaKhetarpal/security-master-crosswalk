"""Step 2: ask OpenFIGI which FIGI each security is.

FIGI (Financial Instrument Global Identifier) is an open identifier, dedicated to the public domain by Bloomberg.
One security has a **share-class FIGI** (the security itself), a **composite FIGI** per country, and one FIGI per
exchange listing. Asking for Apple's ISIN returns dozens of listings that all share one share-class FIGI.

Without an API key OpenFIGI allows 25 requests a minute with 10 identifiers each. Every answer is cached, so a re-run
only asks for securities it has not seen.
"""
import json
import time

import pandas as pd
import requests

from . import config

FIELDS = ["figi", "name", "ticker", "exchCode", "compositeFIGI", "shareClassFIGI", "securityType", "securityType2",
          "marketSector", "securityDescription"]


def _post(jobs: list[dict]) -> list[dict]:
    """One request, paced by the rate-limit headers OpenFIGI sends back. Retries after a 429 or a server error."""
    headers = {"Content-Type": "application/json"}
    if config.OPENFIGI_KEY:
        headers["X-OPENFIGI-APIKEY"] = config.OPENFIGI_KEY
    for attempt in range(8):
        r = requests.post(config.OPENFIGI_URL, json=jobs, headers=headers, timeout=60)
        if r.status_code == 200:
            remaining = int(r.headers.get("ratelimit-remaining", 1))
            if remaining <= 1:                       # window used up: wait for it to reset
                time.sleep(int(r.headers.get("ratelimit-reset", 60)) + 1)
            return r.json()
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(min(60, 5 * 2 ** attempt))
            continue
        r.raise_for_status()
    raise RuntimeError("OpenFIGI kept refusing after 8 attempts")


def _cache_path():
    return config.CACHE / "openfigi.jsonl"


def _load_cache() -> dict:
    cache = {}
    if _cache_path().exists():
        for line in _cache_path().read_text().splitlines():
            item = json.loads(line)
            cache[(item["idType"], item["idValue"])] = item["result"]
    return cache


def map_ids(pairs: list[tuple[str, str]]) -> dict:
    """Map (idType, idValue) pairs, using the cache where possible."""
    cache = _load_cache()
    todo = [p for p in dict.fromkeys(pairs) if p not in cache]
    batch = 100 if config.OPENFIGI_KEY else 10
    config.CACHE.mkdir(parents=True, exist_ok=True)
    with open(_cache_path(), "a") as f:
        for i in range(0, len(todo), batch):
            chunk = todo[i:i + batch]
            results = _post([{"idType": t, "idValue": v} for t, v in chunk])
            for (t, v), res in zip(chunk, results):
                cache[(t, v)] = res
                f.write(json.dumps({"idType": t, "idValue": v, "result": res}) + "\n")
            if (i // batch) % 25 == 0:
                print(f"openfigi: {i + len(chunk):,} of {len(todo):,} new identifiers", flush=True)
    return cache


def run() -> dict:
    uni = pd.read_parquet(config.RAW / "universe.parquet")
    # Ask by ISIN first; if OpenFIGI knows nothing about the ISIN and a CUSIP exists, ask by CUSIP
    first = [("ID_ISIN", x) if isinstance(x, str) else ("ID_CUSIP", c) for x, c in zip(uni["isin"], uni["cusip"])]
    cache = map_ids(first)
    retry = []
    for (t, v), c in zip(first, uni["cusip"]):
        if t == "ID_ISIN" and "data" not in cache[(t, v)] and isinstance(c, str):
            retry.append(("ID_CUSIP", c))
    cache = map_ids(retry)

    rows, status = [], []
    for sid, (t, v), c in zip(uni["security_id"], first, uni["cusip"]):
        res, used = cache[(t, v)], (t, v)
        if "data" not in res and t == "ID_ISIN" and isinstance(c, str):
            res, used = cache[("ID_CUSIP", c)], ("ID_CUSIP", c)
        status.append({"security_id": sid, "id_type": used[0], "id_value": used[1], "n_results": len(res.get("data", [])),
                       "message": res.get("warning") or res.get("error")})
        for d in res.get("data", []):
            rows.append({"security_id": sid, **{k: d.get(k) for k in FIELDS}})
    figi = pd.DataFrame(rows, columns=["security_id", *FIELDS])
    figi.columns = ["security_id", "figi", "name", "ticker", "exch_code", "composite_figi", "share_class_figi",
                    "security_type", "security_type2", "market_sector", "description"]
    figi.to_parquet(config.RAW / "openfigi.parquet", index=False)
    pd.DataFrame(status).to_parquet(config.RAW / "openfigi_status.parquet", index=False)
    return {"securities": len(uni), "with_results": int(sum(s["n_results"] > 0 for s in status)), "result_rows": len(figi)}
