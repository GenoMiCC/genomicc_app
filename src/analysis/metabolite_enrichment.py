import pandas as pd
from scipy.stats import hypergeom
from statsmodels.stats.multitest import multipletests


def over_representation(
    results: pd.DataFrame,
    annotations: pd.DataFrame,
    category: str = "hmdb_superclass",
    fdr_cutoff: float = 0.05,
) -> pd.DataFrame:
    merged = results.merge(annotations, on="feature_id")
    significant = merged.fdr < fdr_cutoff
    rows = []
    for name, g in merged.groupby(category):
        k = int(significant.loc[g.index].sum())
        K = len(g)
        n = int(significant.sum())
        N = len(merged)
        p = hypergeom.sf(k - 1, N, K, n) if n else 1.0
        rows.append((name, k, K, k / max(K, 1), p))
    out = pd.DataFrame(
        rows,
        columns=[
            "category",
            "significant",
            "category_size",
            "enrichment_score",
            "p_value",
        ],
    )
    out["fdr"] = multipletests(out.p_value, method="fdr_bh")[1]
    return out.sort_values("fdr")


def directional_enrichment(
    results: pd.DataFrame,
    annotations: pd.DataFrame,
    category: str = "hmdb_subclass",
    fdr_cutoff: float = 0.1,
) -> pd.DataFrame:
    frames = []
    for drug, g in results.groupby("drug"):
        for direction, subset in (
            ("increased", g.assign(fdr=g.fdr.where(g.effect_size > 0, 1.0))),
            ("decreased", g.assign(fdr=g.fdr.where(g.effect_size < 0, 1.0))),
        ):
            x = over_representation(subset, annotations, category, fdr_cutoff).rename(
                columns={
                    "significant": "n_significant",
                    "category_size": "n_background",
                }
            )
            x.insert(0, "drug", drug)
            x["category_level"] = category
            x["direction"] = direction
            frames.append(x)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
