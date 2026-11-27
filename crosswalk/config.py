"""Paths and fixed settings. The numbers here are the ones locked in input/ideas/smc-plan.md."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = Path(os.environ.get("SMC_RAW_DIR", DATA / "raw"))      # tests point this at a fixture folder
CACHE = Path(os.environ.get("SMC_CACHE_DIR", DATA / "cache"))  # downloads and API responses (not committed)
WAREHOUSE = Path(os.environ.get("SMC_WAREHOUSE", DATA / "warehouse.duckdb"))
DBT_DIR = ROOT / "dbt"

TOP_N = 5_000          # largest securities by total reported value
TAIL_N = 1_000         # random sample from the rest
SEED = 42
ASSET_CATS = ("EC", "EP", "DBT")   # N-PORT asset categories: common equity, preferred equity, debt

# The SEC asks every automated client to name itself and give a contact address, and to stay under 10 requests a second.
SEC_HEADERS = {"User-Agent": "Aditya Khetarpal 80028073+AdityaKhetarpal@users.noreply.github.com"}
NPORT_PAGE = "https://www.sec.gov/data-research/sec-markets-data/form-n-port-data-sets"
NPORT_ZIP = "https://www.sec.gov/files/dera/data/form-n-port-data-sets/{quarter}_nport.zip"

OPENFIGI_URL = "https://api.openfigi.com/v3/mapping"
OPENFIGI_KEY = os.environ.get("OPENFIGI_API_KEY", "")   # optional; read from a GitHub secret, never written anywhere
GLEIF_API = "https://api.gleif.org/api/v1"
GLEIF_ISIN_LEI_LIST = "https://mapping.gleif.org/api/v2/isin-lei"
EDGAR_TICKERS = "https://www.sec.gov/files/company_tickers_exchange.json"
