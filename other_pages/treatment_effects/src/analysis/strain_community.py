from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.spatial.distance import braycurtis, cosine
from scipy.stats import pearsonr, spearmanr
from statsmodels.stats.multitest import multipletests


def community_response(
    micro: pd.DataFrame, metadata: pd.DataFrame, drug: str
) -> pd.DataFrame:
    x = micro.pivot(index="sample_id", columns="feature_id", values="value").fillna(0)
    m = metadata.set_index("sample_id")
    t = m[m.treatment_id == drug][["pair_id"]].reset_index()
    c = m[m.treatment_id == "DMSO"][["pair_id"]].reset_index()
    pairs = t.merge(c, on="pair_id", suffixes=("_t", "_c"))
    return pd.DataFrame(
        {
            "taxon_id": x.columns,
            "delta_abundance": (
                x.loc[pairs.sample_id_t].mean() - x.loc[pairs.sample_id_c].mean()
            ).values,
        }
    )


def strain_correlations(
    micro: pd.DataFrame,
    metadata: pd.DataFrame,
    strain: pd.DataFrame,
    method: str = "Spearman",
) -> pd.DataFrame:
    rows = []
    for drug, g in strain.groupby("drug_id"):
        z = g.merge(community_response(micro, metadata, drug), on="taxon_id")
        fun = spearmanr if method == "Spearman" else pearsonr
        r, p = fun(z.growth_inhibition, z.delta_abundance)
        rows.append((drug, r, p))
    out = pd.DataFrame(rows, columns=["drug_id", "correlation", "p_value"])
    out["fdr"] = multipletests(out.p_value, method="fdr_bh")[1]
    return out.sort_values("fdr")


def prediction_agreement(
    micro: pd.DataFrame, metadata: pd.DataFrame, strain: pd.DataFrame
) -> pd.DataFrame:
    baseline = (
        micro[
            micro.sample_id.isin(
                metadata.loc[metadata.treatment_id == "DMSO", "sample_id"]
            )
        ]
        .groupby("feature_id")
        .value.mean()
    )
    rows = []
    for drug, g in strain.groupby("drug_id"):
        observed = (
            community_response(micro, metadata, drug)
            .set_index("taxon_id")
            .delta_abundance
        )
        inhibition = g.set_index("taxon_id").growth_inhibition.reindex(baseline.index)
        predicted = -baseline * inhibition
        rows.append(
            (
                drug,
                spearmanr(predicted, observed).statistic,
                1 - cosine(predicted, observed),
                braycurtis(predicted - predicted.min(), observed - observed.min()),
            )
        )
    return pd.DataFrame(
        rows,
        columns=["drug_id", "spearman", "cosine_similarity", "bray_curtis_distance"],
    ).sort_values("spearman", ascending=False)
