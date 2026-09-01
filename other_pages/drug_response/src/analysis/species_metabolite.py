from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from statsmodels.stats.multitest import multipletests


def species_metabolite_associations(
    micro: pd.DataFrame,
    metabolomics: pd.DataFrame,
    metadata: pd.DataFrame,
    taxonomy: pd.DataFrame,
    drug: str,
    metabolite: str,
) -> pd.DataFrame:
    ids = metadata.loc[metadata.treatment_id == drug, "sample_id"]
    a = micro[micro.sample_id.isin(ids)].pivot(
        index="sample_id", columns="feature_id", values="value"
    )
    b = (
        metabolomics[
            (metabolomics.sample_id.isin(ids)) & (metabolomics.feature_id == metabolite)
        ]
        .set_index("sample_id")
        .value
    )
    common = a.index.intersection(b.index)
    rows = []
    for species in a.columns:
        r, p = (
            spearmanr(a.loc[common, species], b.loc[common])
            if len(common) >= 3
            else (np.nan, np.nan)
        )
        rows.append(
            (
                drug,
                metabolite,
                species,
                r,
                p,
                len(common),
                metadata[metadata.sample_id.isin(common)].donor_id.nunique(),
            )
        )
    out = pd.DataFrame(
        rows,
        columns=[
            "drug",
            "candidate_metabolite",
            "species_id",
            "rho",
            "p_value",
            "n_samples",
            "n_donors",
        ],
    )
    out["fdr"] = multipletests(np.nan_to_num(out.p_value, nan=1), method="fdr_bh")[1]
    return out.merge(
        taxonomy[["feature_id", "species"]],
        left_on="species_id",
        right_on="feature_id",
        how="left",
    ).drop(columns="feature_id")
