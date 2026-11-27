# %% [markdown]
# # 01 · The universe: which securities do US funds hold?
# The pipeline (`python -m crosswalk.pipeline extract`) read one quarter of SEC Form N-PORT filings and kept each fund's
# latest portfolio. This notebook looks at what came out, before any matching.

# %% [markdown]
# ### Load the universe
# One row per security: its ISIN or CUSIP, the issuer name most funds reported, how many funds hold it and the total value.

# %%
from pathlib import Path
import json
import pandas as pd

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()   # works from the repo or notebooks/
data = pd.read_parquet(ROOT / "data" / "raw" / "universe.parquet")          # written by crosswalk/nport.py
meta = json.loads((ROOT / "data" / "raw" / "nport_meta.json").read_text())  # quarter and totals for the whole quarter
print(meta["quarter"], "|", f"{meta['funds']:,} funds", "|", f"{meta['holdings_in_scope']:,} holdings in scope")
print(f"{meta['securities']:,} unique securities worth ${meta['value_usd_in_scope'] / 1e12:,.2f} trillion")
data.head()

# %% [markdown]
# ### How the universe was chosen
# The locked plan takes the 5,000 largest securities by value plus a random 1,000 of the rest. The random group stops the
# results from describing only the biggest, best-documented names.

# %%
data.groupby("group").agg(securities=("security_id", "size"),          # rows per group
                          value_usd_bn=("value_usd", lambda s: round(s.sum() / 1e9)),
                          median_funds=("n_funds", "median"))

# %% [markdown]
# ### Share of all in-scope value the top 5,000 cover

# %%
print(f"top 5,000 cover {meta['top_value_share']:.1%} of the value of all in-scope holdings")

# %% [markdown]
# ### Equity or debt
# N-PORT codes: EC is common stock, EP is preferred stock, DBT is debt (bonds and notes).

# %%
pd.crosstab(data["asset_cat"], data["group"], margins=True)

# %% [markdown]
# ### Which identifiers did funds report?
# An ISIN is the international code. A CUSIP is the US and Canadian code; it sits inside a US ISIN.
# A wrong check digit means the fund typed the code wrong.

# %%
summary = pd.DataFrame({
    "has ISIN": [data["isin"].notna().mean()],
    "has CUSIP": [data["cusip"].notna().mean()],
    "ISIN check digit fails": [(data["isin_check_ok"] == False).mean()],     # noqa: E712 (None means "no ISIN")
    "CUSIP check digit fails": [(data["cusip_check_ok"] == False).mean()],   # noqa: E712
    "issuer LEI reported": [data["reported_lei"].notna().mean()],
    "funds disagree on the LEI": [(data["n_reported_leis"] > 1).mean()],
}).T.rename(columns={0: "share of universe"})
summary.style.format("{:.1%}")

# %% [markdown]
# ### The ten largest securities

# %%
data.nsmallest(10, "value_rank")[["value_rank", "security_id", "issuer_name", "issuer_title", "asset_cat", "n_funds", "value_usd"]]
