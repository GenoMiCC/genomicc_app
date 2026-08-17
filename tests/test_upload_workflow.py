from pathlib import Path
import pandas as pd
from src.data.ingestion import (
    load_example_upload_bundle,
    persist_temporary_dataset,
    validate_upload_bundle,
)
from src.data.loaders import load_dataset_matrix, load_dataset_role


def frames():
    meta = pd.DataFrame(
        {
            "sample_id": ["S1", "S2", "S3"],
            "project_id": "P1",
            "donor_id": ["D1", "D1", "D2"],
        }
    )
    micro = pd.DataFrame(
        {
            "sample_id": ["S1", "S2", "S3"],
            "ASV1": [0.2, 0.3, 0.4],
            "ASV2": [0.8, 0.7, 0.6],
        }
    )
    met = pd.DataFrame(
        {"sample_id": ["S2", "S3", "S4"], "M1": [1.0, 2.0, 3.0], "M2": [4.0, 5.0, 6.0]}
    )
    return meta, micro, met


def test_microbiome_only_missing_taxonomy_is_warning_not_error():
    meta, micro, _ = frames()
    report = validate_upload_bundle(meta, microbiome=micro)
    assert report["valid"]
    assert report["capabilities"]["microbiome_alpha_diversity"]
    assert not report["capabilities"]["microbiome_composition"]
    assert any("Taxonomy not supplied" in x for x in report["warnings"])


def test_metabolomics_only_without_annotations_keeps_ordination():
    meta, _, met = frames()
    met = met[met.sample_id.isin(meta.sample_id)]
    report = validate_upload_bundle(meta, metabolomics=met)
    assert report["valid"]
    assert report["capabilities"]["metabolomics_ordination"]
    assert not report["capabilities"]["hmdb_enrichment"]


def test_multiomics_keeps_only_samples_connected_across_every_file():
    meta, micro, met = frames()
    report = validate_upload_bundle(meta, microbiome=micro, metabolomics=met)
    assert report["valid"]
    assert report["overlap"] == {
        "metadata_samples": 3,
        "connected_samples": 2,
        "input_samples": {"microbiome": 3, "metabolomics": 3},
        "dropped_samples": {"metadata": 1, "microbiome": 1, "metabolomics": 1},
    }
    assert set(report["tables"]["sample_metadata"].sample_id) == {"S2", "S3"}
    assert (
        len(report["tables"]["microbiome"]) == 2
        and len(report["tables"]["metabolomics"]) == 2
    )


def test_annotation_feature_mismatch_warns():
    meta, micro, _ = frames()
    tax = pd.DataFrame({"feature_id": ["ASV1"], "genus": ["A"]})
    report = validate_upload_bundle(meta, microbiome=micro, taxonomy=tax)
    assert report["valid"] and any(
        "missing annotations for 1" in x for x in report["warnings"]
    )


def test_duplicate_and_non_numeric_features_are_errors():
    meta, micro, _ = frames()
    bad = pd.concat([meta, meta.iloc[[0]]], ignore_index=True)
    assert not validate_upload_bundle(bad, microbiome=micro)["valid"]
    micro["ASV2"] = "bad"
    assert not validate_upload_bundle(meta, microbiome=micro)["valid"]


def test_long_abundance_is_normalized():
    meta, _, _ = frames()
    long = pd.DataFrame(
        {
            "sample_id": ["S1", "S1", "S2", "S2"],
            "feature_id": ["A", "B", "A", "B"],
            "value": [1, 2, 3, 4],
        }
    )
    report = validate_upload_bundle(meta, metabolomics=long)
    assert report["valid"] and list(report["tables"]["metabolomics"].columns) == [
        "sample_id",
        "A",
        "B",
    ]


def test_temporary_dataset_uses_shared_loader(tmp_path, monkeypatch):
    target = tmp_path / "temporary"
    monkeypatch.setattr(
        "src.data.ingestion.tempfile.mkdtemp",
        lambda prefix: (target.mkdir(), str(target))[1],
    )
    meta, micro, _ = frames()
    report = validate_upload_bundle(meta, microbiome=micro)
    record = persist_temporary_dataset(
        dataset_name="Upload",
        project_id="P1",
        producing_group="Group",
        description="",
        dataset_type="Microbiome",
        validated=report,
    )
    loaded = load_dataset_matrix(record["dataset_path"], record["files"], "microbiome")
    loaded_meta = load_dataset_role(
        record["dataset_path"], record["files"], "sample_metadata"
    )
    assert (
        record["dataset_id"].startswith("temporary_")
        and len(loaded) == 6
        and len(loaded_meta) == 3
    )


def test_amplicon_wgs_metabolomics_and_proteomics_are_supported():
    example = load_example_upload_bundle()
    report = validate_upload_bundle(
        example["sample_metadata"],
        amplicon=example["amplicon"],
        wgs=example["wgs"],
        metabolomics=example["metabolomics"],
        proteomics=example["proteomics"],
    )
    assert report["valid"]
    assert report["overlap"]["connected_samples"] == 6
    assert report["capabilities"]["proteomics_preview"]
    assert report["capabilities"]["multiomics_association"]


def test_preloaded_examples_have_six_linked_samples_and_eight_features():
    example = load_example_upload_bundle()
    assert set(example) == {
        "sample_metadata",
        "amplicon",
        "wgs",
        "metabolomics",
        "proteomics",
    }
    assert len(example["sample_metadata"]) == 6
    assert (example["sample_metadata"].treatment == "DMSO").sum() == 3
    assert (example["sample_metadata"].treatment == "example_treatment").sum() == 3
    assert all(
        table.shape == (6, 9)
        for role, table in example.items()
        if role != "sample_metadata"
    )
    assert all(
        set(table.sample_id) == set(example["sample_metadata"].sample_id)
        for role, table in example.items()
        if role != "sample_metadata"
    )


def test_at_least_one_omics_table_is_required():
    meta, _, _ = frames()
    report = validate_upload_bundle(meta)
    assert not report["valid"]
    assert "at least one" in report["errors"][0].lower()


def test_navigation_titles_are_explicitly_capitalized():
    source = Path("app.py").read_text()
    expected = [
        "Home",
        "Data Explorer",
        "Upload & Explore",
        "Microbiome",
        "Metabolomics",
        "Treatment Effects",
        "Drug Response Integration",
        "Multi-Omics Integration",
    ]
    assert all(f'title="{title}"' in source for title in expected)
    assert 'title="Overview"' not in source
    assert Path("pages/2_Upload_And_Explore.py").exists()
