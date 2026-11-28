# %% [markdown]
# # 03 · Answer the three locked questions
# Each question and its decision rule were written down on 27 Nov 2026, before any data was downloaded
# (`input/ideas/smc-plan.md`). Ranges are 90% Wilson intervals.

# %% [markdown]
# ### Load the crosswalk
# One row per universe security with its status (resolved or review) and the first rule it failed.

# %%
from pathlib import Path
import json
import math
import pandas as pd

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
data = pd.read_parquet(ROOT / "data" / "outputs" / "crosswalk.parquet")
meta = json.loads((ROOT / "data" / "raw" / "nport_meta.json").read_text())
print(len(data), "securities,", meta["quarter"])

# %% [markdown]
# ### The Wilson interval
# A range for a proportion that stays sensible near 0% and 100%, where the simple ± formula breaks down.
# z = 1.645 gives a 90% range.

# %%
def wilson(k: int, n: int, z: float = 1.645) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (centre - half, centre + half)


def verdict(low: float, high: float, target: float) -> str:
    """Met if the whole range is at or above the target, not met if all of it is below, otherwise inconclusive."""
    return "met" if low >= target else "not met" if high < target else "inconclusive"

# %% [markdown]
# ### Q1: does at least 85% of the universe resolve automatically?

# %%
k, n = int((data["status"] == "resolved").sum()), len(data)
q1_low, q1_high = wilson(k, n)
q1 = {"resolved": k, "of": n, "share": k / n, "low": q1_low, "high": q1_high, "target": 0.85,
      "verdict": verdict(q1_low, q1_high, 0.85)}
by_group = data.groupby("universe_group")["status"].apply(lambda s: (s == "resolved").mean())
print(q1, "\n", by_group.round(3).to_dict())

# %% [markdown]
# ### Why the rest need a person
# The first rule each security failed, in the plan's order.

# %%
reasons = data[data["status"] == "review"].groupby(["review_reason", "universe_group"]).size().unstack(fill_value=0)
reasons["all"] = reasons.sum(axis=1)
reasons.sort_values("all", ascending=False)

# %% [markdown]
# ### Q2: are at least 98% of automatic matches correct?
# Read the hand-check labels. The verdict needs all 200 labelled; until then it is "pending".

# %%
labels = pd.read_csv(ROOT / "data" / "review" / "hand_check.csv", dtype=str)
done = labels["correct"].isin(["yes", "no"])
k2, n2 = int((labels["correct"] == "yes").sum()), int(done.sum())
q2_low, q2_high = wilson(k2, n2)
q2 = {"correct": k2, "checked": n2, "share": k2 / n2 if n2 else None, "low": q2_low, "high": q2_high, "target": 0.98,
      "verdict": ("met" if (q2_low >= 0.95 and k2 / n2 >= 0.98) else "not met") if n2 == len(labels) and n2 > 0 else "pending"}
print(q2)
labels[labels["correct"] == "no"][["security_id", "nport_issuer_name", "nport_title", "figi_name", "note"]]

# %% [markdown]
# ### Q3: when N-PORT and GLEIF both name the issuer, do they agree at least 95% of the time?
# `leis_agree` is empty when either side is missing, so those securities don't count here.

# %%
both = data[data["leis_agree"].notna()]
k3, n3 = int(both["leis_agree"].astype(bool).sum()), len(both)
q3_low, q3_high = wilson(k3, n3)
q3 = {"agree": k3, "of": n3, "share": k3 / n3 if n3 else None, "low": q3_low, "high": q3_high, "target": 0.95,
      "verdict": verdict(q3_low, q3_high, 0.95)}
print(q3)

# %% [markdown]
# ### Examples where the two LEI sources disagree
# Often a parent company against its subsidiary that actually issued the bond. These go to the review queue.

# %%
both[~both["leis_agree"].astype(bool)][["security_id", "nport_issuer_name", "reported_lei", "mapped_lei", "issuer_legal_name"]].head(10)

# %% [markdown]
# ### Business numbers for this run

# %%
review_per_1000 = 1000 * (data["status"] == "review").mean()
value_share = data.loc[data["status"] == "resolved", "value_usd"].sum() / data["value_usd"].sum()
conflicts = pd.read_parquet(ROOT / "data" / "outputs" / "conflicts.parquet")
business = {"review_per_1000": review_per_1000, "value_share_resolved": value_share,
            "conflicts": conflicts.groupby("conflict")["security_id"].nunique().sort_values(ascending=False).to_dict(),
            "resolved_by_group": by_group.to_dict()}
business

# %% [markdown]
# ### Save the answers for the README and the website

# %%
results = {"locked_on": "2026-11-27", "quarter": meta["quarter"], "q1": q1, "q2": q2, "q3": q3, "business": business,
           "reasons": reasons["all"].to_dict()}
text = json.dumps(results, indent=1, default=float)
(ROOT / "data" / "results.json").write_text(text)
(ROOT / "web" / "public" / "data").mkdir(parents=True, exist_ok=True)
(ROOT / "web" / "public" / "data" / "results.json").write_text(text)
print(text[:800])

# %% [markdown]
# ## Exploratory: what the name rule sends to review
# **Not part of the locked test.** After seeing the results, 50 securities sent to review only by rule 5 (names
# disagree) were drawn at random (seed 7) and checked by hand, the same way as the locked sample. This shows whether the
# name rule is catching wrong matches or mostly blocking right ones.

# %% [markdown]
# ### Read the exploratory labels

# %%
nm = pd.read_csv(ROOT / "data" / "review" / "name_mismatch_check.csv", dtype=str)
nm_counts = nm["correct"].value_counts().to_dict()          # yes / no / unclear
nm_low, nm_high = wilson(nm_counts.get("yes", 0), len(nm))
print(nm_counts, f"right security anyway: {nm_counts.get('yes', 0) / len(nm):.0%} ({nm_low:.0%} to {nm_high:.0%})")
nm[nm["correct"] != "yes"][["security_id", "nport_issuer_name", "figi_name", "correct", "note"]]

# %% [markdown]
# ### Which kinds of security fail the name rule
# Government and municipal bonds carry Bloomberg's abbreviated issuer names ("US TREASURY N/B", "CA HSG FIN AGY-T").

# %%
names = data[data["review_reason"] == "name_mismatch"]
by_type = names["security_type2"].value_counts().head(8)
by_type

# %% [markdown]
# ### What if a confirmed issuer LEI could stand in for the name?
# A what-if, not a result: if rule 5 also passed whenever both LEI sources name the same issuer, how many would resolve?

# %%
alt = (data["status"] == "resolved") | ((data["review_reason"] == "name_mismatch") & (data["leis_agree"] == True))  # noqa: E712
print(f"resolved under the what-if rule: {alt.mean():.1%} (locked rule: {q1['share']:.1%})")

# %% [markdown]
# ### Save the exploratory numbers next to the locked ones

# %%
results["exploratory"] = {"name_mismatch_check": {"checked": len(nm), **nm_counts, "low_yes": nm_low, "high_yes": nm_high},
                          "name_mismatch_by_type": by_type.to_dict(), "resolved_if_lei_confirms_issuer": float(alt.mean())}
text = json.dumps(results, indent=1, default=float)
(ROOT / "data" / "results.json").write_text(text)
(ROOT / "web" / "public" / "data" / "results.json").write_text(text)
print(json.dumps(results["exploratory"], indent=1, default=float))
