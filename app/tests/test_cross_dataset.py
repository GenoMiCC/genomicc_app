from pathlib import Path

import pandas as pd

from src.data.cross_dataset import (
    add_within_project_scaled_value,
    available_feature_types,
    collect_available_features,
    condition_summary,
    find_feature_occurrences,
    measurement_units_are_comparable,
    normalize_feature_name,
    summarize_occurrences,
)
from src.visualization.cross_dataset import feature_flow_figure


def _record(tmp_path: Path, dataset_id: str, project_id: str, files: dict[str, str]) -> dict:
    return {
        "dataset_id": dataset_id,
        "dataset_name": f"{dataset_id} dataset",
        "project_id": project_id,
        "dataset_path": str(tmp_path),
        "files": files,
        "omics": [
            role
            for role in files
            if role not in {"sample_metadata", "metabolite_annotations", "taxonomy"}
        ],
    }


def test_feature_name_normalization_is_conservative():
    assert normalize_feature_name("  IL  6 ") == "il 6"
    assert normalize_feature_name("IL-6") != normalize_feature_name("IL 6")


def test_feature_types_are_derived_from_dataset_roles(tmp_path):
    record = _record(
        tmp_path,
        "d1",
        "P1",
        {"sample_metadata": "samples.csv", "metabolomics": "met.csv"},
    )

    assert available_feature_types([record]) == ["Metabolite"]


def test_collects_annotation_backed_metabolite_features(tmp_path):
    pd.DataFrame({"sample_id": ["S1"], "therapy_regimen": ["A"]}).to_csv(
        tmp_path / "samples.csv", index=False
    )
    pd.DataFrame({"sample_id": ["S1"], "met_1": [10.0]}).to_parquet(
        tmp_path / "met.parquet", index=False
    )
    pd.DataFrame(
        {"feature_id": ["met_1"], "metabolite_name": ["Glucose"]}
    ).to_csv(tmp_path / "annotations.csv", index=False)
    record = _record(
        tmp_path,
        "d1",
        "P1",
        {
            "sample_metadata": "samples.csv",
            "metabolomics": "met.parquet",
            "metabolite_annotations": "annotations.csv",
        },
    )

    features = collect_available_features([record], "Metabolite")

    assert features.iloc[0]["feature_label"] == "Glucose"
    assert features.iloc[0]["datasets"] == 1


def test_feature_occurrences_count_only_datasets_containing_feature(tmp_path):
    p1 = tmp_path / "p1"
    p2 = tmp_path / "p2"
    p1.mkdir()
    p2.mkdir()
    pd.DataFrame(
        {
            "sample_id": ["S1", "S2"],
            "therapy_regimen": ["A", "B"],
        }
    ).to_csv(p1 / "samples.csv", index=False)
    pd.DataFrame({"sample_id": ["S1", "S2"], "met_1": [10.0, 20.0]}).to_parquet(
        p1 / "met.parquet", index=False
    )
    pd.DataFrame({"feature_id": ["met_1"], "metabolite_name": ["Glucose"]}).to_csv(
        p1 / "annotations.csv", index=False
    )
    pd.DataFrame({"sample_id": ["S3"], "therapy_regimen": ["A"]}).to_csv(
        p2 / "samples.csv", index=False
    )
    pd.DataFrame({"sample_id": ["S3"], "met_2": [5.0]}).to_parquet(
        p2 / "met.parquet", index=False
    )
    records = [
        _record(
            p1,
            "d1",
            "P1",
            {
                "sample_metadata": "samples.csv",
                "metabolomics": "met.parquet",
                "metabolite_annotations": "annotations.csv",
            },
        ),
        _record(
            p2,
            "d2",
            "P2",
            {"sample_metadata": "samples.csv", "metabolomics": "met.parquet"},
        ),
    ]

    measurements = find_feature_occurrences(records, "Metabolite", "Glucose")
    summary = summarize_occurrences(measurements)

    assert summary == {"projects": 1, "datasets": 1, "samples": 2}
    assert set(measurements["therapy_regimen"]) == {"A", "B"}


def test_metabolite_names_match_across_dataset_specific_feature_ids(tmp_path):
    p1 = tmp_path / "p1"
    p2 = tmp_path / "p2"
    p1.mkdir()
    p2.mkdir()
    for folder, sample in [(p1, "S1"), (p2, "S2")]:
        pd.DataFrame({"sample_id": [sample], "experimental_group": ["treated"]}).to_csv(
            folder / "samples.csv", index=False
        )
    pd.DataFrame({"sample_id": ["S1"], "met_p1_001": [10.0]}).to_parquet(
        p1 / "met.parquet", index=False
    )
    pd.DataFrame({"feature_id": ["met_p1_001"], "metabolite_name": ["Leucine"]}).to_csv(
        p1 / "annotations.csv", index=False
    )
    pd.DataFrame({"sample_id": ["S2"], "met_p2_042": [20.0]}).to_parquet(
        p2 / "met.parquet", index=False
    )
    pd.DataFrame({"feature_id": ["met_p2_042"], "metabolite_name": ["Leucine"]}).to_csv(
        p2 / "annotations.csv", index=False
    )
    records = [
        _record(
            p1,
            "d1",
            "P1",
            {
                "sample_metadata": "samples.csv",
                "metabolomics": "met.parquet",
                "metabolite_annotations": "annotations.csv",
            },
        ),
        _record(
            p2,
            "d2",
            "P2",
            {
                "sample_metadata": "samples.csv",
                "metabolomics": "met.parquet",
                "metabolite_annotations": "annotations.csv",
            },
        ),
    ]

    features = collect_available_features(records, "Metabolite")
    measurements = find_feature_occurrences(records, "Metabolite", "Leucine")

    assert features.iloc[0]["feature_label"] == "Leucine"
    assert features.iloc[0]["datasets"] == 2
    assert summarize_occurrences(measurements) == {
        "projects": 2,
        "datasets": 2,
        "samples": 2,
    }


