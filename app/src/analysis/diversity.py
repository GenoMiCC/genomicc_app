from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.stats import ttest_rel, wilcoxon
from statsmodels.stats.multitest import multipletests


def alpha_diversity(abundance: pd.DataFrame) -> pd.DataFrame:
    x = abundance.pivot(index="sample_id", columns="feature_id", values="value").fillna(
        0
    )
    p = x.div(x.sum(axis=1).replace(0, np.nan), axis=0).fillna(0)
    return pd.DataFrame(
        {
            "sample_id": x.index,
            "Shannon": -(p * np.log(p.where(p > 0))).sum(axis=1).values,
            "Simpson": (1 - (p**2).sum(axis=1)).values,
            "Observed taxa": (x > 0).sum(axis=1).values,
        }
    )


def paired_tests(
    values: pd.DataFrame, metric: str, method: str = "Wilcoxon"
) -> pd.DataFrame:
    rows = []
    for treatment, group in values[values.treatment_id != "DMSO"].groupby(
        "treatment_id"
    ):
        t = group[["pair_id", metric]].merge(
            values[values.treatment_id == "DMSO"][["pair_id", metric]],
            on="pair_id",
            suffixes=("_t", "_c"),
        )
        if len(t) < 2:
            continue
        stat, p = (
            ttest_rel(t[f"{metric}_t"], t[f"{metric}_c"])
            if method == "Paired t-test"
            else wilcoxon(t[f"{metric}_t"], t[f"{metric}_c"])
        )
        delta = t[f"{metric}_t"] - t[f"{metric}_c"]
        rows.append((treatment, delta.mean(), float(p), len(t)))
    out = pd.DataFrame(
        rows, columns=["treatment_id", "effect_size", "p_value", "n_pairs"]
    )
    if len(out):
        out["fdr"] = multipletests(out.p_value, method="fdr_bh")[1]
    return out.sort_values("fdr") if len(out) else out
