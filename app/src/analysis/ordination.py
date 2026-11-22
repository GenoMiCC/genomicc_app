from __future__ import annotations
import numpy as np
import pandas as pd
from scipy.spatial.distance import pdist, squareform
from sklearn.decomposition import PCA


def wide_matrix(long: pd.DataFrame, transform: str | None = None) -> pd.DataFrame:
    x = long.pivot(index="sample_id", columns="feature_id", values="value").fillna(0)
    if transform in {"relative", "clr", "hellinger"}:
        x = x.div(x.sum(axis=1).replace(0, np.nan), axis=0).fillna(0)
    if transform == "clr":
        positive = x.where(x > 0)
        pseudocount = max(
            float(positive.min().min()) / 2 if positive.notna().any().any() else 1e-6,
            1e-6,
        )
        x = np.log(x + pseudocount)
        x = x.sub(x.mean(axis=1), axis=0)
    elif transform == "hellinger":
        x = np.sqrt(x)
    elif transform == "log1p":
        x = np.log1p(x)
    return x


def pca_scores(long: pd.DataFrame, n_components: int = 2) -> pd.DataFrame:
    x = wide_matrix(long, "log1p")
    n_components = max(1, min(n_components, x.shape[0], x.shape[1]))
    z = PCA(n_components=n_components).fit_transform(x)
    component_names = [f"PC{i + 1}" for i in range(z.shape[1])]
    return pd.DataFrame(z, index=x.index, columns=component_names).reset_index()


def pcoa(long: pd.DataFrame, metric: str = "braycurtis") -> pd.DataFrame:
    scores, _ = pcoa_with_distance(long, metric)
    return scores


def pcoa_with_distance(
    long: pd.DataFrame,
    metric: str = "braycurtis",
    transform: str | None = None,
    n_components: int = 2,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    x = wide_matrix(long, transform)
    if len(x) < 2:
        raise ValueError("PCoA requires at least two samples")
    d = squareform(pdist(x.values, metric=metric))
    n = len(d)
    h = np.eye(n) - np.ones((n, n)) / n
    eigval, eigvec = np.linalg.eigh(-0.5 * h @ d**2 @ h)
    order = np.argsort(eigval)[::-1]
    eigval = eigval[order]
    eigvec = eigvec[:, order]
    n_components = max(1, min(n_components, len(x) - 1))
    coords = eigvec[:, :n_components] * np.sqrt(np.maximum(eigval[:n_components], 0))
    scores = pd.DataFrame(coords, columns=[f"PCo{i+1}" for i in range(n_components)])
    scores.insert(0, "sample_id", x.index.to_numpy())
    positive_eigenvalues = np.maximum(eigval[:n_components], 0)
    total = np.maximum(eigval, 0).sum()
    explained = pd.DataFrame(
        {
            "component": [f"PCo{i+1}" for i in range(n_components)],
            "proportion_explained": positive_eigenvalues / total if total else 0,
        }
    )
    scores.attrs["explained_variance"] = explained
    return scores, pd.DataFrame(d, index=x.index, columns=x.index)


def pca_result(
    long: pd.DataFrame, transform: str = "clr", n_components: int = 10
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, list[str]]:
    """Return one canonical PCA result for all downstream outputs."""
    x = wide_matrix(long, transform)
    n_components = max(1, min(n_components, x.shape[0], x.shape[1]))
    model = PCA(n_components=n_components).fit(x)
    component_names = [f"PC{i + 1}" for i in range(model.components_.shape[0])]
    scores = pd.DataFrame(
        model.transform(x),
        columns=component_names,
    )
    scores.insert(0, "sample_id", x.index.to_numpy())
    loadings = pd.DataFrame(
        model.components_.T, index=x.columns, columns=component_names
    )
    loadings.index.name = "Feature"
    loadings = loadings.reset_index()
    explained = pd.DataFrame(
        {
            "component": component_names,
            "proportion_explained": model.explained_variance_ratio_ * 100,
        }
    )
    return scores, loadings, explained, component_names


def unifrac_placeholder() -> None:
    raise NotImplementedError(
        "UniFrac requires a validated phylogenetic tree and cannot be computed from this demo table alone."
    )