def test_condition_summary_falls_back_without_condition_metadata(tmp_path):
    pd.DataFrame({"sample_id": ["S1", "S2"]}).to_csv(
        tmp_path / "samples.csv", index=False
    )
    pd.DataFrame({"sample_id": ["S1", "S2"], "gene_a": [1.0, 2.0]}).to_parquet(
        tmp_path / "rna.parquet", index=False
    )
    record = _record(
        tmp_path,
        "d1",
        "P1",
        {"sample_metadata": "samples.csv", "rnaseq": "rna.parquet"},
    )

    measurements = find_feature_occurrences([record], "Gene", "gene_a")
    summary = condition_summary(measurements)

    assert summary.iloc[0]["condition_field"] == "Samples"
    assert summary.iloc[0]["samples"] == 2


def test_units_differ_use_within_project_scaled_values(tmp_path):
    p1 = tmp_path / "p1"
    p2 = tmp_path / "p2"
    p1.mkdir()
    p2.mkdir()
    pd.DataFrame({"sample_id": ["S1", "S2"]}).to_csv(p1 / "samples.csv", index=False)
    pd.DataFrame({"sample_id": ["S1", "S2"]}).to_csv(p2 / "samples.csv", index=False)
    pd.DataFrame({"sample_id": ["S1", "S2"], "feature_a": [1.0, 2.0]}).to_parquet(
        p1 / "micro.parquet", index=False
    )
    pd.DataFrame({"sample_id": ["S1", "S2"], "feature_a": [10.0, 20.0]}).to_parquet(
        p2 / "met.parquet", index=False
    )
    records = [
        _record(
            p1,
            "d1",
            "P1",
            {"sample_metadata": "samples.csv", "microbiome": "micro.parquet"},
        ),
        _record(
            p2,
            "d2",
            "P2",
            {"sample_metadata": "samples.csv", "metabolomics": "met.parquet"},
        ),
    ]

    measurements = pd.concat(
        [
            find_feature_occurrences(records, "Species", "feature_a"),
            find_feature_occurrences(records, "Metabolite", "feature_a"),
        ],
        ignore_index=True,
    )
    scaled = add_within_project_scaled_value(measurements)

    assert measurement_units_are_comparable(measurements) is False
    assert "within_project_scaled_value" in scaled
    assert scaled.groupby("project_id")["within_project_scaled_value"].mean().round(12).eq(0).all()


def test_microbe_metabolite_temporary_record_contributes_features(tmp_path):
    pd.DataFrame(
        {
            "connection_id": ["C1", "C2"],
            "species_or_strain": ["A", "B"],
            "metabolite": ["Butyrate", "Butyrate"],
            "measurement_value": [3.0, 4.0],
        }
    ).to_csv(tmp_path / "microbe_metabolite.csv", index=False)
    pd.DataFrame(
        {"connection_id": ["C1", "C2"], "experimental_condition": ["Low", "High"]}
    ).to_csv(tmp_path / "strain_metadata.csv", index=False)
    record = _record(
        tmp_path,
        "temporary_1",
        "PX",
        {
            "microbe_metabolite": "microbe_metabolite.csv",
            "strain_metadata": "strain_metadata.csv",
        },
    )

    features = collect_available_features([record], "Metabolite")
    measurements = find_feature_occurrences([record], "Metabolite", "Butyrate")

    assert features.iloc[0]["feature_label"] == "Butyrate"
    assert summarize_occurrences(measurements)["samples"] == 2
    assert set(measurements["experimental_condition"]) == {"Low", "High"}


def test_provenance_figure_uses_simple_node_edges_not_sankey():
    summary = pd.DataFrame(
        {
            "project_id": ["P1", "P1"],
            "dataset_id": ["d1", "d1"],
            "dataset_name": ["Dataset A", "Dataset A"],
            "condition_field": ["group", "group"],
            "condition": ["Chemotherapy", "Control"],
            "samples": [48, 9],
        }
    )

    fig = feature_flow_figure(summary)

    assert all(trace.type == "scatter" for trace in fig.data)
    labels = [
        label
        for trace in fig.data
        if getattr(trace, "text", None) is not None
        for label in tuple(trace.text)
    ]
    assert "Chemotherapy · 48 samples" in labels
