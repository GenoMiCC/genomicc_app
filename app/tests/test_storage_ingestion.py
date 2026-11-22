from pathlib import Path
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest
from src.config import FILE_STORAGE_DIR, MICROBIOME_PATH
from src.data.discovery import discover_datasets
from src.data.ingestion import (
    PROCESSED_ONLY_MESSAGE,
    read_processed_file,
    reject_raw_file,
    validate_uploaded_dataset,
)
from src.data.loaders import load_matrix, load_table
import yaml


def test_discovers_all_eight_projects():
    catalog = discover_datasets(FILE_STORAGE_DIR)
    assert set(catalog.project_id) == {f"P{i}" for i in range(1, 9)}
    assert len(catalog) == 8
    assert catalog.is_example.all()


def test_p1_compatibility_loaders():
    samples = load_table("samples")
    micro = load_matrix("microbiome")
    assert len(samples) > 0
    assert samples.sample_id.is_unique
    assert {"sample_id", "feature_id", "value"}.issubset(micro)


def test_metabolomics_uses_the_selected_project_sample_metadata():
    app = AppTest.from_file("app.py", default_timeout=15).run()
    app.session_state["met_dataset"] = "example_P4_001"
    app.switch_page("pages/5_Metabolomics.py").run()

    assert not app.exception
    assert app.selectbox(key="met_dataset").value == "example_P4_001"
    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics["Selected samples"] == metrics["Total samples"] == "18"
    assert metrics["Metabolite features"] == "8"


def test_duckdb_queries_wide_tsv_as_tidy():
    pytest.importorskip("duckdb")
    from src.data.queries import query_measurements

    ids = tuple(load_table("samples").sample_id.head(2))
    result = query_measurements("microbiome", ids, 10, 0)
    assert len(result) == 10
    assert set(result.sample_id) <= set(ids)
    source = pd.read_csv(MICROBIOME_PATH, sep="\t", float_precision="round_trip")
    expected = source.set_index("sample_id").stack()
    actual = result.set_index(["sample_id", "feature_id"])["value"]
    pd.testing.assert_series_equal(
        actual, expected.reindex(actual.index), check_exact=True, check_names=False
    )


def test_uploaded_real_dataset_does_not_require_example_prefix():
    metadata = pd.DataFrame(
        {"sample_id": ["REAL_S1", "REAL_S2"], "project_id": ["P9", "P9"]}
    )
    abundance = pd.DataFrame(
        {"sample_id": ["REAL_S1", "REAL_S2"], "species_a": [0.2, 0.4]}
    )
    result = validate_uploaded_dataset(metadata, {"microbiome": abundance})
    assert result == {"samples": 2, "microbiome_features": 1}


def test_upload_rejects_unmatched_samples():
    metadata = pd.DataFrame({"sample_id": ["S1"], "project_id": ["P9"]})
    abundance = pd.DataFrame({"sample_id": ["S2"], "f1": [1]})
    with pytest.raises(ValueError, match="absent"):
        validate_uploaded_dataset(metadata, {"microbiome": abundance})


def test_csv_upload_parser():
    result = read_processed_file(
        "sample_metadata.csv", b"sample_id,project_id\nS1,P9\n"
    )
    assert result.iloc[0].sample_id == "S1"


def test_real_dataset_discovery_uses_yaml_roles_not_prefix(tmp_path):
    folder = tmp_path / "P9" / "real_dataset"
    folder.mkdir(parents=True)
    (folder / "sample_metadata.csv").write_text("sample_id,project_id\nS1,P9\n")
    metadata = {
        "dataset_id": "P9_001",
        "dataset_name": "Real dataset",
        "project_id": "P9",
        "producing_group": "Group",
        "omics": ["microbiome"],
        "description": "Real processed data",
        "files": {"sample_metadata": "sample_metadata.csv"},
    }
    (folder / "dataset_metadata.yaml").write_text(yaml.safe_dump(metadata))
    catalog = discover_datasets(tmp_path)
    assert catalog.iloc[0].dataset_id == "P9_001"
    assert not bool(catalog.iloc[0].is_example)


@pytest.mark.parametrize(
    "name",
    [
        "reads.fastq",
        "reads.fastq.gz",
        "reads.fq",
        "reads.fq.gz",
        "run.mzML",
        "run.mzXML",
        "vendor.raw",
    ],
)
def test_raw_files_are_rejected(name):
    with pytest.raises(ValueError, match="processed data only"):
        reject_raw_file(name)


def test_processed_tsv_is_accepted():
    result = read_processed_file("matrix.tsv", b"sample_id\tf1\nS1\t1.2\n")
    assert result.iloc[0].f1 == 1.2
