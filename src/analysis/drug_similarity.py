from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.spatial.distance import braycurtis
from scipy.stats import pearsonr, spearmanr


def synthetic_fingerprints(
    drug_ids: list[str], bits: int = 128, seed: int = 42
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    return pd.DataFrame(rng.binomial(1, 0.18, (len(drug_ids), bits)), index=drug_ids)


def tanimoto_matrix(fp: pd.DataFrame) -> pd.DataFrame:
    a = fp.values
    intersection = a @ a.T
    union = a.sum(1)[:, None] + a.sum(1)[None, :] - intersection
    return pd.DataFrame(
        np.divide(intersection, union, out=np.eye(len(a)), where=union != 0),
        index=fp.index,
        columns=fp.index,
    )


def response_similarity(
    vectors: pd.DataFrame, metric: str = "Spearman"
) -> pd.DataFrame:
    labels = vectors.index
    out = np.eye(len(labels))
    for i in range(len(labels)):
        for j in range(i):
            if metric == "Spearman":
                v = spearmanr(vectors.iloc[i], vectors.iloc[j]).statistic
            elif metric == "Pearson":
                v = pearsonr(vectors.iloc[i], vectors.iloc[j]).statistic
            elif metric == "Cosine":
                v = float(
                    np.dot(vectors.iloc[i], vectors.iloc[j])
                    / (
                        np.linalg.norm(vectors.iloc[i])
                        * np.linalg.norm(vectors.iloc[j])
                    )
                )
            else:
                v = 1 - braycurtis(
                    vectors.iloc[i] - vectors.iloc[i].min(),
                    vectors.iloc[j] - vectors.iloc[j].min(),
                )
            out[i, j] = out[j, i] = v
    return pd.DataFrame(out, index=labels, columns=labels)


def matrix_permutation_test(
    a: pd.DataFrame, b: pd.DataFrame, n_perm: int = 499, seed: int = 42
) -> tuple[float, float]:
    """Mantel-style label permutation; avoids treating matrix entries as independent."""
    tri = np.triu_indices(len(a), 1)
    observed = spearmanr(a.values[tri], b.values[tri]).statistic
    rng = np.random.default_rng(seed)
    null = []
    for _ in range(n_perm):
        p = rng.permutation(len(a))
        null.append(spearmanr(a.values[tri], b.values[p][:, p][tri]).statistic)
    return float(observed), float(
        (np.sum(np.abs(null) >= abs(observed)) + 1) / (n_perm + 1)
    )
