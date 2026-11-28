"""Step 1: build the universe of securities from one quarter of SEC Form N-PORT holdings.

N-PORT is the monthly portfolio report every US mutual fund and ETF files with the SEC. The SEC publishes the filings as
quarterly ZIPs of tab-separated tables. We need four of them:
- SUBMISSION (one row per filing: report date, filing date, NPORT-P or the amendment NPORT-P/A)
- FUND_REPORTED_INFO (which fund series the filing is for)
- FUND_REPORTED_HOLDING (one row per holding: issuer, CUSIP, LEI, value, asset category)
- IDENTIFIERS (ISIN and ticker for each holding)
"""
import json
import re
import zipfile
from pathlib import Path

import duckdb
import pandas as pd
import requests

from . import checks, config

TABLES = ("SUBMISSION", "FUND_REPORTED_INFO", "FUND_REPORTED_HOLDING", "IDENTIFIERS")


def latest_quarter() -> str:
    """The newest quarter available: a ZIP already in the cache (e.g. fetched from this repo's release), else the SEC page."""
    cached = sorted(p.stem for p in (config.CACHE / "nport").glob("*q[1-4]*.zip")) if (config.CACHE / "nport").exists() else []
    if cached:
        return cached[-1].replace("_nport", "")
    page = requests.get(config.NPORT_PAGE, headers=config.SEC_HEADERS, timeout=60)
    page.raise_for_status()
    quarters = sorted(set(re.findall(r"(\d{4}q[1-4])_nport\.zip", page.text)))
    if not quarters:
        raise RuntimeError("no N-PORT zips found on the SEC page")
    return quarters[-1]


