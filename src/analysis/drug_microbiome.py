"""Matched drug-pair and drug-to-control microbiome response analyses."""

from __future__ import annotations
import itertools
import numpy as np
import pandas as pd
from scipy.spatial.distance import braycurtis
from scipy.stats import mannwhitneyu, spearmanr
from src.analysis.diversity import alpha_diversity

MATCH_KEYS = ["donor_id", "experiment_id", "time_point", "concentration"]


def matched_drug_pair_distances(
    micro: pd.DataFrame,
    metadata: pd.DataFrame,
    tanimoto: pd.DataFrame,
    threshold: float = 0.75,
) -> pd.DataFrame:
    """Compare drug profiles only within exactly matched experimental strata."""
    x = micro.pivot(index="sample_id", columns="feature_id", values="value").fillna(0)
    m = metadata.query("treatment_id != 'DMSO'")
    rows = []
    for keys, g in m.groupby(MATCH_KEYS, dropna=False):
        profiles = {
            r.treatment_id: x.loc[r.sample_id]
            for r in g.itertuples()
            if r.sample_id in x.index
        }
        for a, b in itertools.combinations(sorted(profiles), 2):
            t = float(tanimoto.loc[a, b])
            rows.append(
                (
                    *keys,
                    a,
                    b,
                    float(braycurtis(profiles[a], profiles[b])),
                    t,
                    (
                        "Structurally similar"
                        if t > threshold
                        else "Structurally distinct"
                    ),
                )
            )
    return pd.DataFrame(
        rows,
        columns=[
            *MATCH_KEYS,
            "drug_1",
            "drug_2",
            "bray_curtis",
            "tanimoto_similarity",
            "structural_group",
        ],
    )


def summarize_drug_pairs(rows: pd.DataFrame) -> pd.DataFrame:
    if rows.empty:
        return pd.DataFrame(
            columns=[
                "drug_1",
                "drug_2",
                "mean_bray_curtis",
                "sd_bray_curtis",
                "n_donors",
                "tanimoto_similarity",
                "structural_group",
            ]
        )
    return rows.groupby(
        ["drug_1", "drug_2", "tanimoto_similarity", "structural_group"], as_index=False
    ).agg(
        mean_bray_curtis=("bray_curtis", "mean"),
        sd_bray_curtis=("bray_curtis", "std"),
        n_donors=("donor_id", "nunique"),
    )


def structural_group_test(summary: pd.DataFrame) -> dict[str, float | int]:
    a = summary.loc[
        summary.structural_group == "Structurally similar", "mean_bray_curtis"
    ]
    b = summary.loc[
        summary.structural_group == "Structurally distinct", "mean_bray_curtis"
    ]
    if min(len(a), len(b)) < 2:
        return {
            "statistic": np.nan,
            "p_value": np.nan,
            "n_similar": len(a),
            "n_distinct": len(b),
        }
    z = mannwhitneyu(a, b, alternative="two-sided")
    return {
        "statistic": float(z.statistic),
        "p_value": float(z.pvalue),
        "n_similar": len(a),
        "n_distinct": len(b),
    }


def continuous_association(summary: pd.DataFrame) -> dict[str, float | int]:
    if len(summary) < 3:
        return {"rho": np.nan, "p_value": np.nan, "n_pairs": len(summary)}
    z = spearmanr(summary.tanimoto_similarity, summary.mean_bray_curtis)
    return {
        "rho": float(z.statistic),
        "p_value": float(z.pvalue),
        "n_pairs": len(summary),
    }


def drug_control_responses(micro: pd.DataFrame, metadata: pd.DataFrame) -> pd.DataFrame:
    x = micro.pivot(index="sample_id", columns="feature_id", values="value").fillna(0)
    alpha = alpha_diversity(micro).set_index("sample_id")
    treated = metadata.query("treatment_id != 'DMSO'")
    controls = metadata.query("treatment_id == 'DMSO'")
    pairs = treated.merge(
        controls, on="pair_id", suffixes=("_drug", "_control"), validate="one_to_one"
    )
    rows = []
    for r in pairs.itertuples():
        if r.sample_id_drug not in x.index or r.sample_id_control not in x.index:
            continue
        sd = float(alpha.loc[r.sample_id_drug, "Shannon"])
        sc = float(alpha.loc[r.sample_id_control, "Shannon"])
        rows.append(
            (
                r.treatment_id_drug,
                r.donor_id_drug,
                r.pair_id,
                sd,
                sc,
                sd - sc,
                float(braycurtis(x.loc[r.sample_id_drug], x.loc[r.sample_id_control])),
            )
        )
    return pd.DataFrame(
        rows,
        columns=[
            "drug",
            "donor",
            "pair_id",
            "shannon_drug",
            "shannon_control",
            "delta_shannon",
            "bray_curtis_to_control",
        ],
    )
