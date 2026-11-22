from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from statsmodels.stats.multitest import multipletests


def feature_associations(
    a: pd.DataFrame, b: pd.DataFrame, max_features: int = 25
) -> pd.DataFrame:
    xa = a.pivot(index="sample_id", columns="feature_id", values="value").fillna(0)
    xb = b.pivot(index="sample_id", columns="feature_id", values="value").fillna(0)
    ids = xa.index.intersection(xb.index)
    xa = xa.loc[ids]
    xb = xb.loc[ids]
    fa = xa.var().nlargest(max_features).index
    fb = xb.var().nlargest(max_features).index
    rows = []
    for i in fa:
        for j in fb:
            r, p = spearmanr(xa[i], xb[j])
            rows.append((i, j, r, p))
    out = pd.DataFrame(
        rows, columns=["feature_a", "feature_b", "correlation", "p_value"]
    )
    out["fdr"] = multipletests(np.nan_to_num(out.p_value, nan=1), method="fdr_bh")[1]
    return out.sort_values("fdr")
