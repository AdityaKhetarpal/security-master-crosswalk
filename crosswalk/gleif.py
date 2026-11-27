"""Step 3: legal entities from GLEIF.

The LEI (Legal Entity Identifier) names the company behind a security. GLEIF publishes two things we use:
- the **ISIN-to-LEI relationship file**, a daily ZIP that says which LEI issued which ISIN;
- the **LEI records API**, which gives each LEI's legal name, country and registration status
  (ISSUED = kept up to date, LAPSED = not renewed but still the same entity, RETIRED/MERGED/ANNULLED = no longer valid).
"""
import io
import time
import zipfile

import duckdb
import pandas as pd
import requests

from . import config

API_HEADERS = {"Accept": "application/vnd.api+json"}


def isin_lei_file() -> tuple[pd.DataFrame, str]:
    """Rows of the newest ISIN-to-LEI file for the ISINs in our universe."""
    listing = requests.get(config.GLEIF_ISIN_LEI_LIST, timeout=60).json()
    newest = max(listing["data"], key=lambda d: d["attributes"]["uploadedAt"])
    name = newest["attributes"]["fileName"]
    path = config.CACHE / name
    config.CACHE.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with requests.get(newest["attributes"]["downloadLink"], stream=True, timeout=900) as r:
            r.raise_for_status()
            with open(path, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
    csv_path = config.CACHE / (path.stem + ".csv")
    if not csv_path.exists():
        with zipfile.ZipFile(path) as z:
            member = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            with z.open(member) as src, open(csv_path, "wb") as dst:
                while chunk := src.read(1 << 20):
                    dst.write(chunk)
    isins = pd.read_parquet(config.RAW / "universe.parquet")["isin"].dropna().unique()
    con = duckdb.connect()
    con.register("wanted", pd.DataFrame({"isin": isins}))
    data = con.execute(f"""
        SELECT upper(trim(m.LEI)) AS lei, upper(trim(m.ISIN)) AS isin
        FROM read_csv('{csv_path}', header=true, all_varchar=true) m
        JOIN wanted w ON upper(trim(m.ISIN)) = w.isin
    """).df()
    return data, name


def lei_records(leis: list[str]) -> pd.DataFrame:
    """Look up LEIs 200 at a time, about one request a second."""
    rows = []
    leis = sorted(set(leis))
    for i in range(0, len(leis), 200):
        chunk = leis[i:i + 200]
        url = f"{config.GLEIF_API}/lei-records?filter[lei]={','.join(chunk)}&page[size]=200"
        for attempt in range(6):
            r = requests.get(url, headers=API_HEADERS, timeout=60)
            if r.status_code == 200:
                break
            time.sleep(min(60, 5 * 2 ** attempt))
        r.raise_for_status()
        for d in r.json()["data"]:
            a = d["attributes"]
            e = a["entity"]
            rows.append({
                "lei": a["lei"], "legal_name": e["legalName"]["name"],
                "other_names": " | ".join(n["name"] for n in e.get("otherNames") or []),
                "country": (e.get("legalAddress") or {}).get("country"), "jurisdiction": e.get("jurisdiction"),
                "category": e.get("category"), "entity_status": e.get("status"),
                "registration_status": a["registration"]["status"],
                "last_update": a["registration"].get("lastUpdateDate"),
            })
        time.sleep(1.1)
    return pd.DataFrame(rows, columns=["lei", "legal_name", "other_names", "country", "jurisdiction", "category",
                                       "entity_status", "registration_status", "last_update"])


def run() -> dict:
    mapping, file_name = isin_lei_file()
    mapping.to_parquet(config.RAW / "gleif_isin_lei.parquet", index=False)
    uni = pd.read_parquet(config.RAW / "universe.parquet")
    wanted = set(uni["reported_lei"].dropna()) | set(mapping["lei"].dropna())
    records = lei_records([x for x in wanted if isinstance(x, str) and len(x) == 20])
    records.to_parquet(config.RAW / "gleif_lei.parquet", index=False)
    return {"isin_lei_file": file_name, "isin_lei_rows": len(mapping), "leis_asked": len(wanted), "leis_found": len(records)}