def download(quarter: str) -> Path:
    """Download the quarter's ZIP once (about 450 MB) and unpack only the four tables we use."""
    folder = config.CACHE / "nport" / quarter
    if all((folder / f"{t}.tsv").exists() for t in TABLES):
        return folder
    folder.mkdir(parents=True, exist_ok=True)
    zpath = folder.with_suffix(".zip")
    alt = folder.parent / f"{quarter}_nport.zip"          # the SEC's own file name, as uploaded to the release
    if not zpath.exists() and alt.exists():
        zpath = alt
    if not zpath.exists():
        # The SEC refuses requests from shared cloud servers such as GitHub Actions, so in CI the ZIP comes from this
        # repo's release (downloaded once by hand from sec.gov). From a personal connection this download works.
        with requests.get(config.NPORT_ZIP.format(quarter=quarter), headers=config.SEC_HEADERS, stream=True, timeout=900) as r:
            r.raise_for_status()
            with open(zpath, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
    with zipfile.ZipFile(zpath) as z:
        for name in z.namelist():
            stem = Path(name).stem.upper()
            if stem in TABLES:
                with z.open(name) as src, open(folder / f"{stem}.tsv", "wb") as dst:
                    while chunk := src.read(1 << 20):
                        dst.write(chunk)
    missing = [t for t in TABLES if not (folder / f"{t}.tsv").exists()]
    if missing:
        raise RuntimeError(f"tables missing from the ZIP: {missing}")
    return folder


def _date(col: str) -> str:
    """N-PORT dates have appeared in more than one format, so try each."""
    return (f"coalesce(try_strptime({col}, '%d-%b-%Y'), try_strptime({col}, '%Y-%m-%d'), "
            f"try_strptime({col}, '%m/%d/%Y'), try_strptime({col}, '%Y-%m-%d %H:%M:%S'))")


def holdings(folder: Path) -> pd.DataFrame:
    """In-scope holdings from each fund's latest filing in the quarter, one row per holding."""
    con = duckdb.connect()
    for t in TABLES:
        con.execute(f"""CREATE VIEW {t.lower()} AS SELECT * FROM read_csv('{folder / (t + ".tsv")}',
                        delim='\t', header=true, all_varchar=true, quote='', ignore_errors=true)""")
    return con.execute(f"""
        WITH filings AS (
            SELECT s.ACCESSION_NUMBER, coalesce(i.SERIES_ID, 'acc:' || s.ACCESSION_NUMBER) AS series_id,
                   try_cast(i.NET_ASSETS AS DOUBLE) AS net_assets,
                   i.SERIES_NAME AS series_name, {_date('s.REPORT_DATE')} AS report_date, {_date('s.FILING_DATE')} AS filing_date
            FROM submission s JOIN fund_reported_info i USING (ACCESSION_NUMBER)
            WHERE s.SUB_TYPE IN ('NPORT-P', 'NPORT-P/A')
        ),
        latest AS (   -- each fund's most recent portfolio; an amendment replaces the filing it amends
            SELECT * FROM filings
            QUALIFY row_number() OVER (PARTITION BY series_id ORDER BY report_date DESC NULLS LAST,
                                       filing_date DESC NULLS LAST, ACCESSION_NUMBER DESC) = 1
        ),
        ids AS (      -- a holding can have several identifier rows; keep one ISIN and one ticker
            SELECT HOLDING_ID, max(upper(trim(IDENTIFIER_ISIN))) AS isin_raw, max(upper(trim(IDENTIFIER_TICKER))) AS ticker
            FROM identifiers GROUP BY HOLDING_ID
        )
        SELECT l.series_id, l.series_name, l.report_date, h.HOLDING_ID AS holding_id,
               trim(h.ISSUER_NAME) AS issuer_name, trim(h.ISSUER_TITLE) AS issuer_title,
               upper(trim(h.ISSUER_LEI)) AS issuer_lei, upper(trim(h.ISSUER_CUSIP)) AS cusip_raw, ids.isin_raw, ids.ticker,
               h.ASSET_CAT AS asset_cat, h.ISSUER_TYPE AS issuer_type, h.INVESTMENT_COUNTRY AS country, h.CURRENCY_CODE AS currency,
               -- CURRENCY_VALUE is the value in US dollars (EXCHANGE_RATE is only the rate the fund used). Some filers type
               -- the local-currency amount by mistake, so when the value contradicts the holding's own share of the fund's
               -- net assets by more than ten times, it is rebuilt from that share.
               try_cast(h.CURRENCY_VALUE AS DOUBLE) AS value_reported,
               try_cast(h.PERCENTAGE AS DOUBLE) AS pct_of_net_assets,
               CASE WHEN try_cast(h.PERCENTAGE AS DOUBLE) > 0 AND l.net_assets > 0 AND try_cast(h.CURRENCY_VALUE AS DOUBLE) > 0
                     AND (try_cast(h.CURRENCY_VALUE AS DOUBLE) / (try_cast(h.PERCENTAGE AS DOUBLE) / 100) > 10 * l.net_assets
                          OR try_cast(h.CURRENCY_VALUE AS DOUBLE) / (try_cast(h.PERCENTAGE AS DOUBLE) / 100) < l.net_assets / 10)
                    THEN try_cast(h.PERCENTAGE AS DOUBLE) / 100 * l.net_assets
                    ELSE try_cast(h.CURRENCY_VALUE AS DOUBLE) END AS value_usd
        FROM fund_reported_holding h
        JOIN latest l USING (ACCESSION_NUMBER)
        LEFT JOIN ids USING (HOLDING_ID)
        WHERE h.ASSET_CAT IN {config.ASSET_CATS}
    """).df()


def clean_identifiers(data: pd.DataFrame) -> pd.DataFrame:
    """Keep holdings with a usable CUSIP or ISIN and give each one security id."""
    data = data.copy()
    data["isin"] = data["isin_raw"].where(data["isin_raw"].str.len().eq(12) & data["isin_raw"].str.match(r"^[A-Z]{2}[A-Z0-9]{10}$", na=False))
    placeholder = data["cusip_raw"].str.fullmatch(r"0{9}|N/A|NONE|9{9}", na=False)          # filler some funds type in
    data["cusip"] = data["cusip_raw"].where(data["cusip_raw"].str.len().eq(9) & ~placeholder)
    data["cusip"] = data["cusip"].fillna(data["isin"].map(checks.cusip_from_isin))           # a US ISIN carries its CUSIP
    data = data[(data["isin"].notna() | data["cusip"].notna()) & (data["value_usd"] > 0)]
    # One security = one ISIN; a CUSIP-only holding joins the ISIN that contains its CUSIP, if one exists
    isin_by_cusip = data.dropna(subset=["isin"]).assign(c=lambda d: d["isin"].map(checks.cusip_from_isin)).dropna(subset=["c"])
    isin_by_cusip = isin_by_cusip.groupby("c")["isin"].agg(lambda s: s.mode().iat[0])
    data["security_id"] = data["isin"].fillna(data["cusip"].map(isin_by_cusip)).fillna(data["cusip"])
    return data


def _mode(s: pd.Series):
    s = s.dropna()
    s = s[s.astype(str).str.len() > 0]
    return s.mode().iat[0] if len(s) else None


def securities(data: pd.DataFrame) -> pd.DataFrame:
    """One row per security with the values most funds reported for it."""
    leis = data["issuer_lei"].where(data["issuer_lei"].str.match(r"^[A-Z0-9]{20}$", na=False))
    data = data.assign(lei_clean=leis)
    g = data.groupby("security_id")
    out = pd.DataFrame({
        "isin": g["isin"].agg(_mode), "cusip": g["cusip"].agg(_mode), "ticker": g["ticker"].agg(_mode),
        "issuer_name": g["issuer_name"].agg(_mode), "issuer_title": g["issuer_title"].agg(_mode),
        "reported_lei": g["lei_clean"].agg(_mode), "n_reported_leis": g["lei_clean"].nunique(),
        "asset_cat": g["asset_cat"].agg(_mode), "issuer_type": g["issuer_type"].agg(_mode),
        "country": g["country"].agg(_mode), "currency": g["currency"].agg(_mode),
        "n_holdings": g.size(), "n_funds": g["series_id"].nunique(), "value_usd": g["value_usd"].sum(),
    }).reset_index()
    out["isin_check_ok"] = out["isin"].map(lambda x: checks.isin_valid(x) if isinstance(x, str) else None)
    out["cusip_check_ok"] = out["cusip"].map(lambda x: checks.cusip_valid(x) if isinstance(x, str) else None)
    out["reported_lei_check_ok"] = out["reported_lei"].map(lambda x: checks.lei_valid(x) if isinstance(x, str) else None)
    return out.sort_values("value_usd", ascending=False, ignore_index=True)


def universe(secs: pd.DataFrame) -> pd.DataFrame:
    """The locked universe: the 5,000 largest by value plus a random 1,000 of the rest (seed 42)."""
    secs = secs.copy()
    secs["value_rank"] = range(1, len(secs) + 1)
    top = secs.head(config.TOP_N).assign(group="top")
    rest = secs.iloc[config.TOP_N:].sort_values("security_id")          # sort first so the sample doesn't depend on row order
    tail = rest.sample(n=min(config.TAIL_N, len(rest)), random_state=config.SEED).assign(group="random")
    return pd.concat([top, tail], ignore_index=True)


def run(quarter: str | None = None) -> dict:
    quarter = quarter or latest_quarter()
    folder = download(quarter)
    data = clean_identifiers(holdings(folder))
    secs = securities(data)
    uni = universe(secs)
    config.RAW.mkdir(parents=True, exist_ok=True)
    uni.to_parquet(config.RAW / "universe.parquet", index=False)
    meta = {
        "quarter": quarter, "report_dates": [str(data["report_date"].min()), str(data["report_date"].max())],
        "funds": int(data["series_id"].nunique()), "holdings_in_scope": int(len(data)),
        "securities": int(len(secs)), "value_usd_in_scope": float(secs["value_usd"].sum()),
        "universe": int(len(uni)), "top_value_share": float(uni.loc[uni["group"] == "top", "value_usd"].sum() / secs["value_usd"].sum()),
    }
    (config.RAW / "nport_meta.json").write_text(json.dumps(meta, indent=2))
    return meta
