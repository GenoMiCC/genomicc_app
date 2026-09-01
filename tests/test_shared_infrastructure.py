from pathlib import Path

import pandas as pd

from src.components.dataset_selector import compatible_dataset_records
from src.data.dataset_catalog import dataset_file_records, safe_analysis_metadata
from src.data.ingestion import register_temporary_dataset, temporary_dataset_signature
from src.data.metadata_semantics import (
    categorical_metadata_columns,
    classify_metadata_column,
    find_patient_id_column,
    find_sample_id_column,
    find_sample_type_column,
    find_time_column,
    find_treatment_column,
    numeric_metadata_columns,
)
from src.data.roles import role_category, role_label, table_dimension_text
from src.data.table_schema import detect_table_structure, summarize_metadata_attributes
from src.data.upload_tables import (
    detect_identifier_column,
    detect_upload_table_structure,
    feature_mapping_summary,
    validation_status_message,
)


def validated_upload():
    return {
        "valid": True,
        "errors": [],
        "warnings": [],
        "information": [],
        "overlap": {},
        "capabilities": {"multi_omics": True},
        "tables": {
            "sample_metadata": pd.DataFrame(
                {
                    "sample_id": ["S1", "S2"],
                    "project_id": ["P9", "P9"],
                    "therapy_regimen": ["A", "B"],
                }
            ),
            "microbiome": pd.DataFrame(
                {"sample_id": ["S1", "S2"], "taxon_a": [0.2, 0.8]}
            ),
            "metabolomics": pd.DataFrame(
                {"sample_id": ["S1", "S2"], "met_a": [10.0, 20.0]}
            ),
        },
    }


def test_metadata_aliases_and_field_classification_are_shared():
    metadata = pd.DataFrame(
        {
            "Specimen ID": ["S1", "S2", "S3"],
            "participant_id": ["P1", "P1", "P2"],
            "therapy_regimen": ["A", "B", "A"],
            "collection_date": ["2024-01-01", "2024-02-01", "2024-03-01"],
            "sample_type": ["Stool", "Blood", "Stool"],
            "drug_auc": [1.0, 2.5, 3.5],
            "binary_numeric": [0, 1, 1],
        }
    )

    assert find_sample_id_column(metadata) == "Specimen ID"
    assert find_patient_id_column(metadata) == "participant_id"
    assert find_treatment_column(metadata) == "therapy_regimen"
    assert find_time_column(metadata) == "collection_date"
    assert find_sample_type_column(metadata) == "sample_type"
    assert classify_metadata_column(metadata, "drug_auc") == "numeric"
    assert classify_metadata_column(metadata, "binary_numeric") == "binary"
    assert "therapy_regimen" in categorical_metadata_columns(metadata)
    assert numeric_metadata_columns(metadata) == ["drug_auc"]


def test_role_labels_and_dimensions_are_data_layer_semantics():
    table = pd.DataFrame({"sample_id": ["S1", "S2"], "m1": [1.0, 2.0]})
    assert role_category("metabolomics") == "Metabolomics"
    assert role_label("microbe_metabolite") == "Microbe-metabolite measurement table"
    assert table_dimension_text("metabolomics", table) == "2 samples x 1 metabolite features"


def test_table_schema_helpers_prepare_preview_metadata():
    metadata = pd.DataFrame(
        {
            "sample_id": ["S1", "S2"],
            "project_id": ["P1", "P1"],
            "group": ["A", "B"],
        }
    )
    structure = detect_table_structure("sample_metadata", metadata)
    summary = summarize_metadata_attributes(metadata)

    assert structure["detected"] == "Sample-level metadata table"
    assert structure["identifier"] == "sample: `sample_id`"
    assert set(summary["Attribute"]) == {"sample_id", "project_id", "group"}


def test_upload_table_helpers_detect_mapping_and_status():
    raw = pd.DataFrame(
        {
            "Specimen ID": ["S1", "S2"],
            "feature_name": ["F1", "F1"],
            "value": [1.0, 2.0],
        }
    )
    structure = detect_upload_table_structure("microbiome", raw)

    assert detect_identifier_column(raw, "sample_id") == "Specimen ID"
    assert structure["interpretation"] == "Tidy sample-feature-value table"
    assert structure["feature_col"] == "feature_name"

    summary = feature_mapping_summary(
        {
            "microbiome": pd.DataFrame({"sample_id": ["S1"], "taxon_a": [0.5]}),
            "taxonomy": pd.DataFrame({"feature_id": ["taxon_a"]}),
        }
    )
    assert summary.iloc[0]["Severity"] == "Valid"

    message = validation_status_message(
        {
            "warnings": [],
            "overlap": {"connected_samples": 2},
            "tables": {"microbiome": pd.DataFrame({"sample_id": ["S1"], "taxon_a": [1]})},
        }
    )
    assert "2 connected samples" in message


def test_temporary_dataset_registration_is_duplicate_safe():
    validated = validated_upload()
    filenames = {
        "sample_metadata": "sample_metadata.csv",
        "microbiome": "microbiome.csv",
        "metabolomics": "metabolomics.csv",
    }
    signature = temporary_dataset_signature(
        dataset_name="Upload",
        project_id="P9",
        producing_group="",
        description="",
        dataset_type="multi_omics",
        filenames=filenames,
        validated=validated,
    )

    registry, signatures, first, created = register_temporary_dataset(
        registry=[],
        signatures={},
        signature=signature,
        dataset_name="Upload",
        project_id="P9",
        producing_group="",
        description="",
        dataset_type="multi_omics",
        validated=validated,
    )
    registry, signatures, second, duplicate_created = register_temporary_dataset(
        registry=registry,
        signatures=signatures,
        signature=signature,
        dataset_name="Upload",
        project_id="P9",
        producing_group="",
        description="",
        dataset_type="multi_omics",
        validated=validated,
    )

    assert created is True
    assert duplicate_created is False
    assert first["dataset_id"] == second["dataset_id"]
    assert len(registry) == 1
    assert registry[0]["source"] == "temporary/uploaded"


def test_dataset_catalog_helpers_include_temporary_file_records():
    validated = validated_upload()
    registry, _, record, _ = register_temporary_dataset(
        registry=[],
        signatures={},
        signature="example-signature",
        dataset_name="Upload",
        project_id="P9",
        producing_group="",
        description="",
        dataset_type="multi_omics",
        validated=validated,
    )

    records = dataset_file_records(registry[0])
    metadata = safe_analysis_metadata(record)

    assert {record["role"] for record in records} >= {"sample_metadata", "microbiome"}
    assert metadata["sample_id"].tolist() == ["S1", "S2"]


def test_compatible_dataset_records_include_temporary_uploads():
    catalogue = [
        {"dataset_id": "example_micro", "omics": ["microbiome"], "is_example": True}
    ]
    temporary = [
        {
            "dataset_id": "temporary_multi",
            "omics": ["amplicon", "metabolomics"],
            "is_temporary": True,
        }
    ]

    records = compatible_dataset_records(
        catalogue, temporary, {"microbiome", "metabolomics"}
    )

    assert [record["dataset_id"] for record in records] == ["temporary_multi"]


def test_metabolite_microbe_example_folder_is_renamed_and_readable():
    example_dir = Path("data/example/metabolite_microbe")
    example_file = example_dir / "microbe_metabolite_wide_example.xlsx"

    assert example_file.exists()
    assert not Path("20260827" + "_test_example_files").exists()
    assert pd.read_excel(example_file).shape[0] > 0
