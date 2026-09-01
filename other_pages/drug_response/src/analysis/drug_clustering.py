from __future__ import annotations
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist

VALID = {
    "correlation": {"average", "complete", "single"},
    "cosine": {"average", "complete", "single"},
    "euclidean": {"average", "complete", "single", "ward"},
}


def enrichment_profile(
    enrichment: pd.DataFrame,
    value: str = "enrichment_score",
    direction: str = "increased",
) -> pd.DataFrame:
    return enrichment[enrichment.direction == direction].pivot_table(
        index="drug", columns="category", values=value, fill_value=0
    )


def cluster_drugs(
    profile: pd.DataFrame,
    metric: str = "correlation",
    method: str = "average",
    n_clusters: int = 4,
) -> tuple[pd.DataFrame, object]:
    if metric not in VALID or method not in VALID[metric]:
        raise ValueError(f"Linkage {method} is not supported with {metric} distance")
    z = linkage(pdist(profile.values, metric=metric), method=method)
    return (
        pd.DataFrame(
            {
                "drug": profile.index,
                "cluster": fcluster(z, n_clusters, criterion="maxclust"),
            }
        ),
        z,
    )
