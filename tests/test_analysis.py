import numpy as np
import pandas as pd
from src.analysis.diversity import alpha_diversity
from other_pages.shared.src.analysis.drug_similarity import tanimoto_matrix
from src.analysis.multiomics import feature_associations


def test_alpha_diversity_known_values():
    long = pd.DataFrame(
        {
            "sample_id": ["a", "a", "b", "b"],
            "feature_id": ["x", "y", "x", "y"],
            "value": [0.5, 0.5, 1, 0],
        }
    )
    out = alpha_diversity(long).set_index("sample_id")
    assert np.isclose(out.loc["a", "Shannon"], np.log(2))
    assert out.loc["b", "Observed taxa"] == 1


def test_tanimoto_is_symmetric_and_bounded():
    fp = pd.DataFrame([[1, 0, 1], [1, 1, 0]], index=["a", "b"])
    result = tanimoto_matrix(fp)
    assert np.allclose(result, result.T)
    assert np.allclose(np.diag(result), 1)
    assert result.to_numpy().min() >= 0


def test_feature_associations_align_samples():
    a = pd.DataFrame(
        {"sample_id": ["s1", "s2", "s3"], "feature_id": "a", "value": [1, 2, 3]}
    )
    b = pd.DataFrame(
        {"sample_id": ["s3", "s1", "s2"], "feature_id": "b", "value": [6, 2, 4]}
    )
    out = feature_associations(a, b)
    assert np.isclose(out.iloc[0].correlation, 1)
