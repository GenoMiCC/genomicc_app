import numpy as np
import pandas as pd
import pytest
from other_pages.drug_response.src.analysis.biotransformation import (
    candidate_correlations,
)
from other_pages.drug_response.src.analysis.donor_variability import donor_variability
from other_pages.drug_response.src.analysis.drug_clustering import cluster_drugs
from other_pages.drug_response.src.analysis.drug_microbiome import (
    drug_control_responses,
    matched_drug_pair_distances,
    summarize_drug_pairs,
)
from other_pages.drug_response.src.analysis.gene_prioritization import (
    validate_gene_input,
)
from other_pages.drug_response.src.analysis.metabolite_enrichment import (
    directional_enrichment,
)
from other_pages.drug_response.src.analysis.species_metabolite import (
    species_metabolite_associations,
)
from other_pages.drug_response.src.analysis.validation import (
    time_course_summary,
    validate_evidence_status,
)


def paired_fixture():
    meta = pd.DataFrame(
        [
            ("c1", "DMSO", "d1", "p1", 0.0, "e", "24h"),
            ("a1", "A", "d1", "p1", 0.1, "e", "24h"),
            ("b1", "B", "d1", "p2", 0.1, "e", "24h"),
            ("c2", "DMSO", "d2", "p3", 0.0, "e", "24h"),
            ("a2", "A", "d2", "p3", 0.1, "e", "24h"),
            ("b2", "B", "d2", "p4", 0.1, "e", "24h"),
        ],
        columns=[
            "sample_id",
            "treatment_id",
            "donor_id",
            "pair_id",
            "concentration",
            "experiment_id",
            "time_point",
        ],
    )
    values = {
        "c1": [0.5, 0.5],
        "a1": [0.8, 0.2],
        "b1": [0.2, 0.8],
        "c2": [0.6, 0.4],
        "a2": [0.7, 0.3],
        "b2": [0.3, 0.7],
    }
    micro = pd.DataFrame(
        [(s, f"t{i}", v) for s, x in values.items() for i, v in enumerate(x)],
        columns=["sample_id", "feature_id", "value"],
    )
    return micro, meta


def test_matched_drug_pair_generation_and_summary():
    micro, meta = paired_fixture()
    tan = pd.DataFrame([[1, 0.8], [0.8, 1]], index=["A", "B"], columns=["A", "B"])
    rows = matched_drug_pair_distances(micro, meta, tan)
    assert len(rows) == 2 and set(rows.donor_id) == {"d1", "d2"}
    summary = summarize_drug_pairs(rows)
    assert summary.iloc[0].n_donors == 2


def test_drug_control_matching_delta_shannon_and_variability():
    micro, meta = paired_fixture()
    response = drug_control_responses(micro, meta)
    assert len(response) == 2 and set(response.drug) == {"A"}
    variability = donor_variability(response)
    assert variability.iloc[0].n_donors == 2 and np.isfinite(
        variability.iloc[0].sd_delta_shannon
    )


def test_directional_enrichment_has_fdr():
    r = pd.DataFrame(
        {
            "drug": ["A"] * 4,
            "feature_id": ["m1", "m2", "m3", "m4"],
            "effect_size": [1, 2, -1, -2],
            "fdr": [0.01, 0.02, 0.01, 0.8],
        }
    )
    ann = pd.DataFrame(
        {"feature_id": r.feature_id, "hmdb_subclass": ["x", "x", "y", "y"]}
    )
    out = directional_enrichment(r, ann)
    assert {"direction", "fdr", "n_significant"}.issubset(out) and out.fdr.between(
        0, 1
    ).all()


def test_clustering_guards_invalid_linkage():
    profile = pd.DataFrame([[1, 2], [2, 1], [3, 4]], index=list("ABC"))
    with pytest.raises(ValueError):
        cluster_drugs(profile, "cosine", "ward")


def test_parent_candidate_correlation_and_species_correlation():
    ids = [f"s{i}" for i in range(6)]
    meta = pd.DataFrame(
        {
            "sample_id": ids,
            "treatment_id": "A",
            "donor_id": ["d1", "d1", "d2", "d2", "d3", "d3"],
        }
    )
    met = pd.DataFrame(
        [(s, f, v) for s, v in zip(ids, range(1, 7)) for f in ["p", "m"]],
        columns=["sample_id", "feature_id", "value"],
    )
    ann = pd.DataFrame(
        {
            "feature_id": ["p", "m"],
            "parent_drug_id": "A",
            "feature_role": ["parent_drug", "candidate_drug_metabolite"],
        }
    )
    assert candidate_correlations(met, meta, ann, "A").iloc[0].rho == 1
    micro = pd.DataFrame(
        [(s, "t", v) for s, v in zip(ids, range(1, 7))],
        columns=["sample_id", "feature_id", "value"],
    )
    tax = pd.DataFrame({"feature_id": ["t"], "species": ["Species t"]})
    out = species_metabolite_associations(
        micro, met[met.feature_id == "m"], meta, tax, "A", "m"
    )
    assert out.iloc[0].rho == 1 and "fdr" in out


def test_gene_input_evidence_and_missing_time_course():
    with pytest.raises(ValueError):
        validate_gene_input(pd.DataFrame({"gene_id": ["g"]}))
    with pytest.raises(ValueError):
        validate_evidence_status(pd.DataFrame({"species_assay_status": ["invented"]}))
    empty = time_course_summary(pd.DataFrame(), ["growth"])
    assert empty.empty and "growth_mean" in empty


def test_time_course_summary_counts_replicates():
    data = pd.DataFrame(
        {"time": [0, 0, 1, 1], "control_type": "live", "growth": [1, 0.9, 0.5, 0.6]}
    )
    out = time_course_summary(data, ["growth"])
    assert out.loc[out.time == 0, "growth_n"].iloc[0] == 2
