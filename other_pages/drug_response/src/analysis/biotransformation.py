"""Candidate drug-associated metabolite analyses; associations are not causal evidence."""

from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr
from statsmodels.stats.multitest import multipletests


def candidate_correlations(
    metabolomics: pd.DataFrame,
    metadata: pd.DataFrame,
    annotations: pd.DataFrame,
    drug: str,
    method: str = "Spearman",
) -> pd.DataFrame:
    ids = metadata.loc[metadata.treatment_id == drug, "sample_id"]
    x = metabolomics[metabolomics.sample_id.isin(ids)].pivot(
        index="sample_id", columns="feature_id", values="value"
    )
    ann = annotations[annotations.parent_drug_id == drug]
    parents = ann[ann.feature_role == "parent_drug"].feature_id.tolist()
    candidates = ann[
        ann.feature_role == "candidate_drug_metabolite"
    ].feature_id.tolist()
    if not parents or not candidates:
        return pd.DataFrame(
            columns=[
                "drug",
                "candidate_metabolite",
                "rho",
                "p_value",
                "fdr",
                "n_samples",
                "method",
            ]
        )
    fun = spearmanr if method == "Spearman" else pearsonr
    rows = []
    for feature in candidates:
        z = x[[parents[0], feature]].dropna()
        stat, p = fun(z.iloc[:, 0], z.iloc[:, 1]) if len(z) >= 3 else (np.nan, np.nan)
        rows.append((drug, feature, stat, p, len(z), method))
    out = pd.DataFrame(
        rows,
        columns=[
            "drug",
            "candidate_metabolite",
            "rho",
            "p_value",
            "n_samples",
            "method",
        ],
    )
    out["fdr"] = multipletests(np.nan_to_num(out.p_value, nan=1), method="fdr_bh")[1]
    return out
