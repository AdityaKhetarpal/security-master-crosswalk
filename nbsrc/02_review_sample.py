# %% [markdown]
# # 02 · Draw the hand-check sample
# The plan locks a random sample of **200 automatically resolved securities** (seed 42). Each is checked by reading
# what the fund reported (issuer and title) next to what OpenFIGI returned (name and type). The labels go into
# `data/review/hand_check.csv`, which is published so anyone can re-check them.

# %% [markdown]
# ### Load the resolved securities
# `security_master` is the dbt table of securities that passed all five rules.

# %%
from pathlib import Path
import duckdb
import pandas as pd

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
data = pd.read_parquet(ROOT / "data" / "outputs" / "security_master.parquet")   # written by the publish step
print(len(data), "resolved securities")

# %% [markdown]
# ### Draw 200 at random
# Sorting by security id first makes the draw the same on every machine.

# %%
sample = data.sort_values("security_id").sample(n=min(200, len(data)), random_state=42)
cols = ["security_id", "universe_group", "asset_cat", "nport_issuer_name", "nport_title", "figi", "figi_name",
        "security_type2", "figi_ticker", "issuer_legal_name", "name_similarity"]
sample = sample[cols].reset_index(drop=True)
sample.head()

# %% [markdown]
# ### Keep any labels already written
# If the file exists, earlier labels are kept, so re-running the pipeline never erases the hand check.

# %%
path = ROOT / "data" / "review" / "hand_check.csv"
path.parent.mkdir(parents=True, exist_ok=True)
if path.exists():
    old = pd.read_csv(path, dtype=str)[["security_id", "correct", "note"]]
    sample = sample.merge(old, on="security_id", how="left")
else:
    sample["correct"], sample["note"] = None, None
sample.to_csv(path, index=False)
print("labelled so far:", sample["correct"].notna().sum(), "of", len(sample))
