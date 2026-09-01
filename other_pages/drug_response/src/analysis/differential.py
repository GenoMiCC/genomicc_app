from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.stats import ttest_rel
from statsmodels.stats.multitest import multipletests


def paired_differential(
    long: pd.DataFrame,
    metadata: pd.DataFrame,
    treatment: str,
    log_transform: bool = True,
) -> pd.DataFrame:
    x = long.pivot(index="sample_id", columns="feature_id", values="value").fillna(0)
    m = metadata.set_index("sample_id")
    treat = m[m.treatment_id == treatment]
    control = m[m.treatment_id == "DMSO"]
    pairs = (
        treat[["pair_id"]]
        .reset_index()
        .merge(control[["pair_id"]].reset_index(), on="pair_id", suffixes=("_t", "_c"))
    )
    a = x.loc[pairs.sample_id_t].set_axis(pairs.pair_id)
    b = x.loc[pairs.sample_id_c].set_axis(pairs.pair_id)
    if log_transform:
        a = np.log2(a + 1)
        b = np.log2(b + 1)
    effect = (a - b).mean()
    _, p = ttest_rel(a, b, axis=0, nan_policy="omit")
    out = pd.DataFrame(
        {"feature_id": x.columns, "effect_size": effect.values, "p_value": p}
    )
    out["fdr"] = multipletests(np.nan_to_num(out.p_value, nan=1), method="fdr_bh")[1]
    return out.sort_values("fdr")


def all_drug_differential(long: pd.DataFrame, metadata: pd.DataFrame) -> pd.DataFrame:
    """Reusable tidy differential result for all treatment/control contrasts."""
    results = []
    for drug in sorted(
        metadata.loc[metadata.treatment_id != "DMSO", "treatment_id"].unique()
    ):
        r = paired_differential(long, metadata, drug)
        r.insert(0, "drug", drug)
        r["log2_fold_change"] = r.effect_size
        r["significant"] = r.fdr < 0.05
        results.append(r)
    return pd.concat(results, ignore_index=True) if results else pd.DataFrame()


# Relative abundance is compositional. A production implementation should use a
# validated method such as ANCOM-BC2 instead of ordinary feature-wise t-tests.
def demo_taxonomic_results(taxa: pd.DataFrame, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    out = taxa[["feature_id", "genus"]].copy()
    out["effect_size"] = rng.normal(0, 1, len(out))
    out["p_value"] = rng.uniform(0, 1, len(out))
    out.loc[:4, "p_value"] *= 0.005
    out["fdr"] = multipletests(out.p_value, method="fdr_bh")[1]
    return out.sort_values("fdr")
