from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.spatial.distance import pdist, squareform
from sklearn.decomposition import PCA


def wide_matrix(long: pd.DataFrame, transform: str | None = None) -> pd.DataFrame:
    x = long.pivot(index="sample_id", columns="feature_id", values="value").fillna(0)
    return np.log1p(x) if transform == "log1p" else x


def pca_scores(long: pd.DataFrame, n_components: int = 2) -> pd.DataFrame:
    x = wide_matrix(long, "log1p")
    z = PCA(n_components=n_components).fit_transform(x)
    return pd.DataFrame(
        z, index=x.index, columns=[f"PC{i+1}" for i in range(n_components)]
    ).reset_index()


def pcoa(long: pd.DataFrame, metric: str = "braycurtis") -> pd.DataFrame:
    scores, _ = pcoa_with_distance(long, metric)
    return scores


def pcoa_with_distance(
    long: pd.DataFrame, metric: str = "braycurtis"
) -> tuple[pd.DataFrame, pd.DataFrame]:
    x = wide_matrix(long)
    d = squareform(pdist(x.values, metric=metric))
    n = len(d)
    h = np.eye(n) - np.ones((n, n)) / n
    eigval, eigvec = np.linalg.eigh(-0.5 * h @ d**2 @ h)
    order = np.argsort(eigval)[::-1]
    eigval = eigval[order]
    eigvec = eigvec[:, order]
    coords = eigvec[:, :2] * np.sqrt(np.maximum(eigval[:2], 0))
    return pd.DataFrame(
        {"sample_id": x.index, "PCo1": coords[:, 0], "PCo2": coords[:, 1]}
    ), pd.DataFrame(d, index=x.index, columns=x.index)


def unifrac_placeholder() -> None:
    raise NotImplementedError(
        "UniFrac requires a validated phylogenetic tree and cannot be computed from this demo table alone."
    )
